"""The Pantherettes. Little kids in the commons, the old team at halftime, a march against Sumner, and state in Yakima."""
from grape import island, on_talk, person
from vine import get, say, until

from clockwork import Clockwork
from eight import Eight
from giants import Giants
from kick import Kick


def dance(year):
    return (Eight, Giants, Clockwork, Kick)[year - 1](year)


# she's the captain, she counts everything, and there's always something missing
island(
    host="host",
    game=dance,
    find="Talk to the dance captain on the music box.",
    hello={
        1: ["Hi, I'm the captain of the Pantherettes. That's our school's dance team. We dance at games and contests.",
            "We also teach little kids from town. Today they each get a pom-pom, and then they dance at a real game.",
            "A dance team moves like one person, so we do whatever you do. Can you find each of us a little dance partner?"],
        2: ["It's halftime at the football game, and everybody who used to be on this team came back to dance with us.",
            "The fog is so thick that nobody can see us. But they can see your shadow, and it's huge. Can you wake them up?"],
        3: ["We do military this year. That's a dance where lines turn like a clock and everybody stops at the same time.",
            "You're at the wrong end of the hall, and the show starts soon. Can you swing from line to line to get here?"],
        4: ["We're at state in Yakima. That's the contest for the best dance teams in Washington, and we do kick.",
            "Lights roll to your feet. Kick them up until the sun is bright, and if the drums stop, keep counting. Ready?"],
    },
    after={
        1: ["The kids do this dance at halftime now. One of them took your pom-pom home.",
            "Tryouts are every spring. Ask the athletic director when. Next year the old team comes back to dance with us."],
        2: ["That really works. Stand in front of a bright light in the fog, and your shadow is as big as a house.",
            "Everybody who used to be on the team can come back and dance every November. Next year we do military."],
        3: ["I heard everybody counting out loud. We even do that in the car.",
            "That's hours of practice every week, so nobody bumps into anybody. Next year we go to state with kick."],
        4: ["The drums stopped and nobody stopped kicking. I still have goosebumps.",
            "Kick is our best dance. The team won state with it four years in a row."],
        "senior": ["You should have tried out as a freshman. You would've had four years of this."],
    },
    again="Do you want to dance with the team again?",
    lost="That's okay, nobody gets it the first time. Drink some water, and then you can try again.",
    tips={
        1: ["Whoever stands in a light still needs a partner. Look at them and not at yourself.",
            "When the ticking gets slow, hurry. Every time we meet in the middle, it gets wound up again.",
            "Stay out of the middle until all eight of you have a partner, or everybody bumps heads."],
        2: ["Count with the lamps in the grass. Leap on 7, and you're at the very top on 8.",
            "Hold Space longer and you leap higher. The top row only gets up for a big leap."],
        3: ["Watch the gold line on the floor. Hold on until it lights up, and then let go.",
            "When I yell about face, hold on until they've turned around."],
        4: ["Kick when the light is right at your foot. Teal is your left leg, and gold is your right leg.",
            "When the drums stop, keep kicking left and right, just as fast as before."],
    },
    visitor="Only people on the dance team can dance today. You can still look around.",
    board=["The Pantherettes are the school's dance and drill team. They dance at games and at contests.",
           "Tryouts are in the spring, for the next school year. Ask {athletic director}, the athletic director, when they are.",
           until("2027-03-27", "State is on March 27, 2027, at the SunDome in Yakima."),
           "By 2024 the team had won state eleven times, and six of those were in kick.",
           "It's a lot of practice. In 2024 it was at least nine hours a week, all year long.",
           "They teach dance classes for little kids too. Those are in the city's recreation guide."],
    badges=["pantherettes-kids", "pantherettes-halftime", "pantherettes-military", "pantherettes-kick"],
)

person("freshman", "girl-headscarf", at=(172, 296), facing="south", label="A freshman", does="dances")
person("former", "girl-red-braids", at=(364, 290), facing="east", label="A former Pantherette")
person("brother", "boy-black-hoodie", at=(330, 328), facing="south-east", label="Somebody's brother")


def says(who, *times):
    """What they say goes with how often he has been here."""
    yield say(times[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("freshman")
def freshman():
    # she wants to try out in the spring, and she practices on the tape the little kids stand on
    yield from says("freshman",
                    "I want to try out for the dance team this spring. I'm learning the dance the little kids do.",
                    "I'm still practicing for tryouts. I keep turning left when everybody else turns right.",
                    "Tryouts are soon, so I practice every day after school. Does this look right to you?",
                    "I made the team! I forgot half the dance at tryouts, and they still picked me.")


@on_talk("former")
def former():
    # there are eleven golden dancers, one for every time they won state, and she looks at the empty place
    yield from says("former",
                    "I used to be on this team. There's a golden dancer here for every time we won state.",
                    "I came back to dance at halftime tonight. I haven't done this in years, and I still know all of it.",
                    "There are eleven golden dancers and one empty place. That's for the next time the team wins state.",
                    "When I was on the team we carried our own speaker to every game. Now they have a spotlight.")


@on_talk("brother")
def brother():
    # his sister dances, so he has been everywhere they've been, and now he waits for the bus
    yield from says("brother",
                    "My sister's on the dance team. I've seen this dance so often that I could do it myself.",
                    "My sister counts to eight all day. That's how dancers know when the next move comes.",
                    "I go to every contest because of my sister. State is in Yakima, on the other side of the mountains.",
                    "They practiced this one dance for months, and at state it's over after a few minutes.")
