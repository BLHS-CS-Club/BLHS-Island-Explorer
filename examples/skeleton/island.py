"""A whole island, so you can see where everything goes. The game is in kitchen.py."""
from grape import island, person

from kitchen import Kitchen

# the two numbers are how far right and how far down the cook stands on the map
person("cook", "cook", at=(288, 134), label="The cook")

island(
    host="cook",
    game=Kitchen,
    find="Talk to the cook.",
    # what the cook says before the game, with its own lines for every school year
    hello={
        1: ["I only have two hands and there's a whole line out there."],
        2: ["You only get to see the recipe for a second this time."],
        3: ["Who cleaned up in here? I can't find anything."],
        4: ["It all has to go in from left to right now."],
    },
    # and what the cook says when it went well
    after={
        1: ["Did you save some for yourself?"],
        2: ["Are you coming to the cooking competition with us?"],
        3: ["I would've needed way longer for that."],
        4: ["You can do this without me now."],
    },
    lost="They're all still waiting out there.",
    # what the cook says instead of hello when somebody got no star and comes back
    tips=["A burger is bread, meat and a tomato. A taco is meat, an onion and a chili."],
    again="One more table just came in.",
    visitor="Are you in the Culinary Club?",
    badges=["cook-first", "cook-no-recipe", "cook-messy", "cook-chef"],
)
