"""The kitchen. People order at the food window, and Thor makes it and brings it to them."""
import random

from days import DAYS, SECONDS, catch, closing_time, crash, holiday, throw_toast
from guests import JUDGES, STUDENTS, can_have, free, guest, hands, send_in
from menu import DISHES, PLAIN, WORKTOP
from minigame import Actor, Box, Game, KeyPlate, Words, chance, clamp, people

COOKS = [("cook", 130), ("cook-knit-hat", 510)]        # and where they stand in the beginning
people([name for name, x in COOKS])
LINE, HOOD, WINDOW = 262, 52, 170                      # where Thor runs, and where the food window behind him begins and ends
STACK = 8                                              # it's on the wall: stacks of 8


class Kitchen(Game):
    title = {1: "The food window", 2: "The Holiday Bazaar", 3: "Coastal Comfort", 4: "You run the kitchen"}
    how = {1: "You cook at the food window. Make what's in the bubbles, take it when it flashes, and bring it over.",
           2: "You make breakfast for the Holiday Bazaar. Take the food when it flashes, or it burns.",
           3: "You cook for the judges at the state contest. The bubble shows what each judge wants next.",
           4: "Send your two cooks to the pans, bring people the food, and wipe every pan after."}
    jobs = {1: "Feed everybody before the bell rings", 2: "Make breakfast for everybody", 3: "Give each judge what's in the bubble",
            4: "Send your cooks and feed everybody"}
    controls = {1: [("left right", "run"), ("space", "cook it, take it"), ("click", "on a thing, he runs there and does the rest")],
                4: [("left right", "run"), ("space", "send a cook, take it, wipe"), ("click", "on a thing, he runs there and does the rest")]}
    goals = {1: (260, 540, 760), 2: (320, 640, 1200), 3: (450, 1000, 1700), 4: (420, 750, 1080)}
    scene = "stage"
    painted = [("hood", 0, 0, 640, HOOD), ("stairs", 14, HOOD, 66, 118), ("menu board", 87, 72, 76, 53), ("panther wall", 184, 66, 216, 82),
               ("glass doors", 429, 82, 94, 79), ("old stage", 546, HOOD, 94, 118), ("window sill", 0, WINDOW, 640, 43), ("worktop", 0, 281, 640, 61)]
    windows = [(0, HOOD, 640, WINDOW - HOOD)]
    moves = [("hang", 570, 56, 70, 106), ("dust", 380, 90, 170, 160)]
    bounds = (24, LINE, 616, LINE)

    def start(self):
        # the clock and the news hang in the middle, and the points float up next to it. what people want hangs under all of this
        self.signs = [Words("BLHS", 486, 34, size=2), Words("Culinary Arts", 486, 43), Words("BUILD THE HILL", 125, 88, layer="behind"),
                      Words("CHAIRS IN STACKS OF 8", 490, 79, plate=True, layer="behind")]
        self.thor = self.player(320, LINE, speed=250)
        self.cooks = [Actor(name, x, LINE - 8, speed=240, stove=None, place=x) for name, x in COOKS if self.level == 4]
        self.stoves, self.guests, self.here, self.fed, self.mistakes = [], [], [], [], []
        self.last_guest = None                         # the chef, once he's at the window
        self.served = self.last = self.quiet = 0    # how many plates people have, and when he last did something useful
        self.job, self.busy = (None, None), 0               # what the line on top says when there's no news, and how long the news stays
        self.thing, self.task, self.toasts, self.early = None, None, [], 0      # what he should do next, and where toast comes down
        self.tip, self.did, self._uses = KeyPlate(layer="screen"), {}, 3        # the key hangs at the pan, so the engine doesn't have to show one too
        self.told = Words("", 320, 0, size=2, plate=True, layer="screen", alpha=0, until=0)
        self.arrow, self.closing, self.closed, self.dark, self.line = None, False, False, False, JUDGES if self.level == 3 else STUDENTS
        if self.level == 2:
            holiday(self)
        for row in WORKTOP[self.level]:
            self.put(row)

    def play(self):
        """The first guest waits as long as it takes, and the clock starts with the first plate."""
        self.run(hands(self))
        self.run(guest(self, self.line, self.orders()[0], None))
        yield self.until(lambda: self.arrow)
        for s in self.stoves:
            s.space = True                             # before that nobody wants anything
        yield self.until(lambda: self.served)
        self.clock, now = SECONDS[self.level], self.run(send_in(self, 2, self.line, self.orders()))
        for left, title, sub, what in DAYS[self.level]:
            yield self.until(lambda: self.clock < left)
            self.cancel(now)
            self.news(title, sub)
            now = self.run(what(self))
        yield self.until(lambda: self.clock < 0.1 or self.closing and not self.guests)
        yield from closing_time(self)

    def news(self, title, sub):
        """It hangs under the clock, because words in the middle would cover what people want."""
        self.call(title, sub)
        self.job, self.busy = None, self.time + 5

    def say_job(self):
        """What he has to do right now, and how many people have their food."""
        if not self.me or not self.guests and (self.closing or not self.served):
            job = (None, None)
        elif not self.served:
            first = [s for s in self.stoves if self.wants_now(s.dish)]
            job = ("Now bring it to the window" if self.has_it() else "Take it now" if [s for s in first if s.picture == s.dish] else
                   "Wait till it flashes" if [s for s in first if s.picture == s.raw and not s.by_hand] else
                   "Keep chopping till it's done" if [s for s in first if s.picture == s.raw] else
                   "Send a cook to make it" if self.cooks else "Make what's in the bubble", None)
        else:
            fed, who = len(self.fed), "judge" if self.level == 3 else "person" if len(self.fed) == 1 else "people"
            job = ("Make one of everything for {host}" if self.closing else self.task or self.jobs[self.level],
                   "%d %s fed" % (fed, who + "s" if who == "judge" and fed != 1 else who))
        if job != self.job:
            self.job = job
            self.call(*job)

    def update(self, dt):
        self.thor.speed = 250 if any(self.arrows) else 375    # nobody has to stop him when a click sends him somewhere
        if self.time > self.busy:
            self.say_job()
        thing = self.thing = self.me and self.next_thing()    # nothing burns anymore once we're closed
        self.speed = 1 if thing else 3                 # with nothing else to do it cooks faster, so nobody stands around
        for s in self.stoves:
            if self.me and s.picture in (s.raw, s.dish) and not s.by_hand:
                self.cook(s, dt)
            if s.picture == "toast":
                self.run(throw_toast(self, s))
        for cook in self.cooks:
            if cook.stove and cook.stove.picture == cook.stove.empty and cook.near(cook.stove, 72):
                self.fill(cook.stove, cook.stove.raw)
        if len(self.thor.carrying) > STACK:
            self.run(crash(self))
        if self.clock and not self.closing and len(self.guests) < 3 + self.ahead() and (chance(dt / 2) or not self.guests) and free(self, self.line):
            self.run(guest(self, self.line, random.choice(self.orders()), 50))
        # the arrow stays until the first one is happy. After that it only comes when he's been stuck for a moment
        thing = None if self.fed and self.time - self.last < (4 if self.lost_rounds == 0 else 2) else thing
        thing = self.toasts[0] if self.toasts and self.me else thing
        for toast in self.toasts:
            toast.alpha = 0.9 if toast is self.toasts[0] else 0
        if self.show_key() or thing in self.toasts and abs(thing.x - self.thor.x) < 30:
            thing = None                               # he's there already, and the arrow would be in front of him
        if thing is not self.arrow:
            self.arrow = thing
            self.point(thing.mark if thing in self.toasts else thing)

    def show_key(self):
        """The key hangs at the pan he's standing at, with what it does there. Once he has done that four times it only comes when he waits."""
        s, now, word = self.at, True, None
        if self.time > self.told.until:
            self.told.alpha = 0
        # for the first plate only the pan from the bubble has a key, or it would say something else than the line on top and the arrow
        first = self.served or s in self.stoves and self.wants_now(s.dish) and not self.has_it()
        if s in self.stoves and self.me and self.told.alpha == 0 and first:
            wanted = [dish for who in self.guests if who.bubble for dish in who.wants]
            if s.picture == s.dish:
                word = "Take it"
            elif s.picture == "mess":
                word = "Wipe it"
            elif s.by_hand and (s.picture == s.raw or s.dish in wanted):
                word = "Chop" if s.dish == "ceviche" else "Stir"
            elif s.picture == s.raw and s.dish != "toast":
                word, now = "Take it", False
            elif s.picture == s.empty and s.dish in wanted and s not in [cook.stove for cook in self.cooks]:
                word = "Send a cook" if self.cooks else "Make toast" if s.dish == "toast" else "Cook"
        if word and (self.did.get(word, 0) >= 4 and self.time - self.last < 3 or self.toasts and abs(s.x - self.toasts[0].x) < 130):
            word = None                                # or the words where the toast comes down would be behind it
        self.tip.show("space" if word else None, word or "", now)
        if word:
            half = 27 + 4.3 * len(word)
            self.tip.x, self.tip.y = clamp(s.x, half + 4, 636 - half), 265
        return word

    def tell(self, text, x, y=265):
        """What went wrong, on a plate, because small words on that floor are hard to read."""
        if self.toasts:
            return
        half = 8 + 4.3 * len(text)
        self.told.text, self.told.x, self.told.y = text, clamp(x, half + 4, 636 - half), y
        self.told.alpha, self.told.until = 1, self.time + 1.6

    def wants_now(self, dish):
        """True when it's in somebody's bubble. What nobody wants yet stays warm in the pan and doesn't burn."""
        return any(who.bubble and dish in can_have(self, who) for who in self.guests)

    def has_it(self):
        """True when he carries something that somebody takes right now."""
        return any(self.wants_now(plate.picture) for plate in self.thor.carrying)

    def easier(self):
        """After a lost round people wait longer, and nothing burns that fast."""
        return 1 + 0.35 * min(self.lost_rounds, 3)

    def carry(self, plates=()):
        """Half of it in one hand and half in the other, so nobody's face is behind it."""
        for plate in plates:
            plate.shadow = False
            plate.scale = 0.65
            self.thor.carrying.append(plate)
        for i, plate in enumerate(self.thor.carrying):
            self.thor.attach(plate, -25 if i % 2 else 25, -20 - 8 * (i // 2))

    def give(self, plate):
        """He lets go of one plate."""
        self.thor.drop(plate)
        self.thor.carrying.remove(plate)
        self.carry()

    def ahead(self):
        """1 when he's on his way to three stars and -1 when it won't even be two. Then people wait longer, and nothing burns that fast."""
        done = 1 - (self.clock or 0) / SECONDS[self.level]
        return (self.score > self.goals[2] * done) - (self.score < self.goals[1] * done)

    def press(self, key):
        """Space with nothing to use next to him."""
        if key == "space":
            self.thor.hop()

    def click(self, x, y, thing):
        """The toast in the air is the only thing he doesn't have to run to."""
        if thing and self.me:
            catch(self, thing)

    def orders(self):
        """What somebody can order right now. The judges want all of it."""
        menu = [s.dish for s in self.stoves]
        return [" ".join(menu)] if self.level == 3 else menu

    def next_thing(self):
        """What somebody would do now who knows this kitchen."""
        held, wanted = [plate.picture for plate in self.thor.carrying], []
        for who in self.guests:
            if who.bubble:
                wanted += can_have(self, who)
                if [dish for dish in can_have(self, who) if dish in held]:
                    return who
        sent = [cook.stove for cook in self.cooks]
        soon = held + [s.dish for s in self.stoves for i in range(s.plates) if not s.by_hand and (s.picture == s.raw or s in sent)]
        done = [s for s in self.stoves if s.picture == s.dish and s.dish not in held and s.dish in wanted]
        dirty = sorted([s for s in self.stoves if s.picture == "mess"], key=lambda s: s.dish not in wanted)
        todo = [s for s in self.stoves if wanted.count(s.dish) > soon.count(s.dish) and (s.by_hand or s.picture == s.empty)]
        return (done + dirty + todo + [None])[0]

    def put(self, row):
        """One more thing on the worktop: where it stands, what it looks like, and what he makes with it."""
        x, picture, dish = row.split()
        s = Actor(picture, int(x), 302, shadow=False, empty=picture, dish=dish, raw="raw_" + dish, **dict(PLAIN, **DISHES[dish]))
        s.sample = [Box(s.x - 42, 298, 26, 20, "#0c1820"), Actor(dish, s.x - 42, 303, z=8, scale=0.5, shadow=False)]     # what comes out of it
        self.fill(s, picture)
        self.stoves.append(self.spot(s, self.use, stand=(0, LINE - 302), room=(30, 4, 40), space=self.served > 0))
        return s

    def use(self, s):
        """Space next to something on the worktop, or a click on it."""
        s.pop(1.1)
        if self.tip.text and self.tip.now:
            word = self.tip.text.split("] ")[-1]
            self.did[word] = self.did.get(word, 0) + 1
        self.last = self.time
        if s.picture == s.dish:
            self.take(s)
        elif s.picture == "mess":
            self.fill(s, s.empty)
            self.sound("cloth")
        elif s.picture == s.empty:
            self.send_cook(s) if self.cooks else self.fill(s, s.raw)
            self.sound("metal")
        elif s.by_hand:
            self.cook(s, 1)
            self.sound("step_wood")
            if s.dish == "ceviche" and chance(0.2):
                self.float("Watch your fingers", (s.x + 112, 240), "bad")
        elif self.early < 2 and s.cooked > 0.6:        # the first two times that's free
            self.early += 1
            self.tell("Wait till it flashes", s.x)
        elif self.fed and 0.6 < s.cooked < s.seconds - 0.4:
            self.waste(s, "It wasn't done yet", "Wait till it flashes.", 8)    # more than for burning it, so nobody just keeps pressing space

    def fill(self, s, picture):
        """It's an empty pan, or one with raw food in it, or the finished dish, or a mess."""
        s.picture, s.cooked, s.bar = picture, 0, None

    def cook(self, s, dt):
        """The bar fills up while it cooks, and runs out while it's still good. After that it burns."""
        if s.picture == s.raw:
            s.cooked += dt * (1 if s.by_hand else self.speed)
        elif self.wants_now(s.dish):
            s.cooked += dt * (0.5 if self.ahead() < 0 else 1) / self.easier()
        if chance(dt * 3):
            self.burst("smoke", (s.x, 288), 1)
        s.bar = 1 - s.cooked / s.good if s.picture == s.dish else s.cooked / s.seconds
        if s.bar <= 0:
            self.waste(s, "It burned", "Take it off right when it flashes.")
        elif s.bar >= 1 and s.picture == s.raw:
            self.fill(s, s.dish)
            s.flash()
            self.sound("pan")

    def waste(self, s, why, tip, points=5):
        """That goes in the garbage, and food costs money."""
        self.lose(points, s, why, tip)
        self.burst("smoke", s)
        self.fill(s, "mess" if self.cooks else s.empty)

    def lose(self, points, who, why, tip):
        """The tip for what went wrong most often is on the card at the end."""
        self.bad(who)
        self.tell("%s -%d" % (why, points), who.x)
        self.did = {}                                  # he sees all the keys again
        self.score = max(0, self.score - points)
        self.mistakes.append(tip)

    def take(self, s):
        """He carries all of it. In year 4 somebody has to wipe the pan after that."""
        self.fill(s, "mess" if self.cooks else s.empty)
        self.carry([Actor(s.dish, s.x, 302, since=self.time, says=s.says) for i in range(s.plates)])
        # more than anybody wants would only be in his way, so the cold ones go
        same = [plate for plate in self.thor.carrying if plate.picture == s.dish]
        most = max(3, sum(who.wants.count(s.dish) for who in self.guests))
        for plate in same[:max(0, len(same) - most)]:
            self.give(plate)
            plate.remove()
        self.sound("pick")

    def send_cook(self, s):
        """The one who's been in the same place the longest comes over, to the side of the pan where nobody else is."""
        cook = self.cooks.pop(0)
        others = [self.thor.x] + [other.place for other in self.cooks]
        sides = sorted([s.x - 46, s.x + 46], key=lambda x: abs(x - cook.x))
        cook.stove, cook.place = s, max(sides, key=lambda x: min([abs(x - other) for other in others]))
        cook.go_to(cook.place, cook.y)
        self.cooks.append(cook)
