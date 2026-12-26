"""A field that goes by: three lanes, somebody who runs, and the other team that comes the other way.

Pink Out is played in here, and so is the last minute of the state final. x counts from where the run began, and the view hangs on to self.far.
"""
import math
import random

from minigame import Actor, Key, Line, clamp, pictures

from pitch import Soccer

LANES = 204, 244, 286                                   # where their feet are
WIDE = 688                                              # how wide the paintings are
GIRLS = ["mate%d" % n for n in range(1, 5)] + ["rival%d" % n for n in range(1, 5)]
pictures("girls.png", 64, 70, ["%s_%d" % (look, n) for look in GIRLS for n in range(9)], whole=True)
pictures("players.png", 64, 70, ["%s_%d" % (look, n) for look in ("their_keeper", "our_keeper") for n in range(9)], whole=True)


class Run(Soccer):
    far = 0                                             # how far they've run
    pace = 0                                            # how fast that is right now
    lead = 170                                          # where on the screen they run
    quick = 100                                         # how fast the others come toward us
    copies = ()

    # ---- everybody once more, upside down in the wet grass or as a long shadow

    def wet(self, who, alpha=0.3, tint=None, **more):
        c = Actor(who.picture, who.x, who.y, layer="floor", joint="bottom", angle=180, alpha=alpha, tint=tint, shadow=False, flip=True, **more)
        c.of, c.full = who, alpha
        if not self.copies:
            self.copies = []
        self.copies.append(c)
        return who

    def copies_go(self):
        for c in list(self.copies):
            who = c.of
            if who.gone:
                c.remove()
                self.copies.remove(c)
                continue
            c.x, c.y, c.flip, c.angle, c.scale = who.x, who.y + who.z, not who.flip, 180 - who.angle, who.scale
            if c.picture != who.picture:
                c.picture = who.picture
            c.alpha = c.full * who.alpha * clamp(1 - who.z / 130, 0.2, 1)

    # ---- the ones who come toward us

    def comes(self, *who, **more):
        """A few of the other team come at the same time. Every one of them is (what she does, where, how many seconds later).

        She "stays" in her lane and slides there, "follows" the ball until she has to slide, is "tall" and gets everything that's high, or stands
        "between" two lanes. Where is counted from the ball, and it's only decided a second before they're there: 0 is the lane of the ball, 1 the
        one next to it and 2 the other one.
        """
        group = []
        for n, (kind, where, later) in enumerate(who):
            quick = more.get("quick", self.quick)
            look = more.get("look") or (self.others[3] if kind == "tall" else random.choice(self.others[:3]))
            x, lane = self.camera + 706 + later * (self.pace + quick), (self.lane + where) % 3
            y = LANES[lane] + random.randint(-8, 8)
            r = Actor(look + "_0", x, y, flip=True, joint="bottom", look=look, lane=lane, kind=kind, where=where, quick=quick, was=(x, y), down=0, close=False, beaten=False, sees=random.uniform(-0.03, 0.03), shadow=False)
            r.far, r.x0 = 0, round(x)
            if kind == "between":
                r.lane = min(lane, 1)
            self.them.append(r)
            self.wet(r, **self.water)
            group.append(r)
        self.groups.append(group)
        return group

    groups = ()

    def decides(self, group):
        """Now they run to where the ball is, and everybody can see where that is."""
        i = self.lane
        next_to = random.choice([0, 2]) if i == 1 else 1
        lanes = i, next_to, 3 - i - next_to
        for r in group:
            # a puddle can be one of them too
            r.lane = min(i, next_to) if getattr(r, "kind", "") == "between" else lanes[r.where]
        return lanes

    others = GIRLS[4:]
    spray = "drops"                                     # what flies up when somebody slides
    water = {}

    def when(self, r):
        """In how many seconds she's at the ball."""
        return (r.x - self.ball.x) / max(60, self.pace + r.quick * (1 - 0.5 * max(0, self.help)))

    def they_come(self, dt):
        b = self.ball
        for group in list(self.groups):
            if self.when(group[0]) < self.early + 0.8 * max(0, self.help):
                self.groups.remove(group)
                self.decides(group)
        for r in list(self.them):
            r.x -= r.quick * dt * (1 - 0.5 * max(0, self.help))
            t = self.when(r)
            if not r.down:
                if r.kind == "follows" and t < self.early + 0.8 * max(0, self.help):
                    # she goes wherever the ball goes, until she's so close that she has to slide
                    r.lane = self.lane
                to = LANES[r.lane] if r.kind != "between" else (LANES[r.lane] + LANES[r.lane + 1]) / 2
                r.y += clamp(to - r.y, -250 * dt, 250 * dt)
                if r.kind in ("stays", "follows", "slips") and t < self.slides + r.sees:
                    r.down = self.time
                    r.lane = min(range(3), key=lambda i: abs(LANES[i] - r.y))
                    self.sound("whoosh")
                    self.burst(self.spray, (r.x - 10, r.y), 6)
            if r.down:
                r.y += clamp(LANES[r.lane] - r.y, -160 * dt, 160 * dt)
                # feet first through the water, or flat on her stomach when she slips
                r.angle += ((-78 if r.kind == "slips" else 62) - r.angle) * min(1, dt * 16)
                r.picture = r.look + "_6"
                if random.random() < dt * 14:
                    self.burst(self.spray, (r.x + random.randint(-20, 10), r.y), 1)
            else:
                self.steps(r, [r.look + "_%d" % n for n in range(9)], 10)
            if not r.beaten:
                gap = r.x - b.x
                if abs(gap) < 15 and self.reaches(r):
                    r.beaten = True
                    self.loses(r)
                elif gap < -16:
                    r.beaten = True
                    if r.close:
                        self.was_close(r)
            if r.x < self.camera - 70:
                self.them.remove(r)
                r.remove()

    early = 1.3                                         # how long before they're there everybody can see where they're going
    slides = 0.44                                       # how long before she's there she has to go down

    def reaches(self, r):
        """Whether she gets the ball right now."""
        b = self.ball
        if r.kind == "slips":
            return False
        if r.kind == "between":
            return self.flying and abs(b.y - r.y) < 15 and b.z < 34
        # whoever has passed it in the very last moment did it
        return abs(b.y - r.y) < (8 if self.flying else 17) and (b.z < 19 or r.kind == "tall" and b.z < 75)

    flying = False

    # ---- the view, and what's in front of it and behind it

    joy = 0                                             # how long the people keep on jumping

    def stand(self, pairs, fence, y, back=None):
        """Two rows of people behind a fence, ten pairs in each. They're further away than the field."""
        self.fans = [Actor(pairs[(n * 5 + n // 10) % 12], 0, y - 13 * (n // 10), shadow=False, beat=random.uniform(0, 6), tint=back if n > 9 else None) for n in range(20)]
        self.fence = [Actor(fence, 0, 161, shadow=False) for n in range(3)]

    def stand_goes(self):
        cam = self.camera
        self.joy = max(0, self.joy - self.dt)
        for n, f in enumerate(self.fans):
            f.x = cam + (n % 10 * 74 + 37 * (n // 10) - cam * 0.75) % 740 - 48
            # they never stand still, and they jump when something goes well
            f.z = (13 if self.joy else 2.5) * abs(math.sin(self.time * (7 if self.joy else 2.2) + f.beat))
        off = cam * 0.75
        for n, f in enumerate(self.fence):
            # every second one is turned over, just like the stand behind it
            i = int(off // WIDE) + n
            f.x, f.flip = cam + i * WIDE - off + WIDE / 2, i % 2 == 1

    touched = None

    def shows(self, key, who, seconds=5):
        """A key over somebody's head until he has used it, and whoever plays with the mouse doesn't see it forever."""
        self.touched, gone = None, 0
        k = Key(key, who.x, who.y - 72)
        while gone < seconds and self.touched != key and not (self.touched == "click" and gone > 1):
            gone += self.dt
            k.x, k.y = who.x, who.y - who.z - 72
            yield
        k.remove()

    feet = pours = 0

    def heard(self, what, every):
        """A sound that goes on all the time, like the feet of everybody who runs along."""
        if self.time > self.feet:
            self.feet = self.time + every
            self.sound(what)

    def rains(self, colors=("#c9b8e0", "#9fb8dc"), many=12):
        """Two sheets of rain. Each one is the same after 700 to the side and 300 down, so it never ends."""
        self.rain = []
        for n, color in enumerate(colors):
            drops = [(random.randint(0, 700), random.randint(0, 300)) for _ in range(many)]
            long, points = (17, 11)[n % 2], []
            for x, y in drops:
                for right in (0, 700):
                    for low in (0, 300):
                        points += [(x + right, y + low), (x + right - long * 0.24, y + low + long), None]
            self.rain.append(Line(points, color, 1, layer="screen", alpha=(0.42, 0.26)[n % 2], falls=(620, 470)[n % 2]))

    def rain_falls(self):
        if self.time > self.pours:
            self.pours = self.time + 2.4
            self.sound("rain")
        for sheet in self.rain:
            down = self.time * sheet.falls
            sheet.y = down % 300 - 312
            sheet.x = -((down * 0.24 + self.camera * 0.55) % 700) - 10
