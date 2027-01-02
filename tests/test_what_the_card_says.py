"""What the card after a game says about the next star, and the start sign after a lost round."""
import unittest

from tests import pump


class Points(pump.minigame.Game):
    how = "Get 100 points for a star."
    goals = (100, 200, 300)


def round_of(lost=0, **given):
    game = Points(1)
    for name, value in given.items():
        setattr(game, name, value)
    game._easier(lost)
    game._begin()
    return game


def ends(game, *scores):
    for score in scores:
        game.score = score
        game._reached()
    game.finish("Done")
    return game._end


class TheNextStar(unittest.TestCase):
    def test_it_is_the_one_after_the_stars_he_has_also_when_he_lost_points(self):
        self.assertEqual(ends(round_of(), 120, 40)["next"], 200)
        self.assertEqual(ends(round_of(), 320, 290)["next"], None)
        self.assertEqual(ends(round_of(), 40)["next"], 100)

    def test_without_a_star_it_says_what_the_first_one_costs_next_time(self):
        self.assertEqual(ends(round_of(), 40)["cheaper"], 80)
        self.assertEqual(ends(round_of(1), 40)["cheaper"], 60)
        self.assertNotIn("cheaper", ends(round_of(2), 40))
        self.assertNotIn("cheaper", ends(round_of(), 120))

    def test_somebody_who_has_a_star_already_pays_the_full_price(self):
        before, now = round_of(), round_of()
        ends(before, 120)
        now._before = before
        self.assertNotIn("cheaper", ends(now, 40))

    def test_a_worse_round_says_that_his_stars_stay(self):
        before, now, later = round_of(), round_of(), round_of(_had=2)
        ends(before, 120)
        now._before = before
        self.assertEqual(["Your best round counts, so you keep your star."], ends(now, 40)["lines"])
        card = ends(later, 120)
        self.assertEqual(["Your best round counts, so you keep your 2 stars."], card["lines"])
        self.assertEqual([], ends(round_of(_had=1), 120)["lines"])
        self.assertNotIn("cheaper", ends(round_of(_had=1), 40))

    def test_a_game_can_have_prices_of_its_own(self):
        self.assertEqual([round_of(lost, first_star=(90, 85, 85)).goals[0] for lost in range(4)], [100, 90, 85, 85])


class TheStartSign(unittest.TestCase):
    def test_every_number_on_it_is_the_one_he_needs_this_time(self):
        self.assertEqual([(round_of(lost)._card()["how"], round_of(lost)._card()["cheaper"]) for lost in range(3)], [
            ("Get 100 points for a star.", None), ("Get 80 points for a star.", 80), ("Get 60 points for a star.", 60)])


class JustOne(unittest.TestCase):
    def test_one_of_something_has_no_s(self):
        one = pump.minigame._just_one
        for line, right in (
            ("You fed 1 people. Well done.", "You fed 1 person. Well done."), ("1 windows woke up.", "1 window woke up."), ("1 lamps are on.", "1 lamp is on."),
            ("You got 1 points!", "You got 1 point!"), ("You made 1 catches.", "You made 1 catch."), ("1 loaves", "1 loaf"), ("1 dishes", "1 dish"), ("1 of 18 lamps are on.", "1 of 18 lamps are on."), ("You fed 11 people.", "You fed 11 people."), ("1 was enough", "1 was enough"),
        ):
            self.assertEqual(one(line), right)


class TheCounselor(unittest.TestCase):
    def setUp(self):
        pump.load("panther-maw")
        import counselor
        self.about = counselor.about

    def row(self, name, progress, in_reach=True, detail="", gpa=False):
        return {"id": name.lower().replace(" ", "-"), "name": name, "earned": False, "progress": progress, "in_reach": in_reach, "detail": detail, "settlesAtGraduation": gpa}

    def test_she_never_names_a_cord_he_can_not_get_any_more(self):
        honors, ready = self.row("High Honors", 0.56, False, "1.95 of 3.5", True), self.row("Career Readiness", 0.5, True, "1 of 2 credits")
        self.assertEqual(self.about([honors, ready]), "You're closest to the Career Readiness cord. You have 1 of 2 credits.")
        self.assertIn("Two CTE classes", self.about([honors, dict(ready, progress=0)]))
        self.assertNotIn("closest", self.about([honors, dict(ready, in_reach=False)]))


class TheReportCard(unittest.TestCase):
    def test_a_near_miss_reads_like_one_and_the_first_star_is_a_c(self):
        game = round_of()
        ends(game, 79)
        self.assertEqual(55, pump.grape._percent(game))
        self.assertIn("You got 79 points and needed 100 for a C.", pump.grape._missed(game, True))
        self.assertIn("needed 100. Next", pump.grape._missed(game))
        close = round_of()
        ends(close, 99)
        self.assertEqual(59, pump.grape._percent(close))
        one = round_of()
        ends(one, 1)
        self.assertIn("You got 1 point and", pump.grape._missed(one))

