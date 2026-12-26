"""Copy what the engine and this repo both need from the engine into this repo.

Run it on a machine that has both repositories, then run the tests.

    python tools/sync.py                     the engine next door
    python tools/sync.py C:\\path\\to\\engine   somewhere else
    BLHS_GAME=... python tools/sync.py       or by environment
    python tools/sync.py <engine> --done chess   the game has the island in islands/chess now, so its place is done
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from tools import manifest  # noqa: E402  (needs the path line above)

# the islands Ash has a design for. it's next to the engine and not in git
DESIGNS = "docs/ops/winter-2026/islands50.json"

# music groups and JROTC are the classes people take again every year. The catalog says that about them, and band is in the game already
AGAIN = ("band", "choir", "jrotc", "orchestra")

# the engine's python, so an editor and an offline test can see the names, what an
# island.json gets checked with, and the paint.txt that shows how one goes
FROM_ENGINE = (("vine.py", "src/vine/py/vine.py"), ("grape.py", "src/vine/py/grape.py"),
               ("minigame.py", "src/vine/py/minigame.py"),
               ("this-year.json", "src/game/this-year.json"),
               ("tools/words.json", "scripts/islands/words.json"),
               ("examples/skeleton/paint.txt", "scripts/paint/example.txt"),
               ("tests/mistakes.json", "scripts/islands/mistakes.json"))


def engine_dir(argv):
    if argv:
        return argv[0]
    return os.environ.get("BLHS_GAME") or os.path.join(os.path.dirname(HERE), "AdventureGame")


def copy(src, dst, label):
    """One file across, and one line saying whether it moved. Returns 1 if it did."""
    if not os.path.isfile(src):
        print("%-19s  the source is not there: %s" % (label, src))
        return 1
    with open(src, "rb") as f:
        new = f.read()
    old = open(dst, "rb").read() if os.path.isfile(dst) else None
    if new == old:
        print("%-19s  already the same" % label)
        return 0
    shutil.copyfile(src, dst)
    print("%-19s  updated" % label)
    return 1


def pictures(game):
    """The names of every picture and every place the game has for minigames, and where somebody can walk in it, as pictures.json."""
    at = os.path.join(game, "src", "game", "minigame")
    with open(os.path.join(at, "things.json"), encoding="utf-8") as f:
        things = json.load(f)
    # the cat, the birds, the leaves and everything else that can move by itself in the back
    life = os.path.join(at, "life.json")
    if os.path.isfile(life):
        with open(life, encoding="utf-8") as f:
            things += [name for name in json.load(f) if name not in things]
    with open(os.path.join(at, "people.json"), encoding="utf-8") as f:
        people = sorted(json.load(f))
    # the paintings of the finished islands, which any game can be played in
    with open(os.path.join(at, "places.json"), encoding="utf-8") as f:
        places = {name: place for name, place in json.load(f).items() if "from" in place}
    floors = {name: place["floor"] for name, place in places.items() if "floor" in place}
    return json.dumps({"things": things, "people": people, "places": list(places), "floors": floors}, indent=2) + "\n"


def designed(game):
    """The places Ash builds himself. When his designs aren't on this computer, it's the ones places.json says already."""
    homes = [game]
    if os.path.isfile(os.path.join(game, ".git")):
        # a second checkout of the engine only says where the first one is, and the designs are in that one
        with open(os.path.join(game, ".git"), encoding="utf-8") as f:
            homes.append(f.read().partition("gitdir: ")[2].partition("/.git/")[0])
    for home in homes:
        if os.path.isfile(os.path.join(home, DESIGNS)):
            with open(os.path.join(home, DESIGNS), encoding="utf-8") as f:
                return {i["id"] for i in json.load(f)["islands"]}
    return {p["id"] for p in manifest.places() if p["who"] == "ash"}


def years(p):
    """How many school years people come back to a place, counted like in the engine. A class comes up as often as the schedule has a next one, and None is for a class that isn't in there yet."""
    if p["kind"] != "class" or p["id"] in AGAIN:
        return 4
    courses = next((s.get("courses") for s in manifest.SPOTS if s["id"] == p["id"]), None)
    return min(4, len(courses)) if courses else None


def places(game, new=()):
    """Every place on the sea and who builds it, as places.json: "done" has an island in the game, "ash" is one he builds himself, and "free" is for the CS Club.
    `first` is what somebody builds before their first own island, and MAPVIS says so where they pick a place."""
    with open(os.path.join(game, "scripts", "islands", "places.json"), encoding="utf-8") as f:
        sea = json.load(f)
    ash, done = designed(game), manifest.finished() | {manifest.wants(i.folder, i.said).spot for i in (manifest.read(os.path.join(HERE, "islands", name)) for name in new)}
    for p in sea["places"]:
        p["who"] = "done" if p["id"] in done else "ash" if p["id"] in ash else "free"
        if years(p):
            p["years"] = years(p)
    return "{\n  \"first\": \"lighthouse\",\n%s\n}\n" % ",\n".join('  "%s": [\n%s\n  ]' % (k, ",\n".join("    " + manifest.show(row) for row in rows)) for k, rows in sea.items())


def save(name, new):
    dst = os.path.join(HERE, name)
    old = open(dst, encoding="utf-8").read() if os.path.isfile(dst) else None
    if new == old:
        print("%-19s  already the same" % name)
        return 0
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print("%-19s  updated" % name)
    return 1


def main(argv=()):
    argv = list(argv)
    at = argv.index("--done") if "--done" in argv else len(argv)
    game, new = engine_dir(argv[:at]), argv[at + 1:]
    if not os.path.isdir(os.path.join(game, "src", "vine", "py")):
        print("no engine at %s" % game)
        print()
        print("This only runs on a machine with both repositories. If you are a")
        print("member, you do not need it: the copies in this repo are current.")
        return 1

    changed = 0
    for ours, theirs in FROM_ENGINE:
        changed += copy(os.path.join(game, theirs), os.path.join(HERE, ours), ours)
    changed += save("pictures.json", pictures(game))
    changed += save("places.json", places(game, new))
    if changed:
        print()
        print("Run `python -m unittest` before you commit. The tests here compare")
        print("both copies of every one of these byte for byte, so a half-finished")
        print("sync fails loudly instead of sitting there looking done.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
