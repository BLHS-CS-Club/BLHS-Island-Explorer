"""Chemistry. Models of molecules turn on strings, and Thor throws the atoms onto them that are still missing."""
import math
import random

from minigame import Actor, KeyPlate, Words, clamp, people, shuffled

from flex import AISLE, LEFT, LINE, RIGHT, Flex
from molecules import ATOMS, DIM, FREE, MODELS, SUGAR, TAKEN, Model

HEAD, UP = 226, 640                                    # where an atom leaves his head, and how fast it flies
people("boy-backpack girl-curls boy-teal-hat girl-headscarf boy-red-hair girl-blue-rain-jacket boy-green-hoodie girl-braids boy-sweater")
STUDENTS = ["boy-backpack", "girl-curls", "boy-teal-hat", "girl-headscarf", "boy-red-hair", "girl-blue-rain-jacket", "boy-green-hoodie", "girl-braids"]
SAYS = ["Hey.", "What is this?", "Is this mine now?", "Ow."]


class Models(Flex):
    title = "The Broken Models"
    how = "The models of the molecules lost their atoms. Wait until a yellow stick points down at you, then throw your atom onto it. A finished molecule gives the most points."
    controls = [("left right", "run"), ("space", "throw"), ("click", "where he should throw, he runs there himself")]
    arrows_by = "click"
    goals = (800, 2500, 5000)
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
        self.atom, self.needs, self.news, self.last, self.looked, self.lands = None, "H", None, 0, 0, None
        self.with_mouse = False
        self.tip = KeyPlate("space", "Throw", self.thor, 88, 35, now=False)

    def play(self):
        """The clock starts with the first water. Something happens in the hallway every twenty seconds, and the last model is the biggest."""
        self.hang(0, 320)
        self.call("Throw when a yellow stick is down!")
        yield self.until(lambda: self.made)
        self.clock = 88 + 6 * min(2, self.lost_rounds)
        yield self.until(lambda: self.clock < 70)
        yield from self.passing(12)
        yield from self.late()
        yield self.until(lambda: self.clock < 34)
        self.news = "The burners are on! It turns faster."
        self.sound("breaker")
        self.heat(1.6 - 0.15 * self.lost_rounds)
        yield self.until(lambda: self.clock < 19.5)
        self.heat(1)
        self.clear()
        # the big words have the window for themselves, and then the sugar comes
        self.banner("The last one is sugar!", "It needs twelve hydrogens, the atoms with the H.", 1.5)
        yield self.until(lambda: self.clock < 18)
        self.news = "Throw H onto all the sticks!"
        self.hang(SUGAR, random.choice((190, 450)))
        yield self.until(lambda: not self.models)
        yield 1.2
        self.time_up()

    # ---- what happens in the hallway

    def passing(self, seconds):
        """The bell rings, and everybody comes through here on the way to the next class."""
        self.sound("school_bell")
        self.news = "The bell rang! Wait for a gap."
        self.others, end = shuffled(STUDENTS), self.time + seconds
        while self.time < end:
            if self.others:
                self.walk(self.others.pop(0), random.choice([-1, 1]), random.uniform(110, 150))
            yield random.uniform(1, 1.5) + 0.5 * self.lost_rounds
        self.news = None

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
        self.peroxide.glide(336, 270, 0.2)
        self.news = "Peroxide foams! Just keep throwing."
        self.foam = [Actor("puff-big", 37 * i - 14 + random.randint(-6, 6), 380, z=24 * row - 4, scale=random.uniform(2.1, 2.4), shadow=False, tint="#e4f7ff")
                     for row in (1, 0) for i in range(19)]
        for puff in self.foam:
            puff.glide(puff.x, 300 - puff.z / 100, random.uniform(0.7, 1.4))
        yield 9
        self.news = None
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
        # with nothing to hit he has nothing to throw either, so it can't cost him anything
        for a in self.flying + [self.atom] * bool(self.atom):
            a.name.remove()
            a.remove()
        self.models, self.flying, self.atom, self.lands = [], [], None, None

    def hang(self, n, x):
        self.models.append(Model(n, x, (55 if n == SUGAR else min(50 + 4 * self.made, 90)) * random.choice([-1, 1])))
        self.hand_out()
        self.models[-1].fast = self.pace(self.models[-1])

    def another(self, x):
        if self.clock and self.clock > 19.5:
            self.todo = self.todo or shuffled(range(SUGAR))
            self.hang(self.todo.pop(0), x)

    def hand_out(self):
        """Gives him an atom that goes somewhere, when the one he has doesn't. The sticks it fits on are yellow, and all the others are dark."""
        kinds = [p.kind for m in self.models for p in m.free()]
        if kinds and not (self.atom and self.atom.kind in kinds):
            if self.atom:
                self.atom.name.remove()
                self.atom.remove()
            self.needs, size = random.choice(kinds), 0.6 if self.models[0].n == SUGAR else 1
            picture, r = ATOMS[self.needs]
            self.atom = Actor(picture, self.thor.x, HEAD, shadow=False, layer="air", scale=r * size / 17, kind=self.needs, r=r * size)
            self.atom.name = Words(self.needs, layer="air")
            self.atom.pop(1.3)
        self.glow()

    def glow(self):
        """Colors every stick again. The one his atom would get to right now is thicker."""
        for m in self.models:
            for p in m.parts:
                for one in p.sticks:
                    one.color = TAKEN if p.here else DIM if p.kind != self.needs or not p.stem.here else FREE
                    one.wide = 9 if p is self.lands and not p.here else 5

    def throw(self, far=42):
        a, self.last = self.atom, self.time
        if a:
            self.atom, a.x, a.y, a.far = None, self.thor.x, HEAD, far + 8 * self.lost_rounds
            self.flying.append(a)
            self.sound("whoosh")

    def pace(self, m, more=0):
        """A model takes its time while a stick he can use points down, and hurries to the next one. The more he has made, the less it waits."""
        slow = max(0.25, min(1, 0.4 + 0.06 * self.made) - 0.08 * self.lost_rounds)
        if any(abs((p.to + more) % 360 - 90) < 38 for p in m.free() if p.kind == self.needs):
            return slow
        return 1 + 0.8 * (1 - slow)

    def lands_on(self, later):
        """The stick his atom would get to if he threw it in that many seconds, or None. It flies the same way as in fly()."""
        r, far = self.atom.r, 48 + 8 * self.lost_rounds
        if any(abs(w.x + w.goes * later - self.thor.x) < 32 for w in self.walkers):
            return None
        for m in self.models:
            turn = math.radians(m.speed * self.hot * m.fast * (later + 0.1))
            c, s, near, x, y = math.cos(turn), math.sin(turn), [], self.thor.x, HEAD
            for p in m.parts:
                if p.r and (p.here or p.stem.here):
                    u, v = m.x + (p.u - m.x) * c - (p.v - m.y) * s, m.y + (p.u - m.x) * s + (p.v - m.y) * c
                    if abs(u - x) < far + 30 and v > m.y - 30:
                        near.append((u, v, p))
            while near and y > m.y:
                y -= UP / 60
                pulls = [u - x for u, v, p in near if not p.here and p.kind == self.needs and m.y - 10 < v < y and abs(u - x) < far]
                if pulls:
                    x += clamp(min(pulls, key=abs), -far / 12, far / 12)
                hit = [((u - x) ** 2 + (v - y + r) ** 2, i) for i, (u, v, p) in enumerate(near)]
                for d, i in sorted(hit):
                    u, v, p = near[i]
                    if not p.here and d < 400:
                        return p if p.kind == self.needs and v > m.y + 10 else None
                    if p.here and d < (p.r + r - far / 4) ** 2:
                        return None
        return None

    def hint(self):
        """The key next to him is bright when a throw works, and still works for whoever takes a moment to press it. Whoever does well doesn't need it."""
        self.looked = self.time + 0.1
        was, self.lands = self.lands, None
        for m in self.models:
            m.fast = self.pace(m)
        if self.atom:
            soon = self.lands_on(0.7)
            self.lands = soon if soon and self.lands_on(0) and self.lands_on(0.35) else None
        if was is not self.lands:
            self.glow()
        if not self.atom or self.made > 4 and self.streak > 5 and not self.lost_rounds and self.time < self.last + 3:
            return self.tip.show()
        go = [m.x - self.thor.x for m in self.models if any(p.kind == self.needs for p in m.free())]
        far = min(go, key=abs) if go else 0
        if abs(far) > 48:
            self.tip.aside = 76 if far > 0 else -76, 35
            self.tip.show("right" if far > 0 else "left", "Run")
        else:
            # a bit further away than the other one, so it stays beside him when it jumps
            self.tip.aside = 88, 35
            self.tip.show("click" if self.with_mouse else "space", "Throw", now=bool(self.lands))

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
        pulls = [p.u - a.x for m in self.models for p in m.free() if p.kind == a.kind and m.y - 10 < p.v < a.y and abs(p.u - a.x) < a.far]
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
        self.lands = None
        p.here, p.alpha, p.name.text = True, 1, "" if m.n == SUGAR else p.kind
        p.pop(1.4)
        self.good(p, 20)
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
        self.burst(m.bits, (m.x, m.y), 14)
        self.sound(m.noise)
        for one in m.extra:
            one.remove()
        for one in m.parts:
            one.layer, one.scale = "air", 0.3
            one.glide(jar.x, jar.y - 8, 0.5)
            self.after(0.5, one.remove)
        won = self.good(None, 10 * min(9, len(m.parts)))
        if not jar.full:
            self.tell(m.name, m.about)
        self.after(0.5, self.fill, jar, m.color, won)
        for x in (220, 420) if self.made == 1 else (m.x,):
            self.after(0.7, self.another, x)

    def fill(self, jar, color, won):
        jar.picture, jar.tint, jar.alpha, jar.full = "full_jar", color, 1, True
        jar.pop(1.4)
        # the name stands at the top, so here he sees what the molecule was worth
        self.float("+%d" % won, jar, "good")
        self.sound("cork_pop")

    # ---- Thor

    def update(self, dt):
        self.ran = self.ran or self.arrows[0] != 0
        if self.steer(dt) and self.throwing:
            self.throwing = False
            self.throw()
        if self.atom:
            self.atom.x, self.atom.y = self.thor.x, HEAD
            self.atom.name.x, self.atom.name.y = self.atom.x, HEAD - self.atom.r + 6
        if self.clock:
            self.top_line(self.news or "Throw the %s onto a yellow stick!" % self.needs)
        for m in self.models:
            m.turn += m.speed * self.hot * m.fast * dt
            m.place()
        for a in list(self.flying):
            self.fly(a)
        if self.time >= self.looked:
            self.hint()

    def press(self, key):
        # nobody stops as exactly with the arrow keys as with the mouse, so a stick pulls from further away for whoever ran there
        self.with_mouse = False
        if key in ("space", "up"):
            self.throw(66 if self.ran else 48)
            self.ran = False

    def click(self, x, y, thing):
        self.with_mouse = True
        self.thor.go, self.throwing = clamp(x, LEFT, RIGHT), True

    def ending(self):
        """The full jars jump one after the other."""
        # there's nothing to throw any more, so no key either
        self.looked = self.time + 99
        self.tip.show()
        for jar in [j for j in self.jars if j.full]:
            jar.hop(14)
            self.sound("cork_pop")
            yield 0.15
        self.finish("You made %d molecule%s!" % (self.made, "" if self.made == 1 else "s"))

    def demo(self):
        for i in range(14):
            yield 0.4
            low = [p for m in self.models for p in m.free() if p.v > m.y + 38]
            if low and self.atom:
                yield self.tap((low[0].u, 150))
