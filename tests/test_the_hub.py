"""The hub: what happens when he lands, what everybody at the harbor says, and the ship leaving after a finished year."""
import glob
import json
import os
import unittest

from tests import pump

SAME_YEAR = [
    {"island": "football", "name": "Football", "year": 2, "stars": 3, "says": ["You caught everything.", "I was at Neon Night."]},
    {"island": "chess", "name": "Chess Club", "year": 2, "stars": 0, "says": []},
    {"island": "band", "name": "Band", "year": 1, "stars": 2, "says": ["That was you on the drums, right?"]},
]


class Hub(unittest.TestCase):
    def setUp(self):
        self.manifest = pump.load("the-hub")
        self.people = __import__("people")
        self.heard = __import__("heard")


class TheHub(Hub):

    def lands(self, **run):
        return pump.run("start", pump.answering(**run))

    def test_it_is_the_hub(self):
        self.assertEqual(self.manifest["map"], "hub")
        self.assertIn("start", pump.handlers())

    def test_nobody_says_the_same_sentence_twice_in_four_years(self):
        said = []
        for person in self.people.PEOPLE.values():
            self.assertEqual(len(person.years), 4)
            said += list(person.years) + ([person.tip] if person.tip else [])
        for path in glob.glob(os.path.join(pump.ISLANDS, "*", "island.json")):
            with open(path, encoding="utf-8") as f:
                told = json.load(f).get("people_say", {})
            said += told.get("great", []) + told.get("good", []) + ([told["rough"]] if "rough" in told else [])
        self.assertEqual(sorted(s for s in set(said) if said.count(s) > 1), [])
        for line in said:
            self.assertLessEqual(len(line.split()), 15, line)
            self.assertIn(line[-1], ".?", line)

    def test_landing_never_stops_him_and_leaves_the_view_on_him(self):
        # the trip in already showed him the whole school
        self.assertEqual(set(pump.kinds(self.lands())), {"get", "greet"})

    def test_everybody_has_a_sentence_for_this_year_until_he_has_heard_it(self):
        for year in range(1, 5):
            told = pump.only(self.lands(year=year), "greet")
            self.assertEqual([g["who"] for g in told], self.people.ON_THE_WAY + [n for n in self.people.PEOPLE if n not in self.people.ON_THE_WAY])
            self.assertEqual({g["text"] for g in told}, {p.years[year - 1] for p in self.people.PEOPLE.values()})
        told = pump.only(self.lands(year=2, flags=["heard:guard_2:y2", "heard:guard_3:y1"]), "greet")
        self.assertEqual(len(told), len(self.people.PEOPLE) - 1)
        self.assertNotIn("guard_2", [g["who"] for g in told])

    def test_what_he_did_comes_first_and_clarkes_sentence_is_left_for_clarke(self):
        told = pump.only(self.lands(year=2, news=SAME_YEAR), "greet")
        self.assertEqual([(g["text"], g["flag"]) for g in told[:3]], [
            ("I was at Neon Night.", "told:football:y2"),
            ("How was Chess Club?", "told:chess:y2"),
            ("How was Band?", "told:band:y1"),
        ])
        self.assertEqual(told[0]["who"], self.people.ON_THE_WAY)
        again = pump.only(self.lands(year=2, news=SAME_YEAR, flags=["told:football:y2"]), "greet")
        self.assertEqual(again[0]["flag"], "told:chess:y2")
        did, sentence = self.heard.best(SAME_YEAR, 2)
        self.assertEqual((did["island"], sentence), ("football", "You caught everything."))
        self.assertEqual(self.heard.best(SAME_YEAR[1:2], 2)[1], "I heard you finished Chess Club.")
        self.assertIsNone(self.heard.best(SAME_YEAR, 3))

    def test_whoever_has_a_tip_tells_it_when_he_asks_them(self):
        asked = [h[5:] for h in pump.handlers() if h.startswith("talk:")]
        self.assertEqual(sorted(asked), sorted(n for n, p in self.people.PEOPLE.items() if p.tip))
        for name in asked:
            engine, person = pump.answering(year=3), self.people.PEOPLE[name]
            said = [pump.run("talk:" + name, engine) for _ in range(3)]
            greets = [pump.only(seen, "greet")[0] for seen in said]
            self.assertEqual([g["who"] for g in greets], [name] * 3)
            self.assertEqual([g["text"] for g in greets], [person.tip, person.years[2], person.tip])
            self.assertEqual([a["fact"] for a in pump.only(said[0], "award")], [person.fact] if person.fact else [])

    def test_a_finished_year_sails_home(self):
        self.assertEqual(pump.kinds(self.lands(year=2, flags=["yearbook:y2"]))[-1], "end_run")

    def test_everybody_still_says_hello_when_the_year_is_done(self):
        # Principal Clarke ends it in the mountain
        self.assertEqual(set(pump.kinds(self.lands(year=2, phase="yearbook"))), {"get", "greet"})

    def test_last_years_page_ends_nothing(self):
        self.assertNotIn("end_run", pump.kinds(self.lands(year=2, flags=["yearbook:y1"])))


if __name__ == "__main__":
    unittest.main()
