"""Enzyme lock-and-key animated story sample. Flat muted illustration, drawn with Cairo."""
import json, math, os, sys, subprocess, re
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
GROUND = 1480
# palette
SKY0, SKY1 = (0.075, 0.10, 0.15), (0.13, 0.17, 0.24)
CREAM = (0.95, 0.92, 0.86); INK = (0.07, 0.08, 0.11)
GOLD = (0.89, 0.69, 0.33); GOLD_D = (0.55, 0.40, 0.17)
GRAYK = (0.60, 0.61, 0.66); GRAY_D = (0.33, 0.34, 0.39)
TEAL = (0.30, 0.52, 0.49); TEAL_D = (0.17, 0.33, 0.31); TEAL_L = (0.42, 0.66, 0.62)
RED = (0.82, 0.33, 0.30); LAMP = (1.0, 0.84, 0.55)
STEEL = (0.62, 0.65, 0.70)

def ease(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)
def clamp(t): return max(0., min(1., t))
def lerp(a, b, t): return a + (b - a) * t
def seg(u, a, b): return clamp((u - a) / (b - a)) if b > a else float(u >= a)

# ---------------------------------------------------------------- primitives
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def fill_stroke(c, fill, stroke=INK, lw=4, a=1.0):
    c.set_source_rgba(*fill, a); c.fill_preserve(); c.set_source_rgba(*stroke, a); c.set_line_width(lw); c.stroke()

def text(c, s, x, y, size, color=CREAM, a=1.0, weight='bold', align='center', family='Inter', spacing=0):
    c.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if weight == 'bold' else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    if spacing:
        widths = [c.text_extents(ch).x_advance + spacing for ch in s]; tw = sum(widths) - spacing
        xx = x - tw / 2 if align == 'center' else x
        c.set_source_rgba(*color, a)
        for ch, wd in zip(s, widths): c.move_to(xx, y); c.show_text(ch); xx += wd
        return tw
    e = c.text_extents(s); xx = {'center': x - e.x_advance / 2, 'left': x, 'right': x - e.x_advance}[align]
    c.move_to(xx, y); c.set_source_rgba(*color, a); c.show_text(s); return e.x_advance

def text_w(c, s, size):
    c.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    return c.text_extents(s).x_advance

# ---------------------------------------------------------------- backgrounds
def night(c, dim=0.0):
    g = cairo.LinearGradient(0, 0, 0, GROUND); g.add_color_stop_rgb(0, *SKY0); g.add_color_stop_rgb(1, *SKY1)
    c.set_source(g); c.rectangle(0, 0, W, GROUND); c.fill()
    # distant buildings
    for x, w, h in [(-20, 170, 520), (140, 120, 430), (250, 190, 600), (430, 140, 380), (560, 220, 540), (770, 150, 460), (910, 200, 590)]:
        c.set_source_rgb(0.105, 0.135, 0.19); c.rectangle(x, GROUND - h, w, h); c.fill()
        for wy in range(int(GROUND - h + 40), GROUND - 80, 70):
            for wx in range(x + 22, x + w - 30, 46):
                lit = ((wx * 7 + wy * 3) % 11) < 2
                c.set_source_rgba(*(LAMP if lit else (0.16, 0.2, 0.27)), .55 if lit else 1); c.rectangle(wx, wy, 20, 30); c.fill()
    # street lamp + glow
    lx = 150
    gl = cairo.RadialGradient(lx, 900, 10, lx, 1150, 520); gl.add_color_stop_rgba(0, *LAMP, .22); gl.add_color_stop_rgba(1, *LAMP, 0)
    c.set_source(gl); c.rectangle(0, 700, 700, GROUND - 700); c.fill()
    c.set_source_rgb(0.05, 0.06, 0.08); c.rectangle(lx - 6, 900, 12, GROUND - 900); c.fill()
    c.move_to(lx, 905); c.curve_to(lx, 860, lx + 40, 850, lx + 60, 870); c.set_line_width(8); c.stroke()
    c.set_source_rgb(*LAMP); c.arc(lx + 62, 882, 14, 0, 2 * math.pi); c.fill()
    # ground
    c.set_source_rgb(0.06, 0.075, 0.10); c.rectangle(0, GROUND, W, H - GROUND); c.fill()
    c.set_source_rgb(0.10, 0.12, 0.16); c.rectangle(0, GROUND, W, 14); c.fill()
    for x in range(-40, W, 160): c.set_source_rgb(0.085, 0.10, 0.135); c.rectangle(x, GROUND + 14, 6, 120); c.fill()
    if dim > 0: c.set_source_rgba(0, 0, 0, dim); c.paint()

def plain(c, top=(0.09, 0.11, 0.16), bot=(0.12, 0.15, 0.21)):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    c.set_source(g); c.paint()
    c.set_source_rgba(1, 1, 1, .025)
    for x in range(0, W, 60):
        for y in range(0, H, 60): c.arc(x, y, 2, 0, 2 * math.pi); c.fill()

def brand(c, a=.55):
    text(c, 'THE GOOD GRADE', W / 2, 150, 28, CREAM, a, spacing=5)

# ---------------------------------------------------------------- characters
def key(c, x, y, s=1.0, col=GOLD, dark=GOLD_D, phase=None, hat=False, mood='calm', tilt=0.0, a=1.0, cuts=(0, 1, .3, .8, .5)):
    """Walking key, facing right. (x, y) = bow centre. phase=None standing; float = walk cycle."""
    c.save(); c.translate(x, y); c.rotate(tilt); c.scale(s, s)
    R = 40; L = 150; bx = R * .7
    # legs
    c.set_source_rgba(*INK, a); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
    sw = math.sin(phase * 2 * math.pi) * 14 if phase is not None else 0
    for k_, off in ((-1, -10), (1, 12)):
        c.move_to(off, R * .8); c.line_to(off + sw * k_, R * .8 + 30); c.stroke()
    # blade
    c.move_to(bx, -11)
    c.line_to(bx + L - 14, -11); c.line_to(bx + L, 0)
    tx = [bx + L - 30 - i * 24 for i in range(5)]
    c.line_to(bx + L - 12, 11)
    for i, t_ in enumerate(tx):
        d = 8 + 16 * cuts[i]
        c.line_to(t_ + 8, 11); c.line_to(t_, 11 + d); c.line_to(t_ - 8, 11)
    c.line_to(bx, 11); c.close_path(); fill_stroke(c, col, INK, 4, a)
    # bow (the face)
    c.arc(0, 0, R, 0, 2 * math.pi); fill_stroke(c, col, INK, 4, a)
    c.arc(0, 0, R * .72, 0, 2 * math.pi); c.set_source_rgba(*dark, .25 * a); c.fill()
    # eyes
    c.set_source_rgba(*INK, a)
    if mood == 'worried':
        for ex in (-6, 12):
            c.arc(ex, -4, 4.5, 0, 2 * math.pi); c.fill()
        c.set_line_width(3); c.move_to(-12, -16); c.line_to(-1, -13); c.stroke(); c.move_to(7, -13); c.line_to(18, -16); c.stroke()
        c.move_to(-2, 14); c.curve_to(2, 10, 8, 10, 12, 14); c.stroke()
    elif mood == 'happy':
        c.set_line_width(3.5)
        for ex in (-6, 12): c.arc(ex, -2, 5, math.pi * 1.1, math.pi * 1.9); c.stroke()
        c.arc(4, 8, 8, .2, math.pi - .2); c.stroke()
    elif mood == 'bored':
        c.set_line_width(3.5)
        for ex in (-6, 12): c.move_to(ex - 5, -3); c.line_to(ex + 5, -3); c.stroke()
        c.move_to(-1, 13); c.line_to(10, 13); c.stroke()
    else:
        for ex in (-6, 12): c.arc(ex, -4, 4.5, 0, 2 * math.pi); c.fill()
    if hat:   # the stranger's little fedora
        c.move_to(-34, -30); c.line_to(34, -42); c.set_line_width(7); c.set_source_rgba(*INK, a); c.stroke()
        c.move_to(-20, -32); c.curve_to(-20, -72, 22, -78, 24, -40); c.close_path(); fill_stroke(c, (0.20, 0.21, 0.26), INK, 3, a)
        c.move_to(-19, -40); c.line_to(22, -48); c.set_line_width(6); c.set_source_rgba(*RED, a * .85); c.stroke()
    c.restore()

KS = 1.5
def key_y(s=KS):  # bow centre y so the feet touch the ground
    return GROUND - (40 * .8 + 30 + 3) * s

PX0, PX1, PY0 = 610, 990, 1030    # padlock body
SLOT_Y = key_y()
def padlock(c, open_=0.0, mood='calm', shake=0.0, red=0.0, glow=0.0):
    c.save(); c.translate(math.sin(shake * 40) * 8 * shake, 0)
    cx = (PX0 + PX1) / 2
    # glow when it opens
    if glow > 0:
        g = cairo.RadialGradient(cx, PY0 + 150, 20, cx, PY0 + 150, 420); g.add_color_stop_rgba(0, *LAMP, .45 * glow); g.add_color_stop_rgba(1, *LAMP, 0)
        c.set_source(g); c.rectangle(200, 500, 880, 1000); c.fill()
    # shackle
    lift = 70 * open_
    c.set_line_width(46); c.set_source_rgb(*STEEL)
    c.move_to(cx + 105, PY0 + 30); c.line_to(cx + 105, PY0 - 120 - lift + (0 if open_ > .05 else 0))
    c.arc_negative(cx, PY0 - 120 - lift, 105, 0, math.pi); c.line_to(cx - 105, PY0 + 30 - lift); c.stroke()
    c.set_line_width(4); c.set_source_rgb(*INK)
    for r_ in (128, 82):
        c.arc_negative(cx, PY0 - 120 - lift, r_, 0, math.pi); c.stroke()
    c.move_to(cx + 128, PY0 - 120 - lift); c.line_to(cx + 128, PY0 + 10); c.stroke()
    c.move_to(cx + 82, PY0 - 120 - lift); c.line_to(cx + 82, PY0 + 10); c.stroke()
    c.move_to(cx - 128, PY0 - 120 - lift); c.line_to(cx - 128, PY0 + 10 - lift); c.stroke()
    c.move_to(cx - 82, PY0 - 120 - lift); c.line_to(cx - 82, PY0 + 10 - lift); c.stroke()
    # body
    rrect(c, PX0, PY0, PX1 - PX0, GROUND - PY0, 46)
    body = tuple(lerp(TEAL[i], RED[i], red * .55) for i in range(3))
    fill_stroke(c, body, INK, 5)
    rrect(c, PX0 + 26, PY0 + 26, PX1 - PX0 - 52, GROUND - PY0 - 52, 30); c.set_source_rgba(*TEAL_L, .25); c.fill()
    # rivets
    c.set_source_rgba(*TEAL_D, 1)
    for rx, ry in ((PX0 + 40, PY0 + 40), (PX1 - 40, PY0 + 40), (PX0 + 40, GROUND - 40), (PX1 - 40, GROUND - 40)):
        c.arc(rx, ry, 8, 0, 2 * math.pi); c.fill()
    # slot plate on the left side
    rrect(c, PX0 - 18, SLOT_Y - 30, 46, 60, 10); fill_stroke(c, GOLD_D, INK, 4)
    c.set_source_rgb(*INK); c.rectangle(PX0 - 18, SLOT_Y - 7, 30, 14); c.fill()
    # face
    fx, fy = cx + 10, PY0 + 140
    c.set_source_rgb(*INK); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if mood == 'happy':
        for ex in (-55, 55): c.arc(fx + ex, fy, 18, math.pi * 1.1, math.pi * 1.9); c.stroke()
        c.arc(fx, fy + 55, 32, .25, math.pi - .25); c.stroke()
    elif mood == 'strain':
        for ex in (-55, 55): c.move_to(fx + ex - 20, fy - 10); c.line_to(fx + ex + 10 * (1 if ex < 0 else -1), fy); c.line_to(fx + ex - 20 + 40 * (ex > 0), fy + 10 if False else fy + 8); c.stroke()
        c.move_to(fx - 40, fy + 70);
        for i in range(5): c.line_to(fx - 40 + (i + 1) * 16, fy + 70 + (-10 if i % 2 == 0 else 0))
        c.stroke()
    elif mood == 'bored':
        for ex in (-55, 55): c.move_to(fx + ex - 18, fy + 4); c.line_to(fx + ex + 18, fy + 4); c.stroke()
        c.move_to(fx - 30, fy + 70); c.line_to(fx + 30, fy + 70); c.stroke()
    else:
        for ex in (-55, 55): c.arc(fx + ex, fy, 11, 0, 2 * math.pi); c.fill()
        c.arc(fx, fy + 48, 26, .4, math.pi - .4); c.stroke()
    c.restore()

def sparkle(c, x, y, r, a):
    c.save(); c.translate(x, y); c.set_source_rgba(*LAMP, a)
    c.move_to(0, -r)
    for i in range(8):
        ang = -math.pi / 2 + (i + 1) * math.pi / 4; rr = r if i % 2 == 1 else r * .35
        c.line_to(math.cos(ang) * rr, math.sin(ang) * rr)
    c.close_path(); c.fill(); c.restore()

def bubble(c, x, y, a, txt='...'):
    rrect(c, x - 52, y - 34, 104, 60, 28); fill_stroke(c, CREAM, INK, 3, a)
    c.arc(x - 30, y + 40, 8, 0, 2 * math.pi); c.set_source_rgba(*CREAM, a); c.fill()
    text(c, txt, x, y + 10, 40, INK, a)

# ---------------------------------------------------------------- lock cutaway (hook + callback)
PINS = [330, 440, 550, 660, 770]
SHEAR = 980
CUT_OK = [10, 40, 22, 46, 16]
CUT_BAD = [10, 40, 38, 46, 0]   # the look-alike: two cuts a little off

def blade_top(rel, cuts):
    xs, ys = [0, 40], [1090, 1000]
    for i, p in enumerate([880 - x for x in PINS][::-1]):
        d = cuts[::-1][i]
        xs += [p - 34, p - 18, p + 18, p + 34]; ys += [1000, 1000 + d, 1000 + d, 1000]
    xs += [660]; ys += [1000]
    return float(np.interp(rel, xs, ys))

def cutaway(c, tip, cuts, turn=0.0, red=0.0, face='worried', dim=0.0):
    # housing
    rrect(c, 200, 800, 720, 420, 30); fill_stroke(c, (0.72, 0.62, 0.38), INK, 5)
    rrect(c, 216, 816, 688, 388, 22); c.set_source_rgba(0, 0, 0, .12); c.fill()
    # plug (wiggles when the key tries to turn)
    wob = math.sin(turn * 55) * 6 * (turn > 0) * (1 - turn * .3)
    c.save(); c.translate(0, wob)
    c.rectangle(216, SHEAR, 688, 200); fill_stroke(c, (0.80, 0.70, 0.45), INK, 4)
    c.restore()
    # shear line
    c.set_dash([14, 10]); c.set_source_rgba(*CREAM, .7); c.set_line_width(3); c.move_to(216, SHEAR); c.line_to(904, SHEAR); c.stroke(); c.set_dash([])
    text(c, 'shear line', 912, SHEAR - 14, 26, CREAM, .75, align='right')
    # pins
    for i, px in enumerate(PINS):
        rel = tip - px
        bottom = blade_top(rel, cuts) if 0 <= rel <= 660 else 1040
        kp = 20 + CUT_OK[i]                           # key-pin length (matches the right key)
        split = bottom - kp
        bad = abs(split - SHEAR) > 3 and tip >= 870
        c.set_source_rgba(0, 0, 0, .25); c.rectangle(px - 24, 820, 48, 230); c.fill()
        # spring
        c.set_source_rgb(*STEEL); c.set_line_width(4); c.move_to(px, 826)
        top_d = split - 70
        n = 7
        for k in range(1, n + 1): c.line_to(px + (14 if k % 2 else -14), 826 + (top_d - 826) * k / n)
        c.stroke()
        # driver pin
        rrect(c, px - 20, top_d, 40, 70, 8); fill_stroke(c, STEEL, INK, 3)
        # key pin
        rrect(c, px - 20, split, 40, kp, 8)
        fill_stroke(c, RED if (bad and red > 0) else GOLD, INK, 3)
        if bad and red > 0:
            c.set_source_rgba(*RED, red); c.set_line_width(5); c.arc(px, split, 34, 0, 2 * math.pi); c.stroke()
    # key blade (with teeth on top) and bow
    c.save(); c.rectangle(0, 0, 904, H); c.clip()
    c.move_to(tip, 1090)
    for r_ in np.linspace(0, 660, 120): c.line_to(tip - r_, blade_top(r_, cuts))
    c.line_to(tip - 660, 1140); c.line_to(tip - 20, 1140); c.close_path()
    fill_stroke(c, GRAYK if cuts is CUT_BAD else GOLD, INK, 4)
    c.restore()
    bx = tip - 660 - 70
    c.move_to(tip - 660, 1040); c.line_to(bx + 50, 1040); c.line_to(bx + 50, 1140); c.line_to(tip - 660, 1140)
    c.arc(bx, 1090, 78, 0, 2 * math.pi); fill_stroke(c, GRAYK if cuts is CUT_BAD else GOLD, INK, 5)
    c.save(); c.translate(bx, 1090); c.scale(1.7, 1.7)
    c.set_source_rgb(*INK)
    for ex in (-8, 14): c.arc(ex, -6, 5, 0, 2 * math.pi); c.fill()
    c.set_line_width(3)
    if face == 'worried':
        c.move_to(-15, -19); c.line_to(-3, -15); c.stroke(); c.move_to(9, -15); c.line_to(21, -19); c.stroke()
        c.move_to(-4, 16); c.curve_to(0, 11, 8, 11, 12, 16); c.stroke()
    if cuts is CUT_BAD:
        c.move_to(-40, -34); c.line_to(40, -48); c.set_line_width(7); c.stroke()
        c.move_to(-22, -37); c.curve_to(-22, -80, 24, -86, 26, -45); c.close_path(); fill_stroke(c, (0.20, 0.21, 0.26), INK, 3)
        c.move_to(-21, -45); c.line_to(24, -53); c.set_line_width(6); c.set_source_rgb(*RED); c.stroke()
    c.restore()
    if dim: c.set_source_rgba(0, 0, 0, dim); c.paint()

# ---------------------------------------------------------------- enzyme diagram
EX, EY = 540, 1130
def enzyme(c, label='enzyme', a=1.0, glow=0.0, red=0.0):
    c.save()
    if glow:
        g = cairo.RadialGradient(EX, EY - 220, 10, EX, EY - 220, 300); g.add_color_stop_rgba(0, *LAMP, .5 * glow); g.add_color_stop_rgba(1, *LAMP, 0)
        c.set_source(g); c.paint()
    c.move_to(EX - 70, EY - 270)                 # notch (active site) left top
    c.line_to(EX - 40, EY - 160); c.line_to(EX + 40, EY - 160); c.line_to(EX + 70, EY - 270)
    c.curve_to(EX + 260, EY - 300, EX + 360, EY - 120, EX + 330, EY + 30)
    c.curve_to(EX + 300, EY + 230, EX + 120, EY + 290, EX - 40, EY + 260)
    c.curve_to(EX - 250, EY + 240, EX - 360, EY + 90, EX - 330, EY - 80)
    c.curve_to(EX - 300, EY - 240, EX - 180, EY - 285, EX - 70, EY - 270)
    c.close_path()
    body = tuple(lerp(TEAL[i], RED[i], red * .5) for i in range(3))
    fill_stroke(c, body, INK, 5, a)
    c.set_source_rgba(*TEAL_L, .18 * a); c.arc(EX - 90, EY + 20, 160, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*INK, a)
    for ex in (-70, 70): c.arc(EX + ex, EY + 40, 12, 0, 2 * math.pi); c.fill()
    c.set_line_width(6); c.arc(EX, EY + 85, 30, .4, math.pi - .4); c.stroke()
    text(c, label, EX, EY + 380, 46, CREAM, a)
    c.restore()

def wedge(c, x, y, col, a=1.0, hat=False, half=None):
    """Substrate / inhibitor shape that fits the notch. (x, y) = bottom centre of the fitting part."""
    c.save(); c.translate(x, y)
    if half is not None:   # product halves
        sgn = -1 if half == 'L' else 1
        c.rotate(sgn * .5 * a if False else sgn * .35)
        c.move_to(0, 0); c.line_to(sgn * 40, 0); c.line_to(sgn * 70, -110); c.line_to(sgn * 110, -150); c.line_to(0, -150); c.close_path()
        fill_stroke(c, col, INK, 4, a)
        c.set_source_rgba(*INK, a); c.arc(sgn * 30, -95, 7, 0, 2 * math.pi); c.fill(); c.restore(); return
    c.move_to(-40, 0); c.line_to(40, 0); c.line_to(70, -110); c.line_to(110, -150); c.line_to(-110, -150); c.line_to(-70, -110); c.close_path()
    fill_stroke(c, col, INK, 4, a)
    c.set_source_rgba(*INK, a)
    for ex in (-26, 26): c.arc(ex, -95, 7, 0, 2 * math.pi); c.fill()
    if hat:
        c.move_to(-60, -150); c.line_to(60, -158); c.set_line_width(8); c.stroke()
        c.move_to(-36, -152); c.curve_to(-36, -205, 38, -210, 40, -157); c.close_path(); fill_stroke(c, (0.20, 0.21, 0.26), INK, 3, a)
        c.move_to(-35, -163); c.line_to(39, -168); c.set_line_width(7); c.set_source_rgba(*RED, a); c.stroke()
    c.restore()

def label_line(c, x0, y0, x1, y1, s, a, align='left', col=CREAM):
    c.set_source_rgba(*col, a * .8); c.set_line_width(3); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()
    c.arc(x0, y0, 6, 0, 2 * math.pi); c.fill()
    text(c, s, x1 + (12 if align == 'left' else -12), y1 + 12, 38, col, a, align=align)

def pill_capsule(c, x, y, a=1.0, ang=0.0):
    c.save(); c.translate(x, y); c.rotate(ang)
    rrect(c, -90, -36, 180, 72, 36); c.clip()
    c.set_source_rgba(*CREAM, a); c.rectangle(-90, -36, 90, 72); c.fill()
    c.set_source_rgba(0.85, 0.45, 0.35, a); c.rectangle(0, -36, 90, 72); c.fill()
    c.reset_clip(); rrect(c, -90, -36, 180, 72, 36); c.set_source_rgba(*INK, a); c.set_line_width(4); c.stroke()
    c.restore()

# ---------------------------------------------------------------- captions
def build_groups(words, maxn=4):
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxn or re.search(r'[.,?!]$', w[0]) or (w[0].endswith('…')):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups

def captions(c, groups, t, y=470):
    for g in groups:
        if g[0][1] - .05 <= t < g[-1][2] + .15:
            ws = [re.sub(r'^[^\w]+|[^\w\']+$', '', w[0]) for w in g]
            ws = [w for w in ws]
            size = 62; sp = 18
            widths = [text_w(c, w, size) for w in ws]; tot = sum(widths) + sp * (len(ws) - 1)
            x = W / 2 - tot / 2
            for (w, ws_, we), s, wd in zip(g, ws, widths):
                on = ws_ - .03 <= t
                cur = ws_ - .03 <= t < we + .05
                col = GOLD if cur else CREAM
                c.save()
                c.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
                c.move_to(x, y); c.text_path(s)
                c.set_source_rgba(0, 0, 0, .55 if on else .2); c.set_line_width(10); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
                c.set_source_rgba(*col, 1 if on else .35); c.fill(); c.restore()
                x += wd + sp
            return

# ---------------------------------------------------------------- scenes  (u = time in beat, D = beat length, V = voice start)
QX = -220      # queue entry x
INS = PX0 - (40 * .7 + 150) * KS + 40    # bow x when the blade is fully in the slot

def walk_x(u, t0, t1, x0, x1):
    return lerp(x0, x1, ease(seg(u, t0, t1)) * .15 + seg(u, t0, t1) * .85)

def sc_hook(c, u, D, V):
    plain(c); brand(c)
    tip = lerp(760, 880, ease(seg(u, 0, .8)))
    turn = seg(u, 1.3, 2.6)
    cutaway(c, tip, CUT_BAD, turn=turn if turn < 1 else 0, red=seg(u, 1.4, 1.8))
    if u > 1.4:
        a = seg(u, 1.4, 1.7)
        text(c, "won't turn", W / 2, 1330, 54, RED, a)

def sc_normal(c, u, D, V):
    night(c); brand(c)
    # three keys go through, one after another
    cyc = (D - .2) / 3
    for k in range(3):
        t0 = .05 + k * cyc
        lu = u - t0
        if lu < 0 or lu > cyc + .4: continue
        x = walk_x(lu, 0, cyc * .45, QX + 60, INS) if lu < cyc * .45 else INS
        ins = seg(lu, cyc * .45, cyc * .6)
        x += ins * 90
        gone = seg(lu, cyc * .62, cyc * .75)
        if gone < 1:
            key(c, x, key_y(), KS, phase=(lu * 2.2) if lu < cyc * .45 else None, mood='happy' if lu > cyc * .55 else 'calm', a=1 - gone)
    # padlock state
    op = 0; glow = 0; mood = 'calm'
    for k in range(3):
        lu = u - .05 - k * cyc
        o = seg(lu, cyc * .58, cyc * .66) - seg(lu, cyc * .85, cyc * .95)
        op = max(op, o); glow = max(glow, o)
        if o > .2: mood = 'happy'
    padlock(c, open_=op, mood=mood, glow=glow)
    for k in range(3):
        lu = u - .05 - k * cyc - cyc * .66
        if 0 < lu < 1.6:
            sparkle(c, 860 + lu * 120, PY0 - 260 - lu * 260, 40, 1 - lu / 1.6)

def sc_stranger(c, u, D, V):
    night(c); brand(c)
    arrive = D * .45
    x = walk_x(u, 0, arrive, QX + 40, INS) if u < arrive else INS
    x += seg(u, arrive, arrive + .4) * 90
    trying = seg(u, arrive + .5, D)
    shake = (math.sin(u * 9) * .5 + .5) * trying
    key(c, x + math.sin(u * 50) * 4 * trying, key_y(), KS, col=GRAYK, dark=GRAY_D, hat=True, cuts=(0, 1, .9, .8, 0),
        phase=(u * 2.2) if u < arrive else None, mood='worried' if trying > 0 else 'calm')
    padlock(c, mood='strain' if trying > 0 else 'calm', shake=shake * .6, red=trying)

def sc_jam(c, u, D, V):
    night(c, dim=.12 * seg(u, 0, 1)); brand(c)
    for i, qx in enumerate([40, -260]):
        arr = .5 + i * .5
        x = walk_x(u, 0, arr + 1.2, QX - 150 - i * 300, qx) if u < arr + 1.2 else qx
        bob = math.sin(u * 3 + i) * 4
        key(c, x, key_y() + bob, KS, phase=u * 2.2 if u < arr + 1.2 else None, mood='bored' if u > arr + 1.2 else 'calm')
        if u > arr + 1.6: bubble(c, x + 60, key_y() - 150, seg(u, arr + 1.6, arr + 1.9))
    key(c, INS + 90 + math.sin(u * 40) * 2, key_y(), KS, col=GRAYK, dark=GRAY_D, hat=True, cuts=(0, 1, .9, .8, 0), mood='worried')
    padlock(c, mood='bored', red=.5)
    # clock ticking up top
    a = seg(u, .3, .8); cx, cy = 800, 720
    c.arc(cx, cy, 60, 0, 2 * math.pi); fill_stroke(c, CREAM, INK, 4, a)
    c.set_source_rgba(*INK, a); c.set_line_width(5)
    c.move_to(cx, cy); c.line_to(cx + math.sin(u * 2) * 44, cy - math.cos(u * 2) * 44); c.stroke()
    c.move_to(cx, cy); c.line_to(cx + math.sin(u * .2) * 28, cy - math.cos(u * .2) * 28); c.stroke()

def sc_crowd(c, u, D, V):
    night(c, dim=.12 * (1 - seg(u, D * .6, D * .75))); brand(c)
    rush = seg(u, .6, D * .5)
    pop = seg(u, D * .45, D * .62)
    # stranger gets bumped out
    if pop < 1:
        sx = lerp(INS + 90, INS - 300, ease(pop)); sy = key_y() - math.sin(pop * math.pi) * 380
        key(c, sx, sy, KS, col=GRAYK, dark=GRAY_D, hat=True, cuts=(0, 1, .9, .8, 0), mood='worried', tilt=-pop * 2.5, a=1 - seg(pop, .7, 1))
    # crowd of real keys
    for i in range(7):
        x0 = -250 - i * 170; x1 = INS - 40 - i * 150
        x = lerp(x0, x1, rush)
        bob = abs(math.sin(u * 7 + i)) * 10
        if i == 0:
            x = lerp(x0, INS, seg(u, .6, D * .55))
            x += seg(u, D * .6, D * .68) * 90
            key(c, x, key_y() - bob * (u < D * .55), KS, phase=u * 3 if u < D * .55 else None, mood='happy' if u > D * .6 else 'calm',
                a=1 - seg(u, D * .78, D * .86))
        else:
            key(c, x, key_y(1.35) - bob, 1.35, phase=u * 3 + i * .3, mood='calm')
    op = seg(u, D * .66, D * .72)
    padlock(c, open_=op, mood='happy' if op > .3 else 'bored', glow=op, red=.5 * (1 - op))
    if op > .5: sparkle(c, 860 + (u - D * .7) * 140, PY0 - 260 - (u - D * .7) * 260, 40, 1 - seg(u, D * .7, D))

def sc_title(c, u, D, V):
    night(c, dim=.62); brand(c, .3)
    padlock(c, mood='calm'); c.set_source_rgba(0, 0, 0, .62); c.paint()
    a = seg(u, .1, .6)
    text(c, 'COMPETITIVE', W / 2, 900, 96, CREAM, a, spacing=6)
    text(c, 'INHIBITION', W / 2, 1015, 96, GOLD, seg(u, .35, .85), spacing=6)
    c.set_source_rgba(*CREAM, .5 * a); c.rectangle(W / 2 - 70, 1070, 140 * seg(u, .5, 1.1), 5); c.fill()

def sc_science(c, u, D, V):
    plain(c); brand(c)
    fade = seg(u, 0, .4)
    enzyme(c, 'enzyme', fade)
    # active-site label
    if V + D * .05 < u < D * .5:
        label_line(c, EX + 60, EY - 220, EX + 300, EY - 420, 'active site', seg(u, V + D * .05, V + D * .12) * (1 - seg(u, D * .45, D * .5)))
    # substrate fits, then splits into products
    sub_in = seg(u, D * .14, D * .3)
    split = seg(u, D * .34, D * .46)
    if split <= 0:
        sx = lerp(EX - 360, EX, ease(sub_in)); sy = lerp(EY - 520, EY - 160, ease(sub_in))
        wedge(c, sx, sy, GOLD, fade)
        if sub_in > .1: label_line(c, sx - 110, sy - 100, sx - 230, sy - 240, 'substrate', seg(u, D * .16, D * .22), 'right', GOLD)
    elif split < 1:
        for h, sg in (('L', -1), ('R', 1)):
            wedge(c, EX + sg * 260 * ease(split), EY - 160 - 300 * ease(split), GOLD, 1 - seg(split, .6, 1), half=h)
    if u > D * .34 and u < D * .5:
        g = seg(u, D * .34, D * .38) - seg(u, D * .42, D * .5)
        gr = cairo.RadialGradient(EX, EY - 220, 5, EX, EY - 220, 200); gr.add_color_stop_rgba(0, *LAMP, .55 * g); gr.add_color_stop_rgba(1, *LAMP, 0)
        c.set_source(gr); c.arc(EX, EY - 220, 200, 0, 2 * math.pi); c.fill()
    # inhibitor takes the spot
    inh = seg(u, D * .5, D * .66)
    if inh > 0:
        ix = lerp(EX + 380, EX, ease(inh)); iy = lerp(EY - 540, EY - 160, ease(inh))
        wedge(c, ix, iy, GRAYK, 1, hat=True)
        if inh >= 1: label_line(c, EX + 110, EY - 260, EX + 280, EY - 470, 'inhibitor', seg(u, D * .66, D * .72), 'left', GRAYK)
    # substrate tries again and bounces off
    b = seg(u, D * .72, D * .95)
    if b > 0:
        bx = lerp(EX - 380, EX - 160, math.sin(b * math.pi)); by = lerp(EY - 560, EY - 330, math.sin(b * math.pi))
        wedge(c, bx, by, GOLD, 1)
        if .45 < b < .7: text(c, 'nope', bx - 10, by - 190, 40, RED, 1)
    if inh >= 1:
        c.new_path(); c.set_source_rgba(*RED, .5 * seg(u, D * .72, D * .8)); c.set_line_width(6)
        c.arc(EX, EY - 230, 150, 0, 2 * math.pi); c.stroke()

def sc_statin(c, u, D, V):
    plain(c); brand(c)
    enzyme(c, '', 1)
    a = seg(u, .1, .5)
    text(c, 'HMG-CoA reductase', EX, EY + 380, 46, CREAM, a)
    text(c, 'the enzyme your liver uses to make cholesterol', EX, EY + 440, 30, CREAM, a * .7, weight='normal')
    p = seg(u, .3, D * .55)
    pill_capsule(c, lerp(EX + 420, EX, ease(p)), lerp(EY - 620, EY - 230, ease(p)), 1, ang=lerp(-.9, 0, ease(p)))
    if p > .3: label_line(c, EX + 90, EY - 260, EX + 300, EY - 430, 'statin', seg(p, .3, .6), 'left', CREAM)
    if u > D * .5:
        c.new_path(); c.set_source_rgba(*RED, seg(u, D * .5, D * .6)); c.set_line_width(6); c.arc(EX, EY - 230, 150, 0, 2 * math.pi); c.stroke()
    if u > D * .6:
        text(c, 'less cholesterol made', EX, 690, 46, GOLD, seg(u, D * .6, D * .75))

def sc_exam(c, u, D, V):
    plain(c); brand(c)
    gx0, gx1, gy0, gy1 = 190, 930, 760, 1340
    a = seg(u, 0, .3)
    c.set_source_rgba(*CREAM, a); c.set_line_width(5)
    c.move_to(gx0, gy0 - 20); c.line_to(gx0, gy1); c.line_to(gx1 + 20, gy1); c.stroke()
    text(c, '[substrate]', (gx0 + gx1) / 2, gy1 + 70, 36, CREAM, a * .8, weight='normal')
    c.save(); c.translate(gx0 - 50, (gy0 + gy1) / 2); c.rotate(-math.pi / 2); text(c, 'reaction rate', 0, 0, 36, CREAM, a * .8, weight='normal'); c.restore()
    vy = gy0 + 50
    c.set_dash([12, 10]); c.set_source_rgba(*CREAM, .6 * a); c.set_line_width(3); c.move_to(gx0, vy); c.line_to(gx1, vy); c.stroke(); c.set_dash([])
    text(c, 'Vmax', gx1, vy - 18, 38, CREAM, a, align='right')
    Smax = 40
    def curve(Km, prog, col):
        c.set_source_rgb(*col); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND)
        n = max(2, int(200 * prog))
        for i in range(n):
            S = Smax * i / 199; v = S / (Km + S)
            x = gx0 + (gx1 - gx0) * S / Smax; y = gy1 - (gy1 - vy) * v
            (c.move_to if i == 0 else c.line_to)(x, y)
        c.stroke()
    p1 = seg(u, .3, D * .35); p2 = seg(u, D * .4, D * .7)
    curve(2, p1, GOLD);
    if p2 > 0: curve(6, p2, GRAYK)
    for yy, lab, col, aa in ((gy1 - 130, 'normal', GOLD, seg(u, D * .2, D * .3)), (gy1 - 70, 'with inhibitor', GRAYK, seg(u, D * .55, D * .65))):
        c.set_source_rgba(*col, aa); c.set_line_width(8); c.move_to(gx1 - 330, yy - 12); c.line_to(gx1 - 280, yy - 12); c.stroke()
        text(c, lab, gx1 - 262, yy, 34, col, aa, align='left')
    # Km markers
    km = seg(u, D * .7, D * .85)
    if km > 0:
        half = gy1 - (gy1 - vy) * .5
        for Km, col in ((2, GOLD), (6, GRAYK)):
            x = gx0 + (gx1 - gx0) * Km / Smax
            c.set_dash([8, 8]); c.set_source_rgba(*col, km); c.set_line_width(3); c.move_to(gx0, half); c.line_to(x, half); c.line_to(x, gy1); c.stroke(); c.set_dash([])
        text(c, 'Km', gx0 + (gx1 - gx0) * 2 / Smax, gy1 + 42, 32, GOLD, km)
        x6 = gx0 + (gx1 - gx0) * 6 / Smax
        text(c, 'Km', x6 + 10, gy1 + 42, 32, GRAYK, km)
    # rule card
    r = seg(u, D * .55, D * .7)
    if r > 0:
        rrect(c, 120, 1500, 840, 170, 30); fill_stroke(c, (0.16, 0.20, 0.27), GOLD, 4, r)
        text(c, 'Vmax: same', W / 2, 1572, 50, CREAM, r)
        text(c, 'Km: goes up', W / 2, 1636, 50, GOLD, seg(u, D * .7, D * .8))

def sc_callback(c, u, D, V):
    plain(c); brand(c)
    cutaway(c, 880, CUT_BAD, turn=seg(u, .2, 1.4) if u < 1.4 else 0, red=1, dim=.25)
    text(c, 'fits  ≠  works', W / 2, 1360, 64, GOLD, seg(u, D * .45, D * .7))

def sc_cta(c, u, D, V):
    c.set_source_rgb(0.08, 0.12, 0.19); c.paint()
    a = seg(u, 0, .4)
    # bookmark icon
    c.move_to(470, 560); c.line_to(610, 560); c.line_to(610, 760); c.line_to(540, 710); c.line_to(470, 760); c.close_path()
    fill_stroke(c, GOLD, INK, 5, a)
    text(c, 'Save this', W / 2, 920, 110, CREAM, a)
    text(c, 'for your next bio exam', W / 2, 1000, 50, CREAM, seg(u, .2, .6) * .85, weight='normal')
    key(c, 380, 1200, 1.3, mood='happy', a=seg(u, .3, .7))
    text(c, 'THE GOOD GRADE', W / 2, 1450, 40, GOLD, seg(u, .4, .8), spacing=6)
    text(c, 'goodgradetutoring.com', W / 2, 1515, 38, CREAM, seg(u, .4, .8) * .7, weight='normal')

SCENES = {'hook': sc_hook, 'normal': sc_normal, 'stranger': sc_stranger, 'jam': sc_jam, 'crowd': sc_crowd, 'title': sc_title,
          'science': sc_science, 'statin': sc_statin, 'exam': sc_exam, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .3, 'title': .5, 'exam': .6, 'callback': .8, 'cta': 1.4, 'crowd': .4}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}

def timeline():
    vj = json.load(open('voice.json'))
    t = 0; out = []
    for b in vj:
        lead = LEAD.get(b['id'], .12)
        D = lead + b['dur'] + .4 + EXTRA.get(b['id'], 0)
        D = round(D * FPS) / FPS
        out.append(dict(b, t0=t, D=D, lead=lead)); t += D
    return out

def frame(b, u):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    SCENES[b['id']](c, u, b['D'], b['lead'])
    if b['id'] not in NOCAP:
        words = [(w, ws + b['lead'], we + b['lead']) for w, ws, we in b['words']]
        captions(c, build_groups(words), u)
    # quick fade-in from black for scene changes
    if b['id'] in ('title', 'science', 'cta') and u < .25:
        c.set_source_rgba(0, 0, 0, 1 - u / .25); c.paint()
    return surf

def render_beat(b, path):
    tmp = path[:-4] + '_tmp.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    n = int(round(b['D'] * FPS))
    for i in range(n): ff.stdin.write(bytes(frame(b, i / FPS).get_data()))
    ff.stdin.close()
    if ff.wait() == 0: os.replace(tmp, path)

if __name__ == '__main__':
    tl = timeline()
    if sys.argv[1] == 'stills':
        from PIL import Image
        picks = [(b, f) for b in tl for f in (.25, .7)]
        ims = []
        for b, f in picks:
            s = frame(b, b['D'] * f); s.write_to_png('/tmp/s.png'); ims.append(Image.open('/tmp/s.png').convert('RGB').resize((270, 480)))
        cols = 6; rows = math.ceil(len(ims) / cols)
        sheet = Image.new('RGB', (270 * cols, 480 * rows))
        for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sheet.save('stills.jpg', quality=88)
        print([(b['id'], round(b['t0'], 1), round(b['D'], 1)) for b in tl])
    elif sys.argv[1] == 'full':
        for b in tl:
            if b['id'] in sys.argv[2:] or len(sys.argv) == 2:
                frame(b, float(sys.argv[3]) if False else b['D'] * .6).write_to_png(f"full_{b['id']}.png")
    elif sys.argv[1] == 'render':
        ids = sys.argv[2:] or [b['id'] for b in tl]
        for b in tl:
            if b['id'] in ids: render_beat(b, f"seg_{b['id']}.mp4"); print('rendered', b['id'])
