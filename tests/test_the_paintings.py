"""The paintings of the finished islands only open in the game, because everybody can see this folder on GitHub. What a host looks like isn't in there either."""
import glob
import os
import re
import unittest

from tests import pump
from tools import manifest

# the ones from before paintings got locked. they all get locked on the same day, and until then they can be open
FIRST = {"ap-human-geo", "atc", "band", "robotics", "spanish", "track-field"}


def paintings(island):
    """Every picture in its folder that's more than a dot or a button."""
    found = [f for end in ("png", "webp") for f in glob.glob(os.path.join(pump.ISLANDS, island, "**", "*." + end), recursive=True)]
    return [f for f in found if os.path.getsize(f) >= 2048]


def host_in(text):
    """What a paint.txt says under HOST, found the same way as in scripts/islands/things.mjs in the engine."""
    words, here = [], False
    for line in text.lstrip("\ufeff").splitlines():
        head = re.fullmatch(r"\s*#*\s*([A-Za-z]+)\s*(?::\s*(.*))?", line)
        if head and head.group(1).upper() in manifest.HEADINGS and (head.group(1).isupper() or head.group(2) == ""):
            here, line = head.group(1).upper() == "HOST", head.group(2) or ""
        if here:
            words += line.split()
    return " ".join(words)


class ThePaintings(unittest.TestCase):
    def test_no_painting_of_a_finished_island_is_open(self):
        islands = {os.path.basename(folder) for folder in manifest.in_the_game()}
        still_open = {i for i in islands if not all(map(pump.locked, paintings(i)))}
        untouched = {i for i in FIRST & islands if not any(map(pump.locked, paintings(i)))}
        if untouched == FIRST and "GITHUB_ACTIONS" not in os.environ:
            still_open -= FIRST
        self.assertEqual(sorted(still_open), [], "Lock them in the game's folder: npm run island lock")

    def test_no_finished_island_says_how_its_host_looks(self):
        for path in [os.path.join(folder, "paint.txt") for folder in manifest.in_the_game()]:
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8") as f:
                self.assertIn(host_in(f.read()), ("", "The host is painted already."),
                              "That's somebody's teacher, so take it out of %s in the game's folder: npm run island lock" % os.path.relpath(path, pump.ISLANDS))


if __name__ == "__main__":
    unittest.main()
