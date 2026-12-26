"""Which numbers come out of the stone panther, and all the ones they break into."""
from stones import halves, prime

BIG = 2 * 3 * 5 * 7 * 11 * 13                          # the number on the head
CROWN = BIG, BIG // 2, BIG // 6, BIG // 30, 143        # and what's left of it every time somebody jumps on it
# what comes out of the head: when there are so many seconds left, how many at once, and the numbers
PARTS = ((62, 2, (12, 11, 20, 30, 13, 18, 17, 42, 28)), (39, 2, (27, 19, 45, 23, 70, 63, 37, 28, 29, 75, 50)),
         (20, 2, (51, 53, 91, 57, 83, 87, 59, 39, 61, 49)), (0, 3, (64, 97, 120, 96, 79, 144, 90, 71, 128, 100)))


def pieces(n):
    """The number and everything it can break into."""
    return [n] if prime(n) else [n] + [p for half in halves(n) for p in pieces(half)]


NUMBERS = sorted(set([n for start in (6, 11, 13) + sum([part[2] for part in PARTS], ()) for n in pieces(start)] + [2, 3, 5, 7]))
