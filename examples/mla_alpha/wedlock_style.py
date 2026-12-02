#!/usr/bin/env python3
"""Write the solo Mla Alpha Gabber Lead pattern for the Wedlock-style demo."""
from pathlib import Path

from mlack import Grid, alpha, write

BPM = 179
ROWS = 64
# The two-bar cycle stays near F through the first bar, rises at the start
# of the second, then returns. Notes within a phrase overlap so the VCA stays open.
# Separate phrases leave a gap so the next note strikes from silence.
# Events are (tracker row, MIDI pitch, length in rows).
# A row is a sixteenth note, so .25 rows is a sixty-fourth note.
PHRASES = (
    ((0, 65, 3.00),),
    ((3.25, 65, .25),),
    ((3.75, 65, .25),),
    ((4, 65, 2.10), (6, 64, 1.10), (7, 65, .65)),
    ((8, 65, 1.10), (9, 66, 1.60), (10.5, 65, 1.20)),
    ((11.75, 65, .25),),
    ((12, 65, 2.10), (14, 64, 1.10), (15, 65, 1.10),
     (16, 67, 1.10), (17, 66, 2.80)),
    ((20, 65, 2.10), (22, 64, 1.65)),
    ((24, 65, 3.00),),
    ((27.25, 65, .25),),
    ((27.75, 65, .25),),
    ((28, 65, 1.10), (29, 66, 1.60), (30.5, 67, 1.15)),
)

# Bend values are semitones, one value per 1/64-note step.
# Return to center after each scoop or dip so fresh stabs stay in tune.
BENDS = {
    0: (-.65, -.36, -.12, 0),
    2: (0, -.20, -.48, 0),
    8: (-.35, -.24, -.12, 0),
    15: (0, .08, .35, .20),
    16: (.12, .42, .70, .20),
    17: (0, -.25, -.40, 0),
    19: (0, -.24, -.45, 0),
    24: (-.55, -.28, -.09, 0),
    30: (0, .08, .32, .20),
    31: (.12, .48, .46, 0),
}

# Let the VCA envelope close the lead in 1 ms. Gate mode uses its own
# smoothing, and the short stereo chorus taps still decay after note-off.
LEAD_EDITS = {
    "Sub Level": .83,
    "Sub Width": .44,
    "HPF Cutoff": 28.,
    "Pulse Level": 1.,
    "Pulse Width": .35,
    "Noise Level": .06,
    "Cutoff": 3200.,
    "Resonance": .65,
    "VCF Env Depth": .85,
    "VCA Drive": 2.8,
    "Env T1": .001,
    "Env T4": .001,
    "Env L2": .95,
    "Env L3": .90,
    "Gate VCA": 0,
    "Chorus Mix": .74,
    "Chorus Rate": 2.6,
}


def main():
    columns = 4
    lead = Grid(ROWS, columns, controls=(("pitchbend", -8192, 8191),))
    for start in range(0, ROWS, 32):
        for phrase in PHRASES:
            for index, (position, pitch, length) in enumerate(phrase):
                row = int(position)
                delay = position - row
                column = round(delay * columns)
                lead.note(start + row, column, pitch,
                          118 if index == 0 else 108, length, delay)
        for row, steps in BENDS.items():
            lead.automate(start + row, 0, [round(step * 4096) for step in steps])

    settings = alpha("Gabber Lead", .62, glide=.19, edits=LEAD_EDITS)
    instruments = (("MlaAlpha", settings),)
    lanes = (("Gabber Lead", "Gabber Lead", 1, columns, ()),)
    scenes = (("Gabber Lead", (lead,)),)
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_wedlock_style.mlaproj"
    write(folder, BPM, ROWS, instruments, lanes, scenes)


if __name__ == "__main__":
    main()
