"""Episode 034 — Energy flow in a food chain: the energy pyramid and the ~10% rule (AP Bio Unit 8; format B, misconception-first; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 034 — Energy flow in a food chain: energy pyramid, ~10% rule (format B, misconception-first). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
GRASS, GRASS_D = (0.50, 0.74, 0.32), (0.22, 0.40, 0.14)
ZEB, ZEB_D, STRIPE = (0.96, 0.95, 0.92), (0.62, 0.62, 0.66), (0.10, 0.10, 0.14)
LION, LION_D, MANE = (0.88, 0.64, 0.32), (0.55, 0.36, 0.14), (0.52, 0.27, 0.10)
HEAT = (0.98, 0.45, 0.28)
SUN = (1.0, 0.80, 0.36)
AP_LABEL = 'AP BIO · UNIT 8'
SX0, SX1, SY0, SY1 = 80, 1000, 450, 1150      # savanna panel
HZ = 830                                        # horizon y inside the panel

def badge(c, a=1.):
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, a, 1, 'xbold', 22)

def head(c, s, y, size, col, k, maxw=900):
    text(c, s, W / 2, y, fit(c, s, size, maxw), col, k, outline=12, sc=.65 + .35 * back(k))

# ---------------------------------------------------------------- animals (side view, shaded, no faces)
def _leg(c, x, ytop, L, wd, ang, col, dark, s):
    c.save(); c.translate(x, ytop); c.rotate(ang)
    rrect(c, -wd / 2, 0, wd, L, wd / 2)
    g = cairo.LinearGradient(-wd / 2, 0, wd / 2, 0); g.add_color_stop_rgb(0, *col); g.add_color_stop_rgb(1, *tint(col, .8))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*dark); c.set_line_width(2.5 * s); c.stroke()
    c.restore()

def zebra(c, x, y, s=1., a=1., walk=0., d=1):
    """zebra standing at (x, y) = ground under its feet; d = 1 faces right, -1 left; walk = gait phase (radians)"""
    if a <= .01: return
    contact(c, x, y + 2 * s, 210 * s, .45 * a)
    c.save(); c.translate(x, y); c.scale(s * d, s); c.push_group()
    dark = tint(ZEB_D, .7)
    sw = [math.sin(walk + o) * .28 for o in (0, math.pi, math.pi * .5, math.pi * 1.5)] if walk else [0, 0, 0, 0]
    for lx, k in ((-55, 0), (48, 2)): _leg(c, lx, -112, 112, 17, sw[k], tint(ZEB, .82), dark, 1)
    # tail
    c.new_path(); c.move_to(-84, -132); c.curve_to(-104, -118, -104, -90, -100, -66); c.set_source_rgb(*STRIPE); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.arc(-100, -62, 8, 0, 2 * math.pi); c.set_source_rgb(*STRIPE); c.fill()
    # body + neck + head as one shape
    c.new_path(); c.save(); c.translate(0, -122); c.scale(88, 42); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    c.new_sub_path(); c.move_to(44, -150); c.line_to(98, -228); c.line_to(126, -214); c.line_to(86, -112); c.close_path()
    c.new_sub_path(); c.save(); c.translate(124, -196); c.rotate(1.05); rrect(c, -40, -17, 80, 34, 16); c.restore()
    body = c.copy_path()
    g = cairo.LinearGradient(0, -230, 0, -80); g.add_color_stop_rgb(0, *light(ZEB, .4)); g.add_color_stop_rgb(1, *tint(ZEB, .82))
    c.set_source(g); c.fill()
    c.save(); c.append_path(body); c.clip()
    c.set_source_rgba(*STRIPE, .92); c.set_line_width(10); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(9):
        xx = -80 + i * 19; c.move_to(xx, -170); c.curve_to(xx + 8, -140, xx - 6, -110, xx + 4, -76); c.stroke()
    for i in range(5):
        t0 = .15 + i * .17; px, py = lerp(50, 104, t0), lerp(-140, -218, t0)
        c.move_to(px - 26, py + 18); c.line_to(px + 26, py - 4); c.stroke()
    c.restore()
    c.append_path(body); c.set_source_rgba(*dark, 1); c.set_line_width(3); c.stroke()
    # mane ridge + muzzle tip
    c.new_path(); c.move_to(48, -158); c.line_to(100, -232); c.set_source_rgb(*STRIPE); c.set_line_width(9); c.stroke()
    c.save(); c.translate(124, -196); c.rotate(1.05); rrect(c, 24, -16, 18, 32, 9); c.restore(); c.set_source_rgb(*STRIPE); c.fill()
    for lx, k in ((-38, 1), (66, 3)): _leg(c, lx, -112, 112, 17, sw[k], ZEB, dark, 1)
    for lx, k in ((-38, 1), (66, 3)):   # leg stripes
        c.save(); c.translate(lx, -112); c.rotate(sw[k])
        for j in range(3): c.rectangle(-8.5, 30 + j * 20, 17, 7)
        c.set_source_rgba(*STRIPE, .85); c.fill(); c.rectangle(-8.5, 100, 17, 12); c.fill(); c.restore()
    c.save(); c.translate(-30, -150); c.scale(40, 10); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .35); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def lion(c, x, y, s=1., a=1., walk=0., d=1):
    """lion standing at (x, y); mane drawn as a shaggy ring; no face features"""
    if a <= .01: return
    contact(c, x, y + 2 * s, 210 * s, .45 * a)
    c.save(); c.translate(x, y); c.scale(s * d, s); c.push_group()
    dark = tint(LION_D, .8)
    sw = [math.sin(walk + o) * .28 for o in (0, math.pi, math.pi * .5, math.pi * 1.5)] if walk else [0, 0, 0, 0]
    for lx, k in ((-52, 0), (46, 2)): _leg(c, lx, -100, 100, 22, sw[k], tint(LION, .8), dark, 1)
    c.new_path(); c.move_to(-82, -118); c.curve_to(-118, -112, -128, -150, -138, -170); c.set_source_rgb(*tint(LION, .85)); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.arc(-140, -174, 11, 0, 2 * math.pi); c.set_source_rgb(*MANE); c.fill()
    c.new_path(); c.save(); c.translate(0, -112); c.scale(86, 40); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    g = cairo.LinearGradient(0, -152, 0, -70); g.add_color_stop_rgb(0, *light(LION, .25)); g.add_color_stop_rgb(1, *tint(LION, .78))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*dark); c.set_line_width(3); c.stroke()
    # mane (shaggy ring)
    c.new_path()
    for i in range(29):
        an = i / 28 * 2 * math.pi; r = 58 + (9 if i % 2 else 0)
        c.line_to(84 + math.cos(an) * r, -148 + math.sin(an) * r)
    c.close_path()
    g = cairo.RadialGradient(78, -160, 8, 84, -148, 70); g.add_color_stop_rgb(0, *light(MANE, .3)); g.add_color_stop_rgb(1, *tint(MANE, .75))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(MANE, .6)); c.set_line_width(3); c.stroke()
    # head + muzzle (plain shapes, no eyes)
    c.new_path(); c.save(); c.translate(100, -142); c.scale(36, 32); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    g = cairo.LinearGradient(0, -176, 0, -110); g.add_color_stop_rgb(0, *light(LION, .3)); g.add_color_stop_rgb(1, *tint(LION, .85))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*dark); c.set_line_width(3); c.stroke()
    c.new_path(); c.save(); c.translate(128, -128); c.scale(18, 14); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgb(*light(LION, .45)); c.fill()
    for lx, k in ((-34, 1), (64, 3)): _leg(c, lx, -100, 100, 22, sw[k], LION, dark, 1)
    c.save(); c.translate(-26, -138); c.scale(38, 9); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .3); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def tuft(c, x, y, h, a=1., sway=0.):
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(7):
        dx = (i - 3) * 6; tip = (i - 3) * 9 + sway * 14
        g = cairo.LinearGradient(0, y, 0, y - h); g.add_color_stop_rgba(0, *GRASS_D, a); g.add_color_stop_rgba(1, *light(GRASS, .25), a)
        c.set_source(g); c.set_line_width(6); c.move_to(x + dx, y); c.curve_to(x + dx, y - h * .5, x + tip * .6, y - h * .8, x + tip, y - h * (1 - abs(i - 3) * .08)); c.stroke()
    c.restore()

def acacia(c, x, y, s, a):
    c.save(); c.set_source_rgba(0.28, 0.20, 0.22, a)
    c.set_line_width(9 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x, y); c.line_to(x, y - 70 * s); c.line_to(x - 30 * s, y - 110 * s); c.move_to(x, y - 70 * s); c.line_to(x + 34 * s, y - 112 * s); c.stroke()
    c.save(); c.translate(x, y - 118 * s); c.scale(110 * s, 22 * s); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()

HERD = [(190, 985, .40, 1), (330, 975, .38, 1), (470, 992, .42, -1), (600, 980, .39, 1), (730, 988, .40, -1),
        (250, 1060, .50, 1), (420, 1066, .52, 1), (590, 1058, .50, -1), (160, 1118, .58, 1)]
LIONS = [(860, 1120, .58, -1), (890, 1012, .40, -1)]

def savanna(c, T, a=1., pop=1., lion_a=1., flow=0., zt=-1.):
    """the everyday scene in a rounded window: sunset sky, sun, acacias, grass, a big zebra herd and two lions"""
    if a <= .01: return
    c.save(); c.push_group()
    soft_shadow(c, SX0, SY0, SX1 - SX0, SY1 - SY0, 40)
    c.save(); rrect(c, SX0, SY0, SX1 - SX0, SY1 - SY0, 40); win = c.copy_path(); c.clip()
    g = cairo.LinearGradient(0, SY0, 0, HZ); g.add_color_stop_rgb(0, 0.30, 0.34, 0.58); g.add_color_stop_rgb(.55, 0.92, 0.58, 0.42); g.add_color_stop_rgb(1, 1.0, 0.80, 0.52)
    c.rectangle(SX0, SY0, SX1 - SX0, HZ - SY0 + 2); c.set_source(g); c.fill()
    sx, sy = 700, 700 + math.sin(T * .3) * 4
    gl = cairo.RadialGradient(sx, sy, 20, sx, sy, 260); gl.add_color_stop_rgba(0, *SUN, .65); gl.add_color_stop_rgba(1, *SUN, 0); c.set_source(gl); c.paint()
    sphere(c, sx, sy, 62, SUN, (0.95, 0.55, 0.25))
    # far hills (parallax)
    c.new_path(); c.move_to(SX0, HZ + 4)
    for i in range(41):
        xx = SX0 + (SX1 - SX0) * i / 40; c.line_to(xx, HZ - 30 - 22 * math.sin(xx * .008 + 1 + T * .02) - 12 * math.sin(xx * .021))
    c.line_to(SX1, HZ + 4); c.close_path(); c.set_source_rgba(0.42, 0.30, 0.36, .85); c.fill()
    for tx, ts in ((240, .9), (560, .7), (900, 1.0)): acacia(c, tx - T * 2 % 40, HZ + 2, ts, .85)
    # ground
    g = cairo.LinearGradient(0, HZ, 0, SY1); g.add_color_stop_rgb(0, 0.80, 0.66, 0.34); g.add_color_stop_rgb(1, 0.46, 0.40, 0.17)
    c.rectangle(SX0, HZ, SX1 - SX0, SY1 - HZ); c.set_source(g); c.fill()
    for i in range(14): tuft(c, SX0 + 40 + i * 68 + (i % 3) * 9, 900 + (i % 4) * 20, 26, .8, math.sin(T * 1.5 + i) * .3)
    # energy flow: sparks rise from the grass into the zebras, very few go on to the lions
    if flow > .01:
        for i in range(26):
            ph = (T * .55 + i * .137) % 1; x0 = SX0 + 60 + (i * 97) % 840; yy = 1130 - ph * 170
            spark(c, x0 + math.sin(T * 2 + i) * 8, yy, 5, GOLD, flow * math.sin(math.pi * ph))
        for i in range(2):
            ph = (T * .45 + i * .5) % 1; xx = lerp(620, 860, ph); yy = 1020 - math.sin(math.pi * ph) * 120
            spark(c, xx, yy, 6, GOLD, flow * math.sin(math.pi * ph))
    # animals, back to front
    items = [('z', *h, i) for i, h in enumerate(HERD)] + [('l', *h, 9 + i) for i, h in enumerate(LIONS)]
    for kind, x, y, s, d, i in sorted(items, key=lambda q: q[2]):
        k = back(seg(pop, i * .06, i * .06 + .3)) if pop < 1 else 1
        if k <= .01: continue
        bobv = math.sin(T * 2 + i) * 2
        if kind == 'z': zebra(c, x + math.sin(T * .6 + i) * 6, y, s * k, a=clamp(k * 3), walk=T * 3 + i if zt < 0 else 0, d=d)
        else: lion(c, x, y + bobv * 0, s * k, a=clamp(k * 3) * lion_a, walk=0, d=d)
    for i in range(10): tuft(c, SX0 + 20 + i * 98, SY1 + 6, 46, 1, math.sin(T * 1.7 + i) * .4)
    c.restore()
    c.append_path(win); c.set_source_rgba(*light(SOFT, .2), .55); c.set_line_width(5); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

# ---------------------------------------------------------------- energy levels (equal bars <-> pyramid)
TIERS = [('GRASS', GRASS, GRASS_D), ('ZEBRAS', ZEB, ZEB_D), ('LIONS', LION, LION_D)]
def tiers(c, cx, yb, m, k, pcts=None, sc=1., T=0., show=(1, 1, 1), heat=0., names=True):
    """3 energy levels stacked bottom->top. m = 0: equal bars (the myth), m = 1: energy pyramid. pcts: labels per level."""
    th, gap = 132 * sc, 12 * sc
    def wy(h): return lerp(560 * sc, 780 * sc - 640 * sc * h / (3 * th + 2 * gap), m)
    for i, (nm, col, dk) in enumerate(TIERS):
        kk = k * show[i]
        if kk <= .01: continue
        y0 = yb - i * (th + gap); y1 = y0 - th
        wb, wtp = wy(i * (th + gap)), wy(i * (th + gap) + th)
        if m < .02: wtp = wb
        c.save(); c.push_group()
        c.new_path(); c.move_to(cx - wb / 2, y0); c.line_to(cx + wb / 2, y0); c.line_to(cx + wtp / 2, y1); c.line_to(cx - wtp / 2, y1); c.close_path()
        p = c.copy_path(); g = cairo.LinearGradient(0, y1, 0, y0); g.add_color_stop_rgb(0, *light(col, .25)); g.add_color_stop_rgb(1, *tint(col, .8))
        c.set_source(g); c.fill(); c.append_path(p); c.set_source_rgb(*tint(dk, .75)); c.set_line_width(4 * sc); c.stroke()
        c.move_to(cx - wtp / 2 + 10, y1 + 8 * sc); c.line_to(cx + wtp / 2 - 10, y1 + 8 * sc); c.set_source_rgba(1, 1, 1, .3); c.set_line_width(5 * sc); c.stroke()
        lab = nm + ((' ' + pcts[i]) if pcts else '') if names else (pcts[i] if pcts else '')
        fs = fit(c, lab, 46 * sc, max(60, (wb + wtp) / 2 - 44 * sc))
        text(c, lab, cx, y0 - th * (.42 if i == 2 and m > .5 else .5) + fs * .36, fs, INK if i != 2 else (0.20, 0.10, 0.02), 1, 'black')
        c.pop_group_to_source(); c.paint_with_alpha(kk); c.restore()
        if heat > .01:
            for sd in (-1, 1): heatwave(c, cx + sd * (wb / 2 + 30 * sc), y0 - th * .5, sd, heat * kk, T + i, sc)

def heatwave(c, x, y, sd, k, T, sc=1.):
    """wavy heat lines drifting outward/upward from a point"""
    if k <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for j in range(3):
        ph = (T * .8 + j / 3) % 1; a = k * math.sin(math.pi * ph)
        c.new_path()
        for n in range(16):
            q = n / 15; xx = x + sd * (q * 80 + ph * 40) * sc; yy = y - (q * 50 + ph * 30) * sc + math.sin(q * 9 + T * 6) * 7 * sc - (j - 1) * 26 * sc
            c.line_to(xx, yy)
        c.set_source_rgba(*HEAT, a); c.set_line_width(6 * sc); c.stroke()
    c.restore()

def node(c, x, y, kind, k, T, lab, sub=None):
    """food-chain node: rounded card with the organism inside"""
    if k <= .01: return
    s = .6 + .4 * back(k)
    c.save(); c.translate(x, y); c.scale(s, s); c.translate(-x, -y)
    card(c, x - 92, y - 92, 184, 184, clamp(k * 2), CARD, None, r=30)
    c.save(); c.rectangle(x - 88, y - 88, 176, 176); c.clip()
    if kind == 'sun':
        gl = cairo.RadialGradient(x, y, 10, x, y, 90); gl.add_color_stop_rgba(0, *SUN, .6); gl.add_color_stop_rgba(1, *SUN, 0); c.set_source(gl); c.paint()
        c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(10):
            an = i * math.pi / 5 + T * .5; c.move_to(x + math.cos(an) * 54, y + math.sin(an) * 54); c.line_to(x + math.cos(an) * 72, y + math.sin(an) * 72)
        c.set_source_rgb(*SUN); c.set_line_width(8); c.stroke(); c.restore()
        sphere(c, x, y, 40, SUN, (0.95, 0.55, 0.25))
    elif kind == 'grass':
        contact(c, x, y + 58, 150, .4)
        for dx in (-44, 0, 44): tuft(c, x + dx, y + 58, 80 + (dx == 0) * 30, 1, math.sin(T * 1.6 + dx) * .3)
    elif kind == 'zebra': zebra(c, x - 18, y + 64, .52)
    else: lion(c, x - 22, y + 62, .55)
    c.restore(); c.restore()
    text(c, lab, x, y + 140, 38, CREAM, clamp(k * 2), 'black', outline=8)
    if sub: text(c, sub, x, y + 180, 27, SOFT, clamp(k * 2), 'semi', outline=5)

def flow_arrow(c, x0, x1, y, k, T):
    if k <= .01: return
    arrow(c, x0, y, lerp(x0, x1, eout(k)), y, GOLD, 10, k)
    for j in range(2):
        ph = (T * 1.2 + j * .5) % 1
        spark(c, lerp(x0, x1 - 20, ph), y, 5, light(GOLD, .3), k * math.sin(math.pi * ph))

# ---------------------------------------------------------------- scenes
def sc_moment(c, u, D, b, T):
    tz, tl = wt(b, 'zebras'), wt(b, 'lions')
    badge(c)
    head(c, 'MANY ZEBRAS', 400, 112, CREAM, max(.001, back(seg(u, -.4, .25))) if u < .25 else 1)
    savanna(c, T, pop=seg(u, -.5, 1.1))
    kl = seg(u, tl - .2, tl + .15)
    pill(c, 'FEW LIONS', 815, 905, 40, GOLD, INK, kl, .6 + .4 * back(kl))
    kb = seg(u, .6, 1.0)
    pill(c, 'FOOD CHAIN', W / 2, 1200, 34, SOFT, INK, kb, .7 + .3 * back(kb), 'black', 24)

def sc_why(c, u, D, b, T):
    tw2, te, tl = wt(b, 'heres'), wt(b, 'energy'), wt(b, 'lions')
    badge(c)
    head(c, "HERE'S WHY", 400, 84, GOLD, seg(u, tw2 - .45, tw2))
    savanna(c, T, flow=seg(u, te - .4, te + .3), lion_a=1 - .35 * seg(u, tl - .2, tl + .3))
    k = seg(u, tl - .4, tl + .1)
    pill(c, 'MOST ENERGY NEVER REACHES LIONS', W / 2, 520, 34, GOLD, INK, k, .7 + .3 * back(k), 'black', 24)
    pill(c, 'FOOD CHAIN', W / 2, 1200, 34, SOFT, INK, 1, 1, 'black', 24)

def sc_bridge(c, u, D, b, T):
    te, tf = wt(b, 'energy'), wt(b, 'food')
    badge(c)
    c.save(); c.translate(540, 900); s = 1 - .25 * ease(seg(u, 0, .6)); c.scale(s, s); c.translate(-540, -900)
    c.push_group(); savanna(c, T, flow=1); c.pop_group_to_source(); c.paint_with_alpha(1 - .6 * ease(seg(u, 0, .6)))
    c.restore()
    head(c, 'HOW DOES ENERGY FLOW', 420, 70, SOFT, seg(u, te - .5, te))
    head(c, 'IN A FOOD CHAIN?', 545, 112, GOLD, seg(u, tf - .3, tf + .1))

NX = (180, 400, 620, 840); NY = 800
def sc_big(c, u, D, b, T):
    ts, tg, tz, tl = wt(b, 'sunlight'), wt(b, 'grass'), wt(b, 'zebras'), wt(b, 'lions', 1)
    k = seg(u, 0, .35)
    pill(c, 'THE BIG PICTURE', W / 2, 340, 40, CREAM, INK, k, .7 + .3 * back(k))
    head(c, 'ENERGY FLOWS UP THE CHAIN', 450, 66, CREAM, seg(u, .1, .5))
    times = (ts, tg, wt(b, 'zebras'), tl)
    kinds = ('sun', 'grass', 'zebra', 'lion'); labs = ('SUN', 'GRASS', 'ZEBRA', 'LION')
    subs = ('energy in', 'producer', 'eats grass', 'eats zebras')
    for i in range(4):
        kk = seg(u, times[i] - .35, times[i] + .1)
        node(c, NX[i], NY, kinds[i], kk, T, labs[i], subs[i])
        if i: flow_arrow(c, NX[i - 1] + 96, NX[i] - 96, NY, seg(u, times[i] - .5, times[i]), T)
    kf = seg(u, tl + .2, tl + .6)
    text(c, 'one food chain', W / 2, 1090, 36, light(GOLD, .3), kf, 'xbold', outline=6)

def sc_myth(c, u, D, b, T):
    ta, tu, tn = wt(b, 'all'), wt(b, 'up'), wt(b, 'doesnt')
    k = seg(u, 0, .3)
    pill(c, 'MYTH', W / 2, 340, 40, RED, INK, k, .7 + .3 * back(k))
    kh = seg(u, ta - .3, ta + .1)
    head(c, 'ALL THE ENERGY MOVES UP?', 450, 70, CREAM, kh)
    sh = shake(u, tn, .45, 12)
    c.save(); c.translate(sh, 0)
    tiers(c, W / 2, 1110, 0, seg(u, .1, .5), pcts=('100%', '100%', '100%'), show=(1, seg(u, tu - .6, tu - .3) or 0, seg(u, tu - .3, tu) or 0))
    for i in range(2):
        arrow(c, 860, 1040 - i * 144, 860, 940 - i * 144, GOLD, 10, seg(u, tu - .5 + i * .3, tu - .2 + i * .3))
    c.restore()
    kx = seg(u, tn - .15, tn + .15)
    strike(c, 150, 930, 430, kx); xmark(c, W / 2, 860, 2.2, kx)

def sc_answer(c, u, D, b, T):
    tt, tp, tl = wt(b, 'ten'), wt(b, 'percent'), wt(b, 'level')
    k = seg(u, 0, .3)
    head(c, 'ONLY ABOUT 10%', 400, 104, GOLD, seg(u, tt - .4, tt))
    head(c, 'MOVES UP EACH LEVEL', 500, 66, CREAM, seg(u, tl - .7, tl - .3))
    m = ease(seg(u, tt - .3, tp + .4))
    pc = ('100%', '10%', '1%') if m > .5 else ('100%', '100%', '100%')
    tiers(c, W / 2, 1110, m, 1, pcts=pc)
    ka = seg(u, tp, tp + .4)
    for i in range(2):
        y = 1040 - i * 144
        arrow(c, 900, y, 900, y - 110, GOLD, 9, ka)
        pill(c, '10%', 960 - 0, y - 55, 28, GOLD, INK, ka, .8 + .2 * back(ka), 'black', 14)

def sc_hook2(c, u, D, b, T):
    tx, tr = wt(b, 'exam'), wt(b, 'rest')
    pill(c, 'ON THE AP BIO EXAM', W / 2, 340, 44, GOLD, INK, seg(u, 0, .3), .6 + .4 * back(seg(u, 0, .4)))
    kr = seg(u, tr - .5, tr)
    head(c, 'WHERE DOES THE REST GO?', 470, 70, CREAM, kr)
    k = seg(u, 0, .4)
    c.save(); c.translate(300, 900); c.scale(1.25, 1.25); c.translate(-300, -900); node(c, 300, 900, 'grass', k, T, 'GRASS'); c.restore()
    zebra(c, 770, 1060, .95, k, walk=T * 3)
    arrow(c, 410, 900, 610, 900, GOLD, 12, k)
    pill(c, '10%', 510, 845, 38, GOLD, INK, k)
    kq = seg(u, tr - .4, tr + .2)
    arrow(c, 300, 790, 300, 600, HEAT, 18, kq)
    text(c, '90%', 470, 660, 110, HEAT, kq, 'black', 'left', outline=12, sc=.6 + .4 * back(kq))
    text(c, '?', 760, 680, 150, GOLD, seg(u, tr, tr + .3), 'black', outline=12)
    heatwave(c, 330, 720, 1, kq, T)

def sc_burn(c, u, D, b, T):
    tb, tm, tw_ = wt(b, 'burns'), wt(b, 'moving'), wt(b, 'warm')
    k = seg(u, 0, .3)
    head(c, 'USED UP STAYING ALIVE', 360, 76, CREAM, k)
    zebra(c, 560, 1110, 1.35, k, walk=T * 4 * seg(u, tm - .3, tm), d=1)
    kb = seg(u, tb - .3, tb + .3)
    for j, (xx, yy) in enumerate(((420, 760), (620, 700), (760, 780))):
        heatwave(c, xx, yy, 1 if j % 2 else -1, kb, T + j * .3, 1.2)
    km = seg(u, tm - .2, tm + .15); kw = seg(u, tw_ - .2, tw_ + .15)
    pill(c, 'MOVING', 260, 560, 44, SKYBLUE, INK, km, .6 + .4 * back(km))
    pill(c, 'STAYING WARM', 760, 560, 44, HEAT, INK, kw, .6 + .4 * back(kw))
    kh = seg(u, tw_ + .2, tw_ + .6)
    pill(c, '→ LOST AS HEAT', W / 2, 1200, 38, HEAT, INK, kh, .7 + .3 * back(kh), 'black', 26)

def sc_title(c, u, D, b, T):
    """title card (no captions)"""
    tp = wt(b, 'pyramid')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 760); c.scale(.8 + .16 * k, .8 + .16 * k); c.translate(-W / 2, -760)
    card(c, 60, 300, 960, 900, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'ECOLOGY · ENERGY FLOW', W / 2, 395, 44, SOFT, clamp(k * 2), spacing=3)
    text(c, 'ENERGY', W / 2, 530, 140, GOLD, clamp(k * 2), spacing=2)
    kf = seg(u, tp - .3, tp + .2)
    text(c, 'PYRAMID', W / 2, 650, 110, CREAM, max(.35 * clamp(k), kf), 'black', sc=.85 + .15 * back(kf))
    text(c, 'each level ≈ 1/10 of the one below', W / 2, 730, fit(c, 'each level ≈ 1/10 of the one below', 40, 820, 'semi'), SOFT, kf, 'semi')
    tiers(c, W / 2, 1140, 1, clamp(k * 1.5), pcts=('100%', '10%', '1%'), sc=.82, show=(1, seg(u, .3, .6), seg(u, .5, .8)))
    c.restore()
    for i in range(16):
        an = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        spark(c, W / 2 + math.cos(an) * rr * .92, 760 + math.sin(an) * rr, 5, (GOLD, GRASS, TEAL)[i % 3], .6 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i)))

def sc_oneway(c, u, D, b, T):
    to, th, tl = wt(b, 'one'), wt(b, 'heat'), wt(b, 'level')
    ko = seg(u, to - .3, to + .1)
    head(c, 'ONE WAY', 380, 110, GOLD, ko)
    kh = seg(u, th - .3, th + .2)
    tiers(c, 500, 1110, 1, seg(u, 0, .35), pcts=('', '', ''), sc=.9, T=T, heat=kh)
    # big one-way arrow up the right side, sun feeding the base
    arrow(c, 930, 1120, 930, lerp(1120, 640, eout(ko)), GOLD, 20, ko)
    text(c, 'NOT RECYCLED', W / 2, 480, 44, SOFT, seg(u, tl - .2, tl + .3), 'xbold', outline=8)
    pill(c, 'LOST AS HEAT', 500, 590, 44, HEAT, INK, kh, .6 + .4 * back(kh))
    sphere(c, 140, 1150, 34 * seg(u, 0, .4) + .01, SUN, (0.95, 0.55, 0.25), seg(u, 0, .4))

def sc_callback(c, u, D, b, T):
    tz, tf = wt(b, 'zebras'), wt(b, 'few')
    badge(c, seg(u, 0, .3))
    head(c, 'MANY ZEBRAS', 400, 96, CREAM, seg(u, tz - .4, tz))
    savanna(c, T, flow=.8)
    kl = seg(u, tf - .3, tf + .1)
    pill(c, 'FEW LIONS', 815, 905, 44, GOLD, INK, kl, .6 + .4 * back(kl))
    for j in range(10):
        if kl > 0:
            an = j * 2 * math.pi / 10 + T; rr = 60 + 70 * eout(kl)
            spark(c, 815 + math.cos(an) * rr * 1.6, 905 + math.sin(an) * rr * .6, 5, GOLD, (1 - kl) * .8 + .2)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 110, 250, 860, 690, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, 'Energy pyramid:', W / 2, 365, 70, GOLD, a, 'black')
    text(c, '~10% passes up each level', W / 2, 445, fit(c, '~10% passes up each level', 60, 780), CREAM, a, 'black')
    text(c, 'the rest is lost as heat', W / 2, 515, 42, SOFT, a, 'semi')
    tiers(c, W / 2, 915, 1, a, pcts=('100%', '10%', '1%'), sc=.7)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1040, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next bio exam', W / 2, 1123, fit(c, 'for your next bio exam', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free biology questions → link in bio'
    text(c, hub, W / 2, 1210, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

B_T0 = {'moment': 0.}
SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'myth': sc_myth, 'answer': sc_answer, 'hook2': sc_hook2,
          'burn': sc_burn, 'title': sc_title, 'oneway': sc_oneway, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .3, 'why': .2, 'bridge': .2, 'big': .5, 'myth': .4, 'answer': .6, 'hook2': .3, 'burn': .5, 'title': .9, 'oneway': .5, 'callback': .4, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': GOLD, 'why': GOLD, 'bridge': GOLD, 'big': TEAL, 'myth': RED, 'answer': GOLD, 'hook2': GOLD, 'burn': HEAT, 'title': GOLD, 'oneway': HEAT, 'callback': GOLD, 'cta': SKYBLUE}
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
EMPH = {'savanna', 'zebras', 'lions', 'energy', 'food', 'chain', 'sunlight', 'grass', 'all', 'ten', 'percent', 'exam', 'rest', 'burns', 'warm', 'pyramid', 'heat', 'one', 'few', 'doesnt'}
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
