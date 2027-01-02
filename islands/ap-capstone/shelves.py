"""The second part of AP Research. It's the night before the paper is due, a storm breaks in, and the bookcases fall over one after the other behind him."""
import math
import random

from minigame import Actor, Box, KeyPlate, chance, clamp

from library import Library

RUN, GRAVITY, BIG, HOP = 205, 900, 330, 205
TOP, HALF, OVER = 168, 34, 11                           # how high the bookcases are, half of how wide, and how far his feet may hang over
NEAR, WIDE, NEXT = 152, 206, 68                         # from one to the next, or right next to each other
CLIMB, RIDE, PAGES, NEED, TIME = 0.45, 0.9, 20, 16, 27   # 20 pages have 5,000 words, and 16 pages are the 4,000 it needs
EDGE = 24                                               # so close to the edge he waits before the first three jumps


def wave_speed(t, far):
    """Fast when it's far behind him and slower when it's close, so it's always there and hardly ever gets somebody who runs."""
    return (199 if t < 9 else 213 if t < 18 else 227) * (0.72 + 0.4 * min(1, max(0, (far - 60) / 150)))


class Shelves(Library):
    def start(self):
        super().start()
        self.cases, self.pages, self.bits, self.tiles, self.lights_up = [], [], [], [], []
        self.saved, self.cookies, self.caught, self.jumped, self.run_time, self.taps = 0, 0, 0, False, 0, 0
        self.x, self.y, self.vy, self.wave = 0, TOP, 0, -260
        self.air, self.halt, self.big = False, 0, False
        self.lesson, self.lesson_t, self.tip_2 = 0, 0, None

    def storm(self):
        """The window bursts open, all lanterns go out, and all his pages are in the air."""
        self.part = "night"
        self.me = None
        self.board.alpha = self.book.alpha = self.shade.alpha = 0
        self.tip.show()
        self.point()
        self.call("April. Your paper is due tomorrow.")
        for who in self.crowd:
            who.state = "goes"
        self.sound("school_bell")
        self.rains = self.every(3.5, self.sound, "rain")
        yield 1.5
        black = Box(320, 340, 760, 420, "#07060c", layer="screen", alpha=0)
        for k in range(18):
            black.alpha = (k + 1) / 18
            yield
        self.everybody_goes()
        for one in self.stuff + self.wall:
            one.remove()
        self.stuff = []
        self.place.remove()
        self.builds()
        self.part = "gets ready"
        yield 0.3
        for k in range(18):
            black.alpha = 1 - (k + 1) / 18
            yield
        black.remove()
        self.sound("thunder")
        self.shake(5, 0.4)
        self.flash.alpha = 0.5
        self.sound("glass")
        for i in range(9):                               # there goes his paper
            one = Actor("page", self.thor.x + 20, 267, z=130 + 6 * i, shadow=False)
            self.run(self.blows_away(one, i))
        self.call("The storm takes your paper!", "jump from shelf to shelf and catch the pages")
        self.thor.say("Run!", 0.8)
        yield 1
        self.part = "runs"
        self.tip.who = None
        self.tip_2 = KeyPlate()

    def builds(self):
        """The long hall with the tall windows, and a street of bookcases."""
        self.darkness = 0.34
        self.tiles = [Actor("storm_hall", 0, -100, layer="floor", z=-442, shadow=False, flip=i == 1, n=i) for i in range(2)]
        self.floor = [Actor("boards", 0, -90, layer="floor", z=-90 - 344, shadow=False, n=i) for i in range(3)]       # 528 wide
        self.flash = Box(320, 340, 760, 420, "#dfe4ff", layer="floor", alpha=0)
        self.tops = [0, NEXT, 2 * NEXT] + [2 * NEXT + NEAR * (k + 1) for k in range(5)]      # he can get going first, and then nothing surprises him
        self.stands = 0
        self.thor.x, self.thor.y = 0, 266
        self.thor.z, self.thor.shines = 266 - TOP, 70
        self.x, self.y, self.wave = 0, TOP, -260
        self.camera = -250
        self.more_street()

    def more_street(self):
        """Only what's close to the picture gets built."""
        while self.tops[-1] < self.x + 1700:
            self.tops.append(self.tops[-1] + (WIDE if len(self.tops) > 15 and chance(0.3) else NEXT if chance(0.14) else NEAR))
        while self.stands < len(self.tops) and self.tops[self.stands] < self.camera + 760:
            n, x = self.stands, self.tops[self.stands]
            case = Actor("case_%d" % (n % 5 + 1), x, 262, z=-24, joint="bottom", shadow=False, falls=0, there=x)
            self.cases.append(case)
            if n % 3 == 1:
                lamp = Actor("chandelier", x, 180, z=180 - 84, shadow=False, swings=5, shines=70, there=x, falls=0)
                self.lights_up.append(lamp)
            if n and (n < 6 or chance(0.92)):
                self.a_page(n, (x + self.tops[n + 1]) / 2 + 4)
            self.stands += 1

    def a_page(self, n, x):
        high = n in (3, 4) if n < 6 else chance(0.5)     # first a low one, then the high ones
        behind = self.run_time > 7 and self.saved < (10 + 2 * self.lost_rounds) * self.run_time / TIME and self.taps < 1.4 * self.run_time
        behind = behind and chance(0.5 + 0.2 * self.lost_rounds)      # whoever is behind finds two at once, but not by hitting everything
        page = Actor("page", x, 268, z=268 - TOP + (98 if high else 38), shadow=False, swings=14, hovers=4, mine=True, worth=2 if behind else 1, shines=30)
        if behind:
            page.attach(Actor("page", angle=16, shadow=False), 9, -3, behind=True)
        self.pages.append(page)
        if n > 8 and chance(0.7):                        # somebody's cookie recipe is up there, too
            self.pages.append(Actor("cookie_page", x, 268, z=268 - TOP + (38 if high else 98), shadow=False, swings=14, hovers=4, mine=False, worth=0, shines=30))

    def blows_away(self, one, i):
        for k in range(70):
            one.x += 5 + i * 0.6
            one.z += 2.2 * math.sin(k / 9 + i) + 0.7
            one.angle += 5 + i
            yield
        one.remove()

    # ---- sixty times a second

    def pace(self):
        """The whole street is a little slower at first, and after a lost round all the way."""
        return min(1, 0.8 + 0.2 * clamp((self.run_time - 5) / 6, 0, 1)) - 0.04 * self.lost_rounds

    def stands_at(self):
        """The bookcase he's on, or where he comes down next."""
        here = min(q for q in self.tops if q > self.x - HALF - 9)
        while here + NEXT in self.tops:                  # two right next to each other
            here += NEXT
        return here

    def shows_the_jump(self):
        """Tap or hold hangs on the bookcase he jumps from, and on the one after it. Pale is coming, and bright is now."""
        here = self.stands_at()
        for tip in (self.tip, self.tip_2):
            there = min(q for q in self.tops if q > here)
            while there - here == NEXT:                  # two right next to each other
                here, there = there, min(q for q in self.tops if q > there)
            high = there - here > 170 or any(p.mine and here < p.x < there and p.z > 268 - TOP + 70 for p in self.pages)
            tip.x, tip.y = here, TOP + 34
            tip.show("space", "Hold" if high else "Tap", now=tip is self.tip and not self.air and self.x > here + (-18 if high else -6))
            here = there

    def waits_for_it(self, dt, fresh):
        """The first three jumps can't go wrong. He stands at the edge until he presses, and the storm waits, too."""
        while self.lesson < 3 and self.x > self.tops[2 + self.lesson] + HALF + OVER:    # whoever jumped before the edge can do that one
            self.lesson, self.lesson_t = self.lesson + 1, 0
        if self.lesson >= 3 or self.air or self.x < self.tops[2 + self.lesson] + EDGE:
            return False
        self.lesson_t += dt
        if not fresh and self.lesson_t < 5:
            return True
        self.lesson, self.lesson_t = self.lesson + 1, 0
        if not fresh:                                    # nobody there, so he hops by himself
            self.air, self.vy, self.big = True, -HOP, False
        return False

    def runs(self, dt):
        dt *= self.pace()
        waits = self.lesson_t
        self.run_time += dt
        if self.riding:
            self.on_the_books(dt)
        elif self.halt > 0:
            self.halt -= dt
        else:
            self.steps(dt)
        if self.lesson_t > waits:
            self.run_time -= dt
        elif not self.riding:
            self.wave = max(self.wave + wave_speed(self.run_time, self.x - self.wave) * (1 - 0.05 * self.lost_rounds) * dt, self.x - 235)
        if self.wave > self.x - 14:
            self.rides()
        thor = self.thor
        thor.x, thor.z = self.x, 266 - self.y
        self.camera += (self.x - 230 - self.camera) * min(1, dt * 10)
        self.more_street()
        self.falls(dt)
        self.takes_pages()
        self.shows_the_jump()
        if self.run_time > TIME - 3 * self.lost_rounds and not self.air and not self.riding:
            self.part = "jumps off"
            self.run(self.takes_off())

    def steps(self, dt):
        """He runs by himself, and Space is a hop or a big jump."""
        down = self.held("space") or self.held("up") or self.mouse_down
        fresh, self.jumped = down and not self.jumped, down
        if self.waits_for_it(dt, fresh):
            return
        self.x += RUN * dt
        self.taps += 1 if fresh else 0
        self.hectic = max(0, self.hectic - dt * 1.8)
        if fresh:
            self.hits_everything(1)
        here = min(self.tops, key=lambda q: abs(q - self.x))
        if not self.air:
            if fresh or self.early > 0 and down:
                self.air, self.vy, self.big, self.early = True, -BIG, True, 0
                self.sound("whoosh")
            elif self.x > here + HALF + OVER:
                self.air, self.vy, self.edge = True, 0, 0.2     # a jump that comes a moment too late still counts
            return
        self.edge -= dt
        if fresh and self.edge > 0:
            self.vy, self.big, self.edge = -BIG, True, 0
            self.sound("whoosh")
            return
        self.early = 0.18 if fresh else self.early - dt
        if self.big and not down:
            self.vy, self.big = max(self.vy, -HOP), False
        self.vy += GRAVITY * dt
        self.y += self.vy * dt
        if self.vy > 0 and self.y >= TOP:
            if abs(here - self.x) <= HALF + OVER:
                self.y, self.air, self.vy = TOP, False, 0
                self.slips = 0
                self.burst("dust", (self.x, TOP), 3)
                self.sound("talk_wood")
            elif self.y > TOP + 26:                      # he just gets the edge of the next one and pulls himself up
                self.x = min(q for q in self.tops if q > self.x) - HALF + 4
                self.y, self.vy, self.air, self.halt = TOP, 0, False, CLIMB
                self.streak = 0
                self.thor.wiggle()
                self.sound("stick")
                self.thor.say("Phew!", 0.6)
                self.slips += 1
                if self.saved and self.slips > 1 + self.lost_rounds:     # once is fine, but after that he has both hands on the wood
                    self.saved -= 1
                    self.bad(self.thor, "1 page gone")
                    self.run(self.blows_away(Actor("page", self.x, 267, z=267 - TOP + 30, shadow=False), 3))
                    self.counts()

    early, edge, riding, slips, hectic = 0, 0, None, 0, 0

    def press(self, key):
        if self.part == "runs" and key not in ("space", "up", "w"):
            self.hits_everything(0.7)
        else:
            super().press(key)

    def hits_everything(self, much):
        """Nobody has to jump twice a second. Whoever hits all the keys loses a page with every few of them."""
        self.hectic += much
        if self.hectic > 3.4:
            self.hectic = 1.8
            if self.saved:
                self.saved -= 1
                self.bad(self.thor, "Too many jumps! 1 page gone")
                self.counts()

    def on_the_books(self, dt):
        """Over he goes, head over heels, until he's up on the next one that still stands."""
        start, there, t = self.riding
        self.riding[2] = t = min(1, t + dt / RIDE)
        self.x, self.y = start + (there - start) * t, TOP - 70 * math.sin(math.pi * t)
        self.thor.picture, self.thor.angle = "ball_thor", 720 * t
        self.wave = max(self.wave, self.x - 200)
        if t >= 1:
            self.thor.picture, self.thor.angle = "thor", 0
            self.y, self.wave, self.riding = TOP, self.x - 235, None

    def rides(self):
        """The books get him. He rides on them for a moment and it costs him two pages."""
        self.caught += 1
        self.saved = max(0, self.saved - 2)
        self.riding = [self.x, min(q for q in self.tops if q > self.x + 240), 0]
        self.vy, self.air, self.halt = 0, False, 0
        self.bad(self.thor, "2 pages gone")
        self.shake(6, 0.4)
        self.sound("crash")
        self.counts()

    def falls(self, dt):
        for case in list(self.cases):
            if case.falls == 0 and self.wave > case.there - 20:
                case.falls = 0.01
                self.sound("case")
                self.shake(2, 0.15)
                for i in range(2):
                    self.run(self.book_flies(case.there + 20 * i))
            if 0 < case.falls < 1:
                case.falls = min(1, case.falls + dt / 0.35)
                case.angle = 60 * case.falls * case.falls
                if case.falls >= 1:
                    self.burst("dust", (case.there + 90, 250), 6)
            if case.there + 150 < self.camera:
                case.remove()
                self.cases.remove(case)
        for lamp in list(self.lights_up):
            if lamp.falls == 0 and self.run_time > 9 and lamp.there < self.x - 40:
                lamp.falls = 1
                self.sound("keys_fall")
            if lamp.falls:
                lamp.falls += 900 * dt
                lamp.z -= lamp.falls * dt
                if lamp.z < -60:
                    self.burst("sparks", (lamp.x, 262), 10)
                    self.sound("crash")
                    self.shake(4, 0.2)
                    lamp.there = -9999
            if lamp.there + 120 < self.camera:
                lamp.remove()
                self.lights_up.remove(lamp)

    def book_flies(self, x):
        one = Actor(random.choice(("has_book", "hide_book", "notebook")), x, 269, z=80, scale=0.7, shadow=False)
        self.run(self.tumbles(one))
        yield one.toss(x + random.randint(40, 130), 276, 0.7, high=random.randint(60, 120))
        yield 0.2
        one.remove()

    def tumbles(self, one):
        while not one.gone:
            one.angle += 13
            yield

    def takes_pages(self):
        for page in list(self.pages):
            near = 1.15 if page.mine else 0.66              # nobody takes a cookie recipe because it's a little too close
            if abs(page.x - self.x) < 27 * near and abs(268 - page.z - 14 - (self.y - 30)) < 32 * near:
                self.pages.remove(page)
                if page.mine:
                    self.saved = min(PAGES, self.saved + page.worth)
                    self.good((page.x, 268 - page.z - 30), 15, "2 pages!" if page.worth > 1 else None)
                    self.sound("page")
                else:
                    self.cookies += 1
                    self.saved = max(0, self.saved - 1)
                    self.bad(self.thor)
                    self.float("Cookie recipe! 1 page gone", (page.x, 268 - page.z - 34), "bad")
                page.fly_into(self.thor, 0.18)
                self.counts()
            elif page.x + 60 < self.camera:
                self.pages.remove(page)
                page.remove()

    def counts(self):
        self.call("Tap for low pages, hold for high ones" if self.run_time < 10 else "Save 16 pages for your paper",
                  ("%d of %d pages, %s words" % (self.saved, NEED, self.words())) if self.saved < NEED else "%d pages, %s words" % (self.saved, self.words()))
        if self.saved * 250 >= 4000:
            self.earn(2)

    def words(self):
        n = self.saved * 250
        return "%d,%03d" % (n // 1000, n % 1000) if n >= 1000 else str(n)

    def backdrop(self, dt):
        """The windows go by more slowly than the bookcases."""
        for one in self.tiles:
            one.x = self.camera + 320 + 688 * one.n - (self.camera * 0.35) % 1376 + (1376 if 688 * one.n - (self.camera * 0.35) % 1376 < -688 else 0)
        for one in self.floor:
            k = int(self.camera // 528) + one.n
            one.x, one.flip = 528 * k, k % 2 == 1        # every second one turned over, so they always fit together
        self.flash.x = self.camera + 320
        if self.flash.alpha > 0.01:
            self.flash.alpha *= 1 - min(1, dt * 7)
        elif chance(dt / 3.2):
            self.flash.alpha = 0.4
            self.after(0.5, self.sound, "thunder")

    def takes_off(self):
        """The last bookcase tips over, there's nothing left to land on, and then his own pages catch him."""
        thor = self.thor
        self.tip.show()
        self.tip_2.remove()
        if 2 not in self._done:                        # the shelves are all down, so there are no more pages
            self.out_of_reach(2)
        self.call("You saved %s" % ("1 page" if self.saved == 1 else "%d pages" % self.saved), "%s words" % self.words())
        self.wave = self.x - 60
        self.sound("whoosh")
        self.slow(1.1, thor)
        x, y = self.x, self.y
        for k in range(46):
            self.x, self.y = x + 3 * k, y - 95 * math.sin(math.pi * min(1, k / 60))
            thor.x, thor.z = self.x, 266 - self.y
            if k % 5 == 0 and k // 5 < max(4, self.saved // 2):
                page = Actor("page", self.x - 260, 270, z=60 + 20 * (k % 4), shadow=False)
                self.run(self.catches(page))
            yield
        self.plane_comes()
        self.sound("win")
        for case in self.cases:
            case.falls = max(case.falls, 0.01)
        self.sound("crash")
        self.shake(7, 0.5)
        for k in range(48):
            self.x += 3
            self.y -= 0.12 * k
            self.glider.x, self.glider.z = self.x, 268 - self.y
            self.glider.angle = -24 * min(1, k / 20)
            thor.x, thor.z = self.x - 6, 270 - self.y - 12
            yield

    def catches(self, page):
        for k in range(26):
            page.x += (self.x - page.x) * 0.16
            page.z += (268 - self.y - page.z) * 0.16
            page.angle += 17
            yield
        page.remove()
