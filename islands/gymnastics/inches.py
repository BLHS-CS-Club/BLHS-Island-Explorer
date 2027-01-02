"""Year two. The meet against Sumner is on a ship, there's a storm, and he's on the beam, which is four inches wide."""
import math
import random

from minigame import Actor, KeyPlate, Words, clamp, people, pictures

from hall import Hall
from ship import FLOOR, ROOF, Loose, Ship, put

people("judge-woman-green")
pictures("inches_glow.png", 320, 320, "inches_glow", whole=True)
pictures("inches_cone.png", 150, 250, "inches_cone", whole=True)

UP, SLOPE, PUSH, DRAG, STEADY, FALLS = 1.9, 2.7, 190, 2.1, 4.2, 40            # what tips him, what the ship does to him, what he can do, and when it's too late
OURS, SUMNER = ("team_braids", "team_curls", "team_red_braids"), ("sumner_one", "sumner_two", "sumner_three")
CLOUDS = 1006                                          # how wide the sky is until it starts again
WORTH = 0, 0.5, 2.1, 3.1                                       # what a second of every pose counts
GOLD = "#ffd23f"
DARK = "#12232b"
LEANS = 18                                               # the arrow keys alone never lean him further than this, only a wave does
SIDE = {-1: "left", 1: "right"}
STARS = 5.0, 8.8, 9.9


def eased(k):
    k = clamp(k, 0, 1)
    return k * k * (3 - 2 * k)


class Wave:
    """It comes up next to the ship, so you have a moment to lean, and then it hits her and pushes her over."""
    LEAD = 1.4

    def __init__(self, game, side, high, long):
        self.game, self.side, self.high, self.long, self.t, self.hit = game, side, high, long, 0, False
        self.LEAD = game.warning()
        self.body = Actor("inches_wave", 320, 6, layer="floor", flip=side > 0, shadow=False)
        self.spray = Actor("inches_spray", 320, 7, layer="floor", joint="bottom", flip=side < 0, shadow=False, alpha=0)
        self.step(0)

    def roll(self):
        k = (self.t - self.LEAD) / self.long
        return -self.side * self.high * math.sin(math.pi * k ** 0.8) ** 2 if 0 < k < 1 else 0

    def step(self, dt):
        """True once she's over it."""
        self.t += dt
        late = self.t - self.LEAD
        up = eased(self.t / self.LEAD) if late < 0 else 1 - eased(late / 1.1)
        tall = (70 + min(118, self.high * 6)) * up
        put(self.body, 320 + self.side * (264 - 22 * up), 488 - tall)
        if late >= 0 and not self.hit:
            self.hit = True
            self.game.crashes(self)
        if self.hit:
            self.spray.scale = min(1, 0.4 + late * 2.4) * min(1, 0.5 + self.high / 30)
            self.spray.alpha = clamp(1.5 - late * 2, 0, 1)
            put(self.spray, 320 + self.side * 205, 300 + 60 * late)
        return late > max(1.2, self.long)

    def remove(self):
        self.body.remove()
        self.spray.remove()


class Balance:
    """Thor. tilt is how many degrees he leans, and fast is how fast he tips."""

    def __init__(self, game, ship):
        self.game, self.ship, self.thor = game, ship, Actor("thor", 320, 290, joint="bottom", face="south", shadow=False)
        self.tilt, self.fast, self.side, self.by_mouse = 3, 0, 0, False
        self.state, self.t, self.pose, self.falls, self.safe = "on", 0, 0, 0, True
        self.help = 1 - 0.13 * min(3, game.lost_rounds)   # it gets easier for somebody who falls a lot, and after a lost round
        self.turned = 0                                # how far he has flipped when he jumps off
        self.push = 0                                  # a gull on his head, or the ship while she goes over

    def leans_to(self):
        """An arrow key, or the side the mouse is on, whichever he used last."""
        game = self.game
        if game.arrows[0]:
            self.by_mouse = False
            return game.arrows[0]
        if game.mouse_moved:
            self.by_mouse = True
        if not self.by_mouse or not game.mouse:
            return 0
        far = clamp((game.mouse[0] - self.ship.x) / 80, -1, 1)
        return far if abs(far) > 0.12 else 0

    def update(self, dt):
        self.t += dt
        if self.state == "on":
            self.tips(dt)
        elif self.state == "down":
            self.climbs(dt)
        elif self.state == "hangs":
            self.hangs()

    def hangs(self):
        """While she turns there's nowhere to fall, so he hangs from the beam for a second and pulls himself up."""
        x, y = self.ship.stand()
        self.thor.play("swing", 0.07, stay=True)
        up = eased((self.t - 0.7) / 0.35)
        put(self.thor, x, y + 74 * (1 - up), 14 * self.to * math.sin(self.t * 7) * (1 - up))
        if self.t > 1.05:
            self.state, self.tilt, self.fast = "on", random.choice((-3, 3)), 0
            self.thor.stop()

    def tips(self, dt):
        ship, wild = self.ship, (1, 1.6, 2.2, 2.9)[self.pose] * self.help
        self.side = self.leans_to()
        push, falls = self.side * PUSH, UP * wild * self.tilt
        far = self.side * self.tilt
        if far > 0:
            push *= 0.45 * clamp(1 - far / LEANS, 0, 1)
            if not self.pose and far > LEANS * 0.7:
                falls = -self.side * clamp(far - LEANS, 0, 6) - 5 * self.fast   # whoever holds the key a moment too long is still up there
        self.fast += (falls + SLOPE * ship.tips + push + self.push) * dt
        self.fast += (random.random() + random.random() - 1) * 7 * wild
        # the less you push, the more he steadies himself
        self.fast -= self.fast * (STEADY + (DRAG - STEADY) * abs(self.side)) * dt
        self.tilt += self.fast * dt
        if self.safe and abs(self.tilt) > 24:
            self.tilt, self.fast = clamp(self.tilt, -24, 24), 0
        x, y = ship.stand()
        put(self.thor, x, y + 1, self.tilt + (math.sin(self.t * 44) * (self.pose - 1) * 0.8 if self.pose > 1 else 0))
        if abs(self.tilt) > FALLS:
            self.state, self.t, self.to = "hangs" if ship.over else "down", 0, 1 if self.tilt > 0 else -1
            self.falls += 1
            self.help = max(0.55, self.help - 0.06)
            self.game.fell()
        else:
            self.looks()

    def looks(self):
        """One leg up, then a handstand, then a split up there."""
        thor = self.thor
        if self.pose == 0:
            if abs(self.tilt) > 15 or self.ship.over and abs(self.ship.tips) > 3:
                thor.play("balance", 0.07, stay=True)
            elif thor.playing:
                thor.stop()
        else:
            thor.play(("balance", "handstand", "split")[self.pose - 1], (0.07, 0.3, 0.25)[self.pose - 1], stay=True)

    def climbs(self, dt):
        """Down on the mat next to the beam, and back up as if nothing happened."""
        t, ship, thor = self.t, self.ship, self.thor
        x0, y0 = ship.stand()
        side = clamp(self.to * 62, ship.left + 24, ship.right - 24)
        x1, y1 = ship.x + side, ship.y + ship.under(side)[0] + 6
        if t < 0.42:
            k = t / 0.42
            put(thor, x0 + (x1 - x0) * k, y0 + (y1 - 20 - y0) * k * k, self.to * (FALLS + 120 * k))
            thor.play("balance", 0.07, stay=True)
        elif t < 1.1:
            if thor.playing != "tuck":
                thor.play("tuck", 0.07, stay=True)
                thor.thump(3)
            put(thor, x1, y1, self.to * (8 * math.sin(t * 16) * (1.1 - t)))
        elif t < 1.6:
            k = (t - 1.1) / 0.5
            thor.play("swing", 0.07, stay=True)
            put(thor, x1 + (x0 - x1) * k, y1 + (y0 - y1) * k - 190 * k * (1 - k), 0)
        else:
            self.state, self.tilt, self.fast, self.t = "on", random.choice((-3, 3)), 0, 0
            thor.stop()


class Gull:
    """It comes in out of the storm and sits down on his head. It pulls him to one side, and only a handstand gets rid of it."""

    def __init__(self, game):
        self.game, self.t, self.state, self.side = game, 0, "comes", random.choice((-1, 1))
        self.body = Actor("inches_gull_up", -60, 291, joint="bottom", shadow=False, flip=True)
        game.sound("gull")

    def head(self):
        him, a = self.game.him, math.radians(self.game.him.tilt)
        x, y = him.ship.stand()
        return x + 62 * math.sin(a), y - 62 * math.cos(a)

    def flaps(self):
        self.body.picture = "inches_gull_up" if int(self.t * 6) % 2 else "inches_gull_down"

    def step(self, dt):
        """True once it's gone."""
        self.t += dt
        him, (x, y) = self.game.him, self.head()
        if self.state == "comes":
            self.flaps()
            k = eased(self.t / 1.4)
            put(self.body, -60 + (x + 60) * k, 60 + (y - 60) * k - 40 * math.sin(math.pi * k), -8)
            if self.t > 1.4:
                self.state, self.t = "sits", 0
                self.game.sound("gull")
                self.game.tells("Hold Space! Handstands scare the gull!")
        elif self.state == "sits":
            pulls = self.t % 1.4 < 0.8
            self.body.picture, self.body.flip = "inches_gull_flaps" if pulls else "inches_gull", self.side > 0
            him.push = self.side * (62 if pulls else 20)
            put(self.body, x, y, him.tilt)
            if self.t > 1.5 and (him.pose > 1 or him.state != "on"):
                self.goes()
        else:
            self.flaps()
            k = self.t / 1.6
            put(self.body, self.x + (740 - self.x) * k, self.y - 150 * k * k, -10)
        return self.state == "goes" and self.t > 1.7

    def goes(self):
        self.x, self.y = self.head()
        self.state, self.t, self.game.him.push, self.body.flip = "goes", 0, 0, True
        self.game.sound("gull")
        self.game.tells_again()


class FourInches(Hall):
    title = "Four Inches"
    how = "Lean toward every wave. When it's calm, hold Space for a pose. A long pose counts more, and a 10 is the most."
    controls = [("left right", "lean"), ("space", "hold a pose"), ("mouse", "lean, press for a pose")]
    arrows_by = "mouse"
    goals = ("Get a 5.0", "Get an 8.8", "Get a 9.9")
    school = "A real beam is four inches wide, and ten points are the most you can get."
    scene = "inches_sky"
    sounds_like = "sea"
    worth = 29

    def start(self):
        lost = min(3, self.lost_rounds)
        self.worth = 29 - 5 * lost                     # after a lost round every pose counts more
        self.paints_the_sea()
        self.ship = Ship(self)
        self.ship.tips = 0
        self.fills_the_ship()
        self.him = Balance(self, self.ship)
        self.thor = self.him.thor
        self.plus, self.popped = Words("", 380, 100, size=2, plate=True, alpha=0), 0
        self.twice = Words("x2", 330, 230, size=2, color=GOLD, plate=True, alpha=0)
        self.waves, self.held_for, self.open, self.banked = [], 0, 0, 0
        self.tip, self.need, self.need_at, self.hints = KeyPlate("left", "Lean", self.thor, -72), None, 0, False
        self.tip.show()
        self.news, self.news_ends, self.storm, self.oops, self.turning, self.teaches = None, 0, False, -9, None, None
        self.level_sea, self.sea, self.wild, self.rocks, self.big = 292, 292, 1 - 0.12 * lost, -9, None
        self.line, self.lamp_on, self.wants_a_pose, self.ends = "Lean toward the wave!", False, False, False
        # everybody is where they belong before the first second, because that's what's behind the 3, 2, 1
        for _ in range(3):
            self.update(1 / 60)

    # ---- what's outside

    def paints_the_sea(self):
        def far(name, order, x=320, y=342, **more):
            one = Actor(name, x, order, layer="floor", joint="bottom", shadow=False, **more)
            put(one, x, y)
            return one
        self.night = far("inches_night", 1, alpha=0, flip=True)       # the mountain and the moon are on the right, she drifts to the left
        put(self.night, 443, 342)
        self.clouds = [far("inches_clouds", 2, 1000 * i, 336) for i in (0, 1)]
        self.bolt = far("inches_bolt0", 3, 120, 250, alpha=0)
        self.back = far("inches_sea", 4)
        self.deep = far("inches_deep", 5)
        self.whale = far("inches_whale", 5, 900, 200, alpha=0)
        # more rows of waves in front of it. they hide where the water starts when it goes up and down
        self.rows = [far("inches_sea", 6.2 + i / 5) for i in range(3)]
        self.rain = [far("inches_rain", 8, 320, 300 * i) for i in (0, 1)]
        self.front = Actor("inches_sea", 320, 300, layer="air", joint="bottom", shadow=False)
        # what's under water in front of the ship while she comes up again
        self.veil = Actor("inches_veil", 320, 299, layer="air", joint="bottom", shadow=False, alpha=0)

    def flows(self, dt):
        t = self.time
        self.sea += (self.level_sea - self.sea) * min(1, 3.2 * dt)
        rough = self.wild
        put(self.back, 320 + 20 * math.sin(t * 0.7), self.sea + 34 + 4 * rough * math.sin(t * 1.7))
        near = max(self.sea, 292) if self.veil.alpha == 0 else self.sea
        x, y = 320 - 22 * math.sin(t * 0.9), near + 66 + 3 * rough * math.sin(t * 2.1 + 1)
        put(self.front, x, y)
        put(self.veil, x, y + 380)
        put(self.deep, 320, self.sea + 400)
        for i, row in enumerate(self.rows):
            put(row, 320 + (150, -120, 60)[i] + 18 * math.sin(t * 0.8 + 2 * i), self.sea + 48 + 30 * i + 3 * rough * math.sin(t * 1.9 + 2 * i))
            row.alpha = 1 if self.sea > 0 else 0
        for i, cloud in enumerate(self.clouds):
            put(cloud, (CLOUDS * i + 400 + t * 12) % (2 * CLOUDS) - CLOUDS / 2 - 100, 340)
        self.whale.angle = 3 * math.sin(t * 1.4)
        for i, sheet in enumerate(self.rain):
            put(sheet, 320 - (t * 90) % 40, (t * 430 + 300 * i) % 600)

    def fills_the_ship(self):
        ship = self.ship
        self.ours = [Loose(ship, who, -128 + 31 * i, walks=True) for i, who in enumerate(OURS)]
        self.others = [Loose(ship, who, 74 + 27 * i, walks=True) for i, who in enumerate(SUMNER)]
        self.table = Loose(ship, "inches_table", 40, lane=1, wide=56, grip=90, drag=0.5, pace=0)
        self.table.low = 0
        self.judge = Actor("judge-woman-green", 380, 234, joint="bottom", face="south", shadow=False)
        self.cat = Loose(ship, "cat-asleep", -34, lane=1, wide=30, grip=6, drag=1.2, pace=0)
        self.sock = Loose(ship, "inches_sock", 26, lane=1, wide=14, grip=5, drag=1.4, pace=0, scale=0.6)
        self.card = Actor("inches_card", 380, 236, joint="bottom", shadow=False, alpha=0)
        self.says_it = Words("", 380, 236, size=2, color="#33261a", alpha=0)
        self.card_up = self.card_for = 0
        self.gull, self.casks = None, []
        self.cone = Actor("inches_cone", 320, 14, layer="floor", joint="top", shadow=False, alpha=0, tint="#a8f08c")

    # ---- the waves

    def warning(self):
        """How long he sees a wave before it's there. It gets shorter in the storm."""
        return 1.9 - 0.4 * clamp(self.time / 60, 0, 1) + 0.15 * min(3, self.lost_rounds)

    def wave(self, side, high, long):
        self.waves.append(Wave(self, side, high, long))
        self.sound("wave")

    def crashes(self, wave):
        self.sound("hull")
        self.sound("splash_big" if wave.high > 13 else "splash")
        self.shake(2 + wave.high / 6, 0.3)
        self.burst("drops", (320 + wave.side * 212, 236), 8 + int(wave.high / 2))

    def weather(self):
        """They get higher and closer together. Late in the storm two of them come right after each other, from both sides."""
        start, last = self.time, 0
        while self.time < 77:
            k = clamp((self.time - start) / 68, 0, 1)
            high, long = (9 + 12 * k + random.uniform(-2, 2)) * self.wild, 2.5 - 0.5 * k
            side = random.choice((-1, 1)) if last < 2 else -self.waves_side
            last = last + 1 if side == getattr(self, "waves_side", 0) else 1
            self.waves_side = side
            self.wave(side, high, long)
            if self.time > 60 and random.random() < 0.5 and not self.lost_rounds:
                yield long * 0.62
                self.wave(-side, high * 0.85, 2)
                long = 2
            yield long + random.uniform(2.9, 4.6) * (1.1 - 0.35 * k) + 0.4 * self.lost_rounds

    # ---- the round

    def play(self):
        yield from self.learns()
        self.hints = self.storm = True
        self.run(self.weather())
        self.run(self.storms())
        self.run(self.chats())
        yield self.until(lambda: self.time > 27)
        self.table.grip, self.table.pace = 2, 40
        self.table.home = 0
        self.tells("Her lamp makes a pose count double!", 7)
        self.sound("crate")
        yield self.until(lambda: self.time > 45)
        yield from self.strikes()
        yield self.until(lambda: self.time > 61)
        self.barrels()
        yield self.until(lambda: self.time > 78 and not self.waves, 28)
        yield from self.goes_over()
        yield from self.jumps_off()

    def tells(self, text, seconds=99):
        """Something new. He reads it whenever there's no wave, for a few seconds or until it's over."""
        self.news, self.news_ends = text, self.time + seconds

    def chats(self):
        """Every wave brings the two teams a little closer together."""
        def close():
            return self.others[0].dx - self.ours[2].dx < 40 and abs(self.ship.roll) < 6
        yield self.until(lambda: abs(self.ship.roll) > 9, 20)
        yield 1
        self.ours[2].say("Sorry!", 1.4)
        yield 1.6
        self.others[0].say("It's okay.", 1.4)
        yield self.until(lambda: self.time > 34)
        self.others[1].say("Is this your sock?", 2)
        yield 2.2
        self.ours[1].say("No.", 1.4)

    def tells_again(self):
        self.news = None

    def next_wave(self):
        """The side the next wave comes from, or 0 when it's calm."""
        for wave in self.waves:
            if wave.t < wave.LEAD + wave.long * 0.65:
                return wave.side
        return 0

    def needs(self):
        """What he has to do right now: -1 or 1 to lean there, 0 for a pose, None for nothing."""
        him, tips = self.him, self.ship.tips
        if him.state != "on" or self.ends or self.wants_a_pose:
            return None
        if self.teaches:
            return self.teaches
        soon = him.tilt + him.fast * 0.3 + tips * 0.3
        # a wave comes first, and only when he leans way too far it's the other key. she only ever turns over one way
        side = 1 if self.ship.over else self.next_wave()
        if side:
            return -side if soon * side > 27 else side
        if abs(soon) > (7 if self.need else 14):
            return -1 if soon > 0 else 1
        return 0

    def shows_key(self):
        """The key he needs next, over his head, and on the side he has to lean to. The line on top says the same."""
        him = self.him
        need = self.needs()
        if need != self.need and (self.time > self.need_at + 0.4 or need is None):
            self.need, self.need_at = need, self.time
        need = self.need
        if need:
            tip = self.hangs_at(72 * need, 23)
            tip.show(SIDE[need], "Lean", now=him.side * need <= 0)
        elif need == 0:
            # the gull sits where the key would be
            tip = self.hangs_at(-88, 23) if self.gull else self.hangs_at(0, -10)
            tip.show("space", "Hold", now=not self.held_for)
            if self.held_for and self.banked > 2:
                tip.show()
        else:
            self.tip.show()
        if not self.storm:
            return
        if self.news and self.time > self.news_ends:
            self.news = None
        if self.turning:
            # the line names the same key as the plate, also when he leans too far
            line = "%s Lean %s!" % (self.turning if need != -1 else "Too far!", SIDE[need or 1])
        elif him.state != "on":
            line = self.why
        elif need and self.next_wave():
            line = ("Too far! Lean %s!" if need != self.next_wave() else "A wave! Let go and lean %s!" if self.held_for else "A wave! Lean %s!") % SIDE[need]
        elif need and not self.held_for:
            line = "You're tipping! Lean %s!" % SIDE[need]
        elif self.news:
            line = self.news
        elif self.held_for > 0.6 or need:
            # in a pose he wobbles left and right all the time. one line for all of it, or nobody could read it
            line = "Keep holding! Lean if an arrow shows!"
        else:
            line = "It's calm! Hold Space for a pose!"
        if line != self.line:
            self.shows_line(line)

    def hangs_at(self, x, y):
        """The key on another side of him is a new one, because the old one would slide across his face."""
        if self.tip.aside != (x, y):
            self.tip.remove()
            self.tip = KeyPlate("left", "", self.thor, x, y)
        return self.tip

    def shows_line(self, *new):
        if new:
            self.line = new[0]
        if self.line:
            more = [star for star in STARS if star > self.number]
            self.call(self.line, ("%.1f, next star at %.1f" % (self.number, more[0]) if more else "%.1f" % self.number) if self.banked or self.storm else None)
        else:
            self.call()

    def learns(self):
        """The first wave can't throw him off, and the first pose can't go wrong."""
        self.shows_line()
        yield 0.5
        self.hints, leaned = True, False
        for side in (-1, 1, -1):
            self.shows_line("A wave! Lean %s, toward it!" % SIDE[side])
            self.wave(side, 10, 2.4)
            self.teaches = side                        # the key and the line stay the same until this wave is all the way gone
            while self.waves:
                leaned = leaned or self.him.side * side > 0
                yield
            if leaned:
                break
        self.storm, self.teaches = True, None
        self.tells("Now it's calm. Hold Space!")
        yield self.until(lambda: self.held_for > 0.9, 12)
        if self.held_for:
            self.tells("Let go, and it counts!")
            yield self.until(lambda: self.banked, 4)
        self.tells_again()
        self.him.safe = False
        self.tells_again()

    def lightning(self):
        """Far away, on one side of the ship or the other."""
        bolt = self.bolt
        bolt.picture = random.choice(("inches_bolt0", "inches_bolt1", "inches_bolt2"))
        put(bolt, random.choice((70, 575)), random.choice((190, 230)))
        for alpha in (1, 0, 0.8, 0):
            bolt.alpha = alpha
            yield 0.1
        yield random.uniform(0.3, 0.9)
        self.sound("thunder")

    def storms(self):
        while self.time < 74:
            yield random.uniform(5, 9)
            yield from self.lightning()

    def strikes(self):
        """This one is close. The lantern on the left goes out, and something flies in."""
        self.run(self.lightning())
        self.shake(5, 0.4)
        self.sound("lamp_out")
        self.ship.lamps[0].on = 0
        yield 0.8
        self.gull = Gull(self)

    def barrels(self):
        for side in (-1, 1):
            one = Loose(self.ship, "inches_barrel", side * 118, lane=2, wide=40, grip=3, drag=0.7, pace=0)
            one.up, one.rises, one.rams = 120, -10, self.rams_the_leg
            self.casks.append(one)
        self.tells("Barrels! Lean when you tip over!", 4)
        self.after(0.75, self.shake, 4)
        self.after(0.75, self.sound, "crate")

    def rams_the_leg(self, barrel, side):
        """It's a thin leg, so he feels it up there."""
        self.him.fast += side * 34
        self.sound("board")
        self.shake(3, 0.2)
        self.burst("dust", (320 + barrel.dx * 0.6, 250), 5)

    # ---- the pose

    def poses(self, dt):
        him = self.him
        if self.ship.over:
            return
        if him.state == "on" and self.hands():
            self.held_for += dt
            pose = 1 if self.held_for < 0.8 else 2 if self.held_for < 1.9 else 3
            if pose != him.pose:
                him.pose = pose
                self.poses_on(pose)
            if self.held_for > 0.5:
                self.open += WORTH[him.pose] * (2 if self.lamp_on else 1) * dt
                if him.safe:
                    self.open = min(2, self.open)
            text = self.gains(self.open)
            if text != self.plus.text:
                self.plus.text, self.plus.color = text, GOLD if len(text) < 5 else "#ffffff"
                if len(text) < 5 and self.time > self.popped + 0.4:
                    self.popped = self.time
                    self.plus.pop(1.3)
        elif self.held_for:
            if self.open > 0.15 and him.state == "on":
                self.banks()
            self.held_for, self.open, him.pose = 0, 0, 0
        self.plus.alpha = 1 if self.open > 0.05 else 0
        if self.time < self.oops and not self.open:
            self.plus.text, self.plus.color, self.plus.alpha = "No points!", "#ffa08c", 1
            put(self.plus, 320, 124)
            return
        put(self.plus, self.thor.x + (62 if self.thor.x < 400 else -62), max(66, self.thor.y - self.thor.z - 46) + 32)     # lower than the arrow

    def poses_on(self, pose):
        """The next pose is harder, and it counts more."""
        if pose > 1:
            self.plus.pop(1.5)
            self.burst("dust", (self.thor.x, self.thor.y - self.thor.z - 4), 6)
            self.sound("chalk")
        if pose == 3:
            self.cheer(self.ours, 0.8)

    def banks(self):
        """He stood it, so it's his."""
        self.banked += 1
        text = self.gains(self.open)
        self.count(self.open)
        self.lands(text, (self.thor.x - 62 * self.need if self.need else self.plus.x, 150))       # never where the arrow is, or it lands on his face
        self.sound("stamp")
        self.card_for = 1.6
        self.shows_line()

    def lands(self, text, at):
        """That one is his."""
        self.float(text, at, "good")
        self.burst("stars", at, 5 + int(self.open * 2))
        self.sound("right")

    def out_of_ten(self, raw):
        """The closer it gets to a ten, the slower it goes up."""
        return 10 * (1 - math.exp(-raw / self.worth))

    def gains(self, much):
        """What a pose really does to the number on her card. One digit when the card goes up, two when it doesn't yet."""
        more = int(10 * self.out_of_ten(self.raw + much)) / 10 - self.number
        return "+%.1f" % more if more > 0.05 else "+%.2f" % max(0.01, self.out_of_ten(self.raw + much) - self.out_of_ten(self.raw))

    def count(self, much):
        self.raw = max(0, self.raw + much)
        self.number = int(10 * self.out_of_ten(self.raw)) / 10
        for i, star in enumerate(STARS):
            if self.number >= star:
                self.earn(i + 1)

    def fell(self):
        self.sound("gasp")
        self.why = "You fell! Lean when an arrow shows!"
        if self.open > 0.3:
            self.oops = self.time + 1.5
            self.why = "You fell! Let go sooner next time!"
        self.wild = max(0.75, self.wild - 0.08)

    # ---- the end

    def goes_over(self):
        """A wave that's higher than the ship. She turns all the way around, and for two seconds she stands on her head."""
        ship, him = self.ship, self.him
        if self.gull and self.gull.state != "goes":
            self.gull.goes()
        self.tells("A giant wave! One more pose, quick!")
        shaky, him.help = him.help, him.help * 0.5     # he stands still right before it hits, so there's really time for a pose
        self.wild, self.level_sea = 0.3, 316
        self.ours[2].say("What is that?", 2)
        yield 1
        big = Actor("inches_wave", 760, 6, layer="floor", joint="bottom", flip=True, shadow=False)
        self.big = big
        self.level_sea = 214
        self.sound("wash")
        self.shake(3, 2)
        for step in range(126):
            k = eased(step / 118)
            put(big, 760 - 236 * k, 520 - 316 * k)
            yield
        # it breaks, and nobody sees anything for a moment
        him.help = shaky
        self.sound("splash_big")
        self.sound("hull")
        self.shake(9, 0.6)
        if self.open > 0.15:
            self.open = min(self.open, 6)              # he didn't let go himself, so somebody who only ever holds Space gets no star for it
            self.banks()
        self.held_for, self.open, him.pose, self.plus.alpha = 0, 0, 0, 0
        self.card_for = self.card_up = 0                # she has other things to do now
        ship.over = True
        self.run(self.sweeps())
        self.turning, self.need_at = "She's going over!", -9
        yield from self.turns(0, 3.4)
        self.turning, self.storm, self.news = None, False, None
        self.shows_line(None)
        yield from self.on_her_head()
        self.turning, self.storm = "She's coming up!", True
        yield from self.turns(-180, 3.4)
        self.turning, self.storm = None, False
        self.shows_line(None)
        ship.over, ship.roll, ship.tips, him.push = False, 0, 0, 0
        ship.lamps[0].on = 1
        self.cat.picture = "cat-asleep"
        self.rocks = self.time

    def sweeps(self):
        """The foam goes over everything, and behind it we're deep under the sea."""
        foam = Actor("inches_foam", 951, 330, layer="air", joint="bottom", shadow=False)
        for step in range(30):
            foam.x -= 46
            if step == 13:
                self.big.remove()
                for thing in self.rain + self.clouds:
                    thing.alpha = 0
                self.night.alpha = 1
                self.cat.picture = "cat"
                self.sea = self.level_sea = -58
                self.front.alpha = 0
            yield
        foam.remove()
        yield 0.5
        self.whale.alpha = 1
        for step in range(356):
            put(self.whale, 880 - 3.2 * step, 236 + 10 * math.sin(step / 40))
            yield
        self.whale.alpha = 0

    def turns(self, start, seconds):
        """Half a turn. It drags him to one side the whole time, like a wave that doesn't end."""
        ship, t = self.ship, 0
        while t < seconds:
            t += 1 / 60
            k = t / seconds
            ship.roll = start - 180 * (k - math.sin(2 * math.pi * k) / (2 * math.pi))
            ship.tips = -0.21 * 180 / seconds * (1 - math.cos(2 * math.pi * k))
            if start and k > 0.42 and self.level_sea < 0:
                self.level_sea, self.veil.alpha = 292, 1
                self.sound("wash")
            yield

    def on_her_head(self):
        """Everything stops. Whoever stands on his hands now is the only one in here who's the right way up."""
        ship, him = self.ship, self.him
        ship.roll, ship.tips = -180, 0
        sign = Words("[space] HANDSTAND!", 320, 44, size=2, plate=True)
        held, done, t = 0, False, 0
        self.wants_a_pose = True
        while t < 3:
            t += 1 / 60
            if him.state == "on" and self.hands():
                held += 1 / 60
                him.pose = 2 if held < 0.45 else 3
            else:
                held, him.pose = 0, 0
            if held > 0.8 and not done:
                done = True
                # nobody else can do this, so her number always goes up for it
                much = max(4, 0.01 - self.worth * math.log(max(0.005, 0.99 - self.number / 10)) - self.raw)
                text = self.gains(much)
                self.count(much)
                self.banked += 1
                self.lands(text, (258, 160))
                self.others[1].say("You're the only one who's standing right!", 2.2)
            yield
        him.pose, self.wants_a_pose = 0, False
        sign.remove()

    def jumps_off(self):
        """The storm is over, and he only has to get down. As many flips as he holds it."""
        him, thor = self.him, self.thor
        self.table.home, self.ends = 44, True
        for one, home in zip(self.casks + [self.cat], (-134, 134, -62)):
            one.home, one.pace, one.grip = home, 90, 9
        yield 1.4
        self.line = "Hold Space to flip off the beam!"
        self.shows_line()
        key = Words("[space]", 320, 78, size=2, plate=True)
        self.wants_a_pose = True
        yield self.until(lambda: self.hands() and him.state == "on", 7)
        key.remove()
        him.state, him.pose = "off", 0
        x0, y0 = self.ship.stand()
        x1, y1 = self.ship.x - 24, self.ship.y + FLOOR + 14
        self.sound("whoosh")
        turned, t, open_ = 0, 0, False
        while t < 1.45:
            t += 1 / 60
            k = t / 1.45
            open_ = open_ or (t > 0.2 and not self.hands()) or k > 0.86
            if not open_:
                turned += 660 / 60
                him.turned = turned
            elif turned % 360 > 12:
                turned += min(660 / 60, 360 - turned % 360)
            thor.play("swing" if t < 0.1 or open_ and turned % 360 < 12 else "tuck", 0.05, stay=True)
            middle = y0 - 40 + (y1 - 34 - y0 + 40) * k - 330 * k * (1 - k)
            self.turned_around(x0 + (x1 - x0) * k, middle, turned)
            yield
        flips, clean = round(turned / 360), turned % 360 < 20 or turned % 360 > 340
        put(thor, x1, y1, 0)
        thor.thump(5)
        self.sound("mat")
        self.burst("dust", (x1, y1), 14)
        self.count(flips if clean else flips * 0.5)
        self.float("%d flip%s" % (flips, "" if flips == 1 else "s"), (x1, 120), "good")
        thor.play("cheers" if clean else "sits", 0.05, stay=True)
        self.call()
        self.run(self.drifts())
        yield 0.8
        thor.stop()
        # nobody says a word until she holds it up
        self.card_for = 9
        self.sound("banner")
        yield 0.35
        self.card.pop(1.4)
        self.cheer(self.ours, 2)
        self.cheer(self.others, 2)
        self.burst("confetti", (320, 90), 26)
        self.call("The judge gives you %s %.1f!" % ("an" if int(self.number) == 8 else "a", self.number))
        thor.play("cheers", 0.05, stay=True)
        for _ in range(3):
            thor.hop(16)
            yield 0.7
        thor.stop()
        self.card_for = 0
        yield 0.3
        self.judge.say("And that's my sock.", 1.8)
        yield 1.5
        self.finish("%s %.1f!" % ("An" if int(self.number) == 8 else "A", self.number))

    def drifts(self):
        """The storm is over and she slides a little to the side, so he and his team stand next to the card with the stars and not behind it."""
        x0 = self.ship.x
        for step in range(1, 201):
            self.ship.x = x0 - 106 * eased(step / 200)
            self.thor.x = self.ship.x - 24
            yield

    def turned_around(self, x, y, turn):
        """In the air he turns around his middle and not around his feet."""
        low = 21 if self.thor.playing == "tuck" else 40
        a = math.radians(turn)
        put(self.thor, x - low * math.sin(a), y + low * math.cos(a), turn)

    # ---- sixty times a second

    def update(self, dt):
        ship, him = self.ship, self.him
        if self.gull and self.gull.step(dt):
            self.gull.body.remove()
            self.gull = None
        for wave in self.waves[:]:
            if wave.step(dt):
                wave.remove()
                self.waves.remove(wave)
        if not ship.over:
            ship.tips = 1.2 * math.sin(self.time * 1.9) + sum([wave.roll() for wave in self.waves])
            late = self.time - self.rocks
            if late < 5:
                ship.tips += 9 * math.exp(-late * 1.1) * math.sin(late * 5)
            ship.roll = ship.tips
        ship.update(dt)
        self.flows(dt)
        him.update(dt)
        self.lamp_on = self.table.grip < 90 and abs(self.table.dx) < 46 and not ship.over
        self.poses(dt)
        if self.hints:
            self.shows_key()
        table = self.table
        put(self.judge, table.x - 12, table.y - table.z - 9, table.angle * 0.5)
        self.holds_it_up(dt)
        put(self.cone, table.x + 10, table.y - table.z - 74, 180)
        self.cone.alpha += ((0.5 if self.lamp_on else 0) - self.cone.alpha) * min(1, 6 * dt)
        put(self.twice, him.thor.x + (-66 if him.thor.x < 400 else 66), max(66, him.thor.y - him.thor.z - 46) + 32)       # right under what he gets for the pose
        self.twice.alpha = 0 if self.ends or him.state != "on" else self.cone.alpha * 2

    def holds_it_up(self, dt):
        """The judge has a card with his number on it."""
        self.card_for -= dt
        self.card_up = clamp(self.card_up + (6 if self.card_for > 0 else -6) * dt, 0, 1)
        judge = self.judge
        x, y = judge.x - 27, judge.y - judge.z - 22 - (60 if self.ends else 34) * eased(self.card_up)     # in the end he stands right in front of it
        put(self.card, x, y)
        put(self.says_it, x, y - 6)
        self.card.alpha = self.says_it.alpha = 1 if self.card_up > 0.3 else 0
        self.says_it.text = "%.1f" % self.number

    def demo(self):
        yield 1.2
        yield self.hold("left", 2)
        yield 2.4
        yield self.hold("space", 2.6)
        yield 1.5
