"""Episode 009 — How does a magnifying glass focus sunlight? Refraction and the focal point (format A, parable; returning character Beam). Polished motion-graphics look, drawn with Cairo.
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
    # far layer: faint diagonal light streaks drifting slowly
    c.save(); c.set_line_width(26); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(9):
        x = (i * 160 - T * 8) % (W + 600) - 300
        c.set_source_rgba(1, .95, .8, .022); c.move_to(x, 80); c.line_to(x + 520, 1150); c.stroke()
    c.restore()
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



# ================================================================ EPISODE 009 — How a lens focuses light: refraction (format A, parable). Returning character: Beam (ep006)
SPEC = [(0.62, 0.42, 0.98), (0.30, 0.56, 1.0), (0.30, 0.82, 0.92), (0.45, 0.85, 0.45), (0.99, 0.86, 0.30), (0.99, 0.58, 0.24), (0.96, 0.30, 0.28)]
BLUE = (0.30, 0.56, 1.0); SKYBLUE = (0.42, 0.70, 1.0); ORANGE = (0.99, 0.58, 0.24)
DAY_T, DAY_B = (0.10, 0.25, 0.56), (0.33, 0.57, 0.86)
DUSK_T, DUSK_M, DUSK_B = (0.13, 0.09, 0.27), (0.55, 0.24, 0.32), (0.96, 0.55, 0.27)
HILL = 1185; GROUND = 1162
GLASS, GLASS_D = (0.66, 0.90, 0.97), (0.22, 0.52, 0.66)
WARM = (1.0, 0.95, 0.78)
LEAF, LEAF_D = (0.36, 0.70, 0.36), (0.14, 0.38, 0.17)
SOFT = (0.80, 0.85, 0.93)
N_C, N_D = (0.64, 0.68, 0.94), (0.30, 0.33, 0.62); O_C, O_D = (0.98, 0.56, 0.50), (0.62, 0.22, 0.20)
RNG3 = np.random.default_rng(91)
STARS = [(RNG3.uniform(0, W), RNG3.uniform(250, 1150), RNG3.uniform(1.2, 3.4), RNG3.uniform(0, 6.3), RNG3.uniform(.3, 1)) for _ in range(70)]
CLOUDS = [(RNG3.uniform(0, W), RNG3.uniform(520, 1000), RNG3.uniform(.6, 1.1)) for _ in range(5)]

# diagram geometry (side view): parallel rays from the left, thin convex lens at LX, focal point at FX
LX, LY, LH, LT = 450, 720, 290, 62
FX = 850; X0 = -80; XE = 1160
OFFS = [-210, -105, 0, 105, 210]
BOFF = -210                                   # Beam rides the top edge ray

def fit(c, s, size, maxw, w='black'):
    while size > 20 and tw(c, s, size, w) > maxw: size -= 2
    return size

def beam(c, x, y, r, mood, T, lose=0., a=1., ang=0., fan=0., seed=2, sq=1., trail=3.4, look=.4):
    """Beam, a ray of sunlight (from ep006): a glowing white head pulling a ribbon of every colour."""
    if a <= .01 or r <= 1: return
    c.save(); c.push_group(); c.translate(x, y); c.rotate(ang)
    L = r * trail
    for i, col in enumerate(SPEC):
        keep = 1 - lose * (1.0 if i <= 2 else .5 if i == 3 else 0)
        if keep <= .02: continue
        off = (i - 3) * (r * .13 + r * .32 * fan)
        c.new_path()
        for k in range(31):
            p = k / 30; xx = -r * .2 - p * L
            yy = off * (.25 + .75 * p) + math.sin(p * 7 - T * 7 + seed) * r * .12 * p
            c.line_to(xx, yy)
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(r * (.17 + .05 * fan))
        lg = cairo.LinearGradient(0, 0, -L, 0); lg.add_color_stop_rgba(0, *col, .95 * keep); lg.add_color_stop_rgba(1, *col, 0)
        c.set_source(lg); c.stroke()
    hc = mix((1, 1, .97), (1.0, 0.62, 0.30), lose)
    rg = cairo.RadialGradient(0, 0, r * .6, 0, 0, r * 2.6); rg.add_color_stop_rgba(0, *hc, .45); rg.add_color_stop_rgba(1, *hc, 0)
    c.set_source(rg); c.arc(0, 0, r * 2.6, 0, 2 * math.pi); c.fill()
    c.rotate(-ang); c.scale(sq, 1 / sq)
    g = cairo.RadialGradient(-r * .3, -r * .35, r * .1, 0, 0, r * 1.05)
    g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(.55, *mix((0.99, 0.97, 0.90), hc, .5)); g.add_color_stop_rgb(1, *mix((0.92, 0.84, 0.66), (0.92, 0.45, 0.22), lose))
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*mix((0.72, 0.60, 0.36), (0.66, 0.28, 0.12), lose)); c.set_line_width(max(4, r * .07)); c.stroke()
    c.save(); c.translate(-r * .38, -r * .45); c.scale(1, .6); c.arc(0, 0, r * .18, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .9); c.fill()
    face(c, r * .08, r * .05, r / 62, mood, T, seed, look)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def lens_shape(c, hl, ht):
    c.new_path(); c.move_to(0, -hl)
    c.curve_to(ht * 1.36, -hl * .55, ht * 1.36, hl * .55, 0, hl)
    c.curve_to(-ht * 1.36, hl * .55, -ht * 1.36, -hl * .55, 0, -hl); c.close_path()

def draw_lens(c, cx, cy, hl=LH, ht=LT, rot=0., a=1., rim=False, pulse=0., T=0.):
    if a <= .01: return
    c.save(); c.push_group(); c.translate(cx, cy); c.rotate(rot)
    rg = cairo.RadialGradient(0, 0, 10, 0, 0, hl * 1.1); rg.add_color_stop_rgba(0, *GLASS, .16); rg.add_color_stop_rgba(1, *GLASS, 0)
    c.set_source(rg); c.arc(0, 0, hl * 1.1, 0, 2 * math.pi); c.fill()
    lens_shape(c, hl, ht)
    g = cairo.LinearGradient(-ht, 0, ht, 0)
    g.add_color_stop_rgba(0, *GLASS_D, .62); g.add_color_stop_rgba(.45, *light(GLASS, .45), .42); g.add_color_stop_rgba(1, *tint(GLASS_D, .8), .70)
    c.set_source(g); c.fill_preserve()
    if rim:
        c.set_source_rgb(*GOLD_D); c.set_line_width(16); c.stroke_preserve()
        c.set_source_rgb(*GOLD); c.set_line_width(9); c.stroke_preserve()
    c.set_source_rgba(*mix(tint(GLASS_D, .8), GOLD, pulse), 1); c.set_line_width(6 + 4 * pulse); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    # specular streaks
    c.set_source_rgba(1, 1, 1, .55); c.set_line_width(ht * .22); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(-ht * .45, -hl * .62); c.curve_to(-ht * .7, -hl * .3, -ht * .7, -hl * .05, -ht * .62, hl * .08); c.stroke()
    c.set_source_rgba(1, 1, 1, .3); c.set_line_width(ht * .12); c.move_to(-ht * .35, hl * .3); c.line_to(-ht * .32, hl * .45); c.stroke()
    gl = .5 + .5 * math.sin(T * 2.5)
    c.set_source_rgba(1, 1, 1, .9 * gl); c.set_line_width(3)
    c.move_to(ht * .25, -hl * .72); c.line_to(ht * .25, -hl * .6); c.move_to(ht * .19, -hl * .66); c.line_to(ht * .31, -hl * .66); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def ray_poly(c, pts, prog, a=1., col=WARM, wmul=1., T=0., seed=0, nsp=5):
    """glowing light ray along a polyline, drawn up to prog (0..1). returns head (x, y, angle)"""
    L = [0.]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]): L.append(L[-1] + math.hypot(x1 - x0, y1 - y0))
    tgt = clamp(prog) * L[-1]
    vis = [pts[0]]; hx, hy = pts[0]; ang = math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])
    for i in range(1, len(pts)):
        x0, y0 = pts[i - 1]; x1, y1 = pts[i]; ang = math.atan2(y1 - y0, x1 - x0)
        if L[i] <= tgt: vis.append(pts[i]); hx, hy = pts[i]; continue
        f = (tgt - L[i - 1]) / max(1e-6, L[i] - L[i - 1]); hx, hy = lerp(x0, x1, f), lerp(y0, y1, f); vis.append((hx, hy)); break
    if a > .01 and tgt > 1:
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        for wd, al in ((34, .07), (18, .16), (9, .45), (4.5, .95)):
            c.new_path(); c.move_to(*vis[0])
            for p in vis[1:]: c.line_to(*p)
            c.set_source_rgba(*(col if wd > 5 else light(col, .6)), al * a); c.set_line_width(wd * wmul); c.stroke()
        for k in range(nsp):
            s = (T * 300 + k * L[-1] / nsp + seed * 57) % L[-1]
            if s > tgt: continue
            for i in range(1, len(pts)):
                if L[i] >= s:
                    f = (s - L[i - 1]) / max(1e-6, L[i] - L[i - 1]); sx, sy = lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)
                    spark(c, sx, sy, 4.5 * wmul, col, .8 * a); break
    return hx, hy, ang

def dpath(off, bend=1.):
    y = LY + off; dx = FX - LX; t = (XE - LX) / dx
    return [(X0, y), (LX, y), (XE, lerp(y, y - off * t, bend))]

def hpath(dx, y0=470):
    return [(540 + dx, y0), (540 + dx, 760), (540, 1100)]

def focal_glow(c, x, y, k, T, r=60):
    if k <= .01: return
    rr = r * (.6 + .4 * back(k)) * (1 + .08 * math.sin(T * 9))
    rg = cairo.RadialGradient(x, y, 0, x, y, rr * 3); rg.add_color_stop_rgba(0, 1, 1, .9, .9 * k); rg.add_color_stop_rgba(.25, *GOLD, .55 * k); rg.add_color_stop_rgba(1, *ORANGE, 0)
    c.set_source(rg); c.arc(x, y, rr * 3, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 1, .95, k); c.arc(x, y, rr * .28, 0, 2 * math.pi); c.fill()
    for i in range(10):
        an = i * 2 * math.pi / 10 + T * .8; d = rr * (1.5 + .3 * math.sin(T * 5 + i))
        spark(c, x + math.cos(an) * d, y + math.sin(an) * d, 4, GOLD, k * (.5 + .5 * math.sin(T * 7 + i)))

def magnifier_scene(c, T, prog, beam_prog=None, dot=0., cross=0., mood='happy', beam_a=1.):
    """sunny-day magnifying glass: vertical sunlight -> lens -> bright dot on a leaf"""
    # leaf on the ground
    c.save(); c.translate(540, 1112); c.rotate(-.06)
    contact(c, 0, 26, 520, .45)
    c.new_path(); c.move_to(-250, 0); c.curve_to(-120, -78, 140, -78, 250, 0); c.curve_to(140, 78, -120, 78, -250, 0); c.close_path()
    g = cairo.LinearGradient(0, -70, 0, 70); g.add_color_stop_rgb(0, *light(LEAF, .2)); g.add_color_stop_rgb(1, *tint(LEAF, .7))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*LEAF_D); c.set_line_width(6); c.stroke()
    c.set_source_rgba(*LEAF_D, .8); c.set_line_width(4); c.move_to(-230, 0); c.curve_to(-60, -8, 80, -6, 230, 0); c.stroke()
    for i in range(4):
        x = -150 + i * 90; c.move_to(x, -3); c.line_to(x + 40, -36); c.move_to(x, -3); c.line_to(x + 40, 30); c.stroke()
    c.restore()
    # handle
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgb(*tint(GOLD_D, .55)); c.set_line_width(46); c.move_to(800, 770); c.line_to(960, 930); c.stroke()
    lg = cairo.LinearGradient(800, 770, 960, 930); lg.add_color_stop_rgb(0, *light(GOLD_D, .25)); lg.add_color_stop_rgb(1, *GOLD_D)
    c.set_source(lg); c.set_line_width(34); c.move_to(800, 770); c.line_to(960, 930); c.stroke(); c.restore()
    for i, dx in enumerate((-160, -80, 0, 80, 160)):
        if beam_prog is not None and dx == -160: continue
        ray_poly(c, hpath(dx), prog, .85, T=T, seed=i, nsp=3)
    if cross > .01:
        dashed(c, 380, 760, 380, 1090, CREAM, .7 * cross, 5, 12)
        xmark(c, 380, 1050, .32, cross)
    draw_lens(c, 540, 760, 260, 54, math.pi / 2, rim=True, T=T)
    if beam_prog is not None:
        hx, hy, an = ray_poly(c, hpath(-160), beam_prog, 1., T=T, seed=9, nsp=2)
        beam(c, hx, hy, 44, mood, T, ang=an, trail=2.0, a=beam_a)
    focal_glow(c, 540, 1100, dot, T, 54)

def dashed(c, x0, y0, x1, y1, col, a=1., w=4, dash=10):
    if a <= .01: return
    c.save(); c.set_dash([dash, dash * .8]); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*col, a); c.set_line_width(w)
    c.move_to(x0, y0); c.line_to(x1, y1); c.stroke(); c.restore()

def xmark(c, x, y, s, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for col, wd in (((0.3, 0.05, 0.05), 34), (RED, 24)):
        c.set_source_rgba(*col, a); c.set_line_width(wd); c.move_to(-70, -70); c.line_to(70, 70); c.move_to(70, -70); c.line_to(-70, 70); c.stroke()
    c.restore()

def magnifier(c, x, y, s, a=1., rot=-.6):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    rrect(c, -18, 110, 36, 170, 18); g = cairo.LinearGradient(-18, 0, 18, 0); g.add_color_stop_rgba(0, *light(GOLD_D, .2), a); g.add_color_stop_rgba(1, *tint(GOLD_D, .6), a)
    c.set_source(g); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .10 * a); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(*GOLD, a); c.set_line_width(22); c.stroke()
    c.set_source_rgba(1, 1, 1, .5 * a); c.save(); c.translate(-45, -50); c.rotate(-.6); c.scale(1, .4); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()

def curved_arrow(c, x0, y0, x1, y1, bulge, col, a=1., w=10):
    if a <= .01: return
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2; nx, ny = -(y1 - y0), (x1 - x0); L = math.hypot(nx, ny) or 1
    cx, cy = mx + nx / L * bulge, my + ny / L * bulge
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*col, a); c.set_line_width(w)
    c.move_to(x0, y0); c.curve_to(cx, cy, cx, cy, x1, y1); c.stroke()
    an = math.atan2(y1 - cy, x1 - cx)
    c.translate(x1, y1); c.rotate(an); c.new_path(); c.move_to(8, 0); c.line_to(-22, -16); c.curve_to(-16, 0, -16, 0, -22, 16); c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.fill_preserve(); c.set_line_width(4); c.stroke(); c.restore()

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    tf, td = wt(b, 'focus'), wt(b, 'dot')
    s1 = fit(c, 'How does a magnifying glass', 60, 800, 'xbold')
    text(c, 'How does a magnifying glass', W / 2, 290, s1, CREAM, 1, 'xbold', outline=12, sc=sc)
    s2 = fit(c, 'FOCUS SUNLIGHT?', 96, 820)
    text(c, 'FOCUS SUNLIGHT?', W / 2, 395, s2, GOLD, 1, outline=14, sc=sc * (1 + .06 * math.sin(math.pi * seg(u, tf - .1, tf + .3)) + .012 * math.sin(T * 5)))
    sun(c, 150, 520, 46, T, a=.9)
    prog = .30 + .70 * eout(seg(u, 0, 1.6))
    magnifier_scene(c, T, prog, dot=seg(u, 1.2, 1.9) * .55 + .45 * seg(u, td - .3, td + .1))
    label(c, 'one tiny dot', 540, 1200, GOLD, seg(u, td - .25, td + .1), 40)

def sc_myth(c, u, D, b, T):
    tb, ts, tst = wt(b, 'beam'), wt(b, 'sunlight'), wt(b, 'straight')
    kl = back(seg(u, .15, .6), 1.5)
    for i, off in enumerate(OFFS):
        if off != BOFF: ray_poly(c, dpath(off), .26 * eout(seg(u, 0, 1.0)), .45, T=T, seed=i, nsp=2)
    draw_lens(c, LX, LY, LH * max(kl, .01), LT, a=clamp(kl * 2), T=T)
    label(c, 'GLASS LENS', LX, LY + LH + 70, GLASS, seg(u, .3, .7) * (1 - seg(u, tst - .4, tst - .1)), 36)
    kd = seg(u, tst - .2, tst + .4)
    if kd > 0:
        x1 = lerp(330, XE, eout(kd)); dashed(c, 330, LY + BOFF, x1, LY + BOFF, CREAM, .8 * kd, 6, 14)
        label(c, 'straight through?', 800, LY + BOFF - 95, CREAM, kd, 40)
    bx = lerp(-40, 300, eout(seg(u, 0, D * .8)))
    beam(c, bx, LY + BOFF + 8 * math.sin(T * 2.4), 62, 'smug' if u > tst - .2 else 'calm', T, trail=2.6, look=.5)
    label(c, 'BEAM', max(bx, 150), LY + BOFF - 120, GOLD, seg(u, tb - .2, tb + .1), 46)
    label(c, 'a ray of sunlight', 330, LY + BOFF + 130, CREAM, seg(u, ts - .3, ts + .1) * (1 - seg(u, tst - .3, tst)), 34)

def sc_answer(c, u, D, b, T):
    tbut, tbe, tsp = wt(b, 'but'), wt(b, 'bends'), wt(b, 'spot')
    p0 = (300 - X0) / (LX - X0 + math.hypot(XE - LX, 210 * (XE - LX) / (FX - LX)))
    pr = lerp(p0, .60, ease(seg(u, 0, tsp + .1)))
    kx = seg(u, tbe - .2, tbe + .2)
    dashed(c, LX, LY + BOFF, XE, LY + BOFF, CREAM, .55 * (1 - .4 * kx), 6, 14)
    xmark(c, 980, LY + BOFF, .36 * (.6 + .4 * back(kx)), kx)
    for i, off in enumerate(OFFS):
        if off != BOFF: ray_poly(c, dpath(off), lerp(.26, .62, ease(seg(u, .1, tsp + .2))), .7, T=T, seed=i, nsp=3)
    draw_lens(c, LX, LY, T=T, pulse=math.sin(math.pi * seg(u, tbe - .2, tbe + .4)))
    hx, hy, an = ray_poly(c, dpath(BOFF), pr, 1., T=T, seed=7)
    mood = 'shock' if tbe - .3 < u < tbe + .5 else ('happy' if u > tbe else 'smug')
    beam(c, hx, hy, 58, mood, T, ang=an, trail=2.4, look=.3)
    focal_glow(c, FX, LY, seg(u, tsp - .4, tsp + .2), T)
    kk = seg(u, tbe - .25, tbe + .15)
    text(c, 'GLASS', W / 2, 300, 72, CREAM, kk, outline=12)
    text(c, 'BENDS LIGHT', W / 2, 410, fit(c, 'BENDS LIGHT', 120, 820), GOLD, kk, outline=14, sc=.7 + .3 * back(kk))
    label(c, 'one spot', FX, LY + 120, GOLD, seg(u, tsp - .3, tsp + .1), 42)

def sc_hook2(c, u, D, b, T):
    tt, twhy, tbd = wt(b, 'test'), wt(b, 'why'), wt(b, 'bend')
    for i, off in enumerate(OFFS):
        ray_poly(c, dpath(off), .6, .55 if off != BOFF else .8, T=T, seed=i, nsp=3)
    draw_lens(c, LX, LY, T=T)
    focal_glow(c, FX, LY, .7, T, 46)
    beam(c, FX - 30, LY - 20 + 8 * math.sin(T * 3), 52, 'worried', T, ang=math.atan2(210, FX - LX), trail=2.0, look=-.6 + .4 * math.sin(T * 2))
    km = seg(u, .1, .7)
    magnifier(c, lerp(1000, LX + 30, eout(km)), lerp(260, LY + BOFF, eout(km)), .8 + .06 * math.sin(T * 2), km)
    pill(c, 'ON THE TEST', W / 2, 290, 46, GOLD, INK, seg(u, tt - .3, tt), .6 + .4 * back(seg(u, tt - .3, tt + .1)))
    kw = seg(u, twhy - .2, twhy + .2)
    text(c, 'WHY?', W / 2, 1110, 150, CREAM, kw, outline=16, sc=.6 + .4 * back(kw))
    label(c, 'does light bend', W / 2, 420, CREAM, seg(u, tbd - .3, tbd + .1), 40)

SLY = 760; SB = 540
def sc_slow(c, u, D, b, T):
    tsl, tg, ta = wt(b, 'slower'), wt(b, 'glass'), wt(b, 'air')
    k = seg(u, 0, .4)
    # glass block (right half)
    c.save(); rrect(c, SB, SLY - 230, 520, 460, 36)
    g = cairo.LinearGradient(SB, 0, SB + 520, 0); g.add_color_stop_rgba(0, *light(GLASS, .3), .45 * k); g.add_color_stop_rgba(1, *GLASS_D, .55 * k)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*light(GLASS, .3), .8 * k); c.set_line_width(6); c.stroke()
    c.set_source_rgba(1, 1, 1, .35 * k); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(SB + 40, SLY - 180); c.line_to(SB + 40, SLY + 120); c.stroke(); c.restore()
    # Beam: fast in air, two-thirds speed in glass; wave crests trail behind him (same rhythm, so they bunch up in glass)
    va = 560.; vg = va * 2 / 3; t_in = (SB - 60) / va
    bx = 60 + va * u if u < t_in else min(SB + vg * (u - t_in), 990)
    f = va / 130.
    crest_x = []
    for n in range(1, 30):
        tb_ = u - n / f
        if tb_ < 0: break
        # position of the crest = where Beam was n periods ago, advanced at local speed => spacing 130 in air, ~87 in glass
        x = 60 + va * tb_ if tb_ < t_in else SB + vg * (tb_ - t_in)
        crest_x.append(x)
    ray_poly(c, [(40, SLY), (bx, SLY)], 1., 1., T=T, nsp=0)
    for x in crest_x:
        if x < 50: continue
        col = GOLD if x < SB else light(GLASS, .3)
        c.set_source_rgba(*col, .9); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(x, SLY - 60); c.line_to(x, SLY + 60); c.stroke()
    beam(c, bx, SLY, 56, 'worried' if bx > SB + 20 else 'happy', T, trail=2.0)
    label(c, 'AIR', 300, SLY - 300, SKYBLUE, seg(u, ta - .3, ta) + seg(u, .1, .5), 44)
    label(c, 'GLASS', SB + 260, SLY - 300, GLASS, seg(u, tg - .3, tg) + seg(u, .1, .5), 44)
    ks = seg(u, tsl - .25, tsl + .15)
    text(c, '300,000 km/s', 300, SLY + 200, 46, SKYBLUE, ks, 'xbold', outline=10)
    text(c, '200,000 km/s', SB + 260, SLY + 200, 46, GLASS, ks, 'xbold', outline=10)
    text(c, 'SLOWER', W / 2, 330, 120, GOLD, ks, outline=14, sc=.7 + .3 * back(ks))

# turn: a tilted glass surface; Beam's wavefront (gold bar) hits it at an angle; the lower end slows first and he turns
PX, PY = 560, 760
NANG = math.radians(55); RANG = NANG - math.asin(math.sin(NANG) / 1.5)    # 55° incidence, n = 1.5 -> new heading 21.9° below horizontal
def sc_turn(c, u, D, b, T):
    th, tsd, tsl, ttu = wt(b, 'hits'), wt(b, 'side'), wt(b, 'slows'), wt(b, 'turns')
    # surface line: perpendicular to normal n = (cos55, sin55)
    n = (math.cos(NANG), math.sin(NANG)); t_ = (n[1], -n[0])
    k = seg(u, 0, .4)
    c.save(); c.new_path()
    c.move_to(PX - t_[0] * 1400, PY - t_[1] * 1400); c.line_to(PX + t_[0] * 1400, PY + t_[1] * 1400)
    c.line_to(PX + t_[0] * 1400 + n[0] * 1600, PY + t_[1] * 1400 + n[1] * 1600); c.line_to(PX - t_[0] * 1400 + n[0] * 1600, PY - t_[1] * 1400 + n[1] * 1600); c.close_path()
    g = cairo.LinearGradient(PX, PY, PX + n[0] * 600, PY + n[1] * 600); g.add_color_stop_rgba(0, *light(GLASS, .3), .50 * k); g.add_color_stop_rgba(1, *GLASS_D, .55 * k)
    c.set_source(g); c.fill(); c.restore()
    c.set_source_rgba(*light(GLASS, .5), .9 * k); c.set_line_width(7); c.move_to(PX - t_[0] * 1400, PY - t_[1] * 1400); c.line_to(PX + t_[0] * 1400, PY + t_[1] * 1400); c.stroke()
    label(c, 'GLASS', 860, 1060, GLASS, seg(u, .2, .6), 40)
    label(c, 'AIR', 230, 420, SKYBLUE, seg(u, .2, .6), 40)
    # Beam's path: horizontal until he reaches P at time th, then 2/3 speed along the refracted heading
    tP = max(wt(b, 'slows') - .25, .8)                     # Beam reaches the surface just as "slows" is spoken
    v = 400 / tP
    if u < tP:
        bx, by = PX - 400 + v * u, PY; ang = 0.
    else:
        d = min(v * 2 / 3 * (u - tP), 300); bx, by = PX + math.cos(RANG) * d, PY + math.sin(RANG) * d; ang = RANG
    th = tP
    # wavefront bar rotates as it crosses (lower end in glass first)
    rot = RANG * ease(seg(u, th - .35, th + .45))
    pts = [(60, PY), (min(bx, PX), PY)] + ([(bx, by)] if u > th else [])
    ray_poly(c, pts, 1., 1., T=T, nsp=3)
    dashed(c, PX, PY, PX + 700, PY, CREAM, .45 * seg(u, th, th + .4), 5, 12)
    hl = 150
    ex, ey = -math.sin(rot) * hl, math.cos(rot) * hl
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgba(*GOLD_D, .9); c.set_line_width(22); c.move_to(bx - ex, by - ey); c.line_to(bx + ex, by + ey); c.stroke()
    c.set_source_rgba(*GOLD, 1); c.set_line_width(13); c.move_to(bx - ex, by - ey); c.line_to(bx + ex, by + ey); c.stroke(); c.restore()
    ks = seg(u, tsl - .25, tsl + .15)
    spark(c, bx + ex, by + ey, 10, RED, ks * (1 - seg(u, ttu + .3, ttu + .8)))
    spark(c, bx - ex, by - ey, 10, GREEN_OK, ks * (1 - seg(u, ttu + .3, ttu + .8)))
    beam(c, bx, by, 50, 'shock' if th - .2 < u < ttu else ('happy' if u > ttu else 'calm'), T, ang=ang, trail=1.8)
    label(c, 'this side slows first', 540, 1150, RED, ks, 38, CREAM)
    label(c, 'hits at an angle', 540, 300, CREAM, seg(u, th - .3, th) * (1 - seg(u, ttu - .4, ttu - .1)), 40)
    kt = seg(u, ttu - .25, ttu + .2)
    text(c, 'HE TURNS', W / 2, 330, 110, GOLD, kt, outline=14, sc=.7 + .3 * back(kt))
    curved_arrow(c, PX + 120, PY - 140, PX + 300, PY + 10, -50, GOLD, kt, 10)

def sc_lens(c, u, D, b, T):
    tc, te, tm = wt(b, 'curved'), wt(b, 'edge'), wt(b, 'most')
    pulse = math.sin(math.pi * seg(u, tc - .2, tc + .5))
    ke = seg(u, te - .2, te + .2)
    for i, off in enumerate(OFFS):
        edge = abs(off) == 210
        ray_poly(c, dpath(off), .62, 1. if edge else .55 * (1 - .4 * ke) + .2, col=mix(WARM, GOLD, ke if edge else 0), wmul=1 + .35 * ke * edge, T=T, seed=i, nsp=3)
    draw_lens(c, LX, LY, pulse=pulse, T=T)
    # bend angle wedges at the lens for the edge rays
    km = seg(u, tm - .25, tm + .2)
    for off in (-210, 210):
        y = LY + off; a1 = math.atan2(-off, FX - LX)
        c.save(); c.translate(LX, y); c.new_path(); c.move_to(0, 0); c.arc(0, 0, 130, min(0, a1), max(0, a1)); c.close_path()
        c.set_source_rgba(*GOLD, .35 * km); c.fill(); c.restore()
    label(c, 'curved glass', LX, LY - LH - 70, GLASS, seg(u, tc - .25, tc + .1), 38)
    label(c, 'EDGE rays', 210, LY + 330, GOLD, ke, 40)
    label(c, 'bend the MOST', 760, LY + 330, GOLD, km, 40)
    label(c, 'middle: straight', 760, LY - 70, CREAM, seg(u, te + .1, te + .4), 32)
    hx, hy, an = ray_poly(c, dpath(BOFF), .5, 0., T=T, nsp=0)
    beam(c, hx, hy, 50, 'happy', T, ang=an, trail=2.0)

def sc_focus(c, u, D, b, T):
    tme, tfo = wt(b, 'meet'), wt(b, 'focal')
    pr = lerp(.5, .66, ease(seg(u, 0, tme + .3)))
    for i, off in enumerate(OFFS):
        if off != BOFF: ray_poly(c, dpath(off), lerp(.55, .62, ease(seg(u, 0, tme))), .75, T=T, seed=i, nsp=3)
    draw_lens(c, LX, LY, T=T)
    focal_glow(c, FX, LY, seg(u, tme - .3, tme + .2), T, 64)
    hx, hy, an = ray_poly(c, dpath(BOFF), min(pr, .6), 1., T=T, seed=3)
    beam(c, hx, hy, 52, 'happy', T, ang=an, trail=2.0)
    kf = seg(u, tfo - .25, tfo + .15)
    text(c, 'FOCAL POINT', W / 2, 330, fit(c, 'FOCAL POINT', 120, 820), GOLD, kf, outline=14, sc=.7 + .3 * back(kf))
    if kf > 0: curved_arrow(c, 700, 420, FX - 20, LY - 90, 60, GOLD, kf, 9)
    label(c, 'rays meet here', FX, LY + 130, CREAM, seg(u, tme - .2, tme + .2), 38)
    dashed(c, LX, LY, XE, LY, CREAM, .3, 3, 10)

def mini_lens_icon(c, x, y, a, T):
    for off in (-34, 0, 34):
        c.set_source_rgba(*WARM, .9 * a); c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(x - 62, y + off); c.line_to(x, y + off); c.line_to(x + 52, y); c.stroke()
    draw_lens(c, x, y, 58, 14, a=a, T=T)
    focal_glow(c, x + 52, y, .5 * a, T, 14)

def bend_icon(c, x, y, a):
    c.save(); c.rectangle(x - 70, y, 140, 70); c.set_source_rgba(*GLASS, .45 * a); c.fill(); c.restore()
    c.set_source_rgba(*light(GLASS, .3), a); c.set_line_width(3); c.move_to(x - 70, y); c.line_to(x + 70, y); c.stroke()
    c.set_source_rgba(*WARM, a); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(x - 60, y - 60); c.line_to(x, y); c.line_to(x + 28, y + 62); c.stroke()

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 560); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -230, 960, 470, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'REFRACTION', 0, -40, fit(c, 'REFRACTION', 124, 850), GOLD, clamp(k * 2), spacing=4)
    text(c, 'light bends when its speed changes', 0, 60, 40, (0.85, 0.89, 0.95), seg(u, .3, .7), 'semi')
    text(c, 'curved lens → rays meet at the focal point', 0, 140, 38, CREAM, seg(u, .7, 1.1), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 520 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 560 + math.sin(ang) * rr * .62, 5, (GOLD, GLASS, WARM)[i % 3], a)
    m = back(seg(u, .3, .8))
    beam(c, 540, 1020 - 26 * abs(math.sin(T * 3.5)), 70 * max(m, .01), 'happy', T, a=clamp(m), trail=2.4, ang=-.15)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 350, 900, 790, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 350, 38, GOLD, INK, clamp(k * 1.5))
    rows = [('Refraction', 'bends when speed changes', wt(b, 'light'), 0),
            ('Air → glass', 'light slows down', wt(b, 'speed'), 1),
            ('Convex lens', 'rays meet at the focal point', wt(b, 'changes'), 2)]
    for i, (nm, s, t_, kind) in enumerate(rows):
        a = seg(u, t_ - .35, t_ + .05); y = 560 + i * 225; x0 = -40 * (1 - eout(a))
        if a <= 0: continue
        rrect(c, 140 + x0, y - 80, 160, 160, 30); c.set_source_rgba(*light(CARD, .08), a); c.fill()
        if kind == 0: bend_icon(c, 220 + x0, y - 10, a)
        elif kind == 1:
            for j, (cx_, sp) in enumerate(((190, 1.0), (250, .66))):
                c.set_source_rgba(*(SKYBLUE if j == 0 else GLASS), a); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND)
                c.move_to(160 + x0, y - 30 + j * 60); c.line_to(160 + x0 + 120 * sp, y - 30 + j * 60); c.stroke()
        else: mini_lens_icon(c, 220 + x0, y, a, T)
        text(c, nm, 340 + x0, y - 6, 52, GOLD, a, 'black', align='left')
        text(c, s, 340 + x0, y + 50, fit(c, s, 38, 610, 'semi'), CREAM, a, 'semi', align='left')
    c.restore()

def sc_callback(c, u, D, b, T):
    tst, tbe, tdo = wt(b, 'straight'), wt(b, 'bent'), wt(b, 'dot')
    bp = lerp(.15, .985, ease(seg(u, .1, tdo + .1)))
    magnifier_scene(c, T, 1., beam_prog=bp, dot=.5 + .5 * seg(u, tdo - .3, tdo + .1), cross=seg(u, tst - .2, tst + .2),
                    mood='happy' if u > tbe - .2 else 'calm')
    sun(c, 150, 520, 46, T, a=.9)
    kd = seg(u, tdo - .25, tdo + .15)
    text(c, 'BENT', W / 2, 330, 110, GOLD, seg(u, tbe - .25, tbe + .1), outline=14, sc=.7 + .3 * back(seg(u, tbe - .25, tbe + .15)))
    label(c, 'focal point = bright dot', 540, 1200, GOLD, kd, 38)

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
    text(c, 'physics test', W / 2, 765, 76, GLASS, seg(u, .35, .7), 'black')
    kh = seg(u, .7, 1.1)
    text(c, '10 free physics questions', W / 2, 880, 48, (0.78, 0.83, 0.90), kh, 'semi')
    text(c, '→ link in bio', W / 2, 945, 48, (0.78, 0.83, 0.90), kh, 'semi')
    m = back(seg(u, .3, .8))
    beam(c, 540, 1090 - 26 * abs(math.sin(T * 3.5)), 64 * max(m, .01), 'happy', T, a=clamp(m), trail=2.2, ang=-.15)

GREEN_OK = (0.45, 0.88, 0.50)
SCENES = {'hook': sc_hook, 'myth': sc_myth, 'answer': sc_answer, 'hook2': sc_hook2, 'slow': sc_slow, 'turn': sc_turn,
          'lens': sc_lens, 'focus': sc_focus, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .05, 'myth': .05, 'answer': .25, 'hook2': .1, 'slow': .15, 'turn': .2, 'lens': .2, 'focus': .25, 'title': .8, 'rule': .3, 'callback': .25, 'cta': 1.1}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'myth': GOLD, 'answer': GOLD, 'hook2': GOLD, 'slow': SKYBLUE, 'turn': GLASS, 'lens': GOLD, 'focus': GOLD, 'title': GOLD,
        'rule': GOLD, 'callback': GOLD, 'cta': SKYBLUE}
REHOOK = {'myth': 0.0, 'answer': 0.0, 'hook2': 0.0, 'slow': 0.0, 'turn': 0.0, 'lens': 0.0, 'focus': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}
SKYBEATS = {'hook', 'callback'}

def SKYF(b, u):
    return dict(day=.55, dusk=0.)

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
EMPH = {'magnifying', 'focus', 'sunlight', 'dot', 'beam', 'straight', 'curved', 'bends', 'spot', 'test', 'why', 'bend', 'slower', 'glass', 'air', 'angle', 'slows', 'turns', 'edge', 'most', 'meet', 'focal', 'point', 'exam', 'speed', 'bent', 'bright'}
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
