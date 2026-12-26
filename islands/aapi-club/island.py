"""AAPI Club. A row of 27 people who learn a dance, bamboo poles, a canoe at night and a dragon boat in the snow."""
from grape import island, on_talk, person
from vine import get, say

from drummer import Drummer
from poles import Poles
from row import Row
from waves import Waves


def race(year):
    return {1: Row, 2: Poles, 3: Waves}.get(year, Drummer)(year)


island(
    host="host",
    game=race,
    find="Talk to {host} up the stairs. She runs the AAPI Club.",
    hello={
        1: ["Hi, I'm {host} and this is the AAPI Club. That's short for Asian American and Pacific Islander.",
            "We're learning a Samoan dance for the Cultural Celebration in spring. About 650 people come to that.",
            "You don't have to know it. Do what the person next to you does, when it gets to you. Do you want to try?"],
        2: ["This is Tinikling, a dance from the Philippines. The club from Sumner did it at the celebration in spring.",
            "The poles go open, open, shut. Hop in, turn around, and get out in time. Do you want to dance with them?"],
        3: ["Do you remember the sea, the birds and the canoe? People crossed the Pacific like that, without a map.",
            "That star stands right over the island we're looking for. Can you ride the waves and get us there in time?"],
        4: ["It snowed all night and no bus is running, so we take the big boat to the celebration tonight.",
            "You have the drum and twenty people do everything you do. Can you get us there before the gate shuts?"],
    },
    after={
        1: ["Did you see that? You started the last one, and the whole bay did it after you.",
            "We meet on {days} at {start time} in {where}, and you can just come. Next year the club from Sumner visits us."],
        2: ["The faster the poles went, the louder everybody counted.",
            "The dance is named after that bird, the tikling. It never gets caught. Next year we go out on the sea."],
        3: ["Did a whale just throw us up to the stars, or did I dream that?",
            "In the morning birds come from land, so you know where it is. Next year you get the drum of the big boat."],
        4: ["In your first year you copied the person next to you. Tonight 670 people copied you.",
            "A real dragon boat is 40 feet long, so it won't fit into {where}. But you will, on {days} at {start time}."],
        "senior": ["It's good that you came before you graduate. We can always use one more in the row."],
    },
    again="Do you want to do it again with us?",
    lost="That's fine, it isn't easy the first time. Talk to me when you want to try again.",
    tips={
        1: ["Look at the person on your left. When their arms go up, yours are next.",
            "When it comes from the right, look the other way."],
        2: ["Do what the brown bird does. It never gets caught.",
            "One turn and out is better than three turns and an ouch."],
        3: ["Let go right at the bottom of the wave and you'll fly off the next one.",
            "Let go when the whale's tail comes up under you."],
        4: ["Get down when the dragon puts its head into the water.",
            "Stay down until the bridge is behind you. The people in the back come up first."],
    },
    visitor="Only people in the AAPI Club can do this with us today. You can still look around.",
    board=["AAPI Club means Asian American and Pacific Islander Club.",
           "{days} from {time} in the morning, {where}, with {host}.",
           "Just come to a meeting. The school doesn't list a tryout.",
           "We did a Samoan dance at the district's Community Cultural Celebration, and about 650 people came.",
           "The Asia Pacific New Year Celebration is in the Tacoma Dome every winter, with more than 20 performances."],
    badges=["aapi-club-monday", "aapi-club-poles", "aapi-club-waves", "aapi-club-drummer"],
)

person("dancer", "girl-black-headscarf", at=(240, 364), facing="south", label="A sophomore", does="dances")
person("painter", "boy-green-hoodie", at=(210, 347), facing="west", label="A junior")
person("freshman", "boy-teal-shirt", at=(363, 306), facing="north", label="A freshman")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("dancer")
def dancer():
    # she practices the steps the whole day
    yield from says("dancer",
                    "I'm practicing the part where everybody claps over their heads. I'm always a little early.",
                    "Your feet go in, in, out. I say it out loud the whole time, and then it works.",
                    "In our dance your hands show things. This is a wave, and this is somebody paddling.",
                    "Tonight everybody stands up at the end. That's the part I practiced the most.")


@on_talk("painter")
def painter():
    # he paints the big rock, and everything else that needs paint
    yield from says("painter",
                    "Our school has two painted rocks like these in front of a brick wall. I'm doing the panther's eyes.",
                    "I'm painting stripes on the bamboo poles. The paint glows when it's dark.",
                    "I painted the paddles red and gold so you find them when one falls into the water.",
                    "The dragon's teeth need new paint again. It bit into a bridge.")


@on_talk("freshman")
def freshman():
    # he's new, and he helps with everything
    yield from says("freshman",
                    "It says {days} at {start time}. I thought that was at night, so I came twelve hours late.",
                    "I get to hold one of the poles today. You only have to count to three.",
                    "I get sick on boats so I wave from the beach. That's a job too.",
                    "I'm standing on the second bridge tonight. Please duck before you get to me.")
