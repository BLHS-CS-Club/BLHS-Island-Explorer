"""The nine ads he flies: their lines, and where the lanterns hang on them."""
import math

DOWN = 6        # the whole picture hangs this much lower than its numbers say
GAP = 44        # from one lantern to the next


def arc(cx, cy, rx, ry, a, b):
    """A piece of a circle from the angle a to the angle b. 0 is right and 90 is down."""
    n = max(3, int(abs(b - a) * (rx + ry) / 2 * math.pi / 180 / 8))
    out = []
    for i in range(n + 1):
        w = math.radians(a + (b - a) * i / n)
        out.append((cx + rx * math.cos(w), cy + DOWN + ry * math.sin(w)))
    return out


def line(*spots):
    out = []
    for (x, y), (u, v) in zip(spots, spots[1:]):
        n = max(1, int(math.sqrt((u - x) ** 2 + (v - y) ** 2) / 8))
        out += [(x + (u - x) * i / n, y + DOWN + (v - y) * i / n) for i in range(n)]
    return out + [(spots[-1][0], spots[-1][1] + DOWN)]


def curve(*spots):
    """A soft line through all of these spots."""
    out = []
    for i in range(len(spots) - 1):
        a, b, c, d = spots[max(0, i - 1)], spots[i], spots[i + 1], spots[min(len(spots) - 1, i + 2)]
        n = max(2, int(math.sqrt((c[0] - b[0]) ** 2 + (c[1] - b[1]) ** 2) / 8))
        for j in range(n):
            t = j / n
            out.append(tuple([0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                     + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t) + (DOWN if k else 0) for k in (0, 1)]))
    return out + [(spots[-1][0], spots[-1][1] + DOWN)]


# every row is one line he can fly without letting go of Space
ADS = {
    "donut": [arc(320, 146, 88, 84, -90, 270), arc(320, 144, 33, 31, -90, 270)],
    "ball": [arc(320, 144, 88, 86, 180, 540), line((408, 144), (232, 144)), arc(204, 144, 78, 96, -42, 42),
             arc(436, 144, 78, 96, 138, 222)],
    # one single line: round, straight up, over, dive and round
    "note": [arc(232, 196, 34, 25, 0, -360) + line((266, 188), (266, 84), (406, 62), (406, 170)) + arc(372, 178, 34, 25, 0, 360)],
    "paw": [arc(320, 186, 62, 46, -160, 200), arc(238, 138, 26, 31, 90, 450), arc(290, 92, 26, 32, 90, 450),
            arc(350, 92, 26, 32, 90, 450), arc(402, 138, 26, 31, 90, 450)],
    "fish": [arc(332, 176, 108, 84, 205, 335) + arc(332, 116, 108, 84, 25, 155),
             line((234, 146), (178, 96), (190, 146), (178, 196), (234, 146)), arc(330, 146, 60, 46, -40, 40)],
    "mask": [curve((320, 84), (362, 78), (398, 66), (412, 84), (412, 126), (398, 172), (366, 214), (320, 234), (274, 214), (242, 172), (228, 126), (228, 84),
                   (242, 66), (278, 78), (320, 84)),
             arc(276, 138, 25, 19, 185, 355), arc(364, 138, 25, 19, 185, 355), arc(320, 164, 52, 38, 0, 180) + arc(320, 164, 52, 12, 180, 0)],
    "robot": [line((238, 96), (402, 96), (402, 208), (238, 208), (238, 96)), arc(284, 140, 19, 19, 180, 540),
              arc(356, 140, 19, 19, 180, 540), line((276, 184), (364, 184)), line((296, 56), (320, 96), (344, 56))],
    "cap": [line((208, 112), (320, 64), (432, 112), (320, 160), (208, 112)),
            line((256, 136), (256, 180)) + arc(320, 180, 64, 26, 180, 0) + line((384, 180), (384, 136)),
            line((320, 112), (410, 128), (410, 214))],
    # her whole head is one line, from the chin around both ears and back
    "panther": [curve((320, 234), (276, 229), (236, 208), (212, 176), (206, 140), (216, 106), (222, 74), (236, 42), (262, 56), (286, 76), (320, 72),
                      (354, 76), (378, 56), (404, 42), (418, 74), (424, 106), (434, 140), (428, 176), (404, 208), (364, 229), (320, 234)),
                curve((302, 142), (287, 121), (261, 116), (240, 128), (249, 148), (276, 154), (302, 142)),
                curve((338, 142), (353, 121), (379, 116), (400, 128), (391, 148), (364, 154), (338, 142)),
                curve((258, 188), (268, 206), (294, 212), (320, 194), (346, 212), (372, 206), (382, 188)),
                line((300, 166), (340, 166), (320, 186), (300, 166))],
}


# how they lie on the sheet. the browser's Python forgets the order of a dictionary, so it's written down here
ORDER = "donut ball note paw fish mask robot cap panther".split()


class Stroke:
    """One line of an ad: where its lanterns hang, and the piece of smoke that goes from each of them to the next.

    spots are the lanterns, ring is True when the line ends where it began, and parts has
    (this one, the next one, the points between them) for every piece of smoke.
    """

    def __init__(self, way):
        far, last = 0, way[0]
        marks = [0]
        for i in range(1, len(way)):
            far += math.sqrt((way[i][0] - last[0]) ** 2 + (way[i][1] - last[1]) ** 2)
            last = way[i]
            if far >= GAP:
                marks.append(i)
                far = 0
        a, b = way[0], way[-1]
        self.ring = abs(a[0] - b[0]) + abs(a[1] - b[1]) < 4
        if self.ring:
            if far < GAP * 0.6 and len(marks) > 3:
                marks.pop()
        elif far > GAP / 2:
            marks.append(len(way) - 1)
        elif far > 0:
            marks[-1] = len(way) - 1
        self.spots = [way[i] for i in marks]
        self.parts = [(k, k + 1, way[marks[k]:marks[k + 1] + 1]) for k in range(len(marks) - 1)]
        if self.ring:
            self.parts.append((len(marks) - 1, 0, way[marks[-1]:]))


def strokes(name):
    return [Stroke(way) for way in ADS[name]]


def middle(points):
    """Where the picture of a piece of smoke goes: the middle of the box around its points."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
