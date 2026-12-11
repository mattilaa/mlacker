"""The Space Debris example: one pattern per ProTracker position and channel."""
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "examples/space_debris.mlaproj"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


beast = load("align_beast", ROOT / "scripts/align_beast_projects.py")
convert = load("convert_protracker_mod", ROOT / "scripts/convert_protracker_mod.py")
# Rows of each of the module's 42 positions: three D00 breaks after 32 rows, one
# after 8, a speed-15 ending on position 8 and its first row on position 9, held
# 3 frames to fill whole matrix rows.
POSITION_ROWS = [64] * 7 + [76, 34] + [64] * 2 + [32] + [64] * 2 + [32] + [64] * 16 + [8] + [64] * 10


class SpaceDebrisProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = beast.Project(PROJECT / "Project.mlack")

    def extension(self, tag):
        index = next(i for i, item in enumerate(self.project.extensions) if item[1] == tag)
        return [item[1] for item in self.project.extensions[index + 1:]]

    def test_positions_become_four_channel_patterns_on_the_beat_grid(self):
        project = self.project
        self.assertEqual(project.view[:3], [125, 4, 4])
        self.assertEqual(len(project.patterns), 4 * len(POSITION_ROWS))
        self.assertEqual(self.extension("MATRIX_GRID")[0], convert.GRID)
        lanes = [[0] * len(project.song) for _ in range(4)]
        row = 0
        for position, rows in enumerate(POSITION_ROWS):
            for channel in range(4):
                pattern = project.patterns[position * 4 + channel]
                self.assertEqual(pattern["id"], position * 4 + channel + 1)
                self.assertTrue(pattern["name"].startswith(f"Paula {channel + 1} {'LRRL'[channel]} pos {position + 1:02} "))
                self.assertEqual(pattern["tracks"][0][0][6], channel + 1)
                self.assertEqual(pattern["tracks"][0][0][7:9], [1, 2])  # one note line; ID and SYSEX
                # The ProTracker text is on a track without an instrument: an
                # instrument track would send it as a note, ending register mode.
                self.assertEqual(len(pattern["tracks"]), 2)
                self.assertEqual(pattern["tracks"][1][0][5:9], [1, 0, 1, 1])
                self.assertEqual(len(pattern["rows"]), rows)
                lanes[channel][row // convert.GRID] = pattern["id"]
            row += rows
        self.assertEqual(row, len(project.song) * convert.GRID)
        self.assertEqual(project.song, lanes[0])
        matrix = self.extension("SONG_MATRIX")
        self.assertEqual(matrix[0], 3)
        for lane in range(1, 4):
            start = 1 + (lane - 1) * (len(project.song) + 1)
            self.assertEqual(matrix[start], len(project.song))
            self.assertEqual(matrix[start + 1:start + 1 + len(project.song)], lanes[lane])

    def test_rows_carry_register_packets_and_protracker_cells(self):
        notes = texts = 0
        for pattern in self.project.patterns:
            channel = pattern["tracks"][0][0][6] - 1
            for index, row in enumerate(pattern["rows"]):
                self.assertEqual(row[0], f"{index + 1:03}")
                self.assertEqual(row[1:6] + row[7:11], ["", "", "", "", "7D", "", "", "", ""])
                self.assertEqual(len(row), 12)
                self.assertLessEqual(len(bytes.fromhex(row[6])), 80)
                found, micros, snapshot, frames = convert.decode_packet(row[6])
                self.assertEqual((found, micros), (channel, 20_000))
                self.assertEqual(len(frames), 7 if pattern is self.project.patterns[-4 + channel] and
                                 index == len(pattern["rows"]) - 1 else 6)
                if index == 0 and snapshot is None:
                    # A pattern without a cold-start snapshot restarts its voice in full.
                    self.assertEqual(frames[0][:1], b"\x06")
                    self.assertIn(b"\x05", frames[0])
                for frame in frames:
                    ops = []
                    at = 0
                    while at < len(frame):
                        ops.append(frame[at])
                        at += convert.op_size(frame[at])
                    notes += ops.count(5)
                self.assertLessEqual(len(row[11].encode()), 240)
                texts += row[11] != ""
        self.assertEqual(notes, 4229)
        self.assertEqual(self.project.patterns[0]["rows"][0][11], "F-2 05 A10")
        self.assertGreater(texts, 0)

    def test_samples_and_chip_memory_are_project_audio(self):
        self.assertEqual(len(self.project.samples), 18)
        chip = self.project.samples[0]
        self.assertEqual(chip[0], "Audio/Space Debris chip memory.wav")
        self.assertEqual(self.extension("SAMPLER_PADS")[:13], [4, 1, 0, 0, 2, 0, 0, 3, 0, 0, 4, 0, 0])
        total = 0
        for path, channels, rate, frames, _ in self.project.samples:
            data = (PROJECT / path).read_bytes()
            self.assertEqual(data[:4] + data[8:16], b"RIFFWAVEfmt ")
            self.assertEqual(struct.unpack("<HHI", data[20:28]), (3, channels, rate))
            self.assertEqual(struct.unpack("<I", data[40:44])[0], frames * 4)
            if path != chip[0]:
                total += frames + frames % 2
        self.assertEqual(chip[3], total)
        self.assertIn("Captain", self.project.extensions[-1][1])


if __name__ == "__main__":
    unittest.main()
