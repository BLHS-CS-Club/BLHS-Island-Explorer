# the people standing around the harbor. When Thor walks past they say one short sentence, a different one every
# school year. When he asks them they tell him their tip first, and most tips are a fact that goes in the Guide.
# What they know about his islands isn't in here, it's in every island's own island.json under "people_say".
from collections import namedtuple

Person = namedtuple("Person", "tip fact years")

# who he passes between the ship and the Maw, so they're the ones who talk about what he did
ON_THE_WAY = ["fisherman", "fish_seller_3", "fish_seller_2", "guard_2", "guard_3"]

PEOPLE = {
    # at the end of the pier, and nothing ever bites
    "fisherman": Person(None, None, (
        "Nothing yet.",
        "I had one this morning. It was huge.",
        "They're not biting today either.",
        "I caught one yesterday and nobody saw it.")),

    # busy all day, and it's loud
    "fish_seller_3": Person("Do you have first or second lunch?", "f-lunch", (
        "Everybody's lost today.",
        "I sold out before the parade was even over.",
        "Are you in the race or are you just watching?",
        "I still have two left from this morning if you want them.")),
    "fish_seller_2": Person("Sail right into the bottles you see out there.", None, (
        "The ice for my fish melted all over the place again.",
        "Homecoming's my best day all year.",
        "You're here early today.",
        "I'm always out by noon.")),
    # the two at the door
    "guard_2": Person("Phones stay in your bag during class.", "f-phones", (
        "Put your phone away before you go in.",
        "I was supposed to have the day off.",
        "Is this your jacket?",
        "I've been standing here since you were a freshman.")),
    "guard_3": Person("You can wear a hat until a teacher says something.", "f-hats", (
        "It's right through here.",
        "Nobody told me there'd be a parade.",
        "They already started in there.",
        "Last year, huh?")),

    # out at the lighthouse, where nobody walks
    "guard": Person("There's a sea serpent southeast of here.", None, (
        "Nobody ever walks out here.",
        "I saw the whole parade from out here.",
        "You can see the race pretty well from here.",
        "I like it out here.")),
    "fish_seller": Person("Cash only. There's an ATM inside the school.", "f-becu", (
        "First day? The line's shorter over here.",
        "The game's free tonight if you have an ASB card.",
        "Didn't you buy from me last year?",
        "Is your whole family coming to graduation?")),
    # she asks how you are, and she waits for the answer
    "fruit_seller": Person("Go to Panther Crue if you don't know anybody yet.", "f-panther-crue", (
        "Did you find anybody you know yet?",
        "Can you smell the donuts from Food Truck Alley?",
        "Are you getting any sleep?",
        "Do you know what you're doing after this year?")),
    # always working on the same net
    "net_mender": Person("They race for gold sails just east of here.", None, (
        "Are you here for the ships?",
        "They moved my chair for the parade.",
        "Who do you think is going to win?",
        "Good wind today.")),
    # her son is in the same year as he is
    "neighbor": Person("My son can't decide between French and sign language.", "f-languages", (
        "My son started today too.",
        "My son was somewhere in that parade.",
        "My son wants to drive now.",
        "My son graduates this year too.")),
    "dock_worker": Person("I was at the Skills Center half the day my senior year.", "f-skills-center", (
        "Watch your feet.",
        "All of this is for the game tonight.",
        "Has anybody seen my gloves?",
        "Do you need a job this summer?")),
}
