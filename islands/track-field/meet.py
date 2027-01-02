"""The track meet. You run, hurdle and jump for Bonney Lake against another school.

Everything he runs over is on one long line, and the view moves along with him.
The jumps are in jumps.py, the relay is in relay.py, the cat that takes the baton
is in cat.py, and how everybody moves is in runners.py.

One key does everything, and any key will do. Whatever slides along the bottom
only says when to press: a paw is a step, an arrow up is a jump and a baton is
for the relay. The first time he meets one of them it waits for him.
"""
import math
import random

from cat import cat_chase
from jumps import feet, high_jump, long_jump, triple_jump
from marks import EVENTS, FASTEST, HURDLES, KICKS, PATIENCE, SLOWEST
from minigame import Actor, Box, Button, Game, KeyPlate, Words, clamp
from relay import relay_final, relay_heat
from runners import HOP, HOP_HIGH, LANES, LINE, METER, SLANT, STEP, STRIDE, TOP, Athlete, Rival, steps

# the grass on the far side of the track, and the bottom of the keys
GRASS = 160
KEYS_Y = 293
# how much of the screen is behind him
BEHIND = 170
# how fast he goes when he's out of step, and the fastest he can get with hurdles in the way
JOG = 190
# how fast he goes when he only hammers the key
STUMBLE = 150
TOP_HURDLES = 335
# how fast the warm up goes once the paws don't wait for him anymore
EASY = 215
# what he sees is already a little old, and a key pressed on time gets here a little later
LATE = 0.07
# how high he has to be when he goes over a hurdle, how far in front of it he takes off, and how far behind it he can't
# touch it anymore. A press that counted always gets him over, even the latest one
CLEAR = 21
AWAY = 92
PAST = 20
# he has to press this often while he runs, and this often in a second, or it wasn't him who ran. there's more than one paw a second
TRIED = 5
OFTEN = 0.4
# the end of a final is this long and has no paws. every press gives him this much speed, he loses it again little by little, and this is as fast as he gets
KICK = 1400
PUSH = 30
TIRED = 1.5
WORN_OUT = 318
FLAT_OUT = 470

# how far left of the results board he stands
ASIDE = 225
# what slides along the bottom, and what it says next to the gold box the first time it's there
KEYS = {"paw": "key-paw", "jump": "key-space", "hold": "key-space", "baton": "key-baton"}
FIRST = {"paw": ("Press", "key"), "jump": ("Press", "key", "to jump"), "baton": ("Press", "key", "to pass the baton"),
         "hold": ("Hold", "key", "until it says let go")}
# what the key next to the gold box says when one of them is coming
WORDS = {"paw": "Step", "jump": "Jump", "hold": "Hold", "baton": "Pass it"}
# after this many good steps in a row he doesn't need to see the key for the paws anymore
SURE = 5
# how many pixels late a jump still counts, so he always gets over the hurdle
TOO_FAR = 74

CHALK = "#f3ecd8"
GOLD = "#ffd86a"
BAD = "#ff9a86"
# how bright everybody is under the lights, and when the lights go out
LIT = "#e6e4f4"
UNLIT = "#3d4668"
# from the second year on it's always Sumner, and she is their fastest
VISITORS = {1: ("crimson-girl", "crimson-boy"), 2: ("gold-girl", "gold-boy")}
# the shirts of both teams
SHIRTS = {1: ("#7cc9b4", "#c22b4c"), 2: ("#7cc9b4", "#e8a32c")}


def watch(seconds):
    """75.5 seconds as 1:15.50."""
    return "%.2f" % seconds if seconds < 60 else "%d:%05.2f" % (seconds // 60, seconds % 60)


class Meet(Game):
    title = "The track meet"
    how = "Press Space every time something gets to the gold box. A paw is a step and an arrow is a jump. First, second and third place get points."
    controls = [("space", "run and jump"), ("click", "works too")]
    sides = ("Bonney Lake", "Visitors")
    goals = ("Score a point yourself", "Win an event", "Win every event")
    own_start = True
    sounds_like = "stadium"
    moves = ["birds"]
    # the crowd is painted three times so they can jump, and everything is painted again for the evening
    backs = [
        ("coast", -45, 0), ("coast-night", -45, 0),
        ("stands", 22, 0.45), ("stands-1", 22, 0.45), ("stands-2", 22, 0.45),
        ("stands-night", 22, 0.45), ("stands-night-1", 22, 0.45), ("stands-night-2", 22, 0.45),
        ("track", 106, 1, True), ("track-dark", 106, 1, True), ("track-night", 106, 1, True),
    ]

    def __init__(self, level=1, **more):
        super().__init__(level, **more)
        self.colors = SHIRTS[min(level, 2)]
        # after the first year he knows how a meet goes, so there's less talk between the events
        self.quick = level > 1
        if self.quick:
            self.sides = ("Bonney Lake", "Sumner")

    def start(self):
        for back in self.backs:
            if back[0] not in ("coast", "stands", "track"):
                self.fade(back[0], 0, 0)
        girl, boy = VISITORS[min(self.level, 2)]
        self.thor = self.hero = Athlete("thor", LINE, LANES[3])
        self.others = [
            Rival(girl, False, LINE + 3 * SLANT, LANES[0]),
            Rival("mate", True, LINE + 2 * SLANT, LANES[1]),
            Rival(boy, False, LINE + SLANT, LANES[2]),
        ]
        for r in self.others:
            r.team = self.sides[0 if r.ours else 1]
        self.waiting = []
        self.ran = []
        self.teams = []
        # who keeps an eye on him in the next race, and how
        self.plans = {}
        self.starter = Actor("starter", LINE - 40, GRASS, shadow=False)
        self.ring = Actor("ring", LINE, KEYS_Y + 8, layer="floor", alpha=0)
        # right under the line on top, or it hangs over the face of whoever is far ahead
        self.watch = Actor("watch", 598, 84, layer="screen", alpha=0)
        self.tag = Actor("tag", 598, 103, layer="screen", alpha=0)
        self.digits = Words("", 597, 200, size=1.4, z=132, layer="screen")
        self.speed = Words("", 598, 200, z=101, layer="screen")
        # which place he's in, next to the flags
        self.rank = Words("", 172, 74, size=2, color=GOLD, layer="screen", plate=True, alpha=0)
        self.flags = []
        self.keys = []
        self.stands = []
        self.hurdles = []
        self.in_lanes = range(4)
        # where he does a jump without a hurdle, and how far and how high it is
        self.leaps = {}
        # how steep he flies off in the long jump
        self.angle = 0
        # he's at this hurdle when the lights go out
        self.dark_at = None
        self.notes = []
        self.tape = None
        self.baton = None
        self.doing = None
        self.racing = False
        self.watch_speed = 1
        self.pressed = None
        self.early = False
        self.night = self.lights_due = False
        # while the lights are out he only sees what's close to the gold box
        self.blind = None
        self.loud_till = 0
        self.on_toes = 0
        self.v = 0
        self.top = TOP
        self.end = 0
        self.lead = self.surge = 0
        self.wrong = 0
        # true once he hammered the key in this run
        self.clumsy = False
        self.trip = 0
        self.left = None
        self.hop = (HOP, HOP_HIGH)
        # the end of a final, where only the number of presses counts
        self.kick_at = None
        self.kicking = False
        self.hammering = False
        self.slow_till = 0
        self.took_off = None
        self.dark = None
        self.mousing = None
        self.last_press = 0
        self.idle = True
        self.pushes = 0
        self.said_why = self.passed = -9
        self.glow = 1
        self.coming_in = False
        self.cat = None
        # the key he needs next, next to the gold box
        self.tip = KeyPlate("space", "", self.ring, -78, 4)
        self.tip.show()
        # how many good steps he made in a row, and if he can start running
        self.sure = 0
        self.ready = False
        # how many of the points are his, and if nobody has beaten him yet
        self.mine = 0
        # points from an event where he hardly pressed. they're his as soon as he presses for most of the paws
        self.owed = 0
        self.won_all = True
        # everything he has never done waits for him once, and after a lost round everything does. it's how often each one still waits
        self.lesson = {}
        for kind, names in (("paw", ("100 meters", "200 meters")), ("jump", ("110 meter hurdles", "high jump", "triple jump")),
                            ("hold", ("long jump",)), ("baton", ("4 by 100 relay",))):
            if self.lost_rounds or not [n for n in names if n in self.records]:
                self.lesson[kind] = 2 if kind == "paw" else 1
        # what still waits for him, when it began to wait, and how often it had to show him
        self.new = {}
        self.stopped = None
        self.shown = 0
        self.right = self.missed = 0
        # how often he pressed while he was running in an event, right or wrong
        self.tries = 0
        # how many seconds he has been running
        self.seconds = 0
        # it says once a meet that he has never jumped that far
        self.bragged = False
        # what it has shown him in this meet
        self.known = []
        # more than nothing makes everything a little easier. see learn()
        self.ease = 1.5 * self.lost_rounds
        self.flow = 0
        self.forget()
        # the whole crowd jumps with every step he gets right
        self.clapping = False
        self.warming = False
        self.skip = None
        self.told = ((), False)
        self.sign = []

    def play(self):
        events = {
            "dash": self.dash, "hurdle_race": self.hurdle_race, "sprint_final": self.sprint_final,
            "long_jump": lambda: long_jump(self), "triple_jump": lambda: triple_jump(self), "high_jump": lambda: high_jump(self),
            "relay_heat": lambda: relay_heat(self), "relay_final": lambda: relay_final(self), "cat_chase": lambda: cat_chase(self),
        }
        for i, name in enumerate(EVENTS[self.level]):
            if i == 1 and self.quick:
                self.run(self.dusk())
            if i == 2:
                yield from self.sundown()
            yield from events[name]()
        ours, theirs = self.score, self.theirs
        ran = self.tried()
        if ran and self.won_all:
            self.earn(3)
        if not ran:
            self.after(3, self.others[1].say, "Were you asleep out there?", 4)
        yield from self.podium(ours >= theirs)
        self.finish("We won!" if ours > theirs else "It's a tie." if ours == theirs else "Sumner won." if self.quick else "The visitors won.",
                    "Bonney Lake got %d points and %s got %d." % (ours, "Sumner" if self.quick else "the visitors", theirs),
                    "You didn't press anything the whole meet." if self.tries < TRIED else
                    "You only pressed now and then. Press Space for every paw." if not ran else
                    "You stood in second place, but the medal is for your stars. Win an event and it's silver." if self.mine and ours < theirs and 2 not in self._done else
                    "%d of our points %s yours." % (self.mine, "was" if self.mine == 1 else "were") if self.mine else
                    "Your teammate got all of them. Come in third or better and you get one too.")

    def _next(self):
        # one lost event doesn't make the others count for nothing
        return super()._next() or ("Win it for the team" if 3 in self._missed else None)

    def demo(self):
        """Behind the start sign he presses every time something gets to the box."""
        while self.time < 15 and self.doing != "done":
            if self.stopped is not None:
                if self.time - self.stopped > 0.7:
                    self.tap("space")
            elif self.doing == "run" and self.notes:
                if not self.v or (self.notes[0][0] - self.thor.x) / self.v + LATE < 0.02:
                    self.tap("space")
            yield

    def athlete(self, name, x, y):
        """Somebody new on the track, in the same light as everybody else."""
        one = Athlete(name, x, y)
        one.tint = LIT if self.night else None
        return one

    def everybody(self):
        ours = self.waiting + self.ran + [self.hero]
        return self.others + ours + ([] if self.thor in ours else [self.thor]) + [one for team in self.teams for one in team.waiting + team.done]

    # ---- the crowd and the evening

    def roar(self, seconds=2, aloud=False):
        """The people in the stands jump up and down. Aloud is only for when somebody wins."""
        self.loud_till = self.time + seconds
        if aloud:
            self.cheer([])                             # jump_about() makes them jump, so this is only what you hear

    def jump_about(self):
        """While they cheer, every other bench is up in the air."""
        up = int(self.time * 7) % 2 + 1 if self.time < self.loud_till else 0
        if up == self.on_toes:
            return
        self.on_toes = up
        for n in (1, 2):
            self.fade("stands-%s%d" % ("night-" if self.night else "", n), 1 if n == up else 0, 0)

    def sundown(self):
        """Halfway through the sun goes down, and the big lights come on with a bang."""
        if self.quick:
            # it got dark while he was busy, so the lights come on together with the next event
            self.lights_due = True
            return
        yield from self.next_up()
        self.call("The sun is going down...")
        self.loud_till = 0
        self.jump_about()
        for back in ("coast-night", "stands-night", "track-dark"):
            self.fade(back, 1, 1.5)
        yield 1.8
        self.lights_on()
        yield 1
        self.call()

    def dusk(self):
        """Later years don't stop for the sunset. It gets dark while he's still jumping."""
        yield 5
        for back in ("coast-night", "stands-night", "track-dark"):
            self.fade(back, 0.55, 12)

    def lights_on(self):
        self.lights_due = False
        self.night = True
        for back in ("coast-night", "stands-night", "track-dark", "track-night"):
            self.fade(back, 1, 0)
        for one in self.everybody():
            one.tint = LIT
        self.sound("breaker")
        self.shake(3)
        self.roar(2.2)
        self.call("The lights are on!", None, 2)

    def lights_out(self, seconds):
        """The big lights go off while everybody is running, and for a moment there's only the gold box."""
        self.sound("switch")
        self.fade("track-night", 0, 0)
        self.loud_till = 0
        # it goes over the track, but the keys lie on top of it
        self.blind = Box(self.camera + 320, 100, 6000, 1200, "#050b16", z=-500, layer="floor", alpha=0.62)
        self.call("The lights went out!", "Keep pressing in the gold box.")
        self.dye(UNLIT)
        yield seconds
        self.blind.remove()
        self.blind = None
        self.dye(LIT)
        for k in self.keys:
            k.alpha = self.glow
        self.lights_on()
        self.call("The lights are back!", None, 1.6)

    def dye(self, color):
        """Everything on the track gets this color, for when it's dark."""
        for one in self.everybody() + [s[1] for s in self.stands]:
            one.tint = color

    # ---- the races

    def never(self, event):
        """True if he has never done this event, or if he lost and should see again how it goes."""
        return event not in self.records or self.lost_rounds > 0

    def tried(self):
        """True if he pressed for most of what got to the gold box, so the points are his."""
        return self.tries >= TRIED and self.tries >= OFTEN * self.seconds

    def dash(self):
        first = self.level == 1 and self.never("100 meters")
        if first:
            yield from self.warm_up()
        yield from self.next_up("100 meters", "Now do it in a race." if first else None)
        yield from self.race("100 meters", 100, steps(LINE, LINE + 100 * METER), strict=not first)

    def sprint_final(self):
        """The last race of his third year, against the fastest one from Sumner."""
        yield from self.next_up("200 meters", "She's the fastest runner Sumner has.")
        far = 29 * STRIDE
        self.kick_at = LINE + far - KICK
        self.plans = {self.others[0]: self.rival}
        # it's half of a lap, so the watch goes faster to make up for it
        yield from self.race("200 meters", far / METER, steps(LINE, self.kick_at), 200 * METER / far)

    # ---- how good the others are. nobody has a set time. they look at him, so it's always close, and nobody ever says so

    def pack(self, i):
        """The plan of one of the three others in a race: ahead of him at first, and then he can catch them if he stays in step."""
        far = (70, 26, 50)[i]
        near = (-36, -60, -130)[i] - 26 * max(-0.4, self.ease)

        def plan():
            done = clamp((self.thor.x - LINE) / (self.end - LINE), 0, 1)
            ahead = far * done / 0.3 if done < 0.3 else far + (near - far) * max(0, done - 0.45) / 0.55
            much = HURDLES[i] if self.hurdles else 1
            return ahead, max(205, SLOWEST[self.level][i] - (12 if i or self.ease > 0 else 5) * self.ease) * much, (FASTEST[self.level] - 7 * min(0, self.ease)) * much
        return plan

    def rival(self):
        """The plan of the fastest one from Sumner in a final. She's always a little ahead, and in the kick she shows what she has left.

        If he's a lot faster than her there, she speeds up a little too, so it stays close until the line.
        """
        if self.kicking:
            v = KICKS[self.level] - 10 * self.ease
            v += 0.3 * max(0, self.flow - v)
            return 0, v, v
        return 42, SLOWEST[self.level][0] - 12 * self.ease, FASTEST[self.level] + 14

    def how_close(self, at, apart, low, new, mark):
        """The small line under the result: how close it was, and what to do better."""
        if low:
            # nobody is 0.00 seconds behind
            apart = max(0.01, apart)
        if at == 0:
            return "That's your best time ever." if new else "By %.2f seconds." % apart if low and apart < 1 else None
        none = "4th place gets no points. " if at == 3 else ""
        if mark in (0, 999):
            return none + "Next time %s." % self.advice()
        far = ("only %.2f seconds" if apart < 0.5 else "%.1f seconds") % apart if low else "%d inch%s" % (apart, "" if apart == 1 else "es")
        return none + "Next time %s." % self.advice() if none else "You were %s behind. Next time %s." % (far, self.advice())

    def forget(self):
        """A new event, so it starts to count again what he does wrong."""
        self.offs = []
        self.extra = self.early_ones = self.late_ones = self.knocked = self.false_starts = 0

    def advice(self):
        """The one thing that would make him better the most."""
        if self.false_starts:
            return "wait for the word Go"
        if self.knocked > 1:
            return "jump when the arrow is in the gold box"
        if self.late_ones > max(1, self.early_ones):
            return "press a little sooner"
        if self.early_ones > 2:
            return "wait until the paw is in the gold box"
        if self.pushes and self.pushes < 15:
            return "press faster in the kick"
        usual = sum(self.offs) / max(1, len(self.offs))
        if usual > 0.04:
            return "press a little later"
        if usual < -0.04:
            return "press a little sooner"
        return "stay in step until the end"

    def learn(self, place, apart):
        """After every event the others quietly get a little slower if he lost, and a little faster if it was too easy."""
        if place:
            self.ease += 1 if place > 1 or apart > 0.8 else 0.5
        elif apart > 0.5:
            self.ease -= 0.5
        self.ease = clamp(self.ease, -2, 5)

    def warm_up(self):
        """He's alone on the track with no clock. The first paws wait for him in the box, and then they don't anymore."""
        for r in self.others:
            r.alpha = 0
        self.starter.alpha = 0
        self.warming = True
        self.top = EASY
        self.new = {"paw": 4}
        self.right = 0
        # over the row of keys, so they can be seen while they slide in
        self.skip = Button("Skip", 590, 252, key="enter", layer="screen")
        # behind the start card he can't press it
        self.skip.alpha = 0 if self._acting else 1
        self.banner("Warm up", None, 1)
        self.set_off(steps(LINE + 130, LINE + 130 + 15 * STRIDE))
        self.end = LINE + 99999
        self.go()
        self.v = 260
        yield self.until(lambda: self.right >= 7 or len(self.notes) < 2)
        self.skip.remove()
        self.skip = None
        self.warming = False
        self.new = self.lesson
        self.lesson["paw"] = 0
        self.stopped = None
        self.tell()
        self.top = TOP

    def hurdle_race(self):
        yield from self.next_up("110 meter hurdles")
        self.hurdles = [LINE + (13.72 + 9.14 * i) * METER for i in range(10)]
        keys = steps(LINE, LINE + 2 * STRIDE)
        for h in self.hurdles:
            keys += [(h - AWAY, "jump"), (h + 104, "paw")]
        keys += [(h + 104 + STRIDE, "paw"), (h + 104 + 2 * STRIDE, "paw")]
        if self.never("110 meter hurdles"):
            self.lesson["jump"] = 1
        self.top = TOP_HURDLES
        if self.level == 3:
            self.dark_at = self.hurdles[4]
        yield from self.race("110 meter hurdles", 110, keys)
        self.top = TOP

    def next_up(self, name=None, how=None):
        """Puts everybody back at the line while it's dark, and says what's next."""
        first = self.time < 1
        if not first:
            yield from self.go_dark()
        self.doing = None
        self.racing = False
        self.coming_in = False
        self.forget()
        self.pushes = 0
        self.call()
        self.watch.alpha = self.tag.alpha = 0
        self.digits.text = self.speed.text = ""
        self.camera = LINE - BEHIND
        self.starter.picture = "starter"
        self.starter.alpha = 1
        self.rank.alpha = 0
        self.put_away()
        self.hero.x = LINE
        self.hero.z = self.hero.angle = 0
        self.hero.show("crouch", 0)
        for r in self.others:
            r.line_up()
        if self.cat:
            # it stays for the rest of the meet, on the grass where nobody runs over it
            self.cat.sit()
            self.cat.x, self.cat.y = LINE + 270, GRASS - 6
        if self.lights_due:
            self.lights_on()
        if name and self.quick and not first:
            # he sees what's coming behind the words, so nobody waits for them
            self.banner(name, how, 1.8)
            self.run(self.get_light())
            yield 0.9
            return
        if name:
            wait = self.banner(name, how, 2 if how else 1.6)
            if wait > 1:
                # behind the name of what's next it stays a little dark
                self.run(self.go_dark(0.45) if first else self.get_light(0.45))
            yield wait
        self.run(self.get_light())

    def tell(self, *words, low=False, color="#ffffff"):
        """A few words next to the gold box, where he's looking. "key" is the key he presses, or the click. With nothing they go away."""
        mouse = self.on_mouse()
        if (words, mouse) == self.told or not (words or self.told[0]):
            return
        self.told = (words, mouse)
        for one in self.sign:
            one.remove()
        self.sign = []
        if not words:
            return
        if mouse and words[0] == "Press":
            # the key says Click already
            words = words[1:]
        key = "[click]" if mouse else "[space]"
        text = " ".join([key if word == "key" else word for word in words])
        self.sign.append(Words(text, BEHIND + 40, KEYS_Y - 2 if low else 252, size=2, align="left", color=color, layer="screen", plate=True))

    def on_mouse(self):
        """True if he's playing with the mouse. Before he has pressed anything it goes by who moved the mouse here."""
        return self.mouse is not None if self.mousing is None else self.mousing

    def go_dark(self, much=1):
        """Goes dark for a moment, so nobody sees everybody get put back. If it already is, it just stays like that."""
        if self.dark and self.dark.alpha >= much:
            return
        self.dark = Box(320, 700, 2000, 1200, "#08151b", layer="screen", alpha=0)
        while self.dark.alpha < much:
            self.dark.alpha = min(much, self.dark.alpha + 6 * self.dt)
            yield

    def get_light(self, left=0):
        """Comes out of the dark again. left is how much of it stays."""
        dark = self.dark
        while dark and dark.alpha > left:
            dark.alpha = max(left, dark.alpha - 4 * self.dt)
            yield
        if dark and not left:
            dark.remove()
            if self.dark is dark:
                self.dark = None

    def race(self, name, meters, keys, watch_speed=1, strict=True, points=True):
        """One race, from the start to the results. strict is about leaving too early, see blocks(). Without points it's only about getting to the end."""
        self.racing = True
        self.watch_speed = watch_speed
        self.end = LINE + meters * METER
        for i, r in enumerate(self.others):
            if r.alpha:
                r.line_up()
                r.plan = self.plans.get(r) or self.pack(i)
        self.plans = {}
        gear = [Actor("line", LINE + 26 + 35, 262, layer="floor", shadow=False), Actor("blocks", LINE - 26, LANES[3] - 2, layer="floor", shadow=False)]
        gear += [Actor("blocks", r.x - 26, r.y - 2, layer="floor", shadow=False) for r in self.others if r.alpha]
        gear += self.finish_line(self.end)
        self.set_off(keys)
        running = yield from self.blocks(strict if points else None)
        if not running:
            if self.tape:
                gear.append(self.tape)
                self.tape = None
            yield from self.sent_off(name, meters, gear)
            return gear
        self.show_flags()
        for one in (self.watch, self.tag, self.digits, self.speed):
            one.alpha = 1
            one.x += 100
            one.glide(one.x - 100, one.y, 0.25)
        yield 0.8
        self.call()
        yield self.until(lambda: self.doing == "done")
        times = [self.time_of(r) for r in self.others]
        won = self.mark < min(times)
        apart = abs(self.mark - min(times))
        # when it's really close only the time knows who was first
        self.show_place(sum(1 for t in times if t <= self.mark))
        for r in self.others:
            r.plan = lambda v=max(r.v, 200): (0, v, v)
        if self.kicking and apart < 0.5 * min(1, watch_speed):
            yield from self.photo(won, apart)
        elif apart < 0.3 * watch_speed:
            self.freeze(0.2)
            self.call("What a finish!", "%.2f seconds apart." % apart)
        self.roar(3, won)
        if won:
            self.burst("confetti", (self.end, LANES[3] - 40), 24)
        self.put_away()
        yield self.until(lambda: self.v < 60, 1 if self.quick else 1.6)
        self.coming_in = True
        if not self.quick:
            yield from self.proud(won, 0.8)
        if points:
            yield from self.places(name, self.mark, times, True, gear)
        else:
            self.racing = False
            self.watch.alpha = self.tag.alpha = self.rank.alpha = 0
            self.digits.text = self.speed.text = ""
        if self.tape:
            self.tape.remove()
            self.tape = None
        return gear

    def time_of(self, r):
        """What the watch says when one of the others gets to the line."""
        if r.out or not r.alpha:
            return 999
        left = self.end - LINE - (r.x - r.start)
        return (self.time - self.gun + left / max(r.v, 1)) * self.watch_speed

    def photo(self, won, apart):
        """It's so close that only a picture can say who was first, so everybody stands still in it."""
        self.doing = "photo"
        # he's done, so it doesn't ask him to press anymore
        self.tell()
        self.sound("shutter")
        old = Box(320, 700, 2000, 1200, "#2a1c08", layer="screen", alpha=0.35)
        flash = Box(320, 700, 2000, 1200, "#fff8e4", layer="screen", alpha=0.95)
        self.call("Photo finish!")
        t = 0
        while t < 1.5:
            t += self.dt
            self.gun += self.dt
            flash.alpha = max(0, 0.95 - 2.4 * t)
            yield
        old.remove()
        flash.remove()
        self.doing = "done"
        self.call("You won by %.2f seconds!" % apart if won else "They won by %.2f seconds." % apart)

    def proud(self, won, seconds):
        """He jumps for joy, or just catches his breath. Any key ends it."""
        self.doing = None
        self.pressed = None
        t = 0
        while t < seconds and not self.pressed:
            t += self.dt
            if won and self.thor.name == "thor":
                self.thor.show("win", 1 + int(t * 11) % 11)
            else:
                self.thor.show("crouch", 0)
            yield

    def come_in(self):
        """Whoever is still running gets to the end too, slows down and stops next to him."""
        for i, r in enumerate(self.others):
            if not r.alpha or r.out or r.stop == "there":
                continue
            if r.stop is None:
                self.go_on(r, self.dt)
                spot = self.thor.x - 58 * (i + 1)
                if r.x > spot - 90:
                    r.stop = max(spot, r.x + 60)
            else:
                r.x += (r.stop - r.x + 12) * 3.2 * self.dt
                r.run(r.x - LINE)
                if r.x > r.stop - 3:
                    r.stop = "there"
                    r.show("crouch", 0)

    def finish_line(self, x):
        self.tape = Actor("tape", x + 46, 272, z=38, shadow=False)
        return [
            Actor("finish", x + 38, 262, layer="floor", shadow=False),
            Actor("pole", x + 92, GRASS + 4, shadow=False), Actor("pole", x, 271, shadow=False),
            Actor("coach", x + 60, GRASS, shadow=False),
        ]

    def blocks(self, strict):
        """On your marks, set, go. Anybody who leaves early starts over, and the second time he's out of the race. True if he's running.

        In his very first race it only tells him to wait, as long as he does it then. Where strict is None nobody
        is ever out, and after the second time they just run.
        """
        runners = [self.thor] + [r for r in self.others if r.alpha]
        self.dim(0.3)
        while True:
            self.early = False
            self.starter.say("On your marks!", None, big=True)
            yield 0.2 if self.quick else 0.4
            for n in (1, 2, 3):
                for one in runners:
                    one.show("crouch", n)
                yield 0.12
            yield 0.3 if self.quick else 0.6
            self.doing = "set"
            self.starter.say("Set!", None, big=True)
            for one in runners:
                one.show("crouch", 5)
            seconds = random.uniform(0.8, 1.6)
            yield self.until(lambda: self.early, seconds)
            if self.early and strict is False:
                strict = True
                self.tell("Wait for Go!")
                yield 0.4
                self.early = False
                yield self.until(lambda: self.early, 0.9)
            if not self.early or strict is None and self.false_starts > 1:
                break
            self.false_starts += 1
            self.doing = None
            self.sound("wrong")
            if self.false_starts > 1 and strict:
                self.tell()
                return False
            self.starter.say("False start!", None, big=True)
            self.tell("Wait for Go!")
            for one in runners:
                one.show("crouch", 0)
            yield 2.2
            self.tell()
        self.tell()
        self.starter.say("Go!", 0.9, big=True)
        self.dim(1)
        self.ring.pop(1.4)
        self.starter.picture = "starter-clap"
        self.starter.pop(1.08)
        self.sound("clapper")
        self.roar(1.6)
        self.go()
        return True

    def sent_off(self, name, meters, gear):
        """He left early twice, so this time he only gets to watch."""
        self.starter.say("You're out!", None, big=True)
        self.call("That was your second false start.", "You're out of this race.")
        self.thor.show("crouch", 0)
        self.put_away()
        self.racing = False
        t = 0
        while t < 1.6:
            t += self.dt
            for r in self.others:
                if r.alpha:
                    r.keep_up(9999, 340, (), self.dt)
            yield
        self.starter.hush()
        usual = meters * METER / 345 * self.watch_speed
        yield from self.places(name, 999, [usual * (1 + 0.04 * i) + random.uniform(0, 0.3) if r.alpha else 999 for i, r in enumerate(self.others)], True, gear)

    def dim(self, much):
        """Before the word Go the gold box is dark, so it's clear he can't press yet."""
        self.glow = much
        for one in [self.ring] + self.keys:
            one.alpha = much

    def set_off(self, keys):
        """Gets him ready to run over these keys."""
        self.notes = list(keys)
        self.thor.x = LINE
        self.camera = LINE - BEHIND
        self.lead = self.surge = 0
        self.v = 0
        self.flow = 290
        self.wrong = self.extra = 0
        self.clumsy = False
        self.new = self.lesson
        self.left = self.took_off = None
        self.stopped = None
        self.ring.x = LINE
        self.ring.alpha = self.glow = 1
        self.lay_out()

    def go(self):
        # idle until he presses, unless that press is what got him going
        self.idle = self.time - self.last_press > 0.3
        self.doing = "run"
        self.gun = self.last_press = self.time

    def put_away(self):
        """Clears the track once the race is over."""
        for thing in self.keys + self.flags + [s[1] for s in self.stands]:
            thing.remove()
        self.keys = []
        self.flags = []
        self.stands = []
        self.hurdles = []
        self.leaps = {}
        self.notes = []
        self.stopped = None
        self.kicking = False
        self.kick_at = self.dark_at = None
        self.tell()
        self.tip.show()
        self.ring.alpha = 0
        self.ring.lit = False

    def show_flags(self):
        """A piece of wood at the top with a flag on it for everybody, to see who's ahead. It's higher than anybody can jump."""
        self.flags = [Actor("ruler", 320, 63, layer="screen")]
        for r in self.others:
            self.flags.append(Actor("mini-ours" if r.ours else "mini-theirs", 220, 64, layer="screen", alpha=r.alpha))
        self.flags.append(Actor("mini-thor", 220, 67, layer="screen"))

    def show_place(self, place):
        """Which place he's in right now, 0 is first."""
        text = ("1st", "2nd", "3rd", "4th")[place]
        if text != self.rank.text:
            self.rank.text = text
            self.rank.color = GOLD if not place else CHALK
            self.rank.pop(1.5)

    # ---- pressing

    def near(self):
        """How many seconds early or late is still in step. It's a little more for somebody who lost the last event."""
        return clamp(0.4 * STRIDE / max(self.v, 1), 0.15, 0.22) * (1 + 0.08 * max(0, self.ease))

    def close(self):
        """Close counts too, but he doesn't get much faster. This is how many seconds early or late that is, and it's less the faster he runs."""
        return max(self.near(), clamp(0.42 * STRIDE / max(self.v, 1), 0.15, 0.32 if self.level == 1 else 0.3))

    def too_late(self, note):
        """How many pixels behind the gold box it's gone. A jump has to come before the hurdle."""
        far = self.v * (self.close() + LATE)
        return far if note[1] == "paw" or note[1] == "baton" else min(far, max(TOO_FAR, self.v * (self.near() + LATE)))

    def press(self, key):
        self.mousing = False
        self.hit()

    def click(self, x, y, thing):
        if thing and thing is self.skip:
            self.right = 99
            return
        self.mousing = True
        self.hit()

    def hit(self):
        """Every key and every click does the same thing."""
        # right after a kick he's still hammering the key, and that shouldn't skip the results
        self.hammering = self.hammering and self.time - self.last_press < 0.5
        self.pressed = not self.hammering
        self.idle = False
        self.last_press = self.time
        if self.doing == "set":
            self.early = True
        elif self.doing == "run":
            if not self.warming and (self.stopped is None or self.tries < TRIED):
                self.tries += 1
            self.step_on()

    def holds_on(self):
        """True while he keeps a key or the mouse down."""
        return self.mouse_down or bool(self.holding)

    def step_on(self):
        """He pressed, and it counts by how close the next one is to the gold box."""
        if self.kicking:
            self.push()
        if not self.notes:
            return
        note = self.notes[0]
        if self.v == 0:
            # the quicker he is off the line, the faster he starts
            self.v = clamp(320 - 400 * (self.time - self.gun), 170 if self.level == 1 else 120, 260)
            self.show(self.notes.pop(0), True)
            return
        off = 0 if self.stopped is not None else (note[0] - self.thor.x) / self.v + LATE
        if off > self.close() and self.time - self.passed < 0.3:
            # that was for the one that just went by
            self.why("Too late. Press sooner.")
            return
        if off > self.close():
            # too early, so that one is still on its way. once is nothing, but whoever hammers the key only stumbles along
            if self.left is None:
                self.extra += 1
                self.early_ones += 1
                if self.extra > 2:
                    # that's not running anymore, so he trips over his own feet
                    self.clumsy = True
                    self.v = max(STUMBLE, self.v * 0.86)
                    self.why("Only one press for each one.")
                else:
                    self.v = max(min(JOG, self.v), self.v * (0.97, 0.92)[self.extra - 1])
                    self.why("Too early. Wait for the box.")
            return
        self.notes.pop(0)
        self.extra = 0
        self.offs.append(off)
        if note[1] == "jump" and (self.hurdles or note[0] in self.leaps):
            self.take_off(note[0])
        elif note[1] == "hold":
            # a little early doesn't cost him anything
            self.took_off = max(self.thor.x, note[0] - 6)
        self.right += 1
        self.wrong = 0
        waited = self.stopped is not None
        self.stopped = None
        if self.new.get(note[1]):
            self.new[note[1]] -= 1
            self.tell()
        self.sure += 1
        perfect = abs(off) < self.near() * 0.45
        close = abs(off) > self.near()
        if close:
            self.why("A little early" if off > 0 else "A little late", CHALK)
        if not self.warming:
            self.v += (self.top - self.v) * 0.3 if perfect else (self.top - 105 - self.v) * 0.28 if close else (self.top - 50 - self.v) * 0.19
        self.surge = 26 if perfect else 12
        self.show(note, True, 0.9 if perfect else 0.5)
        self.ring.pop(1.25 if perfect else 1.12)
        if perfect and not waited:
            self.run(self.streak_of_gold())
        if note[1] == "baton":
            self.hand_over(True)

    def take_off(self, spot):
        """He jumps at the right spot, even if he pressed a little before it. Over a hurdle he's always the highest right on top of it."""
        self.left = max(self.thor.x, spot)
        self.hop = self.leaps.get(spot)
        if not self.hop:
            self.hop = (2 * clamp(spot + AWAY - self.left, 45, AWAY), HOP_HIGH)
        self.sound("whoosh")

    def start_kick(self):
        """The end of a final. There are no paws anymore, and every press makes him faster."""
        self.kicking = self.hammering = True
        self.pushes = 0
        self.notes = []
        self.stopped = None
        for k in self.keys:
            k.remove()
        self.keys = [Actor("key-space", self.thor.x, KEYS_Y, layer="floor")]
        self.tell("Press", "key", "as fast as you can!")
        self.call("Kick!", "Give it everything you have left.")
        self.roar(5)
        if "kick" not in self.known:
            # the first time everything goes slow until he presses, so he can read it
            self.known.append("kick")
            self.slow_till = self.time + 2.5

    def push(self):
        """One press in the kick."""
        self.slow_till = 0
        self.pushes += 1
        self.v = min(FLAT_OUT, self.v + PUSH)
        self.surge = 20
        self.keys[0].pop(1.3)
        self.ring.pop(1.18)
        self.sound("step_track")
        self.burst("sparks", (self.thor.x, KEYS_Y - 16), 3)
        self.burst("dust", (self.thor.x - 10, LANES[3] - 4), 3)
        if self.v > 400 and self.pushes % 2:
            self.run(self.streak_of_gold())

    def streak_of_gold(self):
        """A good step leaves a few golden copies of him behind for a moment."""
        for n in range(3):
            ghost = Actor(self.thor.picture, self.thor.x, self.thor.y - 1, z=self.thor.z, shadow=False, alpha=0.45, tint="#ffd86a")
            self.after(0.13, ghost.remove)
            yield 0.05

    def miss(self, note, why):
        """Out of step: he stumbles and slows down, and it says what went wrong."""
        self.v = max(min(JOG, self.v), self.v * 0.95)
        self.trip = 0.36
        self.sure = 0
        self.wrong += 1
        self.missed += 1
        self.late_ones += 1
        self.surge = -14
        self.show(note, False)
        self.burst("dust", (self.thor.x + 8, LANES[3] - 2), 6)
        self.why(why)
        if self.warming:
            # the next one waits for him again
            self.new["paw"] = 1
        if note[1] == "baton":
            self.hand_over(False)

    def why(self, words, color=BAD):
        """Too early or too late, next to the gold box. Somebody who isn't pressing doesn't need to hear it."""
        if self.time - self.last_press < 1.5 and not self.idle:
            self.said_why = self.time
            self.tell(words, color=color)

    def show(self, note, right, clean=0.7):
        """A step on time can be heard, so running well makes a beat."""
        if right:
            self.sound("step_track")
            if self.clapping:
                self.loud_till = self.time + 0.2
        for k in [k for k in self.keys if k.x == note[0]]:
            if right:
                self.burst("sparks", (k.x, KEYS_Y - 16), 5 if clean > 0.8 else 2)
                self.burst("dust", (self.thor.x - 10, LANES[3] - 4), 3)
                self.keys.remove(k)
                k.remove()
            else:
                k.scale = 1
                k.tint = "#c8705c"

    def hand_over(self, clean):
        """The next runner takes the baton, and he runs them from here."""
        old = self.thor
        self.thor = self.waiting.pop(0)
        self.ran.append(old)
        self.lead = self.thor.x - old.x
        number = len(self.ran) + 1
        self.call("Now you're Thor. He runs last." if self.thor is self.hero else "Now you're runner %d of 4." % number, "You have the baton, so keep running.")
        self.after(2.6, self.quiet, number)
        if clean:
            self.sound("right")
            self.float("You run now!", self.thor, "good")
        else:
            self.v = JOG
            self.float("Dropped it!", old, "bad")
            self.shake(3)
            self.sound("stick")

    def quiet(self, number):
        """Takes away the line about who he is now, if nothing else is up there yet."""
        if self.doing == "run" and not self.kicking and len(self.ran) + 1 == number:
            self.call()

    def hint(self):
        """The key next to the gold box. It's pale while something is coming, and bright when it's time."""
        mouse = "click" if self.on_mouse() else "space"
        if self.ready or self.doing == "run" and not self.v and self.notes:
            # the words on the other side may say the key already
            self.tip.show(None if "key" in self.told[0] else mouse, "Run")
            return
        if self.doing is None:
            # a jump shows its own keys while he's in the air
            return
        note = self.notes[0] if self.notes else None
        if self.doing != "run" or not note or self.stopped is not None or "key" in self.told[0]:
            self.tip.show()
        elif note[1] == "paw" and (self.sure >= SURE or self.warming and self.new.get("paw")):
            self.tip.show()
        else:
            self.tip.show(mouse, WORDS[note[1]], now=(note[0] - self.thor.x) / max(self.v, 1) < self.near() + 0.06)

    def his_turn(self):
        """Before a jump he waits for the word Go too. False if he didn't, and then that try is gone.

        After that nothing starts until he presses. It shows him what to press, and in the end it goes by itself.
        """
        self.dim(0.3)
        for n in (0, 1):
            self.starter.say("Set!", None, big=True)
            yield 0.2
            self.early = False
            self.doing = "set"
            yield self.until(lambda: self.early, random.uniform(0.6, 1))
            self.doing = None
            if not self.early:
                break
            self.false_starts += 1
            self.sound("wrong")
            if n or self.false_starts > 1:
                self.starter.say("Too early!", 1.6, big=True)
                self.call("That try is gone.", "Wait until I say Go.")
                self.put_away()
                yield 1.6
                return False
            self.starter.say("Wait for Go!", None, big=True)
            yield 0.7
        self.starter.say("Go!", 0.9, big=True)
        self.sound("clapper")
        self.dim(1)
        self.ring.pop(1.3)
        self.pressed = None
        self.ready = True
        yield self.until(lambda: self.pressed, 1)
        self.ready = False
        self.tip.show()
        if not self.pressed:
            self.tell("Press", "key", "to run")
            yield self.until(lambda: self.pressed, PATIENCE[1 if self.time - self.last_press > 12 else 0])
        self.tell()
        return True

    # ---- the first time something shows up

    def waits(self, dt):
        """Something he has never pressed before stops in the gold box, and so does everybody else, until he does it. True while it waits."""
        if self.stopped is None:
            return False
        self.gun += dt
        what = self.notes[0][1]
        t = self.time - self.stopped
        if self.warming and t > 0.12:
            self.thor.show("crouch", 0)
        self.ring.lit = True
        for k in self.keys:
            k.alpha = 1 if k.x == self.notes[0][0] else 0.25
            if k.alpha == 1:
                k.scale = 1.3 + 0.12 * math.sin(self.time * 9)
        if t > 3 and int(t * 60) % 60 == 0:
            # he isn't doing anything, so it shows him the key again
            for one in self.sign[1:]:
                one.pop(1.3)
        if t > PATIENCE[1 if self.shown and self.time - self.last_press > 5 else 0]:
            self.shown += 1
            pressed = self.last_press
            self.step_on()
            self.last_press = pressed
        return self.stopped is not None

    def stop_for(self, note):
        """It's in the box now, and this is the first time he sees it."""
        self.stopped = self.time
        self.surge = 0
        self.tell(*FIRST[note[1]])

    def remind(self):
        """What it says next to the gold box while he runs. If he hasn't pressed anything for three seconds, it shows him the key again."""
        if self.stopped is not None or self.time - self.said_why < 0.7:
            return
        if self.kicking:
            self.tell("Press", "key", "as fast as you can!")
        elif self.time - self.last_press > 3 or self.idle and self.time - self.gun > 0.6:
            self.tell("Press", "key", "in the gold box")
        elif self.wrong >= 3:
            self.tell("Press in the gold box")
        elif not self.warming:
            self.tell()
        elif not self.new.get("paw"):
            self.tell("Now they don't stop")

    # ---- moving along

    def update(self, dt):
        self.jump_about()
        if self.doing in ("run", "done"):
            self.move_on(dt)
        elif self.coming_in:
            self.come_in()
        if self.baton:
            self.baton.x, self.baton.z = self.thor.hand()
            self.baton.angle = 90 if "win" in self.thor.picture else 0
        for team in self.teams:
            team.step(dt)
        for one in self.everybody():
            one.follow()
        self.hint()

    def move_on(self, dt):
        if self.waits(dt):
            return
        if self.time < self.slow_till:
            self.gun += dt * 0.75
            dt *= 0.25
        if self.ring.lit:
            self.ring.lit = False
            for k in self.keys:
                k.alpha = self.glow
        t = self.time - self.gun
        thor = self.thor
        note = self.notes[0] if self.notes else (thor.x + 999, None)
        waits = self.new.get(note[1])
        if self.doing == "done":
            self.v *= 0.965
        elif self.v == 0 and t > (1.4 if self.level == 1 else 0.7):
            self.v = 120
            self.show(self.notes.pop(0), False)
        elif self.warming:
            self.v = clamp((note[0] - thor.x) * 8, 80, 340) if waits else EASY
        elif self.kicking:
            self.v += (WORN_OUT - self.v) * TIRED * dt
        thor.x += self.v * dt
        self.flow += (self.v - self.flow) * min(1, 0.7 * dt)
        if waits and thor.x >= note[0] and self.doing == "run":
            thor.x = note[0]
            self.stop_for(note)
        thor.run(thor.x - LINE, None if self.left is None else self.left - LINE, *self.hop)
        self.trip = max(0, self.trip - dt)
        thor.angle = 20 * math.sin(math.pi * self.trip / 0.36)
        if self.left is not None and thor.x - self.left >= self.hop[0]:
            self.left = None
        if self.racing:
            for r in self.others:
                if r.alpha and not r.out and t > 0.2:
                    self.go_on(r, dt)
        if self.baton:
            self.pass_on(dt)
        if self.doing == "run":
            if not self.warming and not self.kicking:
                self.seconds += dt
            self.keep_up(t)

    def go_on(self, r, dt):
        """Moves one of the others along."""
        r.keep_up(self.thor.x - LINE, self.flow, self.hurdles, dt)
        self.through(r, r.x - r.start)

    def through(self, who, gone):
        """The first one over the line breaks the tape."""
        if self.tape and gone >= self.end - LINE:
            self.burst("confetti", (who.x + 14, who.y - 30), 10)
            self.tape.glide(self.tape.x + 60, self.tape.y, 0.5)
            self.tape.angle = 24
            self.after(0.5, self.tape.remove)
            self.tape = None

    def pass_on(self, dt):
        """Whoever is next starts running before the baton gets there, and whoever had it slows down."""
        for old in self.ran:
            old.x += max(0, self.v * 0.5 - 0.6 * (self.thor.x - old.x)) * dt
            old.run(old.x - LINE)
        if self.waiting and self.waiting[0].x < self.thor.x + 2 * STEP:
            runner = self.waiting[0]
            far = runner.x - self.thor.x
            runner.x += self.v * clamp(1.5 - far / 110, 0, 1) * dt
            runner.run(runner.x - LINE)

    def keep_up(self, t):
        """The view, the clock and everything else that goes by how far he is."""
        thor = self.thor
        while self.notes and self.v and self.notes[0][0] < thor.x - self.too_late(self.notes[0]):
            self.miss(self.notes.pop(0), "Too late. Press sooner.")
            self.passed = self.time
            thor = self.thor
        self.surge *= 0.94
        self.lead += (self.surge - self.lead) * 0.14
        self.camera = thor.x - self.lead - BEHIND
        self.ring.x = thor.x
        if self.kick_at and thor.x >= self.kick_at and not self.kicking:
            self.start_kick()
        if self.kicking:
            self.keys[0].x = thor.x
        if self.dark_at and thor.x > self.dark_at:
            self.dark_at = None
            self.run(self.lights_out(3.4))
        self.lay_out()
        if self.blind:
            self.blind.x = self.camera + 320
            for k in self.keys:
                k.alpha = clamp(1.4 - abs(k.x - thor.x) / 170, 0, 1)
        for h, stand, lane in self.stands:
            if lane == 3 and stand.picture == "hurdle" and thor.x - PAST < h <= thor.x and thor.z < CLEAR:
                self.knock(stand)
        self.remind()
        self.digits.text = "%.1f" % (t * self.watch_speed) if self.racing else ""
        self.speed.text = "%d mph" % (self.v / METER * 2.237) if self.racing else ""
        if self.racing:
            self.show_place(sum(1 for r in self.others if r.alpha and r.x - r.start > thor.x - LINE))
            self.rank.alpha = 1 if t > 0.6 else 0
        for d, gone in zip(self.flags[1:], [r.x - r.start for r in self.others] + [thor.x - LINE]):
            d.x = 220 + 196 * clamp(gone / (self.end - LINE), 0, 1)
        if thor.x >= self.end:
            self.mark = (t - (thor.x - self.end) / self.v) * self.watch_speed
            self.doing = "done"
            self.through(thor, thor.x - LINE)

    def lay_out(self):
        """Puts out the keys and hurdles that are about to come into view, and takes back the ones he has passed."""
        edge = self.camera + 720
        shown = max([k.x for k in self.keys] or [0])
        for x, key in self.notes:
            if shown < x < edge:
                self.keys.append(Actor(KEYS[key], x, KEYS_Y, layer="floor", alpha=self.glow))
        for k in [k for k in self.keys if k.x < self.camera - 60]:
            self.keys.remove(k)
            k.remove()
        shown = max([s[0] for s in self.stands] or [0])
        for h in self.hurdles:
            if shown < h < edge:
                for lane in self.in_lanes:
                    self.stands.append((h, Actor("hurdle", h + 8 + SLANT * (3 - lane), LANES[lane] - 1, shadow=False, tint=UNLIT if self.blind else None), lane))
        for s in [s for s in self.stands if s[0] < self.camera - 120]:
            self.stands.remove(s)
            s[1].remove()

    def knock(self, stand):
        """He didn't get over it."""
        stand.picture = "hurdle-down"
        stand.x += 26
        self.left = None
        self.knocked += 1
        self.v = max(JOG, self.v * 0.75)
        self.shake(3)
        self.sound("drop")
        self.float("Ow!", self.thor, "bad")

    # ---- who came where

    def places(self, name, mark, others, low, gear=(), who="You"):
        """Shows who came first and gives both teams their points: 5, 3 and 1, or 5 for the whole relay.

        gear is what was put out for this event, and it's gone once it's dark. who is the one with the mark, if it isn't him.
        """
        rows = [(mark, who, True)] + [(m, r.team, r.ours) for m, r in zip(others, self.others) if m < 999]
        worth = (5, 3, 1, 0)
        if name == "4 by 100 relay":
            rows = [(mark, "Bonney Lake", True)] + [(m, self.sides[1], False) for m in others[:1]]
            worth = (5, 0)
        # the teammate can jump as high as he does, so only his own row counts as his. whoever has the same mark comes after him
        mine = rows[0]
        rows.sort(key=lambda row: (row[0] if low else -row[0], row is not mine))
        if mark == 999:
            worth = worth[:len(rows) - 1] + (0,)
        show = []
        at = [row is mine for row in rows].index(True)
        if who == "You":
            self.owed += worth[at]
            if self.tried():
                self.mine += self.owed
                self.owed = 0
        for i, (m, team, ours) in enumerate(rows):
            if ours:
                self.score += worth[i]
            else:
                self.theirs += worth[i]
            show.append([("1st", "2nd", "3rd", "4th")[i], team, "Out" if m == 999 else watch(m) if low else feet(m), "+%d" % worth[i] if worth[i] else ""])
        his = who == "You" and self.tried()
        new = low and who == "You" and mark < 999 and self.best(name, round(mark, 2), low=True)
        best = (min if low else max)([row[0] for row in rows if row is not mine] or [mark])
        apart = abs(mark - best)
        if who == "You":
            self.learn(at, apart / self.watch_speed if low else apart / 12)
        self.watch.alpha = self.tag.alpha = self.rank.alpha = 0
        self.digits.text = self.speed.text = ""
        self.racing = False
        if his and self.mine:
            self.earn(1)
        if his and at == 0:
            self.earn(2)
        elif self.won_all:
            self.won_all = False
            self.out_of_reach(3)
        self.run(self.look_along(self.thor.x - ASIDE))
        self.call()
        board = self.hang(name, show, at)
        yield 0.45
        how = self.how_close(at, apart, low, new, mark) if who == "You" else None
        if self.owed and (at == 0 or not self.mine):
            # the board says he got points and there's no star, so it has to say why
            how = "Press for every paw next time and your points count for a star."
        self.call("%s won!" % who if at == 0 else "%s came in %s." % (who, show[at][0]), how)
        yield from self.proud(at == 0, 0.6)
        yield from self.proud(at == 0, 2.6 if self.quick else 4)
        self.thor.show("crouch", 0)
        for one in board:
            one.glide(one.x, one.y - 300, 0.25)
        yield 0.15
        self.run(self.clean_up(board + list(gear)))

    def clean_up(self, things):
        """Takes these off the track as soon as it's dark."""
        yield self.until(lambda: self.dark and self.dark.alpha >= 1, 0.5)
        for one in things:
            one.remove()

    def look_along(self, x):
        """Moves the view over to x."""
        start = self.camera
        t = 0
        while t < 0.45:
            t += self.dt
            k = min(1, t / 0.45)
            self.camera = start + (x - start) * k * k * (3 - 2 * k)
            yield

    def hang(self, title, rows, lit):
        """The results board comes down from above with the names on it in chalk."""
        sheet = [Actor("board", 410, 70, z=-196, layer="screen"), Words(title, 410, 142, size=1.5, color=CHALK, layer="screen")]
        for i, row in enumerate(rows):
            color = GOLD if i == lit else CHALK
            for text, x, align in zip(row, (312, 348, 472, 510), ("left", "left", "right", "right")):
                sheet.append(Words(text, x, 162 + 16 * i, color=color, align=align, layer="screen"))
        for one in sheet:
            one.y -= 300
            one.glide(one.x, one.y + 300, 0.35)
        self.sound("whoosh")
        return sheet

    def podium(self, won):
        """At the end everybody gets on the podium, and the winners are on top."""
        yield from self.next_up()
        self.starter.x = -999
        middle = self.camera + 320
        Actor("podium", middle, 262, shadow=False)
        mate, girl = self.others[1], self.others[0]
        self.others[2].alpha = 0
        # whoever got no points stands on the lowest step
        top, left, right = (self.hero, mate, girl) if won else (girl, self.hero, mate) if self.mine else (girl, mate, self.hero)
        for one, x, up in ((top, 0, 52), (left, -58, 32), (right, 54, 25)):
            one.x, one.y, one.z = middle + x, 268, up
            one.flip = x > 0
            one.shade.remove()
        self.roar(5, True)
        t = 0
        while t < 4.6:
            t += self.dt
            if won:
                self.hero.show("win", 1 + int(t * 11) % 11)
            if won and int(t * 3) != int((t - self.dt) * 3):
                self.burst("confetti", (middle + random.uniform(-260, 260), 90), 8)
                self.burst("sparks", (middle + random.uniform(-300, 300), 86), 3)
            yield
