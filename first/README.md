# The lighthouse

Everybody in the club builds this island first, and after that you make your own ones for the game. You get the map, the pictures and the sounds, and you write the code. So it's up to you who's on the island, what they say and how the game goes.

## How you start

1. Type `first` in the terminal where the game is running, or `.\play first` when it isn't, and pick a nickname.
2. Two pages open in your browser. The one in front is the finished lighthouse, so play that first, in year 1 and in year 2. You pick the year at the bottom left.
3. The other page is your island, and nobody is on it yet. In VS Code you open the folder `first` on the left, then the one with your nickname in it, and then `island.py`. It's empty.
4. Type in the lines from number 1 and save the file with Ctrl and S. Now there's a sailor on your island, and you can go and talk to him.

It stays like that until the end. You write something, save it and look at it in the game. In the corner of the game it says how much of your island works, like `3 of 12 work`, and the terminal says what's next.

When you mistype something, the game and the terminal both say which line it is and what's wrong with it, so look there first. It takes a few meetings until all twelve work, and when you type `first` the next time, your island is the way you left it.

Every number on this page says what has to happen, which words you need for it and which example has them in it. Type the name of the example in the terminal, like `02-choice`, and the game plays it. Then open its file, change something in there and save it, so you see what a line does. Type `first` when you want to go back to your own island.

A few things are the same everywhere:

- On the island you write `yield` in front of a word like `say`, and your function waits there until that's over.
- In your game you write `self.` in front, like `self.every`, because `self` is your game. When you want one picture to do something, you write its name in front, like `ship.toward`.
- A line that starts with an @ goes right over a function and says when that function runs.

The check only looks at what happens in your game. So everybody on your island can have another name, and it doesn't matter how you write your code. But when most of it is the same as somebody else's, it doesn't count.

## The twelve things

### 1. The sailor talks

A sailor stands near the dock, and when you press E next to him, he talks to you.

You need `person`, `on_talk` and `say`. [examples/01-talk](../examples/01-talk/island.py) shows you how that goes.

```python
from grape import on_talk, person
from vine import say

person("ben", "sailor", at=(360, 412), label="Ben")


@on_talk("ben")
def ben():
    yield say("Hello.", who="ben")
```

Type these lines into `island.py` and save the file, and then he's there. The two numbers after `at` are how far right and how far down he stands, and `sailor` is what he looks like. After that you change what he says, because it only counts when the words are yours.

### 2. He remembers you

He asks you something with two buttons. When you talk to him again, he still knows which one you pressed and says something that fits it.

You need `choose`, `if` and `else`, `set_flag` and `get`. [examples/02-choice](../examples/02-choice/island.py) and [examples/03-remember](../examples/03-remember/island.py) show you how that goes.

A flag is a word that the game writes down for you. Take a different one for each button, and look for both of them at the top, before he asks you anything.

### 3. The bell rings

There's a bell on the small rock on the right. When you press E next to it, you hear it.

You need `on_talk` with the name of the spot, which is "bell", and `sound`. [examples/04-go-somewhere](../examples/04-go-somewhere/island.py) shows you how that goes.

It works like the sailor, but the bell is there already, so it doesn't need a `person`. At the end of this page there are some sounds that fit.

### 4. The keeper opens your game

The keeper stands in front of the lighthouse and asks you for help. After that a sign comes up with the name of your game and how to play it, and then the game starts.

You need `person` and `island` in island.py, and `class`, `Game`, `title` and `how` in lighthouse.py. [examples/skeleton](../examples/skeleton/island.py) and [examples/08-click](../examples/08-click/island.py) show you how that goes.

The spot in front of the lighthouse is called `host`, so write `at="host"` for her and leave the two numbers away. What she can look like is in [docs/VOCABULARY.md](../docs/VOCABULARY.md), under People. Your game is a `class` in `lighthouse.py`, and for now it only needs a `title` and a `how`. Then `island.py` imports it, the same way the skeleton gets its [kitchen](../examples/skeleton/kitchen.py). `island` goes at the very end, and `host=` is the name you gave her in `person`.

### 5. You hold the light

It's night on the water, and there's a light that goes where your mouse goes. You can also do it with the arrow keys, one of the two is enough.

You need `scene`, `darkness`, `start`, an `Actor` that `shines`, `update` and `self.mouse`. For the arrow keys it's `self.arrows` and `move`. [examples/16-flashlight](../examples/16-flashlight/island.py) and [examples/14-follow](../examples/14-follow/island.py) show you how that goes.

The water is `scene = "stage"`, and `darkness` goes right under that. An `Actor` is anything in your game that you can move. A light doesn't have a picture, so you write `None` there, and `shines` is how far it goes.

### 6. Ships come in

Ships come in from the left and from the right edge, again and again until the game is over, and they move by themselves.

You need a list with `append`, `every`, `for` and `random`. [examples/15-more-and-more](../examples/15-more-and-more/island.py) shows you how that goes.

Your game keeps all of its ships in a list, and `append` puts a new one in there. The left edge is at 0 and the right one at 640. The ship in the picture sails to the right, so the ones that come from the right need `flip=True`. You can't see a ship in the dark, so let every one of them shine a little, about 6. For now all of them can sail to the harbor.

### 7. The light brings them home

A ship in the light sails to the harbor. When it's there it goes away, and you get points for it.

You need `near`, `if`, `toward`, `good` and `remove`. [examples/16-flashlight](../examples/16-flashlight/island.py) and [examples/15-more-and-more](../examples/15-more-and-more/island.py) show you how that goes.

The harbor is at 320 and 262. `near` is true when two things are closer to each other than the number you give it, and a ship is in the light when it's closer than the light `shines`. The ships in the dark stand still until you get to number 8. `remove` on your list takes a ship out of the list, and `remove` on the ship takes it off the screen, so you need both.

### 8. The dark takes them to the rocks

A ship in the dark drifts to one of the rocks. When it gets there, you see and hear that something went wrong.

You need `else`, `toward` and `bad`. [examples/09-falling](../examples/09-falling/island.py) and [examples/15-more-and-more](../examples/15-more-and-more/island.py) show you how that goes.

There are no rocks on the water yet, so put a few there in `start`. A ship is either in the light or in the dark, so the `else` belongs to your `if` from number 7. Every ship picks its rock when it comes in and remembers it, the way a bug in example 15 remembers how fast it is. If it picks a new one in every `update`, it never gets there.

### 9. Fog comes in

After half a minute fog comes in, and from then on the light is smaller and doesn't reach as far.

You need `after`, `banner`, `shines` and an `Actor` with the picture `fog`. [examples/15-more-and-more](../examples/15-more-and-more/island.py) shows you how that goes.

One fog is 200 wide, so take a few of them. In the dark you only see it with `layer="screen"`, and `alpha=0.3` lets you see through it. The light gets smaller when you give its `shines` a smaller number. If you wrote a number of your own after `near`, that one has to get smaller too, or ships sail home from outside of the light.

### 10. The night ends

After a minute and a half the game is over, and you get up to three stars for your points. When you didn't get one, the keeper says something else than when it went well.

You need `clock` and `goals` in your game, and `after=` and `lost=` in `island`. [examples/skeleton](../examples/skeleton/island.py) shows you how that goes.

`after=` is what the keeper says when it went well, and it has nothing to do with the `after` from number 9. In the finished one a ship is 10 points, `good` counts double and triple when you go a while without a mistake, and a ship on the rocks takes 10 away. There you get the stars for 100, 200 and 350, so play yours a few times and pick numbers that fit.

### 11. The second year

From the second school year on there are pirates too. Their ships have black sails, and it's a mistake when one of them gets to the harbor. When it ends up on the rocks, that's fine.

You need `self.level`, `random` and `picture`. [examples/13-four-years](../examples/13-four-years/island.py) shows you how that goes.

`picture` is the name of the picture an `Actor` has, and for these it's `pirate`. You can ask for it in an `if`, and you can also change it. Tell people about the pirates before the game starts, because `hello=` and `how` can say something else every year. To play the second year, press the 2 at the bottom left.

### 12. Your own rule

There's one thing in your game that nobody else has, and you come up with it. Write it down in one sentence as `my_rule`, right under the title.

You need whatever your rule needs, and [docs/VOCABULARY.md](../docs/VOCABULARY.md) has all the words there are.

In the finished one that's the sea monster. When you don't have an idea yet, look at the pictures and the lines at the end of this page. Take something you like, and think about what it does when the light is on it and what it does in the dark. The check can't know what your rule does, so somebody from the club reads your sentence and tries it out.

## Where everything is

This is the island. A name works in `@on_talk("bell")` and in `at="shed"`. A place without a name needs two numbers, how far right it is and how far down, like `at=(360, 412)`.

![The island with the name and the numbers of every spot](../docs/lighthouse-island.png)

This is the water your game is on. You get it with `scene = "stage"`. It's 640 wide and 300 tall, and the harbor is at 320 and 262.

![The water with its numbers and the harbor](../docs/lighthouse-water.png)

These are the pictures, and the word under each one is its name in `Actor`. The twelve things only need the first five, so take the others for your own rule.

![Every picture of the lighthouse with its name](../docs/lighthouse-pictures.png)

The x and y of an `Actor` are where the middle of its bottom edge is. For a light without a picture they're the middle of the light. With `alpha=0.5` you can see through something. `layer="floor"` puts it under everything else and `layer="air"` over everything else, and with `layer="screen"` it's even over the dark.

The picture `light` is only for a night without `darkness`. It's 32 wide and 32 tall, and with `scale=4` it's four times as big. `z=-64` moves it down then, so its middle is where your mouse is.

Some sounds that fit are `bell`, `metal`, `wave`, `gull`, `splash` and `rope`, and they work with `yield sound` on the island and with `self.sound` in your game. Hover over a word in VS Code to read about everything it can do.

## What else you can put in

You don't need any of this for the twelve things. Every one of these works the way it's written here, so type one in, save the file and look at what it does. One or two more people on the island are enough, because with ten of them nobody finds the keeper.

These go into `island.py`. For the last two you add `thing` to what you import from `grape`, and `lead_to` to what you import from `vine`:

```python
# Somebody dances. "cheers", "jogs" and "chats" work too.
person("ana", "girl-curls", at="shed", does="dances")

# Somebody walks around the whole island.
person("kim", "boy-hoodie", walks="anywhere")

# Something stands on a spot.
thing("chest", at="wreck")

# Somebody walks ahead, and you follow him. This one goes into a function.
yield lead_to("ben", "bell")
```

These go into your game, for example at the end of `start`. `Ball` comes from `minigame`, the same as `Actor`:

```python
# Big words across the middle.
self.banner("Here they come!")

# The screen shakes.
self.shake()

# Everything is slow for a second.
self.slow(1)

# Confetti. "stars", "smoke", "drops" and "sparks" work too.
self.burst("confetti", (320, 100))

# Something swims over there and stops. In the dark it has to shine, or nobody sees it.
self.whale = Actor("whale", 100, 250, shines=50)
self.whale.go_to(400, 200)

# A ball flies over there, and it takes a second and a half.
self.ball = Ball("ball", 100, 262, shines=30)
self.ball.send(500, 262, 1.5)
```

[docs/VOCABULARY.md](../docs/VOCABULARY.md) has all of them.

## When you want more

If you know Python already, the twelve things won't take you long. These five are harder, and nobody has to do them:

- Ships in the light sail around the rocks and never over them.
- Every ship is its own thing that knows what to do, so you make a second class with `class Ship(Actor):` and your `update` gets a lot shorter.
- There's a second light that nobody holds. It always goes to the ship that is closest to the rocks.
- The light uses oil and gets smaller all the time. Now and then a barrel floats by, and when the light is on it, you get some oil back.
- Ships don't sail through each other. When two of them get too close, the one behind waits.

## When all twelve work

Type `hand in`. It plays your island in all four school years, and when nothing breaks, it opens a page on GitHub, which is where everybody in the club puts their code, and tells you what to press. The check runs there again, somebody from the club plays your lighthouse and tries your own rule, and everybody can play it from the link on that page.

After that you can make an island for the game. Pick a gray place on the ocean in MAPVIS and answer the questions about it, and when somebody from the club has said yes to your idea, type `new`.
