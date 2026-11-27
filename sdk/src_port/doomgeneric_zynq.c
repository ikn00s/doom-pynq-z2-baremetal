/*
 * doomgeneric_zynq.c — Bare-metal doomgeneric port for the PYNQ-Z2 (Zynq-7020)
 *
 *  Video : AXI VDMA (MM2S only) -> Subset Converter -> AXI4-Stream to Video Out
 *          -> rgb2dvi -> HDMI OUT. 1280x720@60 (720p), double buffering in "park"
 *          mode (the buffer switches at the frame boundary => no tearing).
 *  Time  : Cortex-A9 Global Timer (XTime_GetTime).
 *  Keys  : UART0 (the same one used by printf). Two simultaneous modes:
 *            1) Binary protocol [0xFA, pressed, keycode] sent by keybridge.py
 *               (real press/release events, several keys at once).
 *            2) Plain terminal (PuTTY/TeraTerm): WASD/space/f/Enter/Esc,
 *               with a simulated release. Handy for the first test.
 *          Optional: on-board buttons BTN0-3 through AXI GPIO.
 *  Files : the WAD, the config file and saved games live on the SD card
 *          (FAT32) thanks to zynq_syscalls.c (newlib -> FatFs).
 *
 *  SDK 2018.2 (or Vitis): standalone BSP + xilffs library (use_lfn = true).
 */

#include <stdio.h>
#include <string.h>
#include <stdint.h>

#include "xparameters.h"
#include "xil_io.h"
#include "xil_cache.h"
#include "xtime_l.h"
#include "xil_printf.h"

#include "doomgeneric.h"
#include "doomkeys.h"

/* ------------------------------------------------------------------------ */
/*  Configuration — check the names in your xparameters.h                    */
/* ------------------------------------------------------------------------ */

#ifndef VDMA_BASEADDR
#  if defined(XPAR_AXI_VDMA_0_BASEADDR)
#    define VDMA_BASEADDR XPAR_AXI_VDMA_0_BASEADDR
#  elif defined(XPAR_XAXIVDMA_0_BASEADDR)
#    define VDMA_BASEADDR XPAR_XAXIVDMA_0_BASEADDR
#  else
#    error "Define VDMA_BASEADDR as the address of your AXI VDMA (see xparameters.h)"
#  endif
#endif

/* Console UART: PS UART0 (MIO 14/15) on the PYNQ-Z2 */
#ifndef UART_BASEADDR
#  if defined(STDIN_BASEADDRESS)
#    define UART_BASEADDR STDIN_BASEADDRESS
#  else
#    define UART_BASEADDR 0xE0000000U   /* UART0 */
#  endif
#endif

/* On-board buttons (optional). If you add a 4-bit AXI GPIO connected to
 * btns_4bits, uncomment this line or define BTN_GPIO_BASEADDR in the compiler
 * options, e.g. -DBTN_GPIO_BASEADDR=XPAR_AXI_GPIO_0_BASEADDR                   */
/* #define BTN_GPIO_BASEADDR XPAR_AXI_GPIO_0_BASEADDR */

/* Video output: 1280x720@60 (720p, 74.25 MHz pixel clock).
 * Doom is drawn at DOOMGENERIC_RESX x DOOMGENERIC_RESY (960x600 = 320x200 x3,
 * defined as compiler symbols) and centred in the framebuffer. */
#define SCREEN_W 1280
#define SCREEN_H 720
#if DOOMGENERIC_RESX > SCREEN_W || DOOMGENERIC_RESY > SCREEN_H
#  error "DOOMGENERIC_RESX x DOOMGENERIC_RESY does not fit in 1280x720"
#endif
#if DOOMGENERIC_RESX != 960 || DOOMGENERIC_RESY != 600
#  warning "Define DOOMGENERIC_RESX=960 and DOOMGENERIC_RESY=600 (Doom scaled x3)"
#endif
#define FB_COUNT   2                       /* = "Frame Buffers" in the VDMA  */

/* Doom image (DOOMGENERIC_RESX x RESY) centred in the framebuffer */
#define OFF_X      ((SCREEN_W - DOOMGENERIC_RESX) / 2)
#define OFF_Y      ((SCREEN_H - DOOMGENERIC_RESY) / 2)

/*
 * Colour order.
 * doomgeneric writes 0x00RRGGBB. The AXI4-Stream Video standard (UG934) and
 * rgb2dvi expect tdata = {R[23:16], B[15:8], G[7:0]}. If the colours look
 * wrong on your monitor, change this macro (e.g. to just (p)).
 */
#define SWIZZLE(p) (((p) & 0x00FF0000u) | (((p) & 0x000000FFu) << 8) | (((p) >> 8) & 0x000000FFu))

/* ------------------------------------------------------------------------ */
/*  AXI VDMA (registers, PG020) — no driver, so it works with any version    */
/* ------------------------------------------------------------------------ */

#define VDMA_MM2S_CR          0x00
#define VDMA_MM2S_SR          0x04
#define VDMA_PARK_PTR         0x28
#define VDMA_MM2S_VSIZE       0x50
#define VDMA_MM2S_HSIZE       0x54
#define VDMA_MM2S_FRMDLY_STR  0x58
#define VDMA_MM2S_ADDR(n)     (0x5C + 4 * (n))

#define VDMA_CR_RS            (1u << 0)    /* Run/Stop                       */
#define VDMA_CR_CIRCULAR      (1u << 1)    /* 1 = circular, 0 = park         */
#define VDMA_CR_RESET         (1u << 2)

static uint32_t framebuffer[FB_COUNT][SCREEN_W * SCREEN_H] __attribute__((aligned(64)));
static int      back_fb = 1;               /* the one the CPU draws into     */

static void vdma_init(void)
{
    xil_printf("VDMA: accessing 0x%08x (if it hangs here: PL not programmed or no ps7_post_config)...\r\n",
               (unsigned)VDMA_BASEADDR);
    xil_printf("VDMA: CR=0x%08x SR=0x%08x\r\n", (unsigned)Xil_In32(VDMA_BASEADDR + VDMA_MM2S_CR),
               (unsigned)Xil_In32(VDMA_BASEADDR + VDMA_MM2S_SR));

    /* Soft reset (with a timeout: it never ends if one of the VDMA clocks is missing) */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_CR, VDMA_CR_RESET);
    for (int i = 0; Xil_In32(VDMA_BASEADDR + VDMA_MM2S_CR) & VDMA_CR_RESET; i++) {
        if (i > 1000000) {
            xil_printf("VDMA: reset does not complete. Check the VDMA clocks and resets.\r\n");
            break;
        }
    }

    memset(framebuffer, 0, sizeof(framebuffer));
    Xil_DCacheFlushRange((UINTPTR)framebuffer, sizeof(framebuffer));

    /* Park mode, showing buffer 0 */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_CR, VDMA_CR_RS);
    Xil_Out32(VDMA_BASEADDR + VDMA_PARK_PTR, 0);

    for (int i = 0; i < FB_COUNT; i++)
        Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_ADDR(i), (uint32_t)(UINTPTR)framebuffer[i]);

    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_FRMDLY_STR, SCREEN_W * 4);   /* stride (bytes)       */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_HSIZE,      SCREEN_W * 4);   /* bytes per line       */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_VSIZE,      SCREEN_H);       /* writing VSIZE starts */

    xil_printf("VDMA: %dx%d, %d buffers at 0x%08x, SR=0x%08x\r\n", SCREEN_W, SCREEN_H, FB_COUNT,
               (unsigned)(UINTPTR)framebuffer, (unsigned)Xil_In32(VDMA_BASEADDR + VDMA_MM2S_SR));
}

/* ------------------------------------------------------------------------ */
/*  Time                                                                     */
/* ------------------------------------------------------------------------ */

static XTime t0;

uint32_t DG_GetTicksMs(void)
{
    XTime now;
    XTime_GetTime(&now);
    return (uint32_t)((now - t0) / (COUNTS_PER_SECOND / 1000));
}

void DG_SleepMs(uint32_t ms)
{
    uint32_t end = DG_GetTicksMs() + ms;
    while ((int32_t)(DG_GetTicksMs() - end) < 0) { }
}

/* ------------------------------------------------------------------------ */
/*  Keyboard event queue                                                     */
/* ------------------------------------------------------------------------ */

#define KEYQ_SIZE 64
static struct { uint8_t pressed, key; } keyq[KEYQ_SIZE];
static unsigned keyq_r, keyq_w;

static void key_push(int pressed, uint8_t key)
{
    unsigned next = (keyq_w + 1) % KEYQ_SIZE;
    if (next == keyq_r) return;                 /* queue full: event dropped */
    keyq[keyq_w].pressed = (uint8_t)pressed;
    keyq[keyq_w].key     = key;
    keyq_w = next;
}

/* --- Terminal mode: simulated release after a while without auto-repeat --- */

#define TERM_RELEASE_MS 180    /* > typical auto-repeat interval (~30 ms) */
#define TERM_SLOTS      8
static struct { uint8_t key; uint8_t used; uint32_t deadline; } held[TERM_SLOTS];

static uint8_t term_map(uint8_t c)
{
    switch (c) {
    case 'w': case 'W': return KEY_UPARROW;
    case 's': case 'S': return KEY_DOWNARROW;
    case 'a': case 'A': return KEY_LEFTARROW;
    case 'd': case 'D': return KEY_RIGHTARROW;
    case 'q': case 'Q': return KEY_STRAFE_L;
    case 'e': case 'E': return KEY_STRAFE_R;
    case ' ':           return KEY_USE;
    case 'f': case 'F': return KEY_FIRE;
    case '\r': case '\n': return KEY_ENTER;
    case 0x1B:          return KEY_ESCAPE;
    case 0x08: case 0x7F: return KEY_BACKSPACE;
    case '\t':          return KEY_TAB;
    default:            return (c >= 0x20 && c < 0x7F) ? c : 0;
    }
}

/* Presses k and releases it TERM_RELEASE_MS later (repeats extend the hold) */
static void hold_key(uint8_t k)
{
    if (!k) return;
    uint32_t now = DG_GetTicksMs();

    for (int i = 0; i < TERM_SLOTS; i++)          /* auto-repeat: just extend */
        if (held[i].used && held[i].key == k) { held[i].deadline = now + TERM_RELEASE_MS; return; }

    for (int i = 0; i < TERM_SLOTS; i++)
        if (!held[i].used) {
            held[i].used = 1; held[i].key = k; held[i].deadline = now + TERM_RELEASE_MS;
            key_push(1, k);
            return;
        }
}

static void term_key(uint8_t c)
{
    hold_key(term_map(c));
}

static void term_release_expired(void)
{
    uint32_t now = DG_GetTicksMs();
    for (int i = 0; i < TERM_SLOTS; i++)
        if (held[i].used && (int32_t)(now - held[i].deadline) >= 0) {
            held[i].used = 0;
            key_push(0, held[i].key);
        }
}

/* --- UART (registers from xuartps_hw.h, valid in every version) ----------- */

#define UART_SR_OFFSET    0x2C
#define UART_FIFO_OFFSET  0x30
#define UART_SR_RXEMPTY   (1u << 1)

#define PKT_HEADER 0xFA

static void uart_poll(void)
{
    static enum { IDLE, GOT_HDR, GOT_STATE } st = IDLE;
    static uint8_t pressed;

    while (!(Xil_In32(UART_BASEADDR + UART_SR_OFFSET) & UART_SR_RXEMPTY)) {
        uint8_t b = (uint8_t)Xil_In32(UART_BASEADDR + UART_FIFO_OFFSET);

        switch (st) {
        case IDLE:
            if (b == PKT_HEADER) st = GOT_HDR;
            else                 term_key(b);           /* terminal mode */
            break;
        case GOT_HDR:
            if (b <= 1) { pressed = b; st = GOT_STATE; }
            else        { st = (b == PKT_HEADER) ? GOT_HDR : IDLE; }   /* resync */
            break;
        case GOT_STATE:
            key_push(pressed, b);
            st = IDLE;
            break;
        }
    }
    term_release_expired();
}

/* --- On-board buttons (optional) ------------------------------------------ */

#ifdef BTN_GPIO_BASEADDR
static void buttons_poll(void)
{
    static const uint8_t btn_key[4] = { KEY_FIRE, KEY_USE, KEY_ENTER, KEY_ESCAPE };
    static uint32_t prev;
    uint32_t now = Xil_In32(BTN_GPIO_BASEADDR) & 0xF;   /* GPIO_DATA, channel 1 */
    uint32_t diff = now ^ prev;
    for (int i = 0; i < 4; i++)
        if (diff & (1u << i))
            key_push((now >> i) & 1, btn_key[i]);
    prev = now;
}
#endif

int DG_GetKey(int *pressed, unsigned char *key)
{
    uart_poll();
#ifdef BTN_GPIO_BASEADDR
    buttons_poll();
#endif
    if (keyq_r == keyq_w) return 0;
    *pressed = keyq[keyq_r].pressed;
    *key     = keyq[keyq_r].key;
    keyq_r   = (keyq_r + 1) % KEYQ_SIZE;
    return 1;
}

/* ------------------------------------------------------------------------ */
/*  Video                                                                    */
/* ------------------------------------------------------------------------ */

void DG_Init(void)
{
    XTime_GetTime(&t0);
    vdma_init();
}

void DG_DrawFrame(void)
{
    uint32_t       *dst = &framebuffer[back_fb][OFF_Y * SCREEN_W + OFF_X];
    const uint32_t *src = DG_ScreenBuffer;

    for (int y = 0; y < DOOMGENERIC_RESY; y++) {
        for (int x = 0; x < DOOMGENERIC_RESX; x++)
            dst[x] = SWIZZLE(src[x]);
        dst += SCREEN_W;
        src += DOOMGENERIC_RESX;
    }

    /* The VDMA reads DDR without going through the L1/L2 caches: flush them */
    Xil_DCacheFlushRange((UINTPTR)&framebuffer[back_fb][OFF_Y * SCREEN_W],
                         DOOMGENERIC_RESY * SCREEN_W * 4);

    /* Show this buffer from the next frame on, and draw into the other one */
    Xil_Out32(VDMA_BASEADDR + VDMA_PARK_PTR, (uint32_t)back_fb);
    back_fb = (back_fb + 1) % FB_COUNT;

    /* Diagnostics: is the VDMA actually delivering frames to the video chain?
     *  SR bit 12 (FrmCntIrq) is set when the VDMA completes a frame.
     *  "reading" = buffer the VDMA is really reading (RdFrmStore). */
    static unsigned frame_no;
    frame_no++;
    if ((frame_no >= 100 && frame_no <= 104) || (frame_no % 2000) == 0) {
        uint32_t sr = Xil_In32(VDMA_BASEADDR + VDMA_MM2S_SR);
        uint32_t pp = Xil_In32(VDMA_BASEADDR + VDMA_PARK_PTR);
        xil_printf("VDMA frame %u: SR=0x%08x  requested=%u reading=%u  -> %s\r\n",
                   frame_no, (unsigned)sr, (unsigned)(pp & 0x1F), (unsigned)((pp >> 16) & 0x1F),
                   (sr & 0x70) ? "VDMA ERROR" :
                   (sr & (1u << 12)) ? "frames flowing OK" : "video is NOT consuming frames");
    }
}

void DG_SetWindowTitle(const char *title)
{
    xil_printf("== %s ==\r\n", title);
}

/* ------------------------------------------------------------------------ */
/*  main                                                                     */
/* ------------------------------------------------------------------------ */

int zynq_fs_init(void);          /* zynq_syscalls.c */

int main(void)
{
    xil_printf("\r\n*** Bare-metal DOOM for PYNQ-Z2 ***\r\n");

    if (zynq_fs_init() != 0) {
        xil_printf("ERROR: could not mount the SD card (FAT32).\r\n");
        for (;;) { }
    }

    /* Optional extra arguments: file doomargs.txt on the SD card,
     * e.g. "-iwad doom2.wad -skill 3 -warp 1 1" */
    xil_printf("SD card mounted.\r\n");

    static char *argv[3] = { "doom", NULL, NULL };
    int argc = 1;
    FILE *f = fopen("doomargs.txt", "r");
    if (f) { fclose(f); argv[argc++] = "@doomargs.txt"; }

    /* Without -iwad, Doom looks for doom.wad, doom2.wad, doom1.wad, freedoom1.wad...
     * in the root of the SD card. */
    xil_printf("Starting Doom (argc=%d)...\r\n", argc);
    doomgeneric_Create(argc, argv);

    for (;;)
        doomgeneric_Tick();
}
