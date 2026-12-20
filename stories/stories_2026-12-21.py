import os
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'story_template_nov2026.py')).read().split('# 1. Intro')[0])
OUT = os.path.join(HERE, '2026-12')
os.makedirs(OUT, exist_ok=True)
LIGHT = (200, 214, 226)

def save(im, name):
    p = os.path.join(OUT, name)
    im.save(p, 'JPEG', quality=90, optimize=True)
    print(p)

def dark_footer(d, text):
    f = F('Bold', 36, False)
    w = d.textlength(text, font=f) + 80
    x0 = (W - w) / 2
    d.rounded_rectangle((x0, 1560, x0 + w, 1640), 40, fill=NAVY)
    d.text((W // 2, 1600), text, font=f, fill=WHITE, anchor='mm')

def question(label, q, opts, name, qsize=100):
    im, d = base(NAVY, dark=True)
    y = block(d, 90, 430, label, F('Bold', 52, False), AMBER, 900)
    y = block(d, 90, y + 20, q, F('Black', qsize), WHITE, 900, 1.08)
    y += 50
    for o in opts:
        d.rounded_rectangle((90, y, 990, y + 112), 26, fill=(36, 66, 95))
        d.text((140, y + 56), o, font=F('Bold', 54), fill=WHITE, anchor='lm')
        y += 138
    block(d, 90, y + 20, 'Answer at 5:00 today', F('SemiBold', 44, False), LIGHT, 900)
    save(im, name)
    return y

def answer(head, big, steps, trap_title, trap, close, name):
    im, d = base()
    y = block(d, 90, 410, head, F('Black', 104), NAVY, 900, 1.05)
    # big idea first
    y += 20
    d.rounded_rectangle((90, y, 990, y + 100), 26, fill=TEAL)
    d.text((130, y + 50), big, font=F('Bold', 42, False), fill=WHITE, anchor='lm')
    y += 130; top = y; yy = y + 35
    for t, c in steps:
        yy = block(d, 130, yy, t, F('Bold', 46), c, 820) + 10
    d.rounded_rectangle((90, top, 990, yy + 20), 36, outline=(223, 234, 230), width=3)
    y = yy + 50
    tt = y
    yy = block(d, 130, y + 30, trap_title, F('Bold', 44, False), NAVY, 820)
    yy = block(d, 130, yy + 8, trap, F('Medium', 40, False), GRAY, 820)
    im2 = im
    d.rounded_rectangle((90, tt, 990, yy + 30), 30, fill=(252, 236, 210))
    yy = block(d, 130, tt + 30, trap_title, F('Bold', 44, False), NAVY, 820)
    yy = block(d, 130, yy + 8, trap, F('Medium', 40, False), GRAY, 820)
    y = block(d, 90, yy + 60, close, F('Bold', 42, False), TEAL, 900)
    footer(d, 'Follow for more')
    save(im, name)
    return y


ys = {}

# Mon 2:00 question (ACT-style geometry: perimeter -> area)
ys['mon1'] = question('ACT Math-style question',
    'A rectangle is 3 cm longer than it is wide. Its perimeter is 26 cm. What is its area?',
    ['A) 13 cm²', 'B) 40 cm²', 'C) 42.25 cm²', 'D) 64 cm²'], 'gg-2026-12-21-1400-question.jpg', 80)

# Mon 5:00 answer
ys['mon2'] = answer('Answer: B) 40',
    'Big idea: find both sides first',
    [('Width w, length w + 3', NAVY), ('2(w + w + 3) = 26, so w = 5', NAVY), ('Sides 5 and 8: area = 5 · 8 = 40', TEAL)],
    'Why not C) 42.25?',
    'That treats it like a square (26 ÷ 4 = 6.5 per side). The sides differ by 3, so find them first.',
    'Perimeter gives the sides. Area multiplies them.',
    'gg-2026-12-21-1700-answer.jpg')

# Tue 2:00 test tip: draw it first
im, d = base()
y = block(d, 90, 430, 'SAT + ACT Math tip', F('Bold', 52, False), TEAL, 900)
y = block(d, 90, y + 20, 'Draw it before you solve it.', F('Black', 108), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'A quick sketch shows what the question is really asking. Try it:', F('SemiBold', 48), GRAY, 880)
y += 40
for n, t in [('1', 'Sketch the shape or the situation.'), ('2', 'Label every number you are given.'), ('3', 'Mark what you need with a ?')]:
    d.ellipse((90, y, 180, y + 90), fill=TEAL)
    d.text((135, y + 45), n, font=F('Black', 48), fill=WHITE, anchor='mm')
    yy = block(d, 210, y + 18, t, F('Bold', 46), NAVY, 780)
    y = max(y + 130, yy + 40)
footer(d, 'More tips: follow us')
ys['tue1'] = y
save(im, 'gg-2026-12-22-1400-test-tip.jpg')

# Tue 5:00 Practice Hub free demo spotlight (Algebra I)
im, d = base(TEAL, dark=True)
d.ellipse((760, -160, 1260, 340), fill=(110, 165, 151))
d.text((90, 290), 'THE GOOD GRADE', font=F('Bold', 34, False), fill=AMBER)
y = block(d, 90, 430, 'Practice Hub', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, '10 free Algebra I questions', F('Black', 108), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'Try the Practice Hub free demo. Every open topic has 10 free questions.', F('SemiBold', 50), (235, 245, 242), 880)
y += 60
for t in ['No account needed', 'No card needed', 'Full explanations']:
    pill(d, 90, y, t, WHITE, NAVY, 42); y += 125
y = block(d, 90, y + 20, 'goodgradetutoring.com/practice-hub/try-free', F('SemiBold', 38, False), (235, 245, 242), 900)
footer(d, 'Try 10 free questions · link in bio')
ys['tue2'] = y
save(im, 'gg-2026-12-22-1700-practice-hub.jpg')

# Wed 2:00 Spanish: bilingual chemistry vocab
im, d = base(TEAL, dark=True)
y = block(d, 90, 430, 'Vocabulario bilingüe', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, 'Palabras de química', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 30, 'Lo principal: en química, muchas palabras se parecen en inglés y en español.', F('SemiBold', 44), (235, 245, 242), 890)
y += 40
for en, es in [('atom', 'átomo'), ('molecule', 'molécula'), ('element', 'elemento'), ('compound', 'compuesto'), ('reaction', 'reacción')]:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=(110, 165, 151))
    d.text((140, y + 52), en, font=F('Bold', 46), fill=WHITE, anchor='lm')
    d.text((940, y + 52), es, font=F('Bold', 46), fill=NAVY, anchor='rm')
    y += 124
footer(d, 'Clases en español: link en la bio')
ys['wed1'] = y
save(im, 'gg-2026-12-23-1400-espanol.jpg')

# Wed 5:00 blog spotlight (newest post, Dec 19)
im, d = base(AMBER)
d.rectangle((80, 280, 700, 336), fill=AMBER)
d.text((90, 290), 'NUEVO EN EL BLOG', font=F('Bold', 34, False), fill=NAVY)
y = block(d, 90, 430, '¿Qué es Álgebra 1? Guía para ayudar a su hijo', F('Black', 96), NAVY, 900, 1.06)
y = block(d, 90, y + 40, 'Puede ayudarle aunque usted no sepa álgebra.', F('SemiBold', 46), (60, 60, 60), 880)
y += 50
for t in ['Qué aprende su hijo', 'El examen estatal de Ohio', 'Cómo ayudarle en casa']:
    pill(d, 90, y, t, NAVY, WHITE, 40); y += 118
dark_footer(d, 'Léalo: link en la bio')
ys['wed2'] = y
save(im, 'gg-2026-12-23-1700-blog.jpg')

# Thu 2:00 how tutoring works: new semester
im, d = base()
y = block(d, 90, 430, 'Start the new semester strong', F('Black', 108), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'Live 1-on-1 online tutoring with our tutors, from home.', F('SemiBold', 48), GRAY, 880)
y += 50
for t in ['Free 30-minute consultation first', 'Math and science, K–12 to college', 'English, Spanish or both', 'A summary after every session']:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=WHITE, outline=(223, 234, 230), width=3)
    d.text((140, y + 52), t, font=F('Bold', 42), fill=NAVY, anchor='lm')
    y += 124
y = block(d, 90, y + 30, 'Based in Ohio, tutoring students online across the U.S.', F('SemiBold', 44), GRAY, 880)
footer(d, 'Free consultation: link in bio')
ys['thu1'] = y
save(im, 'gg-2026-12-24-1400-about.jpg')

# Thu 5:00 consultation CTA: plan for January
im, d = base(NAVY, dark=True)
y = block(d, 90, 430, 'Plan for January now', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'Book a free 30-minute consultation. Tell us the class or test, and we\'ll talk through a plan for the new semester.', F('SemiBold', 48), LIGHT, 880)
y += 60
for t in ['Book at goodgradetutoring.com/contact', 'Or text (937) 368-7471']:
    d.rounded_rectangle((90, y, 990, y + 110), 26, fill=(36, 66, 95))
    d.text((130, y + 55), t, font=F('Bold', 38, False), fill=WHITE, anchor='lm')
    y += 140
footer(d, 'Book free: link in bio')
ys['thu2'] = y
save(im, 'gg-2026-12-24-1700-consultation.jpg')

# Fri 2:00 question (SAT-style data: mean)
ys['fri1'] = question('SAT Math-style question',
    'The mean of 4 numbers is 10. A 5th number is added, and the mean becomes 12. What is the 5th number?',
    ['A) 2', 'B) 12', 'C) 14', 'D) 20'], 'gg-2026-12-25-1400-question.jpg', 72)

# Fri 5:00 answer
ys['fri2'] = answer('Answer: D) 20',
    'Big idea: mean × count = total',
    [('Before: 4 × 10 = 40', NAVY), ('After: 5 × 12 = 60', NAVY), ('5th number = 60 − 40 = 20', TEAL)],
    'Why not A) 2?',
    '2 is how much the mean went up. The new number has to lift the mean for all 5 numbers.',
    'Work with totals, not just the means.',
    'gg-2026-12-25-1700-answer.jpg')

print(ys)
