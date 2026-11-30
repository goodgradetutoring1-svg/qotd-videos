"""Episode 007 — Where does a tree's wood come from? Photosynthesis (format C, quiz). Polished motion-graphics look, drawn with Cairo.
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


# ================================================================ EPISODE 007 — Where does a tree's wood come from? (format C, quiz)
BLUE = (0.30, 0.56, 1.0); SKYBLUE = (0.42, 0.70, 1.0); ORANGE = (0.99, 0.58, 0.24)
DAY_T, DAY_B = (0.10, 0.25, 0.56), (0.33, 0.57, 0.86)
DUSK_T, DUSK_M, DUSK_B = (0.13, 0.09, 0.27), (0.55, 0.24, 0.32), (0.96, 0.55, 0.27)
HILL = 1185; GROUND = 1162
BARK, BARK_D = (0.58, 0.38, 0.23), (0.30, 0.18, 0.10)
LEAF, LEAF_D = (0.38, 0.74, 0.40), (0.15, 0.40, 0.22)
WILLOW, WILLOW_D = (0.62, 0.80, 0.38), (0.30, 0.46, 0.16)
SOIL, SOIL_D = (0.55, 0.37, 0.24), (0.27, 0.17, 0.10)
WATER, WATER_D = (0.45, 0.76, 0.99), (0.15, 0.40, 0.70)
C_C, C_D = (0.42, 0.45, 0.52), (0.14, 0.15, 0.20)          # carbon: graphite grey
O_C, O_D = (0.98, 0.50, 0.44), (0.62, 0.20, 0.18)          # oxygen: coral
H_C, H_D = (0.92, 0.95, 1.0), (0.52, 0.58, 0.70)           # hydrogen: white
POT, POT_D = (0.86, 0.46, 0.30), (0.50, 0.22, 0.12)
SUGAR = (0.99, 0.86, 0.40)
GREEN_OK = (0.45, 0.88, 0.50)

RNG3 = np.random.default_rng(71)
STARS = [(RNG3.uniform(0, W), RNG3.uniform(250, 1150), RNG3.uniform(1.2, 3.4), RNG3.uniform(0, 6.3), RNG3.uniform(.3, 1)) for _ in range(70)]
CLOUDS = [(RNG3.uniform(0, W), RNG3.uniform(520, 1000), RNG3.uniform(.6, 1.1)) for _ in range(5)]
BLOBS = [(0, -.38, .86), (-.62, .05, .78), (.62, .05, .78), (-.36, -.5, .74), (.38, -.48, .72), (0, .28, .80), (-.85, -.25, .55), (.85, -.22, .55)]


def tree(c, x, gy, g, mood, T, a=1., seed=0, col=LEAF, dark=LEAF_D, sq=1., look=0., face_on=True):
    """Twig: chunky tree. g 0..1 = growth. Base of trunk at (x, gy)."""
    if a <= .01 or g <= .01: return
    s = .25 + .75 * g
    th = 90 + 400 * g; twd = (26 + 74 * g); R = 70 + 150 * g
    sway = .035 * math.sin(T * 1.3 + seed)
    c.save(); c.push_group()
    contact(c, x, gy + 6, twd * 4.2, .45)
    c.translate(x, gy); c.scale(1 / sq ** .5, sq)
    # trunk (tapered, flared roots), horizontal shading
    top = -th
    c.new_path(); c.move_to(-twd * 1.25, 0)
    c.curve_to(-twd * .7, -th * .08, -twd * .55, -th * .3, -twd * .42, top)
    c.line_to(twd * .42, top)
    c.curve_to(twd * .55, -th * .3, twd * .7, -th * .08, twd * 1.25, 0); c.close_path()
    lg = cairo.LinearGradient(-twd, 0, twd, 0); lg.add_color_stop_rgb(0, *light(BARK, .18)); lg.add_color_stop_rgb(.55, *BARK); lg.add_color_stop_rgb(1, *tint(BARK, .62))
    c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*BARK_D); c.set_line_width(5 + 2 * g); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.set_source_rgba(*BARK_D, .45); c.set_line_width(3 + g * 2); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k, (bx, by) in enumerate(((-.15, .35), (.18, .55), (-.05, .75))):
        c.move_to(twd * bx, -th * by); c.curve_to(twd * (bx + .08), -th * (by + .05), twd * bx, -th * (by + .1), twd * (bx + .05), -th * (by + .14)); c.stroke()
    # canopy: unified silhouette (outline pass, then fill pass), sway around trunk top
    c.translate(0, top); c.rotate(sway); cy = -R * .55
    for bx, by, br in BLOBS:
        c.new_sub_path(); c.arc(bx * R, cy + by * R, br * R + 3 + 2 * g, 0, 2 * math.pi)
    c.set_source_rgb(*dark); c.fill()
    for bx, by, br in BLOBS:
        rg = cairo.RadialGradient(bx * R - br * R * .35, cy + by * R - br * R * .45, br * R * .1, bx * R, cy + by * R, br * R)
        rg.add_color_stop_rgb(0, *light(col, .30)); rg.add_color_stop_rgb(.6, *col); rg.add_color_stop_rgb(1, *tint(col, .72))
        c.new_path(); c.arc(bx * R, cy + by * R, br * R - 2, 0, 2 * math.pi); c.set_source(rg); c.fill()
    # darker lower half
    c.save(); c.rectangle(-R * 2, cy + R * .15, R * 4, R * 2); c.clip()
    for bx, by, br in BLOBS:
        c.new_sub_path(); c.arc(bx * R, cy + by * R, br * R - 2, 0, 2 * math.pi)
    c.set_source_rgba(*dark, .25); c.fill(); c.restore()
    c.set_source_rgba(1, 1, 1, .55)
    c.save(); c.translate(-R * .45, cy - R * .62); c.scale(1, .55); c.arc(0, 0, R * .13, 0, 2 * math.pi); c.restore(); c.fill()
    if face_on: face(c, 0, cy + R * .1, s * 1.75, mood, T, seed + 4, look)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def seed_char(c, x, y, s, mood, T, a=1., seed=1):
    if a <= .01 or s <= .01: return
    contact(c, x, y + 52 * s, 110 * s, .4 * a)
    c.save(); c.push_group(); c.translate(x, y); c.scale(s, s)
    c.save(); c.scale(1, 1.2)
    g = cairo.RadialGradient(-14, -14, 4, 0, 0, 44); g.add_color_stop_rgb(0, *light(BARK, .35)); g.add_color_stop_rgb(.6, *BARK); g.add_color_stop_rgb(1, *tint(BARK, .6))
    c.arc(0, 0, 42, 0, 2 * math.pi); c.restore(); c.set_source(g); c.fill_preserve(); c.set_source_rgb(*BARK_D); c.set_line_width(6); c.stroke()
    # cap
    c.new_path(); c.arc(0, -26, 44, math.pi, 2 * math.pi); c.close_path()
    g = cairo.LinearGradient(0, -70, 0, -26); g.add_color_stop_rgb(0, *light(BARK_D, .3)); g.add_color_stop_rgb(1, *BARK_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(BARK_D, .7)); c.set_line_width(5); c.stroke()
    c.set_source_rgb(*BARK_D); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(0, -70); c.line_to(6, -86); c.stroke()
    c.set_source_rgba(1, 1, 1, .6); c.save(); c.translate(-18, -2); c.scale(1, .6); c.arc(0, 0, 7, 0, 2 * math.pi); c.restore(); c.fill()
    face(c, 0, 10, .9, mood, T, seed)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def co2(c, x, y, s, T, seed=0, mood='calm', a=1., spin=True):
    if a <= .01 or s <= .01: return
    ang = (.35 * math.sin(T * 1.4 + seed) if spin else 0) + seed * .3
    bob = 7 * math.sin(T * 2.1 + seed * 2)
    c.save(); c.translate(x, y + bob)
    dx, dy = math.cos(ang) * 62 * s, math.sin(ang) * 62 * s
    c.set_source_rgba(*tint(C_D, .9), a); c.set_line_width(12 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(-dx, -dy); c.line_to(dx, dy); c.stroke()
    sphere(c, -dx, -dy, 27 * s, O_C, O_D, a); sphere(c, dx, dy, 27 * s, O_C, O_D, a)
    sphere(c, 0, 0, 36 * s, C_C, C_D, a)
    face(c, 0, 3 * s, .55 * s, mood, T, seed + 7, a=a)
    c.restore()

def h2o_bubble(c, x, y, s, a=1.):
    """O2 molecule (two coral spheres) inside a soft bubble"""
    if a <= .01: return
    c.save(); c.translate(x, y)
    rg = cairo.RadialGradient(-10 * s, -14 * s, 4, 0, 0, 60 * s); rg.add_color_stop_rgba(0, 1, 1, 1, .18 * a); rg.add_color_stop_rgba(1, 1, 1, 1, .04 * a)
    c.arc(0, 0, 60 * s, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve(); c.set_source_rgba(1, 1, 1, .35 * a); c.set_line_width(3); c.stroke()
    sphere(c, -17 * s, 0, 22 * s, O_C, O_D, a); sphere(c, 17 * s, 0, 22 * s, O_C, O_D, a)
    c.restore()

def droplet(c, x, y, s, mood, T, a=1., seed=3, sq=1.):
    if a <= .01 or s <= .01: return
    c.save(); c.push_group(); c.translate(x, y); c.scale(s / sq ** .5, s * sq)
    c.new_path(); c.move_to(0, -78)
    c.curve_to(18, -48, 52, -18, 52, 14); c.curve_to(52, 46, 28, 62, 0, 62); c.curve_to(-28, 62, -52, 46, -52, 14); c.curve_to(-52, -18, -18, -48, 0, -78); c.close_path()
    g = cairo.RadialGradient(-16, -6, 4, 0, 10, 70); g.add_color_stop_rgb(0, *light(WATER, .45)); g.add_color_stop_rgb(.6, *WATER); g.add_color_stop_rgb(1, *tint(WATER, .62))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*WATER_D); c.set_line_width(6); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.set_source_rgba(1, 1, 1, .75); c.save(); c.translate(-22, -10); c.rotate(-.5); c.scale(.5, 1); c.arc(0, 0, 11, 0, 2 * math.pi); c.restore(); c.fill()
    face(c, 2, 18, .85, mood, T, seed)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def soil_clod(c, x, y, s, mood, T, a=1., seed=5, sq=1.):
    if a <= .01 or s <= .01: return
    contact(c, x, y + 4, 170 * s, .4 * a)
    c.save(); c.push_group(); c.translate(x, y); c.scale(s / sq ** .5, s * sq)
    c.new_path(); c.move_to(-82, 0)
    c.curve_to(-86, -40, -50, -78, -10, -76); c.curve_to(30, -84, 80, -54, 84, -16); c.curve_to(86, -4, 84, 0, 80, 0); c.close_path()
    g = cairo.LinearGradient(0, -84, 0, 0); g.add_color_stop_rgb(0, *light(SOIL, .2)); g.add_color_stop_rgb(.6, *SOIL); g.add_color_stop_rgb(1, *tint(SOIL, .6))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*SOIL_D); c.set_line_width(6); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    for px, py, pr in ((-50, -18, 7), (46, -24, 6), (60, -50, 4), (-28, -56, 5)):
        c.set_source_rgba(*SOIL_D, .7); c.arc(px, py, pr, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 1, 1, .4); c.save(); c.translate(-34, -60); c.scale(1, .5); c.arc(0, 0, 10, 0, 2 * math.pi); c.restore(); c.fill()
    # sprout on top
    c.set_source_rgb(*LEAF_D); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(14, -78); c.curve_to(14, -96, 20, -104, 24, -110); c.stroke()
    c.save(); c.translate(30, -110); c.rotate(-.5); c.scale(1, .5); c.arc(0, 0, 14, 0, 2 * math.pi); c.restore(); c.set_source_rgb(*LEAF); c.fill()
    face(c, 0, -34, .85, mood, T, seed)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def air_icon(c, x, y, s, T, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(9)
    for i, (yy, L) in enumerate(((-28, 90), (0, 120), (28, 80))):
        ph = math.sin(T * 3 + i) * 6
        c.set_source_rgba(*light(SKYBLUE, .3), a); c.new_path(); c.move_to(-60 + ph, yy)
        c.curve_to(-20 + ph, yy - 14, 10 + ph, yy + 14, -60 + L + ph, yy); c.stroke()
    c.restore()
    co2(c, x + 30 * s, y - 4 * s, .5 * s, T, 2, 'happy', a)

def opt_card(c, i, x, y, w, k, state, T, sc=1., t_state=0.):
    if k <= 0: return
    h = 138; xo = -60 * (1 - eout(k))
    if state == 'wrong': xo += shake(T, t_state, .45, 12)
    c.save(); c.translate(x + w / 2 + xo, y + h / 2); s_ = (.8 + .2 * back(k)) * sc
    if state == 'right': s_ *= 1 + .04 * math.sin(T * 5)
    c.scale(s_, s_); c.translate(-w / 2, -h / 2)
    edge = {'none': light(CARD, .22), 'wrong': RED, 'right': GOLD}[state]
    col = {'none': CARD, 'wrong': mix(CARD, RED, .25), 'right': mix(CARD, GOLD, .18)}[state]
    if state == 'right':
        gl = cairo.RadialGradient(w / 2, h / 2, 20, w / 2, h / 2, w * .7); gl.add_color_stop_rgba(0, *GOLD, .35); gl.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(gl); c.rectangle(-200, -200, w + 400, h + 400); c.fill()
    card(c, 0, 0, w, h, clamp(k * 2), col, edge, r=36)
    letter = 'ABC'[i]
    g = cairo.RadialGradient(64, 56, 6, 74, 69, 52); g.add_color_stop_rgb(0, *light(GOLD, .3)); g.add_color_stop_rgb(1, *tint(GOLD, .8))
    c.arc(74, 69, 46, 0, 2 * math.pi); c.set_source(g); c.fill()
    text(c, letter, 74, 69 + 22, 60, INK, 1)
    name = ('the soil', 'the water', 'the air')[i]
    text(c, name, 150, 69 + 22, 64, CREAM, 1, 'black', align='left')
    ix = w - 105
    if i == 0: soil_clod(c, ix, 108, .62, 'worried' if state == 'wrong' else 'calm', T, 1, 5)
    elif i == 1: droplet(c, ix, 74, .62, 'worried' if state == 'wrong' else 'calm', T, 1, 3)
    else: air_icon(c, ix - 10, 70, .85, T)
    if state == 'wrong':
        c.set_source_rgba(*RED, .95); c.set_line_width(12); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(30, 30); c.line_to(118, 108); c.move_to(118, 30); c.line_to(30, 108); c.stroke()
    c.restore()

def quiz_cards(c, u, T, ks, states=('none', 'none', 'none'), x=140, w=800, y0=330, gap=160, sc=1., ts=(0, 0, 0)):
    for i in range(3): opt_card(c, i, x, y0 + i * gap, w, ks[i], states[i], T, sc, ts[i])

def pot(c, x, gy, a=1.):
    """terracotta pot sitting on the ground; returns soil-top y"""
    c.save()
    contact(c, x, gy + 4, 330, .5 * a)
    top, h = gy - 210, 210
    c.new_path(); c.move_to(x - 150, top + 40); c.line_to(x + 150, top + 40); c.line_to(x + 115, gy); c.line_to(x - 115, gy); c.close_path()
    g = cairo.LinearGradient(x - 150, 0, x + 150, 0); g.add_color_stop_rgba(0, *light(POT, .15), a); g.add_color_stop_rgba(.6, *POT, a); g.add_color_stop_rgba(1, *tint(POT, .6), a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*POT_D, a); c.set_line_width(6); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    rrect(c, x - 172, top, 344, 52, 16)
    g = cairo.LinearGradient(0, top, 0, top + 52); g.add_color_stop_rgba(0, *light(POT, .25), a); g.add_color_stop_rgba(1, *tint(POT, .8), a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*POT_D, a); c.stroke()
    c.save(); c.translate(x, top + 6); c.scale(1, .16); c.arc(0, 0, 150, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*SOIL_D, a); c.fill()
    c.restore()
    return top + 6

def hexa(c, x, y, r, col, a=1., rot=0.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(rot); c.new_path()
    for k in range(6):
        an = math.pi / 6 + k * math.pi / 3; c.line_to(r * math.cos(an), r * math.sin(an))
    c.close_path()
    g = cairo.RadialGradient(-r * .3, -r * .3, r * .1, 0, 0, r * 1.1); g.add_color_stop_rgba(0, *light(col, .4), a); g.add_color_stop_rgba(1, *tint(col, .78), a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(col, .55), a); c.set_line_width(max(3, r * .1)); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.restore()

def log_slice(c, x, y, r, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y)
    soft_shadow(c, -r, -r, 2 * r, 2 * r, r, a=.5 * a)
    g = cairo.RadialGradient(-r * .3, -r * .3, r * .1, 0, 0, r); g.add_color_stop_rgba(0, 0.93, 0.78, 0.55, a); g.add_color_stop_rgba(1, 0.78, 0.58, 0.36, a)
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(g); c.fill()
    c.set_source_rgba(*BARK, .55 * a); c.set_line_width(4)
    for k in range(1, 6): c.arc(0, 0, r * k / 6.3, 0, 2 * math.pi); c.stroke()
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source_rgba(*BARK_D, a); c.set_line_width(r * .12); c.stroke()
    c.restore()

def flame(c, x, y, s, T, a=1.):
    if a <= .01: return
    for k, (col, sc_) in enumerate((((0.96, 0.36, 0.20), 1.0), ((0.99, 0.62, 0.22), .72), ((1.0, 0.90, 0.55), .42))):
        c.save(); c.translate(x, y); c.scale(s * sc_, s * sc_ * (1 + .08 * math.sin(T * 9 + k)))
        w_ = math.sin(T * 7 + k * 1.3) * 10
        c.new_path(); c.move_to(0, 0); c.curve_to(-70, -10, -60, -90, w_, -190); c.curve_to(60 + w_ * .3, -90, 70, -10, 0, 0); c.close_path()
        c.set_source_rgba(*col, .95 * a); c.fill(); c.restore()
    rg = cairo.RadialGradient(x, y - 60 * s, 10, x, y - 60 * s, 260 * s); rg.add_color_stop_rgba(0, 1, .7, .3, .35 * a); rg.add_color_stop_rgba(1, 1, .5, .2, 0)
    c.set_source(rg); c.arc(x, y - 60 * s, 260 * s, 0, 2 * math.pi); c.fill()

def arrow(c, x0, y0, x1, y1, col, a=1., w=8, bend=60):
    if a <= .01: return
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) + 1e-6
    cx, cy = mx - dy / L * bend, my + dx / L * bend
    c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0, y0); c.curve_to(cx, cy, cx, cy, x1, y1); c.stroke()
    an = math.atan2(y1 - cy, x1 - cx)
    c.save(); c.translate(x1, y1); c.rotate(an); c.move_to(4, 0); c.line_to(-26, -16); c.line_to(-20, 0); c.line_to(-26, 16); c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.fill_preserve(); c.set_line_width(5); c.stroke(); c.restore()

def qmarks(c, T, a=1.):
    for i, (x, y) in enumerate(((250, 640), (830, 600), (180, 900), (900, 860))):
        k = .5 + .5 * math.sin(T * 2.5 + i * 1.7)
        text(c, '?', x, y - 14 * math.sin(T * 2 + i), 90 + 20 * k, GOLD, a * (.55 + .45 * k), outline=10)

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, "Where does a tree's", W / 2, 300, 76, CREAM, 1, outline=12, sc=sc)
    tw_ = wt(b, 'wood')
    text(c, 'WOOD', W / 2, 435, 150, GOLD, 1, outline=14, sc=sc * (1 + .06 * math.sin(math.pi * seg(u, tw_ - .1, tw_ + .3)) + .02 * math.sin(T * 5)))
    text(c, 'come from?', W / 2, 520, 64, CREAM, 1, outline=10, sc=sc)
    g = .38 + .17 * eout(seg(u, 0, 1.6))
    tree(c, 540, GROUND, g, 'worried', T, sq=1 + .03 * math.sin(T * 4))
    qmarks(c, T, seg(u, .3, .9))

def sc_setup(c, u, D, b, T):
    tt, ts, tn, tw_ = wt(b, 'twig'), wt(b, 'seed'), wt(b, 'now'), wt(b, 'wood')
    ks = back(seg(u, 0, .45), 1.6)
    grow = ease(seg(u, tn - .2, tn + 1.1))
    seed_char(c, 540, GROUND - 60 - 10 * abs(math.sin(T * 3)), 1.3 * max(ks, .01) * (1 - grow), 'calm' if u < ts else 'happy', T, clamp(1 - grow * 2))
    if grow > 0:
        sq = 1 + .12 * math.sin(math.pi * seg(u, tn + .9, tn + 1.4))
        tree(c, 540, GROUND, .05 + .73 * grow, 'happy', T, sq=sq)
        for i in range(10):
            an = i * 2 * math.pi / 10 + T; rr = 260 + 140 * seg(u, tn + .8, tn + 1.6)
            spark(c, 540 + math.cos(an) * rr, 640 + math.sin(an) * rr * .7, 6, GOLD, .8 * seg(u, tn + .8, tn + 1.1) * (1 - seg(u, tn + 1.4, tn + 2)))
    label(c, 'TWIG', 540, 330, GOLD, seg(u, tt - .15, tt + .2) * (1 - seg(u, tn - .1, tn + .1)), 50)
    label(c, 'a tiny seed', 540, 410, CREAM, seg(u, ts - .2, ts + .2) * (1 - seg(u, tn - .1, tn + .1)), 38)
    label(c, 'YEARS LATER...', 540, 300, CREAM, seg(u, tn - .1, tn + .2), 38)
    label(c, 'TONS of wood', 540, 380, GOLD, seg(u, tw_ - .3, tw_ + .1), 50)

def sc_options(c, u, D, b, T):
    pill(c, 'PAUSE & PICK', W / 2, 272, 38, GOLD, INK, seg(u, 0, .25), .8 + .2 * back(seg(u, 0, .4)))
    tA, tB, tC = wt(b, 'a'), wt(b, 'b'), wt(b, 'c')
    quiz_cards(c, u, T, [seg(u, tA - .25, tA + .2), seg(u, tB - .25, tB + .2), seg(u, tC - .25, tC + .2)])
    tree(c, 540, GROUND, .17, 'worried', T, look=math.sin(T * 1.5))

def sc_count(c, u, D, b, T):
    quiz_cards(c, u, T, [1, 1, 1], x=90, w=650)
    tree(c, 540, GROUND, .17, 'worried', T, look=math.sin(T * 2))
    t0 = .9; s = u - t0
    cx, cy, R = 885, 290, 105
    k = max(back(seg(u, 0, .4)), .01)
    c.save(); c.translate(cx, cy); c.scale(k, k)
    soft_shadow(c, -R, -R, 2 * R, 2 * R, R, a=.6)
    g = cairo.RadialGradient(-30, -40, 10, 0, 0, R); g.add_color_stop_rgb(0, *light(CARD, .2)); g.add_color_stop_rgb(1, *tint(CARD, .8))
    c.arc(0, 0, R, 0, 2 * math.pi); c.set_source(g); c.fill()
    c.set_line_width(16); c.set_source_rgba(1, 1, 1, .12); c.arc(0, 0, R - 18, 0, 2 * math.pi); c.stroke()
    frac = 1 - clamp(s / 3.0)
    c.set_source_rgba(*GOLD, 1); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if frac > .002: c.arc(0, 0, R - 18, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac); c.stroke()
    n = 3 - int(clamp(s / 3.0 - 1e-6) * 3) if s >= 0 else 3
    ph = (s % 1) if s >= 0 else 1
    if s < 3.0: text(c, str(n), 0, 38, 104, CREAM, 1, sc=1 + .25 * (1 - eout(seg(ph, 0, .25))))
    else: text(c, 'GO', 0, 28, 72, GOLD, 1, sc=.8 + .2 * back(seg(s, 3, 3.3)))
    c.restore()
    text(c, 'think...', 300, 300, 44, (0.78, 0.83, 0.92), seg(u, t0, t0 + .3) * (1 - seg(s, 2.9, 3.1)), 'semi')

def sc_test(c, u, D, b, T):
    tsci, tw_, tf, tg, tsl, toz = wt(b, 'scientist'), wt(b, 'willow'), wt(b, 'five'), wt(b, 'gained'), wt(b, 'soil'), wt(b, 'ounces')
    k = back(seg(u, 0, .45), 1.4)
    st = pot(c, 330, GROUND, clamp(k * 1.5))
    yrs = seg(u, tf - .2, tg + .4)
    g = .15 + .40 * ease(yrs)
    tree(c, 330, st + 4, g * max(k, .01), 'happy' if u > tg else 'calm', T, col=WILLOW, dark=WILLOW_D, sq=1 + .06 * math.sin(math.pi * seg(u, tg, tg + .4)))
    label(c, 'about 400 years ago', 540, 290, CREAM, seg(u, .1, .5) * (1 - seg(u, tw_ + .2, tw_ + .5)), 38)
    label(c, 'van Helmont (1640s)', 540, 290, (0.80, 0.85, 1.0), seg(u, tsci - .1, tsci + .2) * (1 - seg(u, tf - .3, tf)) * (u > tw_ + .2), 36)
    # year ticker
    ky = seg(u, tf - .3, tf)
    if ky > 0:
        yr = 1 + min(4, int(yrs * 5))
        pill(c, f'YEAR {yr} of 5', 540, 290, 42, GOLD, INK, ky * (1 - seg(u, tg + .6, tg + .9)), 1 + .08 * (1 - eout(seg((yrs * 5) % 1, 0, .3))) if yrs < 1 else 1)
    # result cards
    kg = seg(u, tg - .2, tg + .25)
    if kg > 0:
        c.save(); c.translate(760, 480); s_ = .7 + .3 * back(kg); c.scale(s_, s_)
        card(c, -150, -70, 300, 150, kg, mix(CARD, GREEN_OK, .15), GREEN_OK)
        text(c, 'TREE', 0, -16, 36, (0.80, 0.85, 0.93), kg, 'xbold', spacing=3)
        text(c, '+160 lb', 0, 56, 64, GREEN_OK, kg)
        c.restore()
    ko = seg(u, tsl - .2, tsl + .25)
    if ko > 0:
        c.save(); c.translate(760, 690); s_ = .7 + .3 * back(ko); c.scale(s_, s_)
        card(c, -150, -70, 300, 150, ko, mix(CARD, SOIL, .25), light(SOIL, .3))
        text(c, 'SOIL', 0, -16, 36, (0.80, 0.85, 0.93), ko, 'xbold', spacing=3)
        text(c, '−2 oz', 0, 56, 64, CREAM, ko, sc=1 + .1 * math.sin(math.pi * seg(u, toz - .1, toz + .3)))
        c.restore()
        for i in range(4):
            ph = (T * .8 + i / 4) % 1
            c.set_source_rgba(*SOIL, .8 * ko * math.sin(math.pi * ph)); c.arc(260 + i * 50, st + 10 + ph * 40, 6, 0, 2 * math.pi); c.fill()

def sc_twist(c, u, D, b, T):
    tw_, tbut, tc = wt(b, 'water'), wt(b, 'but'), wt(b, 'c')
    stB = 'wrong' if u > tbut else 'none'
    stC = 'right' if u > tc else 'none'
    kb = seg(u, tw_ - .2, tw_ + .1)
    quiz_cards(c, u, T, [1, 1, 1], states=('wrong', stB, stC), ts=(-9, b['t0'] + tbut, 0), sc=1.)
    if kb > 0 and u < tbut:
        label(c, 'his guess', 760, 482, (0.80, 0.85, 1.0), kb, 32)
    label(c, 'mostly not water', 540, 272, RED, seg(u, tbut, tbut + .25) * (1 - seg(u, tc - .2, tc)), 38, CREAM)
    if u > tc:
        kk = seg(u, tc, tc + .4)
        pill(c, 'THE AIR', W / 2, 272, 52, GOLD, INK, kk, .6 + .4 * back(kk))
        for i in range(14):
            an = i * 2 * math.pi / 14 + T * .6; rr = 330 + 90 * eout(seg(u, tc, tc + .8))
            spark(c, 540 + math.cos(an) * rr * 1.25, 730 + math.sin(an) * rr * .55, 6, GOLD, kk * (.5 + .5 * math.sin(T * 6 + i)))
    tree(c, 540, GROUND, .17, 'shock' if u > tc else 'worried', T)

def sc_how(c, u, D, b, T):
    tl, tcd, tsun, tsg, twd = wt(b, 'leaves'), wt(b, 'dioxide'), wt(b, 'sunlight'), wt(b, 'sugar'), wt(b, 'wood')
    k = back(seg(u, 0, .5), 1.3)
    # big leaf
    c.save(); c.translate(560, 640); c.rotate(-.35 + .03 * math.sin(T * 1.4)); s_ = max(k, .01); c.scale(s_, s_)
    soft_shadow(c, -330, -150, 660, 300, 150, a=.35)
    c.new_path(); c.move_to(-340, 0); c.curve_to(-200, -230, 180, -230, 340, 0); c.curve_to(180, 230, -200, 230, -340, 0); c.close_path()
    g = cairo.LinearGradient(0, -200, 0, 200); g.add_color_stop_rgb(0, *light(LEAF, .2)); g.add_color_stop_rgb(.5, *LEAF); g.add_color_stop_rgb(1, *tint(LEAF, .62))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*LEAF_D); c.set_line_width(7); c.stroke()
    c.set_source_rgba(*LEAF_D, .8); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(-400, 0); c.line_to(300, 0); c.stroke()
    c.set_line_width(4)
    for i in range(-2, 3):
        c.move_to(i * 100, 0); c.curve_to(i * 100 + 40, -40, i * 100 + 70, -90, i * 100 + 90, -130 + abs(i) * 20); c.stroke()
        c.move_to(i * 100, 0); c.curve_to(i * 100 + 40, 40, i * 100 + 70, 90, i * 100 + 90, 130 - abs(i) * 20); c.stroke()
    c.set_source_rgba(1, 1, 1, .35); c.save(); c.translate(-120, -90); c.scale(1, .3); c.arc(0, 0, 60, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()
    # CO2 drifting in
    kc = seg(u, tl - .2, tcd + .2)
    for i, (sx, sy) in enumerate(((60, 300), (160, 1030), (980, 330), (60, 820))):
        ph = ease(seg(u, tl + i * .25, tcd + 1.6 + i * .25))
        x = lerp(sx, 560 + (i - 1.5) * 60, ph); y = lerp(sy, 640 + (i % 2 - .5) * 60, ph)
        co2(c, x, y, .9 * (1 - .6 * ph), T, i, 'happy', kc * (1 - seg(ph, .85, 1)))
    label(c, 'CO₂ in', 220, 450, O_C, seg(u, tcd - .2, tcd + .2), 40)
    # sunlight
    ks = seg(u, tsun - .3, tsun + .1)
    sun(c, 900, 300, 62, T, GOLD, ks)
    if ks > 0:
        for i in range(3):
            ph = (T * 1.2 + i / 3) % 1
            c.set_source_rgba(1, .9, .5, .7 * ks * math.sin(math.pi * ph)); c.set_line_width(10); c.set_line_cap(cairo.LINE_CAP_ROUND)
            x0, y0 = 860 - i * 30, 360 + i * 20; c.move_to(lerp(x0, 640, ph * .6), lerp(y0, 600, ph * .6)); c.line_to(lerp(x0, 640, ph * .6 + .2), lerp(y0, 600, ph * .6 + .2)); c.stroke()
    label(c, 'sunlight = energy', 760, 430, GOLD, seg(u, tsun, tsun + .3) * (1 - seg(u, twd - .2, twd)), 34)
    # sugar then wood
    kg = seg(u, tsg - .2, tsg + .2); kw = seg(u, twd - .3, twd + .2)
    if kg > 0:
        for j in range(3):
            hx = 330 + j * 120 + 380 * eout(kw) * (j - 1) * .0; hy = 990 - 300 * (1 - eout(kg))
            hexa(c, hx + (j - 1) * 0, hy - 30 * math.sin(T * 3 + j) * (1 - kw), 52 * (.6 + .4 * back(kg)), SUGAR, kg * (1 - kw * .7), T * .3 * (1 - kw))
        label(c, 'SUGAR', 450, 1110, SUGAR, kg * (1 - kw), 40)
    if kw > 0:
        log_slice(c, 780, 990, 120 * (.6 + .4 * back(kw)), kw)
        arrow(c, 590, 990, 650, 990, CREAM, kw, 8, 0)
        label(c, 'WOOD', 780, 1150 - 20, (0.93, 0.78, 0.55), kw, 44)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 560); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GREEN_OK, .25 * clamp(k)); g.add_color_stop_rgba(1, *GREEN_OK, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -250, 960, 520, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'PHOTO', 0, -90, 120, GOLD, clamp(k * 2), spacing=6)
    text(c, 'SYNTHESIS', 0, 30, 120, GREEN_OK, clamp(k * 2), spacing=3)
    text(c, 'light + CO₂ + water → sugar + O₂', 0, 120, 42, (0.85, 0.89, 0.95), seg(u, .4, .8), 'semi')
    text(c, "wood's carbon comes from the AIR", 0, 195, 44, CREAM, seg(u, .8, 1.2), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 520 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 560 + math.sin(ang) * rr * .62, 5, (GOLD, GREEN_OK, SKYBLUE)[i % 3], a)
    m = back(seg(u, .3, .8))
    tree(c, 540, GROUND, .12 * max(m, .01), 'happy', T, a=clamp(m), sq=1 + .05 * abs(math.sin(T * 3.5)))

def sc_water(c, u, D, b, T):
    tw_, th, tox, trel = wt(b, 'water'), wt(b, 'hydrogen'), wt(b, 'oxygen'), wt(b, 'release')
    tx = 380
    tree(c, tx, GROUND, .9, 'happy', T, face_on=True)
    # droplet climbs from roots to canopy
    p = ease(seg(u, tw_ - .3, th + .2))
    dy = lerp(GROUND - 40, 640, p)
    k = back(seg(u, 0, .4))
    droplet(c, tx, dy, .8 * max(k, .01) * (1 - .5 * seg(u, th, th + .4)), 'happy', T, clamp(k) * (1 - seg(u, th + .2, th + .5)), sq=1 + .08 * math.sin(T * 8))
    label(c, 'WATER', tx + 200, 1060, WATER, seg(u, tw_ - .2, tw_ + .2) * (1 - seg(u, th, th + .3)), 42)
    kh = seg(u, th - .1, th + .3)
    if kh > 0:
        for i in range(4):
            an = i * math.pi / 2 + T * 1.5
            sphere(c, tx + math.cos(an) * 70, 600 + math.sin(an) * 40, 16, H_C, H_D, kh)
        label(c, 'H → sugar', tx, 470, H_C, kh, 40)
    ko = seg(u, tox - .2, tox + .2)
    if ko > 0:
        for i in range(4):
            ph = (T * .35 + i / 4) % 1
            h2o_bubble(c, lerp(560, 900, ph) + 30 * math.sin(T * 2 + i), lerp(620, 300, ph) + i * 30, .9, ko * math.sin(math.pi * ph) ** .5)
        label(c, 'O₂ released', 790, 760, O_C, seg(u, trel - .3, trel + .1), 44)
        label(c, 'from the water', 790, 840, CREAM, seg(u, trel, trel + .3), 34)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 350, 900, 790, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 350, 38, GOLD, INK, clamp(k * 1.5))
    rows = [('Carbon', 'from CO₂ in the air', wt(b, 'carbon'), 0),
            ('O₂ released', 'comes from water', wt(b, 'dioxide') + .4, 1),
            ('Soil', 'only a little (minerals)', wt(b, 'soil'), 2)]
    for i, (n, s, t_, kind) in enumerate(rows):
        a = seg(u, t_ - .35, t_ + .05); y = 560 + i * 225; x0 = -40 * (1 - eout(a))
        if a <= 0: continue
        rrect(c, 140 + x0, y - 80, 160, 160, 30); c.set_source_rgba(*light(CARD, .08), a); c.fill()
        if kind == 0: co2(c, 220 + x0, y, .8, T, 1, 'happy', a)
        elif kind == 1: h2o_bubble(c, 220 + x0, y, 1.0, a)
        else: soil_clod(c, 220 + x0, y + 50, .7, 'calm', T, a)
        text(c, n, 340 + x0, y - 6, 52, GOLD, a, 'black', align='left')
        text(c, s, 340 + x0, y + 50, 38, CREAM, a, 'semi', align='left')
    c.restore()

def sc_callback(c, u, D, b, T):
    tb, tc, ta = wt(b, 'burn'), wt(b, 'carbon'), wt(b, 'air')
    k = back(seg(u, 0, .45), 1.4)
    tree(c, 235, GROUND, .45, 'shock' if u > tb else 'calm', T, a=.9)
    # logs + fire
    lx, ly = 640, GROUND - 40
    for j, (dx, rot) in enumerate(((-90, .25), (90, -.25))):
        c.save(); c.translate(lx + dx * .6, ly); c.rotate(rot)
        rrect(c, -150, -34, 300, 68, 34)
        g = cairo.LinearGradient(0, -34, 0, 34); g.add_color_stop_rgb(0, *light(BARK, .2)); g.add_color_stop_rgb(1, *tint(BARK, .6))
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(*BARK_D); c.set_line_width(6); c.stroke()
        c.restore()
    contact(c, lx, GROUND, 380, .5)
    kf = seg(u, tb - .3, tb + .3)
    flame(c, lx, ly - 10, 1.3 * (.5 + .5 * back(kf)), T, kf)
    # CO2 floats up and away
    kc = seg(u, tc - .4, tc)
    for i in range(5):
        ph = (T * .22 + i / 5) % 1
        x = lx + 160 * math.sin(i * 2.1 + ph * 3) * ph; y = lerp(ly - 200, 260, ph)
        co2(c, x, y, .75 * (.6 + .4 * ph), T, i, 'happy', kc * min(1, ph * 4) * (1 - seg(ph, .85, 1)))
    label(c, 'carbon goes back to the air', 540, 300, SKYBLUE, seg(u, ta - .3, ta + .1), 40)
    label(c, 'as CO₂', 540, 375, O_C, seg(u, ta, ta + .3), 36)

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    # bookmark icon
    c.save(); c.translate(W / 2, 370 - 10 * math.sin(T * 3)); c.scale(k, k)
    soft_shadow(c, -70, -95, 140, 190, 20, a=.5)
    c.new_path(); c.move_to(-70, -95); c.line_to(70, -95); c.line_to(70, 95); c.line_to(0, 45); c.line_to(-70, 95); c.close_path()
    g = cairo.LinearGradient(0, -95, 0, 95); g.add_color_stop_rgb(0, *light(GOLD, .25)); g.add_color_stop_rgb(1, *tint(GOLD, .78))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*GOLD_D); c.set_line_width(7); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.set_source_rgba(1, 1, 1, .5); c.save(); c.translate(-36, -70); c.scale(1, .4); c.arc(0, 0, 18, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()
    text(c, 'Save this', W / 2, 600, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, 'for your next', W / 2, 680, 50, CREAM, seg(u, .25, .6) * .9, 'semi')
    text(c, 'bio exam', W / 2, 765, 76, GREEN_OK, seg(u, .35, .7), 'black')
    # Practice Hub line (unspoken, smaller, lighter)
    kh = seg(u, .7, 1.1)
    text(c, '10 free biology questions', W / 2, 880, 48, (0.78, 0.83, 0.90), kh, 'semi')
    text(c, '→ link in bio', W / 2, 945, 48, (0.78, 0.83, 0.90), kh, 'semi')
    m = back(seg(u, .3, .8))
    seed_char(c, 270, GROUND - 70 - 22 * abs(math.sin(T * 3.5)), 1.1 * max(m, .01), 'happy', T, clamp(m))
    co2(c, 810, 1100 - 18 * abs(math.sin(T * 3.5 + 1.2)), .9 * max(m, .01), T, 2, 'happy', clamp(m))

SCENES = {'hook': sc_hook, 'setup': sc_setup, 'options': sc_options, 'count': sc_count, 'test': sc_test, 'twist': sc_twist,
          'how': sc_how, 'title': sc_title, 'water': sc_water, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .15, 'setup': .2, 'count': 3.3, 'test': .1, 'twist': .4, 'how': .2, 'title': .4, 'water': .2, 'rule': .3, 'callback': .2, 'cta': 1.0}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
GLOW = {'hook': GOLD, 'setup': GREEN_OK, 'options': GOLD, 'count': GOLD, 'test': ORANGE, 'twist': GOLD, 'how': GREEN_OK, 'title': GREEN_OK,
        'water': WATER, 'rule': GOLD, 'callback': ORANGE, 'cta': GREEN_OK}
REHOOK = {'setup': 0.0, 'options': 0.0, 'count': 0.0, 'test': 0.0, 'twist': 0.0, 'how': 0.0, 'title': 0.0, 'water': 0.0, 'rule': 0.0, 'callback': 0.0}

def SKYF(b, u):
    i = b['id']
    if i in ('hook', 'setup'): return dict(day=.25 + .45 * ease(seg(u, 0, 2.5)) if i == 'hook' else .7)
    if i == 'test': return dict(day=.35)
    if i == 'twist': return dict(day=.35 + .4 * ease(seg(u, wt(b, 'c'), wt(b, 'c') + 1)))
    if i == 'how': return dict(day=.85)
    if i == 'water': return dict(day=.9)
    if i == 'callback': return dict(dusk=.75)
    if i == 'cta': return dict(day=.5)
    return {}

def background(c, T, glow=TEAL, day=0., dusk=0., hills=True):
    top = mix(mix(BG0, DAY_T, day), DUSK_T, dusk); mid = mix(mix(BG1, lerp_c(DAY_T, DAY_B, .6), day), DUSK_M, dusk)
    bot = mix(mix(BG1, DAY_B, day), DUSK_B, dusk)
    g = cairo.LinearGradient(0, 0, 0, HILL); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(.55, *mid); g.add_color_stop_rgb(1, *bot)
    c.set_source(g); c.paint()
    gl = cairo.RadialGradient(540, 760, 40, 540, 760, 820); gl.add_color_stop_rgba(0, *glow, .15); gl.add_color_stop_rgba(1, *glow, 0)
    c.set_source(gl); c.paint()
    # far layer: twinkling stars (fade as the sky brightens)
    sa = (1 - day) * (1 - dusk)
    if sa > .02:
        for x, y, r, ph, d in STARS:
            xx = (x - T * 4 * d) % W; tw_ = .55 + .45 * math.sin(T * 2.2 + ph)
            c.set_source_rgba(1, 1, .95, .55 * sa * tw_ * d); c.arc(xx, y, r * d, 0, 2 * math.pi); c.fill()
    # mid layer: soft drifting clouds (dim, parallax)
    for x, y, s in CLOUDS:
        xx = (x + T * 12 * s) % (W + 500) - 250
        ca = .05 + .10 * day + .08 * dusk
        cc = mix(mix((0.6, 0.7, 0.9), (1, 1, 1), day), (1.0, 0.75, 0.6), dusk)
        for dx, dy, rr in ((-70, 10, 55), (0, -15, 75), (80, 8, 58), (20, 25, 60)):
            rg = cairo.RadialGradient(xx + dx * s, y + dy * s, 0, xx + dx * s, y + dy * s, rr * s * 1.4)
            rg.add_color_stop_rgba(0, *cc, ca); rg.add_color_stop_rgba(1, *cc, 0)
            c.set_source(rg); c.arc(xx + dx * s, y + dy * s, rr * s * 1.4, 0, 2 * math.pi); c.fill()
    if not hills:
        c.rectangle(0, HILL, W, H - HILL); c.set_source_rgb(*BG0); c.fill(); return
    # near layers: two rolling hills
    for k, (base, amp, col, sp) in enumerate(((HILL - 70, 50, mix((0.10, 0.20, 0.26), (0.20, 0.40, 0.42), day * .6), 6),
                                               (HILL, 30, mix((0.07, 0.13, 0.17), (0.14, 0.30, 0.30), day * .6), 14))):
        col = mix(col, (0.30, 0.16, 0.20), dusk * .6)
        c.move_to(0, H)
        for i in range(0, 41):
            xx = i * W / 40; c.line_to(xx, base - amp * math.sin(xx * .006 + k * 2 + T * sp * .002) - amp * .4 * math.sin(xx * .017 + k))
        c.line_to(W, H); c.close_path()
        hg = cairo.LinearGradient(0, base - amp, 0, H); hg.add_color_stop_rgb(0, *light(col, .12)); hg.add_color_stop_rgb(.25, *col); hg.add_color_stop_rgb(1, *tint(col, .35))
        c.set_source(hg); c.fill()
    c.rectangle(0, HILL + 60, W, H); g = cairo.LinearGradient(0, HILL + 60, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.01, 0.02, 0.04, .9); c.set_source(g); c.fill()

def lerp_c(a, b, t): return mix(a, b, t)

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

def scatter(c, x, y, T, a=1., n=8, reach=240, seed=0., col=BLUE, r=8, speed=.9):
    """blue light bouncing off a molecule in every direction"""
    if a <= .01: return
    for j in range(n):
        ph = (T * speed + j / n + seed * .37) % 1; ang = j * 2 * math.pi / n + seed * 1.7 + .3 * math.sin(seed + j)
        d = 40 + ph * reach; vx, vy = math.cos(ang) * 40, math.sin(ang) * 40
        spark(c, x + math.cos(ang) * d, y + math.sin(ang) * d, r, col, a * math.sin(math.pi * ph), vx, vy)

def sphere(c, x, y, r, col, dark, a=1.):
    rg = cairo.RadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r * 1.1)
    rg.add_color_stop_rgba(0, *light(col, .45), a); rg.add_color_stop_rgba(.55, *col, a); rg.add_color_stop_rgba(1, *dark, a)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve()
    c.set_source_rgba(*tint(dark, .8), a); c.set_line_width(max(2, r * .13)); c.stroke()
    c.set_source_rgba(1, 1, 1, .7 * a); c.save(); c.translate(x - r * .38, y - r * .45); c.scale(1, .65); c.arc(0, 0, r * .2, 0, 2 * math.pi); c.restore(); c.fill()

def molecule(c, x, y, s, kind, T, seed=0, mood='calm', a=1., shadow=None):
    if a <= .01 or s <= .01: return
    col, dark = (N_C, N_D) if kind == 0 else (O_C, O_D)
    ang = .35 * math.sin(T * 1.3 + seed) + seed
    bob = 8 * math.sin(T * 2 + seed * 2)
    if shadow: contact(c, x, shadow, 120 * s, .35 * a)
    c.save(); c.translate(x, y + bob)
    dx, dy = math.cos(ang) * 30 * s, math.sin(ang) * 30 * s
    c.set_source_rgba(*tint(dark, .9), a); c.set_line_width(14 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(-dx, -dy); c.line_to(dx, dy); c.stroke()
    sphere(c, -dx, -dy, 34 * s, col, dark, a); sphere(c, dx, dy, 34 * s, col, dark, a)
    fx, fy = (dx, dy) if dy > -dy else (-dx, -dy)
    face(c, fx, fy + 2 * s, .52 * s, mood, T, seed + 3, a=a)
    c.restore()

def sun(c, x, y, r, T, col=GOLD, a=1.):
    if a <= .01: return
    rg = cairo.RadialGradient(x, y, r * .5, x, y, r * 3.2); rg.add_color_stop_rgba(0, *col, .45 * a); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.arc(x, y, r * 3.2, 0, 2 * math.pi); c.fill()
    c.save(); c.translate(x, y); c.rotate(T * .25)
    for i in range(12):
        c.save(); c.rotate(i * math.pi / 6); L = r * (1.45 + .08 * math.sin(T * 3 + i))
        c.move_to(r * 1.12, -r * .12); c.line_to(L, 0); c.line_to(r * 1.12, r * .12); c.close_path()
        c.set_source_rgba(*light(col, .2), .8 * a); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(r * .1); c.stroke_preserve(); c.fill(); c.restore()
    c.restore()
    g = cairo.RadialGradient(x - r * .3, y - r * .3, r * .1, x, y, r)
    g.add_color_stop_rgba(0, 1, 1, .92, a); g.add_color_stop_rgba(.6, *light(col, .3), a); g.add_color_stop_rgba(1, *col, a)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(col, .8), a); c.set_line_width(r * .08); c.stroke()


# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'wood', 'tree', 'seed', 'tons', 'soil', 'water', 'air', 'willow', 'sixty', 'pounds', 'ounces', 'carbon', 'dioxide', 'sugar', 'sunlight', 'hydrogen', 'oxygen', 'photosynthesis', 'exam', 'burn', 'c', 'twig', 'leaves', 'release', 'scientist'}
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
    background(c, T, GLOW.get(b['id'], TEAL), **SKYF(b, u))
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
