"""The Panther's Maw: the first day, the start and the end of each year, and what everything in the room does."""
import unittest

from tests import pump
from tests.test_the_hub import SAME_YEAR

ROOM = {"principal_desk", "chart_table", "trophy_wall", "hearth", "counselor", "outfitter", "thor"}
MET = ["maw:founding", "vignette:y1"]
SHOWN_AROUND = MET + ["handbook:granted", "chart:granted"]


def cord(name, progress, earned=False, gpa=False):
    row = {"id": name, "name": name, "earned": earned, "progress": progress, "detail": ""}
    if gpa:
        row["settlesAtGraduation"] = True
    return row


class Student:
    """Plays the room: sets the schedule, passes Advisory and reads the yearbook unless told not to."""

    def __init__(self, sets=True, passes=True, reads=True, **run):
        run.setdefault("flags", [])
        run.setdefault("handle", "Sam")
        run.setdefault("advisory", None if run.get("planned") else "core:y1")
        self.run = dict(pump.FRESH_RUN, **run)
        self.run["flags"] = list(self.run["flags"])
        self.sets, self.passes, self.reads = sets, passes, reads
        self.seen = []

    def __call__(self, intent):
        kind, run = intent["kind"], self.run
        if kind == "get":
            return run[intent["path"]]
        if kind == "set_flag":
            run["flags"].append(intent["flag"])
        if kind == "play":
            if self.passes:
                run["advisory"] = None
                return 3.5
            return None
        if kind == "open" and intent["ui"] == "planner" and self.sets:
            run["planned"] = True
        if kind == "open" and intent["ui"] == "yearbook" and self.reads:
            run["flags"].append("yearbook:y%d" % run["year"])
            run["phase"] = None
        return 0 if kind == "choose" else None

    def does(self, handler):
        self.seen = pump.run(handler, self)
        return self

    def said(self):
        return [i["text"] for i in pump.only(self.seen, "say")]

    def opened(self):
        return [i["ui"] for i in pump.only(self.seen, "open")]

    def led_to(self):
        return [i["to"] for i in pump.only(self.seen, "lead_to")]


class Maw(unittest.TestCase):
    def setUp(self):
        self.manifest = pump.load("panther-maw")
        import lines
        self.lines = lines


class TheRoom(Maw):
    def test_everything_in_it_does_something(self):
        self.assertEqual(self.manifest["map"], "panther-maw")
        self.assertEqual(pump.handlers(), [
            "start", "talk:chart_table", "talk:counselor", "talk:hearth",
            "talk:outfitter", "talk:principal_desk", "talk:trophy_wall"])

    def test_every_name_it_uses_is_on_the_map(self):
        runs = [Student().does("start"), Student(sets=False).does("start"),
                Student(year=2, flags=SHOWN_AROUND, phase="plan").does("start"),
                Student(year=4, flags=SHOWN_AROUND, planned=True, phase="yearbook").does("start"),
                Student(flags=SHOWN_AROUND, cord_board=[]).does("talk:counselor")]
        for run in runs:
            for intent in run.seen:
                for key in ("who", "actor", "to", "at", "anchor"):
                    if intent.get(key) is not None:
                        self.assertIn(intent[key], ROOM)

    def test_the_other_spots(self):
        self.assertEqual(Student().does("talk:outfitter").opened(), ["wardrobe"])
        self.assertEqual(Student().does("talk:trophy_wall").opened(), ["wall"])


class TheFirstDay(Maw):
    def test_he_walks_over_says_hello_and_shows_him_around(self):
        day = Student().does("start")
        kinds = pump.kinds(day.seen)
        self.assertLess(kinds.index("actor_move"), kinds.index("say"))
        self.assertEqual(day.said()[0], "Hi Sam, I'm Principal Clarke.")
        self.assertEqual(day.led_to(), ["hearth", "chart_table"])
        self.assertEqual(day.opened(), ["planner"])
        self.assertEqual(day.said()[-1], self.lines.GO)
        self.assertEqual(day.run["flags"], SHOWN_AROUND)

    def test_only_the_hello_is_a_film(self):
        day = Student().does("start")
        kinds = pump.kinds(day.seen)
        bars = [n for n, i in enumerate(day.seen) if i["kind"] == "movie"]
        self.assertEqual([day.seen[n]["on"] for n in bars], [True, False])
        self.assertLess(bars[1], kinds.index("lead_to"))

    def test_clarke_talks_right_away_and_the_camera_stays_where_it_is(self):
        first = Student().does("start")
        back = Student(year=2, flags=SHOWN_AROUND, phase="plan").does("start")
        for run in (first, back):
            kinds = pump.kinds(run.seen)
            before = run.seen[:kinds.index("say")]
            self.assertNotIn("wait", pump.kinds(before))
            self.assertEqual(pump.only(run.seen, "view"), [])
            self.assertEqual(pump.only(before, "place")[0]["at"], "principal_desk")

    def test_the_top_line_goes_back_to_the_year_at_every_stop(self):
        told = [i["text"] for i in pump.only(Student().does("start").seen, "objective")]
        self.assertEqual(told, ["Follow Principal Clarke.", None] * 2)

    def test_somebody_without_a_name_is_a_panther(self):
        self.assertIn("Hi Panther,", Student(handle=None).does("start").said()[0])

    def test_closing_the_schedule_stops_the_tour_and_setting_it_goes_on(self):
        day = Student(sets=False).does("start")
        self.assertEqual(day.opened(), ["planner"])
        self.assertEqual(day.said()[-1], self.lines.NOT_SET)
        day.sets = True
        day.does("talk:chart_table")
        self.assertEqual(day.opened(), ["planner"])
        self.assertEqual(day.run["flags"], SHOWN_AROUND)

    def test_leaving_advisory_stops_the_tour_and_passing_it_goes_on(self):
        day = Student(passes=False).does("start")
        self.assertEqual(day.said()[-1], self.lines.NOT_PASSED)
        self.assertNotIn("chart:granted", day.run["flags"])
        day.passes = True
        day.does("talk:hearth")
        self.assertEqual(day.said(), [self.lines.GO])
        self.assertIn("chart:granted", day.run["flags"])

    def test_a_reload_picks_up_where_he_was(self):
        day = Student(flags=MET, planned=True, advisory="core:y1").does("start")
        self.assertEqual(pump.only(day.seen, "movie"), [])
        self.assertEqual(day.led_to(), ["hearth"])
        self.assertEqual([i["at"] for i in pump.only(day.seen, "place")][-1], "thor")

    def test_talking_to_him_in_the_middle_goes_on_with_it(self):
        self.assertEqual(Student(flags=MET).does("talk:principal_desk").led_to()[0], "hearth")


class InBetween(Maw):
    def test_walking_back_in_is_quiet(self):
        for phase in ("plan", "core", "class", None):
            back = Student(flags=SHOWN_AROUND, planned=True, phase=phase).does("start")
            self.assertEqual(set(pump.kinds(back.seen)) - {"get"}, {"place"})

    def test_he_says_what_the_year_is_waiting_for(self):
        for phase, line in self.lines.STILL.items():
            now = Student(flags=SHOWN_AROUND, planned=True, phase=phase).does("talk:principal_desk")
            self.assertEqual(now.said(), [line])

    def test_the_schedule_and_the_fire_are_only_that_after_the_first_day(self):
        now = Student(year=2, flags=SHOWN_AROUND, advisory="core:y2")
        self.assertEqual(now.does("talk:chart_table").opened(), ["planner"])
        self.assertEqual(now.said(), [])
        self.assertEqual(now.does("talk:hearth").said(), [])
        self.assertEqual([i["beat"] for i in pump.only(now.seen, "play")], ["core:y2"])
        self.assertEqual(now.does("talk:hearth").said(), [self.lines.ADVISORY_DONE])

    def test_the_counselor_names_the_cord_he_is_closest_to(self):
        def says(*board):
            now = Student(flags=SHOWN_AROUND, gpa=None, cord_board=list(board)).does("talk:counselor")
            # the first time she says hello and what a cord is
            self.assertEqual(now.said(), [self.lines.HI + " " + self.lines.WHAT_CORDS])
            self.assertEqual(Student(flags=SHOWN_AROUND, gpa=4.0, cord_board=list(board)).does("talk:counselor").said(), [self.lines.WHAT_CORDS])
            now.does("talk:counselor")
            self.assertEqual(now.opened(), ["cords"])
            return now.said()

        self.assertEqual(says(cord("Key Club", 0)), [self.lines.NO_CORDS])
        self.assertIn("AP Honors", says(cord("Key Club", 0), cord("AP Honors", .4), cord("AP Capstone", .2))[0])
        self.assertIn("Key Club", says(cord("High Honors", .9, gpa=True), cord("Key Club", .5))[0])
        self.assertIn("High Honors", says(cord("High Honors", .9, gpa=True), cord("Key Club", 0))[0])
        self.assertIn("You got the Key Club cord.", says(cord("Key Club", 1, earned=True), cord("AP Honors", .4))[0])
        self.assertIn("2 cords", says(cord("Key Club", 1, earned=True), cord("AP Honors", 1, earned=True))[0])


class EachYear(Maw):
    def test_a_new_year_starts_with_a_welcome_and_only_once(self):
        for year in (2, 3, 4):
            run = Student(year=year, flags=SHOWN_AROUND, phase="core").does("start")
            self.assertEqual(len(run.said()), 1)
            self.assertIn("Sam", run.said()[0])
            self.assertEqual(run.does("start").said(), [])


class TheEndOfAYear(Maw):
    BOARD = [cord("High Honors", .9, gpa=True), cord("Key Club", .5)]

    def ends(self, handler="start", year=1, **run):
        run.setdefault("cord_board", self.BOARD)
        run.setdefault("flags", SHOWN_AROUND)
        return Student(year=year, planned=True, phase="yearbook", **run).does(handler)

    def test_he_walks_you_to_the_counselor_for_the_yearbook_and_your_cords(self):
        for handler in ("start", "talk:principal_desk"):
            end = self.ends(handler)
            steps = [k for k in pump.kinds(end.seen) if k in ("say", "lead_to", "open", "choose", "enter")]
            self.assertEqual(steps, ["say", "say", "lead_to", "say", "open", "say", "open", "choose", "enter"])
            self.assertEqual(end.led_to(), ["counselor"])
            self.assertEqual(end.opened(), ["yearbook", "cords"])
            self.assertTrue(all(i.get("wait") for i in pump.only(end.seen, "open")))
            self.assertEqual(pump.only(end.seen, "choose")[0]["options"], ["Sail home"])
        self.assertIn("actor_move", pump.kinds(self.ends().seen))

    def test_closing_the_book_early_goes_nowhere_and_he_can_be_asked_again(self):
        end = self.ends(reads=False)
        self.assertEqual(end.opened(), ["yearbook"])
        self.assertNotIn("enter", pump.kinds(end.seen))
        end.reads = True
        self.assertIn("enter", pump.kinds(end.does("talk:principal_desk").seen))

    def test_every_year_has_words_of_its_own(self):
        said = []
        for year in (1, 2, 3, 4):
            end = self.ends(year=year, flags=SHOWN_AROUND + ["maw:counselor"])
            said += end.said()[:3] + [pump.only(end.seen, "choose")[0]["prompt"]]
        self.assertEqual(len(set(said)), len(said) - 1)
        self.assertLess(max(len(line) for line in said), 100)
        self.assertIn("Panther", self.ends(handle=None).said()[0])

    def test_he_heard_about_the_best_thing_of_this_year(self):
        self.assertEqual(self.ends(year=2, news=SAME_YEAR).said()[0], "Hey Sam. You caught everything.")
        self.assertEqual(self.ends(year=2, news=SAME_YEAR[1:]).said()[0], "Hey Sam. I heard you finished Chess Club.")
        self.assertEqual(self.ends(year=3, news=SAME_YEAR).said()[0], "Hey Sam.")

    def test_she_gave_him_advisory_so_the_counselor_only_says_what_a_cord_is(self):
        end = self.ends()
        self.assertEqual(end.said()[2], self.lines.YEARBOOK[1])
        self.assertEqual(end.said()[3], self.lines.WHAT_CORDS + " You're closest to the Key Club cord.")
        again = self.ends(year=2, flags=end.run["flags"])
        self.assertEqual(again.said()[2:], [self.lines.YEARBOOK[2], "You're closest to the Key Club cord."])

    def test_a_senior_hears_what_he_gets_to_wear(self):
        def last(*board):
            return self.ends(year=4, flags=SHOWN_AROUND + ["maw:counselor"], cord_board=list(board))
        self.assertEqual(last(cord("Highest Honors", 1, gpa=True), cord("AP Honors", .4)).said()[-1],
                         "You wore the Highest Honors cord at graduation.")
        self.assertEqual(last(cord("Highest Honors", 1, gpa=True), cord("Key Club", 1, earned=True)).said()[-1],
                         "You wore 2 cords at graduation.")
        none = last(cord("High Honors", .8, gpa=True), cord("AP Honors", .4))
        self.assertEqual(none.opened(), ["yearbook"])
        self.assertIn("enter", pump.kinds(none.seen))


if __name__ == "__main__":
    unittest.main()
