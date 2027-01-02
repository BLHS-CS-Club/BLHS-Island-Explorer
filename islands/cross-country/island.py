"""Cross Country. The coach waits on the trail, and every year the race is somewhere else."""
from grape import island, on_talk, person
from vine import get, say, until

from cross_country import race

island(
    host="host",
    game=race,
    find="Follow the trail up to {host}.",
    hello={
        1: ["Hi, I'm {host}. This is the cross country team. We run about three miles, over fields, hills and mud.",
            "Today we race Sumner for The Shoe. It's a real shoe on a trophy, and the winner keeps it for a year.",
            "Stay right behind somebody to rest, then run past them. If you get into the top 10, we win it. Ready?"],
        2: ["This is the big race at Fort Steilacoom. 79 schools came in 2024, with tents, grills and food trucks.",
            "It rained all night, so the hills are all mud. Slide down and fly past as many people as you can. Ready?"],
        3: ["Seven people run for each team, but only the first five count. Add up their places, the lower number wins.",
            "You already ran today, so now you cheer. When one of ours gets slow, give them a high five. Can we win?"],
        4: ["This is state, on a golf course in Pasco. It's your last race for Bonney Lake.",
            "Stay close to every flag, above yellow and below red. You race yourself from the last three years. Can you win?"],
    },
    after={
        1: ["That was a real race, pond and all. In 2024 the girl in front fell in, swam out and still won.",
            "There are no tryouts. If you want to run, you can run, and practice starts in August. Next year it's all mud."],
        2: ["That's how the big meets go. You run, you eat, and you yell for everybody else.",
            "If you want to run next year, get a physical in the summer, a checkup at the doctor. You can't practice without one."],
        3: ["My voice is gone, so that was a good day. If two teams are tied, the sixth runner decides.",
            "Girls and boys race on the same day, so there's always somebody to yell for. Next year is state."],
        4: ["You started last out of 60, and today you ran at state. That's what four years of running do.",
            "A junior from here ran this course in 17:08 in 2026. Practice starts again in August."],
        "senior": ["Your first race here was state. Most people need four years to get there."],
    },
    again="There's another start in ten minutes.",
    lost="Everybody has a day like that.",
    tips={
        1: ["You ran out of breath too early. Stay behind somebody until the bar is full, then go.",
            "The side by the pond is wet and slow, so run on the other side."],
        2: ["Let go when the hill goes up again. That's when you fly.",
            "Hold it in the air to come down faster, and land where the hill goes down."],
        3: ["Look for the hand over somebody's head. That one needs a high five.",
            "In the dark he only runs while the next lantern is on, so light it for him."],
        4: ["Start turning before you get to the flag, then you get past it really close.",
            "In the fog, don't follow the others. Only the flags with a light count."],
    },
    visitor="Stay on this side of the rope.",
    board=[until("2027-08-23", "First practice: Monday, August 23, 2027, with Coach Revell and Coach Foster.",
                 "First practice is always in August, so start running in the summer."),
           "Seven run for varsity, and the first five count.",
           "In 2025 JV had no limit. Everybody who wanted to run could run.",
           until("2027-11-06", "State: November 6, 2027. In 2026 it was on the Sun Willows golf course in Pasco.",
                 "State is always in early November. In 2026 it was on the Sun Willows golf course in Pasco.")],
    badges=["cross-country-shoe", "cross-country-mud", "cross-country-five", "cross-country-fog"],
)

person("last", "boy-red-hair", at=(206, 316), facing="north-west", label="A runner")
person("grandma", "neighbor", at=(133, 305), facing="south-east", label="Somebody's grandma", does="cheers")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("last")
def last():
    # he's in all four races, and he's always the last one who comes in
    yield from says("last",
                    "I'm always the last one in. The whole team waits at the finish and yells anyway.",
                    "I took two minutes off my time since last year. I'm still last.",
                    "I'm number five now. The first five count, so today they need me.",
                    "I'm not running today. I'm here to yell when you come by the last flag.")


@on_talk("grandma")
def grandma():
    # she has a map of the trail, and it doesn't help her
    yield from says("grandma",
                    "They come by here three times.",
                    "I made 40 sandwiches. Twelve of them are wet now.",
                    "That cow follows anybody with a bell. I didn't know that when I bought one.",
                    "It's a long drive over the mountains to Pasco. I left before the sun was up.")
