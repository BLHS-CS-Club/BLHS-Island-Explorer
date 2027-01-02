"""Soccer. The boys play in the spring and the girls in the fall, and Thor has two years with each of them."""
from final import Final
from grape import island, on_talk, person
from halftime import Halftime
from pink_out import PinkOut
from tryouts import Tryouts
from vine import get, say, until


def soccer(year):
    return {1: Tryouts, 2: Halftime, 3: PinkOut}.get(year, Final)(year)


# Coach Miles has the boys. He picks up cones while he talks, and he looks at the sky a lot
island(
    host="host",
    game=soccer,
    find="Talk to {host} in the middle of the field.",
    hello={
        1: ["Hi, I'm {host}. I coach the boys' soccer team, and the girls have their own team in the fall.",
            "Today is tryouts for our three teams. The C team is the lowest one, then there's JV, and varsity is the best.",
            "Kick the ball past the goalkeepers. The more you score, the better your team. Do you want to try out?"],
        2: ["It's halftime at our game. The little kids from the town's soccer club get to play on our big field.",
            "You wear the dinosaur costume. Run past the kids in yellow and they hang on to your tail. Then kick the ball in."],
        3: ["Tonight is Pink Out Night for the girls' team. Everybody wears pink for breast cancer awareness.",
            "They're two goals behind. Pass before somebody gets to you, and kick it in when you're at the other goal."],
        4: ["This is the state final. Whoever wins today is the best team in the whole state.",
            "You're our goalkeeper, so don't let a ball in. If theirs leaves his goal, take the ball and run."],
    },
    after={
        1: ["Half of our balls are on that roof now. For the real team a doctor checks you first. That's a physical. Then try out.",
            until("2027-03-01", "The boys start on March 1 and the girls on August 23. Next year you get to be the dinosaur at halftime.",
                  until("2027-08-23", "The girls start on August 23 and the boys in the spring. Next year you get to be the dinosaur at halftime.",
                        "The boys play in the spring and the girls in the fall. Next year you get to be the dinosaur at halftime."))],
        2: ["Those kids are going to talk about that dinosaur all week.",
            "Little kids from town really get to play at halftime sometimes. Next year you play on Pink Out Night."],
        3: ["Nobody went home, even though it rained the whole time.",
            "That really happened on Pink Out Night one year. Next year you're the goalkeeper in the state final."],
        4: ["I didn't sit down once during that whole game.",
            "The boys really won state in 2013. It was the first state title this school ever won."],
        "senior": ["I'm glad you still came out to play with us in your last year."],
    },
    again="Do you want to play soccer again?",
    lost="Everybody has a day like that. Talk to me when you want to try it again.",
    tips={
        1: ["Wait until the ring is small before you kick, or the ball goes over the goal.",
            "When the goalkeeper jumps, hold the arrow to the other side. The ball turns in the air, and he can't turn back anymore."],
        2: ["Get more kids on your tail before you kick. Every kid makes the goal worth more.",
            "Turn your back to the kids in teal, so they run into your tail and not into the ball."],
        3: ["Don't pass too early. Wait until somebody is right in front of you, because then it's too late for her.",
            "When nobody is free, kick it over them with Space. When they run to our goal, move our goalkeeper to the ring."],
        4: ["If you can't get to the ball in time, press Space while you're running and you jump the rest of the way.",
            "At the penalty, wait until he leans to one side and dive over there. Too early, and he takes the other one."],
    },
    visitor="Only people on the soccer team can play today. You can still look around.",
    board=["The boys play in the spring with {host}, and the girls play in the fall with {host of girls-soccer}.",
           until("2027-03-01", "Boys soccer starts on Monday, March 1, 2027."),
           until("2027-08-23", "Girls soccer starts on Monday, August 23, 2027."),
           "Everybody has to try out. Girls and boys have three teams each: varsity, JV and the C team.",
           "You need a physical before your first practice. That's a checkup at the doctor, and it counts for two years.",
           "You can only play when you're passing five of your six classes.",
           "Pink Out Night is in October. Wear something pink and maybe bring an umbrella."],
    badges=["soccer-list", "soccer-dinosaur", "soccer-pink-out", "soccer-gloves"],
)

person("keeper", "boy-teal-hat", at=(180, 266), facing="north", label="The C team's goalkeeper")
person("dinosaur", "girl-braids", at=(319, 270), facing="west", label="The girl with the dinosaur costume")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("keeper")
def keeper():
    # he holds the ladder and tries to see the balls on the roof of the bench
    yield from says("keeper",
                    "I'm getting our balls down. When somebody kicks it over the goal, it lands on that roof.",
                    "We need every ball for halftime. All the little kids from the soccer club want one.",
                    "It's raining too much to climb up there. And I want to see the girls play tonight.",
                    "If we win today, we're the state champions. I can't even count the balls right now.")


@on_talk("dinosaur")
def dinosaur():
    # it's her costume, and it hangs there because it never gets dry
    yield from says("dinosaur",
                    "I wear the dinosaur costume at halftime and play soccer against little kids. They always win.",
                    "You can have my dinosaur costume today. Every kid is going to hang on the tail.",
                    "I wanted a pink dinosaur for Pink Out Night, but the color didn't stay on in the rain.",
                    "I washed the costume for the state final. Now it's too small for me.")
