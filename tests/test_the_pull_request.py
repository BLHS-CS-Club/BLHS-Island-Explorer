"""What GitHub says about a pull request, with a pretend answer for everything it looks up."""
import json
import os
import re
import tempfile
import textwrap
import unittest
from types import SimpleNamespace
from unittest import mock

from tests import pump

GUARD = os.path.join(pump.REPO, ".github", "workflows", "pr-guard.yml")
SHA = "a" * 40
# a few out of places.json
PLACES = [{"id": "calculus", "name": "Calculus", "who": "free"}, {"id": "orchestra", "name": "Guitar", "who": "free"}, {"id": "band", "name": "Band", "who": "done"}]


@unittest.skipUnless(os.path.isfile(GUARD), "no .github folder here, so this is the download and not the repository")
class APullRequest(unittest.TestCase):
    def guard(self, files, author="maya-r", pulls=(), on_main=(), said=None, others=None):
        """`pulls` is (who, which files) for every pull request that's open or merged. What comes back is if it can go in, and the comment.
        `said` is what its island.json has in it, and `others` what the ones in other folders have in theirs."""
        with open(GUARD, encoding="utf-8") as f:
            code = textwrap.dedent(re.search(r"python3 - <<'PY'\n(.*?)\n          PY\n", f.read(), re.S).group(1))

        def gh(words, **_):
            asked, out = " ".join(words), None
            if "contents/places.json?ref=main" in asked:
                out = json.dumps({"waters": [], "places": PLACES})
            elif "contents/islands?ref=main" in asked:
                out = "\n".join(["starter"] + [at.split("/")[1] for at in on_main])
            elif "/pulls?state=open" in asked:
                out = "\n".join("%d\t%s\tBLHS-CS-Club/x\t%s" % (n, who, SHA) for n, (who, _) in reversed(list(enumerate(pulls))))
            elif "/pulls?state=all" in asked:
                login = re.search(r'user\.login == "(.*?)"', asked).group(1)
                out = "\n".join(str(n) for n, (who, _) in enumerate(pulls) if who == login)
            elif re.search(r"/pulls/\d+/files", asked):
                out = "\n".join(pulls[int(re.search(r"/pulls/(\d+)/files", asked).group(1))][1])
            elif re.search(r"contents/islands/[\w-]+\?ref=main", asked):
                out = "[]" if re.search(r"contents/(islands/[\w-]+)\?", asked).group(1) in on_main else None
            elif re.search(r"contents/islands/[\w-]+/island\.json\?ref=main", asked) and re.search(r"contents/(islands/[\w-]+)/", asked).group(1) not in on_main:
                out = None
            elif "island.json?ref=" in asked:
                out = json.dumps(dict({"name": "x", "map": "atc-1", "owner": "maya"}, **((others or {}).get(re.search(r"/([\w-]+)/island\.json", asked).group(1)) or said or {})))
            return SimpleNamespace(returncode=0 if out is not None else 1, stdout=out or "")

        folder, was = tempfile.mkdtemp(), os.getcwd()
        os.chdir(folder)
        self.addCleanup(os.rmdir, folder)
        try:
            with open("files.tsv", "w", encoding="utf-8") as f:
                f.write("".join("%s\t\n" % name for name in files))
            env = {"REPO": "BLHS-CS-Club/x", "HEAD_REPO": "BLHS-CS-Club/x", "HEAD_SHA": SHA, "AUTHOR": author, "GAME": "https://game", "PR": str(len(pulls))}
            with mock.patch.dict(os.environ, env), mock.patch("subprocess.run", gh), mock.patch("builtins.print"), self.assertRaises(SystemExit) as out:
                exec(compile(code, "pr-guard", "exec"), {"__name__": "guard"})
            with open("body.md", encoding="utf-8") as f:
                return out.exception.code == 0, f.read()
        finally:
            for name in os.listdir(folder):
                os.remove(name)
            os.chdir(was)

    def test_a_first_island_goes_in_with_a_link(self):
        fits, said = self.guard(["first/maya/island.py", "first/maya/island.json", "first/maya/art/sign.png"])
        self.assertTrue(fits, said)
        self.assertIn("[Play first/maya](https://game/?scene=pmap&map=atc-1&deep=1&grape=https%%3A%%2F%%2Fraw.githubusercontent.com%%2FBLHS-CS-Club%%2Fx%%2F%s%%2Ffirst%%2Fmaya%%2F)" % SHA, said)
        self.assertIn("%2Fmain%2Ffirst%2Fmaya%2F", said)

    def test_an_island_for_the_game_goes_in_with_a_link(self):
        # the lighthouse is in a repo of its own, so nothing here waits for one
        fits, said = self.guard(["islands/chess/island.py", "islands/chess/island.json"])
        self.assertTrue(fits, said)
        self.assertIn("[Play islands/chess]", said)

    def test_two_people_build_the_same_place(self):
        first = [("maya-r", ["first/maya/island.py"])]
        calculus = ["islands/calculus/island.py", "islands/calculus/island.json"]
        leo = ("leo", ["islands/calculus/island.json", "islands/calculus/island.py"])
        too = "Heads up: leo is building Calculus too in #1, and the ocean has only one place for it, so talk to each other about who builds it."
        fits, said = self.guard(calculus, pulls=first + [leo])
        # it can still go in, because they may be building it together
        self.assertTrue(fits, said)
        self.assertIn(too, said)
        self.assertIn("[Play islands/calculus]", said)
        # the same with folders that have other names, because what counts is the spot
        limits = ("leo", ["islands/limits/island.json"])
        self.assertIn(too, self.guard(calculus, pulls=first + [limits], others={"limits": {"spot": "calculus"}})[1])
        self.assertIn(too, self.guard(["islands/math/island.json"], pulls=first + [leo], said={"spot": "calculus"})[1])
        self.assertIn("There's an island for Guitar in `islands/strings` already", self.guard(
            ["islands/guitar/island.json"], pulls=first, on_main=["islands/strings"], said={"spot": "orchestra"}, others={"strings": {"name": "Guitar"}})[1])
        self.assertIn("Heads up: Band is finished and in the game already", self.guard(["islands/band/island.json"], pulls=first)[1])

    def test_a_finished_island_only_changes_when_ash_says_so(self):
        fits, said = self.guard(["islands/band/island.py"], on_main=["islands/band"], others={"band": {"name": "Band", "owner": "Ashwath Polali"}})
        self.assertFalse(fits, said)
        self.assertIn("It changes `islands/band`, and that one was finished before, so ask Ash first.", said)
        # one that somebody in the club made goes on being theirs, also when it's in the game already
        fits, said = self.guard(["islands/band/island.py"], on_main=["islands/band"], others={"band": {"name": "Band"}})
        self.assertTrue(fits, said)
        self.assertNotIn("is finished", said)

    def test_a_new_island_says_who_builds_it(self):
        fits, said = self.guard(["islands/chess/island.py", "islands/chess/island.json"], said={"name": "Chess", "owner": ""})
        self.assertFalse(fits, said)
        self.assertIn("""`islands/chess/island.json` doesn't say who builds it, so write `"owner": "maya-r"` in there.""", said)

    def test_nobody_else_builds_it(self):
        first = [("maya-r", ["first/maya/island.py"])]
        calculus = ["islands/calculus/island.py", "islands/calculus/island.json"]
        for more in (dict(), dict(on_main=["islands/calculus"]), dict(on_main=["islands/chess"], others={"chess": {"name": "Chess"}}),
                     # her own older one, somebody's first island and one with a broken island.json
                     dict(pulls=first + [("maya-r", calculus)]), dict(pulls=first + [("leo", ["first/calculus/island.json"])]),
                     dict(pulls=first + [("leo", ["islands/go/island.json"])], others={"go": {"spot": ["calculus"], "name": 3}})):
            with self.subTest(**more):
                fits, said = self.guard(calculus, **dict(dict(pulls=first), **more))
                self.assertTrue(fits, said)
                self.assertNotIn("Heads up", said)

    def test_nobody_opens_it_for_themselves(self):
        for files in (["first/open.txt"], ["first/maya/island.py", "first/open.txt"], ["first/maya/island.py", "first/leo/island.py"],
                      ["first/maya/island.py", "tools/steps.py"], ["first/maya/sounds/bell.mp3"]):
            with self.subTest(files=files):
                self.assertFalse(self.guard(files)[0])


if __name__ == "__main__":
    unittest.main()
