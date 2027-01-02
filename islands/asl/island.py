"""Sign Language. The whole island is a hand, and whatever two bigger ones sign comes true."""
from grape import island, on_talk, person
from vine import get, say

from contest import Contest
from monday import Monday

# they stand on two of the fingers with water in between, and talk all day without a sound
person("little_finger", "girl-curls", at=(78, 410), facing="east", label="A girl from ASL", does="chats")
person("ring_finger", "boy-green-hoodie", at=(133, 415), facing="west", label="A boy from ASL", does="chats")


def tonight(year):
    """Every year is another game."""
    return (Monday if year == 1 else Contest)(year)


island(
    host="host",
    game=tonight,
    find="Talk to the storyteller on the round stage.",
    hello={
        1: ["Hi, this is American Sign Language. We call it ASL, and you learn to talk with your hands here.",
            "Those two big hands copy everything you sign. Whatever they sign comes true.",
            "It's raining so hard that our school is flooding. Can you get everybody to class?"],
        2: ["This is ASL 2. We're going to our first state contest, and you tell an ABC story there with your hands.",
            "It has every letter from A to Z, and it's about a moon that fell asleep. Can you wake it up?"],
    },
    after={
        1: ["Now it's snowing and there's no school. We should've signed that one first.",
            "You can take ASL in any grade without knowing a single sign. Next year you can go to the state contest."],
        2: ["Did you see how they clapped? Deaf people wave both hands in the air for that.",
            "Our class really won the ABC story at state in 2026. You sign up for ASL when you pick your classes."],
        "senior": ["I'm glad you still learned some signs before you graduate."],
    },
    again="Do you want to use the big hands again?",
    lost="That's okay, it was a lot at once. Talk to me when you want to try it again.",
    tips={
        1: ["Open the door when no gull is close and shut it when one comes.",
            "The boat only fits four people at a time."],
        2: ["Tap Space for small flaps, so the bus stays between the trees and the clouds.",
            "On the stage, up makes you fly, down makes a boat and right makes a door. The key you need hangs in front of you."],
    },
    visitor="Only people who take ASL this year can use the big hands. You can still look around.",
    board=["ASL is American Sign Language. You learn to talk with your hands and you get to know Deaf culture.",
           "ASL 1 is for 9th to 12th grade and ASL 2 for 10th to 12th. Each one goes the whole year.",
           "In March 2026 Tiffany Young and Mariah Bixler took five students to state. They won the ABC Story contest there.",
           "It counts for the Seal of Biliteracy, the same as Spanish and French.",
           "To get a whole room to look in ASL, you flash the lights. Do it twice, because more means it's an emergency.",
           "The big hand here is an I, an L and a Y in one sign. It means I love you, and people wave it to say goodbye."],
    badges=["asl-big-hands", "asl-a-to-z"],
)


def says(who, *years):
    """Everybody says one thing, and the next year something else."""
    yield say(years[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("little_finger")
def little_finger():
    yield from says("little_finger",
                    "We talk in sign language. I can see what he says all the way over there.",
                    "He says hi. That was the sign for it, the one that looks like a salute.",
                    "In ASL you ask a question with your eyebrows. I still forget that all the time.",
                    "You can't whisper in sign language. Everybody here saw what he just told me.")


@on_talk("ring_finger")
def ring_finger():
    yield from says("ring_finger",
                    "I just learned the sign for homework. Now I can complain about it in two languages.",
                    "We talked in ASL through the whole assembly. Nobody told us to be quiet.",
                    "I'm not mad at her. You use your whole face when you sign, so it only looks like that.",
                    "You have to look at people when they sign. I just missed half of what she said.")
