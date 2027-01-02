"""Year 4: Senior Night. Eight seniors bounce on the board, everybody in the stands wants to get wet, and then it's Thor's turn."""
import math
import random

from minigame import Actor, KeyPlate, Line, Words, clamp, people, pictures, shuffled
from pool import Pool

TIP, WOOD, WATER = 190, 178, 240                  # where he stands on the board, how far up its wood is, and where they come down
HIGH = [24, 40, 63, 98, 143, 202, 278, 378]       # how high he gets with so many good ones in a row
MOON = [40, 60, 110, 180, 280, 420, 600, 800]     # and Thor, on the last jump of them all
DOWN = 0.13                                       # the board takes that long to go all the way down
UP, ROLLED, SAILS = 900, 1300, 600                # how hard it pulls on the way up, rolled up, and with his arms out
ROWS = [195, 174, 153, 132, 111]                  # where the rows stand, from the front to the back. Their feet are five higher than that
SEATS = [262 + 54 * i for i in range(7)]
AMBER, GOOD, NIGHT, SOAKED = "#ffc65c", "#a8f0c0", "#bcc2e0", "#e6f1ff"
RING = [(math.cos(a * math.pi / 10), 0.5 * math.sin(a * math.pi / 10)) for a in range(21)]          # a circle that lies on the ground
WIDE = [(math.cos(a * math.pi / 14), 9 * math.sin(a * math.pi / 14)) for a in range(29)]

# everybody in the stand, once each. Then who walks the seniors to the board, and the host
STAND = ("rain1 rain2 rain3 rain4 rain5 rain6 hat1 hat2 hat3 hat4 hoodie1 hoodie2 hoodie3 glasses1 glasses2 glasses3 letterman1 letterman2 "
         "curls1 curls2 curls3 dad1 dad2 girl1 girl2 cap1 cap2 towel1 towel2 towel3 braids1 braids2 braids3 braids4").split()
FAMILY = "dad3 dad4 girl3 cap3 dad5 curls4 dad6 cap4".split()
NEAR = people("boy-letterman girl-braids boy-knit-hat girl-curls")          # four who watch from this side of the pool
pictures("stand_dry.png", 56, 76, STAND + FAMILY + ["host_dry"], whole=True)
pictures("stand_wet.png", 60, 90, [name + "_wet" for name in STAND + FAMILY + ["host"]], whole=True)
pictures("stand_back.png", 60, 90, [name + "_back" for name in STAND + FAMILY + ["host"]], whole=True)
pictures("stand_pool.png", 60, 78, [name + "_pool" for name in STAND + FAMILY + ["host"]], whole=True)
pictures("wet_floor.png", 688, 384, "wet_floor", whole=True)
WOW = ["Woo!", "Again!", "That's cold!", "My hair!", "I'm soaked!", "Do that again!", "My popcorn!"]

# who jumps, what his pictures are called, and who walks him to the board
SENIORS = [dict(look="curls", kind="first", family=("dad3",)),
           dict(look="blond", kind="sail", family=("dad4",)),
           dict(look="friends", kind="two", family=("girl3",)),
           dict(look="duck", kind="duck", family=("cap3",)),
           dict(look="glasses", kind="umbrellas", family=("dad5",)),
           dict(look="gown", kind="wind", family=("curls4",)),
           dict(look="dark", kind="scared", family=("dad6", "cap4")),
           dict(look="thor", kind="thor", family=("big_panther", "small_panther"))]
STANDS = {"friends": "two_friends", "duck": "duck_boy", "gown": "gown", "thor": "thor"}
ROLL = {"duck": "duck_boy", "gown": "gown", "thor": "tuck_thor"}
SAIL = {"duck": "duck_boy", "gown": "gown"}


class Senior:
    """Somebody on the board. up is how high over the wood he is, and the water is further down than that."""

    def __init__(self, turn, who):
        self.turn, self.look, self.kind, self.family = turn, who["look"], who["kind"], who["family"]
        self.state, self.x, self.up, self.v, self.vx, self.angle = "waits", 27, 0, 0, 0, 0
        self.level, self.beat, self.used, self.good, self.pressed, self.bounces, self.landed = 0, 0, True, False, None, 0, None
        self.rolled, self.since, self.began, self.again, self.eased, self.sank, self.wet = False, 0, None, 0, 0, False, None
        self.stops, self.stood, self.hangs, self.flown = False, 0, 0, 0                     # the board waits for him, for how long so far, and how long he may hang in the air
        self.sailed, self.aimed, self.tried, self.idle, self.taps, self.missed, self.hasty = False, False, False, 0, 0, None, False
        self.actor = Actor(STANDS.get(self.look, "stand_" + self.look), 27, 170, shadow=False, face="south")
        self.friend = None

    def picture(self, rolled, sails):
        if self.look == "friends":
            return "roll_left" if rolled else "sail_left" if sails else "stand_left"
        if rolled:
            return ROLL.get(self.look, "roll_" + self.look)
        return SAIL.get(self.look, "sail_" + self.look) if sails else STANDS.get(self.look, "stand_" + self.look)


class Again:
    """One of them in the long row, when all of them jump once more. beat is when the board throws him, and to is where he comes down."""

    def __init__(self, n, look, actor, beat, to):
        self.n, self.look, self.actor, self.beat, self.to = n, look, actor, beat, to
        self.used, self.good, self.best, self.thrown, self.out, self.level, self.taps = False, False, False, False, False, 0, 0
        self.x, self.y = 24 + 17 * n, 186 + 9 * (n % 2)


class SeniorSplash(Pool):
    title = "Senior Splash"
    how = "Tap Space when the board is all the way down, and you go higher. Then hold it to jump. Get everybody in the stands wet."
    controls = [("space", "tap to bounce, hold to jump"), ("left right", "where you fly"),
                ("mouse", "move it to steer, click to bounce, hold it to jump")]
    arrows_by = "mouse"
    goals = (80, 110, 145)
    first_star = (64, 60, 60)                          # the last splash alone is 36, so it never gets cheaper than this
    school = "On Senior Night the seniors walk to the diving board with their families, and then they all jump in."
    scene = "high"
    bounds = (0, 0, 640, 300)
    darkness = 0.24
    sounds_like = "pool"

    def start(self):
        self.cam, self.world, self.fans, self.mates = 0, [], [], []
        self.now, self.next, self.turn, self.by_mouse = None, None, 0, False
        self.lamps, self.wild, self.landing, self.show, self.last, self.wowed, self.stamped = [], 0, None, False, False, -9, 0
        self.tick, self.was_at, self.warned, self.walking = 0, None, [], 0
        self.swims, self.spots = [], []
        self.row, self.in_row, self.shiny, self.light, self.divers, self.dip, self.host, self.tapped = [], 0, 0, -1, None, 0, None, -9
        self.party = self.put(Actor("party", 320, 0, layer="floor", shadow=False), 342)
        self.puddles = self.put(Actor("wet_floor", 320, 0, layer="floor", shadow=False, alpha=0), 343)
        self.strings = [self.put(Actor("string_lights", x, 0, joint="top", shadow=False, tint="#ffe9c0", flip=i % 2 == 1), y) for i, (x, y) in enumerate(((190, 62), (402, 50), (590, 60)))]
        self.put(Actor("senior_sign", 114, 0, shadow=False), 122)
        self.board = self.put(Actor("springboard", 86, 0, joint="left", shadow=False), WOOD + 10)
        for x, y, far in ((-4, 118, 60), (27, 150, 66), (150, 128, 74), (228, 128, 74), (312, 128, 74), (387, 128, 74), (458, 128, 74), (536, 128, 74), (620, 128, 74)):
            lamp = self.put(Actor(None, x, 0, shines=far), y)
            lamp.far = far
            self.lamps.append(lamp)
        for i in range(4):                                                         # the pool is lit from inside
            self.put(Actor(None, 90 + 154 * i, 0, shines=118), 282)
        self.glow = Actor(None, TIP, 100, shines=86)
        self.sky = [Actor("night_cloud_%d" % (1 + i % 3), x, 0, shadow=False, layer="floor", alpha=0.9, far=far, by=x) for i, (x, far) in enumerate(((470, 330), (60, 420), (560, 540)))]
        self.ring, self.mark = Line([], AMBER, 2, layer="air"), Line([], AMBER, 2, layer="air")
        self.tip, self.word, self.aim, self.hard, self.hush = KeyPlate(), None, None, 0, 0        # the key he needs, what was wrong, where most of them are still dry
        self.near = [Actor(name, x, 0, layer="air", shadow=False, tint="#9aa3cc", face="north") for name, x in zip(NEAR, (22, 68, 576, 622))]
        self.ducks = 0
        self.seats = shuffled(STAND)
        for row in range(3):
            self.sit(row, False)
        self.look_at_it(1)
        self.shine = [self.put(Actor("glint", 320, 0, layer="floor", shadow=False, tint="#9fe0da", alpha=0.4, flip=i == 1), y) for i, y in enumerate((232, 262))]
        self.every(0.3, self.drips)
        self.every(0.34, self.fidgets)

    def put(self, actor, y):
        """Everything that belongs to the pool goes down when the view goes up."""
        actor.home = y
        actor.y = y + self.cam
        self.world.append(actor)
        return actor

    # ---- the people in the stands

    def sit(self, row, hops=True):
        """Seven more squeeze in. Nobody is there twice, and nobody sits next to somebody who has the same coat on in another color."""
        for i, x in enumerate(SEATS):
            x += 13 if row % 2 else -14
            if row == 4 and i == 3:                                                # the best seat in the last row is for the host
                look = "host"
            else:
                near = [f.look.rstrip("0123456789") for f in self.fans if abs(f.x - x) < 118 and abs(f.row - row) < 2]
                look = ([n for n in self.seats if n.rstrip("0123456789") not in near] or self.seats)[0]
                self.seats.remove(look)
            fan = self.put(Actor("host_dry" if look == "host" else look, x, 0, shadow=False, tint=NIGHT, face="south"), ROWS[row])
            fan.look, fan.row, fan.wet, fan.umbrella, fan.by, fan.host = look, row, False, None, x, look == "host"
            if fan.host:
                self.host = fan
            self.fans.append(fan)
            if hops:
                fan.alpha = 0
                self.after(0.09 * i, self.comes_in, fan)

    def comes_in(self, fan):
        fan.alpha = 1
        fan.hop(26, 0.36)

    def in_reach(self, x, rows, half):
        """Everybody who would get wet from there. Further up it's narrower."""
        return [f for f in self.fans if f.row < rows and abs(f.by - x) <= half - 7 * f.row]

    def half(self, level):
        return 30 if level < 1 else 73 + 6.5 * (min(level, 5) - 1) + 12 * max(0, level - 5)

    def wet(self, fan):
        """He's soaked, and he loves it: both arms in the air."""
        if fan.wet or fan.gone:
            return
        fan.wet, fan.tint, fan.picture, fan.x = True, None if self.last else SOAKED, fan.look + ("_back" if fan.row else "_wet"), fan.by
        fan.hop(14, 0.3)
        self.burst("drops", (fan.x, fan.y - 40), 4)
        self.score += 1
        if not self.last and all(f.wet or f.host for f in self.fans):
            self.after(0.3, self.all_of_them)

    def all_of_them(self):
        """Not one of them is dry, and that's as good as it gets."""
        self.call("Everybody is wet!", seconds=1.6)
        self.sound("laugh")
        for f in self.fans:
            f.hop(20, 0.4)
        for x in (250, 360, 470, 580):
            self.burst("confetti", (x, 60 + self.cam), 12)

    def dry(self, more=True, loud=True):
        """Everybody shakes the water off, one more row squeezes in on top, and then they want it again."""
        for i, fan in enumerate(shuffled(self.fans)):
            self.after(0.02 * i, self.shakes, fan)
        if more:
            self.after(0.5, self.sit, max(f.row for f in self.fans) + 1)
        if loud:
            self.after(0.8, self.shout, "AGAIN! AGAIN!")

    def shakes(self, fan):
        fan.wet, fan.tint, fan.picture = False, NIGHT, "host_dry" if fan.host else fan.look
        fan.wiggle()
        self.burst("drops", (fan.x, fan.y - 36), 2)

    def shout(self, text, seconds=1.3):
        """Somebody in the top row says it, and everybody hops."""
        row = max(f.row for f in self.fans)
        random.choice([f for f in self.fans if f.row == row and not f.host and f.by > 460 and self.can_talk(f)]).say(text, seconds, big=True)

    def can_talk(self, fan):
        """The line on top and the Leave button hang over the last two rows, so up there only the one between them says something."""
        return fan.row < 3 or 480 < fan.by < 530

    def umbrellas(self):
        """Not everybody wants it that badly. The host has the best seat, and a dry towel."""
        for i, fan in enumerate(f for f in self.fans if (f.row, int((f.by - 244) // 54)) in ((0, 1), (0, 4), (1, 2), (1, 5), (2, 0), (2, 3))):
            self.after(0.15 * i, self.opens, fan)
        self.after(0.9, self.opens, self.host)
        self.after(1.3, self.host.say, "You'll never get me!", 2.4)

    def opens(self, fan):
        fan.umbrella = Actor("umbrella_open", shadow=False)
        fan.attach(fan.umbrella, 6, -65)
        fan.umbrella.pop()
        self.sound("cloth")

    def breaks(self, fan):
        fan.umbrella.picture = "umbrella_broken"
        fan.umbrella.pop(1.6)
        self.after(0.8, fan.umbrella.remove)
        fan.umbrella = None
        self.sound("cork_pop")

    # ---- tap, and let go

    def is_down(self):
        return self.held("space") or self.mouse_down

    def press(self, key):
        if key == "space":
            self.by_mouse = False
            self.try_it()
        elif key in ("left", "right"):
            self.by_mouse = False

    def click(self, x, y, thing):
        self.by_mouse = True
        self.try_it()

    def room(self, s):
        """So much too early is still good. After a lost round it's more."""
        return (0.2 if s.kind == "thor" or s.level < 2 else 0.16 if s.level < 4 else 0.11) + 0.03 * self.lost_rounds

    def late(self, s):
        """And that much after it."""
        return min(0.22 + 0.02 * self.lost_rounds, self.room(s) + self.lag)

    def try_it(self):
        """One try for every bounce. When the board is all the way down it's a good one."""
        if self.divers:                                                            # at the very end the whole stand jumps in
            return self.run(self.jumps_in(self.divers.pop()))
        if self.row:
            return self.throws()
        s = self.now
        if not s:
            return
        if s.state == "skips":                                                     # the duck is on the water right now
            s.again += 1
            return self.skip(s)
        if s.state == "flies":
            s.taps += 1
        if s.state != "bounces" or s.used:
            return
        twice, off = self.time - self.tapped < 0.3, self.time - s.beat
        s.pressed = self.tapped = self.time
        s.taps += 1
        if s.missed and self.time - s.missed < 0.42 and s.taps == 1:               # that one was for the bounce before, and it costs nothing
            s.missed, s.tried = None, True
            return self.tells("Too late")
        if off < -0.35 and (twice or s.kind == "thor"):                            # a finger that slipped, or somebody who can't wait for the moon. That one doesn't count
            return
        s.tried, s.idle = True, 0
        s.used, fine, exact = True, -self.room(s) <= off <= self.late(s), abs(self.off_by(-off)) < 0.05 and not s.stops
        if not s.stops:
            self.learns(off)
        if s.taps > 3 and s.kind != "thor":                                        # somebody who only hammers on it stays as low as he is
            s.used, s.level, s.hasty = s.kind != "first", max(0, s.level - 1), True
            return self.tells("One tap is enough")
        if not fine and abs(off) <= 0.36 and s.level < 3 and s.taps < 2:           # down here close is good enough
            self.goes_well(s)
            return self.tells("A bit early" if off < 0 else "A bit late")
        if not fine:
            self.tells("Too early" if off < 0 else "Too late")
            if s.kind == "first":                                                  # he's the one they learn it with, so the board waits for the next tap
                s.used = False
            elif s.kind != "thor" and s.taps > 1:                                  # one wrong tap costs nothing but this one bounce
                s.level = max(0, s.level - 1)
            return self.sound("drop")
        self.goes_well(s, exact)

    def tells(self, text, x=TIP, color=AMBER, seconds=0.75):
        """A word big enough to read, on the water where nobody stands."""
        if self.word:
            self.word.remove()
        self.word = word = Words(text, clamp(x, 70, 570), 236, size=2, color=color, plate=True, layer="screen")
        word.pop(1.25)
        self.after(seconds, word.remove)

    def goes_well(self, s, exact=False):
        """The board throws him higher than before."""
        s.level = min(7, s.level + (2 if s.sank else 1))                           # the board had given up on him already
        s.used, s.good, s.sank = True, True, False
        if s.kind == "first":                                                      # high enough to learn it
            s.level, exact = min(4, s.level), exact and s.level < 4
        if exact and s.kind != "thor":                                             # exactly then it's worth two
            s.level = min(7, s.level + 1) if s.level < 5 else s.level
            self.tells("Perfect!", color=GOOD)
        self.boing(s.level)
        if s.v > 0 and s.up >= 0 and self.time > s.beat + DOWN * 0.9:              # a little late is still on time
            s.v = math.sqrt(2 * UP * self.highest(s))

    def boing(self, level):
        self.sound("springboard")
        self.burst("sparks", (TIP, WOOD + self.cam + 8), 4 + level)
        self.shake(1 + level / 2, 0.14)
        for f in shuffled(self.fans)[:3 * level]:        # the higher he gets, the more of them can't stand still
            f.hop(5 + level, 0.24)

    def highest(self, s):
        return (MOON if s.kind == "thor" else HIGH)[s.level]

    # ---- somebody on the board

    def comes(self, turn):
        """The door opens, and the family walks the next one out."""
        s = self.next = Senior(turn, SENIORS[turn])
        self.sound("door_open")
        self.put(s.actor, 172)
        s.with_him = [self.put(Actor(name, 14 + 30 * i, 0, shadow=False, tint=NIGHT, hops=True, alpha=0, face="south"), 170 - 3 * i) for i, name in enumerate(s.family)]
        s.actor.hops = s.look != "thor"
        for i, one in enumerate(s.with_him):
            one.alpha = 1
            self.run(self.walks(one, 44 - 26 * i if i else 64, 194 + 3 * i, 90))
        yield from self.walks(s.actor, 98, 188, 105)
        if s.with_him:                                                             # a hug, and then they wave
            s.with_him[0].hop(8, 0.3)
            s.with_him[0].say(None, 1, "says-heart")
        s.state = "ready"

    def walks(self, who, x, y, speed):
        """Walks there on the stones, wherever the view is."""
        self.walking += 1
        while not who.gone and (abs(who.x - x) > 2 or abs(who.home - y) > 2):
            far = math.sqrt((who.x - x) ** 2 + (who.home - y) ** 2)
            step = min(1, speed * self.dt / max(1, far))
            who.x += (x - who.x) * step
            who.home += (y - who.home) * step
            yield
        self.walking -= 1

    def goes_home(self, s):
        """They've seen it, so they make room for the next family."""
        for i, one in enumerate(s.with_him):
            yield from self.walks(one, 20, 172, 130)
            one.remove()

    def steps_up(self, s):
        """Out onto the board, and it starts to swing."""
        while s.state != "ready":
            yield
        self.world.remove(s.actor)                                                 # from here on he goes his own way
        s.actor.layer, s.actor.hops = "air", False
        s.state, s.x, s.up = "steps", 98, 0
        while s.x < TIP:
            s.x = min(TIP, s.x + 150 * self.dt)
            yield
        s.level = (0, 1, 2, 2, 2, 2, 2)[s.turn] + (1 if s.turn and self.lost_rounds else 0) if s.kind != "thor" else 0                   # by now the board swings from the ones before
        s.state, s.up, s.v, s.began = "bounces", 0, math.sqrt(2 * UP * HIGH[s.level]), self.time
        self.next_beat(s, self.till_wood(s) + DOWN)

    def bounces(self, s, dt):
        """Up from the board, down again, the board goes down with him and throws him up."""
        if s.landed is None:
            s.v -= UP * dt
            s.up += s.v * dt
            if self.time > s.beat + self.late(s):
                self.next_beat(s, self.till_wood(s) + DOWN)
            if s.up > 4 and s.pressed and self.is_down() and self.time - s.pressed > 0.34 and s.kind != "thor":
                return self.leaves(s)
            if s.up <= 0 and s.v < 0:
                s.landed, s.up, s.v = self.time, 0, 0
                if s.beat < self.time:
                    self.next_beat(s, DOWN)
                self.sound("step_wood")
                if s.kind == "scared":                                             # the whole stand hops along with him
                    for f in self.fans:
                        f.hop(6, 0.22)
        elif self.time - s.landed < 2 * DOWN:
            if self.turn == 0 and not s.level and not s.used and s.eased < 3 and self.now is s:
                s.eased += 1                                                       # the first times it's all a little slower
                self.slow(0.45, speed=0.4)
            if s.kind == "first" and self.now is s and not s.used and self.time >= s.landed + DOWN and s.stood < 14:
                s.stops = True                                                     # all the way down, and there it waits until he has tapped
                s.stood += dt
                s.began += dt
                s.landed, s.beat = self.time - DOWN, self.time
            else:
                s.stops = False
            s.up = -(5 + min(13, self.highest(s) / 14)) * math.sin(math.pi * (self.time - s.landed) / (2 * DOWN))
        else:
            if not s.used and s.kind != "thor":                                    # nobody pushed, so it's a little lower every time
                s.idle += 1
                if s.idle % 2 == 0:                                                # once doesn't count, and whoever has tapped keeps a small one
                    low = min(s.level, 0 if s.hasty or not s.tried else 2)
                    s.sank, s.level = s.level > low, max(low, s.level - 1)
            s.landed, s.up, s.v = None, 0, math.sqrt(2 * UP * self.highest(s))
            self.sound("whoosh") if s.level > 2 else None
            if s.level > 3 and s.good:
                self.shout(("WOW!", "HIGHER!", "TO THE MOON!", "WHAAAT!")[s.level - 4], 1)
            if s.out_of_time and s.kind != "thor":
                self.leaves(s)

    def next_beat(self, s, wait):
        """In so many seconds the board is all the way down again."""
        s.missed = None if s.used or s.beat > self.time else s.beat
        s.beat, s.used, s.good, s.sank, s.taps = self.time + wait, False, False, False, 0
        s.bounces += 1
        if not self.is_down():
            s.pressed = None

    def till_wood(self, s):
        """In how many seconds he's on the board again."""
        return (s.v + math.sqrt(max(0, s.v * s.v + 2 * UP * max(0, s.up)))) / UP

    def leaves(self, s):
        """He keeps it down, so he's off the board and rolled up."""
        s.hangs = {"sail": 3, "two": 1.8, "duck": 1.4}.get(s.kind, 0.9) + 0.6 * self.lost_rounds
        s.taps = 0
        s.state, s.vx, s.v, s.rolled, s.since, s.flown = "flies", 80, max(s.v, 90), True, self.time, self.time
        self.sound("whoosh")
        if self.next:
            self.run(self.steps_up(self.next))
        if s.look == "friends":
            s.actor.picture = "sail_left"
            s.friend = Actor("sail_right", s.x, 0, shadow=False, layer="air", flip=True)

    def way(self, s):
        """Where he wants to go: the arrows, or the pointer, or simply over to the stands."""
        if self.held("left") or self.held("right"):
            self.by_mouse = False
            return (1 if self.held("right") else 0) - (1 if self.held("left") else 0)
        if self.by_mouse:
            return clamp((self.mouse[0] - s.x) / 24, -1, 1)
        return clamp((320 - s.x) / 60, -1, 1) if s.kind == "first" else 0.4

    def flies(self, s, dt):
        """Rolled up he drops like a stone, and with his arms out he sails."""
        down = self.is_down() or s.out_of_time or s.kind == "first"                # the first one only has to jump
        dt *= self.slowly(s, down, dt)
        if down != s.rolled:
            s.rolled, s.since = down, self.time
            self.sound("whoosh" if down else "cloth")
        s.v -= (UP if s.v > 0 else ROLLED if down else SAILS * (0.62 if s.kind == "wind" else 1)) * dt
        s.up += s.v * dt
        most = 400 if s.kind == "wind" else 270
        if down:
            s.vx += (self.drift(s) - s.vx) * min(1, 4 * dt)
        else:
            s.sailed = True
            s.vx += clamp(self.way(s) * most - s.vx, -1100 * dt, 1100 * dt)
        s.x = clamp(s.x + (s.vx + (90 * math.sin(self.time * 2.1) if s.kind == "wind" and not down else 0)) * dt, 206, 604)
        s.angle = s.angle + 900 * dt if down else 10 * math.sin(self.time * 14) + s.vx / 22
        if s.up <= WOOD - WATER:
            s.wet = s.wet or self.time
            if down or self.time - s.wet > 0.12 + 0.05 * self.lost_rounds:                                   # somebody who's only a moment late still gets his splash
                return self.comes_down(s)
            s.up = WOOD - WATER

    def lands_at(self, s):
        """Where he comes down when he rolls up right now."""
        top = s.up + (s.v * s.v / (2 * UP) if s.v > 0 else 0)
        pull = ROLLED
        fall = math.sqrt(2 * max(0, top + WATER - WOOD) / pull) if s.v > 0 else (s.v + math.sqrt(s.v * s.v + 2 * pull * max(0, s.up + WATER - WOOD))) / pull
        t = fall + max(0, s.v) / UP
        drift = self.drift(s)
        return clamp(s.x + drift * t + (s.vx - drift) * (1 - math.exp(-4 * t)) / 4, 206, 604)

    def drift(self, s):
        return 150 if s.kind == "first" else 50

    def slowly(self, s, down, dt):
        """He hangs in the air for a moment when there's something to do and nobody does it. The second one does it longest, they learn to fly with him."""
        if s.hangs > 0 and s.kind != "first" and not s.out_of_time and self.now is s:
            if down and s.v <= 0 and not s.sailed or not down and s.up < 0:
                s.hangs -= dt
                s.began += dt
                return 0.08
            if s.kind == "sail" and not down and s.v < 200:
                return 0.6
        return 1 - 0.1 * self.lost_rounds if not down and s.v < 0 else 1

    def best_spot(self, s):
        """Where the most people are still dry."""
        half, best, most = self.half(s.level), 320, 0
        dry = [(f.by, half - 7 * f.row) for f in self.fans if f.row < clamp(s.level, 1, 5) and not f.wet and not f.umbrella]
        for x in range(212, 600, 24):
            n = -abs(x - 400) / 900
            for by, far in dry:
                off = abs(by - x)
                if (abs(off - 74) if s.friend else off) <= far:
                    n += 1
            if n > most:
                best, most = x, n
        return best

    # ---- and into the water

    def comes_down(self, s):
        level, x = s.level, s.x
        self.landing = None
        if s.rolled and s.taps > 3 and s.kind != "first":                          # he opened and closed all the way down, so there's not much of a splash
            level = min(level, 1)
            self.after(0.5, self.tells, "Hold Space only once", x, AMBER, 1.2)
        if s.rolled:
            self.boom(x - 74 if s.friend else x, level)
            if s.friend:
                self.after(0.12, self.boom, x + 74, level)
            if s.kind == "duck" and s.again < 2 and level:
                s.state, s.till, s.up = "skips", self.time + 0.42, WOOD - WATER
                return
        elif not s.rolled and self.time - s.since < 0.2:                           # like in his second year, and tonight nobody wants that
            self.water(x, 1)
            self.sound("plop")
            self.run(self.tens(x))
            self.shout("Awww, too clean!")
            self.hard = self.turn + 2
            self.tells("Hold it all the way down", x, seconds=1.4)
            self.sound("groan")
        else:
            self.sound("splash")
            self.shake(3, 0.15)
            self.hard = self.turn + 2                                              # the key hangs over the next two again
            self.tells("Ouch! Hold it sooner", x, seconds=1.4)
            for i, fan in enumerate(self.in_reach(x, max(1, level // 2), self.half(level) * 0.7)):       # and it still gets some of them
                self.after(0.05 * i, self.wet, fan)
            self.water(x, max(1, level // 2))
        self.is_in(s)

    def tens(self, x):
        """The best points there are, and they float away."""
        words = Words("10   10   10   10   10", clamp(x, 80, 560), WATER - 74, color=AMBER, layer="screen")
        yield words.glide(words.x, WATER - 104, 1)
        words.remove()

    def skip(self, s):
        """The duck jumps off the water once more."""
        s.taps = 0
        s.state, s.v, s.up, s.vx, s.rolled, s.since = "flies", 520, WOOD - WATER + 1, 150, False, self.time - 1
        self.boing(s.level)
        self.float("Quack!", (s.x, WATER - 70), "good")

    def skips(self, s, dt):
        if self.time > s.till:
            self.is_in(s)

    def boom(self, x, level):
        """Water as high as he was brave, and everybody who stands there gets it."""
        half = self.half(level)
        self.gets(self.in_reach(x, clamp(level, 1, 5), half), x, level, 0.45 * half)

    def gets(self, hit, x, level, near):
        """All of these get wet, the closest ones first. An umbrella only gives up when it comes down right in front of it."""
        self.water(x, level)
        n = 0
        for fan in sorted(hit, key=lambda f: (f.row, abs(f.by - x))):
            wait = 0.07 + 0.075 * fan.row + abs(fan.by - x) / 900
            if fan.umbrella:
                if fan.host or abs(fan.by - x) > near:
                    self.after(wait, fan.umbrella.wiggle)
                    continue
                self.after(wait, self.breaks, fan)
            if not fan.wet:
                self.after(wait, self.wet, fan)
                n += 1
        self.shake(2 + 1.6 * level, 0.2 + 0.05 * level)
        self.freeze(0.025 * level)
        self.wild = max(self.wild, 0.4 + 0.3 * level)
        self.ducks = 0.3 + 0.1 * level
        self.sound("splash_big" if level > 1 else "splash")
        for mate in self.mates:
            mate.hop(8, 0.3)
        if n:
            self.after(0.45, self.tells, "+%d" % n, x, GOOD)
            if n > 3 and not self.row:
                self.after(0.5, self.says_wow)
            if n > 7:
                self.after(0.4, self.sound, "cheer_gym")
        elif level and not self.row:
            self.after(0.4, self.shout, "I'm still dry!")

    def says_wow(self):
        """Only one of them at a time, or you can't read any of it when the two friends land."""
        wet = [f for f in self.fans if f.wet and not f.host and self.can_talk(f)]
        if wet and self.time > self.wowed + 1.4:
            self.wowed = self.time
            random.choice(wet).say(random.choice(WOW), 1.3, big=True)

    def water(self, x, level):
        """It shoots up, hangs there for a moment, and falls back."""
        big = self.put(Actor("splash_%d" % clamp(level, 1, 5), x, 0, shadow=False, layer="air", scale=0.2), WATER + 10)
        big.grow(0.55 if level < 1 else 1, 0.12)
        self.after(0.34 + 0.03 * level, big.grow, 0.15, 0.3)
        self.after(0.62 + 0.03 * level, big.remove)
        self.burst("drops", (x, WATER - 40 + self.cam), 8 + 5 * level)

    def is_in(self, s):
        """He comes up again next to the others, and the next one is on the board already."""
        s.actor.remove()
        s.state = "in"
        for look, x in (("left", s.x - 74), ("right", s.x + 74)) if s.friend else ((s.look, s.x),):
            self.after(0.5, self.comes_up, look, x)
        if s.friend:
            s.friend.remove()
        self.run(self.goes_home(s))
        self.now = None
        self.turn += 1

    def comes_up(self, look, x):
        """And there he is again, with his head over the water."""
        mate = self.put(Actor("wet_" + look, x, 0, shadow=False, layer="air", hovers=2), 262)
        self.mates.append(mate)
        mate.hop(10, 0.3)
        mate.look = look
        spot, deep = (320, 284) if look == "thor" else ((124, 176, 520, 228, 470, 280, 420, 370)[(len(self.mates) - 1) % 8], 292)
        while mate in self.mates and (abs(mate.x - spot) > 3 or mate.home < deep - 1):     # he swims over, and the middle stays free for the last one
            mate.x += clamp(spot - mate.x, -130 * self.dt, 130 * self.dt)
            mate.home = min(deep, mate.home + 26 * self.dt)
            mate.y = mate.home + self.cam
            yield

    # ---- and then all of them once more, one on every beat

    def once_more(self):
        """They climb out of the water, stand in a row, and the board throws one after the other. It gets faster and faster."""
        beat, wait, crew = self.time + 2.5, 0.9 + 0.08 * self.lost_rounds, []
        for n, mate in enumerate(self.mates):
            crew.append(Again(n, mate.look, mate, beat, 250 + 50 * n))
            beat += wait
            wait = max(0.56 + 0.1 * self.lost_rounds, wait - 0.045)
        self.mates, self.in_row = [], 0
        self.row = crew
        self.hush = self.time + 1.2
        self.shout("EVERYBODY AGAIN!", 1.2)
        for one in crew:
            self.world.remove(one.actor)
            self.run(self.climbs_out(one))
        for i in range(4):                                                         # four stamps on the board, so everybody knows how fast it is
            self.after(2.5 - 0.8 * (4 - i) / 1.6 + 0.01, self.sound, "board")
        yield self.until(lambda: all(c.thrown for c in crew), 14)
        yield 0.7
        self.row = []
        yield 1.1

    def climbs_out(self, c):
        """Out of the pool, over the edge, and into the row."""
        yield 0.09 * c.n
        a, x, y, t = c.actor, c.actor.x, c.actor.y, 0
        a.hovers, a.layer = 0, "air"
        self.water(x, 0)
        self.sound("plop")
        a.picture = SAIL.get(c.look, "sail_" + c.look)
        while t < 1:
            t = min(1, t + self.dt / 0.75)
            a.x, a.y = x + (c.x - x) * t, y + (c.y - y) * t - 240 * t * (1 - t)
            yield
        a.layer, a.picture, c.out = None, STANDS.get(c.look, "stand_" + c.look), True
        a.thump(0.4)

    def throws(self):
        """A tap while the board is down, and whoever stands on its end flies. One try for everybody."""
        tapped = False
        for c in self.row:
            off = self.time - c.beat
            if not c.used and off < 0 and not tapped:                              # only the one who's next
                c.taps, tapped = c.taps + 1, True
            if not c.used and -0.34 < off < DOWN + 0.07:
                c.used, c.best = True, abs(self.off_by(-off)) < 0.05
                self.learns(off)
                if off < -0.24 - 0.02 * self.lost_rounds or c.taps > 2:
                    self.in_row //= 2
                    self.tells("One tap is enough" if c.taps > 2 else "Too early", seconds=0.5)
                    return self.sound("drop")
                self.in_row += 1
                c.good, c.level = True, min(5, 1 + self.in_row)
                if c.best:
                    self.tells("Perfect!", color=GOOD, seconds=0.4)
                return self.boing(min(7, 1 + self.in_row))

    def long_row(self):
        """Where each of them is right now: in the row, on the board, in the air."""
        self.dip = 0
        for c in self.row:
            a, t = c.actor, self.time - c.beat
            if c.thrown or not c.out:
                continue
            if t < -0.5:
                a.y = c.y - (6 * abs(math.sin(self.time * 7 + c.n)))
            elif t < DOWN or not c.used and t < DOWN + 0.07:
                a.layer = "air"
                if t < -DOWN:                                                      # he runs onto the board
                    k = (t + 0.5) / (0.5 - DOWN)
                    a.x, a.y = c.x + (TIP - c.x) * k, c.y + (WOOD - c.y) * k - 110 * k * (1 - k)
                else:
                    self.dip = 15 * math.sin(math.pi * (t + DOWN) / (2 * DOWN))
                    a.x, a.y = TIP, WOOD + self.dip
            elif c.good:
                k = (t - DOWN) / 0.95
                want = ROLL.get(c.look, "roll_" + c.look)
                if a.picture != want:
                    a.picture, a.joint = want, "middle"
                    self.sound("whoosh")
                a.x, a.y, a.angle = TIP + (c.to - TIP) * k, WOOD - 28 + (WATER - WOOD) * k - 540 * k * (1 - k), 820 * k
                if k >= 1:
                    c.thrown = True
                    half = 44 if c.best else 29
                    self.gets([f for f in self.fans if f.row < c.level and abs(f.by - c.to) <= half], c.to, c.level, 14)
                    self.back_in(c)
            else:                                                                  # nobody pushed, so he only falls in
                k = (t - DOWN) / 0.45
                a.x, a.y, a.angle = TIP + 26 * k, WOOD + (WATER - WOOD) * k - 40 * k * (1 - k), 50 * k
                if k >= 1:
                    c.thrown = True
                    self.in_row = self.in_row if c.used else self.in_row // 2
                    self.water(a.x, 0)
                    self.sound("plop")
                    self.back_in(c)

    def back_in(self, c):
        x = c.actor.x
        c.actor.remove()
        self.after(0.4, self.comes_up, c.look, x)

    # ---- every moment

    def update(self, dt):
        s = self.now
        if s:
            s.out_of_time = self.show or s.began is not None and self.time - s.began > 11
            if s.state in ("bounces", "flies", "skips", "moon"):
                getattr(self, s.state)(s, dt)
        if self.row:
            self.long_row()
        self.follow_him(dt)
        for one in (self.now, self.next):
            if one and one.state not in ("waits", "ready", "in"):
                self.place(one)
        self.look_at_it(dt)
        self.on_top()

    def see(self, s):
        """How far down the screen his feet are."""
        return WOOD - s.up + self.cam

    def follow_him(self, dt):
        """The view goes up with him, and the whole party goes down."""
        s = self.now
        if s and s.state == "moon" and not s.rolled:                               # up there it goes its own way
            return
        want = max(0, s.up - 98) if s and s.state in ("bounces", "flies", "moon") else 0
        self.cam += (want - self.cam) * min(1, 7 * dt)
        if s and s.v > 0 and s.state != "moon":
            self.cam = max(self.cam, s.up - 104)
        if self.cam < 0.5:
            self.cam = 0

    def place(self, s):
        """Puts his picture where he is, and the board under him."""
        a = s.actor
        if s.state == "in":
            return
        air = s.state in ("flies", "moon")
        rolled = air and s.rolled
        sails = (air and not s.rolled) or (s.state == "bounces" and s.up > 40 and abs(s.v) < 190)
        want = s.picture(rolled, sails)
        if a.picture != want:
            a.picture = want
        a.x, a.angle = s.x, s.angle if air else 0
        if s.kind == "scared" and s.state == "bounces" and s.up < 6:               # his knees shake
            a.x += 1.3 * math.sin(self.time * 48)
        a.joint = "middle" if air else "bottom"
        a.y = self.see(s) - (0 if not air else 40 if s.look == "thor" and not rolled else 28)
        if s.friend:
            s.friend.picture = "roll_right" if rolled else "sail_right"
            far = clamp((self.time - s.flown) / 0.5, 0, 1) * 74
            a.x, s.friend.x, s.friend.y, s.friend.angle, s.friend.joint = s.x - far, s.x + far, a.y, -a.angle, "middle"

    def look_at_it(self, dt):
        """The board bends, the lamps flicker, and whoever is about to get wet knows it."""
        s, self.tick = self.now, self.tick + 1
        if self.cam != self.was_at or self.tick % 30 == 0 or self.walking:
            self.world = [a for a in self.world if not a.gone]
            for a in self.world:
                a.y = a.home + self.cam
            self.was_at = self.cam
        dip = -min(0, s.up) if s and s.state == "bounces" else self.dip if self.row else 0
        self.board.angle = math.degrees(math.atan(dip / 96)) if dip else self.board.angle * (1 - min(1, 9 * dt)) * -0.8
        if self.tick % 4 == 0:
            self.wild = max(0, self.wild - 2.8 * dt)
            for i, one in enumerate(self.shine):
                one.x = 320 + round((10 + 8 * self.wild) * math.sin(self.time * 0.9 + 2 * i))
            for i, lamp in enumerate(self.lamps):
                lamp.shines = max(12, round(lamp.far + 26 * self.shiny + 4 * math.sin(self.time * 9 + 2 * i) + 26 * self.wild * math.sin(self.time * 17 + i)))
            for i, one in enumerate(self.strings):
                one.angle = (1.2 + 7 * self.wild) * math.sin(self.time * (1.3 + 2 * min(1, self.wild)) + 1.7 * i)
            self.gets_brighter()
        self.ducks = max(0, self.ducks - dt)                                       # they're closer than the water ever gets, and they duck anyway
        for i, one in enumerate(self.near):
            low = 17 * min(1, 5 * self.ducks) if self.ducks else 2.5 * math.sin(self.time * 2.2 + 1.9 * i)
            one.y = 325 + low + 1.3 * self.cam
        if self.cam > 20 or self.tick < 3:
            for c in self.sky:
                c.y, c.x = 1.4 * self.cam - c.far + 90, c.by + 14 * math.sin(self.time / 5 + c.far)
        if s and s.state == "flies":
            self.landing = self.lands_at(s)
            if self.tick % 5 == 0:
                self.warn(self.in_reach(self.landing, clamp(s.level, 1, 5), self.half(s.level)))
        else:
            self.landing = None
            if self.warned:
                self.warn(())
        for f in self.warned:
            f.x = f.by + 1.6 * math.sin(self.time * 40 + f.by)
        self.glow.x, self.glow.y = (s.actor.x, s.actor.y - 20) if s else (TIP, -200)
        self.show_ring(s)

    def gets_brighter(self):
        """The more of them are wet, the more light there is: the stones shine, and every lantern is in them once more."""
        if not self.swims:                                                         # when they jump in the light stays on
            self.shiny += clamp(sum(1 for f in self.fans if f.wet) / len(self.fans) - self.shiny, -0.04, 0.05)
        self.puddles.alpha = clamp(1.5 * self.shiny, 0, 1)
        light = round(5 * self.shiny)
        if light != self.light:
            self.light, self.darkness = light, 0.24 - 0.04 * light

    def warn(self, near):
        """These would get wet if he came down now, so they shake, and the light is on them."""
        for f in self.warned:
            if f not in near:
                f.x = f.by
                if not f.wet:
                    f.tint = NIGHT
        self.warned = [f for f in near if not f.wet]
        for f in self.warned:
            f.tint = None

    def fidgets(self):
        """Nobody stands still on a night like this, and whoever is wet least of all."""
        if self.cam < 60:
            for fan in shuffled(self.fans)[:1]:
                fan.hop(random.randint(3, 8), 0.24)
            for fan in [f for f in self.fans if f.wet][:40:7] + self.swims[::6]:
                if random.random() < 0.6:
                    fan.hop(random.randint(4, 10), 0.26)

    def drips(self):
        """Whoever is wet drips."""
        wet = [f for f in self.fans if f.wet]
        if wet and self.cam < 60:
            f = random.choice(wet)
            self.burst("drops", (f.x, f.y - 30), 1)

    def show_ring(self, s):
        """A ring of light closes around the end of the board until it's all the way down."""
        near = s.beat - self.time if s and s.state == "bounces" and not s.used else 9
        for c in self.row:                                                         # the one who's next
            if not c.used and self.time < c.beat + 0.05:
                near = c.beat - self.time
                break
        if -0.05 < near < 0.7:
            r = 8 + 64 * max(0, near)
            self.ring.points = [(TIP + r * x, WOOD + 9 + self.cam + r * y) for x, y in RING]
        else:
            self.ring.points = []
        self.which_key(s, near)
        if self.landing is None:
            self.mark.points = []
        else:
            r = self.half(s.level)
            self.mark.points = [(self.landing + r * x, WATER + 6 + self.cam + y) for x, y in WIDE]

    def which_key(self, s, near):
        """The key he needs hangs where he's looking: under the board, or over whoever flies."""
        tip = self.tip
        if self.word and self.word.gone:
            self.word = None
        tip.who, tip.x, tip.y = None, TIP, min(290, 236 + self.cam)
        if self.divers:
            tip.x = 320
            return tip.show("space", "Tap, tap, tap")
        if self.row:
            return tip.show() if self.word or near > 2 else tip.show("space", "Tap", now=near < 0.25)
        if not s:
            return tip.show()
        if s.state == "moon" and not s.rolled and s.asked:
            tip.who, tip.aside = s.actor, (0, 116)         # under his feet, so you see all of him in front of the moon
            return tip.show("space", "Hold", now=self.time > s.asked)
        if s.state == "bounces" and not self.word and self.cam < 60:
            jump = s.level > 1 and s.kind != "thor" and (self.turn < 3 or self.time - s.began > 5)
            return tip.show("space", "Hold" if jump else "Tap", now=s.stops or not s.used and near < 0.25)
        if s.state != "flies" or s.kind == "first" or self.turn > 3 and self.turn > self.hard:
            return tip.show()
        tip.who, tip.aside = s.actor, (0, 5 if s.actor.y > 100 else 99)          # under him when he's up where the words are
        if s.rolled:
            return tip.show("space", "Let go") if not s.sailed and s.v < 300 else tip.show()
        if self.tick % 20 == 0 or self.aim is None or not s.aimed:
            self.aim, s.aimed = self.best_spot(s), True
        off = self.aim - self.landing if self.landing else 0
        if s.up < 12 and s.v < 0 or abs(off) < 26:
            return tip.show("space", "Hold")
        if self.by_mouse:
            return tip.show("click", "Point over there")
        tip.show("right" if off > 0 else "left", "Fly")

    def what_now(self):
        s = self.now
        if self.time < self.hush:                                                  # somebody up there is saying something
            return None
        if self.divers:
            return "Everybody in! Tap as fast as you can!"
        if self.row:
            return "Tap for each one on the board"
        if not s:
            return None
        if s.kind == "thor":
            if s.state == "moon" and not s.rolled:
                return "Hold Space to come down!" if s.asked and self.time > s.asked else "Wait for it"
            return "Your turn! Tap up to the moon" if s.state == "bounces" else None
        if s.state == "bounces":
            if s.level < 2:
                return "Tap when the board is all the way down"
            return "Now hold Space to jump" if s.kind == "first" or s.level > 4 else "Tap to go higher, or hold it to jump"
        if s.state == "flies" and s.kind != "first":
            return "Let go of Space to fly" if s.rolled and not s.sailed else "Fly to dry people, then hold Space"

    # ---- the whole evening

    def play(self):
        yield from self.comes(0)
        self.run(self.steps_up(self.next))
        while self.turn < len(SENIORS) - 1:
            self.now, self.next = self.next, None
            self.now.out_of_time = False
            turn = self.turn
            self.run(self.countdown(self.now))
            self.run(self.special(self.now))
            if turn < len(SENIORS) - 2:
                self.run(self.comes(turn + 1))
            yield self.until(lambda: self.turn > turn)
            if turn in (1, 2, 3):                                                  # two friends get nearly everybody, and then the duck comes
                self.after(0.8, self.dry, turn != 2)
            yield 0.35
        yield self.until(lambda: len(self.mates) == 8, 3)                          # the last one has to come up again first
        yield 0.5
        self.dry(False, False)
        yield 0.9
        yield from self.once_more()
        self.dry(False)
        self.last = True
        self.call("The last senior is you.", seconds=3)
        self.run(self.comes(len(SENIORS) - 1))
        yield self.until(lambda: self.next and self.next.state == "ready", 5)
        yield 0.5
        self.run(self.steps_up(self.next))
        self.now, self.next = self.next, None
        yield from self.finale(self.now)

    def special(self, s):
        if s.kind == "umbrellas":
            yield 2.6
            self.umbrellas()
            yield 1.3
            self.hush = self.time + 2.4
        if s.kind == "scared":
            self.hush = self.time + 2
            s.actor.say("That's way too high.", 2, big=True)
            yield 1.4
            self.shout("YOU CAN DO IT!", 1.6)
        if s.kind == "wind":
            self.sound("sail_snap")

    def countdown(self, s):
        """Everybody has eleven seconds, and then the stands count."""
        for left, text in ((8, "THREE!"), (9, "TWO!"), (10, "ONE!")):
            while s.began is None or self.time - s.began < left:
                if s.state in ("flies", "in", "skips"):
                    return
                yield
            self.shout(text, 0.8)

    # ---- the last one is Thor

    def finale(self, s):
        """Seven good ones and he's at the moon. After 16 seconds every one of them is good, whatever he does."""
        s.out_of_time = False
        yield self.until(lambda: s.state == "bounces")
        stomps = self.every(0.52, self.stomp)
        s.began = self.time
        while s.level < 7:
            if self.time - s.began > 16 and not s.good and abs(self.time - s.beat) < 0.05:
                self.goes_well(s)
            yield
        yield self.until(lambda: s.up > 60 and s.v > 0 and s.landed is None)
        s.state, s.rolled, s.asked = "moon", False, None
        self.cancel(stomps)
        yield self.until(lambda: s.state == "in")
        yield from self.ending()

    def stomp(self):
        s = self.now
        if s:
            if s.level > self.stamped:                                             # everybody stamps on the stand once for every good one
                self.stamped = s.level
                self.sound("stomping")
            for f in self.fans:
                f.hop(4 + s.level, 0.2)

    def moon(self, s, dt):
        """All the way up, one quiet moment, and all the way down."""
        a = s.actor
        if not s.rolled:
            s.v = max(0, s.v - UP * dt)
            s.up += s.v * dt
            s.x += (199 - s.x) * min(1, 3 * dt)
            slow = 1 - clamp(s.v / 700, 0, 1)
            self.cam = max(s.up - 104, self.cam + (s.up - 14 - self.cam) * min(1, 5 * slow * dt))
            s.angle = 6 * math.sin(self.time * 4)
            a.tint = "#0b1022" if slow > 0.7 else None                             # only his shape, right in front of it
            if s.v > 0:
                return
            if s.asked is None:
                s.asked = self.time + 1.7
            if self.is_down() and self.time > s.asked + 0.1 or self.time > s.asked + 4:
                s.rolled, s.since, a.tint = True, self.time, None
                self.sound("whoosh")
                self.sound("gasp")
        else:
            s.v -= 660 * dt                                                        # it's a long way down
            s.up += s.v * dt
            s.x += (330 - s.x) * min(1, 1.5 * dt)
            s.angle += 1100 * dt
            if s.up <= WOOD - WATER:
                self.the_big_one(s)

    def the_big_one(self, s):
        """The biggest splash of the night, and nobody stays dry. Not even the one with the umbrella."""
        self.cam = 0
        s.state = "in"
        s.actor.remove()
        self.run(self.wall())
        self.sound("splash_big")
        self.sound("wave")
        self.freeze(0.14)
        self.shake(12, 0.9)
        self.party.flash("#dff6ff")
        for one in s.with_him:                                                     # not even his family
            self.after(0.7, self.burst, "drops", (one.x, one.y - 40), 14)
            self.after(0.8, one.wiggle)
        self.wild, self.shiny, self.ducks = 2.4, 1, 1.6
        for i, fan in enumerate(sorted(self.fans, key=lambda f: (f.row, abs(f.by - 330)))):
            if fan.umbrella:
                self.after(0.2 + 0.1 * fan.row, self.breaks, fan)
            self.after(0.1 + 0.015 * i, self.wet, fan)
        for i in range(10):
            self.run(self.runs_down(random.randint(20, 620), 0.1 * i))
        self.after(1.1, self.comes_up, "thor", 330)

    def wall(self):
        """It shoots up as high as the trees, hangs there, and all of it comes down again."""
        big = self.put(Actor("wall", 326, 0, shadow=False, layer="air", scale=0.25), WATER + 24)
        yield big.grow(1.05, 0.14)
        yield big.grow(1, 0.12)
        yield 0.5
        t = 0
        while t < 1:
            t = min(1, t + self.dt / 0.55)
            big.home = WATER + 24 + 290 * t * t
            big.y, big.alpha = big.home + self.cam, 1 - 0.7 * t * t
            yield
        big.remove()
        self.cheer(self.fans, 2)
        yield from self.moonbow()

    def moonbow(self):
        """With a full moon and that much water in the air there's a rainbow at night, for a moment."""
        bow = self.put(Actor("moonbow", 330, 0, shadow=False, alpha=0), 194)
        t = 0
        while t < 1:
            t = min(1, t + self.dt / 4.5)
            bow.alpha = 0.42 * min(1, 4 * t, 2.2 * (1 - t))
            yield
        bow.remove()

    def runs_down(self, x, wait):
        """Water on the glass."""
        yield 0.2 + wait
        drop = Actor("glass_drop", x, random.randint(20, 120), layer="screen", shadow=False, alpha=0.8)
        while drop.y < 330:
            drop.y += random.choice((10, 40, 120)) * self.dt
            yield
        drop.remove()

    def ending(self):
        """Nobody wants to sit in the stand any more."""
        yield 2.2
        self.host.say("Okay. You got me.", 1.8, big=True)
        yield 1.9
        self.spots = [(44 + 46 * i, 256) for i in range(13)] + [(22 + 46 * i, 275) for i in range(14) if abs(22 + 46 * i - 320) > 40]
        self.spots += [(67 + 46 * i, 238) for i in range(12)]                         # nobody in front of the seniors, it's their night
        self.divers = shuffled([f for f in self.fans if not f.host])
        done = self.time + 6
        while self.divers and self.time < done:                                    # they go by themselves, and every tap is one more
            yield 0.28
            if self.divers:
                self.run(self.jumps_in(self.divers.pop()))
        rest, self.divers = self.divers, []
        for fan in rest:
            self.run(self.jumps_in(fan))
            yield 0.05
        yield 0.7
        self.run(self.jumps_in(self.host))                                         # and she's the very last one
        yield 1.3
        self.finish("Everybody is wet!", "People got wet %d times tonight." % self.score)

    def jumps_in(self, fan):
        """Nobody waits for the stairs."""
        n = len(self.swims)
        self.swims.append(fan)
        self.world.remove(fan)
        self.fans.remove(fan)
        there = min(self.spots, key=lambda p: abs(p[0] - fan.x) + random.randint(0, 90)) if self.spots else (fan.x, 276)
        if there in self.spots:
            self.spots.remove(there)
        x, y, t = fan.x, fan.y, 0
        fan.layer, fan.face = "air", None
        self.sound("whoosh")
        while t < 1:
            t = min(1, t + self.dt / 0.62)
            fan.x, fan.y, fan.angle = x + (there[0] - x) * t, y + (there[1] - y) * t - 250 * t * (1 - t), (360 if n % 2 else -360) * t
            yield
        fan.picture, fan.angle, fan.hovers = fan.look + "_pool", 0, 2
        self.water(there[0], 0)
        self.sound("plop" if n % 3 else "splash")
        fan.hop(10, 0.3)

    def demo(self):
        """Up, up, up, over to the ones who are still dry, and boom."""
        while True:
            yield self.until(lambda: self.now and self.now.state == "bounces")
            s, there = self.now, 330 if self.turn % 2 else 300
            taps, s.eased = 3 if self.turn else 2, 3
            for i in range(taps + 1):
                here = s.bounces if i else 0
                yield self.until(lambda: s.bounces > here and self.time > s.beat - 0.02 or s.state != "bounces")
                if i < taps:
                    yield self.tap("space")
            self.hold("space", 0.5)                                                # and this one he keeps down
            yield self.until(lambda: s.state != "bounces", 1.5)
            yield 0.35
            yield self.until(lambda: s.state != "flies" or self.lands_at(s) > there or s.up < 40 and s.v < 0)
            yield self.hold("space", 1.2)
