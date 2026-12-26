"""Cheer. First he does it for everybody who watches, and by the last year he's the one who holds somebody up."""
from grape import island, on_talk, person
from vine import choose, get, look_at, say, show, sound, until

from stand import BackToTheGame
from hill import Hill
from one_dot import OneDot
from paws import OnYourPaws


def day(year):
    return (BackToTheGame, Hill, OneDot, OnYourPaws)[year - 1](year)


island(
    host="host",
    game=day,
    find="Talk to {host} up on the hill. She's the cheer coach.",
    hello={
        1: ["Hi, I'm {host}, the cheer coach. We lead the cheers at football games and compete against other schools.",
            "There's a game tonight. We stand with our backs to the field, so we never see any of it.",
            "You shout a word at the stands, and they shout one back. Can you keep it going until everybody's up?"],
        2: ["This year you learn stunts. Four people throw you up, you do a trick at the top, and somebody catches you.",
            "The whole team is standing on this hill, so they can throw you all the way to the top. Do you trust them?"],
        3: ["We're in New York for the Macy's Thanksgiving Day Parade, and the TV camera is up on a crane.",
            "From up there our team is one big picture, and you're one dot in it. Can you find your spot?"],
        4: ["This is state. It's the last competition of the year, and it's in a huge round dome in Yakima.",
            "You're at the bottom this time, and a freshman stands on your paws. Can you keep her up?"],
    },
    after={
        1: ["I still don't know who won. We never do.",
            "We pick the new team in the spring, so just ask me when. Next year the team throws you in the air."],
        2: ["The Mini Panthers are kids from 4 to 14 who cheer with us, and they want to throw you again.",
            "You don't need to know how to do a flip to be on our team. Next year we're in a parade in New York."],
        3: ["Everybody at home saw the panther on TV. The eye was you.",
            "Two of our cheerleaders really were in that parade in 2025. Next year we go to state in Yakima."],
        4: ["She already asked if we can do it again.",
            "Our team got fourth place at state in 2026. I told them to get used to being there."],
        "senior": ["I'm glad you got to cheer with us before you graduate."],
    },
    again="Do you want to do the cheer again?",
    lost="Come back when you want to try it again.",
    tips={
        1: ["Stand on the light when the word comes down, and press Space on the beat.",
            "When we have the ball, catch the words but don't shout."],
        2: ["Press it when you stand still in the air. That's the very top.",
            "Steer to the next dock while you're still up there."],
        3: ["Look where a dot is missing, and run there before the picture starts to move.",
            "When all the pom poms shake, you're in the right spot. Stay in it when everybody moves."],
        4: ["Push on the side she tips to, and only a little.",
            "When we throw her, hold Space and let go on eight. When she comes down, press it again."],
    },
    visitor="Only people on the team can cheer with us today. You can still yell into the megaphone.",
    board=["We cheer at the games, and we go to competitions against other schools from November to February.",
           "The team gets picked in the spring, before the school year it's for. Ask {host} when that is.",
           "You don't need to know how to do a flip. Our routine at state doesn't have any tumbling in it.",
           "Mini Panthers are 4 to 14 years old. They cheer with us at the Black and White football game in August.",
           until("2027-02-06", "State is on February 6, 2027 at the SunDome in Yakima.", "State is every February at the SunDome in Yakima.")],
    badges=["cheer-nobody-knew", "cheer-mini-panthers", "cheer-34th-street", "cheer-dome"],
)

person("mini", "brother", at="the_boxes", facing="west", label="A Mini Panther")
person("sophomore", "boy-knit-hat", at="the_hole", facing="north-east", label="A sophomore")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("captain")
def captain():
    # she's a little hoarse, and she never stands still
    yield from says("captain",
                    "I'm the cheer captain. We practiced so much this week that I almost lost my voice.",
                    "I count out loud when we throw somebody up. One, two, down, up. Then nobody's too early.",
                    "My grandma is watching the parade on TV. I told her to look for the panther.",
                    "I tie everybody's bows before we go on. That takes longer than our whole routine.")


@on_talk("mini")
def mini():
    # he's next to the boxes that the big ones stand on
    yield from says("mini",
                    "I'm a Mini Panther. That means I get to cheer with the big kids, and I'm only six.",
                    "We're practicing how to catch somebody. Today we get to do it for real.",
                    "I watched the parade on TV. There was a panther made of people.",
                    "I want to go to state when I'm on the big team. Is Yakima far away?")


@on_talk("sophomore")
def sophomore():
    # the crane has had a piece of the hill up there for as long as he's been at this school
    yield from says("sophomore",
                    "BUILD THE HILL is on banners all over town. I guess somebody really got a crane.",
                    "That crane has been building the hill since September. There's still a hole in it.",
                    "There's a bird living in the tree on the crane now. That's why they can't put it back.",
                    "When the whole student section yells BUILD THE HILL, you can feel it in the benches.")


@on_talk("small_end")
def small_end():
    # whatever he yells into the megaphone comes back from the other side of the ocean
    what = yield choose(["Hello?", "BUILD THE HILL!", "Never mind"], prompt="It's a giant megaphone, and somebody left it on. What do you want to yell?")
    if what == 2:
        return
    words = "yell" if what == 0 else "yell_hill"            # what he yelled comes flying out of the bell
    yield sound("gull")
    yield show("shout", False)                              # the megaphone has a yell of its own every nine seconds, and that one waits
    yield show(words)
    yield look_at(words, ms=2800)                           # the bell is far away from the small end, so the camera goes there
    yield show(words, False)
    yield show("shout")
    yield say("Hello? Hello. Hello..." if what == 0 else "BUILD THE HILL, the hill, hill...")
