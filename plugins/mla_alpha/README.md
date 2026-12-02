# Mla Alpha

Mla Alpha is a six-voice VST3 instrument modeled on the architecture of the
Roland Alpha Juno 2. Each voice mixes a saw, optionally chopped by a PWM pulse an octave up, a
pulse, a sub
oscillator one or two octaves down, and noise. The DCO and PWM LFO run
freely, so notes start at any phase. A high-pass filter feeds a resonant
24 dB/octave low-pass filter, modeled as four saturating OTA stages with
global feedback, like the IR3R05. Loud notes and resonance compress, and
resonance thins the bass as it rises, as on the original. PWM sweeps one way,
as on the Alpha Juno: the LFO narrows the pulse from its set width and back. For
analog character, the DCO ramp bows slightly as a charging capacitor does,
each voice slot has its own small cutoff offset, each note drifts by a few
cents, and the chorus's BBD path clips softly and adds a little hiss. A four-time,
three-level envelope with exponential segments shapes pitch, cutoff and
volume. Each patch sets its own LFO rate and delay. A separate PWM LFO and a
Juno-style stereo BBD chorus add movement. The filters and chorus are DSP
models, and the patches are original.

## Presets

Set **Preset** to a number from the table in mlacker's instrument editor.
VST3 hosts with a program browser display the preset names. Choosing a preset
loads its settings into the edit parameters, as on the Alpha Juno, and you
can then change any of them. The host saves the preset, the edits and the
trims with the project.

| Number | Preset | Sound |
| --- | --- | --- |
| 0 | **Oldskool Hardcore Hoover** | Octave-chopped saw, fast PWM pulse, sub two octaves down, pitch scoop, fast chorus |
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
| 13 | Acid Line | Resonant saw with a snapping filter; velocity sets the accent |
| 14 | Gabber Lead | Hoover waveform as a tight, overdriven staccato lead with no pitch sweep |
| 15 | Analog Kick | Square with a 30-semitone pitch drop, overdriven; note length sets the boom |
| 16 | Noise Hat | High-passed noise; a short note is closed, a long note open |
| 17 | Noise Snare | Noise over a square body with a pitch drop |

The Hoover is an original patch in the style of the old-school hardcore
Alpha Juno hoover. Its saw is chopped by a pulse an octave up, as on the
original. The envelope scoops the pitch up into each note, and gate VCA mode
ends notes cleanly. Play it low and doubled in octaves for the full rave sound. The pad bank is an
original set of ten patches.

The drum presets build a kit from the DCO, as players did on the Alpha
Juno: play the kick around C2, the snare around D3, and the hat around C6.
Presets can also drive the VCA. The Alpha Juno distorts when its VCA level is
set high, and Gabber Lead, Acid Line and the drums use that for grit.

The [examples](../../examples/mla_alpha) use nothing but Mla Alpha, drums
included. Alpha Tour plays every preset, Hoover Solo plays only the Hoover,
Warehouse Signal is a gliding-hoover rave track, and the Wedlock-style demo
is a single Gabber Lead pattern at 179 BPM.

## Edit parameters

Every setting of the sound is a parameter, in the order of the Alpha Juno
panel. Sounding notes follow edits at once. In mlacker the editor shows them
normalized from 0 to 1; hosts that show units display the values below.

| Group | Parameters | Range |
| --- | --- | --- |
| DCO | Saw, Pulse, Sub and Noise Level | 0 to 1 |
| | Pulse Width, the widest pulse | 0.02 to 0.98 |
| | PWM Depth, how far the LFO narrows it | 0 to 0.96 |
| | PWM Rate | 0.05 to 20 Hz |
| | Saw Chop, from a plain saw to one chopped by the octave-up pulse | 0 to 1 |
| | Sub Width; Sub Octave, one or two octaves down | 0.05 to 0.95; 1 or 2 |
| VCF and HPF | Cutoff; HPF Cutoff | 20 Hz to 20 kHz; 10 Hz to 8 kHz |
| | Resonance, up to self-oscillation | 0 to 1 |
| | VCF Env Depth; VCF LFO Depth | −6 to 6 octaves; 0 to 4 octaves |
| ENV | DCO Env Depth, the pitch envelope | −48 to 48 semitones |
| | Env T1 to T4 (attack, break, decay, release) | 1 ms to 12 s |
| | Env L1 to L3 (attack, break, sustain level) | 0 to 1 |
| Chorus | Chorus Mix; Chorus Rate | 0 to 1; 0.05 to 10 Hz |
| LFO | Vibrato Depth; LFO Rate; LFO Delay | 0 to 2 semitones; 0.05 to 20 Hz; 0 to 5 s |
| VCA | Gate VCA, which holds the level while the key is down | off or on |
| | VCA Drive, overdrive from a hot VCA | 1 to 8 |

## Controls

Brightness, Resonance, PWM, Pitch Envelope, Attack, Release, and Chorus Mix
are offsets from the edit parameters, for quick changes and MIDI control. Their midpoint leaves the preset's
setting intact. Output ranges from mute to full level. The synth responds to
MIDI velocity, pitch bend (±2 semitones), mod wheel, and sustain. Hosts with
VST3 MIDI mapping can also send CC 5 for glide, CC 7 for output, CC 71 for
resonance, CC 72 for release, CC 73 for attack, CC 74 for brightness, and
CC 93 for chorus mix.

**Glide** is portamento. At 0 the synth is polyphonic. Above 0 it plays one
voice in legato: a key pressed while another is held glides there without
restarting the envelope, and releasing it glides back to the newest key still
held. In a tracker, a note that starts as the previous one ends also glides. A
repeated key strikes the note again.
The knob sets the glide time, from 5 ms to 0.6 s.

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
