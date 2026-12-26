"""Looking at the islands people handed in, and saying yes to them or what's still missing.

    review     shows which islands are waiting, and opens them in your game one after the other

An island opens next to its host, with its map from MAPVIS. A yes puts it on main together with that map and its pictures, and
anything else you write goes to whoever made it as a comment. They read it on GitHub and in their terminal the next time they play.

Nothing in here ever runs a student's code with the Python on this computer. The files only get read, and the code runs in the game
in the browser. If it works in all four years is what the checks on GitHub find out. The island is in a folder that Git doesn't look
at, so your own work stays the way it is.
"""
import datetime
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.request
from types import SimpleNamespace

from tools import errors, github, manifest, mapvis

# what the terminal calls the people who write comments, by their account on GitHub
WHO = {"ashwath-polali": "Ash"}
# the checks a pull request needs before it's finished, by the names of the jobs in .github/workflows
NEEDS = ("check", "scope")
FIELDS = "number,author,createdAt,updatedAt,headRefName,headRefOid,isCrossRepository,isDraft,files,statusCheckRollup,comments,url"
# the first line of a comment from here. Nobody sees it on GitHub, and it says which island it's about and which version of it
MARK = re.compile(r"<!-- review (\S+) ([0-9a-f]{40}) -->")

# the island that's being looked at right now, as {name: its folder}. It isn't in any of the folders play.py knows
here = {}


class Done(Exception):
    """Somebody typed stop."""


def say(text):
    github.say(text)


def ask():
    """What somebody types next, and stop ends the whole thing."""
    try:
        said = input("  > ").strip()
    except (EOFError, OSError, RuntimeError):
        raise Done from None
    if said.lower().strip(".!") in github.STOP:
        raise Done
    return said


# ---- GitHub --------------------------------------------------------------------------------------

def gh(*words, text=None, at=None):
    """A command of the program gh, as (if it worked, what it said). It says None when there's no gh on this computer."""
    program = shutil.which("gh")
    if not program:
        return False, None
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1", NO_COLOR="1")
    where = ("--repo", re.sub(r"^https?://(github\.com/)?", "", at or github.HOME))
    try:
        got = subprocess.run((program,) + words + where, input=text or "", capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False, "GitHub took too long"
    return got.returncode == 0, (got.stdout if got.returncode == 0 else got.stderr + got.stdout).strip()


def no_gh(said):
    """What to do when gh doesn't work."""
    if said is None:
        say("  This needs the program gh, and it isn't on this computer. You get it at https://cli.github.com, and then you type  gh auth login  once.")
    elif re.search(r"gh auth|not logged|authentication|HTTP 401", said, re.I):
        say("  gh doesn't know who you are on GitHub yet. Type  gh auth login  in another terminal, and then  review  again.")
    else:
        say("  GitHub doesn't answer. All it said was: %s" % (said.split("\n")[-1] or "nothing"))
    say("  You can look at what's waiting on this page too:")
    github.show(github.HOME + "/pulls")


def handed_in():
    """Every pull request that's open, with the oldest one first, or None when GitHub doesn't say."""
    worked, said = gh("pr", "list", "--state", "open", "--base", "main", "--limit", "100", "--json", FIELDS)
    if not worked:
        return no_gh(said)
    out = [about(p) for p in json.loads(said or "[]") if not p.get("isDraft")]
    return sorted(out, key=lambda p: p.since)


def about(p):
    """What this needs to know about a pull request."""
    comments, sha = p.get("comments") or [], p["headRefOid"]
    # anybody can write that line, so it only counts from somebody who can say yes too
    marks = [m for m in (MARK.search(c.get("body") or "") for c in comments if one_of_us((c.get("author") or {}).get("login"), c.get("authorAssociation"))) if m]
    first = [c.get("body") or "" for c in comments if (c.get("body") or "").startswith("<!-- play-link -->")]
    at = islands_in([f["path"] for f in p.get("files") or []])
    return SimpleNamespace(
        number=p["number"], who=re.sub(r"[^\w-]", "", (p.get("author") or {}).get("login") or "somebody"), sha=sha, branch=p["headRefName"], fork=p.get("isCrossRepository"),
        url=p["url"], at=at[0] if at else None, checks=checks(p.get("statusCheckRollup") or []), answered=bool(marks) and marks[-1].group(2) == sha,
        # when it came back with something new in it, that's what is waiting since then
        since=p["updatedAt"] if marks else p["createdAt"], heads_up=re.findall(r"^Heads up: (.+)$", "\n".join(first), re.M), wrong=[], folder=None)


def one_of_us(login, what):
    """If somebody runs the club. GitHub says what they are in this repo."""
    return (login or "").lower() in WHO or what in ("OWNER", "MEMBER", "COLLABORATOR")


def islands_in(files):
    """The folders of islands these files are in."""
    return sorted({m.group(0) for m in (re.match(r"(first|islands)/[a-z0-9]+(-[a-z0-9]+)*(?=/)", f) for f in files) if m})


def checks(all_of_them):
    """How the checks on GitHub went: "passed", "running", "failed" or "none"."""
    did = {}
    for c in all_of_them:
        # there are two kinds of them, and each one calls it something else
        word = (c.get("conclusion") or c.get("state") or c.get("status") or "").upper()
        did[c.get("name") or c.get("context")] = word
    if any(w in ("FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE") for w in did.values()):
        return "failed"
    if any(w not in ("SUCCESS", "NEUTRAL", "SKIPPED") for w in did.values()):
        return "running"
    return "passed" if all(did.get(n) == "SUCCESS" for n in NEEDS) else "none"


CHECKS = {"passed": "the checks passed", "running": "the checks are still running", "failed": "the checks found a mistake", "none": "nothing has checked it yet"}


def since(when, today=None):
    """A time from GitHub in the words somebody would use."""
    day = datetime.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone().date()
    ago = ((today or datetime.date.today()) - day).days
    return "today" if ago < 1 else "yesterday" if ago == 1 else day.strftime("%A") if ago < 7 else "%s %d" % (day.strftime("%B"), day.day)


# ---- the files of a pull request -----------------------------------------------------------------

def bring(prs):
    """Gets all of them from GitHub in one go, so each one opens right away. None when that worked, or what Git said."""
    refs = ["+refs/pull/%d/head:refs/review/%d" % (p.number, p.number) for p in prs]
    worked, said = github.run("fetch", "-q", "--no-tags", "origin", "+refs/heads/main:refs/remotes/" + github.MAIN, *refs)
    return None if worked else said


def newest_of(pr):
    return github.git("rev-parse", "-q", "--verify", "refs/review/%d" % pr.number)


def map_of(pr):
    """What its island.json calls its map in MAPVIS, or None."""
    try:
        said = json.loads(github.git("show", "%s:%s/island.json" % (pr.sha, pr.at)) or "")
    except ValueError:
        return None
    return said["map"] if isinstance(said, dict) and isinstance(said.get("map"), str) else None


def changes(pr):
    """Every file the pull request changes, as {name: what kind it is}. That comes from Git, because GitHub's own list stops after a while."""
    base = github.git("merge-base", github.MAIN, pr.sha)
    out = (github.git("diff", "--raw", "-z", "--no-renames", base, pr.sha) or "").strip("\0").split("\0") if base else []
    return {name: about_it.split()[1] for about_it, name in zip(out[::2], out[1::2])}


def files_of(pr):
    """Every file in the island's folder, as {name: Git's number for it}."""
    out = {}
    for line in (github.git("ls-tree", "-r", "-z", pr.sha, "--", pr.at + "/") or "").split("\0"):
        kind, _, name = line.partition("\t")
        if kind.startswith("100") and github.FITS.fullmatch(name[len(pr.at) + 1:]):
            out[name[len(pr.at) + 1:]] = kind.split()[2]
    return out


def look(pr):
    """What's in the pull request, and in pr.wrong why nobody can say yes to it."""
    changed = changes(pr)
    folders = islands_in(changed)
    pr.at, pr.wrong = folders[0] if folders else None, []
    if not folders:
        pr.wrong.append("There's no island in it.")
    if len(folders) > 1:
        pr.wrong.append("There are %d islands in it, %s, and a pull request can only have one." % (len(folders), errors.listed(folders)))
    outside = [f for f in changed if islands_in([f]) == []]
    if outside and folders:
        pr.wrong.append("It also changes %s, and somebody can only change their own island." % some(outside))
    odd = [f for f, kind in changed.items() if f not in outside and (not github.FITS.fullmatch(f.split("/", 2)[2]) or kind in ("120000", "160000"))]
    if odd:
        pr.wrong.append("There's something in it that can't be in an island: %s." % some(odd))
    if folders and not {"island.json", "island.py"} <= set(files_of(pr)):
        pr.wrong.append("There's no island.json or no island.py in %s, so there's nothing to play." % pr.at)
        pr.at = None


def some(names):
    # a file can be called anything, so what isn't a normal letter doesn't get to the terminal
    clean = [re.sub(r"[^\w./ -]", "?", n)[:80] for n in names]
    return errors.listed(clean if len(clean) < 4 else clean[:3] + ["%d more" % (len(clean) - 3)])


def put_down(pr):
    """Writes the island's files into a folder next to Git's own, exactly the way they were handed in."""
    files = files_of(pr)
    got = subprocess.run(["git", "cat-file", "--batch"], input="\n".join(files.values()).encode("ascii"), cwd=github.REPO, capture_output=True, timeout=120).stdout
    pr.folder, start = os.path.join(place(), "%d-%s" % (pr.number, pr.sha[:7]), *pr.at.split("/")), 0
    shutil.rmtree(pr.folder, ignore_errors=True)
    for name in files:
        line = got.index(b"\n", start)
        size = int(got[start:line].split()[2])
        github.write(os.path.join(pr.folder, *name.split("/")), got[line + 1:line + 1 + size])
        start = line + size + 2


def place():
    return os.path.join(github.git("rev-parse", "--absolute-git-dir"), "review")


# ---- a yes ---------------------------------------------------------------------------------------

def same_map(pr, slug):
    """The other islands on main with that map from MAPVIS."""
    found = github.git("grep", "-l", "-E", r'"map"[[:space:]]*:[[:space:]]*"%s"' % re.escape(slug), github.MAIN, "--", "first", "islands") or ""
    return [f for f in (line.split(":", 1)[1].rsplit("/", 1)[0] for line in found.split("\n") if line.endswith("/island.json")) if f != pr.at]


def why_not(pr, came, anyway):
    """The sentence that says why this can't be a yes, or None. With anyway only the things count that can't be fixed later."""
    if pr.wrong:
        return "You can't say yes to this one. " + " ".join(pr.wrong)
    also = same_map(pr, came.slug) if came.slug else []
    if also:
        return "You can't say yes to this one, because %s has the map %s too, and every island needs its own." % (errors.listed(also), came.slug)
    if anyway:
        return None
    if pr.checks != "passed":
        return "%s. If you want it in anyway, type  yes anyway ." % CHECKS[pr.checks].capitalize()
    if came.slug and (not came.said or came.how == "kept"):
        first = {"connect": "Type  connect  first", "silent": "Try again in a minute", "kept": "Try again in a minute"}.get(came.how, "You can write that to %s" % pr.who)
        return "The map isn't here, because %s. %s, or type  yes anyway , and then the island goes in without a new map." % (mapvis.why(came), first)
    return None


def tree_with_map(tree, pr, came):
    """The files of a commit, with the map and the pictures from MAPVIS in the island's folder. That's exactly what the game showed."""
    new = {n: at for n, at in mapvis.together(pr.folder, came.said).items() if n in mapvis.files(came.said)}
    parts = [pr.at + "/map"] + ([pr.at + "/pictures"] if any(n.startswith("pictures/") for n in new) else [])
    with tempfile.TemporaryDirectory() as temp:
        for name, at in new.items():
            with open(at, "rb") as f:
                github.write(os.path.join(temp, "all", *pr.at.split("/"), *name.split("/")), f.read())
        github.write(os.path.join(temp, "all", *pr.at.split("/"), "map", "map.json"), mapvis.map_json(pr.folder, came.said))
        index = {"GIT_INDEX_FILE": os.path.join(temp, "index")}
        there = ("-C", os.path.join(temp, "all"), "--git-dir=" + github.git("rev-parse", "--absolute-git-dir"), "--work-tree=.", "-c", "core.autocrlf=false")
        for step in (("read-tree", tree), there + ("rm", "-r", "-f", "-q", "--cached", "--ignore-unmatch", "--") + tuple(parts),
                     there + ("add", "-f", "--ignore-removal", "--", pr.at)):
            worked, said = github.run(*step, **index)
            if not worked:
                raise OSError(said)
        return github.git("write-tree", **index)


def merged(pr, came):
    """The commit that goes on main, as (commit, None) or (None, why there is none)."""
    worked, said = github.run("merge-tree", "--write-tree", "--no-messages", github.MAIN, pr.sha)
    tree = said.split("\n")[0].strip()
    if not worked:
        if re.fullmatch(r"[0-9a-f]{40,64}", tree):
            return None, ("Somebody changed the same lines of %s on main, so Git can't put the two together. If %s types  get the newest  and hands it in again, it works."
                          % (pr.at, pr.who))
        return None, "Git couldn't put it together. All it said was: %s" % said.split("\n")[0]
    if came.said:
        tree = tree_with_map(tree, pr, came)
    return github.git("commit-tree", tree, "-p", github.MAIN, "-p", pr.sha, "-m", "Merge pull request #%d, %s%s" % (
        pr.number, pr.at, " with its map from MAPVIS" if came.said else ""), **github.somebody("review")), None


def put_in(pr, came):
    """Puts the island on main. None when it's there, or the sentence that says why it isn't."""
    for _ in range(3):
        commit, trouble = merged(pr, came)
        if not commit:
            return trouble or "Git couldn't make the commit for it. Try it once more."
        worked, said = github.run("push", "-q", "origin", "%s:refs/heads/main" % commit)
        if worked:
            return None
        if re.search(r"protected branch|GH006|GH013|rule violations", said):
            return through_the_button(pr, commit)
        if not re.search(r"\[rejected\]|fetch first|non-fast-forward", said):
            return github.why(said, "type yes again")
        # something else got on main a moment ago, so this one goes on top of that
        bring([pr])
    return "Main keeps changing right now, so try it again in a minute."


def through_the_button(pr, commit):
    """When nobody may push to main, the map goes onto the branch of the pull request and GitHub merges it, like the button does."""
    if commit and not pr.fork and github.run("push", "-q", "origin", "%s:refs/heads/%s" % (commit, pr.branch))[0]:
        for _ in range(4):
            worked, said = gh("pr", "merge", str(pr.number), "--merge", "--match-head-commit", commit)
            if worked:
                return None
            # GitHub takes a moment until it knows about the commit that just got there
            time.sleep(2)
        return "The map is in the pull request now, but GitHub didn't merge it. All it said was: %s. You can press the button on %s ." % (said.split("\n")[-1], pr.url)
    return "GitHub doesn't let you put anything on main from here, so press the button on %s ." % pr.url


# ---- what the terminal says -------------------------------------------------------------------------

def table(rows):
    """Prints them below each other. A line in here never gets cut in two."""
    wide = [max(len(r[i]) for r in rows) for i in range(4)]
    for r in rows:
        print("  %s  %s" % (r[0].rjust(wide[0]), "   ".join([r[i].ljust(wide[i]) for i in (1, 2, 3)] + [r[4]])), flush=True)
    print(flush=True)


class Round:
    """One time somebody types review: who's waiting, the island that's open, and what they say about it."""

    def __init__(self, show, port):
        self.show, self.port, self.prs, self.now = show, port, [], None
        self.fetching, self.trouble, self.over, self.there = None, None, False, threading.Event()

    def go(self):
        if not github.with_git():
            say("  This only works in a folder that Git got from GitHub, and this one is the download. Here's the page with everything that's waiting:")
            return github.show(github.HOME + "/pulls")
        shutil.rmtree(place(), ignore_errors=True)
        if not self.get():
            return None
        pr = self.pick()
        while pr:
            pr = self.look_at(pr)
        return None

    def get(self):
        """Asks GitHub who's waiting and shows it."""
        say("  asking GitHub who's waiting")
        got = handed_in()
        if got is None:
            return False
        self.finish()
        self.prs, self.over, self.there = got, False, threading.Event()
        waiting = self.waiting()
        self.fetching = threading.Thread(target=self.fetch, daemon=True)
        self.fetching.start()
        if not waiting:
            say("  Nobody is waiting for you right now.")
            self.tell_answered()
            return bool(self.prs)
        say("  %s waiting for you.\n" % ("One island is" if len(waiting) == 1 else "%d islands are" % len(waiting)))
        table([(str(n), p.at or "no island in it", p.who, "since " + since(p.since), CHECKS[p.checks]) for n, p in enumerate(waiting, 1)])
        self.tell_answered()
        return True

    def tell_answered(self):
        done = [p for p in self.prs if p.answered]
        if done:
            say("  You wrote something about %s already, and %s when there's something new in %s."
                % (errors.listed([p.at or "#%d" % p.number for p in done]), "it comes back" if len(done) == 1 else "they come back", "it" if len(done) == 1 else "them"))

    def waiting(self):
        return [p for p in self.prs if not p.answered]

    def fetch(self):
        """Gets all of them from GitHub, and then their maps, so each one opens right away later."""
        try:
            self.trouble = bring(self.prs)
        finally:
            self.there.set()
        in_the_game = {manifest.wants(i["folder"], i["island"]).map for i in self.show.theirs}
        for slug in dict.fromkeys(map_of(p) for p in self.waiting() if p.at):
            if self.over or slug and slug not in in_the_game and not mapvis.ahead(slug):
                return

    def finish(self):
        """Nobody needs the maps that aren't here yet, but what just started has a moment to get done."""
        self.over = True
        if self.fetching:
            self.fetching.join(3)

    def pick(self):
        """Which one to open. Enter is the first one."""
        waiting = self.waiting()
        say("  Type a number to open one, or press enter for the first one." if len(waiting) > 1 else "  Press enter to open it." if waiting else
            "  Type the name of one to look at it again, or  stop .")
        while True:
            said = ask().lower().strip(".")
            if said == "connect":
                mapvis.connect(self.show, self.port)
                continue
            if not said and waiting:
                return waiting[0]
            if said.isdigit() and 0 < int(said) <= len(waiting):
                return waiting[int(said) - 1]
            found = [p for p in self.prs if said and p.at and said in (p.at, p.at.split("/")[1])] or [p for p in self.prs if said and p.at and said in p.at]
            if len(found) == 1:
                return found[0]
            say("  Type the number in front of the island you want to see, or  stop ." if waiting else "  Type the name of one of them, or  stop .")

    def next(self):
        """The one that's waiting after this one, or None when that was the last."""
        waiting = self.waiting()
        later = self.prs[self.prs.index(self.now) + 1:] if self.now in self.prs else []
        return next((p for p in later if p in waiting), None)

    # ---- one island ----

    def look_at(self, pr):
        """Opens one, and listens to what somebody says about it. What comes back is the next one to open."""
        self.now = pr
        self.there.wait()
        if self.trouble:
            say("  " + github.why(self.trouble, "type review again"))
            raise Done
        pr.sha = newest_of(pr) or pr.sha
        look(pr)
        if pr.at:
            try:
                put_down(pr)
                # a file that breaks the reader would break the game's page too, so that has to come out before it opens
                errors.in_the_code(pr.folder)
            except Exception as e:
                pr.wrong.append("This computer can't open it (%s)." % (str(e) or type(e).__name__)[:120])
                pr.at = None
        if pr.at:
            self.open()
        self.introduce()
        while True:
            said = ask()
            word = re.sub(r"[.!]+$", "", said.lower())
            year = re.fullmatch(r"(?:in )?(?:year )?([1-4])", word)
            if year and pr.at:
                self.open(year.group(1))
                say("  It's year %s now." % year.group(1))
            elif word in ("skip", "next"):
                return self.after("")
            elif word in ("list", "review"):
                return self.pick() if self.get() else None
            elif word == "connect":
                mapvis.connect(self.show, self.port)
            elif word in ("yes", "y", "yes anyway"):
                pr = self.yes(word == "yes anyway")
                if pr is not self.now or pr is None:
                    return pr
            elif " " not in word:
                say("  Type  yes  when it's good, or write a whole sentence about what's missing, so %s knows what to do." % pr.who if word else
                    "  Type  yes  when it's good, or write what's missing.")
            elif self.write(said):
                return self.after("  %s gets that on GitHub and in the terminal the next time they play." % pr.who)

    def introduce(self):
        pr = self.now
        if pr.at:
            say("  %s by %s is in your game, next to its host. %s." % (pr.at, pr.who, CHECKS[pr.checks].capitalize()))
        else:
            say("  #%d is from %s. You can only look at it on GitHub, at %s ." % (pr.number, pr.who, pr.url))
        needs = pr.at and pr.folder and manifest.still_needs(manifest.read(pr.folder, pr.at), "Its island.json")
        if needs:
            say("  " + needs)
        for sentence in pr.heads_up:
            say("  GitHub says: " + clean(sentence))
        if pr.wrong:
            say("  %s So you can't say yes to it, but you can write what has to change." % " ".join(pr.wrong))
        else:
            say("  Type  yes  when it's good, or write what's missing and press enter.")
        say("  You can also type %s skip ,  list  or  stop ." % (" year 2 , " if pr.at else ""))

    def open(self, year=None):
        """Puts the island in the game. The page that's open goes there by itself."""
        pr, show = self.now, self.show
        name = pr.at.split("/")[1]
        here.clear()
        here[name] = pr.folder
        with show.lock:
            # nobody has to read the same lines again when it's only another year
            said = (show.said_map, show.said_gray) if show.folder == pr.folder else (None, None)
            show.switch(name, year=year)
            show.said_map, show.said_gray = said
        show.state()

    def after(self, sentence):
        """What comes next. There's always a line about what just happened first."""
        if sentence:
            say(sentence)
        pr = self.next()
        if pr:
            say("")
        else:
            left = len([p for p in self.waiting() if p is not self.now])
            say("  That was the last one.%s" % (" %d still %s for you." % (left, "waits" if left == 1 else "wait") if left else ""))
        return pr

    def write(self, words):
        """Sends a comment, and somebody reads it over once before it's gone."""
        pr = self.now
        while True:
            say("  This goes to %s:\n    %s\n  Press enter to send it, write it again if you want to change it, or type  no ." % (pr.who, words))
            again = ask()
            if again.lower().strip(".!") in ("no", "n"):
                say("  Nothing went out. Type  yes  or write what's missing.")
                return False
            if again.lower().strip(".!") in ("", "yes", "y"):
                break
            words = again
        worked, said = gh("pr", "comment", str(pr.number), "--body-file", "-", text="<!-- review %s %s -->\n%s\n" % (pr.at or "#%d" % pr.number, pr.sha, words))
        if not worked:
            say("  GitHub didn't take it, so %s doesn't know yet. All it said was: %s" % (pr.who, (said or "nothing").split("\n")[-1]))
            return False
        pr.answered = True
        return True

    def yes(self, anyway):
        """Puts the island on main. What comes back is the one to go on with, and that's the same one when it isn't in."""
        pr, show = self.now, self.show
        # only what was in the game can go in
        came = show.came if pr.folder and show.folder == pr.folder else mapvis.NOTHING
        if pr.at and show.folder != pr.folder:
            say("  The game went to %s in the meantime, so here's %s again. Look at it once more." % (show.island, pr.at))
            self.open()
            return pr
        worked, said = gh("pr", "view", str(pr.number), "--json", "state,headRefOid,statusCheckRollup")
        if not worked:
            say("  GitHub doesn't answer, so nothing happened. Try it again in a minute.")
            return pr
        now = json.loads(said)
        if now["state"] != "OPEN":
            pr.answered = True
            return self.after("  Somebody %s this one on GitHub already." % ("merged" if now["state"] == "MERGED" else "closed"))
        trouble = bring([pr])
        if trouble:
            say("  " + github.why(trouble, "type yes again"))
            return pr
        pr.checks = checks(now.get("statusCheckRollup") or [])
        if newest_of(pr) != pr.sha:
            say("  %s handed in something newer while you were looking, so here's that one." % pr.who)
            return self.look_at(pr)
        why = why_not(pr, came, anyway)
        if why:
            say("  " + why)
            return pr
        say("  putting %s on main" % pr.at)
        trouble = put_in(pr, came)
        if trouble:
            say("  " + trouble)
            return pr
        pr.answered = True
        # the folder for a computer without Git has it a few minutes later, and when this doesn't work, the next morning
        gh("workflow", "run", "download.yml", at=github.DOWNLOADS)
        return self.after("  %s is on main now%s." % (pr.at, ", with its map and its pictures from MAPVIS" if came.said else ""))


def start(show, port):
    """What review in the terminal does."""
    own, one = (show.island, show.at, show.year), Round(show, port)
    try:
        one.go()
    except Done:
        pass
    one.finish()
    opened = bool(here)
    here.clear()
    if opened:
        with show.lock:
            show.switch(*own)
        say("  Your own island is back in the game.")


# ---- what somebody wrote about your island -------------------------------------------------------------

def clean(text):
    """Text from the internet without the signs that do something in a terminal."""
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]", " ", text)).strip()


def comments():
    """The newest comments on GitHub, or an empty list. Everybody at school shares the 60 questions GitHub answers in an hour, so nobody asks twice in ten minutes."""
    kept = os.path.join(mapvis.KEPT, "comments.json")
    was = mapvis.stored(kept)
    if was.get("from") == github.HOME and time.time() - was.get("at", 0) < 600:
        return was["comments"]
    got = github.web("/issues/comments?sort=created&direction=desc&per_page=100", at=github.api())
    try:
        got = [{"who": c["user"]["login"], "in": c.get("author_association"), "says": c["body"]} for c in json.loads(got) if MARK.match(c["body"] or "")]
    except (TypeError, ValueError, KeyError):
        # it says something else when too many people asked it in the last hour
        return []
    mapvis.store(kept, json.dumps({"from": github.HOME, "at": time.time(), "comments": got}).encode("utf-8"))
    return got


def written(at, sha):
    """What got written about an island since it was handed in the last time, the oldest first, as [(who, words)]."""
    marked = [(MARK.match(c["says"]), c) for c in comments() if one_of_us(c["who"], c["in"])]
    return [(WHO.get(c["who"].lower(), clean(c["who"])), clean(MARK.sub("", c["says"]))[:1000]) for m, c in reversed(marked) if m.groups() == (at, sha)]


def handed_in_as(name, at):
    """Git's name for the version of an island that's on GitHub, or None when it was never handed in."""
    if github.with_git():
        branch = next((b for b in (github.branch_here(), name) if b and github.version("origin/" + b, at)), None)
        return branch and github.git("rev-parse", "origin/" + branch)
    # the download has no Git, and this page has the newest one on top
    page = github.web("/commits/%s.atom" % name)
    found = re.search(rb"Commit/([0-9a-f]{40})", page) if isinstance(page, bytes) else None
    return found and found.group(1).decode("ascii")


def tell_mine():
    """Says what somebody wrote about your own island, as long as you haven't handed in a newer one."""
    for name in dict.fromkeys(n for n in (github.mine(), github.my_first()) if n and n != "starter"):
        at = github.at_of(name)
        sha = handed_in_as(name, at)
        for who, words in written(at, sha) if sha else ():
            say("\n  %s wrote: %s" % (who, words))


def is_open(port):
    """If a play.py is running already. It looks if the port is free first, because Windows takes four seconds to say that there's no page."""
    try:
        socket.create_connection(("127.0.0.1", port), timeout=0.3).close()
        with urllib.request.urlopen("http://127.0.0.1:%d/_play/hook.js" % port, timeout=3):
            return True
    except OSError:
        return False
