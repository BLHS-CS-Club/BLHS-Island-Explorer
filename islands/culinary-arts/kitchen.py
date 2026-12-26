"""The kitchen. People order at the food window, and Thor makes it and brings it to them."""
import random

from days import DAYS, SECONDS, catch, closing_time, crash, holiday, throw_toast
from guests import JUDGES, STUDENTS, can_have, free, guest, hands, send_in
from menu import DISHES, PLAIN, WORKTOP
from minigame import Actor, Game, Words, chance, people

COOKS = [("cook", 130), ("cook-knit-hat", 510)]        # and where they stand in the beginning
people([name for name, x in COOKS])
LINE, HOOD, WINDOW = 262, 52, 170                      # where Thor runs, and where the food window behind him begins and ends
STACK = 8                                              # it's on the wall: stacks of 8


class Kitchen(Game):
    title = {1: "The food window", 2: "The Holiday Bazaar", 3: "Coastal Comfort", 4: "You run the kitchen"}
    how = {1: "You cook at the food window. Make what people want, take it when it flashes, and feed as many as you can.",
           2: "You make breakfast for the Holiday Bazaar. Take it off when it flashes, or it burns. Feed as many as you can.",
           3: "You cook for the judges at the state contest. Everybody gets the fish, then the ribs, then the cheesecake.",
           4: "You run the kitchen. Send your two cooks to the pans, bring people their food, and wipe the pans after."}
    jobs = {1: "Feed everybody before the bell rings", 2: "Make breakfast for everybody", 3: "Fish, then ribs, then cheesecake",
            4: "Send your cooks and feed everybody"}
    controls = [("left right", "run"), ("space", "cook"), ("click", "does both")]
    goals = {1: (250, 420, 640), 2: (180, 380, 740), 3: (220, 560, 1000), 4: (250, 540, 880)}
    scene = "stage"
    painted = [("hood", 0, 0, 640, HOOD), ("stairs", 14, HOOD, 66, 118), ("menu board", 87, 72, 76, 53), ("panther wall", 184, 66, 216, 82),
               ("glass doors", 429, 82, 94, 79), ("old stage", 546, HOOD, 94, 118), ("window sill", 0, WINDOW, 640, 43), ("worktop", 0, 281, 640, 61)]
    windows = [(0, HOOD, 640, WINDOW - HOOD)]
    moves = [("hang", 570, 56, 70, 106), ("dust", 380, 90, 170, 160)]
    bounds = (24, LINE, 616, LINE)

    def start(self):
        # the clock and the news hang in the middle, and the points float up next to it. what people want hangs under all of this
        self.signs = [Words("BLHS", 486, 34, size=2), Words("Culinary Arts", 486, 43), Words("BUILD THE HILL", 125, 88, layer="behind"),
                      Words("CHAIRS IN STACKS OF 8", 476, 68, plate=True, layer="behind")]
        self.thor = self.player(320, LINE, speed=250)
        self.cooks = [Actor(name, x, LINE - 8, speed=240, stove=None, place=x) for name, x in COOKS if self.level == 4]
        self.stoves, self.guests, self.here, self.fed, self.mistakes = [], [], [], [], []
        self.served = self.last = self.quiet = 0    # how many plates people have, and when he last did something useful
        self.job, self.busy = (None, None), 0               # what the line on top says when there's no news, and how long the news stays
        self.arrow, self.closing, self.dark, self.line = None, False, False, JUDGES if self.level == 3 else STUDENTS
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
            job = ("Now bring it to the window", None) if self.thor.carrying else ("Make what's in the bubble", None)
        else:
            fed, who = len(self.fed), "judge" if self.level == 3 else "person" if len(self.fed) == 1 else "people"
            job = ("Make one of everything for {host}" if self.closing else self.jobs[self.level],
                   "%d %s fed" % (fed, who + "s" if who == "judge" and fed != 1 else who))
        if job != self.job:
            self.job = job
            self.call(*job)

    def update(self, dt):
        self.thor.speed = 250 if any(self.arrows) else 375    # nobody has to stop him when a click sends him somewhere
        if self.time > self.busy:
            self.say_job()
        thing = self.me and self.next_thing()          # nothing burns anymore once we're closed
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
        # the arrow stays until the first one is happy. After that it only comes when he's been stuck for four seconds
        thing = None if self.fed and self.time - self.last < 4 else thing
        if thing is not self.arrow:
            self.arrow = thing
            self.point(thing)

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
        done = [s for s in self.stoves if s.picture == "mess" or s.picture == s.dish and s.dish not in held and (s.dish in wanted or s.good < 99)]
        todo = [s for s in self.stoves if wanted.count(s.dish) > soon.count(s.dish) and (s.by_hand or s.picture == s.empty)]
        return (done + todo + [None])[0]

    def put(self, row):
        """One more thing on the worktop: where it stands, what it looks like, and what he makes with it."""
        x, picture, dish = row.split()
        s = Actor(picture, int(x), 302, shadow=False, empty=picture, dish=dish, raw="raw_" + dish, **dict(PLAIN, **DISHES[dish]))
        self.fill(s, picture)
        self.stoves.append(self.spot(s, self.use, stand=(0, LINE - 302), room=(30, 4, 40), space=self.served > 0))
        return s

    def use(self, s):
        """Space next to something on the worktop, or a click on it."""
        s.pop(1.1)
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
                self.float("Watch your fingers", (s.x + 70, 240), "bad")
        elif self.fed and 0.6 < s.cooked < s.seconds - 0.4:
            self.waste(s, "It wasn't done yet", "Wait till it flashes.", 8)    # more than for burning it, so nobody just keeps pressing space

    def fill(self, s, picture):
        """It's an empty pan, or one with raw food in it, or the finished dish, or a mess."""
        s.picture, s.cooked, s.bar = picture, 0, None

    def cook(self, s, dt):
        """The bar fills up while it cooks, and runs out while it's still good. After that it burns."""
        s.cooked += dt * (self.speed if s.picture == s.raw and not s.by_hand else 0.5 if self.ahead() < 0 and not s.by_hand else 1)
        if chance(dt * 3):
            self.burst("smoke", (s.x, 288), 1)
        s.bar = 1 - s.cooked / s.good if s.picture == s.dish else s.cooked / s.seconds
        if s.bar <= 0:
            self.waste(s, "It burned", "Take it off right when it flashes.")
        elif s.bar >= 1 and s.picture == s.raw:
            self.fill(s, s.dish)
            s.flash()
            self.sound("chime")

    def waste(self, s, why, tip, points=5):
        """That goes in the garbage, and food costs money."""
        self.lose(points, s, why, tip)
        self.burst("smoke", s)
        self.fill(s, "mess" if self.cooks else s.empty)

    def lose(self, points, who, why, tip):
        """The tip for what went wrong most often is on the card at the end."""
        self.bad(who)
        self.float(("%s -%d" % (why, points)).strip(), (who.x + (70 if who.x < 320 else -70), 240) if who is self.thor else who, "bad")
        self.score = max(0, self.score - points)
        self.mistakes.append(tip)

    def take(self, s):
        """All of it goes on his head. In year 4 somebody has to wipe the pan after that."""
        self.fill(s, "mess" if self.cooks else s.empty)
        for i in range(s.plates):
            self.thor.lift(Actor(s.dish, s.x, 302, z=40, since=self.time, says=s.says))
        self.sound("pick")

    def send_cook(self, s):
        """The one who's been in the same place the longest comes over, to the side of the pan where nobody else is."""
        cook = self.cooks.pop(0)
        others = [self.thor.x] + [other.place for other in self.cooks]
        sides = sorted([s.x - 46, s.x + 46], key=lambda x: abs(x - cook.x))
        cook.stove, cook.place = s, max(sides, key=lambda x: min([abs(x - other) for other in others]))
        cook.go_to(cook.place, cook.y)
        self.cooks.append(cook)
