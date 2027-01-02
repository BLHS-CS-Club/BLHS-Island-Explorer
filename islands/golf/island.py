"""Golf. Three little islands, and a match every year."""
from grape import island, on_talk, person
from vine import get, say, until

from boat import HoleTwo
from nine import Nine
from range import Range
from putt import Putt

YEARS = {1: Nine, 2: Range, 3: HoleTwo, 4: Putt}


def match(year):
    return YEARS[year](year)


# she never takes her visor off, and she's the one who has to find six people for every match
island(
    host="host",
    game=match,
    find="Talk to the girl from the golf team. She has a white visor.",
    hello={
        1: ["Hi, I'm on the golf team. You hit a small ball into a hole, and whoever needs the fewest hits wins.",
            "We have a match today. It's nine holes, and here they go over cliffs and water.",
            "Pull back, let go, and press again when the ball should drop. Can you play all nine for us?"],
        2: ["This is a driving range. You hit a whole bucket of balls here and find out how far they go.",
            "The longer you hold, the farther it goes. Hit the signs, and then the cart that picks up the balls."],
        3: ["We play Sumner tonight, on hole 2 of our home course. They moved the start back so far that we need a boat.",
            "Rock the boat to hit it farther. A ball on the green is 3 points, and a ball in the water costs you one."],
        4: ["This is state in Spokane. Only the good ones get to play on the second day, and you're one of them.",
            "Three holes are left, and you only have to roll the ball in. Lean left and right, and we all lean with you."],
    },
    after={
        1: ["The last hole goes down the tallest tree we have. I can't believe we really play that one.",
            "Girls play in the fall, boys in the spring. See a doctor first, for a physical. Next year we go to the range."],
        2: ["Everybody on a range tries to hit that cart. I've never seen it roll all the way into the lake.",
            "You don't need any practice days before your first match, only a physical. Next year we play Sumner."],
        3: ["We lost so many balls out there, and you can still see them glow in the water.",
            "The girls really played for points like that in 2025. The boys count their hits. Next year we're at state."],
        4: ["Everybody counted out loud while your ball hung on the edge. The rules really give you ten seconds.",
            "A boy and a girl from Bonney Lake both got to play on the second day of state in May 2026."],
        "senior": ["I'm happy you tried golf before you graduate. You can still play it when you're 80."],
    },
    again="Do you want to play golf again?",
    lost="You can still win this one. Talk to me when you want to try again.",
    tips={
        1: ["Press again while the ball is in the air, and it drops right there."],
        2: ["The ball needs a second to get there. Put the ring on the light in front of the cart, not on the cart."],
        3: ["Always hold the bright key under the boat, and change when the other one lights up."],
        4: ["When your ball hangs on the edge, lean to the other side every time they count a number."],
    },
    visitor="Only people on the golf team can play today. You can still look around.",
    board=["Home is High Cedars in Orting, with Mount Rainier behind it.",
           "Best round we ever had: 186, on Senior Night 2025.",
           until("2027-03-01", "Boys golf starts Monday, March 1, 2027. Girls golf is in the fall.", "The boys play in the spring and the girls in the fall."),
           "You need a physical before the first practice. That's a checkup at the doctor, and it counts for two years.",
           "You don't need any practice days before your first match. Only golf and bowling are like that."],
    badges=["golf-nine", "golf-cart", "golf-green", "golf-spokane"],
)

person("sheep-boy", "boy-teal-hat", at=(104, 191), facing="east", label="A sophomore")
person("cave-girl", "girl-red-braids", at=(357, 228), facing="south-east", label="A junior")
person("bag-boy", "boy-red-hair", at=(248, 323), facing="east", label="A freshman")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("sheep-boy")
def sheep_boy():
    # it lay down on his ball, and he's too polite to push it
    yield from says("sheep-boy",
                    "I'm waiting for that sheep to wake up. A long time ago sheep kept the grass short on golf courses.",
                    "That sheep drove the ball cart all morning, and now it's tired.",
                    "That sheep plays golf up in the lighthouse at night. It already hit the lamp.",
                    "We're taking the sheep to Spokane with us. It's asleep, so somebody has to carry it.")


@on_talk("cave-girl")
def cave_girl():
    # she hit it in there and is waiting for it to come out. a gold one does, every eleven seconds
    yield from says("cave-girl",
                    "I hit my ball in there, but the gold one isn't mine. You get three minutes to look, and then it counts as lost.",
                    "On the range you find out how far you hit with each club. I'm still finding out.",
                    "There's a golf course in Idaho where one green floats on a lake. You take a boat to get to it.",
                    "On Senior Night in 2025 the boys played the best round our school ever had.")


@on_talk("bag-boy")
def bag_boy():
    # he puts everybody's bag away, and he's thinking about hole 2.
    # page 26 of the handbook in island.json: no golf carts you drive and no caddies, but a cart you pull is fine
    yield from says("bag-boy",
                    "In a match nobody drives a golf cart. You carry your bag or pull it behind you for all nine holes.",
                    "The cart that picks up the balls has a cage around it. Somebody hits it every day.",
                    "On hole 2 they moved the start back 70 yards. I can't hit it that far, so I practice it every day.",
                    "A ball makes a dent when it lands on the green. You're supposed to fix it, or the next ball rolls right in.")
