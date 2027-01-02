"""The first game ever, December 2, 2025, against Spanaway Lake. We get the ball six times, every time they try something else, and the last run decides it."""
import math
import random
from minigame import Actor, KeyPlate, Words, chance, clamp, crowd, pictures, shuffled
from field import DEEP, FAR, FEET, LONG, PAST, SKY, WIDE, YARD, ZONE
from first_game import LAKE, TWO, FirstGame
from players import BIG, EARLY, REACH, RUN, Flag, Girl, Player, team

# our team in the teal jersey
OURS = team("jersey", 7, dives=False)
# what the guests brought, the puddles, and Thor when he slips, sits there or won
pictures("guests.png", 76, 84, ["blanket0", "blanket1", "blanket2", "poster0", "poster1", "poster2"], whole=True)
pictures("puddles.png", 220, 64, ["puddle0", "puddle1", "puddle2", "puddle3"], whole=True)
pictures("slips.png", 92, 58, ["slips0", "slips1", "slips2", "slips3"], whole=True)
pictures("digits.png", 12, 16, ["digit%d" % i for i in range(10)], whole=True)
# people who come down to the fence for the last run, ours first
HOME, AWAY = ["home%d" % i for i in range(8)], ["away%d" % i for i in range(6)]
pictures("fans.png", 64, 80, ["%s-%s" % (who, what) for who in HOME + AWAY for what in ("stand", "cheer")], whole=True)

# what the people from Spanaway Lake wear
GUESTS = "#e8e4dc #a32a32 #5b2230 #3a4152 #8d93a0"
# every time we have the ball: what the line on top says, what's under it, and who comes at him, one row after the other
DRIVES = (("Run to the end zone!", "You run by yourself. Press the key you see.", (1, 2, 1, 2)),
          ("Run to the end zone!", "Some of them come from the sides now.", (1, "sides", 1, "sides")),
          ("The grass is wet. Only turn!", "You slip when you spin.", (1,)),
          ("Everybody guards one spot now.", "Run through the gap between them.", ("three", "four")),
          ("Now five of them come at once!", "Spin when the key lights up.", (5, 1)))
# how fast he runs, a little faster every time, and in the last run
PACE = (5.4, 5.8, 5.8, 6.2, 6.8, 7.4)
# where the ones stand who guard a spot, so there's a gap between two of them
SPOTS = {"three": (-9, 0, 9), "four": (-13.5, -4.5, 4.5, 13.5)}
# how much too early he can press Space, and it still helps
EARLIER = 0.45
# how far two or more of them reach for somebody who doesn't spin, or just running to the side would be enough to get past them
BOTH = 2.3
# he starts on his own goal line, and for the last run far behind it. This is who comes then, with where on the field he meets them
START, BACK, LAST = 0, -8, ((2.5, 1), (10.5, "three"), (18.5, 2), (26.5, "four"), (34.5, 5), (41.5, 1), (47.5, "sides"))


class Watcher(Actor):
    """Somebody at the edge of the field who jumps when something goes well for her team, until the time in glad is over."""

    def __init__(self, name, **more):
        Actor.__init__(self, name + "-stand", 0, 0, **more)
        self.name, self.glad, self.jumps, self.beat = name, 0, False, random.uniform(0, 6)
        # True while she's on the field and not at the sideline
        self.away = False

    def shown(self, now):
        if self.away:
            self.alpha = 0
            return
        if (self.glad > now) != self.jumps:
            self.jumps = not self.jumps
            self.picture = self.name + ("-cheer" if self.jumps else "-stand")
            self.flip = self.jumps and chance(0.5)
            self.z = 0
        if self.jumps:
            self.z = abs(math.sin(now * 8 + self.beat)) * 13 * self.scale


class Opponent(Girl):
    """Somebody from Spanaway Lake. As long as she's far away she only moves every third step, because nobody sees that and it's a lot less work."""
    step = 0

    def stands(self, field, side, up):
        self.step += 1
        if up - field.up < 22 or self.step % 3 == 1:
            Girl.stands(self, field, side, up)


class Rival(Opponent):
    """One who comes at him. It's 40 degrees and her first game too, so she sees a little late where he goes.

    When she's alone she makes up her mind a moment before she's there. From then on she runs to where he would be, so a turn fools her.
    """
    late, thinks = 0.3, 0
    # how long before they meet she makes up her mind, where she thinks he is after that and how fast he goes, and the way he should turn
    sure, guess, goes, way = 0, None, 0, 0

    def chase(self, him, dt):
        if self.alone and self.does in ("runs", "jumps"):
            if self.guess is None and self.up - him.field.up < self.sure * (him.fast + self.fast):
                self.decides(him)
            if self.guess is not None:
                return self.runs_there(him, dt)
        self.thinks += (him.rush - self.thinks) * min(1, dt / self.late)
        was, him.was = him.was, self.thinks
        what = Girl.chase(self, him, dt)
        him.was = was
        if what == "missed" and not self.alone and not him.spins and abs(self.side - him.side) < BOTH:
            return "got it"
        return what

    def decides(self, him):
        self.guess, self.goes = him.side, him.rush

    def runs_there(self, him, dt):
        """She runs to where he would be if he went on like that."""
        self.guess = clamp(self.guess + self.goes * dt, 0.6 - WIDE, WIDE - 0.6)
        side, was = him.side, him.was
        him.side, him.was = self.guess, self.goes / 1.6
        what = Girl.chase(self, him, dt)
        him.side, him.was = side, was
        return what and ("got it" if abs(self.side - side) < REACH and not him.spins else "missed")


class Post(Opponent):
    """One of a whole row who guard one spot each. She only takes a step or two, so there's a gap next to her."""

    def __init__(self, name, side, up):
        Girl.__init__(self, name, side, up, 0, 0)
        self.post = side

    def chase(self, him, dt):
        far = self.up - him.field.up
        if self.does == "has it":
            self.side += (self.beside - self.side) * min(1, dt * 12)
        if self.does not in ("waits", "jumps") or far > 14:
            return None
        self.side += clamp((self.post + clamp(him.side - self.post, -1.4, 1.4) - self.side) * 5, -4, 4) * dt
        close = abs(him.side - self.side)
        if self.does == "waits" and far < 3.6 and close < 4.4:
            self.does, self.since, self.falls = "jumps", 0, 1 if him.side > self.side else -1
        if self.does == "jumps":
            self.since += dt
            self.leap = clamp(self.since / EARLY, 0, 1)
            self.z = 14 * math.sin(self.leap * math.pi)
        if far > 0.5:
            return None
        if self.does == "waits":
            self.does = "stays"
            return None
        self.does, self.z, self.leap = "lies", 0, 1
        # somebody who runs straight through the gap has more room than somebody who only runs to the side
        reach = REACH + (0.6 if abs(him.rush) > 7 else 0)
        return "got it" if close < reach and not him.spins else "missed"

    @property
    def seen(self):
        return self.side + (self.leap * self.falls * 1.2 if self.does in ("jumps", "lies") else 0), self.up

    def shown(self, dt):
        if self.does == "waits":
            self.runs(dt, 0.6)
        else:
            Girl.shown(self, dt)


class Gate(Rival):
    """One of two who wait at the sidelines and come in at the same moment, so they close like a gate."""

    def __init__(self, name, way, up, fast):
        Girl.__init__(self, name, way * 13.6, up, way * 1.2, fast)
        self.wakes = 13

    @property
    def seen(self):
        """She flies in from the side, so her feet are out there and her hands are where he is."""
        self.falls = 1 if self.apart < 0 else -1
        return self.side + (self.apart * 1.4 * self.leap if self.does in ("jumps", "lies") else 0), self.up


class OpeningNight(FirstGame):
    """Five drives with two tries each, and then one run over the whole field with everybody on their feet."""
    title = "The first game ever"
    how = "You have the ball. Run to the end zone before somebody pulls one of your flags. We get the ball six times, so score more than Spanaway Lake."
    clock = None
    goals = ("Score two touchdowns", "Get more than 25 points", "Beat Spanaway Lake")
    sounds_like = "stadium"
    # the key he needs next hangs beside him the whole time
    guides = True
    # that key, who he pressed Space for a moment too early, the words on the plate, and how much easier it is because he lost before
    tip = soon = note = None
    easy = hammers = extra_spins = 0
    # how much harder the end is for somebody who scores nearly every time, and how much too early Space still helps now
    sharp, early = 0, EARLIER

    # True while the game plays by itself behind the start sign
    demoing = False

    def start(self):
        # which drive it is, if he slips on this one, and how many missed him in this moment
        self.nth, self.wet, self.misses, self.pace = 0, False, 0, PACE[0]
        # if everybody stands there already, if it's the last run, and who's on the grass where Thor was
        self.ready = self.last = False
        # which way he ran a moment ago, and the rows he has already seen in slow motion
        self.ran, self.slowed = 0, 0
        # if he walks back to the middle of the field now, because the others come to him there
        self.meets = None
        self.down_there = None
        # the flag that somebody holds up at the very end
        self.extra = None
        self.puddles, self.team = [], []
        # what stands around the field, as (what, side, how far up, how big, how high), and where he was when it rolled the last time
        self.scenery, self.rolled, self.turn = [], None, 0
        self.easy = min(3, self.lost_rounds)
        FirstGame.start(self)
        self.thor.rest = 0.2
        self.digits = [Actor("digit0", 0, 0, joint="middle", shadow=False) for i in range(4)]
        self.sets(START, self.rows(START))

    # ---- the stadium

    def puts(self, actor, side, up, big=1, high=0, reach=FAR):
        """It stands there for good and goes by. You see it from as far away as reach."""
        self.scenery.append((actor, side, up, big, high, reach))
        self.rolled = None
        return actor

    def rolls(self):
        """Everything around the field goes by. What's far away hardly moves, so that takes turns."""
        up = self.field.up
        if up == self.rolled:
            return
        everything = self.rolled is None or abs(up - self.rolled) > 1
        self.rolled = up
        self.turn += 1
        turn = self.turn
        for actor, side, at, big, high, reach in self.scenery:
            turn += 1
            far = at - up
            if far > 13 and turn % (4 if far > 26 else 2) and not everything:
                continue
            if far > reach or far < -PAST:
                actor.alpha = 0
                continue
            size = DEEP / (DEEP + max(far, 0.8 - DEEP))
            actor.x, actor.y, actor.scale = 320 + side * YARD * size, SKY + (FEET - SKY) * size, size * big
            actor.alpha = 1 if far < reach - 6 else (reach - far) / 6
            if high:
                actor.z = high * YARD * size
        self.board()

    def places(self):
        """Our people sit on the right and the guests on the left, both teams stand at the sidelines."""
        air = self.field.air
        self.home, self.guests, self.things = [], [], []
        for up in range(3, 92, 8):
            # far away they stand so close together that every third block is enough
            reach = 96 if up % 24 == 3 else FAR
            self.home.append(self.puts(crowd("stand", rows=6, x=0, y=0, wide=150, mix=up + 32, tint=air), 32.4, up, 1.6, 0.5, reach))
            self.guests.append(self.puts(crowd("stand", rows=5, colors=GUESTS, x=0, y=0, wide=150, mix=up + 71, tint=air), -32.4, up, 1.6, 0.2, reach))
        for i in range(6):
            up = 2.8 + i * 8
            # a blanket over the knees of two of them, and a poster that sticks out over the heads
            self.puts(Actor("blanket%d" % (i % 3), 0, 0, shadow=False, tint=air), -28 - i * 2 % 3 * 2.2, up, 0.6, 0.2)
            self.things.append(self.puts(Actor("poster%d" % (i * 2 % 3), 0, 0, joint=(38, 84 + 70), shadow=False, tint=air), -29.6 - i * 7 % 5, up, 0.75))
        for up in range(8, 60, 10):
            self.puts(Actor("paw_box", 0, 0), 20, up, 0.8)
        self.ours = [self.puts(Watcher(who, tint=air), 17.4, 9 + i * 11, BIG) for i, who in enumerate(OURS[1:6])]
        self.lake = [self.puts(Watcher(who, tint=air), -17.4, 13 + i * 11, BIG) for i, who in enumerate(LAKE[:5])]
        for up in (LONG, LONG + ZONE):
            for side in (-WIDE, WIDE):
                self.puts(Actor("cone", 0, 0), side, up, 0.8)

    def board(self):
        """The score on the scoreboard behind the end zone."""
        size = 2 * self.field.size(LONG + ZONE + 6)
        fence = self.field.fence
        for i, digit in enumerate(self.digits):
            points = self.theirs if i > 1 else self.score
            digit.picture = "digit%d" % (points % 10 if i % 2 else points // 10 % 10)
            digit.x, digit.y, digit.scale = fence.x + (-140 + i * 12 + i // 2 * 15) * size, fence.y + 0.1, size
            digit.z = 56 * size

    def glad(self, who, seconds=1.4, loud=False):
        """One side of the stadium is happy: the people in the stand and the team in front of it. You only hear them when it's big."""
        stand = self.home if who is self.ours else self.guests
        if loud:
            self.cheer(stand, seconds)
        else:
            for some in stand:
                some.wave(seconds)
        for one in who:
            one.glad = self.time + seconds + one.beat * 0.05
        if who is self.lake:
            for poster in self.things:
                poster.hop(26, 0.36)

    # ---- his hands

    def wants(self):
        """Where he wants to go. When the others come to him he walks to the middle by himself."""
        return 0 if self.meets is not None else FirstGame.wants(self)

    def does(self):
        """He spins. On wet grass that doesn't work."""
        if self.live and self.wet:
            self.sound("whoosh")
            return self.falls("slips", "You slipped!")
        what, girl, left = self.next_one()
        if what in ("turn", "spin", "gate") and self.thor.long < left < self.thor.long + self.early and not self.thor.spins:
            # a moment too early is fine, he starts when it helps. Hammering on the key isn't
            self.hammers = self.hammers + 1 if self.soon is girl else 0
            self.soon = girl
            if self.hammers < 2:
                return
        elif self.live and (self.thor.dizzy > 0.15 or self.thor.spins and self.thor.spun > 0.25):
            # one more spin while he's still in the last one or dizzy from it. Pressing twice quickly is fine, but not the whole time
            self.extra_spins += 1
            if self.extra_spins > 1:
                self.sound("whoosh")
                return self.falls("sits", "Too many spins!")
        FirstGame.does(self)

    def press(self, key):
        # he runs up the field by himself, so nobody should spin because he wants to go up
        if key != "up" or not self.guides:
            FirstGame.press(self, key)

    def next_one(self):
        """What helps against the next one, who she is, and how many seconds until she's there."""
        up = self.field.up
        ahead = [g for g in self.girls if g.up > up + 0.5 and (g.does in ("runs", "jumps") or isinstance(g, Post) and g.does == "waits")] if self.live else ()
        if not ahead:
            return None, None, 9
        girl = min(ahead, key=lambda g: g.up)
        what = "gap" if isinstance(girl, Post) else "gate" if isinstance(girl, Gate) else "turn" if girl.alone else "spin"
        return what, girl, (girl.up - up - 0.5) / (self.pace + girl.fast)

    def gap(self, girl):
        """The middle of the closest gap in her row."""
        row = sorted(g.post for g in self.girls if isinstance(g, Post) and abs(g.up - girl.up) < 1)
        gaps = [(a + b) / 2 for a, b in zip(row, row[1:])] + ([-13, 13] if len(row) == 3 else [])
        return min(gaps, key=lambda side: abs(side - self.thor.side))

    def helps(self):
        """Hangs the key he needs next beside him. It's pale when it comes and bright when it's time."""
        if not self.guides or self.hint:
            return
        thor = self.thor
        what, girl, left = self.next_one()
        if self.soon and (girl is not self.soon or left <= thor.long - 0.05):
            if girl is self.soon:
                FirstGame.does(self)
            self.soon = None
        if what == "gap" and left < 2.4:
            far = self.gap(girl) - thor.side
            if abs(far) > 1.4:
                return self.hangs("right" if far > 0 else "left", "Gap")
        elif what == "turn" and girl.guess is not None and not thor.spins:
            way = self.way_for(girl)
            if thor.rush * way < 3 and abs(thor.side - girl.guess) < REACH + 0.7:
                return self.hangs("right" if way > 0 else "left", "Turn")
        elif what in ("spin", "gate") and left < thor.long + self.early and not thor.spins:
            return self.hangs("space", "Spin", left < thor.long + 0.1)
        self.hangs()

    def way_for(self, girl):
        """Which way he should turn: back when he runs to one side, or to where there's more room."""
        if not girl.way:
            thor = self.thor
            girl.way = (-1 if thor.rush > 0 else 1) if abs(thor.rush) > 2 else -1 if thor.side > 1 else 1
        return girl.way

    def demo(self):
        """The start sign hangs on the right, so the key goes to his left."""
        self.demoing = True
        yield from FirstGame.demo(self)

    def hangs(self, key=None, word="", now=True):
        """The key is on the side he should go to, and not over his head, because that's where they come from."""
        if not self.tip:
            if not key:
                return
            self.tip = KeyPlate(key, word, self.thor, 84, 72)
        if key:
            self.tip.aside = (-84 if key == "left" or self.demoing else 84), 78
        self.tip.show(key, word, now)

    def shows_key(self, key=None):
        """The same key while everything waits for him."""
        if not self.guides:
            return FirstGame.shows_key(self, key)
        self.hangs(key, "Spin" if key == "space" else "Turn")
        self.hint = self.tip if key else None
        if key:
            self.tip.key = key

    def tells(self, what, tone="bad", seconds=1.3):
        """A few words on a dark plate, high enough that nobody runs behind them."""
        if self.note:
            self.note.remove()
        self.note = note = Words(what, 320, 84, size=2, color="#ffb09a" if tone == "bad" else "#ffe08a", plate=True, layer="screen")
        self.after(seconds, note.remove)

    def guarding(self, why):
        """Spinning around for nothing twice makes him so dizzy that he has to sit down."""
        self.falls("sits", "Too many spins!")

    def falls(self, how, why):
        """He's on the ground, so the play is over."""
        thor = self.thor
        self.ends(self.field.up)
        way = -1 if thor.rush < 0 else 1
        self.down_there = one = Actor("slips0" if how == "slips" else "thor_sits", thor.x, thor.y + 1, scale=BIG, flip=way < 0, tint=self.field.air)
        thor.alpha = 0
        self.tells(why)
        self.sound("splash" if how == "slips" else "fall_grass")
        self.glad(self.lake, 1)
        self.run(self.slides(one, way) if how == "slips" else self.sits(one))

    def slides(self, one, way):
        """He slides on his belly, and the water flies up."""
        one.glide(clamp(one.x + way * 92, 70, 570), one.y, 0.55)
        for step in range(6):
            one.picture = "slips%d" % min(3, step)
            self.burst("drops", (one.x + way * 40, one.y - 8), 5)
            yield 0.09

    def sits(self, one):
        """He plops down and sees stars."""
        one.z = 26
        for step in range(7):
            one.z = max(0, one.z - 4.4)
            yield
        one.thump(1)
        for step in range(4):
            self.burst("stars", (one.x, one.y - 92), 3)
            one.angle = -5 if step % 2 else 5
            yield 0.16
        one.angle = 0

    # ---- the run

    def teaches(self, across):
        """True while everything waits until he does what helps. It waits when they're so close that it works right then."""
        thor = self.thor
        what, girl, left = self.next_one()
        if what not in self.lesson or left > (girl.sure if what == "turn" else thor.long - 0.1):
            return False
        way = self.way_for(girl)
        if what == "turn":
            girl.decides(thor)
        self.waited += self.dt
        if self.waited > 6 or thor.spins or what == "turn" and across * way > 0:
            self.learned(what)
            return False
        if not self.hint:
            self.call(*{"turn": ("She's close. Turn!", "Run past her on the other side."), "spin": ("Two of them. Spin!", "Nobody gets your flag while you spin."),
                        "gate": ("One on every side. Spin!", "Nobody gets your flag while you spin.")}[what])
            self.shows_key("space" if what != "turn" else "left" if way < 0 else "right")
        return True

    def learned(self, what):
        """He goes on just as fast as he was, or he'd still be in the middle of them when his spin is over."""
        FirstGame.learned(self, what)
        self.thor.fast = self.pace

    def why(self, girl):
        if isinstance(girl, Post):
            return "Run through the gap!"
        if self.thor.dizzy > self.thor.rest:
            return "You spun too early"
        if not girl.alone:
            return "Spin when they're close!"
        return "Turn a bit sooner!" if self.thor.rush * girl.way > 3 else "Turn when she's close!"

    def update(self, dt):
        # he sprints when nobody's left between him and the end zone
        up = self.field.up
        self.push = 0 if any(g.up > up + 0.3 and g.does in ("waits", "runs", "jumps") for g in self.girls) else 0.1
        if self.meets is not None and not self.live:
            self.thor.side += clamp(self.meets - self.thor.side, -9 * dt, 9 * dt)
        self.helps()
        FirstGame.update(self, dt)
        if self.misses:
            self.gets_past(self.misses)
            self.misses = 0
        # whoever is behind him now is out of the picture
        for girl in [g for g in self.girls if g.up < self.field.up - PAST and not g.has]:
            self.girls.remove(girl)
            girl.remove()
        self.turns()
        if self.last and self.live:
            self.takes_a_breath()
        self.rolls()
        now = self.time
        for some in (self.ours, self.lake, self.team):
            for one in some:
                one.shown(now)
        if self.extra:
            self.extra.hangs(dt, 0)
        thor = self.thor
        thor.belt.alpha = thor.alpha
        if not thor.alpha:
            thor.ball.alpha = 0
        for puddle in self.puddles:
            if abs(puddle.up - self.field.up) < 0.8 and abs(puddle.side - thor.side) < puddle.wide and self.live and puddle.dry:
                puddle.dry = False
                self.splashes(thor.x, thor.y)

    def splashes(self, x, y):
        self.sound("splash")
        self.burst("drops", (x, y - 6), 12)
        for way in (-1, 1):
            drop = Actor("splash", x + way * 18, y + 2, scale=1.5, flip=way < 0, shadow=False)
            drop.glide(x + way * 46, y + 2, 0.3)
            self.after(0.3, drop.remove)

    def turns(self):
        """When he turns around while he runs, the grass flies."""
        thor = self.thor
        if self.live and thor.rush * self.ran < 0 and abs(thor.rush) > 3:
            self.burst("drops" if self.wet else "dust", (thor.x + (16 if thor.rush < 0 else -16), thor.y - 4), 4)
        if abs(thor.rush) > 3 or not self.live:
            self.ran = thor.rush

    def takes_a_breath(self):
        """In the last run everything gets slow when the five of them jump, and when the last two come from the sides."""
        for up in (LAST[4][0], LAST[-1][0]):
            if up > self.slowed and any(g.does == "jumps" and abs(g.up - self.field.up) < 6 for g in self.girls) and 0 < up - self.field.up < 8:
                self.slowed = up
                self.slow(1, self.thor, 0.35)

    def missed(self, girl):
        """She lies on the grass."""
        if self.thor.spins:
            self.thor.good = True
        self.misses += 1
        girl.thump(1)

    def gets_past(self, many):
        """A whole row of them missed him, unless somebody has his flag now. Then the words say why."""
        if any(g.has for g in self.girls):
            return
        self.sound("right")
        self.glad(self.ours, 0.7)
        if many > 1:
            self.tells("Both missed!" if many == 2 else "All five missed!", "good", 0.8)
        if many > 3:
            self.shake(5)

    def pulled(self, girl):
        FirstGame.pulled(self, girl)
        self.sound("whistle")
        self.glad(self.lake)

    # ---- one play

    def rows(self, line):
        """Who comes at him, as (where he meets them, who). It's about a second until the next ones, and a little less when he's good."""
        if self.last:
            return LAST
        kinds, apart = DRIVES[self.nth][2], self.pace * (1.6 + self.easy * 0.1 - self.tough * 0.055)
        rows, up = [], line + 8
        while up < LONG - 2:
            rows.append((up, kinds[len(rows) % len(kinds)]))
            up += apart + (0 if self.lesson else random.uniform(-0.5, 0.5))
        return rows

    def waits_at(self, meet, sees, fast):
        """How far up she has to stand, so that she meets him there. She starts running when he's as close as she sees."""
        return meet + fast * min((meet - self.field.up) / self.pace, sees / (self.pace + fast))

    def add_row(self, up, many):
        fast, names = 2.2 + self.tough * 0.35 - self.easy * 0.2, shuffled(LAKE)
        if many == "sides":
            up = self.waits_at(up, 13, fast)
            some = [Gate(who, way, up, fast) for way, who in zip((-1, 1), names)]
        elif many in SPOTS:
            some = [Post(who, side, up) for side, who in zip(SPOTS[many], names)]
        else:
            if self.wet:
                # nobody with a headscarf lands in a puddle
                names = [who for who in names if who != LAKE[3]]
            up = self.waits_at(up, 26, fast)
            side = clamp(self.thor.side + random.uniform(-6, 6), -11, 11) if many < 4 else 0
            some = [Rival(who, side, up, (i - (many - 1) / 2) * 2 if many > 1 else None, fast) for i, who in enumerate(names[:many])]
        for girl in some:
            girl.late = 0.31 - self.tough * 0.012
            girl.sure = self.sure
        self.girls += some

    def clean(self, line):
        FirstGame.clean(self, line)
        if self.down_there:
            self.down_there.remove()
            self.down_there = None
        self.thor.alpha, self.meets = 1, None

    def sets(self, line, rows):
        """Everybody stands where the play starts."""
        self.clean(line)
        # the better he is, the later he can see what they do
        tough = min(7, self.tough) if self.last else self.tough
        # the last two drives and above all the last run are for whoever scores nearly every time. After a lost round they aren't
        self.sharp = 0 if self.easy or self.nth < 3 else clamp((self.tough - 5) / 3, 0, 1) * (1 if self.last else 0.5)
        self.early = EARLIER - self.sharp * 0.25
        self.sure = 1.2 - tough * 0.06 + self.easy * 0.12 - self.sharp * 0.06
        if self.last:
            self.pace *= 1 + self.sharp * 0.03
        self.thor.long = 0.75 - tough * 0.03 + self.easy * 0.08
        for up, many in rows:
            self.add_row(up, many)
        self.field.roll()
        self.rolls()
        self.thor.look()
        for flag in self.thor.flags:
            flag.hangs(0.01, 0)
        for girl in self.girls:
            girl.shown(0)
            girl.stands(self.field, *girl.seen)
        self.ready, self.hammers = True, 0

    def down(self, line, rows):
        if not self.ready:
            self.sets(line, rows)
        self.ready = False
        yield 0.7
        self.live = self.thor.runs = True
        yield self.until(lambda: not self.live)

    # ---- the game

    def play(self):
        for self.nth in range(len(DRIVES)):
            self.pace = PACE[self.nth] * (1 - self.easy * 0.05)
            if self.nth == 1:
                self.lesson.append("gate")
            if self.nth == 2:
                yield from self.halftime()
                yield from self.their_ball()
                self.rains(True)
            yield from self.drive()
            if self.nth == 2:
                self.rains(False)
            yield from self.their_ball()
        yield from self.last_run()

    def drive(self):
        """Two tries to get to the end zone. The second one starts where he lost his flag."""
        job, why, kinds = DRIVES[self.nth]
        self.line, self.extra_spins = START, 0
        for which in (why, "This is your last try."):
            self.asks(job, which)
            yield from self.down(self.line, () if self.ready else self.rows(self.line))
            self.asks()
            if self.scored:
                break
            yield 1.4
        self.tough = clamp(self.tough + (2 if self.scored else -1.5), 0, 8)
        if self.scored:
            yield from self.touchdown()

    def rains(self, wet):
        """The puddles come and go."""
        self.wet = wet
        self.scenery = [thing for thing in self.scenery if thing[0] not in self.puddles]
        for puddle in self.puddles:
            puddle.remove()
        self.puddles = []
        for i in range(13 if wet else 0):
            what = (3, 1, 0, 2)[i % 4]
            puddle = Actor("puddle%d" % what, 0, 0, layer="floor", joint="middle", shadow=False, flip=chance(0.5))
            puddle.side, puddle.up, puddle.dry = (-9, 5, -1, 10, -6, 8, 2)[i % 7] + random.uniform(-2, 2), 7 + i * 3.9, True
            puddle.wide = (4.4, 2.9, 1.5, 5.6)[what]
            self.puddles.append(self.puts(puddle, puddle.side, puddle.up))

    def touchdown(self):
        """Six points, and then he tries for two more."""
        self.extra_spins = 0
        self.score += 6
        self.touchdowns += 1
        self.counts()
        yield from self.pull_it_off()
        self.asks("Run to the end zone again!", "You get two more points for it.")
        yield from self.down(TWO, ((TWO + 6.5, (2, "sides", 1, "three", 5)[self.nth]),))
        self.asks()
        if self.scored:
            self.score += 2
            self.float("+2", self.thor, "good")
            self.sound("win")
            self.glad(self.ours, 1)
            self.counts()
        yield 0.5

    def pull_it_off(self):
        """Somebody from his team pulls a flag off him, so the referee sees that it comes off."""
        self.sound("whistle-long")
        self.glad(self.ours, 2, True)
        yield from FirstGame.pull_it_off(self)

    def counts(self):
        """Which stars he has now. The third one is only there in the last run."""
        for n, yes in ((1, self.touchdowns > 1), (2, self.score > 25)):
            if yes:
                self.earn(n)

    # ---- the other team

    def answer(self):
        """How many points they make now. In the second half they're a little ahead all the time, but one touchdown is always enough."""
        low = self.score if self.half else 0
        for more in (7, 8, 6, 9):
            if low <= self.theirs + more <= self.score + 5:
                return more
        return 0

    def their_ball(self):
        """One of them runs past him with the ball, or somebody from our team stops her."""
        more, field = self.answer(), self.field
        self.call("Spanaway Lake has the ball.")
        runner, mate = Player(random.choice(LAKE)), Player(random.choice(OURS[1:]))
        ball = Actor("football", joint="middle", scale=1.1)
        side, up, stops = -7 if self.thor.side > -3 else 6, field.up + 27, field.up + 7
        while up > (field.up - 3.6 if more else stops):
            dt = self.dt
            up -= 17 * dt
            side += math.sin(self.time * 7) * 5 * dt
            runner.runs(dt, 1.4)
            runner.stands(field, side, up)
            mate.runs(dt, 1.4)
            mate.stands(field, side + 2.4, up + (2.6 if more else max(0.4, (up - stops) * 0.4)))
            ball.x, ball.y, ball.scale = runner.x - 16 * runner.scale, runner.y + 0.1, runner.scale
            ball.z, ball.angle = 30 * runner.scale, 72
            yield
        if more:
            self.theirs += more
            self.call("Spanaway Lake scores.", None, 1.2)
            self.glad(self.lake, loud=True)
            yield 0.5
        else:
            self.call("We stopped them.", None, 1.2)
            flag = Flag(mate, 1)
            flag.goes_to(mate, 1)
            mate.looks("cheer", True)
            runner.looks("stand")
            self.sound("whistle")
            self.glad(self.ours, 1)
            for step in range(42):
                flag.hangs(self.dt, 0)
                yield
            flag.remove()
        for one in (runner, mate, ball):
            one.remove()

    def halftime(self):
        """The team comes over for a moment, because it's cold."""
        self.half, self.meets = True, 0
        self.asks()
        self.banner("Halftime", "We were ahead 16 to 14 in the real game." if (self.score, self.theirs) != (16, 14) else "We are ahead 16 to 14, just like in the real game.", 2.4)
        self.comes(OURS[1:5], ((-128, 0), (-64, 6), (64, 6), (128, 0)))
        yield 1
        for one in self.team:
            one.glad = self.time + 1.1
        self.sound("huddle")
        yield 1.4
        self.goes()

    # ---- everybody comes

    def comes(self, names, spots, after=0.0):
        """They run in from both sides and stop at these places, counted from the middle of the screen."""
        for one in self.ours + self.lake:
            one.away = one.away or one.name in names
        for i, (who, (x, y)) in enumerate(zip(names, spots)):
            one = Watcher(who, scale=BIG * (1 + min(0, y) / 220), tint=self.field.air)
            one.x, one.y = (-60 if x < 0 else 700), 268 + y
            self.team.append(one)
            self.run(self.arrives(one, 320 + x, after + i * 0.05))

    def arrives(self, one, x, late):
        yield late
        far, steps = one.x - x, 0
        one.glide(x, one.y, 0.6)
        while abs(one.x - x) > 3 and one.name in OURS + LAKE:
            steps = (steps + 14 * self.dt) % 8
            one.picture = one.name + "-" + RUN[int(steps)]
            yield
        one.picture = one.name + "-" + ("cheer" if one.jumps else "stand")

    def clears(self, there):
        """Whoever stood at the fence right behind one of them is gone, or you'd see a head on top of a head."""
        for one in self.ours + self.lake:
            if one.y > 90 and any(abs(one.x - x) < 46 for x in there):
                one.away = True

    def goes(self):
        """And off the field again."""
        for one in self.team:
            one.glide(-70 if one.x < 320 else 710, one.y, 0.6)
            self.after(0.6, one.remove)
        self.team = []
        for one in self.ours + self.lake:
            if one.away:
                one.away, one.alpha = False, 1

    # ---- the last run

    def last_run(self):
        """One try over the whole field, with everybody on their feet."""
        self.extra_spins = 0
        self.last, self.pace = True, PACE[-1] * (1 - self.easy * 0.05)
        self.sets(BACK, LAST)
        crowds = self.home + self.guests
        for one in crowds:
            one.wave(1.2)
        fence = [(who, 18.8, i) for i, who in enumerate(HOME[:7])] + [(who, -18.8, i) for i, who in enumerate(AWAY)]
        for who, side, i in fence:
            one = self.puts(Watcher(who, tint=self.field.air), side, 3 + i * 8, BIG)
            (self.ours if side > 0 else self.lake).append(one)
        self.stomps = self.run(self.stomping())
        self.banner("The last run", "It's %d to %d, and one touchdown wins it." % (self.score, self.theirs), 2.4)
        for one in self.ours + self.lake:
            one.glad = self.time + 60
        self.cheer(crowds, 14)
        self.run(self.flashes())
        yield 2.4
        self.asks("A touchdown wins the game!", "You only have one try.")
        yield from self.down(BACK, LAST)
        self.asks()
        self.cancel(self.stomps)
        yield from self.wins() if self.scored else self.loses()

    def stomping(self, beat=0.286):
        """Everybody in the stands: boom, boom, clap."""
        while True:
            for what in ("stands_stomp", "stands_stomp", "stands_clap", None):
                if what:
                    self.sound(what)
                yield beat

    def flashes(self):
        """Everybody takes pictures."""
        while True:
            side = random.choice((-1, 1)) * random.uniform(27, 37)
            light = Actor("flash", 0, 0, joint="middle", shadow=False, layer="air")
            self.field.put(light, side, self.field.up + random.uniform(7, 30), 3)
            light.z = random.uniform(2, 6.5) * 18 * light.scale / 3
            self.after(0.1, light.remove)
            yield random.uniform(0.05, 0.2)

    def wins(self):
        """He's in the end zone, a flag comes off so it counts, and everybody runs onto the field."""
        thor = self.thor
        self.score += 6
        self.touchdowns += 1
        self.counts()
        self.earn(3)
        self.freeze(0.12)
        self.sound("whistle-long")
        self.glad(self.ours, 60, True)
        self.banner("Touchdown!", None, 1)
        # he goes to the middle, so everybody finds a place next to him
        self.meets = 0
        self.run(self.rolls_away())
        # nobody from Spanaway Lake jumps for joy right behind them
        for one in self.lake:
            one.away = True
        # whoever came down from the stands looks over their heads, always between two of them
        fans = HOME[:6]
        self.comes(fans, [(way * x, -84) for x in (122, 194, 268) for way in (-1, 1)], 0.5)
        self.comes(OURS[:6], [(way * x, y) for x, y in ((86, 0), (158, 4), (232, -2)) for way in (-1, 1)])
        yield 0.75
        mate = self.team[len(fans) + 1]
        flag = thor.flags[1]
        flag.goes_to(mate, -1)
        self.extra = flag
        self.sound("flag_off")
        yield 0.1
        self.star = star = Actor("thor_cheers", thor.x, thor.y + 8, scale=BIG * 1.12, tint=self.field.air)
        thor.alpha = 0
        for one in self.team:
            one.glad = self.time + 30
        self.run(self.jumps_around(star))
        for step in range(9):
            self.burst("confetti", (random.uniform(80, 560), random.uniform(30, 130)), 16)
            yield 0.32
        self.the_end()

    def rolls_away(self):
        """Whoever still lies behind him goes out of the picture, so nobody's head sticks up at the edge while everybody is happy."""
        while self.girls:
            for girl in self.girls:
                girl.up -= 9 * self.dt
            yield

    def jumps_around(self, star):
        while True:
            star.x = self.thor.x
            star.hop(24, 0.42)
            yield 0.46

    def loses(self):
        """Somebody has his flag, so her team runs to her, and his team comes to him anyway."""
        thor, star = self.thor, next((girl for girl in self.girls if girl.has), None)
        yield 0.6
        if not star:
            # he sat down from all the spinning, so nobody has a flag. He gets up, and whoever was next is happy
            star = min([g for g in self.girls if g.up > self.field.up] or [Rival(LAKE[0], 0, self.field.up + 6)], key=lambda g: g.up)
            star.does, star.hand, star.z = "has it", 1 if star.side > thor.side else -1, 0
            if self.down_there:
                self.down_there.remove()
                self.down_there, thor.alpha = None, 1
        # her side of the field and his side
        way = 1 if star.side > thor.side else -1
        self.meets, star.beside = -way * 7, way * 5.5
        for girl in self.girls:
            if girl is not star:
                girl.remove()
        self.girls = [star]
        self.comes([who for who in LAKE if who != star.name][:3], [(way * x, y) for x, y in ((38, -16), (164, 2), (228, -10))])
        self.comes(OURS[:4], [(-way * x, y) for x, y in ((62, 4), (190, 4), (94, -26), (246, -12))], 0.2)
        for one in self.team:
            one.glad = self.time + 30
        self.sound("groan")
        yield 0.3
        self.clears([320 + way * x for x in (38, 164, 228)] + [320 - way * x for x in (62, 190, 94, 246, 7 * YARD)])
        yield 2.3
        self.the_end()

    def the_end(self):
        won = self.score > self.theirs
        self.finish("We beat Spanaway Lake!" if won else "So close", "It was %d to %d. In the real game it was 23 to 35." % (self.score, self.theirs))
