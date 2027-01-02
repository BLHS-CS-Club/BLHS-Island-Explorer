"""One vault: a run over chalk paws, the board, the table, and as many flips as fit in before the mat is there."""
import math

from minigame import Actor, KeyPlate, clamp, people, pictures

GROUND, TOP, ARMS = 262, 58, 43                         # where the floor is, how high the table is, and how far his hands are from his middle
HERS = 37                                               # the same for the team
FIRST, HOP, FLY = 156, 126, 268                         # from where she waits to the first paw, from the board to the table, from there to the mat
CLOSE, THROUGH = 0.4, 0.75                              # what the board is worth when he's too early or late, and the table when he never lets go of the board
WINDOW, SPIN, ROUND, SLOW = 0.17, 900, 1300, 0.6        # how much too soon or too late is fine, how fast they turn, how fast they finish it, and how slow the air is
LOWS = {"tuck": 21, "long": 38, "leap": 36, "balance": 42, "cheers": 38, "sits": 33, "up": 34, "wave": 34}              # how far the lowest pixel of a picture is from their middle
GIRLS = ("braids", "curls", "red_braids", "blond_curls", "black_headscarf")
# who, how many paws, how fast she starts, how far apart the paws are, how high she flies
KINDS = (("braids", 4, 205, 118, 0.88), ("curls", 5, 268, 128, 1.0), ("red_braids", 7, 215, 84, 1.2),
         ("blond_curls", 5, 225, 118, 1.06), ("black_headscarf", 3, 250, 206, 1.08), ("thor", 5, 235, 118, 1.2))

JUDGES = people("judge-woman-green judge-man-gray judge-woman judge-man")
pictures("six_team_run.png", 52, 76, " ".join("%s4_run%d" % (who, i) for who in GIRLS for i in range(8)), whole=True)
pictures("six_team_air.png", 64, 88, " ".join("%s4_%s" % (who, pose) for who in GIRLS for pose in ("tuck", "long", "leap")), whole=True)
pictures("six_team_hurra.png", 64, 88, " ".join("%s4_%s" % (who, pose) for who in GIRLS for pose in ("up", "wave")), whole=True)
pictures("six_thor_air.png", 112, 92, "thor4_tuck thor4_long thor4_balance thor4_cheers thor4_sits", whole=True)


class Body(Actor):
    """One of the team, or Thor. be() puts the middle of them somewhere, and they turn around it. Two pale ones come after them when they fly."""

    def __init__(self, who, x, y=GROUND):
        self.who = who
        self.upright = who if who == "thor" else "team_" + who
        Actor.__init__(self, self.upright, x, y, joint="bottom", face="east" if who == "thor" else None, shadow=False)
        self.trail, self.ghosts = [], [Actor(self.upright, x, y - 1 - i, joint="bottom", alpha=0, shadow=False) for i in range(2)]
        self.be(x, y - 34)

    def be(self, x, y, angle=0, pose=None, flies=False):
        """pose is tuck, long, leap, balance, run0 to run7, or None for standing there."""
        low = LOWS.get(pose, 34)
        turned = math.radians(angle)
        picture = self.upright if pose is None or pose[:3] == "run" and self.who == "thor" else "%s4_%s" % (self.who, pose)
        self.mx, self.my, self.angle = x, y, angle
        if self.picture != picture:
            self.picture = picture
        self.x = x - low * math.sin(turned)
        self.z = self.y - y - low * math.cos(turned)
        self.trail = (self.trail + [(self.x, self.z, angle, picture)])[-9:]
        for i, ghost in enumerate(self.ghosts):
            if flies and len(self.trail) == 9:
                ghost.x, ghost.z, ghost.angle, ghost.picture = self.trail[4 - 4 * i]
                ghost.alpha = 0.34 - 0.18 * i
            else:
                ghost.alpha = 0
        if not flies:
            self.trail = []

    def remove(self):
        for ghost in self.ghosts:
            ghost.remove()
        Actor.remove(self)


class Vault:
    """state is waits, runs, hops, pushes, flies, then stands, sits or hangs, and over is True when the next one can go."""

    def __init__(self, game, n, x, body=None, teaches=False, to=None, eases=False):
        self.game, self.n, self.start, self.teaches, self.to, self.eases = game, n, x, teaches, to, eases
        self.who, many, self.first, gap, self.high = KINDS[n]
        self.gain = 1.7 ** (1 / many) - 1
        self.gap = gap
        self.spots = [x + FIRST + gap * i for i in range(many)]
        self.board = self.spots[-1] + max(118, gap * 0.8)
        self.table = self.board + HOP
        self.mat = self.table + (FLY + 60 * (self.high - 1) if to is None else to[0] - self.table)
        self.body = body or Body(self.who, x)
        snow = n == 3
        self.paws = [Actor("six_snow_cap" if snow else "six_paw_chalk", at, 271, layer="floor", shadow=False) for at in self.spots]
        self.glow = [Actor("six_paw_light", at, 288, layer="floor", shadow=False, alpha=0) for at in self.spots]
        self.plate = Actor("vault_board", self.board + 4, 263, shadow=False)
        self.horse = Actor("vault_table", self.table, 264, shadow=False)
        self.things = [self.plate, self.horse]
        if to is None:
            self.things += [Actor("vault_mat", self.mat + 10, 290, layer="floor", shadow=False)]
            self.landing = Actor("six_paw_light", self.mat, 278, layer="floor", shadow=False, alpha=0)
            self.judge = Actor(JUDGES[n % 4], self.table + 132, 247, layer="floor", shadow=False)
            self.things += [self.landing, self.judge, Actor("six_judge_desk", self.table + 134, 262, layer="floor", shadow=False)]
        self.tip = KeyPlate()                            # the key, right where she needs it next
        self.things.append(self.tip)
        self.lost = min(3, game.lost_rounds)             # after a lost round the run is slower and close is closer
        self.first *= 1 - 0.05 * self.lost
        self.goals = self.spots + [self.board, self.table]
        self.hits = [None] * len(self.goals)             # None is still to come, 0 is missed, and up to 1 is right on it
        self.state, self.t, self.x, self.v, self.i = "waits", 0, x, 60, 0
        self.lift, self.trip, self.waited, self.turn, self.flips, self.air, self.up = 0, 0, 0, 180, 0, 1, 0
        self.over, self.how, self.number, self.end, self.holds = False, None, 0, None, False
        self.opened, self.rolled = 0, False
        self.soon, self.late = False, 0                  # he pressed before she was on the board, and for how long a late press still belongs to the last paw

    def remove(self):
        for thing in self.things + self.paws + self.glow:
            thing.remove()

    def goes(self, state):
        self.state, self.t = state, 0

    def go(self):
        self.goes("runs")

    # ---- when

    def until(self, i=None):
        """In how many seconds she's on the next paw, on the board or on the table. Under 0 she's past it."""
        i = self.i if i is None else i
        if self.state == "hops":
            return self.hop - self.t
        if self.state == "pushes":
            return -self.t
        return (self.goals[i] - self.x) / max(90, self.v)

    def room(self, i):
        """How much too soon or too late is still fine. Tiny steps come faster than that, and after a bad one it's a bit more."""
        wide = 1 + 0.15 * self.lost
        return min(WINDOW * wide, 0.46 * self.gap / max(90, self.v)) if i < len(self.spots) else (0.26 if self.eases else 0.21) * wide

    def rest(self):
        """In how many seconds she's down, counted the way we see it."""
        return (self.air - self.t) / SLOW

    def needs(self):
        """And how long it takes to come round onto her feet once he lets go."""
        past = self.turn % 360
        return 0 if past < 100 else (360 - past) / ROUND / SLOW

    # ---- his hands

    def press(self):
        """Space or the mouse. The right moment is when her foot is on it."""
        if self.state in ("runs", "hops", "pushes") and self.i < len(self.goals):
            early = self.until() - 0.03
            if abs(early) <= self.room(self.i):
                self.hit(self.i, 1 - (abs(early) / self.room(self.i)) ** 2 * 0.75)
            elif self.state != "runs" or self.late > 0 or early > 0.42:
                return                                   # that one was still for the paw behind her
            elif self.i == len(self.spots):
                self.soon = early > 0                    # too early for the board still gets her up, only not so high
                if not self.soon:
                    self.hit(self.i, CLOSE)
            elif not self.teaches:
                self.miss("Too early")

    def hit(self, i, good):
        self.hits[i] = good
        self.i += 1
        self.waited = 0
        game = self.game
        game.sure += 1
        if i < len(self.spots):
            self.v = min(470, self.v * (1 + self.gain * good))
            self.lift = (36 if self.gap > 180 else 9 if self.gap < 100 else 15) * (0.6 + 0.4 * good)
            self.paws[i].picture = "six_paw_hot"
            self.paws[i].pop(1.3)
            self.glow[i].alpha = 1
            game.sound("step_track")
            game.burst("dust", (self.spots[i], GROUND), 5 if good < 0.7 else 9)
            if good > 0.7:
                game.burst("sparks", (self.spots[i], GROUND - 4), 5)
        elif i == len(self.spots):
            self.plate.pop(1.25)
            game.sound("springboard")
            self.hop = max(0.2, (self.table - self.x) / max(240, self.v))
            self.from_x = self.x
            game.burst("dust", (self.board, GROUND), 8)
            self.goes("hops")
        else:
            self.holds = True

    def miss(self, why="Missed"):
        """Next to a paw, too soon or not at all. She stumbles, and that one's gone."""
        i, self.i = self.i, self.i + 1
        self.hits[i], self.waited, self.game.sure = 0, 0, 0
        self.late = 0.3 if why == "Missed" else 0
        if i < len(self.spots):
            self.paws[i].picture = "six_paw_gone" if self.n != 3 else "six_snow_cap"
            self.glow[i].alpha = 0
            self.v = max(150, self.v * 0.9)
            self.trip = 0.34
            self.game.sound("trip")
            self.game.float(why, (self.spots[i], GROUND - 22), "bad")

    def good(self):
        """How good the run was, from 0 to 1. The board and the table count twice."""
        hits = [h or 0 for h in self.hits]
        return (sum(hits) + sum(hits[-2:])) / (len(hits) + 2)

    def why(self):
        """What was off, in a few words. Or that nothing was."""
        flips = "%d flip%s" % (self.flips, "" if self.flips == 1 else "s")
        if self.how == "towel":
            return "No jump! Space on the board"
        if not self.hits[-1]:
            return "No flips! Hold from the board on"
        if self.how == "sits":
            return flips + ", but held too long"
        if self.how == "steps":
            return flips + ", let go a bit sooner"
        if not self.flips:
            return "No flips! Hold for longer"
        missed = self.hits.count(0)
        if missed:
            return flips + ", but you missed %d paw%s" % (missed, "" if missed == 1 else "s")
        return flips + (", a great run!" if self.good() > 0.75 else ". Hit the paws right on time!")

    # ---- what she does

    def update(self, dt):
        slow = SLOW if self.state == "flies" else 1
        if self.teaches and self.state in ("runs", "hops", "pushes") and self.i < len(self.goals) and self.until() < 0.03:
            if self.i == len(self.goals) - 1 and self.game.hands():
                pass                                     # he's holding on already, that's all it takes
            elif self.waited < (14 if self.i == 0 or self.i == len(self.spots) and max(self.hits[:self.i]) else 4):         # the first one and the board wait for him
                self.waited += dt
                slow = 0
        elif self.state in ("runs", "hops", "pushes") and len(self.spots) <= self.i < len(self.goals) and self.until() < 0.16:
            slow = 0.6 if self.eases or self.lost else 0.8                  # the board and the table take a little longer, and more so when the last one went wrong
        self.t += dt * slow
        self.late -= dt
        getattr(self, self.state)(dt * slow)
        self.shine(dt)

    def shine(self, dt):
        """The next paw glows, and the one after that a little."""
        for k in range(len(self.spots)):
            if self.hits[k] is None and self.state in ("waits", "runs"):
                far = k - self.i
                self.glow[k].alpha = (0.75 + 0.25 * math.sin(self.game.time * 9)) if far == 0 else 0.4 if far == 1 else 0.2
            elif self.glow[k].alpha > 0:
                self.glow[k].alpha = max(0, self.glow[k].alpha - 1.6 * dt)
        self.shows()

    def shows(self):
        """Space hangs over the next paw, and from the board on it says hold, until it says let go. Whoever hits six in a row doesn't need it over the paws."""
        tip, i, key = self.tip, self.i, "mouse" if self.game.by_mouse else "space"
        if self.state in ("waits", "runs", "hops", "pushes") and i < len(self.goals):
            paw = i < len(self.spots)
            tip.x, tip.y = self.goals[i], GROUND - (86 if paw else 104 if i == len(self.spots) else TOP + 96)
            if self.state == "waits" and not self.teaches or paw and self.game.sure > 5:
                tip.show()
            else:
                tip.show(key, "" if paw else "Hold", self.until() < 0.45)
        elif self.state == "flies" and self.hits[-1]:
            left = self.rest() - self.needs()
            lets = self.to is None and self.game.hands() and left < 0.65
            tip.x, tip.y = self.body.mx + (70 if self.body.mx - self.game.camera < 480 else -70), max(60, self.body.my + 8)
            if self.to is None and not self.game.hands() and (self.flips or left < 0.5):
                tip.show()                               # he has let go, and that's it
            else:
                tip.show(key, "Let go" if lets else "Hold", lets or not self.game.hands())
        else:
            tip.show()

    def waits(self, dt):
        self.body.be(self.start, GROUND - 34)

    def runs(self, dt):
        self.v += clamp(self.first - self.v, 0, 620 * dt) if self.i == 0 and self.x < self.start + 90 else 0
        before, self.x = self.x, self.x + self.v * dt
        if self.i == len(self.spots) and self.until() < 0.04 and (self.soon or self.game.hands()):      # holding it already is fine too
            self.soon = False
            self.hit(self.i, CLOSE)
            return
        if any(before < at <= self.x for at in self.spots):
            self.game.claps(self)
        last = self.goals[self.i - 1] if self.i else self.start
        way = clamp((self.x - last) / max(1, (self.goals[self.i] if self.i < len(self.goals) else self.table) - last), 0, 1)
        hit = self.i and self.hits[self.i - 1]
        up = self.lift * 4 * way * (1 - way) if hit else 2 * abs(math.sin(way * math.pi * 2))
        pose = "leap" if hit and self.who != "thor" and 0.08 < way < 0.66 else "run%d" % (int(way * 8 + 3) % 8)
        self.trip = max(0, self.trip - dt)
        lean = 11 if not self.trip else 11 + 24 * math.sin(self.trip / 0.34 * math.pi)
        self.body.be(self.x, GROUND - 34 - up, lean - (7 if pose == "leap" else 0), pose, flies=self.v > 330)
        if self.i >= len(self.spots):
            self.body.y = 268                            # in front of the table, or her head is gone when she runs into it
        if self.i < len(self.goals) and self.until() < -self.room(self.i):
            if self.i < len(self.spots):
                self.miss()
            elif self.x > self.table - 42:               # up to here he can still press
                self.i = len(self.goals)
                self.hits[-2:] = [0, 0]
        if self.i >= len(self.spots) + 1 and self.x > self.table - 30:
            self.bonks()

    def hops(self, dt):
        """Off the board and onto the table, hands first."""
        k = min(1, self.t / self.hop)
        y = GROUND - 40 + (self.y0() - GROUND + 40) * k - 90 * k * (1 - k)
        self.body.be(self.from_x + (self.table - self.from_x) * k, y, 12 + 168 * k ** 1.3, "long", flies=True)
        if k == 1:
            self.goes("pushes")

    def pushes(self, dt):
        self.body.be(self.table + 10 * self.t, self.y0(), 180, "long")
        if self.hits[-1] is None and self.t > self.room(len(self.goals) - 1):
            if self.hits[-2] and self.game.hands():      # he never let go of the board
                self.hits[-1] = THROUGH
                self.holds = True
            else:
                self.hits[-1], self.i = 0, len(self.goals)
        if self.hits[-1] is not None:
            self.takes_off()

    def takes_off(self):
        """How high she flies comes from all of it."""
        game, good = self.game, self.good()
        push = self.hits[-1]
        self.air = (0.8 + 0.8 * good) * self.high if push else 0.62
        self.lowest = GROUND - LOWS["long"] if self.to is None else self.to[1]
        self.highest = (128 - 64 * good * min(1, self.high)) if push else 146
        self.highest = min(self.highest, self.lowest - 6)
        up, down = math.sqrt(max(4, self.y0() - self.highest)), math.sqrt(self.lowest - self.highest)
        self.g = 2 * (up + down) ** 2 / self.air ** 2
        self.up = math.sqrt(2 * self.g * up * up)
        self.turn, self.t, self.body.y = 180, 0, GROUND
        game.sound("whoosh")
        game.burst("dust", (self.table, GROUND - TOP), 12)
        game.shake(2 + 2 * good, 0.15)
        if self.n == 2 and push and self.to is None:
            game.after(0.7, self.sneeze)
        self.goes("flies")
        game.flies(self)

    def sneeze(self):
        """All that chalk."""
        if not self.judge.gone:
            self.judge.say("Achoo!", 1.1)
            self.judge.wiggle()

    def y0(self):
        return GROUND - TOP - (ARMS if self.who == "thor" else HERS)

    def where(self, t):
        return self.table + (self.mat - self.table) * t / self.air, self.y0() - self.up * t + self.g * t * t / 2

    def flies(self, dt):
        """Rolled up as long as he holds. When he lets go she comes round onto her feet and opens up."""
        rolls = self.game.hands() and self.hits[-1] and self.opened < 2     # he can roll up once more when he let go by accident
        self.opened += self.rolled and not rolls
        self.rolled = rolls
        before = int((self.turn + 0.01) // 360)
        left = self.air - self.t
        if rolls:
            self.turn += SPIN * dt
        else:
            past = self.turn % 360
            if 0 < past < 100 and self.turn >= 360:
                self.turn -= min(past, ROUND * dt)
            elif past:
                self.turn += min(360 - past, ROUND * dt)
        if int((self.turn + 0.01) // 360) > before:
            self.flips += 1
            self.game.flipped(self)
        x, y = self.where(min(self.t, self.air))
        if int(self.t * 14) > int((self.t - dt) * 14):  # the chalk stays in the air behind her
            self.game.burst("dust" if self.flips < 3 else "sparks", (x - 6, y), 2)
        level = self.turn % 360 < 1 or self.turn % 360 > 359
        opens = not rolls and level or self.t < 0.07
        self.body.be(x, y, self.turn if not opens or self.t < 0.07 else 0, "long" if opens else "tuck", flies=not opens)
        if self.to is None:
            ok = self.rest() > self.needs() + 0.06
            self.landing.alpha = 0.95 if ok else 0.15
            if ok and self.rest() - self.needs() < 0.55:
                self.landing.alpha = 0.55 + 0.45 * math.sin(self.game.time * 26)
        if self.t >= self.air:
            self.lands(x)

    def lands(self, x):
        self.x = x
        self.end = self.body
        if self.to is not None:
            self.how, self.over = "caught", True
            self.goes("gone")
            return
        off = (self.turn + 180) % 360 - 180
        wrong = abs(off)
        good = self.good()
        stuck = not self.game.hands() and wrong < 1
        self.how = "stuck" if stuck and self.hits[-1] else "steps" if wrong < 50 and self.hits[-1] and not self.game.hands() else "sits"
        self.number = clamp(4.4 + 0.8 * good + self.flips * (0.25 + 0.75 * good) + {"stuck": 0.4, "steps": -0.3, "sits": -2.8}[self.how], 4.0, 9.9)
        if not self.hits[-1]:
            self.number = 4.6
        self.landing.alpha = 0
        self.body.thump(3 if self.how == "sits" else 2)
        self.game.sound("mat")
        self.game.landed(self)
        self.goes({"stuck": "stands", "steps": "steps", "sits": "sits"}[self.how])

    def stands(self, dt):
        """Both arms up."""
        up = "long" if self.who == "thor" else "up"
        self.body.be(self.x, GROUND - LOWS[up] - 3 * max(0, 0.2 - self.t), 0, up if self.t < 0.55 else None)
        self.over = self.t > 0.3

    def steps(self, dt):
        """Not quite straight, so she has to walk it off."""
        k = min(1, self.t / 0.5)
        self.body.be(self.x + 20 * k, GROUND - 34, 18 * (1 - k) * math.sin(self.t * 24), "run%d" % (int(k * 7) % 8) if k < 1 else None)
        self.over = k == 1

    def sits(self, dt):
        """On her bottom, and she slides."""
        k = min(1, self.t / 0.45)
        if self.who == "thor":
            self.body.be(self.x + 26 * k * (2 - k), GROUND - 33, -14 * math.sin(k * math.pi), "sits")
        else:
            self.body.be(self.x + 26 * k * (2 - k), GROUND - 20, -24 * math.sin(k * math.pi) - 6, "tuck")
        if self.t > 0.75:
            self.body.be(self.x + 26, GROUND - 34)
        self.over = self.t > 0.75

    def bonks(self):
        """Right into the table, and then she hangs over it like a towel."""
        self.how, self.number, self.x = "towel", 4.0, self.table
        game = self.game
        game.sound("bonk")
        game.burst("stars", (self.table - 16, GROUND - TOP), 10)
        game.burst("dust", (self.table, GROUND - TOP), 14)
        game.shake(5, 0.25)
        self.horse.wiggle()
        self.goes("hangs")
        game.landed(self)

    def hangs(self, dt):
        self.body.be(self.table - 4, GROUND - TOP - 14 + 3 * math.sin(self.t * 25) * max(0, 0.4 - self.t), 98 + 5 * math.sin(self.t * 5), "long")
        self.over = self.t > 0.7
        if self.over:
            self.body.y = GROUND

    def gone(self, dt):
        """Somebody else has him now."""
