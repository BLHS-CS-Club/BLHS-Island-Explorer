"""Puts this folder in one zip for a computer without Git, with a Python of its own in it.

    python tools/make_download.py python-embed.zip cs-club-islands.zip

GitHub runs this after every change to main, see .github/workflows/download.yml. It takes what's
committed, and it writes down what every file was like, so play.py can tell later which ones somebody changed.
"""
import datetime
import json
import os
import subprocess
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from tools import github  # noqa: E402  (needs the path line above)

WHAT = ("play.py", "play.cmd", "grape.py", "vine.py", "minigame.py", "pictures.json", "places.json", "this-year.json", "README.md",
        "first", "template", "practice", "games", "examples", "islands", "tools", "tests", "docs", ".vscode")


def make(python, out, repo=REPO, what=WHAT):
    """`python` is the zip from python.org that runs out of a folder, and play.cmd uses it when it's there."""
    subprocess.run(["git", "archive", "--format=zip", "-o", os.path.abspath(out), "HEAD", *what], cwd=repo, check=True)
    with zipfile.ZipFile(out, "a", zipfile.ZIP_DEFLATED) as z, zipfile.ZipFile(python) as brought:
        files = {f: github.sha(z.read(f)) for f in z.namelist() if not f.endswith("/")}
        for f in brought.namelist():
            z.writestr("python/" + f, brought.read(f))
        z.writestr(github.CAME, json.dumps({"made": datetime.date.today().isoformat(), "files": files}, indent=1))


if __name__ == "__main__":
    make(*sys.argv[1:3])
