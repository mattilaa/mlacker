"""Write mlacker song-matrix projects for the Mla Alpha examples.

A song is a list of scenes, one per matrix row. Each scene gives every lane
its note grid, or None for an empty cell. Lanes with equal notes share one
pattern. See FORMAT.md for the record layout.
"""
import json
import math
import re
from pathlib import Path

PLUGINS = "~/.local/plugins/VST3"
NOTES = ("C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-")
# Mla Alpha presets in plugin order.
PRESETS = (
    "Hoover", "Warm Analog", "Velvet Strings", "Midnight PWM", "Glass Horizon",
    "Slow Bloom", "Air Choir", "Tidal Brass", "Deep Space", "Frosted Organ",
    "Afterglow", "Pulse Bass", "Saw Lead", "Acid Line", "Gabber Lead",
    "Analog Kick", "Noise Hat", "Noise Snare",
)
PADS = PRESETS[1:11]

# Keys for the drum presets: the kick's pitch, the snare's body, and the
# hat, which is brighter higher up. Note length sets the hat: short is
# closed, long is open.
KICK, SNARE, HAT = 36, 50, 84
CLOSED, OPEN = .25, 1.5


VOICE = Path(__file__).resolve().parents[2] / "plugins/mla_alpha/src/alpha_voice.h"
FIRST_EDIT = 113


def _values(block):
    """Split a C++ initializer body into numbers, flattening inner braces."""
    numbers = []
    for token in re.split(r"[,{}\s]+", block):
        if not token or token.startswith('u"'):
            continue
        if token in ("true", "false"):
            numbers.append(float(token == "true"))
        elif token == "kMaxRelease":
            numbers.append(MAX_RELEASE)
        else:
            numbers.append(float(token.rstrip("f")))
    return numbers


_SOURCE = VOICE.read_text()
MAX_RELEASE = float(re.search(r"kMaxRelease = ([\d.]+)f", _SOURCE).group(1))
# The edit parameters: (title, low, high, log, steps), in Patch field order.
EDITS = []
for title, low, high, log, steps in re.findall(
        r'\{u"([^"]+)", u"[^"]*", ([^,]+), ([^,]+), (true|false), (\d+)\}', _SOURCE):
    low, high = _values(low)[0], _values(high)[0]
    EDITS.append((title, low, high, log == "true", int(steps)))
# Each preset's settings in plugin order, with the Patch defaults for
# omitted trailing fields: LFO rate 4.8 Hz, no LFO delay, envelope VCA, and
# no drive.
DEFAULTS = (4.8, 0., 0., 1.)
PATCHES = []
_TABLE = _SOURCE[_SOURCE.index("kPatches[]"):_SOURCE.index("kPatchCount")]
for _, body in re.findall(r'\{u"([^"]+)",\n(.*?)\},\n(?=\s*(?:\{u|//|\};))', _TABLE, re.S):
    values = _values(body)
    missing = len(EDITS) - len(values)
    values += DEFAULTS[len(DEFAULTS) - missing:] if missing else []
    PATCHES.append(values)
assert len(PATCHES) == len(PRESETS) and all(len(v) == len(EDITS) for v in PATCHES)


def _normalized(index, plain):
    _, low, high, log, _ = EDITS[index]
    plain = min(max(plain, low), high)
    if log:
        return math.log(plain / low) / math.log(high / low)
    return (plain - low) / (high - low)


def alpha(preset, output, brightness=.5, resonance=.5, attack=.5, release=.5,
          glide=0., edits=None):
    """Mla Alpha settings: a preset name, the trims around it, and the edit
    buffer, which starts as the preset. edits overrides edit parameters by
    title, in their own units, such as {"Cutoff": 3000}. Glide above 0
    plays mono legato."""
    program = PRESETS.index(preset)
    params = {100: program / (len(PRESETS) - 1), 101: output, 102: brightness,
              103: resonance, 104: .5, 105: .5, 106: attack, 107: release,
              108: .5, 109: .5, 110: 0., 111: 0., 112: glide}
    plain = list(PATCHES[program])
    titles = [edit[0] for edit in EDITS]
    for title, value in (edits or {}).items():
        plain[titles.index(title)] = value
    for index, value in enumerate(plain):
        params[FIRST_EDIT + index] = _normalized(index, value)
    return params


class Grid:
    """One lane's note cells for a scene."""

    def __init__(self, rows, columns, track=None, controls=()):
        self.note_columns = columns
        self.controls = tuple(controls)
        self.cells = [[""] * (4 * columns + len(self.controls)) for _ in range(rows)]
        # (track name, instrument slot) to play this cell with an instrument
        # other than its lane's.
        self.track = track

    def note(self, row, column, pitch, velocity, length, delay=0.):
        self.cells[row][4 * column:4 * column + 4] = (
            f"{NOTES[pitch % 12]}{pitch // 12 - 1}", str(velocity),
            f"{length:.2f}", f"{delay:.2f}",
        )

    def empty(self):
        return not any(any(row) for row in self.cells)

    def automate(self, row, column, values):
        self.cells[row][4 * self.note_columns + column] = " ".join(map(str, values))


def legato(line, reach=4):
    """For a mono legato line of [row, pitch, velocity, length] notes, hold
    each note that ends within reach rows of the next until it starts, so
    Glide slides there. Longer rests, and repeats of one pitch, let the next
    note scoop in fresh."""
    for current, following in zip(line, line[1:]):
        gap = following[0] - current[0]
        if gap <= current[3] + reach and following[1] != current[1]:
            current[3] = gap
    return line


def write(folder, bpm, rows, instruments, lanes, scenes, inserts=()):
    """instruments: (bundle, params). lanes: (pattern prefix, track name,
    instrument slot, note columns, insert numbers). scenes: (name, grids).
    inserts: (bundle, params), numbered from 1."""
    records = []

    def emit(*values):
        for value in values:
            kind = ("string" if isinstance(value, str) else
                    "real" if isinstance(value, float) else "integer")
            records.append([kind, value])

    emit("MLACK", 1, 5, bpm, 4, 4, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0,
         0, 1, 60, 0, 1, 0, 0, 0, 0, 0, 0)
    emit(0, len(instruments))
    for slot, (bundle, params) in enumerate(instruments, 1):
        emit(slot, f"{PLUGINS}/{bundle}.vst3", len(params))
        for key, value in params.items():
            emit(key, float(value))

    patterns = {}
    matrix = []
    for scene, grids in scenes:
        cells = []
        for index, (lane, grid) in enumerate(zip(lanes, grids)):
            if grid is None or grid.empty():
                cells.append(0)
                continue
            track = grid.track or lane[1:3]
            key = (index, track, grid.controls, tuple(map(tuple, grid.cells)))
            prefix = lane[0] if grid.track is None else track[0]
            name = scene if prefix == scene else f"{prefix} {scene}"
            entry = patterns.setdefault(key, (len(patterns) + 1, name))
            cells.append(entry[0])
        matrix.append(cells)

    count = len(patterns)
    emit(1, count + 1, count)
    for (index, (track, slot), controls, notes), (pattern_id, name) in patterns.items():
        columns = (len(notes[0]) - len(controls)) // 4
        emit(pattern_id, name, 2, 0, 1, 0, 0, 1, 1, 0, 1)
        emit(track, 0, 100, 0, 0, 1, slot, columns, 0, 1, len(controls))
        for control in controls:
            emit(*control)
        emit(0)
        emit(len(notes))
        for number, row in enumerate(notes, 1):
            emit(len(row) + 1, f"{number:03d}", *row)

    columns = list(zip(*matrix))
    emit(len(matrix), *columns[0])
    # Every pattern holds one track, played to the master bus.
    emit("MIDI_LEARN", 0, "AUX_EFFECTS", 0, *([1] * count), 0, 0)
    emit("TRACK_INSERTS", len(inserts))
    for bundle, params in inserts:
        emit(f"{PLUGINS}/{bundle}.vst3", len(params))
        for key, value in params.items():
            emit(key, float(value))
    for index, _, _, _ in patterns:
        chain = (tuple(lanes[index][4]) + (0, 0, 0, 0))[:4]
        emit(1, *chain)
    emit(0, -1, "SAMPLER_PADS", 0, "SONG_MATRIX", len(columns) - 1)
    for lane in columns[1:]:
        emit(len(matrix), *lane)
    emit("TRACK_OUTPUTS")
    for _ in patterns:
        emit(1, 0)
    emit("MATRIX_GRID", rows)

    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    encoded = ",\n".join("    " + json.dumps(record) for record in records)
    (folder / "Project.mlack").write_text(
        '{\n  "format": "mlacker-project",\n  "version": 1,\n  "records": [\n'
        + encoded + "\n  ]\n}\n"
    )
