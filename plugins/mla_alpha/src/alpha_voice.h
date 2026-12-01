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
    // DCO mix and modulation. As on the Alpha Juno, PWM sweeps one way:
    // the LFO narrows the pulse from width by up to pwm and back. The sub
    // has its own level and shape, one or two octaves down.
    float saw, pulse, sub, noise, width, pwm, pwmHz;
    float pwmSaw, subWidth, subOctave;
    // VCF, HPF, and shared envelope amounts, in octaves/semitones.
    float cutoff, resonance, highpass, filterEnv, pitchEnv;
    std::array<float, 4> times;
    std::array<float, 3> levels;
    float chorus, chorusHz, vibrato, filterLfo;
    // The LFO rate and the time before vibrato and filter LFO fade in.
    float lfoHz = 4.8f, lfoDelay = 0.f;
    // Gate VCA mode: the envelope still moves pitch and cutoff, but the
    // level follows the key with only a click-free ramp.
    float gate = 0.f;
    // VCA overdrive. The Alpha Juno distorts when its VCA level is set
    // high; above 1 the voice clips harder and gets somewhat louder.
    float drive = 1.f;
};

inline constexpr Patch kPatches[] = {
    // Alpha Juno hoover voicing after the forum settings for "What The?":
    // saw 3 (the ramp chopped by an octave-up pulse), a PWM pulse at full
    // depth and a fast rate, sub 5 (a pulse two octaves down), and a fast
    // chorus. The envelope
    // scoops the pitch up into each note and opens the filter, which has
    // no resonance. Gate VCA mode ends notes with no tail.
    {u"Oldskool Hardcore Hoover",
     1.f,
     .55f,
     .40f,
     .03f,
     .50f,
     .47f,
     5.6f,
     1.f,
     .25f,
     2,
     1500,
     0,
     30,
     1.8f,
     10,
     {.10f, .12f, .10f, .06f},
     {1, 1, 1},
     1.f,
     2.6f,
     0,
     0,
     4.8f,
     0,
     true},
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
     .15f,
     5.2f,
     .9f},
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
     .19f,
     5.2f,
     .9f},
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
     .36f,
     5.2f,
     .9f},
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
     .24f,
     5.2f,
     .9f},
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
     .47f,
     5.2f,
     .9f},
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
     .09f,
     5.2f,
     .9f},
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
     .35f,
     5.2f,
     .9f},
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
     .54f,
     5.2f,
     .9f},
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
     .09f,
     5.2f,
     .9f},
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
     .37f,
     5.2f,
     .9f},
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
     .23f,
     5.8f,
     .38f},
    // A resonant saw line for acid riffs. Gate VCA mode holds the level
    // while the filter envelope snaps shut, and velocity sets the accent.
    {u"Acid Line",
     1.f,
     0,
     0,
     0,
     .50f,
     0,
     .1f,
     0,
     .50f,
     1,
     300,
     .80f,
     30,
     4.4f,
     0,
     {.003f, .17f, .2f, .05f},
     {1, 0, 0},
     0,
     .5f,
     0,
     0,
     4.8f,
     0,
     true,
     1.8f},
    // The hoover waveform as a tight, playable lead for Dutch hardcore:
    // no pitch sweep, an instant attack, gate VCA, and an open filter that
    // the envelope still kicks on each note. Drive it into distortion.
    {u"Gabber Lead",
     1.f,
     .60f,
     .38f,
     .02f,
     .50f,
     .45f,
     5.6f,
     1.f,
     .25f,
     2,
     2400,
     .08f,
     60,
     1.3f,
     0,
     {.004f, .09f, .12f, .03f},
     {1, .80f, .75f},
     1.f,
     2.6f,
     0,
     0,
     4.8f,
     0,
     true,
     3.2f},
    // Drums from the DCO, as players built them on the Alpha Juno. The
    // kick is a filtered square whose pitch falls 30 semitones from the
    // attack, overdriven at the VCA; note length sets the boom. Play it
    // around C2.
    {u"Analog Kick",
     0,
     1.f,
     0,
     0,
     .50f,
     0,
     .1f,
     0,
     .50f,
     1,
     150,
     .15f,
     20,
     4.f,
     30,
     {.001f, .045f, .10f, .03f},
     {1, .05f, 0},
     0,
     .5f,
     0,
     0,
     4.8f,
     0,
     true,
     4.f},
    // White noise through the high-pass filter. Note length sets the hat:
    // a quarter row is closed, a row and a half is open. Play it high.
    {u"Noise Hat",
     0,
     0,
     0,
     1.f,
     .50f,
     0,
     .1f,
     0,
     .50f,
     1,
     12000,
     .10f,
     6500,
     0,
     0,
     {.001f, .03f, .06f, .035f},
     {1, .55f, .40f},
     .30f,
     .5f,
     0,
     0,
     4.8f,
     0,
     true,
     2.5f},
    // Noise over a square body whose pitch drops on the hit. The level
    // decays on its own, so note length does not matter.
    {u"Noise Snare",
     0,
     .55f,
     0,
     .95f,
     .50f,
     0,
     .1f,
     0,
     .50f,
     1,
     3600,
     .12f,
     160,
     1.2f,
     12,
     {.001f, .025f, .16f, .05f},
     {1, .35f, 0},
     .20f,
     .5f,
     0,
     0,
     4.8f,
     0,
     false,
     1.6f},
};
constexpr int kPatchCount = sizeof(kPatches) / sizeof(kPatches[0]);

// Every patch setting as an editable parameter, in the order of the Alpha
// Juno panel: DCO, VCF and HPF, ENV, chorus, LFO, VCA.
struct EditSpec
{
    const char16_t* title;
    const char16_t* unit;
    float low, high;
    bool log;
    int steps;
};

inline constexpr EditSpec kEdits[] = {
    {u"Saw Level", u"", 0, 1, false, 0},
    {u"Pulse Level", u"", 0, 1, false, 0},
    {u"Sub Level", u"", 0, 1, false, 0},
    {u"Noise Level", u"", 0, 1, false, 0},
    {u"Pulse Width", u"", .02f, .98f, false, 0},
    {u"PWM Depth", u"", 0, .96f, false, 0},
    {u"PWM Rate", u"Hz", .05f, 20, true, 0},
    {u"Saw Chop", u"", 0, 1, false, 0},
    {u"Sub Width", u"", .05f, .95f, false, 0},
    {u"Sub Octave", u"oct", 1, 2, false, 1},
    {u"Cutoff", u"Hz", 20, 20000, true, 0},
    {u"Resonance", u"", 0, 1, false, 0},
    {u"HPF Cutoff", u"Hz", 10, 8000, true, 0},
    {u"VCF Env Depth", u"oct", -6, 6, false, 0},
    {u"DCO Env Depth", u"st", -48, 48, false, 0},
    {u"Env T1", u"s", .001f, kMaxRelease, true, 0},
    {u"Env T2", u"s", .001f, kMaxRelease, true, 0},
    {u"Env T3", u"s", .001f, kMaxRelease, true, 0},
    {u"Env T4", u"s", .001f, kMaxRelease, true, 0},
    {u"Env L1", u"", 0, 1, false, 0},
    {u"Env L2", u"", 0, 1, false, 0},
    {u"Env L3", u"", 0, 1, false, 0},
    {u"Chorus Mix", u"", 0, 1, false, 0},
    {u"Chorus Rate", u"Hz", .05f, 10, true, 0},
    {u"Vibrato Depth", u"st", 0, 2, false, 0},
    {u"VCF LFO Depth", u"oct", 0, 4, false, 0},
    {u"LFO Rate", u"Hz", .05f, 20, true, 0},
    {u"LFO Delay", u"s", 0, 5, false, 0},
    {u"Gate VCA", u"", 0, 1, false, 1},
    {u"VCA Drive", u"", 1, 8, false, 0},
};
constexpr int kEditCount = sizeof(kEdits) / sizeof(kEdits[0]);

inline float& editField(Patch& p, int index)
{
    switch(index)
    {
    case 0:
        return p.saw;
    case 1:
        return p.pulse;
    case 2:
        return p.sub;
    case 3:
        return p.noise;
    case 4:
        return p.width;
    case 5:
        return p.pwm;
    case 6:
        return p.pwmHz;
    case 7:
        return p.pwmSaw;
    case 8:
        return p.subWidth;
    case 9:
        return p.subOctave;
    case 10:
        return p.cutoff;
    case 11:
        return p.resonance;
    case 12:
        return p.highpass;
    case 13:
        return p.filterEnv;
    case 14:
        return p.pitchEnv;
    case 15:
    case 16:
    case 17:
    case 18:
        return p.times[index - 15];
    case 19:
    case 20:
    case 21:
        return p.levels[index - 19];
    case 22:
        return p.chorus;
    case 23:
        return p.chorusHz;
    case 24:
        return p.vibrato;
    case 25:
        return p.filterLfo;
    case 26:
        return p.lfoHz;
    case 27:
        return p.lfoDelay;
    case 28:
        return p.gate;
    default:
        return p.drive;
    }
}

inline float editPlain(int index, double normalized)
{
    const auto& spec = kEdits[index];
    const float n = std::clamp(static_cast<float>(normalized), 0.f, 1.f);
    if(spec.log)
        return spec.low * std::pow(spec.high / spec.low, n);
    const float value = spec.low + n * (spec.high - spec.low);
    return spec.steps ? std::round(value) : value;
}

inline double editNormalized(int index, float plain)
{
    const auto& spec = kEdits[index];
    const float value = std::clamp(plain, spec.low, spec.high);
    if(spec.log)
        return std::log(value / spec.low) / std::log(spec.high / spec.low);
    return (value - spec.low) / (spec.high - spec.low);
}

// A rational tanh, accurate to 2% and exact at the clip point.
inline float softClip(float x)
{
    x = std::clamp(x, -3.f, 3.f);
    return x * (27.f + x * x) / (27.f + 9.f * x * x);
}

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
        // RC-style segments: a gently bowed attack, exponential decay and
        // release that reach the target within the segment time.
        const float bend = stage == Attack ? 1.2f : 4.5f;
        const float curve =
            (1.f - std::exp(-bend * position)) / (1.f - std::exp(-bend));
        level = start + (target - start) * curve;
        if(position >= 1.f)
        {
            level = target;
            enter(releasing ? Idle : static_cast<Stage>(stage + 1));
        }
        return level;
    }
};

// Four OTA one-pole stages with global negative feedback, as in the
// IR3R05, solved without a unit delay. Each OTA's output current follows
// the tanh of its input difference, so loud notes and resonance compress,
// and the feedback thins the bass as resonance rises.
struct Ladder
{
    std::array<float, 4> state{};

    float tick(float input, float g, float feedback)
    {
        const float G = g / (1.f + g);
        float sum = 0.f;
        for(const float s : state)
            sum = sum * G + s / (1.f + g);
        const float G4 = G * G * G * G;
        const float estimate = (G4 * input + sum) / (1.f + feedback * G4);
        float x = softClip(input - feedback * estimate);
        for(auto& s : state)
        {
            const float v = (softClip(x) - softClip(s)) * G;
            x = v + s;
            s = x + v;
        }
        return x;
    }
};

struct Voice
{
    const Patch* patch = nullptr;
    Envelope env;
    Ladder filter;
    // The sounding key, which glides toward pitch in mono legato mode.
    float note = 60, glide = 1;
    float velocity = 0, phase = 0, subPhase = 0, highpassMemory = 0;
    float g = 0, pwmPhase = 0, lfoTime = 0, gateLevel = 0;
    // Analog tolerances: each voice slot has its own cutoff offset, and
    // each note wanders slowly in pitch by a few cents.
    float cutoffTrim = 0, driftPhase = 0, driftHz = .2f;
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

    // The DCO and PWM LFO run freely, so a note starts at any phase.
    void start(uint32_t seed, int slot = 0)
    {
        noiseSeed = seed | 1u;
        const uint32_t part = (static_cast<uint32_t>(slot) + 1u) * 2246822519u;
        cutoffTrim = .12f * (static_cast<float>(part >> 8) / 16777216.f - .5f);
        driftPhase = static_cast<float>((seed * 747796405u) >> 8) / 16777216.f;
        driftHz = .13f + .24f * static_cast<float>(part >> 24) / 256.f;
        phase = static_cast<float>(seed >> 8) / 16777216.f;
        subPhase = phase * (patch->subOctave == 2 ? .25f : .5f);
        pwmPhase = wrap(phase * 7.f);
        env.enter(Envelope::Attack);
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
        note += (pitch - note) * glide;
        driftPhase = wrap(driftPhase + driftHz / rate);
        lfoTime += 1.f / rate;
        const float fade =
            p.lfoDelay > 0.f
                ? std::clamp(2.f * lfoTime / p.lfoDelay - 1.f, 0.f, 1.f)
                : 1.f;
        const float semitones =
            bend + (p.vibrato * fade + modulation) * lfo +
            (p.pitchEnv + pitchEnvTrim) * (shape - p.levels[2]);
        const float step =
            std::clamp(440.f *
                           std::exp2((note - 69.f + semitones +
                                      .025f * triangle(driftPhase)) /
                                     12.f) /
                           rate,
                       0.000001f, .45f);
        const float subStep = step * (p.subOctave == 2 ? .25f : .5f);
        const float width = std::clamp(
            p.width - (p.pwm + pwmTrim) * (.5f + .5f * triangle(pwmPhase)),
            .02f, .98f);
        const float atStart = blep(phase, step);
        // The DCO ramp charges a capacitor, so it bows slightly. The bend
        // adds a little second harmonic and keeps the ramp free of DC.
        float ramp = 2.f * phase - 1.f;
        ramp += .06f * (1.f / 3.f - ramp * ramp);
        const float saw = ramp - atStart;
        // The Alpha Juno ramp is ANDed with the PWM pulse an octave up: the
        // saw drops to zero whenever that pulse is low. Smooth each edge by
        // the size of its jump; the gate opens at the half cycle on zero.
        const float half = .5f * width;
        const float chopped =
            (wrap(2.f * phase) < width ? ramp : 0.f) - .5f * atStart +
            .5f * (1.f - width) * blep(wrap(phase - half), step) -
            half * blep(wrap(phase - .5f - half), step);
        noiseSeed = noiseSeed * 1664525u + 1013904223u;
        const float noise =
            static_cast<float>(noiseSeed >> 8) / 8388608.f - 1.f;
        const float oscillator =
            p.saw * (saw + p.pwmSaw * (chopped - saw)) +
            p.pulse * pulseWave(phase, step, width) +
            p.sub * pulseWave(subPhase, subStep, p.subWidth) + p.noise * noise;
        phase = wrap(phase + step);
        subPhase = wrap(subPhase + subStep);

        const float hp = std::min(1.f, (2.f * kPi * p.highpass) / rate);
        highpassMemory += hp * (oscillator - highpassMemory);
        if(filterCountdown-- == 0)
        {
            const float octave =
                brightness + p.filterEnv * shape + p.filterLfo * fade * lfo +
                .45f * (note - 60.f) / 12.f + .6f * (velocity - .5f);
            const float cutoff = std::clamp(
                p.cutoff * std::exp2(octave + cutoffTrim), 25.f, .42f * rate);
            g = std::tan(kPi * cutoff / rate);
            filterCountdown = 7;
        }
        // Feedback 4 is the edge of self-oscillation.
        const float feedback =
            3.9f * std::clamp(p.resonance + resonance, 0.f, 1.f);
        const float low = filter.tick(.5f * (oscillator - highpassMemory) *
                                          (1.f + .6f * feedback),
                                      g, feedback);
        const float open = env.stage == Envelope::Release ? 0.f : 1.f;
        gateLevel += (open - gateLevel) * std::min(1.f, 400.f / rate);
        const float amp =
            (p.gate > .5f ? gateLevel : shape) * (.28f + .72f * velocity);
        last = std::tanh(low * 1.9f * p.drive) / std::sqrt(std::sqrt(p.drive)) *
                   amp +
               stealTail;
        stealTail *= 1.f - 300.f / rate;
        return last;
    }
};

// A Juno-style BBD chorus: one triangle LFO sweeps two short delays in
// opposite directions. The wet path loses its top end like a BBD line.
class Chorus
{
public:
    void reset()
    {
        delay_.fill(0.f);
        cursor_ = 0;
        phase_ = 0.f;
        tone_ = {};
    }

    std::array<float, 2> tick(float mono, float rate, float speed, float mix)
    {
        // The BBD clips softly and adds a little hiss to the wet path.
        delay_[cursor_] = softClip(.8f * mono) * 1.25f;
        seed_ = seed_ * 1664525u + 1013904223u;
        const float hiss =
            .0004f * (static_cast<float>(seed_ >> 8) / 8388608.f - 1.f);
        phase_ = wrap(phase_ + speed / rate);
        const float sweep = triangle(phase_);
        const float wet[2] = {tap((.0035f + .0019f * sweep) * rate),
                              tap((.0035f - .0019f * sweep) * rate)};
        cursor_ = (cursor_ + 1) % delay_.size();
        const float smooth = 1.f - std::exp(-2.f * kPi * 7500.f / rate);
        std::array<float, 2> out{};
        for(int side = 0; side < 2; ++side)
        {
            auto& [first, second] = tone_[side];
            first += smooth * (wet[side] - first);
            second += smooth * (first - second);
            out[side] =
                mono * (1.f - .32f * mix) + (second + hiss) * (.68f * mix);
        }
        return out;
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
    std::array<float, 4096> delay_{};
    std::array<std::array<float, 2>, 2> tone_{};
    unsigned cursor_ = 0;
    uint32_t seed_ = 22695477u;
    float phase_ = 0;
};

} // namespace mla_alpha
