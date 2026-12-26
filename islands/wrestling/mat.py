"""What every year has: a mat, a referee, somebody to wrestle with, and a pin that takes two seconds."""
import math

from minigame import Actor, Box, Game, Key, Words, clamp, pictures

FLOOR = 262                                            # where everybody stands
RED = "red-short red-red-braids red-messy2 red-curls red-round red-scarf".split()
PURPLE = ["purple-" + who for who in "parted braids messy short blond messy2 round brown red-braids curls blond-curls scarf dark-scarf".split()]
EVERYBODY = RED + PURPLE + ["orange-blond", "green-blond-curls", "blue-dark"]
pictures("wrestlers.png", 48, 74, EVERYBODY + ["referee"], turns=True)
pictures("walks.png", 48, 74, ["%s-%d" % (who, i) for who in EVERYBODY + ["referee"] for i in range(1, 9)], whole=True)
pictures("holds.png", 60, 88, ["%s-%s" % (who, does) for who in EVERYBODY for does in ("grabs", "reaches")], whole=True)
pictures("backs.png", 76, 44, [who + "-back" for who in EVERYBODY], whole=True)
pictures("rolls.png", 44, 44, [who + "-rolls" for who in EVERYBODY], whole=True)
pictures("thor_paws.png", 62, 62, "thor_paws", whole=True)
# her green arm up, her red arm up, and on her belly: only looking, with the hand up, and with the hand flat on the mat
pictures("referee.png", 100, 100, "ref-green ref-red ref-lies ref-hand ref-slap", whole=True)


class Him:
    """Somebody to wrestle with, and how they do it. All of them lean a little before they go, and each one does it differently."""
    wait, lean, aims = 0.7, 1.1, 1                     # seconds until they try something, and how long it takes them
    fakes, dives, kicks, downs = 0, 0, 2, 3            # how often they pretend, how often they go for the legs, and what it takes to pin them
    twice = turns = hears = False                      # hears is somebody who stops for the whistle of another mat

    def __init__(self, who, says="", **how):
        self.who, self.says = who, says
        for key, value in how.items():
            setattr(self, key, value)


class Wrestler(Actor):
    """Somebody who walks with real steps. does is what they're in the middle of: "grabs", "reaches" with both arms up, "rolls" or "back" for lying on it."""
    does, steps = None, 0
    shows = None                                       # a picture of its own, like the referee with her arm up. It looks to the right

    def __init__(self, who, x, y=FLOOR, face="west", **settings):
        Actor.__init__(self, who, x, y, face=face, joint="bottom", **settings)
        self.who, self.here = who, (x, y)

    def dress(self):
        """Picks the picture for right now. Only the ones for standing turn by themselves, all the others look to the right and get flipped."""
        (x, y), self.here = self.here, (self.x, self.y)
        far = abs(self.x - x) + abs(self.y - y)
        # a ball turns round its middle, and everybody else round the feet
        self.joint = None if self.does == "rolls" else "bottom"
        if self.shows:
            self.picture, self.flip = self.shows, self.face == "west"
        elif self.does:
            self.picture, self.flip = "%s-%s" % (self.who, self.does), self.face == "west"
        elif 0.1 < far < 30 and not self.z and not self.angle and self.face != "north":
            self.steps = (self.steps + far / 7) % 8
            self.picture = "%s-%d" % (self.who, int(self.steps) + 1)
            self.flip = self.face == "west" if self.face in ("west", "east") else self.x < x
        else:
            self.picture, self.flip = self.who, False

    def lie(self, x, way):
        """On the back, with the middle at x and the head to the way side."""
        self.stop()
        self.does, self.face, self.x, self.z, self.angle = "back", "west" if way > 0 else "east", x, -6, 0

    def rise(self, seconds=0.25):
        """Up on both feet again, out of whatever it was."""
        way = 1 if self.face == "west" else -1
        if self.does == "back":
            self.angle, self.x, self.z = 90 * way, self.x - 33 * way, 15
        self.does = None
        self.turn(0, seconds)

    def gets_up(self, x, y=None, seconds=0.3, high=26):
        """Rolls over to there and stands up. Like this nobody ever gets up right in front of somebody else, or right behind them."""
        self.stop()
        self.does, self.angle, self.z = "rolls", 0, max(14, self.z)
        self.turn(360 if x > self.x else -360, seconds)
        yield self.toss(x, self.y if y is None else y, seconds, high)
        self.does, self.angle, self.z, self.here = None, 0, 0, (self.x, self.y)


class Mat(Game):
    """One thing goes on at a time, like holding on to somebody or a pin, and that's self.now. It hears about the time and about Space."""
    night = 0
    by_mouse = False
    where = 320                                        # the middle of the mat, for a place with more than one

    wanted = count = shown = None
    back = lowers = 0
    him_y = FLOOR                                      # how far down the one lies who gets pinned

    def furnish(self):
        self.now, self.ease, self.pins, self.oops, self.breath, self.key, self.late = None, 1, 0, 0, 1, None, False
        self.spot = Actor("mat_light", 0, FLOOR + 6, layer="floor", alpha=0, shadow=False)
        self.lamp = Box(320, FLOOR - 26, 1, 1, None, shines=132 if self.night else 0)
        self.cast = []
        self.ref = self.wrestler("referee", 128, FLOOR - 30, "east")
        self.thor = Actor("thor", 296, FLOOR, face="east", joint="bottom")
        self.paws = Actor("thor_paws", 0, 0, joint="bottom", alpha=0, shadow=False)

    def wrestler(self, who, x, y=FLOOR, face="west", **settings):
        one = Wrestler(who, x, y, face, **settings)
        self.cast.append(one)
        return one

    def paws_on(self, x, y, up=9, z=0, angle=0):
        """Thor sits behind whoever lies there at y and has both paws on them. The paws are a picture of their own, because they're in front."""
        thor, paws = self.thor, self.paws
        thor.play("pins", 0.2, stay=True)
        thor.face, thor.x, thor.y, thor.z, thor.angle = "south", x, y - up, z, angle
        paws.x, paws.y, paws.z, paws.angle, paws.alpha = x, y + 1, z + up + 1, angle, 1

    def room(self, him, far=84):
        """Thor hops to the side when he stands too close to somebody who lies there."""
        thor = self.thor
        if him and him.does == "back" and abs(thor.x - him.x) < far:
            side = 1 if thor.x > him.x else -1
            if not 60 < him.x + far * side < 580:
                side = -side
            thor.stop()
            thor.toss(him.x + far * side, FLOOR, 0.25, 34)

    def lifts(self, color, seconds=0.9):
        """She lifts the arm of whoever scored. Thor is green, and red means that somebody got him."""
        ref = self.ref
        if ref.shows in ("ref-lies", "ref-hand", "ref-slap"):
            return
        # the pictures look at us, so nobody turns them round
        ref.face, ref.shows, self.lowers = "south", "ref-" + color, self.time + seconds
        ref.hop(8, 0.2)

    def flop(self, x, side):
        """The referee throws herself on her belly next to them, because she has to see both shoulders. side is where she lies, seen from him."""
        ref = self.ref
        ref.stop()
        ref.shows, ref.angle, ref.z, ref.does = None, 0, 0, None
        ref.face = "west" if side > 0 else "east"
        away = abs(ref.x - (x + 120 * side))
        yield ref.glide(x + 130 * side, self.him_y + 5, clamp(away / 420, 0.12, 0.45))
        ref.shows = "ref-lies"
        self.sound("slide")
        yield ref.toss(x + 82 * side, self.him_y + 5, 0.2, 16)
        ref.thump(2)

    def slap(self, last=False):
        """Her flat hand comes down on the mat. The last one is the one everybody hears."""
        ref = self.ref
        ref.shows = "ref-slap"
        side = 1 if ref.face == "west" else -1
        self.sound("last_slap" if last else "slap")
        if last:
            self.shake(3, 0.2)
            self.burst("dust", (ref.x - 32 * side, ref.y - 3), 8)
        ref.hop(4 if last else 2, 0.15)

    def stands_up(self):
        """The referee gets up again."""
        ref = self.ref
        if ref.shows:
            ref.stop()
            ref.shows, ref.angle, ref.z = None, 0, 0
            ref.hop(10, 0.25)

    def let_go(self):
        """Thor stands there with nobody in his paws."""
        thor = self.thor
        thor.stop()
        thor.angle = thor.z = self.paws.alpha = 0

    def whistle(self, seconds=0.22):
        """Nobody starts before it and nobody stops before it."""
        self.sound("whistle_long" if seconds > 0.3 else "whistle")

    def gives(self, seconds, hand=1.5):
        """How long he gets for something. Somebody who has trouble gets more, and with a mouse it's hand times as long, because a hand takes a moment to get there."""
        return seconds * self.ease * (hand if self.by_mouse else 1)

    def way(self, x, near=10):
        """Which way he leans, -1 or 1: the arrow keys, or the side of x where the mouse is."""
        if self.arrows[0]:
            self.by_mouse = False
        elif self.mouse_moved:
            self.by_mouse = True
        if not self.by_mouse or not self.mouse:
            return self.arrows[0]
        far = self.mouse[0] - x
        return 0 if abs(far) < near else 1 if far > 0 else -1

    def update(self, dt):
        if self.wanted and self.time >= self.back:
            now = self.wanted, self.count() if self.count else None
            if now != self.shown:
                self.shown = now
                self.call(*now)
        if self.now:
            self.now.update(dt)
        if self.lowers and self.time > self.lowers:
            self.lowers = 0
            if self.ref.shows in ("ref-green", "ref-red"):
                self.ref.shows = None
        for one in self.cast:
            if not one.gone:
                one.dress()
        if self.night:
            self.darkness += (self.night - self.darkness) * min(1, dt * 4)

    def press(self, key):
        if key == "space" and self.now:
            self.now.space()

    def click(self, x, y, thing):
        if self.now:
            self.now.space()

    def time_up(self):
        """Whoever is on the mat may finish, so play() is what ends it."""
        self.late, self.clock = True, None

    def demo(self):
        """Somebody plays it who knows how."""
        while self.time < 15:
            key = self.now and self.now.right()
            if key == "space":
                yield self.tap(key)
                yield 0.4
            elif key:
                yield self.hold(key, 0.2)
            else:
                yield 0.1

    def show(self, key=None, x=0, y=0):
        """A key that's right just now, for somebody who does this for the first time. With nothing it goes away."""
        if self.key and self.key.key != key:
            self.key.remove()
            self.key = None
        if key and not self.key:
            self.key = Key(key, x, y)
        elif key:
            self.key.x, self.key.y = x, y

    def light(self, x=None, y=FLOOR):
        """The mat lights up under somebody, and that always means Space."""
        self.spot.alpha = 0 if x is None else 1
        self.spot.x, self.spot.y = x or 0, y + 6
        self.spot.shines = 46 if x is not None and self.night else 0

    def slam(self, who, much=5):
        """Somebody comes down on the mat, and for a moment all the lights are on."""
        self.sound("mat")
        who.thump(much)
        self.freeze(0.06)
        if self.night:
            self.darkness = 0.15

    def wants(self, text=None, count=None):
        """What he has to do right now. It stays at the top, and count() says how far he is with it."""
        self.wanted, self.count, self.shown, self.back = text, count, None, 0
        if not text:
            self.call()

    def tell(self, text=None, sub=None, seconds=3):
        """Something new at the top for a moment, and then what he has to do is there again."""
        self.shown, self.back = None, self.time + seconds
        self.call(text, sub, seconds)

    def easier(self, much):
        """Whoever has trouble gets more time, and whoever has none gets less."""
        self.ease = clamp(self.ease + much, 0.8, 1.5)

    def passed_back(self, thor):
        """He was pushed into the people, and they hand him back over their heads."""
        thor.toss(20, FLOOR - 60, 0.3, 90, z=74)
        thor.turn(-90, 0.3)
        yield 0.32
        self.fans.say("We've got him.", 1.2)
        self.cheer(self.fans, 1)
        thor.face = "west"
        yield thor.toss(210, FLOOR - 60, 0.62, 18, z=74)
        thor.turn(0, 0.25)
        yield thor.toss(270, FLOOR, 0.26, 26)

    def hand_up(self, x, him=None):
        """They shake hands, the referee holds up his paw, and then everybody knows who won."""
        thor, ref = self.thor, self.ref
        self.let_go()
        thor.bar, thor.face = None, "east"
        if him:
            him.stop()
            him.bar = None
            # she goes round behind them, and waits on his side with enough room
            ref.stop()
            ref.angle, ref.z, ref.shows, ref.face, ref.y = 0, 0, None, "west" if ref.x > x - 104 else "east", FLOOR - 30
            ref.glide(x - 104, FLOOR - 12, 0.4)
            thor.glide(x - 20, FLOOR, 0.4)
            if him.does == "back" or him.x < thor.x + 50:
                # he comes over to the other side of Thor, so the two of them look at each other
                yield from him.gets_up(x + 56, FLOOR, 0.45, 84)
            else:
                him.does, him.angle, him.z, him.face = None, 0, 0, "west"
                yield him.glide(x + 56, FLOOR, 0.4)
            him.face = "west"
            thor.play("grabs", 0.2, stay=True)
            him.does = "grabs"
            self.sound("tap")
            yield 0.6
            him.does, him.face = None, "east"
            # the card at the end comes at 245, so he stays right next to him
            him.glide(x + 68, FLOOR - 4, 0.4)
        ref.stop()
        self.let_go()
        ref.angle, ref.z, ref.face, ref.shows = 0, 0, "east", None
        thor.x, thor.y, thor.face = x, FLOOR, "south"
        thor.play("wins", 0.1, stay=True)
        ref.glide(x - 50, FLOOR - 1, 0.4)
        if self.night:
            self.night = 0.25
        yield 0.4
        ref.face = "south"
        if him:
            him.face = "west"
        thor.hop(16)
        self.burst("confetti", (x, 90), 30)
        self.cheer(None, 2)
        yield 1.8


class Piece:
    """One part of a match against somebody. How often he has been down is the bar over him."""

    def __init__(self, game, one, him=None, pinned=True):
        self.game, self.one, self.home, self.pinned = game, one, game.where, pinned
        self.him = him or game.wrestler(one.who, self.home + 340)
        self.left, self.act, self.time, self.pin, self.over, self.began = one.downs, None, 0, None, False, game.time
        self.new, self.scripts = not him, []
        self.run(self.come())

    def run(self, script):
        """Like in the game, but it ends when his time is over."""
        self.scripts.append(script)
        return self.game.run(script)

    def right(self):
        """The key somebody presses who knows how it goes."""
        if self.pin:
            return {-1: "left", 1: "right"}.get(self.pin.up)

    def give_up(self):
        """Time is over and nobody was pinned, so both of them get up."""
        game, him, thor = self.game, self.him, self.game.thor
        for script in self.scripts:
            game.cancel(script)
        if self.pin:
            self.pin.number.remove()
        game.light()
        game.show()
        game.let_go()
        if him.does == "back":
            him.rise(0)
        for one in (him, game.ref):
            one.stop()
            one.angle, one.z, one.does = 0, 0, None
        him.bar = thor.bar = None
        thor.face, thor.y, self.act, self.over = "east", him.y, None, True

    def near(self, x, far):
        """The same place, but not further from the middle of the mat than that."""
        return clamp(x, self.home - far, self.home + far)

    def update(self, dt):
        him = self.him
        if self.pin:
            self.pin.update(dt)
            if self.pin.over and self.act != self.done:
                self.act = self.done
                self.run(self.won())
        elif self.act:
            self.time += dt
            self.act(dt)
        him.bar = self.left / self.one.downs if self.left > 0 and not self.pin else None

    def done(self, dt):
        """Nothing goes on any more."""

    def scored(self, points):
        """One more time down."""
        game = self.game
        self.left -= 1
        game.good((self.him.x, self.him.y - 60), points)
        game.cheer(game.fans, 0.9)
        game.easier(-0.04)

    def hold_him(self, x, way):
        """That was the last time, so the referee comes sliding and counts."""
        self.him.lie(x, way)
        self.pin = Pin(self.game, self.him, x, way, self.one.kicks, 1.1 - 0.1 * self.game.ease)

    def won(self):
        """Two seconds. The referee hits the mat, and he goes home."""
        game, him, thor = self.game, self.him, self.game.thor
        took = game.time - self.began
        game.whistle(0.5)
        game.pins += 1
        game.good((him.x, him.y - 90), 100 + int(clamp(30 - took, 0, 20) * 5), "Pin!")
        if game.best("pin", round(took, 1), low=True) and game.pins > 1:
            game.float("Your fastest!", (him.x, him.y - 116), "good")
        game.slam(him, 7)
        game.cheer(game.fans, 2)
        yield 0.5
        self.pin.number.remove()
        game.stands_up()
        game.let_go()
        thor.face, thor.x, thor.y, him.bar = "south", self.pin.x - 40, him.y, None
        thor.hop(20)
        him.rise()
        him.toss(self.pin.x + 30, him.y, 0.25, 14)
        yield 0.35
        him.z, him.face = 0, "east"
        self.over = True


class Pin:
    """Both of his shoulders have to stay down for two seconds. When one comes up, Thor leans on it. The referee lies next to them and counts with her hand."""

    def __init__(self, game, him, x, way, kicks, hard):
        self.game, self.him, self.x, self.way, self.kicks, self.hard = game, him, x, way, kicks, hard
        self.tip, self.up, self.held, self.gone, self.rest, self.over, self.lost, self.count = 0, 0, 0, 0, 0.45, False, 0, 0
        self.number, self.side, self.lean = Words("", x, him.y - 104, 3, "#ffe08a"), 1, 0
        game.him_y = him.y
        game.light()
        self.lay()
        # she lies on the side where the head is, unless there's no room
        side = way if 60 < x + 130 * way < 580 else -way
        game.run(game.flop(x, side))

    def lay(self, shake=0):
        """Him on his back, and Thor on top of him with both paws. When one end comes up, Thor goes up with it."""
        him, high = self.him, 30 * abs(math.sin(math.radians(self.tip)))
        him.x, him.z, him.angle = self.x + shake, high - 6, -self.tip
        self.game.paws_on(self.x + 8 * self.way + self.lean, him.y, 9, high * 0.55 - 10, -0.4 * self.tip)

    def update(self, dt):
        game, way = self.game, self.game.way(self.x)
        self.gone += dt
        if self.over:
            return
        if self.up:
            self.kick(dt, way)
        else:
            self.wait(dt)
        self.lean += (7 * way - self.lean) * min(1, dt * 10)
        self.lay(math.sin(self.gone * 38) * 1.2 if self.up else 0)

    def kick(self, dt, way):
        """One end of him is off the mat, so nobody counts until Thor leans on it."""
        game = self.game
        self.tip += (self.up * 34 - self.tip) * min(1, dt * 9)
        self.lost += dt
        self.held = self.held + dt if way == self.up else 0
        if self.held > 0.1:
            self.kicks, self.up, self.lost, self.rest = self.kicks - 1, 0, 0, (0.4 + 0.3 * game.ease) / self.hard
            game.sound("knock")
            game.shake(2, 0.1)
            game.good((self.x, self.him.y - 70), 10)
        elif self.lost > game.gives(1.2) and self.count:
            # she has to start again from one
            self.number.text, self.count = "", 0
            game.bad(None, minus=10)
            game.sound("mat")

    def wait(self, dt):
        game = self.game
        self.tip -= self.tip * min(1, dt * 16)
        self.rest -= dt
        self.count += dt
        if self.kicks > 0 and self.rest < 0:
            self.up = self.side = -self.side if game.time % 1 < 0.7 else self.side
            game.sound("cloth")
            return
        # her hand goes up a moment before it comes down
        if 0.55 < self.count % 1 < 0.9 and game.ref.shows == "ref-lies" or 1.3 < self.count < 1.9 and game.ref.shows == "ref-slap":
            game.ref.shows = "ref-hand"
        text = "" if self.count < 0.9 else "ONE" if self.count < 1.9 else "TWO"
        if text != self.number.text:
            self.number.text = text
            self.number.pop(1.6)
            game.slap(text == "TWO")
        if self.count >= 2 and self.kicks <= 0:
            self.over = True


class Waits:
    """Nothing is left to do but Space."""
    done = False

    def update(self, dt):
        """It can take as long as he likes."""

    def space(self):
        self.done = True

    def right(self):
        return None if self.done else "space"
