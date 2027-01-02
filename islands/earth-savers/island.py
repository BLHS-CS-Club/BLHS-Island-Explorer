"""The whale of Earth Savers. What people say is in here, and the game is in game.py."""
from grape import island, on_talk, person
from vine import get, say

from game import MyGame

island(
    host="host",
    game=MyGame,
    find="Talk to Juno. She's next to the big skull.",
    hello={
        1: ["Hi, I'm Juno from Earth Savers. We look after nature and write about it, and this whale is our clubhouse.",
            "There's trash all over the beach on the other side, and the water is out right now.",
            "Carry as much as you can to the whale, and run when a wave comes. Can you help us?"],
        2: ["It's windy today, so the plastic bags fly away as soon as the water is out.",
            "Go after those first. You have to be quick, because they don't wait for you."],
        3: ["There's a full moon this week, and that pulls the ocean further up the beach.",
            "So the water comes up a lot higher today. The white line on the sand shows you how far."],
        4: ["Two turtles are stuck in old nets today, so we need somebody fast.",
            "Cut them loose, and don't let the waves get you. Can you do that?"],
    },
    # {days}, {time} and {where} are filled in by the game, so they're still right next year
    after={
        1: ["The beach looks a lot better now. Thanks for your help.",
            "We meet on {days} from {time} in {where}. Just come by. Next year it gets windy."],
        2: ["Chasing bags in the wind is the hardest part of this.",
            "We're the journalism club too, so you can also write with us. Next year there's a full moon."],
        3: ["The water goes back down when the full moon is over.",
            "People clean up beaches like this all over the world. Next year two turtles need your help."],
        4: ["Those nets are older than I am.",
            "We meet on {days} in {where}, and you can still come in your last year."],
        "senior": ["The beach looks a lot better now. Thanks for your help.",
                   "We meet on {days} in {where}, and you can still come in your last year."],
    },
    lost="The waves are really fast today. You can try it again.",
    tips=["Look for the white line on the sand. It shows you how far the next wave comes."],
    again="Do you want to clean up the beach again?",
    board=["Earth Savers and Journalism is one club: {days} from {time} in {where}.",
           "The school doesn't list a tryout or a form. Just go to {where} on {a day} at {start time}.",
           "In the International Coastal Cleanup, more than 19 million people have picked up trash on beaches."],
    badges=["earth-savers-tide", "earth-savers-wind", "earth-savers-moon", "earth-savers-turtles"],
    visitor="Only people in Earth Savers can help with the cleanup today. You can still look around.",
)

person("rio", "boy-hoodie", at="the_net", label="Rio")
person("ivy", "girl-braids", at="the_tail", label="Ivy")


def says(who, *years):
    """Everybody says one thing, and the next year something else."""
    yield say(years[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("rio")
def rio():
    yield from says("rio",
                    "This net was in the ocean for years. It took four of us to carry it up here.",
                    "Hold on to your bag up here. The wind already took mine.",
                    "People clean up beaches all over the world. They've picked up more than 400 million pounds of trash.",
                    "Turtles get stuck in nets like this one, so we carry every net we find up here.")


@on_talk("ivy")
def ivy():
    yield from says("ivy",
                    "This is the whale's tail. I do the journalism part of the club, so I'm writing about the cleanup.",
                    "I wanted to write up here, but the wind took my paper.",
                    "I'm writing about why the water comes up so high this week. It's the full moon.",
                    "I'm writing about the two turtles. Can I ask you about it later?")
