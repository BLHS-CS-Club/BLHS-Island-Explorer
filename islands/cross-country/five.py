"""Five Count. The trail goes around a hill in the woods like the thread on a screw, and Thor runs from one of his team to the next, because a high five makes somebody fast again."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, clamp, pictures, shuffled

FEET = (290, 206, 122)                                 # where the feet are on the three ledges, from the bottom up
LEDGE, BEHIND = 700, 200                               # how long a ledge is, and how far it is around the back of the hill
ROUND = LEDGE + BEHIND
FINISH = 566                                           # on the right end of the top one
GOAL = 2 * ROUND + FINISH + 30
FAST, LEAP, REACH = 380, 0.34, 28                      # how fast Thor is, how long he needs to the next ledge, and how close a high five is
RUNS, TIRED, SPRINT, LONG = 92, 52, 156, 2.0           # how fast ours are, how fast when they're tired, after a high five, and for how long
THEIRS = (96, 104)                                     # how fast the others are in the first two races
POSTS = (64, 192, 320, 448, 552)                       # where the lanterns stand on every ledge
LIGHT, DARK, HIS = 100, 34, 90                         # the last race: how fast he is when the next lantern is on, when it isn't, and how fast theirs is
EASIER, NIGHT = 2, 5                                   # and how much slower theirs get for every round he lost, in the light and in the dark
START = 25                                             # how much further back theirs start for every lost round
LONGER = 0.4                                           # a high five lasts that much longer until he has won a race
FRESH = 0.5                                            # with more breath than that a high five is only a clap, so nobody wins by running into everybody
PANTS, AIR = 8, 1.8                                    # that many hops and leaps within two seconds, and he has to stand still for so long, a bit longer every time
HARDER = 2                                             # and theirs try harder in the next race when he has won one
STANDS, EATS = 3.4, 3.0                                # how many seconds the cow stands in the way, and how long she eats after that before she comes again
WET = ("#dff2dc", "#f0bfa0", "#9aa8ee")                 # the light on the water
SUN = ("#fff0a8", "#ffb867", "#9db0ff")                # and on the air between the trees
NAMES = (("Race 1", "The JV boys. The lower number wins"), ("Race 2", "All the girls"), ("Race 3", "The varsity boys"))
PLACES = ("five_green", "five_copper", "five_night")

BOYS, REDS = ["jv_%d" % n for n in range(1, 8)], ["jvr_%d" % n for n in range(1, 8)]
GIRLS, GOLDS = ["girl_%d" % n for n in range(1, 8)], ["gold_%d" % n for n in range(1, 8)]
TOP, PURPLES = ["top_1", "top_2", "top_3", "top_4", "number_5"], ["pur_1", "pur_2", "pur_3", "pur_4", "his_5"]
LOOKS = [""] + ["_%d" % n for n in range(1, 9)] + ["_front"]
pictures("five_runners.png", 64, 72, [who + look for who in BOYS + REDS + GIRLS + GOLDS + TOP + PURPLES for look in LOOKS], whole=True)
pictures("five_beams.png", 688, 384, "five_beams", whole=True)
pictures("five_glow.png", 160, 160, "five_glow", whole=True)
STEPS = {who: ["%s_%d" % (who, n) for n in range(1, 9)] for who in BOYS + REDS + GIRLS + GOLDS + TOP + PURPLES}
TEAMS = ((BOYS, REDS), (GIRLS, GOLDS))
SAYS = {"five_cooler": "My ice!", "five_dog": "Woof!", "five_chair": "Hey!", "five_jug": "Splash!", "five_stroller": "Shh!"}
THINGS = (((0, 128, "five_cooler"), (1, 250, "five_dog"), (2, 330, "five_chair")),
          ((0, 330, "five_chair"), (2, 200, "five_jug")),
          ((0, 380, "five_cooler"), (1, 130, "five_chair"), (2, 130, "five_stroller")))


class Kid(Actor):
    """Somebody who runs up the hill. far is how much of the trail is behind her, in pixels."""

    def __init__(self, who, far=0, lane=0, breath=1, **more):
        Actor.__init__(self, who, -200, 0, who=who, far=far, lane=lane, breath=breath, ran=random.uniform(0, 140), fast=0, slapped=-9, mark=None, tag=None, stuck=0, over_her=0, step=-1, bent=False, **more)
        self.put()

    def put(self):
        self.ledge = min(2, max(0, int(self.far // ROUND)))
        self.x, self.y = self.far - self.ledge * ROUND - 30, FEET[self.ledge] + self.lane

    def legs(self, much):
        """Eight pictures are two steps, and those take her 144 pixels."""
        self.ran += abs(much)
        step = int(self.ran / 18) % 8
        if step != self.step:
            self.step = step
            self.picture = STEPS[self.who][step]

    def goes(self):
        for one in (self.mark, self.tag):
            if one:
                one.remove()
        self.remove()


class Five(Game):
    title = "Five Count"
    how = "When one of your team gets slow, run into them for a high five. Everybody's place gets added up, so the lower number wins."
    controls = [("arrows", "run, and leap to the next ledge"), ("space", "hop"), ("mouse", "run there, and a click hops")]
    arrows_by = "mouse"
    goals = ("Win one of the three races", "Win two of them", "Win all three")
    scene = "five_green"
    bounds = (0, 40, 640, 300)
    moves = []
    sounds_like = "field"
    school = "In 2025 a race for The Shoe ended 27 to 28."

    # ---- the hill

    def start(self):
        self.wins, self.lost_ones, self.heat, self.going = 0, 0, 0, False
        self.ours, self.rivals, self.came, self.things, self.lamps, self.friends = [], [], [], [], [], []
        self.boy = self.cow = None
        self.ranked, self.told, self.windy, self.steady = 0, "", 0, 0
        self.rung, self.scores = 0, []                 # how often the bell rang, and how every race went
        self.ahead = 1
        self.chain, self.last_slap, self.best_chain, self.claps = 0, -9, 0, 0
        self.fell, self.vx, self.ledge, self.leap, self.wants, self.chases, self.blows = 0, 0, 0, None, None, False, None
        self.jumpy, self.panted = [], 0                # when he wanted to hop or leap in the last two seconds
        self.water = Actor("five_water_1", 492, 342, layer="floor", shadow=False, tint=WET[0])
        self.beams = [Actor("five_beams", 320, 342, layer="floor", shadow=False, tint=SUN[0], alpha=0.3), Actor("five_beams", 320, 342, layer="air", shadow=False, tint=SUN[0], alpha=0.12)]
        self.eyes = []
        Actor("five_finish", FINISH, FEET[2] - 13, shadow=False)
        self.near = [Actor("five_trunk_l", 4, 330, layer="air", shadow=False), Actor("five_trunk_r", 640, 330, layer="air", shadow=False)]
        # grandma is in the second picture, and she sits where nobody runs by while she talks
        self.heads = [Actor("five_heads_%d" % n, 66 + 127 * i, 327, layer="air", shadow=False, base=327, beat=i * 1.3) for i, n in enumerate((1, 4, 3, 2, 5))]
        self.leaves = [Actor("yellow-leaf", random.randint(0, 640), random.randint(0, 300), layer="air", shadow=False, scale=0.7, wind=0, falls=10, slow=0.6 + 0.12 * i) for i in range(6)]
        self.sums = [Words("", x, 51, size=2, color=color, plate=True, layer="screen") for x, color in ((262, "#8ff0e4"), (378, "#ffb3a6"))]
        self.thor = Actor("thor", 236, FEET[0] + 8)
        self.warm, self.aims, self.good_rings, self.cow_line, self.leapt, self.same_since = False, None, 0, 0, 0, 0
        self.key = KeyPlate("space", "Call the cow", self.thor)
        self.key.show()
        self.line_up()
        self.finale, self.row_till = False, 0
        self.behind, self.adds_up = [], False
        self.callout = Actor(None, 0, 0, shadow=False)
        self.row = Words("", 0, 0, size=2, color="#fff3b8", plate=True, alpha=0)
        self.flies = [Actor("yellow-butterfly", 150 + 230 * i, 90 + 60 * i, layer="air", shadow=False, scale=0.8, by=(150 + 230 * i, 84 + 62 * i)) for i in range(2)]
        self.run(self.scenery())

    def scenery(self):
        """What moves by itself: the water, the heads of whoever watches, the leaves."""
        turn = 0
        while True:
            turn += 1
            for leaf in self.leaves:
                leaf.x -= (34 + 60 * leaf.slow + leaf.wind) * self.dt
                leaf.y += leaf.falls * self.dt
                if leaf.x < -30 or leaf.y > 312:
                    leaf.x, leaf.y = random.randint(650, 760), random.randint(0, 260)
            if turn % 4:
                yield
                continue
            self.water.picture = "five_water_%d" % (1 + int(self.time * 8) % 4)
            for i, beam in enumerate(self.beams):
                beam.alpha = (0.3, 0.12)[i] * (0.8 + 0.35 * math.sin(self.time * (0.5 + 0.3 * i) + i)) * (0.45 if self.heat == 2 else 1)
                beam.x = 320 + 7 * math.sin(self.time * 0.23 + i)
            for i, one in enumerate(self.flies):
                t = self.time * 0.7 + 4 * i
                one.x, one.y = one.by[0] + 70 * math.sin(t) + 22 * math.sin(2.7 * t), one.by[1] + 20 * math.sin(1.7 * t)
                one.picture = "yellow-butterfly" if (self.time * 7 + i) % 2 < 1.2 else "yellow-butterfly-shut"
            if self.cow and abs(self.cow.goes) < 6 and not self.cow.leap and self.cow.stays <= 0:
                self.cow.picture = "five_cow_3" if self.time % 1.3 < 0.4 else "five_cow"      # she never stops chewing
            for one in self.eyes:                      # somebody lives in the dark between the trees
                one.alpha = 1 if (self.time + one.blink) % 4.6 > 0.18 and (self.time + one.blink * 3) % 11 > 3 else 0
            for one in self.heads:
                one.y = int(one.base - abs(math.sin(self.time * 2.4 + one.beat)) * 5)
            for leaf in self.leaves:
                leaf.falls = 16 * leaf.slow + 26 * math.sin(leaf.x * 0.02 + leaf.slow * 9)
                leaf.angle -= 6 * leaf.slow
            for lamp in self.lamps:
                if lamp.burns:
                    lamp.glow.alpha = 0.7 + 0.12 * math.sin(self.time * 9 + lamp.x)
            yield

    def line_up(self):
        """Seven of his team and seven of the other one come up from the left. Whoever is tired first already sits near Thor."""
        for one in self.ours + self.rivals + self.things:
            one.goes() if one in self.ours or one in self.rivals else one.remove()
        self.came = []
        boys, others = TEAMS[self.heat]
        self.ours = [Kid(who, 176 - 58 * i + random.randint(-6, 6), random.randint(-5, 0), base=RUNS + 4 * (3 - i) + random.uniform(-3, 3), tires=random.uniform(3.6, 6), breath=random.uniform(0.3, 1), team=0)
                     for i, who in enumerate(shuffled(boys))]
        self.rivals = [Kid(who, 200 - 58 * i - START * self.lost_rounds + random.randint(-6, 6), random.randint(-5, 0), base=THEIRS[self.heat] + 4 * (3 - i) + random.uniform(-2, 2), team=1) for i, who in enumerate(shuffled(others))]
        for one in self.ours:
            one.mark = Words("", 0, 0, color="#8ff0e4", plate=True)
        self.first = self.ours[0]
        if self.heat == 0:                             # the first one shows how it works
            self.first.far, self.first.breath = 430, 0
        self.furnish()
        self.sums[1].color = ("#ffb3a6", "#ffe08a")[self.heat]
        for one in self.ours + self.rivals:
            one.put()
        self.rank()

    def furnish(self):
        self.things = [Actor(kind, x, FEET[ledge] + 9, shadow=False, ledge=ledge, hit=-9, kind=kind) for ledge, x, kind in THINGS[self.heat]]

    # ---- the three races

    def play(self):
        yield from self.race("Run into everybody with a blue hand")
        yield from self.turns(1)
        yield from self.gets_the_bell()
        self.run(self.cow_comes())
        yield from self.race("Run into everybody with a blue hand")
        yield from self.turns(2)
        yield from self.last_race()

    def gets_the_bell(self):
        """Somebody's grandma stands down there with everybody else, and she has a cow."""
        head = self.heads[3]
        head.say("Take my cowbell. My cow likes it.", 2.2)
        bell = self.bell = Actor("five_bell", head.x, 292, layer="air", shadow=False)
        yield 0.7
        self.sound("whoosh")
        yield bell.toss(self.thor.x + 7, self.thor.y - 22, 0.5, high=70)
        bell.remove()
        self.bell = Actor("five_bell", 0, 0, shadow=False)
        self.thor.attach(self.bell, 7, -16)
        self.sound("cow_bell")
        self.thor.pop(1.15)
        yield 0.5

    def tells(self, line):
        """The line on top, and only when it's a new one."""
        if line != self.told:
            self.told = line
            self.call(line)

    def race(self, line):
        self.tells(line)
        if self.heat == 0:                             # nobody else runs before he knows what a high five does
            self.warm = True
            yield self.until(lambda: self.claps, 9)
            self.warm = False
        self.banner(*NAMES[self.heat], seconds=1.8)
        self.sound("whistle")
        self.going, self.late = True, 0
        yield self.until(self.all_in, 40)
        self.going = False
        self.aim_at()
        self.key.show()
        self.tells(None)
        yield from self.count()

    def helps(self):
        """How much easier it is right now: for every round he lost, and the last race is the last chance when he hasn't won one."""
        if self.panted > 4:                            # not for somebody who only hits everything
            return 0
        if self.heat == 2:
            return 0.3 * self.lost_rounds if self.wins else self.lost_rounds + 1
        return self.lost_rounds * (0.3 if self.wins else 1)

    def aim_at(self, one=None):
        """The arrow, and only when it goes somewhere else."""
        if one is not self.aims:
            self.aims = one
            self.point(one)

    def who_next(self):
        """The arrow hangs over the next tired one until he has done it a few times, and it comes back when he doesn't do it any more."""
        if self.aims and self.aims.bent and 20 < self.aims.x < 620:
            return
        tired = [one for one in self.ours if one.bent and one.far < GOAL and 30 < one.x < 610]
        if tired and (self.claps < 4 + 4 * self.lost_rounds or self.time - self.last_slap > 3):
            self.aim_at(min(tired, key=lambda one: abs(one.x - self.thor.x) + 130 * abs(one.ledge - self.ledge)))
        else:
            self.aim_at()

    def all_in(self):
        """It's over once five of both teams are up there, and nobody waits long for the rest."""
        ours, theirs = len(self.places(0)), len(self.places(1))
        if ours == 5 or theirs == 5:
            self.late += self.dt
        return ours == theirs == 5 or self.late > 5

    def places(self, team):
        return [i + 1 for i, one in enumerate(self.came) if one.team == team][:5]

    def rank(self):
        """Who's where right now. Only the first five of a team count."""
        order = self.came + sorted([one for one in self.ours + self.rivals if one not in self.came], key=lambda one: -one.far)
        got = [[], []]
        for i, one in enumerate(order):
            got[one.team].append(i + 1)
            if one.mark:
                text = str(i + 1)
                if one.mark.text != text:
                    one.mark.text = text
                one.mark.color = "#8ff0e4" if len(got[0]) < 5 else "#ffd35a" if len(got[0]) == 5 else "#7f93a0"
        self.lead = sum(got[1][:5]) - sum(got[0][:5])
        ahead = 0 if self.lead > 0 else 1 if self.lead < 0 else self.ahead
        for team, name in enumerate(("Ours", "Theirs")):
            words, text = self.sums[team], "%s %s %d" % ("1st" if team == ahead else "2nd", name, sum(got[team][:5]))
            if words.text != text:
                words.text, words.alpha = text, 1 if team == ahead else 0.75
        if ahead != self.ahead:                        # whoever is in front now has the lower number
            self.ahead = ahead
            self.sums[ahead].pop(1.25)

    def no_sums(self):
        for words in self.sums:
            words.text = ""

    def spread_numbers(self):
        """Two of ours close together push their numbers apart, so you can read both."""
        for ledge in range(3):
            row = sorted([one for one in self.ours if one.mark and one.far < GOAL and one.ledge == ledge], key=lambda one: one.x)
            at = [one.x for one in row]
            for turn in range(5):
                for i in range(1, len(row)):
                    short = 9 + 3 * (len(row[i].mark.text) + len(row[i - 1].mark.text)) - (at[i] - at[i - 1])
                    if short > 0:
                        at[i - 1] -= short / 2
                        at[i] += short / 2
            for one, x in zip(row, at):
                one.mark.x = x

    def count(self):
        """The places of both teams get added up, and the lower number wins."""
        self.behind = sorted([one for one in self.ours + self.rivals if one not in self.came], key=lambda one: -one.far)
        self.came += self.behind
        self.adds_up = True
        self.run(self.up_he_goes())
        ours, theirs = self.places(0), self.places(1)
        self.no_sums()
        row = [Words(name, x, 148, size=2, color=color, plate=True) for name, x, color in (("Ours", 176, "#8ff0e4"), ("Theirs", 464, self.sums[1].color))]
        for i in range(5):
            for x, got, color in ((124, ours, "#8ff0e4"), (412, theirs, self.sums[1].color)):
                row.append(Words(str(got[i]), x + 26 * i, 176, size=2, color=color, plate=True))
                row[-1].pop(1.5)
            yield 0.16
        yield 0.3
        a, b = sum(ours), sum(theirs)
        sixth = next(one.team for one in self.came if [o for o in self.came if o.team == one.team].index(one) == 5)
        won = a < b or a == b and sixth == 0           # a tie goes to whoever has the faster number six, and that's a real rule
        big = [Words(str(n), x, 232, size=3, color=color, plate=True) for n, x, color in ((a, 176, "#8ff0e4"), (b, 464, self.sums[1].color))]
        self.scores.append((won, a, b, round(self.time)))
        self.sound("metal")
        for one in big:
            one.pop(1.3)
        yield 0.5
        self.wins += won
        self.lost_ones += not won
        self.out_of_reach(*range(4 - self.lost_ones, 4))
        if a == b:
            text = "A tie, and our sixth runner was first" if won else "A tie, and their sixth runner was first"
        else:
            text = "We win! %d is lower" % a if won else "They win, %d is lower" % b
        row.append(Words(text, 320, 232 if a != b else 284, size=2, color="#fff3b8" if won else "#e6edf5", plate=True))
        row[-1].pop(1.3)
        big[1 if won else 0].glide(big[1 if won else 0].x, 262, 0.5)
        big[1 if won else 0].color = "#7f93a0"
        big[0 if won else 1].grow(1.25, 0.2)
        self.sound("win" if won else "groan")
        if won:
            self.earn(self.wins)
            self.burst("confetti", big[0], 18)
            self.cheer([one for one in self.ours if one.x < 640], 1.6)
        yield 2.4
        for one in row + big:
            one.remove()
        self.adds_up = False

    def up_he_goes(self):
        """To everybody else on top, because the numbers need the wall."""
        while self.ledge < 2:
            self.fell = 0
            self.leaps(1)
            yield 0.05

    def turns(self, heat):
        """The light changes, everybody who has run goes, and the next ones come."""
        self.heat, self.behind = heat, []
        for one in self.ours + self.rivals:
            out = max(one.x + 120, 690)
            one.glide(out, one.y, 0.7)
            if one.mark:
                one.mark.glide(out, one.mark.y, 0.7)
        sky = Actor(PLACES[heat], 320, 1, z=-341, layer="floor", shadow=False, alpha=0)
        for i in range(30):
            sky.alpha = (i + 1) / 30
            if i == 15:
                self.water.tint = WET[heat]
                for beam in self.beams:
                    beam.tint = SUN[heat]
            yield
        if self.cow:
            self.cow.remove()
            self.bell.remove()
            self.cow = None
        if heat < 2:
            return self.line_up()
        for one in self.ours + self.rivals:
            one.goes()
        for it in self.things + self.flies:
            it.remove()
        self.ours, self.rivals, self.things, self.flies = [], [], [], []
        self.eyes = [Actor("five_eyes", x, y, layer="floor", shadow=False, blink=b) for x, y, b in ((52, 62, 0), (128, 40, 2.2), (243, 71, 3.7))]

    def demo(self):
        yield 0.8
        while True:
            tired = [one for one in self.ours if 30 < one.x < 470 and one.far < GOAL and one.breath < 0.3 and one.fast <= 0]
            if tired:
                one = min(tired, key=lambda one: abs(one.x - self.thor.x) + 200 * abs(one.ledge - self.ledge))
                yield self.swipe((self.thor.x, self.thor.y - 30), (one.x + 12, one.y - 30), seconds=0.4)
            yield 0.2

    # ---- one step

    def update(self, dt):
        if not self.finale:
            self.run_him(dt)
        # up there it goes under his feet, the sums are over his head
        half = 12 + len(self.row.text) * 4.6
        self.row.x, self.row.y = clamp(self.thor.x, half, 640 - half), 143 if self.ledge == 2 else self.thor.y - self.thor.z - (114 if self.key.alpha else 88)
        self.row.alpha = clamp((self.row_till - self.time) * 4, 0, 1)
        if self.heat == 2:
            return self.night(dt) if self.boy else None
        if self.warm:                                  # the first one waits for him, and she doesn't go far
            if self.first.far < GOAL:
                self.on_the_way(self.first, 9, dt)
            self.slap_them()
            return self.who_next()
        if not self.going:
            for one in self.behind:                    # whoever isn't over the line yet still runs there
                if one.far < GOAL:
                    one.breath = 1
                    self.on_the_way(one, 240, dt)
                    if one.far >= GOAL:
                        self.comes_in(one)
            return
        if self.cow:
            self.cow_walks(dt)
        for one in self.ours + self.rivals:
            if one.far >= GOAL:
                continue
            one.over_her -= dt
            one.stuck -= dt
            speed = one.base
            if one.team == 0:
                one.breath = max(0, one.breath - dt / (one.tires * (1 + 0.05 * self.helps())))
                one.fast -= dt
                speed = SPRINT if one.fast > 0 else speed if one.breath > 0 else TIRED
            else:
                # they try harder when they're behind, and after a race that Thor lost they give him a bit of a chance
                speed -= clamp(-0.8 * (self.lead + 14), 0, 18)       # far behind isn't fun, so then they wait a little
                speed = max(66, speed + clamp(0.7 * self.lead, -8 if self.wins else -26, 14) - EASIER * self.helps() + HARDER * self.wins)
            if one.over_her > 0:
                speed = 200
            self.on_the_way(one, 4 if one.stuck > 0 else speed, dt)
            if one.far >= GOAL:
                self.comes_in(one)
        self.slap_them()
        self.who_next()
        self.keys()
        self.spread_numbers()
        self.ranked -= dt
        if self.ranked <= 0:
            self.ranked = 0.12
            self.rank()

    def on_the_way(self, one, speed, dt):
        one.far += speed * dt
        one.legs(speed * dt * 1.4)
        one.put()
        tired = one.team == 0 and one.breath == 0 and one.fast <= 0
        if tired != one.bent:
            one.bent, one.angle = tired, 14 if tired else 0
        if one.mark:
            one.mark.x, one.mark.y, one.mark.alpha = one.x, one.y - 76, 0 if tired or not 36 < one.x < 604 or one.ledge == 2 and 196 < one.x < 444 else 1      # no number on the trunk she's behind, or under the two sums
        if tired:
            if not one.tag:
                one.tag = Actor("five_hand", 0, 0, layer="air", shadow=False)
            one.tag.x, one.tag.y = one.x + 14, one.y - 58 - abs(math.sin(self.time * 6)) * 7
            if random.random() < dt * 2:
                self.burst("drops", (one.x, one.y - 46), 2)
        elif one.tag:
            one.tag.remove()
            one.tag = None

    def slap_them(self):
        him = self.thor
        if abs(self.vx) < 80 and not self.leap:
            return
        for one in self.ours:
            if one.far < GOAL and abs(one.x - him.x) < REACH and abs(one.y + 4 - him.y) < 34 and self.time - one.slapped > 1.5:
                self.slap(one)

    def slap(self, one):
        """Clap! And the more of them in a row, the longer they're fast."""
        him, flies = self.thor, self.leap or self.thor.z > 6
        self.chain = self.chain + 1 if self.time - self.last_slap < 1.3 else 1
        self.last_slap, one.slapped = self.time, self.time
        self.claps += 1
        if one is self.aims:
            self.aim_at()
        self.best_chain = max(self.best_chain, self.chain)
        fresh, had = one.breath > FRESH, (one.breath, one.fast)
        one.breath, one.fast = 1, LONG + 0.35 * min(3, self.chain - 1) + (0.7 if flies else 0) + (0 if self.wins or self.panted > 4 else LONGER) + 0.08 * self.helps()
        self.sound("slap")
        self.burst("stars", ((one.x + him.x) / 2, one.y - 40), 6)
        him.play("slap", 0.22)
        one.hop(12, 0.25)
        if fresh:
            one.breath, one.fast = had
        if self.chain > 1 or flies:
            self.row.text, self.row.color = "%d in a row!" % self.chain if self.chain > 1 else "Flying five!", "#fff3b8" if self.chain < 5 else "#ffd35a"
            self.row.pop(1.25)
            if self.chain == 5:                        # and everybody down there goes wild
                self.sound("cheer_stadium")
                for head in self.heads:
                    self.burst("confetti", (head.x, 284), 4)
            self.row_till = self.time + 1.1
        self.freeze(0.04)

    def comes_in(self, one):
        if one not in self.came:
            self.came.append(one)
        one.angle, one.fast = 0, 0
        if one.tag:
            one.tag.remove()
            one.tag = None
        n = self.came.index(one) + 1
        one.picture = one.who
        one.glide(FINISH + 24 + n * 9 % 60, FEET[2] + one.lane, 0.5)
        if one.mark:
            one.mark.glide(FINISH + 24 + n * 9 % 60, FEET[2] - 76, 0.5)
        self.sound("pop")

    # ---- Thor

    def press(self, key):
        if key in ("up", "down", "space") and self.pants():
            return
        if key in ("up", "down"):
            self.leaps(1 if key == "up" else -1)
        elif key == "space":
            self.hops()

    def click(self, x, y, thing):
        if not self.pants():
            self.hops()

    def pants(self):
        """Whoever hits everything at once runs out of air, so nobody wins without looking."""
        if self.fell > 0:
            return True
        self.jumpy = [t for t in self.jumpy if self.time - t < 2] + [self.time]
        if len(self.jumpy) < PANTS or self.finale:
            return False
        self.jumpy, self.wants, self.fell = [], None, min(4, AIR + 0.5 * self.panted)
        self.panted += 1
        self.row.text, self.row.color = "Too many hops, he needs air", "#ffb3a6"
        self.row_till = self.time + self.fell
        self.burst("drops", (self.thor.x, self.thor.y - 40), 4)
        return True

    def leaps(self, way):
        """Up or down to the next ledge."""
        if self.leap:
            self.wants = way
            return
        if self.fell > 0 or not 0 <= self.ledge + way <= 2 or way < 0 and self.adds_up:
            return
        self.ledge += way
        self.leapt += 1
        self.leap = [0, self.thor.y, FEET[self.ledge] + 8]
        self.thor.z = 0
        self.thor.jump(40 if way > 0 else 22, LEAP)
        self.sound("whoosh")

    def hops(self):
        if self.leap or self.fell > 0 or self.thor.z > 0:
            return
        self.thor.jump(44, 0.44)
        if self.cow and self.heat == 1:
            self.ring()

    def run_him(self, dt):
        """Left and right with the keys, or after the mouse. He's quick, but he doesn't stop on the spot."""
        him, across = self.thor, self.arrows[0]
        if any(self.arrows):
            self.chases = False
        elif self.mouse_moved:
            self.chases = True
        self.fell = max(0, self.fell - dt)
        want = across * FAST
        if self.chases and self.mouse:
            gap = self.mouse[0] - him.x
            want = clamp(gap * 13, -FAST, FAST) if abs(gap) > 5 else 0
            there = 2 if self.mouse[1] < 128 or self.adds_up else 1 if self.mouse[1] < 212 else 0
            if there != self.ledge and not self.leap:
                self.leaps(1 if there > self.ledge else -1)
        if self.fell > 0:
            want = 0
        self.vx += clamp(want - self.vx, -3600 * dt, 3600 * dt)
        him.x = clamp(him.x + self.vx * dt, 42, 598)      # never behind the trees
        if self.leap:
            self.leap[0] += dt
            k = min(1, self.leap[0] / LEAP)
            him.y = self.leap[1] + (self.leap[2] - self.leap[1]) * k * k * (3 - 2 * k)
            if k == 1:
                self.leap = None
                self.burst("dust", him, 4)
                if self.wants:
                    way, self.wants = self.wants, None
                    self.leaps(way)
        self.stumbles()

    def stumbles(self):
        """Whoever watches has put things on the grass, and he has to hop over them."""
        him = self.thor
        if self.leap or him.z > 13 or self.fell > 0 or abs(self.vx) < 60:
            return
        for it in self.things:
            if it.ledge == self.ledge and abs(it.x - him.x) < 22 and self.time - it.hit > 1.4:
                it.hit, self.fell = self.time, 0.55
                self.vx *= 0.2
                him.hop(10, 0.2)
                him.wiggle()
                it.wiggle()
                self.sound("crate")
                self.burst("drops" if it.kind in ("five_cooler", "five_jug") else "dust", (it.x, it.y - 20), 7)
                if abs(it.x - self.boy.x) < 90 if self.boy else it.ledge == 2:
                    return                             # the sign of the one he helps hangs there, or the numbers
                self.callout.x, self.callout.y = it.x, FEET[it.ledge] - 58        # over the heads of whoever runs past
                self.callout.say(SAYS[it.kind], 1)

    # ---- the cow

    def cow_comes(self):
        """Grandma's cow walks out of the woods and eats grass next to the trail. She goes wherever the bell rings and stands there in everybody's way."""
        yield 2.5
        self.cow = Actor("five_cow", -80, FEET[1] - 12, ledge=1, leap=None, walked=0, goes=0, stays=0, to=(200, 1), rings=False, full=0, held=[])
        self.sound("moo")
        yield 1
        self.key.show("space", "Call the cow")
        self.tells("Hop, and the cow comes to you")
        yield self.until(lambda: self.rung or not self.going, 12)
        if self.going:
            self.cow_line = self.time + 5
            self.tells("Call the cow in front of their team")

    def call_her(self):
        """The key over his head is bright when he stands in front of a few of theirs. Later it only comes when it's time."""
        cow = self.cow
        if not self.rung or cow.to or cow.leap or cow.stays > 0 or cow.full > 0:
            return not self.rung                       # the first time it hangs there until he has done it
        x, ledge = self.thor.x, self.ledge
        good = not self.leap and 90 < x < 600 and len([one for one in self.rivals if one.ledge == ledge and 70 < x - one.x < 330 and one.far < GOAL]) > 1
        if good:                                       # the line says the one of the two jobs that helps more
            self.cow_line = self.time + 2.5
        slow = len([one for one in self.ours if one.bent and 0 < one.x < 640])
        self.tells("Run into everybody with a blue hand" if slow > 2 and self.time > self.cow_line else "Call the cow in front of their team")
        if good:
            self.key.show("space", "Call the cow")
        return good

    def keys(self):
        """What hangs over his head: the cow when she helps right now, or the way to the next blue hand when it's on another ledge."""
        if self.cow and self.call_her():
            return
        tired = [one for one in self.ours if one.bent and one.far < GOAL and 20 < one.x < 620]
        near = min(tired, key=lambda one: (abs(one.ledge - self.ledge), abs(one.x - self.thor.x))) if tired else None
        if self.leap_key(near):
            return
        cow = self.cow
        if cow and self.good_rings < 2 and not (cow.to or cow.leap or cow.stays > 0 or cow.full > 0):
            self.key.show("space", "Call the cow", now=False)
        else:
            self.key.show()

    def leap_key(self, one):
        """Up or down over his head when he has to get to another ledge. Later it's pale, and it gets bright again when he doesn't go."""
        if not one or one.ledge == self.ledge or self.leap:
            self.same_since = self.time
            return False
        up = one.ledge > self.ledge
        self.key.show("up" if up else "down", "Leap up" if up else "Leap down", now=self.leapt < 4 or self.time - self.same_since > 1.2)
        return True

    def ring(self):
        """The bell around his neck. She always comes to where it rang last."""
        self.sound("cow_bell")
        self.bell.pop(1.5)
        self.rung += 1
        self.burst("sparks", (self.thor.x, self.thor.y - 34), 4)
        cow = self.cow
        if cow.stays > 0 or cow.full > 0:              # she stays until she's done, and then she eats first
            return
        self.key.show()
        cow.held = []
        cow.to, cow.rings, cow.stays = (clamp(self.thor.x, 70, 580), self.ledge), True, 0

    def cow_walks(self, dt):
        """She walks or jumps to where it rang, blocks the trail for a while, and then she eats grass at its edge again."""
        cow = self.cow
        if cow.leap:
            cow.leap[0] += dt
            k = min(1, cow.leap[0] / 0.45)
            cow.y = cow.leap[1] + (cow.leap[2] - cow.leap[1]) * k
            cow.z = 58 * math.sin(math.pi * k)
            if k == 1:                                 # she's heavy, and the whole ledge knows it
                cow.leap, cow.z = None, 0
                cow.thump(4)
                for one in self.ours + self.rivals:
                    if one.ledge == cow.ledge and one.x < 660:
                        one.hop(14, 0.3)
            return
        cow.full -= dt
        want, aside = 0, FEET[cow.ledge] - 12
        if cow.to:
            gap = cow.to[0] - cow.x
            if cow.to[1] != cow.ledge:
                way = 1 if cow.to[1] > cow.ledge else -1
                cow.ledge += way
                cow.leap = [0, cow.y, FEET[cow.ledge] + 3]
                cow.x += clamp(gap, -60, 60) * 0.5
                return
            want = clamp(gap * 5, -300, 300)
            if abs(gap) < 14:
                cow.to, cow.stays = None, STANDS if cow.rings else 0
                if cow.rings:
                    cow.rings = False
                    self.sound("moo")
        elif cow.stays > 0:
            cow.stays -= dt
            if cow.stays <= 0:
                cow.full = EATS
            aside = FEET[cow.ledge] + 3
        cow.y += clamp(aside - cow.y, -60 * dt, 60 * dt)
        cow.goes += clamp(want - cow.goes, -900 * dt, 900 * dt)
        cow.x += cow.goes * dt
        if abs(want) > 8:
            cow.flip = want < 0
        cow.walked += abs(cow.goes) * dt
        cow.picture = "five_cow_%d" % (1 + int(cow.walked / 12) % 8) if abs(cow.goes) > 6 else "five_cow_3" if cow.stays > STANDS - 0.8 else "five_cow"
        if cow.stays <= 0:
            return
        limit = cow.x - 58
        for one in sorted(self.ours + self.rivals, key=lambda one: -one.far):
            if one.ledge != cow.ledge or one.x > cow.x - 10 or one.x < limit or one.over_her > 0:
                continue
            if one.team == 0:                          # ours know her, so they just jump over her
                one.over_her = 0.75
                one.jump(76, 0.72)
                self.sound("whoosh")
                continue
            if one not in cow.held:
                cow.held.append(one)
                if len(cow.held) == 2:
                    self.good_rings += 1
                self.row.text, self.row.color = "%d of theirs can't get past" % len(cow.held), "#fff3b8"
                self.row_till = self.time + 1.3
            one.far -= min(one.x - limit, 170 * dt)
            one.stuck = 0.2
            one.put()
            limit -= 15

    # ---- the last race, in the dark

    def last_race(self):
        """Four of each are in already. Only the two number fives are still out there, and the first one of them decides."""
        self.no_sums()
        self.on_top = [Kid(who, 2 * ROUND + 30 + x, -6, team=0) for who, x in zip(TOP[:2] + PURPLES[:2], (598, 616, 632, 646))]
        self.friends = [Kid(who, 2 * ROUND + 30 + x, -9, team=0, met=False) for who, x in zip((BOYS[2], GIRLS[1], BOYS[4], GIRLS[4], BOYS[0], GIRLS[6]), (226, 282, 352, 412, 476, 518))]
        for one in self.on_top + self.friends:
            one.picture = one.who + "_front"
        self.lamps = [Actor("five_lamp", x, FEET[ledge] - 11, shadow=False, burns=True, shines=88, ledge=ledge, far=ledge * ROUND + 30 + x) for ledge in range(3) for x in POSTS]
        for lamp in self.lamps:
            lamp.glow = self.glow(lamp)
        self.lamps.sort(key=lambda lamp: lamp.far)
        self.furnish()
        self.cow = Actor("five_cow", 384, FEET[1] - 12, goes=0, stays=0, leap=None, bell=Actor("five_lamp", 0, 0, shadow=False, shines=84))
        self.cow.attach(self.cow.bell, 42, -8)         # the only one the wind never gets
        self.held_lamp = Actor("five_lamp", 0, 0, shadow=False)
        self.thor.attach(self.held_lamp, 17, 2)
        self.darkness = 0.46
        self.boy, self.his = Kid("number_5", 102, 0, team=0, shines=30), Kid("his_5", 174, -4, team=1, shines=30)
        self.boy.mark, self.his.mark = Words("Ours", 0, 0, size=2, color="#8ff0e4", plate=True), Words("Theirs", 0, 0, size=2, color="#d9b8ff", plate=True)
        self.boy.tires, self.boy.breath, self.thor.shines = 4.3, 1, 74
        self.follow_marks()
        self.friends[1].x, self.friends[2].x = 254, 388                    # the big words stand between them
        self.banner(*NAMES[2], seconds=1.6)
        self.tells("18 to 18, so these two decide")
        yield 1.8
        for one, x in zip(self.friends[1:3], (282, 352)):
            one.legs(18)
            one.glide(x, one.y, 0.5)
        yield 0.6
        for one in self.friends[1:3]:
            one.picture = one.who + "_front"
        yield from self.blow()
        self.callout.x, self.callout.y = self.boy.x, self.boy.y - 92       # over his plate, so you can still read whose he is
        self.callout.say("I can't see the trail!", 2)
        self.tells("Light the next lantern")
        self.warm = True                               # they wait until he has lit one
        yield self.until(lambda: any(lamp.burns for lamp in self.lamps), 6)
        self.warm = False
        self.sound("whistle")
        self.going = True
        self.blowing = self.run(self.winds())
        yield self.until(lambda: self.boy.far >= GOAL or self.his.far >= GOAL, 70)
        self.going = False
        self.aim_at()
        self.key.show()
        self.cancel(self.blowing)
        yield from self.the_end(self.boy.far >= GOAL)

    def winds(self):
        while True:
            yield random.uniform(4.6, 6) + 1.2 * self.helps()
            self.windy = self.time + 1.5
            self.tells("Here comes the wind!")
            self.sound("leaves")
            for leaf in self.leaves:
                leaf.wind = 260
            yield 0.9
            yield from self.blow()

    def blow(self):
        """It comes from the right, and every lantern goes out when it gets there."""
        self.sound("sail")
        self.shake(3, 0.5)
        front, some = 700, [Actor(("yellow-leaf", "curled-leaf", "thin-leaf")[i % 3], 680 + 34 * (i % 5) + 9 * i, 34 + 24 * i, layer="air", shadow=False, scale=0.8) for i in range(11)]
        for i, leaf in enumerate(self.leaves):
            leaf.wind, leaf.x, leaf.y = 1150, 660 + 26 * i, 40 + 44 * i
        while front > -260:
            front -= 1100 * self.dt
            for leaf in some:
                leaf.x -= 1150 * self.dt
                leaf.angle -= 900 * self.dt
            for i, lamp in enumerate(self.lamps):
                if lamp.burns and lamp.x > front and not (i % 2 and self.going and self.helps() >= 2):      # every other one stays on when it goes badly
                    self.switch(lamp, False)
            yield
        for leaf in some:
            leaf.remove()
        for leaf in self.leaves:
            leaf.wind = 0

    def glow(self, lamp):
        return Actor("five_glow", lamp.x, lamp.y + 44, layer="floor", shadow=False, tint="#ff9a3c", alpha=0.75)

    def switch(self, lamp, on):
        lamp.burns = on
        lamp.shines, lamp.tint = (88, None) if on else (0, "#7a88bd")
        if lamp.glow:
            lamp.glow.remove()
        lamp.glow = self.glow(lamp) if on else None
        if on:
            lamp.pop(1.3)
        else:
            self.burst("smoke", (lamp.x, lamp.y - 30), 2)

    def sees(self, one):
        """If the next lantern in front of him is on. The cow has one too."""
        far = ROUND + 30 + self.cow.x
        lamp = next((lamp for lamp in self.lamps if lamp.far > one.far + 6), None)
        if one is self.boy and self.ledge == one.ledge and 0 < self.thor.x - one.x < 110:
            return True                                # Thor has a lantern in his hand, so right behind him it's light enough
        return lamp is None or lamp.burns or one.far + 6 < far < lamp.far

    def next_lamp(self):
        return next((lamp for lamp in self.lamps if lamp.far > self.boy.far + 6), None)

    def follow_marks(self):
        boy, his = self.boy, self.his
        close = abs(boy.x - his.x) < 66 and abs(boy.y - his.y) < 40
        for one, up in (boy, 0), (his, 24 if close else 0):        # so both can be read when they run next to each other
            one.mark.x, one.mark.y = self.beside(clamp(one.x, 44, 594), one.ledge), one.y - 69 - up
            one.mark.alpha = 1 if one.x < 650 else 0

    def beside(self, x, ledge):
        """Where a name can hang without the arrow in front of it."""
        it = self.aims
        if not it or it.ledge != ledge or abs(x - it.x) >= 50:
            return x
        return it.x - 50 if x < it.x + 10 and it.x > 90 else it.x + 50

    def night(self, dt):
        him, boy, his = self.thor, self.boy, self.his
        self.follow_marks()
        if not self.going and not self.warm:
            return
        for lamp in self.lamps:
            if not lamp.burns and lamp.ledge == self.ledge and abs(lamp.x - him.x) < 34 and abs(him.y - FEET[self.ledge] - 8) < 30:
                self.switch(lamp, True)
                self.sound("burner")
        sees = self.sees(boy)
        if self.warm:
            self.aim_at(None if sees else self.next_lamp())
            return self.leap_key(self.aims) or self.key.show()
        boy.breath, boy.fast = max(0, boy.breath - dt / boy.tires), boy.fast - dt
        tired = boy.breath == 0 and boy.fast <= 0
        speed = DARK + 6 * self.helps() if not sees else SPRINT if boy.fast > 0 else LIGHT * 0.5 if tired else LIGHT
        self.on_the_way(boy, speed, dt)
        his.far += max(62, (HIS - NIGHT * self.helps() + HARDER * max(0, self.wins - 1)) * (1 if self.sees(his) else 0.9) * (1 + clamp((boy.far - his.far) / 1100, -0.16 - clamp((his.far - boy.far - 250) / 1000, 0, 0.2) if self.wins else -0.35, 0.13))) * dt   # it stays close
        his.legs(HIS * dt * 1.4)
        his.put()
        self.follow_marks()
        boy.mark.alpha = 1 if boy.x < 650 and not (tired and sees) else 0
        self.aim_at(None if sees and not tired else boy if sees else self.next_lamp())
        if not self.leap_key(self.aims):
            self.key.show()
        line = "Light the next lantern" if not sees else "He's tired, give him a high five" if tired else "Light the ones ahead of him"
        if self.time > self.windy and line != self.told and (tired and sees or self.time > self.steady):
            self.steady = self.time + 1.4              # long enough to read it
            self.tells(line)
        for one in self.friends:
            if not one.met and boy.ledge == 2 and boy.x > one.x - 6:
                one.met = True
                boy.breath, boy.fast = 1, 1.2
                one.hop(16, 0.3)
                self.claps += 1
                self.sound("slap")
                self.burst("stars", (one.x, one.y - 40), 5)
        moves = abs(self.vx) > 80 or self.leap
        if moves and abs(boy.x - him.x) < REACH and abs(boy.y + 4 - him.y) < 34 and self.time - boy.slapped > 1.5 and sees:
            self.slap(boy)

    def goes_to(self, one, x, seconds):
        """Runs there with her legs moving, and looks at us when she's there."""
        way = x - one.x
        one.flip = way < 0
        for i in range(int(seconds * 60)):
            one.x += way / (seconds * 60)
            one.legs(abs(way) / (seconds * 60) * 1.4)
            yield
        one.flip, one.picture = False, one.who + "_front"

    def the_end(self, won):
        """Whoever is first gets a 9 and the other one a 10. Then it's quiet, and the whole hill lights up."""
        boy, his = self.boy, self.his
        first, second = (boy, his) if won else (his, boy)
        self.tells(None)
        self.slow(0.9, on=first)
        self.burst("confetti", (first.x, first.y - 50), 20)
        self.cheer([])
        first.glide(FINISH + 22, FEET[2] + 2, 0.5)
        self.wins += won
        self.lost_ones += not won
        self.out_of_reach(*range(4 - self.lost_ones, 4))
        self.scores.append((won, round(boy.far - his.far), 0, round(self.time)))
        self.finale, self.leap = True, None
        if boy.tag:
            boy.tag.remove()
        for one in (boy, his):
            one.angle = 0
            one.mark.remove()
        yield 0.9
        him = self.thor
        for one, x in zip(self.friends, (70, 180, 352, 412, 470, 526)):      # they make room in the middle
            one.legs(9)
            one.glide(x, one.y, 0.7)
        self.run(self.goes_to(his, 612, 0.9))
        self.run(self.goes_to(boy, 232, 1.2))
        if self.ledge < 2:
            him.jump(60, 0.7)
        him.glide(290, FEET[2] + 7, 0.8)
        self.ledge = 2
        yield 1.1
        for one in self.friends:
            one.picture = one.who + "_front"
        boy.flip, boy.picture = False, "number_5_front"
        if won:
            him.play("cheers", again=True)
        him.face = "south"
        for i, lamp in enumerate(self.lamps):          # one after the other, from the bottom to the top
            if not lamp.burns:
                self.switch(lamp, True)
            yield 0.24 if i == 12 else 0.09 if i == 13 else 0.17
        self.darkness = 0.16
        self.cheer(self.friends + self.on_top[:2] + [boy], 3 if won else 1)
        row = []
        for x, name, plus, color in ((140, "Ours", 9 if won else 10, "#8ff0e4"), (500, "Theirs", 10 if won else 9, "#d9b8ff")):
            row.append(Words("%s 18 + %d" % (name, plus), x, 170, size=2, color=color, plate=True))
            row[-1].pop(1.4)
        self.sound("card")
        yield 0.7
        for x, total, color in ((140, 27 if won else 28, "#8ff0e4"), (500, 28 if won else 27, "#d9b8ff")):
            row.append(Words(str(total), x, 216, size=3, color=color, plate=True))
            row[-1].pop(1.4)
        row.append(Words("We win! 27 is lower" if won else "They win, 27 is lower", 320, 216, size=2, color="#fff3b8" if won else "#e6edf5", plate=True))
        row[-1].pop(1.3)
        self.sound("win" if won else "groan")
        self.sound("moo")
        if won:
            self.earn(self.wins)
            for one in self.friends:
                self.burst("confetti", (one.x, one.y - 70), 6)
        yield 2.6
        self.finish("You won %d of 3!" % self.wins, "Seven run, five count, and the lower number wins.",
                    "In 2025 a race for The Shoe really ended 27 to 28. The cow was 11th, but she doesn't count." if self.wins
                    else "Look for the hand over somebody's head. That one needs a high five.")
