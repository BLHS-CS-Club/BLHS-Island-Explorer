"""Your island. What people say is in here, and the game is in game.py."""
from grape import island

from game import MyGame

island(
    host="host",
    game=MyGame,
    # this is at the bottom of the screen when somebody gets to your island
    find="Talk to the person in the room.",
    # what your host says before the game
    hello=["Can you help me for a minute? You see a thing at the top, and you click the same one down there."],
    # what your host says when it went well
    after=["Okay, that was pretty good. You can go again if you want."],
)
