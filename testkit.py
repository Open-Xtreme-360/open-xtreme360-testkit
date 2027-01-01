#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tries Xtreme360 on a real console, with free games only, and says whether it's fast enough.

The limits are those of docs/performance.md, in the launcher's repository.
"""
import argparse
import ftplib
import getpass
import hashlib
import io
import json
import os
import re
import signal
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAUNCHER = "/Hdd1/Xtreme360"
OPENINGS = 3  # one alone may be lucky
FIRST_REPORT_SECONDS = 9
TEST_FRAMES = 1800  # half a minute of each game
LOG_LINE = re.compile(r"frames: CPU ([\d.]+) ms .*?GPU ([\d.]+) ms .*?(\d+) late in (\d+), (\d+) MB")
PLAY_LINE = re.compile(r"player: (\d+) frames, ([\d.]+) ms each, ([\d.]+) the longest, (\d+) over 16 ms, (\d+) late on the screen, (\d+) gaps")
READY_LINE = re.compile(r"start: ready to draw after (\d+) ms")
RIGHT, LEFT, DOWN, UP, RB = "0008", "0004", "0002", "0001", "0200"

LIMITS = {"ready_ms": 200, "opening_late": 5, "cpu_ms": 1.5, "gpu_ms": 5.0, "late": 0, "memory_mb": 70, "game_ms": 13.0, "game_late_share": 0.03, "game_gaps": 3}


class Report:
    def __init__(self):
        self.failed = 0

    def check(self, what, value, limit, unit=""):
        good = value <= limit
        self.failed += not good
        print(f"  {'ok  ' if good else 'SLOW'}  {what}: {value:g}{unit} (up to {limit:g}{unit})", flush=True)

    def fail(self, what):
        self.failed += 1
        print(f"  FAIL  {what}", flush=True)


class Console:
    """The launcher's own FTP server. It's gone while a game is open."""

    def __init__(self, address, user, password):
        self.address, self.user, self.password = address, user, password

    def connect(self):
        ftp = ftplib.FTP(self.address, self.user, self.password, timeout=15, encoding="latin-1")
        if "Xtreme360" not in ftp.getwelcome():
            sys.exit("That isn't Xtreme360's FTP server.")
        return ftp

    def read(self, path):
        data = io.BytesIO()
        with self.connect() as ftp:
            ftp.retrbinary("RETR " + path, data.write)
        return data.getvalue()

    def write(self, path, data):
        with self.connect() as ftp:
            folder = ""
            for part in path.strip("/").split("/")[:-1]:
                folder += "/" + part
                try:
                    ftp.mkd(folder)
                except ftplib.error_perm:
                    pass  # it's there
            ftp.storbinary("STOR " + path, io.BytesIO(data))

    def size(self, path):
        with self.connect() as ftp:
            try:
                ftp.voidcmd("TYPE I")
                return ftp.size(path)
            except ftplib.error_perm:
                return None

    def delete(self, path):
        with self.connect() as ftp:
            try:
                ftp.delete(path)
            except ftplib.error_perm:
                pass

    def site(self, command):
        """Only in test builds of the launcher (DEV=ON tools/build.sh)."""
        ftp = self.connect()
        try:
            ftp.sendcmd("SITE " + command)
        except ftplib.error_perm as error:
            sys.exit(f"{error}: this needs a test build of the launcher, made with DEV=ON tools/build.sh")
        except (OSError, EOFError):
            pass  # it left to open the game
        finally:
            ftp.close()

    def wait(self, seconds):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            try:
                self.connect().close()
                return True
            except (OSError, EOFError, ftplib.Error):
                time.sleep(2)
        return False


def games():
    return json.loads((HERE / "games.json").read_text("utf-8"))


def get(folder):
    """Downloads what's missing, straight from each author, and checks it."""
    for game in games():
        path = folder / game["path"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != game["sha256"]:
            print(f"Downloading {game['name']} ({game['license']})", flush=True)
            with urllib.request.urlopen(game["url"], timeout=60) as answer:
                data = answer.read()
            if hashlib.sha256(data).hexdigest() != game["sha256"]:
                sys.exit(f"{game['url']} isn't the file it was")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        if "open" in game:
            (folder / game["open"]).write_text(game["text"], "utf-8")


def send(console, folder):
    for path in sorted(path for path in folder.rglob("*") if path.is_file()):
        there = "/Hdd1/" + path.relative_to(folder).as_posix()
        if console.size(there) != path.stat().st_size:
            print(f"Sending {path.name}", flush=True)
            console.write(there, path.read_bytes())


def read_log(console):
    log = console.read(LAUNCHER + "/default.log").decode("latin-1")
    ready = READY_LINE.search(log)
    return ready and int(ready[1]), [list(map(float, found)) for found in LOG_LINE.findall(log)]


def try_launcher(console, report):
    print("Launcher", flush=True)
    openings = []
    for _ in range(OPENINGS):
        console.site("RESTART")
        time.sleep(5)
        if not console.wait(60):
            return report.fail("it didn't come back")
        time.sleep(FIRST_REPORT_SECONDS)
        openings.append(read_log(console))
    if not all(ready and reports for ready, reports in openings):
        return report.fail("its log has no frame times: is it a test build?")
    report.check("ready to draw, the slowest", max(ready for ready, _ in openings), LIMITS["ready_ms"], " ms")
    report.check("late frames while it opens, the most", max(reports[0][2] for _, reports in openings), LIMITS["opening_late"])
    # Through the tabs, and up and down in each, for as long as two reports take.
    for _ in range(9):
        console.site("PRESS " + " ".join([DOWN, RIGHT, DOWN, LEFT, UP, UP, RB]))
        time.sleep(1.5)
    time.sleep(6)
    later = read_log(console)[1][1:]  # the first one has the opening in it
    if len(later) < 2:
        return report.fail("its log stopped")
    report.check("CPU in each frame", max(one[0] for one in later), LIMITS["cpu_ms"], " ms")
    report.check("GPU in each frame", max(one[1] for one in later), LIMITS["gpu_ms"], " ms")
    report.check("late frames", sum(one[2] for one in later), LIMITS["late"])
    report.check("memory in use", max(one[4] for one in later), LIMITS["memory_mb"], " MB")


def try_games(console, report, wanted):
    folder = LAUNCHER + "/plugins/emulators"
    try:
        plugin = json.loads(console.read(folder + "/plugin.json"))
    except ftplib.error_perm:
        return report.fail("the emulators plug-in isn't installed")
    players = {"." + extension: system["program"] for system in plugin["systems"] for extension in system["extensions"]}
    # A test build of the players plays alone for this many frames, and goes back.
    console.write(folder + "/test.txt", str(TEST_FRAMES).encode())
    try:
        for game in games():
            path = game.get("open", game["path"])
            system = path.split("/")[1]
            if wanted and not any(one.lower() == system.lower() or one.lower() in game["name"].lower() for one in wanted):
                continue
            print(game["name"], flush=True)
            log = f"{folder}/{Path(players[Path(path).suffix]).stem}.log"
            console.delete(log)
            console.site("PLAY " + Path(path).name)
            time.sleep(TEST_FRAMES / 60)
            if not console.wait(90):
                sys.exit("  FAIL  the console didn't come back: look at the TV")
            try:
                found = PLAY_LINE.search(console.read(log).decode("latin-1"))
            except ftplib.error_perm:
                found = None
            if not found:
                report.fail("it left no frame times: are the players test builds?")
                continue
            frames, each, _, _, late, gaps = map(float, found.groups())
            report.check("each frame", each, LIMITS["game_ms"], " ms")
            report.check("late frames", round(late / max(frames, 1) * 100, 1), LIMITS["game_late_share"] * 100, "%")
            report.check("gaps in the sound", gaps, LIMITS["game_gaps"])
    finally:
        console.delete(folder + "/test.txt")


def main():
    parser = argparse.ArgumentParser(description="Tries Xtreme360 on a real console, with free games only.")
    parser.add_argument("what", choices=["get", "send", "launcher", "games", "all"])
    parser.add_argument("console", nargs="?", help="its address, in Settings, Network and FTP")
    parser.add_argument("--only", action="append", default=[], metavar="GAME", help="a system, or part of a game's name")
    parser.add_argument("--user", default="xtreme")
    options = parser.parse_args()
    folder = HERE / "games"
    get(folder)
    if options.what == "get":
        return
    if not options.console:
        parser.error("which console?")
    console = Console(options.console, options.user, os.environ.get("XTREME360_PASSWORD") or getpass.getpass("FTP password: "))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("Stopped"))  # so that the console is left as it was
    report = Report()
    if options.what in ("send", "games", "all"):
        send(console, folder)
    if options.what in ("launcher", "all"):
        try_launcher(console, report)
    if options.what in ("games", "all"):
        try_games(console, report, options.only)
    if report.failed:
        sys.exit(f"{report.failed} over the limits")
    if options.what != "send":
        print("All within the limits")


if __name__ == "__main__":
    main()
