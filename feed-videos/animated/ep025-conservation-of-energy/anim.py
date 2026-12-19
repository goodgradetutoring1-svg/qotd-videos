"""Episode 025 — Conservation of energy: a roller coaster runs on height (AP Physics 1 Unit 3; format C, quiz; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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




# ================================================================ EPISODE 025 — Conservation of energy (format C, quiz). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
PE_C = GOLD; KE_C = SKYBLUE; HEAT_C = (0.97, 0.45, 0.33)
RAIL, RAIL_D = (0.93, 0.38, 0.35), (0.48, 0.13, 0.14)          # coaster rail: coral red
STEEL = (0.50, 0.58, 0.70)
CART, CART_D = (0.30, 0.62, 0.57), (0.12, 0.32, 0.30)          # cart: teal
AP_LABEL = 'AP PHYSICS 1 · UNIT 3'
GROUND = 1090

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

# ---------------------------------------------------------------- the track (base coords, 1080 wide); cosine-smoothed peaks and valleys
TRACK = [(30, 1060), (250, 560), (500, 1065), (760, 745), (950, 1050), (1090, 990)]
GHOST = [(30, 1060), (250, 560), (500, 1065), (760, 455), (950, 1050), (1090, 990)]   # "taller second hill" (impossible)
TOP_Y = 560
def ty(x, pts=TRACK):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1 or (x1, y1) == pts[-1]:
            t = clamp((x - x0) / (x1 - x0)); return y0 + (y1 - y0) * (1 - math.cos(math.pi * t)) / 2
def tslope(x, pts=TRACK):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1 or (x1, y1) == pts[-1]:
            t = clamp((x - x0) / (x1 - x0)); return (y1 - y0) * math.pi / 2 * math.sin(math.pi * t) / (x1 - x0)

def track_path(c, pts, x0=30, x1=1090, off=0):
    c.new_path()
    xs = np.arange(x0, x1 + 1, 4)
    for i, x in enumerate(xs):
        y = ty(x, pts); s = tslope(x, pts); n = math.hypot(1, s)
        px, py = x + (s / n) * off, y - off / n
        (c.move_to if i == 0 else c.line_to)(px, py)

def track(c, pts=TRACK, a=1., x0=30, x1=1090, col=RAIL, dk=RAIL_D, supports=True):
    if a <= .01: return
    c.save(); c.push_group()
    if supports:                                                    # steel supports + cross braces
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        xs = list(range(int(x0) + 30, int(x1), 56))
        for i, x in enumerate(xs):
            y = ty(x, pts)
            if GROUND - y < 30: continue
            g = cairo.LinearGradient(0, y, 0, GROUND); g.add_color_stop_rgb(0, *STEEL); g.add_color_stop_rgb(1, *tint(STEEL, .45))
            c.set_source(g); c.set_line_width(7); c.move_to(x, y + 10); c.line_to(x, GROUND); c.stroke()
            if i + 1 < len(xs):
                xn = xs[i + 1]; yn = ty(xn, pts)
                if GROUND - yn > 60 and GROUND - y > 60:
                    c.set_source_rgba(*STEEL, .45); c.set_line_width(4)
                    c.move_to(x, max(y, yn) + 20); c.line_to(xn, GROUND - 8); c.stroke()
                    c.move_to(xn, max(y, yn) + 20); c.line_to(x, GROUND - 8); c.stroke()
        for x in xs:                                                # footings
            if GROUND - ty(x, pts) >= 30: rrect(c, x - 14, GROUND - 6, 28, 12, 5); c.set_source_rgba(*tint(STEEL, .6), 1); c.fill()
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    track_path(c, pts, x0, x1, -10)                                 # lower rail
    c.set_source_rgba(*tint(dk, .8), 1); c.set_line_width(12); c.stroke()
    xs = np.arange(x0 + 6, x1, 26)                                  # ties
    c.set_line_width(6); c.set_source_rgba(*tint(STEEL, .8), 1)
    for x in xs:
        y = ty(x, pts); s = tslope(x, pts); n = math.hypot(1, s); nx, ny = s / n, -1 / n
        c.move_to(x - nx * 12, y - ny * 12); c.line_to(x + nx * 2, y + ny * 2); c.stroke()
    track_path(c, pts, x0, x1, 0)                                   # top rail
    for colr, w_ in ((dk, 15), (col, 9)):
        c.set_source_rgba(*colr, 1); c.set_line_width(w_); c.stroke_preserve()
    c.new_path(); track_path(c, pts, x0, x1, 3); c.set_source_rgba(1, 1, 1, .35); c.set_line_width(3); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def ghost_hill(c, a=1.):
    """the impossible taller second hill: red dashed rail from the valley up past the start height and down"""
    if a <= .01: return
    c.save(); c.set_dash([20, 14]); c.set_line_cap(cairo.LINE_CAP_ROUND)
    track_path(c, GHOST, 500, 950, 0); c.set_source_rgba(*RED, .9 * a); c.set_line_width(9); c.stroke()
    c.restore()

def cart(c, x, pts=TRACK, a=1., speed=0., sc=1.):
    """coaster cart riding the rail at x (rotated to the slope); speed adds motion streaks"""
    if a <= .01: return
    y = ty(x, pts); ang = math.atan(tslope(x, pts))
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(sc, sc)
    if abs(speed) > .05:                                                 # speed streaks behind
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        d = 1 if speed > 0 else -1
        for j, yy in enumerate((-78, -56, -34)):
            L = min(120, 90 * abs(speed)) * (1 - .2 * j)
            c.set_source_rgba(*SKYBLUE, .55 * a * clamp(abs(speed) * 2)); c.set_line_width(6); c.move_to(-d * 80, yy); c.line_to(-d * (80 + L), yy); c.stroke()
    c.push_group()
    soft_shadow(c, -66, -92, 132, 70, 20, a=.45, spread=10, dy=6)
    g = cairo.LinearGradient(0, -92, 0, -22); g.add_color_stop_rgb(0, *light(CART, .25)); g.add_color_stop_rgb(.6, *CART); g.add_color_stop_rgb(1, *CART_D)
    c.new_path(); c.move_to(-66, -30); c.line_to(-66, -70); c.curve_to(-66, -92, -50, -96, -28, -92); c.line_to(52, -82)
    c.curve_to(68, -80, 70, -64, 66, -30); c.close_path(); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*tint(CART_D, .75), 1); c.set_line_width(4); c.stroke()
    rrect(c, -50, -88, 70, 14, 7); c.set_source_rgba(1, 1, 1, .22); c.fill()                     # highlight
    rrect(c, -60, -50, 120, 10, 5); c.set_source_rgba(*GOLD, .95); c.fill()                     # trim stripe
    for wx in (-40, 40):                                            # wheels on the rail
        sphere(c, wx, -14, 14, (0.62, 0.66, 0.74), (0.25, 0.28, 0.34), 1)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

_TRAJ = {}
def roll(key, x0, pts=TRACK, v0=60., g=1500., dirn=1, tmax=14., stop_x=1090):
    """physics trajectory along the rail from x0 (energy conserved): returns list of (x, speed) at 120 Hz"""
    if key in _TRAJ: return _TRAJ[key]
    dt = 1 / 120.; x = x0; y0 = ty(x0, pts); out = []; d = dirn
    for _ in range(int(tmax / dt)):
        y = ty(x, pts); v2 = v0 * v0 + 2 * g * (y - y0)
        if v2 <= 30 * 30 and len(out) > 10:                          # turning point: roll back
            d = -d; v2 = 30 * 30
        v = math.sqrt(max(v2, 1)); s = tslope(x, pts)
        x += d * v * dt / math.hypot(1, s); out.append((x, d * v))
        if x >= stop_x: break
    _TRAJ[key] = out; return out

def traj_at(tr, t, loop=False):
    i = int(t * 120)
    if loop: i %= len(tr)
    i = max(0, min(len(tr) - 1, i)); return tr[i]

def energies(x, heat=0., pts=TRACK):
    pe = clamp((GROUND - ty(x, pts)) / (GROUND - TOP_Y)) * (1 - heat)
    return pe, clamp(1 - heat - pe), heat

def ebar(c, x, y, w, pe, ke, heat=0., a=1., h=58, labels=True, title=True):
    """one stacked bar = the cart's TOTAL energy: gold PE + blue KE (+ red heat). Its full length never changes."""
    if a <= .01: return
    c.save(); c.push_group()
    if title: text(c, 'TOTAL ENERGY', x, y - 16, 28, SOFT, 1, 'xbold', align='left', spacing=2)
    soft_shadow(c, x, y, w, h, h / 2, a=.4, spread=10, dy=6)
    rrect(c, x, y, w, h, h / 2); c.set_source_rgba(*CARD, 1); c.fill_preserve(); c.save(); c.clip()
    xx = x
    for frac, col, lab in ((pe, PE_C, 'PE'), (ke, KE_C, 'KE'), (heat, HEAT_C, 'HEAT')):
        ww = w * frac
        if ww > .5:
            g = cairo.LinearGradient(0, y, 0, y + h); g.add_color_stop_rgb(0, *light(col, .2)); g.add_color_stop_rgb(1, *tint(col, .8))
            c.rectangle(xx, y, ww, h); c.set_source(g); c.fill()
            fs = h * .55
            if labels and ww > tw(c, lab, fs) + 24: text(c, lab, xx + ww / 2, y + h * .7, fs, INK, 1, 'black')
        xx += ww
    c.restore()
    rrect(c, x, y, w, h, h / 2); c.set_source_rgba(1, 1, 1, .25); c.set_line_width(3); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def view(c, cx, cy, s):
    """draw the 1080-wide track scene centred at (cx, cy) scaled by s"""
    c.translate(cx, cy); c.scale(s, s); c.translate(-540, -815)

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tn, tf = wt(b, 'doesnt'), wt(b, 'fuel')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'CONSERVATION OF ENERGY', W / 2, 390, fit(c, 'CONSERVATION OF ENERGY', 84, 900), GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = 'COASTERS NEED AN ENGINE'
    sz = fit(c, myth, 58, 860); ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 490, sz, CREAM, 1 - .45 * seg(u, tf - .6, tf), outline=12, sc=sc)
    wm = tw(c, myth, sz); strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 472, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 40, 428, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, tf - .55, tf - .05)
    text(c, 'HEIGHT IS ITS FUEL', W / 2, 585, fit(c, 'HEIGHT IS ITS FUEL', 76, 880), PE_C, kh, outline=12, sc=.6 + .4 * back(kh))
    kb = back(seg(u, -.25, .35)); a = clamp(kb * 1.5)
    c.save(); view(c, 540, 915, .62 * (.9 + .1 * kb))
    track(c, TRACK, a)
    tr = roll('main', 250, v0=70); x, v = traj_at(tr, u + .35, loop=True)
    cart(c, x, TRACK, a, v / 900)
    c.restore()

def sc_big(c, u, D, b, T):
    tc, tf = wt(b, 'conservation'), wt(b, 'form')
    k = seg(u, 0, .45)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    text(c, 'ENERGY NEVER DISAPPEARS', W / 2, 405, fit(c, 'ENERGY NEVER DISAPPEARS', 70, 880), CREAM, seg(u, .1, .5), outline=12)
    kf = seg(u, tf - .5, tf)
    text(c, 'IT CHANGES FORM', W / 2, 490, fit(c, 'IT CHANGES FORM', 70, 880), PE_C, kf, outline=12, sc=.6 + .4 * back(kf))
    c.save(); view(c, 540, 835, .72)
    track(c, TRACK, k)
    tr = roll('main', 250, v0=70); x, v = traj_at(tr, u + 1.2, loop=True)
    cart(c, x, TRACK, k, v / 900)
    c.restore()
    pe, ke, _ = energies(x)
    ebar(c, 150, 1145, 780, pe, ke, 0, seg(u, .3, .8))

def sc_quiz(c, u, D, b, T):
    k = seg(u, 0, .35)
    pill(c, 'PAUSE & PREDICT', W / 2, 290, 36, GOLD, INK, k, .7 + .3 * back(k))
    text(c, 'Can hill 2 be', W / 2, 395, 66, CREAM, seg(u, .05, .35), outline=12)
    text(c, 'TALLER than hill 1?', W / 2, 475, fit(c, 'TALLER than hill 1?', 66, 860), GOLD, seg(u, .2, .5), outline=12)
    ka = seg(u, .45, .75); kb = seg(u, .6, .9)
    option(c, 'A  yes, if it goes fast', W / 2 - 50, 575, SKYBLUE, ka, .6 + .4 * back(ka))
    option(c, 'B  no, never', W / 2 - 50, 665, light(RAIL, .25), kb, .6 + .4 * back(kb))
    c.save(); view(c, 540, 960, .62)
    track(c, TRACK, 1, 30, 500)
    ghost_hill(c, seg(u, .3, .7))
    track(c, TRACK, .35, 500, 1090, supports=False)
    cart(c, 250, TRACK, 1)
    text(c, 'HILL 1', 250, 500, 50, CREAM, k, 'black', outline=8)
    text(c, 'HILL 2?', 960, 560, 50, RED, seg(u, .3, .7), 'black', outline=8)
    c.restore()
    t0 = .1; t1 = D - .05
    p = seg(u, t0, t1); n = max(1, 3 - int(p * 3))
    ring(c, 910, 620, 56, 1 - p, n, seg(u, 0, .2) * (1 - seg(u, t1 - .05, t1)))

def sc_answer(c, u, D, b, T):
    tn, ts = wt(b, 'no'), wt(b, 'started')
    km = seg(u, tn - .1, tn + .25); shk = shake(u, tn, .45, 10)
    text(c, 'NO', W / 2, 400, 150, GREEN_OK, km, outline=14, sc=.5 + .5 * back(km))
    kt = seg(u, ts - .9, ts - .3)
    text(c, 'never higher than the start', W / 2, 500, fit(c, 'never higher than the start', 60, 880, 'xbold'), CREAM, kt, 'xbold', outline=10)
    c.save(); view(c, 540 + shk, 960, .62)
    track(c, TRACK, 1, 30, 500)
    ghost_hill(c, 1 - .4 * km)
    track(c, TRACK, .35, 500, 1090, supports=False)
    yl = TOP_Y - 12
    dashed(c, 60, yl, 1060, yl, GOLD, seg(u, tn, tn + .4), 6)
    text(c, 'START HEIGHT', 420, yl - 22, 40, GOLD, seg(u, tn, tn + .4), 'black', outline=8)
    tr = roll('ghost', 255, GHOST, v0=40, tmax=12); x, v = traj_at(tr, max(0, u - .1))
    cart(c, x, GHOST, 1, v / 900)
    xmark(c, 760, 380, 1.6, km)
    c.restore()

def sc_hook2(c, u, D, b, T):
    te, tg = wt(b, 'exam'), wt(b, 'go')
    pill(c, 'ON THE AP PHYSICS EXAM', W / 2, 300, 44, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tg - .9, tg - .4)
    text(c, 'WHERE DOES THE', W / 2, 440, fit(c, 'WHERE DOES THE', 92, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))
    text(c, 'ENERGY GO?', W / 2, 550, 110, PE_C, kw, outline=14, sc=.6 + .4 * back(kw))
    k = seg(u, 0, .4)
    c.save(); view(c, 540, 930, .62)
    track(c, TRACK, k)
    tr = roll('main', 250, v0=70); x, v = traj_at(tr, u + 2.5, loop=True)
    cart(c, x, TRACK, k, v / 900)
    c.restore()
    kq = seg(u, tg, tg + .3)
    text(c, '?', 900, 760 + 12 * math.sin(T * 3), 110, GOLD, kq, 'black', outline=10, sc=.6 + .4 * back(kq))
    pe, ke, _ = energies(x)
    ebar(c, 150, 1150, 780, pe, ke, 0, k)

def sc_pe(c, u, D, b, T):
    tp, th = wt(b, 'potential'), wt(b, 'height')
    k = seg(u, 0, .35)
    text(c, 'POTENTIAL ENERGY', W / 2, 340, fit(c, 'POTENTIAL ENERGY', 88, 900), PE_C, k, outline=12, sc=.7 + .3 * back(k))
    kh = seg(u, th - .3, th + .2)
    text(c, 'stored in height', W / 2, 425, 56, CREAM, kh, 'xbold', outline=8)
    c.save(); view(c, 560, 880, .78)
    track(c, TRACK, k)
    x = 250 + 6 * math.sin(T * 4) * (1 - seg(u, 0, 1))
    cart(c, 250, TRACK, k)
    ka = seg(u, th - .4, th + .1)
    if ka > 0:
        top = ty(250) - 100
        arrow(c, 110, GROUND - 6, 110, lerp(GROUND - 6, TOP_Y + 4, eout(ka)), PE_C, 9, ka, 28)
        text(c, 'h', 70, (GROUND + TOP_Y) / 2 + 20, 78, PE_C, ka, 'black', outline=8)
        rg = cairo.RadialGradient(250, top + 30, 10, 250, top + 30, 190); rg.add_color_stop_rgba(0, *PE_C, .35 * ka); rg.add_color_stop_rgba(1, *PE_C, 0)
        c.set_source(rg); c.arc(250, top + 30, 190, 0, 2 * math.pi); c.fill()
    c.restore()
    ebar(c, 150, 1150, 780, 1., 0., 0, seg(u, tp - .3, tp + .2))

def sc_ke(c, u, D, b, T):
    tk, ts = wt(b, 'kinetic'), wt(b, 'speed')
    k = seg(u, 0, .35)
    text(c, 'KINETIC ENERGY', W / 2, 340, fit(c, 'KINETIC ENERGY', 92, 900), KE_C, k, outline=12, sc=.7 + .3 * back(k))
    kh = seg(u, ts - .4, ts + .1)
    text(c, 'energy of speed', W / 2, 425, 56, CREAM, kh, 'xbold', outline=8)
    c.save(); view(c, 560, 880, .78)
    track(c, TRACK, 1)
    tr = roll('down', 252, v0=40, stop_x=500); x, v = traj_at(tr, max(0, u - .25) * .75)
    cart(c, x, TRACK, 1, v / 700)
    c.restore()
    pe, ke, _ = energies(x)
    ebar(c, 150, 1150, 780, pe, ke, 0, 1)
    kw = seg(u, tk, tk + .4)
    if x > 470: label(c, 'all KE at the bottom', W / 2, 1060, KE_C, seg(u, D - 1.4, D - 1.0), 36)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 680); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -320, 960, 640, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "IT'S CALLED", 0, -205, 58, SOFT, clamp(k * 2), spacing=3)
    text(c, 'CONSERVATION OF', 0, -95, fit(c, 'CONSERVATION OF', 100, 880), GOLD, clamp(k * 2), spacing=2)
    text(c, 'MECHANICAL ENERGY', 0, 20, fit(c, 'MECHANICAL ENERGY', 100, 880), GOLD, clamp(k * 2), spacing=2)
    k1 = seg(u, .4, .8); k2 = seg(u, .7, 1.1)
    text(c, 'mechanical = potential + kinetic', 0, 140, fit(c, 'mechanical = potential + kinetic', 46, 820, 'xbold'), CREAM, k1, 'xbold')
    ebar(c, -360, 190, 720, .5 + .2 * math.sin(T * 1.6), .5 - .2 * math.sin(T * 1.6), 0, k2, 56, True, False)
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 680 + math.sin(ang) * rr * .66, 5, (GOLD, SKYBLUE, PE_C)[i % 3], a)

def rule_diagram(c, cx, cy, a=1., kB=1., sc=1.):
    """small labelled track: the cart at the top, halfway and the bottom, each with its same-length PE + KE bar"""
    c.save(); c.translate(cx, cy); c.scale(sc, sc); c.translate(-540, -815)
    track(c, TRACK, a, 30, 700)
    for i, x in enumerate((250, 380, 500)):
        kk = a * seg(kB, i / 3, i / 3 + .34)
        cart(c, x, TRACK, kk)
        pe, ke, _ = energies(x)
        yb = ty(x) - 230 if i == 0 else (ty(x) - 200 if i == 1 else ty(x) - 190)
        xb = {0: 70, 1: 330, 2: 560}[i]
        ebar(c, xb, yb, 300, pe, ke, 0, kk, 62, True, False)
    c.restore()

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4); a = clamp(k * 1.5)
    tf, tc = wt(b, 'friction'), wt(b, 'constant')
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 360, 900, 800, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 360, 38, GOLD, INK, a)
    kF = seg(u, tf - .3, tf + .2); kC = seg(u, tc - .4, tc + .1)
    text(c, 'No friction:', W / 2, 475, 64, CREAM, max(a * .3, kF), 'black')
    text(c, 'PE + KE = constant', W / 2, 565, fit(c, 'PE + KE = constant', 72, 820), PE_C, kC, 'black', sc=.7 + .3 * back(kC))
    rule_diagram(c, W / 2 + 20, 960, a, seg(u, .3, D - .5), .62)
    c.restore()

def sc_callback(c, u, D, b, T):
    tf, th, tl, tc = wt(b, 'friction'), wt(b, 'heat'), wt(b, 'lower'), wt(b, 'changes')
    k = seg(u, 0, .35)
    kf = seg(u, tf - .3, tf + .2)
    text(c, 'FRICTION', W / 2, 330, 84, HEAT_C, kf, outline=12, sc=.6 + .4 * back(kf))
    kh = seg(u, th - .3, th + .2)
    text(c, 'turns some into heat', W / 2, 415, fit(c, 'turns some into heat', 56, 860, 'xbold'), CREAM, kh, 'xbold', outline=8)
    kc = seg(u, tc - .4, tc + .1)
    text(c, 'ENERGY JUST CHANGES FORM', W / 2, 505, fit(c, 'ENERGY JUST CHANGES FORM', 64, 880), PE_C, kc, outline=12, sc=.6 + .4 * back(kc))
    c.save(); view(c, 540, 905, .66)
    track(c, TRACK, k)
    tr = roll('main', 250, v0=70); x, v = traj_at(tr, u + .2, loop=True)
    cart(c, x, TRACK, k, v / 900)
    kl = seg(u, tl - .4, tl + .1)
    dashed(c, 120, TOP_Y - 12, 1000, TOP_Y - 12, GOLD, .8 * kl, 5)
    arrow(c, 760, TOP_Y + 10, 760, 712, HEAT_C, 7, kl, 22)
    text(c, 'lower', 860, 660, 50, HEAT_C, kl, 'black', outline=8)
    if kh > 0:
        for j in range(5):                                          # heat wisps off the wheels
            q = (T * 1.5 + j * .2) % 1
            spark(c, x - 30 + 14 * math.sin(j * 3 + T * 6), ty(x) - 10 - 90 * q, 6, HEAT_C, (1 - q) * kh * .9)
    c.restore()
    pe, ke, _ = energies(x)
    heat = .16 * seg(u, th - .3, th + 1.2)
    ebar(c, 150, 1150, 780, pe * (1 - heat), max(0, 1 - heat - pe * (1 - heat)), heat, k)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 270, 880, 600, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 270, 36, GOLD, INK, a)
    text(c, 'No friction:', W / 2, 375, 58, CREAM, a, 'black')
    text(c, 'PE + KE = constant', W / 2, 450, fit(c, 'PE + KE = constant', 64, 800), PE_C, a, 'black')
    rule_diagram(c, W / 2 + 20, 720, a, 1., .52)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 990, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next physics test', W / 2, 1075, fit(c, 'for your next physics test', 56, 860, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free physics questions → link in bio'
    text(c, hub, W / 2, 1170, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'quiz': sc_quiz, 'answer': sc_answer, 'hook2': sc_hook2, 'pe': sc_pe, 'ke': sc_ke,
          'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': 0, 'big': 0, 'quiz': 1.0, 'answer': .3, 'hook2': .1, 'pe': .3, 'ke': .4, 'title': .4, 'rule': .3, 'callback': .3, 'cta': 1.3}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'quiz': GOLD, 'answer': GREEN_OK, 'hook2': GOLD, 'pe': GOLD, 'ke': SKYBLUE, 'title': GOLD, 'rule': GOLD, 'callback': HEAT_C, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'quiz': 0.0, 'answer': 0.0, 'hook2': 0.0, 'pe': 0.0, 'ke': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}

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
EMPH = {'energy', 'engine', 'height', 'fuel', 'conservation', 'form', 'hill', 'taller', 'higher', 'started', 'exam', 'potential', 'kinetic', 'speed', 'mechanical', 'friction', 'constant', 'heat', 'lower', 'physics'}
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
