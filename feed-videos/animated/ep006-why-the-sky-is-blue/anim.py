"""Episode 006 — Why the sky is blue / Rayleigh scattering (format A, parable). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 006 — Why the sky is blue (format A, parable)
SPEC = [(0.62, 0.42, 0.98), (0.30, 0.56, 1.0), (0.30, 0.82, 0.92), (0.45, 0.85, 0.45), (0.99, 0.86, 0.30), (0.99, 0.58, 0.24), (0.96, 0.30, 0.28)]
VIOLET, BLUE, CYAN, GREEN, YELLOW, ORANGE, REDL = SPEC
SKYBLUE = (0.42, 0.70, 1.0)
DAY_T, DAY_B = (0.10, 0.25, 0.56), (0.33, 0.57, 0.86)
DUSK_T, DUSK_M, DUSK_B = (0.13, 0.09, 0.27), (0.55, 0.24, 0.32), (0.96, 0.55, 0.27)
N_C, N_D = (0.64, 0.68, 0.94), (0.30, 0.33, 0.62)       # nitrogen: lavender
O_C, O_D = (0.98, 0.56, 0.50), (0.62, 0.22, 0.20)       # oxygen: coral
HILL = 1185
EC = (540, 2620); ER = 1500; ATM = 300                  # earth (twist scene)

RNG3 = np.random.default_rng(61)
STARS = [(RNG3.uniform(0, W), RNG3.uniform(250, 1150), RNG3.uniform(1.2, 3.4), RNG3.uniform(0, 6.3), RNG3.uniform(.3, 1)) for _ in range(70)]
CLOUDS = [(RNG3.uniform(0, W), RNG3.uniform(520, 1000), RNG3.uniform(.6, 1.1)) for _ in range(5)]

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

def beam(c, x, y, r, mood, T, lose=0., a=1., ang=0., fan=0., seed=2, sq=1., trail=3.4, look=.4):
    """Beam, a ray of sunlight: a glowing white head pulling a ribbon of every colour.
    lose 0..1 = how much of his blue/violet he has lost (head warms to orange). fan 0..1 = colours spread apart."""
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

def plane(c, x, y, s, a=1.):
    c.save(); c.translate(x, y); c.scale(s, s)
    soft_shadow(c, -110, -70, 220, 140, 60, a=.4 * a)
    c.move_to(-120, 10); c.line_to(120, -90); c.line_to(40, 100); c.line_to(5, 40); c.close_path()
    g = cairo.LinearGradient(-120, -90, 120, 100); g.add_color_stop_rgba(0, *light(SKYBLUE, .4), a); g.add_color_stop_rgba(1, *tint(SKYBLUE, .6), a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(SKYBLUE, .45), a); c.set_line_width(7); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.move_to(5, 40); c.line_to(120, -90); c.line_to(-10, 95); c.close_path(); c.set_source_rgba(*tint(SKYBLUE, .5), a); c.fill()
    c.restore()

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'Why is the sky', W / 2, 330, 84, CREAM, 1, outline=12, sc=sc)
    text(c, 'BLUE?', W / 2, 455, 136, SKYBLUE, 1, outline=14, sc=sc * (1 + .03 * math.sin(T * 5)))
    kw = seg(u, wt(b, 'sunlight') - .2, wt(b, 'sunlight') + .2)
    pill(c, 'sunlight is white', W / 2, 560, 38, CREAM, INK, kw, .7 + .3 * back(kw))
    sun(c, 860, 700, 70, T)
    p = .18 + .82 * eout(seg(u, 0, 1.4)); x0, y0, x1, y1 = 820, 740, 300, 1120
    bx, by = lerp(x0, x1, p * .85), lerp(y0, y1, p * .85)
    c.set_source_rgba(1, 1, .95, .55); c.set_line_width(16); c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(x0, y0); c.line_to(bx, by); c.stroke()
    for i in range(5):
        t = .2 + i * .15
        if p > t: scatter(c, lerp(x0, x1, t), lerp(y0, y1, t), T + i * .2, seg(u, t * 1.4, t * 1.4 + .3), 6, 200, i, BLUE, 7)
    beam(c, bx, by, 46, 'calm', T, ang=math.atan2(y1 - y0, x1 - x0), trail=2.6)

def sc_meet(c, u, D, b, T):
    tb, tw_, te = wt(b, 'beam'), wt(b, 'white'), wt(b, 'every')
    k = back(seg(u, 0, .5), 1.4); bob = 14 * math.sin(T * 2.2)
    fan = ease(seg(u, te - .2, te + .8))
    beam(c, 620 - 20 * fan, 760 + bob, 125 * max(k, .01), 'happy' if u > tb + .3 else 'calm', T, fan=fan, trail=3.6, sq=1 + .05 * math.sin(T * 4))
    label(c, 'BEAM', 620, 540 + bob, GOLD, seg(u, tb - .1, tb + .25), 46)
    label(c, 'a ray of sunlight', 620, 1000, CREAM, seg(u, tb + .3, tb + .65), 36)
    kw = seg(u, tw_ - .15, tw_ + .2) * (1 - seg(u, te - .2, te))
    label(c, 'looks WHITE', 300, 420, CREAM, kw, 40)
    if fan > 0:
        names = ['violet', 'blue', 'cyan', 'green', 'yellow', 'orange', 'red']
        for i, (n, col) in enumerate(zip(names, SPEC)):
            a = seg(u, te + .1 + i * .08, te + .4 + i * .08)
            y = 760 + bob + (i - 3) * (125 * .13 + 125 * .32 * fan) * .8
            text(c, n, 150, y + 12, 34, col, a, 'xbold', align='left', outline=8)
        label(c, 'EVERY COLOR', 540, 420, GOLD, seg(u, te, te + .3), 42)

def sc_mistake(c, u, D, b, T):
    tf, th, tm = wt(b, 'figures'), wt(b, 'hits'), wt(b, 'molecules')
    p = ease(seg(u, 0, th)); bx = lerp(170, 470, p) + shake(u, th, .5, 14)
    sq = 1 - .18 * math.sin(math.pi * seg(u, th, th + .35))
    mood = 'smug' if u < th else 'shock'
    beam(c, bx, 780, 100, mood, T, sq=sq, trail=2.4)
    label(c, 'one piece... easy', 330, 560, CREAM, seg(u, tf, tf + .3) * (1 - seg(u, th - .2, th)), 38)
    mols = [(700, 650, 0, 0), (860, 830, 1, 1), (680, 980, 0, 2), (900, 520, 0, 3), (960, 1080, 1, 4)]
    for i, (mx, my, kd, sd) in enumerate(mols):
        km = back(seg(u, th - .5 + i * .07, th - .1 + i * .07), 1.8)
        molecule(c, mx, my, .95 * max(km, .01), kd, T, sd, 'shock' if u > th + .2 else 'calm', clamp(km * 2))
    if u > th:
        text(c, '!', bx + 40, 610 - 8 * math.sin(T * 6), 100, RED, seg(u, th, th + .15), outline=10)
    label(c, 'AIR MOLECULES', 800, 400, (0.75, 0.78, 1.0), seg(u, tm - .15, tm + .25), 40)
    label(c, 'nitrogen + oxygen', 800, 470, CREAM, seg(u, tm + .2, tm + .5), 30)

def sc_escalate(c, u, D, b, T):
    tbl, tev, tsk, trd, tst = wt(b, 'blue'), wt(b, 'every'), wt(b, 'sky'), wt(b, 'red'), wt(b, 'straight')
    mols = [(330, 560, 0, 0), (720, 470, 1, 1), (560, 820, 0, 2), (250, 960, 1, 3), (860, 920, 0, 4)]
    ks = seg(u, tbl - .3, tbl + .2)
    for i, (mx, my, kd, sd) in enumerate(mols):
        molecule(c, mx, my, .85, kd, T, sd, 'happy' if u > tev else 'calm')
        scatter(c, mx, my, T + i * .13, ks * (.6 + .4 * seg(u, tev, tev + .5)), 8, 230 + 60 * seg(u, tev, tsk), sd, BLUE, 8)
    # red sails straight through
    kr = seg(u, trd - .2, trd + .2)
    if kr > 0:
        for j in range(3):
            ph = (T * .7 + j / 3) % 1; xx = -100 + ph * (W + 200)
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(16)
            lg = cairo.LinearGradient(xx - 260, 0, xx, 0); lg.add_color_stop_rgba(0, *REDL, 0); lg.add_color_stop_rgba(1, *REDL, .9 * kr)
            c.set_source(lg); c.move_to(xx - 260, 700 + j * 40); c.line_to(xx, 700 + j * 40); c.stroke()
            spark(c, xx, 700 + j * 40, 10, REDL, kr)
    bx = 540 + 20 * math.sin(T * 1.5)
    beam(c, bx, 690, 80, 'shock' if u < trd else 'calm', T, lose=.25 * seg(u, tbl, D), trail=3.0)
    label(c, 'BLUE: bounces everywhere', 540, 400, SKYBLUE, seg(u, tev - .2, tev + .2), 38)
    label(c, 'RED: goes straight through', 540, 1100, REDL, seg(u, tst - .2, tst + .2), 38, CREAM)

def earth(c, T, dusk):
    ex, ey = EC
    rg = cairo.RadialGradient(ex, ey, ER, ex, ey, ER + ATM)
    ac = mix(SKYBLUE, ORANGE, dusk * .7)
    rg.add_color_stop_rgba(0, *ac, .55); rg.add_color_stop_rgba(.6, *ac, .2); rg.add_color_stop_rgba(1, *ac, 0)
    c.arc(ex, ey, ER + ATM, 0, 2 * math.pi); c.set_source(rg); c.fill()
    c.arc(ex, ey, ER + ATM, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .12); c.set_line_width(3); c.set_dash([14, 14]); c.stroke(); c.set_dash([])
    g = cairo.RadialGradient(ex - 300, ey - ER, 50, ex, ey, ER)
    g.add_color_stop_rgb(0, 0.26, 0.50, 0.46); g.add_color_stop_rgb(.4, 0.14, 0.32, 0.36); g.add_color_stop_rgb(1, 0.04, 0.08, 0.12)
    c.arc(ex, ey, ER, 0, 2 * math.pi); c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.30, 0.56, 0.52); c.set_line_width(6); c.stroke()

def sc_twist(c, u, D, b, T):
    tt, ts, tm, ta, tr, ty = wt(b, 'twist'), wt(b, 'sunset'), wt(b, 'more'), wt(b, 'away'), wt(b, 'reds'), wt(b, 'you')
    dusk = ease(seg(u, ts, ts + 2.5))
    earth(c, T, dusk)
    ox, oy = 540, EC[1] - ER
    # observer pin
    c.set_source_rgba(*GOLD, 1); c.arc(ox, oy - 34, 20, 0, 2 * math.pi); c.fill()
    c.move_to(ox - 17, oy - 26); c.line_to(ox, oy); c.line_to(ox + 17, oy - 26); c.close_path(); c.fill()
    c.set_source_rgba(*INK, 1); c.arc(ox, oy - 34, 8, 0, 2 * math.pi); c.fill()
    label(c, 'YOU', ox + 100, oy - 40, GOLD, seg(u, 0, .3), 32)
    # phase 1: noon — short trip straight down
    k1 = 1 - seg(u, ts - .2, ts + .3)
    if k1 > 0:
        sun(c, ox, 470, 58, T, GOLD, k1)
        c.set_source_rgba(1, 1, .95, .5 * k1); c.set_line_width(14); c.move_to(ox, 545); c.line_to(ox, oy - 70); c.stroke()
        label(c, 'NOON: short trip', ox, 640, CREAM, seg(u, .2, .6) * k1, 38)
        c.set_source_rgba(*CREAM, .7 * k1); c.set_line_width(5); c.set_dash([10, 10])
        c.move_to(ox + 200, oy - ATM); c.line_to(ox + 200, oy); c.stroke(); c.set_dash([])
        text(c, 'thin', ox + 260, oy - ATM / 2, 34, CREAM, k1 * seg(u, .4, .8), 'xbold', align='left')
    # phase 2: sunset — long trip through the air, blue stripped away
    k2 = seg(u, ts - .2, ts + .3)
    if k2 > 0:
        sx, sy = 110, 960
        sun(c, sx, sy, 58, T, mix(GOLD, ORANGE, dusk), k2)
        p = ease(seg(u, ts + .2, ty - .1))
        path = lambda q: (lerp(sx + 60, ox - 60, q), lerp(sy + 10, oy - 60, q) - 80 * math.sin(math.pi * q))
        c.set_line_width(6); c.set_dash([16, 14]); c.set_source_rgba(1, .9, .8, .45 * k2)
        c.new_path()
        for i in range(41): c.line_to(*path(i / 40))
        c.stroke(); c.set_dash([])
        for i in range(10):
            q = (i + .5) / 10
            if p > q: scatter(c, *path(q), T + i * .3, .9 * seg(p, q, q + .1) * (1 - .4 * seg(u, ty, D)), 6, 170, i, BLUE, 7)
        bx, by = path(p); bx2, by2 = path(min(1, p + .02))
        beam(c, bx, by, 64, 'worried' if u < tr else 'calm', T, lose=ease(seg(u, ts + .6, tr + .2)), ang=math.atan2(by2 - by, bx2 - bx), trail=2.8, a=k2)
        label(c, 'SUNSET: long trip', 400, 470, ORANGE, seg(u, tm - .2, tm + .2), 40, INK)
        label(c, 'blue scattered away', 400, 545, SKYBLUE, seg(u, ta - .2, ta + .2), 34)
        label(c, 'reds + oranges reach you', 560, 800, ORANGE, seg(u, tr - .1, tr + .3), 36, INK)
    label(c, 'TWIST', 540, 300, RED, seg(u, tt - .1, tt + .2) * (1 - seg(u, ts, ts + .3)), 44, CREAM)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 600); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 540); g.add_color_stop_rgba(0, *SKYBLUE, .28 * clamp(k)); g.add_color_stop_rgba(1, *SKYBLUE, 0)
    c.set_source(g); c.arc(0, 0, 540, 0, 2 * math.pi); c.fill()
    card(c, -470, -250, 940, 520, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'RAYLEIGH', 0, -60, 140, GOLD, clamp(k * 2), spacing=4)
    text(c, 'SCATTERING', 0, 50, 98, SKYBLUE, clamp(k * 2), spacing=3)
    text(c, 'shorter wavelengths scatter more', 0, 130, 40, (0.80, 0.85, 0.93), seg(u, .5, .9), 'semi')
    text(c, 'blue ≈ 6× more than red', 0, 200, 46, CREAM, seg(u, .9, 1.3), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 500 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 600 + math.sin(ang) * rr * .62, 5, SPEC[i % 7], a)
    m = back(seg(u, .3, .8))
    beam(c, 540, 1030 - 20 * abs(math.sin(T * 3.5)), 70 * max(m, .01), 'happy', T, a=clamp(m), trail=2.6, fan=.3)

def sc_example(c, u, D, b, T):
    tv, tsl, tl, te = wt(b, 'violet'), wt(b, 'sunlight'), wt(b, 'less'), wt(b, 'eyes')
    k = back(seg(u, 0, .45), 1.4)
    card(c, 90, 330, 900, 820, clamp(k * 1.5), CARD, light(CARD, .25))
    text(c, 'HOW MUCH EACH COLOR SCATTERS', W / 2, 400, 34, (0.80, 0.85, 0.93), clamp(k * 1.5), 'xbold', spacing=1)
    lams = [400, 450, 500, 550, 600, 650, 700]
    base = 1040
    for i, (lam, col) in enumerate(zip(lams, SPEC)):
        hgt = 520 * (400 / lam) ** 4
        g_ = eout(seg(u, .2 + i * .08, .9 + i * .08)); x = 170 + i * 115; hh = hgt * g_
        hi = 1 + .06 * math.sin(math.pi * seg(u, tv, tv + .5)) if i == 0 else 1
        rrect(c, x - 40, base - hh * hi, 80, hh * hi + 1, 18)
        lg = cairo.LinearGradient(0, base - hh, 0, base); lg.add_color_stop_rgb(0, *light(col, .25)); lg.add_color_stop_rgb(1, *tint(col, .6))
        c.set_source(lg); c.fill()
        text(c, f'{lam}', x, base + 48, 30, CREAM, clamp(k) * .8, 'semi')
    text(c, 'wavelength (nm)', W / 2, base + 92, 30, (0.70, 0.75, 0.85), clamp(k) * .8, 'med')
    label(c, 'VIOLET: most of all', 380, 500, VIOLET, seg(u, tv - .1, tv + .3) * (1 - seg(u, tsl - .3, tsl)), 38, CREAM)
    # reasons we still see blue
    ka = seg(u, tsl - .2, tsl + .2); kb = seg(u, te - .2, te + .2)
    label(c, 'sunlight has less violet', 650, 520, CREAM, ka, 34)
    if kb > 0:
        c.save(); c.translate(345, 640); c.scale(kb * .75, kb * .75)
        c.move_to(-70, 0); c.curve_to(-30, -45, 30, -45, 70, 0); c.curve_to(30, 45, -30, 45, -70, 0); c.close_path()
        c.set_source_rgb(*CREAM); c.fill_preserve(); c.set_source_rgb(*tint(CREAM, .5)); c.set_line_width(5); c.stroke()
        sphere(c, 0, 0, 26, BLUE, tint(BLUE, .5)); c.set_source_rgb(*INK); c.arc(0, 0, 11, 0, 2 * math.pi); c.fill()
        c.restore()
    label(c, 'eyes: less sensitive to violet', 680, 640, CREAM, kb, 32)
    kw = seg(u, te + 1.0, te + 1.4)
    label(c, 'so we see BLUE', 690, 760, SKYBLUE, kw, 40)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 350, 900, 790, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 350, 38, GOLD, INK, clamp(k * 1.5))
    rows = [('Shorter wavelength', 'scatters more', wt(b, 'shorter')),
            ('Daytime', 'scattered blue = blue sky', wt(b, 'blue')),
            ('Sunset', 'long path = red sky', wt(b, 'red'))]
    for i, (n, s, t_) in enumerate(rows):
        a = seg(u, t_ - .35, t_ + .05); y = 560 + i * 225; x0 = -40 * (1 - eout(a))
        rrect(c, 140 + x0, y - 80, 160, 160, 30)
        if i == 0:
            c.set_source_rgba(*CARD, a); c.fill()
            c.set_source_rgba(*BLUE, a); c.set_line_width(7); c.new_path()
            for q in range(61): xx = 155 + x0 + q * 2.2; c.line_to(xx, y + 34 * math.sin(q * .42 - T * 4))
            c.stroke()
        else:
            g = cairo.LinearGradient(0, y - 80, 0, y + 80)
            g.add_color_stop_rgba(0, *(DAY_T if i == 1 else DUSK_T), a); g.add_color_stop_rgba(1, *(DAY_B if i == 1 else DUSK_B), a)
            c.set_source(g); c.fill()
            sun(c, 220 + x0, y - 20 if i == 1 else y + 40, 22, T, GOLD if i == 1 else ORANGE, a)
        text(c, n, 340 + x0, y - 6, 52, GOLD, a, 'black', align='left')
        text(c, s, 340 + x0, y + 50, 38, CREAM, a, 'semi', align='left')
    c.restore()

def sc_callback(c, u, D, b, T):
    to, tbl, ta = wt(b, 'overhead'), wt(b, 'beams'), wt(b, 'across')
    k = back(seg(u, 0, .5), 1.3)
    sun(c, 860, 470, 60, T)
    for i, (mx, my, kd) in enumerate(((240, 520, 0), (520, 430, 1), (720, 700, 0), (330, 820, 1), (900, 900, 0))):
        molecule(c, mx, my, .6, kd, T, i, 'happy', clamp(k))
        scatter(c, mx, my, T + i * .2, clamp(k) * .9, 7, 200, i, BLUE, 7)
    bob = 12 * math.sin(T * 2.4)
    beam(c, 560, 1010 + bob, 80 * max(k, .01), 'happy', T, lose=.1, trail=2.6, look=-.3)
    label(c, "that's Beam's blue", 540, 330, SKYBLUE, seg(u, tbl - .1, tbl + .3), 40)
    label(c, 'scattered sunlight', 540, 1120, CREAM, seg(u, ta - .1, ta + .3), 34)

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    plane(c, W / 2 + 20 * math.sin(T * 2), 440 - 10 * math.sin(T * 3), k * 1.05)
    text(c, 'Send this', W / 2, 700, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, "to someone who's always wondered", W / 2, 780, 44, CREAM, seg(u, .25, .6) * .9, 'semi')
    text(c, 'why the sky is blue', W / 2, 840, 52, SKYBLUE, seg(u, .35, .7), 'xbold')
    m = back(seg(u, .3, .8))
    beam(c, 430, 1040 - 26 * abs(math.sin(T * 3.5)), 72 * max(m, .01), 'happy', T, a=clamp(m), trail=2.4)
    molecule(c, 760, 1050 - 14 * abs(math.sin(T * 3.5 + 1.2)), .9 * max(m, .01), 1, T, 2, 'happy', clamp(m))

SCENES = {'hook': sc_hook, 'meet': sc_meet, 'mistake': sc_mistake, 'escalate': sc_escalate, 'twist': sc_twist,
          'title': sc_title, 'example': sc_example, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .15, 'mistake': .3, 'escalate': .3, 'twist': .5, 'title': .3, 'example': .4, 'rule': .5, 'callback': .3, 'cta': 1.0}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
GLOW = {'hook': SKYBLUE, 'meet': GOLD, 'mistake': N_C, 'escalate': BLUE, 'twist': ORANGE, 'title': SKYBLUE, 'example': VIOLET, 'rule': GOLD, 'callback': SKYBLUE, 'cta': SKYBLUE}
REHOOK = {'meet': 0.0, 'mistake': 1.0, 'escalate': 0.0, 'twist': 0.0, 'title': 0.0, 'example': 0.0, 'rule': 0.0, 'callback': 0.0}

def SKYF(b, u):
    i = b['id']
    if i == 'hook': return dict(day=.15 + .55 * ease(seg(u, .2, 2.6)))
    if i == 'escalate': return dict(day=.1 + .65 * ease(seg(u, wt(b, 'every'), b['D'])))
    if i == 'twist':
        dk = ease(seg(u, wt(b, 'sunset'), wt(b, 'sunset') + 2.5)); return dict(day=.55 * (1 - dk), dusk=dk, hills=False)
    if i == 'example': return dict(day=.2)
    if i == 'callback': return dict(day=1.)
    if i == 'cta': return dict(day=.6)
    return {}
# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'sky', 'blue', 'white', 'sunlight', 'beam', 'color', 'air', 'molecules', 'red', 'straight', 'every', 'twist', 'sunset', 'more', 'scattered', 'reds', 'oranges', 'violet', 'eyes', 'less', 'wavelength', 'scattering', 'exam', 'overhead', 'piece', 'direction', 'away'}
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
