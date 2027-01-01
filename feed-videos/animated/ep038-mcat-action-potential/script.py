# Episode 038 (MCAT) — the action potential, WHOLE topic: resting potential, threshold, depolarization (voltage-gated Na+ in),
# repolarization (voltage-gated K+ out), propagation down the axon. MCAT B/B (organ systems: nervous system). Format A (EXPLAINER).
# Normal look (Friday). Male voice. No named characters; plain tooth, nerve, neuron, membrane, ion channels and a voltage graph, no faces.
# Big picture first. Standard opening (Dec 23, 2026): everyday moment (a dentist's numbing shot) -> "Here's why" + one-line answer in
# the same scene -> bridge question with the search phrase "action potential" -> lesson -> callback to the tooth -> CTA.
# Science check: local anesthetics (lidocaine, articaine) block voltage-gated Na+ channels in the nerve near the injection site, so
# action potentials can't be generated/conducted past that point and the pain signal never reaches the brain; the drug acts locally.
# Resting membrane potential ~ -70 mV (inside negative relative to outside). Threshold ~ -55 mV: voltage-gated Na+ channels open,
# Na+ rushes in (down its electrochemical gradient) -> depolarization, peak ~ +30 to +40 mV. Na+ channels inactivate; voltage-gated
# K+ channels open, K+ flows out -> repolarization (brief undershoot/hyperpolarization ~ -80 mV drawn, not narrated). Local
# depolarization brings the next patch of axon membrane to threshold -> the spike propagates down the axon.
BEATS = [
    ("moment",   "A dentist's numbing shot never reaches your brain."),
    ("why",      "Here's why. It blocks sodium channels, so your tooth's nerve can't fire."),
    ("bridge",   "So how does an action potential work?"),
    ("big",      "It's a fast electrical spike that carries a signal down a neuron."),
    ("hook2",    "The MCAT tests which ions move, and when."),
    ("rest",     "At rest, the inside sits at about minus seventy millivolts."),
    ("depol",    "At threshold, voltage-gated sodium channels open. Sodium rushes in, and the inside turns positive."),
    ("repol",    "Then potassium channels open, and potassium flows out. The inside goes negative again."),
    ("travel",   "Each spike triggers the next patch, all the way down the axon."),
    ("rule",     "Sodium in depolarizes. Potassium out repolarizes."),
    ("callback", "Block those sodium channels, and no spike means no pain signal."),
    ("cta",      "Save this for your MCAT review."),
]
PH = {'MCAT': 'ˈɛmkˈæt'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
