# Episode 022 — Meiosis and genetic variation: why every sex cell is a different mix (AP Biology, Unit 5: Heredity, topics 5.1–5.2).
# Biology. Format A (EXPLAINER). Normal look. Male voice. No faces, no names.
# Science check: meiosis makes gametes (eggs, sperm) with half the chromosome number (humans 46 -> 23, haploid).
# Prophase I: homologous chromosomes (one maternal, one paternal) pair up and exchange segments = crossing over.
# Metaphase/anaphase I: each homologous pair lines up and separates with random orientation = independent assortment
# (2^23 ~ 8.4 million combinations per parent, before crossing over). Two divisions (meiosis I, meiosis II) -> four
# genetically different haploid cells. Mitosis -> two genetically identical diploid cells.
# Myth busted: "sex cells are copies of you".
BEATS = [
    ("hook",     "Sex cells aren't copies of you. Each one gets a different mix."),
    ("big",      "Meiosis makes eggs and sperm, each with half your chromosomes."),
    ("answer",   "That's why siblings look so different."),
    ("hook2",    "Here's what your AP Bio exam tests. Where does the mix come from?"),
    ("pair",     "First, matching chromosomes pair up, one from each parent."),
    ("cross",    "They swap pieces. That's called crossing over."),
    ("assort",   "Then the pairs split at random. Every cell gets its own shuffle."),
    ("four",     "Two divisions later, that's four different cells."),
    ("title",    "That's genetic variation."),
    ("rule",     "For your exam: mitosis makes two identical cells. Meiosis makes four unique ones."),
    ("callback", "Halve, then shuffle. That's why every sex cell is unique."),
    ("cta",      "Save this for your next bio exam."),
]
PH = {'AP': 'ˌeɪpˈiː', 'Meiosis': 'maɪˈoʊsɪs', 'meiosis': 'maɪˈoʊsɪs'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
