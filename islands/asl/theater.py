"""The old stage of year 2: a painted sky, scenery on ropes, boards that roll by, 26 lamps along the front and everybody who watches."""
import math
import random

from minigame import Actor, Words, pictures

FEET, X, MIDDLE = 240, 190, 320         # the boards he runs on, where he is on the screen, and the middle of it
SLOTS = [58 + 21 * i for i in range(26)]
# what stands at the back: the crooked village, then the harbor, then the hills. and how much room each one gets
SCENERY = ((("night_house_a", 104), ("night_house_b", 96), ("night_tree", 92), ("night_house_a", 108), ("night_hill", 112), ("night_house_b", 100)),
           (("night_ship", 146), ("night_lighthouse", 112), ("night_hill", 118), ("night_ship", 150), ("night_tree", 96)),
           (("night_hill", 104), ("night_tree", 84), ("night_hill", 110), ("night_tree", 96), ("night_house_a", 116)))
# the lamps in the front row, one for each letter
pictures("night_lamps.png", 19, 21, " ".join("lamp_" + letter for letter in "abcdefghijklmnopqrstuvwxyz"), whole=True)
pictures("night_glow.png", 160, 160, "moonlight", whole=True)
LEAVES = "maple-leaf red-leaf yellow-leaf curled-leaf".split()


class Theater:
    def __init__(self, game):
        self.game = game
        self.wall = Actor("night_wall", 0, -905, z=-905 - 228, layer="floor", shadow=False)
        # the sea at the back rocks from side to side, every row the other way
        self.rows = [Actor("night_swell_row", 0, -902, layer="floor", shadow=False), Actor("night_foam_row", 0, -901, layer="floor", shadow=False)]
        self.moonlight = Actor("moonlight", 500, -892, layer="floor", shadow=False, scale=2.6, alpha=0.55)
        self.boards = [Actor("night_boards", 0, -880, z=-880 - 263, layer="floor", shadow=False, flip=i == 1) for i in range(2)]
        self.edge = Actor("night_edge", MIDDLE, 262, z=-52, layer="screen", shadow=False)
        self.heads = [Actor("night_heads_%d" % (i + 1), 62 + 172 * i, 318, layer="screen", shadow=False) for i in range(4)]
        # the shut curtain, two halves of it
        self.shut = [Actor("night_drape", 0, 270, layer="floor", shadow=False, flip=i == 1) for i in range(2)]
        self.open, self.open_to = 0, 0
        self.moon = Actor("night_moon_awake", 500, -890, layer="floor", shadow=False)
        self.moon_at(500, 118)
        self.lantern = Actor("night_lantern", 0, FEET - 1, shadow=False, joint="top", alpha=0)
        self.lamps, self.props, self.next = [], [], 40
        # which part of the scenery it is, and how bright he flashes his lamp
        self.chapter = self.bright = 0
        self.shade = None
        # which way the air goes: 1 is in, over to the moon, and -1 is out, back at him
        self.air = self.way = self.blows = self.low = 0
        self.leaves = [Actor(LEAVES[i % 4], 0, FEET, shadow=False, layer="air", alpha=0) for i in range(9)]
        for leaf in self.leaves:
            self.drop_leaf(leaf, random.random() * 660)
        self.zs, self.next_z = [], 0
        # when the story is told, everybody who watched it stands up in front
        self.told, self.after, self.hall = False, False, []
        self.step(0, 0, 0)

    def drop_leaf(self, leaf, x):
        leaf.at, leaf.up, leaf.fast, leaf.falls = x, 60 + random.random() * 150, 20 + random.random() * 40, 8 + random.random() * 16

    # ---- what the story does with it

    def tug(self, much):
        """The curtains jump a bit, or they fly all the way open."""
        self.open_to = max(self.open_to, much) if much == 1 else 0
        self.open = max(self.open, 0.16)
        self.game.sound("cloth")

    def moon_at(self, x, y):
        self.moon.at, self.moon.up = x, y

    def breathe(self, way, seconds):
        self.way, self.blows = way, seconds

    def duck(self, seconds):
        self.low = seconds

    def scatter(self, x, y):
        for leaf in self.leaves[:6]:
            leaf.at, leaf.up, leaf.fast = x + random.random() * 40 - 20, 300 - y + random.random() * 70 - 30, random.random() * 300 - 150

    def light(self, i, letter):
        """One more lamp in the front row."""
        lamp = Actor("lamp_" + letter.lower(), SLOTS[i], 284, layer="screen", shadow=False)
        lamp.pop(1.6)
        self.lamps.append(lamp)

    def lamp_at(self, x, z, angle, lit):
        lamp = self.lantern
        lamp.x, lamp.z, lamp.angle, lamp.alpha, lamp.shines = x, z, angle, 1, self.bright or 112 + 2.4 * lit

    # ---- every step

    def step(self, dt, far, speed):
        game = self.game
        cam, now = game.camera, game.time
        self.blows -= dt
        if self.blows <= 0:
            self.way = 0
        self.air += (self.way - self.air) * min(1, dt * 7)
        self.low = max(0, self.low - dt)
        self.wall.x = cam + MIDDLE
        for i, row in enumerate(self.rows):
            row.x = cam + 317 + (6 - 12 * i) * math.sin(now * 1.1 + i)
            row.z = row.y - (222, 228)[i] + 2 * math.sin(now * 1.7 + i * 2)
        self.moonlight.x, self.moonlight.z = cam + self.moon.at, self.moonlight.y - self.moon.up - 208
        for i, strip in enumerate(self.boards):
            x = (688 * i - far) % 1376
            strip.x = cam + MIDDLE + (x if x < 688 else x - 1376)
        self.scenery(cam, far * 0.5, now)
        self.moon.x, self.moon.z = cam + self.moon.at, self.moon.y - self.moon.up - 111
        for i, heads in enumerate(self.heads):
            heads.x = 62 + 172 * i + self.air * 7
            heads.y = 318 + 2 * math.sin(now * 2.2 + i * 1.9) + (12 if self.low else 0)
        # the shut curtain
        self.open += (self.open_to - self.open) * min(1, dt * (5 if self.open_to else 4))
        for i, half in enumerate(self.shut):
            half.x = cam + (148, 492)[i] + (-1, 1)[i] * 356 * self.open
            half.alpha = 1 if self.open < 0.98 else 0
        for leaf in self.leaves:
            self.blow(leaf, dt, cam, speed, now)
        self.sleepy(dt)

    def scenery(self, cam, at, now):
        while self.next < at + 760:
            row = SCENERY[self.chapter]
            name, room = row[len(self.props) % len(row)] if self.props else row[0]
            if self.props and self.props[-1].picture == name:
                name, room = row[(row.index((name, room)) + 1) % len(row)]
            prop = Actor(name, 0, -895 + len(self.props) % 2, layer="floor", shadow=False)
            prop.at, prop.tint = self.next + room / 2, self.shade
            self.next += room
            self.props.append(prop)
        for prop in list(self.props):
            prop.x, prop.z = cam + prop.at - at, prop.y - 231
            prop.angle = 1.6 * self.air + 0.5 * math.sin(now * 1.3 + prop.at)
            if prop.at - at < -110:
                self.props.remove(prop)
                prop.remove()

    def blow(self, leaf, dt, cam, speed, now):
        """Leaves show which way the air goes."""
        wind = self.air * (330 if self.air > 0 else 640)
        leaf.at += (wind + (leaf.fast - speed * 0.35)) * dt
        leaf.fast *= 1 - min(1, dt * 0.8)
        leaf.up -= leaf.falls * (0.2 if self.way else 1) * dt
        if leaf.at < -20 or leaf.at > 680 or leaf.up < 34:
            self.drop_leaf(leaf, 660 if self.air <= 0.2 else -10)
        leaf.x, leaf.y, leaf.z = cam + leaf.at, FEET, leaf.up - 60 + 6 * math.sin(now * 2 + leaf.falls)
        leaf.angle += dt * (90 + 500 * abs(self.air))
        leaf.alpha = 1 if self.open > 0.9 else 0

    def sleepy(self, dt):
        """The Z fly to him while the moon breathes out."""
        self.next_z -= dt
        if self.air < -0.4 and self.next_z <= 0:
            self.next_z = 0.26
            z = Words("Z", 648, 124 + random.random() * 60, random.choice((2, 3)), "#c4d4ff", layer="screen")
            self.zs.append(z)
        for z in list(self.zs):
            z.x -= dt * 430
            z.y += math.sin(z.x * 0.03) * 60 * dt
            if z.x < -10:
                self.zs.remove(z)
                z.remove()

    def sleep(self):
        """The moon yawns and its eyes fall shut."""
        self.moon.wiggle()
        self.moon.picture = "night_moon"
        self.shade = "#8f8fc4"
        self.moonlight.alpha = 0
        for one in [self.wall] + self.rows + self.props:
            one.tint = self.shade

    def brighter(self, much):
        """Every letter he tells gives the painting some of its colors back."""
        self.shade = "#%02x%02x%02x" % tuple([int(dark + (255 - dark) * much * 0.8) for dark in (143, 143, 196)])
        for one in [self.wall] + self.rows + self.props:
            one.tint = self.shade

    def moon_says(self, text):
        self.moon.say(text, 2.2)

    def awake(self):
        """Everything is bright again."""
        self.moon.y = -890
        self.shade = None
        self.moonlight.alpha = 0.55
        for one in [self.wall] + self.rows + self.props:
            one.tint = None

    def go_dark(self, dark):
        """Only the lamps in front can be seen, or not even those."""
        for one in self.heads + [self.edge]:
            one.alpha = 0 if dark else 1
        for lamp in self.lamps:
            lamp.alpha = 0 if dark else 1
        self.lantern.alpha, self.lantern.shines = (0, 0) if dark else (1, 112)

    # ---- the applause

    def open_for(self, told):
        """The same stage after the story. The moon hangs in the middle, and the two big hands are its hands."""
        if not told or self.after:
            return
        self.after = True
        self.go_dark(False)
        for one in self.props + self.leaves + self.zs + [self.lantern]:
            one.remove()
        self.props, self.leaves, self.zs = [], [], []
        self.next = 40
        self.moon.y = -893
        self.moon_at(MIDDLE, 112)

    def empty_hall(self):
        """It's dark, and then somebody claps. The first two pairs of hands."""
        self.told = True
        self.hall = [Actor("fan_%d" % (i * 3 % 8 + 1), 44 * i - 32, 460, layer="screen", shadow=False, flip=i % 5 < 2) for i in range(17)]
        for i, wait in ((9, 0.2), (6, 0.6)):
            self.game.after(wait, self.up, self.hall[i], i)

    def up(self, one, i):
        one.glide(one.x, 340 + i * 5 % 8, 0.35)
        one.play("clap", 0.34, again=True)
        one.stands = True

    def stand_up(self, much):
        """The hall follows him, from the left to the right."""
        for i, one in enumerate(self.hall):
            if not hasattr(one, "stands") and i < 1 + much * 0.8:
                self.up(one, i)

    def clap(self, dt, told):
        """The moon has the hands left and right of its face, and it nods."""
        if not told or not self.hall:
            return
        game = self.game
        self.step(dt, game.camera, 0)
        if game.hands.sign == "applause":
            for i, hand in enumerate(game.hands.both):
                hand.x += -66 if i == 0 else 66
        self.moon.angle = 2.5 * math.sin(game.time * 9) if game.hands.far else 0
