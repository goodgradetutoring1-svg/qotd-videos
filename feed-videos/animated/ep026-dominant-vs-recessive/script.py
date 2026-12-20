# Episode 026 — Dominant vs recessive alleles: dominant doesn't mean common (AP Biology, Unit 5: Heredity, topic 5.3 Mendelian genetics).
# Biology. Format B (MISCONCEPTION-FIRST). Normal look (Sunday). Male voice. No faces, no names. Big picture first.
# Science check: diploid organisms carry two alleles per gene (one from each parent). A dominant allele shows its trait
# with one copy (heterozygote Aa looks like AA); a recessive trait shows only with two copies (aa). Dominance describes
# expression in heterozygotes, NOT how common an allele is: Huntington's disease is caused by a dominant allele and is
# rare (~1 in 10,000 in people of European ancestry). Aa x Aa -> 1/4 AA, 1/2 Aa, 1/4 aa (each birth, on average), so two
# parents who both show the dominant trait can have a child who shows the recessive one: the trait "skips" a generation.
# Simple complete dominance only (incomplete dominance/codominance are side facts left for captions, not narration).
BEATS = [
    ("hook",     "Dominant doesn't mean common. It means one copy is enough."),
    ("big",      "You get two copies of every gene. Dominant and recessive tell you which copy shows."),
    ("answer",   "So dominant traits can be rare, like Huntington's disease."),
    ("hook2",    "Here's what your AP Bio exam tests. How do traits skip generations?"),
    ("alleles",  "Big A is dominant, little a is recessive."),
    ("parents",  "Two parents each carry big A and little a, so both look dominant."),
    ("cross",    "On average, one child in four gets two little a's."),
    ("skip",     "That child shows the recessive trait, skipping a generation."),
    ("rule",     "Dominant needs one copy. Recessive needs two."),
    ("callback", "You've got two copies, and dominance decides which one shows."),
    ("cta",      "Save this for your next bio exam."),
]
PH = {'AP': 'ˌeɪpˈiː', 'big A': 'bˈɪɡ ˈeɪ', 'Big A': 'bˈɪɡ ˈeɪ', 'little a': 'lˈɪɾəl ˈeɪ', "little a's": 'lˈɪɾəl ˈeɪz'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
