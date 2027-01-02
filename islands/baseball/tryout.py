"""Year 1. Tryouts. Somebody else who's new throws, Thor bats, and right behind the fence there are people in boats who want the balls."""
import math
import random

from minigame import Actor, KeyPlate, Line, Words, clamp
from vine import until

from evening import DARK, DUSK, HOLDS, HOMES, LIT, Evening
from plate import GROUND, MOUND, Pitch, leaving, mix

FIRST, LAST = 45, 75                                   # with 76 he'd have to rest for three days
BOX = 324, 226                                         # the middle of what he can hit
AREA = 262, 178, 386, 268                              # that far he can hold the ring
RING = 17                                              # half of how wide it is
NEAR = 28                                              # so far next to the ball it can be
REACH, LATE = 0.17, 0.07                               # that far from the right moment is still a hit, and everybody is a bit late
STARS = 8, 17, 23                                      # balls in the boats, out of 26
FIRST_STAR = 8, 6, 5                                   # and the first one after no, one or two lost rounds
FLIGHT, ON_BEAT = 1.0, 0.15                            # how long a ball takes to him in the song, and how exact he has to be
# how he holds his arm before he throws, and where the ball leaves it
ARMS = {"over": ("kid_over", 335, 149), "side": ("kid_side", 347, 170), "under": ("kid_under", 343, 198)}
# arm, seconds, good or not, how it seems to come first, how high it goes, does it hit the ground
KINDS = {
    "straight": ("over", 1.12, True),
    "fast": ("over", 0.88, True),
    "high": ("over", 1.05, False),
    "low": ("over", 1.1, False, (0, 0), 0, True),
    "wide": ("over", 1.1, False),
    "slow": ("under", 2.7, True, (0, 0), 262),
    "curve": ("side", 1.22, True, (92, -26)),
    "away": ("side", 1.22, False, (-104, -24)),
}
# what he throws, and how far from the middle it gets there
PLAN = (("straight", 0, 0), ("straight", -14, 9), ("straight", 16, -10), ("high", 6, -118), ("straight", 26, 10),
        ("straight", -32, -12), ("fast", 24, 14), ("wide", 128, -8), ("straight", 42, -16), ("straight", -40, 18), ("low", 4, 60), ("fast", 8, -26),
        ("slow", 0, 4), ("curve", 10, 0), ("away", 112, 24), ("curve", -34, 16), ("fast", 30, -20))
STRANGE = 12                                           # from this one on he throws the weird ones
# the words everybody knows from the seventh inning, they're from 1908. how fast, and then word, beats, how high that ball flies
SONG = ((84, (("take", 2, 460), ("me", 1, 900), ("out", 1, 780), ("to", 1, 680), ("the", 1, 560), ("ball", 3, 680), ("game", 3, 460))),
        (96, (("take", 2, 460), ("me", 1, 900), ("out", 1, 780), ("with", 1, 680), ("the", 1, 560), ("crowd", 3, 680))))
SORRY = ["Sorry!", "My bad!", "It slipped!", "Sorry about that!"]
ROUND = [(math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)) for k in range(17)]
CLOSES, NOW, BAD = "#ffc21f", "#ffffff", "#ff5a4e"     # the big ring while it gets smaller, when it's time to swing, and for a ball to let go
BESIDE = 398, 222                                      # right of the box there's room for a few words
UNDER = 324, 291                                       # and under the ring for the key


class Tryout(Evening):
    title = "Tryouts"
    how = "You're trying out for the baseball team. Hold your ring on the ball and swing when the big ring gets small. Hit it into a boat, and let the bad ones go."
    controls = [("arrows", "move the ring"), ("space", "swing"), ("mouse", "move the ring with it, click to swing")]
    arrows_by = "mouse"
    goals = ("8 balls in the boats", "17 balls in the boats", "23 balls in the boats")
    first_star = tuple(["%d balls in the boats" % n for n in FIRST_STAR[1:]])
    sounds_like = "field"
    school = until("2027-03-01", "Practice starts on March 1, and you try out for varsity, JV or the C team.",
                   "Practice starts in March, and you try out for varsity, JV or the C team.")

    def start(self):
        self.place()
        self.boat(0, HOMES[1], HOMES[1])
        x, y = BOX
        self.box = Actor("try_box", x, y + 54, layer="floor", shadow=False, alpha=0.8)
        self.hand = Actor("round", x, y, alpha=0, shadow=False)        # where he holds it
        self.ring = Actor("round", x, y + RING, scale=0.79, layer="air", shadow=False)      # where it is, because a ball pulls it a little
        self.balls, self.hits, self.words = [], [], []
        self.busy = 0                                  # so long he can't swing again
        self.got = self.misses = self.thrown = 0
        # 0 is as it is, 3 is a lot slower and wider. Every miss makes it easier, and every hit a bit less so
        self.lost = min(2, self.lost_rounds)
        self.aid = self.lost
        self.wild = 0                                  # how often he hit the key again before he was done with the last swing
        self.need = (FIRST_STAR[self.lost],) + STARS[1:]
        self.tip = KeyPlate("space", "Swing", None, *UNDER)
        self.tip.show()
        self.reason, self.told = Words("", *BESIDE, size=2, plate=True, layer="air", alpha=0), 0
        self.taught, self.turned, self.singing, self.thief, self.told_full = [], [], False, None, False
        self.pull = 0.6

    # ---- what counts

    def counts(self):
        """How many of them are in the boats, and how many the next star needs."""
        more = [n for n in self.need if n > self.got]
        return "%d of %d" % (self.got, more[0] if more else 26)

    def one_more(self, at):
        """That's all that counts here."""
        self.got += 1
        self.cards[1].text = str(self.got)
        self.cards[1].pop(1.4)
        if not self.singing:                           # in the song it would lie on the words
            self.float(str(self.got), at, "good")
        self.sound("right" if not self.singing else "pop")
        self.arms(0.6)
        if self.got in self.need:
            self.earn(self.need.index(self.got) + 1)
        self.job(self.now[0], self.counts())

    def why(self, text, color="#ffe3b8", seconds=1.1):
        """What was off, big and right next to the box, because that's where he looks."""
        self.reason.text, self.reason.color, self.reason.alpha = text, color, 1
        self.reason.x = BESIDE[0] + 8 + len(text) * 4.5
        self.told = self.time + seconds

    def reach(self):
        """That far from the right moment is still a hit."""
        return REACH + 0.04 * self.aid if self.wild < 3 else 0.1

    def no_hit(self, off=0):
        """A good one that he didn't get. Whoever only hits the key all the time gets no help for it."""
        self.misses += 1
        if off > -0.6:
            self.aid = min(3, self.aid + 1)

    # ---- the story

    def play(self):
        """31 balls, and every few of them there's something new."""
        yield 0.3
        self.job("Swing when the big ring gets small")
        for i, (kind, x, y) in enumerate(PLAN):
            if i == 5:
                self.run(self.more_boats())
                self.evening(DUSK, 13)
            if i == 10:
                self.evening(DARK, 9)
            if i == STRANGE:
                self.kid.say("Now the weird ones.", 1.8)
                yield from self.lamps_on()
            yield from self.throw(FIRST + i, kind, i, (x, y))
            self.job("Hit it into a boat", self.counts())
        yield self.until(lambda: not self.hits, 2)
        yield from self.song()
        yield from self.last()

    def throw(self, n, kind, i, off):
        self.number(n)
        arm, seconds, good = KINDS[kind][:3]
        picture, x, y = ARMS[arm]
        self.kid.picture = "kid_set"
        yield random.uniform(0.05, 0.25) if i else 0.2
        self.kid.picture = "kid_up"
        yield random.choice((0.3, 0.4, 0.55)) if i else 0.5
        self.kid.picture = picture
        yield 0.18 if kind != "slow" else 0.45
        self.sound("whoosh")
        if self.aid >= 1 and good and kind != "slow":  # it gets easier when nothing works
            easy = 0.7 - 0.2 * min(self.aid, 2)
            kind, off, seconds = "straight", (off[0] * easy, off[1] * easy), 1.15
            x, y = ARMS["over"][1:]
        if kind != "slow":                             # the first ones give everybody time to look
            seconds *= max(1 + 0.16 * self.aid, 1.4 if i < 6 else 1.15 if i < STRANGE else 1)
        self.pull = max(0.6 if not i else 0.5 if i < 6 else 0.35, min(0.85, 0.5 + 0.12 * self.aid) if self.aid >= 0.5 else 0)
        p = self.ball(n, kind, good, (x, y), (BOX[0] + off[0], BOX[1] + off[1]), seconds, KINDS[kind][3:], i < STRANGE or self.aid >= 0.5)
        yield 0.18
        self.kid.picture = "kid_done"
        if not i:
            yield self.until(lambda: p.far > 0.95 or p.over)
            if not p.over:
                p.speed = 0.0002                       # the first one waits for him
        yield self.until(lambda: p.over)
        if not good and not p.swung and kind in ("high", "wide"):
            self.tell("Not in the box. Let those go")
        if not good and kind != "away":
            self.kid.picture = "kid_sorry"
            self.kid.say(random.choice(SORRY), 1)
            yield 0.3
        yield 0.42

    def ball(self, n, kind, good, hand, to, seconds, more=(), helped=False, **about):
        """One ball leaves his hand."""
        p = Pitch(n, kind, good, hand, to, seconds, *more)
        p.swung = p.hit = False
        p.word = None
        for key in about:
            setattr(p, key, about[key])
        # it closes until the ball is there, so everybody sees when that is
        p.helped = helped
        p.circle = [Line([], color, wide, layer="air", alpha=0) for color, wide in (("#1b1830", 6), (CLOSES, 3))] if helped else []
        self.balls.append(p)
        return p

    def number(self, n):
        if self.cards[0].text != str(n):
            self.cards[0].text = str(n)
            self.cards[0].pop(1.3)
            self.sound("card")

    def more_boats(self):
        """The old man isn't alone any more."""
        self.boats[0].home = self.boats[0].wants = HOMES[0]
        yield 0.3
        for k, x in ((1, -60), (2, 700)):
            b = self.boat(k, x, HOMES[k])
            b.row = 150
            yield 0.5
        self.boats[1].say("Me too!", 1.2)
        yield 2.6
        for b in self.boats:
            b.row = 56

    # ---- the song

    def song(self):
        """The five in front clap once every three beats, and every ball he hits lights up its word."""
        self.singing, self.sway, self.pull, self.news = True, 1, 1, 0
        self.job("Every hit lights up a word", self.counts())
        self.kid.picture = "kid_set"
        self.kid.say("Here they all come!", 1.8)
        self.box.alpha = 0
        for b in self.boats:
            b.wants = b.home = HOMES[b.n]
        yield 0.7
        self.busy = 0
        # whoever has few of them gets slower ones
        if self.got < self.need[0] - 1:
            self.aid = max(2, self.aid)
        calm = self.calm()
        beat = 60 / (SONG[0][0] * calm)
        for k in range(6):                             # two bars, so everybody has the beat
            self.after(k * beat, self.clap, k)
        at = self.time + 6 * beat                      # when the first ball is there
        n, k = FIRST + len(PLAN), 0
        for line, (speed, words) in enumerate(SONG):
            calm = min(calm, self.calm())
            beat = 60 / (speed * calm)
            self.line_of_words([w[0] for w in words])
            for nth in range(sum([w[1] for w in words])):
                self.after(max(0, at - self.time + nth * beat), self.clap, nth)
            for word, beats, high in words:
                flight = FLIGHT + 0.2 * self.aid
                yield self.until(lambda: self.time >= at - flight)
                self.number(n)
                self.kid.picture = "kid_over" if k % 2 == 0 else "kid_side"
                self.sound("whoosh")
                x, y = ARMS["over" if k % 2 == 0 else "side"][1:]
                p = self.ball(n, "song", True, (x, y), (BOX[0] + (k % 3 - 1) * 12, BOX[1]), at - self.time, (), True, high=high, boat=k % 3)
                p.word = self.words[words.index((word, beats, high))]
                self.after(0.16, setattr, self.kid, "picture", "kid_done")
                at += beats * beat
                n, k = n + 1, k + 1
            yield self.until(lambda: self.time >= at - FLIGHT - 0.2 * self.aid - 0.1)
            if not line:
                yield self.until(lambda: not self.balls)
        yield self.until(lambda: not self.balls and not self.hits, 2.4)
        self.singing = False
        self.sway = 0
        self.arms(1.6)
        self.cheer([])                                 # their arms are up already, so this is only what you hear
        yield 1.2
        self.line_of_words([])

    def calm(self):
        """How fast the song is, next to how fast it should be."""
        return 1 - 0.13 * self.aid

    def clap(self, k):
        """The lamps get brighter on every beat, and everybody claps on the first one of three."""
        self.beat = 1
        if k % 3 == 0:
            self.arms(0.3)
            self.sound("stands_clap")

    def line_of_words(self, words):
        """The words on top, dark until he hits their ball."""
        for one in self.words:
            one.remove()
        self.words = []
        wide = sum([len(w) * 9 + 14 for w in words]) - 14
        x = 320 - wide / 2
        for w in words:
            self.words.append(Words(w, x + len(w) * 4.5, 66, size=2, color="#dcd8f6", layer="air"))
            x += len(w) * 9 + 14

    # ---- number 75

    def last(self):
        """If he misses even that one, it lies there and he can hit it like a golf ball."""
        self.number(LAST)
        self.kid.picture = "kid_set"
        self.job("This is the last one")
        self.lamps_off()
        self.pull = 1
        self.box.alpha = 0
        yield self.banner("The last ball", "With pitch 76 he'd have to rest for three days.", 2.2)
        self.kid.picture = "kid_up"
        yield 0.95
        self.kid.picture = "kid_over"
        yield 0.15
        self.sound("whoosh")
        p = self.ball(LAST, "last", True, ARMS["over"][1:], BOX, 1.15, (), True)
        p.ball.attach(Actor("try_glow", 0, 0, shadow=False), 0, 34, behind=True)
        yield 0.2
        self.kid.picture = "kid_done"
        yield self.until(lambda: p.far > 0.78 or p.over)
        p.speed = 0.3
        yield self.until(lambda: p.over)
        if not p.hit:
            yield 0.7
            p = self.ball(LAST, "golf", True, (BOX[0], GROUND - 14), (BOX[0] + 2, GROUND - 6), 1)
            p.time, p.speed = 1, 0
            p.place()
            yield self.until(lambda: p.hit)
        yield from self.all_the_way()

    def all_the_way(self):
        """It goes over the boats, over the lake and all night long, and everybody claps until the last word is there."""
        beat = 60 / 150
        self.job()
        self.ring.alpha = 0
        self.after(0.3, self.sound, "gasp")            # first they only look
        for bar in range(1, 7):
            self.after(bar * 3 * beat, self.sound, "stands_clap")
        self.arms(9)
        for b in self.boats:
            b.say("Whoa!", 1)
            self.jumps(b, 12)
        self.run(self.over_the_lake(3 * beat, 9 * beat))
        for words, waits in ((("one", "two", "three", "strikes", "you're", "out"), (0, 3, 3, 1, 1, 1)), (("at", "the", "old", "ball", "game"), (1, 1, 1, 3, 3))):
            for k, wait in enumerate(waits):
                yield wait * beat
                if not k:
                    self.line_of_words(words)
                self.words[k].color = "#ffd24a"
                self.words[k].pop(1.3)
        yield 1
        self.line_of_words([])
        yield 3.4
        many = "One ball is" if self.got == 1 else "%d balls are" % self.got
        self.finish("Those were tryouts", many + " in the boats.", "The last one flew up to the top of Mount Rainier.")

    def over_the_lake(self, wait, seconds):
        """From close up. A gull tries to stay on top of it."""
        yield wait
        self.sound("whoosh")
        for one in self.cards:
            one.alpha = 0
        lake = Actor("try_lake", 320, 312, layer="air", shadow=False)
        ball = Actor("try_big_ball", -60, 700, layer="air", shadow=False, joint="middle")
        gull = Actor("gull-flap", 0, 701, layer="air", shadow=False)
        clouds = [Actor("try_mist", 260 + 300 * n, 702 + n, z=702 + n - y, layer="air", shadow=False, alpha=0.55, tint="#8fa6d8") for n, y in enumerate((96, 250, 170, 300))]
        t = 0
        while t < seconds:
            f = t / seconds
            lake.y = 312 + 60 * f
            near = clamp(f / 0.45, 0, 1)
            away = clamp((f - 0.45) / 0.55, 0, 1) ** 0.8
            ball.scale = mix(1, 0.035, away)
            x, y = mix(mix(-90, 190, near * (2 - near)), 522, away), mix(mix(360, 218, near), lake.y - 384 + 116, away)
            ball.x, ball.z = x, 700 - y
            ball.angle += 200 * self.dt
            gull.x, gull.z = x + 5 * math.sin(t * 13) - 6, 701 - y + 116 * ball.scale - 3 * abs(math.sin(t * 16))
            gull.picture = "gull-flap" if int(t * 8) % 2 else "gull-standing"
            if away > 0.25 and gull.scale == 1:
                gull.scale = 0.99
                self.sound("gull")
                gull.stop()
            if gull.scale < 1:
                gull.scale = max(0.3, gull.scale - 0.5 * self.dt)
                gull.x, gull.z = mix(x, 60, clamp(away * 1.6 - 0.3, 0, 1)), 701 - mix(y - 60, 60, clamp(away * 1.6 - 0.3, 0, 1))
            for one in clouds:
                one.x -= (330 + 60 * (one.y - 700)) * self.dt
            t += self.dt
            yield
        self.on_the_mountain(3 * 0.4 * 2)
        for one in [lake, ball, gull] + clouds:
            one.remove()

    def on_the_mountain(self, falls):
        """It flew all night. There's a goat up there."""
        self.job("The next morning", "14,410 feet up")
        Actor("try_summit", 320, 342, layer="air", shadow=False)
        Actor("flag-teal", 408, 403, z=268, layer="air", shadow=False)
        self.goat = Actor("try_goat", 356, 400, z=276, layer="air", shadow=False)
        self.climbers = [Actor(who, x, 401 + n, z=401 + n - y, layer="air", shadow=False, tint="#ffe6cc") for n, (who, x, y) in enumerate((("boy-backpack", 436, 172), ("boy-knit-hat", 484, 204)))]
        ball = Actor("baseball", 200, 405, z=430, layer="air", scale=0.5, shadow=False)
        self.run(self.goat_eats(ball, falls))

    def goat_eats(self, ball, falls):
        yield falls - 0.9
        ball.turn(900, 0.9)
        yield ball.toss(312, 405, 0.9, 60, 277)
        self.sound("step_snow")
        self.burst("smoke", (312, 128), 9)
        self.goat.hop(8, 0.3)
        yield 1.1
        self.climbers[0].say("Is that a baseball?", 1.5)
        yield 1.3
        yield ball.toss(323, 405, 0.25, 12, 296)
        ball.remove()
        self.sound("crab")
        for _ in range(3):
            self.goat.pop(1.06)
            self.burst("dust", (320, 108), 3)
            yield 0.28
        self.climbers[1].say("Not anymore.", 2)

    # ---- the bat

    def press(self, key):
        if key == "space":
            self.swing()

    def click(self, x, y, thing):
        self.swing()

    def next_ball(self):
        """The one that's closest to him."""
        those = [p for p in self.balls if not p.over and not p.swung]
        return min(those, key=lambda p: abs(p.time - p.seconds)) if those else None

    def swing(self):
        if self.over:
            return
        if self.busy > 0:
            self.wild = min(5, self.wild + 1)
            return
        p = self.next_ball()
        self.sound("whoosh")
        self.run(self.swoosh())
        if not p or p.kind == "song" and p.time < 0.12:
            return self.nothing_there()
        off = p.time - p.seconds - LATE                # less than 0 is early
        reach = self.reach()
        if p.n == FIRST and p.speed == 1 and off < -reach:
            return self.nothing_there()                # the first one stays there until he hits it
        if p.speed < 1:
            off *= 0.4 if p.kind == "last" else 0
        if p.kind == "song":
            return self.in_the_song(p, off)
        if not p.good or abs(off) > reach:
            return self.miss(p, off, "Bad ball, let it go" if not p.good else "Too early" if off < 0 else "Too late")
        side, up = self.beside(p)
        room = NEAR + 9 * min(self.aid, 2)          # more of it for somebody who misses a lot
        if p.speed == 1 and (abs(side) > room or abs(up) > room):
            beside = ("left" if side < 0 else "right") if abs(side) - room > abs(up) - room else "high" if up < 0 else "low"
            return self.miss(p, -0.1, "Ring too %s" % (beside if beside in ("high", "low") else "far " + beside))
        self.contact(p, off / reach, 0 if p.speed < 1 else up)

    def swoosh(self):
        """Where the bat was a moment ago, from the plate round to his left."""
        one = Line([], "#fff6dc", 3, layer="air", alpha=0.75)
        for n in range(1, 12):
            first, last = max(0, n - 6), min(n, 9)
            one.points = [(262 + 70 * math.cos(k * 0.3 - 0.35), 216 - 24 * math.sin(k * 0.3 - 0.35)) for k in range(first, last + 1)]
            one.wide = 3 if n < 8 else 2
            one.alpha = 0.75 if n < 7 else 0.75 - 0.15 * (n - 6)
            yield 0.016
        one.remove()

    def beside(self, p):
        """How far the ring is next to the ball, and how far under it. What counts is where he sees the ball, or where it was going to be."""
        x, y = self.ring.x, self.ring.y - RING
        out = []
        for ring, now, there in ((x, p.ball.x, p.to[0]), (y, p.ball.y - p.ball.z - 14 * p.ball.scale, p.to[1])):
            low, high = min(now, there), max(now, there)
            out.append(ring - high if ring > high else ring - low if ring < low else 0)
        return out

    def poses(self, *those):
        """The pictures of a swing, each for so many seconds."""
        self.cancel(getattr(self, "moving", None))

        def go():
            for seconds, picture in those:
                self.thor.picture = picture
                yield seconds
            self.thor.picture = "batter_ready"
        self.moving = self.run(go())

    def spins(self, turns, sits=0):
        """He turns round, and when sits isn't 0 he sits on the ground for that long."""
        self.poses(*([(0.06, "batter_hit"), (0.05, "batter_through")] + [(0.07, "batter_done"), (0.07, "batter_spin_3"), (0.07, "batter_spin_2"), (0.07, "batter_spin_1")] * turns
                     + ([(sits, "batter_sit")] if sits else [])))
        if sits:
            self.after(0.12 + 0.28 * turns, self.sits)

    def nothing_there(self):
        """He swings at nothing, and that turns him round."""
        self.why("Wait for the ball")
        if not self.dizzy():
            self.busy = 0.9
            self.spins(2)

    def dizzy(self):
        """Three times round in a few seconds is too much, and he has to sit down for a moment."""
        self.turned = [t for t in self.turned if self.time - t < 6] + [self.time]
        if len(self.turned) < 3:
            return False
        self.turned = []
        self.busy = 2.6
        self.why("Dizzy! Swing only once", seconds=2)
        self.spins(2, 1.7)
        return True

    def miss(self, p, off, text):
        """The earlier he swings, the more often he turns round. When he's too late the bat gets away from him."""
        if p.good:
            self.no_hit(off)
        p.swung = True
        self.why("Oh no." if p.kind == "last" else text)
        if p.kind != "last" and self.dizzy():
            return
        if off > 0 and p.kind != "last":
            return self.run(self.bat_flies())
        sits = off < -0.45
        self.busy = 1.15 if sits else 0.75
        self.spins(2 if sits else 1, 0.5 if sits else 0)

    def bat_flies(self):
        """It lands next to the one who throws, and somebody gives Thor a new one."""
        self.busy = 1.3
        self.poses((0.08, "batter_hit"), (0.08, "batter_through"), (1.1, "batter_empty"))
        yield 0.12
        loose = Actor("loose_bat", 330, 270, z=60)
        self.sound("whoosh")
        loose.turn(1080, 0.8)
        loose.grow(0.45, 0.8)
        yield loose.toss(366, 214, 0.8, 90)
        self.sound("stick")
        self.kid.hop(18)
        self.burst("dust", loose, 6)
        yield 1.6
        loose.remove()

    def sits(self):
        self.burst("dust", self.thor, 10)
        self.sound("fall_grass")

    def crack(self, p, much):
        """The bat hits it, and for a moment nothing moves."""
        p.over = p.hit = True
        self.misses, self.aid = 0, max(self.lost, self.aid - 0.34)
        self.balls.remove(p)
        for one in p.circle:
            one.remove()
        self.poses((0.13, "batter_hit"), (0.09, "batter_through"), (0.2 if self.singing else 0.4, "batter_done"))
        self.sound("crack")
        self.freeze(0.03 + 0.06 * much)
        self.shake(2 + 4 * much, 0.18)
        self.burst("sparks", (p.ball.x, p.ball.y - p.ball.z - 10), 5 + int(6 * much))
        self.kid.picture = "kid_look"
        return {"ball": p.ball, "x0": p.ball.x, "y0": p.ball.y - p.ball.z, "time": 0, "n": p.n, "tail": [], "old": []}

    def contact(self, p, way, up):
        """Early goes left, late goes right. The ring a little under the ball sends it over the fence, on top of it and it only rolls."""
        self.busy = 0.45
        far, easy = abs(way), 6 * min(self.aid, 2)
        hit = self.crack(p, 1 - far)
        if p.kind in ("last", "golf"):
            hit.update(x=330, y=30, seconds=2.4, high=300, last=True)
        elif up < -13 - easy:
            return self.run(self.rolls(hit, way))
        elif up > 16 + easy:
            return self.run(self.straight_up(hit))
        else:
            hit.update(x=320 + 268 * way, y=134 + 10 * far * far, seconds=1.65 - 0.25 * far, high=760)
            side = "Early" if way < -0.2 else "Late" if way > 0.2 else None
            if side and side not in self.taught:
                self.taught.append(side)
                self.why("Early, so it goes left" if side == "Early" else "Late, so it goes right", seconds=1.5)
            self.who_gets(hit)
            # once a gull is faster than everybody in the boats
            if not self.thief and p.n > FIRST + STRANGE and far < 0.9:
                self.thief = hit["gull"] = Actor("gull-flap", 660 if hit["x"] > 320 else -20, 40, layer="air", shadow=False)
        self.hits.append(hit)

    def who_gets(self, hit):
        """The boat that can get there rows over, and one that's full doesn't. They row harder for somebody who doesn't have many."""
        x = hit["x"]
        far = (150 if len(self.boats) < 3 or self.got * 2 < hit["n"] - FIRST else 96) + 70 * self.aid
        near = [b for b in self.boats if b.has < HOLDS and abs(b.x - x) < far]
        hit["boat"] = b = min(near, key=lambda b: abs(b.x - x)) if near else None
        if b:
            hit["x"] = x = clamp(x, 188, 560)          # nobody rows behind the board
            b.wants = x
            b.row = max(56, abs(b.x - x) / (hit["seconds"] * 0.8))

    def in_the_song(self, p, off):
        """Only the beat counts now, and every ball knows its boat."""
        if abs(off) > min(ON_BEAT + 0.035 * self.aid, self.reach()):
            p.swung = True
            self.why("Too early" if off < 0 else "Too late", seconds=0.7)
            self.no_hit(off)
            if not self.dizzy():
                self.busy = 0.7
                self.spins(1)
            return
        self.busy = 0.2
        hit = self.crack(p, 0.3)
        p.word.color = "#ffd24a"
        p.word.pop(1.35)
        b = self.boats[p.boat]
        b.row = 90
        b.wants = b.home + random.uniform(-14, 14)
        hit.update(x=b.wants, y=134, seconds=1.15, high=p.high, boat=b)
        self.hits.append(hit)

    def rolls(self, hit, way):
        """He hit the top of it, so it only rolls, and the one who throws has to jump over it."""
        ball = hit["ball"]
        self.why("Ring too high, so it rolls", seconds=1.5)
        x = 320 + 30 * way
        self.after(0.35, self.kid.hop, 26, 0.5)
        ball.z = 0
        for to, y, k, seconds in ((x, 214, 0.5, 0.5), (320 + 90 * way, 160, 0.3, 0.7)):
            ball.grow(k, seconds)
            ball.turn(ball.angle + 720, seconds)
            yield ball.glide(to, y, seconds)
        self.sound("board")
        yield 0.5
        ball.remove()

    def straight_up(self, hit):
        """He got too far under it, so it goes up, and what goes up comes down."""
        ball = hit["ball"]
        self.why("Ring too low, so it goes up", seconds=1.5)
        ball.layer = "air"
        ball.y, ball.z = 294, 294 - hit["y0"]
        ball.shadow = False
        self.busy = 1.9
        ball.turn(ball.angle + 1400, 1.7)
        yield ball.glide(300, 294, 0.1)
        for z, seconds in ((330, 0.45), (350, 0.35), (120, 0.4)):
            step = (z - ball.z) / seconds
            while (z - ball.z) * step > 0:
                ball.z += step * self.dt
                ball.x += (254 - ball.x) * 2 * self.dt
                yield
        self.sound("board")
        self.shake(3, 0.2)
        self.burst("stars", (254, 180), 7)
        self.poses((0.8, "batter_sit"))
        self.sits()
        yield ball.toss(196, 292, 0.5, 50)
        ball.remove()

    def grabbed(self, hit):
        """The gull takes it home. That one counts too, because it isn't his fault."""
        ball, gull = hit["ball"], hit["gull"]
        self.sound("gull")
        ball.scale = 0.4
        ball.stop()
        gull.attach(ball, 0, 6)
        gull.say("Mine!", 1)
        self.one_more((gull.x, gull.y + 40))
        if hit["boat"]:
            hit["boat"].say("Hey!", 1.2)
        gull.glide(-40 if gull.x < 320 else 680, 30, 2.2)
        self.after(2.3, gull.remove)

    def lands(self, hit):
        """In a boat, in the water, on the numbers or on the lantern of the crane."""
        x, y, ball, b = hit["x"], hit["y"], hit["ball"], hit["boat"]
        if b and abs(b.x - x) < 30:
            b.picture = b.name + "_up"
            self.jumps(b, 9)
            self.after(0.9, setattr, b, "picture", b.name)
            ball.remove()
            self.sound("catch")
            self.into_boat(b, 1.3 if not self.singing else 3.2)
            self.burst("drops", (b.x, 138), 6)
            self.after(1.4, self.goes_home, b)
            self.one_more((clamp(b.x, 60, 580), b.y - 52))
            if b.has == HOLDS and not self.singing:
                b.say("That's all I can take!", 2)
                self.tell("That one's full. Find another boat" if not self.told_full else "That one's full too", None, 2.6)
                self.told_full = True
            return
        full = [b for b in self.boats if b.has >= HOLDS and abs(b.x - x) < 40]
        if full:
            self.sound("board")
            full[0].say("No more room!", 1.2)
            self.jumps(full[0], 6)
            ball.toss(x + random.choice((-40, 40)), 134, 0.5, 34)
            self.after(0.5, self.splash, ball)
        elif abs(x - 116) < 42:
            self.sound("board")
            self.board.wiggle()
            for card in self.cards:
                card.wiggle()
            self.float("Bonk!", (x, y - 30))
            ball.toss(x + 14, 176, 0.5, 30)
            self.after(0.6, ball.remove)
        elif abs(x - self.hook.x) < 20:
            self.sound("metal")
            self.hook.turn(38, 0.2)
            self.after(0.25, lambda: self.hook.turn(-26, 0.3))
            self.after(0.6, lambda: self.hook.turn(0, 0.4))
            ball.toss(x + 20, 134, 0.5, 14)
            self.after(0.5, self.splash, ball)
        else:
            self.splash(ball)
        if not self.singing:
            self.float("Splash!", (self.free_water(x), y - 16))

    def free_water(self, x):
        """The spot next to x where words don't lie on a boat or on the board."""
        return min(range(190, 581, 10), key=lambda at: abs(at - x) + 6 * max(0, 52 - min([abs(at - b.x) for b in self.boats] or [99])))

    def goes_home(self, b):
        """Back to his own spot, so they don't end up on top of each other."""
        if not [h for h in self.hits if h.get("boat") is b]:
            b.wants, b.row = b.home, 40

    def splash(self, ball):
        self.burst("drops", (ball.x, 136), 10)
        self.sound("splash")
        ball.remove()

    # ---- everything that moves

    def update(self, dt):
        self.busy, self.wild = max(0, self.busy - dt), max(0, self.wild - 0.8 * dt)
        self.update_place(dt)
        self.hold_ring()
        self.help_him()
        for p in list(self.balls):
            p.step(dt)
            if p.circle and self.turns % 2:
                self.closes(p)
            if p.far > 1 + (self.reach() + LATE) / p.seconds + 0.03:
                self.went_by(p)
        for hit in list(self.hits):
            self.fly(hit, dt)

    def hold_ring(self):
        """The ring is where he holds it, and the ball that comes pulls it over a little."""
        self.hand.steer(330 if self.arrows[0] or self.arrows[1] else 1500, AREA)
        x, y = self.hand.x, self.hand.y
        p = self.next_ball()
        if p and p.good and p.far > 0.15:
            k = self.pull * clamp((p.far - 0.15) / 0.45, 0, 1)
            x, y = mix(x, p.to[0], k), mix(y, p.to[1] + 4, k)
        k = min(1, self.dt * 16)
        self.ring.x, self.ring.y = mix(self.ring.x, x, k), mix(self.ring.y, y + RING, k)

    def help_him(self):
        """The key under the ring for the first few, when he missed, and when a ball waits for him. Or what was off."""
        p = self.next_ball()
        if self.time < self.told:
            return self.tip.show()
        self.reason.alpha = 0
        if not p or self.over or not (p.n < FIRST + 5 or self.aid >= 1 or p.speed < 1):
            return self.tip.show()
        if p.good:
            self.tip.show("space", "Swing", now=p.speed < 1 or p.left < 0.5)
            self.tip.alpha = max(0.85, self.tip.alpha)  # it's night, so pale would be too dark
            return
        self.tip.show()
        if p.helped and p.far > 0.2:
            self.why("Let it go", seconds=0.1)

    def closes(self, p):
        """A circle that gets smaller until the ball is there."""
        left = 1 - p.far
        r = 13 + 52 * max(0, left)
        if p.speed < 1 and p.kind != "last":
            r = 17 + 3 * math.sin(self.time * 7)
        x, y = p.to
        points = [(x + r * a, y + r * b) for a, b in ROUND]
        for one, most in zip(p.circle, (0.55, 1)):
            one.points = points
            one.alpha = clamp(1.3 - left * 1.3, 0, 1) * most
        p.circle[1].color = NOW if p.good and (p.speed < 1 or abs(p.time - p.seconds - LATE) < self.reach()) else CLOSES if p.good else BAD

    def went_by(self, p):
        """Nobody hit it. That's right when it was a bad one."""
        p.over, p.hit = True, False
        self.balls.remove(p)
        p.ball.remove()
        for one in p.circle:
            one.remove()
        if p.kind in ("last", "golf"):
            return
        self.sound("glove")
        if p.good and not p.swung:
            self.no_hit()
            self.why("Strike, that one was good" if p.kind != "song" else "Too late", seconds=1.1 if p.kind != "song" else 0.6)
        elif not p.good and not p.swung:
            self.why("Good eye!", "#b6f2a0")
            if p.kind in ("high", "wide"):
                self.shake(3, 0.2)
                self.after(0.12, self.sound, "metal")

    def fly(self, hit, dt):
        hit["time"] += dt
        last = hit.get("last")
        f = min(1, hit["time"] / hit["seconds"])
        ball = hit["ball"]
        k, size = leaving(f, 12 if not last else 40)
        ball.x = mix(hit["x0"], hit["x"], k)
        ground = mix(GROUND, max(hit["y"], 128), k)
        up = hit["high"] * 4 * f * (1 - f) * size
        ball.y, ball.scale = ground, max(size, 0.2 if not last else 0.08)
        ball.z = max(0, ground - mix(hit["y0"], hit["y"], k) + up)
        ball.shadow = not last
        ball.angle += 900 * dt
        self.tail(hit)
        if hit.get("gull") and f > 0.3:
            to = ball.x, ball.y - ball.z
            if hit["gull"].toward(to[0], to[1], 700 * dt) or f > 0.8:
                self.hits.remove(hit)
                self.no_tail(hit)
                return self.grabbed(hit)
        for g in self.gulls:
            if g.picture == "gull-standing" and abs(g.x - hit["x"]) < 50 and f > 0.6:
                self.run(self.flies_off(g))
        if f >= 1:
            self.hits.remove(hit)
            self.no_tail(hit)
            if last:
                ball.remove()
            else:
                self.lands(hit)

    def tail(self, hit):
        """Three small balls behind it that fade."""
        ball = hit["ball"]
        hit["old"].append((ball.x, ball.y - ball.z - 14 * ball.scale, ball.scale))
        if not hit["tail"]:
            hit["tail"] = [Actor("baseball", ball.x, 0, alpha=0, layer="air", shadow=False) for _ in range(3)]
        for n, one in enumerate(hit["tail"]):
            at = len(hit["old"]) - 1 - (n + 1) * 4
            if at >= 0:
                x, y, scale = hit["old"][at]
                scale *= 0.85 - n * 0.13
                one.x, one.y, one.scale, one.alpha = x, y + 14 * scale, scale, 0.42 - n * 0.11
        if len(hit["old"]) > 16:
            hit["old"].pop(0)

    def no_tail(self, hit):
        for one in hit["tail"]:
            one.remove()

    def demo(self):
        def there():
            p = self.next_ball()
            return p and p.good and (p.speed < 1 or p.time > p.seconds)
        for _ in range(5):
            yield self.until(there, 7)
            yield 0.05
            yield self.tap("space")
            yield 0.5
