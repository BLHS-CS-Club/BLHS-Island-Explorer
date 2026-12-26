"""AP Seminar and AP Research. First he finds out who said it, and a year later he has a question of his own."""
from grape import island, on_talk, person
from vine import get, say

from ask_everybody import AskEverybody
from says_who import SaysWho


def course(year):
    return (SaysWho if year == 1 else AskEverybody)(year)


island(
    host="host",
    game=course,
    find="Go over the bridge and talk to {host}. He teaches AP Research.",
    hello={
        1: ["Hi, I'm {host}. This is AP Seminar, where you learn to check if something is true before you believe it.",
            "Imagine a rainy night. Everybody's at home, and they tell each other things nobody checked.",
            "Swing from house to house, go where they point, and find the one who really checked it. Can you do that?"],
        2: ["This is AP Research. You pick one question, work on it for a whole year and write 4,000 to 5,000 words.",
            "Get people from all four grades to answer. If they see your clipboard, they run. Do you have a question?"],
    },
    after={
        1: ["There's no pool. One of our juniors made it up for her paper about how fast a rumor gets around.",
            "You get AP Seminar when you pick Honors 10th Grade English. Next year you can ask a question of your own."],
        2: ["That's how it really is. Three people ask you questions, and you tell them what went wrong, too.",
            "AP Seminar, AP Research and four more AP classes get you the AP Capstone Diploma if you pass the exams."],
        "senior": ["You can't start with AP Seminar in 12th grade anymore, but you can still ask people who told them."],
    },
    again="Do you want to do the research again?",
    lost="It's hard the first time. Talk to me when you want to try again.",
    tips={
        1: ["Let go when the dots turn teal, and swing twice if you have to. If the last one only heard it, nobody checked it."],
        2: ["Wait until two walk close together and ask both at once. Then get the grade you have the fewest of."],
    },
    visitor="Only people in AP Seminar and AP Research can do this today. You can still look around.",
    board=["AP Seminar is part of Honors 10th Grade English. You find out which sources you can trust.",
           "AP Research is for 11th and 12th grade, and you need AP Seminar first.",
           "In AP Research you pick your own question, write 4,000 to 5,000 words and then answer questions about it.",
           "Both classes and four more AP classes make the AP Capstone Diploma, if you pass the exams.",
           "The paper is due at the end of April, so start asking people early."],
    badges=["ap-capstone-seminar", "ap-capstone-research"],
)

person("sophomore", "girl-headscarf", at=(256, 168), facing="south", label="A sophomore")
person("junior", "girl-curls", at=(346, 217), facing="east", label="A junior")
person("freshman", "boy-backpack", at=(114, 227), facing="west", label="A freshman")


def says(who, *years):
    """Every year this one says something else."""
    year = yield get("year")
    yield say(years[min(year, len(years)) - 1], who=who)


@on_talk("sophomore")
def sophomore():
    # she reads by the wall from our library, because a source without a name is no good
    yield from says("sophomore",
                    "I'm in AP Seminar. Our team has one topic, and each of us looks at it from another side.",
                    "In our library THE BIG 6 is on the wall. That's six steps for finding something out.")


@on_talk("junior")
def junior():
    # she's the one who made up the pool in the first game, and she only says so when he has found out
    rank = yield get("rank")
    if rank["taken"]:
        yield say("This is my paper for AP Research. It needs 4,000 words, and right now it has 3,980.", who="junior")
    elif rank.get("stars"):
        yield say("The pool was me. I told one person, and by lunch everybody knew. I told them the truth after.", who="junior")
    else:
        yield say("My paper for AP Research is about rumors. I made one up, and I can't tell you which one.", who="junior")


@on_talk("freshman")
def freshman():
    # he looks at the round light under the glass, and he believes everything
    yield from says("freshman",
                    "Somebody told me there's a pool on the third floor. Do you know where the stairs are?",
                    "There's no pool at our school. I looked, and there's no third floor either.")
