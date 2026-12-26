"""Fix the game. The program on the right runs the little game on the left, and it has bugs in it."""
import random

from minigame import Actor, Code, Game, Key, Words, clamp, people, pictures

from bugs import BUGS, BUGS_THAT_FLY, PLAY
from screen import FLOOR, LEFT, RIGHT, TILE, Screen

CLUB = "boy-hoodie track-captain boy-sweater robotics-captain track-coach".split()
people(CLUB)
pictures("keys.png", 28, 36, "up-key up-key-in down-key down-key-in right-key right-key-in")

# the world the game is in each year. A bug can say it wants another one
WORLD = {1: "beach", 2: "jungle", 3: "harbor", 4: "snow"}
# for each year, how many ducks in his own game are a star, and how many are one more
DUCKS = {1: (10, 25), 2: (12, 30), 3: (12, 28), 4: (12, 30)}
# how many times he has to touch the bug that gets out of the computer
TOUCHES = {1: 3, 2: 4, 3: 5, 4: 5}
# how many seconds until somebody helps him with a bug
HINT = {1: 12, 2: 15, 3: 20, 4: 25}
# how long he plays the finished game, and when it starts to rain ducks
SECONDS = 30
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
# where the bug sits in the computer, and what the computer says while he chases it
COMPUTER = (520, 160)
CHASE = """bug = Actor("beetle")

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
    controls = [("↑ ↓", "change the code")]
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
        for i in range(len(bug.holes)):
            self.tell_screen(i)
        if len(bug.holes) > 1:
            self.show_keys(self.more, self.less, self.other)
        else:
            self.show_keys(self.more, self.less)
        self.show()
        self.call("Get Thor to the flag.")
        self.point(self.screen.flag if self.fixed else self.more)
        self.tell(bug.report, 4)
        help = self.run(self.help(bug))
        yield self.until(lambda: self.screen.won)
        self.cancel(help)
        self.point()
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
        self.skip = False
        yield self.until(lambda: self.skip, 4.5)
        self.screen.clear()
        self.screen = None

    def help(self, bug):
        """When he has been at it for a while, somebody says what to try."""
        while True:
            yield HINT[self.level]
            self.tell(bug.hint, 6)

    def show_keys(self, *there):
        """The big keys on the desk, spread out so they fit in front of the computer."""
        for key in self.keys.values():
            key.alpha = key.label.alpha = 1 if key in there else 0
            key.clicks = key in there
        for i, key in enumerate(there):
            key.x = 520 + (i - (len(there) - 1) / 2) * (66 if len(there) > 2 else 76) - 10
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
        self.call("Catch it!")
        self.point(screen.beetle)
        self.run(self.show_him("left", "right", "up"))
        yield self.until(lambda: screen.touched == touches)
        self.point()
        screen.drives = False
        self.call("You caught it!")
        self.react(BEETLES[self.level], 5)
        self.skip = False
        yield self.until(lambda: self.skip, 4.5)
        screen.clear()
        self.screen = None

    def touched_bug(self, beetle, times):
        last = times == TOUCHES[self.level]
        self.burst("stars", beetle, 10)
        self.sound("win" if last else "right")
        self.float("%d of %d" % (times, TOUCHES[self.level]), beetle, "good")
        self.freeze()
        self.shake(3)

    def show_him(self, *keys):
        """The keys he needs, next to Thor. Each one goes away when he has pressed it."""
        screen = self.screen
        thor = screen.thor
        there = {"left": (-42, 14), "right": (42, 14), "up": (0, 84)}
        caps = {name: Key(name, scale=1.6) for name in keys}
        late = self.time + 12
        while caps and self.screen is screen and screen.drives and self.time < late:
            for name in list(caps):
                x, z = there[name]
                caps[name].x = thor.x + x
                caps[name].y = FLOOR - thor.z - z
                if self.held(name) or screen.to:
                    caps.pop(name).remove()
            yield
        for cap in caps.values():
            cap.remove()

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
        if self.fixed and not self.changed:
            self.point(self.screen.flag)
        self.changed = True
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
        elif not self.bug:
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
        if not way:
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
        if self.screen:
            self.screen.step()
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
        if not self.bug or not self.changed or text in self.found:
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
        x = self.screen.thor.x
        near = sorted(self.club[:4], key=lambda one: abs(abs(one.x - x) - 100))[0]
        near.say(text, seconds, big=True)

    def quiet(self):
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
        self.call("Now play your own game!", "Get as many ducks as you can.")
        screen.drives = True
        for i in range(3):
            self.new_duck()
        self.run(self.show_him("left", "right", "up"))
        # the clock waits for his first duck
        yield self.until(lambda: self.got, 12)
        self.call()
        self.clock = SECONDS
        yield self.until(lambda: self.clock < RAIN)
        self.call("It's raining ducks!")
        self.react("Ducks!")
        while True:
            screen.drop_duck(random.randint(LEFT + 20, RIGHT - 20))
            yield 0.75

    def new_duck(self):
        """Puts a duck on top of something, a good way from where he is. Every sixth one has a crown and counts as 3."""
        screen = self.screen
        tops = [(c, high + 1) for c, high in screen.blocks if (c, high + 1) not in screen.blocks and (c, high + 2) not in screen.blocks]
        spots = [(LEFT + c * TILE + 16, high * TILE) for c, high in tops]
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
        self.float("+%d" % (self.got - before), duck, "good")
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
            self.goal(0, 0)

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
