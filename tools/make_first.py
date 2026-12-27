"""Makes the small folder where everybody builds their first island out of this one.

    python tools/make_first.py ../First-Island

That folder has its own place on GitHub, https://github.com/BLHS-CS-Club/First-Island, and nobody changes it there.
So when something about the lighthouse, the examples or the tools is different, change it here, run this and push both.
"""
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tools import steps  # noqa: E402  (needs the path line above)

EXTRA = "tools/first_island/"
# the islands somebody can look into, and these four have the code that's the easiest to read
ISLANDS = ("atc", "spanish", "robotics", "band")
FILES = re.compile(r"play\.(py|cmd)|(grape|vine|minigame)\.py|(pictures|places|this-year)\.json|\.gitignore|"
                   r"examples/.+|template/lighthouse/.+|islands/(%s)/.+|docs/(VOCABULARY\.md|(lighthouse[a-z-]*|pictures)\.png)|"
                   r"tests/(__init__|pump|test_first_steps)\.py|"
                   r"tools/(?!first_island/|make_first|sync|vocabulary).+|\.vscode/(extensions|launch|tasks)\.json" % "|".join(ISLANDS))
# what's different there, as {where it goes: where it is here}
OTHERS = {"tools/home.json": "home.json", "tools/start.cmd": "start.cmd", ".vscode/settings.json": "settings.json",
          ".github/workflows/download.yml": "download.yml", ".github/workflows/lighthouse.yml": "check.yml"}
LINES = "* text=auto eol=lf\n*.cmd text eol=crlf\n*.png binary\n*.webp binary\n"
GAMES = "https://github.com/BLHS-CS-Club/BLHS-Island-Explorer"
START = "https://github.com/BLHS-CS-Club/First-Island/releases/download/download/start.cmd"

HOW_YOU_START = """## How you start

1. Download [start.cmd](%(start)s) and open it. When your browser or Windows asks, press Keep and Run.
2. A black window gets everything, which takes about a minute, and then it asks for a nickname. Everybody can read it, so it doesn't have to be your name.
3. VS Code opens with your island in it. When it asks if you trust the authors, press Yes. Your browser opens two pages, and the one in front is the finished lighthouse, so play that one first. The other page is your island, and nobody is on it yet.
4. In VS Code the file `island.py` is open, and it's empty. Type in the lines from number 1 and save the file with Ctrl and S. Now there's a sailor on your island, and you can go and talk to him.

Leave the black window open, because the game runs in there. It also listens to you: type `list` and press Enter, and it says which of the eight things work. When you come back next week, open start.cmd again, and your island is the way you left it. The play button at the top right in VS Code starts the game too.

If Windows doesn't let you open the file, open VS Code, press Terminal and then New Terminal at the top, and paste this line in there:

```
curl.exe --ssl-revoke-best-effort -L -o "$env:TEMP\\start.cmd" %(start)s; & "$env:TEMP\\start.cmd"
```

Your island is only on the computer you're sitting at. In case you sit somewhere else next time, copy the folder with your nickname into your Google Drive before you leave. It's in `CS-Club`, `First-Island`, `first`, next to your Downloads and Documents. On the other computer you open start.cmd, take the same nickname, and put your two files back.

If you have your own computer with [Git](https://git-scm.com) and [Python](https://www.python.org/downloads/) on it, you can clone this repository in VS Code and type `.\\play` in the terminal.""" % {"start": START}

ALL_EIGHT = """## When all eight work

Show it to somebody who runs the club. They play your lighthouse and try your own rule, and after that you can make an island for the game. Those are in [BLHS-Island-Explorer](%s).

If there's Git on your computer, type `hand in`. Your lighthouse goes on GitHub then, on a branch of its own with your nickname.""" % GAMES


def here(at):
    with open(os.path.join(REPO, *at.split("/")), "rb") as f:
        return f.read()


def make(to):
    """Everything that belongs in there, and what was in there before is gone, except for .git."""
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, check=True, capture_output=True).stdout.decode("utf-8").split("\0")
    files = {f: here(f) for f in tracked if FILES.fullmatch(f)}
    files.update({at: here(EXTRA + name) for at, name in OTHERS.items()})
    files[".gitattributes"] = LINES.encode("utf-8")
    files["README.md"] = steps.page("", HOW_YOU_START, ALL_EIGHT).encode("utf-8")
    words = files["docs/VOCABULARY.md"].decode("utf-8")
    files["docs/VOCABULARY.md"] = words.replace("](../first/README.md)", "](../README.md)").replace("[first/README.md]", "[README.md]").replace("](../README.md#", "](%s#" % GAMES).encode("utf-8")
    # an empty folder isn't in Git, and everybody's lighthouse goes in here
    files["first/README.md"] = b"Your island gets a folder in here, and its name is your nickname.\n"
    os.makedirs(to, exist_ok=True)
    for name in os.listdir(to):
        if name != ".git":
            at = os.path.join(to, name)
            shutil.rmtree(at) if os.path.isdir(at) else os.remove(at)
    for at, what in files.items():
        path = os.path.join(to, *at.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(what.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n") if at.endswith(".cmd") else what)
    return files


if __name__ == "__main__":
    made = make(os.path.abspath(sys.argv[1]))
    print("%d files, %.1f MB" % (len(made), sum(map(len, made.values())) / 1e6))
