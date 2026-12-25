# Episode 031 (MCAT) — the electron transport chain (ETC) and oxidative phosphorylation, WHOLE stage. Biochemistry (MCAT B/B).
# Format A (EXPLAINER). Normal look (Friday). Male voice. No named characters; plain molecules and proteins, no faces. Big picture first.
# Standard opening (Dec 23, 2026): everyday moment (breathing: the O2 you inhale is not the O2 in the CO2 you exhale) -> "Here's why"
# + one-line answer in the same scene -> bridge question with the search phrase -> lesson -> callback to the breathing scene -> CTA.
# Science check: the ETC sits in the inner mitochondrial membrane. NADH gives electrons to complex I, FADH2 to complex II (succinate
# dehydrogenase); coenzyme Q carries them to complex III, cytochrome c to complex IV. Complexes I, III and IV pump H+ from the matrix
# into the intermembrane space (complex II pumps none). The ETC itself makes no ATP: the H+ gradient (proton-motive force) drives H+
# back into the matrix through ATP synthase (complex V), which makes ATP from ADP + Pi = oxidative phosphorylation (chemiosmosis).
# O2 is the final electron acceptor at complex IV: O2 + 4 e- + 4 H+ -> 2 H2O. So inhaled O2 ends up as (metabolic) water; the O in
# exhaled CO2 comes from fuel molecules and water (Krebs cycle / PDH decarboxylations), not from inhaled O2. Without O2 the
# carriers stay reduced, electron flow stops, pumping stops and ATP synthesis by oxidative phosphorylation stops (e.g. cyanide
# blocks complex IV; not spoken). Oxidative phosphorylation makes most of the cell's ATP (about 26-28 of ~30-32 per glucose).
BEATS = [
    ("moment",   "The oxygen you breathe in doesn't become the CO2 you breathe out."),
    ("why",      "Here's why. It catches electrons in your cells and becomes water."),
    ("bridge",   "So how does the electron transport chain work?"),
    ("big",      "The ETC takes electrons from NADH and FADH2, and passes them to oxygen."),
    ("myth",     "But the chain doesn't make ATP itself. It pumps protons."),
    ("hook2",    "Here's what the MCAT tests: how pumping makes ATP."),
    ("pump",     "As electrons flow down the chain, complexes pump protons across the inner membrane."),
    ("synthase", "Protons rush back through ATP synthase, which makes ATP."),
    ("oxygen",   "At the end, oxygen grabs the electrons and protons, forming water."),
    ("stop",     "No oxygen, and the whole chain backs up."),
    ("callback", "So that breath of oxygen ends up as water."),
    ("cta",      "Save this for your MCAT biochem review."),
]
PH = {'NADH': 'ˈɛn ˈeɪ dˈiː ˈeɪtʃ', 'FADH2': 'ˈɛf ˈeɪ dˈiː ˈeɪtʃ tˈuː', 'MCAT': 'ˈɛmkˈæt', 'ETC': 'ˌiː tˌiː sˈiː',
      'CO2': 'sˈiː ˈoʊ tˈuː', 'ATP': 'ˈeɪ tˈiː pˈiː'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
