"""International Club. The table turns, the line doesn't stop, and everybody brings something."""
from grape import island, on_talk, person
from vine import get, say

from spoon import Spoon
from plate import Plate
from street import Street
from table import Table


def club(year):
    return (Table, Spoon, Street, Plate)[year - 1](year)


# the bowl in his hands is hot and full, so he's always a little busy with it
island(
    host="host",
    game=club,
    find="Talk to the boy with the soup bowl, in the middle.",
    hello={
        1: ["Hi, I'm in International Club. Once a month we meet our exchange students, and everybody shares food.",
            "Our table's full today, but it's so big that nobody can reach what they want.",
            "It turns. Stop it when the right dish is in front of somebody. Can you feed everybody before 3:30?"],
        2: ["Today we all eat out of one giant bowl. The chopsticks are so long that you can't reach your own mouth.",
            "So we feed each other. Pick something up and bring it to whoever has their mouth open. Are you hungry?"],
        3: ["My friend's an exchange student. When it's a winter morning here, it's a summer evening where she's from.",
            "Dinner's at the end of your street and hers, at one long table. When yours is blocked, run in hers. Hungry?"],
        4: ["It's our big potluck tonight. Everybody brought a dish from home, and all of it goes on one long table.",
            "We only have one paper plate left, so you carry it all at once. How much can you get there?"],
    },
    after={
        1: ["I didn't know a gull could fly like that.",
            "We meet {days}, {time} in {where}. Just come by. Next year we all eat out of one bowl."],
        2: ["The long chopsticks are from an old story that people tell in a lot of countries.",
            "Every spring our district has a big Cultural Celebration. Next year you walk home with my friend."],
        3: ["She says you have to come for real next time. Next year is our big potluck.",
            "If you already speak another language, you can take a test and get the state's Seal of Biliteracy."],
        4: ["You still have some of it on your ear.",
            "Most exchange students stay for one school year. After that you've got a friend far away."],
        "senior": ["There's always one more chair at our table. I'm glad you found us."],
    },
    again="Do you want to eat with us again?",
    lost="Nobody got much to eat this time. Talk to me when you want to try again.",
    tips={
        1: ["Hold the key to turn it slowly, and let go one seat before.",
            "Look for a stop that's right for two of them at once."],
        2: ["Just hold Space for dumplings and noodles. Tofu needs short taps.",
            "Let go of the arrow before you pick something up. The spoon has to be slow for that."],
        3: ["What you can see through is in the other street.",
            "When the bells ring, jump as soon as the ring lights up."],
        4: ["Step under the pile, like you balance a broom on your hand.",
            "You don't have to take everything. Just walk past them."],
    },
    visitor="The table's only for people in International Club today, but you can still look around.",
    board=["{days} from {time} in {where}, with {host}.",
           "You meet the exchange students here, and everybody shares food.",
           "Every spring the district has a Cultural Celebration. It was at our school once."],
    badges=["international-table", "international-pot", "international-dance", "international-plate"],
)

# she only knew yellow school buses from movies, and now there's one in the water
person("exchange", "girl-curls", at=(364, 331), facing="east", label="An exchange student")
# he's had the same dumpling since freshman year
person("chopsticks", "boy-letterman", at=(212, 351), facing="north-west", label="The one with the chopsticks")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("exchange")
def exchange():
    # nobody says where she's from, because nobody knows who comes this year
    yield from says("exchange",
                    "I'm an exchange student. I live with a family here and go to your school.",
                    "Everybody asks me to say something in my language. Today I said I'm hungry.",
                    "I only knew yellow school buses from movies. Now I take one every day.",
                    "I didn't know what a potluck is. Everybody brings something, and you try all of it.")


@on_talk("chopsticks")
def chopsticks():
    yield from says("chopsticks",
                    "I've had this dumpling for ten minutes. It keeps sliding off my chopsticks.",
                    "My chopsticks are longer than me today. I still can't get this dumpling.",
                    "I was on a ferry for a second. Nobody believes me.",
                    "I put my dumpling on top of the whole thing. You're welcome.")
