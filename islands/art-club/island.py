"""Art Club. He draws in all four years, and every year something else makes it hard."""
from grape import island, on_talk, person
from vine import get, say

from ant import NoPeeking
from ceiling import YourTile
from brush import Brush
from winter import WinterNight

person("easel_girl", "girl-black-headscarf", at="easel_girl", facing="north-west")
person("mixer", "boy-teal-sweater", at="mixer", facing="west")


def tonight(year):
    """Every year is another game."""
    return (Brush, NoPeeking, WinterNight, YourTile)[year - 1](year)


island(
    host="host",
    game=tonight,
    find="Talk to {host} by the big paw. She runs Art Club.",
    hello={
        1: ["Hi, I'm {host} and this is Art Club. We meet on {days} after school and make art, alone or together.",
            "We're painting the sail for this ship today. It's too big for any brush. That's why you're the brush.",
            "Jump into the paint, splat on the sail and fill the whole paw before it gets dark. Are you in?"],
        2: ["Today we draw without looking at the paper. A lot of artists do that to warm up.",
            "There's an ant on the table. Steer it along the edge of things, and your pencil goes the same way. Are you in?"],
        3: ["It's winter night. Little kids from the elementary schools are here, and we make art with them.",
            "Every kid outside the window wants to be something. Draw it on the glass, right on them. Can you do all ten?"],
        4: ["Some ceiling tiles in our school are painted. It's your last year, so we want four of yours up there.",
            "Choir Club came to watch. Every ring is one stroke, so press when it closes and hold on. Can you paint all four?"],
    },
    after={
        1: ["There's paint on the sail, on the floor and on all of us now. That's normal in Art Club.",
            "We're in {where} on {days} from {time}. You can just come. Next year you draw without looking."],
        2: ["I like the crooked ones best. Nobody else would've drawn them like that.",
            "Choir Club is next door in 505 on {days}. Next year little kids come to our winter night."],
        3: ["She drew you a crown. Nobody's allowed to clean that window now.",
            "Our club really helped at a winter night in December 2025. Next year you paint the ceiling."],
        4: ["Your four tiles are up there now. Everybody who walks under them is going to look up.",
            "At the regional art show in 2026 our students got three awards. One of them only used a pencil."],
        "senior": ["Who's going to paint with us after you graduate?"],
    },
    again="Do you want to make art with us again?",
    lost="Crooked is fine here. Talk to me when you want to try again.",
    tips={
        1: ["Look for the biggest bare spot before you jump. You can still steer in the air.",
            "The paint on you is gone after a few splats. Then you have to jump into the bucket again."],
        2: ["The ant walks faster when you stay close to the edge.",
            "Let go of everything when somebody says aah. Do the same when the artist looks up."],
        3: ["Big and simple is enough. Two circles are already a snowman.",
            "Draw it right around them, and start with the biggest part."],
        4: ["Press when the ring is closed, and keep holding until the brush is at the end.",
            "From the second tile on you push the brush. Hold the arrow you see, or drag it with the mouse."],
    },
    visitor="Only people in Art Club can paint today. You can still look around.",
    board=["Art Club, {days} {time}, {where}. {host} runs it.",
           "Choir Club is in 505 on {days of choir-club}, {time of choir-club}.",
           "Regional art show 2026: three awards for BLHS, and two of them were Best in Show."],
    badges=["art-club-the-brush", "art-club-no-peeking", "art-club-winter-night", "art-club-ceiling"],
)


def says(who, *years):
    """Everybody says one thing, and the next year something else."""
    yield say(years[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("artist")
def artist():
    # he sits for the drawing in the second game and paints next to Thor in the last one
    yield from says("artist",
                    "I'm in Art Club, and today I'm drawing my own shoes. You can draw whatever you want here.",
                    "You draw me today, and I draw you at the same time. Hold still when I look up.",
                    "The little kids only want me to draw dinosaurs. This is number nine.",
                    "I'm painting the ceiling with you today. The teal rings are mine, so I'll do those.")


@on_talk("easel_girl")
def easel_girl():
    yield from says("easel_girl",
                    "I'm painting the red tree next to our art room. Does it look like a tree to you?",
                    "I'm painting the red tree by our art room again. The leaves are the hardest part.",
                    "It's winter night, and I'm showing the little kids how I paint the red tree over there.",
                    "This is my fourth painting of the red tree by the art room. The first one looked like broccoli.")


@on_talk("mixer")
def mixer():
    yield from says("mixer",
                    "I'm mixing green for the sail we're painting today. It's only blue and yellow, so you can make it too.",
                    "I sat down on a stool with wet pink paint on it. Look before you sit down in here.",
                    "My little sister is here for winter night. She wants somebody to draw antlers on her.",
                    "We're painting ceiling tiles today, and the paint keeps dripping on my head.")
