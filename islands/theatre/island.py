"""Beginning Acting and Advanced Actor's Studio. First you're a vampire's reflection, then you have a broom, then you're alone, and then you have the flower."""
from grape import island, on_talk, person
from vine import get, say, until

from heart import Heart
from forest import Forest
from mirror import Mirror
from yesand import YesAnd


def lesson(year):
    return (Mirror, YesAnd, Heart, Forest)[year - 1](year)


island(
    host="host",
    game=lesson,
    find="Talk to {host} up on the stage. He teaches the acting class.",
    hello={
        1: ["Hi, I'm {host}. This is Beginning Acting, the first theatre class here. You learn how to act in front of people.",
            "Today we're doing a funny scene about a vampire. He's never seen himself in a mirror.",
            "You're his reflection. Do what he does at the same time. Can you fool him until the sun comes up?"],
        2: ["This is Advanced Actor's Studio. Today is improv, so you act without a script and nobody knows what happens next.",
            "All you have is a broom. The class yells what it is, and you play it. Can you get all nine of them on it?"],
        3: ["This is the Thespys, a contest for student actors. You do a speech all alone, and three judges watch.",
            "Our main actor lost his voice, so you learn his speech by heart. Can you make all three judges cry?"],
        4: ["We're doing Shakespeare, the play about the Scottish king. You never say its name in a theater. It's bad luck.",
            "He only loses when the forest walks up to his castle, and we're the forest. Can you get us all to his wall?"],
    },
    after={
        1: ["He still thinks that's what he looks like. Nobody has told him yet.",
            "Anybody can take this class. You pick it in the spring. Next year we act without a script."],
        2: ["I really believed that was a horse for a second.",
            "The rule in improv is yes, and. You say yes to every idea and add one. Next year you're on stage all alone."],
        3: ["I bet you still know it tomorrow. O parking spot, you were so close.",
            "Our own theater has 552 seats. Next year we do Shakespeare, and the whole class is in it."],
        4: ["The king told everybody at lunch that he saw a forest in sneakers.",
            "Advanced Actor's Studio is about something else every semester, so nobody here is ever done with it."],
        "senior": ["I'm glad you still got to be in a play with us before you graduate."],
    },
    again="Do you want to go back on stage and do it again?",
    lost="That's okay, everybody forgets their part sometimes. Talk to me when you want to try again.",
    tips={
        1: ["He shows you everything twice. The second time you can do it at the same moment he does.",
            "When he looks away, do something stupid. When he turns back, stand still like nothing happened."],
        2: ["On the water, hold Space when the boat goes down, and let go at the bottom.",
            "Slow down next to a cloud, or nobody can jump on. Fly around the black ones."],
        3: ["Every line has its own picture. When you're stuck, look at what hangs on the ropes.",
            "When the last word is sad, hold its letter down. When it's mad, press it three times."],
        4: ["The longer your line is, the earlier you have to hold Space.",
            "When a sheep yells, the king looks at the sheep. You can use that."],
    },
    visitor="Only people in the acting class can be in the play today. You can still look around.",
    board=["Beginning Acting is the first theatre class, where you learn to act. It takes half a year.",
           "Anybody from 9th grade on can take it. You pick it in the spring with your other classes.",
           "After it comes Advanced Actor's Studio, a full year from 10th grade. You can take it again.",
           until("2027-04-18", "The next school musical is Legally Blonde, April 16 to 18, 2027."),
           "The school has its own theater with 552 seats."],
    badges=["theatre-mirror", "theatre-broom", "theatre-heart", "theatre-forest"],
)

person("lead", "boy-black-hoodie", at=(305, 284), facing="east", label="The main actor")
person("painter", "girl-blue-rain-jacket", at=(165, 244), facing="north-west", label="The set painter")
person("rock", "boy-blond-letterman", at=(278, 211), facing="south", label="The boy who plays a rock")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("lead")
def lead():
    # he takes all of it very seriously, and somebody always laughs
    yield from says("lead",
                    "I play the vampire. I practiced the cape for two weeks, so please look at the cape.",
                    "In improv I always sit in front on the broom. I also always fall off first.",
                    "I'm not supposed to talk until Monday. Please do my speech really sad.",
                    "I'm the king. I get a crown and a balcony, and then a forest ruins everything.")


@on_talk("painter")
def painter():
    # she never gets done, because every play needs another sky
    yield from says("painter",
                    "I paint the sets. That's everything you see behind the actors. Don't lean on the sky, it's still wet.",
                    "There's no set in improv. If you act it well, people see it anyway.",
                    "You don't get a set at this contest, so I'm only here to watch. I brought tissues.",
                    "I made fifteen trees. The holes are for your faces.")


@on_talk("rock")
def rock():
    # he stands next to the painted rock and practices
    yield from says("rock",
                    "I play a rock. I don't have any lines, but I'm on stage the whole time.",
                    "I said I was a dog in improv once, and everybody just went with it.",
                    "I've heard that parking spot speech so many times that I know it by heart.",
                    "I was a rock for three years. This year I'm a tree, and trees get to walk.")
