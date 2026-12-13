# Episode 019 — How buffers work (AP Chemistry, Unit 8: Acids and Bases, topic 8.8 Properties of Buffers).
# Chemistry. Format B (MISCONCEPTION-FIRST). Normal look. Male voice.
# Science check: a buffer = a weak acid (HA) + its conjugate base (A-) in similar amounts. Added strong acid (H+) is taken up
# by the base: H+ + A- -> HA, so free H+ barely rises. Added strong base (OH-) takes H+ from the weak acid: OH- + HA -> H2O + A-.
# Plain water has no conjugate base, so one drop of 1 M HCl (0.05 mL) into 50 mL water: pH 7 -> 3.0; the same drop into
# 50 mL of 0.10 M acetic acid / 0.10 M acetate: pH 4.74 -> 4.73 (checked in Python, numbers for captions only).
# Myth busted: "a buffer blocks acid / keeps acid out".
BEATS = [
    ("hook",     "A buffer doesn't block acid. It soaks it up."),
    ("big",      "A buffer is a weak acid mixed with its partner base. It holds pH steady."),
    ("water",    "Plain water can't do that. Add acid, and its pH crashes."),
    ("answer",   "In a buffer, the base grabs the extra H plus instead."),
    ("hook2",    "Here's what your AP Chem exam tests. What about added base?"),
    ("base",     "Then the weak acid hands over an H plus, making water."),
    ("title",    "That's buffer action: one half for acid, one for base."),
    ("rule",     "For your exam: a buffer is a weak acid plus its conjugate base."),
    ("callback", "So a buffer never blocks acid or base. It soaks up both."),
    ("cta",      "Save this for your next chem exam."),
]
PH = {'AP': 'ˌeɪpˈiː', 'pH': 'pˌiːˈeɪtʃ'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
