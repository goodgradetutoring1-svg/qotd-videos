import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'story_template_nov2026.py')).read().split('# 1. Intro')[0])
OUT = os.path.join(HERE, '2026-11')
OUT12 = os.path.join(HERE, '2026-12')
os.makedirs(OUT12, exist_ok=True)
LIGHT = (200, 214, 226)

def save(im, name):
    folder = OUT12 if name.startswith('gg-2026-12') else OUT
    p = os.path.join(folder, name)
    im.save(p, 'JPEG', quality=90, optimize=True)
    print(p)

def question(label, q, opts, name):
    im, d = base(NAVY, dark=True)
    y = block(d, 90, 430, label, F('Bold', 52, False), AMBER, 900)
    y = block(d, 90, y + 20, q, F('Black', 104), WHITE, 900, 1.06)
    y += 50
    for o in opts:
        d.rounded_rectangle((90, y, 990, y + 112), 26, fill=(36, 66, 95))
        d.text((140, y + 56), o, font=F('Bold', 54), fill=WHITE, anchor='lm')
        y += 138
    block(d, 90, y + 20, 'Answer at 4:15 today', F('SemiBold', 44, False), LIGHT, 900)
    save(im, name)

def answer(head, steps, trap_title, trap, name):
    im, d = base()
    y = block(d, 90, 430, head, F('Black', 110), NAVY, 900, 1.05)
    y += 40; top = y; yy = y + 45
    for t, c in steps:
        yy = block(d, 140, yy, t, F('Bold', 52), c, 820) + 14
    d.rounded_rectangle((90, top, 990, yy + 30), 36, outline=(223, 234, 230), width=3)
    y = yy + 70
    d.rounded_rectangle((90, y, 990, y + 330), 30, fill=(252, 236, 210))
    yy = block(d, 130, y + 35, trap_title, F('Bold', 46, False), NAVY, 820)
    block(d, 130, yy + 10, trap, F('Medium', 44, False), GRAY, 820)
    footer(d, 'Follow for more')
    save(im, name)

# Mon 12:15 question (elementary: comparing decimals)
question('Decimals question', 'Which number\nis the greatest?', ['A) 0.58', 'B) 0.6', 'C) 0.508', 'D) 0.06'], 'gg-2026-11-30-1215-question.jpg')

# Mon 4:15 answer
answer('Answer: B) 0.6',
       [('Give them all 3 decimal places:', NAVY), ('0.580 · 0.600 · 0.508 · 0.060', NAVY), ('0.600 is the greatest.', TEAL)],
       'Why not A) 0.58?',
       '58 looks bigger than 6, but more digits doesn\'t mean bigger. Compare place by place: 6 tenths beats 5 tenths.',
       'gg-2026-11-30-1615-answer.jpg')

# Tue 12:15 test tip: answer the question they actually ask
im, d = base()
y = block(d, 90, 430, 'Test tip', F('Bold', 52, False), TEAL, 900)
y = block(d, 90, y + 20, 'Reread the last line.', F('Black', 112), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'Before you pick an answer, check what the question asks for:', F('SemiBold', 50), GRAY, 880)
y += 40
for n, t in [('1', 'x, or 2x, or x + 1?'), ('2', 'Minutes or hours?'), ('3', 'The part or the total?')]:
    d.ellipse((90, y, 180, y + 90), fill=TEAL)
    d.text((135, y + 45), n, font=F('Black', 48), fill=WHITE, anchor='mm')
    block(d, 210, y + 18, t, F('Bold', 48), NAVY, 780)
    y += 130
d.rounded_rectangle((90, y + 30, 990, y + 180), 30, fill=SOFT)
block(d, 130, y + 65, 'Works for SAT, ACT and class tests.', F('Bold', 44, False), NAVY, 820)
footer(d, 'More tips: follow us')
save(im, 'gg-2026-12-01-1215-test-tip.jpg')

# Tue 4:15 Practice Hub free demo spotlight (SAT Math)
im, d = base(TEAL, dark=True)
d.ellipse((760, -160, 1260, 340), fill=(110, 165, 151))
d.text((90, 290), 'THE GOOD GRADE', font=F('Bold', 34, False), fill=AMBER)
y = block(d, 90, 430, 'Practice Hub', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, '10 free SAT Math questions', F('Black', 108), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'Try the Practice Hub free demo. Every open topic has 10 free questions.', F('SemiBold', 50), (235, 245, 242), 880)
y += 60
for t in ['No account needed', 'No card needed', 'Math, science + test prep']:
    pill(d, 90, y, t, WHITE, NAVY, 42); y += 125
block(d, 90, y + 20, 'goodgradetutoring.com/practice-hub/try-free', F('SemiBold', 38, False), (235, 245, 242), 900)
footer(d, 'Try 10 free questions · link in bio')
save(im, 'gg-2026-12-01-1615-practice-hub.jpg')

# Wed 12:15 Spanish: bilingual fractions & decimals vocab
im, d = base(TEAL, dark=True)
y = block(d, 90, 430, 'Vocabulario bilingüe', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, 'Fracciones y decimales', F('Black', 104), WHITE, 900, 1.05)
y += 50
for en, es in [('fraction', 'fracción'), ('numerator', 'numerador'), ('denominator', 'denominador'), ('decimal point', 'punto decimal'), ('percent', 'porcentaje')]:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=(110, 165, 151))
    d.text((140, y + 52), en, font=F('Bold', 46), fill=WHITE, anchor='lm')
    d.text((940, y + 52), es, font=F('Bold', 46), fill=NAVY, anchor='rm')
    y += 124
footer(d, 'Clases en español: link en la bio')
save(im, 'gg-2026-12-02-1215-espanol.jpg')

# Wed 4:15 blog spotlight (newest post)
im, d = base(AMBER)
d.rectangle((80, 280, 700, 336), fill=AMBER)
d.text((90, 290), 'NUEVO EN EL BLOG', font=F('Bold', 34, False), fill=NAVY)
y = block(d, 90, 430, '¿Qué es la FAFSA? Guía en español para padres', F('Black', 100), NAVY, 900, 1.06)
y = block(d, 90, y + 40, 'Una guía clara para familias hispanas en Ohio.', F('SemiBold', 48), (60, 60, 60), 880)
y += 50
for t in ['Qué es la FAFSA', 'Cuándo se llena la de 2027–28', 'Ayuda gratis en español']:
    pill(d, 90, y, t, NAVY, WHITE, 40); y += 118
w = d.textlength('Léalo: link en la bio', font=F('Bold', 36, False)) + 80
x0 = (W - w) / 2
d.rounded_rectangle((x0, 1560, x0 + w, 1640), 40, fill=NAVY)
d.text((W // 2, 1600), 'Léalo: link en la bio', font=F('Bold', 36, False), fill=WHITE, anchor='mm')
save(im, 'gg-2026-12-02-1615-blog.jpg')

# Thu 12:15 how tutoring works: who we help
im, d = base()
y = block(d, 90, 430, 'Who we help', F('Black', 112), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'Live 1-on-1 online tutoring in math and science with our tutors.', F('SemiBold', 48), GRAY, 880)
y += 50
for who, what in [('K–12 students', 'Math + science'), ('College students', 'Math + science'), ('Adult learners', 'Math + science')]:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=WHITE, outline=(223, 234, 230), width=3)
    d.text((140, y + 52), who, font=F('Bold', 46), fill=NAVY, anchor='lm')
    d.text((940, y + 52), what, font=F('Bold', 40), fill=TEAL, anchor='rm')
    y += 124
y = block(d, 90, y + 30, 'English, Spanish or both. Based in Ohio, tutoring students online across the U.S.', F('SemiBold', 44), GRAY, 880)
footer(d, 'Free consultation: link in bio')
save(im, 'gg-2026-12-03-1215-about.jpg')

# Thu 4:15 consultation CTA: finals season
im, d = base(NAVY, dark=True)
y = block(d, 90, 430, 'Finals are coming. Make a plan.', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'Start with a free 30-minute consultation. Tell us the class and the test date, and we\'ll talk through next steps.', F('SemiBold', 48), LIGHT, 880)
y += 60
for t in ['Book at goodgradetutoring.com/contact', 'Or text (937) 368-7471']:
    d.rounded_rectangle((90, y, 990, y + 110), 26, fill=(36, 66, 95))
    d.text((130, y + 55), t, font=F('Bold', 38, False), fill=WHITE, anchor='lm')
    y += 140
footer(d, 'Book free: link in bio')
save(im, 'gg-2026-12-03-1615-consultation.jpg')

# Fri 12:15 question (SAT-style algebra)
question('SAT Math-style question', 'If 3x + 2 = 17,\nwhat is 6x + 4?', ['A) 5', 'B) 10', 'C) 34', 'D) 36'], 'gg-2026-12-04-1215-question.jpg')

# Fri 4:15 answer
answer('Answer: C) 34',
       [('6x + 4 is just 2 × (3x + 2).', NAVY), ('So 6x + 4 = 2 × 17', NAVY), ('= 34', TEAL)],
       'Why not A) 5?',
       '5 is x. It\'s right for x, but the question asks for 6x + 4. Always reread what they want.',
       'gg-2026-12-04-1615-answer.jpg')
