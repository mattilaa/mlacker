#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace mla_alpha
{

constexpr float kPi = 3.14159265358979323846f;
constexpr float kMaxRelease = 12.0f;
constexpr int kVoices = 6;

struct Patch
{
    const char16_t* name;
    // DCO mix and modulation. The sub has its own level and shape.
    float saw, pulse, sub, noise, width, pwm, pwmHz;
    float pwmSaw, subWidth, subOctave;
    // VCF, HPF, and shared envelope amounts, in octaves/semitones.
    float cutoff, resonance, highpass, filterEnv, pitchEnv;
    std::array<float, 4> times;
    std::array<float, 3> levels;
    float chorus, chorusHz, vibrato, filterLfo;
};

inline constexpr Patch kPatches[] = {
    {u"Oldskool Hardcore Hoover",
     .90f,
     .48f,
     .47f,
     .015f,
     .39f,
     .28f,
     2.1f,
     .92f,
     .31f,
     1,
     5100,
     .17f,
     65,
     1.10f,
     13,
     {.075f, .30f, .38f, .32f},
     {1, .74f, .70f},
     .85f,
     .89f,
     .23f,
     .10f},
    {u"Pad - Warm Analog",
     .76f,
     .25f,
     .19f,
     0,
     .46f,
     .16f,
     .31f,
     .18f,
     .50f,
     1,
     1280,
     .14f,
     42,
     1.15f,
     0,
     {.78f, 1.8f, 1.1f, 2.2f},
     {1, .85f, .72f},
     .70f,
     .33f,
     .035f,
     .15f},
    {u"Pad - Velvet Strings",
     .90f,
     .58f,
     .08f,
     .021f,
     .41f,
     .22f,
     .52f,
     .25f,
     .50f,
     1,
     2900,
     .16f,
     130,
     .72f,
     0,
     {.56f, .72f, 1.2f, 1.75f},
     {1, .92f, .76f},
     .88f,
     .59f,
     .09f,
     .19f},
    {u"Pad - Midnight PWM",
     .19f,
     .99f,
     .26f,
     0,
     .31f,
     .23f,
     .29f,
     .52f,
     .35f,
     1,
     1150,
     .30f,
     37,
     1.38f,
     0,
     {1.1f, 1.2f, 1.8f, 2.7f},
     {1, .81f, .69f},
     .76f,
     .44f,
     .021f,
     .36f},
    {u"Pad - Glass Horizon",
     .52f,
     .46f,
     .04f,
     .028f,
     .24f,
     .13f,
     .19f,
     .42f,
     .50f,
     1,
     4350,
     .39f,
     242,
     .91f,
     0,
     {1.55f, 1.0f, 2.15f, 3.5f},
     {1, .82f, .63f},
     .78f,
     .25f,
     .045f,
     .24f},
    {u"Pad - Slow Bloom",
     .80f,
     .20f,
     .20f,
     .008f,
     .40f,
     .21f,
     .33f,
     .64f,
     .50f,
     1,
     780,
     .34f,
     55,
     2.2f,
     0,
     {2.0f, 1.6f, 2.8f, 4.0f},
     {1, .93f, .75f},
     .74f,
     .41f,
     .03f,
     .47f},
    {u"Pad - Air Choir",
     .31f,
     .78f,
     .08f,
     .093f,
     .30f,
     .11f,
     .60f,
     .21f,
     .50f,
     1,
     1750,
     .44f,
     185,
     1.21f,
     0,
     {1.28f, 1.7f, 2.2f, 3.1f},
     {1, .82f, .67f},
     .88f,
     .67f,
     .068f,
     .09f},
    {u"Pad - Tidal Brass",
     .94f,
     .28f,
     .14f,
     .014f,
     .48f,
     .17f,
     .23f,
     .38f,
     .42f,
     1,
     1110,
     .40f,
     90,
     2.1f,
     0,
     {.44f, .85f, 1.13f, 1.85f},
     {1, .70f, .53f},
     .57f,
     .29f,
     .04f,
     .35f},
    {u"Pad - Deep Space",
     .47f,
     .48f,
     .51f,
     .032f,
     .26f,
     .15f,
     .16f,
     .53f,
     .32f,
     2,
     610,
     .27f,
     28,
     1.85f,
     0,
     {2.6f, 2.3f, 3.2f, 5.1f},
     {1, .84f, .68f},
     .92f,
     .21f,
     .052f,
     .54f},
    {u"Pad - Frosted Organ",
     .10f,
     .88f,
     .23f,
     0,
     .34f,
     .12f,
     .73f,
     .09f,
     .50f,
     1,
     3050,
     .19f,
     100,
     .48f,
     0,
     {.12f, .47f, 1.15f, .90f},
     {1, .96f, .87f},
     .66f,
     .54f,
     .025f,
     .09f},
    {u"Pad - Afterglow",
     .65f,
     .61f,
     .12f,
     .055f,
     .40f,
     .24f,
     .47f,
     .58f,
     .34f,
     1,
     2200,
     .28f,
     155,
     1.44f,
     0,
     {.94f, 2.4f, 2.8f, 4.5f},
     {1, .90f, .61f},
     .95f,
     .31f,
     .057f,
     .37f},
    {u"Alpha Pulse Bass",
     .52f,
     .81f,
     .62f,
     0,
     .34f,
     .13f,
     .5f,
     .23f,
     .44f,
     1,
     490,
     .38f,
     22,
     3.3f,
     0,
     {.008f, .17f, .35f, .17f},
     {1, .63f, .51f},
     .19f,
     .32f,
     0,
     .08f},
    {u"Classic Saw Lead",
     .98f,
     .20f,
     .13f,
     0,
     .48f,
     .16f,
     .71f,
     .20f,
     .50f,
     1,
     2400,
     .35f,
     52,
     1.7f,
     0,
     {.018f, .28f, .46f, .31f},
     {1, .80f, .72f},
     .51f,
     .61f,
     .11f,
     .23f},
};
constexpr int kPatchCount = sizeof(kPatches) / sizeof(kPatches[0]);

inline float wrap(float phase)
{
    return phase - std::floor(phase);
}

inline float triangle(float phase)
{
    return 1.f - 4.f * std::abs(phase - .5f);
}

inline float blep(float phase, float step)
{
    if(phase < step)
    {
        const float x = phase / step;
        return (2.f - x) * x - 1.f;
    }
    if(phase > 1.f - step)
    {
        const float x = (phase - 1.f) / step;
        return (x + 2.f) * x + 1.f;
    }
    return 0.f;
}

inline float pulseWave(float phase, float step, float width)
{
    // Remove PWM-dependent DC before the high-pass filter.
    return (phase < width ? 2.f : 0.f) - 2.f * width + blep(phase, step) -
           blep(wrap(phase - width), step);
}

struct Envelope
{
    enum Stage
    {
        Attack,
        Decay,
        SustainApproach,
        Hold,
        Release,
        Idle
    };
    Stage stage = Idle;
    float level = 0, start = 0, position = 0;

    void enter(Stage next)
    {
        start = level;
        position = 0;
        stage = next;
    }

    float tick(const Patch& patch, float rate, float attackScale,
               float releaseScale)
    {
        if(stage == Idle || stage == Hold)
            return level;
        const bool releasing = stage == Release;
        const int segment = releasing ? 3 : stage;
        const float scale =
            releasing ? releaseScale : (stage == Attack ? attackScale : 1.f);
        const float duration =
            std::min(kMaxRelease, patch.times[segment] * scale);
        position = std::min(1.f, position + 1.f / (duration * rate));
        const float target = releasing ? 0.f : patch.levels[segment];
        const float curve =
            stage == Attack ? position : position * (2.f - position);
        level = start + (target - start) * curve;
        if(position >= 1.f)
        {
            level = target;
            enter(releasing ? Idle : static_cast<Stage>(stage + 1));
        }
        return level;
    }
};

struct FilterPolePair
{
    float integrator1 = 0, integrator2 = 0;

    float lowpass(float input, float g, float damping)
    {
        const float band = (integrator1 + g * (input - integrator2)) /
                           (1.f + g * (g + damping));
        const float low = integrator2 + g * band;
        integrator1 = 2.f * band - integrator1;
        integrator2 = 2.f * low - integrator2;
        return low;
    }
};

struct Voice
{
    const Patch* patch = nullptr;
    Envelope env;
    FilterPolePair filter1, filter2;
    float frequency = 0, velocity = 0, phase = 0, subPhase = 0,
          highpassMemory = 0;
    float g = 0, pwmPhase = 0;
    // Retain the last sample as a short tail on voice stealing.
    float last = 0, stealTail = 0;
    int filterCountdown = 0;
    int pitch = -1, channel = -1, id = -1;
    bool held = false;
    uint64_t age = 0;
    uint32_t noiseSeed = 1;

    bool active() const
    {
        return env.stage != Envelope::Idle;
    }

    float tick(float rate, float bend, float modulation, float lfo,
               float brightness, float resonance, float pwmTrim,
               float pitchEnvTrim, float attackScale, float releaseScale)
    {
        if(!active())
            return 0.f;
        const auto& p = *patch;
        const float shape = env.tick(p, rate, attackScale, releaseScale);
        if(!active())
        {
            last = 0;
            return 0.f;
        }
        pwmPhase = wrap(pwmPhase + p.pwmHz / rate);
        const float semitones =
            bend + (p.vibrato + modulation) * lfo +
            (p.pitchEnv + pitchEnvTrim) * (shape - p.levels[2]);
        const float step = std::clamp(
            frequency * std::exp2(semitones / 12.f) / rate, 0.000001f, .45f);
        const float subStep = step * (p.subOctave == 2 ? .25f : .5f);
        const float width = std::clamp(
            p.width + (p.pwm + pwmTrim) * triangle(pwmPhase), .06f, .94f);
        const float atStart = blep(phase, step);
        const float saw = 2.f * phase - 1.f - atStart;
        // An alpha-style saw with a variable-width gap. Smooth both edges.
        const float chopped = (phase < width ? 2.f * phase - 1.f : 0.f) -
                              .5f * atStart -
                              (width - .5f) * blep(wrap(phase - width), step);
        noiseSeed = noiseSeed * 1664525u + 1013904223u;
        const float noise =
            static_cast<float>(noiseSeed >> 8) / 8388608.f - 1.f;
        const float oscillator =
            p.saw * (saw + p.pwmSaw * (chopped - saw)) +
            p.pulse * pulseWave(phase, step, width) +
            p.sub * pulseWave(subPhase, subStep, p.subWidth) + p.noise * noise;
        phase = wrap(phase + step);
        subPhase = wrap(subPhase + subStep);

        const float hp = (2.f * kPi * p.highpass) / rate;
        highpassMemory += hp * (oscillator - highpassMemory);
        if(filterCountdown-- == 0)
        {
            const float octave =
                brightness + p.filterEnv * shape + p.filterLfo * lfo +
                .45f * (pitch - 60) / 12.f + .6f * (velocity - .5f);
            const float cutoff =
                std::clamp(p.cutoff * std::exp2(octave), 25.f, .42f * rate);
            g = std::tan(kPi * cutoff / rate);
            filterCountdown = 7;
        }
        const float damping =
            1.42f - 1.27f * std::clamp(p.resonance + resonance, 0.f, 1.f);
        const float low = filter2.lowpass(
            filter1.lowpass(oscillator - highpassMemory, g, damping), g, 1.42f);
        const float amp = shape * (.28f + .72f * velocity);
        last = std::tanh(low * .82f) * amp + stealTail;
        stealTail *= 1.f - 300.f / rate;
        return last;
    }
};

class Chorus
{
public:
    void reset()
    {
        delay_.fill(0.f);
        cursor_ = 0;
        phase_ = 0.f;
    }

    std::array<float, 2> tick(float mono, float rate, float speed, float mix)
    {
        delay_[cursor_] = mono;
        phase_ = wrap(phase_ + speed / rate);
        const float left = tap((.012f + .0036f * triangle(phase_)) * rate);
        const float right =
            tap((.0155f + .0036f * triangle(wrap(phase_ + .5f))) * rate);
        cursor_ = (cursor_ + 1) % delay_.size();
        return {mono * (1.f - .46f * mix) + left * (.57f * mix),
                mono * (1.f - .46f * mix) + right * (.57f * mix)};
    }

private:
    float tap(float samples) const
    {
        const auto whole = static_cast<unsigned>(samples);
        const float fraction = samples - whole;
        const auto first = (cursor_ + delay_.size() - whole) % delay_.size();
        const auto second = (first + delay_.size() - 1) % delay_.size();
        return delay_[first] + fraction * (delay_[second] - delay_[first]);
    }

    // Enough for the longest tap at the highest accepted sample rate.
    std::array<float, 8192> delay_{};
    unsigned cursor_ = 0;
    float phase_ = 0;
};

} // namespace mla_alpha
