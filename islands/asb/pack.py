"""Pack the Gym. Friends want to sit next to each other, so everybody else has to scoot over."""
import random

from minigame import Actor, Box, Game, Words, chance, clamp, people, pick

from stand import STUDENTS

PLAYERS = "track-captain boy-gray-jersey boy-teal-shirt girl-red-braids track-captain".split()
people(PLAYERS)
ROWS, SEATS, SHIRTS = 5, 15, 75
SUMNER = "#c0a0ff"                      # the ones from Sumner come in purple
# how many friends come together, and how often each number is in here is how often it happens
SIZES = 1, 2, 2, 2, 3, 3, 3, 4, 4, 5, 5, 6


def place(row, seat):
    return 46 + 40 * seat, 232 - 30 * row


class PackTheGym(Game):
    title = "Pack the Gym"
    how = "Find every group of friends a row where they all fit. A full row gets free shirts, so fill as many rows as you can."
    controls = [("arrows", "pick a place"), ("space", "sit down"), ("mouse", "does both")]
    scene = "stage"
    painted = [("", 20, 228 - 30 * row, 612, 6) for row in range(ROWS)]
    sounds_like = "gym"
    moves = []
    goals = (75, 140, 230)
    row, seat = 1, 7                    # where he points
    pointed = None
    way, step_in, again = (0, 0), 0, 0.2
    wait = 9                            # how many seconds they wait before they go home
    given = 0                           # how many shirts are gone
    tubas = purple = False              # what comes later in the evening

    def start(self):
        self.rows = []
        for row, many in enumerate(pick((9, 7, 11, 5, 8), ROWS)):
            who = []
            for seat in sorted(pick(range(SEATS), many)):
                x, y = place(row, seat)
                who.append(self.sit(Actor(self.somebody(who), x, y, purple=False, tuba=None), seat))
            self.rows.append(who)
        self.free = [Words("", 14, place(row, 0)[1] - 34, 2, plate=True, layer="air") for row in range(ROWS)]
        self.marks = [Box(0, 0, 36, 44, None, line="#fff6d6", layer="air", alpha=0) for i in range(6)]
        self.many = Words("", 330, 295, 2, plate=True, layer="air", z=82)
        self.head = Words("free", 14, self.free[-1].y - 21, plate=True, layer="air")
        self.thor = Actor("thor", 470, 294, holds="megaphone", face="north-west")
        self.line = []
        for i in range(3):
            self.arrive()
        self.count()

    def play(self):
        first = self.line[0]
        self.point(first.who[len(first.who) // 2])
        self.call("Find these friends a row!", "The numbers on the left are the free seats.")
        yield self.until(lambda: self.given or len(self.line[0].who) and self.sent)
        self.point()
        self.going = True
        self.clock = 105
        self.since = self.time
        yield self.until(lambda: self.clock < 78)
        self.tubas = True
        self.tell("The pep band is here too.", "A tuba needs two seats, and it can't scoot over.")
        yield self.until(lambda: self.clock < 52)
        self.purple = True
        self.tell("People from Sumner came too!", "A row with both schools in it counts double.")
        yield self.until(lambda: self.clock < 22)
        self.wait = 5
        self.tell("The game starts in a minute!", "Nobody waits in line very long now.")

    def demo(self):
        """Behind the start sign three groups find a place."""
        for i in range(3):
            yield 0.5
            roomy = min(range(ROWS), key=self.taken)
            while self.row != roomy:
                yield self.hold("up" if self.row < roomy else "down", 0.1)
                yield 0.12
            yield 0.3
            yield self.tap("space")
        yield 1

    going = False                       # the first ones have a seat, so what counts stands at the top
    busy = 0                            # until when something else stands there
    said = None

    def tell(self, text, sub=None, seconds=4):
        self.busy, self.said = self.time + seconds, None
        self.call(text, sub)

    def what_now(self):
        """What there is to do, and how many people have a shirt."""
        if self.going and self.time >= self.busy and self.said != self.given:
            self.said = self.given
            if self.given < SHIRTS:
                self.call("Fill up the rows!", "%d of %d shirts are gone" % (self.given, SHIRTS))
            else:
                self.call("Keep filling up rows!", "%d people have a seat" % self.given)

    sent = False
    since = None                        # since when the first ones in line have been waiting

    # ---- the people

    def somebody(self, near=()):
        """A student who doesn't look like the last ones."""
        last = [who.picture for who in near[-4:]]
        return random.choice([s for s in STUDENTS if s not in last])

    def sit(self, who, seat, wide=1):
        who.seat, who.wide_seat, who.stays, who.face = seat, wide, wide > 1, "south"
        return who

    def arrive(self):
        """The next friends get in line. There's always a row they could still fit in."""
        most = self.widest()
        size = random.choice([s for s in SIZES if s <= most] or [1])
        tuba = self.tubas and most > 1 and chance(0.2)
        purple = self.purple and not tuba and chance(0.45)
        group = Group(tuba, purple)
        for i in range(1 if tuba else size):
            who = Actor(self.somebody(group.who), -60, 294, tint=SUMNER if purple else None, purple=purple, tuba=None, speed=260)
            group.who.append(who)
            if tuba:
                who.tuba = Actor("tuba", -40, 295, shadow=False)
        self.line.append(group)
        self.move_up()

    def widest(self):
        """The most seats next to each other that somebody can still get. A tuba in the middle cuts a row in two."""
        best = 0
        for n, row in enumerate(self.rows):
            if self.taken(n) == SEATS:
                return SEATS            # they run down to the floor in a moment
            low = here = 0
            for who in row:
                if who.stays:
                    best = max(best, who.seat - low - here)
                    low, here = who.seat + 2, 0
                else:
                    here += 1
            best = max(best, SEATS - low - here)
        return best

    def squeeze(self):
        """The rows filled up while they stood in line. Whoever doesn't fit in anywhere now leaves by himself, and that costs nothing."""
        most = max(1, self.widest())
        if self.line[0].tuba and most < 2:
            self.line.reverse()
        group = self.line[0]
        if not group.tuba and len(group.who) > most:
            self.float("I can stand.", group.who[-1])
            while len(group.who) > most:
                who = group.who.pop()
                who.go_to(-60, 294)
                self.after(3, who.remove)

    def move_up(self):
        """The number over the first ones says how many seats they need."""
        self.many.text = "%d seats" % self.line[0].seats if self.line[0].seats > 1 else "1 seat"
        for n, group in enumerate(self.line):
            for i, who in enumerate(group.who):
                x = (330, 180, 60)[min(n, 2)] + (i - (len(group.who) - 1) / 2) * 20
                who.go_to(x, 294 - i % 2 * 5)
                if who.tuba:
                    who.tuba.glide(x + 26, 295, 0.4)

    def taken(self, row):
        return sum([who.wide_seat for who in self.rows[row]])

    def count(self):
        for row in range(ROWS):
            self.free[row].text = str(SEATS - self.taken(row))

    # ---- picking a place

    def update(self, dt):
        if not self.clock and self.sent and self.since is None:
            return
        self.steer(dt)
        self.scoot()
        self.what_now()
        if self.since is not None and self.line:
            left = 1 - (self.time - self.since) / self.wait
            first = self.line[0].who[len(self.line[0].who) // 2]
            first.bar = left if left < 0.7 else None
            if left <= 0:
                self.go_home("Too slow!")

    def steer(self, dt):
        if self.arrows != self.way:
            self.way, self.step_in, self.again = self.arrows, 0, 0.2
        if self.way != (0, 0):
            self.step_in -= dt
            if self.step_in <= 0:
                self.step_in, self.again = self.again, 0.1
                self.row, self.seat = clamp(self.row - self.way[1], 0, ROWS - 1), clamp(self.seat + self.way[0], 0, SEATS - 1)
        elif self.mouse and self.mouse != self.pointed:
            self.point_at(*self.mouse)

    def point_at(self, x, y):
        self.pointed = x, y
        self.row, self.seat = int(clamp((200 - y) / 30, 0, ROWS - 1)), int(clamp((x - 26) / 40, 0, SEATS - 1))

    def room(self):
        """The seat for the first of them, and where everybody else in that part of the row goes. None when they don't fit."""
        many, low, high = self.line[0].seats, 0, SEATS
        for who in self.rows[self.row]:
            if who.stays and who.seat < self.seat:
                low = who.seat + 2
            elif who.stays and who.seat < high:
                high = who.seat
        here = [who for who in self.rows[self.row] if not who.stays and low <= who.seat < high]
        left = [who for who in here if who.seat < self.seat]
        right = here[len(left):]
        if len(here) + many > high - low:
            return None
        first = clamp(self.seat - many // 2, low + len(left), high - len(right) - many)
        out, last = [], first
        for who in reversed(left):
            last = min(who.seat, last - 1)
            out.append((who, last))
        last = first + many - 1
        for who in right:
            last = max(who.seat, last + 1)
            out.append((who, last))
        return first, out

    def scoot(self):
        """The others make room as soon as he points there."""
        now = self.row, self.seat, self.line and self.line[0]
        if now == self.shown:
            return
        self.shown = now
        for mark in self.marks:
            mark.alpha = 0
        for row, words in enumerate(self.free):
            words.color = "#ffffff" if row == self.row else "#8f98a8"
        if not self.line:
            return
        room = self.room()
        for i in range(self.line[0].seats):
            mark = self.marks[i]
            if room:
                mark.x, mark.y = place(self.row, room[0] + i)
                mark.line = "#fff6d6"
            else:
                mark.x, mark.y = place(self.row, clamp(self.seat - self.line[0].seats // 2, 0, SEATS - self.line[0].seats) + i)
                mark.line = "#ff6a5a"
            mark.alpha = 1
        if room:
            moved = [who for who, seat in room[1] if who.seat != seat]
            for who, seat in room[1]:
                if who.seat != seat:
                    who.seat = seat
                    who.glide(place(self.row, seat)[0], place(self.row, 0)[1], 0.16)
            if moved and self.time > self.quiet:
                self.quiet = self.time + 0.3
                self.sound("scoots")

    shown = None
    quiet = 0

    # ---- sitting down

    def press(self, key):
        if key == "space":
            self.send()

    def click(self, x, y, thing):
        self.point_at(x, y)
        self.scoot()
        self.send()

    def send(self):
        if not self.line:
            return
        room = self.room()
        if not room:
            return self.go_home("No room!")
        self.sent = True
        group = self.line.pop(0)
        for i, who in enumerate(group.who):
            who.bar = None
            self.sit(who, room[0] + i, group.seats if group.tuba else 1)
            x, y = place(self.row, room[0] + i)
            who.toss(x, y, 0.3 + 0.03 * i, 40)
            if group.tuba:
                who.tuba.toss(x + 34, y, 0.33, 40)
        self.rows[self.row] = sorted(self.rows[self.row] + group.who, key=lambda who: who.seat)
        self.sound("sits")
        self.next_one()
        if self.taken(self.row) == SEATS:
            self.after(0.4, self.full, self.row, self.rows[self.row])
            self.rows[self.row] = []
        self.count()

    def next_one(self):
        self.shown = None
        self.since = self.time if self.clock else None
        self.squeeze()
        self.arrive()

    def go_home(self, why):
        """They leave, and he loses a few points."""
        group = self.line.pop(0)
        self.bad(group.who[0], why)
        self.score = max(0, self.score - 10)
        for who in group.who:
            who.bar, who.speed = None, 320
            who.go_to(-60, 294)
            self.after(2, who.remove)
            if who.tuba:
                who.tuba.glide(-40, 295, 1.4)
                self.after(2, who.tuba.remove)
        self.next_one()

    def full(self, row, who):
        """The whole row gets shirts and runs down to the floor."""
        both = len({one.purple for one in who if not one.tuba}) > 1 if self.purple else False
        self.given += SEATS
        self.score += SEATS * (2 if both else 1)
        self.float("Both schools! +30" if both else "Full! +15", (320, place(row, 0)[1] + 16), "good")
        self.sound("win")
        self.shake(3, 0.2)
        for one in who:
            one.holds = "shirt"
            one.hop(20, 0.3)
            self.burst("confetti", one, 2)
            one.speed = 420
            self.after(0.5, one.go_to, 700, one.y)
            self.after(2.2, one.remove)
            if one.tuba:
                self.after(0.5, one.tuba.glide, 740, one.y, 1.6)
                self.after(2.2, one.tuba.remove)
        if self.given == SHIRTS:
            self.tell("All 75 shirts are gone!", "You can still fill more rows.", 3)

    # ---- the end

    def time_up(self):
        self.clock = None
        self.since = None
        self.going = False
        self.run(self.tunnel())

    def tunnel(self):
        """Everybody with a shirt comes back and stands on both sides, and the Spanthers run in between them."""
        for one in self.marks + self.free + [self.many, self.head]:
            one.alpha = 0
        for group in self.line:
            for who in group.who + [who.tuba for who in group.who if who.tuba]:
                who.bar = None
                who.glide(-70, who.y, 0.8)
        self.line = []
        self.thor.go_to(606, 292)
        self.call("Here come the Spanthers!")
        lines = []
        for i in range(min(20, self.given // 2)):
            back = i % 2
            who = Actor(self.somebody(lines), 680 + 20 * i, 262 if back else 326, face="south" if back else "north", holds="shirt", speed=520)
            who.go_to(560 - 52 * (i // 2) - 24 * back, who.y)
            lines.append(who)
        yield 1.4
        everybody = lines + [who for row in self.rows for who in row]
        self.run(self.jump(everybody))
        self.cheer([])                                 # nobody jumps, you only hear them
        for i, picture in enumerate(PLAYERS):
            player = Actor(picture, -40 - 62 * i, 292, speed=190, holds="hand-blue" if i % 2 else None)
            player.go_to(700, 292)
        yield 4.6
        self.finish("The gym is packed!", "%d people made a tunnel for the Spanthers." % self.given)

    def jump(self, everybody):
        while True:
            for who in everybody:
                if chance(0.7):
                    who.hop(16, 0.3)
            self.burst("confetti", (random.randint(60, 580), 120), 8)
            yield 0.42


class Group:
    """Friends who came together."""

    def __init__(self, tuba, purple):
        self.who, self.tuba, self.purple = [], tuba, purple

    @property
    def seats(self):
        return 2 if self.tuba else len(self.who)
