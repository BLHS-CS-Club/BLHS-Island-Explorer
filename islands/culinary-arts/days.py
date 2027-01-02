"""What happens while he cooks. Every half minute there's something new, and no two years are alike.

k is the kitchen. A function here can put something on the worktop, send people in, or turn off the lights.
"""
import random

from guests import BACK, BALTIMORE, CHEF, FOOT, JUDGES, PLACES, STUDENTS, TOWN, WET, free, guest, leave, no_toast, send_in
from minigame import Actor, Box, Words, clamp, pictures

# the glass doors on a gray day and on an evening in December, and the lights along the window
pictures("window.png", 94, 79, "rain_1 rain_2 rain_3 rain_4 trees_1 trees_2 trees_off", whole=True)
pictures("lights.png", 640, 11, "lights_1 lights_2 lights_off", whole=True)
DOORS = (476, 161)                                     # where the glass doors are


def again_and_again(k, names, seconds, x, y, layer=None):
    """One picture after the other, like the rain on the glass or lights that blink."""
    thing = Actor(names[0], x, y, layer=layer, shadow=False)

    def change():
        while True:
            for name in names:
                thing.picture = name
                yield seconds
    k.run(change())


def holiday(k):
    """The Bazaar isn't open yet, but the lights are up all day."""
    again_and_again(k, ["trees_1", "trees_2"], 0.8, *DOORS, "behind")
    again_and_again(k, ["lights_1", "lights_2"], 0.8, 320, 58)


def rain(k):
    k.put("507 soup_pot tomato_soup").flash()
    k.sound("burner")
    k.task = "Everybody wants soup now"
    again_and_again(k, ["rain_1", "rain_2", "rain_3", "rain_4"], 0.09, *DOORS, "behind")
    yield from send_in(k, 5, WET, ["tomato_soup"])


def food_bank(k):
    """A meal is two things, and the cards on the counter show what's still missing."""
    k.task = "Everybody gets a soup and a cheese"
    yield from send_in(k, 8, TOWN, ["tomato_soup grilled_cheese"])


def chef(k):
    """Everybody else has to go to class, and he wants one of everything."""
    k.sound("school_bell")
    k.closing = True
    dishes = [s.dish for s in k.stoves]
    yield from guest(k, CHEF, " ".join(d for i, d in enumerate(dishes) if d not in dishes[:i]), k.clock + 5)


def toaster(k):
    k.put("507 toaster toast").flash()
    k.sound("switch")
    k.task = "Stand where the toast comes down"
    yield from send_in(k, 2, STUDENTS, ["toast"])


def throw_toast(k, s):
    """Toast flies out of the toaster. He has to be where it comes down, or click on it before that."""
    k.fill(s, s.empty)
    far = 90 if k.lost_rounds or k.served < 14 else 130
    x = clamp(k.thor.x + random.choice([-far, far]), 70, 570)
    here = Words("Catch it here", x, 279, size=2, plate=True, layer="screen", alpha=0)
    here.mark = Box(x, 262, 2, 2, "#0c1820", alpha=0)  # the arrow hangs over the words and not behind them
    k.toasts.append(here)
    k.told.until = 0
    toast = Actor("toast", s.x, k.thor.y + 1, z=40, since=k.time, says=s.says, clicks=(30, 30, 30))
    yield toast.toss(x, toast.y, 2.2 + 0.3 * min(k.lost_rounds, 2), 150)
    k.toasts.remove(here)
    here.mark.remove()
    here.remove()
    if toast.clicks and abs(k.thor.x - x) < 44:
        catch(k, toast)
    elif toast.clicks:
        k.bad(toast)
        k.tell("The toast fell down", x)
        toast.remove()


def catch(k, toast):
    toast.clicks = False
    k.carry([toast])
    k.sound("pick")


def crash(k):
    """The ninth plate is one too many, and the whole tower comes down."""
    k.lose(20, k.thor, "Too many plates", "You can carry eight plates.")
    k.shake()
    k.sound("bottle")
    plates = list(k.thor.carrying)
    for plate in plates:
        k.give(plate)
    for plate in plates:
        plate.toss(clamp(plate.x + random.randint(-110, 110), 20, 620), k.thor.y + 6, 0.6, 30)
    yield 1.6
    for plate in plates:
        plate.remove()


def bazaar(k):
    """Paper flags go up, and there's a piece of toast in the air for everybody who comes in."""
    k.task = "Everybody wants toast with it"
    for x in range(98, 640, 24):
        Actor("paper-flags", x, 66, layer="behind", shadow=False).pop()
    for i in range(8):
        yield from send_in(k, 1, STUDENTS, ["pancake toast", "fried_egg toast"])
        k.run(throw_toast(k, k.stoves[-1]))
        yield 2


def storm(k):
    """Without power there's no light and no toast, but the pans are on gas."""
    out = [Box(320, 420, 800, 520, "#0a1026", alpha=0.45, layer="air"), Actor("lights_off", 320, 59, shadow=False), Actor("trees_off", DOORS[0], DOORS[1] + 1, layer="behind", shadow=False)]
    off = k.stoves.pop()
    k.no_spot(off)
    k.task = "The power's out, keep cooking"
    k.sound("breaker")
    no_toast(k)
    k.run(send_in(k, 4, STUDENTS, k.orders()))
    for i in range(26):
        for s in k.stoves:
            if s.picture == s.raw:
                k.burst("sparks", (s.x, 292), 2)
        yield 0.5
    for thing in out:
        thing.remove()
    k.stoves.append(k.spot(off, k.use, stand=off.stand))
    k.fill(off, off.empty)
    k.sound("switch")
    k.news("The lights are back", "{host} wants one of everything.")
    yield from chef(k)


def backwards(k):
    """What's in front of these two starts with the cheesecake."""
    yield from send_in(k, 2, JUDGES, ["cheesecake ribs sablefish"])


def nationals(k):
    """It gets dark, and when the light comes back he's in another kitchen. Other judges stand there, and they want the same food."""
    k.sound("win")
    k.burst("confetti", (320, 120), 60)
    yield 1.6
    night = Box(320, 420, 800, 520, "#05070d", alpha=0, layer="air")
    k.dark = True
    yield from fade(k, night, 1)
    for sign in k.signs:
        sign.remove()
    Actor("baltimore", 320, 342, layer="floor", shadow=False)
    Actor("harbor", 320, 160, z=-10, layer="behind", shadow=False)
    Words("NATIONALS", 486, 34, size=2)
    Words("Baltimore", 486, 43)
    k.line = BALTIMORE
    for who, name in zip(k.here, BALTIMORE):
        who.picture = name
    yield from fade(k, night, 0)
    night.remove()
    k.dark = False
    yield from send_in(k, 4, BALTIMORE, k.orders())


def fade(k, night, to):
    while night.alpha != to:
        night.alpha = clamp(night.alpha + (2 * to - 1) * k.dt * 2.5, 0, 1)
        yield


def closing_time(k):
    """The clock stops, and whoever is still there is happy. In Baltimore all the judges come back to the window for that."""
    left, k.clock, k.me, k.closed = int(k.clock), None, None, True        # closed takes the bubble away, or the big words would be on top of it
    if left:
        yield 1.2                                      # Chef Ahina says something about his food first
        k.good((320, 44), left, "Done in time!")
    k.burst("confetti", (320, 120), 60)
    loved = k.level == 3 and k.score >= k.goals[0]
    for name, x in zip(BALTIMORE, PLACES[1:]) if loved else []:
        k.here.append(Actor(name, 700 if x > 320 else -40, BACK, layer="behind", shadow=False, speed=420, plates=[]))
        k.run(back_again(k.here[-1], x))
    for thing in [thing for who in k.here for thing in [who] + who.plates]:
        k.every(0.35, thing.hop, 12)
    title = "The judges loved it" if loved else "We're closed"
    if k.line is not BALTIMORE:                        # there it's night already, and here the big words need a darker wall
        k.run(dim(Box(320, 162, 640, 118, "#0a1026", z=-8, alpha=0, layer="behind", shadow=False)))
    yield k.banner(title)
    chef = k.last_guest
    got, all_of_it = (len(chef.plates), len(chef.plates) + len(chef.wants)) if chef else (0, 0)
    happy = chef in k.fed
    many = len(k.fed) - happy
    who = "judge" if k.level == 3 else "person" if many == 1 else "people"
    fed = "You fed %d %s%s" % (many, who + "s" * (k.level == 3 and many != 1), " and {host}." if happy else
                               ". {host} got %d of %d dishes." % (got, all_of_it) if got else ". {host} didn't get anything.")
    tip = max(k.mistakes, key=k.mistakes.count) if k.mistakes else "The faster they get it, the more points you get."
    k.finish(title, fed + " Now you fly home from Baltimore." if loved else fed, tip)


def dim(wall):
    for i in range(1, 8):
        wall.alpha = 0.07 * i
        yield 0.04


def stairs(k):
    """Everybody at our school knows those stairs. One cook goes up and doesn't get back down for a while."""
    cook = k.cooks.pop()
    home, cook.stove = cook.x, None
    yield cook.go_to(-40, cook.y)
    crowd = [Actor(who, x, y, layer="behind", shadow=False, face=face, plates=[]) for who, x, y, face in
             zip(free(k, STUDENTS), [20, 74, 30, 64], [140, 142, 160, 164], ["east", "west", "east", "west"])]
    k.here += crowd
    cook.layer, cook.x, cook.y, cook.face = "behind", 46, 120, "south"            # above everybody, so what he says hangs over nobody's face
    for i in range(16):
        cook.say("I'm stuck!", 2)
        for who in crowd + [cook]:
            who.hop(5)
        yield 1
    for who in crowd:
        k.run(go_home(k, who))
    cook.hush()
    cook.layer, cook.x, cook.y, cook.face = None, -40, k.thor.y - 8, None
    yield cook.go_to(home, cook.y)
    k.cooks.append(cook)


def go_home(k, who):
    """Down the stairs first, and then out on the other side."""
    yield leave(who, FOOT)
    yield leave(who, 700)
    k.here.remove(who)
    who.remove()


def back_again(who, x):
    yield who.go_to(x, BACK)
    who.face = "south"


def project(k):
    """The big project is a dinner, so everybody gets the fish and one more thing."""
    k.task = "Fish and one other dish for everyone"
    yield from send_in(k, 20, STUDENTS, ["rice_fish tomato_soup", "rice_fish lasagna", "rice_fish pot_roast"])


def sold_out(k):
    k.task = None
    yield from send_in(k, 9, STUDENTS, k.orders())


# how long each year is, and what happens when that many seconds are left
SECONDS = {1: 92, 2: 118, 3: 118, 4: 118}
DAYS = {
    1: [(64, "It's raining", "Everybody wants soup now.", rain),
        (43, "The Food Bank is here", "They need a soup and a grilled cheese for everybody.", food_bank),
        (24, "There's the bell", "{host} wants one of everything.", chef)],
    2: [(88, "The toaster's on", "Stand where it comes down.", toaster),
        (64, "The Holiday Bazaar is open", "They all want toast with it.", bazaar),
        (40, "The power's out", "The pans still work, they're gas.", storm)],
    3: [(87, "These two want dessert first", "Cheesecake, then the ribs, then the fish.", backwards),
        (60, "You won state!", "Now cook it again at nationals in Baltimore.", nationals),
        (28, "The judges are done", "Now {host} wants the fish, the ribs and the cheesecake.", chef)],
    4: [(90, "One of your cooks is stuck", "He can't get down the stairs, use the other one.", stairs),
        (64, "Your big dinner", "Everybody gets the fish on black rice and one other thing.", project),
        (48, "The food trucks are sold out", "Everybody who was in line there is coming to you.", sold_out),
        (28, "There's the bell", "{host} wants one of everything.", chef)],
}
