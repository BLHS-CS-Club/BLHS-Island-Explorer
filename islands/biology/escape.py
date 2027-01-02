"""Year 2, Marine Biology. He's the octopus of the marine class, and tonight he goes home to the ocean.

One rule all the way: in the light he has to be flat, in the dark he can go. He holds Space to press himself flat, and that
loads his next leap.
"""
import math
import random

from hall import COLORS, MOON, WATER
from minigame import Actor, Box, KeyPlate, Line, clamp, people, pictures
from top import Top

people("judge-man-gray boy-teal-shirt")
pictures("cone.png", 220, 248, "cone", whole=True)                  # soft light, so its edges stay the way they are
pictures("beam.png", 176, 88, "beam", whole=True)
pictures("lamp_light.png", 156, 156, "lamp_light", whole=True)
pictures("pipes.png", 440, 312, ["pipe-%d" % i for i in range(6)], whole=True)

HALL, SEA, RIDE = 42, 27, 22                    # how many seconds he has in every place
ALL = HALL + SEA + RIDE + 10                    # and ten more for the drain and the pipe
CRAWLS, SWIMS = 135, 180
SEEN = 1.15                                     # so long somebody can look at him before he's caught
BREATH = 4.2                                    # so long he can stay flat, and that's longer than the moon shines
TANK = 104, 228                                 # it stands on the old stage
STACKS = (216, 262), (252, 264), (424, 262), (460, 264)
DRAIN = 512, 262
ORANGE = "#f08a3c"
HOLE = 397, 240                                 # the one in the old ship, that's where he lives now
# where the crackers lie: one row ends where the next one begins, they go straight or slanted, and each one is one good leap
WAY = ((190, 204), (300, 114), (458, 114), (570, 160), (520, 242), (362, 242), (254, 150), (120, 122), (120, 242), (278, 242), (390, 142), (548, 142), (498, 242), (340, 242),
       (232, 146), (390, 146), (548, 204), (440, 114), (282, 114), (174, 204))


class Light:
    """Somebody's lamp. It shines on everything that's closer than reach, and you see the light on its way there."""

    def __init__(self, x, y, reach):
        self.reach = reach
        self.was_on = False
        self.glow = Actor("lamp_light", x, y, joint="middle", shadow=False, alpha=0.62, shines=reach, scale=reach / 62.0, layer="floor")
        self.beam = Actor("beam", x, y, joint="left", shadow=False, alpha=0.8, layer="floor")

    def put(self, x, y, hand):
        self.glow.x, self.glow.y = x, y
        self.beam.x, self.beam.y = hand
        self.beam.angle = math.degrees(math.atan2(y - hand[1], x - hand[0]))

    def hits(self, x, y):
        return (self.glow.x - x) ** 2 + (self.glow.y - y) ** 2 < (self.reach + 12) ** 2

    def off(self):
        self.glow.remove()
        self.beam.remove()


RIDES = "ride", "ride_sun", "ride_near"


class Escape(Top):
    title = "The Great Escape"
    how = "You're an octopus on his way home. Light? Hold Space and he's invisible. Let go and he leaps."
    controls = [("arrows", "crawl"), ("mouse", "he crawls to it, hold the button to hide, let go to leap"), ("space", "hold it to hide, let go to leap")]
    arrows_by = "mouse"
    backs = [("hall", -42, 0), ("hall_moon", -42, 0), ("pipe", -42, 0), ("sea", -42, 0), ("ride", -42, 0.36), ("ride_sun", -42, 0),
             ("ride_near", -42, 0.36), ("leap", -42, 0)]
    goals = (80, 170, 240)
    bounds = (0, 0, 60000, 300)
    darkness = 0.22
    own_start = True
    sounds_like = "sea"
    moves = []

    def start(self):
        for back in ("hall_moon", "pipe", "sea") + RIDES + ("leap",):
            self.fade(back, 0, 0.01)
        self.place, self.free, self.showing = "hall", False, False
        self.flat = self.jumps = self.sits = None
        self.seen = self.load = self.breath = self.moon = self.held_fish = 0
        self.tip, self.hides, self.meals, self.busy = KeyPlate(layer="screen"), 0, 0, 0
        self.speed = CRAWLS
        self.way = 1, 0
        self.floats, self.cones, self.poles, self.kelps = [], [], [], []
        self.lights, self.snacks, self.stuff, self.fish = [], [], [], []
        self.tank = Actor("tank", TANK[0], TANK[1], shines=96, shadow=False)
        self.stuff.append(self.tank)
        for x, y in STACKS:
            self.stuff.append(Actor("chairs", x, y))
        self.lid = Actor("drain_shut", DRAIN[0], DRAIN[1] + 9, layer="floor", shadow=False)
        self.stuff += [self.lid, Actor(None, 566, 214, shines=104, shadow=False), Actor(None, 466, 100, shines=70, shadow=False)]
        for x, y, flip in (-34, 470, False), (674, 462, True):
            self.stuff.append(Actor("near_chair", x, y, layer="air", shadow=False, flip=flip))
        self.him = Actor("octo", TANK[0], TANK[1] - 50, joint="middle", shadow=False, shines=54, alpha=0)
        self.eyes = Actor("octo_eyes", TANK[0], TANK[1] - 50, joint="middle", shadow=False, alpha=0, layer="front")

    # ---- the story

    def play(self):
        for back in ("hall_moon", "pipe", "sea") + RIDES + ("leap",):
            self.fade(back, 0, 0.01)
        self.run(self.bubbles())
        yield 0.5
        self.tank.wiggle()
        self.sound("knock")
        yield 0.5
        self.him.alpha = 1
        self.sound("splash")
        self.burst("drops", (TANK[0], TANK[1] - 70), 10)
        yield from self.flies_to(190, 204, 0.45, 50)
        self.free = True
        self.tells("Crawl to the crackers")
        for i in range(4):
            self.cracker(242 + 22 * i, 204)
        yield self.until(lambda: self.score > 1 or self.showing, 9)
        guard = self.guard = Actor("judge-man-gray", 700, 266, speed=78 - 9 * self.lost_rounds)
        lamp = Light(700, 190, 62)
        self.lights.append(lamp)
        self.tells("A light! Hold Space to hide")
        self.guard.say("Is somebody there?", 1.6)
        self.run(self.guards(guard, lamp))
        # nobody catches him before he has hidden once
        yield self.until(lambda: self.hides, 14)
        yield self.until(lambda: not self.flat, 5)
        self.clock = ALL
        self.tells()
        self.run(self.rows())
        yield self.until(lambda: self.gone_by(9))
        self.news("Moonlight! Hold Space until it's gone", 4)
        self.run(self.moonlight())
        yield self.until(lambda: self.gone_by(18))
        self.run(self.forgot_a_bag())
        yield self.until(lambda: self.gone_by(24))
        self.dinner = Actor("big_fish", 566, 208, joint="middle", shadow=False, shines=40, hovers=4, worth=5, row=None)
        self.snacks.append(self.dinner)
        self.news("There's a whole fish in the kitchen", 3.4)
        self.point(self.dinner)
        self.run(self.drives())
        yield self.until(lambda: self.dinner.gone or self.gone_by(31), 9)
        self.point()
        yield self.until(lambda: self.gone_by(32))
        yield from self.opens_the_drain()
        yield from self.down_the_drain()
        yield from self.through_the_pipe()
        yield from self.out_at_sea()
        yield from self.on_the_whale()
        yield from self.over_the_water()

    def bubbles(self):
        """The tank he comes from never stops bubbling."""
        while self.place in ("hall", "drain"):
            it = Actor(random.choice(("bubble_1", "bubble_2")), TANK[0] + random.randint(-26, 26), TANK[1] - 26, joint="middle", shadow=False, tint="#a8fff4", alpha=0.9)
            it.glide(it.x + random.randint(-4, 4), TANK[1] - 72, 1.3)
            self.after(1.3, it.remove)
            if random.random() < 0.4:
                # somebody left the soup on
                steam = Actor("puff", 556 + random.randint(-6, 6), 196, joint="middle", shadow=False, alpha=0.4, tint="#ffd9a0", layer="floor")
                steam.glide(steam.x + 14, 150, 1.6)
                self.after(1.6, steam.remove)
            yield 0.45

    # ---- the key he needs right now

    def hints(self):
        """It hangs over him, or under him when the line on top is in the way. It says hold, and it says when to let go."""
        key, word, now = self.needs()
        self.tip.show(key, word, now)
        him = self.him
        if self.place == "ride":
            self.tip.x, self.tip.y = 290, 246                       # on the back of the whale, where nothing flies by
        else:
            high = him.y - (40 if self.flat else 60)
            up = self.flat and self.way[1] < -0.2                   # the dots go up there, so the key has to be on the other side
            self.tip.x, self.tip.y = clamp(him.x - self.camera, 62, 578), high if high > 104 and not up else min(292, him.y + (66 if self.flat else 88))

    def needs(self):
        """Which key, what it does, and if it's time for it already."""
        him, place, nothing = self.him, self.place, (None, "", True)
        if place == "leap" or not self.free or self.jumps:
            return self.big_leap if place == "leap" and self.big_leap else nothing
        new = self.hides < 4 or self.time - self.busy > 3
        if place == "hall" and not self.score:
            return "right", "Crawl", True
        if place in ("hall", "drain"):
            lit, close = self.light_on_him(0), self.light_on_him(44)
            if place == "drain" and self.on_the_drain():
                return "space", "Hold", True
            if self.flat:
                return ("space", "Hold", True) if close else ("space", "Let go", True) if new or self.load == 1 else nothing
            return ("space", "Hide", lit) if lit or close and new else nothing
        if place == "pipe":
            return self.slides
        if place == "sea":
            if self.flat:
                return ("space", "Let go", True) if self.around > 2 or self.breath > 3 else ("space", "Hold", True)
            near = [f for f in self.fish if (f.x - him.x) ** 2 + (f.y - him.y) ** 2 < 190 ** 2]
            return ("space", "Hold", len(near) > 1) if self.meals < 3 or new else nothing
        if place == "ride":
            pole = min([p.x - him.x for p in self.poles if not p.hit and p.x > him.x - 40] or [999])
            fish = min([s.x - him.x for s in self.snacks if s.x > him.x] or [999])
            if self.calf_comes or pole < 250:
                return "space", "Hold" if self.flat else "Duck", True
            if self.flat:
                return "space", "Let go" if fish < 130 else "Hold", True
            if min(pole, fish) < 400:
                return "space", "Duck" if pole < fish else "Hold", False
        return nothing

    big_leap, slides = None, (None, "", True)

    def light_on_him(self, more):
        """A light is on him, or so many pixels away from him. The moon counts when it starts to come out."""
        him = self.him
        return any([(l.glow.x - him.x) ** 2 + (l.glow.y - him.y) ** 2 < (l.reach + 12 + more) ** 2 for l in self.lights]) or \
            self.moon > (0 if more else 0.4) and self.moonlit(him.x, him.y)

    def gone_by(self, seconds):
        return self.clock is None or self.clock < ALL - seconds

    LINES = {"hall": "Eat the crackers, hide from the light", "drain": "The drain is open, get in!", "pipe": "Slide left and right to the crackers",
             "sea": "Hold Space near the fish", "ride": "Hold Space to duck, let go to leap", "leap": "Woohoo!"}

    def tells(self, text=None):
        self.line = text or self.LINES[self.place]
        self.job(self.line, "%d snack%s" % (self.score, "" if self.score == 1 else "s"))

    def eats(self, thing, worth=1):
        self.sound("bite")
        self.score += worth
        thing.fly_into(self.him, 0.13, 0)
        if worth > 1:
            self.float("+%d" % worth, (self.him.x, max(84, self.him.y - 30)), "good")
        self.tells(self.line)

    ate, line = -9, None

    # ---- the school at night

    def cracker(self, x, y, row=None):
        cracker = Actor("cracker", x, y, joint="middle", shadow=False, shines=16, worth=1, row=row)
        self.snacks.append(cracker)
        return cracker

    def rows(self):
        """There are always two rows of crackers, and whoever leaps from one end lands on the other one."""
        n = 0
        while self.place == "hall":
            left = [s for s in self.snacks if s.worth == 1]
            if len(left) < 4:
                (x0, y0), (x1, y1) = WAY[n % len(WAY)], WAY[(n + 1) % len(WAY)]
                n += 1
                row = {"n": n, "got": 0}
                for i in range(5):
                    k = i / 4
                    self.cracker(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - 80 * k * (1 - k), row).pop()
                    yield 0.05
            yield 0.5

    def guards(self, guard, lamp):
        """He walks up and down, and the light of his lamp goes along the wall in front of him."""
        side = -1
        while not self.mops:
            for x, rest in (random.randint(330, 430), 0.4), (random.randint(170, 230), 1.2), (random.randint(330, 500), 0.3), (random.randint(510, 590), 1):
                side = 1 if x > guard.x else -1
                walk = guard.go_to(x, 266)
                till = None
                while till is None or self.time < till:
                    if self.mops:
                        return
                    if walk.over and till is None:
                        till = self.time + rest
                    self.shines_along(guard, lamp, side)
                    yield

    def shines_along(self, guard, lamp, side):
        high = 150 - 62 * math.sin(self.time * 0.9)
        x, y = lamp.glow.x, lamp.glow.y
        lamp.put(x + (guard.x + 108 * side - x) * min(1, self.dt * 2.4), y + (high - y) * min(1, self.dt * 3), (guard.x + 14 * side, guard.y - 34))

    mops = False

    def opens_the_drain(self):
        """Every night he mops the hall, and for that he takes the lid off the drain. That's the way out."""
        guard, lamp = self.guard, self.lights[0]
        self.mops = True
        walk = guard.go_to(DRAIN[0] - 48, 266)
        while not walk.over:
            self.shines_along(guard, lamp, 1 if guard.x < DRAIN[0] - 48 else -1)
            yield
        guard.face = "east"
        guard.say("Time to mop.", 1.8)
        yield 0.7
        guard.hop(6)
        self.sound("parts")
        self.shake(3)
        self.lid.picture = "drain"
        lid = Actor("drain_shut", DRAIN[0], DRAIN[1] + 6, layer="air", shadow=False, joint="middle")
        self.stuff.append(lid)
        lid.turn(200, 0.6)
        lid.toss(DRAIN[0] + 82, 276, 0.6, 70)
        self.stuff.append(Actor("cone", DRAIN[0], DRAIN[1] + 2, joint="top", angle=180, tint="#6ff0e2", alpha=0.85, shines=76, shadow=False, layer="floor"))
        self.burst("drops", (DRAIN[0], DRAIN[1] - 6), 8)
        self.place, self.moon = "drain", 0
        self.fade("hall_moon", 0, 0.4)
        self.tells()
        self.point(self.lid)
        guard.face = None
        self.run(self.walks_off(guard, lamp))

    def walks_off(self, guard, lamp):
        """He gets the water now, and his lamp goes with him."""
        while self.place == "drain":
            for x in 210, 380:
                walk = guard.go_to(x, 266)
                while not walk.over and self.place == "drain":
                    self.shines_along(guard, lamp, 1 if x > guard.x else -1)
                    yield
                yield 0.4

    def moonlight(self):
        """The clouds open and close, and now the whole hall plays red light, green light."""
        while self.place == "hall":
            self.fade("hall_moon", 1, 0.7)
            slow = 60 + 10 * self.lost_rounds
            for i in range(slow):
                self.moon = (i + 1) / (slow + 1)
                yield
            self.moon = 1
            yield 2.9
            self.fade("hall_moon", 0, 0.5)
            self.moon = 0
            yield 2.6 + 0.4 * self.lost_rounds

    def forgot_a_bag(self):
        who = Actor("boy-teal-shirt", -30, 268, speed=128)
        phone = Light(-30, 214, 46)
        self.lights.append(phone)
        self.stuff.append(who)
        who.say("I forgot my backpack!", 2.2)
        walk = who.go_to(690, 268)
        while not walk.over and self.place == "hall":
            phone.put(who.x + 84, 204 + 18 * math.sin(self.time * 5), (who.x + 14, who.y - 34))
            yield
        self.turns_off(phone)
        who.remove()

    def drives(self):
        """The small robot from robotics cleans the floor at night, and it has a lamp too."""
        while self.place == "hall":
            way = random.choice((1, -1))
            robot = Actor("small_robot", 320 - 380 * way, 276, flip=way < 0)
            light = Light(robot.x, 236, 44)
            self.lights.append(light)
            self.sound("motor")
            while abs(robot.x - 320) < 390 and self.place == "hall":
                robot.x += 190 * way * self.dt
                light.put(robot.x + 78 * way, 236, (robot.x + 20 * way, 262))
                yield
            robot.remove()
            self.turns_off(light)
            yield 1.6

    def turns_off(self, light):
        if light in self.lights:
            self.lights.remove(light)
        light.off()

    def gets_caught(self):
        self.seen = 0
        self.free = False
        self.unfolds()
        self.bad(None, None)
        self.shake(5)
        self.sound("whistle")
        self.guard.say(random.choice(("There you are!", "Not again.", "How do you do that?")), 1.8)
        lost = min(4, self.score)
        self.score -= lost
        self.float("The light got you! -%d" % lost, (clamp(self.him.x, 110, 530), max(96, self.him.y - 30)))
        self.tells()
        self.run(self.carried_back())

    carried = False

    def carried_back(self):
        self.carried, self.him.bar = True, None
        yield from self.flies_to(TANK[0], TANK[1] - 62, 0.9, 80)
        self.sound("splash")
        self.burst("drops", (TANK[0], TANK[1] - 66), 12)
        yield 0.4
        if self.place in ("hall", "drain"):
            yield from self.flies_to(190, 204, 0.4, 40)
            self.free = True
        self.carried = False

    # ---- what he does

    def update(self, dt):
        him = self.him
        down = self.held("space") or self.mouse_down
        if self.free and not self.jumps:
            if self.flat:
                if down and not self.breath > BREATH:
                    self.loads(dt)
                else:
                    self.lets_go()
            elif down and not self.breath:
                self.gets_flat()
            elif self.place in ("hall", "drain", "sea"):
                self.moves_on(dt)
        if not down:
            self.breath = 0
        if self.jumps:
            self.flies(dt)
        elif self.place == "sea":
            self.glides(dt)
        if self.place in ("hall", "drain"):
            self.is_seen(dt)
        elif self.place == "sea":
            self.swarm(dt)
        elif self.place == "ride":
            self.rides(dt)
        if self.free:
            for it in list(self.snacks):
                if (it.x - him.x) ** 2 + (it.y - him.y) ** 2 < 46 ** 2:
                    self.snacks.remove(it)
                    if it.worth == 1 and it.row and self.jumps:
                        it.row["got"] += 1
                        if it.row["got"] == 4:
                            self.after(0.2, self.whole_row)
                    self.eats(it, it.worth)
        self.eyes.x, self.eyes.y = him.x, him.y - 2
        self.hints()

    def whole_row(self):
        self.score += 3
        self.float("The whole row! +3", (self.him.x, max(84, self.him.y - 40)), "good")
        self.burst("stars", self.him, 8)
        self.sound("right")
        self.tells()

    def moves_on(self, dt):
        him = self.him
        was = him.x, him.y
        him.steer(self.speed, (50, 112, 590, 246) if self.place != "sea" else (40, 112, 600, 250))
        dx, dy = him.x - was[0], him.y - was[1]
        far = (dx * dx + dy * dy) ** 0.5
        if far > 0.3:
            self.way = dx / far, dy / far
            if not him.playing:
                him.play("crawl", 0.8, again=True)
        elif him.playing:
            him.stop()

    def gets_flat(self):
        """He presses himself on the wall and takes the color of the spot he's on. Only his eyes stay."""
        him = self.him
        him.stop()
        self.flat, self.load, self.breath, self.busy = True, 0, 0.001, self.time
        him.angle = 0
        self.sound("plop")
        self.on_chair = None
        if self.place in ("hall", "drain"):
            for x, y in STACKS:
                if abs(x - him.x) < 34 and abs(y - 40 - him.y) < 50:
                    # seven chairs are in there, and he's number eight
                    self.on_chair = x, y
                    him.x, him.y = x, y - 74
        him.picture = "octo_flat"
        table = COLORS if self.place in ("hall", "drain") else WATER if self.place == "sea" else None
        c = table[int(clamp(him.y // 16, 0, 18))].split()[int(clamp(him.x // 16, 0, 39))] if table else "8590ac"
        # on the whale nobody is looking for him, he only ducks. So there he stays orange
        him.tint = "#" + c if self.place != "ride" else ORANGE
        him.shines = 0
        self.eyes.alpha = 1
        him.pop(1.12)

    def loads(self, dt):
        """The longer he's flat, the farther he leaps. The dots show where to."""
        him = self.him
        self.breath += dt
        self.load = min(1, self.load + dt / 0.85)
        x, y = self.lands()
        if self.place != "ride":
            self.aim(him, x, y, 18 * self.load + 4)
        if self.breath > BREATH - 0.8:
            # he can't hold his breath any longer
            him.tint = ORANGE if int(self.time * 9) % 2 else "#a0a0b0"

    def lands(self):
        him = self.him
        if self.place == "ride":
            return him.x + 30, him.y - 62 - 58 * self.load
        if self.arrows != (0, 0):
            a, b = self.arrows
            k = 0.7071 if a and b else 1
            self.way = a * k, b * k
            self.points = False
        elif self.mouse_moved:
            self.points = True
        far = 74 + 104 * self.load
        if self.points and self.mouse:
            dx, dy = self.mouse[0] - him.x, self.mouse[1] - him.y
            d = (dx * dx + dy * dy) ** 0.5
            if d > 8:
                self.way = dx / d, dy / d
                far = min(far, max(d, 40))
        dx, dy = self.way
        return clamp(him.x + dx * far, 50, 590), clamp(him.y + dy * far, 112, 246)

    points = False

    def unfolds(self):
        him = self.him
        self.flat = None
        him.picture, him.tint, him.shines = "octo", None, 0 if self.place == "leap" else 54
        self.eyes.alpha = 0

    def lets_go(self):
        him = self.him
        x, y = self.lands()
        self.unfolds()
        self.tries += 1
        self.busy = self.time
        self.hides += self.breath > 0.3
        self.breath = 0.001 if self.breath > BREATH else 0
        if self.load < 0.16:
            return                                                  # only a tap. For a leap he has to press himself down first
        if self.place == "drain" and self.on_the_drain():
            return
        self.sound("whoosh")
        far = ((x - him.x) ** 2 + (y - him.y) ** 2) ** 0.5
        fast = 470 if self.place != "sea" else 430
        self.jumps = [him.x, him.y, x, y, 0, max(0.16, far / fast), 0 if self.place == "sea" else 10 + 16 * self.load, 0]
        him.picture = "octo_leap"
        if self.place == "ride":
            self.jumps[5:7] = [0.36 + 0.3 * self.load, 0]
        if self.place == "sea":
            self.burst("drops", him, 5)

    def flies(self, dt):
        j, him = self.jumps, self.him
        j[4] += dt
        k = min(1, j[4] / j[5])
        x, y = him.x, him.y
        if self.place == "ride":
            # up and down again, onto the back of the whale
            him.x = self.camera + 290
            him.y = j[1] - (j[1] - j[3]) * math.sin(k * math.pi)
            him.angle = clamp(-70 + 140 * k, -70, 60)
        else:
            him.x = j[0] + (j[2] - j[0]) * k
            him.y = j[1] + (j[3] - j[1]) * k - 4 * j[6] * k * (1 - k)
            if him.x != x or him.y != y:
                him.angle = math.degrees(math.atan2(him.y - y, him.x - x))
        if k == 1:
            self.jumps = None
            him.picture, him.angle = "octo", 0
            if self.place == "sea":
                self.drift = [self.way[0] * 210, self.way[1] * 210]
                self.gulps()
            else:
                him.pop(1.2)
                self.sound("bubbles")
                self.burst("drops", (him.x, him.y + 30), 4)

    def is_seen(self, dt):
        """The light that's on him right now. Flat he can stay in it, and otherwise he has less than a second."""
        him = self.him
        lit = None
        for light in self.lights:
            if light.hits(him.x, him.y):
                lit = light
            elif light.was_on:
                light.was_on = False
                if self.flat:
                    self.score += 1
                    self.float("+1  Phew!", (him.x, him.y - 34), "good")
                    self.sound("pick")
                    self.tells()
        if self.moon >= 1 and self.moonlit(him.x, him.y):
            lit = lit or True
        if lit and self.flat and lit is not True:
            if not lit.was_on and self.on_chair and lit is self.lights[0]:
                self.guard.say("6, 7, 8. Good.", 1.8)
            lit.was_on = True
        if lit and self.free and self.breath < 0.2:
            self.seen += dt
            if self.seen > SEEN + 0.25 * self.lost_rounds and not self.jumps and (self.hides or self.clock):
                return self.gets_caught()
        elif not lit:
            self.seen = max(0, self.seen - dt)
        him.bar = min(1, self.seen / (SEEN + 0.25 * self.lost_rounds)) if self.seen > 0.06 else None

    on_chair = None
    drift = 0, 0
    tries = 0

    def moonlit(self, x, y):
        return MOON[int(clamp(y // 16, 0, 18))][int(clamp(x // 16, 0, 39))] == "1"

    def flies_to(self, x, y, seconds, high):
        him, sea = self.him, self.place == "sea"
        him.picture = "octo_leap"
        x0, y0, t = him.x, him.y, 0
        while t < seconds:
            if sea and self.place != "sea":
                return
            t = min(seconds, t + self.dt)
            k = t / seconds
            a, b = him.x, him.y
            him.x, him.y = x0 + (x - x0) * k, y0 + (y - y0) * k - 4 * high * k * (1 - k)
            him.angle = math.degrees(math.atan2(him.y - b, him.x - a))
            yield
        him.picture, him.angle = "octo", 0
        him.pop(1.15)

    # ---- down the drain and through the pipe

    def on_the_drain(self):
        return abs(self.him.x - DRAIN[0]) < 54 and self.him.y > 190

    def down_the_drain(self):
        """He has no bones, so he fits through every hole that's bigger than his beak."""
        him, till = self.him, self.time + 10
        while self.time < till and not (self.flat and self.on_the_drain()):
            line = "Hold Space, he fits through" if self.free and self.on_the_drain() else self.LINES["drain"]
            if line != self.line:
                self.tells(line)
            yield
        self.point()
        while self.carried:                                         # first he has to be back from his tank
            yield
        self.free = False
        self.unfolds()
        self.jumps = None
        him.angle, him.bar, self.seen = 0, None, 0
        if not self.on_the_drain():
            self.news("Here comes the mop water", 2)
            self.sound("wash")
        yield from self.flies_to(DRAIN[0], 212, 0.3, 26)
        self.place = "gone"
        him.picture = "octo_thin"
        self.sound("bottle")
        self.tells("No bones. He fits through every hole")
        for i in range(46):
            him.y = 212 + i * 1.3
            him.x = DRAIN[0] + math.sin(i * 0.9) * 2.5
            him.scale = 1 - i / 80
            yield
        self.sound("cork_pop")
        him.alpha = 0
        self.guard.go_to(190, 266)
        yield 0.7
        self.guard.say("Not again.", 1.4)
        yield 1.1

    def white(self, color="#dff8f2", seconds=0.8):
        flash = Box(320, 312, 700, 330, color, layer="screen")
        self.after(0.02, self.fades_out, flash, seconds)

    def fades_out(self, flash, seconds):
        for i in range(30):
            flash.alpha = 1 - i / 30
            yield seconds / 30
        flash.remove()

    def through_the_pipe(self):
        """A round pipe full of moss. He slides toward the light, and what floats in there comes at him."""
        self.place = "pipe"
        self.turns_night_off()
        self.fade("pipe", 1, 0.25)
        self.tells()
        him, tunnel = self.him, Actor("pipe-0", 323, 154, joint="middle", shadow=False, layer="floor")
        him.picture, him.scale, him.alpha, him.shines = "octo", 0.62, 1, 90
        self.darkness = 0.12
        self.free = True
        a, till, next_one, n, got = math.pi / 2, self.time + 6.6, self.time + 0.3, 0, 0
        self.sound("slide")
        self.floats = floats = []
        turn = random.choice((-1, 1))
        while self.time < till:
            if self.arrows[0] or self.arrows[1]:
                a -= self.arrows[0] * 3.6 * self.dt * (1 if math.sin(a) > 0 else -1)
            elif self.mouse:
                to = math.atan2(self.mouse[1] - 154, self.mouse[0] - 323)
                off = (to - a + math.pi) % (2 * math.pi) - math.pi
                a += clamp(off, -3.6 * self.dt, 3.6 * self.dt)
            him.x, him.y = 323 + math.cos(a) * 118, 154 + math.sin(a) * 92
            tunnel.picture = "pipe-%d" % (int(self.time * 13) % 6)
            him.angle = math.degrees(a) - 90
            if self.time > next_one and self.time < till - 1.2:
                next_one = self.time + 0.24
                n += 1
                b = math.pi / 2 + turn * n * (0.3 - 0.03 * self.lost_rounds)
                it = Actor("cracker", 323, 154, joint="middle", shadow=False, scale=0.2, worth=1, row=None, shines=14)
                it.to, it.k = b, 0
                floats.append(it)
            for it in list(floats):
                it.k += self.dt / 1.15
                k = it.k ** 1.8
                it.x, it.y, it.scale = 323 + math.cos(it.to) * 118 * k, 154 + math.sin(it.to) * 92 * k, min(1, 0.25 + 0.8 * k)
                if it.k > 0.8 and (it.x - him.x) ** 2 + (it.y - him.y) ** 2 < 54 ** 2:
                    floats.remove(it)
                    got += 1
                    self.eats(it)
                elif it.k > 1.4:
                    got = 0
                    floats.remove(it)
                    it.remove()
            # the key that brings him to the next one, until he has found out how it goes
            self.slides = None, "", True
            if floats and got < 4:
                off = (floats[0].to - a + math.pi) % (2 * math.pi) - math.pi
                if abs(off) > 0.2:
                    self.slides = "left" if (off > 0) == (math.sin(a) > 0) else "right", "Slide", True
            yield
        for it in floats + [tunnel]:
            it.remove()
        him.angle, him.scale = 0, 1

    def turns_night_off(self):
        for light in list(self.lights):
            self.turns_off(light)
        for it in self.stuff + self.snacks:
            it.remove()
        self.guard.remove()
        self.stuff, self.snacks = [], []

    # ---- the sea

    def out_at_sea(self):
        """In the evening people fish with lamps from their boats, and the light brings the fish. For an octopus that's a full plate."""
        self.white()
        self.sound("splash_big")
        self.place = "sea"
        self.fade("pipe", 0, 0.01)
        self.fade("hall", 0, 0.01)
        self.fade("sea", 1, 0.01)
        self.darkness = 0.2
        him = self.him
        him.x, him.y, him.shines = 90, 130, 60
        self.drift = [520, 60]
        self.burst("drops", him, 10)
        self.speed = SWIMS
        self.sea_till = self.time + SEA
        self.stuff = [Actor("kelp_left", 20, 318, layer="air", shadow=False, swings=2, joint="bottom"), Actor("kelp_right", 630, 318, layer="air", shadow=False, swings=2, joint="bottom")]
        self.cones, self.ball = [], None
        self.boat("boat_red", 430, 80, -58, 0)
        for i in range(12):
            self.new_fish(random.randint(200, 600))
        self.tells()
        yield self.until(lambda: self.time > self.sea_till - SEA + 9)
        self.news("Stay away from the hooks", 3.4)
        self.boat("boat_row", 200, 80, 45, 2, comes=-120)
        for c in self.cones:
            self.hangs_a_hook(c)
        yield self.until(lambda: self.time > self.sea_till - SEA + 16)
        # and now a whole swarm that swims in a ball, because something big is behind it
        self.news("A whole swarm! Hold Space next to it", 3.4)
        self.sound("flock")
        self.ball = [700, 170]
        for i in range(14):
            self.new_fish(random.randint(660, 760), swarm=True)
        yield self.until(lambda: self.time > self.sea_till - 6)
        shadow = Actor("whale", -260, 330, shadow=False, tint="#1c3a4c", alpha=0, scale=0.8, layer="floor")
        self.stuff.append(shadow)
        self.sound("blow")
        self.news("Something big is coming", 3)
        for i in range(200):
            shadow.alpha = min(0.75, i / 50)
            shadow.x += 4.6
            shadow.y -= 0.22
            if i % 20 == 0:
                self.shake(2)
            yield
        yield self.until(lambda: self.time > self.sea_till - 1.6)

    def boat(self, picture, x, y, side, turn, comes=None):
        """Somebody in a boat, and the lamp hangs over the side."""
        boat = Actor(picture, x, y, shadow=False, layer="floor")
        lamp = Actor("boat_lamp", 0, 0, shadow=False, shines=46)
        boat.attach(lamp, side, 16)
        cone = Actor("cone", x + side, y + 8, joint="top", layer="floor", shadow=False, alpha=0.95)
        glow = Actor(None, x + side, 190, shadow=False, shines=96)
        self.stuff += [boat, cone, glow]
        self.cones.append({"home": x, "side": side, "x": x + side, "at": comes if comes is not None else x, "y": y, "turn": turn, "boat": boat, "cone": cone, "glow": glow, "jig": None, "line": None})

    def hangs_a_hook(self, c):
        c["jig"] = Actor("fish_hook", c["x"], 90, joint="middle", shadow=False, shines=34)
        c["line"] = Line([], "#e8dcae", 1, layer="floor")
        c["down"] = self.time
        self.stuff += [c["jig"], c["line"]]

    def new_fish(self, x, swarm=False):
        self.fish.append(Actor("kitchen_fish", x, random.randint(100, 240), joint="middle", shadow=False, vx=random.choice((-1, 1)) * 60, vy=0, ax=0, ay=0, turn=random.uniform(0, 6), swarm=swarm))

    def glides(self, dt):
        him = self.him
        if self.drift[0] or self.drift[1]:
            him.x = clamp(him.x + self.drift[0] * dt, 40, 600)
            him.y = clamp(him.y + self.drift[1] * dt, 60, 262)
            k = max(0, 1 - 3.2 * dt)
            self.drift = [self.drift[0] * k if abs(self.drift[0]) > 4 else 0, self.drift[1] * k if abs(self.drift[1]) > 4 else 0]

    def in_a_cone(self, x, y):
        return any([abs(c["x"] - x) < 16 + (y - 80) * 0.34 for c in self.cones])

    def swarm(self, dt):
        """They love the light, and they all swim away from him, but not when he looks like a stone."""
        him, now = self.him, self.time
        for c in self.cones:
            c["at"] += (c["home"] + 40 * math.sin(now * 0.32 + c["turn"]) - c["at"]) * min(1, dt * 1.6)
            c["boat"].x, c["boat"].y, c["boat"].angle = c["at"], c["y"] + 2 * math.sin(now * 1.7 + c["turn"]), 1.6 * math.sin(now * 1.3 + c["turn"])
            c["x"] = c["cone"].x = c["glow"].x = c["at"] + c["side"]
            c["cone"].angle = 3 * math.sin(now * 0.8 + c["turn"])
            jig = c["jig"]
            if jig:
                deep = min(1, (now - c["down"]) / 1.5)
                jig.x, jig.y = c["x"] + 24 + 6 * math.sin(now * 2), 84 + deep * (82 + 66 * math.sin(now * 0.8 + c["turn"] * 2))
                c["line"].points = [(c["x"] + 26, 62), (jig.x, jig.y - 24)]
                if self.free and not self.flat and not self.jumps and deep == 1 and (jig.x - him.x) ** 2 + (jig.y - him.y) ** 2 < (34 - 3 * self.lost_rounds) ** 2:
                    self.hooked(c)
        if now > self.next_bubble:
            self.next_bubble = now + 0.5
            self.run(self.a_bubble(random.choice((230, 396, 450, 120)) + random.randint(-8, 8), 244))
        if self.ball:
            self.ball[0] += (340 + 130 * math.sin(now * 0.7) - self.ball[0]) * min(1, dt * 0.9)
            self.ball[1] = 168 + 34 * math.sin(now * 1.1)
        hidden = self.flat and self.breath > 0.3
        shy = 0 if hidden else 150 if self.in_a_cone(him.x, him.y) else 120
        near, self.third = 0, (self.third + 1) % 3
        for n, f in enumerate(list(self.fish)):
            dx, dy = f.x - him.x, f.y - him.y
            far = (dx * dx + dy * dy) ** 0.5 + 1
            near += far < 92
            if self.jumps and far < 60 and self.held_fish < 8:
                self.grabs(f)
                continue
            if n % 3 == self.third:
                # where it wants to go only gets worked out in every third step, that's enough for a fish
                if hidden and far < 230:
                    tx, ty = him.x + 74 * math.sin(now + f.turn * 3), him.y + 38 * math.cos(now * 1.2 + f.turn * 4)
                elif f.swarm and self.ball:
                    tx, ty = self.ball[0] + 58 * math.cos(now * 2.4 + f.turn), self.ball[1] + 40 * math.sin(now * 2.4 + f.turn)
                else:
                    c = self.cones[0] if len(self.cones) == 1 or abs(self.cones[0]["x"] - f.x) < abs(self.cones[1]["x"] - f.x) else self.cones[1]
                    tx, ty = c["x"] + 34 * math.sin(now * 0.9 + f.turn * 3), 176 + 60 * math.sin(now * 0.7 + f.turn * 5)
                pull = 3 if f.swarm and not hidden else 1.7
                f.ax, f.ay = (tx - f.x) * pull - f.vx * 1.3, (ty - f.y) * pull - f.vy * 1.3
                if far < shy:
                    f.ax += dx / far * 1700
                    f.ay += dy / far * 1300
            f.vx = clamp(f.vx + f.ax * dt, -330, 330)
            f.vy = clamp(f.vy + f.ay * dt, -230, 230)
            f.x = clamp(f.x + f.vx * dt, 10, 760)
            f.y = clamp(f.y + f.vy * dt, 92, 276)
            if abs(f.vx) > 16:
                f.flip = f.vx < 0
        self.around = near
        line = self.LINES["sea"] if not self.flat else "Now let go, and grab them!" if near > 2 else "Keep holding, the fish come to you"
        if line != self.line and not self.jumps and self.free:
            self.tells(line)
        if len([f for f in self.fish if not f.swarm]) < 12 and now > self.next_fish:
            self.next_fish = now + 0.45
            self.new_fish(random.choice((14, 640)))

    next_fish = third = around = 0

    def grabs(self, fish):
        """He has eight arms, so he can hold eight of them."""
        self.fish.remove(fish)
        self.held_fish += 1
        self.eats(fish)

    def gulps(self):
        if self.held_fish > 2:
            self.float("%d at once!" % self.held_fish, (self.him.x, max(84, self.him.y - 44)), "good")
            self.burst("stars", self.him, self.held_fish)
            self.him.pop(1.25)
            self.score += self.held_fish
            self.meals += 1
            self.tells()
        self.held_fish = 0

    def hooked(self, c):
        self.free = False
        self.him.stop()
        self.sound("stick")
        self.run(self.pulled_up(c))

    def voice_at(self, x, y, text):
        """Somebody up there says something, right under the line on top."""
        who = Actor(None, x, y, shadow=False)
        who.say(text, 1.1)
        self.after(1.2, who.remove)

    def pulled_up(self, c):
        """They wanted something else."""
        him, x, y, t = self.him, self.him.x, self.him.y, 0
        while t < 0.7 and self.place == "sea":
            t += self.dt
            him.x, him.y = x + (c["x"] + 20 - x) * min(1, t / 0.7), y + (136 - y) * min(1, t / 0.7)
            yield
        if self.place != "sea":
            return                                                  # the whale was faster, and she takes him along
        self.voice_at(him.x + (130 if him.x < 320 else -130), 146, "That's no squid.")
        lost = min(3, self.score)
        self.score -= lost
        self.float("The hook got you! -%d" % lost, (clamp(him.x, 110, 530), 216))
        self.tells()
        yield 1.1
        if self.place == "sea":
            self.sound("splash")
            self.burst("drops", (him.x, 70), 10)
            yield from self.flies_to(80 if him.x > 320 else 560, 200, 0.6, 20)
        if self.place == "sea":
            self.free = True

    # ---- the whale

    def on_the_whale(self):
        """The whale swims, and the picture goes along. Hold Space to duck under the old poles, and let go to get the fish."""
        him = self.him
        self.free, self.jumps = False, None
        self.unfolds()
        self.white("#cfeeea", 0.7)
        self.sound("blow")
        for it in self.stuff + self.fish:
            it.remove()
        self.stuff, self.fish, self.cones = [], [], []
        self.fade("sea", 0, 0.01)
        for back in RIDES:                                                   # the sky, the sun that never moves, the rocks and the sea
            self.fade(back, 1, 0.01)
        self.place = "ride"
        self.darkness = 0.06
        self.camera = 0
        self.whale = whale = Actor("whale", -240, 330, shadow=False, swings=1.4)
        him.x, him.y, him.angle = 420, 90, 0
        # kelp close to us, it goes by faster than everything else
        self.calf = Actor("whale", 760, 290, shadow=False, swings=3, scale=0.42, tint="#7fa8b4", alpha=0.85, layer="floor")
        self.kelps = [Actor(name, 700 + 460 * i, 356 + 16 * (i % 2), layer="air", shadow=False, joint="bottom", swings=3, home=700 + 460 * i) for i, name in enumerate(("kelp_left", "kelp_right", "kelp_left"))]
        self.load = 0
        him.layer = "front"                                                  # nothing that goes by covers him
        self.job("Here comes your ride!", "%d snacks" % self.score)
        self.poles = []
        t = 0
        while t < 1.3:
            t += self.dt
            whale.x = -240 + 430 * min(1, t / 1.2)
            him.y = 90 + 40 * min(1, t / 1.2) * abs(math.sin(t * 5))
            him.x = 420 - 130 * min(1, t / 1.2)
            yield
        him.x, him.y = 290, 138
        eyes = self.eyes
        eyes.remove()                                                        # and his eyes are in front of him again
        self.eyes = Actor("octo_eyes", him.x, him.y, joint="middle", shadow=False, alpha=0, layer="front")
        him.pop(1.3)
        self.sound("bubbles")
        self.free = True
        self.tells()
        till = self.time + RIDE - 3
        n, next_x = 0, 760
        plan = "bow pole bow pole bow both bow pole both bow both both".split()
        fast = 225 - 15 * self.lost_rounds
        while self.time < till:
            fast = min(380, fast + 8 * self.dt)
            self.camera += fast * self.dt
            whale.x = self.camera + 190
            whale.y = 330 + 5 * math.sin(self.time * 1.6)
            # her calf comes along, a little behind and a little deeper
            left = till - self.time
            if not self.calf_comes:
                self.calf.x += (self.camera + 500 - 90 * math.sin(self.time * 0.5) - self.calf.x) * min(1, self.dt * 3) + fast * self.dt
                self.calf.y += (262 + 10 * math.sin(self.time * 1.1) - self.calf.y) * min(1, self.dt * 3)
            if left < 10 and not self.played:
                self.played = True
                self.run(self.calf_plays())
            for kelp in self.kelps:
                # 1380 pixels further on the same one comes again
                kelp.x = self.camera - 120 + (kelp.home - self.camera * 0.7) % 1380
            if self.time > self.next_bubble:
                self.next_bubble = self.time + 0.22
                self.run(self.a_bubble(self.camera + random.randint(330, 660), random.randint(200, 300)))
            if 9 < left < 12:
                next_x = max(next_x, self.camera + 860)                    # room for the little one
            elif self.camera + 700 > next_x and left > 2.2:
                kind = plan[n % len(plan)]
                n += 1
                if kind != "pole":
                    high = random.choice((0, 26))
                    for i in range(5):
                        k = i / 4
                        self.bite(next_x + 160 * k, 84 - high * 0.5 - 4 * (16 + high * 0.4) * k * (1 - k))
                    next_x += 250
                if kind != "bow":
                    self.poles.append(Actor("poles", next_x + 40, 112, shadow=False, hit=False))
                    next_x += 210
                next_x += 110 + 30 * self.lost_rounds
            for it in list(self.poles) + list(self.snacks):
                if it.x < self.camera - 60:
                    (self.poles if it in self.poles else self.snacks).remove(it)
                    it.remove()
            yield
        self.free = False

    next_bubble = 0
    calf_comes = played = False

    def calf_plays(self):
        """The little one wants to play too, and jumps right over its mother."""
        calf, him, bumped, t = self.calf, self.him, False, 0
        self.calf_comes = True
        self.news("Duck! Here comes the little one", 2.6)
        self.sound("blow")
        x = calf.x - self.camera
        while t < 0.9:
            t += self.dt
            calf.x, calf.y, calf.angle = self.camera + x + (590 - x) * t / 0.9, calf.y + 60 * self.dt, 20 * t
            yield
        calf.layer, calf.tint, calf.alpha, calf.flip, t = "air", None, 1, True, 0
        self.sound("splash_big")
        self.burst("drops", (calf.x, 116), 12)
        while t < 1.5:
            t += self.dt
            k = min(1, t / 1.5)
            calf.x, calf.y, calf.angle = self.camera + 590 - 580 * k, 330 - 216 * 4 * k * (1 - k), 46 - 92 * k
            if not bumped and abs(calf.x - him.x) < 60 and (not self.flat or self.jumps):
                bumped = True
                self.sound("ball")
                self.shake(5)
                him.wiggle()
                self.float("Boing!", (him.x, 84), "bad")
            yield
        self.sound("splash_big")
        self.burst("drops", (calf.x, 116), 12)
        if not bumped:
            self.score += 3
            self.float("Phew! +3", (him.x, 84), "good")
            self.sound("pick")
        self.tells()
        calf.alpha = 0
        yield 0.6
        calf.layer, calf.tint, calf.alpha, calf.flip, calf.angle = "floor", "#7fa8b4", 0.85, False, 0
        calf.x, calf.y = self.camera - 160, 290
        self.calf_comes = False

    def a_bubble(self, x, y):
        it = Actor(random.choice(("bubble_1", "bubble_2")), x, y, joint="middle", shadow=False, alpha=0.8, tint="#d8fff6")
        top = 114 if self.place == "ride" else 74
        yield it.glide(x - 16, top, max(0.2, (y - top) / 90))
        it.remove()

    def bite(self, x, y):
        self.snacks.append(Actor("kitchen_fish", x, y, joint="middle", shadow=False, worth=1, row=None, hovers=3))

    def rides(self, dt):
        him = self.him
        if not self.free:
            return
        if not self.jumps:
            him.x, him.y = self.camera + 290, 138 + (self.whale.y - 330) + (18 if self.flat else 0)
        for pole in self.poles:
            if not pole.hit and abs(pole.x - him.x) < 40:
                if self.flat:
                    if pole.x < him.x - 26:
                        pole.hit = True
                        self.score += 1
                        self.float("+1", him, "good")
                        self.tells()
                else:
                    pole.hit = True
                    self.wiped_off(pole)

    def wiped_off(self, pole):
        self.sound("board")
        self.shake(7)
        self.him.wiggle()
        self.him.flash()
        pole.wiggle()
        lost = min(2, self.score)
        self.score -= lost
        self.float("Hold Space to duck! -%d" % lost, (self.him.x, 96))
        self.tells()

    # ---- home

    def over_the_water(self):
        """The biggest leap of all. The whale comes out of the sea in front of Mount Rainier, he lets go, and he sails down like an umbrella."""
        him, whale = self.him, self.whale
        self.unfolds()
        self.jumps, self.free = None, False
        self.white("#ffe2a0", 1)
        self.sound("splash_big")
        self.place = "leap"
        for it in self.poles + self.snacks + self.kelps + [self.calf]:
            it.remove()
        self.poles, self.snacks, self.kelps = [], [], []
        self.camera, self.clock = 0, None
        for back in RIDES:
            self.fade(back, 0, 0.01)
        self.fade("leap", 1, 0.01)
        self.darkness = 0
        whale.swings, whale.joint, whale.layer = 0, "middle", "floor"
        # the water in front of the whale, so it really comes out of it, and he's in front of everything
        water = Actor("leap_front", 320, 342, shadow=False)
        self.foam_x, self.stuff = 236, [water]
        self.run(self.white_water())
        self.run(self.gulls())
        him.layer, him.shines = "front", 0
        self.tells("Hold Space!")
        self.shake(8, 0.6)
        self.load = t = 0
        squat, self.big_leap = False, ("space", "Hold", True)
        while t < 3.6:
            t += self.dt
            k = min(1, t / 2.1)
            up = 1 - (1 - k) ** 3
            whale.x, whale.y = 150 + 110 * up, 446 - 208 * up + 4 * math.sin(t * 3)
            whale.angle = -72 + 20 * up + max(0, t - 2.1) * 5
            self.sits_on_its_head()
            him.alpha = 1 if him.y < 214 else 0
            if t < 1.4 and int(t * 60) % 6 == 0:
                self.burst("drops", (whale.x + random.randint(-70, 60), 246), 3)
            down = self.held("space") or self.mouse_down
            if down and t > 0.4:
                self.load = min(1, self.load + self.dt / 1.4)
                if not squat:
                    squat = True
                    self.tells("Let go!" if t > 1.2 else "Hold it, and let go at the top!")
                him.scale = 1 - 0.14 * self.load + (0.03 * math.sin(t * 40) if self.load == 1 else 0)
                if k == 1 and self.line != "Let go!":
                    self.tells("Let go!")
                    self.big_leap = "space", "Let go", True
            elif squat and t > 1.2:
                break
            yield
        self.big_leap = None
        him.scale = 1
        self.run(self.falls_back(whale))
        yield from self.sails()
        yield from self.back_home()

    def white_water(self):
        """The sea boils around the whale as long as it's there."""
        spots = [Actor("splash", 0, 0, shadow=False, layer="air", alpha=0) for i in range(9)]
        self.stuff += spots
        while self.foam_x is not None and self.place == "leap":
            for i, it in enumerate(spots):
                k = (self.time * 1.7 + i * 0.37) % 1
                it.x, it.y = self.foam_x + (i - 4) * 23 + 5 * math.sin(i * 9), 256 - 16 * math.sin(k * math.pi)
                it.alpha, it.scale = 1 - 0.7 * k, 0.9 + 0.6 * k
            yield
        for it in spots:
            it.alpha = 0

    def gulls(self):
        """Where fish jump there are always gulls."""
        flock = [Actor("gull", -40 - 46 * i, 104 + 22 * (i % 2), joint="middle", shadow=False, layer="floor", tint="#d99a86", scale=0.8, way=62 + 7 * i) for i in range(4)]
        self.stuff += flock
        while self.place == "leap":
            for i, it in enumerate(flock):
                it.x += it.way * self.dt
                it.y += 14 * math.sin(self.time * 1.3 + i) * self.dt
                it.picture = "gull" if (self.time * 4 + i * 0.6) % 2 < 1 else "gull-flap"
            yield

    def sits_on_its_head(self):
        a = math.radians(self.whale.angle)
        self.him.x = self.whale.x + 112 * math.cos(a) + 92 * math.sin(a)
        self.him.y = self.whale.y + 112 * math.sin(a) - 92 * math.cos(a)
        self.him.angle = self.whale.angle * 0.35 + 12

    def falls_back(self, whale):
        """And the whale goes down again, with the biggest splash there is."""
        t, x, y, angle = 0, whale.x, whale.y, whale.angle
        while t < 1.5:
            t += self.dt
            k = t / 1.5
            whale.x, whale.y, whale.angle = x + 60 * k, y + 270 * k * k, angle + 66 * k
            yield
        self.sound("splash_big")
        self.shake(12, 0.8)
        for i in range(5):
            self.burst("drops", (whale.x - 100 + 60 * i, 240 - 14 * (i % 2)), 9)
            yield 0.05
        whale.remove()
        tail = Actor("whale_tail", 190, 430, shadow=False, layer="floor")
        self.stuff.append(tail)
        self.foam_x = 190
        yield 0.5
        yield tail.glide(190, 300, 0.8)
        yield 0.7
        yield tail.glide(190, 440, 1.1)
        self.foam_x = None

    # every bow of fish: when it jumps, from where to where, and how high
    BOWS = (0, 330, 600, 88), (1.1, 560, 210, 92), (2.3, 90, 400, 106), (3.5, 590, 300, 120), (4.6, 180, 500, 138)

    def sails(self):
        """He's as high as he'll ever be, all eight arms open, and the fish jump around him."""
        him = self.him
        self.sound("whoosh")
        self.burst("stars", him, 10)
        self.tells("Steer to the fish!")
        self.point()
        vx, vy, t, flock = 130, -(210 + 130 * self.load), 0, []
        long = 7.4
        bows = list(self.BOWS)
        while t < long and him.y < 238:
            dt = self.dt * (0.62 if t < 1 else 1)                                       # up there everything is slow for a moment
            t += dt
            want = self.arrows[0]
            if self.mouse and self.arrows == (0, 0) and self.mouse_moved:
                self.follows_mouse = True
            elif self.arrows[0]:
                self.follows_mouse = False
            if self.follows_mouse and self.mouse:
                want = clamp((self.mouse[0] - him.x) / 50, -1, 1)
            vx += (want * 270 - vx) * min(1, dt * 4)
            vy = min(vy + 240 * dt, 30 + 5 * t)
            him.x, him.y = clamp(him.x + vx * dt, 40, 600), max(88, him.y + vy * dt)
            if t < 0.75:
                # head over heels
                him.picture, him.angle = "octo_leap", -60 + 480 * t
            else:
                him.picture, him.angle = "octo", clamp(vx * 0.07, -20, 20) + 5 * math.sin(t * 5)
            while bows and t > bows[0][0]:
                at, x0, x1, top = bows.pop(0)
                self.sound("splash")
                self.burst("drops", (x0, 244), 6)
                for i in range(7):
                    flock.append(Actor("big_fish" if i == 6 else "kitchen_fish", x0, 330, joint="middle", shadow=False, layer="floor", worth=2 if i == 6 else 1, since=t + i * 0.19, x0=x0, x1=x1, top=top, flip=x1 < x0))
            for f in list(flock):
                k = (t - f.since) / 1.9
                if k > 1:
                    flock.remove(f)
                    f.remove()
                elif k > 0:
                    f.x, f.y = f.x0 + (f.x1 - f.x0) * k, 268 - (268 - f.top) * 4 * k * (1 - k)
                    slope = math.degrees(math.atan2(-(268 - f.top) * 4 * (1 - 2 * k), abs(f.x1 - f.x0)))
                    f.angle = slope if f.x1 > f.x0 else -slope
                    if (f.x - him.x) ** 2 + (f.y - him.y) ** 2 < 54 ** 2:
                        flock.remove(f)
                        self.eats(f, f.worth)
            self.flock = flock
            up = [f for f in flock if t > f.since + 0.2]
            self.big_leap = (("left", "right")[up[0].x > him.x], "Steer", True) if up and t < 3.4 and abs(up[0].x - him.x) > 40 else None
            yield
        self.sound("splash_big")
        self.shake(9, 0.6)
        for i in range(3):
            self.burst("drops", (him.x - 30 + 30 * i, 240), 10)
        for f in flock:
            f.remove()
        self.flock, self.big_leap = [], None

    follows_mouse = False
    flock = ()

    def back_home(self):
        """The old ship has a hole that's just big enough, and nobody finds him in there."""
        him = self.him
        him.alpha = 0
        yield 0.5
        self.white("#9fe0e4", 0.8)
        self.fade("leap", 0, 0.01)
        self.fade("sea", 1, 0.01)
        self.darkness = 0.42
        for it in self.stuff:
            it.remove()
        self.stuff = [Actor("kelp_left", 20, 318, layer="air", shadow=False, swings=2, joint="bottom"), Actor("kelp_right", 630, 318, layer="air", shadow=False, swings=2, joint="bottom"),
                      Actor(None, HOLE[0], HOLE[1], shadow=False, shines=90)]
        self.tells("Home.")
        him.x, him.y, him.alpha, him.angle, him.layer, him.picture, him.shines = 240, 70, 1, 0, None, "octo", 80
        self.burst("drops", (240, 76), 10)
        him.play("crawl", 0.9, again=True)
        yield him.glide(HOLE[0] - 20, HOLE[1] - 60, 1.7)
        him.stop()
        him.picture = "octo_thin"
        self.sound("bottle")
        for i in range(34):
            k = i / 33
            him.x, him.y, him.scale = HOLE[0] - 20 * (1 - k), HOLE[1] - 60 * (1 - k), 1 - 0.82 * k
            yield
        him.alpha = 0
        self.sound("cork_pop")
        self.burst("sparks", HOLE, 6)
        eyes = self.eyes
        eyes.x, eyes.y, eyes.scale = HOLE[0], HOLE[1], 0.56
        for shut in 0.5, 0.12, 0.3, 0.12, 0.9:
            eyes.alpha = 0 if shut == 0.12 else 1
            yield shut
        self.finish("He's home!", "You ate %d snacks on the way." % self.score, "The biggest octopuses in the world live right here in Puget Sound.")

    def time_up(self):
        self.clock = None

    def demo(self):
        self.showing = True
        yield 2.4
        yield self.hold("right", 0.5)
        yield self.hold("space", 1)
        yield 0.8
        yield self.hold("space", 0.9)
        yield 1
