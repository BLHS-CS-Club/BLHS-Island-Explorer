"""Psychology. Somebody needs Thor for a project, and a year later Thor has one of his own."""
from grape import island, on_talk, person
from vine import get, say, until

from seeing import Seeing
from pencil import Pencil


def study(year):
    return (Seeing if year == 1 else Pencil)(year)


# he writes down everything Thor does while he talks to him, and he never says what the project is about
island(
    host="host",
    game=study,
    find="Talk to the boy with the notebook.",
    hello={
        1: ["Hi, I'm in Intro to Psychology. It's a class about why people think and act the way they do.",
            "Everybody in it does a research project. Mine is about what people see, and I still need one person.",
            "My friends throw things at you from three sides, and you catch them with a net. Do you have two minutes?"],
        2: ["This year we're in AP Psychology. On a practice exam your pencil falls, and you have to click before it lands.",
            "When you see the answer, a signal runs from your eyes through your brain to your paw. You play it. Ready?"],
    },
    after={
        1: ["Thanks! It was never about catching. I wanted to know if you'd see the bear. I have to tell you that after the test.",
            "Intro is half a year, from 10th grade on. You sign up in the spring. After it comes AP, about your brain."],
        2: ["The pencil's on the floor now. From your eyes to your paw it takes about a quarter of a second.",
            "AP Psychology takes the whole year. We're the only school in the district that has it."],
        "senior": ["I'm glad you still came by in your last year."],
    },
    again="Do you want to do the test again?",
    lost="That's fine. Everybody misses something the first time. You can try it again whenever you want.",
    tips={
        1: ["Watch the arrow in the middle. It says where the next one comes from.",
            "Turn the net early and leave it there. If you swing it around too much, you catch yourself."],
        2: ["Press when your arm points at the ring. If you wait a moment, it stops there for you.",
            "On the long nerves you don't have to aim. Just press every time you reach the ring."],
    },
    visitor="Only people who picked psychology can do the tests this year. Have a look around the garden if you want.",
    board=["Intro to Psychology is a class for half a year. You do a research project of your own in it.",
           "AP Psychology takes the whole year and ends with an AP exam in May.",
           "Both are for 10th to 12th grade. There's nothing you have to take first.",
           "You sign up in the spring with the rest of next year's classes.",
           until("2027-05-14", "AP Psychology exam: Friday, May 14, 2027, in the afternoon. It's the very last day of AP exams.")],
    badges=["psychology-tests", "psychology-bear"],
)

person("beds", "boy-backpack", at="beds", facing="west", label="A junior")
person("door", "girl-blond-curls", at="door", facing="north-east", label="A sophomore")
person("marshmallow", "boy-teal-sweater", at="marshmallow", facing="west", label="A freshman")


def says(who, *years):
    """Another line every year, and the last one for good."""
    year = yield get("year")
    yield say(years[min(year, len(years)) - 1], who=who)


@on_talk("beds")
def beds():
    # the two flower beds are exactly the same size, he has been out here with a ruler
    yield from says("beds",
                    "These two flower beds are for our class. They're the same size, but the left one looks bigger.",
                    "I measured the flower beds again. They really are the same size. I still can't see it.")


@on_talk("door")
def door():
    # whoever walks through a door forgets why, and she's standing next to one
    yield from says("door",
                    "The door is for psychology. People often forget what they wanted when they walk through one.",
                    "I forgot what I came out here for. I remembered it as soon as I went back through the door.")


@on_talk("marshmallow")
def marshmallow():
    # the test is from 1970, and there it was fifteen minutes and not an hour
    yield from says("marshmallow",
                    "This is the marshmallow test. If I don't eat it until my friend is back, I get two. She left an hour ago.",
                    "I waited, and I got my second marshmallow. This is it. I'm saving it for graduation.")


@on_talk("dog")
def dog():
    # nobody rings the bell, it's the wind
    yield from says(None,
                    "The bell always rang before he got food. Now he checks his bowl every time it rings.",
                    "The bell rang again, and the bowl is still empty. He checks it anyway.")


@on_talk("hedge")
def hedge():
    yield from says(None,
                    "Some people see a duck. Other people see a rabbit that looks to the right.",
                    "Now you know there are two animals in this hedge. Try to see both of them at the same time.")


@on_talk("path")
def path():
    # it's the wall of a cafe in Bristol, and the stones are moved a little in every row
    yield from says(None,
                    "Every row of stones in this path is level. Some of them only look crooked.",
                    "The rows still look crooked, and they're still level. Knowing it doesn't help.")
