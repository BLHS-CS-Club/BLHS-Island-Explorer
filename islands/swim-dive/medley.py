"""The third year. The medley relay at state. Four people swim four strokes, and your hands are their arms."""
import math
import random

from minigame import Actor, Box, KeyPlate, Line, Words, clamp, crowd

from pool import Pool
from practice import SWIMMERS                  # the small ones with the red and the white cap are from the first practice

WALL, FAR, TOP = 110, 2610, 196                # the two walls, and the top of the water
LEFT, RIGHT = WALL - 250, FAR + 150            # the view goes on behind the walls, because the bench and everybody who waits are there
FLAGS = 480                                    # the flags hang that far from a wall, and from there on the rope is red
FOOT = (FAR - WALL) / 75                       # the pool is 25 yards long
ALL = 8 * (FAR - WALL)                         # eight lengths, and then the race is over
LAST = 247                                     # how fast the light swims on the last one
BEFORE, BEHIND = 160, 200                      # nobody in the other lanes is closer to him than that, or you'd mix them up
RIVALS = [("a", 0.99, 190), ("c", 0.964, 176)]  # their caps are red and white, and they swim that fast next to the light
STAND, HIGH = WALL - 26, 110                   # where he crouches on the block, and how high over the water
REACH, TOUCH = 66, 42                          # from the middle of a swimmer to his hands, and the same for the small ones in the other lanes
FLOOR, BENCH = 152, 191                        # how high up in the picture somebody stands in front of the bench, and how high up on it
AMBER, MINT = "#ffd98a", "#b8fff0"

# In every round of the arms there are two things to press. bar is how many seconds a round takes, and second is when the other one is
BACK = dict(name="back", title="Backstroke", how="press when the ring closes", bar=1.2, second=0.5, push=(36, 36), room=0.12, most=1.2, both=False, skin="#8d5a3c")
BREAST = dict(name="breast", title="Breaststroke", how="hold Space, let go to kick", bar=1.36, second=0.333, push=(30, 56), room=0.14, most=1.15, both=True, skin="#dca077")
FLY = dict(name="fly", title="Butterfly", how="Space for arms, Space to kick", bar=1.0, second=0.3, push=(30, 34), room=0.12, most=1.2, both=True, skin="#b87a52")
FREE = dict(name="free", title="Freestyle", how="left, right, faster and faster!", bar=0.68, second=0.5, push=(24, 24), room=0.1, most=1.4, both=False, skin="#5a5a68")
STROKES = [BACK, BREAST, FLY, FREE]

# where the parts of each one belong: what he turns around, his shoulder and his hip (counted from there), and how deep he lies
PARTS = {
    "back": dict(middle=(14, 33), shoulder=(3, -5), hip=(-6, -4), leg=(56, 13), deep=5),
    "breast": dict(middle=(12, 32), shoulder=(5, 8), hip=(-4, 8), leg=(56, 13), deep=4),
    "fly": dict(middle=(14, 34), shoulder=(3, 4), hip=(-6, 4), leg=(56, 14), deep=8),
    "free": dict(middle=(26, 46), shoulder=(-6, 8), hip=(-16, 6), leg=(48, 36), deep=-8),
}


class Swimmer:
    """A paper doll. His body, his legs and both arms are pictures of their own, and the beat turns them."""

    def __init__(self, n, x, up=0):
        self.kind = STROKES[n]
        self.name = self.kind["name"]
        self.x, self.y, self.way, self.angle = x, TOP - up, 1, 0
        self.turn, self.leap, self.stiff, self.wind, self.rolled = 0.0, 0, 1, None, False   # stiff is 1 when he's stretched out like an arrow
        self.knees, self.apart = -40, 18
        its = self.parts = PARTS[self.name]
        self.body = Actor("doll_" + self.name, x, self.y, joint=its["middle"], shadow=False)
        self.legs = Actor("legs_" + self.name, joint=its["leg"], shadow=False)
        self.near, self.far = [Actor("arm_" + self.name, joint=(8, 9), shadow=False, tint=c) for c in (None, "#7a80a8")]
        (sx, sy), hip = its["shoulder"], its["hip"]
        self.body.attach(self.far, sx + 6, sy - 4, behind=True)
        self.body.attach(self.legs, hip[0], hip[1], behind=True)
        self.body.attach(self.near, sx, sy)
        self.ball = Actor("ball_" + self.name, joint="middle", shadow=False, alpha=0)
        self.feet = Actor("splash", shadow=False, alpha=0)
        self.body.shines = 105                                                     # there's always a little more light on whoever is up

    def place(self, time):
        """Puts all of him where the beat is."""
        p, name, k = self.turn % 1, self.name, 1 - self.stiff
        bob = lean = 0
        kick = 12 * math.sin(time * 21)
        if name in ("back", "free"):
            near, far = 360 * p, 360 * ((p + 0.5) % 1)
            bob, lean = 2 * math.sin(p * 4 * math.pi), 4 * math.sin(p * 2 * math.pi)
        elif name == "breast":                                                     # out, in, and a long glide
            pull = math.sin(clamp(p / 0.45, 0, 1) * math.pi)
            near = far = 105 * pull
            bob, lean = 6 - 18 * pull, 14 - 40 * pull
            kick = 60 * math.sin(clamp((p - 0.1) / 0.36, 0, 1) * math.pi)
        else:                                                                      # both arms fly over the water, and all of him comes out
            near = far = 360 * p
            t = clamp((p - 0.34) / 0.62, 0, 1)
            bob, lean = -(8 + self.leap) * math.sin(t * math.pi), -30 * math.cos(t * math.pi) * (0.4 + self.leap / 60)
            kick = 30 * math.sin(p * 4 * math.pi)
        self.near.angle, self.far.angle = [(a if a < 180 else a - 360) * k - 8 for a in (near, far)]
        self.legs.angle = kick * (k if name in ("breast", "fly") else 1)
        if self.wind is not None:                                                  # on the block, and his arms go where they want to
            self.near.angle, self.far.angle = self.wind, self.wind + self.apart
            self.legs.angle = self.knees - self.angle
        self.body.x, self.body.y = self.x, self.y + self.parts["deep"] + bob * k
        self.body.angle, self.body.flip = self.angle + lean * k * self.way, self.way < 0
        for one in (self.body, self.legs, self.near, self.far):
            one.alpha = 0 if self.rolled else 1
        self.ball.alpha = 1 if self.rolled else 0
        self.ball.x, self.ball.y, self.ball.angle, self.ball.flip = self.x, self.y + 6, self.angle, self.way < 0
        self.feet.x, self.feet.y = self.x - 62 * self.way, TOP + 10
        self.feet.scale = random.uniform(0.6, 1.1)

    def remove(self):
        for one in (self.near, self.far, self.legs, self.body, self.feet, self.ball):
            one.remove()


class FourStrokes(Pool):
    title = "Four Strokes"
    how = ("You swim the whole relay. Left and right are your arms. Press when the ring around a hand is closed. "
           "The light in the water is our school record. Get to the wall before it does.")
    controls = [("left", "one arm"), ("right", "the other arm"), ("space", "hold it at the wall"),
                ("mouse", "click for every arm, hold it at the wall")]
    arrows_by = "click"
    goals = ("60 good strokes", "First at the wall", "Faster than the light")
    first_star = ("50 good strokes", "40 good strokes")
    school = "In February 2025 four boys broke the school record in the medley relay. It was six years old."
    backs = [("hall", -42, 0.35), ("under", 192, 1)]
    bounds = (LEFT, 0, RIGHT, 300)
    own_start = True
    sounds_like = "pool"

    def start(self):
        self.easy = min(3, self.lost_rounds)                                       # after a lost round the arms are slower, and a star needs fewer of them
        self.enough = (60, 50, 40, 40)[self.easy]
        self.taught, self.stands, self.spoke = 0, 0, -9                            # how often he got the new stroke right, how long the hand waits for him, and when he last read what was off
        self.leg = self.length = self.good_ones = self.missed = self.n = self.streaking = 0
        self.speed, self.quick, self.turned, self.charge, self.gone_at = 0, 1, 0, 0, None
        self.state, self.wall, self.last, self.was_down, self.one, self.gone_by, self.waits = "ready", None, None, False, None, None, 0
        self.wrongs, self.hasty, self.wrong_at = 0, 0, 0
        self.auto, self.beaten, self.rivals, self.going, self.beep, self.lit = True, 0, [0, 0], False, False, True
        self.fans = crowd("far", rows=6, colors="#232b54 #2b3560 #1f284c", x=700, y=139, wide=1400, layer="floor")
        self.wide = []                                                             # everything as wide as the picture goes along with the view
        for i in (0, 1):
            for picture, y, fast, more in (("far_deck", 162, 0.5, dict(layer="floor")), ("far_water", 182, 1, dict(layer="floor")),
                                           ("far_water", 198, 1, dict(layer="floor", flip=True)),
                                           ("under", 310, 1, dict(layer="air", alpha=0.32, tint="#4a86b4")), ("glint", TOP + 7, 1, dict(layer="air", alpha=0.9))):
                self.wide.append((Actor(picture, 344, y, shadow=False, **more), i, picture, fast))
        self.ropes = [[[Actor(picture, 0, y, z=y - up, layer=layer, shadow=False) for i in range(many)], picture, wide, fast, None]
                      for picture, wide, many, y, up, layer, fast in (("far_rope", 330, 4, 200, 169, "floor", 1), ("far_rope", 330, 4, 202, 183, "floor", 1), ("rope", 220, 5, 320, 299, "air", 1.3))]
        Actor("end_left", WALL + 8 - 177, 312, layer="floor", shadow=False)
        Actor("end_right", FAR - 8 + 128, 312, layer="floor", shadow=False)
        Actor("start_block", WALL - 40, 330, z=132, layer="floor", shadow=False)
        self.lamps = [Actor(None, x, 316, z=170, shines=0) for x in (WALL - 176, FAR + 157)]
        for x in (WALL + FLAGS, FAR - FLAGS):
            Actor("flags", x, TOP - 128, layer="air", shadow=False, tint="#c4d0f0", joint="top", swings=2)
        # whoever isn't up stands at the bench, and the two in white take the times
        # they're far behind the block, or they'd look too small next to it
        self.team = [Actor("waits_" + name, WALL - x, 314, z=BENCH, layer="floor", shadow=False, tint="#c4cae6") for name, x in (("back", 226), ("breast", 196), ("fly", 164))]
        self.team.append(Actor("thor", WALL - 180, 317, z=FLOOR, layer="floor", shadow=False, tint="#d4d8ec", face="south-east"))
        self.timers = [Actor("timer_%d" % (1 + i), x, 318, z=FLOOR, layer="floor", shadow=False, tint="#d4d8ec", flip=flip) for i, x, flip in ((0, WALL - 136, False), (1, FAR + 104, True))]
        self.gone_in = []
        # a friend who runs along on the other side, always a little behind
        self.runner = Actor("boy-teal-hat", WALL + 160, 170, z=20, layer="floor", shadow=False, tint="#a8b2d0", speed=230)
        self.light = Box(WALL, 300, 3, 104, MINT, layer="air", alpha=0.85)
        self.record = Words("OUR RECORD", WALL, 265, color=MINT, align="left", plate=True)
        self.apart = Words("", WALL, 282, color="#f7ead0", align="left", plate=True)
        self.place_is, self.place_since = 0, 0
        self.rank = Words("", 0, 0, size=2, plate=True, alpha=0)
        self.lanes = [Actor("crawl1-" + who, WALL - 40, 203 - 2 * i, z=203 - 2 * i - up, tint=("#a4b4d4", "#8ca0c8")[i], shadow=False, layer="floor")
                      for i, (who, fast, up) in enumerate(RIVALS)]
        # the end of it: where the wall gets light, and the places over whoever has touched it
        self.glow = Actor("wall_light", WALL + 8, 312, layer="air", shadow=False, alpha=0)
        self.edge = Box(WALL + 9, 332, 4, 40, MINT, z=134, layer="floor", alpha=0)
        self.places = [Words("", 0, 0, size=2, plate=True, alpha=0) for one in RIVALS]
        self.first, self.home_at, self.light_at = [], None, None                   # who touched in which order, and when he and the light did
        self.steps, self.told = [9, 9], 0
        self.shown, self.sides_of, self.runner.running = [0.0, 0.0], [-1, -1], False
        self.now, self.next = Swimmer(0, WALL + 72), None
        self.ring = Line([], AMBER, 2)
        self.tip = KeyPlate()
        self.off_word = Words("", 0, 0, color="#ffc2a8", size=2, plate=True, layer="air", alpha=0)
        self.darkness, self.awake, self.evening = 0.96, False, 0.17
        self.now.place(0)
        self.look(9)

    # ---- the beat

    @property
    def kind(self):
        return self.now.kind

    @property
    def bar(self):
        return self.kind["bar"] * (1 + 0.08 * self.easy) / self.quick

    @property
    def room(self):
        """That much too early or too late is fine. Whoever misses a lot gets a little more."""
        return self.kind["room"] + 0.02 * min(3, self.missed) + 0.02 * self.easy

    def moment(self, n):
        """On which beat stroke number n is."""
        return n // 2 + (self.kind["second"] if n % 2 else 0)

    def until_it(self, n=None):
        """In how many seconds it is."""
        return (self.moment(self.n if n is None else n) - self.now.turn) * self.bar

    def teaches(self):
        """The first two times of every new stroke nothing goes on until he has pressed, and nothing can go wrong."""
        return self.leg < 3 and self.length == 2 * self.leg and self.taught < 2 and self.n < 8

    def was_off(self, text):
        """A word about what was off, in the water in front of him."""
        self.spoke, self.off_word.text = self.time, text
        self.off_word.pop(1.2)

    # ---- his hands

    def is_down(self):
        return bool(self.mouse_down or any(self.held(k) for k in ("space", "left", "right", "up", "down")))

    def press(self, key):
        self.hand(key if key in ("left", "right") else None)

    def click(self, x, y, thing):
        self.hand(None)

    def hand(self, which):
        """Left and right are his arms, and Space or a click is whichever one is next."""
        if self.state != "swim":
            return
        if self.one and which and which != self.one[0] and self.time - self.one[1] < 0.13:         # the other hand came too
            self.speed += self.one[2]
            self.one = None
            return
        if self.gone_by and self.time - self.gone_by[0] < min(0.26, self.until_it()):
            return self.still_counts(which)
        if self.now.name == "breast" and self.n % 2:                               # in there you let go
            self.n += 1
        early = self.off_by(self.until_it())
        if early > 0.36:
            return
        again = which and which == self.last and not self.kind["both"]
        if self.teaches() and (again or early > self.room):
            return self.was_off("Now the other arm" if again else "Too early")
        if not self.stands:
            self.learns(-self.until_it())
        if early > self.room or again:
            return self.wrong("The other arm" if again else "Too early")
        self.last = which or {"left": "right"}.get(self.last, "left")
        self.right_on(abs(early) < self.room / 2, which if self.kind["both"] else None)

    def right_on(self, perfect, alone=None):
        """The hand goes in at the right moment, and he shoots forward."""
        n, s = self.n, self.now
        self.n, self.missed = n + 1, 0
        self.taught, self.stands = self.taught + 1, 0
        self.good_ones += 1
        push = self.kind["push"][n % 2] * (1.5 if perfect else 1)
        if alone:                                                                  # half of it comes with the other hand
            push /= 2
            self.one = alone, self.time, push
        self.speed = min(300, self.speed + push)
        self.quick = min(self.kind["most"], self.quick + 0.008)
        self.streaking = min(8, self.streaking + 1)
        s.leap = min(50, s.leap + 5)
        self.sound("stroke")
        if self.good_ones == self.enough:
            self.earn(1)
        x, y = self.where(n)
        self.burst("sparks" if perfect else "drops", (x, y), 7 if perfect else 4)
        self.water(x, TOP + 9, 0.32 if s.name in ("back", "free") else 0.5 + s.leap / 100 if n % 2 == 0 else 0.3)
        if s.name == "fly":
            self.shake(1 + s.leap / 25, 0.12)                                      # the whole hall shakes with him
            if n % 8 == 0:
                self.fans.say("LET'S GO!" if n % 16 == 0 else "PANTHERS!", 1.2)
        if self.good_ones % 12 == 0:
            self.runner.hop(16)
        if self.wall is not None and s.name == "back" and n < self.wall:
            self.float(("Three!", "Two!", "One!")[self.wall - n - 1], (x + 95 * s.way, TOP + 44), "good")
        if n == self.wall:
            self.turned, self.state = 0, "roll" if self.length < 7 else "reach"
            self.sound("whoosh")
            if s.name == "back":
                self.float("Flip!", (x, TOP - 60), "good")

    def water(self, x, y, size):
        """Water goes up and comes down again."""
        one = Actor("crown", x, y, scale=0.5 * size, shadow=False, layer="air")
        one.grow(size, 0.1)
        self.after(0.12, one.grow, 0.3 * size, 0.12 + 0.16 * size)
        self.after(0.22 + 0.16 * size, one.remove)

    def splash(self, x, y, size=1, noise=None):
        """Somebody comes down. Three crowns next to each other are a big one."""
        for i in (0, -1, 1)[:3 if size > 0.9 else 1]:
            self.after(0.05 * abs(i), self.water, x + 34 * i * size, y, size * (0.8 if i else 1.15))
        self.burst("drops", (x, y - 16), int(6 + 12 * size))
        self.sound(noise or ("splash_big" if size > 1.1 else "splash"))

    def slowest(self):
        """Nobody has to swim for five minutes, so after a while it gets easier. On the last length it doesn't, or somebody who only taps would win."""
        return 150 if self.length > 6 else 150 + clamp((self.time - 100) * 8, 0, 240)

    def wrong(self, text):
        """Too early, or the arm that was just there. He gets a mouthful of water, and that stroke is gone."""
        self.n += 1
        self.missed, self.streaking = self.missed + 1, 0
        self.wrongs += 1                                                           # a few are nothing, but somebody who only taps has to feel it
        self.good_ones = max(0, self.good_ones - (self.wrongs > 8) - (self.wrongs > 20))
        self.hasty = min(4, max(0, self.hasty - 0.3 * (self.time - self.wrong_at)) + 1)
        self.wrong_at = self.time
        self.speed = max(self.slowest() - 40, self.speed - (0.4 + 0.4 * self.hasty) * (3 if self.wrongs > 20 else 1) * self.kind["push"][0])
        self.quick = max(1, self.quick - 0.04)
        self.now.leap *= 0.5
        self.bad(self.now.body)
        self.was_off(text)
        self.burst("drops", (self.now.x + 56 * self.now.way, TOP - 6), 9)
        self.sound("plop")

    def still_counts(self, which):
        """That one was for the arm that just went by. It's late, but it isn't wrong, and it doesn't take the next one away."""
        self.learns(self.time - self.gone_by[0])
        self.was_off("A bit late")
        self.speed = min(300, self.speed + self.gone_by[1] / 2)
        self.gone_by, self.last, self.missed = None, which, max(0, self.missed - 1)

    def missed_it(self):
        if not self.kind["both"]:
            self.gone_by, self.last = (self.time + self.until_it(), self.kind["push"][0]), None
        n, self.n, self.stands = self.n, self.n + 1, 0
        self.missed, self.streaking = self.missed + 1, 0
        self.quick = max(1, self.quick - 0.02)
        self.now.leap *= 0.7

    # ---- the race, one state after the other

    def update(self, dt):
        getattr(self, self.state)(self.now, dt)
        self.was_down = self.is_down()
        self.now.place(self.time)
        if self.next:
            self.next.place(self.time)
        self.go_on(dt)
        self.look(dt)
        self.show_ring()
        self.on_top()

    def left(self):
        """How far his head is from the wall in front of him."""
        return (FAR - self.now.x if self.now.way > 0 else self.now.x - WALL) - REACH

    def behind(self):
        """How far the wall behind him is."""
        return self.now.x - WALL if self.now.way > 0 else FAR - self.now.x

    def ready(self, s, dt):
        """He hangs at the wall and pulls himself up while you hold it. When it beeps, he goes."""
        down = self.is_down() and self.awake
        self.charge = clamp(self.charge + (dt if down else -2 * dt), 0, 1)
        s.x, s.angle = WALL + 72 - 20 * self.charge, -26 * self.charge
        if self.charge >= 1 and not self.beep:
            self.beep = True
            self.sound("whistle")
            self.now.body.say("Go!", 0.8)
        self.waits += dt
        if self.waits > 9 and not self.beep:                                       # nobody holds it, so he goes anyway, only not that fast
            self.beep = True
            self.sound("whistle")
            self.now.body.say("Go!", 0.8)
            return self.off(260, True)
        if self.was_down and not down and self.beep:
            self.sound("dive")
            self.shake(3)
            self.off(350, True)

    def off(self, speed, auto):
        """He pushes himself off the wall, and he's under water. auto comes up by itself, and else he stays down as long as you hold it."""
        self.state, self.speed, self.auto, self.wall, self.last, self.turned = "under", speed, auto, None, None, 0
        self.going, self.now.angle = True, 0
        self.after(0.4, self.sound, "bubbles")

    def under(self, s, dt):
        """Fast at first, and slower every moment. Right behind the flags he wants to be up again."""
        s.stiff = min(1, s.stiff + 8 * dt)
        self.speed -= 60 * dt
        s.x += s.way * self.speed * dt
        far = self.behind()
        s.y = TOP + 44 * math.sin(clamp(far / FLAGS, 0, 1) * math.pi)
        self.turned += dt
        if random.random() < 9 * dt:
            self.run(self.rises(Actor("bubble", s.x + 56 * s.way, s.y, layer="air", shadow=False, scale=random.uniform(0.5, 1.2))))
        if self.auto:
            if far > FLAGS - 20:
                self.up(s, 230)
        elif not self.is_down():
            good = abs(far - FLAGS) < 60
            if not good and self.turned > 0.2:
                self.was_off("Too early" if far < FLAGS else "A bit late")
            self.up(s, 290 if good else 170 + 60 * clamp(far / FLAGS, 0, 1), good)
        elif far > FLAGS + 120:
            self.was_off("Too late")
            self.up(s, 180)

    def up(self, s, speed, good=False):
        """He's back at the top, and the beat goes on where it was."""
        self.state, self.speed, s.y = "swim", speed, TOP
        if s.name == "free":
            s.body.picture = "doll_free"
        self.n += self.n % 2
        s.turn = self.n // 2 - 0.62 / self.bar
        self.splash(s.x + 44 * s.way, TOP + 10, 0.8)
        if good:
            self.good(s.body, 10, "Fast!")

    def swim(self, s, dt):
        s.stiff = max(0, s.stiff - 5 * dt)
        s.turn += dt / self.bar
        if self.teaches() and self.until_it() <= 0 and (s.name != "breast" or self.n % 2 == 0 or self.was_down):
            s.turn = self.moment(self.n)                                           # the hand waits over the water until he presses
            self.stands += dt
            if self.stands >= 5:                                                   # nobody is there, so it goes on
                self.taught = 9
            s.x -= 0.75 * s.way * self.speed * dt
        if s.name == "breast" and self.n % 2 and self.was_down and not self.is_down():
            early = self.off_by(self.until_it())
            if not self.stands:
                self.learns(-self.until_it())
            if abs(early) <= self.room:
                self.right_on(abs(early) < self.room / 2)
            elif early > 0:                                                        # that kick was too early
                self.n += 1
                self.speed += 12
                self.was_off("Hold it longer")
        # at a wall he can be later, and at the first one he waits there for a moment
        late = (0 if self.n != self.wall or self.length == 7 else 0.3 if self.length else 1.2)
        if self.until_it() < -self.room - self.lag - late:
            self.missed_it()
        if self.wall is None:
            self.speed -= 0.9 * (self.speed - self.slowest()) * dt
            s.x += s.way * self.speed * dt
            if self.left() < FLAGS - REACH:
                self.at_the_flags()
        else:                                                                      # from here on the wall comes exactly on a stroke
            left = max(0, self.moment(self.wall) - s.turn)
            if self.n > self.wall and not left:                                    # and there it is, but nobody pressed
                self.turned, self.state = 0, "ouch" if self.length < 7 else "reach"
            s.x = (FAR - REACH if s.way > 0 else WALL + REACH) - s.way * self.from_there * left / self.for_that

    def at_the_flags(self):
        """The wall comes in so many strokes. On his back he can't see it, so there he has to count them."""
        if self.length % 2 and self.leg < 3:
            return self.go_home()
        best = None
        for k in range(2, 11):
            if self.kind["both"] and (self.n + k) % 2 or self.now.name == "back" and k != 3:
                continue
            speed = self.left() / max(0.1, self.until_it(self.n + k))
            if best is None or abs(speed - self.speed) < abs(best[0] - self.speed):
                best = speed, self.n + k
        self.speed, self.wall = best
        self.from_there, self.for_that = self.left(), self.moment(self.wall) - self.now.turn

    def roll(self, s, dt):
        """He turns at the wall. In two of the strokes he rolls over, and in the other two both hands touch and he swings around."""
        was, self.turned = self.turned, self.turned + dt / 0.4
        s.stiff, t = 1, min(1, self.turned)
        s.rolled = not self.kind["both"] and t < 1
        s.angle = -70 * s.way * math.sin(t * math.pi) if self.kind["both"] else -360 * s.way * t
        if was < 0.5 <= self.turned and self.kind["both"]:
            s.way, s.angle = -s.way, -s.angle
        if self.turned >= 1:
            self.away(s, 345, False)

    def away(self, s, speed, auto):
        if (self.length % 2 == 0) == (s.way > 0):
            s.way = -s.way
        self.timers[1 - self.length % 2].hop(8)
        self.length += 1
        self.sound("dive")
        if self.length == 7:                                                       # all the lamps go out but one
            self.sound("breaker")
            self.darkness, self.now.body.shines, self.light.shines = 0.72, 130, 60
            for lamp in self.lamps:
                lamp.shines = 0
        self.off(speed, auto)

    def ouch(self, s, dt):
        """Nobody pressed, so his head finds the wall."""
        if not self.turned:
            self.sound("stone")
            self.shake(4)
            self.burst("stars", (s.x + 56 * s.way, TOP - 10), 8)
        self.turned += dt
        s.angle = 10 * math.sin(self.turned * 30) * (1 - self.turned)
        if self.turned > 0.8:
            self.away(s, 230, True)

    # ---- the next one goes

    def go_home(self):
        """He swims home by himself now, because you're the next one, up on the block."""
        self.state, self.from_there, self.turned, self.for_that = "home", self.left(), 0, 2.0
        self.next, self.charge, self.gone_at = Swimmer(self.leg + 1, STAND, HIGH), 0, None
        self.next.angle, self.next.wind = 8, 74

    def home(self, s, dt):
        self.turned += dt
        s.turn += dt / self.bar
        while self.until_it() < 0:                                                 # his arms go on by themselves
            self.n += 1
        left = self.for_that - self.turned                                         # in how many seconds he touches the wall
        s.x = WALL + REACH + self.from_there * max(0, left) / self.for_that
        t, down = self.next, self.is_down()
        if self.gone_at:                                                           # too early, so his arms go round like a windmill
            t.wind += 1100 * dt
            t.angle = -6 + 14 * math.sin(self.time * 16)
            if self.time > self.gone_at:
                return self.dive(230)
            return
        if down:
            self.charge = min(1, self.charge + dt / 0.35)
        t.angle, t.wind, t.knees = 8 - 14 * self.charge, 74 + 116 * self.charge, -40 + 16 * self.charge
        if self.leg == 2:                                                          # cats don't like water, and his knees say so
            t.x = STAND + 1.5 * math.sin(self.time * 38)
        if self.was_down and not down and self.charge > 0.3:
            early = self.off_by(left)
            if early > 0.2:
                self.gone_at = self.time + 0.9
                self.sound("whistle")
                self.bad(t.body)
            else:
                perfect = abs(early) < 0.09
                if perfect:
                    self.good((WALL + 60, 150), 10, "Perfect!")
                self.dive(390 if perfect else 340)
        elif left < -0.7:                                                          # nobody pressed, so he falls in by himself
            self.dive(220)

    def dive(self, speed):
        """Over the one who comes in, and into the water."""
        self.sound("tap")
        self.timers[0].hop(8)
        self.leg, self.length = self.leg + 1, self.length + 1
        self.old, self.now, self.next = self.now, self.next, None
        self.n, self.quick, self.missed, self.turned, self.taught, self.stands = 0, 1, 0, 0, 0, 0
        self.now.wind = None
        self.state, self.speed = "air", speed
        if self.leg == 3:
            self.now.body.picture = "doll_scared"
            self.after(0.34, self.now.body.say, "MROOOW!", 1.2)
        self.sound("whoosh")

    def air(self, s, dt):
        self.turned += dt / 0.55
        t = min(1, self.turned)
        s.x, s.y = STAND + 212 * t, TOP - HIGH + (HIGH + 4) * t - 90 * t * (1 - t)
        s.angle, s.stiff = -20 + 64 * t, 1
        if t >= 1:
            self.splash(s.x + 40, TOP + 10, 1.2)
            self.old.remove()
            self.off(self.speed, True)

    # ---- the last meters

    def reach(self, s, dt):
        """His hand is at the wall."""
        s.stiff, s.x = 1, WALL + REACH
        self.state, self.turned, self.length, self.home_at = "done", 0, 8, self.time
        self.first.append("you")
        self.record_is_his = self.light_at is None
        if self.record_is_his:                                                     # nobody was here before, so the wall is his
            self.lights_up(AMBER)
        self.sound("tap")
        self.timers[0].hop(10)                                                     # she stops the watch
        self.water(WALL + 12, TOP + 9, 0.7)
        self.burst("sparks", (WALL + 6, TOP), 12)
        self.run(self.ending())

    def done(self, s, dt):
        """He holds on for a moment. Then he lets go, floats back a bit, and sees who was here first. With a new record he jumps out of the water, and he's a cat."""
        was, s.stiff, self.turned = self.turned, 1, self.turned + dt
        if self.record_is_his:
            t, was = (self.turned - 0.75) / 0.85, (was - 0.75) / 0.85
            if was < 0 <= t:
                self.splash(s.x - 20, TOP + 10, 0.8)
            s.rolled = 0 <= t < 1
            if s.rolled:
                s.x, s.y, s.angle = WALL + REACH + 74 * t, TOP - 6 - 400 * t * (1 - t), 720 * t
                return
            if was < 1 <= t:
                self.splash(s.x, TOP + 12, 1.4)
                s.body.say("MROOOW!", 1.4)
        t = clamp((self.turned - 0.75) / 0.6, 0, 1)
        t = t * t * (3 - 2 * t)
        won, wave = self.first[0] == "you", math.sin(self.time * 11)
        s.x, s.angle = WALL + REACH + 74 * t, (50 if won else 40) * t
        s.y = TOP + (20 - 16 * abs(math.sin(self.time * 5.5)) if won else 17 + 2 * math.sin(self.time * 3)) * t
        if t:
            s.wind, s.knees = (-95 + 14 * wave if won else 44 + 12 * math.sin(self.time * 4)) * t, 14 * math.sin(self.time * 8)

    # ---- what you see

    def where(self, n):
        """Where the ring of light is: at the hand, and at the feet when they kick."""
        s, x = self.now, 64
        if n % 2 and self.kind["both"]:
            x = -58 if s.name == "breast" else -20
        return s.x + s.way * x, s.y + 1

    def show_ring(self):
        """A ring of light closes around the place where the hand goes in."""
        near, spot = 9, None
        if self.state == "swim" and (self.wall is None or self.n <= self.wall):
            near, spot = self.until_it(), self.where(self.n)
        elif self.state == "home" and self.charge > 0.3 and not self.gone_at:
            near, spot = self.for_that - self.turned, (WALL + 4, TOP + 4)
        if spot is None or near > 0.62 or self.kicks_alone():
            self.ring.points = []
        else:
            x, y = spot
            r = 7 + 30 * clamp(near / 0.55, 0, 1)
            self.ring.points = [(x + r * math.cos(a * math.pi / 8), y + r * math.sin(a * math.pi / 8)) for a in range(17)]
        self.tip.show(*self.which_key(near))
        word, s = self.off_word, self.now
        word.alpha = clamp(4 * (self.spoke + 1 - self.time), 0, 1) if word.text and self.state in ("swim", "under", "roll", "ouch") else 0
        word.x, word.y = s.x + 120 * s.way, TOP + 42

    def kicks_alone(self):
        """In breaststroke you kick when you let go, so there's nothing to do for somebody who doesn't hold it."""
        return self.state == "swim" and self.now.name == "breast" and self.n % 2 == 1 and not self.is_down()

    def which_key(self, near):
        """The key he needs next, what it does, and if it's time. It's there for every new stroke and at every wall, and it comes back when he misses one."""
        s, n, tip = self.now, self.n, self.tip
        if self.state == "ready" and self.awake:
            tip.x, tip.y = s.x + 84, TOP - 46
            return ("space", "Let go!") if self.beep else ("space", "Keep holding", False) if self.charge else ("space", "Hold")
        if self.state == "home" and not self.gone_at:
            tip.x, tip.y = WALL + 104, TOP - 60
            return ("space", "Hold") if self.charge <= 0.3 else ("space", "Let go!") if near < 0.16 else ("space", "Keep holding", False)
        if self.state == "under" and not self.auto and self.is_down():
            tip.x, tip.y = s.x + 20 * s.way, TOP - 36
            return ("space", "Let go!") if self.behind() > FLAGS - 70 else ("space", "Keep holding", False)
        if self.state != "swim" or self.wall is not None and n > self.wall:
            return ()
        x = self.where(0)[0]
        tip.x, tip.y = x + 22 * s.way, TOP - 48
        if n == self.wall and self.length < 7:
            return "space", "Hold", near < 0.16
        if self.taught > 5 and not self.missed:
            return ()
        if s.name == "breast":
            return ("space", "Let go", near < self.room) if n % 2 and self.is_down() else ("space", "Hold", n % 2 == 0 and near < self.room)
        if s.name == "fly":
            return "space", "Kick" if n % 2 else "Arms", near < self.room
        return ("right", "Right", near < self.room) if self.last == "left" else ("left", "Left", near < self.room)

    def rises(self, bubble):
        yield bubble.glide(bubble.x + random.uniform(-10, 10), TOP + 6, random.uniform(0.4, 0.9))
        bubble.remove()

    def look(self, dt):
        """The view follows a moment late, so you feel every push."""
        s = self.now
        there = LEFT if self.state in ("home", "ready") else clamp(s.x - 320 + 60 * s.way, LEFT, RIGHT - 640)
        if self.length == 7:                                                       # on the last meters you see the wall
            there = max(LEFT, there - 130 * clamp((660 - s.x + WALL) / 260, 0, 1))
        elif self.length > 7:
            there = LEFT + 34
        self.camera += (there - self.camera) * min(1, 5 * dt)
        cam = self.camera
        self.fans.x = 700 + 0.65 * cam
        for one, i, picture, fast in self.wide:
            one.x = 344 + 688 * (math.floor((fast * cam - 26) / 688) + i) + (1 - fast) * cam + (4 * math.sin(self.time * 1.3) if picture in ("glint", "far_water") else 0)
        for rope in self.ropes:
            self.rope_goes(rope)
        if random.random() < 1.4 * dt:                                             # somebody up there takes a picture
            self.burst("sparks", (cam + random.randint(20, 620), random.randint(80, 130)), 1)
        s.feet.alpha = 1 if self.state in ("swim", "home") else 0
        run, there = self.runner, clamp(s.x - 70 * s.way, WALL + 90, FAR - 60)
        if abs(there - run.x) > 14 or run.running:
            run.x += clamp(there - run.x, -235 * dt, 235 * dt)
            run.running = abs(there - run.x) > 2
        you = self.next or (s if self.state in ("ready", "air") else None)
        self.rank.alpha = 1 if you and self.awake or self.going and self.state in ("swim", "under", "done") else 0
        if you:
            self.place_is, self.place_since = 0, 0
            self.rank.text, self.rank.color = "You", "#ffffff"
            self.rank.x, self.rank.y = (you.x + 92, you.y + 4) if self.next else (you.x - (80 if self.leg == 3 and self.state == "air" else 34), TOP - 78 if self.state == "ready" else you.y - 56)
        if cam < 60:                                                               # farther away nobody sees the bench
            self.on_deck(dt)

    def rope_goes(self, rope):
        """It's as long as the pool, but there are only as many pieces of it as you can see. fast is 1 in the pool, and more is closer to us."""
        pieces, picture, wide, fast, was = rope
        middle, step = self.camera + 320, wide / fast
        first = rope[4] = math.floor((middle - 342 / fast - WALL) / step)
        if fast == 1 and first == was:                                             # the ones in the pool lie still
            return
        for k in range(first, first + len(pieces)):
            one, x = pieces[k % len(pieces)], WALL + (k + 0.5) * step
            one.x = middle + (x - middle) * fast
            if first != was:
                one.alpha = 1 if WALL < x < FAR else 0
                one.picture = picture + ("_red" if min(x - WALL, FAR - x) < FLAGS - 60 else "")

    def on_deck(self, dt):
        """Whoever is in the water or on the block isn't at the bench at the same time. The others jump when it goes well."""
        for n, one in enumerate(self.team):
            up = n == self.leg or n in self.gone_in or self.next and n == self.leg + 1 or self.state == "air" and n == self.leg - 1
            one.alpha = 0 if up else min(1, one.alpha + 3 * dt)
            happy = self.streaking > n or self.state == "home"
            if n < 3:
                one.picture = ("cheers_" if happy else "waits_") + STROKES[n]["name"]
            one.z = (BENCH if n < 3 else FLOOR) + 7 * abs(math.sin(self.time * 5 + n)) * happy
        self.team[3].angle = 1.6 * math.sin(self.time * 38) * (self.leg > 0)       # soon it's the cat's turn, and he knows it

    def how_far(self):
        """All of it so far. On the way there it counts from one wall, and on the way back from the other."""
        far = self.now.x - WALL if self.length % 2 == 0 else FAR - self.now.x
        if self.length == 7:                                                       # at the end only his hand counts
            far *= (FAR - WALL) / (FAR - WALL - REACH)
        return self.length * (FAR - WALL) + (clamp(far, 0, FAR - WALL) if self.length < 8 else 0)

    def go_on(self, dt):
        """The light swims too. It's never far away, and on the last length it hardly waits for anybody. After eight lengths it stays at the wall."""
        if not self.going:
            return
        if self.stands:                                                            # while his hand waits, nobody swims away from him
            dt *= 0.25
        lead = self.how_far() - self.beaten
        if self.length < 7:
            pace = 212 + clamp(lead / 2, -140, 80)
        else:                                                                      # whoever is far ahead still hears it coming, and nobody loses sight of it
            pace = LAST * (1 - 0.03 * self.easy) + (0 if self.home_at else clamp((abs(lead) - 70) / 7, 0, 24) * (1 if lead > 0 else -1))
        self.beaten = min(ALL, self.beaten + dt * pace)
        n, far = divmod(self.beaten, FAR - WALL)
        self.light.x = clamp(WALL + far if n % 2 == 0 else FAR - far, WALL, FAR)
        if self.beaten == ALL and self.light_at is None:
            self.light_at = self.time
            self.light_is_there()
        for i, one in enumerate(self.lanes):
            self.rivals[i] = min(ALL, self.rivals[i] + dt * pace * RIVALS[i][1])
            if self.rivals[i] < ALL:
                self.beside(i, one, dt)
            else:
                self.at_the_wall(i, one, dt)
        self.says_who_leads()

    def beside(self, i, one, dt):
        """The others are a body length away from him, so nobody mixes them up, and whoever swims past isn't there for that moment. On the last meters they're exactly where they are. They do the same four strokes."""
        mine, near = self.how_far(), 0 if self.length < 7 else clamp(1.2 - self.left() / FLAGS, 0, 1)
        apart = self.rivals[i] - mine
        if apart * self.sides_of[i] < -40 * (1 - near):
            self.sides_of[i] = -self.sides_of[i]
        apart = max(apart, (BEFORE + 60 * i) * (1 - near)) if self.sides_of[i] > 0 else min(apart, -(BEHIND + 60 * i) * (1 - near))
        self.shown[i] += clamp(apart - self.shown[i], -260 * dt, 260 * dt) if self.shown[i] else apart
        n, far = divmod(clamp(mine + self.shown[i], 0, ALL - 1), FAR - WALL)
        if n == 7:
            far *= 1 - TOUCH / (FAR - WALL)
        one.x, one.flip = WALL + far if n % 2 == 0 else FAR - far, n % 2 == 1
        one.alpha = max(near, clamp((abs(one.x - self.now.x) - 90) / 40, 0, 1))
        step = int(self.time * 5 + i) % 3
        if step != self.steps[i]:
            self.steps[i] = step
            one.picture = "%s%d-%s" % (("back", "breast", "fly", "crawl")[int(n // 2)], 1 + step, RIVALS[i][0])

    def at_the_wall(self, i, one, dt):
        """Somebody in another lane is there, and everybody sees which place it is. The first one throws his arms up."""
        place, words, who = self.first, self.places[i], RIVALS[i][0]
        if i not in place:
            place.append(i)
            if "you" not in place:
                self.out_of_reach(2)
            one.x, one.flip, one.alpha = WALL + TOUCH, True, 1
            words.text, words.color = self.place_of(i)
            words.alpha = 1
            words.pop(1.4)
            self.water(one.x - 26, one.y - one.z + 4, 0.3)
            self.sound("plop")
        first = place[0] == i
        one.x += clamp(WALL + TOUCH + 50 * i - one.x, -60 * dt, 60 * dt)
        one.picture = ("happy-" if first else "breast1-") + who
        one.z = one.y - RIVALS[i][2] + (4 + 5 * abs(math.sin(self.time * 6)) if first else 1.5 * math.sin(self.time * 3 + i))
        words.x, words.y = WALL + TOUCH + 50 * i, one.y - one.z - 42

    def place_of(self, who):
        """What stands over somebody who has touched the wall, and in which color."""
        n = self.first.index(who)
        return ("1st", "2nd", "3rd")[n], "#ffffff" if n else AMBER

    def light_is_there(self):
        """The light is at the wall, and it stays there. When nobody was faster the whole wall lights up."""
        if self.home_at is None:
            self.out_of_reach(3)
            self.lights_up(MINT)
        self.light.shines = 120
        self.burst("sparks", (WALL + 4, TOP), 10)
        self.record.align = self.apart.align = "right"
        self.record.y, self.apart.y, self.apart.size = 232, 264, 2
        self.apart.pop(1.3)

    def lights_up(self, color):
        """The wall gets light in the color of whoever was there first."""
        self.glow.tint, self.glow.alpha = color, 1
        self.glow.flash()
        self.edge.color, self.edge.alpha = color, 0.9

    def says_who_leads(self):
        """His place stands over him, and at the light it says how far away it is. Before he goes it only says who you are."""
        s, mine = self.now, self.how_far()
        if self.state == "done":
            self.rank.text, self.rank.color = self.place_of("you")
            self.rank.x, self.rank.y = max(s.x + (46 if self.record_is_his else 8), WALL + 146), TOP - 78 + 12 * (s.x > WALL + 100)
            return self.light_says()
        place = 1 + len([i for i, one in enumerate(self.rivals) if one > mine or i in self.first])
        if place != self.place_is and (self.place_is == 0 or self.time - self.place_since > (2.5 if self.length < 7 else 0.8)):
            self.place_is, self.place_since = place, self.time
            self.rank.text, self.rank.color = ("1st", "2nd", "3rd")[place - 1], AMBER if place == 1 else "#ffffff"
            self.rank.pop(1.3)
        if self.state in ("swim", "under"):
            self.rank.x, self.rank.y = s.x - 34 * s.way, TOP - 78
        if self.time - self.told > 0.2:
            self.told, feet = self.time, (self.beaten - mine) / FOOT
            self.apart.text = "right next to you" if abs(feet) < 1 else "%d f%st %s" % (abs(feet), "oo" if abs(feet) < 2 else "ee", "ahead of you" if feet > 0 else "behind you")
        self.light_says()

    def light_says(self):
        """While it swims it says how far away it is, and at the wall how many seconds faster or slower than you it was."""
        if self.light_at is None:
            self.record.x = self.apart.x = clamp(self.light.x + 5, self.camera + 12, self.camera + 628 - 4.6 * max(10, len(self.apart.text)))
            if self.home_at is not None:
                self.apart.text = "still swimming"
            return
        faster = (self.time if self.home_at is None else self.home_at) - self.light_at
        self.apart.text = "%.1f seconds ago" % faster if self.home_at is None else "%.1f seconds %s" % (max(0.1, abs(faster)), "faster" if faster >= 0 else "slower")
        self.record.x = self.apart.x = max(WALL - 12, self.camera + 12 + 9 * len(self.apart.text))

    def what_now(self):
        """What his hands do right now."""
        if self.state == "ready":
            return ("Let go!" if self.beep else "Hold Space until he says Go!",) if self.awake else None
        if self.state == "home":
            return ("You're next! Hold Space", "Let go when he touches the wall.")
        if self.state == "under" and not self.auto:
            return ("Hold it until you're under the flags",)
        if self.length == 7 and self.light_at is not None:
            return ("The light's there. Swim to the wall!",)
        if self.length == 7 and self.wall is not None:
            return ("There's the wall! Don't stop now!",)
        if self.state == "swim" and self.wall is not None:
            left = self.wall - self.n
            if self.now.name == "back" and left > 0:
                return ("%d more stroke%s, then hold Space" % (left, "" if left == 1 else "s"), "On your back you can't see the wall, so count.")
            now = ("The wall! Hold Space now!",)
            return now if left < 1 and (self.until_it() < 0.3 or self.said == now) else ("Here comes the wall! Hold Space there",)
        if self.state in ("under", "air", "swim"):
            return (self.kind["title"] + ": " + self.kind["how"], ("%d good strokes" if self.good_ones >= self.enough else "%%d of %d good strokes" % self.enough) % self.good_ones if self.good_ones else None)

    def on_top(self):
        now = self.what_now()
        if now and now != self.said and not self.over:
            self.said = now
            Pool.__bases__[0].call(self, *now)

    def play(self):
        """The lamps go on, one row after the other, and then it's quiet."""
        for dark in (0.76, 0.5, self.evening):
            yield 0.55
            if self.going:                                                         # on the start card they swim already
                return
            self.sound("breaker")
            self.darkness = dark
            for lamp in self.lamps:
                lamp.shines = 150
        self.awake = True
        self.run(self.key_until(lambda: self.charge, self.now.body, 60, -60))
        yield self.until(lambda: self.over)

    # ---- the end

    def ending(self):
        """For a moment it's quiet, and then the whole hall sees who was first."""
        won, place, t = self.light_at is None, self.first.index("you"), self.now
        first, apart = not place, (ALL - self.beaten) / LAST if won else self.home_at - self.light_at
        apart = max(0.1, apart)
        Pool.__bases__[0].call(self)
        self.slow(1.1, t.body)
        yield 0.7
        self.darkness = 0.14
        for lamp in self.lamps:
            lamp.shines = 150
        self.sound("breaker")
        if first:
            self.earn(2)
        if won:
            self.earn(3)
        big = "NEW RECORD!" if won else "So close!" if first and apart < 1 else ("First place!", "Second place!", "Third place!")[place]
        Words(big, 320, 72, size=3, color=AMBER, layer="screen").pop()
        Words("You were %.1f seconds faster than the light." % apart if won else "The light was %.1f seconds faster than you." % apart, 320, 92, plate=True, layer="screen")
        if not won and not first:
            self.sound("groan")
        self.cheer(None, 4)
        self.fans.wave(1.6)
        for i, name in enumerate(("fly", "breast", "back")):                       # the other three don't wait for the stairs
            self.gone_in.append(2 - i)                                              # and then nobody is left at the bench
            self.run(self.jumps_in(2 - i, WALL + 222 + 60 * i))
            yield 0.3
        for i in range(6):
            self.burst("confetti" if won else "drops", (random.randint(60, 560), 70), 14)
            yield 0.3
        self.finish("You swam the medley relay!", "%d good strokes" % self.good_ones, "%.1f seconds %s than our record" % (apart, "faster" if won else "slower"))

    def jumps_in(self, n, x):
        start = self.team[n].x
        one = Swimmer(n, start, 40)
        one.body.shines = 0
        one.rolled, t = True, 0
        while t < 1:
            t = min(1, t + self.dt / 0.7)
            one.x, one.y, one.angle = start + (x - start) * t, TOP - 76 + 82 * t - 330 * t * (1 - t), 720 * t
            one.ball.scale = 0.6 + 0.4 * min(1, 1.5 * t)                           # they come from the bench, and that's a bit away
            one.place(self.time)
            yield
        self.splash(x, TOP + 12, 1.3)
        # all three look at him, and nobody has an arm in front of his face. whoever swims face down has to turn around and lean back for that
        one.way, lies, up = (1, -78, 0) if one.name == "back" else (-1, 50, -52)
        one.body.picture = "doll_%s_laughs" % one.name
        one.rolled, one.angle, one.stiff, one.apart = False, lies, 1, 18 if one.name == "back" else 34
        while True:                                                                # and there he is again, with both arms up
            one.y, one.wind = TOP + (2 if one.name == "back" else 16) - 9 * abs(math.sin(self.time * 6 + n)), up + 14 * math.sin(self.time * 12 + n)
            one.place(self.time)
            yield

    def demo(self):
        """All four of them for a moment, and the light that swims right in front of him."""
        self.darkness, self.awake, self.going = 0.1, True, True
        while True:
            for n in range(4):
                self.now.remove()
                self.now, self.leg, self.n, self.wall, self.missed = Swimmer(n, 700), n, 0, None, 0
                self.state, self.speed, self.quick, self.now.stiff, self.now.turn, self.now.leap = "swim", 230, 1, 0, -0.35, 26
                self.length, self.camera, till = 2 * n, 440, self.time + 3
                self.beaten, self.rivals, self.shown = self.how_far() + 90, [self.how_far() - 300, self.how_far() + 420], [0.0, 0.0]
                self.sides_of = [-1, 1]
                while self.time < till:
                    if self.until_it() < 0.02:
                        self.right_on(False)
                    yield
