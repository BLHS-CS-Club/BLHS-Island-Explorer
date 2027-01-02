"""Culinary Arts. Chef Ahina needs you at the food window in the Commons, and every year you cook something else."""
from grape import island, on_talk, person
from vine import get, say, until

from kitchen import Kitchen

person("backpack", "boy-backpack", at=(247, 283), facing="east")
person("letterman", "boy-letterman", walks="anywhere")

island(
    host="host",
    game=Kitchen,
    find="Talk to {host}. He teaches the cooking class.",
    hello={
        1: ["Hi, I'm {host} and this is Culinary Arts. It's the class where you learn to cook.",
            "There's a long line at our food window. Can you cook what they want and feed everybody before the bell?"],
        2: ["Today is the Holiday Bazaar. It's a big craft fair here at school and we're making breakfast for it.",
            "You make the pancakes and the eggs. Take them off when they flash, or they burn. Can you feed everybody?"],
        3: ["Today is the state cooking contest. Every team has one hour to cook a whole dinner for the judges.",
            "Every judge gets the fish first, then the ribs, then the cheesecake. If they like it, we win."],
        4: ["You're the Culinary Arts Manager this year. That's the student who runs the kitchen.",
            "You have two cooks now. Send them to the pans, bring people their food, and keep the pans clean."],
    },
    after={
        1: ["That was a long line. If you want to cook here, pick Culinary Arts 1 when you choose your classes.",
            "You can start in 9th grade. Next year you make breakfast for the Holiday Bazaar."],
        2: ["We lost the power for a while and people still got their breakfast.",
            "Our cooking team goes to the state contest in March. Next year you can come with us and cook."],
        3: ["That's the dinner our team made in 2025 when we won state and got to go to nationals.",
            "Next year you can run the whole kitchen as the Culinary Arts Manager."],
        4: ["That's what the manager really does. You help the other students and take care of the kitchen.",
            "Come back after you graduate. We'll save you a plate."],
        "senior": ["I'm glad you tried this before you graduate. Come back and eat with us sometime."],
    },
    again="Do you want to cook again?",
    lost="That was a hard one. You can start over whenever you want.",
    tips={
        1: ["The bubble over somebody shows you what they want.",
            "The food flashes when it's done. That's when you take it and bring it over."],
        2: ["Eggs burn really fast. Take them off as soon as they flash.",
            "When a piece of toast flies up, stand where it comes down and you'll catch it."],
        3: ["The bubble shows what a judge wants now. The little plates on the counter show what comes after that.",
            "The ribs take the longest. Start them while you're still making the fish."],
        4: ["Your cooks don't start by themselves. Click on a pan and one of them goes there.",
            "Wipe the pan after you take the food out, or nobody can cook in it."],
    },
    visitor="Only people in the class can cook here. Look around as long as you like.",
    board=["Culinary Arts is the cooking class. Culinary Arts 1 and 2 are half a year each, and 3 is a whole year.",
           "How to get in: pick Culinary Arts 1 when you choose your classes. You can start in 9th grade.",
           "Culinary Arts Club: the {days of culinary-club} at {time of culinary-club} in {where of culinary-club}.",
           until("2027-03-19", "The state cooking contest is on March 19, 2027 in Pullman."),
           "To work with food in Washington you need a food worker card. It costs $10."],
    badges=["culinary-food-window", "culinary-breakfast", "culinary-coastal-comfort", "culinary-manager"],
)


@on_talk("contest_table")
def contest_table():
    yield say("At the state cooking contest you get one hour, two small burners, no running water and no power.", who="contest_table")


@on_talk("freezer_bags")
def freezer_bags():
    yield say("The class cooked more than 1,000 freezer meals for older people in town, and stamped every bag by hand.", who="freezer_bags")


def says(who, *classes):
    """What they say goes with the class he's in now."""
    yield say(classes[min((yield get("rank"))["taken"], 3)], who=who)


@on_talk("backpack")
def backpack():
    yield from says("backpack",
                    "I'm waiting for my grilled cheese. The students in this class make all the food.",
                    "At the Holiday Bazaar people sell things they made. I only came for the pancakes.",
                    "They're practicing for the cooking contest. Somebody has to taste all the cheesecake.",
                    "You run the kitchen now? Can you save me some of that fish?")


@on_talk("letterman")
def letterman():
    yield from says("letterman",
                    "I'm putting the chairs away after lunch. We stack eight because ten always fall over.",
                    "Did you know Chef Ahina was Chef of the Year for all of Washington in 2021?",
                    "I helped with the ribs this morning and now my whole math class is hungry.",
                    "There's a big dinner tonight. I'm getting all the chairs out for it.")
