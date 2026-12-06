# Episode 013 — Newton's first law / inertia (AP Physics 1, Unit 2: Force and Translational Dynamics). Physics. Format B (MISCONCEPTION-FIRST). Normal look. Male voice.
# Science check: Newton's first law: an object's velocity (speed AND direction) stays constant unless a nonzero NET force acts on it;
# an object at rest stays at rest (velocity zero is a constant velocity). Inertia = an object's tendency to resist changes in its motion.
# A sliding puck slows because kinetic friction (and a little air drag) acts opposite its motion: large on carpet, small on smooth ice.
# Gravity and the normal force cancel vertically, so with no friction/drag the horizontal net force is zero and the puck would keep its velocity.
# Myth busted: "motion needs a force to keep going" (the old impetus idea). Forces change motion (accelerate); they are not needed to maintain it.
# Big picture: Newton's laws describe how forces change motion; law 1 is the zero-net-force case.
BEATS = [
    ("hook",     "A sliding puck doesn't stop because it runs out of force. Friction stops it."),
    ("big",      "Newton's laws explain how forces change motion. The first law covers zero net force."),
    ("answer",   "With zero net force, a moving object keeps going, same speed, same direction."),
    ("hook2",    "Here's what your AP Physics exam tests. Why does the puck slow?"),
    ("carpet",   "On carpet, friction pulls back hard. The puck stops fast."),
    ("ice",      "On smooth ice, friction is tiny. The puck glides farther."),
    ("none",     "With nothing pulling back, it never slows down."),
    ("title",    "That's inertia, Newton's first law."),
    ("rule",     "For your exam: zero net force means constant velocity."),
    ("callback", "Forces don't keep things moving. They change motion."),
    ("cta",      "Save this for your next physics test."),
]
PH = {}

if __name__ == '__main__':
    import re
    tot = 0; longest = (0, '')
    for bid, t in BEATS:
        n = len(t.split()); tot += n
        for s in re.split(r'(?<=[.?!:])\s+', t):
            k = len(s.split())
            if k > longest[0]: longest = (k, s)
    print('words', tot, 'longest', longest)
