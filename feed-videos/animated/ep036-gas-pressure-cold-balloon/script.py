# Episode 036 — Gas pressure and the kinetic molecular theory: why a balloon shrinks in the cold (AP Chemistry, Unit 3:
# Properties of Substances and Mixtures, topics 3.4 Ideal Gas Law and 3.5 Kinetic Molecular Theory). Chemistry.
# Format C (QUIZ / PAUSE-AND-PREDICT). Normal look (Wednesday). Male voice. No faces, no names. Big picture first.
# Standard opening from Dec 23, 2026: everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with
# the search phrase ("gas pressure") -> lesson (big picture, quiz with countdown, answer, exam hook, details, exam rule)
# -> callback to the opening scene -> CTA.
# Science check (KMT): a gas is particles in constant random motion with lots of empty space; gas pressure comes from
# particles colliding with the container walls. Kelvin temperature is proportional to the particles' average kinetic
# energy, so warmer particles move faster and hit the walls harder and more often. A party balloon's inside pressure stays
# close to the outside air pressure (it's flexible), so when the air inside cools, the collisions weaken and the balloon
# shrinks until the pressures balance again; warm it back up and it returns to its size (same air, no air added).
# Charles's law: at constant pressure (and a fixed amount of gas), volume is proportional to Kelvin temperature (V/T const).
BEATS = [
    ("moment",   "Leave a balloon in a cold car, and it shrinks."),
    ("why",      "Here's why. Cold slows down the air particles inside."),
    ("bridge",   "So how does gas pressure work?"),
    ("big",      "Pressure is gas particles crashing into the walls."),
    ("quiz",     "Bring the balloon back inside. What happens?"),
    ("answer",   "It grows back. No air got in or out."),
    ("hook2",    "Here's what your AP Chem exam tests. What is temperature, really?"),
    ("temp",     "Temperature tracks how fast the particles move."),
    ("hits",     "Warmer particles hit harder and more often, so the balloon stretches."),
    ("title",    "That's the kinetic molecular theory."),
    ("rule",     "For your exam: at constant pressure, volume rises with Kelvin temperature."),
    ("callback", "In the cold car, slower particles pushed less, so the balloon shrank."),
    ("cta",      "Save this for your next chem exam."),
]
PH = {'AP': 'ˌeɪpˈiː'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
