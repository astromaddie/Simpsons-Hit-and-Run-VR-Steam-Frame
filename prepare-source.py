#!/usr/bin/env python3
"""Create a separate source checkout at the upstream revision used for this release."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
UPSTREAM = "kote2345/The-Simpsons-Hit-and-Run-VR"
BASE = "700dd629458b8a19fc06ccd8f951b8d3af112054"


def apply_changes(folder):
    changes = json.loads((HERE / "changes.json").read_text())
    for path, entry in changes.items():
        dest = folder / path
        if not dest.resolve().is_relative_to(folder) or dest.is_symlink():
            sys.exit(f"Unsafe path {path}")
        orig = dest.read_bytes() if dest.exists() else b""
        if hashlib.sha256(orig).hexdigest() != entry["before"]:
            sys.exit(f"Unexpected upstream file {path}")
        lines = orig.splitlines(keepends=True)
        for start, end, text in reversed(entry["edits"]):
            lines[start:end] = [text.encode()]
        result = b"".join(lines)
        if hashlib.sha256(result).hexdigest() != entry["after"]:
            sys.exit(f"Could not reproduce {path}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(result)
        if entry["script"]:
            dest.chmod(0o755)


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 prepare-source.py NEW_DIRECTORY")
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir()
    def git(*args):
        subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=folder, check=True)
    git("init", "-q")
    git("fetch", "--no-tags", "--depth=1", "https://github.com/" + UPSTREAM + ".git", BASE)
    git("checkout", "--detach", BASE)
    apply_changes(folder)
    print("Prepared", folder)


if __name__ == "__main__":
    main()
