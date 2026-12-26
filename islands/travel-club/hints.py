"""What helps him in the first seconds: the line on top, and a key next to him until he has done it once."""
from minigame import Key


def tell(game, do, count):
    """The line on top says what to do now, and under it how far he is. It only changes when there's something new."""
    if game.told != (do, count):
        game.told = do, count
        game.call(do, count)


class Hint:
    """Whoever plays with the mouse sees a click instead of the key."""
    def __init__(self, key, mouse="click"):
        self.keys = [Key(key, 0, 0, alpha=0)] + ([Key(mouse, 0, 0, alpha=0)] if mouse else [])

    def at(self, x, y, on, by_mouse=False):
        for i, key in enumerate(self.keys):
            key.x, key.y, key.alpha = x, y, 1 if on and by_mouse == (i == 1) else 0
