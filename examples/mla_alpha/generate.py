#!/usr/bin/env python3
"""Write the editable mlacker project for the original Warehouse Signal demo."""
import json
from pathlib import Path

BPM = 148
ROWS = 32
PLUGINS = "~/.local/plugins/VST3"
NOTES = ("C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-")

# Track name, instrument slot, simultaneous note columns.
TRACKS = (
    ("808 drums", 1, 3),
    ("Alpha Pulse Bass", 2, 1),
    ("Hardcore Hoover", 3, 1),
    ("Velvet Strings", 4, 3),
)

# Two bars per pattern, with a pad break between the two drops.
SECTIONS = (
    ("01 Signal", "intro", (42, 42)),
    ("02 Build", "build", (42, 45)),
    ("03 Hoover A", "drop", (42, 42)),
    ("04 Hoover Reply", "reply", (40, 45)),
    ("05 Pad Break", "break", (47, 45)),
    ("06 Rebuild", "build", (40, 42)),
    ("07 Hoover Return", "reply", (42, 47)),
    ("08 Last Stab", "outro", (45, 42)),
)


def alpha_parameters(program, output, brightness=.5, attack=.5, release=.5):
    return {100: program / 12, 101: output, 102: brightness, 103: .5,
            104: .5, 105: .5, 106: attack, 107: release, 108: .5,
            109: .5, 110: 0., 111: 0.}


def drum_parameters():
    # The project loader expects one value for every exposed parameter.
    levels = (103, 106, 109, 111, 113, 115, 116, 117, 118, 121, 123)
    params = dict.fromkeys(range(100, 131), .5)
    params.update(dict.fromkeys(levels, 60 / 66))
    params.update({100: .84, 102: 0.})
    return params


def pattern_rows(section, roots):
    rows = [[f"{row + 1:03d}"] + [""] * (4 * sum(t[2] for t in TRACKS))
            for row in range(ROWS)]

    def note(row, column, pitch, velocity, length, delay=0):
        offset = 1 + column * 4
        rows[row][offset:offset + 4] = (
            f"{NOTES[pitch % 12]}{pitch // 12 - 1}", str(velocity),
            f"{length:.2f}", f"{delay:.2f}",
        )

    for bar, root in enumerate(roots):
        start = bar * 16
        if section not in ("break",):
            for step in (0, 4, 8, 12):
                note(start + step, 0, 36, 119 if step == 0 else 111, 1)
            for step in (4, 12):
                note(start + step, 1, 39, 101, 1, .04)
            for step in (2, 6, 10, 14):
                note(start + step, 2, 46, 82, 1)
            if section in ("drop", "reply", "outro"):
                for step in (3, 7, 9, 11, 15):
                    note(start + step, 2, 42, 60 if step % 4 == 3 else 72, 1, .10)
            if section == "build" and bar == 1:
                for step, velocity in ((13, 75), (14, 88), (15, 106)):
                    note(start + step, 1, 38, velocity, 1)

        if section in ("build", "drop", "reply", "outro"):
            offsets = ((2, 0), (6, 0), (10, 7), (14, 0)) if bar == 0 else (
                (2, 0), (5, 0), (10, 12), (14, 0))
            for step, interval in offsets:
                note(start + step, 3, root - 12 + interval, 108, 1.6)

        if section in ("drop", "reply", "outro"):
            if section == "reply":
                phrase = ((1, 7, 2.1), (5, 3, 1.4), (8, 0, 4.1), (14, 10, 1.7))
            elif bar == 0:
                phrase = ((0, 0, 3.5), (5, 12, 1.65), (8, 10, 2.7), (13, 3, 2.25))
            else:
                phrase = ((0, 0, 4.4), (7, 7, 1.75), (10, 3, 2.25), (14, 0, 1.6))
            for step, interval, length in phrase:
                if section == "outro" and bar == 1 and step > 0:
                    break
                note(start + step, 4, root + 12 + interval, 122 if step < 2 else 105, length)
        elif section in ("intro", "build") and bar == 1:
            note(start + 12, 4, root + 12, 111, 2.65)

        if section in ("intro", "break", "build", "outro"):
            third = 4 if root in (40, 45) else 3
            for index, interval in enumerate((0, 7, 12 + third)):
                note(start, 5 + index, root + 12 + interval, 78, 15.5)
    return rows


def project():
    records = []

    def emit(*values):
        for value in values:
            kind = "string" if isinstance(value, str) else "real" if isinstance(value, float) else "integer"
            records.append([kind, value])

    # Native text projects store the session stream as typed records.
    emit("MLACK", 1, 5, BPM, 4, 4, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0,
         0, 1, 60, 0, 1, 0, 0, 0, 0, 0, 0)
    instruments = (
        ("Mla08", drum_parameters()),
        ("MlaAlpha", alpha_parameters(11, .54, .49, .47, .44)),
        ("MlaAlpha", alpha_parameters(0, .92, .55, .49, .46)),
        ("MlaAlpha", alpha_parameters(2, .39, .46, .46, .48)),
    )
    emit(0, len(instruments))
    for slot, (bundle, params) in enumerate(instruments, 1):
        emit(slot, f"{PLUGINS}/{bundle}.vst3", len(params))
        for key, value in params.items():
            emit(key, float(value))

    track_count = len(TRACKS)
    pattern_count = len(SECTIONS)
    emit(1, pattern_count + 1, pattern_count)
    for pattern_id, (name, section, roots) in enumerate(SECTIONS, 1):
        emit(pattern_id, name, track_count + 1, 0, 1, 0, 0, 1, 1, 0, track_count)
        for name, slot, lines in TRACKS:
            emit(name, 0, 100, 0, 0, 1, slot, lines, 0, 1, 0, 0)
        emit(ROWS)
        for row in pattern_rows(section, roots):
            emit(len(row), *row)

    emit(pattern_count, *range(1, pattern_count + 1))
    return {"format": "mlacker-project", "version": 1, "records": records}


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "mla_alpha_warehouse_signal.mlaproj"
    folder.mkdir(exist_ok=True)
    encoded = ",\n".join("    " + json.dumps(record) for record in project()["records"])
    (folder / "Project.mlack").write_text(
        '{\n  "format": "mlacker-project",\n  "version": 1,\n  "records": [\n'
        + encoded + "\n  ]\n}\n"
    )
