"""Year 3, Like Clockwork. Inside the music box the team practices military: lines of four that turn like the hands of a clock, an eighth on
every count. Every line stands on a gear, so the one next to it always turns the other way. Space down is holding on, Space up is letting go."""
import math
import random

from minigame import Actor, Game, KeyPlate, Line, Words, chance, clamp, people, pictures

CAPTAIN = people("dance-braids")[0]
TEAM = people("""dance-headscarf dance-auburn-curls dance-dark-hair dance-red-braids dance-blond-curls dance-red-hair
dance-curls dance-black-headscarf dance-letterman dance-sweater dance-glasses dance-blond""".split())
pictures("clock_gear.png", 218, 119, "gear_0 gear_1 gear_2", whole=True)
pictures("clock_wheel.png", 230, 230, "wheel_0 wheel_1 wheel_2", whole=True)
pictures("clock_march.png", 688, 80, "march_0 march_1 march_2 march_3", whole=True)
pictures("clock_drum.png", 688, 384, "drum_0 drum_1 drum_2", whole=True)
pictures("clock_slide.png", 96, 61, "slide_0 slide_1 slide_2 slide_3", whole=True)
pictures("clock_hang.png", 76, 84, "hang_0 hang_1 hang_2 hang_3 hang_4", whole=True)
pictures("clock_grab.png", 108, 71, "grab_0 grab_1 grab_2 grab_3", whole=True)
pictures("clock_stomp.png", 64, 73, "stomp_0 stomp_1 stomp_2 stomp_3 stomp_4", whole=True)

pictures("clock_them.png", 228, 72, "them_0 them_1 them_2 them_3", whole=True)
pictures("clock_us.png", 228, 72, "us_0 us_1 us_2 us_3", whole=True)

pictures("clock_snow.png", 400, 300, ["snow_%d" % n for n in range(8)], whole=True)
pictures("clock_light.png", 688, 384, "moonlight", whole=True)
pictures("clock_glow.png", 96, 40, "glow", whole=True)
pictures("clock_ring.png", 68, 34, "ring", whole=True)

pictures("clock_floor.png", 504, 240, "floor_0 floor_1 floor_2", whole=True)
FLAT = .36                                              # how flat the round floor looks at the end
RISE = 461                                              # how far the floor goes up at the end
HALF, GAP, FLOOR = 76, 215, 240                         # half a line, from gear to gear, and how far down their middles are
SIDES = "east south-east south south-west west north-west north north-east".split()
SAYS = ((0, "Who's missing?"), (24, "That was hour four!"), (46, "Hour six!"), (68, "Hour nine! One more time!"))
FASTER = ((0, .68), (24, .58), (46, .50), (68, .44))    # from this second on a count takes this long
LAST = 90
TAP = .25                                               # shorter than this is a tap, and that holds on to nobody
HAMMER = .5                                             # the same for somebody who presses again and again


def middle(k):
    return 104 + GAP * k


def across(degrees):
    return math.cos(math.radians(degrees)), math.sin(math.radians(degrees))


class Row:
    """A gear and the four who stand on it."""

    def __init__(self, game, k):
        self.game, self.side = game, 0
        self.gear = Actor("gear_0", 0, FLOOR + 64, layer="floor", shadow=False)
        self.team = [Actor(TEAM[n], 0, FLOOR) for n in range(4)]
        self.bells = [Actor("clock_bell", 0, 0, layer="air", shadow=False, joint="top", scale=.5, alpha=0) for _ in range(2)]
        self.cat = Actor("cat-asleep", 0, 0, shadow=False, alpha=0)
        self.becomes(k)

    def becomes(self, k):
        """The last gear on the left turns into the next one on the right."""
        self.k, self.open, self.empty = k, k in self.game.opens, k in self.game.empties
        for i, who in enumerate(self.team):
            who.picture, who.alpha = TEAM[(k * 4 + i) % 12], 0 if self.empty else 1
            who.shadow = not self.empty
        for bell in self.bells:
            bell.alpha = 0
        self.cat.alpha = 1 if self.empty else 0

    def dye(self, tint):
        """The line he's on stands in the light, the others wait in the blue."""
        for who in self.team:
            who.tint = tint

    @property
    def way(self):
        return self.game.way if self.k % 2 == 0 else -self.game.way

    def angle(self, turned, end=0):
        return ((225 + 45 * turned if self.k % 2 == 0 else 135 - 45 * turned) + 180 * end) % 360

    def hand(self, turned, end):
        x, y = across(self.angle(turned, end))
        return middle(self.k) + HALF * x, FLOOR + HALF * y / 2

    def place(self, turned, hop):
        self.gear.x = middle(self.k)
        self.gear.picture = "gear_%d" % (int(round((turned if self.k % 2 == 0 else -turned) * 3)) % 3)
        x, y = across(self.angle(turned))
        face = SIDES[int(round((self.angle(turned, self.side) + 90 * self.way) / 45)) % 8]
        self.cat.x, self.cat.y, self.cat.flip = middle(self.k) + 30 * x, FLOOR + 6 + 15 * y, x < 0
        for who, far in zip(self.team, (.62, .2, -.2, -.62)):
            who.x, who.y, who.face = middle(self.k) + far * HALF * x, FLOOR + far * HALF * y / 2, face
            if not who._air:
                who.z = hop


class Clockwork(Game):
    title = "Like Clockwork"
    how = "Hold Space to hold on to the end of a line. Let go when the gold line lights up, and hold on again before you get there."
    controls = [("space", "hold on"), ("mouse", "hold on with the button")]
    bounds = (0, 150, 20000, 298)
    goals = (18, 42, 46)
    first_star = (16, 14, 12)
    instruments = "snare bass-drum"
    sounds_like = "workshop"

    # ---- the course ---------------------------------------------------------
    def start(self):
        less = min(3, self.lost_rounds)
        self.goals = (18, 16, 14, 12)[less], Clockwork.goals[1] - (0, 6, 11, 14)[less], Clockwork.goals[2] - (0, 6, 11, 14)[less]    # slower clock, fewer lines
        self.opens, self.empties, self.t = set(), set(), 0  # t is how long it has been going, once he knows how it works
        self.beat, self.last, self.turned, self.way = 0.0, 0, 0, 1
        self.turning = None                             # from, to, and the counts it starts and ends at
        self.lesson, self.waited = 2, 0
        self.chain, self.falls, self.about, self.calls = 0, 0, None, [48, 59, 70, 81]
        self.halls = [Actor("clock_works", 0, 10, z=-349, layer="floor", shadow=False) for _ in range(3)]
        self.tiles = [[n - 1, False] for n in range(3)]
        self.banners = [Actor("clock_banner", 0, 14, z=-8, layer="floor", shadow=False, joint="top", swings=3) for _ in range(3)]
        self.posts = [Actor("clock_post", 0, 12, z=-165, layer="floor", shadow=False, alpha=0) for _ in range(3)]
        self.wheels = [Actor("wheel_0", 0, 200 + n, z=-215 + n, layer="floor", shadow=False) for n in range(4)]
        self.near = [Actor("clock_near", 0, 299 + n, z=-208, shadow=False) for n in range(2)]
        self.march = [Actor("march_1", 0, 186, z=-1, layer="floor", shadow=False) for _ in range(2)]
        self.spot = Actor("ring", 0, 0, layer="floor", shadow=False, alpha=0, scale=.7)
        self.gold = [Line([], color, wide, layer="floor", y=310) for color, wide in (("#8a5a20", 9), ("#ffe08a", 5))]
        self.rows = [Row(self, k) for k in range(1, 6)]
        self.thor = Actor("grab_2", 0, 0)
        self.glow = Actor("glow", 0, 0, layer="floor", shadow=False)
        self.ring = Actor("ring", 0, 0, layer="floor", shadow=False, alpha=0)
        self.moonlight = Actor("moonlight", 0, 342, layer="air", shadow=False)
        self.snow = Actor("snow_0", 0, 300, layer="air", shadow=False)
        self.tip = KeyPlate("space", "Hold", self.thor)
        self.why = Words("", size=2, plate=True, layer="air", color="#ffd9a0", alpha=0)       # what was wrong, over the key
        self.why_till, self.grabbed, self.hurries = 0, 0, False
        self.owed, self.misses, self.leaves, self.presses, self.pointed = None, 0, None, [], None
        self.soon = None
        self.captain = Actor(CAPTAIN, 0, 188)
        self.state, self.k, self.end, self.grip = "tail", 2, 0, False
        self.camera = middle(2) - 165
        self.says, self.stood, self.seen_at = list(SAYS), None, -9
        self.said, self.quiet, self.held_on, self.hit = None, 0, False, set()
        self.everybody(0)
        self.follow_hand()
        self.look(0)
        self.top_line()

    def demo(self):
        """Holds on, lets go when he points at the next line, holds on again."""
        self.lesson = 0
        yield .5
        yield self.hold("space", 1.1)
        while True:
            yield .4
            yield self.hold("space", max(.1, (getattr(self, "lands", 4) + 2.45 - self.beat) * self.length()))

    def lines(self):
        return "%d line%s" % (self.score, "" if self.score == 1 else "s")

    def row(self, k):
        return next(r for r in self.rows if r.k == k)

    def length(self):
        """How long one count takes now."""
        return [seconds for since, seconds in FASTER if self.t >= since][-1] * (1 + .12 * self.lost_rounds)

    def hammers(self):
        """He presses again and again, so it isn't holding on."""
        self.presses = [at for at in self.presses if at > self.time - 3]
        return len(self.presses) > 5

    def spare(self):
        """So many seconds early or late is still fine. Not for somebody who only taps the key and never holds on."""
        return .08 if self.hammers() or self.presses and self.time - self.presses[-1] < .25 else (.3 if self.t < 46 else .22) + .04 * self.lost_rounds

    # ---- the clock that everything hangs on -----------------------------------
    def update(self, dt):
        was, self.grip = self.grip, self.held("space") or self.mouse_down
        if self.over:
            return
        if self.grip and not was:
            self.presses.append(self.time)
            self.grabbed = self.time
        if self.state == "last":
            return self.is_last(dt, self.grip and not was)
        if self.lesson == 0:
            self.t += dt
        rate = 1 / self.length()
        if self.lesson and self.stuck():
            self.waited += dt
            rate = 0 if self.waited < 8 else rate
        else:
            self.waited = 0
        self.beat += dt * rate
        if int(self.beat) > self.last:
            self.last = int(self.beat)
            self.tick(self.last % 8 + 1)
        while self.says and self.t >= self.says[0][0]:
            self.captain.say(self.says.pop(0)[1], 2)
        self.everybody(dt)
        getattr(self, "is_" + self.state)(dt, self.grip and not was)
        self.look(dt)
        self.top_line()

    def stuck(self):
        """The first two lines wait for him: until he lets go, and until he holds on again."""
        if self.state == "holds":
            return self.points() == 1 and self.beat % 1 > .5
        return self.state == "flies" and not self.grip and self.lands - self.beat < .5

    def tick(self, n):
        self.count = n
        self.hear(n)
        if self.about and self.last == self.about:
            self.sound("breaker")
            self.shake(5, .3)
            self.turned += self.way
            self.way *= -1
            self.turning = self.turned, self.turned + 7 * self.way, self.last + .4, self.last + 3
            self.about = None
            return
        if self.turning and self.last < self.turning[3]:
            return
        if self.turning:
            self.turned = self.turning[1]
            self.turning = None
            return
        self.turned += self.way
        self.stepped = self.beat

    def hear(self, n):
        """The clack of the gears, and the drums they march to: the big one on 1 and 5, the snare on the rest."""
        self.sound("clack")
        self.drum("bass-drum" if n % 4 == 1 else "snare", .6)
        if self.t > 68:
            self.burst("sparks", (self.thor.x, self.thor.y), 2)
            for _ in range(2):                              # the pins pluck the comb so fast that it sparks
                self.burst("sparks", (self.camera + random.randint(40, 600), 112), 3)

    def now(self):
        """How many eighths the gears have turned right now, with the bit in between."""
        if self.turning:
            a, b, begins, ends = self.turning
            k = clamp((self.beat - begins) / (ends - begins), 0, 1)
            return a + (b - a) * k * k * (3 - 2 * k)
        k = clamp((self.beat - self.last) * self.length() / .12, 0, 1)
        return self.turned - self.way * (1 - k) ** 2

    # ---- what everybody does ----------------------------------------------------
    def everybody(self, dt):
        """Most of the time everybody stands still, and then nothing gets counted out again. That's what keeps it fast on a Chromebook."""
        turned = self.now()
        moved = abs(turned - round(turned))
        now = turned, self.way, self.k, self.state == "flies"
        if now != self.stood:
            self.stood = now
            for row in self.rows:
                if row.k < self.k - 1:
                    self.plan(row.k + 5)
                    row.becomes(row.k + 5)
                row.place(turned, 5 * math.sin(math.pi * min(1, moved)) if not self.turning else 0)
                near = row.k == self.k or self.state == "flies" and row.k == self.next
                row.dye(None if near else "#a9b4e6" if row.k in (self.k + 1, self.k + 2) else "#7c86c0")
            for n, wheel in enumerate(self.wheels):
                wheel.picture = "wheel_%d" % (int(round((turned if n % 2 else -turned) * 3)) % 3)
            clack = 0 if self.turning or not moved else 1 + int(moved * 2.9) % 2
            for hall, tile in zip(self.halls, self.tiles):
                hall.picture = "drum_%d" % clack if tile[1] else "clock_works"
        for row in self.rows:
            if row.open:
                self.hang_bells(row)
        if abs(self.camera - self.seen_at) > .3:
            self.seen_at = self.camera
            self.scenery()
        for march in self.march:
            march.picture = "march_%d" % (int(self.beat * 2) % 4)
        self.snow.picture = "snow_%d" % (int(self.time * 9) % 8)

    def scenery(self):
        """What's farther away goes by slower, and what's close to us faster."""
        at = self.camera
        for n, wheel in enumerate(self.wheels):
            wheel.x = at + (n * 300 - at * .75) % 1200 - 200
        for hall, post, banner, tile in zip(self.halls, self.posts, self.banners, self.tiles):
            if tile[0] * 688 - at * .5 < -690:
                tile[0] += 3
                tile[1] = self.t > 21
                self.stood = None
            hall.x, hall.flip = at + tile[0] * 688 - at * .5 + 320, tile[0] % 2 == 1
            side = -1 if hall.flip else 1
            banner.x, banner.z = hall.x + side * (76 if tile[1] else 157), 18 if tile[1] else -8
            post.x, post.alpha = hall.x - 344, 1 if tile[1] and [tile[0] - 1, False] in self.tiles else 0
        for n, front in enumerate(self.near):
            front.x = at + (n * 620 + 420 - at * 1.4) % 1240 - 240
        for n, march in enumerate(self.march):
            march.x = at + (n * 688 - at * .5) % 1376 - 368
        self.moonlight.x, self.snow.x, self.captain.x = at + 320, at + 300, at + 330

    def plan(self, k):
        """What comes at the right edge: a row of bells over the next line, and later a gear with nobody on it."""
        since = k - max(self.opens or [0])
        if self.t > 21 and (since == 2 and chance(.55) or since > 2 and chance(.8)):
            self.opens.add(k)
            if self.t > 64 and k + 1 not in self.opens and chance(.6):
                self.empties.add(k + 1)

    def hang_bells(self, row):
        up = row.open and (self.k, self.state) != (row.k, "sits") and row.k >= self.k
        top = row.way > 0
        for n, bell in enumerate(row.bells):
            bell.x, bell.y, bell.z = middle(row.k) + 107 + GAP * n, FLOOR + (-38 if top else 38) + 1, 105
            bell.alpha = clamp(bell.alpha + (.08 if up else -.08), 0, 1)

    # ---- Thor -------------------------------------------------------------------
    def points(self, turned=None):
        """1 when letting go now gets him to the next line, 2 to the one behind it, 0 when it gets him nowhere."""
        return 0 if self.turning or self.about else self.leads(turned)

    def leads(self, turned=None):
        row = self.row(self.k)
        a = row.angle(self.turned if turned is None else turned, self.end)
        going = (a + 90 * row.way) % 360
        if going == 0:
            return 2 if row.open else 0
        return 1 if going in (45, 315) and a in (45, 315) and self.k + 1 not in self.empties else 0

    def follow_hand(self):
        row = self.row(self.k)
        turned = self.now()
        a = math.radians(row.angle(turned, self.end))
        self.thor.x, self.thor.y = row.hand(turned, self.end)
        self.thor.z = 0
        self.thor.flip = math.cos(a) > .3
        self.thor.angle = 0

    def is_tail(self, dt, pressed):
        """Somebody has him by the tail. Nothing counts until he holds on himself."""
        self.follow_hand()
        if self.owed and self.time > self.owed[1]:
            self.owed, self.chain = None, 0
            self.explains("Hold on sooner")
        self.thor.picture = "stomp_%d" % (int(self.time * 6) % 5)
        if self.grip:
            self.state = "holds"
            self.thor.picture = "grab_2"
            self.thor.pop()
            if self.owed:
                self.counts(self.owed[0])

    def is_holds(self, dt, pressed):
        self.follow_hand()
        # in front of them he reaches back over his head, everywhere else he leans out and gets pulled along
        low = self.thor.y > FLOOR + 30
        self.thor.picture = "hang_%d" % (2 - int(2 * math.sin(self.time * 7))) if low else "grab_%d" % (1 + int(self.time * 8) % 3)
        self.show_way()
        if self.leaves is not None:
            if self.last < self.leaves:
                return                                  # a bit early, so he goes on the tick
            self.leaves = None
            if self.points():
                return self.let_go(self.points(), self.last)
        if self.grip:
            return
        if self.time - self.grabbed < (HAMMER if self.hammers() else TAP):
            self.explains("Keep holding")
            self.state, self.chain = "tail", 0
            self.hide_way()
            return self.missed()
        since, left = (self.beat - self.last) * self.length(), (self.last + 1 - self.beat) * self.length()
        far = self.points()
        begins = self.last
        if not far and not self.turning and not self.about:
            close = self.spare()
            if left < close and self.points(self.turned + self.way):
                self.leaves = self.last + 1
                return
            if since < close and self.points(self.turned - self.way):
                far, begins = self.points(self.turned - self.way), self.last - 1
        if not far:
            self.explains("Keep holding" if self.turning or self.about else "Too late" if self.was_late() else "Too early")
            if self.lesson:                             # the first two lines don't let him fall
                self.state = "tail"
                self.hide_way()
                return self.missed()
        self.let_go(far, begins)

    def missed(self):
        """In the lesson. After four of them the clock starts anyway."""
        if self.lesson:
            self.misses += 1
            if self.misses == 4:
                self.knows(0)

    def explains(self, text):
        """What was wrong, on a small plate over the key, long enough to read it."""
        self.why.text, self.why_till = text, self.time + 1.8

    def tells(self, text, tone):
        """Over the key that hangs over his head, or they cover each other."""
        self.float(text, (self.thor.x, self.thor.y - 112), tone)

    def was_late(self):
        """If the last gold line is closer than the next one."""
        for n in range(1, 8):
            if self.leads(self.turned + self.way * n):
                return False
            if self.leads(self.turned - self.way * n):
                return True
        return False

    def let_go(self, far, begins):
        row = self.row(self.k)
        turned = self.turned - self.way * (self.last - begins) if far else self.now()
        a = row.angle(turned, self.end)
        self.going = across(a + 90 * row.way)
        self.starts = self.beat
        self.from_ = self.thor.x, self.thor.y
        x, y = row.hand(turned, self.end)
        self.hide_way()
        self.sound("whoosh")
        if not far:
            self.state, self.slid, self.hurries = "slides", 0, False
            return
        long = GAP * 2 if far == 2 else HALF * 2
        self.to = x + self.going[0] * long, y + self.going[1] * long / 2
        self.lands, self.next = begins + far * 2, self.k + far
        self.state = "flies"
        ahead = self.row(self.next)
        then = self.turned + self.way * (self.lands - self.last)
        ahead.side = min((0, 1), key=lambda e: abs(ahead.hand(then, e)[0] - self.to[0]))

    def is_flies(self, dt, pressed):
        k = clamp((self.beat - self.starts) / (self.lands - self.starts), 0, 1)
        far = self.next - self.k
        self.thor.x = self.from_[0] + (self.to[0] - self.from_[0]) * k
        self.thor.y = self.from_[1] + (self.to[1] - self.from_[1]) * k
        self.thor.flip, self.thor.angle = False, 12 * self.going[1] if far == 1 else 0
        self.thor.z = 0 if far == 1 else 46 * min(1, 5 * k, 5 * (1 - k)) + 6 * math.sin(k * 9.4)
        self.thor.picture = "clock_leap" if far == 2 else "grab_2" if self.grip else "slide_%d" % (1 + int(self.time * 10) % 3)
        if chance(dt * 22):
            self.burst("sparks" if far == 1 else "stars", (self.thor.x - 20, self.thor.y), 1)
        if far == 2:
            for n, bell in enumerate(self.row(self.k).bells):
                if abs(bell.x - self.thor.x) < 14 and not bell.swings:
                    bell.swings = 24
                    self.sound("swings")
                    self.burst("stars", (bell.x, bell.y - 60), 5)
        if self.beat < self.lands:
            return
        row = self.row(self.next)
        near = [e for e in (0, 1) if abs(row.hand(self.turned, e)[0] - self.to[0]) + abs(row.hand(self.turned, e)[1] - self.to[1]) < 16]
        if near and not self.turning and not row.empty:
            self.caught(row, near[0], far)
        else:
            self.state, self.slid, self.k, self.hurries = "slides", 0, self.next, False

    def caught(self, row, end, far):
        for bell in self.row(self.k).bells:
            bell.swings = bell.alpha = 0
        self.k, self.end, self.state = row.k, end, "holds" if self.grip else "tail"
        row.side = end
        self.leaves, self.owed = None, (far, self.time + .45 + .1 * self.lost_rounds)
        if self.state == "holds":
            self.counts(far)

    def counts(self, far):
        """He holds on to a new line, in time or only a bit late."""
        self.owed, row = None, self.row(self.k)
        self.knows(self.lesson - 1)
        self.score += far
        self.sound("clap")
        self.chain += 1
        self.shake(2, .12)
        self.burst("sparks", (self.thor.x, self.thor.y - 34), 7)
        for n, who in enumerate(row.team):
            who.jump(12, .22)
        self.tells("+2" if far == 2 else "+1", "good")
        if self.calls and self.t > self.calls[0] and self.count in (1, 5) and not self.lesson:
            self.calls.pop(0)
            self.about = self.last + 3
            self.captain.say("A-bout FACE!", 1.6, big=True)
            self.sound("whistle")
        if self.chain % 16 == 0:
            self.sound("bong")
            self.shake(6, .5)
            self.said, self.quiet = None, self.time + 2
            self.call("BONG! 16 lines in a row!", self.lines())
            for march in self.march:
                march.jump(12, .4)

    def knows(self, left):
        """The clock starts when two lines have caught him, or when he has tried it often enough."""
        self.lesson = max(0, left)
        if not self.lesson and self.clock is None:
            self.t, self.clock = 8, LAST - 8

    def is_slides(self, dt, pressed):
        """He let go too early or too late, so he goes wherever he was pointing."""
        step = 330 * dt
        self.slid += step
        self.thor.x += self.going[0] * step
        self.thor.y = clamp(self.thor.y + self.going[1] * step / 2, 194, 292)
        self.thor.picture = "slide_%d" % (1 + int(self.time * 10) % 3)
        self.thor.flip = self.going[0] < -.1
        self.hurries = self.hurries or pressed
        if self.slid > 130 or self.thor.y in (194, 292):
            self.state, self.sits, self.chain = "sits", .5 if self.hurries else 1.1, 0
            self.falls += 1
            if self.falls == 3:
                self.knows(0)
            self.thor.thump(3)
            self.sound("board")
            self.burst("stars", (self.thor.x, self.thor.y - 50), 6)

    def is_sits(self, dt, pressed):
        self.thor.angle = 0
        self.thor.picture = "slide_3" if self.sits > .6 else "clock_salute"
        if chance(dt * 5):
            self.burst("stars", (self.thor.x + 16, self.thor.y - 44), 2)
        self.sits = min(self.sits, .15) if pressed and not self.hammers() else self.sits - dt
        if self.sits > 0 or self.turning or self.about:
            return
        # somebody has a hand free for him one or two counts before they point at the next line
        ticks = next(n for n in range(1, 9) if (self.last + n) % 4 < 2 and (self.last + n - self.beat) * self.length() > .3)
        k = int(clamp(round((self.thor.x - 104) / GAP), self.k, self.k + 1))
        while k in self.empties:
            k += 1
        self.k, row = k, self.row(k)
        then = self.turned + self.way * ticks
        early = 45 * ((self.last + ticks) % 4)
        self.end = 0 if row.angle(then) == (225 + early if row.way > 0 else 135 - early) else 1
        self.starts, self.lands = self.beat, self.last + ticks
        self.from_, self.to = (self.thor.x, self.thor.y), row.hand(then, self.end)
        row.side = self.end
        self.state = "pulled"

    def is_pulled(self, dt, pressed):
        """Up by his tail, backwards."""
        k = clamp((self.beat - max(self.starts, self.lands - 1)) / min(1, self.lands - self.starts), 0, 1)
        self.thor.x = self.from_[0] + (self.to[0] - self.from_[0]) * k
        self.thor.y = self.from_[1] + (self.to[1] - self.from_[1]) * k
        self.thor.z = 120 * k * (1 - k)
        self.thor.picture = "stomp_0"
        if self.beat >= self.lands:
            self.state = "tail"

    # ---- what helps him ------------------------------------------------------------
    def show_way(self):
        """A gold line on the brass. It's pale while it's still to come, and bright while letting go is right."""
        now = self.last, self.k, self.end, self.turned, bool(self.turning or self.about)
        if now != self.pointed:
            self.pointed = now
            self.soon = None if now[4] else next((n for n in range(8) if self.leads(self.turned + self.way * n)), None)
            if self.soon is not None:
                self.draw_way(self.turned + self.way * self.soon)
        if self.soon is None:
            return self.hide_way()
        if self.soon:
            self.ring.alpha = self.spot.alpha = .5
        else:
            self.ring.alpha, self.spot.alpha = .7 + .3 * math.sin(self.time * 14), 0

    def draw_way(self, turned):
        row, far = self.row(self.k), self.leads(turned)
        x, y = row.hand(turned, self.end)
        gx, gy = across(row.angle(turned, self.end) + 90 * row.way)
        long = GAP * 2 if far == 2 else HALF * 2
        to = x + gx * long, y + gy * long / 2
        for line, pale in zip(self.gold, (.45, .6)):
            line.points, line.alpha = [(x, y - 310), (to[0], to[1] - 310)], pale if self.soon else 1
        for ring, at in ((self.ring, to), (self.spot, (x, y))):
            ring.x, ring.y, ring.z = at[0], 307, 307 - at[1] - 17

    def hide_way(self):
        self.ring.alpha = self.spot.alpha = 0
        self.pointed = self.soon = None
        for line in self.gold:
            line.points = []

    def help_him(self):
        """The key over his head. Whoever got six lines in a row knows it by now."""
        if self.state == "sits" and self.sits > 0:
            return self.tip.show("space", "Get up")
        if self.state == "slides" or self.state == "flies" and self.grip:
            return self.tip.show()
        if self.state != "holds":
            return self.tip.show("space", "Hold")
        if self.chain >= 6 and not self.lost_rounds and self.k + 1 not in self.empties:
            return self.tip.show()
        if self.soon == 0:
            if "Let" not in self.tip.text:
                self.tip.scale = 1.3
            return self.tip.show("space", "Let go!")
        self.tip.show("space", "Hold %d" % self.soon if self.soon and self.soon < 4 else "Hold")

    def look(self, dt):
        """The gear he's on stays on the left, and the next two are on the right."""
        to = middle(self.k) - 165
        if self.state == "flies":
            k = clamp((self.beat - self.starts) / (self.lands - self.starts), 0, 1)
            to += GAP * (self.next - self.k) * k
        self.camera += (to - self.camera) * min(1, dt * 7)
        if self.state in ("slides", "sits", "pulled"):
            self.thor.x = max(self.camera + 48, self.thor.x)                            # never out of the picture
        # over the gears, which count as standing at 304
        self.glow.x, self.glow.y, self.glow.z = self.thor.x, 306, 306 - self.thor.y - 18

    def top_line(self):
        if self.state in ("tail", "pulled") or self.state == "sits" and self.sits <= 0:
            text = "Hold Space to hold on"
        elif self.state in ("sits", "slides"):
            text = "Press Space to get up"
        elif self.about or self.turning:
            text = "Hold on!"
        elif self.state == "flies" and (self.lesson or self.chain < 6 and not self.grip):
            text = "Hold Space before you get there"
        elif self.lesson:
            text = "Let go at the gold line"
        elif self.state == "holds" and self.k + 1 in self.empties:
            text = "Nobody there! Take the long gold line"
        elif self.t < 48 and self.state == "holds" and self.row(self.k).open and self.soon is not None and self.points(self.turned + self.way * self.soon) == 2:
            text = "The long gold line is worth 2"
        else:
            text = "Let go at the gold line, then hold"
        if (text, self.score) != self.said and self.time >= self.quiet:
            self.said = text, self.score
            self.call(text, self.lines())
        self.help_him()
        if self.soon == 0:                              # it waits while the key says Let go!
            self.why_till += self.dt
        self.why.alpha = 1 if self.time < self.why_till and self.soon != 0 else 0
        self.why.x, self.why.y = clamp(self.thor.x, self.camera + 84, self.camera + 556), max(82, self.thor.y - 137)
        if (self.about or self.turning) and abs(self.why.x - self.captain.x) < 116:
            self.why.x = self.captain.x - 116                                           # next to what she yells

    # ---- the last part: one single line under the open lid ---------------------------
    def time_up(self):
        if self.state != "last":
            self.state, self.clock, self.last_part = "last", None, "up"
            self.hide_way()
            self.tip.show()
            self.why.alpha = 0
            self.run(self.finale())

    def is_last(self, dt, pressed):
        if self.last_part == "round":
            self.swings_him(dt, pressed)

    def finale(self):
        """The floor goes up, three lines become one, and Thor is at the end of it."""
        self.sound("hull")
        self.shake(7, .6)
        self.call("One single line!", self.lines())
        self.captain.say("One line, everybody!", 2)
        left = self.camera
        self.mid = left + 320, 222
        self.night = Actor("clock_night", left + 320, 100, z=RISE - 336, layer="floor", shadow=False)
        self.disc = Actor("floor_0", left + 320, 340, z=RISE, layer="floor", shadow=False)
        # Sumner on the left, everybody else on the right, and the moon in the gap
        self.fans = [Actor("%s_%d" % (side, (n + k) % 4), left + x + (n % 2) * 19, 130 + n * 9, z=RISE, layer="floor", shadow=False)
                     for k, (side, x) in enumerate((("them", 62), ("us", 560))) for n in range(3)]
        self.ledges = [Actor("clock_ledge", left + x, 125, z=RISE - 201, layer="floor", shadow=False, flip=x > 320) for x in (120, 520)]
        self.close = [Actor("clock_backs", left + x, 345, z=-70, shadow=False, flip=n == 1) for n, x in enumerate((-20, 660))]
        self.belfry = [Actor("clock_bell", 0, 0, z=400, shadow=False, joint="top", scale=.5) for _ in range(8)]
        for n, bell in enumerate(self.belfry):
            x, y = across(180 + 45 * n)
            bell.x, bell.y = self.mid[0] + 250 * x, self.mid[1] + 250 * FLAT * y + 1
        near = sorted(self.rows, key=lambda r: abs(middle(r.k) - left - 320))[:3]
        self.rest = [a for r in self.rows if r not in near for a in r.team + [r.gear, r.cat] + r.bells] + [a for r in near for a in r.bells + [r.cat]]
        self.crew = [a for r in sorted(near, key=lambda r: r.k) for a in r.team]
        self.crew[6:] = [self.captain] + self.crew[6:11]
        self.rest += [a for r in near for a in r.team if a not in self.crew]
        for a in self.rest:
            a.alpha = 0
        self.gears = [r.gear for r in near]
        self.rows, self.about, self.turning = [], None, None
        self.whirl, self.speeds, self.rung, self.leaps = 180.0, 0.0, 0, 0
        spots = [self.on_line(n) for n in range(13)]
        for n, who in enumerate(self.crew):
            who.alpha, who.tint = 1, None
            who.glide(*spots[n], 1.7)
            who.hops = True
        self.thor.glide(*spots[12], 1.7)
        self.ring.alpha = 0
        world = [(m, m.z) for m in self.march + self.near + self.wheels + self.halls + self.posts + self.banners + self.gears]
        for n in range(100):
            k = n / 99
            k = k * k * (3 - 2 * k)
            down = RISE * (1 - k)
            self.night.z, self.disc.z = down - 336, down - 8
            for head in self.close:
                head.z = -70 + 84 * k
            for m, z in world:
                m.z = z - RISE * k
            self.moonlight.alpha = 1 - .7 * k
            self.glow.x, self.glow.y, self.glow.z = self.thor.x, 342, 342 - self.thor.y - 18
            for fan in self.fans:
                fan.z = down
            for rock in self.ledges:
                rock.z = down - 201
            yield
        for who in self.crew:
            who.hops = False
        self.call("Let go at every bell, then hold", self.lines())
        self.dangles, self.rang = 0, -9
        self.tick_at, self.bell_at, self.drummed, self.last_part = 0.0, 0, 0, "round"

    def on_line(self, n, way=None):
        """Where number n of the thirteen is. Thor is number twelve, at the end."""
        x, y = way or across(self.whirl)
        far = -222 + 444 * n / 12
        return self.mid[0] + far * x, self.mid[1] + far * y * FLAT

    def swings_him(self, dt, pressed):
        """Three times around. There's a bell on every count, and he only reaches it when he lets go."""
        beat = self.pace = max(.38, .68 - .013 * self.bell_at) * (1 + .1 * self.lost_rounds)
        self.tick_at += dt / beat
        self.whirl = 180 + 45 * self.tick_at
        face, way = SIDES[int(round((self.whirl + 90) / 45)) % 8], across(self.whirl)
        for n, who in enumerate(self.crew):
            who.x, who.y = self.on_line(n, way)
            who.face, who.z = face, 3 * abs(math.sin(self.tick_at * 6.3 + n))
        self.disc.picture = "floor_%d" % (int(self.time * 7) % 3)
        self.thor.x, self.thor.y = self.on_line(12)
        self.thor.flip = math.cos(math.radians(self.whirl)) > 0
        self.thor.picture = "stomp_0" if self.tick_at < self.dangles else "grab_%d" % (1 + int(self.time * 12) % 3)
        self.burst("dust", (self.thor.x, self.thor.y), 1) if chance(dt * 14) else None
        if int(self.tick_at) > self.drummed:
            self.drummed = int(self.tick_at)
            self.drum("bass-drum", .8)
        n = int(self.tick_at + .5)
        if n > self.bell_at:
            self.bell_at = n
        for i, bell in enumerate(self.belfry):
            c = i + 8 * math.ceil((self.tick_at - .8 - i) / 8)                  # the next time he gets there
            k = clamp(min((self.tick_at - c + 1.9) / .7, (c + .8 - self.tick_at) / .3), 0, 1) if 0 < c <= 24 else 0
            bell.z = 72 + 260 * (1 - k * k * (3 - 2 * k))
            bell.lit = c == n and not c in self.hit
        self.glow.x, self.glow.y, self.glow.z = self.thor.x, 342, 342 - self.thor.y - 18
        off = abs(self.tick_at - n) * beat
        if self.held_on and not self.grip and self.tick_at > self.dangles:
            self.thor.jump(22, .3)
            self.leaps += 1
            bell = self.belfry[n % 8]
            if off >= .2:
                self.dangles = self.tick_at + 1.2           # nothing there, so the girl next to him has him by the tail for a count
            elif 0 < n <= 24 and n not in self.hit:
                self.hit.add(n)
                self.rung += 1
                self.rang = n
                bell.swings = 26
                self.after(.8, self.calm, bell)
                self.sound("swings")
                self.burst("stars", (bell.x, bell.y - 60), 7)
                if n > 16:
                    self.float(str(n - 16), (bell.x, bell.y - 100), "good")
                random.choice(self.fans).jump(12, .3)
                if self.rung % 3 == 0:
                    self.score += 1
                    self.call("Let go at every bell, then hold", self.lines())
        self.held_on = self.grip
        if n < 7 or n - self.rang > 3:                      # the key stays until he rings them by himself
            self.tip.show("space", "Let go!" if -.25 < self.tick_at - n < .2 and n and n not in self.hit else "Hold")
        else:
            self.tip.show()
        if self.tick_at >= 24:
            self.last_part = "lets go"
            self.tip.show()
            self.run(self.slides_home())

    def trail(self):
        for _ in range(9):
            self.burst("dust", (self.thor.x - 16, self.thor.y), 2)
            yield .08

    def calm(self, bell):
        bell.swings = 0

    def slides_home(self):
        self.call("Let go!", self.lines())
        yield self.until(lambda: not self.grip, 1)
        self.sound("whoosh")
        self.said = None
        self.call()
        for bell in self.belfry:
            bell.alpha, bell.lit = 0, False
        for who in self.crew:
            who.face, who.z = "south", 0
        self.thor.flip, self.thor.picture = False, "slide_2"
        way = self.thor.glide(self.mid[0], 282, .8)
        self.run(self.trail())
        yield way
        self.thor.picture = "stomp_0"
        self.slow(3.4, on=self.thor, speed=.7)
        yield .5
        flake = Actor("clock_flake", self.thor.x + 26, self.thor.y + 1, z=170, shadow=False)
        for n in range(80):
            flake.z = 170 - 1.55 * n
            flake.x = self.thor.x + 6 + 20 * math.cos(n / 12) * (1 - n / 80)
            yield
        flake.remove()
        self.thor.picture = "stomp_1"
        yield .45
        self.thor.picture = "stomp_3"
        self.thor.say("ACHOO!", 2, big=True)
        self.shake(7, .5)
        self.burst("confetti", (self.mid[0] - 120, 200), 12)
        self.burst("confetti", (self.mid[0] + 120, 200), 12)
        self.sound("laugh")
        for who in self.crew + self.fans:
            who.jump(18, .4)
        self.cheer(None, 2)
        self.finish("Like clockwork!", "%s caught you." % self.lines(), "You rang %d of 24 bells." % self.rung)
