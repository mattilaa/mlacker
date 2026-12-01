#!/usr/bin/env python3
"""Write the editable mlacker project for the Hoover Solo demo: nothing but
the Mla Alpha Hoover, played four ways."""
from pathlib import Path

from mlack import Grid, alpha, legato, write

BPM = 138
ROWS = 32
ROOT = 50  # D3

# Two Hoover instances: poly, where each note scoops in, and mono legato
# with the filter opened two octaves, where notes glide into each other.
LANES = (
    ("Stabs", "Hoover poly", 1, 3, ()),
    ("Glide", "Hoover glide", 2, 1, ()),
)

# Poly stabs: (step, semitones, length in rows).
STABS = (
    ((0, 0, 3), (6, 0, 1.5), (8, 3, 3), (14, -2, 1.5)),
    ((0, 0, 3), (6, 0, 1.5), (8, 5, 2), (11, 3, 2), (14, -2, 1.5)),
)
# Held chords: D minor and B flat major.
CHORDS = ((0, 3, 7), (-4, 0, 3))

# Legato phrases: (step, semitones). Each note lasts until the next one, so
# Glide carries the pitch across. None ends the phrase.
PHRASES = {
    "descend": ((0, 0), (8, -12), (14, -7), (16, -12), (24, 0), (31, None)),
    "ascend": ((0, -12), (4, -5), (8, 0), (12, 3), (16, 7), (20, 12),
               (28, 7), (31, None)),
    "swing": ((0, 0), (3, -2), (6, -5), (8, 0), (12, 12), (16, 0), (19, -2),
              (22, 3), (24, 0), (28, -12), (31, None)),
    "float": ((0, 12), (12, 0), (16, 7), (28, -5), (31, None)),
}

# Scene name, how the stabs play, and the glide phrase.
SCENES = (
    ("Scoop", "stabs", None),
    ("Octaves", "octaves", None),
    ("Chords", "chords", None),
    ("Descend", None, "descend"),
    ("Ascend", None, "ascend"),
    ("Swing", None, "swing"),
    ("Call", "stabs", "float"),
    ("Last", "chords", "descend"),
)


def scene(stabs, phrase):
    poly, glide = Grid(ROWS, 3), Grid(ROWS, 1)
    for bar in range(2):
        start = bar * 16
        if stabs in ("stabs", "octaves"):
            for step, interval, length in STABS[bar]:
                velocity = 124 if step == 0 else 110
                poly.note(start + step, 0, ROOT + interval, velocity, length)
                if stabs == "octaves":
                    poly.note(start + step, 1, ROOT - 12 + interval, velocity - 8, length)
        elif stabs == "chords":
            for index, interval in enumerate(CHORDS[bar]):
                poly.note(start, index, ROOT + interval, 100, 12)
    if phrase:
        steps = PHRASES[phrase]
        line = [[step, ROOT + interval, 124 if step == 0 else 110, end - step]
                for (step, interval), (end, _) in zip(steps, steps[1:])
                if interval is not None]
        for row, pitch, velocity, length in legato(line):
            glide.note(row, 0, pitch, velocity, length)
    return [poly, glide]


def main():
    instruments = (
        ("MlaAlpha", alpha("Hoover", .62)),
        ("MlaAlpha", alpha("Hoover", .74, brightness=.75, glide=.35)),
    )
    scenes = [(name, scene(stabs, phrase)) for name, stabs, phrase in SCENES]
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_hoover_solo.mlaproj"
    write(folder, BPM, ROWS, instruments, LANES, scenes)


if __name__ == "__main__":
    main()
