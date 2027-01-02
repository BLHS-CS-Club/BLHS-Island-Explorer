"""Every island made with island(): what the host says, what the game pays, and what the people around it say."""
import glob
import os
import unittest

from tests import pump
from tests.pump import answering, only
from tools import errors


def there(root):
    """The folders with an island in them. Other tests put one of their own in there for a moment, and those start with tmp."""
    return [f for f in sorted(map(os.path.dirname, glob.glob(os.path.join(root, "*", "island.py")))) if not os.path.basename(f).startswith("tmp")]


def made_with_island():
    out = []
    for path in [os.path.join(f, "island.py") for f in there(pump.ISLANDS)]:
        with open(path, encoding="utf-8") as f:
            if "from grape import island" in f.read():
                out.append(os.path.basename(os.path.dirname(path)))
    return out


def flags(*names):
    return ["stars:" + n for n in names]


class WhatTheGameDoesNotHave(unittest.TestCase):
    """The words the small python in the game doesn't know, names that aren't there, and what it leaves out without saying so: fields in the wrong place and years nobody gets to play."""

    def test_nobody_uses_it(self):
        for folder in [f for root in pump.ROOTS for f in there(root)]:
            with self.subTest(island=os.path.basename(folder)):
                self.assertEqual([e["say"] for e in list(errors.too_big(folder)) + errors.unheard(folder)], [])


class SomebodyWhoKeepsLosing(unittest.TestCase):
    """A teacher got stuck on one game and couldn't finish the year. Now nobody has to win to go on."""

    def talks(self, island, engine):
        pump.load(island)
        return pump.run("talk:host", engine)

    def test_the_first_star_gets_cheaper_and_the_others_do_not(self):
        goals = []
        for tried in ([], ["tried:y1"], ["tried:y1", "tried:y1:2"]):
            seen = self.talks("theatre", answering(flags=tried))
            game = only(seen, "minigame")[0]["game"]
            self.assertEqual(game.lost_rounds, len(tried))
            goals.append(game.goals)
        self.assertGreater(goals[0][0], goals[1][0])
        self.assertGreater(goals[1][0], goals[2][0])
        self.assertEqual({tuple(g[1:]) for g in goals}, {tuple(goals[0][1:])})

    def test_somebody_with_a_star_plays_the_same_game_as_everybody(self):
        seen = self.talks("theatre", answering(flags=["tried:y1", "tried:y1:2", "stars:y1:1"]))
        self.assertEqual(only(seen, "minigame")[0]["game"].lost_rounds, 0)

    def test_a_class_asks_before_the_next_round_when_he_lost_twice(self):
        run = {"flags": ["tried:y1", "tried:y1:2"], "rank": {"taken": 0, "picked": True, "course": "theatre"}}
        seen = self.talks("theatre", answering(choices=[1], **run))
        self.assertEqual(only(seen, "choose")[0]["options"], ["Try again", "Keep the F and move on"])
        self.assertEqual(only(seen, "minigame"), [])
        self.assertTrue(only(seen, "award")[0]["move_on"])
        self.assertEqual(len(only(self.talks("theatre", answering(**run)), "minigame")), 1)

    def test_whoever_walks_out_of_the_third_round_gets_asked_too(self):
        run = {"stars": None, "flags": ["tried:y1", "tried:y1:2"], "rank": {"taken": 0, "picked": True, "course": "theatre"}}
        seen = self.talks("theatre", answering(choices=[0, 1], **run))
        self.assertEqual(only(seen, "choose")[-1]["options"], ["Later", "Keep the F and move on"])
        self.assertTrue(only(seen, "award")[0]["move_on"])
        self.assertEqual(only(self.talks("theatre", answering(choices=[0, 0], **run)), "award"), [])

    def test_the_arrow_goes_away_when_he_keeps_the_f_on_his_report_card(self):
        engine = answering(stars=0, rank={"taken": 0, "picked": True, "course": "theatre"})
        seen = self.talks("theatre", lambda intent: "kept" if intent["kind"] == "award" else engine(intent))
        self.assertEqual(len(only(seen, "minigame")), 1)
        self.assertIsNone(only(seen, "guide_to")[-1]["anchor"])

    def test_the_pretend_player_tries_again_twice_and_then_he_moves_on(self):
        # every program that plays an island by itself answers the question this way, so none of them plays forever
        for island, rank in (("asb", {}), ("spanish", {"course": "spanish-1"})):
            with self.subTest(island=island):
                engine, rounds, out = answering(stars=0, rank=dict({"taken": 0, "picked": True}, **rank)), [], []
                for _ in range(6):
                    seen = self.talks(island, engine)
                    rounds.append(len(only(seen, "minigame")))
                    out += [i for i in only(seen, "award") if i.get("move_on")]
                    if out:
                        break
                self.assertEqual(rounds, [1, 1, 1, 1, 0] if rank else [1, 3])
                self.assertEqual(len(out), 1)
                # it's behind him now, so he plays again without a question
                self.assertEqual(only(self.talks(island, engine), "choose"), [])

    def test_nobody_gets_asked_again_when_it_is_behind_him(self):
        run = {"flags": ["tried:y1", "tried:y1:2"], "rank": {"taken": 0, "picked": True, "done": True}}
        self.assertEqual(only(self.talks("key-club", answering(stars=0, **run)), "choose"), [])
        self.assertEqual(only(pump.run("start", answering(**run)), "objective"), [])


class EveryIsland(unittest.TestCase):
    def each(self):
        for name in made_with_island():
            with self.subTest(island=name):
                self.manifest = pump.load(name)
                yield name

    def talk(self, **run):
        return pump.run("talk:host", answering(**run))

    def test_landing_points_him_at_the_host_until_it_is_done(self):
        for _ in self.each():
            seen = pump.run("start", answering())
            self.assertTrue(only(seen, "objective")[0]["text"].endswith("."))
            self.assertEqual(only(seen, "guide_to")[0]["anchor"], "host")
            for run in ({"flags": flags("y1:2")}, {"rank": {"taken": 0, "picked": False}}):
                self.assertEqual(only(pump.run("start", answering(**run)), "objective"), [])

    def test_the_first_year_pays_stars_and_a_badge_and_ends_with_nothing_left_to_do(self):
        for _ in self.each():
            seen = self.talk()
            self.assertEqual(only(seen, "minigame")[0]["game"].level, 1)
            award, = only(seen, "award")
            self.assertEqual((award["programme"], award["stars"]), (self.manifest["programme"], 3))
            self.assertEqual(only(seen, "set_flag")[0]["flag"], "stars:y1:3")
            self.assertEqual(seen[-1]["kind"], "say")
            self.assertIsNone(only(seen, "objective")[-1]["text"])
            # the arrow is gone before his card comes up
            kinds = pump.kinds(seen)
            self.assertLess(kinds.index("objective"), kinds.index("award"))

    def test_every_year_is_the_next_level_with_its_own_words_and_badge(self):
        for _ in self.each():
            said, badges, years = set(), [], len(self.manifest["content"]["stickers"])
            # a class you can only take once has one badge
            if years == 1:
                continue
            # chemistry and ap chemistry are two years, and nobody comes back for a third one
            for year in range(1, 6 if years == 4 else years + 1):
                seen = self.talk(year=min(year, 4), rank={"taken": year - 1, "picked": True})
                self.assertEqual(only(seen, "minigame")[0]["game"].level, min(4, year))
                if year < 5:
                    said.add(tuple(i["text"] for i in only(seen, "say")))
                    badges.append(only(seen, "award")[0]["sticker"])
            self.assertEqual(len(said), years)
            self.assertEqual(sorted(badges), sorted(self.manifest["content"]["stickers"]))

    def test_no_stars_pays_nothing_and_walking_out_says_nothing(self):
        for _ in self.each():
            lost, left = self.talk(stars=0), self.talk(stars=None)
            for seen in (lost, left):
                self.assertEqual(only(seen, "award"), [])
            self.assertEqual([i["flag"] for i in only(lost, "set_flag")], ["tried:y1"])
            self.assertEqual(only(left, "set_flag"), [])
            self.assertEqual(len(only(lost, "say")), len(only(left, "say")) + 1)

    def test_whoever_left_the_game_only_hears_what_to_do_when_he_comes_back(self):
        for _ in self.each():
            first, second = [[i["text"] for i in only(self.talk(stars=None), "say")] for _ in range(2)]
            self.assertEqual(second, first[-1:])

    def test_he_hears_something_new_when_he_comes_back_without_a_star(self):
        for name in self.each():
            if name == "atc":
                continue  # those are the president's own words
            for year in (1, 2, 3, 4):
                # after the second one he goes on without a star
                engine = answering(stars=0, choices=[1], year=year, rank={"taken": year - 1, "picked": True})
                # and the first time the last thing is that he can come back
                first, second = [i["text"] for i in only(pump.run("talk:host", engine), "say")][:-1], [i["text"] for i in only(pump.run("talk:host", engine), "say")]
                self.assertFalse(set(first) & set(second))
                self.assertGreaterEqual(len(second), 1)
                for line in second:
                    self.assertLessEqual(len(line), 130)

    def test_whoever_loses_twice_can_go_on_without_a_star(self):
        for name in self.each():
            engine = answering(stars=0, choices=[1])
            first, second = pump.run("talk:host", engine), pump.run("talk:host", engine)
            self.assertEqual(only(first, "choose"), [])
            self.assertEqual(only(second, "choose")[0]["options"], ["Try again", "Move on without a medal"])
            self.assertEqual(only(second, "award"), [{"kind": "award", "programme": self.manifest["programme"], "move_on": True}])
            # nothing points at the host any more
            self.assertIsNone(only(second, "guide_to")[-1]["anchor"])
            self.assertIsNone(only(second, "objective")[-1]["text"])

    def test_nobody_tells_a_senior_about_next_year(self):
        for _ in self.each():
            for taken in range(4):
                for line in only(self.talk(year=4, rank={"taken": taken, "picked": True}), "say"):
                    self.assertNotIn("next year", line["text"].lower().replace("the next year", ""))
                    self.assertLessEqual(len(line["text"]), 130)

    def test_playing_again_only_counts_when_it_went_better(self):
        for _ in self.each():
            for before, now, pays in ((1, 3, True), (2, 2, False), (3, 1, False)):
                seen = self.talk(flags=flags("y1:%d" % before), stars=now)
                self.assertEqual(only(seen, "say"), [])
                awards = only(seen, "award")
                self.assertEqual(len(awards), int(pays))
                if pays:
                    self.assertIsNone(awards[0].get("sticker"))
            self.assertEqual(only(self.talk(flags=flags("y1:3"), choices=[1]), "minigame"), [])

    def test_last_years_stars_do_not_finish_this_year(self):
        for _ in self.each():
            seen = self.talk(year=2, flags=flags("y1:3"), rank={"taken": 1, "picked": True})
            self.assertEqual(only(seen, "minigame")[0]["game"].level, 2)

    def test_somebody_who_did_not_pick_it_only_gets_told_so(self):
        for _ in self.each():
            self.assertEqual(pump.kinds(self.talk(rank={"taken": 0, "picked": False})), ["get", "get", "get", "say"])

    def test_the_notice_board_has_something_to_say(self):
        for name in self.each():
            if name == "atc":
                continue  # the club has medals to read, and test_the_club.py reads them
            lines = only(pump.run("talk:the_board", answering()), "say")
            self.assertGreaterEqual(len(lines), 2)
            for line in lines:
                self.assertEqual(line["who"], "the_board")
                self.assertLessEqual(len(line["text"]), 130)

    def test_there_is_a_host_to_talk_to_and_a_board_to_read(self):
        for name in self.each():
            self.assertIn("talk:host", pump.handlers())
            self.assertIn("talk:trophies" if name == "atc" else "talk:the_board", pump.handlers())

    def test_no_line_from_a_host_is_too_long_for_the_box(self):
        for _ in self.each():
            for year in (1, 2, 3, 4):
                for stars in (3, 0):
                    for line in only(self.talk(year=year, stars=stars, rank={"taken": year - 1, "picked": True}), "say"):
                        self.assertLessEqual(len(line["text"]), 130)


if __name__ == "__main__":
    unittest.main()
