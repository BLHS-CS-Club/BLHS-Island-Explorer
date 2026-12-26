"""The field, seen from right behind whoever runs up it. It rolls toward us, and everything on it gets bigger the closer it is."""
from minigame import Actor, Line, crowd, pictures

# in yards: from the middle to the sideline, from one goal line to the other, and the end zone behind it
WIDE, LONG, ZONE = 15, 50, 10
# how many pixels a yard is where he runs, where his feet are on the screen, where the field would end if it never ended,
# and how fast things get smaller
YARD, FEET, SKY, DEEP = 18, 266, 66, 12
# how many yards he can see, and how far behind him something is gone
FAR, PAST = 48, 4
WHITE = "#eef2e6"
# what stands behind the end zone in every stadium, in three sizes so it's sharp from far away too
for stadium in ("end", "end_sumner"):
    pictures(stadium + ".png", 380, 182, ["%s-%d" % (stadium, i) for i in (1, 2, 3)], whole=True)


class Field:
    """up is how many yards he has come from his own goal line. A place on the field is (side, up), and side counts from the middle.
    light is where the light comes from, so all the shadows point away from there, and air is the color it gives everybody. A lawn has no lines and no end."""

    def __init__(self, up=5, end="end", light=320, air=None, lawn=False):
        self.up = up
        self.end = end
        self.light, self.air, self.lawn = light, air, lawn
        self.fence = Actor(end + "-3", 320, SKY, joint=(190, 161), shadow=False, alpha=not lawn)
        self.far = Line([], WHITE, 1.3, layer="floor")
        self.near = Line([], WHITE, 3, layer="floor")
        self.goal = Line([], WHITE, 6, layer="floor")
        self.things = []
        self.rolled = None
        self.roll()
        # the sidelines stay where they are, because they look the same all the way up
        for side in () if lawn else (-WIDE, WIDE):
            Line([self.spot(side, up - 4), self.spot(side, up + 100)], WHITE, 3, layer="floor")

    def size(self, up):
        """How big a person looks who's that far up the field. 1 is as big as he is himself."""
        return DEEP / (DEEP + max(up - self.up, 0.8 - DEEP))

    def spot(self, side, up):
        """Where a place on the field is on the screen."""
        size = self.size(up)
        return 320 + side * YARD * size, SKY + (FEET - SKY) * size

    def put(self, actor, side, up, big=1, high=0):
        """Stands somebody on that place, as big as they look from here. high is how many yards over the grass, for a seat in the stands."""
        ahead = up - self.up
        if ahead > FAR or ahead < -PAST:
            actor.alpha = 0
            return
        size = DEEP / (DEEP + max(ahead, 0.8 - DEEP))
        actor.alpha = min(1, (FAR - ahead) / 6)
        actor.x, actor.y, actor.scale = 320 + side * YARD * size, SKY + (FEET - SKY) * size, size * big
        if high:
            actor.z = high * YARD * size

    def add(self, actor, side, up, big=1, high=0):
        """Somebody or something that stands there for good and only goes by."""
        self.things.append((actor, side, up, big, high))
        self.put(actor, side, up, big, high)
        return actor

    def stand(self, side, rows, high=0.8, colors="panthers", full=0.95, wide=94, every=6):
        """Fills a stand with people. side is where its middle is, and high is how high over the grass the lowest bench is."""
        for up in range(3, 66, every):
            self.add(crowd("stand", rows=rows, colors=colors, x=0, y=0, wide=wide, full=full, mix=up + int(side), tint=self.air), side, up, 1.6, high)

    def at_home(self, full=0.95):
        """Our stadium. The home stand is on the right, with the black boxes in front of it that the cheerleaders stand on. The guests only
        have a small one, and behind the end zone is nobody."""
        self.stand(32.4, 4, 1.4, full=full, wide=112)
        self.stand(-29, 1, 1, "mixed", 0.6, 58, 11)
        for up in range(8, 60, 7):
            self.add(Actor("paw_box", 0, 0), 20, up, 0.8)

    def roll(self):
        """Draws the lines where they are now. Call it in every step."""
        if self.up == self.rolled:
            return
        self.rolled = self.up
        for thing in self.things:
            self.put(*thing)
        if self.lawn:
            return
        size = 2 * self.size(LONG + ZONE + 6)
        times = 3 if size < 0.41 else 2 if size < 0.71 else 1
        self.fence.picture = "%s-%d" % (self.end, times)
        self.fence.x, self.fence.y = self.spot(0, LONG + ZONE + 6)
        self.fence.scale = size * times
        near, far = [], []
        first = int(self.up) - 1
        for yard in range(first, first + 15):          # the short ones, one for every yard
            if yard % 5 and 0 < yard < LONG:
                self._row(near if yard < self.up + 5 else far, yard, ((-5.5, -4.7), (4.7, 5.5)))
        for yard in range(first // 5 * 5, int(self.up + FAR), 5):
            if 0 <= yard < LONG:
                self._row(near if yard < self.up + 9 else far, yard, ((-WIDE, WIDE),))
        self.near.points, self.far.points = near, far
        goal = []
        if self.up + FAR > LONG:
            self._row(goal, LONG, ((-WIDE, WIDE),))
            self.goal.wide = max(2, 7 * self.size(LONG))
        self.goal.points = goal

    def _row(self, points, up, parts):
        size = self.size(up)
        y = round(SKY + (FEET - SKY) * size, 1)
        for left, right in parts:
            points.append((round(320 + left * YARD * size, 1), y))
            points.append((round(320 + right * YARD * size, 1), y))
            points.append(None)
