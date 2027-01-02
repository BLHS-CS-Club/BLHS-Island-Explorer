"""The race against Sumner for The Shoe. He starts last out of 60, gets his breath back right behind somebody, and then he runs past people."""
import math
import random

from minigame import Actor, Box, Game, KeyPlate, Line, Words, chance, clamp, people, pictures
from runners import breathe, ordinal
from slope import DOWN, LONG, UP, WIDE, Hills, Layer

STEPS = ["_%d" % n for n in range(9)] + ["_front"]
OURS, THEIRS = ["home_%d" % n for n in range(1, 13)], ["guest_%d" % n for n in range(1, 13)]
FAST = ["guest_2", "home_9", "guest_10", "guest_3", "home_2"]      # the five in front, the last one is the girl who falls into the pond. nobody else looks like them
pictures("farm_people.png", 128, 104, [who + step for who in OURS + THEIRS + ["late"] for step in STEPS], whole=True)
pictures("farm_scare.png", 128, 116, ["straw" + step for step in STEPS], whole=True)
pictures("farm_fire.png", 96, 96, ["farm_%s_%d" % (kind, n) for kind in ("gold", "teal") for n in range(1, 9)], whole=True)
pictures("farm_pieces.png", 100, 96, ["farm_piece_%d" % n for n in range(1, 5)], whole=True)
pictures("farm_glow.png", 160, 160, "farm_glow", whole=True)
pictures("farm_free.png", 64, 72, [who + "_free" for who in OURS + THEIRS], whole=True)
for name, wide, tall, many in (("farm_fans", 640, 104, 3), ("farm_fans_in", 640, 104, 3), ("farm_fans_out", 640, 104, 3), ("farm_group", 200, 104, 3)):
    pictures(name + ".png", wide, tall, ["%s_%d" % (name, n) for n in range(1, many + 1)], whole=True)
for name, wide, tall in (("farm_dusk", 688, 134), ("farm_night", 688, 134), ("farm_haze", 688, 330), ("farm_beams", 688, 330), ("farm_barns", 640, 216), ("farm_bare", 640, 216), ("farm_rows", 640, 84), ("farm_near", 640, 66),
                         ("farm_flat", 640, 268), ("farm_flat_b", 640, 268), ("farm_up_1", 320, 289), ("farm_up_2", 640, 351), ("farm_up_3", 320, 289), ("farm_down_1", 320, 295), ("farm_down_2", 640, 377),
                         ("farm_down_3", 320, 295), ("farm_corn", 640, 200), ("farm_corn_in", 640, 200), ("farm_corn_out", 640, 200), ("farm_calm", 84, 26), ("farm_ready", 84, 26)):
    pictures(name + ".png", wide, tall, name, whole=True)
people("neighbor")

TOP, BOTTOM = 214, 268                                 # the far and the near edge of the trail, for his feet
PACE, PUSH, SLING = 235, 150, 110                      # how fast everybody runs, how much faster he is when he pushes, and what the wind behind somebody adds
REACH, LOAD = 88, 0.6                                  # this far behind somebody he's out of the wind, and after this long he shoots past her
LOW = 0.3                                              # from here on the bar is red and it says to let go
START = 0.05                                           # how much breath it takes to start running, so lots of short ones are a bad idea
PATCH, WAGON, POND = 3400, 6600, 14300                 # where everything is on the way
CORN, CORN_END, ROOM, OPEN = 9800, 13520, 620, 260     # the tunnel through the corn, and in every 620 of it there are 260 where he has room
SHORE, WET = 2360, 240                                 # how long the pond is, and which part of the trail is wet there
HILL = 28 * WIDE - LONG
PEAK = HILL + 2 * WIDE + 2 * LONG
BRINK = PEAK + WIDE                                    # here it starts to go down
FOOT = BRINK + 6 * WIDE + 2 * LONG
FINISH = FOOT + 4700
FRONT = 14.5                                           # he's drawn this much closer to us than he is, so whoever is right next to him runs behind him
FIRST, NEXT = 300, 830                                 # on the last straight he gets to the first of the five after this much, and to the others this much later each


def pace_at(far):
    """Everybody is slow in the corn and on the way up, and nobody is slow with a giant pumpkin behind them."""
    if far < HILL:
        return 210 if CORN < far < CORN_END else PACE
    if far < BRINK:
        return 135 if far < PEAK else 215
    return 330 if far < FOOT else 317


def old_farm(n):
    """The barns stand at the start, behind the pond, under the hill and at the finish. Everywhere else there's only the fence."""
    return "farm_barns" if n in (-1, 0, 2, 7, 10, 12, 14) else "farm_bare"


def roomy(far):
    """In the corn there's only one line, and room to get past somebody is only where a pumpkin glows."""
    return not CORN < far < CORN_END or (far - CORN) % ROOM < OPEN


class Kid:
    """Somebody in the race. Only who's on the screen gets a picture, so sixty of them are as quick as twenty."""

    def __init__(self, who, far, lane, mood):
        self.who, self.far, self.lane, self.mood = who, far, lane, mood
        self.speed, self.look, self.up, self.hop, self.late, self.counts, self.off, self.spot = 0, None, 0, 0, 0, True, 0, None
        self.kick, self.nextpuff = 0, 0


class Racer(Actor):
    """The picture of a kid. Its long shadow is part of it, that's why it starts 32 under her feet."""

    def __init__(self, who):
        Actor.__init__(self, who + "_1", -300, 0, z=-32, shadow=False, who=who, ran=random.uniform(0, 140))

    def legs(self, much):
        """Eight pictures are two steps, and those take her 144 pixels."""
        self.ran += abs(much)
        self.picture = "%s_%d" % (self.who, 1 + int(self.ran / 18) % 8)


class Shoe(Game):
    title = "The Shoe"
    how = "You start last out of 60. Run past people, rest right behind somebody, and get into the top 10."
    controls = [("right", "hold it to run past them"), ("up down", "over to the side"), ("mouse", "hold the button to run, move it up or down to go over")]
    goals = ("Finish in the first 30", "Finish in the top 10", "Finish in the top 3")
    backs = [("farm_dusk", -14, 0)]                      # the evening sky, it's the only thing that stays where it is
    bounds = (0, TOP, FINISH + 1200, BOTTOM)
    school = "In 2024 the girl in front fell in the pond here and still won by 30 seconds."
    sounds_like = "field"
    many, home = 60, FINISH

    def start(self):
        self.hills = Hills(["farm_flat", "farm_flat_b"] * 14 + UP + ["farm_flat"] + DOWN + ["farm_flat_b", "farm_flat"] * 5, -LONG)
        self.dark = Actor("farm_night", 0, 121, layer="floor", shadow=False, alpha=0)
        self.barns, self.rows = Layer("farm_barns", 190, 0.3, z=-16), Layer("farm_rows", 208, 0.55)
        self.doors = [Actor(None, 0, 0, shines=64, shadow=False) for i in range(3)]       # the light that comes out of the barn
        self.near = Layer("farm_near", 330, 1.35, layer=None)
        self.haze = Actor("farm_haze", 320, 1, z=-315, shadow=False)
        self.beams = Actor("farm_beams", 320, 2, z=-314, shadow=False)
        self.leaves = [Actor(random.choice(("maple-leaf", "red-leaf", "yellow-leaf")), random.randint(0, 640), random.randint(60, 260), layer="air", shadow=False,
                             drift=random.uniform(40, 90)) for i in range(5)]
        self.thor = Actor("thor", 300, 250, far=300, lane=250, face="east", shadow=False)
        self.shade = Actor("thor", 300, 600, layer="floor", joint="bottom", shadow=False, tint="#14081f", face="east", scale=0.66, flip=True, angle=222, alpha=0.45)
        self.wind = [Line([(0, 0), (random.randint(26, 60), 0)], "#ffe9c4", 1, layer="air", alpha=0) for i in range(8)]
        self.spot_light = Actor("farm_calm", -300, 0, layer="floor", shadow=False, alpha=0)
        self.breath, self.tired, self.swims, self.foot = 1, 0, 0, None
        self.pushes, self.tucked, self.wet, self.by_mouse, self.racing, self.going = False, False, 0, False, False, False
        self.ahead, self.gain, self.before, self.nextpuff, self.pace, self.view, self.sunk = None, 0, self.many, 0, 0, 0, 0
        self.hid, self.fast, self.prey, self.held_up, self.wild, self.stuck_on, self.caught, self.watch, self.next_gap = 0, 0, None, 0, 0, 0, 0, 0, 0
        self.yelled = -9                                 # when the people at the fence were loud the last time
        self.others, far = [], 330
        names = [], []
        for i in range(self.many - 1):
            mine = i % 2
            if len(names[mine]) < 4:                   # dealt out like cards, so nobody runs next to his twin
                fresh = [n for n in (OURS if mine else THEIRS) if n not in names[mine] and n not in FAST]
                names[mine][:0] = sorted(fresh, key=lambda n: random.random())
            far += random.choice((22, 28, 36, 50, 74, 96, 120))
            mood = random.uniform(-7, 7) + 20 * i / 59 + (5 + 11 * (i - 33) / 25 if i > 32 else 0)
            kid = Kid(names[mine].pop(), 372 + 13 * i + random.uniform(-6, 6), random.uniform(TOP, BOTTOM), mood)
            kid.wants = far                            # they all stand at the line, and this is where she'd be if she had run a while
            self.others.append(kid)
        self.she = self.others[-1]                     # the girl who's in front of everybody
        self.front, self.leads, self.last_ahead = self.others[-5:], [], None      # the five fastest stay together, so on the last straight there's always somebody to beat
        for k, one in enumerate(self.front):
            one.who, one.mood, one.kick, one.lane = FAST[k], 20, (2.2, 2.2, 2.6, 1.5, 0.8)[k], (252, 228, 260, 238, 248)[k]
        self.place, self.camera = self.many, 40
        self.plate, self.word, self.shouted, self.long = Words("", 300, 160, 2, plate=True), Words("", 300, -60, 2, plate=True, alpha=0), -9, 1.3
        self.bag, self.air = Box(300, 160, 50, 9, "#14081f", line="#e8c170", layer="air"), Box(300, 160, 46, 5, "#7bd86b", layer="air")      # how much breath he has
        self.tip = KeyPlate("right", "Run", self.thor, 0, -39)
        self.tip.show()
        self.hand, self.learns, self.good_runs, self.idle, self.thinks = "right", False, 0, 0, 0
        self.pumpkins, self.stands, self.spare, self.tidy, self.talks = [], [], [], 0, 0
        self.scenery = sorted(self.farm(), key=lambda it: it[0])
        self.giant, self.wagon, self.chasing, self.crowds = None, None, False, []
        self.darkest, self.cheers, self.there = 0, 0, []
        self.places = [(FINISH - 330 + x, y) for x, y in ((470, 224), (574, 224), (522, 224), (444, 246), (548, 246), (626, 224), (496, 246), (600, 246), (418, 224), (640, 262))]
        self.thor.play("sits", stay=True)
        self.set_out(0)
        self.move_others(0)
        self.look(0)

    # ---- the farm, from left to right

    def stand(self, picture, far, lane, **more):
        """Something next to the trail or on it. It goes up and down with the hill, and once he's past it, it's gone."""
        one = Actor(picture, far, lane, far=far, lane=lane, **dict({"shadow": False, "over": 0}, **more))
        self.stands.append(one)
        return one

    def flat_on(self, picture, far, lane, **more):
        """Something that lies on the ground, so everybody runs over it."""
        return self.stand(picture, far, lane, layer="floor", over=300, **more)

    def farm(self):
        """Everything on the way, as (where it is, what makes it)."""
        out = [(-320, self.crowd_of), (320, lambda x: self.crowd_of(x, "farm_fans_out_1"))]
        for x in range(60, 1000, 96):
            out.append((x, lambda x: self.stand("post", x, TOP - 8)))
        for x in (1500, 2300, 3000):
            out.append((x, self.few))
        for i in range(6):
            out.append((PATCH + 560 * i + random.randint(-60, 60), lambda x, i=i: self.scarecrow(x, i)))
        far = PATCH + 150
        for i in range(15):
            out.append((far, lambda x, i=i: self.pumpkin(x, random.choice((222, 236, 250, 264)), soft=i > 4 and i % 3 == 2)))
            far += random.randint(150, 260)
        for i in range(6):                             # six pieces of it, and the first and the last one have loose ends
            out.append((CORN - 90 + WIDE * i, lambda x, i=i: self.flat_on("farm_corn_in" if i == 0 else "farm_corn_out" if i == 5 else "farm_corn", x + WIDE / 2, 192)))
        for i in range((CORN_END - CORN) // ROOM):
            out += self.corn(CORN + ROOM * i)
        for i in (0, 1):
            out.append((POND + 1180 * i, lambda x, i=i: self.flat_on("farm_pond", x + 590, TOP + 1, flip=i == 1)))
            out.append((POND + 1180 * i, lambda x, i=i: self.flat_on("farm_wet", x + 590, TOP + 34, flip=i == 1)))
        for i in range(13):
            out.append((HILL + 200 + 170 * i + random.randint(-40, 40), lambda x: self.stand("farm_fir", x, TOP - 24 - random.randint(0, 6))))
        for i in range(20):
            out.append((BRINK + 60 + 230 * i + random.randint(-60, 60), lambda x: self.stand("farm_fir", x, TOP - 24 - random.randint(0, 6))))
        out.append((PEAK + 120, self.trailer))
        for x in range(FOOT + 200, FINISH + 900, WIDE):
            out.append((x, self.crowd_of if x > FOOT + 200 else lambda x: self.crowd_of(x, "farm_fans_in_1")))
        for x in range(FOOT + 160, FINISH + 900, 96):
            out.append((x, self.jack))
        for x in range(FOOT + 330, FINISH + 900, 236):
            out.append((x, self.lamps))
        out.append((FINISH, self.arch))
        out.append((FOOT - 300, lambda x: self.parks(FOOT + 130)))
        return out

    def crowd_of(self, x, who="farm_fans_1"):
        self.crowds.append(self.stand(who, x + WIDE / 2, TOP - 12, fan=True))

    def few(self, x):
        self.stand("farm_group_1", x, TOP - 10, fan=True)

    def jack(self, x):
        """A carved pumpkin with a candle in it, on a post of the fence."""
        self.stand("farm_jack", x, TOP - 8, shines=62)

    def lamps(self, x):
        """A string of lamps over the crowd, from one pole to the next."""
        self.stand("farm_pole", x, TOP - 14)
        self.stand("farm_string", x + 118, TOP - 13, z=112, high=112)
        self.stand(None, x + 118, TOP - 100, shines=104)

    def corn(self, x):
        """One room in the corn: a glowing pumpkin where it's wide, and corn from both sides where it isn't."""
        out = [(x + OPEN / 2, lambda x: self.lantern(x))]
        for i in range(3):
            out.append((x + OPEN + 70 + 112 * i, lambda x, i=i: self.stand("farm_stalks_%d" % (1 + i % 2), x, 226)))
            out.append((x + OPEN + 44 + 116 * i, lambda x, i=i: self.stand("farm_stalks_3", x, 306)))
        return out

    def lantern(self, x):
        self.stand("farm_jack", x, TOP - 10, shines=120)
        for i in range(3):                             # and the crows there don't like visitors
            bird = Actor("farm_crow", x + random.randint(-50, 50), TOP - 30 - random.randint(0, 40), layer="air", shadow=False, scale=0.5)
            self.after(0.9 + 0.2 * i, self.flies, bird)

    def flies(self, bird):
        self.sound("wings")
        yield bird.glide(bird.x + random.randint(120, 300), -40, 1.5)
        bird.remove()

    def pumpkin(self, x, lane, soft=False, **more):
        """He can kick the small ones into the people in front of him. The big hollow ones are bad, because he steps right into them."""
        one = Actor("farm_soft" if soft else "farm_small", x, lane, **dict({"far": x, "lane": lane, "soft": soft, "goes": 0, "down": 0, "up": 0, "high": 0, "kicked": 0}, **more))
        self.pumpkins.append(one)
        return one

    def scarecrow(self, x, i):
        """The third one is allergic to all of this."""
        one = self.stand("straw_front", x, TOP - 6, z=-32)
        if i == 2:
            self.run(self.sneeze(one))

    def sneeze(self, one):
        yield self.until(lambda: self.thor.far > one.far - 310)
        self.talk(one, "Ah... ah...", 1.4)
        yield 1.4
        self.sound("sneeze")
        self.burst("dust", one, 8)
        kid = Kid("straw", one.far, TOP + 2, 26)
        kid.counts, kid.hop = False, 190
        if one in self.stands:
            self.stands.remove(one)
        one.remove()
        self.others.append(kid)
        self.straw = kid
        self.show(kid, 0)
        kid.look.say("CHOO!", 1.4, big=True)

    def trailer(self, x):
        """The prize pumpkin on top of the hill. One rope holds it."""
        self.stand("farm_trailer", x, TOP + 2)
        self.giant = Actor("farm_giant", x, TOP + 3, z=34, far=x, lane=TOP + 3, joint="middle", shadow=False, up=0, high=34, spins=0, riders=[])
        self.run(self.breaks_loose())

    def parks(self, x):
        self.wagon = self.stand("farm_wagon", x, 238)

    def arch(self, x):
        self.stand("farm_arch", x, TOP - 2)
        self.flat_on("finish_line", x, BOTTOM + 6)

    # ---- how it goes

    def play(self):
        me = self.thor
        self.racing = True
        self.sound("clapper")
        self.after(0.3, self.sound, "runners")
        self.call("Tie your shoe and go!")
        self.plate.alpha = 0                           # his number hangs where these words are
        me.say("My shoe!", 1, big=True)
        yield 1
        me.stop()
        self.going = True
        self.after(0.3, setattr, self.plate, "alpha", 1)
        self.learns = True                             # until he has rested once he can't run out of breath
        self.call("Hold it and run past people")
        yield self.until(lambda: self.pushes, 6)
        yield self.until(lambda: self.gain >= 3 or self.breath < 0.5, 5)
        yield from self.lesson()
        yield self.until(lambda: me.far > PATCH - 100)
        self.call("Run into small pumpkins to kick them")
        yield self.until(lambda: me.far > PATCH + 850)
        self.call("Go around the hollow pumpkins")
        yield self.until(lambda: me.far > WAGON - 500)
        self.run(self.lose_pumpkins())
        yield 1
        yield self.until(lambda: not self.wagon or self.wagon.far < me.far - 90)
        self.call("Rest behind somebody, then run")
        yield self.until(lambda: me.far > CORN - 200)
        self.call("Only pass at the glowing pumpkins")
        self.run(self.rustles())
        yield self.until(lambda: me.far > CORN + 1500)
        self.lost()
        yield self.until(lambda: me.far > CORN_END)
        self.run(self.in_the_pond())
        self.call("Stay down here, away from the pond")
        yield self.until(lambda: me.far > POND + SHORE - 100)
        self.call("Rest behind somebody, then run")
        yield self.until(lambda: me.far > HILL - 100)
        self.call("Uphill is where you pass people")
        yield self.until(lambda: self.chasing or me.far > FOOT)
        self.call("Run!")
        yield self.until(lambda: me.far > FOOT + 100)
        yield self.until(lambda: not self.chasing, 4)
        self.run(self.hurry())
        yield self.until(lambda: me.far > FINISH)
        yield from self.came_in()

    def lesson(self):
        """The first time, it says when to let go and when to run again."""
        self.call("Let go and rest behind somebody", "The green bar is your breath")
        yield self.until(lambda: self.hid > LOAD, 7)
        if self.hid > LOAD:
            self.call("Now hold it and run!")
            yield self.until(lambda: self.pushes, 4)
        self.learns = False
        self.call("Rest behind somebody, then run")

    def hurry(self):
        """The last straight. It always says something that's true."""
        was, stays = None, 0
        while self.racing:
            ahead = self.place - 1
            if self.held_up:                           # it stays long enough to read it, and the number is always right
                stays = self.time + 1.6
            if not ahead:
                now = "You're first! Keep going!", None
            elif ahead > 9:
                now = "Get into the top 10!", "%d more to pass" % (ahead - 9)
            elif stays > self.time:
                now = "Rest behind them, then run", "%d in front of you" % ahead
            elif any(o.look for o in self.leads):
                now = "Run past the leaders!", "%d in front of you" % ahead
            else:
                now = "Stay in the top 10!", None
            if now != was:
                self.call(*now)
                was = now
            yield 0.1

    def lost(self):
        """Somebody's dad is in the corn, and he has been there for a while."""
        x = CORN + ROOM * 3 + OPEN / 2 + 46
        dad = self.stand("neighbor", x, TOP - 4, face="south")
        self.run(self.asks(dad))

    def rustles(self):
        while self.thor.far < CORN_END:
            self.sound("leaves")
            yield random.uniform(1.1, 1.9)

    def asks(self, dad):
        yield self.until(lambda: self.thor.far > dad.far - 240)
        self.talk(dad, "Is this the way out?", 2.7)

    # ---- one step

    def update(self, dt):
        if self.racing:
            want = self.going and (self.mouse_down or self.held("right") or self.held("space"))
            self.set_out(dt)
            before = self.move_others(dt)
            if self.going:
                self.move_thor(want, dt)
                self.count(before)
            self.roll(dt)
            if self.chasing:
                self.chase(dt)
            self.thinks += dt
            if self.thinks > 0.06:                     # a few times a second is enough, and the race stays smooth
                self.hint(self.thinks)
                self.thinks = 0
        elif self.cheers:
            self.run_on(dt)
        while self.scenery and self.scenery[0][0] < self.camera + 1000:
            x, make = self.scenery.pop(0)
            make(x)
        self.look(dt)

    def set_out(self, dt):
        """After the start the pack gets long: everybody runs until there's as much room between them as she wants."""
        if self.time > 6 or not dt:
            return
        for one in self.others:
            if one.counts:
                one.far += max(0, one.wants + 235 * self.time * min(1, self.time) - one.far) * min(1, dt * 1.1) * 0.55

    def look(self, dt):
        """Puts everything where the view sees it."""
        me = self.thor
        if self.racing:
            wide = 410 if self.chasing else 500 if self.time < self.watch else 330 if self.pushes else 270
            if not self.going:
                wide = 260
            self.camera += self.pace * dt
            self.camera += (me.far - wide - self.camera) * min(1, dt * 2.6)
        cam = self.camera
        look = self.hills.at(cam + clamp(me.far - cam, 200, 440))
        self.view += (look - self.view) * (min(1, dt * 14) if dt else 1)
        up = self.view / self.hills.at(PEAK) if cam + 330 < BRINK else clamp((self.view - self.hills.at(FOOT)) / (self.hills.at(PEAK) - self.hills.at(FOOT)), 0, 1)
        night = clamp((cam - HILL) / (FOOT + 1700 - HILL), 0, 1)
        self.dark.x = self.haze.x = self.beams.x = cam + 320
        self.dark.alpha = night
        corn = clamp(min(cam + 420 - CORN, CORN_END - cam - 260) / 300, 0, 1)
        self.darkest = max((0.42 if self.racing else 0.3) * night, 0.5 * corn)
        self.darkness = round(self.darkest, 2)
        self.haze.alpha, self.beams.alpha = (1 - 0.75 * night) * (1 - 0.8 * corn), (1 - night) * (1 - corn) * (0.75 + 0.25 * math.sin(self.time * 0.9))
        self.barns.show(cam, 0, old_farm)
        for one, door in zip(self.barns.three, self.doors):
            there = one.picture == "farm_barns" and not corn
            door.x, door.y = (one.x + 120, 150) if there else (cam - 900, 0)
        self.rows.show(cam, 100 * up)
        low = 74 if me.far > FOOT - 300 else max(74 * clamp(max(up * 5, corn), 0, 1), 38 * clamp((me.lane - 232) / 24, 0, 1))
        self.sunk += (low - self.sunk) * (min(1, dt * 6) if dt else 1)
        self.near.show(cam, self.sunk)
        self.hills.show(cam, self.view)
        fan = 1 + int(self.time * (7 if self.wild > self.time else 3.2)) % 3
        for one in self.stands:
            if one.gone:
                continue
            one.y = one.lane - self.hills.at(one.far) + self.view + one.over
            if one.over:
                one.z = one.over
            elif one.picture == "farm_string":
                one.z = 112 + math.sin(self.time * 1.3 + one.far)
            if getattr(one, "fan", False):
                one.picture = one.picture[:-1] + str(fan)
        if self.time > self.tidy:                      # what he ran past goes away again
            self.tidy = self.time + 0.5
            for one in list(self.stands):
                if one.gone or one.far < cam - 1000:
                    self.stands.remove(one)
                    if not one.gone:
                        one.remove()
        for one in self.leaves:
            one.x -= (one.drift + 0.35 * self.pace) * dt
            one.y += (18 + 14 * math.sin(self.time * 2 + one.drift)) * dt
            one.angle += one.drift * 2 * dt
            if one.x < cam - 30 or one.y > 300:
                one.x, one.y = cam + 650 + random.randint(0, 200), random.randint(40, 230)
        for p in self.pumpkins:
            p.x, p.y, p.z = p.far, p.lane - self.hills.at(p.far) + self.view, p.high
        for i, one in enumerate(self.wind):            # and it goes around him like water around a stone
            one.x -= (700 + 40 * i) * dt
            if one.x < cam - 80:
                one.x, one.y = cam + random.randint(560, 760), self.ground(me) - random.choice((74, 66, 58, 12, 4, -2)) + random.randint(-3, 3)
            one.alpha += ((0.6 if self.fast else 0.22 if self.tucked else 0) - one.alpha) * 0.2
        self.put_thor()

    def put_thor(self):
        me = self.thor
        if not self.racing or me.z not in (0, FRONT):      # not while he jumps
            closer = 0
        else:
            closer = me.z = FRONT
        if not self.racing and me.z == FRONT:
            me.z = 0
        me.x, me.y = me.far, self.ground(me) + 1 + closer
        me.shines = 48 if self.darkest > 0.3 else 0        # he brings a little light, so he can always be found
        self.shade.x, self.shade.y, self.shade.z = me.x, me.y - closer + 300, 298
        self.shade.alpha = 0 if self.swims or self.stuck_on or me.z > 30 else 0.45
        head = me.y - me.z
        self.plate.x, self.plate.y = me.x, head - 88
        self.bag.x = me.x
        self.bag.y, self.air.y, self.air.z = head - 62, head - 61, 3
        self.air.wide = max(2, round(46 * self.breath))
        self.air.x = me.x - 23 + self.air.wide / 2
        self.air.color = "#7bd86b" if self.breath > 0.5 else "#f2b23e" if self.breath > LOW else "#ff6b57"
        self.bag.alpha = self.air.alpha = 1 if self.racing and not self.stuck_on else 0
        since = self.time - self.shouted
        self.word.x, self.word.y, self.word.alpha = clamp(me.x, self.camera + 110, self.camera + 530), max(60, head - 116), clamp((self.long - since) * 4, 0, 1)

    def hint(self, dt):
        """The key he needs next hangs over him. What would hold him up comes first, and then when to run and when to let go."""
        me, show = self.thor, self.tip.show
        if self.mouse_down:
            self.hand = "mouse"
        elif self.held("right") or self.held("space") or self.arrows[1]:
            self.hand = "right"
        ready = self.hid >= LOAD or self.breath > 0.85
        self.idle = self.idle + dt if ready and not self.pushes else 0
        if not self.going or self.swims or self.stuck_on or self.tired or self.foot or self.time < self.shouted + self.long:
            return show()
        way, word = self.around()
        if way:
            return show("mouse" if self.hand == "mouse" else way, ("Move " + way) if self.hand == "mouse" else word)
        last, free = me.far > FINISH - 1500, roomy(me.far + 20) and roomy(me.far + 60)
        new = self.good_runs < 4 or self.idle > 2      # after a few good ones he knows it, and it only comes back when he stands still
        if self.pushes:
            if not free or self.breath < LOW and not last and not self.chasing or self.learns and self.breath < 0.55:
                return show(self.hand, "Let go")
            return show()
        if self.chasing or last and not self.leads or last and ready:
            return show(self.hand, "Hold")
        if not free:
            return show()
        if ready and new:
            return show(self.hand, "Hold")
        if not self.ahead and not ready:
            near = [o for o in self.others if o.look and 20 < o.far - me.far < 170 and abs(o.lane - me.lane) >= 17]
            if near:
                up = min(near, key=lambda o: o.far).lane < me.lane
                return show("mouse" if self.hand == "mouse" else "up" if up else "down", "Get behind")
        if new and self.ahead:
            return show(self.hand, "Wait", now=False)
        show()

    def around(self):
        """Up or down when there's a hollow pumpkin or the pond in his way, and what it's good for."""
        me = self.thor
        if POND - 260 < me.far < POND + SHORE - 460 and me.lane < WET + 3:
            return "down", "Stay dry"
        for p in self.pumpkins:
            if p.soft and 10 < p.far - me.far < 260 and abs(p.lane - me.lane) < 15:
                up = p.lane >= me.lane and me.lane > TOP + 14 or p.lane + 15 > BOTTOM
                return "up" if up else "down", "Go around"
        return None, None

    def roomy(self, far):
        return roomy(far)

    def steep(self, far):
        return HILL < far < PEAK

    def wet_at(self, far):
        return POND < far < POND + SHORE

    def ground(self, one):
        return one.lane - self.hills.at(one.far) + self.view

    def show(self, one, dt):
        """Gives her a picture as long as she's on the screen."""
        if not one.look:
            one.look = self.spare.pop() if self.spare else Racer(one.who)
            one.look.who = one.who
        if one.up or one.hop:
            one.up += one.hop * dt
            one.hop -= 900 * dt
            if one.up <= 0:
                one.up = one.hop = 0
        one.look.x, one.look.y, one.look.z = one.far, self.ground(one), one.up - 32
        one.look.legs(one.speed * dt)

    def hide(self, one):
        if one.look:
            one.look.x = -300
            if len(self.spare) < 4:                    # a few wait for the next ones, more of them only make the game slow
                self.spare.append(one.look)
            else:
                one.look.remove()
            one.look = None

    def shout(self, text, good=True):
        """A word that comes along with him, because one that stays where it is would be gone before anybody has read it."""
        self.word.text, self.word.color, self.shouted, self.long = text, "#ffe27a" if good else "#ffb09c", self.time, 1.3 if good else 2
        self.word.pop(1.25)

    def talk(self, who, text, seconds=1.6):
        """Only one of them talks at a time, or nobody can read it."""
        if self.time > self.talks and who:
            self.talks = self.time + seconds + 0.6
            who.say(text, seconds, big=True)

    # ---- the others

    def move_others(self, dt):
        """Everybody runs, and whoever is right in front of him is the one he can hide behind."""
        me, before, left, right, home = self.thor, 0, self.camera - 90, self.camera + 720, 0
        self.leads = sorted([o for o in self.front if not o.off and not o.spot and o.far > me.far], key=lambda o: o.far + (9999 if o is self.she else 0))
        self.ahead, self.wall, self.close, best, last, near = None, None, False, REACH, None, 9999
        for one in self.others:
            if one.off:                                # she's stuck on the giant pumpkin right now, or in the pond
                before += 1 if one.counts and one.far > me.far else 0
                continue
            if one.spot:
                before += 1 if one.counts else 0
                self.comes_in(one, dt)
                continue
            one.speed = pace_at(one.far) + one.mood
            if one.late > 0:
                one.late -= dt
                one.speed *= 0.5
            if self.next_gap > 290 and 0 < one.far - me.far < self.next_gap + 170:
                one.speed *= 0.72                      # when he can't see anybody in front of him, the next ones wait a little
            if me.far > FOOT and self.place > 10 and one.far > me.far:
                one.speed -= 8                         # so close to the top 10, so he gets a fair chance
            if one in self.front:
                one.speed = self.fastest(one, one.far - me.far, dt)
            if self.chasing and self.giant.far < one.far < me.far + 460:
                one.speed += 18
            if last and not roomy(one.far) and 0 < last.far - one.far < 40:
                one.speed = min(one.speed, last.speed - 40)
            one.far += one.speed * dt * (1 if self.time > 0.3 or not dt else 0.4)
            last = one
            if one.far > FINISH:
                self.finishes(one)
            gap = one.far - me.far
            if gap > 0 and one.counts:
                before += 1
                home += (FINISH - one.far) * 3.5 + 120 < FINISH - me.far     # nobody gets past her any more before the finish
                near = min(near, gap)
            if left < one.far < right:
                self.look_out(one, dt)
                self.show(one, dt)
                side = abs(one.lane - me.lane)
                if 0 < gap < best and side < 17:
                    self.ahead, best = one, gap
                if 0 < gap < 190:
                    self.close = True
                if 0 < gap < 30 and side < 11:
                    self.wall = one
            else:
                self.hide(one)
        home += len([o for o in self.others if o.spot and o.counts and o.far > me.far])
        if self.racing and me.far < FINISH - 120:
            self.out_of_reach(*[n + 1 for n, most in enumerate((30, 10, 3)) if home >= most])
        self.next_gap = near if near < 9999 else 0
        return before

    def fastest(self, one, gap, dt):
        """How fast one of the first five is. On the way they stay out of his reach, on the hill they wait, and on the last straight he gets them one by one."""
        me, pace = self.thor, pace_at(one.far) + one.mood
        if gap > 0 and self.place > 20:                # he's far back, so they just run their race
            return pace
        k = self.leads.index(one) if one in self.leads else 0
        if me.far < FOOT + 60:
            room = (76 if me.far > HILL + WIDE else 200 if self.place < 7 else 430) + 42 * k
            if gap < room:                             # when he rests right behind her she keeps her own speed, or the two of them would get faster and faster
                return max(pace, (pace if self.tucked else self.pace) + (room - gap) * 2)
            return pace * 0.55 if gap > room + 90 and (me.far > HILL - 1200 or self.place < 7) else pace
        if gap < 0:                                    # he got past her, and she stays right behind him in case he runs out of breath
            return max(352, self.pace - 40) if one is self.she and gap > -90 else 352
        due = FOOT + FIRST + NEXT * (5 - len(self.leads) + k) - me.far
        if k == 0 and gap < 74:
            if self.fast and one is self.prey:         # he rested behind her and shot out of there, so she can't do anything
                return 330
            if due < 0 and self.pushes:                # she hears him and holds him off as long as she can
                one.kick -= dt
                self.held_up = 0.5
                if one.kick > 0:
                    return clamp(self.pace + (52 - gap) * 4, 330, 640)
            if one.kick < 0:
                if one.look and self.time > one.nextpuff:
                    one.nextpuff = self.time + 0.25
                    breathe(self, one.look, 1)
                return 296
        room = clamp(52 + 0.22 * due, 52 + 46 * k, 200 if one is self.she else 130 + 70 * k)
        return clamp(350 + (room - gap) * 3, 290, 640)

    def makes_room(self, one, dt):
        """Nobody runs right between him and us. She goes behind him, and she gets away from him the shorter way."""
        me, gap, side = self.thor, one.far - self.thor.far, one.lane - self.thor.lane
        if not self.going or side <= 0 or abs(gap) > 42 or self.tucked and one is self.ahead:
            return
        faster = self.pace - one.speed
        one.far += (-130 if faster > 30 else 130 if faster < -30 else 90 if gap > 0 else -90) * dt
        one.lane += (-90 if side < 30 else 60) * dt

    def look_out(self, one, dt):
        """She runs around pumpkins and stays away from the wet side. In the corn there's only one line."""
        self.makes_room(one, dt)
        if not roomy(one.far + 30):
            one.lane += clamp(242 - one.lane, -70 * dt, 70 * dt)
            return
        for p in self.pumpkins:
            if 0 < p.far - one.far < 110 and abs(p.lane - one.lane) < 17 and not p.kicked:
                one.lane += (70 if one.lane >= p.lane else -70) * dt
        if self.wagon and -100 < self.wagon.far - one.far < 200 and one.lane < 246:
            one.lane += 80 * dt
        if POND - 200 < one.far < POND + SHORE and one.lane < WET + 6 and one is not self.she:
            one.lane += 60 * dt
        one.lane = clamp(one.lane, TOP, BOTTOM - 1)

    # ---- him

    def move_thor(self, want, dt):
        me = self.thor
        pushed, self.pushes, pace = self.pushes, False, pace_at(me.far)
        rests = not want and not self.tired and not self.swims and not self.stuck_on
        self.tucked = bool(self.ahead) and rests
        self.hid = self.hid + dt if self.tucked else self.hid if want and not pushed else max(0, self.hid - 2 * dt)
        self.fast, self.held_up = max(0, self.fast - dt), max(0, self.held_up - dt)
        if self.tucked:
            self.last_ahead = self.ahead
        if self.stuck_on > 0:
            return
        if self.swims > 0:
            self.swims = max(0, self.swims - dt)
            speed = 150
            if self.swims == 0:
                self.climb_out()
        elif self.tired > 0:                           # he ran too long, so everybody comes past
            self.tired = max(0, self.tired - dt)
            self.breath = min(0.4, self.breath + 0.2 * dt)
            speed = pace * 0.6
        elif self.foot:
            speed = pace * 0.72
        elif want:
            self.pushes = True
            if not pushed:
                if self.hid >= LOAD:
                    self.good_runs += 1
                    self.shoots()
                else:
                    self.spend(START)
                self.hid = 0
            speed = pace + (30 if self.learns and self.breath <= 0.12 else PUSH) + (SLING if self.fast else 0)
            if me.far < FINISH - 1500 and not self.fast:
                self.spend((0.8 if HILL < me.far < PEAK else 0.27 if self.chasing else 0.4) * dt)
            self.slip(dt)
        elif self.tucked:
            speed = self.ahead.speed + (self.ahead.far - me.far - 44) * 2.5
            self.fill(0.4 * dt)
            if self.hid >= LOAD > self.hid - dt:
                self.sound("mark")
        else:                                          # alone in the wind he falls back a little, but not when somebody's close
            speed = pace + (26 if self.close else -16)
            self.fill((0.24 if self.chasing else 0.11) * dt)
        if self.wall and speed > self.wall.speed:      # there's somebody right in front of him, so he goes around her
            if self.fast < 0.3:
                speed = self.wall.speed
            if want and roomy(me.far):
                me.lane += (200 if self.fast else 110) * (1 if me.lane >= self.wall.lane and me.lane < BOTTOM - 8 or me.lane < TOP + 8 else -1) * dt
        self.steer_him(want, dt)
        self.pace += (speed - self.pace) * min(1, dt * (16 if self.fast else 9))
        me.far += self.pace * dt
        me.angle = 7 if self.fast else 0
        self.where_to_rest()
        if self.time > self.nextpuff and not self.swims:   # big fast clouds when he's tired, small ones when he hides
            self.nextpuff = self.time + 0.3 + 0.55 * self.breath
            breathe(self, me, 0.45 + 0.65 * (1 - self.breath))

    def spend(self, much):
        self.breath -= much * (1 - 0.1 * self.lost_rounds)
        if self.learns:
            self.breath = max(0.12, self.breath)
        if self.breath <= 0:
            self.breath, self.tired, self.pushes = 0, 1.9, False
            self.good_runs = min(self.good_runs, 2)    # so the key comes back
            self.shout("Out of breath! Let go sooner", False)
            self.sound("deny")

    def shoots(self):
        """He was behind somebody long enough, so now he shoots out of there."""
        me = self.thor
        self.fast, self.prey = 0.55, self.last_ahead
        self.sound("whoosh")
        self.shake(2, 0.15)
        y = self.ground(me)
        self.burst("dust", (me.x - 10, y), 7)
        for i in range(6):
            leaf = Actor(random.choice(("maple-leaf", "red-leaf", "yellow-leaf")), me.x - 10, y, layer="air", shadow=False)
            leaf.toss(me.x - random.randint(30, 150), y - random.randint(-10, 50), 0.7, 50)
            leaf.turn(random.randint(-300, 300), 0.7)
            self.after(0.75, leaf.remove)

    def where_to_rest(self):
        """A calm spot on the ground right behind the next one in front of him. When he's in it long enough, it's gold."""
        me, light = self.thor, self.spot_light
        who = self.ahead
        if not who and not self.pushes and not self.swims:
            near = [o for o in self.others if o.look and 20 < o.far - me.far < 170 and abs(o.lane - me.lane) < 40]
            who = min(near, key=lambda o: o.far) if near else None
        want = 0
        if who and not self.pushes and not self.tired:
            light.far, light.lane = who.far - 44, who.lane
            want = 1 if self.tucked else 0.55
        light.picture = "farm_ready" if self.hid >= LOAD else "farm_calm"
        light.alpha += (want - light.alpha) * 0.2
        if light.alpha > 0.05 and getattr(light, "lane", 0):
            light.x, light.y, light.z = light.far, self.ground(light) + 306, 300

    def fill(self, much):
        was, self.breath = self.breath, min(1, self.breath + much)
        if was < 1 <= self.breath:
            self.thor.flash()

    def steer_him(self, want, dt):
        """Up and down, or where the mouse is. Close behind somebody he slides into the right spot by himself."""
        me = self.thor
        if self.swims:
            return
        top, low = (TOP, BOTTOM) if roomy(me.far + 10) else (238, 246)
        if self.wagon and abs(self.wagon.far - me.far) < 96:
            top = 243
        if self.arrows[1]:
            self.by_mouse = False
            me.lane += self.arrows[1] * 160 * dt
        elif self.mouse_moved or self.mouse_down:
            self.by_mouse = True
        near = self.ahead and not want
        up = self.hills.at(me.far) - self.view
        if self.by_mouse and self.mouse and not (near and abs(self.mouse[1] + up - self.ahead.lane) < 22):
            me.lane += clamp(self.mouse[1] + up - me.lane, -160 * dt, 160 * dt)
        elif near and not self.arrows[1]:
            me.lane += clamp(self.ahead.lane - me.lane, -60 * dt, 60 * dt)
        me.lane += clamp(clamp(me.lane, top, low) - me.lane, -200 * dt, 200 * dt)
        me.lane = clamp(me.lane, TOP, BOTTOM)

    def count(self, before):
        """What place he's in. gain counts the ones he passes in the same breath."""
        self.place = before + 1
        if self.place < self.before and self.pushes:
            self.gain += min(4, self.before - self.place)
            self.plate.pop(1.3)
            if self.place < 6 and self.thor.far > FOOT and self.time > self.wild:
                self.wild = self.time + 1.2            # one of the five, and the whole fence goes crazy
                if self.time > self.yelled:
                    self.yelled = self.time + 4
                    self.sound("cheer_stadium")
                for x in (120, 300, 520):
                    self.burst("confetti", (self.camera + x + random.randint(-50, 50), 116), 7)
        elif self.tucked and self.gain:
            if self.gain > 3:
                self.shout("%d in one breath!" % self.gain)
            self.gain = 0
        elif self.tired:
            self.gain = 0
        self.before = self.place
        self.plate.text = ordinal(self.place)
        self.plate.color = "#ff9d8a" if self.tired else "#ffd75e" if self.hid >= LOAD or self.fast else "#ffe9a8" if self.pushes else "#ffffff"

    # ---- pumpkins

    def lose_pumpkins(self):
        """A wagon is on the trail, and at every bump a pumpkin falls off the back of it."""
        self.wagon = wagon = Actor("farm_wagon", 0, 240, far=self.camera + 800, lane=238, shadow=False)
        self.call("Get past the wagon")
        n = 0
        while wagon.far > self.camera - 100 and n < 26:
            n += 1
            for step in range(24):
                wagon.far += 150 / 60
                wagon.x, wagon.y, wagon.z = wagon.far, wagon.lane - self.hills.at(wagon.far) + self.view, 3 if step in (2, 3, 4, 5) else 0
                yield
            if wagon.far < self.camera + 700:
                self.sound("crate")
                self.pumpkin(wagon.far - 80, 234, soft=n % 3 == 0, goes=-random.randint(20, 90), down=random.choice((-12, 12, 30, 50)), high=36, up=60)
        self.wagon = None
        wagon.remove()

    def roll(self, dt):
        me = self.thor
        for p in list(self.pumpkins):
            if p.goes or p.high:
                p.far += p.goes * dt
                p.lane = clamp(p.lane + p.down * dt, TOP + 4, BOTTOM + 2)
                p.angle += p.goes * dt * 4.6
                p.up -= 420 * dt
                p.high = max(0, p.high + p.up * dt)
                if p.high == 0 and p.up < -60:
                    p.up *= -0.45
                elif p.high == 0:
                    p.up = 0
            if p.kicked:
                self.strike(p, dt)
            elif abs(p.far - me.far) < 17 and abs(p.lane - me.lane) < 12 and p.high < 20 and not self.foot and not self.swims and not self.stuck_on:
                if p.soft:
                    self.step_in(p)
                else:
                    self.kick(p)
            if p.far < self.camera - 60 or p.far > self.camera + 1100:
                if p in self.pumpkins:
                    self.pumpkins.remove(p)
                    p.remove()

    def kick(self, p):
        """It rolls right into the people in front, and whoever has to hop over it is slow for a moment."""
        p.kicked, p.hits, p.goes, p.down, p.up = 1.5, [], self.pace + 210, 0, 110
        self.sound("kick")
        self.burst("dust", (p.x, p.y), 4)

    def strike(self, p, dt):
        p.kicked -= dt
        p.goes = max(pace_at(p.far) + 60, p.goes - 60 * dt)
        for one in self.others:
            if one.look and one not in p.hits and abs(one.far - p.far) < 16 and abs(one.lane - p.lane) < 15:
                p.hits.append(one)
                one.hop, one.late = 230, 0.8
                p.up = 60
                self.sound("pins")
                if len(p.hits) == 1 and self.thor.far + 150 < one.far < self.camera + 570:
                    self.talk(one.look, random.choice(("Whoa!", "Who did that?", "Hey!", "Pumpkin!")), 1.4)
                if len(p.hits) == 3:
                    self.float("Strike!", (p.x, p.y - 40), "good")
        if p.kicked <= 0 or len(p.hits) > 3:
            self.breaks(p)

    def breaks(self, p):
        if p in self.pumpkins:
            self.pumpkins.remove(p)
        self.sound("pinata")
        for i in range(5):
            bit = Actor("pumpkin_bit", p.x, p.y, z=8, shadow=False)
            bit.toss(p.x + random.randint(-50, 60), p.y + random.randint(-8, 10), 0.5, 40)
            self.after(1.2, bit.remove)
        p.remove()

    def step_in(self, p):
        """He steps right into it, and it's stuck on his foot for a while."""
        self.pumpkins.remove(p)
        self.foot = p
        p.angle = 0
        self.thor.attach(p, 8, 4)
        self.thor.hops = True
        self.sound("pinata")
        self.shake(3)
        self.shout("You're stuck!", False)
        self.after(1.9, self.shake_off)

    def shake_off(self):
        if not self.foot:
            return
        self.thor.drop(self.foot)
        self.foot, p = None, self.foot
        self.thor.hops = False
        p.x, p.y = self.thor.x, self.ground(self.thor)
        self.breaks(p)
        self.sound("pop")

    # ---- the pond

    def in_the_pond(self):
        """The girl who was in front slipped in, like in 2024. She climbs out right in front of him, and she's still the fastest."""
        she = self.she
        yield self.until(lambda: self.thor.far > POND - 150)
        if she.far < self.thor.far:
            return
        she.far, she.lane, she.off = self.thor.far + 400, TOP - 14, 1
        self.hide(she)
        swims = Actor("farm_swim_1", 0, 0, shadow=False)
        self.sound("splash")
        till, said = self.time + 5, False
        while self.time < till and self.racing and she.far < POND + SHORE - 260:
            she.far += clamp(self.thor.far + 150 - she.far, -40, 60) / 60 + self.pace / 60
            swims.x, swims.y, swims.z = she.far, self.ground(she) + 6 + 2 * math.sin(self.time * 6), 0
            swims.picture = "farm_swim_%d" % (1 + int(self.time * 4) % 2)
            if chance(0.12):
                self.burst("drops", (she.far - 14, self.ground(she) - 6), 3)
            if not said and she.far < self.camera + 555:
                said = True
                self.talk(swims, "It's so cold!", 2)
            yield
        swims.remove()
        self.sound("splash_big")
        she.off, she.lane, she.hop = 0, WET + 14, 260
        self.burst("drops", (she.far, self.ground(she)), 14)
        while self.racing:
            yield 0.3
            if she.look:
                self.burst("drops", she.look, 2)

    def slip(self, dt):
        """Whoever runs hard on the wet side slides right into the pond."""
        me = self.thor
        inside = POND + 60 < me.far < POND + SHORE - 460 and me.lane < WET
        self.wet = self.wet + dt if inside else 0
        if self.wet > 0.3:
            self.wet, self.swims, self.pushes = 0, 2.1, False
            me.lane = TOP - 14
            me.alpha = 0
            self.swimmer = Actor("farm_paddle_1", me.x, 0, shadow=False)
            self.run(self.paddles())
            self.sound("splash_big")
            self.burst("drops", me, 20)
            self.shake(5)
            self.shout("Too close to the pond!", False)

    def paddles(self):
        one = self.swimmer
        while self.swims > 0:
            one.x, one.y, one.z = self.thor.far, self.ground(self.thor) + 7 + 2 * math.sin(self.time * 7), 0
            one.picture = "farm_paddle_%d" % (1 + int(self.time * 5) % 2)
            yield
        one.remove()

    def climb_out(self):
        """Something comes along with him."""
        me = self.thor
        me.alpha, me.lane = 1, WET + 6
        me.z = 0
        me.jump(30, 0.4)
        self.sound("plop")
        self.burst("drops", me, 12)
        self.breath = 0.6
        if not me.carrying:
            me.lift(Actor("duck", shadow=False))

    # ---- the giant one

    def breaks_loose(self):
        me, g = self.thor, self.giant
        while me.far < g.far + 20:
            g.x, g.y = g.far, g.lane - self.hills.at(g.far) + self.view
            yield
        self.sound("rope")
        self.call("What was that?")
        for i in range(40):
            g.x, g.y, g.angle = g.far, g.lane - self.hills.at(g.far) + self.view, 3 * math.sin(i * 1.3)
            yield
        self.chasing, g.up = True, 60
        self.sound("hull")
        for one in self.others:
            if one.look and 0 < one.far - g.far:
                one.hop = random.choice((0, 180, 230))
        self.talk(self.nearest(), "PUMPKIN!", 1.4)

    def nearest(self):
        ahead = [o for o in self.others if o.look and 110 < o.far - self.thor.far < 330]
        return min(ahead, key=lambda o: o.far).look if ahead else None

    def chase(self, dt):
        """It's always right behind him, and the further he gets away, the faster it rolls."""
        me, g = self.thor, self.giant
        gap = me.far - g.far
        speed = clamp(200 + 1.15 * gap, 300, 640)
        g.far += speed * dt
        g.lane += clamp(240 - g.lane, -50 * dt, 50 * dt)
        g.angle += speed * dt / 92 * 57.3
        g.up -= 560 * dt
        g.high += g.up * dt
        if g.high <= 0:                                # every bump throws it up again
            hard = g.up < -90
            g.high, g.up = 0, random.choice((70, 110, 150))
            if hard:
                self.lands()
        g.x, g.y, g.z = g.far, g.lane - self.hills.at(g.far) + self.view + 14, g.high
        for one in self.others:                        # and whoever is under it right now can't be seen
            if one.off and one is not self.she:
                one.rides.alpha = 0 if 40 < (one.rides.side + g.angle) % 360 < 140 else 1
        for one in self.others:
            if one.look and not one.off and abs(one.far - g.far - 62) < 26 and one.far < me.far:
                if g.spins < 3 and one.counts:
                    self.picks_up(one)
                else:
                    one.lane, one.late = TOP - 2, 1.2   # she jumps out of the way
        if gap < 78 and not self.stuck_on and not self.swims and self.caught < 2:
            self.run(self.takes_him())
        if g.far > FOOT + 60:
            self.chasing = False
            self.run(self.boom())

    def lands(self):
        g = self.giant
        self.shake(4, 0.2)
        self.sound("rock")
        self.burst("dust", (g.far - 50, g.y), 4)
        self.burst("dust", (g.far + 50, g.y), 4)
        for one in self.others:
            if one.look and not one.up and abs(one.far - g.far) < 330 and chance(0.4):
                one.hop = 130

    def picks_up(self, one):
        """Whoever is too slow sticks to it and goes around with it."""
        g = self.giant
        g.spins += 1
        one.off = 1
        self.hide(one)
        look = Actor(one.who + "_free", shadow=False)
        turn = -g.angle
        while any(abs((turn - was + 180) % 360 - 180) < 70 for was in g.riders):
            turn += 30
        g.riders.append(turn)
        head = 180 if g.spins == 2 else 0              # one of them went in head first
        look.joint = "middle"
        g.attach(look, 78 * math.cos(math.radians(turn)), 78 * math.sin(math.radians(turn)))     # counted from its middle
        look.angle, look.side = turn + 90 + head, turn
        one.rides = look
        self.sound("pop")

    def takes_him(self):
        """He goes around twice, and then it throws him forward again. Five people get past in the meantime."""
        me, g = self.thor, self.giant
        self.stuck_on, self.caught = 1, self.caught + 1
        me.alpha = 0
        ball = Actor("farm_tuck", shadow=False)
        turn = math.radians(-g.angle)                  # he sticks to the side that's rolling toward him
        g.attach(ball, 84 * math.cos(turn), 84 * math.sin(turn))
        self.sound("pinata")
        self.shake(8)
        self.shout("Around you go!", False)
        till = self.time + 1.3
        while self.time < till and self.chasing:
            me.far = g.far
            yield
        ball.remove()
        me.alpha, self.stuck_on, self.breath, self.tired = 1, 0, 0.8, 0
        for one in sorted((o for o in self.others if o.far < me.far and o.counts and not o.off), key=lambda o: -o.far)[:5]:
            one.far = me.far + random.randint(120, 420)
        me.far += 90
        self.pace = 520
        me.z = 0
        me.jump(80, 0.6)
        self.sound("whoosh")

    def boom(self):
        """At the bottom stands the wagon, and it had pumpkins on it."""
        g, me, x = self.giant, self.thor, self.giant.far
        self.freeze(0.12)
        self.shake(12, 0.7)
        for name in ("pinata", "metal", "crate"):
            self.sound(name)
        for one in self.others:                        # whoever was stuck on it flies as well
            if one.off and one is not self.she:
                one.off, one.far, one.lane, one.hop, one.late = 0, x + random.randint(-20, 120), random.uniform(TOP, 250), 380, 1.2
                one.rides.remove()
        if self.wagon:
            self.wagon.remove()
        self.wagon, g.alpha = None, 0
        self.breath, self.tired = 1, 0
        self.slow(1.3, speed=0.35)
        self.watch = self.time + 1.1
        y = self.ground(g)
        self.burst("smoke", (x, y - 40), 14)
        self.burst("sparks", (x, y - 60), 16)
        flying = []
        for i in range(8):                             # the pieces of the giant one and of the wagon
            one = Actor("farm_piece_%d" % (1 + i % 4) if i < 6 else "farm_trailer", x, y - 20, joint="middle", shadow=False, scale=1)
            one.toss(x + 60 * i - 200 + random.randint(-30, 30), y + random.choice((-30, 10, 26)), random.uniform(1, 1.5), random.randint(90, 190))
            one.turn(random.choice((-1, 1)) * random.randint(200, 500), 1.4)
            flying.append(one)
        for i in range(26):                            # and it rains pumpkins
            one = Actor("farm_small", x, y - 40, shadow=False)
            one.toss(x + random.randint(-260, 620), y + random.randint(-34, 40), random.uniform(0.9, 2.2), random.randint(120, 260))
            one.turn(random.randint(-500, 500), 2)
            flying.append(one)
        lid = Actor("farm_lid", x, y - 60, shadow=False, joint="middle")
        lid.turn(720, 1)
        for step in range(66):
            k = step / 66
            lid.x, lid.y, lid.z = x + (me.x - x) * k, me.y, 66 + me.z + 230 * k * (1 - k) * (1 if k > 0.5 else 1.2)
            yield
        lid.angle = 0
        if not me.gone:
            me.lift(lid)
            me.flash()
            self.sound("pop")
            self.shout("New hat!")
        yield 1.4
        for one in flying:
            if not one.gone:
                self.burst("dust", one, 2)
                one.remove()
        g.remove()

    # ---- the end

    def finishes(self, one):
        """Whoever is in first stands behind the line and yells for the others. There's room for eleven."""
        if not self.places or one.who in self.there:
            return
        self.there.append(one.who)
        one.spot = self.places.pop(0)

    def comes_in(self, one, dt):
        """The last steps to her place, and then she turns around to us."""
        if one.far < one.spot[0]:
            one.speed = 300
            one.far = min(one.spot[0], one.far + one.speed * dt)
            one.lane += clamp(one.spot[1] - one.lane, -120 * dt, 120 * dt)
            self.show(one, dt)
            return
        one.speed, one.lane = 0, one.spot[1]
        if self.cheers > self.time and not one.up and chance(0.06):
            one.hop = random.choice((130, 170, 200))
        self.show(one, dt)
        one.look.picture = one.who + "_front"

    def run_on(self, dt):
        """He's in, and whoever is right behind him comes in too. Nobody else gets on the screen, so the last one has it for himself."""
        for one in self.others:
            if one.spot:
                self.comes_in(one, dt)
            elif one.off:
                continue
            elif self.places and one.counts and FINISH - 1500 < one.far < FINISH - 40 and one.who not in self.there:
                one.far += 420 * dt
                one.speed = 420
                one.lane += clamp(232 - one.lane, -40 * dt, 40 * dt)
                if one.far > self.camera - 80:
                    self.show(one, dt)
                if one.far > FINISH - 60:
                    self.finishes(one)
            elif one.look:
                one.speed = 317
                one.far += 317 * dt
                self.show(one, dt)
                if one.far > self.camera + 740:
                    self.hide(one)
        for p in list(self.pumpkins):
            if p.kicked:
                self.breaks(p)

    def came_in(self):
        """The Shoe goes to whoever won it, and then everybody yells for the last one."""
        me, place, y = self.thor, self.place, 262
        self.racing = self.going = False
        self.cheers = self.time + 99
        for star, most in ((1, 30), (2, 10), (3, 3)):
            if place <= most:
                self.earn(star)
        won = place <= 10
        self.tip.show()
        self.word.alpha = self.bag.alpha = self.air.alpha = 0
        self.plate.alpha = self.spot_light.alpha = 0
        self.call("You're in the top 10!" if won else "You came in %s" % ordinal(place))
        self.banner("%s!" % ordinal(place), "of %d" % self.many, 1.8)
        if won:
            self.sound("cheer_stadium")
        else:
            self.cheer([])
        self.run(self.sky_full())
        cam = FINISH - 330
        for step in range(48):                         # he runs out, and the view stops where the line is
            me.far += (FINISH + 6 - me.far) * 0.09 if me.far > FINISH + 6 else 1
            me.lane += (y - me.lane) * 0.1
            self.camera += (cam - self.camera) * 0.12
            yield
        me.angle = 0
        me.play("cheers", stay=True)
        yield 0.7
        shoe = Actor("shoe", FINISH + 4, TOP - 2, z=150, shadow=False)
        glow = Actor("farm_glow", FINISH + 4, 0, layer="air", shadow=False, alpha=0)
        who = None if won else self.winner()
        at = (me.x, me.y) if won or not who else (who.far, self.ground(who))
        for step in range(50):
            k = step / 50
            shoe.x, shoe.y = FINISH + 4 + (at[0] - FINISH - 4) * k, at[1] + 1
            shoe.z = 150 + (84 - 150) * k + 120 * k * (1 - k)
            glow.x, glow.y, glow.alpha = shoe.x, shoe.y - shoe.z + 44, min(1, k * 2)
            yield
        if won:
            me.lift(shoe)
            glow.y = me.y - 62
        else:
            shoe.z = 74
        self.sound("trophy")
        self.burst("confetti", (at[0], at[1] - 70), 30)
        self.call("The Shoe is ours for a year!" if won else "Sumner keeps The Shoe for a year")
        self.shake(4, 0.3)
        yield 1.6
        yield from self.last_one()
        self.finish("You came in %s!" % ordinal(place), "Bonney Lake has The Shoe for a year." if won else "The top 10 wins The Shoe. Rest behind people more often.")
        while True:
            self.run_on(1 / 60)
            self.look(1 / 60)
            yield

    def winner(self):
        theirs = [o for o in self.others if o.spot and o.who in THEIRS and o.far >= o.spot[0]]
        return theirs[0] if theirs else None

    def sky_full(self):
        """Fireworks over the farm, for whoever comes in."""
        for i in range(12):
            self.run(self.firework(self.camera + random.choice((90, 170, 470, 560)) + random.randint(-40, 40), random.randint(100, 136), "gold" if i % 3 else "teal"))
            if i % 2:
                self.burst("confetti", (self.camera + random.randint(120, 560), 90), 8)
            yield random.uniform(0.5, 0.9)

    def firework(self, x, y, kind):
        one = Actor("farm_%s_1" % kind, x, y, layer="air", shadow=False, shines=40)
        self.sound("firework")
        for n in range(1, 9):
            one.picture, one.shines = "farm_%s_%d" % (kind, n), 130 - 14 * abs(n - 4)
            yield 0.09
        one.remove()

    def last_one(self):
        """He's the last one every time, and nobody goes home before he's in."""
        self.call("And here comes the last one!")
        him = Kid("late", self.camera - 60, 240, 0)
        him.counts, him.speed = False, 125
        shoe = Actor("farm_soft", 0, 0, shadow=False)
        self.show(him, 0)
        him.look.attach(shoe, 8, 34)
        self.sound("runners")
        till = self.time + 6
        while him.far < FINISH - 96 and self.time < till:
            him.far += him.speed / 60
            if not him.up:
                him.hop = 90
            self.show(him, 1 / 60)
            if him.far > FINISH - 230:
                self.talk(him.look, "Did we win?", 2)
            yield
        him.speed = 0
        him.look.picture = "late_front"
        self.cheer([])
        self.burst("confetti", (him.look.x, him.look.y - 60), 26)
        for step in range(70):
            if not him.up:
                him.hop = 190
            self.show(him, 1 / 60)
            him.look.picture = "late_front"
            yield

    def demo(self):
        """Behind the card he's in the middle of it already: he rests behind somebody and runs past her, again and again."""
        me = self.thor
        for i, one in enumerate(self.others):
            one.far, one.wants, one.mood, one.lane = 262 + 104 * i, -9999, 0, (226, 246, 234, 254)[i % 4]
        me.far, self.camera, self.going, self.time = 176, 36, True, 7
        while True:
            yield self.until(lambda: self.hid > LOAD, 2.5)
            self.hold("up" if me.lane > 240 else "down", 0.3)
            yield self.hold("right", 0.9)
