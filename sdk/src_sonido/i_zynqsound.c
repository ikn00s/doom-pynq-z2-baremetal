/*
 * i_zynqsound.c — Módulo de sonido de doomgeneric para la PYNQ-Z2 (bare-metal)
 *
 *  - Efectos (SFX): mezclador software de 16 canales, 8 bits/11 kHz del WAD
 *    -> 16 bits estéreo a 48.828 kHz con interpolación lineal, volumen y
 *    panorama. Se rellena el FIFO de audio en cada tic (I_UpdateSound).
 *  - Música: módulo vacío (silencio) de momento.
 *
 * Requiere compilar todo el proyecto con el símbolo FEATURE_SOUND.
 */

#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#include "doomtype.h"
#include "i_sound.h"
#include "m_misc.h"
#include "w_wad.h"
#include "z_zone.h"
#include "deh_str.h"

#include "zynq_audio.h"

/* Variables que m_config.c / i_sound.c esperan con FEATURE_SOUND */
int   use_libsamplerate   = 0;
float libsamplerate_scale = 0.65f;

#define NUM_CHANNELS    16
#define LATENCY_MS      60                       /* audio en cola en el FIFO */
#define MIX_MAX         4096

typedef struct {
    uint8_t  *data;          /* muestras 8 bits sin signo */
    uint32_t  length;
    uint32_t  rate;
} zsfx_t;

typedef struct {
    const zsfx_t *sfx;
    uint64_t      pos;       /* posición 32.16 en muestras de origen */
    uint32_t      step;      /* incremento 16.16 por muestra de salida */
    int           lvol, rvol;/* 0..254 */
    int           active;
} zchan_t;

static zchan_t  channels[NUM_CHANNELS];
static boolean  use_prefix;
static boolean  sound_ok;
static uint32_t mixbuf[MIX_MAX];

/* --------------------------------------------------------------------- */

static void GetSfxLumpName(sfxinfo_t *sfx, char *buf, size_t buf_len)
{
    if (sfx->link != NULL)
        sfx = sfx->link;

    if (use_prefix)
        M_snprintf(buf, buf_len, "ds%s", DEH_String(sfx->name));
    else
        M_StringCopy(buf, DEH_String(sfx->name), buf_len);
}

/* Formato DMX: 0x0003, rate (16b), longitud (32b), 16 bytes de relleno,
 * muestras, 16 bytes de relleno. */
static boolean CacheSFX(sfxinfo_t *sfxinfo)
{
    int lumpnum = sfxinfo->lumpnum;
    if (lumpnum < 0) return false;

    byte    *data    = W_CacheLumpNum(lumpnum, PU_STATIC);
    unsigned lumplen = W_LumpLength(lumpnum);

    if (lumplen < 8 || data[0] != 0x03 || data[1] != 0x00) {
        W_ReleaseLumpNum(lumpnum);
        return false;
    }

    unsigned rate   = (data[3] << 8) | data[2];
    unsigned length = (data[7] << 24) | (data[6] << 16) | (data[5] << 8) | data[4];

    if (length > lumplen - 8 || length <= 48 || rate == 0) {
        W_ReleaseLumpNum(lumpnum);
        return false;
    }

    zsfx_t *s = malloc(sizeof(zsfx_t));
    s->length = length - 32;
    s->rate   = rate;
    s->data   = malloc(s->length);
    memcpy(s->data, data + 8 + 16, s->length);

    sfxinfo->driver_data = s;
    W_ReleaseLumpNum(lumpnum);
    return true;
}

static void SetVolume(zchan_t *c, int vol, int sep)
{
    /* Igual que Chocolate Doom: vol 0..127, sep 0..254 */
    c->lvol = ((254 - sep) * vol) / 127;
    c->rvol = (sep * vol) / 127;
}

/* --------------------------------------------------------------------- */

static boolean Zynq_Init(boolean use_sfx_prefix)
{
    use_prefix = use_sfx_prefix;
    memset(channels, 0, sizeof(channels));
    sound_ok = (audio_init() == 0);
    return sound_ok;
}

static void Zynq_Shutdown(void)
{
    sound_ok = false;
}

static int Zynq_GetSfxLumpNum(sfxinfo_t *sfx)
{
    char namebuf[9];
    GetSfxLumpName(sfx, namebuf, sizeof(namebuf));
    return W_GetNumForName(namebuf);
}

static void Zynq_Update(void)
{
    if (!sound_ok) return;

    int target = (AUDIO_RATE * LATENCY_MS) / 1000;
    if (target > audio_capacity() - 64) target = audio_capacity() - 64;

    int n = target - audio_fill_level();
    if (n <= 0) return;
    if (n > MIX_MAX) n = MIX_MAX;

    for (int i = 0; i < n; i++) {
        int32_t l = 0, r = 0;

        for (int c = 0; c < NUM_CHANNELS; c++) {
            zchan_t *ch = &channels[c];
            if (!ch->active) continue;

            uint32_t idx = (uint32_t)(ch->pos >> 16);
            if (idx >= ch->sfx->length) { ch->active = 0; continue; }

            int32_t s0 = ((int32_t)ch->sfx->data[idx] - 128) << 8;
            int32_t s1 = (idx + 1 < ch->sfx->length)
                       ? ((int32_t)ch->sfx->data[idx + 1] - 128) << 8 : s0;
            int32_t frac = (int32_t)(ch->pos & 0xFFFF);
            int32_t s = s0 + (((s1 - s0) * frac) >> 16);

            l += (s * ch->lvol) >> 8;
            r += (s * ch->rvol) >> 8;
            ch->pos += ch->step;
        }

        if (l >  32767) l =  32767; else if (l < -32768) l = -32768;
        if (r >  32767) r =  32767; else if (r < -32768) r = -32768;
        mixbuf[i] = ((uint32_t)(uint16_t)l << 16) | (uint16_t)r;
    }

    audio_write(mixbuf, n);
}

static void Zynq_UpdateSoundParams(int channel, int vol, int sep)
{
    if (channel < 0 || channel >= NUM_CHANNELS) return;
    SetVolume(&channels[channel], vol, sep);
}

static int Zynq_StartSound(sfxinfo_t *sfxinfo, int channel, int vol, int sep)
{
    if (!sound_ok || channel < 0 || channel >= NUM_CHANNELS) return -1;

    if (sfxinfo->driver_data == NULL && !CacheSFX(sfxinfo))
        return -1;

    zchan_t *c = &channels[channel];
    c->active = 0;
    c->sfx    = (const zsfx_t *)sfxinfo->driver_data;
    c->pos    = 0;
    c->step   = (uint32_t)(((uint64_t)c->sfx->rate << 16) / AUDIO_RATE);
    SetVolume(c, vol, sep);
    c->active = 1;
    return channel;
}

static void Zynq_StopSound(int channel)
{
    if (channel >= 0 && channel < NUM_CHANNELS)
        channels[channel].active = 0;
}

static boolean Zynq_SoundIsPlaying(int channel)
{
    if (channel < 0 || channel >= NUM_CHANNELS) return false;
    return channels[channel].active;
}

static void Zynq_CacheSounds(sfxinfo_t *sounds, int num_sounds)
{
    char namebuf[9];
    int  ok = 0;
    for (int i = 0; i < num_sounds; i++) {
        GetSfxLumpName(&sounds[i], namebuf, sizeof(namebuf));
        sounds[i].lumpnum = W_CheckNumForName(namebuf);
        if (sounds[i].lumpnum != -1 && sounds[i].driver_data == NULL && CacheSFX(&sounds[i]))
            ok++;
    }
    printf("I_Zynq: %d efectos de sonido cargados\n", ok);
}

static snddevice_t sound_devices[] = {
    SNDDEVICE_SB, SNDDEVICE_PAS, SNDDEVICE_GUS,
    SNDDEVICE_WAVEBLASTER, SNDDEVICE_SOUNDCANVAS, SNDDEVICE_AWE32,
};

sound_module_t DG_sound_module = {
    sound_devices,
    sizeof(sound_devices) / sizeof(*sound_devices),
    Zynq_Init,
    Zynq_Shutdown,
    Zynq_GetSfxLumpNum,
    Zynq_Update,
    Zynq_UpdateSoundParams,
    Zynq_StartSound,
    Zynq_StopSound,
    Zynq_SoundIsPlaying,
    Zynq_CacheSounds,
};

/* --------------------------------------------------------------------- */
/*  Música: de momento en silencio                                        */
/* --------------------------------------------------------------------- */

static boolean M_Init(void)                         { return true; }
static void    M_Shutdown(void)                     { }
static void    M_SetVolume(int v)                   { (void)v; }
static void    M_Pause(void)                        { }
static void    M_Resume(void)                       { }
static void   *M_Register(void *d, int len)         { (void)d; (void)len; return (void *)1; }
static void    M_UnRegister(void *h)                { (void)h; }
static void    M_Play(void *h, boolean loop)        { (void)h; (void)loop; }
static void    M_Stop(void)                         { }
static boolean M_IsPlaying(void)                    { return false; }

music_module_t DG_music_module = {
    sound_devices,
    sizeof(sound_devices) / sizeof(*sound_devices),
    M_Init, M_Shutdown, M_SetVolume, M_Pause, M_Resume,
    M_Register, M_UnRegister, M_Play, M_Stop, M_IsPlaying,
    NULL,
};
