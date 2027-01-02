"""Latino Club. Kites in the morning, tops in the snow, a paper giant in the street and one long line on the last night."""
from grape import island, on_talk, person
from vine import get, say

from dance import Dance
from giant import Giant
from kites import Kites
from tops import Tops


def party(year):
    return {1: Kites, 2: Tops, 3: Giant, 4: Dance}[year](year)


# she's a junior who hangs everything up, and she never puts her stack of cut paper down
island(
    host="host",
    game=party,
    find="Talk to the girl with the cut paper.",
    hello={
        1: ["Hi, I'm in Latino Club. We meet in {where} from {time}, but only on certain mornings.",
            "Today we're flying kites. Everybody learned a different word for them at home, and we're up to nine.",
            "There's hardly any wind, so they keep coming down. Fly into one and it goes up again. Can you get all nine up?"],
        2: ["It's winter night. Kids from the elementary schools come to our school to play, and our club helps out.",
            "They brought wooden tops, and it's all of them against you. Can you push theirs out of the ring?"],
        3: ["It's the big spring celebration. Our district has one every year, with dancing and art from lots of cultures.",
            "You carry the paper giant. It tips over easily, and everybody wants a high five from it. Can you keep it up?"],
        4: ["It's the last night of the school year and everybody's out on the plaza, but it's really dark.",
            "Walk past people with your lantern and they get in line behind you. Can you get everybody into one line?"],
    },
    after={
        1: ["So which word is right? All of them. It's the same kite.",
            "We don't meet every week, so ask {host} for the dates. Next year you can help at winter night."],
        2: ["They'll talk about that all week.",
            "A lot of clubs help at winter night, so you meet the whole school. Next year somebody has to carry the giant."],
        3: ["My arms hurt, and I wasn't even in it.",
            "The celebration's real, and hundreds of people come. Next year is your last one, so we'll all stay out late."],
        4: ["I can't believe that was one line.",
            "Tell the new ninth graders about us. We meet in the morning, so practice after school is no problem."],
        "senior": ["I'm glad you still found us. Nobody has to try out, so just come by."],
    },
    again="Do you want to do that again with us?",
    lost="Nobody gets it the first time. Come back whenever you want to try it again.",
    tips={
        1: ["Press Space when you're close to a kite. And when you come from above, it goes up the highest."],
        2: ["Chase one to the edge with your circle, and let go when you're right next to it."],
        3: ["Run to the side it's leaning to. And at the harbor, wait until the paw's all the way up."],
        4: ["When the first one of another line bumps into you, they're all yours."],
    },
    visitor="You have to be in Latino Club for this one, but walk around as long as you want.",
    board=["Latino Club meets on certain mornings from {time} in {where}.",
           "It's not every week, so ask {host} for the dates.",
           "In December 2025 the club helped at the winter night for little kids."],
    badges=["latino-club-paper", "latino-club-winter", "latino-club-lamps", "latino-club-line"],
)

person("sophomore", "boy-sweater", at=(339, 281), facing="north-east", label="A sophomore")
person("freshman", "girl-braids", at=(312, 224), facing="north-west", label="A freshman")
person("junior", "boy-green-hoodie", at=(189, 236), label="A junior", walks="anywhere")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("sophomore")
def sophomore():
    # he's at the table with all the paper
    yield from says("sophomore",
                    "My mom says barrilete and my best friend says volantín. We both mean a kite.",
                    "See that big flower in the floor? That's the ring for the tops.",
                    "The giant's only paper and glue, so please don't hug it.",
                    "I'm lighting the lanterns. Every third person gets one.")


@on_talk("freshman")
def freshman():
    # she looks up at the tree, because there's still a kite in it
    yield from says("freshman",
                    "{host} knows which mornings we meet. I just ask her.",
                    "The little kids gave all their tops names. Mine's called Potato.",
                    "When the giant falls over, two of us run in and push it up again.",
                    "I thought there was a tryout. There isn't.")


@on_talk("junior")
def junior():
    # he's all over the plaza and never stands still
    yield from says("junior",
                    "A small kite goes up first, and that one pulls up the big one.",
                    "Robotics is right next to us tonight. One of their robots keeps coming over.",
                    "Hundreds of people come to the celebration, so stay close to the giant.",
                    "I've been looking for the end of the line for ten minutes.")
