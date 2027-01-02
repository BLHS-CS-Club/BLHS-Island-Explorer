"""Travel Club. Room 361 on a Wednesday evening, and everything that can go wrong on a trip."""
from grape import island, on_talk, person
from vine import get, say

from dogs import SledDogs
from jump import EverybodyJump
from suitcase import Suitcase
from train import NightTrain


def trip(year):
    return (Suitcase, EverybodyJump, SledDogs, NightTrain)[year - 1](year)


# it's Wednesday evening, there's a pile of stuff on the floor, and she's looking for the end of the zipper
island(
    host="host",
    game=trip,
    find="Follow the red carpet to {host}.",
    hello={
        1: ["Hi, I'm {host}. This is the Travel Club, for students who like to go on trips together.",
            "The seaplane to Canada leaves in two minutes, and everybody put their passport in the big suitcase.",
            "Can you climb in, get all eight out, and still have them at the end?"],
        2: ["Everybody in the Travel Club wants to go somewhere else this year, so we're going everywhere.",
            "In every place we take one group picture. Can you keep them all in the air until it clicks?"],
        3: ["This time your friends picked the north of Finland. In December the sun doesn't come up there at all.",
            "All eight are sitting in the snow with red lamps. Can you pick them up with the dog sled and get to the cabin?"],
        4: ["This is the night train home from Montana. At every stop your friends get off for a snack, and it doesn't wait.",
            "They run after anything with salt on it, so take this pretzel. Can you get all eight back in?"],
    },
    after={
        1: ["Keep your passport in your pocket. If you're under 16, both your parents have to say yes before you get one.",
            "The seaplane was only practice. Come to a meeting and you'll hear where we're really going.",
            "We meet {days} in {where}, {time}. Next year we take a group picture in five countries."],
        2: ["That was five countries, and all of it was practice. If you want to know where we go next, ask me at a meeting.",
            "I also run HOSA, the club for students who want to work in medicine. Next year it gets cold, so bring gloves."],
        3: ["You can let go of that now. That's exactly how you hold on to your group on a real trip.",
            "Come and ask about our real trips. Every club here needs your ASB card. Next year we take the night train."],
        4: ["I counted nine heads, so I thought you were in there.",
            "If you want to help with a real trip, come to a meeting. We need people who can count."],
        "senior": ["If you go somewhere after graduation, send us a picture."],
    },
    again="Do you want to go on the trip again?",
    lost="That's okay, we're not in a hurry. Talk to me when you want to try again.",
    tips={
        1: ["Look who's hanging in from above. Their passport is right under them.",
            "When you fall, go for the passport that glows the most. The others are still too fast."],
        2: ["Stand right under them, so they land in the middle of the pillow.",
            "If somebody is standing on the ground, go next to them and press Space."],
        3: ["Go around the trees early. The sled swings out behind the dogs.",
            "Only yell when the dogs need it. If you yell for no reason, somebody falls off the sled."],
        4: ["Stay just ahead of them, so they don't eat the pretzel. Only pull it up in the light of the door.",
            "On the water, jump over everything that swims, and be close to the train when the ramp comes."],
    },
    visitor="Only people in the Travel Club can go on this trip. You can still look around.",
    board=["This is the Travel Club, the club for student trips.",
           "It meets {days} in {where}, {time}. {host} runs it.",
           "Just come to a meeting. There's no tryout, but every club here needs this year's ASB card.",
           "The bear belongs to HOSA. They have {where of hosa} on {days of hosa}.",
           "At the last showcase night, on January 22, 2026, 8th graders met the clubs in the Commons."],
    badges=["travel-passports", "travel-picture", "travel-huskies", "travel-train"],
)

# he's been packing since lunch, she waits for the red car, and the grandma came after her grandson with his sandwich
person("packer", "boy-green-hoodie", at=(304, 348), facing="west", label="A junior")
person("rider", "girl-rain-jacket", at=(222, 154), facing="east", label="A sophomore")
person("grandma", "grandmother", at=(189, 288), facing="west", label="Somebody's grandma")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("packer")
def packer():
    yield from says("packer",
                    "I fold the clothes for everybody, because nobody else in the club likes doing it.",
                    "I'm in charge of the snacks. Eight people eat more than you'd think.",
                    "I check that everybody has gloves. Two people in the club always forget them.",
                    "I count the bags, so you only have to count the people.")


@on_talk("rider")
def rider():
    yield from says("rider",
                    "I bring a raincoat to every trip, even when it's sunny. Somebody always needs it.",
                    "I write down where everybody in the club wants to go. So far it's eleven places.",
                    "I look up the weather before every trip. It's ten below where we're going.",
                    "This train is real. It goes from Chicago to Seattle, and the last part is right next to the water.")


@on_talk("grandma")
def grandma():
    # she always has something he left at home
    yield from says("grandma",
                    "My grandson's in the Travel Club. He forgot his sandwich, so I brought it down here.",
                    "Do they have warm food where they're going? I packed some soup.",
                    "I knitted eight hats for the Travel Club. My grandson says his is itchy.",
                    "I made sandwiches for all of them, and they still get off to buy something.")
