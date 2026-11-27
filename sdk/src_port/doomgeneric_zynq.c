/*
 * doomgeneric_zynq.c — Port bare-metal de doomgeneric para PYNQ-Z2 (Zynq-7020)
 *
 *  Vídeo : AXI VDMA (solo MM2S) -> Subset Converter -> AXI4-Stream to Video Out
 *          -> rgb2dvi -> HDMI OUT. 1280x720@60 (720p), doble buffer en modo "park"
 *          (cambio de buffer en el borde de frame => sin tearing).
 *  Tiempo: Global Timer del Cortex-A9 (XTime_GetTime).
 *  Teclas: UART0 (la misma del printf). Dos modos simultáneos:
 *            1) Protocolo binario [0xFA, pressed, keycode] enviado por
 *               keybridge.py (pulsar/soltar reales, varias teclas a la vez).
 *            2) Terminal normal (PuTTY/TeraTerm): WASD/espacio/f/Enter/Esc,
 *               con "soltar" simulado. Útil para la primera prueba.
 *          Opcional: botones BTN0-3 de la placa vía AXI GPIO.
 *  Ficheros: el WAD, la config y las partidas guardadas viven en la SD
 *            (FAT32) gracias a zynq_syscalls.c (newlib -> FatFs).
 *
 *  SDK 2018.2 (o Vitis): BSP standalone + librería xilffs (use_lfn = true).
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
/*  Configuración — revisa los nombres en tu xparameters.h                   */
/* ------------------------------------------------------------------------ */

#ifndef VDMA_BASEADDR
#  if defined(XPAR_AXI_VDMA_0_BASEADDR)
#    define VDMA_BASEADDR XPAR_AXI_VDMA_0_BASEADDR
#  elif defined(XPAR_XAXIVDMA_0_BASEADDR)
#    define VDMA_BASEADDR XPAR_XAXIVDMA_0_BASEADDR
#  else
#    error "Define VDMA_BASEADDR con la dirección de tu AXI VDMA (mira xparameters.h)"
#  endif
#endif

/* UART de consola: PS UART0 (MIO 14/15) en la PYNQ-Z2 */
#ifndef UART_BASEADDR
#  if defined(STDIN_BASEADDRESS)
#    define UART_BASEADDR STDIN_BASEADDRESS
#  else
#    define UART_BASEADDR 0xE0000000U   /* UART0 */
#  endif
#endif

/* Botones de la placa (opcional). Si añades un AXI GPIO de 4 bits conectado a
 * btns_4bits, descomenta o define BTN_GPIO_BASEADDR en las opciones del
 * compilador, p. ej. -DBTN_GPIO_BASEADDR=XPAR_AXI_GPIO_0_BASEADDR             */
/* #define BTN_GPIO_BASEADDR XPAR_AXI_GPIO_0_BASEADDR */

/* Salida de vídeo: 1280x720@60 (720p, pixel clock 74,25 MHz).
 * Doom se dibuja a DOOMGENERIC_RESX x DOOMGENERIC_RESY (960x600 = 320x200 x3,
 * definidos como símbolos del compilador) y se centra en el framebuffer. */
#define SCREEN_W 1280
#define SCREEN_H 720
#if DOOMGENERIC_RESX > SCREEN_W || DOOMGENERIC_RESY > SCREEN_H
#  error "DOOMGENERIC_RESX x DOOMGENERIC_RESY no cabe en 1280x720"
#endif
#if DOOMGENERIC_RESX != 960 || DOOMGENERIC_RESY != 600
#  warning "Define DOOMGENERIC_RESX=960 y DOOMGENERIC_RESY=600 (Doom escalado x3)"
#endif
#define FB_COUNT   2                       /* = "Frame Buffers" en el VDMA   */

/* Imagen de Doom (DOOMGENERIC_RESX x RESY) centrada en el framebuffer */
#define OFF_X      ((SCREEN_W - DOOMGENERIC_RESX) / 2)
#define OFF_Y      ((SCREEN_H - DOOMGENERIC_RESY) / 2)

/*
 * Orden de color.
 * doomgeneric escribe 0x00RRGGBB. El estándar AXI4-Stream Video (UG934) y
 * rgb2dvi esperan tdata = {R[23:16], B[15:8], G[7:0]}. Si en tu monitor los
 * colores salen cambiados, cambia esta macro (p. ej. por (p) a secas).
 */
#define SWIZZLE(p) (((p) & 0x00FF0000u) | (((p) & 0x000000FFu) << 8) | (((p) >> 8) & 0x000000FFu))

/* ------------------------------------------------------------------------ */
/*  AXI VDMA (registros, PG020) — sin driver para no depender de la versión  */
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
static int      back_fb = 1;               /* el que pinta la CPU             */

static void vdma_init(void)
{
    xil_printf("VDMA: accediendo a 0x%08x (si se cuelga aqui: FPGA sin programar o sin ps7_post_config)...\r\n",
               (unsigned)VDMA_BASEADDR);
    xil_printf("VDMA: CR=0x%08x SR=0x%08x\r\n", (unsigned)Xil_In32(VDMA_BASEADDR + VDMA_MM2S_CR),
               (unsigned)Xil_In32(VDMA_BASEADDR + VDMA_MM2S_SR));

    /* Reset suave (con timeout: no termina si algun reloj del VDMA no llega) */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_CR, VDMA_CR_RESET);
    for (int i = 0; Xil_In32(VDMA_BASEADDR + VDMA_MM2S_CR) & VDMA_CR_RESET; i++) {
        if (i > 1000000) {
            xil_printf("VDMA: el reset no termina. Revisa relojes y resets del VDMA.\r\n");
            break;
        }
    }

    memset(framebuffer, 0, sizeof(framebuffer));
    Xil_DCacheFlushRange((UINTPTR)framebuffer, sizeof(framebuffer));

    /* Modo park, mostrando el buffer 0 */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_CR, VDMA_CR_RS);
    Xil_Out32(VDMA_BASEADDR + VDMA_PARK_PTR, 0);

    for (int i = 0; i < FB_COUNT; i++)
        Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_ADDR(i), (uint32_t)(UINTPTR)framebuffer[i]);

    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_FRMDLY_STR, SCREEN_W * 4);   /* stride (bytes) */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_HSIZE,      SCREEN_W * 4);   /* bytes por línea */
    Xil_Out32(VDMA_BASEADDR + VDMA_MM2S_VSIZE,      SCREEN_H);       /* escribir VSIZE arranca */

    xil_printf("VDMA: %dx%d, %d buffers en 0x%08x, SR=0x%08x\r\n", SCREEN_W, SCREEN_H, FB_COUNT,
               (unsigned)(UINTPTR)framebuffer, (unsigned)Xil_In32(VDMA_BASEADDR + VDMA_MM2S_SR));
}

/* ------------------------------------------------------------------------ */
/*  Tiempo                                                                   */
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
/*  Cola de eventos de teclado                                               */
/* ------------------------------------------------------------------------ */

#define KEYQ_SIZE 64
static struct { uint8_t pressed, key; } keyq[KEYQ_SIZE];
static unsigned keyq_r, keyq_w;

static void key_push(int pressed, uint8_t key)
{
    unsigned next = (keyq_w + 1) % KEYQ_SIZE;
    if (next == keyq_r) return;                 /* cola llena: se descarta */
    keyq[keyq_w].pressed = (uint8_t)pressed;
    keyq[keyq_w].key     = key;
    keyq_w = next;
}

/* --- Modo terminal: "soltar" simulado tras un tiempo sin repetición ------- */

#define TERM_RELEASE_MS 180    /* > retardo de autorrepetición típico (~30 ms) */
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

/* Pulsa k y lo suelta TERM_RELEASE_MS después (si se repite, se alarga) */
static void hold_key(uint8_t k)
{
    if (!k) return;
    uint32_t now = DG_GetTicksMs();

    for (int i = 0; i < TERM_SLOTS; i++)          /* autorrepetición: solo alargar */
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

/* --- UART (registros de xuartps_hw.h, válidos en todas las versiones) ----- */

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
            else                 term_key(b);           /* modo terminal */
            break;
        case GOT_HDR:
            if (b <= 1) { pressed = b; st = GOT_STATE; }
            else        { st = (b == PKT_HEADER) ? GOT_HDR : IDLE; }   /* resincroniza */
            break;
        case GOT_STATE:
            key_push(pressed, b);
            st = IDLE;
            break;
        }
    }
    term_release_expired();
}

/* --- Botones de la placa (opcional) --------------------------------------- */

#ifdef BTN_GPIO_BASEADDR
static void buttons_poll(void)
{
    static const uint8_t btn_key[4] = { KEY_FIRE, KEY_USE, KEY_ENTER, KEY_ESCAPE };
    static uint32_t prev;
    uint32_t now = Xil_In32(BTN_GPIO_BASEADDR) & 0xF;   /* GPIO_DATA, canal 1 */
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
/*  Vídeo                                                                    */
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

    /* El VDMA lee de DDR sin pasar por la caché L1/L2: hay que volcarla */
    Xil_DCacheFlushRange((UINTPTR)&framebuffer[back_fb][OFF_Y * SCREEN_W],
                         DOOMGENERIC_RESY * SCREEN_W * 4);

    /* Mostrar este buffer a partir del siguiente frame y pintar en el otro */
    Xil_Out32(VDMA_BASEADDR + VDMA_PARK_PTR, (uint32_t)back_fb);
    back_fb = (back_fb + 1) % FB_COUNT;

    /* Diagnóstico: ¿el VDMA consigue entregar frames a la cadena de vídeo?
     *  SR bit 12 (FrmCntIrq) se pone a 1 cuando el VDMA completa un frame.
     *  "leyendo" = buffer que el VDMA está leyendo de verdad (RdFrmStore). */
    static unsigned frame_no;
    frame_no++;
    if ((frame_no >= 100 && frame_no <= 104) || (frame_no % 2000) == 0) {
        uint32_t sr = Xil_In32(VDMA_BASEADDR + VDMA_MM2S_SR);
        uint32_t pp = Xil_In32(VDMA_BASEADDR + VDMA_PARK_PTR);
        xil_printf("VDMA frame %u: SR=0x%08x  pedido=%u leyendo=%u  -> %s\r\n",
                   frame_no, (unsigned)sr, (unsigned)(pp & 0x1F), (unsigned)((pp >> 16) & 0x1F),
                   (sr & 0x70) ? "ERROR en el VDMA" :
                   (sr & (1u << 12)) ? "frames saliendo OK" : "el video NO consume frames");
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
    xil_printf("\r\n*** DOOM bare-metal para PYNQ-Z2 ***\r\n");

    if (zynq_fs_init() != 0) {
        xil_printf("ERROR: no se pudo montar la SD (FAT32).\r\n");
        for (;;) { }
    }

    /* Argumentos extra opcionales: fichero doomargs.txt en la SD,
     * p. ej. "-iwad doom2.wad -skill 3 -warp 1 1" */
    xil_printf("SD montada.\r\n");

    static char *argv[3] = { "doom", NULL, NULL };
    int argc = 1;
    FILE *f = fopen("doomargs.txt", "r");
    if (f) { fclose(f); argv[argc++] = "@doomargs.txt"; }

    /* Sin -iwad, Doom busca solo doom.wad, doom2.wad, doom1.wad, freedoom1.wad...
     * en la raíz de la SD. */
    xil_printf("Arrancando Doom (argc=%d)...\r\n", argc);
    doomgeneric_Create(argc, argv);

    for (;;)
        doomgeneric_Tick();
}
