"""Use the GitHub revisions and SHA-256 NAR digests already pinned in flake.lock."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "flake.lock").read_text())["nodes"]


def tree_hash(root):
    # Canonical NAR subset for these two trees (regular files and directories).
    digest = hashlib.sha256()

    def emit(value):
        data = os.fsencode(value) if isinstance(value, str) else value
        digest.update(struct.pack("<Q", len(data)) + data + bytes(-len(data) % 8))

    def visit(path):
        emit("(")
        emit("type")
        if path.is_symlink():
            raise SystemExit("Unexpected source symlink")
        if path.is_dir():
            emit("directory")
            for child in sorted(path.iterdir(), key=lambda p: os.fsencode(p.name)):
                for value in ("entry", "(", "name", child.name, "node"):
                    emit(value)
                visit(child)
                emit(")")
        elif path.is_file():
            emit("regular")
            if path.stat().st_mode & 0o100:
                emit("executable")
                emit("")
            emit("contents")
            emit(path.read_bytes())
        else:
            raise SystemExit("Unexpected source type")
        emit(")")

    emit("nix-archive-1")
    visit(root)
    return "sha256-" + base64.b64encode(digest.digest()).decode()


def source(name, directory, fetch):
    pin = LOCK[name]["locked"]
    if fetch and not directory.exists():
        directory.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory.parent) as temp:
            url = "https://codeload.github.com/{owner}/{repo}/tar.gz/{rev}".format(**pin)
            with urllib.request.urlopen(url, timeout=90) as response, tarfile.open(
                    fileobj=response, mode="r|gz") as archive:
                for item in archive:
                    if not (item.isfile() or item.isdir()):
                        raise SystemExit("Unexpected archive entry")
                    archive.extract(item, temp, filter="data")
            tree, = Path(temp).iterdir()
            source(name, tree, False)
            tree.rename(directory)
    if not directory.is_dir() or tree_hash(directory) != pin["narHash"]:
        raise SystemExit(f"Missing or modified {name} tree for {pin['rev']}")


def linux(version, archive, fetch):
    pins = {f: h for h, f in (line.split() for line in
            (ROOT / "portable/linux.sha256").read_text().splitlines())}
    name = f"linux-{version}.tar.xz"
    if name not in pins:
        raise SystemExit(f"No pinned kernel source for {version}")
    if fetch and not archive.exists():
        archive.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://cdn.kernel.org/pub/linux/kernel/v{version.split('.')[0]}.x/{name}"
        with tempfile.TemporaryDirectory(dir=archive.parent) as temp:
            part = Path(temp) / name
            with urllib.request.urlopen(url, timeout=120) as response, part.open("wb") as file:
                shutil.copyfileobj(response, file)
            linux(version, part, False)
            part.rename(archive)
    if not archive.is_file():
        raise SystemExit(f"Missing {name}, run make fetch first")
    with archive.open("rb") as file:
        digest = hashlib.sha256()
        for block in iter(lambda: file.read(1048576), b""):
            digest.update(block)
    if digest.hexdigest() != pins[name]:
        raise SystemExit(f"SHA256 mismatch for {name}")


if __name__ == "__main__":
    action, name, path = sys.argv[1:]
    if name in ("audio-src", "touchbar-src"):
        source(name, Path(path), action == "fetch")
    else:
        linux(name, Path(path), action == "fetch")
