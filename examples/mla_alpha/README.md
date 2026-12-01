# Mla Alpha examples

These projects use nothing but [Mla Alpha](../../plugins/mla_alpha), drums
included, to show how close it comes to a Roland Alpha Juno 2. Build and
install it with `./build.sh --plugins --install`. The projects use the
default `~/.local/plugins/VST3` install location.

In mlacker, press **Shift+M** to show the song matrix, **gg** to go to the
first row, and **Space** to play. Each matrix cell is an editable pattern.
Run a project's generator, such as `python3 examples/mla_alpha/tour.py`, to
regenerate it. The generators read the presets from the plugin source, and
`alpha()` in `mlack.py` takes edit parameter changes by name, such as
`alpha("Hoover", .7, edits={"Cutoff": 3000})`. The riffs are original.

## Alpha Tour

Every preset in a phrase that suits it, at 120 BPM, four bars per row. Rows 1
to 10 play each pad alone over a slow A minor progression. The rest show
Pulse Bass, Saw Lead, the Hoover as stabs and as a gliding line, Acid Line,
Gabber Lead, and the Alpha drum kit on its own. The Feature lane changes
preset from row to row.

```sh
build/cmake/bin/mlacker examples/mla_alpha_tour.mlaproj
```

## Hoover Solo

Nothing but the Hoover, at 138 BPM. Rows 1 to 3 play it poly, so each note
scoops up into pitch: single stabs, stabs doubled in octaves, and held
chords. Rows 4 to 6 play a second instance in mono legato with the filter
opened, so phrases glide down by octaves and up by fifths. The last rows
answer one with the other.

```sh
build/cmake/bin/mlacker examples/mla_alpha_hoover_solo.mlaproj
```

## Warehouse Signal

An original rave demo at 123 BPM, the tempo listed for Human Resource's
[*Dominator (Original Mix)*](https://www.beatport.com/track/dominator-original-mix/10661765).
Like that track, it puts a gliding Hoover lead over a four-on-the-floor
beat, offbeat hats, and a low D pedal bass. The Hoover plays in mono legato
with its filter open: phrases slide from note to note, and each one scoops in
after a rest. Velvet Strings carries the pad break. Row 3 is the first drop,
row 5 is the pad break, and row 7 brings the full groove back.

```sh
build/cmake/bin/mlacker examples/mla_alpha_warehouse_signal.mlaproj
```

## Wedlock style

An original 1994-style Dutch hardcore demo at 179 BPM in C# minor, in the
manner of Wedlock's *Acid Rain*. Gabber Lead is the hoover's PWM saw, sub and
chorus with the pitch sweep removed and the VCA driven hard, so it plays a
tight, syncopated staccato riff anchored on C# with D#, E and G# tension. The
overdriven Analog Kick pounds every beat, and an Acid Line bubbles on the same
C# groove underneath. Each row is four bars: row 3 is the first drop, row 5
is the break, and row 6 rolls the kick into the last drops.

```sh
build/cmake/bin/mlacker examples/mla_alpha_wedlock_style.mlaproj
```
