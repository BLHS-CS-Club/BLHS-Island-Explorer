"""The twelve molecules, and the model of one that turns on its string."""
import math
import random

from minigame import Actor, Box, Words

# the colors of a stick: his atom fits here, it needs another atom, it has one already
FREE, DIM, TAKEN = "#ffe066", "#7d7348", "#8c919c"
# what every atom looks like, and half of how wide it is
ATOMS = {"H": ("hydrogen", 13), "O": ("oxygen", 18), "C": ("carbon", 19), "N": ("nitrogen", 18), "Cl": ("chlorine", 21), ".": (None, 0)}
# every model: how it's written, its name, something true about it, the color in its jar, what flies around when it's done and
# how that sounds, and how it's built.
# "H0-38" is a hydrogen on part 0, turned 38 degrees from the way that one points. With = it's a double stick, with ~ half a
# stick, and with * a stick nobody sees. The first part is there from the start, and so is everything with a +. A dot has no atom
MODELS = [
    ("H₂O", "Water", "Lake Tapps is full of it.", "#4f9be0", "drops", "splash", "O H0-38 H0-142"),
    ("CO₂", "Carbon dioxide", "It's the bubbles in soda.", "#b4bac6", "smoke", "cork_pop", "C O0=0 O0=180"),
    ("CH₄", "Methane", "It's what burns on a gas stove.", "#6f8cff", "sparks", "burner", "C H0-0 H0-90 H0-180 H0-270"),
    ("O₂", "Oxygen", "On top of Mount Rainier you'd get 40 percent less of it.", "#9fd0ff", "sparks", "blow", "O O0=0"),
    ("NH₃", "Ammonia", "It stinks, and farmers grow food with it.", "#9be089", "smoke", "aww", "N H0-90 H0-210 H0-330"),
    ("HCl", "Hydrogen chloride", "In water it's the acid in your stomach.", "#ff9c86", "smoke", "burner", "Cl H0-180"),
    ("H₂O₂", "Hydrogen peroxide", "It foams when it turns into water and oxygen.", "#bff2e6", "drops", "bottle", ". O0~180+ O0~0 H1-82 H2-82"),
    ("CH₃OH", "Methanol", "Some race cars run on it.", "#dcb4ff", "sparks", "motor", ". C0~180+ O0~0 H1-0 H1-90 H1-270 H2-72"),
    ("HOCl", "Hypochlorous acid", "It keeps swimming pools clean.", "#d2e650", "drops", "splash_big", "O Cl0-0 H0-257"),
    ("CH₃COOH", "Acetic acid", "It's the vinegar in everybody's first volcano.", "#e39a52", "drops", "wash",
     ". C0~180+ C0~0+ H1-0 H1-90 H1-270 O2=60 O2-300 H7-287"),
    ("C₃H₈", "Propane", "It's in the tank under a grill.", "#ffd070", "sparks", "burner",
     "C C0-0+ C0-180+ H0-90 H0-270 H1-0 H1-90 H1-270 H2-0 H2-90 H2-270"),
    ("C₆H₁₂O₆", "Glucose", "Plants make this sugar with light.", "#fff2c4", "confetti", "crowd",
     ". O0*0+ C0*60+ C0*120+ C0*180+ C0*240+ C0*300+ .1-120+ .2-120+ .3-120+ .4-120+ .5-120+ .6-120+ O2-28+ O3-28+ O4-28+ O5-28+ "
     "C6-28+ O17-0+ H2-332 H3-332 H4-332 H5-332 H6-332 H13-0 H14-0 H15-0 H16-0 H17-90 H17-270 H18-0"),
]
SUGAR = len(MODELS) - 1


class Model:
    """One molecule on a string. The atoms that aren't there yet can't be seen, only the sticks for them."""

    def __init__(self, n, x, speed):
        self.n, self.x, self.y, self.turn, self.speed, self.parts = n, x, 116, random.randint(0, 359), speed, []
        self.formula, self.name, self.about, self.color, self.bits, self.noise, plan = MODELS[n]
        long, size = (22, 0.6) if n == SUGAR else (41, 1) if len(plan) > 60 else (46, 1)
        self.extra = [Box(x, self.y, 2, self.y, "#3a3f4a", layer="floor"), Words("%s  %s" % (self.formula, self.name), x, 197, plate=True)]
        for word in plan.split():
            mark = next((m for m in "-=~*" if m in word), None)
            kind, way = word.split(mark) if mark else (word, "0")
            stem = self.parts[int(kind.strip("HOCNl."))] if mark else None
            kind, here = kind.strip("0123456789"), not mark or "+" in way
            picture, r = ATOMS[kind]
            p = Actor(picture, shadow=False, scale=r * size / 17, alpha=1 if here else 0, kind=kind, r=r * size, here=here, stem=stem,
                      way=int(way.strip("+")), long=long / 2 if mark == "~" else long, name=Words(kind if here and r and size == 1 else ""))
            p.sticks = [Box(0, 0, 5, p.long, TAKEN if here else FREE, layer="floor", off=off) for off in {"=": (-5, 5), "*": ()}.get(mark, (0,)) if stem]
            self.extra += [p.name] + p.sticks
            self.parts.append(p)
        self.place()

    def place(self):
        """Puts everything where it is now, one part after the other."""
        for p in self.parts:
            p.to = p.stem.to + p.way if p.stem else self.turn
            c, s = math.cos(math.radians(p.to)), math.sin(math.radians(p.to))
            p.u, p.v = (p.stem.u + p.long * c, p.stem.v + p.long * s) if p.stem else (self.x, self.y)
            p.x, p.y, p.name.x, p.name.y = p.u, p.v + p.r, p.u, p.v + 6
            for one in p.sticks:
                one.x, one.y, one.angle = p.stem.u - one.off * s, p.stem.v + one.off * c, p.to + 90

    def free(self):
        return [p for p in self.parts if not p.here and p.stem.here]
