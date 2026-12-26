"""The computer science club. The game the club is making is full of bugs, and you fix it."""
from grape import island, on_talk
from vine import say

from fix import FixTheGame

island(
    host="host",
    game=FixTheGame,
    find="Talk to the club president.",
    hello={
        1: ["Hi, I'm Ashwath. Welcome to the computer science club.",
            "We're making a game and it has 5 bugs in it. Can you fix them?"],
        2: ["You came back, but most people don't. So this year you have become the one people ask.",
            "The stairs in our game are flat and the bridges don't come down. There are 5 bugs in it, so can you fix them?"],
        3: ["We added doors, a traffic light and a moving plank, and all of it is broken.",
            "Can you fix it?"],
        4: ["This year there are three games, and each one has more than one bug in it.",
            "Nobody knows which lines are wrong, so watch what Thor does."],
    },
    after={
        1: ["You learn Python here by making your own island, and it goes in this game.",
            "We're in 305 on Wednesdays after school, and there's a form if you want to join."],
        2: ["The first year we went to SkillsUSA, we got first, second and third at Regionals."],
        3: ["There's no tryout and nobody gets cut, so bring a friend who wants to learn to code."],
        4: ["Before you graduate, show a freshman how all of this works."],
    },
    again="Do you want to fix the game again?",
    lost="It's still broken. Talk to me when you want to try again.",
    visitor="Only people in the club can work on the game. You can still look around.",
    badges=["atc-bugs", "atc-loops", "atc-rules", "atc-games"],
)


@on_talk("trophies")
def trophies():
    yield say("First year we existed, and one of us made it to Nationals.", who="trophies")
