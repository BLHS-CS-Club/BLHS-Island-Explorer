"""A robotics match: three robots against three, and everybody wants the same ducks."""
import random

from minigame import Actor, Game, Key, Words, clamp, people, pictures, shuffled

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
    ("silver", "Drives fast", {"speed": 155}),
    ("green", "Carries 4 at a time", {"load": 4}),
    ("purple", "Scores right away", {"aim": 0.1}),
    ("black", "Never drops anything", {"heavy": True}),
    ("gold", "Bumps the other team", {"blocks": True}),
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
MATCH = 70
CLIMB = 20
# in years three and four the nets take turns, this many seconds each
TURN = 10
# when the golden duck comes in, and how many points it is
GOLD = 42
GOLD_POINTS = 5

# for each year: how fast red's robots drive, how many they carry, how many seconds they take to aim,
# and how many bars one of them climbs
RED = {1: (120, 3, 1.1, 2), 2: (145, 3, 0.7, 2), 3: (165, 3, 0.5, 2), 4: (155, 4, 0.5, 2)}
# who plays: the robots on his team, then red's. in year four he picks
TEAMS = {1: (("silver",), ("black", "purple")), 2: (("silver",), ("black", "purple")),
         3: (("silver", "green"), ("black", "purple", "gold")), 4: ((), ())}
# how fast the ones on his team drive
HELP = 70
# how many ducks his robot carries, and how many seconds until one that went in is back on the floor
LOAD = 4
BACK = 5
# how many rows of four there are at the start
DUCKS = {1: 3, 2: 4, 3: 5, 4: 5}
# how many he has to score himself for the first star, which is for everybody who tries, and how many for the last one
FEW = {1: 5, 2: 5, 3: 3, 4: 2}
MANY = {1: 30, 2: 35, 3: 25, 4: 20}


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


class Match(Game):
    title = "The match"
    controls = [("arrows", "drive"), ("space", "throw"), ("click", "the floor to drive, the net to throw")]
    sides = ("Blue", "Red")
    goals = {year: ("Score %d %s yourself" % (FEW[year], PIECES[year][1].split()[-1]), "Win the match", "Score %d %s yourself" % (n, PIECES[year][1].split()[-1]))
             for year, n in MANY.items()}
    bounds = (60, 158, 580, 254)
    walls = [(60, 138, 98, 58), (482, 138, 98, 58)]

    def __init__(self, level=1, **more):
        super().__init__(level, **more)
        self.scene = this_year("arena", level)
        self.piece, self.pieces = PIECES[level]
        self.how = "You drive the blue robot. Pick up %s and throw them into the blue net. The team with more points wins." % self.pieces
        self.school = SCHOOL[level]
        # in these years he has something to pick first, so nobody says go before that
        self.own_start = level in (2, 4)

    def start(self):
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
        self.taught = False
        self.moved = False
        self.by_mouse = False
        self.climbing = False
        self.red_is_up = False
        self.endgame = False
        self.dark = None
        for side, names in zip(("blue", "red"), TEAMS[self.level]):
            rows = ROWS if len(names) == 3 else (ROWS[0], ROWS[2])
            for name, y in zip(names, rows):
                robot = Actor(name + "-" + side, START[side], y, speed=HELP)
                self.join(robot, side)
                robot.tint = "#8f8f9c"
        if self.level < 4:
            self.lay_ducks()
        self.goal(0, FEW[self.level])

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
            robot.speed, robot.load, robot.aim, self.high = RED[self.level]

    # ---- the match

    def play(self):
        me = self.robot
        if self._acting:
            # behind the start sign he has the field to himself
            if not self.ducks:
                self.lay_ducks()
            self.me = me
            self.run(self.lesson())
            return
        if self.level == 2:
            yield from self.put_cones()
        if self.level == 4:
            yield from self.pick_partners()
            self.lay_ducks()
            self.banner("Go!", None, 1)
        if self.level == 1:
            # he has the field to himself until he has scored
            self.me = me
            self.run(self.lesson())
            yield self.until(lambda: self.scored, 25)
        self.sound("whoosh")
        for robot in self.robots[1:]:
            robot.tint = None
            robot.hop(8)
        minds = {r: self.run(self.block(r) if r.blocks else self.think(r)) for r in self.robots[1:]}
        if self.level == 2:
            yield from self.follow_cones()
        self.me = me
        self.clock = MATCH
        self.after(8, self.wonder)
        if self.level > 2:
            self.run(self.take_turns())
        self.run(self.golden())
        yield self.until(lambda: self.clock <= CLIMB)

        self.endgame = True
        self.banner("Climb!", None, 1.4)
        self.sound("win")
        tower = self.towers["blue"]
        tower.lit = tower.clicks = True
        self.point(tower)
        self.call("Drive to the blue tower.", "Climbing to the top is worth %d points." % (BAR_POINTS * len(BARS)))
        yield self.until(lambda: self.clock <= 14)

        climber = [r for r in self.robots if r.side == "red" and not r.blocks][0]
        self.cancel(minds[climber])
        self.run(self.red_climbs(climber))
        yield self.until(lambda: self.clock <= 0)

        won = self.score > self.theirs
        if won and self.scored:
            self.earn(2)
        self.cheer("blue" if won else "red")
        title = "Blue wins!" if won else "Red wins." if self.theirs > self.score else "It's a tie!"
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
        self.call(text, sub)
        self.after(seconds, self.call)

    def lesson(self):
        """An arrow over the next duck until he has a few, and then over his net. The line on top says the same."""
        me = self.robot
        key = Key("right", me.x + 44, me.y - 12, scale=1.6)
        at = None
        while not self.scored and not self.endgame:
            full = len(me.carrying) >= 3
            then = self.nets["blue"] if full else self.closest(me)
            if then is not at:
                at = then
                self.point(at)
                if not self._acting:
                    if full:
                        self.call("Throw them into the blue net!", "Click the net." if self.by_mouse else "Press Space when you're close to it.")
                    else:
                        self.call("Drive over the ducks to pick them up!")
            if not key.gone and abs(me.x - START["blue"]) + abs(me.y - ROWS[1]) > 14:
                key.remove()
            yield 0.1
        key.remove()
        if not self.endgame:
            self.point()
            self.call()

    def golden(self):
        """Halfway through, somebody throws in a golden duck, and everybody wants it."""
        yield self.until(lambda: self.clock <= GOLD)
        self.sound("win")
        gold = Actor("gold-duck", 320, 120, z=70, worth=GOLD_POINTS, lit=True)
        self.point(gold)
        yield gold.toss(320, 210, 1.1, 60)
        self.burst("stars", gold, 16)
        self.float("+%d" % GOLD_POINTS, gold, "good")
        self.ducks.append(gold)
        yield self.until(lambda: gold not in self.ducks, 8)
        if not self.endgame:
            self.point()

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
        if not self.moved and me.vx ** 2 + me.vy ** 2 > 400:
            self.moved = True
        if self.endgame and self.at_tower() and not me.busy:
            self.run(self.climb())
            return
        ready = bool(me.carrying) and self.home(me) and self.dark != "blue"
        if self.arrows != (0, 0) or self.mouse_down and self._steers:
            self.going_home = False
        if self.going_home and (ready or not me.carrying):
            self.going_home = False
            if ready:
                self.run(self.shoot(me))
        elif self.going_home:
            self._aim = (206, me.y)
        me.lit = "space" if ready and not self.taught else True
        net = self.nets["blue"]
        net.lit = ready or self.dark == "red"

    # ---- what every robot can do

    def pick_up(self, robot):
        for duck in self.ducks:
            if duck.near(robot, 26):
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
            self.taught = self.taught or self.home(robot)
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
            yield duck.toss(robot.x + short, clamp(robot.y + random.randint(-14, 14), 164, 250), 0.5, 50)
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
        few, most = FEW[self.level], MANY[self.level]
        if self.scored in (few, most):
            self.earn(1 if self.scored == few else 3)
        if self.scored < most:
            self.goal(self.scored, few if self.scored < few else most)
        else:
            self.goal(0, 0)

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
            x = clamp(slow.x + random.choice([-1, 1]) * random.randint(34, 60), 160, 480)
            self.run(self.land(duck, x, clamp(slow.y + random.randint(-30, 30), 164, 250), 0.45, 30))

    def cheer(self, side):
        for i, fan in enumerate(self.fans[side] + (self.crowd if side == "blue" else [])):
            self.after(i % 4 * 0.1, self.every, 0.4, fan.hop, 14)

    # ---- robots that drive themselves

    def closest(self, robot):
        best, least = None, 1e9
        for duck in self.ducks:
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

    def bring_home(self, robot):
        x = START[robot.side] + random.randint(-24, 10)
        # once the climbing starts they leave the way to the tower open
        y = random.randint(230 if self.endgame else 190, 252)
        late = self.time + 4
        while not robot.drive_to(x, y) and self.time < late:
            yield
        ready = self.time + robot.aim
        while self.time < ready or self.dark == robot.side:
            robot.drive(0, 0)
            yield
        if self.home(robot):
            self.run(self.shoot(robot))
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
        if key == "space" and self.me is me and me.carrying and not me.busy:
            self.run(self.shoot(me))

    def click(self, x, y, thing):
        self.clicked = (x, y, thing)
        self.by_mouse = True
        self.going_home = False
        if self.climbing:
            self.keys.append("space")
        elif self.me is self.robot and thing is self.nets["blue"]:
            # he drives home and shoots
            self.going_home = True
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
                pushes = self.keys.count("space")
                if pushes:
                    key.pop(1.3)
                push = 2.4 * pushes + (0.07 if self.held("space") or self.mouse_down else -0.015)
                self.keys = []
                me.up = clamp(me.up + push, low, bar)
                me.z = me.up
                key.y = me.y - 20 - me.up
                yield
            self.reach(me)
        key.remove()
        self.call()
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
        self.call("Put 3 cones where your robot should drive.", "It comes back and scores by itself.")
        cone = self.player(300, 222, "cone", 190, z=14)
        cone.lit = "space"
        while len(self.cones) < 3:
            self.keys = []
            self.clicked = None
            yield self.until(lambda: "space" in self.keys or self.clicked)
            x, y = self.clicked[:2] if self.clicked else (cone.x, cone.y)
            down = Actor("cone", clamp(x, 150, 490), clamp(y, 164, 252))
            down.pop()
            down.number = Words(str(len(self.cones) + 1), down.x, down.y - 34, 2)
            self.cones.append(down)
            self.sound("drop")
        cone.remove()
        self.me = None
        self.call()
        yield 0.5

    def follow_cones(self):
        """It goes from cone to cone, comes home and shoots, and then it's his."""
        me = self.robot
        self.tell("Your robot drives itself now.", None, 3)
        for cone in self.cones:
            late = self.time + 3
            while not me.drive_to(cone.x, cone.y) and self.time < late:
                yield
            cone.number.remove()
            cone.remove()
        yield from self.bring_home(me)
        self.banner("Now you drive!", None, 1.4)

    # ---- years three and four: a net only counts while it's lit

    def take_turns(self):
        self.tell("A net only counts while it's lit up.")
        on = "blue"
        while not self.endgame:
            self.dark = other(on)
            for side, one in self.nets.items():
                one.lit = side == on
                one.tint = None if side == on else "#6c6c7c"
            self.sound("page")
            left = TURN
            while left > 0 and not self.endgame:
                left -= self.dt
                self.nets[on].bar = left / TURN
                yield
            self.nets[on].bar = None
            on = other(on)
        self.dark = None
        for one in self.nets.values():
            one.lit = False
            one.tint = None

    # ---- year four: he's the captain and picks two robots, and red gets the rest

    def pick_partners(self):
        self.call("Pick two robots.", "Red gets the other three.")
        row = self.row = []
        for i, (name, words, best) in enumerate(shuffled(OTHERS)):
            robot = Actor(name + "-red", 236 + 56 * i, 250 if i % 2 else 190, name=name, best=best, speed=HELP,
                          face="south", clicks=True)
            robot.say(words, None)
            row.append(robot)
        at = 2
        # the key stands under the robot, so it's never in front of the words
        key = Key("space", 0, 0, scale=1.4)
        while len(row) > 3:
            for robot in row:
                robot.lit = robot is row[at]
            key.x = row[at].x
            key.y = row[at].y + 24
            self.keys = []
            self.clicked = None
            yield self.until(lambda: self.keys or self.clicked)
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
        key.remove()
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
