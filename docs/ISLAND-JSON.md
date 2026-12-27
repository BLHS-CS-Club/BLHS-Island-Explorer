# Filling in island.json

You only need `name` and `about` to start. Before your island goes in the game, `check` tells you what's missing.

| Key | What to write |
| --- | --- |
| `name` | The name of your island, up to 30 letters |
| `about` | One sentence about it, up to 100 letters |
| `later_years` | One sentence each for years 2, 3 and 4 |
| `map` | Its map in MAPVIS. `new` fills this in |
| `spot` | Its spot on the ocean. `new` fills this in |
| `kind` | `"club"`, `"sport"` or `"class"` |
| `classes` | The classes it covers, like `["spanish-1", "spanish-2"]` |
| `every_year` | `true` if you can take the class every year, like Band |
| `run_by` | `"{who}"`, and the game fills in the teacher |
| `owner` | Your nickname. Anyone can see this on GitHub |
| `source` | Where you found your information |
| `facts` | What it is, when it meets and how to join |
| `badges` | The names of the badges, one for each year |
| `people_say` | What students say to you after the game, up to 90 letters. `great` and `good` have one line for each year, `rough` has one line |

[examples/skeleton](../examples/skeleton/island.json) is filled in all the way.

## School years

Clubs and sports have four years. A class has as many as you can take it, so Calculus has two.

Every year the host says something new and the game gets a new rule. [examples/13-four-years](../examples/13-four-years/island.py) shows how. Press 1 to 4 in the corner of the game to switch years.

## Dates

Put a last day on anything that's only true for a while:

```python
yield say(until("2027-04-18", "The play is this Friday.", "Ask me about the next play."), who="host")
```

After April 18 it says the second line. Import `until` from `vine`, the same as `say`.

In `island.json` it goes next to the text:

```json
{"text": "The play is from April 16 to 18, 2027.", "source": "the school's website", "until": "2027-04-18"}
```

## Teachers, rooms and times

These change every year, so don't type them out. Put one of these in instead, and the game fills it in:

```python
yield say("We meet {days} in {where}.", who="host")
```

| Write this | On the Band island it says |
| --- | --- |
| `{host}` | Mr. Cain |
| `{who}` | Brandon Cain |
| `{days}` | Tuesdays |
| `{a day}` | a Tuesday |
| `{time}` | 2:30 to 3:30 |
| `{start time}` | 2:30 |
| `{when}` | Tuesdays, 2:30 to 3:30 |
| `{where}` | room 506 |
| `{days of choir-club}` | Mondays and Tuesdays |

`{principal}`, `{athletic director}`, `{office}` and `{asb price}` work on every island. In an f-string you need two brackets, like `{{host}}`.

They come from `this-year.json`. If your club isn't in there, ask an officer.
