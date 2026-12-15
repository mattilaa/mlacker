"""Verify the reference SID program, responsive playback, Stop, and saved credits.

Usage: last_ninja_2_tui_smoke.py <mlacker> <MlaSid.vst3>
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

from session_tui_smoke import Terminal, F1


def wait_for_credits(tui, timeout=20.0):
    """Project parsing and the first plugin load can exceed two seconds in CI."""
    credits = (b"Copyright notice", b"Central Park (in-game)", b"Matt Gray", b"1988 System 3", b"CoGFV_xxR64")
    frame = bytearray()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        frame.extend(tui.read(min(0.2, max(0, deadline - time.monotonic()))))
        if all(credit in frame for credit in credits):
            return
        assert tui.process.poll() is None, (
            "mlacker exited before showing project credits", tui.process.returncode, frame[-6000:]
        )
    missing = [credit.decode() for credit in credits if credit not in frame]
    raise AssertionError((f"Project credits did not appear within {timeout}s", missing, frame[-6000:]))


LANES = ["Bass", "Sub bass", "Lead", "Arp", "Kick", "Snare"]
BARS, ROWS, FRAMES = 177, 16, 6


def inspect_score(document):
    """Check the arrangement. Returns the fingerprint of what it plays and the
    names of the bass lane's patterns, bar by bar."""
    records = document["records"]
    assert records[3] == ["integer", 125]
    values = [value for _, value in records]
    # Every lane has an Mla SID of its own, with the same patch.
    assert values[27:29] == [0, len(LANES)]
    at = 29
    for slot in range(1, len(LANES) + 1):
        assert values[at] == slot and values[at + 1].endswith("MlaSid.vst3") and values[at + 2] == 93
        params = dict(zip(values[at + 3:at + 189:2], values[at + 4:at + 189:2]))
        assert params[101] == params[102] == params[119] == 0.0
        at += 3 + 2 * 93
    count = values[at + 2]
    assert values[at:at + 3] == [1, count + 1, count] and count < 200
    at += 3
    patterns = {}
    for pattern in range(1, count + 1):
        assert values[at] == pattern
        name = values[at + 1]
        at += 2
        assert values[at + 8] == 1
        at += 9
        lane = LANES.index(values[at])
        assert name.startswith(LANES[lane].split()[0]) and len(name) <= 10
        assert values[at + 1:at + 12] == [0, 100, 0, 0, 1, lane + 1, 1, 2, 1, 0, 0]
        at += 12
        assert values[at] == ROWS
        at += 1
        rows = []
        for row in range(ROWS):
            assert values[at:at + 2] == [7, str(row)]
            rows.append(values[at + 2:at + 8])
            at += 8
        patterns[pattern] = lane, name, rows
    assert len({(lane, str(rows)) for lane, _, rows in patterns.values()}) == count  # No duplicates.
    assert len({name for _, name, _ in patterns.values()}) == count
    matrix = [values[at + 1:at + 1 + BARS]]
    assert values[at] == BARS
    at = values.index("SONG_MATRIX") + 1
    assert values[at] == len(LANES) - 1
    at += 1
    for _ in LANES[1:]:
        assert values[at] == BARS
        matrix.append(values[at + 1:at + 1 + BARS])
        at += 1 + BARS
    assert {p for order in matrix for p in order} - {0} == set(patterns)
    assert values[values.index("MATRIX_GRID") + 1] == ROWS

    # voice -> frame -> (retrigger, pan, seven registers, volume)
    voices = [[None] * (BARS * ROWS * FRAMES) for _ in range(3)]
    sounding = [set() for _ in LANES]
    for lane, order in enumerate(matrix):
        held = 0.0  # Row until which the lane's last note sounds.
        for bar, pattern in enumerate(order):
            if not pattern:
                continue
            assert patterns[pattern][0] == lane
            for row, cells in enumerate(patterns[pattern][2]):
                at = bar * ROWS + row
                if cells[0]:
                    assert cells[1] == "100" and cells[3] == "0.00" and at >= held
                    held = at + float(cells[2])
                if not cells[5]:
                    assert cells == [""] * 6 and at >= held
                    continue
                assert cells[4] == "7D" and at < held  # Registers play under a note.
                message = [0x7D] + [int(value, 16) for value in cells[5].split()]
                assert message[:6] == [0x7D, 0x4D, 0x53, 0x49, 0x44, 1]
                voice, frames, flags = message[6], message[7], message[11]
                assert message[8] | message[9] << 7 | message[10] << 14 == 20000
                assert frames == FRAMES and flags & 11 == 10
                header = 12 + 3 * bool(flags & 4) + bool(flags & 16)
                volume = message[header - 1] if flags & 16 else 15
                assert len(message) == header + 10 * frames
                for frame in range(frames):
                    retrigger, mask, pan, *low = message[header + frame * 10:header + (frame + 1) * 10]
                    registers = [value | (mask >> bit & 1) << 7 for bit, value in enumerate(low)]
                    assert registers[4] & 1 and pan in (30, 50, 70)
                    if registers[4] & 0x80:
                        assert pan == 50  # Percussion is centred.
                    if registers[4] & 4:
                        assert flags & 4  # Ring modulation brings its source.
                    index = at * FRAMES + frame
                    assert voices[voice][index] is None  # One lane at a time plays a voice.
                    voices[voice][index] = retrigger, pan, *registers, volume
                sounding[lane].add(at)
    assert all(sounding)
    assert voices[2][0][2:4] == (0x6B, 0x2F)  # Reference's first F5 octave band.
    assert voices[0][192][2:4] == (0xED, 0x05)  # First in-game bass entry, at bar 3.
    assert voices[1][192][2:4] == (0xF6, 0x02)
    assert voices[0][192][1] == 30 and voices[1][192][1] == 70  # Bass left, sub bass right.
    assert max(max(lane) for lane in sounding) == 2818  # The fade ends there.
    canonical = b"".join(bytes([voice, *(frame or (255,))]) for voice in range(3) for frame in voices[voice])
    names = [patterns[pattern][1] if pattern else "" for pattern in matrix[0]]
    return hashlib.sha256(canonical).hexdigest(), names


def main():
    source = Path(__file__).resolve().parents[1] / "examples/last_ninja_2_central_park.mlaproj"
    with tempfile.TemporaryDirectory(prefix="mlacker-last-ninja-reference-") as folder:
        project = Path(folder) / source.name
        shutil.copytree(source, project)
        path = project / "Project.mlack"
        document = json.loads(path.read_text())
        fingerprint, bass = inspect_score(document)
        assert fingerprint == "30a1ad6b1e1da35e45ab47cbe5138d47a66c0d9a814bfcd08ba51a1b9a4c9c2b"
        print("Reference program SHA-256:", fingerprint, flush=True)
        for record in document["records"]:
            if record[0] == "string" and record[1].endswith("MlaSid.vst3"):
                record[1] = str(Path(sys.argv[2]).resolve())
        path.write_text(json.dumps(document))
        original_strings = [value for kind, value in document["records"] if kind == "string"]
        for repeat in range(2):
            tui = Terminal(str(project))
            try:
                wait_for_credits(tui)
                tui.send(b"\x1b", 0.3)
                if repeat == 0:
                    tui.send(b"M", 0.3)
                    tui.send(b"j" * 40, 0.3)
                started = time.monotonic()
                frame = tui.send_until(b" ", b"PLAY", timeout=4.0)
                assert b"PLAY" in frame and time.monotonic() - started < 2.0
                if repeat == 0:
                    started = time.monotonic()
                    frame = tui.send(F1, 0.15)
                    assert b"New session" in frame and time.monotonic() - started < 1.0
                    tui.send(b"\x1b", 0.2)
                    tui.read(4.0)
                    frame = tui.send(b"M", 0.3)
                    # Playback started at bar 41 and is two to four bars on. The
                    # editor shows the bass pattern of the bar that plays.
                    assert bass[40] not in bass[42:45]
                    assert b"PLAY" in frame and any(f" {name} ".encode() in frame.split(b"Pattern / ")[-1][:40]
                                                    for name in bass[42:45]), frame[-6000:]
                    tui.send(b"M", 0.2)
                started = time.monotonic()
                frame = tui.send_until(b" ", b"STOP", timeout=4.0)
                assert b"STOP" in frame and time.monotonic() - started < 2.0
                if repeat == 0:
                    tui.send(b"M", 0.2)
                frame = tui.send_until(b"\x13", b"Saved project:", timeout=20.0)
                assert b"Saved project:" in frame, frame[-6000:]
            finally:
                tui.close()
            saved = json.loads(path.read_text())
            assert [value for kind, value in saved["records"] if kind == "string"] == original_strings
    print("PASS: reference program, responsive pattern transitions, stop and copyright save/reopen")


if __name__ == "__main__":
    main()
