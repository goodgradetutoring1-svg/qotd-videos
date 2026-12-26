# Episode 032 — Entropy and Gibbs free energy: why an instant cold pack gets cold on its own (AP Chemistry, Unit 9:
# Applications of Thermodynamics, topics 9.1 Introduction to Entropy, 9.3 Gibbs Free Energy and Thermodynamic Favorability).
# Chemistry. Format B (MISCONCEPTION-FIRST: "a change must release heat to happen"). Normal look (Saturday). Male voice. No faces, no names.
# Standard opening from Dec 23, 2026: everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with the
# search phrase -> lesson (big picture, answer, exam hook, details, exam rule) -> callback to the opening scene -> CTA.
# Science check: an instant cold pack holds a salt (commonly ammonium nitrate) and a pouch of water; squeezing breaks the pouch.
# NH4NO3(s) -> NH4+(aq) + NO3-(aq): dH(soln) ~ +25.7 kJ/mol (endothermic: heat flows in from the surroundings, the pack feels cold),
# dS(soln) ~ +108.7 J/(mol K) (the ordered crystal breaks into ions spread through the water).
# dG = dH - T dS = 25.7 - 298 * 0.1087 = -6.7 kJ/mol < 0 at room temperature -> thermodynamically favored (AP wording).
# AP Chem 9.1/9.3: dS > 0 when matter/energy become more dispersed; dG < 0 = thermodynamically favored; an endothermic process can be
# favored when T dS > dH (entropy-driven).
BEATS = [
    ("moment",   "Squeeze a cold pack, and it gets icy cold on its own."),
    ("why",      "Here's why. Dissolving soaks up heat, and entropy pays for it."),
    ("bridge",   "So what is entropy?"),
    ("big",      "Changes don't need to release heat to happen. Spreading out can drive them."),
    ("answer",   "That spreading is entropy, and more of it is favored."),
    ("hook2",    "Here's what your AP Chem exam tests: heat versus spread."),
    ("title",    "Gibbs free energy weighs both."),
    ("gibbs",    "Delta G equals delta H minus T delta S. Negative means favored."),
    ("pack",     "In the cold pack, delta H is positive: heat soaks in."),
    ("spread",   "But the ions spread out, so entropy goes up."),
    ("wins",     "That spread wins, so delta G is negative."),
    ("callback", "Squeeze the pack, and you're watching entropy win."),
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
