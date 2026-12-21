# Episode 027 — How a battery works: galvanic cells (AP Chemistry, Unit 9: Thermodynamics and Electrochemistry, topic Galvanic (Voltaic) and Electrolytic Cells).
# Chemistry. Format A (EXPLAINER). Normal look (Monday). Male voice. No faces, no names. Big picture first.
# Science check (Zn/Cu Daniell cell): Zn(s) -> Zn2+ + 2e- at the anode (oxidation, E° ox +0.76 V); Cu2+ + 2e- -> Cu(s) at the
# cathode (reduction, E° +0.34 V); E°cell = 0.34 - (-0.76) = +1.10 V > 0, spontaneous. Electrons go anode -> cathode through the
# WIRE, never through the solution. Salt bridge: anions move toward the anode, cations toward the cathode, keeping both sides neutral.
# Myth busted: a battery stores chemical energy, not a tank of electricity/electrons.
BEATS = [
    ("hook",     "A battery doesn't store electricity. It stores chemical energy."),
    ("big",      "That's how a battery works: a reaction pushes electrons around a circuit."),
    ("answer",   "One metal gives up electrons. The other side takes them."),
    ("hook2",    "Here's what your AP Chem exam tests. Which side is which?"),
    ("title",    "In a galvanic cell, zinc is the anode."),
    ("anode",    "Zinc atoms lose electrons, and that's oxidation."),
    ("wire",     "Those electrons travel through the wire. That's the electricity."),
    ("cathode",  "Copper ions grab them at the cathode. That's reduction."),
    ("bridge",   "A salt bridge keeps the charges balanced."),
    ("rule",     "Anode, oxidation. Cathode, reduction. Electrons flow anode to cathode."),
    ("callback", "So a battery is one reaction, split into two halves."),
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
