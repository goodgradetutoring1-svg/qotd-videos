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

# Mon 2:00 question (SAT-style percent change)
ys['mon1'] = question('SAT Math-style question',
    'A $40 hoodie is on sale for $30. By what percent did the price drop?',
    ['A) 10%', 'B) 25%', 'C) 33⅓%', 'D) 75%'], 'gg-2026-12-07-1400-question.jpg', 84)

# Mon 5:00 answer
ys['mon2'] = answer('Answer: B) 25%',
    'Big idea: % change = change ÷ original',
    [('Change: $40 − $30 = $10', NAVY), ('Original price: $40', NAVY), ('$10 ÷ $40 = 0.25 = 25%', TEAL)],
    'Why not C) 33⅓%?',
    'That divides by $30, the NEW price. Percent change always compares to where you started.',
    'Change ÷ original. Every time.',
    'gg-2026-12-07-1700-answer.jpg')

# Tue 2:00 test tip: test the answer choices
im, d = base()
y = block(d, 90, 430, 'SAT + ACT tip', F('Bold', 52, False), TEAL, 900)
y = block(d, 90, y + 20, 'Stuck? Test the answer choices.', F('Black', 108), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'On multiple choice, one of the four answers works. Plug them in:', F('SemiBold', 48), GRAY, 880)
y += 40
for n, t in [('1', 'Choices in order? Start with a middle one.'), ('2', 'Plug it into the question.'), ('3', 'Too big or too small? Go the other way.')]:
    d.ellipse((90, y, 180, y + 90), fill=TEAL)
    d.text((135, y + 45), n, font=F('Black', 48), fill=WHITE, anchor='mm')
    yy = block(d, 210, y + 18, t, F('Bold', 46), NAVY, 780)
    y = max(y + 130, yy + 40)
footer(d, 'More tips: follow us')
ys['tue1'] = y
save(im, 'gg-2026-12-08-1400-test-tip.jpg')

# Tue 5:00 Practice Hub free demo spotlight (ACT Math)
im, d = base(TEAL, dark=True)
d.ellipse((760, -160, 1260, 340), fill=(110, 165, 151))
d.text((90, 290), 'THE GOOD GRADE', font=F('Bold', 34, False), fill=AMBER)
y = block(d, 90, 430, 'Practice Hub', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, '10 free ACT Math questions', F('Black', 108), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'Try the Practice Hub free demo. Every open topic has 10 free questions.', F('SemiBold', 50), (235, 245, 242), 880)
y += 60
for t in ['No account needed', 'No card needed', 'Full explanations']:
    pill(d, 90, y, t, WHITE, NAVY, 42); y += 125
y = block(d, 90, y + 20, 'goodgradetutoring.com/practice-hub/try-free', F('SemiBold', 38, False), (235, 245, 242), 900)
footer(d, 'Try 10 free questions · link in bio')
ys['tue2'] = y
save(im, 'gg-2026-12-08-1700-practice-hub.jpg')

# Wed 2:00 Spanish: bilingual algebra vocab
im, d = base(TEAL, dark=True)
y = block(d, 90, 430, 'Vocabulario bilingüe', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, 'Palabras de álgebra', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 30, 'Si su hijo las conoce en los dos idiomas, la tarea es más fácil.', F('SemiBold', 44), (235, 245, 242), 890)
y += 40
for en, es in [('variable', 'variable'), ('coefficient', 'coeficiente'), ('exponent', 'exponente'), ('inequality', 'desigualdad'), ('slope', 'pendiente')]:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=(110, 165, 151))
    d.text((140, y + 52), en, font=F('Bold', 46), fill=WHITE, anchor='lm')
    d.text((940, y + 52), es, font=F('Bold', 46), fill=NAVY, anchor='rm')
    y += 124
footer(d, 'Clases en español: link en la bio')
ys['wed1'] = y
save(im, 'gg-2026-12-09-1400-espanol.jpg')

# Wed 5:00 blog spotlight (newest post, Dec 5)
im, d = base(AMBER)
d.rectangle((80, 280, 700, 336), fill=AMBER)
d.text((90, 290), 'NUEVO EN EL BLOG', font=F('Bold', 34, False), fill=NAVY)
y = block(d, 90, 430, 'Cómo leer la boleta de calificaciones de su hijo', F('Black', 96), NAVY, 900, 1.06)
y = block(d, 90, y + 40, 'Una guía en español del report card, con las palabras en inglés que verá.', F('SemiBold', 46), (60, 60, 60), 880)
y += 50
for t in ['Las notas', 'Los comentarios', 'La asistencia', 'Un plan para después']:
    pill(d, 90, y, t, NAVY, WHITE, 40); y += 118
dark_footer(d, 'Léalo: link en la bio')
ys['wed2'] = y
save(im, 'gg-2026-12-09-1700-blog.jpg')

# Thu 2:00 how tutoring works: winter break
im, d = base()
y = block(d, 90, 430, 'Winter break tutoring', F('Black', 108), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'Break is a calm time to fill gaps before the new semester.', F('SemiBold', 48), GRAY, 880)
y += 50
for t in ['Live 1-on-1 online with our tutors', 'A summary after every session', 'English, Spanish or both']:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=WHITE, outline=(223, 234, 230), width=3)
    d.text((140, y + 52), t, font=F('Bold', 42), fill=NAVY, anchor='lm')
    y += 124
y = block(d, 90, y + 30, 'Based in Ohio, tutoring students online across the U.S.', F('SemiBold', 44), GRAY, 880)
footer(d, 'Free consultation: link in bio')
ys['thu1'] = y
save(im, 'gg-2026-12-10-1400-about.jpg')

# Thu 5:00 consultation CTA: report card questions
im, d = base(NAVY, dark=True)
y = block(d, 90, 430, 'Report card got you thinking?', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'Book a free 30-minute consultation. Tell us the class and what you\'re seeing, and we\'ll talk through options.', F('SemiBold', 48), LIGHT, 880)
y += 60
for t in ['Book at goodgradetutoring.com/contact', 'Or text (937) 368-7471']:
    d.rounded_rectangle((90, y, 990, y + 110), 26, fill=(36, 66, 95))
    d.text((130, y + 55), t, font=F('Bold', 38, False), fill=WHITE, anchor='lm')
    y += 140
footer(d, 'Book free: link in bio')
ys['thu2'] = y
save(im, 'gg-2026-12-10-1700-consultation.jpg')

# Fri 2:00 question (AP Chem-style stoichiometry)
ys['fri1'] = question('AP Chem-style question',
    'CH₄ + 2O₂ → CO₂ + 2H₂O\nHow many moles of O₂ react with 2 mol of CH₄?',
    ['A) 1 mol', 'B) 2 mol', 'C) 4 mol', 'D) 8 mol'], 'gg-2026-12-11-1400-question.jpg', 76)

# Fri 5:00 answer
ys['fri2'] = answer('Answer: C) 4 mol',
    'Big idea: coefficients are mole ratios',
    [('1 CH₄ : 2 O₂', NAVY), ('2 mol CH₄ needs twice that:', NAVY), ('2 × 2 = 4 mol O₂', TEAL)],
    'Why not B) 2 mol?',
    '2 is the O₂ for ONE mole of CH₄. You have 2 moles, so scale the ratio up.',
    'Read the coefficients as a ratio, then scale.',
    'gg-2026-12-11-1700-answer.jpg')

print(ys)
