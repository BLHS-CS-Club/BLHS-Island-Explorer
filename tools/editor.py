"""Opens this folder in VS Code, for somebody who started the game without it."""
import os
import shutil
import subprocess

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# where it is when it isn't in the list of programs Windows knows by name
PLACES = (r"%LOCALAPPDATA%\Programs\Microsoft VS Code\bin\code.cmd", r"%ProgramFiles%\Microsoft VS Code\bin\code.cmd",
          "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code")


def where():
    """The program that opens VS Code, or None when it isn't on this computer."""
    return shutil.which("code") or next((at for at in map(os.path.expandvars, PLACES) if os.path.isfile(at)), None)


def show(*files):
    """Opens the folder and these files in it, the last one in front. False when there's no VS Code."""
    code = where()
    if not code:
        return False
    try:
        return subprocess.run([code, REPO] + [os.path.join(REPO, *f.split("/")) for f in files],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
