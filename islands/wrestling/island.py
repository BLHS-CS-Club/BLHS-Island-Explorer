"""Wrestling. The coach gets the mat ready, and every year somebody else wants to throw Thor on it."""
from grape import island, on_talk, person
from vine import get, say, until

from lights import LightsOut
from roll import UntilTheWhistle
from state import MatClassic
from tower import Juniors


def season(year):
    return (LightsOut, Juniors, UntilTheWhistle, MatClassic)[year - 1](year)


# he's always getting the mat ready for somebody. He really coached at Sumner once
island(
    host="host",
    game=season,
    find="Talk to {host} up the stairs.",
    hello={
        1: ["Hi, I'm {host}. I coach wrestling here. It's a winter sport, and we have a boys' and a girls' team.",
            "We have a match tonight. All the lights are off except for one big lamp over the mat.",
            "Take their legs before they take yours, then hold them down for two seconds. Can you pin a few people?"],
        2: ["The little kids have practice today. It's called Panther Junior Wrestling, and you can start when you're five.",
            "They'll all climb on you. Swing left and right until they fly over to the ropes and ring the bells."],
        3: ["We're wrestling Sumner tonight. That's the school down the hill, and I used to coach there.",
            "You don't stop until the whistle blows, no matter where you two end up. Can you pin him before that?"],
        4: ["This is Mat Classic, the state tournament. It's in the Tacoma Dome, and there are matches everywhere.",
            "You won this morning. Win three more and you're the state champion. They call your mat, and you run there."],
    },
    after={
        1: ["That's a lot of wrestling for one night. Nobody gets cut here, so you can join even if it's all new to you.",
            "First a doctor checks you, that's a physical. Practice starts in November. Next year you can help with the little kids."],
        2: ["They'll sleep well tonight. They practice at Mountain View Middle School, and some of them wrestle here later.",
            "Next year we wrestle Sumner, the school down the hill. That's a big night for everybody here."],
        3: ["I've never seen anybody end up in their gym before. When we wrestle Sumner, it's full on both sides.",
            "The best ones go to the state tournament in the Tacoma Dome. That's what we're doing next year."],
        4: ["Making it to the last match at state is something you'll tell people about for a long time.",
            "A girl from our school won it when she was a freshman, and then she won it again the next year."],
        "senior": ["I'm glad you found us before you graduate."],
    },
    again="Do you want to wrestle again?",
    lost="Everybody loses a match sometimes, and you can try it again right now.",
    tips={
        1: ["When the two red lights are far apart he's standing. When they're close together he's about to dive.",
            "You don't have to pin everybody. Let go when the next one gets close."],
        2: ["Let them go in the middle of a swing. That's when they're the fastest.",
            "Wait until the tower is tall. Then four of them fly at the same time."],
        3: ["What lies on the ground hits whoever is underneath. What hangs over the road hits whoever is on top.",
            "When a whole row of things comes, hold it down and keep turning."],
        4: ["When he pushes, push back. When his foot comes up, throw him.",
            "Every mat has its own whistle. Keep going until you hear ours."],
    },
    visitor="Only people on the team can wrestle today. You can still look around.",
    board=["Wrestling is a winter sport for girls and boys. Nobody gets cut, and you need a physical first, a checkup at the doctor.",
           until("2027-11-15", "First practice: Monday, November 15, 2027.", "Practice starts in the middle of November."),
           until("2027-02-20", "Mat Classic, the state tournament: February 19 and 20, 2027, in the Tacoma Dome.", "Mat Classic, the state tournament, is every February in the Tacoma Dome."),
           "Panther Junior Wrestling: from five years on, at Mountain View Middle School."],
    badges=["wrestling-lights-out", "wrestling-juniors", "wrestling-down-the-hill", "wrestling-mat-classic"],
)

person("junior", "sister", at=(157, 281), facing="south-east", label="A little kid")
person("teammate", "boy-hoodie", at=(236, 214), facing="north-east", label="A teammate")
person("searching", "girl-rain-jacket", walks="anywhere", label="A girl from the team")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("junior")
def junior():
    # she's the one who pins him in the second year
    yield from says("junior",
                    "I'm in Panther Junior Wrestling. You can start when you're five, and I'm five.",
                    "Today we all climb on you at the same time. That's my favorite part of practice.",
                    "I pinned you at practice last year. My mom has a picture of it.",
                    "I came to watch you at state. I want to wrestle in the Tacoma Dome when I'm big.")


@on_talk("teammate")
def teammate():
    # he looks at the banners all the time
    yield from says("teammate",
                    "Those banners are for people from our school who won state. The boys won it as a team in 2017.",
                    "There's a varsity team and a JV team. It's my first year, so I'm on JV.",
                    "I look at the banners before every match. One of them is for a girl who was still a freshman.",
                    "If you win today, you get a banner too. They'd have to move all of them to make room.")


@on_talk("searching")
def searching():
    # she loses something every year
    yield from says("searching",
                    "I'm on the girls' team, and I can't find my headgear. You wear it so your ears don't get hurt.",
                    "I found my headgear. One of the little kids was wearing it.",
                    "I wrestle right after you, and I only have one shoe. Did you see another one anywhere?",
                    "Girls have their own matches and their own champions at state. I want to be one of them.")
