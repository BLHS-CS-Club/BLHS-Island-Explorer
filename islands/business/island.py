"""Business & Marketing. Mr. Wolff gives Thor five bags of chips, and every year he sells something else."""
from grape import island, on_talk, person
from vine import get, say, until

from boats import Boats
from chips import Chips
from lot import Lot
from ladder import Ladder


def tonight(year):
    """Every year is another store."""
    return (Chips, Ladder, Boats, Lot)[year - 1](year)


island(
    host="host",
    game=tonight,
    find="Talk to {host} at the top of the stairs.",
    hello={
        1: ["Hi, I'm {host}. I teach the business classes, where you learn how to sell things and run a store.",
            "Everybody starts small. You get a stool and five bags of chips, and people who wait for the ferry are hungry.",
            "Slide one bag to each person, or hold Space for a long line. Get the money when it slides back. Can you make 80 dollars?"],
        2: ["This year you're in the student store. It's a real store at our school, and students run it as a class.",
            "You roll along the shelves on the ladder, grab what people want and drop it into their hands before they leave."],
        3: ["You're the manager of the student store now, and tonight it's open at the harbor, on four boats.",
            "Four people work for you. Throw them onto the boats where people wait, and pick them up when they're done."],
        4: ["In the last business class you plan your own store. You found an empty lot, and tonight you build it.",
            "The gold lines are your plan and the pig has your money. Send it where it's needed. Can you finish by morning?"],
    },
    after={
        1: ["You started with five bags of chips and a stool. A lot of real stores started like that.",
            "Pick Intro to Business and Marketing when you choose your classes. Next year you're in the student store."],
        2: ["The lights went out at lunch and you just kept going. I could see all the phones from the hallway.",
            "The student store is a class called Retail Management, from 10th grade on. Next year you're the manager."],
        3: ["You threw them the whole night, and now they want to do it again.",
            "Our business club is called DECA. We meet on Thursdays after school. Next year you open your own store."],
        4: ["The man from the hat store wants to borrow your plan now.",
            "A sophomore here planned a clothing store for DECA once, and it turned into a real store in Sumner."],
        "senior": ["I wish you'd found the store sooner. You can still come in and buy something."],
    },
    again="Do you want to run the store again?",
    lost="That wasn't enough money to keep the store open. Talk to me, and we open it again.",
    tips={
        1: ["When somebody gets their chips, the money slides back to you. Be there before it rolls off the counter.",
            "Wait until the line is long, then hold Space and send everybody a bag at once."],
        2: ["Let go a little early when you roll fast, because things fall the way you're going.",
            "Put the hoodies right next to the chips. What lies next to something sells too."],
        3: ["Hold Space longer for the boats in the back.",
            "Run by below somebody who waves, and they jump onto your head."],
        4: ["Keep the sewing machine going. When nobody can buy a hoodie, hardly any money comes in.",
            "Put money into the beams before the storm, even if nobody can see them."],
    },
    visitor="Only students in the business classes can work in the store. You can still look around.",
    board=["In the business classes you learn how to sell things, run the student store and plan your own business.",
           "Intro to Business and Marketing comes first. It's half a year, and 9th graders can take it.",
           "After that you can take Retail Management, that's the student store, or Entrepreneurship, your own business.",
           "DECA is the business club. It meets on {days of deca} from {time of deca} in {where of deca}, with {host of deca}.",
           until("2027-01-14", "DECA gives good student stores a certificate. The papers for it are due January 14, 2027.")],
    badges=["business-chips-on-a-stool", "business-student-store", "business-manager", "business-own-store"],
)

# he's the one next door in the fourth year, and he already wants to know everything in the first one
person("hat_man", "judge-man", at="hat_man", facing="south", label="the man from the hat store")
person("renter", "girl-blond-curls", at="renter", facing="north", label="the girl at the empty store")
person("cold_kid", "boy-knit-hat", at="cold_kid", facing="north-west", label="a cold kid")


def says(who, *years):
    """What they say goes with the store he has this year."""
    yield say(years[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("hat_man")
def hat_man():
    yield from says("hat_man",
                    "I have the hat store over there. How many bags of chips did you sell? I'm just asking.",
                    "What lies next to the chips in your store? I'm only asking.",
                    "I'm only looking at how you do it. Nobody works for me, so I have to do everything myself.",
                    "I'm building a store too. It looks just like your plan, but I thought of it all by myself.")


@on_talk("renter")
def renter():
    yield from says("renter",
                    "This store's empty, and I want to open one in there someday. Would you buy an umbrella from me?",
                    "I'm still thinking about what my store should sell. Would you go in there for soup?",
                    "I have a new idea for the empty store. Would you get your hair cut in there?",
                    "You found a lot of your own? Then I'm taking the empty store here, and I'm going to sell soup.")


@on_talk("cold_kid")
def cold_kid():
    yield from says("cold_kid",
                    "It's so cold today. Does anybody sell cocoa here?",
                    "I want a shirt with a paw on it, but I only have four dollars. Do they ever get cheaper?",
                    "I'm waiting for cocoa, but nobody's working on that boat. Can you send somebody over?",
                    "I bought one of your hoodies, and now I'm not cold anymore.")


@on_talk("piggy_bank")
def piggy_bank():
    yield from says("piggy_bank",
                    "One coin rolls around in there.",
                    "Two coins roll around in there.",
                    "It's pretty heavy.",
                    "It doesn't rattle anymore.")
