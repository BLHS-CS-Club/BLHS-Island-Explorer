"""Drama Club. The club puts on a play, and Thor works the lights, the ropes, the thunder and the curtain."""
from grape import island, on_talk
from vine import choose, fx, get, say, set_flag, show, sound, until

from show import Show

# what he can paint on the rock, and the spots on the map with those pictures
COATS = ["A black panther", "White paws", "A green dragon"]
PICTURES = ["rock_panther", "rock_paws", "rock_dragon"]
DRAGON = 2


def newest_coat():
    """The number of what he painted last, or None. The flag is "rock:2:0" for the first picture in his second year."""
    flags = yield get("flags")
    coats = sorted([f for f in flags if f.startswith("rock:")])
    return int(coats[-1][-1]) if coats else None


def paint(coat):
    for number, picture in enumerate(PICTURES):
        yield show(picture, number == coat)


def arriving():
    coat = yield from newest_coat()
    yield from paint(coat)


island(
    host="host",
    game=Show,
    arrive=arriving,
    find="Talk to {host}. He runs Drama Club.",
    hello={
        1: ["Hi, I'm {host} and this is Drama Club. We put on the plays at school.",
            "The show starts in a minute and nobody's running the lights. Can you do it? The cards tell you when."],
        2: ["We have a new play tonight. It's about a dragon who goes to homecoming with the queen.",
            "Can you do the lights again? Lightning takes two keys at once, so keep both hands ready."],
        3: ["We're at the state festival in Seattle. Drama clubs from all over Washington show their plays here.",
            "You're on the lights again, but the switches are in other places. The best score here is called a Superior."],
        4: ["Tonight is our last show and it's sold out. The cards that tell you when to press are all gone.",
            "Just watch the actors. The knight lifts his sword when he wants thunder. Can you do that?"],
    },
    after={
        1: ["That went better than rehearsal. You don't have to act here, we need people for lights and sound too.",
            "If you want to be in Drama Club, just talk to me. Next year we have a new play about the dragon."],
        2: ["The dragon was so nervous, and then he didn't want to leave the stage.",
            "Our real shows are in the PAC, the school's theater. Next year we go to the state festival in Seattle."],
        3: ["That's a really big stage. They even have a contest here just for the people who work backstage.",
            "Next year we play at home again, and that's your last show."],
        4: ["That was your last show, and now I need somebody new for the lights.",
            "Come back and watch a play from the front row."],
        "senior": ["I'm glad you ran one show before you graduate. Next time you can watch from the front row."],
    },
    again="Do you want to run the show again?",
    lost="That show was hard. I'll be right here if you want to do it over.",
    tips={
        1: ["Wait until the card is all the way in the gold box, and then press its key.",
            "The picture on the card shows you which switch it is."],
        2: ["When two cards come together, press both keys at the same time.",
            "Turn the lights on when the queen says cheese. The dragon always says it too early."],
        3: ["The names are under the switches. Look there before you press.",
            "When it's dark, keep the spotlight on the queen."],
        4: ["The knight lifts his sword when he wants thunder. The queen lifts the sun when she wants lights.",
            "Sometimes they only wave or yawn. Then you don't press anything."],
    },
    visitor="Only people in Drama Club can be in the booth. You can look at everything else.",
    board=["Drama Club puts on plays. You can act, or you can run the lights and the sound.",
           "How to join: talk to {host}.",
           until("2027-04-18", "The next show is Legally Blonde, from April 16 to 18, 2027."),
           "The club is Thespian Troupe 6955. Thespian is an old word for actor.",
           until("2027-04-02", "The state Thespian Festival is on April 1 and 2, 2027 in Seattle.")],
    badges=["drama-first-show", "drama-lightning", "drama-seattle", "drama-last-night"],
)


def says(who, *nights):
    """What they say goes with the play that's on tonight."""
    yield say(nights[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("queen")
def queen():
    yield from says("queen",
                    "I'm the queen in the play. I also sell the tickets, because nobody else wanted to.",
                    "I'm the queen and tonight I dance with a dragon. He always steps on my dress.",
                    "We're taking the play to Seattle. I can't even sit down on the bus in this dress.",
                    "Tonight's the last show. I'm going to miss everything except this dress.")
    rank = yield get("rank")
    if rank["picked"] and not rank["taken"]:
        yield say("You run the lights? Then you get in for free.", who="queen")


@on_talk("dragon")
def dragon():
    if (yield from newest_coat()) == DRAGON:
        yield say("Did you paint the dragon on the rock?", who="dragon")
    yield from says("dragon",
                    "I'm the front half of the dragon. Have you seen my back half?",
                    "In this play I ask the queen to homecoming. I always forget what to say.",
                    "I have to sing a whole song at the state festival. I told them I can't sing.",
                    "Nobody has ever washed this dragon. It smells so bad in here.")


@on_talk("back_half")
def back_half():
    yield from says("back_half",
                    "I'm the back half of the dragon. Did the play start yet? I can't see anything.",
                    "I'm the back legs of the dragon. It's so hot in here and I don't even get to talk.",
                    "My parents are coming to the festival to see me. I'm the back of a dragon.",
                    "I was supposed to be the front of the dragon this year. I'm still the back.")


@on_talk("poster_1")
def puffs():
    yield say("On stage November 21 to 24, 2024.", who="poster_1")


@on_talk("poster_2")
def oz():
    yield say("On stage March 27 to 30, 2025.", who="poster_2")


@on_talk("poster_3")
def blonde():
    yield say(until("2027-04-18", "Coming April 16 to 18, 2027.", "On stage April 16 to 18, 2027."), who="poster_3")


@on_talk("the_rock")
def rock():
    """After a show with two stars he gets to paint it, once a year. The newest coat is the one on top."""
    year = yield get("year")
    flags = yield get("flags")
    rank = yield get("rank")
    stars = max([int(f[-1]) for f in flags if f.startswith("stars:y%d:" % year)] + [rank.get("stars") or 0])
    if stars >= 2 and not any(f.startswith("rock:%d:" % year) for f in flags):
        coat = yield choose(COATS, prompt="You get to paint the rock this year. What goes on it?", who="the_rock")
        yield set_flag("rock:%d:%d" % (year, coat))
        yield sound("splash")
        yield from paint(coat)
        yield fx("spark", anchor=PICTURES[coat])
        yield say("%s. It's going to take a while to dry." % COATS[coat], who="the_rock")
        return
    coat = yield from newest_coat()
    if coat is not None:
        yield say("%s. You painted that one." % COATS[coat], who="the_rock")
    else:
        yield say("Somebody paints this rock after every show. Get two stars in the booth and you get to paint it.", who="the_rock")
