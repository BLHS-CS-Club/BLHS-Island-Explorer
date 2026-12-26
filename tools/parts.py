"""Splits the tests into parts for GitHub, because playing every game one after the other takes an hour there.

    python tools/parts.py plan origin/main      which parts this change needs, for .github/workflows/islands.yml
    python tools/parts.py 3                     runs the third of all the parts
    python tools/parts.py practice/chess        runs what a change to one island needs, which takes about a minute
"""
import json
import os
import re
import subprocess
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tools import errors, github  # noqa: E402  (needs the path line above)

MANY = 14
ISLAND = re.compile(r"(?:first|practice|islands)/[a-z0-9-]+(?=/)")
# these look at every folder there is, so they belong to every change
ALWAYS = ("test_islands", "test_skeleton", "test_the_club")


def plan(changed):
    """The islands that changed, or every part there is when something else changed too."""
    folders = [ISLAND.match(name) for name in changed]
    if folders and all(folders):
        return sorted({found[0] for found in folders})
    return list(range(1, MANY + 1))


def files(n):
    """Every fourteenth test file, starting with the nth. test_lazy is in all of them, and plays every fourteenth island."""
    names = sorted(name[:-3] for name in os.listdir(os.path.join(REPO, "tests")) if re.fullmatch(r"test_\w+\.py", name) and name != "test_lazy.py")
    return names[n - 1::MANY] + ["test_lazy"]


def mine(folders):
    """The ones of these islands that this part plays, and all of them when nobody splits anything."""
    only, n = os.environ.get("BLHS_ONLY"), os.environ.get("BLHS_PART")
    if only:
        return [folder for folder in folders if os.path.relpath(folder, REPO).replace(os.sep, "/") == only]
    return folders[int(n) - 1::MANY] if n else folders


def of_island(at):
    """The test files with the island's name on them, when it has some."""
    name = "test_" + at.split("/")[1].replace("-", "_")
    return sorted(f[:-3] for f in os.listdir(os.path.join(REPO, "tests")) if re.fullmatch(re.escape(name) + r"(_\w+)?\.py", f))


def runs(names):
    """True when all of these test files pass."""
    return unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames("tests." + name for name in names)).wasSuccessful()


def one_island(at):
    """The same as check in the terminal, and everything that looks at all the islands."""
    folder = os.path.join(REPO, *at.split("/"))
    if not os.path.isfile(os.path.join(folder, "island.json")):
        print("%s isn't there anymore, so there's nothing to play." % at)
        return runs(ALWAYS)
    # the four who never look come later, and nobody stops them after a minute there
    github.without_looking = lambda folder: []
    fine, found = True, github.check(folder)
    if not at.startswith("first/"):
        # nobody has to write these while he builds, and an island that comes in has all of them
        found += errors.unwritten(folder)
    for one in found:
        fine = False
        print("\n%s\n  %s" % (one["link"], one["say"]))
    if fine and at.startswith("first/"):
        # a lighthouse goes in when all eight things work and it isn't a copy
        fine = subprocess.run([sys.executable, os.path.join(REPO, "tools", "steps.py"), "done", folder]).returncode == 0
    os.environ["BLHS_ONLY"] = at
    return runs(list(ALWAYS) + of_island(at) + ["test_lazy.EveryGame"]) and fine


def main(argv):
    if argv[:1] == ["plan"]:
        got = subprocess.run(["git", "diff", "--name-only", "-z", argv[1] + "...HEAD"], cwd=REPO, capture_output=True, check=True) if len(argv) > 1 and argv[1] else None
        print(json.dumps(plan([name for name in got.stdout.decode("utf-8").split("\0") if name] if got else [])))
        return True
    if argv[0].isdigit():
        os.environ["BLHS_PART"] = argv[0]
        return runs(files(int(argv[0])))
    return one_island(argv[0])


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
