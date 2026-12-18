# Episode 024 (MCAT) — glycolysis in one video (WHOLE pathway, not one step). Biochemistry (MCAT B/B). Format A (EXPLAINER).
# Normal look (Friday). Male voice. No named characters; plain molecules (carbon beads, no faces). Big picture first.
# Science check: cytosol; no O2 used. Glucose (6C) -> 2 pyruvate (3C). Investment phase spends 2 ATP (hexokinase, PFK-1);
# fructose-1,6-bisphosphate (6C) splits into two 3C sugars (G3P); payoff phase makes 4 ATP (substrate-level) + 2 NADH.
# Net per glucose: 2 pyruvate, 2 ATP, 2 NADH. Key control point: PFK-1 (rate-limiting, committed step), inhibited by ATP and citrate
# (activated by AMP and fructose-2,6-bisphosphate; not spoken). Pyruvate: with O2 -> mitochondria (PDH -> acetyl-CoA -> Krebs);
# without O2 -> lactate (LDH), which regenerates NAD+. "Glycolysis" = sugar splitting (Greek glykys + lysis).
BEATS = [
    ("hook",     "Glycolysis spends ATP before it makes any. Then it pays you back double."),
    ("big",      "Glycolysis splits one glucose into two pyruvate. It's the first stage of burning sugar."),
    ("answer",   "It spends two ATP, then makes four. So you net two ATP, plus two NADH."),
    ("hook2",    "Here's what the MCAT tests: where, and what's the brake?"),
    ("title",    "Glycolysis means sugar splitting."),
    ("where",    "It runs in the cytosol, and it doesn't need oxygen."),
    ("control",  "The brake is PFK-1, the rate-limiting step. Lots of ATP or citrate slows it."),
    ("fate",     "With oxygen, pyruvate heads into the mitochondria. Without oxygen, pyruvate becomes lactate."),
    ("callback", "So glycolysis is the opener. The Krebs cycle and ETC make most of the ATP."),
    ("cta",      "Save this for your MCAT biochem review."),
]
PH = {'NADH': 'ˈɛn ˈeɪ dˈiː ˈeɪtʃ', 'MCAT': 'ˈɛmkˈæt', 'ETC': 'ˈiː tˈiː sˈiː', 'ATP': 'ˈeɪ tˈiː pˈiː',
      'PFK-1': 'pˈiː ˈɛf kˈeɪ wˈʌn', 'Krebs': 'kɹˈɛbz'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
