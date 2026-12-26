"""The plays the club puts on. Somebody here made them up, so they aren't real shows.

A scene has how many beats go by in a minute, how many beats it lasts, and its lines. A line is the
beat, who does something, and what. A line in capitals is a cue, so that one is for the booth. LIGHTNING is
two cues at once, the thunder and a flash of light.
"""

SCENES = {
    # the first year: The Knight, the Queen and the Dragon
    "castle": (112, 24, """
        0   knight  says I'm not scared of a dragon.
        4   THUNDER
        6   queen   says He's louder than the student section.
        8   LIGHTS  red
        10  queen   says And he breathes fire.
        12  LIGHTS  day
        13  knight  says Where does he live?
        16  LIGHTS  night
        17  queen   says In the forest, down the hill.
        20  ROPES
        22  knight  says Are you coming with me?"""),
    "forest": (124, 28, """
        0   knight  goes 200
        2   knight  says It's very quiet in here.
        4   THUNDER
        6   knight  says Never mind.
        8   LIGHTS  red
        9   dragon  sneaks
        10  queen   says What was that?
        12  THUNDER
        16  LIGHTS  dark
        17  queen   says Who turned the lights off?
        20  LIGHTS  night
        22  knight  says That's not funny.
        24  THUNDER"""),
    "dragon": (88, 12, """
        0   dragon  comes 330
        0   knight  goes 150
        0   queen   goes 480
        2   LIGHTS  red
        3   dragon  says Who's in my forest?
        5   THUNDER
        7   LIGHTS  red
        8   dragon  says I ate a whole food truck and I'm still hungry!
        10  THUNDER"""),
    "tape": (104, 14, """
        0   hand    goes 250
        1   hand    says Where's the tape?
        3   queen   says I don't know, ask the wood shop!
        5   ROPES
        5   hand    tapes
        6   dragon  says Ow! That's my ear.
        8   hand    goes 60
        10  CURTAIN open
        11  dragon  says Is it on right?"""),
    "crown": (150, 28, """
        0   knight  goes 170
        0   dragon  goes 270
        0   queen   goes 460
        2   queen   says I'll sing him to sleep.
        5   LIGHTS  pink
        6   queen   sings
        11  dragon  sleeps
        13  LIGHTS  night
        15  queen   steals
        20  THUNDER
        21  dragon  wakes
        24  LIGHTS  red
        25  dragon  says MY CROWN!"""),
    "storm": (104, 25, """
        0   queen   goes 494
        1   THUNDER
        2   knight  goes 420
        3   LIGHTS  dark
        4   LIGHTS  red
        4   dragon  comes 240
        6   ROPES
        7   THUNDER
        8   knight  goes 190
        9   LIGHTS  night
        10  THUNDER
        10  dragon  comes 420
        12  LIGHTS  red
        13  THUNDER
        14  knight  goes 430
        15  ROPES
        16  THUNDER
        16  dragon  comes 230
        18  LIGHTS  dark
        19  LIGHTS  red
        20  THUNDER
        21  ROPES
        22  LIGHTS  day
        24  THUNDER"""),
    "end": (100, 11, """
        1   dragon  says I only wanted to wear it once.
        4   LIGHTS  pink
        5   queen   says You could have asked me.
        9   CURTAIN shut"""),

    # the second year: The Dragon Goes to Homecoming
    "homecoming": (100, 15, """
        5   CURTAIN open
        6   queen   says It's homecoming!
        8   LIGHTS  day
        10  knight  says Is the new part of the school done yet?
        12  ROPES
        13  queen   says Wow, that was fast."""),
    "asking": (112, 32, """
        0   knight  goes 510
        0   queen   goes 200
        1   queen   says Nobody asked me to homecoming yet.
        4   LIGHTNING
        5   dragon  comes 330
        6   dragon  says Hi. Do you want to go with me?
        8   LIGHTS  red
        10  dragon  says Sorry. I'm nervous.
        12  LIGHTS  day
        13  knight  says But he's from down the hill!
        16  LIGHTNING
        18  queen   says Okay, but no fire at the parade.
        20  LIGHTS  pink
        24  LIGHTNING
        25  dragon  says YES!
        26  LIGHTS  day
        28  ROPES
        29  knight  says Come on, the parade's starting!"""),
    "parade": (208, 60, """
        0   dragon  goes 330
        2   queen   goes 170
        4   knight  goes 490
        9   THUNDER
        11  dragon  says Sorry. That was my stomach.
        18  ROPES
        20  queen   says Look, Food Truck Alley!
        22  dragon  goes 260
        27  LIGHTS  red
        30  dragon  says Who wants a hot corn dog?
        36  LIGHTS  day
        39  knight  says He ate the whole truck!
        45  THUNDER
        47  dragon  says Excuse me.
        54  LIGHTS  night"""),
    "slow_dance": (170, 48, """
        0   knight  goes 210
        0   queen   goes 260
        0   dragon  goes 440
        3   LIGHTS  pink
        4   queen   dances 40
        5   knight  dances 18
        8   LIGHTS  night
        12  dragon  says Nobody ever dances with me.
        17  THUNDER
        20  LIGHTS  dark
        22  dragon  says Now I can't even see it.
        29  LIGHTS  night
        32  queen   goes 370
        34  queen   says Come on, big guy.
        38  LIGHTNING
        40  dragon  says ME?
        44  LIGHTS  pink"""),
    "king": (120, 20, """
        0   knight  goes 200
        0   queen   goes 340
        2   queen   says And your homecoming king is...
        6   queen   waits
        5   LIGHTS  dark
        10  LIGHTNING
        11  dragon  crowned
        12  LIGHTS  day
        13  dragon  says I didn't even have to steal it!
        16  THUNDER
        18  knight  says I want a recount."""),
    "party": (138, 34, """
        0   everybody dances 33
        1   LIGHTNING
        3   LIGHTS  pink
        5   ROPES
        7   LIGHTS  night
        9   LIGHTNING
        11  LIGHTS  pink
        12  LIGHTS  red
        14  THUNDER
        15  THUNDER
        17  LIGHTNING
        19  ROPES
        20  LIGHTS  dark
        22  LIGHTS  pink
        24  THUNDER
        25  LIGHTNING
        27  ROPES
        29  LIGHTS  day
        31  THUNDER
        32  LIGHTNING"""),
    "midnight": (100, 11, """
        1   dragon  says Can I keep the crown?
        4   LIGHTS  night
        5   queen   says Until next year.
        9   CURTAIN shut"""),

    # the third year, at state in Seattle: The Dragon Wants to Sing
    "seattle": (100, 15, """
        5   CURTAIN open
        6   queen   says Hello, Seattle!
        8   LIGHTS  day
        10  knight  says Where did we put the castle?
        12  ROPES
        13  queen   says How did we get that on the bus?"""),
    "duet": (120, 34, """
        0   knight  goes 160
        0   queen   goes 450
        0   queen   sings
        5   LIGHTS  pink
        7   dragon  comes 330
        9   THUNDER
        11  dragon  says I want to sing too!
        14  LIGHTS  day
        16  dragon  sings
        20  THUNDER
        22  knight  says I can feel that in my helmet.
        24  THUNDER
        27  LIGHTS  dark
        28  queen   says He sang the lights out!
        31  LIGHTS  day
        32  queen   says Maybe practice a little?"""),
    "practice": (138, 48, """
        0   queen   goes 480
        0   knight  goes 150
        2   dragon  goes 330
        4   LIGHTS  night
        6   dragon  says La.
        8   THUNDER
        12  dragon  says La la.
        14  THUNDER
        16  THUNDER
        19  knight  says Is that a bear?
        22  LIGHTS  dark
        24  THUNDER
        27  LIGHTS  night
        30  ROPES
        32  queen   says Now even the trees are leaving.
        36  LIGHTS  day
        38  knight  says Wait, we still need somebody loud for the storm!
        42  dragon  says I can be loud.
        44  LIGHTNING"""),
    "big_song": (104, 25, """
        1   LIGHTNING
        2   dragon  sings
        3   LIGHTS  dark
        4   LIGHTS  red
        6   THUNDER
        7   LIGHTNING
        9   ROPES
        10  LIGHTS  pink
        12  LIGHTNING
        13  dragon  sings
        14  LIGHTS  night
        15  THUNDER
        16  THUNDER
        18  ROPES
        19  LIGHTS  red
        20  LIGHTNING
        22  LIGHTS  day
        24  LIGHTNING"""),
    "superior": (100, 13, """
        1   dragon  says Was I good?
        4   queen   says You were superior.
        7   LIGHTS  pink
        8   knight  says And very loud.
        11  CURTAIN shut"""),

    # the last night. It's the first play again, because everybody asked for it
    "last_castle": (112, 29, """
        0   knight  says I'm still not scared of a dragon.
        3   THUNDER
        5   queen   says Still louder than the student section.
        7   LIGHTS  red
        9   queen   says And he still breathes fire.
        11  LIGHTS  day
        12  knight  says Where does he live?
        15  LIGHTS  night
        16  queen   says Same place as every year.
        19  ROPES
        21  knight  waves
        24  THUNDER
        25  knight  says Down the hill. Got it.
        28  LIGHTS  dark"""),
    "last_forest": (124, 29, """
        0   knight  goes 200
        1   knight  says It's always so quiet in here.
        4   THUNDER
        6   knight  says And then it isn't.
        8   LIGHTS  night
        9   dragon  sneaks
        12  THUNDER
        14  queen   yawns
        16  LIGHTS  dark
        18  queen   says Who keeps doing that?
        20  LIGHTS  night
        24  THUNDER
        28  LIGHTS  red"""),
    "last_dragon": (88, 11, """
        0   dragon  comes 330
        0   knight  goes 150
        0   queen   goes 480
        2   THUNDER
        3   dragon  says Oh, you two again.
        5   LIGHTS  dark
        7   LIGHTS  red
        8   dragon  says I haven't eaten since lunch!
        10  THUNDER"""),
    "last_crown": (150, 45, """
        0   knight  goes 170
        0   dragon  goes 270
        1   dragon  says I like this crown.
        2   queen   goes 460
        4   LIGHTS  pink
        6   queen   sings
        9   LIGHTS  night
        12  knight  waves
        15  ROPES
        16  dragon  sleeps
        18  knight  says It works every year.
        21  LIGHTS  dark
        23  queen   steals
        26  LIGHTS  night
        28  queen   yawns
        32  ROPES
        37  THUNDER
        38  dragon  wakes
        42  LIGHTS  red
        43  dragon  says MY CROWN!"""),
    "last_storm": (104, 25, """
        0   queen   goes 494
        1   THUNDER
        2   knight  goes 420
        3   LIGHTS  dark
        4   LIGHTS  red
        4   dragon  comes 240
        6   ROPES
        7   THUNDER
        8   knight  goes 190
        9   LIGHTS  night
        10  THUNDER
        10  dragon  comes 420
        12  LIGHTS  red
        13  THUNDER
        14  knight  goes 430
        15  ROPES
        16  THUNDER
        16  dragon  comes 230
        18  LIGHTS  dark
        19  LIGHTS  red
        20  THUNDER
        22  LIGHTS  day
        24  THUNDER"""),
    "last_end": (100, 9, """
        0   dragon  says I only wanted to wear it once.
        3   LIGHTS  pink
        4   queen   says You've worn it for four years!
        7   CURTAIN shut"""),
}


def read(name):
    """The lines of a scene as (seconds, who, what), and how many seconds it lasts."""
    speed, beats, text = SCENES[name]
    lines = [(0, "beat", 60 / speed)]
    for line in text.strip().split("\n"):
        beat, who, what = (line.split(None, 2) + [""])[:3]
        at = int(beat) * 60 / speed
        lines += [(at, "THUNDER", ""), (at, "LIGHTS", "flash")] if who == "LIGHTNING" else [(at, who, what)]
    return lines, beats * 60 / speed
