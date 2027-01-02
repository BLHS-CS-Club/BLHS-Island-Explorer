"""The end of Puss in Boots. The ogre is a mouse now and runs over his own dinner table. What it bumps into comes at the cat, and she shouts what he learned in his first year of French."""
import math
import random

from minigame import Actor, Game, clamp, people, pictures, shuffled

TOP, HOME, WIDE = 256, 205, 900                        # where he runs on the table, how far from the left, and how long the wall is before it comes again
ROOMS = 24                                             # so many rooms the castle has, and everything he does right wins one of them
EDGES = (0, 97, 255, 411, 488, 645, 803, 900)          # between two windows the wall can get cut, so the sun comes in one window after the other
CALLS = {"up": "saute", "down": "baisse-toi", "left": "arrête-toi", "right": "cours"}
MEANS = {"up": "Saute means jump.", "down": "Baisse-toi means duck.", "left": "Arrête-toi means stop.", "right": "Cours means run."}
DOES = {"up": "Jump", "down": "Duck", "left": "Stop", "right": "Run"}
pictures("dawn.png", 160, 281, " ".join("dawn_%d" % n for n in range(7)), whole=True)
pictures("page_calls.png", 256, 80, "call_up call_down call_left call_right call_hat call_mouse", whole=True)
SCENERY = "goblet candle pie plates jug candles chicken ogre_cheese".split()
FRIENDS = people("boy-teal-hat girl-blond-curls neighbor sister girl-goggles")
BEST = people("boy-green-hoodie")[0]                   # he had nothing but his cat


class Feast(Game):
    """Everything that happens on the table. Boots is the rest of the story."""
    table, corner = False, False

    # ---- the rooms

    def counts(self):
        return "%d of %d rooms %s yours" % (self.score, ROOMS, "is" if self.score == 1 else "are")

    def wins(self, at=None):
        self.score = min(ROOMS, self.score + 1)
        self.girl.hop(9, 0.28)
        if at:
            self.float("+1 room", at, "good")

    def loses(self, n, at):
        n = min(n, self.score)
        if n > 0:
            self.score -= n
            self.float("-%d room%s" % (n, "" if n == 1 else "s"), at, "bad")

    # ---- the table

    def lays(self, picture, deep, low, much, alpha=1):
        """Something as long as the table. It comes twice, so it can go on forever."""
        some = [Actor(picture, 0, deep, z=deep - low, layer="floor", shadow=False, much=much, n=n, alpha=alpha) for n in (0, 1)]
        self.long += some
        return some

    def sets_table(self):
        self.darkness = 1
        yield 0.5
        for a in self.in_hall + [c for c in self.candles + self.fires if not c.gone]:
            a.remove()
        self.table, self.long, self.props, self.next_prop, self.far = True, [], [], -40, 0
        self.low_at, self.helped, self.fast, self.hurry, self.gap, self.rights, self.trouble, self.calls, self.flying_now = -1, False, 0, 190, 290, 0, [], 0, []
        self.wall = self.lays("feast_wall", 10, 238, 0.2)
        self.lays("feast_chairs", 12, 237, 0.45)
        self.lays("feast_table", 13, 318, 1)
        self.near = [Actor(p, 0, 352, layer="air", shadow=False, tint="#120a16", much=1.7, off=o) for p, o in (("candles", 0), ("goblet", 760))]
        self.word_page = Actor("call_up", 320, 128, layer="screen", shadow=False, alpha=0, off_at=0)
        c = self.cat
        c.x, c.y, c.z, c.flip, c.angle, c.shines = -60, TOP, 0, False, 0, 90
        self.vz, self.stun, self.has, self.does = 0, 0, None, None
        self.rat = Actor("big_mouse", 300, TOP, shines=70)
        self.rat.attach(Actor("small_crown"), 17, -43)
        self.rat.play("run", again=True)
        self.goods = shuffled("jug pie goblet ogre_cheese chicken".split())
        self.rolls_by(0)
        self.darkness = 0.2

    def rolls_by(self, dt):
        """The table goes by, and everything on it. The wall behind it is slower."""
        self.far += self.fast * dt
        for one in self.long:
            one.x = round(320 - (self.far * one.much) % WIDE + WIDE * one.n)
        while self.next_prop < self.far + 760 and not self.corner:
            if not self.scenery:
                self.scenery = shuffled(SCENERY)
            kind = self.scenery.pop()
            it = Actor(kind, 0, 241, at_=self.next_prop, tint="#a08c9c")
            if kind in ("candle", "candles"):
                it.shines, it.tint = 100, None
            self.props.append(it)
            self.next_prop += random.randint(118, 190)
        for it in list(self.props):
            it.x = it.at_ - self.far
            if it.x < -90:
                it.remove()
                self.props.remove(it)
        for it in self.near:
            it.x = (it.off - self.far * it.much) % 1500 - 260

    # ---- him and the mouse

    def on_table(self, dt):
        c = self.cat
        self.stun = max(0, self.stun - dt)
        way, low = self.held("right") - self.held("left"), self.held("down")
        if self.mouse_down and self.mouse:
            dx, dy = self.mouse[0] - c.x, self.mouse[1] - (TOP - 30)
            if dy > 30:
                low = True                                 # with the mouse he ducks when it's under him
            elif abs(dx) > 45 and dy > -70:
                way = 1 if dx > 0 else -1
        if self.rests:
            way, low = 0, False                            # the crown sits on his head now, so he stands still
        self.down = low and c.z <= 0 and self.stun <= 0
        # everything he does while she shouts, but not what he was still doing from before
        doing = "up" if c.z > 6 else "down" if low else "right" if way > 0 else "left" if way < 0 else None
        if doing != self.doing:
            self.doing, self.since = doing, self.time
        if self.said and doing and (self.since > self.said_at or self.time > self.said_at + 0.7):
            self.did.add(doing)
        if self.corner:
            self.fast += (0 - self.fast) * min(1, dt * 4)
            c.x = clamp(c.x + (0 if self.down or self.stun else way * 210) * dt, 50, 330)
            c.flip = way < 0 if way else c.flip
        else:
            want = 60 if self.stun > 0 else 40 if way < 0 and c.z <= 0 else self.hurry * 1.35 if way > 0 else self.hurry
            self.fast += (want - self.fast) * min(1, dt * 6)
            c.x += (HOME + (78 if way > 0 else -62 if way < 0 else 0) - c.x) * min(1, dt * 6)
            if way < 0 and c.z <= 0 and random.random() < 0.3:
                self.burst("dust", (c.x + 20, TOP), 1)
        c.z = max(0, c.z + self.vz * dt)
        self.vz = self.vz - 1050 * dt if c.z > 0 else 0
        c.angle = -24 if self.stun > 0.15 else -9 if way < 0 and not self.corner and c.z <= 0 else 0
        run = way if self.corner else way >= 0
        want = "duck" if self.down else None if self.stun > 0 else "jump" if c.z > 6 else "run" if run else None
        if want != self.does and c.playing != "throw":
            self.does = want
            if want:
                c.play(want, again=want == "run", stay=want != "run", seconds={"run": 0.5, "jump": 0.4, "duck": 0.2}[want])
            elif c.playing:
                c.stop()
        if self.rat and not self.corner:
            m = self.rat
            m.x += (min(570, c.x + self.gap) - m.x) * min(1, dt * 2.6)
            m.z = 5 * abs(math.sin(self.time * 15)) + (self.hop_ or 0)
        self.hop_ = max(0, (self.hop_ or 0) - 70 * dt)
        self.rolls_by(dt)
        w = self.word_page
        if w.alpha:
            k = min(1, (self.time - w.off_at) / 0.16)
            k = k * (2 - k)
            w.x, w.y, w.scale = 560 + (330 - 560) * k, 250 + (128 - 250) * k, 0.3 + 0.7 * k
            if self.time > w.off_at + w.lasts:
                w.alpha = 0
        self.shows_key()
        if self.top and self.top[0]:
            self.call(self.top[0], self.counts())

    def shows_key(self):
        """The first time for every word, and again after a mistake, the key hangs over his head. It gets bright when it's time."""
        if self.hunting:
            return self.tip.show("space", "Throw your hat", self.stands)
        what = self.said and self.said[1]
        if not what or not self.helped or self.stun > 0:
            return self.tip.show()
        now = what != "up" or any(0 < it.x - self.cat.x < 290 for it in self.flying_now)
        self.tip.show(what, DOES[what], now)

    def shows(self, page, lasts=1.5):
        """She holds up the next page."""
        w = self.word_page
        w.picture, w.alpha, w.off_at, w.lasts, w.scale = "call_" + page, 1, self.time, lasts, 0.3
        w.x, w.y = 560, 250
        self.sound("page")

    # ---- the chase

    def chase(self):
        yield from self.sets_table()
        self.top = ("After the mouse! Do what she shouts!", None)
        yield 0.8
        first, quick = shuffled(["up", "down"]) + ["left", "right"], shuffled(["up", "down", "up", "down", "left", "right"])
        for n, what in enumerate(first + quick):
            self.calls, self.hurry = n + 1, (165 if n < 4 else 190) + n * (15 - 3 * self.easy)
            self.said, self.said_at, self.did = (n, what), self.time, set()
            self.shows(what, 9)                            # the word hangs there until it's over
            self.helped = n < 4 or what in self.trouble or self.easy > 0
            yield from {"up": self.comes, "down": self.comes, "left": self.lamp, "right": self.wheel}[what](what)
            self.word_page.alpha = 0
            self.said = None
            yield max(0, 0.45 - n * 0.05)
        self.said = None
        yield from self.the_end_of_the_table()

    def judge(self, what, right):
        """Did he do what she said? Whoever does everything at once didn't listen, and doing something else costs one from the second time on."""
        others = len(self.did - {what}) + ("space" in self.did)
        if right and others > 1:
            self.float("Only what she shouts!", (self.cat.x, TOP - 100), "bad")
            return
        if right:
            self.wins((self.cat.x - 62, TOP - 70))         # beside him, the next word already hangs over him
            self.rights += 1
            self.gap = max(105, self.gap - 19)
            self.learns(CALLS[what])
            if what in self.trouble:
                self.trouble.remove(what)
            self.burst("stars", (self.cat.x, TOP - 60 - self.cat.z), 4)
        else:
            self.trouble.append(what)
            self.girl.say(MEANS[what], 2, big=True)
            self.hit(-1)
            self.flubs += others > 0
            if others and self.flubs > 1:
                self.loses(1, (self.cat.x, TOP - 90))

    def comes(self, what):
        """Something stands in the mouse's way. It either rolls at him or flies at his head, and it looks the same before."""
        kind = self.goods[self.calls % len(self.goods)]
        it = Actor(kind, 720, TOP - 1, at_=self.far + 720)
        while it.x > self.rat.x + 40:
            it.x = it.at_ - self.far
            yield
        self.hop_ = 26
        self.sound("knock")
        self.burst("dust", (it.x, TOP), 5)
        self.flying_now.append(it)
        self.run(self.flies_by(it, what == "down", (150 + 12 * self.calls) * (1 - 0.12 * self.easy)))
        yield self.until(lambda: getattr(it, "judged", False))
        self.flying_now.remove(it)

    def flies_by(self, it, high, own):
        t = 0
        while it.x > -100:
            t += self.dt
            it.x -= (self.fast + own) * self.dt
            if high:
                it.z += (64 + 5 * math.sin(t * 9) - it.z) * min(1, self.dt * 11)
                it.angle = 14 * math.sin(t * 8) - 12
            else:
                it.z, it.angle = 14 * abs(math.sin(t * 9)), -min(90, t * 420) if it.picture != "pie" else 5 * math.sin(t * 12)
            if self.down:
                self.low_at = self.time
            if not getattr(it, "judged", False) and it.x < self.cat.x + 34:
                it.judged = True
                safe = self.time < self.low_at + 0.2 if high else self.cat.z > 24
                self.judge("down" if high else "up", safe)
                if not safe:
                    self.sound("glass" if high else "crate")
                    self.run(self.off_the_table(it))
                    return
            yield
        it.remove()

    def off_the_table(self, it):
        """It bounces off and falls down in front of the table."""
        vx, vz = random.uniform(-60, 90), 230
        while it.z > -140:
            vz -= 900 * self.dt
            it.x, it.z, it.angle = it.x + (vx - self.fast * 0.5) * self.dt, it.z + vz * self.dt, it.angle + 420 * self.dt
            it.y = min(330, it.y + 160 * self.dt)
            yield
        it.remove()

    def lamp(self, what):
        """The chandelier comes down right in front of him, so he has to stop."""
        yield max(0.4, 0.95 - 0.06 * self.calls) + 0.2 * self.easy + (0.5 if self.helped else 0)
        it = Actor("chandelier", 318, TOP + 1, z=330, shines=110)
        self.sound("rope")
        v = 0
        while it.z > 0:
            v += 1500 * self.dt
            it.z = max(0, it.z - v * self.dt)
            yield
        self.shake(8, 0.4)
        self.sound("parts")
        self.sound("glass")
        self.burst("sparks", (it.x, TOP - 30), 14)
        self.burst("dust", (it.x, TOP), 10)
        self.judge(what, self.cat.x < 188)
        self.run(self.off_the_table(it))

    def wheel(self, what):
        """The big cheese from the first year is back, and it rolls faster than he runs."""
        it, shade = Actor("cheese", -130, TOP + 4, joint="middle"), Actor("cheese_shade", -130, TOP + 5, shadow=False)
        self.sound("hull")
        t, long = 0, max(1.15, 1.65 - 0.06 * self.calls) + 0.2 * self.easy + (0.5 if self.helped else 0)
        judged = False
        while t < long + 0.75:
            t += self.dt
            k = min(1, t / long)
            it.x = shade.x = -130 + 250 * k * k if t < long else 120 - 420 * (t - long)
            it.angle += (self.fast + 160) * self.dt * 0.65
            if t > long and not judged:
                judged = True
                self.shake(4, 0.2)
                self.judge(what, self.cat.x > 228)
            if judged and self.calls > 4 and t > long + 0.1:
                break
            yield
        self.run(self.rolls_back(it, shade))

    def rolls_back(self, it, shade):
        while it.x > -150:
            it.x = shade.x = it.x - 460 * self.dt
            it.angle -= 240 * self.dt
            yield
        it.remove()
        shade.remove()

    # ---- the end of the table

    def the_end_of_the_table(self):
        """There's nowhere left to go. If it stops, he can throw his hat over it, and while it runs he can't."""
        m = self.rat
        self.corner, self.does = True, None
        ends = [Actor("plates", 760, TOP - 6), Actor("goblet", 700, TOP + 2), Actor("candle", 690, 243, shines=120)]
        for a, x in zip(ends, (616, 566, 540)):
            a.glide(x, a.y, 0.9)
        for it in self.props:
            if it.x > 470:
                it.at_ += 400
        self.top = ("Throw your hat when it stops!", None)
        self.shows("hat", 30)
        self.hunting, self.stands, self.caught, end = True, False, 0, self.time + 9 + 2 * self.easy
        yield from self.scurries(500, 420)
        while self.caught < 2:
            yield from self.scurries(random.choice([x for x in (300, 370, 440, 500) if 60 < abs(x - m.x) < 180]), 360)
            self.stands, last = True, self.time > end
            m.stop()
            self.sound("tap")
            m.say("!", 0.6)
            before, till = self.caught, self.time + (3 if last else 1.8 if self.caught == 0 else 1.35) + 0.3 * self.easy
            yield self.until(lambda: self.caught > before or self.time > till and (not self.hat.alpha or self.hat.under))      # a hat that's in the air already still counts
            self.stands = False
            if self.caught == 1 and before == 0 and not last:
                yield from self.under_the_hat()
                m.play("run", again=True)
                yield from self.scurries(572, 420)
                self.topples(ends[0], ends[1])
            elif last:
                break
            if self.caught < 2:
                m.play("run", again=True)
        self.hunting = False
        if not self.hat.under:
            self.hat.alpha, self.hat.under, self.hat.x, self.hat.y, self.hat.z, self.hat.angle = 1, True, m.x, TOP + 2, 0, 0
            self.bare(True)
        m.alpha = 0
        yield from self.quiet()

    def scurries(self, x, speed):
        m = self.rat
        while abs(m.x - x) > 6:
            m.flip = x < m.x
            m.x += math.copysign(min(abs(x - m.x), speed * self.dt), x - m.x)
            m.z = 6 * abs(math.sin(self.time * 16))
            yield
        m.z = 0

    def topples(self, stack, cup):
        """The mouse runs right into the pile, and for a moment there are plates everywhere."""
        self.sound("glass")
        self.shake(7, 0.5)
        self.burst("dust", (stack.x, TOP - 40), 10)
        stack.alpha = 0
        self.run(self.tips(cup))
        for n in range(11):
            p = Actor("plate", stack.x - random.randint(0, 24), TOP + random.randint(-4, 14), z=8 * n, shadow=False)
            self.run(self.plate_rolls(p, random.uniform(90, 560), n))

    def tips(self, cup):
        for k in range(1, 15):
            cup.angle, cup.z = -88 * (k / 14) ** 2, 12 * math.sin(math.pi * k / 14)
            yield
        self.sound("metal")

    def plate_rolls(self, p, far, n):
        x0, z0, long, since, k = p.x, p.z, 0.5 + far / 900, self.time, 0
        while k < 1:
            k = min(1, (self.time - since) / long)
            p.x, p.angle = x0 - far * k, -520 * k
            p.z = z0 * (1 - k) + (60 + 9 * n) * 4 * k * (1 - k)
            yield
        if n % 3 == 0:
            self.sound("glass")
        for k in range(1, 13):
            p.x, p.angle, p.alpha = p.x - 3, p.angle - 14, 1 - k / 12
            yield
        p.remove()

    def under_the_hat(self):
        """The hat runs around by itself for a moment, and then the mouse gets out under the brim."""
        m, h = self.rat, self.hat
        for x in (m.x - 90 if m.x > 420 else m.x + 90, m.x):
            while abs(h.x - x) > 5:
                h.x += math.copysign(min(abs(x - h.x), 260 * self.dt), x - h.x)
                h.angle = 9 * math.sin(self.time * 24)
                yield
        m.x, m.alpha = h.x, 1
        m.say("Hihi !", 1.1, big=True)
        self.gives_back()

    def quiet(self):
        """Then it's quiet, and the crown is too big for a mouse."""
        self.rests = True
        self.tip.show()
        h, c = self.hat, self.cat
        self.word_page.alpha = 0
        self.top = None
        self.call()
        self.vz, self.said = 0, None
        for n in range(3):
            yield 0.4
            h.wiggle()
            self.sound("tap")
        c.say("Miaou.", 1.8, big=True)
        crown = Actor("small_crown", h.x, TOP + 3, z=20, shadow=False)
        yield crown.toss(c.x + 2, TOP + 1, 0.8, 90, 66)
        c.pop(1.1)
        self.crowned = crown
        yield 0.5
        yield from self.dawn_comes()

    def dawn_comes(self):
        """The sun comes in through one window after the other, and everybody who was hiding from the ogre comes up on the table. His friend gets the crown."""
        self.sound("blackbird")
        some = [(one.x - 450 + (EDGES[k] + EDGES[k + 1]) / 2, k) for one in self.wall for k in range(7)]
        some = sorted([s for s in some if -80 < s[0] < 720], reverse=True)
        for n, (x, k) in enumerate(some):
            it = Actor("dawn_%d" % k, x, 11, z=11 - 238, layer="floor", shadow=False, alpha=0)
            self.darkness = 0.2 * (1 - (n + 1) / len(some))
            for q in range(1, 9):
                it.alpha = q / 8
                yield
        c = self.cat
        near = c.x + (64 if self.hat.x < c.x else -64)
        best = Actor(BEST, -50 if near < c.x else 690, TOP + 1)
        best.glide(near, TOP + 1, 1)
        crew = [best]
        # everybody finds a place next to him and next to his hat, and nobody stands in front of him
        free = [x for x in (100, 38, 164, 228, 292, 356, 420, 474) if abs(x - c.x) > 58 and abs(x - near) > 40 and abs(x - self.hat.x) > 40]
        for n, name in enumerate((shuffled(FRIENDS)[:4] + ["goat_chew"])[-len(free):]):
            one = Actor(name, -50, TOP + random.randint(-8, 12))
            crew.append(one)
            one.glide(free[n], one.y, 1.5 - n * 0.08)
            yield 0.2
        c.flip = near < c.x
        self.top = ("C'est pour toi means this is for you.", None)
        c.say("C'est pour toi !", 1.7, big=True)
        yield 0.9
        yield self.crowned.toss(near, TOP + 2, 0.6, 46, 62)
        best.pop(1.1)
        best.say("Merci !", 2, big=True)
        yield 0.3
        self.cheer(crew + [c], 2.2)
        self.burst("confetti", (320, 90), 30)
        if self.score >= self.goals[0]:
            m = Actor("medal", c.x, TOP + 3, z=230, shines=60)
            self.sound("trophy")
            for k in range(30):
                m.z = 230 - 221 * (k / 29) ** 2
                yield
        yield 1.5
        know = [w for w in self.knew if len(w) < 16][-7:]
        self.finish("The castle is yours!" if self.score >= self.goals[1] else "Fin", "You won %d of %d rooms for your friend." % (self.score, ROOMS), *(["You know these now: " + ", ".join(know) + "."] if len(know) > 1 else []))

    # ---- his hat

    def throws_hat(self):
        """It flies to where the mouse is right now, and that's too late when it's running."""
        h = self.hat
        if h.alpha or self.stun > 0:
            return
        m, c = self.rat, self.cat
        c.flip = m.x < c.x
        way = -1 if c.flip else 1
        self.bare(True)
        c.play("throw")
        self.does = None
        self.sound("whoosh")
        h.alpha, h.under, h.angle = 1, False, 0
        x0, x1 = c.x + 14 * way, clamp(m.x, 40, 600)
        steps = round(60 * (0.26 + abs(x1 - x0) / 1500))
        for k in range(1, steps + 1):
            q = k / steps
            h.x, h.y, h.z, h.angle = x0 + (x1 - x0) * q, TOP + 3, 60 * (1 - q) + 230 * q * (1 - q), 360 * q * way
            yield
        h.z = h.angle = 0
        if abs(h.x - m.x) < 44 and self.stands:
            h.under, h.x = True, m.x
            m.alpha = 0
            self.caught += 1
            self.wins((h.x, 190))
            h.thump(3)
            self.sound("knock")
            return
        self.sound("tap")
        self.flat += 1
        self.float("Wait until it stops!", (h.x, 190), "bad")
        if self.flat > 2:                                  # two are free, and then it isn't worth it to just throw and throw
            self.loses(1, (h.x, 190))
        yield 0.1
        yield from self.back_to_him()

    def gives_back(self):
        self.hat.under = False
        self.run(self.back_to_him())

    def back_to_him(self):
        h = self.hat
        for k in range(16):
            h.x += (self.cat.x - h.x) / (16 - k)
            h.z += (60 + self.cat.z - h.z) / (16 - k)
            h.angle += 24
            yield
        h.alpha = 0
        self.bare(False)

    def bare(self, off):
        self.cat.picture = "bare" if off else "puss"
        self.does = None
