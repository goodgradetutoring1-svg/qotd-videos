"""Episode 029 — Impulse and momentum: why an egg survives a pillow (AP Physics 1 Unit 4; format A, explainer; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 029 — Impulse and momentum: the egg drop (format A, explainer). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
EGG, EGG_D = (0.98, 0.93, 0.84), (0.72, 0.60, 0.46)          # eggshell
YOLK, YOLK_D = (1.0, 0.74, 0.20), (0.80, 0.46, 0.06)
TILE, TILE_D = (0.56, 0.62, 0.72), (0.30, 0.35, 0.45)         # cold grey-blue tile
PIL, PIL_D = (0.62, 0.66, 0.96), (0.32, 0.34, 0.66)           # soft lavender pillow
FCOL = (1.0, 0.50, 0.42)                                      # force colour (coral)
TCOL = SKYBLUE                                                # time colour
AP_LABEL = 'AP PHYSICS 1 · UNIT 4'
LX, RX, FLOOR = 300, 780, 960                                # tile panel centre, pillow panel centre, surface y
DROP0 = 770                                                   # egg bottom at release

def egg(c, x, yb, s=1., a=1., crack=0., sq=0., rot=0.):
    """egg standing on its wide end; (x, yb) = bottom point. sq = squash (0..1). crack = 0..1 crack lines."""
    if a <= .01: return
    rx, ry = 64 * s * (1 + .10 * sq), 84 * s * (1 - .10 * sq)
    c.save(); c.translate(x, yb - ry); c.rotate(rot); c.push_group()
    c.new_path()
    for i in range(73):
        th = i / 72 * 2 * math.pi; sy = math.sin(th)
        c.line_to(rx * math.cos(th) * (1 + .13 * sy), ry * sy)
    c.close_path(); path = c.copy_path()
    g = cairo.RadialGradient(-rx * .35, -ry * .45, rx * .1, 0, ry * .1, ry * 1.25)
    g.add_color_stop_rgb(0, *light(EGG, .7)); g.add_color_stop_rgb(.55, *EGG); g.add_color_stop_rgb(1, *EGG_D)
    c.set_source(g); c.fill()
    c.append_path(path); c.set_source_rgba(*tint(EGG_D, .78), 1); c.set_line_width(4.5 * s); c.stroke()
    c.save(); c.translate(-rx * .38, -ry * .5); c.rotate(-.5); c.scale(1, .55); c.arc(0, 0, rx * .2, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .75); c.fill()
    if crack > .01:
        c.save(); c.append_path(path); c.clip()
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        zz = [(-rx * 1.1, ry * .05), (-rx * .55, -ry * .12), (-rx * .25, ry * .16), (rx * .1, -ry * .1), (rx * .42, ry * .18), (rx * .75, -ry * .02), (rx * 1.2, ry * .12)]
        n = max(2, int(len(zz) * clamp(crack * 1.4)))
        for col, wd in ((tint(EGG_D, .5), 7 * s), ((0.25, 0.18, 0.12), 3.5 * s)):
            c.set_source_rgba(*col, 1); c.set_line_width(wd); c.move_to(*zz[0])
            for p in zz[1:n]: c.line_to(*p)
            c.stroke()
            if crack > .5:
                c.move_to(-rx * .25, ry * .16); c.line_to(-rx * .32, ry * .55); c.move_to(rx * .42, ry * .18); c.line_to(rx * .5, ry * .6); c.stroke()
        c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def tile_floor(c, cx, w, a=1., shake_=0.):
    if a <= .01: return
    x0 = cx - w / 2; c.save(); c.translate(shake_, 0); c.push_group()
    contact(c, cx, FLOOR + 150, w * 1.1, .5)
    for j in range(2):
        for i in range(4):
            tx = x0 + i * w / 4 + 4; ty = FLOOR + j * 74 + 4; tw_ = w / 4 - 8
            rrect(c, tx, ty, tw_, 66, 10)
            g = cairo.LinearGradient(0, ty, 0, ty + 66); g.add_color_stop_rgb(0, *light(TILE, .25)); g.add_color_stop_rgb(1, *tint(TILE, .8))
            c.set_source(g); c.fill_preserve(); c.set_source_rgb(*TILE_D); c.set_line_width(3); c.stroke()
            rrect(c, tx + 8, ty + 6, tw_ - 16, 9, 4); c.set_source_rgba(1, 1, 1, .22); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def pillow(c, cx, w, a=1., dent=0., dx=0.):
    """puffy pillow whose top surface sits at FLOOR; dent pushes the middle down (px)"""
    if a <= .01: return
    x0, x1, yt, yb = cx - w / 2, cx + w / 2, FLOOR - 26, FLOOR + 138
    c.save(); c.push_group()
    contact(c, cx, yb + 10, w * 1.15, .55)
    c.new_path(); c.move_to(x0 + 20, yb - 10)
    c.curve_to(x0 - 26, yb - 40, x0 - 26, yt + 20, x0 + 18, yt + 6)
    c.curve_to(cx - w * .25, yt - 10 + dent * .4, cx - w * .12, yt + dent, cx + dx, yt + dent)
    c.curve_to(cx + w * .12, yt + dent, cx + w * .25, yt - 10 + dent * .4, x1 - 18, yt + 6)
    c.curve_to(x1 + 26, yt + 20, x1 + 26, yb - 40, x1 - 20, yb - 10)
    c.curve_to(cx + w * .2, yb + 12, cx - w * .2, yb + 12, x0 + 20, yb - 10); c.close_path(); path = c.copy_path()
    g = cairo.LinearGradient(0, yt, 0, yb); g.add_color_stop_rgb(0, *light(PIL, .45)); g.add_color_stop_rgb(.45, *PIL); g.add_color_stop_rgb(1, *PIL_D)
    c.set_source(g); c.fill()
    c.append_path(path); c.set_source_rgb(*tint(PIL_D, .8)); c.set_line_width(4); c.stroke()
    c.set_source_rgba(1, 1, 1, .25); c.set_line_width(3)                          # seam + quilting
    c.move_to(x0 + 30, yb - 32); c.curve_to(cx - 60, yb - 14, cx + 60, yb - 14, x1 - 30, yb - 32); c.stroke()
    for k in (-1, 1):
        sx = cx + k * w * .3; c.arc(sx, FLOOR + 50 + dent * .2, 7, 0, 2 * math.pi); c.set_source_rgba(*tint(PIL_D, .9), .8); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def fall(t, t_land, y0=DROP0, y1=FLOOR, t_start=0.):
    """egg bottom y during a free fall that lands at t_land (accelerating)"""
    if t <= t_start: return y0
    q = clamp((t - t_start) / max(.05, t_land - t_start)); return lerp(y0, y1, q * q)

def drop_scene(c, T, tl, tp, a=1., lab=1., s=1., show_bars=0., bars_k=0., heads=True):
    """the opening scene: tile panel (left) and pillow panel (right). tl / tp = seconds since each egg was released
    (large = finished). Tile egg lands at 1.0 s and cracks; pillow egg lands at 1.0 s and sinks in for 0.55 s."""
    if a <= .01: return
    LAND = 1.0
    # panels
    for x, nm, col in ((LX, 'TILE', TILE), (RX, 'PILLOW', PIL)):
        card(c, x - 215, 520, 430, 690, a * .55, CARD, light(col, .05), 40)
        pill(c, nm, x, 568, 34, light(col, .25), INK, a, 1, 'black', 24)
    # --- tile side
    hit = tl - LAND
    sh = math.sin(hit * 80) * 10 * (1 - clamp(hit / .35)) if 0 <= hit < .35 else 0
    tile_floor(c, LX, 380, a, sh)
    if hit < 0:
        yb = fall(tl, LAND);
        for k in range(3):                                        # motion streaks
            c.set_source_rgba(1, 1, 1, .16 * a * clamp(tl * 3)); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(LX - 30 + 30 * k, yb - 200 - 20 * k); c.line_to(LX - 30 + 30 * k, yb - 200 - 90 - 20 * k); c.stroke()
        egg(c, LX, yb, s, a)
    else:
        kc = clamp(hit / .25)
        pud = eout(clamp(hit / .6))                                # yolk puddle spreads
        if pud > .01:
            c.save(); c.translate(LX + 18, FLOOR + 6); c.scale(1, .26)
            g = cairo.RadialGradient(-20, -20, 6, 0, 0, 150 * pud); g.add_color_stop_rgba(0, *light(YOLK, .3), .95 * a); g.add_color_stop_rgba(.55, *YOLK, .95 * a); g.add_color_stop_rgba(.75, 1, .97, .9, .8 * a); g.add_color_stop_rgba(1, 1, .97, .9, 0)
            c.set_source(g); c.arc(0, 0, 150 * pud, 0, 2 * math.pi); c.fill(); c.restore()
        egg(c, LX, FLOOR + 4, s, a, crack=kc, sq=.55 * (1 - clamp(hit / .2)) + .25 * clamp(hit / .2))
        for i in range(7):                                         # shell bits fly out
            ang = -math.pi * (.1 + .8 * i / 6); dd = 150 * eout(clamp(hit / .5)); g_ = 380 * clamp(hit / .5) ** 2
            px, py = LX + math.cos(ang) * dd, FLOOR - 40 + math.sin(ang) * dd * .8 + g_ * .5
            py = min(py, FLOOR + 10)
            fa = a * (1 - clamp((hit - .9) / .6)) if lab < 1 else a
            c.save(); c.translate(px, py); c.rotate(hit * 6 + i); rrect(c, -9, -6, 18, 12, 3); c.set_source_rgba(*light(EGG, .2), fa); c.fill_preserve()
            c.set_source_rgba(*EGG_D, fa); c.set_line_width(2); c.stroke(); c.restore()
        if hit < .5:
            for j in range(10):
                ang = j * 2 * math.pi / 10; rr = 40 + 120 * eout(hit / .5)
                spark(c, LX + math.cos(ang) * rr, FLOOR - 50 + math.sin(ang) * rr * .6, 6, RED, a * (1 - hit / .5))
        if heads:
            kx = seg(hit, .15, .5); xmark(c, LX + 120, 690, 1.2, a * kx * lab)
            pill(c, 'CRACKS', LX, 690, 40, RED, INK, a * kx * lab, .6 + .4 * back(kx))
    # --- pillow side
    hp = tp - LAND
    if hp < 0:
        yb = fall(tp, LAND, t_start=0)
        if tp > 0:
            for k in range(3):
                c.set_source_rgba(1, 1, 1, .16 * a * clamp(tp * 3)); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
                c.move_to(RX - 30 + 30 * k, yb - 200 - 20 * k); c.line_to(RX - 30 + 30 * k, yb - 200 - 90 - 20 * k); c.stroke()
        pillow(c, RX, 380, a, 0)
        egg(c, RX, yb, s, a)
    else:
        q = clamp(hp / .55); d = 70 * (1 - (1 - q) ** 2)              # decelerates smoothly into the pillow
        bounce = 6 * math.sin(math.pi * clamp((hp - .55) / .35)) * (1 - clamp((hp - .55) / .35)) if hp > .55 else 0
        pillow(c, RX, 380, a, d - bounce)
        egg(c, RX, FLOOR - 26 + 30 + d - bounce, s, a, sq=.12 * math.sin(math.pi * q))
        if heads:
            kx = seg(hp, .45, .8); check(c, RX + 128, 690, 1.3, GREEN_OK, a * kx * lab)
            pill(c, 'SURVIVES', RX, 690, 40, GREEN_OK, INK, a * kx * lab, .6 + .4 * back(kx))
            for i in range(8):
                ang = i * 2 * math.pi / 8 + T; rr = 120 + 10 * math.sin(T * 4 + i)
                spark(c, RX + math.cos(ang) * rr, 880 + math.sin(ang) * rr * .7, 5, GOLD, a * kx * lab * .7 * (.5 + .5 * math.sin(T * 5 + i)))
    # --- stop-time bars (why beat)
    if show_bars > .01:
        for x, ln, nm in ((LX, 22, 'STOP: INSTANT'), (RX, 300, 'STOP: LONGER')):
            yy = 1172; k = bars_k
            text(c, nm, x, yy - 26, 32, light(TCOL, .3) if x == RX else SOFT, show_bars, 'black', spacing=1)
            rrect(c, x - 160, yy - 6, 320, 30, 15); c.set_source_rgba(1, 1, 1, .10 * show_bars); c.fill()
            wd = max(22, ln * eout(k)) if x == RX else 22 * clamp(k * 4)
            rrect(c, x - 160, yy - 6, wd, 30, 15); c.set_source_rgba(*TCOL, show_bars * clamp(k * 4)); c.fill()

def spike(t, kind):
    """force-time curves with EQUAL AREA: tile = tall narrow spike, pillow = low wide hump (Gaussians, A*sigma equal)"""
    if kind == 'tile': A, mu, s = .92, .18, .035
    else: A, mu, s = .92 * .035 / .16, .5, .16
    return A * math.exp(-.5 * ((t - mu) / s) ** 2)

def graph(c, x0, y0, w, h, kinds, k=1., a=1., fill=1., axis=1., lab=True, area_lab=0.):
    """force (up) vs time (right). kinds = list of 'tile'/'pillow'. k reveals the curves left to right."""
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    yb = y0 + h
    for kind in kinds:
        col = FCOL if kind == 'tile' else PIL
        c.new_path(); c.move_to(x0, yb); n = 160; m = int(n * clamp(k))
        for i in range(m + 1):
            t = i / n; c.line_to(x0 + t * w, yb - spike(t, kind) * h)
        if m > 0:
            c.line_to(x0 + m / n * w, yb); c.close_path()
            g = cairo.LinearGradient(0, y0, 0, yb); g.add_color_stop_rgba(0, *col, .55 * a * fill); g.add_color_stop_rgba(1, *col, .18 * a * fill)
            c.set_source(g); c.fill()
            c.new_path()
            for i in range(m + 1):
                t = i / n; c.line_to(x0 + t * w, yb - spike(t, kind) * h)
            c.set_source_rgba(*tint(col, .5), a); c.set_line_width(13); c.stroke_preserve()
            c.set_source_rgba(*light(col, .2), a); c.set_line_width(7); c.stroke()
    # axes
    c.set_source_rgba(*SOFT, a * axis); c.set_line_width(6)
    c.move_to(x0, y0 - 20); c.line_to(x0, yb); c.line_to(x0 + w + 10, yb); c.stroke()
    c.move_to(x0 - 14, y0 - 6); c.line_to(x0, y0 - 28); c.line_to(x0 + 14, y0 - 6); c.stroke()
    c.move_to(x0 + w - 6, yb - 14); c.line_to(x0 + w + 16, yb); c.line_to(x0 + w - 6, yb + 14); c.stroke()
    c.restore()
    if lab:
        text(c, 'force', x0 + 16, y0 - 6, 34, FCOL, a * axis, 'xbold', align='left')
        text(c, 'time', x0 + w - 4, yb + 50, 34, TCOL, a * axis, 'xbold', align='right')
    if area_lab > .01:
        for kind in kinds:
            if kind == 'tile': text(c, 'Δp', x0 + .18 * w, yb - .22 * h, 40, CREAM, a * area_lab, 'black', outline=8)
            else: text(c, 'Δp', x0 + .5 * w, yb - .07 * h, 40, CREAM, a * area_lab, 'black', outline=8)

def head(c, s, y, size, col, k, maxw=900):
    text(c, s, W / 2, y, fit(c, s, size, maxw), col, k, outline=12, sc=.65 + .35 * back(k))

def badge(c, a=1.):
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, a, 1, 'xbold', 22)

# ---------------------------------------------------------------- scenes
def sc_moment(c, u, D, b, T):
    """everyday moment: same egg, same drop. tile egg lands on 'cracks', pillow egg lands just before 'survives'."""
    tc, tp_, ts = wt(b, 'cracks'), wt(b, 'pillow'), wt(b, 'survives')
    badge(c)
    k0 = 1
    head(c, 'SAME EGG. SAME DROP.', 400, 80, CREAM, max(.001, back(seg(u, -.4, .3))) if u < .3 else 1)
    # tile egg released at t = tc - 1.0 (can be < 0: already falling on frame 0); pillow egg released so it lands at ts - .45
    tl = u / tc if u < tc else 1 + (u - tc)
    tp = u - (ts - .45 - 1.0)
    ka = 1
    drop_scene(c, T, tl, tp if u > 0 else -1, ka)
    # little pill naming the search topic, small, under the badge (not covering the hook)
    kk = seg(u, ts + .1, ts + .5)
    pill(c, 'IMPULSE & MOMENTUM', W / 2, 482, 30, SOFT, INK, kk, .7 + .3 * back(kk), 'xbold', 22)

def sc_why(c, u, D, b, T):
    """same scene, no cut: the stop-time bars show what's different"""
    tw2, ts, tl_ = wt(b, 'why'), wt(b, 'stop'), wt(b, 'longer')
    badge(c)
    head(c, "HERE'S WHY", 400, 84, GOLD, seg(u, tw2 - .45, tw2))
    pill(c, 'IMPULSE & MOMENTUM', W / 2, 482, 30, SOFT, INK, 1, 1, 'xbold', 22)
    drop_scene(c, T, 9, 9, 1, lab=1 - .6 * seg(u, ts - .4, ts), show_bars=seg(u, ts - .5, ts - .1), bars_k=seg(u, ts - .1, tl_ + .3))

def sc_bridge(c, u, D, b, T):
    ti, tm = wt(b, 'impulse'), wt(b, 'momentum')
    badge(c)
    k = seg(u, 0, .3)
    c.save(); c.translate(540, 1010); s = 1 - .18 * ease(seg(u, 0, .6)); c.scale(s, s); c.translate(-540, -1010)
    drop_scene(c, T, 9, 9, 1 - .5 * ease(seg(u, 0, .6)))
    c.restore()
    head(c, 'HOW DO', 370, 64, SOFT, seg(u, -.1, .25))
    head(c, 'IMPULSE', 470, 112, GOLD, seg(u, ti - .3, ti + .1))
    head(c, '& MOMENTUM WORK?', 560, 74, CREAM, seg(u, tm - .3, tm + .1))

def moving_egg(c, x, y, a, s=1., rot=-math.pi / 2):
    """egg flying sideways (for the momentum diagram); y = centre"""
    c.save(); c.translate(x, y); c.rotate(rot); egg(c, 0, 84 * s, s, a); c.restore()

def sc_big(c, u, D, b, T):
    tm, tv, ti, tch = wt(b, 'momentum'), wt(b, 'velocity'), wt(b, 'impulse'), wt(b, 'changes')
    k = seg(u, 0, .4)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    k1 = seg(u, tm - .2, tm + .3)
    head(c, 'MOMENTUM = MASS × VELOCITY', 410, 64, CREAM, k1)
    kv = seg(u, tv - .3, tv + .2)
    text(c, 'p = mv', W / 2, 500, 58, GOLD, kv, 'black', outline=10, sc=.6 + .4 * back(kv))
    # whole picture: moving egg (p) -> IMPULSE push -> stopped egg (p = 0)
    card(c, 90, 590, 900, 520, k * .9, CARD, light(TEAL, .1), 40)
    x = lerp(170, 420, eout(seg(u, .1, ti)))
    for j in range(3):
        c.set_source_rgba(1, 1, 1, .2 * k); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(x - 120 - 25 * j, 800 + 30 * (j - 1)); c.line_to(x - 190 - 25 * j, 800 + 30 * (j - 1)); c.stroke()
    moving_egg(c, x, 800, k)
    arrow(c, x + 70, 800, x + 70 + 150 * kv, 800, GOLD, 12, kv * (1 - seg(u, tch - .2, tch + .2)))
    text(c, 'p', x + 70 + 90 * kv, 770, 50, GOLD, kv * (1 - seg(u, tch - .2, tch + .2)), 'black', outline=8)
    ki = seg(u, ti - .3, ti + .2)
    arrow(c, 860, 800, 860 - 210 * back(ki), 800, FCOL, 18, ki)
    text(c, 'IMPULSE', 760, 720, 46, FCOL, ki, 'black', outline=10, sc=.6 + .4 * back(ki))
    kc = seg(u, tch - .2, tch + .3)
    text(c, 'changes p', W / 2, 1010, 58, CREAM, kc, 'black', outline=10, sc=.6 + .4 * back(kc))
    text(c, 'p → 0', W / 2, 1075, 44, GOLD, kc, 'xbold')

def sc_answer(c, u, D, b, T):
    ts, ti = wt(b, 'same'), wt(b, 'impulse')
    k = seg(u, 0, .35)
    head(c, 'SAME IMPULSE', 360, 104, GOLD, seg(u, ts - .3, ts + .15))
    head(c, 'EITHER WAY', 460, 70, CREAM, seg(u, ti, ti + .4))
    for x, nm, col, kind in ((LX, 'TILE', TILE, 't'), (RX, 'PILLOW', PIL, 'p')):
        card(c, x - 215, 560, 430, 560, k * .8, CARD, light(col, .05), 40)
        pill(c, nm, x, 608, 34, light(col, .25), INK, k, 1, 'black', 24)
        moving_egg(c, x, 760 + 6 * math.sin(T * 3), k, .85, 0)
        text(c, 'loses ALL its p', x, 930, 44, CREAM, k, 'xbold')
        kk = seg(u, ts - .1, ts + .3)
        text(c, '= same Δp', x, 1010, 54, GOLD, kk, 'black', outline=8, sc=.6 + .4 * back(kk))
    kq = seg(u, ts, ts + .3)
    text(c, '=', W / 2, 800, 120, GOLD, kq, 'black', outline=10, sc=.5 + .5 * back(kq))

def sc_hook2(c, u, D, b, T):
    te, tf, tt = wt(b, 'exam'), wt(b, 'force'), wt(b, 'time')
    pill(c, 'ON THE AP PHYSICS EXAM', W / 2, 300, 44, GOLD, INK, seg(u, 0, .3), .6 + .4 * back(seg(u, 0, .4)))
    kf, kt = seg(u, tf - .25, tf + .15), seg(u, tt - .3, tt + .1)
    text(c, 'FORCE', 300, 470, 100, FCOL, kf, 'black', outline=12, sc=.6 + .4 * back(kf))
    text(c, 'vs', W / 2, 462, 56, SOFT, seg(u, tf + .2, tf + .5), 'xbold')
    text(c, 'TIME', 790, 470, 100, TCOL, kt, 'black', outline=12, sc=.6 + .4 * back(kt))
    # see-saw: force side goes down as time side goes up (and back), the trade-off
    k = seg(u, 0, .4); ang = .22 * math.sin(T * 1.6) * seg(u, tf, tf + .5)
    c.save(); c.translate(540, 900); c.rotate(ang)
    rrect(c, -380, -16, 760, 32, 16); g = cairo.LinearGradient(-380, 0, 380, 0); g.add_color_stop_rgba(0, *FCOL, k); g.add_color_stop_rgba(1, *TCOL, k); c.set_source(g); c.fill()
    for x, col, s in ((-300, FCOL, 'F'), (300, TCOL, 'Δt')):
        sphere(c, x, -70, 56, col, tint(col, .5), k); text(c, s, x, -52, 52, INK, k, 'black')
    c.restore()
    c.new_path(); c.move_to(540, 914); c.line_to(480, 1040); c.line_to(600, 1040); c.close_path(); c.set_source_rgba(*SOFT, k); c.fill()
    contact(c, 540, 1046, 260, .5 * k)

def sc_title(c, u, D, b, T):
    """title card (no captions)"""
    tf = wt(b, 'force')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 760); c.scale(.8 + .16 * k, .8 + .16 * k); c.translate(-W / 2, -760)
    card(c, 60, 300, 960, 900, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'IMPULSE & MOMENTUM', W / 2, 395, 46, SOFT, clamp(k * 2), spacing=3)
    text(c, 'IMPULSE', W / 2, 525, fit(c, 'IMPULSE', 140, 860), GOLD, clamp(k * 2), spacing=3)
    kf = seg(u, tf - .3, tf + .2)
    text(c, 'J = FΔt = Δp', W / 2, 660, 92, CREAM, max(.3 * clamp(k), kf), 'black', sc=.85 + .15 * back(kf))
    text(c, 'force × time = change in momentum', W / 2, 735, 40, SOFT, kf, 'semi')
    graph(c, 250, 800, 600, 300, ['tile', 'pillow'], seg(u, .2, 1.2), clamp(k * 1.5), lab=True)
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        spark(c, W / 2 + math.cos(ang) * rr * .92, 760 + math.sin(ang) * rr, 5, (GOLD, SKYBLUE, FCOL)[i % 3], .6 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i)))

def sc_tile(c, u, D, b, T):
    ti, tf, tsp = wt(b, 'instantly'), wt(b, 'force'), wt(b, 'spikes')
    k = seg(u, 0, .35)
    head(c, 'TILE: SHORT STOP', 335, 84, light(TILE, .4), k)
    kb = seg(u, tsp - .3, tsp + .1)
    head(c, 'BIG FORCE', 435, 92, FCOL, kb)
    graph(c, 200, 560, 680, 420, ['tile'], seg(u, .2, tsp + .1), k)
    # tiny tile + egg icon that cracks as the spike peaks
    tile_floor(c, 820, 200, 0) if False else None
    kt = seg(u, ti - .4, ti + .1)
    rrect(c, 200 + .18 * 680 - 70, 1040, 140, 20, 10); c.set_source_rgba(*TCOL, kt); c.fill()
    text(c, 'tiny Δt', 200 + .18 * 680, 1100, 40, TCOL, kt, 'xbold')
    if kb > 0:
        x, y = 200 + .18 * 680, 560 + (1 - .92) * 420
        for j in range(10):
            ang = j * 2 * math.pi / 10; rr = 30 + 70 * eout(kb)
            spark(c, x + math.cos(ang) * rr, y + math.sin(ang) * rr, 6, FCOL, (1 - kb) + .3)
        egg(c, 700, 960, .9, kb, crack=kb)
        xmark(c, 800, 780, 1.1, kb)

def sc_pillow(c, u, D, b, T):
    tst, tf, tsm = wt(b, 'stretches'), wt(b, 'force'), wt(b, 'small')
    k = seg(u, 0, .35)
    head(c, 'PILLOW: LONG STOP', 335, 84, light(PIL, .3), k)
    ks = seg(u, tsm - .4, tsm + .05)
    head(c, 'SMALL FORCE', 435, 92, GREEN_OK, ks)
    graph(c, 200, 560, 680, 420, ['tile', 'pillow'], 1, k, fill=1, lab=True) if False else None
    # ghost of the tile spike for comparison, then the pillow hump grows
    c.save(); c.push_group(); graph(c, 200, 560, 680, 420, ['tile'], 1, 1, lab=False); c.pop_group_to_source(); c.paint_with_alpha(.22 * k); c.restore()
    graph(c, 200, 560, 680, 420, ['pillow'], seg(u, tst - .5, tf), k, lab=True)
    kt = seg(u, tst, tst + .8)
    w = 470 * eout(kt)
    rrect(c, 200 + .5 * 680 - w / 2, 1040, max(20, w), 20, 10); c.set_source_rgba(*TCOL, clamp(kt * 4)); c.fill()
    text(c, 'long Δt', 200 + .5 * 680, 1100, 40, TCOL, clamp(kt * 4), 'xbold')
    if ks > 0:
        egg(c, 790, 640, .7, ks); check(c, 860, 520, 1.0, GREEN_OK, ks)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4); a = clamp(k * 1.5)
    ts, tt, tl_ = wt(b, 'same'), wt(b, 'time'), wt(b, 'less')
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .13 * k, .85 + .13 * k); c.translate(-W / 2, -720)
    card(c, 80, 330, 920, 870, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 330, 38, GOLD, INK, a)
    k1, k2, k3 = seg(u, ts - .3, ts + .2), seg(u, tt - .4, tt), seg(u, tl_ - .3, tl_ + .1)
    text(c, 'Same Δp:', W / 2, 445, 66, GOLD, max(a * .25, k1), 'black', sc=.8 + .2 * back(k1))
    text(c, 'more time → less force', W / 2, 530, 62, CREAM, max(a * .25, k3), 'black', sc=.8 + .2 * back(k3))
    graph(c, 230, 640, 620, 380, ['tile', 'pillow'], 1, a, area_lab=k1)
    text(c, 'same area = same impulse', W / 2, 1120, 42, SOFT, k2, 'semi')
    c.restore()

def sc_callback(c, u, D, b, T):
    tt, ts = wt(b, 'tougher'), wt(b, 'slower')
    badge(c, seg(u, 0, .3))
    k1 = seg(u, tt - .5, tt); head(c, 'NOT A TOUGHER EGG', 400, 80, CREAM, k1)
    if k1 > .5: strike(c, 150, 930, 380, seg(u, tt + .1, tt + .5))
    k2 = seg(u, ts - .4, ts + .1); head(c, 'A SLOWER STOP', 490, 86, GOLD, k2)
    # back to the opening scene: replay the pillow landing (camera on the pillow), tile egg already broken
    tp = u + .3
    drop_scene(c, T, 9, tp, 1)

def mini(c, cx, cy, s, a=1.):
    c.save(); c.translate(cx, cy); c.scale(s, s); graph(c, -310, -190, 620, 380, ['tile', 'pillow'], 1, a, area_lab=a); c.restore()

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 110, 250, 860, 680, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, 'Same Δp:', W / 2, 350, 60, GOLD, a, 'black')
    text(c, 'more time → less force', W / 2, 425, 56, CREAM, a, 'black')
    mini(c, W / 2, 690, .78, a)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1035, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next physics test', W / 2, 1118, fit(c, 'for your next physics test', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free physics questions → link in bio'
    text(c, hub, W / 2, 1208, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'title': sc_title,
          'tile': sc_tile, 'pillow': sc_pillow, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .2, 'why': .2, 'bridge': .1, 'big': .3, 'answer': .2, 'hook2': .2, 'title': .8, 'tile': .4, 'pillow': .4, 'rule': .4, 'callback': .4, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': TEAL, 'why': SKYBLUE, 'bridge': GOLD, 'big': TEAL, 'answer': GOLD, 'hook2': GOLD, 'title': GOLD, 'tile': FCOL, 'pillow': PIL, 'rule': GOLD, 'callback': TEAL, 'cta': SKYBLUE}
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
EMPH = {'egg', 'tile', 'cracks', 'pillow', 'survives', 'longer', 'impulse', 'momentum', 'velocity', 'same', 'exam', 'force', 'time', 'instantly', 'spikes', 'small', 'tougher', 'slower', 'less'}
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
