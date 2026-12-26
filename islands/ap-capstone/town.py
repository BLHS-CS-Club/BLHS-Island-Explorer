"""The town of the first year at night: houses you can look into, lamps on wires, umbrellas and a lot of rain."""
import math
import random

from minigame import Actor, Box, Game, Line, pictures, shuffled

from swing import GAP, HOUSE, LAMP, LOWER, UPPER

pictures("fly_thor.png", 104, 68, "fly_1 fly_2 fly_3 fly_4")
pictures("glow_gold.png", 150, 150, "glow_gold", whole=True)      # without the word whole its soft edge gets cut off and it is a box
pictures("school_lit_1.png", 688, 200, "school_lit_1", whole=True)
pictures("school_lit_2.png", 688, 200, "school_lit_2", whole=True)

NIGHT = "#0c0b14"
THREAD = "#ff4a5c"
HINT = "#5ff0dc"                                        # what people point at is teal, his own thread is red
FLOORS = (142, 248)                                      # where the floors of the two rooms are
TOWN = ("boy-backpack", "boy-black-hoodie", "boy-blond-letterman", "boy-gray-jersey", "boy-green-hoodie", "boy-hoodie", "boy-knit-hat", "boy-letterman",
        "boy-red-hair", "boy-sweater", "boy-teal-hat", "boy-teal-shirt", "boy-teal-sweater", "girl-black-headscarf", "girl-blond-curls",
        "girl-blue-rain-jacket", "girl-braids", "girl-goggles", "girl-headscarf", "girl-rain-jacket", "girl-red-braids", "grandmother", "net-mender",
        "woman-blue-wrap", "fisherman", "old-sailor")
WOMEN = ("grandmother", "net-mender", "woman-blue-wrap")
GROWN = WOMEN + ("fisherman", "old-sailor")               # who isn't in high school any more
TABLES = {"attic": "desk", "study": "desk", "kitchen": "kitchen", "workshop": "bench", "bedroom": "bed", "garden": "tea", "nursery": "tea",
          "parlor": "tea", "music": "tea", "bakery": "shop", "sewing": "bench"}
# in which room you find somebody who checked it with that, or who only heard it from that
PLACES = {"clipboard": "study", "glass": "study", "map": "study", "book": "study", "recorder": "study", "telescope": "attic", "tape": "workshop",
          "banana": "kitchen", "pineapple": "kitchen", "pillow": "bedroom", "phone": "parlor", "pizza": "parlor", "parrot": "garden", "duck": "garden",
          "cat": "garden", "dog": "garden", "crayon": "nursery", "shirt": "sewing", "ball": "sewing", "apple": "bakery"}
ANYWHERE = ("music", "bakery", "sewing", "kitchen", "nursery", "parlor", "garden", "attic", "workshop", "bedroom")
OURS = ("clipboard", "glass", "telescope", "tape", "recorder", "map", "crayon", "pillow", "phone", "parrot", "shirt", "book")       # crayon_cloud is a crayon, too
# what comes along when he flies through somebody's dinner, and how that sounds
FLIES = {
    "attic": (("gear", "notebook", "paper-ball"), "parts"), "study": (("paper-ball", "notebook", "paper-ball"), "page"),
    "kitchen": (("bread", "plates", "cheese", "pan"), "metal"), "workshop": (("gear", "planks", "gear"), "crate"),
    "bedroom": (("has_pillow", "feather_1", "feather_2", "feather_1"), "cloth"), "garden": (("green-leaf", "round-leaf", "flower", "thin-leaf"), "leaves"),
    "nursery": (("block", "balloon-red", "ball"), "ball"), "parlor": (("pizza", "chips", "lemonade"), "glass"),
    "bath": (("bubble", "bubble", "bubble", "splash"), "duck"), "music": (("notes", "note", "notes"), "keys_fall"),
    "bakery": (("bread", "puff", "bread", "puff"), "crate"), "sewing": (("shirt", "banana", "has_shirt"), "sewing"),
}


def her(who):
    return who.startswith("girl") or who in WOMEN


def picture_of(thing):
    return "has_" + thing if thing.split("_")[0] in OURS else thing


def place_of(thing):
    """The room for whoever holds that, or None."""
    return PLACES.get((thing or "").split("_")[0])


class Room:
    """One lit or dark room, and who sits in it."""

    def __init__(self, house, up, kind, role=None, who=None, has=None, line=None):
        self.house, self.up, self.kind, self.role, self.who, self.has, self.line = house, up, kind, role, who, has, line
        self.lit, self.middle, self.arm = role is not None, UPPER if up else LOWER, None
        self.face = self.thing = self.table = None


class House:
    kind = "house"

    def __init__(self, x):
        self.x, self.rooms, self.parts, self.papers, self.only = x, [], [], [], None


class Sheets:
    """Two wet sheets of paper across the street. He flies through the one he believes."""
    kind = "sheets"

    def __init__(self, x):
        self.x, self.parts, self.only, self.rooms, self.papers = x, [], None, [], []


class Town(Game):
    scene = "stage-town"
    backs = [("far", -42, 0.45, True), ("stones", 262, 1)]
    bounds = (0, 0, 90000, 300)
    pace, reads = 1, 0                                   # how fast time goes, and how long it still goes slowly
    school = "In AP Seminar you find out who really checked it, and which sources you can trust."

    def start(self):
        self.street, self.names, self.bits, self.shades = [], [], [], []
        self.number, self.wall = 0, 0                    # how many houses there are, and the picture the next one gets
        self.age, self.sea = 0, 400
        self.rain = [Actor("rain", 320, 5, layer="floor", shadow=False, alpha=0.9) for _ in range(2)]
        self.flash = Box(320, 340, 720, 400, "#cdd8ff", layer="floor", alpha=0)
        self.brollies = [Actor("umbrella_%d" % (i + 1), 0, 338 + i % 3 * 6, layer="screen", shadow=False, n=i) for i in range(5)]
        self.trail = Line([], THREAD, 2)
        self.thread = Line([], THREAD, 2)
        self.dots = Line([], "#ff8a8a", 2)
        self.stills()

    # ---- putting things up

    def put(self, picture, x, foot, row, **more):
        """A picture whose lowest pixels are at foot, and row says what it's in front of."""
        return Actor(picture, x, row, z=row - foot, shadow=False, **more)

    def lamp(self, stop, x, dark=False):
        """A lantern on the wire between two houses."""
        glow = self.put("glow_gold", x, LAMP + 88, 256, alpha=0 if dark else 0.6, n=random.uniform(0, 6))
        light = self.put("lamp", x, LAMP + 34, 257, swings=0 if dark else 3, alpha=1, tint="#565a70" if dark else None, joint=None)
        light.glow, light.dark = glow, dark
        stop.parts += [glow, light]
        self.lamps.append(light)
        return light

    def wire(self, stop, x0, x1, y=38):
        stop.parts.append(Line([(x0 + (x1 - x0) * k / 8, y + 14 * math.sin(math.pi * k / 8)) for k in range(9)], "#07060c", 2, layer="floor"))

    def house(self, x, up, down):
        """A house whose left wall is at x. up and down say what's in its two rooms."""
        home = House(x)
        self.number += 1
        for one, floor in ((up, FLOORS[0]), (down, FLOORS[1])):
            room = Room(home, floor == FLOORS[0], **one)
            home.rooms.append(room)
            self.furnish(home, room, floor)
        home.parts.append(self.put("house_%d" % (self.number % 3 + 1), x + HOUSE / 2, 260, 258))
        self.street.append(home)
        return home

    def furnish(self, home, room, floor):
        x = home.x + HOUSE / 2
        home.parts.append(self.put("room_" + room.kind, x, floor, 250))
        room.cover = Box(x, 255, 152, 98, NIGHT, z=255 - floor, alpha=0.8, shadow=False)
        room.glow = self.put("glow_gold", home.x + 8, room.middle + 75, 259, alpha=0)
        home.parts += [room.cover, room.glow]
        if room.kind == "bath":
            room.face = self.put("rubber_duck", x - 4, floor - 34, 252)
            home.parts.append(room.face)
        if room.who:
            room.face = self.put("face_" + room.who, x, floor - 22, 252)
            room.table = self.put("table_" + TABLES[room.kind], x, floor + 12, 254)
            home.parts += [room.face, room.table]
            if room.has:
                side = random.choice((-1, 1))
                room.thing = self.put(picture_of(room.has), x + 46 * side, floor - 18, 253)
                home.parts.append(room.thing)

    def someone(self, girl=None, student=False):
        """Somebody who hasn't been there for a while. student leaves out the grown ups."""
        for _ in range(2):
            if len(self.names) < 6:
                self.names += [n for n in shuffled(TOWN) if n not in self.names]
            for n in self.names:
                if (girl is None or her(n) == girl) and not (student and n in GROWN):
                    self.names.remove(n)
                    return n

    # ---- what moves

    def stills(self):
        """What hangs on the camera and not on the street."""
        cam = self.camera
        for i, one in enumerate(self.rain):
            one.x, one.y = cam + 320, 342 + (self.age * 620) % 384 - 384 * i
        for one in self.brollies if self.sea > 330 else ():
            one.x = (one.n * 168 + 60 - cam * 1.3) % 840 - 100
            one.z = 3 * math.sin(self.age * 2.2 + one.n * 1.7)

    def glows(self, dt):
        for light in self.lamps:
            if not light.dark:
                light.glow.alpha = 0.55 + 0.08 * math.sin(self.age * 5 + light.glow.n)
            light.glow.x = light.x
        for stop in self.street:
            if stop.kind == "house":
                for room in stop.rooms:
                    want = 0 if room.lit else 0.8
                    if abs(room.cover.alpha - want) > 0.01:
                        room.cover.alpha += (want - room.cover.alpha) * min(1, dt * 7)
                        room.glow.alpha = 0.65 * (1 - room.cover.alpha / 0.8)

    def tidy(self):
        """Whatever has left the picture on the left is gone."""
        for stop in list(self.street):
            if stop.x + HOUSE + 60 < self.camera and stop is not self.ahead:
                for part in stop.parts:
                    part.remove()
                self.street.remove(stop)
        for light in list(self.lamps):
            if light.x + 60 < self.camera or light.gone:
                self.lamps.remove(light)

    def ducks(self, face):
        """They get their head down when he comes through."""
        z, k = face.z, 0
        while k < 24:
            k += self.pace
            face.z = z - 26 * math.sin(math.pi * min(1, k / 24))
            yield
        face.z = z

    def crash(self, room, clean):
        """He takes the dinner along, or only the wind of him moves something."""
        things, noise = FLIES[room.kind]
        self.sound(noise)
        for i, name in enumerate(things[:2] if clean else things):
            self.run(self.flung(name, room.house.x + 95, room.middle, i, clean))
        if room.face and not room.face.gone:
            self.run(self.ducks(room.face))

    def flung(self, name, x, y, i, clean):
        yield 0.06 * i
        one = Actor(name, x + 20 * i, 272, z=272 - y, shadow=False)
        self.run(self.spins(one))
        seconds = (0.7 + 0.1 * i) * (2.2 if self.reads > 0 else 1)
        yield one.toss(x + (90 if clean else 170) + random.randint(0, 90), 274, seconds, high=30 + 22 * i)
        yield 0.5
        one.remove()

    def spins(self, one):
        turn = random.choice((-9, 7, 11))
        while not one.gone:
            one.angle += turn * self.pace
            yield

    def lightning(self):
        self.sound("thunder")
        for much in (0.5, 0.1, 0.4, 0.2, 0):
            self.flash.x, self.flash.alpha = self.camera + 320, much
            yield 0.07

    def dashes(self, x0, y0, x1, y1, part=1):
        """A dotted line, or only the first bit of it."""
        out, n = [], int(math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2) / 12)
        for k in range(int(n * part)):
            for j in (k + 0.2, k + 0.7):
                out.append((x0 + (x1 - x0) * j / n, y0 + (y1 - y0) * j / n))
            out.append(None)
        return out
