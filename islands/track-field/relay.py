"""The 4 by 100 relay, with a heat while it's light and a final under the lights. meet is the whole game, from meet.py."""
from minigame import Actor
from runners import LANES, LINE, METER, STEP, STRIDE, steps

# how many paws everybody runs
HEAT = (5, 5, 5, 5)
FINAL = (5, 5, 5, 8)
# how many pixels the end of the final is, where everybody just runs as fast as they can
KICK = 1500
# a relay is 400 meters
FAR = 400


class Team:
    """Another school's four. One of them runs, and the others wait further down the lane."""

    def __init__(self, meet, rival, names, ends, drops=None):
        self.meet = meet
        self.rival = rival
        self.home = rival.name
        # after this many of them they drop the baton
        self.drops = drops
        self.ran = 0
        rival.name = names[0]
        rival.show("crouch", 0)
        self.waiting = [meet.athlete(name, rival.start + end - LINE, rival.y) for name, end in zip(names[1:], ends)]
        self.done = []
        self.baton = Actor("baton", rival.x, rival.y + 1, shadow=False)

    def step(self, dt):
        r = self.rival
        for one in self.done:
            one.v *= 0.94
            one.x += one.v * dt
            one.run(one.x - LINE)
            if one.v < 30:
                one.show("crouch", 0)
        if not r.out:
            self.baton.x, self.baton.z = r.hand()
            if self.waiting and r.x >= self.waiting[0].x:
                self.pass_it(self.waiting.pop(0))

    def pass_it(self, one):
        """Whoever was waiting runs on, and whoever had it slows down behind them."""
        self.ran += 1
        r = self.rival
        if self.ran == self.drops:
            r.out = True
            r.show("crouch", 1)
            one.x += 30
            self.done.append(one)
            one.v = 0
            self.baton.toss(r.x + 46, r.y + 6, 0.6, 34)
            self.baton.angle = 60
            self.meet.sound("stick")
            self.meet.float("Dropped it!", r, "bad")
            return
        r.name, one.name = one.name, r.name
        one.x = r.x - 14
        one.v = 300
        self.done.append(one)

    def go_home(self):
        self.rival.name = self.home
        for one in self.waiting + self.done:
            one.remove()
        self.baton.remove()


def line_up(meet, legs, kick, ours):
    """Puts everybody where they start and gives back the keys and how far it is. ours says who runs which part, and hero is him."""
    ends = [LINE + STRIDE * sum(legs[:n + 1]) for n in range(4)]
    keys = []
    begin = LINE
    for n, end in enumerate(ends):
        keys += steps(begin, end - (2 * STRIDE if n < 3 else 0))
        if n < 3:
            keys.append((end - STRIDE, "baton"))
        begin = end
    spots = [LINE] + [end - STRIDE - 2 * STEP for end in ends[:3]]
    runners = []
    for who, x in zip(ours, spots):
        one = meet.hero if who == "hero" else meet.athlete(who, x, LANES[3])
        one.x = x
        runners.append(one)
    meet.thor, meet.waiting = runners[0], runners[1:]
    meet.baton = Actor("baton", LINE, LANES[3] + 1, shadow=False)
    return keys, ends, ends[3] + kick - LINE


def pack_up(meet):
    """Everybody goes back to being themselves."""
    for team in meet.teams:
        team.go_home()
    meet.teams = []
    meet.baton.remove()
    meet.baton = None
    for one in meet.ran + meet.waiting + [meet.thor]:
        if one is not meet.hero:
            one.remove()
    meet.ran = []
    meet.waiting = []
    meet.thor = meet.hero


def relay_heat(meet):
    """Three teams and two places in the final. He runs first, and then he's whoever has the baton."""
    yield from meet.next_up("Relay heat", "You run for all four. Two teams get into the final.")
    keys, ends, far = line_up(meet, HEAT, 0, ("hero", "mate", "mate", "mate"))
    if meet.never("4 by 100 relay"):
        meet.lesson["baton"] = 1
    girl, mate, boy = meet.others
    mate.alpha = 0
    meet.teams = [Team(meet, girl, ("gold-boy", "gold-girl", "gold-boy", "gold-girl"), ends),
                  Team(meet, boy, ("crimson-girl", "crimson-boy", "crimson-girl", "crimson-boy"), ends, drops=2)]
    meet.plans = {girl: lambda: (40, 280, 366), boy: lambda: (70, 300, 400)}
    gear = yield from meet.race("4 by 100 relay", far / METER, keys, FAR * METER / far, points=False)
    meet.call("You're in the final!", "It's the last race tonight.")
    meet.sound("win")
    meet.burst("stars", (meet.thor.x, 150), 10)
    yield from meet.proud(True, 1.4)
    yield from meet.go_dark()
    for one in gear:
        one.remove()
    pack_up(meet)


def relay_final(meet):
    """Only the two best teams are left. He runs last, and he starts behind the fastest one from Sumner."""
    yield from meet.next_up("Relay final", "You run for all four, and Thor goes last.")
    keys, ends, far = line_up(meet, FINAL, KICK, ("mate", "mate", "mate", "hero"))
    girl = meet.others[0]
    for r in meet.others[1:]:
        r.alpha = 0
    meet.teams = [Team(meet, girl, ("gold-boy", "gold-boy", "gold-boy", "gold-girl"), ends)]
    meet.kick_at = ends[3]

    def hers():
        """She's a little ahead of him the whole time, and she runs away from anybody who only jogs."""
        ahead, low, high = meet.rival()
        return ahead if meet.kicking else 12 * (1 + meet.teams[0].ran), low, high

    meet.plans = {girl: hers}
    yield from meet.race("4 by 100 relay", far / METER, keys, FAR * METER / far)
    pack_up(meet)
