#ifndef ZYNQ_AUDIO_H
#define ZYNQ_AUDIO_H
#include <stdint.h>

/* fs = 100 MHz / 2048 (lo genera i2s_tx.v) */
#define AUDIO_RATE 48828

/* Cada trama: [31:16] = izquierdo, [15:0] = derecho, int16 */
int  audio_init(void);                          /* 0 = ok, -1 = sin audio */
int  audio_fill_level(void);                    /* muestras pendientes en el FIFO */
int  audio_capacity(void);
void audio_write(const uint32_t *frames, int n);

#endif
