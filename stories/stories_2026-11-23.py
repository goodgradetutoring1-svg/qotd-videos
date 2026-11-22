import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'story_template_nov2026.py')).read().split('# 1. Intro')[0])
OUT = os.path.join(HERE, '2026-11')
LIGHT = (200, 214, 226)

def save(im, name):
    p = os.path.join(OUT, name)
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

# Mon 12:15 question (elementary: order of operations)

# Mon 12:15 question (middle school fractions)
question('Fractions question', 'What is\n2/3 + 1/4?', ['A) 3/7', 'B) 3/12', 'C) 11/12', 'D) 5/6'], 'gg-2026-11-23-1215-question.jpg')

# Mon 4:15 answer
answer('Answer: C) 11/12',
       [('Common denominator: 12', NAVY), ('2/3 = 8/12   and   1/4 = 3/12', NAVY), ('8/12 + 3/12 = 11/12', TEAL)],
       'Why not A) 3/7?',
       'That adds the tops and the bottoms. Make the bottoms match first, then add the tops.',
       'gg-2026-11-23-1615-answer.jpg')

# Tue 12:15 study tip: short daily practice
im, d = base()
y = block(d, 90, 430, 'Study tip', F('Bold', 52, False), TEAL, 900)
y = block(d, 90, y + 20, 'Short sessions beat cramming.', F('Black', 112), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'Instead of one long night before the test, try:', F('SemiBold', 50), GRAY, 880)
y += 40
for n, t in [('1', '20–30 minutes a day'), ('2', 'Mix old topics with new'), ('3', 'Quiz yourself, don\'t just reread')]:
    d.ellipse((90, y, 180, y + 90), fill=TEAL)
    d.text((135, y + 45), n, font=F('Black', 48), fill=WHITE, anchor='mm')
    block(d, 210, y + 18, t, F('Bold', 48), NAVY, 780)
    y += 130
d.rounded_rectangle((90, y + 30, 990, y + 180), 30, fill=SOFT)
block(d, 130, y + 65, 'Works for SAT, ACT and class tests.', F('Bold', 44, False), NAVY, 820)
footer(d, 'More tips: follow us')
save(im, 'gg-2026-11-24-1215-study-tip.jpg')

# Tue 4:15 free resource: Algebra Essentials cheat sheet
im, d = base(TEAL, dark=True)
d.ellipse((760, -160, 1260, 340), fill=(110, 165, 151))
d.text((90, 290), 'THE GOOD GRADE', font=F('Bold', 34, False), fill=AMBER)
y = block(d, 90, 430, 'Free Algebra Essentials cheat sheet', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'The key algebra rules on one printable page. Free to download.', F('SemiBold', 50), (235, 245, 242), 880)
y += 60
for t in ['Printable PDF', 'Great for homework + tests', '100% free']:
    pill(d, 90, y, t, WHITE, NAVY, 42); y += 125
footer(d, 'Get it: link in bio')
save(im, 'gg-2026-11-24-1615-resource.jpg')

# Wed 12:15 Spanish: bilingual geometry vocab
im, d = base(TEAL, dark=True)
y = block(d, 90, 430, 'Vocabulario bilingüe', F('Bold', 52, False), AMBER, 900)
y = block(d, 90, y + 20, 'Geometría en dos idiomas', F('Black', 104), WHITE, 900, 1.05)
y += 50
for en, es in [('area', 'área'), ('perimeter', 'perímetro'), ('angle', 'ángulo'), ('triangle', 'triángulo'), ('right angle', 'ángulo recto')]:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=(110, 165, 151))
    d.text((140, y + 52), en, font=F('Bold', 46), fill=WHITE, anchor='lm')
    d.text((940, y + 52), es, font=F('Bold', 46), fill=NAVY, anchor='rm')
    y += 124
footer(d, 'Clases en español: link en la bio')
save(im, 'gg-2026-11-25-1215-espanol.jpg')

# Wed 4:15 blog spotlight (newest post)
im, d = base(AMBER)
d.rectangle((80, 280, 700, 336), fill=AMBER)
d.text((90, 290), 'NUEVO EN EL BLOG', font=F('Bold', 34, False), fill=NAVY)
y = block(d, 90, 430, '¿Qué es el SAT y el ACT? Guía para padres en Ohio', F('Black', 96), NAVY, 900, 1.06)
y = block(d, 90, y + 40, 'Una guía en español sobre los dos exámenes, explicada para padres.', F('SemiBold', 48), (60, 60, 60), 880)
y += 50
for t in ['Cómo son los exámenes', 'El 11.º grado en Ohio', 'Apoyos para estudiantes']:
    pill(d, 90, y, t, NAVY, WHITE, 40); y += 118
w = d.textlength('Léalo: link en la bio', font=F('Bold', 36, False)) + 80
x0 = (W - w) / 2
d.rounded_rectangle((x0, 1560, x0 + w, 1640), 40, fill=NAVY)
d.text((W // 2, 1600), 'Léalo: link en la bio', font=F('Bold', 36, False), fill=WHITE, anchor='mm')
save(im, 'gg-2026-11-25-1615-blog.jpg')

# Thu 12:15 about: family-owned + Thanksgiving
im, d = base()
y = block(d, 90, 430, 'Happy Thanksgiving from our family', F('Black', 104), NAVY, 900, 1.05)
y = block(d, 90, y + 40, 'The Good Grade is a family-owned, husband-and-wife team. We\'re thankful for every student and parent we work with.', F('SemiBold', 48), GRAY, 880)
y += 50
for who, what in [('Odelin', 'Math'), ('Brandon', 'Sciences')]:
    d.rounded_rectangle((90, y, 990, y + 104), 26, fill=WHITE, outline=(223, 234, 230), width=3)
    d.text((140, y + 52), who, font=F('Bold', 48), fill=NAVY, anchor='lm')
    d.text((940, y + 52), what, font=F('Bold', 48), fill=TEAL, anchor='rm')
    y += 124
block(d, 90, y + 30, 'Live 1-on-1 online, in English, Spanish or both.', F('SemiBold', 46), GRAY, 880)
footer(d, 'Meet us: link in bio')
save(im, 'gg-2026-11-26-1215-about.jpg')

# Thu 4:15 consultation CTA: plan for the new semester
im, d = base(NAVY, dark=True)
y = block(d, 90, 430, 'Get a head start on January', F('Black', 104), WHITE, 900, 1.05)
y = block(d, 90, y + 40, 'Planning help for next semester? Start with a free 30-minute consultation.', F('SemiBold', 48), LIGHT, 880)
y += 60
for t in ['Book online at goodgradetutoring.com', 'Or call/text (937) 368-7471']:
    d.rounded_rectangle((90, y, 990, y + 110), 26, fill=(36, 66, 95))
    d.text((140, y + 55), t, font=F('Bold', 42, False), fill=WHITE, anchor='lm')
    y += 140
footer(d, 'Book free: link in bio')
save(im, 'gg-2026-11-26-1615-consultation.jpg')

# Fri 12:15 question (physics: average speed)
question('Physics question', 'A car travels\n150 km in 2.5 h.\nAverage speed?', ['A) 50 km/h', 'B) 60 km/h', 'C) 75 km/h', 'D) 375 km/h'], 'gg-2026-11-27-1215-question.jpg')

# Fri 4:15 answer
answer('Answer:\nB) 60 km/h',
       [('Speed = distance ÷ time', NAVY), ('150 km ÷ 2.5 h', NAVY), ('= 60 km/h', TEAL)],
       'Why not D) 375?',
       'That multiplies distance by time. For speed, divide distance by time.',
       'gg-2026-11-27-1615-answer.jpg')
