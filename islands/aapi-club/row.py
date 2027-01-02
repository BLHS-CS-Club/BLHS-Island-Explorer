"""AAPI Club, year 1. Twenty eight people sit in three rows, and a move runs through them like a wave. When it gets to him he does it too, and everybody behind him does what he did."""
import math
import random

from minigame import Actor, Board, Game, KeyPlate, Words, clamp, pictures

SITS = ("rest", "right", "left", "up", "down", "look", "asleep")
STANDS = ("rest", "right", "left", "up", "down")
KIDS = 27
pictures("kids.png", 96, 88, ["kid%d_%s" % (k, p) for p in SITS for k in range(KIDS)] + ["kid%d_s%s" % (k, p) for p in STANDS for k in range(KIDS)], whole=True)
pictures("row_thor.png", 96, 96, ["me_" + p for p in STANDS] + ["me_s" + p for p in STANDS], whole=True)
pictures("row_signs.png", 232, 132, "sign_sea sign_birds sign_low sign_canoe", whole=True)
pictures("row_sail.png", 432, 214, ["sail%d" % n for n in range(6)], whole=True)
pictures("row_decks.png", 688, 146, "deck_rain deck_snow deck_sun deck_night", whole=True)
pictures("row_rain_sea.png", 688, 54, ["rain_sea%d" % n for n in range(4)], whole=True)
pictures("row_snow_sea.png", 688, 60, ["snow_sea%d" % n for n in range(4)], whole=True)
pictures("row_sun_sea.png", 688, 103, ["sun_sea%d" % n for n in range(4)], whole=True)
pictures("row_glow.png", 72, 72, "warm", whole=True)
# the bay in thirteen pieces, and every piece five times: with a fifth of its people, with two fifths and so on
PIECES, LEVELS = 13, 5
pictures("row_lights.png", 73, 152, ["lights%d_%d" % (n, k + 1) for k in range(LEVELS) for n in range(PIECES)], whole=True)
SEATS = (9, 37, 58, 65, 61, 68, 64, 58, 61, 69, 56, 35, 9)       # how many of the 650 sit in every piece
COME = (6, 2, 10, 4, 8, 11, 1, 3, 9, 5, 7, 0, 12)                # and in which order they come along

# every morning has its own place: how high its painting hangs, where its water begins, and the light on the left and on the right end of the row
PLACES = {"rain": (-26, 168, "#6675ad", "#8088b4"), "snow": (-34, 154, "#8b9ac6", "#c9c3cc"), "sun": (-42, 103, "#6a7ab8", "#ffd0a4"), "night": (0, 0, "#7480b6", "#7480b6")}

# who sits where, from the left to the right. the back row, the middle one and the front one, where None is Thor
ROWS = ((222, 64, (12, 11, 21, 3, 10, 24, 1, 14, 26)), (254, 32, (22, 16, 19, 8, 13, 17, 23, 25, 2, 20)), (290, 64, (0, 9, 15, 7, 4, None, 5, 18, 6)))
THOR = 5                                               # he's the sixth one from the left, and there are three on his right
# one letter is one beat, * holds the one before it and . means everybody sits still. L R is the sea, U the birds and D the canoe
MOVES = {"L": "left", "R": "right", "U": "up", "D": "down"}
SHOWS = {"L": "sea", "R": "sea", "U": "birds", "D": "canoe"}
MONDAYS = ("U . D . U D . U D U D .", "L R . L R L R . L R L R . .", "U * . D D D . U * U * . D D D . L R U * .")
DANCE = "L R L R U * U * D D D . D D D ."
LAST = "U * D D D . L R L R D D D . U * L R L R U *"
CLOSE, FINE, LATE = 0.1, 0.2, 0.34                    # how many seconds he may be off
FULL, OK, SLOW, MISSED = 16, 6, 4, 2                   # how many people that brings along, and how many it costs
WRONG = (2, 4, 8, 10)                                  # one wrong key is cheap, and a row of them isn't
AHEAD = 1.1                                            # so many seconds before his turn he can see the key
NAMES = {"left": "Wave", "right": "Wave", "up": "Birds", "down": "Canoe"}
LIKE_ME = {"left": "Arms to this side, like me.", "right": "And now to the other side.", "up": "Arms up, like me.", "down": "Hands down, like me."}
AWAKE = ("I'm awake.", "What time is it?", "It's 8:30 already?", "I wasn't asleep.", "Is it Monday again?", "Which one was it?", "Okay, okay.")


class Kid:
    """Somebody in the row. What he does next is in todo, with the time when it gets to him."""

    def __init__(self, game, who, x, y):
        self.game, self.who, self.x, self.k = game, who, x, (x - 64) / 64
        self.body = Actor("kid%d_rest" % who, x, y, shadow=False, hops=False, tint="#8088b4")
        self.todo, self.pose, self.bumped, self.asleep, self.z = [], "rest", -9, False, None

    def show(self, pose):
        game = self.game
        if self.asleep:
            pose = "asleep"
        if pose == self.pose and pose != "rest":
            self.bumped = game.time
        self.pose = pose
        self.body.picture = "kid%d_%s%s" % (self.who, "s" if game.standing and pose in STANDS else "", pose)
        self.body.tint = game.tint_of(self) if pose in ("rest", "look", "asleep") else None
        if pose in MOVES.values():
            self.bumped = game.time

    def step(self, now):
        while self.todo and self.todo[0][0] <= now:
            pose = self.todo.pop(0)[1]
            self.show(pose)
            if pose in SOUNDS and not self.asleep and self.k == int(self.k):
                self.game.heard(pose)
        since = now - self.bumped
        self.body.z = (9 if self.pose == "up" else 5) * math.sin(since / 0.18 * 3.14) if since < 0.18 else 0

    def sleeps(self):
        self.asleep = True
        self.show("asleep")
        self.z = Words("z", self.x + 17, self.body.y - 52, color="#cfe0ff", hovers=3)

    def wakes(self, text=None):
        self.asleep = False
        if self.z:
            self.z.remove()
            self.z = None
        self.show("up")
        self.todo.append((self.game.time + 0.6, "rest"))
        if text:
            self.game.calls_out(self, text)


WIND = {"rain": 9, "snow": 4, "sun": 6, "night": 5}


def mix(a, b, k):
    """A color between two others."""
    return "#" + "".join("%02x" % int(int(a[n:n + 2], 16) * (1 - k) + int(b[n:n + 2], 16) * k) for n in (1, 3, 5))


SOUNDS = {"left": "arm", "right": "arm", "up": "claps", "down": "slaps"}


class Move:
    """One move on its way through the rows. due is when it gets to him."""

    def __init__(self, kind, at, due, way, beat, long, n):
        self.kind, self.at, self.due, self.way, self.beat, self.long, self.n, self.done = kind, at, due, way, beat, long, n, None


class Row(Game):
    title = "Monday, 8:30"
    how = "A move goes through the rows. Do it too when it gets to you, and the 650 people behind you come along."
    controls = [("arrows", "your arms go that way"), ("mouse", "press on that side of him")]
    arrows_by = "click"
    scene = "row_night"
    moves = []
    goals = (120, 450, 640)
    sounds_like = "sea"
    school = "In March 2026 the AAPI Club did a Samoan dance at the district's Community Cultural Celebration, and about 650 people came."

    # ---- the place

    def start(self):
        self.standing, self.beat, self.way = False, 0.75, 1
        self.hour, self.before, self.half = "rain", "rain", 1
        self.lights, self.fires = [], []
        self.air, self.deck = [], None
        self.new_place("rain")
        for a in self.air:
            a.alpha = 1
        self.before, self.half = "rain", 1
        self.sail = Actor("sail0", 210, 208, layer="floor", tint="#8492c4", shadow=False)
        self.sails = [self.sail]
        self.drops = [Actor("row_drops", 320 + 40 * n, 310 - 300 * n, layer="floor", alpha=0.8, shadow=False) for n in (0, 1)]
        self.flakes = [Actor("row_flakes", 320, 310 - 384 * n, layer="floor", alpha=0, shadow=False) for n in (0, 1)]
        self.lamp = Actor("warm", 553, 28, joint="middle", layer="floor", scale=2, alpha=0.6, shadow=False)
        self.beam = Actor("warm", 800, 246, joint="middle", layer="floor", scale=5, alpha=0, shadow=False)
        self.fire(96)
        self.dragon = Actor("row_dragon", 26, 222, joint="bottom", tint="#7a8cc0", shadow=False, layer="floor")
        self.leader = Actor("row_leader", 16, 293, shadow=False)
        self.kids, self.thor, self.sky = [], None, None
        for y, x, who in ROWS:
            for k in who:
                if k is None:
                    self.thor = Actor("me_rest", x, y + 0.5, shadow=False)
                else:
                    self.kids.append(Kid(self, k, x, y))
                x += 64
        self.neighbor = [k for k in self.kids if k.who == 4][0]
        self.next = [k for k in self.kids if k.who == 5][0]
        self.late_one = [k for k in self.kids if k.who == 6][0]
        # six on his left and nine on his right are asleep
        for k in self.kids:
            if k.who in (12, 21, 19, 13, 15, 16) or k.k > THOR and k.who != 26:
                k.sleeps()
        self.waves, self.runs, self.count, self.right_ones, self.row_of = [], [], 0, 0, 0
        self.pose, self.until_, self.held_up, self.last_press, self.seen = "rest", 0, False, -9, {}
        self.evening_on, self.alone, self.people, self.unled, self.answered, self.banged, self.ticks = False, True, 0, False, False, -9, None
        self.gulls, self.score, self.wrongs = [], 0, 0
        # after a lost round it's slower, and close counts for longer
        self.slower, self.wide = 1 + 0.04 * min(3, self.lost_rounds), 1 + 0.15 * min(3, self.lost_rounds)
        self.tip = KeyPlate(None, "", self.thor, 0, 38)
        self.big_tip = KeyPlate(None, "", None, 500, 88)

    def new_place(self, name):
        """The next painting goes behind the one that's there, and its water and its planks over it, so they can fade."""
        high, sea = PLACES[name][:2]
        self.old, self.air = self.air, []
        if name != "night":
            self.air = [Actor("row_" + name, 320, high, joint="top", layer="floor", shadow=False), Actor(name + "_sea0", 320, sea, joint="top", layer="floor", alpha=0, shadow=False)]
            if name == "sun":                          # a ship sails past the sun
                self.air.append(Actor("row_ship", 476, 112, layer="floor", alpha=0, shadow=False))
                for n in range(3):                     # and far away a few birds
                    self.air.append(Actor("gull", 700 + 26 * n, (74, 66, 82)[n], layer="floor", scale=0.45, alpha=0, tint="#4a2036", flip=True, shadow=False))
            elif name == "snow":                       # the lantern on the ship
                self.air.append(Actor("warm", 520, 141, joint="middle", layer="floor", scale=0.7, alpha=0, shadow=False))
        self.old_deck, self.deck = self.deck, Actor("deck_" + name, 320, 196 + 0.1 * len(self.old), joint="top", layer="floor", alpha=0 if self.old else 1, shadow=False)
        self.before, self.hour, self.half = self.hour, name, 0

    def new_light(self, sail, dragon):
        """Half a second, and it's another time of the day for everybody."""
        was, him = self.sail.tint or "#ffffff", self.dragon.tint or "#ffffff"
        for step in range(1, 11):
            k = self.half = step / 10
            for a in self.air[1:]:
                a.alpha = k
            for a in self.old:
                a.alpha = 1 - k
            self.deck.alpha = k
            self.sail.tint, self.dragon.tint = mix(was, sail, k), mix(him, dragon, k)
            for kid in self.kids:
                if kid.pose in ("rest", "look", "asleep"):
                    kid.body.tint = self.tint_of(kid)
            yield 0.05
        for a in self.old + [self.old_deck]:
            a.remove()
        self.old = []

    def fire(self, x):
        bowl = Actor("row_bowl", x, 212, scale=0.5, shadow=False, layer="floor")
        glow = Actor("warm", x, 213, z=24, scale=3.4, alpha=0.5, shadow=False, layer="floor", joint="middle")
        self.fires.append((Actor("row_flame", x, 212.5, z=26, scale=0.8, shadow=False, layer="floor", joint="bottom"), glow, bowl))

    def tint_of(self, kid):
        """The light on somebody who sits still. It's another one on the left than on the right, and whoever sits next to a fire is warm."""
        k = clamp((kid.x - 60) / 520, 0, 1)
        color = mix(PLACES[self.hour][2], PLACES[self.hour][3], k)
        if self.half < 1:
            color = mix(mix(PLACES[self.before][2], PLACES[self.before][3], k), color, self.half)
        near = min(abs(kid.x - f[0].x) for f in self.fires)
        return mix(color, "#f2bd8c", clamp(1.3 - near / 80, 0, 0.9))

    # ---- what he does

    def press(self, key):
        if key in MOVES.values():
            self.room = self.wide
            self.does(key)

    def click(self, x, y, thing):
        # like a cross around his chest, so nobody has to move far
        dx, dy = x - self.thor.x, y - self.thor.y + 32
        self.room = 1.4 * self.wide                    # a mouse has to get there first
        self.does(("right" if dx > 0 else "left") if abs(dx) > abs(dy) else "up" if dy < 0 else "down")

    def does(self, kind):
        """His arms move right away, and whoever comes after him does what he did."""
        now = self.time
        if self.alone and not self.answered:
            return self.the_first(kind)
        if self.unled:
            self.unled = False if kind == "up" else True
            return self.moves_arms(kind, 9 if kind == "up" else 0.4)
        near = [m for m in self.waves if m.done is None and abs(m.due - now) < self.late(m)]
        # the right move a bit late is still the right move, even when the next one is on its way
        near = [m for m in near if m.kind == kind] or near
        it = min(near, key=lambda m: abs(m.due - now)) if near else None
        if not it and now - self.last_press < 0.16:
            return                                     # the same press once more, because the key bounced
        was, self.last_press = self.last_press, now
        self.moves_arms(kind, self.beat * 0.62)
        self.passes(kind, now)
        if it and it.kind == kind:
            return self.was_right(it, abs(it.due - now), now > it.due)
        # the right key at the wrong time costs nothing, and when he was early he can still do it again
        if not it and self.evening_on and now - was > 0.3:
            for m in self.waves:
                if m.kind == kind and (m.done is None and m.due > now or m.done == "missed" and now - m.due < 0.9):
                    if m.done:
                        m.done = "late"
                    return self.float("Too late" if m.done else "Too early", self.over_them(), "plain")
        if it:
            it.done = "wrong"
        self.was_wrong()

    def moves_arms(self, kind, seconds):
        self.pose, self.until_, self.held_up = kind, self.time + seconds, kind == "up"
        self.thor.picture = "me_%s%s" % ("s" if self.standing else "", kind)
        self.thor.hop(7 if kind == "up" else 3, 0.16)
        self.sound({"up": "clap", "down": "slap"}.get(kind, "arms"))
        if kind == "down":
            self.shake(2, 0.1)

    def passes(self, kind, now):
        """The ones behind him don't know the dance either, so they do whatever he does."""
        if self.standing or self.alone:
            return
        for k in self.kids:
            far = (k.k - THOR) * self.way
            if far > 0:
                k.todo.append((now + far * self.beat / 4, kind))
                if kind != "up":
                    k.todo.append((now + far * self.beat / 4 + self.beat * 0.6, "rest"))

    def lets_go(self):
        self.pose, self.held_up = "rest", False
        self.thor.picture = "me_srest" if self.standing else "me_rest"

    def late(self, move):
        """How many seconds he may be off, and a bit less when the moves come fast."""
        return min(LATE, move.beat * 0.62) * self.room

    def was_right(self, it, off, late=False):
        it.done, off = "right", off / self.room
        self.wrongs = max(0, self.wrongs - 1)
        close = off <= CLOSE
        self.right_ones += 1
        if self.evening_on:
            got = FULL if close else OK if off <= FINE else SLOW
            self.people = min(650, self.people + got)
            self.float(("+%d" if off <= FINE else "A bit late +%d" if late else "A bit early +%d") % got, self.over_them(), "good" if close else "plain")
            self.runs.append((self.time + (0 if self.standing else 4.5 * self.beat / 4), it.kind, self.way, close))
        elif self.right_ones % 2 == 0:
            self.wake_one()
        if close:
            self.burst("sparks", (self.thor.x, self.thor.y - 40), 6)
        if self.standing and it.kind == "down":        # fifty six hands on the planks
            self.pushed += 1
            self.shake(5, 0.18)
            for x in (120, 250, 384, 510):
                self.burst("dust", (x, 286), 3)
        self.told()

    def over_them(self):
        """Where a number doesn't lie on anybody's face."""
        return (500, 124) if self.standing else (self.thor.x + 32, 152)

    def was_wrong(self):
        """Four heads turn and look at him."""
        self.wrongs += 1
        if self.evening_on:
            self.go_home(WRONG[min(len(WRONG), self.wrongs) - 1], "Wrong key")
        self.sound("oops")
        near = sorted((k for k in self.kids if not k.asleep), key=lambda k: abs(k.x - self.thor.x) + abs(k.body.y - self.thor.y))[:4]
        for k in near:
            k.todo = [t for t in k.todo if t[0] > self.time + 0.5]
            k.show("look")
            k.todo.insert(0, (self.time + 0.5, "rest"))
        if self.wrongs == 2:
            self.calls_out(self.neighbor, "Was that the new part?", 1.8)
        self.told()

    def go_home(self, many, why):
        """Some of them stop, but his first star stays with him once he has it."""
        many = min(many, max(0, self.people - (self.goals[0] if self.people >= self.goals[0] else 0)))
        self.people -= many
        self.float("%s -%d" % (why, many) if many else why, self.over_them(), "bad")

    def calls_out(self, kid, text, seconds=1.6):
        """What somebody in the row says hangs over the last row, so it doesn't lie on anybody's face."""
        spot = Actor(None, kid.x, 172, shadow=False)
        spot.say(text, seconds)
        self.after(seconds + 0.4, spot.remove)

    def wake_one(self):
        asleep = [k for k in self.kids if k.asleep]
        if not asleep:
            return
        who = min(asleep, key=lambda k: (k is self.late_one, abs(k.k - THOR) + (0 if k.k > THOR else 2)))
        n = self.count
        self.count += 1
        who.wakes("What? Which one?" if who is self.late_one else AWAKE[n % len(AWAKE)] if n % 2 == 0 else None)

    def awake(self):
        return sum(not k.asleep for k in self.kids)

    def told(self):
        """The line on top, and the number that counts."""
        if self.evening_on:
            self.score = self.people
            self.call("Do what the light shows" if self.standing else "Press the key when it gets to you", "%d of 650 are with you" % self.people)
        else:
            self.score = self.awake()
            self.call("Press the key when it gets to you", "%d of 27 are awake" % self.score)

    # ---- the dance

    def begins(self, letter, at, long, n):
        """A move starts at one end, and everybody does it a quarter of a beat after the one before."""
        kind, beat, way = MOVES[letter], self.beat, self.way
        off = 0 if self.standing else (THOR if way > 0 else 8 - THOR) * beat / 4
        it = Move(kind, at, at + off, way, beat, long, n)
        self.waves.append(it)
        for k in self.kids:
            far = k.k if way > 0 else 8 - k.k
            if self.standing or (k.k - THOR) * way <= 0:
                when = at + (0 if self.standing else max(0, far) * beat / 4)
                k.todo.append((when, kind))
                k.todo.append((when + beat * (1.55 if long else 0.6), "rest"))

    def his_turn(self, now):
        """The move that's next for him, or None."""
        for m in self.waves:
            if m.done is None and now < m.due + min(0.3, m.beat / 2):
                return m
        return None

    def shows_the_key(self, now):
        """The key for it is pale while it comes, and bright when it's there. When all of them stand, it's next to the drawing of light."""
        it = self.his_turn(now)
        if self.standing and not self.unled and self.ended is None:
            self.tip.show()
            self.big_tip.show(it.kind if it else None, NAMES[it.kind] if it else "", now=bool(it) and it.due - now < 0.3)
            if it:
                self.big_tip.alpha = max(0.85, self.big_tip.alpha)
                self.in_the_sky(it.kind)
            elif self.sky and not self.waves:
                self.no_sky(self.sky)
            return
        self.big_tip.show()
        if self.teaches or self.unled:
            self.tip.show(self.teaches if self.first_key else "up" if self.unled else None)
        else:
            self.tip.show(it.kind if it else None, now=bool(it) and it.due - now < 0.3)
            if it:
                self.tip.alpha = max(0.85, self.tip.alpha)         # somebody sits right behind it

    def dance(self, text, beat, way=1):
        """Everything begins so early that he sees the key for a whole second, also when it starts on his side."""
        self.beat = beat = beat * (self.slower if self.evening_on else 1)
        self.way = way
        ahead = max(0, AHEAD - (0 if self.standing else (THOR if way > 0 else 8 - THOR) * beat / 4))
        first, letters = self.time + max(0.4, ahead), text.split()
        self.ticks = first
        for n, letter in enumerate(letters):
            at = first + n * beat + ahead
            yield self.until(lambda: self.time >= at - ahead)
            if letter in MOVES:
                self.begins(letter, at, letters[n + 1:n + 2] == ["*"], n)
        yield self.until(lambda: self.time >= at + beat * (1 if self.standing else 1.4))
        self.ticks = None

    def in_the_sky(self, key):
        """A drawing out of light says what comes next."""
        kind = {"up": "birds", "down": "canoe"}.get(key, "sea")
        self.to_the_left = key == "left"
        if self.sky and self.sky.kind == kind:
            return
        if self.sky:
            self.no_sky(self.sky)
        self.sky = Actor("sign_" + kind, 320, 100, layer="floor", alpha=0.2, scale=0.7, shadow=False, joint="middle")
        self.sky.kind, self.sky.since, self.pushed = kind, self.time, 0
        if kind == "canoe":
            self.sky.x = 276
        self.sky.grow(1, 0.12)
        self.sound("whoosh")

    def on_the_sail(self, kind, key):
        """What the hands mean, on the sail for two seconds, and the key for it. In the evening he knows it already."""
        tip = KeyPlate(key, NAMES[key], None, 334, 112)
        a = Actor("sign_" + kind, 210, 209, z=106, joint="middle", layer="floor", alpha=0, shadow=False)
        for k in range(1, 9):
            a.alpha = k / 8
            yield 0.04
        for k in range(7):
            if kind == "birds":
                a.picture = "sign_low" if k % 2 == 0 else "sign_birds"
            elif kind == "sea":
                a.flip = k % 4 < 2
            else:
                a.x += 5
            yield 0.24
        for k in range(1, 9):
            a.alpha = 1 - k / 8
            yield 0.04
        a.remove()
        tip.remove()

    def no_sky(self, sign):
        if sign is self.sky:
            self.sky = None
        sign.remove()

    # ---- one morning after the other, and then the evening

    def play(self):
        yield from self.first()
        self.told()
        yield from self.dance(MONDAYS[0], 0.75)
        yield from self.next_monday("A week later", "snow", "#b4bfe0", "#a4b4dc")
        self.leader.say("Left and right, that's a wave.", 2.4)
        self.run(self.on_the_sail("sea", "left"))
        yield 0.4
        yield from self.learns("left")
        yield from self.learns("right")
        for k in self.kids:
            if k.who in (7, 4):
                k.sleeps()
        self.told()
        self.after(4, self.nap)
        yield from self.dance(MONDAYS[1], 0.7)
        for k in self.kids:
            if k.who in (7, 4) and k.asleep:
                k.wakes("Sorry." if k.who == 4 else None)
        yield from self.next_monday("Another week later", "sun", "#ffffff", "#b9b4d8")
        self.told()
        self.run(self.a_gull())
        half = MONDAYS[2].index("U * U *")
        yield from self.dance(MONDAYS[2][:half] + ".", 0.68)
        yield self.leader.glide(626, 293, 0.9)
        self.leader.say("Now it starts here.", 1.8)
        yield from self.dance(MONDAYS[2][half:], 0.68, -1)
        yield from self.evening()
        yield from self.dance(DANCE, 0.68)
        self.leader.glide(626, 293, 0.8)
        yield from self.dance(DANCE, 0.64, -1)
        yield from self.stand_up()
        yield from self.dance(DANCE[:DANCE.index(".") + 1], 0.62, 0)
        yield from self.dance(LAST, 0.58, 0)
        yield from self.the_last_one()

    def nap(self):
        """Even the dragon is tired."""
        self.dragon_sleeps = True
        z = Words("z", 74, 122, 2, "#cfe0ff", hovers=3)
        yield self.until(lambda: not self.dragon_sleeps, 13)
        z.remove()

    def first(self):
        """The leader claps, then the next one, then the next one, and at him it stops until he does it too. Then the same with the canoe."""
        self.call("Do what the person on your left does", None)
        self.sound("wave")
        yield 0.7
        self.leader.say("Just do what the person next to you does.", 2.4)
        yield 0.5
        yield from self.learns("up")
        self.next.wakes("I'm awake.")
        self.leader.say("Up, that's the birds.", 2)
        yield from self.on_the_sail("birds", "up")
        self.leader.say("Down, that's the canoe.", 2.4)
        self.run(self.on_the_sail("canoe", "down"))
        yield 0.3
        yield from self.learns("down")
        yield 0.4

    def learns(self, kind):
        """One move for the first time. It goes from one to the next in his row, and it only goes on when he has done it too."""
        self.call("Do what the person on your left does", None)
        self.teaches, self.alone, self.answered, self.first_key = kind, True, False, False
        front = [k for k in self.kids if k.body.y == 290 and k.k < THOR]
        for n, k in enumerate(front):
            if not k.asleep:
                k.show(kind)
                self.heard(kind, 1)
                if k is not self.neighbor:
                    k.todo.append((self.time + 0.9, "rest"))
                yield (0.42 if kind == "up" else 0.3) - 0.03 * n
        self.first_key = True
        while not self.answered:                       # while he thinks about it, the boy next to him shows it again
            yield self.until(lambda: self.answered, 3)
            if not self.answered:
                self.neighbor.show(kind)
                self.neighbor.body.say(LIKE_ME[kind], 1.8)
        self.teaches = None
        yield 0.35
        self.neighbor.show("rest")
        self.alone = False

    def the_first(self, kind):
        """That one can't go wrong. Any other key only makes the boy next to him do it once more."""
        if not self.first_key:
            return
        self.moves_arms(kind, 0.5)
        if kind != self.teaches:
            self.neighbor.show(self.teaches)
            self.neighbor.body.say(LIKE_ME[self.teaches], 1.6)
            return
        self.answered = True
        self.burst("stars", (self.thor.x, self.thor.y - 50), 8)

    def next_monday(self, text, name, sail, dragon):
        """A page of the calendar flies by, and it's another morning."""
        self.sound("page")
        page = Board([[text]], 760, 120, title="8:30 am", layer="air")
        page.angle = 12
        page.glide(-130, 90, 1.5)
        self.after(1.6, page.remove)
        yield 0.55
        self.sound("wash" if name == "sun" else "wave")
        self.new_place(name)
        yield from self.new_light(sail, dragon)
        yield 0.4

    def evening(self):
        """The evening in March. The sail comes down, and behind it sit 650 people."""
        self.call()
        self.sound("page")
        page = Board([["The evening in March"]], 760, 120, title="Community Cultural Celebration", layer="air")
        page.glide(-170, 90, 2.2)
        self.after(2.3, page.remove)
        yield 0.6
        for k in self.kids:
            if k.asleep:
                k.wakes()
        self.leader.glide(16, 293, 1.2)
        # two more sails come in from the sides, and then it's like the curtain in a theater
        self.sound("rope")
        self.sails = [self.sail] + [Actor("sail0", x, 207.5, layer="floor", tint="#c8b8d8", shadow=False) for x in (-250, 890)]
        self.sail.glide(320, 208, 0.7)
        self.sails[1].glide(28, 207.5, 0.7)
        self.sails[2].glide(612, 207.5, 0.7)
        self.new_place("night")
        self.fire(544)
        yield from self.new_light("#5a64a4", "#8fa0d0")
        for a in self.drops + self.flakes + [self.lamp, self.beam]:         # there's no more weather tonight
            a.remove()
        self.drops, self.flakes = [], []
        for s in self.sails:
            s.tint = "#5a64a4"
        self.sound("far_away")
        yield 0.5
        self.calls_out(self.neighbor, "Do you hear that?", 1.3)
        yield 1.4
        self.lights = [Actor("lights%d_5" % n, 50.5 + 45 * n, 54, joint="top", layer="floor", shadow=False) for n in range(PIECES)]
        self.bright = 1
        self.sound("sail")
        self.shake(5, 0.4)
        for s, wait, way in ((self.sails[1], 0, -4), (self.sails[2], 0.1, 5), (self.sail, 0.22, 3)):
            self.after(wait, self.falls, s, way)
        self.dragon_sleeps = False
        self.dragon.hop(14, 0.35)
        if self.gull:
            self.gull.lands_ = self.time + 99
            self.gull.picture = "gull-flap"
            self.gull.glide(700, 60, 1.2)
        yield 0.3
        self.cheer([])
        self.burst("sparks", (320, 190), 12)
        yield 1.9
        for s in self.sails:
            s.remove()
        self.sails = []
        # it starts, so all of them put their lights down but one for everybody in the rows
        self.evening_on, self.people = True, self.awake()
        for n in range(PIECES):
            self.bright = 1 - (n + 1) / PIECES
            yield 0.05
        self.told()
        yield 0.5

    def falls(self, sail, way):
        sail.glide(sail.x, 520, 0.55)
        sail.turn(way, 0.55)

    def stand_up(self):
        """Nobody goes first any more."""
        self.leader.say("Everybody up. Now all together!", 1.8)
        self.leader.glide(16, 293, 0.9)
        yield 0.3
        self.standing = True
        self.sound("bump")
        self.shake(4, 0.3)
        for k in self.kids:
            k.todo = []
            k.show("rest")
            k.body.hop(9, 0.3)
        self.lets_go()
        self.thor.hop(9, 0.3)
        self.told()
        yield 0.6

    def the_last_one(self):
        """It's quiet, all of them look at him, and for the first time it starts with him."""
        self.call("The last one starts with you")
        yield 0.9
        for k in self.kids:
            k.todo = []
            k.show("look")
        self.unled = True
        self.waves = []
        if self.sky:
            self.no_sky(self.sky)
        yield self.until(lambda: not self.unled, 9)
        if self.unled:                                  # he doesn't dare, so his neighbor does it with him
            self.unled = False
            self.moves_arms("up", 9)
        for k in self.kids:
            k.todo.append((self.time + abs(k.k - THOR) * 0.09, "up"))
        yield 0.45
        self.shake(3, 0.3)
        self.ended = self.time
        yield 1.5
        self.cheer([])
        for part in range(3):                           # some of the lights fly away, and they're birds
            for n in range(9):
                self.a_gold_bird(random.randint(10, 630), random.randint(80, 150), 0.7)
            self.burst("sparks", ((96, 544, 384)[part], 170), 10)
            yield 0.7
        self.finish("650 people!" if self.people >= 650 else "%d people did it with you" % self.people if self.people >= self.goals[0] else "Only %d people came along. You need %d" % (self.people, self.goals[0]), "First you copied the person next to you, and at the end everybody copied you.")

    def a_gold_bird(self, x, y, scale=0.6):
        side = random.uniform(-50, 50)
        gull = Actor("gull", x, y, tint="#ffd36b", layer="air", scale=scale, shadow=False, flip=side < 0)
        gull.vx_, gull.vy_ = side, random.uniform(-90, -55)
        self.gulls.append(gull)

    # ---- what goes on all the time

    def heard(self, pose, loud=None):
        self.sound(SOUNDS[pose])

    bright, ended, room, first_key, teaches, to_the_left = 0, None, 1, False, None, True

    def update(self, dt):
        now = self.time
        for k in self.kids:
            k.step(now)
            if k.z:                                     # not through the words she says
                k.z.alpha = 0 if self.leader.bubble and abs(k.x - self.leader.x) < 125 else 1
        if self.pose != "rest" and now > self.until_:
            holding = self.held_up and (self.held("up") or self.mouse_down) and now < self.until_ + self.beat * 1.1
            if not holding:
                if self.held_up:
                    for k in self.kids:
                        far = (k.k - THOR) * self.way
                        if far > 0 and not self.standing:
                            k.todo.append((now + far * self.beat / 4, "rest"))
                self.lets_go()
        for m in self.waves[:]:
            if m.done is None and now > m.due + self.late(m):
                m.done = "missed"
                if self.evening_on:
                    self.go_home(MISSED, "Missed")
                    self.told()
            if now > m.due + 2:
                self.waves.remove(m)
        if self.evening_on and self.ended is None and self.pose == "up" and self.held_up and now > self.next_bird and len(self.gulls) < 14:
            self.next_bird = now + 0.13                # as long as his arms are up, gold birds fly out of his hands
            self.a_gold_bird(self.thor.x + random.choice((-22, 22)), self.thor.y - 78)
        self.shows_the_key(now)
        self.hears(now)
        self.moving(now, dt)

    def hears(self, now):
        """The wooden drum, four to a beat, and she bangs her paddle on every one."""
        if self.ticks is None or now < self.ticks:
            return
        n = getattr(self, "tick_n", 0)
        self.tick_n = n + 1
        if n % 4 == 0:                          # only the big beat, the rest of it is in the paddles
            self.sound("wood_low")
            self.banged = now
        self.ticks += self.beat / 4

    def moving(self, now, dt):
        since = now - self.banged
        self.leader.z = max(0, 6 - since * 30) if since < 0.2 else 0
        if self.dragon_sleeps:
            self.nods = min(17, self.nods + 9 * dt)
            self.dragon.angle = self.nods + 1.5 * math.sin(now * 1.2)
        else:
            self.nods = max(0, self.nods - 90 * dt)
            self.dragon.angle = self.nods + 3 * math.sin(now * 1.7) + (3 - 12 * since if since < 0.25 else 0)
        self.the_gull(now)
        for n, (flame, glow, bowl) in enumerate(self.fires):
            flame.scale = 0.8 + 0.07 * math.sin(now * 17 + n * 2) + 0.05 * math.sin(now * 29)
            flame.flip = int(now * 7 + n) % 2 == 0
            glow.alpha = 0.5 + 0.08 * math.sin(now * 11 + n)
        self.weather(now, dt)
        self.odd = not self.odd
        if self.odd:
            self.the_bay(now)
        for g in self.gulls[:]:
            if g.y < -30:
                g.remove()
                self.gulls.remove(g)
                continue
            g.x += g.vx_ * dt
            g.y += g.vy_ * dt
            g.picture = "gull" if int(now * 9 + g.vx_) % 2 else "gull-flap"
        if self.sky:
            t = now - self.sky.since
            self.sky.alpha = min(1, t * 8) * (0.86 + 0.14 * math.sin(now * 14))
            if self.sky.kind == "birds":
                self.sky.picture = "sign_birds" if int(t / 0.22) % 2 == 0 else "sign_low"
            elif self.sky.kind == "sea":
                left = self.to_the_left                # the wave turns to the side where the arms go next
                self.sky.flip, self.sky.x = left, 306 if left else 334
            else:
                self.sky.x += (276 + 15 * self.pushed - self.sky.x) * min(1, 9 * dt)       # every slap pushes the canoe
                self.sky.angle = 3 * math.sin(now * 5)

    def much(self, name):
        """How much of that morning is there right now, from 0 to 1."""
        return self.half if self.hour == name else 1 - self.half if self.before == name else 0

    def weather(self, now, dt):
        """Rain, snow, the lighthouse, the ship, the water, and the wind in the sails."""
        n = int(now * WIND[self.hour]) % 6
        if n != self.blows:
            self.blows = n
            for s in self.sails:
                s.picture = "sail%d" % n
        for n, a in enumerate(self.air):
            if n == 1 and int(now * 5) != self.waves_on:
                self.waves_on = int(now * 5)
                a.picture = "%s_sea%d" % (self.hour, self.waves_on % 4)
            elif n == 2 and self.hour == "sun":
                a.x += 5.4 * dt
                a.z = 1.2 * math.sin(now * 1.6)
            elif n > 2:
                a.x -= 15 * dt
                a.picture = "gull" if int(now * 3 + n * 0.7) % 3 else "gull-flap"
            elif n == 2:
                a.alpha = self.half * (0.6 + 0.12 * math.sin(now * 9) + 0.08 * math.sin(now * 23))
        rain, snow = self.much("rain"), self.much("snow")
        if self.drops:
            for d in self.drops:
                d.alpha = 0.8 * rain
                d.y += 330 * dt
                d.x -= 60 * dt
                if d.y > 610:
                    d.y -= 600
                    d.x = 320 + random.randint(-20, 20)
            t = now % 3.6                              # the lighthouse turns, and its light runs over the planks
            flash = max(0, 1 - abs(t - 0.5) / 0.45)
            self.lamp.alpha, self.lamp.scale = rain * (0.42 + 0.5 * flash), 1.7 + 1.2 * flash
            self.beam.x = 720 - 900 * (t - 0.5)
            self.beam.alpha = rain * 0.34 if 0.5 < t < 1.5 else 0
            if rain and now > self.next_drop:          # a drop on the planks
                self.next_drop = now + 0.09
                a = Actor("splash", random.randint(10, 630), random.randint(204, 300), layer="floor", scale=0.45, alpha=0.5 * rain, tint="#a9bcdc", shadow=False)
                self.after(0.12, a.remove)
        if snow > 0.9 and now > self.next_drop:         # it's so cold that you see them breathe
            self.next_drop = now + 0.32
            kid = random.choice(self.kids)
            if kid.pose in ("rest", "asleep"):
                puff = Actor("puff", kid.x + 9, kid.body.y + 0.3, z=30, scale=0.5, alpha=0.55, shadow=False)
                puff.glide(kid.x + 14, kid.body.y + 0.3, 0.7)
                puff.grow(0.8, 0.7)
                self.after(0.7, puff.remove)
        for f in self.flakes:
            f.alpha = snow
            f.y += 34 * dt
            if f.y > 694:
                f.y -= 768

    blows, waves_on = 0, 0
    dragon_sleeps, nods, gull, next_drop, next_bird, pushed, odd = False, 0, None, 0, 0, 0, False

    def the_gull(self, now):
        """One morning a gull sits down on a knit hat, and it's always on time."""
        g = self.gull
        if not g:
            return
        hat = self.late_one
        if g.lands_ and now >= g.lands_:
            g.lands_ = None
            g.picture = "gull-standing"
            hat.show("look")
            hat.todo.append((now + 0.8, "rest"))
        if not g.lands_:
            high = {"up": 60, "down": 44, "asleep": 50}.get(hat.pose, 57)
            g.x, g.y, g.z = hat.x + {"left": -6, "right": 6}.get(hat.pose, 0), hat.body.y + 0.2, high + hat.body.z
            g.picture = "gull-flap" if hat.pose == "up" and int(now * 12) % 2 else "gull" if hat.pose == "up" else "gull-standing"

    def a_gull(self):
        self.gull = Actor("gull", 660, 291, z=130, shadow=False, scale=0.8, flip=True)
        self.gull.lands_ = self.time + 1.5
        self.gull.glide(self.late_one.x, 290.2, 1.5)
        self.gull.turn(0, 1.5)
        self.sound("gull")
        for k in range(15):
            self.gull.z = 130 - 73 * (k + 1) / 15
            self.gull.picture = "gull" if k % 4 < 2 else "gull-flap"
            yield 0.1

    def who_came(self):
        """How many fifths of every piece of the bay are with him. They come from everywhere and not from one side."""
        left, have = self.people, [0] * PIECES
        for _ in range(LEVELS):
            for n in COME:
                left -= SEATS[n] / LEVELS
                if left > -1:
                    have[n] += 1
        return have

    counted, have = -1, ()

    def the_bay(self, now):
        """Every light is a person, all 650 of them. What he does runs once around the whole bay."""
        if not self.lights:
            return
        if self.people != self.counted:
            self.counted, self.have = self.people, self.who_came()
        level = {}
        for run in self.runs[:]:
            at, kind, way, close = run
            since = now - at
            if since > 1.9:
                self.runs.remove(run)
            elif way == 0:
                if 0 <= since < 0.45:
                    for n in range(PIECES):
                        level[n] = (1 - since / 0.45, kind)
            elif since >= 0:
                p = since / 1.5 * PIECES
                for n in range(int(p) - 4, int(p) + 2):          # it comes up softly and goes down slowly
                    if 0 <= n < PIECES:
                        level[PIECES - 1 - n if way > 0 else n] = (p + 1 - n if n > p else 1 - (p - n) / 5, kind)
        for n, a in enumerate(self.lights):
            much, kind = level.get(n, (0, None))
            dx = {"left": -6, "right": 6}.get(kind, 0) * much
            dy = -5 * much if kind == "up" else 0
            shown = max(much, self.bright)
            if self.ended is not None:
                shown = max(shown, clamp((now - self.ended - abs(n - 6) * 0.1) * 3, 0, 1))
            many = min(LEVELS, int(self.have[n] + (LEVELS - self.have[n]) * shown + 0.99))
            a.x, a.y = 50.5 + 45 * n + dx, 54 + dy
            if many:
                a.picture = "lights%d_%d" % (n, many)
            loud = 0.3 if kind == "down" and much > 0.7 else 0.6 if self.sky and self.ended is None else 0.93 + 0.07 * math.sin(now * 3 + n * 1.7)
            a.alpha = loud if many else 0

    def demo(self):
        while True:
            yield self.until(lambda: self.teaches and self.first_key and not self.answered or any(m.done is None and m.due - self.time < 0.03 for m in self.waves))
            if self.teaches:
                yield 0.5
                yield self.tap(self.teaches)
                continue
            for m in self.waves:
                if m.done is None:
                    yield self.tap(m.kind)
                    break
            yield 0.05
