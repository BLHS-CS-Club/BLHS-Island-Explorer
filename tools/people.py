"""Three people who play a game for the first time and really try: a slow one, a normal one and a good one.

They can't know the rules of a game by themselves. So every island has a file in tests/plays/ with the name of its
folder, like tests/plays/spanish.py, and in it is one function that says what would be right at this moment:

    def plays(me, game):
        for who in game.places:
            if who and who.bubble and me.thinks(who, 2):
                me.use(game.crates["apple"])

It runs many times a second. me is the person, who does it with his own eyes and hands: he sees it a little late, he's a
little off, and sometimes he gets it wrong. So plays() doesn't have to wait or miss anything, and all it can go by is what's
on the screen. tools/lazy.py plays the game with them and prints how it went.

    me.press("space", door)               presses a key. The second one is what it's for, so a new door is a new press
    me.press("left", note, into=0.4)      something he sees coming, and in 0.4 seconds it's right
    me.mash("space")                      presses a key over and over, as fast as he can
    me.hold("right")                      keeps a key down for as long as plays() asks for it
    me.hold("space", bar, into=0.1, till=0.8)    presses it in 0.1 seconds and lets go in 0.8
    me.go(x, y)                           walks there with the arrow keys
    me.use(thing)                         goes to a spot and uses it, with the keys or with the mouse. key="up" if it isn't Space
    me.click(thing)                       clicks on something, or on an (x, y)
    me.aim(x, y)                          moves the mouse there. The key "mouse" is its button, for hold()
    me.thinks(text, 2)                    True once he has looked at it for that long. A slow one takes longer
    me.knows("pan", 0.7)                  if he knows it already. Seven out of ten normal people do

me.name is "slow", "normal" or "good". It's a new person every round, so you can keep things in me, like me.last = who.
"""
import math
import random

# how many seconds until he has seen something, how many he's too early or too late at the most, every how many presses
# one is wrong, how often he can press in a second, how long he thinks next to a normal person, and how many pixels off he clicks
KINDS = {
    "beginner": (0.75, 0.35, 3, 3, 2, 12),
    "slow": (0.5, 0.2, 5, 4, 1.6, 7),
    "normal": (0.35, 0.12, 10, 5, 1, 4),
    "good": (0.25, 0.06, 30, 6, 0.65, 3),
}
# the screen and the keyboard are this many seconds late, and the game doesn't know it
LATE = 0.075
KEYS = ("space", "enter", "left", "right", "up", "down")
# at the least so many stars, in so many of ten rounds
GETS = {"slow": (1, 8), "normal": (2, 8), "good": (3, 6)}


class Want:
    """One thing he wants to do, and what's going to be off about it."""

    def __init__(self, me):
        self.seen = me.now
        self.off = random.uniform(-me.off, me.off)
        self.wrong = random.choice(("nothing", "other", "off")) if random.random() < 1 / me.wrong else None
        if self.wrong == "off":
            self.off = random.choice((-0.3, 0.3))
        self.far = self.next = self.began = self.ended = None


class Person:
    """Somebody who tries. The four who don't are in tools/lazy.py, and both get played the same way."""
    ways = 10
    tick = 2
    name = "normal"
    kind = None

    def __init__(self, n, plays):
        self.sees, self.off, self.wrong, self.fast, self.slow, self.shaky = KINDS[self.kind or self.name]
        self.plays = plays
        # every other one plays with the mouse
        self.clicks = n % 2 == 1
        self.now = 0
        self.down = {}
        self.mouse = None
        self.hand = (320, 160)
        self.waited = 0
        self._idle = 0
        self._ready = 0
        self._wants = {}
        self._asked = {}
        self._since = {}
        self._known = {}
        self._kept = {}
        self._going = self._moved = self._stood = None
        self._still = [0, 0]

    def how(self):
        return "with the mouse" if self.clicks else "with the keys"

    def do(self, game, now):
        """Everything he does in this moment, as the events the game gets."""
        gone = now - self.now
        self.game, self.now, self.events, self._busy = game, now, [], False
        self.plays(self, game)
        # what isn't right any more he still does until he sees that
        for key, asked in list(self._asked.items()):
            if now - asked > self.sees:
                del self._asked[key], self._wants[key]
        self._idle = 0 if self._busy or now < 1 else self._idle + gone
        self.waited = max(self.waited, self._idle)
        pressing = self.down.get("mouse", 0) > now or any(e[0] == "click" for e in self.events)
        if self.mouse or pressing:
            self.mouse = self.hand + (pressing,)
        return self.events

    # ---- what plays() can ask for

    def press(self, key, what=None, into=None):
        """Presses a key once. When it's still asked for after that, he sees that it didn't work and does it again."""
        it = self._want("press", key, what)
        if self._due(it, into):
            self._done("press", key, what)
            self._tap(key, it.wrong)

    def mash(self, key, what=None):
        """Presses a key over and over."""
        it = self._want("mash", key, what)
        if self.now >= max(it.next or it.seen + self.sees, self._ready):
            it.next = self.now + random.uniform(1, 1.3) / self.fast
            self._tap(key)

    def hold(self, key, what=None, into=None, till=None):
        """Keeps a key down. Without till he lets go once he sees that nobody asks for it any more."""
        it = self._want("hold", key, what)
        if it.ended is not None:
            if self.now - it.ended < self.sees:
                return False
            # he sees that it wasn't enough, and presses it again
            self._done("hold", key, what)
            it = self._want("hold", key, what)
            it.seen -= self.sees
        if it.began is None:
            if not self._due(it, into):
                return False
            it.began = self.now
            it.off = random.uniform(-self.off, self.off)
            if self.down.get(key, 0) <= self.now:
                self.events.append(["click"] + self._under(*self.hand) if key == "mouse" else ["press", key])
        if till is not None and till <= -it.off - LATE:
            it.ended = self.now
            self.down.pop(key, None)
            return False
        self.down[key] = self.now + self.sees
        return True

    def go(self, x, y=None, near=14):
        """Walks there with the arrow keys, round the walls if there are some. True once he's there."""
        him = self.game.me
        if self.game.walls:
            if not self._going or self.now - self._going[0] > 0.3 or self._going[1] != (x, y):
                way = self.game._way(him.x, him.y, x, him.y if y is None else y, him.wide / 2)
                self._going = self.now, (x, y), way[0] if way else (x, y)
            x, y = self._going[2]
        there = True
        was, self._stood = self._stood, (him.x, him.y)
        for i, (ways, far) in enumerate(((("left", "right"), x - him.x), (("up", "down"), 0 if y is None else y - him.y))):
            # a wall stops him, and then he lets go too. in the browser a key only arrives a moment later, so one picture without a step isn't a wall yet
            self._still[i] = self._still[i] + 1 if was is not None and was[i] == self._stood[i] else 0
            stopped = self._still[i] > 5
            # he goes on the way he goes, and lets go when he thinks he's there
            held = next((w for w in ways if self.down.get(w, 0) > self.now and ("hold", w, "go") in self._wants), None)
            if held or abs(far) > near:
                there = False
                key = held or ways[far > 0]
                self.hold(key, "go", till=-9 if held and stopped else (far if key == ways[1] else -far) / him.speed)
        return there

    def use(self, spot, key="space"):
        """Goes to something and uses it. Some do that with the arrow keys and Space, and some click on it."""
        game = self.game
        if self.clicks or key == "space" and not spot.space:
            self._busy = True
            if spot not in game._queue:
                self.click(spot)
            return
        x, y = spot.x + spot.stand[0], spot.y + spot.stand[1]
        there = self.go(x, y)
        stands = not any(self.down.get(key, 0) > self.now for key in ("left", "right", "up", "down"))
        far = math.sqrt((x - game.me.x) ** 2 + (y - game.me.y) ** 2) / game.me.speed
        self.press(key, spot, into=None if there or stands and (game.at is spot or far * game.me.speed < spot.reach) else far)

    def click(self, thing, what=None, into=None):
        """Clicks on something, or on an (x, y). It takes a moment to get the mouse there, and less if a click next to it counts too."""
        it = self._want("click", thing, what)
        x, y = self._middle(thing)
        if it.far is None:
            room = getattr(thing, "clicks", True)
            wide = 30 if room in (True, False) else 22 + 2 * room[0]
            far = math.sqrt((x - self.hand[0]) ** 2 + (y - self.hand[1]) ** 2)
            it.far = self.slow * (0.2 + 0.12 * math.log2(1 + far / wide)) if far > wide / 2 else 0
            it.seen += it.far
        if not self._due(it, into):
            return
        self._done("click", thing, what)
        if it.wrong == "other":
            others = [a for a in self.game._all if a.clicks and a is not thing and a.on is None and a.alpha > 0.2]
            if others:
                x, y = self._middle(min(others, key=lambda a: (a.x - x) ** 2 + (a.y - y) ** 2))
        elif it.wrong == "nothing":
            x += random.choice((-45, 45))
        self.hand = x + random.gauss(0, self.shaky), y + random.gauss(0, self.shaky)
        self._ready = self.now + 1 / self.fast
        self.events.append(["click"] + self._under(*self.hand))

    def aim(self, x, y):
        """Moves the mouse there. When the place jumps he sees that a little later, and what slides along he follows."""
        self._busy = True
        if self._moved is None or abs(x - self._moved[0]) + abs(y - self._moved[1]) > 24:
            self._from = self.now
            self._miss = random.gauss(0, self.shaky), random.gauss(0, self.shaky)
        self._moved = x, y
        if self.now - self._from > self.sees:
            k = min(1, self.tick / 60 / (0.09 * self.slow))
            self.hand = tuple(a + (b + c - a) * k for a, b, c in zip(self.hand, (x, y), self._miss))
        self.mouse = self.hand + (False,)

    def thinks(self, what, seconds=0):
        """True once he has looked at it, or read it, for that many seconds. That's for a normal person."""
        if self.now - self._since.setdefault(self._name(what), self.now) >= seconds * self.slow:
            return True
        self._busy = True
        return False

    def knows(self, what, odds=0.7):
        """If he knows something the game doesn't show, like a word. odds is how many normal people do."""
        what = self._name(what)
        if what not in self._known:
            self._known[what] = random.random() < {"slow": odds * 0.7, "normal": odds, "good": 1 - (1 - odds) * 0.4}[self.name]
        return self._known[what]

    def learns(self, what):
        """He knows it from now on."""
        self._known[self._name(what)] = True

    # ---- his eyes and hands

    def _name(self, what):
        try:
            hash(what)
            if isinstance(what, (str, int, float, tuple, frozenset, type(None))):
                return what
        except TypeError:
            pass
        # it's kept, so nothing new can have the same id
        self._kept[id(what)] = what
        return id(what)

    def _want(self, kind, thing, what):
        self._busy = True
        key = kind, self._name(thing), self._name(what)
        self._asked[key] = self.now
        if key not in self._wants:
            self._wants[key] = Want(self)
        return self._wants[key]

    def _done(self, kind, thing, what):
        key = kind, self._name(thing), self._name(what)
        self._asked.pop(key, None)
        self._wants.pop(key, None)

    def _due(self, it, into):
        """If it's time. What he sees coming he does on time, a little early or a little late, and anything else after he has seen it."""
        if self.now < self._ready or self.now < it.seen + self.sees + (0 if into is not None else abs(it.off) if it.wrong else it.off):
            return False
        return into is None or into <= -it.off - LATE + self.tick / 120

    def _tap(self, key, wrong=None):
        self._ready = self.now + 1 / self.fast
        if wrong == "nothing":
            return
        if wrong == "other":
            key = random.choice([k for k in self._keys() if k != key] or [key])
        self.down[key] = max(self.down.get(key, 0), self.now + 0.08)
        self.events.append(["press", key])

    def _keys(self):
        """The keys this game has, from the list on its start sign."""
        words = " ".join(c[0] for c in self.game.controls).replace("arrows", "left right up down").split()
        return [w for w in words if w in KEYS or len(w) == 1]

    def _middle(self, thing):
        from tools import lazy
        if not hasattr(thing, "picture"):
            return thing
        return thing.x + (self.game.camera if thing.layer == "screen" else 0), thing.y - thing.z - lazy.size(thing)[1] * 0.4

    def _under(self, x, y):
        from tools import lazy
        return [x, y, [a._id for a in lazy.under(self.game, x, y)]]


class Slow(Person):
    name = "slow"


class Normal(Person):
    name = "normal"


class Good(Person):
    name = "good"


class Beginner(Person):
    """Somebody who hardly ever plays games. He knows little that isn't on the screen, and he forgets half of what he's told.

    He's a slow one for plays(), so no island has to know him. tools/lazy.py doesn't play with him, so he isn't in PEOPLE.
    """
    name = "slow"
    kind = "beginner"

    def __init__(self, n, plays):
        Person.__init__(self, n, plays)
        self._minds = {}

    def knows(self, what, odds=0.7):
        return Person.knows(self, what, odds * 0.4 / 0.7)

    def learns(self, what):
        if self._minds.setdefault(self._name(what), random.random() < 0.5):
            Person.learns(self, what)


PEOPLE = {"slow": Slow, "normal": Normal, "good": Good}
