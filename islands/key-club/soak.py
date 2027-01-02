"""Year 2. Key Club raises money too. Everybody pays a dollar and throws a water balloon at him, and he'd rather stay dry."""
import math
import random

from minigame import Actor, Box, Game, KeyPlate, Line, Words, clamp, people, pictures, shuffled

from street import under_the_line

FEET, LEFT, RIGHT = 222, 188, 452                   # the planks he runs on, and how far he gets to both sides
TALL, FLAT = 60, 28                                 # how high he is when he stands, and when he slides on his back
RUN, JUMP, AIR = 235, 58, 0.6
LOW, MIDDLE, HIGH = 12, 37, 59                      # how high over the planks a balloon hits the wall
CLOSE, FAR = 56, 130                                # closer than this pays one more, and nobody pays for one that's farther away
SLOT = 68, 156                                      # where the coins go into the roof of the house
WINDOWS, EACH = 8, 28                               # how many windows it has, and how many dollars light one up
TUB_Y = 68                                          # how high the middle of the tub hangs
STUCK = "boy-teal-shirt"
PANES = [(38, 158), (79, 158), (38, 120), (58, 120), (79, 120), (38, 84), (58, 84), (79, 84)]
COLORS = "red gold blue pink".split()
BACKS = [(26, 4), (112, 0), (198, 2), (284, 7), (370, 5), (456, 1), (542, 8), (628, 3)]

pictures("soak_thor.png", 96, 84, ["t%d" % k for k in range(60)], whole=True)
pictures("soak_heads.png", 92, 112, ["b%d" % k for k in range(10)] + ["u%d" % k for k in range(10)], whole=True)
pictures("soak_balloons.png", 40, 44, [c + str(k) for c in COLORS for k in range(6)], whole=True)
pictures("soak_shadows.png", 80, 80, ["dark%d" % k for k in range(16)], whole=True)
pictures("soak_splat.png", 76, 76, ["splat%d" % k for k in range(4)], whole=True)
pictures("soak_wet.png", 72, 104, ["wet%d" % k for k in range(12)], whole=True)
pictures("soak_dry.png", 128, 112, ["dry%d" % k for k in range(3)], whole=True)
pictures("soak_house.png", 108, 202, ["house%d" % k for k in range(WINDOWS + 1)], whole=True)
pictures("soak_house_waves.png", 108, 202, ["waves%d" % k for k in range(WINDOWS + 1)], whole=True)
pictures("soak_splash_crown.png", 212, 163, ["crown%d" % k for k in range(4)], whole=True)
pictures("soak_robot.png", 52, 52, ["robot%d" % k for k in range(8)], whole=True)
pictures("soak_fireworks.png", 96, 96, ["fire%d" % k for k in range(24)], whole=True)
pictures("soak_pour.png", 132, 210, ["pour%d" % k for k in range(4)], whole=True)
pictures("soak_glass.png", 72, 104, ["glass%d" % k for k in range(12)], whole=True)
pictures("soak_bulbs.png", 344, 240, ["bulbs%d" % k for k in range(4)], whole=True)
pictures("soak_twinkle.png", 688, 270, ["twinkle%d" % k for k in range(3)], whole=True)
people("cousin grandmother")


class Shot:
    """One balloon that's on its way, and the shadow where it will hit."""

    def __init__(self, kind, x, high, pays, begins, seconds, start, arc, color):
        self.kind, self.x, self.high, self.pays = kind, x, high, pays
        self.begins, self.seconds, self.start, self.arc, self.color = begins, seconds, start, arc, color
        self.turns = self.waits = self.turned = self.first = False             # hers turn at the end, and the very first one waits until he has moved
        self.away = 0                               # which way the key over his head sends him, so it doesn't change its mind
        self.shows = None                           # the one that shows him a key waits right in front of him until he has done it
        self.row = None                             # the ones that come together, they only pay when all of them have missed
        self.gone = False

    @property
    def lands(self):
        return self.begins + self.seconds


class Soak(Game):
    title = "Soak the Panther"
    how = "People pay a dollar to throw a water balloon at you. If they miss, they pay again, so stay dry."
    controls = [("left right", "run"), ("up", "jump"), ("down", "slide"), ("mouse", "run there, click to jump, go low to slide")]
    arrows_by = "mouse"
    scene = "soak_fair"
    moves = ["birds", ("glitter", 122, 150, 48, 48), ("glitter", 470, 150, 92, 48), ("sway", 590, 26, 50, 90), ("steam", 97, 26)]
    goals = (100, 320, 620)
    sounds_like = "fair"
    called = "the fair"
    school = "Key Club asks every member for one hour of helping and one dollar for Ronald McDonald House."

    # ---- everything that's there from the start

    def start(self):
        self.part, self.state, self.line = "first", "free", "Get away from the shadow"
        self.shots, self.spots_on_wall = [], []
        self.paid = self.hits = self.close = 0      # all the dollars so far, how often he got wet, and how often it was close
        self.told = self.fidget = self.turn = 0
        self.dry, self.price = 0, 1                 # how many missed him in a row, and what one throw costs right now
        self.calm = self.ease = 1 + 0.2 * min(2, self.lost_rounds)         # after every hit the shadows come a little earlier, and after a lost round all of them
        self.sure = {"up": 0, "down": 0, "run": 0}  # how many times in a row he got it right, and then he doesn't need to see the key
        self.safe = None                            # where the gap is
        self.grip = 15
        self.wall = Actor("soak_wall", 320, 216, shadow=False)
        self.bulbs = Actor("bulbs0", 320, 216.4, z=-23.6, shadow=False)
        self.twinkle = Actor("twinkle0", 320, 228, layer="floor", shadow=False)
        self.sign = Words("A miss: 1 dollar", 562, 72, color="#ffe9b8", plate=True, layer=None)
        self.house = Actor("house0", 68, 226, shadow=False)
        self.lanterns = []
        for x, y in ((148, 52), (494, 40)):
            Line([(x, -14), (x, y + 2)], "#11131c", 2, layer="floor")
            self.lanterns.append(Actor("soak_lantern", x, 215, z=215 - y, joint="top", swings=5, shadow=False))
        self.lit = 0
        self.wants = None                           # the key that does something with the rope
        self.got = False
        self.thor = Actor("t9", 326, FEET)
        # a beam on the wall behind him, and where it lands on the planks
        self.light = [Box(0, 217, 74, 134, "#ffdf9a", shadow=False), Box(0, FEET + 12, 74, 16, "#ffdf9a", layer="floor", shadow=False)]
        for b in self.light:
            b.alpha = 0
        self.tip = KeyPlate(who=self.thor)
        self.vx = self.steps = 0
        self.jumpy = self.lazy = 0.0                # how much of the last seconds he was in the air, and flat on the planks
        self.way, self.air, self.flat, self.flat_for, self.asks, self.by_mouse = 1, None, False, 0, -1, False
        self.folks, self.said = [], None
        for x, who in BACKS:
            b = Actor("b%d" % who, x, 344 + who % 3 * 4, tint="#665c8c", shadow=False)
            b.who, b.down, b.home, b.beat = who, 0, b.y, random.uniform(0, 6)
            self.folks.append(b)
        self.moths = [Actor("soak_moth", 0, 230, scale=0.5, shadow=False) for k in range(3)]
        self.stuck = Actor(STUCK, 584, 231, face="south")           # a friend whose costume is wider than the door of the tent
        self.stuck.play("wait", again=True)
        self.puddles = [Actor("soak_puddle", x, FEET + 8, layer="floor", alpha=0, shadow=False) for x in (250, 392)]
        self.crate = Actor("crate", 212, 282, tint="#a898c8", shadow=False)
        self.girl = Actor("cousin", 212, 262, face="north", shadow=False)

    def play(self):
        if self._acting:
            return                                  # behind the start sign only demo() plays
        self.run(self.is_stuck())
        for part in (self.first_dollar, self.first_row, self.purple, self.the_robot, self.tuba, self.lady, self.everybody, self.tub):
            yield from part()

    def float(self, text, at, tone="plain"):
        """What he just got hangs over him on a dark sign, because nobody can read yellow letters on that target. It stops below the line on top."""
        if self.said:
            self.said.remove()
        x, y = under_the_line(at)
        self.said = sign = Words(text, clamp(x, 80, 560), y - 4, color="#ffe9b8" if tone == "good" else "#ffb49c", plate=True, layer="air")
        sign.glide(sign.x, sign.y - 14, 0.3)
        self.after(1.1, sign.remove)

    def tells(self, line):
        """What to do right now, and how many dollars it is so far."""
        self.line = line
        self.count()

    def count(self):
        self.call(self.line, "1 dollar" if self.score == 1 else "%d dollars" % self.score)

    # ---- him

    def press(self, key):
        if key in ("up", "space"):
            self.asks = self.time
        if self.part == "tub":
            self.takes(key)

    def click(self, x, y, thing):
        self.asks = self.time
        if self.part == "tub" and self.wants:
            if self.wants == "up":
                self.got = self.got or self.state == "free" and abs(x - self.rope.x) < 50
            elif (x > self.thor.x) == (self.wants == "right"):
                self.got = True

    def update(self, dt):
        if self.state == "free":
            self.runs(dt)
        for s in self.shots[:]:
            self.flies(s, dt)
        self.lives_on(dt)
        self.helps()
        # what's only there to look at takes turns, so it stays fast on a small laptop
        self.turn = (self.turn + 1) % 4
        for b in self.folks[self.turn::4]:
            b.beat += dt * 9.6
            if b.down and self.time > b.down:
                b.down, b.picture = 0, "b%d" % b.who
            b.y = b.home + 2 * math.sin(b.beat) - (5 if b.down else 0)
        if self.turn < 3:
            k, m = self.turn, self.moths[self.turn]
            lamp, q = self.lanterns[k % 2], self.time * (2.1 + 0.5 * k) + 2 * k
            m.x, m.z = lamp.x + 24 * math.sin(q) + 6 * math.sin(q * 3.1), lamp.z - 26 + 13 * math.cos(q * 1.4) - (m.y - lamp.y)
            m.flip = int(self.time * 11 + k) % 2 == 0
            return
        k = int(self.time * (3 + 2 * self.price if self.part not in ("all", "end") else 10)) % 3
        self.bulbs.picture, self.twinkle.picture = "bulbs%d" % (k if self.part != "end" else 3 if int(self.time * 5) % 2 else k), "twinkle%d" % (int(self.time * 2.6) % 3)

    def runs(self, dt):
        t = self.thor
        across, down = self.arrows
        want = across * RUN
        if across or down:
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        if self.by_mouse and self.mouse:
            far = self.mouse[0] - t.x
            want = 0 if abs(far) < 4 else clamp(far * 11, -RUN, RUN)
            down = 1 if self.mouse[1] > 250 else 0
        if want and not self.flat:
            self.way = 1 if want > 0 else -1
        asked = self.time - self.asks < 0.14
        self.fidget = max(0, self.fidget - dt * 0.6)
        # in the air
        if self.air is not None:
            self.air += dt / AIR * (1.9 if down > 0 and self.air > 0.3 else 1)
            t.z = max(0, JUMP * 4 * self.air * (1 - self.air))
            if self.air >= 1:
                self.air, t.z = None, 0
                self.burst("drops" if self.grip < 10 else "dust", (t.x, FEET), 4)
                if self.fidget > 2.7:
                    self.state = "slips"
                    self.run(self.slips())
                    return
        elif asked and self.time > self.flat_for - 0.12:
            self.air, self.asks, self.flat = 0, -1, False
            self.sound("whoosh")
            if not [s for s in self.shots if s.lands - self.time < 1.0 and abs(s.x - t.x) < 76]:
                self.fidget += 1                    # there was nothing to jump over
        # flat on his back
        if self.air is None:
            if down > 0 and not self.flat:
                self.flat, self.flat_for = True, self.time + 0.28
                if abs(self.vx) > 90:
                    self.vx = clamp(self.vx * 1.3, -320, 320)
                self.sound("cloth")
                self.burst("drops" if self.grip < 10 else "dust", (t.x, FEET), 5)
            elif self.flat and down <= 0 and self.time > self.flat_for:
                self.flat = False
        if self.flat:
            slow = (520 if self.grip > 10 else 210) * dt
            self.vx = self.vx - slow if self.vx > slow else self.vx + slow if self.vx < -slow else 0
        else:
            # he stops faster than he starts, so he stands where he wants to stand
            grip = 8 if self.air is not None else self.grip * (1.7 if not want or want * self.vx < 0 else 1)
            self.vx += (want - self.vx) * min(1, grip * dt)
        x = clamp(t.x + self.vx * dt, LEFT, RIGHT)
        if x in (LEFT, RIGHT):
            self.vx = 0
        t.x = x
        self.jumpy += ((self.air is not None) - self.jumpy) * min(1, dt / 2.5)
        self.lazy += (self.flat - self.lazy) * min(1, dt / 2.5)
        # and how he looks doing it
        if self.air is not None:
            look = 16 + min(4, int(self.air * 5))
        elif self.flat:
            look = min(45, 42 + int((self.time - self.flat_for + 0.28) / 0.05)) if self.time < self.flat_for else 45 + int(self.time * 5) % 3
        elif abs(self.vx) > 34:
            self.steps += abs(self.vx) * dt / 11.5
            look = int(self.steps) % 9
        else:
            look, t.z = 9, 2.5 * abs(math.sin(self.time * 6))
        t.picture, t.flip = "t%d" % look, self.way < 0

    def helps(self):
        """The key he needs next hangs over his head. Once he got the same thing right a few times it stays away, until he gets wet."""
        if self.part in ("tub", "end"):
            return
        key, word, now = self.needs() if self.state == "free" else (None, "", True)
        kind = key if key in ("up", "down") else "run"
        if self.by_mouse and kind != "run":
            key, word = "mouse", word if kind == "up" else "Go low, slide"
        if not key or self.sure[kind] > 4 + 4 * self.lost_rounds and not (self.safe and kind == "run"):
            return self.tip.show()
        self.tip.show(key, word, now)

    def needs(self):
        """What gets him away from the next one that would hit him, and if it's time for that."""
        t = self.thor
        if self.safe and [s for s in self.shots if s.row]:
            far = self.safe - t.x
            return ("right" if far > 0 else "left", "To the light", True) if abs(far) > 16 else (None, "Stay here", True)
        near = [s for s in self.shots if not s.turns and abs(s.x - t.x) < 32 and s.lands - self.time < 2.6]
        if not near:
            return None, "", True
        s = min(near, key=lambda s: s.lands)
        left = s.lands - self.time
        if s.kind == "wall" and s.high == LOW:
            return (None, "", True) if self.air is not None else ("up", "Jump", left < 0.58)
        if s.kind == "wall" and s.high == HIGH:
            return "down", "Slide", left < 1.0
        # the nearest place to both sides where nothing comes down
        wet = [o.x for o in self.shots if (o.kind == "rain" or o.high == MIDDLE) and not o.turns and abs(o.lands - s.lands) < 0.4]
        away = s.away or (1 if s.balloon.x < t.x else -1)
        for far in range(8, 270, 8):
            for way, more in ((away, 0), (-away, 40)):       # only towards the balloon when that's a lot shorter
                x = t.x + way * (far - more)
                if far > more and LEFT <= x <= RIGHT and min([abs(x - o) for o in wet]) > 34:
                    s.away = way
                    return "right" if way > 0 else "left", "Run", True
        return None, "", True

    def learns(self, s):
        """He got past that one the right way."""
        kind = "run" if s.kind == "rain" or s.high == MIDDLE else "up" if s.high == LOW else "down"
        if kind == "run" or (self.air is not None if kind == "up" else self.flat):
            self.sure[kind] += 1

    # ---- what they throw

    def throw(self, x, high, pays=1, seconds=1.15, start=None, arc=30, kind="wall", back=None, row=None, thing=None):
        if kind == "wall" and start is None:
            free = [b for b in self.folks if not b.down] or self.folks
            b = back or min(shuffled(free)[:4], key=lambda b: abs(b.x - x))
            self.arms_up(b, 0.4)
            start = b.x + random.choice((-22, 22)), 238
        s = Shot(kind, clamp(x, LEFT - 6, RIGHT + 6), high, pays, self.time, seconds * self.ease, start, arc, random.choice(COLORS))
        s.shadow = Actor("dark0" if kind == "wall" else "dark8", s.x, 218 if kind == "wall" else FEET + 1, shadow=False)
        s.balloon = Actor(s.color + "0", -60, 226, shadow=False)
        s.row, s.thing = row, thing
        if thing:
            s.balloon.picture = thing
        if row:
            row["left"] += 1
        self.shots.append(s)
        self.flies(s, 0)
        return s

    def arms_up(self, b, seconds):
        b.picture, b.down = "u%d" % b.who, self.time + seconds

    def flies(self, s, dt):
        if s.waits and self.time - s.begins > s.seconds * 0.55 and abs(s.x - self.thor.x) < 42:
            s.waits -= dt
            if s.waits > 0:
                s.begins += dt                      # it hangs up there until he has moved
            else:
                s.waits = False
        if s.shows and s.lands - self.time < 0.32:
            done = self.air is not None and self.air > 0.1 if s.high == LOW else self.flat
            if done or abs(s.x - self.thor.x) > 60 or self.time > s.shows:
                s.shows = None
            else:
                s.begins += dt                      # right in front of him, until he jumps over it or lies down
        q = (self.time - s.begins) / s.seconds
        if s.turns and s.seconds * (1 - q) < min(s.seconds * 0.7, 0.75 * self.ease ** 1.5):
            s.turns, s.turned = False, True
            s.x = clamp(self.thor.x + random.uniform(-26, 26), LEFT, RIGHT)
            self.sound("whoosh")
        if q >= 1:
            return self.lands(s)
        b, d = s.balloon, s.shadow
        k = min(7, int(q * 8))
        if s.kind == "wall":
            d.x += (s.x - d.x) * min(1, 16 * dt) if dt else s.x - d.x
            d.z = d.y - FEET + s.high - 40
            d.picture = "dark%d" % k
            to = d.x
            cx = s.start[0] + (to - s.start[0]) * q
            cy = s.start[1] + (FEET - s.high - s.start[1]) * q - s.arc * 4 * q * (1 - q)
            if not s.thing:
                b.picture = s.color + str(min(5, int(q * 6)))
        else:
            d.z, d.picture = -40, "dark%d" % (8 + k)
            p = clamp(1 - s.seconds * (1 - q) / 0.5, 0, 1)
            cx, cy = s.x, -40 + (FEET - 18 + 40) * p * p
            b.picture = s.color + "3"
        b.x, b.z, b.angle = cx, b.y - cy - (12 if s.thing else 22), self.time * 500 % 360 if s.thing else 16 * math.sin(self.time * 21 + s.x)

    def lands(self, s):
        self.shots.remove(s)
        s.gone = True
        s.balloon.remove()
        s.shadow.remove()
        t, far = self.thor, abs(s.x - self.thor.x)
        big = 16 if s.high == MIDDLE else 11
        if s.kind == "rain":
            hit = far < 21
        else:
            low, top = (0, FLAT) if self.flat else (t.z, t.z + TALL)
            hit = far < (38 if self.flat else 21) and s.high + big > low and s.high - big < top
            if s.high == LOW and t.z > 8:
                hit = False                         # his feet are off the planks, and that's good enough
        hit = hit and self.state in ("free", "slips")
        if s.thing:
            self.falls_down(s)
        else:
            self.bursts(s, hit)
        if hit:
            self.state = "wet"
            self.run(self.gets_wet(s))
        elif self.state in ("free", "slips") and (far < FAR or s.first):
            near = far < CLOSE
            if near:
                self.learns(s)
            if s.row is None:
                self.misses(s, near)
        if s.row:
            s.row["left"] -= 1
            s.row["dry"] = s.row["dry"] and self.state in ("free", "slips")
            if not s.row["left"] and s.row["dry"]:
                self.misses(s, True)

    def misses(self, s, near):
        """He's still dry. Whoever stays dry for a while gets more for it."""
        t = self.thor
        self.close += near
        self.dry += 1
        self.ease = max(self.calm, self.ease - 0.01)
        if self.dry in (8, 18):
            self.price += 1
            self.sign.text = "A miss: %d dollars" % self.price
            self.sign.pop(1.5)
            self.sound("right")
            self.float("Now it's %d dollars!" % self.price, (t.x, FEET - 122 - t.z), "good")
            self.told = self.time + 1.2
        if s.row:
            for b in shuffled(self.folks)[:4]:
                self.arms_up(b, 0.5)
        n = self.price * s.row["pays"] if s.row else (self.price + near) * s.pays
        if near and self.dry not in (8, 18) and self.time > self.told:
            self.told = self.time + 0.5
            self.float("%s %d dollars" % ("All of them!" if s.row else "Close!", n), (t.x, FEET - 122 - t.z), "good")
        self.earns(n, t.x if s.row else s.x, 40 if s.row else s.high)

    def bursts(self, s, hit):
        """It hits the wall or the planks, and the wall stays wet for a while."""
        if s.kind == "rain":
            c = Actor("crown0", s.x, FEET + 6, scale=0.34, shadow=False)
            self.run(self.crown(c))
            self.sound("plop")
            return self.burst("drops", (s.x, FEET - 6), 5)
        self.run(self.splat(s.x, s.high, 224 if hit else 219))
        self.burst("drops", (s.x, FEET - s.high), 9)
        self.sound("splash_big" if hit else "splash")
        if not hit:
            self.stays_wet("wet%d" % ((0 if s.high == LOW else 4 if s.high == MIDDLE else 8) + random.randint(0, 3)), s.x, s.high - 21)

    def falls_down(self, s):
        """Not everything they throw is a balloon."""
        a = Actor(s.thing, s.x, FEET + 3, z=s.high, shadow=False)
        a.toss(178 if s.thing == "soak_shoe" else 474, FEET + 4, 0.7, 40)
        self.sound("stick" if s.thing == "soak_shoe" else "pop")
        self.folks[6 if s.thing == "soak_shoe" else 1].say("Sorry, that was my shoe." if s.thing == "soak_shoe" else "I don't have any more balloons.", 1.8)

    def splat(self, x, high, y):
        a = Actor("splat0", x, y, z=y - FEET + high - 38, shadow=False)
        for k in range(4):
            a.picture = "splat%d" % k
            yield 0.05
        a.remove()

    def crown(self, c):
        for k in (0, 1, 2, 3, 2, 0):
            c.picture = "crown%d" % k
            yield 0.05
        c.remove()

    def stays_wet(self, picture, x, middle, tall=104):
        w = Actor(picture, x, 217, z=217 - FEET + middle - tall / 2, shadow=False)
        self.spots_on_wall.append(w)
        w.alpha = 0.7                               # a wall full of dark spots would hide him
        if len(self.spots_on_wall) > 5:
            self.run(self.dries(self.spots_on_wall.pop(0)))
        return w

    def dries(self, w):
        while w.alpha > 0.06:
            w.alpha -= 0.05
            yield 0.05
        w.remove()

    def gets_wet(self, s):
        """They laugh, he shakes himself like a dog, and nobody throws until he's done."""
        t = self.thor
        self.state = "wet"
        self.hits += 1
        self.ease = min(2.3, self.ease + 0.3)
        self.sure = {"up": 0, "down": 0, "run": 0}
        self.dry = 0
        if self.price > 1:
            self.price = 1
            self.sign.text = "A miss: 1 dollar"
        lost = min(1 if self.ease > 1.7 else 2, self.score)       # whoever gets hit again and again pays less back
        self.score -= lost
        self.count()
        if lost:
            self.float("They get %d back" % lost if lost > 1 else "They get 1 back", (t.x, FEET - 122), "bad")
        look = 2 if self.flat else 1 if self.air is not None else 0
        high = t.z
        self.freeze(0.07)
        self.shake(5, 0.3)
        for b in self.folks:
            self.arms_up(b, random.uniform(0.5, 1.0))
        self.sound("laugh")
        t.tint, self.vx, self.flat, self.air = "#8fb4d8", 0, False, None
        t.picture = "t48"
        t.glide(t.x, FEET, 0.05)
        t.z = high
        c = Actor("crown0", t.x, FEET + 5, scale=0.5, shadow=False)
        self.run(self.crown(c))
        while t.z > 0:
            t.z = max(0, t.z - 7)
            yield
        yield 0.42
        dry = self.stays_wet("dry%d" % look, t.x, high + 42, 112)
        dry.y = 217.5
        for k in range(9):
            t.flip = not t.flip
            t.x += 3 if k % 2 else -3
            if k % 2:
                self.burst("drops", (t.x, FEET - 34), 6)
            yield 0.055
        t.picture = "t9"
        self.state, self.asks = "free", -1
        yield 1.2
        t.tint = None

    def slips(self):
        """The planks are wet, and whoever only jumps around on them lies on his back for a moment."""
        t = self.thor
        self.fidget, self.flat = 1.4, True
        self.sound("whoosh")
        self.sound("laugh")
        self.burst("drops", (t.x, FEET), 12)
        lost = min(3, self.score)
        self.score -= lost
        self.count()
        if lost:
            self.float("You slipped! They get %d back" % lost, (t.x, FEET - 122), "bad")
        for k in (41, 42, 43, 44, 45, 46, 47, 45, 46, 44, 42):
            if self.state != "slips":
                return
            t.picture = "t%d" % k
            t.x = clamp(t.x + self.vx * 0.05, LEFT, RIGHT)
            self.vx *= 0.8
            yield 0.07
        self.state, self.flat = "free", False

    # ---- the money

    def earns(self, n, x, high):
        self.score += n
        self.paid += n
        self.count()
        self.run(self.coin(x, high, n))

    def coin(self, x, high, n):
        c = Actor("soak_coin", x, 227, z=high, shadow=False)
        yield c.toss(SLOT[0], 227, 0.5 + random.uniform(0, 0.12), 46, z=SLOT[1])
        c.remove()
        self.house.pop(1.03)
        self.sound("tap")
        self.lights()

    def lights(self):
        """Every so many dollars somebody moves into the next window."""
        n = min(WINDOWS, 1 + self.paid // EACH) if self.paid else 0
        if n > self.lit:
            self.lit = n
            self.house.picture = "house%d" % n
            self.sound("switch")
            x, y = PANES[n - 1]
            self.burst("stars", (x + 9, y + 30), 8)

    # ---- the evening, one part after the other

    def first_dollar(self):
        """A very small girl has one dollar. It hangs up there until he has moved, so the first one can't go wrong."""
        t, girl = self.thor, self.girl
        self.tells("Get away from the shadow")
        yield 0.4
        girl.hop()
        girl.say("I have one dollar.", 1.5)
        yield 0.5
        self.earns(1, girl.x, 50)
        yield 1.1
        s = self.throw(t.x, MIDDLE, 1, 1.9, start=(girl.x, 190), arc=64)
        s.waits, s.first, s.color = 5.0, True, "red"
        girl.hop(20)
        yield self.until(lambda: s.gone)
        yield 0.5
        girl.face = "north-east"
        yield 0.4
        girl.say("Again!", 1.1)
        self.sound("laugh")
        for b in shuffled(self.folks):
            self.arms_up(b, 0.9)
            yield 0.07
        yield 0.6
        girl.toss(196, 372, 0.6, 26)
        self.crate.glide(212, 330, 0.5)

    def rests(self):
        """True while he shakes himself, and then nobody throws."""
        return self.state != "free"

    def first_row(self):
        """One after the other. First he runs, then the first low one waits for him, and then the first high one."""
        self.part = "row"
        self.tells("Run away from the balloons")
        for n in range(8):
            yield self.until(lambda: not self.rests())
            lesson = {2: LOW, 4: HIGH}.get(n)
            if lesson:
                self.tells("Jump over the low ones" if lesson == LOW else "Slide under the high ones")
            elif n == 6:
                self.tells("Stay dry, every miss is a dollar")
            high = lesson or self.kind(*[MIDDLE, MIDDLE, LOW, HIGH][:2 if n < 3 else 3 if n < 5 else 4])
            s = self.throw(self.aims() if not lesson else self.thor.x, high, 1, 1.9 - 0.04 * n)
            if lesson:
                s.shows = self.time + 7
                yield self.until(lambda: s.gone)
                yield 0.3
            else:
                yield (1.75 - 0.05 * n) * self.ease ** 0.7

    def kind(self, *kinds):
        """How high the next one comes. They see it when he always does the same."""
        if self.jumpy > 0.36 and random.random() < 0.9:
            return HIGH
        if self.lazy > 0.4 and random.random() < 0.75:
            return LOW
        return random.choice(kinds)

    def aims(self):
        """Where he is, or where he'll be when he keeps running like that."""
        ahead = self.vx * random.choice((0.3, 0.6, 0.9)) if abs(self.vx) > 120 else 0
        return clamp(self.thor.x + ahead, LEFT, RIGHT)

    def purple(self):
        self.part = "purple"
        self.tells("The baseball team pays double")
        ace = self.ace = Actor("soak_ace_set", 540, 440, tint="#9e85b8", shadow=False)
        yield ace.glide(540, 320, 0.45)
        ace.say("We pay two dollars.", 1.8)
        end, n = self.time + 14.6, 0
        while self.time < end:
            if self.rests():
                yield 0.1
                continue
            n += 1
            ace.picture = "soak_ace_up"
            yield 0.34
            kind = HIGH if n == 3 else self.kind(MIDDLE, MIDDLE, HIGH, LOW) if n > 3 else MIDDLE
            ace.picture = "soak_ace_throw"
            self.sound("whoosh")
            self.throw(self.aims(), kind, 2, 1.5 if n < 4 else 1.25, start=(606, 142), arc=6)
            if n > 6 and self.ease < 1.1:
                self.throw(self.thor.x + random.choice((-60, 60)), MIDDLE, 1, 1.25)
            yield 0.3
            ace.picture = "soak_ace_done"
            yield 0.32 * self.ease
            ace.picture = "soak_ace_set"
            yield 0.34 * self.ease
        yield ace.glide(560, 450, 0.4)
        ace.remove()

    def the_robot(self):
        self.part = "robot"
        self.tells("Here come five at once")
        r = self.rob = Actor("robot2", -30, 224)
        r.glide(146, 224, 0.9)
        self.sound("motor")
        yield 0.9
        end, n = self.time + 14.6, 0
        while self.time < end:
            if self.rests():
                yield 0.1
                continue
            r.hop(8, 0.2)
            self.sound("switch")
            if n % 2 == 0:
                row = {"left": 0, "dry": True, "pays": 5}
                gap = random.choice([g for g in (225, 288, 350, 414) if abs(g - self.thor.x) > 40])
                self.tells("Stand in the light, it stays dry there")
                self.run(self.shines(gap))
                for k in range(7):
                    x = 200 + k * 41
                    if abs(x - gap) > 38:
                        self.throw(x, MIDDLE, 1, 1.9 if n else 2.3, start=(160, 190), arc=40 + k * 6, row=row)
                yield (2.2 if n else 2.6) * self.ease
            else:
                high, way = self.kind(LOW, HIGH), random.choice((1, -1))
                self.tells("Jump over them" if high == LOW else "Slide under them")
                row = {"left": 0, "dry": True, "pays": 4}
                for k in range(5):
                    self.throw(200 + 60 * k if way > 0 else 440 - 60 * k, high, 1, 1.6, start=(160, 190), arc=24 + k * 5, row=row)
                    yield 0.13
                yield 1.55 * self.ease
            n += 1
        self.sound("motor")
        yield r.glide(-40, 224, 0.8)
        r.remove()

    def shines(self, x):
        """A lamp shows where the gap is, until all of them have burst."""
        self.safe = x
        for b in self.light:
            b.x = x
        yield 0.1
        while self.safe == x and [s for s in self.shots if s.row]:
            for b in self.light:
                b.alpha = 0.34 + 0.08 * math.sin(self.time * 7)
            yield
        if self.safe == x:
            self.safe = None
            for b in self.light:
                b.alpha = 0

    def tuba(self):
        self.part = "tuba"
        self.tells("Get off the shadows on the floor")
        for p in self.puddles:
            p.alpha = 0.75
        self.grip = 5.5
        boy = self.boy = Actor("soak_tuba_boy", 690, 223)
        yield boy.glide(504, 223, 0.8)
        end = self.time + 12.2
        while self.time < end:
            if self.rests():
                yield 0.1
                continue
            boy.pop(1.18)
            self.sound("cork_pop")
            self.float("Bwoop!", (540, 128), "good")
            self.shake(2, 0.2)
            for k in range(4):
                b = Actor(random.choice(COLORS) + "4", 512, 224, z=78, shadow=False)
                b.toss(random.uniform(360, 560), 224, 0.5, 40, z=330)
                self.after(0.5, b.remove)
            yield 0.3
            for k in range(6):
                if self.rests():
                    break
                self.throw(self.thor.x + (0 if k % 3 == 0 else random.uniform(-100, 100)), 0, 1, 1.6, kind="rain")
                yield 0.5 * self.ease ** 0.7
            yield 0.3
        boy.say("I think it's full.", 1.4)
        self.burst("drops", (508, 140), 12)
        yield 1
        boy.glide(700, 223, 1.0)
        self.after(1.1, boy.remove)

    def lady(self):
        """She's from Kiwanis, and hers turn once more right before they hit."""
        self.part = "lady"
        self.tells("Her balloons turn, and then you run")
        self.crate.x, self.crate.y = 212, 330
        self.crate.glide(212, 284, 0.4)
        she = self.she = Actor("grandmother", 212, 330, face="north", shadow=False)
        yield she.glide(212, 264, 0.4)
        end, n = self.time + 10.8, 0
        while self.time < end:
            if self.rests():
                yield 0.1
                continue
            if n in (0, 5):
                she.say("Hold still, dear.", 1.6)
            she.hop(10)
            s = self.throw(self.aims(), MIDDLE, 2, 1.5, start=(she.x, 196), arc=46)
            s.turns = True
            n += 1
            yield 1.4 * self.ease ** 0.7
        she.toss(196, 380, 0.5, 20)
        self.after(0.6, she.remove)
        self.crate.glide(212, 340, 0.4)

    def everybody(self):
        self.part = "all"
        self.tells("All of them throw now, stay dry")
        self.folks[4].say("This is my last dollar!", 1.8)
        self.grip = 7
        end, n = self.time + 14, 0
        self.run(self.gull())
        while self.time < end:
            if self.rests():
                yield 0.1
                continue
            q = (0, 1, 2, 1, 0, 2, 1)[n % 7]
            if n in (2, 5):
                self.throw(self.aims(), MIDDLE, 1, 1.7, thing=("soak_shoe", "soak_toy_duck")[n == 5])
            row = {"left": 0, "dry": True, "pays": 4}
            if q == 0:
                gap = random.choice([g for g in (230, 320, 410) if abs(g - self.thor.x) > 30])
                self.run(self.shines(gap))
                for k in range(7):
                    x = 200 + k * 41
                    if abs(x - gap) > 38:
                        self.throw(x, MIDDLE, 1, 1.7, arc=20, row=row)
                yield 1.6 * self.ease
            elif q == 1:
                high = self.kind(LOW, HIGH)
                for k in range(6):
                    self.throw(200 + 48 * k, high, 1, 1.4, arc=16, row=row)
                    yield 0.09
                yield 0.95 * self.ease
            else:
                for k in range(5):
                    self.throw(self.thor.x + (0 if k % 2 == 0 else random.uniform(-80, 80)), 0, 1, 1.4, kind="rain")
                    yield 0.24
                yield 0.4 * self.ease
            n += 1
        yield self.until(lambda: not self.shots, 2)

    def is_stuck(self):
        """The costume is wider than the door of the tent, and it only comes out at the very end."""
        s = self.stuck
        yield 9
        s.say("I'm stuck.", 1.6)
        while self.part != "end":
            for k in range(4):
                s.wiggle()
                yield 0.25
            yield random.uniform(4, 8)
        s.pop(1.3)
        self.sound("cork_pop")
        yield s.toss(560, 236, 0.5, 40)
        s.say("I'm out!", 1.6)
        s.play("trick", again=True)

    def gull(self):
        """Somebody's balloon gets stolen on the way."""
        yield 3
        g = Actor("gull", 690, 231, z=150, flip=True, shadow=False)
        b = Actor("red2", 690, 231, z=100, shadow=False)
        self.sound("gull")
        while g.x > 60:
            g.x -= 190 * self.dt
            g.z = 140 + 10 * math.sin(self.time * 5)
            g.picture = "gull" if int(self.time * 7) % 2 else "gull-flap"
            if b:
                b.x, b.z = g.x - 2, g.z - 36
                if g.x < 470:
                    self.burst("drops", (b.x, 231 - b.z - 20), 14)
                    self.sound("pop")
                    b.remove()
                    b = None
            yield
        g.remove()

    # ---- the tub

    def tub(self):
        """The last part. A tub of ice water hangs over him, and the only one who can tip it is himself."""
        t = self.thor
        self.part, self.wants, self.got = "tub", None, False
        self.grip = 9
        self.tells("This time you want to get wet")
        self.tip.show()
        self.sign.alpha = 0
        self.sound("hull")
        tub = self.big_tub = Actor("soak_tub", 760, 224, z=224 - TUB_Y, joint="middle", shadow=False)
        self.ropes = [Actor("soak_short_rope", 760, 223, joint="top", shadow=False) for side in (-1, 1)]
        self.under = Actor("dark12", 760, FEET + 2, z=-40, scale=2.4, shadow=False)
        self.after(2.4, self.creaks)
        self.hangs = {"swing": 16, "tilt": 0, "at": 760, "to": 352, "tips": False}
        yield 1.9
        she = self.she = Actor("grandmother", 700, 223, face="west")
        she.glide(516, 223, 1.0)
        yield 0.9
        she.say("If that lands on you, I'll double all of it.", None)
        yield 2.2
        she.hush()                                  # the key over his head needs the room
        self.rope = Actor("soak_rope", 0, 225, joint="top", shadow=False)
        self.rope.x, self.rope.z = tub.x - 95, 225 - TUB_Y - 14
        self.sound("rope")
        self.wants = "up"
        self.tells("Pull the rope and your money doubles")
        end = self.time + 7 + 2 * self.lost_rounds
        while self.time < end and not self.got:
            far = self.rope.x - t.x
            if abs(far) < 50:
                self.tip.show("mouse" if self.by_mouse else "up", "Pull the rope")
            else:
                self.tip.show("right" if far > 0 else "left", "To the rope")
            yield
        self.tip.show()
        himself = self.pulled = self.got
        self.wants = None
        if himself:
            yield from self.swings()
        else:
            yield from self.somebody_else()
        yield from self.whoosh(himself)
        yield from self.after_it(himself)

    def creaks(self):
        """The tub hangs there, and its wood gives a little."""
        while self.part == "tub" and not self.hangs["tips"]:
            self.sound("hull")
            yield 2.4

    def pulls(self):
        """Where somebody clicks who plays with the mouse."""
        return (260, 170) if self.wants == "up" else (430, 150) if self.wants == "right" else (100, 150)

    def takes(self, key):
        """Up is for the rope, and the sides make him swing."""
        if not self.wants or self.got:
            return
        if self.wants == "up" and key in ("up", "space") and self.state == "free" and abs(self.thor.x - self.rope.x) < 100:
            self.got = True
        elif key == self.wants:
            self.got = True

    def swings(self):
        """He hangs on the rope and swings three times, and everybody counts."""
        t, h = self.thor, self.hangs
        self.state, self.flat, self.air, self.vx = "rope", False, None, 0
        self.angle = 0.0
        t.flip = t.x > self.rope.x
        while abs(t.x - self.rope.x) > 44:
            t.x += clamp(self.rope.x - t.x, -260 * self.dt, 260 * self.dt)
            self.steps += 23 * self.dt
            t.picture, t.z = "t%d" % (int(self.steps) % 9), 0
            yield
        t.picture = "t17"
        yield t.toss(self.rope.x, FEET, 0.26, 26, z=8)
        self.sound("rope")
        self.tells("Swing both ways until it tips")
        self.run(self.dangles())
        for n, way in enumerate((1, -1, 1)):
            self.wants, self.got = "right" if way > 0 else "left", False
            key = KeyPlate(self.wants, "Swing", x=self.rope.x + way * 84, y=168)
            yield self.until(lambda: self.got, 1.5)
            key.remove()
            self.wants = None
            t.flip = way < 0
            self.sound("whoosh")
            for b in self.folks:
                self.arms_up(b, 0.5)
            self.folks[3 if way > 0 else 5].say(("One!", "Two!", "Three!")[n], 0.8, big=True)
            self.swinging = way * (24, 36, 46)[n]
            h["tilt"] = (-7, -15, -24)[n]
            self.sound("hull")
            yield 0.62 if n < 2 else 0.5
        self.swinging = 0

    def dangles(self):
        """The rope turns at its upper end, and he hangs on it with his arms up."""
        t, r = self.thor, self.rope
        self.swinging, a, speed = 0, 0.0, 0.0
        while self.state == "rope":
            speed += (self.swinging - a) * 60 * self.dt - speed * 7 * self.dt
            a += speed * self.dt * 1.6
            self.angle = a
            rad = math.radians(a)
            t.angle = r.angle = -a
            t.x = r.x + math.sin(rad) * 130
            t.z = max(0, FEET - (225 - r.z + math.cos(rad) * 130))
            t.picture = "t%d" % (25 + int(self.time * 6) % 3 if abs(a) > 14 else 22 + int(self.time * 6) % 3)
            yield

    def somebody_else(self):
        """He never came near the rope, so the small girl does it for him."""
        t = self.thor
        self.tells("She pulls it for you")
        self.state = "rope"
        t.picture = "t9"
        self.hangs["to"] = clamp(t.x + 96, 280, 560)
        girl = Actor("cousin", 150, 223, face="east")
        yield girl.glide(self.hangs["to"] - 130, 223, 0.8)
        girl.jump(50, 0.5)
        yield 0.25
        self.hangs["tilt"] = -20
        self.sound("rope")
        yield 0.3
        girl.glide(150, 223, 0.7)
        self.after(0.8, girl.remove)

    def whoosh(self, himself):
        """All of it comes down."""
        t, h = self.thor, self.hangs
        x = clamp(self.rope.x if himself else t.x, LEFT, RIGHT)
        h["tips"], h["tilt"] = True, -118
        self.tip.show()
        self.state = "gone"
        self.rope.alpha = self.ropes[0].alpha = 0
        self.sound("hull")
        t.angle, t.picture, t.z = 0, "t48", 0
        t.x = x
        yield 0.22
        self.freeze(0.1)
        self.sound("wash")
        self.sound("splash_big")
        self.shake(10, 0.9)
        self.pour = Actor("pour0", x, 226, shadow=False)
        flash = Box(320, 312, 700, 330, "#eefaff", layer="air", shadow=False)
        flash.alpha = 0.85
        cubes = []
        for k in range(9):
            c = Actor("soak_ice", x, 227, z=130, shadow=False)
            side = 1 if k % 2 or x < 210 else -1                            # never on his feet, and behind him
            c.toss(clamp(x + side * random.uniform(50, 150), 140, 510), FEET - random.uniform(3, 9), 0.5 + 0.05 * k, 30 + 6 * k)
            cubes.append(c)
        front = Actor("crown0", x, FEET + 12, shadow=False)
        for k in range(24):
            self.pour.picture = "pour%d" % (k % 4)
            front.picture = "crown%d" % min(3, k // 3 if k < 16 else (24 - k) // 2)
            flash.alpha = max(0, 0.85 - k * 0.12)
            t.alpha = 0
            if k % 3 == 0:
                self.burst("drops", (x + random.uniform(-90, 90), FEET - random.uniform(10, 120)), 10)
            yield 0.05
        flash.remove()
        self.big_tub.picture = "soak_tub_empty"
        self.pour.remove()
        front.remove()
        for k in range(3):
            self.stays_wet("wet%d" % (8 + k), x - 60 + 60 * k, 92 - k % 2 * 20)
        self.small = Actor("soak_soaked_thor", x, FEET)
        self.sound("plop")

    def after_it(self, himself):
        """One second of nothing. Then all of them scream."""
        x = self.small.x
        self.call()
        yield 0.9
        last = Actor("soak_ice", x, 224, z=190, shadow=False)
        yield last.toss(x, 224, 0.4, 0, z=60)
        self.small.pop(1.1)
        self.sound("stick")
        yield 0.7
        self.folks[2].say("Great costume!", 1.2)
        yield 1.25
        self.part = "end"
        self.sound("crowd")
        before = self.score
        self.tells("It all counts double" if himself else "Next time pull it yourself")
        for k in range(12 if himself else 3):
            for b in shuffled(self.folks)[:5]:
                self.arms_up(b, 0.4)
            if himself:
                self.score = before + before * (k + 1) // 12
                self.paid += before // 12
                b = self.folks[k * 3 % 8]
                self.run(self.coin(b.x, 0, 1))
                self.count()
            self.run(self.rocket((520, 160, 600, 146, 560, 500)[k % 6], random.uniform(48, 104)))
            self.burst("confetti", (random.uniform(180, 460), 60), 10)
            if self.lit:
                self.house.picture = ("waves%d" if k % 2 else "house%d") % self.lit
            yield 0.2
        last.toss(x + 50, FEET + 3, 0.4, 20)
        # and now everybody else gets wet too
        t = self.thor
        self.small.remove()
        t.alpha, t.x, t.z, t.picture, t.tint = 1, x, 0, "t48", "#8fb4d8"
        for b in self.folks:
            b.home += 26
        self.folks[4].say("Hey!", 0.9, big=True)
        for k in range(14):
            t.flip = not t.flip
            self.burst("drops", (t.x, FEET - 40), 12)
            if k % 3 == 0:
                g = Actor("glass%d" % (8 + k // 3 % 4), random.uniform(60, 580), random.uniform(120, 260), layer="screen", shadow=False)
                g.glide(g.x, g.y + 40, 2)
            yield 0.06
        for b in self.folks:
            b.home -= 26
        self.sound("laugh")
        t.alpha = 0
        self.small = Actor("soak_thor_towel", x, FEET)
        girl = Actor("cousin", x + 46, FEET, face="west")
        girl.hop()
        yield 0.7
        self.finish("Soaked", "You made %d dollars for Ronald McDonald House." % self.score)

    def rocket(self, x, y):
        color = random.randint(0, 2) * 8
        f = Actor("fire%d" % color, x, 100, z=100 - y - 48, shadow=False)
        self.sound("firework")
        for k in range(8):
            f.picture = "fire%d" % (color + k)
            yield 0.09
        f.remove()

    # ---- what moves by itself

    def lives_on(self, dt):
        if self.part in ("tub", "end"):
            self.tub_hangs(dt)

    def tub_hangs(self, dt):
        """It swings on its hook, and it leans to the side where somebody pulls."""
        tub, h = self.big_tub, self.hangs
        h["at"] += clamp((h["to"] - h["at"]) * 2.6, -330, 330) * dt
        h["swing"] *= 1 - 0.9 * dt
        a = h["tilt"] + h["swing"] * math.sin(self.time * 2.6)
        tub.angle += (a - tub.angle) * min(1, (9 if h["tips"] else 6) * dt)
        tub.x = h["at"] + h["swing"] * 1.2 * math.sin(self.time * 2.6 + 1)
        turned = math.radians(tub.angle)
        for side, r in zip((-1, 1), self.ropes):
            # from the pole above to the ring at this side of the tub
            x, y = tub.x + side * 95 * math.cos(turned) - 14 * math.sin(turned), TUB_Y + side * 95 * math.sin(turned) + 14 * math.cos(turned)
            r.x, r.z = tub.x + side * 74, 223 + 8
            r.angle = -math.degrees(math.atan2(x - r.x, y + 8))
        self.under.x, self.under.alpha = tub.x, 0 if h["tips"] else 0.8
        if self.wants or self.state == "rope":
            rad = math.radians(tub.angle)
            self.rope.x = tub.x - 95 * math.cos(rad) - 14 * math.sin(rad)
            self.rope.z = 225 - TUB_Y + 95 * math.sin(rad) - 14 * math.cos(rad)

    def demo(self):
        """One hits him nearly, one goes under him, and what they pay lights up a window."""
        t = self.thor
        t.x = 330
        yield 0.3
        self.throw(t.x, MIDDLE, 1, 1.5, start=(self.girl.x, 190), arc=60).first = True
        yield 0.7
        yield self.hold("left", 0.24)
        yield 1.1
        self.throw(t.x, LOW, 1, 1.3).first = True
        yield 0.9
        yield self.tap("up")
        yield 1.0
        self.throw(t.x, HIGH, 1, 1.3).first = True
        yield 0.85
        yield self.hold("down", 0.6)
        yield 1.2
