"""Chemistry. Class is in the hallway, and in AP everybody needs a shirt for Friday."""
from grape import island, on_talk, person
from vine import get, say, until

from models import Models
from theme import Theme


def lesson(year):
    return (Models if year == 1 else Theme)(year)


island(
    host="host",
    game=lesson,
    find="Talk to {host} up the stairs. She's the chemistry teacher.",
    hello={
        1: ["Hi, I'm {host} and this is Chemistry. We learn about atoms and what happens when you mix things.",
            "Somebody bumped into the molecule models before class. Now there are atoms all over the floor.",
            "Throw each atom back onto an empty stick. Can you fix them before class starts?"],
        2: ["This is AP Chemistry now. It's chemistry like in college and our labs are a lot harder.",
            "We're dyeing white shirts for theme night on Friday. Can you pour the color without using too much?"],
    },
    after={
        1: ["Now they look like molecules again.",
            "You can take Chemistry from 10th grade on if you had Biology first. Next year you can take AP Chemistry."],
        2: ["Pink, black and glowing shirts. All three are real experiments, and none of it was paint.",
            "We're the only high school in the district that has AP Chemistry. You need Chemistry and Algebra 2 for it."],
        "senior": ["I'm glad you still took Chemistry before you graduate."],
    },
    again="Do you want to do the lab again?",
    lost="That's okay, a lab goes wrong sometimes. Talk to me when you want to try it again.",
    tips={
        1: ["Look at the letter on your atom. It has to be in the formula under the molecule.",
            "Wait until a yellow stick points down at you and then throw."],
        2: ["Go slow at the end and let go as soon as the color stays.",
            "When it's black shirts, look at the count in the window. Pour when it says the number on the glass."],
    },
    visitor="Only people who take Chemistry this year can do the lab. You can still look around.",
    board=["Chemistry is a lab class about atoms, reactions, gases and energy. {host} teaches it, and it goes the whole year.",
           "You can take it in 10th, 11th or 12th grade after Biology. For AP Chemistry you need Chemistry and Algebra 2.",
           until("2027-05-06", "The AP Chemistry exam is on Thursday, May 6, in the afternoon. It has 60 questions and 7 written answers.",
                 "The AP Chemistry exam is in May. It has 60 questions and 7 written answers."),
           until("2028-12-31", "The school is getting 18 new classrooms in fall 2028, and some of them are science rooms.")],
    badges=["chemistry-molecules", "chemistry-fridays"],
)

person("portable", "girl-headscarf", at=(221, 259), facing="south", label="A senior")
person("freshman", "boy-black-hoodie", at=(300, 276), facing="north", label="A freshman")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("lab_partner")
def lab_partner():
    # he's a junior who set everything up before class, and he's a little guilty about the models
    taken = (yield get("rank"))["taken"]
    yield say("I dyed my own shirt first to see if it works. My hands are still pink." if taken else
              "I set up the molecule models before class and then I bumped into them. I already said sorry.", who="lab_partner")


@on_talk("portable")
def portable():
    # she has class in the portable, which stands on the senior parking lot
    yield from says("portable",
                    "I have class out here in a portable. We're getting new science rooms, but I graduate before that.",
                    "The portables are out on the parking lot. It takes me the whole break between classes to get here.",
                    "Some classes are in the hallway because there aren't enough rooms. People just walk through.",
                    "This portable is on the senior parking lot. I finally have a car and there's a classroom on my spot.")


@on_talk("freshman")
def freshman():
    # he's looking at the wall of elements and isn't sure about any of it
    yield from says("freshman",
                    "I'm in Biology this year. You need that before you can take Chemistry.",
                    "This wall is the periodic table. It has every element there is and gold is the one that says Au.",
                    "There are 118 elements on this wall. I really hope we don't have to know all of them.",
                    "I already know about twenty of these elements. Neon is my favorite because it's in all the signs.")
