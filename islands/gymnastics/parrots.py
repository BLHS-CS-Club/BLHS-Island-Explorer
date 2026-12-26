"""The two parrots of the winter garden. They say what the judge says, and they sit down on everybody who holds his arms out."""
import math

from minigame import Actor, pictures

pictures("six_parrot_flies.png", 92, 74, "six_parrot_up six_parrot_down", whole=True)
HAND = (38, -14)                                        # where his paws are, counted from his middle, when he stands with both arms out
RAIL, SLOW = 200, 0.45                                  # how high the railing of the balcony is, and how much it moves next to the floor


class Parrot(Actor):
    """be() puts its feet somewhere. As long as nobody holds his arms out it sits on the railing and watches."""

    def __init__(self, game, seat, tint=None):
        Actor.__init__(self, "six_parrot", 0, 242, joint="bottom", shadow=False, tint=tint, layer="floor")
        self.game, self.seat, self.ahead = game, seat, seat                     # where on the railing it sits, counted along the wall
        self.side, self.t, self.trip = 0, seat, None     # which paw it sits on, and the way it's on right now
        self.be(*self.rail())

    def rail(self):
        return self.seat + self.game.camera * (1 - SLOW), RAIL

    def watches(self, dt):
        """Looks after whoever runs by. When the view has left it behind it flies ahead."""
        self.flies_on(dt)
        if self.trip:
            return
        x = self.fx - self.game.camera
        if -40 < x < 690:
            hops = max(0, math.sin(self.t * 1.9)) ** 12
            self.be(*self.rail(), angle=5 * math.sin(self.t * 2.3))
            self.z += 5 * hops
            self.flip = x > 330
        else:
            self.seat = self.game.camera * SLOW + self.ahead + (170 if x < 0 else 0)
            self.trip = (self.fx, self.fy, self.rail, 1.7, 46, self.t)

    def comes_down(self):
        """From the railing to where he is, in front of everything on the floor."""
        self.layer, self.seat = None, None
        up = self.y - self.z
        self.y = 268
        self.z = 268 - up

    def be(self, x, y, flies=False, angle=0):
        self.fx, self.fy = x, y
        flap = "six_parrot_up" if self.t % 0.26 < 0.13 else "six_parrot_down"
        picture = flap if flies else "six_parrot"
        if self.picture != picture:
            self.picture = picture
        self.x, self.z, self.angle = x, self.y - y - (16 if flies else 0), angle

    def goes(self, to, seconds, high=30):
        """Off it flies. to is a function, because hands and views don't wait for it."""
        if self.seat is not None:
            self.comes_down()
        self.trip, self.side = (self.fx, self.fy, to, seconds, high, self.t), 0

    def flies_on(self, dt):
        """One step. True when it has just sat down."""
        self.t += dt
        if not self.trip:
            return False
        x0, y0, to, seconds, high, since = self.trip
        k = min(1, (self.t - since) / seconds)
        x1, y1 = to()
        soft = k * k * (3 - 2 * k)
        if abs(x1 - x0) > 12:
            self.flip = x1 < x0
        self.be(x0 + (x1 - x0) * soft, y0 + (y1 - y0) * soft - high * 4 * k * (1 - k), k < 1)
        if k < 1:
            return False
        self.trip = None
        return True

    def rides(self, body, side, angle):
        """Sits on his paw, and goes up and down with it."""
        x, y = hand(body, side, angle)
        self.flip = side > 0
        self.be(x, y, angle=angle * 0.5 + 4 * math.sin(self.t * 7))


def hand(body, side, angle, at=HAND):
    """Where his left (-1) or right (1) paw is when he leans that much."""
    turned, dx, dy = math.radians(angle), at[0] * side, at[1]
    return body.mx + dx * math.cos(turned) - dy * math.sin(turned), body.my + dx * math.sin(turned) + dy * math.cos(turned)
