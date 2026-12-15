# Last Ninja 2 — Central Park, reference performance

```sh
build/cmake/bin/mlacker examples/last_ninja_2_central_park.mlaproj
```

Escape dismisses the credits. **Shift+M**, then **Space**, plays the whole song
from the matrix. Space in the pattern editor loops the selected pattern.
Requires Mla SID 0.4.3 or later, which plays score programs
(`./build.sh --plugins --install`).

The source of truth is the supplied
[Central Park in-game recording](https://www.youtube.com/watch?v=CoGFV_xxR64).
The project follows the matching original C64 player, **HVSC subtune 2**, by
**Matt Gray**, released by **System 3 in 1988**. The separate loading tune and
Chris Holm MIDI arrangement are not used to determine this version's notes,
section order, timing or mix.

## Sequence, sound and mix

The original player is traced offline into full eight-bit SID register frames.
Pulse-width movement, glide ramps, envelopes, waveform changes and ring
modulation are the player's own. There are no extra lead presets, doubled MIDI
layers or replacement drums.

The original shares three voices between more than three sounds: one voice
plays the arpeggio, the kick and the snare in turn. Here every sound has its
own matrix lane, Mla SID instrument and mixer channel:

| Lane | Sound | SID voice | Placement |
|------|-------|-----------|-----------|
| Bass | Bass line, later with a noise attack on every note | 1 | 40% left; centred with the noise attack |
| Sub bass | The same line below the bass | 2, and four hits on 3 | 40% right; centred with the noise attack |
| Lead | Melody, echo arpeggios and a ring-modulated pad | 2 | 40% right |
| Arp | Octave arpeggio and a ring-modulated pad | 3 | 40% left |
| Kick | Falling triangle with a burst of noise | 3 | Centre |
| Snare | Falling pulse alternating with noise | 3 | Centre |

Mute, pan, level and insert effects therefore apply to one sound. The song is
**125 BPM**: the player steps every six video frames, which makes every note
start and end on a 1/16 row. A row holds its six register frames, and the NOTE
column shows the pitch they start on.

Each pattern is **one bar of 16 rows**. Bars that repeat exactly share a pattern,
so the 177 bars need 157 patterns. The matrix has one row per bar and leaves a
cell empty where a sound rests. The bass enters at bar 3. The original volume
fade starts in bar 170 and reaches zero in bar 177, after about 5:38.

Frames are 20 ms apart, 0.25% slower than a PAL C64: about 0.8 seconds over the
tune. Playback begins with the original player, without the video's lead-in.

Some details differ from three voices on one chip:

- A sound's envelope starts at zero where the chip would continue from the
  previous sound on that voice. With the usual 2 ms attack this is inaudible.
  The pad at bar 59 has a five-second attack, so its first frame lifts the
  envelope to the level it starts from on the chip.
- Oscillators on different instruments keep their own phases, so low notes of
  the bass and sub bass can add up a little differently.
- Volume steps of the fade fall on rows, at most five frames from the original.

Levels, tone and stereo width match a render of the original arrangement on one
Mla SID: overall level within 0.1 dB, octave bands within 0.3 dB. Musical voices
sit 40% left or right as before. Pass `--width 0` to the generator for mono.

A sound can be auditioned alone in the pattern editor, from any row. Once
playback stops, the instrument answers the keyboard with its own patch again.

## Credits and rights

The notice appears whenever the project opens and survives Save and Save As.
It credits Matt Gray, the original System 3 release and the reference video.
Music rights remain with their respective owners. The music is not covered by
mlacker's software license; attribution grants no redistribution, publication
or commercial-use rights.

The reference SID is obtained separately from
[HVSC](https://hvsc.de/download/C64Music/MUSICIANS/G/Gray_Matt/Last_Ninja_2.sid).
Its [STIL entry](https://hvsc.de/download/C64Music/DOCUMENTS/STIL.txt) names
subtune 2 as Central Park (in-game).

## Reproduce and check

```sh
python3 -m venv build/last_ninja_2/venv
build/last_ninja_2/venv/bin/pip install py65==1.2.0
build/last_ninja_2/venv/bin/python examples/last_ninja_2/generate.py /path/to/Last_Ninja_2.sid
python3 tests/last_ninja_2_tui_smoke.py build/cmake/bin/mlacker ~/.local/plugins/VST3/MlaSid.vst3
```

The source SID SHA-256 is
`7686b46aada0a107dd9717b47e76209acca9e47b92a6ea10657fcbd63f24588a`.
The decoded register program SHA-256 is
`30a1ad6b1e1da35e45ab47cbe5138d47a66c0d9a814bfcd08ba51a1b9a4c9c2b`,
over every sounding frame's registers, retrigger, placement and volume.
`--plugin` changes the saved bundle path; `--output` changes the project
destination.

The plugin tests cover score programs: rows of six frames, pitches as notes,
release by note-off and at the end of the packets, chip volume and the ring
source, alongside the guarded register programs. The project test checks the
whole arrangement, source landmarks, unique patterns, centred percussion,
responsive playback, pattern transitions and saved credits. No changes to
`subprojects/mlang` are required.

## Separate MIDI adaptation

The earlier editable MIDI version is preserved at
`examples/last_ninja_2_midi.mlaproj`, with its generator at
`examples/last_ninja_2/generate_midi.py`. It is a comparison arrangement and is
not the reference performance. See [its notes](MIDI-arrangement.md).
