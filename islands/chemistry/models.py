"""Chemistry. Models of molecules turn on strings, and Thor throws the atoms onto them that are still missing."""
import math
import random

from minigame import Actor, Words, clamp, people, shuffled

from flex import AISLE, LEFT, LINE, RIGHT, Flex
from molecules import ATOMS, MODELS, SUGAR, TAKEN, Model

HEAD, UP = 226, 640                                    # where an atom leaves his head, and how fast it flies
people("boy-backpack girl-curls boy-teal-hat girl-headscarf boy-red-hair girl-blue-rain-jacket boy-green-hoodie girl-braids boy-sweater")
STUDENTS = ["boy-backpack", "girl-curls", "boy-teal-hat", "girl-headscarf", "boy-red-hair", "girl-blue-rain-jacket", "boy-green-hoodie", "girl-braids"]
SAYS = ["Hey.", "What is this?", "Is this mine now?", "Ow."]


class Models(Flex):
    title = "The Broken Models"
    how = "All the models of molecules are broken. Throw the atom you're holding onto a yellow stick, and finish as many molecules as you can."
    controls = [("left right", "run"), ("space", "throw"), ("click", "does both")]
    goals = (800, 1600, 2900)
    school = "Chemistry is a whole year with labs, and it comes after Biology."

    def start(self):
        self.furnish()
        self.jars = self.shelves("jar", alpha=0.6, full=False)
        for jar, model in zip(self.jars, MODELS):
            Words(model[0], jar.x, jar.y + 12)
        for thing, x in (("burner", 146), ("rack", 245), ("flask", 395), ("burner", 494)):
            Actor(thing, x, 263, z=36, shadow=False)
        self.peroxide = Actor("peroxide", 320, 263, z=36, shadow=False)
        self.flames = [Actor("flame", x, 264, z=70, shadow=False, alpha=0) for x in (146, 494)]
        self.models, self.flying, self.walkers, self.foam, self.todo = [], [], [], [], list(range(1, SUGAR))
        self.made, self.hot, self.clumsy, self.throwing, self.ran, self.others = 0, 1, 0, False, False, []

    def play(self):
        """The clock starts with the first water. Something happens in the hallway every twenty seconds, and the last model is the biggest."""
        self.hang(0, 320)
        self.call("Throw the atom onto a yellow stick!", "Stand under one and press Space, or just click on it.")
        self.point(self.models[0].free()[0])
        yield self.until(lambda: self.made)
        self.point()
        self.clock = 88
        self.tell("Now look at the letters!", "CO₂ needs an O, and CH₄ needs an H.", 5)
        yield self.until(lambda: self.clock < 70)
        yield from self.passing(12)
        yield from self.late()
        yield self.until(lambda: self.clock < 34)
        self.tell("The burners are on!", "Everything moves faster when it's hot.")
        self.sound("breaker")
        self.heat(1.9)
        yield self.until(lambda: self.clock < 18)
        self.heat(1)
        self.clear()
        self.banner("The last one is sugar!", "It needs twelve hydrogens, the atoms with the H.")
        self.hang(SUGAR, random.choice((210, 430)))
        yield self.until(lambda: not self.models)
        yield 1.2
        self.time_up()

    # ---- what happens in the hallway

    def passing(self, seconds):
        """The bell rings, and everybody comes through here on the way to the next class."""
        self.sound("school_bell")
        self.tell("The bell rang!", "Everybody walks through here now. Throw when nobody's in the way.", 4)
        self.others, end = shuffled(STUDENTS), self.time + seconds
        while self.time < end:
            if self.others:
                self.walk(self.others.pop(0), random.choice([-1, 1]), random.uniform(110, 150))
            yield random.uniform(0.8, 1.2)

    def walk(self, who, way, speed):
        one = Actor(who, 320 - way * 350, AISLE, goes=way * speed)
        one.glide(320 + way * 350, AISLE, 700 / speed)
        self.walkers.append(one)
        self.after(700 / speed, self.gone, one)
        return one

    def gone(self, one):
        self.walkers = [w for w in self.walkers if w is not one]
        self.others.append(one.picture)
        for a in one.carrying:
            a.remove()
        one.remove()

    def late(self):
        """The last one is late, runs into the table and knocks over the peroxide. Then Thor can't see his own feet for a while."""
        yield 1
        one = self.walk("boy-sweater", 1, 330)
        one.say("I'm so late.", 2)
        yield 1
        self.shake(5)
        self.sound("bottle")
        self.burst("drops", self.peroxide, 14)
        self.peroxide.angle = 80
        self.peroxide.glide(336, 263, 0.2)
        self.tell("He knocked over the peroxide!", "It foams when it turns into water and oxygen.")
        self.foam = [Actor("puff-big", 37 * i - 14 + random.randint(-6, 6), 380, z=24 * row - 4, scale=random.uniform(2.1, 2.4), shadow=False, tint="#e4f7ff")
                     for row in (1, 0) for i in range(19)]
        for puff in self.foam:
            puff.glide(puff.x, 300 - puff.z / 100, random.uniform(0.7, 1.4))
        yield 9
        self.peroxide.remove()
        for puff in self.foam:
            puff.glide(puff.x, 390, 1.2)
            self.after(1.2, puff.remove)

    def heat(self, much):
        self.hot = much
        for f in self.flames:
            f.alpha = 1 if much > 1 else 0

    # ---- the models

    def clear(self):
        for one in [one for m in self.models for one in m.extra + m.parts]:
            one.remove()
        self.models = []

    def hang(self, n, x):
        self.models.append(Model(n, x, (55 if n == SUGAR else min(50 + 4 * self.made, 90)) * random.choice([-1, 1])))
        self.hand_out()

    def another(self, x):
        if self.clock and self.clock > 18:
            self.todo = self.todo or shuffled(range(SUGAR))
            self.hang(self.todo.pop(0), x)

    def hand_out(self):
        """Gives him an atom that goes somewhere, when the one he has doesn't."""
        kinds, held = [p.kind for m in self.models for p in m.free()], self.thor.carrying
        if kinds and not (held and held[0].kind in kinds):
            for a in self.thor.drop():
                a.name.remove()
                a.remove()
            kind, size = random.choice(kinds), 0.6 if self.models[0].n == SUGAR else 1
            picture, r = ATOMS[kind]
            self.thor.lift(Actor(picture, shadow=False, scale=r * size / 17, kind=kind, r=r * size, name=Words(kind)))

    def throw(self, far=42):
        for a in self.thor.drop():
            a.x, a.y, a.z, a.far = self.thor.x, HEAD, 0, far
            self.flying.append(a)
            self.sound("whoosh")

    def lose(self, a, p=None, why=None):
        """An atom falls down, and when it hit something, that's a bonk. It takes a moment until he has the next one."""
        self.flying = [b for b in self.flying if b is not a]
        a.name.remove()
        a.toss(a.x + random.choice([-90, 90]), 330, 0.6, 50)
        self.after(0.6, a.remove)
        self.missed(p, why)

    def missed(self, p=None, why=None):
        """The first one costs little, and more and more of them cost a lot, so nobody wins by throwing all the time."""
        self.clumsy = min(5, self.clumsy + 1)
        self.score = max(0, self.score - 10 * (self.clumsy if p else 1))
        self.streak = 0
        if p:
            self.bad(p, why)
        self.after(0.5, self.hand_out)

    def fly(self, a):
        """One step of the way up. A free stick pulls it a little. It holds on to that, knocks against something, or flies out over the top."""
        a.y -= UP * self.dt
        pulls = [p.u - a.x for m in self.models for p in m.free() if p.kind == a.kind and p.v < a.y and abs(p.u - a.x) < a.far]
        if pulls:
            a.x += clamp(min(pulls, key=abs), -5 * a.far * self.dt, 5 * a.far * self.dt)
        a.name.x, a.name.y = a.x, a.y - a.r + 6
        for w in self.walkers:
            if abs(w.x - a.x) < 20 and 196 < a.y and not w.carrying:
                return self.stuck(a, w)
        for m in self.models:
            for far, i in sorted((math.sqrt((p.u - a.x) ** 2 + (p.v - a.y + a.r) ** 2), i) for i, p in enumerate(m.parts) if p.r):
                p = m.parts[i]
                if far < 20 and not p.here and p.stem.here:
                    fits = [p] if p.kind == a.kind else [q for q in m.free() if q.stem is p.stem and q.kind == a.kind]
                    if not fits:
                        return self.lose(a, p.stem, "That one needs %s" % p.kind if a.kind in m.formula else "%s has no %s" % (m.formula, a.kind))
                    p.way, fits[0].way = fits[0].way, p.way
                    return self.hold_on(a, m, fits[0])
                if p.here and far < p.r + a.r - a.far / 4:
                    m.speed = -m.speed
                    return self.lose(a, p, "Bonk!")
        if a.y < -10:
            self.lose(a)

    def stuck(self, a, w):
        """It lands on somebody's head, and they take it with them."""
        self.flying = [b for b in self.flying if b is not a]
        a.name.remove()
        w.lift(a)
        w.say(random.choice(SAYS), 1.6)
        self.missed(w)

    def hold_on(self, a, m, p):
        self.flying.remove(a)
        a.name.remove()
        a.remove()
        p.here, p.alpha, p.name.text = True, 1, "" if m.n == SUGAR else p.kind
        for one in p.sticks:
            one.color = TAKEN
        p.pop(1.4)
        self.good(p, 10)
        if self.streak > 3:
            self.clumsy = 0
        if not m.free():
            self.done(m)
        self.hand_out()

    def done(self, m):
        """All of it is there, so it flies into its jar and the next one comes."""
        self.made += 1
        self.models.remove(m)
        jar = self.jars[m.n]
        self.burst(m.bits, (m.x, 92), 14)
        self.sound(m.noise)
        for one in m.extra:
            one.remove()
        for one in m.parts:
            one.layer, one.scale = "air", 0.3
            one.glide(jar.x, jar.y - 8, 0.5)
            self.after(0.5, one.remove)
        self.good((m.x, 60), 10 * min(9, len(m.parts)), m.name + "!")
        if not jar.full and self.clock != 88:
            self.tell(m.name, m.about)
        self.after(0.5, self.fill, jar, m.color)
        for x in (220, 420) if self.made == 1 else (m.x,):
            self.after(0.7, self.another, x)

    def fill(self, jar, color):
        jar.picture, jar.tint, jar.alpha, jar.full = "full_jar", color, 1, True
        jar.pop(1.4)
        self.sound("cork_pop")

    # ---- Thor

    def update(self, dt):
        self.ran = self.ran or self.arrows[0] != 0
        if self.steer(dt) and self.throwing:
            self.throwing = False
            self.throw()
        for a in self.thor.carrying:
            a.name.x, a.name.y = self.thor.x, LINE - 60 - a.r
        if self.clock:
            self.top_line("Put every atom on a yellow stick!", "%d molecules are done" % self.made if self.made > 1 else "1 molecule is done")
        for m in self.models:
            m.turn += m.speed * self.hot * dt
            m.place()
        for a in list(self.flying):
            self.fly(a)

    def press(self, key):
        # nobody stops as exactly with the arrow keys as with the mouse, so a stick pulls from further away for whoever ran there
        if key in ("space", "up"):
            self.throw(66 if self.ran else 42)
            self.ran = False

    def click(self, x, y, thing):
        self.thor.go, self.throwing = clamp(x, LEFT, RIGHT), True

    def ending(self):
        """The full jars jump one after the other."""
        for jar in [j for j in self.jars if j.full]:
            jar.hop(14)
            self.sound("cork_pop")
            yield 0.15
        self.finish("You made %d molecules!" % self.made)

    def demo(self):
        for i in range(14):
            yield 0.4
            low = [p for m in self.models for p in m.free() if p.v > 110]
            if low and self.thor.carrying:
                yield self.tap((low[0].u, 150))
