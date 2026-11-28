"""Episode 005 — Activation energy & catalysts (format B, misconception-first). Polished motion-graphics look, drawn with Cairo.
Usage: python3 anim.py stills | frames | render
"""
import json, math, os, sys, subprocess, re
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
BENCH = 1110                    # bench surface y (objects rest here)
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
def background(c, T, glow=TEAL):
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


# ---------------------------------------------------------------- faces
def blink(T, seed):
    p = 2.6 + (seed * 0.37) % 1.4; ph = (T + seed * 1.13) % p
    return .12 if ph < .11 else 1.0

def face(c, x, y, s, mood='calm', T=0, seed=0, look=0.0, a=1.):
    if s <= .01: return
    bl = blink(T, seed)
    c.save(); c.translate(x, y); c.scale(s, s)
    for ex in (-15, 15):
        if mood == 'happy':
            c.set_line_width(4.2); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK, a)
            c.arc(ex, -2, 7, math.pi * 1.12, math.pi * 1.88); c.stroke(); continue
        c.save(); c.translate(ex + look * 3, -3); c.scale(1, bl)
        c.set_source_rgba(*INK, a); c.arc(0, 0, 6.5, 0, 2 * math.pi); c.fill()
        if bl > .5: c.set_source_rgba(1, 1, 1, .9 * a); c.arc(-2, -2.5, 2.2, 0, 2 * math.pi); c.fill()
        c.restore()
    c.set_source_rgba(*INK, a); c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if mood == 'worried':
        c.move_to(-24, -13); c.line_to(-9, -19); c.stroke(); c.move_to(9, -19); c.line_to(24, -13); c.stroke()
        c.move_to(-7, 15); c.curve_to(-3, 10, 3, 10, 7, 15); c.stroke()
    elif mood == 'smug':
        c.move_to(-22, -15); c.line_to(-8, -12); c.stroke(); c.move_to(8, -12); c.line_to(22, -15); c.stroke()
        c.move_to(-8, 10); c.curve_to(-2, 15, 6, 14, 11, 7); c.stroke()
    elif mood == 'shock':
        c.arc(0, 13, 5.5, 0, 2 * math.pi); c.stroke()
    elif mood == 'happy':
        c.arc(0, 6, 9, .25, math.pi - .25); c.stroke()
    else:
        c.arc(0, 6, 7, .45, math.pi - .45); c.stroke()
    # cheeks
    c.set_source_rgba(1, .45, .45, .22 * a)
    for ex in (-25, 25): c.arc(ex, 8, 6, 0, 2 * math.pi); c.fill()
    c.restore()

def farrow(c, x0, y, x1, col, a=1., lw=22, prog=1.):
    """straight force arrow with rounded head, soft shadow"""
    if a <= 0 or prog <= .02: return
    xe = lerp(x0, x1, prog); d = 1 if x1 > x0 else -1; hl = 46
    for sh, cc, al in ((6, (0, 0, 0), .35), (0, col, 1)):
        c.set_source_rgba(*cc, al * a); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(x0, y + sh); c.line_to(xe - d * hl * .6, y + sh); c.stroke()
        c.move_to(xe, y + sh); c.line_to(xe - d * hl, y + sh - hl * .75); c.line_to(xe - d * hl, y + sh + hl * .75); c.close_path()
        c.set_line_width(10); c.stroke_preserve(); c.fill()

def varrow(c, x, y0, y1, col, a=1., lw=22, prog=1.):
    if a <= 0 or prog <= .02: return
    ye = lerp(y0, y1, prog); d = 1 if y1 > y0 else -1; hl = 46
    for sh, cc, al in ((6, (0, 0, 0), .35), (0, col, 1)):
        c.set_source_rgba(*cc, al * a); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(x + sh, y0); c.line_to(x + sh, ye - d * hl * .6); c.stroke()
        c.move_to(x + sh, ye); c.line_to(x + sh - hl * .75, ye - d * hl); c.line_to(x + sh + hl * .75, ye - d * hl); c.close_path()
        c.set_line_width(10); c.stroke_preserve(); c.fill()

def check(c, x, y, s, col, a):
    c.set_source_rgba(*col, a); c.set_line_width(12 * s); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(x - 22 * s, y); c.line_to(x - 6 * s, y + 18 * s); c.line_to(x + 26 * s, y - 20 * s); c.stroke()

def cross(c, x, y, s, col, a):
    c.set_source_rgba(*col, a); c.set_line_width(12 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x - 18 * s, y - 18 * s); c.line_to(x + 18 * s, y + 18 * s); c.stroke(); c.move_to(x + 18 * s, y - 18 * s); c.line_to(x - 18 * s, y + 18 * s); c.stroke()

def label(c, s, x, y, col, k, size=36, fg=INK):
    pill(c, s, x, y, size, col, fg, clamp(k * 2), .7 + .3 * back(k))

def shake(u, t0, dur=.4, amp=9):
    return math.sin(u * 70) * amp * (1 - seg(u, t0, t0 + dur)) if t0 <= u else 0

# ================================================================ EPISODE 005 — Activation energy & catalysts (format B)
PIP_C, PIP_D = (0.97, 0.50, 0.42), (0.62, 0.20, 0.17)      # Pip, a reactant molecule: coral
HEX_C, HEX_D = (0.33, 0.74, 0.68), (0.10, 0.38, 0.35)      # Hex, the catalyst: teal
HILL_T, HILL_B = (0.24, 0.31, 0.44), (0.07, 0.09, 0.15)
COUNTER = 1180
YR, YP, HCX = 960, 1075, 560          # reactant plateau, product valley, hill centre
PEAK_HI, PEAK_LO = 560, 805            # uncatalysed peak, catalysed peak
BCOL = [TEAL, GOLD, PIP_C]

RNG2 = np.random.default_rng(23)
STARS = [(RNG2.uniform(0, W), RNG2.uniform(60, 900), RNG2.uniform(1.2, 3.2), RNG2.uniform(0, 6.28)) for _ in range(70)]

def ein(t): t = clamp(t); return t ** 3

def ridge(x, ph, amp, base, f1, f2):
    return base - amp * (.55 + .25 * math.sin(x * f1 + ph) + .2 * math.sin(x * f2 + ph * 1.7))

def background(c, T, glow=TEAL, floor=True):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.035, 0.05, 0.10); g.add_color_stop_rgb(.5, *BG1); g.add_color_stop_rgb(1, *BG0)
    c.set_source(g); c.paint()
    gl = cairo.RadialGradient(540, 700, 40, 540, 700, 820); gl.add_color_stop_rgba(0, *glow, .17); gl.add_color_stop_rgba(1, *glow, 0)
    c.set_source(gl); c.paint()
    # far layer: twinkling stars
    for x, y, r, ph in STARS:
        a = .25 + .35 * (.5 + .5 * math.sin(T * 1.7 + ph * 3))
        c.set_source_rgba(1, 1, 1, a * .6); c.arc((x - T * 3) % W, y, r, 0, 2 * math.pi); c.fill()
    # mid-far layers: soft mountain silhouettes with parallax drift
    for li, (base, amp, col, sp, al) in enumerate(((820, 260, (0.12, 0.16, 0.25), 4, .55), (900, 200, (0.09, 0.12, 0.20), 9, .8))):
        off = T * sp
        c.move_to(0, H)
        for i in range(0, 56):
            xx = i * 20; c.line_to(xx, ridge(xx + off, li * 2.1, amp, base, .006, .017))
        c.line_to(W, H); c.close_path()
        mg = cairo.LinearGradient(0, base - amp, 0, base + 200); mg.add_color_stop_rgba(0, *light(col, .08), al); mg.add_color_stop_rgba(1, *col, al)
        c.set_source(mg); c.fill()
    # haze between layers
    hz = cairo.LinearGradient(0, 600, 0, 1000); hz.add_color_stop_rgba(0, *glow, 0); hz.add_color_stop_rgba(1, *glow, .06)
    c.rectangle(0, 600, W, 400); c.set_source(hz); c.fill()
    for x, y, r, ci, d in BOKEH[:12]:
        xx = (x + T * 10 * d) % (W + 240) - 120; yy = y * .7 + math.sin(T * .5 + x) * 10 * d
        rg = cairo.RadialGradient(xx, yy, 0, xx, yy, r * d)
        rg.add_color_stop_rgba(0, *BCOL[ci], .07 * d); rg.add_color_stop_rgba(1, *BCOL[ci], 0)
        c.set_source(rg); c.arc(xx, yy, r * d, 0, 2 * math.pi); c.fill()
    if floor:
        g = cairo.LinearGradient(0, COUNTER - 18, 0, H)
        g.add_color_stop_rgb(0, 0.21, 0.26, 0.35); g.add_color_stop_rgb(.05, 0.15, 0.19, 0.27); g.add_color_stop_rgb(.25, 0.07, 0.09, 0.14); g.add_color_stop_rgb(1, 0.03, 0.04, 0.06)
        c.rectangle(0, COUNTER - 18, W, H); c.set_source(g); c.fill()
        c.rectangle(0, COUNTER - 18, W, 4); c.set_source_rgba(1, 1, 1, .18); c.fill()
        r = cairo.LinearGradient(0, COUNTER, 0, COUNTER + 160); r.add_color_stop_rgba(0, *glow, .10); r.add_color_stop_rgba(1, *glow, 0)
        c.rectangle(0, COUNTER, W, 160); c.set_source(r); c.fill()

# ---------------------------------------------------------------- the energy hill
def hy(x, peak, yr=YR, yp=YP, cx=HCX, s=150, k=60):
    base = yr + (yp - yr) / (1 + math.exp(-(x - cx) / k))
    A = (yr + yp) / 2 - peak
    return base - A * math.exp(-((x - cx) / s) ** 2)

def hpath(c, peak, x0=-20, x1=W + 20, **kw):
    for i in range(121):
        xx = x0 + (x1 - x0) * i / 120; yy = hy(xx, peak, **kw)
        (c.move_to if i == 0 else c.line_to)(xx, yy)

def hill(c, peak, T, a=1., rim=CREAM, rim_a=.45, glow=0.):
    if a <= 0: return
    c.save(); c.push_group()
    hpath(c, peak); c.line_to(W + 20, H); c.line_to(-20, H); c.close_path()
    g = cairo.LinearGradient(0, peak - 40, 0, 1500); g.add_color_stop_rgb(0, *HILL_T); g.add_color_stop_rgb(.45, *mix(HILL_T, HILL_B, .6)); g.add_color_stop_rgb(1, *HILL_B)
    c.set_source(g); c.fill_preserve()
    c.save(); c.clip()
    for i in range(1, 7):        # soft contour strata
        c.new_path(); hpath(c, peak)
        c.save(); c.translate(0, i * 46); c.set_source_rgba(1, 1, 1, .035); c.set_line_width(3); c.restore()
        c.save(); c.translate(0, i * 46); hpath(c, peak); c.restore(); c.set_line_width(3); c.set_source_rgba(1, 1, 1, .03); c.stroke()
    lg = cairo.LinearGradient(0, 0, W, 0); lg.add_color_stop_rgba(0, 1, 1, 1, .05); lg.add_color_stop_rgba(.5, 1, 1, 1, 0); lg.add_color_stop_rgba(1, 0, 0, 0, .15)
    c.set_source(lg); c.paint()
    c.restore()
    c.new_path(); hpath(c, peak)
    if glow > 0:
        c.set_source_rgba(*GOLD, .25 * glow); c.set_line_width(30); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rim, rim_a); c.set_line_width(6); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def ghost(c, peak, a):
    if a <= 0: return
    c.save(); hpath(c, peak, 150, 980); c.set_dash([18, 16]); c.set_source_rgba(*CREAM, .45 * a); c.set_line_width(5); c.stroke(); c.restore()

def on_hill(x, peak, r):
    y = hy(x, peak); d = (hy(x + 1, peak) - hy(x - 1, peak)) / 2
    n = math.hypot(d, 1)
    return x + r * d / n, y - r / n

# ---------------------------------------------------------------- characters
def pip(c, x, y, r, mood='calm', T=0, a=1., sq=1., look=0., seed=3, shadow=None, col=PIP_C, dk=PIP_D, eyes=True):
    if a <= 0 or r <= 1: return
    if shadow is not None: contact(c, x, shadow, r * 1.6, .45 * a)
    c.save(); c.push_group(); c.save(); c.translate(x, y); c.scale(sq, 1 / sq)
    c.arc(0, 0, r, 0, 2 * math.pi)
    g = cairo.RadialGradient(-r * .35, -r * .45, r * .05, 0, 0, r * 1.05)
    g.add_color_stop_rgb(0, *light(col, .45)); g.add_color_stop_rgb(.5, *col); g.add_color_stop_rgb(1, *mix(col, dk, .75))
    c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*tint(dk, .85)); c.set_line_width(max(3, r * .085)); c.stroke()
    c.save(); c.translate(-r * .42, -r * .48); c.rotate(-.6); c.scale(1, .55)
    c.set_source_rgba(1, 1, 1, .6); c.arc(0, 0, r * .2, 0, 2 * math.pi); c.fill(); c.restore()
    c.set_source_rgba(1, 1, 1, .18); c.set_line_width(r * .06); c.arc(0, 0, r * .8, 3.5, 4.4); c.stroke()
    c.restore()
    if eyes: face(c, x + look * 3, y - r * .05 / sq, r / 62, mood, T, seed, look)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def hexagon(c, s):
    c.new_path()
    for k in range(6):
        ang = math.pi / 6 + k * math.pi / 3
        x0, y0 = s * math.cos(ang - .14), s * math.sin(ang - .14)
        x1, y1 = s * math.cos(ang + .14), s * math.sin(ang + .14)
        if k == 0: c.move_to(x0, y0)
        else: c.line_to(x0, y0)
        c.curve_to(s * 1.04 * math.cos(ang), s * 1.04 * math.sin(ang), s * 1.04 * math.cos(ang), s * 1.04 * math.sin(ang), x1, y1)
    c.close_path()

def hexchar(c, x, y, s, mood='calm', T=0, a=1., sq=1., look=0., arm=0., wave=0., shadow=None, seed=9):
    """Hex, the catalyst. arm: 0..1 push pose (arms forward right); wave 0..1 waving arm."""
    if a <= 0 or s <= 1: return
    if shadow is not None: contact(c, x, shadow, s * 1.7, .45 * a)
    c.save(); c.push_group()
    # arms (behind body)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for side in (-1, 1):
        sx, sy = x + side * s * .78, y + s * .15
        if side == 1 and arm > 0: ex, ey = sx + s * (.35 + .55 * arm), sy - s * .05
        elif side == 1 and wave > 0: ex, ey = sx + s * .3, sy - s * (.55 + .2 * math.sin(T * 10))
        else: ex, ey = sx + side * s * .28, sy + s * .38
        c.set_source_rgba(*tint(HEX_D, .85), 1); c.set_line_width(s * .2); c.move_to(sx, sy); c.line_to(ex, ey); c.stroke()
        c.set_source_rgba(*HEX_C, 1); c.set_line_width(s * .13); c.move_to(sx, sy); c.line_to(ex, ey); c.stroke()
        c.arc(ex, ey, s * .12, 0, 2 * math.pi); c.set_source_rgb(*light(HEX_C, .2)); c.fill_preserve(); c.set_source_rgb(*tint(HEX_D, .85)); c.set_line_width(3); c.stroke()
    c.save(); c.translate(x, y); c.scale(sq, 1 / sq)
    hexagon(c, s)
    g = cairo.RadialGradient(-s * .35, -s * .45, s * .05, 0, 0, s * 1.1)
    g.add_color_stop_rgb(0, *light(HEX_C, .45)); g.add_color_stop_rgb(.5, *HEX_C); g.add_color_stop_rgb(1, *mix(HEX_C, HEX_D, .75))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(HEX_D, .85)); c.set_line_width(max(3, s * .085)); c.stroke()
    c.save(); c.translate(-s * .4, -s * .5); c.rotate(-.5); c.scale(1, .5); c.set_source_rgba(1, 1, 1, .55); c.arc(0, 0, s * .2, 0, 2 * math.pi); c.fill(); c.restore()
    # little gold star badge
    c.save(); c.translate(s * .45, s * .45); c.scale(s / 110, s / 110)
    c.new_path()
    for k in range(10):
        rr = 22 if k % 2 == 0 else 10; ang = -math.pi / 2 + k * math.pi / 5; c.line_to(rr * math.cos(ang), rr * math.sin(ang))
    c.close_path(); c.set_source_rgb(*GOLD); c.fill_preserve(); c.set_source_rgb(*GOLD_D); c.set_line_width(3); c.stroke(); c.restore()
    c.restore()
    face(c, x + look * 3, y - s * .08, s / 62, mood, T, seed, look)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def sparkle(c, x, y, s, a, col=GOLD):
    if a <= 0: return
    c.set_source_rgba(*col, a)
    c.move_to(x - s, y); c.line_to(x, y - s * .28); c.line_to(x + s, y); c.line_to(x, y + s * .28); c.close_path(); c.fill()
    c.move_to(x, y - s); c.line_to(x + s * .28, y); c.line_to(x, y + s); c.line_to(x - s * .28, y); c.close_path(); c.fill()

def sparkles(c, cx, cy, rad, T, a, n=8, col=GOLD):
    for i in range(n):
        ph = (T * .8 + i / n) % 1; ang = i * 2.4
        sparkle(c, cx + math.cos(ang) * rad * (.6 + .4 * ph), cy + math.sin(ang) * rad * .7 * (.6 + .4 * ph) - 30 * ph, 10 + 8 * (1 - ph), a * math.sin(math.pi * ph), col)

def bolt(c, x, y, s, a, col=GOLD):
    if a <= 0: return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(4, -30); c.line_to(-12, 4); c.line_to(0, 4); c.line_to(-6, 30); c.line_to(14, -6); c.line_to(2, -6); c.close_path()
    c.set_source_rgba(*col, a); c.fill_preserve(); c.set_source_rgba(*tint(col, .6), a); c.set_line_width(3); c.stroke(); c.restore()

def vdarrow(c, x, y0, y1, col, a=1., lw=8, prog=1.):
    """vertical double-headed arrow (y0 bottom, y1 top), grows from the middle"""
    if a <= 0 or prog <= .02: return
    m = (y0 + y1) / 2; h = (y0 - y1) / 2 * prog; hl = 22
    for sh, cc, al in ((4, (0, 0, 0), .35), (0, col, 1)):
        c.set_source_rgba(*cc, al * a); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(x + sh, m - h + hl * .6); c.line_to(x + sh, m + h - hl * .6); c.stroke()
        for d in (-1, 1):
            ye = m + d * h
            c.move_to(x + sh, ye); c.line_to(x + sh - hl * .7, ye - d * hl); c.line_to(x + sh + hl * .7, ye - d * hl); c.close_path()
            c.set_line_width(5); c.stroke_preserve(); c.fill()

def dashed(c, x0, y0, x1, y1, col, a, lw=4):
    if a <= 0: return
    c.save(); c.set_dash([14, 12]); c.set_source_rgba(*col, a); c.set_line_width(lw); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke(); c.restore()

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'How does a', W / 2, 300, 76, CREAM, 1, outline=12, sc=sc)
    text(c, 'CATALYST', W / 2, 420, 124, GOLD, 1, outline=14, sc=sc * (1 + .03 * math.sin(T * 5)), spacing=3)
    text(c, 'speed up a reaction?', W / 2, 505, 64, CREAM, 1, outline=10, sc=sc)
    hill(c, PEAK_HI, T, glow=.4 + .3 * math.sin(T * 4))
    # Pip already straining up the slope on frame 0, slides back
    p = .55 + .45 * math.sin(u * 2.6 - .4)
    x = lerp(190, 380, p); px, py = on_hill(x, PEAK_HI, 72)
    pip(c, px, py, 72, 'worried', T, look=1, sq=1 + .04 * math.sin(T * 9))
    for i in range(3):
        ph = (T * 1.6 + i / 3) % 1; c.set_source_rgba(*DROP, .8 * math.sin(math.pi * ph))
        c.arc(px - 70 - 20 * ph, py - 50 + 50 * ph - 10 * i, 7, 0, 2 * math.pi); c.fill()
    text(c, '?', HCX + 190, 700 - 12 * math.sin(T * 5), 110, GOLD, seg(u, .3, .6), outline=12, sc=back(seg(u, .3, .7)))
DROP = (0.70, 0.86, 0.98)

def sc_myth(c, u, D, b, T):
    tm, ts, te, td = wt(b, 'most'), wt(b, 'shoves'), wt(b, 'extra'), wt(b, 'doesnt')
    hill(c, PEAK_HI, T)
    km = back(seg(u, 0, .4))
    pill(c, 'MYTH', W / 2, 330, 46, RED, CREAM, clamp(km * 2), .7 + .3 * km)
    label(c, 'catalyst = extra energy', W / 2, 425, CREAM, seg(u, te - .3, te + .1), 40)
    # Hex slides in, winds up, shoves
    hx = lerp(-160, 120, back(seg(u, .1, .7), 1.3))
    lunge = math.sin(math.pi * seg(u, ts - .05, ts + .45))
    hx += 90 * lunge - 25 * math.sin(math.pi * seg(u, ts - .55, ts - .05))
    # Pip goes partway up, then rolls back down
    up = eout(seg(u, ts + .1, ts + 1.05)); dn = ein(seg(u, ts + 1.05, ts + 2.0))
    x = 300 + 230 * up - 230 * dn
    px, py = on_hill(x, PEAK_HI, 72)
    mood = 'calm' if u < ts else ('happy' if u < ts + 1.0 else ('shock' if u < td else 'worried'))
    sx = shake(u, td, .5, 10)
    hxx, hyy = on_hill(max(hx, 60), PEAK_HI, 62)
    hexchar(c, hx + sx, hyy, 62, 'smug' if u < td else 'worried', T, arm=lunge, look=1)
    label(c, 'HEX, the catalyst', 200, 760, HEX_C, seg(u, tm - .1, tm + .25), 32)
    for i in range(3):     # "extra energy" bolts
        bolt(c, hx + 40 + i * 55, hyy - 120 - 18 * math.sin(T * 9 + i), .9, seg(u, ts - .2, ts) * (1 - seg(u, ts + 1.0, ts + 1.4)))
    pip(c, px + sx, py, 72, mood, T, look=1 if u < ts + 1.0 else -1)
    if up > .2 and dn < .9:
        for i in range(4):
            c.set_source_rgba(1, 1, 1, .25 * (1 - i / 4)); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(px - 90 - i * 18, py - 30 + i * 16); c.line_to(px - 140 - i * 18, py - 30 + i * 16); c.stroke()
    kd = seg(u, td - .1, td + .15)
    if kd > 0:
        cross(c, W / 2 + 120, 330, 1.6 * back(kd), RED, kd)
        c.save(); c.set_source_rgba(*RED, kd); c.set_line_width(7); c.move_to(W / 2 - 230 * kd, 425); c.line_to(W / 2 + 230 * kd, 425); c.stroke(); c.restore()
        c.set_source_rgba(*RED, .14 * (1 - seg(u, td, td + .5))); c.paint()

MOLS = [(110, .35, 0.0, 1.5), (175, .55, .4, 1.3), (240, .42, .9, 1.7), (150, .62, 1.3, 1.4), (300, .3, .2, 1.6), (210, .5, 1.1, 1.2)]
def sc_hill(c, u, D, b, T):
    th, ta, tmo, to = wt(b, 'hill'), wt(b, 'activation'), wt(b, 'most'), wt(b, 'over')
    hill(c, PEAK_HI, T, glow=seg(u, th - .2, th + .3) * (1 - seg(u, ta + 1.5, ta + 2.2)))
    # activation energy marker
    ka = seg(u, ta - .2, ta + .4)
    dashed(c, 60, YR, 760, YR, CREAM, .55 * ka)
    dashed(c, 420, PEAK_HI, 800, PEAK_HI, CREAM, .55 * ka)
    vdarrow(c, 760, YR, PEAK_HI, GOLD, ka, 9, eout(ka))
    label(c, 'ACTIVATION ENERGY', W / 2, 400, GOLD, ka, 44)
    label(c, 'Ea', 850, (YR + PEAK_HI) / 2, GOLD, seg(u, ta + .2, ta + .6), 40)
    # crowd of molecules making attempts
    kc = back(seg(u, 0, .5))
    for i, (x0, h, ph0, per) in enumerate(MOLS):
        r = 34 * max(kc, .01)
        if i == 1 and u > to - .9:     # the rare one that makes it
            s = seg(u, to - .9, to + .8); x = lerp(x0 + (HCX - x0) * h, 930, ease(s))
            if s <= 0: x = x0
            px, py = on_hill(x, PEAK_HI, r); mood = 'happy'
        else:
            ph = ((T + ph0) / per) % 1; x = x0 + (HCX - 30 - x0) * h * math.sin(math.pi * ph)
            px, py = on_hill(x, PEAK_HI, r); mood = 'worried' if ph > .5 else 'calm'
        pip(c, px, py, r, mood, T, seed=i, look=1)
    if u > to:
        k = seg(u, to, to + .3); sparkles(c, 930, hy(930, PEAK_HI) - 40, 70, T, k)
    label(c, 'not enough energy', 250, 745, RED, seg(u, tmo - .1, tmo + .3), 32, CREAM)

def sc_twist(c, u, D, b, T):
    tt, tl, ts, tf, tsm = wt(b, 'twist'), wt(b, 'lower'), wt(b, 'same', 0), wt(b, 'finish'), wt(b, 'smaller')
    m = back(seg(u, tl - .1, tl + .7), 1.3)
    peak = lerp(PEAK_HI, PEAK_LO, m)
    hill(c, peak, T, rim=GOLD, rim_a=.4 + .5 * seg(u, tl, tl + .4), glow=seg(u, tl, tl + .4) * (.7 + .3 * math.sin(T * 5)))
    ghost(c, PEAK_HI, seg(u, tl, tl + .5))
    label(c, 'old hill', HCX, PEAK_HI - 50, CREAM, seg(u, tl + .4, tl + .8) * .9, 30)
    # Hex pops in at the top and taps the hill
    kh = back(seg(u, 0, .5))
    hx = 110; hxx, hyy = on_hill(hx, peak, 58)
    hexchar(c, hx, hyy - 10 * abs(math.sin(T * 3)), 58 * max(kh, .01), 'happy' if u > tl else 'smug', T, look=1, arm=math.sin(math.pi * seg(u, tl - .4, tl)), a=clamp(kh))
    # Pip rolls over the new lower path
    s = ease(seg(u, tl + .6, tsm + .6)); x = lerp(260, 960, s)
    px, py = on_hill(x, peak, 72)
    pip(c, px, py, 72, 'happy' if s > .05 else 'calm', T, look=1)
    sparkles(c, HCX, peak - 30, 160, T, seg(u, tl, tl + .4) * (1 - seg(u, tsm + 1, tsm + 2)), 10)
    label(c, 'SAME START', 230, YR - 270, CREAM, seg(u, ts - .1, ts + .25), 34)
    label(c, 'SAME FINISH', 860, YP - 250, CREAM, seg(u, tf - .1, tf + .25), 34)
    label(c, 'LOWER PATH', W / 2, 420, GOLD, seg(u, tl - .1, tl + .25), 50)
    k = seg(u, tt - .1, tt + .2)
    if k > 0 and u < tl - .1:
        text(c, 'the twist...', W / 2, 420, 70, GOLD, k * (1 - seg(u, tl - .4, tl - .1)), outline=10, sc=.8 + .2 * back(k))

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 560); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 520); g.add_color_stop_rgba(0, *GOLD, .28 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 520, 0, 2 * math.pi); c.fill()
    card(c, -460, -220, 920, 440, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'CATALYSTS', 0, 20, 132, GOLD, clamp(k * 2), spacing=3)
    text(c, 'lower the', 0, 110, 42, (0.80, 0.85, 0.93), seg(u, .5, .9), 'semi')
    text(c, 'activation energy', 0, 164, 42, (0.80, 0.85, 0.93), seg(u, .7, 1.1), 'semi')
    c.restore()
    for i in range(14):
        ang = i * 2 * math.pi / 14 + T * .4; rr = 470 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        c.set_source_rgba(*GOLD, a); c.arc(W / 2 + math.cos(ang) * rr * .9, 560 + math.sin(ang) * rr * .5, 6, 0, 2 * math.pi); c.fill()
    m = back(seg(u, .3, .8))
    hexchar(c, 430, 1040 - 30 * abs(math.sin(T * 3.5)), 80 * max(m, .01), 'happy', T, a=clamp(m), wave=1, shadow=COUNTER - 22)
    pip(c, 660, 1060 - 26 * abs(math.sin(T * 3.5 + 1)), 70 * max(m, .01), 'happy', T, a=clamp(m), shadow=COUNTER - 22, look=-1)

# graph geometry
GX0, GX1, GY0, GY1 = 170, 950, 1130, 420
GR, GP, GHI, GLO = 880, 1010, 520, 730
def gy(x, peak): return hy(x, peak, GR, GP, 560, 115, 45)
def gcurve(c, peak, prog, col, a, lw=9, dash=None):
    if a <= 0 or prog <= 0: return
    c.save()
    if dash: c.set_dash(dash)
    xe = lerp(200, 930, prog)
    for i in range(101):
        xx = lerp(200, xe, i / 100); (c.move_to if i == 0 else c.line_to)(xx, gy(xx, peak))
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgba(0, 0, 0, .35 * a); c.set_line_width(lw + 6); c.stroke_preserve()
    c.set_source_rgba(*col, a); c.set_line_width(lw); c.stroke(); c.restore()

def sc_graph(c, u, D, b, T):
    tc, tl, td, te = wt(b, 'catalyzed'), wt(b, 'lower'), wt(b, 'delta'), wt(b, 'exactly')
    k = back(seg(u, 0, .45), 1.3)
    c.save(); c.translate(W / 2, 780); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -780)
    card(c, 80, 330, 920, 900, clamp(k * 1.5), CARD, light(CARD, .2))
    a = clamp(k * 1.5)
    c.set_source_rgba(*CREAM, .8 * a); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(GX0, GY1); c.line_to(GX0, GY0); c.line_to(GX1, GY0); c.stroke()
    c.save(); c.translate(GX0 - 36, (GY0 + GY1) / 2); c.rotate(-math.pi / 2); text(c, 'ENERGY', 0, 0, 30, CREAM, .8 * a, 'xbold', spacing=3); c.restore()
    text(c, 'REACTION PROGRESS', (GX0 + GX1) / 2, GY0 + 52, 30, CREAM, .8 * a, 'xbold', spacing=3)
    gcurve(c, GHI, ease(seg(u, .2, 1.6)), CREAM, .75 * a, 8, [16, 12] if u > tc else None)
    gcurve(c, GLO, ease(seg(u, tc - .2, tc + 1.0)), GOLD, a, 10)
    kr = seg(u, .5, .9)
    label(c, 'reactants', 270, GR - 50, CREAM, kr, 28)
    label(c, 'products', 800, GP + 52, CREAM, kr, 28)
    # Ea arrows
    ke = seg(u, .9, 1.4); dashed(c, 230, GR, 600, GR, CREAM, .5 * ke, 3)
    dashed(c, 340, GHI, 560, GHI, CREAM, .5 * ke, 3); vdarrow(c, 340, GR, GHI, CREAM, ke, 7, eout(ke))
    label(c, 'Ea', 340, GHI - 46, CREAM, ke, 30)
    kl = seg(u, tl - .3, tl + .2); dashed(c, 440, GLO, 560, GLO, GOLD, .7 * kl, 3); vdarrow(c, 440, GR, GLO, GOLD, kl, 7, eout(kl))
    label(c, 'lower Ea', 470, GLO - 50, GOLD, kl, 30)
    # delta H, unchanged
    kd = seg(u, td - .3, td + .2)
    dashed(c, 600, GR, 900, GR, TEAL, .8 * kd, 3)
    vdarrow(c, 890, GR, GP, TEAL, kd, 8, eout(kd))
    label(c, 'ΔH', 800, (GR + GP) / 2 + 4, TEAL, kd, 32, CREAM)
    c.restore()
    kx = seg(u, te - .2, te + .2)
    pill(c, 'SAME ΔH', W / 2, 330, 54, GOLD, INK, clamp(kx * 2), .7 + .3 * back(kx) + .03 * math.sin(T * 6) * kx)
    if kx > 0: sparkles(c, W / 2, 330, 260, T, kx, 8)

PX = 540 - 200 * math.cos(.42)
def enzyme(c, cx, cy, R, T, mood, a=1., glow=0.):
    rp = R * math.sin(.42); pcx = cx - R * math.cos(.42)
    contact(c, cx, COUNTER - 22, R * 1.8, .45 * a)
    c.save(); c.push_group()
    if glow > 0:
        gg = cairo.RadialGradient(pcx, cy, 10, pcx, cy, 200); gg.add_color_stop_rgba(0, *GOLD, .5 * glow); gg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(gg); c.arc(pcx, cy, 200, 0, 2 * math.pi); c.fill()
    c.new_path(); c.arc(cx, cy, R, math.pi + .42, 3 * math.pi - .42); c.arc_negative(pcx, cy, rp, math.pi / 2, -math.pi / 2); c.close_path()
    g = cairo.RadialGradient(cx - R * .3, cy - R * .45, R * .05, cx, cy, R * 1.05)
    g.add_color_stop_rgb(0, *light(HEX_C, .45)); g.add_color_stop_rgb(.5, *HEX_C); g.add_color_stop_rgb(1, *mix(HEX_C, HEX_D, .75))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(HEX_D, .85)); c.set_line_width(8); c.stroke()
    c.save(); c.translate(cx - R * .1, cy - R * .62); c.rotate(-.3); c.scale(1, .45); c.set_source_rgba(1, 1, 1, .5); c.arc(0, 0, R * .2, 0, 2 * math.pi); c.fill(); c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    face(c, cx + R * .35, cy - R * .2, R / 70, mood, T, 21, -.5, a)

def sc_example(c, u, D, b, T):
    te, tc, tb = wt(b, 'enzymes'), wt(b, 'catalysts'), wt(b, 'body')
    k = back(seg(u, 0, .45), 1.4); R = 200 * max(k, .01); cy = 840 + 8 * math.sin(T * 2)
    per = 2.2; ph = ((u - .4) / per) % 1 if u > .4 else 0
    dock = seg(ph, .3, .4) * (1 - seg(ph, .55, .6))
    enzyme(c, 540, cy, R, T, 'happy' if dock > .5 else 'calm', clamp(k), dock)
    if u > .4:      # substrate: two bonded balls slide in, dock, split apart
        if ph < .35:
            x = lerp(-40, PX + 10, eout(ph / .35)); y = cy; sep = 0; rot = 0
        elif ph < .55:
            x = PX + 10; y = cy; sep = 0; rot = 0
        else:
            q = eout((ph - .55) / .45); x = PX + 10 - 380 * q; y = cy; sep = 330 * q; rot = q
        fade = 1 - seg(ph, .9, 1)
        for d in (-1, 1):
            bx = x + d * 30 - 0 * d; by = y + d * (sep * .9)
            if sep == 0: bx = x + d * 32
            pip(c, bx, by, 38, 'happy', T, a=fade, seed=5 + d, eyes=False, col=PIP_C if d < 0 else GOLD, dk=PIP_D if d < 0 else GOLD_D)
        if sep == 0 and fade > 0:
            c.set_source_rgba(*CREAM, .9 * fade); c.set_line_width(8); c.move_to(x - 4, y); c.line_to(x + 4, y); c.stroke()
        if dock > 0: sparkles(c, PX, cy, 110, T, dock, 6)
    label(c, 'ENZYME', 540, 540, HEX_C, seg(u, te - .1, te + .25), 46, CREAM)
    label(c, 'a biological catalyst', 540, 1130, CREAM, seg(u, tc - .1, tc + .25), 34)
    # thermometer
    kb = seg(u, tb - .2, tb + .25)
    if kb > 0:
        c.save(); c.translate(900, 560); c.scale(.7 + .3 * back(kb), .7 + .3 * back(kb))
        rrect(c, -22, -120, 44, 200, 22); c.set_source_rgba(*CREAM, kb); c.fill_preserve(); c.set_source_rgba(0.5, 0.55, 0.65, kb); c.set_line_width(4); c.stroke()
        c.arc(0, 100, 40, 0, 2 * math.pi); c.set_source_rgba(*RED, kb); c.fill()
        rrect(c, -10, -60, 20, 160, 10); c.set_source_rgba(*RED, kb); c.fill()
        c.restore()
        label(c, '37 °C', 900, 720, RED, kb, 36, CREAM)

def icon(c, kind, x, y, a, T):
    c.save(); c.translate(x, y)
    rrect(c, -70, -70, 140, 140, 32); c.set_source_rgba(*[GOLD, TEAL, HEX_C][kind], .25 * a); c.fill()
    col = [GOLD, light(TEAL, .3), HEX_C][kind]
    if kind == 0: varrow(c, 0, -45, 50, col, a, 16)
    elif kind == 1:
        c.set_source_rgba(*col, a); c.set_line_width(16); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for yy in (-16, 16): c.move_to(-36, yy); c.line_to(36, yy); c.stroke()
    else:
        c.save(); c.rotate(T * 1.5)
        c.set_source_rgba(*col, a); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for s0 in (0, math.pi):
            c.arc(0, 0, 40, s0 + .3, s0 + 2.5); c.stroke()
            ex, ey = 40 * math.cos(s0 + 2.5), 40 * math.sin(s0 + 2.5)
            c.move_to(ex - 16, ey - 2); c.line_to(ex, ey); c.line_to(ex - 2, ey - 18); c.stroke()
        c.restore()
    c.restore()

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 350, 900, 790, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE: CATALYSTS', W / 2, 350, 36, GOLD, INK, clamp(k * 1.5))
    rows = [('LOWER Ea', 'a new, easier path', wt(b, 'lower')),
            ('SAME ΔH', 'start and finish unchanged', wt(b, 'same')),
            ('NOT USED UP', 'comes out unchanged', wt(b, 'used'))]
    for i, (n, s, t_) in enumerate(rows):
        a = seg(u, t_ - .35, t_ + .05); y = 560 + i * 220; x0 = -40 * (1 - eout(a))
        icon(c, i, 220 + x0, y, a, T)
        text(c, n, 330 + x0, y - 4, 60, GOLD, a, 'black', align='left')
        text(c, s, 330 + x0, y + 52, 36, CREAM, a, 'semi', align='left')
    c.restore()
    hexchar(c, 900, 1060, 46, 'happy', T, a=seg(u, wt(b, 'used'), wt(b, 'used') + .3), wave=1)

def sc_callback(c, u, D, b, T):
    tn, tp, tl = wt(b, 'never'), wt(b, 'pushed'), wt(b, 'lower')
    hill(c, PEAK_LO, T, rim=GOLD, rim_a=.8, glow=.5 + .3 * math.sin(T * 4))
    ghost(c, PEAK_HI, 1)
    hx, hyy = on_hill(HCX, PEAK_LO, 60)
    hexchar(c, hx, hyy - 14 * abs(math.sin(T * 3.2)), 60, 'happy', T, wave=1, look=1)
    s = ease(seg(u, .2, D - .3)); x = lerp(150, 900, s)
    px, py = on_hill(x, PEAK_LO, 66)
    pip(c, px, py, 66, 'happy', T, look=1)
    kp = seg(u, tp - .2, tp + .2)
    pill(c, 'HARDER PUSH', W / 2, 360, 42, CARD, CREAM, clamp(kp * 2) * (1 - .4 * seg(u, tl - .2, tl)), .8 + .2 * back(kp))
    if kp > 0:
        c.save(); c.set_source_rgba(*RED, kp); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(W / 2 - 190 * kp, 360); c.line_to(W / 2 + 190 * kp, 360); c.stroke(); c.restore()
    label(c, 'LOWER PATH', W / 2, 470, GOLD, seg(u, tl - .1, tl + .25), 52)
    sparkles(c, 900, hy(900, PEAK_LO) - 60, 90, T, seg(u, D - 1.2, D - .6))

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 430); c.scale(k * 1.05, k * 1.05)
    soft_shadow(c, -80, -120, 160, 230, 20, a=.6)
    c.move_to(-80, -120); c.line_to(80, -120); c.line_to(80, 110); c.line_to(0, 60); c.line_to(-80, 110); c.close_path()
    g = cairo.LinearGradient(-80, 0, 80, 0); g.add_color_stop_rgb(0, *light(GOLD, .25)); g.add_color_stop_rgb(1, *GOLD_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(GOLD_D, .7)); c.set_line_width(6); c.stroke()
    c.restore()
    text(c, 'Save this', W / 2, 690, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, 'for your next chem exam', W / 2, 770, 50, CREAM, seg(u, .25, .6) * .9, 'semi')
    m = back(seg(u, .3, .8))
    hexchar(c, 420, 1040 - 30 * abs(math.sin(T * 3.5)), 80 * max(m, .01), 'happy', T, a=clamp(m), wave=1, shadow=COUNTER - 22)
    pip(c, 670, 1060 - 26 * abs(math.sin(T * 3.5 + 1.2)), 70 * max(m, .01), 'happy', T, a=clamp(m), shadow=COUNTER - 22, look=-1)

SCENES = {'hook': sc_hook, 'myth': sc_myth, 'hill': sc_hill, 'twist': sc_twist, 'title': sc_title, 'graph': sc_graph,
          'example': sc_example, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .15, 'myth': .4, 'hill': .4, 'twist': .6, 'title': .5, 'graph': .7, 'example': .4, 'rule': .6, 'callback': .4, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
HILLS = {'hook', 'myth', 'hill', 'twist', 'callback'}
GLOW = {'hook': GOLD, 'myth': RED, 'hill': GOLD, 'twist': GOLD, 'title': GOLD, 'graph': TEAL, 'example': TEAL, 'rule': GOLD, 'callback': GOLD, 'cta': GOLD}
REHOOK = {'myth': 'doesnt', 'hill': 'activation', 'twist': 'lower', 'title': 0.0, 'graph': 'exactly', 'example': 0.0, 'rule': 0.0, 'callback': 'lower'}
# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'catalyst', 'catalysts', 'reaction', 'shoves', 'harder', 'extra', 'energy', "doesn't", 'hill', 'activation', 'over', 'twist', 'lower', 'path', 'same', 'start', 'finish', 'smaller', 'graph', 'catalyzed', 'peak', 'delta', 'exactly', 'enzymes', 'fast', 'body', 'exam', 'used', 'hex', 'pushed', 'chem'}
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
        lead = LEAD.get(b['id'], .12)
        D = round((lead + b['dur'] + .35 + EXTRA.get(b['id'], 0)) * FPS) / FPS
        out.append(dict(b, t0=t, D=D, lead=lead)); t += D
    return out

_GROUPS = {}
def frame(b, u, fi=0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    T = b['t0'] + u
    background(c, T, GLOW.get(b['id'], TEAL), b['id'] not in HILLS)
    # camera: slow push-in + transition zoom + re-hook pulse
    z = 1 + .03 * ease(u / b['D'])
    z += .07 * (1 - eout(seg(u, 0, .32)))
    if b['id'] in REHOOK:
        r0 = REHOOK[b['id']]; r0 = wt(b, r0) - .1 if isinstance(r0, str) else r0; z += .05 * math.sin(math.pi * seg(u, r0, r0 + .35))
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
