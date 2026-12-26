"""The homecoming parade. Whoever Thor walks into comes along, and the longer it gets, the more people dare to join."""
import math
import random

from minigame import Actor, Game, Words, clamp, people, shuffled

from stand import STUDENTS

COOK = "culinary-teacher"
people([COOK])
TOP, BOTTOM = 168, 290                  # the street
LANES = 178, 226, 274
FIRST, NEXT = 470, 150                  # where the first row of people stands, and how far it is to the next one
GATE, DOOR, WIDTH = 7200, 226, 24       # where the stadium begins, and how wide the way in is
TRUCKS, DONUTS, BAND = (9, 17, 25, 33), 13, 21      # in which rows something else is going on
SHOWN = 60                              # more people than that don't fit on the street, so they're only counted
CLUBS = ("Math Club", "Art Club", "Key Club", "DECA", "HOSA", "Travel Club", "Latino Club", "Speak Up", "GSA", "AAPI Club", "Drama Club",
         "SkillsUSA", "CS Club", "Jesus Club", "Earth Savers", "Game Club", "Volleyball", "Soccer", "Wrestling", "Swim & Dive", "Tennis",
         "Softball", "Baseball", "Golf", "Lacrosse", "Cross Country", "Gymnastics", "Bowling")
# how many more he needs for a group with a number, and every other row has a dog
MORE, DOGS = (3, 6, 9, 12), (1, 0, 1, 0)
# what's in the way takes one of his after the other, so it pays to be quick. that many stay with a group, with a dog and in front of a truck
WAIT, STAY = 0.4, (3, 4, 8)
# where they walk behind him when they have room, the first ones close to him
WIDE = [(-34 - 11 * math.sqrt(i) - 13 * math.sqrt(i + 1) * math.cos(i * 2.4), 7.5 * math.sqrt(i + 1) * math.sin(i * 2.4)) for i in range(SHOWN)]
# how a group stands around its middle
STANDING = (0, 0), (-24, 5), (24, -4), (-12, -14), (13, -16), (36, 6), (-36, -10), (0, -26)


class Parade(Game):
    title = "The parade"
    how = "You lead the homecoming parade. Walk into everybody who waves, and bring as many people as you can to the stadium."
    controls = [("arrows", "walk"), ("space", "hold it to squeeze together"), ("mouse", "does both")]
    backs = [("street", -42, 1), ("road", 152, 1)]
    sounds_like = "fair"
    goals = (35, 80, 125)
    pace = 0                    # how fast the parade walks
    first, last = 56, 96        # and that's how fast at the start and in front of the stadium
    pointed = None
    free = 0                    # until when everybody comes along, because there are donuts
    reach = 34                  # how close somebody has to be to come along
    inside = None               # how many are in the stadium, once he's there
    home = False                # everybody who made it is in, and the view goes on to the stand
    many = 0                    # how many people walk behind him
    row = tick = 0
    told = False                # he's lost somebody and heard what to do about it
    going = False               # the parade is on its way, so how many there are stands at the top
    busy = 0                    # until when something else stands there
    said = None

    def start(self):
        self.crowd, self.there, self.groups, self.pets, self.lines, self.clubs = [], [], [], [], [], shuffled(CLUBS)
        self.cook = None
        # how much longer the parade has to get for the ones who don't come along yet, and which rows have a dog
        self.more, self.dogs, self.stayed = [], [], []
        self.path = {}              # how high up he was on every eight pixels of the street
        # the field at the end of the street, which is the one from Football, a fir and the two posts of its gate
        Actor("stadium", GATE + 344, 342, layer="floor", shadow=False)
        Actor("fir", GATE - 4, 134, shadow=False)
        for y in DOOR - WIDTH - 2, 314:
            Actor("gate", GATE, y, shadow=False)
        # the black boxes on the track, and three people are up on them already
        for i in range(5):
            Actor("paw_box", GATE + 196 + 70 * i, 160, shadow=False)
            if i % 2 == 0:
                Actor(random.choice(STUDENTS), GATE + 196 + 70 * i, 161, z=30, holds="flag-teal", shadow=False)
        self.player(230, 226, speed=190)
        self.was = 230
        self.number = Words("0", 230, 226, 2, plate=True, layer="air", z=84)
        for i in range(3):
            self.join(Actor(random.choice(STUDENTS), 180 - 24 * i, 214 + 12 * i))
        while self.row < 4:
            self.next_row()

    def play(self):
        # nobody walks on before the first ones came along
        first = min([one for one in self.groups if one.waves], key=lambda one: one.x)
        self.point(first.who[0])
        self.call("Walk up to the people who wave!", "They come along with you.")
        yield self.until(lambda: self.many > 3)
        self.point()
        self.pace = self.first
        self.going = True
        yield self.until(lambda: self.camera > 150)
        self.tell("Some of them want a bigger parade first.", "They come when you have as many people as it says.", 5)
        yield self.until(lambda: self.camera > 480)
        self.tell("Dogs and food trucks keep your people!", "Hold Space or the mouse button to squeeze past.", 5)
        yield self.until(lambda: self.camera > GATE - 440)
        yield from self.stadium()

    def demo(self):
        """Behind the start sign he picks up whoever waves. The sign covers the right side, so he doesn't go there."""
        while self.camera < 400:
            me = self.me
            waving = [one for one in self.groups if one.waves and one.x > me.x - 30]
            one = min(waving, key=lambda one: abs(one.x - me.x) + abs(one.y - me.y)) if waving else None
            down = one.y - 4 - me.y if one else 0
            if abs(down) > 8:
                yield self.hold("down" if down > 0 else "up", min(0.3, abs(down) / 190))
            elif one and one.x > me.x and me.x < self.camera + 340:
                yield self.hold("right", 0.12)
            else:
                yield 0.12

    def tell(self, text, sub=None, seconds=4):
        self.busy, self.said = self.time + seconds, None
        self.call(text, sub)

    def line(self):
        """What there is to do, and how many people he has."""
        if self.going and self.time >= self.busy and self.said != self.many:
            self.said = self.many
            self.call("Bring as many people as you can!", "%d people are with you" % self.many)

    # ---- who stands along the way

    def next_row(self):
        """In every row two come along with anybody, so there's always a way through. Three more want to see a longer parade first,
        and that's a little more than he has when they show up. Whoever lost a lot can get back in that way."""
        n, x = self.row, FIRST + NEXT * self.row
        self.row += 1
        if x > GATE - 260:
            return
        # the ones who are easy to get stand on the sides, so nobody gets far who only walks straight ahead
        a = random.choice((LANES[0], LANES[2]))
        b, c = shuffled([lane for lane in LANES if lane != a])
        self.more = self.more or shuffled(MORE)
        self.dogs = self.dogs or shuffled(DOGS)
        if n in TRUCKS:
            # a food truck, and the people in front of it stand across half of the street
            Actor("food_truck", x, 158)
            self.lines.append([x, [Actor(random.choice(STUDENTS), x + random.randint(-3, 3), 172 + 13 * i, face="north") for i in range(4)], STAY[2], 0])
            self.group(x + 70, 272, 0, 2)
        elif n == DONUTS:
            self.cook = Actor(COOK, x, 226, holds="donut", face="west")
        elif n in (DONUTS + 1, DONUTS + 2):
            # too many for him, and that's why he needs the donuts. one side stays free for whoever missed them
            for y in b, c:
                self.group(x + random.randint(-20, 20), y, self.many * 1.5 + 10, 4)
        elif n == BAND:
            self.group(x, 220, self.many * 0.8, 8)
            self.groups[-1].band = True
        else:
            self.group(x, a, 0, 2)
            self.group(x + random.randint(35, 80), b, 0 if n < 2 else self.many + self.more.pop(), 3)
            if n > 4 and self.dogs.pop():
                self.pets.append(Actor("dog", x + random.randint(-50, 40), c, left=STAY[1], again=0))

    def group(self, x, y, need, size):
        who = [Actor(random.choice(STUDENTS), x + STANDING[i][0], y + STANDING[i][1], face="west") for i in range(size)]
        one = Words("", x, y + 8, 2, color="#ff9d8a", plate=True, layer="air", z=84, need=int(need), who=who, waves=None, sorry=False, band=False, left=STAY[0], again=0)
        self.groups.append(one)
        self.look(one)

    def look(self, one):
        """They wave when there are enough people in the parade. Until then there's a number over them."""
        waves = self.many >= one.need or self.time < self.free
        if waves != one.waves:
            one.waves = waves
            one.text = "" if waves else "needs %d" % one.need
            one.alpha = int(not waves)
            for who in one.who:
                who.holds = ("drum" if one.band else "flag-teal") if waves else None

    # ---- walking

    def update(self, dt):
        self.tick += 1
        if self.home:
            self.camera = min(GATE - 110, self.camera + 280 * dt)
            return
        # it gets a little faster all the way to the stadium
        if self.pace:
            self.pace = self.first + (self.last - self.first) * self.camera / GATE
        self.camera += self.pace * dt
        self.walk(self.me, dt)
        self.follow(dt)
        if self.inside is None:
            self.line()
            self.touch()
            if self.camera + 700 > FIRST + NEXT * self.row:
                self.next_row()
                self.clean()

    def walk(self, me, dt):
        """The arrow keys move him by themselves. The mouse he follows, and the parade takes him along either way."""
        me.x += self.pace * dt
        # squeezed together they step on each other's feet
        me.speed = 125 if self.tight() else 190
        if self.mouse and self.arrows == (0, 0):
            self.pointed = True
            me.stop()
            me.toward(self.mouse[0], self.mouse[1], me.speed * dt)
        x = me.x
        me.x, me.y = clamp(me.x, self.camera + 24, self.camera + 616), clamp(me.y, TOP, BOTTOM)
        if self.inside is not None and not self.through(me, self.was):
            # he walks along the fence until he's at the door
            me.x = min(me.x, GATE - 14)
            me.y += clamp(DOOR - me.y, -70 * dt, 70 * dt)
        # everybody behind him goes the way he went, so a dog he walks around isn't in anybody's way
        for i in range(int(min(self.was, me.x)) // 8, int(max(self.was, me.x)) // 8 + 1):
            self.path[i] = me.y
        self.was = me.x
        self.bounds = self.camera + 16, TOP, self.camera + 624, BOTTOM
        self.number.x, self.number.y = me.x, me.y + 1

    def tight(self):
        return self.held("space") or self.mouse_down

    def follow(self, dt):
        """Everybody walks to their place behind him, half of them in every frame."""
        me, tight, gate, there = self.me, self.tight(), self.inside is not None, []
        for i in range(self.tick % 2, len(self.crowd), 2):
            who = self.crowd[i]
            if tight:
                x, y = me.x - 26 - i // 4 * 11, (i % 4 - 1.5) * 9
            else:
                x, y = me.x + WIDE[i][0], WIDE[i][1]
            y += self.path.get(int(x) // 8, me.y)
            was = who.x
            who.toward(x, clamp(y, TOP, BOTTOM), 500 * dt)
            if gate and not self.through(who, was):
                who.x = GATE - 14
            elif gate and who.x > GATE:
                there.append(who)
        for who in there:
            self.go_in(who)

    def touch(self):
        """Who walks into whom. A third of the crowd looks in every frame, and Thor always does."""
        now, close = [self.me] + self.crowd[self.tick % 3::3], self.me.x + 60
        for one in self.groups[:]:
            if one.x < close and (one.waves or one.left and self.time > one.again):
                far, high = (self.reach, 24) if one.waves else (26, 14)
                for who in now:
                    if -far < who.x - one.x < far and -high < who.y - one.y + 6 < high:
                        if one.waves:
                            self.come_along(one)
                        else:
                            self.not_yet(one, who)
                        break
        for dog in self.pets:
            if dog.left and dog.x < close and self.time > dog.again:
                for who in now[1:]:
                    if -20 < who.x - dog.x < 20 and -13 < who.y - dog.y < 13:
                        self.lose(who, "Aww!" if dog.left == STAY[1] else None)
                        dog.left, dog.again = dog.left - 1, self.time + WAIT
                        who.glide(dog.x + (-18, 18, -34, 34)[dog.left % 4], dog.y - 8 + dog.left // 2 * 6, 0.4)
                        self.burst("hearts", dog, 4)
                        break
        for line in self.lines:
            if line[2] and line[0] < close and self.time > line[3]:
                for who in now[1:]:
                    if -15 < who.x - line[0] < 15 and who.y < 220:
                        # one after the other says it's hungry, and all of them at once would be a red smudge
                        self.lose(who, "Hungry!" if line[2] % 3 == 2 else None)
                        line[2:] = line[2] - 1, self.time + WAIT
                        line[1].append(who)
                        who.glide(line[0] + random.randint(-12, 12), 160 + 13 * random.randint(1, 5), 0.3)
                        break
        cook = self.cook
        if cook and cook.x < close and [who for who in now if -40 < who.x - cook.x < 40 and -34 < who.y - cook.y < 34]:
            self.cook = None
            self.donuts(cook)

    def come_along(self, one):
        name = "Band" if one.band else self.clubs[0]
        if one.band:
            self.reach = 70
            self.tell("The band came along!", "Now people join you from further away.", 3)
        else:
            self.clubs = self.clubs[1:] + [name]
        for who in one.who:
            self.join(who)
        self.float("+%d %s" % (len(one.who), name), one, "good")
        self.sound("right")
        self.groups.remove(one)
        one.remove()

    def not_yet(self, one, who):
        """They don't dare yet, and whoever walks into them stays there with them."""
        if not one.sorry:
            one.sorry = True
            self.bad(one, "Not yet!")
        one.left, one.again = one.left - 1, self.time + WAIT
        who = self.crowd[-1] if who is self.me and self.crowd else who
        if who in self.crowd:
            self.lose(who)
            who.glide(one.x + random.randint(-30, 30), one.y + random.randint(-14, 14), 0.4)
            # when the others come along after all, he's with them
            self.stayed.remove(who)
            one.who.append(who)

    def donuts(self, cook):
        """The culinary class made them, and for a while nobody stays on the sidewalk."""
        self.free = self.time + 9
        self.join(cook)
        cook.holds = "donut"
        self.sound("hey")
        self.burst("confetti", cook, 16)
        self.tell("Free donuts!", "For a moment everybody comes along.", 4)
        self.after(9, self.counted)

    def join(self, who):
        who.holds = who.face = None
        who.stop()
        self.many += 1
        if len(self.crowd) < SHOWN:
            self.crowd.append(who)
        else:
            self.after(0.5, who.remove)
        self.counted()

    def lose(self, who, text=None):
        if who not in self.crowd:
            return
        self.crowd.remove(who)
        self.stayed.append(who)
        self.many -= 1
        who.face = "north"
        if text:
            self.float(text, who, "bad")
            if not self.told and not self.tight():
                self.told = True
                self.tell("Squeeze together!", "Hold Space, or they stay behind.")
        self.counted()

    def counted(self):
        self.score = self.many
        self.number.text = str(self.many)
        for one in self.groups:
            self.look(one)

    def clean(self):
        """What's behind the view is gone."""
        for one in self.groups[:]:
            if one.x < self.camera - 80:
                self.groups.remove(one)
                one.remove()
                self.stayed += one.who
        for who in self.stayed[:]:
            if who.x < self.camera - 80:
                self.stayed.remove(who)
                who.remove()
        self.pets = [dog for dog in self.pets if dog.x > self.camera - 80]
        self.lines = [line for line in self.lines if line[0] > self.camera - 80]

    # ---- the end

    def stadium(self):
        """The way in is narrow, so everybody has to squeeze together once more."""
        self.pace, self.going = 0, False
        self.number.remove()
        self.count = Words("0", GATE + 102, 88, 3, color="#ffcf5a", layer="air")
        self.inside, self.each = 0, self.many / max(1, len(self.crowd))
        self.clock = 14
        self.call("Everybody into the stadium!", "Hold Space to squeeze through.")
        yield self.until(lambda: not self.crowd)
        yield 0.8
        self.time_up()

    def go_in(self, who):
        """Whoever is through the gate runs onto the field, and the scoreboard counts them."""
        self.crowd.remove(who)
        self.there.append(who)
        self.inside += self.each
        self.count.text = str(int(self.inside + 0.5))
        self.sound("runs_in")
        who.speed, who.holds = 260, "flag-teal"
        self.run(self.find_a_place(who, GATE + random.randint(50, 470), random.randint(TOP + 24, BOTTOM)))

    def find_a_place(self, who, x, y):
        yield who.go_to(x, y)
        who.face = "south"

    def through(self, who, was):
        """The fence stops whoever doesn't walk through the door."""
        return not was < GATE - 12 < who.x + 2 or -WIDTH < who.y - DOOR < WIDTH

    def time_up(self):
        """Nobody else gets in, and the view goes on to whoever is there."""
        self.clock = None
        self.home = True
        self.score = int(self.inside + 0.5)
        self.call()
        self.bounds = GATE - 440, TOP, GATE + 600, BOTTOM
        self.run(self.find_a_place(self.me, GATE + 250, 256))
        self.run(self.everybody_in())

    def everybody_in(self):
        yield 1
        self.sound("cheer_stadium")
        for i in range(4):
            for who in self.there:
                who.hop(random.randint(10, 22), 0.3)
            self.burst("confetti", (GATE + random.randint(60, 460), 130), 14)
            yield 0.45
        self.finish("You're in the stadium!", "%d people came along with you." % self.score)
