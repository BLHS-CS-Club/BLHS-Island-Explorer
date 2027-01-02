"""Everything you need to make a game for your island.

    import random
    from grape import island
    from minigame import Actor, Game


    class CatchTheBug(Game):
        title = "Catch the bug"
        how = "Click the bug as many times as you can."
        controls = [("mouse", "click the bug")]
        scene = "clubhouse"
        clock = 20
        goals = (100, 300, 500)

        def start(self):
            self.bug = Actor("bug", 210, 160, clicks=True)

        def click(self, x, y, thing):
            if thing == self.bug:
                self.good(self.bug, 10)
                self.bug.x = random.randint(50, 370)
                self.bug.y = random.randint(90, 230)
            else:
                self.bad(self.bug, "Missed!")


    island(host="host", game=CatchTheBug, hello=["There's a bug in our code. Can you catch it?"])

That's a whole island. The folders examples/08-click to examples/17-moves have ten small
games like this one, and each of them has one new thing in it. The nine in the folder games
are longer, and they're good ones to start your own game from.

The screen is 640 across and 300 down. (0, 0) is the top left corner, x goes
right and y goes down. An actor's x and y are where it touches the ground.

You can also start a game from one of your own functions, and you get it back
when it's over:

    game = yield CatchTheBug()
    yield say("You got " + str(game.score) + " points.", who="host")

The game runs its own copy of this file, so changing yours changes nothing.
"""
import gc
import math
import random

WIDTH = 640
HEIGHT = 300
STEP = 1 / 60

# what the engine is told about an actor, in this order
_FIELDS = (
    "picture", "x", "y", "z", "frame", "angle", "scale", "flip", "alpha", "tint",
    "layer", "face", "shadow", "lit", "bar", "bubble", "on", "hops", "clicks", "stride", "holds", "shines",
    "playing", "joint", "part_of", "still",
)
_PLAIN = (None, 0, 0, 0, 0, 0, 1, False, 1, None, None, None, True, False, None, None, None, False, False, None, None, 0,
          None, None, None, False)
# what somebody new looks like before anything is said about him
_FRESH = dict(zip(_FIELDS, _PLAIN))


class _Nobody:
    pass


# in the browser an object's __dict__ is a copy, and here it goes on changing with the object
_nobody = _Nobody()
_LIVE = _nobody.__dict__ is _nobody.__dict__
_SHINES = _FIELDS.index("shines")
_HOLDS = _FIELDS.index("holds")
# how often the key that uses things is shown before he knows it
_TEACH = 3
# the keys that use what he stands at
_USES = ("space", "e", "enter")
_ARROWS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
# the ground is seen from the side, so a step up the screen is really this much longer
_LEAN = 1.4
# what a game keeps about itself, so no function in it can have one of these names
_TAKEN = ("level", "settings", "score", "streak", "stars", "time", "dt", "arrows", "mouse", "mouse_down", "mouse_moved",
          "holding", "over", "quit", "me", "at", "clock", "lives", "theirs", "goals", "walls", "windows", "painted", "bounds",
          "camera", "backs", "records", "instruments", "darkness", "sounds_like", "lost_rounds")
# what can be a dict with a row for each level
_NUMBERS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
_BY_LEVEL = ("title", "how", "controls", "scene", "clock", "lives", "goals", "first_star", "school", "darkness", "sounds_like")
# how many seconds early the notes of a song are asked for, so they come out in time
_EARLY = 0.15
_NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_WAYS = ("east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east")
# how many pictures of a move go by in a second, and how many a move has until it's painted
_FILM = 12
_FRAMES = 8

_game = None
_sheets = {}
_people = []
_names = set()
_tones = set()
# the instruments a game can really play on this island. None is all of them, for a test that has no engine
_plays = None
_sounds = set()
_places = set()
_floor = None
# how many pictures every move under MOVES in paint.txt has, like {"girl-shoot": 8}. -8 is one that isn't painted yet
_moves = {}


def _at_the_top(word):
    # the screen gets the list of pictures before the game starts, so one that comes later would never show up
    if _game and not (_game.over or _game.quit):
        raise RuntimeError("%s(...) has to be at the top of your file, over the class, because the pictures get loaded before the game starts." % word)


def pictures(file, wide, tall, names, turns=False, whole=False):
    """Cuts a picture file into small pictures, left to right and top to bottom, and names them.

    pictures("goods.png", 32, 32, "apple bread cheese milk")

    After that Actor("bread") works. A file that is one whole picture needs no
    line here, because its name is the file's name.

    turns=True is for a file where every row is one thing seen from eight sides,
    south first and then south-east, east and on round. It turns the way it goes.

    whole=True keeps the empty space round each picture. Use it when they are the
    steps of one move, so what's in them doesn't jump about.
    """
    _at_the_top("pictures")
    if isinstance(names, str):
        names = names.split()
    _sheets[file] = [wide, tall, list(names), turns, whole]
    _names.update(names)


def people(names):
    """Brings in people from the school, who turn and walk by themselves.

    PEOPLE = people("counselor track-captain")

    It gives back the list of their names, and after that Actor(random.choice(PEOPLE)) works.
    When the name is right there in the brackets, like Actor("counselor"), you don't need it.
    """
    _at_the_top("people")
    if isinstance(names, str):
        names = names.split()
    _people.extend(n for n in names if n not in _people)
    _names.update(names)
    return names


# ---- small helpers -----------------------------------------------------------

def chance(odds):
    """True that often. chance(0.25) is true about one time in four."""
    return random.random() < odds


def shuffled(things):
    """The same list in a random order."""
    out = list(things)
    for i in range(len(out) - 1, 0, -1):
        j = random.randint(0, i)
        out[i], out[j] = out[j], out[i]
    return out


def pick(things, n):
    """n different things out of a list."""
    return shuffled(things)[:n]


def clamp(value, low, high):
    """The number, kept between low and high."""
    return max(low, min(high, value))


def distance(a, b):
    """How far apart two actors are."""
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)


# the nearest of the eight ways, and it keeps the one it had when the two are close
def _facing(dx, dy, was):
    turn = math.degrees(math.atan2(dy, dx)) % 360
    if was in _WAYS:
        off = (turn - _WAYS.index(was) * 45 + 180) % 360 - 180
        if -30 < off < 30:
            return was
    return _WAYS[int(turn / 45 + 0.5) % 8]


# ---- music --------------------------------------------------------------------

def pitch(note):
    """The number of a note. pitch("C4") is 60, and each half step up is one more: "C#4" is 61, "Bb3" is 58."""
    if not isinstance(note, str):
        return note
    try:
        return _NOTES[note[0]] + note.count("#") - note.count("b") + 12 * (int(note.strip("ABCDEFG#b")) + 1)
    except (KeyError, IndexError, ValueError):
        raise ValueError("there is no note called %r. A note is a letter from A to G and a number, like C4, F#4 or Bb3." % note)


def tune(text):
    """Reads a line of music into a list of (beat, length, note), and says how many beats it lasts.

    notes, beats = tune("C4 D4*2 E4/2 - G4")

    Every note is one beat long. *2 makes it two beats and /2 half of one, and a - is
    a beat of nothing. For a drum write an x for every hit. A | does nothing, so you
    can put one between the bars.
    """
    out = []
    beat = 0
    for word in text.split():
        if word == "|":
            continue
        length = 1
        if "*" in word:
            word, times = word.split("*")
            length = float(times)
        elif "/" in word:
            word, parts = word.split("/")
            length = 1 / float(parts)
        if word != "-":
            out.append((beat, length, None if word == "x" else pitch(word)))
        beat += length
    return out, beat


class Song:
    """Music that plays beside the game. The game's music() makes one.

    beat   the beat it has got to, counted from 0
    speed  how many beats go by in a minute. Change it and it plays faster
    loud   0 can't be heard and 1 is as loud as it gets
    over   True once it has ended
    """

    def __init__(self, game, parts, speed, loud, again):
        self.beat = 0
        self.speed = speed
        self.loud = loud
        self.over = False
        self.again = again
        self._game = game
        self._parts = []
        self.length = 0
        for name, text in parts.items():
            notes, beats = tune(text)
            self._parts.append([name.split()[0], notes, 0])
            self.length = max(self.length, beats)

    def stop(self):
        """Ends it."""
        self.over = True

    def _step(self, dt):
        rate = self.speed / 60
        self.beat += dt * rate
        if self.again and self.beat >= self.length:
            self.beat -= self.length
            for part in self._parts:
                part[2] = 0
        for part in self._parts:
            name, notes, i = part
            while i < len(notes) and notes[i][0] < self.beat + _EARLY * rate:
                beat, length, note = notes[i]
                self._game.note(note, length / rate, name, self.loud, max(0, (beat - self.beat) / rate))
                i += 1
            part[2] = i
        self.over = self.over or self.beat >= self.length


class Voice:
    """An instrument that sounds for as long as you want. The game's voice() makes one.

    note   which note, like "Bb3" or 58. It slides when it changes, and 58.5 is fine too
    loud   0 is silent and 1 is as loud as it gets
    """
    note = 60
    loud = 0

    def __init__(self, instrument):
        self.instrument = instrument
        self._told = (60, 0)


# ---- things on the screen ----------------------------------------------------

class Actor:
    """A picture on the screen. Change its x, y and the rest whenever you like.

    apple = Actor("apple", 100, 200)
    apple.x += 5

    z       how high off the ground it is
    scale   1 is the size it was drawn
    angle   degrees, turning clockwise
    flip    True faces it the other way
    alpha   1 is solid and 0 can't be seen
    tint    a color to dye it, like "#ff8080"
    layer   "floor" is under everybody, "air" over everybody. "behind" is only seen
            through the game's windows. "screen" stays put when the view moves.
            Left alone, whoever is further down the screen is in front
    face    "south", "east" and so on, for somebody who should look one way
    lit     True draws a bright line round it
    hops    True makes it hop along when it moves, for something with no walk drawn
    rolls   True turns it as far as it moves, for a ball or a barrel
    bar     a number from 0 to 1 draws a small bar over it
    clicks  True shows it can be clicked. The game's click(x, y, thing) hears about it
    shines  how far its light goes, in a game with darkness. What's in the light can be seen
    solid   True means walls stop it. The player is solid
    speed   how far it goes in a second
    slide   how many seconds it takes to get up to speed when it drives
    stride  how far two of its steps take it, for somebody running with long ones
    still   True keeps him standing when he gets moved, for somebody in a boat or on a truck that drives
    holds   what somebody waves about: "flag-blue", "pom-red", "hand-blue", "balloon-gold"
            and so on. They wave it harder when something goes well
    joint   the spot it turns around: "left", "right", "top", "bottom" or "middle", or (4, 12) for
            the spot 4 to the right and 12 down from the top left corner of its picture. x and y
            are where that spot is
    swings  how many degrees it swings to each side, all the time, like a lamp on a rope
    hovers  how many pixels it floats up and down, all the time, like a balloon
    carrying  the list of what it lifted, from the bottom to the top
    playing  the move it's in the middle of, like "throw", or None
    """
    speed = 150
    slide = 0.3
    wide = 16
    solid = False
    rolls = False
    swings = 0
    hovers = 0

    def __init__(self, picture, x=0, y=0, **settings):
        self.picture = picture
        self.x = x
        self.y = y
        self.z = 0
        self.frame = 0
        self.angle = 0
        self.scale = 1
        self.flip = False
        self.alpha = 1
        self.tint = None
        self.layer = None
        self.face = None
        self.shadow = True
        self.lit = False
        self.bar = None
        self.bubble = None
        self.on = None
        self.hops = False
        self.clicks = False
        self.stride = None
        self.still = False
        self.holds = None
        self.shines = 0
        self.playing = None
        self.joint = None
        self.part_of = None
        self.drives = False
        self.carrying = []
        self.gone = False
        self.vx = 0
        self.vy = 0
        self._trip = None
        self._hush = None
        self._air = None
        self._was = x
        self._wait = None
        self._next = None
        self._film = None
        self._whole = None
        self._parts = []
        self._changes = {}
        self._chases = False
        self._swung = 0
        self._hovered = 0
        for name, value in settings.items():
            setattr(self, name, value)
        _check(picture)
        _check_light(self.shines)
        _game._add(self)

    def remove(self):
        """Takes it off the screen for good, and everything that's fixed to it. Nobody waits for it any more.

        After yield thing.glide(...) or something else that takes a while, thing.gone tells you if
        it was taken away before it got there.
        """
        if not self.gone:
            self.gone = True
            self.drop()
            # a game can have a stop() of its own
            Actor.stop(self)
            if self._wait:
                self._wait.leave()
            for part in list(self._parts):
                part[0].remove()
            _game._drop(self)

    def near(self, other, reach=40):
        """True when the two are closer than reach."""
        dx = self.x - other.x
        dy = self.y - other.y
        return dx * dx + dy * dy < reach * reach

    # ---- moving

    def move(self, dx, dy):
        """Moves it that far. Something solid slides along the walls."""
        if not self.solid:
            self.x += dx
            self.y += dy
            return
        blocked = _game._blocked
        half = self.wide / 2
        if not blocked(self.x + dx, self.y, half):
            self.x += dx
        if not blocked(self.x, self.y + dy, half):
            self.y += dy

    def drive(self, dx, dy):
        """Speeds up that way and faces it, like something on wheels. Call it every step, with (0, 0) to brake."""
        far = math.sqrt(dx * dx + dy * dy)
        if far > 1:
            dx /= far
            dy /= far
        if far > 0.2:
            self.face = _facing(dx, dy, self.face)
        dt = _game.dt
        most = self.speed / max(self.slide, dt) * dt
        ax = dx * self.speed - self.vx
        ay = dy * self.speed - self.vy
        more = math.sqrt(ax * ax + ay * ay)
        if more > most:
            ax *= most / more
            ay *= most / more
        self.vx += ax
        self.vy += ay
        x = self.x
        y = self.y
        self.move(self.vx * dt, self.vy * dt)
        if self.x == x:
            self.vx *= -0.3
        if self.y == y:
            self.vy *= -0.3

    def drive_to(self, x, y):
        """Drives toward a place and slows down for it. Call it every step. True once it's there."""
        dx = x - self.x
        dy = y - self.y
        far = math.sqrt(dx * dx + dy * dy)
        slow = max(far, 60)
        self.drive(dx / slow, dy / slow)
        return far < 12

    def bounce(self, other, reach):
        """Knocks two things apart when they drive into each other. Gives back how hard they hit, or 0."""
        dx = other.x - self.x
        dy = (other.y - self.y) * _LEAN
        far = math.sqrt(dx * dx + dy * dy)
        if far >= reach:
            return 0
        if far < 1:
            dx = far = 1
            dy = 0
        dx /= far
        dy /= far
        push = (reach - far) / 2
        self.move(-dx * push, -dy * push / _LEAN)
        other.move(dx * push, dy * push / _LEAN)
        hit = (self.vx - other.vx) * dx + (self.vy - other.vy) * dy
        if hit <= 0:
            return 0
        self.vx -= dx * hit * 0.8
        self.vy -= dy * hit * 0.8
        other.vx += dx * hit * 0.8
        other.vy += dy * hit * 0.8
        return hit

    def toward(self, x, y, step):
        """One step of the way to a place. True once it's there."""
        dx = x - self.x
        dy = y - self.y
        far = math.sqrt(dx * dx + dy * dy)
        if far <= step:
            self.x = x
            self.y = y
            return True
        self.x += dx / far * step
        self.y += dy / far * step
        return False

    def steer(self, speed=None, area=None):
        """Goes where the arrow keys say, or after the mouse, whichever he used last. Call it in every step.

        self.lamp.steer(420)
        self.basket.steer(360, (40, 262, 600, 262))

        speed is how far it gets in a second, and left alone it's the thing's own speed. area is where it
        can go: left, top, right and bottom, and left alone that's the whole screen. When top and bottom
        are the same it only goes left and right.
        """
        left, top, right, bottom = area or (_game.camera, 0, _game.camera + WIDTH, HEIGHT)
        across, down = _game.arrows
        across = 0 if left == right else across
        down = 0 if top == bottom else down
        step = (speed or self.speed) * _game.dt
        if across or down:
            self._chases = False
            self._halt()
            if across and down:
                step *= 0.7071
            self.x = clamp(self.x + across * step, left, right)
            self.y = clamp(self.y + down * step, top, bottom)
        elif _game.mouse_moved:
            self._chases = True
        if self._chases and _game.mouse:
            self._halt()
            self.toward(clamp(_game.mouse[0], left, right), clamp(_game.mouse[1], top, bottom), step)

    def glide(self, x, y, seconds):
        """Slides it to a place in this many seconds. Put yield in front to wait for it."""
        return self._set_off(_Glide(self, x, y, seconds))

    def go_to(self, x, y):
        """Walks it to a place, round the walls if it's solid. Put yield in front to wait for it."""
        way = _game._way(self.x, self.y, x, y, self.wide / 2) if self.solid else [(x, y)]
        return self._set_off(_Walk(self, way))

    def toss(self, x, y, seconds=0.35, high=40, z=0):
        """Throws it to a place, high into the air on the way. Put yield in front to wait for it."""
        return self._set_off(_Toss(self, x, y, z, seconds, high))

    def jump(self, high=70, seconds=0.7, early=0.15):
        """Jumps, unless it's in the air already. It can keep running up there, and z is how high it is right now.

        Somebody who presses the key a moment before he lands meant the next jump, so that one counts too.
        early is how many seconds too early he can be.
        """
        if not self._air and not self.z:
            self._air = [0, high, seconds]
        elif self._air and self._air[2] - self._air[0] <= early:
            self._next = [0, high, seconds]

    def fly_into(self, other, seconds=0.35, high=40):
        """Flies into another thing, which swells up for a moment, and then it's gone. Put yield in front to wait for it."""
        if self in _game._spots:
            _game.no_spot(self)
        return self._set_off(_Toss(self, other.x, other.y, other.z + 14, seconds, high, other))

    def race(self, x, seconds, other=None):
        """Runs there in about that many seconds. With somebody to race it's always close. Put yield in front to wait for it.

        It runs a little faster when it's behind them and a little slower when it's ahead, so somebody
        who is slow still has a chance, and somebody who is fast can't relax.
        """
        return self._set_off(_Race(self, x, seconds, other))

    def waits(self, seconds=12):
        """Somebody who can't wait forever: a bar over them runs down in that many seconds. Put yield in front to wait for it.

        served = yield who.waits(12)

        Say who.bar = None when they got what they want. Then served is True, and it's False when the bar was empty first.
        What they said goes away by itself.
        """
        self.bar = 1
        self._wait = _Wait(self, seconds)
        return self._wait

    def turn(self, angle, seconds=0.5):
        """Turns it round its joint until it's at this angle. Put yield in front to wait for it."""
        return self._change("angle", angle, self._swung, seconds)

    def grow(self, scale, seconds=0.5):
        """Makes it bigger or smaller, and 1 is the size it was drawn. Put yield in front to wait for it."""
        return self._change("scale", scale, 0, seconds)

    def stop(self):
        """Ends whatever it's in the middle of, like a trip, a move or a turn."""
        self._halt()
        self._cut()
        for change in self._changes.values():
            change.over = True
        self._changes = {}

    # only the trip. a move goes on while he's walked about
    def _halt(self):
        if self._trip:
            self._trip.over = True
            self._trip = None

    def _set_off(self, trip):
        self._halt()
        self._trip = trip
        return trip

    def _change(self, name, to, more, seconds):
        if name in self._changes:
            self._changes[name].over = True
        change = self._changes[name] = _Change(self, name, to + more - getattr(self, name), seconds)
        return change

    # ---- what it does

    def play(self, move, seconds=None, again=False, stay=False, at=None, do=None):
        """Does one of the things that MOVES in paint.txt says about it. Put yield in front to wait until it's over.

        self.girl.play("shoot")                          once, and then she stands there again
        self.girl.play("dribble", again=True)            again and again, until stop() or another move
        self.chest.play("open", stay=True)               once, and then it stays open
        self.girl.play("shoot", at=5, do=self.let_go)    runs let_go when the fifth picture comes

        Without at, do runs when the move is over, and let_go can have yields in it. seconds is how
        long it takes, and left alone it shows 12 pictures a second. Saying the same move again while
        it's still going changes nothing, so you can do that in every step. playing is the name of the
        move, or None when there is none.

        She can walk or glide somewhere in the middle of it. Until somebody has painted the move, she
        hops and has its name over her head.
        """
        film = self._film
        if film and film.move == move and film.again == again and film.picture == self.picture:
            return film
        many = _pictures_of(self.picture, move)
        self._cut()
        self._film = _Film(self, move, many, seconds or many / _FILM, again, stay, at, do)
        self.playing = move
        return self._film

    # the end of a move
    def _cut(self):
        if self._film:
            self._film.over = True
            self._film = None
            self.playing = None
            self.frame = 0

    # ---- made of more than one part

    def attach(self, thing, x=0, y=0, behind=False):
        """Fixes a thing to this one, so it goes where this one goes, and turns, grows and flips with it.

        self.arm = Actor("arm", joint="left")
        self.robot.attach(self.arm, 10, -40)
        self.arm.turn(-60)

        x and y are where the joint of the thing goes, counted from where this one stands, so this
        is 10 to the right and 40 up. behind=True puts it behind this one. Something can be fixed to
        a part as well, like a hand to an arm. drop(thing) lets it go.
        """
        one = self
        while one:
            if one is thing:
                raise ValueError("a thing can't be fixed to itself")
            one = one._whole
        if thing._whole:
            thing._whole._let_go(thing)
        thing.stop()
        # both of them turn round a spot, because nobody but the engine knows how tall they are
        self.joint = self.joint or "bottom"
        thing.joint = thing.joint or "bottom"
        thing.z = 0
        thing.part_of = -self._id if behind else self._id
        thing._whole = self
        self._parts.append((thing, x, y))
        if self not in _game._bodies:
            _game._bodies.append(self)
        self._settle()

    def _let_go(self, thing):
        ground = self
        angle, scale, side = thing.angle, thing.scale, 1
        while ground:
            angle = ground.angle + (-angle if ground.flip else angle)
            scale *= ground.scale
            side = -side if ground.flip else side
            low = ground.y
            ground = ground._whole
        thing.angle, thing.scale = angle, scale
        if side < 0:
            thing.flip = not thing.flip
        # it's as high as it was, and it stands where the whole thing stands
        thing.z = low - thing.y
        thing.y = low
        thing._whole = thing.part_of = None
        self._parts = [p for p in self._parts if p[0] is not thing]

    # puts everything that is fixed to it where it belongs. angle, scale and side are what it got from the one it's fixed to itself
    def _settle(self, angle=0, scale=1, side=1):
        angle += side * self.angle
        scale *= self.scale
        if self.flip:
            side = -side
        c = math.cos(math.radians(angle))
        s = math.sin(math.radians(angle))
        for part, x, y in self._parts:
            x *= scale * side
            y *= scale
            part.x = self.x + x * c - y * s
            part.y = self.y - self.z + x * s + y * c
            if part._parts:
                part._settle(angle, scale, side)

    # ---- carrying

    def lift(self, thing):
        """Puts a thing on its head, on top of whatever is there already. If it was a spot, it isn't one up there."""
        if thing in _game._spots:
            _game.no_spot(thing)
        thing.stop()
        thing.on = self._id
        self.carrying.append(thing)

    def drop(self, thing=None):
        """Lets go of one thing, or of everything on its head, and gives back what it let go of."""
        if thing and thing._whole is self:
            self._let_go(thing)
            return [thing]
        gone = [thing] if thing else list(self.carrying)
        for one in gone:
            one.z = self.z + 60 + 16 * self.carrying.index(one)
            one.on = None
            one.x = self.x
            one.y = self.y
        for one in gone:
            self.carrying.remove(one)
        return gone

    # ---- showing off. none of these change where it is

    def hop(self, high=16, seconds=0.3):
        """A little jump."""
        _game._fx("hop", self._id, high, seconds)

    def pop(self, size=1.25):
        """Swells up for a moment."""
        _game._fx("pop", self._id, size)

    def wiggle(self):
        """Shakes side to side, for a no."""
        _game._fx("wiggle", self._id)

    def flash(self, color="#ffffff"):
        """Lights up for a moment."""
        _game._fx("flash", self._id, color)

    def thump(self, much=3):
        """Something heavy just came down: dust on both sides, a small shake and the sound of it."""
        for side in (-14, 14):
            _game._fx("burst", "dust", 6, self.x + side, self.y)
        _game._fx("shake", much, 0.2)
        _game._fx("sound", "drop", round(self.x))

    def sound(self, name):
        """Plays a sound right where it is, so you hear it on that side: self.ball.sound("kick")."""
        _game.sound(name, self)

    def say(self, text, seconds=2, picture=None, count=1, big=False):
        """A speech bubble over it. seconds=None leaves it up until hush(). big=True is for words he has to read."""
        _check(picture)
        self.bubble = (text, picture, count, big)
        self._hush = None if seconds is None else _game.time + seconds

    def hush(self):
        """Takes its speech bubble down."""
        self.bubble = None
        self._hush = None

    # what it is made of when it isn't a picture
    # False for something that's drawn from a list, because a list can change while the thing stays the same
    _steady = True

    def _drawn(self):
        return None

    def _step(self, dt):
        if self._trip:
            self._trip.step(dt)
            if self._trip and self._trip.over:
                self._trip = None
        if self._wait:
            self._wait.step(dt)
        if self.rolls:
            # a picture is about 28 pixels wide, so that's how far one turn takes it
            self.angle += (self.x - self._was) * 4
            self._was = self.x
        if self._film:
            self._film.step(dt)
        if self._changes:
            for name, change in list(self._changes.items()):
                change.step(dt)
                if change.over and self._changes.get(name) is change:
                    del self._changes[name]
        if self.swings or self._swung:
            now = self.swings * math.sin(_game.time * 2.6 + self._id)
            self.angle += now - self._swung
            self._swung = now
        if self._air:
            self._air[0] += dt
            gone, high, seconds = self._air
            k = min(1, gone / seconds)
            self.z = high * 4 * k * (1 - k)
            if k == 1:
                self._air = self._next
                self._next = None
        elif self.hovers or self._hovered:
            now = self.hovers * (0.5 + 0.5 * math.sin(_game.time * 2.8 + self._id))
            self.z += now - self._hovered
            self._hovered = now
        if self._hush is not None and _game.time >= self._hush:
            self.hush()


THOR_TALL = 67                                      # how high his ears are over the floor


class Words(Actor):
    """Words on the screen. Change .text to change what they say.

    size is 1, 2 or 3 and color is like "#ffffff". With align="left" they start
    at x instead of having their middle there. plate=True puts them on a small dark
    plate, for words over something busy. With size 2 and a plate, "[space]" in the
    text is drawn as that key.
    """
    align = "center"
    plate = False

    def __init__(self, text, x=0, y=0, size=1, color="#ffffff", **settings):
        self.text = text
        self.size = size
        self.color = color
        settings.setdefault("shadow", False)
        Actor.__init__(self, None, x, y, **settings)

    def _drawn(self):
        return ["words", self.text, self.size, self.color, self.align] + ([True] if self.plate else [])


class Button(Actor):
    """A sign he can click. The game's click(x, y, thing) hears about it.

    key is a key that does the same thing, and it is shown on the sign.
    """

    def __init__(self, text, x=0, y=0, key=None, **settings):
        self.text = text
        self.key = _check_key(key)
        settings.setdefault("shadow", False)
        settings.setdefault("clicks", True)
        Actor.__init__(self, None, x, y, **settings)

    def _drawn(self):
        return ["button", self.text, self.key]


class Key(Actor):
    """A key of the keyboard, to show which one to press: "left", "space" or a letter."""

    def __init__(self, key, x=0, y=0, **settings):
        self.key = _check_key(key)
        settings.setdefault("shadow", False)
        Actor.__init__(self, None, x, y, **settings)

    def _drawn(self):
        return ["key", self.key]


class KeyPlate(Words):
    """A key he can read from the last row, and in a word or two what it does, like "^ Jump".

    self.tip = KeyPlate("up", "Jump", self.thor)

    It hangs right over his head, or over a thing, and goes where that goes. side="under", "left" or "right" hangs
    it somewhere else. x and y move it a little from there, so KeyPlate("space", "Catch", self.ball, 0, -10) hangs
    10 higher. The engine keeps it in the picture, off his face, off what people say and away from the pointer.
    Without somebody, x and y are its place on the screen.

    A key that comes soon is pale. When it's time it gets a frame of light and jumps once:

    self.tip.show("down", "Duck", now=False)
    self.tip.show("down", "Duck")

    You can call show() in every step, and show() with nothing takes the key away. "space" says Click for somebody
    who plays with the mouse, when a click does the same in this game.
    """
    HIGH = 34                                       # so far down it has to be, or the top of it is cut off

    def __init__(self, key=None, word="", who=None, x=0, y=0, now=True, side=None, **settings):
        self.who = who
        self.aside = x, y
        self.now = now
        self.side = side
        settings.setdefault("layer", "screen" if who and who.layer == "screen" else "air")
        Words.__init__(self, "", x, y, size=2, plate=True, **settings)
        self.show(key, word, now)
        _game._bodies.append(self)
        self._settle()

    def show(self, key=None, word="", now=True):
        text = ("[%s] %s" % (_check_key(key), word)).strip() if key else ""
        if now and not self.now and text == self.text:
            self.scale = 1.3
        self.text = text
        self.now = now
        self.alpha = 0 if not key else 1 if now else 0.9

    def _step(self, dt):
        Actor._step(self, dt)
        if self.scale > 1:
            self.scale = 1 if self.scale < 1.02 else self.scale + (1 - self.scale) * min(1, dt * 6)

    # what it says to somebody with the mouse in his hand
    def _says(self):
        text, by = self.text, _game.arrows_by
        if "[space]" in text and _game._clicks_too():
            text = "[click]".join(text.split("[space]"))
        key = text[1:].split("]")[0]
        if by and _game._mousy and key in _ARROWS:
            by = by if isinstance(by, str) else by.get(key)
            if by:
                text = (by if "[" in by else "[%s] [%s]" % (by, key)) + text[len(key) + 2:]
        return text

    def _drawn(self):
        who, (right, low), text = self.who, self.aside, self._says()
        return ["tip", text, bool(self.now), who._id if who else None, round(right, 1), round(low, 1), self.side]

    # where it is, more or less. the engine knows how big every picture is and everything else that's in the way, so it
    # has the last word. this runs after everybody has moved
    def _settle(self, *more):
        who = self.who
        if not who or not self.text:
            return
        if who.gone:
            self.alpha = 0
            return
        key, _, word = self.text[1:].partition("] ")
        half = (18 if len(key.strip("]")) == 1 or key in ("up", "down", "left", "right") else 27) + len(word) * 4.3
        if key in _ARROWS and self._says() != self.text:
            half += 24
        name = who.picture or ""
        tall = THOR_TALL if name.startswith("thor") else 70
        for size in _sheets.values():
            if name in size[2]:
                tall = size[1]
        head = who.y - who.z - tall * who.scale
        left = 0 if who.layer == "screen" else _game.camera
        right, low = self.aside
        x, y = who.x + right, head - 6 + low
        if self.side == "under":
            y = who.y - who.z + 29 + low
        elif self.side:
            x = who.x + (half + 24) * (-1 if self.side == "left" else 1) + right
            y = head + 40 + low
        elif abs(right) >= half + 14:
            # next to him, and on his other side when there's no room on this one
            if not left + half <= x <= left + WIDTH - half:
                x = who.x - right
        else:
            if head < y < head + 56 and (name in _people or name.startswith("thor")):
                y = head - 6
            if y < self.HIGH:
                x = who.x + (half + 24 if who.x - left < WIDTH / 2 else -half - 24)
                y = head + 40
        if left <= who.x <= left + WIDTH:
            x = clamp(x, left + half + 4, left + WIDTH - half - 4)
        self.x, self.y = x, clamp(y, self.HIGH, HEIGHT - 4)


class Board(Actor):
    """A sheet of paper with rows on it, for who came first or what's on the menu.

    Board([["1st", "You", "12.4"], ["2nd", "Sam", "12.9"]], 320, 150, title="100 meters", lit=0)

    Each row is a list of words, one for each column. lit is the row to light up,
    counted from 0. x and y are its middle.
    """

    def __init__(self, rows, x=320, y=150, title=None, lit=None, **settings):
        self.rows = rows
        self.title = title
        self.lit_row = lit
        settings.setdefault("shadow", False)
        settings.setdefault("layer", "screen")
        Actor.__init__(self, None, x, y, **settings)

    _steady = False

    def _drawn(self):
        return ["board", self.title, self.rows, self.lit_row]


class Box(Actor):
    """A flat block of one color, for a board, a bar or a square on a map.

    x and y are the middle of its bottom edge. line is the color of the line round it,
    and with color=None there is only the line.
    """
    line = None

    def __init__(self, x, y, wide, tall, color, **settings):
        self.wide = wide
        self.tall = tall
        self.color = color
        settings.setdefault("shadow", False)
        Actor.__init__(self, None, x, y, **settings)

    def _drawn(self):
        return ["box", self.wide, self.tall, self.color, self.line]


class Line(Actor):
    """A line through a list of points, for something he draws, a route or a graph.

    def start(self):
        self.pen = Line([], "#2b3049", 3)

    def update(self, dt):
        if self.mouse_down:
            self.pen.add(*self.mouse)
        else:
            self.pen.up()

    points is the list of (x, y) it goes through, and a None in it is where the pen was up. wide is
    how thick it is. x and y are 0, and changing them moves all of it. It's over everybody, and
    layer="floor" puts it under them. layer=None puts it among them, where y says who it's in front of. That
    moves all of it down too, so give it the same number as z: Line(points, y=250, z=250, layer=None).
    """

    def __init__(self, points, color="#ffffff", wide=3, **settings):
        self.points = list(points)
        self.color = color
        self.wide = wide
        self._told = []
        self._look = None
        settings.setdefault("shadow", False)
        settings.setdefault("layer", "air")
        Actor.__init__(self, None, **settings)

    def add(self, x, y):
        """The line goes on to here."""
        last = self.points[-1] if self.points else None
        if not last or abs(x - last[0]) + abs(y - last[1]) > 2:
            self.points.append((x, y))

    def up(self):
        """Lifts the pen, so what comes next is a line of its own."""
        if self.points and self.points[-1]:
            self.points.append(None)

    # a long drawing is too much to send 60 times a second, so while it only gets longer this is just the new end of it
    _steady = False

    def _drawn(self):
        points, told, look = self.points, self._told, (self.color, self.wide)
        same = look == self._look
        if same and len(points) == len(told) and points == told:
            return self._made
        longer = same and len(points) > len(told) > 0 and points[len(told) - 1] is told[-1]
        new = [list(p) if isinstance(p, list) else p for p in (points[len(told) - 1:] if longer else points)]
        if not longer:
            self._told = told = []
        told.extend(new[1:] if longer else new)
        self._look = look
        return ["line", new, self.color, self.wide] + ([True] if longer else [])


class Code(Actor):
    """Python on the screen, in colors. x and y are its top left corner.

    Put « and » round a part of it to make that part stand out, or ‹ and › to only
    show that it can be changed.
    """

    def __init__(self, text, x=0, y=0, **settings):
        self.text = text
        settings.setdefault("shadow", False)
        Actor.__init__(self, None, x, y, **settings)

    def _drawn(self):
        return ["code", self.text]


# ---- the people who watch

# what they wear, and the color of their flags
_SHIRTS = {
    "panthers": ("#2f6d66 #3c3742 #d9cda8 #62606b #3b8f86", "#2f9a8c"),
    "mixed": ("#2f6d66 #c65a34 #d8b13c #4a6ea8 #8a5aa0 #d9cda8 #62606b #3c3742 #7d9a45", "#2f9a8c"),
    "teal": ("#2f8f86 #256f68 #4bb0a5", "#d9cda8"),
    "black": ("#3c3742 #4a4552 #322e38", "#2f9a8c"),
    "white": ("#e6d8ba #f4ead2 #d8caa6", "#2f9a8c"),
    "neon": ("#d8f53c #ff8a1c #ff5fa2 #4fe0d0", "#d8f53c"),
    "pink": ("#f28ab2 #f9b3cd #dd6496", "#f9b3cd"),
    "purple": ("#7a4ab0 #9a6ad0 #5d3a8c", "#d8b13c"),
    "red": ("#b8402f #d06048 #8c2f28", "#f4ead2"),
}
# for each kind: how many rows, how much higher the next one stands, where the first one is, and how far they go
_KINDS = {"stand": (3, 17, 130, 600), "far": (6, 10, 118, 600), "hall": (1, 26, 400, 690)}


class Crowd(Actor):
    """Everybody who watches, as one actor. crowd() makes one.

    Change .colors for another night and .full when more of them come in, and it's
    the same people in new clothes. say() works too: somebody at the top says it.
    """

    def __init__(self, kind, x, y, wide, rows, colors, **settings):
        if kind not in _KINDS:
            raise NameError("there is no crowd called %r. There is: %s." % (kind, ", ".join(sorted(_KINDS))))
        usual, up, foot, across = _KINDS[kind]
        self.kind = kind
        self.wide = wide or across
        self.rows = rows or usual
        self.colors = colors
        self.full = 0.95
        self.step = up
        self.mix = self.rows
        self._worn = None
        settings.setdefault("shadow", False)
        if kind == "hall":
            settings.setdefault("layer", "screen")
        Actor.__init__(self, None, x, foot if y is None else y, **settings)

    def wave(self, seconds=1.6):
        """A wave goes through the rows, from the left to the right."""
        _game._fx("ola", self._id, seconds)

    def _drawn(self):
        if self.colors != self._worn:
            self._worn = colors = self.colors
            flags = "#2f9a8c"
            if isinstance(colors, str):
                colors, flags = _SHIRTS.get(colors, (colors, flags))
                colors = colors.split()
            for color in colors:
                if len(color) != 7 or color[0] != "#":
                    raise NameError("a crowd can't wear %r. It can wear: %s. Your own colors look like \"#ff8a1c #d8f53c\"." % (color, ", ".join(sorted(_SHIRTS))))
            self._dyed = [list(colors), flags]
        return ["crowd", self.kind, self.wide, self.rows, self.step] + self._dyed + [self.full, self.mix]


def crowd(kind="stand", rows=None, colors="panthers", x=320, y=None, wide=None, **settings):
    """Puts people there who watch, each of them a little different, and gives them back as one actor.

    self.fans = crowd("stand", rows=3, colors="neon", x=320, y=130, wide=600)

    kind    "stand" is people standing in rows, "far" is tiny ones for a big stadium, and
            "hall" is big ones from behind along the bottom of the screen, like at a concert
    colors  what they wear: "panthers", "teal", "black", "white", "neon", "pink", "purple",
            "red" or "mixed". Or your own, like "#ff8a1c #d8f53c"
    x, y    the middle of the first row, where its feet are. The other rows stand behind it
    wide    how far the rows go
    full    1 takes every place, and 0.5 leaves about half of them empty
    step    how much higher each row stands than the one in front of it
    mix     another number, like mix=2, puts other people there

    They clap and wave now and then, and they jump when self.good() goes off. With
    self.cheer(self.fans, 2) they all cheer for two seconds, and self.fans.wave()
    sends a wave through the rows.
    """
    return Crowd(kind, x, y, wide, rows, colors, **settings)


class Ball(Actor):
    """A ball that flies, turns and bounces by itself.

    ball = Ball("ball", 100, 262, lands=self.landed)
    ball.send(500, 262, 1.5)               it comes down there a second and a half from now
    seconds, x, y = ball.comes_down(70)    when and where it will be 70 high on its way down

    gravity   how fast it falls
    springy   how much of its speed is left after it hit the ground, from 0 to 1
    curl      how hard the wind or its own spin pulls it to the right while it flies
    spin      how fast it turns
    lands     your function that hears about it every time it touches the ground: lands(ball)
    view      your function that says where a spot of the field is on the screen, for a field
              you look into: view(x, y) gives back the x, the y and the scale over there.
              Then px, py and pz are where the ball is on the field
    """
    gravity = 520
    springy = 0.55
    curl = 0
    spin = 1.6
    lands = None
    view = None

    def __init__(self, picture, x=0, y=0, z=0, **settings):
        Actor.__init__(self, picture, **settings)
        self._size = self.scale
        self.put(x, y, z)

    def put(self, x, y, z=0):
        """Holds it there until somebody sends it off."""
        self.stop()
        self._move(x, y, z)

    def send(self, x, y, seconds, z=0):
        """Throws it so that it's at this spot, this high, after so many seconds."""
        self.stop()
        self._here()
        self.flies = True
        self.vx = (x - self.px) / seconds - self.curl * seconds / 2
        self.vy = (y - self.py) / seconds
        self.vz = (z - self.pz) / seconds + self.gravity * seconds / 2

    def later(self, seconds):
        """Where it will be in so many seconds when nobody touches it: x, y and how high."""
        self._here()
        return (self.px + self.vx * seconds + self.curl * seconds * seconds / 2, self.py + self.vy * seconds,
                self.pz + self.vz * seconds - self.gravity * seconds * seconds / 2)

    def high_at(self, x=None, y=None):
        """How high it is when it gets to this x, or to this y."""
        self._here()
        far, speed, curl = (x - self.px, self.vx, self.curl) if y is None else (y - self.py, self.vy, 0)
        seconds = 0
        # the pull changes how fast it gets there, so every go is a little closer
        for _ in range(5 if speed else 0):
            seconds = far / (speed + curl * seconds / 2)
        return self.later(seconds)[2]

    def comes_down(self, z=0):
        """In how many seconds it's that high on its way down, and the x and y of the spot. At its top if it never gets that high."""
        self._here()
        more = self.vz * self.vz + 2 * self.gravity * (self.pz - z)
        seconds = max(0, (self.vz + math.sqrt(max(0, more))) / self.gravity)
        x, y, z = self.later(seconds)
        return seconds, x, y

    # stop() ends the flight, and so does catching it or giving it another trip
    def _halt(self):
        Actor._halt(self)
        self.flies = False
        self.vx = self.vy = self.vz = 0

    # somebody can move it like any other actor, and only a view has a field of its own
    def _here(self):
        if not self.view:
            self.px, self.py, self.pz = self.x, self.y, self.z

    def _move(self, x, y, z):
        self.px, self.py, self.pz = x, y, z
        if self.view:
            x, y, scale = self.view(x, y)
            z *= scale
            self.scale = self._size * scale
        self.x, self.y, self.z = x, y, z

    def _step(self, dt):
        Actor._step(self, dt)
        if not self.flies and not self.vx and not self.vy:
            return
        self.angle += self.vx * (self.spin if self.flies else 4) * dt
        x, y, z = self.later(dt)
        if not self.flies:
            # it rolls on for a moment
            self._move(self.px + self.vx * dt, self.py + self.vy * dt, 0)
            slower = 1 - 3 * dt if abs(self.vx) + abs(self.vy) > 8 else 0
            self.vx *= slower
            self.vy *= slower
            return
        self.vx += self.curl * dt
        self.vz -= self.gravity * dt
        if z > 0 or self.vz > 0:
            self._move(x, y, z)
            return
        self._move(x, y, 0)
        self.vx *= 0.8
        self.vy *= 0.8
        self.vz *= -self.springy
        if self.vz < 30:
            self.flies = False
            self.vz = 0
        if self.lands:
            self.lands(self)


class _Glide:
    def __init__(self, actor, x, y, seconds):
        self.actor = actor
        self.a = (actor.x, actor.y)
        self.b = (x, y)
        self.total = max(seconds, STEP)
        self.gone = 0
        self.over = False

    def step(self, dt):
        self.gone += dt
        k = min(1, self.gone / self.total)
        k = k * k * (3 - 2 * k)
        self.actor.x = self.a[0] + (self.b[0] - self.a[0]) * k
        self.actor.y = self.a[1] + (self.b[1] - self.a[1]) * k
        self.over = self.gone >= self.total


class _Change:
    """Takes one number of an actor somewhere, slow at the beginning and at the end. Something else can change it at the same time."""

    def __init__(self, actor, name, far, seconds):
        self.actor = actor
        self.name = name
        self.far = far
        self.total = max(seconds, STEP)
        self.gone = 0
        self.went = 0
        self.over = False

    def step(self, dt):
        self.gone += dt
        k = min(1, self.gone / self.total)
        went = self.far * k * k * (3 - 2 * k)
        now = getattr(self.actor, self.name) + went - self.went
        self.went = went
        self.over = self.gone >= self.total
        # so 90 is 90 at the end and not 89.99999
        setattr(self.actor, self.name, round(now, 4) if self.over else now)


class _Film:
    """A move somebody is in the middle of, one picture after the other."""

    def __init__(self, actor, move, many, seconds, again, stay, at, do):
        self.actor = actor
        self.move = move
        self.picture = actor.picture
        self.many = many
        self.total = max(seconds, STEP)
        self.again = again
        self.stay = stay
        # without a picture of its own, do comes after the last one
        self.at = many if at is None else clamp(at, 1, many) - 1
        self.do = do
        self.due = True
        self.gone = 0
        self.over = False

    def step(self, dt):
        actor = self.actor
        if actor.picture != self.picture:
            actor._cut()
        if self.over:
            return
        self.gone += dt
        n = self.gone / self.total * self.many
        does = self.due and n >= self.at
        if does:
            self.due = False
        if n >= self.many:
            if self.again:
                self.gone -= self.total
                self.due = True
                n = 0
            else:
                self.over = True
                n = self.many - 1
        actor.frame = int(n)
        if self.over and not self.stay:
            actor._cut()
        if does and self.do:
            _let_run(self.do())


class _Toss:
    def __init__(self, actor, x, y, z, seconds, high, into=None):
        self.actor = actor
        self.into = into
        self.a = (actor.x, actor.y, actor.z)
        self.b = (x, y, z)
        self.total = max(seconds, STEP)
        self.high = high
        self.gone = 0
        self.over = False

    def step(self, dt):
        self.gone += dt
        k = min(1, self.gone / self.total)
        a = self.a
        b = self.b
        self.actor.x = a[0] + (b[0] - a[0]) * k
        self.actor.y = a[1] + (b[1] - a[1]) * k
        self.actor.z = a[2] + (b[2] - a[2]) * k + self.high * 4 * k * (1 - k)
        self.over = self.gone >= self.total
        if self.over and self.into:
            self.into.pop()
            self.actor.remove()


class _Race:
    def __init__(self, actor, x, seconds, other):
        self.actor = actor
        self.x = x
        self.speed = abs(x - actor.x) / max(seconds, STEP)
        self.other = other
        self.gone = 0
        self.over = False

    def step(self, dt):
        self.gone += dt
        actor = self.actor
        # nobody is at full speed right away
        speed = self.speed * min(1, 0.3 + self.gone)
        if self.other:
            ahead = self.other.x - actor.x if self.x > actor.x else actor.x - self.other.x
            speed *= clamp(1 + ahead / 400, 0.8, 1.25)
        self.over = actor.toward(self.x, actor.y, speed * dt)


class _Wait:
    def __init__(self, actor, seconds):
        self.actor = actor
        self.seconds = seconds
        self.over = False
        self.thing = False

    def step(self, dt):
        actor = self.actor
        self.thing = actor.bar is None
        if not self.thing:
            actor.bar -= dt / self.seconds
        if self.thing or actor.bar <= 0:
            actor.bar = actor._wait = None
            actor.hush()
            self.over = True

    def leave(self):
        self.thing = self.actor.bar is None
        self.actor._wait = None
        self.over = True


class _Walk:
    def __init__(self, actor, points):
        self.actor = actor
        self.points = points
        self.over = not points

    def step(self, dt):
        left = self.actor.speed * dt
        while self.points and left > 0:
            x, y = self.points[0]
            far = math.sqrt((x - self.actor.x) ** 2 + (y - self.actor.y) ** 2)
            if self.actor.toward(x, y, left):
                self.points.pop(0)
            left -= far
        self.over = not self.points


# ---- the game ----------------------------------------------------------------

class Game:
    """Your game. Make a class like the one at the top of this file and fill in what you need.

    title          its name on the start sign
    how            one sentence about how you play it
    controls       which keys do what, like [("arrows", "run"), ("space", "jump"), ("mouse", "he runs to it, click to jump")]
    arrows_by      "mouse" when he goes where the mouse is, or "click" when he goes where somebody clicks. Then an arrow
                   on a KeyPlate says so to whoever plays with the mouse. {"up": "[mouse] Far [up]"} says it in your own words
    scene          the place it's in: "market", "arena", "clubhouse", "deck", "world", or a painting
                   of your own in the art folder, by the name of its file. It's evening in "market-2",
                   "market-3" and "market-4", in "arena-2", "arena-3" and "arena-4", and in "deck-dusk"
                   and "deck-night". "stage" is the place you describe under GAME in paint.txt, and it's
                   a gray room until it's painted

    darkness       how dark the place is. 0 is day and 1 is black, and darkness = 0.9 is a night
                   where people only see what has a light on it. A light is any Actor that shines
    sounds_like    what you hear around your game when it isn't out on the island: "gym", "stadium", "hall",
                   "kids", "pool" or "fair", where people get louder by themselves when it goes well, or a
                   place like "class", "field", "garden", "room" or "sea"

    title, how, controls, scene, clock, lives, goals, first_star, school, darkness and sounds_like can be different every
    year. Write a dict with a row for each level, like clock = {1: 40, 3: 30}. A year with no row has the same
    as the one before it.

    start(self)              runs once, before anything else
    play(self)               the story of the game, with yields in it (see run)
    update(self, dt)         runs 60 times a second. dt is how many seconds went by
    press(self, key)         a key went down: "space", "left", "right", "up", "down", or a letter
    click(self, x, y, thing) a click or a tap. thing is what he clicked if it has clicks=True, or None
    time_up(self)            the clock ran out. Left alone, the game finishes

    self.level     1 the first year somebody plays it, 2 the next
    self.name      the name the player picked, like "Photo by " + self.name
    self.score     the points so far
    self.clock     seconds left, or None for no clock
    self.lives     hearts left, or None for no hearts. The game is over when there are none left
    self.goals     the points for one, two and three stars, or three things to do, one for
                   each star. Then earn(1) gives him the first. None is a game without stars
    self.first_star  what the first star costs after one, two and three lost rounds, like (24, 20, 18).
                   Without it that's 80 percent of the points, and then 60. When goals are things to do, it's the easier
                   thing to do instead, like ("Pull 5 flags", "Pull 4 flags"), and the start sign and the card say it
    self.sides     the names of the two teams, his first, for a game against somebody
    self.colors    the color of each team at the top, his first, like ("#5b9be0", "#d9594a")
    self.theirs    the other team's points
    self.me        the actor he moves. None takes the controls away from him
    self.bounds    how far a player can walk, as (left, top, right, bottom). In a place that comes
                   with the game it's the floor
    self.walls     what he can't walk through, each (x, y, wide, tall)
    self.windows   holes in the wall, each (x, y, wide, tall), like a screen or a window.
                   An actor with layer="behind" is only seen through them
    self.painted   what the painting of your own place has in it and where, each (name, x, y, wide, tall),
                   like ("counter", 60, 200, 520, 30). The gray room shows it until there's a painting
    self.darkness  how dark it is right now. Change it whenever you like, for a sunrise or a flash
    self.camera    how far the view has moved to the right, for a game longer than the screen
    self.backs     pictures that repeat behind a game like that, each (picture, y, how much).
                   How much is 1 for the ground, and less for what's further away. Every other
                   one is turned over so they fit together, unless True comes after that
    self.time      seconds since the game began
    self.dt        how long one step is, a sixtieth of a second
    self.arrows    (across, down) from the arrow keys, each from -1 to 1
    self.mouse     (x, y) of the pointer, or None when it isn't on the game, so ask if self.mouse: first
    self.mouse_down  True while he holds the mouse button down
    self.mouse_moved  True in the steps in which he moves it, so you know if he uses the mouse or the keys
    self.stars     how many stars the finished game got, 0 to 3
    self.records   his best at everything best() was told about, by name
    self.lost_rounds  how many rounds he already lost here this year, so the next one can be easier on him
    self.instruments  the instruments and drums it plays, like "trumpet tuba snare", so
                   they are ready when it starts. Only for islands where you play the music yourself

    These make the place feel alive and say what the game is about. None of them has to be there.

    demo(self)     plays the game by itself behind the start sign, so people see how it works
    moves          what moves by itself, all the time. self.moves = [] takes it all away, for a game that goes
                   inside in the middle of it. Each one is a name, or a name with where it goes:
                     "leaves"  "petals"  "clouds"  "birds"       anywhere
                     ("cat", x, y)  ("dog", x, y)                sits there. y is where it touches the ground
                     ("pigeons", x, y, 3)  ("sparrows", x, y, 2) peck about, and fly off when Thor is near
                     ("butterfly", x, y)  ("steam", x, y)  ("lantern", x, y)  ("flag-red", x, y)
                     "paper-balls"                               people at the back throw them at each other
                     ("dust", x, y, wide, tall)                  specks in the light from a window
                     ("sway", x, y, wide, tall)                  a tree or a flower in the painting
                     ("hang", x, y, wide, tall)                  a curtain or paper flags in the painting
                     ("flow", x, y, wide, tall)                  a waterfall in the painting
                     ("glitter", x, y, wide, tall)               the sun on the water in the painting
                   An empty list keeps everything still. Left alone, the known places have their own
    says           what people at the back say to each other, like ["¡Hola!", "¿Qué tal?"]
    school         one sentence for the end about the class or the club in school
    called         what it's called when it asks if he wants to leave, like "the concert". Left alone,
                   it's the title, if that starts with "The"
    sign           where the start sign hangs: "right", "left" or "middle"
    own_start      True when the game says go by itself, like "On your marks", so nobody counts 3, 2, 1 first
    """
    name = "Thor"
    title = "A game"
    how = ""
    controls = []
    arrows_by = None
    bare_words = False                              # True: the small words that drift up have no dark plate
    scene = None
    clock = None
    lives = None
    sides = None
    colors = None
    theirs = 0
    goals = (100, 200, 300)
    first_star = None
    walls = ()
    windows = ()
    painted = ()
    backs = ()
    camera = 0
    darkness = 0
    instruments = ""
    sounds_like = None
    bounds = (0, 0, WIDTH, HEIGHT)
    moves = None
    says = ()
    school = None
    called = None
    sign = None
    own_start = False

    def __init__(self, level=1, **settings):
        for name in _TAKEN:
            if callable(getattr(type(self), name, None)):
                raise TypeError("Your game has a function called %s, but every game already uses that name. Call yours something else." % name)
        self.level = level
        for name in _BY_LEVEL:
            rows = getattr(self, name)
            if isinstance(rows, dict):
                setattr(self, name, rows[max([y for y in rows if y <= level] or [min(rows)])])
        self.settings = settings
        for name, value in settings.items():
            setattr(self, name, value)
        self.score = 0
        self.streak = 0
        self.stars = 0
        self.time = 0
        self.dt = STEP
        self.arrows = (0, 0)
        self.mouse = None
        self.mouse_down = False
        self.mouse_moved = False
        self._glass = False
        self.holding = ()
        self.over = False
        self.quit = False
        self.me = None
        self.at = None
        self._all = []
        self._bodies = []
        self._sent = {}
        self._new = 1
        self._gone = []
        self._shows = []
        self._scripts = []
        self._spots = []
        self._songs = []
        self._voices = []
        self._notes = []
        self._goal = None
        self._shown = {}
        self._seen = 0
        self._night = 0
        self._end = None
        self._before = None
        self._had = 0                                    # the stars he won here before he came in this time
        self.records = {}
        self.lost_rounds = 0
        self._price = None                               # what the first star costs before anybody lost
        self._now = None                                 # and what it is now, when it's something to do and not points
        self._queue = []
        self._going = None
        self._ready = 0
        self._uses = 0
        self._frozen = 0
        self._aim = None
        self._steers = False
        self._from = (0, 0)
        self._tasks = self.goals if self.goals and isinstance(self.goals[0], str) else None
        self._done = []
        self._missed = []
        self._top = 0                               # the most stars he has had in this round
        self._acting = False
        self._game = self
        self._aimed = None
        self._hero = None
        self._keys = {}
        self._drag = None
        self._down = {}
        self._hand = None
        self._acted = False
        self._watched = False                       # somebody with the mouse in his hand watches demo(), so the signs talk to him
        self._follows = None
        self._long = 0
        self._hits = set()
        self._signs = []
        self._rights = 0
        self._right_at = None
        self._clicky = None
        self._mousy = False
        self._strolled = 0
        self._moused = None
        self._moving = _list_of(self.moves)

    # ---- yours to write

    def start(self):
        pass

    def play(self):
        return None

    def update(self, dt):
        pass

    def press(self, key):
        pass

    def click(self, x, y, thing):
        pass

    def time_up(self):
        self.finish()

    def demo(self):
        """Plays the game by itself behind the start sign. It has yields in it, like play().

        def demo(self):
            yield self.tap(self.crates["apple"])    clicks on it, and waits until he's there
            yield self.hold("right", 1)             keeps a key down for a second
            yield self.tap("space")                 presses a key
            yield self.swipe((80, 90), (200, 90))   drags the mouse from one spot to the next

        When it ends it starts over. Left alone, he goes wherever point() hangs its arrow, and
        runs about when there is nothing to go to. In a game without him it clicks on the one thing
        there is to click.
        """
        still = 0
        went = False
        alone = self.me is None
        while self.time < 14 and still < 1.6 and not (alone and self.me):
            goal = self._aimed
            things = [a for a in self._all if a.clicks]
            if alone and len(things) == 1:
                yield 0.5
                yield self.tap(things[0])
                continue
            if self.me and goal and goal.clicks and not goal.gone:
                went = True
                still = 0
                yield self.tap(goal)
                yield 0.3
            elif self.me and not self._spots:
                left = self.me.x > 420 or (self.me.x > 220 and chance(0.5))
                yield self.hold("left" if left else "right", 0.4 + random.random() * 0.6)
                yield 0.3
            else:
                still += 0.2 if went else 0
                yield 0.2

    # ---- yours to use

    def tap(self, what):
        """For demo(): presses a key, or clicks on an actor or an (x, y). Put yield in front to wait for it."""
        if isinstance(what, str):
            self._down[what] = self.time + 0.2
            self._press(what)
            return 0.25
        if not self.me:
            self._down["click"] = self.time + 0.2
            self._hand = (what.x, what.y - 8) if isinstance(what, Actor) else tuple(what)
        mousy = self._mousy
        if isinstance(what, Actor):
            self._click(what.x, what.y - 8, [what._id])
        else:
            self._click(what[0], what[1], [])
        if self.me:
            self._mousy = mousy                     # he only walks there, and nobody sees a mouse
        return self.until(lambda: not self._queue and not (self.me and self.me._trip), 5)

    def hold(self, key, seconds=0.5):
        """For demo(): keeps a key down for that long. Put yield in front to wait for it."""
        if key not in self.holding:
            self.holding = list(self.holding) + [key]
        self._press(key)
        self._keys[key] = self._down[key] = self.time + seconds
        return seconds

    def swipe(self, *spots, seconds=1):
        """For demo(): drags the mouse from each (x, y) to the next. Put yield in front to wait for it."""
        self.mouse = self._hand = spots[0]
        self.mouse_down = True
        self._click(spots[0][0], spots[0][1], [])
        self._drag = (spots, self.time, seconds)
        self._down["drag"] = self.time + seconds
        return seconds

    def player(self, x, y, picture="thor", speed=150, **settings):
        """Puts the player in. The arrow keys and clicks on the ground walk him about.

        With drives=True he drives instead: he speeds up, slides and bounces off
        walls, and goes to the mouse while it's held down.
        """
        self.me = Actor(picture, x, y, speed=speed, solid=True, **settings)
        self._hero = self.me
        return self.me

    def spot(self, actor, action, reach=46, stand=(0, 16), space=True, room=None):
        """Makes an actor something the player can use.

        When he's within reach it lights up, and Space runs action(actor). A
        click on it walks him over first. stand is where he goes, counted from
        the actor. Say space=False for something only a click uses. A click
        next to it can count too: room=(30, 10, 40) is how far beside it, over
        it and under it.
        """
        actor.action = action
        actor.reach = reach
        actor.stand = stand
        actor.space = space
        actor.clicks = room or True
        self._spots.append(actor)
        return actor

    def no_spot(self, actor):
        """The player can't use this one any more."""
        if actor in self._spots:
            self._spots.remove(actor)
        actor.lit = False
        actor.clicks = False
        if self.at is actor:
            self.at = None

    def held(self, key):
        """True while a key is down."""
        return key in self.holding

    def after(self, seconds, action, *values):
        """Runs a function once, this many seconds from now. It can have yields in it."""
        return self.run(_later(seconds, action, values))

    def every(self, seconds, action, *values):
        """Runs a function over and over, this many seconds apart. It can have yields in it."""
        return self.run(_again(seconds, action, values))

    def run(self, script):
        """Starts a function that has yields in it, and carries on beside everything else.

        def rain(self):
            while True:
                Actor("drop", random.randint(0, 640), 0)
                yield 0.2                       wait a fifth of a second

        self.run(self.rain())

        yield 2                   waits two seconds
        yield                     waits for the next frame
        yield door.glide(9, 9, 1) waits until it gets there
        yield self.until(test)    waits until test() is true
        """
        self._scripts.append([script, None])
        return script

    def cancel(self, script):
        """Stops something that run, after or every started."""
        self._scripts = [s for s in self._scripts if s[0] is not script]

    def clicked(self):
        """Waits until he clicks on something with clicks=True, and gives it back.

        thing = yield self.clicked()
        """
        return _Clicked()

    def until(self, test, seconds=None):
        """For yield: waits until test() is true, or this many seconds have gone by."""
        if not callable(test):
            raise TypeError("put lambda: in front of what until() waits for, like yield self.until(lambda: self.score > 100), or it only looks once.")
        return _Until(self, test, seconds)

    def good(self, at=None, points=10, text=None):
        """Something went right: points, a streak, and a shine where it happened.

        Three in a row is worth double, and six in a row triple.
        """
        if self.over:
            return 0
        self._went_right()
        self.streak += 1
        won = int(points * self.times)
        self.score += won
        if at is not None:
            self.float(text or "+%d" % won, at, "good")
            self.burst("stars", at)
        self.sound("right", at)
        return won

    def bad(self, at=None, text=None, minus=0):
        """Something went wrong: the streak is over, and minus is how many points it costs. Nobody ever has less than 0."""
        self.streak = 0
        lost = min(self.score, minus)
        self.score -= lost
        if at is not None:
            at.wiggle()
            if lost:
                text = ("%s -%d" % (text or "", lost)).strip()
            if text:
                self.float(text, at, "bad")
        self.sound("wrong", at)

    @property
    def times(self):
        """How many times over points count right now."""
        return 3 if self.streak >= 6 else 2 if self.streak >= 3 else 1

    def call(self, text=None, sub=None, seconds=None, over=None):
        """The line at the top saying what to do now. With seconds it goes away by itself, and with no text it goes away now.

        over puts it at the bottom instead, over a button that stands at that y.
        """
        self._fx("call", text, sub, seconds, *([over] if over else []))

    def banner(self, text, sub=None, seconds=2):
        """Big words across the middle. Put yield in front to wait for them."""
        self._fx("banner", text, sub, seconds)
        return 0.3 if self._acting else seconds

    def point(self, actor=None):
        """Hangs an arrow over an actor to show what to do next. With nothing, takes it away."""
        self._aimed = actor
        self._fx("point", actor._id if actor else None)

    def goal(self, done, of=None):
        """Shows how many of how many are done.

        Without of it counts up to the number in the next star. With goals = ("Pull 6 flags", "Pull 9 flags", "Pull 13 flags")
        self.goal(4) shows 4 of 6, and later 7 of 9.
        """
        if self._goal and done > self._goal[0]:
            self._went_right()
        self._goal = (done, of)

    def float(self, text, at, tone="plain"):
        """Small words that drift up and fade, over an actor or at an (x, y). tone is "plain", "good" or "bad"."""
        if not str(text).strip():
            return
        place = tuple(_place(at))
        if self.bare_words:
            place = (place + (None,))[:3] + (True,)
        self._fx("float", text, tone, *place)

    def burst(self, kind, at, count=8):
        """Bits flying out of an actor or an (x, y): "stars", "dust", "confetti", "smoke", "hearts", "drops" or "sparks"."""
        self._fx("burst", kind, count, *_place(at))

    def earn(self, n):
        """Gives him star 1, 2 or 3, when goals says what each one is for."""
        if n not in self._done and not self.over:
            self._done.append(n)
            self._fx("earn", self.goals[n - 1])

    def out_of_reach(self, *stars):
        """Says that star 1, 2 or 3 can't be had any more this round, so nobody runs after it.

        if self.fell: self.out_of_reach(3)      # star 3 was for not falling

        The next star in the corner is then one he can still get.
        """
        self._missed = [n for n in (1, 2, 3) if n in stars or n in self._missed]

    def best(self, name, value, low=False):
        """Keeps his best at something, even for the next time he comes back. True if this one beat it.

        Say low=True when less is better, like the time of a race. self.records has all of them.
        """
        was = self.records.get(name)
        if was is None or (value < was if low else value > was):
            self.records[name] = value
            return was is not None
        return False

    def shake(self, much=4, seconds=0.25):
        """Shakes the screen."""
        self._fx("shake", much, seconds)

    def freeze(self, seconds=0.08):
        """Stops everything for a moment, so a big hit feels big."""
        self._frozen = seconds

    # ---- what makes it feel alive

    def cheer(self, who=None, seconds=1.2):
        """Everybody jumps and cheers, some a little later than others. who is one of them or a list, and left alone it's everybody but him.

        You hear real people, from the place in sounds_like, and never twice in four seconds. So save it for something big.
        """
        some = [who] if isinstance(who, Actor) else who
        self._fx("cheer", seconds, None if some is None else [one._id for one in some])

    def slow(self, seconds=1, on=None, speed=0.3):
        """Slow motion for the big moment. With on, the view moves in on that actor."""
        self._fx("slow", seconds, speed, on._id if on else None)

    def follow(self, who=None, ahead=60):
        """The view goes along with somebody from now on, and looks a little ahead of them. follow() ends it.

        For that the place has to be longer than the screen, so give bounds a bigger number on the right.
        """
        self._follows = who
        self._ahead = ahead
        self._lead = 0
        if who:
            self._was = who.x
            self.camera = self._view(who.x + ahead)

    def aim(self, thing, x, y, high=40, z=0, part=1):
        """Dots that show the way toss(x, y, high=high) would take. Call it in every step, and they go away when you stop.

        part=0.5 shows only the first half of the way, so he has to guess the rest.
        """
        self._fx("aim", thing.x, thing.y, thing.z, x, y, z, high, part)

    def power(self, who, seconds=0.8):
        """Waits until he holds Space or the mouse button and lets go, and says how full the bar over who was, from 0 to 1.

        power = yield self.power(self.thor)

        The bar fills up while he holds it, and it goes down again when he holds it for too long.
        While he does, who.bar is how full it is right now.
        """
        return _Power(self, who, seconds)

    def show_key(self, key, who=None):
        """Shows a key next to somebody until he has pressed it, so he knows what to do without reading anything.

        It goes away as well when he does the same thing with the mouse, and after three things that went right.
        """
        everybody = [a for a in self._all if (a.picture or "").startswith("thor")] or self._all
        if not (who or everybody):
            raise ValueError("show_key(%r) needs somebody to show it next to, so make your actors first." % key)
        who = who or self.me or everybody[0]
        if (key, who) not in self._signs:
            self._hits.discard(key)
            self._signs.append((key, who))
            self.run(self._keep_showing(key, who))

    def harder(self, easy, hard):
        """A number that goes from easy to hard while the clock runs down.

        yield self.harder(2, 0.5)    waits 2 seconds in the beginning, and only half a second at the end
        """
        k = min(1, self.time / 45) if self.clock is None else 1 - self.clock / max(self._long, self.clock, 1)
        return easy + (hard - easy) * k

    def fade(self, back, to, seconds=1):
        """Makes one of the backs come in or go away. to is 1 to see it and 0 to not see it."""
        self._fx("fade", back, to, seconds)

    def sound(self, name, at=None):
        """Plays a recording of something real, like "net", "crate" or "door_open". at is where it happens, so you hear it on that side.

        self.sound("net", at=self.ball) and self.ball.sound("net") do the same, and at can
        be an (x, y) too. Play it right when it happens, and think of what you'd really hear
        there. Every name that `sound` in vine.py knows works. "right", "wrong", "win",
        "pick", "drop", "pop", "whoosh" and "page" are made of what your island is made
        of: picking something up is a piece of fruit at the market and a key on the
        keyboard at the CS Club.
        """
        if _sounds and name not in _sounds and name.replace("-", "_") not in _sounds:
            raise NameError("there is no sound called %r. %s" % (name, _near(name, _sounds) or "Check the spelling."))
        if name == "right":
            self._went_right()
        if at is None:
            self._fx("sound", name)
        else:
            self._fx("sound", name, round(_place(at)[0]))

    # these four are for the islands where you play or sing yourself, and everywhere else they say so

    def note(self, note, seconds=0.5, instrument="trumpet", loud=1, wait=0):
        """Plays one note, like "C4" or "Bb3", on an island where you play the music yourself. wait is how many seconds from now."""
        self._play_on(instrument)
        self._notes.append([instrument, None if note is None else pitch(note), seconds, loud, self.time + wait])

    def drum(self, name, loud=1, wait=0):
        """Hits a drum once: "snare", "bass-drum", "cymbal" and so on. It needs an island where you play the music or dance to it."""
        self._play_on(name)
        self._notes.append([name, None, None, loud, self.time + wait])

    def voice(self, instrument):
        """An instrument that goes on sounding until you say so, on an island where you play the music yourself. Set its note, and its loud to 1. "aah" and "ooh" are people who sing."""
        self._play_on(instrument)
        self._voices.append(Voice(instrument))
        return self._voices[-1]

    def music(self, parts, speed=120, loud=1, again=False):
        """Plays a song you wrote, on an island where you play the music yourself. Every other game has a real song under it already. Put yield in front to wait until it's over.

        self.music({"flute": "C5 E5 G5*2", "tuba": "C2*2 G2*2", "snare": "- x - x"}, speed=100)

        There is a line of music for each instrument (see tune), and speed is how many beats
        go by in a minute. Two of the same are "clarinet" and "clarinet 2". again=True plays
        it over and over.
        """
        song = Song(self, parts, speed, loud, again)
        for part in song._parts:
            self._play_on(part[0])
        self._songs.append(song)
        return song

    def finish(self, title=None, *lines, **more):
        """Ends the game and shows how it went.

        finish("Market closed!", "You served 14 people.")

        The stars come from the score and self.goals. Say stars=2 to pick them yourself.
        """
        if self.over:
            return
        self.over = True
        for s in self._spots:
            s.lit = False
        stars = more.get("stars")
        self.stars = self._reached() if stars is None else stars
        had = max(self._had, self._before.stars if self._before else 0)
        if had > self.stars:
            lines = list(lines) + ["Your best round counts, so you keep your %s." % ("star" if had == 1 else "%d stars" % had)]
        self._end = {"title": _just_one(title or "Time!"), "lines": [_just_one(line) for line in lines], "stars": self.stars}
        if self._tasks:
            self._end["tasks"] = [[t, i + 1 in self._done] for i, t in enumerate(self._tasks)]
            if self._cheaper_next():
                self._end["cheaper"] = self._cheaper_next()
        elif self.goals:
            # the stars he has stay his, so it's about the ones after them, also when he lost points at the end
            left = [g for g in self.goals[self.stars:] if g > self.score]
            self._end["score"] = self.score
            self._end["next"] = left[0] if left else None
            if left and self._cheaper_next():
                self._end["cheaper"] = self._cheaper_next()

    # ---- the engine's side

    def _add(self, actor):
        actor._id = self._new
        self._new += 1
        self._all.append(actor)

    def _drop(self, actor):
        self.no_spot(actor)
        if actor in self._all:
            self._all.remove(actor)
        if actor in self._bodies:
            self._bodies.remove(actor)
        if actor._whole:
            actor._whole._parts = [p for p in actor._whole._parts if p[0] is not actor]
        if actor._id in self._sent:
            del self._sent[actor._id]
            self._gone.append(actor._id)

    def _easier(self, lost):
        # after a lost round the first star costs less, so nobody stays stuck here. two and three stars cost what they always did
        self.lost_rounds = lost
        goals = self.goals
        if lost and goals and not self._tasks and len(goals) == 3:
            self._price = goals[0]
            self.goals = (self._costs(goals[0], lost),) + tuple(goals[1:])
        elif lost and self._said_easier():
            self._price = goals[0] if goals else ""
            self._now = self._costs(self._price, lost)
            if goals:
                self.goals = self._tasks = (self._now,) + tuple(goals[1:])

    def _said_easier(self):
        # the first star is something to do and not a number of points, and the game says what it is after a lost round
        return bool(self.first_star) and isinstance(self.first_star[0], str)

    def _costs(self, full, lost):
        if not lost:
            return full
        if self.first_star:
            return self.first_star[min(lost, len(self.first_star)) - 1]
        less = full * (0.8 if lost == 1 else 0.6)
        return max(1, int(less // 10 * 10 if less >= 100 else less))

    def _cheaper_next(self):
        """What the first star costs when he plays again, if that's less. It only gets cheaper for somebody who has no star here yet."""
        if self.stars or self._had or self._before is not None and self._before.stars:
            return None
        if self._tasks:
            now = self._said_easier() and self._costs(self._tasks[0], self.lost_rounds + 1)
            return now if now and now != self._tasks[0] else None
        if len(self.goals) != 3:
            return None
        less = self._costs(self._price or self.goals[0], self.lost_rounds + 1)
        return less if less < self.goals[0] else None

    def _new_goals(self, had):
        # goals a game only gives itself in start() haven't got cheaper yet. one that only moved the ones it had, or made all of them cheaper, did that on purpose
        now = self.goals
        if self._tasks or not now or len(now) != 3 or isinstance(now[0], str):
            return False
        if not isinstance(had, (tuple, list)) or len(had) != 3 or isinstance(had[0], str):
            return True
        if now[1] == had[1] or now[2] == had[2]:
            return now[0] == self._price and now[0] > had[0]
        return not (now[1] < had[1] and now[2] < had[2])

    def _reached(self):
        if self._tasks:
            return len(self._done)
        # a star he has stays his, even when he loses points after it
        self._top = max(self._top, len([g for g in self.goals or () if self.score >= g]))
        return self._top

    # what gets him the next star: how many points, or the thing to do
    def _next(self):
        if self._tasks:
            left = [t for i, t in enumerate(self._tasks) if i + 1 not in self._done and i + 1 not in self._missed]
        else:
            left = [g for i, g in enumerate(self.goals or ()) if g > self.score and i >= self._top and i + 1 not in self._missed]
        return left[0] if left else None

    # how many of how many. a game that only said how many counts up to the number its next star is about
    def _counts(self):
        if not self._goal or self._goal[1] is not None:
            return self._goal
        for word in str(self._next() or "").lower().split():
            if word in _NUMBERS or word.isdigit():
                return self._goal[0], _NUMBERS.index(word) if word in _NUMBERS else int(word)
        return None

    def _fx(self, *what):
        self._shows.append(what)

    def _play_on(self, name):
        if name not in self.instruments.split():
            _check_tone(name)
            raise NameError('Your game plays the %s, so it has to be in instruments at the top: instruments = "%s"' % (
                name, (self.instruments + " " + name).strip()))

    def _blocked(self, x, y, half):
        left, top, right, bottom = self.bounds
        if x - half < left or x + half > right or y < top or y > bottom:
            return True
        for wx, wy, w, h in self.walls:
            if x + half > wx and x - half < wx + w and y > wy and y < wy + h:
                return True
        return False

    def _clear(self, x0, y0, x1, y1, half):
        far = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
        n = int(far / 6) + 1
        for i in range(1, n + 1):
            k = i / n
            if self._blocked(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, half):
                return False
        return True

    def _way(self, x0, y0, x1, y1, half):
        left, top, right, bottom = self.bounds
        x1 = clamp(x1, left + half, right - half)
        y1 = clamp(y1, top, bottom)
        if self._clear(x0, y0, x1, y1, half):
            return [(x1, y1)]
        return _route(self, x0, y0, x1, y1, half)

    def _keep_showing(self, key, who):
        sign = Key(key, layer="air")
        there = self._rights
        across, down = _ARROWS.get(key, (0, 0))
        # in a game that only looks at the button of the mouse, holding that is like holding the key
        holds = not across and not down and not self.me and type(self).click is Game.click and any(
            word in one[0] for one in self.controls for word in ("mouse", "click", "drag"))
        start = held = 0
        score = self.score
        while key not in self._hits and not who.gone:
            # some games count their points by themselves. a score that creeps up all the time isn't anything he did
            if self.score >= score + 5:
                self._went_right()
            score = self.score
            rights = self._rights
            mouse = self._moused
            if rights > there + 2 or (mouse is not None and rights > max(there, mouse)):
                break
            if across or down:
                now = who.x * across + (who.y - who.z) * down
                if now < start or (mouse is None and not who._chases):
                    start = now
                elif now > start + 8:
                    break
            elif holds and self.mouse_down:
                held += self.dt
                if held > 0.3:
                    break
            sign.x, sign.y, sign.z = who.x + 40, who.y, who.z + 22
            yield
        self._signs.remove((key, who))
        sign.remove()

    # however much of it goes right in the same moment, it's one thing he did
    def _went_right(self):
        if self._right_at is None or self.time - self._right_at > 0.05:
            self._rights += 1
        self._right_at = self.time

    # where the view has to be so somebody at x is in the middle of it, without going past the ends
    def _view(self, x):
        return clamp(x - WIDTH / 2, 0, max(0, self.bounds[2] - WIDTH))

    def _go_along(self, dt):
        who = self._follows
        self._lead += (clamp((who.x - self._was) / dt / 120, -1, 1) - self._lead) * min(1, dt * 3)
        self._was = who.x
        self.camera += (self._view(who.x + self._lead * self._ahead) - self.camera) * min(1, dt * 8)

    def _use(self, spot):
        self._hits.update(_USES)
        self._down["space"] = self.time + 0.25
        self._fx("turn", self.me._id, spot.x, spot.y)
        _let_run(spot.action(spot))

    def _press(self, key):
        self._hits.add(key)
        self._moused = None
        self._mousy = self._watched
        self._strolled = 0
        if key in _USES and self.at and self.me:
            self._used(self.at)
            self._use(self.at)
            return
        for one in self._all:
            if isinstance(one, Button) and one.key == key and one.clicks:
                _let_run(self.click(one.x, one.y, one))
                return
        _let_run(self.press(key))

    # he played with the mouse last, and the start sign says that a click is good for what the key does
    def _clicks_too(self):
        if not self._mousy:
            return False
        if self._clicky is None:
            self._clicky = False
            for name, does in self.controls:
                if "click" in name or ("mouse" in name or "drag" in name) and any([word in does for word in ("click", "press", "hold", "both", "all", "too")]):
                    self._clicky = True
        return self._clicky

    def _click(self, x, y, ids):
        things = [a for i in ids for a in self._all if a._id == i and a.clicks]
        thing = things[0] if things else None
        self._moused = self._rights
        self._mousy = True
        if self.me and thing in self._spots:
            self._used(thing)
            self._queue.append(thing)
            return
        for s in self._scripts:
            if thing and isinstance(s[1], _Clicked) and not s[1].over:
                s[1].thing = thing
                s[1].over = True
        was = self._signs and _looks(self, *[who for _, who in self._signs])
        _let_run(self.click(x, y, thing))
        if isinstance(thing, Button) and thing.key:
            self._hits.add(thing.key)
        elif was and was != _looks(self, *[who for _, who in self._signs]):
            # his click did something, so it's as good as the key. an arrow only counts once he went that way
            self._hits.update(_USES)
        self._steers = thing is None
        self._from = (x, y)
        if self.me and thing is None:
            self._queue = []
            if self.me.drives:
                self._aim = (x, y)
            else:
                self.me.go_to(x, y)

    # the key goes away once he has used it a few times, or once on the thing under the arrow
    def _used(self, spot):
        self._uses += _TEACH if spot is self._aimed else 1

    def _far(self, spot):
        ax = spot.x + spot.stand[0] - self.me.x
        ay = spot.y + spot.stand[1] - self.me.y
        return ax * ax + ay * ay

    # goes to everything he clicked, one after the other
    def _errand(self):
        spot = self._queue[0]
        if self._going is not spot:
            self._going = spot
            if self._far(spot) > 9:
                self.me.go_to(spot.x + spot.stand[0], spot.y + spot.stand[1])
        elif self.me._trip is None and self.time >= self._ready:
            self._queue.pop(0)
            self._going = None
            self._ready = self.time + 0.12
            if self._far(spot) < spot.reach * spot.reach:
                self._use(spot)

    def _walk_about(self, dt):
        me = self.me
        dx, dy = self.arrows
        if self._queue:
            self._queue = [s for s in self._queue if s in self._spots]
        if me.drives:
            self._drive_about(dx, dy)
        elif dx or dy:
            me._halt()
            self._queue = []
            step = me.speed * dt
            if dx and dy:
                step *= 0.7071
            me.move(dx * step, dy * step)
        elif self._queue:
            self._errand()
        else:
            self._going = None
        best = None
        least = 1e9
        for s in self._spots:
            far = self._far(s)
            if s.space and far < s.reach * s.reach and far < least:
                least = far
                best = s
        self.at = best
        here = "space" if self._uses < _TEACH and (self._aimed is None or best is self._aimed) else True
        for s in self._spots:
            s.lit = here if s is best else s in self._queue

    # the arrow keys, or to the mouse while it's down, or to where he clicked
    def _drive_about(self, dx, dy):
        me = self.me
        if dx or dy:
            self._aim = None
        elif self.mouse_down and self.mouse:
            # he can start on something he can click and pull away from it
            if abs(self.mouse[0] - self._from[0]) + abs(self.mouse[1] - self._from[1]) > 24:
                self._steers = True
            if self._steers:
                self._aim = self.mouse
        if not self._aim:
            me.drive(dx, dy)
        elif me.drive_to(*self._aim):
            self._aim = None

    def _run_scripts(self):
        for s in list(self._scripts):
            if s[1] is not None:
                if isinstance(s[1], (int, float)):
                    if self.time < s[1]:
                        continue
                elif not s[1].over and not _left(s[1]):
                    continue
            if s not in self._scripts:
                continue
            try:
                got = s[0].send(s[1].thing) if isinstance(s[1], (_Clicked, _Power, _Wait)) else next(s[0])
            except StopIteration:
                if s in self._scripts:
                    self._scripts.remove(s)
                continue
            s[1] = self.time + got if isinstance(got, (int, float)) else got

    def _begin(self):
        had = self.goals
        self.start()
        if self.lost_rounds and self.goals is not had and self._new_goals(had):
            self._easier(self.lost_rounds)
        story = self.play()
        if story is not None:
            self.run(story)
        if self._acting:
            self.run(self._act())

    def _act(self):
        yield 0.2
        story = self.demo()
        if story is not None:
            yield from story
            self._acted = True

    # what demo() is pressing right now, instead of what he is
    def _hands(self):
        down = [k for k in self._keys if self._keys[k] > self.time]
        self.holding = down
        self.arrows = (("right" in down) - ("left" in down), ("down" in down) - ("up" in down))
        self.mouse = None
        self.mouse_down = False
        self.mouse_moved = bool(self._drag)
        if self._drag:
            spots, since, seconds = self._drag
            k = (self.time - since) / seconds * (len(spots) - 1)
            i = min(int(k), len(spots) - 2)
            k = min(1, k - i)
            a, b = spots[i], spots[i + 1]
            self.mouse = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            self._hand = self.mouse
            self.mouse_down = self.time - since < seconds
            if not self.mouse_down:
                self._drag = None

    def _step(self, dt):
        if self._frozen > 0:
            self._frozen -= dt
            return
        self.time += dt
        for song in self._songs:
            if not song.over:
                song._step(dt)
        for s in self._scripts:
            if isinstance(s[1], (_Until, _Power)):
                s[1].step()
        self._run_scripts()
        if self.me and not self.over:
            self._walk_about(dt)
        elif self.at:
            # the game took the controls away, so there's nothing left to press here
            self.at.lit = False
            self.at = None
        for actor in list(self._all):
            actor._step(dt)
        self._settle()
        if self.over:
            return
        self.update(dt)
        if self._follows:
            self._go_along(dt)
        if self.lives is not None and self.lives <= 0:
            self.finish("Game over!")
        if self.clock is not None and not self.over:
            self._long = max(self._long, self.clock)
            self.clock -= dt
            if self.clock <= 0:
                self.clock = 0
                self.time_up()

    # everything that is fixed to something goes along with it, and so does a key that hangs over somebody
    def _settle(self):
        for one in self._bodies:
            if not one._whole:
                one._settle()

    def _news(self):
        self._settle()
        out = {}
        changed = []
        sent = self._sent
        for actor in self._all:
            now = dict(actor.__dict__) if _LIVE else actor.__dict__
            old = sent.get(actor._id)
            if now == old:
                # nobody touched it, so only something with a list in it can look different
                if not actor._steady:
                    made = actor._drawn()
                    if made != actor._made:
                        actor._made = made
                        changed.append([actor._id, "drawn", made])
                continue
            if old is None:
                actor._made = None
                old = _FRESH if all([f in now for f in _FIELDS]) else (_FRESH,)
            odd = type(old) is tuple                # its class works one of them out by itself
            if odd:
                old = old[0]
                now = {f: getattr(actor, f) for f in _FIELDS}
            row = [actor._id]
            made = actor._drawn()
            if made != actor._made:
                actor._made = made
                row += ["drawn", made]
            i = -1
            for f in _FIELDS:
                i += 1
                value = now[f]
                if value != old[f]:
                    if i == 0 or i == _HOLDS:
                        _check(value)
                    elif i == _SHINES:
                        _check_light(value)
                    if type(value) is float:
                        value = round(value, 2)
                    row.append(i)
                    row.append(value)
            sent[actor._id] = (now,) if odd else now
            if len(row) > 1:
                changed.append(row)
        if changed:
            out["a"] = changed
        if self._gone:
            out["r"] = self._gone
            self._gone = []
        if self._shows:
            out["fx"] = self._shows
            self._shows = []
        if self.camera != self._seen:
            self._seen = self.camera
            out["cam"] = round(self.camera, 2)
        moves = _list_of(self.moves)
        if moves != self._moving:
            self._moving = moves
            out["moves"] = moves and [[m] if isinstance(m, str) else list(m) for m in moves]
        if self.darkness != self._night:
            out["dark"] = round(_check_dark(self.darkness), 2)
            self._night = self.darkness
        if self._notes:
            out["n"] = [n[:4] + [round(n[4] - self.time, 3)] for n in self._notes]
            self._notes = []
        held = []
        for i, v in enumerate(self._voices):
            told = (pitch(v.note), v.loud)
            if told != v._told:
                v._told = told
                held.append([i, v.instrument, round(told[0], 2), round(told[1], 2)])
        if held:
            out["v"] = held
        now = {
            "score": self.score if self.sides or (self.goals and not self._tasks) else None,
            "them": self.theirs if self.sides else None, "stars": self._reached() if self.goals else None,
            "next": self._next(), "times": self.times if self.goals and not self._tasks else 1, "lives": self.lives, "goal": self._counts(),
            "clock": None if self.clock is None else int(math.ceil(self.clock)),
        }
        hud = {k: v for k, v in now.items() if k not in self._shown or self._shown[k] != v}
        if hud:
            self._shown = now
            out["hud"] = hud
        if self._end:
            out["end"] = self._end
        if self._acted:
            out["acted"] = True
        return out

    def _cheaper_now(self):
        if self._now:
            return self._now if self._now != self._price else None
        return self.goals[0] if self._is_cheaper() else None

    def _is_cheaper(self):
        return bool(self._price and self.goals and not self._tasks and self.goals[0] < self._price)

    def _told(self):
        """How it's played. A number in there that is the price of the first star is the one he needs this time."""
        if not self._is_cheaper() or not isinstance(self.how, str):
            return self.how
        return " ".join([str(self.goals[0]) if word == str(self._price) else word for word in self.how.split(" ")])

    def _card(self):
        return {
            "kind": "minigame", "title": self.title, "how": self._told(), "cheaper": self._cheaper_now(),
            "controls": [list(c) for c in self.controls],
            "scene": self.scene, "sheets": _sheets, "people": _people,
            "sides": list(self.sides) if self.sides else None, "tasks": list(self._tasks) if self._tasks else None,
            "windows": [list(w) for w in self.windows] or None, "backs": [list(b) for b in self.backs] or None,
            "instruments": self.instruments.split(), "sounds_like": self.sounds_like,
            "moves": None if self.moves is None else [[m] if isinstance(m, str) else list(m) for m in self.moves],
            "says": list(self.says), "school": self.school, "sign": self.sign, "own_start": self.own_start,
            "called": self.called or ("the " + self.title[4:] if self.title.startswith("The ") else None),
            "colors": list(self.colors) if self.colors else None,
            "painted": [list(b) for b in self.painted] or None,
            "bounds": None if self.bounds is Game.bounds else list(self.bounds),
            "dark": _check_dark(self.darkness),
        }


# the word for one of them, where it isn't just the same without an s
_ONE = {"people": "person", "loaves": "loaf", "copies": "copy", "are": "is", "were": "was"}
_NOT_MANY = ("is", "was", "has", "this", "its", "less", "plus", "us", "yours", "times.")


def _just_one(line):
    """"You fed 1 people" is "You fed 1 person" on the card."""
    if not isinstance(line, str) or "1 " not in line:
        return line
    words = line.split(" ")
    for i in range(len(words) - 1):
        if words[i] != "1" or i and words[i - 1] == "of":
            continue
        word = words[i + 1].rstrip(".,!?")
        rest = words[i + 1][len(word):]
        if word in _ONE:
            words[i + 1] = _ONE[word] + rest
        elif len(word) > 4 and word.endswith(("ches", "shes", "xes", "sses")):
            words[i + 1] = word[:-2] + rest
        elif len(word) > 3 and word.endswith("s") and not word.endswith("ss") and word not in _NOT_MANY:
            words[i + 1] = word[:-1] + rest
        else:
            continue
        if not rest and i + 2 < len(words) and words[i + 2] in ("are", "were"):
            words[i + 2] = _ONE[words[i + 2]]
    return " ".join(words)


def _list_of(moves):
    return None if moves is None else list(moves)


def _place(at):
    return (at.x, at.y, at._id) if isinstance(at, Actor) else (at[0], at[1])


def _later(seconds, action, values):
    yield seconds
    _let_run(action(*values))


def _again(seconds, action, values):
    while True:
        yield seconds
        _let_run(action(*values))


# a function with yields in it does nothing until somebody runs it, and that's easy to forget
def _let_run(story):
    if hasattr(story, "send"):
        _game.run(story)


# nobody waits for something that's gone, also when it was told to go somewhere after that
def _left(what):
    actor = getattr(what, "actor", None)
    return actor is not None and actor.gone


# what a game and whoever has a key next to him are like right now, to see if a click did anything
def _looks(*all):
    return [len(v) if isinstance(v, (list, dict, set)) else v for one in all for v in one.__dict__.values()]


class _Clicked:
    thing = None
    over = False


class _Power:
    def __init__(self, game, who, seconds):
        self.game = game
        self.who = who
        self.seconds = seconds
        self.gone = 0
        self.thing = 0
        self.over = False

    def full(self, gone):
        k = max(0, gone) / self.seconds % 2
        return k if k < 1 else 2 - k

    def step(self):
        if self.game.held("space") or self.game.mouse_down:
            self.gone += self.game.dt
            self.who.bar = self.full(self.gone)
        elif self.gone:
            # what he saw when he let go counts, and the screen and the keyboard are a little late
            self.thing = self.full(self.gone - 0.06)
            self.game._hits.add("space")
            self.who.bar = None
            self.over = True


class _Until:
    def __init__(self, game, test, seconds):
        self.test = test
        self.till = None if seconds is None else game.time + seconds
        self.game = game
        self.over = False

    def step(self):
        self.over = bool(self.test()) or (self.till is not None and self.game.time >= self.till)


# the way round the walls: a flood out from the end over 16 pixel squares, walked back down
def _route(game, x0, y0, x1, y1, half):
    cell = 16
    across = WIDTH // cell
    down = HEIGHT // cell
    free = [not game._blocked(i % across * cell + 8, i // across * cell + 8, half) for i in range(across * down)]

    def nearest(x, y):
        best = None
        least = 1e9
        for i in range(across * down):
            if free[i]:
                far = (i % across * cell + 8 - x) ** 2 + (i // across * cell + 8 - y) ** 2
                if far < least:
                    least = far
                    best = i
        return best

    begin = nearest(x0, y0)
    end = nearest(x1, y1)
    if begin is None:
        return []
    steps = {end: 0}
    edge = [end]
    while edge and begin not in steps:
        after = []
        for i in edge:
            cx = i % across
            cy = i // across
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                j = ny * across + nx
                if 0 <= nx < across and 0 <= ny < down and free[j] and j not in steps:
                    steps[j] = steps[i] + 1
                    after.append(j)
        edge = after
    if begin not in steps:
        return []
    cells = [begin]
    while cells[-1] != end:
        i = cells[-1]
        cx = i % across
        cy = i // across
        best = None
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            j = ny * across + nx
            if 0 <= nx < across and 0 <= ny < down and j in steps and steps[j] < steps[i]:
                best = j
        cells.append(best)
    points = [(i % across * cell + 8, i // across * cell + 8) for i in cells]
    if not game._blocked(x1, y1, half):
        points.append((x1, y1))
    out = []
    x, y = x0, y0
    while points:
        n = len(points)
        while n > 1 and not game._clear(x, y, points[n - 1][0], points[n - 1][1], half):
            n -= 1
        x, y = points[n - 1]
        out.append((x, y))
        points = points[n:]
    return out


# ---- talking to the engine -----------------------------------------------------

# w, a, s and d move him like the arrow keys, so a sign with one of them on it would do nothing
def _check_key(key):
    if key and key.lower() in ("w", "a", "s", "d"):
        raise ValueError('"%s" already counts as an arrow key in the game, so take another one, like "e", "q" or "x".' % key)
    return key


def _check(picture):
    if picture is None or not _names or picture in _names:
        return
    raise NameError("there is no picture called %r. %s If it's a new one, write a line for it under THINGS in paint.txt." % (
        picture, _near(picture, _names) or "Check the spelling, or bring it in with pictures() or people() at the top of the file."))


def _near(word, names):
    close = [n for n in names if n[:2] == word[:2] or word in n or n in word]
    return "There is: %s." % ", ".join(sorted(close)[:6]) if close else ""


def _check_tone(name):
    if _plays is not None and name not in _plays and (name in _tones or not _plays):
        raise NameError(_no_instruments(name))
    if _tones and name not in _tones:
        raise NameError("there is no instrument called %r. There is: %s" % (name, ", ".join(sorted(_plays or _tones))))


# what each of them is. the others are instruments
_IS = {"snare": "a drum", "snare-soft": "a drum", "sticks": "a drum", "bass-drum": "a drum", "timpani": "a drum",
       "aah": "people who sing", "ooh": "people who sing", "applause": "people who clap", "claps": "people who clap", "cheer": "people who cheer"}
# real things you could hear instead, and what fits best is in front. the last row is for everything
_INSTEAD = (
    ("xylophone bells triangle cowbell", "pin key bottle"),
    ("snare snare-soft sticks bass-drum timpani ride", "knock stick kick"),
    ("cannon cymbal cymbal-short cymbal-swell", "firework metal crate"),
    ("tuba trombone bass", "knock gasp door_close"),
    ("aah ooh", "gasp aww laugh"),
    ("applause claps cheer", "crowd laugh gasp"),
    (None, "whistle bell banner knock crate"),
)


def _no_instruments(name):
    """What somebody reads whose game plays one where you'd never hear one."""
    fits = [name] if name in _sounds else []
    for names, sounds in _INSTEAD:
        if names is None or name in names.split():
            fits += [sound for sound in sounds.split() if sound not in fits and (not _sounds or sound in _sounds)]
    said = "%s is %s, and a game only plays recordings of real things." % (name, _IS.get(name, "an instrument"))
    if _plays:
        said += " The only instruments here are the drums you dance to: %s." % ", ".join(sorted(_plays))
    if name in ("applause", "claps", "cheer"):
        return said + " When people should cheer, write self.cheer()."
    return said + " Think of what you'd really hear there. Three that could fit: %s." % ", ".join(['self.sound("%s")' % sound for sound in fits[:3]])


# how many pictures a move has
def _pictures_of(picture, move):
    if picture is None:
        raise TypeError("only something with a picture can play a move, and this one has none")
    many = _moves.get("%s-%s" % (picture, move))
    if many is None and _names:
        there = sorted([m[len(picture) + 1:] for m in _moves if m.startswith(picture + "-")])
        raise NameError("there is no move called %r for %s. %s" % (move, picture, (
            "There is: %s. If it's a new one, write a line for it under MOVES in paint.txt." % ", ".join(there)) if there else
            'Write a line for it under MOVES in paint.txt, like this: "%s, %s: ..." with what it looks like behind the colon.' % (picture, move)))
    return abs(many or _FRAMES)


def _check_light(far):
    if type(far) not in (int, float) or far < 0:
        raise ValueError("shines is how far a light goes in pixels, so it's a number, like shines=60. You wrote %r." % (far,))


def _check_dark(much):
    if type(much) not in (int, float) or not 0 <= much <= 1:
        raise ValueError("darkness goes from 0, which is day, to 1, which is black. You wrote %r. Try darkness = 0.9." % (much,))
    return much


def _forget():
    global _game, _floor, _plays
    _game = _floor = _plays = None
    _moves.clear()
    _sheets.clear()
    _people.clear()
    _names.clear()
    _sounds.clear()
    _places.clear()


def _open(game):
    global _game
    _game = game
    for name in game.instruments.split():
        _check_tone(name)
    for back in game.backs:
        if back[0] not in _places:
            _check(back[0])
    if _floor and game.bounds is Game.bounds:
        game.bounds = _floor
    if game.scene and _places and game.scene not in _names:
        raise NameError("there is no place called %r. There is: %s. If it's a place of your own, call it stage and write what "
                        "it looks like under GAME in paint.txt." % (game.scene, ", ".join(sorted(_places))))
    gc.collect()
    game._begin()
    news = game._news()
    # who the view moves in on before it starts
    hero = game._hero or ([a for a in game._all if (a.picture or "").startswith("thor")] or [None])[0]
    if hero:
        news["eye"] = hero._id
    return news


def _step(game, message):
    if game._acting:
        me = game.me
        x, y = (me.x, me.y) if me else (0, 0)
        for i in range(message["n"]):
            game._hands()
            game._step(STEP)
        news = game._news()
        # the keys on the start sign go down with what he does, and an arrow goes where the mouse would be
        keys = [k for k in game._down if game._down[k] > game.time]
        if me and me is game.me:
            far = 0.5 * message["n"]
            keys += [k for k, gone in (("right", me.x - x), ("left", x - me.x), ("down", me.y - y), ("up", y - me.y)) if gone > far and k not in keys]
        if game._watched:
            by = game.arrows_by or {}
            mouse = [k == "space" and game._clicks_too() or k in _ARROWS and bool(by if isinstance(by, str) else by.get(k)) for k in keys]
            keys = [k for k, his in zip(keys, mouse) if not his] + (["mouse", "click", "drag"] if True in mouse else [])
        news["keys"] = keys
        if game._hand:
            news["hand"] = [round(game._hand[0], 1), round(game._hand[1], 1), "drag" in keys or "click" in keys]
        return news
    game.holding = message["h"]
    game.arrows = tuple(message["m"])
    at = message["p"]
    game.mouse = (at[0], at[1]) if at else None
    game.mouse_down = bool(at and at[2])
    # when the view moves, a mouse that lies still is over another place, so only the spot on the glass counts
    glass = at and tuple(at[3:5] or (at[0] - game.camera, at[1]))
    game.mouse_moved = bool(glass) and glass != game._glass and game._glass is not False
    # in many games he only moves the mouse and never clicks. a bump on the way to a key is less than that
    if game.mouse_moved and not game._mousy:
        game._strolled = 0 if game.holding or game.arrows != (0, 0) else game._strolled + abs(glass[0] - game._glass[0]) + abs(glass[1] - game._glass[1]) if game._glass else 0
        game._mousy = game._strolled > 60
    game._glass = glass
    for event in message["e"]:
        if game.over:
            break
        if event[0] == "press":
            game._press(event[1])
        else:
            game._click(event[1], event[2], event[3])
    for i in range(message["n"]):
        game._step(STEP)
    return game._news()


# another copy of his game that plays itself. his own waits in _game and hears nothing of it
def _show(game, seed, mouse=False):
    random.seed(seed)
    show = type(game)(game.level, **game.settings)
    show._acting = True
    show._mousy = show._watched = bool(mouse)
    show._game = game._game
    show.records = dict(game._game.records)         # a game that picks something from them shows the right one
    return show, _open(show)


def _best(game):
    """The best go he finished, so playing again never costs him anything."""
    done = [g for g in (game, game._before) if g is not None and g.over]
    done.sort(key=lambda g: (g.stars, g.score))
    best = done[-1] if done else game
    best._lost = _lost(game)
    return best


def _lost(game):
    # the ones before this round, and this one when it's over
    return game.lost_rounds + (1 if game.over and not game.stars else 0)


def _answer(game, message):
    global _floor, _game, _plays
    do = message["do"]
    if do == "begin":
        _names.update(message["names"])
        _tones.update(message.get("instruments", ()))
        _plays = message.get("plays")
        _sounds.update(message.get("sounds", ()))
        _places.update(message.get("places", ()))
        _moves.update(message.get("moves", {}))
        _floor = message.get("floor")
        Game.name = message.get("player") or "Thor"
        if message.get("show") is not None:
            return _show(game, message["show"], message.get("mouse"))
        return game, _open(game)
    if do == "show":
        return _show(game, message["seed"], message.get("mouse"))
    if do == "start":
        random.seed(message["seed"])
        game._game._mousy = bool(message.get("mouse"))
        return game._game, _open(game._game)
    if do == "again":
        best = _best(game)
        records, lost, had = game.records, 0 if best.stars or game._had else best._lost, game._had
        game = type(game)(game.level, **game.settings)
        game.records = records
        game._easier(lost)
        game._before = best if best.over else None
        game._had = had
        game._mousy = bool(message.get("mouse"))
        return game, _open(game)
    if do == "leave":
        game = game._game
        game.quit = _best(game) is game
        _game = None
        return game, {}
    return game, _step(game, message)
