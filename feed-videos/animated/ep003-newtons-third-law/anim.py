"""Episode 003 — Newton's third law (format C, quiz / pause-and-predict). Polished motion-graphics look, drawn with Cairo.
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
        c.move_to(-24, -17); c.line_to(-9, -13); c.stroke(); c.move_to(9, -13); c.line_to(24, -17); c.stroke()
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

# ================================================================ EPISODE 003 — Newton's third law (format C, quiz)
ICE = BENCH
BIG_C, BIG_D = (0.95, 0.50, 0.42), (0.58, 0.20, 0.18)       # big skater: coral
TINY_C, TINY_D = (0.45, 0.80, 0.86), (0.13, 0.42, 0.50)     # tiny skater: icy teal
ICE_HI = (0.62, 0.78, 0.90)
BIG_R, TINY_R = 165, 64
BIG_X0, TINY_X0 = 705, 420

RNG2 = np.random.default_rng(23)
SCRATCH = [(RNG2.uniform(-200, W + 200), RNG2.uniform(ICE + 30, H - 200), RNG2.uniform(120, 420), RNG2.uniform(-.25, .25)) for _ in range(22)]
LIGHTS = [(RNG2.uniform(0, W), RNG2.uniform(180, 520), RNG2.uniform(.4, 1)) for _ in range(18)]

def background(c, T, glow=TEAL):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(.55, *BG1); g.add_color_stop_rgb(1, *BG0)
    c.set_source(g); c.paint()
    gl = cairo.RadialGradient(540, 720, 40, 540, 720, 780); gl.add_color_stop_rgba(0, *glow, .17); gl.add_color_stop_rgba(1, *glow, 0)
    c.set_source(gl); c.paint()
    # far layer: arena lights (blurred, slow parallax)
    for x, y, d in LIGHTS:
        xx = (x + T * 6 * d) % (W + 200) - 100
        rg = cairo.RadialGradient(xx, y, 0, xx, y, 70 * d); rg.add_color_stop_rgba(0, *light(GOLD, .4), .16 * d); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(xx, y, 70 * d, 0, 2 * math.pi); c.fill()
    # mid layer: distant bleachers / rink boards silhouette
    c.save(); c.translate(-(T * 10) % 160, 0)
    for i in range(10):
        x = i * 160
        c.move_to(x, ICE - 150); c.line_to(x + 160, ICE - 150); c.line_to(x + 160, ICE - 20); c.line_to(x, ICE - 20); c.close_path()
    g = cairo.LinearGradient(0, ICE - 150, 0, ICE - 20); g.add_color_stop_rgba(0, 0.16, 0.21, 0.31, .55); g.add_color_stop_rgba(1, 0.10, 0.13, 0.20, .85)
    c.set_source(g); c.fill()
    c.set_source_rgba(1, 1, 1, .06); c.set_line_width(2)
    for i in range(11): c.move_to(i * 160, ICE - 150); c.line_to(i * 160, ICE - 20)
    c.stroke(); c.restore()
    c.rectangle(0, ICE - 158, W, 10); c.set_source_rgba(*RED, .35); c.fill()        # rink rail stripe
    # bokeh foreground sparkle
    for x, y, r, ci, d in BOKEH[:14]:
        xx = (x + T * 18 * d) % (W + 240) - 120; yy = y * .6 + 120 + math.sin(T * .5 + x) * 10 * d
        rg = cairo.RadialGradient(xx, yy, 0, xx, yy, r * d)
        rg.add_color_stop_rgba(0, *BCOL[ci], .08 * d); rg.add_color_stop_rgba(1, *BCOL[ci], 0)
        c.set_source(rg); c.arc(xx, yy, r * d, 0, 2 * math.pi); c.fill()
    # ice sheet
    g = cairo.LinearGradient(0, ICE - 20, 0, H)
    g.add_color_stop_rgb(0, 0.42, 0.55, 0.68); g.add_color_stop_rgb(.04, 0.26, 0.36, 0.48); g.add_color_stop_rgb(.3, 0.12, 0.17, 0.25); g.add_color_stop_rgb(1, 0.04, 0.05, 0.08)
    c.rectangle(0, ICE - 20, W, H); c.set_source(g); c.fill()
    c.rectangle(0, ICE - 20, W, 4); c.set_source_rgba(1, 1, 1, .28); c.fill()
    # skate scratches (parallax, faster than the far layer)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for x, y, L, ang in SCRATCH:
        xx = (x + T * 30) % (W + 600) - 300; k = (y - ICE) / (H - ICE)
        c.set_source_rgba(1, 1, 1, .07 * (1 - k)); c.set_line_width(2 + 2 * (1 - k))
        c.move_to(xx, y); c.curve_to(xx + L * .3, y - 20 * ang * 10, xx + L * .7, y + 10 * ang * 10, xx + L, y + ang * 40); c.stroke()
    c.restore()
    r = cairo.LinearGradient(0, ICE, 0, ICE + 220); r.add_color_stop_rgba(0, *glow, .14); r.add_color_stop_rgba(1, *glow, 0)
    c.rectangle(0, ICE, W, 220); c.set_source(r); c.fill()

# ---------------------------------------------------------------- characters: chunky skater blobs
def blob(c, x, r, col, dark, mood='calm', T=0, seed=0, sq=1., arm=0., dirn=1, a=1., lean=0., look=0., hop=0.):
    """x = centre, stands on the ice. arm 0..1 = reach toward dirn. sq>1 = squash."""
    base = ICE - hop
    contact(c, x, ICE + 4, r * 2.3 * (1 - .3 * clamp(hop / 120)), .55 * a)
    # reflection on ice
    c.save(); c.translate(x, ICE + 2); c.scale(1, -.35)
    rg = cairo.RadialGradient(0, r * .9, 0, 0, r * .9, r * 1.1); rg.add_color_stop_rgba(0, *col, .16 * a); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.arc(0, r * .9, r * 1.1, 0, 2 * math.pi); c.fill(); c.restore()
    c.save(); c.translate(x, base); c.rotate(lean); c.scale(sq, 1 / sq)
    ry = r * .92; cy = -ry - r * .16
    # skates
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for sx in (-r * .38, r * .38):
        c.set_source_rgba(*tint(dark, .7), a); rrect(c, sx - r * .2, -r * .2, r * .4, r * .14, r * .06); c.fill()
        c.set_source_rgba(0.85, 0.9, 0.95, a); c.set_line_width(max(3, r * .045))
        c.move_to(sx - r * .24, -r * .03); c.line_to(sx + r * .26, -r * .03); c.curve_to(sx + r * .32, -r * .03, sx + r * .32, -r * .09, sx + r * .27, -r * .1); c.stroke()
    # arm (behind body when not reaching)
    def arm_shape():
        reach = r * (.55 + .55 * arm)
        ax0 = dirn * r * .7; ay = cy + r * .12
        ax1 = ax0 + dirn * reach * .8; ay1 = ay - r * .08 * arm
        c.set_line_width(r * .26); c.set_source_rgba(*tint(dark, .85), a); c.move_to(ax0, ay); c.line_to(ax1, ay1); c.stroke()
        c.set_line_width(r * .17); c.set_source_rgba(*col, a); c.move_to(ax0, ay); c.line_to(ax1, ay1); c.stroke()
        c.set_source_rgba(*light(col, .25), a); c.arc(ax1, ay1, r * .14, 0, 2 * math.pi); c.fill_preserve()
        c.set_source_rgba(*tint(dark, .85), a); c.set_line_width(max(3, r * .035)); c.stroke()
    if arm > 0: arm_shape()
    # body
    c.save(); c.translate(0, cy); c.scale(1, ry / r)
    g = cairo.RadialGradient(-r * .35, -r * .45, r * .05, 0, 0, r * 1.08)
    g.add_color_stop_rgb(0, *light(col, .5)); g.add_color_stop_rgb(.4, *col); g.add_color_stop_rgb(1, *mix(col, dark, .8))
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(g); c.save(); c.clip_preserve(); c.paint_with_alpha(a)
    bl = cairo.LinearGradient(0, r * .2, 0, r); bl.add_color_stop_rgba(0, *dark, 0); bl.add_color_stop_rgba(1, *dark, .35 * a)
    c.set_source(bl); c.paint(); c.restore()
    c.set_source_rgba(*tint(dark, .85), a); c.set_line_width(max(5, min(7, r * .05)) / (ry / r) * .9); c.stroke()
    c.set_source_rgba(1, 1, 1, .2 * a); c.set_line_width(r * .06); c.arc(0, 0, r * .86, 3.6, 4.6); c.stroke()
    c.save(); c.translate(-r * .38, -r * .5); c.rotate(-.6); c.scale(1, .55)
    c.set_source_rgba(1, 1, 1, .6 * a); c.arc(0, 0, r * .17, 0, 2 * math.pi); c.fill(); c.restore()
    c.restore()
    # scarf stripe for character
    c.restore()
    fs = r / 52
    face(c, x + dirn * r * .12 + math.sin(lean) * r, base - (ry + r * .16) * (1 / sq) - r * .02, fs, mood, T, seed, look, a)

def tiny(c, x, mood='calm', T=0, sq=1., arm=0., lean=0., look=.6, hop=0., a=1.):
    blob(c, x, TINY_R, TINY_C, TINY_D, mood, T, 3, sq, arm, 1, a, lean, look, hop)

def big(c, x, mood='calm', T=0, sq=1., arm=0., lean=0., look=-.6, hop=0., a=1.):
    blob(c, x, BIG_R, BIG_C, BIG_D, mood, T, 9, sq, arm, -1, a, lean, look, hop)

def breathe(T, k=1.): return 1 + .025 * k * math.sin(T * 2.6)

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

OPTS = [('A', 'the big one'), ('B', 'the tiny one'), ('C', "it's the same")]
def opt_card(c, i, x, y, w, k, state='none', T=0, sc=1.):
    if k <= 0: return
    letter, lab = OPTS[i]; h = 118
    shake = math.sin(T * 60) * 7 if state == 'wrong' else 0
    c.save(); c.translate(x + w / 2 + shake + 60 * (1 - eout(k)), y + h / 2); c.scale(sc * (.85 + .15 * back(k)), sc * (.85 + .15 * back(k))); c.translate(-w / 2, -h / 2)
    edge = GOLD if state == 'right' else (RED if state == 'wrong' else None)
    if state == 'right':
        gl = cairo.RadialGradient(w / 2, h / 2, 10, w / 2, h / 2, w * .7); gl.add_color_stop_rgba(0, *GOLD, .35); gl.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(gl); c.rectangle(-200, -200, w + 400, h + 400); c.fill()
    card(c, 0, 0, w, h, clamp(k * 2) * (.45 if state == 'dim' else 1), CARD, edge, r=30)
    al = clamp(k * 2) * (.45 if state in ('dim', 'wrong') else 1)
    cc = {'A': BIG_C, 'B': TINY_C, 'C': GOLD}[letter]
    c.arc(70, h / 2, 40, 0, 2 * math.pi); c.set_source_rgba(*cc, al); c.fill()
    text(c, letter, 70, h / 2 + 18, 50, INK, al)
    text(c, lab, 135, h / 2 + 19, 52, CREAM, al, 'xbold', align='left')
    if state == 'right': check(c, w - 60, h / 2, 1.3, GOLD, al)
    if state == 'wrong': cross(c, w - 60, h / 2, 1.1, RED, clamp(k * 2))
    c.restore()

def label(c, s, x, y, col, k, size=36):
    pill(c, s, x, y, size, col, INK, clamp(k * 2), .7 + .3 * back(k))

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    k = eout(seg(u, 0, .55))
    tx = lerp(150, TINY_X0, back(seg(u, 0, .7), 1.3)); bx = lerp(960, BIG_X0, back(seg(u, 0, .8), 1.2))
    land = seg(u, .7, 1.0); sqk = 1 + .12 * math.sin(math.pi * land)
    pill(c, "NEWTON'S 3RD LAW", W / 2, 330, 42, TEAL, CREAM, 1, .8 + .2 * back(seg(u, 0, .4)))
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'Who feels the', W / 2, 500, 88, CREAM, 1, outline=12, sc=sc)
    text(c, 'bigger force?', W / 2, 610, 104, GOLD, 1, outline=12, sc=sc * (1 + .03 * math.sin(T * 5)))
    tiny(c, tx, 'calm', T, sqk * breathe(T), lean=-.25 * (1 - seg(u, 0, .8)))
    big(c, bx, 'smug', T, sqk * breathe(T, .7), lean=.15 * (1 - seg(u, .05, .9)))
    if u > 1.2:
        a = seg(u, 1.2, 1.5)
        text(c, '?', TINY_X0, 880 - 12 * math.sin(T * 4), 80, GOLD, a, outline=10)
        text(c, '?', BIG_X0 + 175, 790 - 12 * math.sin(T * 4 + 1), 80, GOLD, a, outline=10)

def sc_setup(c, u, D, b, T):
    tb, tt, ti, th, ts = wt(b, 'big'), wt(b, 'tiny'), wt(b, 'slippery'), wt(b, 'hands'), wt(b, 'shove')
    arm = eout(seg(u, th - .2, th + .5)); ant = seg(u, ts - .1, ts + .3)
    tiny(c, TINY_X0 - 10 * ant, 'calm' if u < ts else 'worried', T, breathe(T) * (1 + .08 * ant), arm=arm, lean=-.08 * ant)
    big(c, BIG_X0 + 6 * ant, 'smug', T, breathe(T, .7) * (1 + .05 * ant), arm=arm, lean=.04 * ant)
    label(c, 'BIG', BIG_X0, 600, BIG_C, seg(u, tb - .1, tb + .25), 40)
    label(c, 'TINY', TINY_X0, 880, TINY_C, seg(u, tt - .1, tt + .25), 36)
    k = seg(u, ti - .15, ti + .3)
    if k > 0:
        pill(c, 'FRICTIONLESS ICE', W / 2, 360, 40, ICE_HI, INK, clamp(k * 2), .7 + .3 * back(k))
        for i in range(6):     # sparkles across the ice
            ph = (T * .9 + i * .37) % 1; xx = 120 + i * 170; yy = ICE + 40 + (i % 2) * 50
            s_ = math.sin(math.pi * ph) * k * 14
            c.set_source_rgba(1, 1, 1, .8 * k * math.sin(math.pi * ph)); c.move_to(xx - s_, yy); c.line_to(xx, yy - s_ * .3); c.line_to(xx + s_, yy); c.line_to(xx, yy + s_ * .3); c.close_path(); c.fill()
            c.move_to(xx, yy - s_); c.line_to(xx + s_ * .3, yy); c.line_to(xx, yy + s_); c.line_to(xx - s_ * .3, yy); c.close_path(); c.fill()
    if u > ts:
        text(c, 'SHOVE!', W / 2, 700, 96, GOLD, seg(u, ts, ts + .15) * (1 - seg(u, ts + .9, ts + 1.2)), outline=12, sc=.7 + .3 * back(seg(u, ts, ts + .3), 2.5))

def quiz_cards(c, u, T, ks, states=('none', 'none', 'none'), x=110, w=600, y0=300, gap=148, sc=1.):
    for i in range(3): opt_card(c, i, x, y0 + i * gap, w, ks[i], states[i], T, sc)

def contact_pose(c, T, moodt='worried', moodb='smug', wob=1.):
    w_ = math.sin(T * 14) * 3 * wob
    tiny(c, TINY_X0 + w_, moodt, T, breathe(T) * 1.03, arm=1, lean=-.05)
    big(c, BIG_X0 + w_ * .3, moodb, T, breathe(T, .7) * 1.02, arm=1, lean=.03)

def sc_options(c, u, D, b, T):
    contact_pose(c, T)
    pill(c, 'PAUSE & PICK', W / 2, 225 + 40, 36, GOLD, INK, seg(u, 0, .25), .8 + .2 * back(seg(u, 0, .4)))
    tA, tB, tC = wt(b, 'a'), wt(b, 'b'), wt(b, 'c')
    quiz_cards(c, u, T, [seg(u, tA - .25, tA + .2), seg(u, tB - .25, tB + .2), seg(u, tC - .25, tC + .2)], x=140, w=800, y0=330)

def sc_count(c, u, D, b, T):
    contact_pose(c, T)
    quiz_cards(c, u, T, [1, 1, 1], x=90, w=640, y0=330)
    # countdown ring
    t0 = 1.0; s = u - t0
    cx, cy, R = 885, 478, 112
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
    if s < 3.0:
        text(c, str(n), 0, 38, 110, CREAM, 1, sc=1 + .25 * (1 - eout(seg(ph, 0, .25))))
    else:
        text(c, 'GO', 0, 30, 76, GOLD, 1, sc=.8 + .2 * back(seg(s, 3, 3.3)))
    c.restore()
    text(c, 'think...', cx, cy + R + 60, 40, (0.75, 0.8, 0.9), seg(u, t0, t0 + .3) * (1 - seg(s, 2.9, 3.1)), 'semi')

def push_pos(s):
    """positions after the shove (s seconds); tiny gets ~5x the speed of big"""
    if s <= 0: return TINY_X0, BIG_X0
    e = 1 - math.exp(-s / .8)
    return TINY_X0 - 300 * e, BIG_X0 + 60 * e

def sc_push(c, u, D, b, T):
    ts = wt(b, 'shove'); s = u - ts
    tx, bx = push_pos(s)
    arm = 1 - eout(seg(s, .1, .6)) if s > 0 else 1
    sq_t = 1 + .18 * math.sin(math.pi * seg(s, 0, .35)); sq_b = 1 + .05 * math.sin(math.pi * seg(s, 0, .35))
    # speed lines behind tiny
    if s > 0:
        v = math.exp(-s / .8)
        for i in range(5):
            yy = ICE - 40 - i * 26; L = 140 * v * (1 + .3 * math.sin(i * 2.1))
            c.set_source_rgba(1, 1, 1, .45 * v); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(tx + 70, yy); c.line_to(tx + 70 + L, yy); c.stroke()
        # impact burst
        f = 1 - seg(s, 0, .4)
        if f > 0:
            mx = (TINY_X0 + BIG_X0) / 2 - 40; my = ICE - 120
            g = cairo.RadialGradient(mx, my, 0, mx, my, 200); g.add_color_stop_rgba(0, *GOLD, .7 * f); g.add_color_stop_rgba(1, *GOLD, 0)
            c.set_source(g); c.arc(mx, my, 200, 0, 2 * math.pi); c.fill()
            for q in range(10):
                ang = q * math.pi / 5; rr = 60 + 160 * (1 - f)
                c.set_source_rgba(*GOLD, f); c.arc(mx + math.cos(ang) * rr, my + math.sin(ang) * rr, 8, 0, 2 * math.pi); c.fill()
    tiny(c, tx, 'shock' if s > 0 else 'worried', T, breathe(T) * sq_t, arm=arm if s < .6 else 0, lean=-.25 * math.exp(-max(s, 0) / .5) if s > 0 else 0)
    big(c, bx, 'calm' if s > 0 else 'smug', T, breathe(T, .7) * sq_b, arm=arm if s < .6 else 0, lean=.06 * math.exp(-max(s, 0) / .6) if s > 0 else 0)
    tf, tb = wt(b, 'flying'), wt(b, 'barely')
    label(c, 'ZOOM!', 250, 820, TINY_C, seg(u, tf - .1, tf + .2) * (1 - seg(u, tf + 1.4, tf + 1.7)), 40)
    label(c, 'barely moves', min(bx, 800), 620, BIG_C, seg(u, tb - .1, tb + .2), 38)
    tm, tr = wt(b, 'felt'), wt(b, 'right')
    k = seg(u, tm - .2, tm + .2)
    if k > 0:
        c.save(); c.translate(W / 2, 390); c.rotate(-.04 + .015 * math.sin(T * 1.5)); c.scale(.8 + .2 * back(k), .8 + .2 * back(k))
        soft_shadow(c, -330, -80, 660, 160, 16, a=.6)
        g = cairo.LinearGradient(0, -80, 0, 80); g.add_color_stop_rgb(0, 1.0, 0.88, 0.45); g.add_color_stop_rgb(1, 0.95, 0.76, 0.30)
        rrect(c, -330, -80, 660, 160, 16); c.set_source(g); c.fill()
        c.rectangle(-70, -96, 140, 34); c.set_source_rgba(1, 1, 1, .35); c.fill()
        text(c, 'so tiny felt more?', 0, 22, 62, INK, 1)
        c.restore()
    if u > tr:
        text(c, '?', 940, 330 - 10 * math.sin(T * 5), 120, GOLD, seg(u, tr, tr + .2), outline=12, sc=1 + .1 * math.sin(T * 6))

def sc_twist(c, u, D, b, T):
    # rewind to the moment of contact, then freeze
    rw = eout(seg(u, 0, .6)); tx0, bx0 = push_pos(3)
    tx, bx = lerp(tx0, TINY_X0, rw), lerp(bx0, BIG_X0, rw)
    if u < .6:      # rewind scanlines
        for i in range(0, H, 12):
            c.set_source_rgba(1, 1, 1, .03); c.rectangle(0, i + (T * 900) % 12, W, 3); c.fill()
        text(c, '◀◀ REPLAY', W / 2, 300, 40, CREAM, .8, 'xbold') if False else pill(c, 'REWIND', W / 2, 300, 36, CREAM, INK, .9)
    arm = rw
    tiny(c, tx, 'shock' if u < 1.2 else 'happy', T, breathe(T), arm=arm, lean=0)
    big(c, bx, 'shock' if u < 1.2 else 'happy', T, breathe(T, .7), arm=arm, lean=0)
    tn, tC, te, to = wt(b, 'nope'), wt(b, 'c'), wt(b, 'equal'), wt(b, 'opposite')
    # options (compact) — A, B wrong, C right
    ks = seg(u, tn - .1, tn + .2)
    states = ['wrong' if u < tC else 'dim', 'wrong' if u < tC else 'dim', 'right' if u >= tC else 'none']
    if ks > 0:
        quiz_cards(c, u, T, [ks, ks, ks], states, x=170, w=740, y0=262, gap=116, sc=.8)
    if tn < u < tn + .5:
        c.set_source_rgba(*RED, .16 * (1 - seg(u, tn, tn + .5))); c.paint()
    # equal, opposite force arrows at the hands
    mx = (TINY_X0 + BIG_X0) / 2 - 40; y = 700
    ka = eout(seg(u, te - .35, te + .4))
    farrow(c, mx - 10, y, mx - 230, TINY_C, clamp(ka * 3), prog=ka)
    farrow(c, mx + 10, y, mx + 230, BIG_C, clamp(ka * 3), prog=ka)
    if ka > 0:
        text(c, 'on tiny', mx - 130, y + 62, 34, TINY_C, ka, 'xbold')
        text(c, 'on big', mx + 130, y + 62, 34, BIG_C, ka, 'xbold')
    label(c, 'EQUAL', mx - 120, y - 68, GOLD, seg(u, te - .1, te + .25), 34)
    label(c, 'OPPOSITE', mx + 140, y - 68, GOLD, seg(u, to - .1, to + .25), 34)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 545); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 520); g.add_color_stop_rgba(0, *GOLD, .28 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 520, 0, 2 * math.pi); c.fill()
    card(c, -440, -230, 880, 460, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "NEWTON'S", 0, -70, 110, CREAM, clamp(k * 2), spacing=2)
    text(c, 'THIRD LAW', 0, 60, 124, GOLD, clamp(k * 2), spacing=2)
    text(c, 'forces come in equal, opposite pairs', 0, 150, 38, (0.78, 0.83, 0.92), seg(u, .3, .7), 'semi')
    c.restore()
    for i in range(14):      # sparkles
        ang = i * 2 * math.pi / 14 + T * .4; rr = 470 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        xx, yy = W / 2 + math.cos(ang) * rr * .9, 545 + math.sin(ang) * rr * .5
        c.set_source_rgba(*GOLD, a); c.arc(xx, yy, 6, 0, 2 * math.pi); c.fill()
    tiny(c, TINY_X0 - 40, 'happy', T, breathe(T, 2), hop=40 * abs(math.sin(T * 4)))
    big(c, BIG_X0 + 40, 'happy', T, breathe(T, 2), hop=14 * abs(math.sin(T * 4 + 1)))

def sc_why(c, u, D, b, T):
    k = eout(seg(u, 0, .4))
    card(c, 170, 290 - 40 * (1 - k), 740, 230, k, CARD, GOLD)
    if k > 0:
        text(c, 'a  =  F ÷ m', W / 2, 410 - 40 * (1 - k), 92, CREAM, k)
        text(c, 'acceleration = force ÷ mass', W / 2, 470 - 40 * (1 - k), 32, (0.72, 0.78, 0.88), k, 'semi')
    ts, tl, tm = wt(b, 'same'), wt(b, 'less'), wt(b, 'more')
    tx, bx = 300, 760
    tiny(c, tx, 'happy' if u > tm else 'calm', T, breathe(T), look=-.6)
    big(c, bx, 'calm', T, breathe(T, .7), look=.6)
    kf = eout(seg(u, ts - .3, ts + .4))
    farrow(c, tx + 10, 700, tx - 170, CREAM, clamp(kf * 3), 16, kf); farrow(c, bx - 10, 700, bx + 170, CREAM, clamp(kf * 3), 16, kf)
    if kf > 0:
        text(c, 'F', tx - 80, 670, 46, CREAM, kf); text(c, 'F', bx + 80, 670, 46, CREAM, kf)
    label(c, 'same F', W / 2, 680, CREAM, seg(u, ts - .1, ts + .25), 32)
    label(c, 'less m', tx, 860, TINY_C, seg(u, tl - .1, tl + .25), 32)
    ka = eout(seg(u, tm - .3, tm + .6))
    farrow(c, tx - 20, 600, tx - 20 - 170 * ka, GOLD, clamp(ka * 3), 18, 1)
    farrow(c, bx + 20, 600, bx + 20 + 50 * ka, GOLD, clamp(ka * 3), 18, 1)
    if ka > 0:
        text(c, 'big a', tx - 100, 560, 38, GOLD, ka, 'xbold'); text(c, 'small a', bx + 40, 560, 38, GOLD, ka, 'xbold')

ROCK_X = 540
def rocket(c, x, y, s, T, mood='happy'):
    c.save(); c.translate(x, y); c.scale(s, s)
    soft_shadow(c, -90, -200, 180, 380, 80, a=.4)
    # fins
    for d in (-1, 1):
        c.move_to(d * 80, 60); c.curve_to(d * 150, 110, d * 150, 170, d * 140, 200); c.line_to(d * 70, 150); c.close_path()
        g = cairo.LinearGradient(0, 60, 0, 200); g.add_color_stop_rgb(0, *light(RED, .2)); g.add_color_stop_rgb(1, *tint(RED, .6))
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(RED, .45)); c.set_line_width(6); c.stroke()
    # body
    c.move_to(0, -230); c.curve_to(95, -150, 100, 0, 85, 160); c.line_to(-85, 160); c.curve_to(-100, 0, -95, -150, 0, -230); c.close_path()
    g = cairo.LinearGradient(-95, 0, 95, 0); g.add_color_stop_rgb(0, *light(CREAM, .2)); g.add_color_stop_rgb(.45, *CREAM); g.add_color_stop_rgb(1, 0.62, 0.64, 0.72)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.42, 0.45, 0.55); c.set_line_width(7); c.stroke()
    c.move_to(-55, -165); c.curve_to(-30, -200, 30, -200, 55, -165); c.set_source_rgba(*RED, 1); c.set_line_width(22); c.stroke()
    # nozzle
    rrect(c, -60, 150, 120, 40, 12); c.set_source_rgb(0.35, 0.38, 0.46); c.fill()
    # window face
    c.arc(0, -40, 58, 0, 2 * math.pi); g = cairo.RadialGradient(-20, -60, 5, 0, -40, 60); g.add_color_stop_rgb(0, *light(TINY_C, .5)); g.add_color_stop_rgb(1, *TINY_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.42, 0.45, 0.55); c.set_line_width(8); c.stroke()
    c.restore()
    face(c, x, y - 38 * s, s * 1.0, mood, T, 30)
    c.save(); c.translate(x - 50 * s, y - 120 * s); c.rotate(-.4); c.scale(1, .5); c.set_source_rgba(1, 1, 1, .5); c.arc(0, 0, 14 * s, 0, 2 * math.pi); c.fill(); c.restore()

def sc_rocket(c, u, D, b, T):
    lift = eout(seg(u, .5, D)) * 90
    ry = 640 - lift + 4 * math.sin(T * 20)
    s = .95; ny = ry + 190 * s
    # exhaust puffs
    for i in range(26):
        ph = ((T * 1.6) + i / 26) % 1
        px = ROCK_X + math.sin(i * 7.3) * 70 * ph; py = ny + 30 + ph * (ICE - ny - 10)
        rr = 26 + 60 * ph; a = .55 * (1 - ph) * seg(u, 0, .3)
        g = cairo.RadialGradient(px, py, 0, px, py, rr)
        g.add_color_stop_rgba(0, *mix(GOLD, CREAM, ph), a); g.add_color_stop_rgba(.6, *mix(GOLD, (0.6, 0.6, 0.7), ph), a * .6); g.add_color_stop_rgba(1, 0.6, 0.6, 0.7, 0)
        c.set_source(g); c.arc(px, py, rr, 0, 2 * math.pi); c.fill()
    g = cairo.RadialGradient(ROCK_X, ny + 30, 0, ROCK_X, ny + 30, 90); g.add_color_stop_rgba(0, 1, .95, .7, .9); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(ROCK_X, ny + 30, 90, 0, 2 * math.pi); c.fill()
    rocket(c, ROCK_X, ry, s, T)
    td, tu = wt(b, 'down'), wt(b, 'up')
    kd = eout(seg(u, td - .5, td + .3)); ku = eout(seg(u, tu - .5, tu + .3))
    varrow(c, 250, 740, 1000, BIG_C, clamp(kd * 3), 20, kd)
    varrow(c, 830, 1000, 600, TINY_C, clamp(ku * 3), 20, ku)
    if kd > 0: label(c, 'rocket pushes gas', 270, 690, BIG_C, seg(u, td - .4, td), 32)
    if ku > 0: label(c, 'gas pushes rocket', 800, 1050, TINY_C, seg(u, tu - .4, tu), 32)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 680); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -680)
    card(c, 90, 340, 900, 720, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE: FORCE PAIRS', W / 2, 340, 36, GOLD, INK, clamp(k * 1.5))
    rows = [('1', 'equal in size', wt(b, 'equal')), ('2', 'opposite direction', wt(b, 'opposite')), ('3', 'on two different objects', wt(b, 'different'))]
    for i, (n, s, t_) in enumerate(rows):
        a = seg(u, t_ - .3, t_); y = 530 + i * 175; x0 = 160 - 40 * (1 - eout(a))
        c.arc(x0 + 40, y - 20, 44, 0, 2 * math.pi); c.set_source_rgba(*TEAL, a); c.fill()
        text(c, n, x0 + 40, y, 50, CREAM, a)
        text(c, s, x0 + 115, y, 54 if i < 2 else 50, CREAM, a, 'xbold', align='left')
    td = wt(b, 'different'); a = eout(seg(u, td + .1, td + .6))
    if a > 0:
        farrow(c, 520, 975, 330, TINY_C, a, 16, a); farrow(c, 560, 975, 750, BIG_C, a, 16, a)
        text(c, 'on tiny', 330, 1035, 34, TINY_C, a, 'xbold'); text(c, 'on big', 750, 1035, 34, BIG_C, a, 'xbold')
    c.restore()

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 430); c.scale(k * 1.05, k * 1.05)
    soft_shadow(c, -80, -120, 160, 230, 20, a=.6)
    c.move_to(-80, -120); c.line_to(80, -120); c.line_to(80, 110); c.line_to(0, 60); c.line_to(-80, 110); c.close_path()
    g = cairo.LinearGradient(-80, 0, 80, 0); g.add_color_stop_rgb(0, *light(GOLD, .25)); g.add_color_stop_rgb(1, *GOLD_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(GOLD_D, .7)); c.set_line_width(6); c.stroke()
    c.restore()
    text(c, 'Save this', W / 2, 690, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, 'for your next physics test', W / 2, 770, 50, CREAM, seg(u, .25, .6) * .9, 'semi')
    m = back(seg(u, .3, .8))
    tiny(c, 380, 'happy', T, breathe(T, 2) * max(m, .01), hop=30 * abs(math.sin(T * 3.5)), a=clamp(m))
    blob(c, 700, 120, BIG_C, BIG_D, 'happy', T, 9, breathe(T, 2) * max(m, .01), 0, -1, clamp(m), 0, -.6, 10 * abs(math.sin(T * 3.5 + 1.2)))

SCENES = {'hook': sc_hook, 'setup': sc_setup, 'options': sc_options, 'count': sc_count, 'push': sc_push, 'twist': sc_twist,
          'title': sc_title, 'why': sc_why, 'rocket': sc_rocket, 'rule': sc_rule, 'cta': sc_cta}
EXTRA = {'hook': .15, 'count': 3.35, 'push': .2, 'twist': .4, 'title': .5, 'why': .3, 'rocket': .2, 'rule': .5, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
GLOW = {'twist': GOLD, 'title': GOLD, 'why': GOLD, 'rocket': RED, 'rule': GOLD, 'cta': GOLD, 'count': GOLD}
REHOOK = {'options': 0.0, 'push': .62, 'twist': .7, 'title': 0.0, 'rocket': 0.0, 'rule': 0.0}

# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'newton\'s', 'third', 'law', 'bigger', 'force', 'forces', 'big', 'tiny', 'ice', 'shove', 'same', 'flying', 'barely', 'c', 'equal', 'opposite',
        'mass', 'acceleration', 'rockets', 'gas', 'down', 'up', 'different', 'objects', 'pair', 'exam', 'more', 'less'}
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
