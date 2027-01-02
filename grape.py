"""The hooks that tell the game when to run the functions in your island.

A hook is the line starting with `@` that you put just above a function.

    from grape import on_talk
    from vine import say

    @on_talk("greeter")
    def meet_the_greeter():
        yield say("You made it.", who="greeter")

Nothing in your island calls `meet_the_greeter`. The player walks up to the
spot named "greeter" and presses E, and the game calls it. A spot is a named
place somebody marked on the map in MAPVIS. Your function runs again every time
the player presses E there, so it can check a flag and say something different
on a later visit (see `set_flag` in vine.py).

The two rules from vine.py hold here too. A game word only does something with
`yield` in front of it, so every hooked function needs at least one `yield`.
And you never call a hooked function yourself, because the game does that.

The game loads its own copy of this file before it loads your island, and that
copy is the one that runs. The copy in your repo is the same file, so changing
yours changes nothing in the game. Leave this one as it is.
"""

import vine

# filled as your island is imported, read by the engine the moment the import
# finishes. You never touch these.
_handlers = {}
_people = []
_things = []
# who somebody trying out your island starts next to: the host, or the first spot you wrote
_meet = []

# your island.json, put here by the engine before your island is imported
_manifest = {}


def manifest():
    """Gives back what your island.json says as a dict, so you can read your island's id from it.

        programme = manifest()["programme"]

    A dict is a pair of curly brackets holding named values, and you read one
    value out of it by putting its name in square brackets after it, as above.
    Add `manifest` to the top of your island with `from grape import manifest`.
    The id is the name of your island's folder, so when you read it from here it
    cannot be spelled two different ways. Changing the dict you get back does
    not change your island. This one needs no `yield` in front, because it only
    reads your own file.
    """
    return dict(_manifest)


def _forget():
    """Between loads. An island reloaded is an island whose old handlers are gone."""
    _handlers.clear()
    _people.clear()
    _things.clear()
    _meet.clear()
    _manifest.clear()


def _describe(fields):
    _manifest.clear()
    _manifest.update(fields)


def _registered():
    """Every handler key this island claims, which is what the engine is told."""
    return sorted(_handlers.keys())


def _register(key, fn, what):
    # two handlers on one key is a bug that looks like nothing happening, because
    # one of them silently wins. Stop at import instead, naming both functions.
    if key in _handlers:
        raise ValueError(
            "%s is already handled by %s(), so %s() would never run. One handler each."
            % (what, getattr(_handlers[key], "__name__", "?"), getattr(fn, "__name__", "?")))
    _handlers[key] = fn
    return fn


def on_start(fn):
    """Runs your function every time your island's map loads.

        @on_start
        def arriving():
            yield objective("Go talk to the club president.")
            yield guide_to("host")

    It runs again each time the player comes back to the map, so if something
    should only happen once, set a flag the first time and check for that flag
    before doing it (see `set_flag`). Your island can have only one
    `@on_start`, and its function needs at least one `yield` in it.
    """
    return _register("start", fn, "the island's start")


def on_talk(anchor):
    """Runs your function when the player walks up to a spot and presses E.

    `anchor` is the spot's name in quotes, like "host". Use the name the spot
    has in MAPVIS, which can be different from the words the player reads on it.

        @on_talk("host")
        def the_president():
            yield say("Hey, you made it.", who="host")

    If pressing E does nothing, the name here does not match the spot on the
    map. If the spot is a trigger in MAPVIS, the function runs with no E the
    first time the player walks into it after the map loads. Each spot can have
    only one `@on_talk`, and the player cannot walk away until your function
    has finished.
    """
    if not isinstance(anchor, str) or not anchor:
        raise ValueError('on_talk needs the anchor name, as text: @on_talk("greeter")')

    def register(fn):
        _meet.append(anchor)
        return _register("talk:" + anchor, fn, 'the anchor "%s"' % anchor)
    return register


# what somebody can do all day on the spot where they stand
_DOES = ("cheers", "dances", "jogs", "chats")
# the parts of a school year, by the names get("phase") has for them
_PARTS = ("founding", "core", "plan", "class", "yearbook")


def person(name, picture=None, at=None, facing="south", label="A student", walks=None, does=None, pace=None, when=None):
    """Puts somebody on your island, who looks at the player when they come close.

    `name` is what you call them in your code.
    `picture` is one of the people the game has, like "boy-hoodie". You can
    leave it out when `name` is one of those already.
    `at` is where they stand: the name of a spot you made in MAPVIS. Two
    numbers work too, right and down, in pixels of the map.
    `facing` is the way they look when nobody is near, like "east".
    `label` is what the player reads over them.
    `does` is what somebody who stands there does all day. It's "cheers",
    "dances", "jogs" or "chats", and that last one is with whoever is next to
    them.
    `walks` is for somebody who walks around all day and doesn't need `at`. It's
    the name of a line you drew on your map in MAPVIS, or "anywhere".
    `pace="run"` is for somebody who runs along that line.
    `when` is for somebody who's only there for one part of the school year, by
    the name get("phase") has for it, like "yearbook" for the end of the year.

        person("ana", "boy-hoodie", at="the_corner", label="A sophomore")
        person("girl-braids", at="the_stand", does="cheers")
        person("girl-curls", walks="the_round")
        person("boy-gray-jersey", walks="the_track", pace="run")

        @on_talk("ana")
        def ana():
            yield say("I'm in Spanish II this year.", who="ana")

    Everybody can have an @on_talk, and somebody who walks stops for the player
    when they have one. Write it at the top of your file, outside your
    functions, with no `yield`.
    """
    _only_one(name, "person", picture or name)
    if at is None and not walks:
        raise TypeError('It doesn\'t say where %s is. Write at="the_corner" with the name of a spot from your map for somebody who stands there, or walks="anywhere" for somebody who walks around.' % name)
    if walks and not isinstance(walks, str):
        raise TypeError('walks is the name of a line in quotes, or "anywhere".')
    if does is not None and does not in _DOES:
        raise ValueError('Nobody can do "%s" yet. It\'s one of these: %s.' % (does, ", ".join('"%s"' % d for d in _DOES)))
    if does and walks:
        raise TypeError('%s can\'t walk around and do "%s" at the same time, so take one of the two out.' % (name, does))
    if pace not in (None, "walk", "run"):
        raise ValueError('pace is "run" for somebody who runs, and you leave it out for everybody else.')
    if pace == "run" and not walks:
        raise TypeError('It doesn\'t say where %s runs. Write walks="the_track" with the name of a line from your map.' % name)
    if when is not None and when not in _PARTS:
        raise ValueError('There\'s no part of the year called "%s". It\'s one of these: %s.' % (when, ", ".join('"%s"' % p for p in _PARTS)))
    _people.append({"name": name, "picture": picture or name, "at": _spot(at), "facing": facing, "label": label, "walks": walks,
                    "does": does, "runs": pace == "run"})
    if when:
        _people[-1]["when"] = when


def thing(name, picture=None, at=None, label=None, hidden=False, rolls=False, size=1):
    """Puts something on your island, like a rock or a ball.

    `name` is what you call it in your code.
    `picture` is a picture from the folder `art` of your island, or one the game
    has, like "crate". You can leave it out when `name` is one of those already.
    When there's no picture yet, it's a gray box with its name on it.
    `at` is the name of a spot you made in MAPVIS.
    `label` is what the player reads over it.
    `hidden=True` is for something nobody sees until you write `yield show("rock")`.
    It's hidden again when the player comes back another time.
    `rolls=True` is for a ball. It rolls off when the player walks into it.
    `size` makes it bigger or smaller, so 2 is twice as big.

        thing("rock", at="by_the_tree", hidden=True)
        thing("ball", at="the_field", rolls=True)

        @on_talk("the_board")
        def the_board():
            yield say("Somebody painted a rock last night.")
            yield show("rock")

    It can have an @on_talk like a person. Write it at the top of your file,
    outside your functions, with no `yield`.
    """
    _only_one(name, "thing", picture or name)
    if at is None:
        raise TypeError('It doesn\'t say where %s is. Write at="by_the_tree" with the name of a spot from your map.' % name)
    if isinstance(size, bool) or not isinstance(size, (int, float)) or not 0.1 <= size <= 10:
        raise ValueError("size is a number between 0.1 and 10, and 1 is as big as the picture is in a game.")
    _things.append({"name": name, "picture": picture or name, "at": _spot(at), "label": label, "hidden": bool(hidden),
                    "rolls": bool(rolls), "size": size})


# a name can only be one of them, or nobody could tell who talks
def _only_one(name, word, picture):
    if not isinstance(name, str) or not name:
        raise TypeError('%s() needs a name in quotes first, like %s("%s").' % (word, word, "ana" if word == "person" else "rock"))
    for what, there in (("person", _people), ("thing", _things)):
        if any(p["name"] == name for p in there):
            raise ValueError('There\'s a %s called %s already, so give this one another name, like %s("%s-2", "%s").' % (what, name, word, name, picture))


def _spot(at):
    if at is None or isinstance(at, str) and at:
        return at
    if isinstance(at, (list, tuple)) and len(at) == 2 and all(isinstance(n, (int, float)) for n in at):
        return list(at)
    raise TypeError('at is the name of a spot from your map in quotes, like at="the_corner".')


def island(host=None, game=None, find="Follow the arrow.", hello=None, after=(),
           again="Do you want to play again?",
           lost="You need at least one star for this one.",
           visitor="You didn't pick this one this year.",
           board=(), badges=(), tips=(), arrive=None):
    """Sets up a whole island around one minigame, so all you write is the game and the words.

    The arrow leads the player to the host. The host says `hello`, the game
    starts, and one star or more finishes the island for the year. Then the host
    says `after`. Every school year somebody comes back, the game gets the next
    level, 1 to 4.

    It can't work without `host`, `game` and `hello`. Everything else has a
    plain line of its own until you write a better one.

    `host` is the spot the host stands on.
    `game` is your game's class.
    `hello` is what the host says before the game, in one or two short lines.
    `after` is the one line they say when it went well.
    `find` is the line at the bottom of the screen when the player lands.
    `again` is what they say when the player comes back after finishing. The
    answers under it are "Play again" and "Not now".
    `lost` is what they say when the player got no stars. A class shows its
    report card instead, because no stars is an F. After losing twice the player
    can go on without a star, so nobody is stuck on your island.
    `visitor` is what they say to somebody who didn't pick this island this year.
    `board` is what the notice board says, so put when it meets and how to join
    in there.
    `badges` is a list of badge ids from island.json, one for each year.
    `tips` is what the host says instead of `hello` when the player comes back
    after a round with no stars, so say something that helps.
    `arrive` is a function of yours that runs every time the player lands, before
    he sees the island. Show the things there that look different now.

        island(
            host="host",
            game=Market,
            find="Talk to Mrs. Thompson.",
            hello=["Can you watch my stand for a minute? I have a meeting."],
            after=["That meeting took forever."],
            again="I have one more meeting today.",
            lost="It gets really busy out there.",
            visitor="I don't have you this year, do I?",
            board=["AP Spanish: juniors and seniors."],
            tips=["They leave if you bring the wrong thing."],
        )

    `hello`, `after` and `tips` can be a dict with a list for each year, like
    {1: ["Nobody out there speaks English."], 2: ["It's festival night."]}. A
    row called "senior" is for somebody who graduates this year without having
    come here all four years, so nobody tells them what to do next year.
    """
    for name, value, what in (("host", host, "the spot your host stands on"),
                              ("game", game, "the class of your game"),
                              ("hello", hello, "what your host says before the game")):
        if value is None:
            raise TypeError("island() needs %s, which is %s" % (name, what))
    if not callable(game):
        raise TypeError("island() needs game to be your class, so write its name without the () after it")
    if arrive is not None and not callable(arrive):
        raise TypeError("island() needs arrive to be your function, so write its name without the () after it")

    def this_year():
        year = yield vine.get("year")
        flags = yield vine.get("flags")
        rank = yield vine.get("rank")
        mine = "stars:y%d:" % year
        had = [int(f[len(mine):]) for f in flags if f.startswith(mine)]
        return year, max(had + [rank.get("stars") or 0]), rank

    def arriving():
        if arrive:
            yield from arrive()
        year, best, rank = yield from this_year()
        if rank["picked"] and not best and not rank.get("done"):
            yield vine.objective(find)
            yield vine.guide_to(host)

    went = set()                 # the years he already heard about here before he left the game

    def goes_on(a_class, ask, stay="Try again"):
        # somebody who lost twice doesn't have to win here to finish the year
        way = "Keep the F and move on" if a_class else "Move on without a medal"
        if not (yield vine.choose([stay, way], prompt=ask, who=host)):
            return False
        yield vine.guide_to(None)
        yield vine.objective(None)
        yield vine.award(programme=_manifest["programme"], move_on=True)
        return True

    def hosting():
        year, best, rank = yield from this_year()
        level = min(4, rank.get("level") or rank["taken"] + 1)
        if not rank["picked"]:
            yield vine.say(visitor, who=host)
            return
        # the page was closed on the last screen, so he gets the stars he won and doesn't play it all again
        flags = yield vine.get("flags")
        won, tried = _won(flags, year, best), "tried:y%d" % year
        first, a_class = not best, "course" in rank
        lost_rounds = len([f for f in flags if f.startswith(tried)]) if first else 0
        if won:
            pass
        elif best:
            if (yield vine.choose(["Play again", "Not now"], prompt=again, who=host)):
                return
        else:
            lines = _still(_lines(tips if tips and lost_rounds else hello, level, year), "Are you ready?")
            if level in went and not lost_rounds:
                lines = lines[-1:]
            asks = lines.pop() if lost_rounds > 1 and lines and not rank.get("done") else None
            for line in lines:
                yield vine.say(line, who=host)
            if asks and (yield from goes_on(a_class, asks)):
                return
        while True:
            had = yield vine.get("records")
            playing = game(level)
            playing.records = dict(had)
            playing._easier(lost_rounds)
            playing._had = best
            if won:
                playing.stars, playing.score, playing._done = won
                played, won = playing, None
            else:
                played = yield playing
            for name in played.records:
                if had.get(name) != played.records[name]:
                    yield vine.set_flag("best:%s:%s" % (name, played.records[name]))
            if played.quit:
                went.add(level)
                if lost_rounds > 1 and not best and not rank.get("done"):
                    yield from goes_on(a_class, "Do you want to try this again later?", "Later")
                return
            if not played.stars and first:
                # he may have played it again right on the sign with his points, and those count too
                for n in range(lost_rounds + 1, min(3, max(lost_rounds + 1, getattr(played, "_lost", 0))) + 1):
                    yield vine.set_flag(tried if n == 1 else "%s:%d" % (tried, n))
                    lost_rounds = n
            if not played.stars and not a_class:
                if lost_rounds < 2 or rank.get("done"):
                    yield vine.say(lost, who=host)
                    return
                if (yield from goes_on(a_class, "This one is hard. Do you want to try it again?")):
                    return
                continue
            if first and played.stars:
                # he has done it, so the arrow and the line don't send him back while his card comes up
                yield vine.guide_to(None)
                yield vine.objective(None)
            asked = None
            if a_class or played.stars > best:
                badge = badges[level - 1] if len(badges) >= level and played.stars and not best else None
                asked = yield vine.award(
                    programme=_manifest["programme"], stars=played.stars or None, sticker=badge,
                    percent=_percent(played) if a_class else None, missed=_missed(played, a_class))
            if asked == "kept":
                yield vine.guide_to(None)
                yield vine.objective(None)
            if played.stars > best:
                best = played.stars
                yield vine.set_flag("stars:y%d:%d" % (year, best))
            if asked != "again":
                break
        if first and best:
            for line in _lines(after, level, year):
                yield vine.say(line, who=host)

    def reading():
        pages = _still(board, "There's nothing new up here.")
        for n, line in enumerate(pages):
            page = vine.say(line, who="the_board")
            if len(pages) > 1:
                page["page"] = "%d of %d" % (n + 1, len(pages))
            yield page

    _meet.insert(0, host)
    _register("start", arriving, "the island's start")
    _register("talk:" + host, hosting, 'the anchor "%s"' % host)
    if board:
        _register("talk:the_board", reading, 'the anchor "the_board"')


# the stars, the points and the goals he got in a game this year that he never got his stars for
def _won(flags, year, best):
    mine, found = "won:y%d:" % year, None
    for f in flags:
        if f.startswith(mine):
            stars, score, done = f[len(mine):].split(":")
            if int(stars) > best:
                best = int(stars)
                found = best, float(score) if "." in score else int(score), [int(n) for n in done.split(".") if n]
    return found


# one star is a C, two are a B and three are an A, and the points in between move it inside its letter
def _percent(played):
    low, high = ((0, 59), (70, 78), (80, 92), (93, 100))[played.stars]
    goals = () if played._tasks else played.goals or ()
    if len(goals) != 3 or played.stars != len([g for g in goals if played.score >= g]):
        return (50, 75, 85, 95)[played.stars]
    marks = [0] + list(goals) + [goals[2] * 1.25]
    share = (played.score - marks[played.stars]) / max(1, marks[played.stars + 1] - marks[played.stars])
    # the first star is a 70, so somebody who got 86 percent of the way there doesn't read 51 percent
    if not played.stars:
        return int(min(high, max(0, share) * 70))
    return int(low + min(1, max(0, share)) * (high - low))


# what the report card says he didn't get
def _missed(played, a_class=False):
    if played.stars >= 3:
        return None
    if played._tasks:
        left = [t for i, t in enumerate(played._tasks) if i + 1 not in played._done]
        easier = played._cheaper_next()
        return "For %s: %s.%s" % ("your next star" if played.stars else "a star", left[0][:1].upper() + left[0][1:],
                                  " Next time it's easier: %s." % (easier[:1].lower() + easier[1:]) if easier else "")
    left = [g for i, g in enumerate(played.goals or ()) if g > played.score and i >= played.stars]
    if not left:
        return None
    if played._cheaper_next():
        return "You got %d point%s and needed %d%s. Next time you only need %d." % (
            played.score, "" if int(played.score) == 1 else "s", left[0], " for a C" if a_class else "", played._cheaper_next())
    return "You got %d point%s, and you need %d for %s." % (
        played.score, "" if int(played.score) == 1 else "s", left[0], ("one star", "two stars", "three stars")[3 - len(left)] if len(left) <= 3 else "the next star")


def _lines(words, level, year):
    """This year's lines. A year with no row of its own uses the one before it."""
    if isinstance(words, dict):
        senior = year == 4 and level < 4 and "senior" in words
        words = words["senior" if senior else max([y for y in words if y != "senior" and y <= level])]
    return [words] if isinstance(words, str) else words


# the ones that aren't over yet. until() makes an empty line out of one that is, and so does a room or a time of a school year that's over. when nothing is left there's still something to say
def _still(lines, otherwise):
    return [line for line in map(vine._filled, lines) if line != ""] or [otherwise for line in lines[:1]]
