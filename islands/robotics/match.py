"""A robotics match: three robots against three, and everybody wants the same ducks."""
import random

from minigame import Actor, Game, Key, KeyPlate, Words, clamp, people, pictures, shuffled

# what the robots shoot is something new every year: its picture, and what a lot of them are called
PIECES = {1: ("duck", "ducks"), 2: ("piece-pineapple", "pineapples"), 3: ("piece-ball", "balls"), 4: ("piece-ring", "life rings")}

# what it has to do with school, for the end of each year's match
SCHOOL = {
    1: "Panther Robotics builds a robot and plays matches like this one. The team meets on {days} in {where}.",
    2: "In Robotics I you design, build, wire and program robots in a small group. Then you compete against the rest of the class.",
    3: "When the team is building its robot, people stay until about 9 at night to get it ready for matches like this.",
    4: "In 2026 the team was the captain of Alliance 4, so it got to pick its partners just like you did.",
}

# the other robots, and what each one is good at in year four
OTHERS = [
    ("silver", "Drives fast", {"speed": 140}),
    ("green", "Carries 4", {"load": 4}),
    ("purple", "Throws fast", {"aim": 0.1}),
    ("black", "Drops nothing", {"heavy": True}),
    ("gold", "Bumps others", {"blocks": True}),
]
CROWD = [("track-captain", 30, 134), ("counselor", 82, 122), ("principal", 556, 122), ("geography-teacher", 610, 134)]
pictures("robots.png", 52, 52, ["ours"] + [o[0] + "-" + side for side in ("blue", "red") for o in OTHERS], turns=True)
people("robotics-adviser robotics-captain boy-sweater boy-hoodie")
people([name for name, x, y in CROWD])

# the middle of each side's net and climbing tower, and where its robots start
NET = {"blue": 122, "red": 518}
TOWER = {"blue": 190, "red": 450}
START = {"blue": 186, "red": 454}
ROWS = (170, 211, 252)
# how high the opening of a net is
RIM = 65
# how high a robot hangs from each of the three bars
BARS = (10, 26, 46)
BAR_POINTS = 10

# how long a match is, and when the climbing starts
MATCH = {1: 85, 2: 75, 3: 82, 4: 82}
CLIMB = 24
# in years three and four the nets take turns, this many seconds each
TURN = {"blue": 12, "red": 8}
# when the golden duck comes in, and how many points it is
GOLD = 42
GOLD_POINTS = 5

# for each year: how fast red's robots drive, how many they carry, how many seconds they take to aim,
# and how many bars one of them climbs
RED = {1: (120, 3, 1.1, 2), 2: (118, 3, 1.1, 2), 3: (150, 3, 0.6, 2), 4: (138, 3, 0.7, 2)}
# who plays: the robots on his team, then red's. in year four he picks
TEAMS = {1: (("silver",), ("black", "purple")), 2: (("silver",), ("black", "purple")),
         3: (("silver", "green"), ("black", "purple", "gold")), 4: ((), ())}
# how fast the ones on his team drive
HELP = {1: 70, 2: 75, 3: 80, 4: 78}
# how many ducks his robot carries, and how many seconds until one that went in is back on the floor
LOAD = 4
BACK = 5
# from how far away he picks one up with the mouse
GRAB = 44
# how many rows of four there are at the start
DUCKS = {1: 3, 2: 4, 3: 5, 4: 5}
# how many he has to score himself for the first star, then after one and after two lost rounds, and by how many points he has to win for the last one
FEW = {1: (18, 15, 8), 2: (21, 18, 13), 3: (18, 15, 13), 4: (17, 14, 12)}
BY = {1: 20, 2: 16, 3: 23, 4: 21}
# where the cone waits for him in year two. there are a lot of pineapples at all three
SPOTS = [(288, 184), (352, 184), (320, 236)]


def other(side):
    return "red" if side == "blue" else "blue"


def this_year(name, level):
    """The same painting later in the day, like arena-3."""
    return name if level == 1 else "%s-%d" % (name, level)


def glass(y):
    """How far the glass on the sides is from the middle. It leans in toward the back."""
    return 206 + (y - 138) * 0.487


def tape(y):
    """The same for the two lines of tape."""
    return 91 + (y - 138) * 0.2


def in_reach(x, y):
    """The closest place to (x, y) where every robot can get to. Next to the walls of the nets none of them can."""
    y = clamp(y, 164, 250)
    far = 130 if y < 206 else glass(y) - 40
    return clamp(x, 320 - far, 320 + far), y


class Match(Game):
    title = "The match"
    controls = [("arrows", "drive"), ("space", "throw"), ("click", "the floor to drive, the net to throw")]
    sides = ("Blue", "Red")
    goals = {year: ("Score %d %s yourself" % (n[0], PIECES[year][1].split()[-1]), "Win the match", "Win by %d points" % BY[year]) for year, n in FEW.items()}
    first_star = {year: tuple(["Score %d %s yourself" % (few, PIECES[year][1].split()[-1]) for few in n[1:]]) for year, n in FEW.items()}
    bounds = (60, 158, 580, 254)
    walls = [(60, 138, 98, 58), (482, 138, 98, 58)]

    def __init__(self, level=1, **more):
        super().__init__(level, **more)
        self.scene = this_year("arena", level)
        self.piece, self.pieces = PIECES[level]
        self.how = {
            1: "You drive the blue robot. Pick up ducks and throw them into the blue net. The team with more points wins.",
            2: "First you put down 3 cones, and your robot drives to them by itself. Then you drive it. Get pineapples into the blue net.",
            3: "Pick up balls and throw them into the blue net, but only while it's lit up. When it's dark, you wait and get more.",
            4: "First you pick two robots for your team. Then you throw life rings into the blue net, but only while it's lit up.",
        }[level]
        if level == 2:
            self.controls = [("arrows", "move the cone, then drive"), ("space", "put the cone down, then throw"),
                             ("click", "the floor to drive, the net to throw")]
        if level == 4:
            self.controls = [("arrows", "pick a robot, then drive"), ("space", "take it, then throw"),
                             ("click", "the floor to drive, the net to throw")]
        self.school = SCHOOL[level]
        # in these years he has something to pick first, so nobody says go before that
        self.own_start = level in (2, 4)

    def start(self):
        # after a lost round red is slower, and the first star costs less
        self.lost = min(2, self.lost_rounds)
        self.few = FEW[self.level][self.lost]
        self.nets = {side: Actor("net-" + side, x, 196, clicks=side == "blue") for side, x in NET.items()}
        self.towers = {side: Actor("tower-" + side, x, 154) for side, x in TOWER.items()}
        Actor(this_year("wall-back", self.level), 320, 139, shadow=False)
        Actor(this_year("wall-front", self.level), 320.5, 298, shadow=False)
        self.fans = {
            "blue": [Actor("robotics-captain", 50, 210, face="east"), Actor("robotics-adviser", 30, 174, face="east"),
                     Actor("thor", 29, 250, face="east")],
            "red": [Actor("boy-hoodie", 598, 204, face="west"), Actor("boy-sweater", 612, 250, face="west")],
        }
        self.crowd = [Actor(name, x, y, face="south-east" if x < 320 else "south-west") for name, x, y in CROWD]
        self.ducks = []
        self.robot = self.player(START["blue"], ROWS[1], "ours", 170, drives=True)
        self.me = None
        self.robots = []
        self.join(self.robot, "blue", LOAD)
        self.robot.lit = True
        self.cones = []
        self.keys = []
        self.clicked = None
        self.scored = 0
        self.flying = 0
        self.volley = 0
        self.going_home = False
        self.throws = 0
        self.wasted = 0
        self.jammed = 0
        self.stood = 0
        self.asked = 0
        self.moved = False
        self.by_mouse = False
        self.climbing = False
        self.red_is_up = False
        self.endgame = False
        self.dark = None
        self.golden_one = None
        self.told = []
        self.said = None
        self.until_then = 0
        # the key hangs under his robot, or at the net for somebody with the mouse
        self.tip = KeyPlate(None, "", self.robot, side="under")
        self.net_tip = KeyPlate(None, "", self.nets["blue"], 0, 105)
        self.you = Words("You", self.robot.x, self.robot.y + 16, 1, plate=True, layer="air")
        self.count = Words("", NET["blue"], 206, 1, plate=True)
        self.wait = Words("", NET["blue"], 146, 2, plate=True, layer="air", alpha=0)
        for side, names in zip(("blue", "red"), TEAMS[self.level]):
            rows = ROWS if len(names) == 3 else (ROWS[0], ROWS[2])
            for name, y in zip(names, rows):
                robot = Actor(name + "-" + side, START[side], y, speed=HELP[self.level])
                self.join(robot, side)
                robot.tint = "#8f8f9c"
        if self.level < 4:
            self.lay_ducks()
        self.count_up()

    def lay_ducks(self):
        rows = DUCKS[self.level]
        self.ducks = [self.duck(320 + 32 * (i - (rows - 1) / 2), y) for i in range(rows) for y in (170, 196, 222, 248)]

    def duck(self, x, y, **more):
        """A duck, or whatever this year's robots shoot."""
        return Actor(self.piece, x, y, worth=1, **more)

    def join(self, robot, side, load=2, aim=1.2):
        """Puts a robot on a team."""
        self.robots.append(robot)
        robot.side = side
        robot.load = load
        robot.aim = aim
        robot.solid = True
        robot.wide = 44
        robot.face = "east" if side == "blue" else "west"
        robot.busy = False
        robot.heavy = False
        robot.blocks = False
        robot.safe = 0
        robot.up = 0
        if side == "red":
            speed, robot.load, robot.aim, self.high = RED[self.level]
            robot.speed = speed * (1 - 0.08 * self.lost)
            robot.aim += 0.3 * self.lost

    # ---- the match

    def play(self):
        me = self.robot
        if self._acting:
            # behind the start sign he has the field to himself
            if not self.ducks:
                self.lay_ducks()
            self.me = me
            self.run(self.guide())
            return
        if self.level == 2:
            yield from self.put_cones()
        if self.level == 4:
            yield from self.pick_partners()
            self.lay_ducks()
            self.banner("Go!", None, 1)
        if self.level != 2:
            # he has the field to himself until he has scored
            self.me = me
            self.run(self.guide())
            yield self.until(lambda: self.scored, 25 if self.level == 1 else 15)
        self.sound("whoosh")
        for robot in self.robots[1:]:
            robot.tint = None
            robot.hop(8)
        minds = {r: self.run(self.block(r) if r.blocks else self.think(r)) for r in self.robots[1:]}
        if self.level == 2:
            yield from self.follow_cones()
            self.me = me
            self.run(self.guide())
        self.clock = MATCH[self.level]
        self.after(8, self.wonder)
        if self.level > 2:
            self.run(self.take_turns())
        self.run(self.golden())
        yield self.until(lambda: self.clock <= CLIMB)

        self.endgame = True
        self.banner("Climb!", None, 1.4)
        self.sound("win")
        self.towers["blue"].lit = self.towers["blue"].clicks = True
        self.here = Words("Climb here", TOWER["blue"], 128, 2, plate=True, layer="air")
        self.point(self.towers["blue"])
        self.call("Drive to the blue tower!", "Climbing to the top is worth %d points." % (BAR_POINTS * len(BARS)))
        yield self.until(lambda: self.clock <= 14)

        climber = [r for r in self.robots if r.side == "red" and not r.blocks][0]
        self.cancel(minds[climber])
        self.run(self.red_climbs(climber))
        yield self.until(lambda: self.clock <= 0)

        self.tip.show()
        self.net_tip.show()
        self.call()
        won = self.score > self.theirs
        if won and self.scored >= self.few:
            self.earn(2)
            if self.score - self.theirs >= BY[self.level]:
                self.earn(3)
        self.cheer("blue" if won else "red")
        title = "Blue wins!" if won else "Red wins." if self.theirs > self.score else "It's a tie!"
        if won and 0 < self.scored < self.few:                      # he won and gets no star, so it says what's missing
            return self.finish(title, "Your team won, but the first star is for your own %s." % self.pieces, "You scored %d, and you need %d." % (self.scored, self.few))
        self.finish(title, "You scored %d %s." % (self.scored, self.pieces if self.scored > 1 else self.pieces[:-1]) if self.scored
                    else "You drove around, but nothing went in." if self.moved else "Your robot never moved.")

    def time_up(self):
        pass

    def demo(self):
        yield self.hold("right", 0.75)
        yield self.hold("up", 0.3)
        yield self.hold("left", 0.8)
        yield 0.3
        yield self.tap("space")
        yield 1.8

    def wonder(self):
        """The captain asks about it if he hasn't touched the robot."""
        if not self.moved:
            self.fans["blue"][0].say("Is our robot plugged in?", 4)

    def tell(self, text, sub=None, seconds=5):
        """Puts a line at the top for a few seconds."""
        if text == self.said and self.time < self.until_then:
            return
        self.said = text
        self.until_then = self.time + seconds
        self.call(text, sub, seconds)

    def guide(self):
        """One arrow at a time: over a duck until he has scored, over his net when the robot is full, and over the golden duck."""
        me, net = self.robot, self.nets["blue"]
        at = None
        while not self.over and not self.endgame:
            gold = self.golden_one
            ours = any(gold in robot.carrying for robot in self.robots if robot.side == "blue")
            if gold and (gold.gone or ours or gold.on is None and gold not in self.ducks):
                gold = None
            enough = len(me.carrying) >= (3 if not self.scored else me.load)
            if enough:
                then = net
            elif gold:
                then = gold
            elif self.throws < 2:
                then = at if at in self.ducks else self.closest(me)
            else:
                then = None
            if then is not at:
                at = then
                self.point(at)
            if not self._acting:
                if not me.busy:
                    self.advise(at)
                # a line goes away after its time, and the one about the golden duck when the team has it
                if self.said and (self.time >= self.until_then or "golden duck" in self.said and at is not self.golden_one):
                    self.said = None
                    self.call()
            yield 0.1
        if not self.endgame:
            self.point()

    def advise(self, at):
        """The line on top for what the arrow is over, a few times each."""
        net = self.nets["blue"]
        if at is None or self.time < self.asked:
            return
        if at is net and self.dark == "blue":
            self.tell("Wait until your net is lit up again.", None, 3)
        elif at is net and self.throws < 2:
            self.tell("Throw them into the blue net!", "Click the net." if self.by_mouse else "Drive to the blue side and press Space.")
        elif at is net and self.throws < 6 and not self.home(self.robot):
            self.tell("Your robot is full. Drive to the net.", None, 3)
        elif at is self.golden_one:
            if at.on is not None:
                self.once("bump", "Bump red to get the golden duck!")
            else:
                self.once("gold", "Get the golden duck!", "It's worth %d points." % GOLD_POINTS)
        elif not self.throws:
            self.tell("Drive over the %s to get them!" % self.pieces, "Three or four are enough.")
        elif self.throws == 1 and self.level < 3:
            self.once("more", "Now get more %s!" % self.pieces, "Your robot can carry four.")

    def once(self, name, text, sub=None):
        if name not in self.told:
            self.told.append(name)
            self.tell(text, sub, 5)

    def golden(self):
        """Halfway through, somebody throws in a golden duck, and everybody wants it."""
        yield self.until(lambda: self.clock <= GOLD)
        self.sound("win")
        gold = Actor("gold-duck", 320, 120, z=70, worth=GOLD_POINTS, lit=True)
        # it's his alone for a moment
        self.saved = self.time + 5 + 2 * self.lost
        self.golden_one = gold
        yield gold.toss(290, 210, 1.1, 60)
        self.burst("stars", gold, 16)
        self.float("+%d" % GOLD_POINTS, gold, "good")
        self.ducks.append(gold)

    def update(self, dt):
        robots = self.robots
        for robot in robots:
            far = glass(robot.y) - 24
            robot.x = clamp(robot.x, 320 - far, 320 + far)
        for robot in robots:
            if len(robot.carrying) < robot.load and not robot.busy and not robot.up and not robot.blocks:
                self.pick_up(robot)
        for i, a in enumerate(robots):
            for b in robots[i + 1:]:
                if a.up or b.up:
                    continue
                if a is self.robot and b.side == a.side:
                    self.let_past(b)
                    continue
                quick = a.vx ** 2 + a.vy ** 2 > b.vx ** 2 + b.vy ** 2
                if a.bounce(b, 44) > 90:
                    self.crash(a if quick else b, b if quick else a)
        if self.robot.up >= BARS[2] and self.red_is_up:
            self.clock = max(0, self.clock - dt * 3)
        me = self.robot
        if not self.me or self.me is not me:
            return
        if self.arrows != (0, 0) or self._aim:
            self.moved = True
        if self.endgame and self.at_tower() and not me.busy:
            self.run(self.climb())
            return
        ready = bool(me.carrying) and self.home(me) and self.dark != "blue"
        if self.arrows != (0, 0) or self.mouse_down and self._steers:
            self.going_home = False
        if self.going_home and self.time > self.going_home + 0.5 and (ready or not me.carrying):
            self.going_home = False
            if ready:
                self.run(self.shoot(me))
        elif self.going_home:
            self._aim = (206, me.y)
        self.nets["blue"].lit = ready and not self.endgame or self.dark == "red"
        self.hints(ready, dt)

    def hints(self, ready, dt):
        """The key he needs now. Once he has thrown a few times it only comes back when he stands there."""
        me = self.robot
        still = me.vx ** 2 + me.vy ** 2 < 100
        self.stood = self.stood + dt if still else 0
        key = word = None
        if self.time < self.jammed:
            pass
        elif ready and not me.busy and (self.throws < 4 or self.stood > 1 or len(me.carrying) >= me.load):
            key, word = "space", "Throw"
        elif not self.moved and not self.by_mouse:
            key, word = "right", "Drive"
        self.tip.show(None if self.by_mouse else key, word)
        self.net_tip.show("click" if self.by_mouse and ready and key else None, word)
        self.you.alpha = 0 if self.tip.text else 1
        # the number on the net makes room for the key
        covered = ready and key and (self.by_mouse or me.x < 200)
        self.count.alpha = 0 if covered or self.scored >= self.few else 1
        self.you.x, self.you.y = me.x, me.y + 16

    # ---- what every robot can do

    def pick_up(self, robot):
        for duck in self.ducks:
            if duck is self.golden_one and robot is not self.robot and self.time < self.saved:
                continue
            # with the mouse he gets them from a bit farther away, because he has to aim at every one of them
            if duck.near(robot, GRAB if robot is self.robot and self.by_mouse else 26):
                self.ducks.remove(duck)
                robot.lift(duck)
                if robot is self.robot:
                    self.sound("pick")
                return

    def home(self, robot):
        """True on its own side of the tape, where a shot goes in."""
        far = robot.x - 320 if robot.side == "red" else 320 - robot.x
        return far > tape(robot.y) - 8

    def shoot(self, robot):
        """Everything it carries goes at its net, one after the other."""
        robot.busy = True
        if robot is self.robot:
            if self.home(robot) and self.dark != "blue":
                self.throws += 1
                if self.said and self.said[:5] in ("Throw", "Your ") and not self.endgame:
                    # he did what the line said
                    self.said = None
                    self.call()
            else:
                # one throw that can't go in costs little, and every one after it stops the arm for longer
                self.wasted += 1
                self.jammed = self.time + min(12, 2 * self.wasted - 1)
                if self.wasted > 1 and not self._acting:
                    self.tell("Drive to the blue side before you throw." if self.dark != "blue" else "Wait until your net is lit up again.")
                    self.asked = self.time + 4
                self.float("It's dark!" if self.home(robot) else "Too far away!", robot, "bad")
            self.flying += len(robot.carrying)
        while robot.carrying and not self.over:
            robot.face = "west" if robot.side == "blue" else "east"
            self.run(self.fly(robot.drop(robot.carrying[-1])[0], robot))
            self.sound("whoosh")
            yield 0.11
        robot.busy = False

    def fly(self, duck, robot):
        side = robot.side
        x = NET[side] + random.randint(-14, 14)
        if robot is self.robot:
            self.after(0.52, self.landed, x)
        if not self.home(robot):
            short = 110 if x > robot.x else -110
            yield duck.toss(*in_reach(robot.x + short, robot.y + random.randint(-14, 14)), 0.5, 50)
            self.ducks.append(duck)
            return
        yield duck.toss(x, 198, 0.5, 46, RIM)
        self.nets[side].pop(1.08)
        if self.dark == side:
            # it bounces back out of a dark net
            if robot is self.robot:
                self.sound("wrong")
            yield duck.toss(x + (90 if side == "blue" else -90), random.randint(170, 246), 0.6, 40)
            self.ducks.append(duck)
            return
        duck.remove()
        if self.over:
            return
        if side == "blue":
            self.score += duck.worth
        else:
            self.theirs += duck.worth
        if robot is self.robot:
            self.scores(duck.worth, x)
        yield BACK
        self.throw_in(side)

    def landed(self, x):
        """The last one of a round says how many points they were together."""
        self.flying -= 1
        if not self.flying and self.volley:
            self.float("+%d" % self.volley, (x, 104), "good")
            self.volley = 0

    def scores(self, points, x):
        """One of his went in."""
        self.scored += 1
        self.volley += points
        self.sound("right")
        self.burst("stars", (x, 128), 5)
        if self.scored == self.few:
            self.earn(1)
        self.count_up()

    def count_up(self):
        """On his net stands how many he has until the first star."""
        left = self.scored < self.few
        self.count.text = "%d of %d" % (self.scored, self.few)
        self.count.alpha = 1 if left else 0

    def throw_in(self, side):
        """Somebody next to the field throws a new one into the middle."""
        fan = self.fans[side][0]
        fan.hop(8)
        self.run(self.land(self.duck(fan.x, fan.y, z=44), random.randint(265, 375), random.randint(168, 250), 0.9, 40))

    def land(self, duck, x, y, seconds, high):
        yield duck.toss(x, y, seconds, high)
        self.ducks.append(duck)

    def let_past(self, mate):
        """One of his own robots makes room for him, so he never gets stuck behind it."""
        me = self.robot
        if self.stood > 0.5 and len(mate.carrying) < mate.load:
            # he's the one who stands in the way, so it drives past him
            return
        dx = mate.x - me.x
        dy = (mate.y - me.y) * 1.4
        far = (dx * dx + dy * dy) ** 0.5
        if far < 40:
            push = (40 - far) * 0.25
            far = max(far, 1)
            mate.move(dx / far * push or push, dy / far * push / 1.4)

    def crash(self, fast, slow):
        """A hard hit knocks ducks off the one that was hit."""
        self.burst("sparks", ((fast.x + slow.x) / 2, (fast.y + slow.y) / 2 - 14), 5)
        if self.robot in (fast, slow):
            self.shake(3, 0.2)
            self.sound("drop")
        if fast.side == slow.side or slow.heavy or self.time < slow.safe:
            return
        slow.safe = self.time + 1.2
        for duck in list(slow.carrying)[-2:]:
            slow.drop(duck)
            x, y = in_reach(slow.x + random.choice([-1, 1]) * random.randint(34, 60), slow.y + random.randint(-30, 30))
            self.run(self.land(duck, x, y, 0.45, 30))

    def cheer(self, side):
        for i, fan in enumerate(self.fans[side] + (self.crowd if side == "blue" else [])):
            self.after(i % 4 * 0.1, self.every, 0.4, fan.hop, 14)

    # ---- robots that drive themselves

    def closest(self, robot):
        best, least = None, 1e9
        for duck in self.ducks:
            if duck is self.golden_one and robot is not self.robot and self.time < self.saved:
                continue
            far = (duck.x - robot.x) ** 2 + (duck.y - robot.y) ** 2
            if far < least:
                best, least = duck, far
        return best

    def think(self, robot):
        """Get ducks, take them home, shoot, and again."""
        while not self.over:
            while len(robot.carrying) < robot.load:
                duck = self.closest(robot)
                look = self.time + 0.5
                while self.time < look and duck in self.ducks:
                    robot.drive_to(duck.x, duck.y)
                    yield
                if not duck:
                    robot.drive(0, 0)
                    yield
            yield from self.bring_home(robot)
            yield

    def bring_home(self, robot):
        x = START[robot.side] + random.randint(-24, 10)
        # once the climbing starts they leave the way to the tower open
        # and not into the wall under the net
        y = random.randint(230 if self.endgame else 206, 252)
        late = self.time + 4
        while robot.carrying and not robot.drive_to(x, y) and self.time < late:
            yield
        ready = self.time + robot.aim
        # when somebody knocks everything off it, it goes and gets more
        while (robot.carrying or robot is self.robot) and (self.time < ready or self.dark == robot.side):
            robot.drive(0, 0)
            yield
        if self.home(robot):
            self.run(self.shoot(robot))
            if robot is self.robot:
                # in year two he gets it back when it has thrown everything
                yield
        while robot.busy:
            robot.drive(0, 0)
            yield

    def block(self, robot):
        """Drives into whoever on the other team carries the most."""
        while not self.over:
            others = [r for r in self.robots if r.side != robot.side and not r.up]
            target = max(others, key=lambda r: len(r.carrying)) if others else robot
            look = self.time + 1
            while self.time < look:
                robot.drive_to(target.x, target.y)
                yield

    # ---- the player

    def press(self, key):
        me = self.robot
        self.by_mouse = False
        self.keys.append(key)
        if key == "space" and self.me is me and me.carrying and not me.busy and self.time >= self.jammed:
            self.run(self.shoot(me))

    def click(self, x, y, thing):
        self.clicked = (x, y, thing)
        self.by_mouse = True
        self.going_home = False
        if self.climbing:
            self.keys.append("space")
        elif self.me is self.robot and thing is self.nets["blue"]:
            # he drives home and shoots
            self.going_home = self.time
            self._aim = (206, self.robot.y)
        elif self.me is self.robot and thing is self.towers["blue"]:
            self._aim = (TOWER["blue"], 162)

    def at_tower(self):
        return abs(self.robot.x - TOWER["blue"]) < 32 and self.robot.y < 180

    # ---- the climb

    def climb(self):
        me = self.robot
        self.me = None
        self._aim = None
        self.climbing = True
        self.point()
        self.here.remove()
        self.tip.show()
        self.net_tip.show()
        self.you.alpha = 0
        self.nets["blue"].lit = False
        self.towers["blue"].lit = self.towers["blue"].clicks = False
        me.up = 0.1
        me.vx = me.vy = 0
        yield me.glide(TOWER["blue"], 160, 0.25)
        self.run(self.shoot(me))
        me.face = "north"
        self.call("Keep clicking!" if self.by_mouse else "Keep pressing Space!")
        key = Key("click" if self.by_mouse else "space", me.x + 62, me.y - 20, scale=1.8)
        self.keys = []
        for bar in BARS:
            low = me.up
            while me.up < bar:
                pushes = self.keys.count("space") + self.keys.count("up")
                slips = self.keys.count("left") + self.keys.count("right") + self.keys.count("down")
                if pushes:
                    key.pop(1.3)
                push = 3.4 * pushes - 5 * slips + (0.12 if self.held("space") or self.mouse_down else 0)
                self.keys = []
                me.up = clamp(me.up + push, low, bar)
                me.z = me.up
                key.y = me.y - 20 - me.up
                yield
            self.reach(me)
        key.remove()
        self.call("You're at the top!", "Your team plays until the time is up.")
        self.ring(TOWER["blue"])
        self.burst("confetti", me, 24)
        self.cheer("blue")

    def red_climbs(self, robot):
        while not robot.drive_to(TOWER["red"], 176):
            yield
        robot.up = 0.1
        yield robot.glide(TOWER["red"], 160, 0.3)
        yield from self.shoot(robot)
        robot.vx = robot.vy = 0
        robot.face = "north"
        for bar in BARS[:self.high]:
            while robot.up < bar:
                robot.up = min(bar, robot.up + 0.15)
                robot.z = robot.up
                yield
            self.reach(robot)
        self.red_is_up = True

    def ring(self, x):
        """The bell at the top of the tower."""
        for i in range(3):
            self.after(i * 0.22, self.sound, "win" if i == 0 else "right")
            self.after(i * 0.22, self.burst, "stars", (x, 66), 6)

    def reach(self, robot):
        """It hangs from the next bar now."""
        if robot.side == "blue":
            self.score += BAR_POINTS
            self.sound("right")
        else:
            self.theirs += BAR_POINTS
        robot.pop(1.15)
        self.float("+%d" % BAR_POINTS, robot, "good" if robot.side == "blue" else "plain")

    # ---- year two: he decides what the robot does by itself

    def put_cones(self):
        cone = self.player(SPOTS[0][0], SPOTS[0][1], "cone", 190, z=14, scale=1.4, lit=True)
        self.you.alpha = 0
        tip = KeyPlate("space", "Here", cone, 0, 75)
        while len(self.cones) < 3:
            n = len(self.cones) + 1
            self.call("Move the cone and press Space." if n == 1 else "Now cone %d of 3." % n,
                      "Put it where the pineapples are, and your robot gets them." if n == 1 else "Put it where more pineapples are.")
            cone.x, cone.y = SPOTS[n - 1]
            self.keys = []
            self.clicked = None
            # when he does nothing for a while, it stays where it is
            yield self.until(lambda: "space" in self.keys or self.clicked, 14)
            x, y = self.clicked[:2] if self.clicked else (cone.x, cone.y)
            down = Actor("cone", clamp(x, 150, 490), clamp(y, 164, 252))
            down.pop()
            down.number = Words(str(n), down.x, down.y - 34, 2)
            self.cones.append(down)
            self.sound("drop")
        tip.remove()
        cone.remove()
        self.me = None
        self.call()
        yield 0.5

    def follow_cones(self):
        """It goes from cone to cone, comes home and shoots, and then it's his."""
        me = self.robot
        self.call("Watch your robot drive by itself.")
        for cone in self.cones:
            late = self.time + 3
            while not me.drive_to(cone.x, cone.y) and self.time < late:
                yield
            cone.number.remove()
            cone.remove()
        yield from self.bring_home(me)
        self.call()
        self.banner("Now you drive!", None, 1.4)

    # ---- years three and four: a net only counts while it's lit

    def take_turns(self):
        on = "blue"
        turns = 0
        while not self.endgame:
            self.dark = other(on)
            for side, one in self.nets.items():
                one.lit = side == on
                one.tint = None if side == on else "#6c6c7c"
            self.sound("page")
            turns += 1
            if on == "blue" and self.said and self.said[:4] == "Wait":
                # it's lit up now
                self.said = None
                self.call()
            if turns < 5:
                if on == "red":
                    full = len(self.robot.carrying) >= self.robot.load
                    self.tell("Your net is dark. Wait next to it." if full else "Your net is dark. Get more %s." % self.pieces, "Nothing counts until it's lit up again.", 4)
                elif turns > 1:
                    self.tell("Your net is lit up. Throw them in!", None, 3)
                else:
                    self.tell("A net only counts while it's lit up.", "The two nets take turns.", 4)
                # so no other line comes over this one
                self.asked = self.time + 4
            left = TURN[on]
            while left > 0 and not self.endgame:
                left -= self.dt
                self.nets[on].bar = left / TURN[on]
                self.wait.alpha = 0 if on == "blue" else 1
                self.wait.text = "Wait %d" % (int(left) + 1)
                yield
            self.nets[on].bar = None
            on = other(on)
        self.wait.remove()
        self.dark = None
        for one in self.nets.values():
            one.lit = False
            one.tint = None

    # ---- year four: he's the captain and picks two robots, and red gets the rest

    def pick_partners(self):
        self.call("Pick two robots for your team.", "The arrows go left and right. Red gets the other three.")
        row = self.row = []
        for i, (name, words, best) in enumerate(shuffled(OTHERS)):
            robot = Actor(name + "-red", 246 + 64 * i, 236 if i % 2 else 204, name=name, best=best, speed=HELP[4],
                          face="south", clicks=True)
            robot.say(words, None)
            row.append(robot)
        at = 2
        # the key hangs under the robot, so it's never in front of the words
        tip = KeyPlate("space", "Pick", row[at], side="under")
        while len(row) > 3:
            for robot in row:
                robot.lit = robot is row[at]
            tip.who = row[at]
            self.keys = []
            self.clicked = None
            yield self.until(lambda: self.keys or self.clicked, 20)
            if not self.keys and not self.clicked:
                # when he does nothing for a while, he gets this one
                self.keys = ["space"]
            chosen = self.clicked[2] if self.clicked else None
            if "left" in self.keys:
                at = max(0, at - 1)
            if "right" in self.keys:
                at = min(len(row) - 1, at + 1)
            if "space" in self.keys:
                chosen = row[at]
            if chosen in row:
                row.remove(chosen)
                at = min(at, len(row) - 1)
                chosen.picture = chosen.name + "-blue"
                chosen.pop(1.3)
                self.line_up(chosen, "blue", ROWS[0] if len(row) == 4 else ROWS[2])
                self.sound("right")
        tip.remove()
        self.call()
        for robot, y in zip(row, ROWS):
            self.line_up(robot, "red", y)
        yield 1

    def line_up(self, robot, side, y):
        robot.lit = robot.clicks = False
        robot.hush()
        self.join(robot, side)
        for what, value in robot.best.items():
            setattr(robot, what, value)
        robot.glide(START[side], y, 0.8)
