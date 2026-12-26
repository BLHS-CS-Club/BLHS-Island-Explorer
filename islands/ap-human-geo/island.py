"""AP Human Geography. Old students send Mr. Frederick postcards, and you find out where each one is from."""
from grape import island

from postcards import Postcards

island(
    host="host",
    game=Postcards,
    find="Talk to {host}.",
    hello=["Hi, I'm {host}, and I teach AP Human Geography. It's about where people live and why.",
           "I get postcards from old students, but they never say where they are. Can you help me find them?"],
    after=["Thank you, now I can write back to all of them.",
           "You can take this class in 9th grade. It also gives you the half credit of civics you need to graduate."],
    again="I got more postcards. Do you want to find those too?",
    lost="There are still postcards on my desk. Talk to me when you want to try again.",
    tips=["If you don't know a place, wait a little, and the penguin tells you which part of the world it's in.",
          "A pin on the right continent already gives you 50 points."],
    visitor="Only people who have this class this year can open the postcards. You can still look around.",
    board=["AP Human Geography: 9th grade and up. 1 credit, and it covers the half credit of civics you need to graduate.",
           "AP test in May. If you do well you can get college credit.",
           "Reading at home: population, moving, culture, government, farming, industry and cities.",
           "Pass five AP classes and you graduate with AP Honors."],
    badges=["aphg-districts"],
)
