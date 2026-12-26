"""Checks every island in the repo loads, imports, and has nothing wrong in its folder."""
import contextlib
import io
import json
import os
import re
import shutil
import tempfile
import unittest
from datetime import date
from unittest import mock

from tests import pump
from tools import manifest


class EveryIslandInTheRepo(unittest.TestCase):
    def test_there_is_at_least_one(self):
        self.assertTrue(manifest.islands(), "islands/ is empty")

    def test_each_one_is_loadable(self):
        for folder in manifest.islands():
            with self.subTest(island=os.path.basename(folder)):
                self.assertEqual(manifest.faults(folder), [])

    def test_each_one_has_all_its_sentences(self):
        for folder in manifest.islands():
            if os.path.basename(folder) not in manifest.OWN:
                with self.subTest(island=os.path.basename(folder)):
                    self.assertEqual(manifest.still_needs(manifest.read(folder)), "")

    def test_no_two_want_the_same_thing(self):
        isles = [manifest.read(f) for f in manifest.islands() if os.path.basename(f) not in manifest.OWN]
        self.assertEqual(manifest.between(isles), [])

    def test_each_one_actually_imports(self):
        # a folder can be right about a file that does not parse, so import it
        for folder in manifest.islands():
            island = os.path.basename(folder)
            with self.subTest(island=island):
                pump.load(island)
                self.assertTrue(pump.handlers(),
                                "%s registered no handlers, so the game can never "
                                "call into it" % island)

    def test_every_handler_in_every_island_is_a_generator(self):
        # the forgotten yield, caught for everybody: this walks the whole repo,
        # so a member who never copied the skeleton's tests still gets it
        import inspect
        import grape
        for folder in manifest.islands():
            island = os.path.basename(folder)
            pump.load(island)
            for key, fn in sorted(grape._handlers.items()):
                with self.subTest(island=island, handler=key):
                    self.assertTrue(
                        inspect.isgeneratorfunction(fn),
                        "%s in %s has no yield in it, so nothing it does would ever "
                        "reach the engine" % (getattr(fn, "__name__", key), island))


class InAFolder(unittest.TestCase):
    """An island nobody has made, in a folder of its own that goes away again."""

    # the smallest one that works
    RIGHT = {"island.json": {"name": "Chess Club", "about": "You learn how to play chess."}, "island.py": "",
             "map/map.json": {"w": 512, "h": 512}, "map/scene.png": "", "map/levels.png": ""}

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def put(self, at, files):
        """Writes the files into the folder, and None takes one away."""
        for name, what in files.items():
            path = os.path.join(self.dir, *at.split("/"), *name.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if what is None:
                if os.path.exists(path):
                    os.remove(path)
                continue
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(what if isinstance(what, str) else json.dumps(what))

    def read(self, at="islands/chess", now=None):
        return manifest.read(os.path.join(self.dir, *at.split("/")), at, now)

    def island(self, **said):
        return dict(self.RIGHT["island.json"], **said)


class TheSentencesAreTheOnesTheGameSays(InAFolder):
    """mistakes.json has a folder for every sentence, and the engine's own checker is tested with the same ones."""

    def test_every_mistake(self):
        with open(os.path.join(pump.REPO, "tests", "mistakes.json"), encoding="utf-8") as f:
            mistakes = json.load(f)
        self.assertGreater(len(mistakes), 50)
        for i, it in enumerate(mistakes):
            with self.subTest(say=it["say"]):
                self.dir, before = os.path.join(self.dir, str(i)), self.dir
                at = it.get("at", "islands/chess")
                self.put(at, dict(self.RIGHT, **{f: w for f, w in it["folder"].items() if not f.startswith("../")}))
                for f, what in it["folder"].items():
                    if f.startswith("../"):
                        _, other, name = f.split("/", 2)
                        self.put("islands/" + other, dict(self.RIGHT, **{name: what}))
                day = date.fromisoformat(it["day"]) if "day" in it else None
                isles = [self.read("islands/" + n, day) for n in sorted(os.listdir(os.path.join(self.dir, "islands")))]
                said = [s for isle in isles for s in isle.faults] + manifest.between([isle for isle in isles if not isle.faults])
                self.assertEqual(said, it["say"])
                self.dir = before


class TheQuestionsThatNewWrites(InAFolder):
    """Where a sentence goes that only he can write, there's a question until he has. The game never gets to see one."""

    ALL = ("Your island.json still needs: what people do there, what it is, when it meets, how to join, what you do in later years, "
           "what people at school say, what goes in the yearbook.")

    def asked(self, more=(), many=4, at="islands/chess", **said):
        """An island the way new writes it, and `said` is what he changed since then."""
        kind = manifest.wants("chess", dict(more)).kind
        self.put(at, dict(self.RIGHT, **{"island.json": dict({"name": "Chess Club"}, **dict(manifest.questions(kind, "Chess Club", many, "maya"), **dict(more, **said)))}))
        return self.read(at)

    def test_the_game_leaves_them_out_and_nothing_is_wrong(self):
        for more, many in (({}, 4), ({"kind": "sport"}, 4), ({"classes": ["ap-statistics"]}, 1), ({"classes": ["band"], "every_year": True}, 4)):
            with self.subTest(more=more):
                isle = self.asked(more, many)
                self.assertEqual((isle.faults, isle.said), ([], dict(more, name="Chess Club")))
                # until he has written what it's about, that's only its name
                self.assertEqual(manifest.row(isle, {})["island"], dict(more, name="Chess Club", about="Chess Club"))
                self.assertEqual({k: v["text"] for k, v in manifest.in_python(isle)["content"].items() if k != "blurb"}, {"what": "", "when": "", "how_to_join": ""})
                self.assertEqual(manifest.for_the_game(isle), dict(more, name="Chess Club", about="Chess Club", modules=["island.py"], art=[]))

    def test_it_says_what_is_missing(self):
        self.assertEqual(manifest.still_needs(self.asked()), self.ALL)
        # nobody comes back to a class that people only take once, and a team has tryouts
        self.assertEqual(manifest.still_needs(self.asked({"classes": ["ap-statistics"]}, 1, about="You find out what numbers mean.")),
                         "Your island.json still needs: what it is, when you can take it, how to get into the class, what people at school say, what goes in the yearbook.")
        self.assertIn("when the season is, how to get on the team", manifest.still_needs(self.asked({"kind": "sport"})))
        # and one from before there were questions needs the same
        self.put("islands/chess", {"island.json": {"name": "Chess Club"}})
        self.assertEqual(manifest.still_needs(self.read("islands/chess")), self.ALL)

    def test_his_own_sentence_gets_through_and_the_rest_waits(self):
        ask = manifest.questions("club", "Chess Club", 4, "maya")
        when = {"text": "Mondays after school.", "source": "maya"}
        isle = self.asked(about="You play chess.", facts=dict(ask["facts"], when=when), people_say=dict(ask["people_say"], great=["You won?"]))
        self.assertEqual((isle.faults, isle.said), ([], {"name": "Chess Club", "about": "You play chess.", "facts": {"when": when}, "people_say": {"great": ["You won?"]}}))
        self.assertEqual(manifest.still_needs(isle), "Your island.json still needs: what it is, how to join, what you do in later years, what people at school say, what goes in the yearbook.")
        isle = self.asked(about="You play chess.", facts={k: when for k in ask["facts"]}, later_years=["You win."] * 3, extras={"yearbook": ["I won."]},
                          people_say={"great": ["You won?"], "good": ["You played?"], "rough": "I never win."})
        self.assertEqual((isle.faults, manifest.still_needs(isle)), ([], ""))
        # two of the three years aren't all of them
        self.assertEqual(manifest.still_needs(self.asked(dict(isle.said, later_years=ask["later_years"][:1] + ["You win."] * 2))), "Your island.json still needs: what you do in later years.")

    def test_a_question_is_not_an_answer_yet(self):
        self.assertEqual(manifest.still_needs(self.asked(name="Chess and Checkers")), self.ALL)
        # he changed the example, left it out, or wrote what he wanted to say behind the question
        for text in ("What do you write under your photo? Like: I won.", "What do you write under your photo?", " What do you write under your photo? I won."):
            with self.subTest(text=text):
                isle = self.asked(extras={"yearbook": [text]})
                self.assertEqual((isle.said, manifest.still_needs(isle)), ({"name": "Chess Club"}, self.ALL))

    def test_a_question_over_his_answer_still_has_to_go(self):
        isle = self.asked(extras={"yearbook": ["What do you write under your photo? Like: I rode a graph.", "I won."]})
        self.assertEqual((isle.said, manifest.still_needs(isle)), ({"name": "Chess Club", "extras": {"yearbook": ["I won."]}}, self.ALL))

    def test_what_is_written_the_wrong_way_is_not_there_either(self):
        # somebody who says yes to islands sees this line too, and nothing that got handed in may stop him
        for wrong in ({"people_say": "You won?"}, {"facts": ["Mondays."]}, {"later_years": 3}, {"extras": []}, {"classes": "chess"}, {"about": ["x"]}):
            with self.subTest(wrong=wrong):
                self.assertEqual(manifest.still_needs(self.asked(**wrong)), self.ALL)
        self.put("islands/chess", {"island.json": '{"name": "Chess Club"'})
        self.assertEqual(manifest.still_needs(self.read("islands/chess")), "")

    def test_an_island_in_the_game_needs_all_of_them(self):
        # GitHub runs this first for everything that comes in, and so does npm run island accept
        def told(*folders):
            with mock.patch.object(manifest, "REPO", self.dir), contextlib.redirect_stdout(io.StringIO()) as out:
                return manifest.main(folders), out.getvalue()
        # somebody still builds this one, and it says so in the pull request and not here
        self.asked(owner="maya")
        self.assertEqual(told(), (0, "chess  ok\n"))
        self.asked()
        self.assertEqual(told(), (1, "chess\n    %s\n" % self.ALL.replace("Your island.json", "islands/chess/island.json")))

    def test_they_fit_in_the_file_and_on_the_screen(self):
        asked = manifest.questions("club", "Low tide 1", 4, "maya")
        text = manifest.typed(dict({"name": "Low tide 1"}, **asked))
        self.assertEqual(json.loads(text), dict({"name": "Low tide 1"}, **asked))
        self.assertLess(text.count("\n"), 28)
        self.assertLess(max(map(len, text.split("\n"))), 121)
        # the engine looks at the file the way it is, and a question isn't any longer than the answer can be
        for kind in ("club", "sport", "class"):
            self.assertEqual(manifest._block(dict({"name": "Low tide 1"}, **manifest.questions(kind, "Low tide 1", 4, "maya")), "island", "island.json"), [])


class WhatIsInTheFolder(InAFolder):
    def setUp(self):
        super().setUp()
        self.put("islands/chess", self.RIGHT)

    def only(self):
        said = self.read().faults
        self.assertEqual(len(said), 1, said)
        return said[0]

    def test_the_smallest_one_there_is_works(self):
        self.assertEqual(self.read().faults, [])

    def test_a_byte_order_mark_is_read_rather_than_refused(self):
        # a Windows editor can save island.json with one, and the game reads it
        self.put("islands/chess", {"island.json": "\ufeff" + json.dumps(self.island())})
        self.assertEqual(self.read().faults, [])

    def test_a_missing_field_is_named_and_the_others_are_not_needed(self):
        for field in ("name", "about"):
            said = self.island()
            del said[field]
            self.put("islands/chess", {"island.json": said})
            self.assertIn('needs a%s "%s"' % ("n" if field == "about" else "", field), self.only())

    def test_a_number_and_a_yes_are_not_the_same(self):
        # True == 1 in Python, so a boolean has to be told apart by its type
        self.put("islands/chess", {"island.json": self.island(classes=["band"], kind="class", every_year=1)})
        self.assertIn('"every_year": true', self.only())
        self.put("islands/chess", {"island.json": self.island(extras={"dock": [True, 3]})})
        self.assertIn('"dock": [463, 433]', self.only())

    def test_a_fact_needs_to_say_where_it_is_from(self):
        self.put("islands/chess", {"island.json": self.island(facts={"what": {"text": "BLHS opened in 2005."}})})
        self.assertIn('"what" in islands/chess/island.json needs a "source"', self.only())
        # "unknown" is an answer, for when you looked and nobody has written it down
        self.put("islands/chess", {"island.json": self.island(facts={"what": {"text": "Nobody knows.", "source": "unknown"}})})
        self.assertEqual(self.read().faults, [])

    def test_a_file_works_by_being_in_the_folder(self):
        self.put("islands/chess", {"questions.py": "", "art/tree.png": ""})
        got = manifest.for_the_game(self.read())
        self.assertEqual((got["modules"], got["art"]), (["island.py", "questions.py"], ["tree.png"]))

    def test_a_name_that_only_works_on_windows(self):
        # imports fine there, and the website can't find it
        self.put("islands/chess", {"Questions.PY": ""})
        self.assertIn("islands/chess/Questions.PY needs a simpler name", self.only())

    def test_too_many_files(self):
        self.put("islands/chess", {"part%d.py" % i: "" for i in range(manifest.MAX_MODULES)})
        self.assertIn("has %d .py files in it" % (manifest.MAX_MODULES + 1), self.only())

    def test_the_first_kind_of_island_json_still_works(self):
        self.put("islands/chess", {"island.json": {
            "format": 1, "programme": "chess", "map": "chess-1", "title": "Chess Club", "owner": "sam", "entry": "island.py",
            "content": {"what": {"text": "Chess.", "source": "unknown"}, "blurb": "people play chess here", "stickers": {"first-game": "Won a game"}}}})
        isle = self.read()
        self.assertEqual(isle.faults, [])
        self.assertEqual((isle.said["name"], isle.said["about"], isle.said["badges"]), ("Chess Club", "people play chess here", {"first-game": "Won a game"}))


class WhatAPullRequestCanBring(unittest.TestCase):
    """The guard on GitHub looks at the names of the files, and an island needs all of these."""

    def test_the_files_of_an_island_get_through(self):
        with open(os.path.join(pump.REPO, ".github", "workflows", "pr-guard.yml"), encoding="utf-8") as f:
            name = re.compile(re.search(r'NAME = re\.compile\(r"(.+)"\)', f.read()).group(1))
        for f in ("island.json", "paint.txt", "island.py", "market.py", "art/pan-2.png", "map/map.json", "pictures/cover-1.webp"):
            self.assertTrue(name.fullmatch(f), f)
        for f in ("notes.txt", "art/paint.txt", "paint.txt.exe", "run.bat", "map/../island.json"):
            self.assertFalse(name.fullmatch(f), f)


class WhatTheGameGets(InAFolder):
    def test_what_is_wrong_stays_out_and_the_rest_goes_on(self):
        self.put("islands/chess", dict(self.RIGHT, **{"My Game.py": "", "island.json": self.island(
            name="The Chess Club of Bonney Lake High School", spot="moon", kind="club", extras={"air": "plazza", "ground": "sand"})}))
        isle = self.read()
        self.assertEqual(len(isle.faults), 4)
        got = manifest.row(isle, isle.shape)
        self.assertEqual(got, {"folder": "chess", "map": {"w": 512, "h": 512}, "island": {
            "name": "chess", "about": "You learn how to play chess.", "kind": "club", "extras": {"ground": "sand"}}})
        self.assertEqual(manifest.for_the_game(isle)["modules"], ["island.py"])

    def test_nobody_who_only_made_it_or_wrote_it_down_is_in_it(self):
        self.put("islands/chess", dict(self.RIGHT, **{"island.json": self.island(
            owner="sam", facts={"when": {"text": "Tuesdays.", "source": "the school's website"}})}))
        said = manifest.row(self.read(), {})["island"]
        self.assertNotIn("owner", said)
        self.assertEqual(said["facts"], {"when": {"text": "Tuesdays."}})

    def test_a_borrowed_map_brings_what_is_said_about_it(self):
        self.put("islands/chess", dict(self.RIGHT, **{"island.json": self.island(extras={"air": "garden"})}))
        said = manifest.row(self.read(), {}, extras={"air": "plaza", "ground": "stone"}, alive="abc")
        self.assertEqual((said["island"]["extras"], said["alive"]), ({"air": "garden", "ground": "stone"}, "abc"))

    def test_a_locked_trophy_has_its_size_in_sizes_json(self):
        self.put("islands/chess", dict(self.RIGHT, **{"pictures/trophy.png": "BLHS Art and nobody can read the rest", "pictures/sizes.json": {"trophy": [64, 72]}}))
        isle = self.read()
        self.assertEqual((isle.faults, manifest.row(isle, {})["sizes"]), ([], {"trophy": [64, 72]}))

    def test_manifest_has_the_name_of_the_folder_in_it(self):
        self.put("islands/chess", dict(self.RIGHT, **{"island.json": self.island(badges={"first-game": "Won a game"}, owner="sam")}))
        got = manifest.in_python(self.read())
        self.assertEqual([got[k] for k in ("programme", "map", "title", "owner", "entry")], ["chess", "chess-map", "Chess Club", "sam", "island.py"])
        self.assertEqual(got["content"]["stickers"], {"first-game": "Won a game"})


if __name__ == "__main__":
    unittest.main()
