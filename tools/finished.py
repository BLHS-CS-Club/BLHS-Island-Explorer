"""The finished lighthouse. Its code is locked, so nobody reads the answers by accident.

    python tools/finished.py lock <folder>     packs every .py in that folder into template/lighthouse/finished.bin
"""
import functools
import json
import os
import shutil
import sys
import zlib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(REPO, "template", "lighthouse")
LOCKED = os.path.join(TEMPLATE, "finished.bin")
# it gets unpacked in here, and Git and VS Code leave that folder out
PLAYED = os.path.join(REPO, "tools", "__pycache__", "lighthouse")
KEY = b"bring the ships home"


def turn(data):
    return bytes(b ^ KEY[n % len(KEY)] for n, b in enumerate(data))


@functools.lru_cache(None)
def files():
    """Everything that's locked, as {name: what's in it}. A / in a name is a folder."""
    with open(LOCKED, "rb") as f:
        return json.loads(zlib.decompress(turn(f.read())).decode("utf-8"))


def put(path, data):
    """Writes a file when it isn't the same already, because two programs can do this at once."""
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return
    except OSError:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


@functools.lru_cache(None)
def folder():
    """The finished lighthouse as a whole island, for play.py and the tests."""
    for home, folders, names in os.walk(TEMPLATE):
        folders[:] = [name for name in folders if name != "__pycache__"]
        for name in names:
            if not name.endswith((".py", ".bin")):
                with open(os.path.join(home, name), "rb") as f:
                    put(os.path.join(PLAYED, os.path.relpath(os.path.join(home, name), TEMPLATE)), f.read())
    for name in ("island.py", "lighthouse.py"):
        put(os.path.join(PLAYED, name), files()[name].encode("utf-8"))
    return PLAYED


def lock(at):
    """Packs all the code in a folder and in the folders in it."""
    out = {}
    for home, folders, names in os.walk(at):
        folders[:] = sorted(name for name in folders if name not in ("__pycache__", ".git"))
        for name in sorted(names):
            if name.endswith(".py"):
                with open(os.path.join(home, name), encoding="utf-8") as f:
                    out[os.path.relpath(os.path.join(home, name), at).replace(os.sep, "/")] = f.read()
    with open(LOCKED, "wb") as f:
        f.write(turn(zlib.compress(json.dumps(out).encode("utf-8"), 9)))
    shutil.rmtree(PLAYED, True)
    return out


if __name__ == "__main__":
    if sys.argv[1:2] != ["lock"] or len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print("locked: %s" % ", ".join(lock(sys.argv[2])))
