"""Puts this folder in one zip for a computer without Git, with a Python of its own in it.

    python tools/make_download.py python-embed.zip cs-club-islands.zip

GitHub runs this in the repo of the first island, see tools/first_island/download.yml. It takes what's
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

from tools import button, github  # noqa: E402  (needs the path line above)

WHAT = ("play.py", "play.cmd", "grape.py", "vine.py", "minigame.py", "pictures.json", "places.json", "this-year.json", "README.md",
        "first", "tasks", "template", "games", "examples", "islands", "tools", "tests", "docs", ".vscode")


SETTINGS = ".vscode/settings.json"
# the play button in VS Code takes the python that's in the folder then, and not one that isn't there
USES_IT = '{\n  "python.defaultInterpreterPath": "${workspaceFolder}/python/python.exe",\n'


def make(python, out, repo=REPO, what=WHAT):
    """`python` is the zip from python.org that runs out of a folder, and play.cmd uses it when it's there. What comes back is the commit it's made of."""
    def git(*words):
        return subprocess.run(["git", *words], cwd=repo, check=True, capture_output=True).stdout
    what = [w for w in what if os.path.exists(os.path.join(repo, w))]
    git("archive", "--format=zip", "-o", os.path.abspath(out), "HEAD", *what, ":(exclude)" + SETTINGS)
    commit = git("rev-parse", "HEAD").decode().strip()
    with zipfile.ZipFile(out, "a", zipfile.ZIP_DEFLATED) as z, zipfile.ZipFile(python) as brought:
        if ".vscode" in what:
            settings = git("show", "HEAD:" + SETTINGS).decode("utf-8")
            assert settings.startswith("{\n"), "the settings of VS Code start in another way now"
            z.writestr(SETTINGS, USES_IT + settings[2:])
        files = {f: github.sha(z.read(f)) for f in z.namelist() if not f.endswith("/")}
        islands = [f[:-len("island.json")] for f in files if f.endswith("/island.json")]
        # these are in no list, because play.py puts them there too
        for folder in ["python/"] + islands:
            for name in button.NAMES:
                z.writestr(folder + name, button.HELPER)
        for f in brought.namelist():
            z.writestr("python/" + f, brought.read(f))
        # last, so a folder without it only came halfway
        z.writestr(github.CAME, json.dumps({"made": datetime.date.today().isoformat(), "commit": commit, "files": files}, indent=1))
    return commit


if __name__ == "__main__":
    made = make(*sys.argv[1:3])
    # play.py reads this one to know if there's anything new, because it's a lot smaller than the zip
    with open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), os.path.basename(github.NEWEST)), "w", encoding="utf-8") as newest:
        newest.write(made)
