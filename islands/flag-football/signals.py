"""The state final in the fourth year, in a stadium so loud that nobody hears a word. A girl shows the plays with her arms. First she's on the
giant screen, and he does every sign right away. After that the whole line does the play along with her, on the beat of the stands, and then
he runs it by heart."""
import math
import random
from minigame import Actor, KeyPlate, Line, Words, chance, clamp, crowd, pictures
from field import DEEP, LONG, WHITE, YARD, ZONE, Field
from players import BIG, EARLY, FAST, REST, ROUND, SPIN, FieldGame, Flag, Girl, Player, Runner, Shade, team

# it's wet tonight, so the one with the headscarf doesn't have to throw herself on the grass
SKYLINE = [name for i, name in enumerate(team("skyline", 6)) if i != 4]
CHAMPIONS = team("final_team", 6, dives=False)
pictures("signs.png", 140, 122, "signs-none signs-right signs-left signs-spin signs-clap signs-apart", whole=True)
pictures("final_line.png", 56, 76, "line-0 line-1 line-2 line-3", turns=True, whole=True)
pictures("final_tv.png", 141, 90, "tv-none tv-right tv-left tv-spin tv-clap tv-apart tv-empty tv-off", whole=True)
pictures("final_fans.png", 734, 136, "final_fans-0 final_fans-1", whole=True)
pictures("final_wall.png", 460, 38, "final_wall-1 final_wall-2 final_wall-3", whole=True)
pictures("final_phones.png", 734, 136, "final_phones-0 final_phones-1", whole=True)
for one, wide, tall in (("sky", 776, 262), ("clear", 776, 262), ("bowl", 734, 340), ("turf", 734, 190), ("screen", 173, 124), ("tent", 240, 214)):
    pictures("final_%s.png" % one, wide, tall, "final_" + one, whole=True)

# where everything runs to on the screen, how much lower his feet are, and how many yards it is to the sideline
MIDDLE, EYE, DROP, HALF = 400, 163, 113, 11
# how far to the side he has to be, how fast he runs, how far away the first ones are, how far apart the rows are at most, and where the last ones stand
OUT, SPEED, FIRST, APART = 1.8, 6.6, 9.5, 10
LAST = LONG - 4.5
SIGNS = ("left", "right", "spin")
KEYS = {"left": "left", "right": "right", "spin": "space"}
WORD = {"left": "Left", "right": "Right", "space": "Spin"}
# what every sign was, for somebody who did something else
WAS = {"left": "You had to go left.", "right": "You had to go right.", "spin": "You had to spin."}
# a spin that comes a bit too early goes on until the girls are there, if that's not longer than this
KEEPS = 0.5
# where the tent stands, and how far to each side of him two girls are when they close in
TENT, CLOSE = (-15.8, -1.2), 3.3
# the parts of the final, how much of the time is over when they start, and how long one sign takes: boom, boom, clap
PARTS = (("screen", 0), ("tent", 0.12), ("clap", 0.355), ("dark", 0.615), ("last", 0.8))
BEATS = {"screen": APART / SPEED, "tent": 1.25, "clap": 1.15, "dark": 1.2, "last": 1.15}
# how far to the side the line goes, where the four others stand in it, and how close they get to each other
STEP, SLOTS, ROOM = 3, (-4, -8, 4, 8), 3.2
COUNT = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}
# what the line on top says while everybody does the signs
LEARN = {"tent": "Do the signs with her. Remember them!", "clap": "Remember these! Do them with her.",
         "dark": "The power is out! Watch her lantern.", "last": "Last play! Score and you win."}


class Stadium(Field):
    """The biggest stadium of all four years, seen from lower down. low is how far it has slid down, because we look up at it in the end."""

    def __init__(self, up, light, air):
        self.up, self.light, self.air, self.lawn = up, light, air, False
        self.low = self.age = 0
        self.things, self.rolled = [], None
        floor = {"layer": "floor", "shadow": False}
        self.clear = Actor("final_clear", joint=(510, 322), **floor)
        self.moon = Actor("final_moon", joint="middle", alpha=0, scale=0.8, **floor)
        self.storm = Actor("final_sky", joint=(510, 322), **floor)
        self.turf = Actor("final_turf", joint=(470, 0), **floor)
        self.bowl = Actor("final_bowl", joint=(470, 322), **floor)
        self.fans = Actor("final_fans-0", joint=(470, 132), **floor)
        self.frame = Actor("final_screen", joint=(87, 127), **floor)
        self.glass = Actor("tv-none", joint=(71, 111), **floor)
        self.shine = Actor("final_shine", joint=(87, -8), **floor)
        # the first ones are behind the tent, so they only show when it's gone
        self.phones = [Actor("final_phones-%d" % i, joint=(470, 132), layer="screen", shadow=False, alpha=0) for i in (0, 1)]
        self.dark = 0
        self.wall = Actor("final_wall-3", joint="bottom", shadow=False)
        # only one row, so nobody stands in front of the screen
        self.crowds = [crowd("stand", rows=1, colors="panthers", x=0, y=0, wide=160, full=1, mix=60 + i, tint=air) for i in range(4)]
        self.ropes = [Line([], "#0d0a14", 2, layer="floor") for i in (0, 1)]
        self.sides = [Line([], WHITE, 3, layer="floor") for i in (0, 1)]
        self.far = Line([], WHITE, 1.3, layer="floor")
        self.near = Line([], WHITE, 3, layer="floor")
        self.goal = Line([], WHITE, 6, layer="floor")
        # somebody up there always takes a picture
        self.flashes = [Actor("final_flash", joint="middle", alpha=0, **floor) for i in range(3)]
        # how loud they are up there, and how long they're still up on their toes
        self.loud = self.flash = self.stomp = 0
        self.roll()

    @property
    def eye(self):
        return EYE + self.low

    @property
    def big(self):
        """The stadium gets a little bigger while he runs toward the end of it."""
        return 1 + 0.2 * clamp((self.up - 5) / 45, 0, 1)

    def spot(self, side, up):
        size = self.size(up)
        return MIDDLE + side * YARD * size, self.eye + DROP * size

    def put(self, actor, side, up, big=1, high=0):
        ahead = up - self.up
        if ahead > 66 or ahead < -8:
            actor.alpha = 0
            return
        size = DEEP / (DEEP + ahead)
        actor.alpha = 1
        actor.x, actor.y, actor.scale = MIDDLE + side * YARD * size, self.eye + DROP * size, size * big
        if high:
            actor.z = high * YARD * size

    def lives(self, dt):
        """What moves by itself: the clouds, and everybody in the stands."""
        self.age += dt
        self.storm.x = MIDDLE + math.sin(self.age * 0.16) * 15
        self.loud = max(0, self.loud - dt)
        self.stomp = max(0, self.stomp - dt)
        self.fans.picture = "final_fans-%d" % (1 if self.stomp else self.age * (6 if self.loud else 1.6) % 2)
        self.flash += dt
        if self.flash > (0.09 if self.loud else 0.3):
            self.flash = 0
            one = self.flashes[random.randrange(3)]
            way = random.choice((-1, 1))
            out = random.uniform(150, 420 if way < 0 else 240)
            one.x, one.y, one.z = MIDDLE + way * out, self.eye + 0.95, random.uniform(12, 22 + out * 0.24)
            one.alpha = 0 if one.alpha or self.dark else 1
        for i, some in enumerate(self.phones):
            some.x = MIDDLE + math.sin(self.age * 2 + i) * 1.5

    def roll(self):
        if self.rolled == (self.up, self.low):
            return
        self.rolled = self.up, self.low
        eye, big = self.eye, self.big
        for i, one in enumerate((self.clear, self.moon, self.storm, self.turf, self.bowl, self.fans, self.frame, self.glass, self.shine)):
            one.y = eye + i * 0.1
            if i > 3:
                one.scale = big
            if one is not self.storm:
                one.x = MIDDLE
        # next to the screen, where nothing is in front of it
        self.moon.x, self.moon.z = MIDDLE - 143, 172
        for some in self.phones:
            some.y, some.scale = eye, big
        for way, rope in zip((-1, 1), self.ropes):
            rope.points = [(MIDDLE + way * 83 * big, eye - 126 * big), (MIDDLE + (-225 if way < 0 else 190) * big, eye - (199 if way < 0 else 181) * big)]
        end = LONG + ZONE + 6
        self.put(self.wall, 0, end)
        size = self.wall.scale * 2.333
        times = 3 if size < 0.42 else 2 if size < 0.75 else 1
        self.wall.picture, self.wall.scale = "final_wall-%d" % times, size * times
        for i, some in enumerate(self.crowds):
            self.put(some, i * 13.4 - 20.1, end + 0.2, 1.6, 4.5)
        for thing in self.things:
            if -7 < thing[2] - self.up < 46:
                self.put(*thing)
            elif thing[0].alpha:
                thing[0].alpha = 0
        for way, line in zip((-HALF, HALF), self.sides):
            line.points = [self.spot(way, self.up - 5), self.spot(way, LONG + ZONE)]
        near, far, goal = [], [], []
        first = int(self.up) - 2
        for yard in range(first, first + 15):
            if yard % 5 and 0 < yard < LONG:
                self._row(near if yard < self.up + 5 else far, yard, ((-4.4, -3.6), (3.6, 4.4)))
        for yard in range(first // 5 * 5, LONG, 5):
            if yard >= 0:
                self._row(near if yard < self.up + 9 else far, yard, ((-HALF, HALF),))
        self._row(goal, LONG, ((-HALF, HALF),))
        self._row(far, LONG + ZONE, ((-HALF, HALF),))
        self.goal.wide = max(2, 7 * self.size(LONG))
        self.near.points, self.far.points, self.goal.points = near, far, goal

    def _row(self, points, up, parts):
        for left, right in parts:
            points += [self.spot(left, up), self.spot(right, up), None]


class Star(Runner):
    """Thor in the big stadium. away is how many yards in front of us he is, and he looks at us when it's over."""
    away, goes_on, turned = 0, False, False

    def step(self, dt, across, most=FAST):
        if abs(self.side) > 9 and self.side * across > 0:
            # she's right there under the tent, so he stays on the grass
            across, self.rush = 0, self.rush * 0.6
        # there's only one clap from one side to the other, so he's quicker tonight
        Runner.step(self, dt, across * 1.25, most)

    def look(self):
        """Puts him where he is on the screen, smaller when he's further away."""
        field = self.field
        size = DEEP / (DEEP + self.away)
        x, y = field.spot(self.side, field.up + self.away)
        moves = 0.8 if self.runs or self.goes_on or abs(self.rush) > 1 else 0
        sways = math.sin(self.age * 15) * 5 * min(1, self.dizzy) if not self.good else 0
        big = self.scale = BIG * size
        self.x = x + math.cos(self.age * 40) * moves + sways
        self.y = y + math.sin(self.age * 40) * moves
        if self.spins:
            self.face = ROUND[int(self.spun / SPIN * 8) % 8]
        else:
            self.face = "south" if self.turned else "north-west" if self.rush < -4 else "north-east" if self.rush > 4 else "north"
        self.ball.x, self.ball.y, self.ball.scale = self.x + 15 * big, self.y - 0.4, 1.1 * size
        self.ball.z, self.ball.angle = self.z + 30 * big, 72
        self.ball.alpha = 0 if self.face in ROUND[4:7] else 1
        self.belt.x, self.belt.y, self.belt.z, self.belt.scale = self.x, self.y + 0.2, self.z + 15 * big, big
        self.shade.under(self, field.light)
        self.shade.face = self.face


class Mate(Actor):
    """Somebody from our team who stands in line with him and does every sign along with her."""

    def __init__(self, field, name, slot):
        Actor.__init__(self, name, 0, 0, face="north", shadow=False, tint=field.air)
        self.shade = Shade(name, face="north")
        self.field, self.slot = field, slot
        self.starts(field.up)

    def starts(self, line):
        """Back in her place, for the next play."""
        self.side, self.up = self.slot, line + 0.35
        self.age, self.spun, self.off, self.pushed = 0, None, False, False

    def step(self, dt, goes, edge, bob):
        """One step to where the line goes. edge is as far as she gets, because somebody is in the way there. True when she gets pushed."""
        self.age += dt
        way = 1 if self.slot > 0 else -1
        if self.off:
            # the play has started, and she runs out on her side
            self.side += way * 9 * dt
            self.up += 4 * dt
            want = self.side + way
        else:
            want = way * max((self.slot + goes) * way, edge * way)
            self.side += clamp(want - self.side, -13 * dt, 13 * dt)
        far = want - self.side
        self.z = abs(math.sin(self.age * 14)) * min(6, abs(far) * 8) + bob * 2
        self.angle = clamp(far * 5, -7, 7)
        if self.spun is None:
            self.face = "north-east" if far > 0.4 else "north-west" if far < -0.4 else "north"
        else:
            self.spun += dt
            self.face = ROUND[int(self.spun / SPIN * 8) % 8]
            if self.spun > SPIN:
                self.spun = None
        self.field.put(self, self.side, self.up, BIG)
        if self.up - self.field.up < -2.6:
            self.alpha = 0
        self.shade.under(self, self.field.light)
        self.shade.face = self.face
        hit, self.pushed = not self.pushed and not self.off and (edge - self.slot - goes) * way > 0.3, (edge - self.slot - goes) * way > 0.3
        return hit


class Signals(FieldGame):
    """First the screen shows every sign right when he needs it. Then the whole line does the play with her before he runs it, then only what
    comes after a clap counts, then the power goes out, and in the end there's one last play."""
    title = "Hand signals"
    how = "It's too loud to hear the plays, so a girl shows them with her arms: left, right or spin. Do the same and remember them, because then you run the play alone."
    sounds_like = "stadium"
    controls = [("left right", "run there"), ("space", "spin"), ("mouse", "run there, click to spin")]
    arrows_by = "mouse"
    clock = 120
    sides = ("BLHS", "Skyline")
    colors = ("#3fb3a6", "#5f8f3f")
    goals = ("Score three touchdowns", "Score seven touchdowns", "Win the final")
    first_star = ("Score two touchdowns", "Score one touchdown")
    scene, them = "final_place", SKYLINE
    air = "#dbe6f0"
    learns = SIGNS

    def start(self):
        # after a lost round everything is slower, the arrows stay on the screen and he gets more tries
        self.easy = min(2, self.lost_rounds)
        self.needs = ((3, 7), (2, 7), (1, 6))[self.easy]
        self.goals = self._tasks = ("Score %s touchdown%s" % (COUNT[self.needs[0]], "" if self.needs[0] == 1 else "s"),
                                    "Score %s touchdowns" % COUNT[self.needs[1]], self.goals[2])
        self.field = Stadium(6, MIDDLE, self.air)
        self.thor = Star(self.field)
        self.girls, self.thrown = [], []
        self.lesson, self.waited = list(self.learns), 0
        self.task, self.hint, self.there = (), None, None
        self.tip = KeyPlate(None, "", self.thor, 0, 0)
        # how often he can go on from where he lost a flag, the row he lost it at, the one that waits for him now, and if the arrows stay
        self.tries, self.lost_row, self.again, self.helps, self.slipped = 0, None, None, False, False
        self.oops = 0
        self.whole = self.clock
        self.live = self.scored = False
        self.touchdowns = self.claps = self.steps = 0
        self.goal(0)                                   # counts up to the touchdowns of the next star
        self.began = 6
        self.many, self.part, self.signs = 4, "screen", []
        # what's still to come in this play, as (how far up, who, which sign), what she shows right now, and the one he got wrong
        self.rows_left, self.shown, self.sign, self.now = [], None, None, False
        self.said, self.squeaks = ("", 0), 0
        # True while the line does the signs with her, where the line goes, what's up on the screen already, and what comes before the clap
        self.dancing, self.goes_to, self.bulbs, self.fakes = False, 0, [], []
        # how many signs she showed and how many of them he did with her, the drums that are still to come, and if the part has just begun
        self.shown_all = self.in_step = self.pulse = 0
        self.booms, self.first = [], True
        self.places()
        self.mates = [Mate(self.field, "line-%d" % i, slot) for i, slot in enumerate(SLOTS)]
        self.tent = Actor("final_tent", joint="bottom", layer="front", shadow=False)
        self.caller = Actor("signs-none", layer="front", shadow=False)
        self.lamp = Actor(None, 0, 0, shines=0, shadow=False)
        self.drips = [Actor("splash", 0, 0, scale=0.3, alpha=0, layer="front", shadow=False) for i in range(3)]
        # somebody forgot a rubber duck in the puddle next to the tent
        self.pond = Actor("final_puddle", 0, 0, layer="floor", shadow=False)
        self.duck = Actor("duck", 0, 0, shadow=False)
        # Thor on the giant screen, filmed from the front, and what else it says there
        self.on_air = Actor("thor", 0, 0, layer="floor", shadow=False, face="south", alpha=0, stride=20)
        self.says = []
        self.shows(None)
        self.weather()
        self.stand_ready()
        self.lines_up(4)
        for girl in self.girls:
            girl.shown(0)
            girl.stands(self.field, *girl.seen)
        self.thor.look()
        self.line_moves(0)
        for flag in self.thor.flags:
            flag.hangs(0.1, 0)

    def places(self):
        """Cones along both sidelines, and what the rain has left on the grass."""
        for up in range(0, LONG + ZONE + 1, 10):
            for side in (-HALF - 0.6, HALF + 0.6):
                self.field.add(Actor("cone", 0, 0), side, up, 0.7)
        self.puddles = [(random.choice((-1, 1)) * random.uniform(1, 7.5), up + random.uniform(-2, 2)) for up in (13, 21, 29, 37, 45)]
        for side, up in self.puddles:
            self.field.add(Actor("final_puddle", 0, 0, layer="floor", shadow=False), side, up, 0.9)

    def wants(self):
        """Nobody steers him anymore once it's over, and in line he only goes one step to each side."""
        across = 0 if self.thor.away or self.thor.goes_on else FieldGame.wants(self)
        return 0 if self.dancing and self.thor.side * across > STEP - 0.7 else across

    @property
    def gone(self):
        return 1 - (self.clock or 0) / self.whole

    # ---- the rain, and what drips off the tent

    def weather(self):
        self.pours = 1
        self.run(self.rain())

    def rain(self):
        """Two pictures full of drops fall one behind the other, and some of them splash on the grass."""
        wet = [Actor("rain", 320, 300 - 300 * i, layer="air", shadow=False, alpha=0.5) for i in (0, 1)]
        drops = [Actor("splash", 0, 0, layer="floor", scale=0.35, alpha=0, shadow=False) for i in range(4)]
        since = 0
        while self.pours:
            for one in wet:
                one.alpha = 0.5 * self.pours
                one.y += 620 * self.dt
                if one.y > 600:
                    one.y -= 600
            since += self.dt
            if since > 0.09:
                since = 0
                drops.append(drops.pop(0))
                drops[0].alpha = 0
                drops[3].x, drops[3].y, drops[3].alpha = random.randint(20, 620), random.randint(int(self.field.eye) + 12, 296), 0.6 * self.pours
                drip = self.drips[int(self.time * 11) % 3]
                drip.alpha = 0
                if self.field.up - self.began < 0.5:
                    # it runs off the edge of the roof
                    drip.x, drip.y, drip.alpha = self.tent.x + random.choice((-92, -60, -22, 20, 58, 94)), self.tent.y + random.uniform(4, 8), 0.8
            yield
        for one in wet + drops + self.drips:
            one.remove()

    # ---- the giant screen

    def tv(self, what=None, words=(), color="#fff2c4"):
        """What's on the screen now: a sign, "thor" or nothing, and up to two lines of words over it."""
        for one in self.says + self.bulbs:
            one.remove()
        self.bulbs = []
        self.field.glass.picture = "tv-" + (what if what in SIGNS + ("none", "clap") else "empty" if what or words else "off")
        self.on_air.alpha = 1 if what == "thor" else 0
        self.says = [Words(text, 0, 0, size, color) for text, size in words]
        self.screen_stays()

    def screen_stays(self):
        """Everything on the screen stays there while it gets bigger."""
        field, thor, him = self.field, self.thor, self.on_air
        eye, big = field.eye, field.big
        # the two big words at the very end leave room for the cup under them
        high = 53 if len(self.says) < 2 else 70 if self.says[0].size < 3 else 84
        for one in self.says:
            one.x, one.y = MIDDLE, eye - high * big
            high -= 27
        for one in self.bulbs:
            one.x, one.y, one.z, one.scale = MIDDLE + one.place * big, eye + 1, 66 * big, one.big * big
            if one.turns:
                one.angle += 260 * self.dt
        if him.alpha:
            # a camera behind the end zone films him, so on the screen left is right
            him.scale = 1.15 * big
            him.x = MIDDLE - clamp(thor.side * 4, -42, 42) * big + math.cos(self.time * 40) * 0.8
            him.y, him.z = eye + 0.95, 24 * big + thor.z * 0.6
            him.face = ROUND[(ROUND.index(thor.face) + 4) % 8] if thor.spins else "south-east" if thor.rush < -4 else "south-west" if thor.rush > 4 else "south"

    # ---- what she shows

    def shows(self, sign):
        """Puts her arms there, and in the beginning the giant screen shows it too."""
        self.shown, self.claps = sign, 0
        self.caller.picture = "signs-" + (sign or "none")
        if self.part == "screen":
            self.tv(sign or "none")
        if sign:
            self.caller.hop(6, 0.2)
            if not self.dancing:                       # there you hear the stands instead
                self.sound("tap")

    # ---- the line does the signs with her

    def dance(self):
        """She shows the play, and the whole line does it along with her. What she shows before a clap doesn't count."""
        self.dancing, self.goes_to = True, 0
        self.asks(LEARN[self.part])
        self.tv("board" if self.part != "dark" else None)
        learns = self.part == "tent" and self.first
        if learns:
            self.point(self.caller)
        if self.fakes and self.part == "clap":
            self.asks("If she claps, forget those signs!")
        for i, sign in enumerate(self.fakes):
            if i and self.part == "clap" and self.first:
                self.girls[1].say("I know that one!", 1.1)
            yield from self.one_beat(sign, i, len(self.fakes))
        if self.fakes:
            yield from self.forgets()
            self.asks(LEARN["clap"])
        for i, sign in enumerate(self.signs):
            yield from self.one_beat(sign, i, len(self.signs), learns)
            self.point()
        self.dancing = False
        self.shows(None)

    def one_beat(self, sign, i, many, learns=False):
        """Boom, boom, clap, that's everybody in the stands. She shows a sign, and on the clap everybody does it."""
        beat, gone, did, wrong = self.one_sign, 0, False, False
        self.shows(sign)
        self.shown_all += 1
        self.sound("stands_stomp")
        booms = [(0.5, "stands_clap"), (0.25, "stands_stomp")]
        while gone < beat or learns and not did and gone < 5:
            gone += self.dt
            self.pulse = abs(math.sin(gone / beat * math.pi * 2))
            if not did and self.is_with_her(sign):
                did = True
                self.shows_key()
                self.lights_up(sign, i, many)
            elif not did and gone > (0 if learns or self.easy else 0.5 * beat):
                self.shows_key(KEYS[sign])
            if not did and not wrong and gone > beat * 0.6 and sign != "spin" and self.thor.rush * (-1 if sign == "left" else 1) < -4:
                wrong = True
                self.float("Other way!", self.thor, "bad")
            if booms and gone > booms[-1][0] * beat:
                name = booms.pop()[1]
                self.sound(name)
                if name == "stands_clap":
                    self.all_do(sign)
            yield
        self.shows_key()

    def is_with_her(self, sign):
        """If he does the same, or is on his way there."""
        thor = self.thor
        if sign == "spin":
            return thor.spins
        way = -1 if sign == "left" else 1
        return thor.side * way > OUT or thor.rush * way > 4 and thor.side * way > -0.6

    def lights_up(self, sign, i, many):
        """He did it with her, so its arrow lights up on the giant screen. He writes down the whole play himself."""
        self.in_step += 1
        self.sound("wet_step")
        self.burst("drops", (self.thor.x, self.thor.y - 2), 8)
        if self.part == "dark":
            return
        self.hangs_up(sign, i, many).pop(1.5)

    def hangs_up(self, sign, i, many):
        """One arrow on the giant screen."""
        one = Actor("arrow_round" if sign == "spin" else "arrow_side", MIDDLE, 0, joint="middle", layer="floor", shadow=False, flip=sign == "left")
        one.big = min(1, 3 / many)
        one.place, one.turns = (i - (many - 1) / 2) * 46 * one.big, sign == "spin"
        self.bulbs.append(one)
        self.screen_stays()
        return one

    def writes(self):
        """What's on the giant screen while he runs: the sign he lost a flag at, the whole play with the next sign lit up, or himself."""
        if self.part == "dark":
            return
        if self.again:
            self.tv(self.rows_left[0][2])
        elif self.helps:
            self.tv("board")
            many = len(self.signs)
            for i, sign in enumerate(self.signs):
                one = self.hangs_up(sign, i, many)
                if i != many - len(self.rows_left):
                    one.big, one.alpha, one.turns = one.big * 0.75, 0.35, False
            self.screen_stays()
        else:
            self.tv("thor")

    def all_do(self, sign):
        """The clap. The four next to him do it, the stands go up, and Skyline is looking."""
        way = {"left": -1, "right": 1, "spin": 0}[sign]
        for mate in self.mates:
            if way == 0:
                mate.spun = 0
        self.goes_to = way * STEP if way else self.goes_to
        self.field.stomp = 0.3
        for some in self.field.crowds:
            some.wave(0.4)
        if self.part == "clap":
            # they've seen all of these before, so they do them too
            for girl in self.girls[:4]:
                girl.hop(12, 0.3)

    def forgets(self):
        """She claps. Everything on the screen comes down, and Skyline has learned all of that for nothing."""
        self.shows("clap")
        self.asks("She clapped! Now the real play comes.")
        self.goes_to = 0
        for i, one in enumerate(self.bulbs):
            self.run(self.comes_down(one, 0.08 * i))
        self.bulbs = []
        beat = BEATS[self.part] * (1.35 if self.first else 1)
        if self.part == "clap" and self.first:
            self.girls[0].say("Wait, what?", 1.6)
        for part in (0.25, 0.25, 0.5):
            self.sound("stands_clap")
            self.field.stomp = 0.2
            yield beat * part
        self.tv("board")

    def comes_down(self, one, late):
        """One arrow hangs on its last hook, falls off the screen and bounces in front of the wall."""
        gone, field = 0, self.field
        while gone < 0.2 + late:
            gone += self.dt
            one.angle = math.sin(gone * 34) * 16
            yield
        wall = field.spot(0, LONG + ZONE + 5)[1]
        one.layer, one.z, one.y = None, one.z + wall - one.y, wall
        fast, turns, hits = 0, random.choice((-300, 300)), 0
        while hits < 2:
            fast -= 640 * self.dt
            one.z += fast * self.dt
            one.angle += turns * self.dt
            if one.z < 14:
                one.z, fast, turns, hits = 14, -fast * 0.4, turns * 0.4, hits + 1
                self.burst("sparks", (one.x, one.y), 8)
                self.sound("metal")
            yield
        while one.alpha > 0:
            one.alpha = max(0, one.alpha - self.dt * 2.5)
            yield
        one.remove()

    def line_moves(self, dt):
        """The four next to him go where she points. When he goes the other way he pushes them along."""
        for i, mate in enumerate(self.mates):
            next_to = self.mates[i - 1] if i % 2 else self.thor
            if mate.step(dt, self.goes_to, next_to.side + (ROOM if mate.slot > 0 else -ROOM), self.pulse if self.dancing else 0):
                if self.dancing:
                    mate.hop(12, 0.25)
                    self.burst("drops", (mate.x, mate.y - 4), 6)

    def shows_key(self, key=None, now=True):
        """The key he needs hangs over his head. It's pale when it only comes soon."""
        self.tip.show(key, WORD.get(key, ""), now)
        self.tip.key = key
        self.hint = self.tip if key and now else None

    def next_key(self):
        """While the big screen shows every sign, and after a lost round, the key for the next one hangs there too."""
        if not self.live or self.waited:
            return
        if not self.rows_left or not (self.now or self.easy > 1 and self.part != "last" or self.again) or self.does_it(self.rows_left[0][2]):
            return self.shows_key()
        up, girls, sign = self.rows_left[0]
        left = (up - self.field.up) / SPEED
        if self.now or self.again or left < 1:
            self.shows_key(KEYS[sign], sign != "spin" or left < 0.9)
        else:
            self.shows_key()

    def stand_ready(self):
        """The tent and the girl under it are where the play starts, and he runs away from them."""
        field = self.field
        if self.thor.away:
            self.tent.alpha = self.duck.alpha = self.pond.alpha = 0
            return
        away = field.up - self.began
        field.phones[1].alpha = field.dark
        if away > 8 and not self.tent.alpha:
            # all of that is far behind him by now
            field.phones[0].alpha += clamp(field.dark - field.phones[0].alpha, -0.1, 0.05)
            return
        field.put(self.pond, -8.3, self.began - 0.3, 0.75)
        field.put(self.duck, -8.3 + math.sin(self.time * 0.6) * 1.1, self.began - 0.35, 1.1)
        self.duck.flip = math.cos(self.time * 0.6) < 0
        self.duck.angle = math.sin(self.time * 2.3) * 7
        if self.thor.side < -6.4 and away < 0.6 and self.time > self.squeaks:
            # he stepped into it
            self.squeaks = self.time + 1.2
            self.duck.hop(34, 0.55)
            self.burst("drops", (self.duck.x, self.duck.y), 14)
            self.sound("splash")
        side, ahead = TENT
        size = DEEP / (DEEP + max(ahead + self.began - field.up, -9))
        x, y = MIDDLE + side * YARD * size, field.eye + DROP * size
        big = size / (DEEP / (DEEP + ahead))
        here = y - 214 * big < 330 and x + 130 * big > -30
        for one, high in ((self.tent, 0), (self.caller, 5)):
            one.x, one.y, one.scale, one.alpha = x, y + high * big, big, 1 if here else 0
        self.lamp.x, self.lamp.y, self.lamp.z = x - 72 * big, y, 108 * big
        field.phones[0].alpha += clamp((0 if here else field.dark) - field.phones[0].alpha, -0.1, 0.05)
        self.lamp.shines = 150 if here and self.darkness else 0

    # ---- one play

    def drive(self):
        """The line does the play with her, he runs it, and either he's in the end zone or somebody has a flag."""
        part, last = self.part, self.part == "last"
        if last:
            # whoever is really good gets a longer one, and whoever lost a few flags on the way a short one
            self.many = 5 if self.touchdowns > 7 else 4 if self.touchdowns > 6 else 3 if self.touchdowns > 2 else 2
        else:
            self.many = 4 if part == "screen" else clamp(self.many, 2, 4)
        # there's only one try in the last play, and only somebody who lost twice still sees the arrows then
        self.tries = 0 if last else 1 + self.easy
        self.helps = (self.slipped or self.easy > 0) and (not last or self.easy > 1) or part == "tent" and self.first
        yield from self.back_to(max(2, LAST - FIRST - self.apart * (self.many - 1)))
        self.fakes = self.play_of(2 if self.first or self.touchdowns > 7 else 1 if last else random.randint(1, 2)) if part in ("clap", "last") else []
        if part == "screen":
            self.now = True
            self.next_line()
            yield 0.3
        else:
            yield from self.dance()
        yield from self.runs_it()
        self.first, self.slipped = False, not self.scored
        self.shows_key()
        self.field.loud = 1.6
        if self.scored:
            self.many += 1
            if not last:
                self.asks("Touchdown! Back to the team.")
            yield from self.touchdown()
        else:
            self.many -= 1
            self.asks("%s %s" % (self.wrong(), "The game is over." if last else "Back to the team."))
            self.tv(self.sign if part != "dark" else None)
            yield 1
        if not last:
            self.answers()

    @property
    def apart(self):
        """How many yards it is from one row to the next, so one comes with every clap."""
        return SPEED * self.one_sign

    @property
    def one_sign(self):
        """How long one sign takes. The last play is a bit slower for somebody who lost a few flags."""
        return BEATS[self.part] * (1.4 if self.part == "last" and self.touchdowns < 8 else 1) * (1 + 0.12 * self.easy)

    def back_to(self, line):
        """He runs back to the others, and for a moment we see his face. While everything flies by, Skyline gets into place again."""
        field, thor, start = self.field, self.thor, self.field.up
        self.began, self.goes_to, self.pulse, ready = line, 0, 0, False
        for mate in self.mates:
            mate.starts(line)
        if start > line + 4:
            thor.turned = thor.goes_on = True
            thor.fast = gone = 0
            while gone < 0.55:
                gone += self.dt
                k = clamp(gone / 0.55, 0, 1)
                k = k * k * (3 - 2 * k)
                if k > 0.5 and not ready:
                    ready = True
                    self.clean(line)
                    self.lines_up(self.many)
                field.up = start + (line - start) * k
                thor.side -= thor.side * min(1, 8 * self.dt)
                yield
            thor.turned = thor.goes_on = False
        if not ready:
            self.clean(line)
            self.lines_up(self.many)
        field.up = line

    def clean(self, line):
        """Everybody from the last play goes, he gets a new flag, and he stands at line."""
        thor = self.thor
        for girl in self.girls:
            for flag in girl.has:
                flag.remove()
            girl.remove()
        self.new_flag()
        self.girls, self.thrown, self.rows_left, self.again = [], [], [], None
        self.field.up = self.began = line
        thor.spun, thor.dizzy, thor.wasted, self.scored = None, 0, 0, False

    def new_flag(self):
        for i, flag in enumerate(self.thor.flags):
            if not flag.hung:
                self.thor.flags[i] = Flag(self.thor, i * 2 - 1)

    def next_line(self):
        """What he has to do now, and how far he is."""
        self.asks("Do what the big screen shows!" if self.now else "Now run! Sign %d of %d" % (len(self.signs) - len(self.rows_left) + 1, len(self.signs)))

    def from_here(self):
        """Like in every game, the next try starts where they got his flag. The same two girls come again, and this time the key waits for him."""
        thor, field = self.thor, self.field
        up, girls, sign = self.lost_row
        self.asks("%s Again from here!" % self.wrong())
        if self.part != "dark":
            self.tv(sign)
        yield 0.9
        for girl in girls:
            for flag in girl.has:
                flag.remove()
            girl.remove()
            self.girls.remove(girl)
        self.new_flag()
        thor.spun, thor.dizzy, thor.wasted = None, 0, 0
        self.rows_left.insert(0, (up, self.row_of(len(self.signs) - len(self.rows_left) - 1, up), sign))
        self.again, self.oops = True, 0
        start, gone = field.up, 0
        while gone < 0.4:
            gone += self.dt
            field.up = start + (up - SPEED * 1.3 - start) * min(1, gone / 0.4)
            yield
        self.booms = [0.25, 0.5]
        self.writes()
        self.live = thor.runs = True
        self.sound("whistle")

    def runs_it(self):
        """Everybody else runs out to the sides, and he runs past the rows."""
        self.now = self.part == "screen"
        thor = self.thor
        thor.wasted, thor.dizzy = 0, 0
        if self.now:
            self.shows(self.signs[0])
        else:
            self.next_line()
            if self.part == "dark":
                self.tv()
            self.writes()
        self.booms = [0.25, 0.5]
        self.live = thor.runs = True
        self.sound("whistle")
        for mate in self.mates:
            mate.off = True
        yield self.until(lambda: not self.live)
        while not self.scored and self.tries > 0:
            self.tries -= 1
            yield from self.from_here()
            yield self.until(lambda: not self.live)
        self.shows(None)

    def play_of(self, many):
        """Signs in a row. He never has to stay on the same side twice, so there's always something to do."""
        while True:
            signs, side = [], random.choice(SIGNS[:2])
            while len(signs) < many:
                if signs[-1:] != ["spin"] and chance(0.36):
                    signs.append("spin")
                else:
                    signs.append(side)
                    side = "right" if side == "left" else "left"
            if many < 3 or "spin" in signs:
                return signs

    def lines_up(self, many):
        """The signs for this play, and two girls for each of them."""
        line, signs = self.began, self.play_of(many)
        if self.lesson and self.part == "screen":
            # behind the start card he stays on the side where you can see him
            signs[:4] = ("left", "spin", "left", "spin") if self._acting else ("right", "spin", "left", random.choice(("right", "spin")))
        self.signs = signs
        self.rows_left = [(line + FIRST + self.apart * i, self.row_of(i, line + FIRST + self.apart * i), sign) for i, sign in enumerate(signs)]

    def row_of(self, i, up):
        """Two girls who wait there, not in front of the ones behind them."""
        girls = []
        out = (4.2, 8, 5.6, 9.4, 4.2)[i % 5]
        for way, who in zip((-1, 1), (self.them[(i * 2 + n + self.touchdowns) % len(self.them)] for n in (0, 1))):
            girl = Girl(who, way * out, up)
            girl.does, girl.place, girl.apart = "row", way * out, way
            girls.append(girl)
        self.girls += girls
        return girls

    def teaches(self, across):
        """True while everything waits until he has done what she shows."""
        if not self.live or not self.rows_left:
            return False
        up, girls, sign = self.rows_left[0]
        # a spin is short, so for that one they're nearly there when everything stops
        if sign not in self.lesson and not self.again or up - self.field.up > SPEED * (0.24 if sign == "spin" else 0.5):
            return False
        self.waited += self.dt
        if self.does_it(sign) or self.waited > 6:
            self.again = None
            if sign in self.lesson:
                self.learned(sign)
            self.waited = 0
            self.shows_key()
            return False
        self.shows_key(KEYS[sign])
        return True

    def does_it(self, sign):
        """If he is where that sign says, or spins."""
        thor = self.thor
        return thor.spins if sign == "spin" else thor.side < -OUT if sign == "left" else thor.side > OUT

    def does(self):
        """He spins, when there is something to spin for."""
        thor = self.thor
        if self.dancing and thor.spin():
            # nobody gets dizzy in line, only wet
            thor.good = True
            self.sound("whoosh")
            self.burst("drops", (thor.x, thor.y - 30), 8)
        elif self.again and self.waited and self.rows_left[0][2] != "spin":
            # the key for this one hangs over his head, so the girls only wait for one wrong key
            self.oops += 1
            thor.wiggle()
            if self.oops > 1:
                self.waited = 9
        elif self.live and thor.spin():
            self.sound("whoosh")
        elif self.live:
            thor.wiggle()
        elif not self.dancing:
            thor.hop(12, 0.3)

    def goes(self, dt):
        """One step of him, of the grass and of everybody on it."""
        across, thor, field = self.wants(), self.thor, self.field
        if self.teaches(across):
            # he can go to the side while everything waits for him
            return thor.step(dt, across, 0)
        if self.live and thor.wants < 0.15 and not thor.spins and thor.dizzy <= 0:
            # he pressed it a moment too early, and he meant this one
            self.does()
        thor.wants += dt
        if self.live and thor.spins and thor.spun + dt >= SPIN and self.rows_left and self.rows_left[0][2] == "spin":
            if self.rows_left[0][0] - field.up < SPEED * KEEPS * (1 + 0.3 * self.easy):
                # a bit too early is fine, he goes around once more
                thor.spun -= SPIN - dt
        wasted = thor.wasted
        thor.step(dt, across, SPEED)
        if self.live and thor.wasted > wasted:
            if wasted:
                self.banner("Flag guarding", "You can't push their hands away, so that run doesn't count.", 1.8)
                self.sound("deny")
                self.sign, self.tries = None, 0
                self.ends()
            else:
                self.float("Too early", thor, "bad")
        field.up += thor.fast * dt
        field.roll()
        for girl in self.girls:
            girl.chase(thor, dt)
            girl.shown(dt)
            girl.stands(field, *girl.seen)
            girl.lets_see(thor)
            for flag in girl.has:
                flag.hangs(dt, 0)
        if self.live and field.up >= LONG:
            self.scored = True
            self.ends()

    def ends(self):
        """The play is over."""
        self.live = self.thor.runs = False

    def update(self, dt):
        self.goes(dt)
        thor, field = self.thor, self.field
        self.line_moves(dt)
        if self.shown == "clap":
            # her hands go apart and together again, and everybody sees it
            self.claps += dt
            what = "apart" if self.claps % 0.24 > 0.14 else "clap"
            self.caller.picture = "signs-" + what
            field.glass.picture = "tv-" + what
        field.lives(dt)
        self.stand_ready()
        self.screen_stays()
        self.next_key()
        self.splashes(dt)
        for up, girls, sign in self.rows_left:
            left = (up - field.up) / SPEED
            close = clamp((1.9 - left) / 0.9, 0, 1) if self.live and self.rows_left[0][1] is girls else 0
            for girl in girls:
                if girl.does == "row":
                    # they step from one foot to the other, and whoever is next closes in on him
                    there = girl.place * (1 - close) + (thor.side + girl.apart * CLOSE) * close
                    girl.side += (there - girl.side) * min(1, dt * (3 + close * 8))
        if self.rows_left and self.live and not self.waited:
            up, girls, sign = self.rows_left[0]
            left = (up - field.up) / SPEED
            if self.booms and left < self.booms[-1] * self.one_sign:
                self.booms.pop()
                self.sound("stands_stomp")
            if left < EARLY:
                self.jumps(girls, sign, 1 - left / EARLY)
            if left < 0.04:
                self.rows_left.pop(0)
                self.gets_through(up, girls, sign)
        for girl in self.thrown:
            girl.alpha = girl.shade.alpha = clamp((girl.up - field.up + 4.4) / 1.6, 0, 1)
            girl.shade.alpha *= 0.42
            # it's so wet that they slide on for a while
            if girl.does == "row jumps":
                girl.leap = min(1, girl.leap + dt * 2.6)
                girl.z = 22 * math.sin(girl.leap * math.pi)
                girl.side += girl.falls * 9 * dt
                if girl.leap == 1:
                    girl.does, girl.z = "lies", 0
                    self.wet(girl)
            elif girl.slide > 0.2 and girl.does == "lies":
                girl.side += girl.falls * girl.slide * dt
                girl.slide *= 1 - 3 * dt

    def splashes(self, dt):
        """Every step on the wet grass, and a big one in a puddle."""
        thor, field = self.thor, self.field
        if not self.live or self.waited:
            return
        self.steps += dt
        if self.steps > 0.22:
            self.steps = 0
            self.burst("drops", (thor.x + random.choice((-10, 10)), thor.y - 2), 2)
        for side, up in self.puddles:
            if 0 < field.up - up <= thor.fast * dt + 0.001 and abs(side - thor.side) < 2.6:
                self.burst("drops", (thor.x, thor.y - 4), 14)
                self.sound("splash")

    def jumps(self, girls, sign, gone):
        """When he's already where the play said, they both fly to the other side. If not, or when it's a spin, both of them reach for him."""
        thor = self.thor
        fooled = sign != "spin" and thor.side * (-1 if sign == "left" else 1) > OUT * 0.4
        for girl in girls:
            if girl.does == "row":
                girl.does, girl.was = "row jumps", girl.side
                girl.flies = fooled
                if fooled:
                    # he's on one side, and they both fly to the other one, the second one further than the first
                    way = 1 if sign == "left" else -1
                    girl.falls = way
                    girl.goes = thor.side + way * (11 if girl.apart == way else 3.4) - girl.side
                else:
                    girl.goes, girl.falls = girl.apart * 1.2, -girl.apart
            girl.leap = clamp(gone, 0, 1) * (1 if girl.flies else 0.28)
            girl.side = girl.was + girl.goes * clamp(gone, 0, 1)
            girl.z = 14 * math.sin(girl.leap * math.pi)

    def gets_through(self, up, girls, sign):
        """He was where the play said, or somebody has a flag."""
        if self.does_it(sign):
            self.thor.wasted = 0
            for girl in girls:
                girl.slide = 9
                if not girl.flies:
                    # he spins or slips through, and they fly off to both sides
                    girl.does, girl.falls, girl.leap = "row jumps", girl.apart, 0.3
                    girl.side -= girl.apart * 0.4
                else:
                    girl.does, girl.leap, girl.z = "lies", 1, 0
                    self.wet(girl)
                self.thrown.append(girl)
            self.missed()
            # the same clap as before
            self.sound("stands_clap")
            self.field.loud, self.field.stomp, self.booms = 0.7, 0.3, [0.25, 0.5]
            if self.rows_left:
                self.next_line()
                if not self.now:
                    self.writes()
            else:
                self.asks("Run to the end zone!")
                if self.part == "last":
                    # nobody up there breathes until he's over the line
                    self.slow(0.9, None, 0.35)
            if self.now:
                self.shows(self.rows_left[0][2] if self.rows_left else None)
        else:
            self.sign, self.lost_row = sign, (up, girls, sign)
            near = min(girls, key=lambda g: abs(g.side - self.thor.side))
            for girl in girls:
                if girl is not near:
                    girl.does, girl.leap, girl.z, girl.slide = "lies", 1, 0, 0
                    girl.side = self.thor.side + girl.apart * 7
            self.pulled(near)

    def pulled(self, girl):
        """She has one of his flags."""
        thor = self.thor
        flag = min((f for f in thor.flags if f.hung), key=lambda f: abs(thor.side + f.side - girl.side))
        girl.does = "has it"
        girl.hand = 1 if girl.side > thor.side and thor.side < 9 or thor.side < -8 else -1
        girl.beside = thor.side + girl.hand * 3
        flag.goes_to(girl, girl.hand)
        girl.has = [flag]
        self.freeze(0.1)
        self.shake(3)
        self.sound("flag_off")
        self.ends()

    def missed(self):
        """Nobody has his flag."""
        if self.thor.spins:
            self.thor.good = True
        self.sound("whoosh")
        for some in self.field.crowds:
            some.wave(0.5)

    def wet(self, girl):
        """She lands in the wet grass."""
        self.burst("drops", (girl.x, girl.y - 4), 12)
        self.sound("splash")

    def wrong(self):
        """What it should have been."""
        if not self.sign:
            return "Too many spins."
        return "You spun too early." if self.sign == "spin" and self.thor.dizzy > REST else WAS[self.sign]

    def float(self, text, at, tone="plain"):
        """Never the same words twice in a moment."""
        if text != self.said[0] or self.time - self.said[1] > 0.8:
            FieldGame.float(self, text, at, tone)
        self.said = text, self.time

    # ---- after a run

    def touchdown(self):
        """Six points. He slides on with his arms up, and the whole stadium sees it on the screen."""
        thor, field = self.thor, self.field
        self.score += 6
        self.touchdowns += 1
        for star, many in ((1, self.needs[0]), (2, self.needs[1])):
            if self.touchdowns == many:
                self.earn(star)
        self.goal(self.touchdowns)
        field.loud = 2.2
        self.cheer(None, 1.6)
        if self.part == "last":
            return
        self.tv(None, (("TOUCHDOWN!", 2),))
        self.burst("confetti", (thor.x, 170), 30)
        thor.picture, fast, gone = "thor_cheers", SPEED, 0
        while gone < 0.8:
            gone += self.dt
            fast = max(2, fast - 5 * self.dt)
            field.up += fast * self.dt
            if gone % 0.1 < self.dt:
                self.burst("drops", (thor.x + random.choice((-14, 14)), thor.y), 3)
            yield
        thor.picture = "thor"

    def answers(self):
        """Skyline is good too. They're never far behind, and never far ahead."""
        more = [n for n in (7, 6, 8) if self.theirs + n <= self.score + 3 and self.theirs + n != self.score]
        if more and self.touchdowns:
            self.theirs += more[0]
        if self.part != "dark":
            self.tv(None, (("%d to %d" % (self.score, self.theirs), 2),))

    # ---- the final, one part after the other

    def play(self):
        for i, (part, when) in enumerate(PARTS):
            yield from self.changes(part)
            while True:
                yield from self.drive()
                if i + 1 == len(PARTS) or self.gone >= PARTS[i + 1][1]:
                    break
        yield from self.team_comes()
        self.the_end()

    def changes(self, part):
        """Something is different from now on."""
        self.part, self.first = part, True
        if part in ("tent", "clap"):
            self.many = 2 if part == "tent" else 3
        elif part == "dark":
            self.many = 3
            yield from self.power_goes()
        elif part == "last":
            yield from self.power_comes()

    def power_goes(self):
        """The rain gets into the wires, and the biggest stadium of all goes dark. So everybody holds up a phone."""
        self.sound("breaker")
        self.tv()
        self.asks(LEARN["dark"])
        for dark in (0.8, 0.3, 0.88):
            self.darkness = dark
            yield 0.12
        self.thor.shines = 125
        self.sound("gasp")
        self.run(self.phones_come())
        yield 0.4

    def phones_come(self):
        """One light after the other, until it looks like stars."""
        for step in range(40):
            self.field.dark = step / 39
            yield 0.03

    def power_comes(self):
        """The lights come back just in time. Skyline is a little ahead, and there's one play left."""
        self.sound("breaker")
        for dark in (0.5, 0.85, 0.2, 0):
            self.darkness = dark
            yield 0.1
        self.thor.shines = self.field.dark = 0
        self.clock = None
        more = [n for n in (0, 2, 6, 7, 8, 9, 12, 13, 14, 15) if 0 < self.theirs + n - self.score < 6]
        if more:
            self.theirs += more[0]
        self.field.loud = 3
        self.cheer([])
        self.tv(None, (("LAST PLAY", 2), ("%d to %d" % (self.score, self.theirs), 2)))
        self.asks(LEARN["last"])
        yield 1.1

    # ---- the end

    def team_comes(self):
        """The camera looks up, the rain stops, and everybody runs to him."""
        won = self.score > self.theirs
        thor, field = self.thor, self.field
        self.shows_key()
        for one in self.girls:
            for flag in one.has:
                flag.remove()
            one.remove()
        self.girls, self.thrown = [], []
        self.asks()
        for mate in self.mates:
            mate.shade.remove()
            mate.remove()
        self.mates = []
        self.run(self.looks_up(won))
        self.tv(None, (("STATE", 3), ("CHAMPIONS", 3)) if won else (("%d to %d" % (self.score, self.theirs), 2),))
        self.sound("whistle")
        thor.goes_on = True
        away = 9
        while thor.away < away - 0.1:
            thor.away += (4.4 + (away - thor.away)) * self.dt
            thor.side -= thor.side * min(1, 4 * self.dt)
            yield
        thor.goes_on, thor.side = False, 0
        yield from self.hugs(won)

    def looks_up(self, won):
        """We look up at the whole stadium, and when he has won the sky opens."""
        field = self.field
        far = 58
        while field.low < far - 0.5:
            field.low += (far - field.low) * min(1, 2.6 * self.dt)
            if won:
                self.pours = max(0.001, self.pours - self.dt * 0.8)
                field.storm.alpha = max(0, field.storm.alpha - self.dt * 0.7)
                field.moon.alpha = 1 - field.storm.alpha
            field.roll()
            yield
        while won and field.storm.alpha:
            field.storm.alpha = max(0, field.storm.alpha - self.dt * 0.7)
            field.moon.alpha = 1 - field.storm.alpha
            yield
        if won:
            self.pours = 0

    def hugs(self, won):
        """The whole team, the girl with the signs, and the cup."""
        thor, field = self.thor, self.field
        up = field.up + thor.away
        thor.turned = True
        thor.ball.remove()
        # the girl with the signs only comes out when it's dry
        places = ((-3.6, 0.3), (3.6, 0.3), (-6.7, 0.8), (6.7, 0.8), (-9.8, 0.2), (9.8, 0.2))[1 if won else 0:]
        mates = []
        for i, (side, back) in enumerate(places):
            mate = Player(CHAMPIONS[i])
            mate.goes_to, mate.back = side, back
            mate.side, mate.late = (18 + i) * (1 if side > 0 else -1), i * 0.06
            mates.append(mate)
        hero = self.caller if won else None
        if hero:
            hero.layer, hero.alpha, hero.scale, side = None, 1, 0.5, -16
        self.sound("runners")
        gone = 0
        while gone < 1.5:
            gone += self.dt
            for mate in mates:
                k = clamp((gone - mate.late) / 1.1, 0, 1)
                mate.side += (mate.goes_to - mate.side) * min(1, 5 * self.dt) if k else 0
                if abs(mate.side - mate.goes_to) > 0.3:
                    mate.runs(self.dt)
                else:
                    mate.looks("cheer" if won else "stand")
                mate.stands(field, mate.side, up + mate.back)
            if hero:
                side += (-3.4 - side) * min(1, 4.4 * self.dt)
                hero.x, hero.y = field.spot(side, up + 0.4)
                hero.z = abs(math.sin(gone * 13)) * 4 if side < -3.8 else 0
            yield
        for mate in mates:
            mate.looks("cheer" if won else "stand")
        if won:
            yield from self.cup_goes_up(mates, up)
        else:
            self.tv(None, (("SECOND IN", 2), ("THE STATE", 2)))
            for mate in mates:
                mate.hop(8)
            yield 2.6

    def cup_goes_up(self, mates, up):
        """The best moment of all four years."""
        thor, field = self.thor, self.field
        x, y = field.spot(0, up)
        cup = Actor("final_cup", x, y + 1, scale=0.3, joint="bottom", shadow=False)
        # he holds it over his head, so nobody has it in the face
        thor.picture, top = "thor_cheers", 82 * thor.scale
        self.sound("trophy")
        self.run(self.fireworks())
        self.run(self.confetti())
        field.loud = 9
        self.cheer([])
        for step in range(36):
            k = step / 35
            cup.z, cup.scale = 20 + (top - 20) * k, 0.2 + 0.28 * math.sin(k * math.pi / 2)
            yield
        self.freeze(0.08)
        self.shake(4)
        self.burst("stars", (x, y - 130), 20)
        self.earn(3)
        for beat in range(18):
            # she claps, and everybody else jumps
            self.caller.picture = "signs-apart" if beat % 2 else "signs-clap"
            if beat % 2:
                for i, mate in enumerate([thor] + mates):
                    if (i + beat // 2) % 2:
                        mate.hop(14, 0.34)
                if beat // 2 % 2 == 0:
                    cup.hop(14, 0.34)
            yield 0.2

    def fireworks(self):
        while True:
            x, y = random.choice((random.randint(190, 320), random.randint(480, 590))), random.randint(14, 74)
            self.sound("firework")
            for kind in ("sparks", "stars", "sparks"):
                self.burst(kind, (x, y), 26)
                yield 0.07
            yield random.uniform(0.2, 0.4)

    def confetti(self):
        while True:
            self.burst("confetti", (random.randint(20, 620), random.randint(-10, 50)), 16)
            yield 0.1

    def time_up(self):
        """There's always one more play."""

    def the_end(self):
        """It's over, and it says who won."""
        won = self.score > self.theirs
        self.finish("State champions!" if won else "Second in the state", "It was %d to %d." % (self.score, self.theirs),
                    "You did %d of %d signs together with her." % (self.in_step, self.shown_all) if won
                    else "Skyline had %d point%s more than you." % (self.theirs - self.score, "" if self.theirs - self.score == 1 else "s"))
