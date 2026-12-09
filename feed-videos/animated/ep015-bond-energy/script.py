# Episode 015 — Bond energy: breaking bonds absorbs energy, making bonds releases it (AP Chemistry, Unit 6: Thermodynamics,
# topics 6.1 Endothermic and Exothermic Processes and 6.7 Bond Enthalpies). Chemistry. Format C (PAUSE-AND-PREDICT). Normal look. Male voice.
# Science check: breaking a chemical bond always requires energy (bond dissociation enthalpy > 0); forming a bond always releases
# energy. Reaction enthalpy ~ sum(bonds broken) - sum(bonds formed): when the bonds formed are stronger overall than the bonds broken,
# more energy is released than absorbed and the reaction is exothermic (gives off heat). Burning fuel (wood, methane) is exothermic
# because the C=O bonds in CO2 and the O-H bonds in water are strong. Myth busted: "breaking bonds releases energy".
# Big picture: every chemical reaction breaks old bonds and forms new ones; the energy difference of that trade is the heat.
BEATS = [
    ("hook",     "Breaking a bond never releases energy. It costs energy."),
    ("big",      "Every reaction trades bonds: old ones break, new ones form."),
    ("quiz",     "So where does a fire's heat come from?"),
    ("answer",   "Making bonds. Every new bond releases energy."),
    ("hook2",    "Here's what your AP Chem exam tests. When does a reaction release heat?"),
    ("magnets",  "Bonds act like magnets: pulling them apart takes energy, snapping together gives it back."),
    ("net",      "If the new bonds are stronger, more energy comes out than went in."),
    ("title",    "That's an exothermic reaction."),
    ("rule",     "For your exam: breaking absorbs energy, making releases it."),
    ("callback", "So fire's heat comes from strong new bonds in carbon dioxide and water."),
    ("cta",      "Save this for your next chem exam."),
]
PH = {'exothermic': 'ˌɛksoʊθˈɜːmɪk'}   # Kokoro reads "exothermic" as "egzotheremic"

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
