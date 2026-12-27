# Making a minigame

Find a small game that plays like your idea, copy it, and change it until it's yours.

| | | |
| --- | --- | --- |
| ![](screenshots/games/run-and-jump.png) | ![](screenshots/games/aim-and-throw.png) | ![](screenshots/games/win-a-race.png) |
| `run-and-jump`: jump over things | `aim-and-throw`: hold a key, let go to throw | `win-a-race`: race somebody |
| ![](screenshots/games/serve-people.png) | ![](screenshots/games/play-a-beat.png) | ![](screenshots/games/find-it.png) |
| `serve-people`: help people before they leave | `play-a-beat`: press a key on the beat | `find-it`: look for something hidden |
| ![](screenshots/games/carry-and-drive.png) | ![](screenshots/games/right-order.png) | ![](screenshots/games/deep-net.png) |
| `carry-and-drive`: pick things up and deliver them | `right-order`: remember the order | `deep-net`: lower a net and pull it up |

## Steps

1. Write your idea in one sentence that says what the player does. "Marine Biology" isn't a game yet, "catch as many animals as you can with a net" is.
2. Type the name of a small game in the terminal to play it.
3. Copy its code into your `game.py`, without the last line that starts with `island(`.
4. The top of the file has three things to change, from easy to hard. Start with the easy one, then keep changing things.
5. Leave everything as gray boxes for now. `Actor("net", 320, 100)` makes a box called net.
6. Let two people play it and don't help them. Fix the spots where they get stuck.
7. When it's fun, get it painted in MAPVIS or type `draw net` to draw it yourself.

## Where the code goes

| Function | When it runs |
| --- | --- |
| `start` | Once, when the game starts |
| `update` | 60 times a second. Movement goes here |
| `press` and `click` | When the player presses a key or clicks |
| `play` | For things that happen in order. `yield 15` waits 15 seconds |

The screen is 640 wide and 300 tall.

## Useful commands

| What you want | Code |
| --- | --- |
| Give points | `self.good(who, 10)` |
| Take points away | `self.bad(who, "Missed", minus=10)` |
| Play a sound | `self.sound("crate")` |
| Move something with the arrow keys or the mouse | `self.lamp.steer(400)` in `update` |
| Throw something | `ball = Ball("ball", 100, 260)`, then `ball.send(500, 260, 1.5)` |
| Show where it will land | `self.aim(ball, x, y)` |
| Charge up while a key is held | `power = yield self.power(self.thor)` |
| Race somebody | `captain.race(x, 30, self.thor)` |
| Have a customer leave after 12 seconds | `served = yield who.waits(12)` |
| Draw a line with the mouse | `self.pen = Line([])`, then `if self.mouse_down: self.pen.add(*self.mouse)` in `update` |
| Add a crowd | `crowd("stand", rows=3)` |
| Make everybody cheer | `self.cheer()` |
| Do a move | `self.thor.play("throw")` |
| Shake the screen | `box.thump()` |
| Slow motion | `self.slow(1.5, self.thor)` |
| Make it harder over time | `self.harder(40, 80)` goes from 40 to 80 |

[The full list](VOCABULARY.md) has everything else.

## Sounds

`tools/words.json` has the name of every sound. To get background noise, write `sounds_like = "gym"` under `title`.

If you need a sound that isn't there, record it on your phone and give it to an officer.

## Tips

- One key is enough for most games.
- Add something new every 20 to 30 seconds, like a seagull that steals your fish.
- Make it funny when the player messes up, so they want to try again.
- Mashing one key shouldn't win. `hand in` tests this, and the fix is usually to take away points for a miss.

## Example: Deep Net

This game was made in five steps. Type the name of a step to play it. The code is in [games/steps](../games/steps).

### `net-1`: the net moves

The net goes down while you hold Space and comes back up when you let go.

```python
    def update(self, dt):
        if self.held("space"):
            self.net.y = min(self.net.y + 240 * dt, BOTTOM)
        else:
            self.net.y = max(self.net.y - 240 * dt, TOP)
```

### `net-2`: something to catch

18 boxes swim by. The net picks up the ones it touches.

```python
        for animal in list(self.animals):
            animal.x += animal.speed * dt
            if abs(animal.x - 320) > 400:
                animal.x = 640 - animal.x        # it swam away, and it comes back on the other side
            elif animal.near(self.net, 32):
                self.animals.remove(animal)
                self.net.lift(animal)            # it's in the net now, on top of the others
```

### `net-3`: points

There's a clock now, and you get points when the net is back at the boat. Four animals at once are worth a lot more than one at a time.

```python
    def comes_up(self, animals):
        self.good(self.net, 5 * len(animals) * len(animals))         # so two at once are worth four times as much
```

### `net-4`: a way to mess up

An empty net costs 20 points, so mashing Space doesn't work anymore. There's also a seal that eats what's in your net.

```python
        if animals:
            self.good(self.net, 5 * len(animals) * len(animals))     # so two at once are worth four times as much
        else:
            self.bad(self.net, "Empty", minus=20)
```

### `deep-net`: the finished game

The boat rocks, a full net is slower, water splashes, and a big swarm comes in the last ten seconds.

```python
    def update(self, dt):
        step = (240 - 15 * len(self.net.carrying)) * dt    # the more is in it, the slower it is
        self.boat.angle = 3 * math.sin(2 * self.time)
        ...

    def comes_up(self, animals):
        self.burst("drops", (320, 96), 5 * len(animals))
        ...
```
