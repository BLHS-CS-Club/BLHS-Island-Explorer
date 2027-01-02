"""Band. Mr. Cain has a concert tonight, and every year you do something else in it."""
from grape import island

from conductor import Conductor
from drums import Drums
from trombone import Trombone
from trumpet import Trumpet

CONCERTS = {1: Trombone, 2: Drums, 3: Trumpet, 4: Conductor}


def concert(level):
    return CONCERTS.get(level, Conductor)(level)


island(
    host="host",
    game=concert,
    find="Talk to {host}.",
    hello={
        1: ["I'm {host}, the band director, and we have a concert tonight.",
            "You're playing the trombone. Are you ready to go on stage?"],
        2: ["You're in Percussion this year, so tonight you play the drums.",
            "The whole band listens to the drums, so try to stay on the beat."],
        3: ["You're in Jazz Band now, so you know we practice before school starts.",
            "There's a solo tonight, and it's yours."],
        4: ["This is your last concert, and I want you to conduct it.",
            "Move your arm the way each arrow points, right on the beat, and the band follows you."],
    },
    after={
        1: ["Anybody from 9th to 12th grade can sign up for Symphonic Band, and there's no audition.",
            "If you've never played an instrument, start with Intro to Percussion. Next year you can play the drums."],
        2: ["Percussion plays with the marching band and the jazz band too.",
            "Next year you can be in Jazz Band and play a solo."],
        3: ["Jazz Band plays swing, funk and rock. You have to audition, and you have to be in another music class too.",
            "Next year I want you to conduct the whole band."],
        4: ["That was your last concert here. Tell somebody younger that Wind Ensemble auditions are at the end of spring."],
        "senior": ["I'm glad you played with us before you graduate.",
                   "Band Club meets on {days} from {time} in {where}, so you can still come by."],
    },
    again="Do you want to play the concert again?",
    lost="The concert isn't over. Talk to me when you're ready to go back on.",
    tips={
        1: ["We couldn't hear you last time, so hold down the mouse or Space to blow.",
            "It's fine if you miss a few notes. Just keep playing."],
        2: ["We couldn't hear the drums last time, so hit one every time it gets to the orange line.",
            "It's fine if you miss a few. Just keep going."],
        3: ["Hold down the mouse or Space for as long as your note lasts.",
            "When the notes are gray, it's the clarinet's turn. You play them right after that."],
        4: ["The band can only follow you when you stay on the beat.",
            "Wait until an arrow is on the orange line, and then move your arm that way."],
    },
    visitor="Only the band can go on stage tonight, but you can stay and listen.",
    board=["Symphonic Band: 9th to 12th grade, no audition. Counts as an arts credit.",
           "Intro to Percussion: half a year, for beginners. You learn to read music.",
           "Jazz Band: before school. You have to audition and be in another music class.",
           "Wind Ensemble auditions: end of spring.",
           "Band Club: {days}, {time}, {where}."],
    badges=["band-first-note", "band-in-rhythm", "band-solo", "band-conductor"],
)
