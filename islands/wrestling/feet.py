"""On your feet, the way every match starts. Dive at the legs of whoever stands, and throw your own legs back when somebody dives at yours.

Everything happens on one line. The first year is made of it, and so is the first match at state, with other numbers."""
import math
import random

from minigame import Actor, clamp, pictures

from mat import Wrestler

LINE = 258                                             # where everybody's feet are
RUN, WALK = 190, 95                                    # how far Thor runs in a second, and somebody who comes with the arms out
DIVE, DIVES, MISS = 150, 0.34, 0.45                    # how far he slides at the legs, how long that takes, and how long he lies there when nobody was there
JUMP, HIGH = 0.62, 62                                  # how long he's in the air and how high
LOW, SINK, FAR, FLIES = 190, 0.45, 205, 0.4            # how far away somebody gets ready to dive, how long that takes, how far they fly and in how many seconds
CREEP, CREEPS = 262, 0.8                               # from here on they're down low already, and only this fast
LIES, REACH = 2.2, 38                                  # how long somebody stays down, and how close is close enough
APART, BEHIND, LANE = 62, 96, 26                       # so far whoever comes second stays behind the first, so far everybody stays away from his back while he lies there, and where they walk off
STEPS = ["comes%d" % i for i in range(1, 9)]
FEET = ("red-short red-red-braids red-messy2 red-curls red-round red-scarf purple-blond purple-parted purple-brown purple-messy "
        "orange-blond green-blond-curls blue-dark").split()
pictures("feet.png", 76, 88, ["%s-%s" % (who, does) for who in FEET for does in STEPS + ["low"]], whole=True)
pictures("tape.png", 76, 88, ["%s-tape-%s" % (who, does) for who in FEET[:6] for does in STEPS + ["low", "reaches", "back"]], whole=True)
RUNS = ["stands"] + ["runs%d" % i for i in range(1, 9)] + ["dives%d" % i for i in range(1, 5)]
pictures("thor_feet.png", 100, 84, ["thor-" + does for does in RUNS], whole=True)
pictures("thor_tape.png", 100, 84, ["thor-tape-" + does for does in RUNS], whole=True)
pictures("thor_in.png", 62, 62, ["thor-in-%d" % i for i in range(7)], whole=True)


class One(Wrestler):
    """Somebody who comes at him. act is what they're in the middle of, and spot is where they are on the line."""
    act, clock, pair, taped, down_low, slips = "walk", 0, False, True, False, False
    leaps, tumbles, heads = 16, 0, 0                   # how high a dive goes, and which way and how much longer somebody rolls
    again = False                                      # he missed, rolls out of the way and comes again

    def __init__(self, who, side=1, low=False, fakes=False, x=None, **settings):
        self.spot = 320 + 340 * side if x is None else x
        Wrestler.__init__(self, who, self.spot, LINE, "west" if side > 0 else "east", **settings)
        # low is somebody who's going to dive, and somebody who fakes only looks like it
        self.side, self.low, self.fakes, self.way, self.told = side, low, fakes, -side, random.uniform(0, 6)
        self.tape = Actor(who + "-tape-comes1", self.x, LINE, layer="air", joint="bottom", shadow=False, alpha=0) if self.taped and who in FEET[:6] else None

    def dress(self):
        """Picks the picture for what they're doing. All of them look to the right, so the others get flipped."""
        act, way = self.act, self.way
        if act in ("fly", "pinned", "script"):
            # somebody else moves them
            Wrestler.dress(self)
        elif act == "off":
            self.does, self.x, self.face = None, self.spot, "east" if way > 0 else "west"
            Wrestler.dress(self)
        else:
            self.joint, self.flip, self.does = "bottom", way < 0, None
            if act == "down":
                self.lie(self.spot, -way)
                if self.tumbles > 0:
                    # on the way out from under somebody, like a ball
                    self.does, self.z, self.angle = "rolls", 14, self.spot * 5
                Wrestler.dress(self)
            elif act in ("dive", "flat"):
                # the hands are half a body in front of the feet
                self.picture, self.angle, self.x = self.who + "-reaches", 86 * way, self.spot - 38 * way
                self.z = 6 + self.leaps * math.sin(math.pi * clamp(1 - self.clock / FLIES, 0, 1)) if act == "dive" else 4
            else:
                steps = self.spot - self.told
                if act == "sink" or act == "hides" and self.low:
                    # they pull back a little before they go
                    self.picture, self.angle, self.z = self.who + "-low", 0, 0
                    self.x = self.spot - 7 * way + 1.2 * math.sin(self.clock * 60)
                else:
                    self.angle = self.z = 0
                    self.x = self.spot
                    if act == "walk" and self.down_low:
                        # like a crab, a little up and down with every step
                        self.picture, self.z, self.angle = self.who + "-low", 2 if int(abs(steps) / 9) % 2 else 0, 3 * way * math.sin(steps / 9)
                    else:
                        self.picture = "%s-comes%d" % (self.who, int(abs(steps) / 6) % 8 + 1)
        if self.tape:
            tape, part = self.tape, self.picture[len(self.who):]
            glows = part.startswith("-comes") or part in ("-low", "-reaches", "-back")
            tape.lights = glows and act != "off"
            if glows:
                tape.picture = self.who + "-tape" + part
                tape.x, tape.y, tape.z, tape.angle, tape.flip = self.x, self.y, self.z, self.angle, self.flip

    def remove(self):
        if self.tape:
            self.tape.remove()
        Wrestler.remove(self)


class Feet:
    """Thor and everybody who comes. press() and click() are his hands, and wins(), loses() and pinned() are what happens then."""
    run_, walk, turns, near = RUN, WALK, 215, 176      # whoever isn't next stays this far away, and with the arms out only near
    throws = 236                                       # when somebody stands this close behind him, whoever goes over his back lands on them
    left, right_ = 40, 600
    wide = 280                                         # so far from the middle somebody who missed gets up again
    safe = False                                       # while he learns it nobody can beat him
    fades = False                                      # in a dark place whoever walks off is gone after two steps
    hops = None                                        # on the way to the side, away from somebody he just came down on

    def __init__(self, game, x=320):
        self.game, self.x, self.z, self.way, self.act, self.clock = game, x, 0.0, 1, "", 0.0
        self.ones, self.hit, self.rate, self.idle, self.went, self.scripts, self.pin = [], False, 1, 0.0, 0.0, [], None
        self.downs = self.lost = self.pins = 0
        self.tape = Actor("thor-tape-stands", x, LINE, layer="air", joint="bottom", shadow=False, alpha=0)
        self.pointed = x

    # ---- who comes

    def add(self, who, side, **how):
        one = One(who, side, **how)
        self.game.cast.append(one)
        self.ones.append(one)
        return one

    def coming(self):
        """Everybody who still wants something from him."""
        return [o for o in self.ones if o.again or o.act not in ("down", "fly", "off", "pinned", "script")]

    # ---- his hands

    def space(self):
        """At the legs of whoever stands in front of him. With nobody there it's the one who lies next to him, and otherwise he lands on his belly."""
        if self.act == "pin":
            self.lets_go()
        if self.act:
            return
        if self.game.arrows[0]:
            self.way = self.game.arrows[0]
        ahead = self.next_to(self.way, 165)
        if not ahead and (self.safe or not self.game.arrows[0]) and self.next_to(-self.way, 130):
            self.way, ahead = -self.way, True
        if not ahead and self.under():
            return self.hold()
        falls = [o for o in self.ones if o.act == "fly" and abs(o.spot - self.x) < 80]
        if falls and not ahead:
            # he turns round to them, and if Space is still down when they land it's a pin
            self.way = 1 if falls[0].spot > self.x else -1
            return
        self.act, self.clock, self.hit = "dive", DIVES + MISS, False
        self.game.sound("whoosh")

    def jump(self):
        """The sprawl: both legs back, and down again on whatever is there."""
        if self.act == "pin":
            self.lets_go()
        if self.act:
            return
        self.act, self.clock = "jump", JUMP
        self.game.sound("cloth")

    def press(self, key):
        if key == "space":
            self.space()
        elif key == "up":
            self.jump()

    def click(self, x, y):
        """Anywhere over his head is a jump, and so is every click while somebody dives at him. Otherwise it's a dive that way."""
        if self.act and self.act != "pin":
            return
        side = 1 if x > self.x else -1
        low = [1 if o.spot > self.x else -1 for o in self.ones if o.act in ("sink", "dive")]
        if y < LINE - 70 or low and (side in low or not self.next_to(side, 130)):
            return self.jump()
        lying = [o for o in self.ones if o.act == "down" and abs(o.spot - x) < 50 and abs(o.spot - self.x) < 80]
        if lying and not self.next_to(side, 150):
            return self.hold()
        # he goes for whoever is closest, except when the click is right on somebody else
        there = [o for o in self.ones if o.act == "walk" and abs(o.spot - x) < 60]
        if there or not (self.next_to(1, 165) or self.next_to(-1, 165)):
            self.way = side
        self.space()

    def next_to(self, way, far):
        """Somebody on their feet on that side."""
        return any(o.act == "walk" and 0 < (o.spot - self.x) * way < far for o in self.ones)

    def under(self):
        """Whoever lies next to him."""
        return [o for o in self.ones if o.act == "down" and o.clock > 0.25 and abs(o.spot - self.x) < 80 and not o.slips]

    # ---- the pin

    def hold(self):
        """Both paws on whoever lies there."""
        them = self.under()
        if not them:
            return
        self.him = min(them, key=lambda o: abs(o.spot - self.x))
        # whoever lies right next to them stays there until he's done with this one
        self.act, self.clock, self.hugs = "pin", 2.0, [o for o in self.ones if o.act == "down" and not o.slips and abs(o.spot - self.him.spot) < 90]
        for o in self.hugs:
            o.clock = 9
        self.him.act = "pinned"
        self.stop_moves()
        self.from_x, self.x = self.x, self.him.spot
        self.way = 1 if self.x >= self.from_x else -1
        self.began_pin(self.him)

    def lets_go(self):
        """He can let go whenever he wants."""
        if self.act == "pin":
            self.act = ""
            self.steps_aside(self.him)
            for o in self.hugs:
                if o.act == "pinned":
                    o.act = "down"
                o.clock = 0.9
            self.game.let_go()
            self.game.stands_up()
            self.ended_pin()

    def holds_on(self):
        """If he still has the key or the button down."""
        return self.game.held("space") or self.game.mouse_down

    # ---- what happens

    def wins(self, one, how):
        """One more is down, "takedown" or "sprawl"."""

    def loses(self, one, how):
        """Somebody got him, "spun" or "bowled"."""

    def pinned(self, one, them):
        """Two seconds."""

    def began_pin(self, one):
        """The referee comes."""

    def ended_pin(self):
        """He let go too early."""

    def run(self, script):
        """Something that takes a while and happens to him."""
        going = self.game.run(script)
        self.scripts.append(going)
        return going

    def stop_moves(self):
        """Nothing that was going on with him goes on."""
        for script in self.scripts:
            self.game.cancel(script)
        self.scripts = []
        self.game.thor.stop()

    def fell(self, one, how):
        """He's down for a second. Whoever did it goes home, and everybody else steps back until he's up again."""
        if self.act == "pin":
            self.lets_go()
        self.act, self.clock, self.z, self.lost, self.hops = "down", 1.1, 0, self.lost + 1, None
        for o in self.ones:
            if o is not one and o.act not in ("down", "off", "fly"):
                o.act, o.clock = "back", 1.3
        self.loses(one, how)
        self.run(self.spun(one) if how == "spun" else self.bowled(one))

    def spun(self, one):
        """Somebody got both of his paws, swings him round one and a half times and lets go. The two of them look at each other the whole time."""
        thor, game, way = self.game.thor, self.game, 1 if self.x > one.spot else -1
        one.act = "script"
        one.x, one.z, one.angle = one.spot, 0, 0
        game.sound("cloth")
        for i in range(6):
            # beside, in front, on the other side, behind
            side = (1, 0, -1, 0)[i % 4] * way
            one.does = "grabs" if side else None
            one.face = "east" if side > 0 else "west" if side < 0 else "south" if i % 4 == 1 else "north"
            thor.picture = "thor-dives3" if side else "thor"
            thor.face = "north" if i % 4 == 1 else "south"
            thor.flip, thor.angle, thor.joint = side > 0, 0, "bottom"
            thor.x, thor.y, thor.z = one.spot + 62 * side, LINE + (0 if side else 3 if i % 4 == 1 else -3), 22 + 3 * i
            self.x = thor.x
            yield 0.07
        game.sound("whoosh")
        one.does, one.face = None, "east" if way > 0 else "west"
        to = clamp(one.spot + 135 * way, self.left, self.right_)
        thor.picture, thor.flip = "thor-dives4", way > 0
        thor.x, thor.z = one.spot + 66 * way, 34
        thor.turn(360 * way, 0.34)
        self.x = to
        yield thor.toss(to, LINE, 0.34, 34)
        self.lands()
        one.act, one.way, one.side = "off", -way, -way

    def bowled(self, one):
        """Somebody flew into his legs, and he goes over like a bowling pin."""
        thor, way = self.game.thor, one.way
        thor.picture, thor.flip, thor.angle = "thor-dives1", way > 0, 0
        to = clamp(self.x - 112 * way, self.left, self.right_)
        thor.turn(-360 * way, 0.44)
        self.x = to
        if one.act != "script":
            # the other one rolls on under him and gets up where there's room
            one.act, one.side, one.spot = "script", way, one.spot + 84 * way
            self.game.run(one.gets_up(one.spot, LINE, 0.3, 4))
            self.game.after(0.36, self.leaves, one)
        yield thor.toss(to, LINE, 0.44, 64)
        self.lands()
        thor.flip = one.x < to

    def lands(self):
        """Down on his belly, and he sees stars."""
        thor = self.game.thor
        thor.angle, thor.z, thor.picture = 0, 0, "thor-dives4"
        thor.thump(4)
        self.game.burst("stars", (thor.x, LINE - 40), 6)

    def goes_over(self, one):
        """Thor has the legs, so everything else goes over his back."""
        way = self.way
        behind = [o for o in self.ones if o is not one and o.act in ("walk", "sink", "back") and 30 < (self.x - o.spot) * way < self.throws and 64 < o.spot < 576]
        other = min(behind, key=lambda o: abs(o.spot - self.x)) if behind else None
        one.act, one.spot = "fly", clamp(other.spot + way * 14 if other else self.x - way * 76, self.left, self.right_)
        one.does, one.z, one.face = "rolls", 14, "east" if way > 0 else "west"
        if not other:
            one.turn(-450 * way, 0.4)
            yield one.toss(one.spot, LINE, 0.4, 66)
            return self.slams(one, "takedown")
        # that one sees it coming and can't do anything about it any more
        other.act = "stares"
        far = abs(one.spot - self.x)
        one.turn(-810 * way, 0.34 + far / 900)
        yield one.toss(one.spot, LINE, 0.34 + far / 900, 60 + far * 0.14)
        if other.act != "stares":
            return self.slams(one, "takedown")
        self.downs += 1
        self.slams(one, "two")
        yield from self.crashes(one, other, -way)

    def sprawled(self, one):
        """He comes down on whoever dived at him."""
        one.act, one.way = "down", one.way
        self.slams(one, "sprawl")

    def slams(self, one, how):
        """Somebody is on the mat now."""
        one.does, one.angle = None, 0
        one.act, one.clock, one.way = "down", LIES, one.way
        self.downs += 1
        self.wins(one, how)

    def crashes(self, one, other, way):
        """Somebody landed on them, so they go over like a bowling pin. Afterwards the two of them lie there side by side."""
        other.act, other.spot = "fly", clamp(other.spot + 66 * way, self.left + 10, self.right_ - 10)
        one.spot = other.spot - 74 * way
        other.does, other.z, other.face = "rolls", 14, "east" if way < 0 else "west"
        other.turn(450 * way, 0.3)
        yield other.toss(other.spot, LINE, 0.3, 24)
        other.does, other.angle, other.act, other.clock = None, 0, "down", LIES
        self.game.sound("mat")

    # ---- every step

    def update(self, dt):
        dt *= self.rate
        self.clock -= dt
        self.moves_him(dt)
        for one in self.ones[:]:
            one.clock -= dt
            self.moves(one, dt)
        self.makes_way(dt)
        self.dress(dt)

    def makes_way(self, dt):
        """Whoever lies where somebody else comes down rolls out of there like a ball, so nobody ever lies on top of anybody."""
        lying = [o for o in self.ones if o.act == "down"]
        taken = [(self.x, 58, 78)] if self.act in ("dive", "down") else []
        taken += [(o.spot, 62, 74) if o.act != "flat" else (o.spot, 62, 84) for o in self.ones if o.act in ("fly", "pinned", "flat")]
        # where somebody comes down in a moment
        taken += [(o.spot + o.way * FAR / FLIES * o.clock, 62, 84) for o in self.ones if o.act == "dive" and o.clock < 0.2]
        # nobody kneels over anybody either
        taken += [(o.spot, 56, 72) for o in self.ones if o.act == "sink" or o.act == "walk" and o.down_low]
        for one in sorted(lying, key=lambda o: abs(o.spot - self.x)):
            one.tumbles = max(0, one.tumbles - dt)
            for x, close, to in taken:
                far = one.spot - x
                if abs(far) < (to if one.tumbles else close):
                    if not one.tumbles:
                        # away from Thor, unless that's where the hall ends
                        side = one.spot - self.x if abs(one.spot - self.x) > 4 else self.way
                        one.heads = 1 if side > 0 else -1
                        if not 20 < x + to * one.heads < 620:
                            one.heads = -one.heads
                    one.tumbles = .07
                    one.spot += one.heads * min(640 * dt, abs(x + to * one.heads - one.spot) + .5)
            taken.append((one.spot, 62, 74))

    def moves_him(self, dt):
        act = self.act
        if act and self.hops:
            # whatever he does next starts from where he is now
            self.hops, self.z = None, 0
        if act == "dive" and self.clock > MISS:
            self.x += self.way * DIVE / DIVES * dt
        elif act == "jump":
            u = clamp(1 - self.clock / JUMP, 0, 1)
            self.z = HIGH * 4 * u * (1 - u)
            self.x += self.game.arrows[0] * 80 * dt
            if u > .5 and self.z < 28 and self.below():
                # he bounces off whoever is under him, and hops on to the side
                self.clock = 0
        elif act == "pin" and not self.holds_on():
            self.lets_go()
        elif not act and self.holds_on() and self.under():
            # he dived and never let go of Space, so it goes right on with the pin
            return self.hold()
        elif not act:
            way = self.wants_to_go()
            if self.hops:
                # that hop is so short that nothing stops it
                self.hop_on(dt)
            elif way:
                self.way, self.z = way, 0
                self.x += way * self.run_ * dt
            else:
                over = [o for o in self.ones if o.act == "down" and abs(o.spot - self.x) < 46]
                if over:
                    # nobody stands around right over somebody who lies there
                    self.steps_aside(over[0])
                else:
                    self.looks()
        if act and self.clock <= 0:
            self.ends(act)
        self.x = clamp(self.x, self.left, self.right_)

    def wants_to_go(self):
        """The arrow keys, or the side where the pointer is."""
        way = self.game.way(self.x, 16)
        if self.game.by_mouse and self.game.mouse_down:
            return 0
        return way

    def looks(self):
        """While he stands there he turns to whoever is close, so nobody ever walks up right behind him."""
        near = [o for o in self.ones if o.act in ("sink", "dive") and abs(o.spot - self.x) < 230 or o.act in ("walk", "flat") and abs(o.spot - self.x) < 130]
        if near:
            one = min(near, key=lambda o: (o.act not in ("sink", "dive"), abs(o.spot - self.x)))
            self.way = 1 if one.spot > self.x else -1

    def below(self):
        """Whoever he comes down on. They're 90 long and spot is their middle."""
        return [o for o in self.ones if o.act in ("dive", "flat") and abs(o.spot - self.x) < REACH + 20][:2]

    def steps_aside(self, one, high=0):
        """One hop to the side, so he never stands right over somebody who lies there."""
        side = 1 if self.x > one.spot or self.x == one.spot and self.way < 0 else -1
        others = [o.spot for o in self.ones if o is not one and o.act == "down"]
        to = [x for x in (one.spot + far * side for far in (64, -64, 138, -138)) if self.left < x < self.right_ and not [s for s in others if abs(s - x) < 46]]
        # not right into the arms of the next one
        comes = [o.spot for o in self.ones if o.act in ("walk", "sink", "dive", "stares")]
        to.sort(key=lambda x: sum(abs(s - x) < 110 for s in comes))
        if to and abs(self.x - one.spot) < 60:
            self.hops = [self.x, to[0], high, 0.0]
            side = 1 if to[0] > one.spot else -1
        self.way = -side

    def hop_on(self, dt):
        self.hops[3] += dt / .16
        (a, b, high, k), k = self.hops, min(1, self.hops[3])
        self.x, self.z = a + (b - a) * k, high * (1 - k) + 60 * k * (1 - k)
        if k == 1:
            self.hops = None

    def ends(self, act):
        """A dive, a jump, a pin or lying there is over."""
        self.act = ""
        if act == "jump":
            under, high, self.z = self.below(), self.z, 0
            for o in under:
                self.sprawled(o)
            if under:
                self.steps_aside(under[0], high)
        elif act == "dive" and not self.hit:
            self.missed()
        elif act == "pin":
            self.pins += 1
            them, self.hugs = [o for o in self.ones if o in self.hugs], []
            self.game.let_go()
            self.pinned(self.him, them)
            self.goes_home(self.him)
            for o in them:
                if o is not self.him:
                    # when two of them lie there he can go right on with the other one
                    o.clock = 1.5

    def missed(self):
        """Flat on his belly, and nobody was there."""

    def goes_home(self, one):
        """Rolls away from him, gets up and walks off into the dark."""
        if one.act in ("down", "pinned"):
            self.rolls_off(one, then=self.leaves)

    def rolls_off(self, one, most=None, then=None):
        """Nobody gets up right next to him. They roll over to where there's room, and that's two steps away from him."""
        his = self.ends_up()
        far = one.spot - his
        way = 1 if far > 14 or abs(far) <= 14 and one.spot > 320 else -1
        to = his + way * max(abs(far) + 34, 92)
        ref = self.game.ref
        if most and abs(to - 320) > most or ref.shows in ("ref-lies", "ref-hand", "ref-slap") and abs(to - ref.x) < 80:
            # not out of the light, and not where the referee lies
            way, to = -way, his - way * 92
        one.act, one.side, one.way, one.spot = "script", way, -way, to
        self.game.run(self.rolls_on(one, to, way, then))

    def ends_up(self):
        """Where he is, or where he comes down when he's in the middle of a dive."""
        return self.x + self.way * DIVE / DIVES * max(0, self.clock - MISS) if self.act == "dive" else self.x

    def rolls_on(self, one, to, way, then):
        """Thor doesn't stay where he is, so when he lies there by now it's one more roll."""
        yield from one.gets_up(to, LINE)
        for i in range(2):
            if one.gone or self.act not in ("dive", "down", "jump") or abs(one.x - self.x) > 84:
                break
            way = 1 if one.x > self.ends_up() else -1
            one.side, one.way, one.spot = way, -way, self.ends_up() + 104 * way
            yield from one.gets_up(one.spot, LINE, 0.22, 60)
        if then:
            yield 0.05
            then(one)

    def rolls_away(self, one):
        """He dived and missed, so he isn't beaten. He gets up over there and comes again."""
        one.again = True
        self.rolls_off(one, self.wide, self.comes_on)

    def comes_on(self, one):
        one.again = False
        if not one.gone:
            one.act, one.low, one.way = "walk", self.safe or random.random() < 0.5, 1 if self.x > one.spot else -1

    def leaves(self, one):
        if not one.gone:
            one.act, one.does, one.angle, one.z = "off", None, 0, 0
            one.way = one.side

    def mine(self, one):
        """Whoever is closest comes, and the others wait until it's their turn."""
        near = [o for o in self.ones if o.act in ("walk", "sink", "dive")]
        return one.pair or not near or one is min(near, key=lambda o: abs(o.spot - self.x))

    def keeps_off(self, to):
        """So far everybody stays away while he's down there. When the referee lies on that side they stay behind her shoes."""
        ref = self.game.ref
        if self.act == "pin" and ref.shows in ("ref-lies", "ref-hand", "ref-slap") and (ref.x - self.x) * to < 0:
            return max(82, abs(ref.x - self.x)) + 92
        return BEHIND

    def waits(self, one, to, far):
        """Nobody comes up behind him while he's on his belly, and whoever comes second stays a step behind the first."""
        slides = self.act == "dive" and self.clock > MISS and self.way == -to
        if self.act in ("dive", "down", "pin") and not slides and far < self.keeps_off(to):
            return True
        return bool(self.in_front(one, to))

    def in_front(self, one, to, less=0):
        """Whoever is in his way. Somebody who dived and missed is a lot longer than the others."""
        return [o for o in self.ones if o.act in ("walk", "sink", "back", "flat", "stares") and (0 < (o.spot - one.spot) * to < (118 if o.act == "flat" else APART) - less or o.spot == one.spot and o._id < one._id)]

    def moves(self, one, dt):
        far, to, act = abs(one.spot - self.x), 1 if self.x > one.spot else -1, one.act
        # whoever goes home walks behind the line where they wrestle
        one.y = LINE - min(LANE, LINE - one.y + 190 * dt) if act == "off" else LINE
        if self.fades:
            one.alpha = max(0, one.alpha - 2.4 * dt) if act == "off" else 1
        if act == "walk":
            one.way = to
            one.down_low = one.low and far < CREEP
            waits, room = self.waits(one, to, far), self.keeps_off(to)
            if waits and self.act in ("dive", "down", "pin") and far < room - 8:
                # a step back, because Thor is down there right in front of him, and a jump back when the referee throws herself on the mat
                one.spot -= to * (170 if room == BEHIND and far > 80 else 700) * dt
            elif waits and self.in_front(one, to, 8):
                # too close to the one in front of him
                one.spot -= to * (460 if room == BEHIND else 700) * dt
            elif self.safe and far < 74 or waits:
                # arms out, and he waits for Thor
                pass
            elif self.mine(one) or far > (self.turns if one.low else self.near):
                one.spot += to * self.walk * (CREEPS if one.down_low else 1) * dt
            else:
                # up and down on the spot
                one.spot += math.sin(self.game.time * 3 + one.told) * 22 * dt
            if one.low and far < LOW and not waits:
                one.act, one.clock = "sink", one_sinks(one, self.game)
                self.game.sound("cloth")
            elif self.act == "dive" and self.clock > MISS and far < 44 and one.low:
                # that one is down low too
                self.bump(one)
            elif self.act == "dive" and self.clock > MISS and far < REACH + 16 and not one.low:
                self.hit, self.clock = True, 0.22
                # that's theirs and not his, so it goes on when he does something else in the meantime
                self.game.run(self.goes_over(one))
            elif far < 30 and self.act not in ("down", "dive", "jump") and not self.safe:
                self.fell(one, "spun")
        elif act == "sink":
            if self.act == "dive" and self.clock > MISS and far < 44:
                # two heads at the same height
                self.bump(one)
            elif self.act in ("dive", "down") and self.way == to:
                # nobody jumps on him from behind while he's on his belly
                one.clock = max(one.clock, 0.05)
            elif one.clock < (-0.09 if self.act == "pin" else 0):
                if one.fakes:
                    one.act, one.low, one.fakes = "walk", False, False
                else:
                    # right over the referee when she lies there, and over anybody else too
                    lies = [o for o in self.ones if o.act in ("down", "pinned", "flat") and 0 < (o.spot - one.spot) * to < far + 60 and abs(o.spot - self.x) > 40]
                    one.act, one.clock, one.leaps = "dive", FLIES, 58 if lies or self.keeps_off(to) != BEHIND else 16
                    self.game.sound("whoosh")
        elif act == "dive":
            one.spot += one.way * FAR / FLIES * dt
            if self.safe and far < 110 and not self.act:
                self.jump()
            # with the arms he's there a bit sooner, so he never slides all the way under a pin or into Thor's back
            close = 26
            if far - FAR / FLIES * one.clock < 26:
                close = 70 if self.act == "pin" else 52 if self.way == to else 26
            if self.act in ("dive", "down") and self.way == to:
                # Thor went down right in front of him, so he drops and stays behind
                one.act, one.clock = "flat", 0.9
            elif far < close and self.z < 14 and self.act != "down" and not self.safe:
                self.fell(one, "bowled")
            elif one.clock < 0:
                one.act, one.clock = "flat", 0.9
        elif act == "flat":
            past, near = (one.spot - self.x) * one.way, abs(one.spot - self.ends_up()) < 90
            if self.act in ("dive", "down") and (near or 0 < (one.spot - self.x) * self.way < DIVE and self.act == "dive"):
                # Thor comes down right there, so he rolls out of the way like a ball
                self.rolls_away(one)
            elif self.act != "jump" and -24 < past < 96 or [o for o in self.ones if o is not one and o.act == "flat" and abs(o.spot - one.spot) < 92]:
                # he slides on until he's far enough past Thor, and past somebody who missed from the other side
                one.spot += one.way * FAR / FLIES * dt
                if abs(one.spot - 320) > self.wide + 20:
                    self.rolls_away(one)
            elif one.clock < 0:
                if far < 92:
                    self.rolls_away(one)
                else:
                    self.comes_on(one)
        elif act == "hides":
            one.told = one.spot
        elif act == "back":
            one.way = to
            one.spot -= to * (460 if self.act in ("dive", "down") and far < 88 else self.walk * 1.3) * dt
            if one.clock < 0:
                one.act = "walk"
        elif act == "off":
            one.way = one.side
            one.spot += one.side * self.walk * 1.7 * dt
        elif act == "down" and one.clock < 0 and not one.slips:
            self.goes_home(one)
        if one.act == "off" and (abs(one.spot - 320) > 366 or not one.alpha) and not one.slips or one.gone:
            self.ones.remove(one)
            if one in self.game.cast:
                self.game.cast.remove(one)
            if not one.gone:
                one.remove()

    def bump(self, one):
        """Bonk. Both of them see stars."""
        game = self.game
        self.act, self.clock, self.hit = "down", 0.7, True
        one.act, one.clock = "back", 0.9
        game.sound("knock")
        game.shake(3, 0.15)
        game.burst("stars", ((self.x + one.spot) / 2, LINE - 34), 8)
        game.thor.picture, game.thor.angle, game.thor.z = "thor-dives4", 0, 0

    def dress(self, dt):
        """What Thor looks like right now."""
        thor, act, went = self.game.thor, self.act, self.x - self.went
        self.went = self.x
        gone = 2.0 - self.clock
        if act == "pin" and gone < 0.16:
            # he hops over first, and comes down behind him with both paws in front
            thor.picture, thor.flip, thor.joint, thor.y, thor.angle = "thor-in-0", False, "bottom", LINE - 9, 0
            thor.x, thor.z = self.from_x + (self.x - self.from_x) * gone / 0.16, 26 * math.sin(math.pi * gone / 0.16)
            self.him.lie(self.him.spot, -self.him.way)
            self.tape.alpha, self.tape.lights = 0, False
            return
        if act == "pin":
            thor.picture = "thor"
            thor.flip, thor.joint = False, "bottom"
            self.game.paws_on(self.him.spot + 8 * -self.him.way, LINE, 9, -10 + self.pushes(), 0)
            self.him.lie(self.him.spot, -self.him.way)
            self.tape.lights = False
            return
        if act in ("down", "over"):
            self.tape.lights = False
            return
        thor.y, thor.joint, thor.flip, thor.face = LINE, "bottom", self.way < 0, "east"
        thor.x, thor.angle, thor.z, does = self.x, 0, self.z, "stands"
        if act == "dive":
            gone = DIVES + MISS - self.clock
            does = "dives1" if gone < 0.05 else "dives2" if gone < 0.16 else "dives3" if gone < 0.3 else "dives4"
            thor.z = 9 * math.sin(math.pi * clamp(gone / DIVES, 0, 1))
        elif act == "jump":
            u = clamp(1 - self.clock / JUMP, 0, 1)
            does = "dives1" if u < 0.22 else "dives3"
            thor.angle = (-26 + 40 * u) * self.way
        elif self.hops:
            does = "runs3"
        elif 0.2 < abs(went) < 30:
            self.idle += abs(went) / 13
            does = "runs%d" % (int(self.idle) % 8 + 1)
        thor.picture = "thor-" + does
        tape = self.tape
        tape.picture, tape.x, tape.y, tape.z, tape.angle, tape.flip = "thor-tape-" + does, thor.x, thor.y, thor.z, thor.angle, thor.flip
        tape.lights = True

    def pushes(self):
        """He leans on him a little harder and a little less."""
        return 1.5 * math.sin(self.game.time * 9)

    def right(self):
        """The key somebody presses who knows how it goes."""
        close = 999
        for o in sorted(self.coming(), key=lambda o: abs(o.spot - self.x)):
            far = abs(o.spot - self.x)
            if o.act == "sink" and o.clock < 0.1 or o.act == "dive":
                return "up"
            if o.act == "walk" and not o.low and 50 < far < 135:
                return "space"
            close = min(close, far - 90 if o.low else far)
        if close > 140 and (self.act == "pin" or self.under()):
            # nobody is near, so there's time for a pin
            return "space"


def one_sinks(one, game):
    """How long somebody gets ready before they fly. For somebody who has trouble it's longer, and with a mouse too."""
    return getattr(one, "sinks", SINK) * max(1, game.ease) * (1.4 if game.by_mouse else 1)
