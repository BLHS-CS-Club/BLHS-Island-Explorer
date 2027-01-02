"""Saturday at state: vault, bars, floor and beam in one run. Whoever falls gets up and runs on, only that lantern stays dark."""
import math
import random

from minigame import Actor, KeyPlate, Line, Words

from landings import BEAM, EASY_LIGHT, FLOOR, HALF, OFF, SIDE, WIDE_LIGHT, Landings
from vault import ARMS, GROUND, LOWS, SLOW, Vault

EVENTS = ("vault", "bars", "floor", "beam")
FIRST_BAR = 236                                         # from the table to the first bar
BARS = ((0, 118), (172, 108), (344, 98), (592, 104), (886, 106))      # how far they are from the first one, and how high
CHAIN, LONG, WAVES = 3, 188, 1.43                       # which one hangs on a chain, how long that is, and how fast it goes
SWING, AROUND, TURN = 95, 2.86, 2 * math.pi             # how far he swings on the others, how fast, and once around
AIR = (0.8, 0.85, 0.95, 1.1, 1.35)                      # how long he flies when he lets go of each


class Lanterns:
    """One for each event on a rope from the roof, and it's lit when he got through without a fall."""

    def __init__(self, game):
        self.game, self.t, self.x = game, 0, 26
        self.line = Line([(26, -20), (26, -10)], "#5d4630", 2, layer="screen")
        self.lamps = [Actor("six_state_lantern", 26, -40, joint="top", layer="screen", shadow=False, tint="#8d84a3", swings=3) for _ in EVENTS]
        self.names = [Words(name, 26, -40, 1, "#e6dcf0", layer="screen", plate=True) for name in EVENTS]
        self.lit = [None] * 4

    def comes(self, dt):
        """Down from the roof."""
        self.t = min(1, self.t + dt * 1.2)
        down = 206 * (1 - self.t) ** 2
        for i, (lamp, name) in enumerate(zip(self.lamps, self.names)):
            lamp.x, lamp.y = self.x, 26 + 51 * i - down
            name.x, name.y = self.x, lamp.y + 49
        self.line.points = [(self.x, -20), (self.x, max(-10, 180 - down))]

    def shows(self, i, good):
        if self.lit[i] is not None:
            return
        self.lit[i] = good
        lamp = self.lamps[i]
        if good:
            lamp.tint, self.names[i].color = None, "#ffd97a"
            lamp.pop(1.4)
            self.game.sound("switch")
        else:
            lamp.wiggle()


class Swing(Actor):
    """A bar on a long chain from the glass roof. It never stops."""

    def __init__(self, x, y):
        Actor.__init__(self, "six_chain_bar", x, 268, z=268 - y + LONG, joint="top", shadow=False)
        self.roof, self.way, self.goes_far = y - LONG, 0, 28

    def goes_on(self, dt):
        self.way += WAVES * dt
        self.angle = -self.goes_far * math.sin(self.way)

    def where(self, ahead=0):
        """Where the bar is in so many seconds."""
        at = math.radians(self.goes_far * math.sin(self.way + WAVES * ahead))
        return self.x + LONG * math.sin(at), self.roof + LONG * math.cos(at)

    def comes_near(self, ahead=0):
        """True when it's on his side by then."""
        return math.sin(self.way + WAVES * ahead) < -0.45


class Saturday(Landings):
    """part is vaults, hangs, flies, drops, runs, bounces, tips, leaps, tumbles, or over. When the team has him it's flies, lies and cheers."""

    def __init__(self, game, body, x):
        self.game, self.body, self.on = game, body, False
        self.vault = Vault(game, 5, x, body=body, to=(x + 156 + 118 * 5 + 126 + FIRST_BAR - ARMS * 0.86, BARS[0][1] + ARMS * 0.5))
        first = self.vault.table + FIRST_BAR
        self.bars = [(first + far, y) for far, y in BARS]
        self.floor = self.bars[-1][0] + FLOOR
        self.beam = self.floor + BEAM
        self.swing = Swing(*self.bars[CHAIN])
        self.things = [Actor("bars_mat", first + far, 292, layer="floor", shadow=False) for far in (160, 740)]
        self.things += [Actor("six_state_bar", bx, by + 162, shadow=False) for i, (bx, by) in enumerate(self.bars) if i != CHAIN]
        self.things.append(Actor("six_state_floor", self.floor, 300, layer="floor", shadow=False))
        self.stand = Actor("six_beam_end", self.beam, GROUND + 6, shadow=False)
        self.things += [self.stand, Actor("vault_mat", self.beam, 294, layer="floor", shadow=False)]
        self.ray = Actor("six_sun_ray", self.floor, 282, layer="floor", shadow=False, alpha=0)
        self.spot = Actor("six_sun_spot", self.floor, 301, z=5, layer="floor", shadow=False, alpha=0)
        self.shade = Actor("six_sun_spot", self.floor, 302, z=16, layer="floor", shadow=False, alpha=0, tint="#101830")
        self.mark = Actor("six_paw_light", self.beam - OFF, 278, layer="floor", shadow=False, alpha=0)
        self.birds = game.birds
        self.need, self.calm = 0, 9                      # which arrow he needs right now, and for how long he hasn't needed one
        self.wide = EASY_LIGHT if game.lost_rounds else WIDE_LIGHT
        self.tip = KeyPlate()
        self.shows = Actor("six_lamp_light", *self.bars[0], joint="middle", shadow=False, alpha=0)          # the bar he needs next has a light on it
        self.lamps = Lanterns(game)
        self.good = [True] * 4
        self.part, self.t, self.i, self.x, self.y, self.angle = "vaults", 0, 0, x, GROUND, 0
        self.pressed, self.last_press, self.jumps = False, -9, 0
        self.light = self.path = self.floor - 118        # where the sun is on the floor, and where it's going
        self.arms = None                                 # where the team waits for him at the end
        self.middle, self.near = 290, 0                  # how far from the left edge we see that, and how close they stand together
        self.todo = 0                                    # the bar he has to get to next, and 5 is the floor
        self.tries = self.grips = 0                      # how often he fell off the bars, and how often he held on to one
        self.rests = None                                # where the mouse was on the screen when he came down here
        self.w = self.v = self.turns = self.flips = self.lean = self.fast = 0
        self.then = "bar"                                # what comes at the end of a flight
        self.pulls, self.beat, self.free = 0, 0, False   # which way the birds pull him, how far that has got, and when he may jump off

    def goes(self, part):
        self.part, self.t = part, 0

    def go(self):
        self.on = True
        self.vault.go()

    def press(self):
        self.last_press, self.pressed = self.game.time, True
        if self.part == "vaults":
            self.vault.press()
        elif self.part == "tips":
            if self.free:
                self.jumps_off()
            else:                                        # that was no moment to jump
                self.v += random.choice((-55, 55))

    def side(self):
        """Which way he steers: the arrow keys, or the mouse, and that's softer when it's close to him."""
        game = self.game
        if game.held("left") or game.held("right"):
            return (1 if game.held("right") else 0) - (1 if game.held("left") else 0)
        if game.by_mouse and game.mouse:
            if self.rests is not None and abs(game.mouse[0] - game.camera - self.rests) < 8:
                return 0                                 # it's still lying where he let go of the bar, and that shouldn't pull him anywhere
            self.rests = None
            far = game.mouse[0] - self.body.mx
            return 0 if abs(far) < 8 else max(-1, min(1, far / 45))
        return 0

    def bar(self, i, ahead=0):
        return self.swing.where(ahead) if i == CHAIN else self.bars[i]

    def says(self):
        """What the line on top says right now."""
        if self.part == "vaults":
            return "Keep holding, and grab the bar!" if self.vault.state == "flies" else "Space on every paw, hold on the board!"
        if self.part in ("hangs", "flies") and self.then in ("bar", "first"):
            return ("Let go going up, then grab again!", "Let go going up, then grab again!", "Keep holding until the bar swings in!",
                    "Let go at the far end!", "Once around, then let go!")[self.i if self.part == "hangs" else self.todo]
        if self.part == "bounces" or self.part == "flies" and self.then == "floor":
            if self.part == "flies":
                return "Land in the light!"
            # the key says which way, and that changes too often to read it up here
            return "Get your shadow into the light!" if self.jumps == 3 else "Follow the arrow into the light!"
        if self.part == "tips" or self.part == "flies" and self.then == "beam":
            if self.free:
                return "Now flip off! Hold Space."
            if self.part == "flies":
                return "The beam! Lean when an arrow shows."
            if self.need:
                return ("The parrot pulls! Lean %s!" if self.pulls else "You're tipping! Lean %s!") % SIDE[self.need]
            return "Good! Stay up there." if self.calm > 0.3 else None
        return {"leaps": "Let go, and land on your feet!", "drops": "Up again, and on to the next one!", "runs": "Up again, and on to the next one!",
                "tumbles": "Off the beam!"}.get(self.part)

    def view(self):
        """Where the left edge of the picture wants to be."""
        if self.arms:
            return self.arms - self.middle
        if self.part == "vaults":
            v = self.vault
            return min(v.body.mx - (190 if v.state in ("runs", "hops") else 260), self.bars[0][0] - 270)
        if self.part in ("tips", "tumbles", "leaps", "over") or self.part == "flies" and self.then == "beam":
            return self.beam - 400
        if self.jumps or self.part == "flies" and self.then == "floor" and self.t > 0.3:
            return self.floor - 320
        if self.part == "hangs":
            return self.bar(self.i)[0] - 280
        if self.part == "flies":
            return self.b[0] - 290
        return min(self.floor - 320, self.x - 180)

    # ---- what he does

    def update(self, dt):
        self.swing.goes_on(dt)
        if not self.on:
            return
        self.lamps.comes(dt)
        self.t += dt
        self.key = None
        self.bright = 0
        getattr(self, self.part)(dt)
        if self.key and self.key[0] in ("left", "right") and not self.tip.text.startswith("[%s]" % self.key[0]):
            at = self.tip.x, self.tip.y                  # a new key for the other side, or the old one would hang on the wrong side for a moment
            self.tip.remove()
            self.tip = KeyPlate()
            self.tip.x, self.tip.y = at
        self.tip.show(*self.key or ())
        self.shine(dt)
        self.shows.alpha += (self.bright - self.shows.alpha) * min(1, dt * 12)

    def done(self, i):
        self.lamps.shows(i, self.good[i])

    def falls(self, i, why, y=150):
        self.good[i] = False
        self.game.out_of_reach(3)
        self.game.reads(why, self.x, y)
        self.game.sound("mat")
        self.done(i)

    def vaults(self, dt):
        """The vault has a file of its own. Here it ends on a bar and not on a mat."""
        v = self.vault
        v.update(dt)
        self.x, self.y, self.angle = v.body.mx, v.body.my, 0
        if v.state == "flies":
            left = v.air - v.t
            self.lights(0, 0.8)
            if left < 0.16 * SLOW:                       # he opens up for the bar
                v.body.be(self.x, self.y, 60 * (1 - left / 0.096), "long", flies=True)
        if v.how == "caught":
            if not v.hits[-1]:
                self.falls(0, "No push! Hold from the board on")
            self.done(0)
            self.grabs(0)
        elif v.how == "towel" and v.over:
            if self.good[0]:
                self.falls(0, "No jump! Space on the board")
            self.x = v.table + 30
            self.goes("runs")

    def flight(self, to, seconds, top, turns, then):
        """Through the air in an arc: from where he is, over top, to there, with so many turns."""
        self.a, self.b, self.air, self.then = (self.x, self.y, self.angle), to, seconds, then
        up, down = math.sqrt(max(4, self.y - top)), math.sqrt(max(4, to[1] - top))
        self.g = 2 * (up + down) ** 2 / seconds ** 2
        self.up, self.turns = math.sqrt(2 * self.g) * up, turns
        self.goes("flies")

    def flies(self, dt):
        k = min(1, self.t / self.air)
        (x0, y0, a0), (x1, y1, a1) = self.a, self.b
        self.x, self.y = x0 + (x1 - x0) * k, y0 - self.up * self.t + self.g * self.t * self.t / 2
        self.angle = a0 + (a1 + 360 * self.turns - a0) * k
        opens = self.t < 0.08 or self.air - self.t < 0.13
        self.body.be(self.x, min(self.y, y1) if k == 1 else self.y, self.angle, "long" if opens else "tuck", flies=True)
        if self.then in ("bar", "first"):
            self.lights(self.todo, 0.8)
            x, y = self.bar(self.todo)
            self.tells("Hold", self.t > 0.2 and self.then == "bar" and not self.game.hands(), (x + 54, y - 10))
        if k == 1:
            self.x, self.y, self.angle = self.b
            {"first": self.climbs, "bar": self.arrives, "floor": self.touches, "beam": self.on_beam, "team": self.caught,
             "feet": self.is_done}[self.then]()

    def tells(self, text, on=True, at=None, now=True):
        """The key next to him, and one or two words. Pale is what comes next, bright is now."""
        if on:
            self.tip.x, self.tip.y = at or (self.x + 66, self.y)
            self.key = "mouse" if self.game.by_mouse else "space", text, now

    # ---- the bars

    def lights(self, i, much):
        """The light on a bar. It gets bright when he has to let go."""
        x, y = self.bar(i)
        self.shows.x, self.shows.y, self.shows.z, self.bright = x, 240, 240 - y, much

    def to_bar(self, i, seconds, top, turns, then="bar"):
        """Over to a bar, and to where it's going to be when he gets there."""
        x, y = self.bar(i, seconds)
        lean = 48 if i == CHAIN else 60
        self.todo = i
        self.flight((x - ARMS * math.sin(math.radians(lean)), y + ARMS * math.cos(math.radians(lean)), lean), seconds, top, turns, then)

    def arrives(self):
        """At the next bar. He has to hold on, a moment too late is fine."""
        if self.game.hands() or self.game.time - self.last_press < 0.3:
            self.grabs(self.todo)
        else:
            self.lets_go("Hold Space to grab the bar")

    def lets_go(self, why):
        """Down he goes. That was it for the bars, but he still gets to the next one."""
        if self.good[1]:
            self.falls(1, why)
        else:
            self.game.reads(why, self.x, 150)
        self.tries += 1
        if self.tries > 1:                               # not the same one again, and somebody who falls all the time runs on to the floor
            self.todo = max(self.todo, self.i + 1) if self.tries < 4 else 5
        self.vy = 0
        self.goes("drops")

    def climbs(self):
        self.grabs(self.todo, False)

    def grabs(self, i, pressed=True):
        self.i, self.pressed, self.late, self.then = i, pressed and self.game.hands(), 0, "bar"
        self.todo, self.grips = i + 1, self.grips + 1
        self.game.sound("grab")
        self.game.burst("dust", self.bar(i), 6)
        self.phase, self.lean, self.fast = -0.68, -60, 240
        if i == 0:                                       # nobody sees it yet, so it can start where it fits: far away at first, and then it comes back
            self.swing.way = -0.33 - WAVES * 2.42
        elif i == 1:
            self.game.cheer(self.game.garden.fans, 0.4)
        elif i == 2:
            self.vault.remove()                          # that's far behind him
        elif i == CHAIN:
            self.game.sound("chain")
            self.game.waves()
        self.goes("hangs")

    def swings_on(self, dt):
        """How far he leans on the bar he hangs on, and if this is the moment to let go."""
        if self.i == CHAIN:                              # the chain takes him along, further than it has ever been
            chain = self.swing
            chain.goes_far = min(41, chain.goes_far + 9 * dt)
            return 1.6 * chain.goes_far * math.sin(chain.way), math.cos(chain.way) > -0.2 and math.sin(chain.way) > 0.3
        if self.i == 4:                                  # all the way around, and faster every time
            self.fast, before = min(335, self.fast + 90 * dt), self.lean
            self.lean += self.fast * dt
            if self.lean // 360 > before // 360:
                self.game.claps(None)
            return self.lean, -8 <= (self.lean + 60) % 360 - 60 <= 108
        way = self.phase + AROUND * self.t
        if self.i + 1 == CHAIN:
            self.meets(way, dt)
        return SWING * math.sin(way), math.cos(way) > -0.22 and math.sin(way) > -0.06

    def meets(self, way, dt):
        """The chain goes a little faster or slower, so that it's on his side every second time he comes up."""
        till, late = ((0.42 - way) % TURN) / AROUND, []
        for k in (0, 1):
            there = self.swing.way + WAVES * (till + k * TURN / AROUND + AIR[2])
            late.append((-TURN / 4 - there + TURN / 2) % TURN - TURN / 2)
        first = abs(late[0]) < 0.9 or till > 1 and abs(late[0]) < abs(late[1])
        self.swing.way += max(-1, min(1, late[0 if first else 1])) * 0.9 * dt

    def hangs(self, dt):
        """He swings by himself. Letting go on the way up to the right takes him over."""
        lean, good = self.swings_on(dt)
        bx, by = self.bar(self.i)
        self.angle = -lean
        self.x, self.y = bx + ARMS * math.sin(math.radians(lean)), by + ARMS * math.cos(math.radians(lean))
        self.body.be(self.x, self.y, self.angle, "long", flies=self.i == 4 and self.lean > 120)
        hold, far = self.game.hands(), self.i + 1 == CHAIN and not self.swing.comes_near(AIR[2])
        if self.i < 4:
            self.lights(self.i + 1, 0.3 if far or not good else 0.75 + 0.25 * math.sin(self.t * 30))
        beside = bx + 112, by + 6                        # his legs don't get that far
        if not self.pressed and not hold:
            self.tells("Hold", at=beside)
        elif far or self.i == 4 and self.lean < 200 or not good:
            self.tells("Hold", at=beside, now=False)
        else:
            self.tells("Let go", at=beside)
        if self.t > (8 if self.pressed else 6 if self.good[1] else 2.6) or self.lean > 1800:
            self.lets_go("Hold, then let go on the way up")                 # nobody can hang there forever, or go around forever
        elif self.pressed and not hold:
            self.late += dt
            if good:
                self.takes_off(far)
            elif self.late > 0.16:
                self.lets_go("Let go on the way up")

    def takes_off(self, far):
        i = self.i
        self.angle = (self.angle + 180) % 360 - 180
        self.game.sound("whoosh")
        if i == 4:
            around = 3 if self.lean > 240 else 2
            self.done(1)
            self.light = self.path = self.floor - 118
            self.flight((self.light, GROUND - LOWS["long"], 0), AIR[4], 40, around, "floor")
        elif far:                                        # it isn't there yet, so he does a flip over the one he has
            self.to_bar(i, 0.95, 34, 1)
        else:
            self.to_bar(i + 1, AIR[i], (48, 40, 36, 30)[i], (1, 1, 2, 2)[i])

    def drops(self, dt):
        """Down onto the mat, a roll, and up again."""
        self.vy += 620 * dt
        if self.y < GROUND - 21:
            self.y = min(GROUND - 21, self.y + self.vy * dt)
            self.x += 40 * dt
            self.angle += 420 * dt
            self.t = 0
            if self.y == GROUND - 21:
                self.body.thump(3)
        if self.t < 0.08:
            self.body.be(self.x, self.y, self.angle, "tuck")
        else:
            self.body.be(self.x, GROUND - LOWS["sits"], 0, "sits")
        if self.t > 0.5:
            self.goes("runs")

    def runs(self, dt):
        """He runs on to the next one, and it goes on from there."""
        self.x += 290 * dt
        self.y, self.angle = GROUND - 34, 0
        self.body.be(self.x, self.y - 3 * abs(math.sin(self.t * 12)), 9, "run%d" % (int(self.t * 14) % 8))
        if self.todo < 5:
            x, y = self.bar(self.todo, 0.5)
            if self.x > x - 96:
                self.to_bar(self.todo, 0.5, y - 6, 0, "first")
        elif self.x > self.floor - HALF - 10:
            self.light = self.path = self.floor - 118
            self.flight((self.light, GROUND - LOWS["long"], 0), 0.6, 170, 1, "floor")
