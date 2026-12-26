"""HOSA, the third year: CPR at state in Spokane. All the lights are off, and a heart out of glass beats over the bear."""
import math
import random

from minigame import Actor, Box, Game, Key, Line, Words, chance, clamp, crowd, people, pictures
from vine import until

from toys import Toy

people("judge-woman judge-man judge-woman-green boy-gray-jersey girl-goggles")
SPEED = 110                                            # pushes in a minute. 100 to 120 is right for a real person too
CHEST, MAT, BEHIND = 326, 280, 226
# the lamps up on the truss, in the order they go on
LAMPS = (282, 357, 176, 463, 109, 530, 239, 400)
# what color somebody is: in the dark, on the beat of the other team, and on his
DARK, THEIRS, MINE = "#5d5480", "#a583ff", "#ffcdb0"
ASKED = people("girl-curls boy-backpack girl-red-braids boy-green-hoodie girl-braids")
LEFT = people("boy-knit-hat girl-rain-jacket boy-hoodie boy-red-hair girl-headscarf")
RIGHT = people("boy-teal-shirt girl-blond-curls boy-sweater girl-blue-rain-jacket boy-teal-hat")
UP_LEFT = people("girl-black-headscarf boy-blond-letterman girl-goggles boy-teal-sweater boy-black-hoodie")
UP_RIGHT = people("boy-letterman girl-curls boy-backpack girl-red-braids boy-green-hoodie")
# on their knees behind the bear with both arms straight. the arms come twice, because they lie on top of him and the rest is behind him
pictures("cpr.png", 72, 100, "thor_up thor_down thor_blows thor_off girl-curls_up girl-curls_down boy-backpack_up boy-backpack_down girl-red-braids_up girl-red-braids_down "
         "boy-green-hoodie_up boy-green-hoodie_down girl-braids_up girl-braids_down thor_up_arms thor_down_arms girl-curls_up_arms girl-curls_down_arms boy-backpack_up_arms "
         "boy-backpack_down_arms girl-red-braids_up_arms girl-red-braids_down_arms boy-green-hoodie_up_arms boy-green-hoodie_down_arms girl-braids_up_arms girl-braids_down_arms", whole=True)
# where the machine stands
AID = (160, 270)


class Beat:
    """A ring closes on every beat. It waits for the first push, and it's gone once somebody can feel the beat without it."""
    # the eyes and the keyboard are a little late, so what counts is a moment after the ring has closed
    LATE, WIDE, NEAT = 0.05, 0.14, 0.055

    def __init__(self, x, y):
        self.x, self.y, self.count, self.last, self.help, self.on = x, y, 0, -1, 1, False
        self.ring, self.spot = Line([], "#ffd24a", 3), Line([], "#fff3d8", 2)

    def begin(self):
        """From the start, and it waits for him."""
        self.count, self.last = 0, -1

    def press(self):
        """"neat" or "good" on the beat, "early" or "late" next to it, and "fast" when this beat had its push already."""
        n = int(self.count + 0.5) if self.last >= 0 else 0
        if n <= self.last:
            return "fast"
        late = (self.count - n) * 60 / SPEED - self.LATE if n else 0
        self.last = n
        if abs(late) < self.WIDE + 0.05 * self.help:
            self.help = max(0, self.help - 0.07)
            return "neat" if abs(late) < self.NEAT else "good"
        self.help = min(1, self.help + 0.15)
        return "early" if late < 0 else "late"

    def step(self, dt):
        """True when a beat went by without a push."""
        if self.last < 0:
            return False
        self.count += dt * SPEED / 60
        if self.count - self.last <= 1.5:
            return False
        self.last, self.help = self.last + 1, min(1, self.help + 0.12)
        return True

    def show(self):
        """The yellow ring gets to the white one when it's time to push."""
        alpha = min(1, self.help * 1.5) if self.on and self.help > 0.05 else 0
        left = 1 - self.count % 1 if self.last >= 0 else 0
        left = 0 if left > 0.93 else left
        for line, r in ((self.ring, 24 + 54 * left), (self.spot, 24)):
            line.alpha = alpha
            if alpha:
                line.points = [(self.x + r * 1.3 * math.cos(a * math.pi / 10), self.y + r * 0.8 * math.sin(a * math.pi / 10)) for a in range(21)]


class Block:
    """Five people in the hall. They hop on somebody's beat, on his or on the one of the other team."""

    def __init__(self, who, light, high=7, flag=None):
        self.who, self.high, self.side, self.flag, self.won = who, high, None, flag, False
        self.light = Actor(None, *light)
        self.goes(None)

    def goes(self, side):
        self.side = side
        for one in self.who + [self.flag] * bool(self.flag):
            one.tint = {None: DARK, "theirs": THEIRS, "mine": MINE}[side]

    def hop(self, high=1):
        if self.flag:
            self.flag.hop(3 * high, 0.24)
        for i, one in enumerate(self.who):
            one.hop((self.high + i % 3 * 2) * high, 0.24)


class Breath:
    """How much air he has in his cheeks, right next to them. It's green when it's enough, and red when it's too much."""
    WIDE = 56

    def __init__(self):
        self.parts = [Box(0, 0, w, h, c, layer="air", alpha=0) for w, h, c in ((self.WIDE + 4, 12, "#33261a"), (1, 8, "#a9dbe6"), (1, 2, "#ffffff"))]

    def shows(self, blow, x, y):
        """x, y is where his mouth is. Nothing to see before he has started."""
        back, full, light = self.parts
        wide = max(1, round(self.WIDE * min(1, blow / 1.05)))
        shake = math.sin(blow * 60) * 2 if blow > 1.5 else 0
        full.color = "#d8543c" if blow > 1.5 else "#6db35c" if blow > 0.72 else "#a9dbe6"
        full.wide = light.wide = wide
        for one, up, alpha in ((back, 0, 1), (full, 2, 1), (light, 7, 0.4)):
            one.x = x + shake + (0 if one is back else (wide - self.WIDE) / 2)
            one.y, one.z, one.alpha = 330, 330 - y + up, alpha if blow else 0


class State(Game):
    title = "State in Spokane"
    how = "The bear isn't breathing. Push on his chest when the ring closes, until he sits up."
    controls = [("space", "push"), ("click", "push")]
    scene = "hall"
    school = until("2027-03-11", "State is March 9 to 11 at the Spokane Convention Center.", "State is three days long, and it happens in March.")
    instruments = "bass-drum sticks"
    sounds_like = "hall"
    goals = (800, 1950, 2700)
    darkness = 0.62
    # dust in the red light and gold that shines
    moves = [("dust", 220, 60, 250, 240), ("glitter", 180, 218, 330, 30)]

    def start(self):
        self.on = []
        self.trying = False
        self.lit = Actor("hall_lit", 320, 342, layer="floor", shadow=False, alpha=0)
        # its light falls on the curtain and on the boards, and nobody turns red in it
        self.halo = Actor("glow", CHEST, 343, z=107, layer="floor", shadow=False, alpha=0.5, tint="#ff3a34")
        self.loud = Actor("glow", 74, 330, layer="air", shadow=False, alpha=0, tint="#8a4dff")
        self.lamp = Actor("heart_lamp", CHEST, -8, shadow=False, shines=120, joint="top")
        self.glass = Actor("heart_lit", CHEST, -8, shadow=False, joint="top", alpha=0)
        self.number = Words("", CHEST, 91, size=2, color="#fff4e0")
        self.low = Actor(None, CHEST, 246, shines=118)
        # the hall: two at the sides, two up in the balconies, and the heads in front of us
        self.asked = [Actor(who, x, 216, shadow=False, tint=DARK) for who, x in zip(ASKED, (184, 236, 288, 392, 452))]
        self.blocks = [
            Block([crowd("hall", colors="mixed", x=320, y=424, layer="air")], (320, 330), 6),
            Block(self.row(LEFT, 26, 31, (214, 219, 214, 219, 214)), (86, 180)),
            Block(self.row(RIGHT, 490, 31, (214, 219, 214, 219, 214)), (556, 180)),
            # they came along from Bonney Lake, and their flag hangs over the rail
            Block(self.row(UP_LEFT, 0, 27, (93, 96, 97, 100, 106)), (62, 70), 5, Actor("paw_flag", 57, 141, z=66, shadow=False, joint="top", swings=2)),
            Block(self.row(UP_RIGHT, 532, 27, (106, 100, 97, 96, 93)), (578, 70), 5)]
        # the front of the balconies is in front of whoever stands up there, and you see them down to the chest
        Actor("rail_left", 54.5, 140, shadow=False)
        Actor("rail_right", 585.5, 140, shadow=False)
        self.judges = [Actor(who, x, 234, scale=0.95, face="west", shadow=False, tint="#a498c4") for who, x in (("judge-woman", 556), ("judge-man", 592), ("judge-woman-green", 627))]
        self.table = Actor("judges", 578, 260, shadow=False, tint="#b4aed6")
        # a small lamp stands on their table, so they can see what they write
        self.desk = Actor(None, 529, 204, shines=50)
        self.warm = Actor("glow", 529, 232, layer="air", shadow=False, scale=0.3, alpha=0.6, tint="#ffcf70")
        self.others = [Actor("boy-gray-jersey", 58, 246, face="south", shadow=False, tint=DARK), Actor("girl-goggles", 118, 252, face="west", shadow=False, tint=DARK)]
        self.other_bear = Actor("small-teddy", 62, 270, shadow=False, angle=-90, tint=DARK)
        self.bear = Actor("lying", CHEST - 8, MAT, shadow=False)
        self.thor = Actor("thor", CHEST, BEHIND, face="south", shadow=False)
        self.hands = Actor("thor_up_arms", CHEST, MAT + 1, shadow=False, alpha=0)
        self.cones = [Actor("cone", x, 236, layer="air", shadow=False, joint="top", alpha=0, tint=("#8ff5ea", "#ffe6b8")[i % 2]) for i, x in enumerate(LAMPS)]
        for c in self.cones:
            c.y = -14
        self.beat = Beat(CHEST, MAT - 58)
        self.mode, self.q, self.pushed, self.down, self.count = None, 0.1, 0, 0, 0
        self.held_for, self.leans, self.kick = 0, False, 0
        self.drums, self.taps, self.rate, self.fast = None, [], 0, 0
        self.row_of, self.breath, self.blown, self.blow, self.eye, self.picked, self.clapped = 0, False, 0, 0, 2, 0, 0
        self.helper, self.aid, self.pad, self.pads, self.zapped, self.toy, self.stopped = None, None, None, 0, False, None, 0
        self.wires, self.flying, self.lost, self.claps, self.ready = [], False, 0, 0, False
        self.every(0.45, self.somebody_moves)

    def row(self, names, x, step, feet):
        return [Actor(who, x + i * step, y, face="south", shadow=False) for i, (who, y) in enumerate(zip(names, feet))]

    def somebody_moves(self):
        """Nobody in a hall stands still. One looks over to somebody else, and a judge writes something down."""
        if chance(0.2):
            random.choice(self.judges).hop(2, 0.3)
        who = random.choice(self.blocks[random.randint(1, 4)].who)
        if who.face != "south":
            who.face = "south"
        else:
            who.face = random.choice(("south-east", "south-west"))
            who.hop(2, 0.25)

    # ---- one thing after the other

    def play(self):
        yield 0.3
        if self.trying:
            for one in self.asked:
                one.remove()
            return (yield from self.push(60))
        yield from self.nobody()
        yield from self.push(30)
        yield from self.breathe()
        yield from self.win()
        yield from self.switch()
        yield from self.shock()
        yield from self.alone()
        yield from self.together()
        yield from self.wakes_up()

    def nobody(self):
        """He's lying there, and five people stand around him. Whoever isn't asked thinks that somebody else does it."""
        self.call("The bear doesn't move. Tap him")
        self.mode, self.tapped, self.thor.x = "tap", 0, CHEST - 26
        key = Key("space", CHEST + 44, MAT - 66)
        yield self.until(lambda: self.tapped > 1, 5)
        key.remove()
        yield 0.35
        self.stands(CHEST)
        for one in (0, 1):
            self.call("Point at one person to call 911" if one == 0 else "Point at one more to get the machine", "Left and right, then Space")
            self.mode, self.picked, since, asked = "point", None, self.time, 0
            while self.picked is None and self.time - since < 9:
                yield 0.1
                if self.time - since > 3.5 + asked * 2:
                    asked += 1
                    # nobody feels meant, so nobody goes
                    for i, who in enumerate(self.asked):
                        who.face = "east" if (i + asked) % 2 else "west"
                    self.asked[asked % len(self.asked)].say(("Somebody should call.", "Yeah, somebody.")[asked % 2], 1.6)
            self.mode = None
            who = self.asked.pop(self.eye if self.picked is not None else 0)
            self.eye = min(self.eye, len(self.asked) - 1)
            if self.picked is not None:
                self.gain(30, who)
            who.tint, who.lit = MINE, False
            who.hop(18)
            who.say("I'm calling!" if one == 0 else "I'll get it!", 1.4)
            self.sound("right")
            self.helper, self.who = who, who.picture
            self.run(self.goes(who, 700 if one == 0 else -60))
            yield 0.7
        self.call()
        for i, who in enumerate(self.asked):
            who.lit = False
            self.run(self.goes(who, (700, -60, 700)[i]))

    def goes(self, who, x):
        yield who.go_to(x, 206)
        who.alpha = 0

    def stands(self, x, y=BEHIND, seconds=0.2, picture="thor"):
        """He gets up from his knees and goes somewhere."""
        self.hands.alpha = 0
        self.thor.picture, self.thor.z = picture, 0
        return self.thor.glide(x, y, seconds)

    def push(self, many, ring=True):
        """So many pushes on the beat. The drum starts with the first one."""
        self.mode, self.pushed, self.beat.on = "push", 0, ring
        self.beat.begin()
        self.call("Push when the ring closes" if ring else "They're all too fast. Stay with your heart")
        key = Key("space", CHEST + 58, MAT - 62)
        yield self.until(lambda: self.beat.last >= 0, 8)
        key.remove()
        self.beat.last = max(0, self.beat.last)
        self.starts()
        yield self.until(lambda: self.beat.count > many - 0.6)
        self.beat.on = False

    def starts(self):
        self.drums = self.music({"bass-drum": "x x x x"}, speed=SPEED, loud=0, again=True)

    def rest(self):
        if self.drums:
            self.drums.stop()
        self.drums, self.mode, self.beat.on = None, None, False

    def breathe(self):
        """Two breaths. Whoever blows too long has a bear that flies."""
        self.rest()
        self.number.text = ""
        self.stands(CHEST - 74, MAT + 1, 0.25, "thor_blows")
        self.breath, self.blown, self.let_go, self.air = True, 0, 0, Breath()
        for i in range(2):
            self.call("Two breaths. Hold Space, let go when the bar is full", "%d of 2" % (i + 1))
            yield self.until(lambda: not (self.held("space") or self.mouse_down), 1)
            self.blow, self.let_go = 0, None
            yield self.until(lambda: self.let_go is not None, 6)
            got, self.blown = self.let_go or 0, self.blown + 1
            self.air.shows(0, 0, 0)
            if got > 1.75:
                self.bad(self.bear, "Too much")
                self.sound("blow")
                self.burst("dust", (CHEST - 90, 190), 6)
                yield 0.05
                self.bear.thump(2)
            elif got > 0.72:
                self.gain(70, self.bear)
                self.sound("blow")
                self.bear.hop(6)
            else:
                self.bad(self.bear, "Too short")
            self.blow, self.let_go = 0, 0
            yield 0.3
        self.breath, self.bear.scale, self.bear.angle = False, 1, 0
        self.stands(CHEST, BEHIND, 0.2, "thor_up")
        self.call()

    def win(self):
        """The team next to him is way too fast, and everybody claps with them. Three right ones in a row bring five people over to him."""
        for b in self.blocks:
            b.goes("theirs")
        for one in self.others + [self.other_bear]:
            one.tint = "#d9c4ff"
        self.fast, self.row_of, self.kick = 150, 0, 0
        self.others[1].say("Faster!", 1.4)
        self.run(self.brings())
        yield from self.push(32, False)

    def mine(self):
        return sum(b.side == "mine" for b in self.blocks)

    def brings(self):
        """Whoever got the machine is back before the thirty are over, so nobody has to wait for anybody."""
        yield self.until(lambda: self.beat.last > 0)
        yield self.until(lambda: self.beat.count > 21)
        h = self.helper
        h.alpha, h.x, h.y, h.tint, h.speed = 1, -90, AID[1] - 2, MINE, 190
        # it's nearly as big as whoever got it, so it gets pushed over the boards
        self.aid = Actor("aed", shadow=False)
        h.attach(self.aid, 44, 2)
        self.sound("crate")
        yield h.go_to(AID[0] - 44, AID[1] - 2)
        h.drop(self.aid)
        self.aid.x, self.aid.y = AID
        self.sound("chest")
        self.burst("dust", self.aid, 5)
        self.aid.thump(1)
        yield h.go_to(CHEST - 62, 228)
        h.face, self.ready = "south", True

    def switch(self):
        """Somebody else pushes for a while, and he sticks the pads on. Nobody ever stops pushing."""
        yield self.until(lambda: self.ready, 4)
        self.fast, self.mode = 0, "pads"
        for b in self.blocks:
            b.goes("mine")
        h = self.helper
        self.call("Switch! Now somebody else pushes", "Get the pads out of the machine")
        self.stands(CHEST + 82, BEHIND - 2, 0.25)
        h.y = BEHIND
        yield h.glide(CHEST, BEHIND, 0.25)
        yield 0.5
        for i, (x, y) in enumerate(((288, 252), (378, 240))):
            self.pads, self.stuck, self.flying = i, False, True
            self.pad = pad = Actor("pad", AID[0], MAT + 4, z=30, shadow=False)
            self.wires.append(Line([], "#d8d4e6", 2))
            self.sound("whoosh")
            self.goal_at = Actor("pad", x, MAT + 3, z=MAT + 3 - y, shadow=False, alpha=0.35, tint="#ffd24a")
            yield pad.toss(self.thor.x, MAT + 4, 0.35, 50, z=66)
            self.flying = False
            self.call("Stick the pad on while the hands are up", "%d of 2" % (i + 1))
            yield self.until(lambda: self.stuck, 7)
            self.goal_at.remove()
            self.pad.x, self.pad.z, self.pad.y = x, MAT + 4 - y, MAT + 4
            self.wired(i, self.pad)
            if self.stuck:
                self.gain(70, self.pad)
            self.sound("card")
            self.on.append(self.pad)
        self.pad = None

    def wired(self, i, pad):
        """The cable from the machine to a pad hangs down a little."""
        x0, y0, x1, y1 = AID[0] + 14, AID[1] - 16, pad.x - 8, pad.y - pad.z - 4
        self.wires[i].points = [(x0 + (x1 - x0) * k / 8, y0 + (y1 - y0) * k / 8 + 14 * (1 - (k / 4 - 1) ** 2)) for k in range(9)]

    def shock(self):
        """The machine talks. Nobody touches the bear, and then he presses the button."""
        self.rest()
        self.number.text = ""
        h = self.helper
        self.hands.alpha, h.z, h.picture = 0, 0, self.who
        self.aid.lit = True
        self.stands(234, BEHIND, 0.3, "thor_off")
        h.glide(CHEST + 138, BEHIND, 0.3)
        self.call("Stand clear. Don't touch anything")
        self.aid.say("Stand clear.", 2.4, big=True)
        # his paws are still pushing, so the first moment doesn't count
        yield 0.5
        self.mode, ends, beeps, touched, self.zapped = "clear", self.time + 2.5, self.time, 0, False
        while self.time < ends and touched < 3:
            if self.time >= beeps:
                self.sound("digit")
                beeps += 0.5
            yield
            if self.zapped:
                touched, ends, self.zapped = touched + 1, self.time + 2, False
        self.mode = None
        if touched < 3:
            self.gain(70, self.thor)
        else:
            # somebody has to pull him away
            h.say("Paws off!", 1.2)
            yield h.glide(282, BEHIND, 0.3)
            self.sound("cloth")
            h.glide(236, BEHIND, 0.25)
            yield self.thor.glide(188, BEHIND, 0.25)
            yield 0.4
        self.mode, self.zapped = "button", False
        self.thor.picture = "thor"
        self.thor.glide(202, BEHIND, 0.25)
        self.call("Now press the orange button")
        key = Key("space", self.aid.x + 14, self.aid.y - 60)
        yield self.until(lambda: self.zapped, 4)
        key.remove()
        self.mode, self.aid.lit = None, False
        self.call()
        self.thor.hop(10)
        self.sound("switch")
        self.lit.alpha, self.darkness = 1, 0
        self.shake(9, 0.35)
        self.burst("sparks", (CHEST, MAT - 50), 18)
        self.bear.hop(46, 0.5)
        yield 0.16
        # every light in the hall is out, even the small one on the table
        self.lit.alpha, self.darkness, self.q, self.lights, self.desk.shines, self.warm.alpha = 0, 1, 0, False, 0, 0
        self.sound("breaker")
        yield 0.9
        self.desk.shines, self.warm.alpha = 50, 0.6
        h.glide(CHEST + 138, BEHIND - 4, 0.4)
        yield self.stands(CHEST, BEHIND, 0.3)

    def alone(self):
        """No drums, no ring and no light. The heart only glows when his own speed is right."""
        self.call("Go on right away. Keep the heart glowing", "Not too slow, not too fast")
        self.mode, self.pushed, self.rate, self.taps, self.lost, self.claps = "alone", 0, SPEED, [], 0, 0
        yield self.until(lambda: self.taps, 5)
        end = self.time + 17
        yield self.until(lambda: self.pushed >= 24 or self.time > end)

    def together(self):
        """One voice counts along, then ten, then all of them, and with every number a lamp goes on."""
        self.beat.count, self.beat.last, self.beat.help = 0, 0, 0
        self.mode, self.pushed, self.lamps, self.lights = "push", 0, 0, True
        self.starts()
        self.call("They're all counting with you")
        self.last_part = True
        yield self.until(lambda: self.beat.count > 25.4)

    def wakes_up(self):
        self.rest()
        self.call()
        self.number.text = ""
        for one in self.on + self.wires:
            one.remove()
        self.stands(CHEST, BEHIND, 0.1)
        yield self.thor.glide(CHEST + 146, MAT + 10, 0.4)
        yield 0.7
        for i in range(3):
            # it beats by itself, and every time a bit more of the hall believes it
            self.kick = 1
            self.sound("heartbeat")
            self.shake(2, 0.1)
            self.bear.hop(3 + 3 * i, 0.2)
            for b in self.blocks[:1 + 2 * i]:
                b.hop()
            yield 0.55
        self.bear.remove()
        self.toy = toy = Toy("teddy", CHEST, MAT - 4)
        toy.loose = -0.1
        toy.feels("scared", 0.7)
        toy.thump(5)
        self.sound("pop")
        yield 0.7
        toy.feels("happy")
        toy.hop(20)
        for x in (120, 320, 520):
            self.burst("confetti", (x, 60), 16)
        self.cheer(None, 3)
        self.thor.attach(Actor("medal_worn", shadow=False), 0, -5)
        yield 0.3
        # up on the bear's hand. down there the arms of the crowd are in front of him, and closer to the middle it's the card
        yield self.thor.toss(CHEST + 114, MAT + 2, 0.45, 40, z=75)
        self.sound("cloth")
        toy.thump(3)
        yield 0.6
        self.finish("The bear sat up!", "%d good pushes." % self.count)

    # ---- his hands

    tapped, stuck, goal_at, lamps, last_part, lights, let_go, who = 0, False, None, 0, False, True, None, "girl-curls"

    def press(self, key):
        if self.mode == "point" and key in ("left", "right"):
            self.eye = clamp(self.eye + (1 if key == "right" else -1), 0, len(self.asked) - 1)
            self.sound("tap")
        elif key in ("space", "enter", "up", "down"):
            self.hit()

    def click(self, x, y, thing):
        if self.mode == "point":
            self.eye = min(range(len(self.asked)), key=lambda i: abs(self.asked[i].x - x))
        self.hit()

    def hit(self):
        if self.mode == "push":
            what = self.beat.press()
            if what in ("neat", "good"):
                self.pushes(what == "neat")
            else:
                self.off("Too " + what)
        elif self.mode == "alone":
            self.by_himself()
        elif self.mode == "tap":
            self.tapped += 1
            self.down = 0.16
            self.bear.wiggle()
            self.sound("cloth")
            self.thor.say(("Hey!", "Are you okay?")[(self.tapped - 1) % 2], 1.2)
        elif self.mode == "point":
            self.picked = self.eye
        elif self.mode == "pads":
            self.sticks()
        elif self.mode == "button":
            self.zapped = True
        elif self.mode == "clear":
            self.zapped = True
            self.bad(self.thor, "Not yet!", 40)
            self.thor.hop(14)

    def gain(self, points, at=None):
        """Points without a number over every single push."""
        self.streak += 1
        won = int(points * self.times)
        self.score += won
        if at:
            self.float("+%d" % won, at, "good")
            self.burst("stars", at)
            self.sound("right")

    def by_himself(self):
        """There's nothing to listen to any more, so only his own speed counts."""
        self.taps = (self.taps + [self.time])[-5:]
        self.rate = 60 * (len(self.taps) - 1) / (self.taps[-1] - self.taps[0]) if len(self.taps) > 2 else SPEED
        if 98 < self.rate < 123:
            self.lost = max(0, self.lost - 1)
            self.pushes(False)
        else:
            self.lost += 1
            self.off("Too fast" if self.rate > 110 else "Too slow")
            if self.lost > 2 and not self.claps:
                # the ones he won over clap the beat for him till he has it again
                self.lost, self.claps = 0, 9
                self.call("Go on right away. Keep the heart glowing", "Listen to them clap")

    def pushes(self, neat):
        self.pushed += 1
        self.count += 1
        self.down, self.held_for, self.kick = 0.13, 0, 1
        self.q = min(1, self.q + (0.06 if neat else 0.035))
        self.gain((6 if neat else 4) * (0.5 if self.leans else 1))
        self.leans = False
        self.sound("push")
        self.shake(1.5, 0.08)
        self.burst("hearts" if neat else "dust", (CHEST + random.randint(-20, 20), MAT - 60), 2)
        self.number.text = "%d" % self.pushed
        self.number.pop(1.25)
        self.bounce()
        if self.last_part:
            self.counts_along()
        if self.fast:
            self.row_of += 1
            if self.row_of % 3 == 0 and self.mine() < 5:
                b = next(b for b in self.blocks if b.side != "mine")
                b.goes("mine")
                b.hop(3)
                if not b.won:
                    # whoever lost them and got them back had these points already
                    b.won = True
                    self.gain(35, b.who[len(b.who) // 2])
                self.call("Keep your own beat", "%d of 5 groups are with you" % self.mine())
                if self.mine() == 5:
                    self.fast = 0
                    self.other_bear.glide(62, 270, 0.4)

    def counts_along(self):
        """One voice in the dark, then ten, then the whole hall, and the lamps go on one by one."""
        n = self.pushed
        i = n // 3 - 1
        if n % 3 == 0 and i < len(self.cones):
            self.cones[i].alpha = 0.8
            self.cones[i].swings = 5
            self.sound("breaker")
            self.lamps += 1
        if n < 4 or n % 2:
            who = self.blocks[1 + n % 4].who
            who[n % len(who)].say("%d!" % n, 0.5)
        if n > 12:
            for b in self.blocks:
                b.hop(1.4)

    def bounce(self):
        """Whatever is on his beat hops, and the better he is the more of them there are."""
        q = self.q
        if q > 0.15:
            self.bear.hop(3, 0.18)
        if q > 0.3 or self.mode == "alone":
            for one in self.judges:
                one.hop(5, 0.2)
        for i, b in enumerate(self.blocks):
            if b.side == "mine" or (b.side is None and q > 0.4 + 0.1 * i and self.mode == "push"):
                b.hop()

    def off(self, why):
        self.q = max(0, self.q - 0.12)
        self.stopped = 0.5
        self.bad(self.bear, why, 2)
        if self.fast:
            self.row_of = 0
            won = [b for b in self.blocks if b.side == "mine"]
            if won:
                won[-1].goes("theirs")

    def sticks(self):
        """A pad only gets on while the hands are up."""
        if not self.pad or self.stuck or self.flying or not self.goal_at:
            return
        if abs(self.pad.x - self.goal_at.x) > 22:
            self.pad.wiggle()
            return self.bad(self.thor, "Not there", 5)
        if self.beat.count % 1 < 0.3:
            self.bad(self.thor, "Ow!", 5)
            self.sound("tap")
            return
        self.stuck = True

    # ---- what moves with the beat

    def update(self, dt):
        self.down, self.stopped, self.kick = max(0, self.down - dt), max(0, self.stopped - dt), max(0, self.kick - dt * 4)
        holds = self.held("space") or self.mouse_down
        self.held_for = self.held_for + dt if holds else 0
        pushing = self.mode in ("push", "alone")
        if pushing and self.held_for > 0.32 and not self.leans:
            self.leans = True
            self.float("Let go in between", self.thor, "bad")
        if self.mode == "push" and self.beat.step(dt):
            self.q = max(0, self.q - 0.06)
        if self.mode == "pads":
            before = self.beat.count
            self.beat.count += dt * SPEED / 60
            self.beat.last = int(self.beat.count)
            if int(self.beat.count) != int(before):
                self.kick, self.down = 1, 0.15
                self.sound("push")
                self.bounce()
        self.beat.show()
        if self.drums:
            self.drums.loud = clamp(self.q * 4 + 0.25, 0, 0.8)
        self.paws(pushing)
        self.shines(dt)
        self.theirs_too()
        if self.mode == "point":
            if self.mouse and self.mouse_moved:
                self.eye = min(range(len(self.asked)), key=lambda i: abs(self.asked[i].x - self.mouse[0]))
            for i, one in enumerate(self.asked):
                one.lit = i == self.eye
                one.tint = MINE if i == self.eye else DARK
        if self.pad and not self.stuck and not self.flying:
            self.pad.steer(170, (262, MAT + 4, 400, MAT + 4))
            self.thor.x += (self.pad.x - self.thor.x) * min(1, dt * 10)
        if self.pad:
            self.wired(self.pads, self.pad)
            if self.goal_at:
                # it glows while the hands are up, because that's the moment for it
                self.goal_at.alpha = 0.25 if self.beat.count % 1 < 0.3 else 0.75
        if self.mode == "alone" and self.claps:
            self.clapped += dt * SPEED / 60
            if self.clapped > 1:
                self.clapped, self.claps = self.clapped - 1, self.claps - 1
                self.drum("sticks", 0.6)
                self.blocks[0].hop(1.4)
        if self.toy:
            self.toy.look(self.thor.x, self.thor.y - 40, dt)

    def paws(self, pushing):
        """Whoever pushes is on his knees behind the bear, and his arms lie on top of him. When they come down he goes down with them."""
        down = bool(self.down) or (pushing and self.held_for > 0.05)
        up = abs(math.sin(math.pi * self.beat.count)) * 5 if self.mode in ("push", "pads") and self.beat.last >= 0 else 3
        if not self.bear.gone:
            self.bear.picture = "lying_push" if down and self.mode != "tap" else "lying"
            if self.breath:
                self.breathes()
        one, name = (self.helper, self.who) if self.mode == "pads" else (self.thor, "thor")
        if pushing or self.mode in ("pads", "tap"):
            way = name + ("_down" if down else "_up")
            one.picture, one.z = way, -8 if down else up
            self.hands.picture, self.hands.x, self.hands.alpha = way + "_arms", one.x, 1
            self.hands.z = MAT + 1 - one.y + one.z
            self.hands.tint = one.tint

    def breathes(self):
        """The bar next to his cheeks says how full the bear gets, and a bear that's too full flies."""
        if self.let_go is None:
            if self.held("space") or self.mouse_down:
                self.blow += self.dt
            elif self.blow:
                self.let_go = self.blow
            self.air.shows(self.blow, self.thor.x + 62, self.thor.y - self.thor.z - 24)
        over = max(0, self.blow - 1.5)
        self.bear.scale = 1 + 0.2 * min(1, self.blow / 1.05) + 0.1 * min(1, over)
        self.bear.z, self.bear.angle = over * 60, math.sin(self.time * 5) * min(6, over * 8)
        # he takes a breath up there, and gives it to the bear down here
        self.thor.z += ((60 if self.blow else 76) - self.thor.z) * min(1, self.dt * 14)
        self.thor.scale = 1 + 0.03 * math.sin(self.time * 30) if self.blow else 1

    def shines(self, dt):
        """The heart is the only lamp there is, and how bright it gets is up to him."""
        q = self.q
        if self.mode == "alone":
            # it gets dim when he's slow and shakes when he's fast
            q = clamp(1 - abs(self.rate - SPEED) / 28, 0, 1) * 0.6 if len(self.taps) > 1 else 0.15
            self.lamp.angle = math.sin(self.time * 60) * 3 if self.rate > 122 else 0
        if self.stopped:
            q *= 0.4 + 0.4 * chance(0.5)
        # the heart is his clock as long as there is one, and after that it only beats when he pushes
        since = self.beat.count % 1 if self.mode == "push" and self.beat.last >= 0 else 1
        beat = max(self.kick ** 2 * 0.7, max(0, 1 - since * 3.2) ** 2)
        self.lamp.scale = self.glass.scale = 1 + 0.08 * beat
        self.glass.angle, self.glass.alpha = self.lamp.angle, clamp(q * 0.9 + 0.35 * beat, 0, 1)
        self.lamp.shines = 90 + 200 * q + 26 * beat
        self.low.shines = 104 + 60 * q
        self.loud.alpha = clamp(self.loud.alpha + (dt if self.fast else -dt), 0, 0.75)
        self.halo.alpha, self.halo.scale = 0.25 + 0.6 * q + 0.15 * beat, 1.1 + 0.5 * q + 0.12 * beat
        for b in self.blocks:
            want = 0 if b.side is None or self.mode == "alone" or not self.lights else 84
            b.light.shines += clamp(want - b.light.shines, -dt * 400, dt * 160)
        if self.mode in ("push", "alone", "pads") or self.breath:
            self.darkness = clamp(0.88 - 0.5 * q - 0.07 * self.lamps, 0, 1)
            self.lit.alpha = min(1, self.lamps / 8)
        # everything close to the lamp is a little red, and he's only a bit warm, so everybody still knows him
        self.bear.tint = "#ff%s%s" % ("%02x" % int(200 + 40 * q), "%02x" % int(186 + 42 * q))
        self.thor.tint = "#ff%s%s" % ("%02x" % int(228 + 20 * q), "%02x" % int(218 + 24 * q))

    def theirs_too(self):
        """The other team. When they're too fast they're also loud."""
        speed = self.fast or SPEED
        k, before = self.time * speed / 60, (self.time - self.dt) * speed / 60
        if int(k) == int(before) or self.mode not in ("push", "pads"):
            return
        self.others[0].hop(7, 0.2)
        self.other_bear.hop(6, 0.15)
        if not self.fast:
            return
        self.sound("push_far")
        self.other_bear.x += 0.8
        for b in self.blocks:
            if b.side == "theirs":
                b.hop(0.8)
        if chance(0.12):
            self.others[1].say(random.choice(["Faster!", "Come on!", "Go go go!"]), 0.9)

    def demo(self):
        self.trying, self.q = True, 0.5
        yield 0.6
        yield self.tap("space")
        for i in range(24):
            yield self.until(lambda: self.beat.count % 1 < 0.1, 1)
            yield self.tap("space")
            yield 0.3
