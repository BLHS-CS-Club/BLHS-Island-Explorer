"""Spanish. Mrs. Thompson leaves you in charge of her market, and nobody there speaks English."""
from grape import island

from market import Market

island(
    host="host",
    game=Market,
    find="Talk to {host}.",
    hello={
        1: ["¡Hola! I'm {host}, the Spanish teacher. Can you run my market while I go to a meeting?",
            "The people here only speak Spanish. Look for the words you know and bring them what they order."],
        2: ["I have another meeting, and there's a festival at the market tonight.",
            "People talk in whole sentences this year, so find the words that matter."],
        3: ["This is Spanish III, so it's a little harder.",
            "People describe the thing they want this year, and you figure out what it is."],
        4: ["This is your last year of Spanish, so I'm giving you the night market.",
            "People keep changing their minds, so read to the end before you go."],
    },
    after={
        1: ["¡Gracias! You can also meet the exchange students in International Club.",
            "It meets in {where of international-club} {days of international-club}. Next year in Spanish II there's a festival at the market."],
        2: ["¡Gracias! If you want to go to college, check how many years of a language it asks for before you stop.",
            "Next year in Spanish III people describe what they want and you have to guess it."],
        3: ["¡Muy bien! Next year you can take Spanish IV or AP Spanish."],
        4: ["¡Felicidades! The Seal of Biliteracy goes on your diploma, so ask your counselor about it."],
        "senior": ["¡Muy bien! I'm glad you took Spanish before you graduate."],
    },
    again="Do you want to run the market again?",
    lost="Too many people left without their food, but you can try again.",
    tips=["Read what they want before you run, because somebody who gets the wrong thing twice leaves.",
          "If you don't understand somebody, press up or click on them with empty hands, and they show you a picture."],
    visitor="You can look around, but you need Spanish on your schedule to run the market.",
    board=["AP Spanish: juniors and seniors.",
           "Heritage Spanish I and II: if you already speak some Spanish at home.",
           "Translation and Interpretation I: for Spanish speakers who want to translate as a job.",
           "International Club: {where of international-club}, {days of international-club}, {time of international-club}. You can meet the exchange students there.",
           "Going to college? Check how many years of a language it asks for before you stop."],
    badges=["spanish-mercado", "spanish-charla", "spanish-pistas", "spanish-cuatro"],
)
