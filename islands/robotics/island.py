"""Robotics. The team's driver is out sick, so you drive the robot in a match."""
from grape import island

from match import Match

island(
    host="host",
    game=Match,
    find="Talk to {host}.",
    hello={
        1: ["I'm {host}, and this is Panther Robotics. We build a robot every year and play matches with it.",
            "Our driver is sick today, and our match starts in a minute.",
            "Pick up the ducks and throw them into our net. Can you drive the robot?"],
        2: ["You already know how to drive, so this year you program the robot too.",
            "You pick three spots, and it drives to them by itself before you take over."],
        3: ["The rules are different this year, so watch the nets.",
            "A net only counts while it's lit up, and the two of them take turns."],
        4: ["This year you're the captain of our alliance. That's three robots that play together.",
            "You pick two robots to play with you, and red gets the rest."],
    },
    after={
        1: ["You can drive for us any time, so come by and see our robot.",
            "We're in {where} on {days}. Next year you can program the robot too."],
        2: ["If you liked programming the robot, you do a lot more of it in Robotics I.",
            "Next year we get a new game with new rules."],
        3: ["You drove well today, and I think you'd be a good captain.",
            "Next year you can pick the robots that play with us."],
        4: ["You've been on the team for all four years, so thank you!"],
        "senior": ["I'm glad you drove for us before you graduate.",
                   "If you know a freshman who likes robots, send them to {where}."],
    },
    again="Do you want to play another match?",
    lost="You only have to score a few yourself to get a star, so talk to me when you want to try again.",
    tips={
        1: ["Pick up three or four ducks before you drive home, because you can throw all of them at once.",
            "If a red robot has ducks on it, drive into it and it drops some."],
        2: ["Put your three cones where the most pineapples are.",
            "Your robot picks up everything it drives over, and then it comes back and throws it all into the net."],
        3: ["Look at our net before you throw, because everything bounces out while it's dark.",
            "When it's dark, go and pick up more balls, so you're full when it lights up again."],
        4: ["The robots you don't pick play for red, so take the ones you don't want to play against.",
            "The life rings they throw don't count for your star, so you have to score some yourself."],
    },
    visitor="You can look around, but you need Robotics on your schedule to drive in a match.",
    board=["Panther Robotics: {days}, {where}.",
           "Build season: people stay until about 9 at night.",
           "Robotics I: you build a robot in a small group and play the rest of the class. You program it too."],
    badges=["frc-rookie-auto", "frc-second-leg", "frc-sub-team-lead", "frc-fourth-season"],
)
