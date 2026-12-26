"""Example 17: people and things that do something. play does what a line in paint.txt says, and joint is the spot a part turns around."""
from grape import island
from minigame import Actor, Game


class RingToss(Game):
    title = "Ring toss"
    how = "Throw the ball through the ring when it's down."
    controls = [("space", "throw")]
    scene = "arena"
    clock = 30
    lives = 3

    def start(self):
        self.girl = Actor("girl-braids", 190, 255)
        self.girl.play("dribble", again=True)
        Actor("barrel", 440, 255, scale=2)
        self.arm = Actor("log", 440, 256, z=52, angle=20, scale=2, joint="left")  # it turns around its left end
        self.arm.attach(Actor("life-ring", joint="left"), 26, -8)
        self.every(3, self.up_and_down)

    def up_and_down(self):
        yield self.arm.turn(-70, 1)
        yield self.arm.turn(20, 1)

    def press(self, key):
        if self.girl.playing == "dribble":
            self.girl.play("shoot", at=7, do=self.let_go)  # the ball leaves her hands in the seventh picture

    def let_go(self):
        ball = Actor("ball", 215, 255, z=60, scale=0.7)
        yield ball.toss(508, 255, 0.6, high=50, z=36)
        if self.arm.angle > 0:
            self.good(ball)
        else:
            self.bad(ball, "The ring is up there!")
            self.lives = self.lives - 1
        ball.remove()
        self.girl.play("dribble", again=True)


island(host="host", game=RingToss, hello=["I put a ring on this barrel. Can you get the ball through it?"])
