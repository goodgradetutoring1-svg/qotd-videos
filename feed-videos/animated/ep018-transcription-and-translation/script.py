# Episode 018 — Gene expression: transcription and translation (AP Biology, Unit 6: Gene Expression and Regulation,
# topics 6.3 Transcription and RNA Processing and 6.4 Translation). Biology. Format C (PAUSE-AND-PREDICT). Normal look. Male voice.
# Science check (eukaryotic cells): DNA stays in the nucleus. Transcription: RNA polymerase reads one gene and builds a
# complementary messenger RNA (mRNA; U pairs with A instead of T). The mRNA leaves the nucleus through nuclear pores.
# Translation: a ribosome (free in the cytoplasm or on the rough ER) reads the mRNA one codon (3 bases) at a time; tRNAs bring
# the matching amino acid, so each codon adds one amino acid to the growing polypeptide (AUG = Met start; GCU = Ala; UUC = Phe;
# GGA = Gly). Big picture: gene expression = DNA -> RNA -> protein (the central dogma).
# Myth busted: "DNA itself goes out to build proteins".
BEATS = [
    ("hook",       "Your DNA doesn't leave the nucleus to build proteins. It sends out a copy."),
    ("big",        "Every protein is built in two stages: transcription, then translation."),
    ("quiz",       "So where does the protein get built?"),
    ("answer",     "At a ribosome, outside the nucleus."),
    ("hook2",      "Here's what your AP Bio exam tests. How does that work?"),
    ("transcribe", "Transcription copies one gene into messenger RNA."),
    ("translate",  "Then a ribosome reads the mRNA, three bases at a time."),
    ("codon",      "Each codon adds one amino acid to the growing chain."),
    ("title",      "That's gene expression: DNA to RNA to protein."),
    ("rule",       "For your exam: transcription makes RNA, translation makes protein."),
    ("callback",   "So the DNA stays home, and its copies get read."),
    ("cta",        "Save this for your next bio exam."),
]
PH = {'AP': 'ˌeɪpˈiː', 'mRNA': 'ˌɛmˌɑːɹˌɛnˈeɪ', 'RNA': 'ˌɑːɹˌɛnˈeɪ'}   # Kokoro reads "AP" as "ap"

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
