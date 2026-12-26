"""Example 4: send the player somewhere."""
from grape import on_talk
from vine import guide_to, objective, say, sound


@on_talk("host")
def president():
    yield say("You have to see our trophies.", who="host")
    # objective is the line at the bottom of the screen and guide_to draws the arrow
    yield objective("Find the trophies.")
    yield guide_to("trophies")


@on_talk("trophies")
def found_them():
    # they made it, so take the arrow and the line back down
    yield guide_to(None)
    yield objective(None)
    yield sound("trophy")
    yield say("You found the trophies.")
