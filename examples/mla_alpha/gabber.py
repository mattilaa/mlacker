#!/usr/bin/env python3
"""Write the editable mlacker project for the original Acid Downpour demo."""
from pathlib import Path

from mlack import Grid, alpha, legato, mla08, write

BPM = 170
ROWS = 32
ROOT = 45  # A2

# Pattern prefix, track name, instrument slot, note columns, inserts.
LANES = (
    ("Kick", "Gabber kick", 1, 1, (1,)),
    ("Hats", "808 hats", 2, 2, ()),
    ("Hoover", "Hardcore Hoover", 3, 1, ()),
    ("Acid", "Acid Line", 4, 1, (2,)),
    ("Pad", "Velvet Strings", 5, 3, ()),
)

# One matrix row is a two-bar scene.
SCENES = (
    ("Clouds", "intro"),
    ("Drizzle", "acid"),
    ("Storm", "drop"),
    ("Lightning", "drop2"),
    ("Eye", "break"),
    ("Pressure", "roll"),
    ("Flood", "drop2"),
    ("Last Drop", "outro"),
)

# Original A minor acid riff: semitones from the root, None for a rest.
ACID = (
    (0, 0, 12, None, 3, 0, -2, None, 0, 12, 0, 5, 3, 0, 7, -2),
    (0, 0, 12, None, 3, 0, -2, 0, 0, 12, 0, 5, 7, 8, 7, 3),
)
ACCENTS = ({0, 2, 9, 14}, {0, 2, 9, 12, 13})

# Hoover line: step, semitones, length in rows. It plays mono legato, so
# close notes glide into each other.
STABS = {
    "drop": (((0, 0, 3), (6, 0, 1.5), (8, 3, 3), (14, -2, 1.5)),
             ((0, 0, 3), (6, 0, 1.5), (8, 5, 2), (11, 3, 2), (14, -2, 1.5))),
    "drop2": (((0, 7, 2), (3, 5, 2), (6, 3, 1.5), (8, 0, 3), (14, 3, 1.5)),
              ((0, 7, 2), (3, 8, 2), (6, 7, 1.5), (8, 5, 3), (12, 3, 3.5))),
    "break": (((0, 0, 14),), ((0, -4, 7), (8, -2, 7))),
    "outro": (((0, 0, 3), (6, 0, 1.5), (8, 3, 3)), ((0, 0, 12),)),
}
CHORDS = ((57, 60, 64), (53, 57, 60))  # A minor, F major


def scene(section):
    kick, hats, hoover, acid, pad = (Grid(ROWS, lane[3]) for lane in LANES)
    line = []
    for bar in range(2):
        start = bar * 16

        # The distorted kick pounds every beat; the roll doubles up into the drop.
        if section not in ("intro", "break"):
            steps = range(0, 16, 4)
            if section == "roll":
                steps = range(0, 16, 4) if bar == 0 else (0, 4, 8, 10, 12, 13, 14, 15)
            for step in steps:
                kick.note(start + step, 0, 36, 127, 1)

        if section in ("acid", "drop", "drop2", "outro"):
            for step in (2, 6, 10, 14):
                hats.note(start + step, 0, 46, 110, 1)
        if section in ("drop", "drop2"):
            for step in (4, 12):
                hats.note(start + step, 1, 39, 100, 1)
        if section == "roll":
            for step in range(1, 16, 2):
                hats.note(start + step, 0, 42, 80 + 2 * step if bar else 80, 1)

        if section != "outro" or bar == 0:
            quiet = section in ("intro", "break")
            for step, interval in enumerate(ACID[bar]):
                if interval is None:
                    continue
                accent = step in ACCENTS[bar]
                velocity = (70 if accent else 40) if quiet else (122 if accent else 78)
                acid.note(start + step, 0, ROOT + interval, velocity, .8)

        for step, interval, length in STABS.get(section, ((), ()))[bar]:
            velocity = 100 if section == "break" else 124 if step == 0 else 112
            line.append([start + step, ROOT + 12 + interval, velocity, length])

        if section in ("intro", "break"):
            for index, pitch in enumerate(CHORDS[bar]):
                pad.note(start, index, pitch, 80, 15.5)
    for row, pitch, velocity, length in legato(line):
        hoover.note(row, 0, pitch, velocity, length)
    return [kick, hats, hoover, acid, pad]


def main():
    instruments = (
        # Long, toned bass drum for the distortion to chew on.
        ("Mla08", mla08({104: .72, 105: .82})),
        ("Mla08", mla08({122: .32})),
        # The open-filter, gliding Hoover.
        ("MlaAlpha", alpha(0, .74, brightness=.72, glide=.25)),
        ("MlaAlpha", alpha(13, .55)),
        ("MlaAlpha", alpha(2, .42)),
    )
    inserts = (
        # Drive, tone, bias, output, mix.
        ("MlaDistortion", {100: .92, 101: .78, 102: .62, 103: .42, 104: 1.}),
        ("MlaDistortion", {100: .45, 101: .82, 102: .5, 103: .58, 104: .7}),
    )
    scenes = [(name, scene(section)) for name, section in SCENES]
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_acid_downpour.mlaproj"
    write(folder, BPM, ROWS, instruments, LANES, scenes, inserts)


if __name__ == "__main__":
    main()
