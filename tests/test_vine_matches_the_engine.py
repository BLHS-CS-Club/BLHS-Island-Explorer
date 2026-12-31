"""Checks this repo's copies of the engine's python have not drifted.

vine.py, grape.py, the vendored islands and the words of island.json are compared
byte for byte with the game checkout next door. Run `python tools/sync.py` to fix a
failure, and set BLHS_GAME if your game checkout is not in a sibling folder.
"""
import json
import os
import re
import shutil
import subprocess
import unittest

from tools import errors, manifest, sync, vocabulary

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.environ.get("BLHS_GAME") or os.path.join(os.path.dirname(HERE), "AdventureGame")
ENGINE_PY = os.path.join(GAME, "src", "vine", "py")

# whole island folders vendored from the engine, which keeps the master copy
VENDORED_ISLANDS = (
    ("panther-maw", os.path.join("public", "grapes", "panther-maw")),
    ("the-hub", os.path.join("public", "grapes", "the-hub")),
)


class TheCopiesAreTheSameFiles(unittest.TestCase):
    def test_byte_for_byte(self):
        for name, theirs_rel in sync.FROM_ENGINE:
            theirs = os.path.join(GAME, theirs_rel)
            if not os.path.isfile(theirs):
                self.skipTest(
                    "no game checkout at %s. Expected on a member's machine, not on "
                    "Ash's. Set BLHS_GAME if yours is somewhere else." % GAME)
            with self.subTest(file=name):
                with open(theirs, encoding="utf-8") as f:
                    engine = f.read()
                with open(os.path.join(HERE, name), encoding="utf-8") as f:
                    ours = f.read()
                self.assertEqual(
                    ours, engine,
                    "%s has drifted from the engine's copy. Run: python tools/sync.py" % name)


class ThePythonHasTheSameWords(unittest.TestCase):
    """The game runs a small python in the browser, and tools/errors.py has a list of what's in it."""

    ASK = """
const { pathToFileURL } = require('node:url')
import(pathToFileURL(process.argv[1] + '.mjs')).then(async ({ loadMicroPython }) => {
  const py = await loadMicroPython({ url: process.argv[1] + '.wasm', stdout: console.log })
  for (const name of process.argv.slice(2)) py.runPython(`print(*[n for n in sorted(dir(${name === 'str' ? name : `__import__("${name}")`})) if n[0] != "_"])`)
})
"""

    def test_the_words_in_each_of_them(self):
        python = os.path.join(GAME, "node_modules", "@micropython", "micropython-webassembly-pyscript", "micropython")
        if not os.path.isfile(python + ".wasm") or not shutil.which("node"):
            self.skipTest("no game checkout with its node_modules at %s" % GAME)
        said = subprocess.run(["node", "-e", self.ASK, python] + list(errors.SMALL), capture_output=True, text=True, timeout=120)
        self.assertEqual(said.stdout.strip().split("\n"), list(errors.SMALL.values()), said.stderr)


class ThePicturesAreTheSameList(unittest.TestCase):
    def test_the_names(self):
        if not os.path.isdir(ENGINE_PY):
            self.skipTest("no game checkout at %s" % GAME)
        with open(os.path.join(HERE, "pictures.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), sync.pictures(GAME), "Run: python tools/sync.py")


class TheWordsArePutOnThePage(unittest.TestCase):
    def test_the_page_has_every_word(self):
        intents = os.path.join(GAME, vocabulary.INTENTS)
        if not os.path.isfile(intents):
            self.skipTest("no game checkout at %s" % GAME)
        with open(intents, encoding="utf-8") as ts, open(os.path.join(HERE, "vine.py"), encoding="utf-8") as py:
            page = vocabulary.render(ts.read(), py.read())
        with open(vocabulary.DOC, encoding="utf-8") as f:
            self.assertEqual(f.read(), page, "Run: python tools/vocabulary.py")

    def test_every_picture_person_and_place_is_on_the_sheet(self):
        known = vocabulary.pictures()
        self.assertEqual(vocabulary.names_on(vocabulary.SHEET), known["things"] + known["people"] + known["places"],
                         "Run: python tools/vocabulary.py")


class TheVinesOwnIslandsAreTheSameFolders(unittest.TestCase):
    """Compares every file both ways, so a module left behind here shows up too."""

    def test_every_file_is_the_same_file(self):
        for folder, theirs_rel in VENDORED_ISLANDS:
            theirs = os.path.join(GAME, theirs_rel)
            if not os.path.isdir(theirs):
                self.skipTest("no game checkout at %s" % theirs)
            ours = os.path.join(HERE, "islands", folder)
            engine_files = sorted(n for n in os.listdir(theirs)
                                  if os.path.isfile(os.path.join(theirs, n)))
            # the three small files that make the play button work are only on this computer
            our_files = sorted(n for n in os.listdir(ours) if os.path.isfile(os.path.join(ours, n))
                               and n not in ("vine.py", "grape.py", "minigame.py"))
            self.assertEqual(
                our_files, engine_files,
                "islands/%s does not hold the same files as the engine's. "
                "Run: python tools/sync.py" % folder)
            for name in engine_files:
                with self.subTest(island=folder, file=name):
                    with open(os.path.join(theirs, name), encoding="utf-8") as f:
                        engine = f.read()
                    with open(os.path.join(ours, name), encoding="utf-8") as f:
                        mine = f.read()
                    if name == "island.json":
                        # the engine's has every file it found in the folder written on its two lists
                        mine, engine = manifest.for_the_game(manifest.read(ours)), json.loads(engine)
                        mine["modules"].sort()
                        engine["modules"].sort()
                    self.assertEqual(
                        mine, engine,
                        "islands/%s/%s has drifted from the engine's copy. "
                        "Run: python tools/sync.py" % (folder, name))


class TheRowsAreTheSameRows(unittest.TestCase):
    """An island's line in the game's list, which play.py writes here and the game writes when it gets built."""

    def test_every_island_has_the_same_one(self):
        theirs = os.path.join(GAME, "public", "grapes", "islands.json")
        if not os.path.isfile(theirs):
            self.skipTest("no game checkout at %s" % GAME)
        with open(theirs, encoding="utf-8") as f:
            engine = {i["folder"]: i for i in json.load(f)["islands"]}
        ours = [i for i in map(manifest.read, manifest.islands()) if i.folder not in manifest.OWN]
        self.assertEqual([i.folder for i in ours], list(engine))
        for isle in ours:
            with self.subTest(island=isle.folder):
                self.assertEqual(
                    manifest.row(isle, isle.shape), engine[isle.folder],
                    "The game has another islands/%s. Run there: node scripts/vendor-islands.mjs" % isle.folder)


class TheFormatRulesAgree(unittest.TestCase):
    """tools/words.json and the engine's grape-source.ts hold the same format rules."""

    SOURCE = os.path.join(ENGINE_PY, "grape-source.ts")

    def setUp(self):
        if not os.path.isfile(self.SOURCE):
            self.skipTest("no game checkout at %s" % self.SOURCE)
        with open(self.SOURCE, encoding="utf-8") as f:
            self.ts = f.read()

    def strings(self, block):
        """every 'quoted' name inside a named const's braces or brackets"""
        m = re.search(r"(?:const|export const)\s+%s\s*=\s*(?:new Set\()?\[(.*?)\]" % block,
                      self.ts, re.S)
        self.assertIsNotNone(m, "no %s in grape-source.ts" % block)
        return sorted(re.findall(r"'([^']+)'", m.group(1)))

    def number(self, name):
        m = re.search(r"(?:const|export const)\s+%s\s*=\s*([\d_ *]+)" % name, self.ts)
        self.assertIsNotNone(m, "no %s in grape-source.ts" % name)
        return eval(m.group(1).replace("_", ""))       # noqa: S307 - our own source

    def test_the_reserved_names_are_the_same_list(self):
        ours = manifest.WORDS["python"] + [f[:-3] for f in manifest.WORDS["brought"]]
        self.assertEqual(self.strings("TAKEN"), sorted(set(ours)))

    def test_the_engine_owned_names_are_the_same_list(self):
        self.assertEqual(self.strings("ENGINE_OWNED"), sorted(manifest.WORDS["brought"]))

    def test_the_most_files_an_island_can_have(self):
        self.assertEqual(self.number("MAX_MODULES"), manifest.MAX_MODULES)


class TheAskablePathsAreTheSameList(unittest.TestCase):
    """The paths get() documents, the engine answers and the pump serves are one list."""

    def setUp(self):
        try:
            from tests import pump
        except ImportError:
            import pump
        self.pump = pump
        engine = os.path.join(GAME, "src", "game", "intent-engine.ts")
        if not os.path.exists(engine):
            self.skipTest("the engine repo is not next door, so there is nothing to cross")
        with open(engine, encoding="utf-8") as f:
            self.ts = f.read()

    def test_the_engine_answers_exactly_what_get_documents(self):
        m = re.search(r"const READABLE_PATHS: Record<RunPath, true> = \{(.*?)\}", self.ts, re.S)
        self.assertIsNotNone(m, "intent-engine.ts has no READABLE_PATHS table to cross")
        theirs = set(re.findall(r"([a-z_]{2,20}): true", m.group(1)))
        self.assertEqual(theirs, self.pump.askable())

    def test_the_pump_holds_a_value_for_every_path(self):
        self.assertEqual(set(self.pump.FRESH_RUN), self.pump.askable())


if __name__ == "__main__":
    unittest.main()
