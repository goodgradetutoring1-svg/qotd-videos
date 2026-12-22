# Episode 028 (MCAT) — the pyruvate dehydrogenase (PDH) complex. Biochemistry (MCAT B/B). Format B (MISCONCEPTION-FIRST).
# One whole, PDH-level step (the one exception Brandon named on Dec 11, 2026). No "STEP n" badge. Normal look (Tuesday).
# Male voice. No named characters; plain molecules (carbon beads, no faces). Big picture first.
# Science check: PDH complex sits in the mitochondrial matrix (pyruvate is carried in from the cytosol).
# Pyruvate (3C) + CoA + NAD+ -> acetyl-CoA (2C) + CO2 + NADH (oxidative decarboxylation). Irreversible in the body;
# it links glycolysis to the Krebs cycle (acetyl-CoA is the cycle's fuel). Per glucose: x2 (2 acetyl-CoA, 2 CO2, 2 NADH).
# Five cofactors: thiamine pyrophosphate (TPP, from vitamin B1), lipoic acid (lipoate), coenzyme A (B5), FAD (B2), NAD+ (B3).
# Thiamine deficiency (e.g. chronic alcohol use) impairs PDH -> pyruvate shunted to lactate (lactic acidosis).
# Regulation: inhibited by its products acetyl-CoA and NADH, and by ATP (allosteric + PDH kinase phosphorylation);
# activated by ADP, pyruvate, Ca2+ via the phosphatase, insulin (not spoken).
# The hook: the Krebs cycle's fuel is acetyl-CoA; pyruvate's carbons must first pass through PDH.
BEATS = [
    ("hook",     "The Krebs cycle doesn't burn pyruvate. It burns acetyl-CoA."),
    ("big",      "The pyruvate dehydrogenase complex, or PDH, links glycolysis to the Krebs cycle."),
    ("answer",   "PDH cuts one carbon off pyruvate as CO2. Then it adds CoA and makes NADH."),
    ("hook2",    "Here's what the MCAT tests: its cofactors, and what shuts it off."),
    ("title",    "PDH runs in the mitochondrial matrix, and it's a one-way step."),
    ("cofactors","It needs five cofactors: TPP, lipoic acid, CoA, FAD, and NAD+."),
    ("vitamin",  "TPP comes from thiamine, vitamin B1. Without it, PDH stalls."),
    ("control",  "Its own products, acetyl-CoA and NADH, slow it down. So does ATP."),
    ("callback", "So PDH is the bridge from glycolysis to the Krebs cycle."),
    ("cta",      "Save this for your MCAT biochem review."),
]
PH = {'NADH': 'ˈɛn ˈeɪ dˈiː ˈeɪtʃ', 'NAD+': 'ˈɛn ˈeɪ dˈiː plˈʌs', 'MCAT': 'ˈɛmkˈæt', 'PDH': 'pˈiː dˈiː ˈeɪtʃ',
      'CO2': 'sˈiː ˈoʊ tˈuː', 'CoA': 'kˈoʊ ˈeɪ', 'TPP': 'tˈiː pˈiː pˈiː', 'FAD': 'ˈɛf ˈeɪ dˈiː', 'ATP': 'ˈeɪ tˈiː pˈiː',
      'B1': 'bˈiː wˈʌn', 'dehydrogenase': 'dˌiːhˈaɪdɹədʒənˌeɪs', 'Krebs': 'kɹˈɛbz'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
