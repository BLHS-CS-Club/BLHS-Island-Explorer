"""Ash says yes to an island, and it goes on main with its map from MAPVIS, or it can't and he hears why."""
import os
import unittest

from tests.test_handing_in import read, write
from tests.test_mapvis import painted
from tests.test_review import GOOD, Reviewing
from tools import mapvis, review


class SayingYes(Reviewing):
    def test_the_island_its_map_and_its_pictures_are_on_main(self):
        self.mapvis.maps["kelp"]["now"] = painted("kelp", art__pot_png=b"a pot", pictures__card_webp=b"a card")
        p = self.hand_in(self.island())
        said = self.review("", "yes")
        self.assertIn("practice/kelp is on main now, with its map and its pictures from MAPVIS.", said)
        self.assertEqual(self.on_main("practice/kelp"), ["practice/kelp/" + f for f in (
            "art/pot.png", "island.json", "island.py", "map/levels.png", "map/map.json", "map/scene.png", "pictures/card.webp")])
        self.assertEqual(self.what_is("practice/kelp/map/scene.png"), "the first scene")
        self.assertEqual(self.what_is("practice/kelp/island.py") + "\n", self.island()["practice/kelp/island.py"])
        # main gets a merge with the pull request in it, and that's how GitHub knows that it's done
        self.assertEqual(self.git(self.hub, "log", "-1", "--format=%P", "main").split()[1], p["headRefOid"])
        self.assertEqual(self.gh.state(p), "MERGED")
        self.assertNotIn("maya", self.git(self.hub, "log", "-1", "--format=%an %B", "main"))

    def test_everything_on_main_stays_and_so_does_his_own_work(self):
        write(self.ash, {"practice/starter/island.py": "he's in the middle of something", "a note.txt": "and this"})
        before = self.git(self.ash, "status", "--porcelain"), self.git(self.ash, "rev-parse", "HEAD"), self.git(self.ash, "branch", "--show-current"), self.on_main()
        self.hand_in(self.island())
        self.review("", "yes")
        self.assertEqual((self.git(self.ash, "status", "--porcelain"), self.git(self.ash, "rev-parse", "HEAD"), self.git(self.ash, "branch", "--show-current")), before[:3])
        self.assertLessEqual(set(before[3]), set(self.on_main()))
        self.assertEqual(read(self.ash, "practice/starter/island.py"), "he's in the middle of something")

    def test_only_what_was_in_the_game_goes_in(self):
        self.hand_in(self.island())

        def newer_map():
            # maya goes on in MAPVIS while he looks, and he didn't come back to the game since then
            self.mapvis.maps["kelp"].update(rev=2, now=painted("kelp", b"nobody looked at this one"))
            return "yes"
        self.review("", newer_map)
        self.assertEqual(self.what_is("practice/kelp/map/scene.png"), "the first scene")

    def test_a_second_time_with_a_newer_map(self):
        self.mapvis.maps["kelp"]["now"] = painted("kelp", art__pot_png=b"a pot")
        self.hand_in(self.island())
        self.review("", "yes")
        self.mapvis.maps["kelp"].update(rev=2, now=painted("kelp", b"the second scene", art__pot_png=b"a better pot"))
        # once from somebody who has what's on main, and once from somebody who never got it
        for since, scene in (("origin/main", b"the second scene"), ("kelp", b"the third scene")):
            self.mapvis.maps["kelp"]["now"] = painted("kelp", scene, art__pot_png=b"pot for " + scene)
            self.mapvis.maps["kelp"]["rev"] += 1
            mapvis._was.asked = None
            old = "kelp" if since == "kelp" else since
            self.hand_in(self.island(hello=scene.decode("ascii")), "kelp", old)
            said = self.review("", "yes")
            self.assertIn("is on main now", said)
            self.assertEqual(self.what_is("practice/kelp/map/scene.png"), scene.decode("ascii"))
            self.assertEqual(self.what_is("practice/kelp/art/pot.png"), "pot for " + scene.decode("ascii"))

    def test_an_island_without_a_map_of_its_own(self):
        self.hand_in(self.island(map="atc-1"))
        self.assertIn("practice/kelp is on main now.", self.review("", "yes"))
        self.assertEqual(self.on_main("practice/kelp"), ["practice/kelp/island.json", "practice/kelp/island.py"])

    def test_the_checks_found_a_mistake(self):
        self.hand_in(self.island(), checks=[dict(GOOD[0], conclusion="FAILURE"), GOOD[1]])

        def not_yet():
            self.assertNotIn("practice/kelp/island.py", self.on_main())
            return "yes anyway"
        said = self.review("", "yes", not_yet)
        self.assertIn("The checks found a mistake. If you want it in anyway, type  yes anyway .", said)
        self.assertIn("practice/kelp/island.py", self.on_main())

    def test_something_newer_came_in_while_he_was_looking(self):
        self.hand_in(self.island())

        def newer():
            self.hand_in(self.island(hello="Something nobody looked at."), since="kelp")
            return "yes"

        def again():
            self.assertNotIn("practice/kelp/island.py", self.on_main())
            self.assertIn("nobody looked at", read(self.show.folder, "island.py"))
            return "yes"
        said = self.review("", newer, again)
        self.assertIn("maya handed in something newer while you were looking, so here's that one.", said)
        self.assertIn("nobody looked at", self.what_is("practice/kelp/island.py"))

    def test_somebody_merged_or_closed_it_on_github(self):
        p = self.hand_in(self.island())

        def closed():
            p["state"] = "CLOSED"
            return "yes"
        self.assertIn("Somebody closed this one on GitHub already.", self.review("", closed))
        self.assertNotIn("practice/kelp/island.py", self.on_main())

    def test_something_else_gets_on_main_at_the_same_moment(self):
        self.hand_in(self.island())
        real, late = review.merged, []

        def merged(pr, came):
            out = real(pr, came)
            if not late:
                late.append(self.from_ash("somebody else was faster", {"minigame.py": "# two\n"}))
            return out
        self.patch(review, merged=merged)
        self.assertIn("is on main now", self.review("", "yes"))
        self.assertEqual((self.what_is("minigame.py"), "practice/kelp/map/scene.png" in self.on_main()), ("# two", True))

    def test_two_people_changed_the_same_lines(self):
        self.from_ash("kelp is here", self.island(hello="From before."))
        self.hand_in(self.island(hello="From maya."))
        self.from_ash("and he fixes something in it", self.island(hello="From him."))
        said = self.review("", "yes")
        self.assertIn("Somebody changed the same lines of practice/kelp on main", said)
        self.assertIn("From him.", self.what_is("practice/kelp/island.py"))

    def test_nobody_may_push_to_main(self):
        # GitHub can lock main, and then it only takes what comes through a pull request
        hook = os.path.join(self.hub, "hooks", "update")
        write(self.hub, {"hooks/update": '#!/bin/sh\nif [ "$1" = refs/heads/main ]; then echo "GH006: Protected branch update failed for refs/heads/main." >&2; exit 1; fi\n'})
        os.chmod(hook, 0o755)
        p = self.hand_in(self.island())
        self.assertIn("is on main now", self.review("", "yes"))
        self.assertIn(("pr", "merge"), [w[:2] for w in self.gh.asked])
        self.assertIn("practice/kelp/map/scene.png", self.on_main())
        self.assertEqual(self.gh.state(p), "MERGED")


class ThereIsNoMap(Reviewing):
    def test_somebody_made_it_outside_of_the_group(self):
        self.mapvis.maps["kelp"]["people"] = ["coral"]
        self.hand_in(self.island())

        def not_yet():
            self.assertNotIn("practice/kelp/island.py", self.on_main())
            return "yes anyway"
        said = self.review("", "yes", not_yet)
        self.assertIn("The map isn't here, because there's no map called kelp in MAPVIS, or it's in a group you aren't in. You can write that to maya, or type  yes anyway ,", said)
        self.assertEqual(self.on_main("practice/kelp"), ["practice/kelp/island.json", "practice/kelp/island.py"])

    def test_mapvis_is_off(self):
        self.mapvis.broken = True
        self.hand_in(self.island())
        self.assertIn("The map isn't here, because MAPVIS doesn't answer right now. Try again in a minute, or type  yes anyway ,", self.review("", "yes", "stop"))
        self.assertNotIn("practice/kelp/island.py", self.on_main())

    def test_connect_works_in_there_too(self):
        mapvis.keep_key(None)
        self.hand_in(self.island())
        self.assertIn("/play?back=", self.review("", "connect", "stop"))
        # it works while he looks at the list too
        self.assertIn("/play?back=", self.review("connect", "stop"))


if __name__ == "__main__":
    unittest.main()
