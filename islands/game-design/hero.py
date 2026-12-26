"""Thor inside of the game. He looks the way he runs on the track team, and he squashes when he lands."""
from minigame import Actor

NAMES = (["run%d" % i for i in range(9)] + "stand lean off up top0 top1 top2 down land low ball flat sit slide fly dive stomp".split()
         + ["win%d" % i for i in range(12)])
# how far one round of his nine running pictures takes him
STRIDE = 118


class Hero(Actor):
    """legs is where he is, and look says how it looks."""

    def __init__(self, game, legs, order=260):
        super().__init__("h-stand", 0, order, shadow=False)
        self.world = game
        self.legs = legs
        self.order = order
        self.far = 0
        # what he does instead of running: "ball", "flat", "sit", "fly", "dive", "slide" or "win"
        self.act = None
        self.since = 0
        self.squash = 0
        self.turn_by = 0

    def do(self, act, turn_by=0):
        if act != self.act:
            self.act = act
            self.since = 0
            self.angle = 0
            self.joint = "middle" if act in ("ball", "fly", "dive") else None
        self.turn_by = turn_by

    def look(self, dt):
        legs = self.legs
        self.since += dt
        self.squash -= dt
        if self.act:
            shot = self.act
            if shot == "win":
                shot = "win%d" % (int(self.since * 12) % 12)
            self.angle += self.turn_by * dt
        elif legs.on:
            speed = abs(legs.vx)
            self.far += speed * dt
            if self.squash > 0.05:
                shot = "land"
            elif self.squash > 0:
                shot = "low"
            elif speed > 40:
                shot = "run%d" % (int(self.far / STRIDE * 9) % 9)
            else:
                shot = "stand"
        elif legs.air < 0.09 and legs.vy < -200:
            shot = "off"
        elif legs.vy < -170:
            shot = "up"
        elif legs.vy < 190:
            shot = "top%d" % (0 if legs.vy < -60 else 1 if legs.vy < 60 else 2)
        else:
            shot = "down"
        if self.picture != "h-" + shot:
            self.picture = "h-" + shot
        self.flip = legs.way < 0
        self.x = legs.x - self.world.eye
        # what turns round its middle has its middle where his chest is
        self.z = self.order - legs.y - self.world.lift - (50 - 32 if self.joint else 0)

    def landed(self):
        self.squash = 0.13
