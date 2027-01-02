"""Baseball. Every year he stands somewhere else on the field."""
from grape import island, on_talk, person
from vine import get, say, until

from catcher import Catcher
from final import Final
from outfield import Outfield
from tryout import Tryout


def today(year):
    return (Tryout, Catcher, Outfield, Final)[min(year, 4) - 1](year)


# He's been batting all afternoon. He chews sunflower seeds and watches the ball while he talks to you.
# Until we know which Olson the coach is, he runs the island, and he calls him Coach Olson.
island(
    host="host",
    game=today,
    find="Talk to the one with the bat, up the stairs.",
    hello={
        1: ["Hi, I'm on the baseball team. We play against other high schools in the spring, and today is tryouts.",
            "The coaches watch you hit, and then they decide who gets to be on one of our three teams.",
            "Hold the ring on the ball and swing, and let the bad ones go. Can you hit some to the boats back there?"],
        2: ["You made JV, that's our second team. You're the catcher, so you catch every ball our pitcher throws.",
            "Pull it into the box before the umpire looks, and he calls it a strike. Can you get six of them out?"],
        3: ["It's April, and we have a home game today. If we're ten runs ahead after five innings, it ends early and we win.",
            "You play center field, right at the fence. Jump up and catch the ball before it goes over. Can you do that?"],
        4: ["This is the state final against Sumner. They're winning 3 to 0, and nobody can hit their pitcher.",
            "But he's only allowed to throw 105 times in a day. Can you hit every good ball until he has to stop?"],
    },
    after={
        1: ["We're out of baseballs. The people in the boats took all of them home.",
            until("2027-03-01", "Practice starts on March 1. A doctor checks you first, that's the physical. Next year you're our catcher in the rain.",
                  "Practice starts in March. A doctor checks you first, that's the physical. Next year you're our catcher in the rain.")],
        2: ["That mud is never coming out of your uniform.",
            "On JV one extra person can bat, so more people get to play. Next year you're out in center field."],
        3: ["That really happened in April 2026. We won 12 to 2, and the last hit was a home run.",
            "The best teams play for the state title in Everett in May. Next year you bat in that game."],
        4: ["That was the longest inning of my life.",
            "The 105 throws are a real rule, and the pole is one too. When the ball hits it, it's a home run."],
        "senior": ["I'm glad you got to play with us once before you graduate."],
    },
    again="Do you want to play baseball again?",
    lost="Baseball's hard, and everybody strikes out sometimes. Talk to me when you want to try again.",
    tips={
        1: ["Keep your ring on the ball and swing when the big ring gets small.",
            "If you swing a little early, the ball goes left. That's how you get it to a different boat."],
        2: ["The umpire only sees where your glove is when he opens his eyes. So pull it into the box fast.",
            "When the runner goes, throw the ball to second base right after you catch it."],
        3: ["Jump at the fence, and then jump again off the boards. You can also hold on to the top and wait.",
            "In the storm, watch the petals. The ball goes where they go."],
        4: ["Swing when the ring is small. Press up for a high ball and down for a low one.",
            "When the ring is red, the ball's too far away. Let that one go."],
    },
    visitor="Only people on the baseball team can bat today. You can still look around, but watch out for the balls.",
    board=["Baseball is a spring sport for boys, and Bonney Lake has three teams. They're called varsity, JV and C.",
           until("2027-03-01", "Practice starts on Monday, March 1, 2027. You have to try out, and not everybody makes it.",
                 "Practice starts in March. You have to try out, and not everybody makes it."),
           "You need a physical before your first practice. That's a checkup at the doctor, and it counts for two years.",
           "The head coach is {host}. He teaches math too.",
           "A pitcher can throw 105 pitches in one day. After 76 he has to rest for three days."],
    badges=["baseball-boat", "baseball-plate", "baseball-fence", "baseball-105"],
)

person("net", "sister", at=(174, 417), facing="west", label="A girl with a net")
person("lost", "boy-letterman", at=(238, 238), facing="south", label="The left fielder")
person("snacks", "girl-curls", at=(349, 279), facing="south", label="The girl at the snack stand")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("net")
def net():
    # she waits next to the landing, because that's where the home runs come down
    yield from says("net",
                    "I stand here with a net, and when somebody hits a ball over the fence, I get to keep it.",
                    "Nobody hits a ball this far in the rain. I've only caught water so far.",
                    "I have eleven baseballs at home now. My mom says that's enough.",
                    "It's the state final, so I brought a bigger net.")


@on_talk("lost")
def lost():
    # he's been looking for his ball for four years, right in front of the biggest one there is
    yield from says("lost",
                    "I play left field, and I lost the ball out here. Have you seen it?",
                    "I lost another one. In left field you run after baseballs all day.",
                    "Everybody says there's a ball right behind me. I need a smaller one.",
                    "I've played left field for four years, and I've lost a ball every year.")


@on_talk("snacks")
def snacks():
    # the paper wrote in April 2026 that there was a snack stand, and that you could buy team stuff
    yield from says("snacks",
                    "There's a snack stand at our home games, and you can buy team stuff here too.",
                    "When it rains, everybody wants hot chocolate and nobody wants a hat.",
                    "The stands were full when we won by ten runs. I ran out of hot dogs in the third inning.",
                    "I'm coming to the final too. Somebody has to bring the sunflower seeds.")
