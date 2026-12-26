# BLHS Island Explorer

A game that shows Bonney Lake High School freshmen what the school has to offer: the clubs, the sports, the electives, the cords you can earn. You play as Thor, the school's panther, sail between islands, and every island is one real thing at the school. It runs in a browser on a school Chromebook with nothing to install.

This is where the islands live, one folder each. CS Club members write them in Python. You own a folder, nobody else edits it, and you never touch the engine. What you write runs inside the real game next to everyone else's islands.

## Press run

1. Press Clone Git Repository on the first page of VS Code, paste `https://github.com/BLHS-CS-Club/BLHS-Island-Explorer`, pick a place for the folder, and open it when VS Code asks.
2. Open `template/starter/island.py`.
3. Press the triangle at the top right.

A browser tab opens with the game, and you're standing next to the club president. Change what he says, save the file, and the game starts over with your words in it. If your code has a mistake, it shows on top of the game and in the terminal, with the line it's on.

On a computer without Git you can [download the folder](https://github.com/BLHS-CS-Club/First-Island/releases/download/download/cs-club-islands.zip) and unzip it instead. That one brings its own Python, so there's nothing to install.

## Your first island

Everybody in the club builds the lighthouse before they make an island for the game, and that one has a folder of its own called [First-Island](https://github.com/BLHS-CS-Club/First-Island). The map, the pictures and the sounds are done, and you write all of the code: who's on the island, what they say, and the game where you bring the ships home at night. When somebody who runs the club has played yours, you go on here.

## An island for the game

An island for the game starts in [MAPVIS](https://mapvis-csc.vercel.app). Pick a gray place on the ocean there, answer the five questions about it and press Ask for a yes. Somebody who runs the club reads your idea and answers it.

When it has a yes, type `new` in the terminal. The first time, a page in MAPVIS asks if this is your computer, and one click is enough. Then you get a folder for your island in `islands`, right next to the finished ones, and the game opens it right away with a small game in it. What you put on the Scene in MAPVIS is on the screen of that game, under the same names, and everything is a gray box with its name on it until somebody has painted it. If your idea doesn't have a yes yet, `new` says what comes next.

Who stands where and what lies around is on the page Floor and people of your map in MAPVIS. For everybody and everything you put there it writes the line of python, so you only have to copy it into `island.py`.

Everybody sees on the ocean who builds which island, so nobody makes the same one twice. If you want to build something that has no place there, ask Ash first if it fits in the game.

The terminal where the game is running listens to you, so you can type these in there and press enter:

| type this | and it |
| --- | --- |
| `draw boat` | opens a page where you draw a picture called boat, and it's on your island when you press save |
| `new` | makes the folder for your island when your idea has a yes in MAPVIS. If you wrote something in the starter, that comes along |
| `check` | looks for mistakes, and nothing goes to GitHub |
| `hand in` | looks for mistakes and puts your island on GitHub |
| `get the newest` | gets everything the others made, and your own island stays the way it is |
| `connect` | tells MAPVIS that this is your computer, so the game shows your maps. A page asks you by itself the first time, so you only need this when you said no |
| `spanish`, or any other island | plays that one |
| `stop` | ends it |

When the game isn't running, put `.\play` in front, like `.\play hand in`. On a Mac it's `python3 play.py hand in`.

The quickest way to a good island is somebody to talk to and a small game, and [down here](#from-an-idea-to-a-game) is how you get from your idea to one. The folder `examples` has ten small games too, 08 to 17, and each one shows you something new. Open one, press run and play it, and then write your own with that file next to it. [docs/VOCABULARY.md](docs/VOCABULARY.md) has every word you can use, and every picture, person and place you can put in a game.

![The title of the game, with Thor on the pier next to his ship](docs/screenshots/title.png)

## What's in the folder of an island

You only write these:

- `island.py` says who stands where, what they say and what starts the game. That's 40 to 90 lines in most islands.
- `game.py` is the game. An island with a game for every school year has a few of them, and they're named after what happens in them.
- `island.json` has the name, the host and the short texts.

The painted pictures are in `art`. Nobody writes the rest, so VS Code hides it. `map` comes out of MAPVIS, `pictures` has small copies for the Map and the cards, and `paint.txt` is the list of what gets painted, which `check` and `hand in` get out of MAPVIS for you.

## From an idea to a game

You have an idea and you've never made a game before. This is how you get there.

1. Say your idea in one sentence, with what the player does in it. "An island about Marine Biology" isn't a game yet. "You let a net down into the sea and pull it up with as many animals in it as you can" is one.
2. Look at the small games down here and find the one that moves the most like yours. Type its name in the terminal and play it. Then open its `island.py` in the folder `games` and read it from top to bottom, it's about 90 lines. If a line looks strange, `examples/12-carry` and `examples/15-more-and-more` do a lot of the same in easier words.
3. Get your own folder with `new`. What people say is in `island.py` there, and the game is in `game.py`. Copy everything from the small game over what's in your `game.py`, except its last line with `island(...)`, and write `MyGame` where the name of its class is. If it has a `paint.txt` or a folder `art`, copy those too.
4. At the top of your copy are three things to change, from easy to hard. Do the easy one, save it and look at what happened. Then change one thing after the other until it's your game.
5. Everything that isn't painted yet is a box with its name on it. Draw a box called net on the Scene of your island in MAPVIS, and `self.net = Actor("net", 320, 100)` in `start` puts it on the screen. The screen is 640 wide and 300 tall, and a name with two words gets a `_`, like `trash_can`. The place can be gray too, that's `scene = "stage"`. `bounds = (0, 190, 640, 290)` are the left, the top, the right and the bottom end of where Thor can walk in it. Don't draw anything yet, because you'd have to do it again when the game changes.
6. Let two people play it, and don't help them. Where they get stuck is what you change next.
7. When they want to play it again, draw it. `draw net` opens a page for that, or you write down what it looks like and it gets painted.

| | | |
| --- | --- | --- |
| ![Thor jumps over a barrel on the pier](docs/screenshots/games/run-and-jump.png) | ![Thor holds a fish, and dots show how far it's going to fly](docs/screenshots/games/aim-and-throw.png) | ![Thor and the track captain race down a street](docs/screenshots/games/win-a-race.png) |
| `run-and-jump`: you jump over whatever comes, and the whole way is written down in letters | `aim-and-throw`: you hold a key, and when you let go something flies | `win-a-race`: you race somebody who's always about as fast as you |
| ![People at a counter say what they lost](docs/screenshots/games/serve-people.png) | ![Ducks hop toward a crate](docs/screenshots/games/play-a-beat.png) | ![Thor looks under boxes with a tower of cats on his head](docs/screenshots/games/find-it.png) |
| `serve-people`: people come and want something, and they don't wait forever | `play-a-beat`: you hit a key right on the beat | `find-it`: something is hidden, and you get hints |
| ![Thor slides over the ice with pizza on his head](docs/screenshots/games/carry-and-drive.png) | ![A sandwich that's taller than the people at the counter](docs/screenshots/games/right-order.png) | ![Gray boxes with names on them, and one of them is a net](docs/screenshots/games/deep-net.png) |
| `carry-and-drive`: you pick things up, slide around with them and bring them to somebody | `right-order`: you remember what comes after what | `deep-net`: you let something down and pull it up, and it's all gray boxes |

### Where a line goes

| in this function | goes |
| --- | --- |
| `start` | everything that has to be there from the first moment, like `self.net = Actor("net", 320, 100)`. It runs once |
| `update` | what moves all the time. It runs 60 times a second, and it can't wait for anything |
| `press` and `click` | what happens when he presses a key or clicks |
| `play` | what happens later, one thing after the other. `yield 15` waits 15 seconds, and `yield self.until(lambda: self.score > 50)` waits until he has more than 50 points. Without the word `lambda` it would only look once |

### What makes them feel alive

Most of it is one word. When somebody runs, stops or lands, there's dust, and you don't have to write anything for that.

| if you want | write |
| --- | --- |
| points, a sound and stars where it happened | `self.good(who, 10)`, and from the third in a row on they count double |
| something that goes wrong and costs points | `self.bad(who, "Missed", minus=10)` |
| everybody jumping and cheering | `self.cheer()`, for something big |
| three rows of people who watch | `crowd("stand", rows=3)` |
| somebody who throws, dances or falls over | `self.thor.play("throw")`, and what that looks like is a line under Moves on the page Paint in MAPVIS |
| a screen that shakes when something heavy lands | `box.thump()` |
| dots that show where something is going to land | `self.aim(ball, x, y)` |
| a ball that flies somewhere and bounces by itself | `ball = Ball("ball", 100, 260)` and then `ball.send(500, 260, 1.5)` |
| something he moves with the arrow keys or the mouse | `self.lamp.steer(400)` in `update` |
| a line you draw with the mouse | `self.pen = Line([])`, and `if self.mouse_down: self.pen.add(*self.mouse)` in `update` |
| a bar that fills up while you hold a key | `power = yield self.power(self.thor)` |
| somebody who gives up after 12 seconds | `served = yield who.waits(12)` |
| somebody to race against | `captain.race(x, 30, self.thor)` |
| slow motion for the last moment | `self.slow(1.5, self.thor)` |
| something that gets harder until the clock is at 0 | `self.harder(40, 80)` is 40 at the beginning and 80 at the end |

The others are in [docs/VOCABULARY.md](docs/VOCABULARY.md).

### What it sounds like

There's a song under every game already. What you add is what you'd hear if you stood there: a net when the ball goes in, a door, a crate that lands. So nothing in a game is an instrument or a beep, unless it's about making music.

| if you want | write |
| --- | --- |
| a sound when something happens | `self.sound("crate")` |
| a sound from the side where it happens | `self.ball.sound("kick")`, or `self.sound("kick", at=(80, 200))` |
| a gym around your game | `sounds_like = "gym"` at the top of your class, next to `title` |
| people who like what they see | `self.cheer()` |

`tools/words.json` has all the names, the sounds behind `"sound"` and the places behind `"air"`. In a gym, a stadium, a hall or a pool, at a fair and around kids you hear people. They get louder by themselves when it goes well and in the last ten seconds.

If nothing fits, record the real thing with your phone. Hold it close, do it five times with a second of quiet in between, and don't talk. Then send the file to whoever runs the club and say what it should be called. They cut it with `scripts/sound/make.py` in the game's own repo, and after `get the newest` you can write `self.sound("stapler")` like any other one.

### What we learned from the first islands

- Get the game right while it's still gray. We changed how hard football is six times, and that costs nothing as long as nobody has painted anything.
- Every 20 to 30 seconds something new has to happen, like a gull that comes and takes your fish. And when somebody makes a mistake, let them see something funny, so they want to try again.
- One key is enough for most games, and the first try should always work. What you have to do has to fit in one line, because nobody reads more than that.

### The deep net, from the first line to the last

You can take Marine Biology at our school, and this is how the sentence with the net turned into a game. The small game that moves the most like it is `aim-and-throw`, because there you hold Space and let go too. We started with nothing here, so you see where every line comes from, and you start with your copy of a small game. You can play every step, and the code is in `games/steps`.

**Step 1, 24 lines.** Type `net-1`. It's one box that does the one thing the game is about. The net goes down while you hold Space, and it comes back up when you let go. Change 240 until it feels right to you.

```python
    def update(self, dt):
        if self.held("space"):
            self.net.y = min(self.net.y + 240 * dt, BOTTOM)
        else:
            self.net.y = max(self.net.y - 240 * dt, TOP)
```

**Step 2, 45 lines.** In `net-2` there's something to do with it. 18 boxes swim by, and the ones the net touches go wherever the net goes.

```python
        for animal in list(self.animals):
            animal.x += animal.speed * dt
            if abs(animal.x - 320) > 400:
                animal.x = 640 - animal.x        # it swam away, and it comes back on the other side
            elif animal.near(self.net, 32):
                self.animals.remove(animal)
                self.net.lift(animal)            # it's in the net now, on top of the others
```

**Step 3, 61 lines.** In `net-3` you can win. There's a clock, and what's in the net counts when it's back at the boat. One animal is worth 5 points and four at once are worth 80, so now you have to decide how long you wait.

```python
    def comes_up(self, animals):
        self.good(self.net, 5 * len(animals) * len(animals))         # so two at once are worth four times as much
```

**Step 4, 81 lines.** In `net-4` something can go wrong. When you type `hand in`, somebody who only presses Space plays your game first, and in step 3 he sometimes gets a star without looking at the screen. If that happens to you, make a wrong try cost something, or put your first star above the most he ever got. Here an empty net costs 20 points, and after that he never got a star again. There's also a seal now that eats everything in the net, because the same thing for 45 seconds gets boring.

```python
        if animals:
            self.good(self.net, 5 * len(animals) * len(animals))     # so two at once are worth four times as much
        else:
            self.bad(self.net, "Empty", minus=20)
```

**Step 5, 100 lines.** That's `deep-net`, and the new lines are only there to make it feel good. The boat rocks, a full net is slower, water splashes, the screen shakes when the seal eats your animals, and in the last ten seconds a big swarm comes.

```python
    def update(self, dt):
        step = (240 - 15 * len(self.net.carrying)) * dt    # the more is in it, the slower it is
        self.boat.angle = 3 * math.sin(2 * self.time)
        ...

    def comes_up(self, animals):
        self.burst("drops", (320, 96), 5 * len(animals))
        ...
```

Now two people play it, and after that somebody can paint a net.

## What's in an island's folder

| in the folder | what it's for |
| --- | --- |
| `island.json` | what your island is called and what it's about |
| `island.py` | where the game starts, with everybody who's there and what they say |
| more `.py` files | the rest of your code. `from kitchen import Kitchen` gets your game out of `kitchen.py` |
| `art` | a folder with your own pictures for your game, as `.png` files. `draw boat` in the terminal opens a page where you can draw one called boat |
| `paint.txt` | the names of your pictures and what they look like. That comes out of MAPVIS, so you never write in it |
| `map` and `pictures` | the painted island. Ash puts these in when it's done |

`examples/skeleton` is a whole island, so you can look up how each part goes. In `island.json` only `name` and `about` have to be there while you build. `new` also writes a question everywhere a sentence goes that only you can write, like when it meets or what people at school say. The game leaves a question out until your own sentence is there. Before your island goes into the game it needs all of them, and `check` and `hand in` tell you which ones are missing. You add the others when you need them:

| in `island.json` | what you write there |
| --- | --- |
| `name` | what your island is called, 30 letters at the most |
| `about` | one sentence about what people do on it, 100 letters at the most |
| `later_years` | a sentence like that for the second, the third and the fourth school year. It's also on the report card the year before, so leave out "this year" |
| `map` | the name of your map in MAPVIS. `new` writes one for you, and until you've made that map your island is in the CS Club room |
| `spot` | where it is on the ocean. `new` writes this for you, and `places.json` has every place there is |
| `kind` | `"club"`, `"sport"` or `"class"`, if the game gets it wrong |
| `classes` | which classes it's about, if it's a class, like `["spanish-1", "spanish-2"]` |
| `every_year` | `true` for a class you can take again every year, like Band |
| `run_by` | the teacher who runs it, so `"{who}"`. When `this-year.json` doesn't have anybody for your island, ask Ash before you write somebody's name in here |
| `owner` | who made the island. Everybody can read this on GitHub, so a nickname is fine |
| `source` | where you found out how it works at our school |
| `facts` | what it is, when it meets and how you join, and where you found that out. [A date](#a-line-with-a-date-in-it) needs its last day, and [a name, a room and a time](#names-rooms-and-times) are words in { } |
| `badges` | what the badge you get in each year is called |
| `people_say` | what people at the school say to you afterwards, 90 letters at the most. `great` is a list with one sentence for each school year when it went great, `good` is the same for when it went okay, and `rough` is one sentence for when it went wrong |
| `extras` | which sounds it has, where its dock is and more things like that. Ash writes these when it's painted |
| `saved_as` | only for islands that are older than this list |

## All four school years

People can come back to your island every year, so each year needs something new. The host says something else, and the game gets one more rule. `examples/13-four-years` shows you how, and so does `examples/skeleton`. To try a year, press its number in the corner of the game.

A club or a sport has all four years, and a class only has as many as people can take it. Calculus has two, so it needs two rounds and not four. MAPVIS says how many it is when you pick your place, and `check` tells you when you made more years than anybody will see. For a class people take again every year, like Band, write `"every_year": true`.

## A line with a date in it

"The play is this Friday" is wrong on Saturday, and nobody goes through all the islands to take it out. So write the last day in front of it, with the year first, and then what they say from the next day on:

```python
yield say(until("2027-04-18", "The play is this Friday.", "Ask me about the next play."), who="host")
```

`until` is behind `from vine import`, like `say`. In a list you can leave out the second line, and then the first one is just gone after that day. Another line in the list has to be true all the time:

```python
board=["We meet on Tuesdays in room 212.", until("2027-04-18", "Come see the play from April 16 to 18, 2027.")]
```

In `island.json` it's an `"until"` next to the text, and a fact can be a list too:

```json
"when": [
  {"text": "Tuesdays in room 212.", "source": "the club's page"},
  {"text": "The play is from April 16 to 18, 2027.", "source": "the school's website", "until": "2027-04-18"}
]
```

When you forget it, play.py shows you which line it is and what to write. Something that's over is fine the way it is, like "It opened in 2005."

## Names, rooms and times

Who runs a club, its room and when it meets can all be different next school year. They're in `this-year.json`, and in your island you write a word in { } where one of them goes:

```python
yield say("We meet {days} in {where}.", who="host")
```

On Band's island that says "We meet Tuesdays in room 506." It works in every text, in `island.json` too, and these are the words:

| the word | what it is on Band's island |
| --- | --- |
| `{host}` | Mr. Cain, so whoever you talk to there |
| `{who}` | Brandon Cain, with the whole name. When more people run a club, it's all of them |
| `{days}`, `{time}`, `{where}` | Tuesdays, 2:30 to 3:30, room 506 |
| `{when}` | Tuesdays, 2:30 to 3:30. For a team it's "starts in March" |
| `{a day}`, `{start time}` | a Tuesday, 2:30 |
| `{days of choir-club}` | Mondays and Tuesdays. The other words can have a club behind them too, and `places.json` has what each one is called |
| `{principal}`, `{athletic director}` | Principal Clarke, Aaron Radford |
| `{office}`, `{asb price}` | 253 891 5700, $45 |

When you type a name or a room that's in `this-year.json`, play.py shows you the line and how to write it. In a text with an f in front of it, a word needs two of them, like `{{host}}`. If your club isn't in there, write everything out.

When the school year is over, a sentence with a room or a time in it isn't said any more until somebody has asked if it's still right.

## What your island looks like

Write it on the page Paint of your island in MAPVIS, in your own words: the island from above, the place your game is in, the things in it, and who you talk to. `examples/skeleton/paint.txt` shows you how somebody wrote a whole one. A painting costs money, so Ash has to say yes before yours gets made.

People and things can also do something in your game, like throw a ball or open up. Every one of those gets a line under Moves on that page, like `girl-braids, shoot: jumps and throws the ball up with both hands`, and in your game it's `self.girl.play("shoot")`. You don't have to wait for the painting, because until then she hops and has the word over her head. When something goes on and on, like running, write `again and again` in its line and `again=True` in python. A thing that's made of parts, like the arm of a robot, can turn and grow without any painting. `examples/17-moves` has both of them in 40 lines.

When you have a painting, you draw in [MAPVIS](https://github.com/ashwath-polali/MAPVIS) where people can walk and give the spots their names. Those names are what you write in `@on_talk` and `guide_to`, and VS Code shows them to you while you type.

To see your map in the game, write its name next to `map` in `island.json`. The first time, a page in MAPVIS asks if the game on your computer may show your maps, and one click is enough. After that you can change something in MAPVIS, go back to the game, and it's there a moment later. When there's no internet, the game takes the map from the last time.

You can put students on your island, with one line for each of them at the top of `island.py`. `at` is a spot you made in MAPVIS, and `walks` is a line you drew there, or `"anywhere"` for somebody who goes wherever they like. One or two are enough, because everybody has to find your host. `thing` puts something on a spot, like a chest nobody sees until your code shows it.

```python
person("girl-braids", at="the_stand", does="cheers")
person("boy-letterman", walks="the_round")
thing("chest", at="by_the_tree", hidden=True)
```

## Handing it in

Type `hand in`. First it plays your island in all four years, and if there's a mistake, it tells you the line and nothing gets sent. After that four people who never look at the screen try to win your game. One of them only presses Space, for example, and if he gets a star, a wrong try has to cost something. Then it asks you what you did, puts your folder on GitHub and opens the page for your pull request. Without Git it opens your folder and a page on GitHub, and tells you what to drag where. At the end it says which sentences your `island.json` still needs, and the check on GitHub stays red until you wrote all of them. You also see lines nobody at school would say, if there are any. They don't stop anything, so change them when you have time.

After a minute there's a comment on that page with a link that plays your island in the real game. Ash plays it too, and when he says yes, it's in, and your map and your pictures are in your folder with it. If something is still missing, he writes it down for you. You read it on that page, and the terminal shows it the next time you play. Then you change it and type `hand in` again.

## Saying yes to an island

This part is only for the ones who run the club. Type `review`, or `.\play review` when the game isn't running, and you see every island that's waiting, who made it, since when, and if the checks on GitHub passed. Press enter, and the first one opens in your game, next to its host and with its map from MAPVIS. Type `2` to see its second year. Then type `yes`, or write in a whole sentence what's still missing, and the next one opens.

A `yes` puts the island on main together with its map and its pictures. A sentence goes to whoever made it. Your own folder stays the way it is, and the code of an island only runs in the game. You need the program [gh](https://cli.github.com) for this, and you type `gh auth login` once before the first time.

## The two rules

These two are for people who talk. In a game nothing needs `yield` unless you want to wait for it.

A word like `say` only does something if you put `yield` in front of it:

```python
yield say("You made it.")   # shows in the box and waits for the click
say("You made it.")         # nothing happens, and play.py points at this line
```

You never call your own functions, because the game calls them when something happens:

```python
@on_talk("host")
def meet_the_president():
    yield say("You're new here.", who="host")
```

When the player walks to the spot named `host` and presses E, the game calls that function, and `@on_start` runs once when the island loads.

## Where things are

- `games` has nine small games that you can turn into your own, and `games/steps` shows how one of them was made
- `examples` has 17 small islands that each show you one thing, and `skeleton`
- `template` has the starter, and `template` and `first` have the lighthouse and its eight steps, and [First-Island](https://github.com/BLHS-CS-Club/First-Island) gets made out of them
- `islands` has every island for the game, the finished ones and the ones somebody still builds. You can read all of their code, and the paintings of the finished ones are locked, so they only open in the game
- `docs` has the words and the pictures
- `places.json` has every place on the ocean, with who builds it
- `this-year.json` has who runs each club, its room and when it meets, and it gets a new one every summer
- `tests` and `tools` check your island, and you don't need to open them
- `vine.py`, `grape.py` and `minigame.py` are what you import from. The game has its own copy, so changing them does nothing

You can play the game at https://blhs-island-explorer.vercel.app.

The CS Club at Bonney Lake High School makes this, and we meet Wednesdays after school from 2:15 to 3:30 in room 305.
