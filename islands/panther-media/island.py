"""Panther Media. The show is on the air, and people at home only get what he gives them."""
from grape import island, on_talk, person
from vine import get, say

from screens import Screens
from storm import Storm
from take import Take
from words import Hall


def show(year):
    return (Take, Hall, Storm, Screens)[year - 1](year)


island(
    host="host",
    game=show,
    find="Talk to {host} up the stairs. She runs Panther Media.",
    hello={
        1: ["Hi, I'm {host} and this is Panther Media. The club makes videos, interviews and shows for our school.",
            "We're filming a chase on the pier. The sun is going down, so we only get one take.",
            "You walk backwards with the camera and keep the girl in the picture. Nobody stops. Do you want to try?"],
        2: ["We're filming \"What Would You Do?\" today. We ask people in the Commons a question and they just answer.",
            "You hold the microphone and catch every word. Keep it out of the picture, or everybody at home sees it. Ready?"],
        3: ["Our news today is about the big windstorm, when lots of homes in town had no power.",
            "You're the reporter and you're live. Stay in the picture until you've told the story. Can you hold on?"],
        4: ["It's our last show this year, we're live, and a dog just ran off with the only microphone.",
            "You pick the screen everybody sees at home. Keep it on the dog until he brings it back. OK?"],
    },
    after={
        1: ["You did all of that backwards! I would've been in the water after ten seconds.",
            "We meet {when}, in {where}. Just come. Next year you do the sound."],
        2: ["Did you hear that last answer? Nobody in here said a word after that.",
            "\"What Would You Do?\" was part of our show Good Morning Bonney Lake. Next year you're the reporter."],
        3: ["You did the whole news while you were flying. How is anybody going to top that?",
            "The fall play really opened the same week as that storm. Next year you run the whole show."],
        4: ["You've done the camera, the sound and the news, and now a whole show. We even got our microphone back.",
            "Somebody who learned this at our school made the morning news at FOX 13. He had 30 screens too."],
        "senior": ["I'm glad you got to do a show with us before you graduate."],
    },
    again="Do you want to do the show again?",
    lost="That happens. If you feel like it, we can do the show one more time.",
    tips={
        1: ["When she runs faster, you have to keep up with her.",
            "Jump over the small things and go around the big boxes."],
        2: ["A word is the loudest right when it comes out of the golden corners.",
            "Get the microphone away from the red rings before they're full."],
        3: ["The golden corners are the picture at home. When the wind pulls you out, fly back in.",
            "When something flies at you, go over it or under it."],
        4: ["The dog always jumps in the same rhythm. Press the arrow for where he goes.",
            "If you lose him, just go back to the screen he's on."],
    },
    visitor="The cameras are only for the club, but you can look at everything.",
    board=["Panther Media: videos, interviews and shows, with {host}.",
           "We meet on {days}, {time}, in {where}.",
           "Video Production I: anybody can take it in 9th grade.",
           "Somebody from our broadcasting class made the morning news at FOX 13 later: 30 screens, less than a minute to pick one."],
    badges=["media-live", "media-microphone", "media-storm", "media-screens"],
)

# she holds up the microphone for the news desk, and nobody told her for how long
person("sophomore", "girl-curls", at=(322, 250), facing="south-east", label="A sophomore")
# the rock gets new paint again, and somebody always films it
person("painter", "boy-backpack", at=(146, 392), facing="west", label="A junior")
# he trips over every cable there is
person("freshman", "boy-letterman", at=(354, 306), facing="south-east", label="A freshman")


def says(who, *years):
    """Every year this one says something else."""
    yield say(years[(yield get("year")) - 1], who=who)


@on_talk("sophomore")
def sophomore():
    yield from says("sophomore",
                    "I do the sound. The microphone has to be really close to them, but it can't be in the picture.",
                    "You get my microphone today. It's the only good one we have.",
                    "I hold your cable today. I promise I won't let go.",
                    "The dog has our microphone. We can hear everything he does.")


@on_talk("painter")
def painter():
    yield from says("painter",
                    "Don't touch the big rock. I just painted it teal.",
                    "A dog ran through my bucket. Now there are teal paws everywhere.",
                    "I painted this yesterday, and then the storm came.",
                    "There's a dog with teal legs on every screen. I know that dog.")


@on_talk("freshman")
def freshman():
    yield from says("freshman",
                    "I'm the back end of the dragon in our film. All I can see is legs.",
                    "They asked me what I would do. I forgot every word I know.",
                    "The wind took my hat, and now it's on the news.",
                    "I left the door open for one second, and the dog was gone.")
