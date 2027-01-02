"""Swim & Dive. Thor is a cat who doesn't like water, and he's on the team anyway."""
from grape import island, on_talk, person
from vine import get, say, until

from medley import FourStrokes
from practice import KeepRight
from seniors import SeniorSplash
from tower import NoSplash


def meet(year):
    return {1: KeepRight, 2: NoSplash, 3: FourStrokes, 4: SeniorSplash}[year](year)


island(
    host="host",
    game=meet,
    find="Talk to {host} up the stairs. He's the swim coach.",
    hello={
        1: ["Hi, I'm {host}, the swim and dive coach. Girls swim in the fall, and boys swim in the winter.",
            "Today is the first practice. Nobody gets cut from this team, so the pool is really full.",
            "Everybody swims in a circle and stays on the right, like cars. Can you get them all to swim behind you?"],
        2: ["Swim and dive is two sports on one team. Today is a big diving meet, and everybody does eleven dives.",
            "Do the dive on the sign. Hold Space to flip, let go, and press it again at the water so nothing splashes."],
        3: ["We made it to state. That's the last meet of the year, with the best swimmers in Washington.",
            "The medley relay is four people and four strokes. The light in the water is our record. Can you beat it?"],
        4: ["It's Senior Night. The seniors walk to the diving board with their families, and then they all jump in.",
            "Tonight nobody wants a clean dive. Get everybody wet, even the girl in the top row with the dry towel."],
    },
    after={
        1: ["I've never seen a whirlpool at practice before.",
            until("2027-08-23", "Nobody gets cut from this team. Girls start August 23, and boys start November 15. Next year you dive.",
                  "Nobody gets cut from this team. Girls start in late August, and boys in November. Next year you dive.")],
        2: ["I got dizzy just from watching you.",
            "At a normal meet a diver does six dives. Only the big ones have eleven. Next year we go to state."],
        3: ["I think the whole hall heard you when you jumped in.",
            "Four boys broke that record in 2025, and it was six years old. Next year it's your Senior Night."],
        4: ["She had a towel and an umbrella up there, and she still got wet.",
            "In 2024 none of the seniors who jumped in was a diver. They all jumped anyway."],
        "senior": ["I'm glad you still tried it this year. Nobody gets cut from this team."],
    },
    again="Do you want to get back in the pool?",
    lost="Everybody gets water in their nose sometimes. Talk to me when you want to try again.",
    tips={
        1: ["Let go of the arrow right after you're past somebody, or you swim into the people who come the other way.",
            "Press Space when the line at the wall lights up, and hold it to swim under people."],
        2: ["The judges only want the dive on the sign. Let go when the number next to you turns gold.",
            "A ring closes on the water. Press Space when it's all the way closed, and nothing splashes."],
        3: ["Don't press faster than the arms go. Watch the hand and press when it goes in.",
            "In butterfly you press Space for the arms, and then again for the kick."],
        4: ["Press when the board is all the way down. Every good one makes you go higher.",
            "Let go in the air to fly farther, and hold Space again before you hit the water."],
    },
    visitor="Only people on the swim team can get in the pool today. You can still look around.",
    board=["Swim and dive has a girls' team in the fall and a boys' team in the winter. Both have a varsity and a JV.",
           until("2027-08-23", "Girls start on Monday, August 23, 2027.", "Girls start in late August."),
           until("2027-11-15", "Boys start on Monday, November 15, 2027.", "Boys start in the middle of November."),
           "No tryouts for girls, and no cuts for boys. You need a physical, a checkup at the doctor, before your first practice.",
           until("2027-02-20", "Boys' state is on February 19 and 20, 2027, at the King County Aquatic Center in Federal Way.",
                 "State is at the King County Aquatic Center in Federal Way.")],
    badges=["swim-relay", "swim-dives", "swim-state", "swim-senior"],
)

person("goggles", "boy-red-hair", at=(263, 361), facing="east", label="A freshman")
person("brother", "brother", at=(247, 319), facing="north-east", label="A little brother")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("swimmer")
def swimmer():
    # she blows the whistle in the first game, and on Senior Night she has the best seat and a dry towel
    yield from says("swimmer",
                    "I blow the whistle at practice today. When I yell kickboards, everybody gets one.",
                    "I'm a swimmer, so I'm not going up on that tower. I watch the divers from down here.",
                    "My race was this morning. Now I'm only here to yell for our relay.",
                    "Everybody in the stands gets wet tonight, so I brought a dry towel and an umbrella.")


@on_talk("goggles")
def goggles():
    # he's gone through the whole box of lost goggles and his aren't in it
    yield from says("goggles",
                    "I've never been on a team before. Nobody gets cut here, so I'm just going to try it.",
                    "I thought a dive is better when it's loud. The judges like it when you can't hear anything.",
                    "On your back you can't see the wall. You count your arms from the little flags, and then you flip.",
                    "I looked for my goggles all day, and they were on my head the whole time.")


@on_talk("brother")
def brother():
    # his sister swims, and he's been here since two o'clock
    yield from says("brother",
                    "My sister's on the swim team. I want to jump in too, but I'm only seven.",
                    "That diving tower is so high. My sister says I can't go up there until I'm in high school.",
                    "I yelled so loud for you at state that the man with the whistle looked at me.",
                    "All the seniors get to jump in today. I want to do that when I'm big.")
