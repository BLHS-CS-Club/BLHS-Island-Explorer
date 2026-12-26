"""The names of the spots and the walks on the map that's in the game right now, for VS Code.

play.py writes them into two files in .vscode/typings. VS Code looks in there for what `from vine import guide_to` brings along,
and then it shows the names while somebody types guide_to(" or @on_talk(". Python itself never reads those files.
"""
import ast
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AT = os.path.join(REPO, ".vscode", "typings")

# what a word in vine.py or grape.py calls the thing it wants, and which names fit there
TAKES = dict({arg: "Spot" for arg in ("anchor", "to", "at", "host", "actor")}, who="Who", path="Walk", shot="Shot", walks="Line", does="Does", pace="Pace")
# the spot in enter() is on another map, get() wants something else, and view() has names of its own
OTHERS = {("enter", "at"), ("get", "path"), ("view", "shot")}
TOP = """# play.py writes this file, so VS Code can show you the names on your map while you type.
# It gets a new one every time your map changes, and what you write in here does nothing.
from typing import Any, Literal
"""


def on_the_map(path):
    """The names in a map.json, as (spots, walks, shots)."""
    try:
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return [], [], []
    return tuple(list(dict.fromkeys(x["name"] for x in m.get(part) or () if isinstance(x, dict) and isinstance(x.get("name"), str) and x["name"]))
                 for part in ("anchors", "paths", "framings"))


def does():
    """What somebody who stands somewhere can do all day, out of grape.py."""
    with open(os.path.join(REPO, "grape.py"), encoding="utf-8") as f:
        return next((list(ast.literal_eval(n.value)) for n in ast.parse(f.read()).body if isinstance(n, ast.Assign) and n.targets[0].id == "_DOES"), [])


def written(source, names):
    """The file for one module: every word in it with what it takes, and the names of the map in the places where they fit."""
    spots, walks, shots = names
    out = [TOP]
    for word, there in (("Spot", spots), ("Who", spots + ["thor"]), ("Walk", walks), ("Shot", shots), ("Line", walks + ["anywhere"]), ("Does", does()), ("Pace", ["walk", "run"])):
        out.append("%s = %s" % (word, "Literal[%s]" % ", ".join(map(repr, there)) if there else "str"))
    for node in ast.parse(source).body:
        if not isinstance(node, ast.FunctionDef) or node.name.startswith("_"):
            continue
        said = ast.get_docstring(node, clean=False)
        if node.args.kwarg and node.name == "game":
            # the walk of a game is one of its settings, and VS Code only knows about it when it's written down
            node.args.kwonlyargs, node.args.kw_defaults = [ast.arg("path")], [ast.Constant(None)]
        for arg in node.args.args + node.args.kwonlyargs:
            fits = None if (node.name, arg.arg) in OTHERS else TAKES.get(arg.arg)
            arg.annotation = ast.Name(fits or "Any")
        node.returns, node.decorator_list = ast.Name("Any"), []
        node.body = [ast.Expr(ast.Constant(said))] if said else [ast.Expr(ast.Constant(...))]
        out.append("\n" + ast.unparse(node))
    # a word that's newer than this file isn't a mistake
    out.append("\ndef __getattr__(name: str) -> Any: ...")
    return "\n".join(out) + "\n"


def offer(path, at=None):
    """Writes the names of a map down for VS Code, when they aren't the ones that are there already."""
    names = on_the_map(path)
    for module in ("vine", "grape"):
        with open(os.path.join(REPO, module + ".py"), encoding="utf-8") as f:
            new = written(f.read(), names)
        file = os.path.join(at or AT, module + ".pyi")
        try:
            with open(file, encoding="utf-8") as f:
                if f.read() == new:
                    continue
        except OSError:
            os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
