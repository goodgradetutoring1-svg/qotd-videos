"""Worked-problem videos in the style of the Nov 20 molarity reel that reached ~50k views on Facebook:
question already on the board at frame 0, calm narration, one handwritten line at a time (formula label, then the numbers),
result in teal, answer boxed, a small footnote, bottom subtitles, 'Try 10 free questions' end card.
python3 walkthrough_weekend.py <sat|sun> [--preview|--nomusic]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if False else '/home/claude/fmt')
from gg_engine import *

MALE = dict(voice='am_michael+am_fenrir@.55', speed=.93, lead=.12, subs=True, sub_y=1640, style='whiteboard')
def el(img, x, y, anim='wipe', atv=0.0, d=1.4, pen=True, **kw):
    e = dict(img=img, x=x, y=y, anim=anim, atv=atv, d=d, pen=pen); e.update(kw); return e
def off(b, x, y): return (b[0] + x, b[1] + y, b[2] + x, b[3] + y)
def end(l1, l2): return dict(kind='end', card=('questions', l1, l2), atv=0, d=.6)
def Q(text): return T(text, 'hand', 'Bold', 70, NAVY, maxw=900, lh=1.12)
def FIT(parts, size, color=NAVY, maxw=880):
    while True:
        im, b = ROW(parts, 'hand', 'Bold', size, color)
        if im.width <= maxw or size <= 40: return im, b
        size -= 2
X = 90

# ---------------------------------------------------------------- SAT: dilution (chemistry)
def sat():
    q = Q("How many mL of 6.0 M HCl do you need to make 500 mL of 0.30 M HCl?")
    g, _ = FIT(['M', {'sub': '1'}, ' = 6.0 M      M', {'sub': '2'}, ' = 0.30 M'], 58, GRAY)
    g2, _ = FIT(['V', {'sub': '2'}, ' = 500 mL      V', {'sub': '1'}, ' = ?'], 58, GRAY)
    f1, _ = FIT(['M', {'sub': '1'}, 'V', {'sub': '1'}, ' = M', {'sub': '2'}, 'V', {'sub': '2'}], 80)
    f2, _ = FIT(['V', {'sub': '1'}, ' = M', {'sub': '2'}, 'V', {'sub': '2'}, ' ÷ M', {'sub': '1'}], 80)
    f3, _ = FIT(['  = (0.30 × 500) ÷ 6.0'], 80)
    f4, b4 = FIT(['  = 150 ÷ 6.0 = ', {'t': '25 mL', 'c': TEAL}], 84, maxw=840)
    note = T("then add water up to 500 mL", 'hand', 'Bold', 54, GRAY, maxw=900)
    Y = dict(g=560, g2=640, f1=770, f2=900, f3=1020, f4=1150, note=1320)
    v = dict(name='gg-2026-11-28-worked-problem-dilution', beats=[
        dict(say="How many milliliters of six molar H C L do you need... to make five hundred milliliters of point three molar H C L?",
             els=[el(q, X, 280, anim='fade', pen=False, d=.2, atv=0)]),
        dict(say="This is a dilution... you take a strong stock and add water."),
        dict(say="First, write down what you know. The stock is six molar. You want five hundred milliliters at point three molar.",
             els=[el(g, X, Y['g'], atv=.2, d=1.6), el(g2, X, Y['g2'], atv=.6, d=1.4)]),
        dict(say="Adding water doesn't change the moles of acid. So M one V one equals M two V two.",
             els=[el(f1, X, Y['f1'], atv=.45, d=1.6)]),
        dict(say="We want V one... so divide both sides by M one.",
             els=[el(f2, X, Y['f2'], atv=.3, d=1.8)]),
        dict(say="Plug in. Point three times five hundred, divided by six. Both volumes are in milliliters, so the units match.",
             els=[el(f3, X, Y['f3'], atv=.05, d=1.8)]),
        dict(say="That's one fifty divided by six... twenty five milliliters.",
             els=[el(f4, X, Y['f4'], atv=.05, d=1.8, penc=TEAL),
                  dict(anim='stroke', pts=p_box(off(b4[-1], X, Y['f4']), 16), c=TEAL, atv=.85, d=.6, w=8, sfx='chime')]),
        dict(say="So you measure twenty five milliliters of the stock... then add water until you reach five hundred.",
             els=[el(note, X, Y['note'], atv=.45, d=1.8, penc=GRAY)]),
        dict(say="M one V one equals M two V two. Save this for your next chem test.", extra=.4),
        dict(say="And try ten free questions on our site. Link in bio.", els=[end('Try 10 free questions', 'Practice at your own pace.')]),
    ])
    v.update(MALE); return v

# ---------------------------------------------------------------- SUN: net force (physics)
def sun():
    q = Q("A 1,200 kg car speeds up from 0 to 20 m/s in 8.0 s. What net force acts on it?")
    g, _ = FIT(['m = 1,200 kg      t = 8.0 s'], 58, GRAY)
    g2, _ = FIT(['v: 0 ', {'arrow': 90, 'c': GRAY}, ' 20 m/s      F = ?'], 58, GRAY)
    a1, _ = FIT(['a = (change in v) ÷ t'], 78)
    a2, _ = FIT(['  = (20 − 0) ÷ 8.0 = ', {'t': '2.5 m/s', 'c': TEAL}, {'sup': '2', 'c': TEAL}], 78)
    f1, _ = FIT(['F = m × a'], 80)
    f2, b2 = FIT(['  = 1,200 × 2.5 = ', {'t': '3,000 N', 'c': TEAL}], 84, maxw=840)
    note = T("1 N = 1 kg·m/s²", 'hand', 'Bold', 54, GRAY, maxw=900)
    Y = dict(g=560, g2=640, a1=770, a2=890, f1=1040, f2=1160, note=1330)
    v = dict(name='gg-2026-11-29-worked-problem-net-force', beats=[
        dict(say="A twelve hundred kilogram car speeds up from zero to twenty meters per second in eight seconds. What net force acts on it?",
             els=[el(q, X, 280, anim='fade', pen=False, d=.2, atv=0)]),
        dict(say="Two steps... acceleration first, then Newton's second law."),
        dict(say="Write down what you know. The mass is twelve hundred kilograms. The speed goes from zero to twenty, in eight seconds.",
             els=[el(g, X, Y['g'], atv=.15, d=1.4), el(g2, X, Y['g2'], atv=.55, d=1.4)]),
        dict(say="Step one. Acceleration is the change in velocity divided by time.",
             els=[el(a1, X, Y['a1'], atv=.2, d=1.8)]),
        dict(say="Twenty minus zero, divided by eight... two point five meters per second squared.",
             els=[el(a2, X, Y['a2'], atv=.05, d=2.0, penc=TEAL)]),
        dict(say="Step two. Newton's second law... force equals mass times acceleration.",
             els=[el(f1, X, Y['f1'], atv=.35, d=1.2)]),
        dict(say="Twelve hundred times two point five... three thousand newtons.",
             els=[el(f2, X, Y['f2'], atv=.05, d=1.8, penc=TEAL),
                  dict(anim='stroke', pts=p_box(off(b2[-1], X, Y['f2']), 16), c=TEAL, atv=.85, d=.6, w=8, sfx='chime')]),
        dict(say="A newton is just a kilogram meter per second squared... so the units check out.",
             els=[el(note, X, Y['note'], atv=.2, d=1.4, penc=GRAY)]),
        dict(say="Acceleration first, then F equals m a. Save this for your next physics test.", extra=.4),
        dict(say="And try ten free questions on our site. Link in bio.", els=[end('Try 10 free questions', 'Practice at your own pace.')]),
    ])
    v.update(MALE); return v

if __name__ == '__main__':
    which = sys.argv[1]; v = {'sat': sat, 'sun': sun}[which]()
    os.makedirs('/home/claude/fmt/out', exist_ok=True)
    out = f"/home/claude/fmt/out/{v['name']}{'-nomusic' if '--nomusic' in sys.argv else ''}.mp4"
    if '--early' in sys.argv: v['shots'] = [0.0, 1.0, 3.0, 5.0]
    build(v, out, preview='--preview' in sys.argv or '--early' in sys.argv, music='--nomusic' not in sys.argv)
