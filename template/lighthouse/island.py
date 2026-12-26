"""The Lighthouse. Something took a bite out of the sailor's ship, and the keeper needs somebody who holds the light."""
from grape import island, on_talk, person
from vine import choose, get, say, set_flag, sound

from lighthouse import Lighthouse

person("sailor", "sailor", at=(360, 412), label="The sailor")
person("keeper", "grandmother", at=(292, 255), label="The keeper")


@on_talk("sailor")
def sailor():
    flags = yield get("flags")
    if "can fix it" in flags:
        yield say("You said you can help me fix my ship tomorrow, right?", who="sailor")
        return
    if "can't fix it" in flags:
        yield say("Do you know anybody who can fix a ship?", who="sailor")
        return
    yield say("That's my ship on the beach over there. Something in the water took a bite out of it.", who="sailor")
    pick = yield choose(["Yeah", "Not really"], prompt="Do you know how to fix a ship?")
    if pick == 0:
        yield set_flag("can fix it")
        yield say("Then please come back tomorrow and help me. I have wood and nails.", who="sailor")
    else:
        yield set_flag("can't fix it")
        yield say("Me neither. I'll wait here until somebody comes who does.", who="sailor")


@on_talk("bell")
def bell():
    yield sound("metal")


island(
    host="keeper",
    game=Lighthouse,
    find="Talk to the keeper.",
    hello={
        1: ["Hi, I'm the keeper of this lighthouse. There are a lot of ships out there tonight, and I'm all alone.",
            "Can you hold the light for me? A ship in the light finds the harbor, and in the dark it drifts onto the rocks."],
        2: ["The pirates are back tonight, and they want to get into our harbor. Their ships have black sails.",
            "Can you hold the light again? Bring in all the other ships, and leave the pirates in the dark."],
    },
    after={
        1: ["Thank you. Did you see that sea monster too? I've told everybody about it, and nobody believes me."],
        2: ["So the sea monster has a mother, and she's even bigger. I'm not going swimming here anymore."],
    },
    tips=["Go to the ships that are closest to the rocks first.",
          "Two ships fit into the light at the same time."],
    lost="A lot of ships ended up on the rocks. Go to the ones that are close to the rocks first, and try it again.",
    again="There are more ships out there. Do you want to hold the light again?",
    visitor="Only people from the club can hold the light tonight. You can still look around.",
    board=["There's fog tonight, so small boats stay in the harbor."],
)
