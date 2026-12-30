"""Episode 036 — Gas pressure and the kinetic molecular theory: why a balloon shrinks in the cold (AP Chem Unit 3; format C, quiz; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 036 — Gas pressure / kinetic molecular theory: why a balloon shrinks in the cold (format C, quiz). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
HEAT = (0.98, 0.52, 0.28)
COLDC = (0.55, 0.80, 1.0)
BAL, BAL_D = (0.93, 0.32, 0.36), (0.55, 0.10, 0.16)       # balloon: coral red
AP_LABEL = 'AP CHEM · UNIT 3'
SX0, SX1, SY0, SY1 = 80, 1000, 450, 1150      # car panel
BX, BY = 560, 700                               # balloon centre in the car

def badge(c, a=1.):
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, a, 1, 'xbold', 22)

def head(c, s, y, size, col, k, maxw=900):
    text(c, s, W / 2, y, fit(c, s, size, maxw), col, k, outline=12, sc=.65 + .35 * back(k))

# ---------------------------------------------------------------- particle paths (precomputed bouncing, unit speed)
DS = .004; SMAX = 90.
def _sim(shape, n, seed, rp=.07):
    rng = np.random.default_rng(seed); steps = int(SMAX / DS); out = []
    for _ in range(n):
        if shape == 'circle':
            r0 = math.sqrt(rng.uniform(0, 1)) * (1 - rp - .02); a0 = rng.uniform(0, 2 * math.pi); p = np.array([r0 * math.cos(a0), r0 * math.sin(a0)])
        else:
            p = rng.uniform(-1 + rp, 1 - rp, 2)
        an = rng.uniform(0, 2 * math.pi); d = np.array([math.cos(an), math.sin(an)])
        P = np.zeros((steps, 2)); hits = []
        for i in range(steps):
            p = p + d * DS
            if shape == 'circle':
                r = math.hypot(*p)
                if r > 1 - rp:
                    nrm = p / r; d = d - 2 * (d @ nrm) * nrm; p = nrm * (1 - rp); hits.append(i)
            else:
                for k in range(2):
                    if abs(p[k]) > 1 - rp: d[k] = -d[k]; p[k] = math.copysign(1 - rp, p[k]); hits.append(i)
            P[i] = p
        out.append((P, np.array(hits, dtype=np.int64)))
    return out
PC = _sim('circle', 14, 3)
PB = _sim('square', 18, 8)

def ppos(tr, s):
    P, _ = tr; i = int(s / DS) % len(P); return P[i], i

def recent_hit(tr, i, win):
    _, h = tr
    j = np.searchsorted(h, i, side='right') - 1
    if j < 0: return None
    age = (i - h[j]) * DS
    return (h[j], age) if age < win else None

def integ(T, v0, v1, a, b):
    """distance travelled at time T when speed eases linearly from v0 (before a) to v1 (after b)"""
    if T <= a: return v0 * T
    s = v0 * a
    if T <= b: x = T - a; return s + v0 * x + (v1 - v0) * x * x / (2 * (b - a))
    return s + (v0 + v1) / 2 * (b - a) + v1 * (T - b)

def pcol(heat): return mix(COLDC, HEAT, clamp(heat))

def particles(c, trs, cx, cy, rx, ry, s, heat, a=1., trail=.25, flash=0., r=13, shape='circle'):
    """draw bouncing gas particles; s = distance travelled (unit radii); heat 0 = blue/cold, 1 = orange/hot"""
    if a <= .01: return
    col = pcol(heat)
    for j, tr in enumerate(trs):
        (x, y), i = ppos(tr, s + j * 3.7)
        X, Y = cx + x * rx, cy + y * ry
        if trail > 0:
            c.new_path()
            for q in range(6):
                (x2, y2), _ = ppos(tr, max(0, s + j * 3.7 - trail * q / 5))
                c.line_to(cx + x2 * rx, cy + y2 * ry)
            c.set_source_rgba(*col, .28 * a); c.set_line_width(r * 1.1); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
        if flash > 0:
            h = recent_hit(tr, i, .22)
            if h:
                (hx, hy) = tr[0][h[0]]; k = 1 - h[1] / .22
                if shape == 'circle':
                    nn = math.hypot(hx, hy) or 1; ex, ey = hx / nn, hy / nn
                else:
                    ex, ey = (math.copysign(1, hx), 0) if abs(hx) > abs(hy) else (0, math.copysign(1, hy))
                bx_, by_ = cx + ex * rx, cy + ey * ry
                c.set_source_rgba(*light(GOLD, .3), .8 * k * a * flash); c.set_line_width(5); c.arc(bx_, by_, 10 + 26 * (1 - k), 0, 2 * math.pi); c.stroke()
        sphere(c, X, Y, r, col, tint(col, .45), a)

# ---------------------------------------------------------------- balloon (shaded, knot, string; optional see-through view)
def balloon(c, x, y, R, a=1., inside=0., s=0., heat=0., trail=.2, flash=0., col=BAL, dark=BAL_D, string=True):
    if a <= .01 or R < 4: return
    ry = R * 1.14
    c.save(); c.push_group()
    if string:
        c.new_path(); c.move_to(x, y + ry + 16)
        c.curve_to(x + 24, y + ry + 70, x - 20, y + ry + 120, x + 6, y + ry + 190)
        c.set_source_rgba(*SOFT, .8); c.set_line_width(4); c.stroke()
    # knot
    c.new_path(); c.move_to(x - 13, y + ry + 20); c.line_to(x + 13, y + ry + 20); c.line_to(x, y + ry - 4); c.close_path()
    c.set_source_rgb(*tint(col, .75)); c.fill()
    c.save(); c.translate(x, y); c.scale(1, 1.14)
    rg = cairo.RadialGradient(-R * .35, -R * .45, R * .08, 0, 0, R * 1.08)
    rg.add_color_stop_rgba(0, *light(col, .5), 1 - .72 * inside); rg.add_color_stop_rgba(.55, *col, 1 - .72 * inside); rg.add_color_stop_rgba(1, *dark, 1 - .62 * inside)
    c.arc(0, 0, R, 0, 2 * math.pi); c.set_source(rg); c.fill()
    c.restore()
    if inside > .01:
        c.save(); c.translate(x, y); c.scale(1, 1.14); c.arc(0, 0, R - 2, 0, 2 * math.pi); c.restore(); c.clip()
        particles(c, PC, x, y, R, ry, s, heat, inside, trail, flash, r=max(7, R * .075))
        c.reset_clip()
    c.save(); c.translate(x, y); c.scale(1, 1.14); c.arc(0, 0, R, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*tint(dark, .8), 1); c.set_line_width(max(3, R * .03)); c.stroke()
    c.save(); c.translate(x - R * .42, y - R * .55); c.rotate(-.6); c.scale(1, .55); c.arc(0, 0, R * .2, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .55); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

# ---------------------------------------------------------------- the everyday scene: inside a parked car on a freezing night
SNOW = [(RNG.uniform(0, 1), RNG.uniform(0, 1), RNG.uniform(.5, 1.2)) for _ in range(46)]
def car(c, T, a=1., temp='20°F', tcol=COLDC):
    if a <= .01: return
    c.save(); c.push_group()
    soft_shadow(c, SX0, SY0, SX1 - SX0, SY1 - SY0, 40)
    c.save(); rrect(c, SX0, SY0, SX1 - SX0, SY1 - SY0, 40); win = c.copy_path(); c.clip()
    g = cairo.LinearGradient(0, SY0, 0, 900); g.add_color_stop_rgb(0, 0.05, 0.08, 0.20); g.add_color_stop_rgb(1, 0.16, 0.24, 0.42)
    c.rectangle(SX0, SY0, SX1 - SX0, 900 - SY0); c.set_source(g); c.fill()
    for lx, ly, lr in ((230, 760, 90), (820, 730, 70), (520, 800, 60)):      # far street lights (blurred)
        gl = cairo.RadialGradient(lx, ly, 2, lx, ly, lr); gl.add_color_stop_rgba(0, 1, .85, .55, .35); gl.add_color_stop_rgba(1, 1, .85, .55, 0)
        c.set_source(gl); c.arc(lx, ly, lr, 0, 2 * math.pi); c.fill()
    c.new_path(); c.move_to(SX0, 900)                                         # snowy ground outside
    for i in range(21): xx = SX0 + (SX1 - SX0) * i / 20; c.line_to(xx, 832 + 10 * math.sin(xx * .012))
    c.line_to(SX1, 900); c.close_path(); c.set_source_rgba(0.78, 0.84, 0.95, .55); c.fill()
    for sx, sy, sd in SNOW:                                                   # falling snow, two depths
        xx = SX0 + ((sx * 920 + math.sin(T * .8 + sy * 9) * 18 * sd) % 920); yy = SY0 + ((sy * 450 + T * 60 * sd) % 450)
        c.set_source_rgba(1, 1, 1, .55 * sd); c.arc(xx, yy, 3.2 * sd, 0, 2 * math.pi); c.fill()
    for fx, fy in ((SX0, SY0), (SX1, SY0), (SX0, 900), (SX1, 900)):          # frost creeping in from the corners
        fg = cairo.RadialGradient(fx, fy, 10, fx, fy, 260); fg.add_color_stop_rgba(0, .92, .96, 1, .55); fg.add_color_stop_rgba(1, .92, .96, 1, 0)
        c.set_source(fg); c.rectangle(SX0, SY0, SX1 - SX0, 900 - SY0); c.fill()
    # car interior: roof band, pillars, dashboard
    c.set_source_rgb(0.07, 0.08, 0.11)
    c.rectangle(SX0, SY0, SX1 - SX0, 46); c.fill()
    c.move_to(SX0, SY0); c.line_to(SX0 + 110, SY0); c.line_to(SX0 + 30, 900); c.line_to(SX0, 900); c.close_path(); c.fill()
    c.move_to(SX1, SY0); c.line_to(SX1 - 110, SY0); c.line_to(SX1 - 30, 900); c.line_to(SX1, 900); c.close_path(); c.fill()
    c.set_source_rgba(1, 1, 1, .06); c.set_line_width(3); c.move_to(SX0 + 110, SY0 + 46); c.line_to(SX1 - 110, SY0 + 46); c.stroke()
    g = cairo.LinearGradient(0, 880, 0, SY1); g.add_color_stop_rgb(0, 0.22, 0.24, 0.30); g.add_color_stop_rgb(.15, 0.13, 0.14, 0.19); g.add_color_stop_rgb(1, 0.05, 0.06, 0.08)
    c.new_path(); c.move_to(SX0, SY1); c.line_to(SX0, 930); c.curve_to(300, 870, 780, 870, SX1, 930); c.line_to(SX1, SY1); c.close_path(); c.set_source(g); c.fill()
    c.move_to(SX0, 930); c.curve_to(300, 870, 780, 870, SX1, 930); c.set_source_rgba(1, 1, 1, .16); c.set_line_width(4); c.stroke()
    c.save(); c.set_line_width(34); c.set_source_rgb(0.04, 0.05, 0.07); c.arc(230, 1120, 170, math.pi * 1.08, math.pi * 1.92); c.stroke()
    c.set_line_width(4); c.set_source_rgba(1, 1, 1, .1); c.arc(230, 1120, 186, math.pi * 1.1, math.pi * 1.9); c.stroke(); c.restore()
    # dashboard temperature display
    card(c, 700, 960, 220, 96, 1, (0.05, 0.07, 0.10), tint(tcol, .6), r=22)
    text(c, temp, 810, 1027, 58, tcol, 1, 'black')
    c.restore()
    c.append_path(win); c.set_source_rgba(*light(SOFT, .2), .55); c.set_line_width(5); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def bob(T, k=6): return math.sin(T * 1.3) * k

# ---------------------------------------------------------------- box of gas (the whole picture)
def gasbox(c, cx, cy, w, h, s, heat, k=1., flash=1., trail=.3, push=0., r=15):
    if k <= .01: return
    c.save(); c.push_group()
    card(c, cx - w / 2, cy - h / 2, w, h, 1, (0.10, 0.15, 0.24), light(SOFT, .1), r=26)
    rrect(c, cx - w / 2 + 10, cy - h / 2 + 10, w - 20, h - 20, 18); c.set_source_rgba(1, 1, 1, .03); c.fill()
    particles(c, PB, cx, cy, w / 2 - 14, h / 2 - 14, s, heat, 1, trail, flash, r=r, shape='square')
    if push > .01:
        for (x0, y0, x1, y1) in ((cx + w / 2 + 14, cy, cx + w / 2 + 84, cy), (cx - w / 2 - 14, cy, cx - w / 2 - 84, cy),
                                 (cx, cy - h / 2 - 14, cx, cy - h / 2 - 74)):
            arrow(c, x0, y0, lerp(x0, x1, eout(push)), lerp(y0, y1, eout(push)), GOLD, 10, push)
    c.pop_group_to_source(); c.paint_with_alpha(k); c.restore()

def thermo(c, x, y, lvl, k, col=HEAT):
    """thermometer: tube top at y, bulb at y + 420; lvl 0-1"""
    if k <= .01: return
    c.save(); c.push_group()
    soft_shadow(c, x - 40, y, 80, 470, 40, a=.4)
    rrect(c, x - 34, y, 68, 430, 34); c.set_source_rgb(*light(CARD, .12)); c.fill_preserve(); c.set_source_rgba(*SOFT, .6); c.set_line_width(4); c.stroke()
    top = lerp(y + 380, y + 40, lvl)
    rrect(c, x - 16, top, 32, y + 430 - top, 16); c.set_source_rgb(*col); c.fill()
    sphere(c, x, y + 440, 58, col, tint(col, .5))
    for i in range(6): c.move_to(x + 34, y + 60 + i * 60); c.line_to(x + 58, y + 60 + i * 60)
    c.set_source_rgba(*SOFT, .7); c.set_line_width(4); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(k); c.restore()

# ---------------------------------------------------------------- scenes
R_FULL, R_COLD = 168, 118
V_WARM, V_COLD = 1.15, .32

def sc_moment(c, u, D, b, T):
    badge(c)
    head(c, 'A COLD CAR', 400, 112, CREAM, max(.001, back(seg(u, -.4, .25))) if u < .25 else 1)
    car(c, T)
    R = lerp(R_FULL, R_COLD, ease(seg(u, .1, 1.7)))
    balloon(c, BX, BY + bob(T), R)
    ks = seg(u, wt(b, 'shrinks') - .25, wt(b, 'shrinks') + .15)
    pill(c, 'IT SHRINKS', 820, 560, 40, COLDC, INK, ks, .6 + .4 * back(ks))
    kb = seg(u, .6, 1.0)
    pill(c, 'GAS PRESSURE', W / 2, 1200, 34, SOFT, INK, kb, .7 + .3 * back(kb), 'black', 24)

def sc_why(c, u, D, b, T):
    tw2, ts = wt(b, 'heres'), wt(b, 'slows')
    badge(c)
    head(c, "HERE'S WHY", 400, 84, GOLD, seg(u, tw2 - .45, tw2))
    car(c, T)
    ki = ease(seg(u, ts - .8, ts - .1))
    s = integ(T, 1.0, V_COLD, b['t0'] + ts - .3, b['t0'] + ts + .9)
    balloon(c, BX, BY + bob(T), R_COLD, inside=ki, s=s, heat=.0, trail=.15)
    k = seg(u, ts - .2, ts + .3)
    pill(c, 'COLD = SLOWER PARTICLES', W / 2, 520, 34, COLDC, INK, k, .7 + .3 * back(k), 'black', 24)
    pill(c, 'GAS PRESSURE', W / 2, 1200, 34, SOFT, INK, 1, 1, 'black', 24)

def sc_bridge(c, u, D, b, T):
    tg, tw_ = wt(b, 'gas'), wt(b, 'work')
    badge(c)
    c.save(); c.translate(540, 900); s = 1 - .25 * ease(seg(u, 0, .6)); c.scale(s, s); c.translate(-540, -900)
    c.push_group(); car(c, T); balloon(c, BX, BY + bob(T), R_COLD, inside=1, s=V_COLD * T, trail=.15)
    c.pop_group_to_source(); c.paint_with_alpha(1 - .6 * ease(seg(u, 0, .6)))
    c.restore()
    head(c, 'HOW DOES', 420, 70, SOFT, seg(u, tg - .6, tg - .2))
    head(c, 'GAS PRESSURE WORK?', 545, 104, GOLD, seg(u, tg - .3, tw_ + .1))

def sc_big(c, u, D, b, T):
    tp, tc, tw_ = wt(b, 'pressure'), wt(b, 'crashing'), wt(b, 'walls')
    k = seg(u, 0, .35)
    pill(c, 'THE BIG PICTURE', W / 2, 340, 40, CREAM, INK, k, .7 + .3 * back(k))
    head(c, 'PRESSURE = HITS ON THE WALLS', 450, 70, CREAM, seg(u, tp - .3, tp + .2))
    gasbox(c, W / 2, 800, 620, 470, V_WARM * T, .55, back(seg(u, 0, .4)) if u < .4 else 1, flash=seg(u, tc - .3, tc), push=seg(u, tw_ - .3, tw_ + .2))
    kl = seg(u, tc - .2, tc + .2)
    pill(c, 'GAS PARTICLES', W / 2, 1110, 34, SOFT, INK, kl, .7 + .3 * back(kl), 'black', 24)

QL, QR, QY = 300, 780, 760
def two_rooms(c, T, u, grow=0., k=1., ghost=0.):
    card(c, QL - 200, QY - 220, 400, 440, k, (0.08, 0.13, 0.25), tint(COLDC, .7), r=30)
    card(c, QR - 200, QY - 220, 400, 440, k, (0.25, 0.15, 0.10), tint(HEAT, .7), r=30)
    text(c, 'COLD CAR', QL, QY - 160, 40, COLDC, k, 'black')
    text(c, 'WARM ROOM', QR, QY - 160, 40, HEAT, k, 'black')
    text(c, '20°F', QL, QY + 190, 44, COLDC, k, 'black'); text(c, '70°F', QR, QY + 190, 44, HEAT, k, 'black')
    balloon(c, QL, QY - 20 + bob(T, 4), R_COLD * .62, k, string=False)
    if ghost > .01 and grow < .01:
        c.save(); c.set_dash([14, 10]); c.set_source_rgba(*SOFT, .7 * ghost); c.set_line_width(5)
        c.save(); c.translate(QR, QY - 20); c.scale(1, 1.14); c.arc(0, 0, R_COLD * .62, 0, 2 * math.pi); c.restore(); c.stroke(); c.restore()
        text(c, '?', QR, QY + 20, 120, GOLD, ghost, 'black', outline=10)
    if grow > .01:
        balloon(c, QR, QY - 20 + bob(T, 4), lerp(R_COLD, R_FULL, eout(grow)) * .62, 1, string=False)
    arrow(c, QL + 150, QY + 250, QR - 150, QY + 250, GOLD, 10, k)

def sc_quiz(c, u, D, b, T):
    k = seg(u, 0, .35)
    pill(c, 'PAUSE & PREDICT', W / 2, 300, 36, GOLD, INK, k, .7 + .3 * back(k))
    text(c, 'Bring it back inside.', W / 2, 400, fit(c, 'Bring it back inside.', 66, 880), CREAM, seg(u, .05, .35), outline=12)
    text(c, 'What happens?', W / 2, 480, 66, GOLD, seg(u, wt(b, 'what') - .3, wt(b, 'what')), outline=12)
    two_rooms(c, T, u, 0, seg(u, .1, .45), ghost=seg(u, .5, .9))
    ka, kb, kc = seg(u, 1.0, 1.3), seg(u, 1.15, 1.45), seg(u, 1.3, 1.6)
    option(c, 'A  shrinks more', 300, 1130, SKYBLUE, ka, .6 + .4 * back(ka))
    option(c, 'B  grows back', 780, 1130, light(GREEN_OK, .2), kb, .6 + .4 * back(kb))
    option(c, 'C  pops', W / 2, 1220, light(HEAT, .2), kc, .6 + .4 * back(kc))
    t0 = b['lead'] + b['dur'] + .05; t1 = D - .05
    p = seg(u, t0, t1); n = max(1, 3 - int(p * 3))
    ring(c, W / 2, QY - 20, 56, 1 - p, n, seg(u, t0 - .2, t0) * (1 - seg(u, t1 - .05, t1)))

def sc_answer(c, u, D, b, T):
    tg, ta = wt(b, 'grows'), wt(b, 'air')
    km = seg(u, tg - .15, tg + .2)
    text(c, 'IT GROWS BACK', W / 2, 400, fit(c, 'IT GROWS BACK', 110, 900), GREEN_OK, km, outline=14, sc=.5 + .5 * back(km))
    kt = seg(u, ta - .4, ta)
    text(c, 'same air, nothing added', W / 2, 490, fit(c, 'same air, nothing added', 56, 860, 'xbold'), CREAM, kt, 'xbold', outline=10)
    two_rooms(c, T, u, seg(u, tg - .2, tg + .9), 1)
    check(c, QR + 205, QY - 245, 1.3, GREEN_OK, km)
    option(c, 'B  grows back', 780, 1130, light(GREEN_OK, .2), 1, 1 + .06 * math.sin(math.pi * km))
    for j in range(10):
        if 0 < km < 1:
            an = j * 2 * math.pi / 10 + T; rr = 60 + 160 * eout(km)
            spark(c, QR + math.cos(an) * rr, QY - 20 + math.sin(an) * rr, 6, GREEN_OK, 1 - km)

def sc_hook2(c, u, D, b, T):
    tx, tt = wt(b, 'exam'), wt(b, 'temperature')
    pill(c, 'ON THE AP CHEM EXAM', W / 2, 340, 44, GOLD, INK, seg(u, 0, .3), .6 + .4 * back(seg(u, 0, .4)))
    kr = seg(u, .1, .5)
    head(c, 'WHAT IS TEMPERATURE?', 470, 76, CREAM, kr)
    kq = seg(u, 0, .4)
    thermo(c, W / 2, 600, .35 + .45 * ease(seg(u, tt - .3, tt + .8)), kq, mix(COLDC, HEAT, seg(u, tt - .3, tt + .8)))
    text(c, '?', 760, 820, 170, GOLD, seg(u, tt, tt + .3), 'black', outline=12)
    text(c, '?', 320, 760, 120, GOLD, seg(u, tt + .2, tt + .5), 'black', outline=10)

def sc_temp(c, u, D, b, T):
    tt, tf = wt(b, 'temperature'), wt(b, 'fast')
    head(c, 'TEMPERATURE = SPEED', 380, 80, GOLD, seg(u, tt - .3, tt + .2))
    kf = seg(u, tf - .3, tf + .2)
    text(c, 'average kinetic energy', W / 2, 470, 48, SOFT, kf, 'semi', outline=6)
    k = back(seg(u, 0, .4)) if u < .4 else 1
    gasbox(c, 290, 800, 400, 400, .3 * T, 0, k, flash=0, trail=.12, r=13)
    gasbox(c, 790, 800, 400, 400, 1.35 * T, 1, k, flash=.8, trail=.5, r=13)
    pill(c, 'COLD · SLOW', 290, 1065, 36, COLDC, INK, k, 1, 'black', 24)
    pill(c, 'HOT · FAST', 790, 1065, 36, HEAT, INK, k, 1, 'black', 24)

def sc_hits(c, u, D, b, T):
    th, to_, ts = wt(b, 'harder'), wt(b, 'often'), wt(b, 'stretches')
    head(c, 'WARMER = HARDER HITS', 380, 80, HEAT, seg(u, 0, .35))
    R = lerp(150, 225, ease(seg(u, ts - .9, ts + .5)))
    s = integ(T, .6, 1.4, b['t0'], b['t0'] + 1.0)
    balloon(c, W / 2, 760, R, inside=1, s=s, heat=1, trail=.35, flash=1, string=False)
    kh = seg(u, th - .2, th + .2); ko = seg(u, to_ - .2, to_ + .2)
    pill(c, 'HARDER', 300, 1165, 44, HEAT, INK, kh, .6 + .4 * back(kh))
    pill(c, 'MORE OFTEN', 760, 1165, 44, GOLD, INK, ko, .6 + .4 * back(ko))
    kk = seg(u, ts - .4, ts + .2)
    for an in range(8):
        a_ = an * math.pi / 4; ex, ey = math.cos(a_), math.sin(a_) * 1.14
        arrow(c, W / 2 + ex * (R + 18), 760 + ey * (R + 18), W / 2 + ex * (R + 18 + 60 * kk), 760 + ey * (R + 18 + 60 * kk), GOLD, 9, kk)

def sc_title(c, u, D, b, T):
    """title card (no captions)"""
    tk = wt(b, 'kinetic')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 760); c.scale(.8 + .16 * k, .8 + .16 * k); c.translate(-W / 2, -760)
    card(c, 60, 300, 960, 900, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'GASES · AP CHEM UNIT 3', W / 2, 395, 44, SOFT, clamp(k * 2), spacing=3)
    kf = seg(u, tk - .3, tk + .2)
    text(c, 'KINETIC', W / 2, 535, 140, GOLD, clamp(k * 2), spacing=2)
    text(c, 'MOLECULAR THEORY', W / 2, 640, fit(c, 'MOLECULAR THEORY', 96, 860), CREAM, max(.35 * clamp(k), kf), 'black', sc=.85 + .15 * back(kf))
    s2 = 'gas = fast particles + empty space'
    text(c, s2, W / 2, 725, fit(c, s2, 40, 820, 'semi'), SOFT, kf, 'semi')
    gasbox(c, W / 2, 950, 560, 330, 1.0 * T, .6, clamp(k * 1.5), flash=1, trail=.3, r=13)
    c.restore()
    for i in range(16):
        an = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        spark(c, W / 2 + math.cos(an) * rr * .92, 760 + math.sin(an) * rr, 5, (GOLD, HEAT, COLDC)[i % 3], .6 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i)))

GX0, GY0, GX1, GY1 = 210, 1120, 880, 680     # graph origin (x0, y0) and far corner (x1, y1)
def sc_rule(c, u, D, b, T):
    tp, tv, tk_ = wt(b, 'pressure'), wt(b, 'volume'), wt(b, 'kelvin'); tch = tk_ + .9
    pill(c, 'FOR YOUR EXAM', W / 2, 330, 38, GOLD, INK, seg(u, 0, .3), .7 + .3 * back(seg(u, 0, .4)))
    kp = seg(u, tp - .3, tp + .1)
    pill(c, 'CONSTANT PRESSURE', W / 2, 430, 36, SOFT, INK, kp, .7 + .3 * back(kp), 'black', 24)
    kc = seg(u, tch - .3, tch + .15)
    head(c, "CHARLES'S LAW", 540, 84, GOLD, kc)
    ka = seg(u, .25, .7)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    arrow(c, GX0, GY0, GX0, lerp(GY0, GY1 + 40, eout(ka)), SOFT, 7, ka)
    arrow(c, GX0, GY0, lerp(GX0, GX1, eout(ka)), GY0, SOFT, 7, ka)
    c.restore()
    text(c, 'VOLUME', GX0 + 20, GY1 + 60, 34, SOFT, ka, 'xbold', 'left')
    text(c, 'KELVIN TEMP', GX1, GY0 + 56, 34, SOFT, seg(u, tk_ - .3, tk_), 'xbold', 'right')
    kl = ease(seg(u, tv - .1, tk_ + .8))
    lx, ly = lerp(GX0, GX1 - 40, kl), lerp(GY0, GY1 + 110, kl)
    if kl > .01:
        c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*GOLD, 1); c.set_line_width(9)
        c.move_to(GX0, GY0); c.line_to(lx, ly); c.stroke(); c.restore()
        f = clamp((lx - GX0) / (GX1 - 40 - GX0))
        R_ = 36 + 50 * f
        balloon(c, lx - 10, ly - R_ * 1.14 - 26, R_, 1, string=False, col=mix((0.45, 0.62, 0.95), BAL, f), dark=mix((0.15, 0.25, 0.55), BAL_D, f))

def sc_callback(c, u, D, b, T):
    tc, ts = wt(b, 'cold'), wt(b, 'slower')
    badge(c, seg(u, 0, .3))
    head(c, 'A COLD CAR', 400, 96, CREAM, seg(u, tc - .4, tc))
    car(c, T)
    ki = ease(seg(u, ts - .5, ts))
    R = lerp(R_FULL, R_COLD, ease(seg(u, ts - .2, ts + 1.4)))
    s = integ(T, 1.0, V_COLD, b['t0'] + ts - .3, b['t0'] + ts + 1.0)
    balloon(c, BX, BY + bob(T), R, inside=ki * .9, s=s, heat=1 - ki, trail=.15)
    kl = seg(u, ts - .2, ts + .2)
    pill(c, 'SLOWER → PUSH LESS', W / 2, 520, 38, COLDC, INK, kl, .6 + .4 * back(kl), 'black', 26)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 110, 250, 860, 690, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, "Charles's law:", W / 2, 365, 70, GOLD, a, 'black')
    text(c, 'Volume rises with Kelvin temp', W / 2, 445, fit(c, 'Volume rises with Kelvin temp', 60, 780), CREAM, a, 'black')
    text(c, 'at constant pressure', W / 2, 515, 42, SOFT, a, 'semi')
    balloon(c, 330, 720, 62, a, string=False, col=(0.45, 0.62, 0.95), dark=(0.15, 0.25, 0.55))
    balloon(c, 730, 705, 100, a, string=False)
    text(c, 'COLD', 330, 880, 36, COLDC, a, 'black'); text(c, 'WARM', 730, 880, 36, HEAT, a, 'black')
    arrow(c, 430, 720, 600, 720, GOLD, 10, a)
    text(c, 'T↑ V↑', 515, 680, 36, GOLD, a, 'black')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1040, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next chem exam', W / 2, 1123, fit(c, 'for your next chem exam', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free chemistry questions → link in bio'
    text(c, hub, W / 2, 1210, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

B_T0 = {'moment': 0.}
SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'quiz': sc_quiz, 'answer': sc_answer, 'hook2': sc_hook2,
          'temp': sc_temp, 'hits': sc_hits, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .3, 'why': .3, 'bridge': .2, 'big': .3, 'quiz': 2.4, 'answer': .4, 'hook2': .3, 'temp': .4, 'hits': .3, 'title': .7, 'rule': .9, 'callback': .3, 'cta': 1.4}
NOCAP = {'title', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': COLDC, 'why': COLDC, 'bridge': GOLD, 'big': TEAL, 'quiz': GOLD, 'answer': GREEN_OK, 'hook2': GOLD, 'temp': HEAT, 'hits': HEAT, 'title': GOLD, 'rule': GOLD, 'callback': COLDC, 'cta': SKYBLUE}
REHOOK = {k: 0.0 for k in SCENES if k not in ('moment', 'why', 'cta')}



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
EMPH = {'balloon', 'cold', 'shrinks', 'slows', 'gas', 'pressure', 'crashing', 'walls', 'inside', 'grows', 'exam', 'temperature', 'fast', 'warmer', 'harder', 'often', 'kinetic', 'volume', 'kelvin', "charles's", 'slower', 'less', 'shrank'}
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
    if b['id'] == 'why': z += .03   # continue the moment's push-in
    if b['id'] != 'why': z += .07 * (1 - eout(seg(u, 0, .32)))   # 'why' continues the opening scene with no cut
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
    if u < .22 and b['t0'] > 0 and b['id'] != 'why':      # quick dip between beats (none into 'why': same scene)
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
