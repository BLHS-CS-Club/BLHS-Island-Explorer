"""Game Design. The class is making a game about him and it isn't finished yet, and a year later the last boss isn't fair."""
from grape import island, on_talk, person
from vine import get, look_at, say, until

from unfair import Unfair
from unfinished import Unfinished
from water import arriving


person("gamer", "boy-teal-hat", at=(416, 305), facing="north-west")
person("feeder", "girl-braids", at=(296, 320), facing="north-east")
person("backpack", "boy-backpack", at=(442, 301), facing="west")


def tonight(year):
    """Game Design I is the game that isn't finished, and Game Design II is its last boss."""
    return Unfinished(1) if year == 1 else Unfair(2)


island(
    host="host",
    game=tonight,
    arrive=arriving,
    find="Talk to {host}.",
    hello={
        1: ["Hi, I'm {host} and this is Video Game Design. You learn to program by making your own games.",
            "My students are making a game about you. The first rock is painted, and the rest is only a drawing so far.",
            "Go in and play it. When something doesn't work, stop it and change it. Can you get to the ship at the end?"],
        2: ["This is Game Design II, and we're making the last boss of our game. Nobody has beaten him yet.",
            "He isn't fair, so change him until people have a chance. He should still be hard. Can you beat him?"],
    },
    after={
        1: ["You played it, changed one thing and played it again. That's how you make a game in this class.",
            "You can take it in 9th grade, and it's one semester. Next year in Game Design II we make the last boss."],
        2: ["Now they all want to play against him again, and before today everybody gave up.",
            "You can take your own game to SkillsUSA. The state contest has a part just for video games."],
        "senior": ["I'm glad you got to make a game before you graduate."],
    },
    again="Do you want to go into the game again?",
    lost="That's okay, a game never works on the first try. Talk to me when you want to go in again.",
    tips={
        1: ["Hold E while you're in the air, and pull the rock to where the dots end.",
            "Your friends don't jump as far as you do. Pull the rock so all of them land on it."],
        2: ["Get out of the light. When his arm is on the beach, run up on it and jump on his head.",
            "Give him fewer hearts if you don't get done before the sun comes up."],
    },
    visitor="Only people who take Game Design this year can go into the game. You can still look around.",
    board=["Video Game Design I and II are one semester each. You make worlds and characters and program what they do.",
           "You can take the first one from 9th grade on, and you don't need another class before it.",
           "The CS Club meets in {where of cs-club} on {days of cs-club} from {time of cs-club}.",
           until("2027-03-27", "The SkillsUSA state contest is from March 25 to 27, 2027 in Lakewood. You can enter with your own video game.",
                 "You can enter your own video game at the SkillsUSA state contest."),
           "Our school won gold and bronze in Computer Programming at the SkillsUSA state contest in 2026."],
    badges=["game-design-level", "game-design-boss"],
)


@on_talk("kraken")
def kraken():
    yield look_at("all_of_him", ms=2600)
    yield say("He looks at you, flips his coin and goes back to his game.")


def says(who, *classes):
    """What they say goes with how often he has had this class."""
    yield say(classes[min((yield get("rank"))["taken"], len(classes) - 1)], who=who)


@on_talk("gamer")
def gamer():
    yield from says("gamer",
                    "I'm testing the game our class is making. I write down every place where I fall into the clouds.",
                    "The whale was my idea. You land on her back and she blows you up in the air.",
                    "You can take your game from this class to a contest. SkillsUSA has one for video games.")


@on_talk("feeder")
def feeder():
    yield from says("feeder",
                    "I drew the kraken for our game. So far he's only lines, and nobody has told him what to do.",
                    "He's going to be the last boss. Somebody has to program every single arm.",
                    "He's finished, and I made him a crown.")


@on_talk("backpack")
def backpack():
    yield from says("backpack",
                    "I'd never programmed anything before this class. You don't have to know how to do it.",
                    "We test our games on each other. People always do something you didn't think of.",
                    "I'm in the CS Club too. We're in 305 every Wednesday after school.")
