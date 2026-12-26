"""What has to be true about wrestling, without a browser."""
import glob
import math
import os
import random
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pump  # noqa: E402  (needs the path line above)

import minigame  # noqa: E402

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "islands", "wrestling")
WAYS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def begin(year, seed=1):
    random.seed(seed)
    pump.load("wrestling")
    game = __import__("island").season(year)
    pump.begin(game)
    press(game)
    return game


def wait(game, seconds, key=None):
    """That many seconds, with a key held down or with nothing."""
    for step in range(round(seconds * 60)):
        press(game, key)


def press(game, key=None, *events):
    minigame._step(game, {"h": (key,) if key in WAYS or key == "space" else (), "m": WAYS.get(key, (0, 0)), "p": None, "e": [["press", e] for e in events], "n": 1})


def until(game, test, seconds=30, key=None):
    """Goes on until something is true, and says if it ever was."""
    end = game.time + seconds
    while not test() and game.time < end and not game.over:
        press(game, key() if callable(key) else key)
    return bool(test())


def follow(game, moment, most=200):
    """Somebody who does what's right, a sixth of a second after he saw it. Says if the big moment came."""
    seen, was, came = [], None, False
    while not game.over and game.time < most:
        came = came or moment(game)
        # in year 3 there's only one thing to do, so the game itself knows what's right
        now = getattr(game, "now", None) or (game if hasattr(game, "right") else None)
        seen.append(now.right() if now else None)
        key = seen.pop(0) if len(seen) > 10 else None
        press(game, key, *([key] if key in ("space", "up") and was != key else []))
        was = key
    return came


class Everything(unittest.TestCase):
    def test_every_year_is_another_game(self):
        self.assertEqual(4, len({type(begin(year)).__name__ for year in (1, 2, 3, 4)}))

    def test_somebody_who_does_the_right_thing_wins_every_year(self):
        # he sees the lights go on, the snow comes off when the whistle blows, and a fifth banner has his name on it
        moments = {1: lambda game: getattr(game, "night_over", False), 2: lambda game: game.big, 3: lambda game: getattr(game, "gone_", False),
                   4: lambda game: game.darkness == 0 and any(getattr(a, "text", None) == game.name for a in game._all)}
        for year in (1, 2, 3, 4):
            game = begin(year)
            self.assertTrue(follow(game, moments[year]), year)
            self.assertTrue(game.over, year)
            self.assertGreaterEqual(game.stars, 2, (year, game.score))
            self.assertTrue(60 < game.time < 140, (year, game.time))

    def test_somebody_who_does_nothing_gets_nothing_and_it_still_ends(self):
        # tools/lazy.py plays the other years like that
        game = begin(2)
        until(game, lambda: game.over, 220)
        self.assertTrue(game.over)
        self.assertEqual((0, 0), (game.score, game.stars))

    def test_nobody_talks_about_what_somebody_weighs(self):
        for file in glob.glob(os.path.join(HERE, "*.py")) + glob.glob(os.path.join(HERE, "*.json")) + glob.glob(os.path.join(HERE, "*.txt")):
            with open(file, encoding="utf-8") as f:
                text = f.read().lower()
            for word in ("pounds", "weigh", "heavy", "shoot"):
                self.assertNotIn(word, text, file)

    def test_whoever_loses_has_no_name(self):
        # somebody at one of the two schools is called that for sure
        for year in (1, 2, 3, 4):
            game = begin(year)
            wait(game, 6)
            words = [a.text for a in game._all if getattr(a, "text", None) and a.text != game.name]
            self.assertFalse([w for w in words if re.match("[A-Z][a-z]+$", w) and w not in ("Build", "Wheee")], (year, words))

    def test_the_mouse_gets_more_time_than_the_keys(self):
        game = begin(1)
        self.assertEqual(1, game.gives(1))
        game.by_mouse = True
        self.assertGreater(game.gives(1), 1.2)

    def test_there_is_a_badge_for_every_year(self):
        with open(os.path.join(HERE, "island.py"), encoding="utf-8") as f:
            self.assertEqual(4, len(set(re.findall(r'"(wrestling-[a-z-]+)"', f.read()))))


class LightsOut(unittest.TestCase):
    def ready(self, **how):
        """The clock is on, nobody else comes, and one of them stands to his right."""
        game = begin(1)
        fight = game.fight
        self.assertTrue(until(game, lambda: game.clock, 40, lambda: fight.right()))
        for one in fight.ones[:]:
            one.spot, one.act, one.side = 9999, "off", 1
        fight.act, fight.x, fight.way, fight.clock, fight.hops, game.next_one = "", 320, 1, 0, None, lambda: "red-scarf"
        press(game)
        one = fight.add("red-round", 1, x=how.pop("x", 430), **how)
        return game, fight, one

    def test_the_first_ones_go_down_even_when_nobody_presses_anything(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.fight.downs, 12))
        self.assertTrue(until(game, lambda: game.clock, 40))
        self.assertEqual(0, game.fight.lost)

    def test_nobody_loses_while_he_learns_it(self):
        """Also when he runs away, dives to the wrong side or presses everything."""
        for what in ("runs", "mashes", "wrong", "jumps"):
            game, last = begin(1), 0
            while not game.clock and game.time < 60:
                go = game.time > last + 0.5
                last = game.time if go else last
                keys = {"runs": [], "mashes": ["space", "up"], "wrong": ["space"], "jumps": ["up"]}[what] if go else []
                press(game, {"runs": "right", "wrong": "right"}.get(what), *keys)
            self.assertTrue(game.clock, what)
            self.assertEqual((0, True), (game.fight.lost, game.fight.downs > 1), what)
            self.assertLess(game.time, 32, what)

    def test_a_dive_takes_the_legs_of_whoever_stands(self):
        game, fight, one = self.ready()
        was = fight.downs
        press(game, None, "space")
        self.assertTrue(until(game, lambda: one.act == "down", 2))
        self.assertEqual(was + 1, fight.downs)
        # everything went over his back, so they lie behind him
        self.assertLess(one.spot, fight.x)

    def test_nobody_gets_the_legs_of_somebody_who_is_low(self):
        game, fight, one = self.ready(low=True, x=400)
        press(game)
        self.assertEqual("sink", one.act)
        was = fight.downs
        press(game, None, "space")
        wait(game, 0.3)
        self.assertEqual(was, fight.downs)
        self.assertEqual("down", fight.act)

    def test_he_jumps_over_a_dive_and_lands_on_it(self):
        game, fight, one = self.ready(low=True, x=500)
        self.assertTrue(until(game, lambda: one.act == "dive", 4))
        was = fight.downs
        press(game, None, "up")
        self.assertTrue(until(game, lambda: one.act == "down", 1.5))
        self.assertEqual(was + 1, fight.downs)

    def test_whoever_only_stands_there_loses_his_legs(self):
        for low, how in ((False, "spun"), (True, "bowled")):
            game, fight, one = self.ready(low=low, x=500)
            seen, score = [], game.score
            real = fight.loses
            fight.loses = lambda one, what: (seen.append(what), real(one, what))
            self.assertTrue(until(game, lambda: fight.lost, 6))
            self.assertEqual([how], seen)
            self.assertTrue(until(game, lambda: not fight.act, 3))
            self.assertEqual((LINE_OF(game), 0, 0), (game.thor.y, game.thor.z, game.thor.angle))

    def test_a_pin_takes_two_seconds_and_he_can_let_go(self):
        game, fight, one = self.ready()
        press(game, None, "space")
        until(game, lambda: one.act == "down" and one.clock < 1.9, 2)
        hold = {"h": ("space",), "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1}
        minigame._step(game, hold)
        self.assertEqual("pin", fight.act)
        wait(game, 0.5)
        self.assertEqual(("", 0), (fight.act, fight.pins - 0 if fight.act == "pin" else 0))
        was = fight.pins
        minigame._step(game, hold)
        for step in range(125):
            minigame._step(game, dict(hold, e=[]))
        self.assertEqual(was + 1, fight.pins)

    def test_space_kept_down_after_a_dive_goes_on_into_the_pin(self):
        game, fight, one = self.ready()
        was, down = fight.pins, {"h": ("space",), "m": (0, 0), "p": None, "n": 1}
        minigame._step(game, dict(down, e=[["press", "space"]]))
        for step in range(180):
            minigame._step(game, dict(down, e=[]))
        self.assertEqual(was + 1, fight.pins)
        # and with the mouse button too
        game, fight, one = self.ready()
        was, down = fight.pins, {"h": (), "m": (0, 0), "p": (430, 220, True), "n": 1}
        minigame._step(game, dict(down, e=[["click", 430, 220, []]]))
        for step in range(180):
            minigame._step(game, dict(down, e=[]))
        self.assertEqual(was + 1, fight.pins)

    def test_nobody_stays_in_the_air_when_somebody_is_quick(self):
        """Space again half a second after a dive, while the next one still flies and the last one still lies there."""
        for seed in range(3):
            game = begin(1, seed)
            fight, again, till, flies = game.fight, 0, 0, {}
            while not game.over and game.time < 200:
                key, keys = fight.right() if game.now is fight else game.now.right() if game.now else None, []
                if game.time > again and key in ("space", "up"):
                    again, till = game.time + 0.45, 0
                    keys = [key]
                elif game.time > again and game.now is fight and [o for o in fight.ones if o.act in ("down", "fly") and abs(o.spot - fight.x) < 90]:
                    again, till = game.time + 0.45, game.time + 2.4
                    keys = ["space"]
                press(game, "space" if till > game.time else key if key in WAYS else None, *keys)
                flies = {o: flies.get(o, 0) + 1 for o in fight.ones if o.act == "fly"}
                self.assertLess(max(flies.values()) if flies else 0, 60)
            self.assertTrue(game.over)
            self.assertEqual([], [o.act for o in fight.ones if o.act not in ("script", "off")])

    def test_she_counts_to_two_in_every_pin(self):
        """Also when she has to come from the other side of the mat."""
        for where in (60, 250, 330, 580):
            game, fight, one = self.ready()
            press(game, None, "space")
            until(game, lambda: one.act == "down" and one.clock < 1.9, 2)
            game.ref.x, was, seen = where, fight.pins, {}
            minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1})
            self.assertEqual("pin", fight.act)
            while fight.act == "pin":
                press(game, "space")
                seen[game.number.text] = seen.get(game.number.text, 0) + 1
            self.assertEqual(was + 1, fight.pins)
            self.assertGreater(seen.get("ONE", 0), 30)
            self.assertGreater(seen.get("TWO", 0), 30)
            self.assertEqual("", game.number.text)

    def test_the_first_one_does_not_have_her_head_on_top(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.fight.rate < 1, 8))
        self.assertGreater(abs(game.ref.x - game.fight.ones[0].x), 60)

    def test_whoever_goes_over_his_back_lands_on_the_next_one(self):
        game, fight, one = self.ready()
        other = fight.add("red-short", -1, x=160)
        was, score = fight.downs, game.score
        press(game, None, "space")
        self.assertTrue(until(game, lambda: one.act == other.act == "down", 3))
        self.assertEqual(was + 2, fight.downs)
        # they lie next to each other and not on top of each other
        self.assertGreater(abs(one.spot - other.spot), 60)
        # whoever gets there in time and keeps Space down pins both of them, one after the other
        was = fight.pins
        self.assertTrue(until(game, lambda: abs(one.spot - fight.x) < 50, 2, "left"))
        minigame._step(game, {"h": ("space",), "m": (0, 0), "p": None, "e": [["press", "space"]], "n": 1})
        self.assertTrue(until(game, lambda: fight.pins == was + 2, 6, "space"))

    def test_only_what_the_lamp_shines_on_has_its_colors(self):
        import lights
        game, fight, one = self.ready(x=600)
        game.lamp.to = game.lamp.wide = game.bright = 0
        wait(game, 0.1)
        self.assertEqual(lights.SHADES[0], one.tint)
        self.assertEqual(lights.SHADES[8], game.thor.tint)
        self.assertGreater(one.tape.alpha, 0.9)

    def test_the_last_one_has_no_tape_and_nobody_pins_him_too_early(self):
        game = begin(1)
        self.assertTrue(until(game, lambda: game.last, 160, lambda: None))
        self.assertIsNone(game.last.him.tape)
        self.assertTrue(game.last.him.slips)
        self.assertTrue(until(game, lambda: game.over, 60))
        self.assertEqual(0, game.stars)

    def test_the_last_one_counts_every_time_and_comes_back_when_he_wins(self):
        game = begin(1)
        until(game, lambda: game.clock, 40, lambda: game.fight.right())
        game.clock = 1
        fight = game.fight
        self.assertTrue(until(game, lambda: game.last, 20))
        him, last = game.last.him, game.last
        # he gets Thor once, and after that every jump and every dive on him counts
        self.assertTrue(until(game, lambda: him.act in ("walk", "sink"), 20))
        self.assertTrue(until(game, lambda: fight.lost and him.act == "off", 8))
        was, tries = None, 0
        while not game.over and last.times < 3 and tries < 60 * 60:
            key = fight.right()
            press(game, None, *([key] if key and key != was else []))
            was, tries = key, tries + 1
        self.assertFalse(him.gone)
        self.assertEqual((3, "down"), (last.times, him.act))
        self.assertTrue(until(game, lambda: type(game.now).__name__ == "LampPin", 3))
        self.assertTrue(until(game, lambda: game.number.text == "TWO", 20, lambda: game.now and game.now.right()))
        wait(game, 0.3)
        self.assertEqual("TWO", game.number.text)


def LINE_OF(game):
    import feet
    return feet.LINE


class Juniors(unittest.TestCase):
    def ready(self):
        """The clock is on and five of them sit on his head."""
        game = begin(2)
        self.assertTrue(until(game, lambda: game.clock, 60))
        self.assertTrue(until(game, lambda: len(game.tower.on) >= 5, 12))
        return game, game.tower

    def test_swinging_along_and_letting_go_rings_a_bell(self):
        game, tower = self.ready()
        was = game.rung
        self.assertTrue(until(game, lambda: abs(tower.sway) > 38, 8, tower.along))
        self.assertTrue(until(game, tower.fits, 4, tower.along))
        many = len(tower.on)
        press(game, None, "space")
        self.assertLess(len(tower.on), many)
        self.assertTrue(until(game, lambda: game.rung > was, 5))

    def test_a_key_that_is_only_touched_moves_nobody(self):
        game, tower = self.ready()
        for i in range(60):
            press(game, "left" if i % 2 else "right")
            wait(game, 0.08)
        self.assertLess(abs(tower.sway), 8)

    def test_when_they_hang_still_nobody_flies(self):
        game, tower = self.ready()
        was = game.shots
        press(game, None, "space")
        self.assertEqual(was, game.shots)

    def test_nobody_flies_after_the_whistle(self):
        game, tower = self.ready()
        until(game, lambda: abs(tower.sway) > 38, 8, tower.along)
        was, game.frozen = game.shots, True
        press(game, None, "space")
        self.assertEqual(was, game.shots)

    def test_swinging_too_far_loses_the_one_on_top(self):
        game, tower = self.ready()
        was = game.shots
        self.assertTrue(until(game, lambda: any(kid.act == "flies" for kid in game.kids), 12, tower.along))
        self.assertEqual(was, game.shots)

    def test_at_the_end_all_of_them_climb_up(self):
        game, tower = self.ready()
        game.began, game.clock = game.time - 90, 16
        self.assertTrue(until(game, lambda: len(tower.on) > 20, 130))
        self.assertTrue(until(game, lambda: game.over, 60))
        # the card with the points comes into the middle, and she stands next to it
        self.assertLess(game.kids[0].x, 205)

    def test_nobody_on_the_tower_sits_behind_the_sign(self):
        game, tower = self.ready()
        rules = __import__("tower")
        for many in range(3, 13):
            tower.on = (game.kids * 2)[:many]
            top = rules.GROUND - rules.BASE - tower.step() * (many - 1)
            # a kid is 50 high, and the sign with two lines ends at 48
            self.assertGreaterEqual(top - 50, 48, many)


class UntilTheWhistle(unittest.TestCase):
    def ready(self):
        """On the way down, with something in front of them."""
        game = begin(3)
        self.assertTrue(until(game, lambda: game.things and game.speed and game.things[0] in game.seen, 40))
        return game

    def test_the_hill_is_there_from_the_first_second(self):
        game = begin(3)
        self.assertGreater(game.ground(600), game.ground(0) + 60)

    def test_space_turns_both_of_them_around(self):
        game = self.ready()
        before = game.ball.to
        press(game, None, "space")
        wait(game, 0.1)
        self.assertGreater(game.ball.to, before)

    def test_the_ground_hits_whoever_is_underneath_and_the_branches_whoever_is_on_top(self):
        for high in (False, True):
            for top in (False, True):
                game = self.ready()
                thing = game.things[0]
                thing.high = high
                game.ball.a = game.ball.to = 0 if top else math.pi
                game.hit(thing)
                # hits are the ones the other one got
                self.assertEqual(game.hits, int(high != top), (high, top))
                self.assertEqual(game.trouble > 0, high == top, (high, top))


class MatClassic(unittest.TestCase):
    def at(self, part, seconds=100):
        """Nobody presses anything until it's this part's turn."""
        game = begin(4)
        self.assertTrue(until(game, lambda: type(game.now).__name__ == part, seconds), part)
        return game

    def test_he_runs_to_his_mat_and_jumps_over_whoever_rolls_there(self):
        game = begin(4)
        until(game, lambda: game.now, 5)
        run = game.now
        for step in range(60 * 14):
            press(game, "right", *(["space"] if run.right() == "space" else []))
            if run.over:
                break
        self.assertTrue(run.over)
        self.assertGreater(run.clean, 2)
        self.assertGreater(game.score, 30)

    def test_the_whistle_of_another_mat_is_a_free_chance(self):
        game = self.at("OnFeet")
        fight = game.now
        until(game, lambda: fight.one.act == "walk", 5)
        fight.one.spot = fight.x + 60
        self.assertTrue(fight.hears())
        fight.did = {"takedown", "sprawl"}
        press(game, None, "space")
        self.assertTrue(until(game, lambda: fight.downs, 2))

    def test_whoever_does_not_push_back_gets_shoved_off_the_mat(self):
        game = self.at("Tie")
        tie = game.now
        self.assertTrue(until(game, lambda: tie.outs, 12))
        self.assertEqual(tie.throws, 0)

    def test_he_flies_when_his_foot_is_up_and_not_before(self):
        game = self.at("Tie")
        tie = game.now
        until(game, lambda: tie.act == "push", 5)
        press(game, None, "space")
        self.assertEqual(tie.act, "trips")
        until(game, lambda: tie.act == "push", 5)
        for step in range(60 * 12):
            press(game, "left" if tie.way > 0 else "right", *(["space"] if tie.act == "foot" else []))
            if tie.throws:
                break
        self.assertEqual(tie.throws, 1)

    def test_he_gets_one_shoulder_up_for_everything_thor_lost(self):
        game = self.at("Count", 140)
        count = game.now
        self.assertEqual(count.ups, 4)
        for step in range(60 * 13):
            # he holds Space, and lets go for a moment after every shoulder
            minigame._step(game, {"h": () if count.let else ("space",), "m": (0, 0), "p": None, "e": [], "n": 1})
            if count.over:
                break
        self.assertEqual((count.ups, count.won), (0, True))

    def test_he_walks_and_jumps_before_the_final_and_his_giant_does_it_too(self):
        game = self.at("Alone", 90)
        self.assertTrue(until(game, lambda: game.sail and game.sail.light == 1, 8))
        giant, thor = game.sail.two[0], game.thor
        wait(game, .3)
        self.assertGreater(giant.alpha, .5)
        self.assertIsNone(game.him)
        x, big = thor.x, giant.x
        wait(game, .4, "left")
        self.assertLess(thor.x, x - 20)
        self.assertLess(giant.x, big - 10)
        low = giant.z
        press(game, None, "space")
        wait(game, .25)
        self.assertGreater(thor.z, 20)
        self.assertGreater(giant.z, low + 40)

    def test_the_referee_goes_back_behind_them_after_she_has_counted(self):
        game = self.at("Count", 140)
        until(game, lambda: game.ref.shows == "ref-lies", 5)
        self.assertGreater(game.ref.y, game.him.y)
        game = self.at("Ride", 120)
        self.assertLess(game.ref.y, game.thor.y - 20)

    def test_no_words_lie_on_top_of_others(self):
        game, said = begin(4), []
        flies = game.float

        def heard(text, at, tone="plain"):
            x, y = at if isinstance(at, tuple) else (at.x, at.y - 70)
            said.append((game.time, str(text), x, y, len(str(text)) * (9 if len(str(text)) < 8 else 4.5)))
            flies(text, at, tone)
        game.float = heard
        follow(game, lambda game: False)
        self.assertGreater(len(said), 12)
        for i, (t, text, x, y, wide) in enumerate(said):
            for t2, text2, x2, y2, wide2 in said[max(0, i - 4):i]:
                # they go up while they fade, so half a second is enough when it isn't the same place
                near = t - t2 < 1.2 and abs(x - x2) < (wide + wide2) / 2 and abs(y - y2 + (t - t2) * 22) < 16
                self.assertFalse(near, (text, "over", text2, round(t, 1)))

    def test_the_last_banner_waits_for_him_and_comes_down_by_itself_after_a_while(self):
        def banner(game):
            return any(getattr(a, "text", None) == game.name and a.alpha for a in game._all)
        for pulls in (True, False):
            game = begin(4)
            self.assertTrue(until(game, lambda: type(game.now).__name__ == "Count", 140))
            for step in range(60 * 13):
                minigame._step(game, {"h": () if game.now.let else ("space",), "m": (0, 0), "p": None, "e": [], "n": 1})
                if game.now is None or type(game.now).__name__ != "Count":
                    break
            self.assertTrue(until(game, lambda: type(game.now).__name__ == "Rolled", 14))
            self.assertGreater(game.darkness, .5)
            self.assertFalse(banner(game))
            if pulls:
                press(game, None, "space")
            self.assertTrue(until(game, lambda: banner(game), 1 if pulls else 5))
            self.assertEqual(0, game.darkness)

    def test_without_the_pin_he_is_second_and_there_is_no_banner_for_him(self):
        game = self.at("Count", 140)
        until(game, lambda: any(getattr(a, "text", None) == "2026" and a.alpha for a in game._all), 40)
        until(game, lambda: game.over, 12)
        self.assertTrue(game.over)
        self.assertFalse(any(getattr(a, "text", None) == game.name for a in game._all))



if __name__ == "__main__":
    unittest.main()
