# Episode 014 — DNA replication is semiconservative (AP Biology, Unit 6: Gene Expression and Regulation, Topic 6.2 Replication of DNA). Biology. Format A (EXPLAINER). Normal look. Male voice.
# Science check: before a cell divides (S phase of the cell cycle) it copies all of its DNA = DNA replication.
# Helicase unwinds/unzips the double helix by breaking the hydrogen bonds between bases; each old (parental) strand is a template.
# Complementary base pairing: A pairs with T, G pairs with C. DNA polymerase reads the template and adds matching nucleotides to the new strand (5'->3').
# Result: each new DNA molecule = one old strand + one new strand ("semiconservative"; shown by Meselson and Stahl, 1958). Both daughter cells get the same DNA.
# Myth busted: "replication makes a brand-new molecule and keeps the old one intact" (the conservative model).
# Big picture: the cell copies its DNA before dividing (S phase) so each new cell gets a full set.
BEATS = [
    ("hook",     "Copying DNA doesn't build a brand-new molecule. Each copy keeps half the old one."),
    ("big",      "Before a cell divides, it copies its DNA. That's DNA replication."),
    ("answer",   "The helix unzips, and each old strand becomes a template. So each copy is one old strand, one new strand."),
    ("hook2",    "Here's what your AP Bio exam tests. How does a strand pick its partner?"),
    ("pairs",    "Bases pair only one way: A with T, G with C."),
    ("enzyme",   "DNA polymerase reads the old strand and adds the matching bases."),
    ("title",    "That's semiconservative replication."),
    ("rule",     "For your exam: half old, half new."),
    ("callback", "That's how both new cells get the same DNA."),
    ("cta",      "Save this for your next bio exam."),
]
PH = {'A': 'ˈeɪ', 'polymerase': 'pəlˈɪməɹˌeɪs'}   # Kokoro reads a lone 'A' as 'uh' and stresses polymerase wrong

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
