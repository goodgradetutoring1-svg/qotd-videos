# Episode 030 — Negative feedback: why sweat stops once you cool off (AP Biology, Unit 4: Cell Communication and Cell Cycle,
# topic 4.5 Feedback). Biology. Format B (MISCONCEPTION-FIRST: "negative" sounds bad). 8-BIT THURSDAY look. Male voice. No faces, no names.
# Standard opening (Dec 23, 2026): everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with the search
# phrase -> lesson (big picture, myth, answer, exam hook, details, exam rule) -> callback to the opening scene -> CTA.
# Science check: homeostasis keeps internal conditions near a set point. Negative feedback: a change is detected and the response
# reverses (opposes) it, so the signal shrinks and the loop shuts itself off. Thermoregulation: thermoreceptors (nerve endings in the
# skin, plus sensors in the hypothalamus) -> the hypothalamus (control center in the brain) compares with the set point -> effectors:
# sweat glands release sweat, and its evaporation cools the skin (skin blood vessels also widen); too cold -> shivering makes heat.
# Positive feedback amplifies a change: in childbirth, contractions push the baby against the cervix, more oxytocin is released,
# contractions get stronger, until birth ends the loop. AP Bio exam rule: negative feedback reverses a change; positive amplifies it.
BEATS = [
    ("moment",   "On a hot day you sweat. Cool off, and the sweat stops."),
    ("why",      "Here's why. Your body senses heat, then undoes it."),
    ("bridge",   "So how does negative feedback work?"),
    ("big",      "Negative feedback keeps your body near a set point."),
    ("myth",     "Negative doesn't mean bad. It means reverse the change."),
    ("hook2",    "Here's what your AP Bio exam tests: the loop's parts."),
    ("sensor",   "A sensor in your skin feels the heat."),
    ("control",  "The control center, your hypothalamus, checks the set point."),
    ("effector", "Your sweat glands, the effector, release sweat to cool you."),
    ("off",      "As you cool, the signal fades. The loop shuts off."),
    ("positive", "Positive feedback does the opposite, like contractions in childbirth."),
    ("rule",     "Negative reverses a change. Positive amplifies it."),
    ("callback", "That's why your sweat stops."),
    ("cta",      "Save this for your next bio exam."),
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
