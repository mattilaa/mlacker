#!/usr/bin/env python3
"""Convert a four-channel ProTracker module into an Mla Paula register-mode project.

A ProTracker 2.3 replay runs over the module one PAL frame (tick) at a time and
records the Paula register writes it makes, as on the machine. Each song
position becomes one pattern per channel: a row's SYSEX cell carries that row's
frames as an Mla Paula register packet, and its TEXT cell shows the original
ProTracker cell (`C-3 0C 940`), so the sequence stays readable.

The module's samples are laid out in one chip memory image, which is slot 1 of
each Mla Paula instance (register mode reads its offsets there); every sample is
also written as its own WAV. Rows are sixteenth notes at 125 BPM, six frames
each, so speed 6 plays at the original tempo. A position whose rows do not fill
whole matrix rows (a speed change) is padded with hold frames, which leave the
registers alone, at the end of its longest row.

The ProTracker cells are on a second track in each pattern, with no instrument:
mlacker sends an instrument track's TEXT cells to its instrument as notes (for
Mla Speech), and a note takes Mla Paula out of register mode.

The module itself is only read; it is not copied into the project.
"""
import argparse
import json
import re
import shutil
import struct
from pathlib import Path

MAGIC = bytes((0x4D, 0x50, 0x41, 0x55, 1))  # 'MPAU' 1, after the 7D in the ID column
FRAME_MICROS = 20_000  # PAL vertical blank, CIA tempo 125
FRAMES_PER_ROW = 6
BPM = 125
# Pattern rows per matrix row: half a beat. Space Debris's speed-15 ending leaves
# position 9 half a row over; this grid needs 3 hold frames (60 ms), one beat 15.
GRID = 2
SAMPLE_RATE = 8287  # PAL rate of period 428 (ProTracker C-2)
PLUGIN = "~/.local/plugins/VST3/MlaPaula.vst3"
NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]
PERIODS = [856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453,
           428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226,
           214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113]
SINE = [0, 24, 49, 74, 97, 120, 141, 161, 180, 197, 212, 224, 235, 244, 250, 253,
        255, 253, 250, 244, 235, 224, 212, 197, 180, 161, 141, 120, 97, 74, 49, 24]
# Paula channels 1 and 4 are left, 2 and 3 right.
SIDES = "LRRL"


# --- Module ---------------------------------------------------------------

class Module:
    def __init__(self, data):
        if len(data) < 1084 or data[1080:1084] not in (b"M.K.", b"M!K!", b"4CHN", b"FLT4"):
            raise ValueError("not a four-channel 31-sample ProTracker module")
        self.title = data[:20].split(b"\0")[0].decode("latin-1").strip()
        self.samples = []
        for index in range(31):
            o = 20 + index * 30
            name = data[o:o + 22].split(b"\0")[0].decode("latin-1").strip()
            length, finetune, volume, repeat, replen = struct.unpack(">HBBHH", data[o + 22:o + 30])
            self.samples.append(dict(name=name, length=length * 2, finetune=finetune & 15,
                                     volume=min(volume, 64), repeat=repeat * 2, replen=replen * 2))
        self.order = list(data[952:952 + data[950]])
        count = max(data[952:1080]) + 1
        self.patterns = []
        for p in range(count):
            rows = []
            for r in range(64):
                cells = []
                for c in range(4):
                    o = 1084 + p * 1024 + r * 16 + c * 4
                    b = data[o:o + 4]
                    cells.append(((b[0] & 0xF0) | (b[2] >> 4), ((b[0] & 15) << 8) | b[1], b[2] & 15, b[3]))
                rows.append(cells)
            self.patterns.append(rows)
        cursor = 1084 + count * 1024
        for sample in self.samples:
            sample["data"] = data[cursor:cursor + sample["length"]]
            if len(sample["data"]) != sample["length"]:
                raise ValueError(f"sample {sample['name']!r} is truncated")
            cursor += sample["length"]
        if any(sample["finetune"] for sample in self.samples):
            raise ValueError("finetuned samples are not supported")


def cell_text(cell):
    sample, period, effect, param = cell
    if not (sample or period or effect or param):
        return ""
    if period:
        index = PERIODS.index(period) if period in PERIODS else min(
            range(len(PERIODS)), key=lambda i: abs(PERIODS[i] - period))
        note = f"{NOTE_NAMES[index % 12]}{index // 12 + 1}"
    else:
        note = "---"
    return f"{note} {sample:02X} {effect:X}{param:02X}" if sample else (
        f"{note} .. {effect:X}{param:02X}" if effect or param else f"{note} .. ...")


# --- ProTracker 2.3 replay ---------------------------------------------------

class Voice:
    def __init__(self):
        self.sample = 0
        self.start = self.length = self.loop_start = self.replen = 0  # bytes; lengths in words
        self.volume = 0
        self.period = 0
        self.wanted = 0
        self.port_speed = 0
        self.port_down = False  # tone portamento towards a lower period
        self.vibrato = 0
        self.vibrato_pos = 0
        self.offset = 0
        self.cell = (0, 0, 0, 0)
        self.hardware_period = 0
        self.trigger = False
        self.trigger_start = self.trigger_length = 0
        self.trigger_loop = (0, 0)


def replay(module, base):
    """Return per-channel frame write lists and the frame each (position, row) starts at."""
    voices = [Voice() for _ in range(4)]
    frames = [[] for _ in range(4)]
    row_starts = []  # (position, row, frame index, frame count)
    speed = 6
    row = 0
    for position, pattern in enumerate(module.order):
        position_rows = []
        while row < 64:
            cells = module.patterns[pattern][row]
            jump = None
            for c, (voice, cell) in enumerate(zip(voices, cells)):
                voice.cell = cell
                voice.trigger = False
                sample, period, effect, param = cell
                if sample:
                    info = module.samples[sample - 1]
                    voice.sample = sample
                    voice.start = base[sample]
                    voice.volume = info["volume"]
                    if info["repeat"]:
                        voice.loop_start = voice.start + info["repeat"]
                        voice.length = (info["repeat"] + info["replen"]) // 2
                    else:
                        voice.loop_start = voice.start
                        voice.length = info["length"] // 2
                    voice.replen = info["replen"] // 2
                if period and voice.sample:
                    if effect in (3, 5):
                        voice.wanted = period
                        voice.port_down = period < voice.period
                        if period == voice.period:
                            voice.wanted = 0
                    else:
                        if effect == 9:
                            sample_offset(voice, param)
                        voice.period = period
                        voice.vibrato_pos = 0
                        voice.trigger = True
                        voice.trigger_start, voice.trigger_length = voice.start, voice.length
                        voice.trigger_loop = voice.loop_start, voice.replen
                # mt_CheckMoreEfx; with a note, ProTracker runs it after the
                # trigger too, so 9xx moves n_start a second time.
                if effect == 9 and voice.sample and not (period and effect in (3, 5)):
                    sample_offset(voice, param)
                elif effect == 0xC:
                    voice.volume = min(param, 64)
                elif effect == 0xD:
                    jump = (param >> 4) * 10 + (param & 15)
                elif effect == 0xF and param:
                    if param >= 32:
                        raise ValueError("CIA tempo changes (Fxx >= 20) are not supported")
                    speed = param
                elif effect == 0xE and param >> 4 == 0xA:
                    voice.volume = min(64, voice.volume + (param & 15))
                elif effect == 0xE and param >> 4 == 0xB:
                    voice.volume = max(0, voice.volume - (param & 15))
                elif effect == 0xE and param >> 4 not in (0xA, 0xB) or effect in (0x0, 0x6, 0x7, 0x8, 0xB) and param:
                    raise ValueError(f"effect {effect:X}{param:02X} is not supported "
                                     f"(position {position}, row {row}, channel {c + 1})")
                if effect == 4:
                    vibrato_setup(voice, param)
                voice.hardware_period = voice.period
            position_rows.append((row, len(frames[0]), speed))
            for tick in range(speed):
                for c, voice in enumerate(voices):
                    if tick:
                        tick_effect(voice)
                    frames[c].append(voice_frame(voice, tick))
            row += 1
            if jump is not None:
                row = jump
                break
        else:
            row = 0
        row_starts.append(position_rows)
    return frames, row_starts


def sample_offset(voice, param):
    if param:
        voice.offset = param
    words = voice.offset << 7
    if words < voice.length:
        voice.length -= words
        voice.start += words * 2
    else:
        voice.length = 1


def vibrato_setup(voice, param):
    if param & 15:
        voice.vibrato = (voice.vibrato & 0xF0) | (param & 15)
    if param & 0xF0:
        voice.vibrato = (voice.vibrato & 15) | (param & 0xF0)


def volume_slide(voice, param):
    if param >> 4:
        voice.volume = min(64, voice.volume + (param >> 4))
    else:
        voice.volume = max(0, voice.volume - (param & 15))


def tone_portamento(voice):
    if not voice.wanted:
        return
    if voice.port_down:
        voice.period -= voice.port_speed
        if voice.period <= voice.wanted:
            voice.period, voice.wanted = voice.wanted, 0
    else:
        voice.period += voice.port_speed
        if voice.period >= voice.wanted:
            voice.period, voice.wanted = voice.wanted, 0


def tick_effect(voice):
    _, _, effect, param = voice.cell
    voice.hardware_period = voice.period
    if effect == 1:
        voice.period = max(113, voice.period - param)
    elif effect == 2:
        voice.period = min(856, voice.period + param)
    elif effect == 3:
        if param:
            voice.port_speed = param
            voice.cell = voice.cell[:3] + (0,)
        tone_portamento(voice)
    elif effect == 5:
        tone_portamento(voice)
        volume_slide(voice, param)
    elif effect == 0xA:
        volume_slide(voice, param)
    voice.hardware_period = voice.period
    if effect == 4:
        delta = SINE[(voice.vibrato_pos >> 2) & 31] * (voice.vibrato & 15) >> 7
        voice.hardware_period = voice.period - delta if voice.vibrato_pos & 0x80 else voice.period + delta
        voice.vibrato_pos = (voice.vibrato_pos + ((voice.vibrato >> 2) & 0x3C)) & 0xFF


def voice_frame(voice, tick):
    """The register writes of one tick, before redundant writes are dropped."""
    writes = []
    if tick == 0 and voice.trigger:
        writes += [(6, None), (1, voice.trigger_start), (2, voice.trigger_length),
                   (3, voice.hardware_period), (4, voice.volume), (5, None),
                   (1, voice.trigger_loop[0]), (2, voice.trigger_loop[1])]
    else:
        writes += [(3, voice.hardware_period), (4, voice.volume)]
    return writes


# --- Register packets ----------------------------------------------------------

def value_bytes(value):
    return bytes((value & 127, value >> 7 & 127, value >> 14 & 127))


class Registers:
    def __init__(self):
        self.values = {1: 0x1FFFFF, 2: 0, 3: 428, 4: 0}
        self.active = False
        self.latched = (0x1FFFFF, 0)

    def encode(self, writes):
        """Apply writes, returning the shortest ops that reproduce them."""
        out = bytearray()
        for op, value in writes:
            if op in (5, 6):
                out.append(op)
                if op == 5:
                    self.latched = self.values[1], self.values[2]
                self.active = op == 5
                continue
            if self.values[op] == value:
                continue
            if op == 3 and -8 <= value - self.values[3] <= 7:
                out.append(0x18 + value - self.values[3])
            elif op == 4 and value < 64:
                out.append(0x20 + value)
            elif op == 4:
                out += bytes((4, value))
            else:
                out += bytes((op,)) + value_bytes(value)
            self.values[op] = value
        return bytes(out)

    def snapshot(self):
        """Registers that start a cold channel where this one is."""
        data = bytearray()
        if self.active:
            data += b"\x01" + value_bytes(self.latched[0]) + b"\x02" + value_bytes(self.latched[1]) + b"\x05"
        for op in (1, 2, 3):
            if not (self.active and op < 3 and self.values[op] == self.latched[op - 1]):
                data += bytes((op,)) + value_bytes(self.values[op])
        data += bytes((4, self.values[4]))
        return bytes(data)


def encode_packet(channel, frames, snapshot=None):
    data = bytearray(MAGIC + bytes((channel, len(frames))) + value_bytes(FRAME_MICROS)
                     + bytes((2 if snapshot is not None else 0,)))
    for frame in ([snapshot] if snapshot is not None else []) + frames:
        data += bytes((len(frame),)) + frame
    if len(data) > 80:
        raise ValueError(f"channel {channel + 1}: packet needs {len(data)} data bytes")
    return data.hex(" ").upper()


def op_size(op):
    return 4 if 1 <= op <= 3 else 2 if op == 4 else 1 if op in (5, 6) or 0x10 <= op <= 0x5F else 0


def decode_packet(text):
    """(channel, micros, snapshot, frames) of a SYSEX cell, without the 7D."""
    data = bytes.fromhex(text)
    assert data[:5] == MAGIC and 1 <= data[6] <= 8 and not data[10] & ~3
    cursor, frames, snapshot = 11, [], None
    for index in range(data[6] + bool(data[10] & 2)):
        count = data[cursor]
        frame = data[cursor + 1:cursor + 1 + count]
        assert len(frame) == count
        at = 0
        while at < count:
            size = op_size(frame[at])
            assert size and at + size <= count
            at += size
        cursor += count + 1
        if data[10] & 2 and index == 0:
            snapshot = frame
        else:
            frames.append(frame)
    assert cursor == len(data)
    return data[5], data[7] | data[8] << 7 | data[9] << 14, snapshot, frames


# --- Project ---------------------------------------------------------------

def wav_bytes(pcm8):
    body = b"".join(struct.pack("<f", (b - 256 if b > 127 else b) / 128.0) for b in pcm8)
    fmt = struct.pack("<HHIIHH", 3, 1, SAMPLE_RATE, SAMPLE_RATE * 4, 4, 32)
    return b"RIFF" + struct.pack("<I", 4 + 24 + 8 + len(body)) + b"WAVEfmt " + struct.pack("<I", 16) + fmt \
        + b"data" + struct.pack("<I", len(body)) + body


def safe_name(text):
    return re.sub(r"[^A-Za-z0-9 ._-]+", " ", text).strip(" .") or "sample"


def paula_parameters():
    # Globals 100..114: Level 0 dB (the four channels peak near 0.9; the +6 dB top
    # of the range clips), Tune 0, Velocity 1, Channel Auto, Paula hold, A1200,
    # LED off, PAL, 75 % separation, no legato/envelopes/vibrato.
    values = [60 / 66, 0.5, 1.0, 0, 0, 1, 0, 0, 0.75, 0, 0, 0, 0, 0, 0]
    params = [(100 + i, v) for i, v in enumerate(values)]
    for slot in range(16):
        params += [(200 + 8 * slot + field, value) for field, value in
                   enumerate([0, 1, 60 / 127, 0, 0, 1, 1, 8 / 15])]
    return params


def build(module, title):
    # Chip memory: every sample at an even offset, in module order.
    chip = bytearray()
    base = {}
    for number, sample in enumerate(module.samples, 1):
        base[number] = len(chip)
        chip += sample["data"]
        if len(chip) % 2:
            chip.append(0)
    frames, row_starts = replay(module, base)

    # Pad each position to whole matrix rows with hold frames in its longest row.
    positions = []  # per position: list of (row, start frame, frame count) after padding
    lanes = [[] for _ in range(4)]
    cursor = 0
    for rows in row_starts:
        end = rows[-1][1] + rows[-1][2]
        counts = [(row, start, speed) for row, start, speed in rows]
        total = end - rows[0][1]
        unit = FRAMES_PER_ROW * GRID
        padding = -total % unit
        longest = max(range(len(counts)), key=lambda i: counts[i][2])
        laid = []
        for index, (row, start, speed) in enumerate(counts):
            extra = padding if index == longest else 0
            laid.append((row, len(lanes[0]), speed + extra))
            for c in range(4):
                lanes[c].extend(frames[c][start:start + speed] + [[]] * extra)
        positions.append(laid)
        cursor = end
    assert cursor == len(frames[0])

    total_rows = len(lanes[0]) // FRAMES_PER_ROW
    patterns, song = [], [0] * (total_rows // GRID)
    registers = [Registers() for _ in range(4)]
    notes = sum((5, None) in frame for lane in lanes for frame in lane)
    for position, laid in enumerate(positions):
        first_row = laid[0][1] // FRAMES_PER_ROW
        row_count = (laid[-1][1] + laid[-1][2]) // FRAMES_PER_ROW - first_row
        song[first_row // GRID] = position * 4 + 1
        texts = {}
        for row, start, _ in laid:
            texts[start // FRAMES_PER_ROW - first_row] = row
        pattern_number = module.order[position]
        for c in range(4):
            rows = []
            for index in range(row_count):
                at = (first_row + index) * FRAMES_PER_ROW
                state = registers[c]
                snapshot = state.snapshot() if index == 0 else None
                ops = []
                for frame in lanes[c][at:at + FRAMES_PER_ROW]:
                    ops.append(state.encode(frame))
                if position == len(positions) - 1 and index == row_count - 1:
                    ops.append(state.encode([(6, None), (4, 0)]))  # the song's end
                if snapshot is not None and ops[0][:1] == b"\x06":
                    # The row restarts the voice with every register it needs.
                    snapshot = None
                    retrig = Registers()
                    retrig.values = {k: -1 for k in retrig.values}
                    ops[0] = retrig.encode(lanes[c][at])
                text = cell_text(module.patterns[pattern_number][texts[index]][c]) if index in texts else ""
                rows.append([f"{index + 1:03}", "", "", "", "", "7D", encode_packet(c, ops, snapshot),
                             "", "", "", "", text])
            patterns.append(dict(
                id=position * 4 + c + 1,
                name=f"Paula {c + 1} {SIDES[c]} pos {position + 1:02} pat {pattern_number:02}",
                track=f"Paula {c + 1} {SIDES[c]}", slot=c + 1, rows=rows))

    samples = [("Audio/" + safe_name(f"{title} chip memory") + ".wav", bytes(chip))]
    for number, sample in enumerate(module.samples, 1):
        if sample["length"]:
            samples.append((f"Audio/{number:02} {safe_name(sample['name'] or 'sample')}.wav", sample["data"]))
    return patterns, song, samples, notes, total_rows


def records(patterns, song, samples, notice):
    out = []

    def add(*values):
        for value in values:
            out.append(["real" if isinstance(value, float) else "string" if isinstance(value, str) else "integer",
                        value])

    add("MLACK", 1, 5)
    add(BPM, 4, 4, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 60, 0, 1, 0, 0, 0, 0, 0, 0)
    add(len(samples))
    for path, pcm in samples:
        add(path, 1, SAMPLE_RATE, len(pcm), SAMPLE_RATE * FRAMES_PER_ROW * FRAME_MICROS // 1_000_000)
    add(4)
    for slot in range(1, 5):
        params = paula_parameters()
        add(slot, PLUGIN, len(params))
        for ident, value in params:
            add(ident, float(value))
    add(1, len(patterns) + 1, len(patterns))
    for pattern in patterns:
        add(pattern["id"], pattern["name"], 3, 0, 1, 0, 0, 1, 1, 1, 2)
        # The Paula track: one note line, no automation, ID and SYSEX columns.
        add(pattern["track"], 0, 100, 0, 0, 1, pattern["slot"], 1, 2, 2, 0, 0)
        # The ProTracker cells, in TEXT on a track without an instrument: an
        # instrument track sends its text as a note (for Mla Speech), and a
        # note takes Mla Paula out of register mode.
        add(pattern["track"].replace("Paula", "PT"), 0, 100, 0, 0, 1, 0, 1, 1, 2, 0, 0)
        add(len(pattern["rows"]))
        for row in pattern["rows"]:
            add(len(row), *row)
    add(len(song), *song)
    count = len(patterns)
    add("MIDI_LEARN", 0)
    add("AUX_EFFECTS", 0, *[2] * count, 0, 0)
    add("TRACK_INSERTS", 0, *([2] + [0] * 8) * count, 0, -1)
    add("SAMPLER_PADS", 4, *[v for slot in range(1, 5) for v in (slot, 0, 0)])
    lanes = [[0] * len(song) for _ in range(3)]
    for pattern in patterns:
        lane = (pattern["id"] - 1) % 4
        if lane:
            lanes[lane - 1][song.index(pattern["id"] - lane)] = pattern["id"]
    add("SONG_MATRIX", 3, *[v for lane in lanes for v in [len(song)] + lane])
    add("TRACK_OUTPUTS", *[2, 0, 0] * count)
    add("MATRIX_GRID", GRID)
    add("MASTER_BUS", 0, 0, 30, 20, 100, 100, 0, 100, 500, 0, 100, 2500, 0, 100, 8000, 0, 100, 1)
    add("MATRIX_LOOPS", 0)
    add("AUX_OUTPUTS", *[2, 0, 0] * count)
    add("PAD_MARKERS", 0)
    add("INSTRUMENT_INPUTS", *[2, 0, 0] * count)
    add("AUDIO_PROPERTIES", *[2, 0, 0] * count)
    add("AUDIO_GROUPS", 0, len(samples), *[""] * len(samples))
    add("PROJECT_OPTIONS", 0, 1)
    add("MIDI_KNOBS", 0)
    add("COPYRIGHT_NOTICE", notice)

    def encode(item):
        kind, value = item
        if kind == "real":
            text = str(int(value)) if value == int(value) else repr(value)
        else:
            text = json.dumps(value, ensure_ascii=False)
        return f'    ["{kind}", {text}]'
    return '{\n  "format": "mlacker-project",\n  "version": 1,\n  "records": [\n' + \
        ",\n".join(map(encode, out)) + "\n  ]\n}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("module", type=Path, help="the ProTracker module to read")
    parser.add_argument("project", type=Path, help="the .mlaproj folder to write")
    parser.add_argument("--title", required=True, help="song title for names and the notice")
    parser.add_argument("--notice", required=True, help="credits and rights notice shown on opening")
    parser.add_argument("--check", action="store_true", help="convert and validate without writing")
    args = parser.parse_args()
    module = Module(args.module.read_bytes())
    patterns, song, samples, notes, rows = build(module, args.title)
    text = records(patterns, song, samples, args.notice.replace("\\n", "\n"))
    minutes, seconds = divmod(rows * FRAMES_PER_ROW * FRAME_MICROS // 1_000_000, 60)
    print(f"{args.title}: {len(module.order)} positions, {len(patterns)} channel patterns, {rows} rows "
          f"({len(song)} matrix rows of {GRID}), {notes} note starts, {len(samples) - 1} samples, "
          f"{minutes}:{seconds:02} at {BPM} BPM")
    if args.check:
        return
    if args.project.exists():
        if not (args.project / "Project.mlack").is_file():
            raise SystemExit(f"{args.project} exists and is not a project")
        shutil.rmtree(args.project)
    (args.project / "Audio").mkdir(parents=True)
    for path, pcm in samples:
        (args.project / path).write_bytes(wav_bytes(pcm))
    (args.project / "Project.mlack").write_text(text)


if __name__ == "__main__":
    main()
