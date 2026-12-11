// ModSpreader.h - modulated-delay stereo spreader (framework-free).
//
// Each channel runs through a short delay line. An LFO (Rate) sweeps the left delay up while it sweeps the right
// delay down (Intensity = sweep depth), so the two sides drift slightly apart in pitch and time; on top of that the
// right side is offset by a fixed Channel Delay (0..250 samples). Mix blends this with the dry signal; at 50 % the
// moving comb between dry and wet gives the "stereo phasing" width.
//
// The sweep depth is capped so the pitch wobble stays under ~2 % (about a third of a semitone) at any Rate: fast
// rates give a shimmer instead of a seasick vibrato.
#pragma once

#include <cmath>
#include <cstring>

namespace spreader
{

class ModSpreader
{
public:
    static constexpr int kBuf = 1024;              // power of two, > 1 + 250 + max depth + 3
    static constexpr double kMaxDepthMs = 2.0;     // peak-to-peak sweep at 100 % intensity
    static constexpr double kMaxPitchDev = 0.02;   // cap on |d(delay)/dt|

    struct Params
    {
        float rateHz = 0.5f;      // 0.25 .. 25
        float intensity = 0.5f;   // 0 .. 1
        float channelDelay = 80;  // samples, 0 .. 250
        float mix = 0.5f;         // 0 .. 1
    };

    void prepare (double sampleRate)
    {
        fs = sampleRate;
        smooth = std::exp (-1.0 / (0.03 * fs)); // ~30 ms glide for delay, depth and mix
        reset();
        first = true;
    }

    void reset()
    {
        std::memset (bufL, 0, sizeof bufL);
        std::memset (bufR, 0, sizeof bufR);
        w = 0;
        phase = 0;
    }

    void setParams (const Params& p)
    {
        params = p;
        const double rate = clamp (p.rateHz, 0.05, 50.0);
        const double maxDepth = std::fmin (kMaxDepthMs * 0.001 * fs, kMaxPitchDev * fs / (kPi * rate)); // peak slope = depth*pi*rate/fs
        tDepth = clamp (p.intensity, 0.0, 1.0) * maxDepth;
        tDelay = clamp (p.channelDelay, 0.0, 250.0);
        tMix = clamp (p.mix, 0.0, 1.0);
        phaseInc = 2.0 * kPi * rate / fs;
        if (first)
        {
            depth = tDepth; delay = tDelay; mix = tMix;
            first = false;
        }
    }

    // In-place stereo processing.
    void process (float* left, float* right, int n)
    {
        const double a = smooth;
        for (int i = 0; i < n; ++i)
        {
            bufL[w] = left[i];
            bufR[w] = right[i];

            depth = tDepth + a * (depth - tDepth);
            delay = tDelay + a * (delay - tDelay);
            mix = tMix + a * (mix - tMix);

            const double s = std::sin (phase);
            phase += phaseInc;
            if (phase > 2.0 * kPi) phase -= 2.0 * kPi;

            const double dL = 1.0 + depth * 0.5 * (1.0 + s);
            const double dR = 1.0 + delay + depth * 0.5 * (1.0 - s);
            const double wetL = read (bufL, dL);
            const double wetR = read (bufR, dR);

            left[i] = (float) (left[i] + (wetL - left[i]) * mix);
            right[i] = (float) (right[i] + (wetR - right[i]) * mix);

            w = (w + 1) & (kBuf - 1);
        }
    }

    const Params& getParams() const { return params; }

private:
    static constexpr double kPi = 3.14159265358979323846;
    static double clamp (double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }

    // 4-point Hermite read, d samples behind the newest (d >= 1).
    double read (const float* buf, double d) const
    {
        const int di = (int) d;
        const double f = d - di;
        auto at = [&] (int back) { return (double) buf[(w - back) & (kBuf - 1)]; };
        const double xm1 = at (di - 1), x0 = at (di), x1 = at (di + 1), x2 = at (di + 2);
        const double c1 = 0.5 * (x1 - xm1);
        const double c2 = xm1 - 2.5 * x0 + 2.0 * x1 - 0.5 * x2;
        const double c3 = 0.5 * (x2 - xm1) + 1.5 * (x0 - x1);
        return ((c3 * f + c2) * f + c1) * f + x0;
    }

    double fs = 44100.0, smooth = 0.999;
    bool first = true;
    Params params;
    float bufL[kBuf] {}, bufR[kBuf] {};
    int w = 0;
    double phase = 0, phaseInc = 0;
    double depth = 0, delay = 0, mix = 0, tDepth = 0, tDelay = 0, tMix = 0;
};

} // namespace spreader
