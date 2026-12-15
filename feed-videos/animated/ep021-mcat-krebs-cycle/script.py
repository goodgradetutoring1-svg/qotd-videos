# Episode 021 (MCAT) — the Krebs cycle in one video (WHOLE pathway, not one step). Biochemistry (MCAT B/B). Format B (MISCONCEPTION-FIRST).
# Normal look (Tuesday). Male voice. No named characters; plain molecules (carbon beads, no faces). Big picture first.
# Science check: mitochondrial matrix. Acetyl-CoA (2C) + oxaloacetate (4C) -> citrate (6C). Per turn (per acetyl-CoA): 3 NADH, 1 FADH2,
# 1 GTP (substrate-level, succinyl-CoA synthetase), 2 CO2 (released at isocitrate DH and alpha-ketoglutarate DH); oxaloacetate is regenerated.
# Only 1 GTP per turn = "barely any ATP"; the NADH/FADH2 feed the ETC, where oxidative phosphorylation makes most of the cell's ATP.
# Key control point: isocitrate dehydrogenase (rate-limiting), inhibited by ATP and NADH (activated by ADP and Ca2+; not spoken).
# Also called the citric acid cycle / TCA cycle. Per glucose: two turns.
BEATS = [
    ("hook",     "The Krebs cycle barely makes any ATP. Its real job is loading electron carriers."),
    ("big",      "The cycle breaks acetyl-CoA down to CO2, and saves the electrons for the ETC."),
    ("answer",   "Each turn makes one GTP, but three NADH and one FADH2."),
    ("hook2",    "Here's what the MCAT tests: where it runs, and what controls it."),
    ("where",    "It runs in the mitochondrial matrix. Acetyl-CoA joins oxaloacetate to make citrate."),
    ("loop",     "Two carbons leave as CO2, and oxaloacetate comes back."),
    ("title",    "Also called the citric acid cycle."),
    ("control",  "The main control point is isocitrate dehydrogenase. Lots of ATP and NADH slow it."),
    ("callback", "So the cycle loads carriers. The ETC cashes them in for most of your ATP."),
    ("cta",      "Save this for your MCAT biochem review."),
]
PH = {'NADH': 'ˈɛn ˈeɪ dˈiː ˈeɪtʃ', 'FADH2': 'ˈɛf ˈeɪ dˈiː ˈeɪtʃ tˈuː', 'CO2': 'sˈiː ˈoʊ tˈuː', 'MCAT': 'ˈɛmkˈæt',
      'acetyl-CoA': 'əsˈiːɾəl kˌoʊ ˈeɪ', 'Acetyl-CoA': 'əsˈiːɾəl kˌoʊ ˈeɪ', 'ETC': 'ˈiː tˈiː sˈiː', 'ATP': 'ˈeɪ tˈiː pˈiː',
      'GTP': 'dʒˈiː tˈiː pˈiː', 'isocitrate': 'ˌaɪsoʊsˈɪtɹeɪt', 'dehydrogenase': 'diːhaɪdɹˈɑːdʒəneɪs', 'oxaloacetate': 'ˌɑːksəloʊˈæsəteɪt',
      'citrate': 'sˈɪtɹeɪt', 'Krebs': 'kɹˈɛbz', 'mitochondrial': 'mˌaɪɾəkˈɑːndɹiəl'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
