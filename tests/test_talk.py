"""tools/talk.py, which listens to everybody on an island and says which lines sound like a computer."""
import json
import os
import shutil
import tempfile
import unittest

from tests import pump
from tools import manifest, talk

TOP = '''from grape import island, on_talk, person
from minigame import Game
from vine import choose, say


class Nothing(Game):
    title = "Nothing"
    how = "Do nothing."
    controls = [("space", "nothing")]


'''
# this one gets all new lines on the night of Dec 24, and as soon as they're in it comes off this list again
SOON = ()
WHOLE = 'island(host="host", game=Nothing, hello=%r, again="One more?", lost="Oh well.", visitor="Who are you?", board=%r, tips=["Try the left one."])\n'


class Listening(unittest.TestCase):
    def island(self, code, **more):
        """An island with nothing but this in it, and it's loaded."""
        folder = os.path.join(tempfile.mkdtemp(dir=pump.REPO), "maya")
        self.addCleanup(shutil.rmtree, os.path.dirname(folder))
        os.makedirs(folder)
        for name, text in (("island.py", TOP + code), ("island.json", json.dumps(dict({"name": "Maya", "about": "A test.", "map": "atc-1"}, **more), indent=2))):
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(text)
        pump.load("maya", os.path.dirname(folder))
        return folder

    def hears(self, *hello, board=("Mondays, room 206.",)):
        return [(w["say"], w["line"]) for w in talk.wrong(self.island(WHOLE % (list(hello), list(board))))]


class WhatItHears(Listening):
    def test_nobody_on_a_finished_island_sounds_like_a_computer(self):
        for folder in manifest.islands():
            name = os.path.basename(folder)
            # LOVED has the five that keep their old lines. everybody else has to be fine, also when they say the same as one of those
            if name not in manifest.OWN + talk.LOVED + SOON:
                with self.subTest(island=name):
                    pump.load(name)
                    self.assertEqual(["%s %s" % (w["say"], w["line"]) for w in talk.wrong(folder)], [])

    def test_what_people_really_say_is_fine(self):
        self.assertEqual(self.hears("Cheese!", "Okay, now we clean."), [])
        self.assertEqual(self.hears("We lost 52 to 61 in 2026.", "Is it at 2:30 or at 3:30?"), [])
        self.assertEqual(self.hears("Who took the ladder?"), [])

    def test_one_line_that_nobody_would_say(self):
        for line, why in (("Oh, you're back.", 'says "you\'re back"'),
                          ("Good to see you, I was just looking for somebody.", 'says "good to see you"'),
                          ("We had fifteen people \u2014 now it's four.", "nobody talks like that"),
                          ("I was going to tell you about the time when we all went to the lake and nobody had brought anything to eat at all for lunch.", "letters long")):
            with self.subTest(line=line):
                (said, about), = self.hears(line)
                self.assertIn(why, said)
                self.assertTrue(said.startswith("island.py line 12 "), said)
                self.assertEqual(about, line)

    def test_too_many_boxes_in_a_row(self):
        three = ["One of them is loose.", "I think it's the left one.", "Don't lean on it."]
        self.assertEqual(self.hears(*three[:2]), [])
        # the host says who he is in the first year, and that takes one box more
        folder = self.island(WHOLE % ({1: three, 2: three[:2], 3: three[:2], 4: three[:2]}, ["Mondays."]))
        self.assertEqual(talk.wrong(folder), [])
        (said, _), = self.hears(*three, "And don't look down.")
        self.assertIn("is the first of 4 boxes in a row", said)

    def test_years_and_scores_are_for_the_board(self):
        lines = ["We won 61 to 52 on Friday.", "I started here in 2019."]
        years = {1: lines, 2: ["It was 48 to 47 last time.", "That was in 2024."], 3: ["Hold this."], 4: ["Hold this."]}
        self.assertEqual(len([w for w in talk.wrong(self.island(WHOLE % (years, ["Mondays."]))) if "one of 4 lines with a year" in w["say"]]), 4)
        self.assertEqual(self.hears(*lines), [])
        self.assertEqual(self.hears("Who took the ladder?", board=lines + ["Tryouts are on November 15, 2027."]), [])
        # nobody can read it when it doesn't fit
        self.assertIn("letters long", self.hears("Who took the ladder?", board=["Mondays " * 20])[0][0])

    def test_nobody_shouts_all_the_time(self):
        loud = ["Everybody was looking at you up there!", "Our bus was so loud on the way home!", "That one was really close to the wall!"]
        years = {1: loud[:2], 2: ["Hold this."], 3: ["Hold this."], 4: ["Hold this."]}
        self.assertEqual(talk.wrong(self.island(WHOLE % (years, ["Mondays."]))), [])
        years[2] = loud[2:]
        self.assertEqual(len([w for w in talk.wrong(self.island(WHOLE % (years, ["Mondays."]))) if "one of 3 lines with an exclamation mark" in w["say"]]), 3)

    def test_everybody_may_say_talk_to_me(self):
        self.assertEqual(self.hears("That didn't work. Talk to me when you want to try it again."), [])

    def test_a_line_may_explain_something(self):
        self.assertEqual(self.hears("Hi, I'm Maya. Welcome to the lake club, we clean the beach once a month.", "It's windy today, so everything flew into the trees."), [])

    def test_a_line_that_goes_wrong_on_a_photo_of_the_screen(self):
        for line, word in (("I see you shooting on the roof all the time.", "shooting"), ("My arm's kind of dead already.", "dead"), ("At a contest you're alone with a judge.", "alone with"),
                           ("Were you on the black team?", "black team"), ("If you touch somebody, don't say sorry.", "touch somebody"), ("Can I be the one on top?", "one on top")):
            with self.subTest(line=line):
                (said, about), = self.hears(line)
                self.assertIn('says "%s", and that could be read badly away from the game.' % word, said)
                self.assertEqual(about, line)
        for line in ("Don't shoot the ball yet.", "Is your phone dead?", "Whose black hoodie is this?", "Who's doing shot put?", "Don't touch the light.", "Nothing counts until she touches her cap."):
            with self.subTest(line=line):
                self.assertEqual(self.hears(line), [])
        # the cards and signs of the game, and what's in island.json
        folder = self.island((WHOLE % (["Who took the ladder?"], ["Mondays."])) + '\nNothing.how = "Run, and shoot before the horn."\n', about="We shoot free throws.",
                             badges={"maya-1": "Roof Shootout"})
        self.assertEqual([w["line"] for w in talk.wrong(folder)], ["Roof Shootout", "Run, and shoot before the horn."])

    def test_two_islands_never_say_the_same(self):
        pump.load("basketball")
        line = next(text for who, _, _, piece in talk.heard() for text in piece if who == "host" and len(text.split()) > talk.SAME)
        self.assertIn("somebody on basketball says that too", self.hears(line)[0][0])

    def test_a_question_in_island_json_is_not_something_people_say(self):
        folder = self.island(WHOLE % (["Hi."], ["Mondays, room 206."]), **manifest.questions("club", "Maya", 4, "maya"))
        self.assertEqual((talk.harbor(folder), [text for text in talk.written(folder) if manifest.QUESTION.match(text)]), ([], []))

    def test_what_the_harbor_calls_over_to_him_counts_too(self):
        two = ["I was at the game, and you were great.", "I saw your boat, and it was fast.", "I heard the song, and I liked it."]
        folder = self.island(WHOLE % (["Who took the ladder?"], ["Mondays."]), people_say={"great": two, "rough": "Good job out there."})
        said = {w["line"]: w["say"] for w in talk.wrong(folder)}
        self.assertEqual(set(said), {"Good job out there."})
        self.assertRegex(said["Good job out there."], r'^island\.json line \d+ says "good job"')
        self.assertIn("  great, year 2   I saw your boat, and it was fast.", talk.told(folder))

    def test_a_thing_does_not_say_its_own_name_twice(self):
        folder = self.island(WHOLE % (["Who took the ladder?"], ["Mondays."]) + '''

@on_talk("poster_1")
def poster():
    yield say("PUFFS. November 21, 2024.", who="poster_1")


@on_talk("the_bench")
def bench():
    yield say("Somebody wrote on it.", who="the_bench")
''')
        os.makedirs(os.path.join(folder, "map"))
        with open(os.path.join(folder, "map", "map.json"), "w", encoding="utf-8") as f:
            json.dump({"anchors": [{"name": "poster_1", "label": "Puffs"}, {"name": "the_bench", "label": "the bench"}]}, f)
        self.assertEqual([(w["line"], 'starts with "Puffs"' in w["say"]) for w in talk.wrong(folder)], [("PUFFS. November 21, 2024.", True)])

    def test_again_lost_and_visitor_need_somebody_to_write_them(self):
        folder = self.island('island(host="host", game=Nothing, hello=["Who took the ladder?"], again="One more?")\n')
        self.assertEqual([w["say"] for w in talk.wrong(folder)],
                         ["island.py line 12 leaves out lost and visitor, so the host says the same there as on every other island. Write lines of your own for that."])

    def test_it_asks_until_it_heard_every_answer(self):
        folder = self.island(WHOLE % (["Who took the ladder?"], ["Mondays."]) + '''
person("ana", "boy-hoodie", at=(10, 10))


@on_talk("ana")
def ana():
    if (yield choose(["Yes", "No"], prompt="Are you coming?", who="ana")):
        yield say("Congratulations.", who="ana")
''')
        self.assertEqual([(w["line"], 'says "congratulations"' in w["say"]) for w in talk.wrong(folder)], [("Congratulations.", True)])
        self.assertIn("\nana\n  year 1          Are you coming?\n", talk.told(folder))


if __name__ == "__main__":
    unittest.main()
