"""Episode 019 — How buffers work (AP Chem Unit 8; format B, misconception-first; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
Usage: python3 anim.py stills | frames | render
"""
import json, math, os, sys, subprocess, re
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
BENCH = 1128                    # bench surface y (objects rest here)
CAP_Y = 1330                    # caption baseline (lower-middle third)

# ---------------------------------------------------------------- palette
BG0, BG1 = (0.045, 0.065, 0.115), (0.10, 0.135, 0.215)
CREAM = (0.97, 0.94, 0.88); INK = (0.06, 0.07, 0.10)
GOLD = (0.97, 0.73, 0.30); GOLD_D = (0.66, 0.44, 0.12)
TEAL = (0.30, 0.62, 0.57); TEAL_D = (0.14, 0.36, 0.33)
RED = (0.92, 0.36, 0.33)
H_C, H_D = (0.70, 0.86, 0.98), (0.30, 0.50, 0.72)        # hydrogen: icy blue
O_C, O_D = (0.97, 0.46, 0.40), (0.62, 0.18, 0.17)        # oxygen: coral
CARD = (0.13, 0.17, 0.26)

def clamp(t): return max(0., min(1., t))
def lerp(a, b, t): return a + (b - a) * t
def seg(u, a, b): return clamp((u - a) / (b - a)) if b > a else float(u >= a)
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def eout(t): t = clamp(t); return 1 - (1 - t) ** 3
def back(t, s=1.9):
    t = clamp(t); t -= 1; return t * t * ((s + 1) * t + s) + 1
def mix(a, b, t): return tuple(lerp(a[i], b[i], t) for i in range(3))
def tint(c_, k): return tuple(clamp(x * k) for x in c_)
def light(c_, k): return tuple(clamp(x + (1 - x) * k) for x in c_)

# ---------------------------------------------------------------- text
def font(c, size, w='black'):
    fam = {'black': 'Inter Black', 'xbold': 'Inter ExtraBold', 'bold': 'Inter', 'semi': 'Inter SemiBold', 'med': 'Inter Medium'}[w]
    c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if w == 'bold' else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)

def tw(c, s, size, w='black'):
    font(c, size, w); return c.text_extents(s).x_advance

def text(c, s, x, y, size, col=CREAM, a=1., w='black', align='center', outline=0, sc=1., spacing=0):
    if a <= 0: return
    if sc <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc); font(c, size, w)
    if spacing:
        adv = [c.text_extents(ch).x_advance + spacing for ch in s]; width = sum(adv) - spacing
    else:
        width = c.text_extents(s).x_advance
    x0 = {'center': -width / 2, 'left': 0, 'right': -width}[align]
    c.new_path()
    if spacing:
        xx = x0
        for ch, d in zip(s, adv): c.move_to(xx, 0); c.text_path(ch); xx += d
    else:
        c.move_to(x0, 0); c.text_path(s)
    if outline:
        c.set_source_rgba(0.02, 0.03, 0.06, .75 * a); c.set_line_width(outline); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*col, a); c.fill(); c.restore()
    return width

def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def soft_shadow(c, x, y, w, h, r, a=.45, spread=26, dy=14):
    for i in range(6, 0, -1):
        k = i / 6
        rrect(c, x - spread * k, y - spread * k + dy, w + 2 * spread * k, h + 2 * spread * k, r + spread * k)
        c.set_source_rgba(0, 0, 0, a * .16 * (1 - k * .8)); c.fill()

def card(c, x, y, w, h, a=1., col=CARD, edge=None, r=34):
    if a <= 0: return
    c.save(); c.push_group()
    soft_shadow(c, x, y, w, h, r)
    g = cairo.LinearGradient(0, y, 0, y + h); g.add_color_stop_rgb(0, *light(col, .07)); g.add_color_stop_rgb(1, *tint(col, .82))
    rrect(c, x, y, w, h, r); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*(edge or light(col, .18)), 1); c.set_line_width(3); c.stroke()
    rrect(c, x + 3, y + 3, w - 6, 22, 18); c.set_source_rgba(1, 1, 1, .05); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def pill(c, s, x, y, size, col, fg=INK, a=1., sc=1., w='black', pad=30):
    if a <= 0 or sc <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc)
    wd = tw(c, s, size, w) + 2 * pad; hh = size * 1.55
    c.push_group()
    soft_shadow(c, -wd / 2, -hh / 2, wd, hh, hh / 2, a=.5, spread=14, dy=8)
    g = cairo.LinearGradient(0, -hh / 2, 0, hh / 2); g.add_color_stop_rgb(0, *light(col, .15)); g.add_color_stop_rgb(1, *tint(col, .85))
    rrect(c, -wd / 2, -hh / 2, wd, hh, hh / 2); c.set_source(g); c.fill()
    text(c, s, 0, size * .36, size, fg, 1, w)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

# ---------------------------------------------------------------- background (gradient, parallax bokeh, bench, vignette, grain)
RNG = np.random.default_rng(11)
BOKEH = [(RNG.uniform(0, W), RNG.uniform(150, 1050), RNG.uniform(30, 120), RNG.choice(3), RNG.uniform(.3, 1)) for _ in range(26)]
BCOL = [TEAL, GOLD, H_C]
def bg_lab(c, T, glow=TEAL, **kw):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(.55, *BG1); g.add_color_stop_rgb(1, *BG0)
    c.set_source(g); c.paint()
    gl = cairo.RadialGradient(540, 700, 40, 540, 700, 760); gl.add_color_stop_rgba(0, *glow, .16); gl.add_color_stop_rgba(1, *glow, 0)
    c.set_source(gl); c.paint()
    # far layer: faint hex grid drifting slowly
    c.save(); c.translate(-(T * 6) % 104, 0); c.set_line_width(2); c.set_source_rgba(1, 1, 1, .035)
    for row in range(0, 13):
        for col in range(0, 13):
            cx = col * 104 + (52 if row % 2 else 0); cy = 120 + row * 90
            c.new_sub_path()
            for k in range(6):
                a = math.pi / 6 + k * math.pi / 3; c.line_to(cx + 52 * math.cos(a), cy + 52 * math.sin(a))
            c.close_path()
    c.stroke(); c.restore()
    # bokeh, three depths with parallax
    for x, y, r, ci, d in BOKEH:
        xx = (x + T * 14 * d) % (W + 240) - 120; yy = y + math.sin(T * .5 + x) * 10 * d
        rg = cairo.RadialGradient(xx, yy, 0, xx, yy, r * d)
        rg.add_color_stop_rgba(0, *BCOL[ci], .10 * d); rg.add_color_stop_rgba(.7, *BCOL[ci], .05 * d); rg.add_color_stop_rgba(1, *BCOL[ci], 0)
        c.set_source(rg); c.arc(xx, yy, r * d, 0, 2 * math.pi); c.fill()
    # bench
    g = cairo.LinearGradient(0, BENCH - 20, 0, H)
    g.add_color_stop_rgb(0, 0.20, 0.25, 0.34); g.add_color_stop_rgb(.05, 0.15, 0.19, 0.27); g.add_color_stop_rgb(.25, 0.07, 0.09, 0.14); g.add_color_stop_rgb(1, 0.03, 0.04, 0.06)
    c.rectangle(0, BENCH - 20, W, H); c.set_source(g); c.fill()
    c.rectangle(0, BENCH - 20, W, 4); c.set_source_rgba(1, 1, 1, .18); c.fill()
    r = cairo.LinearGradient(0, BENCH, 0, BENCH + 160); r.add_color_stop_rgba(0, *glow, .10); r.add_color_stop_rgba(1, *glow, 0)
    c.rectangle(0, BENCH, W, 160); c.set_source(r); c.fill()

def vignette(c):
    v = cairo.RadialGradient(540, 820, 380, 540, 900, 1350); v.add_color_stop_rgba(0, 0, 0, 0, 0); v.add_color_stop_rgba(1, 0, 0, 0, .62)
    c.set_source(v); c.paint()

_GRAIN = []
def grain(c, i):
    if not _GRAIN:
        rng = np.random.default_rng(5)
        for _ in range(4):
            n = rng.integers(0, 255, (H // 2, W // 2), dtype=np.uint8)
            arr = np.zeros((H // 2, W // 2, 4), np.uint8); a = 14
            v = (n.astype(np.uint16) * a // 255).astype(np.uint8)
            arr[..., 0] = v; arr[..., 1] = v; arr[..., 2] = v; arr[..., 3] = a
            s = cairo.ImageSurface.create_for_data(memoryview(arr.copy()), cairo.FORMAT_ARGB32, W // 2, H // 2)
            _GRAIN.append(s)
    c.save(); c.scale(2, 2); c.set_source_surface(_GRAIN[i % 4], 0, 0); c.get_source().set_filter(cairo.FILTER_FAST)
    c.paint_with_alpha(.4); c.restore()

def contact(c, x, y, w, a=.5):
    c.save(); c.translate(x, y); c.scale(1, .22)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, w / 2); g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.arc(0, 0, w / 2, 0, 2 * math.pi); c.fill(); c.restore()



# ================================================================ EPISODE 019 — How buffers work (format B, misconception-first). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
A_C, A_D = (0.36, 0.74, 0.68), (0.13, 0.38, 0.35)        # conjugate base A-: teal
HP_C, HP_D = (0.99, 0.78, 0.33), (0.66, 0.44, 0.10)      # H+: gold
OH_C, OH_D = (0.97, 0.50, 0.44), (0.62, 0.20, 0.18)      # OH-: coral
W_C, W_D = (0.70, 0.86, 0.98), (0.30, 0.50, 0.72)        # water: icy blue
LIQ_BUF = (0.30, 0.62, 0.66); LIQ_W = (0.45, 0.66, 0.92)
AP_LABEL = 'AP CHEM · UNIT 8'

def fit(c, s, size, maxw, w='black'):
    ww = tw(c, s, size, w); return size if ww <= maxw else size * maxw / ww

def arrow(c, x0, y0, x1, y1, col, wd, a=1., head=None):
    if a <= .01 or wd <= .3: return
    head = head or wd * 2.6
    ang = math.atan2(y1 - y0, x1 - x0); ux, uy = math.cos(ang), math.sin(ang); nx, ny = -uy, ux
    bx, by = x1 - ux * head * .9, y1 - uy * head * .9
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for colr, extra in ((tint(col, .45), 6), (col, 0)):
        c.set_source_rgba(*colr, a); c.set_line_width(wd + extra)
        c.move_to(x0, y0); c.line_to(bx, by); c.stroke()
        c.new_path(); c.move_to(x1, y1); c.line_to(bx + nx * head * .75, by + ny * head * .75); c.line_to(bx - nx * head * .75, by - ny * head * .75)
        c.close_path(); c.set_line_width(max(4, wd * .5) + extra); c.stroke_preserve(); c.fill()
    c.restore()

def check(c, x, y, s, col, a):
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for colr, wd in ((tint(col, .45), 16 * s), (col, 11 * s)):
        c.set_source_rgba(*colr, a); c.set_line_width(wd)
        c.move_to(x - 22 * s, y); c.line_to(x - 6 * s, y + 18 * s); c.line_to(x + 26 * s, y - 20 * s); c.stroke()
    c.restore()

def strike(c, x0, x1, y, k, a=1.):
    if k <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, .95 * a); c.set_line_width(12)
    c.move_to(x0, y); c.line_to(lerp(x0, x1, eout(k)), y - 6 * eout(k)); c.stroke(); c.restore()

# ---------------------------------------------------------------- science objects (no faces)
def ion(c, x, y, kind, a=1., sc=1., r=None):
    """H = H+ (gold), A = conjugate base A- (teal), HA = weak acid (A- with an H+ attached), OH = hydroxide, W = water"""
    if a <= .01 or sc <= .02: return
    c.save(); c.translate(x, y); c.scale(sc, sc)
    contact(c, 0, (r or 40) * 1.15, (r or 40) * 1.6, .25 * a)
    if kind == 'H':
        r = r or 24; sphere(c, 0, 0, r, HP_C, HP_D, a); text(c, 'H⁺', 0, r * .36, r * .95, INK, a, 'black')
    elif kind in ('A', 'HA'):
        r = r or 40; sphere(c, 0, 0, r, A_C, A_D, a)
        if kind == 'HA':
            hx, hy = r * .78, -r * .72
            c.set_source_rgba(*tint(HP_D, .9), a); c.set_line_width(5); c.move_to(r * .45, -r * .4); c.line_to(hx, hy); c.stroke()
            sphere(c, hx, hy, r * .46, HP_C, HP_D, a); text(c, 'H', hx, hy + r * .17, r * .5, INK, a, 'black')
            text(c, 'A', -2, r * .33, r * .85, INK, a, 'black')
        else:
            text(c, 'A⁻', 0, r * .33, r * .82, INK, a, 'black')
    elif kind == 'OH':
        r = r or 34; sphere(c, 0, 0, r, OH_C, OH_D, a); text(c, 'OH⁻', 0, r * .33, r * .7, INK, a, 'black')
    elif kind == 'W':
        r = r or 30; sphere(c, 0, 0, r, W_C, W_D, a); text(c, 'H₂O', 0, r * .3, r * .62, INK, a, 'black')
    c.restore()

def beaker(c, cx, cy, w, h, liq, a=1., fill=.72, tint_red=0.):
    """glass beaker (cx, cy = centre of the glass); returns the liquid box (x0, y0, x1, y1)"""
    if a <= .01: return (0, 0, 0, 0)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    c.save(); c.push_group()
    contact(c, cx, y1 + 10, w * 1.2, .45)
    ly = y1 - h * fill
    col = mix(liq, RED, tint_red)
    g = cairo.LinearGradient(0, ly, 0, y1); g.add_color_stop_rgba(0, *light(col, .15), .55); g.add_color_stop_rgba(1, *tint(col, .6), .75)
    rrect(c, x0 + 8, ly, w - 16, y1 - ly - 8, 26); c.set_source(g); c.fill()
    c.save(); c.translate(cx, ly); c.scale(w / 2 - 8, 14); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*light(col, .45), .55); c.fill()
    # glass
    c.new_path(); c.move_to(x0 - 14, y0); c.line_to(x0, y0 + 16); c.line_to(x0, y1 - 30); c.curve_to(x0, y1, x0, y1, x0 + 30, y1)
    c.line_to(x1 - 30, y1); c.curve_to(x1, y1, x1, y1, x1, y1 - 30); c.line_to(x1, y0 + 16); c.line_to(x1 + 14, y0)
    c.set_source_rgba(0.85, 0.92, 1.0, .85); c.set_line_width(7); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.rectangle(x0 + 16, y0 + 40, 14, h - 110); c.set_source_rgba(1, 1, 1, .16); c.fill()
    for k in range(4):                                     # measuring ticks
        yy = y1 - 60 - k * (h - 120) / 4
        c.move_to(x1 - 46, yy); c.line_to(x1 - 18, yy); c.set_source_rgba(1, 1, 1, .35); c.set_line_width(3); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    return (x0 + 40, ly + 40, x1 - 40, y1 - 40)

def ph_col(ph):
    if ph < 7: return mix(RED, (0.98, 0.85, 0.35), ph / 7)
    return mix((0.98, 0.85, 0.35), SKYBLUE, (ph - 7) / 7)

def gauge(c, x, y, r, ph, a=1., shake_x=0.):
    """pH meter dial: 0 (left, red) to 14 (right, blue); readout below"""
    if a <= .01: return
    c.save(); c.translate(x + shake_x, y); c.push_group()
    soft_shadow(c, -r - 24, -r - 24, 2 * r + 48, r + 150, 40, a=.45)
    rrect(c, -r - 24, -r - 24, 2 * r + 48, r + 150, 40)
    g = cairo.LinearGradient(0, -r, 0, 130); g.add_color_stop_rgb(0, *light(CARD, .08)); g.add_color_stop_rgb(1, *tint(CARD, .8)); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*light(CARD, .2), 1); c.set_line_width(3); c.stroke()
    for i in range(28):
        p0, p1 = i / 28 * 14, (i + 1) / 28 * 14
        a0, a1 = math.pi + math.pi * p0 / 14, math.pi + math.pi * p1 / 14 + .01
        c.arc(0, 0, r - 14, a0, a1); c.set_source_rgb(*ph_col((p0 + p1) / 2)); c.set_line_width(20); c.stroke()
    for v in (0, 7, 14):
        ang = math.pi + math.pi * v / 14
        text(c, str(v), math.cos(ang) * (r - 52), math.sin(ang) * (r - 52) + 12, 28, SOFT, 1, 'xbold')
    ang = math.pi + math.pi * clamp(ph / 14)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgba(0, 0, 0, .4); c.set_line_width(12); c.move_to(3, 4); c.line_to(math.cos(ang) * (r - 30) + 3, math.sin(ang) * (r - 30) + 4); c.stroke()
    c.set_source_rgb(*CREAM); c.set_line_width(9); c.move_to(0, 0); c.line_to(math.cos(ang) * (r - 30), math.sin(ang) * (r - 30)); c.stroke()
    sphere(c, 0, 0, 16, CREAM, SOFT, 1)
    text(c, f'pH {ph:.1f}', 0, 82, 50, ph_col(ph), 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def dropper(c, x, y, col, a=1., lbl='acid', sc=.72):
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc); c.push_group()
    soft_shadow(c, -30, -150, 60, 150, 20, a=.35, spread=10, dy=6)
    rrect(c, -34, -200, 68, 70, 30); c.set_source_rgb(*tint(col, .75)); c.fill()
    g = cairo.LinearGradient(-22, 0, 22, 0); g.add_color_stop_rgba(0, .85, .92, 1, .35); g.add_color_stop_rgba(.5, 1, 1, 1, .55); g.add_color_stop_rgba(1, .85, .92, 1, .3)
    c.move_to(-22, -135); c.line_to(22, -135); c.line_to(22, -40); c.line_to(6, 0); c.line_to(-6, 0); c.line_to(-22, -40); c.close_path(); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(.9, .95, 1, .8); c.set_line_width(3); c.stroke()
    c.rectangle(-18, -80, 36, 40); c.set_source_rgba(*col, .8); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    if lbl: pill(c, lbl, x + 70 * sc / .72 + 20, y - 110 * sc, 28, col, INK, a, 1, 'xbold', 16)

# slots inside a buffer beaker (fractions of the liquid box)
SLOTS = [(.15, .25), (.5, .15), (.85, .3), (.3, .7), (.7, .75), (.5, .45)]
BUF0 = ['A', 'HA', 'A', 'HA', 'A', 'HA']

def buffer_sim(c, box, T, t, events, a=1., start=None, ion_r=36):
    """events: list of (t0, 'H' or 'OH', slot). An H+ falls to an A- slot and makes it HA.
       An OH- falls to an HA slot, takes its H+ and leaves as water (floats up), slot becomes A-."""
    if a <= .01: return
    x0, y0, x1, y1 = box
    kinds = list(start or BUF0); pops = [0.] * len(kinds)
    for t0, kind, j in events:
        if t >= t0 + .6:
            kinds[j] = 'HA' if kind == 'H' else 'A'; pops[j] = max(pops[j], 1 - seg(t, t0 + .6, t0 + 1.0))
    for j, (fx, fy) in enumerate(SLOTS):
        x = lerp(x0, x1, fx) + 8 * math.sin(T * 1.3 + j); y = lerp(y0, y1, fy) + 7 * math.cos(T * 1.1 + j * 2)
        ion(c, x, y, kinds[j], a, 1 + .18 * math.sin(math.pi * pops[j]), ion_r)
        if pops[j] > 0:
            for k in range(6):
                ang = k * math.pi / 3 + j; rr = ion_r * (1.2 + 1.2 * (1 - pops[j]))
                spark(c, x + math.cos(ang) * rr, y + math.sin(ang) * rr, 4, GOLD, pops[j] * a)
    for t0, kind, j in events:
        if not (t0 <= t < t0 + .6) and not (kind == 'OH' and t0 + .6 <= t < t0 + 1.8): continue
        fx, fy = SLOTS[j]; tx = lerp(x0, x1, fx); ty = lerp(y0, y1, fy)
        if t < t0 + .6:
            k = ease(seg(t, t0, t0 + .6)); sx, sy = tx + (60 if kind == 'H' else -60), y0 - 260
            ion(c, lerp(sx, tx + ion_r * .8, k), lerp(sy, ty - ion_r * .8, k), kind, a, 1)
        else:
            k = eout(seg(t, t0 + .6, t0 + 1.8))
            ion(c, tx + 50 * k, ty - ion_r - 120 * k, 'W', a * (1 - seg(t, t0 + 1.4, t0 + 1.8)), 1)

def water_sim(c, box, T, t, t_drop, a=1., n=7):
    """plain water: an acid drop releases free H+ that spread out (nothing catches them)"""
    if a <= .01: return
    x0, y0, x1, y1 = box
    for j in range(4):                                     # a few water molecules
        x = lerp(x0, x1, (j + .5) / 4) + 10 * math.sin(T + j); y = lerp(y0, y1, .65 + .2 * (j % 2)) + 8 * math.cos(T * 1.2 + j)
        ion(c, x, y, 'W', a * .9, 1, 30)
    if t < t_drop: return
    k = seg(t, t_drop, t_drop + .5); cx = (x0 + x1) / 2
    if k < 1:
        ion(c, cx, lerp(y0 - 260, y0, ease(k)), 'H', a, 1, 26)
    else:
        for i in range(n):
            s = eout(seg(t, t_drop + .5, t_drop + 1.4))
            ang = i * 2 * math.pi / n + .3; rr = 30 + 150 * s
            x = cx + math.cos(ang) * rr * 1.1 + 10 * math.sin(T * 2 + i); y = lerp(y0, y1, .35) + math.sin(ang) * rr * .55 + 8 * math.cos(T * 2.3 + i)
            ion(c, x, y, 'H', a, .5 + .5 * back(seg(t, t_drop + .5 + i * .05, t_drop + .9 + i * .05)), 24)

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tn, ts = wt(b, 'doesnt'), wt(b, 'soaks')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'HOW BUFFERS WORK', W / 2, 395, fit(c, 'HOW BUFFERS WORK', 96, 900), GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = 'A BUFFER BLOCKS ACID'
    sz = fit(c, myth, 60, 860); ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 500, sz, CREAM, 1 - .45 * seg(u, ts - .4, ts), outline=12, sc=sc)
    wm = tw(c, myth, sz); strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 482, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 40, 437, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, ts - .3, ts + .15)
    text(c, 'IT SOAKS IT UP', W / 2, 600, fit(c, 'IT SOAKS IT UP', 80, 860), A_C, kh, outline=12, sc=.6 + .4 * back(kh))
    kb = back(seg(u, -.25, .35))
    box = beaker(c, 470, 990, 440, 340, LIQ_BUF, clamp(kb * 1.5))
    ev = [(.05, 'H', 0), (.75, 'H', 2), (1.45, 'H', 4)]
    buffer_sim(c, box, T, u, ev, clamp(kb * 1.5), ion_r=32)
    dropper(c, 470, 790 + 30 * (1 - kb), HP_C, clamp(kb * 1.5) * (1 - seg(u, ts - .5, ts - .2)), 'acid')
    gauge(c, 870, 990, 110, 4.8, seg(u, .3, .8))

def sc_big(c, u, D, b, T):
    tw_, tb, ts = wt(b, 'weak'), wt(b, 'base'), wt(b, 'steady')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    text(c, 'BUFFER =', W / 2, 420, 84, CREAM, seg(u, .1, .5), outline=12)
    k1 = seg(u, tw_ - .3, tw_ + .2); k2 = seg(u, tb - .4, tb + .1)
    card(c, 110, 480, 380, 250, k1, CARD, light(A_C, .2))
    ion(c, 300, 590, 'HA', k1, .5 + .5 * back(k1), 46)
    text(c, 'weak acid (HA)', 300, 700, fit(c, 'weak acid (HA)', 38, 340, 'xbold'), light(A_C, .3), k1, 'xbold')
    text(c, '+', W / 2, 630, 90, GOLD, k2, 'black')
    card(c, 590, 480, 380, 250, k2, CARD, light(A_C, .2))
    ion(c, 780, 590, 'A', k2, .5 + .5 * back(k2), 46)
    text(c, 'partner base (A⁻)', 780, 700, fit(c, 'partner base (A⁻)', 38, 340, 'xbold'), light(A_C, .3), k2, 'xbold')
    kd = seg(u, ts - .9, ts - .3)
    box = beaker(c, 380, 960, 340, 260, LIQ_BUF, kd, fill=.8)
    buffer_sim(c, box, T, 0, [], kd, ion_r=26)
    arrow(c, 540, 760, 470, 820, GOLD, 8, kd, head=22)
    gauge(c, 800, 960, 105, 4.8, kd)
    kt = seg(u, ts - .2, ts + .3)
    if kt > 0:
        c.save(); c.set_dash([14, 10]); rrect(c, 640, 830, 320, 245, 30); c.set_source_rgba(*GOLD, .9 * kt); c.set_line_width(4); c.stroke(); c.restore()
        label(c, 'TODAY: why pH holds steady', W / 2, 1160, GOLD, kt, 36)

def sc_water(c, u, D, b, T):
    ta, tc = wt(b, 'acid'), wt(b, 'crashes')
    k = seg(u, 0, .4)
    text(c, 'PLAIN WATER', W / 2, 340, 92, W_C, k, outline=12, sc=.7 + .3 * back(k))
    text(c, 'no partner base', W / 2, 425, 50, CREAM, seg(u, .2, .6), 'xbold', outline=8)
    box = beaker(c, 380, 880, 420, 380, LIQ_W, k, tint_red=.5 * seg(u, tc - .4, tc + .2))
    td = ta - .35
    dropper(c, 380, 680, HP_C, k * (1 - seg(u, tc, tc + .4)), 'acid')
    water_sim(c, box, T, u, td, k)
    p = 7 - 4 * ease(seg(u, td + .5, tc + .2))
    gauge(c, 830, 880, 115, p, k, shake(u, tc, .5, 12))
    kc = seg(u, tc - .2, tc + .2)
    text(c, 'pH 7 → 3', 830, 1135, 64, RED, kc, 'black', outline=10, sc=.6 + .4 * back(kc))

def sc_answer(c, u, D, b, T):
    tg, th = wt(b, 'grabs'), wt(b, 'plus')
    k = seg(u, 0, .35)
    text(c, 'IN A BUFFER', W / 2, 330, 84, A_C, k, outline=12, sc=.7 + .3 * back(k))
    kg = seg(u, tg - .3, tg + .2)
    text(c, 'THE BASE GRABS H⁺', W / 2, 430, fit(c, 'THE BASE GRABS H⁺', 76, 880), GOLD, kg, outline=12, sc=.6 + .4 * back(kg))
    box = beaker(c, 380, 880, 420, 380, LIQ_BUF, 1)
    t0 = tg - .5
    ev = [(t0, 'H', 0), (t0 + .5, 'H', 2), (t0 + 1.0, 'H', 4)]
    buffer_sim(c, box, T, u, ev, 1)
    dropper(c, 380, 680, HP_C, k, 'acid')
    gauge(c, 830, 880, 115, 4.8 - .05 * seg(u, t0 + .6, t0 + 1.6), 1)
    kb = seg(u, th, th + .4)
    text(c, 'pH barely moves', 830, 1135, 46, GREEN_OK, kb, 'black', outline=8, sc=.6 + .4 * back(kb))
    check(c, 830, 1060 - 230, 1.1, GREEN_OK, 0)
    ka = seg(u, tg + .3, tg + .7)
    if ka > 0:
        x = 180; y = 1150
        text(c, 'A⁻ + H⁺ → HA', 380, 1160, 52, CREAM, ka, 'black', outline=8)

def sc_hook2(c, u, D, b, T):
    te, tb = wt(b, 'exam'), wt(b, 'base')
    pill(c, 'ON THE AP CHEM EXAM', W / 2, 330, 46, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tb - .8, tb - .3)
    text(c, 'WHAT ABOUT', W / 2, 500, fit(c, 'WHAT ABOUT', 92, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))
    text(c, 'ADDED BASE?', W / 2, 605, fit(c, 'ADDED BASE?', 104, 860), OH_C, kw, outline=14, sc=.6 + .4 * back(kw))
    k = seg(u, 0, .5)
    box = beaker(c, 540, 960, 420, 330, LIQ_BUF, k)
    buffer_sim(c, box, T, 0, [], k, ion_r=30)
    for i, x in enumerate((300, 540, 780)):
        ko = seg(u, tb - .4 + i * .12, tb + i * .12)
        ion(c, x, 740 + 12 * math.sin(T * 3 + i), 'OH', ko, .5 + .5 * back(ko), 36)
    kq = seg(u, tb, tb + .3)
    text(c, '?', 880, 760 + 12 * math.sin(T * 3), 96, GOLD, kq, 'black', outline=10, sc=.6 + .4 * back(kq))

def sc_base(c, u, D, b, T):
    th, tw2 = wt(b, 'hands'), wt(b, 'water')
    k = seg(u, 0, .4)
    text(c, 'ADD BASE (OH⁻)', W / 2, 330, fit(c, 'ADD BASE (OH⁻)', 84, 880), OH_C, k, outline=12, sc=.7 + .3 * back(k))
    text(c, 'the weak acid gives up H⁺', W / 2, 420, fit(c, 'the weak acid gives up H⁺', 52, 860, 'xbold'), CREAM, seg(u, .2, .6), 'xbold', outline=8)
    # close-up: HA + OH-  ->  A- + H2O
    kx = ease(seg(u, th - .6, th + .2))
    hx, hy = 330, 820
    ox = lerp(860, 560, kx)
    tr = ease(seg(u, th, th + .6))                      # H+ moves from HA to OH-
    sphere(c, hx, hy, 80, A_C, A_D, 1); text(c, 'A⁻' if tr > .5 else 'A', hx, hy + 26, 66, INK, 1, 'black')
    hpx, hpy = lerp(hx + 62, ox - 66, tr), lerp(hy - 58, hy - 40, tr) - 60 * math.sin(math.pi * tr)
    if tr < 1:
        c.save(); c.set_source_rgba(*tint(HP_D, .9), 1 - tr); c.set_line_width(7); c.move_to(hx + 36, hy - 32); c.line_to(hpx, hpy); c.stroke(); c.restore()
    kw = seg(u, tw2 - .3, tw2 + .2)
    ocol = mix(OH_C, W_C, kw); odark = mix(OH_D, W_D, kw)
    sphere(c, ox, hy, 70, ocol, odark, 1)
    text(c, 'H₂O' if kw > .5 else 'OH⁻', ox, hy + 22, 54, INK, 1, 'black')
    sphere(c, hpx, hpy, 38, HP_C, HP_D, 1); text(c, 'H⁺', hpx, hpy + 13, 36, INK, 1, 'black')
    if kw > 0:
        for i in range(10):
            ang = i * math.pi / 5 + T; rr = 90 + 60 * kw
            spark(c, ox + math.cos(ang) * rr, hy + math.sin(ang) * rr, 5, W_C, (1 - kw * .6) * kw)
    label(c, 'weak acid', hx, 980, light(A_C, .2), seg(u, .2, .5) * (1 - tr), 34)
    label(c, 'partner base', hx, 980, light(A_C, .2), tr, 34)
    label(c, 'water', ox, 980, W_C, kw, 34)
    ke = seg(u, tw2, tw2 + .4)
    text(c, 'HA + OH⁻ → A⁻ + H₂O', W / 2, 1140, fit(c, 'HA + OH⁻ → A⁻ + H₂O', 60, 880), GOLD, ke, 'black', outline=8, sc=.7 + .3 * back(ke))

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 680); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -320, 960, 640, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "THAT'S", 0, -200, 58, SOFT, clamp(k * 2), spacing=3)
    text(c, 'BUFFER', 0, -85, 130, GOLD, clamp(k * 2), spacing=2)
    text(c, 'ACTION', 0, 40, 130, GOLD, clamp(k * 2), spacing=2)
    k1 = seg(u, .4, .8); k2 = seg(u, .7, 1.1)
    ion(c, -330, 150, 'A', k1, 1, 30); text(c, 'base half catches acid', 40, 162, fit(c, 'base half catches acid', 44, 640, 'xbold'), CREAM, k1, 'xbold')
    ion(c, -330, 240, 'HA', k2, 1, 30); text(c, 'acid half catches base', 40, 252, fit(c, 'acid half catches base', 44, 640, 'xbold'), CREAM, k2, 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 680 + math.sin(ang) * rr * .66, 5, (GOLD, A_C, OH_C)[i % 3], a)

def rule_rows(c, y1, y2, a, k1, k2, T, x0=150, wide=820, size=46):
    ion(c, x0 + 40, y1 - 20, 'H', a * k1, 1, 26)
    text(c, 'Add acid', x0 + 110, y1 - 8, fit(c, 'Add acid', size, wide - 160), CREAM, a * k1, 'black', 'left')
    text(c, 'A⁻ + H⁺ → HA', x0 + 110, y1 + 50, fit(c, 'A⁻ + H⁺ → HA', 40, wide - 160, 'xbold'), GOLD, a * k1, 'xbold', 'left')
    ion(c, x0 + 40, y2 - 20, 'OH', a * k2, 1, 30)
    text(c, 'Add base', x0 + 110, y2 - 8, fit(c, 'Add base', size, wide - 160), CREAM, a * k2, 'black', 'left')
    text(c, 'HA + OH⁻ → A⁻ + H₂O', x0 + 110, y2 + 50, fit(c, 'HA + OH⁻ → A⁻ + H₂O', 40, wide - 160, 'xbold'), OH_C, a * k2, 'xbold', 'left')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    tw_, tc = wt(b, 'weak'), wt(b, 'conjugate')
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 380, 900, 760, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 380, 38, GOLD, INK, clamp(k * 1.5))
    text(c, 'Buffer =', W / 2, 495, 64, CREAM, clamp(k * 1.5), 'black')
    kw = seg(u, tw_ - .3, tw_ + .2); kc = seg(u, tc - .3, tc + .2)
    text(c, 'weak acid', W / 2, 580, 60, A_C, kw, 'black', sc=.7 + .3 * back(kw))
    text(c, '+ its conjugate base', W / 2, 660, fit(c, '+ its conjugate base', 58, 820), GOLD, kc, 'black', sc=.7 + .3 * back(kc))
    rule_rows(c, 820, 1000, clamp(k * 1.5), seg(u, tc + .2, tc + .6), seg(u, tc + .5, tc + .9), T)
    c.restore()

def sc_callback(c, u, D, b, T):
    tbl, tb = wt(b, 'blocks'), wt(b, 'both')
    k = seg(u, 0, .4)
    text(c, 'NEVER BLOCKS', W / 2, 330, fit(c, 'NEVER BLOCKS', 84, 860), CREAM, seg(u, tbl - .4, tbl), outline=12)
    kb = seg(u, tb - .3, tb + .2)
    text(c, 'SOAKS UP BOTH', W / 2, 430, fit(c, 'SOAKS UP BOTH', 84, 860), GOLD, kb, outline=12, sc=.6 + .4 * back(kb))
    box = beaker(c, 400, 900, 440, 380, LIQ_BUF, k)
    ev = [(.2, 'H', 0), (.9, 'OH', 1), (1.6, 'H', 4), (2.3, 'OH', 3), (3.0, 'H', 2)]
    buffer_sim(c, box, T, u, ev, k)
    dropper(c, 300, 700, HP_C, k, None); dropper(c, 500, 700, OH_C, k, None)
    label(c, 'acid', 220, 600, HP_C, k, 28); label(c, 'base', 590, 600, OH_C, k, 28)
    gauge(c, 850, 900, 105, 4.8, k)
    kg = seg(u, tb, tb + .4)
    text(c, 'pH holds steady', 850, 1140, 44, GREEN_OK, kg, 'black', outline=8, sc=.6 + .4 * back(kg))

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 270, 880, 590, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 270, 36, GOLD, INK, a)
    text(c, 'Buffer = weak acid', W / 2, 375, fit(c, 'Buffer = weak acid', 60, 800), CREAM, a, 'black')
    text(c, '+ its conjugate base', W / 2, 450, fit(c, '+ its conjugate base', 56, 800), GOLD, a, 'black')
    rule_rows(c, 600, 760, a, 1, 1, T, x0=150, wide=800, size=44)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 985, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next chem exam', W / 2, 1070, fit(c, 'for your next chem exam', 56, 860, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free chemistry questions → link in bio'
    text(c, hub, W / 2, 1165, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'water': sc_water, 'answer': sc_answer, 'hook2': sc_hook2, 'base': sc_base,
          'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': 0, 'big': 0, 'water': 0, 'answer': .35, 'hook2': .1, 'base': .35, 'title': .3, 'rule': .25, 'callback': .3, 'cta': 1.3}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': A_C, 'big': TEAL, 'water': RED, 'answer': GOLD, 'hook2': OH_C, 'base': OH_C, 'title': GOLD, 'rule': GOLD, 'callback': A_C, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'water': 0.0, 'answer': 0.0, 'hook2': 0.0, 'base': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}

def label(c, s, x, y, col, k, size=36, fg=INK):
    pill(c, s, x, y, size, col, fg, clamp(k * 2), .7 + .3 * back(k))

def shake(u, t0, dur=.4, amp=9):
    return math.sin(u * 70) * amp * (1 - seg(u, t0, t0 + dur)) if t0 <= u else 0

def spark(c, x, y, r, col, a=1., vx=0, vy=0):
    if a <= .01: return
    if vx or vy:
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(r * 1.1)
        c.set_source_rgba(*col, .35 * a); c.move_to(x, y); c.line_to(x - vx, y - vy); c.stroke()
    rg = cairo.RadialGradient(x, y, 0, x, y, r * 3); rg.add_color_stop_rgba(0, *light(col, .3), .55 * a); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.arc(x, y, r * 3, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*light(col, .55), a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()

def sphere(c, x, y, r, col, dark, a=1.):
    rg = cairo.RadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r * 1.1)
    rg.add_color_stop_rgba(0, *light(col, .45), a); rg.add_color_stop_rgba(.55, *col, a); rg.add_color_stop_rgba(1, *dark, a)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve()
    c.set_source_rgba(*tint(dark, .8), a); c.set_line_width(max(2, r * .13)); c.stroke()
    c.set_source_rgba(1, 1, 1, .7 * a); c.save(); c.translate(x - r * .38, y - r * .45); c.scale(1, .65); c.arc(0, 0, r * .2, 0, 2 * math.pi); c.restore(); c.fill()

# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'buffer', 'acid', 'base', 'soaks', 'ph', 'steady', 'water', 'crashes', 'grabs', 'h', 'exam', 'weak', 'partner', 'conjugate', 'both', 'blocks', 'chem', 'plus'}
CAP_SIZE = 92
def build_groups(words, c):
    groups, cur = [], []
    for w in words:
        trial = cur + [w]
        clean = ' '.join(re.sub(r'^[^\w]+|[^\w\']+$', '', x[0]) for x in trial)
        if cur and (len(trial) > 3 or tw(c, clean, CAP_SIZE) > 800):
            groups.append(cur); cur = [w]
        else:
            cur = trial
        if re.search(r'[.,?!…]$', w[0]) or w[0].endswith('...'):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups

def captions(c, groups, t):
    for gi, g in enumerate(groups):
        end = groups[gi + 1][0][1] - .02 if gi + 1 < len(groups) else g[-1][2] + .35
        end = min(end, g[-1][2] + .5)
        if not (g[0][1] - .06 <= t < end): continue
        ws = [re.sub(r'^[^\w]+|[^\w\']+$', '', w[0]) for w in g]
        nemph = 0; emph = []
        for w in ws:
            e = w.lower() in EMPH and nemph < 2; emph.append(e); nemph += e
        widths = [tw(c, w, CAP_SIZE) for w in ws]; sp = 34
        x = W / 2 - (sum(widths) + sp * (len(ws) - 1)) / 2
        for (w, s0, e0), s, wd, em in zip(g, ws, widths, emph):
            k = seg(t, s0 - .06, s0 + .06)
            if k > 0:
                pop = 1 + .07 * math.sin(math.pi * seg(t, s0 - .06, s0 + .16)) * (1.3 if em else 1)
                text(c, s, x + wd / 2, CAP_Y, CAP_SIZE, GOLD if em else CREAM, k, 'black', outline=16, sc=pop)
            x += wd + sp
        return

# ---------------------------------------------------------------- word timing helper
def wt(b, word, n=0):
    hits = [s for w, s, e in b['words'] if re.sub(r'\W', '', w).lower() == word]
    return hits[min(n, len(hits) - 1)] + b['lead'] if hits else 0


def timeline():
    vj = json.load(open('voice.json'))
    t = 0; out = []
    for b in vj:
        lead = LEAD.get(b['id'], _LEAD_DEFAULT)
        D = round((lead + b['dur'] + .28 + EXTRA.get(b['id'], 0)) * FPS) / FPS
        out.append(dict(b, t0=t, D=D, lead=lead)); t += D
    return out

_GROUPS = {}
def frame(b, u, fi=0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    T = b['t0'] + u
    hold = b['id'] == 'cta'
    if hold: T = min(T, b['t0'] + 1.3); fi = int(round((b['t0'] + 1.3) * FPS)) if u > 1.3 else fi
    bg_lab(c, T, GLOW.get(b['id'], TEAL))
    # camera: slow push-in + transition zoom + re-hook pulse (frozen on the held end card)
    z = 1 + .03 * ease((min(u, 1.3) if hold else u) / b['D'])
    z += .07 * (1 - eout(seg(u, 0, .32)))
    if b['id'] in REHOOK:
        r0 = REHOOK[b['id']]; z += .05 * math.sin(math.pi * seg(u, r0, r0 + .35))
    c.save(); c.translate(540, 760); c.scale(z, z); c.translate(-540, -760)
    SCENES[b['id']](c, u, b['D'], b, T)
    c.restore()
    text(c, 'THE GOOD GRADE', W / 2, 205, 26, CREAM, .6, 'xbold', spacing=6)
    if b['id'] not in NOCAP:
        if b['id'] not in _GROUPS:
            _GROUPS[b['id']] = build_groups([(w, ws + b['lead'], we + b['lead']) for w, ws, we in b['words']], c)
        captions(c, _GROUPS[b['id']], u)
    vignette(c); grain(c, fi // 3)
    if u < .22 and b['t0'] > 0:      # quick dip between beats
        c.set_source_rgba(0.02, 0.03, 0.06, .55 * (1 - u / .22)); c.paint()
    return surf

def render_beat(b, path):
    tmp = path[:-4] + '_tmp.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    n = int(round(b['D'] * FPS)); f0 = int(round(b['t0'] * FPS))
    for i in range(n): ff.stdin.write(bytes(frame(b, i / FPS, f0 + i).get_data()))
    ff.stdin.close()
    if ff.wait() == 0: os.replace(tmp, path)

if __name__ == '__main__':
    tl = timeline()
    if sys.argv[1] == 'stills':
        from PIL import Image
        ims = []
        for b in tl:
            for f in (.15, .55, .9):
                frame(b, b['D'] * f).write_to_png('/tmp/s.png'); ims.append(Image.open('/tmp/s.png').convert('RGB').resize((270, 480)))
        cols = 6; rows = math.ceil(len(ims) / cols)
        sheet = Image.new('RGB', (270 * cols, 480 * rows))
        for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sheet.save('stills.jpg', quality=88)
        print([(b['id'], round(b['t0'], 1), round(b['D'], 1)) for b in tl], 'total', round(sum(b['D'] for b in tl), 1))
    elif sys.argv[1] == 'frame':      # python3 anim.py frame <beat> <u>
        b = [x for x in tl if x['id'] == sys.argv[2]][0]
        frame(b, float(sys.argv[3])).write_to_png(f"f_{sys.argv[2]}_{sys.argv[3]}.png")
    elif sys.argv[1] == 'render':
        from multiprocessing import Pool
        ids = sys.argv[2:] or [b['id'] for b in tl]
        jobs = [(b, f"seg_{b['id']}.mp4") for b in tl if b['id'] in ids]
        with Pool(min(4, len(jobs))) as p: p.starmap(render_beat, jobs)
        print('rendered', ids)
