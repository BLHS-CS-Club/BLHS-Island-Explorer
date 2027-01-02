"""Girls Flag Football. The one who throws the ball stands at the foot of the hill, and every year there's another day to play."""
from grape import island, on_talk, person
from vine import get, say

from long_ball import LongBall
from opening_night import OpeningNight
from signals import Signals
from who_has_it import WhoHasIt


def tonight(year):
    """Every year is another game."""
    return (OpeningNight, WhoHasIt, LongBall, Signals)[year - 1](year)


island(
    host="host",
    game=tonight,
    find="Talk to the girl with the flag belts.",
    hello={
        1: ["Hi, I'm the quarterback, so I throw the ball. We play girls flag football, the newest sport at our school.",
            "Tonight we play our first game ever, against Spanaway Lake. It's 40 degrees, and the stands are full anyway.",
            "Nobody can tackle you, they have to pull a flag off your belt. Can you get to the end zone more than they do?"],
        2: ["We have practice today, and you're on defense. So now you're the one who pulls the flags.",
            "They run at you and hand the ball over on the way. Can you stay in front of it and pull the right flag?"],
        3: ["We're at Sumner tonight, down the hill from us. Everybody at Bonney Lake wants to beat them.",
            "I'm going to throw the ball really far. Can you catch it at the yellow ring and run to the end zone?"],
        4: ["This is the state final against Skyline, and it's so loud that nobody can hear the plays.",
            "A girl shows them with her arms: left, right or spin. Do them with her and remember them, and then run. Can you do that?"],
    },
    after={
        1: ["I can't feel my fingers anymore. I didn't think so many people would come and watch us.",
            "If you want to play, talk to {host}. Nobody got cut in our first season. Next year you play defense."],
        2: ["You're really fast. You almost got every flag we have.",
            "We had three teams in our first season, so a lot of people got to play. Next year we go to Sumner."],
        3: ["My arm is so tired. I've never thrown a ball that far before.",
            "I play softball too, and some of us run track. You can do more than one sport. Next year is the state final."],
        4: ["I was so nervous tonight. I practiced those signs in math all week.",
            "When we started, the signs were the hardest thing to learn. Now you know all of them."],
        "senior": ["You started as a senior, and one season later you know every play we have. I wish we'd met you as a freshman."],
    },
    again="Do you want to play flag football again?",
    lost="We can do better than that. Talk to me when you want to play again.",
    tips={
        1: ["Wait until she's close and then turn the other way. She can't stop that fast.",
            "When two of them come at once, press Space to spin.",
            "On wet grass you slip when you spin, so only turn there."],
        2: ["Don't wait in the middle. When nobody is in front of her, she gets faster and faster.",
            "Let her turn twice, and then go for her flag. When you jump too early, you're on the ground for a while."],
        3: ["Look for the yellow ring on the grass. That's where the ball comes down.",
            "Jump when the ring turns green."],
        4: ["Do every sign with her before you run. What you've done once is easier to remember.",
            "When she claps, forget everything she showed you before that."],
    },
    visitor="Only people on the flag football team can play. You can still look around.",
    board=["Girls flag football is the newest school sport in Washington. You pull a flag instead of tackling somebody.",
           "The season {when}. Talk to {host} if you want to play. Nobody got cut in the first season.",
           "You need a physical before the first practice. That's a checkup at the doctor, and it counts for two years.",
           "You have to be passing five of your six classes to play.",
           "Our first game ever was on December 2, 2025. It was 40 degrees, and the stands were full."],
    badges=["flag-first-game", "flag-grabber", "flag-sumner", "flag-final"],
)


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


# she plays softball, and she came over to try it

person("softball", "girl-blue-rain-jacket", at="rack", facing="north", label="Somebody from softball")


@on_talk("softball")
def softball():
    yield from says("softball",
                    "I'm looking for a belt that fits. It has to be tight, or the flags come off by themselves.",
                    "I play softball, and now I play this too. A lot of girls on this team came from another sport.",
                    "I'm checking the belts before we go to Sumner. Everybody needs two flags, one on each side.",
                    "Only seven of us are on the field at the same time. I go in after halftime.")


# he wants one of the big flags

person("little_brother", "cousin", at="under_the_flags", facing="west", label="A little brother", does="cheers")


@on_talk("little_brother")
def little_brother():
    yield from says("little_brother",
                    "My sister plays tonight. I want one of those big flags for my room.",
                    "My sister has practice, so I wait for her up here. You can see the whole field.",
                    "My sister plays against Sumner today. That's the school everybody wants to beat.",
                    "My sister is in the state final. I told everybody in my class about it.")


# his daughter is on the team, and he brings blankets

person("dad", "judge-man-gray", at="bench", facing="south", label="A dad with blankets")


@on_talk("dad")
def dad():
    yield from says("dad",
                    "My daughter is on the team. It's 40 degrees tonight, so I brought four blankets.",
                    "I'm still learning the rules. When somebody pulls a flag, the play is over, and nobody gets tackled.",
                    "I drove behind the team bus all the way to Sumner. I haven't missed a game yet.",
                    "My daughter says I can't yell her name at the final. I'm going to try really hard.")
