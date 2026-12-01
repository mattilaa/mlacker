"""Write mlacker song-matrix projects for the Mla Alpha examples.

A song is a list of scenes, one per matrix row. Each scene gives every lane
its note grid, or None for an empty cell. Lanes with equal notes share one
pattern. See FORMAT.md for the record layout.
"""
import json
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


def alpha(preset, output, brightness=.5, resonance=.5, attack=.5, release=.5,
          glide=0.):
    """Mla Alpha settings: a preset name and the trims around it. Glide
    above 0 plays mono legato."""
    program = PRESETS.index(preset)
    return {100: program / (len(PRESETS) - 1), 101: output, 102: brightness,
            103: resonance, 104: .5, 105: .5, 106: attack, 107: release,
            108: .5, 109: .5, 110: 0., 111: 0., 112: glide}


class Grid:
    """One lane's note cells for a scene."""

    def __init__(self, rows, columns, track=None):
        self.cells = [[""] * (4 * columns) for _ in range(rows)]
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
            key = (index, track, tuple(map(tuple, grid.cells)))
            prefix = lane[0] if grid.track is None else track[0]
            name = scene if prefix == scene else f"{prefix} {scene}"
            entry = patterns.setdefault(key, (len(patterns) + 1, name))
            cells.append(entry[0])
        matrix.append(cells)

    count = len(patterns)
    emit(1, count + 1, count)
    for (index, (track, slot), notes), (pattern_id, name) in patterns.items():
        columns = len(notes[0]) // 4
        emit(pattern_id, name, 2, 0, 1, 0, 0, 1, 1, 0, 1)
        emit(track, 0, 100, 0, 0, 1, slot, columns, 0, 1, 0, 0)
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
    for index, _, _ in patterns:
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
