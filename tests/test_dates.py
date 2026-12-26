"""tools/dates.py, which finds the sentences that are going to be wrong one day, and what islands say after that day."""
import os
import unittest
from datetime import date

import vine
from tests import pump
from tools import dates, manifest

NOW = date(2026, 12, 24)
TOP = "from grape import island\nfrom vine import choose, get, log, say, set_flag, until\n"

# the text, the words that are the date in it, and the last day it's true
AHEAD = (
    ("The play is on April 16.", "April 16", "2027-04-16"),
    ("The play is on April 16, 2027.", "April 16, 2027", "2027-04-16"),
    ("Legally Blonde, April 16 to 18, 2027.", "April 16 to 18, 2027", "2027-04-18"),
    ("It's on Apr. 1st and 2nd in Seattle.", "Apr. 1st and 2nd", "2027-04-02"),
    ("We go to Seattle on the 1st of April.", "1st of April", "2027-04-01"),
    ("Sign up by 1/9.", "by 1/9", "2027-01-09"),
    ("Sign up before 1/9/27.", "1/9/27", "2027-01-09"),
    ("The new gym opens in fall 2027.", "fall 2027", "2027-12-31"),
    ("Nationals are in June 2027.", "June 2027", "2027-06-30"),
    ("The parking price for 2026-27 is $64.", "2026-27", "2027-08-31"),
    ("In 2028 the new building is done.", "2028", "2028-12-31"),
    ("The next season starts on Monday, November 15, 2027. The boys play at Sumner on January 6.", "November 15, 2027", "2027-11-15"),
    ("State is from March 3 to 6, 2027, and nationals are on April 23.", "March 3 to 6, 2027", "2027-04-23"),
    ("The game is this Friday.", "this Friday", "2026-12-25"),
    ("Come by next Tuesday.", "next Tuesday", "2026-12-29"),
    ("There's no meeting next week.", "next week", "2027-01-03"),
    ("New in 2026-27, students who did well can be the manager.", "2026-27", "2027-08-31"),
)
# what's true every year, and what's over for good
FINE = ("It opened in 2005.", "Since 2015 there's a new gym.", "In October 2023 he grilled for both teams.", "The team won state in March 2025.",
        "We won 3 games in the 2026 season.", "State in grades, in December 2026. Our average was 3.514!", "Tryouts are in November.",
        "It meets on Tuesdays at 2:20.", "The third Tuesday of the month, room 104.", "You need 24 credits.", "May I sit here?",
        "I got 2048 in that game.", "The record is 2027 points.", "In March 20 people came.", "We marched 12 steps.")


class ADateInASentence(unittest.TestCase):
    def test_what_is_over_one_day(self):
        for text, words, last in AHEAD:
            with self.subTest(text=text):
                self.assertEqual(dates.ahead(text, NOW), (words, last))

    def test_what_stays_true(self):
        for text in FINE:
            with self.subTest(text=text):
                self.assertIsNone(dates.ahead(text, NOW))

    def test_it_is_history_from_the_day_after_it(self):
        for text, _, last in AHEAD[1:3] + AHEAD[7:11]:
            with self.subTest(text=text):
                day = date.fromisoformat(last)
                self.assertIsNotNone(dates.ahead(text, day))
                self.assertIsNone(dates.ahead(text, day + dates.timedelta(1)))

    def test_a_year_is_missing_when_it_has_happened(self):
        self.assertEqual(dates.ahead("We won on October 3.", NOW), ("October 3", None))

    def test_tomorrow_can_be_a_part_of_the_game(self):
        self.assertIsNone(dates.ahead("We're watching film tomorrow.", NOW, talk=True))
        self.assertEqual(dates.ahead("We're watching film tomorrow at 3.", NOW, talk=True), ("tomorrow", "2026-12-25"))
        self.assertEqual(dates.ahead("We're watching film tomorrow.", NOW), ("tomorrow", "2026-12-25"))
        self.assertIsNone(dates.ahead("Fog tonight. Small boats stay in the harbor.", NOW))
        self.assertEqual(dates.ahead("Open mic tonight at 6.", NOW), ("tonight", "2026-12-24"))

    def test_what_is_fine_today_is_fine_in_ten_years(self):
        # nothing that was handed in once can be turned down later, only because time went by
        for text in FINE + tuple(t for t, _, _ in AHEAD):
            was = dates.ahead(text, NOW) is not None
            for year in range(2027, 2037):
                now = dates.ahead(text, date(year, 6, 15)) is not None
                self.assertFalse(now and not was, (text, year))
                was = now


class InPython(unittest.TestCase):
    def only(self, code):
        found = dates.in_python(TOP + code, NOW)
        self.assertEqual(len(found), 1, found)
        return found[0]

    def test_a_line_that_somebody_says(self):
        self.assertEqual(self.only('def a():\n    yield say("The play is this Friday.")\n'), (
            4, 'has this Friday in it, so write until("2026-12-25", "The play is this Friday.", "..."), with what comes after that day where the dots are.'))

    def test_a_line_of_a_list(self):
        self.assertEqual(self.only('BOARD = ["We meet on Tuesdays.", "The play is on April 16."]\n'), (
            3, 'has April 16 in it, so write until("2027-04-16", "The play is on April 16."), and it\'s gone by itself after that day.'))

    def test_a_board_counts_tomorrow_too(self):
        self.assertIn("has tomorrow in it", self.only('island(host="host", board=["We meet tomorrow."])\n')[1])
        self.assertIn("has tomorrow in it", self.only('def a():\n    yield say("We meet tomorrow.", who="the_board")\n')[1])
        self.assertEqual(dates.in_python(TOP + 'island(host="host", hello=["Big game tomorrow."])\n', NOW), [])

    def test_what_is_right(self):
        for code in ('X = until("2027-04-18", "The play is this Friday.", "Ask me about the next play.")\n',
                     'X = [until("2027-04-18", "The play is on April 16."), "We meet on Tuesdays."]\n',
                     'X = until("2027-04-18", "Coming April 16 to 18, 2027.", "It was on stage April 16 to 18, 2027.")\n',
                     'X = until("2027-04-18", ["The play is on April 16."], ["Ask me about the next one."])\n',
                     '"""Open on April 16, 2027."""\nlog("April 16, 2027")\nX = "in-2027"\n',
                     "class A:\n    def b(self):\n        yield self.until(lambda: self.c, 3)\n"):
            with self.subTest(code=code):
                self.assertEqual(dates.in_python(TOP + code, NOW), [])

    def test_an_until_that_is_not_right_yet(self):
        for code, says in (
                ('until("April 18", "a", "b")', 'has until("April 18", ...), and it has to be a day with the year first, like "2027-04-18".'),
                ('until("2027-02-30", "a", "b")', "has until(\"2027-02-30\", ...), and there's no such day."),
                ('until("2027-04-18", "a")', 'has nothing for the day after that, so write that where the dots are: until("2027-04-18", "a", "...")'),
                ('choose([until("2027-04-18", "Yes"), "No"])', 'has nothing for the day after that, so write that where the dots are: until("2027-04-18", "Yes", "...")'),
                ('until("2027-05-18", "It\'s on April 16, 2027.", "b")', 'has a line that\'s over on 2027-04-16, so write until("2027-04-16", "It\'s on April 16, 2027.", "b")'),
                ('[until("2027-04-18", "a"), until("2027-05-18", "b")]', "starts a list that's empty when all of it is over, so add a line that's always true."),
                ('until("2027-04-18", "a", "The next one is on October 2, 2027.")',
                 'has October 2, 2027 in it, so write until("2027-10-02", "The next one is on October 2, 2027.", "..."), with what comes after that day where the dots are.')):
            with self.subTest(code=code):
                self.assertEqual(self.only("X = %s\n" % code), (3, says))


class Until(unittest.TestCase):
    """The word in vine.py, on the last day and on the one after it."""

    def on(self, day, *said):
        vine._day = day
        self.addCleanup(setattr, vine, "_day", None)
        return vine.until(*said)

    def test_the_day_and_the_one_after(self):
        said = ("2027-04-18", "The play is this Friday.", "Ask me about the next play.")
        self.assertEqual([self.on(d, *said) for d in ("2026-12-24", "2027-04-18", "2027-04-19", "2028-01-01")], [said[1], said[1], said[2], said[2]])

    def test_without_an_after_nobody_says_it(self):
        gone = self.on("2027-04-19", "2027-04-18", "The play is this Friday.")
        self.assertEqual((gone, vine.say(gone, who="host"), vine.greet("host", gone)), ("", {"kind": "wait", "ms": 0}, {"kind": "wait", "ms": 0}))

    def test_a_day_nobody_can_read(self):
        for day in ("April 18", "4/18/2027", 2027, "2027-4-18", None):
            with self.assertRaisesRegex(ValueError, 'the last day with the year first, like "2027-04-18"'):
                vine.until(day, "a", "b")

    def test_without_the_game_it_is_the_day_on_this_computer(self):
        self.assertEqual((vine.until(date.today().isoformat(), "a", "b"), vine.until("2020-01-01", "a", "b")), ("a", "b"))


class YearsFromNow(unittest.TestCase):
    """Nobody goes through the islands every week, so whoever says something today still does in a few years, and it isn't over."""

    DAYS = ("2027-09-01", "2030-01-01")

    def said(self, root, name, day):
        """Everything anybody on an island says in his four years, by the spot he walks up to."""
        pump.load(name, root, day)
        out = {}
        for key in [k for k in pump.handlers() if k.startswith("talk:")]:
            out[key] = set()
            for year in 1, 2, 3, 4:
                got = pump.run(key, pump.answering(year=year, rank={"taken": year - 1, "stars": 3, "picked": True}, flags=["stars:y%d:3" % year]))
                out[key] |= {i["text"] for i in got if i["kind"] in ("say", "greet")}
        return out

    def test_everybody_still_has_something_to_say_that_is_true(self):
        for folder in manifest.islands():
            root, name = os.path.split(folder)
            today = self.said(root, name, NOW.isoformat())
            for day in self.DAYS:
                with self.subTest(island=name, day=day):
                    then = self.said(root, name, day)
                    self.assertEqual([k for k in today if today[k] and not then[k]], [], "they have nothing left to say")
                    old = [t for k, said in then.items() for t in said & today[k] if (dates.ahead(t, NOW, talk=True) or ("", "9"))[1] < day]
                    self.assertEqual(old, [], "that's over by then")

    def test_what_the_game_shows_about_an_island(self):
        for folder in manifest.islands():
            if os.path.basename(folder) in manifest.OWN:
                continue
            isle = manifest.read(folder)
            for day in map(date.fromisoformat, self.DAYS):
                with self.subTest(island=isle.folder, day=day):
                    for what, facts in isle.said.get("facts", {}).items():
                        self.assertTrue(dates.still(facts if isinstance(facts, list) else [facts], day), what)
                    report = isle.said.get("extras", {}).get("report", {})
                    if report:
                        self.assertTrue([t for lines in report.values() for t in dates.still(lines, day)])


class EveryLineHasALastDay(unittest.TestCase):
    """The same thing play.py and handing in look at, for the islands, the practice ones and the small games in here."""

    def test_no_date_without_one(self):
        folders = [os.path.join(root, name) for root in pump.ROOTS + (os.path.join(pump.REPO, "template"), os.path.join(pump.REPO, "first"))
                   if os.path.isdir(root) for name in sorted(os.listdir(root)) if os.path.isdir(os.path.join(root, name))]
        self.assertGreater(len(folders), 20)
        for folder in folders:
            for name in sorted(f for f in os.listdir(folder) if f.endswith(".py")):
                with self.subTest(file=manifest.called(folder) + "/" + name), open(os.path.join(folder, name), encoding="utf-8-sig") as f:
                    self.assertEqual(dates.in_python(f.read()), [])


if __name__ == "__main__":
    unittest.main()
