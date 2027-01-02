"""The bigger games of the later years. Each one is Football with something new in it."""
import random

from football import GOAL, LOW, MIDDLE, TOP, Football
from minigame import Box, clamp, distance
from players import Guard, Line, Player

THEIRS = 118                                           # how fast the other team's receiver is


class NeonNight(Football):
    """The first home game, with everybody in neon. There are two receivers, somebody runs at Thor, they try a trick, and then the lights go out."""
    title = "Neon Night"
    called = "the game"
    how = "You have two receivers now. Draw a line for both, and throw to one before somebody gets to you. Score touchdowns."
    sides = ("Panthers", "Visitors")
    colors = ("#1f9aa0", "#7f8fc4")
    scene = "stage-night"
    moves = [("glow", x, 49, 22) for x in (158, 190, 221, 253, 357, 390, 422, 452)]
    goals = (6, 13, 28)
    clock = 88
    begin = 120
    homes = (186, 282)
    late = 0.8
    help = 0.1
    fast = 132
    rush = 1.2
    crowd = "neon"
    board = ("NEON", "NIGHT")
    chalk = ("#e2ff3c", "#ff8a1c")
    chat = ("Is my shirt too bright?", "On Neon Night? No way.")
    olson = False
    worked = False                                     # True after a trick play that worked, until they try it again

    def start(self):
        super().start()
        self.theirs = 10
        self.late += self.lost_rounds * 0.08           # a bit easier after every lost round
        self.later = [(62, self.trick_play), (34, self.lights_out)]
        self.dark = None                               # what lies over the field while the lights are out

    def trick_play(self):
        self.trick = "They're throwing it to you, so draw your own line."
        self.point(self.thor)
        yield 0

    def lights_out(self):
        """Only the lines, the shirts and the phones in the stand still glow, and the guards see less."""
        # it lies right behind the sideline and hangs down over the whole field, so all the chalk is on top of it
        self.dark = dark = Box(320, 160, 720, 226, "#040716", alpha=0, z=-180, layer="floor", shadow=False)
        self.sound("switch")
        self.fans.shows("LIGHTS", "OUT!", 4)
        self.fans.phones()
        self.fans.lamps(False)
        self.late += 0.25
        self.places()
        self.call("The lights are out", "They can't see much now, so throw it far.", 2.6)
        for step in (0.5, 0.2, 0.6):
            dark.alpha = step
            yield 0.16
        yield 1.9

    def whistle(self):
        if self.dark:
            self.sound("switch")
            self.dark.alpha = 0
            self.fans.lamps(True)
        super().whistle()

    @property
    def won(self):
        return self.score > self.theirs

    @property
    def ends(self):
        return "You won Neon Night" if self.won else "The visitors won."

    def one_play(self):
        again = self.worked and self.clock <= 10 and not self.flagged
        if again:
            self.trick = "It worked once, so why not again?"
        trick = self.trick
        end = yield from super().one_play()
        if trick:
            self.worked = not again and end not in ("missed", "lost")
        return end


class Olympia(Football):
    """A league game. The other team has the ball first, so Thor plays defense, and later somebody new stands in the middle."""
    title = "The Olympia game"
    how = "You play defense too, and you're one touchdown behind. Take the ball from them, and then score with it."
    controls = [("mouse", "run and draw with it, click to jump and throw"), ("arrows", "run and draw"), ("space", "jump and throw")]
    arrows_by = "mouse"
    sides = ("Panthers", "Olympia")
    colors = ("#1f9aa0", "#e8e4d8")
    scene = "stage-dusk"
    moves = ["birds", "leaves"]
    goals = ("Catch their throw", "Win the game", "Win by two touchdowns")
    catch_star = 1                                     # which star he gets for catching one of their throws, if any
    practice = True                                    # the first throw doesn't count, and it waits for him
    clock = 80
    late = 0.7
    help = 0.15
    fast = 132
    begin = 120
    tries = 4
    chat = ("They're really fast this year.", "So are we.")
    olson = False
    defense = False                                    # True while the other team has the ball
    trying = False                                     # True in the throw that doesn't count
    took = 0                                           # how many of their throws he caught
    second = None                                      # another receiver of theirs, or nobody
    stood = False                                      # True once he has played defense
    ran_back = False                                   # True once they ran a kick all the way back
    lob = 0.7                                          # how many seconds longer their ball is in the air
    soon = 0.5                                         # whoever jumps longer than that before the ball comes down only knocks it away
    reach = 26                                         # how close to the cross he has to be to catch it

    def start(self):
        super().start()
        self.done = []                                 # which stars he has
        self.score, self.theirs = 29, 36
        self.later = [(44, self.one_more)]
        if self.tries:
            self.tries += min(self.lost_rounds, 2)

    def play(self):
        yield from self.defend("They have the ball first", 3)
        while self.clock > 0:
            yield from self.drive()
            if self.clock > 0 and self.ahead > 1 and self.clock < 45 and not self.ran_back:
                yield from self.run_back()
            elif self.clock > 0:
                yield from self.defend("Now stop them", 3)
        yield from self.overtime()
        if self.won:
            self.earn(2)
            if self.score - self.theirs > 11:          # without the two kicks
                self.earn(3)
        yield from self.the_end()

    @property
    def won(self):
        return self.score > self.theirs

    def overtime(self):
        """When it's a tie, he gets three tries close to the end zone, and the first touchdown wins it."""
        self.stopped = True
        if self.score != self.theirs:
            return
        self.decided = True
        self.spot_x = 400
        self.fans.shows("OVER", "TIME!", 6)
        yield from self.tell("Overtime", "You get three tries, and a touchdown wins it.", 2)
        for left in (2, 1, 0):
            end = yield from self.next_play()
            if end in ("touchdown", "lost"):
                return
            if left:
                self.float("%d more tr%s" % (left, "y" if left == 1 else "ies"), (self.spot_x, 170))
            yield 0.6

    @property
    def all_three(self):
        return len(self.done) > 2

    @property
    def ahead(self):
        return max(0, self.score - self.theirs) / 7

    def eased(self):
        return super().eased() - min(self.ahead, 2) * 0.12 + min(self.lost_rounds, 2) * 0.2

    def earn(self, star):
        super().earn(star)
        if star not in self.done:
            self.done.append(star)

    def the_end(self):
        title = "You beat Olympia" if self.won else "It's a tie" if self.score == self.theirs else "Olympia won."
        self.whistle()
        self.banner(title, None, 2)
        yield from self.party()
        self.finish(title, self.result, *self.better)

    @property
    def result(self):
        """How it went, and how close it was."""
        far = self.theirs - self.score
        return "It's %d to %d." % (self.score, self.theirs) + (" You were only one touchdown away." if 0 <= far <= 7 else "")

    # ---- one more of them in the middle

    def one_more(self):
        """From now on somebody runs up and down in the middle of the field, and nobody can catch a ball next to him."""
        one = Guard("white_shirt", 700, MIDDLE, speed=112)
        one.up = False                                 # which way he runs
        self.others = [one]
        self.team.append(one)
        self.places()
        one.glide(self.spot_x + 150, MIDDLE, 1.6)
        yield from self.tell("They put one more guy in the middle", "Go around him.", 2.3)

    def places(self, seconds=0.6):
        super().places(seconds)
        for one in self.others:
            one.line_up(min(self.spot_x + 150, 600), MIDDLE, seconds)

    def update(self, dt):
        if self.live:
            for one in self.others:
                one.y += one.speed * 0.6 * dt * (-1 if one.up else 1)
                if not TOP + 14 < one.y < LOW - 14:
                    one.up = one.y > MIDDLE
        super().update(dt)

    # ---- the other team has the ball

    @property
    def quick(self):
        """How fast their receiver is. He's harder to stay with for somebody who's ahead."""
        return THEIRS * (0.55 if self.trying else 1 + 0.2 * min(self.ahead, 2) - 0.08 * min(self.lost_rounds, 2))

    def defend(self, title, throws):
        """They get that many throws to score. True when he stopped them."""
        self.stopped = True
        self.holder = None
        us = self.receivers[0]
        self.clean(us)
        if us.old:
            us.old.wipe()
            us.old = None
        self.at_x = 330 - 60 * min(self.ahead, 2)      # whoever is ahead has them closer to his end zone
        self.they_line_up()
        if self.practice and not self.stood:
            self.trying = self.defense = True
            yield from self.tell(title, "Try it once, this throw doesn't count.", 2)
            yield from self.their_play()
            self.trying = self.defense = False
            yield 0.6
            self.they_line_up()
            yield from self.tell("Now it counts", "Run after the guy with the arrow again.", 1.8)
        else:
            how = "Two of them run now, so watch who gets the ball." if self.second else "Run after the guy with the arrow."
            yield from self.tell(title, how, 1.8)
        self.stood = True
        for n in range(throws):
            if n:
                self.they_line_up()
                yield 0.75
            self.defense = True
            end = yield from self.their_play()
            self.defense = False
            self.plays += 1
            yield 0.6
            if end == "touchdown":
                self.spot_x = self.begin
                return False
            if end == "ours" or self.clock <= 0:
                return True
        self.float("You stopped them", self.thor, "good")
        self.spot_x = clamp(self.at_x, 100, 300)
        yield 0.8
        return True

    def run_back(self):
        """When they're too far behind to come back, one of them runs our kick all the way back, and it's close again."""
        self.ran_back = self.stopped = True
        them, ball = self.receivers[0].guard, self.ball
        self.holder = None
        for who in self.receivers:
            self.clean(who)
            if who.old:
                who.old.fade(0)
        for one, x, y in ((self.thor, 330, 250), (self.blocker, 420, 206), (self.receivers[0], 480, 262), (them, 606, 220), (self.rusher, 560, 266)):
            one.line_up(x, y)
        for one, x, y in zip(self.wall + self.others, (400, 520, 460, 540, 580), (270, 186, 184, 286, 196)):
            one.line_up(x, y)
        ball.x, ball.y, ball.z = 318, 252, 0
        yield 0.75
        self.sound("kick")
        yield ball.toss(604, 220, 0.9, 90, 24)
        self.holder, self.stopped = them, False
        self.float("Get him!", them, "bad")
        us = [self.thor] + [one for one in self.team if one.shirt == "black_shirt"]
        while them.x > 34:
            x, y = them.x - 60, TOP + 14 if them.x > 440 else LOW - 14 if them.x > 250 else MIDDLE
            them.sprint(them.x - 40, them.y + clamp(y - them.y, -26, 26), self.dt * 1.75)
            if not self.thor.lying:
                self.steer(self.thor)
            for one in us:
                if one is not self.thor and not one.lying and one.x < them.x:
                    one.drive_to(them.x - 20, them.y)
                if one.near(them, 26) and not one.lying:
                    # he jumps right over everybody
                    one.fall(1.2)
                    them.jump(26, 0.42)
                    self.sound("whoosh")
            yield
        self.theirs += 7
        self.stopped = True
        self.holder = None
        self.sound("wrong")
        self.shake()
        yield from self.tell("They ran it all the way back.", "One more like that and it's a tie.", 2)
        self.spot_x = self.begin

    def they_line_up(self):
        """They go left, so everybody stands the other way round, and Thor is their receiver's guard."""
        x, y = self.at_x, random.choice((186, 278))
        for one, ax, ay in ((self.rusher, x + 58, MIDDLE), (self.receivers[0].guard, x, y), (self.thor, x - 48, y),
                            (self.blocker, x - 20, MIDDLE), (self.receivers[0], x - 170, MIDDLE)):
            one.line_up(ax, ay)
        self.second = self.one_more_of_them()
        self.thor.low = True
        for one in self.others:
            one.line_up(640, 180)
        if self.second:
            self.second.line_up(x, 464 - y)
        for one in self.wall:
            one.line_up(x + (10 if one.shirt == "white_shirt" else -22))
        self.holder = self.rusher

    def one_more_of_them(self):
        """Whoever is ahead gets two receivers to look after."""
        return self.others[0] if self.others and self.ahead >= 1 else None

    def route(self, who):
        """The line one of them runs along. Nobody can see it."""
        x, y = who.x, who.y
        line = Line(x, y)
        way = 1 if y < MIDDLE else -1
        turn = max(60, x - random.randint(70, 130))
        line.draw_to(turn, y)
        line.draw_to(max(40, turn + random.choice((40, 0, -60))), y + way * random.randint(70, 95))
        line.wipe()
        return line

    def their_play(self):
        """From the snap until somebody has the ball, or nobody has it."""
        them, passer, thor, back = self.receivers[0].guard, self.rusher, self.thor, self.receivers[0]
        runs = [(who, self.route(who)) for who in (them, self.second) if who]
        thor.speed = 142
        self.stopped, self.last = False, None
        self.point(None if self.second else them)
        self.call("One of these two gets the ball" if self.second else "Run after the guy with the arrow", "Use the arrow keys or the mouse.")
        gone, wait = 0, random.uniform(0.9, 1.6) + self.trying
        while gone < wait:
            gone += self.dt
            self.follow(runs)
            self.which_way(them)
            yield
        them, line = random.choice(runs)
        x, y = line.at(them.went + self.quick)
        # the first one flies slowly, so there's time to look where it comes down. after that it depends on how he does
        flight = 0.6 + abs(x - passer.x) / 520 + self.lob + 0.2 * self.behind + 0.2 * min(self.lost_rounds, 2) + 0.6 * self.trying
        x, y = line.at(them.went + self.quick * flight)
        x, y = x - 12, y + 8                           # it comes down in front of him, and that's where Thor has to be
        thor.speed = 184                               # he sees where it comes down, and sprints
        self.holder, self.stopped = None, True
        self.sound("whoosh")
        self.cross.x, self.cross.y, self.cross.alpha = x, y, 0.8
        self.point(self.cross)
        self.call("Run to the cross and jump", "Press Space right before the ball comes down.")
        self.ball.toss(x, y, flight, 90, 30)
        start_x, start_y, presses, held = thor.x, thor.y, 0, 0
        early, told = 9, False                         # how long before the ball he jumped
        self.last = None
        while flight > 0:
            flight -= self.dt
            there = distance(thor, self.cross) < 30
            if self.trying and flight < 0.4 and not thor.z and held < 6:
                # the first ball waits in the air until he's there and jumps
                if there and not told:
                    told = True                        # the ball stands still, so nobody should wait for it to come down
                    self.call("Press Space now to jump", "The ball waits for you this one time.")
                held += self.dt
                flight = 0.4
                self.ball._trip.gone = self.ball._trip.total - 0.4
            self.follow(runs)
            if there:
                self.point()                           # he's there, so nothing hangs in front of him now
            if thor.z:
                self.hang()
            elif not there:
                self.which_way(self.cross)
            else:
                self.hang("space", "Jump", thor, 0, 104, now=flight < 0.5)
            if self.asked() and (there or not self.trying):
                presses += 1
                self.leap(thor, 34, clamp(flight + 0.12, 0.5, 0.8))      # early is fine, he stays up a bit longer then
                early = flight
            if thor.z and distance(thor, self.cross) < 40:
                thor.toward(self.cross.x, self.cross.y, 100 * self.dt)       # he stretches for it
            yield
        self.hang()
        self.cross.alpha = 0
        self.point()
        self.call()
        self.stopped = False
        far, reach = distance(thor, self.cross), self.reach + 14 * self.behind + 5 * min(self.lost_rounds, 2)
        # somebody who just stands there or presses all the time only has a chance to knock it down
        luck = presses > 3 or abs(thor.x - start_x) + abs(thor.y - start_y) < 6
        good = thor.z > 14 and far < reach and not luck and early < self.soon + 0.1 * min(self.lost_rounds, 2)
        close = good or thor.z > 5 and far < reach + 20
        if self.trying:
            return (yield from self.tried(good or close))
        # whoever is ahead gets balls that come down a lot sooner
        self.lob = clamp(self.lob + (-0.25 if close else 0.2), 0.1 - 0.2 * min(self.ahead, 2), 0.8)
        self.looked += close and not luck
        if good:
            return (yield from self.taken())
        if close:
            self.sound("spike")
            self.float("Knocked down. Jump later to catch it" if far < reach and thor.z and early > self.soon else "You knocked it away", thor, "good")
            self.ball.toss(x + 14, min(LOW, y + 12), 0.4, 10)
            yield 0.5
            return "missed"
        self.went_wrong("jump" if far < reach + 20 else "cross")
        return (yield from self.chase(them, back))

    def tried(self, good):
        """The end of the throw that doesn't count."""
        if good:
            self.holder = self.thor
            self.sound("catch")
            self.float("That's how you take it", self.thor, "good")
        else:
            self.ball.toss(self.ball.x + 14, min(LOW, self.ball.y + 12), 0.4, 10)
            self.float("Run to the cross, then jump", self.thor, "bad")
        self.stopped = True
        yield 1.1

    def which_way(self, goal):
        """The arrow key that gets him there, for the throw that doesn't count and for somebody who doesn't run."""
        thor = self.thor
        across, down = goal.x - thor.x, goal.y - thor.y
        if not self.trying and (thor.vx or thor.vy) or abs(across) + abs(down) < 24:
            self.hang()
        elif abs(across) > abs(down):
            self.hang("right" if across > 0 else "left", "Run", thor, 0, 104)
        else:
            self.hang("down" if down > 0 else "up", "Run", thor, 0, 104)

    def follow(self, runs):
        """One step of their receivers along their lines, and one step of Thor."""
        for them, line in runs:
            them.went += self.quick * self.dt
            them.x, them.y = line.at(them.went)
        self.steer(self.thor, self.cross if self.cross.alpha else None)

    def taken(self):
        """He caught their ball."""
        self.holder = self.thor
        self.took += 1
        if self.catch_star:
            self.earn(self.catch_star)
        self.cheer([])
        self.fans.roar(1.4)
        self.freeze(0.1)
        self.float("You took it", self.thor, "good")
        self.thor.go_to(self.thor.x + 60, self.thor.y)
        yield 1.2
        self.spot_x = clamp(self.thor.x, 100, 400)
        return "ours"

    def chase(self, them, back):
        """Their receiver has it and runs, until Thor or the last one back there gets him."""
        self.holder = them
        self.sound("wrong")
        self.float("Get him!", them, "bad")
        self.call("They caught it, so run into him", "Use the arrow keys or the mouse.")
        them.speed, back.speed = 136, 112 + 40 * self.behind
        while them.x > 40:
            them.drive(-1, 0)
            self.steer(self.thor)
            back.drive_to(them.x - 40, them.y)
            for one in (self.thor, back):
                if one.near(them, 18):
                    them.fall(0.8)
                    one.fall(0.7)
                    if one is self.thor:
                        self.float("Got him", one, "good")
                    self.shake(3, 0.2)
                    self.sound("pads")
                    self.burst("dust", them)
                    self.call()
                    self.at_x = max(110, them.x)
                    back.speed = 126
                    yield 0.6
                    return "tackled"
            yield
        back.speed = 126
        self.theirs += 7
        self.stopped = True
        self.shake()
        self.call()
        yield self.banner("They scored.", None, 1.4)
        return "touchdown"

    def demo(self):
        """Behind the start sign he stays with their receiver and jumps for the ball."""
        them, thor = self.receivers[0].guard, self.thor
        yield self.until(lambda: self.holder is self.rusher and not self.stopped, 8)
        while self.time < 11:
            goal = self.cross if self.cross.alpha else them
            across, down = goal.x - thor.x, goal.y - thor.y
            trip = self.ball._trip
            if self.cross.alpha and trip and trip.total - trip.gone < 0.24:
                yield self.tap("space")
            elif abs(across) + abs(down) < 12:
                yield 0.05
            elif abs(across) > abs(down):
                yield self.hold("right" if across > 0 else "left", 0.12)
            else:
                yield self.hold("down" if down > 0 else "up", 0.12)
        yield 1


class StateFinal(Olympia):
    """Husky Stadium, two minutes left. Thor gets the first kick, whoever catches the ball is the player, and at the end the other team has it once more."""
    title = "The state final"
    how = "You need three touchdowns before the time is up. Catch the kick, run, and jump over anybody who dives."
    controls = [("mouse", "run and draw with it, click to jump and throw"), ("arrows", "run and draw"), ("space", "jump and throw")]
    arrows_by = "mouse"
    sides = ("Panthers", "Champs")
    goals = ("Score a touchdown", "Jump over 6 dives", "Win the state final")
    catch_star = None
    practice = False
    clock = 88
    late = 0.45
    help = 0.16
    fast = 140
    tries = None
    scene = "stadium"
    windows = [(-24, -42, 688, 180)]
    moves = []
    crowd = "far"
    board = None
    chat = ("We already won state this year.", "In grades.")

    def start(self):
        super().start()
        self.later = []
        self.score, self.theirs = 14, 34
        self.deep = [Guard("white_shirt", self.begin + 150, 200), Guard("white_shirt", self.begin + 270, 262), Guard("white_shirt", self.begin + 330, 220)]
        self.team += self.deep
        self.hunters = []                              # who runs after the one with the ball
        self.dived = False                             # True once somebody has dived at him
        self.runs = 0
        self.leapt = 0                                 # how many dives he jumped over
        self.clock += 8 * min(self.lost_rounds, 2)     # a little more time for somebody who didn't make it

    def play(self):
        yield from self.first_kick()
        self.run(self.talk())
        while self.clock > 0:
            end = yield from self.drive()
            if end == "lost" and self.clock > 0:
                yield from self.defend("Get the ball back", 2)
            if end == "touchdown" and self.clock > 0:
                self.one_deeper()
                if self.touchdowns == 2:
                    yield from self.defend("This time they have the ball", 3)
                    self.trick = "They all watch your receiver, so draw a line for yourself."
                elif self.score <= self.theirs:
                    yield from self.short_kick()
                else:
                    long = self.clock > 34 and not self.lost_rounds      # somebody who's this fast has to hold them longer
                    self.clock = min(self.clock, 24 if long else 12)
                    if (yield from self.defend("Stop them one more time", 5 if long else 2)):
                        break                          # when they score and there's time left, he gets the ball back
        yield from self.overtime()
        yield from self.the_end()

    def the_end(self):
        title = "State champions!" if self.won else "They won it again."
        if self.won:
            self.earn(3)
            for x in (120, 520):
                self.burst("confetti", (x, 120), 40)
        self.whistle()
        self.banner(title, "You just won the 4A state title." if self.won else None, 3.4)
        if self.won:
            self.run(self.letters([]))
            # the ones who sat on the bench run onto the field too
            self.team += [Player("black_shirt", -30 - n * 24, y) for n, y in enumerate((214, 270, 196, 288))]
        yield from self.party(7 if self.won else 4)
        self.finish(title, self.result, *self.better)

    def touchdown(self, who):
        self.earn(1)
        yield from super().touchdown(who)

    def one_more_of_them(self):
        return self.deep[0] if self.won and not self.lost_rounds else None

    def one_deeper(self):
        """After every touchdown they send one more to the back."""
        if len(self.deep) < 5:
            one = Guard("white_shirt", 700, MIDDLE)
            self.deep.append(one)
            self.team.append(one)
            self.tip = ("They send one more to the back", "Look where they are before you draw.")

    @property
    def tired(self):
        """From 0 to 1. The other team gets a bit slower with every play they have to stop."""
        return min(1, max(0, self.since - 1) / 5)

    def eased(self):
        return super().eased() + self.tired / 2

    def line_up(self):
        for one, far, y in zip(self.deep, (130, 230, 330, 180, 280), (200, 268, 226, 262, 192)):
            one.line_up(min(self.spot_x + far, GOAL + 50), y)
            one.speed = 124 - 56 * self.tired
        if self.since == 4:
            self.tip = ("They're getting tired", "Keep going.")
        yield from super().line_up()

    # ---- he runs with it himself

    def first_kick(self):
        """They kick the ball to Thor, and he runs as far as he can."""
        thor, guard = self.thor, self.receivers[0].guard
        self.holder = None
        thor.line_up(70, MIDDLE, 0.1)
        hunters = [self.rusher, guard] + self.deep + [one for one in self.wall if one.shirt == "white_shirt"]
        for one, x, y in zip(hunters, (290, 330, 420, 440, 500, 530, 560), (204, 264, 190, 250, 210, 280, 236)):
            one.line_up(x, y, 0.1)
            one.speed = 112
        for one, x, y in zip([self.blocker, self.receivers[0]], (150, 160), (200, 270)):
            one.line_up(x, y, 0.1)
        self.ball.x, self.ball.y, self.ball.z = 600, MIDDLE, 0
        yield from self.tell("They're kicking the ball to you", "You catch it by yourself, and then you run.", 2.4)
        self.sound("kick")
        yield self.ball.toss(76, MIDDLE, 1.2, 120, 22)
        self.sound("catch")
        self.holder, self.spot_x, self.stopped, self.last = thor, thor.x, False, None
        self.call("Run around them", "Up and down keys, or the mouse.")
        end = yield from self.run_with(thor, hunters)
        self.call()
        if end == "touchdown":
            yield from self.touchdown(thor)
            yield from self.short_kick()
        yield 0.5

    def carry(self, who):
        """Whoever caught it is the player now."""
        self.caught(who)
        self.runs += 1
        self.call("Run around them" if who is self.thor else "Steer him around them", "Up and down keys, or the mouse.")
        who.guard.speed = 150 - 56 * self.tired - 30 * self.slack
        end = yield from self.run_with(who, [who.guard] + self.deep)
        self.call()
        if end == "touchdown":
            yield from self.touchdown(who)
        return end

    def run_with(self, who, hunters):
        """He runs forward by himself. Up, down and the jump are the player's, and the key he needs hangs at him."""
        end = yield from self.past_them(who, hunters)
        self.hang()
        return end

    def float(self, text, at, tone="plain"):
        """So much happens here that the smallest thing stays unsaid."""
        if text != "He fell for it":
            super().float(text, at, tone)

    def over_him(self, one):
        """He jumped over somebody who dived at him. Six of them are a star."""
        self.leapt += 1
        self.sound("whoosh")
        self.float("Over him, %d of 6" % self.leapt if self.leapt < 7 else "Over him", (one.x, 158), "good")
        if self.leapt == 6:
            self.earn(2)

    def show_key(self, who):
        """Space when somebody is about to dive at him, and before that the way around whoever is in front of him."""
        if who.z:
            return self.hang()
        if any(one.dives > self.time and not one.lying for one in self.hunters):
            return self.hang("space", "Jump", who, 0, 104)
        near = [one for one in self.hunters if not one.lying and 0 < one.x - who.x < 190 and abs(one.y - who.y) < 44]
        if not near:
            return self.hang()
        first = min(near, key=lambda one: one.x)
        way = 1 if who.y > first.y else -1
        if not TOP + 30 < who.y + way * 20 < LOW - 30:
            way = 1 if who.y < MIDDLE else -1          # there's no room on that side
        if self.hint.who is who and self.hint.text and self.time < self.turned:
            return None                                # it doesn't jump from one side to the other
        self.turned = self.time + 0.5
        return self.hang("down" if way > 0 else "up", "Run", who, 0, 104, now=self.runs < 3)

    def past_them(self, who, hunters):
        self.hunters, self.turned = hunters, 0
        for one in hunters:
            one.dives, one.beaten = 0, False
        while who.x < GOAL + 8:
            who.drive(1, self.up_or_down(who))
            self.show_key(who)
            self.fans.follow(who.x)
            if self.asked():
                self.leap(who, 34, 0.55)
            for one in hunters:
                if one.lying and one.dives > self.time and one.near(who, 17) and who.z < 10:
                    self.went_wrong("dive")
                    self.hang()
                    return (yield from self.tackle(who, one))
                if one.lying:
                    if one.dives > self.time and not one.beaten and one.near(who, 24):
                        one.beaten = True
                        self.over_him(one)
                    continue
                if one.dives > self.time:
                    # he bends down first, so there's time to see it coming
                    one.vx = one.vy = 0
                    if one.dives - self.time < 0.34:
                        if not self.dived and not who.z:
                            yield from self.first_dive(one, who)
                        self.dived = True
                        self.dive(one, who)
                elif one.near(who, 88 if one.x > who.x else 40):
                    # whoever is behind sees it coming a little earlier
                    one.beaten = False
                    one.dives = self.time + (0.64 if one.x > who.x else 0.4) + 0.15 * self.slack
                    one.say("!", 0.6)
                else:
                    one.drive_to(who.x + 30, who.y)
            if not TOP - 4 < who.y < LOW + 4:
                self.stopped = True
                self.hang()
                self.float("Out of bounds, the clock stops", who)
                self.spot_x = clamp(who.x, 70, GOAL - 40)
                yield 0.6
                return "tackled"
            yield
        return "touchdown"

    def up_or_down(self, who):
        """From -1 to 1, from the arrow keys or from how far up the mouse is."""
        if self.arrows[1]:
            self.still = self.mouse
            return self.arrows[1]
        if self.mouse and self.mouse != self.still:
            self.still = None
            return clamp((self.mouse[1] - who.y) / 30, -1, 1)
        return 0

    def first_dive(self, one, who):
        """Everybody stands still right before the first one dives at him, until he has pressed Space."""
        self.waiting = self.stopped = True
        self.last = None
        self.call("He dives at you, so jump over him", "Press Space.")
        self.hang("space", "Jump", who, 0, 104)
        self.point(one)
        yield self.until(lambda: self.last, 8)
        self.hang()
        self.call("Run around them", "Up and down keys, or the mouse.")
        self.point()
        self.waiting = self.stopped = False
        one.dives = self.time + 0.33
        if self.asked():
            self.leap(who, 38, 0.6)

    def dive(self, one, who):
        """Throws himself at the runner, and then he's on the ground for a while."""
        x, y = who.x + who.vx * 0.2, who.y + who.vy * 0.2
        far = max(1, ((x - one.x) ** 2 + (y - one.y) ** 2) ** 0.5)
        one.fall(1.6)
        one.glide(one.x + (x - one.x) / far * 48, one.y + (y - one.y) / far * 48, 0.32)

    # ---- the short kick after a touchdown

    def short_kick(self):
        """A short kick. The ball hops anywhere, and whoever gets to it first has it."""
        thor, ball = self.thor, self.ball
        self.holder = None
        for one, x, y in ((thor, 90, 246), (self.blocker, 80, 190), (self.rusher, 450, 200), (self.deep[0], 460, 272), (self.deep[1], 520, 230),
                          (self.receivers[0], 110, 286), (self.receivers[0].guard, 480, 286)):
            one.line_up(x, y)
        ball.x, ball.y, ball.z = 130, MIDDLE, 0
        yield from self.tell("Get to the ball before they do", "It's a short kick, so anybody can have it.", 2.2)
        self.call("Run to the ball", "Use the arrow keys or the mouse.")
        self.sound("kick")
        self.point(ball)
        thor.speed = 200
        for n in range(9):
            far = random.randint(90, 130) if n == 0 else random.randint(30, 70) * (1 if n == 1 else random.choice((-1, 1)))
            x = clamp(ball.x + far, 60, 600)
            y = clamp(ball.y + random.randint(-60, 60), TOP + 8, LOW - 8)
            seconds = 0.7 if n == 0 else 0.55
            ball.toss(x, y, seconds, 50 if n == 0 else 26)
            while seconds > 0:
                seconds -= self.dt
                self.steer(thor, ball)
                self.which_way(ball)
                for one in (self.rusher, self.deep[0]):
                    one.sprint(ball.x + 6, ball.y, self.dt * ((0.45 if n < 2 else 0.6) - 0.08 * min(self.lost_rounds, 2)))
                if n and ball.z < 16:
                    if thor.near(ball, 22):
                        return (yield from self.got_it())
                    if any(one.near(ball, 12) for one in (self.rusher, self.deep[0])):
                        return (yield from self.they_got_it())
                yield
        yield from self.they_got_it()

    def got_it(self):
        self.point()
        self.hang()
        self.call()
        self.holder = self.thor
        self.cheer([])
        self.fans.roar(1.4)
        self.freeze(0.1)
        self.spot_x = clamp(self.thor.x, self.begin, 340)
        self.float("You got it", self.thor, "good")
        yield 1.2

    def they_got_it(self):
        """They only have to wait, so that costs time."""
        self.point()
        self.hang()
        self.sound("wrong")
        self.spot_x = self.begin
        self.clock = max(12, self.clock - 18 + 6 * min(self.lost_rounds, 2))
        yield from self.tell("They got it", "They'll run the clock down, and then it's your ball.", 2)

    def demo(self):
        """Behind the start sign he catches the kick, runs round one of them and jumps over the next."""
        yield self.until(lambda: self.holder is self.thor, 8)
        while self.holder is self.thor and self.time < 12:
            near = [one for one in self.hunters if one.x > self.thor.x - 10 and not one.lying]
            if self.waiting:
                yield 0.6
                yield self.tap("space")
            elif any(one.dives > self.time and one.near(self.thor, 84) for one in self.hunters):
                yield 0.12
                yield self.tap("space")
            elif near:
                first = min(near, key=lambda one: one.x)
                edge = not TOP + 26 < self.thor.y < LOW - 26           # there he runs back to the middle
                yield self.hold("down" if (self.thor if edge else first).y < MIDDLE else "up", 0.2)
            else:
                yield 0.1
        yield 1.5
