# Episode 033 — Buoyancy and Archimedes' principle: why a steel ship floats but a steel bolt sinks (AP Physics 1, Unit 8: Fluids,
# buoyant force under "Fluids and Newton's Laws"). Physics. Format A (EXPLAINER). Normal look (Sunday). Male voice. No faces, no names.
# Standard opening from Dec 23, 2026: everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with the
# search phrase -> lesson (big picture, answer, exam hook, details, exam rule) -> callback to the opening scene -> CTA.
# Science check: water pressure grows with depth, so a fluid pushes up harder on an object's bottom than down on its top: the net
# upward push is the buoyant force. Archimedes' principle: F_b = weight of the fluid displaced = rho_fluid * V_displaced * g.
# Solid steel (~7.85 g/cm^3) is ~7.9x denser than water (1.00 g/cm^3): a bolt displaces only its own volume of water, which weighs
# ~1/7.9 of the bolt -> net force down -> sinks. A hollow steel hull (steel + air inside) has an average density below water's;
# it sinks deeper until the displaced water weighs as much as the whole ship, then F_b = weight and it floats (net force zero).
BEATS = [
    ("moment",   "Drop a steel bolt in water, and it sinks. A steel ship floats."),
    ("why",      "Here's why. The ship's shape pushes aside far more water."),
    ("bridge",   "So what is buoyancy?"),
    ("big",      "Water pushes up on anything in it. That push is the buoyant force."),
    ("answer",   "It equals the weight of the water pushed aside."),
    ("hook2",    "Here's what your AP Physics exam tests: when does it float?"),
    ("title",    "That's Archimedes' principle."),
    ("bolt",     "A bolt pushes aside a little water, lighter than the bolt. It sinks."),
    ("hull",     "A hollow hull pushes aside tons of water."),
    ("settle",   "The ship settles until that water weighs as much as the ship. Then it floats."),
    ("callback", "Same steel, different shape, so the ship stays up."),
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
