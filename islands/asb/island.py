"""ASB, the students who run the assemblies, the parade and Pack the Gym. Their hill is one big stand."""
from grape import island, on_talk, person
from vine import get, say

from assembly import Assembly
from pack import PackTheGym
from parade import Parade
from sumner import BothSides


def tonight(year):
    """Every year is another day, with another game."""
    return (Assembly, Parade, PackTheGym, BothSides)[year - 1](year)


island(
    host="host",
    game=tonight,
    find="Talk to {host} under the giant shirt. She helps run ASB.",
    hello={
        1: ["Hi, I'm {host}. This is ASB, the Associated Student Body. They plan homecoming and all the assemblies.",
            "The first assembly starts in a minute, and everybody in the stands is asleep.",
            "You get the T-shirt cannon. Whoever catches a shirt stands up. Can you wake up the whole gym?"],
        2: ["ASB runs the homecoming parade. It goes right through town to our football stadium.",
            "You're leading it this year. Go up to everybody who waves and bring as many people as you can."],
        3: ["Tonight is Pack the Gym. Everybody comes to cheer for the Spanthers, our Special Olympics team.",
            "Every group of friends needs a row where they all fit. Can you fill up the whole gym?"],
        4: ["Tonight we play basketball against our biggest rival. Sumner even brought their own T-shirt cannon.",
            "Whoever catches your shirt cheers for us. Can you get more people on our side than Sumner does?"],
    },
    after={
        1: ["Look up there. One of the shirts is stuck on our scoreboard.",
            "If you want to help us plan things, just ask me. Next year you could lead the homecoming parade."],
        2: ["I didn't think that many people would come with you.",
            "The whole town can come to the pep rally after the parade. Next year you can help with Pack the Gym."],
        3: ["The Spanthers had so much fun running through that tunnel.",
            "Last time the first 75 people got a free shirt too. Next year it's us against Sumner."],
        4: ["My ears are still ringing.",
            "You should get an ASB card if you like going to games. It's {asb price} and all the home games are free with it."],
        "senior": ["I'm glad you got to do this with us before you graduate."],
    },
    again="Do you want to help ASB again?",
    lost="That didn't really work. Talk to me when you want to try it again.",
    tips={
        1: ["Hold Space until nine people light up and then let go.",
            "Wake up one whole section first. They sit down again when they're alone."],
        2: ["Walk up to the people who wave. The others want to see a bigger parade first.",
            "Hold Space when you go past a dog or a food truck. Then nobody stays behind."],
        3: ["Fill one row all the way before you start the next one.",
            "The numbers on the left tell you how many seats are free in every row."],
        4: ["Get the parents in the middle first.",
            "When Sumner gets some of our people, send your next shirts right back there."],
    },
    visitor="Only people who picked ASB this year can help us. You can still look around.",
    board=["ASB is short for Associated Student Body. We plan homecoming, the assemblies and nights like Pack the Gym.",
           "Every student is in ASB already. If you want to plan things, ask {who}.",
           "An ASB card costs {asb price}, and then the home games are free.",
           "The homecoming parade goes down 104th Street to Food Truck Alley and the stadium. The whole town can come."],
    badges=["asb-assembly", "asb-parade", "asb-pack-the-gym", "asb-both-sides"],
)

person("painter", "girl-red-braids", at=(322, 247), facing="north-east", label="the sign painter")
person("hungry", "boy-red-hair", at=(136, 372), facing="north-west", label="a hungry kid")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("painter")
def painter():
    yield from says("painter",
                    "I paint the signs for ASB. This one says BUILD THE HILL as soon as I finish the last L.",
                    "I'm painting the signs for the homecoming parade. Every single club wants one.",
                    "I'm painting the sign for Pack the Gym. That's when everybody comes to watch our Special Olympics team play.",
                    "This one is for the game against Sumner. It has to be big enough to read from their side of the gym.")


@on_talk("hungry")
def hungry():
    yield from says("hungry",
                    "ASB throws T-shirts at every assembly. I've never caught one.",
                    "The food trucks come for homecoming. The line for donuts is always the longest.",
                    "I'm eating before Pack the Gym starts. I don't want to lose my seat for a corn dog.",
                    "Everybody comes to the Sumner game. I'm getting my corn dog before the line gets long.")


# the other one of the two advisors. he comes with the map, because he has a figure of his own
@on_talk("mr_bradley")
def bradley():
    yield from says("mr_bradley",
                    "I'm {host of game-design}, the other ASB advisor. Every student here is in ASB. Just tell me if you want to help.",
                    "All the clubs and teams can walk in the homecoming parade. People come from all over town to watch it.",
                    "The Spanthers play for two schools. It's the Sumner Spartans and the Bonney Lake Panthers in one team.",
                    "The students plan all of these nights. {host} and I are the two advisors who help them.")
