"""Year 3. The ends of ten league games in our gym. In every one of them there are only seconds left, and each needs something else."""
import random

from court import HOOPS, THREE, Ball
from dunks import Dunks
from endings import ENDINGS
from live import DUNK, TAP, Guard
from minigame import Actor, KeyPlate, Words, clamp
from team import FLOOR, Player


class FourSeconds(Dunks):
    title = "Four seconds left"
    how = "Every game has four seconds left, and you're in. Score before the horn, and win as many of the ten games as you can."
    controls = [("left right", "run"), ("space", "tap to fake, hold to jump"), ("mouse", "point where to run, and hold")]
    arrows_by = "mouse"
    goals = ("Win four games", "Win eight games", "Win all ten games")
    word_size = 2

    def set_up(self):
        self.guard = Guard("gray", 290, face="west", guards=True)
        self.thor = Guard("thor", 170, face="east")
        self.friend = Player("girl", -60, y=FLOOR - 4, speed=300)
        self.other = Guard("gray-c", 700, y=FLOOR - 6, face="west", guards=True)      # somebody else who guards her
        Actor("clock", 320, 74, layer="floor", shadow=False)
        self.big = Words("4.0", 320, 62, size=2, color="#ffd35a", layer="floor")
        self.cross = Actor("chalk_cross", 0, FLOOR + 6, layer="floor", shadow=False, alpha=0)      # where he has to be
        self.game = ENDINGS[0]
        self.left = 4                                  # the seconds that are left
        self.live = self.catching = self.missed = self.passing = False
        self.won, self.guests = [], []
        self.points = 0
        self.plate = KeyPlate()                        # the next key, right over him
        self.ready = self.thrown = False               # he can do something, and the ball is on its way to him
        self.help = min(1, 0.4 + 0.3 * self.lost_rounds)
        self.thor.hang = 0.26 + 0.2 * self.help

    def play(self):
        lost = []
        for game in ENDINGS:
            if not (yield from self.ending(game, first=True)):
                lost.append(game)
                self.out_of_reach(*(2, 3)[0 if len(lost) > 3 else 1:])     # all ten needs every first try, and only one or two come again
        for game in lost[-2 if len(self.won) < 4 else -1:] if len(self.won) < 8 else []:      # all ten means all ten at the first try
            if self.time < 122:
                yield from self.ending(game)
        if self.time < 97:                             # whoever is this quick gets something on top
            yield from self.dunk_contest(min(30, 117 - self.time))
        lost = [game for game in ENDINGS if game not in self.won]
        lines = ["Against %s: %s" % (game["team"], game["again"]) for game in lost[-1:]]
        if self.longest:
            lines.append("Your longest dunk was from %s." % self.longest)
        self.finish("That's the season", "You won %d of %d games." % (len(self.won), len(ENDINGS)), *lines)

    def demo(self):
        yield self.until(lambda: self.thor.ball)
        yield self.hold("right", 1)
        yield self.hold("space", 0.4)
        yield 1

    # ---- one of the ten

    def ending(self, game, first=False):
        """True if he won it."""
        thor, guard = self.thor, self.guard
        self.get_ready(game)
        theme, title, text = game.get("wear", ("home", None, None))
        self.wear(theme, "sumner" if "theirs" in game else None)
        self.ours = ("left", "middle") if "theirs" in game else ("left", "middle", "right")
        self.goal(len(self.won))
        self.call("%s %d, Bonney Lake %d" % (game["team"], game["them"], game["us"]), text)
        if title or not first:
            self.banner(title if first else "One more try", None, 1.6)
        self.write(game["what"] if first else game["again"])
        yield self.until(lambda: not guard._trip and not thor._trip and not ("friend" in game and self.friend._trip), 1.5)
        self.vx = 0
        guard.stop()                                   # nobody's still on his way when it starts
        thor.stop()
        self.friend.speed = 300
        thor.face, guard.face = "east", "west"
        yield 0.3
        self.pressed = self.holds = False
        self.still = self.mouse
        self.ready = True
        self.cross.x, self.cross.alpha = game.get("spot", 0), 0.9 if "spot" in game else 0
        self.point(self.cross if "spot" in game else None)
        if "theirs" in game or "steal" in game:
            guard.take(Ball(guard.x, 24))
        elif "putback" in game:
            self.friend.take(Ball(self.friend.x, 24))
        elif "catch" not in game and "free" not in game:
            thor.take(Ball(thor.x, 24))
        if "free" in game:
            yield from self.free_throws()
            won = self.points == 2
        else:
            yield self.until(lambda: self.way() or self.pressed, 2.6 if "mate" in game else None)
            if "catch" not in game:
                self.point()                           # the arrow would be in front of everybody
            self.write()
            self.pressed = self.pressed and not any(what in game for what in ("steal", "mate", "catch"))
            if "catch" in game:
                yield from self.throw_in(game["spot"])
            self.live = True
            if "putback" in game:
                self.after(0.3, self.friend.leap)
            if "theirs" in game:
                self.path, self.fakes, self.wait = [450, 480, random.randint(372, 410)], random.randint(1, 1 if self.help > 0.6 else 2), 0
                yield self.until(lambda: self.points or self.missed or self.left <= 0 and guard.ball and not guard.since, 9)
                won = not self.points
            else:
                yield self.until(lambda: self.points or self.missed or self.over_now, 60 if game is ENDINGS[0] else 9)
                won = self.points and game["us"] + self.points > game["them"]
        self.live = self.ready = thor.floats = False
        self.point()
        self.cross.alpha = 0
        self.ease(won)
        yield from self.celebrate(game) if won else self.sorry(game)
        return won

    def get_ready(self, game):
        """Clears the court and sends everybody to where they start."""
        thor, guard, friend = self.thor, self.guard, self.friend
        self.pace, self.points, self.missed, self.bounced, self.fell = 1, 0, False, False, False
        self.why, self.thrown, self.with_him, self.faked, guard.lifts = None, False, False, False, False
        self.game, self.left = game, game.get("left", 4) + (0.5 * self.lost_rounds if "theirs" not in game else 0)
        self.big.text, self.big.color = "%.1f" % (0 if "free" in game else self.left), "#ffd35a"
        self.no_balls()
        for who in self.guests:
            who.remove()
        self.guests = []
        self.passing = self.free = False               # the ball flies to her, and nobody's next to her
        self.turn, self.turns, self.fouls = 0.9, 0, 0  # when he turns around or she runs away the next time
        guard.who, guard.eyes, guard.quick, guard.seen = game["who"], game.get("eyes", 0.25) + 0.15 * self.help, game.get("quick", 235) * (1 - 0.1 * self.lost_rounds), ()
        guard.guards = not any(what in game for what in ("theirs", "free", "steal"))
        guard.high, guard.rise, guard.hang = (58, 0.4, 0.3) if "theirs" in game else (52, 0.3, 0.45 + 0.2 * self.help + 0.15 * self.lost_rounds) if "under" in game else (46, 0.26, 0.3)
        for who, x in ((guard, game["guard"]), (thor, game["x"]), (friend, game.get("friend", -60)), (self.other, game.get("other", 700))):
            who.angle = 0
            who.speed = max(150, abs(x - who.x) / 1.2)     # they're all there at the same time
            who.go_to(x, who.y)

    @property
    def over_now(self):
        """True when nothing can happen any more."""
        if self.balls or self.passing:
            return False
        return self.left <= 0 or not (self.thor.ball or self.friend.ball or self.guard.ball)

    # ---- every step

    def move(self, dt):
        """Everything moves while the ball is live, and slower when it's in the air after the horn."""
        thor, guard, friend, game = self.thor, self.guard, self.friend, self.game
        if self.contest:
            self.plate.show()
            return self.dunking(dt)
        if self.live:
            self.left -= dt
            if game is ENDINGS[0] and thor.ball:       # the first one shows him how it works, so the last second waits for him
                self.left = max(1, self.left)
            if self.left <= 0 and self.big.color != "#ff7a5c":
                self.big.color = "#ff7a5c"
                self.horn()
                if thor.ball:
                    self.lose_it()
            self.big.text = "%.1f" % max(0, self.left)
            did = None
            if "steal" in game and guard.ball:
                self.steal(dt)
            elif "mate" in game:
                if thor.ball:
                    self.pass_on(dt)
            else:
                did = self.hands(HOOPS[1])
            if "theirs" in game:
                self.last_shot(dt)
            if "mate" in game and friend.ball and friend.late > 0:
                self.let_go(friend, worth=2, late=0)
                self.passing = False
            elif "putback" in game:
                self.putting_back()
                if did == "leap" and thor.x > 420:
                    thor.glide(HOOPS[1] - 30, FLOOR, 0.3)
                if friend.ball and friend.late > 0:
                    self.let_go(friend, worth=2, late=0)
                    guard.leap()
            if thor.ball and did == "leap":
                self.go_up()
                self.jump_with(guard)
            if did == "fake":
                self.faked = True
                if game is ENDINGS[0]:
                    self.stuck = False
            if did == "shot":
                if guard.blocks(thor) and guard.x > thor.x - 10:
                    self.float("He blocked it", thor, "bad")
                    self.knocked(thor, guard)
                elif thor.since:
                    self.shot(HOOPS[1])
                    if "heave" in game:
                        self.pace = 0.65               # everybody holds their breath while it's up there
                else:
                    self.float("You landed with it", thor, "bad")
                    self.lose_it()
        if self.pace < 1 and any(ball.touched for ball in self.balls):
            self.pace = 1                              # now everybody knows how it ended
        if self.party:
            self.partying(dt)
        if self.live or self.catching:
            if "slow" in game and abs(thor.x - game["spot"]) < 24:
                guard.quick = game["slow"]             # Thor stopped all of a sudden, and he has to turn around first
            if self.faked and "under" in game and not guard.since:
                guard.quick = 235 - 165 * min(1, 2.5 * self.help + 0.5 * self.lost_rounds)      # he fell for it, and the more help Thor needs, the longer he looks for his feet
            self.run_about(dt, None if "putback" in game or self.faked and "under" in game or "steal" in game and thor.ball else guard)
            if game is ENDINGS[0]:                     # he's too late for this one, and runs behind him
                guard.face = "east"
                guard.x += clamp(thor.x - 74 - guard.x, 0, guard.quick * dt)
            elif not any(what in game for what in ("theirs", "putback", "steal")) and (self.thrown or not self.catching):
                guard.watch(thor.x, HOOPS[1], dt)
        thor.floats = thor.floats and bool(thor.ball)      # he only waits up there as long as he has it
        for who in (thor, guard, friend, self.other):
            who.show(dt)
        up = thor.since > TAP and bool(thor.ball)          # his arms are up then, and the key hangs next to them
        side = 78 if thor.x < 138 else -78                 # at the left edge it would cover the ball
        near = "theirs" in game and bool(guard.ball) and -20 < guard.x - thor.x < 77      # he holds the ball up right there
        self.plate.x, self.plate.y = clamp(thor.x + (side if up else -48 if near else -8), 60, 580), max(60, 178 - thor.z)
        self.plate.show(*(self.next_key() or ()) if self.ready else ())

    def way(self):
        """He stops at the cross by himself, so nobody runs past it by accident. And he can't run before the fake when a fake is all it's about."""
        want, game = Dunks.way(self), self.game
        if self.contest or self.party or not self.ready:
            return want
        if "under" in game and not self.faked:
            return 0
        if "spot" in game and want > 0 and self.thor.x > game["spot"] + (-3 if self.catching else 18) and (self.catching or self.thor.ball and self.thor.x < THREE):
            return 0
        return want

    def go_up(self):
        """He jumps with the ball. The first times he waits up there until the button is let go."""
        self.thor.floats = ENDINGS.index(self.game) < (4, 6, 10)[min(2, self.lost_rounds)]
        self.thor.leap()

    def next_key(self):
        """Which key he needs next, what it does, and if it's time already. None when he only has to wait."""
        thor, him, game = self.thor, self.guard, self.game
        gap, far = him.x - thor.x, HOOPS[1] - thor.x
        if thor.since:
            return ("space", "Let go", thor.late > (-0.08 if thor.floats else -0.1)) if thor.ball and thor.since > TAP and not thor.faking else None
        if "theirs" in game:
            if self.fell or not him.ball:
                return None
            real = him.lifts or him.since > 0.2 and not him.faking
            if gap < -20 and not real:                 # he ran past Thor
                return "left", "Run back"
            return ("right", "Get closer") if gap > 76 else ("space", "Jump", real)
        if "steal" in game and him.ball:
            return ("right", "Run") if gap > 66 else ("space", "Take it", him.face == "west")
        if "mate" in game:
            return ("space", "Pass", bool(self.free)) if thor.ball else None
        if "putback" in game:
            return ("right", "Run") if thor.x < 440 else ("space", "Jump", self.bounced) if not self.points else None
        if "free" in game or "heave" in game:
            return ("space", "Hold") if thor.ball else None
        if "spot" in game and (thor.ball or self.catching or not self.live):
            off = game["spot"] - thor.x
            if off > 20 and not self.stuck and not (self.live and "catch" in game):
                return "right", "Run"
            if off < -20 and ("catch" in game and not self.live or thor.x > THREE and "catch" not in game and not self.stuck):
                return "left", "Back"
            return "space", "Hold", bool(thor.ball)
        if not thor.ball:
            return None
        if "under" in game and not self.faked:
            return "space", "Tap"
        return ("space", "Hold") if self.stuck or far < DUNK - 8 else ("right", "Run")

    def lose_it(self):
        if self.thor.ball:
            self.thor.ball.remove()
            self.thor.ball = None

    def basket(self, ball):
        if self.contest:
            return self.dunked(ball)
        self.points += ball.worth
        self.burst("stars", (ball.hoop, 140))
        if "free" in self.game:
            self.sound("right")
            self.float("One more" if self.points == 1 else "Both of them!", (ball.hoop, 130), "good")

    def miss(self, ball):
        self.missed = True
        if ball.who is self.thor and ball.late and ball.late != 9:
            self.why = "You let go too early. Hold it till you're at the top." if ball.late < 0 else "You let go too late. Let go at the top of your jump."

    # ---- how it ended

    def celebrate(self, game):
        if game not in self.won:
            self.won.append(game)
            self.goal(len(self.won))
        if len(self.won) in (4, 8, 10):
            self.earn((4, 8, 10).index(len(self.won)) + 1)
        self.call()
        self.sound("win")
        self.shake(4, 0.3)
        if "theirs" in game:
            self.cheer(1)
            self.walks_off(self.guard)
            self.storm()
            self.burst("confetti", self.thor, 50)
            self.banner("50 to 47!", None, 4)
            self.write("You beat Sumner.")
            self.after(3.6, self.write)
            yield from self.celebrate_with(self.guests, 4)
            return
        self.cheer(0.8)
        self.burst("confetti", (HOOPS[1] - 60, 120), 30)
        self.banner("%d to %d!" % (game["us"] + self.points, game["them"]), None, 1.2)
        self.write("You beat %s." % game["team"])        # small words can't be read in front of all the people
        yield 1.5                                      # it's gone when the next one says what to do

    def sorry(self, game):
        self.call()
        self.sound("wrong")
        title = "Sumner tied it." if "theirs" in game else "%s %d, Bonney Lake %d" % (game["team"], game["them"], game["us"] + self.points)
        self.banner(title, None, 1.9)
        self.write("You needed a three, so stay at the cross." if self.points and "catch" not in game and "spot" in game else self.why or game["again"])
        yield 2.4
        self.write()
