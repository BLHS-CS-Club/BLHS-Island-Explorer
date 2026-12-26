"""Track and field. Coach Wilson has a meet today, and you're on the team."""
from grape import island

from meet import Meet

island(
    host="host",
    game=Meet,
    find="Talk to {host}.",
    hello={
        1: ["I'm {host}, and we have a track meet today.",
            "You're in three events. Are you warmed up?"],
        2: ["You're on the 4 by 100 relay this year, and Sumner is here to race us.",
            "Take good care of the baton, because it's the only one we have. Are you ready?"],
        3: ["I need another high jumper, and I think it should be you.",
            "You go over the bar backwards. Do you want to try it?"],
        4: ["This is your last season, and Sumner is really fast this year.",
            "You're in four events today, and I know you can do it."],
    },
    after={
        1: ["On the team you don't have to do all of these. You pick the events you like.",
            "We start in March. Next year you can run in the relay."],
        2: ["You ran the last leg of the relay, and whoever runs that one is called the anchor.",
            "Next year I want you to try the high jump."],
        3: ["There are longer races too. Four laps around the track is about a mile.",
            "Next year is your last season, and I'm putting you in four events."],
        4: ["That was your last meet here, so go tell a freshman to come out for track."],
        "senior": ["I'm glad you came out for track before you graduate."],
    },
    again="Do you want to run the meet again?",
    lost="The meet isn't over. Talk to me when you're ready to go back out.",
    tips=["You only jogged last time. Press Space every time a paw gets to the gold box, and you go faster and faster.",
          "Wait until you hear Go. If you leave too early twice, you're out of that race."],
    visitor="Only people on the team can run today, but you can stay and watch.",
    board=["Boys and girls are one team, with varsity and JV.",
           "You don't have to do every event, you pick the ones you like.",
           "Cross country in the fall, track in the spring. You can do both."],
    badges=["track-rookie", "track-relay-leg", "track-captain", "track-senior-captain"],
)
