# Mla SID

A VST3 synthesizer instrument in the style of the Commodore 64's MOS 6581 and
8580 SID sound chip (subcategory `Instrument|Synth`): three oscillators with
triangle, sawtooth, pulse and noise waveforms, ring modulation and hard sync,
the SID's ADSR envelopes, and its multimode filter. Every SID register can be
written from a MIDI CC, and the usual knobs of a MIDI keyboard play the
waveform, cutoff, resonance and envelope.

The chip is MLang: `src/mla_sid_dsp.mla` emulates the SID and is driven only
by register writes, like the real chip. The C++ layer (`src/plugin.cpp`) is
the "player routine" a C64 music program would be: it turns MIDI notes into
FREQ and GATE writes, runs glide, vibrato, arpeggios, pulse-width and filter
sweeps once per video frame, and maps parameters and CCs onto the registers.

## The chip

- **Oscillators.** 24-bit phase accumulators clocked at the C64's clock
  (985248 Hz PAL or 1022727 Hz NTSC). Note pitches are rounded to the 16-bit
  FREQ register, as on a C64. Noise is the SID's 23-bit LFSR, clocked by the
  oscillator, so its colour follows the note.
- **Combined waveforms** AND their outputs, as early emulators did. Noise
  combined with another waveform writes the AND back into the LFSR, which
  locks up (silent noise) until **Test** is set, as on the chip.
- **Ring modulation** XORs a voice's triangle with its source voice's MSB;
  **hard sync** restarts it when the source's MSB rises. Voice 1's source is
  voice 3, voice 2's is voice 1, voice 3's is voice 2.
- **Envelopes** are the SID's: the 16 attack times from 2 ms to 8 s (decay and
  release three times longer), the exponential decay, sustain at 17 × the
  nibble. Raising the sustain while a note sustains does not raise its
  level, as on the chip. The **ADSR bug** is there: after a slow release a
  fast attack may wait up to 33 ms for the 15-bit rate counter to wrap, and
  a gate toggled at full level freezes the envelope. **Hard Restart** (on
  by default) avoids both, as C64 players do.
- **Filter.** 12 dB/octave, low-, band- and high-pass summed, 11-bit cutoff,
  4-bit resonance. The **6581**'s cutoff is an S-shaped curve (flat at the
  bottom, steep in the middle, a small drop at FC 1024), its filter input saturates,
  its voices sit on a DC offset that thumps with the envelope, and volume
  writes click (the "$D418 digi" trick works). The **8580** is linear from
  30 Hz to 12 kHz,
  more resonant and clean.
- The chip runs at about 384 kHz (8× at 44.1/48 kHz) and is decimated
  through an 8th-order low-pass, so the raw waveforms alias little. The
  output is AC-coupled at 16 Hz like the C64's. By default it is mono on both
  channels; register programs can pan individual dry voices.

The emulation is written for mlacker from the MOS 6581 data sheet and the
chip's publicly documented behaviour. Its filter curves and analog levels are
its own, not measurements of a particular chip, and it contains no code or
tables from GPL emulators.

## Playing

**Play Mode** decides which SID voices the keys play. Voices with **Keys**
off ignore notes.

| Mode     | Keys play |
|----------|-----------|
| Poly     | Up to three notes, one voice each. A fourth note takes the voice released longest ago, else the oldest. |
| Unison   | Every voice plays the newest note, each with its own **Transpose** and **Detune** (a fat stacked lead). Overlapping notes are legato and glide. |
| Arp      | The held notes, lowest to highest, one every **Arp Speed** frames on all voices: the C64 chord arpeggio. |
| Channels | MIDI channel 1 plays voice 1, channel 2 voice 2, channel 3 voice 3 (channel n: voice n mod 3), each one note at a time: three tracker tracks, three SID voices. |

**Link Voices** (on by default) makes voices 2 and 3 use voice 1's waveform,
pulse width, envelope and filter routing, so a Poly or Unison patch is set on
voice 1 alone. Turn it off for a different sound on each voice.

A voice with **Keys** off keeps sounding at its **Freq** (or the frequency
its FREQ registers were last written with), gated along with the notes: a
drone, or a sync or ring modulator for another voice. With **3 Off** and
**V3 Mod**, voice 3 becomes an LFO for the filter, as in many C64 tunes.

Velocity does nothing by default, as on the SID; **Velocity** sets how much
it scales a note's level.

The "player" works once per video frame (50 Hz PAL, 60 Hz NTSC), as C64
music players do: glide, vibrato, the pulse-width sweep, the filter envelope,
V3 Mod and arpeggios step at that rate. **Player Speed** runs it 2, 4 or 8
times per frame (the C64's "multispeed" tunes) for smoother modulation.
Notes start and end sample-accurately.

## MIDI controllers

| CC | Controls |
|----|----------|
| 1 (mod wheel) | Vibrato depth |
| 5 | Glide |
| 7 | Output |
| 70 | V1 Waveform |
| 71 | Resonance |
| 72 | V1 Release |
| 73 | V1 Attack |
| 74 | Cutoff |
| 75 | V1 Decay |
| 76 | Vibrato Rate |
| 77 | V1 Pulse Width |
| 78 | Vibrato Delay |
| 79 | V1 Sustain |
| 80 | Filter Mode |
| 81 | PW Sweep |
| 82 | Filter Env |
| 83 | Play Mode |
| Pitch bend | ± Bend Range semitones |
| 20 .. 44 | SID registers $D400 .. $D418 (below) |

With Link Voices on, the V1 controls are the whole patch's.

### Programming legato and filter movement

Set **CC83 = 42** for Unison, then overlap the next note with the previous
one: the newest note changes pitch without restarting the envelope. A short
overlap such as `0.02` row is sufficient. **CC5** sets the glide time:
`2 × (CC5 / 127)²` seconds. For example, 28 is approximately 97 ms and 16 is
approximately 32 ms. Set CC5 to 0 for an immediate pitch change; it leaves
Unison's legato envelope behavior enabled. CC83 = 0 returns to Poly.
Only enable **Keys** on the voices you want to sound. Unison's voice transpose
controls can supply an octave bass from a single line of notes.

For a low-pass sweep, enable the voices' **Filter** routing, set **CC80 = 18**
(LP), then automate **CC74** (cutoff) and **CC71** (resonance). CC80 = 54 selects
LP+BP, 73 selects HP, and 127 sums LP+BP+HP. Filter mode Off silences routed
voices; turn off their Filter routing for a bypass. Parameter and register CC
writes are ordered before notes at the same sample offset.

### Register CCs

CC 20 + *r* writes SID register $D400 + *r*. A CC has seven bits, so the CC
value is mostly the register's top seven bits (CC = register / 2), and the
bit that does not fit is filled in so that CC 0 writes $00 and CC 127 the
maximum:

| CC | Register | CC value |
|----|----------|----------|
| 20, 27, 34 | Voice 1/2/3 FREQ Lo | register / 2; bit 0 copies bit 7 |
| 21, 28, 35 | Voice 1/2/3 FREQ Hi | register / 2; bit 0 copies bit 7 |
| 22, 29, 36 | Voice 1/2/3 PW Lo | register / 2; bit 0 copies bit 7 |
| 23, 30, 37 | Voice 1/2/3 PW Hi | 0..127 spans 0..15 (CC / 8) |
| 24, 31, 38 | Voice 1/2/3 Control | register / 2: Noise 64, Pulse 32, Saw 16, Triangle 8, Test 4, Ring 2, Sync 1. GATE is the keys'. |
| 25, 32, 39 | Voice 1/2/3 Attack/Decay | register / 2; bit 0 copies bit 7 |
| 26, 33, 40 | Voice 1/2/3 Sustain/Release | register / 2; bit 0 copies bit 7 |
| 41 | FC Lo | 0..127 spans 0..7 (CC / 16) |
| 42 | FC Hi | register / 2; bit 0 copies bit 7 |
| 43 | Res/Filt | resonance × 8 + routing (Filt 3: 4, Filt 2: 2, Filt 1: 1); FILTEX stays 0 |
| 44 | Mode/Vol | register / 2: 3 Off 64, HP 32, BP 16, LP 8, + volume / 2; volume bit 0 copies bit 3 |

So `$41` (pulse, gated) is CC 24 = 32, `$81` (noise) is 64, `$11`
(triangle) is 8; `$F8` in Sustain/Release is 124; `$1F` in Mode/Vol is 15.
A register CC sounds at once and sample-accurately, and lasts until the next
write to that register or parameter: the plug-in's parameters are the patch,
register CCs play over it (the parameter editor keeps showing the patch).
Notes own pitch and gate: FREQ writes reach voices with Keys off, and the
Control register's GATE bit always comes from the keys. With Link Voices
on, voice 2 and 3 registers other than FREQ follow voice 1's.

Register CCs make tracker-style SID programming possible: a CC 24 column
switching `64` (noise) on the first row of a note and `32` (pulse) on the
next is the classic C64 drum or "noise attack" lead.

## Timed SID register programs

Mla SID also accepts non-commercial MIDI SysEx register-frame packets, used by
the [Central Park project](../../examples/last_ninja_2). They bypass the keyboard
player and drive the oscillators of one chip with complete eight-bit register
values. The existing 93 parameters and their IDs are
unchanged. Output, Chip, Clock and Hard Restart remain the DSP settings.

Without the MIDI F0/F7 delimiters, a packet is:

```
7D 4D 53 49 44 01 bank count us0 us1 us2 flags [ring0 ring1 ring2] [volume] [frame ...]
```

`bank` is 0–3, addressing registers 0–6, 7–13, 14–20 or 21–24. `count` is 1–6.
The three little-endian seven-bit `us` bytes give the frame interval in
microseconds (1,000–100,000). Flag 1 resets the chip and queued frames and is
valid only on bank 0. Flag 2 adds per-frame stereo placement on voice banks
0–2. Flags 4, 8 and 16, also for banks 0–2, are described under
[Score programs](#score-programs). Flags may be added together. Each frame holds a gate-reset byte (0/1), a
high-bit mask, an optional pan byte, and seven low-seven-bit register bytes
(four on bank 3). Pan runs from 0 (left) through 50 (centre) to 100 (right).
Without flag 2, the voice is centred. Pan changes are smoothed; the shared
filtered signal remains centred and averaging left/right retains the mono mix.
Mask bit n is register byte n's bit 7. Bank 3's gate-reset byte must be zero.
A voice gate reset writes its control register with GATE clear before the
frame's envelope and final control value, preserving same-frame retriggers.

The first frame sounds at the SysEx event's sample offset; later frames remain
sample-timed across audio blocks. A fixed queue holds up to 64 frames. Invalid
packets are ignored without changing an active program. All payload bytes
must be seven-bit MIDI data; a packet is at most 76 bytes before F0/F7.

While this player is active, notes 0–5 act as silent stop guards. Pairs 0/1,
2/3 and 4/5 belong to voices 1, 2 and 3 respectively. Once a guard above 1 is
used, releasing all guards for a voice clears its GATE and queued voice writes
without stopping the other matrix lanes. Releasing the last guard cancels all
queued writes and mutes chip volume. Older programs using only guards 0/1
retain their whole-chip behavior. A voice played alone starts at full chip
volume; shared-register packets override that default during matrix playback.
On a fresh start, output filters settle to the initial mixer DC after all
same-timestamp register banks are applied, preventing a 6581 startup click.
Later volume writes retain their normal DAC behavior.

### Score programs

Flag 8 marks a program that plays one voice per plug-in, so that a song can
give each of its sounds an instrument and a mixer channel. Its notes are not
guards: they show the pitches being played, anywhere on the keyboard, and
releasing the last one releases the voice. The voice is also released when
packets stop arriving, so a pattern can be started in the middle of a note.
Chip volume is 15, or the volume byte (0–15) that flag 16 adds to the header.
A note played once the program has stopped returns to the keyboard player.

Ring modulation and hard sync need a second oscillator of the same chip. Flag 4
adds the 16-bit FREQ of the voice's source (low seven bits, middle seven, top
two) to the header; the source runs silently from the packet's first frame.
An ordinary keyboard note above 5 leaves this player, resets the chip and
restores the patch. Register playback state is transient; the score stores
the packets themselves.

## Parameters

| ID  | Name | Range | Notes |
|-----|------|-------|-------|
| 100 | Output | -60 .. +6 dB (bottom = off) | CC 7. |
| 101 | Chip | 6581 / 8580 | |
| 102 | Clock | PAL / NTSC | Pitch grid, frame rate. |
| 103 | Play Mode | Poly / Unison / Arp / Channels | |
| 104 | Link Voices | Off / On | Default On. |
| 105 | Glide | 0 .. 2 s | |
| 106 | Bend Range | 0 .. 24 st | Default 2. |
| 107 | Pitch Bend | | The pitch bend wheel. |
| 108 | Vibrato | 0 .. 1 st | Mod wheel. Triangle. |
| 109 | Vibrato Rate | 0.5 .. 12 Hz | Default 6 Hz. |
| 110 | Vibrato Delay | 0 .. 2 s | Fades vibrato in after a note starts. |
| 111 | PW Sweep | 0 .. 100 % | Pulse-width LFO depth (100 % = ±2047). Each voice's sweep is a third of a cycle apart. |
| 112 | PW Sweep Rate | 0.05 .. 10 Hz | |
| 113 | Filter Env | -100 .. +100 % | Cutoff jump (±2047) on each note, falling back. |
| 114 | Filter Decay | 0.01 .. 5 s | Time to fall to 10 %. |
| 115 | V3 Mod | Off / OSC3 / ENV3 | Reads voice 3's waveform ($D41B) or envelope ($D41C) each frame... |
| 116 | V3 Mod Amount | -100 .. +100 % | ...and adds it to the cutoff (100 % = 2047 at 255). |
| 117 | Arp Speed | 1 .. 16 frames | Default 2. |
| 118 | Player Speed | 1x / 2x / 4x / 8x | Frame ticks per video frame. |
| 119 | Hard Restart | Off / On | Default On. |
| 120 | Velocity | 0 .. 100 % | Velocity to level. |
| 121 | Cutoff | 0 .. 2047 | FC; default 1400. CC 74. |
| 122 | Resonance | 0 .. 15 | CC 71. |
| 123 | Filter Mode | Off, LP, BP, LP+BP, HP, LP+HP, BP+HP, LP+BP+HP | Default LP. Off silences the voices routed to the filter, as on the chip. |
| 124 | Volume | 0 .. 15 | Default 15. |
| 125 | 3 Off | Off / On | Mutes voice 3 unless it goes through the filter. |

Each voice *v* (0..2) has the parameters 200 + 20 *v* + field:

| Field | Name | Range | Notes |
|-------|------|-------|-------|
| 0 | Waveform | Off, Tri, Saw, Tri+Saw, Pulse, ..., Noise, ..., All | The Control register's top nibble. Default Pulse. |
| 1 | Pulse Width | 0 .. 4095 | Default 2048 (50 %). |
| 2 | Attack | 2 ms .. 8 s (16 steps) | Default 2 ms. |
| 3 | Decay | 6 ms .. 24 s (16 steps) | Default 750 ms. |
| 4 | Sustain | 0 .. 15 | Default 10. |
| 5 | Release | 6 ms .. 24 s (16 steps) | Default 300 ms. |
| 6 | Sync | Off / On | |
| 7 | Ring | Off / On | Needs a triangle. |
| 8 | Test | Off / On | Holds the oscillator; unlocks noise. |
| 9 | Filter | Off / On | Routes the voice through the filter. Default On. |
| 10 | Keys | Off / On | Default On. |
| 11 | Transpose | ±24 st | |
| 12 | Detune | ±50 cents | |
| 13 | Freq | 0, 0.05 .. 3900 Hz | The frequency with Keys off. Default 440 Hz. |

The register CC targets are hidden parameters 300 .. 324. Parameter IDs are
stable, and new parameters are appended.

## In mlacker

1. **Track → Create Instrument track**, then **Instrument → Add instrument**
   and choose `MlaSid.vst3`.
2. Enter notes. Add CC columns (**Track → Automation → Add CC column**) for
   `cc:74` (cutoff), `cc:70` (waveform), or any register, `cc:20` .. `cc:44`.
3. For three independent SID voices, like a C64 tracker, set **Play Mode** to
   Channels and assign the same instance to three adjacent Instrument
   tracks. mlacker gives each track that shares an instance its own MIDI
   channel (track index mod 16), and channel *n* plays voice *n* mod 3, so the
   three tracks play the three voices.

Two example projects use it. They expect the plug-in in
`~/.local/plugins/VST3` (`./build.sh --plugins --install`).

- `examples/mlasidtest.mlaproj` is a short C64-style tune in the pattern list
  (A minor, 125 BPM): nine patterns, each holding all the parts. Instrument 1
  (a 6581 in Channels mode) plays the Lead, Bass and Drums tracks on its
  three voices; instrument 2 (an 8580 in Arp mode) arpeggiates the chords.
- `examples/mlasidmatrix.mlaproj` is made for the song matrix (**Shift+M**).
  Each lane is one part with its own Mla SID: **L1** Drums, **L2** Bass,
  **L3** Arpeggio, **L4** Lead. Every pattern is the same four bars (Am9,
  Fmaj7, Cadd9, Gadd9: stacked fifths with added tones; the bass plays root,
  fifth and octave), so any variation fits any row, and every pattern sets its instrument's
  whole sound with CCs on its first row (waveform, pulse width, envelope,
  filter, vibrato, PW sweep, glide). Swapping one cell changes that part's
  notes and sound while the other lanes play on:

  | Lane | Variations |
  |------|------------|
  | L1 Drums | Hats Intro, Beat A, Beat B, Beat Half, Beat Electro, Beat End |
  | L2 Bass | Bass Saw (octaves), Bass Pulse (syncopated, resonant), Bass Long (whole notes, slow resonant saw), Bass Walk (walking pulse) |
  | L3 Arpeggio | Arp Soft (triangle), Arp Pulse (cutoff sweep), Arp Sweep (resonant band-pass), Arp High (sawtooth an octave up, high-pass) |
  | L4 Lead | Lead A (pulse with vibrato and PW sweep), Lead B Saw (sawtooth with glide), Lead C Noise (16th arpeggios, noise attacks), Lead D Flute (triangle, slow attack, deep vibrato) |

- `examples/mlasidturbo.mlaproj` is a racing-game title intro in the style of
  late-80s C64 arcade conversions (an original tune, E minor, 140 BPM), also
  for the matrix. Everything is Mla SID, the drums included. Lanes: **L1**
  Drums (Start, Drive, Drive Fill with toms, Half Time, Finish), **L2** Bass
  (Run: 16th-note octaves, Fifths, Hold), **L3** Arpeggio (one-frame chords
  in stacked fifths: Fast, Bright, Soft), **L4** Lead (Theme, Answer, Hold,
  and Sync Theme on its own instrument: a sawtooth hard-synced 16 semitones
  above its source voice) and **L5** FX (Engine Riser: noise gliding up over
  four bars; Pass By: a car flashing past).

The examples show off register CCs. The drums are one SID voice whose waveform and
decay are written per hit: a kick is noise for one 1/64 step, then triangle
(`64 8 . .` in the voice's Control register CC), and the hats are noise with
a short or long decay (Attack/Decay register CC). Noise attacks on lead
notes work the same way (`64 32 . .`), and CC 74 sweeps the filters.

## Build and test

From the repository root, `./build.sh --plugins` builds every plug-in,
including this one (`--install` copies it to the plug-in directory). On its
own:

```sh
../../subprojects/mlang/build/mlang pkg --config mlang.toml run build   # -> build/cmake/VST3/Release/MlaSid.vst3
../../subprojects/mlang/build/mlang pkg --config mlang.toml run test
```

`tests/mla_sid_tests.cpp` loads the built bundle through the SDK hosting
classes and checks rendered audio:

- bus layout and the CC map
- silence, no thump at start-up, exact zeros after a release
- pitch on the FREQ grid (A4 = 440 Hz) and pitch bend
- sample-accurate notes and register writes
- the envelope times, sustain level and release, and the ADSR bug with and
  without hard restart
- the waveforms (the sawtooth's 1/n partials, a 25 % pulse's missing 4th
  partial, noise), the filter on both chips, high-pass, filter mode Off
- register CCs: Control, Sustain/Release, Mode/Vol, FC Hi, Res/Filt
- Poly voice stealing, Unison transposes, glide and legato, the arpeggio,
  Channels
- hard sync, ring modulation, vibrato, the filter envelope, V3 Mod, velocity
- state round trips and bounded output

Given an output directory as a second argument, the test runner also writes
example sounds there as WAV files. The SDK's `validator` passes (47/47).
mlacker's host test (`tests/vst3_tests.cpp`) also loads the bundle, plays a
note and writes $D418 from an instrument CC.
