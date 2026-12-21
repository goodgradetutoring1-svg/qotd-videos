"""Episode 027 — How a battery works: galvanic cells (AP Chem Unit 9; format A, explainer; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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
BCOL = [TEAL, GOLD, (0.42, 0.70, 1.0)]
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

# ================================================================ EPISODE 027 — How a battery works: galvanic cells (format A, explainer). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
ZN, ZN_D = (0.68, 0.74, 0.86), (0.30, 0.35, 0.48)             # zinc: cool silver
CU, CU_D = (0.95, 0.58, 0.36), (0.52, 0.24, 0.12)             # copper: warm orange
EL, EL_D = (1.0, 0.86, 0.36), (0.66, 0.46, 0.10)              # electron: yellow
LIQ_Z, LIQ_C = (0.52, 0.66, 0.80), (0.22, 0.52, 0.95)         # ZnSO4 (clear) and CuSO4 (blue) solutions
AN, CA = (0.52, 0.80, 0.98), (1.0, 0.62, 0.42)                # label colours: anode icy blue, cathode copper
AP_LABEL = 'AP CHEM · UNIT 9'

def electron(c, x, y, r=17, a=1.):
    if a <= .01: return
    g = cairo.RadialGradient(x, y, r * .5, x, y, r * 2.4); g.add_color_stop_rgba(0, *EL, .5 * a); g.add_color_stop_rgba(1, *EL, 0)
    c.set_source(g); c.arc(x, y, r * 2.4, 0, 2 * math.pi); c.fill()
    sphere(c, x, y, r, EL, EL_D, a)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK, a); c.set_line_width(r * .3)
    c.move_to(x - r * .42, y); c.line_to(x + r * .42, y); c.stroke(); c.restore()

def ion(c, x, y, s, col, dk, r=30, a=1., sc=1., size=None):
    if a <= .01 or sc <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc)
    sphere(c, 0, 0, r, col, dk, a); sz = size or r * .72; text(c, s, 0, sz * .36, sz, INK, a, 'black'); c.restore()

def along(pts, k):
    """point at fraction k of a polyline"""
    ds = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; d = clamp(k) * sum(ds)
    for i, q in enumerate(ds):
        if d <= q or i == len(ds) - 1:
            t = d / q; return lerp(pts[i][0], pts[i + 1][0], t), lerp(pts[i][1], pts[i + 1][1], t)
        d -= q

def poly(c, pts, col, wd, a=1.):
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for colr, w in ((tint(col, .4), wd + 7), (col, wd), (light(col, .5), wd * .28)):
        c.set_source_rgba(*colr, a); c.set_line_width(w); c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.stroke()
    c.restore()

def bulb(c, x, y, r, on, a=1., T=0.):
    """bulb standing on the wire; (x, y) = bottom of its base"""
    if a <= .01: return
    cy = y - r * 1.75; fl = on * (.93 + .07 * math.sin(T * 9))
    if fl > .01:
        g = cairo.RadialGradient(x, cy, r * .4, x, cy, r * 3.1); g.add_color_stop_rgba(0, 1, .86, .42, .62 * fl * a); g.add_color_stop_rgba(1, 1, .80, .3, 0)
        c.set_source(g); c.arc(x, cy, r * 3.1, 0, 2 * math.pi); c.fill()
    c.save(); c.push_group()
    rrect(c, x - r * .42, y - r * .85, r * .84, r * .85, r * .14)
    g = cairo.LinearGradient(x - r * .42, 0, x + r * .42, 0); g.add_color_stop_rgb(0, .82, .85, .9); g.add_color_stop_rgb(1, .36, .40, .48); c.set_source(g); c.fill()
    c.set_source_rgba(.2, .23, .3, .8); c.set_line_width(max(2, r * .07))
    for i in range(3): c.move_to(x - r * .42, y - r * (.2 + .22 * i)); c.line_to(x + r * .42, y - r * (.2 + .22 * i))
    c.stroke()
    c.arc(x, cy, r, 0, 2 * math.pi)
    off, onc = (.40, .46, .58), (1, .88, .48)
    g = cairo.RadialGradient(x - r * .3, cy - r * .35, r * .1, x, cy, r * 1.05); m = mix(off, onc, fl)
    g.add_color_stop_rgba(0, *light(m, .6), .95); g.add_color_stop_rgba(1, *m, .85); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*tint(m, .55), 1); c.set_line_width(max(2, r * .08)); c.stroke()
    c.set_line_width(max(2, r * .09)); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(*mix((.2, .22, .3), (.85, .40, .05), fl))
    c.move_to(x - r * .22, cy + r * .85); c.line_to(x - r * .36, cy); c.line_to(x - r * .12, cy + r * .2); c.line_to(x + r * .12, cy); c.line_to(x + r * .36, cy + r * .2); c.line_to(x + r * .22, cy + r * .85); c.stroke()
    c.set_source_rgba(1, 1, 1, .6); c.save(); c.translate(x - r * .42, cy - r * .45); c.rotate(-.7); c.scale(1, .5); c.arc(0, 0, r * .22, 0, 2 * math.pi); c.restore(); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def slab(c, x, y, w, h, col, dk, sym=None, a=1., hl=0., T=0.):
    """metal electrode strip, x = centre, y = top"""
    if hl > .01:
        c.save(); c.translate(x, y + h / 2); c.scale(1, 1.7); g = cairo.RadialGradient(0, 0, 10, 0, 0, w * 1.7)
        g.add_color_stop_rgba(0, *light(col, .3), .55 * hl); g.add_color_stop_rgba(1, *col, 0); c.set_source(g); c.arc(0, 0, w * 1.7, 0, 2 * math.pi); c.fill(); c.restore()
    c.save(); c.push_group()
    rrect(c, x - w / 2, y, w, h, 12)
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0); g.add_color_stop_rgb(0, *light(col, .35)); g.add_color_stop_rgb(.35, *col); g.add_color_stop_rgb(1, *dk)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(dk, .8)); c.set_line_width(4); c.stroke()
    rrect(c, x - w / 2 + 9, y + 12, 9, h - 24, 4); c.set_source_rgba(1, 1, 1, .35); c.fill()
    if sym: text(c, sym, x + 3, y + 62, w * .56, INK, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def beaker(c, cx, w, y0, y1, liq, a=1., level=.80):
    x0, x1 = cx - w / 2, cx + w / 2; ly = y1 - (y1 - y0) * level
    c.save(); c.push_group()
    contact(c, cx, y1 + 6, w * 1.25, .55)
    g = cairo.LinearGradient(0, ly, 0, y1); g.add_color_stop_rgba(0, *light(liq, .15), .50); g.add_color_stop_rgba(1, *tint(liq, .6), .80)
    rrect(c, x0 + 7, ly, w - 14, y1 - ly - 7, 26); c.set_source(g); c.fill()
    c.save(); c.translate(cx, ly); c.scale(w / 2 - 7, 11); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgba(*light(liq, .5), .55); c.fill()
    c.new_path(); c.move_to(x0 - 12, y0); c.line_to(x0, y0 + 14); c.line_to(x0, y1 - 32); c.curve_to(x0, y1, x0, y1, x0 + 32, y1)
    c.line_to(x1 - 32, y1); c.curve_to(x1, y1, x1, y1, x1, y1 - 32); c.line_to(x1, y0 + 14); c.line_to(x1 + 12, y0)
    c.set_source_rgba(.85, .92, 1, .85); c.set_line_width(7); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.rectangle(x0 + 14, y0 + 40, 11, (y1 - y0) * .6); c.set_source_rgba(1, 1, 1, .15); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

ZX, CX_, YB = 222, 858, 1118                                  # electrode centres, bench line
WIRE = [(ZX, 742), (ZX, 668), (CX_, 668), (CX_, 742)]
def cell(c, T, a=1., run=1., bridge=1., hl='', k=1., lab=1., ions=True, eq=False):
    """the whole galvanic cell: Zn strip | salt bridge | Cu strip, wire + bulb on top. hl in {'zn','cu','wire','bridge'} fades the rest by k."""
    if a <= .01: return
    dim = lambda part: a * (1 if not hl or part in hl.split() else 1 - .62 * k)
    # beakers + strips
    slab(c, ZX, 738, 84, 330, ZN, ZN_D, 'Zn', dim('zn'), k if 'zn' in hl else 0, T)
    slab(c, CX_, 738, 84, 330, CU, CU_D, 'Cu', dim('cu'), k if 'cu' in hl else 0, T)
    beaker(c, 300, 320, 830, YB, LIQ_Z, dim('zn')); beaker(c, 780, 320, 830, YB, LIQ_C, dim('cu'))
    if bridge > .01:                                           # salt bridge: inverted U
        ba = dim('bridge') * bridge; pts = [(400, 1020), (400, 830)]
        c.save(); c.push_group(); c.set_line_cap(cairo.LINE_CAP_BUTT)
        if 'bridge' in hl: 
            c.set_source_rgba(*GREEN_OK, .20 * k); c.set_line_width(92); c.move_to(400, 1020); c.line_to(400, 840); c.curve_to(400, 760, 680, 760, 680, 840); c.line_to(680, 1020); c.stroke()
        for col, wd in (((.30, .36, .46), 60), ((.80, .88, .86), 50), ((.60, .74, .70), 32)):
            c.set_source_rgba(*col, 1); c.set_line_width(wd); c.move_to(400, 1020); c.line_to(400, 840); c.curve_to(400, 760, 680, 760, 680, 840); c.line_to(680, 1020); c.stroke()
        c.pop_group_to_source(); c.paint_with_alpha(.88 * ba); c.restore()
    # wire, electrons, bulb
    wa = dim('wire'); poly(c, WIRE, (.62, .66, .76), 9, wa)
    if run > .01:
        for i in range(9):
            q = (T * .16 + i / 9) % 1; x, y = along(WIRE, q)
            electron(c, x, y, 16, wa * run * seg(q, 0, .05) * (1 - seg(q, .95, 1)))
    bulb(c, 540, 664, 44, run, wa, T)
    if ions and run > .01:
        for i in range(2):                                     # Zn2+ leaves the strip, Cu2+ lands on the strip
            q = (T * .33 + i / 2) % 1; f = seg(q, 0, .2) * (1 - seg(q, .8, 1))
            ion(c, lerp(ZX + 48, ZX + 112, eout(q)), 935 + 88 * i + 8 * math.sin(T * 2 + i), 'Zn²⁺', ZN, ZN_D, 27, dim('zn') * run * f, .7 + .3 * seg(q, 0, .3))
            ion(c, lerp(CX_ - 116, CX_ - 46, ease(q)), 935 + 88 * i + 8 * math.sin(T * 2 + i), 'Cu²⁺', (.55, .77, 1.0), (.14, .32, .66), 27, dim('cu') * run * f, 1)
    if lab > .01:
        label(c, 'ANODE', 232, 1172, AN, lab, 32); label(c, 'CATHODE', 848, 1172, CA, lab, 32)

def aa(c, cx, cy, w, h, a=1., cut=0., T=0., left=None, right=None, split=0.):
    """a household battery lying on its side. cut opens a window on the chemicals; split colours the two halves and slides them apart."""
    if a <= .01: return
    c.save(); c.translate(cx, cy); c.push_group()
    x0, y0 = -w / 2, -h / 2; g2 = 22 * split
    soft_shadow(c, x0, y0, w, h, 40, a=.5, spread=26, dy=24)
    rrect(c, w / 2 - 14 + g2, -h * .19, 52, h * .38, 12); g = cairo.LinearGradient(0, -h * .19, 0, h * .19)
    g.add_color_stop_rgb(0, .92, .94, .97); g.add_color_stop_rgb(1, .45, .49, .57); c.set_source(g); c.fill()     # + terminal nub
    for side in (0, 1):
        c.save(); c.translate(g2 * (1 if side else -1), 0)
        if side: c.rectangle(0, y0 - 40, w, h + 80)
        else: c.rectangle(-w, y0 - 40, w, h + 80)
        c.clip()
        rrect(c, x0, y0, w, h, 40)
        base = (left, right)[side] if left else ((.20, .27, .40), GOLD)[1 if side else 0]
        if not left: base = (.17, .22, .33)
        g = cairo.LinearGradient(0, y0, 0, -y0); g.add_color_stop_rgb(0, *light(base, .18)); g.add_color_stop_rgb(.28, *light(base, .30)); g.add_color_stop_rgb(.55, *base); g.add_color_stop_rgb(1, *tint(base, .5))
        c.set_source(g); c.fill()
        if not left and side:                                  # gold cap end
            c.rectangle(w * .24, y0, w, h); c.clip(); rrect(c, x0, y0, w, h, 40)
            g = cairo.LinearGradient(0, y0, 0, -y0); g.add_color_stop_rgb(0, *light(GOLD, .15)); g.add_color_stop_rgb(.28, *light(GOLD, .4)); g.add_color_stop_rgb(1, *tint(GOLD_D, .8)); c.set_source(g); c.fill()
        c.restore()
    if not split:
        rrect(c, x0, y0, w, h, 40); c.set_source_rgba(.04, .06, .10, 1); c.set_line_width(5); c.stroke()
    if not left: text(c, '+', w * .37, 30, 84, INK, 1, 'black')
    c.save(); rrect(c, x0 + 26, y0 + 20, w - 52, 16, 8); c.set_source_rgba(1, 1, 1, .28); c.fill(); c.restore()
    if cut > .01:                                              # window onto the chemicals inside
        ww = (w * .62) * eout(cut); wx = x0 + 34; wh = h - 88
        c.save(); rrect(c, wx, -wh / 2, ww, wh, 26); c.clip()
        g = cairo.LinearGradient(wx, 0, wx + w * .62, 0); g.add_color_stop_rgb(0, *tint(ZN_D, .9)); g.add_color_stop_rgb(.5, *tint(LIQ_C, .45)); g.add_color_stop_rgb(1, *tint(CU_D, .95))
        c.set_source(g); c.paint()
        for i in range(14):
            fx = wx + w * .62 * ((i % 7) + .5) / 7 + 9 * math.sin(T * 3 + i * 1.7); fy = (-1 if i < 7 else 1) * wh * .22 + 9 * math.cos(T * 2.6 + i)
            col, dk = (ZN, ZN_D) if (i % 7) < 3 else (CU, CU_D) if (i % 7) > 3 else (SKYBLUE, (.16, .33, .62))
            sphere(c, fx, fy, 23, col, dk, 1)
        c.restore(); rrect(c, wx, -wh / 2, ww, wh, 26); c.set_source_rgba(*GOLD, 1); c.set_line_width(6); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def head(c, s, y, size, col, k, maxw=900):
    text(c, s, W / 2, y, fit(c, s, size, maxw), col, k, outline=12, sc=.65 + .35 * back(k))

# ---------------------------------------------------------------- scenes
def loop(c, T, x0, x1, yt, yb, a, n=13, run=1., b0=0, b1=0):
    pts = [(x0 + b0, yb), (x0, yb), (x0, yt), (x1, yt), (x1, yb), (x1 - b1, yb)]
    poly(c, pts, (.62, .66, .76), 9, a)
    for i in range(n):
        q = (T * .17 + i / n) % 1; x, y = along(pts, q); electron(c, x, y, 16, a * run * seg(q, 0, .04) * (1 - seg(q, .96, 1)))

def sc_hook(c, u, D, b, T):
    tn, ts = wt(b, 'doesnt'), wt(b, 'stores')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'HOW A BATTERY WORKS', W / 2, 390, fit(c, 'HOW A BATTERY WORKS', 88, 900), GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = 'STORES ELECTRICITY'; sz = fit(c, myth, 64, 860); ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 490, sz, CREAM, 1 - .45 * seg(u, ts - .3, ts), outline=12, sc=sc)
    wm = tw(c, myth, sz); strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 470, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 30, 424, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, ts - .15, ts + .35)
    text(c, 'STORES CHEMICAL ENERGY', W / 2, 590, fit(c, 'STORES CHEMICAL ENERGY', 72, 880), GOLD, kh, outline=12, sc=.6 + .4 * back(kh))
    kb = back(seg(u, -.3, .35)); a = clamp(kb * 1.5)
    loop(c, T + .3, 160, 935, 800, 1000, a, b0=90, b1=60)
    bulb(c, 540, 796, 46, 1, a, T)
    aa(c, 540, 1000, 600 * (.9 + .1 * kb), 220, a, kh, T)

def sc_big(c, u, D, b, T):
    tr, te, tc = wt(b, 'reaction'), wt(b, 'electrons'), wt(b, 'circuit')
    k = seg(u, 0, .45)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    parts = [('REACTION', tr, CA), ('ELECTRONS', te, EL), ('CIRCUIT', tc, SKYBLUE)]
    xs = (215, 540, 850)
    for i, (s, t0, col) in enumerate(parts):
        ki = seg(u, t0 - .25, t0 + .2)
        if i: arrow(c, (324, 661)[i - 1], 420, (398, 738)[i - 1], 420, SOFT, 7, ki, 20)
        pill(c, s, xs[i], 420, 33, col, INK, ki, .6 + .4 * back(ki), 'black', 20)
    c.save(); c.translate(540, 900); s = .92 + .08 * back(k); c.scale(s, s); c.translate(-540, -900)
    cell(c, T, k, max(.0, seg(u, te - .5, te)), lab=0)
    c.restore()

def sc_answer(c, u, D, b, T):
    tg, tt = wt(b, 'gives'), wt(b, 'takes')
    k1, k2 = seg(u, tg - .3, tg + .15), seg(u, tt - .4, tt + .05)
    head(c, 'GIVES UP ELECTRONS', 345, 78, AN, k1); head(c, 'TAKES ELECTRONS', 445, 78, CA, k2)
    yy = 860
    for x, col, dk, nm, kk in ((270, ZN, ZN_D, 'zinc metal', k1), (810, CU, CU_D, 'copper side', 1)):
        kx = back(seg(u, 0, .45)); 
        card(c, x - 170, 640, 340, 460, clamp(kx * 1.4), CARD, light(col, .1), 40)
        for r in range(4):
            for q in range(4):
                sphere(c, x - 102 + 68 * q, 735 + 68 * r + 3 * math.sin(T * 3 + q + r), 32, col, dk, clamp(kx * 1.4))
        text(c, nm, x, 1062, 46, light(col, .3), clamp(kx * 1.4), 'xbold')
    n = 6; ke = seg(u, tg - .2, tg + .2)
    for i in range(n):
        q = (T * .55 + i / n) % 1; x = lerp(400, 680, q); y = yy - 120 * math.sin(math.pi * q) + (i % 2) * 90 - 20
        electron(c, x, y, 24, ke * seg(q, 0, .15) * (1 - seg(q, .85, 1)))
    arrow(c, 462, 1000, 622, 1000, EL, 11, seg(u, tg, tg + .4))

def sc_hook2(c, u, D, b, T):
    te, tw_ = wt(b, 'exam'), wt(b, 'which')
    pill(c, 'ON THE AP CHEM EXAM', W / 2, 300, 44, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tw_ - .15, tw_ + .3)
    head(c, 'WHICH SIDE IS WHICH?', 430, 88, GOLD, kw)
    cell(c, T, seg(u, 0, .4), 1, lab=0)
    for i, x in enumerate((232, 848)):
        kq = seg(u, tw_ + .15 * i, tw_ + .35 + .15 * i)
        pill(c, 'anode?' if (int(u * 2.2) + i) % 2 == 0 else 'cathode?', x, 1172, 34, SOFT, INK, kq, .6 + .4 * back(kq))
        text(c, '?', x + (0), 640 - (0) + 8 * math.sin(T * 4 + i), 110, GOLD, kq, 'black', outline=12, sc=.6 + .4 * back(kq))

def sc_title(c, u, D, b, T):
    """title card (no captions): the named concept with the whole cell"""
    ta = wt(b, 'zinc'); tz = wt(b, 'anode')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 760); c.scale(.8 + .16 * k, .8 + .16 * k); c.translate(-W / 2, -760)
    card(c, 60, 300, 960, 960, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'HOW A BATTERY WORKS', W / 2, 390, 46, SOFT, clamp(k * 2), spacing=3)
    text(c, 'GALVANIC CELL', W / 2, 505, fit(c, 'GALVANIC CELL', 112, 860), GOLD, clamp(k * 2), spacing=2)
    kz = seg(u, ta - .1, ta + .3)
    cell(c, T, clamp(k * 1.5), 1, lab=0, hl='zn', k=kz)
    kl = seg(u, tz - .25, tz + .2)
    label(c, 'ZINC = ANODE', 300, 1186, AN, kl, 38)
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        spark(c, W / 2 + math.cos(ang) * rr * .92, 780 + math.sin(ang) * rr, 5, (GOLD, SKYBLUE, CU)[i % 3], .6 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i)))

def lattice(c, x0, y0, nx, ny, d, r, col, dk, sym, T, a=1., skip=()):
    for j in range(ny):
        for i in range(nx):
            if (i, j) in skip: continue
            sphere(c, x0 + i * d, y0 + j * d + 2 * math.sin(T * 3 + i + j), r, col, dk, a)
            text(c, sym, x0 + i * d, y0 + j * d + r * .3 + 2 * math.sin(T * 3 + i + j), r * .8, INK, a, 'black')

def half_bg(c, liq, x, w, a):
    c.save(); rrect(c, 90, 520, 900, 600, 40); c.clip_preserve()
    g = cairo.LinearGradient(0, 520, 0, 1120); g.add_color_stop_rgba(0, *light(liq, .1), .30 * a); g.add_color_stop_rgba(1, *tint(liq, .6), .62 * a); c.set_source(g); c.fill()
    for i in range(9):
        bx = 120 + 97 * i; by = 1120 - ((i * 137 + _T[0] * 40) % 600); c.arc(bx, by, 5 + i % 3 * 3, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .12 * a); c.fill()
    c.restore()
    rrect(c, 90, 520, 900, 600, 40); c.set_source_rgba(*light(liq, .4), .7 * a); c.set_line_width(5); c.stroke()
_T = [0.]

def sc_anode(c, u, D, b, T):
    """close-up of the zinc strip: Zn -> Zn2+ + 2e-"""
    _T[0] = T
    tl_, to = wt(b, 'lose'), wt(b, 'oxidation'); k = seg(u, 0, .35)
    head(c, 'ANODE: ZINC', 335, 76, AN, k)
    ko = seg(u, to - .3, to + .15); head(c, 'OXIDATION = LOSES e⁻', 435, 72, GOLD, ko)
    half_bg(c, LIQ_Z, 0, 0, k)
    per = 1.5; t = max(0, u - (tl_ - .35)); n = int(t // per) if u > tl_ - .35 else -1
    q = (t % per) / per if n >= 0 else 0; row = (1, 3, 2, 0)[max(n, 0) % 4]
    gone = {(3, (1, 3, 2, 0)[m % 4]) for m in range(0, max(n, 0))}
    if n >= 0: gone.add((3, row))
    lattice(c, 160, 610, 4, 5, 104, 48, ZN, ZN_D, 'Zn', T, k, gone)
    for m in range(max(n, 0)):                                 # ions already in solution stay there
        ion(c, 800 - 60 * (m % 2) + 6 * math.sin(T * 1.5 + m), 610 + 104 * (1, 3, 2, 0)[m % 4] + 10 * math.sin(T * 3), 'Zn²⁺', ZN, ZN_D, 50, 1, 1, 38)
    if n >= 0:
        y = 610 + 104 * row; e = ease(seg(q, .05, .75)); x = lerp(472, 800 - 60 * (n % 2) + 6 * math.sin(T * 1.5 + n), e)
        ch = seg(q, .15, .3)
        ion(c, x, y + 10 * math.sin(T * 3), 'Zn²⁺' if ch > .3 else 'Zn', ZN, ZN_D, 50, 1, 1 + .14 * math.sin(math.pi * ch), 38)
        for i in range(2):                                     # the two electrons stay in the metal and climb to the wire
            ee = ease(seg(q, .18 + .06 * i, .85 + .06 * i)); electron(c, lerp(472, 330 - 55 * i, eout(ee)), lerp(y, 535, ee), 24, seg(q, .15, .22) * (1 - seg(q, .92, 1)))
    text(c, 'Zn → Zn²⁺ + 2e⁻', 752, 1090, fit(c, 'Zn → Zn²⁺ + 2e⁻', 54, 430), CREAM, seg(u, tl_, tl_ + .4), 'black', outline=10)
    label(c, 'to the wire ↑', 250, 520, EL, seg(u, tl_ + .3, tl_ + .7), 32)

def sc_wire(c, u, D, b, T):
    tw_, te = wt(b, 'wire'), wt(b, 'electricity')
    k = seg(u, 0, .35)
    head(c, 'THROUGH THE WIRE', 335, 84, CREAM, seg(u, tw_ - .35, tw_ + .1))
    ke = seg(u, te - .3, te + .15); head(c, "THAT'S ELECTRICITY", 435, 80, EL, ke)
    cell(c, T * 1.25, k, 1, lab=1, hl='wire', k=k)
    kk = seg(u, .3, .7)
    arrow(c, 300, 612, 440, 612, EL, 9, kk); arrow(c, 640, 612, 780, 612, EL, 9, kk)
    if ke > 0: bulb(c, 540, 664, 44 * (1 + .06 * math.sin(T * 6) * ke), 1, ke, T)

def sc_cathode(c, u, D, b, T):
    """close-up of the copper strip: Cu2+ + 2e- -> Cu"""
    _T[0] = T
    tg, tr = wt(b, 'grab'), wt(b, 'reduction'); k = seg(u, 0, .35)
    head(c, 'CATHODE: COPPER', 335, 76, CA, k)
    ko = seg(u, tr - .3, tr + .15); head(c, 'REDUCTION = GAINS e⁻', 435, 72, GOLD, ko)
    half_bg(c, LIQ_C, 0, 0, k)
    x0 = 920 - 104 * 2; per = 1.25; t = max(0, u - (tg - .75)); n = int(t // per) if u > tg - .75 else -1
    q = (t % per) / per if n >= 0 else 0; rows = (1, 3, 2, 0, 4)
    lattice(c, x0, 610, 3, 5, 104, 48, CU, CU_D, 'Cu', T, k)
    for m in range(max(n, 0)): 
        yy = 610 + 104 * rows[m % 5]; sphere(c, x0 - 104, yy, 48, CU, CU_D, 1); text(c, 'Cu', x0 - 104, yy + 14, 38, INK, 1, 'black')
    for i in range(3):                                         # waiting copper ions
        ion(c, 190 + 130 * (i % 2), 640 + 165 * i + 12 * math.sin(T * 2 + i * 2), 'Cu²⁺', (.45, .70, 1.0), (.14, .32, .66), 46, .75 * k, 1, 34)
    if n >= 0:
        y = 610 + 104 * rows[n % 5]; e = ease(seg(q, 0, .6)); x = lerp(330, x0 - 104, e); hit = seg(q, .58, .72)
        for i in range(2):
            ee = ease(seg(q, .05 + .05 * i, .6)); electron(c, lerp(820 + 40 * i, x0 - 60, ee), lerp(530, y - 20 + 40 * i, ee), 24, seg(q, .03, .1) * (1 - hit))
        col, dk = mix((.45, .70, 1.0), CU, hit), mix((.14, .32, .66), CU_D, hit)
        ion(c, x, y, 'Cu' if hit > .5 else 'Cu²⁺', col, dk, 48, seg(q, 0, .1), 1 + .16 * math.sin(math.pi * hit), 38 if hit > .5 else 34)
        for j in range(8):
            ang = j * math.pi / 4; rr = 50 + 60 * seg(q, .6, .95); spark(c, x + math.cos(ang) * rr, y + math.sin(ang) * rr, 5, GOLD, (1 - seg(q, .6, .95)) if q > .6 else 0)
    text(c, 'Cu²⁺ + 2e⁻ → Cu', 365, 1088, fit(c, 'Cu²⁺ + 2e⁻ → Cu', 56, 480), CREAM, seg(u, tg, tg + .4), 'black', outline=10)
    label(c, '↓ from the wire', 820, 520, EL, seg(u, .2, .6), 32)

def sc_bridge(c, u, D, b, T):
    tk, tb = wt(b, 'keeps'), wt(b, 'balanced'); k = seg(u, 0, .3)
    head(c, 'SALT BRIDGE', 335, 92, GREEN_OK, k); head(c, 'keeps charges balanced', 430, 62, CREAM, seg(u, tk - .2, tk + .3))
    cell(c, T, 1, 1, lab=1, hl='bridge', k=k, ions=False)
    path = [(540, 782), (450, 800), (400, 860), (400, 1050)]
    for i in range(3):
        q = (T * .42 + i / 3) % 1; f = seg(q, 0, .12) * (1 - seg(q, .85, 1))
        x, y = along(path, q); ion(c, x, y, '−', (.55, .92, .70), (.14, .45, .28), 26, f * k, 1, 44)
        ion(c, 1080 - x, y, '+', (1.0, .62, .74), (.55, .18, .30), 26, f * k, 1, 44)
    ka = seg(u, tk - .1, tk + .3)
    pill(c, '− ions', 250, 960, 38, (.55, .92, .70), INK, ka, .6 + .4 * back(ka)); pill(c, '+ ions', 830, 960, 38, (1.0, .62, .74), INK, ka, .6 + .4 * back(ka))
    arrow(c, 340, 1040, 200, 1040, (.55, .92, .70), 9, ka); arrow(c, 740, 1040, 880, 1040, (1.0, .62, .74), 9, ka)

def mini(c, cx, cy, s, T, a=1.):
    """small labelled cell for the rule cards"""
    c.save(); c.translate(cx, cy); c.scale(s, s); c.translate(-540, -880); cell(c, T, a, 1, lab=a, ions=False)
    arrow(c, 300, 604, 440, 604, EL, 9, a); arrow(c, 640, 604, 780, 604, EL, 9, a); c.restore()

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4); a = clamp(k * 1.5)
    to, tr, te = wt(b, 'oxidation'), wt(b, 'reduction'), wt(b, 'electrons')
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .13 * k, .85 + .13 * k); c.translate(-W / 2, -720)
    card(c, 80, 330, 920, 870, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 330, 38, GOLD, INK, a)
    k1, k2, k3 = seg(u, to - .5, to), seg(u, tr - .5, tr), seg(u, te - .2, te + .3)
    text(c, 'Anode: oxidation', W / 2, 440, 64, AN, max(a * .25, k1), 'black', sc=.8 + .2 * back(k1))
    text(c, 'Cathode: reduction', W / 2, 520, 64, CA, max(a * .25, k2), 'black', sc=.8 + .2 * back(k2))
    text(c, 'e⁻ flow: anode → cathode', W / 2, 592, 46, EL, max(a * .25, k3), 'black', sc=.8 + .2 * back(k3))
    mini(c, W / 2, 905, .86, T, a)
    c.restore()

def sc_callback(c, u, D, b, T):
    t1, ts, th = wt(b, 'one'), wt(b, 'split'), wt(b, 'halves')
    k = seg(u, 0, .35)
    head(c, 'ONE REACTION', 335, 92, CREAM, seg(u, t1 - .3, t1 + .15)); ks = seg(u, ts - .2, ts + .3)
    head(c, 'SPLIT INTO TWO HALVES', 435, 74, GOLD, ks)
    e = 22 * back(ks)
    loop(c, T, 130, 960, 740, 960, k, b0=90, b1=50)
    bulb(c, 540, 736, 52, 1, k, T)
    aa(c, 540, 960, 680, 260, k, 0, T, tint(ZN, .85), tint(CU, .92), max(0, back(ks)) if ks > 0 else 0.001)
    kh = seg(u, ts + .1, ts + .5)
    for x, s1, s2 in ((370, 'OXIDATION', 'gives e⁻'), (710, 'REDUCTION', 'takes e⁻')):
        text(c, s1, x + (-e if x < 540 else e), 960, 48, INK, max(kh, .0), 'black', sc=.7 + .3 * back(kh)); text(c, s2, x + (-e if x < 540 else e), 1016, 40, INK, kh, 'xbold')

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 110, 250, 860, 670, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, 'Anode: oxidation', W / 2, 350, 58, AN, a, 'black')
    text(c, 'Cathode: reduction', W / 2, 424, 58, CA, a, 'black')
    mini(c, W / 2, 690, .70, T, a)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1025, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next chem exam', W / 2, 1108, fit(c, 'for your next chem exam', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free chemistry questions → link in bio'
    text(c, hub, W / 2, 1200, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'title': sc_title, 'anode': sc_anode, 'wire': sc_wire,
          'cathode': sc_cathode, 'bridge': sc_bridge, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': 0, 'big': .1, 'answer': .2, 'hook2': .2, 'title': .8, 'anode': .4, 'wire': .2, 'cathode': .4, 'bridge': .5, 'rule': .4, 'callback': .3, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'answer': GOLD, 'hook2': GOLD, 'title': GOLD, 'anode': SKYBLUE, 'wire': GOLD, 'cathode': CU, 'bridge': TEAL, 'rule': GOLD, 'callback': TEAL, 'cta': SKYBLUE}
REHOOK = {k: 0.0 for k in SCENES if k not in ('hook', 'cta')}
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
EMPH = {'battery', 'electricity', 'chemical', 'energy', 'reaction', 'electrons', 'circuit', 'metal', 'takes', 'exam', 'which', 'zinc', 'oxidation', 'wire', 'copper', 'cathode', 'reduction', 'anode', 'salt', 'bridge', 'balanced', 'halves'}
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
