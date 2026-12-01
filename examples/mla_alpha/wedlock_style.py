#!/usr/bin/env python3
"""Write the editable mlacker project for the Wedlock-style gabber demo: an
original 1994-style Dutch hardcore track in the manner of Acid Rain. Every
part is Mla Alpha, and the grit comes from its VCA drive."""
from pathlib import Path

from mlack import CLOSED, HAT, KICK, OPEN, SNARE, Grid, alpha, write

BPM = 179
ROWS = 64  # Four bars per scene.
LEAD = 61  # C#4
ACID = 37  # C#2

# Pattern prefix, track name, instrument slot, note columns, inserts.
LANES = (
    ("Kick", "Analog Kick", 1, 1, ()),
    ("Snare", "Noise Snare", 2, 1, ()),
    ("Hats", "Noise Hat", 3, 1, ()),
    ("Lead", "Gabber Lead", 4, 1, ()),
    ("Acid", "Acid Line", 5, 1, ()),
    ("Pad", "Velvet Strings", 6, 3, ()),
)

SCENES = (
    ("Static", "intro"),
    ("Pressure", "groove"),
    ("Rain", "drop"),
    ("Downpour", "answer"),
    ("Eye", "break"),
    ("Roll", "roll"),
    ("Flood", "drop"),
    ("Storm", "answer"),
    ("End", "outro"),
)

# An original staccato C# minor riff: (step, semitones from C#). It leans on
# the root with half-step and minor-third tension from D#, E and G#.
CALL = (
    ((0, 0), (2, 0), (3, 3), (5, 0), (6, 2), (8, 0), (10, -5), (11, 0),
     (13, 3), (14, 2)),
    ((0, 0), (2, 0), (3, 3), (5, 0), (6, 2), (8, 7), (10, 3), (11, 2),
     (13, 0), (14, -2)),
)
ANSWER = (
    ((0, 0), (1, 0), (3, 2), (4, 3), (6, 0), (7, -5), (9, 0), (11, 3),
     (12, 2), (14, 0), (15, 2)),
    ((0, 3), (1, 3), (3, 2), (4, 0), (6, 7), (8, 3), (10, 2), (12, 0),
     (14, -2), (15, -5)),
)

# A bubbling acid line on the same C# groove. None is a rest.
BUBBLE = (
    (0, 0, 12, None, 0, 3, 0, 12, 0, 0, 7, None, 0, 12, 3, 2),
    (0, 0, 12, None, 0, 3, 0, 12, 0, 0, 7, 8, 7, 3, 2, -2),
)
ACCENTS = ({0, 2, 7, 13}, {0, 2, 7, 11, 12})

CHORDS = ((61, 64, 68), (57, 61, 64), (59, 63, 66), (61, 64, 68))  # C#m A B C#m


def scene(section):
    kick, snare, hats, lead, acid, pad = (Grid(ROWS, lane[3]) for lane in LANES)
    for bar in range(4):
        start = bar * 16
        half = bar % 2

        if section not in ("intro", "break"):
            steps = range(0, 16, 4)
            if section == "roll":
                steps = (range(0, 16, 4), range(0, 16, 4), range(0, 16, 2),
                         range(16))[bar]
            for step in steps:
                # The drive turns the falling square into a distorted boom.
                kick.note(start + step, 0, KICK, 127, 2)

        if section in ("groove", "drop", "answer", "outro"):
            for step in (2, 6, 10, 14):
                hats.note(start + step, 0, HAT, 110, OPEN)
        if section in ("drop", "answer"):
            for step in (4, 12):
                snare.note(start + step, 0, SNARE, 104, 1)
            for step in (1, 5, 9, 13):
                hats.note(start + step, 0, HAT + 3, 70, CLOSED)

        if section in ("drop", "answer") or (section == "outro" and bar < 2):
            riff = ANSWER if section == "answer" else CALL
            for step, interval in riff[half]:
                velocity = 124 if step in (0, 8) else 108
                lead.note(start + step, 0, LEAD + interval, velocity, .7)

        if section != "outro" or bar < 2:
            quiet = section in ("intro", "break")
            for step, interval in enumerate(BUBBLE[half]):
                if interval is None:
                    continue
                accent = step in ACCENTS[half]
                velocity = (72 if accent else 40) if quiet else (122 if accent else 80)
                acid.note(start + step, 0, ACID + interval, velocity, .8)

        if section in ("intro", "break"):
            for index, pitch in enumerate(CHORDS[bar]):
                pad.note(start, index, pitch, 80, 15.5)
    return [kick, snare, hats, lead, acid, pad]


def main():
    instruments = (
        ("MlaAlpha", alpha("Analog Kick", 1.)),
        ("MlaAlpha", alpha("Noise Snare", .8)),
        ("MlaAlpha", alpha("Noise Hat", .55)),
        ("MlaAlpha", alpha("Gabber Lead", .55)),
        ("MlaAlpha", alpha("Acid Line", .45)),
        ("MlaAlpha", alpha("Velvet Strings", .42)),
    )
    scenes = [(name, scene(section)) for name, section in SCENES]
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_wedlock_style.mlaproj"
    write(folder, BPM, ROWS, instruments, LANES, scenes)


if __name__ == "__main__":
    main()
