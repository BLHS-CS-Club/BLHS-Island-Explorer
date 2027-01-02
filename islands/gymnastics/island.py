"""Gymnastics. Vault, bars, beam and floor, and the girl who has chalk on both hands."""
from grape import island, on_talk, person
from vine import get, say, until

from fifteen import FifteenDays
from inches import FourInches
from nine import NinePointSix
from state import SixGo

YEARS = {1: FifteenDays, 2: FourInches, 3: NinePointSix, 4: SixGo}


def event(year):
    return YEARS.get(year, SixGo)(year)


# she's on the team, and she can't touch anything because of the chalk
island(
    host="host",
    game=event,
    find="Talk to the gymnast with chalk on both hands.",
    hello={
        1: ["Hi, I'm on the gymnastics team. It's a girls' sport, and we do four events: vault, bars, beam and floor.",
            "You need 15 days of practice before your first meet against another school, so we're here every day.",
            "Today it's the bars. Swing, let go, do a flip and catch the next bar. Can you do 145 flips before the meet?"],
        2: ["We have a meet against Sumner tonight, and it's on a ship. A judge gives you points, and ten is the most.",
            "You're on the beam. It's four inches wide, and there's a storm. Can you hold your poses when it's calm?"],
        3: ["This year you're on the floor. You do your routine to music, and there are springs under the carpet.",
            "Land in the light and on your feet. In 2016 a gymnast from here got a 9.6 at state. Can you get one too?"],
        4: ["We're at state! Six of us go on every event, but only the best five scores count.",
            "Today you do the vault for all six of us, and on Saturday all four events in one run. Do you want some chalk?"],
    },
    after={
        1: ["We fall into the foam all day in practice. That's how you learn it.",
            "Nobody gets cut, so just come. First get a physical, that's a checkup at the doctor. Next year we have a meet."],
        2: ["I've never seen a beam routine in a storm before.",
            "Practice starts in November, and state is in February. Next year you're on the floor."],
        3: ["They're still clapping up there on the cubes.",
            "One bad landing doesn't ruin a meet, because only five scores count. Next year we go to state."],
        4: ["The teams go on the first day, and the best ones come back on the second. That was you.",
            "Practice starts in November. Ask at the office if you want to do it for real."],
        "senior": ["Now you've got chalk on you too."],
    },
    again="I didn't even wash my hands yet.",
    lost="I fall off that thing every single day.",
    tips={
        1: ["Let go when there's a 2 on top of the dots. That always gets you to the next bar.",
            "Then hold Space again while you're in the air, or you can't catch it."],
        2: ["Lean to the side the wave comes from, and start before it hits the ship.",
            "A long pose counts more than three short ones. Stand on both feet again when you see a wave."],
        3: ["Hold Space right when the floor throws you up, and let go before you're down.",
            "Every time you land in the light, the next jump gets higher."],
        4: ["Press when her foot is on the paw, and let go a little before she's down.",
            "When a parrot sits on your paw on Saturday, hold the arrow key to the other side."],
    },
    visitor="You're standing in our chalk.",
    board=["You need 15 days of practice before your first meet.",
           until("2027-11-15", "Next season: first practice Monday, November 15, 2027."),
           "Six from a team go on each event, and the best five scores count.",
           until("2027-02-20", "4A state: February 19 and 20, 2027, Sammamish High School, Bellevue.")],
    badges=["gymnastics-days", "gymnastics-judge", "gymnastics-nine", "gymnastics-state"],
)

person("foam_kid", "friend", at="foam", facing="north-west", label="A kid by the foam")
person("films", "neighbor", at="films", facing="north", label="Somebody's grandma")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("foam_kid")
def foam_kid():
    # he fell in once, and his phone is still in there
    yield from says("foam_kid",
                    "When somebody loses a shoe in the foam, I climb in and get it. I have four so far.",
                    "That's chalk. You rub it on your hands so you don't slip off.",
                    "There are springs under the blue carpet. Jump once and you feel it.",
                    "I found another shoe in the foam. Is it yours?")


@on_talk("films")
def films():
    # she films every meet, and she stands where she can see all of the floor
    yield from says("films",
                    "My granddaughter's on the team. I film every meet, so she can watch it later.",
                    "When she's on the beam I can't look. I hold up the camera and look at my shoes.",
                    "This is the floor. I like it best, because of the music.",
                    "I finally filmed her whole beam routine, and my thumb's in front of it.")
