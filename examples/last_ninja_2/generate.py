#!/usr/bin/env python3
"""Recreate the YouTube Central Park in-game performance with Mla SID register frames.

Requires a separately obtained HVSC Last_Ninja_2.sid and py65==1.2.0 only
during generation. The native project has no external music/player dependency.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

SOURCE_SHA256 = "7686b46aada0a107dd9717b47e76209acca9e47b92a6ea10657fcbd63f24588a"
# The player steps every six video frames: 1/16 notes at 125 BPM.
BPM = 125
FRAMES_PER_ROW = 6
PATTERN_ROWS = 16  # One bar
BAR_FRAMES = PATTERN_ROWS * FRAMES_PER_ROW
FRAME_MICROS = round(15 / BPM / FRAMES_PER_ROW * 1_000_000)
PLAYER_FRAMES = 1 + 177 * BAR_FRAMES
CLOCK = 985248  # PAL
# Each sound of the score has its own matrix lane, Mla SID and mixer channel.
LANES = ["Bass", "Sub bass", "Lead", "Arp", "Kick", "Snare"]
NOTES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]
MAGIC = [0x7D, 0x4D, 0x53, 0x49, 0x44, 1]
NOTICE = (
    "Last Ninja 2 - Central Park (in-game)\n"
    "Original music/player: Matt Gray. Release: 1988 System 3.\n"
    "Reference: youtube.com/watch?v=CoGFV_xxR64\n"
    "Original SID voice programs, sequence and mix via Mla SID.\n"
    "Music rights remain with their respective owners.\n"
    "Music is not covered by mlacker's software license.\n"
    "This project grants no redistribution or commercial-use rights."
)


def trace(data):
    from py65.devices.mpu6502 import MPU
    offset, load, init, play = struct.unpack_from(">4H", data, 6)
    payload = data[offset:]
    if load == 0:
        load = int.from_bytes(payload[:2], "little")
        payload = payload[2:]

    class Memory(list):
        def __init__(self):
            super().__init__([0] * 65536)
            self.writes = []

        def __setitem__(self, address, value):
            if isinstance(address, int) and 0xD400 <= address <= 0xD418:
                self.writes.append((address - 0xD400, value))
            super().__setitem__(address, value)

    memory = Memory()
    memory[load:load + len(payload)] = payload
    cpu = MPU(memory=memory)

    def call(address):
        cpu.sp = 0xFF
        cpu.stPushWord(0xFFFE)
        cpu.pc = address
        for _ in range(100000):
            if cpu.pc == 0xFFFF:
                return
            cpu.step()
        raise RuntimeError(f"6502 routine did not return: ${cpu.pc:04x}")

    cpu.a = 1  # HVSC subtune 2: Central Park (in-game), as in the video.
    call(init)
    # Begin with the player itself; video lead-in silence is not score data.
    frames = []
    for _ in range(PLAYER_FRAMES):
        memory.writes = []
        call(play)
        frames.append((memory[0xD400:0xD419], memory.writes))
    # The first call only sets the player up. Every note starts on a multiple
    # of six frames after it, which puts it on a row.
    return frames[1:]


def placements(frames, width):
    """Centre whole drum gestures, including pulse tails between noise frames."""
    sides = [-width, width, -width]
    result = [[round(50 + side * 50) for side in sides] for _ in frames]
    for voice in range(3):
        control = voice * 7 + 4
        starts = [0]
        for index, (registers, writes) in enumerate(frames):
            gate = registers[control] & 1
            was_on = index > 0 and frames[index - 1][0][control] & 1
            if index and gate and (not was_on or any(r == control and not value & 1 for r, value in writes)):
                starts.append(index)
        starts.append(len(frames))
        for begin, end in zip(starts, starts[1:]):
            percussion = any(frame[0][control] & 0x80 for frame in frames[begin:end])
            # Pure tonal SID kicks have no noise frame: identify their rapid,
            # one-way frequency fall, excluding cyclic octave arpeggios.
            if not percussion:
                sample = frames[begin:min(end, begin + 32)]
                frequencies = [f[0][voice * 7] + 256 * f[0][voice * 7 + 1] for f in sample]
                percussion = (len(frequencies) >= 3 and frequencies[0] > 0
                              and frequencies[-1] < frequencies[0] / 2
                              and all(b <= a for a, b in zip(frequencies, frequencies[1:]))
                              and sample[0][0][voice * 7 + 6] >> 4 == 0)
            if percussion:
                for index in range(begin, end):
                    result[index][voice] = 50
    return result


def gestures(frames):
    """Split the three voices into notes: (lane, voice, first frame, end frame)."""
    result = []
    for voice in range(3):
        base = voice * 7
        starts = [i for i, (registers, writes) in enumerate(frames)
                  if registers[base + 4] & 1 and (i == 0 or not frames[i - 1][0][base + 4] & 1 or any(
                      r == base + 4 and not value & 1 for r, value in writes))]
        for begin, limit in zip(starts, starts[1:] + [len(frames)]):
            end = begin
            while end < limit and frames[end][0][base + 4] & 1:
                end += 1
            assert begin % FRAMES_PER_ROW == 0
            controls = [f[0][base + 4] for f in frames[begin:end]]
            attack_decay = frames[begin][0][base + 5]
            # The ring pads stay on the lanes of their voices.
            if voice == 0:
                lane = "Bass"
            elif attack_decay == 0x0B or (voice == 1 and attack_decay == 0x0F):
                lane = "Sub bass"
            elif voice == 1:
                lane = "Lead"
            elif any(c & 0x80 for c in controls):
                # Both drums mix noise with a falling tone: a triangle's is
                # the kick, a pulse's the snare.
                lane = "Kick" if controls[0] & 0x10 else "Snare"
            else:
                lane = "Arp"
            result.append((lane, voice, begin, end))
    return result


ATTACK_MS = [2, 8, 16, 24, 38, 56, 68, 80, 100, 250, 500, 800, 1000, 3000, 5000, 8000]


def envelope_levels(frames, voice):
    """The voice's envelope level (0-255) at the start of every frame."""
    ticks = [ms * 1000 // 256 + 1 for ms in ATTACK_MS]
    level, stage, elapsed, waited, gate = 0, "release", 0, 0, 0
    base = voice * 7
    levels = []
    for registers, writes in frames:
        levels.append(level)
        control, attack_decay, sustain_release = registers[base + 4:base + 7]
        if control & 1 and (not gate or any(r == base + 4 and not value & 1 for r, value in writes)):
            stage = "attack"
        elif not control & 1:
            stage = "release"
        gate = control & 1
        left = CLOCK // 50
        while left > 0:
            rate = {"attack": attack_decay >> 4, "decay": attack_decay & 15, "release": sustain_release & 15}[stage]
            until = ticks[rate] - elapsed
            if until <= 0:
                until += 32768
            if left < until:
                elapsed = (elapsed + left) % 32768
                break
            left, elapsed = left - until, 0
            if stage == "attack":
                waited = 0
                level = min(level + 1, 255)
                if level == 255:
                    stage = "decay"
                continue
            waited += 1
            if waited >= next(n for floor, n in ((93, 1), (54, 2), (26, 4), (14, 8), (6, 16), (-1, 30)) if level > floor):
                waited = 0
                if level and (stage == "release" or level != (sustain_release >> 4) * 17):
                    level -= 1
    return levels


def carry_levels(frames, notes):
    """Start slow attacks where the voice's previous note left the envelope.

    On one chip a note begins at that level. On a lane of its own it would
    begin at zero, so a five-second pad would fade in instead of sounding at
    once. Its first frame rises at the rate that reaches the level in time.
    """
    levels = [envelope_levels(frames, voice) for voice in range(3)]
    previous = {}
    for lane, voice, begin, _ in notes:
        register = voice * 7 + 5
        rate = frames[begin][0][register] >> 4
        level = levels[voice][begin]
        if previous.get(voice, lane) != lane and rate > 4 and level:
            lift = min(range(16), key=lambda r: abs(CLOCK / 50 / (ATTACK_MS[r] * 1000 // 256 + 1) - level))
            frames[begin][0][register] = lift << 4 | frames[begin][0][register] & 15
            print(f"{lane} at bar {begin / BAR_FRAMES + 1:.2f} starts at level {level}: attack {lift:X} for one frame")
        previous[voice] = lane


def packet(frames, voice, starts, pans):
    """One row of one voice as an Mla SID score program packet."""
    base = voice * 7
    first = frames[0][0]
    ring = any(registers[base + 4] & 4 for registers, _ in frames)
    volume = first[24] & 15
    result = MAGIC + [voice, len(frames), FRAME_MICROS & 127, (FRAME_MICROS >> 7) & 127, (FRAME_MICROS >> 14) & 127,
                      2 | 8 | (4 if ring else 0) | (16 if volume != 15 else 0)]
    if ring:
        source = (voice + 2) % 3 * 7
        frequency = first[source] + 256 * first[source + 1]
        result += [frequency & 127, (frequency >> 7) & 127, frequency >> 14]
    if volume != 15:
        result += [volume]
    for index, (registers, _) in enumerate(frames):
        values = registers[base:base + 7]
        mask = sum((value >> 7) << bit for bit, value in enumerate(values))
        result += [int(starts and index == 0), mask, pans[index][voice]]
        result += [value & 127 for value in values]
    # mlacker's SYSEX cell holds 80 bytes, with 7D in the ID column.
    assert len(result) <= 76 and all(0 <= value < 128 for value in result)
    return result


def note_name(registers, voice):
    """The pitch a voice starts on. The register frames play it; this shows it."""
    frequency = (registers[voice * 7] + 256 * registers[voice * 7 + 1]) * CLOCK / 2 ** 24
    note = round(69 + 12 * math.log2(frequency / 440))
    return f"{NOTES[note % 12]}{note // 12 - 1}"


def arrange(frames, width):
    """Cut every lane into bars. Equal bars share a pattern."""
    pans = placements(frames, width)
    silent = next(i for i, f in enumerate(frames) if f[0][24] & 15 == 0 and i > BAR_FRAMES)
    bars = -(-silent // BAR_FRAMES)
    rows = {lane: {} for lane in LANES}
    notes = gestures(frames)
    carry_levels(frames, notes)
    for lane, voice, begin, end in notes:
        for at in range(begin, end, FRAMES_PER_ROW):
            if at >= silent:  # The original fade has reached zero.
                break
            stop = min(at + FRAMES_PER_ROW, end)
            note = [""] * 4
            if at == begin:
                length = (min(end, -(-silent // FRAMES_PER_ROW) * FRAMES_PER_ROW) - begin) / FRAMES_PER_ROW
                note = [note_name(frames[begin][0], voice), "100", f"{length:.2f}", "0.00"]
            message = packet(frames[at:stop], voice, at == begin, pans[at:stop])
            assert at // FRAMES_PER_ROW not in rows[lane]  # One note at a time in a lane.
            ring = bool(message[11] & 4)
            rows[lane][at // FRAMES_PER_ROW] = (*note, "7D", " ".join(f"{v:02X}" for v in message[1:])), ring
    patterns, matrix = [], []
    known = {}
    counts = {}
    for lane in LANES:
        order = []
        for bar in range(bars):
            cells = [rows[lane].get(bar * PATTERN_ROWS + row) for row in range(PATTERN_ROWS)]
            if not any(cells):
                order.append(0)
                continue
            key = (lane, tuple(c[0] if c else None for c in cells))
            if key not in known:
                # Matrix cells show ten characters.
                name = lane.split()[0] + (" pad" if any(c and c[1] for c in cells) else "")
                counts[name] = counts.get(name, 0) + 1
                patterns.append((lane, f"{name} {counts[name]}" if "pad" in name else f"{name} {counts[name]:02d}", key[1]))
                known[key] = len(patterns)
            order.append(known[key])
        matrix.append(order)
    return patterns, matrix


def parameters():
    p = {key: 0.0 for key in range(100, 126)}
    p.update({key: 0.0 for key in range(300, 325)})
    p.update({100: 64 / 66, 106: 2 / 24, 107: 8192 / 16383,
              113: 0.5, 116: 0.5})
    for voice in range(3):
        b = 200 + voice * 20
        p.update({b + field: 0.0 for field in range(14)})
        p.update({b + 11: 0.5, b + 12: 0.5})
    assert len(p) == 93
    return p


def project(frames, plugin, width=0.4):
    records = []

    def emit(*values):
        for value in values:
            records.append(["string" if isinstance(value, str) else "real" if isinstance(value, float) else "integer", value])

    arranged, matrix = arrange(frames, width)
    patterns, bars = len(arranged), len(matrix[0])
    params = parameters()
    emit("MLACK", 1, 5, BPM, 4, 4, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0,
         0, 1, 60, 0, 1, 0, 0, 0, 0, 0, 0)
    emit(0, len(LANES))
    for slot in range(1, len(LANES) + 1):
        emit(slot, plugin, len(params))
        for key, value in sorted(params.items()):
            emit(key, float(value))
    emit(1, patterns + 1, patterns)
    for pattern, (lane, name, rows) in enumerate(arranged):
        emit(pattern + 1, name)
        emit(2, 0, 1, 0, 0, 1, 1, 0, 1)
        emit(lane, 0, 100, 0, 0, 1, LANES.index(lane) + 1, 1, 2, 1, 0, 0)
        emit(PATTERN_ROWS)
        for row, cells in enumerate(rows):
            emit(7, str(row), *(cells or [""] * 6))
    emit(bars, *matrix[0], "MIDI_LEARN", 0, "AUX_EFFECTS", 0)
    emit(*([1] * patterns), 0, 0, "TRACK_INSERTS", 0)
    for _ in range(patterns):
        emit(1, 0, 0, 0, 0)
    emit(0, -1, "SAMPLER_PADS", 0, "SONG_MATRIX", len(LANES) - 1)
    for order in matrix[1:]:
        emit(bars, *order)
    emit("TRACK_OUTPUTS")
    for _ in range(patterns):
        emit(1, 0)
    emit("MATRIX_GRID", PATTERN_ROWS, "MASTER_BUS", 0, 0, 30, 20, 100,
         100, 0, 100, 500, 0, 100, 2500, 0, 100, 8000, 0, 100, 1,
         "MATRIX_LOOPS", 0, "AUX_OUTPUTS")
    for _ in range(patterns):
        emit(1, 0)
    emit("PAD_MARKERS", 0, "INSTRUMENT_INPUTS")
    for _ in range(patterns):
        emit(1, 0)
    emit("AUDIO_PROPERTIES")
    for _ in range(patterns):
        emit(1, 0)
    emit("AUDIO_GROUPS", 0, 0, "PROJECT_OPTIONS", 0, 1, "MIDI_KNOBS", 0,
         "COPYRIGHT_NOTICE", NOTICE)
    return {"format": "mlacker-project", "version": 1, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sid", type=Path)
    parser.add_argument("--plugin", default="~/.local/plugins/VST3/MlaSid.vst3")
    parser.add_argument("--width", type=float, default=0.4, help="Musical voice spread, 0=mono .. 1=hard pan (default 0.4)")
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parents[1] / "last_ninja_2_central_park.mlaproj/Project.mlack")
    args = parser.parse_args()
    if not 0 <= args.width <= 1:
        parser.error("--width must be between 0 and 1")
    data = args.sid.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        parser.error("Expected HVSC Last_Ninja_2.sid (SHA-256 mismatch)")
    frames = trace(data)
    document = project(frames, str(Path(args.plugin).expanduser()), args.width)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(record, ensure_ascii=False) for record in document["records"]]
    args.output.write_text('{\n  "format": "mlacker-project",\n  "version": 1,\n  "records": [\n    '
                           + ',\n    '.join(lines) + '\n  ]\n}\n')
    print(f"Wrote {args.output}: {len(frames) // BAR_FRAMES} bars at {BPM} BPM")


if __name__ == "__main__":
    main()
