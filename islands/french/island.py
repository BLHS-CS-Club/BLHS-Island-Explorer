"""French. Every year is one story, and nobody has to know a word of French before the first one."""
from grape import island, on_talk, person
from vine import get, say

from boots import Boots
from cake import Cake
from raccoon import Raccoon
from cheese import Cheese


def lesson(year):
    return (Cheese, Raccoon, Cake, Boots)[year - 1](year)


# she takes French herself and tells you what happens this year
island(
    host="host",
    game=lesson,
    find="Talk to the girl with the long braids.",
    hello={
        1: ["Hi, I take French here. In French I you learn a word by doing it, so you don't need to know any yet.",
            "In today's story a cheese as big as a car gets loose on a steep street, and you're right in front of it.",
            "I ride ahead and shout in French what to do. Every word you get right is a loaf of bread. Can you get 25?"],
        2: ["This is French II. In Québec they speak French and build a palace out of ice for their winter carnival.",
            "A raccoon took the key to it and our stuff. We shout where he went. Can you get 15 things back?"],
        3: ["In French III the whole class is in French. You learn sentences with if, like: if the light is green, go up.",
            "Our map talks like that today. We're bringing 60 cream puffs to a wedding on a mountain. Can you save 40?"],
        4: ["In French IV you read real stories. In Puss in Boots a cat wants an ogre's castle for his best friend.",
            "You're the cat. The ogre turns into every word you throw at him. Can you win ten rooms of his castle?"],
    },
    after={
        1: ["That cheese was right behind you the whole time.",
            "French is on the list when you plan your classes for next year. Then we need you to catch a raccoon."],
        2: ["He was fast. In French a raccoon is a raton laveur, and that means a little rat that washes things.",
            "You need French I before French II. Next year the whole class is in French, and you drive a truck."],
        3: ["I didn't know a cake could fly.",
            "French III is all in French, the reading and the talking too. Next year you're the cat in an old story."],
        4: ["That's really how the story goes. He turns into a mouse, because the cat says he can't.",
            "With four credits of French or a test you get the Seal of Biliteracy. It's a medal for knowing two languages."],
        "senior": ["You can start French in any grade, even as a senior."],
    },
    again="Do you want to do the French game again?",
    lost="You can try again as often as you want. Read the French word first.",
    tips={
        1: ["Saute means jump and baisse-toi means duck. Watch my arms."],
        2: ["Il est monté means he went up already. Il va monter means he's still down here and about to go."],
        3: ["When the cake tips forward, hit the gas. When it tips back, brake. Go slow before a bump.",
            "If it won't stop wobbling, stand still for a second. Don't stay long, or the goats get on."],
        4: ["At the fire he has to melt, in the middle he has to be heavy, and at the window he has to be light.",
            "Petit means small. A small lion is nice, and a big one isn't."],
    },
    visitor="Only people who picked French can play today. You can still look around.",
    board=["French I to IV, one a year (2024-25 catalog).",
           "You can start in any grade, and you don't need anything before French I.",
           "Sign up in the spring with your other classes.",
           "Four credits or a test: the Seal of Biliteracy, and a medal from BLHS."],
    badges=["french-cheese", "french-raccoon", "french-cake", "french-boots"],
)

person("counter", "boy-knit-hat", at="lamp", facing="west", label="A boy from French", does="cheers")
person("painter", "girl-goggles", at="paint", facing="east", label="The painter")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("counter")
def counter():
    # he practices whatever his class is doing this year
    yield from says("counter",
                    "In French I you show what a word means with your hands. I'm practicing jump and duck.",
                    "In French II we learn to say what we did yesterday and what we're going to do tomorrow.",
                    "In French III we only speak French in class, so I'm practicing how to ask for a pencil.",
                    "The man who wrote Puss in Boots also wrote Cinderella, and he was French.")


@on_talk("painter")
def painter():
    # the rock gets new paint all the time, and she's never done with it
    yield from says("painter",
                    "This is the painted rock from our school. It gets new paint all the time, and today I'm writing bonjour.",
                    "I'm painting a snow leopard. In French that's a panther of the snow, so it fits our school.",
                    "Tomorrow the rock gets a wedding cake. That's sixty little circles, so I'm starting early.",
                    "Next I'm painting the cat from the story. His boots have to be red.")
