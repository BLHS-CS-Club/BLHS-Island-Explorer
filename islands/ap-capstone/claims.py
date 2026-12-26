"""What people in the town tell each other. Every one of these got looked up twice, so don't add one you only heard somewhere.

A claim is what they say, if it's true, and then the two who can be at the end of it: the one who really checked it and the
one who only heard it. Both have something in their hand (None is nothing) and one sentence. Claims nobody checked are
always false ones, so whoever knows the answer already is never wrong.
"""


# what only somebody who goes to our school can say. a fisherman isn't in AP Seminar
STUDENTS = ("in that class", "I wrote one", "I read the catalog", "It opened in 2005", "Everything is older than me", "My little brother", "My sister")


class Claim:
    def __init__(self, text, true, checked, heard, numbers=()):
        self.text, self.true, self.checked, self.heard, self.numbers = text, true, checked, heard, numbers
        self.says = [text]                               # how it changes when a number gets passed on


def from_a_student(has, line):
    """If only a student can say that. Crayon drawings are theirs, too."""
    return (has or "").startswith("crayon") or any(part in line for part in STUDENTS)


# always the very first one, because nobody has to know anything for it
FIRST = Claim("Bats are blind.", False, ("clipboard", "I looked it up. Bats can see."), (None, "I made that up."))

TRUE = [
    ("Bananas are berries.", "banana", "I cut one open. The seeds are inside.", "parrot", "My parrot says it all day."),
    ("Sharks are older than trees.", "glass", "I looked at the fossils. Sharks win.", "pillow", "I dreamed it."),
    ("Wombat poop comes in cubes.", "tape", "I measured it at the zoo.", "crayon_wombat", "My little brother drew one."),
    ("The national animal of Scotland is a unicorn.", "clipboard", "It's on their coat of arms.", "phone", "It was in a cartoon."),
    ("Crows remember your face.", "clipboard", "They tested it in Seattle, with masks.", "crayon_crow", "One of them looked at me."),
    ("Hawaiian pizza isn't from Hawaii.", "clipboard", "A man in Canada made it in 1962.", "pizza", "It's written on the box, I think."),
    ("People made Lake Tapps.", "map", "They finished it in 1911. I saw the plans.", "pillow", "I dreamed it."),
    ("No state grows more apples than Washington.", "clipboard", "I read the farm report.", "apple", "I eat two a day."),
    ("Butterflies taste with their feet.", "glass", "I watched one land on a peach.", "crayon_butterfly", "I drew one with a tongue on every foot."),
    ("Nobody makes more tires than Lego.", "book", "It's in the record book.", None, "I stepped on one."),
    ("Penguins have knees.", "clipboard", "I saw the X-ray.", "parrot", "My parrot says so."),
    ("Cats can't taste sugar.", "clipboard", "I tried it with my cat 20 times.", "cat", "My cat told me."),
    ("Only one state is named after a president.", "map", "I checked all 50.", "shirt", "It's on my shirt."),
    ("The Eiffel Tower gets taller in summer.", "tape", "I measured it in July and in January.", "pillow", "I dreamed it."),
    ("Washington has a rainforest.", "map", "I was there. My shoes are still wet.", None, "It rained today."),
    ("Mount Rainier is a volcano.", "clipboard", "They have sensors all over it.", "phone", "I saw it in a movie."),
    ("There's a place called Boring.", "map", "I drove there. It's in Oregon.", "pillow", "My sister says it's my room."),
    ("A giraffe has as many neck bones as a mouse.", "clipboard", "I counted both. Seven and seven.", "phone", "Somebody online said so."),
    ("Earth has more trees than our galaxy has stars.", "telescope", "They worked out both numbers. It isn't close.", None, "It feels like it."),
    ("A cloud weighs more than an elephant.", "clipboard", "I did the math. It's 100 elephants.", "crayon_cloud", "I drew one, and it fell down."),
]
FALSE = [
    ("Ostriches stick their heads in the sand.", "glass", "They only turn their eggs around.", "phone", "It was in a cartoon."),
    ("Bulls get mad when they see red.", "clipboard", "It's the waving. A blue cloth works too.", "phone", "It was in a cartoon."),
    ("Penguins fall over when a plane goes by.", "clipboard", "They flew over 17 times. Nobody fell.", None, "I made that up."),
    ("A duck's quack has no echo.", "recorder", "I recorded it. There is one.", "duck", "My duck said so."),
    ("New York gets less rain than Seattle.", "tape", "I measured both. New York gets more.", None, "It just feels like it."),
    ("Mount Rainier is the highest mountain in America.", "map", "One in Alaska is a mile higher.", "crayon_mountain", "It is on my picture."),
    ("Nothing in Seattle is taller than the Space Needle.", "tape", "One tower there is over 900 feet.", "shirt", "It's the tallest one on my shirt."),
    ("Toilets spin backwards in Australia.", "clipboard", "I flushed 50. It's the bowl.", "pillow", "I dreamed it."),
    ("Dogs only see black and white.", "clipboard", "They see blue and yellow.", "dog", "My dog didn't say no."),
    ("Camels keep water in their humps.", "clipboard", "It's fat. I asked at the zoo.", "crayon_camel", "I drew it in first grade."),
    ("You can see the Great Wall from the moon.", "telescope", "The astronauts looked. Nothing.", "pillow", "I dreamed it."),
    ("Lightning never hits the same place twice.", "clipboard", "One tower gets hit over 20 times a year.", "phone", "Somebody online said so."),
    ("Vikings had horns on their helmets.", "glass", "I looked in the museum. No horns.", "ball", "I saw it at a football game."),
    ("Pineapples grow on trees.", "pineapple", "I grew one. The plant has no trunk.", "crayon_pineapple", "It looks like a palm tree on top."),
    ("Polar bears eat penguins.", "map", "One lives up north, one down south.", "phone", "It was in a cartoon."),
    ("Spiders are insects.", "glass", "I counted the legs. It's eight.", None, "They're small, so yes."),
]
# two people who only have it from each other
IN_A_CIRCLE = ("Every centipede has 100 legs.", "glass", "I counted. This one has 30.", None, "That's just its name.")
# about our school and these two classes, and one of them is in every round
OURS = [
    ("Our school is older than every freshman.", True, "clipboard", "It opened in 2005. I did the math.", None, "Everything is older than me."),
    ("In AP Seminar you give a talk with a team.", True, "clipboard", "We gave ours together. I'm in that class.", "parrot", "My parrot says so."),
    ("You can take AP Research without AP Seminar.", False, "book", "I read the catalog. AP Seminar comes first.", "phone", "Somebody online said so."),
]
# a number changes when it gets passed on. the last one is what somebody really counted, and False means it never comes as a true one
NUMBERS = [
    ("An octopus has %s.", "clipboard", "I counted. %s.", ("300 hearts", "30 hearts", "3 hearts"), True),
    ("An owl can turn its head %s.", "tape", "I measured it. %s.", ("720 degrees", "270 degrees"), True),
    ("The Space Needle is %s high.", "tape", "I measured it. %s.", ("6,050 feet", "605 feet"), True),
    ("Mount Rainier is %s high.", "map", "My map says about %s.", ("41,410 feet", "14,400 feet"), False),
    ("Goldfish remember things for %s.", "clipboard", "I tested mine. It still knew after %s.", ("3 seconds", "3 days", "3 months"), True),
    ("The moon is %s away.", "telescope", "I put globes in a row. It's %s.", ("3 Earths", "30 Earths"), True),
    ("A chess board has %s.", "clipboard", "I counted them. %s.", ("46 squares", "64 squares"), True),
    ("A paper for AP Research has %s.", "clipboard", "I wrote one. %s, that's 20 pages.", ("5,000 pages", "500 pages", "5,000 words"), True),
]


def claim(row, true):
    text, has, why, hand, rumor = row
    return Claim(text, true, (has, why), (hand, rumor))


def true_ones():
    return [claim(row, True) for row in TRUE]


def false_ones():
    return [claim(row, False) for row in FALSE]


def our_ones():
    return [claim((text,) + tuple(rest), true) for text, true, *rest in OURS]


def in_a_circle():
    return claim(IN_A_CIRCLE, False)


def number_ones(true):
    """The ones with a number. In a true one everybody says the same number, down to the last."""
    out = []
    for text, has, why, numbers, both in NUMBERS:
        if true and not both:
            continue
        says = numbers[-1:] if true else numbers
        one = Claim(text % says[0], true, (has, why % numbers[-1]), (None, "I just heard it."), says)
        one.says = [text % n for n in says[:-1] or says]
        out.append(one)
    return out
