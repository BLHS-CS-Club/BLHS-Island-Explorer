"""Everything between this folder and GitHub.

    python play.py first            makes first/<name> with the lighthouse in it but no code, or gets yours back from GitHub
    python play.py --new            makes islands/<name> for your island when its idea has a yes in MAPVIS
    python play.py check            says what's wrong with your island, and nothing goes to GitHub
    python play.py hand in          puts your island on GitHub and opens the page for the pull request
    python play.py get the newest   gets what's new, and your own island stays the way it is

With Git that goes over a branch with the name of your island. The download has no Git, so there it
opens the page on GitHub you drag your folder onto, and the newest comes out of a new download.
"""
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import urllib.error
import urllib.request
import webbrowser
import zipfile

from tools import button, errors, manifest, mapvis, places, steps

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(REPO, "tools", "home.json"), encoding="utf-8") as _f:
    _home = json.load(_f)
# where this folder is on GitHub (set BLHS_HOME_URL for a different copy), and what its download is called
HOME = os.environ.get("BLHS_HOME_URL", _home["home"]).rstrip("/")
ZIP = "/releases/download/download/" + _home["zip"]
NEWEST = "/releases/download/download/" + _home.get("newest", "newest.txt")
# everybody in the club can push to the repo with the islands, so its download gets made in the one with the first island, where they can't change it
DOWNLOADS = os.environ.get("BLHS_HOME_URL", _home.get("downloads", _home["home"])).rstrip("/")
# only the folder for the first island has this one. It's where the islands for the game are
NEXT = _home.get("next")
MAIN = "origin/main"
# every file an island can have in it. pr-guard.yml looks at a pull request with the same list
FITS = re.compile(r"island\.json|paint\.txt|[a-z_][a-z0-9_]*\.py|art/[a-z0-9_-]+\.png|(map(/[a-z0-9_-]+)*|pictures)/[a-z0-9_-]+\.(png|webp|json)")
# what came with the download, so play.py can tell which files somebody changed since then
CAME = "download.json"

# the folders somebody has an island of their own in. islands has the finished ones too, and those aren't anybody's
OWN = ("first", "islands")
# the nicknames that can type new without a first island, one on each line. Ash writes them in there
OPEN = "first/open.txt"
# this many lines that don't sound right get shown at once, because a long list helps nobody
MOST_LINES = 3

# what somebody types to get out of something
STOP = ("stop", "quit", "exit")

def somebody_there():
    """False when a program started this one and nobody is looking at a terminal."""
    return bool(sys.stdout and sys.stdout.isatty())


# False leaves the browser and the file explorer closed, and only the addresses get written down
opens = somebody_there()


def say(text):
    """Prints it, and a sentence that's too long for a small terminal goes on in the next line without cutting a word in half."""
    out = []
    for line in text.split("\n"):
        side = line[:len(line) - len(line.lstrip())]
        # under the words of "1. Drag the folder" and not under the number
        under = side + "   " if re.match(r" *\d\. ", line) else side
        out += textwrap.wrap(line.strip(), 84, initial_indent=side, subsequent_indent=under, break_long_words=False, break_on_hyphens=False) or [""]
    # all of it at once, because the steps of a first island can come up while somebody types
    print("\n".join(out), flush=True)


# somebody who is typing something else already can't answer a question
nobody = threading.local()


def ask(question):
    if getattr(nobody, "asks", False):
        raise SystemExit("%s\n  Type  new  again, and then you can answer that." % question.rstrip())
    try:
        said = input(question).strip()
    except (EOFError, OSError, RuntimeError):
        return ""
    if said.lower() in STOP:
        raise SystemExit("  Stopped, and nothing went to GitHub.")
    return said


def typed(words):
    """How somebody starts something here. With the download it's .\\play, because python may not be there."""
    return (".\\play " if os.environ.get("BLHS_PLAY_CMD") else "python play.py ") + words


# ---- git --------------------------------------------------------------------------------

def run(*words, **more):
    """A git command in this folder, as (if it worked, what it said)."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C", **more)
    try:
        got = subprocess.run(("git",) + words, cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", stdin=subprocess.DEVNULL, env=env, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, "timed out" if isinstance(e, subprocess.TimeoutExpired) else ""
    return got.returncode == 0, (got.stdout if got.returncode == 0 else got.stderr + got.stdout).strip()


def git(*words, **more):
    """What a git command printed, or None when it didn't work."""
    worked, said = run(*words, **more)
    return said if worked else None


def with_git():
    """If this folder is a copy that Git got from GitHub, and not the download."""
    top = git("rev-parse", "--show-toplevel")
    return bool(top) and os.path.samefile(top, REPO) and git("remote", "get-url", "origin") is not None


def branch_here():
    """The branch somebody is on, or None on main, where nobody works."""
    on = git("branch", "--show-current")
    return on if on not in ("main", "master") else None


def there(ref):
    return git("rev-parse", "-q", "--verify", ref) is not None


def has_all_of(ref, other):
    return git("merge-base", "--is-ancestor", other, ref) is not None


def version(ref, at):
    """Git's name for exactly what is in a folder, or None when it isn't there."""
    return git("rev-parse", "-q", "--verify", "%s:%s" % (ref, at))


def versions(ref, at):
    """Every way the folder has ever been."""
    return {version(c, at) for c in (git("rev-list", "--full-history", ref, "--", at) or "").split()} - {None}


def somebody(name):
    """Git wants to know who did it. When nobody told it, that's the island and not the name on the computer."""
    if (git("config", "--get-regexp", r"^user\.(name|email)$") or "").count("\n"):
        return {}
    return {"GIT_%s_%s" % (who, what): text for who in ("AUTHOR", "COMMITTER")
            for what, text in (("NAME", name), ("EMAIL", "%s@island.invalid" % name))}


def tree_with(base, at, ours=None):
    """Everything in base, with one folder the way it is on this computer, or the way it is in `ours`."""
    with tempfile.TemporaryDirectory() as temp:
        index = {"GIT_INDEX_FILE": os.path.join(temp, "index")}
        steps = [("read-tree", base)] + (
            [("rm", "-r", "-f", "-q", "--cached", "--ignore-unmatch", "--", at), ("read-tree", "--prefix=%s/" % at, "%s:%s" % (ours, at))]
            if ours else [("add", "-A", "--", at)])
        return git("write-tree", **index) if all(git(*step, **index) is not None for step in steps) else None


def own_branch(name):
    """Goes to a branch that is only for this island. Everything that was changed comes along."""
    on = branch_here()
    if on and (on == name or not is_here(on)):
        return on
    # one branch is only ever for one island, so a second one starts at main
    start = "HEAD" if not on or save(on, "before going to %s" % name) is None else MAIN
    at, branch, n = at_of(name), name, 1
    while there("refs/heads/" + branch) and not (has_all_of(start, branch) or version(branch, at) in versions(start, at)):
        # an old branch has something on it that never got into main, so it stays the way it is
        if git("switch", "-q", branch) is not None:
            return branch
        n += 1
        branch = "%s-%d" % (name, n)
    if git("switch", "-q", "--no-track", "-C", branch, start) is None:
        raise SystemExit("  Git couldn't make a branch for %s. Type  %s  and then try again." % (at, typed("get the newest")))
    return branch


def save(name, sentence):
    """A commit with nothing in it but this island's folder. False when nothing is new, and None when it didn't work."""
    # a file that got into an earlier commit by accident goes back to how it is on main, and stays changed on the computer
    tree = tree_with(git("merge-base", "HEAD", MAIN) or "HEAD", at_of(name))
    if tree and tree == git("rev-parse", "HEAD^{tree}"):
        return False
    commit = tree and git("commit-tree", tree, "-p", "HEAD", "-m", sentence() if callable(sentence) else sentence, **somebody(name))
    return True if commit and git("reset", "-q", commit) is not None else None


def bring_in(theirs, name, move=False):
    """Puts what's on GitHub together with what's here. None when that worked, or the sentence that says why it didn't."""
    if not there(theirs) or has_all_of("HEAD", theirs):
        return None
    at, words = at_of(name), ("--no-edit", theirs)
    if version(theirs, at) in versions("HEAD", at):
        # GitHub has this folder the way it got handed in once, so what's here is newer
        commit = git("commit-tree", tree_with(theirs, at, "HEAD"), "-p", "HEAD", "-p", theirs, "-m", "bring in the newest", **somebody(name))
        words = ("--ff-only", commit) if commit else words
    kept = []
    for _ in range(3):
        worked, said = run("merge", "-q", *words, **somebody(name or "somebody"))
        in_the_way = re.findall(r"^\t(.+)$", said, re.M)
        if worked or not in_the_way:
            break
        if not move:
            return ("You changed %s, and there's a newer one on GitHub. Type  %s  first, which keeps yours in the folder called old, and then hand in again."
                    % (errors.listed(in_the_way), typed("get the newest")))
        for file in in_the_way:
            kept.append(keep(file))
            if git("checkout", "-q", "HEAD", "--", file) is None:
                os.remove(os.path.join(REPO, file))
    tell_kept(kept)
    if worked:
        return None
    both = git("ls-files", "-u")
    run("merge", "--abort")
    if not both:
        return "Git couldn't put the newest together with what's here. Try it again, and show this to one of us if it doesn't work."
    return ("You and somebody else changed the same lines in %s, so it takes a person to put them together. Yours is still on this computer, "
            "and the other one is at %s/tree/%s/%s. Show this to one of us on Wednesday." % (at, HOME, theirs.split("/", 1)[1], at))


# what git says when it can't get to GitHub or isn't allowed to, and what somebody can do about that
WHY = (
    (r"could not read Username|Authentication failed|Invalid username|prompts disabled|error: 401|logon failed|\(publickey",
     "GitHub doesn't know who you are yet. Click the person at the bottom left of VS Code and sign in to GitHub, then %s."),
    (r"Permission to .* denied|error: 403|Repository not found",
     "Your GitHub account isn't on our list yet. Tell one of us what it's called so we can add it, and then %s."),
    (r"GH007", "GitHub keeps your e-mail address private, and it's in your commit. Show this to one of us, because there's a setting for that."),
    (r"\[rejected\]|fetch first|non-fast-forward", "Something newer got to GitHub just before yours, so %s."),
    (r"Could not resolve|unable to access|[Cc]onnect|timed out|does not appear to be a git repository|does not exist",
     "GitHub doesn't answer. Check that you're online, and then %s."),
)


def why(said, again):
    for pattern, sentence in WHY:
        if re.search(pattern, said):
            return sentence % again if "%s" in sentence else sentence
    lines = [line for line in said.split("\n") if line.strip()] or ["nothing"]
    return "GitHub didn't take it, and all it said was: %s. Show this to one of us." % lines[-1].strip().rstrip(".")


# ---- pages, windows and files ------------------------------------------------------------

def api():
    """Where GitHub answers with a list and not with a page. A school shares 60 of those an hour, so nothing asks more than once."""
    return re.sub(r"^https://github\.com/", "https://api.github.com/repos/", HOME)


def web(path, way="GET", at=None, seconds=60):
    """A page on GitHub: what's in it, False when there is no page like that, or None when GitHub doesn't answer."""
    page = urllib.request.Request((at or HOME) + path, method=way, headers={"User-Agent": "blhs-play"})
    try:
        with urllib.request.urlopen(page, timeout=seconds) as got:
            return got.read() or True
    except urllib.error.HTTPError as e:
        return False if e.code == 404 else None
    except Exception:
        return None


def show(page):
    say("  " + page)
    if opens:
        webbrowser.open(page)


def point_at(folder):
    """Opens the file explorer with the folder marked in it."""
    if not opens:
        return
    if os.name == "nt":
        subprocess.Popen('explorer /select,"%s"' % os.path.normpath(folder))
    else:
        subprocess.Popen(["open", "-R", folder] if sys.platform == "darwin" else ["xdg-open", os.path.dirname(folder)])


def keep(path):
    """Copies a file somebody changed into the folder called old, before a newer one goes in its place."""
    with open(os.path.join(REPO, path), "rb") as f:
        now = f.read()
    start, end = os.path.splitext(path)
    n, to = 1, "old/" + path
    while os.path.exists(os.path.join(REPO, to)):
        with open(os.path.join(REPO, to), "rb") as f:
            if f.read() == now:
                return path
        n += 1
        to = "old/%s-%d%s" % (start, n, end)
    write(os.path.join(REPO, to), now)
    return path


def tell_kept(files):
    if files:
        say("  You had changed %s, so there's a copy of yours in the folder called old."
            % (errors.listed(files) if len(files) < 6 else "%d files" % len(files)))


def write(path, what):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(what)


# ---- which island is yours ------------------------------------------------------------------

def is_here(name, roots=OWN):
    return bool(name) and any(os.path.isfile(os.path.join(REPO, root, name, "island.json")) for root in roots)


def is_own(name):
    """If somebody in the club builds this one. An island in islands has their nickname on it then, and the ones that came finished don't."""
    if not is_here(name, ("islands",)):
        return is_here(name, ("first",))
    owner = re.search(r'"owner"\s*:\s*"([^"\n]*)"', errors.read(os.path.join(REPO, "islands", name, "island.json")))
    # somebody can lose that line, and then it's still theirs when nobody has seen it on GitHub yet
    return bool(manifest.SLUG.fullmatch(owner[1])) if owner else with_git() and version(MAIN, "islands/" + name) is None


def at_of(name):
    """The folder of somebody's own island, which is in first or in islands."""
    return "%s/%s" % ("first" if is_here(name, ("first",)) else "islands", name)


def mine():
    """The island your branch is named after, or the last one of your own you made or worked on with this computer."""
    on = branch_here()
    if is_here(on):
        return on
    try:
        with open(os.path.join(REPO, ".mine"), encoding="utf-8") as f:
            last = f.read().strip()
    except OSError:
        return None
    return last if is_own(last) else None


def untouched(name):
    """If the folder is still the way it came, so it's somebody else's, or there's nothing new in it yet."""
    return as_it_came(at_of(name))


def as_it_came(at):
    if not with_git():
        return not changed(at)
    return any(version(ref, at) and tree_with(ref, at) == git("rev-parse", ref + "^{tree}") for ref in (git("merge-base", "HEAD", MAIN), MAIN) if ref)


def remember(name, sure=False):
    """What to start with next time. Playing an island doesn't make it yours, so it only counts once something in it is new."""
    if is_own(name) and (sure or not untouched(name)):
        with open(os.path.join(REPO, ".mine"), "w", encoding="utf-8") as f:
            f.write(name + "\n")


def meant(playing):
    """The island somebody wants to hand in who doesn't say which: the one that's playing, or their own when that's somebody else's."""
    own = mine()
    return own if own and (not is_own(playing) or untouched(playing)) else playing


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").strip().lower()).strip("-")


def is_yours(at):
    said = ask("  There's a %s on GitHub already. Is that one yours? (y/n) " % at)
    if said.lower().startswith("n"):
        raise SystemExit("  Then pick another name, because every island needs its own.")


def new_island(name=None, first=False):
    """Makes islands/<name> for the island somebody has a yes for in MAPVIS, or gets it back when it's on GitHub already. The first one is first/<nickname>, and that's the lighthouse without its code."""
    place, fill = None, without_code
    if NEXT and not first:
        raise SystemExit("  In this folder everybody builds the lighthouse. The islands for the game are in another one, and that's %s" % NEXT)
    if first:
        name = slug(name or ask("  Pick a nickname. Everybody can read it on GitHub, so it doesn't have to be your name: "))
    else:
        there, said = mapvis.mine()
        if there == "no key":
            raise mapvis.WhoIsIt("  MAPVIS has to know who you are first. Type  %s , press the button on the page that opens, and then type  new  again." % typed("connect"))
        if there == "silent":
            raise SystemExit("  MAPVIS doesn't answer, and it knows which island is yours. Check that you're online, and type  new  again in a minute.")
        nickname = said["nick"] if there == "here" else first_comes_first()
        place = places.with_a_yes(said, name) if there == "here" else places.pick(name, nickname)
        name = places.folder_of(place)
        if place.get("title"):
            say("  You have it already, it's islands/%s." % name if is_own(name) else "  Your idea for %s has a yes, so here comes your folder." % place["title"])

        def fill(folder):
            places.make(folder, place, nickname)
    if not manifest.SLUG.fullmatch(name) or name == "starter" or name in manifest.WORDS["taken"]:
        raise SystemExit("  That name won't work. Use small letters and numbers, like maya or team-2.")
    if is_here(name, ("games", "examples", "template", "islands" if first else "first")) or not first and is_here(name, ("islands",)) and not is_own(name):
        raise SystemExit("  There's an island called %s already, so pick another name." % name)
    at = "%s/%s" % ("first" if first else "islands", name)
    # somebody who picked a place that's taken said already that it's theirs, and MAPVIS knows whose it is
    (new_branch if with_git() else new_folder)(name, at, fill, bool(place and place["by"] and (not place.get("map") or place["by"].who == nickname)))
    remember(name, sure=True)
    button.put(os.path.join(REPO, *at.split("/")))
    if first:
        keep_first(name=name)
    return name


# ---- the first island ------------------------------------------------------------------------

def kept_first():
    """What this computer knows about somebody's first island: its name and which of the eight things worked."""
    try:
        with open(os.path.join(REPO, ".first"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def keep_first(**new):
    was = kept_first()
    # what's known about one island says nothing about another one
    was = was if new.get("name", was.get("name")) == was.get("name") else {}
    write(os.path.join(REPO, ".first"), json.dumps(dict(was, **new)).encode("utf-8"))


def my_first():
    """The name of somebody's first island, when it's on this computer."""
    on, last = branch_here(), kept_first().get("name")
    return next((name for name in (on, last) if is_here(name, ("first",))), None)


def handed_in(name):
    """If first/<name> is on GitHub, on main or on a branch. None when GitHub doesn't answer."""
    at = "first/" + name
    if with_git():
        return any(version(ref, at) for ref in (git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin") or "").split())
    return web("/tree/main/" + at, "HEAD") or web("/tree/%s/%s" % (name, at), "HEAD")


def is_open(name):
    """If Ash wrote the nickname on the list of people who don't need a first island. The list on GitHub counts too, because it's newer."""
    try:
        with open(os.path.join(REPO, *OPEN.split("/")), encoding="utf-8") as f:
            here = f.read()
    except OSError:
        here = ""
    if name not in [slug(line) for line in here.split("\n")]:
        got = git("show", "%s:%s" % (MAIN, OPEN)) if with_git() else web("/raw/main/" + OPEN)
        here = got.decode("utf-8", "replace") if isinstance(got, bytes) else got if isinstance(got, str) else ""
    return bool(name) and name in [slug(line) for line in here.split("\n")]


def first_comes_first():
    """Stops somebody who wants an island for the game when their first one isn't finished and handed in yet, and says what's missing.
    Everybody else gets their nickname back, because the new island has it in it too."""
    if with_git():
        run("fetch", "-q", "--prune", "origin")
    name = my_first()
    here = bool(name)
    if not here:
        # it's on a branch of its own, so it isn't in the folder when somebody works on another island
        name = kept_first().get("name") or slug(ask("  What's the nickname on your first island? Press enter if you don't have one yet: "))
    if is_open(name):
        return name
    if here:
        missing = what_is_missing(name)
        if missing:
            raise SystemExit("  You can make an island for the game when your lighthouse is finished. %s\n  Type  list  to see all eight things." % missing)
    there_now = handed_in(name) if name else False
    if there_now or there_now is None and here:
        return name
    raise SystemExit("  Your lighthouse is finished, and now it only has to get on GitHub. Type  hand in  first, and then  new  works." if here else
                     "  Everybody builds the lighthouse before they make an island for the game. Type  first  to start yours, or to get it on this computer.")


def what_is_missing(name):
    """The sentence about what doesn't work yet in somebody's lighthouse, or an empty string."""
    now = steps.check(os.path.join(REPO, "first", name))
    return steps.missing(dict(now, works=steps.since(now["works"], kept_first().get("works") if my_first() == name else None)))


def without_code(name):
    """first/<name> with the map and the pictures of the lighthouse in it, and nothing in its two python files."""
    lighthouse, folder = os.path.join(REPO, "template", "lighthouse"), os.path.join(REPO, "first", name)
    shutil.copytree(lighthouse, folder, ignore=shutil.ignore_patterns("*.py", "__pycache__"), dirs_exist_ok=True)
    for file in ("island.py", "lighthouse.py"):
        write(os.path.join(folder, file), b"")
    with open(os.path.join(lighthouse, "island.json"), encoding="utf-8") as f:
        info = json.load(f)
    title = name.replace("-", " ").title()
    info.update(name=title + "'s Lighthouse" if len(title) <= 17 else title[:30], owner=name)
    write(os.path.join(folder, "island.json"), (json.dumps(info, indent=2) + "\n").encode("utf-8"))
    say("  Your island is in the folder first/%s. The map and the pictures are in it already, and you write the code.\n"
        "  Play the finished one first, and then open %s, because it says how to start." % (name, steps.PAGE))


# ---- getting it here, or making it ------------------------------------------------------------

def new_branch(name, at, fill, sure=False):
    """`fill` puts the first things in the folder when it's a new one, and `sure` is for when nobody has to ask whose it is."""
    git("fetch", "-q", "--prune", "origin")
    here, theirs, on = "refs/heads/" + name, "origin/" + name, branch_here()
    if on != name and (there(here) or there(theirs)):
        if not there(here):
            if version(theirs, at) is None:
                raise SystemExit("  Something else on GitHub is called %s, so pick another name." % name)
            sure or is_yours(at)
        if is_here(on):
            save(on, "before going to %s" % name)
        if git("switch", "-q", name) is None:
            raise SystemExit("  You changed something that is different on your branch %s. Type  %s  and then try again." % (name, typed("get the newest")))
        say("  you're on your own branch, called %s" % name)
    elif on is None:
        git("merge", "-q", "--ff-only", MAIN)
        if version(MAIN, at) and mine() != name:
            sure or is_yours(at)
    elif on != name:
        own_branch(name)
    if branch_here() == name:
        for ref in (theirs, MAIN):
            bring_in(ref, name)
    if not is_here(name):
        fill(name)
        # whatever somebody wrote in the starter came along, so the starter goes back to how it was
        if at.startswith("islands/") and git("checkout", "-q", MAIN, "--", "template/starter") is None:
            git("checkout", "-q", "--", "template/starter")
    if not branch_here():
        say("  and you're on your own branch now, called %s" % own_branch(name))


def new_folder(name, at, fill, sure=False):
    folder = os.path.join(REPO, *at.split("/"))
    # it was handed in on another computer, or on this one before the folder got lost, and after a merge the branch can be gone
    branch = None if is_here(name) and changed(at) else next((b for b in (name, "main") if web("/tree/%s/%s" % (b, at), "HEAD")), None)
    if branch:
        if mine() != name:
            sure or is_yours(at)
        got = web("/archive/refs/heads/%s.zip" % branch)
        if not got:
            raise SystemExit("  Your island is on GitHub, but it didn't get here. Check that you're online and try again.")
        shutil.rmtree(folder, ignore_errors=True)
        with zipfile.ZipFile(io.BytesIO(got)) as z:
            for f in z.namelist():
                if "/%s/" % at in f and ".." not in f and not f.endswith("/"):
                    write(os.path.join(folder, *f.split("/%s/" % at, 1)[1].split("/")), z.read(f))
        say("  got %s from GitHub, the way it was handed in" % at)
    elif is_here(name) and mine() != name:
        # it came with the download, so somebody made it
        sure or is_yours(at)
    if not is_here(name):
        fill(name)


# ---- handing in ---------------------------------------------------------------------------------

def check(folder):
    """Everything that has to be right before an island can go on GitHub, as a list of mistakes."""
    found = errors.in_the_code(folder) + list(errors.out_of_order(folder)) + errors.in_the_json(folder, manifest.faults(folder))
    if found:
        return found
    at = manifest.called(folder)
    for file in manifest.walk(folder):
        if not FITS.fullmatch(file):
            found.append({"say": "%s/%s can't be in an island. An island is island.json, paint.txt, .py files and the folders art, map and pictures, "
                                 "so move it out of there." % (at, file), "code": "", "link": "%s/%s" % (at, file)})
    found = found or play_through(folder)
    if found or at.startswith("first/"):
        return found
    say("  now four people who don't look at the screen try to win it, and that can take a minute")
    return without_looking(folder)


def without_looking(folder, within=60):
    """Who gets a star in one of the games without ever looking at the screen. tools/lazy.py has the four players who try it.
    After a minute they stop, and GitHub plays all of it when somebody hands in."""
    over, last = 0, ""
    with subprocess.Popen([sys.executable, "-B", os.path.join(REPO, "tools", "lazy.py"), folder, "--say", "--within", str(within)], cwd=REPO,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace") as them:
        # the round somebody is in still gets its end, but not for longer than this
        clock = threading.Timer(within + 90, them.kill)
        clock.start()
        for line in them.stdout:
            last = line.strip() or last
            year = re.fullmatch(r"(year \d) of (\d)", line.strip())
            if year:
                over += 1
                say("  %s is over%s" % (year[1], ", %d to go" % (int(year[2]) - over) if over < int(year[2]) else ""))
        clock.cancel()
    try:
        got = json.loads(last)
    except ValueError:
        got = {"say": [], "played": 0, "left": 1}
    if got["left"] and not got["say"]:
        say("  Your computer is busy right now, so %s. GitHub plays all of them when you hand it in." % (
            "they only got through %d of %d rounds, and nobody got a star in those" % (got["played"], got["played"] + got["left"]) if got["played"] else "nobody got through a round"))
    return got["say"]


def how_it_sounds(folder):
    """The lines that nobody at school would say, or None when there was no time to find out. tools/talk.py listens to everybody on the island."""
    try:
        got = subprocess.run([sys.executable, "-B", os.path.join(REPO, "tools", "talk.py"), folder, "--say"], cwd=REPO,
                             capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=60)
        return sorted(json.loads(got.stdout.strip().split("\n")[-1]), key=from_the_top)
    except (subprocess.TimeoutExpired, ValueError):
        return None


def from_the_top(found):
    """Where a mistake is in the folder, so somebody can go through a file from its first line to its last."""
    file, _, line = found["link"].rpartition(":")
    return (file, int(line)) if line.isdigit() else (found["link"], 0)


def play_through(folder):
    """What goes wrong when a pretend player goes through all four years. It gets a python of its own, in case it never ends."""
    try:
        got = subprocess.run([sys.executable, "-B", os.path.join(REPO, "tools", "play_through.py"), folder], cwd=REPO,
                             capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=60)
    except subprocess.TimeoutExpired:
        return [errors.crash(folder, "start", "never finished importing")]
    try:
        return json.loads(got.stdout.strip().split("\n")[-1])
    except ValueError:
        # the pretend player broke, which says nothing about the island
        return []


def looking_at(at, folder):
    """The first line of check and hand in. A class only has as many years as people can take it."""
    isle = manifest.read(folder)
    say("  looking at %s%s" % (at, {1: "", 2: ", both years of it", 3: ", all three years of it"}.get(manifest.years(isle.folder, isle.said), ", all four years of it")))


def names_from_mapvis(at, folder):
    """The pictures have their names from MAPVIS, so nobody writes those a second time."""
    trouble = mapvis.paint(folder) if at.startswith("islands/") else ""
    if trouble:
        say(trouble)


def told(found):
    for e in found:
        say("\n%s\n  %s%s" % (e["link"], e["say"], "\n      " + e["code"] if e["code"] else ""))
    return "that" if len(found) == 1 else "those %d things" % len(found)


def by_the_way(folder, all_of_it=False):
    """Nothing in here is broken, so it comes last and stops nobody: sentences that aren't there yet, years that nobody gets to see, and lines that nobody at school would say."""
    for e in errors.unwritten(folder):
        say("\n%s\n  %s\n  That's okay while you're still building, but the check on GitHub stays red until all of it is there." % (e["link"], e["say"]))
    more = errors.too_many_years(folder, manifest.read(folder))
    if more:
        say("\n  " + more)
    lines = how_it_sounds(folder)
    if lines:
        say("\n  Read %s out loud when you have time, because nobody at school talks like that." % ("this one" if len(lines) == 1 else "these"))
    elif lines == [] and all_of_it:
        say("  Everybody on it talks like people at school do.")
    lines = lines or []
    most = len(lines) if all_of_it else MOST_LINES
    for e in lines[:most]:
        say(("\n%s\n  %s\n      %s" % (e["link"], e["say"], e["line"])).rstrip())
    if len(lines) > most:
        say("\n  There are %d more. Type  check  to see all of them." % (len(lines) - most))


def look_over(name=None):
    """Says what's wrong with somebody's island the way hand in does, and nothing goes to GitHub. True when it could be handed in."""
    name = name or mine()
    if not is_own(name):
        raise SystemExit("  There's no island of your own here yet. Type  %s  to start one." % ("new" if kept_first().get("name") else "first"))
    at = at_of(name)
    first, folder = at.startswith("first/"), os.path.join(REPO, *at.split("/"))
    looking_at(at, folder)
    names_from_mapvis(at, folder)
    found = check(folder)
    fix = told(found)
    missing = first and not found and what_is_missing(name)
    if found:
        say("\n  Fix %s and type  check  again." % fix)
    else:
        say("  Nothing is wrong with it. %s" % (missing or "When you like it, type  hand in ."))
    if not first:
        by_the_way(folder, all_of_it=True)
    return not found and not missing


def hand_in(name=None, anyway=False):
    """Looks for mistakes, and when there are none it puts the island on GitHub. True when it's there."""
    name = name or mine()
    if name in (None, "starter"):
        say("  An island needs a name before you can hand it in.")
        name = new_island()
    if not is_own(name):
        raise SystemExit("  %s" % ("%s isn't yours, and you can only hand in your own island." % at_of(name) if is_here(name) else "There's no island called %s here." % name))
    at = at_of(name)
    first, folder = at.startswith("first/"), os.path.join(REPO, *at.split("/"))
    if untouched(name):
        say("  You haven't changed anything in %s yet, so there's nothing to hand in." % at)
        return False
    missing = first and not anyway and what_is_missing(name)
    if missing:
        say("  Your lighthouse isn't finished yet. %s\n  If you're stuck, type  %s  and we'll look at it with you." % (missing, typed("hand in anyway")))
        return False
    looking_at(at, folder)
    names_from_mapvis(at, folder)
    found = [] if anyway else check(folder)
    fix = told(found)
    if found:
        say("\n  Fix %s and hand it in again. If you're stuck, type  %s  and we'll look at it with you." % (fix, typed("hand in anyway")))
        return False
    remember(name)
    went = (hand_in_with_git if with_git() else hand_in_by_hand)(name)
    if went and first and not anyway:
        say("  Your lighthouse is finished. Show it to somebody who runs the club, let them play it and tell them your own rule. After that you can make an island for the game." if NEXT else
            "  In a minute there's a comment on that page with a link that plays your lighthouse, and you can send it to anybody. "
            "Next comes an island for the game. Pick a gray place on the ocean in MAPVIS and answer the questions about it, and when your idea has a yes, type  new  here.")
    if went and not first and not anyway:
        by_the_way(folder)
    return went


def hand_in_with_git(name):
    at, again = at_of(name), "hand in again"
    online, said = run("fetch", "-q", "--prune", "origin")
    branch = own_branch(name)
    if save(name, lambda: ask("  What's new in it? Write one sentence: ") or "worked on %s" % at) is None:
        say("  Git couldn't save your folder. Try it again, and show this to one of us if it doesn't work.")
        return False
    trouble = None if online else why(said, again) + " Your work is saved on this computer until then."
    trouble = trouble or bring_in("origin/" + branch, name)
    if not trouble and version(MAIN, at) != version(git("merge-base", "HEAD", MAIN) or MAIN, at):
        trouble = bring_in(MAIN, name)
    if trouble:
        say("  " + trouble)
        return False
    before = git("rev-parse", "-q", "--verify", "origin/" + branch)
    same = before and before == git("rev-parse", "HEAD")
    worked, said = run("push", "-q", "-u", "origin", "HEAD:refs/heads/" + branch)
    if not worked:
        say("  %s Your work is saved on this computer until then." % why(said, again))
        return False
    others = (git("diff", "--name-only", "HEAD", "--", ".", ":!" + at) or "").split("\n")
    if others != [""]:
        say("  You also changed %s. That stays on this computer, because you only hand in your own folder." % errors.listed(others))
    if NEXT:
        say("  %s is on GitHub now, on a branch of its own that's called %s." % (at, branch))
        return True
    say("  %s, and a page just opened. If it has a green button that says Create pull request, press it.%s" % (
        "Everything in %s is on GitHub already" % at if same else "%s is on GitHub now" % at,
        " If it doesn't, it's in the pull request you already have." if before else ""))
    show("%s/compare/main...%s?expand=1" % (HOME, branch))
    return True


def hand_in_by_hand(name):
    at = at_of(name)
    if NEXT:
        say("  There's no Git on this computer, so %s is only here. Put a copy of that folder into your Google Drive if you want to keep it." % at)
        return True
    before = web("/tree/%s/%s" % (name, at), "HEAD")
    if before is None:
        say("  GitHub doesn't answer. Check that you're online, and then hand in again. Your work is safe in %s." % at)
        return False
    folder = os.path.join(REPO, *at.split("/"))
    shutil.rmtree(os.path.join(folder, "__pycache__"), ignore_errors=True)
    say("  Everything in %s looks good. Now two windows open, a page on GitHub and one with your folder in it." % at)
    say("    1. Drag the folder %s onto the page. If GitHub asks you to sign in, do that first." % name)
    if before:
        say("    2. Press the green button at the bottom.")
        say("  If GitHub shows a button that says Compare & pull request after that, press it. If it doesn't, it's in the pull request you already have.")
    else:
        say("    2. At the bottom pick Create a new branch, type %s as its name and press the green button." % name)
        say("  On the next page press the green button that says Create pull request, and you're done.")
    ask("  Press enter to open them. ")
    show("%s/upload/%s/%s" % (HOME, name if before else "main", at.split("/")[0]))
    if opens:
        # the browser takes a moment, and the folder has to end up on top of it
        time.sleep(2)
    point_at(folder)
    return True


# ---- getting the newest ---------------------------------------------------------------------------

def news():
    """One sentence for when there's probably something newer. Nobody asks GitHub for that, so it's only what this folder knows."""
    if with_git():
        return "there's something new on GitHub, so type  get the newest  when you want it" if git("rev-list", "-1", "HEAD.." + MAIN) else None
    try:
        with open(os.path.join(REPO, CAME), encoding="utf-8") as f:
            made = datetime.date.fromisoformat(json.load(f)["made"])
    except (OSError, ValueError, KeyError):
        return "type  get the newest  here to see what's new in this folder"
    if (datetime.date.today() - made).days < 14:
        return None
    return "this folder is from %s %d, so type  get the newest  to see what's new" % (made.strftime("%B"), made.day)


def newest():
    """Gets everything new from GitHub. The folder of somebody's own island stays the way it is."""
    before, words, had = islands(), errors.our_words(), stands_at()
    if not (newest_with_git if with_git() else newest_download)():
        return False
    new, learned = sorted(islands() - before), new_words(words, errors.our_words())
    if had and had == stands_at() and not new and not learned:
        say("  Nothing is new since the last time, so you had the newest already.")
        return True
    say("  You have the newest now.%s" % (" There's a new island in it, %s." % new[0] if len(new) == 1 else
                                          " There are new islands in it: %s." % a_few(new) if new else ""))
    if learned:
        say("  New in Python: %s. docs/VOCABULARY.md has all of it." % a_few(learned, 6))
    return True


def stands_at():
    """What this folder has from GitHub so far, to see if anything came."""
    return git("merge-base", "HEAD", MAIN) if with_git() else came()


def a_few(names, most=4):
    return errors.listed(names if len(names) <= most + 1 else names[:most] + ["%d more" % (len(names) - most)])


def new_words(before, now):
    """What somebody can write that this folder didn't know before, like ["ghost()", "person() with does and pace"]."""
    return ["%s()" % name for name in now if name not in before] + [
        "%s() with %s" % (name, errors.listed(more)) for name in now if name in before for more in [[w for w in now[name] if w not in before[name]]] if more]


def islands():
    return {"%s/%s" % (root, name) for root in OWN + ("games", "examples")
            for name in (os.listdir(os.path.join(REPO, root)) if os.path.isdir(os.path.join(REPO, root)) else ()) if is_here(name, (root,))}


def newest_with_git():
    worked, said = run("fetch", "-q", "--prune", "origin")
    if not worked:
        say("  " + why(said, "try again"))
        return False
    name = mine()
    name = name if is_own(name) else None
    if name:
        branch = own_branch(name)
        save(name, "before getting the newest")
    trouble = (name and bring_in("origin/" + branch, name, True)) or bring_in(MAIN, name, True)
    if trouble:
        say("  " + trouble)
    return not trouble


def sha(what):
    """The same name Git has for a file."""
    return hashlib.sha1(b"blob %d\0" % len(what) + what).hexdigest()


def came():
    """What was in the download this folder is from, as {file: sha}. Empty when it's from before there was a list."""
    try:
        with open(os.path.join(REPO, CAME), encoding="utf-8") as f:
            return json.load(f)["files"]
    except (OSError, ValueError, KeyError):
        return {}


def made_from():
    """The commit this download was made from. Older ones don't say."""
    try:
        with open(os.path.join(REPO, CAME), encoding="utf-8") as f:
            return json.load(f).get("commit") or ""
    except (OSError, ValueError):
        return ""


def newest_is():
    """The commit the newest download was made from, or an empty string when GitHub doesn't say."""
    said = web(NEWEST, at=DOWNLOADS, seconds=6)
    return said.decode("utf-8", "replace").strip() if isinstance(said, bytes) else ""


def changed(at):
    """If anything in a folder is different from how it came."""
    here, was = {}, {f: s for f, s in came().items() if f.startswith(at + "/")}
    folder = os.path.join(REPO, *at.split("/"))
    for file in manifest.walk(folder) if os.path.isdir(folder) else ():
        with open(os.path.join(folder, *file.split("/")), "rb") as f:
            here["%s/%s" % (at, file)] = sha(f.read())
    return here != was


def newest_download():
    if made_from() and newest_is() == made_from():
        return True
    say("  getting the newest download, which takes a minute")
    got = web(ZIP, at=DOWNLOADS)
    if not got:
        say("  GitHub doesn't answer. Check that you're online and try again.")
        return False
    with zipfile.ZipFile(io.BytesIO(got)) as z:
        new = {f: z.read(f) for f in z.namelist() if not f.endswith("/") and ".." not in f and not f.startswith(("/", "python/"))
               and not ("/" in f and os.path.basename(f) in button.NAMES)}
    was = came()
    # a folder of somebody's own that has something new in it is theirs, and the starter is nobody's
    theirs = tuple("%s/%s/" % (root, n) for root in OWN for n in (os.listdir(os.path.join(REPO, root)) if os.path.isdir(os.path.join(REPO, root)) else ())
                   if is_own(n) and changed("%s/%s" % (root, n)))
    kept = []
    for file, what in new.items():
        path = os.path.join(REPO, *file.split("/"))
        if file == CAME or file.startswith(theirs):
            continue
        if os.path.isfile(path):
            with open(path, "rb") as f:
                now = f.read()
            if now == what:
                continue
            if sha(now) != was.get(file):
                kept.append(keep(file))
        write(path, what)
    tell_kept(kept)
    for file, before in was.items():
        path = os.path.join(REPO, *file.split("/"))
        if file not in new and not file.startswith(theirs) and os.path.isfile(path):
            with open(path, "rb") as f:
                same = sha(f.read()) == before
            if same:
                os.remove(path)
                if not os.listdir(os.path.dirname(path)):
                    os.rmdir(os.path.dirname(path))
    for folder in theirs:
        if any(f.startswith(folder) and sha(what) != sha_here(f) for f, what in new.items()):
            say("  %s is different on GitHub, and yours is still the way it was" % folder.rstrip("/"))
    if CAME in new:
        # last, so when this stops halfway the next time does all of it again
        write(os.path.join(REPO, CAME), new[CAME])
    return True


def sha_here(file):
    try:
        with open(os.path.join(REPO, *file.split("/")), "rb") as f:
            return sha(f.read())
    except OSError:
        return None
