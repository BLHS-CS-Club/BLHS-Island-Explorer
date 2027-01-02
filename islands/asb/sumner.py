"""The game against Sumner. Two cannons and one gym, and whoever gets a shirt cheers for that side."""
import math
import random

from minigame import Actor, Box, Button, KeyPlate, clamp, people

from stand import FLOOR, FRONT, NINE, ROWS, SEATS, WARM, Stand, place

PARENTS = "judge-man judge-woman neighbor judge-man-gray grandmother judge-woman-green".split()
KIDS = "brother friend sister cousin".split()
FAN = "boy-blond-letterman"
people(PARENTS + KIDS)
TEAL, PURPLE, BORED = "#2fc4b6", "#a566f0", "#8b93a5"
THEIRS = "#a9a0ba"              # Sumner's people sit in the shade, so everybody who is bright is one of ours
EVERY = [(row, seat) for row in range(ROWS) for seat in range(SEATS)]
SECONDS = 27                    # how long each round is


class BothSides(Stand):
    title = "Both sides of the gym"
    how = "Whoever catches your teal T-shirt cheers for Bonney Lake. Have more people on your side than Sumner in two of the three rounds."
    controls = [("arrows", "aim"), ("space", "hold it for more shirts"), ("mouse", "point to aim, click, or hold it for more shirts"), ("e", "a wave, when you have one")]
    arrows_by = "mouse"
    sides = "Bonney Lake", "Sumner"
    colors = TEAL, PURPLE
    goals = "Win one round", "Win two rounds", "Win all three"
    row, seat = 2, 4
    walks = 30, 275             # the left half of the floor is ours
    burst_at = 2.6
    round = won = 0
    playing = False             # the clock runs and the shirts count
    pause = 3.1                 # how many seconds Sumner needs for a shot
    here = None                 # the row and the seat in the middle of the gold frame
    next_look = 0               # when it looks again if there's a better place for it
    behind = False
    good_shots = 0              # how many times nine shirts came out
    too_short = False           # he let go before nine people lit up
    idle = 0                    # since when he hasn't pressed anything
    with_mouse = False
    wave_in = None              # how many more people until he can start a wave

    def start(self):
        self.fill(EVERY)
        for who in self.crowd:
            if 4 < who.seat < 10:
                near = [o.picture for o in who.next]
                who.picture = random.choice([p for p in PARENTS + KIDS * 2 if p not in near])
            who.side = 0
        self.bring()
        self.thor.x = self.cannon.x = 190
        self.fan = Actor(FAN, 470, FLOOR, face="north", tint=WARM)
        self.their_cannon = Actor("purple_cannon", 470, FLOOR + 0.5, z=40, shadow=False, angle=-90)
        self.pause += 0.8 * min(self.lost_rounds, 2)
        # two lines right next to each other, so it's thick enough to see
        self.mark = [Box(0, 0, 130 - 2 * i, 92 - 2 * i, None, line="#d3a6ff", layer="screen", alpha=0) for i in range(3)]
        self.gold = [Box(0, 0, 124 - 2 * i, 86 - 2 * i, None, line="#ffd65c", layer="screen", alpha=0) for i in range(3)]
        self.tip = KeyPlate(None, "", self.thor, -76, 59, layer="screen")
        self.sit_down()
        # the parents have a gold frame around them until he has some of them
        self.ring = [Box(320, 254 - i, 216 - 2 * i, 192 - 2 * i, None, line="#ffd65c", layer="air") for i in range(3)]

    def play(self):
        self.run(self.claps())
        self.call("Get the parents in the middle!", "Hold Space, and let go when nine people light up.")
        yield self.until(lambda: self.begun)
        # Sumner waits until he knows how it works
        yield self.until(lambda: self.score >= 40, 12)
        yield self.until(lambda: self.score > 25)
        for box in self.ring:
            box.remove()
        for first in self.quarter, self.lights_out, self.last_minutes:
            self.round += 1
            if self.round > 1:
                self.sit_down()
                yield from first()
            self.clock, self.playing = SECONDS, True
            self.told = min(self.told, self.time + 3)
            self.behind, self.here, self.next_look = False, None, 0
            if self.round == 1:
                self.tell("Now Sumner throws shirts too!", "Their purple frame shows where. Get those people back.", 4)
            self.run(self.sumner(self.round))
            yield self.until(lambda: self.clock <= 0.02)
            self.playing = False
            yield from self.result()
        yield from self.end()

    def demo(self):
        """Behind the start sign he gets the parents in the middle."""
        yield 0.4
        yield self.hold("right", 0.24)
        yield self.hold("space", 0.75)
        yield 0.6
        yield self.hold("down", 0.1)
        yield self.hold("right", 0.1)
        yield self.hold("space", 0.75)
        yield 1.4

    def quarter(self):
        yield 0

    def time_up(self):
        """The rounds end in play()."""

    # ---- who's on which side

    def sit_down(self):
        """Everybody is back where they started: five seats of ours, five of theirs and the parents between them."""
        for who in self.crowd:
            self.turn(who, 1 if who.seat < 5 else -1 if who.seat > 9 else 0)
        self.tally()

    def turn(self, who, side):
        who.side = side
        who.tint = WARM if side == 1 else THEIRS if side else BORED
        who.holds = {1: "shirt", -1: "purple_shirt"}.get(side)
        who.shines = 22 if side == 1 and self.darkness else 0

    def tally(self):
        self.score = len([who for who in self.crowd if who.side == 1])
        self.theirs = len([who for who in self.crowd if who.side == -1])

    def hit(self, who, side=1):
        if self.playing or not self.round:
            if who.side != side:
                self.turn(who, side)
                who.pop()
                if side == 1 and self.wave_in:
                    self.wave_in -= 1
                    if not self.wave_in:
                        self.button = Button("Wave!", 540, 50, "e", scale=1.5)
                self.tally()

    def fire(self):
        """When everybody he points at has one of our shirts already, nobody new comes over and the next one takes longer."""
        wasted = self.playing and all([who.side == 1 for who in self.aimed])
        if self.push is not None:
            self.too_short = self.push < self.nine
            self.good_shots += not self.too_short
        super().fire()
        if wasted:
            self.ready = self.time + 1.4
            self.float("They have one!", self.aimed[0])

    def clap(self):
        """Everybody with a shirt jumps, and whoever sits between people from the other side goes along with them."""
        over = []
        for who in self.crowd:
            if who.side:
                who.hop(12)
            for side in 1, -1:
                if who.side != side and len([o for o in who.next if o.side == side]) * 5 >= len(who.next) * 3:
                    over.append((who, side))
        if self.playing:
            for who, side in over:
                self.turn(who, side)
            self.tally()

    # ---- the other cannon

    def sumner(self, now):
        """Their superfan looks for the best place, and everybody can see where he's going to shoot."""
        hurry = 0.85 if now == 3 else 1      # nobody takes it easy in the last two minutes
        while self.playing and self.round == now:
            ahead = self.score - self.theirs
            # they try harder when they're behind, and they take it easy when they aren't
            yield self.pause * hurry * (1.25 if self.darkness else 1) * (0.55 if ahead > 20 else 0.8 if ahead > 8 else 2 if ahead < -12 else 1.4 if ahead < -4 else 1)
            shape = NINE
            row, seat = max([(random.randint(0, ROWS - 1), random.randint(1, SEATS - 2)) for i in range(7)], key=lambda at: self.worth(at, shape))
            got = [self.sits[row + r, seat + s] for r, s in shape if (row + r, seat + s) in self.sits]
            self.frame(self.mark, row, seat)
            x, high = place(row, seat)
            there = clamp(x, 365, 610)
            self.fan.glide(there, FLOOR, 0.5)
            self.their_cannon.glide(there, FLOOR + 0.5, 0.5)
            self.their_cannon.angle = math.degrees(math.atan2(high - FRONT - 28, x - there))
            yield 0.6
            for mark in self.mark:
                mark.alpha = 0
            if self.playing:
                self.their_cannon.pop(1.4)
                self.sound("cork_pop")
                for who in got:
                    self.run(self.their_shirt(who))

    def frame(self, boxes, row, seat):
        """Around the three rows and the three seats there."""
        row, seat = clamp(row, 1, ROWS - 2), clamp(seat, 1, SEATS - 2)
        x, y = place(row - 1, seat)
        for i, box in enumerate(boxes):
            box.x, box.y, box.alpha = x, y - 29 - i, 1

    def worth(self, at, shape):
        """How many people that gets them who are going to stay, because friends sit next to them."""
        out = 0
        for r, s in shape:
            who = self.sits.get((at[0] + r, at[1] + s))
            if who and who.side != -1:
                out += 1 + 0.4 * len([o for o in who.next if o.side == -1])
        return out

    def their_shirt(self, who):
        shirt = Actor("purple_shirt", self.fan.x, FLOOR, z=60, layer="air", shadow=False)
        yield shirt.toss(who.x, who.y, 0.3, 36, 42)
        shirt.remove()
        self.hit(who, -1)

    # ---- what's new in the second and the third round

    def lights_out(self):
        """He only sees his own people and what's in his flashlight."""
        self.darkness = 0.88
        self.thor.shines = self.fan.shines = 34
        self.flash = Box(0, 0, 2, 2, None, shines=74)
        for who in self.crowd:
            self.turn(who, who.side)
        self.tell("The lights went out!", "You have a flashlight, and Sumner doesn't.", 4)
        yield 1.2

    def last_minutes(self):
        self.darkness = 0
        self.thor.shines = self.fan.shines = 0
        self.flash.remove()
        self.flash = None
        self.wave_in = 14
        self.tell("The last two minutes!", "Get enough people, and you can start a wave with E.", 4)
        yield 1.2

    flash = button = None

    def update(self, dt):
        super().update(dt)
        if self.flash:
            self.flash.x, self.flash.y = place(self.row, self.seat)[0], place(self.row, 0)[1] - 44
        if self.playing:
            ahead = self.score - self.theirs
            # it doesn't go back and forth with every single person
            self.behind = ahead < (3 if self.behind else -3)
            sub = "Round %d of 3" % self.round
            if self.button:
                self.line("Press E for a wave!", "It brings you up to 15 more people.")
            elif self.behind:
                self.line("Sumner leads! Aim at the gold frame.", sub)
            else:
                self.line("Get more people than Sumner!", sub)
        self.help()

    def help(self):
        """A gold frame is where nine shirts bring the most people, and the key he needs hangs next to him."""
        if self.arrows != (0, 0) or self.push is not None:
            self.idle = self.time
        if self.held("space") or self.arrows != (0, 0):
            self.with_mouse = False
        elif self.mouse_down:
            self.with_mouse = True
        lost = self.time - self.idle > 3
        # in the first round it's always there, and later when he needs it
        if self.playing and (self.round == 1 or self.behind or lost or self.lost_rounds):
            # five times in a second is enough, looking at everybody takes a while
            if self.push is None and self.time >= self.next_look:
                self.next_look = self.time + 0.2
                if not self.here or self.still(*self.here) < 4:
                    self.here = self.best_place()
                    if self.here:
                        self.frame(self.gold, *self.here)
        else:
            self.here = None
        if not self.here:
            for box in self.gold:
                box.alpha = 0
        space = "click" if self.with_mouse else "space"
        learns = self.good_shots < 3 or self.too_short or lost
        row, seat = self.here or (2, 7)
        if self.put_away or self.round and not self.playing:
            self.tip.show()
        elif self.button and self.push is None:
            self.tip.show("e", "Wave")
        elif not learns:
            self.tip.show()
        elif self.push is not None:
            self.tip.show(space, "Let go" if self.push >= self.nine else "Hold")
        elif abs(seat - self.seat) > 1 and not self.with_mouse:
            self.tip.show("right" if seat > self.seat else "left", "Aim")
        elif abs(row - self.row) > 1 and not self.with_mouse:
            self.tip.show("up" if row > self.row else "down", "Aim")
        else:
            self.tip.show(space, "Hold")

    def still(self, row, seat):
        """How many people around there aren't on our side."""
        return len([1 for r, s in NINE if self.sits[row + r, seat + s].side != 1])

    def best_place(self):
        best, much_for = None, {}
        for who in self.crowd:
            if who.side != 1:
                # the ones who have friends on our side stay longer
                much_for[who.row, who.seat] = 1 + 0.2 * len([1 for o in who.next if o.side == 1])
        for row in range(1, ROWS - 1):
            for seat in range(1, SEATS - 1):
                new = [much_for[row + r, seat + s] for r, s in NINE if (row + r, seat + s) in much_for]
                # and it shouldn't be far
                much = sum(new) - 0.3 * abs(seat - self.seat)
                if len(new) > 3 and (best is None or much > best[0]):
                    best = much, row, seat
        return best and best[1:]

    def click(self, x, y, thing):
        if thing is self.button and thing:
            thing.remove()
            self.button, self.wave_in = None, 18
            self.run(self.wave())
        else:
            super().click(x, y, thing)

    def wave(self):
        """It runs from left to right, and in every row the next three people get up with it."""
        left = [3] * ROWS
        self.sound("whoosh")
        for seat in range(SEATS):
            for row in range(ROWS):
                who = self.sits[row, seat]
                who.hop(26, 0.4)
                if who.side != 1 and left[row] and self.playing:
                    left[row] -= 1
                    self.turn(who, 1)
            self.tally()
            yield 0.06

    # ---- how it went

    def result(self):
        ours = self.score > self.theirs
        self.won += ours
        if ours:
            self.earn(self.won)
            # they don't want to lose the next one too
            self.pause = max(self.pause - 1, 1.3)
        else:
            self.out_of_reach(*range(self.won + 4 - self.round, 4))
            # so nobody loses all three who holds it for more shirts
            self.pause += 1.2 if self.good_shots > 3 else 0.2
        self.sound("win" if ours else "wrong")
        yield self.banner("%d to %d" % (self.score, self.theirs), "You won this round." if ours else "Sumner won this round." if self.score < self.theirs else "Nobody won this round.", 2.2)

    def end(self):
        """When we win, everybody runs onto the court."""
        self.clock = None
        self.call()
        self.put_down()
        if self.button:
            self.button.remove()
        if self.won > 1:
            for who in self.crowd:
                if who.seat < 10:
                    # ours and the parents, also when the last round went to Sumner
                    self.turn(who, 1)
                if who.side == 1:
                    who.speed = random.randint(200, 330)
                    who.go_to(random.randint(30, 610), random.randint(262, 298))
            self.cheer([])                                 # nobody jumps, you only hear them
            for i in range(5):
                self.burst("confetti", (random.randint(60, 580), 180), 14)
                yield 0.45
        else:
            yield 1
        self.finish(("Sumner was louder.", "You won one round.", "You won!", "You won all three!")[self.won], "You need two rounds to beat Sumner." if self.won < 2 else "Everybody ran onto the court.")
