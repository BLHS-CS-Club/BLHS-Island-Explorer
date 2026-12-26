"""Ash looks at what people handed in, with a pretend GitHub, a pretend gh and a pretend MAPVIS. Nothing in here ever asks the real ones."""
import builtins
import json
import os
import subprocess
import threading
import time
import unittest
from unittest import mock

import play
from tests.test_handing_in import HI, PretendGitHub, read, write
from tests.test_mapvis import WEBSITE, painted, pretend_mapvis
from tools import errors, github, manifest, mapvis, review

REAL_GH = review.gh
GOOD = [{"name": n, "status": "COMPLETED", "conclusion": "SUCCESS"} for n in review.NEEDS]


class PretendGh:
    """What the program gh answers, as far as review asks it for something."""

    def __init__(self, hub):
        self.hub, self.prs, self.asked, self.trouble = hub, {}, [], None

    def git(self, *words):
        return subprocess.run(("git",) + words, cwd=self.hub, capture_output=True, text=True, encoding="utf-8")

    def handed_in(self, branch, who="maya", when="2026-12-20T20:00:00Z", files=(), checks=None, **more):
        """A pull request, or something newer in the one there is."""
        n = next((n for n, p in self.prs.items() if p["headRefName"] == branch), len(self.prs) + 1)
        sha = self.git("rev-parse", branch).stdout.strip()
        self.git("update-ref", "refs/pull/%d/head" % n, sha)
        was = self.prs.get(n) or {"number": n, "createdAt": when, "comments": [], "author": {"login": who}, "headRefName": branch, "isCrossRepository": False,
                                  "isDraft": False, "url": "https://github.test/pull/%d" % n, "statusCheckRollup": GOOD}
        self.prs[n] = dict(was, updatedAt=when, headRefOid=sha, files=[{"path": f} for f in files], **dict({"statusCheckRollup": checks} if checks is not None else {}, **more))
        return self.prs[n]

    def state(self, p):
        return "MERGED" if self.git("merge-base", "--is-ancestor", p["headRefOid"], "main").returncode == 0 else p.get("state", "OPEN")

    def __call__(self, *words, text=None, at=None):
        self.asked.append(words)
        if self.trouble:
            return self.trouble
        if words[:2] == ("pr", "list"):
            return True, json.dumps([p for p in self.prs.values() if self.state(p) == "OPEN"])
        if words[0] == "workflow":
            return at == github.DOWNLOADS, ""
        p = self.prs[int(words[2])]
        if words[1] == "view":
            return True, json.dumps(dict(p, state=self.state(p)))
        if words[1] == "comment":
            p["comments"].append({"body": text, "author": {"login": "ashwath-polali"}})
            return True, "https://github.test/comment"
        if words[1] == "merge":
            commit = words[words.index("--match-head-commit") + 1]
            if self.git("rev-parse", p["headRefName"]).stdout.strip() != commit:
                return False, "head branch was modified"
            self.git("update-ref", "refs/heads/main", commit)
            return True, ""
        raise AssertionError(words)


class Reviewing(PretendGitHub):
    def setUp(self):
        super().setUp()
        self.gh = PretendGh(self.hub)
        self.mapvis = pretend_mapvis(self)
        # Ash owns the group, so he sees every map in there
        self.mapvis.keys["a" * 43] = "maya"
        mapvis.keep_key("a" * 43)
        for module in (github, play, errors):
            self.patch(module, REPO=self.ash)
        self.patch(play, in_the_game=lambda: WEBSITE, say=self.said.append)
        self.rows = []
        self.patch(review, gh=self.gh, table=self.rows.extend)
        self.answers = []
        self.patch(builtins, input=self.typed)
        self.addCleanup(review.here.clear)
        self.ran = os.path.join(self.dir, "it ran")
        self.show = play.Show("starter")

    def typed(self, prompt=""):
        if not self.answers:
            raise EOFError
        said = self.answers.pop(0)
        return said() if callable(said) else said

    def island(self, name="kelp", hello="Hi.", root="islands", **says):
        """An island that leaves a file on this computer when somebody runs its code with python."""
        said = dict({"name": name.title(), "about": "A test.", "map": "kelp"}, **says)
        return {"%s/%s/island.py" % (root, name): "open(%r, 'w').close()\n" % self.ran + HI % hello,
                "%s/%s/island.json" % (root, name): json.dumps(said, indent=2) + "\n"}

    def hand_in(self, files, branch="kelp", since="origin/main", **more):
        """Somebody puts a branch on GitHub and presses the button for the pull request."""
        self.git(self.here, "fetch", "-q", "origin")
        self.git(self.here, "switch", "-q", "-f", "-C", branch, since)
        for name, text in files.items():
            path = os.path.join(self.here, *name.split("/"))
            if text is None:
                os.remove(path)
            else:
                write(self.here, {name: text})
        self.git(self.here, "add", "-A", "-f")
        self.git(self.here, "commit", "-q", "-m", "worked on it")
        self.git(self.here, "push", "-q", "-f", "origin", "HEAD:refs/heads/" + branch)
        return self.gh.handed_in(branch, files=list(files), **more)

    def review(self, *answers):
        self.answers[:] = answers
        review.start(self.show, 5290)
        self.assertFalse(os.path.exists(self.ran), "the code of a student ran in the python of this computer")
        return self.told()

    def on_main(self, name=""):
        return self.git(self.hub, "ls-tree", "-r", "--name-only", "main", "--", *([name] if name else [])).split("\n")

    def what_is(self, name):
        return self.git(self.hub, "show", "main:" + name)


class WhoIsWaiting(Reviewing):
    def test_everybody_who_waits_with_the_one_that_waits_longest_first(self):
        self.hand_in(self.island("reef", map="atc-1"), "reef", who="finn", when="2026-12-22T20:00:00Z", checks=[dict(GOOD[0], conclusion="FAILURE"), GOOD[1]])
        self.hand_in(self.island("kelp"), "kelp", when="2026-12-20T20:00:00Z")
        self.hand_in(self.island("coral", root="first", map="atc-1"), "coral", who="coral", when="2026-12-23T01:00:00Z", checks=[dict(GOOD[0], status="IN_PROGRESS", conclusion=""), GOOD[1]])
        self.assertIn("3 islands are waiting for you.", self.review("stop"))
        self.assertEqual([r[:3] + r[4:] for r in self.rows], [("1", "islands/kelp", "maya", "the checks passed"), ("2", "islands/reef", "finn", "the checks found a mistake"),
                                                              ("3", "first/coral", "coral", "the checks are still running")])

    def test_since_when(self):
        import datetime
        today = datetime.date(2026, 12, 23)
        noon = [datetime.datetime(2026, m, d, 12).astimezone().astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") for m, d in ((12, 23), (12, 22), (12, 20), (11, 3))]
        self.assertEqual([review.since(w, today) for w in noon], ["today", "yesterday", "Sunday", "November 3"])

    def test_nobody(self):
        self.assertIn("Nobody is waiting for you right now.", self.review())
        self.assertEqual(self.show.island, "starter")

    def test_a_check_that_never_ran_is_not_a_good_one(self):
        self.assertEqual([review.checks(c) for c in ([], GOOD[:1], GOOD, GOOD + [{"context": "vercel", "state": "PENDING"}], GOOD + [{"context": "x", "state": "ERROR"}])],
                         ["none", "none", "passed", "running", "failed"])

    def test_without_gh_there_is_a_page(self):
        for trouble, words in (((False, None), "needs the program gh"), ((False, "To get started with GitHub CLI, please run:  gh auth login"), "gh doesn't know who you are"),
                               ((False, "error connecting to api.github.com"), "GitHub doesn't answer")):
            self.gh.trouble = trouble
            said = self.review("1", "yes")
            self.assertIn(words, said)
            self.assertIn(github.HOME + "/pulls", said)
        self.assertEqual(self.show.island, "starter")

    def test_a_computer_that_has_no_gh(self):
        with mock.patch.object(review.shutil, "which", lambda name: None):
            self.assertEqual(REAL_GH("pr", "list"), (False, None))

    def test_the_download_has_no_git(self):
        self.patch(github, with_git=lambda: False)
        self.assertIn(github.HOME + "/pulls", self.review())


class AnIslandInTheGame(Reviewing):
    def test_it_opens_next_to_its_host_with_its_map(self):
        self.hand_in(self.island())

        def look():
            # a map with the name of the folder gets another one in the game, so nobody mixes them up
            self.assertEqual((self.show.island, self.show.map), ("kelp", "kelp-map"))
            self.assertIn("map=kelp-map", self.show.url())
            self.assertNotIn("&at=", self.show.url(), "the game goes to the host by itself then")
            self.assertEqual(self.show.state()["errors"], [])
            self.assertEqual(self.show.row["map"]["w"], 300)
            inside = os.path.relpath(self.show.folder, self.ash).replace("\\", "/")
            self.assertTrue(inside.startswith(".git/review/"), inside)
            return "year 3"

        def third():
            self.assertIn("year=3", self.show.url())
            return "stop"
        said = self.review("", look, third)
        self.assertIn("islands/kelp by maya is in your game, next to its host. The checks passed.", said)
        self.assertIn("Its island.json still needs: what it is, when it meets, how to join, ", said)
        self.assertEqual(said.count("the way it is in MAPVIS right now"), 1, "it's the same map in every year")
        self.assertIn("Your own island is back in the game.", said)
        self.assertEqual((self.show.island, review.here), ("starter", {}))

    def test_what_is_not_painted_yet(self):
        gray = {"islands/kelp/" + f: read(manifest.REPO, "tools/gray/" + f) for f in ("game.py", "paint.txt")}
        self.hand_in(dict(self.island(), **gray))
        said = self.review("", "stop")
        self.assertIn("The place of the game is a gray room until it's painted. 3 things are still gray", said)
        # the pictures can be in MAPVIS already, and then the game has them too
        self.mapvis.maps["kelp"]["now"].update({"art/%s.png" % n: b"a picture" for n in ("stage", "first_thing", "second_thing")})
        self.mapvis.maps["kelp"]["rev"] = 2
        mapvis._was.asked = None
        said = self.review("", "stop")
        self.assertIn("1 thing is still gray and has to be painted: third_thing.", said)
        self.assertNotIn("gray room", said)

    def test_an_island_with_the_name_of_one_that_is_here_already(self):
        write(self.ash, {"islands/kelp/island.py": "his own", "islands/kelp/island.json": "{}"})
        self.hand_in(self.island(hello="From maya."))

        def look():
            self.assertIn("From maya.", read(self.show.folder, "island.py"))
            return "stop"
        self.review("", look)
        self.assertEqual(read(self.ash, "islands/kelp/island.py"), "his own")

    def test_code_that_tries_everything_to_run(self):
        self.hand_in(dict(self.island(), **{
            "islands/kelp/__init__.py": "open(%r, 'w')" % self.ran, "islands/kelp/errors.py": "open(%r, 'w')" % self.ran,
            "islands/kelp/broken.py": "def (", "islands/kelp/deep.py": "(" * 5000 + ")" * 5000}))
        self.review("", lambda: (self.show.state(), "yes anyway")[1])
        # it does leave its file behind when python runs it, so the look for that file means something
        exec(self.island()["islands/kelp/island.py"].split("\n")[0])
        self.assertTrue(os.path.exists(self.ran))

    def test_pull_requests_go_one_after_the_other(self):
        self.hand_in(self.island())
        self.hand_in(self.island("reef", map="atc-1"), "reef", who="finn", when="2026-12-21T20:00:00Z")
        self.hand_in(self.island("coral", root="first", map="atc-1"), "coral", who="coral", when="2026-12-22T20:00:00Z")
        seen = []

        def here(answer):
            return lambda: (seen.append(self.show.island), answer)[1]
        said = self.review("1", here("yes"), here("The bench is missing."), "", here("yes"))
        self.assertEqual(seen, ["kelp", "reef", "coral"])
        self.assertIn("That was the last one.", said)
        self.assertIn("islands/kelp/map/scene.png", self.on_main())
        self.assertIn("first/coral/island.py", self.on_main())
        self.assertNotIn("islands/reef/island.py", self.on_main())

    def test_the_maps_come_while_he_reads_the_list(self):
        self.mapvis.maps["reef"] = dict(self.mapvis.maps["kelp"], now=painted("reef", b"a reef"))
        self.hand_in(self.island())
        self.hand_in(self.island("reef", map="reef"), "reef", when="2026-12-22T20:00:00Z")
        self.hand_in(self.island("coral", root="first", map="atc-1"), "coral", who="coral", when="2026-12-22T21:00:00Z")

        def all_of_them():
            for _ in range(500):
                if len([a for a in self.mapvis.asked if a.startswith("/api/")]) == 2 and not self.one().is_alive():
                    break
                time.sleep(0.01)
            self.assertEqual([a.split("?")[0] for a in self.mapvis.asked if a.startswith("/api/")], ["/api/v1/maps/kelp", "/api/v1/maps/reef"])
            del self.mapvis.asked[:]
            return ""

        def nothing_new():
            self.assertEqual([a for a in self.mapvis.asked if a.startswith("/file/")], [])
            return "stop"
        # play.py has the list of the website by the time somebody types review
        self.show.state()
        self.review(all_of_them, "skip", nothing_new)

    def one(self):
        """The thread that gets everything from GitHub and MAPVIS."""
        return next((t for t in threading.enumerate() if getattr(getattr(t, "_target", None), "__name__", "") == "fetch"), threading.Thread())

    def test_mapvis_is_off_and_nobody_asks_for_every_map(self):
        self.mapvis.broken = True
        self.hand_in(self.island())
        self.hand_in(self.island("reef", map="reef"), "reef", when="2026-12-22T20:00:00Z")
        self.review("stop")
        self.assertLess(len(self.mapvis.asked), 3)

    def test_the_game_went_somewhere_else_in_the_meantime(self):
        self.hand_in(self.island())

        def away():
            self.show.switch("starter")
            return "yes"

        def back():
            self.assertEqual(self.show.island, "kelp")
            return "yes"
        said = self.review("", away, back)
        self.assertIn("The game went to starter in the meantime", said)
        self.assertIn("islands/kelp is on main now", said)


class SayingNo(Reviewing):
    def test_his_words_are_a_comment_and_the_next_one_opens(self):
        p = self.hand_in(self.island())
        said = self.review("", "The bench isn't on the map, and year 2 has the same game.", "")
        body = p["comments"][0]["body"]
        self.assertEqual(body, "<!-- review islands/kelp %s -->\nThe bench isn't on the map, and year 2 has the same game.\n" % p["headRefOid"])
        self.assertIn("maya gets that on GitHub", said)
        # it doesn't wait for him any more, and it's back when there's something new in it
        self.assertIn("Nobody is waiting for you right now.", self.review())
        self.hand_in(self.island(hello="Fixed."), since="kelp", when="2026-12-22T20:00:00Z")
        self.assertIn("One island is waiting for you.", self.review("stop"))

    def test_somebody_else_cannot_make_an_island_look_answered(self):
        p = self.hand_in(self.island())
        p["comments"].append({"body": "<!-- review islands/kelp %s -->\nhaha" % p["headRefOid"], "author": {"login": "finn"}, "authorAssociation": "NONE"})
        self.assertIn("One island is waiting for you.", self.review("stop"))
        p["comments"][0]["authorAssociation"] = "MEMBER"
        self.assertIn("Nobody is waiting for you right now.", self.review("stop"))

    def test_one_word_never_goes_out_by_accident(self):
        p = self.hand_in(self.island())
        said = self.review("", "yse", "no", "", "hand in", "no", "stop")
        self.assertEqual(p["comments"], [])
        self.assertIn("write a whole sentence about what's missing, so maya knows what to do", said)
        self.assertIn("Nothing went out.", said)

    def test_he_writes_it_again_before_it_goes_out(self):
        p = self.hand_in(self.island())
        self.review("", "The bnech is missing", "The bench is missing", "")
        self.assertTrue(p["comments"][0]["body"].endswith("\nThe bench is missing\n"))

    def test_github_does_not_take_the_comment(self):
        p = self.hand_in(self.island())

        def off():
            self.gh.trouble = False, "HTTP 502"
            return ""
        said = self.review("", "The bench is missing.", off, "stop")
        self.assertIn("GitHub didn't take it, so maya doesn't know yet.", said)
        self.assertEqual(p["comments"], [])


class TheCommand(unittest.TestCase):
    def test_review_and_connect_work_in_the_terminal_of_the_game(self):
        did = []
        with mock.patch.object(builtins, "input", mock.Mock(side_effect=["review", "Connect", EOFError])), \
                mock.patch.object(review, "start", lambda show, port: did.append(("review", port))), \
                mock.patch.object(mapvis, "connect", lambda show, port: did.append(("connect", port))):
            play.typed(None)
        self.assertEqual(did, [("review", play.PORT), ("connect", play.PORT)])

    def test_another_program_on_that_port_is_not_a_game(self):
        # the pretend MAPVIS is a server too, and it has no page like that
        server = pretend_mapvis(self)
        self.assertFalse(review.is_open(server.server_port))
        server.shutdown()
        server.server_close()
        before = time.time()
        self.assertFalse(review.is_open(server.server_port))
        self.assertLess(time.time() - before, 1.5, "nobody waits four seconds to find out that there is no game")

    def test_a_game_that_runs(self):
        server = play.Server(("127.0.0.1", 0), play.Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.assertTrue(review.is_open(server.server_port))

    def test_when_the_game_runs_already_it_says_where_to_type_it(self):
        with mock.patch.object(review, "is_open", lambda port: True):
            with self.assertRaises(SystemExit) as no:
                play.main(["review"])
        self.assertIn("type  review  in the terminal it runs in", str(no.exception))


if __name__ == "__main__":
    unittest.main()
