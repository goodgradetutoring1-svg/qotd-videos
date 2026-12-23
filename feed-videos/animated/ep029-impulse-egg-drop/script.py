# Episode 029 — Impulse and momentum: why an egg survives a drop onto a pillow (AP Physics 1, Unit 4: Linear Momentum,
# topic 4.2 Change in Momentum and Impulse). Physics. Format A (EXPLAINER). Normal look (Wednesday). Male voice. No faces, no names.
# Standard opening from Dec 23, 2026: everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with the
# search phrase -> lesson (big picture, answer, exam hook, details, exam rule) -> callback to the opening scene -> CTA.
# Science check: momentum p = mv. Impulse J = F_avg * dt = dp (impulse-momentum theorem). Two identical eggs dropped from the same
# height hit at the same speed and both end at rest, so both lose the same momentum = same impulse (ignoring any bounce).
# Same dp: a longer stopping time means a smaller average force (F = dp/dt). Tile stops the egg almost instantly -> large force -> crack.
# The pillow deforms and lengthens the stop -> small force -> survives. The pillow doesn't change the egg's strength.
# On a force-time graph the impulse is the AREA under the curve: tall narrow spike (tile) and low wide hump (pillow) have the same area.
BEATS = [
    ("moment",   "Drop an egg on tile, and it cracks. Drop it on a pillow, and it survives."),
    ("why",      "Here's why. The pillow makes the stop take longer."),
    ("bridge",   "So how do impulse and momentum work?"),
    ("big",      "Momentum is mass times velocity. Impulse is the push that changes it."),
    ("answer",   "Stopping the egg takes the same impulse either way."),
    ("hook2",    "Here's what your AP Physics exam tests: force versus time."),
    ("title",    "Impulse equals force times time."),
    ("tile",     "Tile stops the egg almost instantly, so the force spikes."),
    ("pillow",   "The pillow stretches the stop out, so the force stays small."),
    ("rule",     "Same change in momentum, more time, less force."),
    ("callback", "The pillow doesn't make the egg tougher. It makes the stop slower."),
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
