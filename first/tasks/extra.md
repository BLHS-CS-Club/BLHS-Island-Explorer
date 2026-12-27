# Extra

More things you can add if you're done with the tasks.

On the island:

- Ring the bell when the player presses E next to it. Use `@on_talk("bell")` and `sound`.
- Have Ben remember what you answered. Look at [03-remember](../../examples/03-remember/island.py).
- Have the keeper say something different if you win or lose. Use `after` and `lost` in `island`, like [skeleton](../../examples/skeleton/island.py) does.
- Add more people. `person("ana", "girl-curls", at="shed", does="dances")` dances at the shed, and `person("kim", "boy-hoodie", walks="anywhere")` walks around.

In the game:

- Make year 2 harder than year 1. Look at [13-four-years](../../examples/13-four-years/island.py), and press 2 in the corner of the game to play it.
- Have ships steer around the rocks.
- Don't let ships sail through each other.
- Write a `Ship` class that moves itself, so `update` gets shorter.

Here are all the spots on the island. Use the name, like `at="shed"`, or the numbers, like `at=(360, 412)`.

![The island with its spots](../../docs/lighthouse-island.png)
