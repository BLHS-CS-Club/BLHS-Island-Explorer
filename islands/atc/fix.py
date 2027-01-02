"""Fix the game. The program on the right runs the little game on the left, and it has bugs in it."""
import random

from minigame import Actor, Code, Game, KeyPlate, Words, clamp, people, pictures

from bugs import BUGS, BUGS_THAT_FLY, PLAY
from screen import FLOOR, LEFT, RIGHT, TILE, Screen

CLUB = "boy-hoodie track-captain boy-sweater robotics-captain track-coach".split()
people(CLUB)
pictures("keys.png", 28, 36, "up-key up-key-in down-key down-key-in right-key right-key-in")

# the world the game is in each year. A bug can say it wants another one
WORLD = {1: "beach", 2: "jungle", 3: "harbor", 4: "snow"}
# for each year, how many ducks in his own game are a star, and how many are one more
DUCKS = {1: (18, 32), 2: (15, 32), 3: (12, 21), 4: (10, 22)}
# how many times he has to touch the bug that gets out of the computer
TOUCHES = {1: 3, 2: 4, 3: 4, 4: 4}
# how many seconds until somebody helps him with a bug
HINT = {1: 12, 2: 14, 3: 16, 4: 14}
# how long he plays the finished game, and when it starts to rain ducks
SECONDS = 25
RAIN = 10
# the numbers he plays with when this year's bugs weren't about them, and how small and big his own can be
USUAL = {"speed": 4, "jump": 8, "gravity": 3, "ducks": 6}
FITS = {"speed": (3, 6), "jump": (8, 10), "gravity": (2, 3), "ducks": (10, 40)}
# the keys that make a number bigger, and the ones that make it smaller
MORE = ("up", "right", "space")
LESS = ("down", "left")
# what somebody says about it when he has caught it
BEETLES = {
    1: "In 1947 somebody found a moth stuck in a computer.",
    2: "Thomas Edison already called them bugs, and he never even had a computer.",
    3: "In 1962 a rocket had to be blown up because of one mistake in its code.",
    4: "That moth from 1947 is in a museum now.",
}
# what works in each place, for the games with more than one bug, and what somebody calls the line that's still wrong
WORKS = {"speed": range(1, 6), "jump": range(7, 13), "gravity": range(3, 5), "ducks": range(9, 41), "deletes": ("duck",),
         "sign": (">=", "=="), "rows": range(2, 9), "across": range(3, 9)}
LINES = {"speed": "thor.speed", "jump": "thor.jump_power", "gravity": "gravity", "ducks": "the for line", "deletes": "the remove line",
         "sign": "the if score line", "rows": "the first line", "across": "the second line"}
# what he changes down on the ground. Nobody's words may cover that up
LOW = ("ducks", "rise", "gap", "rows", "across", "bridge")
# so many different keys right after each other, and the computer waits until he lets go
TOO_MANY = 6
# where the bug sits in the computer, and what the computer says while he chases it
COMPUTER = (520, 160)
CHASE = """bug = Actor("ladybug")

while bug.awake:
    bug.run_from(thor)

    if thor.near(bug):
        touched += 1

    if touched == %d:
        bug.sleep()"""
OPEN = """
  T
############
"""


class FixTheGame(Game):
    title = "Fix the game"
    called = "the club's game"
    how = "Change the code until Thor gets to the flag. When all the bugs are fixed, you play the game yourself and catch ducks in it."
    controls = {1: [("↑ ↓", "change the code"), ("← → ↑", "run and jump later"), ("mouse", "click on the arrows, and later where he should go")],
                2: [("↑ ↓", "change the code"), ("← →", "pick another line"), ("← → ↑", "run and jump later"), ("mouse", "click on the arrows, and later where he should go")],
                3: [("↑ ↓", "change the code"), ("← → ↑", "run and jump later"), ("mouse", "click on the arrows, and later where he should go")],
                4: [("↑ ↓", "change the code"), ("← →", "pick another line"), ("← → ↑", "run and jump later"), ("mouse", "click on the arrows, and later where he should go")]}
    scene = "clubhouse"
    # nothing is timed at the start, so nobody has to count 3, 2, 1 in front of an empty screen
    own_start = True
    goals = {year: ("Fix all %d bugs" % len(BUGS[year]) if year < 4 else "Fix all 3 games",
                    "Get %d ducks in your game" % few,
                    "Get %d ducks in your game" % many) for year, (few, many) in DUCKS.items()}
    windows = [(LEFT, 54, RIGHT - LEFT, 192)]

    def start(self):
        self.club = [Actor(name, 74 + 104 * i, 334 + i % 2 * 5, face="north", tint="#d6bdb9") for i, name in enumerate(CLUB)]
        self.code = Code("", 464, 73)
        self.error = Words("", 464, 184, color="#ff9a86", align="left")
        self.more = Actor("up-key", 480, 262, shadow=False, clicks=True)
        self.less = Actor("down-key", 556, 262, shadow=False, clicks=True)
        self.other = Actor("right-key", 578, 262, shadow=False, alpha=0)
        self.keys = {"up": self.more, "down": self.less, "right": self.other}
        for key in self.keys.values():
            key.label = Words("", key.x, 254, size=2, color="#fff0cf", align="left")
        self.world = WORLD.get(self.level, "beach")
        self.found = []
        self.bug = None
        self.low = False
        self.said = ""
        self.values = []
        self.hole = 0
        self.changed = False
        self.screen = None
        self.kept = dict(USUAL)
        self.fixed = 0
        self.waited = 0
        self.typed = ""
        self.typed_at = 0
        self.skip = False
        self.next = KeyPlate(None, "", x=522, y=250, layer="screen")
        self.note = Words("", (LEFT + RIGHT) / 2, 78, size=2, color="#fff0cf", plate=True)
        self.last = None
        self.last_at = 0
        self.rush = 0
        self.jammed = 0
        self.picked = False
        self.got = 0
        self.most = 0
        self.made = 0
        self.goal(0, len(BUGS[self.level]))

    def play(self):
        bugs = BUGS[self.level]
        for bug in bugs:
            yield from self.fix(bug)
            if bug is bugs[len(bugs) // 2]:
                yield from self.chase()
        self.earn(1)
        yield from self.play_it()

    def fix(self, bug):
        self.bug = bug
        self.values = [start for name, start, values in bug.holes]
        self.hole = 0
        self.changed = False
        more = dict(world=self.world, speed=self.kept["speed"])
        more.update({name: self.kept[name] for name in bug.keeps})
        more.update(bug.more)
        self.screen = Screen(self, bug.room, **more)
        self.low = self.screen.ruler or any(name in LOW for name, start, values in bug.holes)
        for i in range(len(bug.holes)):
            self.tell_screen(i)
        if len(bug.holes) > 1:
            self.show_keys(self.more, self.less, self.other)
        else:
            self.show_keys(self.more, self.less)
        self.show()
        self.ask()
        self.point(self.more if self.picked or len(bug.holes) == 1 else self.other)
        self.tell(bug.report, 4)
        help = self.run(self.help(bug))
        yield self.until(lambda: self.screen.won)
        self.cancel(help)
        self.point()
        self.show_keys()
        for i, (name, start, values) in enumerate(bug.holes):
            if name in USUAL:
                self.kept[name] = self.values[i]
        self.bug = None
        self.fixed += 1
        self.goal(self.fixed, len(BUGS[self.level]))
        self.code.text = bug.code % tuple(self.values)
        self.sound("win")
        self.call("Fixed!")
        self.react(bug.lesson(self.values), 5)
        yield from self.reads()
        self.low = False
        self.screen.clear()
        self.screen = None

    def reads(self):
        """Time to read what somebody said. Space goes on."""
        yield 0.5
        self.skip = False
        self.next.show("space", "Next")
        yield self.until(lambda: self.skip, 4)
        self.next.show()

    def ask(self):
        """The line on top. It says which key to press until he has done it."""
        bug = self.bug
        many = len(bug.holes) > 1
        flag = "Get Thor to the flag."
        if many and not self.picked:
            self.call("Left and right pick a line.", "Up and down change it.")
        elif not self.changed:
            words = isinstance(self.values[self.hole], str)
            self.call(("Click up for the next word." if self._mousy else "Press up for the next word.") if words else "Up or down changes the number.", flag)
        else:
            self.call(flag, "Left and right pick a line." if many else None)

    def help(self, bug):
        """When he has been at it for a while, somebody says what to try, and then which line is still wrong."""
        wait = HINT[self.level] / (1 + 0.5 * self.lost_rounds)
        while True:
            yield wait
            self.tell(bug.hint, 6)
            if len(bug.holes) > 1:
                yield wait
                wrong = [name for (name, start, values), v in zip(bug.holes, self.values) if v not in WORKS[name]]
                if wrong:
                    self.tell("Look at %s." % LINES[wrong[0]], 6)

    def calm(self, key):
        """False when he hits all the keys at once. Nobody finds a bug like that, so the game waits until he lets go."""
        now = self.time
        if self.jammed:
            if now - self.last_at < 0.35:
                self.jammed = now + 1
            self.last_at = now
            return False
        if now - self.last_at > 0.8:
            self.rush = 0
        elif key != self.last and now - self.last_at < 0.4:
            self.rush += 1
        self.last = key
        self.last_at = now
        if self.rush < TOO_MANY:
            return True
        self.rush = 0
        self.jammed = now + 1
        self.sound("wrong")
        self.quiet()
        self.call("Too many keys at once.", "Let go, then press one and watch Thor.")
        return False

    def show_keys(self, *there):
        """The big keys on the desk, spread out so they fit in front of the computer."""
        for key in self.keys.values():
            key.alpha = key.label.alpha = 1 if key in there else 0
            key.clicks = key in there
        for i, key in enumerate(there):
            key.x = 520 + (i - (len(there) - 1) / 2) * (72 if len(there) > 2 else 76) - (8 if len(there) > 2 else 10)
            key.label.x = key.x + 16

    # ---- the bug that gets out of the computer

    def chase(self):
        """In the middle of the game a bug climbs out of the code, and Thor has to catch it."""
        touches = TOUCHES[self.level]
        self.show_keys()
        self.quiet()
        self.code.text = ""
        self.screen = screen = Screen(self, OPEN, world=self.world, speed=self.fits("speed"), jump=8)
        beetle = Actor("beetle-front", *COMPUTER, layer="air", shadow=False)
        beetle.pop(1.7)
        self.sound("pop")
        self.call("There's a bug in the computer!")
        screen.drives = True
        yield 1.5
        beetle.picture = "beetle-hop"
        beetle.flip = True
        self.sound("whoosh")
        yield beetle.toss(RIGHT - 50, FLOOR, 0.8, 70)
        beetle.remove()
        self.code.text = CHASE % touches
        screen.let_out(RIGHT - 50, touches)
        self.call("Run into the ladybug %d times." % touches)
        self.point(screen.beetle)
        self.run(self.show_him())
        yield self.until(lambda: screen.touched == touches)
        self.point()
        screen.drives = False
        self.call("You caught it!")
        self.react(BEETLES[self.level], 5)
        yield from self.reads()
        screen.clear()
        self.screen = None

    def touched_bug(self, beetle, times):
        last = times == TOUCHES[self.level]
        self.burst("stars", beetle, 10)
        self.sound("win" if last else "right")
        self.float("%d of %d" % (times, TOUCHES[self.level]), self.screen.thor, "good")
        self.freeze()
        self.shake(3)
        if not last:
            # the arrow goes away until he has read how many it was
            self.point()
            self.after(1.1, self.aim_at, beetle)

    def aim_at(self, beetle):
        if self.screen and self.screen.beetle is beetle and self.screen.drives:
            self.point(beetle)

    def show_him(self):
        """The key he needs next, over Thor's head. It goes away when he knows it, and comes back when he stands still."""
        screen = self.screen
        thor = screen.thor
        tip = KeyPlate(None, "", thor)
        ran = jumps = still = 0
        flying = False
        key = "right"
        while self.screen is screen and screen.drives:
            there = [screen.beetle] if screen.beetle else screen.loose
            if there:
                it = sorted(there, key=lambda one: abs(one.x - thor.x) + 2 * abs(one.z - thor.z))[0]
                far = it.x - thor.x
                if abs(far) > 24:
                    key = "right" if far > 0 else "left"
                up = not screen.beetle and (it.z > thor.z + 12 and abs(far) < 80 or screen.wall(thor.x + (8 if far > 0 else -8), far))
                runs = self.arrows[0] or screen.to
                still = 0 if runs or not screen.stands else still + 1 / 60
                ran += 1 / 60 if runs else 0
                jumps += 1 if flying and screen.stands else 0
                flying = not screen.stands
                if up and (jumps < 3 or still > 2.5):
                    tip.show("up", "Jump")
                elif not up and (ran < 1 or still > 2.5):
                    tip.show(key, "Run")
                else:
                    tip.show()
            yield
        tip.remove()

    def demo(self):
        """Behind the start sign he changes the code until the first bug is fixed. The words on the desk would stick out."""
        for key in self.keys.values():
            key.label.y = 400
        yield 1.8
        for i in range({1: 6, 2: 2}.get(self.level, 1)):
            yield self.tap("up")
            yield 0.4
        yield self.until(lambda: self.fixed, 6)
        yield 1.4

    # ---- the code

    def show(self):
        """Writes the program out, with a light behind the parts he can change."""
        marks = [("«%s»" if i == self.hole else "‹%s›") % v for i, v in enumerate(self.values)]
        self.code.text = self.bug.code % tuple(marks)
        values = self.bug.holes[self.hole][2]
        words = isinstance(values[0], str)
        step = 0 if words else values[1] - values[0]
        self.more.label.text = "Next" if words else "+%d" % step
        self.less.label.text = "Back" if words else "-%d" % step
        self.other.label.text = "Line"

    def tell_screen(self, i):
        self.screen.set(self.bug.holes[i][0], self.values[i])

    def put(self, value):
        if not self.changed:
            self.point()
            self.changed = True
            if self.said == self.bug.report:
                # that was about the old number, and it isn't true any more
                self.quiet()
            self.ask()
        self.no_error()
        self.values[self.hole] = value
        self.show()
        self.tell_screen(self.hole)
        self.sound("pick")

    def change(self, by):
        values = self.bug.holes[self.hole][2]
        i = values.index(self.values[self.hole]) + by
        if isinstance(values[0], str):
            i %= len(values)
        if 0 <= i < len(values):
            self.put(values[i])

    def pick(self, i):
        """Goes to another line he can change."""
        self.hole = i % len(self.values)
        self.show()
        if not self.picked:
            self.picked = True
            self.ask()
            self.point(self.more)
        self.sound("page")

    def line_at(self, y):
        """Which of the lines he can change is closest to where he clicked."""
        at = self.code.y + 6
        lines = []
        for line in self.bug.code.split("\n"):
            if "%s" in line:
                lines.append(abs(at - y))
            at += 11 if line.strip() else 5
        return lines.index(min(lines))

    def click(self, x, y, thing):
        self.skip = True
        if self.screen and self.screen.drives:
            self.screen.to = (x, y)
        if not self.bug:
            return
        if not self.calm(thing):
            return
        if thing is self.other:
            self.pick(self.hole + 1)
        elif thing in (self.more, self.less):
            self.change(1 if thing is self.more else -1)
            self.waited = 0
        elif x > 450 and y < 200:
            # on the computer he clicks the line he wants, and one more click changes it
            i = self.line_at(y)
            if i == self.hole:
                self.change(1)
            else:
                self.pick(i)
        else:
            self.more.pop()
            self.less.pop()

    def press(self, key):
        if key in ("space", "enter"):
            self.skip = True
        if self.screen and self.screen.drives:
            if key in ("up", "space"):
                self.screen.asked = 0
        elif not self.bug or not self.calm("number" if key in "0123456789" else key):
            return
        elif key in ("left", "right") and len(self.values) > 1:
            self.pick(self.hole + (1 if key == "right" else -1))
        elif key in MORE:
            self.change(1)
        elif key in LESS:
            self.change(-1)
        elif key in "0123456789":
            self.type(key)

    def type(self, key):
        """He can type a number too. Digits right after each other make one number."""
        self.typed = (self.typed if self.time - self.typed_at < 1 else "") + key
        self.typed_at = self.time
        if int(self.typed) in self.bug.holes[self.hole][2]:
            self.put(int(self.typed))

    # holding a key down keeps changing it, on the keyboard or on the desk
    def repeat(self, dt):
        one = len(self.values) == 1
        way = 0
        if self.on(self.more) or any(self.held(k) for k in (MORE if one else ("up", "space"))):
            way = 1
        elif self.on(self.less) or any(self.held(k) for k in (LESS if one else ("down",))):
            way = -1
        if not way or self.jammed:
            self.waited = 0
            return
        self.waited += dt
        if self.waited > 0.45:
            self.waited -= 0.09
            self.change(way)

    def on(self, key):
        return key.clicks and self.mouse_down and self.mouse and abs(self.mouse[0] - key.x) < 16 and -38 < self.mouse[1] - key.y < 4

    # ---- what happens on the screen

    def update(self, dt):
        if self.jammed and self.bug:
            if self.time < self.jammed:
                self.screen.back()
            else:
                self.jammed = 0
                self.ask()
        if self.screen:
            self.screen.step()
        if self.note.text and self.time > self.note_ends:
            self.note.text = ""
        if self.bug:
            self.repeat(dt)
        for name, key in self.keys.items():
            down = self.held(name) or self.on(key)
            if key is self.more and self.bug and not self.fixed and not self.changed:
                # it goes up and down by itself until he has tried it
                down = self.time * 2 % 1 < 0.4
            key.picture = name + ("-key-in" if down else "-key")

    def broke(self, text):
        """Something went wrong. The first time it goes wrong like that, somebody says what happened."""
        if self.bug and not self.changed:
            return self.tell(self.bug.report)
        if not self.bug or text in self.found:
            return
        self.found.append(text)
        self.tell(text)
        for one in self.club:
            self.after(random.random() * 0.3, one.hop, 10)

    def crash(self, text):
        self.error.text = text
        self.broke("You crashed the game.")
        self.after(2.4, self.no_error)

    def no_error(self):
        self.error.text = ""

    def tell(self, text, seconds=3.5):
        """Somebody next to Thor says it, but not the one right under him, or the words would cover him up."""
        self.quiet()
        self.said = text
        if self.bug and (self.low or len(text) > 34):
            # the ground is what this bug is about, or it's too much for a bubble
            self.note.text = text
            self.note_ends = self.time + seconds
            return
        x = self.screen.thor.x
        # the fourth one sits under the up key when there are three keys
        there = self.club[:3] if self.other.clicks else self.club[:4]
        # when it's about the ground, the one all the way left says it, far away from the water
        near = there[0] if self.low else sorted(there, key=lambda one: abs(abs(one.x - x) - 100))[0]
        near.say(text, seconds, big=True)

    def quiet(self):
        self.note.text = ""
        for one in self.club:
            one.hush()

    def react(self, words, seconds=1.4):
        """Everybody jumps, and one of them says something."""
        self.tell(words, seconds)
        for one in self.club:
            self.after(random.random() * 0.3, one.hop, 10)

    # ---- playing the finished game

    def fits(self, name):
        """One of his numbers, but not so small or so big that he can't play with it."""
        return clamp(abs(self.kept[name]), *FITS[name])

    def play_it(self):
        kept = {name: self.fits(name) for name in USUAL}
        self.show_keys()
        self.quiet()
        self.screen = screen = Screen(self, PLAY[self.level], world=self.world, tidy=True, **kept)
        self.code.text = """thor.speed = %d
thor.jump_power = %d
gravity = %d

for i in range(%d):
    duck = Actor("duck")
    duck.x = 136 + i * 16

if thor.near(duck):
    score += 1
    duck.remove()""" % (kept["speed"], kept["jump"], kept["gravity"], len(screen.line))
        for i in range(BUGS_THAT_FLY[self.level]):
            screen.send_bug(110 - 60 * i)
        self.show_ducks()
        self.sound("win")
        self.call("Now play your own game!", "Catch the white ducks.")
        screen.drives = True
        for i in range(3):
            self.new_duck()
        self.run(self.show_him())
        # the clock waits for his first duck
        yield self.until(lambda: self.got, 12)
        if screen.bugs:
            self.call("Catch the white ducks.", "Ladybugs take one away.")
        else:
            self.call("Catch the white ducks.")
        self.clock = SECONDS + 5 * self.lost_rounds
        yield self.until(lambda: self.clock < RAIN)
        self.call("It's raining ducks!")
        self.react("Ducks!")
        while True:
            x = random.randint(LEFT + 20, RIGHT - 20)
            while screen.narrow(x):
                x = random.randint(LEFT + 20, RIGHT - 20)
            screen.drop_duck(x)
            yield 0.75

    def new_duck(self):
        """Puts a duck on top of something, a good way from where he is. Every sixth one has a crown and counts as 3."""
        screen = self.screen
        tops = [(c, high + 1) for c, high in screen.blocks if (c, high + 1) not in screen.blocks and (c, high + 2) not in screen.blocks]
        spots = [(LEFT + c * TILE + 16, high * TILE) for c, high in tops if not screen.narrow(LEFT + c * TILE + 16)]
        there = [d.x for d in screen.loose]
        spots = [s for s in spots if abs(s[0] - screen.thor.x) > 70 and s[0] not in there]
        x, z = random.choice(spots)
        self.made += 1
        duck = screen.add("white-duck" if self.made % 6 else "king-duck", x, z)
        duck.flip = x > screen.thor.x
        duck.hop(12)
        screen.loose.append(duck)

    def got_duck(self, duck):
        before = self.got
        self.got += 3 if duck.picture == "king-duck" else 1
        self.most = max(self.most, self.got)
        # over his head, because the duck is right in front of his face
        self.float("+%d" % (self.got - before), self.screen.thor, "good")
        self.show_ducks()
        self.screen.loose.remove(duck)
        self.screen.all.remove(duck)
        duck.remove()
        if len(self.screen.loose) < 3:
            self.after(0.3, self.new_duck)
        for i, need in enumerate(DUCKS[self.level]):
            if before < need <= self.got:
                self.earn(i + 2)
                self.react("Nice!")

    def show_ducks(self):
        """How many ducks he has, out of how many he needs for the next star."""
        few, many = DUCKS[self.level]
        if self.most < few:
            self.goal(self.got, few)
        elif self.most < many:
            self.goal(self.got, many)
        else:
            self.goal(self.most, many)

    def lost_duck(self, thor):
        self.sound("wrong")
        self.shake(3)
        if self.got:
            self.got -= 1
            self.float("-1", thor, "bad")
            self.show_ducks()

    def time_up(self):
        n = len(self.found)
        lines = ["You got %s in your own game." % ("1 duck" if self.most == 1 else "%d ducks" % self.most)]
        if n:
            lines.append("You broke it %s before you fixed it." % ("one way" if n == 1 else "%d ways" % n))
        self.finish("It works!", *lines)
