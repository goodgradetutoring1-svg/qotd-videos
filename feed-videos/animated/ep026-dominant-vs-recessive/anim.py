"""Episode 026 — Dominant vs recessive alleles: dominant doesn't mean common (AP Bio Unit 5; format B, misconception-first; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
Usage: python3 anim.py stills | frame <beat> <u> | render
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
BCOL = [TEAL, GOLD, (0.66, 0.42, 0.93)]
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

def xmark(c, x, y, s, a):
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for colr, wd in ((tint(RED, .45), 17 * s), (RED, 12 * s)):
        c.set_source_rgba(*colr, a); c.set_line_width(wd)
        c.move_to(x - 22 * s, y - 22 * s); c.line_to(x + 22 * s, y + 22 * s); c.move_to(x + 22 * s, y - 22 * s); c.line_to(x - 22 * s, y + 22 * s); c.stroke()
    c.restore()

def strike(c, x0, x1, y, k, a=1.):
    if k <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, .95 * a); c.set_line_width(12)
    c.move_to(x0, y); c.line_to(lerp(x0, x1, eout(k)), y - 6 * eout(k)); c.stroke(); c.restore()

def option(c, s, x, y, col, a=1., sc=1.):
    pill(c, s, x, y, 42, col, INK, a, sc, 'black', 34)

def ring(c, x, y, r, frac, num, a):
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(*CARD, .9 * a); c.fill()
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .12 * a); c.set_line_width(12); c.stroke()
    if frac > 0:
        c.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac); c.set_source_rgba(*GOLD, a); c.set_line_width(12); c.stroke()
    c.restore()
    text(c, str(num), x, y + 30, 84, CREAM, a, 'black')

def dashed(c, x0, y0, x1, y1, col, a, wd=5, dash=(18, 12)):
    if a <= .01: return
    c.save(); c.set_dash(list(dash)); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*col, a); c.set_line_width(wd)
    c.move_to(x0, y0); c.line_to(x1, y1); c.stroke(); c.restore()

# ================================================================ EPISODE 026 — Dominant vs recessive alleles (format B, misconception-first). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
DOM_C, DOM_D = GOLD, GOLD_D                                   # dominant allele bead: gold
REC_C, REC_D = (0.42, 0.70, 1.0), (0.16, 0.33, 0.62)          # recessive allele bead: sky blue
PURP, PURP_D = (0.66, 0.42, 0.93), (0.33, 0.17, 0.56)         # dominant trait: purple flower
WHT, WHT_D = (0.97, 0.96, 0.99), (0.60, 0.61, 0.72)           # recessive trait: white flower
LEAF, LEAF_D = (0.36, 0.72, 0.42), (0.14, 0.38, 0.20)
CHR, CHR_D = (0.56, 0.61, 0.76), (0.25, 0.29, 0.42)           # chromosome rods: slate
AP_LABEL = 'AP BIO · UNIT 5'

def allele(c, x, y, r, ch, a=1., sc=1., glow=0.):
    """an allele drawn as a shaded bead with its letter (A gold = dominant, a blue = recessive)"""
    if a <= .01 or sc <= .01: return
    col, dk = (DOM_C, DOM_D) if ch == 'A' else (REC_C, REC_D)
    c.save(); c.translate(x, y); c.scale(sc, sc)
    if glow > .01:
        g = cairo.RadialGradient(0, 0, r * .6, 0, 0, r * 2.6); g.add_color_stop_rgba(0, *col, .55 * glow * a); g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g); c.arc(0, 0, r * 2.6, 0, 2 * math.pi); c.fill()
    c.push_group()
    contact(c, 0, r * .95, r * 1.8, .35)
    sphere(c, 0, 0, r, col, dk, 1)
    text(c, ch, 0, r * .37, r * 1.08, INK, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def chromo(c, x, y, h, ch, a=1., glow=0.):
    """one chromosome rod (centromere pinch, bands) carrying one allele bead on its lower arm"""
    if a <= .01: return
    w = 50
    c.save(); c.push_group()
    soft_shadow(c, x - w / 2, y - h / 2, w, h, w / 2, a=.4, spread=10, dy=6)
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0)
    g.add_color_stop_rgb(0, *light(CHR, .25)); g.add_color_stop_rgb(.45, *CHR); g.add_color_stop_rgb(1, *CHR_D)
    yc = y - h * .18                                                   # centromere
    c.new_path()
    rrect(c, x - w / 2, y - h / 2, w, yc - (y - h / 2) + 6, w / 2); rrect(c, x - w / 2, yc - 6, w, y + h / 2 - yc + 6, w / 2)
    c.set_source(g); c.fill()
    c.set_source_rgba(*CHR_D, 1)                                       # pinch
    for s in (-1, 1):
        c.move_to(x + s * w / 2, yc - 14); c.curve_to(x + s * w * .18, yc - 4, x + s * w * .18, yc + 4, x + s * w / 2, yc + 14); c.close_path(); c.fill()
    c.set_source_rgba(*CHR_D, .55)                                     # bands
    for f in (-.38, -.28, .05, .42):
        c.rectangle(x - w / 2 + 4, y + h * f, w - 8, 6); c.fill()
    rrect(c, x - w / 2 + 7, y - h / 2 + 8, 10, h * .22, 5); c.set_source_rgba(1, 1, 1, .25); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    allele(c, x, y + h * .22, 31, ch, a, 1, glow)

def genotype(c, x, y, g, a=1., sc=1., glow=(0., 0.)):
    """a homologous pair: two chromosome rods side by side, one allele each"""
    if a <= .01 or sc <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc)
    chromo(c, -40, 0, 210, g[0], a, glow[0]); chromo(c, 40, 0, 210, g[1], a, glow[1])
    c.restore()

def flower(c, x, y, s, dom, a=1., T=0., pop=1.):
    """a pea-style flower on a stem, base at (x, y). dom=True purple (dominant trait), False white (recessive)."""
    if a <= .01 or pop <= .01: return
    col, dk = (PURP, PURP_D) if dom else (WHT, WHT_D)
    sway = 8 * math.sin(T * 1.7 + x * .01)
    c.save(); c.translate(x, y); c.scale(s, s); c.push_group()
    contact(c, 0, 0, 120, .45)
    hx, hy = sway, -215 * pop
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for colr, wd in ((LEAF_D, 14), (LEAF, 9)):
        c.set_source_rgba(*colr, 1); c.set_line_width(wd); c.move_to(0, 0); c.curve_to(0, -80 * pop, hx, -140 * pop, hx, hy + 30); c.stroke()
    for sd in (-1, 1):                                                 # leaves
        c.save(); c.translate(sway * .3, -70 * pop); c.rotate(sd * .9); c.scale(1, .42)
        lg = cairo.LinearGradient(0, -40, 0, 40); lg.add_color_stop_rgb(0, *light(LEAF, .2)); lg.add_color_stop_rgb(1, *LEAF_D)
        c.arc(sd * 44, 0, 44, 0, 2 * math.pi); c.set_source(lg); c.fill_preserve(); c.set_source_rgba(*LEAF_D, 1); c.set_line_width(4); c.stroke(); c.restore()
    c.save(); c.translate(hx, hy); c.scale(pop, pop)
    for i in range(5):                                                 # petals
        ang = -math.pi / 2 + i * 2 * math.pi / 5 + .08 * math.sin(T * 2 + i)
        c.save(); c.rotate(ang); c.translate(46, 0); c.scale(1, .72)
        pg = cairo.RadialGradient(-20, -10, 4, 0, 0, 50); pg.add_color_stop_rgb(0, *light(col, .45)); pg.add_color_stop_rgb(.6, *col); pg.add_color_stop_rgb(1, *dk)
        c.arc(0, 0, 46, 0, 2 * math.pi); c.set_source(pg); c.fill_preserve(); c.set_source_rgba(*tint(dk, .85), 1); c.set_line_width(3.5); c.stroke(); c.restore()
    sphere(c, 0, 0, 22, GOLD, GOLD_D, 1)
    c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def column(c, x, gy, fy, g, a=1., sc=.62, fs=.78, T=0., glow=(0., 0.), arrow_a=1.):
    """genotype above, arrow down, the flower it makes below (the whole picture, one column)"""
    genotype(c, x, gy, g, a, sc, glow)
    arrow(c, x, gy + 210 * sc * .5 + 26, x, fy - 215 * fs - 70, SOFT, 6, a * arrow_a, 20)
    flower(c, x, fy, fs, 'A' in g, a, T)

def hl_box(c, x, y, w, h, col, k):
    if k <= .01: return
    c.save(); rrect(c, x, y, w, h, 30); c.set_source_rgba(*col, .10 * k); c.fill_preserve()
    c.set_source_rgba(*col, .9 * k); c.set_line_width(5); c.stroke(); c.restore()

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tn, te = wt(b, 'doesnt'), wt(b, 'enough')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'DOMINANT VS RECESSIVE', W / 2, 390, fit(c, 'DOMINANT VS RECESSIVE', 84, 900), GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = 'DOMINANT = COMMON'
    sz = fit(c, myth, 64, 860); ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 490, sz, CREAM, 1 - .45 * seg(u, te - .6, te), outline=12, sc=sc)
    wm = tw(c, myth, sz); strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 470, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 30, 424, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, te - .7, te - .1)
    text(c, 'ONE COPY IS ENOUGH', W / 2, 590, fit(c, 'ONE COPY IS ENOUGH', 76, 880), GOLD, kh, outline=12, sc=.6 + .4 * back(kh))
    kb = back(seg(u, -.25, .35)); a = clamp(kb * 1.5)
    genotype(c, 360, 860, 'Aa', a, .95 * (.85 + .15 * kb), (kh, 0))
    arrow(c, 470, 880, 600, 880, SOFT, 8, seg(u, te - .9, te - .4), 26)
    flower(c, 760, BENCH - 4, 1.05, True, a, T, .3 + .7 * back(seg(u, .1, .7)))

def sc_big(c, u, D, b, T):
    tt, ts = wt(b, 'two'), wt(b, 'shows')
    k = seg(u, 0, .45)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    kt = seg(u, tt - .3, tt + .2)
    text(c, 'TWO COPIES OF EVERY GENE', W / 2, 400, fit(c, 'TWO COPIES OF EVERY GENE', 68, 900), CREAM, kt, outline=12)
    kf = seg(u, ts - .6, ts)
    text(c, 'WHICH COPY SHOWS?', W / 2, 485, fit(c, 'WHICH COPY SHOWS?', 70, 880), GOLD, kf, outline=12, sc=.6 + .4 * back(kf))
    for i, (x, g) in enumerate(((210, 'AA'), (540, 'Aa'), (870, 'aa'))):
        ki = back(seg(u, .15 + .25 * i, .6 + .25 * i))
        hl = seg(u, ts - .3, ts + .2) if g == 'Aa' else 0
        if i == 1: hl_box(c, x - 150, 560, 300, 580, GOLD, hl)
        column(c, x, 700, BENCH - 6, g, clamp(ki * 1.4), .62 * (.85 + .15 * ki), .72, T, (hl, 0))
    label(c, 'ONE COPY IS ENOUGH', 540, 1172, GOLD, seg(u, ts - .3, ts + .2), 30)

def sc_answer(c, u, D, b, T):
    tr, th = wt(b, 'rare'), wt(b, 'huntingtons')
    k = seg(u, 0, .35)
    text(c, 'DOMINANT', W / 2, 345, 96, GOLD, k, outline=14, sc=.7 + .3 * back(k))
    kr = seg(u, tr - .35, tr + .15)
    text(c, 'CAN BE RARE', W / 2, 445, 86, CREAM, kr, outline=14, sc=.6 + .4 * back(kr))
    # a "gene pool" of 60 allele beads: almost all little a, one gold big A
    cols, rows = 10, 6; x0, y0, dx, dy = 135, 615, 90, 70
    for j in range(rows):
        for i in range(cols):
            kk = seg(u, .05 + .012 * (i + j * cols) * .5, .35 + .012 * (i + j * cols) * .5)
            dom = (i, j) == (6, 0)
            yy = y0 + j * dy + 4 * math.sin(T * 2.2 + i * .7 + j)
            allele(c, x0 + i * dx, yy, 27, 'A' if dom else 'a', kk, .6 + .4 * back(kk), 1.2 * kr if dom else 0)
    label(c, 'dominant allele', x0 + 6 * dx, y0 - 62, GOLD, kr, 30)
    kh = seg(u, th - .3, th + .3)
    card(c, 150, 1000, 780, 150, kh, CARD, GOLD, 30)
    text(c, "Huntington's disease", W / 2, 1062, fit(c, "Huntington's disease", 52, 720), CREAM, kh, 'black')
    text(c, 'dominant, and rare', W / 2, 1120, 40, GOLD, kh, 'xbold')

def sc_hook2(c, u, D, b, T):
    te, tg = wt(b, 'exam'), wt(b, 'generations')
    pill(c, 'ON THE AP BIO EXAM', W / 2, 300, 44, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tg - 1.1, tg - .5)
    text(c, 'HOW DO TRAITS', W / 2, 430, fit(c, 'HOW DO TRAITS', 92, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))
    text(c, 'SKIP GENERATIONS?', W / 2, 535, fit(c, 'SKIP GENERATIONS?', 96, 900), GOLD, kw, outline=14, sc=.6 + .4 * back(kw))
    for i, (x, dom) in enumerate(((210, False), (540, True), (870, False))):
        ki = seg(u, .1 + .3 * i, .5 + .3 * i)
        pill(c, f'GEN {i + 1}', x, 690, 32, SOFT, INK, ki)
        flower(c, x, BENCH - 6, .82, dom, ki, T, .3 + .7 * back(ki))
        if i < 2: arrow(c, x + 95, 930, x + 235, 930, SOFT, 6, seg(u, .4 + .3 * i, .7 + .3 * i), 20)
    kq = seg(u, tg, tg + .3)
    text(c, '?', 870, 850 + 10 * math.sin(T * 3), 96, GOLD, kq, 'black', outline=10, sc=.6 + .4 * back(kq))
    xmark(c, 540, 760, 1.0, 0)

def sc_alleles(c, u, D, b, T):
    """title card (no captions): the named concept, then A = dominant, a = recessive"""
    td, tr = wt(b, 'dominant'), wt(b, 'recessive')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 700); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 580); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 580, 0, 2 * math.pi); c.fill()
    card(c, -490, -380, 980, 760, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'MENDELIAN GENETICS', 0, -275, 50, SOFT, clamp(k * 2), spacing=3)
    text(c, 'DOMINANT VS', 0, -165, fit(c, 'DOMINANT VS', 104, 880), GOLD, clamp(k * 2), spacing=2)
    text(c, 'RECESSIVE ALLELES', 0, -55, fit(c, 'RECESSIVE ALLELES', 104, 900), GOLD, clamp(k * 2), spacing=2)
    k1 = seg(u, td - .5, td); k2 = seg(u, tr - .5, tr)
    allele(c, -300, 90, 58, 'A', k1, .6 + .4 * back(k1), .6 * k1)
    text(c, 'big A = dominant', 50, 112, fit(c, 'big A = dominant', 62, 600, 'xbold'), GOLD, k1, 'xbold')
    allele(c, -300, 250, 58, 'a', k2, .6 + .4 * back(k2), .6 * k2)
    text(c, 'little a = recessive', 50, 272, fit(c, 'little a = recessive', 62, 600, 'xbold'), light(REC_C, .3), k2, 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 700 + math.sin(ang) * rr * .7, 5, (GOLD, SKYBLUE, PURP)[i % 3], a)

def sc_parents(c, u, D, b, T):
    tc, td = wt(b, 'carry'), wt(b, 'dominant')
    k = seg(u, 0, .35)
    text(c, 'TWO PARENTS', W / 2, 335, 84, CREAM, k, outline=12, sc=.7 + .3 * back(k))
    kc = seg(u, tc - .2, tc + .3)
    text(c, 'Aa  ×  Aa', W / 2, 432, 76, GOLD, kc, outline=12, sc=.6 + .4 * back(kc))
    kd = seg(u, td - .5, td)
    for i, x in enumerate((300, 780)):
        ki = back(seg(u, .05 + .2 * i, .5 + .2 * i))
        hid = kd * (.6 + .4 * math.sin(T * 6) ** 2)
        column(c, x, 640, BENCH - 6, 'Aa', clamp(ki * 1.4), .78, .8, T, (0, hid))
        label(c, 'hidden', x + 115, 735, REC_C, kd, 30)
    label(c, 'BOTH LOOK DOMINANT', W / 2, 1172, PURP, kd, 32, CREAM)

def punnett(c, cx, cy, cell, a=1., kfill=1., khl=0., T=0.):
    """2x2 Punnett square for Aa x Aa, cells fill in order; the aa cell highlighted by khl"""
    if a <= .01: return
    x0, y0 = cx - 1.5 * cell, cy - 1.5 * cell
    card(c, x0 - 20, y0 - 20, 3 * cell + 40, 3 * cell + 40, a, CARD, light(CARD, .25), 30)
    for i, ch in enumerate('Aa'):
        allele(c, x0 + (1.5 + i) * cell, y0 + .5 * cell, 36, ch, a)              # top: gamete from parent 1
        allele(c, x0 + .5 * cell, y0 + (1.5 + i) * cell, 36, ch, a)              # side: gamete from parent 2
    order = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for n, (i, j) in enumerate(order):
        kk = seg(kfill, n / 4, (n + 1) / 4)
        if kk <= .01: continue
        g = ''.join(sorted('Aa'[j] + 'Aa'[i]))                                  # 'AA', 'Aa', 'aa'
        x, y = x0 + (1 + i) * cell, y0 + (1 + j) * cell
        dom = 'A' in g; col = PURP if dom else WHT
        c.save(); rrect(c, x + 8, y + 8, cell - 16, cell - 16, 22)
        c.set_source_rgba(*col, (.22 if dom else .30) * kk); c.fill(); c.restore()
        allele(c, x + cell * .32, y + cell * .5, 30, g[0], kk, .6 + .4 * back(kk))
        allele(c, x + cell * .68, y + cell * .5, 30, g[1], kk, .6 + .4 * back(kk))
        if g == 'aa' and khl > .01:
            c.save(); rrect(c, x + 4, y + 4, cell - 8, cell - 8, 24); c.set_source_rgba(*GOLD, khl); c.set_line_width(8); c.stroke(); c.restore()

def sc_cross(c, u, D, b, T):
    tf = wt(b, 'four')
    k = seg(u, 0, .35)
    text(c, 'PUNNETT SQUARE', W / 2, 330, 80, CREAM, k, outline=12, sc=.7 + .3 * back(k))
    text(c, 'Aa × Aa', W / 2, 410, 54, SOFT, k, 'xbold', outline=8)
    khl = seg(u, tf - .3, tf + .2)
    punnett(c, W / 2, 760, 205, k, seg(u, .25, tf - .2), khl * (.7 + .3 * math.sin(T * 6) ** 2), T)
    pill(c, '1 IN 4 GETS aa', W / 2, 1150, 44, GOLD, INK, khl, .6 + .4 * back(khl))

def sc_skip(c, u, D, b, T):
    tr, ts = wt(b, 'recessive'), wt(b, 'skipping')
    k = seg(u, 0, .35)
    ks = seg(u, ts - .3, ts + .3)
    text(c, 'SKIPPED A GENERATION', W / 2, 335, fit(c, 'SKIPPED A GENERATION', 80, 900), GOLD, ks, outline=12, sc=.6 + .4 * back(ks))
    for x in (330, 750):
        flower(c, x, 700, .62, True, k, T)
        label(c, 'Aa', x + 95, 600, PURP, k, 32, CREAM)
    kl = seg(u, .2, .6)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*SOFT, .8 * kl); c.set_line_width(6)
    c.move_to(330, 720); c.line_to(330, 760); c.line_to(750, 760); c.line_to(750, 720); c.stroke(); c.restore()
    arrow(c, 540, 760, 540, 860, SOFT, 6, kl, 20)
    kc = back(seg(u, .35, .85))
    flower(c, 540, BENCH - 6, .92, False, clamp(kc * 1.4), T, .3 + .7 * kc)
    label(c, 'aa', 690, 980, REC_C, seg(u, tr - .3, tr + .2), 36)
    text(c, 'recessive trait shows', W / 2, 430, fit(c, 'recessive trait shows', 56, 860, 'xbold'), CREAM, seg(u, tr - .3, tr + .2), 'xbold', outline=8)
    for i in range(10):
        ang = i * 2 * math.pi / 10 + T * .8; rr = 170 + 20 * math.sin(T * 3 + i)
        spark(c, 540 + math.cos(ang) * rr, 930 + math.sin(ang) * rr * .7, 5, (GOLD, WHT, SKYBLUE)[i % 3], .8 * ks * (.5 + .5 * math.sin(T * 5 + i)))

def rule_diagram(c, cx, cy, a=1., sc=1., T=0.):
    """small labelled diagram: AA, Aa -> purple (dominant shows); aa -> white (recessive needs two)"""
    c.save(); c.translate(cx, cy); c.scale(sc, sc)
    for x, g in ((-330, 'AA'), (0, 'Aa'), (330, 'aa')):
        column(c, x, -150, 260, g, a, .6, .68, T)
    c.restore()

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4); a = clamp(k * 1.5)
    to, tt = wt(b, 'one'), wt(b, 'two')
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 340, 900, 840, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 340, 38, GOLD, INK, a)
    kO = seg(u, to - .4, to + .1); kT = seg(u, tt - .4, tt + .1)
    text(c, 'Dominant: 1 copy shows', W / 2, 455, fit(c, 'Dominant: 1 copy shows', 62, 820), GOLD, max(a * .25, kO), 'black', sc=.8 + .2 * back(kO))
    text(c, 'Recessive: needs 2', W / 2, 540, fit(c, 'Recessive: needs 2', 62, 820), light(REC_C, .3), max(a * .25, kT), 'black', sc=.8 + .2 * back(kT))
    rule_diagram(c, W / 2, 840, a, .85, T)
    c.restore()

def sc_callback(c, u, D, b, T):
    tt, ts = wt(b, 'two'), wt(b, 'shows')
    k = seg(u, 0, .35)
    kt = seg(u, tt - .3, tt + .2)
    text(c, 'TWO COPIES', W / 2, 335, 90, CREAM, kt, outline=12, sc=.6 + .4 * back(kt))
    ks = seg(u, ts - .5, ts)
    text(c, 'DOMINANCE PICKS WHICH SHOWS', W / 2, 430, fit(c, 'DOMINANCE PICKS WHICH SHOWS', 60, 900), GOLD, ks, outline=12, sc=.6 + .4 * back(ks))
    for x, g in ((210, 'AA'), (540, 'Aa'), (870, 'aa')):
        gl = (ks * (.6 + .4 * math.sin(T * 5) ** 2),) * 2
        if g == 'Aa': gl = (gl[0], 0)
        column(c, x, 680, BENCH - 6, g, k, .62, .72, T, gl)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 250, 880, 640, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, 'Dominant: 1 copy shows', W / 2, 355, fit(c, 'Dominant: 1 copy shows', 58, 800), GOLD, a, 'black')
    text(c, 'Recessive: needs 2', W / 2, 430, fit(c, 'Recessive: needs 2', 58, 800), light(REC_C, .3), a, 'black')
    rule_diagram(c, W / 2, 640, a, .7, T)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1000, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next bio exam', W / 2, 1085, fit(c, 'for your next bio exam', 56, 860, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free biology questions → link in bio'
    text(c, hub, W / 2, 1180, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'alleles': sc_alleles, 'parents': sc_parents,
          'cross': sc_cross, 'skip': sc_skip, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': 0, 'big': .2, 'answer': .3, 'hook2': .2, 'alleles': .5, 'parents': .3, 'cross': .5, 'skip': .3, 'rule': .4, 'callback': .3, 'cta': 1.3}
NOCAP = {'alleles', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'answer': GOLD, 'hook2': GOLD, 'alleles': GOLD, 'parents': PURP, 'cross': TEAL, 'skip': SKYBLUE, 'rule': GOLD, 'callback': TEAL, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'answer': 0.0, 'hook2': 0.0, 'alleles': 0.0, 'parents': 0.0, 'cross': 0.0, 'skip': 0.0, 'rule': 0.0, 'callback': 0.0}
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
EMPH = {'dominant', 'recessive', 'common', 'copy', 'copies', 'enough', 'gene', 'rare', 'exam', 'skip', 'generations', 'generation', 'parents', 'four', 'shows', 'bio', 'huntingtons'}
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
