# Episode 016 — Why astronauts float: orbit is free fall (apparent weightlessness). Physics (AP Physics 1, Unit 2: Force and
# Translational Dynamics — gravitational force/field and circular motion). Format B (MISCONCEPTION-FIRST). 8-bit Thursday look. Male voice.
# No named characters, no people drawn: the station and a floating ball are drawn as plain pixel objects.
# Science check: gravity at ISS altitude (~400-420 km) is g*(R/(R+h))^2 = 88-89% of surface g ("nearly ninety percent").
# The ISS orbits at ~7.66 km/s = ~4.8 mi/s ("almost five miles every second"). In orbit the station and everything in it are in
# free fall: gravity is the only significant force, all objects accelerate together, so nothing presses on the floor (a scale reads 0):
# apparent weightlessness. It never hits the ground because its sideways speed carries it forward while it falls; Earth's surface
# curves away beneath it as fast as it falls. The Moon is held in orbit by the same gravity. Myth busted: "there's no gravity in space".
# Big picture: gravity holds every orbit together; an orbit is falling around Earth.
BEATS = [
    ("hook",     "Astronauts don't float because gravity is gone. They're falling."),
    ("big",      "Gravity holds every orbit together. An orbit is just falling around Earth."),
    ("answer",   "At the station, gravity is still nearly ninety percent as strong. The crew and station fall together."),
    ("hook2",    "Here's what your AP Physics exam tests. Why don't they hit the ground?"),
    ("sideways", "The station zooms sideways, almost five miles every second."),
    ("curve",    "It falls, but Earth's surface curves away just as fast."),
    ("together", "Everything inside falls together, so nothing presses on the floor."),
    ("title",    "That's apparent weightlessness."),
    ("rule",     "For your exam, gravity never turns off in orbit."),
    ("callback", "So the Moon and the station are both falling around Earth."),
    ("cta",      "Save this for your next physics test."),
]
PH = {}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
    R, h = 6371, 410
    print('g ratio', (R / (R + h)) ** 2, 'mi/s', 7.66 / 1.609)
