"""The music the band plays.

A song has a line of notes for every instrument. C4 is a note, and the number says how
high it is. Every note lasts one beat, *2 makes it two beats and /2 half of one. A - is
a beat of silence, an x is one hit on a drum, and a | only shows where a bar ends.
"""


class Piece:
    def __init__(self, name, by, speed, mine, band, length=0, holds=()):
        self.name = name
        self.by = by
        self.speed = speed      # how many beats go by in a minute
        self.mine = mine        # what you play
        self.band = band        # what everybody else plays
        self.length = length    # how many beats it has, for the conductor
        self.holds = dict(holds)


def times(n, bars):
    """The same bars n times."""
    return " ".join([bars] * n)


# ---- your first year, on the trombone

BUNS = Piece(
    "Hot Cross Buns", "Almost everybody in band learns this one first.", 88,
    "D3 C3 Bb2*2 | D3 C3 Bb2*2 | Bb2/2 Bb2/2 Bb2/2 Bb2/2 C3/2 C3/2 C3/2 C3/2 | D3 C3 Bb2*2",
    {
        "clarinet": "F4 Eb4 D4*2 | F4 Eb4 D4*2 | D4/2 D4/2 D4/2 D4/2 Eb4/2 Eb4/2 Eb4/2 Eb4/2 | F4 Eb4 D4*2",
        "flute": "Bb5 A5 Bb5*2 | Bb5 A5 Bb5*2 | - F5 - A5 | Bb5 A5 Bb5*2",
        "tuba": "Bb1 F2 Bb1*2 | Bb1 F2 Bb1*2 | Bb1 Bb1 F2 F2 | Bb1 F2 Bb1*2",
        "bass-drum": "x - x - | x - x - | x - x - | x x x -",
        "snare": "- x - x | - x - x | x/2 x/2 x x/2 x/2 x | x x x -",
        "cymbal": "-*14 x",
    })

ODE = Piece(
    "Ode to Joy", "Beethoven couldn't hear anymore when he wrote this.", 112,
    """D3 D3 Eb3 F3 | F3 Eb3 D3 C3 | Bb2 Bb2 C3 D3 | D3*1.5 C3/2 C3*2
       D3 D3 Eb3 F3 | F3 Eb3 D3 C3 | Bb2 Bb2 C3 D3 | C3*1.5 Bb2/2 Bb2*2
       C3 C3 D3 Bb2 | C3 D3/2 Eb3/2 D3 Bb2 | C3 D3/2 Eb3/2 D3 C3 | Bb2 C3 F3*2
       D3 D3 Eb3 F3 | F3 Eb3 D3 C3 | Bb2 Bb2 C3 D3 | C3*1.5 Bb2/2 Bb2*2""",
    {
        "clarinet": """-*16
            Bb4 Bb4 C5 D5 | D5 C5 Bb4 A4 | F4 F4 A4 Bb4 | A4*1.5 F4/2 F4*2
            A4 A4 Bb4 F4 | A4 Bb4/2 C5/2 Bb4 F4 | A4 Bb4/2 C5/2 Bb4 A4 | G4 G4 A4*2
            Bb4 Bb4 C5 D5 | D5 C5 Bb4 A4 | F4 F4 A4 Bb4 | A4*1.5 F4/2 F4*2""",
        "horn": """F3*4 | F3*3 A3 | F3*4 | F3*4
            F3*4 | F3*3 A3 | F3*4 | A3*2 F3*2
            A3*2 F3*2 | A3*2 F3*2 | A3*2 F3*2 | Bb3 Bb3 A3*2
            F3*4 | F3*3 A3 | F3*4 | A3*2 F3*2""",
        "tuba": """Bb1*2 Bb1*2 | F2*2 F2*2 | Bb1*2 F2*2 | Bb1 F2 F2*2
            Bb1 F2 Bb1 F2 | F2 C2 F2 C2 | Bb1 D2 F2 F2 | F2*2 Bb1*2
            F2*2 Bb1*2 | F2*2 Bb1*2 | F2*2 Bb1 D2 | G2 C2 F2*2
            Bb1 F2 Bb1 F2 | F2 C2 F2 C2 | Bb1 D2 F2 F2 | F2*2 Bb1*2""",
        "flute": """-*48
            D6 D6 Eb6 F6 | F6 Eb6 D6 C6 | Bb5 Bb5 C6 D6 | C6*1.5 Bb5/2 Bb5*2""",
        "bass-drum": """-*16
            x - x - | x - x - | x - x - | x - x -
            x - x - | x - x - | x - x - | x x x -
            x - x - | x - x - | x - x - | x - x -""",
        "snare": """-*16
            - x - x | - x - x | - x - x | - x - x
            - x - x | - x - x | - x - x | x/2 x/2 x/2 x/2 x/2 x/2 x
            - x - x | - x - x | - x - x | - x x -""",
        "cymbal": "-*48 x*4 -*10 x",
    })

# the whole tune, eight bars where you play whatever you like, and the end of the tune again
SAINTS = Piece(
    "When the Saints Go Marching In", "There's a solo in the middle, and it's yours.", 152,
    """- Bb2 D3 Eb3 | F3*4 | - Bb2 D3 Eb3 | F3*4
       - Bb2 D3 Eb3 | F3*2 D3*2 | Bb2*2 D3*2 | C3*4
       - D3 D3 C3 | Bb2*3 Bb2 | D3*2 F3 F3 | F3 Eb3*3
       -*2 D3 Eb3 | F3*2 D3*2 | Bb2*2 C3*2 | Bb2*4
       -*32
       - D3 D3 C3 | Bb2*3 Bb2 | D3*2 F3 F3 | F3 Eb3*3
       -*2 D3 Eb3 | F3*2 D3*2 | Bb2*2 C3*2 | Bb2*4""",
    {
        "tuba": """-*4 | Bb1*2 F2*2 | Bb1*2 F2*2 | Bb1*2 F2*2
            Bb1*2 F2*2 | Bb1*2 F2*2 | Bb1*2 F2*2 | F2*2 C2*2
            F2*2 C2*2 | Bb1*2 F2*2 | Bb1*2 D2*2 | Eb2*2 Bb1*2
            Eb2*2 Bb1*2 | Bb1*2 F2*2 | F2*2 C2*2 | Bb1 F2 Bb1 -
            Bb1*2 F2*2 | Bb1*2 F2*2 | Bb1*2 F2*2 | F2*2 C2*2
            F2*2 C2*2 | F2*2 C2*2 | Bb1*2 F2*2 | Bb1 C2 D2 F2
            F2*2 C2*2 | Bb1*2 F2*2 | Bb1*2 D2*2 | Eb2*2 Bb1*2
            Eb2*2 Bb1*2 | Bb1*2 F2*2 | F2 G2 A2 F2 | Bb1 F2 Bb1 -""",
        "clarinet": """-*4 | - D4 - D4 | - D4 - D4 | - D4 - D4
            - D4 - D4 | - D4 - D4 | - D4 - D4 | - Eb4 - Eb4
            - C4 - C4 | - D4 - D4 | - Ab4 - Ab4 | - G4 - G4
            - G4 - G4 | - D4 - D4 | - D4 - Eb4 | D4 D4 D4 -
            - D4 - D4 | - D4 - D4 | - D4 - D4 | - Eb4 - Eb4
            - Eb4 - Eb4 | - Eb4 - Eb4 | - D4 - D4 | - D4 - D4
            - C4 - C4 | - D4 - D4 | - Ab4 - Ab4 | - G4 - G4
            - G4 - G4 | F4*2 D4*2 | D4*2 Eb4*2 | D4 D4 F4 -""",
        "clarinet 2": """-*4 | - Bb3 - Bb3 | - Bb3 - Bb3 | - Bb3 - Bb3
            - Bb3 - Bb3 | - Bb3 - Bb3 | - Bb3 - Bb3 | - A3 - A3
            - A3 - A3 | - Bb3 - Bb3 | - D4 - D4 | - Bb3 - Bb3
            - Bb3 - Bb3 | - Bb3 - Bb3 | - Bb3 - A3 | Bb3 Bb3 Bb3 -
            - Bb3 - Bb3 | - Bb3 - Bb3 | - Bb3 - Bb3 | - A3 - A3
            - A3 - A3 | - A3 - A3 | - Bb3 - Bb3 | - Bb3 - Bb3
            - A3 - A3 | - Bb3 - Bb3 | - D4 - D4 | - Bb3 - Bb3
            - Bb3 - Bb3 | D4*2 Bb3*2 | Bb3*2 A3*2 | Bb3 Bb3 D4 -""",
        "horn": """-*4 | F3*4 | F3*4 | F3*4 | F3*4 | F3*4 | F3*4 | Eb3*4
            F3*4 | F3*4 | Ab3*4 | G3*4 | G3*4 | F3*4 | F3*2 Eb3*2 | D3 D3 D3 -
            -*32
            F3*4 | F3*4 | Ab3*4 | G3*4 | G3*4 | F3*4 | F3*2 Eb3*2 | D3 D3 D3 -""",
        "flute": """-*4 | -*2 D5/2 F5/2 Bb5 | -*4 | -*2 Bb5/2 F5/2 D5
            -*4 | -*4 | -*4 | -*2 C5/2 Eb5/2 A5
            -*4 | -*4 | -*4 | -*2 G5/2 Bb5/2 Eb6
            -*4 | -*4 | -*4 | Bb5/2 F5/2 D5/2 F5/2 Bb5 -
            -*32
            - D6 D6 C6 | Bb5*3 Bb5 | D6*2 F6 F6 | F6 Eb6*3
            -*2 D6 Eb6 | F6*2 D6*2 | Bb5*2 C6*2 | Bb5/2 F5/2 D5/2 F5/2 Bb5 -""",
        "bass-drum": "-*4 " + times(14, "x - x -") + " x x x - " + times(15, "x - x -") + " x x x -",
        "snare": "x x x/2 x/2 x " + times(14, "- x - x/2 x/2") + " x x x - " + times(7, "- x - x/2 x/2")
                 + " x/2 x/2 x/2 x/2 x/2 x/2 x/2 x/2 " + times(7, "- x - x/2 x/2") + " x x x -",
        "cymbal": "-*4 x*60 x*32 x*30 x",
    })
# the beats of it that are the solo, and what it sounds like when you get every gold note
SOLO = (64, 96)
SOLO_TUNE = """D3 F3 G3 F3 | D3 Bb2 D3 - | F3 G3 F3 D3 | C3 Eb3 C3 -
    A2 C3 Eb3 F3 | G3 F3 Eb3 C3 | Bb2 D3 F3 G3 | F3 D3 - -"""


# ---- your second year, on the drums. boom is the bass drum on one and three, and chick the snare on two and four

BOOM, CHICK, CHICKA = "x - x - ", "- x - x ", "- x/2 x/2 - x "
OOM, PAH = "-/2 A3/2 -/2 A3/2", "-/2 Bb3/2 -/2 Bb3/2"
OOM2, PAH2 = "-/2 F3/2 -/2 F3/2", "-/2 E3/2 -/2 E3/2"
KICKS = """F4*2 | G4/2 Bb4/2 A4/2 G4/2 | C5 C5 | C5/2 D5/2 A4/2 Bb4/2
    G4 G4 | G4/2 Bb4/2 A4/2 G4/2 | F4/2 F5/2 E5/2 D5/2 | C5/2 Bb4/2 A4/2 G4/2
    F4*2 | G4/2 Bb4/2 A4/2 G4/2 | C5 C5 | C5/2 D5/2 A4/2 Bb4/2
    G4 G4 | G4/2 Bb4/2 A4/2 G4/2 | F4/2 C5/2 G4/2 A4/2 | F4*2"""

CANCAN = Piece(
    "The Can-can", "Offenbach wrote it for dancers who kick really high.", 134,
    {
        "bass-drum": times(7, BOOM) + " x - - - - - x - " + times(3, BOOM) + " - - x - " + times(2, BOOM) + " x - - -",
        "snare": times(7, CHICK) + " - x - - " + times(7, CHICKA) + " - x/2 x/2 - -",
        "cymbal": "-*30 x - x -*15 x -*13 x -",
    },
    {
        "clarinet": times(2, KICKS),
        "trumpet": "-*32 " + KICKS,
        "flute": """-*32 F5*2 | G5/2 Bb5/2 A5/2 G5/2 | C6 C6 | C6/2 D6/2 A5/2 Bb5/2
            G5 G5 | G5/2 Bb5/2 A5/2 G5/2 | F5/2 F6/2 E6/2 D6/2 | C6/2 Bb5/2 A5/2 G5/2
            F5*2 | G5/2 Bb5/2 A5/2 G5/2 | C6 C6 | C6/2 D6/2 A5/2 Bb5/2
            G5 G5 | G5/2 Bb5/2 A5/2 G5/2 | F5/2 C6/2 G5/2 A5/2 | F5*2""",
        "tuba": times(2, """F2 C2 | C2 G2 | F2 C2 | F2 C2 | C2 G2 | C2 G2 | F2 C2 | C2 C2
            F2 C2 | C2 G2 | F2 C2 | F2 C2 | C2 G2 | C2 G2 | F2 C2 | F2 F2"""),
        "horn": times(2, " ".join([OOM, PAH, OOM, OOM, PAH, PAH, OOM, PAH, OOM, PAH, OOM, OOM, PAH, PAH, "-/2 A3/2 -/2 Bb3/2", "A3 A3"])),
        "horn 2": times(2, " ".join([OOM2, PAH2, OOM2, OOM2, PAH2, PAH2, OOM2, PAH2, OOM2, PAH2, OOM2, OOM2, PAH2, PAH2, "-/2 F3/2 -/2 E3/2", "F3 F3"])),
    })

GALLOP = """C4/2 C4/4 C4/4 C4/2 C4/4 C4/4 | F4/2 G4/2 A4/2 C4/4 C4/4 | C4/2 C4/4 C4/4 F4/2 A4/4 A4/4 | G4/2 E4/2 C4/2 C4/4 C4/4
    C4/2 C4/4 C4/4 C4/2 C4/4 C4/4 | F4/2 G4/2 A4/2 F4/4 A4/4 | C5*1.25 Bb4/4 A4/4 G4/4 |"""
STORM = """A4/2 A4/4 A4/4 A4/2 A4/4 A4/4 | A4/2 D5/2 A4/2 D5/2 | A4/2 D5/2 A4/2 G4/2 | F4/2 E4/2 D4/2 A4/4 A4/4
    A4/2 A4/4 A4/4 A4/2 A4/4 A4/4 | A4/2 D5/2 A4/2 D5/2 | A4/2 D5/2 C5/2 B4/2 | C5/2 B4/2 C5/2 C4/4 C4/4"""
HIGH_GALLOP = """C5/2 C5/4 C5/4 C5/2 C5/4 C5/4 | F5/2 G5/2 A5/2 C5/4 C5/4 | C5/2 C5/4 C5/4 F5/2 A5/4 A5/4 | G5/2 E5/2 C5/2 C5/4 C5/4
    C5/2 C5/4 C5/4 C5/2 C5/4 C5/4 | F5/2 G5/2 A5/2 F5/4 A5/4 | C6*1.25 Bb5/4 A5/4 G5/4 |"""
RIDE = """F2 C2 | F2 C2 | F2 C2 | C2 G2 | F2 C2 | F2 C2 | C2 C2 |"""
UPS, UPS2 = "-/2 A3/2 -/2 A3/2 ", "-/2 F3/2 -/2 F3/2 "
DOWNS, DOWNS2 = "-/2 Bb3/2 -/2 Bb3/2 ", "-/2 E3/2 -/2 E3/2 "

TELL = Piece(
    "William Tell", "Rossini wrote this one to sound like horses running.", 140,
    {
        "bass-drum": "- - " + times(4, BOOM) + " - - x - " + times(3, BOOM) + times(2, " - - x - " + BOOM) + " - - x - " + times(3, BOOM) + " - -",
        "snare": "- - " + times(4, CHICK) + " " + times(4, "- x/2 x/2 - x/2 x/2") + " " + times(4, CHICK) + " " + times(4, "- x/2 x/2 - x/2 x/2") + " - -",
        "cymbal": "-*18 x -*15 x -*7 x -*7 x -*15 x -",
    },
    {
        "trumpet": "-*1.5 C4/4 C4/4 " + GALLOP + " F4/2 A4/2 F4/2 C4/4 C4/4 " + GALLOP + " F4/2 A4/2 F4/2 A4/4 A4/4 "
                   + STORM + " " + GALLOP + " F4/2 A4/2 F4 | F4 -",
        "clarinet": "-*18 " + GALLOP + " F4/2 A4/2 F4/2 A4/4 A4/4 " + STORM + " " + GALLOP + " F4/2 A4/2 F4 | A4 -",
        "flute": "-*17.5 C5/4 C5/4 " + HIGH_GALLOP + " F5/2 A5/2 F5 -*15.5 C5/4 C5/4 " + HIGH_GALLOP + " F5/2 A5/2 F5 | F5 -",
        "tuba": "-*2 " + times(2, RIDE + " F2 F2 ") + "D2 A2 | D2 A2 | D2 A2 | A2 D2 | D2 A2 | D2 A2 | D2 G2 | C2 C2 " + RIDE + " F2 F2 | F2 -",
        "horn": "-*2 " + times(2, times(3, UPS) + DOWNS + times(2, UPS) + "A3 Bb3 A3 A3 ") + times(3, UPS) + "-/2 G3/2 -/2 F3/2 " + times(2, UPS)
                + "-/2 A3/2 -/2 G3/2 G3 Bb3 " + times(3, UPS) + DOWNS + times(2, UPS) + "A3 Bb3 A3 A3 | A3 -",
        "horn 2": "-*2 " + times(2, times(3, UPS2) + DOWNS2 + times(2, UPS2) + "F3 E3 F3 F3 ") + times(3, UPS2) + "-/2 C#3/2 -/2 D3/2 " + times(2, UPS2)
                  + "-/2 F3/2 -/2 F3/2 E3 E3 " + times(3, UPS2) + DOWNS2 + times(2, UPS2) + "F3 E3 F3 F3 | F3 -",
    })

SNEAK = """B2/2 C#3/2 D3/2 E3/2 F#3/2 D3/2 F#3 | F3/2 C#3/2 F3 E3/2 C3/2 E3
    B2/2 C#3/2 D3/2 E3/2 F#3/2 D3/2 F#3/2 B3/2 | A3/2 F#3/2 D3/2 F#3/2 A3*2"""
HIGH_SNEAK = """B3/2 C#4/2 D4/2 E4/2 F#4/2 D4/2 F#4 | F4/2 C#4/2 F4 E4/2 C4/2 E4
    B3/2 C#4/2 D4/2 E4/2 F#4/2 D4/2 F#4/2 B4/2 | A4/2 F#4/2 D4/2 F#4/2 A4*2"""
HIGHEST_SNEAK = """B4/2 C#5/2 D5/2 E5/2 F#5/2 D5/2 F#5 | F5/2 C#5/2 F5 E5/2 C5/2 E5
    B4/2 C#5/2 D5/2 E5/2 F#5/2 D5/2 F#5/2 B5/2 | A5/2 F#5/2 D5/2 F#5/2 A5*2"""
ANSWER = """F#4/2 G#4/2 A#4/2 B4/2 C#5/2 A#4/2 C#5 | D5/2 A#4/2 D5 C#5/2 A#4/2 C#5
    F#4/2 G#4/2 A#4/2 B4/2 C#5/2 A#4/2 C#5 | D5/2 A#4/2 D5 C#5*2"""
FEET = "B1 F#2 B1 F#2 | C#2 G#2 C2 G2 | B1 F#2 B1 F#2 | D2 A2 D2 A2 "
FEET2 = "F#2 C#2 F#2 C#2 | F#2 F#2 F#2 C#2 | F#2 C#2 F#2 C#2 | F#2 F#2 F#2 C#2 "
HUSH = times(4, "-/2 D3/2 ") + " " + times(2, "-/2 F3/2 ") + " " + times(2, "-/2 E3/2 ") + " " + times(4, "-/2 D3/2 ") + " " + times(4, "-/2 F#3/2 ")
HUSH2 = times(4, "-/2 F#3/2 ") + " " + times(2, "-/2 G#3/2 ") + " " + times(2, "-/2 G3/2 ") + " " + times(4, "-/2 F#3/2 ") + " " + times(4, "-/2 A3/2 ")

KING = Piece(
    "In the Hall of the Mountain King", "Grieg wrote it, and it gets faster and faster.", 104,
    {
        "bass-drum": times(12, BOOM) + " - - x - " + times(3, BOOM) + " - - x - " + times(3, BOOM) + " -*12",
        "snare": "-*16 " + times(4, CHICK) + times(4, CHICKA) + times(8, CHICK) + " -*12",
        "cymbal": "-*48 x -*15 x -*15 x - x - x -*8 x -*3",
    },
    {
        "trombone": SNEAK + " " + SNEAK + " -*16 " + SNEAK + " " + SNEAK + " B2 - B2 - B2 -*8 B2*4",
        "bass": FEET + FEET + FEET2 + FEET + FEET + "B1 - B1 - B1 -*8 B1",
        "clarinet": "-*16 " + HIGH_SNEAK + " " + ANSWER + " " + HIGH_SNEAK + " " + HIGH_SNEAK + " F#4 - F#4 - F#4 -*8 B4*4",
        "horn": "-*32 " + times(8, "-/2 A#3/2 ") + times(8, "-/2 A#3/2 ") + " " + HUSH + " " + HUSH + " D3 - D3 - D3 -*8 D3*4",
        "horn 2": "-*32 " + times(8, "-/2 F#3/2 ") + times(8, "-/2 F#3/2 ") + " " + HUSH2 + " " + HUSH2 + " F#3 - F#3 - F#3 -*8 F#3*4",
        "trumpet": "-*48 " + HIGH_SNEAK + " " + HIGH_SNEAK + " B4 - B4 - B4 -*8 B4*4",
        "flute": "-*48 " + HIGHEST_SNEAK + " " + HIGHEST_SNEAK + " B5 - B5 - B5 -*8 B5*4",
        "tuba": "-*48 " + FEET + FEET + "B1 - B1 - B1 -*8 B1*4",
    })


# ---- your third year, on the trumpet. it's a blues, which is the same twelve bars over and over

# the bass walks through them, and everything else is on top of it
WALK = """Bb1 D2 F2 D2 | Eb2 G2 Bb2 G2 | Bb1 D2 F2 G2 | Bb2 Ab2 F2 D2
    Eb2 G2 Bb2 C3 | Db3 Bb2 G2 Eb2 | Bb1 D2 F2 G2 | Bb2 G2 F2 D2 """
WALK_HOME = "F2 A2 C3 A2 | Eb2 G2 Bb2 G2 | Bb1 D2 F2 D2 | Bb1 Bb1 C2 A1 "


def comp(notes):
    """A short chord on one and a bit before three in every bar."""
    return " ".join("%s*.67 -*1 %s*.33 -*2" % (n, n) for n in notes.split()) + " "


COMP, COMP2 = comp("Ab3 G3 Ab3 Ab3 G3 G3 Ab3 Ab3"), comp("D3 Db3 D3 D3 Db3 Db3 D3 D3")
COMP_HOME, COMP2_HOME = comp("A3 G3 Ab3") + "Ab3*.67 -*1 A3*.33 -*2 ", comp("Eb3 Db3 D3") + "D3*.67 -*1 Eb3*.33 -*2 "
# in the last one the whole band stops for two bars, and you go on alone
STOP = " x -*7 "
SWING = "x x*.67 x*.33 "

RIFF = "F4*.67 Ab4*.33 Bb4 - Bb4 | Ab4*.67 F4*.33 Ab4 F4*2 "
HEAD = RIFF + "-*8 " + RIFF + "-*8 Bb4 Ab4*.67 F4*.33 Ab4 F4 | Eb4*.67 F4*.33 Db4 Bb3*2 -*8 "
FILL = "-*2 D4*.67 F4*.33 Ab4 | G4*.67 F4*.33 D4 -*2 "
FILL_UP = "-*2 D5*.67 F5*.33 Ab5 | G5*.67 F5*.33 D5 -*2 "
# the clarinet plays two bars, and then you play them back
CALLS = (
    "F4 Ab4 Bb4*2 -*4 ", "Bb4 Bb4 Ab4 Eb4 | F4*2 -*2 ", "F4 Ab4 F4 Eb4 | Bb3*2 -*2 ",
    "Bb3*.67 Db4*.33 Eb4*.67 Db4*.33 F4*2 -*4 ", "Bb4 Ab4*.67 F4*.33 Ab4 F4 | Eb4*.67 F4*.33 Bb3 -*2 ",
    "Db5 Bb4 Ab4*.67 F4*.33 Eb4*.67 Db4*.33 | Bb3*2 -*2 ",
)
HERS = "".join([call + "-*8 " for call in CALLS])

BLUES = Piece(
    "Zero Period Blues", "Jazz Band meets before school, so everybody wrote this half asleep.", 132,
    HEAD + "".join(["-*8 " + call for call in CALLS]) + "-*48 F4*.67 Ab4*.33 Bb4 Db5 Bb4 | Bb4*4",
    {
        "bass": times(3, WALK + WALK_HOME) + WALK + "F2 -*7 Bb1 D2 F2 D2 | F2 Eb2 C2 A1 Bb1 D2 F2 G2 | Bb2 F2 Bb1*2",
        "horn": times(3, COMP + COMP_HOME) + COMP + "A3*.67 -*7.33 Ab3*.67 -*1 Ab3*.33 -*2 A3*.67 -*1 A3*.33 -*2 Ab3 - Ab3 - -*2 Ab3*2",
        "horn 2": times(3, COMP2 + COMP2_HOME) + COMP2 + "Eb3*.67 -*7.33 D3*.67 -*1 D3*.33 -*2 Eb3*.67 -*1 Eb3*.33 -*2 D3 - D3 - -*2 D3*2",
        "clarinet": times(3, "-*8 " + FILL) + HERS + "-*48 D4 - D4 - -*2 D4*2",
        "clarinet 2": "-*48 " + HERS + "-*56",
        "flute": times(3, "-*8 " + FILL_UP) + "-*144 F5 - F5 - -*2 F5*2",
        "ride": times(3, times(24, SWING)) + times(16, SWING) + STOP + times(4, SWING) + times(2, SWING) + "-*2 x*2",
        "cymbal-short": times(3, times(24, "- x ")) + times(16, "- x ") + "-*8 " + times(4, "- x ") + "- x - x",
        "bass-drum": times(3, times(24, "x - ")) + times(16, "x - ") + STOP + times(4, "x - ") + "x - x - -*2 x",
        "snare": "-*196 x*.33 x*.33 x*.34 x x x",
        "cymbal": "-*198 x*2",
    })
# where the parts of it start: hers and yours, the solo, the two bars where the band stops, and the end
HER_TURN, SOLO_CHORUS, ALONE, LAST_BARS = 48, 144, 176, 192
# the gold notes in the solo
BLUES_SOLO = """F4 Ab4 Bb4 Db5 | Bb4 Ab4 F4 - | Ab4 Bb4 Db5 Eb5 | Db5 Bb4 - -
    Eb5 Db5 Bb4 Ab4 | F4 Ab4 Bb4 - | Bb4 Ab4 F4 Eb4 | F4 Bb3 - -
    Bb3 Db4 Eb4 F4 | Ab4 Bb4 Db5 Eb5 | Db5 Bb4 Ab4 F4 | Bb4 - - -"""


# ---- your last year, when you're the conductor

# three short notes and a long one, for the trumpet, the clarinet, the horn, the trombone and the tuba
FATE = (
    (("G4", "G4", "G3", "G3", "G2"), ("Eb4", "Eb4", "Eb3", "Eb3", "Eb2")),
    (("F4", "F4", "F3", "F3", "F2"), ("D4", "D4", "D3", "D3", "D2")),
)

ODE_AGAIN = Piece(
    "Ode to Joy", "You played this one your first year, and now you conduct it.", 104, None,
    {
        "clarinet": """D4 D4 Eb4 F4 | F4 Eb4 D4 C4 | Bb3 Bb3 C4 D4 | C4*1.5 Bb3/2 Bb3*2
            C4 C4 D4 Bb3 | C4 D4/2 Eb4/2 D4 Bb3 | C4 D4/2 Eb4/2 D4 C4 | Bb3 C4 F4*2
            D5 D5 Eb5 F5 | F5 Eb5 D5 C5 | Bb4 Bb4 C5 D5 | C5*1.5 Bb4/2 Bb4*2""",
        "trumpet": """-*30 F4*2
            D5 D5 Eb5 F5 | F5 Eb5 D5 C5 | Bb4 Bb4 C5 D5 | C5*1.5 Bb4/2 Bb4*2""",
        "horn": """F3*4 | F3*3 A3 | F3*4 | A3*2 F3*2
            A3*2 F3*2 | A3*2 F3*2 | A3*2 F3*2 | Bb3 Bb3 A3*2
            F3*4 | F3*3 A3 | F3*4 | A3*2 F3*2""",
        "trombone": """-*32 | Bb3 Bb3 C4 D4 | D4 C4 Bb3 A3 | D3 D3 Eb3 F3 | Eb3*1.5 D3/2 D3*2""",
        "flute": """-*32 | D6 D6 Eb6 F6 | F6 Eb6 D6 C6 | Bb5 Bb5 C6 D6 | C6*1.5 Bb5/2 Bb5*2""",
        "tuba": """Bb1*2 Bb1*2 | F2*2 F2*2 | Bb1*2 F2*2 | F2*2 Bb1*2
            F2*2 Bb1*2 | F2*2 Bb1*2 | F2*2 Bb1 D2 | G2 C2 F2*2
            Bb1 F2 Bb1 F2 | F2 C2 F2 C2 | Bb1 F2 Bb1 F2 | F2*2 Bb1*2""",
        "timpani": "-*30 F2*2 | Bb2 - F2 - | F2 - F2 - | Bb2 - F2 - | F2 F2 Bb2*2",
        "cymbal": "-*32 x*14 x*2",
    }, 48, {30: ("F4", "C4", "A3", "F3", "F2")})

POMP = Piece(
    "Pomp and Circumstance", "This is the one they play at graduation.", 84, None,
    {
        "trumpet": """Bb4*2 A4/2 Bb4/2 C5 | G4*2 F4*2 | Eb4*2 D4/2 Eb4/2 F4 | C4*4
            D4*2 E4/2 F4 G4/2 | C5*2 F4*2 | Eb5*2 Eb5/2 D5 C5/2 | D5*4
            G4*2 A4/2 Bb4 C5/2 | F4*2 Bb4*2 | Bb4*2 Eb5/2 D5 C5/2 | Bb4*4""",
        "clarinet": """Bb4*2 A4/2 Bb4/2 C5 | G4*2 F4*2 | Eb4*2 D4/2 Eb4/2 F4 | C4*4
            D4*2 E4/2 F4 G4/2 | C5*2 F4*2 | Eb5*2 Eb5/2 D5 C5/2 | D5*4
            G4*2 A4/2 Bb4 C5/2 | F4*2 Bb4*2 | Bb4*2 Eb5/2 D5 C5/2 | Bb4*4""",
        "flute": """-*16
            D5*2 E5/2 F5 G5/2 | C6*2 F5*2 | Eb6*2 Eb6/2 D6 C6/2 | D6*4
            G5*2 A5/2 Bb5 C6/2 | F5*2 Bb5*2 | Bb5*2 Eb6/2 D6 C6/2 | Bb5*4""",
        "horn": """D4*2 C4*2 | Eb4*2 D4*2 | Bb3*2 Bb3*2 | G3*2 A3*2
            Bb3*2 Bb3*2 | A3*2 D4*2 | C4*2 C4*2 | Bb3*4
            Eb4*2 Eb4*2 | D4*2 D4*2 | D4*2 C4*2 | D4*4""",
        "horn 2": """Bb3*2 A3*2 | Bb3*2 Bb3*2 | G3*2 F3*2 | Eb3*2 F3*2
            G3*2 G3*2 | F3*2 Bb3*2 | G3*2 A3*2 | F3*4
            Bb3*2 C4*2 | Bb3*2 Bb3*2 | Bb3*2 A3*2 | Bb3*4""",
        "trombone": """F3*2 F3*2 | G3*2 F3*2 | Eb3*2 D3*2 | C3*2 C3*2
            D3*2 C3*2 | F3*2 F3*2 | Eb3*2 Eb3*2 | D3*4
            G3*2 F3*2 | F3*2 G3*2 | F3*2 F3*2 | F3*4""",
        "tuba": """Bb2*2 A2*2 | G2*2 F2*2 | Eb2*2 D2*2 | C2*2 F2*2
            G2*2 C2*2 | F2*2 D2*2 | Eb2*2 F2*2 | Bb1 F2 Bb1 D2
            Eb2*2 F2*2 | D2*2 G2*2 | F2*2 F2*2 | Bb1*4""",
        "bells": """-*32
            G6*2 A6/2 Bb6 C7/2 | F6*2 Bb6*2 | Bb6*2 Eb7/2 D7 C7/2 | Bb6*4""",
        "timpani": """Bb2 -*3 | -*4 | -*4 | -*2 F2*2 | -*4 | -*4 | -*2 F2 F2 | Bb2*4
            Eb3*2 F2*2 | Bb2*4 | F2 F2 F2/2 F2/2 F2/2 F2/2 | Bb2*4""",
        "snare-soft": times(8, "x - x x/2 x/2") + " " + times(3, "x x/2 x/2 x x/2 x/2") + " x",
        "bass-drum": "-*16 " + times(7, "x - x -") + " x",
        "cymbal": "-*16 x*16 x*12 x*4",
    }, 48, {44: ("Bb4", "F4", "D4", "Bb3", "Bb1")})
