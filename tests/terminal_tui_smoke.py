"""Exercise the built mlacker TUI in a real PTY, without third-party packages.

Usage: python3 mlacker/tests/terminal_tui_smoke.py mlacker/build/cmake/bin/mlacker
"""
import fcntl
import os
import re
import select
import struct
import subprocess
import sys
import termios
import time
import tempfile
import wave

# The menu bar opens with F1; Tab cycles panes.
F1 = b"\x1bOP"


def main():
    master, slave = os.openpty()
    before = termios.tcgetattr(slave)
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    env = dict(os.environ, TERM="xterm-256color", COLORTERM="truecolor")
    # Never the user's own settings file (~/.config/mlacker/settings).
    env.setdefault("MLACKER_SETTINGS", os.path.join(tempfile.mkdtemp(prefix="mlacker-settings-"), "settings"))
    env["MLANG_TUI_NO_HARDWARE"] = "1"
    env.pop("NO_COLOR", None)
    process = subprocess.Popen([sys.argv[1]], stdin=slave, stdout=slave, stderr=slave, env=env)
    pending_output = bytearray()

    def read_until(needle, timeout=5):
        nonlocal pending_output
        data = pending_output
        pending_output = bytearray()
        deadline = time.monotonic() + timeout
        while needle not in data and time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], 0.1)
            if ready:
                data.extend(os.read(master, 65536))
            elif process.poll() is not None:
                break
        assert needle in data, f"Missing {needle!r}; output tail: {data[-300:]!r}"
        end = data.index(needle) + len(needle)
        pending_output = data[end:]
        return data[:end]

    def read_frame(expected_pane, dialog_pane=None, table_cell=None, table_text=None, pattern_grainy=False, frame=None):
        if frame is None:
            frame = read_until(b"\x1b[0m")
        # Inspect rendered border colors, not application debug/status text.
        x = y = 0
        foreground = None
        background = None
        backgrounds = {}
        glyphs = {}
        cells = {}
        for token in re.split(r"(\x1b\[[0-?]*[ -/]*[@-~])", frame.decode()):
            if token.startswith("\x1b["):
                params = token[2:-1]
                if token.endswith("H"):
                    row, col = map(int, params.split(";"))
                    x, y = col - 1, row - 1
                elif token.endswith("m") and params.startswith("38;2;"):
                    foreground = tuple(map(int, params.split(";")[2:]))
                elif token.endswith("m") and params.startswith("48;2;"):
                    background = tuple(map(int, params.split(";")[2:]))
            else:
                for _glyph in token:
                    cells[x, y] = foreground
                    backgrounds[x, y] = background
                    glyphs[x, y] = _glyph
                    x += 1
        borders = [(0, 8), (23, 8), (23, 18)]
        selected = [i for i, point in enumerate(borders) if cells.get(point) == (145, 184, 235)]
        assert selected == ([] if expected_pane is None else [expected_pane]), selected
        if table_cell is not None:
            point, expected = table_cell
            assert backgrounds.get(point) == expected, (point, backgrounds.get(point), expected)
        if table_text is not None:
            (x, y), expected = table_text
            actual = "".join(glyphs.get((x + i, y), "") for i in range(len(expected)))
            assert actual == expected, (actual, expected)
        if pattern_grainy:
            assert any(0x2800 < ord(glyph) <= 0x28ff for (x, y), glyph in glyphs.items()
                       if x >= 28 and 4 <= y <= 13), "Missing sub-row Braille waveform"
        if dialog_pane is not None:
            dialog_borders = [(3, 3), (3, 8), (28, 8)]
            dialog_selected = [i for i, point in enumerate(dialog_borders)
                               if cells.get(point) == (145, 184, 235)]
            assert dialog_selected == [dialog_pane], dialog_selected
        return frame

    def read_dialog_closed(title, expected_pane, timeout=5):
        # The press animation may produce zero or several modal frames. A
        # loaded runner can skip straight to the completed action's repaint.
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            assert remaining > 0, f"Dialog did not close: {title!r}"
            frame = read_until(b"\x1b[0m", timeout=remaining)
            if title not in frame:
                return read_frame(expected_pane, frame=frame)
            read_frame(None, frame=frame)

    try:
        frame = read_frame(None)
        assert b"\x1b[?1049h" in frame and b"\x1b[?25l" in frame
        assert b"38;2;" in frame and b"48;2;" in frame
        assert "┌".encode() in frame and b"New session" in frame
        assert b"\x1b[>1u" in frame
        assert b" BPM 120 | Time 00:00.000 | 4/4 | MIDI IN " in frame
        assert "○" in frame.decode()
        assert b"w/b: col" not in frame
        # Switch to Edit, activate Undo, then reopen and dismiss with Escape.
        os.write(master, b"\x1b[C")
        assert b"Undo" in read_frame(None)
        os.write(master, b"\r")
        assert b"Command selected" in read_frame(0)
        # Pattern selection updates the editor immediately; list shortcuts work.
        os.write(master, b"j")
        assert b"Pattern / 2 Verse" in read_frame(0, table_cell=((1, 3), (44, 77, 118)), table_text=((28, 4), "E-4"))
        os.write(master, b"G")
        assert b"Pattern / 3 Chorus" in read_frame(0, table_text=((28, 4), "G#4"))
        os.write(master, b"gg")
        assert b"Pattern / 1 Intro" in read_frame(0, table_text=((28, 4), "C-4"))

        def pattern_menu(keys):
            os.write(master, F1 + b"llll")
            assert b"Add pattern" in read_frame(None)
            os.write(master, keys)

        pattern_menu(b"j\r")
        assert b"Pattern / 4 Intro copy" in read_frame(0)
        pattern_menu(b"jj\r")
        assert b"Rename pattern" in read_frame(None)
        os.write(master, b"\x15Break\r")
        assert b"004 Break" in read_frame(0)
        pattern_menu(b"jjjjjj\r")    # Remove pattern, last under the matrix entries
        assert b"004 Break" not in read_frame(0)
        pattern_menu(b"\r")
        assert b"Pattern / 5 Pattern 5" in read_frame(0, table_text=((28, 4), "   "))
        os.write(master, b"dd")
        assert b"005 Pattern 5" not in read_frame(0)
        os.write(master, b"gg")
        read_frame(0)
        # The song lives in the matrix now (Shift+M); the sidebar keeps patterns.
        os.write(master, F1 + b"ll")
        assert b"Song matrix" in read_frame(None)
        os.write(master, b"j\r")
        matrix = read_frame(1)       # the matrix takes the pattern pane
        assert b"Song matrix" in matrix and b"ROW" in matrix and b"L1" in matrix
        os.write(master, b"o")
        assert b"Row inserted" in read_frame(1)
        os.write(master, b"dd")
        assert b"Matrix row removed" in read_frame(1)
        os.write(master, b"M")       # close it again
        read_frame(1)
        os.write(master, F1 + b"ll")
        read_frame(None)
        os.write(master, b"\r")
        assert b" Patterns " in read_frame(0)
        # Browsing the matrix leaves its last cell's pattern selected, so come
        # back to pattern 1 explicitly from the library pane.
        os.write(master, b"gg")
        read_frame(0)
        # Tab cycles panes forwards and Shift+Tab backwards, in both the CSI Z
        # spelling and the modified-Tab one this app's keyboard mode produces.
        os.write(master, b"\t")
        read_frame(1)
        os.write(master, b"\t")
        read_frame(2)
        os.write(master, b"\x1b[Z")
        read_frame(1)
        os.write(master, b"\x1b[9;2u")
        read_frame(0)
        os.write(master, b"\x1b[9;2u")  # wraps backwards to the last pane
        read_frame(2)
        os.write(master, b"\t")
        read_frame(0)
        # The sequence is a real 64-row table; column/row input stays in its pane.
        os.write(master, b"\t")
        read_frame(1)
        os.write(master, b"G")
        assert b"064" in read_frame(1)
        os.write(master, b"gg")
        read_frame(1, table_text=((24, 4), "001"))
        os.write(master, b"m")
        mixer_frame = read_frame(2)
        assert b" Mixer " in mixer_frame and b"VOL" in mixer_frame and b"100" in mixer_frame and b"P0" in mixer_frame
        assert b"STOP" in mixer_frame  # no synthetic animation while stopped
        os.write(master, F1 + b"ll")
        assert b"Meter" in read_frame(None)
        os.write(master, b"jjjjjl")
        assert b"Grainy (osc)" in read_frame(None)
        os.write(master, b"j\r")
        grainy = read_frame(2).decode()
        assert any("\u2800" <= glyph <= "\u28ff" for glyph in grainy)
        os.write(master, F1 + b"ll")
        read_frame(None)
        os.write(master, b"jjjjjl")
        read_frame(None)
        os.write(master, b"\r")
        solid = read_frame(2).decode()
        # Note-duration rails use Braille independently of the meter style.
        assert not any("\u2800" <= glyph <= "\u28ff" for glyph in solid.split(" Mixer ", 1)[1])
        os.write(master, b"m")
        while b" Inspector " not in read_frame(1):
            pass
        # MIDI starts compact; z cycles only this track, Z cycles all tracks.
        os.write(master, b"z")
        read_frame(1, table_text=((39, 3), "LEN"))
        os.write(master, b"z")
        read_frame(1, table_text=((51, 3), "CC1"))
        os.write(master, b"z")
        # Data-only retains populated timing fields and hides the empty CC.
        read_frame(1, table_text=((39, 3), "LEN"))
        os.write(master, b"z")
        read_frame(1, table_text=((39, 3), "NOTE"))
        os.write(master, b"Z")
        read_frame(1, table_text=((39, 3), "LEN"))
        os.write(master, b"Z")
        read_frame(1, table_text=((51, 3), "CC1"))
        os.write(master, b"Z")
        read_frame(1, table_text=((39, 3), "LEN"))
        os.write(master, b"Z")
        read_frame(1, table_text=((39, 3), "NOTE"))
        # Continue the editing checks with every field visible.
        os.write(master, b"Z")
        read_frame(1, table_text=((39, 3), "LEN"))
        os.write(master, b"Z")
        read_frame(1, table_text=((51, 3), "CC1"))
        os.write(master, b"l")
        read_frame(1, table_cell=((34, 4), (60, 91, 128)))
        os.write(master, b"j")
        read_frame(1, table_cell=((34, 5), (60, 91, 128)))
        os.write(master, b"j" * 70)
        assert b"064" in read_frame(1)
        os.write(master, b"h" + b"k" * 70)
        assert b"001" in read_frame(1, table_cell=((28, 4), (60, 91, 128)))
        os.write(master, b"K")
        read_frame(1, table_text=((28, 4), "C#4"))
        os.write(master, b"\x1b[106;2u")
        read_frame(1, table_text=((28, 4), "C-4"))
        os.write(master, b"l\r")
        assert b"Editing:" in read_frame(1)
        os.write(master, b"\x15128\r")
        assert b"Invalid type" in read_frame(1)
        os.write(master, b"\x1542\r")
        read_frame(1, table_text=((34, 4), "42"))
        os.write(master, b"\r\x1599")
        read_frame(1)
        os.write(master, b"\x1b")
        read_frame(1, table_text=((34, 4), "42"))
        # CC cells reject text and remain editable until corrected.
        os.write(master, b"lll\r\x15qhjk\r")
        assert b"four 1/64 steps" in read_frame(1)
        os.write(master, b"\x1564\r")
        read_frame(1, table_text=((51, 4), "64"))
        os.write(master, b"hhhh")
        read_frame(1, table_cell=((28, 4), (60, 91, 128)))
        # Empty note commits as a rest; clearing preserves ROW, dd removes it.
        os.write(master, b"\r\x15\r")
        read_frame(1, table_text=((28, 4), "   "))
        os.write(master, b"\x1b[127;2u")
        read_frame(1, table_text=((34, 4), "   "))
        os.write(master, b"d")
        read_frame(1, table_text=((28, 4), "   "))
        os.write(master, b"d")
        read_frame(1, table_text=((28, 4), "C-4"))
        os.write(master, b"j" * 70)
        frame = read_frame(1)
        assert b"063" in frame and b"064" not in frame
        os.write(master, b"k" * 70)
        read_frame(1)
        # dd in an inline editor is text, not a row command.
        os.write(master, b"llll\r\x15dd\r")
        assert b"four 1/64 steps" in read_frame(1)
        os.write(master, b"\x1b")
        read_frame(1)
        os.write(master, b"hhhh")
        read_frame(1)
        def track_menu(keys):
            os.write(master, F1 + b"lll")
            assert b"Create MIDI track" in read_frame(None)
            os.write(master, keys)

        # Track menu acts on the group containing the selected child column.
        track_menu(b"jjjjjjj\rjjj\r")
        read_frame(1, table_text=((39, 3), "NOTE"))
        track_menu(b"jjjjjjj\rjjjj\r")
        read_frame(1, table_text=((51, 3), "CC1"))
        track_menu(b"jjjjjjj\r\r")
        read_frame(1, table_text=((51, 4), "   "))
        os.write(master, b"hhh")  # select VEL in the original note line
        read_frame(1)
        track_menu(b"jjjjjjj\rj\r")
        read_frame(1, table_text=((51, 4), "C-4"))
        track_menu(b"jjjjjjj\rjj\r")
        read_frame(1, table_text=((51, 4), "   "))
        track_menu(b"jjjjjjj\rjj\r")
        read_frame(1, table_text=((28, 4), "C-4"))
        track_menu(b"jjj\r")
        assert b"Rename track" in read_frame(None)
        os.write(master, b"\x15Lead qhjk\r")
        assert b"Lead qhjk" in read_frame(1)
        # The helper already checked the create entries are listed.
        track_menu(b"")
        os.write(master, b"\r")
        created = read_frame(1, table_text=((24, 4), "001"))
        assert b"Track 4" in created
        os.write(master, b"zz")  # expand the newly created compact track
        read_frame(1)
        track_menu(b"jjjj\r")
        assert b"Track 4 copy" in read_frame(1, table_text=((24, 4), "001"))
        track_menu(b"jjjjjjjjjj\r")
        assert b"Delete track" in read_frame(None)
        os.write(master, b"\r")
        frame = read_dialog_closed(b"Delete track", 1)
        assert b"Track 4 copy" not in frame
        track_menu(b"jjjjjjjjj\r")
        assert b"Clear track" in read_frame(None)
        os.write(master, b"\r")
        read_dialog_closed(b"Clear track", 1)
        track_menu(b"jjjjj\r")
        assert b"[M]" in read_frame(1)
        # Automation: add a CC column, reassign it, then remove it again.
        track_menu(b"jjjjjjjj\r\r")
        assert b"Add CC column" in read_frame(None)
        os.write(master, b"\x15cc:74\r")
        assert b"CC: cc:1 cc:74" in read_frame(1)
        track_menu(b"jjjjjjjj\rj\r")
        assert b"Configure CC column" in read_frame(None)
        os.write(master, b"\x15cutoff:0:1000\r")
        assert b"CC: cc:1 cutoff:0:1000" in read_frame(1)
        track_menu(b"jjjjjjjj\rjj\r")
        assert b"Remove the selected CC column" in read_frame(None)
        os.write(master, b"\r")
        frame = read_dialog_closed(b"Remove the selected CC column", 1)
        assert b"CC: cc:1" in frame and b"cutoff" not in frame
        track_menu(b"")
        os.write(master, b"j\r")
        assert b"[AUDIO]" in read_frame(1)
        # Import stereo WAV and mono 24-bit AIFF through Add -> Audio. No devices or
        # third-party codecs are needed; known amplitudes verify channel colors.
        with tempfile.TemporaryDirectory(prefix="mlang-tui-audio-") as fixture_dir:
            wav_path = os.path.join(fixture_dir, "stereo.WAV")
            with wave.open(wav_path, "wb") as wav:
                wav.setparams((2, 2, 8000, 0, "NONE", "not compressed"))
                wav.writeframes(struct.pack("<hh", 16384, -8192) * 72000)
            aif_path = os.path.join(fixture_dir, "mono.AIF")
            comm = struct.pack(">hIh", 1, 8000, 24) + bytes.fromhex("400bfa00000000000000")
            samples = bytes.fromhex("400000") * 8000  # 0.5 as a 24-bit sample
            chunks = b"COMM" + struct.pack(">I", len(comm)) + comm
            chunks += b"SSND" + struct.pack(">I", len(samples) + 8) + bytes(8) + samples
            with open(aif_path, "wb") as fixture:
                fixture.write(b"FORM" + struct.pack(">I", len(chunks) + 4) + b"AIFF" + chunks)
            for path in (wav_path, aif_path):
                if path == aif_path:
                    os.write(master, b"\x7f")  # remove the WAV instance, not the loaded sample
                    assert b"WAVE" not in read_frame(1)
                    os.write(master, b"jjjjj")  # next import starts on row 6
                    read_frame(1)
                os.write(master, F1 + b"lllll\r")
                assert b"Add audio" in read_frame(None, 1)
                os.write(master, b"\x15" + path.encode() + b"\r")
                imported = read_frame(1)
                assert b"WAVE" in imported
                assert b"38;2;138;138;138" in imported  # mono sum, gray
                assert b"38;2;90;220;140" not in imported and b"38;2;239;101;117" not in imported
                if path == wav_path:
                    assert any(0x2800 < ord(c) <= 0x28ff for c in imported.decode())
                os.write(master, b"z")
                zoomed = read_frame(1)
                assert b"WAVE" in zoomed and b"WAVE x2" not in zoomed  # no waveform zoom
                os.write(master, b"s")
                assert b" Sample " in read_frame(2)  # s focuses the Sample pane
                # The focused Sample pane zooms with +/-.
                os.write(master, b"+" * 15)
                assert b"1 frames/px" in read_frame(2)
                os.write(master, b"-")
                assert b" Sample " in read_frame(2)
                os.write(master, b"\x1b[Z")
                read_frame(1)
                # Both views share the texture and type controls.
                os.write(master, F1 + b"ll")
                read_frame(None)
                os.write(master, b"jjjjlj\r")
                assert b"Grainy Filled" in read_frame(1, pattern_grainy=True)
                os.write(master, F1 + b"ll")
                read_frame(None)
                os.write(master, b"jjjjljjlj\r")
                assert b"Grainy Wave" in read_frame(1, pattern_grainy=True)
                # The lower pane owns zoom input after Tab moves focus there.
                os.write(master, b"\t")
                read_frame(2)
                os.write(master, b"=")
                assert b" Sample " in read_frame(2)
                os.write(master, b"s")
                assert b" Inspector " in read_frame(1)  # closing hands focus back to the Pattern
                os.write(master, F1 + b"ll")
                read_frame(None)
                os.write(master, b"jjjjl\r")
                read_frame(1)
                os.write(master, F1 + b"ll")
                read_frame(None)
                os.write(master, b"jjjjljjl\r")
                read_frame(1)
                if path == aif_path:
                    os.write(master, b"s")
                    assert b" Sample " in read_frame(2)
                    os.write(master, b"\x1b[Z")
                    read_frame(1)
                    os.write(master, b"G")
                    assert b" Inspector " in read_frame(1)  # cursor past short clip
                    os.write(master, b"gg")
                    assert b" Sample " not in read_frame(1)  # requires s to reopen
            os.write(master, b"G")
            assert b"072" in read_frame(1)
            os.write(master, b"gg")
            read_frame(1)
        # Loaded samples survive removal of their source files and placements.
        os.write(master, b"jjjjj\x7f")
        assert b"WAVE" not in read_frame(1)
        os.write(master, F1 + b"ll")
        read_frame(None)
        os.write(master, b"jj\r")
        audio_view = read_frame(0)
        assert b" Audio " in audio_view and b"2 mono.AIF" in audio_view
        os.write(master, b"\r")  # reuse selected sample at the Pattern cursor (row 6)
        assert b"WAVE" in read_frame(0)
        os.write(master, b"\t" + b"j" * 15)
        read_frame(1)
        os.write(master, F1 + b"lljj\r\r")  # Audio focuses the sidebar; add a second instance at row 21
        assert b"WAVE" in read_frame(0)
        os.write(master, b"\t\x7f")
        assert b"WAVE" in read_frame(1)  # the first instance remains
        os.write(master, b"gg" + F1 + b"ll")
        read_frame(None)
        os.write(master, b"\r")
        assert b" Patterns " in read_frame(0)
        os.write(master, b"\t")
        read_frame(1)
        os.write(master, b"m")
        assert b"A5" in read_frame(2)
        os.write(master, b"m")
        while b" Inspector " not in read_frame(1):
            pass
        os.write(master, b"h" * 30)
        read_frame(1, table_cell=((28, 4), (60, 91, 128)), table_text=((24, 4), "001"))
        # Menu navigation must not mutate the underlying table, even after
        # scrolling beyond its viewport; column keys are captured too.
        os.write(master, F1)
        read_frame(None)
        os.write(master, b"j" * 70 + b"llGm\x1b[106;6u")
        read_frame(None)
        os.write(master, b"\x1b")
        assert b"001" in read_frame(1, table_cell=((28, 4), (60, 91, 128)))
        os.write(master, F1 + b"ll\r")  # View > Patterns also focuses the sidebar.
        read_frame(0)
        # List navigation selects another pattern; its mixer is independent.
        os.write(master, b"jl")
        assert b"Pattern / 2 Verse" in read_frame(0)
        os.write(master, b"m")
        assert b"A5" not in read_frame(2)
        os.write(master, b"m")
        while b" Inspector " not in (closed_frame := read_frame(1)):
            pass
        read_frame(1, table_cell=((28, 4), (60, 91, 128)), frame=closed_frame)
        os.write(master, b"\x1b[Z")
        read_frame(0)
        # Tab/Shift+Tab traverses the panes; Ctrl+Shift+H/J/K/L is ignored.
        for packet, pane in [(b"\t", 1), (b"\t", 2), (b"\x1b[Z", 1),
                             (b"\x1b[Z", 0), (b"\t", 1), (b"\t", 2)]:
            os.write(master, packet)
            read_frame(pane)
        os.write(master, b"\x1b[104;6u\x1b[106;6u\x1b[107;6u\x1b[108;6u\t")
        read_frame(0)  # Tab still advances from pane 2: the old shortcuts did nothing.
        os.write(master, b"\t")
        read_frame(1)
        os.write(master, b"\t")
        read_frame(2)
        os.write(master, F1)
        assert b"New session" in read_frame(None)
        os.write(master, b"\x1b[107;6u")
        os.write(master, b"\x1b")
        read_frame(2)  # ignored shortcut leaves the previous pane selected
        for dismissal in (F1,):
            os.write(master, F1)
            read_frame(None)
            os.write(master, dismissal)
            read_frame(2)
        # Non-file modal: configurable base buttons keep focus out of the view.
        for answer, status in [(b"\r", b"confirmed"), (b"l\r", b"cancelled")]:
            os.write(master, F1)
            read_frame(None)
            os.write(master, b"\r")
            question = read_frame(None)
            assert b"Start a new session?" in question and b"Cancel" in question
            os.write(master, answer)
            # The modal remains visible during the press animation, keeping
            # focus out of the view. A loaded runner can stall long enough for
            # the UI clock to run the whole animation before the next paint, so
            # the first frame may already show the modal closed.
            while True:
                frame = read_until(b"\x1b[0m")
                if b"Start a new session?" not in frame:
                    assert status in frame
                    break
                read_frame(None, frame=frame)
        # Cascades remain beside their ancestors. h closes only one level;
        # Escape from the grandchild closes every menu and restores pane 2.
        os.write(master, F1)
        read_frame(None)
        os.write(master, b"jjljl")  # File > Session > Recent sessions
        cascade = read_frame(None)
        assert b"Recent sessions" in cascade and b"Blue hour" in cascade and b">" in cascade
        os.write(master, b"jl")
        assert b"Ambient" in read_frame(None)
        os.write(master, b"h")
        parent = read_frame(None)
        assert b"Blue hour" in parent and b"Ambient" not in parent
        os.write(master, b"l")
        assert b"Ambient" in read_frame(None)
        os.write(master, b"\x1b")
        closed = read_frame(2)
        assert b"Blue hour" not in closed and b"Ambient" not in closed
        # File -> Session -> Open session creates a modal browser, not a status-only action.
        os.write(master, F1)
        read_frame(None)
        os.write(master, b"jjl\r")
        browser = read_frame(None, 1)
        assert b"Open session" in browser and b"Path: " in browser
        assert b"Directories" in browser and b"Files" in browser
        os.write(master, b"\x15tests/fixtures/tui_dialog\r")
        browser = read_frame(None, 0)
        assert b"alpha.session" in browser and b"qhjk session.session" in browser
        os.write(master, b"\t\t")  # path -> directories -> files
        read_frame(None, 2)
        os.write(master, b"\x1b[Z")  # files -> directories
        read_frame(None, 1)
        os.write(master, b"jl")  # select branch, expand it
        browser = read_frame(None, 1)
        assert b"child.session" in browser and b"nested" in browser
        os.write(master, b"\t")
        read_frame(None, 2)
        os.write(master, b"\x1b[Z\x1b[Z")
        read_frame(None, 0)
        os.write(master, b"\t\t\r")
        assert b"Selected:" in read_frame(2)
        # An invalid typed path keeps the dialog open, even when it contains q.
        # Ctrl+U moves focus from the directory tree to the path field, so the
        # marker may land a frame later than the keystroke.
        def frame_containing(marker, limit=4):
            for _ in range(limit):
                frame = read_until(b"\x1b[0m")
                if marker in frame:
                    return frame
            raise AssertionError(f"missing {marker!r}")

        os.write(master, F1 + b"jjl\r")
        read_frame(None, 1)
        os.write(master, b"\x15qhjk-does-not-exist.session\r")
        frame_containing(b"inaccessible")
        # Choosers reopen in the directory they last browsed, so a relative path
        # would resolve against that; type an absolute one.
        fixture_dir = os.path.abspath("tests/fixtures/tui_dialog")
        os.write(master, b"\x15" + os.path.join(fixture_dir, "qhjk session.session").encode() + b"\r")
        frame_containing(b"Selected:")
        # Cancellation restores pane focus and small viewports remain usable.
        os.write(master, F1 + b"jjl\r")
        read_frame(None, 1)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 6, 12, 0, 0))
        read_until(b"\x1b[0m")
        os.write(master, b"\x1b")
        read_until(b"\x1b[0m")
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        read_frame(0)  # prior pane collapsed on resize; visible fallback is Library
        # A resize causes re-layout and a full frame with the new bottom row.
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 12, 45, 0, 0))
        read_until(b"\x1b[12;1H")
        os.write(master, b"q")
        cleanup = read_until(b"\x1b[?1049l")
        assert b"\x1b[<u" in cleanup
        assert process.wait(timeout=5) == 0
        after = termios.tcgetattr(slave)
        # macOS may set PENDIN when returning to canonical input; it is pending
        # input bookkeeping, not a raw-mode setting controlled by the program.
        pending = getattr(termios, "PENDIN", 0)
        before[3] &= ~pending
        after[3] &= ~pending
        assert after == before, f"Terminal settings were not restored: before={before!r}, after={after!r}"
        print("PASS: Open session dialog, path editing, directory browsing, modal focus, submenus, resize, terminal restoration")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)
        os.close(master)
        os.close(slave)


if __name__ == "__main__":
    main()
