"""AP Seminar. Somebody in the town says something, and he swings from house to house until he's with the one who really checked it."""
import math
import random

from minigame import Actor, KeyPlate, Words, chance, shuffled

import claims
from flood import Flood
from swing import GAP, HOUSE, LAMP, LOWER, MIDDLE, THROUGH, UPPER, Swinger
from town import ANYWHERE, HINT, Sheets, her, place_of

LONG_GAP = 410                                          # in front of the two sheets are two lamps
WANTED = (2, 7)                                         # how many he gets right for the first two stars
SLOW, INK, PAPER, LETTERS, ROWS = 0.3, "#fff6de", "#a0714a", 14, 4         # how fast time goes while he reads the card, its ink, and what fits on it
SIGN = 316                                              # the line that says what to do stands down there on the umbrellas, because the windows are up here
OVER_CARD = 54                                          # the top of a card on the wire, so the key hangs there when he swings past it
FIRST_TIME, HELPS, KNOWS = 0.12, 0.38, 5                # how fast time goes when a key is due, and after how many right ones in a row he doesn't need that


class Tip(KeyPlate):
    """The key over him, and it never hangs on the clock."""

    def _settle(self, *more):
        super()._settle(*more)
        self.y = max(self.y, 45)


class Case:
    """One thing people say, and how far he is with it."""

    def __init__(self, claim, kind, houses):
        self.claim, self.kind, self.houses = claim, kind, houses        # houses: how many are still to come
        self.wrong, self.upstairs, self.steps, self.end = 0, False, 0, None
        self.text = claim.text                           # how people say it right now, because a number changes on its way


class SaysWho(Flood):
    title = "Says Who?"
    how = "Somebody in this town says something. Swing to where people point until you know who really checked it. Then fly through TRUE or FALSE."
    controls = [("space", "hold to swing, let go to fly"), ("click", "does it too")]
    goals = ("Get %d right" % WANTED[0], "Get %d right" % WANTED[1], "Stop the pool rumor in time")
    sounds_like = "rain"

    def start(self):
        self.ahead = self.here = None
        self.lamps = []
        super().start()
        self.man = Swinger(0, UPPER)
        self.part = "waits"                              # waits, swings, dives, or whatever the end is doing
        self.inside, self.found, self.clean, self.learning, self.dry = None, 0, 0, True, True
        self.stuck_page = self.said = None
        self.pinned = []
        self.piles()
        self.thor = Actor("fly_1", 0, 270, joint="middle", shadow=False)
        self.tip = Tip("space", "Hold", self.thor)
        self.row, self.slow, self.back, self.swung, self.short = 0, 1, 0, False, False
        self.goal(0, WANTED[0])
        self.case = Case(claims.FIRST, "first", 2)
        home = self.house(-HOUSE, dict(kind="study", role="host"), dict(kind="bath"))
        self.here = home
        self.gap(home, 0, GAP)
        self.next_house(0)
        self.camera = -250
        self.show_him()
        self.stills()

    def piles(self):
        """What people say tonight, in an order nobody knows before."""
        both = claims.true_ones() + claims.false_ones()
        self.plain = shuffled(both)
        ours = shuffled(claims.our_ones())[0]
        self.plain.insert(random.randint(1, 3), ours)
        true, false = shuffled(claims.number_ones(True)), shuffled(claims.number_ones(False))
        self.numbers, used = [], []
        for one in shuffled(false[:3] + true[:2]):
            if one.checked[1] not in used:
                used.append(one.checked[1])
                self.numbers.append(one)
        self.circle = claims.in_a_circle()

    # ---- the story

    def play(self):
        yield 0.2
        self.every(6.5, self.storm)
        self.call("Bats are blind.", "Hold Space to swing, let go to fly")
        yield self.until(lambda: self.part != "waits", 10)
        if self.part == "waits":
            self.off_he_goes()

    def off_he_goes(self):
        self.part = "swings"
        self.sound("whoosh")

    def storm(self):
        if self.stormy() and self.clock > 1 and self.ahead.kind != "sheets":      # nobody can read a card in a flash
            self.run(self.lightning())

    auto = None                                          # behind the start sign he presses Space by himself

    mess = knot = 0                                      # how many wrong keys he just hit, and how long his thread stays in a knot

    def pressing(self):
        if self.auto is not None:
            return self.auto
        return self.knot <= 0 and (self.held("space") or self.mouse_down)

    def press(self, key):
        """One button is enough. Whoever hits all the keys gets a knot in his thread, and he sees which key it is."""
        if key == "space" or self.part not in ("swings", "dives"):
            return
        self.mess += 1
        if self.mess > 3 and self.knot <= 0:
            self.mess, self.knot = 0, 1.2
            self.sound("deny")
            self.float("A knot! Only hold Space.", (self.man.x + 20, self.man.y - 34), "bad")
            self.row = 0

    def update(self, dt):
        self.reads, self.mess, self.knot = max(0, self.reads - dt), max(0, self.mess - dt * 1.5), self.knot - dt
        self.pace += (min(SLOW if self.reads > 0 else 1, self.slow) - self.pace) * min(1, dt * 12)
        self.back += ((90 if self.ahead and self.ahead.kind == "sheets" else 0) - self.back) * min(1, dt * 2.5)
        if self.clock:
            self.clock += dt * (1 - self.pace)           # reading doesn't cost him any time
        dt *= self.pace
        self.age += dt
        if self.part == "waits" and self.pressing():
            self.off_he_goes()
        if self.part == "swings":
            self.swings(dt)
        elif self.part not in ("waits",):
            self.wet(dt)
        if self.part in ("waits", "swings"):
            ahead = 230 + self.back                      # in front of the two papers he still sees the card behind him
            self.camera += (self.man.x - ahead - self.camera) * min(1, dt / self.pace * 12)
        self.show_him()
        self.stills()
        self.glows(dt)
        self.tidy()
        self.helps()

    # ---- which key is due, and time waits for whoever doesn't know it yet

    def call(self, text=None, sub=None, seconds=None, over=None):
        if text and len(text) > 34 and self.row >= KNOWS and self.part == "swings":
            sub = None                                   # two lines are enough for somebody who knows how it goes
        super().call(text, sub, seconds, SIGN if text and self.part in ("waits", "swings", "water", "dives") else over)

    def needs_help(self):
        return self.lost_rounds > 0 or self.row < KNOWS

    def helps(self):
        word, now = self.due()
        help = self.needs_help()
        self.tip.show("space" if word and help else None, word or "", now)
        self.off_the_card()
        self.slow = 1
        if help and now and self.part == "swings" and not self.inside:
            self.slow = FIRST_TIME if self.learning else HELPS
        light = self.man.reach() if self.part == "swings" and self.man.lamp is None and not self.inside else None
        for one in self.lamps:                           # the lantern his thread gets to is the bright one
            if not one.dark:
                one.glow.scale = 1.5 if one.x == light else 1
                if one.x == light:
                    one.glow.alpha = 1

    def off_the_card(self):
        """The key goes up over the card while he swings past it, so it never hangs on the words."""
        card, (x, y), lift = self.said, self.tip.aside, 0
        if self.part == "swings" and card and not card.gone and abs(card.x - self.thor.x) < 130:
            lift = min(0, OVER_CARD - (self.tip.y - y))
        self.tip.aside = x, y + (lift - y) * 0.3

    def due(self):
        """What he has to do with his one key, and if it's time for it already."""
        man, stop = self.man, self.ahead
        if self.part == "waits":
            return "Hold", True
        if stop is None or self.inside or self.knot > 0:
            return None, False
        if self.part == "dives":
            if stop.kind != "house" or self.houses > 3 and self.row > 1:
                return None, False
            up = [room.up for room in stop.rooms if room.role == "way"] == [True]
            return ("Let go" if up else "Hold"), True
        if self.part != "swings":
            return None, False
        if man.lamp is None:
            if not any(man.x + 14 < x < stop.x for x in man.lamps):
                return None, False
            return "Hold", man.reach() is not None and man.stuck <= 0
        if stop.x - man.lamp > 150:                      # there's one more lantern before he gets there
            return "Let go", man.vx > 0 and man.x > man.lamp + 45
        y = man.way(stop.x)[1] if man.x > man.lamp - 60 else None
        there = y is not None and 24 < y < 240
        if stop.kind == "house":
            return "Let go", there and (y < MIDDLE) in [r.up for r in stop.rooms if r.role in ("way", "end")]
        low = "FALSE" if stop.low == "FALSE" else "NOBODY"
        for paper, up in zip(stop.papers, (True, False)):
            paper[0].scale = 1.12 if there and up == (y < MIDDLE) else 1
        if stop.only is not None:
            return "Let go: " + low, there and y >= MIDDLE
        return ("Let go: " + ("TRUE" if y < MIDDLE else low) if there else "Let go"), there

    def swings(self, dt):
        man = self.man
        if self.inside:
            return self.goes_through(dt)
        man.lamps = [light.x for light in self.lamps if not light.dark]
        was, what = man.x, man.step(dt, self.pressing())
        if not self.pressing():
            self.short = False
        if what == "caught":
            self.swung = True
            self.sound("rope")
            self.caught = next(light for light in self.lamps if light.x == man.lamp)
            self.caught.wiggle()
        elif what == "missed" and not self.short and any(x > man.x + 14 for x in man.lamps):
            self.short = True                            # he can keep holding, so he reads it only once
            self.sound("tap")
            far = next(x for x in man.lamps if x > man.x + 14)
            self.float("Too far away", (min(far, self.camera + 580), LAMP + 50))       # at the lantern, because he flies through everything in front of him
        elif what == "umbrella":
            self.lands_on_one()
        elif what == "up":
            self.sound("sail")
        if was < self.ahead.x <= man.x:
            self.arrives()

    def lands_on_one(self):
        """The people down there carry umbrellas, and one of those throws him up again."""
        one = self.put("umbrella_%d" % random.randint(1, 6), self.man.x, 350, 275)
        self.float(random.choice(("Hey!", "Hey!", "Careful!")), (self.man.x - 74, 268))
        self.row = min(self.row, KNOWS - 1)
        self.sound("net")
        self.burst("drops", (self.man.x, 246), 8)
        one.pop(1.15)
        self.after(1.6, one.remove)

    # ---- through somebody's dinner

    def arrives(self):
        stop, man = self.ahead, self.man
        up = man.y < MIDDLE if stop.only is None else stop.only
        goal = UPPER if up else LOWER
        clean = abs(man.y - goal) <= 18
        self.here, self.ahead, man.lamp = stop, None, None
        self.inside = {"t": 0, "of": THROUGH if stop.kind == "sheets" else 0.38 if clean else 0.55, "from": man.y, "to": goal, "clean": clean, "up": up, "stop": stop}
        self.pin(stop.x, man.y)
        if stop.kind == "sheets":
            return self.rips(stop, up)
        room = stop.rooms[0 if up else 1]
        if room.role == "end":
            self.reads = 0.8 + 0.018 * len(room.line) + 0.8 * self.needs_help()
        self.crash(room, clean)
        if clean:
            self.clean += 1
            self.float("Whoa!", (stop.x + 176, goal + 4), "good")
        else:
            self.sound("slam")
            self.shake(2, 0.15)
        self.visits(room, clean)
        self.swung = False

    def goes_through(self, dt):
        now, man = self.inside, self.man
        now["t"] += dt
        k = min(1, now["t"] / now["of"])
        man.x = now["stop"].x + HOUSE * k
        man.y = now["from"] + (now["to"] - now["from"]) * min(1, k * 4)
        if k >= 1:
            self.inside = None
            man.vx, man.vy, man.wet, man.again = 380 if now["clean"] else 330, -120, False, 0
            self.pin(man.x, man.y, out=True)
            self.sound("whoosh")
            if self.clock is not None and self.clock <= 0:
                self.floods(now["stop"], now["up"])

    def visits(self, room, clean):
        """What the one in this room says about it, and where it goes on."""
        case, face, stop = self.case, room.face, room.house
        if room.role in (None, "wrong"):
            return self.wrong_one(room)
        self.good((stop.x + 30, room.middle + 6), 15 if clean else 10)
        self.row += 1
        case.steps += 1
        case.upstairs = case.upstairs or room.up
        if room.role == "end":
            return self.last_one(room)
        n = case.steps - 1
        if 0 < n < len(case.claim.says):                 # everybody passes on another number
            case.text = case.claim.says[n]
            self.sound("mark")
            self.float(case.claim.numbers[n] + "?", (stop.x + 95, room.middle - 34), "bad")
        self.next_house(stop.x + HOUSE)
        self.points_on(room)

    def last_one(self, room):
        """The end of the trail. Time nearly stands still, and what this one says hangs there so big that he can read it."""
        case, stop = self.case, room.house
        other = stop.rooms[1 if room.up else 0]
        case.end = "checked" if room.line == case.claim.checked[1] else "heard"
        other.lit = False
        if case.kind == "circle":
            self.on_the_wire(room, "%s told me, and I told %s." % (("She", "her") if her(other.who) else ("He", "him")))
            self.call("They only heard it from each other.", "That's circular reporting. Is it TRUE?")
            for one, x in ((room, stop.x + HOUSE - 8), (other, stop.x + 8)):      # and each of them points at the other one
                arm = self.put("arm_" + one.who, x, one.middle, 267, joint=(6, 17), angle=90 if one.up else -90, scale=0.2)
                arm.grow(1, 0.15)
                stop.parts.append(arm)
            self.after(1.4, self.goes_dark, stop)
        else:
            self.on_the_wire(room, room.line)
        self.next_sheets(stop)
        if case.kind != "circle":
            self.call(case.text, "Read the card, then pick a paper")

    def card(self, x, y, row, line, **more):
        """A card with what somebody said, so big that he can read it on the way."""
        card = self.put("card", x, y, row, **more)
        card.tint = PAPER
        rows = wrapped('"%s"' % line)
        step = 18 if len(rows) > 3 else 20
        card.lines = [Words(words, size=2, color=INK, **more) for words in rows]
        for i, words in enumerate(card.lines):
            card.attach(words, 1, -31 + step * (i + 0.5 - len(rows) / 2))
        self.sound("paper")
        return card

    def on_the_wire(self, room, line):
        """It flies out of the window and hangs between the next two lamps, right on his way to the two papers."""
        x = room.house.x + HOUSE
        card = self.card(x - 50, room.middle + 40, 6, line, layer="floor")
        self.said = card
        self.run(self.gets_pinned(card, x + 200, 6 - 146))

    def gets_pinned(self, card, x, z):
        x0, z0 = card.x, card.z
        for words in card.lines:                         # letters are in front of everything, so they wait until it's out of the house
            words.alpha = 0
        for k in range(24):
            q = 1 - (1 - (k + 1) / 24) ** 2
            card.x, card.z, card.scale = x0 + (x - x0) * q, z0 + (z - z0) * q + 34 * math.sin(math.pi * q), 0.3 + 0.7 * q
            yield
        for words in card.lines:
            words.alpha = 1
        self.sound("pin")
        card.swings = 1.5

    def speaks(self, room, text, seconds):
        """Upstairs there's no room for a big bubble, and it stands on top anyway."""
        if room.up:
            room.face.say(None, seconds, "says-dots")
        else:
            room.face.say(text, seconds)

    def points_on(self, room, text=None):
        """An arm comes out of the window and points to where they have it from."""
        case, stop = self.case, self.ahead
        right = [r for r in stop.rooms if r.role in ("way", "end")]
        two = case.kind == "circle" and right[0].role == "end" or case.kind == "split" and right[0].role == "end" and text is None
        for one in stop.rooms if two else right[:1]:
            self.arm(room, one)
        if text is None:
            who = right[0].who
            text = "They both told me." if two else ("She" if her(who) else "He") + " told me."
            self.call(case.text, "Two people told %s. Who checked it?" % ("her" if her(room.who) else "him") if two else "Fly to where the arm points")
        room.face.say(text, 2.6)
        self.after(0.12 if two else 0.3, self.lights, stop)

    def arm(self, room, to):
        x0, y0, x1, y1 = room.house.x + HOUSE - 8, room.middle, to.house.x + 10, to.middle
        one = self.put("arm_" + room.who, x0, 262 - 262 + y0, 262, joint=(6, 17), angle=math.degrees(math.atan2(y1 - y0, x1 - x0)), scale=0.2)
        one.grow(1, 0.15)
        part = 1 if self.found == 0 and self.learning else 0.55 if self.found < 3 else 0.34
        line = hint(self, x0, y0, x1, y1, part)
        room.house.parts += [one, line]

    def lights(self, stop):
        """The lights go on in the next house."""
        for room in stop.rooms:
            if room.role:
                room.lit = True
        self.sound("switch")

    def goes_dark(self, stop):
        for room in stop.rooms:
            room.lit = False
        self.sound("breaker")

    def wrong_one(self, room):
        case, face, stop = self.case, room.face, room.house
        case.wrong += 1
        self.row = 0
        self.bad(self.thor)
        room.lit = room.who is None
        if case.wrong > (3 if self.found < WANTED[0] else 1):
            self.call("You lost the trail.", "Somebody says something else now")
            self.news = 1.8
            if room.who:
                face.say("Not me.", 2)
            self.goes_dark(stop)
            self.unpin()
            self.opens_case()
            return self.next_house(stop.x + HOUSE)
        rumor = case.kind == "split" and room.role == "wrong" and room.line
        self.next_house(stop.x + HOUSE, again=True)
        if not room.who:
            self.call(case.text, "Nobody's in there. Fly to the light")
            return self.after(0.3, self.lights, self.ahead)
        to = next(r for r in self.ahead.rooms if r.role in ("way", "end"))
        ask = "Ask %s." % ("her" if her(to.who) else "him")
        if rumor:                                        # and he can read why that one was wrong
            stop.rooms[1 if room.up else 0].lit, self.reads = False, 1
            card = self.card(stop.x + HOUSE / 2, (LOWER if room.up else UPPER) + 48, 266, room.line)
            card.pop(1.15)
            stop.parts.append(card)
            self.call(case.text, "Nobody checked that. Fly to where the arm points")
        else:
            self.call(case.text, "Fly to where the arm points")
        self.points_on(room, ask if rumor else "Not me. " + ask)

    # ---- what comes next in the street

    def gap(self, stop, x, wide):
        """What hangs between two houses. In the storm the first lamp is out."""
        stormy = self.stormy() and wide == GAP and self.part == "swings" and chance(0.45)
        if stormy:
            wide = 330
            self.lamp(stop, x + 110, dark=True)
            self.lamp(stop, x + 230)
        elif wide == LONG_GAP:
            self.lamp(stop, x + 110)
            self.lamp(stop, x + 310)
        else:
            self.lamp(stop, x + 110)
        self.wire(stop, x - 4, x + wide + 4)
        return x + wide

    def stormy(self):
        return self.clock is not None and self.clock < 28

    def next_house(self, x, again=False):
        """Builds the next house. One room is right, and later there's light in the other one, too."""
        case = self.case
        if not again:
            case.houses -= 1
        last = case.houses <= 0
        up = case.last_up if again else chance(0.5)
        if last and not case.upstairs:
            up = True
        if case.kind == "first" or case.steps == 0:
            up = True if case.kind == "first" else up
        case.last_up = up
        right = self.last_room(case) if last else dict(kind=random.choice(ANYWHERE), role="way", who=self.someone())
        other = dict(kind="bath" if chance(0.4) else random.choice(ANYWHERE))
        if last and case.kind in ("split", "circle"):
            other = self.rumor_room(case)
        elif not again and case.steps and case.kind != "first" and self.found:
            other = dict(kind=random.choice([k for k in ANYWHERE if k != right["kind"]]), role="wrong", who=self.someone())
        start = self.here
        door = self.gap(start, x, GAP)
        self.ahead = self.house(door, right if up else other, other if up else right)
        for room in self.ahead.rooms:
            room.lit = False
        if case.kind == "first":
            self.ahead.only = up
        if case.steps == 0:
            self.first_says()

    def first_says(self):
        """The first one of a new claim says it out loud, and only there is light."""
        case, stop = self.case, self.ahead
        for room in stop.rooms:
            room.lit = room.role == "way" or room.role == "end"
            if room.lit and room.face:
                self.speaks(room, case.text, None)
        if case.kind == "first":
            return self.call(case.text, "Hold Space to swing, let go to fly")
        self.after(self.news, self.asks, case)

    news = 0                                             # so long he reads how the last one went, before the next one comes

    def asks(self, case):
        if case is self.case and case.steps == 0 and case.wrong == 0 and self.part == "swings":
            self.call(case.text, "Is that true? Fly to the light")

    def last_room(self, case):
        """Whoever is at the end of it: somebody who checked it, or somebody who only heard it."""
        kind = case.kind
        checks = kind in ("first", "split", "number") or kind == "one" and (case.claim.true or chance(0.5))
        if kind == "circle":
            checks = False
        return self.with_a_line(case.claim.checked if checks else case.claim.heard, "end", ("music", "bakery", "sewing"))

    def rumor_room(self, case):
        """The other one in the last house, who only heard it."""
        return self.with_a_line(case.claim.heard, "end" if case.kind == "circle" else "wrong", ("bedroom", "nursery"))

    def with_a_line(self, said, role, rooms):
        """Somebody who can really say that, in the room where that thing lies around."""
        has, line = said
        return dict(kind=place_of(has) or random.choice(rooms), role=role, who=self.someone(student=claims.from_a_student(has, line)), has=has, line=line)

    def next_sheets(self, stop):
        """Two wet sheets hang across the street, and he goes through the one he believes."""
        case, x = self.case, stop.x + HOUSE
        door = self.gap(stop, x, LONG_GAP)
        sheets = self.ahead = Sheets(door)
        low = "FALSE" if case.end == "checked" and not case.claim.true else "NOBODY CHECKED IT"
        if case.end == "checked" and case.claim.true and chance(0.5):
            low = "FALSE"
        sheets.parts.append(self.said)                   # he can look at it until he has flown through one of them
        sheets.right = case.end == "checked" and case.claim.true
        sheets.low = low
        for y, text in ((UPPER, "TRUE"), (LOWER, low)):
            paper = self.put("sheet", door + 62, y + 41, 264, swings=2)
            size = 3 if len(text) < 6 else 2
            rows = [text] if size == 3 else ["NOBODY", "CHECKED IT"]
            color = "#0f7f74" if text == "TRUE" else "#a8283a" if text == "FALSE" else "#4a3a78"
            words = [Words(t, door + 62, y + (20 if size == 3 else 2 + 26 * i), size=size, color=color) for i, t in enumerate(rows)]
            sheets.papers.append((paper, words))
            sheets.parts += [paper] + words
        self.wire(stop, door - 60, door + 190, 34)
        if case.kind == "first":
            sheets.only = False
            paper, words = sheets.papers[0]              # the first time there's only one to pick, and the other one is dark
            paper.tint, words[0].color = "#77705f", "#1d3f3b"
        self.street.append(sheets)

    def rips(self, sheets, up):
        """RIP. Two halves and a lot of bits, and then he knows if he was right."""
        paper, words = sheets.papers[0 if up else 1]
        x, y = paper.x, paper.y - paper.z - 41
        for one in [paper] + words:
            one.remove()
        self.sound("rip")
        self.shake(5, 0.2)
        self.freeze(0.05)
        case, right = self.case, up == sheets.right and self.swung      # nobody finds out anything by bouncing along down there
        self.news = 1.8
        halves = [self.put(p, x + dx, y + 41, 272) for p, dx in (("sheet_a", -28), ("sheet_b", 28))]
        for one, away in zip(halves, (-50, 70)):
            if right or away < 0:
                self.run(self.falls_off(one, away))
        if right:
            self.found += 1
            self.row += 1
            self.good((x, y), 30, "%s!" % ("True" if up else "False" if sheets.low == "FALSE" else "Nobody checked it"))
            self.burst("stars", (x, y), 10)
            self.best("found out", self.found)
            self.call(case.text, "You got %d right" % self.found)
            for n, many in enumerate(WANTED):
                if self.found >= many:
                    self.earn(n + 1)
            want = WANTED[0] if self.found < WANTED[0] else WANTED[1]
            self.goal(min(self.found, want), want)
        else:
            halves[1].remove()
            self.on_his_face()
            self.bad(self.thor)
            self.row = 0
            self.call(case.text, "Hold Space and swing to one of them" if up == sheets.right else
                      "No, it was " + ("true" if sheets.right else "false" if sheets.low == "FALSE" else "never checked"))
        self.unpin()
        if self.learning:
            self.learning, self.clock = False, 45 + 3 * min(2, self.lost_rounds)
        self.opens_case()
        self.next_house(sheets.x + HOUSE)
        self.swung = False

    def on_his_face(self):
        """The wrong one sticks to his face for a moment."""
        page = Actor("sheet_b", scale=0.55, shadow=False)
        self.thor.attach(page, 8, 6)
        self.after(0.8, page.remove)

    def falls_off(self, one, away):
        one.turn(away * 2.4, 0.9)
        yield one.toss(one.x + away, 274, 0.8, high=30)
        one.remove()

    def opens_case(self):
        """The next thing somebody says, and it gets harder the later it is."""
        left = self.clock if self.clock is not None else 70
        n = self.found
        if n < 2:
            self.case = Case(self.plain.pop(0), "one", 2)          # first he gets to know how it works
        elif left < 17 and self.circle:
            self.case, self.circle = Case(self.circle, "circle", 2), None
        elif left < 29 and self.numbers and self.case.kind != "number":
            claim = self.numbers.pop()
            self.case = Case(claim, "number", max(2, len(claim.numbers)))
        elif left < 46 and self.case.kind not in ("split",):
            self.case = Case(self.plain.pop(0), "split", 2)
        else:
            self.case = Case(self.plain.pop(0), "one", random.choice((2, 3)))

    def time_up(self):
        """He may finish the house he's in, and then the water comes."""

    # ---- his thread and how he looks

    def pin(self, x, y, out=False):
        if out or not self.pinned:
            self.pinned.append(None)
        self.pinned.append((x, y))
        self.trail.points = self.pinned

    def unpin(self):
        """The thread falls down."""
        self.pinned = []
        self.trail.points = []

    def demo(self):
        """He swings along behind the start sign and goes where they point."""
        self.auto = False
        self.run(self.play())
        yield 0.8
        self.auto = True
        yield 0.2
        for _ in range(60 * 15):
            self.auto = self.pilot()
            yield

    def pilot(self):
        man, stop = self.man, self.ahead
        if stop is None or stop.kind != "house":
            return False
        up = [room.up for room in stop.rooms if room.role in ("way", "end")] != [False]
        if self.part == "dives":
            return not up
        if self.part != "swings":
            return False
        if man.lamp is None:
            return man.vy > -60 and any(not one.dark and man.x + 14 < one.x < stop.x for one in self.lamps)
        angle = math.degrees(math.atan2(man.x - man.lamp, man.y - LAMP))
        return man.vx <= 0 or angle < ((52 if up else -6) if stop.x - man.lamp < 150 else 40)

    def show_him(self):
        man, thor = self.man, self.thor
        if self.part not in ("waits", "swings"):
            return
        thor.x, thor.flip = man.x, False
        if self.inside:
            thor.picture, thor.joint = ("ball_thor", "middle") if self.inside["clean"] else ("fly_4", "middle")
            thor.angle += 22 if self.inside["clean"] else 9
            thor.z = 270 - man.y
            self.thread.points = self.dots.points = []
            return
        if man.lamp is not None:
            far = math.sqrt((man.lamp - man.x) ** 2 + (LAMP - man.y) ** 2) or 1
            ux, uy = (man.lamp - man.x) / far, (LAMP - man.y) / far
            thor.picture, thor.joint = "hang", (20, 4)
            thor.x, thor.z, thor.angle = man.x + 34 * ux, 270 - man.y - 34 * uy, math.degrees(math.atan2(ux, -uy))
            self.thread.points = [(man.lamp, LAMP), (man.x + 36 * ux, man.y + 36 * uy)]
        else:
            thor.picture, thor.joint = "fly_1" if man.stuck > 0 else "fly_4" if man.vy < 60 else "fly_2", "middle"
            thor.angle, thor.z = max(-35, min(40, man.vy / 7)), 270 - man.y
            k = min(1, man.thrown) if man.aims is not None else 0
            self.thread.points = [(man.x + 14, man.y - 10), (man.x + 14 + (man.aims - man.x - 14) * k, man.y - 10 + (LAMP - man.y + 10) * k)] if k else []
        self.shows_the_way(man)

    def shows_the_way(self, man):
        """Dots where he would fly, and they turn teal when that's the room somebody points at."""
        if man.lamp is None or self.ahead is None or self.found > 3 and self.streak:
            self.dots.points = []
            return
        dots, y = man.way(self.ahead.x)
        if y is None or man.x < man.lamp - 60:
            self.dots.points = []
            return
        up, good = y < MIDDLE, None
        if self.ahead.kind == "house":
            good = [r.up for r in self.ahead.rooms if r.role in ("way", "end")]
        self.dots.color = "#5ff0dc" if good is not None and up in good and 30 < y < 240 else "#ffb2a6"
        points = []
        for x, y in dots:
            points += [(x - 1, y), (x + 2, y), None]
        self.dots.points = points


def wrapped(text, most=LETTERS):
    """The words in lines that aren't too long."""
    rows = [""]
    for word in text.split(" "):
        if rows[-1] and len(rows[-1]) + 1 + len(word) > most:
            rows.append("")
        rows[-1] = (rows[-1] + " " + word).strip()
    return rows


def hint(game, x0, y0, x1, y1, part):
    from minigame import Line
    return Line(game.dashes(x0 + 74 * math.cos(math.atan2(y1 - y0, x1 - x0)), y0 + 74 * math.sin(math.atan2(y1 - y0, x1 - x0)), x1, y1, part), HINT, 2)
