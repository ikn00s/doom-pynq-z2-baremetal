/*
 * zynq_audio.c — PYNQ-Z2 audio: ADAU1761 codec (I2C over EMIO) + AXI4-Stream FIFO -> i2s_tx
 *
 * Required hardware (see the lab guide, Stage 1, section 1.8):
 *   - PS7 with I2C 0 over EMIO, routed to the codec pins (U9/T9).
 *   - AXI4-Stream FIFO (axi_fifo_mm_s) with TX FIFO -> i2s_tx.v module
 * If the hardware is not in xparameters.h, everything builds as "no audio"
 * and Doom runs silently.
 *
 * Codec configuration sequence based on the PYNQ audio_adau1761 driver,
 * replacing the PLL with direct MCLK (12.5 MHz = 256 x 48.828 kHz, generated in the PL).
 */

#include <stdio.h>
#include <stdint.h>
#include "xparameters.h"
#include "xil_io.h"
#include "xil_printf.h"
#include "zynq_audio.h"

#if defined(XPAR_AXI_FIFO_MM_S_0_BASEADDR)
#  define AUDIO_FIFO_BASEADDR XPAR_AXI_FIFO_MM_S_0_BASEADDR
#elif defined(XPAR_AXI_FIFO_0_BASEADDR)
#  define AUDIO_FIFO_BASEADDR XPAR_AXI_FIFO_0_BASEADDR
#endif

#if defined(AUDIO_FIFO_BASEADDR) && defined(XPAR_XIICPS_0_BASEADDR)
#define ZYNQ_AUDIO_HW 1
#include "xiicps.h"
#endif

#ifdef ZYNQ_AUDIO_HW

#define FIFO_BASE   AUDIO_FIFO_BASEADDR
#define FIFO_ISR    0x00
#define FIFO_TDFR   0x08      /* transmit FIFO reset (write 0xA5)             */
#define FIFO_TDFV   0x0C      /* free slots (words)                            */
#define FIFO_TDFD   0x10      /* write data                                    */
#define FIFO_TLR    0x14      /* packet length in bytes -> sends the packet    */
#define FIFO_SRR    0x28      /* core reset (0xA5)                             */

#define CODEC_ADDR  0x3B      /* ADDR1:ADDR0 = 11 (driven by i2s_tx.v)         */

static XIicPs iic;
static int    audio_ok;
static int    fifo_capacity;

static int codec_write(uint8_t reg, uint8_t val)
{
    uint8_t buf[3] = { 0x40, reg, val };
    int st = XIicPs_MasterSendPolled(&iic, buf, 3, CODEC_ADDR);
    while (XIicPs_BusIsBusy(&iic)) { }
    return st;
}

static int codec_read(uint8_t reg, uint8_t *val)
{
    uint8_t addr[2] = { 0x40, reg };
    if (XIicPs_MasterSendPolled(&iic, addr, 2, CODEC_ADDR) != XST_SUCCESS) return -1;
    while (XIicPs_BusIsBusy(&iic)) { }
    if (XIicPs_MasterRecvPolled(&iic, val, 1, CODEC_ADDR) != XST_SUCCESS) return -1;
    while (XIicPs_BusIsBusy(&iic)) { }
    return 0;
}

int audio_init(void)
{
    XIicPs_Config *cfg;
#ifdef SDT
    cfg = XIicPs_LookupConfig(XPAR_XIICPS_0_BASEADDR);
#else
    cfg = XIicPs_LookupConfig(XPAR_XIICPS_0_DEVICE_ID);
#endif
    if (!cfg || XIicPs_CfgInitialize(&iic, cfg, cfg->BaseAddress) != XST_SUCCESS) {
        xil_printf("AUDIO: could not initialise I2C\r\n");
        return -1;
    }
    XIicPs_SetSClk(&iic, 100000);

    /* R0: core clock = direct MCLK, 256 x fs, core enabled */
    if (codec_write(0x00, 0x01) != XST_SUCCESS) {
        xil_printf("AUDIO: codec not responding on I2C (0x%02x)\r\n", CODEC_ADDR);
        return -1;
    }
    uint8_t r0 = 0;
    codec_read(0x00, &r0);
    xil_printf("AUDIO: ADAU1761 codec detected (R0=0x%02x)\r\n", r0);

    codec_write(0xF9, 0x7F);   /* R65 clock enable 0: all blocks              */
    codec_write(0xFA, 0x03);   /* R66 clock enable 1: clock generators        */
    codec_write(0x15, 0x00);   /* R15 serial port: slave                      */
    codec_write(0x16, 0x00);   /* R16 64 BCLK per frame, I2S format           */
    codec_write(0x17, 0x00);   /* R17 fs = base (48.828 kHz)                  */
    codec_write(0x1C, 0x21);   /* R22 Mixer3 (left): on, left DAC -> 0 dB     */
    codec_write(0x1D, 0x00);   /* R23                                          */
    codec_write(0x1E, 0x41);   /* R24 Mixer4 (right): on, right DAC -> 0 dB   */
    codec_write(0x1F, 0x00);   /* R25                                          */
    codec_write(0x23, 0xE7);   /* R29 left headphone: 0 dB, unmuted, on       */
    codec_write(0x24, 0xE7);   /* R30 right headphone                         */
    codec_write(0x29, 0x03);   /* R35 playback power: left + right            */
    codec_write(0x2A, 0x03);   /* R36 left + right DAC enabled                */
    codec_write(0xF2, 0x01);   /* R58 serial input -> DAC                     */
    codec_write(0xF3, 0x01);   /* R59                                          */
    codec_write(0xF5, 0x01);   /* R61 DSP enable                              */
    codec_write(0xF6, 0x01);   /* R62 DSP run                                 */

    /* FIFO */
    Xil_Out32(FIFO_BASE + FIFO_SRR,  0xA5);
    Xil_Out32(FIFO_BASE + FIFO_TDFR, 0xA5);
    Xil_Out32(FIFO_BASE + FIFO_ISR,  0xFFFFFFFF);
    fifo_capacity = (int)Xil_In32(FIFO_BASE + FIFO_TDFV);
    xil_printf("AUDIO: FIFO of %d samples, fs = %d Hz\r\n", fifo_capacity, AUDIO_RATE);

    audio_ok = (fifo_capacity > 0);
    return audio_ok ? 0 : -1;
}

int audio_fill_level(void)
{
    if (!audio_ok) return 0;
    return fifo_capacity - (int)Xil_In32(FIFO_BASE + FIFO_TDFV);
}

int audio_capacity(void) { return fifo_capacity; }

void audio_write(const uint32_t *frames, int n)
{
    if (!audio_ok || n <= 0) return;
    for (int i = 0; i < n; i++)
        Xil_Out32(FIFO_BASE + FIFO_TDFD, frames[i]);
    Xil_Out32(FIFO_BASE + FIFO_TLR, (uint32_t)n * 4);
}

#else  /* no audio hardware */

int  audio_init(void)       { xil_printf("AUDIO: hardware not present, Doom runs silently\r\n"); return -1; }
int  audio_fill_level(void) { return 0; }
int  audio_capacity(void)   { return 0; }
void audio_write(const uint32_t *frames, int n) { (void)frames; (void)n; }

#endif
