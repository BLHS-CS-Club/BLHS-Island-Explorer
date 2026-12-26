"""The Knight, the Queen and the Dragon. Thor sits in the booth and works the lights, the ropes, the thunder and the curtain."""
import math
import random

from minigame import Actor, Box, Game, Key, Words, clamp, people, pick, pictures

from script import SCENES, read

# who sits in the seats at our school, and who came to Seattle. The grandmother is the knight's
HOME = "girl-braids girl-blond-curls boy-teal-sweater robotics-captain boy-red-hair grandmother boy-knit-hat girl-curls boy-gray-jersey boy-backpack".split()
AWAY = "boy-green-hoodie girl-red-braids track-captain boy-teal-hat sister girl-goggles boy-blond-letterman girl-black-headscarf brother boy-teal-shirt".split()
SEATS = [1, 3, 5, 7, 9, 12, 14, 16, 18, 20]    # one seat is free next to everybody, so nobody's head is in front of another
# on the last night both rows are full. Some have a double in the first row, but always half the theater away
ROW = ("neighbor boy-teal-sweater girl-red-braids cousin boy-blond-letterman judge-man-gray boy-backpack girl-curls track-captain judge-woman "
       "girl-black-headscarf boy-knit-hat girl-braids girl-blue-rain-jacket boy-teal-shirt robotics-captain friend boy-gray-jersey girl-goggles "
       "boy-red-hair judge-woman-green brother").split()
FRONT = {2: "boy-red-hair", 5: "sister", 8: "boy-teal-hat", 11: "grandmother", 14: "girl-blond-curls", 17: "judge-man", 20: "dancer"}
# everybody who watches is on one picture: from behind, looking to the left or to the right, and turned around to the booth
AUDIENCE = HOME + AWAY + [who for who in ROW + sorted(FRONT.values()) if who not in HOME + AWAY]
WAYS = ["north", "north-west", "north-east", "south"]
pictures("audience.png", 50, 72, ["%s-%s" % (who, way) for who in AUDIENCE for way in WAYS], whole=True)

people(["singer", "boy-hoodie", "boy-sweater", "boy-black-hoodie"])
INSIDE = ["boy-letterman", "girl-headscarf", "boy-green-hoodie"]    # who's been under the dragon's cloth for four years

LEFT, RIGHT, FLOOR = 85, 554, 137              # the sides of the stage, and where people stand on it
TURNS = 12                                     # how often he turns the wheel until the curtain is open
STRIP, LINE, FAST = 230, 320, 105              # where the cards slide along, where they get hit, and how far they go in a second
SIT = 209                                      # how low the people in the seats are, so their heads are right under the stage
KEYS = ["left", "up", "down", "right"]
# which switch is where. The theater in Seattle has them in a different order
DESK = {1: ["lights", "ropes", "thunder", "curtain"], 2: ["lights", "ropes", "thunder", "curtain"],
        3: ["thunder", "curtain", "lights", "ropes"], 4: ["lights", "ropes", "thunder", "curtain"]}
# what they do on the last night when they need a switch: the picture, how high it is on the desk, its size, and how far it leans
POSTED = {"lights": ("paper_sun", 289, 1, 0), "thunder": ("cardboard_sword", 289, 1, 0), "ropes": ("boy-black-hoodie", 296, 0.75, 0), "curtain": ("singer", 296, 0.75, 16)}
# the play of every year is another one: its scenes, and what goes wrong in between
SHOWS = {
    1: ["castle", "forest", "dragon", "head_falls", "tape", "crown", "storm", "end"],
    2: ["homecoming", "asking", "parade", "mind_your_head", "slow_dance", "king", "pictures", "party", "midnight"],
    3: ["seattle", "duet", "follow_the_queen", "stuck_curtain", "practice", "big_song", "superior"],
    4: ["last_castle", "last_forest", "last_dragon", "power_out", "last_crown", "last_storm", "last_end"],
}
# what somebody says when the light doesn't come
NO_LIGHT = {"day": "Um. Lights?", "night": "Pretend it's night.", "red": "Pretend that's fire.", "pink": "Pretend it's pink.",
            "dark": "Pretend it's dark.", "flash": "Flash."}
# what the actors do just before a cue
SIGNS = {"thunder": "When he lifts his sword, he wants thunder.", "lights": "When she lifts the sun, she wants lights.",
         "ropes": "When he pulls a rope, you pull yours.", "curtain": "They're ready. Open the curtain."}
# what he could do better next time
TIPS = {"early": "Wait till the card's all the way in the gold box.", "late": "Keep an eye on the card that comes next.",
        "wrong": "Look at the picture before you press.", "sign": "Just watch the sword, the sun and the ropes."}
# the color of every light, and how much of the stage it hides
LIGHTS = {"dark": ("#05070c", 0.9), "day": ("#fff0b0", 0.1), "night": ("#12308a", 0.5), "red": ("#d01c10", 0.36), "pink": ("#ff6fae", 0.3),
          "phones": ("#ffe9b0", 0.34)}
# what hangs on the ropes: the picture, how far across, and how high up
SETS = {
    "castle": [("castle_wall", x, 0) for x in (139, 175, 465, 501)] + [("castle_wall", x, 34) for x in (139, 501)]
    + [("castle_tower", x, 34) for x in (175, 465)] + [("castle_tower", x, 68) for x in (139, 501)],
    "forest": [("tree_trunk", x, z) for x in (140, 270, 372, 502) for z in (0, 34)] + [("tree_top", x, 62) for x in (140, 270, 372, 502)]
    + [("tree_trunk", x, 0) for x in (186, 330, 448)] + [("tree_top", x, 30) for x in (186, 330, 448)],
}


class Show(Game):
    title = {1: "The Knight, the Queen and the Dragon", 2: "The Dragon Goes to Homecoming", 3: "The Dragon Wants to Sing", 4: "The last night"}
    how = {1: "You run the lights, thunder, curtain and castle for a play. Press the key on each card right when it's in the gold box.",
           2: "You run the booth for a new play. Press each card in the gold box, and when two come together, press both keys.",
           3: "You run the booth at the state festival. The switches are in a different order here, so look at the pictures.", 4: "There are no cards tonight. Watch the actors, because they show you when they need thunder, lights or the castle."}
    controls = [("arrows", "the four switches"), ("mouse", "or click on them")]
    goals = {1: (18, 33, 42), 2: (26, 48, 60), 3: (22, 42, 53), 4: (22, 40, 49)}
    called = "the show"
    begins = 0.4                               # how easy it is at the beginning
    scene = {1: "stage", 3: "stage_seattle", 4: "stage"}
    windows = [(LEFT, 7, RIGHT - LEFT, 134), (0, 141, 640, 46)]
    moves = []
    sounds_like = "hall"

    def __init__(self, level=1, **settings):
        if level == 4:
            people(INSIDE)
            self.windows = [Show.windows[0], (-24, 141, 688, 85)]
        Game.__init__(self, level, **settings)

    # ---- what's there at the beginning

    def start(self):
        self.now, self.waiting = 0, True       # the clock of the show, and True while it stands still
        self.cards, self.gags = [], {}
        self.beat = 0.6                        # how long one step takes when they dance
        self.hush = 0                          # the people in the seats don't laugh out loud again before that
        self.hits, self.wrong, self.row, self.hinted = 0, 0, 0, None
        self.job = None                        # what the line on top says while the show goes on
        self.known = []                        # which switches he has found on his own
        self.book, self.cues, end = [], [], 0
        for name in SHOWS[self.level]:
            if name not in SCENES:
                self.book.append((end, "stop", name))
                continue
            lines, seconds = read(name)
            self.cues += [(end + at, who.lower(), what) for at, who, what in lines if who.isupper()]
            self.book += [(end + at, who, what) for at, who, what in lines if not who.isupper()]
            end += seconds
        self.of = len(self.cues) + {1: 5, 2: 6, 3: 12, 4: 9}[self.level]
        self.help = 0                          # how many times the arrow still shows him the switch on the last night
        # 1 when it goes badly for him, 0 when it goes well, and why he lost the ones he lost
        self.ease, self.lost = Show.begins, {}
        self.said = None                       # the sign over the cards
        self.build_desk()
        self.build_stage()
        self.shine(0)
        self.dress()

    def build_desk(self):
        self.ring = Actor("ring", LINE, STRIP + 5, shadow=False, layer="air", alpha=1 if self.level < 4 else 0)
        self.switch, self.legend = {}, []
        for i, kind in enumerate(DESK[self.level]):
            # each switch is on one of the four plates, on the side where Thor has room to stand
            x, side = 80 + 160.5 * i, 1 if i < 2 else -1
            self.switch[kind] = Actor("switch_" + kind, x + 32 * side, 290, clicks=True, shadow=False, kind=kind, key=KEYS[i],
                                      stand=x + 80 * side, plate=x, stuck=0, done=0)
            words = x - (42 if self.level == 4 else 24) * side
            Key(KEYS[i], words, 268)
            Words(kind[0].upper() + kind[1:], words, 285 if self.level == 4 else 292)
            if self.level == 4:
                # and next to every switch there's the sign it belongs to
                name, y, scale, angle = POSTED[kind]
                self.legend.append(Actor(name, x - 9 * side, y, scale=scale, angle=angle, shadow=False))
        self.thor = Actor("thor", LINE, 300, face="north")

    def build_stage(self):
        behind = dict(layer="behind", shadow=False)
        middle, wide, tall = (LEFT + RIGHT) / 2, RIGHT - LEFT, 134
        # what the switches are for when there are no cards
        self.part, self.aiming, self.trying, self.posing, self.dancing = None, False, False, False, False
        self.walking, self.clicked = False, False
        self.turns, self.shot, self.phones = None, None, []
        self.light, self.glow = "dark", Box(middle, 141, wide, tall, "#05070c", alpha=0.9, layer="behind")
        self.white = Box(middle, 141.2, wide, tall, "#ffffff", alpha=0, layer="behind", z=1)
        self.shut, self.closing = 1, 1         # how far the curtain is closed, and where it's going
        # the curtain is one painted piece, many times next to each other. The one in Seattle is purple
        self.cloth = [Actor("curtain" if self.level != 3 else "curtain_purple", 0, 142, z=1, flip=i % 2 == 1, **behind) for i in range(14)]
        self.set, self.pieces = "forest", []
        self.knight = Actor("boy-hoodie", 230, FLOOR, speed=120, **behind)
        self.queen = Actor("singer", 400, FLOOR, speed=120, **behind)
        self.dragon = Actor("boy-sweater", 720, FLOOR, speed=170, **behind)
        self.hand = Actor("boy-black-hoodie", 60, FLOOR, speed=170, **behind)
        self.cast = [self.knight, self.queen, self.dragon, self.hand]
        self.helmet, self.crown = Actor("paper_helmet", scale=1.4, **behind), Actor("paper_crown", **behind)
        self.crown_on, self.stood = self.dragon if self.level in (1, 4) else self.queen, self.knight.x
        self.sword, self.sun = Actor("cardboard_sword", up=0, **behind), Actor("paper_sun", up=0, **behind)
        self.head, self.head_on = Actor("dragon_head", scale=1.3, **behind), True
        self.body = [Actor(name, 760, FLOOR - 1, hops=True, **behind) for name in ("dragon_body", "dragon_body", "dragon_tail")]
        # these come down on strings, and they hang in front of the colored light so they stay bright
        self.moon, self.cloud = Actor("paper_moon", 345, 141.5, z=140, **behind), Actor("storm_cloud", 255, 141.6, z=140, **behind)
        self.cloudy = 0                        # until when the cloud stays down
        self.crowd, self.doubles = [], []
        self.star, self.turning = self.queen, 0        # who they're looking at, and when the next one of them turns his head
        Actor("seat_row_seattle" if self.level == 3 else "seat_row", 320, 217, z=23, **behind)
        self.house, self.dim, self.dusk, self.strings = [], 0, 0, []
        if self.level == 4:
            return self.fill_the_house()
        for name, seat in zip(AWAY if self.level == 3 else HOME, SEATS):
            self.sit(name, 20 + 29.5 * seat)

    def sit(self, name, x, down=0):
        """Somebody in a seat. The second row is further down, and at the walls they sit lower, because there's no stage over them."""
        low = SIT + down if down or LEFT < x < RIGHT else SIT + 3
        self.crowd.append(Actor(name + "-north", x, low, low=low, name=name, way="north", layer="behind", shadow=False))
        return self.crowd[-1]

    def turn(self, who, way):
        who.way, who.picture = way, "%s-%s" % (who.name, way)

    def fill_the_house(self):
        """The last night: two full rows, lights over the stage, and a dark theater as soon as the curtain is open."""
        behind = dict(layer="behind", shadow=False)
        for seat in range(22):
            name = FRONT.get(seat) or ROW[(seat + 11) % 22]
            who = self.sit(name, 20 + 29.5 * seat)
            if name in ROW:
                self.doubles.append(who)
        # the second row sits where the strip for the cards is in the other years, half a seat further to the left
        Actor("floor_row", 320, 226, **behind)
        for seat, name in enumerate(ROW):
            self.sit(name, 5 + 29.5 * seat, 39)
        # the rows go on past the walls, so on a wide screen the ones at the ends have a seat in front of them too
        for x, y in ((910, 217), (-285, 256), (305, 256), (895, 256)):
            Actor("seat_row", x, y, z=23, **behind)
        self.strings = [Actor("string_lights", x, 141.8, z=112, **behind) for x in (202, 437)]
        # how dark it gets there: the walls, over the stage, both rows, and the desk. The stage itself stays bright
        dark = [(30.5, 141, 109, 183, 0.62), (609, 141, 110, 183, 0.62), (319.5, 7, 469, 49, 0.62), (320, 226, 688, 61, 0.5), (320, 342, 688, 116, 0.34)]
        # over the first row it gets darker bit by bit, or they'd have a line across their heads
        dark += [(320, 144 + 3 * n, 688, 3, 0.3 + 0.025 * n) for n in range(8)]
        for x, y, wide, tall, much in dark:
            self.house.append((Box(x, y, wide, tall, "#05070c", alpha=0, layer="floor"), much))

    def demo(self):
        while True:
            card = next((c for c in self.cards if c.at - self.now < 0.05), None)
            if card:
                yield 0.6 if self.waiting else 0
                yield self.tap(self.switch[card.kind].key)
            yield

    # ---- the story of the evening

    def play(self):
        if self.level == 1:
            yield from self.first_four()
        elif self.level == 2:
            self.banner("The Dragon Goes to Homecoming", "A new play by Drama Club", 2.4)
        elif self.level == 3:
            self.banner("The Dragon Wants to Sing", "State festival, Seattle Convention Center", 2.4)
        else:
            yield from self.first_signs()
        self.waiting = False
        while self.book:
            at, who, what = self.book[0]
            if self.now < at:
                yield
                continue
            self.book.pop(0)
            if who == "beat":
                self.beat = what
            elif who == "stop":
                self.waiting, self.job = True, None
                self.call()
                yield from getattr(self, what)()
                self.waiting = False
            else:
                for name in ("knight", "queen", "dragon") if who == "everybody" else [who]:
                    self.act(getattr(self, name), what)
        yield self.until(lambda: not self.cards, 2)
        for card in list(self.cards):
            self.miss(card)
        yield from self.bows()

    def first_four(self):
        """The first four cues wait for him, and only one switch is the right one."""
        yield from self.wait_for("curtain", "open", "They're ready. Open the curtain.")
        self.knight.say("Psst! Lights!", None)
        yield from self.wait_for("lights", "day", "Turn on the lights.")
        self.knight.hush()
        self.queen.say("Where's my castle?", None)
        yield from self.wait_for("ropes", "", "Pull the ropes. That's the castle.")
        self.queen.say("That's better. A dragon took my crown!", 3)
        yield 1.2
        self.knight.say("How big is he?", None)
        yield from self.wait_for("thunder", "", "Now the thunder.")
        self.queen.say("That big.", 2)
        yield 0.8
        self.knight.say("Okay. That's pretty big.", 3)
        yield 0.2

    def first_signs(self):
        """On the last night there are no cards. The actors wait for him until he has found the switch for every sign."""
        yield self.banner("The last night", "It's sold out.", 1.8)
        yield from self.wait_for("curtain", "open", SIGNS["curtain"])
        self.knight.say("Psst! Lights!", 2)
        yield from self.wait_for("lights", "day", SIGNS["lights"])
        self.queen.say("Where's my castle?", 2)
        yield from self.wait_for("ropes", "", SIGNS["ropes"])
        self.queen.say("He took my crown again!", 2.4)
        yield 0.7
        yield from self.wait_for("thunder", "", SIGNS["thunder"])
        self.knight.say("I think he heard you.", 2)
        yield 0.3

    def wait_for(self, kind, what, say, seconds=16):
        """One card that stands on the line until he does it. After a while somebody backstage does it for him."""
        self.call(say)
        card, end = self.add_card(kind, what, self.now), self.time + seconds
        card.signed = True
        self.hint(kind)
        while card in self.cards and self.time < end:
            self.give_sign(kind)
            yield self.until(lambda: card not in self.cards, 2.2 if self.level == 4 else seconds)
        if card in self.cards:
            self.miss(card)
        else:
            self.hint()
        self.call()
        # on the last night the next sign takes a moment by itself
        yield 0.9 if self.level < 4 else 0.4

    def head_falls(self):
        self.head_on = False
        self.head.toss(self.dragon.x + 46, FLOOR + 2, 0.6, 40)
        self.sound("pinata")
        yield 0.7
        self.sound("drop")
        self.sound("gasp")
        self.laugh()
        self.dragon.say("Um. Hi.", 3)
        yield from self.wait_for("curtain", "shut", "His head fell off. Close the curtain!", 6)
        yield 1
        self.call("They're taping it back on. Open it again when the helper is gone.")
        self.after(6.6, self.call)
        self.head_on, self.head.flip = True, True

    def mind_your_head(self):
        """The castle comes down in three parts, and somebody is walking around right under it."""
        self.light = "day"
        self.do_ropes_away()
        self.set, hand, self.star = "castle", self.hand, self.hand
        self.call("The castle comes down in three parts. Don't drop it on him.")
        self.knight.go_to(144, FLOOR)
        self.queen.go_to(496, FLOOR)
        self.dragon.go_to(720, FLOOR)
        for x in (210, 320, 430):
            # of course he walks to the one spot where he shouldn't be
            yield hand.go_to(x, FLOOR)
            part = [Actor(name, x, FLOOR - 12, z=z + 100, home=z, layer="behind", shadow=False)
                    for name, z in (("castle_wall", 0), ("castle_tower", 38))]
            for p in part:
                self.run(self.lower(p, p.home + 60))
            self.pieces += part
            self.part = (x, part)
            walk = self.run(self.wander(hand, x))
            self.hint("ropes")
            yield self.until(lambda: not self.part, 7)
            self.hint()
            if self.part:
                self.run(self.land(part))
                self.part = None
            self.cancel(walk)
            yield 0.5
        self.call()
        hand.say("Was that the castle?", 2)
        yield 1
        hand.go_to(60, FLOOR)
        self.dragon.go_to(330, FLOOR)

    def wander(self, who, x):
        """Walks up and down under the next part and stops there to do something else."""
        lines = pick(["My shoe's untied.", "We had class up here once.", "Where's my tape?", "Is that gum?"], 4)
        while True:
            who.say(lines[0], 1.4)
            lines.append(lines.pop(0))
            yield random.random() + 0.7
            yield who.go_to(x + random.choice([-1, 1]) * random.randint(56, 80), FLOOR)
            yield random.random() * 0.4 + 0.4 + 0.6 * self.ease
            yield who.go_to(x, FLOOR)

    def lower(self, p, to):
        while p.z > to and self.part:
            p.z = max(to, p.z - 160 * self.dt)
            yield

    def land(self, part):
        for p in part:
            p.glide(p.x, p.y, 0.1)
        for high in (52, 38, 18, 0):
            for p in part:
                p.z = p.home + high
            yield 0.04
        self.sound("crate")
        self.shake(3)
        self.burst("dust", (part[0].x, FLOOR), 12)

    def drop_part(self):
        """He let go of the rope, so the part that's hanging there comes down."""
        x, part = self.part
        if abs(self.hand.x - x) > 34:
            self.part = None
            self.point_for(x, FLOOR - 40)
            self.run(self.land(part))
        else:
            self.cost(self.switch["ropes"], "Right on his head")
            self.sound("pinata")
            self.hand.flash("#ff8080")
            self.hand.hop(20)
            self.hand.say("Ow! I'm standing here!", 1.6)
            self.burst("stars", self.hand, 10)
            self.laugh()

    def pictures(self):
        """Homecoming pictures. There are no cards for those, so he listens to the queen and turns on the flash himself."""
        self.light = "day"
        for who, x in ((self.knight, 236), (self.queen, 316), (self.dragon, 396)):
            who.go_to(x, FLOOR)
        self.call("They want pictures. Turn on the lights when the queen says cheese.")
        yield 1
        self.queen.face = "south"
        self.hint("lights")
        yield from self.count([(self.queen, "Three!"), (self.queen, "Two!"), (self.queen, "One!"), (self.queen, "Cheese!")], 0.75)
        self.dragon.say("I think I blinked.", 1.5)
        self.head.flip = not self.head.flip
        yield 1.4
        # the dragon can't wait
        yield from self.count([(self.queen, "Three!"), (self.queen, "Two!"), (self.dragon, "Cheese!"), (self.queen, "Not yet!"), (self.queen, "One!"),
                               (self.queen, "Cheese!")], 0.65)
        self.call("One more. Turn on the lights when they jump.")
        yield 0.6
        self.posing, self.shot = True, None
        for i in range(5):
            if self.shot is None:
                self.up = self.time
                for who in (self.knight, self.queen, self.dragon):
                    self.bounce(who, 44, 0.6)
                self.sound("whoosh")
                yield self.until(lambda: self.shot, 1.2)
        yield from self.develop(self.shot is not None and 0.08 < self.shot - self.up < 0.62)
        self.queen.face = None
        self.hint()
        self.call()

    def count(self, words, seconds):
        """They count to the picture, and the last word is the right moment."""
        self.posing, self.shot = True, None
        for who, word in words:
            if self.shot is None:
                who.say(word, seconds)
                self.sound("tap")
                moment = self.time
                yield self.until(lambda: self.shot, 1 if (who, word) == words[-1] else seconds)
        yield from self.develop(self.shot is not None and (who, word) == words[-1] and self.shot >= moment)

    def develop(self, good):
        """The picture comes out, and it's a nice one or it isn't."""
        self.posing = False
        self.sound("shutter")
        self.white.alpha = 1
        frame = Box(346, 141.5, 380, 126, None, line="#ffffff", layer="behind", z=3)
        if good:
            self.point_for(346, FLOOR - 70)
            self.queen.say(random.choice(["Send me that one.", "Oh, that's cute.", "Okay, we look good."]), 1.4)
        else:
            self.row = 0
            random.choice([self.knight, self.queen, self.dragon]).say(random.choice(["I wasn't ready.", "Can we do that again?", "That's just my foot."]), 1.4)
            self.laugh()
        yield 1.5
        frame.remove()

    def follow_the_queen(self):
        """He gets the spotlight for one song. She only sings while she's in it."""
        self.light = "day"
        self.dragon.go_to(720, FLOOR)
        self.knight.go_to(140, FLOOR)
        self.call("You've got the spotlight. Keep it on the queen.")
        self.aim = 400
        dark = [Box(0, 141.3, 440, 134, "#05070c", alpha=0.88, layer="behind", z=1) for _ in range(2)]
        beam = Box(0, 141.3, 96, 134, "#fff0b0", alpha=0.16, layer="behind", z=1)
        keys = Words("[left] [right] or the mouse moves the light", LINE, STRIP - 4, size=2, plate=True, layer="air")
        self.aiming, self.ring.alpha, self.star = True, 0, self.queen
        began = self.time
        walk = self.run(self.stroll())
        part, lit, count, mouse = 0, 0, 0, self.mouse
        while self.time < began + 19.6:
            self.aim += 260 * self.dt * (self.held("right") - self.held("left"))
            if self.mouse and self.mouse != mouse:
                mouse = self.mouse
                self.aim += clamp(mouse[0] - self.aim, -500 * self.dt, 500 * self.dt)
            self.aim = clamp(self.aim, LEFT + 30, RIGHT - 30)
            dark[0].x, beam.x, dark[1].x = self.aim - 268, self.aim, self.aim + 268
            inside = abs(self.queen.x - self.aim) < 50
            if inside and not self.queen.bubble:
                self.queen.say(random.choice(["La la la!", "Laaaa!"]), 1)
            elif not inside and self.queen.bubble and self.queen.bubble[0][:2] == "La":
                self.queen.say("Hello? I'm over here.", 1.5)
            lit += inside
            count += 1
            if self.time >= began + 2.45 * (part + 1) - 0.08:
                part += 1
                if lit > count * 0.55:
                    self.point_for(self.queen.x, FLOOR - 60)
                lit = count = 0
            yield
        self.cancel(walk)
        self.aiming, self.ring.alpha = False, 1
        for thing in dark + [beam, keys]:
            thing.remove()
        self.queen.hush()
        self.call()
        self.after(1.8, self.sound, "laugh")
        self.queen.go_to(470, FLOOR)
        self.knight.go_to(150, FLOOR)
        self.dragon.go_to(300, FLOOR)
        self.after(1, self.dragon.say, "Can I have one of those?", 2.4)
        yield 1

    def stuck_curtain(self):
        """The curtain in Seattle gets stuck, so he has to turn the wheel himself."""
        yield from self.wait_for("curtain", "shut", "The next scene is in the forest. Close the curtain.", 6)
        self.do_ropes()
        yield 1
        self.queen.say("Hello? It's stuck.", 3)
        self.call("The curtain's stuck. Turn the wheel as fast as you can!")
        self.hint("curtain")
        self.turns = 0
        yield self.until(lambda: self.turns >= TURNS, 10)
        self.turns = None
        self.queen.hush()
        self.hint()
        self.call()
        self.closing = 0
        self.knight.say("Thank you, booth!", 1.8)
        yield 0.8

    def stroll(self):
        """The queen walks around while she sings, faster and faster, and the knight wants to be seen too."""
        self.queen.speed = 70
        while True:
            yield self.queen.go_to(random.choice([x for x in (150, 240, 320, 400, 490) if abs(x - self.queen.x) > 60]), FLOOR)
            self.queen.speed = min(150, self.queen.speed + 12)
            yield random.random() * 0.7 + 0.2
            if random.random() < 0.3:
                self.knight.go_to(clamp(self.queen.x + random.choice([-40, 40]), 130, 510), FLOOR)
                self.knight.say("Hi, Mom!", 1.6)

    def power_out(self):
        """The power goes out, and the people in the theater turn on the lights on their phones."""
        self.sound("breaker")
        self.light, self.glow.alpha, self.dim, self.dusk = "dark", 0.93, 1.35, 1.35
        self.string_lights(False)
        self.after(0.3, self.sound, "gasp")
        with_phones = pick(self.crowd, 24)
        self.phoning = with_phones[:4]
        self.tried, self.trying = [], True
        self.dragon.say("Is that supposed to happen?", 2.4)
        self.call("The power's out. Try all four switches.")
        self.after(1.6, self.queen.say, "Nobody move.", 2.4)
        yield self.until(lambda: len(self.tried) == 4, 12)
        self.trying = False
        self.call("They're turning on their phones.")
        self.light = "phones"
        self.sound("groan")
        for who in with_phones[4:]:
            self.hold_up_phone(who)
            yield 0.05
        self.queen.say("That's so pretty.", 2)
        self.dragon.go_to(300, FLOOR)
        yield 1.2
        yield from self.wait_for("lights", "day", "Power's back. Turn on the lights.", 8)
        self.dusk = 1
        self.string_lights()
        for phone in self.phones:
            self.after(random.random() * 2, phone.remove)

    def hold_up_phone(self, who):
        self.phones.append(Actor("phone", who.x + 23, who.low - 43, shadow=False, layer="air"))

    def string_lights(self, on=True):
        for lights in self.strings:
            lights.tint = None if on else "#3c3e4a"

    def bows(self):
        self.waiting = True
        self.call()
        yield 0.6
        yield self.until(lambda: not self.gags, 4)
        self.hint()
        # on the last night there's a gap in the middle of the line, and it's for Thor
        for x, who in zip((150, 300, 372, 440) if self.level < 4 else (137, 189, 241, 345), (self.hand, self.knight, self.queen, self.dragon)):
            who.stop()
            who.hush()
            who.x, who.y = x, FLOOR
        self.do_lights("day")
        self.do_curtain("open")
        self.dusk = 0
        self.cheer([])                                 # nobody jumps, you only hear them
        self.burst("confetti", (320, 40), 50)
        self.dancing = True                    # nothing can go wrong any more, so from now on he can press anything
        self.call("They're bowing. Press whatever you want.")
        for who in self.cast:
            self.run(self.bow(who))
        for i in range(8):
            self.jump(4, 14)
            self.throw_flower()
            yield 0.3
        self.queen.say("And thank you to the booth!", 3)
        for who in self.crowd:
            if who not in self.doubles:
                self.turn(who, "south")
        self.sound("cheer_gym")
        if self.level == 4:
            yield from self.come_down()
        # everybody has bowed, and then they all dance one more time, like the cast of Mamma Mia! did
        self.call("One more time. Press whatever you want.")
        began, beat, places = self.time, 0, {who: who.x for who in self.cast}
        while beat < (12 if self.level < 3 else 20):
            if self.time >= began + 0.4 * beat:
                beat += 1
                for who in self.cast:
                    who.glide(places[who] + (6 if beat % 2 else -6), FLOOR, 0.2)
                    self.bounce(who, 10)
                self.jump(12, 12, 0, self.crowd[beat % 2::2])
                self.bounce(self.thor, 12)
            yield
        self.dancing = False
        # after a bad evening the next one starts easier
        Show.begins = 0.8 if self.score < self.goals[1] else 0.4
        best = self.level == 3 and self.score >= self.goals[2]
        told = "You hit %d of %d cues" % (self.hits, self.of)
        if self.wrong > 1 and self.score < self.goals[2]:
            # each of those took a point away, and without this line nobody knows where the third star went
            told += ", but you pressed %d times when nobody asked" % self.wrong
        self.finish("Superior!" if best else "The show's over", told + ".", self.advice())

    def throw_flower(self):
        who = random.choice(self.crowd)
        # they land on their side, or it looks like they grow there
        flower = Actor("flower", who.x, who.low - 49, angle=random.choice([-100, -80, 75, 105]), layer="air", shadow=False)
        flower.toss(random.randint(140, 500), FLOOR + random.randint(-1, 7), 0.8, 70)

    def advice(self):
        """One sentence about what cost him the most."""
        if self.score >= self.goals[2]:
            return "You barely missed anything."
        if not self.lost:
            return "That was pretty close."
        why = max(self.lost, key=lambda w: self.lost[w])
        return TIPS["sign" if self.level == 4 else why]

    def come_down(self):
        """On the very last night they call him down out of the booth, and then he walks out on the stage himself."""
        self.queen.say("Thor! Come down here!", 3)
        self.dancing, self.walking = False, True
        self.run(self.lift_the_cloth())
        self.thor.speed = 420
        yield self.thor.go_to(700, 300)
        for thing in self.legend + [self.thor]:
            thing.remove()
        self.thor = Actor("thor", 100, FLOOR + 1, speed=130, layer="behind", shadow=False)
        self.thor.face = "east"
        self.do_lights("day")
        self.call("Everybody's waiting. Walk out there.")
        self.star = self.thor
        keys = Words("[right] or a click on the stage", LINE, 286, size=2, plate=True, layer="air")
        walk, end, passed = None, self.time + 6, []
        for who in self.crowd:
            self.after(random.random(), self.turn, who, "north")
        while self.thor.x < 293:
            for who in (self.hand, self.knight, self.queen):
                if self.thor.x > who.x - 12 and who not in passed:
                    passed.append(who)
                    self.bounce(who)
            if self.held("right") or self.clicked or self.time > end:
                walk = walk or self.thor.go_to(293, FLOOR + 1)
            elif walk:
                self.thor.stop()
                walk = None
            yield
        keys.remove()
        self.call()
        self.thor.face = "south"
        self.dragon.say("Here. You wear it tonight.", 3)
        self.sound("aww")
        yield 0.8
        self.crown_on = self.thor
        self.sound("paper")
        self.burst("stars", (self.thor.x, FLOOR - 80), 14)
        self.cast.append(self.thor)
        self.walking, self.dancing = False, True
        yield 0.6
        # the last bow of the last night, everybody in one line, and everybody throws flowers
        self.call("Last bow, everybody together.")
        self.cheer([])                                 # nobody jumps, you only hear them
        for who in self.cast:
            self.run(self.bow(who))
        for i in range(14):
            self.throw_flower()
            if i % 5 == 0:
                self.jump(4, 14)
            yield 0.12

    def lift_the_cloth(self):
        """The dragon's cloth goes up on the ropes, and three people come out who've been under there for four years."""
        cloth, self.body = self.body, []
        inside = [Actor(name, part.x, FLOOR - 1.5, speed=120, layer="behind", shadow=False) for name, part in zip(INSIDE, cloth)]
        for part in cloth:
            part.home = part.z
        self.sound("rope")
        self.run(self.fly(cloth, 0, 150, True))
        yield 0.45
        for i, who in enumerate(inside):
            who.go_to(397 + 52 * i, FLOOR)
            who.hop()
        self.cast += inside
        yield 0.8
        for who in inside:
            who.face = "south"

    # ---- what the actors do

    def act(self, who, line):
        """One line of the script, like "says Never mind." or "goes 200"."""
        what, _, rest = line.partition(" ")
        self.star = who
        if what == "says":
            who.say(rest, clamp(len(rest) / 12, 1.6, 3.2))
        elif what in ("goes", "comes"):
            who.go_to(int(rest), who.y)
        elif what == "sneaks":
            who.x = 580
            who.go_to(494, who.y)
        elif what == "steals":
            self.run(self.steal(who))
        elif what == "sleeps":
            who.say("Zzz", 6)
            self.sound("purr")
        elif what == "wakes":
            self.bounce(who, 24)
            self.sound("burner")
        elif what == "sings":
            who.say("LA LA LAAA!" if who is self.dragon else "La la la, la la laaa!", 4)
        elif what == "dances":
            self.run(self.sway(who, int(rest)))
        elif what == "crowned":
            self.crown_on = who
            self.sound("paper")
            self.after(0.4, self.sound, "aww")
            self.burst("stars", (who.x, FLOOR - 80), 14)
        elif what == "waits":
            self.sound("drumroll")
        elif what == "tapes":
            self.sound("tape")
        elif what == "waves":
            who.say("Hi, Mom!", 1.8)
            self.run(self.lift(self.sword, 0.6))
        elif what == "yawns":
            who.say("*yawn*", 1.8)
            self.run(self.lift(self.sun, 0.6))

    def sway(self, who, beats):
        """Dances on the spot, one step for every beat."""
        end, side = self.time + beats * self.beat, 1
        while self.time < end:
            then, side = self.time + self.beat, -side
            who.angle = 7 * side
            self.bounce(who, 8)
            yield self.until(lambda: self.time >= then, 1)
        who.angle = 0

    def steal(self, who):
        """The dragon is asleep, so the queen takes her crown back."""
        yield who.go_to(self.dragon.x + 30, FLOOR)
        self.crown_on = who
        self.sound("paper")
        yield 0.4
        who.go_to(470, FLOOR)

    def dress(self):
        """Hats, props and the dragon's body go where their people go."""
        knight = self.knight
        going, self.stood = knight.x - self.stood, knight.x
        # he looks where he walks, and when he stands still he looks at the middle of the stage
        way = -1 if (going < 0 if abs(going) > 0.1 else knight.x > 320) else 1
        knight.face, self.helmet.flip = "south-east" if way > 0 else "south-west", way < 0
        self.sword.angle, self.sword.flip = way * (100 - 100 * self.sword.up), way < 0
        for thing, who, side in ((self.sword, knight, 17 * way), (self.sun, self.queen, -17)):
            # when it's a sign on the last night it's in front of the light, so he can see it in the dark too
            bright = 3.4 if self.level == 4 and thing.up > 0.9 else 0
            thing.x, thing.y, thing.z = who.x + side, who.y + 1 + bright, 8 + 34 * thing.up + bright
        self.wear(self.helmet, knight, -3 * way, 29)
        if self.head_on:
            self.wear(self.head, self.dragon, 0, 22)
        self.wear(self.crown, self.crown_on, 0, 64 if self.crown_on is self.dragon else 56)
        last = self.dragon
        for part in self.body:
            part.x += clamp(last.x + 34 - part.x, -4, 4)
            last = part

    def wear(self, hat, who, side, high):
        lean = math.radians(who.angle)
        hat.x, hat.y, hat.z, hat.angle = who.x + side + high * math.sin(lean), who.y + 2 + (hat is self.crown), high * math.cos(lean), who.angle

    def bounce(self, who, high=14, seconds=0.3):
        """Somebody hops, and everything they have on hops with them."""
        on = {self.helmet: self.knight, self.sword: self.knight, self.sun: self.queen, self.crown: self.crown_on, self.head: self.dragon}
        for thing in [who] + [hat for hat in on if on[hat] is who]:
            thing.hop(high, seconds)

    def laugh(self):
        self.jump(5, 14, 0.5)
        if self.time > self.hush:
            self.hush = self.time + 20
            self.after(0.4, self.sound, "laugh")
        for who in pick(self.crowd, 2):
            who.say(random.choice(["Ha!", "Ha ha!"]), 0.9)

    def jump(self, low, high, late=0, who=None):
        """The people in the seats jump up. The ones at the walls only a little, because there's no room over their heads."""
        for one in who or self.crowd:
            self.after(random.random() * late, one.hop, random.randint(low, high) if LEFT < one.x < RIGHT else 3)

    def watch(self):
        """One after the other the people in the seats turn their heads to whoever is doing something."""
        if self.time > self.turning:
            self.turning = self.time + 0.12
            who, x = random.choice(self.crowd), self.star.x
            if who.way != "south":
                self.turn(who, "north-west" if x < who.x - 80 else "north-east" if x > who.x + 80 else "north")

    def duck(self):
        """Fire! Everybody gets down behind the seats for a moment."""
        for who in self.crowd:
            who.glide(who.x, who.low + 7, 0.15)
        yield 0.9
        for who in self.crowd:
            who.glide(who.x, who.low, 0.3)

    # ---- the cards

    def say_job(self):
        """In the beginning it says what he has to do, and after that how many cues he has hit."""
        job = "You hit %d of %d cues" % (self.hits, self.of)
        if self.now < 9:
            job = "Watch the sword, the sun and the ropes" if self.level == 4 else "Press when a card is in the gold box"
        if job != self.job:
            self.job = job
            self.call(job)

    def update(self, dt):
        if not self.waiting:
            self.now += dt
            self.say_job()
        stop = next((at for at, who, _ in self.book if who == "stop"), 999)
        while self.cues and self.cues[0][0] < min(stop, self.now + 3.3) and not self.waiting:
            at, kind, what = self.cues.pop(0)
            self.add_card(kind, what, at)
        for card in list(self.cards):
            left = card.at - self.now
            x = LINE + card.side * (23 * card.pair + left * FAST)
            card.x += (x - card.x) * 0.2 if abs(x - card.x) > 4 else x - card.x
            card.key.x = card.x
            if left < (0.6 if self.level < 4 else 0) and not card.signed:
                card.signed = True
                self.give_sign(card.kind)
            if left < -max(card.late, self.near()):
                self.miss(card)
        self.watch()
        card = self.cards[0] if self.cards else None
        if self.level == 3 and card and not card.shown and card.kind not in self.known:
            card.shown = True
            self.hint(card.kind)
        self.shine(dt)
        self.dress()

    def add_card(self, kind, what, at):
        """The second of two cards that come together slides in from the left."""
        twin = next((c for c in self.cards if c.at == at), None)
        card = Actor("card_" + kind, -60 if twin else 700, STRIP - 1, shadow=False, layer="air", kind=kind, what=what, at=at, late=0,
                     side=-1 if twin else 1, pair=1 if twin else 0, signed=False, shown=False)
        if twin:
            twin.pair = 1
        card.key = Key(self.switch[kind].key, 700, STRIP + 4, layer="air", alpha=1 if self.level < 3 else 0)
        if self.level == 4:
            # there's only the sign, so he gets longer
            card.late = 1.5 + 0.9 * self.ease
            card.alpha = 0
        self.cards.append(card)
        return card

    def drop_card(self, card):
        self.cards.remove(card)
        card.key.remove()
        card.remove()

    def hint(self, kind=None, gone=None):
        """Hangs the arrow over a switch. With gone it only goes away when it hangs there."""
        if gone in (None, self.hinted):
            self.hinted = kind
            self.point(self.switch[kind] if kind else None)

    def give_sign(self, kind):
        """What the actors do just before a cue. On the last night there's nothing else to go by."""
        if self.level == 4 and self.help:
            self.help -= 1
            self.hint(kind)
        if kind == "thunder":
            self.run(self.lift(self.sword))
        elif kind == "lights":
            self.run(self.lift(self.sun))
        elif kind == "ropes":
            self.run(self.pull_rope())
        elif self.closing:
            self.sound("knock")
            self.queen.say("We're ready!", 1.6)
        elif not self.waiting:
            for who in self.cast:
                self.run(self.bow(who))

    def bow(self, who):
        for angle in (8, 16, 22):
            who.angle = angle
            yield 0.04
        yield 0.8
        who.angle = 0

    def lift(self, thing, high=1):
        for up in (0.4, 0.8, 1):
            thing.up = up * high
            yield 0.04
        yield 0.7 if self.level < 4 else 1.1
        thing.up = 0

    def pull_rope(self):
        yield self.hand.go_to(146, FLOOR)
        for i in range(3):
            self.hand.hop(8)
            yield 0.3
        self.hand.go_to(60, FLOOR)

    # ---- the switches

    def press(self, key):
        if self.aiming or self.walking:
            return
        for s in self.switch.values():
            if s.key == key:
                self.pull(s)

    def click(self, x, y, thing):
        self.clicked = self.walking
        if self.aiming or self.walking:
            return
        # the whole plate counts, because he might click on the word or the picture next to the switch
        for s in self.switch.values():
            if thing == s or abs(x - s.plate) < 72 and abs(y - s.y + 11) < 31:
                return self.pull(s)

    def pull(self, s):
        if self.thor in self.cast:
            self.bounce(self.thor, 24)
        else:
            self.thor.glide(s.stand, 300, 0.1)
            self.thor.hop(8)
        if s.stuck > self.time:
            return s.wiggle()
        s.pop(1.2)
        if self.dancing:
            return self.mess_around(s.kind)
        if self.posing:
            if s.kind != "lights":
                return s.wiggle()
            self.shot = self.time
            return
        if self.turns is not None:
            return self.turn_wheel(s)
        if self.part and s.kind == "ropes":
            s.stuck = self.time + 0.6
            return self.drop_part()
        if self.trying and s.kind not in self.tried:
            self.tried.append(s.kind)
            self.sound("switch")
            self.point_for(s.x, s.y - 30)
            return self.hold_up_phone(self.phoning.pop())
        card = next((c for c in self.cards if c.kind == s.kind), None)
        if self.waiting and not card:
            # only one thing helps now, so it shows him where that is
            for other in self.cards:
                self.switch[other.kind].pop(1.3)
            return s.wiggle()
        off = card.at - self.now if card else 9
        if off < (self.near() if self.level < 4 else 0.05):
            if abs(off) < 0.08:
                self.put_up("Right on cue", card, "good")
            self.hit(card)
        elif s.kind in self.gags:
            self.make_good(s.kind)
            self.float("Finally", s, "plain")
        elif s.done > self.time:
            s.wiggle()
        else:
            s.stuck = self.time + 0.7
            if off < 0.8:
                self.worse("early")
                self.put_up("Too early", card, "bad")
                self.drop_card(card)
            else:
                due = [c for c in self.cards if abs(c.at - self.now) < 0.3]
                for other in due:
                    self.switch[other.kind].pop(1.3)
                why = "Wrong switch" if due else "Nobody asked for that"
                for kind, sign, only in (("thunder", self.sword, "He's just waving"), ("lights", self.sun, "She's just yawning")):
                    if self.level == 4 and s.kind == kind and 0.3 < sign.up < 0.9:
                        why = only
                self.wrong += 1
                self.cost(s, why)
            self.run(getattr(self, "oops_" + s.kind)())
            self.laugh()

    def cost(self, at, why):
        """What nobody asked for makes the show worse, so it costs him one that he had."""
        self.worse("wrong")
        self.score = max(0, self.score - 1)
        self.float(why + " -1", at, "bad")

    def worse(self, why):
        """Something went wrong. When that happens a lot he gets more time for every card, and nobody tells him."""
        self.row = 0
        self.lost[why] = self.lost.get(why, 0) + 1
        self.ease = min(1, self.ease + 0.14)

    def near(self):
        """How many seconds he can be away from the right moment."""
        return 0.24 + 0.24 * self.ease

    def turn_wheel(self, s):
        if s.kind != "curtain":
            return s.wiggle()
        self.turns += 1
        self.sound("wheel")
        self.closing = 1 - self.turns / TURNS
        random.choice([self.knight, self.queen]).hop(8)
        if self.turns % 4 == 0:
            self.point_for(s.x, s.y - 30)

    def mess_around(self, kind):
        """While they dance one more time nothing can go wrong, so every switch does something nice."""
        if kind == "lights":
            self.do_lights(random.choice([color for color in ("pink", "night", "red", "day") if color != self.light]))
        elif kind == "thunder":
            self.do_thunder()
        elif kind == "ropes":
            self.sound("rope")
            self.burst("confetti", (random.randint(140, 500), 30), 26)
        else:
            self.sound("cloth")
            for strip in self.cloth:
                strip.wiggle()
            self.jump(6, 18)

    def hit(self, card):
        self.point_for(*self.above(card, 18))
        self.ring.pop(1.2)
        for other in self.cards:
            if other.at == card.at:
                other.late = 1                 # with the mouse nobody can click on two things at once
        self.drop_card(card)
        if card.kind not in self.known:
            self.known.append(card.kind)
        self.hint(None, card.kind)
        self.switch[card.kind].done = self.time + 0.4
        getattr(self, "do_" + card.kind)(card.what)
        for who in pick(self.crowd, len(self.crowd) // 5):
            who.hop(4)

    def above(self, card, high):
        """A place over the card, or over its switch when there are no cards."""
        s = self.switch[card.kind]
        return (card.x, STRIP - high) if self.level < 4 else (s.x, s.y - 24 - high)

    def put_up(self, text, card, tone):
        """How that one went, on a dark sign over the cards. In front of the gold box nobody could read it."""
        if self.level == 4 and card:
            return self.float(text, self.above(card, 20 if tone == "good" else 0), tone)
        if self.said:
            self.said.remove()
        x = clamp(card.x, 60, 580) if card else LINE
        self.said = sign = Words(text, x, STRIP - 42, plate=True, layer="air", color="#c8f5cf" if tone == "good" else "#ffd9c9")
        sign.glide(x, STRIP - 50, 0.3)
        self.after(1.1, sign.remove)

    def point_for(self, x, y):
        self.hits += 1
        self.score += 1
        self.ease = max(0, self.ease - 0.04)
        self.row += 1
        self.burst("stars", (x, y), 8)
        if self.row % 10 == 0:
            self.put_up("%d in a row" % self.row, None, "good")

    def miss(self, card):
        self.put_up("Too late", card, "bad")
        self.help = 2
        self.worse("late")
        self.drop_card(card)
        if card.kind in self.gags:
            self.make_good(card.kind)
        self.switch[card.kind].wanted = card.what
        if not any(c.at - self.now < 1.2 for c in self.cards):
            self.hint(card.kind)                   # it still helps when he does it now
        self.gags[card.kind] = self.run(self.gag(card.kind, card.what))
        self.laugh()

    def gag(self, kind, what):
        """It goes wrong for a while, and then somebody backstage does it for him."""
        yield from getattr(self, "no_" + kind)(what)
        self.make_good(kind)

    def make_good(self, kind):
        self.hint(None, kind)
        self.cancel(self.gags.pop(kind))
        self.switch[kind].done = self.time + 0.8
        getattr(self, "do_" + kind)(self.switch[kind].wanted)

    # ---- what the switches do

    def do_lights(self, what):
        self.sound("breaker")
        if what == "flash":
            self.white.alpha = 1
        else:
            self.light = what
        if what == "red":
            self.sound("burner")
            if self.head_on and self.dragon.x < RIGHT:
                self.run(self.breathe_fire())
                self.run(self.duck())
        if what == "pink":
            # from her feet, so they're gone before they get to what she says
            self.burst("hearts", (self.queen.x, FLOOR - 12), 6)

    def do_thunder(self, what=None):
        self.sound("thunder")
        self.shake(5, 0.35)
        self.white.alpha = 0.6
        self.cloudy = self.time + 0.8
        for who in self.cast:
            self.bounce(who)
        self.jump(3, 9)

    def breathe_fire(self):
        """The fire is paper, and somebody inside pushes it out of his mouth."""
        way = 1 if self.head.flip else -1
        fire = Actor("paper_fire", 0, FLOOR + 1, flip=way > 0, layer="behind", shadow=False)
        self.head.picture = "dragon_roar"
        for far in (14, 26, 35, 39, 37, 40, 38, 40, 37, 39, 28, 14):
            fire.x, fire.z = self.head.x + way * far, self.head.z + random.randint(3, 6)
            yield 0.1
        fire.remove()
        self.head.picture = "dragon_head"

    def do_curtain(self, what):
        self.sound("rope")
        self.sound("cloth")
        self.closing = 1 if what == "shut" else 0
        if self.level == 4 and what == "open" and not self.dusk:
            # the lights go down in the house
            self.dusk = 1
            self.jump(3, 9, 0.8)

    def do_ropes(self, what=None):
        self.sound("rope")
        self.sound("wheel")
        self.set = "castle" if self.set == "forest" else "forest"
        self.do_ropes_away()
        self.pieces = [Actor(name, x, FLOOR - 12, z=z + 150, home=z, layer="behind", shadow=False) for name, x, z in SETS[self.set]]
        self.run(self.fly(self.pieces, 150, 0))

    def do_ropes_away(self):
        self.run(self.fly(self.pieces, 0, 150, True))
        self.pieces = []

    def fly(self, pieces, a, b, gone=False):
        """Lifts a set out of sight, or lets it down."""
        for i in range(1, 37):
            k = i / 36
            for p in pieces:
                p.z = p.home + a + (b - a) * k * k * (3 - 2 * k)
            yield
        if gone:
            for p in pieces:
                p.remove()
        else:
            self.sound("crate")
            self.burst("dust", (320, FLOOR), 10)

    def shine(self, dt):
        """The light, the flash of the lightning and the curtain."""
        color, much = LIGHTS[self.light]
        self.glow.color = color
        self.glow.alpha += clamp(much - self.glow.alpha, -4 * dt, 4 * dt)
        self.white.alpha = max(0, self.white.alpha - 3 * dt)
        # the lightning is so bright that everybody in the seats gets some of it
        self.dim += clamp(self.dusk - self.dim, -1.6 * dt, 1.6 * dt)
        for box, much in self.house:
            box.alpha = much * self.dim * (1 - self.white.alpha)
        for thing, down, fast in ((self.moon, self.light == "night", 170), (self.cloud, self.time < self.cloudy, 420)):
            thing.z += clamp((94 if down else 140) - thing.z, -fast * dt, fast * dt)
        self.shut += clamp(self.closing - self.shut, -1.6 * dt, 1.6 * dt)
        k = self.shut * self.shut * (3 - 2 * self.shut)
        for i, strip in enumerate(self.cloth):
            open_at = LEFT + 18 if i < 7 else RIGHT - 18
            strip.x = open_at + (LEFT + 18 + 33.3 * i - open_at) * k

    # ---- what goes wrong when he misses one

    def no_lights(self, what):
        yield 0.4
        if self.light == "dark":
            self.sound(random.choice(["parts", "bottle", "metal"]))
            self.knight.say(random.choice(["Ow, that was my foot.", "Who's holding my hand?", "I think I found the wall."]), 2)
        else:
            random.choice([self.knight, self.queen]).say(NO_LIGHT[what], 2)
        yield 2.2

    def no_thunder(self, what):
        yield 0.5
        self.sound("coo")
        self.knight.say(random.choice(["Boom.", "Boom, I guess.", "That was thunder, by the way."]), 1.8)
        yield 1.8

    def no_curtain(self, what):
        if what == "open":
            self.sound("knock")
            self.knight.say("Hello? It's dark back here.", 2)
            # somebody walks along behind it and looks for the way out
            for strip in self.cloth:
                strip.wiggle()
                yield 0.2
        else:
            self.queen.say("Is it over?", 1.4)
            yield 1.4
            self.knight.say("I think so. You guys can go home.", 1.6)
            yield 1
        yield 0.4

    def no_ropes(self, what):
        here, there = ("forest", "castle") if self.set == "forest" else ("castle", "forest")
        self.queen.say("What a nice %s." % there, 2)
        yield 1.2
        self.knight.say("That's a %s." % here, 1.6)
        yield 1.2

    # ---- what happens when he pulls one at the wrong time

    def oops_lights(self):
        was, self.light = self.light, "dark"
        self.glow.alpha = 0.9
        self.sound("breaker")
        yield 0.5
        self.sound("bottle")
        self.queen.say(random.choice(["Hey! I can't see!", "I was standing there."]), 1.6)
        yield 0.4
        if self.light == "dark":
            self.light = was
            self.sound("breaker")

    def oops_thunder(self):
        self.do_thunder()
        self.knight.say(random.choice(["Not now!", "That wasn't me.", "Not yet!"]), 1.4)
        yield 0.1

    def oops_curtain(self):
        was, self.closing = self.closing, 1 - self.closing
        self.sound("cloth")
        yield 0.45
        self.closing = was
        random.choice([self.knight, self.queen]).say(random.choice(["Hey!", "We're not done!"]), 1.4)

    def oops_ropes(self):
        for high in (10, 24, 34, 38, 30, 14, 0):
            for p in self.pieces:
                p.z = p.home + high
            yield 0.05
        self.sound("crate")
        self.shake(3)
        self.burst("dust", (320, FLOOR), 12)
        self.queen.say(random.choice(["Watch out!", "Leave it down there!"]), 1.4)
