"""HOSA. The bear in the big bed is the patient, and it takes four years till he's fine."""
from grape import island, on_talk, person
from vine import get, say, until

from beat import State
from ankle import Ankle
from fever import Fever
from under import UnderTheBed


def hospital(year):
    return (Ankle, Fever, State, UnderTheBed)[year - 1](year)


# she has twenty minutes and a line of little kids, and she's completely serious about the bear
island(
    host="host",
    game=hospital,
    find="Talk to {host}, next to the giant bear.",
    hello={
        1: ["Hi, I'm {host}. This is HOSA, the club for people who want to work in health.",
            "We get ready for contests like first aid, CPR and medical spelling. This bear is our patient.",
            "He slipped on the ice, and his ankle is huge. Rest it, ice it, wrap it and lift it up. Can you do that?"],
        2: ["This year you're in medical spelling. That's a real contest. They say a word, and you spell it.",
            "The bear has a fever. Fly in and pick up the letters in the right order. Every word cools him down."],
        3: ["This is state. HOSA clubs from all over Washington come here for three days of contests.",
            "You're in CPR. Push on the bear's chest 100 to 120 times a minute until he sits up."],
        4: ["One of our contests is solving a crime with science. Today it's real. Somebody took the bear's heart.",
            "The prints go under his bed. Follow them before the robot vacuum cleans them all up."],
    },
    after={
        1: ["Rest, ice, compression, elevation. It spells RICE, so you'll remember it.",
            "We meet on {days} at {start time} in {where}, and you can just come. Next year it's medical spelling."],
        2: ["That's the biggest sneeze I've ever seen.",
            "Our school was second in the state in medical spelling once. Next year you do CPR at state."],
        3: ["Your arms get tired fast. That's why two people take turns in real CPR.",
            "Some contests aren't about patients at all. Next year you solve a crime."],
        4: ["She only wanted to keep her kittens warm. Now they all sleep on the vacuum.",
            "In HOSA you can also give a speech or take photos. Not everybody here wants to be a doctor."],
        "senior": ["That bear is going to miss you."],
    },
    again="Do you want to help the bear again?",
    lost="The bear still isn't okay. You can try again whenever you want.",
    tips={
        1: ["When he giggles, he stomps right after. Jump.",
            "On the way down, lean against the leg before it really tips."],
        2: ["Say the word slowly, then you hear most of the letters.",
            "Fly around the wrong letters in a curve. Your string doesn't mind."],
        3: ["Push when the yellow ring meets the white one, and let go right away.",
            "When the ring goes away, keep the same speed."],
        4: ["You can see claws in a dog's print. In a cat's you can't.",
            "Hold it longer to get up on the books."],
    },
    visitor="Only people in HOSA can help the bear today. You can still look around.",
    board=["HOSA is the club for people who want to work in health.",
           "{days} from {time} in {where}, with {host}. Just come to a meeting.",
           until("2027-03-11", "State: March 9 to 11, 2027, in Spokane."),
           "At state in 2025 our school was 2nd in Medical Spelling.",
           "Some contests have nothing to do with treating people. You can give a speech or take photos."],
    badges=["hosa-rice", "hosa-fever", "hosa-bear", "hosa-case"],
)

# the kid is next in line behind the three toys, and the speller practices with the letter blocks
person("kid", "cousin", at=(180, 245), facing="north-east", label="A little kid")
person("speller", "boy-teal-shirt", at=(235, 280), facing="south-east", label="A sophomore")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("kid")
def kid():
    yield from says("kid",
                    "The bear is so big that snow falls off the trees when he laughs.",
                    "When I have a fever I get ice cream. How much ice cream does a bear that big need?",
                    "My bear wanted to come to Spokane too, but he gets scared when it's loud.",
                    "There's something under the bed. It has yellow eyes, and nobody believes me.")


@on_talk("speller")
def speller():
    # Medical Spelling is a real contest, and our school was 2nd in it
    yield from says("speller",
                    "I'm in medical spelling. You get words like pneumonia, and that one starts with a P.",
                    "A fever isn't only bad. Your body gets hot on purpose, because germs don't like that.",
                    "My contest is on the second day. I already spelled everything on the breakfast menu.",
                    "My friend does the photo contest in HOSA. She takes pictures of people at work in a hospital.")
