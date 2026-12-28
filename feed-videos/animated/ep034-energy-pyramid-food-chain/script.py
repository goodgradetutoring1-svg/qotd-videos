# Episode 034 — Energy flow in a food chain: the energy pyramid and the 10% rule (AP Biology, Unit 8: Ecology, topic 8.2
# Energy Flow Through Ecosystems). Biology. Format B (MISCONCEPTION-FIRST). Normal look (Monday). Male voice. No faces, no names.
# Standard opening from Dec 23, 2026: everyday moment -> "Here's why" + one-line answer (same scene) -> bridge question with the
# search phrase -> lesson (big picture, myth, answer, exam hook, details, exam rule) -> callback to the opening scene -> CTA.
# Science check: energy enters as sunlight, captured by producers (grass); primary consumers (zebras) and secondary consumers
# (lions) get it by eating. Only ~10% of the energy at one trophic level ends up stored in the next (range ~5-20%; "about ten
# percent" is the textbook rule). Most of the rest is used in cellular respiration for movement, breathing and body heat and
# leaves as heat; some is never eaten or is lost as waste. Energy is not recycled: it flows one way (nutrients cycle).
# So each level holds ~1/10 the energy of the level below (energy pyramid), and top predators are few (e.g. the Serengeti has
# a few thousand lions vs hundreds of thousands of zebras; no number is spoken).
BEATS = [
    ("moment",   "On the savanna, zebras far outnumber lions."),
    ("why",      "Here's why. Most of the energy never reaches the lions."),
    ("bridge",   "So how does energy flow through a food chain?"),
    ("big",      "Sunlight feeds grass, grass feeds zebras, and zebras feed lions."),
    ("myth",     "You might think all the energy moves up. It doesn't."),
    ("answer",   "Only about ten percent moves up each level."),
    ("hook2",    "Here's what your AP Bio exam tests. Where does the rest go?"),
    ("burn",     "A zebra burns most of its energy just moving and staying warm."),
    ("title",    "Stack the levels, and you get an energy pyramid."),
    ("oneway",   "Energy flows one way, and it leaks out as heat at every level."),
    ("callback", "So the savanna feeds many zebras, but only a few lions."),
    ("cta",      "Save this for your next bio exam."),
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
