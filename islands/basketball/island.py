"""Basketball. There's a court on the roof, and Coach Edens has another game for you there every year."""
from grape import island, on_talk
from vine import choose, get, say, until

from four_seconds import FourSeconds
from one_on_one import OneOnOne
from playoff import Playoff
from shootout import Shootout


def tonight(year):
    """Every year is another game."""
    return (Shootout, OneOnOne, FourSeconds, Playoff)[year - 1](year)


island(
    host="host",
    game=tonight,
    find="Go up the stairs to the roof and talk to {host}, the basketball coach.",
    hello={
        1: ["Hi, I'm {host} and I coach basketball here. Right now we're having a three point contest.",
            "You shoot the ball from behind the line and you have 90 seconds. How many can you make?"],
        2: ["This guy came over from South Kitsap High, and nobody here can beat him one on one.",
            "He always says what he thinks you'll do, so do the other thing. Can you score more than he does?"],
        3: ["The season is on, and every one of our games comes down to the last four seconds.",
            "That's when I put you in. Score before the horn and win as many of the ten games as you can."],
        4: ["If we win tonight, we go to state. That's the big tournament that ends in the Tacoma Dome.",
            "We're at Emerald Ridge High and we're behind with two minutes left. Can you win this one for us?"],
    },
    after={
        1: ["You're fun to watch. If you want to play for us, come to tryouts in November.",
            "You need a physical first, where a doctor checks that you're healthy. Next year you play one on one."],
        2: ["He's still out there trying that move you did.",
            "Girls and boys each have a varsity, a JV and a C team. Next year you play a whole season with us."],
        3: ["I don't know if I can watch another game like that, and you played in ten of them.",
            "Our girls played at state in 2026. Next year you're one win away from it yourself."],
        4: ["I'm proud of this team. Go get some water and then talk to your family.",
            "Come back next winter and watch a game. Somebody will save you a seat."],
        "senior": ["Too bad you only found us now. You can always come and watch a game."],
    },
    again="Do you want to go back out on the court?",
    lost="Some days nothing goes in. Grab a ball if you want to go again.",
    tips={
        1: ["Let go of the ball when it gets to the little line over your head.",
            "The yellow balls count double, so take your time with those."],
        2: ["Listen to what he says and do the opposite.",
            "When he says you'll throw it, just tap the key and he jumps for nothing. Then hold it and throw."],
        3: ["The clock doesn't start until you move, so read what you have to do first.",
            "The guy from Sumner High fakes a lot. Don't jump until he really jumps."],
        4: ["When they have the ball, stay close and don't jump until he does.",
            "After the timeout you can pass to your teammate. Get away from your guy, and she throws it back."],
    },
    visitor="You have to be on the team to play here today. You can watch as long as you want.",
    board=["There's a girls team and a boys team, and each one has varsity, JV and a C team.",
           until("2027-11-15", "You have to try out. The first day is Monday, November 15, 2027.", "You have to try out. Tryouts are in November."),
           "You need a physical first. That's a checkup at the doctor, and it counts for two years.",
           "You also have to be passing five of your six classes.",
           until("2027-01-13", "The boys play at Sumner on January 6 at 7, and at home on January 8 and 13."),
           until("2027-01-13", "The girls play at Puyallup on January 13.")],
    badges=["basketball-shootout", "basketball-one-on-one", "basketball-four-seconds", "basketball-state"],
)

# the superfan gets people to come to the game on Friday, and every year it's another one

FRIDAY = {
    1: ("The student section dresses up for the game on Friday. Do you have a white shirt?", "Yeah.", "No.",
        "Good. Wear it on Friday and sit with us behind the hoop.",
        "Any white shirt works. It can even have a stain on it."),
    2: ("On Friday we all wear black to the game. Do you have a black shirt?", "Yeah.", "No.",
        "Then you're all set. Come early because the good seats go fast.",
        "How do you not have a black shirt? I have like nine."),
    3: ("Friday's game is Neon Night. Do you own anything neon?", "Yeah.", "No.",
        "Can I borrow it? I planned this whole thing and I have nothing to wear.",
        "Me neither. And I planned this whole thing."),
    4: ("Friday is the last home game of the season. You're coming, right?", "Yeah.", "Maybe.",
        "Good. It's my last one too. I'm probably going to cry.",
        "No, you have to. It's my last one too."),
}


@on_talk("superfan")
def superfan():
    asks, yes, no, good, bad = FRIDAY[(yield get("year"))]
    says_no = yield choose([yes, no], prompt=asks, who="superfan")
    yield say(bad if says_no else good, who="superfan")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("shooter")
def shooter():
    yield from says("shooter",
                    "I'm trying to make a basket from all the way back here. Not even the seniors can do it.",
                    "I still try the long one every day. Yesterday the ball hit the rim.",
                    "Did you see that? It almost went in. I've been trying this one for three years.",
                    "I finally made the long one on Sunday, and nobody was here to see it.")


@on_talk("painter")
def painter():
    yield from says("painter",
                    "I'm painting the paws for the team. Careful, this one's still wet.",
                    "Somebody leaned on the wet paint again. Now I have to do this whole paw over.",
                    "They want a paw in the upstairs gym too. I've never even been up there.",
                    "I've painted every paw up here since my first year. I'm so sick of paws.")
