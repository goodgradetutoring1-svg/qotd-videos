# Episode 035 (MCAT) — hemoglobin and oxygen binding: cooperativity, the S-shaped (sigmoidal) dissociation curve and what
# shifts it right (Bohr effect), WHOLE topic. Biochemistry / organ systems (MCAT B/B). Format A (EXPLAINER). Normal look (Tuesday).
# Male voice. No named characters; plain hemoglobin, red blood cells, molecules and a graph, no faces. Big picture first.
# Standard opening (Dec 23, 2026): everyday moment (a sprinting leg muscle gets extra O2 from the blood) -> "Here's why" + one-line
# answer in the same scene -> bridge question with the search phrase -> lesson -> callback to the muscle scene -> CTA.
# Science check: each hemoglobin is a tetramer (2 alpha + 2 beta subunits), each with one heme (Fe2+) that binds one O2 -> up to 4 O2.
# Binding is cooperative (T -> R state): each O2 bound raises the affinity of the remaining hemes, so the O2-saturation vs PO2 curve
# is sigmoidal (S-shaped). Lungs PO2 ~100 mmHg -> ~97-98% saturated; resting tissue ~40 mmHg -> ~75%; the steep middle of the curve
# lets a small PO2 drop unload a lot of O2. Right shift (lower affinity, higher P50, more unloading at the same PO2): increased CO2,
# increased H+ (lower pH; Bohr effect), increased temperature, increased 2,3-BPG (2,3-DPG). Working muscle makes CO2, acid (H+)
# and heat, so its blood unloads more O2. Hill model used for the drawn curve: n = 2.7, P50 = 26.8 mmHg (normal), 35 mmHg (shifted).
BEATS = [
    ("moment",   "Sprint, and your blood drops off extra oxygen at your muscles."),
    ("why",      "Here's why. Working muscle makes CO2, acid and heat, which loosen hemoglobin's grip."),
    ("bridge",   "So how does hemoglobin bind oxygen?"),
    ("big",      "Hemoglobin grabs oxygen in your lungs, then releases it in your tissues."),
    ("hook2",    "Here's what the MCAT tests: the curve, and what shifts it."),
    ("coop",     "Each hemoglobin holds four oxygens. Once one binds, the next binds more easily."),
    ("curve",    "This cooperative binding makes the curve S-shaped."),
    ("shift",    "More CO2, more acid, more heat, or more 2,3-BPG shift the curve right."),
    ("release",  "A right shift means a weaker grip, so more oxygen gets released."),
    ("callback", "That's why your sprinting muscles get extra oxygen."),
    ("cta",      "Save this for your MCAT biochem review."),
]
PH = {'MCAT': 'ˈɛmkˈæt', 'CO2': 'sˈiː ˈoʊ tˈuː', '2,3-BPG': 'tˈuː θɹˈiː bˈiː pˈiː dʒˈiː', 'S-shaped': 'ˈɛs ʃˈeɪpt'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
