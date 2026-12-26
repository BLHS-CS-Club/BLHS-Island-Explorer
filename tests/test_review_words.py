"""What nobody can say yes to, and what a member reads in the terminal after Ash wrote something about their island."""
import json
import os
import shutil
import unittest

from tests.test_handing_in import write
from tests.test_review import Reviewing
from tools import github, mapvis, review


class NobodyCanSayYesToThat(Reviewing):
    def never(self, files, *words, **more):
        self.hand_in(files, **more)
        before = self.on_main()
        said = self.review("", "yes", "yes anyway", "stop")
        self.assertEqual(self.on_main(), before)
        self.assertIn("You can't say yes to this one.", said)
        for w in words:
            self.assertIn(w, said)
        return said

    def test_something_outside_of_the_island(self):
        self.never(dict(self.island(), **{"play.py": "import os\n", "practice/other.txt": "x"}), "It also changes play.py and practice/other.txt")

    def test_no_island(self):
        self.never({"README.md": "Hi.\n"}, "There's no island in it.", "https://github.test/pull/1")

    def test_only_a_picture_of_an_island_that_does_not_exist(self):
        self.never({"practice/kelp/art/pot.png": "x"}, "There's no island.json or no island.py in practice/kelp")

    def test_two_islands(self):
        self.never(dict(self.island(), **self.island("reef")), "There are 2 islands in it, practice/kelp and practice/reef")

    def test_the_starter(self):
        self.never(dict(self.island(), **{"practice/starter/island.py": "# mine now\n"}), "It also changes practice/starter/island.py")

    def test_somebody_elses_island_goes_away(self):
        self.from_ash("reef is here", self.island("reef"))
        self.never(dict(self.island(), **{"practice/reef/island.py": None}), "There are 2 islands in it")

    def test_a_file_that_cannot_be_in_an_island(self):
        self.never(dict(self.island(), **{"practice/kelp/run me.exe": "x"}), "There's something in it that can't be in an island: practice/kelp/run me.exe")

    def test_a_link_to_a_file_on_his_computer(self):
        self.git(self.here, "fetch", "-q", "origin")
        self.git(self.here, "switch", "-q", "-C", "kelp", "origin/main")
        write(self.here, dict(self.island(), **{"to": "C:/Users"}))
        link = self.git(self.here, "hash-object", "-w", "to")
        os.remove(os.path.join(self.here, "to"))
        self.git(self.here, "add", "-A")
        self.git(self.here, "update-index", "--add", "--cacheinfo", "120000,%s,practice/kelp/secret.py" % link)
        self.git(self.here, "commit", "-q", "-m", "a link")
        self.git(self.here, "push", "-q", "origin", "HEAD:refs/heads/kelp")
        self.gh.handed_in("kelp", files=["practice/kelp/island.py"])
        said = self.review("", lambda: (self.assertFalse(os.path.exists(os.path.join(self.show.folder, "secret.py"))), "yes anyway")[1], "stop")
        self.assertIn("practice/kelp/secret.py", said)
        self.assertNotIn("practice/kelp/secret.py", self.on_main())

    def test_github_only_lists_the_first_hundred_files(self):
        files = dict(self.island(), **{"practice/kelp/art/p%d.png" % n: "x" for n in range(120)})
        self.hand_in(dict(files, **{"vine.py": "# mine\n"}))
        self.gh.prs[1]["files"] = self.gh.prs[1]["files"][:100]
        before = self.on_main()
        self.assertIn("It also changes vine.py", self.review("", "yes", "stop"))
        self.assertEqual(self.on_main(), before)

    def test_two_islands_with_one_map(self):
        self.from_ash("reef has it", self.island("reef"))
        self.hand_in(self.island())
        self.assertIn("You can't say yes to this one, because practice/reef has the map kelp too, and every island needs its own.", self.review("", "yes anyway", "stop"))
        self.assertNotIn("practice/kelp/island.py", self.on_main())


class WhatAshWrote(Reviewing):
    """maya's side: her terminal says what he wrote the next time she plays."""

    def setUp(self):
        super().setUp()
        self.patch(github, REPO=self.here, web=self.web)
        self.all, self.asked, self.feed = [], [], None

    def web(self, path, way="GET", at=None):
        self.asked.append(path)
        if path.startswith("/issues/comments"):
            return json.dumps(self.all).encode("utf-8") if self.all is not None else None
        return self.feed if path.endswith(".atom") else False

    def wrote(self, words, sha, who="ashwath-polali", at="practice/kelp", part="CONTRIBUTOR"):
        # GitHub has the newest one first
        self.all.insert(0, {"user": {"login": who}, "author_association": part, "body": "<!-- review %s %s -->\n%s" % (at, sha, words)})

    def hers(self):
        p = self.hand_in(self.island())
        self.git(self.here, "fetch", "-q", "origin")
        github.remember("kelp", sure=True)
        return p["headRefOid"]

    def tell(self, fresh=True):
        if fresh:
            shutil.rmtree(mapvis.KEPT, ignore_errors=True)
        review.tell_mine()
        return self.told()

    def test_she_reads_it_in_her_terminal(self):
        sha = self.hers()
        self.wrote("The bench is missing.\nAnd the door is locked.", sha)
        self.wrote("Oh, and year 2 is the same.", sha)
        self.assertEqual(self.tell(), "\n  Ash wrote: The bench is missing. And the door is locked.\n\n  Ash wrote: Oh, and year 2 is the same.")

    def test_not_any_more_after_she_handed_in_something_newer(self):
        self.wrote("The bench is missing.", self.hers())
        self.hand_in(self.island(hello="Now with a bench."), since="kelp")
        self.git(self.here, "fetch", "-q", "origin")
        self.assertEqual(self.tell(), "")

    def test_nobody_asks_github_twice_in_ten_minutes_or_before_something_is_handed_in(self):
        self.tell()
        self.assertEqual(self.asked, [])
        self.hers()
        self.tell()
        self.tell(fresh=False)
        self.assertEqual(len(self.asked), 1)

    def test_a_stranger_and_somebody_elses_island(self):
        sha = self.hers()
        self.wrote("Send me your password.", sha, who="stranger", part="NONE")
        self.wrote("This is about the reef.", sha, at="practice/reef")
        self.all.insert(0, {"user": {"login": "ashwath-polali"}, "author_association": "OWNER", "body": "Without the line from review."})
        self.assertEqual(self.tell(), "")
        self.wrote("I help him with this.", sha, who="captain-x", part="MEMBER")
        self.assertEqual(self.tell(), "\n  captain-x wrote: I help him with this.")

    def test_no_internet_and_answers_that_make_no_sense(self):
        self.hers()
        for answer in (None, {"message": "API rate limit exceeded"}, [{"body": None}], [{}]):
            self.all = answer
            self.assertEqual(self.tell(), "")

    def test_letters_that_would_do_something_in_a_terminal(self):
        self.wrote("\x1b[2JAll \x07gone\u202e.\r\nHi", self.hers())
        self.assertEqual(self.tell(), "\n  Ash wrote: [2JAll gone . Hi")

    def test_the_download_finds_it_without_git(self):
        sha = self.hers()
        self.patch(github, with_git=lambda: False, mine=lambda: "kelp")
        self.wrote("The bench is missing.", sha)
        self.assertEqual(self.tell(), "", "it was never handed in")
        self.feed = ("<feed><id>tag:github.com,2008:/x/commits/kelp</id><entry><id>tag:github.com,2008:Grit::Commit/%s</id></entry></feed>" % sha).encode("ascii")
        self.assertEqual(self.tell(), "\n  Ash wrote: The bench is missing.")


if __name__ == "__main__":
    unittest.main()
