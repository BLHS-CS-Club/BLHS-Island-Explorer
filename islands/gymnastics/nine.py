"""Year three. The floor has springs, the whole school sits up on the foam cubes, and one gymnast from here got a 9.6 for this at state in 2016."""
import math
import random

from minigame import Actor, Game, KeyPlate, Words, clamp, pictures

from springs import DIP, Gymnast, Springs

STARS = (6.0, 8.8, 9.6)
WORTH = 35                                             # how many flips make the number grow. ten is what nobody ever gets
FLOOR = 262                                            # where his feet are
WIDE = 44                                              # this far from the middle of the light still counts
EASY = (6.0, 5.0, 4.0, 4.0)                            # the first star after 0, 1, 2 and 3 lost rounds
GOLD, PLAIN, ROSE = "#ffd23f", "#fff4dc", "#ffa08c"
PINK, TEAL, WHITE = "#ff6cc0", "#4fe6dc", "#fff4dc"
TEAM = ["team_braids", "team_curls", "team_red_braids", "team_blond_curls"]
# who has a phone with them, and where they stand on the cubes
PHONES = [(22, 78), (74, 27), (94, 153), (142, 102), (166, 190), (570, 65), (498, 77), (546, 128), (618, 141), (474, 190)]
GULLS = [(148, 470), (505, 520)]                       # x, and how high over the floor
# the floor throws him up for whole beats and one flip takes one, so he has to hear them
BEAT = {"bass-drum": "x - x/2 x/2 -", "snare": "- x - x"}

pictures("nine_floor.png", 32, 88, ["floor_%d" % i for i in range(22)], whole=True)      # narrow pieces, so it bends and doesn't break
for side in ("left", "right"):                           # cubes, lamps and people are one picture, so nobody cuts the empty edges off
    pictures("nine_fans_%s.png" % side, 236, 420, ["fans_%s_%d" % (side, i) for i in range(4)], whole=True)
    pictures("nine_cubes_%s.png" % side, 236, 470, ["cubes_" + side], whole=True)
    pictures("nine_lamps_%s.png" % side, 236, 470, ["lamps_" + side], whole=True)
pictures("nine_sea.png", 340, 46, "sea_0 sea_1 sea_2 sea_3", whole=True)
pictures("nine_digits.png", 28, 30, ["digit_%d" % i for i in range(10)], whole=True)
pictures("nine_team.png", 64, 88, ["%s_%s" % (who, pose) for who in ("braids", "curls", "red_braids", "blond_curls", "scarf") for pose in ("rolled", "long", "leaps")], whole=True)
pictures("nine_gulls.png", 104, 88, "gull_sits gull_looks gull_lands gull_up gull_down gull_falls", whole=True)


def number(n):
    """An 8.8, and a 9.6."""
    return "%s %.1f" % ("An" if 8 <= n < 9 else "A", n)


class Light:
    """A column of light from the sky down to the floor. That's where he wants to come down."""

    def __init__(self, x, color, k=1):
        self.x, self.to, self.k, self.now, self.bright = x, x, k, 0, 0
        self.column = Actor("nine_light", x, 34, layer="floor", tint=color, alpha=0, shadow=False)
        self.foot = Actor("nine_foot", x, 35, layer="floor", tint=color, alpha=0, shadow=False)

    def show(self, dt, rise, on, beat):
        self.x += (self.to - self.x) * min(1, dt * 9)
        self.now += ((1 if on else 0) - self.now) * min(1, dt * 7)
        self.bright = max(0, self.bright - dt * 2.4)
        much = self.now * (0.62 + 0.14 * math.exp(-4 * (beat % 1)) + 0.4 * self.bright)
        self.column.x = self.foot.x = self.x
        self.column.z = 34 - min(FLOOR + 8 + rise, 336)
        self.foot.z = 35 - (FLOOR + 14 + rise)
        self.column.alpha, self.foot.alpha = min(1, much * 0.95), min(1, much * 1.3)

    def paint(self, color):
        self.column.tint = self.foot.tint = color


class Mate:
    """Somebody from the team. She does what he did, only some beats later, so every flip goes through all of them like a wave."""

    def __init__(self, who, x, late):
        self.who, self.x, self.late, self.i, self.here = who, x, late, 0, False
        self.me = Actor(who, -40 if x < 320 else 680, 236 + late, joint="bottom", shadow=False)

    def show(self, trail, beat, rise):
        me = self.me
        if not self.here:
            me.z = -rise
            return
        while self.i < len(trail) - 1 and trail[self.i + 1][0] <= beat - self.late:
            self.i += 1
        _, high, pose, angle = trail[self.i]
        flies = high > 6 and pose != "sits"
        look, low = self.who, 34
        if flies:                                      # rolled up like him, and when he isn't she does a split up there
            look, low = ("_rolled", 21) if pose == "tuck" else ("_long", 42) if pose == "swing" else ("_leaps", 34) if high > 60 else ("4_up", 34)
            look = self.who[5:] + look
        if me.picture != look:
            me.picture = look
        if pose not in ("tuck", "swing"):
            angle = 0
        turned = math.radians(angle if flies else 0)
        me.angle = angle if flies else 0
        me.x = self.x - low * math.sin(turned)
        me.z = high * 0.62 - rise + (36 if pose == "tuck" else low) - low * math.cos(turned)


def around(x):
    """Four places next to him for the team, from left to right, and nobody stands where the card with the stars comes up.
    The last close up goes a little to his side, so for him on the left the card is there from 209 to 372."""
    free, off = [x + way * (44 + 45 * k) for k in range(12) for way in (-1, 1)], 0 if x < 320 else 59
    return sorted([a for a in free if 24 <= a <= 616 and not 209 + off < a < 372 + off][:4])


def beside(x):
    """The place next to that card that's closest to x."""
    return x if x <= 165 or x >= 475 else 165 if x < 320 else 475


class NinePointSix(Game):
    title = "Nine Point Six"
    how = "The floor throws you up. Land in the light, hold Space to flip, and let go in time to land on your feet."
    controls = [("left right", "steer in the air"), ("space", "hold to flip"), ("mouse", "move it to steer, hold the button to flip")]
    goals = ("Get a 6.0", "Get an 8.8", "Get a 9.6")
    first_star = tuple(["Get a %.1f" % n for n in EASY[1:]])
    school = "In February 2016 a gymnast from here won silver on the floor at state, with a 9.6."
    scene = "floor"
    moves = []
    instruments = "bass-drum snare sticks"
    sounds_like = "gym"
    darkness = 0.22

    def start(self):
        self.lost = min(3, self.lost_rounds)           # after a lost round it's slower, the light is wider and the first star costs less
        self.needs = (EASY[self.lost],) + STARS[1:]
        self.wide = WIDE + 5 * self.lost
        self.world, self.rise, self.part, self.calm = [], 0, "steer", False
        self.springs = Springs(320, self.landed, self.flip_done)
        self.sky = self.put("nine_sky", 320, 342, 1, 0.3)
        self.sea = self.put("sea_0", 320, 235, 1.5, 0.3)
        self.moon = self.put("nine_moon", 320, -62, 2, 0.29)
        self.gulls = [self.put("gull_up", x, FLOOR - up, 5 + i, 1) for i, (x, up) in enumerate(GULLS)]
        self.clouds = [self.put("nine_clouds", 320, -150, 6, 0.44), self.put("nine_clouds", 300, -210, 7, 0.62)]
        self.clouds[1].flip = True
        self.towers = [self.put("cubes_left", 94, 266, 10, 1), self.put("cubes_right", 546, 266, 10, 1)]
        self.lamps = [self.put("lamps_" + side, x, 266, 11, 1) for side, x in (("left", 94), ("right", 546))]
        self.fans = [self.put("fans_%s_0" % side, x, 266, 12, 1) for side, x in (("left", 94), ("right", 546))]
        self.loud_till = 0
        self.old, self.you = self.put("nine_old", 118, 240, 15, 1, joint="bottom"), self.put("nine_you", 522, 240, 15, 1)
        self.digits = [self.put("digit_0", x, 216, 15.1, 1) for x in (506, 538)]
        self.carpet = [self.put("floor_%d" % i, 32 * i - 16, 316, 20, 1) for i in range(22)]
        self.world = [thing for thing in self.world if thing not in self.carpet]      # show_floor() moves those, and only once
        self.board = self.put("nine_board", 320, 312, 21, 1)
        self.near = [self.add(Actor("nine_near_" + side, x, 300, layer="air", shadow=False), 1.4, -44) for side, x in (("left", 14), ("right", 626))]
        self.speaker = self.put("floor_speaker", 588, 250, 32, 1, joint="bottom")
        self.twice = Words("x2", 0, 0, size=2, color="#ffe1f2", alpha=0)
        self.shade = Actor("nine_foot", 320, 36, layer="floor", tint="#0a0a24", alpha=0, shadow=False)
        self.light, self.far = Light(320, PINK), Light(320, PINK)
        self.dark_twin = Actor("nine_tuck", 320, 3, layer="floor", tint="#000000", alpha=0, joint="middle", shadow=False)
        self.ghosts = [Actor("nine_tuck", 320, 250 - i, joint="middle", alpha=0, shadow=False) for i in range(2)]
        self.thor = Gymnast(320, FLOOR, FLOOR)
        self.points_right = False
        self.steers, self.tip = KeyPlate(), KeyPlate()                    # where to go is next to him, and when to hold on is over his head
        self.verdict, self.note_till = Words("", 320, 296, size=2, plate=True, alpha=0), 0      # what the last landing was worth, and why
        self.taps, self.held_on = 0, False                                 # how often he pressed Space in this jump
        self.made, self.in_row, self.flip_row, self.sat = 0, 0, 0, False   # how often he got it right without a miss. then the keys go away
        self.part, self.opened, self.size, self.flips, self.number, self.counted, self.power, self.tries = "steer", -1, 2, 0, 0, -1, True, 0
        self.trail, self.team, self.beams, self.drums, self.sits, self.in_light = [], [], [], None, 0, 0
        self.by_mouse, self.ripple, self.jolt, self.two, self.top, self.white = False, 9, 0, False, 0, False
        self.springs.long = 3
        self.light.to = self.light.x = 320 + 72
        self.view(0)
        self.show_all(0.3)

    # ---- everything that goes down when he goes up

    def put(self, picture, x, foot, depth, much, **more):
        return self.add(Actor(picture, x, depth, layer="floor", shadow=False, **more), much, depth - foot)

    def add(self, thing, much, z):
        thing.much, thing.up = much, z
        thing.z = z
        self.world.append(thing)
        return thing

    def view(self, high):
        """Down here he goes up on the screen, and the higher he is the more the world goes down instead."""
        self.rise = high - 112 * (1 - math.exp(-high / 112))
        for thing in self.world:
            thing.z = thing.up - self.rise * thing.much
        s = self.springs
        if self.part == "end" or self.part == "last" and s.since > 4.6:
            self.moon.z = 2 - 274 + 78 * min(1, max(0, (s.since - 4.6) / 4)) if self.part == "last" else 2 - 196

    # ---- what happens when

    def play(self):
        self.starts_drums()
        self.call("Steer into the light", "The arrow keys work while you're in the air.")
        yield self.until(lambda: self.part == "flip")
        self.call("Hold Space to flip", "Let go and he comes down on his feet.")
        yield self.until(lambda: self.part == "small")
        self.say_it("Flip, then land in the light")
        yield self.until(lambda: self.time > 21)
        self.team_comes()
        yield 5
        if self.part == "small":
            self.say_it("Flip, then land in the light")
        yield self.until(lambda: self.part == "dark")
        yield 1.1
        self.say_it("Land where the phones shine")
        yield self.until(lambda: self.part == "kick")
        yield from self.kick()
        yield self.until(lambda: self.part == "two")
        self.say_it("Flips in the pink light count twice")
        yield self.until(lambda: self.part == "gather")
        self.call("One more, and it's a big one!", "It counts twice if you land in the light.")
        yield self.until(lambda: self.part == "last")
        self.call("Hold Space and steer to the light!", "It counts twice if you land in there.")
        yield self.until(lambda: self.springs.since > 6.2 and not self.tip.text.endswith("holding"))     # never while the key says to keep holding
        self.call("Let go before you're down!")

    def plus(self, flips):
        """Counts them, and says what they were worth. Close to a ten that's so little that one digit would say +0.0."""
        before, more = self.flips, self.count(flips)
        return "  +%.1f" % more if more > 0.05 else "  +%.2f" % max(0.01, 10 * (math.exp(-before / WORTH) - math.exp(-self.flips / WORTH)))

    def say_it(self, text):
        self.line = text
        self.call(text, "Your score is %.1f" % self.number)

    def landed(self, how, flips):
        """Every landing is the start of the next jump. The better this one was, the higher the next one goes."""
        s = self.springs
        lit = self.lit()
        if how == "up":
            if self.part == "gather":
                return self.blast_off()
            self.sound("whoosh")
            return self.what_next(how, 0, None)        # the evening goes on for somebody who only sits down, too
        self.ripple, self.jolt = 0, 4 + s.long * 1.6
        taps, self.taps = self.taps, 0
        self.sound("spring")
        if self.part == "last":
            self.part = "end"
            s.state = "stands"
            self.run(self.the_end(how, flips))
            return 999
        if how == "sits":
            self.sits_down()
            return 2
        self.sat = False
        self.flip_row = self.flip_row + 1 if flips else 0
        self.in_row = self.in_row + 1 if lit else 0
        where = "" if lit or self.part == "flip" else "Too far left" if s.x < self.nearest().to else "Too far right"
        if flips:
            many = flips * (2 if lit is self.far and self.two else 1)
            if taps > 2:                               # somebody who only hits the key over and over gets half
                many, where = many // 2, "Hold Space, don't tap"
            more = self.plus(many) if many else ""
            self.tells((where or ("%d flips" % many if many > 1 else "1 flip")) + more, PLAIN if where else GOLD)
            if flips > 2:
                self.cheer_all(0.7)
                self.shake(flips, 0.15)
            if flips >= s.long:
                self.shake(5, 0.2)
        elif self.part == "steer":
            self.tells(where or "In the light!", PLAIN if where else GOLD)
        else:
            self.tells("No flip, no points", ROSE)
        if lit:
            lit.bright, self.in_light = 1, self.in_light + 1
            self.burst("stars", (s.x, FLOOR - 6), 5 + 2 * flips)
        else:
            self.burst("dust", (s.x, FLOOR), 6)
        self.size = self.size + (how == "good") if lit else self.size - 1
        return self.what_next(how, flips, lit)

    def what_next(self, how, flips, lit):
        most, t = 3, self.time
        if self.part == "steer":
            self.tries += 1
            self.made += 1 if lit else 0
            if self.made > 1 or self.tries > 4:
                self.part, self.tries = "flip", 0
            else:
                self.new_light(3)
                return 3
            most = 2
        elif self.part == "flip":
            self.tries += 1
            if flips and self.tries > 1 or self.tries > 5:
                self.part = "small"
            most = 2
        elif self.part == "small":
            most = 2 if t < 16 else 3
            if t > 39:
                self.lights_out()
                most = 2
        elif self.part == "dark":
            most = 2
            if t > 55.5:
                self.part = "kick"
        elif self.part == "kick":
            most = 2
        elif self.part == "back":
            self.part, self.two, self.size = "two", True, 4
            self.in_row = self.flip_row = 0            # the big jumps are new, so the keys come back
            most = 4
        elif self.part == "two":
            most = 4
            if t > 77:
                return self.gather()
        self.size = max(2, min(most, self.size))       # less than three beats is too short for anybody to see it, steer and flip
        beats = self.size + 1
        self.top = max(self.top, beats)
        self.new_light(beats)
        return beats

    def lights(self):
        return [self.light, self.far] if self.two else [self.light]

    def nearest(self):
        x = self.springs.x
        return min(self.lights(), key=lambda light: abs(light.to - x))

    def lit(self):
        """The light he's in, or None."""
        light = self.nearest()
        return light if abs(light.to - self.springs.x) < self.wide else None

    def new_light(self, beats):
        """It moves the moment he leaves the floor, so there's always time to steer."""
        x = self.springs.x
        if self.part == "steer":                       # once to the right and once to the left
            self.light.to = x + (-72 if self.light.to > 356 else 72)
            return
        if self.part == "flip":                        # only one new thing at a time
            self.light.to = clamp(x, 92, 548)
            return
        far = random.uniform(0.35, 1) * (40 + 70 * (beats - 1)) * (0.6 if self.time < 20 else 1) * (1 - 0.15 * self.lost)
        way = random.choice((-1, 1))
        if not 92 < x + way * far < 548:
            way = -way
        if self.two:
            near = random.uniform(46, 84)
            self.light.to = max(92, min(548, x + way * near))
            self.far.to = max(92, min(548, self.light.to - way * max(150, far + near)))
            if abs(self.far.to - self.light.to) < 120:
                self.far.to = max(92, min(548, self.light.to + way * 150))
        else:
            self.light.to = max(92, min(548, x + way * far))

    def tells(self, text, color):
        """What the landing was worth, down on the carpet where nobody's face is."""
        self.verdict.text, self.verdict.color = text, color
        half = 12 + 4.5 * len(text)
        self.verdict.x, self.note_till = clamp(self.springs.x, half, 640 - half), self.time + 1.2

    def count(self, flips):
        """Puts them on the board. Gives back how much the number grew."""
        self.flips += flips
        was = self.number
        self.number = int(100 * (1 - math.exp(-self.flips / WORTH))) / 10
        for digit, n in zip(self.digits, (int(self.number), round(self.number * 10) % 10)):
            if digit.picture != "digit_%d" % n:
                digit.picture = "digit_%d" % n
                digit.pop(1.3)
        self.say_it(self.line)
        for i, needs in enumerate(self.needs):
            if self.number >= needs:
                self.earn(i + 1)
        return self.number - was

    line = ""

    def flip_done(self, n):
        """One more flip."""
        self.sound("flip")
        if self.part == "last":
            self.tells("%d flips" % n if n > 1 else "1 flip", GOLD)

    def sits_down(self):
        """Too late. He comes down on the seat of his pants, and only the drum goes on. Half of the flips still count, but not twice in a row."""
        s = self.springs
        self.sits += 1
        self.size, self.flip_row = 2, 0
        self.thor.thump(4)
        half = 0 if self.sat else s.did // 2
        self.sat = True
        self.tells("Let go earlier!" + (self.plus(half) if half else ""), ROSE)
        self.sound("mat")
        s.vx *= 0.7

    # ---- the beat

    def starts_drums(self):
        self.drums = self.music(BEAT, speed=self.springs.tempo, loud=0.75, again=True)

    def stops_drums(self):
        if self.drums:
            self.drums.stop()
        self.drums = None

    def on_beat(self, beat):
        if self.drums:
            self.speaker.pop(1.05 + 0.015 * self.size)
        if not self.power:
            much = min(1, 0.45 + (self.time - self.out_at) / 22)
            self.drum("sticks", much)
            if self.beams and beat % 8 in (4, 5, 6):
                if beat % 8 == 4:
                    self.sound("phone_buzz")
                self.beams[1].wave += 1.5             # it shakes a little when it buzzes
        if self.part == "last":
            self.sound("heartbeat")

    def tempo(self):
        t = self.time
        if self.part in ("gather", "last"):
            return 110 - 6 * self.lost
        return self.pace(t) * (1 - 0.05 * self.lost)

    def pace(self, t):
        if not self.power:
            return 98 + 22 * min(1, (t - self.out_at) / 17)
        return 86 + 20 * min(1, t / 40) if t < 40 else 108 + 14 * min(1, max(0, (t - 58) / 20))

    # ---- the team

    def team_comes(self):
        self.say_it("The team does what you do")
        for i, who in enumerate(TEAM):
            mate = Mate(who, (196, 262, 378, 444)[i], i + 1)
            self.team.append(mate)
            self.run(self.runs_in(mate))

    def runs_in(self, mate):
        yield 0.15 * mate.late if not mate.here and abs(mate.me.x - 320) > 330 else 0
        me, way = mate.me, 1 if mate.x > mate.me.x else -1
        me.flip = way < 0
        me.play("walk", 0.55, again=True)
        while abs(me.x - mate.x) > 4:
            me.x += way * 260 * self.dt
            yield
        me.stop()
        me.flip, me.x, mate.i, mate.here = False, mate.x, max(0, len(self.trail) - 1), True

    # ---- the power goes out

    def lights_out(self):
        """Everything goes off at once. For a moment there's nothing, and then the school takes out its phones."""
        self.part, self.power, self.out_at = "dark", False, self.time
        self.stops_drums()
        self.darkness = 0.72
        self.sound("drop")
        self.thor.shines = 70
        self.call("The power is out!")
        self.after(0.9, self.phones_on)

    def phones_on(self):
        if not self.power:
            self.light.foot.shines = 74                # where they all point is the one place he can see
        for i, (x, y) in enumerate(PHONES):
            self.run(self.phone(x, y, 0.12 * i))

    def phone(self, x, y, wait):
        yield wait
        beam = self.put("nine_beam", x, y, 41, 1, joint="top", alpha=0)
        beam.now, beam.wave = self.light.to, random.uniform(0, 6)
        self.beams.append(beam)
        if not self.power:
            self.sound("tap")

    def kick(self):
        """Somebody from the team gives the speaker a kick, and that helps."""
        girl = self.team[-1]
        girl.here, me = False, girl.me
        me.say("I'll go kick the speaker!", 1.3)
        me.picture, me.angle, me.flip = girl.who, 0, False
        me.play("walk", 0.55, again=True)
        while me.x < 556:
            me.x = min(556, me.x + 170 * self.dt)
            yield
        me.stop()
        for angle in (14, 4, -10, -24):                # she leans back, and then she kicks it
            me.angle = angle
            yield 0.06
        self.power, self.part = True, "back"
        self.speaker.turn(9, 0.08)
        self.sound("bonk")
        self.shake(6, 0.3)
        self.darkness, self.thor.shines, self.light.foot.shines = 0.22, 0, 0
        for thing in self.beams:
            self.world.remove(thing)
            thing.remove()
        self.beams = []
        self.light.paint(TEAL)
        self.cheer_all(1.6)
        yield 0.12
        self.speaker.turn(0, 0.3)
        me.angle = 0
        self.run(self.runs_in(girl))
        yield self.until(lambda: self.part == "two")
        self.starts_drums()

    # ---- the last one

    def gather(self):
        self.part = "gather"
        self.springs.state = "stands"
        self.white = True
        self.light.paint(WHITE)
        self.far.paint(WHITE)
        self.light.to = self.far.to = self.springs.x
        self.stops_drums()
        self.sound("drumroll")
        return 4

    def blast_off(self):
        self.part, self.two = "last", False
        self.ripple, self.jolt = 0, 16
        self.shake(8, 0.35)
        self.sound("whoosh")
        self.burst("dust", (self.springs.x, FLOOR), 14)
        self.light.to, self.white = random.choice((165, 475)), False
        self.call()
        return 9

    def the_end(self, how, flips):
        """He's down, and everything that has a light turns it on at once."""
        s = self.springs
        twice = how == "good" and self.lit()
        self.line = "You did it!"
        self.count(s.did * (2 if twice else 1))
        self.call(number(self.number) + "!", "The last jump counts twice." if twice else "You landed %d flips." % self.flips)
        self.shake(9, 0.4)
        self.thor.thump(6)
        self.sound("cheer_gym")
        s.glad = how != "sits"
        self.size, self.white = 4, True
        self.light.paint(PINK)
        self.far.paint(TEAL)
        self.phones_on()
        self.cheer_all(5)
        self.darkness = 0.12
        for mate in self.team:
            mate.here = False
            self.run(self.joins(mate))
        for i in range(9):
            self.burst("confetti", (random.randint(90, 550), random.randint(50, 130)), 12)
            if i == 2:
                s.glad = True
                self.run(self.makes_room())
                if self.number >= 9.6:
                    self.run(self.gives_up())
            yield 0.38
        self.calm = True
        yield 0.9
        self.finish(number(self.number) + "!", "You landed %d flips." % self.flips)

    def makes_room(self):
        """Whoever came down in the middle hops to the side, because that's where the card with the stars comes up."""
        s = self.springs
        x0, to, k = s.x, beside(s.x), 0
        while k < 1 and x0 != to:
            k = min(1, k + self.dt / 0.9)
            s.x = x0 + (to - x0) * k * k * (3 - 2 * k)
            yield

    def joins(self, mate):
        """The whole team comes to him, and everybody jumps."""
        me, x = mate.me, beside(self.springs.x)
        spot = around(x)[mate.late - 1]
        me.picture, me.angle, me.flip = mate.who, 0, spot < me.x
        me.play("walk", 0.4, again=True)
        while abs(me.x - spot) > 4:
            me.x += (210 if spot > me.x else -210) * self.dt
            yield
        me.stop()
        me.x, me.flip = spot, spot > x
        yield 0.08 * mate.late
        while not self.calm:                                    # two of them have both arms up, and the other two do a split in the air
            me.picture = mate.who[5:] + ("_leaps" if mate.late in (1, 4) else "4_up")
            yield me.toss(me.x, me.y, 0.5, 30)
            me.picture = mate.who
            yield 0.1
        me.picture, me.angle = mate.who[5:] + "4_up" if mate.late in (1, 4) else mate.who, 0      # feet on the floor for the last picture

    def gives_up(self):
        """The old number had its place for more than ten years. Now the board falls over."""
        self.sound("knock")
        yield self.old.turn(-7, 0.25)
        yield self.old.turn(4, 0.2)
        yield self.old.turn(-84, 0.4)
        self.sound("board")
        self.old.thump(2)

    def cheer_all(self, seconds):
        self.loud_till = max(self.loud_till, self.time + seconds)

    # ---- his hands

    def hands(self):
        """Which way he steers, and if he's rolled up."""
        x = self.arrows[0] if self.arrows else 0
        if x or self.held("space"):
            self.by_mouse = False
        elif self.mouse_moved or self.mouse_down:
            self.by_mouse = True
        if self.by_mouse and self.mouse:
            x = max(-1, min(1, (self.mouse[0] - self.springs.x) / 24))
        return x, self.held("space") or self.mouse_down

    def update(self, dt):
        s = self.springs
        s.tempo = self.tempo()
        way, hold = self.hands()
        self.taps, self.held_on = self.taps + (1 if hold and not self.held_on else 0), hold
        if self.part == "flip" and (s.turn >= 360 or self.opened == s.jumps):
            if s.rolled:
                s.opens(s.turn)
            self.opened, hold = s.jumps, False         # the first ones open up by themselves
        if self.part == "gather":
            s.deep = 24 * min(1, s.since / 3.4) + 1.5 * math.sin(self.time * 60) * s.since / 4
        elif self.part == "end":
            s.deep *= max(0, 1 - 8 * dt)
            hold = False
        s.update(dt, way, hold)
        if self.drums:
            self.drums.speed = s.tempo
        if int(s.beat) != self.counted:
            self.counted = int(s.beat)
            self.on_beat(self.counted)
        self.show_all(dt)

    def show_all(self, dt):
        s = self.springs
        self.view(s.h)
        s.show(self.thor, FLOOR + self.rise)
        self.trail.append((s.beat, 0 if self.part in ("last", "end") else s.h, self.thor.playing, self.thor.angle))
        if len(self.trail) > 420:
            del self.trail[:120]
            for mate in self.team:
                mate.i = max(0, mate.i - 120)
        for mate in self.team:
            mate.show(self.trail, s.beat, self.rise)
        self.show_lights(dt)
        self.show_floor(dt)
        self.show_shadows()
        self.show_twice()
        self.show_help()
        self.show_fans()
        for i, gull in enumerate(self.gulls):
            near = abs(s.h - GULLS[i][1]) < 90
            gull.picture = "gull_looks" if near else "gull_up" if (self.time * 3 + i) % 1 < 0.5 else "gull_down"
            gull.flip = s.x < gull.x
            gull.x = GULLS[i][0] + 22 * math.sin(self.time * 0.6 + i * 2)
        self.sea.picture = "sea_%d" % (int(self.time * 3.2) % 4)
        for i, lamp in enumerate(self.lamps):
            lamp.alpha = (0.72 + 0.28 * math.sin(self.time * 2.1 + i * 1.7)) if self.power else 0
        for i, cloud in enumerate(self.clouds):
            cloud.x = 320 + 24 * math.sin(self.time * 0.12 + i * 2)

    def show_lights(self, dt):
        s = self.springs
        self.light.show(dt, self.rise, self.power, s.beat)
        self.far.show(dt, self.rise, self.power and (self.two or self.white), s.beat)
        for beam in self.beams:
            beam.now += (self.light.to - beam.now) * min(1, dt * 6)
            x = 320 + 260 * math.sin(self.time * 1.1 + beam.wave) if self.part == "end" else beam.now + 7 * math.sin(self.time * 2.4 + beam.wave)
            y = beam.y - beam.up
            beam.angle = -math.degrees(math.atan2(x - beam.x, FLOOR + 6 - y))
            beam.scale = min(1, math.sqrt((x - beam.x) ** 2 + (FLOOR + 6 - y) ** 2) / 400)
            beam.alpha = min(0.8, beam.alpha + dt * 3)
        if self.part == "end":
            self.light.to, self.far.to = s.x, 320 - 210 * math.sin(self.time * 1.4)
        if not self.power:
            self.light.foot.alpha = min(1, len(self.beams) / 8) * (0.75 + 0.2 * math.sin(self.time * 9))

    def show_floor(self, dt):
        """The carpet goes down where he lands, and a wave runs away from there."""
        s = self.springs
        self.ripple += dt
        t, jolt = self.ripple, self.jolt * math.exp(-3.4 * self.ripple)
        flat = self.carpet[0].up - self.rise
        quiet = s.dip < 0.3 and jolt < 0.3
        for piece in self.carpet:
            piece.z = flat
            if quiet:
                continue
            away = abs(piece.x - s.x)
            down = s.dip * math.exp(-(away / 70) ** 2)
            if jolt > 0.3 and away < 60 + 620 * t:
                down += jolt * math.sin((away / 150 - 3.2 * t) * 6.28) * math.exp(-away / 300)
            piece.z -= round(down)

    def show_fans(self):
        """They go along with the beat, half of them on one and half of them on two. In the dark they hold up their phones."""
        beat = self.springs.beat
        now = 0 if beat % 1 > 0.5 else 1 + int(beat) % 2
        if self.time < self.loud_till:
            now = 3 if self.time % 0.36 < 0.2 else 0
        elif not self.power:
            now = 3
        elif self.size < 2 and self.part != "end":
            now = 0 if beat % 2 > 0.5 else 1
        for side, fans in zip(("left", "right"), self.fans):
            fans.picture = "fans_%s_%d" % (side, now)

    def show_twice(self):
        """The light where every flip counts two times."""
        self.twice.alpha = self.far.now if self.two and not self.white else 0
        self.twice.x, self.twice.y = self.far.x, min(FLOOR + 18 + self.rise, 292)

    def show_shadows(self):
        s, thor = self.springs, self.thor
        self.shade.x, self.shade.z = s.x, 36 - (FLOOR + 8 + self.rise)
        self.shade.alpha = 0.6 * math.exp(-s.h / 120)
        self.shade.scale = max(0.35, 0.8 - s.h / 420)
        rolled = thor.playing == "tuck"
        for i, ghost in enumerate(self.ghosts):
            back = 3 + 3 * i
            if rolled and len(self.trail) > back and self.trail[-1 - back][2] == "tuck":
                old = self.trail[-1 - back]
                was = old[1] - s.h
                ghost.x, ghost.angle, ghost.alpha = thor.mx - s.vx * 0.05 * (i + 1), old[3], (0.35, 0.15)[i]
                ghost.z = ghost.y - (thor.my - was) - 21
            else:
                ghost.alpha = 0
        over = max(0, min(1, (self.rise - 640) / 200))
        self.dark_twin.alpha = 0.42 * over
        self.dark_twin.picture = "nine_tuck" if rolled else "nine_long"
        self.dark_twin.x, self.dark_twin.angle = thor.mx - 54, thor.angle
        self.dark_twin.z = 3 - (thor.my - 48) - (21 if rolled else 39)

    def show_help(self):
        """The keys he needs right now. When he gets it right a few times in a row they go away, and after a miss they come back."""
        s, part, mx, my = self.springs, self.part, self.thor.mx, self.thor.my
        self.verdict.alpha = clamp((self.note_till - self.time) * 5, 0, 1) if part != "end" else 0
        flies = s.state == "air" and s.since > DIP and part not in ("gather", "end")
        light = self.nearest()
        away = light.to - s.x
        if flies and abs(away) > self.wide - 16 and (self.in_row < 3 or part in ("steer", "last")):
            way, word = "right" if away > 0 else "left", "To the light" if part == "steer" else ""
            if (away > 0) != self.points_right:
                # the other side gets a new key, because the old one would still hang on the wrong side for a moment
                self.steers.remove()
                self.steers, self.points_right = KeyPlate(), away > 0
            self.steers.show("mouse" if self.by_mouse else way, word or ("Move " + way if self.by_mouse else ""))
            side = 52 + (48 if self.steers.text[-1] != "]" else 0)
            self.steers.x, self.steers.y = clamp(mx + (side if away > 0 else -side), 80, 560), my + 12
        else:
            self.steers.show()
        word, now = self.holds() if flies and part != "steer" and (self.flip_row < 4 or part == "last") else ("", True)
        if word:
            self.tip.show("mouse" if self.by_mouse else "space", word, now)
            self.tip.x, self.tip.y = clamp(mx, 84, 556), my - 46
        else:
            self.tip.show()

    def holds(self):
        """What to do with Space right now, and if it's time for it."""
        s = self.springs
        if s.rolled:
            if s.done + 1 > s.long - (1.05 if self.part == "last" else 0.5) and (s.done - s.since) * s.fast < 75 or self.part == "flip" and s.turn > 285:
                return "Let go!", True
            return "Keep holding", False
        if self.part == "flip" and self.opened == s.jumps:
            return ("Let go!", True) if self.held("space") or self.mouse_down else ("", True)
        return ("Hold to flip", True) if not s.turn and s.long - s.since > 1 else ("", True)

    def demo(self):
        yield 0.35
        for way, steer, hold in (("right", 0.4, 0.5), ("left", 0.4, 0.6), ("left", 0.4, 0.6), ("right", 0.4, 0.6)):
            yield self.hold(way, steer)
            yield self.hold("space", hold)
            yield 0.4
