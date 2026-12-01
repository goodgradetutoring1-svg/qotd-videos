"""Episode 008 — Why does ice float? Hydrogen bonding (format B, misconception-first). Polished motion-graphics look, drawn with Cairo.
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


# ================================================================ EPISODE 008 — Why does ice float? Hydrogen bonding (format B, misconception-first)
BLUE = (0.30, 0.56, 1.0); SKYBLUE = (0.42, 0.70, 1.0); ORANGE = (0.99, 0.58, 0.24)
DAY_T, DAY_B = (0.10, 0.25, 0.56), (0.33, 0.57, 0.86)
DUSK_T, DUSK_M, DUSK_B = (0.13, 0.09, 0.27), (0.55, 0.24, 0.32), (0.96, 0.55, 0.27)
HILL = 1185; GROUND = 1162
ICE, ICE_D = (0.78, 0.93, 1.0), (0.32, 0.58, 0.78)
WATER, WATER_D = (0.24, 0.55, 0.92), (0.08, 0.26, 0.55)
STONE, STONE_D = (0.55, 0.55, 0.60), (0.25, 0.25, 0.30)
O_C, O_D = (0.98, 0.42, 0.38), (0.62, 0.18, 0.17)          # oxygen: coral
H_C, H_D = (0.95, 0.97, 1.0), (0.55, 0.60, 0.72)           # hydrogen: white
GREEN_OK = (0.45, 0.88, 0.50)
SOFT = (0.80, 0.85, 0.93)

RNG3 = np.random.default_rng(81)
STARS = [(RNG3.uniform(0, W), RNG3.uniform(250, 1150), RNG3.uniform(1.2, 3.4), RNG3.uniform(0, 6.3), RNG3.uniform(.3, 1)) for _ in range(70)]
CLOUDS = [(RNG3.uniform(0, W), RNG3.uniform(520, 1000), RNG3.uniform(.6, 1.1)) for _ in range(5)]
SNOW = [(RNG3.uniform(0, W), RNG3.uniform(0, 1), RNG3.uniform(2, 6), RNG3.uniform(.4, 1)) for _ in range(60)]
BUB = [(RNG3.uniform(-.32, .32), RNG3.uniform(-.28, .3), RNG3.uniform(5, 11)) for _ in range(9)]

# ---- the ice lattice (2D honeycomb schematic) and a packed liquid arrangement of the SAME molecules
LCX, LCY, LR = 540, 690, 380
def _honeycomb(a=84, R=300):
    vs = []
    sq3 = math.sqrt(3)
    for i in range(-6, 7):
        for j in range(-6, 7):
            cx = i * sq3 * a + (j % 2) * sq3 * a / 2; cy = j * 1.5 * a
            for k in range(6):
                an = math.pi / 6 + k * math.pi / 3
                p = (round(cx + a * math.cos(an), 1), round(cy + a * math.sin(an), 1))
                if math.hypot(*p) <= R and all(math.hypot(p[0] - q[0], p[1] - q[1]) > 5 for q in vs): vs.append(p)
    edges = [(i, j) for i in range(len(vs)) for j in range(i + 1, len(vs)) if abs(math.hypot(vs[i][0] - vs[j][0], vs[i][1] - vs[j][1]) - a) < 3]
    return vs, edges, a
LAT, EDGES, LA = _honeycomb()
NB = {i: [] for i in range(len(LAT))}
for i, j in EDGES: NB[i].append(j); NB[j].append(i)
HANG = []
for i, (x, y) in enumerate(LAT):
    dirs = [math.atan2(LAT[j][1] - y, LAT[j][0] - x) for j in NB[i]]
    if len(dirs) < 2: dirs = dirs + [d + 2.1 for d in dirs] if dirs else [0, 1.9]
    HANG.append((dirs[0], dirs[1]))
RNGL = np.random.default_rng(4)
LIQ = [(x * .70 + RNGL.uniform(-14, 14), y * .70 + RNGL.uniform(-14, 14)) for x, y in LAT]
LIQANG = [RNGL.uniform(0, 6.28) for _ in LAT]
HEXC = []
for i in range(-3, 4):
    for j in range(-3, 4):
        cx = i * math.sqrt(3) * LA + (j % 2) * math.sqrt(3) * LA / 2; cy = j * 1.5 * LA
        if math.hypot(cx, cy) < 300 - LA * .9: HEXC.append((cx, cy))

def ice_cube(c, x, y, s, mood, T, a=1., seed=0, bubbles=0., sq=1., look=0., shadow=None):
    """Frost: a chunky, translucent ice cube. (x, y) = centre."""
    if a <= .01 or s <= .01: return
    if shadow: contact(c, x, shadow, 230 * s, .45 * a)
    w, h = 190, 176
    c.save(); c.push_group(); c.translate(x, y); c.scale(s / sq ** .5, s * sq); c.rotate(.04 * math.sin(T * 1.7 + seed))
    rrect(c, -w / 2, -h / 2, w, h, 40)
    g = cairo.LinearGradient(0, -h / 2, 0, h / 2); g.add_color_stop_rgb(0, *light(ICE, .55)); g.add_color_stop_rgb(.35, *ICE); g.add_color_stop_rgb(1, *tint(ICE, .80))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*ICE_D); c.set_line_width(6.5); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    # top face band + inner bevel
    rrect(c, -w / 2 + 14, -h / 2 + 10, w - 28, 40, 18); c.set_source_rgba(1, 1, 1, .32); c.fill()
    rrect(c, -w / 2 + 12, -h / 2 + 12, w - 24, h - 24, 30); c.set_source_rgba(*ICE_D, .22); c.set_line_width(3); c.stroke()
    # darker lower half
    c.save(); rrect(c, -w / 2, -h / 2, w, h, 40); c.clip(); c.rectangle(-w, 20, 2 * w, h); c.set_source_rgba(*ICE_D, .16); c.fill(); c.restore()
    # trapped air bubbles
    if bubbles > .01:
        for bx, by, br in BUB:
            c.set_source_rgba(1, 1, 1, .55 * bubbles); c.arc(bx * w, by * h + 4 * math.sin(T * 2 + bx * 9), br, 0, 2 * math.pi); c.fill()
            c.set_source_rgba(*ICE_D, .5 * bubbles); c.set_line_width(2); c.arc(bx * w, by * h + 4 * math.sin(T * 2 + bx * 9), br, 0, 2 * math.pi); c.stroke()
    # specular streaks + glint
    c.set_source_rgba(1, 1, 1, .75); c.save(); c.translate(-w * .30, -h * .12); c.rotate(-.5); c.scale(.35, 1); c.arc(0, 0, 22, 0, 2 * math.pi); c.restore(); c.fill()
    c.set_source_rgba(1, 1, 1, .5); c.save(); c.translate(-w * .20, h * .16); c.rotate(-.5); c.scale(.3, 1); c.arc(0, 0, 10, 0, 2 * math.pi); c.restore(); c.fill()
    gl = .5 + .5 * math.sin(T * 3 + seed)
    c.set_source_rgba(1, 1, 1, .9 * gl); c.set_line_width(3); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(w * .3, -h * .36); c.line_to(w * .3, -h * .24); c.move_to(w * .24, -h * .30); c.line_to(w * .36, -h * .30); c.stroke()
    face(c, 0, 18, 1.15, mood, T, seed, look)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

GX, GT, GB, GW = 540, 570, 1120, 540     # glass centre x, top, bottom, width
def glass_back(c, x=GX, top=GT, bot=GB, w=GW, a=1.):
    contact(c, x, bot + 6, w * 1.2, .5 * a)
    rrect(c, x - w / 2, top, w, bot - top, 40)
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0); g.add_color_stop_rgba(0, 1, 1, 1, .07 * a); g.add_color_stop_rgba(.5, 1, 1, 1, .02 * a); g.add_color_stop_rgba(1, 1, 1, 1, .07 * a)
    c.set_source(g); c.fill()

def glass_front(c, level, T, x=GX, top=GT, bot=GB, w=GW, a=1.):
    # water body
    c.save(); rrect(c, x - w / 2 + 6, top, w - 12, bot - top - 6, 36); c.clip()
    yy = level
    c.new_path(); c.move_to(x - w / 2, bot)
    for i in range(0, 31):
        xx = x - w / 2 + i * w / 30; c.line_to(xx, yy + 5 * math.sin(xx * .03 + T * 3))
    c.line_to(x + w / 2, bot); c.close_path()
    g = cairo.LinearGradient(0, yy, 0, bot); g.add_color_stop_rgba(0, *light(WATER, .25), .48 * a); g.add_color_stop_rgba(1, *WATER_D, .70 * a)
    c.set_source(g); c.fill()
    c.set_source_rgba(1, 1, 1, .55 * a); c.set_line_width(4); c.new_path()
    for i in range(0, 31):
        xx = x - w / 2 + i * w / 30; c.line_to(xx, yy + 5 * math.sin(xx * .03 + T * 3))
    c.stroke()
    for i in range(5):     # caustic glints
        ph = (T * .3 + i / 5) % 1
        c.set_source_rgba(1, 1, 1, .10 * a * math.sin(math.pi * ph)); c.save(); c.translate(x - w * .35 + i * w * .17, yy + 80 + ph * (bot - yy - 140)); c.scale(1, .3)
        c.arc(0, 0, 26, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()
    # glass walls + rim + highlights
    rrect(c, x - w / 2, top, w, bot - top, 40); c.set_source_rgba(*light(SKYBLUE, .5), .55 * a); c.set_line_width(7); c.stroke()
    c.save(); c.translate(x, top); c.scale(1, .12); c.arc(0, 0, w / 2, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .35 * a); c.set_line_width(4); c.stroke()
    c.set_source_rgba(1, 1, 1, .28 * a); c.set_line_width(16); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x - w / 2 + 40, top + 60); c.line_to(x - w / 2 + 40, bot - 120); c.stroke()
    c.set_source_rgba(1, 1, 1, .15 * a); c.set_line_width(8); c.move_to(x - w / 2 + 70, top + 90); c.line_to(x - w / 2 + 70, top + 260); c.stroke()

LEVEL = 710
def float_y(T, s=1.):
    """centre y of a floating cube: ~12% sticks out (real ice ~8%), gentle bob"""
    return LEVEL + 176 * s * .38 + 6 * math.sin(T * 2.2)

def pebble(c, x, y, s, a=1., rot=0.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.new_path(); c.move_to(-62, 10); c.curve_to(-66, -30, -20, -48, 10, -44); c.curve_to(52, -40, 70, -10, 62, 18); c.curve_to(54, 44, -50, 46, -62, 10); c.close_path()
    g = cairo.RadialGradient(-20, -24, 6, 0, 0, 74); g.add_color_stop_rgba(0, *light(STONE, .35), a); g.add_color_stop_rgba(.6, *STONE, a); g.add_color_stop_rgba(1, *tint(STONE, .55), a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*STONE_D, a); c.set_line_width(6); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.set_source_rgba(1, 1, 1, .45 * a); c.save(); c.translate(-26, -24); c.scale(1, .5); c.arc(0, 0, 10, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()

def rising_bubbles(c, x, y0, y1, T, a=1., n=6, seed=0):
    if a <= .01: return
    for i in range(n):
        ph = (T * .7 + i / n + seed) % 1
        bx = x + 30 * math.sin(T * 3 + i * 2) + (i - n / 2) * 10; by = lerp(y0, y1, ph)
        c.set_source_rgba(1, 1, 1, .55 * a * math.sin(math.pi * ph)); c.set_line_width(3); c.arc(bx, by, 6 + 4 * (i % 3), 0, 2 * math.pi); c.stroke()

def water_mol(c, x, y, s, a1, a2, a=1., glow=0.):
    if a <= .01: return
    if glow > .01:
        rg = cairo.RadialGradient(x, y, 0, x, y, 60 * s); rg.add_color_stop_rgba(0, *SKYBLUE, .35 * glow * a); rg.add_color_stop_rgba(1, *SKYBLUE, 0)
        c.set_source(rg); c.arc(x, y, 60 * s, 0, 2 * math.pi); c.fill()
    for an in (a1, a2):
        hx, hy = x + math.cos(an) * 27 * s, y + math.sin(an) * 27 * s
        c.set_source_rgba(*tint(H_D, .9), a); c.set_line_width(9 * s); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(x, y); c.line_to(hx, hy); c.stroke()
        sphere(c, hx, hy, 13 * s, H_C, H_D, a)
    sphere(c, x, y, 22 * s, O_C, O_D, a)

def dashed(c, x0, y0, x1, y1, col, a=1., w=4, dash=10):
    if a <= .01: return
    c.save(); c.set_dash([dash, dash * .8]); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*col, a); c.set_line_width(w)
    c.move_to(x0, y0); c.line_to(x1, y1); c.stroke(); c.restore()

def lens(c, u, T, k, frz=0., draw=None):
    """circular zoom window with inner content"""
    if k <= .01: return
    s = max(.01, .55 + .45 * back(k, 1.5))
    c.save(); c.translate(LCX, LCY); c.scale(s, s)
    soft_shadow(c, -LR, -LR, 2 * LR, 2 * LR, LR, a=.6 * clamp(k))
    c.arc(0, 0, LR, 0, 2 * math.pi)
    g = cairo.RadialGradient(-100, -140, 40, 0, 0, LR * 1.1)
    inner0 = mix((0.14, 0.38, 0.72), (0.50, 0.72, 0.88), frz); inner1 = mix((0.04, 0.14, 0.34), (0.18, 0.34, 0.52), frz)
    g.add_color_stop_rgba(0, *inner0, clamp(k * 2)); g.add_color_stop_rgba(1, *inner1, clamp(k * 2)); c.set_source(g); c.fill()
    c.save(); c.arc(0, 0, LR - 6, 0, 2 * math.pi); c.clip()
    if draw: draw(c)
    c.restore()
    c.arc(0, 0, LR, 0, 2 * math.pi); c.set_source_rgba(*GOLD, clamp(k * 2)); c.set_line_width(12); c.stroke()
    c.arc(0, 0, LR - 14, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .12 * clamp(k * 2)); c.set_line_width(4); c.stroke()
    c.set_source_rgba(1, 1, 1, .22 * clamp(k)); c.save(); c.translate(-LR * .5, -LR * .62); c.rotate(-.6); c.scale(1, .35); c.arc(0, 0, 70, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()

def molecules(c, T, f, bonds=0., glow_holes=0., s=1.):
    """f = 0 liquid (packed, tumbling) .. 1 frozen lattice"""
    pos = []
    for i, ((lx, ly), (ix, iy)) in enumerate(zip(LIQ, LAT)):
        fi = ease(seg(f, (i % 7) * .04, .72 + (i % 7) * .04))
        wob = 1 - fi
        jx = 12 * math.sin(T * 2.3 + i * 1.7) * wob; jy = 12 * math.cos(T * 2.0 + i * 2.3) * wob
        pos.append((lerp(lx, ix, fi) + jx, lerp(ly, iy, fi) + jy, fi))
    if glow_holes > .01:
        for hx, hy in HEXC:
            rg = cairo.RadialGradient(hx, hy, 0, hx, hy, LA * .8); rg.add_color_stop_rgba(0, 1, 1, 1, .30 * glow_holes); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
            c.set_source(rg); c.arc(hx, hy, LA * .8, 0, 2 * math.pi); c.fill()
    if bonds > .01:
        for i, j in EDGES:
            (x0, y0, _), (x1, y1, _) = pos[i], pos[j]
            dashed(c, x0, y0, x1, y1, GOLD, .85 * bonds, 5, 9)
    for i, (x, y, fi) in enumerate(pos):
        base = LIQANG[i] + T * (1.2 + (i % 3) * .4) * (1 - fi)
        h1, h2 = HANG[i]
        a1 = lerp(base, h1, fi); a2 = lerp(base + 1.82, h2, fi)
        water_mol(c, x, y, .95 * s, a1, a2)
    return pos

def magnifier(c, x, y, s, a=1., rot=-.6):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    rrect(c, -18, 110, 36, 170, 18); g = cairo.LinearGradient(-18, 0, 18, 0); g.add_color_stop_rgba(0, *light(GOLD_D, .2), a); g.add_color_stop_rgba(1, *tint(GOLD_D, .6), a)
    c.set_source(g); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .10 * a); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(*GOLD, a); c.set_line_width(22); c.stroke()
    c.set_source_rgba(1, 1, 1, .5 * a); c.save(); c.translate(-45, -50); c.rotate(-.6); c.scale(1, .4); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()

def xmark(c, x, y, s, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for col, wd in (((0.3, 0.05, 0.05), 34), (RED, 24)):
        c.set_source_rgba(*col, a); c.set_line_width(wd); c.move_to(-70, -70); c.line_to(70, 70); c.move_to(70, -70); c.line_to(-70, 70); c.stroke()
    c.restore()

def thought(c, x, y, k, T):
    if k <= .01: return
    s = .6 + .4 * back(k)
    for i, (dx, dy, r) in enumerate(((-150, 170, 14), (-115, 125, 22))):
        c.set_source_rgba(*CREAM, clamp(k * 2)); c.arc(x + dx, y + dy, r, 0, 2 * math.pi); c.fill()
    c.save(); c.translate(x, y); c.scale(s, s)
    c.new_path()
    for dx, dy, r in ((-90, 0, 70), (-20, -40, 85), (70, -20, 80), (100, 40, 60), (0, 50, 75), (-80, 50, 55)):
        c.new_sub_path(); c.arc(dx, dy, r, 0, 2 * math.pi)
    c.set_source_rgba(*CREAM, clamp(k * 2)); c.fill()
    for i in range(6):
        bx = -90 + i * 36; by = 20 + 26 * math.sin(T * 2 + i)
        c.set_source_rgba(*SKYBLUE, clamp(k * 2)); c.set_line_width(5); c.arc(bx, by, 14 + 4 * (i % 2), 0, 2 * math.pi); c.stroke()
    text(c, 'air!', 30, -40, 52, INK, clamp(k * 2))
    c.restore()

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    ti, ts = wt(b, 'ice'), wt(b, 'solids')
    text(c, 'Why does', W / 2, 300, 70, CREAM, 1, outline=12, sc=sc)
    text(c, 'ICE FLOAT?', W / 2, 420, 124, GOLD, 1, outline=14, sc=sc * (1 + .06 * math.sin(math.pi * seg(u, ti - .1, ti + .3)) + .015 * math.sin(T * 5)))
    glass_back(c)
    # pebble drops in from frame 0 and sinks
    pd = seg(u, 0, 1.0); py = lerp(470, LEVEL, pd ** 2) if pd < 1 else lerp(LEVEL, GB - 60, eout(seg(u, 1.0, 2.2)))
    ice_cube(c, 470, float_y(T), .9, 'calm' if u < ts else 'smug', T, seed=1)
    pebble(c, 650, py, .85, 1, T * .6 * (1 - seg(u, 1, 2.2)))
    glass_front(c, LEVEL, T)
    if u > 1.0:
        rising_bubbles(c, 650, py - 40, LEVEL, T, clamp(1 - seg(u, 2.2, 3.2)), 5)
        kspl = seg(u, 1.0, 1.4)
        for i in range(8):
            an = math.pi + i * math.pi / 7; rr = 40 + 70 * eout(kspl)
            spark(c, 650 + math.cos(an) * rr, LEVEL + math.sin(an) * rr * .9, 6, SKYBLUE, 1 - kspl)
    label(c, 'most solids SINK', 540, 505, (0.80, 0.85, 1.0), seg(u, ts - .25, ts + .1), 40)

def sc_myth(c, u, D, b, T):
    tf, tt, tb = wt(b, 'frost'), wt(b, 'theory'), wt(b, 'bubbles')
    k = back(seg(u, 0, .45), 1.5)
    land = seg(u, .1, .45); sq = 1 - .12 * math.sin(math.pi * seg(u, .35, .6))
    y = lerp(560, 930, eout(land))
    ice_cube(c, 430, y, 1.35 * max(k, .01), 'smug' if u > tt else 'calm', T, seed=1, bubbles=seg(u, tb - .2, tb + .3), sq=sq, look=.6, shadow=GROUND - 40)
    label(c, 'FROST', 430, 1100 - 20, GOLD, seg(u, tf - .2, tf + .1), 44)
    thought(c, 760, 520, seg(u, tt - .2, tt + .3), T)
    label(c, 'THE THEORY: trapped air', 540, 300, SOFT, seg(u, tb - .3, tb + .1), 40)

def sc_fail(c, u, D, b, T):
    tbut, tcl, tno, tst = wt(b, 'but'), wt(b, 'clear'), wt(b, 'bubbles'), wt(b, 'floats')
    glass_back(c)
    bub = 1 - seg(u, tcl - .1, tno + .2)
    ice_cube(c, 540, float_y(T), 1.0, 'shock' if u > tst - .3 else 'worried', T, seed=1, bubbles=bub)
    glass_front(c, LEVEL, T)
    # bubbles escape and pop
    kb = seg(u, tcl - .1, tno + .3)
    if 0 < kb < 1:
        for i, (bx, by, br) in enumerate(BUB):
            ph = clamp(kb * 1.4 - i * .05)
            x = 540 + bx * 190 + (bx * 300) * ph; yy = float_y(T) + by * 176 - 260 * eout(ph)
            c.set_source_rgba(1, 1, 1, .8 * (1 - ph)); c.set_line_width(3); c.arc(x, yy, br * (1 + ph), 0, 2 * math.pi); c.stroke()
    label(c, 'crystal clear ice', 540, 300, SKYBLUE, seg(u, tcl - .3, tcl + .1) * (1 - seg(u, tst - .4, tst - .1)), 40)
    label(c, 'NO bubbles', 540, 380, CREAM, seg(u, tno - .3, tno + .1) * (1 - seg(u, tst - .4, tst - .1)), 40)
    kx = seg(u, tst - .3, tst + .1)
    if kx > 0:
        card(c, 270, 250, 540, 120, kx, mix(CARD, RED, .2), RED)
        text(c, 'air bubbles?', 540, 330, 56, CREAM, kx, 'xbold')
        xmark(c, 540, 310, .55 * (.6 + .4 * back(kx)), kx)
        label(c, 'still floats!', 540, 470, GOLD, seg(u, tst - .1, tst + .3), 46)

def sc_answer(c, u, D, b, T):
    tr, ti, tl, tw_ = wt(b, 'real'), wt(b, 'ice'), wt(b, 'less'), wt(b, 'water')
    k = back(seg(u, 0, .45), 1.4)
    tilt = .13 * ease(seg(u, ti, tl + .6)) + .01 * math.sin(T * 2)
    px, py = 540, 990
    # stand
    c.new_path(); c.move_to(px - 60, GROUND - 30); c.line_to(px + 60, GROUND - 30); c.line_to(px, py); c.close_path()
    g = cairo.LinearGradient(px - 60, 0, px + 60, 0); g.add_color_stop_rgb(0, *light(GOLD_D, .3)); g.add_color_stop_rgb(1, *tint(GOLD_D, .6))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(GOLD_D, .5)); c.set_line_width(5); c.stroke()
    contact(c, px, GROUND - 26, 240, .5)
    c.save(); c.translate(px, py); c.rotate(-tilt)
    rrect(c, -330, -14, 660, 28, 14); g = cairo.LinearGradient(0, -14, 0, 14); g.add_color_stop_rgb(0, *light(GOLD, .2)); g.add_color_stop_rgb(1, *tint(GOLD, .7)); c.set_source(g); c.fill()
    # equal-size blocks
    ice_cube(c, -220, -14 - 106, 1.12 * max(k, .01), 'happy' if u > tl else 'calm', T, seed=1)
    c.save(); c.translate(220, -14 - 106); s_ = 1.12 * max(k, .01); c.scale(s_, s_)
    rrect(c, -95, -88, 190, 176, 40); g = cairo.LinearGradient(0, -88, 0, 88); g.add_color_stop_rgb(0, *light(WATER, .25)); g.add_color_stop_rgb(1, *WATER_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(WATER_D, .7)); c.set_line_width(6.5); c.stroke()
    c.set_source_rgba(1, 1, 1, .4); c.set_line_width(4)
    for j in range(3):
        c.move_to(-70, -40 + j * 40)
        for i in range(8): c.line_to(-70 + i * 20, -40 + j * 40 + 6 * math.sin(i + T * 3 + j))
        c.stroke()
    c.restore()
    c.restore()
    c.arc(px, py, 18, 0, 2 * math.pi); c.set_source_rgb(*GOLD_D); c.fill()
    ly = py + 120
    label(c, 'ICE  0.92 g/cm³', 300, 1090, ICE, seg(u, ti - .2, ti + .2), 34)
    label(c, 'WATER  1.00 g/cm³', 790, 1090, SKYBLUE, seg(u, tw_ - .3, tw_ + .1), 34)
    kk = seg(u, tl - .2, tl + .2)
    text(c, 'ICE IS', W / 2, 330, 70, CREAM, max(seg(u, tr - .2, tr + .2), 0), outline=12)
    text(c, 'LESS DENSE', W / 2, 460, 130, GOLD, kk, outline=14, sc=.7 + .3 * back(kk))
    if kk > 0:
        for i in range(12):
            an = i * 2 * math.pi / 12 + T * .5; rr = 360 + 40 * eout(kk)
            spark(c, 540 + math.cos(an) * rr, 420 + math.sin(an) * rr * .3, 5, GOLD, kk * (.5 + .5 * math.sin(T * 6 + i)))

def sc_hook2(c, u, D, b, T):
    tt, twhy = wt(b, 'test'), wt(b, 'why')
    glass_back(c)
    ice_cube(c, 540, float_y(T), 1.0, 'worried', T, seed=1, look=math.sin(T * 2))
    glass_front(c, LEVEL, T)
    km = seg(u, .1, .7)
    magnifier(c, lerp(980, 650, eout(km)), lerp(300, 690, eout(km)), .9 + .1 * math.sin(T * 2), km)
    pill(c, 'ON THE TEST', W / 2, 300, 46, GOLD, INK, seg(u, tt - .3, tt), .6 + .4 * back(seg(u, tt - .3, tt + .1)))
    kw = seg(u, twhy - .2, twhy + .2)
    text(c, 'WHY?', W / 2, 470, 160, CREAM, kw, outline=16, sc=.6 + .4 * back(kw))

def sc_liquid(c, u, D, b, T):
    tl, tm, tsq = wt(b, 'liquid'), wt(b, 'molecules'), wt(b, 'squeeze')
    k = seg(u, 0, .5)
    lens(c, u, T, k, 0., lambda c_: molecules(c_, T, 0.))
    label(c, 'LIQUID WATER', 540, 270, SKYBLUE, seg(u, tl - .2, tl + .2), 44)
    label(c, 'packed close', 540, 1120, CREAM, seg(u, tsq - .2, tsq + .2), 40)
    # tiny legend
    kl = seg(u, tm - .2, tm + .2)
    if kl > 0:
        water_mol(c, 860, 1110, .9, -.9 - math.pi / 2 + 2.4, -.9 - math.pi / 2 + 4.2, kl)
        text(c, 'H₂O', 960, 1124, 40, CREAM, kl, 'xbold')

def sc_freeze(c, u, D, b, T):
    tfz, thb, trn, tsx = wt(b, 'freezes'), wt(b, 'hydrogen'), wt(b, 'rings'), wt(b, 'six')
    f = seg(u, tfz - .3, trn + .2)
    bonds = seg(u, thb - .1, thb + .5)
    lens(c, u, T, 1, f, lambda c_: molecules(c_, T, f, bonds))
    label(c, 'FREEZING...', 540, 270, ICE, seg(u, tfz - .3, tfz) * (1 - seg(u, thb - .3, thb)), 44)
    label(c, 'hydrogen bonds', 540, 270, GOLD, seg(u, thb - .2, thb + .1), 44)
    # highlight one ring of six
    kr = seg(u, trn - .1, trn + .3)
    if kr > 0 and HEXC:
        hx, hy = min(HEXC, key=lambda p: math.hypot(*p))
        c.save(); c.translate(LCX + hx, LCY + hy); c.new_path()
        for kk in range(6):
            an = math.pi / 6 + kk * math.pi / 3; c.line_to(LA * math.cos(an), LA * math.sin(an))
        c.close_path(); c.set_source_rgba(*GOLD, .9 * kr); c.set_line_width(9 + 3 * math.sin(T * 6)); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke(); c.restore()
    label(c, 'rings of SIX', 540, 1120, GOLD, seg(u, tsx - .3, tsx + .1), 44)

def sc_space(c, u, D, b, T):
    to, ts_, tm = wt(b, 'open'), wt(b, 'same'), wt(b, 'more')
    lens(c, u, T, 1, 1., lambda c_: molecules(c_, T, 1., 1., seg(u, to - .3, to + .3)))
    label(c, 'OPEN SPACE', 540, 270, CREAM, seg(u, to - .2, to + .1), 46)
    km = seg(u, tm - .2, tm + .5)
    if km > 0:   # dashed ring: the liquid's footprint -> the crystal's footprint
        r0 = 300 * .70 + 20; r1 = 300 + 30
        c.save(); c.set_dash([16, 12]); c.set_source_rgba(*GOLD, .9 * clamp(km * 2)); c.set_line_width(6)
        c.arc(LCX, LCY, lerp(r0, r1, eout(km)), 0, 2 * math.pi); c.stroke(); c.restore()
    label(c, 'same molecules', 300, 1120, SKYBLUE, seg(u, ts_ - .2, ts_ + .2), 38)
    label(c, 'MORE room', 800, 1120, GOLD, seg(u, tm - .2, tm + .2), 42)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 560); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *SKYBLUE, .25 * clamp(k)); g.add_color_stop_rgba(1, *SKYBLUE, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -250, 960, 520, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'HYDROGEN', 0, -90, 120, GOLD, clamp(k * 2), spacing=5)
    text(c, 'BONDING', 0, 30, 120, ICE, clamp(k * 2), spacing=5)
    text(c, 'ice 0.92 g/cm³  ·  water 1.00 g/cm³', 0, 120, 42, (0.85, 0.89, 0.95), seg(u, .4, .8), 'semi')
    text(c, 'open rings → less dense → ice floats', 0, 195, 42, CREAM, seg(u, .8, 1.2), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 520 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 560 + math.sin(ang) * rr * .62, 5, (GOLD, ICE, SKYBLUE)[i % 3], a)
    m = back(seg(u, .3, .8))
    ice_cube(c, 540, 1020 - 30 * abs(math.sin(T * 3.5)), .8 * max(m, .01), 'happy', T, clamp(m), 1, shadow=GROUND - 40)

def mini_hex(c, x, y, a=1.):
    c.save(); c.translate(x, y)
    pts = [(46 * math.cos(math.pi / 6 + k * math.pi / 3), 46 * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
    for k in range(6): dashed(c, *pts[k], *pts[(k + 1) % 6], GOLD, a, 3, 6)
    for px, py in pts: sphere(c, px, py, 11, O_C, O_D, a)
    c.restore()

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 350, 900, 790, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 350, 38, GOLD, INK, clamp(k * 1.5))
    rows = [('Hydrogen bonds', 'lock ice into open rings', wt(b, 'hydrogen'), 0),
            ('Solid water', 'less dense: 0.92 g/cm³', wt(b, 'solid'), 1),
            ('Liquid water', 'packed closer: 1.00 g/cm³', wt(b, 'liquid'), 2)]
    for i, (n, s, t_, kind) in enumerate(rows):
        a = seg(u, t_ - .35, t_ + .05); y = 560 + i * 225; x0 = -40 * (1 - eout(a))
        if a <= 0: continue
        rrect(c, 140 + x0, y - 80, 160, 160, 30); c.set_source_rgba(*light(CARD, .08), a); c.fill()
        if kind == 0: mini_hex(c, 220 + x0, y, a)
        elif kind == 1: ice_cube(c, 220 + x0, y, .62, 'happy', T, a, 1)
        else:
            for j, (dx, dy) in enumerate(((-30, -22), (28, -26), (-24, 28), (30, 24))):
                water_mol(c, 220 + x0 + dx, y + dy, .55, j * 1.3, j * 1.3 + 1.82, a)
        text(c, n, 340 + x0, y - 6, 52, GOLD, a, 'black', align='left')
        text(c, s, 340 + x0, y + 50, 38, CREAM, a, 'semi', align='left')
    c.restore()

def sc_callback(c, u, D, b, T):
    tf, tl, tt, td = wt(b, 'floats'), wt(b, 'lakes'), wt(b, 'top'), wt(b, 'down')
    k = seg(u, 0, .4)
    top = 720
    # lake cross-section
    c.save(); rrect(c, 60, top, 960, 470, 40); c.clip()
    g = cairo.LinearGradient(0, top, 0, top + 470); g.add_color_stop_rgb(0, *light(WATER, .1)); g.add_color_stop_rgb(1, *tint(WATER_D, .5))
    c.set_source(g); c.paint()
    for i in range(6):
        ph = (T * .25 + i / 6) % 1
        c.set_source_rgba(1, 1, 1, .08 * math.sin(math.pi * ph)); c.save(); c.translate(120 + i * 160, top + 140 + ph * 260); c.scale(1, .3); c.arc(0, 0, 40, 0, 2 * math.pi); c.restore(); c.fill()
    # ice sheet grows across the top
    ks = ease(seg(u, tl - .2, tt + .4))
    th = 70
    rrect(c, 60, top, 960 * max(ks, .02), th, 16)
    g = cairo.LinearGradient(0, top, 0, top + th); g.add_color_stop_rgb(0, *light(ICE, .5)); g.add_color_stop_rgb(1, *tint(ICE, .85))
    c.set_source(g); c.fill()
    c.set_source_rgba(1, 1, 1, .6); c.set_line_width(4); c.move_to(70, top + 12); c.line_to(60 + 960 * ks - 20, top + 12); c.stroke()
    c.restore()
    rrect(c, 60, top, 960, 470, 40); c.set_source_rgba(*light(SKYBLUE, .4), .5); c.set_line_width(5); c.stroke()
    # Frost sits on top of the ice
    hop = abs(math.sin(T * 3.2)) * 30 * seg(u, tf - .3, tf)
    ice_cube(c, 540, top - 80 - hop, .85 * max(back(k), .01), 'happy', T, clamp(k * 2), 1, shadow=top + 4)
    label(c, 'ice forms on TOP', 540, 330, ICE, seg(u, tt - .3, tt + .1), 44)
    label(c, 'liquid water below', 540, 1060, SKYBLUE, seg(u, td - .2, td + .2), 40)
    for x, y0, r, d in SNOW:
        y = (y0 + T * .05 * d) % 1 * 700 + 230
        c.set_source_rgba(1, 1, 1, .5 * d * k); c.arc((x + 30 * math.sin(T + x)) % W, y, r * d, 0, 2 * math.pi); c.fill()

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 370 - 10 * math.sin(T * 3)); c.scale(k, k)
    soft_shadow(c, -70, -95, 140, 190, 20, a=.5)
    c.new_path(); c.move_to(-70, -95); c.line_to(70, -95); c.line_to(70, 95); c.line_to(0, 45); c.line_to(-70, 95); c.close_path()
    g = cairo.LinearGradient(0, -95, 0, 95); g.add_color_stop_rgb(0, *light(GOLD, .25)); g.add_color_stop_rgb(1, *tint(GOLD, .78))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*GOLD_D); c.set_line_width(7); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.set_source_rgba(1, 1, 1, .5); c.save(); c.translate(-36, -70); c.scale(1, .4); c.arc(0, 0, 18, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()
    text(c, 'Save this', W / 2, 600, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, 'for your next', W / 2, 680, 50, CREAM, seg(u, .25, .6) * .9, 'semi')
    text(c, 'chem exam', W / 2, 765, 76, ICE, seg(u, .35, .7), 'black')
    kh = seg(u, .7, 1.1)
    text(c, '10 free chemistry questions', W / 2, 880, 48, (0.78, 0.83, 0.90), kh, 'semi')
    text(c, '→ link in bio', W / 2, 945, 48, (0.78, 0.83, 0.90), kh, 'semi')
    m = back(seg(u, .3, .8))
    ice_cube(c, 540, 1080 - 26 * abs(math.sin(T * 3.5)), .75 * max(m, .01), 'happy', T, clamp(m), 1, shadow=GROUND - 30)

SCENES = {'hook': sc_hook, 'myth': sc_myth, 'fail': sc_fail, 'answer': sc_answer, 'hook2': sc_hook2, 'liquid': sc_liquid,
          'freeze': sc_freeze, 'space': sc_space, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': 0, 'myth': 0, 'fail': .05, 'answer': .2, 'hook2': .05, 'liquid': 0, 'freeze': .2, 'space': .1, 'title': .55, 'rule': .15, 'callback': .1, 'cta': 1.0}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .06
GLOW = {'hook': SKYBLUE, 'myth': GOLD, 'fail': RED, 'answer': GOLD, 'hook2': GOLD, 'liquid': SKYBLUE, 'freeze': ICE, 'space': GOLD, 'title': SKYBLUE,
        'rule': GOLD, 'callback': ICE, 'cta': SKYBLUE}
REHOOK = {'myth': 0.0, 'fail': 0.0, 'answer': 0.0, 'hook2': 0.0, 'liquid': 0.0, 'freeze': 0.0, 'space': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}
SKYBEATS = {'callback'}

def SKYF(b, u):
    if b['id'] == 'callback': return dict(day=0., dusk=.35)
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
EMPH = {'ice', 'float', 'floats', 'solids', 'sink', 'frost', 'bubbles', 'clear', 'dense', 'test', 'why', 'liquid', 'molecules', 'close', 'hydrogen', 'bonds', 'rings', 'six', 'open', 'space', 'room', 'exam', 'lakes', 'top', 'theory', 'air', 'freezes', 'zoom', 'XX'}
_OLD = {'wood', 'tree', 'seed', 'tons', 'soil', 'water', 'air', 'willow', 'sixty', 'pounds', 'ounces', 'carbon', 'dioxide', 'sugar', 'sunlight', 'hydrogen', 'oxygen', 'photosynthesis', 'exam', 'burn', 'c', 'twig', 'leaves', 'release', 'scientist'}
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
        D = round((lead + b['dur'] + .12 + EXTRA.get(b['id'], 0)) * FPS) / FPS
        out.append(dict(b, t0=t, D=D, lead=lead)); t += D
    return out

_GROUPS = {}
def frame(b, u, fi=0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    T = b['t0'] + u
    (background if b['id'] in SKYBEATS else bg_lab)(c, T, GLOW.get(b['id'], TEAL), **SKYF(b, u))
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
