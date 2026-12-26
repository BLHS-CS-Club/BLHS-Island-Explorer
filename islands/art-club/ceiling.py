"""The fourth year: his own ceiling tiles. A ring closes wherever a stroke of paint goes, and the choir from next door came over to watch.

Every panel asks for something new: he holds, then he pushes the brush where it has to go, then the artist paints along, and at the end the paint flies."""
import math
import random

from minigame import Actor, Game, Key, Line, chance, clamp, crowd, people, pictures
from moment import spray
from strokes import PANELS

pictures("artist.png", 80, 80, "artist", turns=True)
pictures("brush_parts.png", 34, 32, "brush_metal brush_hair", whole=True)
pictures("gold.png", 16, 8, "gold_0 gold_1 gold_2", whole=True)
for number, panel in enumerate(PANELS):
    for k, one in enumerate(panel):
        pictures("p%d_%02d.png" % (number + 1, k), one[3], one[4], ["p%d_%02d_%d" % (number + 1, k, i) for i in range(one[2])], whole=True)
CHOIR = people("girl-braids boy-letterman girl-curls boy-backpack boy-teal-sweater girl-red-braids boy-green-hoodie girl-blond-curls")
SEATS = 34, 84, 134, 184, 424, 476, 528, 584
LEFT, TOP = 140, 30                            # where the panel is that he paints
APART = 372                                    # from one panel to the next
HAND, HIS = (338, 262), (270, 262)             # where Thor and the artist hold their poles
LEAD = 4                                       # so many beats before the first stroke
SPEEDS = 96, 104, 112, 124
WINDOW, SHARP = 0.28, 0.14                     # how many seconds next to the beat still count, and count in full
LANTERN = 6                                    # every so many good strokes somebody lights a lantern
SUNG = 10, 5                                   # points for a stroke, thick and shiny or thin and pale
WHOLE = 0.93                                   # a stroke that's painted this far is a whole one
AWAY = 62                                      # the mouse can be this far from the light and still pushes the brush
CORNER = LEFT + 176, TOP + 104, LEFT + 352, TOP + 174       # where he signs it
# the arrows, and which way each one pushes
ARROWS = ("right", 1, 0), ("left", -1, 0), ("down", 0, 1), ("up", 0, -1)
MINE = [[stroke for stroke in panel if not stroke[9]] for panel in PANELS]
ALL = sum([len(panel) for panel in MINE])
# the four panels in the hallway, and the lights that go on from the front to the back: x, y and how far each one shines
# every row of the ceiling has its own lights: his four first, then further and further back, and then the whole hallway
ROWS = (((218, 34, 58), (309, 38, 74), (404, 38, 74), (490, 34, 58)), ((252, 88, 46), (315, 86, 58), (396, 86, 58), (464, 88, 46)),
        ((278, 121, 38), (331, 120, 52), (394, 120, 52), (448, 121, 38)), ((300, 150, 62), (366, 160, 70), (436, 150, 62), (92, 170, 120), (560, 170, 120)),
        ((320, 190, 420),))
QUAD = (468, 12), (569, 12), (517, 67), (450, 67)
# what he does on every panel, and what the artist says when the next one comes
TELLS = "Press when the ring closes, and hold it", "Hold the arrow you see", "Paint your gold rings", "Hold the arrow you see"
DRAGS = "Press when the ring closes, and hold it", "Drag the brush along the line", "Paint your gold rings", "Drag the brush along the line"
SAYS = "", "That's your sail. The captain is next, and now you push the brush.", "I'll help you with the winter night. The teal rings are mine.", "The last one is you, with paint all over the place."


def far(ax, ay, bx, by):
    return math.sqrt((bx - ax) ** 2 + (by - ay) ** 2)


ROUND = [(math.cos(i * 6.283 / 16), math.sin(i * 6.283 / 16)) for i in range(17)]


def ring(x, y, wide):
    """A circle for a Line."""
    return [(x + wide * right, y + wide * down) for right, down in ROUND]


class Track:
    """The time on one panel, counted in beats, and every stroke has its own beat."""

    def __init__(self, game, speed):
        self.game, self.at, self.since, self.speed = game, 0, game.time, speed

    @property
    def beat(self):
        return self.at + (self.game.time - self.since) * self.speed / 60

    def go(self, speed):
        """From now on it's faster or slower. When speed is nearly 0 everything waits for him."""
        self.at, self.since, self.speed = self.beat, self.game.time, speed


class Stroke:
    """One stroke of the brush: when it starts, how long it is and where it goes."""

    def __init__(self, panel, k):
        self.beat, self.long, self.steps, self.wide, self.tall, self.x, self.y, self.color, self.path, self.his = PANELS[panel][k]
        self.name = "p%d_%02d_" % (panel + 1, k)
        self.beat += LEAD
        self.picture = self.ring = self.way = self.key = None
        self.state = "waits"                   # waits, on, done or missed
        self.good = self.dry = False
        self.done = 0                          # how much of it is painted, from 0 to 1
        self.legs = [far(*a, *b) for a, b in zip(self.path, self.path[1:])]
        self.whole = sum(self.legs)

    def leg(self, k):
        """Which part of the line that is, and how far along it."""
        go = clamp(k, 0, 1) * self.whole
        for i, leg in enumerate(self.legs):
            if go <= leg or i == len(self.legs) - 1:
                return i, min(1, go / leg)
            go -= leg

    def spot(self, k):
        """Where the brush is when that much of the stroke is done, on the screen."""
        if not self.legs:
            return LEFT + self.path[0][0], TOP + self.path[0][1]
        i, part = self.leg(k)
        (ax, ay), (bx, by) = self.path[i], self.path[i + 1]
        return LEFT + ax + (bx - ax) * part, TOP + ay + (by - ay) * part

    def goes(self, k):
        """Which way the line runs there: how much to the right and how much down."""
        i, part = self.leg(k)
        (ax, ay), (bx, by) = self.path[i], self.path[i + 1]
        return (bx - ax) / self.legs[i], (by - ay) / self.legs[i]

    def tidies(self):
        """The ring, the line and the arrow are only there until the stroke is."""
        for one in (self.ring, self.way, self.key):
            if one:
                one.remove()
        self.ring = self.way = self.key = None

    def arrow(self, k):
        """The arrow key that goes that way."""
        dx, dy = self.goes(k)
        return max(ARROWS, key=lambda way: way[1] * dx + way[2] * dy)[0]


class YourTile(Game):
    title = "Your tile"
    how = "You paint the ceiling while the choir watches. Press when the ring closes, and hold it until the brush is at the end. Try to get 25 good strokes."
    controls = [("space", "press and hold"), ("arrows", "push the brush, from the second tile on"), ("mouse", "or hold the button and drag it")]
    goals = (180, 340, 490)
    scene = "roof_dark"
    darkness = 0.72
    moves = []
    sounds_like = "class"
    school = "Art Club makes art after school, and some of the ceiling tiles in our school are painted."

    def start(self):
        # everything on the ceiling hangs on this one, and the whole ceiling slides to the next panel
        self.roof = Actor(None, 320, 300, layer="floor")
        for n in range(-1, 5):
            self.roof.attach(Actor("roof_%d" % ((n + 4) % 4 + 1), 0, 0, shadow=False), n * APART, 0)
            self.roof.attach(Actor("p%d_bare" % (n + 1) if 0 <= n < 4 else "roof_hole", 0, 0, shadow=False), n * APART, -90)
        self.lamp = Actor(None, 320, 112, shines=225, shadow=False)
        self.singers, self.lanterns = [], []
        for i, x in enumerate(SEATS):
            who = Actor(CHOIR[i], x, 322 + 5 * (i % 2), face="north-east" if x < 320 else "north-west", shadow=False)
            light = Actor("lantern-orange" if i % 2 else "lantern-teal", x + (18 if x < 320 else -18), 336, z=74, tint="#4a4358", shadow=False)
            light.burns = False
            self.singers.append(who)
            self.lanterns.append(light)
        self.host = Actor("artist", 262, 304, face="north-east", shadow=False)
        self.wet = Actor("smear", 320, 200, joint="middle", layer="floor", scale=0.3, alpha=0, shadow=False)
        self.mine, self.other = self.a_brush(), self.a_brush()
        self.thor = Actor("thor", 330, 306, face="north", layer="front", shadow=False)
        self.shine = Actor(None, 320, 120, shines=0, shadow=False)
        self.follow_me = Line([], "#fff1c0", 2)        # the light he pushes the brush along with
        self.tip, self.tip2 = (320, 170), (250, 390)
        for part in self.other:
            part.alpha = 0                             # he doesn't need his before the third panel
        self.panel, self.strokes = 0, []
        self.now = self.helps = None                   # the stroke he's painting, and the one the artist is painting
        self.grip = None                               # the key he's holding
        self.half = 0                                  # which half of the choir sways in this frame
        self.count = self.drips = self.tapped = self.bumped = 0
        self.shade = None                      # the umbrella, while it's up
        self.dry = self.pushes = self.drags = False
        self.track = self.pen = None
        self.gold = []                                 # his name, one dab after the other
        self.signed = None                             # and the same name up in the hallway
        self.lights = 0
        self.press_ = None                             # what a key does when it isn't about paint
        self.hummed = None                             # the last beat somebody in the choir hummed along

    def a_brush(self):
        """A pole with a brush on it. Only the hair has the color of the paint."""
        return [Actor("pole", 320, 400, joint="left", layer="front", shadow=False), Actor("brush_metal", 320, 400, layer="front", shadow=False),
                Actor("brush_hair", 320, 400, layer="front", shadow=False)]

    # ---- the story

    def play(self):
        self.tells()
        for n in range(4):
            yield from self.paints(n)
            yield from self.finished(n)
        yield from self.signs()
        yield from self.lights_on()

    def tells(self, text=None):
        """The line on top says what his hands have to do now."""
        if self.panel == 3 and self.track and LEAD + 15.2 < self.track.beat < LEAD + 29:
            text = "Press on every ring and throw the paint"
        elif self.grip:
            self.drags = self.grip == "mouse"
        self.call(text or (DRAGS if self.drags else TELLS)[self.panel], "%d of %d strokes" % (self.count, ALL))

    def demo(self):
        """Behind the start sign somebody hits every ring of the first panel."""
        def left():
            return [stroke for stroke in self.strokes if stroke.state == "waits"]

        while True:
            yield self.until(lambda: self.track and left(), 9)
            if not left() or self.panel:
                return
            stroke = left()[0]
            yield self.until(lambda: self.track and self.track.beat >= stroke.beat - 0.05, 9)
            if stroke.long:
                yield self.hold("space", stroke.long * 60 / SPEEDS[self.panel])
            else:
                yield self.tap("space")

    def paints(self, n):
        """One panel, from the first stroke to the last."""
        self.strokes = [Stroke(n, k) for k in range(len(PANELS[n]))]
        self.track = Track(self, SPEEDS[n])
        if n == 0:
            yield from self.first_stroke()
        elif n == 3:
            yield self.until(lambda: self.track.beat > LEAD + 15.2)
            self.tells()
        yield self.until(lambda: self.track.beat >= LEAD + 32)
        self.now = self.helps = None
        for stroke in self.strokes:
            stroke.tidies()
        self.leads(None, 0)
        self.track = None

    def first_stroke(self):
        """The ring closes and everything waits for him, so he can find out how it works."""
        first = self.strokes[0]
        yield self.until(lambda: first.state != "waits" or self.track.beat >= first.beat - 0.02)
        key = None
        while first.state in ("waits", "on"):
            if self.grip or first.state == "on" and first.done > WHOLE:
                self.track.go(SPEEDS[0])
                if key:
                    key.remove()
                    key = None
            elif not key:
                # nothing goes on without him
                self.track.go(0.01)
                self.tells("Now press, and hold it" if first.state == "waits" else "Hold it until the brush is at the end")
                key = Key("space", self.thor.x + 44, self.thor.y - 12)
                since = self.time
            elif self.time - since > 12:
                break
            yield
        if key:
            key.remove()
        if first.state in ("waits", "on"):
            first.state, first.good = "missed", False
            self.now = None
        self.track.go(SPEEDS[0])
        self.tells()

    def finished(self, n):
        """The whole painting comes over his strokes, a bit paler where he missed something, and then it shines."""
        mine = [stroke for stroke in self.strokes if not stroke.his]
        good = len([stroke for stroke in mine if stroke.good])
        done = Actor("p%d" % (n + 1), 0, 0, shadow=False, alpha=0)
        self.roof.attach(done, n * APART, -90)
        self.wet.alpha = 0
        for i in range(1, 7):
            done.alpha = i / 6 * 0.85
            yield
        done.flash()
        self.sound("win" if good > len(mine) * 0.6 else "right")
        for x, y in ((190, 70), (320, 120), (450, 70)):
            spray(self, x, y, mine[random.randint(0, len(mine) - 1)].color, 7, 90)
        self.burst("sparks", (320, 110), 16)
        for who in self.singers:
            who.hop(10 + random.randint(0, 8))
        self.host.hop(16)
        self.thor.hop(14)
        # the lamp goes over it once, from the left to the right
        for i in range(48):
            self.shine.x, self.shine.y, self.shine.shines = LEFT - 40 + i * 9.4, 110, 120
            self.lamp.shines = 225 + 90 * math.sin(i / 48 * 3.14)
            yield
        self.shine.shines = 0
        if n == 3:
            return
        self.panel = n + 1
        self.host.say(SAYS[n + 1], 3.4, big=True)
        self.tells()
        self.sound("slide")
        x = self.roof.x
        for i in range(1, 49):
            k = i / 48
            k = k * k * (3 - 2 * k)
            self.roof.x = x - APART * k
            yield
        self.roof.x = x - APART
        # nobody can see from here what was missing, so one picture is enough
        done.alpha = 1
        for stroke in self.strokes:
            if stroke.picture:
                stroke.picture.remove()
        yield 1

    # ---- painting

    def press(self, key):
        if key in ("space", "up", "down", "left", "right", "enter"):
            self.takes(key)

    def click(self, x, y, thing):
        self.takes("mouse")

    def takes(self, key):
        """He presses the brush against the ceiling."""
        if self.press_:
            return self.press_()
        if not self.track or self.pen:
            return
        beat, second = self.track.beat, 60 / SPEEDS[self.panel]
        self.grip = key
        now = self.now
        waiting = [s for s in self.strokes if s.state == "waits" and not s.his][:3]
        if now and now.long and beat < now.beat + now.long:
            # he only takes another arrow, or he's back again. close to the end it can be the next ring already
            early = waiting and (waiting[0].beat - beat) * second < WINDOW and now.done > 0.85
            if not early or key == now.arrow(1) or self.panel == 0:
                return
        for i, stroke in enumerate(waiting[:2]):
            off = abs(stroke.beat - beat) * second
            room = min(WINDOW, 0.45 * second * (waiting[i + 1].beat - stroke.beat)) if i + 1 < len(waiting) else WINDOW
            if off <= max(room, SHARP):
                return self.begins(stroke, off <= SHARP)
        if self.time - self.tapped > 0.14:
            # nothing there for him, so the paint drips and the next stroke gets a dry brush
            self.dry = True
            if [s for s in self.strokes if s.his and abs(s.beat - beat) * second < 0.2]:
                self.bumps()
            else:
                self.drips_down()

    def begins(self, stroke, good):
        stroke.state = "on"
        stroke.good, stroke.dry = good and not self.dry, self.dry
        self.dry = False
        self.tapped = self.time
        if self.now and self.now is not stroke:
            self.ends(self.now)
        self.now = stroke
        if stroke.long:
            return self.shows(stroke, 0)
        stroke.done = 1
        self.shows(stroke, stroke.steps - 1)
        if self.panel == 3 and stroke.beat > LEAD + 16:
            self.run(self.throws(stroke))
        self.ends(stroke)

    def throws(self, stroke):
        """On the last panel the paint flies from the brush to the ceiling."""
        picture, (x, y) = stroke.picture, stroke.spot(0)
        size = picture.alpha
        picture.alpha = 0
        for i in range(3):
            blob = Actor("drop_white", 330 + 14 * i - 14, 236, tint=stroke.color, layer="air", scale=2.4 - 0.5 * i, joint="middle", shadow=False)
            blob.toss(x + random.randint(-8, 8) * i, y + random.randint(-6, 6) * i, 0.11 + 0.03 * i, 10)
            self.after(0.12 + 0.03 * i, blob.remove)
        yield 0.11
        picture.alpha = size
        picture.pop(1.3)
        picture.flash()
        self.shake(3, 0.12)
        self.sound("splash" if stroke.beat % 1 else "plop")
        spray(self, x, y, stroke.color, 6, 46)

    def shows(self, stroke, step, alpha=None):
        """The paint is as far as the brush has got."""
        name = stroke.name + str(step)
        if alpha is None:
            alpha = 1 if stroke.good or stroke.his else 0.5 if stroke.dry else 0.8
        if not stroke.picture:
            stroke.picture = Actor(name, 0, 0, shadow=False, alpha=alpha)
            self.roof.attach(stroke.picture, self.panel * APART - 180 + stroke.x, stroke.y - 270)
        stroke.picture.picture = name
        stroke.picture.alpha = alpha

    def ends(self, stroke):
        """The stroke is over. It counts when more than half of it is painted, and in full when all of it is."""
        if stroke.state != "on":
            return
        stroke.state = "done"
        if self.now is stroke:
            self.now = None
        points = 0
        if stroke.done > 0.5 and not stroke.dry:
            points = SUNG[0] if stroke.good and stroke.done > WHOLE else SUNG[1]
        stroke.good = points == SUNG[0]
        self.score += points
        if points:
            self.count += 1
            if stroke.done > WHOLE:
                self.shows(stroke, stroke.steps - 1)
            x, y = stroke.spot(1)
            self.burst("sparks", (x, y), 6 if stroke.good else 2)
            if stroke.good:
                spray(self, x, y, stroke.color, 4 if stroke.long else 6, 34)
                self.lights_one()
            if stroke.long == 7:
                self.long_done(stroke)
            if not stroke.long:
                stroke.picture.pop(1.12)
        self.tells()

    def long_done(self, stroke):
        """The longest stroke of all, and the whole choir was up on its toes for it."""
        self.shake(4, 0.25)
        if stroke.good:
            self.sound("aww")
        for who in self.singers + [self.host, self.thor]:
            who.z = 0
            who.hop(22 if stroke.good else 8)

    def lights_one(self):
        """Every few good strokes one of the choir lights a lantern, so it gets warmer the better he paints."""
        self.lights += 1
        if self.lights % LANTERN == 0:
            dark = [light for light in self.lanterns if not light.burns]
            if dark:
                light = dark[len(dark) // 2]
                light.burns, light.tint, light.shines = True, None, 74
                light.pop(1.6)
                self.sound("switch")

    def drips_down(self):
        """A drop falls from the brush. After the third one the artist has had enough of it."""
        x, y = self.tip
        drop = Actor("drop_white", x, y, tint=self.color_now(), layer="air", shadow=False)
        on = self.host if abs(x - 262) < 60 else self.thor
        drop.toss(x, on.y - 58, 0.5, 4)
        self.sound("plop")
        self.after(0.5, self.lands_on, drop, on)

    def lands_on(self, drop, who):
        drop.remove()
        who.wiggle()
        self.drips += 1
        if self.drips % 3 == 0 and not self.shade:
            self.host.say("I brought an umbrella." if self.drips == 3 else "Umbrella!", 1.8)
            # it opens right behind their heads, so it's never in front of the tile or a ring
            self.shade = Actor("umbrella", 296, 296, z=-170, shadow=False)
            self.run(self.lifts(self.shade, -46))
            self.after(2.4, self.no_umbrella)

    def lifts(self, shade, high):
        for i in range(20):
            shade.z += (high - shade.z) * 0.22
            yield

    def no_umbrella(self):
        """It goes down again."""
        shade, self.shade = self.shade, None
        if shade:
            self.run(self.lifts(shade, -200))
            self.after(0.4, shade.remove)

    def bumps(self):
        """That was the artist's ring, and their brushes run into each other."""
        self.bumped += 1
        self.sound("stick")
        self.shake(3, 0.15)
        self.burst("sparks", self.tip2, 5)
        self.host.wiggle()
        self.thor.wiggle()
        if self.bumped % 3 == 1:
            self.host.say("That one's mine.", 1.2)

    def color_now(self):
        waiting = [s for s in self.strokes if s.state in ("on", "waits") and not s.his]
        return waiting[0].color if waiting else "#ffffff"

    def update(self, dt):
        self.sways(dt)
        if self.grip and self.grip != "mouse" and not self.held(self.grip):
            # with the arrows he goes from one to the next, so any of them is fine
            down = [key for key in ("space", "up", "down", "left", "right", "enter") if self.held(key)]
            self.grip = down[0] if down else None
        elif self.grip == "mouse" and not self.mouse_down:
            self.grip = None
        if self.pen:
            return self.signing(dt)
        if not self.track:
            return
        beat, second = self.track.beat, 60 / SPEEDS[self.panel]
        ahead = [s for s in self.strokes if s.state == "waits"]
        mine = [s for s in ahead if not s.his]
        # a ring that nobody pressed for is gone
        if mine and (beat - mine[0].beat) * second > min(WINDOW, 0.45 * second * (mine[1].beat - mine[0].beat) if len(mine) > 1 else WINDOW) + 0.02:
            missed = mine.pop(0)
            missed.state = "missed"
            self.dry = False
            self.tells()
        first = mine[0] if mine else None
        for stroke in self.strokes:
            if stroke.ring or stroke.key or stroke.way:
                self.rings(stroke, beat, second, first)
        for stroke in ahead[:5]:
            if not stroke.ring:
                self.rings(stroke, beat, second, first)
        now = self.now
        self.pushes = False
        if now and now.long:
            k = clamp((beat - now.beat) / now.long, 0, 1)
            self.pushes = self.right(now, k)
            if self.pushes:
                # the brush is behind for a moment when he was, and then it catches up
                now.done = min(k, now.done + dt / second / now.long * 2.6)
            self.shows(now, int(clamp(now.done, 0, 0.999) * now.steps))
            self.goes_to(*now.spot(now.done), 1)
            self.wets(now)
            self.leads(now, k)
            if now.long == 7:
                for i, who in enumerate(self.singers + [self.host, self.thor]):
                    who.z = 12 * now.done
            if k >= 1:
                self.ends(now)
        else:
            self.wet.alpha = max(0, self.wet.alpha - dt * 4)
            self.leads(None, 0)
            if mine:
                # on the way to where the next stroke starts, and a bit under it until it's time
                much = clamp(1 - (mine[0].beat - beat) / 1.6, 0, 1)
                x, y = mine[0].spot(0)
                self.goes_to(x, y + 26 * (1 - much), min(1, dt * (5 + 12 * much)))
        self.artist_paints(beat, second, dt, [s for s in ahead if s.his])
        self.hums(beat)

    def right(self, now, k):
        """Does he push the brush the way it has to go?"""
        if not self.grip:
            return False
        if self.panel == 0:
            return True
        if self.grip == "mouse":
            x, y = now.spot(k)
            return bool(self.mouse) and far(x, y, *self.mouse) < AWAY
        ax, ay = self.arrows
        if not ax and not ay:
            return False
        # the arrow of the next corner is fine a bit early
        for at in (now.done, min(1, now.done + 0.45 / now.long)):
            dx, dy = now.goes(at)
            if (ax * dx + ay * dy) / math.sqrt(ax * ax + ay * ay) > 0.45:
                return True
        return False

    def leads(self, now, k):
        """A small ring runs along the line, and that's where the brush has to be. The arrow next to it says which way."""
        if not now or self.panel == 0:
            if self.follow_me.points:
                self.follow_me.points = []
            return
        x, y = now.spot(k)
        self.follow_me.points = ring(x, y, 14)
        self.follow_me.color = "#fff1c0" if self.pushes else "#ff7a4d"
        self.shows_arrow(now, k)

    def shows_arrow(self, stroke, k):
        """The arrow key he needs, a bit ahead of the brush."""
        if self.grip == "mouse" and stroke.state == "on" or self.panel == 0 or not stroke.long:
            if stroke.key:
                stroke.key.remove()
                stroke.key = None
            return
        ahead = min(1, k + (0.35 / stroke.long if stroke.state == "on" else 0))
        which = stroke.arrow(ahead)
        if not stroke.key or stroke.key.which != which:
            if stroke.key:
                stroke.key.remove()
            stroke.key = Key(which, 0, 0, scale=1.5)
            stroke.key.which = which
            stroke.key.pop(1.4)
        x, y = stroke.spot(k)
        dx, dy = stroke.goes(ahead)
        stroke.key.x, stroke.key.y = clamp(x + 27 * dx, LEFT + 8, LEFT + 352), clamp(y + 27 * dy + 7, TOP + 16, TOP + 178)

    def wets(self, now):
        """The paint is thick and wet right under the brush."""
        x, y = now.spot(now.done)
        dx, dy = now.goes(now.done)
        self.wet.x, self.wet.y = x - dx * 8, y - dy * 8
        self.wet.angle = math.degrees(math.atan2(dy, dx)) + 180
        self.wet.tint, self.wet.alpha = now.color, 0.9 if self.pushes else 0.4

    def artist_paints(self, beat, second, dt, ahead):
        """The third panel is for two. He never misses."""
        now = self.helps
        if not now and ahead and beat >= ahead[0].beat:
            self.helps = now = ahead.pop(0)
            now.state = "on"
            if not now.long:
                now.done = 1
                self.shows(now, now.steps - 1)
                now.picture.pop(1.2)
                spray(self, *now.spot(0), now.color, 4, 24)
        if now:
            if now.long:
                now.done = clamp((beat - now.beat) / now.long, 0, 1)
                self.shows(now, int(min(now.done, 0.999) * now.steps))
            if now.done >= 1:
                now.state = "done"
                self.shows(now, now.steps - 1)
                self.helps = None
        where = None
        if now:
            where, k = now.spot(now.done), 1
        elif ahead:
            much = clamp(1 - (ahead[0].beat - beat) / 1.6, 0, 1)
            (x, y), k = ahead[0].spot(0), min(1, dt * (5 + 12 * much))
            where = x, y + 26 * (1 - much)
        elif self.tip2[1] < 380:
            where, k = (self.tip2[0], 400), min(1, dt * 3)
        if where:
            self.tip2 = self.tip2[0] + (where[0] - self.tip2[0]) * k, self.tip2[1] + (where[1] - self.tip2[1]) * k
            self.holds_up(self.other, self.tip2, HIS, (now or ahead and ahead[0] or self.strokes[0]).color)
            for part in self.other:
                part.alpha = 1 if self.tip2[1] < 330 else 0
            self.host.angle = (self.tip2[0] - 262) * 0.03

    def rings(self, stroke, beat, second, first):
        """A ring closes where the stroke starts, and a thin line shows where it goes. His are gold and the artist's are teal."""
        left = (stroke.beat - beat) * second
        if stroke.state != "waits" or left > 1.5:
            if stroke.state != "on":
                stroke.tidies()
            elif stroke.ring:
                stroke.ring.remove()
                stroke.way.remove()
                stroke.ring = stroke.way = None
            return
        x, y = stroke.spot(0)
        if not stroke.ring:
            stroke.ring = Line([], "#7fe0d8" if stroke.his else "#ffd36b", 2)
            dots = ring(x, y, 9) + [None]
            for i in range(int(stroke.whole / 11) + 1 if stroke.long else 0):
                a, b = stroke.spot(i * 11 / stroke.whole), stroke.spot((i * 11 + 4.5) / stroke.whole)
                dots += [a, b, None]
            stroke.way = Line(dots, "#7fe0d8" if stroke.his else "#f3e6d8", 1.3, alpha=0.4 if stroke.his else 0.75)
        near = left < SHARP
        if not stroke.his:
            stroke.ring.color = "#ffffff" if near else "#ffd36b"
            self.shows_arrow(stroke, 0)
        stroke.ring.wide = 5 if near else 3
        stroke.ring.alpha = 0.55 if stroke.his else 1 if stroke is first else 0.5
        stroke.ring.points = ring(x, y, 11 + 44 * clamp(left / 1.5, 0, 1))

    def hums(self, beat):
        """As long as his brush is on the ceiling and right, somebody in the choir hums along, and a note goes up."""
        painting = self.now and self.now.long
        last = [s for s in self.strokes if s.state == "done" and s.good and s.beat <= beat < s.beat + max(1, s.long + 0.9)]
        if (self.pushes if painting else last) and int(beat) != self.hummed:
            self.hummed = int(beat)
            who = self.singers[random.randint(0, len(self.singers) - 1)]
            self.run(self.floats(who.x, self.strokes[0].color if chance(0.3) else "#ffe9b0"))

    def floats(self, x, color):
        """One of those notes."""
        note = Actor(random.choice(("notes", "says-music")), x, 262, tint=color, layer="front", shadow=False)
        for i in range(60):
            note.y -= 1.1
            note.x += math.sin(i / 8) * 0.8
            note.alpha = 1 - i / 60
            yield
        note.remove()

    def goes_to(self, x, y, k):
        """The brush on its long pole."""
        self.tip = x, y = self.tip[0] + (x - self.tip[0]) * k, self.tip[1] + (y - self.tip[1]) * k
        self.holds_up(self.mine, self.tip, HAND, self.color_now())
        self.shine.x, self.shine.y, self.shine.shines = x, y, 60
        self.thor.angle = (x - 320) * 0.03

    def holds_up(self, brush, tip, hand, color):
        """Puts the pole and the brush where somebody's hands and the paint are."""
        (x, y), (pole, metal, hair) = tip, brush
        turn = math.degrees(math.atan2(hand[1] - y, hand[0] - x))
        pole.x, pole.y, pole.angle = x, y + 3, turn
        # the hair touches the ceiling, and the rest of the brush is on the way to his hand
        gone = far(x, y, *hand) or 1
        x, y = x + 11 * (hand[0] - x) / gone, y + 11 * (hand[1] - y) / gone
        for part in (metal, hair):
            part.x, part.y, part.angle = x, y + 16, turn + 45
        hair.tint = color

    def sways(self, dt):
        """The choir sways with the beat, and the lamp and the lanterns flicker."""
        beat = self.track.beat if self.track else self.time * 1.7
        # one half of them in this frame and the other half in the next one, or a slow laptop can't keep up
        self.half = 1 - self.half
        for i in range(self.half, len(self.singers), 2):
            lantern = self.lanterns[i]
            self.singers[i].angle = 4 * math.sin(beat * 1.571 + (0 if i < 4 else 0.4))
            lantern.angle = 10 * math.sin(beat * 1.571 + i * 0.7)
            if lantern.burns:
                lantern.shines = 72 + 5 * math.sin(self.time * 7 + i * 2)

    # ---- his name, and all the lights

    def signs(self):
        """Five seconds for his name in the dark corner, with thick gold paint."""
        self.call("Sign your painting in the corner", "hold and draw")
        self.pen = [LEFT + 208, TOP + 140]
        self.last = None
        self.left_ = 5.5
        yield self.until(lambda: self.left_ < 0)
        self.pen = self.grip = None
        self.call()
        # one light runs along the whole name
        self.sound("win")
        for i, dab in enumerate(self.gold):
            if dab:
                dab.flash()
                dab.grow(1.25, 0.08)
                self.after(0.1, dab.grow, 1, 0.2)
                if i % 9 == 0:
                    self.burst("sparks", (dab.x, dab.y - dab.z), 3)
                if i % 3 == 0:
                    yield
        self.burst("stars", (430, 160), 12)
        yield 0.9

    def signing(self, dt):
        self.left_ -= dt
        x, y = self.pen
        ax, ay = self.arrows
        down, inside = self.mouse_down, True
        left, top, right, bottom = CORNER
        if ax or ay:
            x, y, down = x + ax * 130 * dt, y + ay * 130 * dt, True
        elif self.mouse and (self.mouse_moved or down):
            x, y = self.mouse
            inside = left - 12 < x < right + 12 and top - 12 < y < bottom + 12
        x, y = clamp(x, left, right), clamp(y, top, bottom)
        self.pen = [x, y]
        self.goes_to(x, y, 1)
        self.mine[2].tint = "#ffcf4d"
        if not down or not inside:
            self.last = None
            if self.gold and self.gold[-1]:
                self.gold.append(None)
            return
        if not self.last:
            self.last = x, y
        while len(self.gold) < 130:
            # one dab every few steps, light on one side and dark on the other, just like thick paint is
            much = far(*self.last, x, y)
            if much < 7:
                break
            dx, dy = (x - self.last[0]) / much, (y - self.last[1]) / much
            px, py = self.last[0] + 3.5 * dx, self.last[1] + 3.5 * dy
            turn = math.degrees(math.atan2(dy, dx))
            if abs(turn) > 90:
                turn += 180
            dab = Actor("gold_%d" % (len(self.gold) % 3), px, 330, z=325 - py, angle=turn, joint="middle", layer="floor", shadow=False)
            dab.spot = px, py
            self.gold.append(dab)
            self.last = self.last[0] + 7 * dx, self.last[1] + 7 * dy
            if len(self.gold) % 12 == 1:
                self.sound("squeak")

    def lights_on(self):
        """The lamp goes out, and then he switches on one row of lights after the other."""
        self.sound("switch")
        for i in range(24):
            self.darkness = 0.72 + 0.28 * (i + 1) / 24
            self.lamp.shines = 250 * (1 - (i + 1) / 24)
            yield
        name = [dab and dab.spot for dab in self.gold]
        for thing in [self.shine, self.lamp, self.roof, self.wet, self.follow_me] + self.mine + self.other + self.singers + self.lanterns + [dab for dab in self.gold if dab]:
            thing.remove()
        self.no_umbrella()
        self.singers, self.lanterns = [], []
        Actor("hall_end", 320, 342, layer="floor", shadow=False)
        # his name is on the last panel, very small now
        if name:
            dots = [self.small(dot) if dot else None for dot in name]
            Line([dot and (dot[0], dot[1] + 1) for dot in dots], "#4a2410", 3)
            self.signed = Line(dots, "#ffd95c", 2)
        self.thor.x, self.thor.y = 348, 296
        self.host.x, self.host.y = 290, 294
        self.thor.angle = self.host.angle = 0
        self.host.face = self.thor.face = "north"
        # everybody makes room for the two of them
        self.people = [crowd("hall", x=x, wide=250, colors="panthers", mix=n) for n, x in enumerate((112, 528))]
        self.darkness = 0.95
        yield 0.5
        self.lit = 0
        self.press_ = self.switches
        self.call("Hit the lights!", "press Space")
        key = Key("space", self.thor.x + 44, self.thor.y - 12)
        for n in range(len(ROWS)):
            yield self.until(lambda: self.lit > n, 2)
            self.lit = max(self.lit, n + 1)
            for x, y, far in ROWS[n]:
                Actor(None, x, y, shines=far, shadow=False)
            self.sound("breaker")
            self.shake(2, 0.12)
            self.darkness = (0.92, 0.88, 0.82, 0.6, 0.3)[n]
            for half in self.people:
                self.cheer(half, 0.7)
            yield 0.22
        self.press_ = None
        key.remove()
        self.call()
        self.darkness = 0.1
        self.burst("confetti", (320, 90), 30)
        self.cheer(None, 3)
        for half in self.people:
            self.cheer(half, 3)
        self.thor.face = self.host.face = "south"
        self.host.say("Look up. The whole ceiling is painted.", 3, big=True)
        if self.signed:
            # his name lights up for a moment, so he finds it
            x, y = [dot for dot in self.signed.points if dot][-1]
            self.signed.color = "#ffffff"
            self.burst("sparks", (x, y), 10)
            yield 0.35
            self.signed.color = "#ffd95c"
        yield 3.4
        self.finish("Your tile", "%d of %d strokes were right." % (self.count, ALL), "Your four tiles are on the ceiling now.")

    def switches(self):
        self.lit += 1

    def small(self, dot):
        """A spot on the big panel, where it is on the last panel in the hallway."""
        u, v = (dot[0] - LEFT) / 360, (dot[1] - TOP) / 180
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = QUAD
        x, y = ax + (bx - ax) * u, ay + (by - ay) * u
        z, w = dx + (cx - dx) * u, dy + (cy - dy) * u
        return x + (z - x) * v, y + (w - y) * v
