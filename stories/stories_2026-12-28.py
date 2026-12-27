import os
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'story_template_nov2026.py')).read().split('# 1. Intro')[0])
OUT = os.path.join(HERE, '2026-12')
os.makedirs(OUT, exist_ok=True)
LIGHT = (200, 214, 226)

def save(im, name):
    folder = os.path.join(HERE, name[3:10]); os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, name)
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

# Mon 2:00 question (SAT-style systems)
ys['mon1'] = question('SAT Math-style question',
    'If x + y = 10 and x − y = 4, what is the value of xy?',
    ['A) 14', 'B) 21', 'C) 24', 'D) 40'], 'gg-2026-12-28-1400-question.jpg', 96)

# Mon 5:00 answer
ys['mon2'] = answer('Answer: B) 21',
    'Big idea: find x and y first',
    [('Add the equations: 2x = 14, so x = 7', NAVY), ('Then y = 10 − 7 = 3', NAVY), ('xy = 7 · 3 = 21', TEAL)],
    'Why not D) 40?',
    '10 · 4 multiplies the two equations: (x + y)(x − y) = x² − y² = 40. That is not xy.',
    'Solve for each variable, then answer what was asked.',
    'gg-2026-12-28-1700-answer.jpg')

# Tue 2:00 test tip: SAT built-in graphing calculator
im, d = base()
y = block(d, 90, 430, 'Digital SAT Math tip', F('Bold', 52, False), TEAL, 900)
y = block(d, 90, y + 20, 'Let the graph do the work.', F('Black', 108), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'The Digital SAT has a graphing calculator built in. To check an equation:', F('SemiBold', 48), GRAY, 880)
y += 40
for n, t in [('1', 'Type each side as its own line.'), ('2', 'Find where the two graphs cross.'), ('3', 'That x-value is the solution.')]:
    d.ellipse((90, y, 180, y + 90), fill=TEAL)
    d.text((135, y + 45), n, font=F('Black', 48), fill=WHITE, anchor='mm')
    yy = block(d, 210, y + 18, t, F('Bold', 46), NAVY, 780)
    y = max(y + 130, yy + 40)
footer(d, 'More tips: follow us')
ys['tue1'] = y
save(im, 'gg-2026-12-29-1400-test-tip.jpg')

# Wed 2:00 Spanish: bilingual physics vocab
im, d = base(TEAL, dark=True)
y = block(d, 90, 430, 'Vocabulario bilingüe', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, 'Palabras de física', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 30, 'Lo principal: la física explica cómo y por qué se mueven las cosas.', F('SemiBold', 44), (235, 245, 242), 890)
y += 40
for en, es in [('force', 'fuerza'), ('mass', 'masa'), ('velocity', 'velocidad'), ('acceleration', 'aceleración'), ('energy', 'energía')]:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=(110, 165, 151))
    d.text((140, y + 52), en, font=F('Bold', 46), fill=WHITE, anchor='lm')
    d.text((940, y + 52), es, font=F('Bold', 46), fill=NAVY, anchor='rm')
    y += 124
footer(d, 'Clases en español: link en la bio')
ys['wed1'] = y
save(im, 'gg-2026-12-30-1400-espanol.jpg')

# Wed 5:00 blog spotlight (newest post, Dec 26)
im, d = base(AMBER)
d.rectangle((80, 280, 700, 336), fill=AMBER)
d.text((90, 290), 'NUEVO EN EL BLOG', font=F('Bold', 34, False), fill=NAVY)
y = block(d, 90, 430, '¿Qué es el programa ESL en la escuela? Guía para padres', F('Black', 96), NAVY, 900, 1.06)
y = block(d, 90, y + 40, 'Lo que significa el apoyo en inglés para su hijo.', F('SemiBold', 46), (60, 60, 60), 880)
y += 50
for t in ['Cómo lo identifica la escuela', 'Qué apoyo puede recibir', 'Preguntas para la escuela']:
    pill(d, 90, y, t, NAVY, WHITE, 40); y += 118
dark_footer(d, 'Léalo: link en la bio')
ys['wed2'] = y
save(im, 'gg-2026-12-30-1700-blog.jpg')

# Thu 2:00 how tutoring works: 3 steps
im, d = base()
y = block(d, 90, 430, 'How tutoring works', F('Black', 108), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'Three simple steps, all online, from home.', F('SemiBold', 48), GRAY, 880)
y += 40
for n, t in [('1', 'Book a free 30-minute consultation'), ('2', 'Meet live, 1-on-1, with our tutors'), ('3', 'Get a summary after every session')]:
    d.ellipse((90, y, 180, y + 90), fill=TEAL)
    d.text((135, y + 45), n, font=F('Black', 48), fill=WHITE, anchor='mm')
    yy = block(d, 210, y + 18, t, F('Bold', 44), NAVY, 780)
    y = max(y + 130, yy + 40)
y = block(d, 90, y + 10, 'English, Spanish or both. Based in Ohio, tutoring students online across the U.S.', F('SemiBold', 44), GRAY, 880)
footer(d, 'Free consultation: link in bio')
ys['thu1'] = y
save(im, 'gg-2026-12-31-1400-about.jpg')

# Fri 2:00 question (AP Physics 1-style: F = ma)
ys['fri1'] = question('AP Physics 1-style question',
    'A 2 kg cart speeds up from 3 m/s to 7 m/s in 2 s. What is the net force on it?',
    ['A) 4 N', 'B) 7 N', 'C) 10 N', 'D) 14 N'], 'gg-2027-01-01-1400-question.jpg', 80)

# Fri 5:00 answer
ys['fri2'] = answer('Answer: A) 4 N',
    'Big idea: net force causes acceleration',
    [('a = (7 − 3) ÷ 2 = 2 m/s²', NAVY), ('F = ma = 2 kg × 2 m/s²', NAVY), ('F = 4 N', TEAL)],
    'Why not D) 14 N?',
    '2 × 7 uses the final speed. F = ma needs the acceleration: how fast the speed changes.',
    'Find the acceleration first, then F = ma.',
    'gg-2027-01-01-1700-answer.jpg')

print(ys)
