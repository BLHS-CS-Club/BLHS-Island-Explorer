"""Year 4. The night train home: at every stop they all get off for a snack, and Thor fishes them back in with a pretzel."""
import math
import random

from hints import tell
from minigame import Actor, Box, Game, KeyPlate, Line, Words, clamp, people, pictures, shuffled

LINE = people("boy-knit-hat girl-goggles boy-gray-jersey girl-red-braids boy-green-hoodie girl-rain-jacket boy-red-hair girl-curls")
STRANGERS = people("neighbor counselor")
pictures("eight_star.png", 64, 128, ["star-%d" % i for i in range(8)], whole=True)
pictures("heads.png", 44, 40, ["head-%d" % i for i in range(8)])
pictures("thor_fishes.png", 128, 128, ["fishes-%d" % i for i in range(9)], whole=True)
pictures("pretzels.png", 44, 48, "pretzel bitten bag")
pictures("station_things.png", 96, 124, "snack-stand lamp-post soup-stand bench cart umbrellas")
pictures("sea_things.png", 120, 104, "buoy log seals pier", whole=True)
pictures("sloth.png", 104, 108, "sloth-walks sloth-sits sloth-stands sloth-reaches", whole=True)
pictures("sloth_head.png", 64, 44, "sloth-head")
pictures("sloth_pulls.png", 104, 88, "sloth-holds sloth-grabs", whole=True)

# where the end of his rod is, counted from the middle of his picture's lowest row. 0 to 2 he sits, 3 to 7 he pulls, 8 he's nearly down again
TIPS = [(55, -86), (55, -86), (55, -86), (21, -108), (-12, -119), (-19, -120), (-22, -120), (21, -108), (50, -91)]
ROOF, SEAT, TRAIN, FLOOR = 100, 146, 246, 346         # the lowest rows: he sits on the roof, the train stands behind it, the platform goes down to the edge
DOORS = (120, 320, 520)
WINDOWS = (34, 79, 173, 234, 279, 373, 434, 479, 573)     # there's room for nine
SEATS = WINDOWS + (634,)                              # and for ten when the train has moved on a bit
PARKED = -250                                        # where the left end of the train is when the doors are at DOORS
SEES, LOSES, BITES = 96, 140, 26                      # from how far they notice a pretzel, when they forget about it, and when somebody bites

#        the picture behind it, how many of them got off, for how long, which door has the light one after the other, and where it is.
#        it's the real line to Seattle: through the Rocky Mountains, past the little town with the snowy roofs, and then along the water
#        at the first stop the light stays where it is, so he can learn how it works
STOPS = [("night_rockies", 4, 20, (320,), "Whitefish, Montana"), ("night_town", 6, 21, (120, 520, 320), "Leavenworth, Washington"),
         ("night_bay", 8, 27, (520, 120, 320), "Edmonds, Washington")]
HANGS = 212                                          # how low the pretzel hangs. Under it they still have a face
WHICH = {120: "left", 320: "middle", 520: "right"}

SEA, WHEELS, START, CLOSE = 274, 184, 150, 392        # the water he skis on, the tracks behind it, where he starts, and where the balcony is
BALCONY = 392                                        # and there it is again when he lands on it
CAR, RIDE = 520, 22                                   # where the last car is on the screen, and for how many seconds he hangs behind it
#          half as wide as it is, and how high he has to be. Under a pier he has to stay down
THINGS = {"buoy": (14, 30), "log": (24, 15), "seals": (31, 22), "pier": (32, 0)}


class NightTrain(Game):
    title = "Count the Heads"
    how = "Your friends got off for a snack and the train's about to leave. Hang a pretzel in front of them and lead them to the door with the light."
    controls = [("left right", "move the pretzel"), ("space", "pull it up at the door"),
                ("mouse", "the pretzel follows it, click to pull it up")]
    arrows_by = "mouse"
    goals = ("4 friends back in at one stop", "All 8 back in at the last stop", "Get back on without falling in")
    first_star = ("3 friends back in at one stop", "2 friends back in at one stop")
    backs = [("night_rockies", -42, 0), ("night_town", -42, 0), ("night_bay", -42, 0), ("shore_bank", 164, 0.8), ("sea_1", 232, 0.9), ("sea_2", 262, 1)]
    bounds = (0, 0, 99999, 300)
    sounds_like = "plaza"

    def start(self):
        self.told = None
        # after a lost round the star costs fewer friends, and everything gives him more time
        self.ease = min(3, self.lost_rounds)
        self.need = (4, 3, 2, 2)[self.ease]
        self.wide = 42 + 4 * self.ease                 # how far beside the light still counts
        self.sure = 0                                  # how often he got somebody in, and with every time he needs the keys less
        self.oops = ""
        self.still = self.news = 0                     # how long he hasn't done anything, and until when the line on top tells him what went wrong
        self.ramp_near = False
        self.tip = self.hangs = 200                    # the end of the rod, and where the pretzel is under it
        self.swings_by = self.up = self.pulled = 0
        self.left_over, self.new = 3, 0                # bites until it's gone, and how long until there's a new one
        self.fishing = self.on_water = False
        self.talker, self.hushed = None, 0             # only one of them has a box over his head at a time
        self.locked = 0                                # until then he can't pull again
        self.friends, self.heads, self.gulls = [], [], []
        self.count, self.counts = 0, []                # how many are back in here, and how many it was at every stop
        self.by_mouse = False
        self.taken = False                             # somebody else has his pretzel
        self.slack = 34                                # how much the line hangs down
        self.speed = self.near = self.air = self.rises = self.leans = self.under = self.wish = self.back = self.heaves = 0
        self.steers = self.on_ramp = self.boost = False
        self.floating, self.falls, self.jumped = [], 0, 0
        self.hides()
        # the train: its light, whoever sits in it, and its wall with the holes in it
        self.inside = Actor("train_inside", PARKED + 528, TRAIN - 2, shadow=False)
        self.train = Actor("train", PARKED + 528, TRAIN, shadow=False)
        self.open = Actor("train_door", DOORS[1], TRAIN + 0.1, z=24, shadow=False)
        self.floor = Actor("station_floor", 320, FLOOR, layer="floor", shadow=False)
        self.light = Actor("door_light", DOORS[1], 312, layer="floor", shadow=False)
        self.roof = Actor("station_roof", 320, ROOF + 64, layer="air", shadow=False)
        # between two stations there's only the tracks
        banks = [Actor("shore_bank", 320, 304, layer="floor", shadow=False) for i in range(4)]
        self.stuff = [self.floor, self.light, self.roof] + banks
        self.thor = Actor("fishes-0", 255, SEAT, layer="air", flip=True, shadow=False)
        self.line = Line([], "#efe3c2", 1, layer="air")
        self.pretzel = Actor("pretzel", 200, 250, layer="air", shadow=False)
        self.plate = KeyPlate(None, "", self.pretzel, 0, -32)      # in front of the roof, so nobody in a window is behind it
        self.set_up(0)
        self.moves_pretzel(0)

    def hides(self):
        for name in ("night_town", "night_bay", "shore_bank", "sea_1", "sea_2"):
            self.fade(name, 0, 0)

    # ---- a station ---------------------------------------------------------------------------------------------------

    def set_up(self, n):
        """Puts the things and the people of a stop on the platform. slip is how far all of it is off to the side."""
        self.stop, (self.place, self.many, self.seconds, self.lit, self.town) = n, STOPS[n]
        self.lit_now, self.moves_soon = 0, 0
        for it in self.stuff[7:] + self.friends + self.gulls:
            it.remove()
        del self.stuff[7:]
        self.friends, self.gulls = [], []
        for name, x in ((("snack-stand", 60), ("lamp-post", 224), ("umbrellas", 606)), (("soup-stand", 440), ("lamp-post", 24), ("bench", 230)),
                        (("snack-stand", 216), ("bench", 420), ("umbrellas", 40)))[n]:
            it = Actor(name, x, 250 if name != "umbrellas" else 306, shadow=False)
            it.home = x
            self.stuff.append(it)
        # on the roof is a sign, so everybody knows where they are
        for it, x in ((Actor("station_sign", 84, 139, z=33, layer="air", shadow=False), 84), (Words(self.town, 84, 139.5, z=46, layer="air", color="#ffe6b0"), 84)):
            it.home = x
            self.stuff.append(it)
        self.floor.home = self.roof.home = 320
        for bank, tile in zip(self.stuff[3:7], (-2, -1, 1, 2)):
            bank.home = 320 + 688 * tile
        self.light.home = self.lit[0]
        order = shuffled(range(8))[:self.many] if n < 2 else shuffled(range(8))
        for k in range(self.many + (2 if n else 0)):
            odd = k >= self.many
            who = Actor(STRANGERS[k - self.many] if odd else LINE[order[k]], 0, 252 + (k * 23) % 38)
            who.i, who.odd, who.home = -1 if odd else order[k], odd, 70 + (k * 500 // (self.many + 1) + random.randint(-20, 20)) % 520
            who.state, who.v, who.full, who.lost, who.close, who.mad, who.late = "snacks", 0, 0, 0, 0, 0, random.uniform(0.92, 1.12)
            who.holds = random.choice(("taco", "lemonade", "fries", "bread")) if not odd else None
            self.friends.append(who)
            who.waits = self.patient()                 # for so long he only looks at it
        if n == 0:                                     # the first one stands right next to the pretzel and looks up for a while, so everybody sees how it works
            self.friends[0].home, self.friends[0].waits = 262, 4
            for who, home in zip(self.friends[1:], (118, 436, 548)):       # the others are a bit further away, so he has to go and get them
                who.home = home + random.randint(-14, 14)
        self.slips(0)

    def slips(self, far):
        """Moves the whole station to the side, and the train stays where it is."""
        for it in self.stuff:
            it.x = it.home + far
        for who in self.friends:
            if who.state != "in":
                who.x = who.home + far

    def patient(self):
        """How long they look up at the pretzel before they bite. At the first stop it's the longest."""
        return (1.3, 0.95, 0.75)[self.stop] + 0.2 * self.ease

    def door(self):
        return self.lit[self.lit_now]

    def play(self):
        self.hides()
        for n in range(3):
            if n:
                yield from self.next_station(n)
            yield from self.fish()
        yield from self.nobody_left()
        yield from self.ski()
        yield from self.ten()

    def told_count(self, do=None):
        self.do = do or self.do
        if self.time >= self.news:
            tell(self, self.do, "%d of %d are back in" % (self.count, self.many))

    def tells_why(self, text, seconds=2.2):
        """Something went wrong, so for a moment the line on top says what it was."""
        self.news = self.time + seconds
        tell(self, text, "%d of %d are back in" % (self.count, self.many))

    def fish(self):
        """One stop. The door with the light changes, and at the end it whistles."""
        self.count, self.left_over, self.news, self.still = 0, 3, 0, 0
        self.pretzel.picture, self.pretzel.alpha = "pretzel", 1
        self.fishing = True
        self.told_count(self.where())
        since, lit, whistled, waited = 0, 0, False, 0
        seconds = self.seconds + 2 * self.ease
        each = seconds / len(self.lit)
        nasty = [self.after(4, self.cart)] if self.stop == 1 else [self.every(4.4 + self.ease, self.gull)] if self.stop == 2 else []
        while self.count < self.many and (since < seconds or since < seconds + 3 and self.behind()):
            # at the first stop the train waits until he got the first one in, but not forever
            if self.stop or self.count or waited > 10:
                since, lit = since + self.dt, lit + self.dt
            waited += self.dt
            # nobody takes the light away while he's leading somebody right to it, but not forever
            if self.lit_now < len(self.lit) - 1 and lit > each and (self.moves_soon or not self.leads() or lit > each + 3):
                self.moves_soon += self.dt
                if self.moves_soon == self.dt:
                    self.next_light()
                if self.moves_soon > 1.5:
                    self.lit_now, self.moves_soon, lit = self.lit_now + 1, 0, 0
                    self.opens()
                    self.told_count(self.where())
            if since > seconds - 4 and not whistled:
                whistled = True
                self.sound("whistle")
                self.news = 0
                self.told_count("The train's leaving! Hurry!")
            self.told_count()
            yield
        for it in nasty:
            self.cancel(it)
        self.fishing = False
        self.plate.show()
        yield 0.5
        self.counts.append(self.count)
        n = self.count
        if n >= self.many:
            self.call("Everybody's back in!", "%d of %d" % (n, self.many))
        else:
            self.call("You got %d of %d back in." % (n, self.many), "The others had to run.")
        self.told = None
        if self.stop == 2 and n >= 8:
            self.earn(2)
        for who in list(self.friends):                 # whoever's still outside runs, but only the ones he fished count
            if not who.odd and who.state != "in":
                self.run(self.gets_in(who, False))
                yield 0.12
        yield 1.4

    def where(self):
        return "Lead them to the %s door!" % WHICH[self.door()]

    def leads(self):
        return self.up > 0 or abs(self.hangs - self.door()) < 190 and any(who.state == "runs" and not who.odd and abs(who.x - self.hangs) < 100 for who in self.friends)

    def next_light(self):
        """Before the light moves, the next door already shows it."""
        x = self.lit[self.lit_now + 1]
        soon = Actor("door_light", x, 312, layer="floor", shadow=False, alpha=0.3)
        word = Words("This door next!", x, 171, plate=True, size=2, layer="air")
        self.sound("pick")

        def blinks():
            while self.moves_soon:
                soon.alpha = 0.65 if int(self.time * 6) % 2 else 0.25
                self.light.alpha = 0.35 if int(self.time * 6) % 2 else 1
                yield
            self.light.alpha = 1
            soon.remove()
            word.remove()
        self.run(blinks())

    def behind(self):
        """The conductor waits a little longer when somebody is already running after the pretzel."""
        return self.up > 0 or any(who.state in ("runs", "hops") and not who.odd and abs(who.x - self.hangs) < 90 for who in self.friends)

    def opens(self):
        self.sound("door_open")
        self.open.x = self.light.home = self.light.x = self.door()
        self.open.pop(1.06)
        self.burst("sparks", (self.door(), 200), 6)

    # ---- the pretzel -------------------------------------------------------------------------------------------------

    def update(self, dt):
        if self.on_water:
            return self.skis(dt)
        if self.fishing:
            self.moves_rod(dt)
            for who in list(self.friends):
                self.acts(who, dt)
            for gull in list(self.gulls):
                self.gull_flies(gull, dt)
        self.moves_pretzel(dt)

    def moves_rod(self, dt):
        want = self.arrows[0] * 205
        self.by_mouse = not want and (self.by_mouse or self.mouse_moved)
        if self.by_mouse and self.mouse:
            want = clamp((self.mouse[0] - self.tip) * 7, -260, 260)
        if abs(self.tip - self.door()) < 40 and any(who.state == "runs" for who in self.friends):
            want *= 0.6                                # right in the light he slows down a bit, so it's easy to stop there
        self.tip = clamp(self.tip + want * dt, 24, 616)

    def moves_pretzel(self, dt):
        """It hangs on a line, so it always comes a bit later than his hand."""
        self.up, self.pulled = max(0, self.up - dt), self.pulled + dt
        self.swings_by += ((self.tip - self.hangs) * 80 - self.swings_by * 10) * dt
        self.hangs += self.swings_by * dt
        frame = 0
        if self.up > 0:
            frame = 3 + int(clamp((0.55 - self.up) / 0.55 * 6, 0, 5))
        elif self.fishing and int(self.time * 1.5) % 3 == 1:
            frame = 1
        # on the left he sits to the right of his pretzel, so he never covers the sign with the town, and nowhere he leaves the picture
        if self.taken or not self.fishing and self.stop == 2 and self.counts or self.tip > 400:
            self.thor.flip = False
        elif self.tip < 230:
            self.thor.flip = True
        side = -1 if self.thor.flip else 1
        tx, ty = TIPS[frame]
        # he sits so that the end of the rod is over the place he wants, and when that's too far he scoots over the roof
        far = self.tip - TIPS[0][0] * side - self.thor.x
        self.thor.x += clamp(far, -330 * dt, 330 * dt) if dt else far
        self.thor.picture = "fishes-%d" % frame
        high = 70 * math.sin(clamp((0.55 - self.up) / 0.55, 0, 1) * math.pi) if self.up > 0 else 0
        if self.taken:
            x, y = self.paw()
            end = self.thor.x + tx * side, SEAT + ty
            self.pretzel.x, self.pretzel.y, self.pretzel.angle = x, y + 26, 0
            self.line.points = [end, ((end[0] + x) / 2, (end[1] + y) / 2 + self.slack), (x, y)]
            return
        self.pretzel.x, self.pretzel.y = self.hangs, HANGS - high
        self.pretzel.angle = clamp((self.tip - self.hangs) * 0.5, -40, 40)
        end = self.thor.x + tx * side, SEAT + ty
        self.line.points = [end, ((end[0] * 2 + self.hangs) / 3 + self.swings_by * 0.02, end[1] + (HANGS - 46 - high - end[1]) * 0.4), (self.hangs, HANGS - 42 - high)] if self.pretzel.alpha else []
        if self.new > 0:
            self.new -= dt
            if self.new <= 0:
                self.left_over, self.pretzel.alpha, self.pretzel.picture = 3, 1, "pretzel"
                self.pretzel.pop(1.4)
                self.sound("pick")
        self.shows_key(dt)

    def shows_key(self, dt):
        """The key he needs now hangs at the pretzel. When he can do it, it only comes back if he stands still or somebody took a bite."""
        if not self.fishing or self.new > 0 or self.up > 0:
            return self.plate.show()
        door = self.door()
        after = [who for who in self.friends if who.state == "runs" and not who.odd and abs(who.x - self.hangs) < 110]
        self.still = 0 if self.arrows[0] or self.by_mouse and abs(self.tip - self.hangs) > 12 else self.still + dt
        if after and abs(self.hangs - door) < self.wide - 4:
            return self.plate.show("click" if self.by_mouse else "space", "Pull up!")
        if after:
            goal, word = door, "To the light"
        else:
            out = [who for who in self.friends if not who.odd and who.state in ("snacks", "chews", "sulks")]
            if not out:
                return self.plate.show()
            goal, word = min(out, key=lambda who: abs(who.x - self.hangs)).x, "Get a friend"
        if abs(goal - self.hangs) < 26 or self.sure >= 3 and self.still < 3 and self.time >= self.news:
            return self.plate.show()
        self.plate.show("mouse" if self.by_mouse else "right" if goal > self.hangs else "left", word)

    def press(self, key):
        if key == "space":
            self.pulls()

    def click(self, x, y, thing):
        self.pulls()

    def pulls(self):
        """Everybody who's right behind it jumps. In the light of the door they jump right into the train."""
        if self.on_water:
            return self.jumps()
        if not self.fishing or self.up > 0 or self.new > 0:
            return
        if self.time < self.locked:                    # whoever pulls and pulls only gets his line in a knot
            self.locked = min(self.locked + 0.4, self.time + 2)
            return
        self.up, self.pulled = 0.55, 0
        self.sound("whoosh")
        after = [who for who in self.friends if who.state == "runs" and abs(who.x - self.hangs) < 84 + 6 * self.ease]
        beside = self.hangs - self.door()
        if abs(beside) < self.wide and after:
            for k, who in enumerate(sorted(after, key=lambda who: abs(who.x - self.hangs))):
                self.run(self.gets_in(who, True, k * 0.11))
            good = [who for who in after if not who.odd]
            if good:
                self.sure += 1
                self.good((self.hangs, 170), 10 * len(good), "%d at once!" % len(good) if len(good) > 2 else None)
            return
        if after and abs(beside) < self.wide + 40:      # close counts: they stay with him, and he reads what was off
            self.locked = self.time + 0.7
            self.float("Too far left" if beside < 0 else "Too far right", (self.hangs, 150), "bad")
            return
        # pulled up for nothing: the salt flies off, they jump, and the second time they've had enough
        self.locked = self.time + 1.3
        if abs(beside) >= self.wide:
            self.burst("dust", (self.hangs, HANGS - 46), 6)
            self.loses(2.4, "Only pull at the door with the light!")
        for who in after:
            who.jump(34, 0.5)
            who.mad += 1
            if who.mad > 1.5:
                who.state, who.full, who.mad = "sulks", 2.4, 0
                self.tells_us(who, "Hmpf.", 1.2)

    # ---- the people --------------------------------------------------------------------------------------------------

    def tells_us(self, who, text, seconds, picture=None, matters=1):
        """Only one of them has a box over his head, or they'd all lie on each other's faces. What matters more takes the place of the other one."""
        if self.talker and self.time < self.hushed and self.talker[0] is not who:
            if self.talker[1] >= matters:
                return
            self.talker[0].hush()
        self.talker, self.hushed = (who, matters), self.time + seconds
        who.say(text, seconds, picture)

    def acts(self, who, dt):
        far = self.hangs - who.x
        near = abs(far)
        there = self.new <= 0 and self.up <= 0
        who.full -= dt
        who.mad = max(0, who.mad - dt / 3)
        if who.state in ("in", "hops"):
            return
        if who.odd and who.state in ("snacks", "chews") and abs(who.x - self.door()) < 84:
            who.x += (1 if who.x >= self.door() and self.door() < 480 else -1) * 66 * dt
        if who.state in ("snacks", "chews", "sulks"):
            who.close = who.close + dt if who.full <= 0 and there and near < SEES else 0
            if who.close > 0.14:
                who.state, who.lost, who.close = "runs", 0, 0
                who.holds = None
                who.hop(12, 0.2)
            return
        # they run after it, and the closer it is the faster
        who.lost = who.lost + dt if not there and self.new > 0 or near > LOSES else 0
        if who.lost > (0.5 if who.odd else 0.9):
            who.state, who.full, who.close, who.v = "snacks", 0.5, 0, 0
            self.looks(who, False)
            self.tells_us(who, "?", 0.7, matters=0)
            return
        want = (max(80, 240 - 1.1 * near) if near < LOSES else 150) * who.late * (1 if far > 0 else -1)
        # nobody runs into the one in front
        for other in self.friends:
            if other is not who and other.state == "runs" and 0 < (other.x - who.x) * (1 if far > 0 else -1) < 17:
                want *= 0.55
        if near < BITES:                               # right under it they look up first, and that's the moment to pull
            want *= 0.5
        who.v += (want - who.v) * min(1, dt * 8)
        who.x += who.v * dt
        self.looks(who, near < 62)
        who.close = who.close + dt if near < BITES and there else max(0, who.close - dt * 1.5)
        if who.close > who.waits:
            who.waits = self.patient()
            self.bites(who)

    def looks(self, who, up):
        """Both arms up when it's nearly there."""
        name = who.picture if who.odd else "star-%d" % who.i if up else LINE[who.i]
        if who.picture != name:
            who.picture = name
        who.flip = up and who.v < 0 and not who.odd
        if up and who.z <= 0 and not who.odd:
            who.hop(9, 0.22)

    def bites(self, who):
        who.state, who.full, who.close, who.v = "chews", 2.1, 0, 0
        self.looks(who, False)
        who.holds = "bread"
        self.burst("hearts", (who.x, who.y - 74), 4)      # no box, it would lie on the face of whoever is behind
        self.sound("crate")
        self.streak = 0
        self.loses(1.3, "Somebody took a bite! Pull up sooner.")

    def loses(self, wait, why):
        """A piece of it is gone, and after the third one he needs a new pretzel. Before the first one is in, nothing can go wrong."""
        self.pretzel.wiggle()
        if self.stop or self.count:
            self.left_over -= 1
            self.pretzel.picture = "bitten"
        if self.left_over <= 0:
            self.new, self.pretzel.alpha = wait, 0
            why = "Pretzel's gone! A new one's coming."
        self.tells_why(why)

    def gets_in(self, who, counts, wait=0):
        """Through the door, and then there's a head in a window."""
        who.state, who.holds = "hops", None
        yield wait
        self.looks(who, False)
        if who.odd:
            yield who.toss(self.door(), TRAIN + 2, 0.4, 46)
            self.tells_us(who, "Wrong train!", 1.2, matters=2)
            yield 1.1
            x = self.door()
            yield who.toss(x + (96 if x < 480 else -96), 262, 0.45, 34)
            who.home = who.x
            who.state, who.full = "snacks", 2.5
            return
        x = self.door()
        yield who.toss(x, TRAIN + 2, 0.36, 52)
        self.sound("step_metal")
        who.state = "in"
        who.alpha = 0
        free = [w for w in WINDOWS if w not in [head.home for head in self.heads]]
        at = min(free, key=lambda w: abs(w - x))
        head = Actor("head-%d" % who.i, at, TRAIN - 1, z=60, shadow=False)
        head.home = at
        head.hop(8, 0.25)
        self.heads.append(head)
        if counts:
            self.count += 1
            self.told_count()
            if self.count >= self.need:
                self.earn(1)

    # ---- what gets in the way ----------------------------------------------------------------------------------------

    def cart(self):
        """A cart full of suitcases rolls over the platform, and when he pulls in time they all jump over it."""
        for side in (1, -1):
            cart = Actor("cart", -80 if side > 0 else 720, 292)
            cart.say("Watch out!", 1.5)
            self.gulls.append(cart)
            cart.v, cart.what = 215 * side, "cart"
            yield 7

    def gull(self):
        side = random.choice((-1, 1))
        gull = Actor("gull-flap", 320 - 380 * side, 150, layer="air", flip=side < 0)
        gull.v, gull.what, gull.got = 190 * side, "gull", False
        self.sound("gull")
        self.gulls.append(gull)

    def gull_flies(self, it, dt):
        if it.what == "cart":
            it.x += it.v * dt
            for who in self.friends:
                if who.state in ("runs", "snacks", "chews") and abs(who.x - it.x - 20 * (1 if it.v > 0 else -1)) < 24 and who.z < 16 and who.full < 1.5:
                    who.state, who.full, who.v = "sulks", 1.6, 0
                    self.looks(who, False)
                    who.jump(46, 0.6)
                    self.tells_us(who, "Hey!", 0.8)
        else:
            it.picture = "gull" if int(self.time * 8) % 2 else "gull-flap"
            it.x += it.v * dt
            goal = HANGS - 24 if not it.got else 60
            it.y += clamp(goal - it.y, -90 * dt, 70 * dt)
            if not it.got and abs(it.x - self.hangs) < 18 and abs(it.y - HANGS + 24) < 26 and self.up <= 0 and self.new <= 0:
                it.got = True
                self.sound("gull")
                self.loses(1.3, "A gull took a bite! Pull up to dodge.")
        if abs(it.x - 320) > 420:
            self.gulls.remove(it)
            it.remove()

    # ---- from one station to the next --------------------------------------------------------------------------------

    def next_station(self, n):
        """He gets in as the last one. The train stays in the picture, and the station goes by."""
        self.call("Next stop: %s" % STOPS[n][4])
        self.thor.alpha = self.pretzel.alpha = 0
        self.line.points = []
        yield 0.2
        self.sound("door_close")
        self.open.alpha = self.light.alpha = 0
        self.sound("whistle_long")
        self.puffs((90, 330, 560))
        clacks = self.every(0.36, self.clacks)
        far, fast = 0, 0
        self.floor.picture, self.roof.picture = "station_floor_end", "station_roof_end"      # now you see where it stops
        while far > -900:
            fast = min(980, fast + 900 * self.dt)
            far -= fast * self.dt
            self.slips(far)
            self.shakes(fast)
            yield
        was = self.place
        self.set_up(n)
        self.floor.picture, self.roof.picture = "station_floor_start", "station_roof_start"
        self.fade(was, 0, 0.7)
        self.fade(self.place, 1, 0.7)
        if self.place == "night_town":
            self.rain = [Actor("rain_far", 320, 0, layer="screen", shadow=False), Actor("rain_far", 320, 0, layer="screen", shadow=False)]
        elif getattr(self, "rain", None):
            for it in self.rain:
                it.remove()
            self.rain = None
        far = 900
        while far > 1:
            fast = max(60, min(980, far * 2.6))
            far = max(0, far - fast * self.dt)
            self.slips(far)
            self.shakes(fast)
            yield
        self.slips(0)
        self.floor.picture, self.roof.picture = "station_floor", "station_roof"
        self.cancel(clacks)
        self.puffs((210, 450))
        self.train.y, self.inside.y = TRAIN, TRAIN - 2
        for head in self.heads:                        # and they all get off again
            head.remove()
        self.heads = []
        self.open.alpha = self.light.alpha = 1
        self.opens()
        self.tip = self.hangs = 200
        self.thor.x, self.thor.flip = 255, True
        self.thor.alpha = self.pretzel.alpha = 1
        self.thor.pop(1.15)

    def clacks(self):
        self.sound("rail")

    def puffs(self, spots, y=300, size=0.6):
        """Steam comes out from under the train and flies away."""
        for x in spots:
            puff = Actor("warm_smoke", x, y, alpha=0.75, scale=size, shadow=False, layer="air")
            puff.grow(size * 2.2, 1.4)
            self.run(self.drifts(puff))

    def drifts(self, puff):
        while puff.alpha > 0.05:
            puff.alpha -= 0.55 * self.dt
            puff.z += 26 * self.dt
            yield
        puff.remove()

    def shakes(self, fast):
        shake = math.sin(self.time * 21) * min(1, fast / 500)
        self.train.y, self.inside.y = TRAIN + shake, TRAIN - 2 + shake
        for i, head in enumerate(self.heads):
            head.y = TRAIN - 1 + shake * 1.6

    # ---- the train leaves --------------------------------------------------------------------------------------------

    def nobody_left(self):
        """She counts nine heads, so the train leaves. Only the ninth one isn't Thor."""
        self.call("Is everybody in?", "8 heads")
        self.tip = max(self.tip, 140)
        yield 0.6
        free = [w for w in WINDOWS if w not in [head.home for head in self.heads]]
        her = ([head for head in self.heads if head.picture == "head-1"] or self.heads)[0]
        her.say("Six, seven, eight...", 1.3)
        yield 1.2
        ninth = Actor("sloth-head", free[-1], TRAIN - 1, z=58, shadow=False)
        ninth.home = free[-1]
        ninth.hop(8, 0.25)
        self.heads.append(ninth)
        self.sound("cloth")
        yield 0.6
        self.call("Is everybody in?", "9 heads")
        her.say("Nine! That's everybody!", 1.6)
        yield 1.3
        self.sound("door_close")
        self.open.alpha = self.light.alpha = 0
        for name in ("shore_bank", "sea_1", "sea_2"):
            self.fade(name, 1, 0)
        self.path = Actor("sun_on_sea", 287, 298, layer="floor", shadow=False)
        self.sound("whistle_long")
        self.puffs((90, 330, 560))
        # on the balcony of the last car stands the one who was number nine
        self.car_in = Actor("last_car_inside", -900, TRAIN + 14, shadow=False)
        self.car = Actor("last_car", -900, TRAIN + 16, shadow=False)
        self.sloth = Actor("sloth-grabs", -900, TRAIN + 16.1, z=45, shadow=False)
        clacks = self.every(0.36, self.clacks)
        gone = fast = 0
        while gone < 1470:
            fast = min(560, fast + 380 * self.dt)
            gone += fast * self.dt
            shake = math.sin(self.time * 21) * min(1, fast / 400)
            self.train.x = self.inside.x = PARKED + 528 + gone
            self.train.y, self.inside.y = TRAIN + shake, TRAIN - 2 + shake
            for head in self.heads:
                head.x, head.y = head.home + gone, TRAIN - 1 + shake * 1.6
            self.car.x = self.car_in.x = PARKED - 225 + gone
            self.sloth.x = self.car.x - 187
            if not self.taken and self.sloth.x > self.hangs + 24:
                self.taken = True
                self.sound("pick")
                self.sloth.say(None, 1.4, "says-heart")
            yield
        self.cancel(clacks)
        for it in self.heads + [self.train, self.inside]:
            it.remove()
        self.heads = []
        # and then it's quiet, and the line gets longer and longer
        self.call()
        self.gull = Actor("gull-flap", 660, 30, layer="air", flip=True, shadow=False)
        self.gull.glide(self.thor.x - 6, SEAT - 80, 0.9)
        yield 0.9
        self.gull.picture = "gull-standing"
        self.sound("gull")
        yield 0.4
        self.thor.say("Wait. I'm the ninth one!", 1.7)
        yield 1.5

    # ---- on two planks behind the train --------------------------------------------------------------------------------

    def ski(self):
        """The line gets tight, and he doesn't let go."""
        x = self.thor.x
        for bank in self.stuff[3:7]:                   # behind this station comes the sea
            bank.remove()
        self.floor.picture, self.roof.picture = "station_floor_end", "station_roof_end"
        del self.stuff[3:7]
        self.sound("rope")
        self.shake(5, 0.25)
        while self.slack > 0:
            self.slack -= 260 * self.dt
            yield
        for it in (self.thor, self.pretzel):
            it.remove()
        self.thor = Actor("thor", x, SEA, layer="air", face="east", shadow=False)
        self.thor.play("grabs", stay=True)
        self.planks = Actor("planks", x, SEA + 1, layer="air", shadow=False, alpha=0)
        self.star = Actor("starfish", x, SEA, layer="air", shadow=False, alpha=0)
        self.wake = [Line([], "#ffe9cf", 2, layer="floor"), Line([], "#f3a9a0", 1, layer="floor")]
        self.heads = [Actor("head-%d" % i, 900, WHEELS + 15, z=82, shadow=False) for i in (1, 6)]
        self.heads[0].home, self.heads[1].home = 62, 6
        self.gull_x, self.gull_y = self.gull.x, self.gull.y
        self.plate.remove()
        self.plate = KeyPlate(None, "", self.thor, 0, 0)
        self.call("Hold on!")
        self.car_x, self.near, self.air, self.on_water = CAR + 520, x, SEA - SEAT, True
        self.sound("whoosh")
        since = 0
        while since < 1.6:
            since += self.dt
            t = min(1, since / 1.6)
            self.speed = min(480, self.speed + 640 * self.dt)
            self.near = x + (START - x) * t + 190 * math.sin(t * math.pi)
            self.air = (SEA - SEAT) * (1 - t) + 380 * t * (1 - t)
            self.leans = 360 * t
            self.car_x = CAR + 520 * (1 - t) ** 2
            yield
        self.calm = 1 - 0.08 * self.ease
        self.leans, self.speed = 0, 270 * self.calm
        self.falls_in(True)
        while self.under > 0:
            yield
        for it in self.stuff + self.friends:
            it.remove()
        self.stuff, self.friends = [], []
        self.steers = True
        since, wait, n, was = 0, 2.2, 0, None
        self.heave = self.every(6, self.heaves_ho)
        while since < RIDE:
            since += self.dt
            self.speed = (270 + 170 * since / RIDE) * self.calm
            left = max(0, RIDE - since)
            self.to_ramp = left * (440 + self.speed) / 2 + 300
            wait -= self.dt
            if wait <= 0:
                kind = ("log", "buoy", "log", "pier")[n] if n < 4 else random.choice([k for k in ("buoy", "log", "seals", "pier") if k != was])
                self.floats_by(kind)
                if n > 6 and not self.ease and kind == "log" and random.random() < 0.5:      # two of them, for one long jump
                    self.floats_by("log", 104)
                was, n = kind, n + 1
                wait = 2 - 0.75 * since / RIDE + 0.25 * self.ease
            self.tells()
            yield
        self.cancel(self.heave)
        self.sound("whistle_long")
        self.heads[0].say("Last stop! Take the ramp!", 2)
        while [it for it in self.floating if not it.done]:
            yield
        yield from self.takes_off()

    def tells(self):
        """The ramp comes at the same time for everybody, and until then he should be as close as he can."""
        feet = 20 * max(1, math.ceil(self.to_ramp / 260))
        tell(self, self.oops if self.time < self.news else ("Point at the train to get closer!" if self.by_mouse else "Hold right to get close to the train!") if self.near < 300 else "Stay right behind the train!", "%d feet to the ramp" % feet)

    def heaves_ho(self):
        """The sloth helps. He's just not in a hurry."""
        self.sloth.say("Heeeeeave", 1.4)
        yield 1.6
        self.sloth.say("ho.", 0.8)
        self.sloth.hop(6, 0.3)
        self.heaves = 26

    def floats_by(self, kind, later=0):
        it = Actor(kind, self.camera + 700 + later, SEA + (9 if kind == "pier" else 3), layer="air", shadow=False)
        it.what, it.done = kind, False
        self.floating.append(it)
        if kind == "pier" and self.jumped < 9:
            self.heads[0].say("Don't jump here!", 1.3)
        return it

    def skis(self, dt):
        """Once every step, as long as there's water under him."""
        self.camera += self.speed * dt
        if self.under > 0:
            self.under -= dt
            if self.under <= 0:
                self.air, self.rises = 1, 235
                self.planks.alpha = 1
                self.sound("plop")
                self.burst("drops", (self.camera + self.near, SEA - 8), 12)
        elif self.air > 0 and not self.on_ramp and (self.steers or self.rises):
            high = self.held("space") or self.by_mouse and self.mouse_down
            self.rises -= (780 if high and self.rises > 0 else 1000 - 80 * self.ease) * dt
            self.air += self.rises * dt
            if self.air <= 0:
                self.air = self.rises = 0
                self.burst("drops", (self.camera + self.near - 6, SEA), 5)
                if self.wish > 0:
                    self.jumps()
        self.wish -= dt
        if self.steers:
            self.climbs(dt)
        self.passes()
        self.puts(dt)

    def climbs(self, dt):
        """Hand over hand along the line."""
        want = self.arrows[0]
        self.by_mouse = not want and (self.by_mouse or self.mouse_moved)
        if self.by_mouse and self.mouse:
            far = self.mouse[0] - self.camera - self.near
            want = 1 if far > 14 else -1 if far < -14 else 0
        if self.under > 0:
            want = 0
        self.wants = want
        fast = 5 + (22 if want > 0 else -115 if want < 0 else 0)
        if self.back > 0:
            self.back -= 60 * dt
            fast = -60
        elif self.heaves > 0:
            self.heaves -= 60 * dt
            fast += 60
        self.near = clamp(self.near + fast * dt, 70 - self.pan, CLOSE - self.pan)
        lean = -13 + (5 * math.sin(self.time * 9) if want > 0 else -7 if want < 0 else 0) if self.air <= 0 else 12 if self.rises < 0 else -20
        self.leans += (lean - self.leans) * min(1, dt * 9)

    def jumps(self):
        if self.on_ramp or self.ramp_near:
            self.boost = True
        elif self.steers and self.under <= 0:
            if self.air > 0:
                self.wish = 0.14
                return
            self.rises, self.air, self.wish = 355, 0.1, 0
            self.jumped += 1
            self.sound("whoosh")
            self.burst("drops", (self.camera + self.near, SEA), 6)

    def passes(self):
        for it in list(self.floating):
            it.z = 1.5 * math.sin(self.time * 3 + it.x) if it.what != "pier" else 0
            far, (wide, tall) = it.x - self.camera - self.near, THINGS[it.what]
            if not it.done and abs(far) < wide:
                if self.under > 0:
                    it.done = True
                elif self.air > 14 if it.what == "pier" else self.air < tall:
                    it.done = True
                    if it.what == "pier":
                        self.sound("knock")
                    self.oops, self.news = ("You hit the pier! Don't jump there." if it.what == "pier" else "You fell in! Jump over the %s." % it.what if self.air <= 0 else
                                            "You fell in! Jump a bit sooner." if self.rises > 0 else "You fell in! Jump a bit later."), self.time + 2
                    self.falls_in()
                    it.wiggle()
            elif not it.done and far < -wide:
                it.done = True
                self.good((self.camera + self.near, SEA - self.air - 60), 5)
                if it.what == "buoy":
                    self.sound("buoy")
                elif it.what == "seals":
                    it.hop(12, 0.3)
                    it.say("Arf! Arf!", 1)
            if far < -self.near - 90:
                self.floating.remove(it)
                it.remove()

    def falls_in(self, big=False):
        """Splash, and for a second there's nothing but a line that goes into the water."""
        self.under, self.air, self.rises, self.wish = 0.95, 0, 0, 0
        x = self.camera + self.near
        self.burst("drops", (x, SEA - 6), 22 if big else 14)
        self.puffs((x,), SEA + 8, 0.7 if big else 0.4)
        self.sound("splash_big" if big else "splash")
        self.shake(5 if big else 3, 0.25)
        if self.steers:
            self.falls += 1
            self.out_of_reach(3)
            self.back = 46
            self.streak = 0
            self.star.alpha = 1

    def paw(self):
        """The end of the line that isn't his."""
        side = -1 if self.sloth.flip else 1
        return self.sloth.x - 38 * side, self.sloth.y - self.sloth.z - 18

    def puts(self, dt):
        """Everything goes along with the view: the train, the line, and Thor on his planks."""
        cam, shake = self.camera, math.sin(self.time * 21) * min(1, self.speed / 300)
        x, y = cam + self.car_x, WHEELS + 16 + shake
        self.car.x, self.car.y, self.car_in.x, self.car_in.y = x + 99, y, x + 99, y - 2
        self.sloth.x, self.sloth.y = x - 88, y + 0.1
        for head in self.heads:
            head.x, head.y = x + head.home, y - 1 + shake
        if self.train and not self.train.gone:
            self.train.x = self.inside.x = x + 852
            self.train.y, self.inside.y = WHEELS + shake, WHEELS - 2 + shake
            for head in self.riders:
                head.x, head.y = x + 574 + head.home, WHEELS - 1 + shake * 1.6
        self.path.x, self.path.flip = cam + 287, int(self.time * 4) % 2 == 0
        if self.thor.gone:
            return
        wet, me = self.under > 0, cam + self.near
        bob = 1.6 * math.sin(self.time * 11) if self.air <= 0 else 0
        self.thor.x, self.thor.z, self.thor.angle, self.thor.alpha = me, self.air + 3 + bob, self.leans, 0 if wet else 1
        self.planks.x, self.planks.z, self.planks.angle = me + 4, self.air + bob, self.leans * 0.5
        if wet:
            self.planks.alpha = 0
        self.star.x, self.star.z = me - 2, self.air + 46 + bob if not wet else 1      # and while he's gone it swims
        # the gull doesn't care where it sits, as long as it's him
        sits = not wet and self.air < 100
        goal = (self.near - 3, SEA - self.air - 50 - bob) if sits else (self.near - 40 + 20 * math.sin(self.time * 3), SEA - 118)
        close = sits and abs(goal[0] - self.gull_x) + abs(goal[1] - self.gull_y) < 14
        quick = 1 if close else min(1, dt * 7)
        self.gull_x += (goal[0] - self.gull_x) * quick
        self.gull_y += (goal[1] - self.gull_y) * quick
        self.gull.picture = "gull-standing" if close else "gull" if int(self.time * 9) % 2 else "gull-flap"
        self.gull.x, self.gull.y, self.gull.flip = cam + self.gull_x, SEA + 0.5, False
        self.gull.z = SEA - self.gull_y
        # the line is tight, so it's straight, and under water only a bit of it can be seen
        paw, hand = self.paw(), (me + 13, SEA - self.air - 24 - bob)
        if wet:
            hand = me + 6, SEA + 2
        self.line.points = [paw, ((paw[0] + hand[0]) / 2, (paw[1] + hand[1]) / 2 + 3 + 2 * math.sin(self.time * 30)), hand] if not self.on_board else []
        if self.air <= 0 and not wet and self.planks.alpha and not self.on_board:
            w = [2 * math.sin(self.time * 13 + i * 1.7) for i in range(4)]
            for k, line in enumerate(self.wake):
                line.points = [(me - 14, SEA - 1), (me - 52, SEA + 2 + 4 * k + w[0]), (me - 100, SEA + 3 + 7 * k + w[1]), (me - 170, SEA + 4 + 9 * k + w[2])]
            if int(self.time * 60) % 7 == 0:
                self.burst("drops", (me - 16, SEA - 2), 2)
        else:
            for line in self.wake:
                line.points = []
        self.shows_way(dt, me)

    def shows_way(self, dt, me):
        """Space gets bright when it's time to jump over something, and the arrow comes when he isn't climbing."""
        if self.on_ramp or self.ramp_near:
            return self.plate.show("click" if self.by_mouse else "space", "Jump!", now=self.on_ramp or not self.boost)
        if not self.steers or self.under > 0:
            return self.plate.show()
        self.still = 0 if self.wants > 0 else self.still + dt
        soon = [it for it in self.floating if not it.done and it.x > me - 10]
        first = min(soon, key=lambda it: it.x) if soon else None
        far = (first.x - me) / max(60, self.speed) if first else 9
        if first and far < 1.3 and self.air <= 0 and (self.jumped < 6 or self.ease or self.falls):
            if first.what != "pier":
                return self.plate.show("click" if self.by_mouse else "space", "Jump", now=far < 0.62)
            return self.plate.show()
        if self.near + self.pan < 330 and self.wants <= 0 and (self.near < START + 40 or self.still > 2):
            return self.plate.show("mouse" if self.by_mouse else "right", "Get closer")
        self.plate.show()

    to_ramp = 9999
    on_board = False
    wants = pan = 0                                    # pan is how far the view has moved along the train

    # ---- the last stop ------------------------------------------------------------------------------------------------

    def takes_off(self):
        """The train stops at the end of the line. He doesn't, and there's a ramp."""
        self.train, self.inside = Actor("train", 2000, WHEELS, shadow=False), Actor("train_inside", 2000, WHEELS - 2, shadow=False)
        self.riders = []
        for i, spot in ((0, 0), (2, 1), (3, 6), (4, 7), (5, 8), (7, 9)):       # the other two are still back there with the sloth
            head = Actor("head-%d" % i, 2000, WHEELS - 1, z=60, shadow=False)
            head.home = SEATS[spot]
            self.riders.append(head)
        ramp = Actor("sea_ramp", self.camera + 730, SEA + 12, layer="air", shadow=False)
        while ramp.x - self.camera - self.near > 56 or self.under > 0 or self.air > 30:
            tell(self, "Take the ramp, and jump at the top!", "Click on the ramp" if self.by_mouse else "Press Space on the ramp")
            self.ramp_near = ramp.x - self.camera - self.near < 170 and self.under <= 0 and self.air <= 30
            step = min(120 * self.dt, 120 - self.pan, max(0, self.near - 50))              # the view moves over, so he flies right in front of the sun
            self.pan, self.car_x, self.near = self.pan + step, self.car_x - step, self.near - step
            yield
        self.steers, self.on_ramp, self.ramp_near = False, True, False
        self.slow(0.5, speed=0.5)
        self.sound("step_wood")
        up = 0
        while up < 1:
            up = (self.camera + self.near - ramp.x + 56) / 104
            self.air, self.leans = max(0, 58 * min(1, up)), -26
            yield
        self.on_ramp = False
        near = self.near + self.pan + (90 if self.boost else 0)
        self.lands = "car" if near >= 285 else "rail" if near >= 205 else "sea"
        # the best second of all four years: right in front of the sun everything gets slow, and nothing else is in the picture
        self.call()
        self.sound("whoosh")
        self.burst("drops", (self.camera + self.near, SEA - 60), 16)
        self.slow(1.7, speed=0.4)
        to_x, to_up = {"car": (BALCONY, SEA - 155), "rail": (BALCONY - 46, 100), "sea": (min(290, self.near + 90), 0)}[self.lands]
        x, up, over, since, car = self.near, self.air, {"car": 78, "rail": 92, "sea": 150}[self.lands], 0, self.car_x
        braked = False
        while since < 1.35:
            since += self.dt
            t = min(1, since / 1.35)
            self.speed = max(0, 440 * (1 - t * 1.15))
            # the view goes along with him, so the train is on the right again and he's in the middle
            self.car_x = car + (BALCONY + 88 - car) * t * t * (3 - 2 * t)
            self.near = x + (to_x - x) * t + 4 * (300 - (x + to_x) / 2) * t * (1 - t)       # at the top he's right in front of the sun
            self.air = up + (to_up - up) * t + 4 * over * t * (1 - t)
            self.leans = -26 + 386 * t if self.lands == "car" else -26 + 40 * t
            if t > 0.45 and not braked:
                braked = True
                self.sound("metal")
            if t > 0.45 and int(self.time * 60) % 6 == 0:
                self.burst("sparks", (self.camera + self.car_x - 60, WHEELS), 4)
            yield
        self.speed, self.leans = 0, 0
        yield from getattr(self, "lands_" + self.lands)()

    def dry(self):
        """The third star is for getting back on by himself, and for never falling in on the way."""
        if self.falls == 0:
            self.earn(3)

    def lands_car(self):
        """Right into the arms of number nine."""
        self.gets_on()
        self.dry()
        yield 0.9

    def lands_rail(self):
        """Not quite. He hangs on the railing, and number nine is in no hurry to pull him up."""
        self.shake(4, 0.2)
        self.sound("metal")
        self.sloth.say("Heeeeeave", 1)
        since, x, up = 0, self.near, self.air
        while since < 1.1:
            since += self.dt
            t = min(1, since / 1.1)
            self.leans = 14 * math.sin(since * 9) * (1 - t)
            self.near, self.air = x + (BALCONY - x) * t * t, up + (SEA - 155 - up) * t * t
            yield
        self.gets_on()
        self.dry()
        yield 0.9

    def lands_sea(self):
        """Not far enough, but there's still somebody at the other end of the line."""
        self.steers = True                             # so it counts as one more time under water
        self.falls_in(True)
        self.steers, self.back = False, 0
        self.sloth.say("Heeeeeave", 0.9)
        yield 0.9
        self.under, self.air, self.rises = 0, 0.01, 0
        self.planks.alpha = 0
        self.sound("rope")
        x, since = self.near, 0
        while since < 0.7:
            since += self.dt
            t = min(1, since / 0.7)
            self.near, self.air = x + (BALCONY - x) * t, (SEA - 155) * t + 160 * t * (1 - t)
            self.leans = -20 * (1 - t)
            yield
        self.gets_on()
        yield 0.9

    def gets_on(self):
        self.near, self.air, self.leans, self.rises, self.on_board = BALCONY - 4, SEA - 156, 0, 0, True
        x = self.camera + self.near
        self.shake(4, 0.2)
        self.sound("crate")
        self.thor.remove()
        self.planks.remove()
        self.thor = Actor("thor", x, SEA, layer="air", face="south", shadow=False)
        self.line.points = []
        self.puts(0)
        self.thor.pop(1.2)
        self.burst("hearts", (x, SEA - self.air - 50), 8)
        self.sloth.picture = "sloth-holds"
        self.sloth.say(None, 1.6, "says-heart")
        self.heads[0].say("Thor? Then who's number nine?", 1.7)

    def ten(self):
        """The view goes along the train. Eight heads, then his, and then somebody who's never in a hurry."""
        self.call("Is everybody in?")
        yield 0.7
        self.thor.remove()
        for it in (self.star, self.gull):
            it.alpha = 0
        self.sloth.alpha = 0
        # they all go up to the front, from window to window
        her, him = self.heads[0], Actor("sloth-head", 0, WHEELS - 1, z=58, shadow=False)
        me = Actor("thor", 0, WHEELS - 1, z=53, face="east", shadow=False)
        self.riders += [her, self.heads[1], me, him]
        her.home, self.heads[1].home, me.home, him.home = -512, -568, -640, -650
        her.z = self.heads[1].z = 60
        self.heads = []
        x, since, said = self.car_x, 0, 0
        while him.home < SEATS[5]:
            since += self.dt
            t = min(1, since / 3)
            self.car_x = x - (x + 588) * t * t * (3 - 2 * t)
            self.speed = min(70, self.speed + 40 * self.dt)
            for head, spot, fast in ((her, 3, 330), (self.riders[7], 2, 300), (me, 4, 290), (him, 5, 215)):
                head.home = min(SEATS[spot], head.home + fast * self.dt)
            if said == 0 and her.home >= SEATS[3]:
                said = 1
                self.call("Is everybody in?", "8 heads")
                her.say("Eight...", 1)
            if said == 1 and me.home >= SEATS[4]:
                said = 2
                me.face = "south"
                self.call("Is everybody in?", "9 heads")
                her.say("Nine!", 1)
            yield
        self.call("Everybody's in!", "10 heads")
        her.say("Ten! NOW that's everybody!", 2.2)
        self.sound("cheer_kids")
        for i, head in enumerate(self.riders):
            head.hop(9, 0.3)
            self.burst("hearts", (head.x, WHEELS - 100), 2)
        yield 1.6
        him.say("Zzz", 2)
        yield 1.2
        how = {"car": "You landed right on the train", "rail": "You hung on the railing", "sea": "The sloth had to pull you out"}[self.lands]
        wet = "and you never fell in." if not self.falls else "and you fell in once." if self.falls == 1 else "and you fell in %d times." % self.falls
        best = max(self.counts)
        if best < self.need:
            self.finish("Ten heads, but it took too long", "The most you got back in at one stop was %d. You need %d for a star." % (best, self.need))
        else:
            self.finish("Ten heads!", "You got %d of 8 back in at the last stop." % self.counts[-1], "%s, %s" % (how, wet))

    def demo(self):
        """Behind the start sign he fishes the first one back in."""
        yield self.until(lambda: self.fishing, 4)
        yield 0.7
        yield self.hold("right", 0.62)
        yield 0.35
        yield self.tap("space")
        yield 1.6
        yield self.hold("right", 0.8)
        yield 1
