/*
 * SpreadX -- a modulated-delay stereo widener for MPC (3DTHC). DSP core: ModSpreader.h.
 *
 *   Rate           LFO speed, 0.25 .. 25 Hz (knob 0..1000, logarithmic)
 *   Intensity      LFO depth: how far the left and right delays sweep apart, 0..100 %
 *   Channel Delay  fixed offset of the right side, 0..250 samples (0..5.7 ms at 44.1 kHz)
 *   Mix            dry/wet, 0..100 %
 *   Bypass         10 ms crossfade to dry
 * Zero latency (the dry path is never delayed).
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <new>

extern "C" {
#include "engine.h"
}

#include "ModSpreader.h"

namespace
{
constexpr double SR = 44100.0;
constexpr int MAXF = 128;

float clampf (float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
float pos_to_rate (float pos) { return 0.25f * powf (100.0f, clampf (pos, 0, 1000) / 1000.0f); }

int16_t to_s16 (float x)
{
    float v = x * 32768.0f;
    if (v > 32767.0f) v = 32767.0f;
    if (v < -32768.0f) v = -32768.0f;
    return (int16_t) lrintf (v);
}

struct Spread
{
    float rate_pos = 151;     /* ~0.5 Hz */
    float intensity = 50;     /* % */
    float ch_delay = 80;      /* samples */
    float mix = 50;           /* % */
    int bypass = 0;
    float byp = 0;
    bool dirty = true;
    spreader::ModSpreader dsp;
    float l[MAXF], r[MAXF];

    Spread() { dsp.prepare (SR); }

    void apply()
    {
        spreader::ModSpreader::Params p;
        p.rateHz = pos_to_rate (rate_pos);
        p.intensity = intensity * 0.01f;
        p.channelDelay = ch_delay;
        p.mix = mix * 0.01f;
        dsp.setParams (p);
        dirty = false;
    }
};
} // namespace

static void *create (const char *) { return new (std::nothrow) Spread(); }
static void destroy (void *inst) { delete static_cast<Spread *> (inst); }
static void midi (void *, const uint8_t *, int) {}
static void render (void *, int16_t *out_lr, int frames)
{
    if (out_lr && frames > 0) memset (out_lr, 0, sizeof (int16_t) * 2 * (size_t) frames);
}

static void set_param (void *inst, const char *key, const char *val)
{
    Spread *p = static_cast<Spread *> (inst);
    if (! p || ! key || ! val) return;
    if (! strcmp (key, "state")) {
        /* "s1 rate_pos intensity ch_delay mix bypass" */
        float rp, in, cd, mx;
        int b;
        if (sscanf (val, "s1 %f %f %f %f %d", &rp, &in, &cd, &mx, &b) != 5) return;
        p->rate_pos = clampf (rp, 0, 1000);
        p->intensity = clampf (in, 0, 100);
        p->ch_delay = clampf (cd, 0, 250);
        p->mix = clampf (mx, 0, 100);
        p->bypass = b ? 1 : 0;
        p->dirty = true;
        return;
    }
    const float f = strtof (val, NULL);
    if (! strcmp (key, "rate")) p->rate_pos = clampf (f, 0, 1000);
    else if (! strcmp (key, "intensity")) p->intensity = clampf (f, 0, 100);
    else if (! strcmp (key, "ch_delay")) p->ch_delay = clampf ((float) lrintf (f), 0, 250);
    else if (! strcmp (key, "mix")) p->mix = clampf (f, 0, 100);
    else if (! strcmp (key, "bypass")) { p->bypass = f > 0.5f; return; }
    else return;
    p->dirty = true;
}

static int get_param (void *inst, const char *key, char *buf, int len)
{
    Spread *p = static_cast<Spread *> (inst);
    if (! p || ! key || ! buf || len <= 0) return 0;
    const size_t n = (size_t) len;
    if (! strcmp (key, "state")) {
        int w = snprintf (buf, n, "s1 %g %g %g %g %d", p->rate_pos, p->intensity, p->ch_delay, p->mix, p->bypass);
        return w < len ? w : 0;
    }
    if (! strcmp (key, "latency")) return snprintf (buf, n, "0");
    if (! strcmp (key, "rate")) return snprintf (buf, n, "%g", p->rate_pos);
    if (! strcmp (key, "intensity")) return snprintf (buf, n, "%g", p->intensity);
    if (! strcmp (key, "ch_delay")) return snprintf (buf, n, "%g", p->ch_delay);
    if (! strcmp (key, "mix")) return snprintf (buf, n, "%g", p->mix);
    if (! strcmp (key, "bypass")) return snprintf (buf, n, "%d", p->bypass);
    /* the knobs' value text */
    if (! strcmp (key, "rate_display")) {
        const float hz = pos_to_rate (p->rate_pos);
        return snprintf (buf, n, hz < 10.0f ? "%.3f Hz" : "%.2f Hz", hz);
    }
    if (! strcmp (key, "intensity_display")) return snprintf (buf, n, "%d %%", (int) lrintf (p->intensity));
    if (! strcmp (key, "ch_delay_display")) return snprintf (buf, n, "%d sam", (int) lrintf (p->ch_delay));
    if (! strcmp (key, "mix_display")) return snprintf (buf, n, "%d %%", (int) lrintf (p->mix));
    return 0;
}

static void process (void *inst, const int16_t *in_lr, int16_t *out_lr, int frames)
{
    Spread *p = static_cast<Spread *> (inst);
    if (! p || ! in_lr || ! out_lr || frames <= 0) return;
    if (p->dirty) p->apply();

    const float fade = 1.0f / (float) (0.01 * SR); /* 10 ms bypass crossfade */
    const float target = p->bypass ? 1.0f : 0.0f;

    for (int i0 = 0; i0 < frames; i0 += MAXF) {
        const int n = frames - i0 < MAXF ? frames - i0 : MAXF;
        const int16_t *in = in_lr + 2 * i0;
        int16_t *out = out_lr + 2 * i0;
        for (int j = 0; j < n; ++j) {
            p->l[j] = in[2 * j] / 32768.0f;
            p->r[j] = in[2 * j + 1] / 32768.0f;
        }
        p->dsp.process (p->l, p->r, n); /* keeps running while bypassed: no click on the way back */
        for (int j = 0; j < n; ++j) {
            if (p->byp != target) p->byp = fabsf (target - p->byp) <= fade ? target : p->byp + (target > p->byp ? fade : -fade);
            const float dl = in[2 * j] / 32768.0f, dr = in[2 * j + 1] / 32768.0f;
            out[2 * j] = to_s16 (p->l[j] + (dl - p->l[j]) * p->byp);
            out[2 * j + 1] = to_s16 (p->r[j] + (dr - p->r[j]) * p->byp);
        }
    }
}

static const mpc_engine_t engine = { create, destroy, midi, set_param, get_param, render, process, NULL };

extern "C" const mpc_engine_t *mpc_engine (void) { return &engine; }
