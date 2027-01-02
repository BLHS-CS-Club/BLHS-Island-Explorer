"""What's in the meet each year, and how good everybody else is.

A row is a visitor, a teammate and the other visitor. Jumps are in inches, so 200
is 16 ft 8 in.
"""

# the lights come on before the third one
EVENTS = {
    1: ("dash", "long_jump", "hurdle_race"),
    2: ("relay_heat", "triple_jump", "hurdle_race", "cat_chase", "relay_final"),
    3: ("high_jump", "dash", "hurdle_race", "sprint_final"),
    4: ("high_jump", "long_jump", "hurdle_race", "relay_final"),
}
# nobody runs a set time. they stay close to him, but nobody is slower than SLOWEST or faster than FASTEST, in pixels a second
# the first one is hard to beat, and the last one is easy
SLOWEST = {1: (321, 256, 210), 2: (308, 258, 226), 3: (312, 262, 230), 4: (308, 258, 226)}
FASTEST = {1: 362, 2: 370, 3: 374, 4: 378}
# the same with hurdles in the way
HURDLES = (0.925, 0.88, 0.88)
LONG_JUMP = {1: (234, 180, 150), 4: (218, 188, 156)}
TRIPLE_JUMP = {2: (366, 356, 343)}
HIGH_JUMP = {3: (66, 58, 54), 4: (68, 60, 56)}
# how fast the other team's last runner is at the end of a final
KICKS = {2: 377, 3: 379, 4: 390}
# how many seconds something new waits for him before it goes by itself, and how many once he has seen that
PATIENCE = (7, 1.2)
