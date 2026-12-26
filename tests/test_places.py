"""places.json, the list of every place on the sea and who builds it. The CS Club picks from it."""
import os
import unittest

from tests.test_vine_matches_the_engine import GAME, HERE
from tools import manifest, sync


class TheList(unittest.TestCase):
    def test_it_is_the_newest(self):
        if not os.path.isfile(os.path.join(GAME, "scripts", "islands", "places.json")):
            self.skipTest("no game checkout at %s" % GAME)
        with open(os.path.join(HERE, "places.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), sync.places(GAME), "places.json is old. Run: python tools/sync.py")

    def test_every_spot_an_island_can_have_is_in_it_once(self):
        places = manifest.places()
        self.assertEqual(sorted((p["id"], p["kind"]) for p in places), sorted((s["id"], s["kind"]) for s in manifest.SPOTS))
        # nobody knows yet how often people take a class that isn't in the schedule, like Yearbook
        unknown = {s["id"] for s in manifest.SPOTS if s["kind"] == "class" and not s.get("courses")} - set(sync.AGAIN)
        for p in places:
            with self.subTest(place=p["id"]):
                self.assertEqual(list(p), ["id", "name", "kind", "water", "x", "y", "about", "who"] + ([] if p["id"] in unknown else ["years"]))
                self.assertIn(p.get("years"), (None,) if p["id"] in unknown else (1, 2, 3, 4) if p["kind"] == "class" else (4,))
                self.assertIn(p["who"], ("done", "ash", "free"))
                # it's also what a new island says about itself, and only 100 letters fit there
                self.assertRegex(p["about"], r"^[A-Z].{10,98}\.$")

    def test_done_means_it_is_in_the_folder_with_the_finished_ones(self):
        # without the engine too, so GitHub says it when an island gets finished and the list doesn't know yet
        self.assertEqual({p["id"] for p in manifest.places() if p["who"] == "done"}, manifest.finished(), "places.json is old. Run: python tools/sync.py")


if __name__ == "__main__":
    unittest.main()
