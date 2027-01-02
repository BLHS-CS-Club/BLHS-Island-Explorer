"""Year 4: state. On Friday he does the vault for all six of them, and only the best five count. On Saturday it's all four events in one run."""
import math

from minigame import Actor, Game, Line, Words, clamp

from garden import Garden
from parrots import Parrot, hand
from saturday import EVENTS, Saturday
from vault import GROUND, LOWS, Vault

POINTS = (32, 40)                                       # what the first two stars are for, out of about 48
STRING = (14, 44)                                       # where the string with the cards hangs
UP_THERE = (26, -40)                                    # where his paw is when he cheers
PEEK = 184                                              # halfway up. A close up of somebody on the ground cuts off the top, and that's where the flips are
HER_HAND = (15, -26)                                    # and where the hand of the girl next to the beam is




class Cards:
    """Six paper cards on a string. A new number turns around with a clack."""

    def __init__(self, game):
        self.game, self.x, self.y, self.t = game, STRING[0], STRING[1], 0
        self.line = Line([(0, 0), (1, 1)], "#8d6a42", 2, layer="screen")
        self.cards = [Actor("six_score_card", 0, 0, layer="screen", shadow=False, joint="top") for _ in range(6)]
        self.words = [Words("", 0, 0, 2, "#4a2a2a", layer="screen") for _ in range(6)]
        self.numbers, self.swing, self.wide, self.loose = [], [0] * 6, 37, None
        self.update(0)

    def spot(self, i):
        x = self.x + 18 + self.wide * i
        return x, self.y + 5 * math.sin(math.pi * (i + 0.5) / 6)

    def update(self, dt):
        self.t += dt
        ends = [(self.x - 8, self.y - 3)] + [self.spot(i) for i in range(6)] + [(self.x + 6 * self.wide + 6, self.y - 3)]
        self.line.points = [(x, y) for x, y in ends]
        for i, card in enumerate(self.cards):
            if i == self.loose:
                continue
            self.swing[i] = max(0, self.swing[i] - dt)
            card.x, card.y = self.spot(i)
            card.angle = 2.5 * math.sin(self.t * 1.7 + i) + 26 * self.swing[i] * math.sin(self.swing[i] * 16)
            word = self.words[i]
            word.x, word.y, word.angle = card.x - 26 * math.sin(math.radians(card.angle)), card.y + 37, card.angle

    def shows(self, number):
        i = len(self.numbers)
        self.numbers.append(number)
        self.words[i].text = "%.1f" % number
        self.swing[i] = 1
        self.game.sound("clack")
        for k in range(6):
            if k != i:
                self.swing[k] = max(self.swing[k], 0.35)

    def best(self):
        return sorted(self.numbers)[1:] if len(self.numbers) == 6 else sorted(self.numbers)

    def lowest(self):
        return self.numbers.index(min(self.numbers))

    def gone(self):
        for thing in self.cards + self.words + [self.line]:
            thing.remove()


class SixGo(Game):
    title = "Six Go, Five Count"
    how = "Friday: six vaults. Press Space on every paw, hold it from the board on to flip, and let go to land. Saturday: all four events in one run."
    controls = [("space", "step, hold to flip, let go to land"), ("left right", "steer and lean on Saturday"),
                ("click", "hold it or press it like Space")]
    goals = ("%d points for the team on Friday" % POINTS[0], "%d points for the team on Friday" % POINTS[1], "All four events on Saturday without a fall")
    first_star = ("%d points for the team on Friday" % (POINTS[0] - 1),)
    backs = [("six_garden_floor", 240, 1)]
    bounds = (0, 250, 12000, 290)
    sounds_like = "gym"
    moves = []
    darkness = 0.1

    def start(self):
        self.camera, self.goal_x, self.by_mouse = 600, 600, False
        self.needs = POINTS[0] - (self.lost_rounds > 0), POINTS[1]         # after a lost round the first star costs less, and the runs are slower too
        self.sure, self.said = 0, None                   # how many paws in a row he got, and what the line on top says
        self.why = Words("", 0, 0, 2, "#ffe08a", plate=True, alpha=0)
        self.why_till = 0
        self.garden = Garden(self)
        self.cards = Cards(self)
        self.birds = [Parrot(self, 740), Parrot(self, 480, "#ffb0a0")]
        self.vaults, self.now, self.sat, self.chalk = [], None, None, None
        self.gathers = False                             # when the whole team runs to him at the end
        self.peek = Actor("six_paw_light", 760, PEEK, layer="floor", shadow=False, alpha=0)     # what the close up looks at
        self.saw, self.flipped_all = [], []              # every number of Friday and how many flips it had
        self.team = []
        self.next_vault(760)
        self.now = self.vaults[0]
        self.look(1)

    def next_vault(self, x):
        n = len(self.team)
        v = Vault(self, n, x, teaches=n == 0, eases=bool(self.saw) and self.saw[-1] < 5.5)
        self.vaults.append(v)
        self.team.append(v.body)
        return v

    # ---- the view

    def look(self, dt):
        """She's on the left while she runs, so he sees the next paws, and in the middle while she flies."""
        v = self.now
        if self.sat and self.sat.on:
            want = self.sat.view()
        elif v:
            want = v.body.mx - (190 if v.state in ("waits", "runs", "hops") else 300)
        else:
            want = self.goal_x
        self.camera += (want - self.camera) * min(1, dt * 7)

    def update(self, dt):
        if self.garden.night < min(1, (len(self.team) - 1) / 4):
            self.garden.late(min(1, self.garden.night + dt * 0.12))
        if self.now:
            if self.said and self.said[1] != self.so_far():
                self.tells(self.said[0])               # a new score on the line of cards is in the sum right away
            self.now.update(dt)
            if self.now.state == "flies" and not self.sat:
                self.tells("Hold to flip, let go to land!")
            elif self.now.teaches and self.now.state == "runs" and self.now.i == len(self.now.spots):
                self.tells("Hold Space on the board!")
        if self.sat:
            self.sat.update(dt)
            self.garden.down = self.sat.on and (self.sat.part == "bounces" or self.sat.part == "flies" and self.sat.then == "floor")
        self.look(dt)
        if self.why.alpha and self.time > self.why_till:
            self.why.alpha = 0
        if self.why.alpha:
            self.why_stays()
        body = self.sat.body if self.sat and self.sat.on else self.now and self.now.body
        if body:
            self.peek.x = body.mx
        for bird in self.birds:
            bird.watches(dt) if bird.seat is not None else bird.flies_on(dt)
        self.garden.update(dt)
        if self.cards:
            self.cards.update(dt)
        for v in self.vaults[:]:
            if v is not self.now and v.mat + 260 < self.camera:
                v.remove()
                self.vaults.remove(v)

    # ---- his hands

    def hands(self):
        return self.held("space") or self.mouse_down

    def press(self, key):
        if key in ("left", "right"):
            self.by_mouse = False
        if key == "space":
            self.taps()

    def click(self, x, y, thing):
        self.by_mouse = True
        self.taps()

    def taps(self):
        if self.now:
            self.now.press()
        if self.chalk is not None:
            self.chalks()
        elif self.sat and self.sat.on:
            self.sat.press()

    # ---- what he reads

    def tells(self, line):
        """The one thing to do right now, and under it how it's going."""
        under = self.so_far()
        if (line, under) != self.said:
            self.said = line, under
            self.call(line, under)

    def reads(self, text, x, y, good=False):
        """Why it was worth that much, big enough to read it."""
        self.why.text, self.why.alpha, self.why.color, self.why_till = text, 1, "#ffe08a" if good else "#ffb39a", self.time + 2
        self.why_at, self.why.y = x, y
        self.why_stays()
        self.why.pop(1.15)

    def why_stays(self):
        """In the picture, also when the view moves on."""
        half = 20 + 4.5 * len(self.why.text)
        left = 56 if self.sat else 0                     # on Saturday the lanterns hang there
        self.why.x = clamp(self.why_at, self.camera + left + half, self.camera + 640 - half)

    # ---- what the vault tells us

    def flies(self, v):
        """It gets quiet, and the view moves in on her."""
        self.slow(v.air / 0.6, on=self.peek, speed=0.97)

    def flipped(self, v):
        self.sound("flip")
        high = 4 if self.sat else max(4, 128 - v.body.my)                     # behind her, away from the key, and on Friday under the cards
        self.float(str(v.flips), (v.body.mx - (84 if v is self.sat else 44), v.body.my + high), "good")

    def landed(self, v):
        if self.sat:
            return
        how = v.how
        self.saw.append(round(v.number, 1))
        self.flipped_all.append((v.flips, how, round(v.good(), 2)))
        self.reads(v.why(), v.x - 20, GROUND - 124, how == "stuck" and v.flips > 0)
        if how == "stuck":
            self.cheer(self.garden.fans, 1.2)
        elif how == "towel":
            self.sound("cloth")
        self.after(0.25, self.judged, v)

    def judged(self, v):
        """The judge holds up a card, and it flies onto the string."""
        x, y = self.cards.spot(len(self.cards.numbers))
        card = Actor("six_score_card", v.judge.x - self.camera, 216, layer="screen", shadow=False, joint="top")
        yield card.glide(card.x, 168, 0.12)
        yield card.glide(x, y, 0.3)
        card.remove()
        self.cards.shows(round(v.number, 1))
        if self.now is v and v.n < 5:
            self.tells(self.line)

    def claps(self, v):
        """The whole balcony claps when her foot is on a paw."""
        self.sound("clap")
        self.cheer(self.garden.fans, 0.18)

    # ---- the story

    def play(self):
        yield 0.6
        yield from self.friday()
        yield from self.five()
        yield from self.night()
        yield from self.saturday()

    def friday(self):
        for n in range(6):
            v = self.now
            self.line = ("Press Space on every paw!", None, None, "Snow on the paws! Space on every pile.", "Three giant steps! Space on every paw.",
                         "Your turn! Space on each glowing paw.")[n] or "Space on every paw, hold on the board!"
            self.tells(self.line)
            if n == 5:
                self.darkness, v.body.shines = 0.8, 74
                for paw in v.glow:
                    paw.shines = 40
                v.horse.shines, v.landing.shines = 60, 60
            v.go()
            yield self.until(lambda: v.how)
            after = self.next_vault(v.mat + 84) if n < 5 else None
            yield self.until(lambda: v.over)
            if after:
                yield from self.clap(v, after)
                self.now = after
        self.darkness = 0.1
        yield 0.9

    def so_far(self):
        if self.sat:
            return "%d of 4 events without a fall" % sum([1 for one in self.sat.lamps.lit if one])
        return "%.1f points" % sum(self.cards.numbers)

    def clap(self, v, after):
        """Whoever's down claps the next one's hand, and she runs."""
        body = v.body
        x0, there = body.mx, after.start - 34
        for k in range(1, 9):
            body.be(x0 + (there - x0) * k / 8, GROUND - 34, 0, "run%d" % (k % 8))
            yield 0.03
        body.be(there, GROUND - 38, 0, "up")
        after.body.be(after.start, GROUND - 38, 0, "up" if after.who != "thor" else None)
        self.sound("clap")
        self.burst("sparks", (after.start - 16, GROUND - 74), 9)
        yield 0.12
        body.be(there, GROUND - 34)
        for k in range(7 if v.n == 1 else 0):            # number two is so fast that the next one spins around
            after.body.flip = k % 2 == 0
            yield 0.045
        after.body.flip = False

    def comes(self, body, x, seconds, wait=0):
        """Runs over there from wherever she is."""
        yield wait + 0.01
        x0, t = body.mx, 0
        body.flip = x < x0
        while t < seconds:
            t += self.dt
            body.be(x0 + (x - x0) * min(1, t / seconds), GROUND - 34, -6 if x < x0 else 6, "run%d" % (int(t * 14) % 8))
            yield
        body.flip = False
        body.be(x, GROUND - 34)

    def five(self):
        """All six stand under their numbers, and the lowest one gets crossed out. That's quick, Saturday is waiting."""
        thor, cards = self.team[5], self.cards
        self.now = None
        self.goal_x = thor.mx + 50
        slots = [self.goal_x + 165 + 62 * i for i in range(6)]
        for i in range(5):
            body = self.team[i]
            body.be(thor.mx - 330 - 34 * (4 - i), GROUND - 34)
            self.run(self.comes(body, slots[i], 1.05, 0.03 * (4 - i)))
        self.run(self.comes(thor, slots[5], 0.95))
        thor.shines = 0
        thor.face = "south"
        self.call("Six go, and five count.")
        yield self.until(lambda: not self.why.alpha, 1.6)                   # first he reads what his own vault was worth
        self.sound("paper")
        for k in range(1, 31):                           # the string comes down to where everybody is
            e = k / 30 * k / 30 * (3 - 2 * k / 30)
            cards.x, cards.y, cards.wide = STRING[0] + (147 - STRING[0]) * e, STRING[1] + 58 * e, 37 + 25 * e
            yield 1 / 30
        yield 0.35
        low = cards.lowest()
        cross = Actor("six_chalk_cross", cards.cards[low].x, cards.cards[low].y + 32, layer="screen", shadow=False)
        self.sound("chalk")
        for n in range(6):
            cards.swing[n] = 0.6
        self.shake(3, 0.2)
        self.call("That one doesn't count.")
        yield 0.55
        cards.loose = low
        card, word = cards.cards[low], cards.words[low]
        self.team[low].jump(14, 0.3)
        for k in range(20):                              # off the string and down into the leaves
            for one, up in ((card, 0), (word, 37), (cross, 32)):
                one.y += 1.6 + k * 0.95
                one.x += 1.1
                one.angle += 6
            yield 1 / 30
        for one in (card, word, cross):
            one.remove()
        self.sound("page")
        self.earn_points()
        big = Words("%.1f points" % self.sum, 320, 188, 3, "#ffe08a", layer="screen", plate=True)
        self.call("The other five together", "%.1f points for the team" % self.sum)
        big.pop(1.4)
        self.cheer(None, 1.4)
        self.burst("confetti", (self.camera + 320, 120), 26)
        yield 1.8
        big.remove()

    def earn_points(self):
        self.sum = sum(self.cards.best())
        for i, needs in enumerate(self.needs):
            if self.sum >= needs:
                self.earn(i + 1)

    def night(self):
        """The others go to bed, he rolls up right there, and then the sun comes up."""
        thor = self.team[5]
        self.call()
        for i in range(5):
            self.run(self.comes(self.team[i], self.camera - 60 - 20 * i, 1.1, 0.06 * i))
        self.run(self.comes(thor, self.goal_x + 260, 0.6))
        for n in range(4):                               # the lamps go out, one after the other
            yield 0.17
            self.darkness = (0.45, 0.65, 0.85, 1)[n]
            self.sound("lamp_out")
        self.cards.gone()
        self.cards = None
        self.garden.snows = 0
        for body in self.team[:5]:                       # they don't fly any more, so nothing has to come after them
            for ghost in body.ghosts:
                ghost.remove()
            body.ghosts = []
        self.sat = Saturday(self, thor, self.goal_x + 260)
        self.garden.window(self.sat.beam - 400, 400)
        self.darkness = 0.82
        thor.be(self.goal_x + 260, GROUND - 20, 0, "tuck")
        thor.shines = 60
        thor.say("z z z", 0.9)
        yield 0.9
        self.garden.morning()
        sat = self.sat
        for i, x in enumerate((sat.vault.table + 72, sat.bars[0][0] + 86, sat.bars[2][0] + 104, sat.floor - 262, sat.beam + 124)):
            self.run(self.roots(self.team[i], x, i))
        self.sound("blackbird")
        t = 0
        while t < 1.8:
            t += self.dt
            k = min(1, t / 1.8)
            self.garden.dawn(k)
            self.garden.sun_at = (470, 330 - 150 * k)
            self.darkness = 0.82 * (1 - k)
            if k > 0.5 and thor.shines:
                thor.shines = 0
                thor.be(thor.mx, GROUND - LOWS["long"], 0, "long")
                self.banner("Saturday", "All four events, in one run.", 2)
            yield
        self.darkness = 0

    # ---- saturday

    def chalks(self):
        """Nobody goes near the bars without chalk. Three times is enough."""
        thor = self.team[5]
        self.chalk += 1
        self.sound("clap")
        self.sound("pick")
        for side in (-1, 0, 1):
            self.burst("dust", (thor.mx + 20 * side, GROUND - 74 - 8 * (side == 0)), 9)
        thor.be(thor.mx, GROUND - LOWS["cheers"], 0, "cheers")
        self.after(0.14, thor.be, thor.mx, GROUND - 34)

    def saturday(self):
        sat, thor = self.sat, self.team[5]
        thor.face = "south"
        thor.be(thor.mx, GROUND - 34)
        self.call("First some chalk! Tap Space.")
        self.chalk = 0
        yield self.until(lambda: self.chalk > 2, 3)
        yield 0.2
        self.chalk = None
        thor.face = "east"
        thor.be(thor.mx, GROUND - 34)
        sat.go()
        while sat.part != "over" or sat.t < 0.4:
            now = sat.says()
            if now:
                self.tells(now)
            want = (400, 128) if sat.part in ("tips", "leaps", "over") else (320, 128) if sat.jumps else (470, 180)
            x, y = self.garden.sun_at
            self.garden.sun_at = (x + (want[0] - x) * min(1, self.dt * 2), y + (want[1] - y) * min(1, self.dt * 1.2))
            yield
        yield from self.ending()

    def good_landing(self, sat):
        self.cheer(self.garden.fans, 0.5)

    def quiet(self):
        """Nobody in the whole hall breathes. Only his heart."""
        def beats():
            while self.sat.part == "tips":
                self.sound("heartbeat")
                yield 0.75
        self.run(beats())

    def waves(self):
        """He swings right over their heads."""
        for fans in self.garden.fans:
            fans.wave(1.6)
        self.sound("gasp")

    def ending(self):
        """The snow comes off the roof, the whole team runs in, and they throw him up once for every event he got through."""
        sat, thor = self.sat, self.team[5]
        lit, arms = [i for i, one in enumerate(sat.lamps.lit) if one], sat.beam - 200
        self.gathers = True
        self.call("You did all four events!" if len(lit) == 4 else "You got to the end!")
        self.sound("snow_slides")
        self.shake(5, 0.6)
        for n in range(16):
            self.run(self.slides(self.camera - 260 + 53 * n, 0.03 * ((n * 7) % 16)))
        self.cheer(None, 3)
        self.run(self.shines_in())
        for i in range(4):
            self.run(self.joins(self.team[i], arms + (-100, -50, 50, 100)[i], 0.05 * i, i))
        self.run(self.waits(self.team[4]))
        yield 0.7
        sat.dives(arms)
        self.sound("whoosh")
        yield self.until(lambda: sat.part == "lies", 3)
        for n, event in enumerate(lit or [None]):
            self.burst("dust", (arms, GROUND - 80), 8)
            self.sound("grab")
            yield 0.16
            self.sound("whoosh")
            self.cheer(None, 1)
            if event is not None:
                sat.lamps.lamps[event].pop(1.6)
                self.sound("switch")
                self.float(EVENTS[event], (arms + 74, 150), "good")
            if n == max(1, len(lit)) - 1:
                self.burst("confetti", (arms - 110, 70), 30)
                self.burst("confetti", (arms + 110, 70), 30)
                sat.thrown(1.25, 20, 2, "feet")
            else:
                sat.thrown(0.72 + 0.12 * n, 110 - 30 * n, 1)
            yield self.until(lambda: sat.part in ("lies", "cheers"), 3)
        if len(lit) == 4:
            self.earn(3)
        self.sound("cheer_gym")
        self.run(self.closer(thor))
        if len(lit) > 2:
            medal = Actor("state_medal", thor.x, thor.y + 1, shadow=False)
            thor.attach(medal, 0, -19)
            medal.pop(1.5)
        self.burst("confetti", (arms - 26, 60), 40)
        sat.birds[1].goes(lambda: hand(thor, 1, 0, UP_THERE), 0.8, 30)
        sat.birds[0].goes(lambda: hand(self.team[4], 1, 0, HER_HAND), 1, 34)
        yield 1.7
        self.finish("Four for four" if len(lit) == 4 else "State is over", "%.1f points for the team on Friday" % self.sum,
                    "%d of 4 events on Saturday without a fall" % len(lit))

    def waits(self, body):
        """The one at the beam stays there with her arms up, because one of the parrots wants to sit down."""
        x, t = self.sat.beam + 124, 0
        yield
        while True:
            t += self.dt
            lands = self.sat.near and not self.sat.birds[0].trip
            body.be(x, body.y - 34, 0, "wave" if not self.sat.near and t % 0.6 < 0.3 else "up")
            if lands:
                self.sat.birds[0].flip = True            # and it looks at the others
            yield

    def closer(self, thor):
        """For the last picture they all move together, and the view goes on a little. So the card with the stars is next to them and not on top of him."""
        sat, k = self.sat, 0
        while k < 1:
            k = min(1, k + self.dt / 1.1)
            soft = k * k * (3 - 2 * k)
            sat.middle, sat.near, sat.lamps.x = 290 - 182 * soft, 0.16 * soft, 26 - 70 * soft
            yield
        self.slow(1.2, on=thor, speed=0.97)              # the close up looks at him, and it stays until the card is there


    def shines_in(self):
        """The sun goes to the window behind the whole team."""
        while True:
            x, y = self.garden.sun_at
            k = min(1, self.dt * 2.5)
            self.garden.sun_at = (x + (self.sat.middle - x) * k, y + (112 - y) * k)
            yield

    def roots(self, body, x, n):
        """She stands next to one of the events and cheers for him. When he falls or stands on the beam she keeps still."""
        sat, t = self.sat, 0.37 * n
        body.y = GROUND - 14
        while not self.gathers:
            t += self.dt
            quiet = sat.part in ("tips", "drops", "tumbles") or not sat.on
            body.be(x, body.y - 34, 0, None if quiet else "up" if t % 0.56 < 0.28 else "wave")
            yield

    def joins(self, body, x, wait, n):
        """She runs in and puts her arms up. They go down with him and up again, and everybody cheers in her own way."""
        sat = self.sat
        yield
        body.y = GROUND
        if not -40 < body.mx - self.camera < 680:        # she comes from outside of the picture
            body.be(self.camera - 50 - 46 * (3 - n), GROUND - 34)
        yield from self.comes(body, x, 0.8 + 0.08 * (n > 2), wait)
        t = 0.37 * n
        while True:
            t += self.dt
            up = sat.part == "lies" or t % (0.5 + 0.06 * n) < 0.25 + 0.03 * n
            body.be(x + (sat.arms - x) * sat.near if sat.arms else x, GROUND - LOWS["up"] + sat.dip() * 0.5, 0, "up" if up else "wave")
            yield

    def slides(self, x, wait):
        """A lump of snow comes down outside of the glass."""
        yield wait
        lump = Actor("six_snow_cap", x, 2, layer="floor", shadow=False, z=20)
        down = 0
        while lump.z > -240:
            down += 700 * self.dt
            lump.z -= down * self.dt
            yield
        lump.remove()

    # ---- behind the start sign

    def demo(self):
        yield 0.8
        v = self.now
        for i in range(len(v.goals) - 1):
            yield self.until(lambda: v.waited or v.i > i, 3)
            yield self.tap("space")
        yield self.until(lambda: v.state in ("hops", "pushes") and v.until() < 0.06, 2)
        yield self.hold("space", 1.5)
        yield 2.4
