"""The long jump, the triple jump and the high jump. meet is the whole game, from meet.py."""
import math
import random

from marks import HIGH_JUMP, LONG_JUMP, PATIENCE, TRIPLE_JUMP
from minigame import Actor, Words, clamp
from runners import LANES, LINE, STEP, STRIDE, TOP

# how many pixels a foot is in the sand
FOOT = 20
DOTS = 9
# how many inches the bar goes up in the high jump
HIGHER = 3
# how far before the edge of the white board he should jump, so a little late still counts, and how far over it nobody sees
SAFE = 40
OVER = 26
# how far and how high the first two parts of a triple jump are
HOP_SKIP = ((214, 40), (176, 30))


def feet(mark):
    """203 inches as 16 ft 11 in."""
    if not mark:
        return "No jump"
    return "%d ft %d in" % (int(mark) // 12, int(mark) % 12)


def stand_by(meet, x, apart):
    """The others watch from the grass."""
    for i, r in enumerate(meet.others):
        r.x, r.y = x + apart * i, 170 + 4 * i


def easier(meet, marks):
    """What the others jump this year. It's a little less if he lost the last event."""
    return tuple([mark - int(6 * meet.ease) + random.randint(-2, 2) for mark in marks[meet.level]])


# ---- long jump

def long_jump(meet):
    first = meet.never("long jump")
    yield from meet.next_up("Long jump", "You get 3 tries.")
    theirs = easier(meet, LONG_JUMP)
    beat = max(theirs)
    board = LINE + 6 * STRIDE
    stand_by(meet, board - 90, 74)
    ground = [
        Actor("sand", board + 344, 276, layer="floor", shadow=False),
        Actor("takeoff", board + 10, 260, layer="floor", shadow=False),
    ]
    ground += plant("flag-theirs", board, beat)
    mine = 0
    flag = []
    for n in range(3):
        meet.call("Try %d of 3" % (n + 1), "Beat %s." % feet(beat) if mine <= beat else "You're in first. See if you can go farther.")
        mark = yield from one_jump(meet, board, first and not n)
        if mark > mine:
            mine = mark
            for one in flag:
                one.remove()
            # when both flags are close, his number goes over theirs
            flag = plant("flag-ours", board, mark, 13 if abs(mark - beat) < 40 else 0)
        if n < 2:
            yield from meet.go_dark()
            meet.run(meet.get_light())
    # the results have the same numbers on them
    for one in [ground[-1]] + flag[1:]:
        one.remove()
    yield from meet.places("Long jump", mine, theirs, False, ground + flag)
    for r, y in zip(meet.others, LANES):
        r.y = y


# ---- triple jump

def triple_jump(meet):
    """Three jumps in a row into the sand: one on the board, and one more every time he lands."""
    first = meet.never("triple jump")
    yield from meet.next_up("Triple jump", "Hop, skip and jump.")
    theirs = easier(meet, TRIPLE_JUMP)
    beat = max(theirs)
    board = LINE + 5 * STRIDE
    sand = board - SAFE + HOP_SKIP[0][0] + HOP_SKIP[1][0]
    stand_by(meet, board + 40, 74)
    ground = [
        Actor("sand", sand + 300, 276, layer="floor", shadow=False),
        Actor("takeoff", board + 10, 260, layer="floor", shadow=False),
    ]
    ground += plant("flag-theirs", board, beat)
    mine = 0
    flag = []
    for n in range(4):
        last = n == 3
        if last:
            if not mine:
                break
            if mine >= beat:
                # she isn't done yet
                beat = yield from answer(meet, board, mine)
                theirs = (beat,) + theirs[1:]
                for one in ground[-2:]:
                    one.remove()
                ground[-2:] = plant("flag-theirs", board, beat, 26)
                yield 0.9
                yield from meet.go_dark()
                meet.thor.y = LANES[3]
                stand_by(meet, board + 40, 74)
                meet.run(meet.get_light())
            # everybody claps for him, and that makes him a little faster
            meet.clapping = True
            meet.top = TOP * 1.12
            meet.roar(2)
        meet.call("One last jump!" if last else "Try %d of 3" % (n + 1),
                  "Beat %s." % feet(beat) if mine <= beat else "You're in first. See if you can go farther.")
        mark = yield from one_triple_jump(meet, board, first and not n)
        meet.clapping = False
        meet.top = TOP
        if mark > mine:
            mine = mark
            for one in flag:
                one.remove()
            flag = plant("flag-ours", board, mark, 13 if abs(mark - beat) < 40 else 0)
        if n < 3 and not (n == 2 and mine >= beat):
            yield from meet.go_dark()
            meet.run(meet.get_light())
    for one in [ground[-1]] + flag[1:]:
        one.remove()
    yield from meet.places("Triple jump", mine, theirs, False, ground + flag)
    for r, y in zip(meet.others, LANES):
        r.y = y


def answer(meet, board, mine):
    """The one from Sumner jumps again right after him and goes a little farther. Gives back her mark."""
    girl, thor = meet.others[0], meet.thor
    mark = mine + random.randint(1, 4)
    meet.call("She gets one more jump.")
    # he stands where she was and watches
    thor.x, thor.y = girl.x, girl.y
    thor.show("crouch", 0)
    meet.camera = board - 190
    hop = board - SAFE
    girl.x, girl.y = hop - 260, LANES[3]
    ends = [hop, hop + HOP_SKIP[0][0], hop + HOP_SKIP[0][0] + HOP_SKIP[1][0], board + mark / 12 * FOOT]
    left = 0
    while girl.x < ends[3]:
        girl.x += 400 * meet.dt
        while girl.x > ends[left] and left < 3:
            left += 1
            meet.sound("step_track")
        if left:
            far, high = (HOP_SKIP + ((ends[3] - ends[2], 56),))[left - 1]
            girl.run(girl.x - LINE, ends[left - 1] - LINE, far, high)
        else:
            girl.run(girl.x - LINE)
        yield
    girl.z = 0
    girl.show("crouch", 0)
    meet.burst("dust", (girl.x, 250), 12)
    meet.sound("sand")
    meet.call("Sumner jumped %s!" % feet(mark), "You get one last jump.")
    return mark


def one_triple_jump(meet, board, first):
    """Gives back how far it was in inches, or 0 if he ran over the board."""
    thor = meet.thor
    thor.show("crouch", 0)
    meet.end = board + 9999
    hop = board - SAFE
    skip = hop + HOP_SKIP[0][0]
    jump = skip + HOP_SKIP[1][0]
    meet.leaps = {hop: HOP_SKIP[0], skip: HOP_SKIP[1]}
    # the first time every one of the three waits for him
    meet.lesson["jump"] = 3 if first else 0
    meet.set_off(steps(board) + [(hop, "jump"), (skip, "jump"), (jump, "jump")])
    if not (yield from meet.his_turn()):
        return 0
    meet.go()
    meet.step_on()
    for n, word in enumerate(("Hop!", "Skip!")):
        yield meet.until(lambda: len(meet.notes) <= 2 - n)
        if not n and meet.wrong:
            return (yield from foul(meet))
        if not meet.wrong:
            meet.float(word, thor, "good")
    yield meet.until(lambda: not meet.notes)
    meet.doing = None
    if not meet.wrong:
        meet.float("Jump!", thor, "good")
    # the faster he still is and the fewer of the three he missed, the farther he flies
    meet.angle = 32
    left = thor.x
    far = 290 * (meet.v / TOP) ** 1.5 * (0.72 if meet.wrong else 1)
    meet.leaps = {}
    meet.put_away()
    yield from fly(meet, left, far)
    yield from sit_down(meet)
    return (yield from measure(meet, "triple jump", board, left + far - 10))


def foul(meet):
    meet.doing = None
    meet.put_away()
    meet.sound("wrong")
    meet.call("Foul!", "You were too late. Jump before the white board.")
    meet.thor.show("crouch", 0)
    yield 2.2
    return 0


def sit_down(meet):
    """He lands in the sand."""
    meet.burst("dust", (meet.thor.x, 250), 14)
    meet.shake(3)
    meet.sound("sand")
    for n in (9, 10, 11):
        meet.thor.show("long", n)
        yield 0.1


def measure(meet, name, board, landed):
    """The tape shows how far it was."""
    inches = int((landed - board) / FOOT * 12)
    tape = [Actor("measure", board + 13 + 26 * n, 262, layer="floor", shadow=False) for n in range(int((landed - board) / 26))]
    meet.roar(2)
    best = meet.best(name, inches)
    meet.call(feet(inches), "That's your best jump ever." if best and not meet.bragged else None)
    meet.bragged = meet.bragged or best
    yield from still(meet, 1.5)
    for one in tape:
        one.remove()
    return inches


def still(meet, seconds):
    """He looks at how far it was. In the later years any key ends it."""
    if not meet.quick:
        yield seconds
        return
    meet.pressed = None
    yield 0.6
    yield meet.until(lambda: meet.pressed, seconds - 0.6)


def plant(picture, board, mark, up=0):
    """A flag at the edge of the sand where somebody landed."""
    x = board + mark / 12 * FOOT
    return [Actor(picture, x + 14, 228, shadow=False), Words(feet(mark), x + 14, 192 - up)]


def one_jump(meet, board, first):
    """One run and one jump. Gives back how far it was in inches, or 0 if it didn't count."""
    thor = meet.thor
    thor.show("crouch", 0)
    meet.end = board + 999
    meet.lesson["hold"] = 1 if first else 0
    meet.set_off(steps(board) + [(board - SAFE, "hold")])
    if not (yield from meet.his_turn()):
        return 0
    meet.go()
    meet.step_on()
    yield meet.until(lambda: meet.took_off is not None and thor.x >= meet.took_off or thor.x >= board + OVER)
    meet.doing = None
    left = thor.x
    if meet.took_off is None or left >= board + OVER:
        return (yield from foul(meet))
    far = yield from aim(meet, left, first)
    meet.put_away()
    yield from fly(meet, left, far)
    yield from sit_down(meet)
    landed = left + far - 10
    if landed - board < 7.5 * FOOT:
        meet.call("You didn't reach the sand.", "Wait until the arrow is in the gold box." if left < board - 90 else
                  "Let go a little sooner." if meet.angle > 62 else "Hold it a little longer." if meet.angle < 26 else "Get faster before you jump.")
        yield 1.6
        return 0
    return (yield from measure(meet, "long jump", board, landed))


def steps(board):
    """The paws of the run up."""
    return [(LINE + STRIDE * n, "paw") for n in range(int((board - LINE) / STRIDE))]


def aim(meet, left, first):
    """Time slows down as he leaves the ground. The dots show where he'll land, and letting go picks it.

    The first time it goes even slower, and it stops at the farthest until he lets go.
    """
    thor = meet.thor
    dots = [Actor("dot", 0, 250, layer="air") for i in range(DOTS)]
    thor.show("long", 0)
    thor.angle = 0
    meet.pressed = None
    meet.angle = 10
    began = meet.time
    tapped = False
    alone = meet.time - meet.last_press > 1.5
    top = None
    # how many degrees a second it goes up
    meet.swing = (46 if meet.level == 1 else 52) - 5 * min(2, meet.lost_rounds)
    for k in meet.keys:
        k.remove()
    meet.keys = [Actor("key-space", meet.ring.x, 293, layer="floor")]
    meet.tell(*(("Keep holding",) if first else ("Let go at the farthest",)), low=True)
    while meet.angle < 78:
        # if he isn't there it goes by itself, and lets go a moment after it's at the farthest
        holds = meet.holds_on() or (alone and meet.angle < 45 and (top is None or meet.time - top < 1.5))
        if first and meet.angle < 42:
            # he can't get this one wrong. it only goes on while he holds
            if holds:
                meet.angle += 30 * meet.dt
                meet.tell("Keep holding", low=True)
            elif meet.time - began > 0.14:
                meet.tell("Hold", "key", low=True)
                # somebody who only taps isn't left hanging up here either
                alone = meet.time - meet.last_press > 5 or meet.time - began > 6
        elif first:
            top = top or meet.time
            meet.tell("Now let go!", low=True)
        else:
            meet.angle += meet.swing * meet.dt
        if meet.angle < (42 if first else 36):
            meet.tip.show("click" if meet.on_mouse() else "space", "Hold")
        else:
            meet.tip.show("click" if meet.on_mouse() else "space", "Let go")
        far = 22.5 * FOOT * (meet.v / TOP) ** 0.9 * math.sin(math.radians(2 * meet.angle))
        high = far * math.tan(math.radians(meet.angle)) / 4
        for i, d in enumerate(dots):
            k = (i + 1) / DOTS
            d.x = left + far * k
            d.z = 4 * high * k * (1 - k)
            d.scale = 1 if i < DOTS - 1 else 1.8
        thor.x += meet.v * 0.05 * meet.dt if meet.time - began < 1 else 0
        thor.z = min(8, thor.z + 0.6)
        if meet.time - began > 0.12:
            thor.show("long", 1)
        if first and meet.angle < 42:
            pass
        elif first and meet.time - began > 9:
            break
        elif holds:
            tapped = False
        elif tapped:
            if meet.pressed:
                break
        elif first or meet.time - began > 0.14:
            break
        else:
            # a quick tap instead of holding it, so the next one lets go
            tapped = True
            meet.pressed = None
            meet.tell("Press", "key", "at the farthest", low=True)
        yield
    meet.tell()
    meet.tip.show()
    for d in dots:
        d.remove()
    return far


def fly(meet, left, far):
    thor = meet.thor
    high = far * math.tan(math.radians(meet.angle)) / 4
    x = thor.x
    seconds = 0.55 + 0.45 * math.sin(math.radians(meet.angle))
    gone = 0
    meet.sound("whoosh")
    while gone < 1:
        gone = min(1, gone + meet.dt / seconds)
        thor.x = x + (left + far - x) * gone
        thor.z = 4 * high * gone * (1 - gone) + 8 * (1 - gone)
        thor.show("long", 1 if gone < 0.1 else 2 + int((gone - 0.1) * 8) if gone < 0.47 else 5 + int((gone - 0.47) * 6.5) if gone < 0.9 else 8)
        meet.camera = max(meet.camera, thor.x - 250)
        yield
    thor.z = 0


# ---- high jump

def high_jump(meet):
    first = meet.never("high jump")
    yield from meet.next_up("High jump", "You go over it backwards.")
    meet.lesson["jump"] = 0
    theirs = tuple([mark - 2 * int(meet.ease) for mark in HIGH_JUMP[meet.level]])
    stand_by(meet, LINE + 3 * STEP, 62)
    bar = LINE + 7 * STEP
    stand = [Actor("mat", bar + 104, 268, shadow=False), Actor("pole", bar + 20, 222, shadow=False), Actor("pole", bar - 20, 268, shadow=False)]
    high = need = min(theirs) + 1
    helped = False
    while need <= max(theirs):
        need += HIGHER
    mine = misses = 0
    while misses < 3 and mine <= max(theirs):
        pole = Actor("bar", bar, 262, z=high - 22, shadow=False)
        meet.call("Jump over %s!" % feet(high), ("Get over %s to win." % feet(need) if mine else "Miss 3 times in a row and you're out.", "That's 1 miss.", "That's 2 misses. This is your last try.")[misses])
        if misses == 2 and not helped:
            # once a meet his last try is easier, because the arrow stops in the gold box
            helped = True
            meet.lesson["jump"] = 1
        got = yield from one_high_jump(meet, bar, high, first)
        first = False
        if got:
            mine = high
            misses = 0
            high += HIGHER
            meet.float("Over!", (bar, 150), "good")
            meet.burst("stars", (bar, 150))
            meet.sound("right")
            meet.roar(1.6)
        else:
            misses += 1
            pole.glide(bar + 24, 262, 0.3)
            pole.angle = 24
            pole.z = 4
            meet.sound("wrong")
            # so nobody has to guess if that counted
            meet.call("You hit the bar.", "Next time %s." % ("press only once for each paw" if meet.clumsy else "press Space when the arrow is in the gold box" if meet.wrong else "stay in step, so you're faster and get higher"))
            yield 0.6
        yield 0.7
        if misses < 3 and mine <= max(theirs):
            yield from meet.go_dark()
            meet.run(meet.get_light())
            pole.remove()
    meet.best("high jump", mine)
    yield from meet.places("High jump", mine, theirs, False, stand + [pole])
    for r, y in zip(meet.others, LANES):
        r.y = y


def one_high_jump(meet, bar, high, first):
    """Runs up and goes over backwards. True if the bar stays up."""
    thor = meet.thor
    thor.show("crouch", 0)
    meet.end = bar + 999
    spot, top = bar - 66, bar + 10
    if first:
        meet.lesson["jump"] = 1
    meet.set_off([(LINE + STRIDE * n, "paw") for n in range(3)] + [(spot, "jump")])
    if not (yield from meet.his_turn()):
        return False
    meet.go()
    meet.step_on()
    yield meet.until(lambda: not meet.notes)
    if meet.wrong:
        # he never jumped, so he runs right into it
        yield meet.until(lambda: thor.x > bar - 30)
        meet.doing = None
        meet.put_away()
        thor.show("crouch", 0)
        thor.wiggle()
        return False
    meet.doing = None
    # how high he gets is how fast he was and how close to the mark he jumped
    reach = 46 + 16 * meet.v / TOP + 8 * clamp(1.6 - abs(meet.offs[-1]) / 0.18, 0, 1) + 2 * meet.lost_rounds - (16 if meet.clumsy else 0)
    meet.sound("whoosh")
    key = Actor("key-space", top, 293, layer="floor")
    x = thor.x
    gone = 0
    meet.pressed = None
    kicked = False
    while gone < 1:
        if first and thor.x >= top and not kicked and not meet.pressed:
            # up here everything stops the first time, so he sees that there's one more
            meet.tell("Press", "key", "again")
            yield meet.until(lambda: meet.pressed, PATIENCE[1 if meet.shown else 0])
            meet.tell()
            first = False
        gone += meet.dt / 1.1
        thor.x = x + (bar + 86 - x) * gone
        meet.ring.x = thor.x
        if kicked or thor.x > top + 40:
            meet.tip.show()
        else:
            meet.tip.show("click" if meet.on_mouse() else "space", "Again", now=thor.x > top - 24)
        if not kicked and meet.pressed:
            kicked = True
            reach += 6 * clamp(1.4 - abs(thor.x - 9 - top) / 26, 0, 1)
            meet.sound("right")
            meet.burst("sparks", (top, 277), 6)
            thor.flash()
            key.remove()
        # the pictures are painted round the middle of his body, which goes this high
        thor.z = 36 - 14 * gone + 4 * (reach - 15) * gone * (1 - gone) - 40
        thor.show("high", min(9, int(gone * 11)))
        yield
    key.remove()
    meet.put_away()
    meet.burst("dust", (thor.x, 236), 10)
    meet.sound("mat")
    for n in range(10, 16):
        thor.show("high", n)
        yield 0.06
    return reach >= high
