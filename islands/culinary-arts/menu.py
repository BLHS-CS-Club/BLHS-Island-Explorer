"""What people order each year, what stands on the worktop for it, and what they say."""

# seconds is how long it cooks, and good is how long it's good after that. What he makes by hand takes that many
# presses instead of seconds. plates is how many it makes, and says is what people say when they have it
PLAIN = dict(good=999, by_hand=False, plates=1, says=None)
DISHES = {
    "ceviche": dict(seconds=2, by_hand=True, says="I've never had ceviche."),
    "grilled_cheese": dict(seconds=5, good=8), "tomato_soup": dict(seconds=6, plates=3),
    "pancake": dict(seconds=5, good=6, plates=3), "fried_egg": dict(seconds=4, good=6, plates=2), "toast": dict(seconds=4),
    "sablefish": dict(seconds=5, good=6, plates=2), "ribs": dict(seconds=8, good=8, plates=3),
    "cheesecake": dict(seconds=4, by_hand=True, plates=3),
    "rice_fish": dict(seconds=4, plates=2, says="I waited so long for this."),
    "lasagna": dict(seconds=7, plates=3), "pot_roast": dict(seconds=6, plates=3),
}
# what stands on the worktop in the beginning: where, what it looks like, and what he makes with it
WORKTOP = {
    1: ["132 cutting_board ceviche", "257 frying_pan grilled_cheese", "382 frying_pan grilled_cheese"],
    2: ["132 griddle pancake", "257 frying_pan fried_egg", "382 frying_pan fried_egg"],
    3: ["170 frying_pan sablefish", "320 roasting_pot ribs", "470 mixing_bowl cheesecake"],
    4: ["70 frying_pan rice_fish", "195 baking_dish lasagna", "320 soup_pot tomato_soup", "445 roasting_pot pot_roast", "570 frying_pan rice_fish"],
}
THANKS = ["Thanks.", "I didn't eat breakfast.", "Wait, you made this?", "Are there any forks?", "Can I get one for my friend too?",
          "Okay, this is so good."]
