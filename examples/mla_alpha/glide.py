#!/usr/bin/env python3
"""Write the editable mlacker project for the original Hoover Glide demo."""
from pathlib import Path

from mlack import Grid, alpha, mla08, write

BPM = 138
ROWS = 32
ROOT = 52  # E3

LANES = (
    ("Drums", "808 drums", 1, 3, ()),
    ("Bass", "Alpha Pulse Bass", 2, 1, ()),
    ("Hoover", "Hoover glide", 3, 1, ()),
)

# Legato phrases: (step, semitones from the root). Each note lasts until the
# next one, so Glide carries the pitch across. None ends the phrase.
PHRASES = {
    "descend": ((0, 0), (8, -12), (14, -7), (16, -12), (24, 0), (31, None)),
    "ascend": ((0, -12), (4, -5), (8, 0), (12, 3), (16, 7), (20, 12),
               (28, 7), (31, None)),
    "swing": ((0, 0), (3, -2), (6, -5), (8, 0), (12, 12), (16, 0), (19, -2),
              (22, 3), (24, 0), (28, -12), (31, None)),
    "float": ((0, 12), (12, 0), (16, 7), (28, -5), (31, None)),
}

# Scene name, phrase, which parts play.
SCENES = (
    ("Lift", "descend", {"kick"}),
    ("Rise", "ascend", {"kick", "hats", "bass"}),
    ("Swing", "swing", {"kick", "hats", "clap", "bass"}),
    ("Climb", "ascend", {"kick", "hats", "clap", "bass"}),
    ("Float", "float", set()),
    ("Return", "swing", {"kick", "hats", "clap", "bass"}),
    ("Fall", "descend", {"kick", "hats"}),
)


def scene(phrase, parts):
    drums, bass, hoover = (Grid(ROWS, lane[3]) for lane in LANES)
    for bar in range(2):
        start = bar * 16
        if "kick" in parts:
            for step in range(0, 16, 4):
                drums.note(start + step, 0, 36, 127, 1)
        if "clap" in parts:
            for step in (4, 12):
                drums.note(start + step, 1, 39, 110, 1)
        if "hats" in parts:
            for step in (2, 6, 10, 14):
                drums.note(start + step, 2, 46, 100, 1)
        if "bass" in parts:
            for step in (2, 6, 10, 14):
                bass.note(start + step, 0, ROOT - 24, 110, 1.5)

    steps = PHRASES[phrase]
    for (step, interval), (end, _) in zip(steps, steps[1:]):
        if interval is not None:
            velocity = 124 if step == 0 else 110
            hoover.note(step, 0, ROOT + interval, velocity, end - step)
    return [drums, bass, hoover]


def main():
    instruments = (
        ("Mla08", mla08({105: .6})),
        ("MlaAlpha", alpha(11, .5)),
        # Brightness .75 opens the filter two octaves past the preset.
        ("MlaAlpha", alpha(0, .78, brightness=.75, glide=.35)),
    )
    scenes = [(name, scene(phrase, parts)) for name, phrase, parts in SCENES]
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_hoover_glide.mlaproj"
    write(folder, BPM, ROWS, instruments, LANES, scenes)


if __name__ == "__main__":
    main()
