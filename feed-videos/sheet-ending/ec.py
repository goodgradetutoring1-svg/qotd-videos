"""Stand-in page 1 for the preview only (look of the real Physics · Electricity & Circuits sheet)."""
from lib import *
# check the numbers used on the sheet
assert 12 / 4.0 == 3.0 and 3.0 * 12 == 36 and 12**2 / 4.0 == 36
assert 2 + 4 + 6 == 12 and abs(1 / (1/6 + 1/3) - 2.0) < 1e-12
t = dict(
 kicker="Free student cheat sheet · Physics", title="Electricity & Circuits",
 sub="Current, voltage, resistance and power, plus how series and parallel circuits behave.",
 A=dict(h="The big three", body=TR([("V", "voltage (volts, V): the push"), ("I", "current (amps, A): the flow of charge"), ("R", "resistance (ohms, Ω): what slows the flow")]),
        boxes=[H('<span class="eq">V = I × R</span> (Ohm\'s law)')]),
 B=dict(h="Power", body=TR([("P = I × V", "watts (W)"), ("P = I² × R", "when you know I and R"), ("P = V² ÷ R", "when you know V and R")]),
        boxes=[W("<b>Watch out!</b> 1 kW = 1,000 W. Energy = P × t.")]),
 C=dict(h="Series circuits", body=S(["One path: the same current everywhere.", "Resistances add: R = R₁ + R₂ + R₃.", "Voltages add up to the battery voltage."])),
 D=dict(h="Parallel circuits", body=S(["Many paths: the same voltage on each branch.", "Branch currents add up to the total.", "1/R = 1/R₁ + 1/R₂ (total R gets smaller)."])),
 EX=dict(h="Worked example", cls="mint", q="A 12 V battery runs a 4.0 Ω resistor. Find I and P.",
         body='<span class="calc">I = V ÷ R = 12 ÷ 4.0 = 3.0 A</span><span class="calc">P = I × V = 3.0 × 12 = 36 W</span><span class="calc">Check: V² ÷ R = 144 ÷ 4.0 = 36 W</span>'),
 clueH="Clue words", clues=[("“how much current”", "I = V ÷ R"), ("“rate of energy use”", "power, P"), ("“same voltage”", "parallel"), ("“same current”", "series")],
 G=dict(h="Quick reference", body=RT(["Quantity","Symbol","Unit","Formula"],[["Voltage","V","volt (V)","V = I × R"],["Current","I","amp (A)","I = V ÷ R"],["Resistance","R","ohm (Ω)","R = V ÷ I"],["Power","P","watt (W)","P = I × V"],["Energy","E","joule (J)","E = P × t"]])),
 H=dict(h="Series vs parallel", body=TR([("Series","same I, V splits, R adds"),("Parallel","same V, I splits, R drops"),("Bulbs","parallel stays bright")])),
 I=dict(h="Watch out!", cls="cream", body=S(["Use ohms, not kilohms, unless you convert.","Current is the same in series, not voltage.","Adding a parallel branch lowers total R."])),
 foot="Physics practice",
)
print(build1("ec_page1", t))
