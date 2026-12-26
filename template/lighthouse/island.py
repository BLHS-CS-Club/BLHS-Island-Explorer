"""The Lighthouse. Something bit the sailor's ship, and the keeper can't tell the ships from the rocks anymore."""
from grape import island, on_talk, person
from vine import choose, get, say, set_flag, sound

from lighthouse import Lighthouse

person("sailor", "sailor", at=(360, 412), label="The sailor")
person("keeper", "grandmother", at=(292, 255), label="The keeper")


@on_talk("sailor")
def sailor():
    flags = yield get("flags")
    if "can fix it" in flags:
        yield say("You're still going to help me with the ship, right?", who="sailor")
        return
    if "can't fix it" in flags:
        yield say("Do you know anybody who can fix a ship?", who="sailor")
        return
    yield say("Something bit my ship.", who="sailor")
    pick = yield choose(["Yeah", "Not really"], prompt="Do you know how to fix one?")
    if pick == 0:
        yield set_flag("can fix it")
        yield say("Good, because I don't.", who="sailor")
    else:
        yield set_flag("can't fix it")
        yield say("Yeah, me neither.", who="sailor")


@on_talk("bell")
def bell():
    yield sound("metal")


island(
    host="keeper",
    game=Lighthouse,
    find="Talk to the keeper.",
    hello={
        1: ["Is that a ship or a rock?"],
        2: ["The ones with the black sails still have my ladder."],
    },
    after={
        1: ["Did you see an eye out there too?"],
        2: ["So it has a mother."],
    },
    tips=["Get the ones by the rocks first.",
          "Two of them fit in the light at once."],
    lost="I could hear that all the way up here.",
    again="There's still ships out there.",
    visitor="Did you leave the door open?",
    board=["Fog tonight. Small boats stay in the harbor."],
)
