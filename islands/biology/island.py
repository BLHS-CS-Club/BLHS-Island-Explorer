"""Biology. The classes planted a garden in the shape of a cell, and every year he's another animal."""
from grape import island, on_talk, person
from vine import get, say, until

from drop import Drop
from flight import Flight
from run import Run
from escape import Escape

person("rain_jacket", "girl-rain-jacket", at="the_tank", facing="west", label="the girl at the tank")
person("gardener", "boy-teal-shirt", at="the_bed", facing="east", label="the gardener")


def game(level):
    return (Drop, Escape, Run, Flight)[level - 1](level)


island(
    host="host",
    game=game,
    find="Talk to {host}. She's the biology teacher.",
    hello={
        1: ["Hi, I'm {host} and this is Biology. We learn about living things, and we start with tiny cells.",
            "We put one drop of Lake Tapps under the microscope. It looks empty, but it's full of life.",
            "You're one single cell in there. Eat, split in two, and don't get eaten. Can you get to 150 cells?"],
        2: ["This is the octopus from Marine Biology, our class about the ocean. Tonight he wants to go home.",
            "You're the octopus. Get out of the school without being seen, and eat everything you find on the way."],
        3: ["This is Biotechnology. We work with DNA, the plan that's inside every living thing.",
            "Somebody ate the fish in the kitchen and left one hair. Copy its DNA, and it tells us who it was."],
        4: ["This is AP Biology. It goes deeper than Biology, and there's a big exam for college credit in May.",
            "Tonight you're a bat. Bats see with their ears. Call, listen, and catch as many moths as you can."],
    },
    after={
        1: ["One cell turns into 2, then 4, then 8. Everybody started like that, you too.",
            "You can take Biology in 9th, 10th or 11th grade. Next year you're an octopus, from Marine Biology."],
        2: ["That really happened. In New Zealand an octopus got out of his tank and took a pipe to the ocean.",
            "You can take Marine Biology from 10th grade on, right after Biology. Next year we copy DNA."],
        3: ["Real labs do it like that. And black panthers do have spots, you only see them in bright light.",
            "You can take Biotechnology from 10th grade on, after Biology. Next year it's AP Biology."],
        4: ["You ate the moths that were easy to catch, so the other ones had all the babies. That's evolution.",
            "You need Biology and Chemistry first, and AP Biology doesn't run every year. So plan it early."],
        "senior": ["I'm glad you still did this one before you graduate."],
    },
    again="Do you want to do this year's Biology game again?",
    lost="That's okay, it takes a few tries. Come back when you want to do it again.",
    tips={
        1: ["Swim to where the most green balls are, and press Space when some of you glow.",
            "When the drop dries up, stay inside the golden line. Out there you can't eat."],
        2: ["Hold Space when a light comes, and let go when it's dark again.",
            "The longer you hide, the farther you leap. One leap can get you a whole row of crackers."],
        3: ["A goes with T, and C goes with G. So press the opposite arrow.",
            "It's the same DNA every time, so after a while you know it by heart."],
        4: ["Call, look where they are, and fly there in the dark.",
            "The moths fly around the trees. Follow them and you won't hit one."],
    },
    visitor="Only people who take Biology can do the experiments today. You can still look around.",
    board=["Biology is the class about living things: cells, DNA, plants and animals.",
           "It's during the school day. You can pick it in 9th, 10th or 11th grade.",
           "After it you can take Marine Biology, Biotechnology or AP Biology.",
           "{host} teaches AP Biology and Advanced Marine Biology.",
           until("2027-05-03", "The AP Biology exam is on Monday, May 3, 2027, in the afternoon.")],
    badges=["biology-one-drop", "biology-great-escape", "biology-who-ate-the-fish", "biology-ears-in-the-dark"],
)


@on_talk("the_chairs")
def the_chairs():
    yield say("There's a sign on the chairs. It says to put them in stacks of 8.", who="the_chairs")


def says(who, *classes):
    """What they say goes with the class he's in now."""
    yield say(classes[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("rain_jacket")
def rain_jacket():
    yield from says("rain_jacket",
                    "This is the octopus from the marine class. I feed him at lunch, and he always watches me.",
                    "The octopus was in his tank when we went home yesterday. This morning the whole floor was wet.",
                    "This is our new octopus. The old one lives in the ocean now.",
                    "We turn off the light over the tank at night now. The moths always flew into it.")


@on_talk("net_girl")
def net_girl():
    yield from says("net_girl",
                    "I got this water out of Lake Tapps this morning. We look at one drop of it under the microscope today.",
                    "There are crabs in my bucket. They're for the octopus, and he opens them all by himself.",
                    "Somebody ate the fish in the kitchen. It wasn't one of mine, I still have all four in my bucket.",
                    "I catch moths with this net, count them and let them go. That's how we know how many live here.")


@on_talk("gardener")
def gardener():
    yield from says("gardener",
                    "We planted this garden in the shape of a cell. Every living thing is made of tiny cells like that.",
                    "The purple flowers in the middle are the nucleus. That's the part of a cell where the DNA is.",
                    "I'm planting more flowers this year, because the bees come here to eat.",
                    "We have a test about cells tomorrow. I walk around in this garden and learn all the parts.")
