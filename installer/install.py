#!/usr/bin/env python3
"""Install the Frame release from an extracted ZIP. All user data stays outside the program."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from steam import register, stopped

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
STEAM = HOME / ".local/share/Steam"
TARGET = HOME / "Games" / "SimpsonsHitRunVR"
TITLE = "The Simpsons Hit & Run VR"
RUNTIME = "SteamLinuxRuntime_4-arm64"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify():
    found = set()
    for line in (ROOT / "files.sha256").read_text().splitlines():
        sha, name = line.split("  ", 1)
        path = ROOT / name
        require(path.resolve().is_relative_to(ROOT) and path.is_file() and not path.is_symlink()
                and digest(path) == sha, f"Damaged or missing file: {name}")
        found.add(name)
    payload = ROOT / "package"
    for path in payload.rglob("*"):
        require(not path.is_symlink() and (path.is_dir() or str(path.relative_to(ROOT)) in found),
                f"Unexpected file in package: {path}")


def prepare(args, stage):
    from zipfile import ZipFile
    require(args.apk and args.apk.is_file(), "Supply --apk pointing to your built Frame APK.")
    with ZipFile(args.apk) as apk:
        manifest = apk.read("AndroidManifest.xml")
        package = "com.simpsonsHitAndRun.vr.frame"
        require(any(package.encode(codec) in manifest for codec in ("utf-8", "utf-16le"))
                and "lib/arm64-v8a/libmain.so" in apk.namelist() and apk.testzip() is None,
                "The APK must be the ARM64 Steam Frame build.")
    data = HOME / "Documents/SimpsonsHitRun"
    if args.data:
        src = args.data.resolve()
        require(src.is_dir() and not data.exists(), f"Use an installed game folder and back up {data} first.")
        require(not data.resolve().is_relative_to(src), "Pick the installed game folder.")
        data.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=data.parent) as tmp:
            dest = Path(tmp) / "data"
            dest.mkdir()
            for entry in src.iterdir():
                if entry.name.lower() not in ("art", "movies", "scripts", "sound") and entry.suffix.lower() != ".rcf":
                    continue
                for p in [entry, *entry.rglob("*")]:
                    require(not p.is_symlink(), f"Link found: {p}")
                    path = dest / str(p.relative_to(src)).lower()
                    if p.is_dir():
                        path.mkdir(parents=True, exist_ok=True)
                    else:
                        require(not path.exists(), f"Case collision: {p}")
                        shutil.copyfile(p, path)
            check_data(dest)
            dest.rename(data)
    check_data(data)
    shutil.copyfile(args.apk, stage / "SimpsonsHitRunVR.apk")
    return [(TITLE, "SimpsonsHitRunVR.apk", "lepton")]


def check_data(data):
    require(all((data / name).is_dir() and any((data / name).iterdir())
                for name in ("art", "movies", "scripts", "sound")) and any(data.glob("*.rcf")),
            f"Missing PC game data in {data}. Pass --data on the first install.")


def install(args):
    verify()
    if args.check:
        print("Verified installer files for", TITLE)
        return
    require(platform.system() == "Linux" and platform.machine() == "aarch64",
            "Run this in a terminal on Steam Frame.")
    if not args.no_shortcut:
        stopped()
    require(subprocess.run(["pgrep", "-f", "[r]eaper SteamLaunch"], stdout=subprocess.DEVNULL).returncode == 1,
            "Close running games first.")
    require(not TARGET.is_symlink(), f"Refusing to replace a link at {TARGET}")
    marker = TARGET / ".frame-install"
    if TARGET.exists():
        require(marker.is_file() and marker.read_text() == TITLE,
                f"Back up the existing folder {TARGET} before installing.")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TARGET.parent) as work:
        stage = Path(work) / "install"
        stage.mkdir()
        if (ROOT / "package").is_dir():
            shutil.copytree(ROOT / "package", stage, dirs_exist_ok=True)
        entries = prepare(args, stage)
        (stage / ".frame-install").write_text(TITLE)
        for _, path, _ in entries:
            (stage / path).chmod(0o755)
        previous = TARGET.with_name(TARGET.name + ".previous-" + str(time.time_ns()))
        if TARGET.exists():
            TARGET.rename(previous)
        try:
            stage.rename(TARGET)
            if not args.no_shortcut:
                register([(name, TARGET / path, tool) for name, path, tool in entries], STEAM)
        except BaseException:
            if TARGET.exists():
                TARGET.rename(stage)
            if previous.exists():
                previous.rename(TARGET)
            raise
        if previous.exists():
            print("Previous version saved in", previous)
    for name, path, tool in entries:
        print(name, TARGET / path, tool, sep="  ")
    print("Start Steam and open the game from your library." if not args.no_shortcut else
          "Add the paths above as non-Steam games, enable VR and select the indicated compatibility tool.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the download without installing")
    parser.add_argument("--no-shortcut", action="store_true", help="leave Steam files alone")
    parser.add_argument("--apk", type=Path, help="locally built Frame APK")
    parser.add_argument("--data", type=Path, help="installed Windows game directory")
    try:
        install(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
