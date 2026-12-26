"""Makes the play button work everywhere, with three small files in the folder of every island.

When VS Code has this whole folder open, its settings let the button start play.py. With another folder
open, or in another program, python runs island.py by itself. Then it can't find grape, because that one is
next to play.py and not next to the island. So there's a small grape.py in every island's folder, and a
small vine.py and minigame.py too, and all they do is start play.py. The python that comes with the
download only looks in its own folder, so they're in there as well.

play.py puts them there, Git doesn't see them, and they aren't part of the island.
"""
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ("grape.py", "vine.py", "minigame.py")
FIRST = '"""This one only makes the play button work, so there\'s nothing in here for you to change.'
HELPER = FIRST + '''

The words for your island are in the big one, and that's next to play.py.
"""
import importlib.util
import os
import subprocess
import sys

name = os.path.basename(__file__)
top = os.path.dirname(os.path.abspath(__file__))
while not os.path.isfile(os.path.join(top, "play.py")):
    if os.path.dirname(top) == top:
        sys.exit("Your island isn't in the big folder with play.py any more, so nothing can start it. Put its folder back where it was.")
    top = os.path.dirname(top)

run = os.path.abspath(getattr(sys.modules["__main__"], "__file__", None) or "")
if os.path.isfile(os.path.join(os.path.dirname(run), "island.json")):
    # somebody pressed play on a file of an island
    try:
        sys.exit(subprocess.call([sys.executable, os.path.join(top, "play.py"), "--button", "--file", run], cwd=top))
    except KeyboardInterrupt:
        sys.exit(0)

# somebody else is asking, so they get the big one
real = importlib.util.spec_from_file_location(__name__, os.path.join(top, name))
sys.modules[__name__] = importlib.util.module_from_spec(real)
real.loader.exec_module(sys.modules[__name__])
'''


def is_one(path):
    """If a file is one of these, and not something that somebody wrote."""
    if os.path.basename(path) not in NAMES:
        return False
    try:
        with open(path, encoding="utf-8") as f:
            return f.readline().rstrip("\n") == FIRST
    except (OSError, UnicodeDecodeError):
        return False


def put(folder):
    """Puts the three of them in a folder. A file with the same name that somebody wrote stays the way it is."""
    for name in NAMES if os.path.isdir(folder) else ():
        path = os.path.join(folder, name)
        try:
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    now = f.read()
                if now == HELPER or not is_one(path):
                    continue
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(HELPER)
        except (OSError, UnicodeDecodeError):
            pass  # nobody can write in there, and with this folder open the button works anyway
