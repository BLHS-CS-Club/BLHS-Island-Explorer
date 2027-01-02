"""What the first game, the one at Sumner and the final have in common: Thor has the ball, all of them want his flags, and he runs up the field again and again."""
import random
from minigame import Actor, chance, clamp, crowd, shuffled
from field import LONG, WIDE, ZONE
from players import BIG, FAST, REST, FieldGame, Flag, Girl, Player, team

# Spanaway Lake, and everybody from our own team
LAKE = team("lake", 6)
OURS = team("ours", 7, dives=False)
# where he starts after they had the ball, and where he goes for two more points
START, TWO = 5, 40


class FirstGame(FieldGame):
    """Thor runs up the field. He turns away from one girl and spins between two, and a run only counts when he gets to the end zone."""
    title = "The first game ever"
    how = "You have the ball. Run to the end zone before somebody pulls one of your flags, and get more than their 35 points."
    controls = [("left right", "run around them"), ("space", "spin"), ("mouse", "run there, click to spin")]
    arrows_by = "mouse"
    clock = 90
    sides = ("BLHS", "Spanaway Lake")
    colors = ("#3fb3a6", "#d9dde2")
    goals = ("Score two touchdowns", "Get more than 23 points", "Get more than their 35")
    # what the people in the stands wear, or "home" for our own stadium
    fans = "home"
    # when they had how many points that night, in parts of the whole time
    theirs_at = ((0.12, 7), (0.42, 14), (0.62, 21), (0.8, 28), (0.94, 35))
    learns = ("turn", "spin")
    # what the line on top says while he runs, and what's under it, once for every try he has
    job = "Run to the end zone!"
    tries = ("You have two tries.", "This is your last try.")
    # 1 when he can run left and right while everything waits for him
    walks = 0
    # how many yards he runs in a second
    pace = FAST
    # it was 40 degrees that night, so everybody saw their breath
    cold = True
    # what's different in the second half
    later = "Now all of them come at you at once."
    # who's on the other team
    them = LAKE

    def start(self):
        FieldGame.start(self)
        self.whole = self.clock
        self.live = self.half = self.scored = False
        # how good they are right now. It goes up with every touchdown, and down when he doesn't get there
        self.tough = 0
        self.push = self.touchdowns = self.breath = 0
        self.line = START
        self.places()
        self.weather()

    def weather(self):
        """What comes out of the sky or flies by in the other years."""

    def places(self):
        """Who and what stands around the field."""
        if self.fans == "home":
            self.field.at_home()
        else:
            for side in (-1, 1):
                self.field.stand(side * 30.6, 3, colors=self.fans)
            for i in (-1, 0, 1):
                self.field.add(crowd("stand", rows=3, colors=self.fans, x=0, y=0, wide=160, mix=60 + i), i * 13, LONG + ZONE + 4, 1.6)
        for up in (LONG, LONG + ZONE):
            for side in (-WIDE, WIDE):
                self.field.add(Actor("cone", 0, 0), side, up, 0.8)

    @property
    def gone(self):
        """How much of the time is over, from 0 to 1."""
        return 1 - self.clock / self.whole

    # ---- his hands

    def does(self):
        """He spins, when there is something to spin for."""
        if not self.live:
            self.thor.hop(8)
        elif not self.thor.spin():
            self.thor.wiggle()
        else:
            self.sound("whoosh")

    def guarding(self, why):
        """Slapping their hands away isn't allowed, so that run doesn't count."""
        self.banner("Flag guarding", why, 1.8)
        self.sound("deny")
        self.ends(self.line)

    # ---- the run

    def update(self, dt):
        across, thor, field = self.wants(), self.thor, self.field
        if self.teaches(across):
            return thor.step(dt, across * self.walks, 0)
        self.push = max(0, self.push - dt)
        if self.live and thor.wants < 0.15 and not thor.spins and thor.dizzy <= 0:
            # he pressed it a moment too early, and he meant this one
            self.does()
        thor.wants += dt
        wasted = thor.wasted
        thor.step(dt, across, self.pace + (3 if self.push else 0) - abs(across))
        if self.live and thor.wasted > wasted:
            if wasted:
                self.guarding("You can't push their hands away, so that run doesn't count.")
            else:
                self.tells("Too early")
        field.up += thor.fast * dt
        field.roll()
        self.breathes(dt)
        for girl in self.girls:
            what = girl.chase(thor, dt) if self.live or girl.does in ("jumps", "has it") else None
            girl.shown(dt)
            girl.stands(field, *girl.seen)
            girl.lets_see(thor)
            for flag in girl.has:
                flag.hangs(dt, 0)
            if not self.live:
                continue
            if what == "missed":
                self.missed(girl)
            elif what:
                self.pulled(girl)
        if self.live and field.up >= LONG:
            self.scored = True
            self.ends(LONG)

    def teaches(self, across):
        """True while everything waits until he does what helps."""
        near = [g for g in self.girls if g.does == "runs" and g.up - self.field.up < 4.6] if self.live else []
        what = near and ("turn" if near[0].alone else "spin")
        if what not in self.lesson:
            return False
        thor = self.thor
        way = -1 if thor.was > 2 or thor.side > 6 and thor.was > -2 else 1
        self.waited += self.dt
        if self.waited > 6 or thor.spins or what == "turn" and across * way > 0:
            self.learned(what)
            return False
        if not self.hint:
            self.call("She's close. Turn!" if what == "turn" else "Two of them. Spin!")
            self.shows_key("space" if what == "spin" else "left" if way < 0 else "right")
        return True

    def breathes(self, dt):
        """A small cloud in front of his mouth, and in front of whoever comes next."""
        self.breath += dt
        if not self.cold or self.breath < 1.2:
            return
        self.breath = 0
        ahead = sorted((g for g in self.girls if g.does == "runs" and 3 < g.up - self.field.up < 16), key=lambda g: g.up)
        for who in [self.thor] + ahead[:1]:
            size = who.scale
            puff = Actor("puff-big", who.x + 8 * size, who.y, z=52 * size, scale=0.35 * size, alpha=0.38, shadow=False)
            puff.glide(who.x + 22 * size, who.y - 6, 1)
            puff.grow(0.9 * size, 1)
            self.after(0.45, self.thins, puff)
            self.after(1, puff.remove)

    def thins(self, puff):
        puff.picture, puff.alpha = "puff-gone", 0.24

    def missed(self, girl):
        """She lies on the grass, and he's a bit faster for a moment."""
        if self.thor.spins:
            self.thor.good = True
        girl.thump(1)
        self.push = 0.7
        self.cheer(None, 0.5)

    def pulled(self, girl):
        """She has one of his flags."""
        thor = self.thor
        flag = min((f for f in thor.flags if f.hung), key=lambda f: abs(thor.side + f.side - girl.side))
        girl.does = "has it"
        girl.hand = 1 if girl.side > thor.side and thor.side < 11 or thor.side < -11 else -1
        girl.beside = thor.side + girl.hand * 3
        flag.goes_to(girl, girl.hand)
        girl.has = [flag]
        self.tells(self.why(girl))
        self.freeze(0.1)
        self.shake(3)
        self.sound("flag_off")
        self.ends(self.field.up)

    def tells(self, what):
        """What went wrong."""
        self.float(what, self.thor, "bad")

    def why(self, girl):
        """What he should have done."""
        return "Too early" if self.thor.dizzy > REST else "Turn!" if girl.alone else "Spin!"

    def ends(self, line):
        """The play is over, and the next one starts at line."""
        self.live = self.thor.runs = False
        self.line = line

    # ---- the game

    def play(self):
        """One drive after the other, until the time is over."""
        while self.clock > 0:
            yield from self.drive()
            yield from self.their_ball()
        self.the_end()

    def the_end(self):
        """It's over, and it says how it went."""
        self.finish("We beat Spanaway Lake!" if self.score > 35 else "Time's up", "%d to 35. In the real game it was 23 to 35." % self.score)

    def drive(self):
        """Two tries to get to the end zone. The second one starts where he lost his flag."""
        self.line = START
        for which in self.tries:
            self.asks(self.job, which)
            yield from self.down(self.line, self.rows(self.line))
            self.asks()
            if self.scored or self.clock <= 0:
                break
            yield 0.6
        if self.scored:
            self.tough = min(10, self.tough + 2)
            yield from self.touchdown()
        else:
            self.tough = max(0, self.tough - 1)

    def rows(self, line):
        """Who comes at him, as (how far up, how many next to each other)."""
        if self.lesson:
            return ((line + 10, 1), (line + 20, 2), (line + 30, 1), (line + 39, 2))
        rows, up, many = [], line + 10, chance(0.5)
        if self.half and not self.wall:
            self.wall = many = True
        while up < LONG + 2:
            rows.append((up, (5 if self.half and (len(rows) == 0 or chance(0.4)) else 2) if many else 1))
            many = not many
            up += 10 - self.tough * 0.38 + random.uniform(-0.6, 0.6)
        return rows

    # if the wall of five was there already
    wall = False

    def clean(self, line):
        """Everybody from the last play goes, he gets a new flag, and he stands at line."""
        thor = self.thor
        for girl in self.girls:
            for flag in girl.has:
                flag.remove()
            girl.remove()
        for i, flag in enumerate(thor.flags):
            if not flag.hung:
                thor.flags[i] = Flag(thor, i * 2 - 1)
        self.girls = []
        self.field.up, self.line = line, line
        thor.spun, thor.dizzy, thor.wasted, self.scored = None, 0, 0, False

    def add_row(self, up, many):
        """One girl that far up the field, or some of them next to each other."""
        side = clamp(self.thor.side + random.uniform(-6, 6), -11, 11) if many < 4 else 0
        for i, who in enumerate(shuffled(self.them)[:many]):
            self.girls.append(Girl(who, side, up, (i - (many - 1) / 2) * 2 if many > 1 else None, 2.2 + self.tough * 0.35))

    def down(self, line, rows):
        """One play, until somebody has a flag or he's in the end zone."""
        self.clean(line)
        for up, many in rows:
            self.add_row(up, many)
        yield 0.35
        self.live = self.thor.runs = True
        yield self.until(lambda: not self.live)

    def touchdown(self):
        """Six points, and then he tries for two more."""
        self.score += 6
        self.touchdowns += 1
        self.counts()
        self.cheer(None, 1.5)
        yield from self.pull_it_off()
        if self.clock > 0:
            self.asks("Run to the end zone again!", "You get two more points for it.")
            yield from self.down(TWO, ((TWO + 6, 2), (LONG + 1, 1)))
            self.asks()
            if self.scored:
                self.score += 2
                self.float("+2", self.thor, "good")
                self.counts()
            yield 0.5

    def pull_it_off(self):
        """Somebody from his team pulls a flag off him, so the referee sees that it comes off."""
        thor = self.thor
        yield 0.1
        side = -1 if thor.side > 0 else 1
        thor.face = "south"
        mate = Player(OURS[0], scale=BIG)
        mate.x, mate.y = thor.x + side * 170, thor.y + 1
        self.burst("confetti", (thor.x, 170), 30)
        self.banner("Touchdown!", None, 1)
        mate.glide(thor.x + side * 52, thor.y + 1, 0.4)
        for step in range(24):
            mate.runs(self.dt)
            yield
        flag = thor.flags[side > 0]
        mate.looks("cheer", side > 0)
        flag.goes_to(mate, side)
        self.sound("flag_off")
        for step in range(38):
            flag.hangs(self.dt, 0)
            if step % 24 == 0:
                mate.hop()
                thor.hop()
            yield
        flag.remove()
        mate.remove()

    def counts(self):
        """Which stars he has now."""
        for n, yes in ((1, self.touchdowns > 1), (2, self.score > 23), (3, self.score > 35)):
            if yes:
                self.earn(n)

    def their_ball(self):
        """They score just like they did that night, and we get the ball back."""
        points = max([0] + [p for at, p in self.theirs_at if self.gone >= at])
        if points > self.theirs:
            self.theirs = points
            self.call(self.sides[1] + " scores.", None, 1.2)
            yield 0.5
        if self.gone > 0.5 and not self.half:
            self.half = True
            self.banner("Second half", self.later, 1.6)
            yield 0.6

    def time_up(self):
        """Whoever is still running gets to finish that run."""
        if self.live:
            self.call("Time's up, but this run still counts!")
