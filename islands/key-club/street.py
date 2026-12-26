"""What more than one Halloween needs: the four neighborhoods, the friends in their costumes, the cans and the truck's numbers."""
from minigame import people

STOPS = ("Sky Island", "Brookside", "Falling Water", "Tehaleh")
FRIENDS = people("girl-braids boy-green-hoodie girl-goggles boy-red-hair girl-curls boy-knit-hat girl-rain-jacket boy-teal-shirt")
CANS = ("#ff9c8c", "#ffe28c", "#a6dd8c", "#a9c8f5")        # tomatoes, corn, beans and tuna
SEAT, WHEELS = 127, (29, 161)                           # where the driver sits in the truck and where its wheels are, from its back end on


def under_the_line(at):
    """Where a small word can start, so it never flies up into the line on top. The browser lets it rise 26."""
    x, y = at if isinstance(at, tuple) else (at.x, at.y - at.z - 62)
    return x, max(y, 84)
