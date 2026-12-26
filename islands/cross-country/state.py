"""State. The shortest way goes from flag to flag, and three younger Thors run in the same race."""
import math
import random

from golf import FINISH, FLAT, FOG, HALF, LAST, MIDDLE, SLALOM, SUN, Pack, Scenery, Trail
from minigame import Actor, Game, Line, Words, clamp, crowd, people, pictures
from younger import COLORS, NAMES, TIMES, Younger

FAST, STEER = 282, 165                                   # how fast he runs, and how fast he gets up and down
CLOSE, NEAR, FADE = 60, 22, 300                          # how many pixels a flag is worth when he's right next to it or nearly, and how fast that's used up
TEN = 10                                                 # a second in the game is ten on the clock
METERS = 5000 / FINISH                                   # the race is 5 kilometers long
GATE = FINISH + 330                                      # where everybody stands after the race
OVER = 138                                               # nobody waits longer than that
DAWN, FOGGY, ROSY, MORNING = (104, 124, 192), (104, 134, 184), (214, 158, 158), (255, 232, 206)          # the color of the light
FANS = people("boy-hoodie girl-curls grandmother boy-letterman girl-headscarf brother boy-teal-hat girl-braids boy-backpack girl-goggles principal girl-blond-curls boy-knit-hat girl-rain-jacket "
              "sister boy-sweater girl-red-braids cousin boy-green-hoodie girl-black-headscarf boy-teal-sweater girl-blue-rain-jacket "
              "boy-black-hoodie judge-woman-green boy-gray-jersey counselor boy-blond-letterman judge-man boy-teal-shirt neighbor friend judge-woman track-captain judge-man-gray")
people("boy-red-hair")                                     # he stands at the finish and nowhere else

pictures("state_shades.png", 104, 40, "shade_1 shade_2 shade_3 shade_4", whole=True)
pictures("state_deer.png", 128, 116, "deer_1 deer_2 deer_3 deer_4", whole=True)
pictures("state_flames.png", 26, 36, ["flame_%d" % (n + 1) for n in range(9)])


def clock(seconds):
    return "%d:%02d" % (seconds // 60, seconds % 60)


def mix(a, b, much):
    """A color between two others, which are three numbers each."""
    return tuple(a[i] + (b[i] - a[i]) * much for i in range(3))


def paint(color):
    return "#%02x%02x%02x" % tuple(int(clamp(c, 0, 255)) for c in color)


class Shade(Actor):
    """The long shadow of somebody when the sun is low. It falls to the left and toward us."""

    def __init__(self, who):
        Actor.__init__(self, "shade_1", who.x, who.y, layer="floor", joint=(76, 1), shadow=False, alpha=0)

    def under(self, who, day, time):
        low = getattr(who, "sinks", 0)                 # who runs behind him in the picture, but closer to us
        self.x, self.y, self.z = who.x, 9, 9 - who.y - low - 0.4 * (who.z + low)
        self.picture = "shade_%d" % (1 + int(time * 9 + who.x / 90) % 4)
        self.alpha = 0.5 * day * who.alpha


class State(Game):
    title = "State"
    how = "Run close to every flag, that's the shortest way. Get in before the three younger versions of you."
    controls = [("up down", "steer"), ("mouse", "steer"), ("space", "lean over the line")]
    goals = ("Beat yourself as a freshman", "Beat yourself as a sophomore", "Beat yourself as a junior")
    # the blue morning lies on top of the golden one, and goes away when the sun comes
    backs = [("state_sky_gold", -30, 0.005), ("state_sky_blue", -30, 0.005), ("state_trees_gold", -74, 0.3), ("state_trees_blue", -74, 0.3),
             ("state_lawn_gold", 96, 1), ("state_lawn_blue", 96, 1)]
    bounds = (0, 0, FINISH + 2000, 300)
    moves = ["leaves"]
    sounds_like = "field"
    school = "A junior from here ran 17:08 at state in November 2026."

    def start(self):
        self.runs = self.leans = self.in_goal = self.by_mouse = False
        self.ran = self.vy = self.climb = self.boost = self.stands = self.slip = self.chain = self.speed = 0
        self.next_flag = self.next_breath = self.next_told = self.kicks = self.loud = self.mood_till = 0
        self.close = self.wrong = self.bumps = 0
        self.herd, self.mood = [], None
        self.day, self.dim, self.haze = 0, 0, 0                         # how far the morning is, and how much fog there is
        self.told, self.goose, self.light, self.lamps = "Run close to the flags", None, DAWN, "#ffffff"
        self.trail, self.pack, self.scenery, self.fans = Trail(), Pack(self), Scenery(self), []
        self.thor = Actor("thor", 290, MIDDLE + 6, face="east")
        self.old = [Younger(self, 1, 520, 4), Younger(self, 2, 446, 32), Younger(self, 3, 372, -24)]
        self.shades, self.lead, self.air, self.leaves, self.cart = [], 290, [], [], None
        self.color, self.new_light, self.beat = None, True, 0
        self.boughs = [Actor("state_bough", 0, 62, layer="air", shadow=False, flip=n == 1) for n in range(2)]
        self.fog = Actor("fog_ring", 0, 20, layer="screen", shadow=False, alpha=0)
        self.banks = [Actor("fog_bank_%d" % (n % 2 + 1), 320, 0, layer="screen", shadow=False, alpha=0) for n in range(3)]
        self.sun = Actor("glow_sun", 500, 10, layer="floor", shadow=False, alpha=0)             # behind everybody, so nobody gets pale in it
        self.watch = Words("0:00", 556, 46, 2, layer="screen", color="#ffe9a8", plate=True, alpha=0)
        self.gap = Words("Junior 10 m", 556, 77, 2, layer="screen", color="#f4efe0", plate=True, alpha=0)
        self.grass = [Actor("state_grass", 0, 350, layer="air", shadow=False) for n in range(2)]
        self.set_up()
        for n in range(20):
            row = n // 4                                                # with room in the middle for the four of him
            far = (4, 66, 128, 470, 530)[row] + 14 * (n % 4) + random.uniform(-6, 6)
            self.pack.add(far, (-30, -9, 13, 32)[n % 4], random.uniform(228, 254), (76 if row < 3 else 190) + 8 * n)
        self.look(0)

    def set_up(self):
        """Everything that stands next to the trail, from the gate at the start to the gate at the finish."""
        put, looks = self.scenery.put, []

        def fan(x, y, **more):
            if not looks:
                looks.extend(FANS[n * 5 % len(FANS)] for n in range(len(FANS)))
            put(x, y, looks.pop(), face="south", fan=True, **more)

        for x in (92, GATE):
            put(x, 238, "state_gate", shadow=False)
            for side in (-1, 1):                                        # the two fires on top of it
                put(x - 1 + side * 88, 239, "flame_1", z=211, fire=True, shadow=False)
        for n, flag in enumerate(self.trail.flags):
            x = flag.x
            if flag.color == "blue":
                continue
            if flag.way < 0:                                            # the trail goes down here, so there's room behind it
                for i in range((2, 3, 1)[n % 3] if x < FOG or x > SUN else 1):
                    fan(x - 46 + 42 * i, 146 + 9 * (i % 2), holds=(None, "flag-teal", "pom-blue")[(n + i) % 3])
            elif x < SUN and n % 4 != 1:                                # and here there's room in front of it
                put(x + (-54, 0, 30, 60)[n % 4], (268, 0, 252, 280)[n % 4], "state_lantern", glows=True)
            elif n % 4 == 2:
                put(x + 20, 264, "state_heap", flip=n % 8 == 2)
        for n in range(int((GATE + 480 - LAST) / 46)):                  # on the last straight everybody is there, on both sides, up to the gate and past it
            x = LAST - 60 + 46 * n
            if abs(x - GATE) > 126:                                     # but nobody stands behind the gate
                fan(x, 147 + 7 * (n % 2), holds=(None, "flag-teal", None, "pom-blue", "flag-gold")[n % 5])
                if n % 2 or x > FINISH - 250:
                    fan(x + 23, 125 + 4 * (n % 2))
        self.heads = crowd("hall", colors="panthers", x=(LAST + GATE) // 2 - 150, y=410, wide=GATE - LAST - 90, layer="air", tint="#5a3f48")
        self.friends = crowd("hall", colors="panthers", x=GATE + 300, y=410, wide=214, layer="air", tint="#5a3f48")
        put(FINISH - 170, 252, "boy-red-hair", face="south-west", fan=True, yells=True)        # he's the last one in every year, and today he yells
        self.scenery.ready()
        Line([(FINISH + 3, MIDDLE - HALF + 2), (FINISH - 3, MIDDLE + HALF - 2)], "#d9d6bd", 5, layer="floor", alpha=0.75)
        way = []
        for x in range(336, int(self.trail.flags[3].x) + 20, 26):       # small dashes show him the shortest way past the first four flags
            way += [(x, self.line_at(x, 10)), (x + 6, self.line_at(x + 6, 10)), (x + 12, self.line_at(x + 12, 10)), None]
        self.way = Line(way[:-1], "#ffe9a8", 2, layer="floor", alpha=0.7)
        self.tape = Line([(FINISH, MIDDLE - HALF - 30), (FINISH, MIDDLE + HALF - 26)], "#3cc4b4", 4)

    # ---- the story

    def play(self):
        self.runs, self.watch.alpha, self.gap.alpha = True, 1, 1
        self.cheer([])
        self.shouts("The golden one is you as a junior", 2.4)
        yield self.until(lambda: self.next_flag > 3)
        while self.way.alpha > 0:
            self.way.alpha -= 0.02
            yield
        self.way.remove()
        yield self.until(lambda: self.thor.x > FOG)
        self.dim = 1
        self.told = "Only the flags that glow"
        yield self.until(lambda: self.thor.x > FOG + 1000)
        self.run(self.golf_flag(FOG + 1900))
        yield self.until(lambda: self.thor.x > FOG + 3150)
        self.told, self.dim = "Run with the deer", 0.4                  # it gets thinner for a moment
        self.run(self.deer())
        yield self.until(lambda: self.thor.x > FOG + 5200)
        self.told, self.dim = "Only the flags that glow", 0.9
        yield self.until(lambda: self.thor.x > SUN - 150)
        yield from self.sun_comes()
        yield self.until(lambda: self.thor.x > SUN + 1930)
        self.told = "Run around the geese"
        self.run(self.geese(SUN + 2480))
        yield self.until(lambda: self.thor.x > SUN + 2780)
        self.told = "Run close to the flags"
        yield self.until(lambda: self.thor.x > SUN + 4860)
        self.told = "It's wet, so steer early"
        self.run(self.sprinklers())
        yield self.until(lambda: self.thor.x > SUN + 6380)
        self.told = "Run close to the flags"
        yield self.until(lambda: self.thor.x > SUN + 7280)
        self.told = "Get past the golf cart"
        self.run(self.golf_cart())
        yield self.until(lambda: self.thor.x > SUN + 8530)
        self.told = "Run close to the flags"
        yield self.until(lambda: self.thor.x > SLALOM - 330)
        self.told = "Slalom! Stay close to all ten"
        yield self.until(lambda: self.thor.x > LAST)
        self.told = "Get past everybody!"
        self.cheer([])
        if abs(self.old[2].far - self.thor.x) < 420:                    # now he runs as fast as he can
            self.old[2].body.say("Here I come!", 1.6, big=True)
        yield self.until(lambda: self.thor.x > FINISH - 1100)
        self.told = "Press [space] right at the line"

    def deer(self):
        """A herd comes out of the fog behind him. They're faster than anybody here, and the biggest one jumps right over him."""
        him, before = self.thor, self.camera
        self.dim = 0.4
        for n in range(6):
            big = n == 2
            one = Actor("deer_1", -200, 0, big=big, seen=-150 - 105 * n, lane=(-64, -34, 0, 92, -48, -26)[n], ran=0.13 * n, hit=False)
            self.herd.append(one)
        self.sound("runners")                                           # you hear them before you see them
        said = 0
        while self.herd:
            dt = self.dt
            went, before = self.camera - before, self.camera
            for one in self.herd[:]:
                one.seen += 205 * dt
                one.x = self.camera + one.seen
                one.ran += (went + 205 * dt) / 300                       # a leap is that long
                gap, lane = one.x - him.x, self.trail.middle(one.x) + one.lane
                if one.big:
                    lane = him.y + 5
                elif -190 < gap < 90 and him.y - 26 < lane < him.y + 64 and not one.hit:          # they see him, and run past behind him
                    lane = him.y - 26
                one.y = lane if not one.y else one.y + (lane - one.y) * min(1, dt * 5)
                u, high = one.ran % 1, 34
                if one.big and -160 < gap < 160:                        # this leap starts behind him and ends in front of him
                    u, high, one.ran = 0.16 + 0.84 * (gap + 160) / 320, 128, 0
                k = clamp((u - 0.16) / 0.84, 0, 1)
                one.z = high * 4 * k * (1 - k)
                one.picture = "deer_%d" % (1 if u < 0.16 else 2 if k < 0.42 else 3 if k < 0.8 else 4)
                one.angle = -9 * (1 - 2 * k) if u > 0.16 else 0
                if one.big and not said and gap > -60:                  # over his head
                    said = 1
                    self.sound("wings")
                    self.whirl(him.x, him.y)
                    self.slow(0.8, None, 0.5)
                    self.shouts("Right over you!", 1.2)
                if abs(gap) < 95 and 14 < abs(one.y - him.y) < 74:      # next to them everybody runs faster
                    self.boost = max(self.boost, 62)
                elif abs(gap) < 30 and abs(one.y - him.y) < 10 and one.z < 16 and not one.hit and not one.big:
                    one.hit = True
                    self.bumps += 1
                    self.speed, self.boost = self.speed * 0.5, 0
                    self.sound("knock")
                    self.shake(2, 0.2)
                if one.seen > 760:
                    self.herd.remove(one)
                    one.remove()
            yield

    def sun_comes(self):
        """The best moment of the whole race: the fog turns gold and goes up, and there is everybody."""
        self.dim = 0
        for name in ("sky", "trees", "lawn"):
            self.fade("state_%s_blue" % name, 0, 1.4)
        self.shake(3, 0.4)
        self.told = "Run close to the flags"
        for n in range(7):                                              # geese, up into the sun
            goose = Actor("state_goose_flap", 210 + 46 * abs(n - 3) + 20 * n, 8, z=-142 - 12 * abs(n - 3), layer="screen", shadow=False, tint="#5a4a60")
            self.run(self.flies_off(goose, n))
        self.sound("gull")
        yield 1

    def flies_off(self, goose, n):
        for i in range(170):
            goose.x += 1.3
            goose.z += 1.25
            goose.flip = False
            goose.picture = "state_goose_flap" if (i // 7 + n) % 2 else "state_goose_walk"
            yield
        goose.remove()

    def golf_flag(self, x):
        """Six people run to a flag without a light. It's a golf flag, so they turn around and come right back at him."""
        flag = Actor("golf_flag", x + 190, 132)
        lost = [self.pack.add(self.camera + 700 + 34 * n, (-14, 6, -4, 13, -9, 9)[n], 0) for n in range(6)]
        for n, one in enumerate(lost):
            one.own = True
        for i in range(400):                                            # they run ahead of him, and then the wrong way
            close = clamp((self.thor.x - (x - 900)) / 760, 0, 1)
            for n, one in enumerate(lost):
                goal_x = self.camera + 480 + 30 * n + (flag.x - 40 - 26 * n - self.camera - 480 - 30 * n) * close
                goal_y = self.trail.middle(goal_x) * (1 - close) + (128 + 7 * (n % 3)) * close
                one.legs(goal_x - one.x if i else 0)
                one.x += (goal_x - one.x) * 0.2
                one.y += (goal_y - one.y) * 0.1
                one.far = one.x
            if close == 1:
                break
            yield
        if lost[0] in self.pack.all:
            lost[0].say("That's the golf flag!", 1.8, big=True)
        self.sound("aww")
        yield 0.35
        for n, one in enumerate(lost):                                  # and back
            one.flip = True
            self.run(self.comes_back(one, n))
        yield self.until(lambda: self.thor.x > x + 700)
        flag.remove()

    def comes_back(self, one, n):
        while one.x > self.thor.x - 60 and not one.gone:
            one.x -= 2.5
            one.y += (self.trail.middle(one.x) + (-15, 12, 0, 18, -9, 8)[n] - one.y) * 0.045
            one.legs(2.5)
            one.far = one.x
            yield
        one.flip, one.own = False, None

    def geese(self, x):
        """They walk across the trail and don't hurry. The big one doesn't like it when somebody gets too close."""
        flock = []
        for n in range(5):
            big = n == 2
            goose = Actor("state_goose_big" if big else "state_goose_walk", x - 26 * (n - 2), 118 - (-46, -24, 4, 62, 86)[n], big=big, angry=False)
            flock.append(goose)
        self.sound("gull")
        while flock[2].y < 330 and self.thor.x < x + 500:
            for n, goose in enumerate(flock):
                if goose.angry:
                    continue
                goose.y += 40 * self.dt
                goose.z = 3 * abs(math.sin(self.time * 7 + n))
                near = abs(goose.x - self.thor.x) < 26 and abs(goose.y - self.thor.y)
                if near is not False and near < 12:
                    goose.angry = True
                    self.boost, self.speed = 0, self.speed * 0.5
                    self.sound("flock")
                    self.burst("dust", goose, 5)
                    goose.hop(20)
                elif goose.big and near is not False and near < 46:
                    goose.angry = True
                    self.run(self.chased(goose))
            yield
        for goose in flock:
            if not goose.big:
                goose.remove()

    def chased(self, goose):
        """It runs after him, and he has never been that fast."""
        goose.say("HONK!", 1.4, big=True)
        self.sound("flock")
        self.goose = goose
        for i in range(190):
            goose.x += (self.thor.x - 44 + 8 * math.sin(self.time * 6) - goose.x) * 0.2
            goose.y += (self.thor.y + 3 - goose.y) * 0.16
            goose.z = 7 * abs(math.sin(self.time * 15))
            goose.angle = 9 * math.sin(self.time * 21)
            if i % 45 == 44:
                self.sound("flock")
            yield
        self.goose, goose.angle = None, 0
        goose.say("Honk.", 1)
        yield 2
        goose.remove()

    def sprinklers(self):
        """Somebody turned on the water. It's a golf course, and nobody asked the runners."""
        wet = [Actor("state_sprinkler", SUN + 5010 + 164 * n, (160, 268)[n % 2], shadow=False) for n in range(8)]
        bow = Actor("state_rainbow", 330, 150, layer="floor", shadow=False, alpha=0)
        self.sound("wash")
        while self.thor.x < SUN + 6300:
            self.slip = 0.2 if self.thor.x > SUN + 4940 else 0
            bow.x, bow.alpha = self.camera + 330, min(0.5, bow.alpha + 0.008)
            for n, one in enumerate(wet):
                one.flip = int(self.time * 7 + n) % 2 == 0
                one.z = -int(self.time * 11 + n * 3) % 3
                if abs(one.x - self.camera - 320) < 330 and random.random() < 0.12:
                    self.burst("drops", (one.x + random.randint(-40, 40), one.y - 40), 3)
            if self.slip and random.random() < 0.3:                     # his feet slide, and it splashes
                self.burst("drops", (self.thor.x - 8, self.thor.y - 4), 2)
            yield
        while bow.alpha > 0:
            bow.x, bow.alpha = self.camera + 330, bow.alpha - 0.01
            yield
        bow.remove()
        yield 1.5
        for one in wet:
            one.remove()

    def golf_cart(self):
        """An old man drives home right in the middle of the trail. When he hears Thor he says sorry and moves over to the far side."""
        trail, him = self.trail, self.thor
        cart = self.cart = Actor("state_cart", self.camera + 710, MIDDLE, flip=True, joint="bottom")
        cart.lane = MIDDLE
        wheels = [Actor("state_wheel", joint="middle", shadow=False) for n in range(2)]
        for wheel, x in zip(wheels, (-45, 32)):
            cart.attach(wheel, x, -12)
        self.sound("motor")
        over, said = 0, False
        while cart.x > self.camera - 80:
            dt = self.dt
            cart.x += 118 * dt
            gap = cart.x - him.x
            over = min(1, over + dt / 1.1) if said else 0
            cart.lane = trail.middle(cart.x) + 3 - 21 * over * over * (3 - 2 * over) + 3 * math.sin(self.time * 2.3)
            cart.y = min(cart.lane, him.y - 4) if abs(gap) < 120 else cart.lane       # Thor is always in front of it
            cart.z = cart.y - cart.lane + abs(math.sin(self.time * 13))
            cart.angle = 57.3 * math.atan2(trail.middle(cart.x + 40) - trail.middle(cart.x - 40), 80)
            for wheel in wheels:
                wheel.angle += 560 * dt
            if not said and gap < 330:
                said = True
                cart.say("Sorry! Sorry!", 2.5, big=True)
            elif cart.bubble and gap < 125:                             # before it lies on Thor's face
                cart.hush()
            for one in self.pack.all:                                   # everybody else runs past behind it, so you always see it
                if -90 < cart.x - one.far < 150:
                    one.aside += (cart.lane - 30 - trail.middle(one.far) - one.lane - one.aside) * min(1, 9 * dt)
            for one in self.old:
                if -90 < cart.x - one.far < 150 and one.y > cart.lane - 26:
                    one.y -= 260 * dt
            if abs(gap) < 54 and abs(cart.lane - him.y) < 13:
                self.speed, self.boost = self.speed * 0.4, 0
                self.sound("knock")
                self.shake(3, 0.2)
                him.y += 16 if him.y > cart.lane else -16
            yield
        self.cart = None
        cart.remove()

    # ---- sixty times a second

    def update(self, dt):
        if self.runs:
            self.ran += dt
            self.steer(dt)
            self.move(dt)
            for one in self.old:
                one.run(self.ran, dt)
            self.tell()
            if self.ran > OVER and not self.in_goal:
                self.runs = False
                self.finish("The race is over!", "All three of them were faster than you.", stars=0)
        self.look(dt)

    def steer(self, dt):
        """Up and down, or to the height of the mouse. It's a bit soft, like on skis, and when it's wet it's a lot softer."""
        him = self.thor
        if self.arrows[1]:
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        want = self.arrows[1] * STEER
        if self.by_mouse and self.mouse:
            want = clamp((self.mouse[1] - him.y) * 7, -STEER, STEER)
        if self.stands > 0 or self.leans:
            want = 0
        self.vy += (want - self.vy) * min(1, dt * (2.6 if self.slip > 0 else 9))
        him.y = clamp(him.y + self.vy * dt, 112, 292)
        if not self.leans:
            him.angle += (clamp(self.vy / STEER * 14, -14, 14) - him.angle) * min(1, dt * 10)

    def move(self, dt):
        him = self.thor
        self.boost = max(0, self.boost - FADE * dt)
        self.slip = max(0, self.slip - dt)
        off = abs(him.y - self.trail.middle(him.x)) > HALF + 5
        # behind the junior he has less wind in his face, and in front of him he has all of it. So the two of them stay close
        lead = him.x - self.old[2].far
        wind = 0 if self.ran < 5 else min(28, -0.07 * lead) if lead < 0 else -min(60, 0.085 * lead + 0.0007 * lead * lead)
        if lead > 0 and him.x > SLALOM:                                          # and at the end it's all up to him
            wind *= clamp(1.2 - (him.x - SLALOM) / 2500, 0.2, 1)
        fast = (FAST + wind + self.boost + (60 if self.goose else 0)) * (0.62 if off else 1)
        self.climb += (self.vy - self.climb) * min(1, dt * 2.6)                  # small taps don't cost much, a big detour does
        ahead = math.sqrt(max(900, fast * fast - (self.climb / FLAT) ** 2))
        if self.stands > 0:
            self.stands -= dt
            ahead = 0
        self.speed += (ahead - self.speed) * min(1, dt * 12)
        him.x += self.speed * dt
        if off and self.time > self.kicks:                                       # grass flies when he's off the trail
            self.kicks = self.time + 0.16
            self.burst("dust", him, 3)
        self.touch()
        while self.next_flag < len(self.trail.flags) and him.x >= self.trail.flags[self.next_flag].x:
            self.passes(self.trail.flags[self.next_flag])
            self.next_flag += 1
        if him.x >= FINISH and not self.in_goal:
            self.in_goal = True
            self.run(self.came_in())

    def passes(self, flag):
        """The closer the better, but on the wrong side of it somebody blows a whistle."""
        him, room = self.thor, 1 if self.by_mouse else 1.2             # with keys it's harder to be exact
        gap = (flag.y - him.y) * flag.way
        if flag.color == "blue":
            gap = abs(gap)
        if gap < -9:
            self.chain, self.stands, self.boost = 0, 0.62, 0
            self.wrong += 1
            self.sound("whistle")
            self.float("Wrong side!", him, "bad")
            self.feels("bad", 1.2)
            him.glide(flag.x - 4, flag.y - flag.way * 12, 0.5)
        elif gap < 0:
            flag.swing, flag.hit, self.chain = 26, 0, 0
            self.sound("pin")
        elif gap < 27 * room:
            close, later = gap < 15 * room, self.next_flag + 1                  # a flag before a long bend is worth more
            far = self.trail.flags[later].x - flag.x if later < len(self.trail.flags) else 300
            self.boost = max(self.boost, math.sqrt(2 * FADE * (CLOSE if close else NEAR) * clamp(far / 400, 0.75, 1.25)))
            self.chain += 1
            self.close += 1
            flag.swing, flag.hit = 16 if close else 6, 0
            self.sound("flutter")
            if close:
                self.burst("sparks", (flag.x + 24, flag.y - 66), 5)
                flag.flare = 1
                self.whirl(him.x, him.y)
                self.feels("good", 0.8)
            if self.chain % 10 == 0:
                self.shouts("%d flags in a row!" % self.chain)
                self.cheer([])
        else:
            self.chain = 0
            self.float("Too far away", him, "bad")
            self.feels("bad", 0.9)

    def feels(self, mood, seconds):
        """The plate with the meters turns green or red, so he sees what the last flag was worth."""
        self.mood, self.mood_till = mood, self.time + seconds
        self.gap.color = "#9df0b0" if mood == "good" else "#ff9c8c"
        self.gap.pop(1.18)

    def whirl(self, x, y):
        """He's so fast that the leaves fly up behind him."""
        for n in range(4):
            leaf = Actor(("maple-leaf", "red-leaf", "yellow-leaf", "curled-leaf")[n], x + 6 - 7 * n, y + 2, shadow=False, spin=random.choice((-1, 1)) * random.uniform(200, 420))
            leaf.vx, leaf.vz = random.uniform(60, 190), random.uniform(90, 170)
            self.leaves.append(leaf)

    def let_leaves_fly(self, dt):
        for leaf in self.leaves[:]:
            leaf.vz -= 260 * dt
            leaf.x += leaf.vx * dt
            leaf.z += leaf.vz * dt
            leaf.angle += leaf.spin * dt
            if leaf.z < 0:
                leaf.remove()
                self.leaves.remove(leaf)

    def touch(self):
        """Running into somebody slows both of them down for a moment. Until the last straight everybody makes room."""
        him = self.thor
        if him.x < LAST:
            return
        for one in self.pack.all:
            if not one.bumped and abs(one.x - him.x - 9) < 9 and abs(one.y + one.sinks - him.y) < 7:
                one.bumped = 0.5
                self.bumps += 1
                self.speed *= 0.72
                self.boost *= 0.5
                one.hop(8)
                self.sound("cloth")

    def passed(self, one):
        """He runs past himself."""
        first, before = not one.beaten, one.beaten
        one.beaten = self.time
        if first or self.time - before > 9:
            self.sound("chime")
            self.shouts("You're past the %s!" % one.name if first else "You're in front again!")
        if first and one.year > 1:
            self.run(self.answers(one))

    def caught(self, one):
        """The junior is in front again, and that's worth a word too."""
        if self.time - one.beaten > 5:
            self.sound("whoosh")
            self.shouts("The junior is past you!")
            self.feels("bad", 1.2)

    def answers(self, one):
        """He says something as soon as the words don't lie on Thor any more."""
        for n in range(120):
            if self.thor.x - one.far > 92:
                if one.far > self.camera + 48:
                    one.body.say(("They had hot dogs.", "Go! Go!")[one.year - 2], 2)
                return
            yield

    def shouts(self, text, seconds=1.4):
        """Big words that stay for a moment, one after the other."""
        wait = max(0, self.loud - self.time)
        self.loud = self.time + wait + seconds + 0.4
        self.run(self.shouted(text, seconds, wait))

    def shouted(self, text, seconds, wait):
        if wait:
            yield wait
        if self.in_goal:
            return
        words = Words(text, 300, 54, 2, layer="screen", color="#ffe9a8", plate=True)
        words.pop()
        yield seconds
        while words.alpha > 0:
            words.alpha -= 0.06
            words.y -= 0.6
            yield
        words.remove()

    def line_at(self, x, room):
        """The shortest way: straight from flag to flag, with a little room next to each of them."""
        before = (0, MIDDLE)
        for flag in self.trail.flags[max(0, self.next_flag - 3):]:
            here = (flag.x, flag.y - flag.way * room)
            if flag.x >= x:
                k = (x - before[0]) / max(1, here[0] - before[0])
                k = k * k * (3 - 2 * k) * 0.5 + k * 0.5
                return before[1] + (here[1] - before[1]) * k
            before = here
        return MIDDLE

    def press(self, key):
        if key == "space":
            self.lean()

    def click(self, x, y, thing):
        self.lean()

    def lean(self):
        """Right before the line he throws himself forward. Too early, and he slides over it on his belly."""
        left = (FINISH - self.thor.x) / max(120, self.speed)
        if not self.runs or self.leans or self.in_goal or left > 1.3:
            return
        self.leans = True
        him = self.thor
        if left < 0.38:
            him.turn(30, 0.1)
            self.speed += 170
            self.boost = 200
            self.sound("whoosh")
            self.slow(0.7, him, 0.45)
        else:
            self.boost = 0
            him.angle = 0
            him.play("slide", 0.35, stay=True)
            self.sound("splash")
            self.float("Too early!", him, "bad")

    # ---- what it looks like

    def tell(self):
        """What to do is on top. The time, and how far the next one is ahead, are on two small plates."""
        if self.time < self.next_told or self.in_goal:
            return
        self.next_told = self.time + 0.1
        self.call(self.told)
        self.watch.text = clock(int(self.ran * TEN))
        ahead = [one for one in self.old if one.far > self.thor.x]
        if ahead:
            first = min(ahead, key=lambda one: one.far)
            self.gap.text = "%s %d m" % (first.title, int((first.far - self.thor.x) * METERS) + 1)
        else:
            self.gap.text = "You lead %d m" % (int((self.thor.x - max(one.far for one in self.old)) * METERS) + 1)
        if self.mood and self.time > self.mood_till:
            self.mood, self.gap.color = None, "#f4efe0"

    def look(self, dt):
        him = self.thor
        if not self.in_goal:
            if self.runs:                                               # when he's fast he gets ahead of the view a bit
                self.lead += (200 + 0.45 * max(-90, self.speed - FAST) - self.lead) * min(1, dt * (0.9 if self.ran < 4 else 5))
            self.camera = max(0, him.x - self.lead)
        self.day += ((1 if him.x > SUN - 200 else 0) - self.day) * min(1, dt * 1.6)
        self.haze += (self.dim - self.haze) * min(1, dt * (1 if self.dim else 1.5))
        late = int(12 * clamp((him.x - SUN + 2700) / 2500, 0, 1)) / 12                   # the sun is already behind the fog, and it gets pink
        self.light = mix(mix(DAWN, mix(FOGGY, ROSY, late), self.haze), MORNING, self.day)
        was, self.beat = self.lamps, self.beat + 1
        color, self.dark = paint(self.light), paint(mix((40, 48, 84), (92, 58, 62), self.day))
        self.lamps = paint(mix((226, 220, 236), (255, 240, 222), self.day))              # a flag has a light of its own
        self.new_light = color != self.color or was != self.lamps
        self.color = color
        self.trail.show(self, dt, 0.95 - 0.55 * self.day, color)
        self.scenery.show(color)
        self.pack.run(dt if self.runs or self.in_goal else 0, color)
        if self.runs and him.x < LAST - 300:
            self.pack.fill(dt, 0 if self.cart or self.herd else 2 if self.day > 0.5 else 3)
        self.throw_shades()
        self.fog.alpha = self.haze
        self.fog.x, self.fog.z = him.x - self.camera + 90, 20 - (him.y + 200)
        if self.new_light:
            self.fog.tint = paint(mix(mix((112, 142, 204), (236, 158, 158), late), (255, 190, 120), min(1, self.day * 3)))
            for bank in self.banks:
                bank.tint = self.fog.tint
        for n, bank in enumerate(self.banks if self.haze > 0.01 or self.dim else []):
            bank.alpha = (0.8, 0.65, 0.7)[n] * self.haze
            bank.x = 1020 - (self.camera * (0.5, 0.8, 1.3)[n] + self.time * 14 + 500 * n) % 1400
            bank.y, bank.z = 24 + n, (24 - 128, 25 - 196, 26 - 304)[n]
        self.sun.alpha, self.sun.x, self.sun.z = self.day * 0.8, self.camera + 500, -226
        for n, one in enumerate(self.grass):
            one.x = self.camera + 380 + 760 * n - self.camera * 1.4 % 760
            one.tint = paint(mix((90, 110, 160), (120, 70, 60), self.day))
        for one in self.scenery.out[self.beat % 3::3]:                  # a third of them every time, that's quick enough
            if getattr(one, "fire", False):
                one.picture = "flame_%d" % (1 + int(self.time * 11 + one.x) % 9)
            elif getattr(one, "yells", False) and not one.bubble and abs(one.x - him.x - 150) < 170 and self.runs:
                one.say("Go! Go! You've got this!", 2.5, big=True)
                one.hop(16)
            elif getattr(one, "fan", False) and not one.z and random.random() < (0.06 if abs(one.x - him.x) < 200 else 0.012):
                one.hop(12)
        self.breath(dt)
        self.let_leaves_fly(dt)
        self.tidy_names()
        for n, one in enumerate(self.boughs):                           # the leaves right in front of us go by faster than the ground
            one.x = self.camera + 900 - (self.camera * 1.5 + 1310 * n + 2120) % 2620     # and none of them hangs in front of the finish
            one.tint = paint(mix((96, 112, 158), (178, 132, 112), self.day))

    def tidy_names(self):
        """No name lies on Thor, on another name, or under the plates and the big words at the top."""
        him, used = self.thor, []
        for one in sorted(self.old, key=lambda one: -one.year):
            words = one.label
            if not words.alpha:
                continue
            high, wide = words.y, 26 + 5 * len(words.text)
            if abs(words.x - him.x) < wide and -26 < him.y - high < 72:
                high = him.y - 76
            for x, y in used:
                if abs(words.x - x) < wide + 34 and abs(high - y) < 27:
                    high = y - 27
            one.lift += (high - words.y - one.lift) * 0.3
            used.append((words.x, high))
            words.y += one.lift
            at = words.x - self.camera
            if self.cart and self.cart.bubble and abs(words.x - self.cart.x) < 130:       # he's saying sorry there
                words.alpha = 0
            if words.y < 102 and (at > 470 or self.loud > self.time and at > 110) or words.y < 62:
                words.alpha = 0

    def throw_shades(self):
        """Everybody close to the picture gets a long shadow once the sun is there."""
        if self.day < 0.05:
            return
        near = [self.thor] + [one.body for one in self.old if one.body.alpha] + [one for one in self.pack.all if -60 < one.x - self.camera < 700]
        while len(self.shades) < len(near):
            self.shades.append(Shade(self.thor))
        for n, shade in enumerate(self.shades):
            if n < len(near):
                shade.under(near[n], self.day, self.time)
            else:
                shade.alpha = 0

    def breath(self, dt):
        """It's cold, so everybody breathes little clouds. They fly along for a moment and get thin."""
        if self.runs and self.time > self.next_breath and self.day < 0.6:
            self.next_breath = self.time + 0.28
            who = self.thor if len(self.air) % 3 == 0 or not self.pack.all else random.choice(self.pack.all)
            self.air.append(Actor("puff", who.x + 17, who.y + 1, z=who.z + 37, scale=0.45, alpha=0.6, shadow=False, goes=230))
        for one in self.air[:]:
            one.goes *= 1 - 1.6 * dt
            one.x += one.goes * dt
            one.z += 9 * dt
            one.scale += 0.5 * dt
            one.alpha -= 0.62 * dt
            if one.alpha <= 0:
                one.remove()
                self.air.remove(one)

    # ---- the end

    def came_in(self):
        """He's in, and one after the other the younger ones come in too. Then all four of him stand under the gate."""
        him, ran = self.thor, self.ran
        self.runs = False
        self.call()
        beaten = sum(ran < than for than in TIMES)
        mine = max([int(ran * TEN)] + [int(than * TEN) + 1 for than in TIMES if than <= ran])      # nobody loses with the same time
        self.best("state", mine, low=True)
        self.cheer([])
        self.sound("win")
        self.burst("confetti", (him.x, him.y - 30), 26)
        self.shake(4, 0.3)
        self.watch.alpha = self.gap.alpha = 0
        self.heads.wave(2)
        self.run(self.tears(him))
        self.run(self.others_come_in())
        watch = Words(clock(mine), GATE - 1, 119, 3, color="#ffe9a8")
        him.angle = 0
        him.glide(him.x + 80, 262, 0.35)                                # he goes past the gate on our side, so nothing hides him
        view = self.camera
        spots = [GATE - 117, GATE - 39, GATE + 39]
        for one in self.old:
            one.stop()
            if one.seconds <= ran:                                      # he was faster, so he's there already
                one.body.x, one.body.y = spots[one.year - 1], 266
                one.stand_still("stands")
            else:
                one.body.x = min(one.body.x, self.camera - 60)
        for i in range(90):
            if i == 22:
                him.glide(GATE + 117, 266, 1.1)
            k = (i + 1) / 90
            k = k * k * (3 - 2 * k)
            self.camera = view + (GATE - 320 - view) * k
            yield
        him.face = "south-west"
        times = [Words(clock(mine), GATE + 117, 288, 2, plate=True, color="#ffe9a8")]
        for one in sorted(self.old, key=lambda one: one.seconds):
            behind = one.seconds > ran
            if behind:
                now, to = ran, one.seconds
                start, end = self.camera - 60, spots[one.year - 1]
                for i in range(54):                                     # the clock runs on until he's in
                    k = (i + 1) / 54
                    one.body.x, one.body.y = start + (end - start) * k * (2 - k), 266
                    one.body.picture = one.step(one.body.x * 1.2)
                    watch.text = clock(int((now + (to - now) * k) * TEN))
                    if i % 6 == 0:
                        self.sound("tap")
                    yield
                yield 0.25
                ran = to
            one.stand_still("stands" if one.year < 3 else "front")
            one.body.hop(12)
            if behind:                                                  # everybody who comes in after him is a star
                self.earn(one.year)
            else:
                self.sound("chime")
            times.append(Words(clock(int(one.seconds * TEN)), spots[one.year - 1], 288, 2, plate=True, color=COLORS[one.year - 1]))
            yield 0.25
        watch.text = clock(mine)
        yield from self.photo()
        lines = {3: "You beat all three of them.", 2: "You beat two of them. The junior was faster.", 1: "You beat the freshman. The other two were faster.",
                 0: "All three of them were faster than you."}
        self.finish(clock(mine), lines[beaten], "You ran close to %d flag%s." % (self.close, "" if self.close == 1 else "s"))

    def others_come_in(self):
        """The race goes on behind the four of him, one after the other runs in under the gate."""
        for n in range(9):
            one = self.pack.add(self.camera - 60, (-12, 8, -3, 14)[n % 4], 262 + 9 * (n % 3))
            one.y = MIDDLE + one.lane
            yield 0.75 + 0.2 * (n % 3)

    def tears(self, him):
        """The tape goes with him for a bit, and then it flies off."""
        top, foot = MIDDLE - HALF - 30, MIDDLE + HALF - 26
        for i in range(14):
            self.tape.points = [(FINISH, top), (him.x + 12, him.y - 34), (FINISH, foot)]
            yield
        for i in range(26):
            x, y = him.x + 12 - i * 2, him.y - 34
            self.tape.points = [(FINISH, top), (x - 30, y - 16 - 5 * math.sin(i / 2)), None, (FINISH, foot), (x - 34, y + 14 + 5 * math.sin(i / 2))]
            yield
        self.tape.remove()

    def photo(self):
        """Everybody jumps, and somebody takes a picture."""
        self.thor.face, self.thor.picture = "south", "state_cheers"
        for one in self.old:
            one.cheer()
        self.sound("bell")
        self.burst("confetti", (GATE - 80, 120), 24)
        self.burst("confetti", (GATE + 80, 120), 24)
        for one in [self.thor] + [one.body for one in self.old]:
            one.hop(20, 0.4)
            yield 0.07
        self.sound("shutter")
        self.heads.wave(1.5)
        for n in range(6):                                              # it rains paper on all four of him
            self.burst("confetti", (GATE - 250 + 97 * (n * 2 % 6), 96), 9)
            yield 0.17

    def demo(self):
        yield 0.6
        while True:
            off = self.line_at(self.thor.x + 60, 9) - self.thor.y
            if abs(off) > 6:
                yield self.hold("down" if off > 0 else "up", min(0.3, abs(off) / STEER))
            else:
                yield 0.08
