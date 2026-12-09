"""Episode 015 — Bond energy: breaking bonds absorbs energy, making bonds releases it (AP Chem Unit 6; format C, pause-and-predict; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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


# ================================================================ EPISODE 015 — Bond energy (format C, pause-and-predict). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
C_C, C_D = (0.46, 0.49, 0.56), (0.20, 0.22, 0.27)        # carbon: graphite gray
IN_C = light(TEAL, .25)                                   # energy IN colour (teal)
OUT_C = GOLD                                              # energy OUT colour (gold)
N_RED, S_BLUE = (0.90, 0.33, 0.30), (0.33, 0.52, 0.90)
AP_LABEL = 'AP CHEM · UNIT 6'
CYA = 960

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

def rod(c, x0, y0, x1, y1, wd, col=(0.85, 0.88, 0.94), a=1.):
    """a shaded bond rod between two atom centres"""
    if a <= .01 or wd <= .5: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    ang = math.atan2(y1 - y0, x1 - x0); nx, ny = -math.sin(ang), math.cos(ang)
    for colr, w_, al, off in ((tint(col, .45), wd + 8, a, 0), (col, wd, a, 0), (light(col, .6), wd * .3, .6 * a, -wd * .22)):
        c.set_source_rgba(*colr, al); c.set_line_width(w_)
        c.move_to(x0 + nx * off, y0 + ny * off); c.line_to(x1 + nx * off, y1 + ny * off); c.stroke()
    c.restore()

def atom(c, x, y, r, col, dark, a=1., shadow=True):
    if a <= .01: return
    if shadow: contact(c, x, y + r * 1.05, r * 1.7, .35 * a)
    sphere(c, x, y, r, col, dark, a)

def pair(c, cx, cy, d, r, L, R, bond=1., a=1., wob=0.):
    """two atoms at cx +/- d; bond = bond thickness factor (0 = broken)"""
    if a <= .01: return
    if bond > .02: rod(c, cx - d, cy, cx + d, cy, 30 * bond * (1 - .35 * wob), a=a)
    atom(c, cx - d, cy, r, *L, a); atom(c, cx + d, cy, r, *R, a)

def flow_in(c, cx, cy, T, a=1., R=250, n=14, col=IN_C):
    """energy sparks pouring IN to a point"""
    if a <= .01: return
    for i in range(n):
        ph = (T * .9 + i / n) % 1; rad = R * (1 - ph) + 20; ang = i * 2.39 + T * .4
        x, y = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad * .7
        spark(c, x, y, 5, col, a * math.sin(math.pi * ph), math.cos(ang) * 26, math.sin(ang) * 18)

def burst(c, cx, cy, k, a=1., n=18, R=300, col=OUT_C):
    """energy sparks flying OUT of a point"""
    if a <= .01 or k <= 0 or k >= 1: return
    e = eout(k)
    c.save(); c.arc(cx, cy, 40 + R * e, 0, 2 * math.pi); c.set_source_rgba(*col, .45 * a * (1 - k)); c.set_line_width(8 * (1 - k) + 1); c.stroke(); c.restore()
    for i in range(n):
        ang = i * 2 * math.pi / n + .2; rad = 30 + R * e * (.75 + .25 * math.sin(i * 7))
        spark(c, cx + math.cos(ang) * rad, cy + math.sin(ang) * rad * .8, 6, col, a * (1 - k) * 1.2, math.cos(ang) * 30, math.sin(ang) * 24)
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, 170); g.add_color_stop_rgba(0, *light(col, .5), .5 * a * (1 - k)); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(cx, cy, 170, 0, 2 * math.pi); c.fill()

def flame(c, x, yb, w, h, c1, c2, a, wob):
    if a <= .01: return
    tx = x + wob; ty = yb - h
    c.new_path(); c.move_to(tx, ty)
    c.curve_to(x + w * .15 + wob * .5, yb - h * .55, x + w, yb - h * .38, x + w * .78, yb - h * .1)
    c.curve_to(x + w * .55, yb + h * .06, x - w * .55, yb + h * .06, x - w * .78, yb - h * .1)
    c.curve_to(x - w, yb - h * .38, x - w * .15 + wob * .5, yb - h * .55, tx, ty)
    c.close_path()
    g = cairo.LinearGradient(0, ty, 0, yb); g.add_color_stop_rgba(0, *c2, a * .9); g.add_color_stop_rgba(1, *c1, a)
    c.set_source(g); c.fill()

def campfire(c, x, y, T, a=1., sc=1., heat=1.):
    """logs + layered flames; y = ground level"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc); c.push_group()
    gl = cairo.RadialGradient(0, -110, 10, 0, -110, 420); gl.add_color_stop_rgba(0, 1, .62, .25, .30 * heat); gl.add_color_stop_rgba(1, 1, .5, .2, 0)
    c.set_source(gl); c.arc(0, -110, 420, 0, 2 * math.pi); c.fill()
    contact(c, 0, 18, 380, .5)
    for rot in (-.32, .32):
        c.save(); c.rotate(rot); rrect(c, -170, -26, 340, 52, 26)
        g = cairo.LinearGradient(0, -26, 0, 26); g.add_color_stop_rgb(0, .55, .36, .22); g.add_color_stop_rgb(1, .30, .18, .10)
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(.22, .13, .07); c.set_line_width(4); c.stroke()
        for ex in (-170, 170):
            c.save(); c.translate(ex, 0); c.scale(.42, 1); c.arc(0, 0, 26, 0, 2 * math.pi); c.restore()
            c.set_source_rgb(.72, .54, .36); c.fill()
        c.restore()
    f = lambda k, s: math.sin(T * k + s)
    hh = .75 + .25 * heat
    flame(c, -60, -10, 80, 230 * hh + 18 * f(7, 1), (0.90, 0.25, 0.12), (1.0, 0.45, 0.15), 1, 14 * f(5, 2))
    flame(c, 58, -10, 78, 210 * hh + 16 * f(6, 3), (0.90, 0.25, 0.12), (1.0, 0.45, 0.15), 1, 12 * f(4.5, 0))
    flame(c, 0, -6, 110, 300 * hh + 22 * f(5.5, 4), (0.95, 0.38, 0.12), (1.0, 0.62, 0.20), 1, 18 * f(4, 1))
    flame(c, 0, -6, 66, 190 * hh + 14 * f(8, 2), (1.0, 0.70, 0.22), (1.0, 0.93, 0.55), 1, 10 * f(6, 5))
    for i in range(7):
        ph = (T * .7 + i / 7) % 1
        spark(c, 40 * math.sin(i * 3.1 + T) , -120 - 330 * ph, 3, (1, .7, .3), (1 - ph) * .9)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def co2(c, x, y, s=1., a=1.):
    d = 62 * s
    for sgn in (-1, 1):
        for off in (-9 * s, 9 * s): rod(c, x, y + off, x + sgn * d, y + off, 9 * s, a=a)
    atom(c, x - d, y, 34 * s, O_C, O_D, a, False); atom(c, x + d, y, 34 * s, O_C, O_D, a, False); atom(c, x, y, 36 * s, C_C, C_D, a, False)

def h2o(c, x, y, s=1., a=1.):
    for sgn in (-1, 1):
        hx, hy = x + sgn * 58 * s, y + 40 * s
        rod(c, x, y, hx, hy, 12 * s, a=a); atom(c, hx, hy, 24 * s, H_C, H_D, a, False)
    atom(c, x, y, 36 * s, O_C, O_D, a, False)

def magnet(c, x, y, w, h, flip=False, a=1.):
    """a bar magnet: N half red, S half blue"""
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, x, y + h * .75, w * 1.1, .4)
    soft_shadow(c, x - w / 2, y - h / 2, w, h, 18, a=.4, spread=10, dy=6)
    halves = (('S', S_BLUE), ('N', N_RED)) if flip else (('N', N_RED), ('S', S_BLUE))
    for i, (lt, col) in enumerate(halves):
        xx = x - w / 2 + i * w / 2
        c.save(); rrect(c, x - w / 2, y - h / 2, w, h, 18); c.clip()
        c.rectangle(xx, y - h / 2, w / 2, h)
        g = cairo.LinearGradient(0, y - h / 2, 0, y + h / 2); g.add_color_stop_rgb(0, *light(col, .22)); g.add_color_stop_rgb(1, *tint(col, .7))
        c.set_source(g); c.fill(); c.restore()
        text(c, lt, xx + w / 4, y + 20, 56, CREAM, 1, 'black')
    rrect(c, x - w / 2, y - h / 2, w, h, 18); c.set_source_rgba(.05, .06, .1, .7); c.set_line_width(4); c.stroke()
    rrect(c, x - w / 2 + 10, y - h / 2 + 7, w - 20, 16, 8); c.set_source_rgba(1, 1, 1, .22); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def check(c, x, y, s, col, a):
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for colr, wd in ((tint(col, .45), 16 * s), (col, 11 * s)):
        c.set_source_rgba(*colr, a); c.set_line_width(wd)
        c.move_to(x - 22 * s, y); c.line_to(x - 6 * s, y + 18 * s); c.line_to(x + 26 * s, y - 20 * s); c.stroke()
    c.restore()

def xmark(c, x, y, s, a):
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, a); c.set_line_width(12 * s)
    c.move_to(x - 22 * s, y - 22 * s); c.line_to(x + 22 * s, y + 22 * s); c.move_to(x + 22 * s, y - 22 * s); c.line_to(x - 22 * s, y + 22 * s); c.stroke(); c.restore()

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

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tn, tc = wt(b, 'never'), wt(b, 'costs')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'BOND ENERGY', W / 2, 390, 88, GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = 'BREAKING BONDS = ENERGY OUT'
    sz = fit(c, myth, 64, 860)
    ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 515, sz, CREAM, 1 - .45 * seg(u, tc - .3, tc + .1), outline=12, sc=sc)
    wm = tw(c, myth, sz)
    strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 497, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 40, 448, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, tc - .3, tc + .15)
    text(c, 'IT COSTS ENERGY', W / 2, 630, fit(c, 'IT COSTS ENERGY', 84, 860), IN_C, kh, outline=12, sc=.6 + .4 * back(kh))
    # a bond being pulled apart from frame 0: energy pours IN, then it snaps
    kb = eout(seg(u, tc - .1, tc + .5))
    stretch = ease(seg(u, 0, tc)); vib = 6 * math.sin(T * 30) * (1 - kb)
    d = 112 + 46 * stretch + 190 * kb + vib
    flow_in(c, 540, CYA, T, (1 - .6 * kb) * clamp(u * 4))
    pair(c, 540, CYA, d, 92, O_C_PAIR, H_C_PAIR, max(0, (1 - .55 * stretch) * (1 - kb * 3)), 1, stretch)
    label(c, 'ENERGY IN', 540, 790, IN_C, seg(u, tc - .2, tc + .2), 40)

O_C_PAIR = (O_C, O_D); H_C_PAIR = (H_C, H_D)

STRIP_Y = 790
def strip(c, T, a, k1, k2, hl=0.):
    """whole picture: old bonds -> (break, energy IN) -> loose atoms -> (form, energy OUT) -> new bonds"""
    r = 30
    # stage 1: old bonds (blue-blue, coral-coral)
    pair(c, 180, STRIP_Y - 60, 34, r, H_C_PAIR, H_C_PAIR, .7, a); pair(c, 180, STRIP_Y + 60, 34, r, O_C_PAIR, O_C_PAIR, .7, a)
    text(c, 'old bonds', 180, STRIP_Y + 160, 34, SOFT, a, 'xbold')
    # stage 2: loose atoms
    for (dx, dy, P) in ((-44, -70, H_C_PAIR), (44, -50, H_C_PAIR), (-40, 50, O_C_PAIR), (46, 72, O_C_PAIR)):
        atom(c, 540 + dx + 5 * math.sin(T * 3 + dx), STRIP_Y + dy + 5 * math.cos(T * 2.5 + dy), r, *P, a * k1, False)
    text(c, 'loose atoms', 540, STRIP_Y + 160, 34, SOFT, a * k1, 'xbold')
    # stage 3: new bonds (blue-coral)
    pair(c, 900, STRIP_Y - 60, 34, r, H_C_PAIR, O_C_PAIR, .7, a * k2); pair(c, 900, STRIP_Y + 60, 34, r, O_C_PAIR, H_C_PAIR, .7, a * k2)
    text(c, 'new bonds', 900, STRIP_Y + 160, 34, SOFT, a * k2, 'xbold')
    # the energy arrows (today's part, highlighted)
    pulse = 1 + .06 * math.sin(T * 6) * hl
    arrow(c, 270, STRIP_Y, 430, STRIP_Y, IN_C, 12 * pulse, a * k1, head=30)
    text(c, 'break', 350, STRIP_Y - 40, 34, IN_C, a * k1, 'black')
    text(c, 'energy IN', 350, STRIP_Y + 60, 30, IN_C, a * k1, 'xbold')
    arrow(c, 640, STRIP_Y, 800, STRIP_Y, OUT_C, 12 * pulse, a * k2, head=30)
    text(c, 'form', 720, STRIP_Y - 40, 34, OUT_C, a * k2, 'black')
    text(c, 'energy OUT', 720, STRIP_Y + 60, 30, OUT_C, a * k2, 'xbold')
    if hl > 0:
        c.save(); c.set_dash([14, 10]); c.set_line_width(4)
        for x0 in (262, 632):
            rrect(c, x0, STRIP_Y - 92, 176, 186, 26); c.set_source_rgba(*GOLD, .8 * hl * a); c.stroke()
        c.restore()

def sc_big(c, u, D, b, T):
    tb, tf = wt(b, 'break'), wt(b, 'form')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    text(c, 'EVERY REACTION', W / 2, 415, 60, SOFT, seg(u, .1, .5), 'black', spacing=3)
    kt = seg(u, .5, .9)
    text(c, 'IS A BOND TRADE', W / 2, 500, fit(c, 'IS A BOND TRADE', 76, 860), GOLD, kt, outline=12, sc=.6 + .4 * back(kt))
    k1 = seg(u, tb - .4, tb + .1); k2 = seg(u, tf - .4, tf + .1)
    strip(c, T, clamp(k * 1.5), k1, k2, seg(u, tf + .2, tf + .6))
    kd = seg(u, tf + .2, tf + .6)
    if kd > 0:
        c.save(); c.set_dash([14, 10]); rrect(c, 120, 1060, 840, 82, 41); c.set_source_rgba(*GOLD, .9 * kd); c.set_line_width(4); c.stroke(); c.restore()
        s = 'TODAY: where the heat comes from'
        text(c, s, 540, 1114, fit(c, s, 40, 780, 'xbold'), CREAM, kd, 'xbold')

def sc_quiz(c, u, D, b, T):
    k = seg(u, 0, .4)
    pill(c, 'PAUSE & PREDICT', W / 2, 290, 36, GOLD, INK, k, .7 + .3 * back(k))
    text(c, "Where does a fire's", W / 2, 400, 66, CREAM, seg(u, .05, .4), outline=12)
    text(c, 'heat come from?', W / 2, 480, 66, GOLD, seg(u, .25, .6), outline=12)
    campfire(c, 540, 930, T, seg(u, 0, .35), .82 + .03 * math.sin(T * 2))
    ka = seg(u, .5, .85); kb = seg(u, .7, 1.05)
    option(c, 'A  breaking bonds', 300, 1110, IN_C, ka, .6 + .4 * back(ka))
    option(c, 'B  making bonds', 780, 1110, OUT_C, kb, .6 + .4 * back(kb))
    # countdown after the question is spoken
    t0 = b['lead'] + b['dur'] + .05; t1 = D - .05
    kc = seg(u, t0 - .15, t0 + .1)
    if kc > 0:
        p = seg(u, t0, t1); n = max(1, 3 - int(p * 3))
        ring(c, 885, 640, 74, 1 - p, n, kc * (1 - seg(u, t1 - .05, t1)))

def sc_answer(c, u, D, b, T):
    tm, tn, tr = wt(b, 'making'), wt(b, 'new'), wt(b, 'releases')
    km = seg(u, tm - .2, tm + .25)
    shk = shake(u, tm, .45, 10)
    option(c, 'A  breaking bonds', 300 + shk, 1110, IN_C, 1 - .55 * km, 1 - .1 * km)
    xmark(c, 300 + shk, 1030, 1.2, km)
    option(c, 'B  making bonds', 780, 1110, OUT_C, 1, 1 + .1 * back(km))
    check(c, 780, 1030, 1.5, GREEN_OK, km)
    text(c, 'MAKING BONDS', W / 2, 360, fit(c, 'MAKING BONDS', 92, 860), GOLD, seg(u, tm - .2, tm + .2), outline=12, sc=.6 + .4 * back(seg(u, tm - .2, tm + .3)))
    kr = seg(u, tr - .3, tr + .1)
    text(c, '= ENERGY OUT', W / 2, 470, fit(c, '= ENERGY OUT', 76, 860), CREAM, kr, outline=12, sc=.6 + .4 * back(kr))
    # two loose atoms snap together; energy bursts out
    ks = eout(seg(u, tn - .35, tn + .05))
    d = lerp(300, 112, ks) + 8 * math.sin(T * 3) * (1 - ks)
    bk = seg(u, tn + .05, tn + 1.3)
    burst(c, 540, 790, bk, 1, R=360)
    pair(c, 540, 790, d, 92, H_C_PAIR, O_C_PAIR, ks if ks > .97 else 0, 1)
    if bk > 0:
        for i in range(8):
            ang = i * math.pi / 4 + .4; rr = 150 + 30 * math.sin(T * 4 + i)
            arrow(c, 540 + math.cos(ang) * rr, 790 + math.sin(ang) * rr * .75, 540 + math.cos(ang) * (rr + 90), 790 + math.sin(ang) * (rr + 90) * .75, OUT_C, 7, .8 * seg(bk, 0, .2) * (1 - .6 * seg(u, D - .5, D)), head=20)

def thermometer(c, x, y, lvl, a=1.):
    if a <= .01: return
    c.save(); c.push_group()
    rrect(c, x - 34, y - 330, 68, 360, 34); c.set_source_rgba(*CARD, 1); c.fill_preserve(); c.set_source_rgba(*SOFT, .8); c.set_line_width(5); c.stroke()
    c.arc(x, y + 40, 62, 0, 2 * math.pi); c.set_source_rgb(*CARD); c.fill_preserve(); c.set_source_rgba(*SOFT, .8); c.stroke()
    col = mix(IN_C, RED, clamp(lvl))
    sphere(c, x, y + 40, 48, col, tint(col, .5))
    top = y + 10 - 300 * clamp(lvl)
    rrect(c, x - 16, top, 32, y + 20 - top, 16); c.set_source_rgb(*col); c.fill()
    for i in range(6):
        yy = y - 30 - i * 50; c.move_to(x + 34, yy); c.line_to(x + 58, yy); c.set_source_rgba(*SOFT, .7); c.set_line_width(4); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def sc_hook2(c, u, D, b, T):
    te, tr = wt(b, 'exam'), wt(b, 'release')
    pill(c, 'ON THE AP CHEM EXAM', W / 2, 330, 46, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tr - .6, tr - .1)
    text(c, 'WHEN DOES IT', W / 2, 500, fit(c, 'WHEN DOES IT', 92, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))
    text(c, 'RELEASE HEAT?', W / 2, 600, fit(c, 'RELEASE HEAT?', 100, 860), GOLD, kw, outline=14, sc=.6 + .4 * back(kw))
    k = seg(u, 0, .5)
    lvl = .25 + .55 * ease(seg(u, .3, D)) + .04 * math.sin(T * 4)
    thermometer(c, 540, 1010, lvl, k)
    for i in range(3):
        kq = seg(u, tr - .3 + i * .1, tr + i * .1)
        text(c, '?', 380 + i * 160 + (0 if i != 1 else 160), 760 + 20 * math.sin(T * 3 + i), 72, GOLD, kq, 'black', outline=10, sc=.6 + .4 * back(kq))

def sc_magnets(c, u, D, b, T):
    tp, ts = wt(b, 'pulling'), wt(b, 'snapping')
    k = seg(u, 0, .4)
    text(c, 'BONDS ACT LIKE', W / 2, 330, 64, CREAM, k, outline=12)
    text(c, 'MAGNETS', W / 2, 420, 88, GOLD, k, outline=12, sc=.7 + .3 * back(k))
    sep = ease(seg(u, tp - .2, tp + .7)) * (1 - eout(seg(u, ts - .15, ts + .12)))
    snap = seg(u, ts + .12, ts + 1.2)
    my = 600; ay = 900
    gap = 6 + 250 * sep
    magnet(c, 540 - gap / 2 - 130, my, 260, 96, False, k)
    magnet(c, 540 + gap / 2 + 130, my, 260, 96, False, k)
    pin = sep * (1 - seg(u, ts - .15, ts))
    if pin > .05:
        arrow(c, 540 - gap / 2 - 300, my, 540 - gap / 2 - 420, my, IN_C, 10, pin, head=26)
        arrow(c, 540 + gap / 2 + 300, my, 540 + gap / 2 + 420, my, IN_C, 10, pin, head=26)
    burst(c, 540, my, snap, .9, R=240)
    # the same thing with two atoms
    d = 112 + 150 * sep + 5 * math.sin(T * 30) * sep * (1 - snap)
    if sep > .05 and snap == 0: flow_in(c, 540, ay, T, sep, R=200)
    burst(c, 540, ay, snap, 1, R=280)
    pair(c, 540, ay, d, 84, O_C_PAIR, H_C_PAIR, (1 - sep) if sep < .7 else 0, k)
    kl1 = seg(u, tp - .1, tp + .3) * (1 - seg(u, ts - .4, ts - .1))
    label(c, 'pull apart: energy IN', 540, 1110, IN_C, kl1, 40)
    label(c, 'snap together: energy OUT', 540, 1110, OUT_C, seg(u, ts, ts + .3), 40)

def sc_net(c, u, D, b, T):
    ts, tm, to = wt(b, 'stronger'), wt(b, 'more'), wt(b, 'out')
    k = seg(u, 0, .4)
    text(c, 'ENERGY IN vs OUT', W / 2, 330, fit(c, 'ENERGY IN vs OUT', 76, 860), CREAM, k, outline=12, sc=.7 + .3 * back(k))
    kst = seg(u, ts - .3, ts + .1)
    text(c, 'new bonds stronger', W / 2, 420, 50, GOLD, kst, 'xbold')
    base = 1060; hin = 300 * eout(seg(u, .1, .8)); hout = 480 * eout(seg(u, ts - .3, ts + .6))
    for x, hh, col, lab1 in ((330, hin, IN_C, 'IN'), (750, hout, OUT_C, 'OUT')):
        if hh > 2:
            c.save(); c.push_group()
            soft_shadow(c, x - 100, base - hh, 200, hh, 20, a=.4, spread=12, dy=8)
            rrect(c, x - 100, base - hh, 200, hh, 20)
            g = cairo.LinearGradient(x - 100, 0, x + 100, 0); g.add_color_stop_rgb(0, *light(col, .2)); g.add_color_stop_rgb(1, *tint(col, .7))
            c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(col, .5)); c.set_line_width(4); c.stroke()
            rrect(c, x - 88, base - hh + 10, 24, hh - 20, 12); c.set_source_rgba(1, 1, 1, .22); c.fill()
            c.pop_group_to_source(); c.paint(); c.restore()
            text(c, lab1, x, base - hh + 64, 52, INK, seg(hh, 60, 120), 'black')
    c.set_source_rgba(*SOFT, .7 * k); c.set_line_width(5); c.move_to(160, base + 2); c.line_to(920, base + 2); c.stroke()
    text(c, 'break old', 330, base + 60, 36, IN_C, k, 'xbold'); text(c, 'form new', 750, base + 60, 36, OUT_C, seg(u, ts - .3, ts + .1), 'xbold')
    kx = seg(u, tm - .2, to + .1)
    if kx > 0:
        c.save(); c.set_dash([10, 8]); c.set_source_rgba(*SOFT, .8 * kx); c.set_line_width(4)
        c.move_to(230, base - 300); c.line_to(860, base - 300); c.stroke(); c.restore()
        rrect(c, 652, base - 480, 196, 180, 20); c.set_source_rgba(1, .55, .2, .35 * kx * (.8 + .2 * math.sin(T * 6))); c.fill()
        label(c, 'extra = HEAT', 540, base - 560 + 0 * kx, (1.0, 0.62, 0.25), kx, 42)
        arrow(c, 640, base - 535, 700, base - 470, (1.0, 0.62, 0.25), 8, kx, head=22)
        for i in range(6):
            ph = (T * .8 + i / 6) % 1
            spark(c, 690 + i * 22, base - 480 - 120 * ph, 4, (1, .65, .3), kx * (1 - ph))

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 640); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -280, 960, 560, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "THAT'S AN", 0, -160, 58, SOFT, clamp(k * 2), spacing=3)
    text(c, 'EXOTHERMIC', 0, -40, fit(c, 'EXOTHERMIC', 130, 880), GOLD, clamp(k * 2), spacing=2)
    text(c, 'REACTION', 0, 60, 80, CREAM, clamp(k * 2), spacing=3)
    text(c, 'energy OUT > energy IN', 0, 160, fit(c, 'energy OUT > energy IN', 50, 860, 'xbold'), GOLD, seg(u, .4, .8), 'xbold')
    text(c, 'so it releases heat', 0, 225, 44, CREAM, seg(u, .7, 1.1), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 640 + math.sin(ang) * rr * .62, 5, (GOLD, SKYBLUE, (1, .6, .3))[i % 3], a)

def rule_rows(c, y1, y2, a, k1, k2, T, x0=150, wide=820, size=52):
    """two rows: atoms splitting (energy IN) and atoms joining (energy OUT)"""
    # row 1: breaking
    d1 = 40 + 26 * math.sin(T * 2) ** 2
    flow_in(c, x0 + 60, y1, T, a * k1, R=110, n=8)
    pair(c, x0 + 60, y1, d1 + 20, 30, O_C_PAIR, H_C_PAIR, 0, a * k1)
    text(c, 'Breaking bonds', x0 + 170, y1 - 8, fit(c, 'Breaking bonds', size, wide - 200), CREAM, a * k1, 'black', 'left')
    text(c, 'absorbs energy (energy IN)', x0 + 170, y1 + 50, fit(c, 'absorbs energy (energy IN)', 38, wide - 200, 'xbold'), IN_C, a * k1, 'xbold', 'left')
    # row 2: making
    burst(c, x0 + 60, y2, (T * .8) % 1, a * k2 * .8, n=10, R=90)
    pair(c, x0 + 60, y2, 36, 30, H_C_PAIR, O_C_PAIR, .7, a * k2)
    text(c, 'Making bonds', x0 + 170, y2 - 8, fit(c, 'Making bonds', size, wide - 200), CREAM, a * k2, 'black', 'left')
    text(c, 'releases energy (energy OUT)', x0 + 170, y2 + 50, fit(c, 'releases energy (energy OUT)', 38, wide - 200, 'xbold'), OUT_C, a * k2, 'xbold', 'left')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    tb, tm = wt(b, 'breaking'), wt(b, 'making')
    c.save(); c.translate(W / 2, 700); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -700)
    card(c, 90, 380, 900, 700, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 380, 38, GOLD, INK, clamp(k * 1.5))
    text(c, 'Bond energy', W / 2, 500, 64, GOLD, clamp(k * 1.5), 'black')
    rule_rows(c, 660, 900, clamp(k * 1.5), seg(u, tb - .3, tb + .1), seg(u, tm - .3, tm + .1), T)
    c.restore()

def sc_callback(c, u, D, b, T):
    tf, ts, tc = wt(b, 'fires'), wt(b, 'strong'), wt(b, 'carbon')
    k = seg(u, 0, .4)
    text(c, "FIRE'S HEAT", W / 2, 330, 84, CREAM, seg(u, tf - .2, tf + .2), outline=12)
    kc = seg(u, tc - .3, tc + .2)
    text(c, '= NEW BONDS IN CO₂ + H₂O', W / 2, 425, fit(c, '= NEW BONDS IN CO₂ + H₂O', 64, 880), GOLD, kc, outline=12, sc=.6 + .4 * back(kc))
    campfire(c, 540, 1030, T, k, .78)
    # product molecules rise out of the flames; each one flashes as its bonds form
    km = seg(u, ts - .4, ts + .2)
    for i, (fn, x0) in enumerate(((co2, 300), (h2o, 800), (h2o, 300), (co2, 790))):
        ph = (u * .22 + i * .25) % 1
        y = 860 - 300 * ph; x = x0 + 30 * math.sin(T + i)
        a = km * math.sin(math.pi * min(1, ph * 1.3)) if ph < .77 else km * (1 - ph) * 4
        burst(c, x, y, (ph * 3) % 1 if ph < .33 else 1, a * .7, n=10, R=110)
        fn(c, x, y, .9, clamp(a))
    kz = seg(u, tc, tc + .6)
    s = 'old bonds break → new bonds form → heat'
    text(c, s, W / 2, 1165, fit(c, s, 38, 860, 'xbold'), SOFT, kz, 'xbold')

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 540, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    s1, s2 = 'Break bonds = energy IN', 'Make bonds = energy OUT'
    text(c, 'Bond energy', W / 2, 395, 56, GOLD, a, 'black')
    rule_rows(c, 520, 700, a, 1, 1, T, x0=140, wide=840, size=48)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 955, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next chem exam', W / 2, 1040, 56, light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free chemistry questions → link in bio'
    text(c, hub, W / 2, 1140, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'quiz': sc_quiz, 'answer': sc_answer, 'hook2': sc_hook2, 'magnets': sc_magnets, 'net': sc_net,
          'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .05, 'big': .1, 'quiz': 2.0, 'answer': .35, 'hook2': .05, 'magnets': .3, 'net': .3, 'title': .6, 'rule': .3, 'callback': .3, 'cta': 1.8}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': IN_C, 'big': TEAL, 'quiz': (1.0, 0.55, 0.25), 'answer': GOLD, 'hook2': RED, 'magnets': SKYBLUE, 'net': GOLD, 'title': GOLD,
        'rule': GOLD, 'callback': (1.0, 0.55, 0.25), 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'quiz': 0.0, 'answer': 0.0, 'hook2': 0.0, 'magnets': 0.0, 'net': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}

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
EMPH = {'bond', 'bonds', 'energy', 'costs', 'never', 'trades', 'break', 'form', 'heat', 'fires', 'making', 'new', 'exam', 'magnets', 'apart', 'together', 'stronger', 'exothermic', 'absorbs', 'releases', 'carbon', 'water', 'ap'}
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
