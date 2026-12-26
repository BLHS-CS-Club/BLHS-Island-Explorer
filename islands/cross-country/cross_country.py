"""Cross country, four years of it. Every year is another day and another way to run."""
from five import Five
from state import State
from mud import Mud
from shoe import Shoe


def race(year):
    return (Shoe, Mud, Five, State)[year - 1](year)
