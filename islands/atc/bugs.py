"""Every bug in the game. To add one, copy a Bug and change what's in it.

    report   what somebody who played it would say
    room     the level, drawn with letters. screen.py says what each letter is
    code     what's on the other screen. The parts he can change go in at %s
    holes    one for each %s: what it changes in the little game, what it is before it's fixed,
             and everything it can be
    hint     what to say to somebody who is stuck
    learned  one thing the code just showed him. %s is what he put in, and a dict has a row for each thing he can put in
    keeps    which of the numbers he already fixed this level needs too
    more     anything else the room needs, like jump=8 or world="jungle"
"""


class Bug:
    def __init__(self, report, room, code, holes, hint, learned, keeps=(), **more):
        self.report = report
        self.room = room
        self.code = code.strip("\n")
        self.holes = [(name, start, list(values)) for name, start, values in holes]
        self.hint = hint
        self.learned = learned
        self.keeps = keeps
        self.more = more

    def lesson(self, values):
        said = self.learned[values[0]] if isinstance(self.learned, dict) else self.learned
        return said.replace("%s", str(values[0]))


FLAT = """
   T       F
############
"""
CRATE = """
T    C     F
############
"""
POND = """
T          F
####~~~#####
"""
DUCKS = """
T  D D D   F
############
"""
STAIRS = """
           F
       #####
       #####
T      #####
############
"""
LAKE = """
T          F
##~~~~~#####
"""
HOLE = """
T          F
####   #####
####   #####
"""
RULER = """
T         F
############
"""
PITS = """
T          F
##  #  #  ##
"""
DOOR = """
T D D D  | F
############
"""
FERRY = """
T          F
###=~~~~~###
"""
LIGHTS = """
T
##       L F
############
"""
WALL = """
       C
T      C   F
############
"""
CHASE = """
  T   D    F
############
"""
ONE = """
T   C   D  F
############
"""
TWO = """
T C        F
####~~~~~###
"""
THREE = """
T D C  DD| F
############
"""

NAMES = ["thor", "flag", "sky", "ground", "duck"]
# the last year has enough to look at already
FEW_NAMES = ["thor", "flag", "duck"]
SIGNS = [">", "<", "==", "!=", ">="]
NUMBERS = range(-9, 10)

BUGS = {
    1: [
        Bug("Thor runs the wrong way.", FLAT, """
thor.speed = %s

while playing:
    thor.run()
""", [("speed", -2, NUMBERS)],
            hint="Try a number like 3.",
            learned="thor.speed is a variable. It's a name for a number."),
        Bug("He can't get over the crate.", CRATE, """
thor.jump_power = %s

if thor.near(crate):
    thor.jump()
""", [("jump", 4, range(1, 16))],
            hint="Try a number like 8.",
            learned="He only jumps if there's a crate. That's what if is for."),
        Bug("He can't cross the water.", POND, """
for i in range(%s):
    duck = Actor("duck")
    duck.x = 136 + i * 16
""", [("ducks", 2, range(0, 41))],
            hint="There's room for 6 ducks on the water.",
            learned="That's a loop. It runs the two lines under it %s times."),
        Bug("He jumps and never comes down.", CRATE, """
gravity = %s

def update():
    thor.vy -= gravity
    thor.y += thor.vy
""", [("gravity", 0, range(-3, 10))],
            hint="Try a number like 3.",
            learned="update() runs 60 times a second, and that's how he moves.", keeps=["jump"]),
        Bug("Thor disappears when he touches a duck.", DUCKS, """
if thor.near(duck):
    score += 1
    %s.remove()
""", [("deletes", "thor", NAMES)],
            hint="What should go away when he picks up a duck?",
            learned="The computer does what you wrote, even when it's silly."),
    ],
    2: [
        Bug("The stairs are flat.", STAIRS, """
for i in range(3):
    step = Actor("block")
    step.x = 144 + i * 32
    step.y = i * %s
""", [("rise", 0, range(-32, 97, 16))],
            hint="A block is 32 high.",
            learned="i is 0, then 1, then 2, so every step is higher.",
            jump=6, builds=lambda s: [(144 + i * 32, i * s.rise) for i in range(3)]),
        Bug("All the blocks are in one place.", LAKE, """
for i in range(5):
    block = Actor("block")
    block.x = 80 + i * %s
""", [("gap", 0, range(0, 161, 8))],
            hint="Spread the blocks out over the water.",
            learned="One loop puts all 5 in a row. You only choose how far apart.",
            builds=lambda s: [(80 + i * s.gap, -32) for i in range(5)]),
        Bug("He falls in the hole.", HOLE, """
for row in range(%s):
    for column in range(%s):
        put_block(column, row)
""", [("rows", 1, range(0, 5)), ("across", 1, range(0, 7))],
            hint="How wide is the hole, and how deep?",
            learned="A loop inside a loop. That's how you fill a whole square.",
            builds=lambda s: [(144 + c * 32, -32 + r * 32) for r in range(s.rows) for c in range(s.across)]),
        Bug("He stops before he gets to the flag.", RULER, """
while thor.x < %s:
    thor.run()
""", [("stops", 150, range(50, 701, 50))],
            hint="The numbers on the ground are x.",
            learned="while keeps going until it isn't true anymore.", ruler=True),
        Bug("Only the first bridge comes down.", PITS, """
bridges = [left, mid, right]

for b in bridges:
    %s.come_down()
""", [("bridge", "bridges[0]", ["bridges[0]", "bridges[1]", "bridges[2]", "bridges[3]", "b"])],
            hint="b is a different bridge every time around.",
            learned="A list counts from 0, and for goes through all of it.", bridges=True),
    ],
    3: [
        Bug("The door never opens.", DOOR, """
if thor.near(duck):
    score += 1

if score %s 3:
    door.open()
""", [("sign", ">", SIGNS)],
            hint="He has 3 ducks. Is 3 bigger than 3?",
            learned={
                "==": "== means exactly the same.", ">=": ">= means bigger or the same.", ">": "> means bigger.",
                "<": "< means smaller.", "!=": "!= means not the same.",
            }),
        Bug("The plank leaves and never comes back.", FERRY, """
plank.x += plank.speed

if plank.x > %s:
    plank.turn_around()
""", [("turns", 700, range(100, 701, 100))],
            hint="It should turn around when it gets to the other side.",
            learned="That's how anything in a game goes back and forth.", ruler=True),
        Bug("He runs when it's red.", LIGHTS, """
if light == %s:
    thor.run()
""", [("runs_on", '"red"', ['"red"', '"green"', '"blue"'])],
            hint="When would you cross the street?",
            learned="One = sets a value. Two == asks if they're the same."),
        Bug("He can't get over the wall.", WALL, """
if key.up and jumps < %s:
    thor.jump()
    jumps += 1
""", [("jumps", 1, range(0, 13))],
            hint="How many times would he have to jump?",
            learned="Counting jumps is how a game knows about double jumps.", jump=6),
        Bug("He can't catch the duck.", CHASE, """
if thor.x < duck.x:
    duck.x %s 4
""", [("catch", "+=", ["+=", "*=", "=", "-="])],
            hint="The duck is on his right. Which way should it go?",
            learned="+= adds and -= takes away."),
    ],
    4: [
        Bug("There are 2 bugs in this one.", ONE, """
thor.speed = %s
thor.jump_power = %s
gravity = %s

if thor.near(duck):
    score += 1
    %s.remove()
""", [("speed", 3, NUMBERS), ("jump", 4, range(1, 16)), ("gravity", 3, range(-3, 10)), ("deletes", "flag", FEW_NAMES)],
            hint="Find the line that makes him do that.",
            learned="Nobody told you which line it was, and most bugs are like that."),
        Bug("There are 3 bugs in this one.", TWO, """
thor.speed = %s
thor.jump_power = %s
gravity = %s

for i in range(%s):
    duck = Actor("duck")
    duck.x = 136 + i * 16
""", [("speed", -2, NUMBERS), ("jump", 7, range(1, 16)), ("gravity", 0, range(-3, 10)), ("ducks", 1, range(0, 41))],
            hint="Fix the first thing that goes wrong.",
            learned="Fix one thing, run it, and look again.", world="jungle"),
        Bug("There are 4 bugs in this one.", THREE, """
thor.speed = %s
thor.jump_power = %s
gravity = %s

if thor.near(duck):
    score += 1
    %s.remove()

if score %s 3:
    door.open()
""", [("speed", 8, NUMBERS), ("jump", 8, range(1, 16)), ("gravity", 6, range(-3, 10)), ("deletes", "flag", FEW_NAMES), ("sign", ">", [">", "<", ">="])],
            hint="Fix the first thing that goes wrong.",
            learned="That's a whole game, and you know what every line of it does.", world="harbor"),
    ],
}

# the level he plays when everything is fixed, and how many bugs fly around in it. He can jump two boxes high,
# and he only fits under a box in the air when the ground on both sides of it is flat
PLAY = {
    1: """
     C
        CC
T CC   CCCC
####~~~#####
""",
    2: """
    CC    C
  C      CC
T C    C CCC
####~~~#####
""",
    3: """
  C  CC
 CC        C
TCCC    C  C
####~~~#####
""",
    4: """
    C  C
  C       CC
TCC      CCC
####~~~~~###
""",
}
BUGS_THAT_FLY = {1: 0, 2: 0, 3: 1, 4: 2}
