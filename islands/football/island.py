"""Football. Coach Bruce has a game for you every year, and every one of them is another one."""
from grape import island, on_talk
from vine import get, say, until

from big_games import NeonNight, Olympia, StateFinal
from football import Football


def tonight(year):
    """Every year is another game."""
    return (Football, NeonNight, Olympia, StateFinal)[year - 1](year)


island(
    host="host",
    game=tonight,
    find="Talk to {host}, the football coach, by the goal posts.",
    hello={
        1: ["Hi, I'm {host} and I coach the football team. Before every season, the team splits up and plays itself.",
            "That's tonight, and you're the quarterback, so you throw the ball. Can you score some touchdowns?"],
        2: ["It's Neon Night, our first home game. Everybody in the stands wears the brightest thing they have.",
            "You have two receivers tonight. Throw it to the one who's open before the other team gets to you."],
        3: ["Olympia High is here tonight. They're in our league, and right now we're one touchdown behind.",
            "You play defense too. Take the ball away from them and go score."],
        4: ["This is the state final at Husky Stadium in Seattle. Whoever wins tonight is the state champion.",
            "We need three touchdowns, and there isn't much time left. Catch the kick and run."],
    },
    after={
        1: ["That was fun to watch. We don't have tryouts, so everybody who comes in August is on the team.",
            "You do need a checkup from a doctor before that. Next year you play on Neon Night."],
        2: ["I couldn't hear a thing out there. Did you know this team won a state title for its grades?",
            "You have to pass at least five classes to play. Next year we play Olympia High, and you're on defense too."],
        3: ["That was a close one. Tomorrow we watch the whole game on video and see what we can do better.",
            "Next year you can play in the state final at Husky Stadium in Seattle."],
        4: ["Go find your family. They came all the way to Seattle for this.",
            "Come back and watch a home game at Panther Stadium next fall."],
        "senior": ["I wish you'd played all four years. Come and watch a home game sometime."],
    },
    again="Do you want to play that game again?",
    lost="We didn't get that one. We can play it again as soon as you're ready.",
    tips={
        1: ["Draw a line with a sharp turn in it. The guy on your receiver can't keep up with that.",
            "Don't throw it right away. Your receiver yells when he's open."],
        2: ["Look at both receivers before you throw. Most of the time one of them is open.",
            "Draw a new line every time, because they remember the last one."],
        3: ["The ball comes down right on the X. Stand there and jump for it.",
            "When we have the ball, draw your line around the guy in the middle."],
        4: ["Jump over anybody who dives at you.",
            "The clock stops when you run off the side of the field. That saves time."],
    },
    visitor="Only the team can be on the field tonight. Walk around and look at everything else.",
    board=["Football is in the fall. There's a varsity team, a JV team and a freshman team, and there are no tryouts.",
           until("2027-08-18", "The first practice is on Wednesday, August 18, 2027.", "Practice starts in August."),
           "You need a physical before the first practice. That's a checkup at the doctor, and it counts for two years.",
           "You have to be passing five of your six classes to play.",
           "In 2026 the team won the state title for the best grades, with a 3.514 average."],
    badges=["football-black-and-white", "football-neon-night", "football-olympia", "football-state-final"],
)


def says(who, *nights):
    """What they say goes with the game that's on tonight."""
    for text in nights[min((yield get("rank"))["taken"], 3)]:
        yield say(text, who=who)


@on_talk("thrower")
def thrower():
    yield from says("thrower",
                    ["We're playing against each other tonight. My ride home is on the other team."],
                    ["I'm warming up my arm for Neon Night. My receivers say I throw too hard."],
                    ["Olympia throws the ball a lot. We practiced defense all week because of that."],
                    ["We're playing for the state title tonight. I slept like two hours."])


@on_talk("the_rock")
def the_rock():
    yield say("It says PANTHERS with a football and a teal BL. There's one like it in front of the school.", who="the_rock")
