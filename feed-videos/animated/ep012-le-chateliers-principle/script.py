# Episode 012 — Le Chatelier's principle (AP Chemistry Unit 7, topic 7.9). Chemistry. Format A (EXPLAINER). Normal look. Male voice.
# Science check: chemical equilibrium is dynamic: forward and reverse reactions keep running at equal rates, so concentrations stay constant.
# Le Chatelier: a system at equilibrium that is disturbed shifts to partly counteract the disturbance. Adding a reactant (e.g. N2 in
# N2 + 3H2 <=> 2NH3) raises the forward rate (more frequent collisions), so NH3 forms and some (not all) of the added N2 is used up;
# as [NH3] rises the reverse rate rises, until the rates are equal again at a new equilibrium position (K unchanged at constant T).
# Removing a species makes the system shift toward making more of it. (Pure solids/liquids don't count; caveat kept out of narration.)
# Big picture: equilibrium = a balance of two equal rates; Le Chatelier tells you which way that balance moves when you push it.
BEATS = [
    ("hook",     "Equilibrium doesn't mean a reaction stopped. Push on it, and it pushes back."),
    ("big",      "At equilibrium, forward and reverse reactions run at the same speed."),
    ("answer",   "Add more of one substance, and the reaction uses some of it up. Remove some, and it makes more."),
    ("hook2",    "Here's what your AP Chem exam tests. Why?"),
    ("add",      "Picture nitrogen and hydrogen making ammonia. Now add extra nitrogen."),
    ("shift",    "More collisions speed up the forward reaction. More ammonia forms."),
    ("balance",  "Then the rates match again, at a new balance."),
    ("title",    "That's Le Chatelier's principle."),
    ("rule",     "For your exam: shift away from what you add."),
    ("callback", "Equilibrium isn't stuck. It finds a new balance."),
    ("cta",      "Save this for your next chem exam."),
]
PH = {"Le Chatelier's": "lə ʃˈɑtəljˌeɪz"}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
