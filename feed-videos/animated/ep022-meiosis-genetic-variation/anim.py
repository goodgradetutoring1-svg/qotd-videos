"""Episode 022 — Meiosis and genetic variation: why every sex cell is a different mix (AP Biology Unit 5; format A, explainer; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 022 — Meiosis and genetic variation (format A, explainer). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
MOM, MOM_D = (0.97, 0.50, 0.44), (0.62, 0.20, 0.18)        # chromosomes from mom: coral
DAD, DAD_D = (0.45, 0.72, 0.98), (0.16, 0.36, 0.64)        # chromosomes from dad: sky blue
CELL, CELL_D = (0.52, 0.80, 0.72), (0.18, 0.42, 0.37)
AP_LABEL = 'AP BIO · UNIT 5'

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

def neq(c, x, y, s, col, a):
    """not-equal sign drawn as shapes"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for colr, wd in ((tint(col, .45), 20), (col, 13)):
        c.set_source_rgba(*colr, a); c.set_line_width(wd)
        c.move_to(-36, -14); c.line_to(36, -14); c.stroke(); c.move_to(-36, 14); c.line_to(36, 14); c.stroke()
        c.move_to(18, -40); c.line_to(-18, 40); c.stroke()
    c.restore()

# ---------------------------------------------------------------- chromosomes: 'm' = from mom (coral), 'd' = from dad (blue)
def ccol(k): return (MOM, MOM_D) if k == 'm' else (DAD, DAD_D)

def arm(c, x0, y0, x1, y1, w, k, a, k2=None, blend=0.):
    col, dk = ccol(k)
    if k2 is not None and blend > 0:
        c2, d2 = ccol(k2); col, dk = mix(col, c2, blend), mix(dk, d2, blend)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgba(*tint(dk, .8), a); c.set_line_width(w + max(3, w * .2)); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()
    c.set_source_rgba(*col, a); c.set_line_width(w); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()
    L = math.hypot(x1 - x0, y1 - y0) or 1; nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    c.set_source_rgba(*light(col, .5), .55 * a); c.set_line_width(w * .26)
    c.move_to(x0 - nx * w * .2, y0 - ny * w * .2); c.line_to(x1 - nx * w * .2, y1 - ny * w * .2); c.stroke()
    for j in (.33, .66):                                        # faint bands
        bx, by = lerp(x0, x1, j), lerp(y0, y1, j)
        c.set_source_rgba(*dk, .35 * a); c.set_line_width(w * .14); c.move_to(bx + nx * w * .42, by + ny * w * .42); c.line_to(bx - nx * w * .42, by - ny * w * .42); c.stroke()
    c.restore()

def chromatid(c, x, y, L, ang, tb, a, w, tb2=None, blend=0.):
    """one chromatid, centromere at (x, y); tb = (top arm, bottom arm) colours; optional blend toward tb2"""
    ux, uy = math.sin(ang), -math.cos(ang); g = w * .3
    t2 = tb2 or tb
    arm(c, x + ux * g, y + uy * g, x + ux * L * .40, y + uy * L * .40, w, tb[0], a, t2[0], blend)
    arm(c, x - ux * g, y - uy * g, x - ux * L * .60, y - uy * L * .60, w, tb[1], a, t2[1], blend)

def chromosome(c, x, y, L, sets, a=1., w=22, ang=0., dup=True, sets2=None, blend=0.):
    """dup: two sister chromatids splayed into an X joined at the centromere. sets = [(top, bot), (top, bot)]"""
    if a <= .01: return
    if dup:
        for i, s in enumerate((-1, 1)):
            chromatid(c, x + s * w * .55 * math.cos(ang), y + s * w * .55 * math.sin(ang), L, ang + s * .13, sets[i], a, w,
                      sets2[i] if sets2 else None, blend)
        col, dk = ccol(sets[0][0])
        c.set_source_rgba(*tint(dk, .85), a); c.arc(x, y, w * .62, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(*light(col, .3), a); c.arc(x - w * .12, y - w * .12, w * .3, 0, 2 * math.pi); c.fill()
    else:
        chromatid(c, x, y, L, ang, sets[0], a, w, sets2[0] if sets2 else None, blend)

def cell(c, x, y, r, a=1., glow=0., col=CELL, dk=CELL_D):
    if a <= .01: return
    c.save(); c.push_group()
    c.save(); c.translate(x, y + r * .95); c.scale(1, .2)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, r); g.add_color_stop_rgba(0, 0, 0, 0, .45); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.arc(0, 0, r, 0, 2 * math.pi); c.fill(); c.restore()
    if glow > .01:
        rg = cairo.RadialGradient(x, y, r * .8, x, y, r * 1.6); rg.add_color_stop_rgba(0, *GOLD, .35 * glow); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, y, r * 1.6, 0, 2 * math.pi); c.fill()
    rg = cairo.RadialGradient(x - r * .3, y - r * .35, r * .1, x, y, r)
    rg.add_color_stop_rgba(0, *light(col, .35), .32); rg.add_color_stop_rgba(.75, *col, .20); rg.add_color_stop_rgba(1, *dk, .42)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(rg); c.fill()
    c.set_source_rgba(*tint(dk, .9), .9); c.set_line_width(max(4, r * .07)); c.arc(x, y, r, 0, 2 * math.pi); c.stroke()
    c.set_source_rgba(*light(col, .4), .9); c.set_line_width(max(2, r * .03)); c.arc(x, y, r * .965, 0, 2 * math.pi); c.stroke()
    c.set_source_rgba(1, 1, 1, .35); c.set_line_width(max(2, r * .05)); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.arc(x, y, r * .82, math.pi * 1.1, math.pi * 1.4); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

# meiosis bookkeeping (3 pairs stand in for 23): crossing over on pair 1 (bottom arm) and pair 3 (top arm)
LEN = [1.0, .80, .62]
MOM_CH = [[('m', 'm'), ('m', 'd')], [('m', 'm'), ('m', 'm')], [('m', 'm'), ('d', 'm')]]
DAD_CH = [[('d', 'm'), ('d', 'd')], [('d', 'd'), ('d', 'd')], [('m', 'd'), ('d', 'd')]]
PRE_M = [[('m', 'm')] * 2] * 3; PRE_D = [[('d', 'd')] * 2] * 3
CELL_A = [MOM_CH[0], DAD_CH[1], MOM_CH[2]]           # after meiosis I (random orientation)
CELL_B = [DAD_CH[0], MOM_CH[1], DAD_CH[2]]
GAMETES = [[ch[0] for ch in CELL_A], [ch[1] for ch in CELL_A], [ch[0] for ch in CELL_B], [ch[1] for ch in CELL_B]]

def parent_cell(c, x, y, r, a=1., T=0., crossed=True):
    cell(c, x, y, r, a)
    L = r * .62; w = max(7, r * .085)
    for i in range(3):
        xx = x + (i - 1) * r * .52; yy = y + math.sin(T * 2 + i) * r * .03
        chromosome(c, xx - w * 1.3, yy, L * LEN[i], (MOM_CH if crossed else PRE_M)[i], a, w, -.08)
        chromosome(c, xx + w * 1.3, yy, L * LEN[i], (DAD_CH if crossed else PRE_D)[i], a, w, .08)

def mid_cell(c, x, y, r, sets, a=1., T=0.):
    cell(c, x, y, r, a)
    L = r * .7; w = max(6, r * .09)
    for i in range(3):
        chromosome(c, x + (i - 1) * r * .5, y + math.sin(T * 2 + i) * r * .03, L * LEN[i], sets[i], a, w, (i - 1) * .1)

def gamete(c, x, y, r, sets, a=1., T=0., glow=0.):
    cell(c, x, y, r, a, glow)
    L = r * .78; w = max(6, r * .11)
    for i in range(3):
        chromosome(c, x + (i - 1) * r * .46, y + math.sin(T * 2 + i) * r * .03, L * LEN[i], [sets[i]], a, w, (i - 1) * .12, dup=False)

def tree(c, cx, y0, T, k=1., sc=1., glow=0., labels=0., a=1.):
    """the whole of meiosis: parent (46) -> meiosis I -> 2 cells -> meiosis II -> 4 different cells (23 each)"""
    if a <= .01: return
    k1, k2, k3 = back(seg(k, 0, .34)), back(seg(k, .3, .67)), back(seg(k, .62, 1.))
    py, my, gy = y0, y0 + 225 * sc, y0 + 450 * sc
    mx = [cx - 215 * sc, cx + 215 * sc]; gx = [cx - 345 * sc, cx - 115 * sc, cx + 115 * sc, cx + 345 * sc]
    if k2 > .05:
        for x in mx: arrow(c, cx + (x - cx) * .3, py + 100 * sc, lerp(cx, x, .86), my - 82 * sc, SOFT, 6 * sc, a * clamp(k2), 18 * sc)
    if k3 > .05:
        for j, x in enumerate(gx):
            m = mx[j // 2]; arrow(c, lerp(m, x, .25), my + 80 * sc, lerp(m, x, .9), gy - 70 * sc, SOFT, 6 * sc, a * clamp(k3), 18 * sc)
    if k1 > .01:
        c.save(); c.translate(cx, py); c.scale(k1, k1); c.translate(-cx, -py); parent_cell(c, cx, py, 108 * sc, a, T); c.restore()
    for j, x in enumerate(mx):
        if k2 > .01:
            c.save(); c.translate(x, my); c.scale(k2, k2); c.translate(-x, -my); mid_cell(c, x, my, 84 * sc, (CELL_A, CELL_B)[j], a, T); c.restore()
    for j, x in enumerate(gx):
        if k3 > .01:
            c.save(); c.translate(x, gy); c.scale(k3, k3); c.translate(-x, -gy)
            gamete(c, x, gy, 74 * sc, GAMETES[j], a, T + j, glow); c.restore()
    if labels > .01:
        lab = clamp(labels * 2) * a
        pill(c, 'MEIOSIS I', cx, (py + my) / 2 + 8 * sc, 26 * sc, SOFT, INK, lab, 1, 'xbold', 16)
        pill(c, 'MEIOSIS II', cx, (my + gy) / 2 + 6 * sc, 26 * sc, SOFT, INK, lab, 1, 'xbold', 16)

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tn, td = wt(b, 'arent'), wt(b, 'different')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'MEIOSIS', W / 2, 400, 112, GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)), spacing=4)
    myth = 'SEX CELLS = COPIES OF YOU'
    sz = fit(c, myth, 58, 860); ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 495, sz, CREAM, 1 - .45 * seg(u, td - .4, td), outline=12, sc=sc)
    wm = tw(c, myth, sz); strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 477, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 40, 433, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, td - .35, td + .1)
    text(c, 'EACH ONE IS A NEW MIX', W / 2, 590, fit(c, 'EACH ONE IS A NEW MIX', 72, 880), GOLD, kh, outline=12, sc=.6 + .4 * back(kh))
    kp = back(seg(u, -.3, .3))
    c.save(); c.translate(540, 800); c.scale(max(kp, .01), max(kp, .01)); c.translate(-540, -800)
    parent_cell(c, 540, 800, 120, clamp(kp * 1.5), T)
    c.restore()
    gx = [175, 415, 665, 905]
    for j, x in enumerate(gx):
        kg = back(seg(u, .25 + .12 * j, .6 + .12 * j))
        if kg <= .01: continue
        arrow(c, 540 + (x - 540) * .25, 900, lerp(540, x, .92), 990, SOFT, 6, clamp(kg), 18)
        c.save(); c.translate(x, 1060); c.scale(kg, kg); c.translate(-x, -1060)
        gamete(c, x, 1060, 82, GAMETES[j], 1, T + j, kh); c.restore()
    if kh > 0:
        for x in (295, 540, 785): neq(c, x, 1060, .55, GOLD, kh)

def sc_big(c, u, D, b, T):
    th, tc = wt(b, 'half'), wt(b, 'chromosomes')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    text(c, 'MEIOSIS MAKES EGGS + SPERM', W / 2, 405, fit(c, 'MEIOSIS MAKES EGGS + SPERM', 66, 900), CREAM, seg(u, .1, .5) * (1 - seg(u, tc + .2, tc + .5)), outline=12)
    kt = seg(u, tc + .3, tc + .7)
    label(c, 'TODAY: where the mix comes from', W / 2, 410, GOLD, kt, 36)
    tree(c, 540, 600, T, seg(u, 0, 1.8), 1., 0., seg(u, .6, 1.2))
    kh = seg(u, th - .3, th + .2)
    pill(c, '46', 700, 540, 36, MOM, INK, seg(u, .2, .6), 1, 'black', 18)
    label(c, 'half: 23 each', W / 2, 1160, GOLD, kh, 38)

def sc_answer(c, u, D, b, T):
    ts, td = wt(b, 'siblings'), wt(b, 'different')
    k = seg(u, 0, .35)
    text(c, 'SAME PARENTS,', W / 2, 330, 84, CREAM, k, outline=12, sc=.7 + .3 * back(k))
    kd = seg(u, td - .3, td + .1)
    text(c, 'DIFFERENT MIX', W / 2, 435, 92, GOLD, kd, outline=12, sc=.6 + .4 * back(kd))
    k1 = back(seg(u, .05, .45)); k2 = back(seg(u, .2, .6))
    for x, kk, gs, lab in ((290, k1, GAMETES[0], 'one sex cell'), (790, k2, GAMETES[3], 'another one')):
        if kk <= .01: continue
        c.save(); c.translate(x, 800); c.scale(kk, kk); c.translate(-x, -800)
        gamete(c, x, 800, 175, gs, 1, T, kd * .6); c.restore()
        label(c, lab, x, 1035, SOFT, seg(u, .4, .8), 34)
    neq(c, 540, 800, 1.1, GOLD, kd)
    if kd > 0:
        for i in range(10):
            ang = i * 2 * math.pi / 10 + T; spark(c, 540 + math.cos(ang) * 110, 800 + math.sin(ang) * 110, 5, GOLD, .7 * kd * (.5 + .5 * math.sin(T * 6 + i)))

def sc_hook2(c, u, D, b, T):
    te, tm = wt(b, 'exam'), wt(b, 'mix')
    pill(c, 'ON THE AP BIO EXAM', W / 2, 330, 44, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tm - .9, tm - .4)
    text(c, 'WHERE DOES', W / 2, 500, 92, CREAM, kw, outline=14, sc=.6 + .4 * back(kw))
    text(c, 'THE MIX COME FROM?', W / 2, 600, fit(c, 'THE MIX COME FROM?', 88, 900), GOLD, kw, outline=14, sc=.6 + .4 * back(kw))
    k = back(seg(u, 0, .5))
    c.save(); c.translate(540, 920); c.scale(max(k, .01), max(k, .01)); c.translate(-540, -920)
    parent_cell(c, 540, 920, 175, clamp(k * 1.5), T, crossed=False); c.restore()
    kq = seg(u, tm, tm + .3)
    text(c, '?', 830, 760 + 12 * math.sin(T * 3), 120, GOLD, kq, 'black', outline=10, sc=.6 + .4 * back(kq))

def big_pair(c, x, y, T, k_in=1., cross=0., a=1., sc=1., L=400, w=46, glow=0.):
    """one homologous pair, big: mom's duplicated chromosome slides in from the left, dad's from the right"""
    off = 70 * sc
    xm = lerp(x - 420 * sc, x - off, eout(k_in)); xd = lerp(x + 420 * sc, x + off, eout(k_in))
    bob = 6 * math.sin(T * 2.2)
    if glow > .01:
        rg = cairo.RadialGradient(x, y, 20, x, y, 300 * sc); rg.add_color_stop_rgba(0, *GOLD, .3 * glow); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, y, 300 * sc, 0, 2 * math.pi); c.fill()
    chromosome(c, xm, y + bob, L * sc, PRE_M[0], a, w * sc, 0., True, MOM_CH[0], cross)
    chromosome(c, xd, y - bob, L * sc, PRE_D[0], a, w * sc, 0., True, DAD_CH[0], cross)
    return xm, xd

def sc_pair(c, u, D, b, T):
    tm, tp = wt(b, 'matching'), wt(b, 'parent')
    k = seg(u, 0, .35)
    text(c, 'STEP 1: PAIR UP', W / 2, 330, 88, CREAM, k, outline=12, sc=.7 + .3 * back(k))
    km = seg(u, tm - .1, tm + .4)
    label(c, 'matching chromosomes', W / 2, 430, SOFT, km, 40)
    ki = seg(u, .15, 1.6)
    xm, xd = big_pair(c, 540, 820, T, ki, 0., clamp(ki * 3))
    kp = seg(u, tp - .5, tp)
    label(c, 'from mom', 250, 1120, MOM, kp, 40); label(c, 'from dad', 830, 1120, DAD, kp, 40)
    if kp > 0:
        arrow(c, 260, 1080, xm - 30, 1060, MOM, 6, kp, 18); arrow(c, 820, 1080, xd + 30, 1060, DAD, 6, kp, 18)

def sc_cross(c, u, D, b, T):
    ts, tc = wt(b, 'swap'), wt(b, 'crossing')
    k = seg(u, 0, .35)
    kc = seg(u, tc - .3, tc + .2)
    text(c, 'CROSSING OVER', W / 2, 340, fit(c, 'CROSSING OVER', 96, 900), GOLD, kc, outline=14, sc=.6 + .4 * back(kc))
    text(c, 'SWAP PIECES', W / 2, 340, 88, CREAM, k * (1 - seg(u, tc - .65, tc - .35)), outline=12)
    cr = ease(seg(u, ts - .1, ts + .9))
    big_pair(c, 540, 820, T, 1., cr, k, glow=math.sin(math.pi * cr) * .8)
    if 0 < cr < 1:                                               # the swap: two pieces trade places
        for s in (-1, 1):
            x = 540 + s * (1 - 2 * cr) * 40; spark(c, x, 990, 9, GOLD, .9)
    if cr > .6:
        ka = seg(cr, .6, 1)
        label(c, 'mixed chromosomes', W / 2, 1160, GOLD, ka, 38)
        arrow(c, 470, 1120, 520, 1050, GOLD, 6, ka, 18); arrow(c, 610, 1120, 565, 1050, GOLD, 6, ka, 18)

def sc_assort(c, u, D, b, T):
    tr, ts, tsh = wt(b, 'random'), wt(b, 'split'), wt(b, 'shuffle')
    k = seg(u, 0, .35)
    text(c, 'STEP 2: SPLIT AT RANDOM', W / 2, 330, fit(c, 'STEP 2: SPLIT AT RANDOM', 80, 900), CREAM, k, outline=12, sc=.7 + .3 * back(k))
    cx, cy, R = 540, 800, 300
    sp = ease(seg(u, ts - .1, ts + 1.1))
    cell(c, cx, cy, R, k)
    if sp > .05:                                                 # pinching: two daughter outlines appear
        for s in (-1, 1): cell(c, cx + s * 160, cy, 175, sp * .7)
    left = [MOM_CH[0], DAD_CH[1], MOM_CH[2]]; right = [DAD_CH[0], MOM_CH[1], DAD_CH[2]]
    for i in range(3):
        yy = cy - 150 + i * 150; L = 150 * LEN[i]; w = 20
        flip = i == 1
        xl = cx - 45 - sp * 135; xr = cx + 45 + sp * 135
        kf = back(seg(u, tr - .5 + .1 * i, tr + .1 * i))
        if flip and kf < 1:                                       # pair 2 visibly flips: random orientation
            ang = math.pi * clamp(kf); ox = 45 * math.cos(ang)
            chromosome(c, cx - ox, yy, L, MOM_CH[1] if kf < .5 else DAD_CH[1], k, w, 0.)
            chromosome(c, cx + ox, yy, L, DAD_CH[1] if kf < .5 else MOM_CH[1], k, w, 0.)
            continue
        chromosome(c, xl, yy, L, left[i], k, w, -.1 * sp)
        chromosome(c, xr, yy, L, right[i], k, w, .1 * sp)
    kr = seg(u, tr - .3, tr + .1)
    label(c, 'each pair flips a coin', W / 2, 440, SOFT, kr * (1 - seg(u, tsh - .4, tsh)), 38)
    kk = seg(u, tsh - .3, tsh + .2)
    label(c, 'INDEPENDENT ASSORTMENT', W / 2, 440, GOLD, kk, 40)
    label(c, 'its own shuffle', W / 2, 1160, SOFT, kk, 36)

def sc_four(c, u, D, b, T):
    tt, tf = wt(b, 'divisions'), wt(b, 'different')
    k = seg(u, 0, .35)
    kd = seg(u, tf - .3, tf + .2)
    text(c, 'FOUR DIFFERENT CELLS', W / 2, 340, fit(c, 'FOUR DIFFERENT CELLS', 84, 900), GOLD, kd, outline=12, sc=.6 + .4 * back(kd))
    text(c, 'TWO DIVISIONS', W / 2, 340, 84, CREAM, k * (1 - seg(u, tf - .65, tf - .35)), outline=12)
    tree(c, 540, 520, T, seg(u, 0, max(.6, tt + .6)), 1., kd, seg(u, tt - .2, tt + .3))
    if kd > 0:
        for j, x in enumerate([195, 425, 655, 885]): check(c, x, 1085, .8, GREEN_OK, clamp(kd * 2 - j * .25))

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 680); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -320, 960, 640, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "THAT'S", 0, -205, 58, SOFT, clamp(k * 2), spacing=3)
    text(c, 'GENETIC', 0, -95, 116, GOLD, clamp(k * 2), spacing=2)
    text(c, 'VARIATION', 0, 20, 116, GOLD, clamp(k * 2), spacing=2)
    k1 = seg(u, .3, .65); k2 = seg(u, .55, .9)
    chromosome(c, -330, 140, 70, MOM_CH[0], k1, 12, 0.); text(c, 'crossing over', 40, 152, fit(c, 'crossing over', 46, 640, 'xbold'), CREAM, k1, 'xbold')
    chromosome(c, -330, 236, 70, DAD_CH[2], k2, 12, 0.); text(c, 'independent assortment', 40, 248, fit(c, 'independent assortment', 46, 640, 'xbold'), CREAM, k2, 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 680 + math.sin(ang) * rr * .66, 5, (GOLD, MOM, DAD)[i % 3], a)

MITO = [[('m', 'm')], [('d', 'd')]]
def rule_diagram(c, cx, cy, T, a=1., kA=1., kB=1., sc=1.):
    """left: mitosis, 1 cell -> 2 identical cells. right: meiosis, 1 cell -> 4 different cells"""
    lx, rx = cx - 215 * sc, cx + 215 * sc
    text(c, 'MITOSIS', lx, cy - 150 * sc, 34 * sc, SOFT, a * kA, 'black', spacing=2)
    text(c, 'MEIOSIS', rx, cy - 150 * sc, 34 * sc, GOLD, a * kB, 'black', spacing=2)
    def mini(x, y, r, sets, al):
        cell(c, x, y, r, al)
        for i, s in enumerate(sets):
            chromosome(c, x + (i - (len(sets) - 1) / 2) * r * .55, y, r * .9, [s], al, max(5, r * .15), 0., False)
    mini(lx, cy - 60 * sc, 48 * sc, [('m', 'm'), ('d', 'd')], a * kA)
    for s in (-1, 1):
        arrow(c, lx + s * 20 * sc, cy - 8 * sc, lx + s * 75 * sc, cy + 45 * sc, SOFT, 5 * sc, a * kA, 14 * sc)
        mini(lx + s * 95 * sc, cy + 95 * sc, 46 * sc, [('m', 'm'), ('d', 'd')], a * kA)
    text(c, '=', lx, cy + 112 * sc, 56 * sc, GREEN_OK, a * kA, 'black')
    mini(rx, cy - 60 * sc, 48 * sc, [('m', 'm'), ('d', 'd')], a * kB)
    sets4 = [[('m', 'm')], [('d', 'd')], [('m', 'd')], [('d', 'm')]]
    for j in range(4):
        x = rx + (j - 1.5) * 72 * sc
        arrow(c, rx + (x - rx) * .15, cy - 8 * sc, x, cy + 52 * sc, SOFT, 4 * sc, a * kB, 12 * sc)
        mini(x, cy + 95 * sc, 32 * sc, sets4[j], a * kB)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4); a = clamp(k * 1.5)
    tm, tme = wt(b, 'mitosis'), wt(b, 'meiosis')
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 380, 900, 760, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 380, 38, GOLD, INK, a)
    kA = seg(u, tm - .3, tm + .2); kB = seg(u, tme - .3, tme + .2)
    text(c, 'Mitosis: 2 identical cells', W / 2, 505, fit(c, 'Mitosis: 2 identical cells', 60, 820), CREAM, kA, 'black', sc=.7 + .3 * back(kA))
    text(c, 'Meiosis: 4 unique cells', W / 2, 590, fit(c, 'Meiosis: 4 unique cells', 60, 820), GOLD, kB, 'black', sc=.7 + .3 * back(kB))
    rule_diagram(c, W / 2, 880, T, a, kA, kB, 1.05)
    c.restore()

def sc_callback(c, u, D, b, T):
    th, ts, tu = wt(b, 'halve'), wt(b, 'shuffle'), wt(b, 'unique')
    k = seg(u, 0, .4)
    kh = seg(u, th - .2, th + .2); ks = seg(u, ts - .3, ts + .1)
    text(c, 'HALVE,', W / 2, 330, 92, CREAM, kh, outline=12, sc=.6 + .4 * back(kh))
    text(c, 'THEN SHUFFLE', W / 2, 430, 92, GOLD, ks, outline=12, sc=.6 + .4 * back(ks))
    tree(c, 540, 600, T, 1., 1., seg(u, tu - .3, tu + .3), 0., k)
    ku = seg(u, tu - .3, tu + .2)
    label(c, 'every sex cell: one of a kind', W / 2, 1165, GOLD, ku, 36)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 270, 880, 600, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 270, 36, GOLD, INK, a)
    text(c, 'Mitosis: 2 identical cells', W / 2, 375, fit(c, 'Mitosis: 2 identical cells', 56, 800), CREAM, a, 'black')
    text(c, 'Meiosis: 4 unique cells', W / 2, 448, fit(c, 'Meiosis: 4 unique cells', 56, 800), GOLD, a, 'black')
    rule_diagram(c, W / 2, 680, b['t0'] + 1.3 if u > 1.3 else T, a, 1., 1., .95)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 985, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next bio exam', W / 2, 1070, fit(c, 'for your next bio exam', 56, 860, 'xbold'), light(DAD, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free biology questions → link in bio'
    text(c, hub, W / 2, 1165, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'pair': sc_pair, 'cross': sc_cross,
          'assort': sc_assort, 'four': sc_four, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .05, 'big': .3, 'answer': .3, 'hook2': .1, 'pair': .25, 'cross': .35, 'assort': .35, 'four': .3, 'title': .45, 'rule': .2, 'callback': .25, 'cta': 1.3}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'answer': GOLD, 'hook2': GOLD, 'pair': MOM, 'cross': GOLD, 'assort': DAD, 'four': TEAL, 'title': GOLD, 'rule': SKYBLUE, 'callback': GOLD, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'answer': 0.0, 'hook2': 0.0, 'pair': 0.0, 'cross': 0.0, 'assort': 0.0, 'four': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}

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
EMPH = {'meiosis', 'mitosis', 'mix', 'copies', 'half', 'chromosomes', 'different', 'siblings', 'exam', 'pair', 'parent', 'swap', 'crossing', 'random', 'shuffle', 'four', 'identical', 'unique', 'halve', 'sperm', 'eggs'}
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
