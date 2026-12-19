# Episode 025 — Conservation of energy: a roller coaster runs on height (AP Physics 1, Unit 3: Work, Energy, and Power).
# Physics. Format C (QUIZ / PAUSE-AND-PREDICT). Normal look (Saturday). Male voice. No faces, no names. Big picture first.
# Science check: after the lift hill a classic coaster coasts (no engine pushes it on the hills); gravity does the work.
# Gravitational potential energy U = mgh is stored by height; kinetic energy K = 1/2 mv^2 is energy of motion.
# Energy is conserved: it is never created or destroyed, only changes form/transfers. Starting from (near) rest at the top
# of the first hill, the cart's total mechanical energy is mgh0, so it can never rise above h0 (that would need K < 0).
# Without friction/air resistance: U + K = constant (mechanical energy conserved). Real track: friction and drag turn some
# into thermal energy (heat) and sound, so each later hill must be lower than the first.
# Myth busted: "a coaster needs an engine to get over the hills". Hook is about the hills AFTER the lift (chain lift = motor).
BEATS = [
    ("hook",     "A roller coaster doesn't need an engine on the hills. Height is its fuel."),
    ("big",      "That's conservation of energy. Energy never disappears, it changes form."),
    ("quiz",     "Can the second hill be taller than the first?"),
    ("answer",   "No. The coaster can't climb higher than where it started."),
    ("hook2",    "Here's what your AP Physics exam tests. Where does the energy go?"),
    ("pe",       "At the top, it's potential energy, stored in height."),
    ("ke",       "Rolling down, it becomes kinetic energy, energy of speed."),
    ("title",    "It's called conservation of mechanical energy."),
    ("rule",     "For your exam: without friction, potential plus kinetic stays constant."),
    ("callback", "Friction turns some into heat, so each hill is lower. Energy just changes form."),
    ("cta",      "Save this for your next physics test."),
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
