"""How somebody runs the track meet: he presses when something gets to the gold box. tools/people.py says what me can do."""
GOLD = "#ffd86a"


def plays(me, game):
    lit = [a.text for a in game._all if getattr(a, "color", None) == GOLD and a.layer == "screen"]
    if any(a.picture == "board" for a in game._all) and lit:
        # he reads the results, and the last ones are from the last race
        me.won = lit[0] == "1st"
        if me.thinks((game.score, game.theirs), 1.5):
            me.press("space", "go on")
        return
    if game.doing == "set":
        return
    note = game.notes[0] if game.notes else None
    if game.stopped is not None:
        # it waits in the box and says what to press
        return me.hold("space", "jump") if note[1] == "hold" else me.press("space", ("stopped", note))
    if game.kicking:
        return me.mash("space")
    if "long" in game.thor.picture and game.told[0]:
        return in_the_air(me, game)
    if game.doing == "run" and note:
        if not game.v:
            return me.press("space", "Go!")
        key = [k for k in game.keys if k.x == note[0] and k.alpha > 0.4 and k.x < game.camera + 640]
        into = (note[0] - game.ring.x) / game.v
        if key and note[1] == "hold":
            me.hold("space", "jump", into=into)
        elif key:
            me.press("space", (note, round(game.gun)), into=into)
        return
    if game.starter.bubble and game.starter.bubble[0] == "Go!" or "to run" in game.told[0]:
        return me.press("space", "Go!")
    over_the_bar(me, game)


def in_the_air(me, game):
    """The long jump: the dots show where he'll land, and he lets go when that's the farthest."""
    if game.told[0] == ("Now let go!",):
        return
    slow = "holding" in game.told[0][-1] or game.told[0][0] == "Hold"
    if "Press" in game.told[0]:
        return me.press("space", "let go", into=(45 - game.angle) / game.swing)
    me.hold("space", "jump", till=None if slow else (45 - game.angle) / game.swing)


def over_the_bar(me, game):
    """The high jump: one more key at the top."""
    top = [a for a in game._all if a.picture == "key-space" and a.layer == "floor"]
    was, me.was = getattr(me, "was", None), (me.now, game.ring.x)
    if not top or not game.ring.alpha or not was:
        return
    if "again" in game.told[0]:
        return me.press("space", "again")
    speed = (me.was[1] - was[1]) / max(0.001, me.was[0] - was[0])
    if speed > 0 and top[0].x > game.ring.x - 20:
        me.press("space", "again", into=(top[0].x - game.ring.x) / speed)
