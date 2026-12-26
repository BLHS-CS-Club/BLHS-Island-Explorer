"""Example 2: give the player a choice."""
from grape import on_talk
from vine import choose, say


@on_talk("host")
def talk():
    yield say("We're ordering food.", who="host")
    # choose shows the buttons and gives back which one got picked: 0 is the first, 1 is the second
    pick = yield choose(["Pizza", "Tacos"], prompt="What do you want?")
    if pick == 0:
        yield say("You and everybody else.", who="host")
    else:
        yield say("The taco place is closed on Wednesdays.", who="host")
