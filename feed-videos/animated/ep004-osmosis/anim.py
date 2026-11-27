"""Episode 004 — Osmosis (format A, parable). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 004 — Osmosis (format A, parable)
RUBY_C, RUBY_D = (0.95, 0.38, 0.40), (0.56, 0.11, 0.16)
DROP_C, DROP_D = (0.60, 0.85, 1.0), (0.16, 0.42, 0.68)
SALT_C, SALT_D = (0.99, 0.97, 0.91), (0.66, 0.62, 0.52)
SALTY_T, SALTY_B = (0.55, 0.42, 0.18), (0.26, 0.18, 0.07)
PLAIN_T, PLAIN_B = (0.24, 0.52, 0.70), (0.07, 0.20, 0.34)
STRAW_C, STRAW_D = (0.93, 0.27, 0.32), (0.55, 0.08, 0.13)
LEAF_C, LEAF_D = (0.44, 0.74, 0.42), (0.17, 0.40, 0.18)
COUNTER = 1180
TX0, TX1, TTOP, TFLOOR = 110, 970, 455, 1165
SURF = TTOP + 70
CX, CY = 540, 840

RNG2 = np.random.default_rng(31)
BUBS = [(RNG2.uniform(0, W), RNG2.uniform(0, H), RNG2.uniform(6, 24), RNG2.uniform(.3, 1)) for _ in range(34)]
SALTS = [(RNG2.uniform(TX0 + 70, TX1 - 70), RNG2.uniform(SURF + 60, TFLOOR - 60), RNG2.uniform(.7, 1.2), RNG2.uniform(0, 6.28)) for _ in range(16)]
OSALT = [(RNG2.uniform(640, 960), RNG2.uniform(520, 1120), RNG2.uniform(0, 6.28), RNG2.uniform(.6, 1.2)) for _ in range(13)]

def background(c, T, glow=TEAL):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(.55, *BG1); g.add_color_stop_rgb(1, *BG0)
    c.set_source(g); c.paint()
    gl = cairo.RadialGradient(540, 760, 40, 540, 760, 800); gl.add_color_stop_rgba(0, *glow, .17); gl.add_color_stop_rgba(1, *glow, 0)
    c.set_source(gl); c.paint()
    # far layer: faint lab-tile hex grid drifting
    c.save(); c.translate(-(T * 6) % 104, 0); c.set_line_width(2); c.set_source_rgba(1, 1, 1, .03)
    for row in range(0, 13):
        for col in range(0, 13):
            cx = col * 104 + (52 if row % 2 else 0); cy = 120 + row * 90
            c.new_sub_path()
            for k in range(6):
                a = math.pi / 6 + k * math.pi / 3; c.line_to(cx + 52 * math.cos(a), cy + 52 * math.sin(a))
            c.close_path()
    c.stroke(); c.restore()
    # mid layer: soft bokeh
    for x, y, r, ci, d in BOKEH[:16]:
        xx = (x + T * 10 * d) % (W + 240) - 120; yy = y + math.sin(T * .5 + x) * 10 * d
        rg = cairo.RadialGradient(xx, yy, 0, xx, yy, r * d)
        rg.add_color_stop_rgba(0, *BCOL[ci], .08 * d); rg.add_color_stop_rgba(1, *BCOL[ci], 0)
        c.set_source(rg); c.arc(xx, yy, r * d, 0, 2 * math.pi); c.fill()
    # near layer: rising bubbles (parallax by depth)
    for x, y, r, d in BUBS:
        yy = (y - T * 40 * d) % (H + 100) - 50; xx = x + math.sin(T * 1.3 + y) * 12 * d
        if yy > COUNTER: continue
        c.set_line_width(2 + d); c.set_source_rgba(*DROP_C, .10 * d); c.arc(xx, yy, r * d, 0, 2 * math.pi); c.stroke()
        c.set_source_rgba(1, 1, 1, .12 * d); c.arc(xx - r * d * .35, yy - r * d * .35, r * d * .22, 0, 2 * math.pi); c.fill()
    # lab counter
    g = cairo.LinearGradient(0, COUNTER - 18, 0, H)
    g.add_color_stop_rgb(0, 0.21, 0.26, 0.35); g.add_color_stop_rgb(.05, 0.15, 0.19, 0.27); g.add_color_stop_rgb(.25, 0.07, 0.09, 0.14); g.add_color_stop_rgb(1, 0.03, 0.04, 0.06)
    c.rectangle(0, COUNTER - 18, W, H); c.set_source(g); c.fill()
    c.rectangle(0, COUNTER - 18, W, 4); c.set_source_rgba(1, 1, 1, .18); c.fill()
    r = cairo.LinearGradient(0, COUNTER, 0, COUNTER + 160); r.add_color_stop_rgba(0, *glow, .10); r.add_color_stop_rgba(1, *glow, 0)
    c.rectangle(0, COUNTER, W, 160); c.set_source(r); c.fill()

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

# ---------------------------------------------------------------- props
def cube(c, x, y, s, ang=0., a=1.):
    if a <= 0: return
    c.save(); c.translate(x, y); c.rotate(ang)
    rrect(c, -s / 2 + 3, -s / 2 + 5, s, s, s * .22); c.set_source_rgba(0, 0, 0, .28 * a); c.fill()
    g = cairo.LinearGradient(-s / 2, -s / 2, s / 2, s / 2); g.add_color_stop_rgba(0, *SALT_C, a); g.add_color_stop_rgba(1, *mix(SALT_C, SALT_D, .7), a)
    rrect(c, -s / 2, -s / 2, s, s, s * .22); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*tint(SALT_D, .8), a); c.set_line_width(max(2, s * .08)); c.stroke()
    rrect(c, -s * .32, -s * .34, s * .34, s * .16, s * .08); c.set_source_rgba(1, 1, 1, .8 * a); c.fill()
    c.restore()

def drop(c, x, y, s, ang=0., a=1., col=DROP_C, dark=DROP_D):
    """teardrop; ang = direction of travel (round end leads, tip trails)"""
    if a <= 0 or s <= .5: return
    c.save(); c.translate(x, y); c.rotate(ang + math.pi)
    c.move_to(s * 1.75, 0); c.arc(0, 0, s, .72, 2 * math.pi - .72); c.close_path()
    g = cairo.RadialGradient(-s * .3, -s * .3, s * .1, 0, 0, s * 1.4)
    g.add_color_stop_rgba(0, *light(col, .5), a); g.add_color_stop_rgba(.5, *col, a); g.add_color_stop_rgba(1, *dark, a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(dark, .85), a); c.set_line_width(max(2, s * .16)); c.stroke()
    c.set_source_rgba(1, 1, 1, .75 * a); c.arc(-s * .1, -s * .38, s * .22, 0, 2 * math.pi); c.fill()
    c.restore()

def tank(c, kind, T, a=1., x0=TX0, x1=TX1, top=TTOP, floor=TFLOOR, salts=True):
    """glass tank; kind 0 = salty (amber, salt cubes), 1 = plain water (blue)"""
    if a <= 0: return
    w = x1 - x0; sy = top + 70
    c.save(); c.push_group()
    contact(c, (x0 + x1) / 2, floor + 6, w * 1.05, .55)
    rrect(c, x0, top, w, floor - top, 42); c.set_source_rgba(1, 1, 1, .035); c.fill()
    c.save(); rrect(c, x0 + 8, top + 8, w - 16, floor - top - 16, 36); c.clip()
    ct = mix(SALTY_T, PLAIN_T, kind); cb = mix(SALTY_B, PLAIN_B, kind)
    def wave():
        c.move_to(x0, floor); c.line_to(x0, sy)
        for i in range(41):
            xx = x0 + w * i / 40; c.line_to(xx, sy + 7 * math.sin(xx * .018 + T * 2.2))
        c.line_to(x1, floor); c.close_path()
    g = cairo.LinearGradient(0, sy, 0, floor); g.add_color_stop_rgba(0, *ct, .70); g.add_color_stop_rgba(1, *cb, .88)
    wave(); c.set_source(g); c.fill()
    for i in range(4):     # caustic light bands drifting
        xx = x0 + ((T * 25 + i * 260) % (w + 300)) - 150
        c.move_to(xx, sy); c.line_to(xx + 70, sy); c.line_to(xx - 90, floor); c.line_to(xx - 160, floor); c.close_path()
        c.set_source_rgba(1, 1, 1, .035); c.fill()
    c.new_path()
    for i in range(41):
        xx = x0 + w * i / 40; c.line_to(xx, sy + 7 * math.sin(xx * .018 + T * 2.2))
    c.set_source_rgba(1, 1, 1, .35); c.set_line_width(4); c.stroke()
    if salts and kind < 1:
        for x, y, s, ph in SALTS:
            cube(c, x + 12 * math.sin(T * .7 + ph), y + 10 * math.sin(T * .9 + ph * 2), 24 * s, .4 * math.sin(T * .5 + ph), 1 - kind)
    c.restore()
    rrect(c, x0, top, w, floor - top, 42); c.set_source_rgba(*light(BG1, .45), .55); c.set_line_width(6); c.stroke()
    rrect(c, x0 + 22, top + 30, 16, floor - top - 90, 8); c.set_source_rgba(1, 1, 1, .10); c.fill()
    rrect(c, x1 - 40, top + 50, 8, 160, 4); c.set_source_rgba(1, 1, 1, .08); c.fill()
    rrect(c, x0 - 8, top - 8, w + 16, 20, 10); c.set_source_rgba(*light(BG1, .35), .8); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def ruby(c, x, y, r, mood='calm', T=0, cren=0., swell=0., a=1., sq=1., look=0., seed=4, shadow=None):
    """Ruby, a red blood cell. cren 0..1 = shrivelled (crenated), swell 0..1 = swollen."""
    if a <= 0 or r <= 1: return
    rr = r * (1 - .30 * cren + .42 * swell)
    if shadow: contact(c, x, shadow, rr * 1.7, .4 * a)
    wob = 1 + .02 * math.sin(T * 2.4 + seed)
    c.save(); c.push_group(); c.save(); c.translate(x, y); c.scale(sq * wob, wob / sq)
    def path():
        c.new_path(); n = 140
        for i in range(n + 1):
            th = 2 * math.pi * i / n
            k = 1 + cren * (.085 * math.sin(13 * th + 1.3) + .03 * math.sin(7 * th + T))
            k *= 1 + .02 * swell * math.sin(T * 9 + 3 * th)
            c.line_to(rr * k * math.cos(th), rr * k * math.sin(th) * .93)
        c.close_path()
    if swell > .6:      # danger glow
        pg = cairo.RadialGradient(0, 0, rr * .8, 0, 0, rr * 1.5); pa = (swell - .6) * 1.2 * (.6 + .4 * math.sin(T * 12))
        pg.add_color_stop_rgba(0, *RED, .45 * pa); pg.add_color_stop_rgba(1, *RED, 0)
        c.set_source(pg); c.arc(0, 0, rr * 1.5, 0, 2 * math.pi); c.fill()
    path()
    g = cairo.RadialGradient(-rr * .35, -rr * .45, rr * .05, 0, 0, rr * 1.1)
    g.add_color_stop_rgb(0, *light(RUBY_C, .45)); g.add_color_stop_rgb(.45, *RUBY_C); g.add_color_stop_rgb(1, *mix(RUBY_C, RUBY_D, .8))
    c.set_source(g); c.fill_preserve()
    c.save(); c.clip_preserve()
    d = cairo.RadialGradient(0, rr * .12, rr * .05, 0, rr * .12, rr * .6); d.add_color_stop_rgba(0, *RUBY_D, .30); d.add_color_stop_rgba(1, *RUBY_D, 0)
    c.set_source(d); c.paint()        # biconcave dimple
    bl = cairo.LinearGradient(0, rr * .2, 0, rr); bl.add_color_stop_rgba(0, *RUBY_D, 0); bl.add_color_stop_rgba(1, *RUBY_D, .35)
    c.set_source(bl); c.paint(); c.restore()
    c.set_source_rgb(*tint(RUBY_D, .85)); c.set_line_width(6.5); c.stroke()
    c.set_source_rgba(1, 1, 1, .22); c.set_line_width(rr * .05); c.arc(0, 0, rr * .84, 3.6, 4.6); c.stroke()
    c.save(); c.translate(-rr * .42, -rr * .5); c.rotate(-.6); c.scale(1, .55)
    c.set_source_rgba(1, 1, 1, .6); c.arc(0, 0, rr * .16, 0, 2 * math.pi); c.fill(); c.restore()
    if swell > .45:     # stretch marks
        c.set_source_rgba(1, 1, 1, .35 * (swell - .45) / .55); c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for th in (.4, 2.5, 4.2):
            c.arc(0, 0, rr * .9, th, th + .25); c.stroke()
    c.restore()
    fs = (r / 58) * (.75 + .25 * rr / r)
    face(c, x + look * 4, y - rr * .12, fs, mood, T, seed, look)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def flow(c, x, y, r, T, out=True, n=14, a=1., spread=230, seed=0., s=13):
    if a <= 0: return
    for i in range(n):
        th = i * 2 * math.pi / n + seed + .2 * math.sin(i * 3.7)
        ph = (T * .75 + i * .618) % 1
        d = r + 20 + spread * (ph if out else 1 - ph)
        drop(c, x + d * math.cos(th), y + d * math.sin(th) * .93, s, th if out else th + math.pi, a * math.sin(math.pi * ph))

def label(c, s, x, y, col, k, size=36, fg=INK):
    pill(c, s, x, y, size, col, fg, clamp(k * 2), .7 + .3 * back(k))

def shake(u, t0, dur=.4, amp=9):
    return math.sin(u * 70) * amp * (1 - seg(u, t0, t0 + dur)) if t0 <= u else 0

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'Why does salt water', W / 2, 315, 78, CREAM, 1, outline=12, sc=sc)
    text(c, 'shrink a cell?', W / 2, 425, 108, GOLD, 1, outline=12, sc=sc * (1 + .03 * math.sin(T * 5)))
    tank(c, 0, T, 1, top=TTOP + 20)
    cr = .2 + .8 * ease(seg(u, 0, 2.0))
    ruby(c, CX, CY + 20, 175, 'worried' if u < 1.0 else 'shock', T, cren=cr, shadow=TFLOOR - 16)
    flow(c, CX, CY + 20, 175 * (1 - .3 * cr), T + .4, True, 16, 1, 250)
    text(c, '!', CX + 210, 690 - 10 * math.sin(T * 6), 90, RED, seg(u, 1.2, 1.4), outline=10)

def sc_meet(c, u, D, b, T):
    tr, tc, tb, tx = wt(b, 'ruby'), wt(b, 'red'), wt(b, 'bath'), wt(b, 'relaxing')
    k = back(seg(u, 0, .5), 1.4); bob = 14 * math.sin(T * 2.2)
    ruby(c, 470, 800 + bob, 180 * max(k, .01), 'happy' if u > tr else 'calm', T, look=.6, shadow=COUNTER - 30)
    label(c, 'RUBY', 470, 520 + bob, RUBY_C, seg(u, tr - .1, tr + .25), 44, CREAM)
    label(c, 'red blood cell', 470, 1050, CREAM, seg(u, tc - .1, tc + .3), 38)
    kb = back(seg(u, tb - .6, tb), 1.5)
    if kb > 0:     # thought bubble: a salty spa bath
        bx, by = 740, 430
        for i, (dx, dy, rr) in enumerate(((-210, 250, 16), (-180, 190, 24))):
            c.set_source_rgba(*light(CARD, .25), clamp(kb * 2)); c.arc(bx + dx, by + dy, rr * kb, 0, 2 * math.pi); c.fill()
        c.save(); c.translate(bx, by); c.scale(kb, kb)
        soft_shadow(c, -170, -130, 340, 260, 130, a=.5)
        g = cairo.LinearGradient(0, -130, 0, 130); g.add_color_stop_rgb(0, *light(CARD, .3)); g.add_color_stop_rgb(1, *light(CARD, .1))
        c.save(); c.scale(1, .76); c.arc(0, 0, 172, 0, 2 * math.pi); c.restore(); c.set_source(g); c.fill()
        # tub
        c.move_to(-110, -10); c.line_to(110, -10); c.curve_to(110, 70, 70, 85, 0, 85); c.curve_to(-70, 85, -110, 70, -110, -10); c.close_path()
        tg = cairo.LinearGradient(0, -10, 0, 85); tg.add_color_stop_rgb(0, *CREAM); tg.add_color_stop_rgb(1, 0.68, 0.70, 0.78)
        c.set_source(tg); c.fill_preserve(); c.set_source_rgb(0.42, 0.45, 0.55); c.set_line_width(5); c.stroke()
        rrect(c, -104, -22, 208, 22, 11); c.set_source_rgb(*SALTY_T); c.fill()
        for i in range(3): cube(c, -60 + i * 55, -34 - 8 * math.sin(T * 3 + i), 26, .3 * i)
        for i in range(4):
            ph = (T * 1.2 + i * .25) % 1; c.set_source_rgba(*GOLD, math.sin(math.pi * ph)); c.arc(-120 + i * 80, -60 - 50 * ph, 6, 0, 2 * math.pi); c.fill()
        c.restore()
        label(c, 'SALT BATH', bx, by - 150 * kb, GOLD, seg(u, tb - .2, tb + .2), 34)
    if u > tx:
        for i in range(5):
            ph = (T * .8 + i * .2) % 1; c.set_source_rgba(*GOLD, .8 * math.sin(math.pi * ph) * seg(u, tx, tx + .3))
            xx, yy = 470 + math.cos(i * 1.3) * 230, 800 + math.sin(i * 1.3) * 200 - 40 * ph
            s_ = 12; c.move_to(xx - s_, yy); c.line_to(xx, yy - s_ * .3); c.line_to(xx + s_, yy); c.line_to(xx, yy + s_ * .3); c.close_path(); c.fill()
            c.move_to(xx, yy - s_); c.line_to(xx + s_ * .3, yy); c.line_to(xx, yy + s_); c.line_to(xx - s_ * .3, yy); c.close_path(); c.fill()

def sc_mistake(c, u, D, b, T):
    th, ts, tr = wt(b, 'hops'), wt(b, 'shrivel'), wt(b, 'rushes')
    tank(c, 0, T, 1)
    label(c, 'SALT WATER', W / 2, 395, GOLD, seg(u, 0, .3), 36)
    land = th + .55; fall = back(seg(u, th - .1, land), 1.2)
    y = lerp(250, CY, fall)
    sq = 1 + .16 * math.sin(math.pi * seg(u, land, land + .35))
    cr = ease(seg(u, ts - .2, ts + 1.6))
    sx = shake(u, ts + .2, .5, 8)
    mood = 'happy' if u < land else ('worried' if u < tr else 'shock')
    ruby(c, CX + sx, y, 175, mood, T, cren=cr, sq=sq, shadow=TFLOOR - 16)
    if u > land:     # splash
        s = u - land; f = 1 - seg(s, 0, .7)
        for k_ in range(2):
            rr = 80 + 300 * eout(seg(s, k_ * .12, .7))
            c.save(); c.translate(CX, SURF); c.scale(1, .18); c.set_source_rgba(1, 1, 1, .4 * f); c.set_line_width(10); c.arc(0, 0, rr, 0, 2 * math.pi); c.stroke(); c.restore()
        for q in range(9):
            ang = math.pi + (q + .5) * math.pi / 9; v = 520 * (.7 + .3 * math.sin(q * 3.1))
            px = CX + math.cos(ang) * v * .7 * s; py = SURF - 40 + math.sin(ang) * v * s + 1300 * s * s
            if py < SURF: drop(c, px, py, 11, ang, f)
    ka = seg(u, tr - .3, tr + .3)
    flow(c, CX, CY, 175 * (1 - .3 * cr), T, True, 16, ka, 270)
    label(c, 'WATER OUT', 540, 1100, DROP_C, seg(u, tr - .1, tr + .25), 40)
    if ts + .1 < u < ts + .6:
        c.set_source_rgba(*RED, .14 * (1 - seg(u, ts + .1, ts + .6))); c.paint()

def sc_escalate(c, u, D, b, T):
    tp, ts1, ts2, tb = wt(b, 'plain'), wt(b, 'swells', 0), wt(b, 'swells', 1), wt(b, 'burst')
    kind = ease(seg(u, 0, .5))
    tank(c, kind, T, 1)
    label(c, 'PLAIN WATER', W / 2, 395, DROP_C, seg(u, .1, .45), 36)
    cr = 1 - ease(seg(u, .2, tp + .6))
    sw = .45 * ease(seg(u, ts1 - .5, ts1 + .4)) + .3 * ease(seg(u, ts2 - .4, ts2 + .4)) + .25 * ease(seg(u, tb - .3, tb + .3))
    mood = 'calm' if u < ts1 else ('worried' if u < ts2 else 'shock')
    sx = shake(u, tb, 1.0, 6) if u > tb else 0
    ruby(c, CX + sx, CY, 175, mood, T, cren=cr, swell=sw, shadow=TFLOOR - 16)
    rr = 175 * (1 - .3 * cr + .42 * sw)
    flow(c, CX, CY, rr, T, False, 16, seg(u, tp - .2, tp + .4), 260)
    label(c, 'WATER IN', 540, 1105, DROP_C, seg(u, tp, tp + .35) * (1 - seg(u, tb - .3, tb)), 40)
    if u > tb - .1:
        k = seg(u, tb - .1, tb + .2)
        label(c, 'MIGHT BURST!', 540, 1105, RED, k, 40, CREAM)
        c.set_source_rgba(*RED, .12 * (.5 + .5 * math.sin(T * 12)) * k); c.paint()

def membrane(c, x, y0, y1, T, pores, a=1.):
    step = 36
    for side in (-1, 1):
        y = y0
        while y <= y1:
            if all(abs(y - p) > 44 for p in pores):
                hx = x + side * 26 + 3 * math.sin(T * 2 + y * .05)
                c.set_source_rgba(*tint(GOLD, .75), a); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
                c.move_to(hx - side * 10, y - 5); c.line_to(x - side * 2, y - 6); c.stroke()
                c.move_to(hx - side * 10, y + 5); c.line_to(x - side * 2, y + 6); c.stroke()
                g = cairo.RadialGradient(hx - 4, y - 5, 2, hx, y, 17); g.add_color_stop_rgba(0, *light(GOLD, .5), a); g.add_color_stop_rgba(1, *GOLD_D, a)
                c.set_source(g); c.arc(hx, y, 15, 0, 2 * math.pi); c.fill_preserve(); c.set_source_rgba(*tint(GOLD_D, .8), a); c.set_line_width(3); c.stroke()
            y += step
    for p in pores:     # water channels
        for side in (-1, 1):
            rrect(c, x + side * 26 - 13, p - 40, 26, 80, 13)
            g = cairo.LinearGradient(x - 40, 0, x + 40, 0); g.add_color_stop_rgba(0, *TEAL, a); g.add_color_stop_rgba(1, *TEAL_D, a)
            c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(TEAL_D, .8), a); c.set_line_width(3); c.stroke()

def sc_twist(c, u, D, b, T):
    tt, tn, tc, tm, tw_, to = wt(b, 'twist'), wt(b, 'never'), wt(b, 'cross'), wt(b, 'membrane'), wt(b, 'water'), wt(b, 'toward')
    k = eout(seg(u, 0, .4))
    # two sides of the membrane
    rg = cairo.LinearGradient(0, 0, 540, 0); rg.add_color_stop_rgba(0, *RUBY_D, .45 * k); rg.add_color_stop_rgba(1, *RUBY_C, .25 * k)
    rrect(c, 60, 470, 480, 700, 40); c.set_source(rg); c.fill()
    sg = cairo.LinearGradient(540, 0, 1020, 0); sg.add_color_stop_rgba(0, *SALTY_T, .45 * k); sg.add_color_stop_rgba(1, *SALTY_B, .55 * k)
    rrect(c, 540, 470, 480, 700, 40); c.set_source(sg); c.fill()
    pores = (620, 820, 1020)
    membrane(c, 540, 490, 1150, T, pores, k)
    label(c, 'INSIDE RUBY', 300, 420, RUBY_C, seg(u, .1, .45), 34, CREAM)
    label(c, 'SALTY OUTSIDE', 790, 420, GOLD, seg(u, .25, .6), 34)
    # salt bounces off the membrane
    for i, (x, y, ph, s) in enumerate(OSALT):
        xx = 600 + abs(((T * 90 * s + x) % 720) - 360) * .95; yy = y + 14 * math.sin(T * 1.3 + ph)
        cube(c, min(xx, 980), yy, 30, .5 * math.sin(T + ph), k)
    kc = seg(u, tc - .2, tc + .2)
    if kc > 0:
        for p in (720, 920):
            cross(c, 600, p, 1.0, RED, kc * (.6 + .4 * math.sin(T * 8)))
        label(c, "salt can't cross", 790, 1110, RED, kc, 34, CREAM)
    # water through the channels, toward the salt
    kw = seg(u, tw_ - .3, tw_ + .3)
    for i in range(12):
        p = pores[i % 3]; ph = (T * .45 + i * .27) % 1
        xx = 120 + ph * 860; yy = p + 70 * math.sin(i * 2.3) * abs(xx - 540) / 430
        drop(c, xx, yy, 15, 0, kw * math.sin(math.pi * ph))
    label(c, 'water can', 300, 1110, DROP_C, kw, 34)
    # Ruby, small, reacting
    ruby(c, 170, 560, 55, 'shock' if u < to else 'happy', T, look=.6, a=k)
    ka = seg(u, to - .2, to + .3)
    if ka > 0:
        pill(c, 'WATER FOLLOWS SALT', W / 2, 320, 46, GOLD, INK, clamp(ka * 2), .7 + .3 * back(ka))
        farrow(c, 330, 520, 760, CREAM, ka, 14, ka)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 560); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 520); g.add_color_stop_rgba(0, *GOLD, .28 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 520, 0, 2 * math.pi); c.fill()
    card(c, -450, -220, 900, 440, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'OSMOSIS', 0, 20, 150, GOLD, clamp(k * 2), spacing=4)
    text(c, 'water crosses a membrane', 0, 110, 40, (0.80, 0.85, 0.93), seg(u, .5, .9), 'semi')
    text(c, 'toward more dissolved stuff', 0, 162, 40, (0.80, 0.85, 0.93), seg(u, .7, 1.1), 'semi')
    c.restore()
    for i in range(14):
        ang = i * 2 * math.pi / 14 + T * .4; rr = 470 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        c.set_source_rgba(*GOLD, a); c.arc(W / 2 + math.cos(ang) * rr * .9, 560 + math.sin(ang) * rr * .5, 6, 0, 2 * math.pi); c.fill()
    m = back(seg(u, .3, .8))
    ruby(c, 540, 1000 - 30 * abs(math.sin(T * 3.5)), 105 * max(m, .01), 'happy', T, a=clamp(m), shadow=COUNTER - 25)
    for i in range(3):
        ph = (T * .7 + i / 3) % 1; ang = -math.pi / 2 + (i - 1) * .9
        drop(c, 540 + math.cos(ang) * (150 + 60 * ph), 1000 + math.sin(ang) * (130 + 60 * ph), 12, ang, clamp(m) * math.sin(math.pi * ph))

def strawberry(c, x, y, s, mood, T, a=1.):
    c.save(); c.translate(x, y); c.scale(s, s)
    def body():
        c.move_to(0, 210); c.curve_to(-120, 160, -205, 40, -180, -60); c.curve_to(-160, -150, -70, -165, 0, -140)
        c.curve_to(70, -165, 160, -150, 180, -60); c.curve_to(205, 40, 120, 160, 0, 210); c.close_path()
    soft_shadow(c, -170, -150, 340, 360, 160, a=.35)
    body(); g = cairo.RadialGradient(-60, -80, 10, 0, 0, 230)
    g.add_color_stop_rgba(0, *light(STRAW_C, .4), a); g.add_color_stop_rgba(.45, *STRAW_C, a); g.add_color_stop_rgba(1, *STRAW_D, a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(STRAW_D, .85), a); c.set_line_width(6.5); c.stroke()
    for i in range(-3, 4):
        for j in range(5):
            sx = i * 46 + (23 if j % 2 else 0); sy = -70 + j * 52
            if abs(sx) > 150 - j * 22 or (abs(sx) < 70 and -60 < sy < 70): continue
            c.save(); c.translate(sx, sy); c.scale(1, 1.5); c.set_source_rgba(1.0, 0.86, 0.45, .9 * a); c.arc(0, 0, 5, 0, 2 * math.pi); c.fill(); c.restore()
    c.save(); c.translate(-80, -90); c.rotate(-.6); c.scale(1, .5); c.set_source_rgba(1, 1, 1, .5 * a); c.arc(0, 0, 26, 0, 2 * math.pi); c.fill(); c.restore()
    for i in range(5):     # leaves
        ang = -math.pi / 2 + (i - 2) * .55
        c.save(); c.translate(0, -140); c.rotate(ang + math.pi / 2)
        c.move_to(0, 0); c.curve_to(-26, -30, -14, -80, 0, -95); c.curve_to(14, -80, 26, -30, 0, 0); c.close_path()
        lg = cairo.LinearGradient(0, 0, 0, -95); lg.add_color_stop_rgba(0, *LEAF_D, a); lg.add_color_stop_rgba(1, *LEAF_C, a)
        c.set_source(lg); c.fill_preserve(); c.set_source_rgba(*tint(LEAF_D, .8), a); c.set_line_width(4); c.stroke(); c.restore()
    c.restore()
    face(c, x, y - 10 * s, s * 1.5, mood, T, 17, 0, a)

def sc_example(c, u, D, b, T):
    ts, tst, tp, tj = wt(b, 'sugar'), wt(b, 'strawberries'), wt(b, 'pulls'), wt(b, 'juice')
    k = back(seg(u, 0, .45), 1.4)
    # plate
    c.save(); c.translate(540, 1080); c.scale(1, .22)
    soft_shadow(c, -330, -330, 660, 660, 330, a=.4)
    g = cairo.RadialGradient(0, 0, 50, 0, 0, 330); g.add_color_stop_rgb(0, 0.88, 0.90, 0.95); g.add_color_stop_rgb(1, 0.58, 0.62, 0.72)
    c.arc(0, 0, 320, 0, 2 * math.pi); c.set_source(g); c.fill()
    pj = ease(seg(u, tp, D)); c.set_source_rgba(*STRAW_C, .55 * pj); c.arc(0, 0, 40 + 230 * pj, 0, 2 * math.pi); c.fill()
    c.restore()
    mood = 'calm' if u < tp else 'shock'
    strawberry(c, 540, 820 + 8 * math.sin(T * 2), .95 * max(k, .01), mood, T)
    # sugar falling
    ks = seg(u, ts - .3, ts + .2)
    for i in range(14):
        ph = (T * .9 + i * .37) % 1; xx = 330 + (i * 61) % 420; yy = 330 + ph * 420
        cube(c, xx, yy, 18, T * 2 + i, ks * (1 - seg(ph, .85, 1)))
    label(c, 'SUGAR', 250, 430, CREAM, seg(u, ts - .1, ts + .25), 38)
    # juice beads out and runs down
    kj = seg(u, tp - .2, tp + .4)
    for i in range(10):
        ang = math.pi * (.15 + .7 * (i / 9)); ph = (T * .5 + i * .31) % 1
        bx = 540 + math.cos(ang) * 175 * (1 - .2 * ph); by = 820 + math.sin(ang) * 120 - 40 + ph * 160
        drop(c, bx, by, 12 + 6 * ph, math.pi / 2, kj * math.sin(math.pi * min(1, ph * 1.3)), STRAW_C, STRAW_D)
    label(c, 'JUICE OUT', 820, 1130, STRAW_C, seg(u, tj - .1, tj + .25), 38, CREAM)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 350, 900, 790, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE: THE OUTSIDE', W / 2, 350, 36, GOLD, INK, clamp(k * 1.5))
    rows = [('HYPERTONIC', 'water leaves, cell shrinks', wt(b, 'hypertonic'), 1., 0.),
            ('HYPOTONIC', 'water enters, cell swells', wt(b, 'hypotonic'), 0., .7),
            ('ISOTONIC', 'no net flow, no change', wt(b, 'isotonic'), 0., 0.)]
    for i, (n, s, t_, cr, sw) in enumerate(rows):
        a = seg(u, t_ - .35, t_ + .05); y = 580 + i * 225; x0 = 0 - 40 * (1 - eout(a))
        bg = [SALTY_T, PLAIN_T, mix(SALTY_T, PLAIN_T, .5)][i]
        rrect(c, 140 + x0, y - 80, 160, 160, 30); c.set_source_rgba(*bg, .55 * a); c.fill()
        ruby(c, 220 + x0, y, 50, ['worried', 'shock', 'happy'][i], T, cren=cr * eout(seg(u, t_, t_ + .8)), swell=sw * eout(seg(u, t_, t_ + .8)), a=a, seed=i)
        text(c, n, 340 + x0, y - 6, 56, GOLD, a, 'black', align='left')
        text(c, s, 340 + x0, y + 52, 38, CREAM, a, 'semi', align='left')
    c.restore()

def sc_callback(c, u, D, b, T):
    td, tj, tz = wt(b, 'drips'), wt(b, 'just'), wt(b, 'size')
    k = back(seg(u, 0, .5), 1.3)
    bx = 360; sway = .03 * math.sin(T * 1.4)
    # stand
    c.set_source_rgba(0.55, 0.60, 0.70, 1); c.set_line_width(10); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(bx, 300); c.line_to(bx, 360); c.stroke()
    c.save(); c.translate(bx, 360); c.rotate(sway); c.scale(max(k, .01), max(k, .01))
    soft_shadow(c, -150, 20, 300, 440, 60, a=.45)
    rrect(c, -150, 20, 300, 440, 60)
    g = cairo.LinearGradient(-150, 0, 150, 0); g.add_color_stop_rgba(0, 0.90, 0.95, 1.0, .35); g.add_color_stop_rgba(1, 0.70, 0.80, 0.92, .25)
    c.set_source(g); c.fill()
    c.save(); rrect(c, -150, 20, 300, 440, 60); c.clip()
    lv = 150 + 10 * math.sin(T * 2)
    lg = cairo.LinearGradient(0, lv, 0, 460); lg.add_color_stop_rgba(0, *light(PLAIN_T, .35), .85); lg.add_color_stop_rgba(1, *PLAIN_T, .9)
    c.rectangle(-150, lv, 300, 320); c.set_source(lg); c.fill(); c.restore()
    rrect(c, -150, 20, 300, 440, 60); c.set_source_rgba(1, 1, 1, .55); c.set_line_width(6); c.stroke()
    rrect(c, -120, 50, 18, 360, 9); c.set_source_rgba(1, 1, 1, .25); c.fill()
    card(c, -105, 190, 210, 150, 1, CREAM, light(CREAM, .1), r=20)
    text(c, '0.9%', 0, 262, 64, INK, 1)
    text(c, 'SALINE', 0, 315, 36, RUBY_D, 1, 'black', spacing=2)
    rrect(c, -30, 460, 60, 40, 10); c.set_source_rgb(0.62, 0.66, 0.76); c.fill()
    c.restore()
    # tube and drips
    c.set_source_rgba(0.80, 0.88, 0.96, .7 * clamp(k)); c.set_line_width(12)
    c.move_to(bx, 870); c.curve_to(bx, 1040, 560, 1120, 650, 1000); c.stroke()
    for i in range(3):
        ph = (T * 1.3 + i / 3) % 1
        drop(c, bx, 880 + ph * 90, 10, math.pi / 2, clamp(k) * math.sin(math.pi * ph))
    bob = 16 * math.sin(T * 2.4)
    ruby(c, 760, 800 + bob, 140, 'happy', T, look=-.6, shadow=COUNTER - 30)
    # balanced two-way arrows: water in = water out
    ka = seg(u, tj - .2, tj + .3)
    if ka > 0:
        for d in (-1, 1):
            c.save(); c.translate(760, 800 + bob)
            c.set_source_rgba(*DROP_C, ka); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.arc(0, 0, 200, -math.pi / 2 - .5 + (0 if d > 0 else math.pi), -math.pi / 2 + .5 + (0 if d > 0 else math.pi)); c.stroke(); c.restore()
        label(c, 'JUST RIGHT', 760, 560 + bob, TEAL, ka, 40, CREAM)
    label(c, 'same as blood', 360, 1130, CREAM, seg(u, td, td + .35), 34)

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 430); c.scale(k * 1.05, k * 1.05)
    soft_shadow(c, -80, -120, 160, 230, 20, a=.6)
    c.move_to(-80, -120); c.line_to(80, -120); c.line_to(80, 110); c.line_to(0, 60); c.line_to(-80, 110); c.close_path()
    g = cairo.LinearGradient(-80, 0, 80, 0); g.add_color_stop_rgb(0, *light(GOLD, .25)); g.add_color_stop_rgb(1, *GOLD_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(GOLD_D, .7)); c.set_line_width(6); c.stroke()
    c.restore()
    text(c, 'Save this', W / 2, 690, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, 'for your next bio exam', W / 2, 770, 50, CREAM, seg(u, .25, .6) * .9, 'semi')
    m = back(seg(u, .3, .8))
    ruby(c, 400, 990 - 30 * abs(math.sin(T * 3.5)), 115 * max(m, .01), 'happy', T, a=clamp(m), shadow=COUNTER - 25)
    strawberry(c, 700, 990 - 12 * abs(math.sin(T * 3.5 + 1.2)), .5 * max(m, .01), 'happy', T, clamp(m))

SCENES = {'hook': sc_hook, 'meet': sc_meet, 'mistake': sc_mistake, 'escalate': sc_escalate, 'twist': sc_twist,
          'title': sc_title, 'example': sc_example, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .15, 'mistake': .3, 'escalate': .3, 'twist': .5, 'title': .4, 'example': .4, 'rule': .5, 'callback': .3, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
GLOW = {'mistake': GOLD, 'escalate': DROP_C, 'twist': GOLD, 'title': GOLD, 'example': RED, 'rule': GOLD, 'callback': TEAL, 'cta': GOLD}
REHOOK = {'meet': 0.0, 'mistake': 1.0, 'escalate': 0.0, 'twist': 0.0, 'title': 0.0, 'example': 0.0, 'rule': 0.0, 'callback': 0.0}
# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'salt', 'water', 'shrink', 'cell', 'ruby', 'red', 'blood', 'bath', 'shrivel', 'out', 'plain', 'swells', 'burst', 'twist', 'membrane', 'cross', 'sugar', 'strawberries', 'juice', 'hypertonic', 'hypotonic', 'isotonic', 'shrinks', 'change', 'size', 'exam', 'inside', 'drips', 'relaxing'}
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
    background(c, T, GLOW.get(b['id'], TEAL))
    # camera: slow push-in + transition zoom + re-hook pulse
    z = 1 + .03 * ease(u / b['D'])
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
