"""The stand in the gym, seen from the front: five rows with fifteen seats. And the cannon that shoots T-shirts into it."""
import math
import random

from minigame import Actor, Game, clamp, people

STUDENTS = ("boy-backpack boy-black-hoodie boy-blond-letterman boy-green-hoodie boy-knit-hat boy-letterman boy-red-hair boy-teal-hat "
            "boy-teal-shirt girl-black-headscarf girl-blond-curls girl-blue-rain-jacket girl-braids girl-curls girl-headscarf "
            "girl-rain-jacket girl-red-braids track-captain").split()
people(STUDENTS)
ROWS, SEATS = 5, 15
FRONT, STEP = 244, 28                   # where the feet of the first row are, and how much higher the next row is
FLOOR = 300                             # and where Thor walks
# the evening sun is on everybody who is up. The ones who sit are in the shade
WARM, QUIET = "#fff1de", "#87808f"
# who gets a shirt, counted in rows and seats from the one he points at. The longer he holds it, the more shirts come out
ONE = ((0, 0),)
FIVE = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))
NINE = FIVE + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def place(row, seat):
    """Where the feet of somebody are. Row 0 is the one at the front."""
    return 26 + 42 * seat, FRONT - STEP * row


class Stand(Game):
    controls = [("arrows", "aim"), ("space", "hold it for more shirts"), ("mouse", "point to aim, click, or hold it for more shirts")]
    arrows_by = "mouse"
    scene = "stage"
    sounds_like = "gym"
    painted = [("", 0, FRONT - 4 - STEP * row, 640, 6) for row in range(ROWS)]
    says = ()
    moves = [("dust", 30, 40, 180, 170), ("dust", 230, 40, 180, 190), ("dust", 430, 30, 190, 190)]
    five, nine, burst_at = 0.3, 0.65, 1.5       # how many seconds he holds it for five shirts, for nine, and until it's too long
    rest = 0.45                                 # and how long the next shirt takes
    row, seat = 1, 5                            # who he points at
    shirt, color = "shirt", None                # what comes out of the cannon
    push = None                                 # how long he has been holding it
    begun = False                               # he pressed it for the first time, so the clock can start
    ready = 0                                   # when the next shirt is in
    way, step_in, again = (0, 0), 0, 0.2
    pointed = None
    aimed = ()
    walks = 30, 610                             # how far he walks to the left and to the right
    put_away = False                            # nobody shoots anymore
    bright = 0.75                               # how much of the sun comes in
    told = 0                                    # until when something else stands at the top
    job = None                                  # and what stands there the rest of the time

    def demo(self):
        """Behind the start sign he wakes up a whole block with two shots."""
        yield 0.4
        yield self.hold("space", 0.75)
        yield 0.5
        yield self.hold("up", 0.24)
        yield self.hold("space", 0.75)
        yield 1.4

    # ---- the line at the top

    def line(self, text, sub=None):
        """What there is to do right now, and how far he is. It stays there for as long as it's true."""
        if self.time >= self.told and (text, sub) != self.job:
            self.job = text, sub
            self.call(text, sub)

    def tell(self, text, sub=None, seconds=3.5):
        """Something new. It stands there for a moment, and then the line is back."""
        self.told, self.job = self.time + seconds, None
        self.call(text, sub)

    # ---- the people

    def fill(self, seats):
        """Puts a different student on every one of these seats, and nobody sits next to a twin."""
        self.sits = {}
        last = []
        for row, seat in seats:
            who = random.choice([s for s in STUDENTS if s not in last])
            last = (last + [who])[-8:]
            x, y = place(row, seat)
            self.sits[row, seat] = Actor(who, x, y, face="south", row=row, seat=seat, clicks=True)
        self.crowd = [self.sits[at] for at in seats]
        self.meet()

    def meet(self, never=()):
        """Everybody gets to know who sits next to them."""
        for who in self.crowd:
            around = [self.sits.get((who.row + r, who.seat + s)) for r, s in NINE[1:]]
            who.next = [o for o in around if o and o not in never]

    def claps(self):
        """Stomp, stomp, clap. Everything in the stand happens on the clap."""
        while True:
            yield 0.8
            self.clap()
            yield 0.8

    def clap(self):
        """What people do on the clap."""

    # ---- the cannon

    def bring(self):
        self.thor = Actor("thor", 320, FLOOR, face="north", tint=WARM)
        self.cannon = Actor("cannon", 320, FLOOR + 0.5, z=40, shadow=False)
        # the sun comes through the windows and falls over the crowd
        self.sun = Actor("sunlight", 320, 262, shadow=False)

    def put_down(self):
        """He's done shooting, and nobody has a line around them anymore."""
        self.put_away = True
        for who in self.aimed:
            who.lit = False
        self.aimed = ()

    def update(self, dt):
        self.sun.alpha = round(self.bright + 0.08 * math.sin(self.time * 1.7), 2)
        if self.put_away:
            return
        self.steer(dt)
        down = self.held("space") or self.mouse_down
        if self.push is None:
            if down and self.time >= self.ready:
                self.push, self.begun = 0, True
        elif down:
            self.push += dt
            if self.push > self.burst_at:
                self.too_long()
        else:
            self.fire()
        self.show_aim()
        x = place(self.row, self.seat)[0]
        self.thor.face = "north" if self.thor.toward(clamp(x, *self.walks), FLOOR, 420 * dt) else None
        self.cannon.x = self.thor.x + (random.randint(-2, 2) if (self.push or 0) > self.nine + 0.35 else 0)
        self.cannon.scale = 1 + 0.35 * min(1, (self.push or 0) / max(self.nine, 0.1))
        self.cannon.angle = math.degrees(math.atan2(place(self.row, 0)[1] - FRONT - 28, x - self.thor.x))

    def steer(self, dt):
        """Every press goes one seat further, and it keeps going while the key is down. Or he points with the mouse."""
        if self.arrows != self.way:
            self.way, self.step_in, self.again = self.arrows, 0, 0.2
        if self.way != (0, 0):
            self.step_in -= dt
            if self.step_in <= 0:
                self.step_in, self.again = self.again, 0.07
                row, seat = clamp(self.row - self.way[1], 0, ROWS - 1), self.seat + self.way[0]
                if (row, seat) not in self.sits:
                    # over the gap and right into the middle of the next block
                    seat += 2 * self.way[0]
                self.look_at(row, seat)
        elif self.mouse and self.mouse != self.pointed:
            self.pointed = self.mouse
            self.point_at(*self.mouse)

    def point_at(self, x, y):
        across = (x - 26) / 42
        row, seat = int(clamp((FRONT - 36 - y) / STEP, 0, ROWS - 1)), int(clamp(across + 0.5, 0, SEATS - 1))
        # nobody sits in the gaps between the blocks, so it's whoever is next to it
        self.look_at(row, seat if (row, seat) in self.sits else seat + (1 if across > seat else -1))

    def look_at(self, row, seat):
        if (row, seat) in self.sits:
            self.row, self.seat = row, seat

    def show_aim(self):
        """Everybody who would get a shirt right now has a bright line around them."""
        push = self.push or 0
        shape = NINE if push >= self.nine else FIVE if push >= self.five else ONE
        got = [self.sits[self.row + r, self.seat + s] for r, s in shape if (self.row + r, self.seat + s) in self.sits]
        if got != self.aimed:
            for who in self.aimed:
                who.lit = False
            for who in got:
                who.lit = True
            self.aimed = got

    def press(self, key):
        if key == "space":
            self.trigger()

    def click(self, x, y, thing):
        self.point_at(x, y)
        self.trigger()

    def trigger(self):
        """A short press shoots too, even when it's over before the next frame."""
        if self.push is None:
            if self.time >= self.ready:
                self.push, self.begun = 0, True
            else:
                self.cannon.wiggle()

    def fire(self):
        self.show_aim()
        self.push, self.ready = None, self.time + self.rest
        self.cannon.pop(1.4)
        self.sound("cork_pop")
        for i, who in enumerate(self.aimed):
            self.run(self.fly(who, i == 0))

    def fly(self, who, first):
        shirt = Actor(self.shirt, self.thor.x, self.thor.y, z=60, layer="air", shadow=False, tint=self.color)
        yield shirt.toss(who.x, who.y, 0.3, 36, 42)
        shirt.remove()
        if first:
            self.sound("cloth")
        self.hit(who)

    def hit(self, who):
        """Somebody got a shirt."""

    def too_long(self):
        """He held it too long, and all the shirts come down on him."""
        self.push, self.ready = None, self.time + 1.4
        self.bad(self.thor, "Too long!")
        self.burst("smoke", (self.thor.x, FLOOR - 64), 10)
        for i in range(6):
            shirt = Actor(self.shirt, self.thor.x, FLOOR, z=70, layer="air", shadow=False, tint=self.color)
            shirt.toss(self.thor.x + random.randint(-60, 60), FLOOR + 2, 0.6, 50)
            self.after(1.2, shirt.remove)
