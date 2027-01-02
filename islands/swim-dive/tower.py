"""The second year. It's a big meet, so there are eleven dives, and the last one is from the very top."""
import math
import random

from minigame import Actor, KeyPlate, Line, Words, clamp, people, pictures, shuffled

from pool import Pool

SIDE, WATER = 330, 250                          # where he goes into the water, and how high that is on the screen
FLOORS = [330, 460, 600, 760, 920, 1700]        # how high the platforms are
TIMES = [2.8, 3.2, 3.45, 3.85, 4.25, 7.6]       # and how many seconds it takes to come down from there
HANDS, NEAR, SLOWLY = 30, 0.42, 0.42            # his hands touch the water this long before he does, and the last moment before that goes by slowly
FAST, FASTER, SLOW = 340, 60, 90                # how fast he flips when he's rolled up, how much faster every second, and when he's open
TAP, TWIST = 0.17, 0.42                         # a press that short is a twist, and that's how long one takes
# what the dive is called, which way he goes (1 forward, 2 back, 3 reverse, 4 inward), and how many half flips and twists they want.
# without a number it's as many as he likes. in 107 the 1 is forward and the 7 means seven half flips
DIVES = [("Forward", 1, None, 0), ("Back", 2, None, 0), ("Reverse", 3, None, 0), ("Inward", 4, None, 0), ("Twist", 1, None, 1),
         ("Back 2 1/2", 2, 5, 0), ("2 1/2 + 1 twist", 1, 5, 1), ("3 1/2", 1, 7, 0), ("2 1/2 + 2 twists", 1, 5, 2), ("3 1/2 + 1 twist", 1, 7, 1), ("4 1/2 + 3 twists", 1, 9, 3)]
SAYS = ["", "any flips, but backwards", "any flips, back to the tower", "any flips, toward the tower", "any flips, then tap for a twist",
        "2 1/2 flips, backwards", "2 1/2 flips, then 1 twist", "3 1/2 flips", "2 1/2 flips, then 2 twists", "3 1/2 flips, then 1 twist", "4 1/2 flips, then 3 twists"]
JUDGES = people("boy-teal-shirt girl-curls boy-teal-sweater boy-gray-jersey girl-red-braids")
PLACES = [450, 480, 510, 540, 570]              # where the judges stand
AROUND = ("air_long", "air_front", "air_long", "air_back")                      # one twist: his side, his front, the other side, his back
MIDDLE = {"air_front": (23, 50), "air_back": (32, 47)}                          # his tail sticks out there, so the middle of the picture isn't his
FRIENDS = ["fan_towel", "fan_teal_cap", "fan_white_cap", "fan_hoodie", "host_dry"]
pictures("cards.png", 28, 46, ["card%d" % n for n in range(11)], whole=True)
RING = [(math.cos(a * math.pi / 12), 0.42 * math.sin(a * math.pi / 12)) for a in range(25)]          # a circle that lies on the water
AMBER = "#ffc65c"
TOLD = {1: "The best and the worst card don't count.", 2: "At a league meet, five athletes are the judges.",
        5: "That was 205: 2 is back, 5 is five half flips."}
COUNTS = ["ONE!", "TWO!", "THREE!", "FOUR!", "AND A HALF!"]


def flips(halves):
    """5 half flips are two and a half."""
    whole = "" if halves == 1 else str(halves // 2)
    return (whole + (" 1/2" if whole else "1/2")) if halves % 2 else whole


class NoSplash(Pool):
    title = "No Splash"
    how = "Do the dive on the sign, and don't splash. Hold Space to flip, let go to get straight, and press it once more when your hands touch the water."
    controls = [("space", "flip, and press it at the water"), ("click", "does it too")]
    goals = (290, 580, 860)
    school = "Every dive has a number. 107 means forward with seven half flips."
    scene = "evening"
    sounds_like = "pool"
    bounds = (0, 0, 640, 300)

    def start(self):
        self.eye, self.world, self.dip = FLOORS[0] - 96, [], 0                       # the first sign is there before he starts
        self.bay = Actor("bay", 320, 0, layer="floor", shadow=False)
        self.shaft = [Actor("shaft", 94, 3 + i, layer="floor", shadow=False) for i in range(4)]
        self.put(Actor("battlement", 92, 8, layer="floor", shadow=False), 1880)
        self.put(Actor("cove", 320, 9, layer="floor", shadow=False), 0)
        self.put(Actor("below", 320, 10, layer="floor", shadow=False), -204)
        self.put(Actor("below", 320, 262, shadow=False, alpha=0.34), -204)
        self.foam = self.put(Actor("surface", 320, 263, shadow=False), -5)
        self.glow = self.put(Actor(None, SIDE, 12, shines=0), 40)
        self.friends, self.torches = [], []
        for n, high in enumerate(FLOORS):
            self.put(Actor("ledge", 206, 98, shadow=False), high - 24)
            self.torches.append(self.put(Actor("torch", 168, 99, shadow=False, shines=0), high - 8))
            if n < 5:
                self.friends.append(self.put(Actor(FRIENDS[n], 190, 104, shadow=False, face="south-east"), high - 6))
        self.torches += [self.put(Actor("torch", x, 240, shadow=False, shines=0), up) for x, up in ((204, 60), (425, 78), (591, 78))]
        self.judges = [self.put(Actor(who, PLACES[i], 244, shadow=False, face="south-west"), 66) for i, who in enumerate(JUDGES)]
        self.cards, self.notes = [], []
        self.ring, self.goal_ring = Line([], AMBER, 3), Line([], "#fff6d8", 1, alpha=0.8)
        self.touch, self.hands, self.waited, self.flare = 9, None, 0, 0
        self.drift = [Actor("cloud_%d" % (1 + i % 3), random.choice((440, 520, 590)), 270 if i % 2 else 20, shadow=False, alpha=0.5) for i in range(4)]
        self.gulls = [Actor("gull-flap", 420 + 70 * i, 268, shadow=False) for i in range(2)]
        for i, thing in enumerate(self.drift + self.gulls):     # they go by, so you feel how fast he is, and the ones from the top come back at the bottom
            thing.up, thing.way = 140 * i if i < 4 else 90 + 280 * (i - 4), random.choice((-40, 40))
        self.bank = [self.put(Actor("cloud_bank", 320, 266 + i, shadow=False, alpha=0.92), 1240 + 95 * i) for i in range(2)]
        self.post = self.put(Actor("sign_post", 190, 102, shadow=False), 0)
        self.plate = self.put(Actor("dive_sign", 190, 103, shadow=False), 0)        # behind whoever stands there
        self.words = [Words("", 190, 0, size=1, color="#ffffff"), Words("", 190, 0, size=1, color="#9fe8df")]
        self.thor = Actor("thor", 240, 200, shadow=False)
        self.count = Words("", 0, 0, size=2, plate=True, alpha=0, align="left")
        self.asked = Words("", 0, 0, size=1, plate=True, alpha=0, align="left")
        self.tip = KeyPlate()
        self.n, self.up, self.turned, self.spin, self.t, self.halves, self.twists, self.rest = 0, FLOORS[0], 0, 0, 0, 0, 0, None
        self.ready = self.falling = self.tucked = self.swims = False
        self.hit, self.since = None, 0
        self.fire = 0
        self.floor, self.clean, self.missed, self.twisting, self.undo, self.waits_up = 0, 0, 0, 0, 0, 0
        self.rights, self.right, self.wet, self.belly = 0, True, False, True
        self.rolls, self.slow_left, self.wait_left, self.hasty = True, 0, 0, 0
        self.stand(0)
        self.see()

    def put(self, thing, up):
        """Everything here has a height over the water, and the view goes up and down with Thor."""
        thing.up, thing.far = up, False
        self.world.append(thing)
        return thing

    def gone(self, thing):
        if thing in self.world:
            self.world.remove(thing)
        thing.remove()

    def y_of(self, up):
        return WATER - (up - self.eye)

    def see(self):
        """Puts everything where it is from up here."""
        for thing in self.world:
            y = WATER - thing.up + self.eye
            far = y < -40 or y > 660                    # what nobody can see from here stays where it is
            if not far or not thing.far:
                thing.z, thing.far = thing.y - y, far
        for thing in self.drift + self.gulls:
            up = self.eye - 110 + (thing.up - self.eye) % 560
            thing.z = thing.y - (WATER - up + self.eye if up > 390 else 900)
        for i, piece in enumerate(self.shaft):
            up = 113 + max(0, int((self.eye - 113 - 60) // 148) + i) * 148
            piece.z = piece.y - self.y_of(up)
            piece.alpha = 1 if up < 1880 else 0
        self.bay.z = self.bay.y - (330 + self.eye * 0.1)
        t = self.thor
        t.z = t.y - self.y_of(self.up)
        self.words[0].y, self.words[1].y = self.y_of(self.plate.up) - 41, self.y_of(self.plate.up) - 27

    # ---- eleven times

    def play(self):
        for self.n in range(11):
            self.goal(self.n, 11)
            yield from self.climb(self.n // 2)
            self.waits_up = 0
            if self.n == 10:
                self.run(self.everybody_counts())
            yield self.until(lambda: self.falling)
            yield self.until(lambda: not self.falling)
            if self.n == 10:
                self.goal(11, 11)
                yield from self.the_end()
            else:
                yield 1.05
        many = {0: "None of them was", 1: "One of them was", 11: "Every one was"}.get(self.rights, "%d of them were" % self.rights)
        dry = {1: "One of them went in without a splash.", 11: "And you never made a splash!"}.get(self.clean, "%d of them went in without a splash." % self.clean)
        if not self.clean:
            dry = "The judges got pretty wet." if self.wet else "Next time try it without a splash."
        self.finish("You did eleven dives!", many + " the dive on the sign.", dry)

    def what_now(self):
        if self.over or not (self.ready or self.falling):
            return
        if self.falling and self.near() and (self.n < 3 or self.missed):
            return "Press Space when the ring is small"
        if self.n == 0:
            return "Hold Space to flip" if self.ready or self.wants() else "Let go now" if self.tucked else "Wait for the ring on the water"
        return "Dive %d: %s" % (self.n + 1, SAYS[self.n])

    def wants(self):
        """What the dive on the sign still needs, first the flips and then the twists. Nothing when only the water is left."""
        halves, twists = DIVES[self.n][2:]
        return "flip" if self.halves < (halves or 1) else "twist" if self.twists < twists else None

    def helps(self):
        """The key he needs next is beside him, and as long as it's pale it isn't time yet."""
        tip, halves = self.tip, DIVES[self.n][2]
        high = clamp(self.y_of(self.up) - 30, 60, 218) + 62                          # under the number and its little sign, there's nothing but sky
        if self.ready:
            tip.x, tip.y = self.thor.x + 70, self.y_of(self.up) - 22
            tip.show("space", "Hold")
        elif not self.falling:
            tip.show()
        elif self.near() and not self.tucked:
            tip.x, tip.y = SIDE + 84, min(self.y_of(0) + 8, 282)
            if self.hands is None and (self.n < 4 or self.missed or self.lost_rounds):
                tip.show("space", "Press", self.until_water() < 0.25)
            else:
                tip.show()
        elif self.tucked:
            soon = self.touch - self.t < NEAR + 0.8
            tip.show("space", "Let go", soon or self.halves >= (halves or (9 if self.n else 1)))
        elif self.wants() == "flip" and self.touch - self.t > NEAR + 0.4:
            tip.show("space", "Hold")
        elif self.wants() == "twist":
            left = DIVES[self.n][3] - self.twists
            tip.show("space", "Tap" if left < 2 else "Tap %d times" % left)
        else:
            tip.show()
        if self.falling and not self.near() or self.tucked:
            tip.x, tip.y = self.thor.x + 82 + 4.3 * len(tip.text[8:]), min(high, 282)

    def climb(self, floor):
        """The view goes up along the tower to the next platform, and he's there already."""
        high = FLOORS[floor]
        if self.n in (3, 6, 9, 10):
            self.darkness = {3: 0.16, 6: 0.32, 9: 0.5, 10: 0.52}[self.n]
            self.fire = {3: 60, 6: 74, 9: 88, 10: 88}[self.n]
            self.glow.shines = {3: 150, 6: 190, 9: 220, 10: 230}[self.n]
        if floor == 5:
            self.call("The last dive is from the very top", None, 3)
            for i, who in enumerate(self.friends):
                self.after(1.2, setattr, who, "up", FLOORS[5] - 6)
                who.x = 158 + 17 * i
        if self.n == 8:
            self.call("It's the final now" if self.score >= self.goals[0] else "Three more dives", None, 1.5)
        start, end, took, t = self.eye, high - 96, 0.42 + abs(self.eye - high) / (1300 if floor == 5 else 2300), 0
        stands = False
        while t < took and not self.falling:
            t += self.dt
            k = min(1, t / took)
            self.eye = start + (end - start) * k * k * (3 - 2 * k)
            if k > 0.4 and not stands and end - self.eye < 200:
                stands = True
                self.cards_down()
                self.stand(floor)
            if k > 0.8 and self.n not in (0, 4, 5, 10):                             # whoever knows what to do doesn't have to wait for the view
                self.ready = True
            yield
        if not stands:
            self.stand(floor)
        self.ready = not self.falling

    def cards_down(self):
        for thing in self.cards:
            thing.remove()
        self.world = [thing for thing in self.world if thing not in self.cards]
        self.cards = []

    def stand(self, floor):
        name, way, halves, twists = DIVES[self.n]
        self.floor, self.swims = floor, False
        self.up, self.turned, self.spin, self.t, self.rest, self.halves, self.twists = FLOORS[floor] - 6, 0, 0, 0, None, 0, 0
        self.twisting = self.undo = 0
        self.way, self.back = 1 if way < 3 else -1, way in (2, 4)                   # with his back to the water he looks at the tower
        t = self.thor
        t.picture, t.joint, t.angle, t.x, t.alpha, t.flip = "thor", None, 0, 248, 1, False
        t.face = "east" if way in (1, 3) else "west"
        t.shines = 0 if self.darkness < 0.1 else 46
        self.post.up = FLOORS[floor] - 6
        self.plate.up = FLOORS[floor] + (90 if floor == 5 else 52)                  # at the top all five stand under the sign
        big, small = name, self.its_number(way, halves, twists) if halves else "tap Space" if twists else "any flips"
        if "+" in name:
            big, small = name.split(" + ")
        if self.n == 10:
            small = "+ 3 twists"
        elif "+" in name:
            small = "+ " + small
        self.words[0].text, self.words[1].text = big, small
        who = self.friends[min(floor, 4)]
        who.hop(6)

    def its_number(self, way, halves, twists):
        return "5%d%d%d" % (way, halves, 2 * twists) if twists else "%d0%d" % (way, halves)

    # ---- in the air

    def press(self, key):
        if key in ("space", "down"):
            self.hits()

    def click(self, x, y, thing):
        self.hits()

    def hits(self):
        """On the platform he jumps, in the air it's the beginning of a flip or of a twist, and right over the water he puts his hands together."""
        if self.falling and self.near():
            self.hands_in()
        elif self.falling:
            halves, twists = DIVES[self.n][2:]
            self.hit, self.before = self.time, self.turned
            self.rolls = self.wants() == "flip" or halves is None and not twists
            if self.wants() == "twist":                 # the flips are done, so it doesn't matter how long he holds it
                self.hit = None
                self.twist()
            elif not self.rolls:                        # the ring isn't there yet. once or twice is all right, but not over and over
                self.hasty += 1
                self.float("Too early", (self.thor.x - 62, self.thor.y - self.thor.z - 20), "bad")
        else:
            self.off()

    def off(self, slipped=False):
        """He jumps. While it's held down he's rolled up and flips."""
        if self.ready:
            self.ready, self.falling = False, True
            self.up += 34
            self.high = self.up
            self.long = TIMES[self.floor]
            self.pull = 2 * (self.high + 130 * self.long) / self.long ** 2
            self.touch = (130 + math.sqrt(16900 + 2 * self.pull * (self.high - HANDS))) / self.pull
            self.hands, self.waited, self.rolls, self.hasty = None, 0, True, 0
            self.slow_left = (1.6 if self.n == 0 else 0.9 if DIVES[self.n][2] else 0) + 0.3 * self.lost_rounds
            self.wait_left = {0: 8, 4: 3}.get(self.n, 0)
            self.thor.joint, self.hit, self.since = "middle", None, 0
            self.sound("board")
            self.friends[min(self.floor, 4)].hop()
            for word in (self.count, self.asked):
                word.text, word.alpha, word.color = "", 1, "#ffffff"

    def near(self):
        """True in the last moment before the water. Whatever he presses now is for his hands."""
        return self.touch - self.t < NEAR

    def until_water(self):
        """How many seconds it still takes until his hands touch the water, and below 0 they're in already."""
        return (self.touch - self.t) / self.slowly()

    def slowly(self):
        return 0.3 if self.n in (0, 10) else SLOWLY

    def hands_in(self):
        """Flat hands, one on the other, right when they touch the water: that's what makes it quiet."""
        if self.hands is not None:
            return
        early = self.until_water()
        self.hands = 0 if self.n == 0 else early        # the first time he can't do it wrong
        if self.neat() > 8:
            self.sound("mark")
            self.burst("sparks", (self.thor.x, self.y_of(HANDS)), 6)
        else:
            self.sound("tap")
            self.float("Too early" if early > 0 else "Too late", (self.thor.x - 62, self.thor.y - self.thor.z - 20), "bad")

    def neat(self):
        """How well he did that, up to 10."""
        off = 9 if self.hands is None else abs(self.off_by(self.hands))
        off /= 1 + 0.25 * self.lost_rounds
        return 4 if self.hands is None or self.hasty > 2 else 10 if off < 0.075 else 9 if off < 0.12 else 8 if off < 0.18 else 6 if off < 0.3 else 5

    def crooked(self):
        """How far he is from straight, head up or head down. Below 0 he isn't there yet, and above 0 he's past it."""
        return (self.turned + 90) % 180 - 90

    def update(self, dt):
        self.on_top()
        if self.ready:
            self.waits_up += dt
            if self.waits_up > 7 and self.n:
                self.thor.say("Whoa!", 1)
                self.off(True)
        if self.falling:
            self.fall(dt)
        for i, torch in enumerate(self.torches):
            torch.shines = self.fire + 3 * math.sin(self.time * 7 + i * 2) + 40 * self.flare if self.fire else 0
        self.flare = max(0, self.flare - 1.6 * dt)
        self.foam.x = 320 + 6 * (int(self.time * 1.5) % 2)
        for gull in self.gulls:
            gull.x += gull.way * dt
            gull.flip = gull.way < 0
            if gull.x < 300 or gull.x > 660:
                gull.way = -gull.way
        self.see()
        self.helps()

    def fall(self, dt):
        wanted = DIVES[self.n][2] or (1 if self.n == 0 else 99)
        if self.tucked and self.halves == wanted and self.slow_left > 0:
            self.slow_left -= dt                        # when he's there, everything gets slow for a moment, so he sees it and can let go
            dt *= 0.3
        elif not self.near() and not self.tucked and self.wait_left > 0 and self.wants() == ("twist" if self.n else "flip"):
            self.wait_left -= dt                        # his first flip and his first twist wait for him
            dt *= 0.15 if self.n else 0.05
        elif self.near():
            if self.n == 0 and self.hands is None and self.t >= self.touch - 0.01 and self.waited < 2:
                self.waited += dt                       # and it waits until he has pressed it
                dt = 0
            dt *= self.slowly()
        else:
            dt *= 1 - 0.06 * min(3, max(0, self.missed - 1) * 2 + self.lost_rounds)
        was, self.t = self.up, self.t + dt
        self.up = self.high + 130 * self.t - self.pull * self.t ** 2 / 2
        down = (self.held("space") or self.held("down") or self.mouse_down) and self.hands is None
        if down and not self.tucked:
            self.since = self.t
        if self.hit is not None:                        # short is a twist, longer is a flip
            if not down:
                if self.time - self.hit < TAP and self.twists < DIVES[self.n][3]:
                    self.twist()
                self.hit = None
            elif self.time - self.hit >= TAP:
                self.hit = None
        self.tucked = down and self.rolls and self.twisting <= 0
        off, past = self.crooked(), self.turned - 180 * wanted
        late = 0 < past < 95 + 25 * self.lost_rounds    # he let go a little late, and he can still save it
        if late or self.halves == wanted and -180 < past < 0:
            off = past
        if self.tucked:
            top = FAST + FASTER * min(2.7, self.t - self.since)
            self.spin, self.rest = min(top, self.spin + 1900 * dt), None
        else:
            there = late or -42 < off < 66                # letting go a little late is easier to save than letting go too early
            self.spin = max(0 if there else SLOW, self.spin - 2800 * dt)
            if there and self.spin < 200:                                           # he pulls himself straight, but only the first time all the way
                if self.rest is None:
                    self.rest = off * 0.3 if self.n else 0
                self.turned -= clamp(off - self.rest, -190 * dt, 190 * dt)
                self.halves = round((self.turned - off) / 180)
        self.turned += self.spin * dt
        if self.undo > 0:                               # what he turned while he tapped goes back
            back = min(self.undo, 150 * dt)
            self.turned, self.undo = self.turned - back, self.undo - back
        # you hear him turn a moment early, and the faster he is the earlier, so whoever lets go when it does is straight
        ahead = max(60, (0.21 + self.lag) * self.spin + self.spin ** 2 / 5600)
        if self.slow_left > 0 and self.turned + ahead >= 180 * wanted:
            ahead = min(ahead, 75)                      # it gets slow there, so that's early enough
        halves = int((self.turned + ahead) // 180)
        if halves > self.halves and (self.tucked or self.spin > 200):
            self.halves = halves
            self.sound("whoosh")
            self.count.pop(1.25)
        self.draw_him(dt)
        self.tells()
        self.closes()
        self.eye += (max(0, self.up - 130 - 34 * clamp(self.t / 1.5, 0, 1)) - self.eye) * min(1, 14 * dt + 0.1)
        for who in self.friends:
            if was > who.up + 30 >= self.up:
                who.hop()
        if self.up <= 0:                                # a press that comes a moment late still counts
            if self.hands is not None or not self.n or self.until_water() < -0.26:
                return self.splashes()
            self.up = max(self.up, -14)

    def twist(self):
        """Once around himself, stretched out like a screw."""
        self.twisting, self.twists = self.twisting + TWIST, self.twists + 1
        self.undo, self.spin = max(0, self.turned - self.before), 0
        self.sound("whoosh")
        if self.twists == DIVES[self.n][3]:
            self.sound("right")

    def draw_him(self, dt):
        t = self.thor
        t.x = min(SIDE, 248 + 130 * self.t)
        k = 0
        if self.twisting > 0:
            self.twisting -= dt
            k = min(3, int((1 - (self.twisting % TWIST) / TWIST) * 4))
        rolled = self.tucked and self.t - self.since > 0.08     # a short tap is a twist, and he doesn't roll up for that
        self.looks("air_ball" if rolled else AROUND[k], self.back != (k == 2))
        t.angle = self.way * self.turned % 360

    def looks(self, picture, flip=False):
        self.thor.picture, self.thor.joint, self.thor.flip = picture, MIDDLE.get(picture, "middle"), flip

    def tells(self):
        """How far he is, and under it how far he has to get. When he's there, it's gold."""
        name, way, halves, twists = DIVES[self.n]
        x, y = self.thor.x + 52, clamp(self.y_of(self.up) - 30, 60, 218)
        self.count.x, self.count.y = x, y
        self.asked.x, self.asked.y = x + 24, y + 22                                  # small words hang from their middle, so it begins where the number does
        text = flips(self.halves) if self.halves else ""
        if self.twists:
            text += (" + " if text else "") + ("1 twist" if self.twists == 1 else "%d twists" % self.twists)
        self.count.text = text
        self.asked.text = "of " + flips(halves) if halves and text and not self.twists else ""
        over = self.twists > twists or halves and self.halves > halves
        self.count.color = "#ff9d84" if over else "#ffd257" if self.halves and halves in (None, self.halves) else "#ffffff"

    def closes(self):
        """A ring closes on the water where his hands will touch it, and everything holds its breath."""
        near = self.until_water()
        if self.near():
            self.count.alpha = self.asked.alpha = 0
        if not self.near() or near < -0.05 and self.hands is None and self.n:
            self.ring.points, self.goal_ring.points = [], []
            return
        x, y, r = SIDE, min(self.y_of(0) + 2, 282), 13 + 58 * max(0, near)
        self.goal_ring.points = [(x + 13 * a, y + 13 * b) for a, b in RING]
        if self.hands is None:
            self.ring.points = [(x + r * a, y + r * b) for a, b in RING]
        self.ring.color = AMBER if self.hands is None else "#fff6d8" if self.neat() > 8 else "#ff9d84"

    # ---- in the water

    def splashes(self):
        """The five from both teams hold up their cards. He has to be straight, and his hands have to be together in time."""
        self.falling, self.up = False, 0
        off, halves = abs(self.crooked()), round(self.turned / 180)
        name, way, wanted, twists = DIVES[self.n]
        right = halves >= 1 and (twists <= self.twists if wanted is None else halves == wanted and self.twists == twists)
        flat = off > 50 and not self.tucked
        straight = 2 if self.tucked else 10 if off < 4 else 9 if off < 8 else 8 if off < 13 else 6 if off < 25 else 4 if off < 50 else 1
        if self.twisting > 0.1:
            straight = min(straight, 4)
        clean = min(straight, self.neat())
        # almost the dive on the sign gets a few points, and any other one is a failed dive, even without a splash
        self.almost = not right and halves >= 1 and abs(halves - (wanted or halves)) + abs(self.twists - twists) < 2
        note = clean if right else min(clean, 4 if self.almost else 1)
        self.count.alpha = self.asked.alpha = 0
        self.ring.points, self.goal_ring.points = [], []
        self.call()
        self.entry, self.right, self.bent = (clean, flat), right, straight < self.neat()
        if self.n and self.hands is not None:
            self.learns(-self.hands)
        if clean > 8:
            self.rip()
        else:
            self.big_splash(clean, flat)
        self.missed = 0 if right and clean > 5 else self.missed + 1
        self.cards_down()
        self.notes = [clamp(note + more, 0, 10) for more in (shuffled([-1, 0, 0, 0, 1]) if note < 10 else [0] * 5)]
        for i, much in enumerate(self.notes):
            self.cards.append(self.put(Actor("card%d" % much, PLACES[i], 242 + i % 2, shadow=False, alpha=0), 116 + 5 * (i % 2)))
            self.after(0.1 + 0.05 * i, self.show, self.cards[i])
        points = int(sum(sorted(self.notes)[1:4]) * (min(halves, wanted or halves) + min(self.twists, twists)) / 2)
        self.after(0.5, self.counts, points, note, halves)
        self.run(self.under_water(flat))

    def rip(self):
        """Hardly a drop, and it sounds like somebody tears a piece of paper. That's why divers call it a rip."""
        self.sound("rip")
        self.flare = 1
        self.freeze(0.05)
        self.burst("drops", (SIDE, WATER - 4), 5)
        crown = self.put(Actor("crown", SIDE, WATER + 4, shadow=False, layer="air", alpha=0.9, scale=0.35), -4)
        self.after(0.16, self.gone, crown)
        for wait in (0, 0.14):
            self.after(wait, self.wave)

    def wave(self):
        """One thin ring runs away over the water."""
        ring, r = Line([], "#c9fff4", 1), 10
        while r < 150:
            r += 190 * self.dt
            y = self.y_of(0) + 2
            ring.points, ring.alpha = [(SIDE + r * a, y + 0.6 * r * b) for a, b in RING], 1 - r / 150
            yield
        ring.remove()

    def big_splash(self, clean, flat):
        """Flat like a star it smacks, and it goes over the judges."""
        big = flat or self.tucked
        if clean < 8:
            self.sound("splash_big")
            self.shake(8 if flat else 5 if big else 3, 0.35)
        if flat:
            self.sound("pinata")
        self.sound("splash")
        what = "crown" if clean > 7 else "splash_5" if big else "splash_3" if clean < 5 else "splash_1"
        wave = self.put(Actor(what, SIDE, WATER + 14, shadow=False, layer="air", scale=0.3), -14)
        wave.grow(1, 0.13)
        self.after(0.42, wave.grow, 0.4, 0.3)
        self.after(0.7, self.gone, wave)
        self.burst("drops", (SIDE, WATER - 30), 26 if clean < 8 else 8)
        if big:
            self.wet = True
            self.after(0.15, self.wet_judges)

    def under_water(self, flat):
        """The view goes in with him. After the last one he hangs in front of the paw and looks up, and it's quiet."""
        t, k, deep = self.thor, 0, 58 if flat else 96 if self.tucked else 132
        last, start = self.n == 10, self.eye
        long, view = (3, 84) if last else (0.62, 54)
        self.swims = True
        ahead = math.sin(math.radians(t.angle)) > 0         # where his head is when he comes down flat, and then it's his belly or his back
        self.belly = belly = ahead != self.back
        t.angle = (0 if belly else 180) if flat else (180 if round(self.turned / 180) % 2 else 0)
        self.looks("air_flat" if flat else "air_ball" if self.tucked else "air_long", ahead != belly if flat else self.back)
        began, bubbles = (90 if ahead else -90) if flat else t.angle, []
        while k < 1 and self.swims:
            k = min(1, k + self.dt / long)
            self.eye = start + (-view - start) * min(1, k * long / 0.24)
            if last and k * long > long - 0.3:
                self.eye = -view * (1 - k) * long / 0.3
            if k < 0.42:
                self.up = -deep * (1 - (1 - k / 0.42) ** 2) - 6
            else:
                self.looks("air_long")                      # he turns around and goes up with his arms first
                turn = min(1, (k - 0.42) * 5)
                t.angle = began * (1 - turn) + 4 * turn * math.sin(self.time * 5)
                self.up = -deep + (deep - 14) * ((k - 0.42) / 0.58) ** 1.6 * (1 if last else 0.6)
            if int(k * long * (16 if last else 24)) > len(bubbles) and len(bubbles) < 12:
                bubbles.append(self.put(Actor("bubble", t.x + random.randint(-14, 14), 230, shadow=False), self.up - 20))
            for b in bubbles:
                b.up += 60 * self.dt
                b.alpha = 1 if b.up < -8 else 0
            yield
        for b in bubbles:
            self.gone(b)
        if last:
            self.swims = False
            self.splash(SIDE, WATER, 0.4)
            t.angle, t.joint, t.flip = 0, None, False

    def show(self, card):
        card.alpha = 1
        card.pop(1.3)
        self.sound("card")

    def counts(self, points, note, halves):
        """The best and the worst card don't count, and the three in the middle together go times his flips. That's how they really do it."""
        self.score += points
        if len(self.cards) == 5:
            low, high = self.notes.index(min(self.notes)), 4 - self.notes[::-1].index(max(self.notes))
            for i, card in enumerate(self.cards):
                if i in (low, high if high != low else 4 - low):
                    card.tint, card.up = "#6f7c8c", card.up - 9
                else:
                    card.pop(1.2)
        name, way, wanted, twists = DIVES[self.n]
        did = ("%s flip%s" % (flips(halves), "" if halves < 3 else "s") if halves else "no flips") + (
            " and %d twist%s" % (self.twists, "s" * (self.twists > 1)) if self.twists else "")
        if not self.right:
            self.sound("page")
            for j in self.judges:                       # they look at each other
                j.face = random.choice(("east", "west", "south"))
                self.after(1, setattr, j, "face", "south-west")
            asked = "a flip" if not halves and wanted is None else "a twist" if wanted is None else name.replace("Back ", "").replace("+", "and")
            if points:
                self.float("+%d" % points, (SIDE + 6, WATER - 60))
            if self.almost:
                less = "One twist" if self.twists < twists else "Half a flip"
                return self.call("Almost! " + less + (" too much" if halves > (wanted or halves) else " was missing"), "They wanted " + asked + ".", 1.9)
            return self.call("They wanted " + asked, "You did " + did + ".", 1.9)
        self.rights += 1
        if note > 8:
            self.clean += 1
            self.sound("right")
            self.cheer(self.judges[:3], 1)
        elif note < 5:
            self.sound("groan")
        self.call(self.how_it_was(note), TOLD.get(self.n, did), 1.7)
        self.float("+%d" % points, (SIDE + 6, WATER - 60), "good" if points > 60 else "plain")

    def how_it_was(self, note):
        """What the line on top says, and when it splashed it says why."""
        if self.tucked:
            return "Cannonball!"
        if note < 3:
            return "Belly flop!" if self.belly else "He landed on his back!"
        if note > 8:
            return "That's a rip! Almost no splash." if self.clean == 1 else "All tens!" if note == 10 else "Rip!"
        if self.bent:
            return "Not quite straight" if note > 5 else "He was crooked"
        if self.hands is None or self.hasty > 2:
            return "Next time press Space at the water"
        return "Hardly a splash" if note > 7 else "His hands were too early" if self.hands > 0 else "His hands were too late"

    def wet_judges(self):
        """A big one reaches as far as the judges, and next time they have umbrellas."""
        for j in self.judges:
            self.burst("drops", (j.x, self.y_of(j.up) - 30), 4)
            j.hop()
            if not j.carrying:
                self.after(1.2, j.lift, Actor("umbrella", shadow=False))

    # ---- the last one

    def everybody_counts(self):
        """Everybody came up to the top with him, and nobody makes a sound until he falls. Then they count as loud as they can."""
        yield self.until(lambda: self.falling)
        said = 0
        while self.falling:
            if self.halves // 2 > said and said < 4:
                friend = self.friends[said]
                if self.y_of(friend.up) > 110:
                    friend.say(COUNTS[said], 1, big=True)
                else:                               # they're too far up to see by now, but you still hear them
                    self.float(COUNTS[said], (self.thor.x - 62, self.thor.y - self.thor.z - 20))
                if said == 1:
                    self.sound("laugh")
                said += 1
            yield

    def the_end(self):
        """Under water it's quiet. Then he comes up, and everybody screams."""
        yield self.until(lambda: not self.swims)
        t, great = self.thor, self.right and self.entry[0] > 5
        t.picture, t.x, t.y, self.up = "cat-happy" if self.right else "wet_thor", SIDE, 270, -12 if self.right else -8
        if self.right:
            self.cheer(self.judges, 3)
        if great:
            self.fire = 120
        for i, who in enumerate(self.friends):          # and all five come down after him, one after the other, whatever the judges say
            self.after((0.25 if self.right else 0.6) + 0.25 * i, self.jumps_after, who, i)
        for i in range(7):
            if great:
                self.burst("confetti", (random.randint(80, 600), random.randint(30, 130)), 10)
            yield 0.36

    def jumps_after(self, who, i):
        who.x, who.up, who.y, k = 250 + 24 * i, 380, 272 + i, 0
        while k < 1:
            k = min(1, k + self.dt / 0.8)
            who.up, who.x = 330 * (1 - k * k) - 40 * k, who.x + 26 * self.dt * (i - 1)
            who.angle = (i % 2 * 2 - 1) * 360 * k
            yield
        self.splash(who.x, WATER + 4, 0.9)
        who.alpha = 0

    def demo(self):
        for long in (0.9, 1.42):
            yield self.until(lambda: self.ready)
            yield 0.3
            yield self.hold("space", long)
            yield self.until(lambda: self.falling and self.near() and self.until_water() < 0.05, 5)
            yield self.tap("space")
            yield 1.4
