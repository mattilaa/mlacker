#!/usr/bin/env python3
"""Write the editable mlacker project for the original Warehouse Signal demo.
Every part, drums included, is Mla Alpha."""
from pathlib import Path

from mlack import CLOSED, HAT, KICK, NOTES, OPEN, SNARE, Grid, alpha, legato, write

BPM = 123
ROWS = 32

# Track name, instrument slot, simultaneous note columns.
TRACKS = (
    ("Analog Kick", 1, 1),
    ("Noise Snare", 2, 1),
    ("Noise Hat", 3, 1),
    ("Alpha Pulse Bass", 4, 1),
    ("Hardcore Hoover", 5, 1),
    ("Velvet Strings", 6, 3),
)

# One matrix row is a two-bar scene. Empty parts become empty cells.
SECTIONS = (
    ("Signal", "intro"),
    ("Pressure", "build"),
    ("Impact", "drop"),
    ("Answer", "reply"),
    ("Afterimage", "break"),
    ("Rebuild", "build"),
    ("Return", "reply"),
    ("Cut", "outro"),
)
LANES = ("Kick", "Snare", "Hats", "Bass", "Hoover", "Pad")


def pattern_rows(section, second_build=False):
    rows = [[f"{row + 1:03d}"] + [""] * (4 * sum(t[2] for t in TRACKS))
            for row in range(ROWS)]

    def note(row, column, pitch, velocity, length, delay=0):
        offset = 1 + column * 4
        rows[row][offset:offset + 4] = (
            f"{NOTES[pitch % 12]}{pitch // 12 - 1}", str(velocity),
            f"{length:.2f}", f"{delay:.2f}",
        )

    line = []
    for bar in range(2):
        start = bar * 16
        if section != "break":
            kicks = (0, 4, 8, 12)
            if section in ("drop", "reply") and bar == 1:
                kicks = (0, 4, 7, 8, 12)
            for step in kicks:
                note(start + step, 0, KICK, 121 if step % 4 == 0 else 89, 2)
            for step in (4, 12):
                note(start + step, 1, SNARE, 102, 1, .04)
            for step in (2, 6, 10, 14):
                note(start + step, 2, HAT, 83, OPEN)
            if section in ("drop", "reply", "outro"):
                for step in (1, 3, 7, 9, 11, 15):
                    note(start + step, 2, HAT + 2, 67 if step in (3, 11) else 55, CLOSED, .10)
            if section == "build" and bar == 1:
                fill = (10, 11, 13, 14, 15) if second_build else (13, 14, 15)
                for index, step in enumerate(fill):
                    note(start + step, 1, SNARE - 2, 75 + 8 * index, 1)

        if section in ("build", "drop", "reply", "outro"):
            bass = ((2, 0), (5, 0), (10, 0), (13, 1)) if bar == 0 else (
                (2, 0), (6, 0), (9, 0), (14, -2))
            for step, interval in bass:
                note(start + step, 3, 38 + interval, 105 if interval else 113, 1.3)

        # An original D minor call and response in the Dominator style.
        if section == "intro" and bar == 1:
            hoover = ((8, 0, 5.0),)
        elif section == "break":
            hoover = ((0, 0, 11.0),) if bar == 0 else ((0, -2, 7.0), (10, 0, 4.5))
        elif section == "reply":
            hoover = (((1, 0, 2.4), (5, 6, 1.3), (9, 3, 3.5), (14, 0, 1.5)),
                      ((0, -2, 3.6), (7, 0, 1.6), (11, 1, 2.8)))[bar]
        elif section == "drop":
            hoover = (((0, 0, 3.8), (6, 3, 1.7), (10, 0, 2.8), (14, 1, 1.5)),
                      ((0, 0, 2.6), (4, -2, 1.4), (8, 6, 3.8), (14, 3, 1.5)))[bar]
        elif section == "outro":
            hoover = ((0, 0, 3.2), (6, -2, 1.8), (12, 1, 2.2)) if bar == 0 else ((0, 0, 5.8),)
        elif section == "build" and bar == 1:
            hoover = ((9, 3, 1.3), (12, 1, 2.7)) if second_build else ((12, -2, 2.8),)
        else:
            hoover = ()
        quiet = section in ("intro", "break")
        for step, interval, length in hoover:
            velocity = 96 if quiet else 122 if step < 2 else 108
            line.append([start + step, 50 + interval, velocity, length])

        if section in ("intro", "break", "build", "outro"):
            chord = (50, 57, 65) if bar == 0 else (50, 56, 63)
            for index, pitch in enumerate(chord):
                note(start, 5 + index, pitch, 77 if section == "break" else 62, 15.5)

    for row, pitch, velocity, length in legato(line):
        note(row, 4, pitch, velocity, length)
    return rows


def main():
    instruments = (
        ("MlaAlpha", alpha("Analog Kick", 1.)),
        ("MlaAlpha", alpha("Noise Snare", .8)),
        ("MlaAlpha", alpha("Noise Hat", .6)),
        ("MlaAlpha", alpha("Pulse Bass", .54, .49, .5, .47, .44)),
        # The open-filter, gliding Hoover from the Hoover Glide demo.
        ("MlaAlpha", alpha("Hoover", .70, brightness=.75, glide=.3)),
        ("MlaAlpha", alpha("Velvet Strings", .39, .46, .5, .46, .48)),
    )
    lanes = [(lane, name, slot, columns, ())
             for lane, (name, slot, columns) in zip(LANES, TRACKS)]
    scenes = []
    for scene, section in SECTIONS:
        rows = pattern_rows(section, second_build=scene == "Rebuild")
        grids, column = [], 1
        for name, slot, columns in TRACKS:
            grid = Grid(ROWS, columns)
            grid.cells = [row[column:column + 4 * columns] for row in rows]
            column += 4 * columns
            grids.append(grid)
        scenes.append((scene, grids))
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_warehouse_signal.mlaproj"
    write(folder, BPM, ROWS, instruments, lanes, scenes)


if __name__ == "__main__":
    main()
