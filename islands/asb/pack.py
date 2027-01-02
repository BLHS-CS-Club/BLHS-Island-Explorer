"""Pack the Gym. Friends want to sit next to each other, so everybody else has to scoot over."""
import random

from minigame import Actor, Box, Game, KeyPlate, Words, chance, clamp, people, pick

from stand import FLOOR, FRONT, STEP, STUDENTS, WARM

PLAYERS = "track-captain boy-gray-jersey boy-teal-shirt girl-red-braids track-captain".split()
people(PLAYERS)
ROWS, SEATS, SHIRTS = 5, 15, 75
FITS, FULL, WRONG = "#fff6d6", "#ffd23e", "#ff5a4a"      # the seats he points at: they fit, they fill up the row, they don't fit
# how many friends come together, and how often each number is in here is how often it happens
SIZES = 1, 2, 2, 2, 3, 3, 3, 4, 4, 5, 5, 6


def place(row, seat):
    return 46 + 40 * seat, FRONT - STEP * row


class PackTheGym(Game):
    title = "Pack the Gym"
    how = "Find every group of friends a row with enough free seats. Everybody in a full row gets a free shirt, so fill as many rows as you can."
    controls = [("arrows", "pick a row"), ("space", "sit down"), ("mouse", "point at a row, click to sit down")]
    arrows_by = "mouse"
    scene = "stage"
    painted = [("", 20, FRONT - 4 - STEP * row, 612, 6) for row in range(ROWS)]
    sounds_like = "gym"
    moves = []
    goals = (75, 165, 285)
    row, seat = 1, 7                    # where he points
    pointed = None
    way, step_in, again = (0, 0), 0, 0.2
    wait = 12                           # how many seconds they wait before they go home
    given = 0                           # how many shirts are gone
    missed = 0                          # how often he picked a place where they don't fit. Every one that's right takes one away
    calm = 0                            # when he can try it again after that
    seated = filled = 0                 # how many groups have a seat, and how many rows got full
    awake = 0                           # when he did something for the last time
    slow_down, locked, early = 0, False, 0
    queued = False                      # he pressed it before the next ones were there, so it counts as soon as they are
    with_mouse = closed = False
    tubas = purple = False              # what comes later in the evening

    def start(self):
        self.rows = []
        # the first three friends fill up the row in the middle, so he sees right away what it's all about
        many = pick((9, 7, 11, 8), 4)
        for row, many in enumerate(many[:2] + [SEATS - 3] + many[2:]):
            who = []
            for seat in sorted(pick(range(SEATS), many)):
                x, y = place(row, seat)
                who.append(self.sit(Actor(self.somebody(who), x, y, tint=WARM, purple=False, tuba=None), seat))
            self.rows.append(who)
        self.free = [Words("", 14, place(row, 0)[1] - 34, 2, plate=True, layer="air") for row in range(ROWS)]
        self.glow = Box(0, 0, 40, 32, FITS, layer="air", alpha=0)
        self.marks = [Box(0, 0, 36, 30, None, line=FITS, layer="air", alpha=0) for i in range(6)]
        self.many = Words("", 408, FLOOR - 14, 2, plate=True, layer="air")
        self.tip = KeyPlate()
        self.head = Words("free", 14, self.free[-1].y - 21, plate=True, layer="air")
        self.thor = Actor("thor", 506, FLOOR, holds="megaphone", face="north-west", tint=WARM)
        # the sun comes through the windows and falls over everybody who sits
        Actor("sunlight", 320, 262, shadow=False, alpha=0.75)
        self.line = []
        self.wait += 3 * min(2, self.lost_rounds)
        for i in range(3):
            self.arrive(0 if i else 3)
        self.count()

    def play(self):
        first = self.line[0]
        self.point(first.who[len(first.who) // 2])
        self.call("Find these 3 friends a row!", "The numbers on the left are the free seats.")
        yield self.until(lambda: self.seated or self.time > 3)
        self.point()
        yield self.until(lambda: self.seated)
        self.going = True
        self.clock = 105
        self.since = self.time
        yield self.until(lambda: self.clock < 78)
        self.tubas = True
        self.tell("The pep band is here too.", "A tuba needs two seats, and it can't scoot over.")
        yield self.until(lambda: self.clock < 52)
        self.purple = True
        self.tell("Purple shirts are from Sumner High!", "A full row with both schools counts double.", 6)
        yield self.until(lambda: self.clock < 22)
        self.wait -= 4
        self.tell("The game starts very soon!", "Nobody waits in line very long now.")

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
                self.call("Fill up a whole row!", "%d of %d shirts are gone" % (self.given, SHIRTS))
            else:
                self.call("Keep filling up rows!", "%d rows are full so far" % self.filled)

    warned = False
    since = None                        # since when the first ones in line have been waiting

    # ---- the people

    def somebody(self, near=()):
        """A student who doesn't look like the last ones."""
        last = [who.picture for who in near[-4:]]
        return random.choice([s for s in STUDENTS if s not in last])

    def sit(self, who, seat, wide=1):
        who.seat, who.wide_seat, who.stays, who.face = seat, wide, wide > 1, "south"
        return who

    def arrive(self, size=0):
        """The next friends get in line. There's always a row they could still fit in, and now and then one they fill up."""
        most = self.widest()
        tuba = not size and self.tubas and most > 1 and chance(0.2)
        if not size:
            size = random.choice([s for s in SIZES if s <= most] or [1])
            left = [SEATS - self.taken(row) for row in range(ROWS)]
            left = [free for free in left if 0 < free <= min(5, most)]
            if left and chance(0.15 + 0.2 * min(2, self.lost_rounds)):
                size = random.choice(left)
        purple = self.purple and not tuba and chance(0.45)
        group = Group(tuba, purple)
        for i in range(1 if tuba else size):
            who = Actor(self.somebody(group.who), -60, FLOOR, tint=WARM, purple=purple, tuba=None, speed=260, holds="purple_shirt" if purple else None)
            group.who.append(who)
            if tuba:
                who.tuba = Actor("tuba", -40, FLOOR + 1, shadow=False)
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
                who.go_to(-60, FLOOR)
                self.after(3, who.remove)

    def move_up(self):
        """The sign next to the first ones says how many seats they need."""
        self.many.text = "%d seats" % self.line[0].seats if self.line[0].seats > 1 else "1 seat"
        for n, group in enumerate(self.line):
            for i, who in enumerate(group.who):
                x = (308, 176, 60)[min(n, 2)] + (i - (len(group.who) - 1) / 2) * 20
                who.go_to(x, FLOOR - i % 2 * 5)
                if who.tuba:
                    who.tuba.glide(x + 26, FLOOR + 1, 0.4)

    def taken(self, row):
        return sum([who.wide_seat for who in self.rows[row]])

    def count(self):
        for row in range(ROWS):
            self.free[row].text = str(SEATS - self.taken(row))

    # ---- picking a place

    def update(self, dt):
        if self.closed:
            return
        self.steer(dt)
        self.scoot()
        if self.queued and self.time >= self.calm:
            self.queued = False
            self.send()
        self.what_now()
        if self.since is not None and self.line:
            left = 1 - (self.time - self.since) / self.wait
            first = self.line[0].who[len(self.line[0].who) // 2]
            first.bar = left if left < 0.6 else None
            self.many.color = "#ffffff" if left > 0.3 else "#ff9a7a"
            if left < 0.6 and not self.warned and self.time >= self.busy:
                self.warned = True
                self.tell("They won't wait forever!", "Seat them before their bar is empty.")
            if left <= 0:
                self.go_home()
        self.help()

    def help(self):
        """The key he needs hangs over the seats. Once he knows it, it only comes back when he stands still or they don't fit."""
        tip, n = self.tip, self.line[0].seats if self.line else 0
        if not n:
            return tip.show()
        room = self.room()
        full = self.fills(self.row)
        if not room:
            tip.show("up", "[down] A tuba is in the way" if SEATS - self.taken(self.row) >= n else "[down] No room here")
        elif self.seated > 3 and self.time - self.awake < 3:
            return tip.show()
        elif not full and not self.seated and not self.with_mouse:
            rows = [row for row in range(ROWS) if self.fills(row)]
            tip.show("up" if rows and rows[0] > self.row else "down", "Go to the %d" % n) if rows else tip.show("space", "Sit here")
        else:
            tip.show("click" if self.with_mouse else "space", "Fill the row" if full else "Sit here")
        tip.x = clamp(self.glow.x, 130, 510)
        tip.y = self.glow.y + (-36 if self.row < ROWS - 1 else 28)      # the back row has the sign at the top over it

    def fills(self, row):
        """Do the first ones in line get this row full?"""
        return SEATS - self.taken(row) == self.line[0].seats and self.room(row) is not None

    def steer(self, dt):
        if self.arrows != self.way:
            self.way, self.step_in, self.again = self.arrows, 0, 0.2
        if self.way != (0, 0):
            self.awake, self.with_mouse = self.time, False
            self.step_in -= dt
            if self.step_in <= 0:
                self.step_in, self.again = self.again, 0.1
                self.row, self.seat = clamp(self.row - self.way[1], 0, ROWS - 1), clamp(self.seat + self.way[0], 0, SEATS - 1)
        elif self.mouse and self.mouse != self.pointed:
            self.point_at(*self.mouse)

    def point_at(self, x, y):
        self.pointed = x, y
        self.awake, self.with_mouse = self.time, True
        self.row, self.seat = int(clamp((FRONT - 36 - y) / STEP, 0, ROWS - 1)), int(clamp((x - 26) / 40, 0, SEATS - 1))

    def room(self, row=None):
        """The seat for the first of them, and where everybody else in that part of the row goes. None when they don't fit.

        A tuba cuts a row in two. When they don't fit on the side he points at, they take the other one."""
        who_sits, many = self.rows[self.row if row is None else row], self.line[0].seats
        best, low = None, 0
        for high in [who.seat for who in who_sits if who.stays] + [SEATS]:
            here = [who for who in who_sits if not who.stays and low <= who.seat < high]
            far = max(low - self.seat, self.seat - high + 1, 0)
            if len(here) + many <= high - low and (not best or far < best[0]):
                best = far, low, high, here
            low = high + 2
        if not best:
            return None
        far, low, high, here = best
        left = [who for who in here if who.seat < self.seat]
        right = here[len(left):]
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
        for mark in self.marks + [self.glow]:
            mark.alpha = 0
        for row, words in enumerate(self.free):
            words.color = FULL if self.line and self.fills(row) else "#ffffff" if row == self.row else "#8f98a8"
        if not self.line:
            return
        room, many = self.room(), self.line[0].seats
        first = room[0] if room else clamp(self.seat - many // 2, 0, SEATS - many)
        color = WRONG if not room else FULL if self.fills(self.row) else FITS
        for i in range(many):
            mark = self.marks[i]
            mark.x, mark.y = place(self.row, first + i)
            mark.y -= 37                                    # only their heads can be seen over the next row
            mark.line, mark.alpha = color, 1
        self.glow.x, self.glow.y = self.marks[0].x + 20 * (many - 1), mark.y + 1
        self.glow.wide, self.glow.color, self.glow.alpha = 40 * many, color, 0.35 if room else 0.5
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
        self.awake = self.time
        if not self.line or self.closed:
            return
        if self.time < self.calm:
            self.early += 1
            self.queued = not self.locked and self.early == 1
            if self.locked or self.early > 1:
                # whoever keeps hitting the key has to let go of it first
                self.calm = max(self.calm, self.time + 1.2)
                if self.time > self.slow_down:
                    self.slow_down = self.time + 2
                    self.float("Slow down!", self.many, "bad")
            return
        room = self.room()
        if not room:
            return self.no_room()
        self.seated, self.missed = self.seated + 1, max(0, self.missed - 1)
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
        self.calm, self.locked, self.early = self.time + 0.5, False, 0  # the next ones have to walk up first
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

    def no_room(self):
        """They stay in line, and he can try another row. The more often he's wrong in a row, the longer that takes."""
        self.missed += 1
        self.locked = True
        self.calm = self.time + (0.8, 2.5, 4, 6)[min(self.missed, 4) - 1]
        self.bad(self.many, "%d seats, please!" % self.line[0].seats)

    def go_home(self):
        """They waited too long. That only costs him these friends and no points."""
        group = self.line.pop(0)
        self.calm, self.locked = self.time + 0.4, False
        self.bad(group.who[0], "We can't wait!")
        for who in group.who:
            who.bar, who.speed = None, 320
            who.go_to(-60, FLOOR)
            self.after(2, who.remove)
            if who.tuba:
                who.tuba.glide(-40, FLOOR + 1, 1.4)
                self.after(2, who.tuba.remove)
        self.next_one()

    def full(self, row, who):
        """The whole row gets shirts and runs down to the floor."""
        both = len({one.purple for one in who if not one.tuba}) > 1 if self.purple else False
        self.given += SEATS
        self.filled += 1
        self.score += SEATS * (2 if both else 1)
        self.float("Both schools! +30" if both else "Full row! +15", (320, place(row, 0)[1] + 16), "good")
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
        self.closed = True
        self.going = False
        self.run(self.tunnel())

    def tunnel(self):
        """Everybody with a shirt comes back and stands on both sides, and the Spanthers run in between them.

        The front line stands so low that it doesn't hide anybody who runs."""
        for one in self.marks + self.free + [self.many, self.head, self.glow, self.tip]:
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
            who = Actor(self.somebody(lines), 680 + 20 * i, 262 if back else 340, face="south" if back else "north", holds="shirt", speed=520)
            who.go_to(560 - 52 * (i // 2) - 24 * back, who.y)
            lines.append(who)
        yield 1.4
        everybody = lines + [who for row in self.rows for who in row]
        self.run(self.jump(everybody))
        self.cheer([])                                 # nobody jumps, you only hear them
        for i, picture in enumerate(PLAYERS):
            player = Actor(picture, -40 - 62 * i, 292, speed=190, holds="hand-blue")
            player.go_to(700, 292)
        yield 4.6
        self.finish("The gym is packed!" if self.score >= self.goals[0] else "Some rows stayed empty.", "%d people made a tunnel for the Spanthers." % self.given)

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
