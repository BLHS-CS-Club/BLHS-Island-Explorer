"""Where tryouts are: home plate in the evening, and behind the fence there's water, boats and Mount Rainier. It gets dark while he plays."""
import math
import random

from minigame import Actor, Words, clamp, people, pictures

from plate import MOUND, Plate, mix, whole

people("boy-backpack boy-knit-hat")                    # they climb the mountain
whole(64, 72, "kid_set kid_up kid_over kid_side kid_under kid_done kid_sorry kid_look")
whole(190, 150, "batter_ready batter_hit batter_through batter_done batter_spin_1 batter_spin_2 batter_spin_3 batter_sit batter_empty")
whole(688, 384, "try_dusk try_dark try_lit try_lake try_summit")
whole(688, 26, "try_fence")
whole(378, 292, "try_beam")
whole(142, 108, "try_box")
whole(96, 96, "try_glow")
for when in ("gold", "dusk", "dark"):
    pictures("try_water_%s.png" % when, 688, 36, " ".join(["water_%s_%d" % (when, n) for n in range(4)]), whole=True)
pictures("try_piles.png", 38, 22, "pile_1 pile_2 pile_3 pile_4 pile_5 pile_6 pile_7 pile_8 pile_9 pile_10", whole=True)
# two on the left and three on the right. arms down, arms up, and up while one of them hops
pictures("try_front_left.png", 180, 122, "left_0 left_1 left_2 left_3", whole=True)
pictures("try_front_right.png", 244, 122, "right_0 right_1 right_2 right_3", whole=True)
pictures("try_rowers.png", 72, 60, "rower_1 rower_1_up rower_2 rower_2_up rower_3 rower_3_up", whole=True)
pictures("try_moths.png", 72, 56, " ".join(["moths_%d" % n for n in range(12)]), whole=True)
pictures("try_geese.png", 140, 54, "geese_0 geese_1", whole=True)

GOLD, DUSK, DARK, LIT = 0, 1, 2, 3                     # how far the evening is
# the same things in the low sun, after it's gone, at night and under the lamps
FAR = "#fff0d8", "#b094c0", "#4c5c90", "#6070a4"
FIELD = "#fff0d8", "#b898c0", "#5c6aa0", "#c4c2c8"
THOR = "#fff0dc", "#c8a8cc", "#6a76ae", "#fff8e8"
BOATS = "#fff2dc", "#d0aacc", "#c0a49c", "#ccb0a4"
HEADS = "#e0c4ae", "#8c76a2", "#3a4272", "#8488b0"
HOLDS = 5                                              # so many balls fit in a boat
HOMES = 226, 330, 446                                  # where the three of them wait
LAMPS = (34, 62), (606, 62)
SKIES = "try_gold", "try_dusk", "try_dark", "try_lit"
WATERS = "gold", "dusk", "dark"


def between(colors, m):
    """The color of this moment."""
    i = min(int(m), 2)
    a, b, k = colors[i], colors[i + 1], m - i
    return "#" + "".join(["%02x" % int(mix(int(a[n:n + 2], 16), int(b[n:n + 2], 16), k)) for n in (1, 3, 5)])


class Evening(Plate):
    scene = "try_gold"
    moves = []

    def place(self):
        """Everything that's there before the first ball. What never moves is in the paintings already, because every thing here costs a slow laptop time."""
        self.mood = self.mood_to = GOLD
        self.mood_speed, self.dyed, self.dyed_at, self.turns = 1, [], -1, 0
        # two paintings of the sky and two of the water, and the upper one comes in slowly
        self.sky = [Actor("try_dusk", 320, n, z=n - 342, layer="floor", alpha=0, shadow=False) for n in range(2)]
        self.water = [Actor("water_gold_0", 320, 3 + n, z=3 + n - 141, layer="floor", alpha=1 - n, shadow=False, when="gold") for n in range(2)]
        self.hook = self.dye(Actor("try_hook", 456, 44, shadow=False, joint="top", swings=5), FAR)
        self.mist = [self.dye(Actor("try_mist", x, 98 + n, shadow=False, alpha=0.24, scale=0.8, n=n), ("#ffffff", "#c48cb0", "#33457c", "#33457c")) for n, x in enumerate((90, 520))]
        self.geese = Actor("geese_0", 760, 92, shadow=False, way=-1, waits=5)
        self.beams, self.moths = [], []
        self.fence = self.dye(Actor("try_fence", 320, 160, shadow=False), ("#ffffff", "#b8a4cc", "#8090c4", "#a8b0cc"))
        self.board = self.dye(Actor("try_board", 116, 168, shadow=False), FIELD)
        self.cards = [Words("45", 95, 127, size=2, color="#ffd24a"), Words("0", 141, 127, size=2, color="#ffd24a")]
        self.gulls = [self.dye(Actor("gull-standing", x, y, shadow=False, scale=0.7, home=(x, y)), FAR) for x, y in ((40, 144), (392, 139))]
        self.kid = self.dye(Actor("kid_set", 320, MOUND, shadow=False), THOR)
        self.long = Actor("kid_set", 320, MOUND, angle=-118, tint="#1c1030", alpha=0.34, layer="floor", shadow=False, joint="bottom")
        self.thor = self.dye(Actor("batter_ready", 252, 294, shadow=False), THOR)
        self.fronts = [self.dye(Actor(name + "_0", x, 334, shadow=False, name=name, home=x, up=0), HEADS) for name, x in (("left", 73), ("right", 557))]
        self.boats, self.sway, self.beat = [], 0, 0      # beat is 1 when they clap, and then it fades
        self.be(GOLD)

    # ---- the light

    def dye(self, who, colors):
        self.dyed.append((who, colors))
        who.tint = colors[0]
        return who

    def be(self, m):
        self.mood = m
        if abs(m - self.dyed_at) < 0.03 and m != self.mood_to:
            return                                     # nobody sees smaller steps than that
        self.dyed_at = m
        n = min(int(m), 2)
        for k in (0, 1):
            self.sky[k].picture = SKIES[max(n + k, 1)]
            self.sky[k].alpha = (1 if n else 0) if not k else m - n
            self.water[k].when = WATERS[min(n + k, 2)]
            self.water[k].alpha = 1 if not k else m - n if n < 2 else 0
        if self.long:
            self.long.alpha = 0.34 * (1 - m * 1.4)
            if m > 0.7:                                # no sun, no shadow
                self.long.remove()
                self.long = None
        for who, colors in self.dyed:
            if not who.gone:
                who.tint = between(colors, m)
        for b in self.boats:
            b.glow.alpha = clamp(m - 0.3, 0, 1) * 0.75

    def evening(self, m, seconds):
        """It gets that late, in so many seconds."""
        self.mood_to, self.mood_speed = m, abs(m - self.mood) / seconds

    def lamps_on(self):
        """Clunk, clunk."""
        for n, (x, y) in enumerate(LAMPS):
            self.sound("breaker")
            self.shake(2, 0.15)
            beam = Actor("try_beam", x + (141 if n == 0 else -141), 312, layer="air", flip=n == 1, shadow=False)
            self.beams.append(beam)
            for k in (0.9, 0.2, 1):
                beam.alpha = k
                yield 0.06
            self.evening(DARK + 0.5 * (n + 1), 0.25)
            self.moths.append(Actor("moths_0", x, y + 38, layer="air", shadow=False, n=n))
            yield 0.5

    def lamps_off(self):
        self.sound("breaker")
        for one in self.beams + self.moths:
            one.remove()
        self.beams, self.moths = [], []
        self.evening(DARK, 0.3)

    # ---- the boats

    def boat(self, k, x, to):
        """Somebody rows in, with a net and a lantern."""
        name = "rower_%d" % (k + 1)
        b = self.dye(Actor(name, x, 137 + k * 0.1, shadow=False, name=name, home=to, wants=to, has=0, low=0, sinks=0, jump=0, high=0, row=56, n=k), BOATS)
        b.glow = Actor("try_glow", x, 160, scale=1.1, alpha=0, shadow=False, layer="floor")
        b.attach(b.glow, 0, 30, behind=True)
        b.pile = None                                  # there's nothing in it yet
        b.glow.alpha = clamp(self.mood - 0.3, 0, 1) * 0.75
        self.boats.append(b)
        return b

    def jumps(self, b, high):
        """hop() only works for somebody who stands still, and a boat never does."""
        b.jump, b.high = 1, high

    def into_boat(self, b, k=1.3):
        """One more ball lies in it, and it sits a little lower."""
        b.has += 1
        b.sinks = min(b.sinks + k, 14)                 # deeper and somebody sees that there's no water behind the fence
        if not b.pile:
            b.pile = Actor("pile_1", b.x, 137, shadow=False)
            b.attach(b.pile, 0, -10)
        b.pile.picture = "pile_%d" % min(b.has, 10)

    # ---- the five in front

    def arms(self, seconds=0.7):
        for one in self.fronts:
            one.up = self.time + seconds

    # ---- everything that moves by itself

    def update_place(self, dt):
        t = self.time
        if self.mood != self.mood_to:
            step = self.mood_speed * dt
            m = self.mood_to if abs(self.mood_to - self.mood) <= step else self.mood + (step if self.mood_to > self.mood else -step)
            self.be(m)
        if self.beat > 0:                              # the lamps get brighter with every clap
            self.beat = max(0, self.beat - dt * 3)
            for one in self.beams:
                one.alpha = 0.72 + 0.28 * self.beat
        for b in self.boats:
            if b.x != b.wants:
                b.toward(b.wants, b.y, b.row * dt)
            if b.jump:
                b.jump = max(0, b.jump - dt * 3)
                b.z = 4 * b.high * b.jump * (1 - b.jump) - b.low
        self.turns = (self.turns + 1) % 4
        (self.wind, self.waves, self.crowd, self.birds)[self.turns](t, dt * 4)       # far away it's enough to look at things now and then

    def wind(self, t, dt):
        for one in self.mist:
            one.x += (4 + one.n * 2) * dt
            if one.x > 780:
                one.x = -140
        for b in self.boats:
            b.low += clamp(b.sinks - b.low, -9 * dt, 9 * dt)
            if not b.jump:
                b.z = 1.5 * abs(((t * 0.8 + b.n * 0.7) % 2) - 1) - b.low
            b.angle = 2.2 * math.sin(t * 1.6 + b.n * 2)

    def waves(self, t, dt):
        for one in self.water:
            if one.alpha:
                one.picture = "water_%s_%d" % (one.when, int(t * 5) % 4)

    def crowd(self, t, dt):
        for n, one in enumerate(self.fronts):
            one.picture = "%s_%d" % (one.name, 0 if one.up < t else 1 if self.sway else 2 + int(t * 6 + n) % 2)
            if self.sway:
                one.x = one.home + 5 * math.sin(t * 3.14 + n * 0.4)

    def birds(self, t, dt):
        for one in self.moths:
            one.picture = "moths_%d" % (int(t * 9 + one.n * 5) % 12)
        # every evening they fly over the lake to where they sleep, and at night they're there
        one = self.geese
        if one.waits > 0:
            one.waits -= dt if self.mood < DUSK else 0
            return
        one.x += one.way * 46 * dt
        one.picture = "geese_%d" % (int(t * 4) % 2)
        if not -110 < one.x < 770:
            one.way, one.waits = -one.way, 9

    def flies_off(self, g):
        g.picture = "gull-flap"
        self.sound("gull")
        x, y = g.home
        yield g.glide(x + random.choice((-190, 190)), 60, 1.3)
        g.x, g.y = random.choice((-20, 660)), 60
        yield random.uniform(3, 7)
        yield g.glide(x, y, 1.6)
        g.picture = "gull-standing"
