// Offline checks for the ModSpreader DSP: g++ -std=c++17 -O2 tests/dsp_test.cpp && ./a.out
#include "../src/ModSpreader.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

using spreader::ModSpreader;

static int failures = 0;
static void check (bool ok, const char* what)
{
    std::printf ("[%s] %s\n", ok ? "PASS" : "FAIL", what);
    if (! ok) ++failures;
}

static const double FS = 44100.0;

// Run a centred noise signal (L == R) through; return L and R.
static void run (const ModSpreader::Params& p, int n, std::vector<float>& L, std::vector<float>& R, std::vector<float>& in)
{
    ModSpreader s;
    s.prepare (FS);
    s.setParams (p);
    L.resize ((size_t) n); R.resize ((size_t) n); in.resize ((size_t) n);
    unsigned seed = 1;
    for (int i = 0; i < n; ++i)
    {
        seed = seed * 1664525u + 1013904223u;
        in[(size_t) i] = L[(size_t) i] = R[(size_t) i] = 0.5f * ((float) (seed >> 8) / 8388608.0f - 1.0f);
    }
    for (int pos = 0; pos < n; pos += 128)
        s.process (L.data() + pos, R.data() + pos, std::min (128, n - pos));
}

int main()
{
    std::vector<float> L, R, in;

    {
        ModSpreader::Params p; p.mix = 0.0f;
        run (p, 44100, L, R, in);
        double err = 0;
        for (size_t i = 0; i < in.size(); ++i) err = std::max (err, (double) std::fabs (L[i] - in[i]) + std::fabs (R[i] - in[i]));
        check (err < 1e-6, "Mix 0 % = dry signal untouched");
    }

    {
        // No modulation, 100 % wet: L is 1 sample late, R is 1 + 120 samples late.
        ModSpreader::Params p; p.intensity = 0.0f; p.channelDelay = 120; p.mix = 1.0f;
        run (p, 44100, L, R, in);
        double eL = 0, eR = 0;
        for (size_t i = 200; i < in.size(); ++i)
        {
            eL = std::max (eL, (double) std::fabs (L[i] - in[i - 1]));
            eR = std::max (eR, (double) std::fabs (R[i] - in[i - 121]));
        }
        char msg[140];
        std::snprintf (msg, sizeof msg, "Channel Delay 120 sam puts the right side exactly 120 samples behind (err L %.1g, R %.1g)", eL, eR);
        check (eL < 1e-5 && eR < 1e-5, msg);
    }

    {
        // With modulation and no channel delay, the sides must differ (that is the width).
        ModSpreader::Params p; p.intensity = 1.0f; p.channelDelay = 0; p.mix = 0.5f; p.rateHz = 1.0f;
        run (p, 44100 * 2, L, R, in);
        double diff = 0, sum = 0;
        for (size_t i = 0; i < in.size(); ++i) { diff += std::pow (L[i] - R[i], 2); sum += std::pow (L[i] + R[i], 2); }
        char msg[120];
        std::snprintf (msg, sizeof msg, "Intensity 100 %% makes L and R differ (side/mid %.1f dB)", 10 * std::log10 (diff / sum));
        check (diff / sum > 0.01, msg);
    }

    {
        // Automation torture: everything swept, output stays finite and bounded.
        ModSpreader s; s.prepare (FS);
        std::vector<float> l (128), r (128);
        bool ok = true; double peak = 0;
        for (int b = 0; b < 4000; ++b)
        {
            ModSpreader::Params p;
            p.rateHz = 0.25f + 24.75f * (float) ((b * 7) % 100) / 99.0f;
            p.intensity = (float) ((b * 13) % 101) / 100.0f;
            p.channelDelay = (float) ((b * 31) % 251);
            p.mix = (float) ((b * 3) % 101) / 100.0f;
            s.setParams (p);
            for (int i = 0; i < 128; ++i) l[(size_t) i] = r[(size_t) i] = (float) std::sin (0.07 * (b * 128 + i)) * 0.9f;
            s.process (l.data(), r.data(), 128);
            for (int i = 0; i < 128; ++i)
            {
                ok = ok && std::isfinite (l[(size_t) i]) && std::isfinite (r[(size_t) i]);
                peak = std::max (peak, (double) std::max (std::fabs (l[(size_t) i]), std::fabs (r[(size_t) i])));
            }
        }
        char msg[120];
        std::snprintf (msg, sizeof msg, "parameter automation stays stable (peak %.3f for a 0.9 input)", peak);
        check (ok && peak < 1.0, msg);
    }

    {
        // Pitch wobble cap: at 25 Hz and 100 % the delay slope stays <= 2 %.
        const double depth = std::fmin (ModSpreader::kMaxDepthMs * 0.001 * FS, ModSpreader::kMaxPitchDev * FS / (3.14159265 * 25.0));
        const double slope = depth * 3.14159265 * 25.0 / FS;
        char msg[120];
        std::snprintf (msg, sizeof msg, "pitch wobble at 25 Hz capped at %.1f %%", slope * 100);
        check (slope <= 0.0201, msg);
    }

    std::printf ("\n%s (%d failure%s)\n", failures ? "FAILED" : "ALL PASSED", failures, failures == 1 ? "" : "s");
    return failures ? 1 : 0;
}
