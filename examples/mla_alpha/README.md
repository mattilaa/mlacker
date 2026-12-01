# Warehouse Signal

An original rave demo at 123 BPM, the tempo listed for Human Resource's
[*Dominator (Original Mix)*](https://www.beatport.com/track/dominator-original-mix/10661765).
Like that track, it puts a gliding Hoover lead over a four-on-the-floor 808
beat, offbeat hats, and a low D pedal bass. The Hoover plays in mono legato
with its filter open, as in the Hoover Glide demo below: phrases slide from
note to note, and each one scoops in after a rest. The riff is original. A held Hoover note
teases the intro, and another floats over Velvet Strings in the pad break.

Build and install **Mla Alpha** and **Mla 08** with
`./build.sh --plugins --install`. The project uses the default
`~/.local/plugins/VST3` install location.

```sh
build/cmake/bin/mlacker examples/mla_alpha_warehouse_signal.mlaproj
```

Press **Shift+M** to show the song matrix, **gg** to go to the first row,
and **Space** to play the arrangement. The four lanes run in parallel:
**L1** drums, **L2** bass, **L3** Hoover, and **L4** pad. Each cell is an
editable two-bar pattern. Row 3 is the first drop, row 5 is the pad break,
and row 7 brings the full groove back.
Run `python3 examples/mla_alpha/generate.py` to regenerate the project.

## Acid Downpour

An original early gabber demo at 170 BPM in the style of Wedlock's
*Acid Rain*. An overdriven Mla 08 kick pounds every beat under offbeat open
hats. The Acid Line preset plays a 16th-note riff, with velocity setting each
accent. In the drops, the open-filter Hoover plays a gliding mono legato
line over the top, and repeated notes strike again with a fresh scoop. The
riffs are original.

The kick and the acid line each run through an Mla Distortion insert, so
install it with the synths. Then open the project:

```sh
build/cmake/bin/mlacker examples/mla_alpha_acid_downpour.mlaproj
```

The five lanes are **L1** kick, **L2** hats and clap, **L3** Hoover, **L4**
acid, and **L5** pad. Row 2 brings in the beat, row 3 is the first drop, and
row 5 is the break. Row 6 rolls the kick into the last drop. Run
`python3 examples/mla_alpha/gabber.py` to regenerate the project.

## Hoover Glide

An original 138 BPM rave demo of the Hoover in mono legato. Brightness opens
the filter two octaves past the preset, and Glide carries each phrase
smoothly down by octaves and up by fifths. Each note in the Hoover lane lasts
until the next one starts, so the pitch slides instead of retriggering. Mla 08
drums and Alpha Pulse Bass hold the groove.

```sh
build/cmake/bin/mlacker examples/mla_alpha_hoover_glide.mlaproj
```

The lanes are **L1** drums, **L2** bass, and **L3** Hoover. Row 5 is the
Hoover alone. Run `python3 examples/mla_alpha/glide.py` to regenerate the
project.
