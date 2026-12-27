"""Episode 033 — Buoyancy and Archimedes' principle: why a steel ship floats (AP Physics 1 Unit 8; format A, explainer; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 033 — Buoyancy / Archimedes' principle: why a steel ship floats (format A, explainer). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
WATER = (0.26, 0.56, 0.92); WATER_D = (0.08, 0.22, 0.48)
STEEL, STEEL_D = (0.68, 0.72, 0.79), (0.30, 0.34, 0.42)
HULL, HULL_D = (0.24, 0.34, 0.52), (0.10, 0.15, 0.26)
UPC = TEAL; UPC_L = (0.40, 0.86, 0.78)            # buoyant force (teal)
DNC = RED                                        # weight (coral red)
AP_LABEL = 'AP PHYSICS 1 · UNIT 8'
TX0, TX1, TTOP, TBOT = 90, 990, 600, 1118        # glass tank
WS = 740                                         # water surface y

def surface_y(x, T, amp=6):
    return WS + math.sin(x * .012 + T * 2.2) * amp + math.sin(x * .031 - T * 1.3) * amp * .4

def tank_back(c, a=1., x0=TX0, x1=TX1):
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, (x0 + x1) / 2, TBOT + 8, (x1 - x0) * 1.05, .55)
    rrect(c, x0, TTOP, x1 - x0, TBOT - TTOP, 26)
    g = cairo.LinearGradient(0, TTOP, 0, TBOT); g.add_color_stop_rgba(0, 1, 1, 1, .04); g.add_color_stop_rgba(1, 1, 1, 1, .08)
    c.set_source(g); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def water_front(c, T, a=1., x0=TX0, x1=TX1, ws=None):
    """translucent water drawn OVER the objects, so submerged parts look tinted; wavy surface; glass walls"""
    if a <= .01: return
    ws = WS if ws is None else ws
    c.save(); c.push_group()
    c.new_path(); c.move_to(x0 + 6, TBOT - 6)
    for i in range(61):
        x = x0 + 6 + (x1 - x0 - 12) * i / 60; c.line_to(x, surface_y(x, T) - WS + ws)
    c.line_to(x1 - 6, TBOT - 6); c.close_path(); wp = c.copy_path()
    g = cairo.LinearGradient(0, ws, 0, TBOT); g.add_color_stop_rgba(0, *light(WATER, .15), .42); g.add_color_stop_rgba(1, *WATER_D, .62)
    c.set_source(g); c.fill()
    # caustic light bands
    c.save(); c.append_path(wp); c.clip()
    for k in range(5):
        xx = x0 + ((k * 230 + T * 40) % (x1 - x0 + 200)) - 100
        lg = cairo.LinearGradient(xx - 60, 0, xx + 60, 0); lg.add_color_stop_rgba(0, 1, 1, 1, 0); lg.add_color_stop_rgba(.5, 1, 1, 1, .05); lg.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(lg); c.move_to(xx - 60, ws); c.line_to(xx + 60, ws); c.line_to(xx + 10, TBOT); c.line_to(xx - 110, TBOT); c.close_path(); c.fill()
    c.restore()
    # surface highlight
    c.new_path()
    for i in range(61):
        x = x0 + 6 + (x1 - x0 - 12) * i / 60; c.line_to(x, surface_y(x, T) - WS + ws)
    c.set_source_rgba(*light(WATER, .6), .9); c.set_line_width(5); c.stroke()
    # glass
    rrect(c, x0, TTOP, x1 - x0, TBOT - TTOP, 26); c.set_source_rgba(*light(SOFT, .3), .75); c.set_line_width(7); c.stroke()
    c.rectangle(x0 + 22, TTOP + 30, 12, TBOT - TTOP - 80); c.set_source_rgba(1, 1, 1, .14); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def bolt_path(c, s):
    c.new_path(); rrect(c, -38 * s, -80 * s, 76 * s, 36 * s, 6 * s); rrect(c, -21 * s, -48 * s, 42 * s, 128 * s, 8 * s)

def bolt(c, x, y, s=1., a=1., ang=0.):
    """solid steel bolt (side view), centre (x, y)"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(ang); c.push_group()
    g = cairo.LinearGradient(-21 * s, 0, 21 * s, 0); g.add_color_stop_rgb(0, *tint(STEEL, .75)); g.add_color_stop_rgb(.35, *light(STEEL, .45)); g.add_color_stop_rgb(1, *STEEL_D)
    rrect(c, -21 * s, -48 * s, 42 * s, 128 * s, 8 * s); c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(STEEL_D, .8)); c.set_line_width(3 * s); c.stroke()
    c.set_source_rgba(*tint(STEEL_D, .7), .8); c.set_line_width(3 * s)
    for i in range(9):
        yy = -36 * s + i * 13 * s; c.move_to(-21 * s, yy); c.line_to(21 * s, yy + 6 * s)
    c.stroke()
    g = cairo.LinearGradient(-38 * s, 0, 38 * s, 0); g.add_color_stop_rgb(0, *tint(STEEL, .8)); g.add_color_stop_rgb(.4, *light(STEEL, .5)); g.add_color_stop_rgb(1, *STEEL_D)
    rrect(c, -38 * s, -80 * s, 76 * s, 36 * s, 6 * s); c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(STEEL_D, .8)); c.set_line_width(3 * s); c.stroke()
    for xx in (-13, 13):
        c.move_to(xx * s, -78 * s); c.line_to(xx * s, -46 * s)
    c.set_source_rgba(*STEEL_D, .6); c.set_line_width(2 * s); c.stroke()
    c.rectangle(-30 * s, -76 * s, 8 * s, 28 * s); c.set_source_rgba(1, 1, 1, .35); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def hull_path(c, s):
    """hull outline, origin = bottom centre of the keel (side view, bow to the right)"""
    c.new_path(); c.move_to(-200 * s, -135 * s); c.line_to(215 * s, -150 * s)
    c.curve_to(190 * s, -60 * s, 160 * s, 0, 120 * s, 0); c.line_to(-150 * s, 0)
    c.curve_to(-185 * s, 0, -200 * s, -60 * s, -200 * s, -135 * s); c.close_path()

def ship(c, x, ybot, s=1., a=1., ang=0., cut=0.):
    """steel ship, keel bottom at (x, ybot). cut 0..1 = cutaway showing the hollow (air-filled) hull"""
    if a <= .01: return
    c.save(); c.translate(x, ybot); c.rotate(ang); c.push_group()
    # superstructure
    rrect(c, -130 * s, -215 * s, 170 * s, 86 * s, 14 * s)
    g = cairo.LinearGradient(0, -215 * s, 0, -130 * s); g.add_color_stop_rgb(0, *light(CREAM, .2)); g.add_color_stop_rgb(1, *tint(CREAM, .78)); c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*tint(CREAM, .55)); c.set_line_width(3 * s); c.stroke()
    for i in range(4):
        rrect(c, (-112 + i * 38) * s, -196 * s, 24 * s, 22 * s, 6 * s); c.set_source_rgb(*mix(SKYBLUE, HULL_D, .45)); c.fill()
    rrect(c, 60 * s, -262 * s, 44 * s, 130 * s, 10 * s)
    g = cairo.LinearGradient(60 * s, 0, 104 * s, 0); g.add_color_stop_rgb(0, *light(RED, .2)); g.add_color_stop_rgb(1, *tint(RED, .7)); c.set_source(g); c.fill()
    rrect(c, 60 * s, -262 * s, 44 * s, 22 * s, 8 * s); c.set_source_rgb(*INK); c.fill()
    # hull
    hull_path(c, s); hp = c.copy_path()
    g = cairo.LinearGradient(0, -150 * s, 0, 0); g.add_color_stop_rgb(0, *light(HULL, .25)); g.add_color_stop_rgb(.6, *HULL); g.add_color_stop_rgb(1, *HULL_D)
    c.set_source(g); c.fill()
    c.save(); c.append_path(hp); c.clip()
    c.rectangle(-220 * s, -40 * s, 460 * s, 40 * s); c.set_source_rgb(*tint(RED, .75)); c.fill()          # red bottom paint
    c.rectangle(-220 * s, -150 * s, 460 * s, 14 * s); c.set_source_rgba(1, 1, 1, .22); c.fill()            # deck highlight
    if cut > .01:
        rrect(c, -165 * s, -122 * s, 320 * s, 102 * s, 16 * s)
        ag = cairo.LinearGradient(0, -122 * s, 0, -20 * s); ag.add_color_stop_rgba(0, *light(SKYBLUE, .7), .95 * cut); ag.add_color_stop_rgba(1, *light(SKYBLUE, .45), .95 * cut)
        c.set_source(ag); c.fill_preserve(); c.set_source_rgba(*HULL_D, cut); c.set_line_width(5 * s); c.stroke()
    c.restore()
    c.append_path(hp); c.set_source_rgb(*tint(HULL_D, .8)); c.set_line_width(4 * s); c.stroke()
    if cut > .01:
        text(c, 'AIR INSIDE', 0, -60 * s, 34 * s, HULL_D, cut, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def displaced(c, x, ybot, s, k, T, ws=WS, ang=0., path=hull_path, pulse=True):
    """glowing blue region = the part of the object below the surface (the water it pushes aside)"""
    if k <= .01: return
    c.save(); c.rectangle(0, ws + 2, W, H); c.clip()
    c.translate(x, ybot); c.rotate(ang); path(c, s); pp = c.copy_path()
    pa = .55 + (.15 * math.sin(T * 4) if pulse else 0)
    c.set_source_rgba(*light(SKYBLUE, .35), pa * k); c.fill()
    c.append_path(pp); c.set_dash([16, 10]); c.set_source_rgba(1, 1, 1, .9 * k); c.set_line_width(5); c.stroke()
    c.restore()

def water_chunk(c, x, y, s, k, path=hull_path, cut_y=None, label='DISPLACED WATER', lab_dy=70):
    """a lifted-out chunk of water shaped like the submerged part; (x, y) = position of the path origin; cut_y = local y of the waterline"""
    if k <= .01: return
    c.save(); c.translate(x, y)
    if cut_y is not None: c.rectangle(-400, cut_y, 800, 600); c.clip()
    path(c, s); pp = c.copy_path()
    g = cairo.LinearGradient(0, cut_y or -100, 0, 0); g.add_color_stop_rgba(0, *light(WATER, .3), .95 * k); g.add_color_stop_rgba(1, *WATER, .95 * k)
    c.set_source(g); c.fill(); c.append_path(pp); c.set_source_rgba(*light(WATER, .6), k); c.set_line_width(4); c.stroke()
    c.restore()
    if label: text(c, label, x, y + lab_dy, 34, light(SKYBLUE, .4), k, 'black', outline=8)

def fbtext(c, x, y, size, col, a=1., rest='', align='center', outline=10):
    """'F' with a subscript 'B' (buoyant force), then optional rest text"""
    if a <= .01: return
    wF, wB = tw(c, 'F', size), tw(c, 'B', size * .55); wR = tw(c, rest, size) if rest else 0
    tot = wF + wB + 6 + (wR + 10 if rest else 0)
    x0 = {'center': x - tot / 2, 'left': x, 'right': x - tot}[align]
    text(c, 'F', x0, y, size, col, a, 'black', 'left', outline)
    text(c, 'B', x0 + wF + 2, y + size * .18, size * .55, col, a, 'black', 'left', outline * .6)
    if rest: text(c, rest, x0 + wF + wB + 16, y, size, col, a, 'black', 'left', outline)

def force(c, x, y, L, col, k, wd=18, lab=None, side=1, fb=False):
    """vertical force arrow from (x, y); L > 0 points up"""
    if k <= .01 or abs(L) < 4: return
    arrow(c, x, y, x, y - L * eout(k), col, wd, k)
    if lab or fb:
        ly = y - L * eout(k) * .55 + 14
        if fb: fbtext(c, x + side * 46, ly, 46, light(col, .3), k, align='left' if side > 0 else 'right', outline=8)
        else: text(c, lab, x + side * 34, ly, 36, light(col, .3), k, 'black', 'left' if side > 0 else 'right', outline=8)

def badge(c, a=1.):
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, a, 1, 'xbold', 22)

def head(c, s, y, size, col, k, maxw=900):
    text(c, s, W / 2, y, fit(c, s, size, maxw), col, k, outline=12, sc=.65 + .35 * back(k))

BX, SX, SHIP_S = 280, 700, .82
DRAFT = 92                                       # final draft of the opening ship (px below the surface)
def bob(T): return math.sin(T * 1.6) * 5, math.sin(T * 1.1) * .025

def bolt_fall(t):
    """bolt y and tilt t s after release: falls from above, splashes at ~.38 s, sinks to the floor by ~1.9 s"""
    y0, ys, yb = 470, WS + 20, TBOT - 85
    if t < .38: y = y0 + (ys - y0) * (t / .38) ** 2
    else: y = lerp(ys, yb, eout(seg(t, .38, 1.9)))
    return y, .25 * seg(t, .3, 1.9) * math.sin(t * 3)

def opening(c, T, t, a=1., glow_ship=0., glow_bolt=0.):
    """the everyday scene: a bolt dropped into water sinks; a ship floats. t = seconds since the drop"""
    tank_back(c, a)
    by, bang = bolt_fall(t)
    bolt(c, BX, by, .9, a, bang)
    dy, ang = bob(T)
    ship(c, SX, WS + DRAFT + dy, SHIP_S, a, ang)
    water_front(c, T, a)
    displaced(c, SX, WS + DRAFT + dy, SHIP_S, glow_ship * a, T, ang=ang)
    if glow_bolt > .01:
        c.save(); c.translate(BX, by); c.rotate(bang); bolt_path(c, .9); c.set_source_rgba(*light(SKYBLUE, .35), .5 * glow_bolt * a); c.fill_preserve()
        c.set_dash([12, 8]); c.set_source_rgba(1, 1, 1, .9 * glow_bolt * a); c.set_line_width(4); c.stroke(); c.restore()
    # splash at the bolt's entry
    q = seg(t, .36, 1.1)
    if 0 < q < 1:
        for i in range(12):
            an = math.pi + i * math.pi / 11; rr = 30 + 120 * eout(q)
            spark(c, BX + math.cos(an) * rr * .9, WS + math.sin(an) * rr * .7 + 140 * q * q, 6, light(WATER, .5), (1 - q) * a)
        c.save(); c.translate(BX, WS + 4); c.scale(1, .25); c.arc(0, 0, 40 + 120 * q, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(1, 1, 1, .5 * (1 - q) * a); c.set_line_width(4); c.stroke()
    # bubbles rising from the sinking bolt
    for i in range(8):
        tb = t - .5 - i * .17
        if tb > 0:
            yy = by - 60 - tb * 160; xx = BX + math.sin(tb * 5 + i) * 14 + (i % 3 - 1) * 12
            if yy > WS + 12:
                c.arc(xx, yy, 5 + i % 3 * 2, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .45 * a); c.set_line_width(2.5); c.stroke()

# ---------------------------------------------------------------- scenes
def sc_moment(c, u, D, b, T):
    ts, tf = wt(b, 'sinks'), wt(b, 'floats')
    badge(c)
    head(c, 'SAME STEEL', 400, 112, CREAM, max(.001, back(seg(u, -.4, .25))) if u < .25 else 1)
    opening(c, T, u + .1)
    k1 = seg(u, ts - .2, ts + .15); k2 = seg(u, tf - .2, tf + .15)
    pill(c, 'SINKS', BX, 540, 44, RED, INK, k1, .6 + .4 * back(k1)); xmark(c, BX + 130, 540, .9, k1)
    pill(c, 'FLOATS', SX, 540, 44, GREEN_OK, INK, k2, .6 + .4 * back(k2)); check(c, SX + 150, 540, .9, GREEN_OK, k2)
    kb = seg(u, .6, 1.0)
    pill(c, 'BUOYANCY', W / 2, 1185, 34, SOFT, INK, kb, .7 + .3 * back(kb), 'black', 24)

def sc_why(c, u, D, b, T):
    tw2, tsh, tm = wt(b, 'why'), wt(b, 'shape'), wt(b, 'more')
    badge(c)
    head(c, "HERE'S WHY", 400, 84, GOLD, seg(u, tw2 - .45, tw2))
    opening(c, T, 9, 1, glow_ship=seg(u, tsh - .2, tsh + .4), glow_bolt=seg(u, tm - .2, tm + .3))
    k = seg(u, tm - .1, tm + .3)
    pill(c, 'PUSHES ASIDE MORE WATER', W / 2, 468, 38, SKYBLUE, INK, k, .7 + .3 * back(k), 'black', 26)
    pill(c, 'SINKS', BX, 545, 36, RED, INK, 1 - k); pill(c, 'FLOATS', SX, 545, 36, GREEN_OK, INK, 1 - k)
    pill(c, 'BUOYANCY', W / 2, 1185, 34, SOFT, INK, 1, 1, 'black', 24)

def sc_bridge(c, u, D, b, T):
    tw_, tb = wt(b, 'what'), wt(b, 'buoyancy')
    badge(c)
    c.save(); c.translate(540, 980); s = 1 - .25 * ease(seg(u, 0, .6)); c.scale(s, s); c.translate(-540, -980)
    c.push_group(); opening(c, T, 9, 1, glow_ship=1); c.pop_group_to_source(); c.paint_with_alpha(1 - .55 * ease(seg(u, 0, .6)))
    c.restore()
    head(c, 'SO WHAT IS', 390, 70, SOFT, seg(u, tw_ - .3, tw_ + .1))
    head(c, 'BUOYANCY?', 525, 150, GOLD, seg(u, tb - .3, tb + .1))

BOX = (540, 900, 200)                            # submerged block centre x, y, size
def block(c, x, y, sz, a=1.):
    if a <= .01: return
    c.save(); c.push_group()
    rrect(c, x - sz / 2, y - sz / 2, sz, sz, 22)
    g = cairo.LinearGradient(x - sz / 2, y - sz / 2, x + sz / 2, y + sz / 2); g.add_color_stop_rgb(0, *light(GOLD, .2)); g.add_color_stop_rgb(1, *GOLD_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(GOLD_D, .75)); c.set_line_width(5); c.stroke()
    rrect(c, x - sz / 2 + 14, y - sz / 2 + 12, sz - 28, 22, 10); c.set_source_rgba(1, 1, 1, .25); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def sc_big(c, u, D, b, T):
    """big picture: water pushes on every side of anything in it, harder underneath -> net push up = buoyant force"""
    tp, tan, tb = wt(b, 'pushes'), wt(b, 'anything'), wt(b, 'buoyant')
    k = seg(u, 0, .35)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    head(c, 'WATER PUSHES UP', 410, 90, CREAM, seg(u, tp - .3, tp + .1))
    x, y, sz = BOX; yy = y + math.sin(T * 1.6) * 4
    tank_back(c, k); block(c, x, yy, sz, k); water_front(c, T, k)
    ka = seg(u, tan - .3, tan + .3)
    for dx in (-60, 0, 60):
        arrow(c, x + dx, yy - sz / 2 - 70, x + dx, yy - sz / 2 - 8, SOFT, 10, ka)            # weaker push on top
        arrow(c, x + dx, yy + sz / 2 + 130, x + dx, yy + sz / 2 + 8, UPC_L, 14, ka)        # stronger push underneath
    for sx in (-1, 1):
        arrow(c, x + sx * (sz / 2 + 90), yy, x + sx * (sz / 2 + 8), yy, SOFT, 10, ka)
    text(c, 'deeper water pushes harder', W / 2, 1090, 34, light(SKYBLUE, .5), ka, 'xbold', outline=6)
    kb = seg(u, tb - .3, tb + .2)
    force(c, x, yy, 240, UPC, kb, 26)
    pill(c, 'BUOYANT FORCE', W / 2, 560, 46, UPC, INK, kb, .6 + .4 * back(kb), 'black', 30)

def sc_answer(c, u, D, b, T):
    """buoyant force = weight of the water pushed aside: the submerged part's water is lifted out and weighed"""
    te, tw_, ta = wt(b, 'equals'), wt(b, 'weight'), wt(b, 'aside')
    k = seg(u, 0, .3)
    fbtext(c, W / 2, 390, 96, UPC_L, k, rest='=')
    head(c, 'WEIGHT OF WATER PUSHED ASIDE', 490, 66, GOLD, seg(u, tw_ - .3, tw_ + .1))
    dy, ang = bob(T); s = .6; dr = DRAFT * s / SHIP_S
    tank_back(c, k, TX0, 560)
    ship(c, 320, WS + dr + dy, s, k, ang)
    water_front(c, T, k, TX0, 560)
    kd = seg(u, te - .2, te + .3)
    displaced(c, 320, WS + dr + dy, s, kd, T, ang=ang)
    force(c, 320, WS + dr + 200, 185, UPC, kd, 20, fb=True, side=1)
    kc = seg(u, ta - .5, ta + .2)
    ox = lerp(320, 790, ease(kc)); oy = lerp(WS + dr, 820, ease(kc))
    water_chunk(c, ox, oy, s, kc, cut_y=-dr, label='', lab_dy=0)
    text(c, 'DISPLACED', 790, 690, 38, light(SKYBLUE, .4), seg(u, ta, ta + .3), 'black', outline=8)
    text(c, 'WATER', 790, 735, 38, light(SKYBLUE, .4), seg(u, ta, ta + .3), 'black', outline=8)
    force(c, 790, 835, -190, DNC, seg(u, ta, ta + .35), 20, 'WEIGHT', side=1)
    text(c, '=', 640, 830, 110, CREAM, seg(u, ta, ta + .3), 'black', outline=10)

def sc_hook2(c, u, D, b, T):
    tx, tf = wt(b, 'exam'), wt(b, 'float')
    pill(c, 'ON THE AP PHYSICS EXAM', W / 2, 300, 44, GOLD, INK, seg(u, 0, .3), .6 + .4 * back(seg(u, 0, .4)))
    kf = seg(u, tf - .3, tf + .1)
    text(c, 'FLOAT', 300, 470, 100, GREEN_OK, kf, 'black', outline=12, sc=.6 + .4 * back(kf))
    text(c, 'or', W / 2, 462, 56, SOFT, seg(u, tf + .1, tf + .4), 'xbold')
    text(c, 'SINK', 790, 470, 100, RED, seg(u, tf + .1, tf + .4), 'black', outline=12, sc=.6 + .4 * back(seg(u, tf + .1, tf + .4)))
    k = seg(u, 0, .4)
    tank_back(c, k); block(c, 540, 820 + math.sin(T * 2) * 10, 170, k); water_front(c, T, k)
    q = .5 + .5 * math.sin(T * 2.4)
    force(c, 540, 820, 120 + 120 * q, UPC, k, 22, fb=True, side=1)
    force(c, 540, 820, -(240 - 120 * q), DNC, k, 22, 'WEIGHT', side=-1)
    text(c, '?', 840, 900, 160, GOLD, seg(u, tf, tf + .3), 'black', outline=12)

def sc_title(c, u, D, b, T):
    """title card (no captions)"""
    tp = wt(b, 'principle')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 760); c.scale(.8 + .16 * k, .8 + .16 * k); c.translate(-W / 2, -760)
    card(c, 60, 300, 960, 900, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'FLUIDS · BUOYANCY', W / 2, 395, 44, SOFT, clamp(k * 2), spacing=3)
    text(c, "ARCHIMEDES'", W / 2, 530, fit(c, "ARCHIMEDES'", 130, 840), GOLD, clamp(k * 2), spacing=2)
    kf = seg(u, tp - .3, tp + .2)
    text(c, 'PRINCIPLE', W / 2, 640, 96, CREAM, max(.35 * clamp(k), kf), 'black', sc=.85 + .15 * back(kf))
    text(c, 'push up = weight of water pushed aside', W / 2, 720, fit(c, 'push up = weight of water pushed aside', 40, 820, 'semi'), SOFT, kf, 'semi')
    dy, ang = bob(T)
    c.save(); c.rectangle(110, 760, 860, 400); c.clip()
    tank_back(c, clamp(k * 1.5), 150, 930); ship(c, 540, WS + DRAFT + 260 + dy, .7, clamp(k * 1.5), ang)
    water_front(c, T, clamp(k * 1.5), 150, 930, ws=WS + 260)
    c.restore()
    c.restore()
    for i in range(16):
        an = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        spark(c, W / 2 + math.cos(an) * rr * .92, 760 + math.sin(an) * rr, 5, (GOLD, SKYBLUE, TEAL)[i % 3], .6 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i)))

def sc_bolt(c, u, D, b, T):
    tl, tli, tsk = wt(b, 'little'), wt(b, 'lighter'), wt(b, 'sinks')
    k = seg(u, 0, .3)
    head(c, 'SOLID BOLT', 340, 96, light(STEEL, .3), k)
    ks = seg(u, tsk - .2, tsk + 1.2)
    by = 820 + 90 * ease(ks); sh = shake(u, tsk, .45, 9)
    tank_back(c, k)
    bolt(c, 360 + sh, by, 1.5, k)
    water_front(c, T, k)
    kl = seg(u, tl - .3, tl + .3)
    c.save(); c.translate(360 + sh, by); bolt_path(c, 1.5); c.set_source_rgba(*light(SKYBLUE, .35), .45 * kl); c.fill_preserve()
    c.set_dash([12, 8]); c.set_source_rgba(1, 1, 1, .9 * kl); c.set_line_width(4); c.stroke(); c.restore()
    ox = lerp(360, 760, ease(seg(u, tl - .1, tl + .5)))
    water_chunk(c, ox, 870, 1.5, seg(u, tl - .1, tl + .3), path=bolt_path, label='', lab_dy=0)
    text(c, 'WATER', 760, 1040, 38, light(SKYBLUE, .4), seg(u, tl + .2, tl + .5), 'black', outline=8)
    text(c, 'PUSHED ASIDE', 760, 1082, 32, light(SKYBLUE, .4), seg(u, tl + .2, tl + .5), 'xbold', outline=6)
    kw = seg(u, tli - .3, tli + .2)
    force(c, 360 + sh, by + 10, -160, DNC, kw, 22, 'WEIGHT', side=-1)
    force(c, 360 + sh, by - 98, 24, UPC, kw, 16, fb=True, side=1)
    pill(c, 'LIGHTER THAN THE BOLT', W / 2, 450, 40, SKYBLUE, INK, kw, .7 + .3 * back(kw), 'black', 26)
    pill(c, 'SINKS', 760, 640, 50, RED, INK, ks, .6 + .4 * back(ks), 'black', 30); xmark(c, 905, 640, .9, ks)
    text(c, 'steel is about 8× denser than water', W / 2, 535, 32, SOFT, seg(u, tli + .3, tli + .7), 'xbold', outline=6)

def sc_hull(c, u, D, b, T):
    th, tt = wt(b, 'hollow'), wt(b, 'tons')
    k = seg(u, 0, .3)
    head(c, 'HOLLOW HULL', 340, 100, light(SKYBLUE, .3), max(.001, seg(u, th - .3, th + .1)) if th > .3 else k)
    dy, ang = bob(T)
    tank_back(c, k)
    ship(c, 540, WS + 120 + dy, 1.3, k, ang * .6, cut=seg(u, th - .1, th + .4))
    water_front(c, T, k)
    kt = seg(u, tt - .3, tt + .2)
    displaced(c, 540, WS + 120 + dy, 1.3, kt, T, ang=ang * .6)
    pill(c, 'TONS OF WATER PUSHED ASIDE', W / 2, 470, 40, SKYBLUE, INK, kt, .7 + .3 * back(kt), 'black', 26)
    text(c, 'mostly air inside', W / 2, 1090, 34, light(SKYBLUE, .5), seg(u, th + .3, th + .7), 'xbold', outline=6)

def sc_settle(c, u, D, b, T):
    tst, twe, tsh, tfl = wt(b, 'settles'), wt(b, 'weighs'), wt(b, 'ship', 1), wt(b, 'floats')
    k = seg(u, 0, .3)
    head(c, 'IT SETTLES', 340, 96, CREAM, k)
    q = ease(seg(u, tst - .3, tsh + .2))
    draft = lerp(25, 120, q) + 6 * math.sin(T * 6) * (1 - seg(u, tsh, tsh + .8)) * (q > .05)
    dy, ang = bob(T)
    tank_back(c, k)
    ship(c, 540, WS + draft + dy * .5, 1.3, k, ang * .4)
    water_front(c, T, k)
    displaced(c, 540, WS + draft + dy * .5, 1.3, seg(u, tst - .2, tst + .3), T, ang=ang * .4)
    force(c, 165, WS - 110, -220, DNC, k, 22)
    text(c, 'WEIGHT', 165, WS - 135, 34, light(DNC, .3), k, 'black', outline=8)
    L = 220 * draft / 120
    force(c, 915, WS + 110, L, UPC, k, 22)
    fbtext(c, 915, WS + 160, 46, UPC_L, k, outline=8)
    kw = seg(u, twe - .3, twe + .1)
    fbtext(c, W / 2, 450, 80, UPC_L, kw, rest='= WEIGHT')
    kf = seg(u, tfl - .3, tfl + .1)
    pill(c, 'FLOATS', W / 2, 1185, 44, GREEN_OK, INK, kf, .6 + .4 * back(kf), 'black', 30); check(c, W / 2 + 150, 1185, .9, GREEN_OK, kf)
    for j in range(10):
        if kf > 0:
            an = j * 2 * math.pi / 10 + T; rr = 120 + 80 * eout(kf)
            spark(c, W / 2 + math.cos(an) * rr * 1.6, 760 + math.sin(an) * rr * .5, 5, GREEN_OK, (1 - kf) * .8 + .2)

def sc_callback(c, u, D, b, T):
    ts, tsh, tup = wt(b, 'same'), wt(b, 'shape'), wt(b, 'up')
    badge(c, seg(u, 0, .3))
    head(c, 'SAME STEEL', 400, 96, CREAM, seg(u, 0, .3))
    k2 = seg(u, tsh - .4, tsh + .1)
    head(c, 'DIFFERENT SHAPE', 492, 70, GOLD, k2)
    opening(c, T, 9, 1, glow_ship=seg(u, tsh - .2, tsh + .3))
    ku = seg(u, tup - .3, tup + .1)
    pill(c, 'SINKS', BX, 565, 36, RED, INK, seg(u, 0, .3)); pill(c, 'FLOATS', SX, 565, 40, GREEN_OK, INK, max(seg(u, 0, .3) * .6, ku), .8 + .2 * back(ku))

def mini(c, cx, cy, s, a=1., T=0.):
    """small labelled diagram for the end card: floating ship with F_B up and weight down"""
    if a <= .01: return
    c.save(); c.push_group()
    w = 330
    rrect(c, cx - w, cy, 2 * w, 120, 20)
    g = cairo.LinearGradient(0, cy, 0, cy + 120); g.add_color_stop_rgba(0, *light(WATER, .15), .8); g.add_color_stop_rgba(1, *WATER_D, .9); c.set_source(g); c.fill()
    ship(c, cx, cy + 60, s, 1)
    displaced(c, cx, cy + 60, s, 1, 0, ws=cy, pulse=False)
    arrow(c, cx - 210, cy + 110, cx - 210, cy - 70, UPC, 16)
    fbtext(c, cx - 250, cy - 20, 44, UPC_L, 1, align='right', outline=6)
    arrow(c, cx + 210, cy - 90, cx + 210, cy + 90, DNC, 16)
    text(c, 'W', cx + 250, cy + 10, 44, light(DNC, .3), 1, 'black', 'left', outline=6)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 110, 250, 860, 690, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, 'Buoyant force =', W / 2, 365, 70, GOLD, a, 'black')
    text(c, 'weight of fluid displaced', W / 2, 445, fit(c, 'weight of fluid displaced', 60, 780), CREAM, a, 'black')
    fbtext(c, W / 2, 525, 50, SOFT, a, rest='= ρ V g', outline=0)
    mini(c, W / 2, 705, .5, a)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1040, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next physics test', W / 2, 1123, fit(c, 'for your next physics test', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free physics questions → link in bio'
    text(c, hub, W / 2, 1210, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

B_T0 = {'moment': 0.}
SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'title': sc_title,
          'bolt': sc_bolt, 'hull': sc_hull, 'settle': sc_settle, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .3, 'why': .2, 'bridge': .2, 'big': .4, 'answer': .6, 'hook2': .2, 'title': .8, 'bolt': .6, 'hull': .4, 'settle': .6, 'callback': .4, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': SKYBLUE, 'why': SKYBLUE, 'bridge': GOLD, 'big': TEAL, 'answer': TEAL, 'hook2': GOLD, 'title': GOLD, 'bolt': RED, 'hull': SKYBLUE, 'settle': GREEN_OK, 'callback': SKYBLUE, 'cta': SKYBLUE}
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
EMPH = {'steel', 'sinks', 'floats', 'shape', 'water', 'buoyancy', 'buoyant', 'weight', 'exam', 'float', 'archimedes', 'bolt', 'lighter', 'hollow', 'tons', 'settles', 'weighs', 'up'}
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
