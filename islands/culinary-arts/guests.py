"""The people at the food window: who comes in, what they order, and what they say.

k is the kitchen. An order is the names of dishes in a row, like "tomato_soup grilled_cheese".
"""
import random

from menu import THANKS
from minigame import Actor, Words, chance, people

STUDENTS = ("girl-braids boy-red-hair girl-headscarf boy-letterman girl-curls boy-backpack boy-black-hoodie boy-teal-sweater girl-goggles "
            "girl-red-braids boy-gray-jersey girl-black-headscarf boy-blond-letterman girl-blond-curls boy-teal-shirt boy-hoodie boy-sweater").split()
WET = "girl-rain-jacket boy-knit-hat boy-green-hoodie girl-blue-rain-jacket boy-teal-hat".split()  # they're dressed for the rain
TOWN = "grandmother judge-man fisherman judge-woman-green".split()  # two older people from town, and two who bring it to the others
JUDGES = "judge-woman judge-man judge-woman-green judge-man-gray".split()
BALTIMORE = "chef-woman chef-man chef-red-hair chef-white-hat".split()                            # the judges there
CHEF = ["culinary-teacher"]
people(STUDENTS + WET + TOWN + JUDGES + BALTIMORE + CHEF)
PLACES = [338, 270, 406, 202, 474]                     # where they stand at the window, from the middle out
BACK = 163                                             # they come and go back there, behind everybody at the counter
FOOT = 92                                              # the bottom of the stairs
STAGE = 596                                            # nobody orders in front of the old stage, so that's where people talk
JUDGED = ["You made all of that in an hour?", "On two little burners?", "I'd order that cheesecake again."]


def free(k, line):
    """Who can come in now. Nobody is ever here twice at the same time."""
    here = [who.picture for who in k.here]
    return [name for name in line if name not in here]


def send_in(k, many, line, orders):
    """A lot of people at once. Each one wants one of the orders."""
    for i in range(many):
        yield k.until(lambda: len(k.guests) < len(PLACES) and free(k, line) and not k.closing)
        k.run(guest(k, line, random.choice(orders), 60))
        yield 0.4


def guest(k, line, order, patience):
    """Somebody comes in, orders, and waits until they have all of it or have to go."""
    while not free(k, line):
        yield
    name = free(k, line)[0]
    line.remove(name)
    line.append(name)                                  # next time everybody else comes first
    who = Actor(name, -40, BACK, layer="behind", shadow=False, speed=280 + 140 * (line is CHEF), hops=line is CHEF,
                wants=order.split(), cards={}, plates=[], points=0)
    who.place = 320 if line is CHEF else next(x for x in PLACES if x not in [g.place for g in k.guests])
    k.guests.append(who)
    k.here.append(who)
    yield who.go_to(who.place, BACK)
    yield who.go_to(who.place, 192)
    who.face, who.bar = "south", 1
    lay_the_table(k, who)
    k.spot(who, Actor.wiggle, stand=(0, k.thor.y - who.y), space=False, room=(26, 60, 20))
    while who.wants and who.bar > 0 and (line is CHEF or not k.closing):
        who.hush() if k.dark else who.say(None, None, who.wants[0])
        who.bar -= k.dt / patience * (0.5 if k.ahead() < 0 else 1) if patience else 0
        hand_over(k, who)
        yield
    k.no_spot(who)
    k.guests.remove(who)
    who.bar = None
    if k.closing and line is not CHEF:
        yield from the_bell(k, who)
    elif who.wants:
        give_up(k, who)
        yield from go_out(k, who, line)
    else:
        yield from eat(k, who, line)
        yield from go_out(k, who, line)
    k.here.remove(who)
    for thing in who.plates + [who]:
        thing.remove()


def can_have(k, who):
    """The judges in year 3 eat one dish after the other, and everybody else takes what's ready."""
    return who.wants[:1] if k.level == 3 else who.wants


def lay_the_table(k, who):
    """A small dim picture on the counter for everything somebody still wants. For the judges the numbers say what comes first."""
    dishes = [s.dish for s in k.stoves]
    cards = [d for i, d in enumerate(dishes) if d in who.wants and d not in dishes[:i]]
    for i, dish in enumerate(cards):
        x = who.place + (i - (len(cards) - 1) / 2) * 27
        who.cards[dish] = [Actor(dish, x, 188, scale=0.5, alpha=0.6, shadow=False)]
        if k.level == 3:
            who.cards[dish].append(Words(str(who.wants.index(dish) + 1), x, 198, plate=True))


def clear(who, dish):
    for card in who.cards.pop(dish, []):
        card.remove()


def no_toast(k):
    """When the toaster is off they take something from a pan instead."""
    for who in k.guests:
        if "toast" in who.wants:
            who.wants[who.wants.index("toast")] = new = random.choice([dish for dish in k.orders() if dish not in who.wants])
            if "toast" in who.cards:
                who.cards[new] = [Actor(new, who.cards["toast"][0].x, 188, scale=0.5, alpha=0.6, shadow=False)]
                clear(who, "toast")


def hand_over(k, who):
    """He puts it on the counter when he runs past with it. The hotter it is, the more points the order is worth."""
    for plate in k.thor.carrying:
        if plate.picture in can_have(k, who) and abs(who.x - k.thor.x) < 36:
            k.thor.drop(plate)
            plate.scale = 0.9
            plate.toss(who.cards[plate.picture][0].x, 190, 0.2, 10)
            who.plates.append(plate)
            who.wants.remove(plate.picture)
            clear(who, plate.picture)
            who.bar = 1
            who.points += max(4, 10 - int((k.time - plate.since) / 2))
            k.burst("stars", who, 4)
            k.sound("plate")
            k.last, k.served = k.time, k.served + 1
            return


def eat(k, who, line):
    """An order only pays when all of it is there. The judges and the chef eat right here, and everybody else takes it along."""
    k.good(who, who.points)
    k.fed.append(who)
    who.hush()
    if line is CHEF:
        who.say("That's really good.")
    yield 0.6
    if line in (JUDGES, BALTIMORE, CHEF):
        for plate in who.plates:
            k.burst("dust", plate, 3)
            plate.remove()
        who.plates = []


def go_out(k, who, line):
    """One after the other stops at the old stage and says something. At the window it would cover what somebody else wants."""
    if k.time > k.quiet and line is not CHEF:
        k.quiet = k.time + 6
        yield leave(who, STAGE, BACK + 5)
        who.face = "south"
        who.say(thanks(who, line))
        yield 2.2
    yield leave(who, 700)


def leave(who, x, y=BACK):
    """They go there and hold what they have in front of them."""
    who.face = "east" if x > who.x else "west"
    for plate in who.plates:
        plate.layer, plate.scale, plate.shadow = "behind", 0.7, False
    return who.go_to(x, y)


def hands(k):
    """The food stays in front of whoever has it, at the height of their hands."""
    while True:
        for who in k.here:
            for i, plate in enumerate(plate for plate in who.plates if plate.layer == "behind"):
                plate.x, plate.y, plate.z = who.x + {"east": 15, "west": -15}.get(who.face, 0), who.y + 1, 14 + 9 * i
        yield


def the_bell(k, who):
    """Everybody has to go, one after the other, and that costs nothing. At our school they go up the stairs."""
    for dish in list(who.cards):
        clear(who, dish)
    who.hush()
    yield (who.place - min(PLACES)) / 250
    if k.line is BALTIMORE:
        yield leave(who, -40)
    else:
        yield leave(who, FOOT)
        who.speed = 110
        yield leave(who, 62, 156)
        yield leave(who, 32, 46)


def give_up(k, who):
    """Nobody waits forever, and every dish they didn't get costs ten points."""
    k.lose(10 * len(who.wants), who, "", "Look who's been waiting the longest.")
    for dish in who.wants:
        clear(who, dish)
    who.hush()


def thanks(who, line):
    """What somebody says on the way out, with their food or without it."""
    if who.wants:
        return "We have to see the other teams." if line in (JUDGES, BALTIMORE) else "Sorry, I have to go."
    if line is TOWN:
        return random.choice(["Thank you, honey.", "My neighbor's going to like this."])
    if who.plates and who.plates[-1].says and chance(0.5):
        return who.plates[-1].says
    lines = JUDGED if line in (JUDGES, BALTIMORE) else THANKS
    lines.append(lines.pop(0))                         # so nobody says what somebody else just said
    return lines[-1]
