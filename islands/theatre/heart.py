"""The third year. He learns a sad speech by heart, the way actors do it, and then he says it alone in front of three judges."""
import math
import random

from minigame import Actor, Line, Words, clamp, people, pictures

from room import LEAD, Room

people("neighbor")
READ, FIRST, BLIND = 2, 1, 0                                         # all of it to read, only the first letters, or nothing but the picture
PLAIN, SAD, MAD, MEMORY, ROBOT = "plain", "sad", "mad", "memory", "robot"
ARROW = {"w": "up", "a": "left", "s": "down", "d": "right"}          # these four get to a game as arrows
# what he says, its picture, how it feels in the show, and the last word with the part in the middle that gets long
SPEECH = [("O parking spot, you were so close", "spot", SAD, ("CL", "O", "SE")),
          ("Then they brought a portable", "portable", MAD, ("PORT", "A", "BLE")),
          ("It stands on you", "spot", MAD, ("Y", "O", "U")),
          ("I drove around for an hour", "car", SAD, ("H", "O", "UR")),
          ("I saw Sumner twice", "road_sign", MAD, ("TW", "I", "CE")),
          ("My lunch got cold", "pizza_plate", SAD, ("C", "O", "LD")),
          ("The bell rang and I was driving", "gold_bell", MAD, ("DR", "I", "VING")),
          ("Tomorrow I take the bus", "bus", PLAIN, ("B", "U", "S"))]
COLOR = {PLAIN: "#fff0cf", SAD: "#a9d4ff", MAD: "#ff9a72", MEMORY: "#ffe184", ROBOT: "#a6ffb4"}
HALL = {PLAIN: None, SAD: "#8fa6ff", MAD: "#ff9a86", MEMORY: None, ROBOT: None}     # the whole house in his mood
# a word that's wrong is still a word
WRONG = dict((word[0], word) for word in ("avocado banana cheese dentist elephant fish grandma hamster iguana jello kangaroo lasagna mustache noodle onion "
                                          "pickle quesadilla raccoon sausage turnip umbrella volcano waffle xylophone yogurt zebra").split())
BOXES = ((43, 218), (43, 132), (103, 132), (103, 218), (505, 218), (505, 132), (559, 132), (559, 218))    # every line has its own box in the house
JUDGES = ((205, "judge-woman"), (262, "judge-man"), (376, "judge-woman-green"))
LINE, MOUTH, OVER = 219, 184, 186                                    # where the words stand he has to say, where a big one starts, and how far down it may land
GOLD, CREAM, SAID, HELPED = "#ffd75e", "#efe6d2", "#a79fb8", "#ffa06a"
LAST = len(SPEECH) - 1
WASH = 33                                                            # how high the picture of the water on the boards is
WORDS = (50, 40, 30), 100                                            # how many right words the first star costs, also after a lost round, and the second
HOLD, TAIL = 0.8, 56                                                 # how long a sad word has to be held at least, and how long its tail is
DUCK = (0, 5, 10, 14)                                                # how far the judges go down, and any lower their legs would come out under the cloth
pictures("tears.png", 28, 20, "tears_1 tears_2 tears_3", whole=True)
# what stands on the main actor's paper. the words are pictures, because the game's own letters have a dark line round them, and on paper that's a smudge
pictures("signs.png", 100, 46, " ".join("w_" + w for w in (
    "o parking spot you were so close then they brought a portable it stands on i drove around for an hour saw sumner twice my lunch got cold the bell "
    "rang and was driving tomorrow take bus").split()) + " s_read s_sad s_mad s_memory s_robot s_more s_go s_longer s_three", whole=True)


class Heart(Room):
    title = "By Heart"
    how = "Press the first letter of every word. When the main actor is sad, hold the last letter. When he's mad, press it 3 times."
    controls = [("o p s", "the first letter of every word"), ("mouse", "click the letters")]
    scene = "opera"
    darkness = 0.5
    goals = ("Say 50 words right", "Say 100 words right", "Make all three judges cry")
    first_star = tuple(["Say %d words right" % n for n in WORDS[0][1:]])
    school = "The Thespys are a contest where you can do a speech, all alone in front of judges."

    def start(self):
        self.lost = min(2, self.lost_rounds)           # after a lost round the letter comes sooner, and the first star costs less
        self.need = WORDS[0][self.lost], WORDS[1]
        self.part, self.label = 1, None
        self.house = Actor("opera", 320, 1, z=-341, layer="floor", shadow=False)
        self.rows = [Actor("seats_%d" % n, 312, y, shadow=False) for n, y in ((4, 171), (3, 182), (2, 194), (1, 205))]
        self.doors = Actor("doors", 320, 10, z=-155, shadow=False)
        self.seats = [Actor("seat_%d" % (n + 1), x, 232, shadow=False) for n, x in enumerate((208, 233, 258, 284, 357, 383, 409, 434))]
        self.lamp = Actor("chandelier", 320, 13, joint="top", shadow=False)
        self.lady = Actor("neighbor", 270, 203, shadow=False)
        self.broom = Actor("broomstick", shadow=False)
        self.lady.attach(self.broom, 17, 2)
        self.lead = Actor(LEAD, 498, 292, face="south", shines=44)
        self.paper = Actor("paper", 568, 297, z=2, shadow=False, shines=58)
        self.poster = Actor("s_read", shadow=False)
        self.paper.attach(self.poster, 1, -16)
        self.bulb = Actor("ghostlight", 384, 292, shines=96, shadow=False)
        self.light = Actor(None, 320, 118, shadow=False)
        for x in (147, 455):
            Actor(None, x, 104, shines=40, shadow=False)
        self.thor = Actor("thor", 320, 294, face="north", shines=58)
        self.littles, self.pics, self.ropes = [], [], Line([], "#c9a56a", 1, layer="air")
        self.judges, self.tables = [], []
        self.keys, self.line, self.plates, self.extra, self.weeping, self.can = [], [], [], [], [], []
        self.wanted = self.mode = None
        self.known = self.flow = self.spoken = self.at_line = self.at_word = self.enough = self.swing = self.push = self.rattles = self.best_flow = 0
        self.felt = self.next_hop = 0
        self.show = self.sweeping = self.phoning = self.helped = self.asking = False
        self.order = ""
        self.mood, self.began, self.stop_at = PLAIN, 0, 99

    # ---- the evening: a small piece, again from the top, then a bigger one, and at the end all of it

    def play(self):
        self.run(self.sweeps())
        self.tells()
        self.letters(0)
        yield from self.practice("read", PLAIN, ((0, READ),), 16)
        self.part = 2
        yield from self.practice("sad", SAD, ((0, FIRST), (1, READ), (2, READ)), 36)
        self.part = 3
        yield from self.practice("mad", MAD, ((1, FIRST), (2, FIRST), (3, READ), (4, READ)), 54)
        self.bulb.shines = 0
        self.sound("glass")
        self.sweeping = False
        self.part = 4
        yield from self.practice("memory", MEMORY, ((0, BLIND), (1, BLIND), (2, BLIND), (3, FIRST), (4, FIRST), (5, READ), (6, READ)), 62)
        if self.time < 48:
            # whoever is that quick knows it well enough to say it like a robot
            yield from self.practice("robot", ROBOT, [(i, BLIND) for i in range(LAST)], 72)
            self.thor.angle = 0
        yield from self.lights_on()
        self.part = 5
        yield from self.practice("more", PLAIN, ((7, READ),), 88)
        yield from self.phone()
        yield from self.practice("more", PLAIN, ((7, FIRST),), 98)
        yield from self.the_show()

    def practice(self, sign, mood, lines, stop):
        """Once from the top. Whoever is late starts further back, and at stop it's over wherever he is, so everybody gets to the show."""
        self.mood = mood
        self.wipes()
        self.tells()                                   # the line on top says the same as his paper, from the first moment on
        yield from self.holds_up(sign, 1.2 if mood == MEMORY else 0.75)
        self.stop_at = stop + self.began
        if len(lines) > 6 and self.time > self.stop_at - 13:
            lines = lines[3:]
        for i, how in lines:
            if self.time < self.stop_at:
                yield from self.one_line(i, how, mood)
        self.finds_boxes(max(i for i, how in lines) + 1)
        yield 0.15

    def wipes(self):
        """The old line goes, so there's only his paper to read."""
        for word in self.line + self.extra:
            word.remove()
        self.line, self.extra = [], []

    def the_show(self):
        self.part = 6
        self.wipes()
        self.job("Now all of it, for the judges", self.count())
        yield from self.holds_up("go", 1)
        self.poster.alpha = 0
        self.paper.glide(590, 380, 0.4)
        self.lead.angle = self.paper.angle = 0
        self.show, self.stop_at = True, self.time + 38
        for i in range(LAST):
            if self.time < self.stop_at - 2:
                self.mood = SPEECH[i][2]
                self.dyes(HALL[self.mood])
                yield from self.one_line(i, BLIND, self.mood)
        self.mood = PLAIN
        self.dyes(None)
        self.stop_at = self.time + 9
        yield from self.one_line(LAST, BLIND, PLAIN)
        yield from self.last_word()

    # ---- one line

    def one_line(self, i, how, mood):
        """He says a line, one key for every word. The last word of a sad one gets long, and the one of a mad one comes out three times."""
        words = SPEECH[i][0].replace(",", "").split()
        self.at_line = i
        self.writes(i, how)
        self.letters(i)
        self.drops_in(i)
        self.tells()
        for n, word in enumerate(words):
            last = n == len(words) - 1
            if self.time > self.stop_at and not self.show:
                break
            self.at_word = n
            self.line[n].color, self.line[n].z = GOLD, 5
            if how != BLIND:
                self.shows_key(n, word if how == READ else word[0])
            if how != READ:
                # a letter alone is small, so the one it's about stays bigger than the rest. in front of the judges only a bit
                self.line[n].scale = 1.12 if self.judges else 1.3
            self.line[n].pop(1.1 if self.judges else 1.25)
            if last and self.label in self.extra:
                self.label.color = COLOR[MAD if mood == MAD else SAD]
                self.label.pop(1.5)
            sure = yield from self.hears(word, n)
            if self.show and i == LAST and last:
                break
            if last and mood in (SAD, MAD):
                yield from self.with_feeling(i, n, mood)
            else:
                self.plays(i, n, mood)
                self.flies(word.upper(), COLOR[mood])
            self.line[n].text, self.line[n].color, self.line[n].z, self.line[n].scale = SPEECH[i][0].split()[n], SAID, 0, 1
            self.spoken += 1
            if sure:
                self.score += 1
                self.line[n].color = "#9fe8d2"
                for star, many in enumerate(self.need):
                    if self.score >= many:
                        self.earn(star + 1)
            self.tells()
            self.acts(i, n, last)
        self.wanted = None
        yield 0.1 if mood in (MEMORY, ROBOT) else 0.2

    def with_feeling(self, i, n, mood):
        """The last word is the one that's sad or mad. When it was too short he asks for it once more, and in front of the judges it counts."""
        does, tries = self.long if mood == SAD else self.again, 0
        felt = yield from does(i, n)
        while not felt and not self.show and mood not in self.can and tries < 2:
            tries += 1
            self.helped = self.asking = True
            self.sound("page")
            self.lead.hop(12)
            self.puts_on_paper("s_longer" if mood == SAD else "s_three")
            yield from self.hears(SPEECH[i][0].split()[n], n)
            felt = yield from does(i, n)
        self.asking = False
        self.label.alpha = 0
        self.turns_page()
        self.keys = [key for key in self.keys if key != self.wanted]        # one time too many isn't a wrong letter
        if felt and mood not in self.can:
            self.can.append(mood)
        if felt and self.show:
            self.feels()

    def feels(self):
        """That one went right into their hearts. There are eight of them, and the third judge needs seven until she can't hold it back anymore."""
        self.felt += 1
        many = len(self.weeping)
        if self.felt in (2, 4, 7) and many < 3:
            judge = self.judges[(0, 2, 1)[many]]
            self.weeping.append(judge)
            judge.tears = Actor("tears_1", shadow=False)
            judge.attach(judge.tears, 0, -29)
            judge.hop(12)
            judge.say(("It's just dust.", "I'm not crying.", "WAAAH!")[many], 1.8, big=many == 2)
            self.sound("aww")
            self.burst("hearts", (judge.x, 150), 7)
            if many == 2:
                self.earn(3)
        elif many < 3:
            # you see who is next, and that it does something to them
            judge = self.judges[(0, 2, 1)[many]]
            self.burst("hearts", (judge.x, 150), 3)
            judge.wiggle()

    def shows_key(self, n, word):
        """The letter he needs is a key now, right in the word where he's looking, and on the floor it's the big one."""
        self.line[n].text = "[%s]%s" % (word[0].lower(), word[1:])
        for plate in self.plates:
            right = plate.letter == word[0].lower()
            plate.color, plate.scale = "#ffffff" if right else GOLD, 1.3 if right else 1

    def hears(self, word, n):
        """Waits for the right letter. True when he didn't say anything else before it."""
        letter, since, sure, first, tries = word[0].lower(), self.time, True, self.spoken == 0, 0
        slow, shown = 1 - 0.25 * self.lost, self.line[n].text != "_"
        self.wanted, self.mode = ARROW.get(letter, letter), "say"
        if not shown:
            for plate in self.plates:
                plate.color, plate.scale = GOLD, 1
        while tries < 5 and (first or self.time < self.stop_at):
            yield self.until(lambda: self.keys, 6 if first else 1.5 if shown else 1.3 * slow)
            tries += not first or len(self.keys)
            if not self.keys:
                # first he gets the letter, and then somebody has to help him
                if not first:
                    if shown:
                        self.helps(word, n)
                    else:
                        shown = True
                        self.shows_key(n, word[0])
                self.flow = 0
                self.sound("knock")
            elif self.keys[0] == self.wanted:
                self.keys.pop(0)
                if first:
                    self.began = self.time - 2
                    self.stop_at = self.time + 14
                self.flow = self.flow + 1 if self.time - since < 1.2 else min(self.flow, 2)
                self.best_flow = max(self.flow, self.best_flow)
                self.turns_page()
                return sure
            else:
                sure, self.flow = False, 0
                yield from self.nonsense(self.keys.pop(0))
                self.keys = []
                if not shown:
                    shown = True
                    self.shows_key(n, word[0])
        self.turns_page()
        return False                                   # nobody hangs on one word forever

    def nonsense(self, key):
        """He says something with that letter, and it doesn't belong there at all."""
        word = WRONG.get(next((k for k in ARROW if ARROW[k] == key), key), "um")
        wrong = Words(word.upper(), 320, 176, size=2, color="#d9a7ff", layer="air", angle=random.randint(-9, 9))
        wrong.glide(320, 128, 0.5)                     # up and away, so it never lies on what he has to read
        self.after(0.8, wrong.remove)
        self.sound("wrong")
        self.thor.wiggle()
        who = random.choice(self.judges) if self.judges else self.lady
        who.say("%s?" % (word[0].upper() + word[1:]), 1.3)
        yield 0.35

    def helps(self, word, n):
        """The main actor has no voice, but he knows every word, so he writes it on his paper."""
        self.shows_key(n, word)
        self.line[n].color = HELPED
        if not self.helped:
            self.helped = True
            self.sound("page")
            self.paper.glide(568, 297, 0.12)
            self.puts_on_paper("w_" + word.lower())

    def puts_on_paper(self, what):
        self.poster.picture, self.poster.alpha = what, 1
        self.paper.pop(1.2)

    def turns_page(self):
        """The word is said, so his paper says again how he has to do it."""
        if self.helped and not self.asking:
            self.helped = False
            self.poster.picture = self.order
            if self.show:
                self.poster.alpha = 0
                self.paper.glide(590, 380, 0.4)

    # ---- his voice is as big as the house

    def flies(self, text, color):
        """The longer he goes on without stopping, the further back a word lands, and the more it moves."""
        loud = min(1, self.flow / 14)
        word = Words(text, 320, MOUTH, size=3, color=color, layer="air", scale=0.6)
        self.run(self.out(word, 0.85 + 0.45 * loud))

    def out(self, word, big):
        """It lands over the row of words, so the next key is always free, and between the judges and not on their faces."""
        far = self.flow
        if far < 4:
            seat = random.choice(self.seats[3:5] if self.judges else self.seats)
            x, y, hit = 320 if self.judges else seat.x, OVER, lambda: (seat.hop(7, 0.2), self.sound("seat"))
        elif far % 3 == 1:
            x, y, hit = self.hang[0], 122, lambda: self.shoves(5)
        elif far < 9:
            row = random.choice(self.rows)
            x, y, hit = 320 + random.choice((-1, 1)) * (8 if self.judges else random.randint(30, 110)), min(row.y - 8, OVER), lambda: (row.hop(5, 0.22), self.sound("seat"))
        elif far % 3 == 2:
            x, y, hit = 320, 90, lambda: self.rings(4)
        else:
            x, y, hit = 320, 140, self.rattle
        word.grow(big, 0.06)
        yield 0.1
        word.glide(x, y, 0.3)
        word.grow(0.25, 0.3)
        yield 0.29
        self.burst("dust", (x, y), 3)
        hit()
        if far > 5:
            self.shake(min(3, far / 7), 0.12)
        word.remove()

    def shoves(self, much):
        self.push += much * random.choice((-1, 1))

    def rings(self, much):
        self.swing = min(9, abs(self.swing) + much)
        if random.random() < 0.5:
            self.sound("lustre")

    def rattle(self):
        self.rattles = self.time + 0.3
        self.sound("knock")

    def update(self, dt):
        self.swing *= 1 - 0.9 * dt
        self.push *= 1 - 1.6 * dt
        self.lamp.angle = self.swing * math.sin(self.time * 5) + 0.6 * math.sin(self.time * 1.1)
        self.doors.x = 320 + (random.choice((-1, 1)) if self.time < self.rattles else 0)
        self.bulb.shines = max(0, self.bulb.shines + random.uniform(-3, 3) + (96 - self.bulb.shines) * 0.2) if self.bulb.shines else 0
        ropes = []
        for k, pic in enumerate(self.pics):
            pic.angle = (3 + abs(self.push)) * math.sin(self.time * 4.4 + k) if pic.swinging else 0
            for side in (-0.36, 0.36):
                ropes += [(pic.x + side * pic.far, -12), (pic.x + side * pic.far, pic.y - pic.z + 3), None]
        self.ropes.points = ropes[:-1]
        if not self.show:
            self.poses()
        for judge in self.weeping:
            judge.tears.picture = "tears_%d" % (1 + int(self.time * 9) % 3)
            if random.random() < 9 * dt:
                self.burst("drops", (judge.x + random.choice((-8, 8)), judge.y - judge.z - 36), 1)

    def poses(self):
        """He can't say how it feels, so he shows it with all of him."""
        t, lead, paper = self.time, self.lead, self.paper
        if self.mood == SAD:
            lead.angle, paper.angle = 6 * math.sin(t * 1.7), -4 * math.sin(t * 1.7)
            if random.random() < 0.05:
                self.burst("drops", (lead.x + random.choice((-7, 7)), 254), 1)
        elif self.mood == MAD:
            lead.angle, paper.angle = 3 * math.sin(t * 21), 5 * math.sin(t * 16)
            if t > self.next_hop:
                self.next_hop = t + 0.55
                lead.hop(9, 0.24)
                self.burst("smoke", (lead.x, 230), 2)
        elif self.mood == MEMORY:
            lead.angle, paper.angle = 4 * math.sin(t * 2.6), 2 * math.sin(t * 2.6)
        elif self.mood == ROBOT:
            lead.angle = 8 if int(t * 2.6) % 2 else -8
            paper.angle = -lead.angle
        else:
            lead.angle = paper.angle = 0

    def plays(self, i, n, mood):
        if mood == ROBOT:
            self.thor.angle = 7 if self.spoken % 2 else -7
            self.sound("switch")
        # what everybody in the game sounds like when they say something
        self.sound("talk_wood")

    def long(self, i, n):
        """He holds it, and it grows over the whole house. The tail behind the word fills up, and True is when it got full."""
        head, middle, tail = SPEECH[i][3]
        word, began = Words(head + middle + tail, 320, MOUTH, size=3, color=COLOR[SAD], layer="air"), self.time
        self.mode, much, wave, full, enough = "hold", 0, 0, False, HOLD - 0.1 * self.lost
        self.tells()
        lit = self.extra[1]
        x, y = self.extra[0].points[0]
        while self.pushes() and much < 1.9:
            much = self.time - began
            self.enough = enough + 0.3 - much
            lit.points = [(x, y), (x + TAIL * min(1, much / enough), y)]
            word.text = head + middle * (1 + int(much * 13)) + tail
            word.scale, word.x, word.y = 1 + 0.16 * much, 320 + random.uniform(-1, 1) * much, MOUTH - 14 * much
            if int(much / 0.09) > wave:
                wave = int(much / 0.09)
                self.wave(wave)
            if much >= enough and not full:
                full, lit.color, self.label.text = True, GOLD, "yes!"
                self.sound("lustre")
                self.burst("stars", (x + TAIL, y), 5)
            if much > 0.6:
                self.cries()
            yield
        if much >= 1.9:
            self.thor.say("*cough*", 0.8)
        self.swing = max(self.swing, 5 * min(1, much))
        word.grow(0.2, 0.3)
        yield word.glide(320, 90, 0.26)
        word.remove()
        self.mode = "say"
        return full

    def again(self, i, n):
        """He says it again and again, and every time it's louder. True when it was three times."""
        text, hits, since = "".join(SPEECH[i][3]) + "!", 0, self.time
        self.mode = "hit"
        self.tells()
        self.keys.insert(0, self.wanted)
        while hits < 3 and self.time - since < 1.4:
            if self.keys and self.keys.pop(0) == self.wanted:
                hits, since = hits + 1, self.time
                self.label.text = ("2 more", "1 more", "yes!")[hits - 1]
                self.label.pop(1.5)
                word = Words(text, 320 + (0, -64, 54, 0)[hits], MOUTH + 8 - 22 * hits, size=3, color=COLOR[MAD], layer="air",
                             scale=0.75 + 0.27 * hits, angle=(0, -8, 7, 0)[hits])
                word.pop(1.4)
                self.after(0.3 + 0.12 * hits, word.remove)
                self.shake(2 + 2.5 * hits, 0.22)
                self.sound("seat")
                self.shoves(7 * hits)
                self.rings(2 * hits)
                for who in self.seats:
                    who.hop(4 + 4 * hits, 0.22)
                for k, judge in enumerate(self.judges):
                    judge.z = -DUCK[hits]                      # only their eyes look over the table
                    self.after(0.8 + 0.1 * k, self.sits, judge)
                    if hits > 1:
                        self.throws(judge.x, 190)
            yield
        self.mode = "say"
        yield 0.1
        self.label.text = "3 times"
        return hits == 3

    def pushes(self):
        return self.wanted in self.holding or self.mouse_down

    # ---- what everybody else does

    def wave(self, n):
        """The seats go up and down, from the front to the back, as long as somebody sings."""
        self.shake(1.2, 0.1)
        if n % 6 < 4:
            self.rows[3 - n % 6].hop(5, 0.22)
        for k, seat in enumerate(self.seats):
            if (k + n) % 4 == 0:
                seat.hop(6, 0.22)

    def cries(self):
        for judge in self.judges:
            if random.random() < 0.05:
                self.burst("drops", (judge.x + random.randint(-9, 9), 176), 3)
            if not judge.bubble and random.random() < 0.012:
                judge.say(random.choice(("*sniff*", "Ohhh.", "So sad.")), 1.1)
                self.throws(judge.x, 190)
        if not self.judges and random.random() < 0.02 and not self.lady.bubble:
            self.lady.say("*sniff*", 1)

    def throws(self, x, y):
        """Paper and tissues fly through the air."""
        sheet = Actor("paper-ball", x, y, z=10, layer="air", shadow=False)
        sheet.toss(x + random.randint(-90, 90), 262, 0.8, random.randint(40, 90))
        self.after(1, sheet.remove)

    def sits(self, judge):
        judge.z = 0

    def dyes(self, color):
        for it in [self.house, self.lamp, self.doors] + self.rows + self.seats:
            it.tint = color

    # ---- the pictures. every line has its own, and it comes down on two ropes

    def hangs(self, name, x, y, swinging=True):
        pic = Actor(name, x, y, z=y + 90, joint="top", shadow=False, shines=46)
        pic.far, pic.tall = {"spot": (128, 80), "portable": (104, 49), "car": (76, 48), "road_sign": (79, 61), "pizza_plate": (71, 58), "gold_bell": (0, 68), "bus": (79, 48)}[name]
        pic.swinging = swinging
        if name == "road_sign":
            pic.attach(Words("SUMNER", size=2, color="#f4f8ee"), 0, 32)
        self.pics.append(pic)
        self.run(self.comes_down(pic))
        return pic

    def comes_down(self, pic, seconds=0.28):
        began, high = self.time, pic.z
        while self.time - began < seconds:
            pic.z = high * (1 - (self.time - began) / seconds) ** 2
            yield
        pic.z = 0
        self.push += 4

    def drops_in(self, i):
        """The picture for this line comes down, and the last one goes up again."""
        for pic in self.pics:
            self.run(self.goes_up(pic))
        self.hang = (212, 86) if i < 4 else (428, 86)
        self.hangs(SPEECH[i][1], *self.hang)
        self.sound("rope")
        for k, one in enumerate(self.littles):
            one.shines = 34 if k == i else 24
            if k == i:
                one.hop(10)

    def goes_up(self, pic):
        began = self.time
        while pic.z < 240:
            pic.z = 1500 * (self.time - began) ** 2
            yield
        if pic in self.pics:
            self.pics.remove(pic)
        pic.remove()

    def finds_boxes(self, many):
        """What he knows stands in a box of the house, with a lamp, so he always knows where he is."""
        while len(self.littles) < many:
            k = len(self.littles)
            x, y = BOXES[k]
            one = Actor("little_%s" % SPEECH[k][1], x, y, z=60, shines=26, shadow=False)
            self.littles.append(one)
            self.run(self.lands(one))
        self.known = max(self.known, many)
        if not self.show and not self.judges:
            self.darkness = 0.5 - 0.03 * self.known

    def lands(self, one, high=0):
        speed = 0
        while one.z > high:
            speed += 1500 * self.dt
            one.z = max(high, one.z - speed * self.dt)
            yield
        self.sound("crate")
        self.burst("dust", one, 4)

    def acts(self, i, n, last):
        """The picture does what the line says."""
        pic = self.pics[-1]
        if i == 2 and last:
            top = Actor("portable", pic.x, 86.5, z=230, joint="top", shadow=False, shines=40)
            top.far, top.tall, top.swinging = 104, 49, False
            self.pics.append(top)
            self.run(self.crash(top))
        elif i == 3 and n in (1, 2):
            self.run(self.drives(pic, 1 if n == 1 else 2))
        elif i == 4 and last:
            self.hangs("road_sign", 212, 86)
        elif i == 5 and last:
            pic.tint = "#8fc4ff"
            self.burst("smoke", (pic.x, 130), 6)
        elif i == 6 and n == 1:
            self.sound("bell")
            self.push += 24
        elif i == 6 and last or i == 3 and last:
            self.run(self.drives(Actor("car", -60, 268, shadow=False), 1, 760, 268))
        elif i == 7 and last:
            self.sound("motor")
            pic.hop(10)

    def crash(self, top):
        yield from self.lands(top, -14)
        self.shake(8, 0.3)
        self.push += 16
        for it in self.tables + self.judges + self.seats:
            it.hop(10, 0.26)

    def drives(self, car, times, x=None, y=None):
        """Around the house and back, on its ropes. The other one drives over the stage behind him."""
        if x:
            yield car.glide(x, y, 1.1)
            car.remove()
            return
        self.sound("motor")
        car.swinging = False
        for way in (428, 212):
            car.flip = way < 300
            yield car.glide(way, 86, 0.42)
        car.flip, car.swinging = False, True

    # ---- the words over his head

    def writes(self, i, how):
        """The line over his head. Every word stays in its own place, even when only a letter is left of it, or nothing.
        Next to the last one stands how he has to say it, and a sad one has a long line under it that fills up."""
        self.wipes()
        text = SPEECH[i][0]
        x = 320 - 5.5 * len(text) - 3 * text.count(" ")
        high = LINE + (4 if self.judges else 0)        # off their faces
        y = high + 3
        for word in text.split():
            at = x
            self.line.append(Words(word if how == READ else word[0] if how == FIRST else "_", x, high, size=2, align="left", color=CREAM, plate=True))
            x += 9 * len(word) + 26
        ends = self.show and i == LAST
        if self.mood in (SAD, MAD) or ends:
            self.label = Words("3 times" if self.mood == MAD else "hold", x + 14 if how == READ else at + 40, high, size=2, align="left",
                               color="#8c87a0", plate=True)
            self.extra = [self.label]
        if self.mood == SAD:
            self.extra = [Line([(at - 3, y), (at - 3 + TAIL, y)], "#3d5f94", 5, z=6), Line([], "#cfe6ff", 5, z=7), self.label]
        # a picture that stands in a box behind his words goes dark for that long
        right = self.label.x + 10 * len(self.label.text) if self.extra else x - 14
        for little in self.littles:
            behind = little.y > high - 20 and 320 - 5.5 * len(text) - 3 * text.count(" ") - 36 < little.x < right + 30
            little.alpha = 0.25 if behind else 1

    def letters(self, i):
        """For the mouse: every letter this line needs, from a to z, on the floor next to him."""
        for plate in self.plates:
            plate.remove()
        self.plates = []
        if self.clicking or not self.spoken:
            found = sorted(set(word[0].lower() for word in SPEECH[i][0].split()))
            for k, letter in enumerate(found):
                it = Words(letter.upper(), 274 - 30 * (len(found) - 1 - k), 297, size=2, color=GOLD, plate=True, clicks=(8, 6, 8))
                it.letter = letter
                self.plates.append(it)

    clicking = False

    def tells(self):
        """What he does right now. How the line feels is up there from its first letter on, because that changes what his hands do."""
        words = self.count()
        if self.mode == "hold":
            self.job("Hold it!", words)
        elif self.mode == "hit":
            self.job("Three times!", words)
        elif self.mood == SAD:
            self.job("Hold the last letter to make them cry" if self.show else "He's sad. Hold the last letter!", words)
        elif self.mood == MAD:
            self.job("Last letter 3 times and they cry" if self.show else "He's mad. Press the last one 3 times!", words)
        elif self.mood == MEMORY:
            self.job("Now from memory. Wait if you're stuck", words)
        elif self.mood == ROBOT:
            self.job("Now from memory, like a robot", words)
        else:
            self.job("The last line! Hold the last letter" if self.show else "Press the first letter of every word", words)

    def count(self):
        """How far the evening is, and how many words are still missing for the next star."""
        left = [many for many in self.need if many > self.score]
        words = "%d of %d words right" % (self.score, left[0]) if left else "%d words right" % self.score
        return "Part %d of 6, %s" % (self.part, "%s, %d of 3 judges cry" % (words, len(self.weeping)) if self.show else words)

    def holds_up(self, sign, seconds=0.75):
        """The main actor lost his voice, so he writes it on a sign."""
        self.sound("page")
        self.order = "s_" + sign
        self.puts_on_paper(self.order)
        self.lead.hop(12)
        yield seconds

    def sweeps(self):
        """She cleans up while he practices, and at some point she stops and listens."""
        self.sweeping = True
        while self.sweeping:
            for x in (380, 250):
                self.lady.face = "west" if x < self.lady.x else "east"
                self.broom.angle = 14
                trip = self.lady.glide(x, 203, 2.6)
                while abs(self.lady.x - x) > 1 and self.sweeping:
                    self.broom.angle = 14 * math.sin(self.time * 6)
                    yield
        self.lady.stop()
        self.lady.face = "south"
        self.lady.say("Oh. This is good.", 2)

    def lights_on(self):
        """Tomorrow is now. Three judges, a thousand candles, and nothing to read."""
        self.sound("switch")
        yield 0.3
        self.darkness, self.light.shines = 0.06, 170
        self.sound("win")
        self.rings(6)
        self.candles = Actor("candles", 320, 299, shadow=False)
        self.run(self.flickers())
        for x, wide in ((234, 1), (400, 1)):
            table = Actor("judge_table", x, 237, z=70, shadow=False)
            self.tables.append(table)
            self.run(self.lands(table))
        for x, who in JUDGES:
            judge = Actor(who, x, 222, face="south", shadow=False)
            judge.hop(20)
            self.judges.append(judge)
        self.lady.glide(319, 176, 1.2)
        self.lady.tint = self.broom.tint = "#8f86a3"   # she only listens, so she isn't as bright as the three who count
        yield 0.9

    def flickers(self):
        while True:
            self.candles.picture = "candles_2" if self.candles.picture == "candles" else "candles"
            yield random.uniform(0.1, 0.3)

    def phone(self):
        """Somebody's phone rings right in the middle of it, and nobody heard the line."""
        judge = self.judges[2]
        self.job("Somebody's phone rings. Say it again!", self.count())
        for says, seconds in (("That's not mine.", 1), ("It's mine.", 0.8)):
            self.sound("phone_buzz")
            judge.wiggle()
            judge.say(says, seconds)
            yield seconds + 0.1
        self.keys = []

    # ---- the last word of all

    def last_word(self):
        """He holds it as long as he can. The house fills up with tears, and the bus comes for him."""
        self.job("Hold it as long as you can!")
        head, middle, tail = SPEECH[LAST][3]
        word, began, much, wave = Words("BUS", 320, MOUTH, size=3, color=GOLD, layer="air"), self.time, 0, 0
        self.floods()
        self.mode = "hold"
        while (self.pushes() or much < 0.4) and much < 4:
            much = self.time - began
            self.enough = 4 - much
            word.text = head + middle * (1 + int(much * 8)) + tail
            word.scale, word.y = 1 + 0.1 * much, MOUTH - 10 * much
            if int(much / 0.09) > wave:
                wave = int(much / 0.09)
                self.wave(wave)
                self.shake(1 + much, 0.12)
            self.rise = min(1, much / 3.4)
            self.cries()
            yield
        if much > 2:
            self.feels()
        word.grow(0.3, 0.4)
        yield word.glide(320, 90, 0.4)
        word.remove()
        self.cheer([])                                 # nobody jumps, you only hear them
        self.job("Here comes the bus!")
        self.wipes()
        for pic in self.pics:
            self.run(self.goes_up(pic))
        for judge in self.judges:
            judge.hop(20)
        self.rise = 1
        yield from self.bus_comes()
        self.finish("You know it by heart!" if self.score >= self.need[0] else "It's over!", "You said %s word%s right." % (self.score or "no", "s" * (self.score != 1)),
                    ("The judges want to know if that parking spot is real.", "One of the judges cried.", "Two of the judges cried.",
                     "All three judges cried.")[len(self.weeping)])

    def floods(self):
        """The water comes up between the seats and round the feet of the boxes, and then it runs out over the boards."""
        self.rise, self.water = 0, [Actor("flood", 320, y, z=-150, shadow=False) for y in (221, 238.5)]
        self.water[0].tint = "#9fb4c8"
        Actor("front", 320, 239, z=-76, shadow=False)
        self.wash = Actor("wash", 320, 239.2, z=-90, shadow=False, alpha=0)
        self.sound("splash_big")
        self.run(self.swims())

    def swims(self):
        high = 0
        while True:
            high += (self.rise - high) * 2 * self.dt
            for k, one in enumerate(self.water):
                one.x = 320 + 14 * math.sin(self.time * 1.3 + 2 * k)
                one.z = -104 - 22 * max(0, 1 - 5 * high) + (54 - 6 * k) * high + 2.5 * math.sin(self.time * 3 + k)
            self.wash.alpha = clamp(8 * high - 1.4, 0, 1)
            self.wash.z = 8.2 - WASH + 6 * clamp(1.6 - 4 * high, 0, 1) + 1.6 * math.sin(self.time * 1.9)
            self.high = 40 * high
            for k, it in enumerate(self.tables + self.judges):
                it.z = max(0, self.high - 14) + 3 * math.sin(self.time * 3 + it.x)
                if k < 2:
                    it.angle = 3 * high * math.sin(self.time * 2.4 + k)
            yield

    def bus_comes(self):
        """The bus swims through the hall with the main actor on its roof, and Thor jumps up to him."""
        bus, lead, thor = Actor("school_bus", -110, 238.2, shadow=False), self.lead, self.thor
        self.sound("motor")
        lead.y, lead.face, lead.shines = 238.3, "east", 0
        self.sound("splash_big")
        began, on, calls = self.time, False, True
        while bus.x < 760:
            gone = self.time - began
            if calls and gone > 0.9:
                calls = False
                lead.say("Get on!", 0.9)
            bus.x = -110 + 175 * gone if gone < 2.1 else 257 + 10 * (gone - 2.1) if gone < 3 else 266 + 230 * (gone - 3)
            bus.z = self.high - 22 + 3 * math.sin(gone * 4)
            bus.angle = 2.5 * math.sin(gone * 3)
            lead.x, lead.z = bus.x - 44, bus.z + 104
            if gone > 2.2 and not on:
                on = True
                thor.face = "east"
                thor.toss(bus.x + 14, 238.4, 0.7, 60, bus.z + 104)
            if gone > 3:
                thor.x, thor.z, thor.y = bus.x + 14, bus.z + 104, 238.4
            if random.random() < 0.2:
                self.throws(random.choice(self.judges).x, 180)
            if gone > 4.3:
                break
            yield
        self.sound("win")
        for x in (160, 320, 480):
            self.burst("confetti", (x, 90), 14)

    # ---- his hands

    def press(self, key):
        if key not in ("space", "enter") and len(self.keys) < 3:
            self.keys.append(key)

    def click(self, x, y, thing):
        letter = getattr(thing, "letter", None)
        if letter:
            self.clicking = True
            self.press(ARROW.get(letter, letter))
            thing.pop(1.3)
        elif self.mode == "hit" and self.wanted:
            self.press(self.wanted)

    def demo(self):
        yield 1
        for letter in "opsywsc":
            yield self.tap(ARROW.get(letter, letter))
            yield 0.45
        yield 1.4
        for letter in "opsyws":
            yield self.tap(ARROW.get(letter, letter))
            yield 0.3
        yield self.hold("c", 1)
        yield 2
