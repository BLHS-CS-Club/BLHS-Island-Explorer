"""The game words your island can use, like `say`, `choose` and `guide_to`.

Each word asks the game to do one thing, such as showing a line in the talk box
or moving the camera. Hover over a word in VS Code to see what it does, what to
put in its brackets, and a line you can copy. To use a word, add its name to
the `from vine import` line at the top of your island, like
`from vine import say, task_done`.

A word only does something when it has `yield` in front of it:

    yield say("Can you hold this?")     # the line shows up
    say("Can you hold this?")           # nothing happens

You never call your own functions that have a line like `@on_talk("host")`
above them. The game calls them for you when the player does the matching
thing. If you write a helper function of your own that uses these words, run it
with `yield from` in front of it, like `yield from my_tour()`.

A spot is a named place on the map, like "host" or "the_desk", that somebody
marked in MAPVIS. Every word that needs a place on the map takes a spot name.
A few words also take "thor" to mean the player, and their own hover text says
so. A spot name the map does not have stops your island with an error that
points at your line. The one exception is `who` in `say`, where a name the map
does not have is shown just as you typed it.

Names, times and rooms are different every school year, so they're all in one
file, this-year.json. Write them as a word in { } anywhere you write a text, like
"Talk to {host}." or "We meet {days} in {where}.", and the right one shows up.

The game runs its own copy of this file, which is the same as this one, so
changing yours changes nothing in the game. Leave this one as it is.
"""


import json
import re
import time

# the day it is for the player, like "2026-12-24". The game writes it in here when your island starts
_day = None


# ---- talking ---------------------------------------------------------------

def say(text, who=None, portrait=None):
    """Shows one line in the talk box and waits for the player to click.

    `text` is the words to show, in quotes.
    `who` is the spot that is talking, like "host", or "thor" for the player.
    The talk box shows the name the player sees for that spot, and for "thor"
    it shows the name the player picked. A name that is not a spot on the map
    is shown just as you typed it. Leave `who` out for a line with no name.
    `portrait` is a face to show beside the line. The only one drawn so far is
    "principal", and most lines have none.

        yield say("Hey, you made it.", who="host")

    To show a number, turn it into text first, like
    `yield say("You got " + str(score))`.
    """
    if text == "":
        # it's over, see until()
        return wait(0)
    intent = {"kind": "say", "text": text}
    if who is not None:
        intent["who"] = who
    if portrait is not None:
        intent["portrait"] = portrait
    return intent


def until(day, line, after=""):
    """Gives back a line up to a day and another one after it, so nobody says something that's over.

    `day` is the last day the line is true, with the year first.
    `line` is what they say up to that day.
    `after` is what they say from the day after that.

        yield say(until("2027-04-18", "The play is this Friday.", "Ask me about the next play."), who="host")

    It goes in the brackets of another word, like `say`, and doesn't need a
    `yield` of its own. In a list you can leave out `after`, and then the line
    is just gone:

        board=["We meet on Tuesdays.", until("2027-04-18", "Come see the play from April 16 to 18, 2027.")]

    One line in every list has to be true all the time, so nobody is left with
    nothing to say. play.py shows you which of your lines need this.
    """
    if not (isinstance(day, str) and len(day) == 10 and day[4] == day[7] == "-" and (day[:4] + day[5:7] + day[8:]).isdigit()):
        raise ValueError('until() needs the last day with the year first, like "2027-04-18".')
    return line if _today() <= day else after


def _today():
    return _day or "%d-%02d-%02d" % tuple(time.localtime()[:3])


def choose(options, prompt=None, who=None):
    """Shows buttons for the player to pick from, and gives back which one they picked.

    `options` is a list of the button words, in square brackets.
    `prompt` is an optional question shown in the talk box, with the buttons
    stacked above the box.
    `who` is the spot asking it, the same as in `say`.

        pick = yield choose(["Pizza", "Tacos"], prompt="Best lunch?", who="host")

    `pick` is 0 for the first button, 1 for the second, and so on. Put the list
    first and the question second, or the game stops with an error.
    """
    intent = {"kind": "choose", "options": options}
    if prompt is not None:
        intent["prompt"] = prompt
    if who is not None:
        intent["who"] = who
    return intent


def greet(who, text, flag=None):
    """Has somebody say one short sentence in a bubble over their head when the player walks past, without stopping them.

    `who` is the spot that has the person on it, like "host". It can be a list of
    them too, and then whoever the player passes first says it.
    `text` is one sentence that can be read while walking, up to 100 letters.
    `flag` is an optional note that gets written down once the player has had
    time to read it, so your island can leave it out next time.

        yield greet("host", "Did you find anybody you know yet?", flag="heard-it")

    Your next line runs straight away. Write one for everybody who has
    something to say, the most important one first, and each of them says it
    when the player comes by. The bubble goes away by itself. Inside of an
    `@on_talk` for the same person it shows up right away, so they can answer
    without the talk box.
    """
    if text == "":
        return wait(0)
    intent = {"kind": "greet", "who": who, "text": text}
    if flag is not None:
        intent["flag"] = flag
    return intent


# ---- moving him, and moving the camera -------------------------------------

def guide_to(anchor):
    """Puts an arrow and a trail on the map pointing to a spot, and your next line runs straight away without waiting for the player to get there.

    `anchor` is the spot to point at, like "trophies". Pass None to take the
    arrow down again.

        yield guide_to("trophies")

    Take the arrow down with `yield guide_to(None)` once the player gets there.
    If you leave it up, the game cannot show the player its own arrow to the
    next thing to do.
    """
    # None is the message here, the same as in look_at, so it is sent rather than left out
    return {"kind": "guide_to", "anchor": anchor}


def highlight(anchor, on=True):
    """Lights up one thing on the map where it stands, with no arrow and no trail.

    `anchor` is the spot to light up, like "the_desk". Pass None to turn the
    light off.
    `on` is optional, and `on=False` turns the light off too, the same as
    passing None.

        yield highlight("the_desk")
        yield highlight(None)

    Use it when the player is already close and you only want to show which one
    you mean. When they have to go and find it, use `guide_to`.
    """
    return {"kind": "highlight", "anchor": anchor if on else None, "on": bool(on and anchor)}


def walk_to(anchor, off=None):
    """Takes over the controls and walks the player to a spot, and your next line runs once they get there.

    `anchor` is the spot to walk to, like "the_desk". The player stops where the
    map marks a place to stand for it, facing the way the map says.
    `off` is optional: two numbers like (20, 0) that move the stopping point
    right and down, in pixels of the map. Use a minus number for left or up,
    and keep each one between -96 and 96, like
    `yield walk_to("the_desk", off=(-20, 0))`.

        yield walk_to("the_desk")
    """
    intent = {"kind": "walk_to", "anchor": anchor}
    if off is not None:
        intent["off"] = [off[0], off[1]]
    return intent


def look_at(anchor, ms=None):
    """Moves the camera over to a spot for a short time, then lets it go back to following the player.

    `anchor` is the spot to look at, like "trophies". Pass None to bring the
    camera straight back to the player.
    `ms` is how long the camera stays away from the player, in milliseconds,
    where 1000 is one second. That time includes the move over, so a far spot
    needs a bigger number. Leave it out for half a second. Your next line waits
    until the time is up.

        yield look_at("trophies", ms=1500)
    """
    intent = {"kind": "look_at", "anchor": anchor}
    if ms is not None:
        intent["ms"] = ms
    return intent


# ---- his own body ------------------------------------------------------------

def pose(name=None, facing=None):
    """Makes the player sit, lie down or stand, or turns them to face a direction, without walking.

    `name` is "sit", "sleep" to lie down, or "stand" to get back up.
    `facing` is a direction: "north", "south", "east", "west", "north-east",
    "north-west", "south-east" or "south-west".
    You can give one of them or both.

        yield pose("sleep", facing="south")
        yield pose(facing="west")

    The pose ends as soon as the player walks.
    """
    intent = {"kind": "pose"}
    if name is not None:
        intent["pose"] = name
    if facing is not None:
        intent["facing"] = facing
    return intent


def actor_move(actor, to, off=None, facing=None, pace=None):
    """Walks another character over to a spot, and your next line runs once they get there.

    `actor` is the spot that has the character on it, like "host".
    `to` is the spot to walk to, or "thor" to walk up to the player and face
    them.
    `off` is optional: two numbers like (20, 0) that move where they stop right
    and down. Use a minus number for left or up, and keep each one between -96
    and 96.
    `facing` is optional: the direction to face at the end, like "south".
    `pace` is "stroll", "walk" or "run". Leave it out for "walk", which is half
    the player's speed, and even "run" is slower than the player.

        yield actor_move("host", "the_desk", pace="stroll")

    They walk in a straight line, so pick a spot with nothing in the way.
    """
    intent = {"kind": "actor_move", "actor": actor, "to": to}
    if off is not None:
        intent["off"] = [off[0], off[1]]
    if facing is not None:
        intent["facing"] = facing
    if pace is not None:
        intent["pace"] = pace
    return intent


def lead_to(actor, to, off=None, pace=None):
    """Has a character walk ahead to a spot while the player follows them, like a guided tour.

    `actor` is the spot that has the character on it, like "host".
    `to` is the spot to lead the player to, like "the_desk".
    `off` is optional: two numbers like (20, 0) that move where the character
    stops right and down. Use a minus number for left or up, and keep each one
    between -96 and 96. Leave it out and they stop just beside the spot.
    `pace` is "stroll", "walk" or "run". Leave it out to walk.

        yield lead_to("host", "the_desk")

    The player walks there on their own, and the character waits for them when
    they fall behind. While the black bars from `movie` are up, the player is
    walked along too. Your next line runs once both of them have stopped and
    turned to face each other, so that is the place for the character to speak.
    """
    intent = {"kind": "lead_to", "actor": actor, "to": to}
    if off is not None:
        intent["off"] = [off[0], off[1]]
    if pace is not None:
        intent["pace"] = pace
    return intent


def place(actor, at, off=None, facing=None):
    """Puts a character at a spot straight away with no walking, to set up a scene before it starts.

    `actor` is the spot that has the character on it, like "host".
    `at` is the spot to put them at, or "thor" to put them right in front of
    the player.
    `off` is optional: two numbers like (20, 0) that move them right and down
    from that spot. Use a minus number for left or up, and keep each one
    between -96 and 96.
    `facing` is optional: a direction like "south". Leave it out and the
    character and the player turn to face each other.

        yield place("host", "thor")

    If the spot is right where the player is standing, the character is put
    beside the player.
    """
    intent = {"kind": "place", "actor": actor, "at": at}
    if off is not None:
        intent["off"] = [off[0], off[1]]
    if facing is not None:
        intent["facing"] = facing
    return intent


def actor_face(actor, facing):
    """Turns a character, or the player, to face something without moving them.

    `actor` is the spot that has the character on it, like "host", or "thor" to
    turn the player.
    `facing` is what to face: "thor" for the player, another spot like
    "the_desk", or a direction like "north".

        yield actor_face("host", "thor")
        yield actor_face("thor", "host")

    The first line turns "host" toward the player, and the second turns the
    player toward "host". The player can only be turned toward a spot, so use
    `yield pose(facing="north")` to point them in a direction. A character
    drawn facing only one way cannot turn. Pointing it at a spot or a direction
    stops the game with an error, and pointing it at "thor" does nothing.
    """
    return {"kind": "actor_face", "actor": actor, "facing": facing}


def actor_look(actor, look):
    """Swaps the picture a character is showing for another picture drawn for it in MAPVIS.

    `actor` is the spot that has the character on it, like "host".
    `look` is the name that picture was given in MAPVIS. "idle" always puts the
    character's normal picture back.

        yield actor_look("host", "idle")
    """
    return {"kind": "actor_look", "actor": actor, "look": look}


def actor_release(actor=None):
    """Lets a character you have been moving go back to doing its own thing.

    `actor` is the spot that has the character on it, like "host". Leave the
    brackets empty to let every character go.

        yield actor_release("host")

    Once your island moves, turns or places a character, it stays the way you
    left it until you let it go or the player leaves the map.
    """
    intent = {"kind": "actor_release"}
    if actor is not None:
        intent["actor"] = actor
    return intent


# ---- following a line somebody drew --------------------------------------------

def route(path, who=None, backwards=False):
    """Walks the player or a character along a path drawn in MAPVIS, and your next line runs at the end.

    `path` is the name of the path, like "the_long_way".
    `who` is who walks it. Leave it out for the player, or give the spot that
    has a character on it.
    `backwards=True` goes from the end of the path to its start, which only
    works on a path drawn as two-way.

        yield route("the_long_way")

    A path that crosses ground nobody can stand on stops with an error saying
    where.
    """
    intent = {"kind": "route", "path": path}
    if who is not None:
        intent["who"] = who
    if backwards:
        intent["backwards"] = True
    return intent


def view(shot, ms=None):
    """Moves the camera to one of three ready-made shots, and your next line runs once it gets there.

    `shot` is one of these:

        "island"   the whole island, held still
        "walk"     the normal camera that follows the player
        "close"    closer in, still following the player

    `ms` is optional: how long to hold the shot once the camera gets there, in
    milliseconds, before it goes back to the normal camera and your next line
    runs. Leave it out and the shot stays until you write `yield view("walk")`.

        yield view("island", ms=3000)
    """
    intent = {"kind": "view", "view": shot}
    if ms is not None:
        intent["ms"] = ms
    return intent


def framing(shot, ms=None):
    """Moves the camera to a shot somebody set up in MAPVIS, and your next line runs once it gets there.

    `shot` is the name of the shot, like "the_screen". Pass None to give the
    camera back to the player.
    `ms` is optional: how long to hold the shot once the camera gets there, in
    milliseconds, before it goes back to the player and your next line runs.
    Leave it out and the shot stays until you write `yield framing(None)`.

        yield framing("the_screen")

    The corner buttons hide while the shot is up.
    """
    intent = {"kind": "framing", "shot": shot}
    if ms is not None:
        intent["ms"] = ms
    return intent


# ---- time ----------------------------------------------------------------------

def wait(ms):
    """Pauses your island for a while before the next line runs.

    `ms` is how long to pause, in milliseconds, where 1000 is one second. The
    longest pause is 30 seconds, so a bigger number is cut down to 30000.

        yield wait(1000)
    """
    return {"kind": "wait", "ms": ms}


def wait_for(anchor, ms=None):
    """Waits until the player walks into a spot, and gives back True if they did.

    `anchor` is the spot to wait for, like "trophies". Give a list of spots
    instead, like ["trophies", "the_desk"], to wait for whichever one the player
    walks into first.
    `ms` is the longest to wait, in milliseconds. Leave it out to wait up to two
    minutes.

        got_there = yield wait_for("trophies", ms=10000)

    `got_there` is True if the player reached the spot and False if the time
    ran out. If they are already standing there, it is True straight away. The
    player can walk around while this waits.

        where = yield wait_for(["trophies", "the_desk"], ms=10000)

    With a list, `where` is the name of the spot they reached, like "the_desk",
    or False if the time ran out.
    """
    intent = {"kind": "wait_for", "anchor": anchor}
    if ms is not None:
        intent["ms"] = ms
    return intent


# ---- sound ---------------------------------------------------------------------

def sound(name, gain=None):
    """Plays one sound effect once, and your next line runs straight away.

    `name` is the sound. For an answer: "check" or "deny". For paper:
    "page", "paper", "pencil", "stamp" or "card". For things: "crate", "fruit",
    "board", "chest", "trophy", "metal", "motor", "key", "mouse", "hurdle",
    "bottle", "cork_pop", "plop", "cloth" or "firework". For places: "surf_in",
    "sail_snap", "rope", "gull" or "stone". For a game: "whistle",
    "whistle_long", "kick", "spike", "racket", "pins", "golf", "dive" or
    "glass". For a stage: "laugh", "choir", "tape", "sewing" or "bark".
    "click", "open" and "close" are there too, and tools/words.json has the
    whole list behind "sound".
    `gain` is optional: how loud, where 1 is normal and 0.5 is half as loud.

        yield sound("check")

    All of them are recordings of the real thing. When nothing fits, record it
    with your phone, and the README says how it gets into the game. A new
    player hears them quietly, and Settings turns them up or off.
    """
    intent = {"kind": "sound", "name": name}
    if gain is not None:
        intent["gain"] = gain
    return intent


# ---- a game on the island ------------------------------------------------------

def game(op, **args):
    """Runs one piece of an island game: the bars, the title, a countdown, the clock, the score.

    An island game is played by walking, and these are the pieces that make it
    look and feel like a game. `op` is the piece and the rest are its settings.

        yield game("stage", title="ONE LAP", how="Stay on the red track.")
        yield game("countdown", words=["On your marks", "Get set", "GO!"])
        yield game("call", text="Where is la fuente?", seconds=10)
        seconds = yield game("time")
        yield game("finish", title="9.4 seconds", lines=["Gold."], medal="gold")

    The pieces:

    stage      the black bars come in and a title card shows. `title` is the
               name of the game and `how` is one line on how to play. Your next
               line runs when it is gone.
    countdown  big words in the middle of the screen, one a beat. `words` is the
               list. The player stands still until the last one, and the clock
               starts on it.
    call       the big line that says what to do right now. `text` is the line
               and `sub` is a smaller one under it. `seconds` draws a bar that
               drains in that time. `tone` is "plain", "right" or "wrong".
               Leave `text` out to take it down.
    clock      `show=True` puts a running stopwatch on the screen, `show=False`
               takes it off, and `stop=True` freezes it.
    time       gives back the seconds since the countdown ended, as a number.
    score      the counters. `points`, `add` (a number that pops up as it is
               added), `streak`, `done` and `of` (three of six), `lives`.
    flash      a quick answer to what the player just did. `kind` is "right",
               "wrong", "great" or "miss", and `text` is a word or two to show.
    tag        a small sign floating over a spot. `anchor` is the spot, `text`
               is what it says, `style` is "name", "ask", "lit" or "dim".
    untag      takes a sign down. Give `anchor`, or nothing to take them all.
    beacon     a pulsing light on a spot, for "this one now". `anchor` is the
               spot, or None to put it out.
    confine    keeps the player on a path drawn on the map. `path` is its name
               and `half` is how far either side he may step, in pixels.
               `path=None` lets him go.
    ghost      a see-through runner on a path, to race. `path`, `seconds` for
               the whole run, `laps`, and a `label` over its head. It starts
               when the countdown ends. `path=None` removes it.
    carry      something rides over the player's head. `rect` is [x, y, w, h],
               a piece of the map's own picture. `rect=None` puts it down.
    finish     the card at the end. `title`, `lines` (a list), `medal` ("gold",
               "silver" or "bronze"), `stars`, `button`. Your next line runs
               when the player closes it, and everything above is cleared.
    end        clears everything without a card. It is always safe to say.

    A map or a game that cannot do a piece stops your line with an error, so
    say each one inside the same `try` you use for sounds and camera moves.
    """
    intent = {"kind": "game", "op": op}
    if args:
        intent["args"] = args
    return intent

# ---- the world ---------------------------------------------------------------

def objective(text=None):
    """Sets the one line at the bottom of the screen that tells the player what to do next.

    `text` is a short instruction, about six words, like "Follow the president".
    Pass None to give the line back to the game, which then shows its own next
    step for the year.

        yield objective("Find the club president.")
        yield objective(None)

    Longer text gets cut off, because the line only has room for one row. When
    the black bars from `movie` come down, the line goes back to the game by
    itself.
    """
    return {"kind": "objective", "text": text}


def island_tasks(tasks):
    """Sets your island's to-do list, which the player opens by clicking the line at the bottom of the screen.

    `tasks` is a list of rows in square brackets. Each row is a dict, which is a
    pair of curly brackets holding named values, like
    {"id": "meet", "name": "Meet the club president"}. The "id" is what you
    tick it off by, the "name" is what the player reads, and you can add a
    "note" that says where it happens.

        yield island_tasks([
            {"id": "meet", "name": "Meet the club president"},
            {"id": "program", "name": "Fix the program", "note": "On the computer"},
        ])

    Give the whole list every time, because it replaces the old one. Put it in
    `@on_start`, and rows the player already ticked stay ticked from the save.
    You can have 1 to 8 rows, each name and note can be up to 72 characters,
    and no two rows can share an id.
    """
    return {"kind": "island_tasks", "tasks": tasks}


def task_done(id):
    """Ticks one task off your island's to-do list.

    `id` is the "id" you gave that row in `island_tasks`, like "meet".

        yield task_done("meet")

    Tick it after the player has finished the thing, so the list shows how far
    they really are. The tick is saved, so it stays after the player closes the
    game, and a new school year starts the list fresh. Ticking the same row
    twice is fine. Call `island_tasks` first and use an id from that list, or
    the game stops with an error.
    """
    return {"kind": "task_done", "id": id}


def movie(on=True):
    """Puts black bars on the screen and takes the controls away, for a part the player only watches.

    `on` is True to put the bars up and False to take them down. The corner
    buttons hide while the bars are up.

        yield movie(True)
        yield say("Watch this.", who="host")
        yield movie(False)

    Everything else still works while the bars are up, like `say` and the
    camera. Always take the bars down again. `as_a_cutscene` does both for you,
    and it still takes them down if your scene stops with an error.
    """
    return {"kind": "movie", "on": bool(on)}


def as_a_cutscene(scene):
    """Runs one of your scenes with the black bars up, and always takes them down at the end.

    `scene` is your own scene function with its brackets, like `the_tour()`.

        def the_tour():
            yield say("Let me show you around.", who="host")
            yield look_at("trophies", ms=1500)

        @on_talk("host")
        def talk():
            yield from as_a_cutscene(the_tour())

    The bars come down after your last line, and they still come down if a word
    in the middle stops with an error. Write `yield from` in front of it,
    because a plain `yield` there stops with an error.
    """
    yield movie(True)
    try:
        yield from scene
    finally:
        yield movie(False)


def show(anchor, visible=True):
    """Makes a thing or a person on your island appear or disappear.

    `anchor` is the name it has in your `thing` or `person`, or a spot that has
    something of its own on your map.
    `visible` is True to show it and False to hide it.

        yield show("rock")
        yield show("trophies", False)
    """
    return {"kind": "show", "anchor": anchor, "visible": visible}


def fx(name, anchor=None):
    """Plays a short visual effect, and your next line runs when it has finished.

    `name` is the effect. The only one so far is "spark".
    `anchor` is optional: the spot to play it at. Leave it out to play it on
    the player.

        yield fx("spark", anchor="trophies")
    """
    intent = {"kind": "fx", "name": name}
    if anchor is not None:
        intent["anchor"] = anchor
    return intent


def enter(map, at=None):
    """Takes the player to another map, the same way walking through a door does.

    `map` is the name of the map to go to, like "hub".
    `at` is the spot on that map where the player arrives. Leave it out and
    they arrive at that map's starting point, which can be far from any door.

        yield enter("hub", at="panthers_maw")

    Your island closes when the map changes, so nothing after this line runs.
    Set any flags before it.
    """
    intent = {"kind": "enter", "map": map}
    if at is not None:
        intent["at"] = at
    return intent


def sail_to(map):
    """Sails the player to another island, and the game does the whole trip for them.

    `map` is the map name of the island to sail to, like "hub".

        yield sail_to("hub")

    The player gets on the ship, it sails across, and they step off on the other
    side, where that island's own `@on_start` runs. Nothing after this line
    runs, so say everything first. If the player is already on that island, or
    it has no dock, the game stops with an error.
    """
    return {"kind": "sail_to", "map": map}


def end_run():
    """Ends the game and goes back to the title screen.

    Nothing goes in the brackets. Use it only as the last line of the game's
    closing scene. The save is kept, and nothing after this line runs.

        yield end_run()
    """
    return {"kind": "end_run"}


# ---- the panels a player sits down with -------------------------------------

def open(ui, wait=False):
    """Opens one of the game's panels, like the planner, on top of the map.

    `ui` is the panel: "planner", "handbook", "cords", "chart", "wardrobe",
    "settings", "wall" or "yearbook". "cords" opens the Guide at its cords page.
    `wait=True` makes your next line wait until the player closes the panel.
    Without it, your next line runs straight away with the panel still open.

        yield open("planner", wait=True)
    """
    intent = {"kind": "open", "ui": ui}
    if wait:
        intent["wait"] = True
    return intent


# ---- doing something that gets a score --------------------------------------

def play(beat, title=None, items=None):
    """Runs a scored activity, like a quiz question, and gives back the player's score.

    `beat` is a short name you pick for the activity, like "club_day". Always
    give `items` with it, because a name on its own stops with an error saying
    there is no activity called that.
    `items` is a list of questions. The one to start with is a choice question:
    a dict with "kind" set to "choice", its own "id", a "prompt" that asks the
    question, and "options", a list of at least two answers. Each answer has
    "text", a "reply" the player sees after picking it, and exactly one of them
    has "correct" set to True. Copy the `QUESTION` in
    examples/06-question/island.py and change the words.
    `title` is optional: the name shown on the activity and its result card.

        score = yield play("club_day", title="One question", items=[QUESTION])

    `score` is a number from 0 to 4 that the game works out for you, or None if
    the player closed the activity without finishing. The items can only hold
    text, numbers, True, False, None, lists and dicts.
    """
    intent = {"kind": "play", "beat": beat}
    if title is not None:
        intent["title"] = title
    if items is not None:
        intent["items"] = items
    return intent


# ---- the run ------------------------------------------------------------------

def get(path):
    """Gives back one fact about the player's game so far, like which school year they are in.

    `path` is the name of the fact, in quotes, like `get("year")`. These are
    the names you can ask for:

    year          the school year they are in, 1 to 4
    gpa           their GPA as a number, or None before anything is graded
    cords         a list of the ids of the honor cords they have earned
    cord_board    every cord as a dict, with how close they are to it
    trophies      {"stickers": [...], "badges": [...]}, what is on their wall
    flags         the list of flags your island has set with set_flag
    planned       True once they have set this year's schedule
    advisory      the id of the Advisory they still owe this year, or None
    islands       the islands they have finished, as a dict like
                  {"atc": "completed"}
    handle        the name the player picked, or None
    graduated     True once they have graduated
    phase         the step of the year they are on: "founding", "vignette",
                  "plan", "core", "class", "yearbook", "done", or None
    picks         what they picked this year, as a dict with "classes",
                  "activities", "graded" and "gpa"
    rank          a dict about your own island, explained below
    records       a dict of the player's bests in your island's game, by the
                  names you gave best(), like {"100 meters": 12.41}
    news          the islands they finished this year and last year, as a list
                  of dicts with "island", "name", "year", "stars" and "says",
                  which is what people say about it out of its island.json

    Catch the answer with `yield` in front, like this:

        year = yield get("year")

    "phase" is "yearbook" once everything this year is done. "rank" is a dict
    like {"taken": 1, "years": [1], "best": 3.5, "stars": 0, "rung": 0, "picked": True}.
    "done" is True once the player finished it this year or went on without a star.
    "picked" is True when your island is on this year's schedule. "stars" is how
    many stars they finished it with this year, or 0. "taken" is how
    many earlier school years the player finished your island, so it is 0 the
    first time and stays 0 for the rest of that year, even after they finish.
    "years" and "best" are about those earlier years too. On an island that is
    not listed in the game yet, like a practice island, it is always 0.

    One more than "taken" is which year of your club or sport this is for the
    player, so a second year can be a different visit from the first:

        been = yield get("rank")
        level = been["taken"] + 1
        if level == 2:
            yield say("You know where everything is, right?", who="host")

    "gpa" can be None, so check for that before you do math with it.
    """
    return {"kind": "get", "path": path}


def set_flag(flag):
    """Writes down a flag, which is a note about the player that your island can read back later.

    `flag` is the note, as short text, like "met". It stays in the player's save
    for the rest of the game.

        yield set_flag("met")

    Read your flags back with `get("flags")`:

        flags = yield get("flags")
        if "met" in flags:
            yield say("Did you find the gym?", who="host")

    Each island has its own flags, so yours never mix with another island's.
    """
    return {"kind": "set_flag", "flag": flag}


def award(programme=None, grade=None, tags=None, fact=None, sticker=None, badge=None, stars=None,
          percent=None, missed=None, move_on=False):
    """Puts your island's grade on the player's transcript, and shows a card telling them.

    `programme` is your island's id. Read it with `manifest()["programme"]` so
    you never have to type it here. `manifest` comes from grape, so add it to
    the grape line at the top of your island, like
    `from grape import manifest, on_talk`.
    `grade` is a number from 0 to 4, like the score `play` gave you. Leave it
    out to mark your island finished with no grade.
    `stars` is how many stars your minigame ended with, 1 to 3. On a class
    island the engine turns them into the grade: 3 is an A, 2 is a B and 1 is a
    C. A club or a team has no grades, so only the stars are kept.
    `percent` is a class's score out of 100, for a grade finer than the stars.
    The school's scale turns it into the letter, and under 60 is an F.
    `missed` is one sentence about what they didn't get, for the report card.
    When they got under 79 the card lets them try again, like the school does,
    and then award answers "again" so your island can start the game over. After
    a second F they can keep it and go on, and then it answers "kept".
    `move_on=True` is for somebody who lost more than once and wants to go on. A
    class keeps its F, and a club or a team is done this year with no medal.
    `sticker` and `badge` are optional: the id of a sticker or badge to give.
    A sticker goes on the trophy wall in the year it was given, under the name
    your island.json gives it in "badges", like
    "badges": {"first-program": "First program"}. Give each year its own
    sticker id, because the same id is only ever given once.
    `fact` is optional: the id of a fact to add to the player's Handbook.
    `tags` is optional: a list of extra tags, like ["cte"], that count this
    grade toward the honor cords a player can wear at graduation.

        score = yield play("club_day", items=[QUESTION])
        if score is not None:
            yield award(programme=manifest()["programme"], grade=score)

    Check for None first, as above. None means the player did not finish, and
    passing it here would mark your island finished with no grade.

    Your island only counts as finished once it is listed in the game. Until
    then, as on a practice island, a grade is kept but nothing is marked
    finished, and the card only says "That counted."
    """
    intent = {"kind": "award"}
    for key, value in (("programme", programme), ("grade", grade), ("tags", tags),
                       ("fact", fact), ("sticker", sticker), ("badge", badge), ("stars", stars),
                       ("percent", percent), ("missed", missed), ("move_on", move_on or None)):
        if value is not None:
            intent[key] = value
    return intent


def log(event, data=None):
    """Writes one line to the game's records for the people who run it, and the player sees nothing.

    `event` is a short name for what happened, like "island_opened".
    `data` is optional: a dict of extra details in curly brackets, like
    {"year": 2}.

        yield log("island_opened")

    Never put the player's name or anything else personal in it.
    """
    intent = {"kind": "log", "event": event}
    if data is not None:
        intent["data"] = data
    return intent


# ---- this school year ------------------------------------------------------

# what's in this-year.json, and which line in there is about this island. The game writes both in here when your island starts
_year = None
_own = None

_RANKS = ("Dr.", "Major", "Sergeant", "Captain", "Colonel")
_TITLES = _RANKS + ("Mr.", "Mrs.", "Ms.", "Mx.", "Principal", "Coach", "Chef")
_WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
# these are over when the school year is, because the club can be in another room by then
_TIMES = ("days", "time", "start time", "a day", "when", "where")
_ASK = "Ask at the office when it meets."


def _row(of):
    row = _year["clubs"].get(of)
    return _year["teams"].get(of) if row is None else row


def _names(name):
    """"Coach Ashton Bruce" is Coach Bruce when somebody talks and Ashton Bruce on a page. A rank stays there."""
    words = name.split(" for ")[0].split(" ")
    if len(words) < 3 or words[0] not in _TITLES:
        return " ".join(words), " ".join(words)
    return " ".join(words[:1] + words[2:]), " ".join(words if words[0] in _RANKS else words[1:])


def _people(row):
    return row.get("who") or ([row["coach"]] if "coach" in row else [])


def _hosts(of):
    """Who stands on an island, which is whoever runs that club or that team. The ones with a title come first."""
    said = _year["hosts"].get(of, of)
    row = _row(said)
    if row is None:
        return [] if said == of else [said]
    titled = [name for name in _people(row) if _names(name)[0] != name]
    return titled + [name for name in _people(row) if name not in titled]


def _listed(words, last=" and "):
    return ", ".join(words[:-1]) + (last if len(words) > 1 else "") + (words[-1] if words else "")


def _word(word, last=" and "):
    """What a word in { } stands for, like "host" or "days of band". None when it isn't one of them."""
    if word == "office":
        return _year["school"]["office"]
    if word == "asb price":
        return "$%d" % _year["school"]["asb card"]
    if word in ("principal", "athletic director"):
        return _names(_year["staff"][word])[0]
    what, _, of = word.partition(" of ")
    of = of or _own
    if not of:
        return None
    row = _row(of)
    if what == "host":
        return _names(_hosts(of)[0])[0] if _hosts(of) else None
    if what == "who":
        return _listed([_names(name)[1] for name in (_hosts(of) if row is None else _people(row))], last) or None
    if row is None:
        return None
    if what in ("days", "time", "where"):
        return row.get(what)
    if what == "when":
        days = row.get("days") or ""
        if days.split(" ")[0] in ("first", "second", "third", "fourth", "last"):
            days = "the " + days
        when = row.get("when") or ", ".join([part for part in (days, row.get("time"), row.get("more")) if part])
        # "the third Tuesday" and "starts in March", but Mondays always has a big letter
        return when if any([when.startswith(day) for day in _WEEK]) else when[:1].lower() + when[1:] or None
    if what == "start time":
        return next((part.strip(",") for part in (row.get("time") or "").split(" ") if ":" in part), None)
    if what == "a day":
        days = [day for day in _WEEK if day in (row.get("days") or "")]
        return "a " + _listed(days, " or ") if days else None
    return None


def _sentences(text):
    """A text cut where the next sentence starts. "Ask Mr. Cain" is one sentence."""
    out, start = [], 0
    for at in range(len(text)):
        if text[at] == " ":
            before, after = text[start:at].rstrip("\"')"), text[at + 1:].lstrip("\"'(")[:1]
            if before[-1:] in (".", "?", "!") and ("A" <= after <= "Z" or "0" <= after <= "9" or after == "{") \
                    and before.split(" ")[-1].lstrip("\"'(") not in ("Mr.", "Mrs.", "Ms.", "Mx.", "Dr.", "St."):
                out.append(text[start:at])
                start = at + 1
    return out + [text[start:]]


def _braces(text):
    """Where the words in { } are in a text, as (where, the word)."""
    out, at = [], text.find("{")
    while at >= 0:
        end = text.find("}", at)
        if end < 0:
            break
        out.append((at, text[at + 1:end]))
        at = text.find("{", at + 1)
    return out


def _late():
    """If the school year in this-year.json is over."""
    global _year
    if isinstance(_year, str):
        _year = json.loads(_year)
    return bool(_year) and _today() > _year["until"]


def _gone(sentence):
    """If a sentence sends somebody to a room or says when to be there, because that's only right for one school year."""
    for at, word in _braces(sentence):
        what, _, of = word.partition(" of ")
        if what in _TIMES and not (what == "when" and (of or _own) in _year["teams"]):
            return True
    low = " " + sentence.lower()
    return bool(re.search("[ (\"']rooms? [0-9]", low) or re.search("[0-9]:[0-9][0-9]", low) and any([day.lower() in low for day in _WEEK]))


def _filled(text):
    """A text with the words in { } filled in. When the school year is over, the sentences with a time or a room in them
    are gone, and that can be the whole text."""
    if not _year or not isinstance(text, str):
        return text
    if _late():
        text = " ".join([s for s in _sentences(text) if not _gone(s)])
    if "{" not in text:
        return text
    out, last = "", 0
    for at, word in _braces(text):
        # you ask one of them, and all of them run it
        said = _word(word, " or " if (" " + text[:at]).lower().endswith(" ask ") else " and ") if at >= last else None
        if said:
            before = text[:at].rstrip("\"'(")
            if not before or before[-1] == " " and before[-2:-1] in (".", "?", "!"):
                said = said[0].upper() + said[1:]
            out += text[last:at] + said
            last = at + len(word) + 2
    return out + text[last:]


def _fill_in(value):
    """The same for everything in something that goes to the game."""
    if isinstance(value, str):
        return _filled(value) or (_ASK if value[-1:] in (".", "?", "!") else "")
    if isinstance(value, (list, tuple)):
        return [_fill_in(v) for v in value]
    if isinstance(value, dict):
        return {k: _fill_in(v) for k, v in value.items()}
    return value
