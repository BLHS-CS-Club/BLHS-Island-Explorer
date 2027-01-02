"""Year 1. All the lights are off except for one big lamp that swings, and they come at him out of the dark."""
import math
import random

from minigame import Actor, KeyPlate, Words, clamp, pictures

from feet import FEET, LINE, LOW, Feet
from mat import Mat

pictures("front_row.png", 720, 58, "heads_1 heads_2", whole=True)
LONG = 318                                             # how far the lamp hangs over the floor
WARM, DARK = (255, 255, 255), (62, 78, 126)            # what the light does to somebody, and the dark
# from this second on: a new one every so many seconds, how often they come low, how often two come at once, how often they only pretend,
# and how long somebody who's low waits before the dive
WAVES = ((0, 2.3, 0.35, 0, 0, 0.9), (18, 2.0, 0.5, 0.25, 0, 0.8), (38, 1.7, 0.5, 0.4, 0.25, 0.6), (54, 1.45, 0.5, 0.45, 0.3, 0.5))



def between(a, b, k):
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * k) for x, y in zip(a, b))


# what she yells and does while somebody gets pinned, and how many seconds after it started. At two seconds it's a pin
COUNT = ((0.3, "hand"), (0.6, "ONE"), (1.0, "hand"), (1.3, "TWO"))
NUMBER = LINE - 46                                     # right over her when she lies there, because the words come up over him
SHADES = [between(DARK, WARM, i / 8) for i in range(9)]
CROWD = [[between(low, WARM, i / 4) for i in range(5)] for low in ((92, 104, 142), (150, 162, 196))]


class Lamp:
    """It hangs on a long chain and really swings. x is where its light is on the floor."""

    def __init__(self, game):
        self.game, self.x, self.angle, self.turn, self.wide, self.to, self.beat, self.on = game, 320, 0, 0.0, 9, 9, 3.2, 1
        self.cone = Actor("lamp", 320, -60, joint="top", shadow=False)
        self.pool = Actor("pool", 320, LINE + 26, layer="floor", joint="bottom", shadow=False)

    def push(self, much=1.2, most=14):
        """Every slam makes it swing a little more."""
        self.to = max(self.to, min(most, self.to + much))

    def update(self, dt):
        was, self.turn = self.turn, self.turn + dt / self.beat * 2 * math.pi
        self.wide += (self.to - self.wide) * min(1, dt * 0.9)
        self.angle = self.wide * math.sin(self.turn)
        self.x = 320 + LONG * math.tan(math.radians(self.angle))
        self.cone.angle, self.pool.x = -self.angle, self.x
        self.cone.alpha = self.pool.alpha = self.on
        # it creaks every time it turns round
        if self.wide > 20 and int(was / math.pi + 0.5) != int(self.turn / math.pi + 0.5):
            self.game.sound("creak")

    def light(self, x):
        """How bright it is there, from 0 to 1."""
        return self.on * clamp((205 - abs(x - self.x)) / 95, 0, 1)


class Night(Feet):
    """The same as on every mat, only that you can't see much."""
    fades = True
    calm = False                                       # nobody dives at him while he holds somebody down

    def __init__(self, game):
        Feet.__init__(self, game)
        # how many times in a row he got it right with each key, and the key over his head
        self.sure, self.empty = {"up": 0, "space": 0}, 0
        self.tip = KeyPlate("space", "Dive", game.thor)
        self.tip.show()

    def next_key(self):
        """The key that helps him next, what it does, and if it's time for it already."""
        if self.act in ("down", "over"):
            return None, "", False
        free = self.act in ("", "pin")
        for one in sorted(self.coming(), key=lambda o: abs(o.spot - self.x)):
            far = abs(one.spot - self.x)
            if one.act == "sink" and not one.fakes and far < 240 or one.act == "dive" and (self.x - one.spot) * one.way > 0:
                return "up", "Jump", free
            if one.act == "walk" and far < 262 and self.act != "pin":
                if one.low:
                    return "up", "Jump", False
                return "space", "Dive", free and 40 < far < 165
        if self.act == "pin" or self.act == "dive" and self.hit and self.holds_on():
            return "space", "Hold", True
        if self.under() or [o for o in self.ones if o.act == "fly" and abs(o.spot - self.x) < 80 and not o.slips]:
            return "space", "Hold to pin", free
        return None, "", False

    def hints(self):
        """Once he knows it the key only comes back when something went wrong."""
        key, word, now = self.next_key()
        if key and not self.safe and not self.game.last:
            often = self.sure[key] if word in ("Jump", "Dive") else self.pins
            if often > 5 or often > 2 and not now:
                key = None
        if key and self.game.pointing:
            key = "click"
        self.tip.show(key, word, now)

    def jump(self):
        """When somebody is down low in front of him they go right then, so he comes down on them."""
        was = self.act
        Feet.jump(self)
        if self.act == "jump" and was != "jump":
            if not [o for o in self.coming() if (o.low or o.act in ("dive", "flat")) and abs(o.spot - self.x) < 300]:
                self.nobody()
            for one in self.ones:
                if one.act == "sink" and not one.fakes:
                    one.clock = min(one.clock, clamp(0.54 - abs(one.spot - self.x) / 512, 0.05, 0.3))

    def closest(self):
        """Where the next one stands who he can dive at, -1 or 1, and 0 when nobody does."""
        there = [o for o in self.ones if o.act == "walk" and abs(o.spot - self.x) < 165]
        return 0 if not there else 1 if min(there, key=lambda o: abs(o.spot - self.x)).spot > self.x else -1

    def space(self):
        """He never dives away from somebody who stands there, unless he holds the arrow."""
        if not self.game.arrows[0] and self.act in ("", "pin") and not self.next_to(self.way, 165):
            self.way = self.closest() or self.way
        Feet.space(self)

    def nobody(self):
        """One wrong key costs nothing, but a whole row of them does."""
        game = self.game
        game.streak = 0
        self.empty += 1
        if self.empty > 4 and not self.safe:
            lost = min(game.score, 15)
            game.bad(None, None, lost)
            game.tells_points("Nobody there -%d" % lost, self.x, "#ff9a8a")

    def keeps_off(self, to):
        if self.calm and self.act == "pin":
            return 200
        return Feet.keeps_off(self, to)

    def wins(self, one, how):
        game = self.game
        many = {"takedown": 20, "sprawl": 25, "two": 50}[how]
        word = {"takedown": "Takedown", "sprawl": "Sprawl", "two": "Two at once"}[how]
        self.sure["up" if how == "sprawl" else "space"] += 1
        self.empty = max(0, self.empty - 2)
        game.scores(one.spot, many, word)
        if game.last and one is game.last.him:
            game.last.times += 1
        game.slam(one, 5 if how != "two" else 7)
        game.lifts("green")
        game.lamp.push()
        game.faster()

    def loses(self, one, how):
        game = self.game
        self.sure = {"up": 0, "space": 0}
        game.bad()
        game.easier(0.05)
        game.lifts("red")
        game.quiet()

    def missed(self):
        self.sure["space"] = 0
        self.nobody()

    def began_pin(self, one):
        game = self.game
        game.him_y, self.said = LINE, 0
        self.flat = game.run(game.flop(one.spot, game.at_his_head(one)))

    def update(self, dt):
        """The numbers come from the same clock as the pin, so there are always two of them."""
        Feet.update(self, dt)
        self.hints()
        if self.act == "pin" and self.said < len(COUNT) and 2.0 - self.clock > COUNT[self.said][0]:
            what = COUNT[self.said][1]
            self.said += 1
            if what == "hand":
                self.game.ref.shows = "ref-hand"
            else:
                self.game.yells(what)

    def ended_pin(self):
        self.game.cancel(self.flat)
        self.game.number.text = ""

    def pinned(self, one, them):
        game = self.game
        game.number.text = ""
        game.scores(one.spot, 60, "Pin")
        game.pins += 1
        game.whistle()
        game.slam(one, 7)
        game.lamp.push(2)
        game.stands_up()
        game.easier(-0.04)
        game.faster()


class LightsOut(Mat):
    title = "Lights Out"
    how = "You're in the middle of the mat. Dive at whoever stands, jump over whoever dives, and hold them down for two seconds."
    controls = [("left right", "run"), ("space", "dive, and hold it to pin"), ("up", "jump over them"), ("mouse", "he runs to it, click next to him to dive, over him to jump")]
    arrows_by = "mouse"
    scene = "hall"
    goals = (700, 2000, 3600)
    sounds_like = "gym"
    moves = []
    night_over, dawn = False, 0
    pointing = False                                     # he plays with the mouse

    def start(self):
        self.furnish()
        self.spot.remove()
        self.lamp.remove()
        self.lit = Actor("hall_lit", 320, -42, layer="floor", joint="top", alpha=0, shadow=False)
        self.rows = [Actor(("stands_back", "stands")[i], 320, 226 + 17 * i, layer="floor", joint="bottom", shadow=False) for i in range(2)]
        self.ring = Actor("big_mat", 320, 308, layer="floor", joint="bottom", shadow=False)
        self.lamp = Lamp(self)
        self.fans = [Actor("heads_%d" % i, 320, 316 + i, layer="air", joint="bottom", shadow=False) for i in (1, 2)]
        self.number = Words("", 320, NUMBER, 3, "#ffe08a")
        self.paid, self.paid_at = Words("", 320, LINE - 122, 2, "#ffe08a", plate=True, alpha=0), -9
        # the first one comes from the left, so she starts on the right
        self.ref.x, self.ref.y, self.ref.face, self.goes_to, self.looks = 424, LINE - 24, "west", 424, 0
        self.in_dark = self.told = False
        self.fight = self.now = Night(self)
        self.thor.x, self.thor.y = 320, LINE
        self.darks = [Actor("thor-stands", -99, LINE + 2, layer="floor", joint="bottom", alpha=0, shadow=False, tint="#070b18") for i in range(6)]
        self.bright, self.last, self.order, self.began = 0.0, None, [], 0
        # how many times a minute they stomp, and how many times they have
        self.stomps, self.beat = 0, 0.0

    def scores(self, x, points, word):
        """He reads what it was and how many points he got for it."""
        self.tells_points("%s +%d" % (word, self.good(None, points)), x)
        self.burst("stars", (x, LINE - 60))

    def tells_points(self, text, x, color="#ffe08a"):
        """It goes up higher than the key over his head, so the two never cover each other."""
        paid = self.paid
        paid.text, paid.color, paid.x, paid.y, paid.alpha, self.paid_at = text, color, clamp(x, 90, 550), LINE - 122, 1, self.time
        paid.pop(1.3)

    # ---- light, dark and noise

    def slam(self, who, much=5):
        """Somebody comes down on the mat, and for a moment all the lights are on."""
        self.sound("mat")
        who.thump(much)
        self.freeze(0.06)
        self.bright = 1.0
        for row in self.rows + self.fans:
            row.hop(9, 0.3)

    def jumps(self, high=8):
        """Everybody in the stands and in front."""
        for row in self.rows + self.fans:
            row.hop(high, 0.3)

    def faster(self):
        """The whole gym stomps, and faster with every one in a row. After every third you hear their feet on the benches."""
        if self.stomps:
            self.stomps = min(150, 92 + 6 * self.streak)
            if self.streak and self.streak % 3 == 0:
                self.sound("stomping")

    def quiet(self):
        """Ohhh."""
        self.sound("groan")
        if self.stomps:
            self.stomps = 92

    def shade(self, one, x, tape=None):
        """Somebody is as bright as the light is where they stand."""
        light = max(self.lamp.light(x), self.bright * 0.8)
        one.tint = SHADES[int(light * 8 + 0.5)]
        if tape:
            tape.alpha = (0.25 + 0.75 * (1 - light)) if getattr(tape, "lights", False) else 0

    def update(self, dt):
        Mat.update(self, dt)
        self.lamp.update(dt)
        self.bright = max(0, self.bright - dt * 5.5)
        if self.night_over:
            self.dawn = min(1, self.dawn + dt * 0.9)
            self.bright = max(self.bright, self.dawn)
        self.lit.alpha = min(1, self.bright * 1.2)
        # the points stay for a second and go up slowly
        gone = self.time - self.paid_at
        self.paid.y, self.paid.alpha = LINE - 122 - 10 * min(1.5, gone), clamp(3.5 - 2.5 * gone, 0, 1)
        fight, thor = self.fight, self.thor
        for one in fight.ones:
            self.shade(one, one.x if one.act == "fly" else one.spot, one.tape)
        if self.last and self.last.him not in fight.ones and not self.last.him.gone:
            self.shade(self.last.him, self.last.him.x)
        self.shade(thor, thor.x, fight.tape)
        self.paws.tint = thor.tint
        self.shade(self.ref, self.ref.x)
        # they bob up and down with the stomping
        self.beat += dt * self.stomps / 60
        beat = self.beat if self.stomps else self.time * 1.2
        for i, row in enumerate(self.rows):
            row.tint = CROWD[i][int(self.bright * 4 + 0.5)]
            row.z = 2.5 * abs(math.sin(beat * math.pi / 2 + i * 0.8))
        for i, row in enumerate(self.fans):
            row.z = 2 * abs(math.sin(beat * math.pi / 2 + 1.2 + i * 1.3))
        self.long_shadows()
        self.she_goes_along(dt)

    def long_shadows(self):
        """Everybody's picture once more on the floor, away from the lamp."""
        them = [self.thor, self.ref] + self.fight.ones
        for i, dark in enumerate(self.darks):
            one = them[i] if i < len(them) else None
            light = self.lamp.light(one.x) if one else 0
            if not one or light <= 0 or one.gone or one.joint != "bottom":
                dark.alpha = 0
                continue
            dark.picture, dark.face, dark.flip = one.picture, one.face, not one.flip
            dark.x, dark.y, dark.alpha = one.x, one.y + 1 + one.z * 0.5, 0.5 * light
            dark.angle = 180 - clamp((one.x - self.lamp.x) * 0.42, -62, 62) - one.angle

    # ---- the referee

    def she_goes_along(self, dt):
        """The referee stays close to them. When somebody comes past her she steps back into the dark, and she comes out again where nobody is, so nobody is ever right in front of her or behind her."""
        ref, fight = self.ref, self.fight
        if ref._trip or ref.shows in ("ref-lies", "ref-hand", "ref-slap") or fight.act in ("pin", "over"):
            self.in_dark, ref.alpha = False, min(1, ref.alpha + 8 * dt)
            return
        them = self.standing()
        if min(abs(x - ref.x) for x in them) < 82:
            self.in_dark = True
        if self.in_dark:
            ref.alpha = max(0, ref.alpha - 10 * dt)
            free = [x for x in range(50, 591, 10) if min(abs(x - s) for s in them) > 104]
            if not ref.alpha and free:
                ref.x, ref.y, ref.shows, self.in_dark = min(free, key=lambda x: abs(x - fight.x)), LINE - 28, None, False
                self.goes_to, self.looks = ref.x, self.time + 0.5
            return
        ref.alpha = min(1, ref.alpha + 5 * dt)
        if ref.shows:
            return
        if self.time > self.looks:
            self.looks = self.time + 0.12
            self.goes_to = self.best_place()
        far = self.goes_to - ref.x
        if abs(far) > 6:
            ref.x += clamp(far, -150 * dt, 150 * dt)
            ref.y, ref.face = LINE - 28, "east" if far > 0 else "west"
        else:
            ref.face = "east" if fight.x > ref.x else "west"

    def standing(self):
        """Where everybody is who isn't lying there."""
        return [self.fight.x] + [o.spot for o in self.fight.ones if o.act not in ("down", "pinned") and o.alpha > 0.2]

    def best_place(self):
        """A step or two beside Thor, as long as nobody is on the way there."""
        here, his = self.ref.x, self.fight.x
        them = [x for x in self.standing() if x != his]
        side = 1 if here > his else -1
        spots = [his + far * side for far in (96, 110, 140, 170, 200)]
        free = [x for x in spots if 46 < x < 594 and not [s for s in them if min(here, x) - 90 < s < max(here, x) + 90]]
        return min(free, key=lambda x: abs(x - here)) if free else here

    def at_his_head(self, one):
        """The side where she has more room. She comes sliding in out of the dark, so it doesn't matter where she was."""
        them = [o.spot for o in self.fight.ones if o is not one and o.act not in ("down", "pinned", "off")]
        now = 1 if self.ref.x > one.spot else -1
        def room(side):
            to = self.her_place(one.spot, side)
            return min([abs(x - to) for x in them if (x - one.spot) * side > 0] + [200]) + 10 * (side == now) - 900 * (not 70 < to < 570)
        return max((1, -1), key=room)

    def her_place(self, x, side):
        """Where she lies, and that's past anybody else who lies there."""
        to = x + 82 * side
        for o in sorted(self.fight.ones, key=lambda o: abs(o.spot - x)):
            if o.act in ("down", "pinned") and (o.spot - x) * side > 20 and abs(o.spot - to) < 72:
                to = o.spot + 72 * side
        return to

    def flop(self, x, side):
        """She throws herself on her belly next to them, and that never takes longer than a quarter of a second."""
        ref, to = self.ref, self.her_place(x, side)
        ref.stop()
        ref.angle, ref.z, ref.does, self.in_dark = 0, 0, None, False
        ref.shows, ref.face = "ref-lies", "west" if side > 0 else "east"
        if ref.alpha < 0.9 or not to < ref.x < to + 120 and side > 0 or not to - 120 < ref.x < to and side < 0:
            # out of the dark, from the outside
            ref.x, ref.alpha = to + 74 * side, 0.2
        ref.y = self.him_y + 5
        self.sound("whoosh")
        yield ref.toss(to, self.him_y + 5, 0.2, 18)
        self.sound("slide")
        ref.thump(2)

    def yells(self, word):
        """ONE or TWO, big and right over her, with her hand on the mat."""
        self.number.x, self.number.y, self.number.text = clamp(self.ref.x, 40, 600), NUMBER, word
        self.number.pop(1.5)
        self.slap(word == "TWO")
        self.jumps(5)

    # ---- the round

    def play(self):
        """A first one of each kind in slow motion, then more and more of them, and then there's one left."""
        fight = self.fight
        self.lamp.on, self.clock = 0, None
        yield 0.5
        self.whistle(0.5)
        yield 0.5
        self.sound("clonk")
        self.lamp.on = 1
        self.bright = 1
        yield from self.first()
        self.clock, self.began = 66, self.time
        self.stomps = 92
        self.ease = 1 + 0.15 * self.lost_rounds
        self.wants("Take them down and pin them!", lambda: "%d down, %d pinned" % (fight.downs, self.pins))
        yield from self.waves()
        yield from self.one_left()

    def next_one(self):
        """Not the same one twice in a row."""
        if not self.order:
            self.order = [FEET[i] for i in range(6)]
            for i in range(5, 0, -1):
                j = random.randint(0, i)
                self.order[i], self.order[j] = self.order[j], self.order[i]
        return self.order.pop()

    def first(self):
        """The first one stands, the second one is low, and nobody can beat him yet."""
        fight = self.fight
        fight.safe = True
        self.call("Dive at the legs!", "Press Space when he's close, and don't let go.")
        one = fight.add("red-short", -1)
        yield from self.teach(one, "space", lambda: one.act == "walk" and 40 < abs(one.spot - fight.x) < 128)
        yield 1.1
        # somebody who never let go of Space is pinning him already, and nobody bothers him the first time
        yield self.until(lambda: fight.act != "pin", 2.2)
        self.call("Now jump over her!", "Click when she dives." if self.pointing else "Press the up arrow when she dives.")
        two = fight.add("red-red-braids", 1 if fight.x < 360 else -1, low=True)
        yield from self.teach(two, "up", lambda: two.act == "sink" and two.clock < 0.14 or two.act == "dive" and abs(two.spot - fight.x) > 90)
        if two.act == "down" and not fight.pins:
            # he hasn't tried it on the first one yet
            self.call("Hold the button to pin her!" if self.pointing else "Hold Space to pin her!", "Both shoulders down for two seconds.")
            two.clock = 9
            yield self.until(lambda: fight.pins or two.gone or two.act == "off", 7)
            two.clock = min(two.clock, 0.4)
        fight.safe = False
        self.call()

    def teach(self, one, key, close):
        """Everything gets slow in the right moment, with the key over his head. After three seconds it happens by itself, and when it goes wrong they just come again."""
        fight, slow, near, till = self.fight, 0, 0, self.time + 24
        while (one.again or one.act not in ("down", "pinned", "script", "off")) and self.time < till:
            now = not fight.act and close()
            fight.rate = 0.12 if now else 1
            slow, near = slow + self.dt * now, near + self.dt * bool(close())
            if now and slow > 3 or near > 7 or self.time > till - 15 and close() and fight.act != "jump":
                fight.act, fight.z, fight.way, near = "", 0, 1 if one.spot > fight.x else -1, 0
                fight.press(key)
            # whoever runs away gets followed a little faster
            fight.walk = 95 if abs(one.spot - fight.x) < 200 else 150
            yield
        fight.rate, fight.walk = 1, 95

    def waves(self):
        """One after the other, then two at once, then somebody who only pretends."""
        fight = self.fight
        while self.clock and self.clock > 2.5:
            now = self.time - self.began
            wait, low, two, fakes, sinks = [w for w in WAVES if w[0] <= now][-1][1:]
            if self.lost_rounds:
                two, fakes = two / 2, 0
            fight.calm = now < 38 or self.lost_rounds > 0
            fight.walk = 95 if now < 24 or self.lost_rounds else 112
            many = len(fight.coming())
            # nobody comes out of the dark right next to him
            side = -1 if fight.x > 450 else 1 if fight.x < 190 else random.choice((-1, 1))
            if many < 2:
                one = fight.add(self.next_one(), side, low=random.random() < low, fakes=random.random() < fakes)
                one.sinks = sinks
                if not many and random.random() < two:
                    other = fight.add(self.next_one(), -side, low=not one.low)
                    one.fakes, one.pair, other.pair, other.sinks = False, True, True, sinks
            if now > 20 and not self.told:
                self.told = True
                self.tell("Throw one into the other!", "Dive when somebody else is right behind you.", 4)
            if now > 38 and self.lamp.to < 30:
                # that was the chain
                self.lamp.to = 30
                self.sound("clonk")
                self.tell("Some of them only pretend to dive!", "When they stand up again, dive at their legs.", 4)
            yield wait * random.uniform(0.85, 1.15) * max(1, self.ease)
            yield self.until(lambda: fight.act != "down", 2)

    def one_left(self):
        """The stomping stops, it's quiet except for the lamp, and nobody comes any more. Then there's one who took his tape off, and you only see him when the lamp goes by."""
        fight, lamp = self.fight, self.lamp
        self.clock = None
        self.wants()
        for one in fight.ones[:]:
            if one.act in ("walk", "sink", "flat", "back"):
                one.act, one.side = "off", 1 if one.spot > 320 else -1
        yield self.until(lambda: fight.act != "pin" and not [o for o in fight.ones if o.act in ("fly", "down", "script")], 3)
        self.stomps = 0
        lamp.beat, lamp.to = 4, 31
        yield 0.9
        self.rows[1].say("There's one left.", 2.2)
        self.last = fight.last = Last(self, "red-short")
        yield 1.2
        fight.walk = 85
        self.wants("Wait. He comes in the light.", lambda: "%d of 3 times down" % self.last.times)
        yield from self.last.round()
        self.wants()
        him = self.last.him
        if him.act != "down":
            self.lights_on()
            self.whistle(0.5)
            yield 2
            return self.finish("The lights are back on", "You took %d of them down." % fight.downs)
        yield from self.last_pin(him)
        self.lights_on()
        self.good_sports()
        yield from self.hand_up(138, him)
        yield 0.7
        self.finish("The lights are back on", "You took %d of them down and pinned %d." % (fight.downs, self.pins))

    def last_pin(self, him):
        """She can only count what she sees, so the lamp is her clock."""
        fight = self.fight
        self.call("Hold his shoulders down!", "Move the mouse to where the arrow points." if self.pointing else "Let go of Space, and hold the arrow you see.")
        self.now = pin = LampPin(self, him)
        yield self.until(lambda: pin.over, 24)
        # TWO stays there for a moment before the whistle
        yield 0.5
        self.call()
        self.number.text = ""
        self.whistle(0.6)
        self.scores(him.x, 100, "Pin")
        self.pins += 1
        self.slam(him, 8)
        self.now = None
        fight.act = "over"
        yield 0.4
        self.stands_up()
        self.let_go()
        him.act = "script"
        # he lets go and hops to the side
        fight.clock, fight.x = 99, clamp(him.x + 80, 50, 590)
        self.thor.toss(fight.x, LINE, 0.25, 30)
        yield 0.3

    def good_sports(self):
        """Some of them come back and cheer for him, on the right, because the card covers the middle."""
        for i, (who, x) in enumerate((("red-curls", 444), ("red-scarf", 506), ("red-messy2", 568))):
            one = self.wrestler(who, 700 + 34 * i, LINE - 4 + 6 * (i % 2), "west")
            one.glide(x, one.y, 1.5)
            self.every(0.5 + 0.13 * i, one.hop, 9)

    def lights_on(self):
        """Row by row, and the place is full."""
        self.night_over = True
        self.lamp.to = 4
        self.sound("clonk")
        self.cheer([])                                 # jumps() makes them jump, so this is only what you hear
        self.jumps(12)

    def demo(self):
        """Behind the start card somebody plays it who knows how. He keeps Space down from the dive until it's a pin."""
        while self.time < 15:
            key = self.now and self.now.right()
            if key == "space":
                yield self.hold(key, 2.9)
            elif key:
                yield self.tap(key)
                yield 0.4
            else:
                yield 0.1

    def time_up(self):
        """play() is what ends it."""
        self.clock = None

    def press(self, key):
        self.pointing = False
        if self.now is self.fight:
            self.fight.press(key)

    def click(self, x, y, thing):
        self.pointing = True
        if self.now is self.fight:
            self.fight.click(x, y)


class Last:
    """He took his tape off. He only moves while nobody can see him, and he comes when the light is on him."""

    def __init__(self, game, who):
        self.game, self.times = game, 0
        self.him = game.fight.add(who, 1, taped=False)
        self.him.act, self.him.slips, self.him.spot = "hides", True, 900

    def sees(self):
        return self.game.lamp.light(self.him.spot) > 0.55

    def round(self):
        """He has to go down three times. Somebody who has trouble gets to the pin a little earlier, but only when he lies there."""
        game, him, fight = self.game, self.him, self.game.fight
        for i in range(7):
            if self.times > 2 or i > 3 and (him.act == "down" or not self.times):
                return
            side = -1 if fight.x > 330 else 1 if fight.x < 310 else random.choice((-1, 1))
            low = (False, True)[i] if i < 2 else random.random() < 0.5
            # from here he flies as far as Thor's feet and not past them, so whoever jumps in time comes down right on him
            for far in ((255,) if not i else ()) + (LOW - 4 if low else 165,):
                # he goes there in the dark
                yield game.until(lambda: game.lamp.light(him.spot) < 0.1 and him.act not in ("fly", "script"), 4)
                him.act, him.low, him.way = "hides", low, -side
                him.spot = clamp(fight.x + far * side, 60, 580)
                yield 0.1
                yield game.until(self.sees, 4.2)
                if far == 255:
                    game.sound("gasp")
                    yield game.until(lambda: not self.sees(), 2)
            # now he comes
            was = fight.downs, fight.lost
            game.wanted = "He dives! Jump over him." if low else "Dive at his legs!"
            him.act, him.clock = ("sink", 0.8 * max(1, game.ease) * (1.4 if game.by_mouse else 1)) if low else ("walk", 0)
            # he's flat on the mat a moment before Thor comes down on him, so nobody says it's over while Thor is in the air
            yield game.until(lambda: (fight.downs, fight.lost) != was or him.act in ("flat", "off") and fight.act not in ("jump", "dive"), 4)
            yield 0.5
            game.wanted = "Wait. He comes in the light."
            if self.times < 3:
                yield game.until(lambda: him.act not in ("fly", "script") and fight.act != "down", 1.5)


class LampPin:
    """The light goes by and she counts. In the dark one of his shoulders comes up, and the arrow on that side holds it down."""

    def __init__(self, game, him):
        self.game, self.him, self.over, self.count, self.tip, self.up, self.held = game, him, False, 0, 0, 0, 0
        # the lamp only goes by twice in the middle, so they slide there first
        self.x, self.to, self.was, self.way, self.gone = him.spot, clamp(him.spot, 210, 430), 0, -him.way, 0
        self.from_x, self.seen, self.bright, self.tries, self.tired = game.fight.x, False, 0, 0, 0
        game.fight.stop_moves()
        him.act, him.y, game.him_y = "pinned", LINE, LINE
        him.lie(self.x, self.way)
        game.fight.act = "over"
        game.fight.tip.show()
        game.fight.tape.lights = False
        game.thor.joint = "bottom"
        # on the left, because that's where Thor's arm goes up afterwards
        game.run(game.flop(self.to, -1))
        self.lay()

    def lay(self):
        him, high = self.him, 30 * abs(math.sin(math.radians(self.tip)))
        shake = 1.3 * math.sin(self.gone * 40) if self.up else 0
        him.x, him.z, him.angle = self.x + shake, high - 6, -self.tip
        thor, k = self.game.thor, self.gone / 0.2
        if k < 1:
            # one big jump onto him, from wherever he is
            thor.picture, thor.flip, thor.y = "thor-in-0", False, LINE - 9
            thor.x, thor.z, thor.angle = self.from_x + (self.x - self.from_x) * k, 30 * math.sin(math.pi * k), 0
            return
        thor.picture, thor.flip = "thor", False
        self.game.paws_on(self.x + 8 * self.way, LINE, 9, high * 0.55 - 10, -0.4 * self.tip)

    def update(self, dt):
        game, ref = self.game, self.game.ref
        self.gone += dt
        if self.gone > 0.2:
            self.x += clamp(self.to - self.x, -260 * dt, 260 * dt)
        light, way = game.lamp.light(self.x), game.way(self.x)
        if self.over:
            return
        if self.up:
            self.tip += (self.up * 34 - self.tip) * min(1, dt * 7)
            self.held, self.tired = self.held + dt if way == self.up else 0, self.tired + dt
            if self.held > 0.3 or self.tired > 3.5:
                # nobody can keep that up for long
                self.up, self.held, self.tired = 0, 0, 0
                game.sound("knock")
                game.shake(2, 0.1)
                game.fight.tip.show()
        else:
            self.tip -= self.tip * min(1, dt * 14)
        if ref.shows == "ref-slap" and light < 0.3 or ref.shows == "ref-lies" and light > 0.2:
            ref.shows = "ref-hand"
        if light > 0.85 and not self.seen and self.gone > 0.8:
            # once every time the light is on them, and somebody who gets the shoulder down in time still gets the number
            self.bright += dt
            if abs(self.tip) < 9 or self.bright > 0.6:
                self.seen = True
                self.sees()
        if light < 0.25:
            self.seen, self.bright = False, 0
        if not self.up and self.count < 2 and (light < 0.25 <= self.was and self.gone > 1.2 or not self.tries and self.gone > 0.45):
            # he tries right away, and again every time it's dark
            self.tries += 1
            self.up = random.choice((-1, 1))
            game.sound("cloth")
            game.fight.tip.show("left" if self.up < 0 else "right", "Hold")
        self.was = light
        self.lay()

    def sees(self):
        """The light is on them. With both shoulders down it counts."""
        game = self.game
        if abs(self.tip) > 9:
            game.sound("groan")
            game.rows[1].say("His shoulder is up!", 1.4)
            return
        self.count += 1
        game.yells(("ONE", "TWO")[self.count - 1])
        game.jumps(7)
        if self.count == 2:
            self.over = True

    def space(self):
        """Only the arrows help here."""

    def right(self):
        """The key somebody presses who knows how it goes."""
        return {-1: "left", 1: "right"}.get(self.up)
