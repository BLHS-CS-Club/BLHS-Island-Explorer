"""The postcards: where each one was taken and what in the picture gives it away."""

# the pictures in cards.png, left to right and top to bottom
CARDS = """giza paris newyork venice sydney greatwall
rio taj rainier machu banaue kinderdijk
lofoten mongolia ait ganvie nairobi coober
lapaz chichen fuji antarctica""".split()

# the same places cut in half, for when two of them come at once
HALVES = "giza chichen venice ganvie machu banaue ait coober fuji rainier".split()

# what to call it, latitude, longitude, the country that lights up, and what gave it away
PLACES = {
    "giza": ("Giza, Egypt", 29.98, 31.13, "Egypt",
             "Farms here stay next to the Nile. Everything past it is desert."),
    "paris": ("Paris, France", 48.86, 2.35, "France",
              "Most people here live in apartments because land in a big city costs a lot."),
    "newyork": ("New York City", 40.7, -74.0, "United States",
                "Manhattan is a small island. People had to build up instead of out."),
    "venice": ("Venice, Italy", 45.44, 12.33, "Italy",
               "You can't drive in Venice. People walk or take a boat."),
    "sydney": ("Sydney, Australia", -33.87, 151.21, "Australia",
               "Most people in Australia live near the coast because the middle is so dry."),
    "greatwall": ("The Great Wall, China", 40.43, 116.57, "China",
                  "This was a border. Soldiers kept watch from the towers."),
    "rio": ("Rio de Janeiro, Brazil", -22.95, -43.2, "Brazil",
            "The city is squeezed in between the mountains and the beach."),
    "taj": ("The Taj Mahal, India", 27.17, 78.04, "India",
            "An emperor built it as a tomb for his wife."),
    "rainier": ("Mount Rainier, Washington", 46.85, -121.76, "United States",
                "You can see it from Bonney Lake."),
    "machu": ("Machu Picchu, Peru", -13.16, -72.55, "Peru",
              "The Inca cut steps into the mountain so they could farm up here."),
    "banaue": ("Banaue, Philippines", 16.92, 121.06, "Philippines",
               "Rice grows on steps here because the hills are steep."),
    "kinderdijk": ("Kinderdijk, Netherlands", 51.88, 4.64, "Netherlands",
                   "The land here is lower than the sea. Windmills pumped the water out."),
    "lofoten": ("Lofoten, Norway", 68.0, 13.5, "Norway",
                "Fishermen put their houses on poles, right next to their boats."),
    "mongolia": ("The steppe, Mongolia", 47.0, 103.0, "Mongolia",
                 "Herders follow the grass. Their homes come apart and go with them."),
    "ait": ("Ait Benhaddou, Morocco", 31.05, -7.13, "Morocco",
            "Thick mud walls keep the houses cool in the desert."),
    "ganvie": ("Ganvie, Benin", 6.47, 2.42, "Benin",
               "The whole town stands in a lake. People go shopping by boat."),
    "nairobi": ("Nairobi, Kenya", -1.37, 36.86, "Kenya",
                "The giraffes live in a national park right next to the city."),
    "coober": ("Coober Pedy, Australia", -29.01, 134.75, "Australia",
               "It gets so hot here that about half the town lives underground."),
    "lapaz": ("La Paz, Bolivia", -16.5, -68.15, "Bolivia",
              "The city is so steep that people ride cable cars to work."),
    "chichen": ("Chichen Itza, Mexico", 20.68, -88.57, "Mexico",
                "The pyramid has 365 steps, one for each day of the year."),
    "fuji": ("Mount Fuji, Japan", 35.36, 138.73, "Japan",
             "Most of Japan is mountains. People live close together on the flat parts."),
    "antarctica": ("Antarctica", -68.58, 77.97, "Antarctica",
                   "Scientists stay here for a few months. Their house has legs so the snow blows under it."),
}

# the first year has places you know from pictures, and the last card is always home
EASY = "giza paris newyork venice sydney greatwall rio taj".split()
HARD = "machu banaue kinderdijk lofoten mongolia ait ganvie nairobi lapaz".split()

# places that look alike, and how to tell them apart
PAIRS = [
    ("giza", "chichen", "In Egypt the pyramids stand in the desert. In Mexico there are stairs up the side and jungle all around."),
    ("venice", "ganvie", "Venice is stone houses on small islands. In Ganvie the houses are wood and stand on poles in a lake."),
    ("banaue", "machu", "Both cut steps into steep hills to farm. In the Philippines the steps are full of water for rice."),
    ("coober", "ait", "Both keep out the heat. In Australia people dig into the rock, and in Morocco the walls are thick mud."),
]
LAST_PAIR = ("fuji", "rainier", "Both are volcanoes with snow on top. Japan has the fast train, and you know the other one from home.")
