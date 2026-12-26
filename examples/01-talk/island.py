"""Example 1: make somebody talk. Change the words in the quotes, save the file, and talk to them again."""
from grape import on_talk
from vine import say


@on_talk("host")
def talk():
    # every say is one line in the box, and the player clicks to get the next one
    yield say("Is this your first meeting?", who="host")
    yield say("Don't take the computer by the window.", who="host")
