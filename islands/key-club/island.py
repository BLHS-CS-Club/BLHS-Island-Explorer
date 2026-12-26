"""Key Club. Every Halloween they go from door to door in costumes, and they want cans instead of candy."""
from grape import island, on_talk, person
from vine import get, say, until

from doors import Doors
from hours import Hours
from hunger import Hunger
from soak import Soak

person("driver", "grandmother", at="driver", facing="north-west", label="A lady from Kiwanis")
person("candy", "sister", at="candy", facing="north-west", label="A kid with candy")
person("door", "girl-headscarf", at="door", facing="north-west", label="A girl from Key Club")


def tonight(year):
    """A different job every year: going from door to door, getting soaked, watching the food, and all the hours."""
    return (Doors, Soak, Hunger, Hours)[year - 1](year)


island(
    host="host",
    game=tonight,
    find="Talk to the can of corn.",
    hello={
        1: ["Hi, I'm in Key Club. We help people around town, and tonight I'm dressed up as a can of corn.",
            "On Halloween we go from door to door and ask for food, not candy. The food bank gives it to families.",
            "Go to every door with a light on, and bring the food to the truck. Can you make it up the whole hill?"],
        2: ["Key Club is raising money for Ronald McDonald House. Families stay there when their kid is in the hospital.",
            "People pay a dollar to throw a water balloon at you. If they miss, they pay again. Can you stay dry?"],
        3: ["It's Halloween, and we call our food drive We Scare Hunger. This year Hunger is really here.",
            "He's only scary because he's empty. Can you catch the food and throw it into his mouth when it's open?"],
        4: ["If you volunteer 40 hours every year in Key Club, you get a navy cord for graduation.",
            "You do one job after the other until June. How close do you get to 40?"],
    },
    after={
        1: ["That's so much food. The truck almost didn't make it back down the hill.",
            "Key Club meets on {days} at {start time} in {where}, so just come. Next year everybody throws water balloons at you."],
        2: ["You're still dripping. All of that money goes to Ronald McDonald House.",
            "This fall all of us were asked for one dollar and one hour of helping. Next year it's Halloween again."],
        3: ["It was just three raccoons and a lamp. They can't even open a can, so we got all the food back.",
            "We've done We Scare Hunger every Halloween since 2015. Next year you need all of your 40 hours."],
        4: ["I had to write the word whale on your form. That has never happened before.",
            "For the real cord you need a GPA over 3.0 too. Ask {host}, our advisor, if you want to know more."],
        "senior": ["I'm glad you still found us before you graduate."],
    },
    again="Do you want to do the food drive again?",
    lost="The food bank still needs more food. Talk to me when you want to try again.",
    tips={
        1: ["Jump into the truck before your bag rips. It's full with twenty cans.",
            "Don't stop at the purple doors. They only have candy."],
        2: ["Look for the shadow on the wall. That's where the balloon will hit, so get out of there.",
            "Jump over the low ones, and slide under the high ones."],
        3: ["When you see the shadow of his hand, get out from under it.",
            "Look at his faces. The one with the huge eyes opens its mouth next."],
        4: ["Read the big word and start right away.",
            "It doesn't have to be perfect. Half a job is still an hour."],
    },
    visitor="Only people in Key Club can help with the food tonight. You can still look around.",
    board=["Key Club helps out around town. In December 2025 we helped at the winter night for elementary school kids.",
           "We meet on {days} from {time} in {where}. To join, come by or ask {host}, our advisor.",
           "Every Halloween since 2015 we collect food for the food bank. We call that night We Scare Hunger.",
           "Volunteer 40 hours every year with a GPA over 3.0, and you get a navy cord for graduation.",
           until("2027-03-21", "The District Convention is March 19 to 21, 2027 in Seattle. Sign up by February 1.")],
    badges=["key-club-truck", "key-club-sheet", "key-club-raccoons", "key-club-driver"],
)


@on_talk("signs")
def signs():
    yield say("Sky Island, Brookside, Falling Water and Tehaleh. Key Club goes there on Halloween to collect food.", who="signs")


@on_talk("apples")
def apples():
    yield say("You have to catch an apple with your teeth. It's an old Halloween game.", who="apples")


def says(who, *years):
    """What they say goes with how often he has been here."""
    yield say(years[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("driver")
def driver():
    yield from says("driver",
                    "I'm from Kiwanis. We're the adults who drive the trucks for Key Club.",
                    "I paid five dollars, and all five of my balloons missed.",
                    "Somebody keeps eating the food before it gets to my truck. I think he sits behind the wall.",
                    "You can have my truck for one of your jobs, but it's stuck in the snow right now.")


@on_talk("candy")
def candy():
    yield from says("candy",
                    "I'm trick or treating. That house gave me a can of beans, so you can have it for the food bank.",
                    "I have one dollar, and I want the biggest balloon they have.",
                    "I saw three pairs of eyes up there. I gave him my candy, and he said more.",
                    "My balloon flew onto a roof. You're good at jumping, right?")


@on_talk("door")
def door():
    yield from says("door",
                    "I'm in Key Club too. I ring the doorbell and ask if they have any cans for the food bank.",
                    "I count the dollars. When it's over, we all pick up the pieces of the balloons.",
                    "We all bring flashlights tonight, because he eats the street lamps.",
                    "I already have my 40 hours. Most of mine are from Halloween and winter night.")
