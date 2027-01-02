# Episode 039 — Protein structure and denaturation: why egg white turns white in a hot pan (AP Biology, Unit 3:
# Cellular Energetics, topic 3.3 Environmental Impacts on Enzyme Function (denaturation); protein structure levels in Unit 1).
# Biology. Format C (QUIZ / PAUSE-AND-PREDICT). Normal look (Saturday). Male voice. No faces, no names. Big picture first.
# Standard opening (Dec 23, 2026): everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with the
# search phrase ("protein denaturation") -> lesson (big picture, quiz with countdown, answer, exam hook, details, exam rule)
# -> callback to the opening scene -> CTA.
# Science check: a protein is a chain of amino acids (primary structure, joined by covalent peptide bonds) that folds into a
# specific 3D shape; weak interactions (hydrogen bonds, ionic and hydrophobic interactions) hold the secondary/tertiary folds.
# A protein's shape determines its function. Heat or a big pH change disrupts those weak interactions, so the protein unfolds
# = denaturation; the amino acid sequence (primary structure) is NOT broken. Raw egg white is clear because its proteins
# (mostly ovalbumin) are folded and dissolved; heat unfolds them, the exposed chains stick to each other and clump into a
# tangled network that scatters light, so it turns opaque white. Cooling doesn't refold them: cooked egg white stays white.
BEATS = [
    ("moment",   "Crack an egg into a hot pan, and the clear part turns white."),
    ("why",      "Here's why. Heat unfolds the proteins inside."),
    ("bridge",   "So what is protein denaturation?"),
    ("big",      "A protein's shape decides its job."),
    ("quiz",     "Cool the egg down. Does it turn clear again?"),
    ("answer",   "No. The unfolded chains tangled together for good."),
    ("hook2",    "Your AP Bio exam tests this. What holds the shape?"),
    ("chain",    "A protein is a folded chain of amino acids."),
    ("bonds",    "Weak bonds, like hydrogen bonds, hold the folds."),
    ("heat",     "Heat, or a big pH change, breaks them."),
    ("title",    "That's called denaturation."),
    ("rule",     "For your exam: the shape is lost, but the amino acid order stays."),
    ("callback", "In the pan, heat unfolded the egg's proteins, and they clumped white."),
    ("cta",      "Save this for your next bio exam."),
]
PH = {'AP': 'ˌeɪpˈiː', 'pH': 'pˈiː ˈeɪtʃ', 'denaturation': 'dˌiːnˌeɪtʃɚɹˈeɪʃən'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
