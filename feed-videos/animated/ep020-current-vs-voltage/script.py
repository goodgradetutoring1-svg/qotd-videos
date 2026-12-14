# Episode 020 — Current vs voltage: a bulb uses up energy, not current (AP Physics 2, Unit 11: Electric Circuits).
# Physics. Format A (EXPLAINER). Normal look. Male voice. No faces, no names.
# Science check: in a steady single-loop (series) circuit, charge is conserved, so the current (charge per second) is the
# same at every point, including into and out of the bulb (Kirchhoff's junction rule / conservation of charge).
# The battery raises the electric potential energy of each charge: voltage (potential difference) = energy per charge (1 V = 1 J/C).
# In the bulb's filament that energy becomes light and heat (thermal energy); ideal wires lose essentially none.
# Myth busted: "a bulb uses up current". Charges are drawn flowing in the conventional-current direction (+ terminal out).
BEATS = [
    ("hook",     "A light bulb doesn't use up current. It uses up energy."),
    ("big",      "A circuit is a loop of moving charge. Voltage is the push, current is the flow."),
    ("answer",   "Count the charges entering a bulb and leaving it. They match."),
    ("hook2",    "Here's what your AP Physics exam tests. So what gets used up?"),
    ("energy",   "The battery gives each charge energy. That's voltage, energy per charge."),
    ("bulb",     "In the bulb, the charges hand that energy off as light and heat."),
    ("title",    "That's conservation of charge in a circuit."),
    ("rule",     "For your exam: in a single loop, current is the same everywhere."),
    ("callback", "So a bulb never eats charges. It spends their energy."),
    ("cta",      "Save this for your next physics test."),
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
