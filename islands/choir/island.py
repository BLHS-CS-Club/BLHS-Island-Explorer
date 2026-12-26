"""Concert Choir. It's all voices: caroling in Tehaleh, a stage that flies to New York, a hotel in Seattle and the state contest."""
from grape import island, on_talk, person
from vine import get, say, until

from flight import Flight
from stairs import Stairs
from street import Street
from window import Window


def concert(year):
    return (Street, Flight, Stairs, Window)[year - 1](year)


# she hears everything, she's half at the piano while she talks, and she never gets to the end because the next chord starts.
# her name is in plan.json, where the sign over her head gets it from
island(
    host="host",
    game=concert,
    find="Talk to {host} on the stage.",
    hello={
        1: ["Hi, I'm {host}, the choir teacher. Concert Choir is a singing class, and anybody can take it.",
            "It's December, and we're caroling in Tehaleh. We sing in front of every house on this street.",
            "Steer your voice into the dark windows, so people wake up and come along. Do you want to lead us?"],
        2: ["This is Chamber Choir. You try out for it, and we go on trips. Tonight we're singing our way to New York.",
            "The song can't stop, so one side sings while the other side breathes. Can you tell them when?"],
        3: ["This is Vocal Persuasion, our jazz choir. Tonight we're singing in a big hotel in Seattle.",
            "Every step of the stairs is a note. Hop on the one that lights up, right on the beat. Can you start us off?"],
        4: ["This is the state contest in Ellensburg. You sing with three friends, and nobody conducts.",
            "When a voice is off, its ring of the window is turned. Turn it back until the picture fits. Can you do that?"],
    },
    after={
        1: ["I didn't know so many dogs lived on that street.",
            "You pick Concert Choir with your classes in the spring, and nobody has to try out. Next year it's New York."],
        2: ["There's still a goose on our stage.",
            "In 2023 there was a concert in our theater to pay for a real trip to New York. Next year we sing in a hotel."],
        3: ["I think the Mouse King wants to join.",
            "The choir really sang in a hotel in Seattle in 2024. You try out in the spring. Next year it's state."],
        4: ["Did you hear the fifth voice? Nobody sang that one. It's there when a chord is exactly right.",
            "You can't just sign up for state. You have to win one of 22 regional contests first."],
        "senior": ["You found us in your last year, and that's fine. The December concert is free, so come and listen."],
    },
    again="Do you want to sing that one again?",
    lost="That's fine, it's hard the first time. Talk to me when you want to try again.",
    tips={
        1: ["The higher the window, the higher you steer. Go around the ones where somebody's asleep."],
        2: ["Don't hold both sides all the time. Switch before the little lamps under them go out."],
        3: ["Watch the two lights on the next step. When they meet in the middle, you have to land there."],
        4: ["Look for the ring that rattles. Let go a little early, and then it falls into its place by itself."],
    },
    visitor="Only people in choir can sing with us tonight. You can still look around.",
    board=["Concert Choir is a class for the whole year. Anybody from 9th to 12th grade can take it without trying out.",
           "Freshman Treble Choir is only for 9th grade. You try out for Treble, Chamber and Jazz Choir in the spring.",
           "The winter concert is in the PAC, our theater, in the middle of December, and it's free.",
           until("2027-04-24", "State contest: April 23 and 24, 2027, Central Washington University, Ellensburg.",
                 "The state contest is every spring at Central Washington University in Ellensburg."),
           "Thank you to The Coats, who sang in the PAC on December 18, 2026 to raise money for our choirs."],
    badges=["choir-windows", "choir-new-york", "choir-mouse-king", "choir-fifth-voice"],
)

person("alto", "girl-red-braids", at=(146, 264), facing="north-west", label="An alto")
person("tenor", "boy-knit-hat", at=(100, 352), facing="north-west", label="A tenor")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("alto")
def alto():
    # there are four coats on the rack, and she's had her eye on the yellow one since ninth grade
    yield from says("alto",
                    "I'm an alto, so I sing the lower notes. The girls who sing the high ones are sopranos.",
                    "I'm packing for the tour. Chamber Choir travels and sings at contests.",
                    "Jazz Choir is sixteen people, and you sing a lot of it all alone.",
                    "There are only four of us today, so everybody hears it when you're wrong.")


@on_talk("tenor")
def tenor():
    # he gets something hot at the coffee stand, because it's always something with his throat
    yield from says("tenor",
                    "I couldn't read notes when I started. When they go up on the paper, your voice goes up.",
                    "If everybody breathes at the same time, the song has a hole in it. So we take turns.",
                    "The hotel gave us hot chocolate because we sang for the people who came to The Nutcracker.",
                    "I'm drinking warm water and not talking. We sing for the judge in ten minutes.")
