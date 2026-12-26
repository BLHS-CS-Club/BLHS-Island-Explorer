"""The two streets of the third year, in letters. The first row is ours and the second one is hers, and every letter is 86 wide.

=  road       .  water       F  a tall fence       P  a pile of snow       C  crates
W  a snow plow left this in the way of the bus     A  a bridge that's too low for the ferry

The last two rows are the stamps, ours and hers: - are two on the way, n is a bow for a jump, / and ^ are the two halves of a bow,
so the first half hangs in one street and the second half in the other. D and N are the same ones up on the ferry, w and m a long wave.
What stands between two letters is in MORE: letter, street, how far. A bow there says where a jump begins, how high it starts and how fast.
"""
CELL = 86
JUMP = 571

BLOCKS = {
    "road": ("=", "=", " ", " "),
    "ours": ("==", "==", "--", "  "),
    "hers": ("==", "==", "  ", "--"),
    "fence": ("=F=", "===", "   ", "---"),
    "snow": ("=P=", "===", "   ", "---"),
    "crates": ("===", "=C=", "---", "   "),
    "canal": ("===", "...", "---", "   "),
    "hole": ("...", "===", "   ", "---"),
    "jump": ("=.=", "=.=", " n ", " n "),
    "over": ("==", "==", "/ ", " ^"),                     # jump in ours, trade at the top, land in hers
    "back": ("==", "==", " ^", "/ "),
    "boats": ("=..........", "C..........", "           ", "           "),
    "trees": ("=P==========", "=S==========", "            ", "            "),
    "ride": ("=======W=======W======W========W=====W======",
             "==.........A......A.......A.A.....A.......==",
             "         DD      DD     DDDDD    DD    DD   ",
             "    DN       ND     N         N     N       "),
    "bells": ("==.===.====.====.==F==.===.====.====", "===.====.=====.===.====.=C===.====.=", "  n   n    n    n     n   n    n    ", "   n    n     n   n    n     n    n "),
    "both": ("=" * 12, "=" * 12, "w   m   w   ", "  m   w   m "),
}
# a boat and a floe lie in the water, and the trees and the washing line hang high up
MORE = {
    "boats": [("b", 1, 262), ("i", 0, 506), ("b", 1, 750), ("bow", 0, 84, 0, JUMP, 0.1, 0.3, 2), ("bow", 1, 84, 0, JUMP, 0.42, 0.62, 2), ("bow", 1, 300, 6, JUMP, 0.1, 0.3, 2),
              ("bow", 0, 300, 6, JUMP, 0.42, 0.62, 2), ("bow", 0, 546, 6, JUMP, 0.1, 0.3, 2), ("bow", 1, 546, 6, JUMP, 0.42, 0.62, 2), ("bow", 1, 790, 6, JUMP, 0.1, 0.6, 4)],
    "trees": [("T", 0, 330), ("T", 0, 530), ("T", 0, 730), ("L", 1, 935), ("bow", 1, 129, 84, 720, 0.12, 0.42, 3), ("bow", 0, 129, 84, 720, 0.52, 0.76, 2),
              ("bow", 0, 330, 128, 690, 0.14, 0.7, 5), ("bow", 0, 530, 128, 690, 0.14, 0.7, 5), ("bow", 0, 730, 128, 690, 0.12, 0.4, 3), ("bow", 1, 730, 128, 690, 0.5, 0.78, 3)],
    "both": [("S", 1, 300), ("T", 0, 830)],
}
COURSE = [
    ("start", "road road road road road fence road road"),
    ("learn", "canal road road hole road road"),
    ("beat", "crates over hole back canal fence road crates over hole back canal road snow road road"),
    ("boats", "boats road over hole road road"),
    ("trees", "road trees road back road trees road road"),
    ("ride", "ride road road"),
    ("bells", "bells road road"),
    ("both", "road road both both both both both road road road road"),
    ("table", "road road road road road road road road road road road road"),
]
