"""The people who run cross country, and the little things all four races need."""
import random

from minigame import Actor, pictures

OURS = ["ours_1", "ours_2", "ours_3", "ours_4"]
THEIRS = ["theirs_1", "theirs_2", "theirs_3", "theirs_4"]
OTHERS = ["others_1", "others_2", "others_3", "others_4", "others_5", "others_6"]
REDS = ["reds_1", "reds_2", "reds_3", "reds_4"]
GOLDS = ["golds_1", "golds_2", "golds_3", "golds_4"]
# every row of runners.png is one of them: standing, eight steps, from behind and from the front
LOOKS = [""] + ["_%d" % n for n in range(1, 9)] + ["_back", "_front"]
pictures("runners.png", 64, 72, [who + look for who in OURS + ["gus"] + THEIRS + OTHERS + REDS + GOLDS for look in LOOKS], whole=True)


def ordinal(n):
    return "%d%s" % (n, "th" if 10 < n % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


class Runner(Actor):
    """Somebody in the race. far is how many pixels she has run, and lane is where she runs on the trail."""

    def __init__(self, who, far=0, lane=0, **more):
        Actor.__init__(self, who, -200, 0, who=who, far=far, lane=lane, ran=random.uniform(0, 140), **more)

    def legs(self, much):
        """Eight pictures are two steps, and those take her 144 pixels."""
        self.ran += abs(much)
        self.picture = "%s_%d" % (self.who, 1 + int(self.ran / 18) % 8)


class Body:
    """Somebody in a big race. Only who's on the screen gets a picture, so sixty of them are as quick as twenty."""

    def __init__(self, who, far, lane, mood):
        self.who, self.far, self.lane, self.mood, self.speed, self.look = who, far, lane, mood, 0, None


def breathe(game, who, size, seconds=0.6):
    """A little cloud comes out of somebody's mouth."""
    side = -1 if who.flip or who.face == "west" else 1
    puff = Actor("puff", who.x + 16 * side, who.y + 1, z=who.z + 40, scale=size, alpha=0.75, shadow=False)
    puff.glide(who.x + 34 * side, who.y + 1, seconds)
    game.after(seconds, puff.remove)
