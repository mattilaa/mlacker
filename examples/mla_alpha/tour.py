#!/usr/bin/env python3
"""Write the editable mlacker project for the Alpha Tour demo: every Mla
Alpha preset in a phrase that suits it. Every part, drums included, is Mla
Alpha."""
from pathlib import Path

from mlack import CLOSED, HAT, KICK, OPEN, PADS, SNARE, Grid, alpha, legato, write

BPM = 120
ROWS = 64  # Four bars per scene.

# Instrument slots: the drums, the lead sounds, then one per pad.
FEATURES = (
    ("Pulse Bass", alpha("Pulse Bass", .6)),
    ("Hoover", alpha("Hoover", .62)),
    ("Hoover glide", alpha("Hoover", .72, brightness=.75, glide=.35)),
    ("Saw Lead", alpha("Saw Lead", .55)),
    ("Acid Line", alpha("Acid Line", .5)),
    ("Gabber Lead", alpha("Gabber Lead", .5)),
)
DRUMS = (
    ("Analog Kick", alpha("Analog Kick", 1.)),
    ("Noise Snare", alpha("Noise Snare", .8)),
    ("Noise Hat", alpha("Noise Hat", .6)),
)
INSTRUMENTS = DRUMS + FEATURES + tuple((pad, alpha(pad, .45)) for pad in PADS)
SLOT = {name: slot for slot, (name, _) in enumerate(INSTRUMENTS, 1)}

# The drum lanes keep their instruments. The Bass and Feature lanes take
# whichever preset each scene shows.
LANES = (
    ("Kick", "Analog Kick", SLOT["Analog Kick"], 1, ()),
    ("Snare", "Noise Snare", SLOT["Noise Snare"], 1, ()),
    ("Hats", "Noise Hat", SLOT["Noise Hat"], 1, ()),
    ("Bass", "Pulse Bass", SLOT["Pulse Bass"], 1, ()),
    ("Feature", "Hoover", SLOT["Hoover"], 3, ()),
)

# A minor: Am, F, C, G, two bars each for the pads.
PAD_CHORDS = ((57, 60, 64), (53, 57, 60), (55, 60, 64), (55, 59, 62))
BASS_ROOTS = (33, 29, 36, 31)

# Original phrases: (bar, step, pitch, length in rows).
SAW_LEAD = ((0, 0, 69, 3), (0, 4, 72, 3), (0, 8, 76, 6), (0, 14, 74, 2),
            (1, 0, 72, 6), (1, 8, 69, 4), (1, 12, 67, 4),
            (2, 0, 67, 3), (2, 4, 72, 3), (2, 8, 76, 4), (2, 12, 79, 4),
            (3, 0, 74, 8), (3, 8, 71, 4), (3, 12, 72, 4))
HOOVER = ((0, 0, 45, 3.8), (0, 6, 48, 1.7), (0, 10, 45, 2.8), (0, 14, 46, 1.5),
          (1, 0, 45, 2.6), (1, 4, 43, 1.4), (1, 8, 51, 3.8), (1, 14, 48, 1.5))
GLIDE = ((0, 0, 45), (0, 8, 33), (0, 14, 38), (1, 0, 33), (1, 8, 45),
         (2, 0, 33), (2, 4, 40), (2, 8, 45), (2, 12, 48), (3, 0, 52),
         (3, 4, 57), (3, 12, 52))
ACID = (0, 0, 12, None, 3, 0, -2, None, 0, 12, 0, 5, 3, 0, 7, -2)
ACID_ACCENTS = {0, 2, 9, 14}
GABBER = ((0, 0), (2, 0), (3, 3), (5, 0), (6, 2), (8, 0), (10, -5), (11, 0),
          (13, 3), (14, 2))

# Scene name, feature preset, and which drums and bass play.
SCENES = tuple((pad, pad, "") for pad in PADS) + (
    ("Pulse Bass", None, "kick hats bass"),
    ("Saw Lead", "Saw Lead", "kick snare hats bass"),
    ("Hoover", "Hoover", "kick snare hats"),
    ("Hoover glide", "Hoover glide", "kick snare hats"),
    ("Acid Line", "Acid Line", "kick hats"),
    ("Gabber Lead", "Gabber Lead", "kick snare hats acid"),
    ("Drums", None, "kick snare hats fills"),
)


def scene(feature, parts):
    kick, snare, hats = (Grid(ROWS, 1) for _ in range(3))
    bass = Grid(ROWS, 1, ("Acid Line", SLOT["Acid Line"]) if "acid" in parts else None)
    lead = Grid(ROWS, 3, (feature, SLOT[feature]) if feature else None)
    for bar in range(4):
        start = bar * 16
        if "kick" in parts:
            for step in range(0, 16, 4):
                kick.note(start + step, 0, KICK, 124, 2)
        if "snare" in parts:
            for step in (4, 12):
                snare.note(start + step, 0, SNARE, 104, 1)
        if "hats" in parts:
            for step in range(2, 16, 4):
                hats.note(start + step, 0, HAT, 100, OPEN)
        if "fills" in parts:
            for step in (1, 3, 5, 7, 9, 11, 13, 15):
                hats.note(start + step, 0, HAT + 3, 60 + 3 * step, CLOSED)
            if bar == 3:
                for step in (13, 14, 15):
                    snare.note(start + step, 0, SNARE - 2, 80 + 12 * (step - 13), 1)
        if "bass" in parts:
            root = BASS_ROOTS[bar]
            for step in range(0, 16, 2):
                bass.note(start + step, 0, root + (12 if step in (6, 14) else 0), 110, 1.6)
        if "acid" in parts:
            for step, interval in enumerate(ACID):
                if interval is not None:
                    velocity = 122 if step in ACID_ACCENTS else 80
                    bass.note(start + step, 0, 33 + interval, velocity, .8)

    if feature in PADS:
        for index, chord in enumerate(PAD_CHORDS[:2]):
            for column, pitch in enumerate(chord):
                lead.note(32 * index, column, pitch, 90, 31.5)
    elif feature == "Saw Lead":
        for bar, step, pitch, length in SAW_LEAD:
            lead.note(bar * 16 + step, 0, pitch, 112, length)
    elif feature == "Hoover":
        for repeat in (0, 32):
            for bar, step, pitch, length in HOOVER:
                lead.note(repeat + bar * 16 + step, 0, pitch, 124 if step == 0 else 110, length)
                lead.note(repeat + bar * 16 + step, 1, pitch - 12, 104, length)
    elif feature == "Hoover glide":
        line = [[bar * 16 + step, pitch, 120, 4] for bar, step, pitch in GLIDE]
        for row, pitch, velocity, length in legato(line):
            lead.note(row, 0, pitch, velocity, length)
    elif feature == "Acid Line":
        for bar in range(4):
            for step, interval in enumerate(ACID):
                if interval is not None:
                    velocity = 122 if step in ACID_ACCENTS else 80
                    lead.note(bar * 16 + step, 0, 45 + interval, velocity, .8)
    elif feature == "Gabber Lead":
        for bar in range(4):
            for step, interval in GABBER:
                lead.note(bar * 16 + step, 0, 69 + interval, 124 if step in (0, 8) else 108, .7)
    return [kick, snare, hats, bass, lead]


def main():
    instruments = tuple(("MlaAlpha", params) for _, params in INSTRUMENTS)
    scenes = [(name, scene(feature, parts)) for name, feature, parts in SCENES]
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_tour.mlaproj"
    write(folder, BPM, ROWS, instruments, LANES, scenes)


if __name__ == "__main__":
    main()
