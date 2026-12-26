"""The place on the ocean for somebody who types new.

They picked it in MAPVIS and wrote down their idea there, and once somebody said yes to that, they get a folder
for it in islands/, next to the finished ones. places.json has every place with one sentence about it, and tools/sync.py writes it.
The first MAPVIS doesn't know who anybody is, so there somebody picks a place in the terminal, and the folders
in islands/ with a nickname on them, on main or on a branch on GitHub, say who has what.
"""
import json
import os
import re
import textwrap
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor

from tools import errors, github, manifest, mapvis

KINDS = (("class", "CLASSES"), ("club", "CLUBS"), ("sport", "SPORTS"))
# the small game a new island starts with, and the two words in there that turn into the name of the place
GRAY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gray")
NAME = "Your Place"
GAMES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "games")
# the game calls this place something nobody would look for
FOLDERS = {"orchestra": "guitar"}

# who is building a place, which is None when the island doesn't say, and the name of the folder
By = namedtuple("By", "who folder")


# ---- who has what -------------------------------------------------------------------------

def on_this_computer():
    base = os.path.join(github.REPO, "islands")
    names = sorted(os.listdir(base)) if os.path.isdir(base) else ()
    return {name: errors.read(os.path.join(base, name, "island.json")) for name in names if github.is_here(name, ("islands",)) and github.is_own(name)}


def on_branches():
    """The island.json of every island on GitHub that somebody in the club builds, with Git. The branch with the island's name has the newest one, and then main."""
    refs = (github.git("for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes/origin") or "").split()
    files, best = {}, {}

    def which(*words):
        return re.findall(r"^([^:\n]+):islands/([^/:\n]+)/island\.json$", github.git("grep", "--no-color", "-l", *words, *refs, "--", "islands/*/island.json") or "", re.M)
    # the finished ones are on main without a nickname on them, so nobody has to read those
    everywhere = which("-e", "")
    names = {name for _, name in everywhere} - {name for ref, name in everywhere if ref == github.MAIN} | {name for _, name in which("-E", r'"owner"[[:space:]]*:[[:space:]]*"[a-z0-9-]+"')}
    for line in (github.git("grep", "--no-color", "--no-line-number", "-e", "", *refs, "--", *["islands/%s/island.json" % name for name in sorted(names)]) or "").split("\n") if names else ():
        said = re.match(r"([^:]+):islands/([^/:]+)/island\.json:(.*)", line)
        if said:
            files.setdefault((said[1], said[2]), []).append(said[3])
    for (ref, folder), lines in files.items():
        rank = (not re.fullmatch(re.escape(folder) + r"(-\d+)?", ref.rpartition("/")[2]), ref != github.MAIN)
        if all(rank) and github.git("rev-list", "-1", github.MAIN, "--", "islands/" + folder):
            # it was on main once and isn't anymore, and this is only an old copy of it
            continue
        if folder not in best or rank < best[folder][0]:
            best[folder] = rank, "\n".join(lines)
    return {folder: text for folder, (_, text) in best.items()}


def on_pull_requests():
    """The same without Git, out of the pull requests that are open or got merged. None when GitHub doesn't answer."""
    # most branches are somebody's first island and have a nickname, and nobody has to get those from GitHub
    folders = {name + more for p in manifest.places() for name in (p["id"], FOLDERS.get(p["id"], p["id"])) for more in ("", "-island")}
    asks = {}
    try:
        # the newest come first, so an older one with the same name doesn't count
        for p in reversed(json.loads(github.web("/pulls?state=all&per_page=100", "GET", github.api()) or "")):
            # Git puts a number behind the name when an older branch has it
            folder = next((f for f in (p["head"]["ref"], re.sub(r"-\d+$", "", p["head"]["ref"])) if f in folders), None)
            if folder and (p["state"] == "open" or p["merged_at"]):
                asks[folder] = p["head"]["sha"] if p["state"] == "open" else "main"
    except (ValueError, TypeError, KeyError):
        return None
    with ThreadPoolExecutor(8) as many:
        got = many.map(lambda folder: github.web("/raw/%s/islands/%s/island.json" % (asks[folder], folder)), asks)
        return {folder: text.decode("utf-8", "replace") for folder, text in zip(asks, got) if isinstance(text, bytes)}


def look():
    """Every place, with who's building it as `by`, and after them the islands that aren't on the ocean yet. The second one is False when GitHub couldn't be asked."""
    isles, places = on_this_computer(), None
    if github.with_git():
        looked, _ = github.run("fetch", "-q", "--prune", "origin")
        isles.update(on_branches())
        places = github.git("show", github.MAIN + ":places.json")
    else:
        got = on_pull_requests()
        looked = got is not None
        isles.update(got or {})
        places = github.web("/raw/main/places.json") if looked else None
    try:
        # the one on GitHub knows what got finished since this folder came here
        places = json.loads(places)["places"]
    except (ValueError, TypeError, KeyError):
        places = manifest.places()
    has, more, done = {}, [], manifest.finished()
    for folder, text in isles.items():
        try:
            said = json.loads(text)
            spot, who, name = manifest.wants(folder, said).spot, said.get("owner"), said.get("name")
        except (ValueError, TypeError, AttributeError, KeyError, IndexError):
            continue
        by = By(who if isinstance(who, str) and who.strip() else None, folder)
        if spot:
            has.setdefault(spot, by)
        else:
            more.append({"id": None, "name": name if isinstance(name, str) else folder, "kind": None, "who": "new", "by": by})
    return [dict(p, who="done", by=None) if p["who"] == "done" or p["id"] in done else dict(p, by=has.get(p["id"])) for p in places] + more, looked


# ---- the list -----------------------------------------------------------------------------

def free(places):
    """The ones nobody has, the classes first, then the clubs and the sports, and all of them by their names."""
    return [p for kind, _ in KINDS for p in sorted(places, key=lambda p: p["name"].lower()) if p["kind"] == kind and p["who"] == "free" and not p["by"]]


def row(n, name, text, wide):
    start = "  %2s  %s" % (n, name.ljust(wide + 2))
    return "\n".join(textwrap.wrap(text, 84, initial_indent=start, subsequent_indent=" " * len(start), break_long_words=False, break_on_hyphens=False))


def listed(places):
    """What somebody sees who wants to pick one."""
    open_ones, last = free(places), "Something else"
    wide = max(len(name) for name in [last] + [p["name"] for p in open_ones])
    out = ["  Nobody has built these islands yet, so pick the one you want to build."]
    for kind, heading in KINDS:
        rows = [row(n, p["name"], p["about"], wide) for n, p in enumerate(open_ones, 1) if p["kind"] == kind]
        out += ["", "  " + heading] + (rows or ["      Ash has a plan for all of these, so ask him if you want to build one."])
    out += ["", row(len(open_ones) + 1, last, "It isn't on this list, so Ash has to agree first.", wide)]
    taken = [p["name"] + (" (%s)" % p["by"].who if p["by"].who else "") for p in places if p["by"]]
    if taken:
        out += ["", "  Somebody is building these already: %s." % errors.listed(taken)]
    return "\n".join(out + [""])


def plain(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def names(p):
    """Everything somebody could call it. The school has a longer name for some, and AP Physics is a class on the Physics island."""
    spot = next((s for s in manifest.SPOTS if s["id"] == p["id"]), {})
    return [p["name"], p["id"] or p["by"].folder] + spot.get("names", []) + spot.get("courses", [])


def find(said, places):
    """The places somebody can mean. The whole name counts more than a part of it, and that counts more than single words like stats."""
    said = plain(said)
    if not said:
        return []

    def starts(p):
        words = plain(" ".join(names(p))).split()
        return all(any(word.startswith(s[:-1] if len(s) > 4 and s.endswith("s") else s) for word in words) for s in said.split())

    # the middle of a word comes last and only counts in the name on the list, because sea is in AP Research too
    for same in (lambda p: said == plain(p["name"]), lambda p: said in map(plain, names(p)),
                 lambda p: any(" " + said in " " + plain(name) or said.replace(" ", "") == plain(name).replace(" ", "") for name in names(p)),
                 starts, lambda p: said in plain(p["name"])):
        got = [p for p in places if same(p)]
        if got:
            return got
    return []


def nearly(said, places):
    """The place somebody means who got a letter wrong. A chess club is nobody's typo for the CS Club, so it's only a letter or two."""
    said = plain(said)
    apart, _, p = min(((manifest._apart(said, plain(p["name"])), n, p) for n, p in enumerate(places)), default=(99, 0, None))
    return p if apart <= 1 + len(said) // 8 else None


# ---- the one with a yes -------------------------------------------------------------------

# how it goes on with an idea that has no yes yet
NEXT = {
    "waits": "Nobody has answered your idea for %s yet. Ask an owner of your group to look at it, and when it has a yes, type  new  again.",
    "not yet": "Your idea for %s didn't get a yes yet. Read what they wrote about it, change it and ask again, and after the yes type  new  again.",
    None: "Your idea for %s isn't handed in yet. Answer the questions about it and press Ask for a yes, and after the yes type  new  again.",
}


def with_a_yes(said, name=""):
    """The place of the island somebody may build. That's one whose idea got a yes in MAPVIS, and for any other one this says what they do next."""
    isles, name = said["islands"], plain("" if (name or "").isdigit() else name or "")
    if not isles:
        raise SystemExit("  You don't have an island in MAPVIS yet. Pick a gray place on the ocean and answer the questions about it, and after the yes type  new  again.\n  %s" % mapvis.AT)

    def called(word, some):
        def names(i):
            return [plain(n or "") for n in (i["title"], i["slug"], i.get("spot"))]
        return [i for i in some if word in names(i)] or [i for i in some if any(word in n for n in names(i))]
    got = called(name, isles) if name else next(filter(None, ([i for i in isles if i.get("idea") == idea] for idea in ("yes", "waits", "not yet"))), isles)
    if not got:
        raise SystemExit("  You don't have an island called %s in MAPVIS, only %s. Pick a gray place for it there first, and after the yes type  new  again.\n  %s"
                         % (name, errors.listed([i["title"] for i in isles]), mapvis.AT))
    while len(got) > 1 and got[0].get("idea") == "yes":
        word = plain(github.ask("  Which one, %s? " % " or ".join(i["title"] for i in got)))
        if not word:
            raise SystemExit("  You didn't pick one, so nothing changed. Type  new  when you want to look again.")
        got = called(word, got) or got
    isle = got[0]
    if isle.get("idea") != "yes":
        raise SystemExit("  %s\n  %s/map/%s/idea" % (NEXT.get(isle.get("idea"), NEXT[None]) % isle["title"], mapvis.AT, isle["slug"]))
    p = next((p for p in look()[0] if p["id"] and p["id"] == isle.get("spot")), None)
    return dict(p or {"id": None, "name": as_a_name(isle["title"]), "by": None, "who": "new"}, map=isle["slug"], title=isle["title"], **({"start": isle["start"]} if isle.get("start") else {}))


# ---- picking one --------------------------------------------------------------------------

def yes(question):
    return github.ask("  %s (y/n) " % question).lower().startswith("y")


def pick(said="", nickname=None):
    """Asks until somebody has a place. What comes back is that place, or one without an id when it isn't on the ocean yet."""
    github.say("  looking who has which island")
    places, looked = look()
    if not looked:
        github.say("  GitHub doesn't answer, so this can't see if somebody has one of them already. You can still pick one, and you find out when you hand it in.")
    open_ones, shown = free(places), False
    # a number only means something next to the list
    said = "" if not said or said.isdigit() else said
    while True:
        if not said:
            if not shown:
                github.say("\n" + listed(places))
                shown = True
            said = github.ask("  Type a number or a part of the name: ")
            if not said:
                raise SystemExit("  You didn't pick one, so nothing changed. Type  new  when you want to look again.")
        word, said = said, ""
        last = len(open_ones) + 1
        if word.isdigit() and 0 < int(word) < last:
            return open_ones[int(word) - 1]
        if word.isdigit() and int(word) != last:
            github.say("  There's no number %s on the list." % word)
            continue
        if word.isdigit() or plain(word) in ("something else", "something", "else"):
            word = github.ask("  What's it called? ")
        # one letter is somebody who types y for yes, and not somebody who wants Yearbook
        if len(plain(word)) < 2:
            continue
        got = find(word, places)
        if len(got) > 1:
            github.say("  Which one do you mean, %s?" % " or ".join(p["name"] for p in got[:6]))
            continue
        p = got[0] if got else nearly(word, places)
        if not got and p and not yes("Do you mean %s?" % p["name"]):
            p = None
        p = p or {"id": None, "name": as_a_name(word), "by": None, "who": "new"}
        if can_have(p, nickname):
            return p


def can_have(p, nickname):
    """If somebody can build this one, and when they can't, this says why."""
    if p["by"] and (nickname and p["by"].who == nickname or github.mine() == p["by"].folder):
        github.say("  %s is yours already." % p["name"])
        return True
    if p["by"]:
        # somebody who's on another computer today, or who has two nicknames
        github.say("  %s is taken, because %s is building it." % (p["name"], p["by"].who or "somebody"))
        return yes("Is that you?")
    if p["who"] == "done":
        github.say("  %s is finished already, so pick another one." % p["name"])
        return False
    if p["who"] == "free":
        return True
    github.say("  Ash has a plan for %s already, so he has to agree first." % p["name"] if p["who"] == "ash" else
               "  %s isn't on the list, so Ash has to agree first. He knows if it fits in the game." % p["name"])
    if yes("Did he say yes?"):
        return True
    github.say("  Then ask him first. You can also pick one from the list, and you don't have to ask anybody for those.")
    return False


def as_a_name(said):
    """The way it goes on a sign, and the game has room for 30 letters."""
    said = " ".join(re.sub(r"[^\w &'.+]", " ", said).split())
    return (said.title() if said == said.lower() else said)[:30].strip()


def folder_of(p):
    """The folder has the name of the place, so the game always knows which island goes there."""
    name = github.slug(FOLDERS.get(p["id"], p["id"]) or p["name"])
    if p["by"]:
        return p["by"].folder

    def somebodys(n):
        # a nickname can be called the same, and then that one has the branch
        branch = "origin/" + n
        return github.is_here(n, ("games", "examples", "first")) or github.is_here(n, ("islands",)) and not github.is_own(n) or github.with_git() and github.there(branch) and github.version(branch, "islands/" + n) is None
    return name + "-island" if p["id"] and somebodys(name) else name


# ---- the folder ---------------------------------------------------------------------------

def small_game(name):
    """The folder of the small game somebody picked in MAPVIS, and how it looks as his game.py: his island.py asks for MyGame, and it has the last line with island(...) already."""
    for root in (GAMES, os.path.join(GAMES, "steps")):
        if name and name in (os.listdir(root) if os.path.isdir(root) else ()) and os.path.isfile(os.path.join(root, name, "island.py")):
            text = errors.read(os.path.join(root, name, "island.py")).replace("\r\n", "\n")
            last = re.search(r"^island\(.*?\bgame=(\w+)", text, re.M | re.S)
            if last:
                text = text[:last.start()].rstrip().replace("from grape import island\n", "") + "\n"
                return os.path.join(root, name), re.sub(r"\b%s\b" % last.group(1), "MyGame", text)
    return None, None


def make(folder, p, nickname=None):
    """islands/<folder> with everything that's known about the place, and a small game in gray. What somebody wrote in the starter comes along instead of that game."""
    spot = next((s for s in manifest.SPOTS if s["id"] == p["id"]), {})
    info = {"name": p["name"], "about": p.get("about")}
    if p["id"]:
        info.update(spot=p["id"], kind=p["kind"])
    if "courses" in spot:
        info["classes"] = spot["courses"]
        if p.get("years") == 4 > len(spot["courses"]):
            info["every_year"] = True
    # its map in MAPVIS has the same name most of the time, and until that one is there it runs in the CS Club room
    info.update(owner=nickname or folder, map=p.get("map") or folder)
    at, starter = os.path.join(github.REPO, "islands", folder), os.path.join(github.REPO, "template", "starter")
    used = os.path.isdir(starter) and not github.as_it_came("template/starter")
    small, game = (None, None) if used else small_game(p.get("start"))
    for file in sorted(os.listdir(starter if used else GRAY)):
        if used and file.endswith(".py"):
            github.write(os.path.join(at, file), errors.read(os.path.join(starter, file)).encode("utf-8"))
        elif small and file == "game.py":
            github.write(os.path.join(at, file), game.encode("utf-8"))
        elif small and file == "paint.txt":
            # its things have pictures already, or they're in a paint.txt of its own
            if os.path.isfile(os.path.join(small, file)):
                github.write(os.path.join(at, file), errors.read(os.path.join(small, file)).encode("utf-8"))
        elif not used and file.endswith((".py", ".txt")):
            text = errors.read(os.path.join(GRAY, file)).replace(NAME, p["name"])
            if p.get("map"):
                text = re.sub(r"# the same names are in paint\.txt.*", "# a box on the Scene of your island in MAPVIS shows up in here when you write its name instead of one of these", text)
            github.write(os.path.join(at, file), text.encode("utf-8"))
    if p.get("map"):
        # its pictures get their names in MAPVIS, so there's nothing in here he has to write, and VS Code doesn't show it
        github.write(os.path.join(at, "paint.txt"), mapvis.painted(at, None, {}, "").encode("utf-8"))
    # where a sentence goes that only he can write, there's a question until he has
    ask = manifest.questions(manifest.wants(folder, info).kind, p["name"], manifest.years(folder, info), info["owner"])
    info.update(ask, about=info["about"] or ask["about"])
    github.write(os.path.join(at, "island.json"), (manifest.typed(info) + "\n").encode("utf-8"))
    github.say("  made islands/%s with %s in it, and it's yours now" % (folder, "what you wrote in the starter" if used else "the small game %s" % os.path.basename(small) if small else "a small game"))
    if small:
        github.say("  You picked that one in MAPVIS and it works already, so change one thing in it and play it again.%s" % (" Three things to try first are on top of game.py." if "Three things to change" in game else ""))
    if not used:
        if not small:
            github.say("  Everything in the game is a gray box with its name on it until somebody has painted it.")
        github.say("  What people say is in islands/%s/island.py and the game is in game.py next to it, so open those two and make them your own." % folder)
        if p["id"]:
            github.say("  The page Floor and people of your island in MAPVIS writes the python lines for everybody and everything on it, so you can copy them from there.")
    github.say("  There are questions in island.json too, like what people at school say after your game. The game leaves them out until you write your answer there.")
    if p["id"] and p["kind"] == "class" and "classes" not in info:
        github.say("  Nobody can pick %s in the game's schedule yet, so tell Ash that you're building it." % p["name"])
    if p.get("years") in (1, 2, 3):
        github.say("  People can take this class %s, so your game needs %s." % (("once", "one good round"), ("for two years", "two rounds"), ("for three years", "three rounds"))[p["years"] - 1])
    if not p.get("map"):
        github.say("  The others can only see that you have %s when it's on GitHub, so type  hand in  today, even if it isn't done yet." % p["name"])
