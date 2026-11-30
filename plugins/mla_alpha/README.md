# Mla Alpha

Mla Alpha is a six-voice VST3 instrument modeled on the architecture of the
Roland Alpha Juno 2. Each voice mixes a variable-width saw and pulse, a sub
oscillator one or two octaves down, and noise. A high-pass filter feeds a
resonant 24 dB/octave low-pass filter. A four-time, three-level envelope shapes
pitch, cutoff and volume. A separate PWM LFO and stereo modulated delay chorus
add movement. The filters and chorus are DSP models, and the patches are
original.

## Presets

Set **Preset** to a number from the table in mlacker's instrument editor.
VST3 hosts with a program browser display the preset names. The host saves
the selection and parameter trims with the project. New notes use the
selected sound.

| Number | Preset | Sound |
| --- | --- | --- |
| 0 | **Oldskool Hardcore Hoover** | Low-to-high pitch sweep, gapped PWM saw, sub and wide chorus |
| 1 | Warm Analog | Rounded, slow saw pad |
| 2 | Velvet Strings | Bright ensemble with a chorus shimmer |
| 3 | Midnight PWM | Dark pulse pad with deep PWM |
| 4 | Glass Horizon | Bright, resonant pad with a slow onset |
| 5 | Slow Bloom | Gradually opening low-pass filter |
| 6 | Air Choir | Resonant pulse with a breath of noise |
| 7 | Tidal Brass | Brassy filter swell with a shorter attack |
| 8 | Deep Space | Slow modulation, long decay and a two-octave sub |
| 9 | Frosted Organ | Fast pulse pad with a strong sustain |
| 10 | Afterglow | Bright stereo swell with a long release |
| 11 | Alpha Pulse Bass | Fast, sub-heavy bass |
| 12 | Classic Saw Lead | Resonant saw lead with a small chorus |

The Hoover is an original patch in the style of the old-school hardcore
sound. Try holding a low note through the pitch sweep. The pad bank is an
original set of ten patches.

The [Warehouse Signal example](../../examples/mla_alpha) pairs the Hoover
with Alpha Pulse Bass, Velvet Strings, and Mla 08 drums.

## Controls

Brightness, Resonance, PWM, Pitch Envelope, Attack, Release, and Chorus Mix
are offsets from the selected sound. Their midpoint leaves the preset's
setting intact. Output ranges from mute to full level. The synth responds to
MIDI velocity, pitch bend (±2 semitones), mod wheel, and sustain. Hosts with
VST3 MIDI mapping can also send CC 7 for output, CC 71 for resonance, CC 72
for release, CC 73 for attack, CC 74 for brightness, and CC 93 for chorus mix.

## Build and use

From the repository root, run `./build.sh --plugins`. The result is
`build/plugins/VST3/Release/MlaAlpha.vst3`. Use the
`--install` option to put it in the configured VST3 folder. In mlacker,
create an instrument track and load `MlaAlpha.vst3`, then open the instrument
parameter editor to select a preset.

For a standalone build after fetching the VST3 SDK through mlacker:

```sh
cmake -S plugins/mla_alpha -B build/mla-alpha -DCMAKE_BUILD_TYPE=Release \
  -DVST3_SDK_ROOT="$PWD/build/deps/vst3sdk"
cmake --build build/mla-alpha --target MlaAlpha
```
