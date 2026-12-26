"""The game against Sumner. Two cannons and one gym, and whoever gets a shirt cheers for that side."""
import math
import random

from minigame import Actor, Box, Button, clamp, people

from stand import NINE, ROWS, SEATS, Stand, place

PARENTS = "judge-man judge-woman neighbor judge-man-gray grandmother judge-woman-green".split()
KIDS = "brother friend sister cousin".split()
FAN = "boy-blond-letterman"
people(PARENTS + KIDS)
TEAL, PURPLE, BORED = "#2fc4b6", "#a566f0", "#8b93a5"
EVERY = [(row, seat) for row in range(ROWS) for seat in range(SEATS)]
SECONDS = 27                    # how long each round is


class BothSides(Stand):
    title = "Both sides of the gym"
    how = "Whoever catches your teal T-shirt cheers for Bonney Lake. Have more people on your side than Sumner in two of the three rounds."
    controls = [("arrows", "aim"), ("space", "hold it for more shirts"), ("mouse", "does both"), ("e", "the wave")]
    sides = "Bonney Lake", "Sumner"
    colors = TEAL, PURPLE
    goals = "Win one round", "Win two rounds", "Win all three"
    row, seat = 2, 4
    walks = 30, 300             # the left half of the floor is ours
    round = won = 0
    playing = False             # the clock runs and the shirts count
    slow = 2.3                  # how many seconds Sumner needs for a shot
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
        self.fan = Actor(FAN, 470, 294, face="north")
        self.their_cannon = Actor("purple_cannon", 470, 294.5, z=40, shadow=False, angle=-90)
        self.mark = [Box(0, 0, 38, 60, None, line=PURPLE, layer="air", alpha=0) for i in range(9)]
        self.sit_down()
        # the parents have a line around them until he has some of them
        self.ring = Box(320, 236, 216, 172, None, line="#fff6d6", layer="air")

    def play(self):
        self.run(self.claps())
        self.point(self.sits[4, 7])
        self.call("Get the parents in the middle!", "Hold Space, and let go when nine people light up.")
        yield self.until(lambda: self.begun and self.score > 25)
        self.ring.remove()
        self.point()
        for first in self.quarter, self.lights_out, self.last_minutes:
            self.round += 1
            if self.round > 1:
                self.sit_down()
                yield from first()
            self.clock, self.playing = SECONDS, True
            self.told = min(self.told, self.time + 3)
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

    def turn(self, who, side):
        who.side = side
        who.tint = None if side else BORED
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
                        self.button = Button("Wave!", 320, 272, "e")
                self.tally()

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
            yield self.slow * hurry * (1.25 if self.darkness else 1) * (0.55 if ahead > 20 else 0.8 if ahead > 8 else 2 if ahead < -12 else 1.4 if ahead < -4 else 1)
            shape = NINE
            row, seat = max([(random.randint(0, ROWS - 1), random.randint(1, SEATS - 2)) for i in range(7)], key=lambda at: self.worth(at, shape))
            got = [self.sits[row + r, seat + s] for r, s in shape if (row + r, seat + s) in self.sits]
            for mark, who in zip(self.mark, got):
                mark.x, mark.y, mark.alpha = who.x, who.y - 10, 1
            x, high = place(row, seat)
            there = clamp(x, 340, 610)
            self.fan.glide(there, 294, 0.5)
            self.their_cannon.glide(there, 294.5, 0.5)
            self.their_cannon.angle = math.degrees(math.atan2(high - 260, x - there))
            yield 0.6
            for mark in self.mark:
                mark.alpha = 0
            if self.playing:
                self.their_cannon.pop(1.4)
                self.sound("cork_pop")
                for who in got:
                    self.run(self.their_shirt(who))

    def worth(self, at, shape):
        """How many people that gets them who are going to stay, because friends sit next to them."""
        out = 0
        for r, s in shape:
            who = self.sits.get((at[0] + r, at[1] + s))
            if who and who.side != -1:
                out += 1 + 0.4 * len([o for o in who.next if o.side == -1])
        return out

    def their_shirt(self, who):
        shirt = Actor("purple_shirt", self.fan.x, 294, z=60, layer="air", shadow=False)
        yield shirt.toss(who.x, who.y, 0.3, 36, 42)
        shirt.remove()
        self.hit(who, -1)

    # ---- what's new in the second and the third round

    def lights_out(self):
        """He only sees his own people and what's in his flashlight."""
        self.darkness = 0.88
        self.flash = Box(0, 0, 2, 2, None, shines=74)
        for who in self.crowd:
            self.turn(who, who.side)
        self.tell("The lights went out!", "You have a flashlight, and Sumner doesn't.", 4)
        yield 1.2

    def last_minutes(self):
        self.darkness = 0
        self.flash.remove()
        self.flash = None
        self.wave_in = 14
        self.tell("The last two minutes!", "Get enough people, and you can start a wave.", 4)
        yield 1.2

    flash = button = None

    def update(self, dt):
        super().update(dt)
        if self.flash:
            self.flash.x, self.flash.y = place(self.row, self.seat)[0], place(self.row, 0)[1] - 44
        if self.playing:
            self.line("Press E for a wave!" if self.button else "Get more people than Sumner!", "Round %d of 3" % self.round)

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
        else:
            # so nobody loses all three
            self.slow += 0.6
        self.sound("win" if ours else "wrong")
        yield self.banner("%d to %d" % (self.score, self.theirs), "You won this round." if ours else "Sumner won this round." if self.score < self.theirs else "Nobody won this round.", 2.2)

    def end(self):
        """When we win, everybody runs onto the court."""
        self.clock = None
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
