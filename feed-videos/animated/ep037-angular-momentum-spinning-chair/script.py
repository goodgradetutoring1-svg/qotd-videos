# Episode 037 — Conservation of angular momentum: why a spinning office chair speeds up when you pull your arms in
# (AP Physics 1, Unit 6: Energy and Momentum of Rotating Systems). Physics. Format B (MISCONCEPTION-FIRST: "something pushed you
# faster"). 8-BIT THURSDAY look. Male voice. No faces, no names, no people drawn (the chair is seen from above, the arms are plain
# rods with weights).
# Standard opening (Dec 23, 2026): everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with the search
# phrase -> lesson (big picture, myth, exam hook, details, exam rule) -> callback to the opening scene -> CTA.
# Science check: angular momentum L = I * omega (rotational inertia times angular speed). Rotational inertia I = sum(m r^2): mass far
# from the axis gives a big I. With no net external torque, L is conserved. Pulling the arms in is an internal force: it lowers I,
# so omega rises so that I * omega stays the same (e.g. I halves -> omega doubles). Rotational kinetic energy rises, paid for by
# the work your muscles do, but no outside twist (torque) is involved. (Bearing friction is a small outside torque that slowly
# slows the chair; ignored, as in the AP idealization.) Exam rule: no net external torque -> L = I omega stays constant.
BEATS = [
    ("moment",   "Spin in an office chair with your arms out. Pull them in, and you speed up."),
    ("why",      "Here's why. Your mass moved closer to the center."),
    ("bridge",   "So how does conservation of angular momentum work?"),
    ("big",      "Angular momentum is how much spin something has. With no outside twist, it never changes."),
    ("myth",     "It feels like a push sped you up. Nothing outside did."),
    ("hook2",    "Here's what your AP Physics exam tests: the trade-off."),
    ("formula",  "Angular momentum equals rotational inertia times angular speed."),
    ("inertia",  "Mass far out means big rotational inertia. Pull it in, inertia drops."),
    ("speed",    "So angular speed has to rise, keeping their product the same."),
    ("rule",     "No outside twist means angular momentum stays constant."),
    ("callback", "That's why your chair speeds up."),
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
