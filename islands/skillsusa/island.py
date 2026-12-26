"""SkillsUSA. Ads in the sky, a cartoon, a panther out of scrap metal and a very long bridge."""
from grape import island, on_talk, person
from vine import get, say, until

from bridge import LetItRun
from cartoon import Cartoon
from sky import LookUp
from weld import HoldStill


def job(year):
    return {1: LookUp, 2: Cartoon, 3: HoldStill, 4: LetItRun}[year](year)


island(
    host="host",
    game=job,
    find="Go up the stairs and talk to {host}. She runs SkillsUSA.",
    hello={
        1: ["Hi, I'm {host}. SkillsUSA is a club with contests in real jobs, like coding, cooking or welding.",
            "Today we practice advertising design. You get an ad, and you copy it into the sky with a plane and smoke.",
            "When people can tell what it is, they come to look. Can you fill the whole pier before it's dark?"],
        2: ["There's a contest for 2D animation at state, so this year we're making a cartoon.",
            "You play the mouse first, then the cat that's after it, then the dog. Can you catch yourself?"],
        3: ["State has a welding contest too, so we're building our iron panther a giant sister out of scrap metal.",
            "You're the welder. Hold the flame on a dot until it's white, then let go. Can you put her together?"],
        4: ["We're at state for programming, and our giant iron panther has to cross a very long bridge by sunrise.",
            "She does every line in your program, again and again. When one is red, change it. Can you get her across?"],
    },
    after={
        1: ["The whole town saw your panther. She looks just like our iron one over there.",
            "Just come to a meeting, {days} at {start time} in {where}. Next year we make a cartoon."],
        2: ["I like the dog. He can't stop.",
            "There are contests for video games and robots too. Next year we weld a giant sister for our iron panther."],
        3: ["She purrs. I didn't know metal could do that.",
            "At state the welders, cooks and programmers are all in one place. Next year she runs on your program."],
        4: ["One of the judges wants to pet her.",
            "At state in 2026, BLHS took first and third in programming. If you want to try it, ask in {where}."],
        "senior": ["Who's going to pet the panther now?"],
    },
    again="Do you want another try at this year's contest?",
    lost="Almost nobody gets it on the first try. Talk to me when you're ready for the second one.",
    tips={
        1: ["Hold Space and aim a little ahead of the plane. The brightest lantern is always the next one."],
        2: ["Don't run behind the mouse. The pencil shows where it's going, so wait for it there."],
        3: ["Listen to the flame. When the sound stops going up, let go."],
        4: ["When it's red, look what's standing there. She jumps over the stones and ducks under the beams."],
    },
    visitor="Only people in SkillsUSA can do this with us today. You can still look around.",
    board=["SkillsUSA: {days}, {time}, {where}.",
           "April 2026 at state: gold and bronze in Computer Programming.",
           until("2027-03-27", "State is March 25 to 27 at Clover Park Technical College in Lakewood."),
           until("2027-06-25", "Nationals are June 21 to 25 in Atlanta."),
           "Some of the state contests: 2D animation, cooking, robots, welding, video games, sign language."],
    badges=["skillsusa-house", "skillsusa-cartoon", "skillsusa-panther", "skillsusa-bridge"],
)

person("animator", "girl-black-headscarf", at=(296, 360), facing="east", label="A girl with a flipbook")
person("cook", "boy-blond-letterman", at=(334, 272), facing="south", label="A boy at the cooking workshop")
person("freshman", "boy-teal-hat", at=(195, 321), facing="north-east", label="A boy in a teal hat")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("animator")
def animator():
    # first the pigeon, then the panther next to her, who really does blink, and then something that can't
    yield from says("animator",
                    "I'm drawing a pigeon for the animation contest. Do pigeons blink?",
                    "I drew the pigeon sixty times and he still looks mad.",
                    "I'm drawing our iron panther this year. I'm pretty sure she just blinked.",
                    "I'm drawing a chair this year. It doesn't move.")


@on_talk("cook")
def cook():
    # something's in the oven behind him and he has forgotten how long
    yield from says("cook",
                    "I'm practicing for the cooking contest. Does it smell burned out here too?",
                    "Did you see a spoon? A big one.",
                    "I gave them my frying pan for the new panther. I hope she likes it.",
                    "Can you eat soup? I made a lot of soup.")


@on_talk("freshman")
def freshman():
    # he reads the board and looks for the room, a whole year long, and now it's his
    yield from says("freshman",
                    "I'm looking for {where}. Is this it?",
                    "The club meets in {where}, and I sat in the wrong room for a whole meeting.",
                    "They took the bell out of our hallway for the new panther. Now nobody knows when class is over.",
                    "There's a freshman in my chair.")
