"""Math Club. A compass drew this island, and whoever has the chalk needs somebody for something every year."""
from grape import island, on_talk, person
from vine import get, say, until

from break_down import BreakItDown
from hill import BuildTheHill
from knowdown import Knowdown
from ship import SolveForX


def today(year):
    """Every year is another game."""
    return (BuildTheHill, BreakItDown, SolveForX, Knowdown)[year - 1](year)


island(
    host="host",
    game=today,
    find="Talk to the girl with the chalk.",
    hello={
        1: ["Hi, I'm in Math Club. We do the math you don't get in class, and we practice for contests.",
            "I drew a graph on the board for today, but somebody wiped the line off. Only the dots are left.",
            "Draw the line again, right through the dots. You ride on it in a chair. Can you hit them all?"],
        2: ["Today we practice in teams of four, like they do at the Math is Cool contest. My team still needs somebody.",
            "Jump on the numbers and they break in two. What can't break is a prime, so run into it. Can you get 45 points?"],
        3: ["In the state math contest, teams work on one real problem for months. I'm practicing with this ship, and it tips over.",
            "Load it so both sides count the same. A crate counts more when it's far from the mast. Can you keep it level?"],
        4: ["The Knowdown is like a spelling bee with math. The state math contest ends with one, and we do our own here.",
            "Cut things in half with the golden string. Whoever's off the most sits down. Can you be the last one?"],
    },
    after={
        1: ["Nobody's ever ridden a chair on one of my graphs before. If you want to join, just ask {host}.",
            "We're in {where} on {days}, {time}. Next year we practice for a contest."],
        2: ["30,030 looks so big, and then it's only the first six primes.",
            "One round at the state contest is for people from three different grades. Next year you help me load a ship."],
        3: ["The ship made it through the storm, and nobody had to swim. You can load mine any time.",
            "We practice for contests all year, so there's always a new problem. Next year is the Knowdown."],
        4: ["I would've cut Mount Rainier way more to the left.",
            "In the real Knowdown you only use your head at first. Then you get paper, and a calculator at the end."],
        "senior": ["I wish you'd found us earlier, but you can still come for the rest of the year. Just ask {host}."],
    },
    again="Do you want to do the Math Club game again?",
    lost="We get things wrong in here all the time. Talk to me when you want to try again.",
    tips={
        1: ["Look at the next dot, and move the chalk up or down until it's as high as the dot.",
            "The chalk can't draw where it rains. Go up before it, and you fly over. Then go down again to the next dots."],
        2: ["Come down on a number from above. When you run into one that still breaks, it knocks you over.",
            "When a number can't break, it's a prime. Run into it and it's yours."],
        3: ["Look which side of the ship hangs down, and put the next crate on the other side.",
            "A crate counts its number times the number under it. A 3 on the fourth mark is 12."],
        4: ["Run under it and the string gets caught in it. Then you have time to find the middle.",
            "When the left piece has to be a quarter, count the squares on the paper."],
    },
    visitor="Only people in Math Club can do this one. You can still look around.",
    board=["Math Club is for people who want more math than there is in class. Some of it is practice for contests.",
           "We're in {where} on {days}, {time}. To join, come by and ask {host}.",
           until("2027-03-10", "The state math contest has its regionals on March 10, 2027, and the finals are on April 17 in Ellensburg.",
                 "The state math contest starts with a team project in February, and the finals are in April."),
           until("2027-03-28", "You can also send in art you made with math. It's due on March 28, 2027.")],
    badges=["math-club-hill", "math-club-primes", "math-club-ship", "math-club-knowdown"],
)

person("counter", "boy-blond-letterman", at="counter", facing="south", label="a kid who counts")
person("rain", "girl-blue-rain-jacket", at="rain", facing="north-west", label="a girl in a rain jacket")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("counter")
def counter():
    yield from says("counter",
                    "Look at the gold line in the floor. It grows like this: 1, 1, 2, 3, 5, 8, 13.",
                    "Add the last two and you get the next one. 8 and 13 is 21. I could do this all day.",
                    "I want to go to the math contest. You need four people on a team, so I'm still looking for three.",
                    "Somebody asked where the gold line ends. It doesn't, they just ran out of floor.")


@on_talk("rain")
def rain():
    yield from says("rain",
                    "I helped with the graph on the big board. It's only chalk, so I hope it doesn't rain today.",
                    "It rained last night, and the whole graph was gone. I came early and drew it again.",
                    "I'm making a picture out of graphs. The state contest has a part for art you made with math.",
                    "I've drawn that graph on the big board four times now. This year I took a picture before it rains.")
