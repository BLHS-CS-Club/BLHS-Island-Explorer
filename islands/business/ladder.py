"""Year 2. The student store at lunch. Thor rolls along its shelves on a ladder, and what he drops lands in somebody's hands."""
import math
import random

from minigame import Actor, KeyPlate, chance, clamp, pictures
from till import STUDENTS, Till

pictures("window_rain.png", 56, 260, "rain_1 rain_2 rain_3", whole=True)

PLACES = (105, 186, 267, 348, 429, 510)                # six places on every board
BOARDS = (102, 166, 228)                               # the three boards, and things stand on them
PEOPLE = (64, 193, 306, 419, 552)                      # where the customers stand, with their backs to us
LEFT, RIGHT = 74, 541                                  # the ends of the brass rail
FEET, DOWN, BACKS = 263, 266, 332                      # the foot of the ladder, where things get caught, and the feet of the customers
LAMPS = ((2, 0), (4, 1), (2, 2))                       # a lamp stands there, and nothing gets sold
TOYS = {(3, 0): "toy_panther", (0, 1): "folded"}
PAYS = {"chips": 2, "beanie": 12, "white_shirt": 15, "black_shirt": 20, "hoodie": 30}
FAST, PUSH, FALLS = 430, 1300, 640
BEFORE = {(0, 0): "hoodie", (5, 0): "white_shirt", (0, 2): "chips", (3, 1): "hoodie", (5, 2): "chips", (1, 1): "white_shirt"}


class Ladder(Till):
    title = "Lunch at the DEN"
    scene = "den"
    how = "You work in the student store. Roll to what people want, grab it, and drop it into their hands before they give up."
    asks = "Give them what they want: $%d so far"
    controls = [("left right", "roll"), ("up down", "climb"), ("space", "take it, and drop it"), ("click", "where he should go, he takes it or drops it there")]
    arrows_by = "click"
    goals = (220, 480, 700)
    school = "In Retail Management you run the student store, and you pick what goes on the shelves."
    darkness = 0.12
    day = 92
    who_comes = STUDENTS
    sounds_like = "class"
    praise = "What lies right next to the chips sells too."

    def set_up(self):
        self.errand = None                             # where a click sent him, and who's waiting there
        self.ladder = Actor("ladder", 330, FEET - 1, shadow=False)
        self.thor = Actor("thor", 330, FEET, face="north", shadow=False)
        self.board, self.speed, self.high, self.slips = 2, 0, FEET - BOARDS[2] - 24, 900 + 250 * self.lost_rounds
        self.arm, self.shelf, self.crates, self.lights = [], {}, [], []
        self.line, self.back = [None] * 5, [0] * 5     # who stands at the counter, and when the next one comes
        self.lunch, self.wants, self.waits_for = False, ("chips", "chips", "white_shirt"), 26 + 6 * self.lost_rounds
        self.run_of = self.stood = self.count = 0
        self.torch, self.first, self.dark, self.pointer = None, None, False, None
        self.spark, self.rolling = 0, False
        self.tip = KeyPlate("space", "Take it", self.thor, 0, 0)
        self.tip.show()
        self.mark = Actor(None, 0, 0, shadow=False)    # the arrow over a customer hangs here, so it's above what they want
        self.sure, self.did, self.target, self.wrong, self.told, self.row, self.arrow = 0, 0, None, -9, False, 0, None
        for place, what in BEFORE.items():
            self.puts(place, what)
        for (c, b), what in TOYS.items():
            Actor(what, PLACES[c], BOARDS[b], layer="floor", shadow=False)
        self.till = Actor("till", 590, 291, shadow=False)
        self.rain = Actor("rain_1", 8, 100, z=100 - 272, layer="floor", alpha=0.8, shadow=False)
        self.neon = Actor("neon_off", 605, 100, z=100 - 232, layer="floor", alpha=0, shadow=False)
        self.bulbs = Actor("bulbs_off", 320, 48, layer="floor", alpha=0, shadow=False)
        self.eyes = Actor("cat_eyes", 0, 0, layer="screen", alpha=0, shadow=False)
        self.run(self.flickers())
        self.cat = Actor("cat-asleep", PLACES[4], BOARDS[0], layer="floor", shadow=False)
        self.cat.place = (4, 0)

    def puts(self, place, what):
        """Four of them on a board."""
        row = Actor(what + "_row", PLACES[place[0]], BOARDS[place[1]], layer="floor", shadow=False, what=what, place=place)
        self.shelf[place] = row
        return row

    def flickers(self):
        """The neon has bad moments, and every second bulb goes on and off."""
        while True:
            for off in (0.9, 0, 0.7, 0):
                self.neon.alpha = off
                yield 0.07
            for i in range(random.randint(2, 5)):
                self.bulbs.alpha = 1 - self.bulbs.alpha
                yield 0.9

    # ---- the day

    def play(self):
        """Two people come before the bell rings, one for the chips and one for a shirt further up. They wait as long as it takes."""
        for i, what, name in ((3, "chips", "the chips"), (4, "white_shirt", "the white shirts")):
            self.first = who = self.comes(i, what)
            many, said = self.count, None
            while self.count == many:
                has = what in [thing.what for thing in self.arm]
                line = ("Roll to " if self.target and self.target in self.shelf.values() and self.which_board(self.target) == self.board else "Climb up to ") + name
                key = "Click" if self.errand or self.pointer else "Press Space"
                now = said if who.served else key + " to drop it" if self.buyer() else "Roll to the customer" if has else key + " to take one" if self.takes_here() else line
                if now != said and (self.target or now != line):      # he knows where to only after the first look
                    said = now
                    self.call(now)
                yield
        self.first, self.clock, self.did = None, self.day, self.time
        self.sound("school_bell")
        self.news("10:27, first lunch", "You can carry three things at once", 5)
        self.back = [self.time + 8, 0, self.time + 1, self.time + 2, self.time + 15]
        self.lunch = True
        yield from self.when(80)
        self.wants = ("chips", "chips", "white_shirt", "hoodie", "hoodie")
        self.news("Now they want hoodies too", "A hoodie is $30", 4)
        yield from self.when(62)
        yield from self.truck()
        self.wants, self.waits_for = ("chips", "chips", "chips", "chips", "white_shirt", "hoodie", "beanie"), 23 + 6 * self.lost_rounds
        self.sound("school_bell")
        self.news("11:28, second lunch", "Most people want chips", 4)
        self.lunch = True
        yield from self.when(40)
        self.slips = 330 + 250 * self.lost_rounds
        self.news("The roof leaks", "The ladder rolls a lot farther now", 5)
        self.run(self.drips())
        yield from self.when(29)
        for dark in (0.6, 0.12, 0.7, 0.12):
            self.darkness = dark
            self.sound("switch")
            yield 0.12
        yield from self.when(25)
        yield from self.blackout()

    def drips(self):
        """Water comes through the roof and runs along the brass rail."""
        while self.clock:
            self.burst("drops", (random.randint(LEFT, RIGHT), 50), 2)
            yield 0.3

    def comes(self, i, wants=None):
        """The next one steps up to the counter."""
        have = [row.what for row in self.shelf.values() if row]
        what = wants or random.choice([w for w in self.wants[min(self.lost_rounds, 2) if self.wants[2] == "chips" else 0:] if w in have])
        easy = self.ahead() if self.clock else 0
        if (easy < 0 or self.lost_rounds) and not wants and chance(0.5 + 0.15 * self.lost_rounds):
            # when it doesn't go well, or didn't last time, the next one wants something he has already
            what = max([t.what for t in self.arm if not t.crate and t.what in self.wants] or [what], key=lambda it: PAYS[it])
        who = Actor(self.faces.pop(0), PEOPLE[i], BACKS + 70, face="north", shadow=False, i=i, wants=what, served=False, left=self.waits_for - 3 * easy, phone=None, warned=False, leaving=False)
        who.glide(who.x, BACKS, 0.3)
        who.say(None, None, what)
        if self.dark:
            who.phone = Actor("phone", who.x + 19, BACKS + 1, z=44, shines=36, shadow=False)
        self.line[i] = who
        return who

    def leaves(self, who):
        """Away from the counter, and a second later it's the next one's turn."""
        if who.leaving:
            return
        who.leaving = True
        if self.line[who.i] is who:
            self.line[who.i] = None
            self.back[who.i] = max(self.back[who.i], self.time + 0.8)
        who.hush()
        who.bar, who.lit = None, False
        if who.phone:
            who.phone.remove()
        yield who.glide(who.x, BACKS + 80, 0.35)
        self.faces.append(who.picture)
        for thing in list(who.carrying):
            thing.remove()
        who.remove()

    def everybody_out(self):
        self.lunch = False
        for who in self.line:
            if who:
                self.run(self.leaves(who))

    def truck(self):
        """Three crates come in while everybody's in class, and where he puts them is up to him. The clock stands still."""
        self.everybody_out()
        self.sound("door_open")
        for i in range(12):
            leaf = Actor(random.choice(("maple-leaf", "red-leaf", "yellow-leaf", "round-leaf")), 640 + 14 * i, 300, z=random.randint(40, 200), layer="air", angle=30 * i, shadow=False)
            leaf.turn(leaf.angle + random.choice((-400, 400)), 2.6)
            self.after(2.7, leaf.remove)
            leaf.glide(random.randint(60, 420), 300 + random.randint(0, 40), 1.6 + random.random())
        left, self.clock = self.clock, None
        self.call("Roll to a crate and take it", "The truck's here, and nobody else comes until you're done")
        for i, what in enumerate(("hoodie", "beanie", "black_shirt")):
            crate = Actor("crate_" + what, 720 + 90 * i, FEET + 17, shadow=False, what=what, home=PEOPLE[1] + 113 * i)
            self.crates.append(crate)
            crate.glide(crate.home, crate.y, 0.7 + 0.2 * i)
        self.sound("crate")
        for b in range(3):
            for c in range(6):
                if self.is_free((c, b)):
                    light = Actor("glow", PLACES[c], BOARDS[b] + 6, layer="floor", shadow=False, alpha=0.0, place=(c, b))
                    self.lights.append(light)
        end, said = self.time + 16 + 3 * self.lost_rounds, None
        while self.time < end and (self.crates or [t for t in self.arm if t.crate]):
            now = "Put it next to the chips" if [t for t in self.arm if t.crate] else "Roll to a crate and take it"
            if said and now != said:
                self.call(now, "What's next to the chips sells too")
            said = now
            yield
        self.call()
        for crate in self.crates + [t for t in self.arm if t.crate]:
            # whatever he leaves goes into the last corner by itself
            free = max([light.place for light in self.lights if light.place not in self.shelf], key=lambda p: min(abs(p[0] - c) + 3 * abs(p[1] - b) for (c, b), row in self.shelf.items() if row and row.what == "chips"))
            self.shelf[free] = None                    # taken, so the next one goes somewhere else
            self.run(self.bursts(crate, free))
        self.crates = []
        self.arm = [t for t in self.arm if not t.crate]
        yield 0.7
        for light in self.lights:
            light.remove()
        self.lights = []
        self.clock, self.did = left, self.time

    def bursts(self, crate, place):
        """A crate goes onto a board and falls apart, and four of them hang there."""
        if self.cat.place == place:
            self.cat_goes()
        for light in self.lights:
            if light.place == place:
                light.gone_by = True
        self.shelf[place] = None
        crate.stop()
        crate.crate = False
        yield crate.toss(PLACES[place[0]], FEET - 2, 0.16, 6, FEET - 2 - BOARDS[place[1]])
        self.burst("dust", (PLACES[place[0]], BOARDS[place[1]] - 8), 8)
        self.shake(3, 0.2)
        self.sound("crate")
        crate.remove()
        self.puts(place, crate.what).pop(1.3)
        beside = self.beside(place)
        if "chips" in (beside, crate.what) and beside:
            self.float("Next to the chips", (PLACES[place[0]], BOARDS[place[1]] - 30), "good")
            self.burst("stars", (PLACES[place[0]], BOARDS[place[1]] - 16), 6)

    def blackout(self):
        """The power goes out, and tonight's the Blackout game. Everybody needs a black shirt, and they hang on a black wall."""
        self.everybody_out()
        self.shake(5, 0.4)
        self.sound("breaker")
        self.dark = True
        self.darkness = 0.97
        self.call()
        yield 1.3
        self.torch = Actor(None, self.thor.x, 200, shines=78)
        self.wants, self.waits_for, self.sure = ("black_shirt",) * 6 + ("chips",), 22 + 6 * self.lost_rounds, 0
        self.lunch = True
        self.news("The power's out", "Most people need a black shirt for tonight", 6)
        self.run(self.storm())
        self.cat_goes()
        yield from self.when(0.1)
        self.clock = None
        yield from self.light_again()

    def storm(self):
        """Every six seconds lightning shows him the whole store for a moment."""
        yield 2.5
        while self.dark:
            self.darkness = 0.3
            self.after(0.5, self.sound, "thunder")
            yield 0.3
            if self.dark:
                self.darkness = 0.97
            yield random.uniform(5.5, 7)

    def light_again(self):
        self.lunch = self.dark = False
        self.call()
        lamps = []
        for i in range(6):
            # one bulb after the other
            lamps.append(Actor(None, 40 + 112 * i, 120, shines=110))
            self.sound("switch")
            yield 0.16
        self.torch.remove()
        self.torch = None
        self.sound("breaker")
        self.darkness = 0
        self.after(0.6, lambda: [lamp.remove() for lamp in lamps])
        for i, who in enumerate(self.line):
            if who:
                who.hush()
                who.bar, who.lit = None, False
                if who.phone:
                    who.phone.remove()
                    who.phone = None
                if not who.carrying:
                    who.lift(Actor("black_shirt"))
        self.cheer(None, 1.6)
        yield 2
        yield self.banner("Closed", None, 1.8)
        self.closes("Closed", ("You made $%d at lunch, and part of it in the dark." % self.score if self.score else "Everybody left without their chips today."))

    # ---- everything that moves

    def update(self, dt):
        self.rain.picture = "rain_%d" % (1 + int(self.time * 9) % 3)
        self.rolls(dt)
        self.reaches()
        self.guides()
        for i, who in enumerate(self.line):
            if who:
                far = self.ladder.x - who.x
                who.face = "north-west" if far < -90 else "north-east" if far > 90 else "north"
                if self.lunch and not who.served and who is not self.first:
                    who.left -= dt
                    who.bar = who.left / 8 if who.left < 8 else None
                    if who.left < 5 and not who.warned:
                        who.warned = True              # the bar is small, so they move too
                        who.wiggle()
                    if who.left < 0:
                        who.served = True
                        who.say("Never mind", 1)
                        self.loses(who, "", "Look at the bars, because whoever has a short one leaves next.")
                        self.after(0.7, self.leaves, who)
            elif self.lunch and self.time > self.back[i] and self.faces:
                self.comes(i)

    def rolls(self, dt):
        """The arrows push the ladder, and it rolls on when he lets go. With the mouse it goes to where that points."""
        push, x = self.arrows[0], self.ladder.x
        if self.mouse_moved:
            self.pointer = self.mouse
        if self.arrows != (0, 0):
            self.pointer = self.errand = None
        goal = self.errand or self.pointer
        if goal:
            far = clamp(goal[0], LEFT, RIGHT) - x
            stops = self.speed * abs(self.speed) / (2.8 * PUSH)
            push = 0 if abs(far) < 5 and abs(self.speed) < 60 else 1 if far > stops else -1
            self.climbs(self.board_at(goal[1]))
        if push:
            harder = 1.5 if push * self.speed < 0 or goal else 1
            self.speed = clamp(self.speed + push * PUSH * dt * harder, -FAST, FAST)
        else:
            slower = (self.slips if not goal else PUSH) * dt
            if abs(self.speed) < 150 and min(abs(place - x) for place in PLACES) < 16:
                slower *= 2.5                          # the wheels click into place in front of a shelf
            self.speed = 0 if abs(self.speed) <= slower else self.speed - math.copysign(slower, self.speed)
        x += self.speed * dt
        if x < LEFT or x > RIGHT:
            self.bumps(abs(self.speed))
            self.speed *= -0.32
            x = clamp(x, LEFT, RIGHT)
        self.ladder.x = x
        if self.errand:
            self.arrives()
        lean = clamp(self.speed / FAST, -1, 1)
        if abs(lean) > 0.85 and self.time > self.spark:
            self.spark = self.time + 0.13
            self.burst("sparks", (x - 14 * lean, 52), 2)
        if abs(lean) > 0.3 and not self.rolling:
            self.sound("wheel")
        self.rolling = abs(lean) > 0.3
        self.high += (FEET - BOARDS[self.board] - 24 - self.high) * min(1, dt * 22)
        self.thor.x, self.thor.z = x + 3 * lean, self.high
        self.thor.angle = 7 * lean
        self.thor.face = "north" if abs(self.speed) < 70 else "east" if self.speed > 0 else "west"
        self.stood = self.stood + dt if abs(self.speed) < 60 else 0
        if self.stood > 0.3 and self.run_of:
            self.run_of = 0
        for i, thing in enumerate(self.arm):
            side = -1 if lean < -0.1 else 1
            thing.x, thing.y, thing.z = self.thor.x + side * (17 + 2 * i), FEET + 1 + i, self.high + 20 + (11 if not thing.crate else 0) * i
            thing.angle = (3 + 3 * i) * math.sin(self.time * 9 + i) if len(self.arm) > 2 else 0     # three is all he can hold
        if self.torch:
            self.torch.x, self.torch.y = self.thor.x + 50 * lean, BOARDS[self.board] - 14
        c, b = self.cat.place
        # in the dark there's nothing to see of her but two eyes
        self.eyes.x, self.eyes.y = PLACES[c] - 1, BOARDS[b] - 14
        self.eyes.alpha = 1 if self.dark and self.time % 3.1 > 0.2 and abs(self.torch.x - PLACES[c] if self.torch else 99) > 60 else 0
        for light in self.lights:
            holds = [t for t in self.arm if t.crate]
            want = 0 if not holds or getattr(light, "gone_by", False) else 0.95 if self.next_to_chips(light.place) else 0.4
            light.alpha += (want - light.alpha) * min(1, dt * 8)

    def bumps(self, much):
        """Full speed into the end of the rail."""
        if much > 200:
            self.shake(3, 0.2)
            self.sound("wheel")
            self.burst("sparks", (self.ladder.x, 46), 6)

    def is_free(self, place):
        return place not in self.shelf and place not in LAMPS and place not in TOYS and place != self.cat.place

    def here(self):
        """The place on the shelf he's at right now."""
        c = min(range(6), key=lambda c: abs(PLACES[c] - self.ladder.x))
        return (c, self.board) if abs(PLACES[c] - self.ladder.x) < 47 else None

    def lands(self):
        """Where something comes down that he drops right now, and in how many seconds."""
        seconds = math.sqrt(2 * (DOWN - BOARDS[self.board] + 8) / FALLS)
        return clamp(self.ladder.x + 0.8 * self.speed * seconds, 20, 620), seconds

    def buyer(self):
        """Somebody who's right where it comes down and wants something he has."""
        x = self.lands()[0]
        have = [thing.what for thing in self.arm if not thing.crate]
        them = [who for who in self.line if who and not who.served and who.wants in have and abs(who.x - x) < 42 + 6 * self.lost_rounds]
        return min(them, key=lambda who: abs(who.x - x)) if them else None

    def reaches(self):
        """The dots, and a light on whoever would catch it."""
        buyer, here = self.buyer(), self.here()
        for who in self.line:
            if who:
                who.lit = who is buyer
        for place, row in self.shelf.items():
            if row:
                row.lit = place == here and len(self.arm) < 3 and not buyer
        for crate in self.crates:
            crate.lit = self.crate_here() is crate
        things = [t for t in self.arm if not t.crate]
        if things and not self.over:
            x = self.lands()[0]
            z = DOWN - BOARDS[self.board] + 8
            self.aim(things[-1], x, FEET + 40, z / 4, FEET + 40 - DOWN)

    def crate_here(self):
        """A crate on the counter right below him."""
        if self.board != 2 or [t for t in self.arm if t.crate]:
            return None
        return next((crate for crate in self.crates if abs(crate.x - self.ladder.x) < 48), None)

    # ---- what helps him

    def takes_here(self):
        """The row right next to him, when somebody down there still needs one of those."""
        row = self.shelf.get(self.here()) if self.here() else None
        return row if row and len(self.arm) < 3 and row.what in self.missing() else None

    def missing(self):
        """What people want and he doesn't have yet, and whoever leaves first is first."""
        have, need = [thing.what for thing in self.arm], []
        for who in sorted([who for who in self.line if who and not who.served], key=lambda who: who.left):
            if who.wants in have:
                have.remove(who.wants)
            else:
                need.append(who.wants)
        return need

    def next_step(self):
        """Where he could go now, and on which board that is. It stays the same until it's done."""
        have = [thing.what for thing in self.arm if not thing.crate]
        if len(have) < len(self.arm):
            free = [light for light in self.lights if self.is_free(light.place)]
            them = [light for light in free if self.next_to_chips(light.place)] or free
        elif self.crates:
            them = self.crates
        else:
            them = [who for who in self.line if who and not who.served and who.wants in have]
            need = self.missing()[:1]
            if not them:
                them = [row for row in self.shelf.values() if row and row.what in (have if len(have) > 2 else need)]
        if self.target not in them:
            x = self.ladder.x
            self.target = min(them, key=lambda it: abs(it.x - x) + 60 * abs(self.which_board(it) - self.board)) if them else None
        return self.target

    def which_board(self, it):
        """The board he has to be on for it. Customers catch it from everywhere."""
        return 2 if it in self.crates else self.board if it in self.line else it.place[1]

    def guides(self):
        """The key he needs hangs over him, and an arrow shows where to go. That's for somebody new, after a mistake, and when he stands around."""
        busy = self.lunch or self.first or self.lights
        step = self.next_step() if busy and not self.over else None
        new = self.first or self.lights or self.sure < 5 + 3 * self.lost_rounds or self.time - self.did > 6
        mouse = self.errand or self.pointer
        key = "click" if mouse else "space"
        held = next((thing for thing in self.arm if thing.crate), None)
        if not step or not new:
            self.arrow = None
            self.point()
            return self.tip.show()
        self.tip.aside = 0, 0
        if not self.board and self.time < self.quiet and abs(self.ladder.x - 320) < 190:
            self.tip.aside = 92, 69                    # all the way up the news would be in front of it
        self.arrow = None
        if self.tip.text[:7] in ("[space]", "[click]") and self.tip.text != "[click] the arrow" and self.tip.now:
            self.point()                               # he's there, and the arrow would hang in front of the words
        elif step in self.line:
            self.mark.x, self.mark.y, self.mark.z = step.x, BACKS, BACKS - 222
            self.point(self.mark)
            self.arrow = step, 222, 290
        else:
            self.point(step)
            self.arrow = (step, FEET - 38, 250) if step in self.crates else (step, step.y - (0 if step in self.lights else 34), step.y - 14)
        if held and self.here() and self.is_free(self.here()):
            self.tip.show(key, "Put it here", now=step.place == self.here())
        elif self.crate_here():
            self.tip.show(key, "Take it")
        elif self.buyer():
            self.tip.show(key, "Drop it")
        elif not held and self.takes_here():
            self.tip.show(key, "Take it")
        elif len(self.arm) > 2 and not held and step is self.shelf.get(self.here()):
            self.tip.show(key, "Put it back")
        elif mouse:
            self.tip.show("click", "the arrow")
        elif self.which_board(step) != self.board:
            self.tip.show("up" if self.which_board(step) < self.board else "down", "Climb")
        else:
            side = 1 if step.x > self.ladder.x else -1
            self.tip.show("right" if side > 0 else "left", "Roll", now=self.speed * side < 60)

    def loses(self, at, why, tip, dollars=0):
        """After a mistake the keys come back for a while."""
        self.sure = min(self.sure, 3)
        Till.loses(self, at, why, tip, dollars)

    # ---- what he does

    def climbs(self, board):
        if board != self.board and 0 <= board <= 2:
            self.board = board
            self.sound("step_wood")

    def press(self, key):
        if key == "up":
            self.climbs(self.board - 1)
        elif key == "down":
            self.climbs(self.board + 1)
        elif key == "space":
            self.does()

    def click(self, x, y, thing):
        """He rolls to where somebody clicks, and does it there. A click on the arrow means what it points at."""
        if self.arrow and abs(x - self.arrow[0].x) < 22 and self.arrow[1] - 48 < y < self.arrow[1] + 6:
            x, y = self.arrow[0].x, self.arrow[2]
        who = next((who for who in self.line if who and not who.served and abs(who.x - x) < 46), None) if y > 214 else None
        crate = next((crate for crate in self.crates if abs(crate.x - x) < 40), None) if y > 190 else None
        shelf = min(PLACES, key=lambda place: abs(place - x))
        self.errand = (crate.x if crate else who.x if who else shelf if y < 214 else x, y, None if crate else who)

    def arrives(self):
        """Close enough for what somebody clicked on."""
        x, y, who = self.errand
        if who and (who.served or who not in self.line):
            self.errand = None
        elif abs(self.lands()[0] - x) < 16 if who else abs(self.ladder.x - x) < 24 and self.board == self.board_at(y):
            self.errand = None
            if who and not self.buyer():
                who.wiggle()                           # he has nothing for her
            else:
                self.does(True)

    def board_at(self, y):
        return min(range(3), key=lambda b: abs(BOARDS[b] - 14 - y))

    def does(self, on_purpose=False):
        """One key for everything. It drops what somebody down there wants, and otherwise it takes what's next to him."""
        buyer, here, crate = self.buyer(), self.here(), self.crate_here()
        held = next((t for t in self.arm if t.crate), None)
        if held:
            if here and self.is_free(here):
                self.arm.remove(held)
                self.run(self.bursts(held, here))
            else:
                held.wiggle()
        elif crate:
            self.crates.remove(crate)
            crate.stop()
            crate.crate = True
            self.arm.append(crate)
            crate.pop()
            self.sound("board")
        elif buyer:
            self.drops(buyer)
        elif self.dark and here == self.cat.place:
            self.meow()
        elif here in self.shelf and self.shelf[here]:
            if len(self.arm) > 2 and abs(self.speed) > 60 and self.clock and not on_purpose:
                self.falls()                           # his arms are full and he's rolling, so he lets go of one
            else:
                self.takes(self.shelf[here])
        elif self.arm and self.clock:
            self.falls()

    def takes(self, row):
        """Off the shelf and onto his arm. There's room for three."""
        if len(self.arm) > 2:
            same = next((t for t in self.arm if t.what == row.what), None)
            return self.goes_back(same, row) if same else self.full()
        thing = Actor(row.what, row.x, FEET + 1, z=FEET + 1 - row.y, shadow=False, what=row.what, place=row.place, crate=False)
        self.arm.append(thing)
        self.did = self.time
        row.pop(1.12)
        thing.pop(1.3)
        self.sound("paper" if row.what == "chips" else "cloth")

    def goes_back(self, thing, row):
        """His arms are full and this is where it belongs, so it goes back."""
        self.arm.remove(thing)
        thing.toss(row.x, FEET + 1, 0.2, 14, FEET + 1 - row.y)
        self.after(0.21, thing.remove)
        self.after(0.21, lambda: row.pop(1.15))
        self.sound("cloth")

    def twice(self):
        """Was that the second wrong key in a row? He gets the first one for free."""
        again, self.wrong = self.time - self.wrong < 5, self.time
        self.row = self.row + 1 if again else 0
        return again

    def full(self):
        """There's no room for a fourth one. When he keeps trying, one of them falls down."""
        if self.twice():
            return self.run(self.breaks(self.arm.pop(0), "Your arms were full"))
        self.sound("wrong")
        self.float("You can only carry three", (self.thor.x, 150), "bad")
        for thing in self.arm:
            thing.wiggle()

    def drops(self, who):
        """It falls the way he rolls, and two hands catch it."""
        thing = next(t for t in self.arm if t.what == who.wants and not t.crate)
        self.arm.remove(thing)
        who.served = True
        self.run(self.catches(who, thing, abs(self.speed) > 60))

    def down(self, thing, x):
        """Lets go of it up there."""
        self.sound("whoosh")
        thing.y, thing.z = FEET + 40, FEET + 40 - BOARDS[self.board] + 8
        return thing.toss(x, FEET + 40, self.lands()[1], (DOWN - BOARDS[self.board] + 8) / 4, FEET + 40 - DOWN)

    def falls(self):
        """Nobody down there wants it, so it lands on the counter and rolls off. He keeps it when that was close, or the first time in a while."""
        x, have = self.lands()[0], [thing.what for thing in self.arm]
        near = [who.x - x for who in self.line if who and not who.served and who.wants in have and abs(who.x - x) < 80]
        if not self.twice():
            self.sure = min(self.sure, 3)
            self.sound("wrong")
            self.arm[0].wiggle()
            far = min(near, key=abs) if near else 0
            return self.float("Too far left" if far > 0 else "Too far right" if far else "Nobody there wants that", (self.thor.x, 150), "bad")
        self.run(self.breaks(self.arm.pop(0)))

    def breaks(self, thing, why="Nobody wanted that"):
        yield self.down(thing, clamp(self.lands()[0] + random.randint(-14, 14), 20, 620))
        if why:
            self.loses(thing, why, "Only let go when somebody down there lights up.", 6 * clamp(self.row, 1, 6))
        thing.rolls = True
        yield thing.toss(thing.x + random.choice((-50, 50)), FEET + 80, 0.5, 24)
        thing.remove()

    def catches(self, who, thing, moving):
        yield self.down(thing, who.x)
        self.count += 1
        self.sure, self.did = self.sure + 1, self.time
        who.hush()
        who.bar = None
        who.lift(thing)
        who.hop(14)
        self.sound("sold")
        self.till.pop(1.12)
        self.earns((who.x, 236), PAYS[thing.what])
        self.burst("stars", (who.x, DOWN), 4)
        self.run_of = self.run_of + 1 if moving else 0
        if self.run_of == 1 and self.count > 7 and not self.told and not self.dark:
            self.told = True                           # he just did the first one, so now he knows what that means
            self.news("Don't stop the ladder", "Three sales while it rolls are $10 more", 5)
        if self.run_of and self.run_of % 3 == 0:
            self.burst("sparks", (self.ladder.x, 46), 10)
            self.cheer([])
            self.earns((self.thor.x, 150), 10, "Three in a row +$10")
        yield from self.goes_along(who, thing.place)
        yield 0.7
        yield from self.leaves(who)

    def beside(self, place):
        """What lies right next to it, the most expensive thing first."""
        near = [row.what for row in self.next_to(place) if row.what != self.shelf[place].what]
        return max(near, key=lambda what: PAYS[what]) if near else None

    def next_to(self, place):
        """The rows on the left and on the right of a place."""
        return [self.shelf[c, place[1]] for c in (place[0] - 1, place[0] + 1) if self.shelf.get((c, place[1]))]

    def next_to_chips(self, place):
        return "chips" in [row.what for row in self.next_to(place)]

    def goes_along(self, who, place):
        """What lies right next to a thing sells too, three times out of four."""
        what = self.beside(place)
        if what and chance(0.75):
            row = next(row for row in self.next_to(place) if row.what == what)
            row.pop(1.25)
            more = Actor(what, row.x, FEET + 41, z=FEET + 41 - BOARDS[place[1]], shadow=False)
            who.say("Ooh, that too", 0.9)
            yield more.toss(who.x, FEET + 41, 0.45, 50, FEET + 41 - DOWN + 12)
            who.lift(more)
            who.hop(18)
            self.earns((who.x + 20, 214), PAYS[what])
            self.sound("sold")

    # ---- the cat

    def cat_goes(self):
        """She sleeps somewhere else now."""
        free = [(c, b) for b in range(3) for c in range(6) if self.is_free((c, b))]
        self.cat.place = c, b = random.choice(free)
        self.cat.stop()
        self.cat.glide(PLACES[c], BOARDS[b], 0.5)
        self.cat.picture = "cat" if self.dark else "cat-asleep"

    def meow(self):
        """That was the cat."""
        self.cat.pop(1.3)
        self.cat.say("Meow", 1.2)
        self.sound("purr")
        self.loses((self.thor.x, 120), "That's the cat", "Not everything soft up there is a shirt.")
        self.after(1, self.cat_goes)

    def demo(self):
        """Chips fall, and the hoodie next to them flies after them."""
        self.puts((1, 2), "hoodie")
        self.comes(1, "chips")
        self.comes(3, "hoodie")
        yield 0.3
        yield from self.shows(PLACES[0])
        yield self.tap("space")
        yield 0.2
        yield from self.shows(PEOPLE[1])
        yield self.tap("space")
        yield 2.4

    def shows(self, x):
        """Rolls there for the start card, a little push at a time."""
        for _ in range(40):
            off = x - self.ladder.x - self.speed * 0.18
            if abs(off) < 12 and abs(self.speed) < 50:
                return
            yield self.hold("right" if off > 0 else "left", 0.08) if abs(off) >= 12 else 0.05
