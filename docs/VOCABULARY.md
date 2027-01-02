# Commands

These are the 36 commands for your island. All of them need `yield` in front.

`anchor`, `at` and `to` are the name of a spot on your map. The CS Club room has `host`, `the_desk`,
`trophies` and `the_lab`. On your own map you name them in MAPVIS.

Hover over a command in VS Code to see how it works.

## an island with a game on it

`island()` sets up everything around your game: the arrow to the host, the start sign, the stars
and all four school years. You write the game and what the host says, and this is all of it:

```python
"""Example 8: your first game. It goes in a class, and a name with self. in front works in all of its functions."""
import random

from grape import island
from minigame import Actor, Game


class CatchTheBug(Game):
    title = "Catch the bug"
    how = "Click the bug as many times as you can."
    controls = [("mouse", "click the bug")]
    scene = "clubhouse"
    clock = 20
    goals = (100, 300, 500)

    def start(self):
        # this runs once and puts the bug 210 from the left and 160 from the top
        self.bug = Actor("bug", 210, 160, clicks=True)

    def click(self, x, y, thing):
        # this runs every time the player clicks, and thing is what they clicked on
        if thing == self.bug:
            self.good(self.bug, 10)
            # randint picks a random number between the two
            self.bug.x = random.randint(50, 370)
            self.bug.y = random.randint(90, 230)
        else:
            self.bad(self.bug, "Missed!")


island(host="host", game=CatchTheBug, hello=["There's a bug in our code. Can you catch it?"])
```

There are ten small games in `examples/`, and each one shows you something new:

- `08-click`: your first game. It goes in a class, and a name with self. in front works in all of its functions.
- `09-falling`: make things move. update runs 60 times a second, so a small change in there looks like moving.
- `10-jump`: press a key at the right moment. press runs every time the player presses one.
- `11-order`: remember an order. for goes through a list and does the same thing with everything in it.
- `12-carry`: pick things up and carry them. spot is like @on_talk, but for the things in your game.
- `13-four-years`: all four school years. self.level is 1 the first year somebody plays it, and then 2, 3 and 4.
- `14-follow`: follow the mouse. self.mouse is where it is, and toward goes one step of the way there.
- `15-more-and-more`: more and more of the same thing. every runs a function again and again, and a list remembers all of them.
- `16-flashlight`: a game in the dark. darkness makes the whole place dark, and shines turns an Actor into a light.
- `17-moves`: people and things that do something. play does what a line in paint.txt says, and joint is the spot a part turns around.

`examples/skeleton` is a bigger one with something else to say and a new rule in every school year.

`games/` has nine whole games you can copy, and [Making a minigame](MINIGAMES.md) is about those.

## the words for a game

This is what you write at the top of your class, like in the example above:

| how you write it | what it does |
|---|---|
| `title` | Its name on the start sign |
| `how` | One sentence about how you play it |
| `controls` | Which keys do what, like [("arrows", "run"), ("space", "jump"), ("mouse", "he runs to it, click to jump")] |
| `arrows_by` | "mouse" when he goes where the mouse is, or "click" when he goes where somebody clicks. Then an arrow on a KeyPlate says so to whoever plays with the mouse. {"up": "[mouse] Far [up]"} says it in your own words |
| `scene` | The place it's in: "market", "arena", "clubhouse", "deck", "world", or a painting of your own in the art folder, by the name of its file. It's evening in "market-2", "market-3" and "market-4", in "arena-2", "arena-3" and "arena-4", and in "deck-dusk" and "deck-night". "stage" is the place you describe under GAME in paint.txt, and it's a gray room until it's painted |
| `darkness` | How dark the place is. 0 is day and 1 is black, and darkness = 0.9 is a night where people only see what has a light on it. A light is any Actor that shines |
| `sounds_like` | What you hear around your game when it isn't out on the island: "gym", "stadium", "hall", "kids", "pool" or "fair", where people get louder by themselves when it goes well, or a place like "class", "field", "garden", "room" or "sea" |

`clock`, `lives` and `goals` go there too. When one of these should be different in another school year,
write it like `clock = {1: 40, 3: 30}`, and then it's 30 from the third year on.

These functions go in your class, and the game runs them by itself when it's time for them:

| how you write it | what it does |
|---|---|
| `start(self)` | Runs once, before anything else |
| `play(self)` | The story of the game, with yields in it (see run) |
| `update(self, dt)` | Runs 60 times a second. dt is how many seconds went by |
| `press(self, key)` | A key went down: "space", "left", "right", "up", "down", or a letter |
| `click(self, x, y, thing)` | A click or a tap. thing is what he clicked if it has clicks=True, or None |
| `time_up(self)` | The clock ran out. Left alone, the game finishes |

These are the things your game can do. They need `self.` in front:

| how you write it | what it does |
|---|---|
| `self.player(x, y, picture='thor', speed=150, **settings)` | Puts the player in. The arrow keys and clicks on the ground walk him about. |
| `self.spot(actor, action, reach=46, stand=(0, 16), space=True, room=None)` | Makes an actor something the player can use. |
| `self.no_spot(actor)` | The player can't use this one any more. |
| `self.held(key)` | True while a key is down. |
| `self.after(seconds, action, *values)` | Runs a function once, this many seconds from now. It can have yields in it. |
| `self.every(seconds, action, *values)` | Runs a function over and over, this many seconds apart. It can have yields in it. |
| `self.run(script)` | Starts a function that has yields in it, and carries on beside everything else. |
| `self.cancel(script)` | Stops something that run, after or every started. |
| `self.clicked()` | Waits until he clicks on something with clicks=True, and gives it back. |
| `self.until(test, seconds=None)` | For yield: waits until test() is true, or this many seconds have gone by. |
| `self.good(at=None, points=10, text=None)` | Something went right: points, a streak, and a shine where it happened. |
| `self.bad(at=None, text=None, minus=0)` | Something went wrong: the streak is over, and minus is how many points it costs. Nobody ever has less than 0. |
| `self.times()` | How many times over points count right now. |
| `self.call(text=None, sub=None, seconds=None, over=None)` | The line at the top saying what to do now. With seconds it goes away by itself, and with no text it goes away now. |
| `self.banner(text, sub=None, seconds=2)` | Big words across the middle. Put yield in front to wait for them. |
| `self.point(actor=None)` | Hangs an arrow over an actor to show what to do next. With nothing, takes it away. |
| `self.goal(done, of=None)` | Shows how many of how many are done. |
| `self.float(text, at, tone='plain')` | Small words that drift up and fade, over an actor or at an (x, y). tone is "plain", "good" or "bad". |
| `self.burst(kind, at, count=8)` | Bits flying out of an actor or an (x, y): "stars", "dust", "confetti", "smoke", "hearts", "drops" or "sparks". |
| `self.earn(n)` | Gives him star 1, 2 or 3, when goals says what each one is for. |
| `self.out_of_reach(*stars)` | Says that star 1, 2 or 3 can't be had any more this round, so nobody runs after it. |
| `self.best(name, value, low=False)` | Keeps his best at something, even for the next time he comes back. True if this one beat it. |
| `self.shake(much=4, seconds=0.25)` | Shakes the screen. |
| `self.freeze(seconds=0.08)` | Stops everything for a moment, so a big hit feels big. |
| `self.cheer(who=None, seconds=1.2)` | Everybody jumps and cheers, some a little later than others. who is one of them or a list, and left alone it's everybody but him. |
| `self.slow(seconds=1, on=None, speed=0.3)` | Slow motion for the big moment. With on, the view moves in on that actor. |
| `self.follow(who=None, ahead=60)` | The view goes along with somebody from now on, and looks a little ahead of them. follow() ends it. |
| `self.aim(thing, x, y, high=40, z=0, part=1)` | Dots that show the way toss(x, y, high=high) would take. Call it in every step, and they go away when you stop. |
| `self.power(who, seconds=0.8)` | Waits until he holds Space or the mouse button and lets go, and says how full the bar over who was, from 0 to 1. |
| `self.show_key(key, who=None)` | Shows a key next to somebody until he has pressed it, so he knows what to do without reading anything. |
| `self.harder(easy, hard)` | A number that goes from easy to hard while the clock runs down. |
| `self.fade(back, to, seconds=1)` | Makes one of the backs come in or go away. to is 1 to see it and 0 to not see it. |
| `self.sound(name, at=None)` | Plays a recording of something real, like "net", "crate" or "door_open". at is where it happens, so you hear it on that side. |
| `self.note(note, seconds=0.5, instrument='trumpet', loud=1, wait=0)` | Plays one note, like "C4" or "Bb3", on an island where you play the music yourself. wait is how many seconds from now. |
| `self.drum(name, loud=1, wait=0)` | Hits a drum once: "snare", "bass-drum", "cymbal" and so on. It needs an island where you play the music or dance to it. |
| `self.voice(instrument)` | An instrument that goes on sounding until you say so, on an island where you play the music yourself. Set its note, and its loud to 1. "aah" and "ooh" are people who sing. |
| `self.music(parts, speed=120, loud=1, again=False)` | Plays a song you wrote, on an island where you play the music yourself. Every other game has a real song under it already. Put yield in front to wait until it's over. |
| `self.finish(title=None, *lines, **more)` | Ends the game and shows how it went. |

And these are the ones it can look up, or change:

| how you write it | what it does |
|---|---|
| `self.level` | 1 the first year somebody plays it, 2 the next |
| `self.name` | The name the player picked, like "Photo by " + self.name |
| `self.score` | The points so far |
| `self.clock` | Seconds left, or None for no clock |
| `self.lives` | Hearts left, or None for no hearts. The game is over when there are none left |
| `self.goals` | The points for one, two and three stars, or three things to do, one for each star. Then earn(1) gives him the first. None is a game without stars |
| `self.first_star` | What the first star costs after one, two and three lost rounds, like (24, 20, 18). Without it that's 80 percent of the points, and then 60. When goals are things to do, it's the easier thing to do instead, like ("Pull 5 flags", "Pull 4 flags"), and the start sign and the card say it |
| `self.sides` | The names of the two teams, his first, for a game against somebody |
| `self.colors` | The color of each team at the top, his first, like ("#5b9be0", "#d9594a") |
| `self.theirs` | The other team's points |
| `self.me` | The actor he moves. None takes the controls away from him |
| `self.bounds` | How far a player can walk, as (left, top, right, bottom). In a place that comes with the game it's the floor |
| `self.walls` | What he can't walk through, each (x, y, wide, tall) |
| `self.windows` | Holes in the wall, each (x, y, wide, tall), like a screen or a window. An actor with layer="behind" is only seen through them |
| `self.painted` | What the painting of your own place has in it and where, each (name, x, y, wide, tall), like ("counter", 60, 200, 520, 30). The gray room shows it until there's a painting |
| `self.darkness` | How dark it is right now. Change it whenever you like, for a sunrise or a flash |
| `self.camera` | How far the view has moved to the right, for a game longer than the screen |
| `self.backs` | Pictures that repeat behind a game like that, each (picture, y, how much). How much is 1 for the ground, and less for what's further away. Every other one is turned over so they fit together, unless True comes after that |
| `self.time` | Seconds since the game began |
| `self.dt` | How long one step is, a sixtieth of a second |
| `self.arrows` | (across, down) from the arrow keys, each from -1 to 1 |
| `self.mouse` | (x, y) of the pointer, or None when it isn't on the game, so ask if self.mouse: first |
| `self.mouse_down` | True while he holds the mouse button down |
| `self.mouse_moved` | True in the steps in which he moves it, so you know if he uses the mouse or the keys |
| `self.stars` | How many stars the finished game got, 0 to 3 |
| `self.records` | His best at everything best() was told about, by name |
| `self.lost_rounds` | How many rounds he already lost here this year, so the next one can be easier on him |
| `self.instruments` | The instruments and drums it plays, like "trumpet tuba snare", so they are ready when it starts. Only for islands where you play the music yourself |

The last ones don't need anything in front, but they have to be behind the import in your first
lines, like `from minigame import Actor, Game, distance`:

| how you write it | what it does |
|---|---|
| `people(names)` | Brings in people from the school, who turn and walk by themselves. |
| `chance(odds)` | True that often. chance(0.25) is true about one time in four. |
| `shuffled(things)` | The same list in a random order. |
| `pick(things, n)` | n different things out of a list. |
| `clamp(value, low, high)` | The number, kept between low and high. |
| `distance(a, b)` | How far apart two actors are. |
| `crowd(kind='stand', rows=None, colors='panthers', x=320, y=None, wide=None, **settings)` | Puts people there who watch, each of them a little different, and gives them back as one actor. |

`crowd` is a whole stand full of people, and every one of them looks different. This one is three
rows in neon colors. x and y are the middle of the first row, where its feet are:

```python
self.fans = crowd("stand", rows=3, colors="neon", x=320, y=130, wide=600)
self.cheer(self.fans, 2)
self.fans.wave()
```

`"stand"` is people standing in rows, `"far"` is tiny ones for a big stadium, and `"hall"` is big ones
from behind along the bottom of the screen, like at a concert. They can wear `"panthers"`, `"teal"`,
`"black"`, `"white"`, `"neon"`, `"pink"`, `"purple"`, `"red"` or `"mixed"`, or colors of your own like
`"#ff8a1c #d8f53c"`. They jump by themselves when `self.good()` goes off.

Games can also have moving things in the background and a few more settings, and those are at the top
of `class Game` in `minigame.py`.

## the words for a picture in a game

An `Actor` is one picture in your game. You give it a name, and that name goes in front of these. When
it's called `self.bug`, you write `self.bug.toward(210, 160, 2)`:

| how you write it | what it does |
|---|---|
| `remove()` | Takes it off the screen for good, and everything that's fixed to it. Nobody waits for it any more. |
| `near(other, reach=40)` | True when the two are closer than reach. |
| `move(dx, dy)` | Moves it that far. Something solid slides along the walls. |
| `drive(dx, dy)` | Speeds up that way and faces it, like something on wheels. Call it every step, with (0, 0) to brake. |
| `drive_to(x, y)` | Drives toward a place and slows down for it. Call it every step. True once it's there. |
| `bounce(other, reach)` | Knocks two things apart when they drive into each other. Gives back how hard they hit, or 0. |
| `toward(x, y, step)` | One step of the way to a place. True once it's there. |
| `steer(speed=None, area=None)` | Goes where the arrow keys say, or after the mouse, whichever he used last. Call it in every step. |
| `glide(x, y, seconds)` | Slides it to a place in this many seconds. Put yield in front to wait for it. |
| `go_to(x, y)` | Walks it to a place, round the walls if it's solid. Put yield in front to wait for it. |
| `toss(x, y, seconds=0.35, high=40, z=0)` | Throws it to a place, high into the air on the way. Put yield in front to wait for it. |
| `jump(high=70, seconds=0.7, early=0.15)` | Jumps, unless it's in the air already. It can keep running up there, and z is how high it is right now. |
| `fly_into(other, seconds=0.35, high=40)` | Flies into another thing, which swells up for a moment, and then it's gone. Put yield in front to wait for it. |
| `race(x, seconds, other=None)` | Runs there in about that many seconds. With somebody to race it's always close. Put yield in front to wait for it. |
| `waits(seconds=12)` | Somebody who can't wait forever: a bar over them runs down in that many seconds. Put yield in front to wait for it. |
| `turn(angle, seconds=0.5)` | Turns it round its joint until it's at this angle. Put yield in front to wait for it. |
| `grow(scale, seconds=0.5)` | Makes it bigger or smaller, and 1 is the size it was drawn. Put yield in front to wait for it. |
| `stop()` | Ends whatever it's in the middle of, like a trip, a move or a turn. |
| `play(move, seconds=None, again=False, stay=False, at=None, do=None)` | Does one of the things that MOVES in paint.txt says about it. Put yield in front to wait until it's over. |
| `attach(thing, x=0, y=0, behind=False)` | Fixes a thing to this one, so it goes where this one goes, and turns, grows and flips with it. |
| `lift(thing)` | Puts a thing on its head, on top of whatever is there already. If it was a spot, it isn't one up there. |
| `drop(thing=None)` | Lets go of one thing, or of everything on its head, and gives back what it let go of. |
| `hop(high=16, seconds=0.3)` | A little jump. |
| `pop(size=1.25)` | Swells up for a moment. |
| `wiggle()` | Shakes side to side, for a no. |
| `flash(color='#ffffff')` | Lights up for a moment. |
| `thump(much=3)` | Something heavy just came down: dust on both sides, a small shake and the sound of it. |
| `sound(name)` | Plays a sound right where it is, so you hear it on that side: self.ball.sound("kick"). |
| `say(text, seconds=2, picture=None, count=1, big=False)` | A speech bubble over it. seconds=None leaves it up until hush(). big=True is for words he has to read. |
| `hush()` | Takes its speech bubble down. |

These are what it looks like. You can write them in the brackets when you make it, like
`Actor("bug", 210, 160, scale=2)`, or change them later, like `self.bug.scale = 2`:

| how you write it | what it does |
|---|---|
| `z` | How high off the ground it is |
| `scale` | 1 is the size it was drawn |
| `angle` | Degrees, turning clockwise |
| `flip` | True faces it the other way |
| `alpha` | 1 is solid and 0 can't be seen |
| `tint` | A color to dye it, like "#ff8080" |
| `layer` | "floor" is under everybody, "air" over everybody. "behind" is only seen through the game's windows. "screen" stays put when the view moves. Left alone, whoever is further down the screen is in front |
| `face` | "south", "east" and so on, for somebody who should look one way |
| `lit` | True draws a bright line round it |
| `hops` | True makes it hop along when it moves, for something with no walk drawn |
| `rolls` | True turns it as far as it moves, for a ball or a barrel |
| `bar` | A number from 0 to 1 draws a small bar over it |
| `clicks` | True shows it can be clicked. The game's click(x, y, thing) hears about it |
| `shines` | How far its light goes, in a game with darkness. What's in the light can be seen |
| `solid` | True means walls stop it. The player is solid |
| `speed` | How far it goes in a second |
| `slide` | How many seconds it takes to get up to speed when it drives |
| `stride` | How far two of its steps take it, for somebody running with long ones |
| `still` | True keeps him standing when he gets moved, for somebody in a boat or on a truck that drives |
| `holds` | What somebody waves about: "flag-blue", "pom-red", "hand-blue", "balloon-gold" and so on. They wave it harder when something goes well |
| `joint` | The spot it turns around: "left", "right", "top", "bottom" or "middle", or (4, 12) for the spot 4 to the right and 12 down from the top left corner of its picture. x and y are where that spot is |
| `swings` | How many degrees it swings to each side, all the time, like a lamp on a rope |
| `hovers` | How many pixels it floats up and down, all the time, like a balloon |
| `carrying` | The list of what it lifted, from the bottom to the top |
| `playing` | The move it's in the middle of, like "throw", or None |

It also remembers what you write down on it yourself. After `self.bug.fast = 2` you can look at
`self.bug.fast` whenever you need it, and every other bug can have a number of its own.

These go on the screen like an `Actor` does, and everything from up there works for them too. They have
to be behind the import as well, and when you hover over one you see what else it can do:

| how you write it | what it does |
|---|---|
| `Words(text, x=0, y=0, size=1, color='#ffffff', **settings)` | Words on the screen. Change .text to change what they say. |
| `Button(text, x=0, y=0, key=None, **settings)` | A sign he can click. The game's click(x, y, thing) hears about it. |
| `Key(key, x=0, y=0, **settings)` | A key of the keyboard, to show which one to press: "left", "space" or a letter. |
| `KeyPlate(key=None, word='', who=None, x=0, y=0, now=True, side=None, **settings)` | A key he can read from the last row, and in a word or two what it does, like "^ Jump". |
| `Board(rows, x=320, y=150, title=None, lit=None, **settings)` | A sheet of paper with rows on it, for who came first or what's on the menu. |
| `Box(x, y, wide, tall, color, **settings)` | A flat block of one color, for a board, a bar or a square on a map. |
| `Line(points, color='#ffffff', wide=3, **settings)` | A line through a list of points, for something he draws, a route or a graph. |
| `Code(text, x=0, y=0, **settings)` | Python on the screen, in colors. x and y are its top left corner. |
| `Ball(picture, x=0, y=0, z=0, **settings)` | A ball that flies, turns and bounces by itself. |

## pictures, people and places

A game can use all of these by name, like `Actor("apple")`, `Actor("cook")` or `scene = "market"`:

![every picture with its name](pictures.png)

When you want a picture of your own, type `draw rocket` in the terminal where the game is running. A
page opens where you can draw it, and it's saved as `rocket.png` in a folder called `art` in your
island's folder. A png from another program works too when you put it in there. In your game it's
`Actor("rocket")`, and a big one works as a scene.

People and things can also do something, like throw a ball or open up. Write what it looks like under
`MOVES` in `paint.txt`, one line for each, and then it's one word in your game. Until somebody has
painted it, she hops and has the word over her head, so you can already play it:

```
MOVES
girl-braids, dribble: runs to the right and bounces a ball on the ground, again and again
girl-braids, shoot: jumps and throws the ball up with both hands
```

```python
self.girl.play("dribble", again=True)             # goes on until she does something else
self.girl.play("shoot")                           # once, and then she stands there again
self.girl.play("shoot", at=7, do=self.let_go)     # let_go runs when the seventh picture comes
yield self.girl.play("shoot")                     # and this one waits until it's over
```

`person()` puts one of these people on a spot you made in MAPVIS, and then they can talk like the
host does:

```python
from grape import on_talk, person
from vine import say

person("ana", "boy-hoodie", at="the_corner", label="A sophomore")


@on_talk("ana")
def ana():
    yield say("I'm in Spanish II this year.", who="ana")
```

`does` is for somebody who does something all day where they stand. It's `"cheers"`, `"dances"`,
`"jogs"` or `"chats"`, and that last one is with whoever is next to them. One or two people next to
the host are enough on most islands, because with ten of them nobody finds the host any more.

Somebody with `walks` in their brackets walks around all day. `"anywhere"` lets them go from one
thing on your island to the next, and the name of a line you drew in MAPVIS keeps them on that line.
They go around the player and around each other, and if they have an `@on_talk` they stop when the
player comes close. With `pace="run"` they run along their line:

```python
person("girl-curls", walks="anywhere")
person("boy-letterman", walks="the_round")
person("boy-gray-jersey", walks="the_track", pace="run")
```

`thing()` puts something on a spot, out of the pictures above or out of your own `art` folder. As
long as there's no picture yet, it's a gray box with its name on it. `hidden=True` keeps it out of
sight until your code shows it, and a ball with `rolls=True` rolls off when the player runs into it:

```python
from grape import on_talk, person, thing
from vine import say, show

person("girl-braids", at="the_stand", does="cheers")
thing("chest", at="by_the_tree", hidden=True)
thing("ball", at="the_field", rolls=True)


@on_talk("girl-braids")
def fan():
    yield say("Somebody left a chest over there!", who="girl-braids")
    yield show("chest")
```

## a line with a date in it

`until()` has two lines in it, one for up to a day and one for after it, so nobody says something that's
over. It goes in the brackets of another word, and it's the only one that doesn't need a `yield`:

```python
yield say(until("2027-04-18", "The play is this Friday.", "Ask me about the next play."), who="host")
```

[island.json](ISLAND-JSON.md#dates) can have dates too.

## talking

| command | how to write it | what it does |
|---|---|---|
| `say` | `say(text, who=None, portrait=None)` | Shows one line in the talk box and waits for the player to click. |
| `choose` | `choose(options, prompt=None, who=None)` | Shows buttons for the player to pick from, and gives back which one they picked. |
| `greet` | `greet(who, text, flag=None)` | Has somebody say one short sentence in a bubble over their head when the player walks past, without stopping them. |

## showing the player where to go

| command | how to write it | what it does |
|---|---|---|
| `guide_to` | `guide_to(anchor)` | Puts an arrow and a trail on the map pointing to a spot, and your next line runs straight away without waiting for the player to get there. |
| `highlight` | `highlight(anchor, on=True)` | Lights up one thing on the map where it stands, with no arrow and no trail. |
| `walk_to` | `walk_to(anchor, off=None)` | Takes over the controls and walks the player to a spot, and your next line runs once they get there. |
| `look_at` | `look_at(anchor, ms=None)` | Moves the camera over to a spot for a short time, then lets it go back to following the player. |

## how the player stands

| command | how to write it | what it does |
|---|---|---|
| `pose` | `pose(name=None, facing=None)` | Makes the player sit, lie down or stand, or turns them to face a direction, without walking. |

## moving other people

| command | how to write it | what it does |
|---|---|---|
| `actor_move` | `actor_move(actor, to, off=None, facing=None, pace=None)` | Walks another character over to a spot, and your next line runs once they get there. |
| `lead_to` | `lead_to(actor, to, off=None, pace=None)` | Has a character walk ahead to a spot while the player follows them, like a guided tour. |
| `place` | `place(actor, at, off=None, facing=None)` | Puts a character at a spot straight away with no walking, to set up a scene before it starts. |
| `actor_face` | `actor_face(actor, facing)` | Turns a character, or the player, to face something without moving them. |
| `actor_look` | `actor_look(actor, look)` | Swaps the picture a character is showing for another picture drawn for it in MAPVIS. |
| `actor_release` | `actor_release(actor=None)` | Lets a character you have been moving go back to doing its own thing. |

## paths and the camera

| command | how to write it | what it does |
|---|---|---|
| `route` | `route(path, who=None, backwards=False)` | Walks the player or a character along a path drawn in MAPVIS, and your next line runs at the end. |
| `framing` | `framing(shot, ms=None)` | Moves the camera to a shot somebody set up in MAPVIS, and your next line runs once it gets there. |
| `view` | `view(shot, ms=None)` | Moves the camera to one of three ready-made shots, and your next line runs once it gets there. |

## waiting and sound

| command | how to write it | what it does |
|---|---|---|
| `wait` | `wait(ms)` | Pauses your island for a while before the next line runs. |
| `wait_for` | `wait_for(anchor, ms=None)` | Waits until the player walks into a spot, and gives back True if they did. |
| `sound` | `sound(name, gain=None)` | Plays one sound effect once, and your next line runs straight away. |
| `game` | `game(op, **args)` | Runs one piece of an island game: the bars, the title, a countdown, the clock, the score. |

## what's on the screen

| command | how to write it | what it does |
|---|---|---|
| `movie` | `movie(on=True)` | Puts black bars on the screen and takes the controls away, for a part the player only watches. |
| `objective` | `objective(text=None)` | Sets the one line at the bottom of the screen that tells the player what to do next. |
| `island_tasks` | `island_tasks(tasks)` | Sets your island's to-do list, which the player opens by clicking the line at the bottom of the screen. |
| `task_done` | `task_done(id)` | Ticks one task off your island's to-do list. |
| `open` | `open(ui, wait=False)` | Opens one of the game's panels, like the planner, on top of the map. |

## questions with a score

| command | how to write it | what it does |
|---|---|---|
| `play` | `play(beat, title=None, items=None)` | Runs a scored activity, like a quiz question, and gives back the player's score. |

## making things appear

| command | how to write it | what it does |
|---|---|---|
| `show` | `show(anchor, visible=True)` | Makes a thing or a person on your island appear or disappear. |
| `fx` | `fx(name, anchor=None)` | Plays a short visual effect, and your next line runs when it has finished. |

## going somewhere else

| command | how to write it | what it does |
|---|---|---|
| `enter` | `enter(map, at=None)` | Takes the player to another map, the same way walking through a door does. |
| `sail_to` | `sail_to(map)` | Sails the player to another island, and the game does the whole trip for them. |
| `end_run` | `end_run()` | Ends the game and goes back to the title screen. |

## what the game remembers

| command | how to write it | what it does |
|---|---|---|
| `get` | `get(path)` | Gives back one fact about the player's game so far, like which school year they are in. |
| `set_flag` | `set_flag(flag)` | Writes down a flag, which is a note about the player that your island can read back later. |
| `award` | `award(programme=None, grade=None, tags=None, fact=None, sticker=None, badge=None, stars=None, percent=None, missed=None, move_on=False)` | Puts your island's grade on the player's transcript, and shows a card telling them. |
| `log` | `log(event, data=None)` | Writes one line to the game's records for the people who run it, and the player sees nothing. |

## commands with a list of choices

- `view(shot)`: `island`, `walk`, `close`
- `actor_move(pace=) and lead_to(pace=)`: `stroll`, `walk`, `run`
- `open(ui)`: `planner`, `handbook`, `cords`, `chart`, `wardrobe`, `settings`, `wall`, `yearbook`
- `get(path)`: `year`, `gpa`, `cords`, `flags`, `islands`, `handle`, `graduated`, `cord_board`, `trophies`, `phase`, `picks`, `advisory`, `planned`, `rank`, `records`, `news`
