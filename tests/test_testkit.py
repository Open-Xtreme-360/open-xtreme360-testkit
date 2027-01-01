# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import testkit


class Launcher:
    """Answers as the console would, with this log."""

    def __init__(self, log):
        self.log = log

    def site(self, command):
        pass

    def wait(self, seconds):
        return True

    def read(self, path):
        return self.log.encode()


class TestkitTest(unittest.TestCase):
    def setUp(self):
        self.sleep, testkit.time.sleep = testkit.time.sleep, lambda seconds: None

    def tearDown(self):
        testkit.time.sleep = self.sleep

    def failures(self, *frames):
        line = "9 frames: CPU {} ms (worst 9.00), GPU 2.25 ms (worst 2.47), {} late in 600, {} MB in use\n"
        report = testkit.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            testkit.try_launcher(Launcher("3 start: ready to draw after 92 ms\n" + "".join(line.format(*one) for one in frames)), report)
        return report.failed

    def test_launcher(self):
        opening, good = ("1.05", 5, 64), ("0.55", 0, 65)
        self.assertEqual(self.failures(opening, good, good), 0)
        self.assertEqual(self.failures(opening, good, ("2.50", 1, 300)), 3)
        self.assertEqual(self.failures(opening), 1)
        self.assertEqual(self.failures(("1.05", 36, 64), good, good), 1)

    def test_player(self):
        line = "player: 1801 frames, 1.13 ms each, 4.20 the longest, 0 over 16 ms, 1 late on the screen, 2 gaps in the sound"
        self.assertEqual(testkit.PLAY_LINE.search(line).groups(), ("1801", "1.13", "4.20", "0", "1", "2"))

    def test_games(self):
        for game in testkit.games():
            self.assertTrue(game["url"].startswith("https://") and game["license"], game["name"])
            self.assertRegex(game["sha256"], re.compile("^[0-9a-f]{64}$"))
            self.assertRegex(game["path"], re.compile("^(Games|Roms)/[ -~]+$"))


if __name__ == "__main__":
    unittest.main()
