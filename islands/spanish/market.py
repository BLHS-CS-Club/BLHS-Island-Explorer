"""The market: people ask for things in Spanish, and Thor runs and gets them."""
import math
import random

from minigame import Actor, Game, KeyPlate, chance, clamp, people, pick, pictures, shuffled

# the picture, how you say one of it, how you say more of it, and what it is without saying its name
GOODS = [
    ("apple", "una manzana", "manzanas", "Es una fruta roja. Una al día, y adiós al doctor."),
    ("orange", "una naranja", "naranjas", "Es una fruta y también es un color."),
    ("banana", "un plátano", "plátanos", "Es amarillo y largo. A los monos les gusta."),
    ("bread", "un pan", "panes", "Con esto haces un sándwich."),
    ("cheese", "un queso", "quesos", "Viene de la leche. A los ratones les gusta."),
    ("fish", "un pescado", "pescados", "Viene del mar."),
    ("egg", "un huevo", "huevos", "Lo pone la gallina."),
    ("tomato", "un tomate", "tomates", "Es rojo. Con esto haces salsa."),
    ("carrot", "una zanahoria", "zanahorias", "Crece bajo la tierra. A los conejos les gusta."),
    ("lemon", "un limón", "limones", "Es amarillo y muy ácido."),
    ("pineapple", "una piña", "piñas", "Es una fruta con una corona verde."),
    ("flower", "una flor", "flores", "No se come. Es para mi mamá."),
    ("strawberry", "una fresa", "fresas", "Es una fruta roja con semillas por fuera."),
    ("grapes", "un racimo de uvas", "racimos de uvas", "Son moradas, pequeñas y redondas."),
    ("corn", "un elote", "elotes", "Se come en la calle, con mayonesa y chile."),
    ("potato", "una papa", "papas", "Crece bajo la tierra. Se come frita."),
]
ONE = {g[0]: g[1] for g in GOODS}
MANY = {g[0]: g[2] for g in GOODS}
CLUE = {g[0]: g[3] for g in GOODS}
NUMBERS = {1: "uno", 2: "dos", 3: "tres", 4: "cuatro"}
# the words that are new each year, and from then on they can come back in any year
NEW = {
    1: "apple orange banana bread cheese fish egg flower".split(),
    2: "tomato carrot lemon pineapple".split(),
    3: "strawberry grapes corn potato".split(),
    4: [],
}
# what he hears when that many people in a row got the right thing
PRAISE = {3: "¡Muy bien!", 6: "¡Excelente!", 10: "¡Increíble!", 15: "¡Olé!"}

PEOPLE = "grandmother fisherman sister cook brother dancer neighbor sailor cousin baker friend singer".split()
people(PEOPLE)

pictures("crates.png", 64, 64, ["crate-" + g[0] for g in GOODS])
pictures("candy.png", 24, 24, "candy-red candy-teal candy-green")
pictures("fireworks.png", 96, 96, [color + "-" + str(n) for color in ("gold", "pink", "teal") for n in range(1, 9)])

# how many happy people each star takes
NEED = {1: (7, 13, 19), 2: (6, 12, 18), 3: (7, 15, 21), 4: (5, 12, 18)}


def enough(level, lost):
    """So many happy people are the first star. After a lost round it takes fewer."""
    return max(2, int(NEED[level][0] * (1, 0.8, 0.6)[min(lost, 2)]))


GOALS = {level: ["Make %d people happy" % n for n in NEED[level]] for level in NEED}
EASIER_GOALS = {level: ["Make %d people happy" % enough(level, lost) for lost in (1, 2)] for level in NEED}
# the parts of the game: the seconds left when it begins, how many people can wait at once,
# the most of one thing, and how often somebody wants two different things
PARTS = {
    1: ((80, 2, 1, 0), (56, 3, 3, 0), (36, 3, 3, 0)),
    2: ((92, 2, 2, 0), (64, 3, 3, 0), (40, 3, 2, 0.6)),
    3: ((106, 2, 1, 0), (76, 3, 1, 0), (46, 3, 3, 0)),
    4: ((106, 2, 2, 0), (76, 3, 2, 0), (46, 3, 3, 0)),
}
# at the end everybody comes at once and wants one last thing
RUSH = 15
# how many seconds they wait, and how long until they show a picture of it
PATIENCE = {1: 34, 2: 34, 3: 38, 4: 36}
EASIER = {1: 5, 2: 6, 3: 7, 4: 7}

# where people stand behind the counter, and the line Thor runs along
BEHIND = 192
LINE = 262
PLACES = (126, 254, 386, 514)
CRATES = 8
MOST = 4
# he can hand something to whoever is this close
REACH = 56


def this_year(name, level):
    """The same painting later in the day, like market-3."""
    return name if level == 1 else "%s-%d" % (name, level)


def count(good, n):
    return ONE[good] if n == 1 else NUMBERS[n] + " " + MANY[good]


def face(name):
    """The last six people have the same faces as the first six, in other clothes."""
    return PEOPLE.index(name) % 6


def cap(text):
    return text[0].upper() + text[1:]


def how_many(good, n):
    """Only the number, for when they've said what it is already: una, uno, dos."""
    return NUMBERS[n] if n > 1 or not ONE[good].startswith("una ") else "una"


class Market(Game):
    title = "The market"
    how = "You run the market while your teacher is gone. Read what people want in Spanish and make as many of them happy as you can."
    controls = [("left right", "run"), ("space", "pick up"), ("up", "hand over"), ("click", "on a thing or a person, he runs there and does it")]
    arrows_by = "click"
    bounds = (24, LINE, 616, LINE)
    goals = GOALS
    first_star = EASIER_GOALS
    sign = "left"

    def __init__(self, level=1, **more):
        super().__init__(level, **more)
        self.scene = this_year("market", level)
        self.need = NEED[level]

    def _easier(self, lost):
        Game._easier(self, lost)
        self.need = (enough(self.level, lost),) + NEED[self.level][1:]

    def start(self):
        # drawn right after the people, so it hides their feet
        Actor(this_year("counter", self.level), 320, BEHIND + 1, z=BEHIND - 239, shadow=False)
        self.thor = self.player(320, LINE, speed=235)
        self.fill_the_crates()
        self.next = []
        self.sold_out = []
        self.crates = {}
        for i, good in enumerate(self.goods):
            self.crates[good] = Actor("crate-" + good, 44 + 79 * i, 302, good=good)
        self.places = [None] * len(PLACES)
        self.crowd = shuffled(PEOPLE[:6]) + shuffled(PEOPLE[6:])
        self.asked = 0
        # the people who got the right thing, how many of them are still happy with him, and how many it were in a row
        self.fans = []
        self.happy = 0
        self.row = 0
        self.mistakes = 0
        self.gave_up = 0
        self.heard = set()
        self.knew = set()
        self.part = 0
        self.total = None
        self.rush = False
        self.party = False
        self.closed = False
        # how long he has done nothing, who hopped because of that, and how often he did each thing
        self.still = 0
        self.nudged = None
        self.handed = 0
        self.picked = 0
        self.learning = False
        # who runs through the market, what hangs from the sky, and until when a sign is up
        self.cat = self.bird = self.star = None
        # the way he runs from the gull, so the arrow doesn't turn around in the middle
        self.flee = None
        self.busy_till = 0
        # how many lines there were at the top, so an old one never takes a newer one away
        self.lines = 0
        # the key he needs next. it hangs next to him, because over his head there's what he carries
        self.tip = KeyPlate(None, "", self.thor, 82, 53)
        # so the engine doesn't show a second space key at the crate
        self._uses = 3
        self.goal(0, self.need[0])

    def fill_the_crates(self):
        """The new words of this year, and old ones for the other crates."""
        new = list(NEW[self.level])
        old = [good for year in NEW if year < self.level for good in NEW[year]]
        if self.level > 1:
            # an apple and a tomato look too much alike to be out together
            old.remove("apple" if self.level == 2 else random.choice(["apple", "tomato"]))
        # two of the new ones only come with the delivery
        fresh = 2 if self.level == 3 else len(new)
        old = shuffled(old)
        self.goods = shuffled(new[:fresh] + old[:CRATES - fresh])
        self.missing = new[fresh:] or old[CRATES - fresh:]

    def demo(self):
        """Behind the start card he waits in the middle for the first one, because the card covers the left side."""
        yield self.until(lambda: self._aimed)
        yield from Game.demo(self)

    def play(self):
        # the first one wants something a few steps away, and waits as long as it takes
        self.run(self.visit({self.goods[random.choice([4, 5, 6] if self._acting else [1, 2, 6])]: 1}))
        yield self.until(lambda: self.thor.carrying, 40)
        # the next one is there by the time the first one has it
        self.run(self.visitors())
        yield self.until(lambda: self.fans, 12)
        self.stock()
        parts = PARTS[self.level]
        self.clock = self.total = parts[0][0]
        yield self.until(lambda: self.clock <= parts[1][0])
        self.part = 1
        if self.level == 1:
            self.tell("¡Uno, dos, tres!", "Some people want more than one now.")
        elif self.level == 2:
            self.tell("¡Eso no!", "Some people also say what they don't want.")
        elif self.level == 3:
            self.run(self.gull())
        else:
            self.tell("¿Hay o no hay?", "Si hay means if you have it. Check your crates.", 5)
            self.after(14, lambda: self.run(self.lights_out()))
        yield self.until(lambda: self.clock <= parts[2][0])
        self.part = 2
        if self.level == 1:
            self.run(self.thief())
        elif self.level == 2:
            yield from self.pinata()
        elif self.level == 3:
            self.run(self.delivery())
        else:
            self.tell("¡Mejor no!", "Some people change their minds while you run. Read again.")
        yield self.until(lambda: self.clock <= RUSH)
        self.rush = True
        self.tell("¡Vamos! Only %d seconds left." % RUSH)
        yield self.until(lambda: self.closed)
        self.point()
        self.tip.show()
        self.me = None
        # somebody he just served is still saying thanks where the big words go
        for who in self.places:
            if who and not who.wants:
                who.hush()
        yield self.banner("¡Cerrado!", "The market is closed.", 1.2)
        yield from self.goodbye()
        if self.fans:
            self.finish("You made %s happy" % ("1 person" if self.happy == 1 else "%d people" % self.happy), self.next_time())
        else:
            self.finish("Nobody got any food", "They all went home hungry, but they'll come back tomorrow.")

    def next_time(self):
        """How close it was, and what helps the most."""
        more = [n - self.happy for i, n in enumerate(self.need) if i + 1 not in self._done]
        if not more:
            return "You knew %d words without any help." % len(self.knew) if len(self.knew) > 1 else "They all want to come back tomorrow."
        close = "%d more for the next star, so " % more[0]
        if self.mistakes > 2 and self.mistakes >= self.gave_up:
            return close + "read to the end before you run."
        if self.gave_up > 2:
            return close + "start with whoever has the shortest bar."
        return close + "read what the next one wants while you're still running."

    def time_up(self):
        self.closed = True

    def call(self, text=None, sub=None, seconds=None, over=None):
        self.lines += 1
        super().call(text, sub, seconds, over)

    def tell(self, text, sub=None, seconds=4, stays=None):
        """Puts a line at the top. Nobody new says anything long for that many seconds, and a little later it's gone."""
        stays = stays or seconds + 2
        self.call(text, sub, stays)
        self.busy_till = self.time + seconds
        self.after(stays, self.untell, self.lines)

    def untell(self, line):
        """Takes a line away, but never a newer one."""
        if line == self.lines:
            self.call()

    def stock(self):
        """Lets him take things out of all the crates."""
        for crate in self.crates.values():
            if not crate.clicks:
                self.spot(crate, self.take, stand=(0, LINE - 302))

    # ---- who comes when. somebody who's behind gets it a little easier, somebody who's far ahead a little harder, and nobody says so

    def behind(self):
        return self.total and self.happy < self.need[1] * (1 - self.clock / self.total) - 1

    def ahead(self):
        return self.total and self.happy > self.need[2] * (1 - self.clock / self.total) + 1

    def visitors(self):
        """Sends the next person as soon as there's room."""
        while not self.closed:
            left, at_once, most, both = PARTS[self.level][self.part]
            here = len([p for p in self.places if p])
            if self.party or here >= (len(PLACES) if self.rush else at_once) or not self.room():
                yield
                continue
            if self.rush:
                most, both = 1 if self.level == 1 else 2, 0
            if self.lost_rounds and not self.rush:
                at_once = min(at_once, 2)
            if self.behind():
                most, both = max(1, most - 1), both / 2
            elif self.ahead() and most > 1:
                most, both = min(MOST, most + 1), both * 1.5
            place = random.choice(self.room())
            goods = self.deal(2 if chance(both) else 1, PLACES[place])
            self.run(self.visit({good: random.randint(1, 2 if len(goods) > 1 else most) for good in goods}, place))
            yield 0.3 if self.rush or here == 0 else 0.9 + random.random() * 0.8

    def room(self):
        """The places at the counter with nobody in them. The start sign covers the left ones."""
        return [i for i, p in enumerate(self.places) if not p and (i > 1 or not self._acting)]

    def deal(self, n, x):
        """The next goods somebody asks for. Everything comes up once before anything comes up again,
        and two people never want the same thing at once."""
        taken = [g for p in self.places if p for g in p.wants] + self.sold_out + (self.goods[:3] if self._acting else [])
        free = [g for g in self.next if g not in taken]
        if len(free) < n:
            self.next = pick(self.goods, CRATES)
            free = [g for g in self.next if g not in taken]
        if self.behind():
            # something that's close to where they stand
            free.sort(key=lambda g: abs(self.crates[g].x - x))
        for good in free[:n]:
            self.next.remove(good)
        return free[:n]

    # ---- the people

    def visit(self, wants, place=2):
        first = self.asked == 0
        self.asked += 1
        x = PLACES[place]
        away = -40 if x < 320 else 680
        # nobody comes while somebody with the same face is still here
        here = [face(p.picture) for p in self.places if p]
        name = [n for n in self.crowd if face(n) not in here][0]
        self.crowd.remove(name)
        self.crowd.append(name)
        who = Actor(name, away, BEHIND, speed=300, shadow=False, wants=wants, waited=0, looks=0, shown=False, easy=False, changed=False)
        # they give him a second chance, but later on not to somebody who only guesses
        who.chances = 2 if self.level == 1 or self.mistakes < 2 + len(self.fans) / 2 else 1
        self.places[place] = who
        yield who.go_to(x, BEHIND)
        who.face = "south"
        if not first:
            # nobody asks for anything before the first one has got theirs
            yield self.until(lambda: self.total)
        # a word comes with its picture the first time he hears it, and when the year is about whole sentences the first ones do
        new = [w for g, n in wants.items() for w in (g, n) if w not in self.heard and w != 1]
        self.heard.update(new)
        early = self.asked < (4 if self.level < 4 else 5) + 2 * min(2, self.lost_rounds)
        who.shown = first or (bool(new) if self.level < 3 else early)
        who.words = self.words_for(wants, first or self.level == 4 and self.asked < 4)
        if len(who.words) > 22:
            # it would end up behind the sign
            yield self.until(lambda: self.time >= self.busy_till)
        who.bar = 1
        self.ask(who)
        self.spot(who, self.offer, stand=(0, LINE - BEHIND), space=False)
        if first:
            self.run(self.lesson(who))
        slower = min(3, self.lost_rounds)
        patience = PATIENCE[self.level] * (1.3 if self.behind() else 1) * (1 + 0.15 * slower)
        soon = EASIER[self.level] * (1 - 0.2 * slower)
        while who.wants and who.waited < patience and not self.closed:
            yield
            if self.time < who.looks:
                # they're looking at what he brought
                continue
            if not who.chances:
                break
            if who.bar is None:
                who.shown = True
                self.ask(who)
            who.bar = clamp(1 - who.waited / patience, 0, 1)
            if first or not who.wants or self.party:
                continue
            was = who.waited
            who.waited += self.dt
            if who.waited > soon * (0.7 if self.behind() else 1) and not who.easy:
                self.easier(who)
            if who.waited > patience - 8 and int(who.waited * 1.5) != int(was * 1.5):
                who.hop(7)
        self.no_spot(who)
        who.bar = None
        if not who.wants:
            self.thanks(who)
            yield 0.7
        elif self.closed and who.chances:
            who.say("¡Adiós!", None)
        else:
            self.lose(who)
            yield 1.3
        self.places[place] = None
        if not self.closed:
            who.hush()
        who.face = None
        yield who.go_to(away, BEHIND)
        for thing in who.drop():
            thing.remove()
        who.remove()

    def words_for(self, wants, first=False):
        both = " y ".join(count(g, n) for g, n in wants.items())
        good = list(wants)[0]
        n = wants[good]
        other = random.choice([g for g in self.goods if g not in wants])
        if self.level == 1 or self.rush:
            return both
        if self.level == 2:
            if self.part == 1:
                return random.choice(["No quiero %s. Quiero %s." % (MANY[other], both),
                                      "Quiero %s, pero no quiero %s." % (both, MANY[other])])
            return random.choice(["Quiero %s, por favor.", "Necesito %s.", "¿Me da %s?", "Busco %s."]) % both
        if first:
            return "Quiero %s, por favor." % both
        if self.level == 3:
            return CLUE[good] + ("" if n == 1 else " Quiero %s." % NUMBERS[n])
        if self.behind() and chance(0.8):
            return "Quiero %s, por favor." % both
        if self.part == 1 or (self.part == 2 and chance(0.4)):
            missing = random.choice(self.missing)
            there, then = (good, missing) if chance(0.5) else (missing, good)
            return "Si hay %s, quiero %s. Si no, %s." % (MANY[there], how_many(there, n), count(then, n))
        if n > 1 and chance(0.5):
            return "Quería %s, pero mejor %s." % (count(good, 5 - n if n < 4 else 2), NUMBERS[n])
        return "Iba a comprar %s, pero prefiero %s." % (MANY[other], both)

    def short(self, who):
        """Only what they want, without the rest of the sentence."""
        return " y ".join(count(g, n) for g, n in who.wants.items())

    def ask(self, who):
        """Puts what they say over their head, and the picture with it when they show one."""
        if self.party:
            return
        # with a picture over it a long sentence has to be smaller, or it reaches the signs at the top
        big = len(who.words) < (40 if who.shown else 46)
        if who.shown:
            # of two things it's the one he hasn't got yet
            carried = [t.good for t in self.thor.carrying]
            good = ([g for g, n in who.wants.items() if carried.count(g) < n] or list(who.wants))[0]
            who.say(who.words, None, good, who.wants[good], big=big)
        else:
            who.say(who.words, None, big=big)

    def easier(self, who):
        """They show a picture of it, and say only the words that matter."""
        who.easy = who.shown = True
        who.words = self.short(who) if self.level == 1 else cap(self.short(who))
        self.ask(who)
        who.hop(8)

    def thanks(self, who):
        """They got the right thing."""
        self.happy += 1
        self.row += 1
        self.fans.append(who.picture)
        words = PRAISE.get(self.row, "¡Gracias!")
        if self.level == 3 and not self.rush and len(who.got) < 14:
            # in the third year they say the word he had to find
            words = "¡Sí, %s!" % who.got
        who.say(words, None, big=not self.closed)
        who.hop(14)
        self.float("+1", (who.x + 46, who.y - 60), "good")
        self.burst("hearts", who, 5)
        self.sound("right")
        if self.row in PRAISE:
            self.burst("confetti", (who.x, BEHIND - 70), 20)
        self.show_goal()

    def lose(self, who):
        """They got the wrong thing or couldn't wait any longer. Before they go they show him what it was."""
        self.row = 0
        if who.chances:
            self.gave_up += 1
            self.bad(who)
            self.tell("They waited too long.", seconds=3)
        else:
            self.happy = max(0, self.happy - 1)
            self.tell("Wrong food again. That costs you one.", seconds=3)
            self.float("-1", (who.x + 46, who.y - 60), "bad")
            self.show_goal()
        who.shown = True
        who.words = "¡%s!" % cap(self.short(who))
        self.ask(who)

    def show_goal(self):
        # not only when it's exactly that many, because the cat counts too
        for i, n in enumerate(self.need):
            if self.happy >= n:
                self.earn(i + 1)
        more = [n for i, n in enumerate(self.need) if i + 1 not in self._done]
        self.goal(min(self.happy, self.need[-1]), more[0] if more else self.need[-1])

    def goodbye(self):
        """The people he made happy come back to say goodbye."""
        if not self.fans:
            who = Actor(self.crowd[0], -40, BEHIND, speed=300, shadow=False)
            yield who.go_to(PLACES[1], BEHIND)
            who.face = "south"
            who.say("¡Tengo hambre!", None, big=True)
            yield 2.5
            return
        if self.level == 4:
            self.run(self.fireworks())
        crowd = []
        last = []
        for name in self.fans:
            last = [n for n in last if face(n) != face(name)] + [name]
        words = shuffled(["¡Gracias!", "¡Adiós!", "¡Hasta luego!", "¡Hasta mañana!"])
        for x, name in zip(PLACES, pick(last, 4)):
            who = Actor(name, -40 if x < 320 else 680, BEHIND, speed=300, shadow=False)
            who.go_to(x, BEHIND)
            crowd.append(who)
        yield self.until(lambda: not any(w._trip for w in crowd))
        for who in crowd:
            who.face = "south"
            who.say(words.pop(), None)
            self.every(0.45, who.hop, 12)
        yield 2 if self.level == 4 else 0.4

    def lesson(self, who):
        """The first one shows how it works, and only the right crate is open, so nothing can go wrong.
        An arrow hangs over what to get, whoever wants it lights up, and the key for it is next to him."""
        crate = self.crates[list(who.wants)[0]]
        self.spot(crate, self.take, stand=(0, LINE - 302))
        self.learning = True
        self.call("Bring them what they ask for.")
        self.point(crate)
        has = False
        while who.wants:
            if self._aimed is crate and abs(crate.x - self.thor.x) < 60 and not self._acting:
                # he's there, and the arrow would hang in front of his key
                self.point()
            if self.thor.carrying and not has:
                has = True
                who.hop(10)
                if self._acting:
                    # behind the start sign he goes wherever the arrow is
                    self.point(who)
            yield
        self.learning = False
        self.point()
        self.call()

    # ---- what Thor does

    def update(self, dt):
        """Lights up who he can hand something to, and helps when he does nothing for a while."""
        thor = self.thor
        who = self.in_front() if self.me and thor.carrying else None
        for p in self.places:
            if p:
                p.lit = p is who or p in self._queue or bool(self.learning and thor.carrying)
        self.still += dt
        if self.arrows != (0, 0) or thor._trip or self._queue or self.party or not self.me:
            self.still = 0
        if self.still < 3:
            self.nudged = None
        elif not self.nudged and not self.learning:
            waiting = [p for p in self.places if p and p.bar is not None]
            if waiting:
                self.nudged = min(waiting, key=lambda p: p.bar)
                if self.nudged.shown:
                    self.nudged.hop(10)
                else:
                    self.easier(self.nudged)
        key = self.next_key()
        if key and self._mousy and not self._acting:
            # a click takes him there and does it, so an arrow key would only confuse him. once he has clicked, he's on his way
            key = () if self._queue else ("click", key[1])
        side = -1 if thor.x > 490 else 1
        if self.cat:
            # never over the cat, and when there's no room on the other side the arrow over him is enough
            away = 1 if self.cat.x < thor.x else -1
            if 150 < thor.x < 490 or away == side:
                side = away
            elif abs(self.cat.x - thor.x) < 160:
                key = ()
        self.tip.aside = 82 * side, 53
        self.tip.show(*key)

    def toward(self, thing, word, near=12):
        """The arrow key that gets him there."""
        way = thing.x - self.thor.x
        return ("right" if way > 0 else "left", word) if abs(way) > near else ()

    def next_key(self):
        """The key he needs now and what it does. Once he has done it a few times it only comes back when he stands around."""
        thor = self.thor
        if not self.me:
            return ()
        if self.star:
            return ("space", "Hit it") if self.at is self.star else self.toward(self.star, "Go there")
        if self.party:
            return ()
        if self.cat:
            return self.toward(self.cat, "Catch him")
        lost = self.still > 2
        help = self.learning or lost
        crate = self.at if self.at in self.crates.values() else None
        waiting = [p for p in self.places if p and p.bar is not None and p.wants]
        carried = [t.good for t in thor.carrying]
        # whoever wants what he has, and what's missing for them
        whose = [p for p in waiting if all(g in p.wants for g in carried)] if carried else []
        if self.bird and carried and 0 < self.bird.x < 640:
            return self.away(whose)
        if not whose:
            # nobody wants what he has, or he has nothing, so he goes and gets what somebody shows him
            help = help or bool(carried)
            carried = []
            whose = [p for p in waiting if p.shown]
        whose = min(whose, key=lambda p: p.bar) if whose else None
        missing = [g for g, n in whose.wants.items() if carried.count(g) < n and g in self.crates] if whose and whose.shown else []
        if carried:
            if missing and crate and crate.good in missing:
                return ("space", "One more" if crate.good in carried else "Pick up")
            who = self.in_front()
            if who and all(g in who.wants for g in carried) and (help or self.handed < 4):
                return ("up", "Hand over")
            if missing and lost:
                return self.toward(self.crates[missing[0]], "Get it")
            return self.toward(whose, "Bring it", REACH) if whose and (help or self.handed < 3) else ()
        if crate and (help or self.picked < 4) and any(p.shown and crate.good in p.wants for p in waiting):
            return ("space", "Pick up")
        who = self.in_front()
        if who and not who.shown and not thor.carrying and self.arrows == (0, 0) and self.picked:
            return ("up", "Ask")
        return self.toward(self.crates[missing[0]], "Get it") if missing and (help or self.picked < 3) else ()

    def away(self, whose):
        """What saves his food from the gull. Handing it over does, and so does running, to whoever wants it when he knows who."""
        x = self.thor.x
        who = self.in_front()
        if who in whose:
            return ("up", "Hand over")
        if not self.flee:
            shown = [p for p in whose if p.shown]
            self.flee = "left" if (shown[0].x if shown else 320) < x else "right"
        # he only turns around where the market ends
        if x < 50:
            self.flee = "right"
        elif x > 590:
            self.flee = "left"
        return (self.flee, "Run away")

    def in_front(self):
        """Who he could hand something to from here."""
        near = [p for p in self.places if p and p.bar is not None and p.wants and abs(p.x - self.thor.x) < REACH]
        return min(near, key=lambda p: abs(p.x - self.thor.x)) if near else None

    def press(self, key):
        self.still = 0
        if key == "up" and self.me:
            who = self.in_front()
            if who:
                self.offer(who)

    def take(self, crate):
        """He carries things for one person at a time, so whatever nobody wants together with this goes back."""
        self.still = 0
        thor = self.thor
        for thing in list(thor.carrying):
            if thing.good != crate.good and not [p for p in self.places if p and thing.good in p.wants and crate.good in p.wants]:
                self.run(self.fly_home(thor.drop(thing)[0]))
        if len(thor.carrying) >= MOST:
            crate.wiggle()
            return
        crate.pop(1.1)
        self.picked += 1
        thor.lift(Actor(crate.good, crate.x, crate.y, z=30, good=crate.good))
        self.sound("pick")
        for who in self.places:
            if who and who.shown and who.bar is not None and len(who.wants) > 1:
                self.ask(who)
        if self.level == 4 and self.part == 2 and not self.rush:
            for who in self.places:
                if who and crate.good in who.wants and not who.changed:
                    who.changed = True
                    if chance(0.4) and not self.behind():
                        self.run(self.new_mind(who))

    def offer(self, who):
        """Puts what he carries on the counter. With nothing in his hands they show him a picture of it."""
        self.still = 0
        if who.bar is None or not who.wants:
            return
        carried = list(self.thor.carrying)
        if not carried:
            self.easier(who)
            return
        self.handed += 1
        wrong = [t.good for t in carried if t.good not in who.wants]
        if wrong:
            self.no_thanks(who, wrong[0], wrong.count(wrong[0]))
            return
        who.got = self.short(who)
        for thing in carried:
            self.thor.drop(thing)
            if thing.good in who.wants:
                who.wants[thing.good] -= 1
                if not who.wants[thing.good]:
                    del who.wants[thing.good]
                    if not who.shown and not who.easy:
                        self.knew.add(thing.good)
                self.run(self.over_the_counter(thing, who))
            else:
                # one too many
                self.run(self.fly_home(thing))
        self.sound("drop")
        if who.wants:
            left = self.short(who)
            who.words = cap(left) if self.level == 1 or self.rush else ("Falta %s." if sum(who.wants.values()) == 1 else "Faltan %s.") % left
            self.ask(who)

    def no_thanks(self, who, good, n):
        """They ask if that's supposed to be it, and everything goes back. In the later years they leave right after that."""
        for thing in self.thor.drop():
            self.run(self.fly_home(thing))
        self.mistakes += 1
        self.row = 0
        who.chances -= 1
        who.waited += PATIENCE[self.level] * 0.3
        who.bar = None
        who.looks = self.time + 1.1
        self.bad(who)
        who.say("¿%s?" % cap(count(good, n)), None, good, n, big=True)

    def over_the_counter(self, thing, who):
        yield thing.toss(who.x, BEHIND, 0.2, 20, 64 + 14 * len(who.carrying))
        if who.gone:
            thing.remove()
        else:
            who.lift(thing)

    def fly_home(self, thing):
        crate = self.crates.get(thing.good)
        if crate:
            yield thing.toss(crate.x, crate.y, 0.5, 50, 24)
            crate.pop(1.1)
        thing.remove()

    # ---- year one: the cat

    def thief(self):
        """A cat takes a fish and runs, and whoever catches him made the whole market laugh."""
        crate = self.crates["fish"]
        thor = self.thor
        way = 1 if crate.x > 320 else -1
        cat = Actor("cat-right" if way > 0 else "cat-left", 320 - 344 * way, LINE + 1, hops=True)
        self.tell("¡El gato!", "A cat takes a fish. Run into him to get it back.", stays=10)
        line = self.lines
        self.sound("pop")
        while (crate.x - cat.x) * way > 3:
            cat.x += 230 * way * self.dt
            yield
        crate.pop(1.2)
        cat.lift(Actor("fish", crate.x, crate.y, z=30, good="fish"))
        self.sound("pick")
        cat.say("¡Miau!", 1.5, big=True)
        self.point(cat)
        self.cat = cat
        way = -1 if thor.x > cat.x else 1
        till = self.time + 8
        while self.time < till and not cat.near(thor, 30):
            cat.x += 165 * way * self.dt
            if cat.x < 30 or cat.x > 610:
                way = 1 if cat.x < 30 else -1
            elif self.still and cat.near(thor, 60):
                # he turns round before he runs into somebody who only stands there
                way = 1 if cat.x > thor.x else -1
            cat.picture = "cat-right" if way > 0 else "cat-left"
            yield
        self.point()
        self.untell(line)
        self.cat = None
        if cat.near(thor, 34):
            self.run(self.fly_home(cat.drop()[0]))
            self.happy += 1
            self.show_goal()
            self.float("+1", (cat.x, LINE - 70), "good")
            self.burst("hearts", cat, 8)
            self.sound("right")
            cat.picture = "cat-blink"
            cat.say("¡Ay!", 1.2, big=True)
            for who in self.places:
                if who and who.bar is not None:
                    who.hop(12)
                    who.waited = 0
            yield 1.2
        way = 1 if cat.x > 320 else -1
        cat.picture = "cat-right" if way > 0 else "cat-left"
        while -40 < cat.x < 680:
            cat.x += 230 * way * self.dt
            yield
        for thing in cat.drop():
            thing.remove()
        cat.remove()

    # ---- year two: the piñata

    def pinata(self):
        """It swings over the floor and four hits break it. Every candy he grabs is one more second."""
        self.party = True
        frozen = self.every(0, self.hold_clock)
        for crate in self.crates.values():
            self.no_spot(crate)
        # everybody at the counter only watches now
        for who in self.places:
            if who:
                who.hush()
        dance = self.every(0.5, self.everybody_hops)
        self.call("¡La piñata!", "Stand under it and hit it four times.")
        self.sound("whoosh")
        star = Actor("pinata", 320, LINE - 12, z=320, shadow=False, hits=0)
        self.spot(star, self.hit, reach=60, stand=(0, 12))
        self.point(star)
        self.star = star
        left = 12
        while left > 0 and star.hits < 4:
            left -= self.dt
            star.z += (70 - star.z) * 0.07
            star.x = 320 + 40 * math.sin(left * 1.6)
            star.angle = -8 * math.sin(left * 1.6)
            yield
        self.star = None
        self.point()
        self.no_spot(star)
        self.call()
        self.run(self.pull_up(star))
        if star.hits >= 4:
            bang = Actor("star", star.x, star.y, z=star.z, shadow=False)
            bang.play("burst", seconds=0.5, do=bang.remove)
            star.picture = "rope"
            # the star was 63 high, and its rope ends where it began
            star.z += 63
            self.burst("confetti", (star.x, 150), 50)
            yield from self.candy(star.x)
        self.cancel(dance)
        self.cancel(frozen)
        self.party = False
        self.stock()
        for who in self.places:
            if who and who.bar is not None:
                self.ask(who)

    def everybody_hops(self):
        for who in self.places:
            if who:
                who.hop(9)

    def hold_clock(self):
        self.clock += self.dt

    def hit(self, star):
        star.hits += 1
        star.wiggle()
        self.thor.hop(22)
        self.sound("pinata")
        self.burst("confetti", (star.x, 150), 10)

    def pull_up(self, star):
        while star.z < 340:
            star.z += 6
            yield
        star.remove()

    def candy(self, x):
        self.call("¡Dulces!", "Run over the candy. Each one is one more second.")
        pieces = [Actor("candy-" + color, x, LINE, z=90) for color in ("red", "teal", "green") * 4]
        for i, piece in enumerate(pieces):
            piece.toss(34 + 52 * i, random.randint(LINE - 4, LINE + 3), 0.5 + random.random() * 0.4, 50)
        yield 0.5
        till = self.time + 5
        while pieces and self.time < till:
            for piece in list(pieces):
                if abs(piece.x - self.thor.x) < 22:
                    pieces.remove(piece)
                    self.float("+1", piece, "good")
                    self.sound("pick")
                    self.clock += 1
                    piece.remove()
            yield
        for piece in pieces:
            piece.remove()
        self.call()

    # ---- year three: new crates

    def delivery(self):
        """Two crates are sold out, and new ones drop in with something else in them."""
        self.tell("¡Llegó más comida!", "Two crates have something new in them.")
        busy = [t.good for t in self.thor.carrying] + [g for p in self.places if p for g in p.wants]
        # nobody can ask for these two any more
        self.sold_out = pick([g for g in self.goods if g not in busy], 2)
        for old in self.sold_out:
            crate = self.crates.pop(old)
            yield crate.toss(crate.x, 390, 0.35, 30)
            crate.good = self.missing.pop()
            crate.picture = "crate-" + crate.good
            crate.y = 301
            crate.z = 240
            yield crate.toss(crate.x, 302, 0.45, 0)
            crate.pop(1.2)
            self.burst("dust", crate, 10)
            self.shake(3, 0.2)
            self.sound("drop")
            self.goods[self.goods.index(old)] = crate.good
            self.crates[crate.good] = crate
            yield 0.4
        self.next = []

    # ---- and the gull

    def gull(self):
        """Hangs over him, then dives. It gets the top thing if he hasn't moved."""
        thor = self.thor
        told = missed = False
        while not self.closed:
            yield 3 if not told else 9 + random.random() * 6
            yield self.until(lambda: thor.carrying)
            if self.rush:
                return
            if not told:
                told = True
                self.tell("¡Cuidado!", "A gull wants your food. Keep moving and it misses.")
                yield 2
            if not thor.carrying:
                continue
            self.sound("wings")
            bird = Actor("gull", random.choice([-30, 670]), 230, z=150)
            self.bird = bird
            self.flee = None
            if not missed and self.time > self.busy_till:
                # the sign comes back until he has saved his food once
                self.tell("¡Cuidado!", "The gull is back. Keep moving and it misses.", 2.5)
            flap = self.every(0.14, self.flap, bird)
            till = self.time + 2
            while self.time < till:
                bird.flip = thor.x < bird.x
                bird.toward(thor.x, thor.y, 6)
                yield
            yield bird.toss(bird.x, bird.y, 0.35, 0, 60 + 20 * len(thor.carrying))
            self.bird = None
            got = None
            if thor.carrying and thor.near(bird, 30):
                got = thor.drop(thor.carrying[-1])[0]
                self.float("¡Ay!", thor, "bad")
                self.sound("wrong")
            else:
                missed = True
            bird.glide(680 if bird.x > 320 else -40, 200, 1.1)
            while bird._trip:
                bird.z += 2
                if got:
                    got.x, got.y, got.z = bird.x, bird.y, bird.z - 18
                yield
            self.cancel(flap)
            bird.remove()
            if got:
                got.remove()

    def flap(self, bird):
        bird.picture = "gull-flap" if bird.picture == "gull" else "gull"

    # ---- year four: the lights go out, they change their minds, and the night ends with fireworks

    def lights_out(self):
        """For a while he only sees what's close to him."""
        if self.closed or self.rush:
            return
        self.tell("¡Se fue la luz!", "The lights went out. Walk along the crates to see them.", stays=9)
        self.sound("breaker")
        dark = Actor("blackout", 320, 600, layer="front", shadow=False)
        till = self.time + 9
        while self.time < till and not self.closed:
            dark.x, dark.y = self.thor.x, self.thor.y + 352
            yield
        dark.remove()
        self.sound("breaker")
        if not self.closed:
            self.tell("¡Volvió la luz!", "The lights are back on.", 2.5)

    def new_mind(self, who):
        """He has it in his hands already, and now they want something else."""
        yield 0.3
        if who.bar is None or not who.wants:
            return
        n = random.randint(1, 2)
        who.wants = {self.deal(1, who.x)[0]: n}
        who.words = "¡No, espera! Mejor %s." % self.short(who)
        who.shown = who.easy = False
        who.waited = 0
        self.ask(who)
        who.hop(14)
        self.sound("pop")

    def fireworks(self):
        while True:
            self.run(self.firework(random.choice(["gold", "pink", "teal"]), random.randint(205, 390), random.randint(110, 124)))
            yield 0.3

    def firework(self, color, x, y):
        self.sound("pop")
        burst = Actor(color + "-1", x, y, layer="floor", shadow=False)
        for n in range(2, 9):
            yield 0.09
            burst.picture = "%s-%d" % (color, n)
        burst.remove()
