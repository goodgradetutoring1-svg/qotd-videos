# Episode 017 (MCAT) — Krebs cycle step 4: alpha-ketoglutarate dehydrogenase, the PDH twin. Biochemistry (MCAT B/B). Format A (EXPLAINER). Normal look. Male voice.
# No named characters; plain molecules (carbon beads, no faces). Big picture first.
# Science check: alpha-ketoglutarate (5C) + NAD+ + CoA-SH -> succinyl-CoA (4C) + CO2 + NADH (oxidative decarboxylation), by the
# alpha-ketoglutarate dehydrogenase complex. Mechanistically a near copy of the pyruvate dehydrogenase complex (PDH):
# pyruvate (3C) + NAD+ + CoA -> acetyl-CoA (2C) + CO2 + NADH. Both act on alpha-keto acids and use the same five cofactors:
# thiamine pyrophosphate (TPP, vitamin B1), lipoic acid (lipoamide), CoA, FAD and NAD+ (they also share the E3 subunit).
# Steps 3 and 4 release the two CO2 of each turn. Running tally after steps 1-4: NADH 2, FADH2 0, GTP 0, CO2 2.
BEATS = [
    ("hook",     "Krebs cycle step four is a near copy of the PDH reaction. Learn one, you've learned both."),
    ("big",      "The Krebs cycle strips carbons off as CO2 and loads electrons onto carriers. Step four does both."),
    ("answer",   "Like PDH, step four cuts off a CO2, makes an NADH, and adds CoA."),
    ("hook2",    "Here's what the MCAT tests. Why do the two match?"),
    ("why",      "Both enzymes grab the same kind of molecule, an alpha-keto acid."),
    ("pair",     "Pyruvate becomes acetyl-CoA. Alpha-ketoglutarate becomes succinyl-CoA, with four carbons."),
    ("title",    "It's oxidative decarboxylation, again."),
    ("rule",     "For the MCAT: both use thiamine, lipoic acid, CoA, FAD and NAD+."),
    ("callback", "So step four releases the second CO2, and sends NADH to the ETC."),
    ("cta",      "Save this for your MCAT biochem review."),
]
PH = {'NADH': 'ˈɛn ˈeɪ dˈiː ˈeɪtʃ', 'NAD+': 'ˈɛn ˈeɪ dˈiː plˈʌs', 'CO2': 'sˈiː ˈoʊ tˈuː', 'MCAT': 'ˈɛmkˈæt',
      'PDH': 'pˈiː dˈiː ˈeɪtʃ', 'succinyl-CoA': 'sˈʌksɪnɪl kˌoʊ ˈeɪ', 'acetyl-CoA': 'əsˈiːɾəl kˌoʊ ˈeɪ', 'CoA': 'kˌoʊ ˈeɪ',
      'FAD': 'ˈɛf ˈeɪ dˈiː', 'ETC': 'ˈiː tˈiː sˈiː', 'alpha-keto': 'ˈælfə kˈiːɾoʊ', 'Alpha-ketoglutarate': 'ˈælfə kˌiːɾoʊɡlˈuːɾəɹeɪt',
      'thiamine': 'θˈaɪəmɪn', 'lipoic': 'lɪpˈoʊɪk', 'decarboxylation': 'diːkɑːɹbˌɑːksɪlˈeɪʃən'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
