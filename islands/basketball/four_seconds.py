"""Year 3. The ends of ten league games in our gym. In every one of them there are only seconds left, and each needs something else."""
import random

from court import HOOPS, Ball
from dunks import Dunks
from endings import ENDINGS
from live import Guard
from minigame import Actor, Words, clamp
from team import FLOOR, Player


class FourSeconds(Dunks):
    title = "Four seconds left"
    how = "Every game has four seconds left, and you're in. Score before the horn, and win as many of the ten games as you can."
    controls = [("left right", "run"), ("space", "tap to fake, hold to jump"), ("mouse", "point where to run, and hold")]
    goals = ("Win four games", "Win seven games", "Win all ten games")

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

    def play(self):
        lost = []
        for game in ENDINGS:
            if not (yield from self.ending(game, first=True)):
                lost.append(game)
        for game in lost[-2:]:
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
        self.goal(len(self.won), len(ENDINGS))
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
        self.tell(game["tip"], now=game is ENDINGS[0])
        self.cross.x, self.cross.alpha = game.get("spot", 0), 0.9 if "spot" in game else 0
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
            self.write()
            self.pressed = self.pressed and "steal" not in game and "mate" not in game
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
                yield self.until(lambda: self.points or self.missed or self.over_now, 9)
                won = self.points and game["us"] + self.points > game["them"]
        self.live = False
        self.tell()
        self.cross.alpha = 0
        self.ease(won)
        yield from self.celebrate(game) if won else self.sorry(game)
        return won

    def get_ready(self, game):
        """Clears the court and sends everybody to where they start."""
        thor, guard, friend = self.thor, self.guard, self.friend
        self.pace, self.points, self.missed, self.bounced, self.fell = 1, 0, False, False, False
        self.game, self.left = game, game.get("left", 4)
        self.big.text, self.big.color = "%.1f" % (0 if "free" in game else self.left), "#ffd35a"
        self.no_balls()
        for who in self.guests:
            who.remove()
        self.guests = []
        self.passing = self.free = False               # the ball flies to her, and nobody's next to her
        self.turn, self.turns, self.fouls = 0.9, 0, 0  # when he turns around or she runs away the next time
        guard.who, guard.eyes, guard.quick, guard.seen = game["who"], game.get("eyes", 0.25) + 0.15 * self.help, game.get("quick", 235), ()
        guard.guards = not any(what in game for what in ("theirs", "free", "steal"))
        guard.high, guard.rise, guard.hang = (58, 0.55, 0.3) if "theirs" in game else (52, 0.3, 0.45 + 0.2 * self.help) if "under" in game else (46, 0.26, 0.3)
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
            return self.dunking(dt)
        if self.live:
            self.left -= dt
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
                self.jump_with(guard)
            if did == "fake" and "under" in game:
                self.tell("Run [right]", True)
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
            self.run_about(dt, None if "putback" in game or "steal" in game and thor.ball else guard)
            if not any(what in game for what in ("theirs", "putback", "steal")):
                guard.watch(thor.x, HOOPS[1], dt)
        for who in (thor, guard, friend, self.other):
            who.show(dt)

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

    # ---- how it ended

    def celebrate(self, game):
        if game not in self.won:
            self.won.append(game)
        if len(self.won) in (4, 7, 10):
            self.earn((4, 7, 10).index(len(self.won)) + 1)
        self.call()
        self.sound("win")
        self.shake(4, 0.3)
        if "theirs" in game:
            self.cheer(1)
            self.walks_off(self.guard)
            self.storm()
            self.burst("confetti", self.thor, 50)
            self.banner("50 to 47!", "You beat Sumner.", 4)
            yield from self.celebrate_with(self.guests, 4)
            return
        self.cheer(0.8)
        self.burst("confetti", (HOOPS[1] - 60, 120), 30)
        self.banner("%d to %d!" % (game["us"] + self.points, game["them"]), "You beat %s." % game["team"], 1.2)
        yield 1.5                                      # it's gone when the next one says what to do

    def sorry(self, game):
        self.call()
        self.sound("wrong")
        title = "Sumner tied it." if "theirs" in game else "%s %d, Bonney Lake %d" % (game["team"], game["them"], game["us"] + self.points)
        self.banner(title, None, 1.9)
        self.write("You needed a three, so stay behind the line." if self.points and "free" not in game else game["again"])
        yield 1.9
        self.write()
