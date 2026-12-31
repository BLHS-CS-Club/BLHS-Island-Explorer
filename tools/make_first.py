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
EXTRA = "tools/first_island/"
# the islands somebody can look into, and these four have the code that's the easiest to read
ISLANDS = ("atc", "spanish", "robotics", "band")
FILES = re.compile(r"play\.(py|cmd)|(grape|vine|minigame)\.py|(pictures|places|this-year)\.json|\.gitignore|"
                   r"examples/.+|template/lighthouse/.+|islands/(%s)/.+|docs/(VOCABULARY\.md|tasks/.+|(lighthouse[a-z-]*|pictures)\.png)|"
                   r"tests/(__init__|pump)\.py|tools/(?!first_island/|make_first|sync|vocabulary|lazy|people|parts).+|\.vscode/(extensions|launch|tasks)\.json" % "|".join(ISLANDS))
# what's different there, as {where it goes: where it is here}
OTHERS = {"README.md": "README.md", "docs/SETUP.md": "SETUP.md", "tools/home.json": "home.json", "tools/start.cmd": "start.cmd", ".vscode/settings.json": "settings.json",
          ".github/workflows/download.yml": "download.yml", ".github/workflows/lighthouse.yml": "check.yml"}
GAMES = b"https://github.com/BLHS-CS-Club/BLHS-Island-Explorer/blob/main"
LINES = "* text=auto eol=lf\n*.cmd text eol=crlf\n*.png binary\n*.webp binary\n"

def here(at):
    with open(os.path.join(REPO, *at.split("/")), "rb") as f:
        return f.read()


def make(to):
    """Everything that belongs in there, and what was in there before is gone, except for .git."""
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, check=True, capture_output=True).stdout.decode("utf-8").split("\0")
    files = {f: here(f) for f in tracked if FILES.fullmatch(f)}
    files.update({at: here(EXTRA + name) for at, name in OTHERS.items()})
    files[".gitattributes"] = LINES.encode("utf-8")
    # the tasks are on top there, and one folder down here
    files.update({f[len("first/"):]: here(f).replace(b"](../../", b"](../") for f in tracked if f.startswith("first/tasks/")})
    files["docs/VOCABULARY.md"] = here("docs/VOCABULARY.md").replace(b"`games/` has nine whole games you can copy, and [Making a minigame](MINIGAMES.md) is about those.\n\n", b"").replace(b"](ISLAND-JSON.md", b"](%s/docs/ISLAND-JSON.md" % GAMES)
    # an empty folder isn't in Git, and everybody's lighthouse goes in here
    files["first/README.md"] = b"You don't have to make anything in here. When you open `start.cmd` and pick a nickname, it makes your folder with all the files in it.\n"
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
    to = os.path.abspath(sys.argv[1])
    made = make(to)
    print("%d files, %.1f MB" % (len(made), sum(map(len, made.values())) / 1e6))
    # the same thing GitHub looks at after a push, so nothing goes up that gets a red cross there
    if subprocess.call([sys.executable, os.path.join("tools", "steps.py"), "finished"], cwd=to):
        raise SystemExit("Don't push this one. The finished lighthouse doesn't get through its own tasks in there.")
