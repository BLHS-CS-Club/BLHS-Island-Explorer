"""Soccer, the first year. Tryouts on the cliff: Thor bends the ball past three goalkeepers, the C team's, the JV's and varsity's, while the sun goes down."""
import math
import random

from minigame import Actor, Ball, Board, KeyPlate, Line, Words, clamp, distance, people, pictures

from pitch import Soccer, Trail, opens, ring

# measured on the painting (places12.py): the posts, the bar, the line the goal stands on, and where the sky ends
LEFT, RIGHT, BAR, LINE, HORIZON, SUN = 155, 485, 66, 184, 104, 392
TOP = LINE - BAR
SPOT = 268                                              # where he kicks from
FLIGHT = 1.45                                           # how long the ball flies when he's in a hurry, and GRAVITY goes with it
GRAVITY = 260
EDGE = 12                                               # so close to a post he can bend it, and never past it
WATCH = 0.17                                            # so long after the first jump everything stands still, until he has bent the ball
BEND, MOST, RISE = 640, 135, 100                        # how hard he can bend it, and how fast it goes to the side or up at the most
ROOF = 101                                              # the portable's roof, where the bad ones end up
SUNS = 47                                               # every picture of the sun is two rows deeper in the water
SEA = 351, 89, 317.5, 195                               # how big the moving water is, and where it lies
BELLS = ((LEFT + 30, 90), (RIGHT - 30, 90))             # where the two bells hang, and how high
pictures("sun.png", 94, 94, " ".join("sun_%d" % i for i in range(SUNS)))
pictures("goal_net.png", 339, 123, " ".join("net_%d" % i for i in range(21)), whole=True)
for day in ("gold", "rose", "blue"):
    pictures("sea_%s.png" % day, SEA[0], SEA[1], " ".join("sea_%s_%d" % (day, i) for i in range(4)), whole=True)
# the three goalkeepers, nine pictures each: ready, a bit lower, knees bent, off he goes, three in the air, coming down and on the grass
pictures("keepers.png", 104, 66, ["keep_%s_%d" % (who, n) for who in ("c", "jv", "varsity") for n in range(9)], whole=True)
HAT = -58                                               # how high up the gull sits on him
GLOVES = 40                                             # how far his gloves are ahead of him in the air
PAST, LAST = 100, 300                                   # the last kick: this much for every goalkeeper it gets past, and this much for the goal
BEFORE, SLOW = 0.6, 0.4                                  # how long before the ball they jump then, and how fast the game goes meanwhile
people("boy-gray-jersey boy-teal-sweater boy-red-hair boy-green-hoodie boy-hoodie boy-backpack boy-teal-shirt boy-blond-letterman")

# who's in the goal, after how many seconds he jumps, how long the ball flies, how far his hands get, how much further he gets when he stretches, and what he says when it's in
KEEPERS = {
    "C team": ("keep_c", 0.4, 1.85, 26, 0, ["I blinked.", "Was that in?", "My glove came off."]),
    "JV": ("keep_jv", 0.5, 1.7, 30, 0, ["That curved.", "Wind.", "How?"]),
    "Varsity": ("keep_varsity", 0.65, 1.6, 30, 34, ["Okay.", "Again.", "Hm."]),
}
LIGHT = {"gold": ((255, 255, 255), 0.45), "rose": ((236, 204, 214), 0.4), "blue": ((174, 186, 226), 0.3)}
INSIDE = ["We're in class.", "Again?", "That's three.", "There's a test in here.", "Can you guys aim?"]


class Tryouts(Soccer):
    title = "Tryouts"
    how = "You're trying out for the soccer team. Kick the ball past the goalkeeper. The more points you get, the better your team."
    controls = [("arrows", "aim, then turn the ball in the air"), ("space", "kick"), ("mouse", "click to kick, then move it to turn the ball")]
    arrows_by = "mouse"
    goals = (1100, 4000, 6800)
    school = "Girls and boys each have a varsity, a JV and a C team, and varsity is the best one."
    backs = [("cliff_gold", -42, 0), ("cliff_rose", -42, 0), ("cliff_blue", -42, 0)]
    sounds_like = "field"

    def start(self):
        for one in ("cliff_rose", "cliff_blue"):
            self.fade(one, 0, 0)
        self.sun = Actor("sun_4", SUN, HORIZON, layer="floor", joint="bottom", shadow=False)
        # the same water three times, one for every light
        self.seas = [Actor("sea_%s_0" % day, SEA[2], SEA[3], layer="floor", shadow=False, day=day, alpha=1 if day == "gold" else 0) for day in ("gold", "rose", "blue")]
        self.ship = Actor("far_ship", 540, SEA[3] + 1, z=SEA[3] - HORIZON - 17, layer="floor", shadow=False)
        self.at_sea = self.overs = 0
        self.cast = Actor("goal_shade", 320, LINE, layer="floor", joint="top", shadow=False)
        self.net, self.goal = Actor("net_0", 320, LINE - 1, shadow=False), Actor("goal", 320, LINE, shadow=False)
        self.bells = [Actor("bell", x, LINE + 1, z=LINE - BAR - 12, joint="top", shadow=False) for x, z in BELLS]
        self.gull = Actor("gull-standing", 262, BAR - 4, shadow=False, away=0)
        self.thor = Actor("thor", 292, SPOT + 12, face="north-east")
        self.ball = Ball("soccer_ball", 320, SPOT, gravity=GRAVITY, springy=0.5)
        self.trail = Trail()
        # the two ways the ball can turn, before the first goalkeeper jumps
        self.turns = [(way, [Line([], color, wide, layer="air") for color, wide in (("#2a1630", 7), ("#ffe14d", 3))], KeyPlate(None, "", None, 320 + 112 * way, 132)) for way in (-1, 1)]
        # a dark ring under the bright one, so it's there in front of the sun and in the blue hour too
        self.under, self.ring = ring(15, "#2a1630", 6), ring(15, "#ffe14d", 3)
        self.ring.x, self.ring.y, self.ring.layer = 320, LINE - 50, "air"
        self.keepers = []
        self.keeper = self.comes_in("C team", 470, 192)
        self.keeper.until = 99                          # he's down there with his shoe
        self.keeper.picture = "keep_c_2"
        self.boys = [Actor(who, 526 + 26 * i, 206 + 8 * (i % 2), face="south-west") for i, who in enumerate(("boy-green-hoodie", "boy-hoodie", "boy-backpack", "boy-teal-shirt"))]
        self.bottles = [Actor("water", 514 + 15 * i, 232 + 5 * (i % 2), scale=0.7) for i in range(7)]
        self.team, self.wall, self.roof, self.inside = None, [], [], []
        self.state, self.early, self.wide = "ready", 0, 0
        self.kicks = self.hits = self.pull = self.lift = self.caught = 0
        self.runs, self.leans, self.side = False, 320, 0
        # the key he needs next, right next to the ball
        self.tip = KeyPlate(None, "", None, 320, SPOT)
        self.shade(self.thor, *self.boys, lean=0.09, sun=SUN)
        self.ring_lies()
        # the old fence with the fishing nets stands between him and us
        for one, x in (("fence_left", 66), ("fence_right", 589)):
            Actor(one, x, 342, shadow=False)
        Actor("lantern_post", 136, 238, shadow=False)
        Actor("lantern", 538, 343, z=66, shadow=False)

    # ---- the three goalkeepers

    def comes_in(self, team, x, y):
        k = Actor(KEEPERS[team][0] + "_0", x, y, look=KEEPERS[team][0], until=0, going=0, was=(x, y), there=None, jumps=0, beaten=False)
        self.keepers.append(k)
        self.shade(k, lean=0.09, sun=SUN)
        return k

    def are_ready(self):
        """They never stand still. They bounce on their toes, and on the way to somewhere they hop."""
        for k in self.keepers:
            if self.time < k.until or k.gone:
                continue
            goes, k.was = abs(k.x - k.was[0]) > 0.4, (k.x, k.y)
            k.z = 6 * abs(math.sin(self.time * 13)) if goes else 0
            k.picture = k.look + "_%d" % ((2 if goes else 1) * (int(self.time * (6.5 if goes else 2.6)) % 2))

    def play(self):
        # he isn't there yet, so the first one always goes in
        self.keeper.say("Wait, my shoe.", None)
        for one in ("cliff_rose", "cliff_blue"):
            self.fade(one, 0, 0)
        self.job("Kick the ball into the goal!", "The arrows aim, and Space kicks")
        yield self.until(lambda: self.hits)
        self.job()
        yield 0.5
        self.keeper.hush()
        self.keeper.until = 0
        yield self.keeper.glide(320, LINE + 2, 0.5)
        yield from self.first_bend()
        self.clock = 80
        self.line()
        self.news("Ring a corner bell for more points", 3)
        for one in self.bells:
            one.pop(1.5)
            one.wiggle()
        yield self.until(lambda: self.before(59))
        # rose, and a wall of three
        self.gets("rose")
        yield from self.next_one("JV")
        yield 1.4
        self.wall = [Actor(who, -120 + x, 224, face="north", place=x) for who, x in (("boy-gray-jersey", -28), ("boy-teal-sweater", 0), ("boy-red-hair", 28))[:3 if self.lost_rounds < 2 else 2]]
        self.shade(*self.wall, lean=0.09, sun=SUN)
        self.side = 1
        self.walls_move()
        self.news("Go around the wall or over it", 3)
        self.after(7, self.gull_sits_on_him)
        yield self.until(lambda: self.before(37))
        yield from self.the_bar()
        self.gets("blue")
        yield from self.next_one("Varsity")
        self.news("Kick it while it rolls", 3)
        self.runs = True

    def first_bend(self):
        """The first one who jumps. Everything stands still until he has found the key that bends the ball."""
        self.lesson = True
        self.stands("C team")
        self.job(*("The mouse turns the ball in the air", "Kick, and move it to a side when he jumps") if self.by_mouse else
                 ("An arrow turns the ball in the air", "Kick, and hold one when he jumps"))
        yield self.until(lambda: self.hits > 1 or self.caught > 2)
        self.lesson = False
        self.caught = 0
        self.job("When he jumps, turn the ball away")
        yield 2

    lesson, frozen, open_way, carried = False, None, 1, False
    name_plate = None
    clean = jumped_at = ready_at = 0

    def gets(self, day):
        """The light changes in three seconds."""
        self.fade("cliff_" + day, 1, 3)
        self.day, self.since = day, self.time

    day, since, playing = "gold", 0, False

    def line(self):
        """Which team he's playing for right now, and how many points are missing."""
        self.playing = True
        n = len([g for g in self.goals if self.score >= g])
        if n > 2:
            self.job("You're good enough for varsity!", "%d points" % self.score)
        else:
            self.job("Score goals to make %s" % ("the C team", "JV", "varsity")[n], "%d of %d points" % (self.score, self.goals[n]))

    def walls_move(self):
        """They stand in front of one side of the goal, and he takes care of the other one."""
        self.side = -self.side
        self.leans = 320 - 60 * self.side
        for one in self.wall:
            one.glide(320 + 74 * self.side + one.place, 224, 0.7)

    def next_one(self, team):
        """The next goalkeeper comes in, and Thor keeps on kicking."""
        self.team = None
        self.whistle()
        old, self.keeper = self.keeper, self.comes_in(team, 660, LINE + 8)
        old.until = 0
        old.glide(-60, LINE + 8, 0.9)
        self.after(1, old.remove)
        yield self.until(lambda: self.state != "flies")
        self.keeper.glide(320, LINE + 2, 0.6)
        yield 0.6
        self.caught = 0
        self.stands(team)

    def lose(self, points):
        """Only a kick he didn't aim costs something, the first one little and a row of them a lot. A star he has stays his."""
        kept = max([0] + [g for g in self.goals if self.score >= g])
        lost = min(points, int(self.score - kept))
        self.score, self.streak = int(self.score - lost), 0
        self.float("Too early, the ring is big" + (" -%d" % lost if lost > 0 else ""), (self.thor.x, SPOT - 74), "bad")

    def stands(self, team):
        who, self.waits, self.flies_for, self.reach, self.further, self.lines = KEEPERS[team]
        # after a lost round the ball has more time and the gloves are smaller
        self.flies_for += 0.12 * self.lost_rounds
        self.reach *= 1 - 0.12 * self.lost_rounds
        self.team, self.jumped = team, None
        if not self.wall:
            self.leans = 320
        self.name_plate = Words("%s goalkeeper" % team, 320, LINE + 17, 2, "#ffe9a8", plate=True)
        self.after(1.6, self.name_plate.remove)
        self.sound("whistle")

    def dive(self):
        """He jumps where the ball is going right now, so whoever bends it after that gets it past him."""
        left = max(0.1, self.lands - self.time)
        x, z = self.heads()
        k, far = self.keeper, clamp(x - self.keeper.x, -150, 150)
        # nothing stands in front of the jump
        if self.name_plate:
            self.name_plate.remove()
        self.jumped, self.jumped_at = (k.x + far, clamp(z, 0, 92)), self.time
        # the other side is free now
        self.open_way = (-1 if far > 0 else 1) if abs(far) > 20 else 1 if far > 0 else -1
        k.until = self.time + max(0.5, left + 0.3)
        if abs(far) > 20:
            self.throws_himself(k, far, self.jumped[1], left)
        elif z > 40:
            k.picture = k.look + "_0"
            k.jump(z - 34, 0.6)
        else:
            k.picture = k.look + "_2"
        if self.further and abs(far) > 20:
            self.after(0.36, self.stretch, k, 1 if far > 0 else -1)
        self.after(max(0.5, left + 0.3), self.stands_up, k)

    def throws_himself(self, k, far, z, left):
        """Off he goes with both gloves ahead, and he hangs there until the ball is there."""
        k.flip = far < 0
        k.toss(k.x + max(0, abs(far) - GLOVES) * (-1 if k.flip else 1), k.y, min(0.32, left), high=8, z=max(0, z - 12))
        if self.gull.on is k:
            k.attach(self.gull, 8, -33)
        self.run(self.diving(k, left))

    def diving(self, k, left):
        k.picture = k.look + "_3"
        yield 0.1
        gone = 0.1
        while gone < left + 0.03 and not k.beaten:
            if self.frozen:
                yield
                continue
            # his legs kick in the air
            k.picture = k.look + "_%d" % (4 + int((gone - 0.1) / 0.11) % 3)
            yield
            gone += self.dt
        k.picture = k.look + "_7"
        k.toss(k.x + (-6 if k.flip else 6), k.y, 0.11, z=0)
        yield 0.11
        if self.time < k.until or k in self.three:
            k.picture = k.look + "_8"
            self.burst("dust", k, 4)

    def stretch(self, k, way):
        """The good one gets a bit further while he's in the air, but only the way he jumped."""
        if self.state != "flies" or k is not self.keeper:
            return
        x, z = self.heads()
        far = clamp((x - self.jumped[0]) * way, 0, self.further) * way
        if far:
            self.sound("cloth")
            self.jumped = self.jumped[0] + far, clamp(z, 0, 96)
            k.glide(k.x + far, LINE + 2, 0.16)
            k.z = max(0, self.jumped[1] - 12)

    def stands_up(self, k):
        if self.state == "flies" and not self.three:
            # the ball isn't there yet
            self.after(0.1, self.stands_up, k)
        elif not k.gone and k is self.keeper:
            k.flip = False
            if self.gull.on is k:
                k.attach(self.gull, 0, HAT)
            k.glide(320 + clamp(self.leans - 320, -40, 40), LINE + 2, 0.22)

    # ---- only the bar counts

    def the_bar(self):
        """Four balls, a lot of wind, and all of them want to hear the bar."""
        self.side, self.team = 0, None
        for one in self.wall:
            one.glide(560 + one.place, 236, 0.8)
        yield self.until(lambda: self.state != "flies")
        self.whistle(2)
        k = self.keeper
        k.until, k.flip = 0, False
        k.glide(470, 214, 0.6)
        k.say("Water break.", 1.4)
        self.windy = True
        self.job("Hit the crossbar while the wind blows!")
        self.waits_for(0)
        self.mark = ring(12, "#ff9a4d", 3)
        self.mark.x, self.mark.y, self.mark.layer = 320, BAR, "air"
        n = self.kicks
        yield self.until(lambda: self.kicks >= n + 4 and self.state != "flies" or self.before(22))
        self.mark.remove()
        self.mark, self.windy = None, False
        for one in self.wall:
            one.glide(760, 236, 1)
            self.after(1.1, one.remove)
        self.wall = []
        self.line()

    windy, mark = False, None

    # ---- the ball

    def heads(self, y=LINE):
        """Where the ball is going to be when it gets there, if nobody bends it any more."""
        b = self.ball
        if self.frozen:
            return self.frozen[4]
        x, y, z = b.later(max(0, (y - b.y) / b.vy) if b.vy else 0)
        return x, max(3, z)

    def kick(self):
        if self.state != "ready":
            # whoever kicks at the air gets a bigger ring for the next ball
            self.hurry = min(4, self.hurry + 1)
            return
        self.state, self.kicks = "flies", self.kicks + 1
        self.carried = False
        x, z = self.ring.x, LINE - self.ring.y
        if not self.hits:
            x, z = clamp(x, LEFT + 60, RIGHT - 60), clamp(z, 14, TOP - 40)
        if self.lesson:
            # a bit to one side, so he has to jump and the other side is free
            x, z = 320 + clamp(abs(x - 320), 50, 80) * (1 if x > 320 else -1), clamp(z, 34, 70)
        self.rushed = self.wide > 0.25 and self.hits > 0 and not self.lesson
        if self.rushed:
            # the ring was still big, so it goes anywhere, and that's over the bar
            self.help = max(-0.35, self.help - 0.2)
            x += random.choice([-1, 1]) * 120 * self.wide
            z = TOP + 24 + random.uniform(20, 60) * self.wide
            self.in_a_row += 1
            self.lose(min(150, 50 * self.in_a_row))
        else:
            self.in_a_row = 0
        if self.windy:
            self.gust = random.choice([-1, 1])
            z += self.gust * random.uniform(14, 26)
        # somebody it goes badly for has a slower ball. It's as high as a fast one
        self.long = self.flight if self.three else FLIGHT if self.rushed or not self.team and not self.windy else self.flies_for + 0.3 * max(0, self.help)
        if not self.three:
            self.ball.gravity = GRAVITY * (FLIGHT / self.long) ** 2
        self.ball.send(x, LINE, self.long, z)
        self.lands, self.kicked, self.jumped, self.pull, self.lift = self.time + self.long, self.time, None, 0, 0
        # the arrow he still holds from aiming doesn't bend it
        self.free = [not self.arrows[0], not self.arrows[1]]
        self.from_there = self.mouse
        self.thor.face = "north"
        self.thor.play("kick")
        self.sound("kick")
        self.burst("dust", self.ball, 5)
        self.freeze(0.04)
        for one in self.wall:
            if self.side:
                one.jump(24, 0.8)

    flight, gust, from_there = FLIGHT, 1, None
    flies_for, long, in_a_row = 1.85, FLIGHT, 0

    def bend(self, dt):
        """The arrow keys pull it to one side, up or down, and with the mouse it goes where the mouse is."""
        way = [0, 0]
        for i in (0, 1):
            self.free[i] = self.free[i] or not self.arrows[i]
            way[i] = self.arrows[i] if self.free[i] else 0
        if not self.arrows[0] and not self.arrows[1] and self.mouse and self.from_there and (self.mouse[0] - self.from_there[0]) ** 2 + (self.mouse[1] - self.from_there[1]) ** 2 > 60:
            # at the end it goes where the mouse is right away, because there's always another one in the way
            x = self.heads(max([k.y for k in self.three if k.y < self.ball.y - 2] or [LINE]))[0]
            way = [clamp((self.mouse[0] - x) / 24, -1, 1), clamp((self.mouse[1] - LINE + self.heads()[1]) / 24, -1, 1)]
        if not self.hits:
            return
        if self.carried:
            # the first time a short press is enough
            way[0] = self.open_way
        most = MOST * (1 if self.three else FLIGHT / self.long)
        # it goes back to its own way when nobody pulls
        side = clamp(way[0] * most - self.pull, -BEND * dt, BEND * dt)
        wind = 74 * self.gust * math.cos(3.1 * (self.time - self.kicked)) if self.windy else 0
        up = clamp(-way[1] * RISE + wind - self.lift, -BEND * dt, BEND * dt)
        self.pull, self.lift = self.pull + side, self.lift + up
        self.ball.vx += side
        self.ball.vz += up
        if not self.three and way[0] and not self.rushed:
            # he can bend it right to the post, and it never leaves the goal
            x, left = self.heads()[0], self.lands - self.time
            too_far = max(0, x - RIGHT + EDGE) if way[0] > 0 else min(0, x - LEFT - EDGE)
            if too_far and left > 0.02:
                back = clamp(too_far / left, -abs(self.pull), abs(self.pull))
                self.pull, self.ball.vx = self.pull - back, self.ball.vx - back

    def on_him(self):
        """Whether the ball flies right into his gloves when nobody bends it any more."""
        if not self.jumped or not self.team:
            return False
        x, z = self.heads()
        return abs(x - self.jumped[0]) < self.reaches() and abs(z - self.jumped[1]) < 40

    def reaches(self):
        return self.reach * (1 - 0.35 * self.help)

    def stands_still(self, dt):
        """The first time he has all the time in the world to find the key."""
        b = self.ball
        if not self.frozen:
            self.frozen = b.vx, b.vy, b.vz, self.time, self.heads()
            b.flies, b.vx, b.vy, b.vz = False, 0, 0, 0
            way = "left" if self.open_way < 0 else "right"
            self.job(*("Move the mouse %s to turn the ball" % way, "The ball waits for you") if self.by_mouse else
                     ("Hold the %s arrow to turn the ball" % way, "Or move the mouse there. It waits for you"))
        self.lands, self.kicked, self.jumped_at = self.lands + dt, self.kicked + dt, self.jumped_at + dt
        self.keeper.until += dt
        moved = self.mouse and self.from_there and (self.mouse[0] - self.from_there[0]) * self.open_way > 10
        waited = self.time - self.frozen[3] > 15
        if self.arrows[0] == self.open_way or moved or waited:
            b.vx, b.vy, b.vz = self.frozen[:3]
            b.flies, self.frozen = True, None
            self.free[0], self.carried, self.watched = True, not waited, self.kicks

    watched = 0

    def shows_the_turns(self):
        """Around the goalkeeper on the left or on the right. In the air only the free side is left."""
        ready = self.lesson and self.state == "ready"
        for way, lines, key in self.turns:
            there = ready or self.frozen and way == self.open_way
            if there and not lines[0].points:
                b = self.ball
                x, y = b.x, b.y - b.z - 12
                # a curve from the ball to beside him, and the tip of an arrow
                to, top = 320 + 92 * way, 146
                curve = [(x + (to - x) * (n / 10) ** 2, y + (top - y) * (n / 5 - n * n / 100)) for n in range(11)]
                curve += [(to - 9 * way, top - 9), (to, top), (to - 9 * way, top + 9)]
                for one in lines:
                    one.points = curve
            elif not there and lines[0].points:
                for one in lines:
                    one.points = []
            if (there and ready) != bool(key.text):
                key.show(("left" if way < 0 else "right") if ready else None, "")

    def next_key(self):
        """The key next to the ball: Space when it lies there, and the arrow to the free side once somebody has jumped."""
        tip, b, key, word, x, y = self.tip, self.ball, None, "", 0, 0
        easy = self.clean < 3 or self.lost_rounds > 0
        if not b:
            pass
        elif self.state == "ready":
            if self.kicks < 3 or self.three or self.time > self.ready_at + 3:
                key, word, x, y = "space", "Kick", b.x + (62 if b.x > self.thor.x else -62), b.y - 4
        elif self.state == "flies" and self.three:
            k = next((k for k in reversed(self.three) if k.there), None)
            if k and not k.beaten and (easy or k is self.three[0]):
                key, word = "left" if (k.jumps or b.x - 320) > 0 else "right", "Turn it"
        elif self.state == "flies" and self.windy and not self.rushed:
            off = self.heads()[1] - TOP
            if abs(off) > 7:
                key, word, x, y = ("down", "Drop it", 0, 0) if off > 0 else ("up", "Lift it", 0, 0)
                x, y = self.ring.x + (74 if self.ring.x < 320 else -74), BAR + 48
        elif self.state == "flies" and self.gets_it and (easy or self.time > self.jumped_at + 0.7):
            key, word = "left" if self.open_way < 0 else "right", "Turn it"
        if word == "Turn it":
            x, y = b.x + (-66 if key == "left" else 66), b.y - b.z - 22
            if not self.three:
                # over him or under him, so it's never in front of his face
                y = LINE - self.jumped[1] + (50 if self.jumped[1] > 50 else -40)
            if self.frozen:
                # the ball waits, and the curved arrow has to be seen, so the key hangs behind its tip
                x, y = 320 + 144 * self.open_way, 146
        if (key, word) != self.told:
            self.told = key, word
            tip.show(key, word)
            tip.scale = 1.25 if key else 1
        if key:
            tip.x, tip.y = clamp(x, 60, 580), clamp(y, 60, 300)

    told, gets_it = (None, ""), False

    def ring_color(self):
        """Green goes in, and red doesn't."""
        if self.state != "flies" or self.three or not self.windy and not self.jumped:
            return "#ffe14d"
        x, z = self.heads()
        if self.windy:
            return "#8dff7a" if abs(z - TOP) < self.close_to_bar() else "#ffe14d"
        return "#ff6a4a" if self.gets_it or not (LEFT < x < RIGHT and z < TOP) else "#8dff7a"

    def close_to_bar(self):
        return 8 + 5 * max(0, self.help) + 3 * self.lost_rounds

    def update(self, dt):
        b = self.ball
        self.skies(dt)
        if self.state == "flies" and self.lesson and self.jumped and self.watched != self.kicks and self.time > self.jumped_at + WATCH:
            self.stands_still(dt)
        elif self.state == "flies":
            self.bend(dt)
            self.ring.x, self.ring.y = self.heads()[0], LINE - self.heads()[1]
            self.ring.scale, self.ring.alpha = 0.6, 0.85
            opens(15, self.ring, self.under)
            b.scale = 1 - 0.38 * clamp((SPOT - b.y) / (SPOT - LINE), 0, 1)
            self.goalkeepers()
            self.stays_in_front(dt)
            for one in self.wall:
                if self.side and abs(b.y - one.y) < 4 and abs(b.x - one.x) < 19 and b.z < 58 + one.z:
                    self.off(one)
                    break
            if self.state == "flies" and self.time >= self.lands:
                self.arrives()
        else:
            self.aims(dt)
            if b and b.flies and b.y < LINE - 6:
                b.scale = max(0.34, b.scale - 0.5 * dt)
        self.gets_it = self.state == "flies" and self.on_him()
        color = self.ring_color() if self.ball else "#ffe14d"
        if color != self.ring.color:
            self.ring.color = color
        self.next_key()
        self.shows_the_turns()
        self.ring_lies()
        self.trail.follows(b if self.state == "flies" else None, dt)
        self.are_ready()
        self.shades_go()

    def ring_lies(self):
        """The dark ring is in the same place as the bright one. It counts as further away, or the browser puts it on top sometimes."""
        u, r = self.under, self.ring
        u.x, u.y, u.z, u.scale, u.alpha = r.x, r.y - 40, -40, r.scale, r.alpha

    def goalkeepers(self):
        # somebody it goes badly for gets more time to bend it
        sooner = self.help * (0.22 if self.help > 0 else 0.1)
        if self.team and not self.jumped and not self.rushed and self.time > self.kicked + (0.26 if self.lesson else self.waits - sooner):
            self.dive()

    def skies(self, dt):
        """The sun goes down while he kicks, and the ship sails from one post to the other."""
        deep = int(4 + 43 * clamp((self.time - 4) / 44, 0, 1))
        self.sun.picture = "sun_%d" % min(deep, SUNS - 1)
        self.sun.alpha = 1 if deep < SUNS else 0
        self.ship.x = max(232, self.ship.x - 4 * dt)
        k = clamp((self.time - self.since) / 3, 0, 1)
        for one in self.seas:
            one.picture = "sea_%s_%d" % (one.day, int(self.time * 4) % 4)
            if one.day == self.day and self.day != "gold":
                one.alpha = k
        # everybody stands in the same light as the grass
        if self.day != self.lit:
            was, now = LIGHT[self.lit], LIGHT[self.day]
            self.color = "#" + "".join("%02x" % int(a + (b - a) * k) for a, b in zip(was[0], now[0]))
            self.dark = was[1] + (now[1] - was[1]) * k
            if k == 1:
                self.lit = self.day
        lamp = self.day == "blue" and not self.party
        for one in ([] if lamp else self.boys) + self.wall + self.bottles + self.bells + [self.keeper, self.thor, self.goal, self.net, self.gull, self.ship, self.ball] + list(self.three) + self.inside + self.roof:
            if one and one.tint != self.color:
                one.tint = self.color
        for one in self.shades:
            one.dark = self.dark
        if lamp:
            # the lantern on the fence shines on them
            for one in self.boys:
                one.tint = "#" + "".join("%02x" % int(255 + (b - 255) * k) for b in (232, 206, 190))

    lit, color, dark = "gold", None, 0.45

    def aims(self, dt):
        a = self.ring
        if self.arrows[0] or self.arrows[1]:
            a.x, a.y = a.x + self.arrows[0] * 300 * dt, a.y + self.arrows[1] * 220 * dt
        elif self.mouse and self.mouse_moved:
            a.x, a.y = self.mouse
        a.x, a.y = self.inside_goal(a.x, a.y)
        # after the last ball there's nothing left to aim at
        a.alpha = 1 if self.state == "ready" else 0 if self.three and self.flight != FLIGHT else 0.5
        self.wide = max(0, self.wide - 1.7 * dt)
        a.scale = 1
        opens(15 * (1 + 1.6 * self.wide), a, self.under)
        if self.runs and self.state == "ready":
            self.ball.x += self.way * self.rolls() * dt
            self.ball.angle += 400 * self.way * dt
            self.thor.x = self.ball.x - 24 * self.way
            if not 150 < self.ball.x < 490:
                self.state = "over"
                self.bad(self.ball, "Too slow")
                self.next_ball()

    def rolls(self):
        """How fast varsity's ball rolls. Somebody it goes badly for has a lot of time."""
        return max(55, 95 - 14 * self.lost_rounds - 25 * max(0, self.help))

    def inside_goal(self, x, y):
        """He can only aim at the goal, so a ball that goes somewhere else was never his plan."""
        return clamp(x, LEFT + 16, RIGHT - 16), clamp(y, BAR if self.windy else BAR + 15, LINE - 10)

    def arrives(self):
        b, x, z = self.ball, self.ball.x, self.ball.z
        self.state = "over"
        if self.jumped and self.team and abs(x - self.jumped[0]) < self.reaches() and abs(z - self.jumped[1]) < 40:
            return self.save()
        if self.windy and not self.rushed and LEFT < x < RIGHT and abs(z - TOP) < self.close_to_bar():
            return self.post(True)
        if LEFT - 8 < x < RIGHT + 8 and z < TOP + 9 and (x < LEFT + 7 or x > RIGHT - 7 or z > TOP - 8):
            return self.post(z > TOP - 8)
        if LEFT < x < RIGHT and z < TOP:
            return self.goal_is_in(x, z)
        self.miss(x, z)

    def swells(self, x, z):
        """The net gives way where the ball hits it, and swings back."""
        n = 1 + 4 * clamp(int((x - LEFT) / 66), 0, 4) + 2 * (z < TOP / 2)
        self.run(self.swelling(n))

    def swelling(self, n):
        for look, seconds in ((n, 0.1), (n + 1, 0.07), (0, 0.06), (n + 1, 0.06), (0, 0)):
            self.net.picture = "net_%d" % look
            yield seconds or 0.01

    def goal_is_in(self, x, z):
        self.hits += 1
        if self.three:
            return self.past_all_three(x, z)
        bell = next((one for one, (bx, bz) in zip(self.bells, BELLS) if abs(bx - x) < 19 and abs(bz - z) < 18), None) if self.team else None
        close = self.jumped and self.team and abs(x - self.jumped[0]) < self.reach + 12
        self.sound("net")
        self.good((x, LINE - z - 10), 150 if bell else 100, "Ding! " if bell else "So close!" if close else "Too low, but it's in" if self.windy else None)
        if bell:
            self.rings(bell)
        self.swells(x, z)
        self.cheer(self.boys, 0.9)
        self.leans = self.leans * 0.6 + x * 0.4
        b = self.ball
        self.inside.append(b)
        b.toss(clamp(x + random.randint(-14, 14), LEFT + 26, RIGHT - 26), LINE - 8 + random.randint(-3, 3), 0.5, 6)
        self.ball = None
        if len(self.inside) > 14:
            self.inside.pop(0).remove()
        if self.team:
            self.clean += 1
            self.luck(True)
            self.freeze(0.05)
            if random.random() < 0.5:
                self.after(0.35, self.keeper.say, random.choice(self.lines), 1.2)
        self.next_ball()

    def rings(self, bell):
        self.sound("ding")
        bell.swings = 26
        bell.pop(1.4)
        self.after(1.2, self.hangs_still, bell)

    def hangs_still(self, bell):
        bell.swings = 0

    def save(self):
        b = self.ball
        self.luck(False)
        self.sound("catch")
        # and why he got it
        self.bad(b, "Saved! Turn it more" if abs(b.x - self.jumped[0]) > 10 else "Saved! Turn it away")
        b.send(b.x + random.choice([-1, 1]) * random.randint(60, 120), 240, 0.6)
        self.caught += 1
        self.clean = 0
        if self.caught == 2 and not self.lesson:
            self.news("When he jumps, turn the ball away", 3)
        self.next_ball(0.2)

    def ship_has_it(self):
        """The ball went off the cliff, and a bit later he can hear where it came down."""
        if self.state == "done":
            return
        self.sound("far_ship")
        self.ship.pop(1.4)
        self.ship.say(("Hey!", "Not again!", "We're keeping this one!")[self.at_sea % 3], 1.5)
        self.at_sea += 1

    def off(self, one):
        """The wall got it, and whoever it was shakes himself."""
        self.state = "over"
        self.luck(False)
        self.sound("knock")
        one.say("Ow.", 1)
        one.wiggle()
        self.bad(one, "Into the wall")
        self.ball.send(self.ball.x + random.choice([-90, 90]), 288, 0.6)
        self.next_ball(0.2)

    def post(self, bar):
        """The whole goal shakes, and the gull has to go."""
        b = self.ball
        self.sound("clang")
        self.shake(6, 0.35)
        self.run(self.shakes())
        self.gull_flies()
        if self.windy and bar and not self.rushed:
            self.good((b.x, LINE - b.z - 14), 300, "CLANG!")
            self.cheer(self.boys + self.wall + [self.keeper], 1.4)
            self.freeze(0.08)
        else:
            # close counts half
            self.score += 50
            self.float("Post! +50" if not bar else "The bar! +50", (b.x, LINE - b.z - 14))
        b.send(clamp(b.x + random.randint(-60, 60), 160, 480), 310, 0.7)
        self.next_ball(0.15)

    def shakes(self):
        for i in range(10):
            self.goal.x = self.net.x = 320 + (4 - 0.4 * i) * (1 if i % 2 else -1)
            yield 0.035
        self.goal.x = self.net.x = 320

    def miss(self, x, z):
        b = self.ball
        self.streak = 0
        if z >= TOP and not self.rushed:
            self.float("Too high", (clamp(x, 200, 440), BAR + 30), "bad")
        if z >= TOP:
            self.overs += 1
            if self.overs % 3 == 2:
                # that one goes all the way out to the ship
                there = self.ship.x - 6
                b.toss(there, LINE - 5, 1.5, 70, z=LINE - 5 - HORIZON - 12)
                b.grow(0.25, 1.4)
                self.after(1.5, b.remove)
                self.after(1.5, self.ship_has_it)
            else:
                # over the bar and onto the roof of the portable, and they stay up there
                n = len(self.roof)
                b.toss(-12 + 19 * (n % 6), LINE - 4, 0.8, 60, z=ROOF)
                self.roof.append(b)
                self.after(0.8, self.knock, n)
        elif x > 320:
            b.send(b.x + 40, 236, 0.45)
            self.after(0.3, self.strike)
        else:
            b.send(b.x - 60, 170, 0.6)
            self.float("Wide", (x, LINE - 20), "bad")
        self.ball = None if z >= TOP else b
        self.next_ball(0.2)

    def knock(self, n):
        self.sound("knock")
        self.shake(2)
        head = Actor("window_kid", 41.5, 141, shadow=False)
        head.say(INSIDE[n % len(INSIDE)], 1.5)
        self.after(1.6, head.remove)

    def strike(self):
        """Everybody's water stands next to the goal."""
        self.sound("bottle")
        for one in self.bottles:
            one.angle = random.choice([-86, 86])
            self.after(random.uniform(2, 3), self.gets_up, one)
        self.float("The water!", (560, 190), "bad")

    # ---- the gull

    def gull_flies(self):
        g = self.gull
        if g.away or g.gone:
            return
        g.away = 1
        self.sound("gull")
        self.run(self.gull_flying())

    def gull_flying(self):
        g = self.gull
        if g.on:
            self.keeper.drop(g)
        g.glide(g.x + 150, 20, 1.6)
        for i in range(16):
            g.picture = "gull-flap" if i % 2 else "gull"
            yield 0.1
        yield 4
        g.x, g.y = 20, 30
        g.glide(262, BAR - 4, 1.8)
        for i in range(18):
            g.picture = "gull-flap" if i % 2 else "gull"
            yield 0.1
        g.picture, g.away = "gull-standing", 0

    def gull_sits_on_him(self):
        """It likes his hat, so it flies along whenever he jumps."""
        if self.over or self.gull.away or self.team != "JV":
            return
        self.run(self.gull_lands())

    def gull_lands(self):
        g, k = self.gull, self.keeper
        g.away = 1
        yield self.until(lambda: self.state != "flies" and self.time > k.until, 3)
        yield g.glide(k.x, LINE + 3, 0.5)
        k.attach(g, 0, HAT)
        g.away = 0
        k.say("Is there something on my hat?", 2)

    # ---- the next one

    def next_ball(self, wait=0.05):
        self.after(wait + 0.15, self.rolls_in)
        if self.playing and not self.windy:
            self.line()

    def rolls_in(self):
        if self.over or self.time_is_up:
            return
        if self.ball:
            self.ball.remove()
        self.way = -1 if self.kicks % 2 else 1
        start = 320 - self.way * 130 if self.runs else 320
        self.ball = Ball("soccer_ball", start - self.way * 180, SPOT, gravity=GRAVITY, springy=0.5)
        self.ball.glide(start, SPOT, 0.32)
        self.thor.glide(start - 24 * self.way, SPOT + 12, 0.28)
        self.thor.face = "north-east" if self.way > 0 else "north-west"
        self.wide, self.hurry = 1 + 0.35 * self.hurry, 0
        self.after(0.33, self.set)

    def set(self):
        if self.time_is_up:
            return
        self.state, self.ready_at = "ready", self.time
        if self.wall and self.side and self.kicks % 3 == 0:
            self.walls_move()

    time_is_up = rushed = False
    hurry = 0
    way = 1

    # ---- Thor

    by_mouse = False                                    # what he kicked with last, so the words are about what he has in his hand

    def press(self, key):
        self.by_mouse = False
        if key == "space":
            self.kick()

    def click(self, x, y, thing):
        self.by_mouse = True
        if self.state == "ready":
            self.ring.x, self.ring.y = self.inside_goal(x, y)
            self.mouse = (x, y)
        self.kick()

    # ---- the last kick: all three of them stand in the way, one behind the other

    def ending(self):
        yield self.until(lambda: self.state != "flies", 3)
        self.playing = self.runs = False
        # nobody kicks anything now until the last ball is there
        self.time_is_up, self.state = True, "over"
        yield 0.3
        if self.ball:
            self.ball.remove()
        yield from self.slalom()
        yield 2.6 if self.party else 1.6
        n = len([g for g in self.goals if self.score >= g])
        rows = [["Varsity", "Omar", "Leo", "Luis"], ["JV", "Sam", "Max", "Theo"], ["C team", "Kai", "Noah", "Eli"]]
        if n:
            rows[3 - n][3] = "Thor"
        self.job()
        self.sound("page")
        board = Board(rows, 320, 150, title="Who made it", lit=3 - n if n else None)
        yield 0.5
        if n:
            # he's on it, and all of them see it at the same time
            self.cheer(self.boys, 1.6)
            self.thor.face = "south"
            self.thor.play("up")
            self.thor.jump(26, 0.45)
        yield 1.9
        board.remove()
        self.finish(["You aren't on the list.", "You made the C team!", "You made JV!", "You made varsity!"][n],
                    "You scored %s%s." % ("one goal" if self.hits == 1 else "%d goals" % self.hits, ", and the last one went past all three goalkeepers" if self.party else ""))

    three, party, rate = (), False, 1

    def slalom(self):
        """All three in front of the goal, and each one jumps half a second before the ball gets to him."""
        self.team, self.busy = None, 0
        self.whistle(3)
        # whoever can still make the next team with this one gets to know that
        need = [team for g, team in zip(self.goals, ("the C team", "JV", "varsity")) if self.score < g <= self.score + 2 * PAST + LAST]
        self.job("Score this one to make %s!" % need[-1] if need else "The last kick is worth %d points" % (2 * PAST + LAST),
                 "When a goalkeeper jumps, turn it the other way")
        v = self.keeper
        v.until, v.flip = 0, False
        v.glide(320, LINE + 2, 0.4)
        # the one in front comes from the right, or he'd lie behind Thor afterwards
        jv, c = self.comes_in("JV", -50, 211), self.comes_in("C team", 690, 236)
        jv.glide(262, 211, 0.8)
        c.glide(384, 236, 0.8)
        self.three = [c, jv, v]
        # a flat one, so it stays where they can reach it
        self.ball = Ball("soccer_ball", 320, 330, gravity=40, springy=0.5)
        self.ball.glide(320, SPOT + 14, 0.7)
        self.thor.glide(292, SPOT + 24, 0.7)
        self.thor.face = "north-east"
        # he aims from the middle again, and not from where the last ball went
        self.ring.x, self.wide = 320, 1
        yield 0.9
        self.flight, self.state, self.ready_at = 2.6, "ready", self.time
        yield self.until(lambda: self.state == "flies", 8)
        if self.state != "flies":
            self.kick()
        self.job("When one jumps, turn it the other way")
        for n, k in enumerate(self.three):
            yield self.until(lambda: self.state != "flies" or self.soon(k) < BEFORE + 0.16)
            if self.state != "flies":
                break
            if not n:
                # the kick is fast, and when the first one bends his knees everything slows down
                self.rate = SLOW
                self.slow(12, on=self.ball, speed=SLOW)
            k.until, k.picture = self.time + 99, k.look + "_2"
            yield self.until(lambda: self.soon(k) < BEFORE + 0.08 * self.help)
            self.goes_for_it(k)
            while self.ball and self.soon(k) > 0 and self.still_gets_it(k):
                yield
            if not self.ball:
                break
            x, z = k.there
            if self.soon(k) <= 0 and abs(self.ball.x - x) < 24 and abs(self.ball.z - z) < 38:
                self.has_it(k)
                break
            k.beaten = True
            if n < 2:
                # down where he lies, so it isn't in front of the ball
                self.is_worth(PAST, (k.x, k.y + 14))
        yield self.until(lambda: self.state != "flies", 2)
        # slow motion only ends here, so a slow computer doesn't get to the last goalkeeper too fast
        self.slow(0.35, speed=SLOW)
        self.rate = 1
        self.job()

    def stays_in_front(self, dt):
        """Whoever is next goes along with the ball. So he always jumps the way it's bending, and the other way is always the right one."""
        if self.three and self.three[0].there:
            k = next((k for k in self.three if not k.there), None)
            if k and self.time > k.until:
                k.x += clamp(self.ball.x - k.x, -210 * dt, 210 * dt)

    def soon(self, k):
        """In how many seconds the last ball gets to him."""
        return (k.y - self.ball.y) / self.ball.vy if self.ball and self.ball.vy else 0

    def goes_for_it(self, k):
        """He jumps where the ball is going right now."""
        x, z = self.heads(k.y)
        far = clamp(x - k.x, -150, 150)
        k.there = k.x + far, clamp(z, 0, 92)
        k.jumps = 0 if abs(far) < 12 else 1 if far > 0 else -1
        if k.jumps:
            self.throws_himself(k, far, k.there[1], self.soon(k))
        else:
            k.picture = k.look + "_0"
            k.jump(max(10, z - 30), 0.6)
        self.sound("whoosh")

    def still_gets_it(self, k):
        """Whether the ball could still come back into his gloves. When it can't he's beaten, and everybody sees that right away."""
        t, b = self.soon(k), self.ball
        x, far = b.x + (b.vx - self.pull) * t, []
        for way in (-1, 1):
            # that's where it gets when somebody pulls it all the way over there from now on
            pull = self.pull * way
            turns = min(t, (MOST - pull) / BEND)
            far.append(x + way * (pull * turns + BEND * turns * turns / 2 + MOST * (t - turns)))
        return far[0] - 24 < k.there[0] < far[1] + 24

    def is_worth(self, points, at):
        """The last kick counts the same for everybody, no matter how many went in before."""
        self.score += points
        self.float("+%d" % points, at, "good")
        self.burst("stars", at)
        self.sound("right")

    def has_it(self, k):
        b = self.ball
        self.state = "over"
        self.sound("catch")
        self.bad(k, "Saved")
        b.send(b.x + 90 * (1 if b.x > 320 else -1), 300, 0.8)
        self.after(0.5, k.say, "That was close.", 1.4)

    def past_all_three(self, x, z):
        """Nobody saw that coming. The bells ring, the whole team runs onto the field, and even the kids in the portable have to look."""
        b = self.ball
        self.party = True
        self.sound("net")
        self.cheer([])                                 # nobody jumps yet, you only hear them
        self.is_worth(LAST, (x, LINE - z + 26))
        self.float("GOAL!", (x, LINE - z - 14), "good")
        self.freeze(0.12)
        self.shake(8, 0.5)
        self.swells(x, z)
        b.toss(clamp(x, LEFT + 26, RIGHT - 26), LINE - 6, 0.5, 6)
        self.inside.append(b)
        self.ball = None
        self.gull_flies()
        self.run(self.everybody_comes())

    def everybody_comes(self):
        t = self.thor
        for bell in self.bells:
            self.rings(bell)
            yield 0.12
        self.after(1, self.keeper.say, "All three of us?", 2)
        for i, one in enumerate(self.boys):
            one.glide(t.x + (-74, -40, 42, 76)[i], SPOT + (14, 27, 27, 14)[i], 0.95 + 0.07 * i)
        t.face = "south"
        t.play("up")
        t.jump(34, 0.5)
        yield 0.3
        # right through their own water
        self.sound("bottle")
        for one in self.bottles:
            one.angle = random.choice([-86, 86])
        yield 0.4
        head = Actor("window_kid", 41.5, 141, shadow=False)
        head.say("Okay, that one was good.", 2.2)
        for n in range(5):
            t.play("up")
            t.jump(30, 0.45)
            for one in self.boys[n % 2::2]:
                one.jump(22, 0.45)
            yield 0.5

    def demo(self):
        yield self.tap((230, LINE - 60))
        for x, key in ((350, "left"), (290, "right")):
            yield self.until(lambda: self.state == "ready" and self.team and self.time > self.keeper.until, 4)
            yield 0.4
            yield self.tap((x, LINE - 50))
            # the goalkeeper jumps, and then it goes the other way
            yield self.until(lambda: self.jumped, 2)
            yield self.hold(key, 0.7)
            yield 0.6
