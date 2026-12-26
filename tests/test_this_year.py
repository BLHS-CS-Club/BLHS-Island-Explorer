"""tools/this_year.py, which finds the names, rooms and times that are different every school year, and the words in { } for them."""
import json
import os
import shutil
import tempfile
import unittest

import vine
from tests import pump
from tools import errors, manifest, this_year

LATER = "2027-09-10"

# the island, the text somebody typed, and the same one with the words
WRITTEN_OUT = (
    ("band", "Band Club meets on Tuesdays from 2:30 to 3:30 in room 506.", "Band Club meets on {days} from {time} in {where}."),
    ("band", "Come to Room 506 on a Tuesday at 2:30.", "Come to {where} on {a day} at {start time}."),
    ("band", "Talk to Mr. Cain.", "Talk to {host}."),
    ("band", "Its adviser is Brandon Cain.", "Its adviser is {who}."),
    ("band", "I've had worse Tuesdays.", "I've had worse {days}."),
    ("band", "Choir Club is in room 505 on Mondays and Tuesdays.", "Choir Club is in {where of choir-club} on {days of choir-club}."),
    ("spanish", "International Club: room 455, one Monday a month, 2:30 to 3:30.", "International Club: {where of international-club}, {days of international-club}, {time of international-club}."),
    ("culinary-arts", "FCCLA meets on Tuesdays and Thursdays at 2:30 in room 104.", "FCCLA meets on {days of fccla} at {start time of fccla} in {where of fccla}."),
    ("deca", "DECA meets on Thursdays in the 200 Flex.", "DECA meets on {days} in {where}."),
    ("deca", "Ask Mr. Wolff when the next contest is.", "Ask {host} when the next contest is."),
    ("asb", "Ask Heather Kellington or Patrick Bradley.", "Ask {who}."),
    ("asb", "The ASB card costs $45.", "The ASB card costs {asb price}."),
    ("hosa", "Ms. Martinez is there on Fridays.", "{host} is there on {days}."),
    ("tennis", "Damon DeLapp coaches the boys, and Kyle Barry coaches the girls.", "{who} coaches the boys, and {who of girls-tennis} coaches the girls."),
    ("track-field", "The head coach is Brooke Wilson.", "The head coach is {who}."),
    ("the-hub", "Principal Clarke wants to see you.", "{principal} wants to see you."),
    ("the-hub", "Call the office at 253-891-5700.", "Call the office at {office}."),
)
# what stays the way it is
FINE = (
    ("band", "The classes are during the school day."),
    ("band", "Mr. Cain has taught here since 2015."),
    ("band", "\"We played it twice.\" Mr. Cain, June 2025"),
    ("band", "Advisory is on Tuesdays, and school starts late then."),
    ("band", "Room 104 smells like cookies."),
    ("game-book-club", "Board games, video games and books from the library, all in one club."),
    ("panther-crue", "Mike Olson helps with the donuts."),
    ("chess-club", "We meet on Fridays in room 212 with Mr. Smith."),
    ("track-field", "Wilson! Over here!"),
    ("asb", "The parade starts at 104th Street."),
)


class WrittenOut(unittest.TestCase):
    def test_what_gets_a_word(self):
        for own, text, right in WRITTEN_OUT:
            with self.subTest(text=text):
                self.assertEqual(this_year.better(text, own)[0], right)
                self.assertIn("so write this: %s" % json.dumps(right), this_year.wrong(text, own))
                self.assertIsNone(this_year.wrong(right, own))

    def test_the_words_say_the_same_thing(self):
        # only the ones where somebody wrote it a little differently than the list
        other = ("Come to Room 506", "the 200 Flex", "Heather Kellington or", "Ms. Martinez", "253-891")
        for own, text, right in WRITTEN_OUT:
            if not any(o in text for o in other):
                with self.subTest(text=text):
                    this_year.tell(own)
                    self.assertEqual(vine._filled(right), text)

    def test_what_stays(self):
        for own, text in FINE:
            with self.subTest(text=text):
                self.assertIsNone(this_year.wrong(text, own))

    def test_the_sentence_somebody_reads(self):
        for own, text, says in (
                ("band", "Talk to Mr. Cain.", 'has Mr. Cain in it, and that can be somebody else next school year, so write this: "Talk to {host}."'),
                ("band", "We're in room 506.", 'has room 506 in it, and that can be another one next school year, so write this: "We\'re in {where}."'),
                ("band", "Tuesdays in room 506.", 'has Tuesdays and room 506 in it, and those can be different next school year, so write this: "{days} in {where}."'),
                ("band", "Mr. Cain won it with twenty people.", 'has Mr. Cain in it, and that can be somebody else next school year, so write this: "{host} won it with twenty people." '
                                                               "If it's about something that's over, write in which year that was."),
                ("panther-media", "Mondays from 2:30 to 3:00 in room 302.", 'has Mondays, 2:30 and room 302 in it, and those can be different next school year, so write {when} for when it is. '
                                                                           'That\'s "Mondays, 2:30 to 3:00, and Thursdays, 2:30 to 3:30".'),
                ("band", "We're in {room}.", None),
                ("band", "Talk to {hots}.", "has {hots} in it, and that has to be {host}."),
                ("band", "We meet {days of bandclub}.", 'has {days of bandclub} in it, and this-year.json has nothing called "bandclub".'),
                ("ap-human-geo", "We meet {days}.", "has {days} in it, but this-year.json has no day for this island, so write it out."),
                ("track-field", "We're in {where}.", "has {where} in it, but this-year.json has no room for this island, so write it out.")):
            with self.subTest(text=text):
                self.assertEqual(this_year.wrong(text, own), says)


class InTheFiles(unittest.TestCase):
    def test_a_line_of_python(self):
        code = 'from vine import say\n\n\ndef a(name, host):\n    """Mr. Cain is in room 506."""\n    yield say("Talk to Mr. Cain.")\n    yield say(f"Hi {name}, I\'m Mr. Cain.")\n    yield say("Hi {}, I\'m Mr. Cain.".format(name))\n'
        self.assertEqual([(line, said.rpartition(", so write this: ")[2]) for line, said in sorted(this_year.in_python(code, "band"))],
                         [(6, '"Talk to {host}."'), (7, "{{host}}"), (8, "{{host}}")])

    def test_one_brace_in_a_text_with_an_f(self):
        self.assertEqual(this_year.in_python('def a(name):\n    yield say(f"Hi {name}, I\'m {host}.")\n', "band"),
                         [(2, "has an f in front of the text, so write {{host}} with two of them.")])
        self.assertEqual(this_year.in_python('def a(host):\n    yield say(f"I\'m {host}.")\n', "band"), [])

    def test_nobody_touches_what_the_club_president_says(self):
        code = 'yield say("We\'re in 305 on Wednesdays after school, and it\'s in room 305.")\n'
        self.assertEqual(this_year.in_python(code, "cs-club"), [])

    def test_it_can_write_them_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "band")
            shutil.copytree(os.path.join(pump.REPO, "islands", "band"), folder, ignore=shutil.ignore_patterns("art", "map", "pictures", "__pycache__"))
            for name in ("island.json", "island.py"):
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8", newline="") as f:
                    was = f.read()
                this_year.tell("band")
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(this_year._WORD.sub(lambda m: vine._word(m[1]) or m[0], was))
                with self.subTest(file=name):
                    self.assertTrue(list(errors.written_out(folder)))
                    self.assertGreater(this_year.write(folder, "band"), 0)
                    with open(path, encoding="utf-8", newline="") as f:
                        self.assertEqual(f.read(), was)
            self.assertEqual(list(errors.written_out(folder)), [])

    def test_a_room_belongs_with_when_it_meets(self):
        said = {"about": "You cook for everybody in room 104.", "facts": {"when": {"text": "Tuesdays in {where}.", "source": "x"}}}
        self.assertEqual(this_year.in_json(said, "x/island.json", "culinary-club"), ['"about" in x/island.json has a room or a time in it, and that belongs in "when" of "facts".'])


class EveryIsland(unittest.TestCase):
    """Nobody goes through the islands every summer, so one line in this-year.json has to be enough."""

    def folders(self):
        return manifest.islands() + [os.path.join(pump.REPO, "examples", "skeleton")]

    def test_nothing_is_written_out(self):
        for folder in self.folders():
            with self.subTest(island=os.path.basename(folder)):
                self.assertEqual(list(errors.written_out(folder)), [])

    def said(self, folder, day=None):
        """Everything the game gets from an island, in every year."""
        root, name = os.path.split(folder)
        pump.load(name, root, day)
        out = [json.dumps(pump.run(key, pump.answering(year=year)), default=str) for key in pump.handlers() for year in (1, 2, 3, 4)]
        isle = manifest.read(folder)
        this_year.tell(manifest.wants(isle.folder, isle.said).own)
        return out + [vine._fill_in(text) for _, text in this_year.json_texts(isle.said)]

    def test_no_word_is_left_on_the_screen(self):
        for folder in self.folders():
            for day in None, LATER:
                with self.subTest(island=os.path.basename(folder), day=day):
                    self.assertEqual([t for t in self.said(folder, day) if this_year._WORD.search(t)], [])

    def test_a_new_coach_is_one_line(self):
        self.addCleanup(this_year.YEAR["teams"]["football"].__setitem__, "coach", this_year.YEAR["teams"]["football"]["coach"])
        folder = os.path.join(pump.REPO, "islands", "football")
        this_year.YEAR["teams"]["football"]["coach"] = "Coach Rosa Diaz"
        said = "\n".join(self.said(folder))
        self.assertIn("Coach Diaz", said)
        self.assertNotIn("Bruce", said)


class WhenTheYearIsOver(unittest.TestCase):
    """The club can be in another room by then, and a freshman who goes to the old one finds nobody."""

    def on(self, day, text, own="band"):
        this_year.tell(own)
        vine._day = day
        self.addCleanup(setattr, vine, "_day", None)
        return vine._fill_in(text)

    def test_the_last_day_and_the_one_after(self):
        text = "Ask {host}. Band Club meets {days} in {where}."
        self.assertEqual(self.on(this_year.YEAR["until"], text), "Ask Mr. Cain. Band Club meets Tuesdays in room 506.")
        self.assertEqual(self.on(LATER, text), "Ask Mr. Cain.")

    def test_a_room_somebody_wrote_out(self):
        self.assertEqual(self.on(LATER, "You can bring a friend. We're in room 212."), "You can bring a friend.")
        self.assertEqual(self.on(LATER, "We meet Fridays at 2:30. You can bring a friend."), "You can bring a friend.")

    def test_somebody_still_says_something(self):
        self.assertEqual(self.on(LATER, "We meet {days} in {where}."), "Ask at the office when it meets.")
        # that's a sign, and not somebody who talks
        self.assertEqual(self.on(LATER, "{where}"), "")

    def test_a_season_comes_back_every_year(self):
        self.assertEqual(self.on(LATER, "Football {when}.", "football"), "Football starts in August, and the playoffs can go into December.")


if __name__ == "__main__":
    unittest.main()
