"""The second half of Saturday: the blue floor that throws him up, the beam where the parrots sit down on him, and the team that catches him."""
import math
import random

from minigame import clamp

from parrots import hand
from vault import GROUND, LOWS, ROUND, SLOW, SPIN

FLOOR, HALF = 340, 215                                  # from the last bar to the middle of the blue floor, and how far that goes to each side
JUMPS = ((1.6, 150, 1), (1.9, 214, 2), (2.6, 390, 4))                 # up from the floor: how long, how high, how many flips. the last one goes out at the top
MOVES = ((), (), (0.65,), (0.7, 1.4))                   # when the light goes on while he's up there
WIDE_LIGHT, STEERS = (50, 50, 34, 20), 190              # how far the light goes to each side, smaller every time, and how fast he moves up there
EASY_LIGHT = (50, 50, 48, 46)                           # and after a lost round
SIDE = {-1: "left", 1: "right"}
BEAM, BEAM_HIGH, OFF = 330, 97, 176                     # from the middle of the floor to the beam, how high that is, and how far away he comes down again
UP, PUSH, DRAG, TOO_FAR = 2.8, 185, 1.7, 44             # how he tips on the beam: by himself, by the key, and when it's over
BIRD, SITS = 86, 1.9                                    # how much a parrot pulls, and how long it stays
FALL = 1.35                                             # how long he's in the air when he jumps off, and we see it slower than that
FOOT = 8                                                # how far his foot is from the middle of the picture where he balances
HANDS = 84                                              # how high the team catches him at the end


class Landings:

    # ---- the floor

    def touches(self):
        """Down on the blue floor, and it throws him up again, higher every time."""
        game = self.game
        good = abs(self.x - self.light) < self.wide[self.jumps]
        if self.jumps == 0:
            self.vault.remove()                          # when he fell off the bars it's still there
            self.rests = game.mouse and game.mouse[0] - game.camera
        self.body.thump(1.5 + 0.7 * self.jumps)
        if good:
            game.sound("spring")
            game.burst("sparks", (self.x, GROUND), 8 + 5 * self.jumps)
            game.good_landing(self)
        else:
            self.good[2] = False
            game.sound("mat")
            game.reads("Next to the light counts as a fall", self.x, 76 if self.jumps == 3 else 150)
        self.miss = not good
        if self.jumps == 3:
            self.done(2)
            self.flight((self.beam, GROUND - BEAM_HIGH - LOWS["balance"], 0), 1.45, 46, 2 if good else 1, "beam")
            return
        self.air, self.high, self.turns = JUMPS[self.jumps]
        self.moved = 0
        self.light_goes((66, 88) if self.jumps == 0 else (118, 146))      # the first one is for finding out how it works
        self.jumps += 1
        self.goes("bounces")

    def light_goes(self, far):
        """The sun is on another spot of the floor now."""
        way = random.choice((-1, 1))
        if not -HALF + 56 < self.light - self.floor + way * far[1] < HALF - 56:
            way = -way
        self.light += way * random.randint(*far)

    def bounces(self, dt):
        """Up from the springs. Left and right take him to the light."""
        self.x = clamp(self.x + self.side() * STEERS * (0.8 if self.game.by_mouse else 1) * dt, self.floor - HALF, self.floor + HALF)
        k, left = self.t / self.air, self.air - self.t
        self.y = GROUND - LOWS["long"] - self.high * 4 * k * (1 - k)
        if self.moved < len(MOVES[self.jumps]) and self.t > MOVES[self.jumps][self.moved]:
            self.moved += 1                              # and the third time nobody can see him, so he has to look where his shadow is
            self.light_goes((64, 84) if self.jumps == 2 else (84, 112))
        opens = self.t < 0.08 or left < 0.15
        angle = 0 if opens else 360 * self.turns * (self.t - 0.08) / (self.air - 0.23)
        if self.miss and self.t < 0.3:                   # he sat down, so he comes up crooked
            angle, opens = -50 + 160 * self.t, False
        self.body.be(self.x, self.y, angle, "long" if opens else "tuck", flies=not opens)
        self.angle = 0
        off, near = self.light - self.x, max(14, self.wide[self.jumps] * 0.6)
        self.needs_arrow(-1 if off < -near else 1 if off > near else 0, dt)
        if self.need:                                    # when he's out of the picture it hangs over his shadow
            word = ("Move " if self.game.by_mouse else "") + SIDE[self.need]
            far = 112 if self.game.by_mouse else 84
            self.arrow(word[0].upper() + word[1:], self.x + far * self.need, max(80, self.y + 8) if self.y > 40 else GROUND - 40)
        if left <= 0:
            self.y = GROUND - LOWS["long"]
            self.touches()

    def needs_arrow(self, way, dt):
        """-1 is left, 1 is right, and 0 is that he's fine."""
        self.need = way
        self.calm = 0 if way else self.calm + dt

    def arrow(self, word, x, y):
        """The arrow he needs, on the side where it takes him."""
        self.tip.x, self.tip.y = x, y
        self.key = "mouse" if self.game.by_mouse else SIDE[self.need], word, True

    def shine(self, dt):
        """The sun through the glass, on the spot where he has to land, and his shadow."""
        on = self.part == "bounces" or self.part == "flies" and self.then == "floor"
        for one, much in ((self.ray, 0.75), (self.spot, 0.95)):
            one.alpha += ((much if on else 0) - one.alpha) * min(1, dt * 8)
            one.x += (self.light - one.x) * min(1, dt * 9)
        self.spot.scale += (self.wide[self.jumps] / 50 - self.spot.scale) * min(1, dt * 9)
        up = clamp((GROUND - LOWS["long"] - self.y) / 330, 0, 1)
        self.shade.x, self.shade.scale = self.x, 0.62 - 0.22 * up
        self.shade.alpha += ((0.8 if on else 0) - self.shade.alpha) * min(1, dt * 10)

    # ---- the beam

    def on_beam(self):
        """Four inches, and nobody in the whole hall breathes."""
        self.x, self.y, self.angle = self.beam, GROUND - BEAM_HIGH - LOWS["balance"], 0
        self.w = random.choice((-7, 7))
        self.v, self.first = self.w * 2, random.choice((-1, 1))
        self.pulls, self.beat, self.free, self.need = 0, 0, False, 0
        self.rests = self.game.mouse and self.game.mouse[0] - self.game.camera
        self.game.sound("grab")
        self.game.burst("dust", (self.beam, GROUND - BEAM_HIGH), 8)
        self.game.quiet()
        self.goes("tips")

    def comes(self, bird, side, seconds, high):
        """A parrot flies to one of his paws."""
        bird.goes(lambda: hand(self.body, side, self.w), seconds, high)
        self.game.sound("flap")

    def visits(self):
        """One parrot on one paw, then on the other one. The second one comes too, the first one leaves again, and in the end both are there."""
        one, two = self.birds
        sat = self.t - self.since if self.beat else self.t
        if self.beat == 0 and sat > 0.1:
            self.comes(one, self.first, 0.9, 40)
        elif self.beat in (1, 3) and not one.trip:
            self.lands(one, self.first if self.beat == 1 else -self.first)
        elif self.beat == 2 and sat > SITS:
            self.pulls = 0
            self.comes(one, -self.first, 0.55, 46)
        elif self.beat == 4 and sat > SITS - 0.75:
            self.comes(two, self.first, 0.85, 40)
        elif self.beat == 5 and not two.trip:
            self.lands(two, self.first)
            self.pulls = 0
        elif self.beat == 6 and sat > 0.9:               # one look at him, and off it goes
            self.pulls = self.first
            one.goes(lambda: (self.beam - 90 * self.first, 20), 0.8, 10)
            self.game.sound("squawk")
        elif self.beat == 7 and sat > SITS - 0.4:
            self.comes(one, -self.first, 0.6, 10)
        elif self.beat == 8 and not one.trip:
            self.lands(one, -self.first)
            self.pulls = 0
            self.game.after(0.25, self.may_go)
        elif self.beat == 9 and sat > 4:                 # that's taking too long for the first one
            one.goes(lambda: (self.beam + 300, -60), 1, 20)
            self.pulls, self.free = 3 * self.first, False
        else:
            return
        self.beat, self.since = self.beat + 1, self.t

    def lands(self, bird, side):
        bird.side = self.pulls = side
        self.game.sound("squawk")
        self.game.burst("dust", (bird.x, bird.y - bird.z), 4)

    def may_go(self):
        """One on each side, so he stands still. Now he can jump off."""
        self.free = self.part == "tips"

    def tips(self, dt):
        self.visits()
        side = self.side()
        push = side * PUSH * (0.45 if side * self.w > 0 else 1)
        shaky = (random.random() + random.random() + random.random() - 1.5) * 40              # his knees
        calm = self.beat and not self.pulls              # as long as nobody pulls at him he gets a breath
        hand = 0.6 if self.game.by_mouse else 1          # a mouse gets there later than a key, so he tips slower
        self.v += (UP * self.w * (0.3 if calm else hand) + push + BIRD * (1 + hand) / 2 * self.pulls) * dt + shaky * math.sqrt(dt)
        self.v -= self.v * (5 if calm else DRAG / hand) * dt
        self.w += self.v * dt
        foot = GROUND - BEAM_HIGH
        turned = math.radians(self.w)
        self.x, self.y = self.beam + LOWS["balance"] * math.sin(turned), foot - LOWS["balance"] * math.cos(turned)
        self.body.be(self.x - FOOT * math.cos(turned), self.y - FOOT * math.sin(turned), self.w, "balance")
        self.stand.angle = self.w * 0.03
        for bird in self.birds:
            if bird.side:
                bird.rides(self.body, bird.side, self.w)
        if self.free:
            self.need = 0
            self.tells("Hold", at=(self.beam + 76, foot + 14))
        else:
            tips = self.w + 9 * self.pulls
            self.needs_arrow(-1 if tips > 6 else 1 if tips < -6 else self.need if tips * self.need < -1 else 0, dt)     # it stays until he's up again
            if self.need:
                self.arrow("Lean " + SIDE[self.need], self.beam + 112 * self.need, foot - 30)
        if abs(self.w) > TOO_FAR:
            self.falls(3, "Lean as soon as an arrow shows", 76)
            self.vy, self.angle = -60, self.w
            self.birds_go()
            self.goes("tumbles")

    def birds_go(self):
        """Up they go. One comes back and sits down on the beam, because it's free now."""
        self.need, self.free = 0, False
        self.game.sound("flap")
        one, two = self.birds
        one.goes(lambda: (self.beam, GROUND - BEAM_HIGH + 1), 2.2, 130)
        two.goes(lambda: (self.beam - 420, -70), 1.5, 40)

    # ---- and off

    def jumps_off(self):
        """High up over the beam. Everything he has learned about vaults works here too."""
        self.birds_go()
        self.at, self.turn, self.flips = 0, 0, 0
        self.y0, low, top = GROUND - BEAM_HIGH - LOWS["balance"], GROUND - LOWS["long"], 62
        up, down = math.sqrt(self.y0 - top), math.sqrt(low - top)
        self.g = 2 * (up + down) ** 2 / FALL ** 2
        self.up = math.sqrt(2 * self.g) * up
        self.game.sound("whoosh")
        self.game.burst("dust", (self.beam, GROUND - BEAM_HIGH), 12)
        self.game.slow(FALL / SLOW, on=self.game.peek, speed=0.97)
        self.goes("leaps")

    def rest(self):
        """In how many seconds he's down, counted the way we see it."""
        return (FALL - self.at) / SLOW

    def needs(self):
        """And how long it takes to come round onto his feet once he lets go."""
        past = self.turn % 360
        return 0 if past < 100 else (360 - past) / ROUND / SLOW

    def leaps(self, dt):
        """He rolls up as long as he holds. When he lets go he comes round onto his feet."""
        dt *= SLOW
        self.at += dt
        rolls = self.game.hands() or self.turn < 270     # one flip is always in it
        before = int((self.turn + 0.01) // 360)
        past = self.turn % 360
        if rolls:
            self.turn += SPIN * dt
        elif 0 < past < 100:
            self.turn -= min(past, ROUND * dt)
        elif past:
            self.turn += min(360 - past, ROUND * dt)
        if int((self.turn + 0.01) // 360) > before:
            self.flips += 1
            self.game.flipped(self)
        k = min(1, self.at / FALL)
        self.x, self.y = self.beam - OFF * k, self.y0 - self.up * self.at + self.g * self.at * self.at / 2
        level = self.turn % 360 < 1 or self.turn % 360 > 359
        opens = not rolls and level or self.at < 0.07
        self.body.be(self.x, self.y, 0 if opens else -self.turn, "long" if opens else "tuck", flies=not opens)
        ok = self.rest() > self.needs() + 0.06
        self.mark.alpha = 0.15 if not ok else 0.95 if self.rest() - self.needs() > 0.55 else 0.55 + 0.45 * math.sin(self.game.time * 26)
        lets = rolls and self.rest() - self.needs() < 0.65
        self.tells("Let go" if lets else "Hold", self.game.hands(), now=lets)
        if k == 1:
            self.mark.alpha = 0
            wrong = abs((self.turn + 180) % 360 - 180)
            self.x, self.y, self.angle = self.beam - OFF, GROUND - LOWS["long"], 0
            if self.game.hands() or wrong > 50:
                self.body.thump(3)
                self.falls(3, "Let go a bit sooner")
            else:
                self.body.thump(2)
                self.game.burst("sparks", (self.x, GROUND), 16)
                self.done(3)
            self.goes("over")

    def tumbles(self, dt):
        """Off the beam and onto the mat."""
        self.vy += 620 * dt
        if self.y < GROUND - 21:
            self.y = min(GROUND - 21, self.y + self.vy * dt)
            self.x += (60 if self.w > 0 else -60) * dt
            self.angle += (380 if self.w > 0 else -380) * dt
            if self.y == GROUND - 21:
                self.body.thump(3)
            self.body.be(self.x, self.y, self.angle, "tuck")
        else:
            self.goes("over")

    def over(self, dt):
        """He stands there with both arms up, or he sits there for a moment first."""
        if not self.good[3] and self.t < 0.7:
            self.body.be(self.x, GROUND - LOWS["sits"], 0, "sits")
        elif self.good[3] and self.t < 0.3:
            self.body.be(self.x, GROUND - LOWS["long"], 0, "long")
        else:
            self.body.be(self.x, GROUND - LOWS["cheers"] - 9 * abs(math.sin(self.t * 6)), 0, "cheers")

    # ---- the team has him

    def dives(self, arms):
        """From wherever he is right onto the hands of the team."""
        self.x, self.y, self.angle = self.body.mx, self.body.my, 0
        self.arms = arms
        self.thrown(0.8, 60, 1)

    def thrown(self, seconds, top, turns, then="team"):
        """Up he goes. He comes down on his back on their hands, or on his own feet."""
        self.flight((self.arms, GROUND - HANDS, -90) if then == "team" else (self.arms, GROUND - LOWS["long"], 0), seconds, top, turns, then)

    def caught(self):
        self.game.sound("grab")
        self.goes("lies")

    def lies(self, dt):
        self.body.be(self.x, self.y + self.dip(), -90, "long")

    def dip(self):
        """How far their arms give in when he comes down on them."""
        return 9 * math.sin(math.pi * min(1, self.t / 0.24)) if self.part == "lies" else 0

    def is_done(self):
        self.body.thump(2)
        self.goes("cheers")

    def cheers(self, dt):
        self.body.be(self.x, GROUND - LOWS["cheers"], 0, "cheers")
