"""A practice in the second year. They start far away and run at him, and the ball changes hands on the way. He has to stay in front of
it the whole time, and get her flag once she's right next to him."""
import math
import random
from minigame import Actor, KeyPlate, Line, Words, clamp, shuffled
from field import YARD
from first_game import OURS
from players import FieldGame, Flag
from practice import EDGE, QUICK, Defender, Lawn, Mate, Rope

LEAVES = ["yellow-leaf", "maple-leaf", "curled-leaf", "thin-leaf"]
# how close to his paws a flag has to be, to the side and up the lawn, and how far away she is when she starts to turn away from him
REACH, CLOSE, NEAR = 2, 3, 6.4
# how far away to the side she can be when he stands still and jumps over to her
BESIDE = 2.6
# what the line on top says for the key next to him
ORDERS = {"pull": ("Pull her flag!", "Press Space or click"), "run": ("Get in front of her!", "Use the arrows or the mouse")}
# how far she gets with one turn, and how long it takes
TURN, TURNS = 4.2, 0.36
# how fast she runs past him after that, for every team
PAST = (3, 4, 4.8, 2.6)
# who they are and what's new, how many yards a second they run, how long two of them need to hand the ball over, how long nobody can see
# it after that, and for every time they come how far away they are when they do something with it
TEAMS = (
    ("The C team", "They hand the ball over while they run.", 5.5, 0.95, 0, (
        ((21, "hand"), (13, "hand")),
        ((25, "hand"), (18, "hand"), (11, "hand")),
        ((25, "hand"), (18, "hand"), (11, "hand")))),
    ("The JV team", "Now some of them only act like they give it away.", 5.9, 0.88, 0.45, (
        ((21, "fake"), (13, "hand")),
        ((25, "any"), (18, "any"), (11, "fake")),
        ((0, "snake"),),
        ((25, "any"), (18, "any"), (11, "any")))),
    ("Varsity", "They're faster, and they throw it too.", 6.4, 0.8, 0.6, (
        ((23, "toss"), (12, "any")),
        ((25, "any"), (18, "toss"), (10, "any")),
        ((0, "snake"),),
        ((25, "any"), (18, "toss"), (10, "any")))),
)
LAST = ((33, "hand"), (26, "hand"), (19, "hand"), (12, "fake"))
# where the ones wait who don't play right now
WAITING = ((-19.4, 6.2), (19.6, 6.6), (-23.5, 9), (24, 9.4))
# where everybody stands in the end, next to him and behind him
TOGETHER = ((-4.4, 0.9), (4.4, 0.9), (-9.8, 1.9), (9.8, 1.9), (-10.2, 7.4), (3.3, 7), (10.2, 7.4))


class WhoHasIt(FieldGame):
    """First the C team, then JV, then varsity, and in the end all seven of them at once."""
    title = "Who's got the ball?"
    how = "They run at you and hand the ball over on the way. Stay in front of it, and pull her flag when she's right next to you."
    controls = [("left right", "run left and right"), ("space", "go for her flag"), ("mouse", "go there, click for her flag")]
    arrows_by = "mouse"
    goals = ("Pull 6 flags", "Pull 9 flags", "Pull 13 flags")
    first_star = ("Pull 5 flags", "Pull 4 flags")
    needs = (6, 9, 13)
    # what the first star costs after one lost round and after two
    cheaper = (6, 5, 4)
    scene = "stage_practice"
    sounds_like = "field"
    # the bush in front moves in the wind
    moves = ["leaves", "birds", ("sway", 500, 266, 124, 76)]

    def start(self):
        # after a lost round everything is slower and wider from the start, and the arrow helps him all the way
        self.easy = min(2, self.lost_rounds)
        if self.easy:
            self.needs = (self.cheaper[self.easy],) + tuple(self.needs[1:])
        self.field = Lawn()
        self.evening = Actor("practice_evening", 320, -42, joint="top", layer="floor", shadow=False, alpha=0)
        self.mist = [Actor("practice_mist", 320, y, layer="floor", shadow=False, alpha=0.5) for y in (178, 196)]
        self.rope_line = Line([(520, 121), (548, 127), (584, 130), (622, 129), (664, 122)], "#c9b27c", 1.4, layer="floor")
        self.rope = Rope([(531 + 9.6 * i, 123 + 7 * math.sin((i + 1) / 15 * math.pi)) for i in range(14)])
        self.thor = Defender(self.field)
        self.girls, self.wave, self.busy = [], [], []
        self.has = self.got = self.mesh = self.flight = self.hint = self.there = self.looks_at = self.flag = None
        # where he goes by himself in the end, and the way they run when they come one behind the other
        self.middle = self.snake = None
        self.lesson, self.task, self.waited = [], (), 0
        self.team = self.flags = self.steam = self.cheers = 0
        self.slower = self.easy
        # the key next to him, the arrow over whoever has the ball, how long he hasn't been in front of it, and what went wrong
        self.tip = self.over_her = self.why = self.tried = None
        self.ordered = None
        self.teaches, self.done_with, self.away_for, self.tip_side = False, False, 0, 1
        self.high, self.hides, self.hiding, self.comes, self.pace, self.close_by = 1, False, False, False, 5, False
        self.ball = Actor("football", joint="middle", shadow=False)
        self.ball_shade = Actor("football", joint="middle", shadow=False, layer="floor", tint="#04141c", alpha=0)
        # a bright ring around the ball, because it's small and brown and far away
        self.glow = Line([(12 * math.cos(i * math.pi / 8), 12 * math.sin(i * math.pi / 8)) for i in range(17)], "#fff0a0", 2, alpha=0)
        self.ring = Line([], "#ffd76a", 2, layer="floor", alpha=0)
        self.things = [(Actor("cone", 0, 0), side, up, 0.8) for side in (-13.8, 13.8) for up in (3, 9, 17)]
        self.piles = [[Actor("practice_pile", 0, 0, shadow=False), side, up, 0.78] for side, up in ((-9.6, 1.4), (9.8, 3.4), (-11.2, 6.5))]
        self.lights()
        names = shuffled(OURS)
        self.teams = (names[:3], names[3:], names[1:3] + names[4:], names)
        self.waiting(self.teams[0], at_once=True)
        self.line_up(self.teams[0], 19, first=-1)
        for i in range(30):
            self.update(1 / 60)

    # ---- everything that's there

    def lights(self):
        """What stands around gets its color from the light too."""
        for thing, side, up, big in self.things + self.piles:
            self.field.put(thing, side, up, big)
            thing.tint = self.field.color(up)
        for cloth in self.rope.cloths:
            cloth.tint = self.field.color(6)
        for i, mist in enumerate(self.mist):
            mist.tint = self.field.color(28 - 6 * i)

    def scatters(self, side, up, many):
        """Leaves fly up where somebody runs through them."""
        size = self.field.size(up)
        x, y = self.field.spot(side, up)
        some = []
        for i in range(many):
            leaf = Actor(random.choice(LEAVES), x + random.uniform(-26, 26) * size, y + 1, shadow=False, scale=size * random.uniform(0.6, 1), tint=self.field.color(up))
            some.append([leaf, random.uniform(-120, 120) * size, random.uniform(110, 260) * size, random.uniform(-500, 500)])
        gone = 0
        while gone < 1.1:
            gone += self.dt
            for it in some:
                leaf = it[0]
                leaf.x += it[1] * self.dt
                leaf.z = max(0, leaf.z + it[2] * self.dt)
                it[2] = max(-90 * size, it[2] - 430 * size * self.dt)
                leaf.angle += it[3] * self.dt
                leaf.alpha = clamp((1.1 - gone) * 3, 0, 1)
            yield
        for it in some:
            it[0].remove()

    def runs_through(self, side, up):
        """Whoever gets into a pile of leaves."""
        for pile in self.piles[:]:
            if abs(pile[1] - side) < 1.3 and abs(pile[2] - up) < 0.6:
                self.run(self.scatters(pile[1], pile[2], 9))
                self.sound("sand")
                pile[3] -= 0.27
                if pile[3] < 0.4:
                    pile[0].remove()
                    self.piles.remove(pile)
                else:
                    # the next one has to come from somewhere else first
                    pile[1] += random.choice((-1.7, 1.7))
                    self.field.put(pile[0], pile[1], pile[2], pile[3])

    def deer(self, up, high=30):
        """Somebody else was on the lawn first."""
        size, x, gone = self.field.size(up), -80, 0
        deer = Actor("practice-deer-1", x, self.field.spot(0, up)[1], tint=self.field.color(up), scale=size * 1.25)
        while x < 730:
            gone += self.dt
            x += 430 * self.dt
            deer.x, deer.z = x, abs(math.sin(gone * 4.4)) * high * size
            deer.picture = "practice-deer-%d" % (int(gone * 8) % 4 + 1)
            yield
        deer.remove()

    # ---- who plays and who waits

    def waiting(self, playing, at_once=False):
        """The others stand next to the lawn and watch. Whoever's turn it is runs off to the side first."""
        for girl in self.girls:
            if girl.does == "watches":
                girl.does, girl.to = "leaves", (22 if girl.side > 0 else -22, girl.up)
        for name, spot in zip([n for n in OURS if n not in playing], WAITING):
            girl = Mate(name, *(spot if at_once else (spot[0] * 1.5, spot[1])))
            girl.does, girl.to = "watches", spot
            self.girls.append(girl)

    def line_up(self, names, up, first=0, rows=1):
        """The next ones, far away between the trees. One of them holds the ball up."""
        self.wave, self.got, self.mesh, self.flight, self.busy = [], None, None, None, []
        names = shuffled(names)
        front = names[:4] if rows > 1 else ()
        back = names[len(front):]
        for row, some in enumerate((back, front)):
            apart = 5.6 if len(some) < 4 else 5 if len(some) < 5 else 4.3
            for i, name in enumerate(some):
                side = (i - (len(some) - 1) / 2) * apart + (random.uniform(-0.6, 0.6) if not first else 0)
                girl = Mate(name, side, up - 5 * row + (random.uniform(-0.5, 0.5) if not first else 0))
                girl.lane, girl.row = side, row
                self.wave.append(girl)
        self.girls = self.wave + self.girls
        mine = [g for g in self.wave if not g.row]
        # never right in front of him
        away = [g for g in mine if abs(g.side - self.thor.side) > 3.5]
        self.has = mine[0] if first else random.choice(away or mine)
        self.high, self.hides, self.steam, self.comes, self.snake, self.done_with = 1, False, 0, False, None, False

    def in_a_row(self):
        """One behind the other, and nobody can see which one has the ball. They run around the lawn like a snake."""
        self.snake = random.choice((-1, 1)) * 6, random.uniform(0, 6)
        for i, girl in enumerate(shuffled(self.wave)):
            girl.up = 31 + 1.7 * i
            girl.side = girl.lane = self.winds(girl.up)

    def winds(self, up):
        return self.snake[0] * math.sin(up * 0.3 + self.snake[1])

    def splits(self):
        """Now they run apart, and the ball goes where he isn't."""
        places = [(i - (len(self.wave) - 1) / 2) * (6 if len(self.wave) < 5 else 4.9) for i in range(len(self.wave))]
        places.sort(key=lambda side: abs(side - self.thor.side) if abs(side - self.thor.side) < 10.5 else 0)
        her, self.snake, self.busy, gone = self.has, None, self.wave[:], 0
        others = shuffled(places[:-1])
        ends = [(g, g.side, places[-1] if g is her else others.pop()) for g in self.wave]
        self.sound("whoosh")
        while gone < 0.62 and not self.got:
            gone += self.dt
            k = min(1, gone / 0.62)
            for girl, a, b in ends:
                girl.side = a + (b - a) * (1 - (1 - k) * (1 - k))
            self.hides = k < 0.3
            yield
        for girl, a, b in ends:
            girl.lane = girl.side
        self.busy = []
        self.after(0.35, self.reads_it, her)

    def close(self, girl):
        """How many yards there are between her and him."""
        return girl.far - self.thor.deep

    @property
    def off(self):
        """How far he's away from where the ball comes down the lawn, more than 0 when he has to go right."""
        return self.has.side - self.thor.side

    # ---- what helps him

    @property
    def seen(self):
        """True while everybody can see who has the ball."""
        return bool(self.has and not self.hides and not self.mesh and not self.flight)

    def reach(self):
        """How far to the side he gets a flag, and it's more when he had bad luck before."""
        return REACH + self.slower * 0.3

    def helps(self, dt):
        """The arrow over whoever has the ball, and the key next to him when it's time."""
        her = None if self.done_with or self.got else self.has
        if self.team and not self.easy or not self.seen:
            her = None
        if her is not self.over_her:
            self.over_her = her
            self.point(her)
        if self.teaches:
            return
        far, near = abs(self.off) if self.has else 0, self.close(self.has) if self.has else 99
        self.away_for = self.away_for + dt if far > 2.6 and self.seen else 0
        key, now = None, True
        if self.comes and not self.got and self.thor.free and self.seen and near > -0.6:
            if far < self.reach() + 0.8 and near < NEAR and self.close_by:
                key, now = "space", near < CLOSE + 1
            elif far > self.reach() + 0.8 and self.close_by or far > 2.6 and (not self.team or self.easy or self.away_for > 1):
                key = "right" if self.off > 0 else "left"
        self.hangs(key, now)
        if self.close_by:
            self.orders(key)

    def hangs(self, key=None, now=True):
        """Next to him and not over his head, because that's where they come from."""
        if not self.tip:
            if not key:
                return
            self.tip = KeyPlate(key, "", self.thor, 84, 81)
        if key == "space":
            # on the side where she isn't
            if abs(self.off) > 0.6:
                self.tip_side = -1 if self.off > 0 else 1
        elif key:
            self.tip_side = 1 if key == "right" else -1
        self.tip.aside = 84 * self.tip_side, 81
        self.tip.show(key, "Pull" if key == "space" else "Run", now)

    def shows_key(self, key=None):
        """The same key while everything waits for him."""
        self.hangs(key)
        self.hint = self.tip if key else None
        if key:
            self.tip.key = key

    def tells(self, what, her):
        """Why he didn't get it, bright and over her head, but never over the next ones between the trees."""
        if self.why:
            self.why.remove()
        self.why = why = Words(what, clamp(her.x, 130, 510), clamp(her.y - 92 * her.scale - 8, 84, 112), size=2, color="#ffb09a", plate=True, layer="screen")
        self.after(1.5, why.remove)

    def what_was_wrong(self):
        """He had nobody's flag when she ran past him."""
        if self.tried is None:
            return "Too far away" if abs(self.off) > self.reach() + 1 else "Too late"
        off, near = self.tried
        return "Too early" if near > CLOSE else "Too far away" if off > REACH else "Too late"

    # ---- his hands

    def wants(self):
        """Where he wants to go. With the mouse he goes under it, and when it's on somebody far away he stays in front of her."""
        thor = self.thor
        if self.middle is not None:
            far = self.middle - thor.side
            return clamp(far * 1.2, -1, 1) if abs(far) > 0.4 else 0
        if self.arrows[0]:
            self.there = self.looks_at = None
            return self.arrows[0]
        if self.mouse_moved and self.mouse:
            self.points(self.mouse[0], self.mouse[1])
        if self.looks_at:
            if self.looks_at in self.wave and self.close(self.looks_at) > NEAR:
                self.there += (self.looks_at.side - self.there) * min(1, 2.6 * self.dt)
            else:
                self.looks_at = None
        return 0 if self.there is None else clamp((self.there - thor.side) * 0.9, -0.82, 0.82)

    def points(self, x, y):
        self.looks_at = None
        for girl in self.wave:
            if abs(x - girl.x) < 24 * girl.scale + 5 and girl.y - 92 * girl.scale < y < girl.y + 10:
                self.there, self.looks_at = girl.side, girl
                return
        self.there = clamp((x - 320) / (YARD * self.field.size(self.thor.deep)), -EDGE, EDGE)

    def click(self, x, y, thing):
        self.points(x, y)
        self.does()

    def does(self):
        """He goes for a flag, the way he runs, or for whoever is close when he stands still."""
        thor = self.thor
        if not thor.free or self.middle is not None:
            return
        way = self.arrows[0]
        if not way and self.there is not None and abs(self.there - thor.side) > 1.2:
            way = 1 if self.there > thor.side else -1
        if not way:
            near = [g.side - thor.side for g in self.wave if -1 < self.close(g) < CLOSE + 0.8 and abs(g.side - thor.side) < 2.8]
            if near:
                far = min(near, key=abs)
                way = 0 if abs(far) < 1.3 else 1 if far > 0 else -1
        thor.jumps(way)
        if self.comes and self.has:
            self.tried = abs(self.off), self.close(self.has)
        self.sound("whoosh")

    def grabs(self):
        """Is there a flag where his paws are?"""
        thor = self.thor
        if not thor.grabs or self.got or not self.comes or self.flight:
            return
        paws = thor.side + thor.way * 1.2
        near = [g for g in self.wave if -1 < self.close(g) < CLOSE and abs(g.side - paws) < self.reach()]
        if near:
            girl = self.has if self.has in near else min(near, key=lambda g: abs(g.side - paws))
            self.got = girl
            girl.bare, girl.fast, girl.leans = True, 0, 0
            self.flag = Flag(girl, 1)
            self.flag.goes_to(thor.body if thor.way else thor, thor.way or 1, (40, 13) if thor.way else (21, 44))
            self.freeze(0.09)
            self.shake(3)
            self.sound("flag_off")
            self.burst("sparks", girl, 6)

    # ---- every step

    def update(self, dt):
        thor = self.thor
        thor.moves(dt, self.wants())
        if thor.skids:
            self.burst("dust", (thor.x, thor.y), 2)
        if thor.jumped is not None and thor.way and 0 < thor.jumped - 0.2 <= dt:
            self.burst("dust", (thor.x, thor.y), 5)
        self.runs_through(thor.side, thor.deep)
        self.cheers = max(0, self.cheers - dt)
        her = self.has
        if self.comes and her and not self.busy and not self.close_by and not self.got:
            # when nobody is in front of her she gets faster and faster
            self.steam = clamp(self.steam + (dt / 1.1 if abs(self.off) > 4.8 else -dt / 0.4), 0, 1)
            her.fast = self.pace * (1 + 0.45 * self.steam * (not self.hides))
        if self.team == 3 and self.comes and her and not self.got:
            # the three in the back stay next to each other
            for girl in self.wave:
                if not girl.row and girl is not her and girl not in self.busy:
                    girl.up = max(girl.up, her.up - 1.5)
        for girl in self.girls[:]:
            self.moves_girl(girl, dt)
        self.rope.moves(dt)
        i = self.rope.turn
        if i < 2:
            mist = self.mist[i]
            mist.x = 320 + 15 * math.sin(self.time * (0.21 + 0.13 * i) + i * 2)
            mist.alpha = 0.42 + 0.12 * math.sin(self.time * 0.5 + i * 3)
        self.grabs()
        if self.flag:
            self.flag.hangs(dt, 0)
        self.puts_ball(dt)
        self.helps(dt)
        if self.ring.alpha > 0:
            self.ring.alpha = max(0, self.ring.alpha - dt * 2.6)
            wide = 30 + 30 * (1 - self.ring.alpha)
            self.ring.points = [(thor.x + wide * math.cos(i * math.pi / 8), thor.y - 2 + wide * 0.3 * math.sin(i * math.pi / 8)) for i in range(17)]

    def moves_girl(self, girl, dt):
        """One step of one of them."""
        does = girl.does
        if girl.there and does != "leaves":
            return self.stands(girl, does, dt)
        if girl is self.got and not self.thor.free:
            # he lies right in front of her feet, and she never stands on him
            girl.up += (self.thor.deep + 0.5 - girl.far) * min(1, 18 * dt)
        side, up = girl.side, girl.up + girl.ahead
        if does == "comes":
            girl.up -= girl.fast * dt
            if girl.up < -4:
                return self.is_gone(girl)
            if self.snake and girl in self.wave:
                girl.side += (self.winds(girl.up) - girl.side) * min(1, 14 * dt)
            elif girl not in self.busy:
                if girl.n % 4 == self.rope.turn:
                    self.makes_room(girl, 4 * dt)
                if girl.side != girl.lane:
                    girl.side += clamp(girl.lane - girl.side, -7 * dt, 7 * dt)
            if abs(girl.side) > 7 and girl.up < 9:
                self.runs_through(girl.side, girl.up)
        elif girl.to:
            there = girl.goes(dt, 9 if does == "party" else 7)
            if there and does == "leaves":
                return self.is_gone(girl)
            girl.there = there and girl.shown == 1
        moved = abs(girl.side - side) + abs(girl.up + girl.ahead - up)
        if moved > 0.6 * dt:
            girl.runs(dt, clamp(moved / dt / 7, 0.7, 1.4))
        else:
            girl.looks("cheer" if self.high > 0.5 and girl is self.has else "stand")
        girl.placed(self.field, dt)

    def is_gone(self, girl):
        girl.remove()
        self.girls.remove(girl)
        if girl in self.wave:
            self.wave.remove(girl)

    def stands(self, girl, does, dt):
        """Whoever watches looks at the ball, and in the end all of them jump."""
        glad = does == "party" or self.cheers > 0
        girl.looks("cheer" if glad else "stand", not glad and self.ball.x < girl.x)
        if random.random() < (2.4 if glad else 0.4) * dt and girl is not self.has:
            girl.hop(random.randint(8, 18) if glad else random.randint(4, 9), 0.3)

    def makes_room(self, girl, dt):
        """They don't run into each other, and whoever doesn't have the ball runs around him."""
        if girl is self.has:
            return
        side = girl.side
        for other in self.wave:
            if other is not girl and other.row == girl.row and abs(other.side - side) < 3.3:
                girl.lane = clamp(girl.lane + (6 if side >= other.side else -6) * dt, -EDGE + 0.5, EDGE - 0.5)
        far = side - self.thor.side
        if abs(far) < 3.9 and -1 < self.close(girl) < 7:
            way = 1 if far >= 0 else -1
            if abs(self.thor.side + way * 4) > EDGE:
                way = -way
            girl.lane = self.thor.side + way * 4.6
            girl.side += way * 5 * dt

    def hands(self, girl):
        """Where she holds the ball: at her belly, or up over her head."""
        size = girl.scale
        return girl.x - 21 * self.high * size, girl.y + 0.4, girl.z + (28 + 33 * self.high) * size, max(0.85, size * 1.25)

    def puts_ball(self, dt):
        """It's in somebody's hands, between two of them, or in the air."""
        ball, shade, glow = self.ball, self.ball_shade, self.glow
        shade.alpha = 0
        if self.flight:
            one, other, gone = self.flight
            a, b = self.hands(one), self.hands(other)
            k = clamp(gone, 0, 1)
            ball.x, ball.y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
            ball.scale = a[3] + (b[3] - a[3]) * k + 0.25 * math.sin(k * math.pi)
            ball.z = a[2] + (b[2] - a[2]) * k + 105 * ball.scale * math.sin(k * math.pi)
            ball.angle, ball.alpha = 20 + 720 * k * (1 if b[0] > a[0] else -1), 1
            shade.x, shade.y, shade.scale, shade.alpha = ball.x, ball.y + 1, ball.scale * 0.8, 0.45
        elif self.has:
            x, y, z, size = self.hands(self.has)
            if self.mesh:
                one, other, k = self.mesh
                a, b = self.hands(one), self.hands(other)
                x, y, z, size = a[0] + (b[0] - a[0]) * k, max(a[1], b[1]) + 0.3, a[2] + (b[2] - a[2]) * k, a[3] * 1.25
            ball.x, ball.y, ball.z, ball.scale = x, y, z, size
            ball.angle = 24 - 50 * self.high
            hidden = self.hides and not self.mesh
            ball.alpha = clamp(ball.alpha + (-9 if hidden else 12) * dt, 0, self.has.alpha)
        else:
            ball.alpha = 0
        glow.x, glow.y, glow.scale = ball.x, ball.y - ball.z, ball.scale * 1.1
        glow.alpha = 0 if self.done_with else ball.alpha * 0.9

    # ---- what they do with the ball

    def trade(self, what, seconds, hides):
        """Somebody comes across, and then she has the ball or she doesn't."""
        one = self.has
        if what == "any":
            what = random.choice(("hand", "fake"))
        others = [g for g in self.wave if g is not one and g.row == one.row and abs(g.far - one.far) < 6]
        if not others:
            return
        if what == "toss":
            return (yield from self.toss(max(others, key=lambda g: abs(g.side - one.side) + random.random() * 4), 0.85))
        # she comes from one side and runs on to the other one, and the ball always goes somewhere else than where he is
        ways = []
        for other in others:
            way = 1 if one.side > other.side else -1
            ends = (one.side + way * random.uniform(4.5, 6.5), other.side - way * 1.5)
            goes = ends[0] if what == "hand" else ends[1]
            if abs(ends[0]) < EDGE - 0.5:
                ways.append((abs(goes - self.thor.side) - 0.6 * max(0, abs(other.side - one.side) - 6), random.random(), other, ends))
        if ways:
            _, _, other, ends = max(ways)
        else:
            other = min(others, key=lambda g: abs(g.side - one.side))
            ends = one.side, other.side
        yield from self.crosses(one, other, clamp(ends[0], -EDGE, EDGE), clamp(ends[1], -EDGE, EDGE), what == "fake", seconds)
        if hides:
            self.after(hides, self.shows_again, self.has)

    def crosses(self, one, other, over, back, fake, seconds):
        """The one with the ball and another one run past each other. She gives her the ball, or she only acts like it."""
        a, b, gone = one.side, other.side, 0
        self.busy = [one, other]
        level = one.up - other.up
        while gone < seconds and not self.got:
            gone += self.dt
            k = min(1, gone / seconds)
            # where they meet, about in the middle of the time
            far = k * k * (3 - 2 * k)
            one.side, other.side = a + (back - a) * far, b + (over - b) * far
            other.up += (one.up - level * (1 - far) - other.up) * min(1, self.dt * 8)
            one.ahead, other.ahead = 0.7 * math.sin(k * math.pi), -0.7 * math.sin(k * math.pi)
            meet = clamp((k - 0.3) / 0.26, 0, 1)
            if fake:
                self.mesh = (one, other, 0.55 * math.sin(meet * math.pi)) if 0 < meet < 1 else None
            else:
                self.mesh = (one, other, meet) if 0 < meet < 1 else None
                if meet >= 1:
                    self.has = other
            if k > 0.56 and self.hiding:
                self.hides = True
            yield
        one.lane, other.lane = one.side, other.side
        one.ahead = other.ahead = 0
        self.mesh, self.busy = None, []
        her = self.has
        yield 0.05
        self.after(0.45, self.reads_it, her)

    def shows_again(self, her):
        if self.has is her:
            self.hides = False

    def reads_it(self, her):
        """He's in front of the right one, so the ring lights up."""
        if self.has is her and not self.got and self.comes and abs(self.off) < 3.2:
            self.ring.alpha = 1

    def toss(self, other, seconds):
        """The ball flies over to somebody else."""
        one, gone = self.has, 0
        self.busy = [one]
        self.hides = False
        other.lane = other.side
        while gone < seconds and not self.got:
            gone += self.dt
            self.flight = (one, other, gone / seconds)
            other.up += (one.up - other.up) * min(1, self.dt * 3)
            yield
        self.flight, self.busy, self.has = None, [], other
        one.lane = one.side
        self.sound("catch")
        self.after(0.6, self.reads_it, other)

    def turns(self, her, times, slow):
        """She's right in front of him now. She turns away from him, and a moment later she turns again."""
        self.busy = [her]
        way = 0
        for turn in range(times):
            off = self.thor.side - her.side
            if turn and random.random() < 0.65:
                way = -way
            elif abs(self.thor.rush) > 4:
                way = -1 if self.thor.rush > 0 else 1
            else:
                way = -1 if off > 0.4 else 1 if off < -0.4 else random.choice((-1, 1))
            if abs(her.side + way * TURN) > EDGE:
                way = -way
            wide = TURN * ((0.7, 0.9, 1, 0.9)[self.team] - 0.1 * self.slower)
            # she leans the other way first, and then she's gone
            her.leans = -way * 11
            yield from self.steps_on(0.19 * slow)
            start, gone = her.side, 0
            her.leans = way * 15
            self.sound("sand")
            self.burst("dust", her, 4)
            while gone < TURNS * slow and not self.got:
                gone += self.dt
                k = min(1, gone / (TURNS * slow))
                her.side = start + way * wide * (1 - (1 - k) * (1 - k))
                yield
            her.leans = 0
            yield from self.steps_on(0.13 * slow)
        her.lane = her.side
        self.busy = []

    def steps_on(self, seconds):
        while seconds > 0 and not self.got:
            seconds -= self.dt
            yield

    # ---- the practice

    def play(self):
        yield from self.first_time()
        for n, (name, about, pace, takes, hides, plays) in enumerate(TEAMS):
            self.team, self.hiding = n, hides > 0
            if n:
                self.waiting(self.teams[n])
            self.banner(name, about, 1.9)
            for i, moves in enumerate(plays):
                self.line_up(self.teams[n], 31)
                if moves[0][1] == "snake":
                    self.in_a_row()
                if n == 1 and i == 3:
                    self.after(1.2, self.deer, 9)
                yield from self.comes_down(moves, pace * (1 - 0.08 * self.slower), takes, hides)
                yield from self.comes_by(1 if not n or self.slower > 1 else 2, (1.2, 1.05, 0.96)[n] + 0.13 * self.slower)
        yield from self.last_one()

    def comes_down(self, moves, pace, takes, hides, shows=0.5):
        """They run at him, and on the way the ball goes from one to the next."""
        self.asks("Stay in front of the ball!", *(() if self.team else ("Use the arrows or the mouse",)))
        self.pace, self.comes, self.tried = pace, True, None
        for girl in self.wave:
            girl.does, girl.fast = "comes", pace
        self.run(self.takes_it_down(shows))
        for far, what in moves:
            if what == "snake":
                self.hides = True
                self.asks("Stay in front of the line!", "You see the ball when they run apart")
                yield self.until(lambda: self.got or min([self.close(g) for g in self.wave]) < 10.5)
                self.asks("Now look for the ball!")
                yield from self.splits()
                break
            yield self.until(lambda: self.got or self.close(self.has) < far)
            if self.got:
                return
            yield from self.trade(what, takes, hides)
        yield self.until(lambda: self.got or self.close(self.has) < NEAR)

    def takes_it_down(self, seconds):
        yield seconds
        for step in range(9):
            self.high *= 0.6
            yield
        self.high = 0

    def comes_by(self, times, slow, worth=1):
        """The end of it: she's close, she turns away, and either he has her flag or she's past him."""
        her = self.has
        self.close_by, self.hides, self.ordered = True, False, None
        if not self.got:
            if abs(self.off) < 6:
                her.fast = (2.9 + 2.2 * self.steam) / slow
                yield from self.turns(her, times, slow)
            # after that she runs past him, but never so fast that nobody could see it and press a key in time
            her.fast = max(1.9, PAST[self.team] - 0.6 * self.slower)
            yield self.until(lambda: self.got or self.close(her) < -1)
        yield from self.decides(worth)

    def decides(self, worth):
        """Everybody sees now who had the ball."""
        her, got = self.has, self.got
        self.comes, self.close_by, self.high, self.done_with = False, False, 1, True
        for girl in self.wave:
            girl.does, girl.leans = "comes", 0
            if girl is not got:
                girl.fast = 8.5
        if got is her:
            self.flags += worth
            self.slower, self.thor.tired = max(0, self.slower - 1), 0
            self.good((her.x, her.y - 92 * her.scale), 10, "Got it!" if worth == 1 else "Two flags!")
            # flags are what counts here, so there's no x2 next to them
            self.streak = 0
            self.thor.glad = 0.8
            self.cheers = 1.1
            self.run(self.hangs_up(worth))
            for star, needs in enumerate(self.needs):
                if self.flags >= needs:
                    self.earn(star + 1)
        else:
            # it only gets easier for somebody who was there, and with two stars he doesn't need that any more
            if abs(self.off) < 5 and self.thor.tired < 0.9 and (self.easy or self.flags < self.needs[1]):
                self.slower = min(2, self.slower + 1)
            self.bad(got or her)
            if got:
                got.say("I don't have it.", 1)
            else:
                self.tells(self.what_was_wrong(), her)
            if got:
                her.fast = 4
        # there are 14 flags altogether
        self.goal(self.flags, ([n for n in self.needs if n > self.flags] or [14])[0])
        self.asks("Get ready for the next ones!" if self.team < 3 else "What a run!")
        yield 0.75
        if got:
            got.fast = 7

    def hangs_up(self, worth):
        """The flag goes over the rope, where everybody can see it."""
        flag = self.flag
        yield 0.55
        cloth = flag.cloth
        for i in range(worth):
            x, y = self.rope.spot(len(self.rope.cloths))
            flies = Actor(cloth.picture, cloth.x, cloth.y - cloth.z, joint=(26, 22), shadow=False, layer="air", scale=cloth.scale)
            ax, ay, big, gone = flies.x, flies.y, flies.scale, 0
            if not i:
                flag.remove()
                self.flag = None
            while gone < 0.42:
                gone += self.dt
                k = min(1, gone / 0.42)
                flies.x, flies.y = ax + (x - ax) * k, ay + (y - ay) * k - 46 * math.sin(k * math.pi)
                flies.scale, flies.picture = big + (0.62 - big) * k, "flag%d" % (42 + int(k * 40) % 20)
                yield
            flies.remove()
            self.rope.hangs(self.field.color(6))
            self.sound("pop")

    def first_time(self):
        """The first one shows how it goes. They wait for him, so nothing can go wrong."""
        self.teaches = True
        self.asks("Get in front of the ball!", "Use the arrows or the mouse")
        yield from self.stands_there(1.7, 9)
        self.sound("whistle")
        self.asks("Stay in front of the ball!", "Use the arrows or the mouse")
        self.pace, self.comes = 4.6, True
        for girl in self.wave:
            girl.does, girl.fast = "comes", 4.6
        self.run(self.takes_it_down(0.2))
        yield self.until(lambda: self.close(self.has) < 13)
        yield from self.trade("hand", 1.15, 0)
        for girl in self.wave:
            girl.fast = 1.1
        self.pace = 1.1
        yield from self.stands_there(2.2, 6)
        self.pace = 4.6
        for girl in self.wave:
            girl.fast = 4.6
        yield self.until(lambda: self.got or self.close(self.has) < NEAR)
        her = self.has
        self.close_by = True
        if not self.got:
            her.fast = 2.4
            yield from self.turns(her, 1, 1.25)
            while not self.got and self.close(her) >= 1.7:
                self.leads(BESIDE)
                yield
        if not self.got:
            her.fast = 0
            self.busy = [her]
            gone, near = 0, False
            while not self.got and gone < 12:
                gone += self.dt
                # when he can get it he can still be a bit further away, so the key doesn't jump back and forth
                near = abs(self.off) < BESIDE + 0.2 * near
                if near:
                    self.shows_key("space")
                    self.orders("space")
                else:
                    self.leads(0)
                yield
            self.shows_key()
            self.teaches = False
            self.busy = []
            her.fast = 8.4
            yield self.until(lambda: self.got or self.close(her) < -1)
        self.teaches = False
        yield from self.decides(1)

    def leads(self, near):
        """Shows him the way to her, while he's further away than that."""
        key = None if abs(self.off) <= near else "right" if self.off > 0 else "left"
        self.shows_key(key)
        self.orders(key)

    def orders(self, key):
        """The line on top says the same as the key next to him."""
        what = "pull" if key == "space" else "run" if key else None
        if what and what != self.ordered:
            self.ordered = what
            self.asks(*ORDERS[what])

    def stands_there(self, near, seconds):
        """Waits until he's in front of the ball, and shows him the key."""
        while seconds > 0 and abs(self.off) > near:
            seconds -= self.dt
            if self.comes and self.close(self.has) < NEAR:
                # close enough, so they stop until he's there
                self.pace = 0
                for girl in self.wave:
                    girl.fast = 0
            self.shows_key("right" if self.off > 0 else "left")
            yield
        self.shows_key()

    def demo(self):
        """Presses whatever key is shown."""
        while True:
            yield self.until(lambda: self.hint)
            if self.hint.key == "space":
                yield 0.4
                yield self.tap("space")
                yield 1.6
                return
            yield self.hold(self.hint.key, clamp(abs(self.off) / QUICK - 0.05, 0.08, 0.5))
            yield 0.05

    # ---- the last one

    def sun_goes_down(self, seconds):
        gone = 0
        while gone < seconds:
            gone += self.dt
            self.evening.alpha = self.field.late = min(1, gone / seconds)
            self.lights()
            yield

    def last_one(self):
        """All seven of them at once, and the sun is almost gone. When she gets past him they do it once more."""
        self.team = 3
        self.waiting(OURS)
        self.run(self.sun_goes_down(3))
        self.banner("The last one", "All seven come at once, and this one counts as two flags.", 2.6)
        self.sound("whistle")
        self.asks("Here come all seven of them!")
        yield from self.all_seven(40, LAST, 1.2)
        if self.got is not self.has:
            self.banner("One more time!", "It's almost dark.", 1.5)
            self.sound("whistle")
            yield from self.all_seven(31, LAST[2:], 0.1)
        yield from self.everybody()

    def all_seven(self, up, moves, waits):
        """Four run in front, and one of the three behind them has the ball."""
        self.line_up(OURS, up, rows=2)
        yield waits
        self.run(self.front_row())
        yield from self.comes_down(moves, 6, 0.9, 0.4, 0.2)
        self.close_by, self.hides, self.ordered = True, False, None
        her = self.has
        if not self.got:
            # one turn, and then she throws it to somebody on the other side
            for girl in self.wave:
                if not girl.row:
                    girl.fast = 2.6
            her.fast = 3
            yield from self.turns(her, 1, 1)
            mates = [g for g in self.wave if g is not her and not g.row]
            if mates and not self.got:
                other = max(mates, key=lambda g: abs(g.side - her.side))
                other.up = max(other.up, her.up, self.thor.deep + 5)
                way = 1 if other.side > her.side else -1
                if abs(her.side + way * 6.5) > EDGE - 1:
                    way = -way
                other.lane = her.side + way * 6.5
                other.say("Here!", 0.8)
                self.asks("She throws it! Follow the ball!")
                yield from self.steps_on(0.3)
                self.slow(1.6, None, 0.5)
                for girl in (her, other):
                    girl.fast = 1.2
                yield from self.toss(other, 0.85)
        yield from self.comes_by(1, 1.35, 2)

    def front_row(self):
        """The four in front only run past him, and that's a lot of feet."""
        heard = False
        while self.comes and not self.close_by:
            for girl in self.wave:
                if girl.row and self.close(girl) < 17:
                    girl.fast = 9
                    if not heard:
                        heard = True
                        self.sound("runners")
            yield

    def everybody(self):
        """They all come back to him, and the flags fly."""
        her, won = self.has, self.got is self.has
        self.asks("You stopped all seven of them!" if won else "She got past you, and that was close.")
        self.middle = clamp(self.thor.side, -1.4, 1.4)
        self.wave, spots = [], list(TOGETHER)
        # whoever had the ball stands next to him
        spots = [spots.pop(0 if her.side < self.thor.side else 1)] + shuffled(spots)
        here = [her] + [g for g in self.girls if g is not her and g.does == "comes"]
        for name in shuffled(OURS):
            if name not in [g.name for g in here]:
                way = random.choice((-1, 1))
                girl = Mate(name, 0, 0)
                here.append(girl)
                self.girls.append(girl)
        for girl, (side, up) in zip(here, spots):
            if girl.alpha == 0:
                girl.side, girl.up = 19 if side > 0 else -19, up
            girl.does, girl.to, girl.leans, girl.there = "party", (self.middle + side, up), 0, False
            girl.shown = girl.alpha = 1
        self.sound("whistle")
        self.run(self.is_glad())
        yield 0.7
        self.cheer(None, 3)
        self.run(self.deer(15, 34))
        for girl in here:
            self.run(self.throws_up(girl))
            yield 0.09
        for side, up in ((-6, 3), (6, 3), (0, 9)):
            self.run(self.scatters(side, up, 8))
        yield 2.6
        flags = "You pulled %d flag%s." % (self.flags, "" if self.flags == 1 else "s")
        self.finish("Practice is over", flags, "All seven came at once, and you still got the last one." if won else "The last one got past you, but only just.")

    def is_glad(self):
        while True:
            if abs(self.middle - self.thor.side) < 0.5:
                self.thor.glad = 1
            yield

    def throws_up(self, girl):
        """Her two flags fly up in the air, turn around and come down slowly."""
        yield random.uniform(0.1, 0.5)
        size, some = girl.scale, []
        if girl.bare:
            return
        girl.bare = True
        for way in (-1, 1):
            cloth = Actor("flag52", girl.x + 14 * way * size, girl.y + 0.5, joint=(26, 22), shadow=False, scale=size * 1.15, z=30 * size, tint=girl.tint)
            some.append([cloth, random.uniform(10, 46) * way, random.uniform(240, 330) * size, random.randint(0, 20), random.uniform(12, 20)])
        self.sound("cloth")
        gone = 0
        while gone < 3.4:
            gone += self.dt
            for it in some:
                cloth = it[0]
                if cloth.z <= 0:
                    continue
                cloth.x += it[1] * self.dt
                cloth.z = max(0, cloth.z + it[2] * self.dt)
                it[2] = max(-70, it[2] - 330 * size * self.dt)
                turn = int(it[3] + gone * it[4]) % 21 if cloth.z > 0 else 16
                cloth.picture = "flag%d" % ((int(gone * 9 + it[3]) % 5) * 21 + turn)
            yield
