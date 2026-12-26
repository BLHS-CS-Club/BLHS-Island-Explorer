"""The download for school computers has everything in it, and a Python of its own."""
import json
import os
import re
import subprocess
import tempfile
import unittest
import zipfile

from tools import button, github, make_download

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TheDownload(unittest.TestCase):
    def test_the_zip(self):
        if github.git("rev-parse", "HEAD") is None:
            self.skipTest("this is the download itself, and only the repository can make one")
        with tempfile.TemporaryDirectory() as temp:
            python, out = os.path.join(temp, "python.zip"), os.path.join(temp, "out.zip")
            with zipfile.ZipFile(python, "w") as z:
                z.writestr("python.exe", "a python")
            make_download.make(python, out)
            with zipfile.ZipFile(out) as z:
                names = set(z.namelist())
                needed = ("play.py", "play.cmd", "README.md", "minigame.py", "pictures.json", "template/starter/island.py", "examples/skeleton/island.py", "template/lighthouse/map/map.json",
                          "tools/github.py", "tests/pump.py", "docs/VOCABULARY.md", ".vscode/settings.json", "python/python.exe")
                self.assertEqual([n for n in needed if n not in names], [])
                self.assertEqual({n for n in names if n.startswith((".git", "archive", "old/"))}, set())
                # the list says what every file was like, so play.py knows later which ones somebody changed
                came = json.loads(z.read(github.CAME))["files"]
                self.assertEqual(set(came), {n for n in names if not n.endswith("/") and not n.startswith("python/") and not ("/" in n and os.path.basename(n) in button.NAMES)} - {github.CAME})
                # the play button works in every folder, with the python that comes along too
                for folder in ("python", "template/starter", "examples/01-talk", "template/lighthouse"):
                    self.assertEqual([n for n in button.NAMES if "%s/%s" % (folder, n) not in names], [], folder)
                self.assertEqual(json.loads(z.read(".vscode/settings.json"))["python.defaultInterpreterPath"], "${workspaceFolder}/python/python.exe")
                self.assertEqual(json.loads(z.read(github.CAME))["commit"], github.git("rev-parse", "HEAD"))
                self.assertEqual(came["play.py"], github.sha(z.read("play.py")))

    def test_git_calls_a_file_the_same(self):
        self.assertEqual(github.sha(b"hi\n"), subprocess.run(["git", "hash-object", "--stdin"], input=b"hi\n", capture_output=True).stdout.decode().strip()
                         if github.git("rev-parse", "HEAD") else "45b983be36b73c0788dc9cbcb76cbb80fc7bb057")

    def test_github_makes_it_with_the_same_script(self):
        at = os.path.join(REPO, "tools", "first_island", "download.yml")
        if not os.path.isfile(at):
            self.skipTest("this is the first island, and its workflow gets tested where it comes from")
        with open(at, encoding="utf-8") as f:
            workflow = f.read()
        self.assertRegex(workflow, r"python-[\d.]+-embed-amd64\.zip")
        self.assertRegex(workflow, r"[0-9a-f]{64}  \S+\" \| sha256sum -c -")
        # what it makes has the name that play.py asks for
        made = re.search(r"working-directory: all-the-islands\s+run: python3 tools/make_download\.py \.\./python-embed\.zip \.\./(\S+)", workflow).group(1)
        self.assertLess(workflow.index("sha256sum"), workflow.index("make_download"))
        self.assertIn("gh release upload download %s %s" % (made, os.path.basename(github.NEWEST)), workflow)
        self.assertEqual("/releases/download/download/%s" % made, github.ZIP)

    def test_nobody_who_can_push_here_can_change_the_download(self):
        with open(os.path.join(REPO, "tools", "home.json"), encoding="utf-8") as f:
            home = json.load(f)
        if "next" in home:
            self.skipTest("only the ones who run the club can push to the first island")
        self.assertNotEqual(home["downloads"], home["home"])
        self.assertFalse(os.path.exists(os.path.join(REPO, ".github", "workflows", "download.yml")))


if __name__ == "__main__":
    unittest.main()
