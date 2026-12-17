# Episode 023 — Why oil and water don't mix: polarity, hydrogen bonding and "like dissolves like" (AP Chemistry, Unit 3:
# Intermolecular Forces and Properties, topic 3.10 Solubility). Chemistry. Format B (MISCONCEPTION-FIRST). 8-bit Thursday look.
# Male voice. No faces, no names: water molecules (O + 2 H), oil molecules (nonpolar chains) drawn as plain pixel objects.
# Science check: oil (hydrocarbon) and water molecules do attract each other, weakly (London dispersion /
# dipole-induced dipole), so they don't "repel". Water molecules attract each other far more strongly: water is polar
# (partial negative O, partial positive H) and links into a network of hydrogen bonds. Oil is nonpolar and cannot form
# hydrogen bonds, so mixing oil in would break water-water hydrogen bonds without forming anything as strong; the water
# stays together and the oil is pushed out into its own layer (oil floats because it is less dense, not mentioned).
# Exam rule: like dissolves like: polar dissolves polar, nonpolar dissolves nonpolar.
# Myth busted: "oil and water repel each other".
BEATS = [
    ("hook",     "Oil and water don't repel each other. Water just sticks to itself."),
    ("big",      "Liquids mix when their molecules attract each other as much as themselves."),
    ("answer",   "Oil and water attract, just weakly. Water attracts water far more."),
    ("hook2",    "Here's what your AP Chem exam tests. Why does water cling?"),
    ("polar",    "Water is polar, so its molecules link with hydrogen bonds."),
    ("nonpolar", "Oil is nonpolar. It can't form hydrogen bonds."),
    ("swap",     "Mixing would break those bonds for nothing as strong."),
    ("out",      "So water clings together and squeezes oil out."),
    ("title",    "That's like dissolves like."),
    ("rule",     "For your exam: polar mixes with polar, nonpolar with nonpolar."),
    ("callback", "Not a fight, just water holding onto itself."),
    ("cta",      "Save this for your next chem exam."),
]
PH = {'AP': 'ˌeɪpˈiː'}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
