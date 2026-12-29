"""Episode 035 (MCAT) — hemoglobin and oxygen binding: cooperativity, the S-shaped curve and the right shift, whole topic
(format A; normal look; plain hemoglobin, red blood cells and a graph, no faces or names). Base: ep028/ep010 look and tools. Polished motion-graphics look, drawn with Cairo.
Usage: python3 anim.py stills | frame <beat> <u> | render
"""
import json, math, os, sys, subprocess, re
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
BENCH = 1128
CAP_Y = 1330

# ---------------------------------------------------------------- palette
BG0, BG1 = (0.045, 0.065, 0.115), (0.10, 0.135, 0.215)
CREAM = (0.97, 0.94, 0.88); INK = (0.06, 0.07, 0.10)
GOLD = (0.97, 0.73, 0.30); GOLD_D = (0.66, 0.44, 0.12)
TEAL = (0.30, 0.62, 0.57); TEAL_D = (0.14, 0.36, 0.33)
RED = (0.92, 0.36, 0.33)
CARD = (0.13, 0.17, 0.26)
SOFT = (0.78, 0.83, 0.90); DIM = (0.55, 0.62, 0.76)
C_C, C_D = (0.60, 0.63, 0.76), (0.27, 0.30, 0.42)        # carbon beads
OX_C, OX_D = (0.97, 0.46, 0.40), (0.62, 0.18, 0.17)      # oxygen
ENZ, ENZ_D = (0.26, 0.62, 0.58), (0.10, 0.34, 0.32)      # enzyme
NADC = (0.55, 0.66, 0.98)
COA_C, COA_D = (0.80, 0.55, 0.95), (0.45, 0.25, 0.60)    # CoA tag: violet
GREEN_OK = (0.45, 0.88, 0.50)
SKYBLUE = (0.42, 0.70, 1.0)
BEAD = 44; GAP = 80
STAGE_Y = 800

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
    if a <= 0 or sc <= .01: return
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

def fit(c, s, size, maxw, w='black'):
    while size > 20 and tw(c, s, size, w) > maxw: size -= 2
    return size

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

def label(c, s, x, y, col, k, size=36, fg=INK):
    pill(c, s, x, y, size, col, fg, clamp(k * 2), .7 + .3 * back(k))

# ---------------------------------------------------------------- background
RNG = np.random.default_rng(11)
BOKEH = [(RNG.uniform(0, W), RNG.uniform(150, 1050), RNG.uniform(30, 120), RNG.choice(3), RNG.uniform(.3, 1)) for _ in range(26)]
BCOL = [TEAL, GOLD, COA_C]
def bg_lab(c, T, glow=TEAL):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(.55, *BG1); g.add_color_stop_rgb(1, *BG0)
    c.set_source(g); c.paint()
    gl = cairo.RadialGradient(540, 700, 40, 540, 700, 760); gl.add_color_stop_rgba(0, *glow, .16); gl.add_color_stop_rgba(1, *glow, 0)
    c.set_source(gl); c.paint()
    c.save(); c.set_line_width(26); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(9):
        x = (i * 160 - T * 8) % (W + 600) - 300
        c.set_source_rgba(1, .95, .8, .022); c.move_to(x, 80); c.line_to(x + 520, 1150); c.stroke()
    c.restore()
    for x, y, r, ci, d in BOKEH:
        xx = (x + T * 14 * d) % (W + 240) - 120; yy = y + math.sin(T * .5 + x) * 10 * d
        rg = cairo.RadialGradient(xx, yy, 0, xx, yy, r * d)
        rg.add_color_stop_rgba(0, *BCOL[ci], .10 * d); rg.add_color_stop_rgba(.7, *BCOL[ci], .05 * d); rg.add_color_stop_rgba(1, *BCOL[ci], 0)
        c.set_source(rg); c.arc(xx, yy, r * d, 0, 2 * math.pi); c.fill()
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

# ---------------------------------------------------------------- drawing kit
def spark(c, x, y, r, col, a=1.):
    if a <= .01: return
    rg = cairo.RadialGradient(x, y, 0, x, y, r * 3); rg.add_color_stop_rgba(0, *light(col, .3), .55 * a); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.arc(x, y, r * 3, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*light(col, .55), a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()

def sphere(c, x, y, r, col, dark, a=1.):
    if a <= .01: return
    rg = cairo.RadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r * 1.1)
    rg.add_color_stop_rgba(0, *light(col, .45), a); rg.add_color_stop_rgba(.55, *col, a); rg.add_color_stop_rgba(1, *dark, a)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve()
    c.set_source_rgba(*tint(dark, .8), a); c.set_line_width(max(2, r * .13)); c.stroke()
    c.set_source_rgba(1, 1, 1, .7 * a); c.save(); c.translate(x - r * .38, y - r * .45); c.scale(1, .65); c.arc(0, 0, r * .2, 0, 2 * math.pi); c.restore(); c.fill()

def curved_arrow(c, x0, y0, x1, y1, bulge, col, a=1., w=10):
    if a <= .01: return
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2; nx, ny = -(y1 - y0), (x1 - x0); L = math.hypot(nx, ny) or 1
    cx, cy = mx + nx / L * bulge, my + ny / L * bulge
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*col, a); c.set_line_width(w)
    c.move_to(x0, y0); c.curve_to(cx, cy, cx, cy, x1, y1); c.stroke()
    an = math.atan2(y1 - cy, x1 - cx)
    c.translate(x1, y1); c.rotate(an); c.new_path(); c.move_to(8, 0); c.line_to(-22, -16); c.curve_to(-16, 0, -16, 0, -22, 16); c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.fill_preserve(); c.set_line_width(4); c.stroke(); c.restore()

def chain_pts(x, y, n, s=1.):
    """zigzag chain; head (index 0, C1) on the right"""
    return [(x + (n - 1) / 2 * GAP * s - i * GAP * s, y + (16 if i % 2 else -16) * s) for i in range(n)]

def chain(c, x, y, n, s, T, a=1., wob=1., hidden=(), shadow=True):
    if a <= .01 or s <= .01: return []
    pts = [(px, py + wob * 6 * s * math.sin(T * 3 + i * .9)) for i, (px, py) in enumerate(chain_pts(x, y, n, s))]
    if shadow: contact(c, x, y + 120 * s, (n * GAP + 40) * s, .38 * a)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(len(pts) - 1):
        if i in hidden or i + 1 in hidden: continue
        c.set_source_rgba(*tint(C_D, .9), a); c.set_line_width(16 * s)
        c.move_to(*pts[i]); c.line_to(*pts[i + 1]); c.stroke()
    for i in reversed(range(len(pts))):
        if i in hidden: continue
        sphere(c, pts[i][0], pts[i][1], BEAD * s, C_C, C_D, a)
    return pts

def bond(c, x0, y0, x1, y1, s, a, double=False):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*tint(OX_D, .95), a)
    if double:
        dx, dy = y1 - y0, -(x1 - x0); L = math.hypot(dx, dy) or 1; dx, dy = dx / L * 8 * s, dy / L * 8 * s
        c.set_line_width(7 * s)
        for k in (-1, 1): c.move_to(x0 + dx * k, y0 + dy * k); c.line_to(x1 + dx * k, y1 + dy * k); c.stroke()
    else:
        c.set_line_width(12 * s); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()

def keto_acid(c, x, y, n, s, T, a=1., hl=0., tail_acid=False, wob=1.):
    """alpha-keto acid: carbon chain; C1 (head, right) is a carboxyl (two O), C2 carries a C=O (keto) right next to it."""
    if a <= .01: return []
    pts = [(px, py + wob * 6 * s * math.sin(T * 3 + i * .9)) for i, (px, py) in enumerate(chain_pts(x, y, n, s))]
    hx, hy = pts[0]; kx, ky = pts[1]
    if hl > 0:
        mx, my = (hx + kx) / 2 + 20 * s, (hy + ky) / 2 - 30 * s
        rg = cairo.RadialGradient(mx, my, 10, mx, my, 190 * s); rg.add_color_stop_rgba(0, *GOLD, .45 * hl * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(mx, my, 190 * s, 0, 2 * math.pi); c.fill()
    o1 = (hx + 58 * s, hy - 40 * s); o2 = (hx + 58 * s, hy + 40 * s); ok = (kx, ky - 88 * s)
    bond(c, hx, hy, *o1, s, a, True); bond(c, hx, hy, *o2, s, a)
    bond(c, kx, ky, *ok, s, a, True)
    if tail_acid:
        tx, ty = pts[-1]; t1 = (tx - 58 * s, ty - 40 * s); t2 = (tx - 58 * s, ty + 40 * s)
        bond(c, tx, ty, *t1, s, a, True); bond(c, tx, ty, *t2, s, a)
    chain(c, x, y, n, s, T, a, wob)
    for p in (o1, o2, ok) + (((t1, t2)) if tail_acid else ()):
        sphere(c, p[0], p[1], 28 * s, OX_C, OX_D, a)
    return pts

def co2(c, x, y, s, T, a=1., label_a=0.):
    if a <= .01: return
    ang = .25 * math.sin(T * 1.7)
    dx, dy = math.cos(ang) * 58 * s, math.sin(ang) * 58 * s
    c.set_source_rgba(*tint(OX_D, .9), a); c.set_line_width(12 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x - dx, y - dy); c.line_to(x + dx, y + dy); c.stroke()
    sphere(c, x - dx, y - dy, 28 * s, OX_C, OX_D, a); sphere(c, x + dx, y + dy, 28 * s, OX_C, OX_D, a)
    sphere(c, x, y, BEAD * s, C_C, C_D, a)
    if label_a > 0: label(c, 'CO₂', x, y - 95 * s, OX_C, label_a, 40 * max(s, .7))

def coa(c, x, y, s, a=1., glow=0.):
    """CoA tag: a violet capsule (coenzyme A) drawn as a tag, not a face"""
    if a <= .01 or s <= .01: return
    w, h = 150 * s, 74 * s
    if glow > 0:
        rg = cairo.RadialGradient(x, y, 10, x, y, 170 * s); rg.add_color_stop_rgba(0, *COA_C, .5 * glow * a); rg.add_color_stop_rgba(1, *COA_C, 0)
        c.set_source(rg); c.arc(x, y, 170 * s, 0, 2 * math.pi); c.fill()
    c.save(); c.push_group()
    g = cairo.LinearGradient(0, y - h / 2, 0, y + h / 2); g.add_color_stop_rgb(0, *light(COA_C, .25)); g.add_color_stop_rgb(1, *tint(COA_C, .75))
    rrect(c, x - w / 2, y - h / 2, w, h, h / 2); c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*COA_D); c.set_line_width(5 * s); c.stroke()
    rrect(c, x - w / 2 + 10 * s, y - h / 2 + 6 * s, w - 20 * s, h * .3, h * .15); c.set_source_rgba(1, 1, 1, .25); c.fill()
    text(c, 'CoA', x, y + 15 * s, 42 * s, INK, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def acyl_coa(c, x, y, n, s, T, a=1., k=1., glow=0.):
    """n-carbon chain with CoA attached at its head (right). k: CoA attach progress"""
    if a <= .01: return
    pts = chain_pts(x, y, n, s)
    hx, hy = pts[0]
    tx = hx + 140 * s
    if k > 0:
        cx = lerp(tx + 160 * s, tx, eout(k))
        c.set_source_rgba(*COA_D, a * clamp(k * 2)); c.set_line_width(12 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(hx, hy); c.line_to(cx - 70 * s, hy); c.stroke()
    chain(c, x, y, n, s, T, a)
    if k > 0: coa(c, lerp(tx + 160 * s, tx, eout(k)), hy, s * .9, a * clamp(k * 2), glow)

def enzyme(c, x, y, s, a=1., T=0., chomp=0., flip=False):
    if a <= .01 or s <= .01: return
    c.save(); c.translate(x, y + 5 * math.sin(T * 1.6)); c.scale(-s if flip else s, s)
    c.push_group()
    contact(c, 0, 190, 300, .45)
    c.new_path()
    nw = 70 * (1 - .45 * chomp)
    c.move_to(-150, -nw)
    c.curve_to(-170, -150, -40, -190, 60, -170); c.curve_to(170, -150, 200, -40, 180, 40)
    c.curve_to(170, 150, 60, 190, -40, 170); c.curve_to(-140, 160, -170, 110, -150, nw)
    c.curve_to(-90, nw * .6, -90, -nw * .6, -150, -nw); c.close_path()
    g = cairo.RadialGradient(-40, -80, 20, 0, 0, 230); g.add_color_stop_rgb(0, *light(ENZ, .3)); g.add_color_stop_rgb(.6, *ENZ); g.add_color_stop_rgb(1, *ENZ_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(ENZ_D, .8)); c.set_line_width(7); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.set_source_rgba(1, 1, 1, .22); c.save(); c.translate(-10, -120); c.scale(1.6, .5); c.arc(0, 0, 40, 0, 2 * math.pi); c.restore(); c.fill()
    for px, py in ((40, -60), (90, 30), (10, 70), (110, -90)):
        c.set_source_rgba(*light(ENZ, .25), .5); c.arc(px, py, 10, 0, 2 * math.pi); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def token(c, x, y, s, reduced, T, a=1., glow=0.):
    """NAD+ carrier coin; reduced 0..1 morphs to NADH (gold)"""
    if a <= .01 or s <= .01: return
    col = mix(NADC, GOLD, reduced)
    if glow > 0:
        rg = cairo.RadialGradient(x, y, 20, x, y, 190 * s); rg.add_color_stop_rgba(0, *GOLD, .45 * glow * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, y, 190 * s, 0, 2 * math.pi); c.fill()
    c.save(); c.translate(x, y + 6 * math.sin(T * 2.2)); c.scale(s, s)
    contact(c, 0, 125, 190, .4 * a)
    sq = 1 - .25 * math.sin(math.pi * reduced) if 0 < reduced < 1 else 1
    c.scale(sq, 1)
    c.push_group()
    g = cairo.RadialGradient(-30, -40, 10, 0, 0, 105); g.add_color_stop_rgb(0, *light(col, .4)); g.add_color_stop_rgb(1, *tint(col, .7))
    c.arc(0, 0, 95, 0, 2 * math.pi); c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*tint(col, .55)); c.set_line_width(8); c.stroke()
    c.arc(0, 0, 74, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .25); c.set_line_width(3); c.stroke()
    text(c, 'NADH' if reduced >= .5 else 'NAD⁺', 0, 16, 44, INK, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def down_arrow(c, x, y0, y1, col, a, w=10):
    if a <= .01: return
    c.save(); c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x, y0); c.line_to(x, y1 - 14); c.stroke()
    c.new_path(); c.move_to(x - 20, y1 - 24); c.line_to(x, y1 + 4); c.line_to(x + 20, y1 - 24); c.close_path(); c.fill(); c.restore()

def right_arrow(c, x0, x1, y, col, a, w=10):
    if a <= .01: return
    c.save(); c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0, y); c.line_to(x1 - 14, y); c.stroke()
    c.new_path(); c.move_to(x1 - 24, y - 20); c.line_to(x1 + 4, y); c.line_to(x1 - 24, y + 20); c.close_path(); c.fill(); c.restore()

# ---- Krebs ring (our own simple track diagram); whole cycle
RING = ['Oxaloacetate', 'Citrate', 'Isocitrate', 'α-Ketoglutarate', 'Succinyl-CoA', 'Succinate', 'Fumarate', 'Malate']
RCX, RCY, RR = 490, 800, 200
def ring_pt(i, cx=RCX, cy=RCY, R=RR):
    an = -math.pi / 2 + i * 2 * math.pi / 8; return cx + math.cos(an) * R, cy + math.sin(an) * R

def ring(c, T, a=1., hi=1., gold=(), pulse=0., cx=RCX, cy=RCY, R=RR, names=True, nodes_hi=(), allgold=0.):
    """whole ring; segments draw in with sweep hi (0..1 over the whole ring); gold = highlighted segment indices"""
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(8):
        a0 = -math.pi / 2 + i * 2 * math.pi / 8 + .17; a1 = a0 + 2 * math.pi / 8 - .34
        kk = clamp(hi * 8 - i)
        if kk <= 0: continue
        o = i in gold
        if o and pulse > 0:
            c.set_source_rgba(*GOLD, .25 * pulse * a); c.set_line_width(40); c.new_path(); c.arc(cx, cy, R, a0, a1); c.stroke()
        col = mix((0.45, 0.52, 0.66), GOLD, max(allgold, 1. if o else 0.))
        c.set_source_rgba(*col, a * (1 if (o or allgold > .5) else .6)); c.set_line_width(14 if (o or allgold > .5) else 8)
        c.new_path(); c.arc(cx, cy, R, a0, a0 + (a1 - a0) * kk); c.stroke()
        if kk >= 1:
            ax, ay = cx + math.cos(a1) * R, cy + math.sin(a1) * R
            c.save(); c.translate(ax, ay); c.rotate(a1 + math.pi / 2); c.new_path(); c.move_to(12, 0); c.line_to(-14, -15); c.line_to(-14, 15); c.close_path()
            c.set_source_rgba(*col, a); c.fill(); c.restore()
    for i, nm in enumerate(RING):
        if clamp(hi * 8 - i + .5) <= 0: continue
        x, y = ring_pt(i, cx, cy, R); o = i in nodes_hi
        rg = cairo.RadialGradient(x, y, 0, x, y, 30); rg.add_color_stop_rgb(0, *light(GOLD if o else CARD, .3)); rg.add_color_stop_rgb(1, *(GOLD_D if o else CARD))
        c.arc(x, y, 20 if o else 15, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve()
        c.set_source_rgba(*(GOLD if o else (0.45, 0.52, 0.66)), a); c.set_line_width(4); c.stroke()
        if not names: continue
        an = -math.pi / 2 + i * 2 * math.pi / 8; ox = math.cos(an); oy = math.sin(an)
        lx, ly = x + ox * 40, y + oy * 40 + 11
        al = 'center' if abs(ox) < .3 else ('left' if ox > 0 else 'right')
        text(c, nm, lx, ly, 29 if o else 26, CREAM if o else (0.74, 0.79, 0.88), a * (1 if o else .85), 'xbold' if o else 'semi', align=al)
    c.restore()

def seg_mid(i, cx=RCX, cy=RCY, R=RR):
    return ring_pt(i + .5, cx, cy, R)

def acetyl_in(c, a=1., T=0., cx=RCX, cy=RCY, R=RR, s=1.):
    """acetyl-CoA (2C) feeding into the top of the ring"""
    if a <= .01: return
    x0, y0 = cx + 270 * s, cy - R - 130 * s
    text(c, 'acetyl-CoA · 2C', x0, y0 + 12 * s, 34 * s, COA_C, a, 'xbold')
    ex, ey = ring_pt(.5, cx, cy, R)
    curved_arrow(c, x0 - 60 * s, y0 + 36 * s, ex + 14 * s, ey - 14 * s, 25, COA_C, a * .95, 8 * s)

def gen_token(c, x, y, s, lab, col, T, a=1., glow=0.):
    """carrier / energy coin with a label (NADH gold, FADH2 violet, GTP green, ATP green)"""
    if a <= .01 or s <= .01: return
    if glow > 0:
        rg = cairo.RadialGradient(x, y, 20, x, y, 190 * s); rg.add_color_stop_rgba(0, *col, .45 * glow * a); rg.add_color_stop_rgba(1, *col, 0)
        c.set_source(rg); c.arc(x, y, 190 * s, 0, 2 * math.pi); c.fill()
    c.save(); c.translate(x, y + 6 * math.sin(T * 2.2 + x * .01)); c.scale(s, s)
    contact(c, 0, 125, 190, .4 * a)
    c.push_group()
    g = cairo.RadialGradient(-30, -40, 10, 0, 0, 105); g.add_color_stop_rgb(0, *light(col, .4)); g.add_color_stop_rgb(1, *tint(col, .7))
    c.arc(0, 0, 95, 0, 2 * math.pi); c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*tint(col, .55)); c.set_line_width(8); c.stroke()
    c.arc(0, 0, 74, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .25); c.set_line_width(3); c.stroke()
    text(c, lab, 0, 16, fit(c, lab, 44, 150), INK, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

FAD_C = (0.70, 0.62, 0.98)
def mito(c, x, y, rx, ry, a=1., T=0., glow=0.):
    """mitochondrion: outer membrane, folded inner membrane (cristae), matrix inside"""
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, x, y + ry + 30, rx * 2, .45)
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    g = cairo.LinearGradient(0, y - ry, 0, y + ry); g.add_color_stop_rgb(0, 0.98, 0.62, 0.52); g.add_color_stop_rgb(1, 0.70, 0.32, 0.30)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.50, 0.20, 0.20); c.set_line_width(6); c.stroke()
    c.save(); c.translate(x, y); c.scale(rx - 26, ry - 26); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    m = cairo.RadialGradient(x, y, 10, x, y, rx); m.add_color_stop_rgb(0, 0.42, 0.20, 0.26); m.add_color_stop_rgb(1, 0.30, 0.12, 0.18)
    c.set_source(m); c.fill()
    if glow > 0:
        c.save(); c.translate(x, y); c.scale(rx - 30, ry - 30); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*GOLD, .22 * glow); c.fill()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(16)
    n = 7
    for k in range(n):
        fx = -1 + (k + 1) * 2 / (n + 1)
        top = k % 2 == 0
        ex = math.sqrt(max(0, 1 - fx * fx)) * (ry - 26)
        y0 = y - ex if top else y + ex
        y1 = y0 + (1 if top else -1) * (ry - 26) * (1.15 + .1 * math.sin(T * 1.5 + k))
        xx = x + fx * (rx - 26)
        c.set_source_rgb(0.86, 0.46, 0.42); c.move_to(xx, y0); c.line_to(xx, y1); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def etc_box(c, x, y, w, h, a=1., glow=0.):
    if a <= .01: return
    card(c, x, y, w, h, a, CARD, TEAL if glow < .3 else GOLD)
    text(c, 'ETC', x + w / 2, y + 70, 58, TEAL, a, 'black')
    text(c, 'electron transport chain', x + w / 2, y + 112, fit(c, 'electron transport chain', 28, w - 40, 'semi'), SOFT, a, 'semi')
    for k in range(4):
        px = x + 50 + k * (w - 100) / 3
        sphere(c, px, y + h - 70, 30, TEAL, TEAL_D, a)


# ---- glycolysis pathway (our own simple vertical diagram); whole pathway
P_C, P_D = (0.98, 0.80, 0.36), (0.66, 0.48, 0.12)       # phosphate group
CX = 400; NY = (445, 690, 880, 1045); BX = 140          # node y's; branch offset

def phos(c, x, y, s, a=1.):
    sphere(c, x, y, 26 * s / .5 * .5, P_C, P_D, a)
    text(c, 'P', x, y + 10 * s / .5 * .5, 28 * s / .5 * .5, INK, a, 'black')

def hexsugar(c, x, y, s, T, a=1., ps=(), glow=0.):
    """six-carbon sugar ring drawn as six carbon beads; ps = corner indices carrying a phosphate"""
    if a <= .01 or s <= .01: return
    R = 62 * s / .5
    if glow > 0:
        rg = cairo.RadialGradient(x, y, 10, x, y, R * 2.4); rg.add_color_stop_rgba(0, *GOLD, .4 * glow * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, y, R * 2.4, 0, 2 * math.pi); c.fill()
    pts = [(x + R * math.cos(math.pi / 6 + k * math.pi / 3), y + R * math.sin(math.pi / 6 + k * math.pi / 3) + 3 * math.sin(T * 3 + k)) for k in range(6)]
    contact(c, x, y + R + 40 * s, R * 2.6, .35 * a)
    for k in ps:
        px, py = pts[k]; ox, oy = px + (px - x) * .75, py + (py - y) * .75
        c.set_source_rgba(*tint(P_D, .9), a); c.set_line_width(10 * s); c.move_to(px, py); c.line_to(ox, oy); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*tint(C_D, .9), a); c.set_line_width(16 * s)
    for k in range(6):
        c.move_to(*pts[k]); c.line_to(*pts[(k + 1) % 6]); c.stroke()
    for px, py in pts: sphere(c, px, py, BEAD * s, C_C, C_D, a)
    for k in ps:
        px, py = pts[k]; phos(c, px + (px - x) * .75, py + (py - y) * .75, s, a)

def tri(c, x, y, s, T, a=1., p=True):
    """three-carbon sugar phosphate (G3P): 3 beads, phosphate on the left end"""
    if a <= .01: return
    pts = chain(c, x, y, 3, s, T, a, shadow=False)
    if p and pts:
        tx, ty = pts[-1]; ox = tx - 62 * s / .5 * .5 * 1.6
        c.set_source_rgba(*tint(P_D, .9), a); c.set_line_width(10 * s); c.move_to(tx, ty); c.line_to(ox, ty); c.stroke()
        phos(c, ox, ty, s, a)

def pyruvate(c, x, y, s, T, a=1.):
    keto_acid(c, x, y, 3, s, T, a)

def lactate(c, x, y, s, T, a=1.):
    """3 carbons: carboxyl head (right) and an -OH on C2 (shown as one O bead with a small H)"""
    if a <= .01: return
    pts = chain_pts(x, y, 3, s); hx, hy = pts[0]; kx, ky = pts[1]
    o1 = (hx + 58 * s, hy - 40 * s); o2 = (hx + 58 * s, hy + 40 * s); ok = (kx, ky - 88 * s)
    bond(c, hx, hy, *o1, s, a, True); bond(c, hx, hy, *o2, s, a); bond(c, kx, ky, *ok, s, a)
    chain(c, x, y, 3, s, T, a)
    for p in (o1, o2, ok): sphere(c, p[0], p[1], 28 * s, OX_C, OX_D, a)
    sphere(c, ok[0] + 34 * s, ok[1] - 30 * s, 16 * s, (0.92, 0.94, 0.98), (0.55, 0.58, 0.66), a)

def varrow(c, x0, y0, x1, y1, col, a, w=8):
    curved_arrow(c, x0, y0, x1, y1, 0, col, a, w)

def pathway(c, T, a=1., hi=1., inv=0., pay=0., pfk=0., names=1., energy=1., dim_e=0., pyr_off=0.):
    """whole glycolysis pathway: glucose -> F-1,6-BP -> 2 x G3P -> 2 pyruvate. hi: draw-in progress 0..1"""
    if a <= .01: return
    k = [clamp(hi * 4 - i) for i in range(4)]
    s = .58
    # arrows
    A = (0.62, 0.68, 0.80)
    if k[1] > 0:
        col = mix(A, RED, max(inv, pfk))
        varrow(c, CX, NY[0] + 78, CX, lerp(NY[0] + 78, NY[1] - 80, eout(k[1])), col, a * (.9 + .1 * pfk), 9 + 5 * max(inv, pfk))
    if k[2] > 0:
        for sg in (-1, 1):
            varrow(c, CX + sg * 40, NY[1] + 80, lerp(CX + sg * 40, CX + sg * BX, eout(k[2])), lerp(NY[1] + 80, NY[2] - 50, eout(k[2])), A, a * .9, 8)
    if k[3] > 0:
        for sg in (-1, 1):
            varrow(c, CX + sg * BX, NY[2] + 50, CX + sg * BX, lerp(NY[2] + 50, NY[3] - 72, eout(k[3])), mix(A, GREEN_OK, pay), a * .9, 9 + 5 * pay)
    # nodes
    hexsugar(c, CX, NY[0], .5 * (.8 + .2 * back(k[0])), T, a * clamp(k[0] * 2), glow=inv * .6)
    hexsugar(c, CX, NY[1], .5 * (.8 + .2 * back(k[1])), T, a * clamp(k[1] * 2), ps=(2, 5), glow=inv * .6)
    for sg in (-1, 1):
        tri(c, CX + sg * BX + 20, NY[2], .48 * (.8 + .2 * back(k[2])), T, a * clamp(k[2] * 2))
        pyruvate(c, CX + sg * BX - 10, NY[3], .48 * (.8 + .2 * back(k[3])), T, a * clamp(k[3] * 2))
    if pay > 0:
        for sg in (-1, 1):
            spark(c, CX + sg * BX, (NY[2] + NY[3]) / 2, 8, GREEN_OK, pay * (.6 + .4 * math.sin(T * 6 + sg)))
    # names
    na = a * names
    text(c, 'glucose · 6C', CX + 115, NY[0] + 12, 34, CREAM, na * clamp(k[0] * 2), 'xbold', align='left')
    text(c, 'fructose-1,6-BP · 6C', CX + 115, NY[1] + 12, 32, CREAM, na * clamp(k[1] * 2), 'xbold', align='left')
    text(c, '2 × G3P · 3C', CX, NY[2] + 92, 30, SOFT, na * clamp(k[2] * 2), 'xbold')
    text(c, '2 pyruvate · 3C', CX, NY[3] + 88, 40, GOLD, a * clamp(k[3] * 2) * (1 - pyr_off), 'black')
    # energy column (right)
    ea = a * energy * (1 - .55 * dim_e)
    ki = clamp(k[1] * 2) * ea
    text(c, 'INVESTMENT', 830, NY[0] + 70, 24, (0.80, 0.70, 0.72), ki, 'xbold', spacing=3)
    pill(c, '−2 ATP', 830, NY[0] + 120, 40, RED, CREAM, ki, 1 + .12 * math.sin(math.pi * clamp(inv * 1.0)) * (inv < 1))
    kp = clamp(k[3] * 2) * ea
    text(c, 'PAYOFF', 830, NY[2] + 40, 24, (0.70, 0.85, 0.72), kp, 'xbold', spacing=3)
    pill(c, '+4 ATP', 830, NY[2] + 92, 40, GREEN_OK, INK, kp)
    pill(c, '+2 NADH', 830, NY[2] + 168, 40, GOLD, INK, kp)

def pfk_chip(c, x, y, a=1., sc=1., glow=0.):
    if a <= .01: return
    if glow > 0:
        rg = cairo.RadialGradient(x, y, 10, x, y, 160); rg.add_color_stop_rgba(0, *RED, .45 * glow * a); rg.add_color_stop_rgba(1, *RED, 0)
        c.set_source(rg); c.arc(x, y, 160, 0, 2 * math.pi); c.fill()
    enzyme(c, x, y, .32 * sc, a, 0)
    pill(c, 'PFK-1', x, y + 4, 34, TEAL, CREAM, a, sc)

def cell(c, x, y, rx, ry, a=1., T=0., glow=0.):
    """a plain animal cell: membrane, cytosol, nucleus, two mitochondria"""
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, x, y + ry + 30, rx * 2, .45)
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    g = cairo.RadialGradient(x - rx * .3, y - ry * .3, 20, x, y, rx * 1.1)
    g.add_color_stop_rgb(0, 0.26, 0.40, 0.52); g.add_color_stop_rgb(1, 0.13, 0.22, 0.32)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.55, 0.78, 0.92); c.set_line_width(9); c.stroke()
    if glow > 0:
        c.save(); c.translate(x, y); c.scale(rx - 8, ry - 8); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*GOLD, .22 * glow); c.fill()
    nx, ny = x - rx * .48, y - ry * .38
    rg = cairo.RadialGradient(nx - 20, ny - 20, 5, nx, ny, 95); rg.add_color_stop_rgb(0, 0.72, 0.58, 0.92); rg.add_color_stop_rgb(1, 0.40, 0.28, 0.62)
    c.arc(nx, ny, 82, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve(); c.set_source_rgb(0.30, 0.20, 0.48); c.set_line_width(5); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    mito(c, x + rx * .52, y + ry * .45, 95, 50, a * .95, T)
    mito(c, x - rx * .55, y + ry * .50, 80, 42, a * .95, T + 1)

def o2(c, x, y, s, a=1.):
    if a <= .01: return
    bond(c, x - 34 * s, y, x + 34 * s, y, s, a, True)
    sphere(c, x - 34 * s, y, 32 * s, OX_C, OX_D, a); sphere(c, x + 34 * s, y, 32 * s, OX_C, OX_D, a)

def xmark(c, x, y, r, a):
    if a <= .01: return
    c.save(); c.translate(x, y); c.set_source_rgba(*RED, a); c.set_line_width(16); c.set_line_cap(cairo.LINE_CAP_ROUND)
    d = r * eout(a); c.move_to(-d, -d); c.line_to(d, d); c.move_to(d, -d); c.line_to(-d, d); c.stroke(); c.restore()

# ---- HUD: PDH bookkeeping (per pyruvate)
HUD_Y = 1395
def hud(c, vals, pops, a):
    if a <= .01: return
    names = [('ACETYL-CoA', COA_C), ('CO₂', OX_C), ('NADH', GOLD)]
    w, g = 280, 24; x0 = (W - (3 * w + 2 * g)) / 2
    text(c, 'PER PYRUVATE', W / 2, HUD_Y - 14, 22, (0.70, 0.75, 0.86), .9 * a, 'xbold', spacing=3)
    for i, ((nm, col), v, p) in enumerate(zip(names, vals, pops)):
        x = x0 + i * (w + g); y = HUD_Y
        c.save(); c.push_group()
        rrect(c, x, y, w, 92, 20); c.set_source_rgba(*tint(CARD, .9), .92); c.fill_preserve()
        c.set_source_rgba(*col, .55 + .45 * p); c.set_line_width(3 + 3 * p); c.stroke()
        text(c, nm, x + 22, y + 58, fit(c, nm, 30, 170), col, 1, 'black', align='left')
        text(c, str(v), x + w - 26, y + 66, 52, CREAM if v == 0 else col, 1, 'black', align='right', sc=1 + .35 * p)
        c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def badge(c, a):
    if a <= .01: return
    pill(c, 'MCAT · BIOCHEM', W / 2, 272, 26, TEAL, CREAM, a)

def _pop(u, t): return math.sin(math.pi * seg(u, t, t + .5))
def hud_state(b, u):
    """(alpha, (acetyl-CoA, CO2, NADH), pops) per pyruvate: 1 acetyl-CoA, 1 CO2, 1 NADH."""
    bid = b['id']
    if bid == 'answer':
        tc, tcoa, tn = wt(b, 'co2'), wt(b, 'coa'), wt(b, 'nadh')
        return seg(u, .1, .5), ((1 if u >= tcoa else 0), (1 if u >= tc else 0), (1 if u >= tn else 0)), \
            (_pop(u, tcoa), _pop(u, tc), _pop(u, tn))
    if bid in ('hook2', 'cofactors', 'vitamin', 'control'): return 1., (1, 1, 1), (0, 0, 0)
    return None

def pdh(c, x, y, s, a=1., T=0., glow=0., col=None, lab=True, dim=0.):
    """the PDH complex: drawn as a big multi-lobed enzyme with a PDH tag"""
    if a <= .01 or s <= .01: return
    if glow > 0:
        rg = cairo.RadialGradient(x, y, 10, x, y, 300 * s); rg.add_color_stop_rgba(0, *(col or GOLD), .45 * glow * a); rg.add_color_stop_rgba(1, *(col or GOLD), 0)
        c.set_source(rg); c.arc(x, y, 300 * s, 0, 2 * math.pi); c.fill()
    enzyme(c, x, y, s, a * (1 - .55 * dim), T)
    if dim > 0:
        c.save(); c.translate(x, y); c.scale(s, s); c.new_path(); c.arc(0, 0, 175, 0, 2 * math.pi); c.set_source_rgba(0.35, 0.37, 0.42, .55 * dim * a); c.fill(); c.restore()
    if lab: pill(c, 'PDH', x, y + 6 * s / .5, 40 * max(s / .5, .7) if s < .5 else 44, GOLD, INK, a)

def bridge(c, T, a=1., kg=1., kp=1., kk=1., glow=0., y=760, dim=0., names=1.):
    """the whole picture: glycolysis (cytosol) -> PDH -> Krebs cycle (matrix)"""
    if a <= .01: return
    hi = 1 - .6 * dim
    # glycolysis card
    card(c, 50, y - 170, 290, 340, a * kg, CARD, (0.45, 0.52, 0.66))
    text(c, 'GLYCOLYSIS', 195, y - 120, fit(c, 'GLYCOLYSIS', 36, 260), CREAM, a * kg * hi, 'black')
    hexsugar(c, 195, y - 30, .26, T, a * kg * hi)
    down_arrow(c, 195, y + 10, y + 62, SOFT, a * kg * hi * .8, 6)
    pyruvate(c, 205, y + 105, .26, T, a * kg * hi)
    text(c, 'pyruvate', 195, y + 150, 26, GOLD, a * kg * hi * names, 'xbold')
    # arrows
    right_arrow(c, 350, 405, y, CREAM, a * kp * .8, 8)
    right_arrow(c, 672, 728, y, CREAM, a * kk * .8, 8)
    # PDH
    pdh(c, 540, y, .42, a * kp, T, glow)
    text(c, 'the bridge', 540, y + 128, 28, GOLD, a * kp * names, 'xbold')
    # Krebs
    ring(c, T, a * kk * hi, 1., cx=860, cy=y, R=112, names=False, allgold=.35)
    text(c, 'KREBS', 860, y - 2, 34, GOLD, a * kk * hi, 'black'); text(c, 'CYCLE', 860, y + 36, 34, GOLD, a * kk * hi, 'black')
    text(c, 'acetyl-CoA in', 860, y + 170, 26, COA_C, a * kk * hi * names, 'xbold')


def hud_state(b, u): return None

# ---- ETC kit (ep031): membrane, complexes, ATP synthase, H+, electrons, water, lungs
H_C, H_D = (0.45, 0.86, 0.95), (0.16, 0.48, 0.58)        # proton bead
HW_C, HW_D = (0.93, 0.95, 0.99), (0.55, 0.58, 0.66)      # hydrogen atom in water
CPLX = [(TEAL, TEAL_D), (FAD_C, (0.40, 0.33, 0.70)), (TEAL, TEAL_D), ((0.40, 0.70, 0.95), (0.16, 0.36, 0.60))]
MY0, MY1 = 690, 790                                      # inner membrane band (whole-chain view)
CXS = [140, 300, 460, 620]; SYX = 815                    # complex I-IV x, ATP synthase x
NADH_P = (140, 975); FADH_P = (300, 1000); O2_P = (600, 980); H2O_P = (705, 1045)

def hplus(c, x, y, s=1., a=1.):
    if a <= .01: return
    sphere(c, x, y, 21 * s, H_C, H_D, a)
    text(c, 'H⁺', x, y + 8 * s, 21 * s, INK, a, 'black')

def electron(c, x, y, a=1., r=9):
    if a <= .01: return
    spark(c, x, y, r, GOLD, a)

def water(c, x, y, s=1., a=1.):
    if a <= .01: return
    for sg in (-1, 1):
        hx, hy = x + sg * 34 * s, y + 26 * s
        c.set_source_rgba(*tint(OX_D, .95), a); c.set_line_width(9 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(x, y); c.line_to(hx, hy); c.stroke()
    for sg in (-1, 1): sphere(c, x + sg * 34 * s, y + 26 * s, 18 * s, HW_C, HW_D, a)
    sphere(c, x, y, 30 * s, OX_C, OX_D, a)

def membrane(c, y0, y1, x0=40, x1=1040, a=1., glow=0.):
    if a <= .01: return
    c.save()
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgba(0, 0.86, 0.62, 0.48, a); g.add_color_stop_rgba(.5, 0.55, 0.36, 0.30, a)
    g.add_color_stop_rgba(1, 0.86, 0.62, 0.48, a)
    rrect(c, x0, y0, x1 - x0, y1 - y0, 18); c.set_source(g); c.fill()
    if glow > 0:
        rrect(c, x0 - 6, y0 - 6, x1 - x0 + 12, y1 - y0 + 12, 22); c.set_source_rgba(*GOLD, .5 * glow * a); c.set_line_width(6); c.stroke()
    for x in range(int(x0) + 14, int(x1) - 6, 26):
        for yy in (y0 + 11, y1 - 11):
            c.set_source_rgba(0.98, 0.80, 0.62, a); c.arc(x, yy, 10, 0, 2 * math.pi); c.fill()
    c.restore()

def protein(c, x, y0, y1, w, col, dark, lab, a=1., glow=0., T=0., sc=1.):
    if a <= .01 or sc <= .01: return
    c.save(); cx, cy = x, (y0 + y1) / 2; c.translate(cx, cy); c.scale(sc, sc); c.translate(-cx, -cy)
    if glow > 0:
        rg = cairo.RadialGradient(x, cy, 10, x, cy, w * 1.3); rg.add_color_stop_rgba(0, *GOLD, .45 * glow * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, cy, w * 1.3, 0, 2 * math.pi); c.fill()
    c.push_group()
    h = y1 - y0; wb = 4 * math.sin(T * 2 + x)
    c.new_path(); c.move_to(x - w / 2, y0 + h * .2)
    c.curve_to(x - w / 2, y0 - 10, x - w * .1, y0 - 18 + wb, x + w * .2, y0 - 4)
    c.curve_to(x + w / 2 + 6, y0 + 6, x + w / 2, y0 + h * .4, x + w / 2 - 4, cy)
    c.curve_to(x + w / 2 + 8, y1 - h * .2, x + w * .3, y1 + 14, x, y1 + 6 - wb)
    c.curve_to(x - w * .35, y1 + 14, x - w / 2 - 8, y1 - h * .25, x - w / 2, y0 + h * .2); c.close_path()
    g = cairo.LinearGradient(x - w / 2, y0, x + w / 2, y1); g.add_color_stop_rgb(0, *light(col, .3)); g.add_color_stop_rgb(.6, *col); g.add_color_stop_rgb(1, *dark)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(dark, .8)); c.set_line_width(5); c.stroke()
    c.set_source_rgba(1, 1, 1, .2); c.save(); c.translate(x - w * .12, y0 + h * .16); c.scale(1.5, .5); c.arc(0, 0, w * .16, 0, 2 * math.pi); c.restore(); c.fill()
    if lab: text(c, lab, x, cy + 16, fit(c, lab, 46, w - 16), INK, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def synthase(c, x, y0, y1, s=1., a=1., rot=0., glow=0., lab=True):
    """ATP synthase: F0 ring spanning the membrane (y0..y1), stalk, F1 knob below in the matrix"""
    if a <= .01: return
    c.save(); c.push_group()
    ym = (y0 + y1) / 2; rw = 70 * s
    if glow > 0:
        rg = cairo.RadialGradient(x, ym + 110 * s, 10, x, ym + 110 * s, 230 * s); rg.add_color_stop_rgba(0, *GREEN_OK, .4 * glow); rg.add_color_stop_rgba(1, *GREEN_OK, 0)
        c.set_source(rg); c.arc(x, ym + 110 * s, 230 * s, 0, 2 * math.pi); c.fill()
    # stalk
    c.set_source_rgb(0.62, 0.66, 0.78); c.rectangle(x - 12 * s, y1 - 6, 24 * s, 95 * s); c.fill()
    # F0 ring: rotating segments
    for k in range(8):
        ph = (k / 8 + rot) % 1; px = x + math.cos(ph * 2 * math.pi) * rw * .8; depth = math.sin(ph * 2 * math.pi)
        col = mix((0.40, 0.75, 0.55), (0.25, 0.50, 0.38), (1 - depth) / 2)
        c.save(); c.translate(px, ym); rrect(c, -15 * s, -(y1 - y0) / 2 - 6, 30 * s, (y1 - y0) + 12, 12 * s)
        c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(0.15, 0.32, 0.24); c.set_line_width(3); c.stroke(); c.restore()
    # F1 head
    hy = y1 + 95 * s + 70 * s
    g = cairo.RadialGradient(x - 30 * s, hy - 30 * s, 10, x, hy, 100 * s); g.add_color_stop_rgb(0, *light(GREEN_OK, .35)); g.add_color_stop_rgb(1, 0.18, 0.48, 0.28)
    c.save(); c.translate(x, hy); c.scale(1, .82); c.arc(0, 0, 88 * s, 0, 2 * math.pi); c.restore()
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.12, 0.34, 0.20); c.set_line_width(5); c.stroke()
    for k in range(6):
        an = k * math.pi / 3 + rot * 2 * math.pi * .3
        c.set_source_rgba(1, 1, 1, .18); c.arc(x + math.cos(an) * 48 * s, hy + math.sin(an) * 38 * s, 16 * s, 0, 2 * math.pi); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def lungs(c, x, y, s=1., br=0., a=1., T=0.):
    """two lungs + trachea, drawn plainly; br 0..1 breath (inflate)"""
    if a <= .01 or s <= .01: return
    c.save(); c.translate(x, y); c.scale(s * (1 + .05 * br), s * (1 + .04 * br)); c.push_group()
    contact(c, 0, 330, 560, .45)
    c.set_source_rgb(0.86, 0.72, 0.74); rrect(c, -26, -330, 52, 180, 22); c.fill()
    for k in range(5): c.set_source_rgba(0.62, 0.46, 0.50, 1); c.rectangle(-26, -315 + k * 34, 52, 7); c.fill()
    for sg in (-1, 1):
        c.new_path(); c.move_to(sg * 30, -170)
        c.curve_to(sg * 150, -230, sg * 270, -120, sg * 260, 60); c.curve_to(sg * 255, 220, sg * 220, 300, sg * 120, 290)
        c.curve_to(sg * 50, 285, sg * 40, 200, sg * 45, 80); c.curve_to(sg * 50, -20, sg * 25, -120, sg * 30, -170); c.close_path()
        g = cairo.RadialGradient(sg * 120, -40, 20, sg * 150, 60, 300); g.add_color_stop_rgb(0, 0.99, 0.68, 0.70); g.add_color_stop_rgb(.7, 0.88, 0.42, 0.48); g.add_color_stop_rgb(1, 0.62, 0.22, 0.30)
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.50, 0.18, 0.24); c.set_line_width(7); c.stroke()
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(0.98, 0.84, 0.84, .7); c.set_line_width(12)
        c.move_to(0, -160); c.curve_to(sg * 40, -120, sg * 90, -80, sg * 120, -10); c.stroke()
        c.set_line_width(7)
        for (ax, ay, bx, by) in ((120, -10, 180, 60), (120, -10, 110, 120), (180, 60, 210, 150), (110, 120, 150, 210)):
            c.move_to(sg * ax, ay); c.line_to(sg * bx, by); c.stroke()
        c.set_source_rgba(1, 1, 1, .16); c.save(); c.translate(sg * 170, -80); c.scale(.6, 1.2); c.arc(0, 0, 40, 0, 2 * math.pi); c.restore(); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def path_pts():
    """electron path: NADH -> I -> Q -> III -> cyt c -> IV -> O2"""
    q = (380, MY1 - 30); cyt = (540, MY0 - 30)
    return [NADH_P, (CXS[0], MY1 + 40), (CXS[0], (MY0 + MY1) / 2), q, (CXS[2], (MY0 + MY1) / 2), cyt, (CXS[3], (MY0 + MY1) / 2), (CXS[3], MY1 + 60), O2_P]

def along(pts, p):
    L = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]; tot = sum(L); d = p * tot
    for i, l in enumerate(L):
        if d <= l or i == len(L) - 1:
            f = d / l if l else 0; return lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f)
        d -= l

HPOS = [(RNG.uniform(90, 760), RNG.uniform(470, 660)) for _ in range(40)]
def chain_view(c, T, a=1., build=1., flow=0., pump=0., synth=0., o2=1., stop=0., names=1., nadh=1., fadh=1., hcount=None, mem_glow=0., atp_x=0.):
    """the WHOLE chain on the inner mitochondrial membrane: complexes I-IV, Q, cyt c, ATP synthase, NADH/FADH2 in, O2 -> H2O out"""
    if a <= .01: return
    na = a * names
    text(c, 'INTERMEMBRANE SPACE', 90, 455, 24, (0.74, 0.80, 0.90), na * .9, 'xbold', align='left', spacing=2)
    text(c, 'MATRIX', 90, 1150, 24, (0.74, 0.80, 0.90), na * .9, 'xbold', align='left', spacing=2)
    membrane(c, MY0, MY1, a=a * clamp(build * 3), glow=mem_glow)
    if mem_glow > 0: text(c, 'inner membrane', 540, MY0 - 14 if False else MY1 + 40, 30, GOLD, a * mem_glow, 'xbold')
    # electron path (dashed)
    pts = path_pts()
    c.save(); c.set_source_rgba(*GOLD, .45 * a * clamp(build * 2 - 1)); c.set_line_width(4); c.set_dash([8, 10]); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.stroke(); c.move_to(*FADH_P); c.line_to(CXS[1], MY1 + 20); c.line_to(380, MY1 - 30); c.stroke(); c.restore()
    labs = ['I', 'II', 'III', 'IV']
    for i, x in enumerate(CXS):
        k = clamp(build * 5 - i)
        if k <= 0: continue
        y0, y1 = (MY0 - 70, MY1 + 70) if i != 1 else (MY0 + 30, MY1 + 70)
        jam = stop * (1 if i == 3 else .6)
        protein(c, x, y0, y1, 120 if i != 1 else 100, *(CPLX[i] if jam < .5 else (RED, tint(RED, .5))), labs[i], a * clamp(k * 2), T=T, sc=.7 + .3 * back(k))
    kq = clamp(build * 5 - 2.5)
    sphere(c, 380, MY1 - 30, 22, GOLD, GOLD_D, a * kq); text(c, 'Q', 380, MY1 - 22, 24, INK, a * kq, 'black')
    sphere(c, 540, MY0 - 30, 22, (0.96, 0.55, 0.45), (0.62, 0.25, 0.20), a * kq); text(c, 'c', 540, MY0 - 23, 26, INK, a * kq, 'black')
    ks = clamp(build * 5 - 4)
    synthase(c, SYX, MY0, MY1, .95, a * clamp(ks * 2), rot=T * .6 * synth * (1 - stop), glow=synth * (1 - stop) * .6)
    text(c, 'ATP synthase', SYX - 25, MY0 - 95, 28, GREEN_OK, na * clamp(ks * 2), 'xbold')
    # carriers in
    gen_token(c, NADH_P[0], NADH_P[1], .42, 'NADH', GOLD, T, a * nadh)
    gen_token(c, FADH_P[0], FADH_P[1] + 10, .36, 'FADH₂', FAD_C, T, a * fadh)
    # oxygen out
    if o2 > 0:
        o2_(c, O2_P[0], O2_P[1], .8, a * o2)
        text(c, 'O₂', O2_P[0] - 70, O2_P[1] + 12, 36, OX_C, na * o2, 'black')
    # electrons flowing
    if flow > 0:
        for j in range(7):
            p = (T * .22 + j / 7) % 1
            if stop > 0: p = min(p, .55 + .3 * (j / 7)) * (1 - stop) + (.5 + .05 * j) * stop
            ex, ey = along(pts, p); electron(c, ex, ey, a * flow * (1 - .5 * stop), 9)
    # H+ pumped by I, III, IV
    nh = len(HPOS) if hcount is None else int(hcount)
    for i, (hx, hy) in enumerate(HPOS[:nh]):
        hplus(c, hx + 6 * math.sin(T * 1.3 + i), hy + 5 * math.cos(T * 1.1 + i), .85, a * pump)
    if pump > 0 and stop < .5:
        for i in (0, 2, 3):
            for j in range(2):
                p = (T * .5 + j / 2 + i * .13) % 1
                hplus(c, CXS[i], lerp(MY1 + 60, MY0 - 110, p), .75, a * pump * math.sin(math.pi * p))
    if synth > 0 and stop < .5:
        for j in range(3):
            p = (T * .6 + j / 3) % 1
            hplus(c, SYX + 50, lerp(MY0 - 60, MY1 + 70, p), .7, a * synth * math.sin(math.pi * p))
        for j in range(2):
            p = (T * .4 + j / 2) % 1
            gen_token(c, SYX + lerp(0, 60, p), lerp(MY1 + 230, MY1 + 330, p), .28, 'ATP', GREEN_OK, T, a * synth * math.sin(math.pi * p))

def o2_(c, x, y, s, a=1.): o2(c, x, y, s, a)

# ---- hemoglobin kit (ep035): red blood cells, hemoglobin tetramer with 4 hemes, muscle + capillary, O2 curve
RBC_C, RBC_D = (0.90, 0.24, 0.26), (0.50, 0.07, 0.10)
ALPHA_C, ALPHA_D = (0.88, 0.30, 0.34), (0.50, 0.10, 0.14)
BETA_C, BETA_D = (0.96, 0.52, 0.42), (0.60, 0.22, 0.16)
MUS_C, MUS_D = (0.78, 0.33, 0.38), (0.42, 0.12, 0.17)
HEAT_C = (1.0, 0.62, 0.30)

def rbc(c, x, y, s=1., a=1., tilt=0., o2n=0):
    """red blood cell: biconcave disc seen at an angle (no face); o2n small O2 dots riding on it"""
    if a <= .01 or s <= .01: return
    c.save(); c.translate(x, y); c.rotate(tilt); c.push_group()
    contact(c, 0, 44 * s, 130 * s, .35)
    c.save(); c.scale(62 * s, 40 * s); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    g = cairo.RadialGradient(-20 * s, -16 * s, 4 * s, 0, 0, 70 * s)
    g.add_color_stop_rgb(0, *light(RBC_C, .35)); g.add_color_stop_rgb(.6, *RBC_C); g.add_color_stop_rgb(1, *RBC_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(RBC_D, .85)); c.set_line_width(max(2, 5 * s)); c.stroke()
    c.save(); c.translate(0, 3 * s); c.scale(32 * s, 17 * s); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    d = cairo.RadialGradient(0, 6 * s, 2, 0, 3 * s, 34 * s); d.add_color_stop_rgb(0, *tint(RBC_C, .78)); d.add_color_stop_rgb(1, *tint(RBC_C, .95))
    c.set_source(d); c.fill()
    c.set_source_rgba(1, 1, 1, .45); c.save(); c.translate(-30 * s, -20 * s); c.scale(1, .5); c.arc(0, 0, 9 * s, 0, 2 * math.pi); c.restore(); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    for k in range(o2n):
        an = -2.3 + k * .55
        o2(c, x + math.cos(an) * 66 * s, y + math.sin(an) * 46 * s - 6 * s, .2 * s, a)

HB_POS = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
def hemoglobin(c, x, y, s=1., a=1., T=0., bound=(0, 0, 0, 0), glow=0., hemes_lab=0.):
    """hemoglobin tetramer: 2 alpha + 2 beta globins, each with a heme (flat disc + iron); bound[i] 0..1 brings O2 onto heme i"""
    if a <= .01 or s <= .01: return
    if glow > 0:
        rg = cairo.RadialGradient(x, y, 10, x, y, 230 * s); rg.add_color_stop_rgba(0, *GOLD, .4 * glow * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, y, 230 * s, 0, 2 * math.pi); c.fill()
    contact(c, x, y + 150 * s, 300 * s, .4 * a)
    nb = sum(1 for b in bound if b > .9)
    sq = 1 - .04 * nb                                  # subunits pull a little tighter as O2 binds (T -> R)
    order = [0, 1, 2, 3]
    for i in order:
        sx, sy = HB_POS[i]
        cx_, cy_ = x + sx * 54 * s * sq, y + sy * 50 * s * sq + 3 * s * math.sin(T * 2 + i)
        col, dk = (ALPHA_C, ALPHA_D) if i in (0, 3) else (BETA_C, BETA_D)
        sphere(c, cx_, cy_, 66 * s, col, dk, a)
    for i in order:
        sx, sy = HB_POS[i]
        hx, hy = x + sx * 84 * s * sq, y + sy * 72 * s * sq
        c.save(); c.translate(hx, hy); c.rotate(math.atan2(sy, sx) + math.pi / 2)
        rrect(c, -22 * s, -8 * s, 44 * s, 16 * s, 7 * s); c.set_source_rgba(0.36, 0.10, 0.10, a); c.fill()
        c.restore()
        sphere(c, hx, hy, 8 * s, GOLD, GOLD_D, a)
        b = bound[i]
        if b > .01:
            e = eout(b); dx, dy = sx / 1.414, sy / 1.414
            o2(c, hx + dx * (40 + 160 * (1 - e)) * s, hy + dy * (40 + 160 * (1 - e)) * s, .34 * s, a * clamp(b * 3))
    if hemes_lab > 0:
        text(c, 'heme', x + 150 * s, y - 128 * s, 26 * max(s, .8), GOLD, a * hemes_lab, 'xbold')

def wavy(c, x, y, h, col, a, T, ph=0.):
    if a <= .01: return
    c.save(); c.set_source_rgba(*col, a); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x, y)
    for k in range(1, 21):
        t = k / 20; c.line_to(x + 12 * math.sin(t * 9 + T * 6 + ph), y - h * t)
    c.stroke(); c.restore()

CAP_Y0 = 640                                            # capillary centre (moment scene)
def capillary(c, T, a=1., y=CAP_Y0, speed=1., o2n=3):
    if a <= .01: return
    c.save(); c.push_group()
    rrect(c, -40, y - 78, W + 80, 156, 78)
    g = cairo.LinearGradient(0, y - 78, 0, y + 78); g.add_color_stop_rgb(0, 0.55, 0.20, 0.26); g.add_color_stop_rgb(.5, 0.40, 0.12, 0.18); g.add_color_stop_rgb(1, 0.30, 0.08, 0.13)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.86, 0.55, 0.58); c.set_line_width(6); c.stroke()
    rrect(c, -30, y - 70, W + 60, 22, 11); c.set_source_rgba(1, 1, 1, .08); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    for j in range(6):
        p = (T * .11 * speed + j / 6) % 1
        rbc(c, lerp(-120, W + 120, p), y + 8 * math.sin(j * 1.7 + T), .82, a, .15 * math.sin(j + T * .8), o2n)
    text(c, 'capillary', 900, y - 98, 28, (0.90, 0.66, 0.70), a * .9, 'xbold')

def muscle(c, x, y, w, h, T, a=1., work=1.):
    """skeletal muscle belly: striated fibres, contracting while it works"""
    if a <= .01: return
    k = 1 + .05 * work * math.sin(T * 9)
    c.save(); c.translate(x, y); c.scale(1 / k ** .5, k); c.push_group()
    contact(c, 0, h / 2 + 40, w * .9, .45)
    def body():
        c.new_path(); c.move_to(-w / 2, 0)
        c.curve_to(-w / 3, -h * .62, w / 3, -h * .62, w / 2, 0); c.curve_to(w / 3, h * .62, -w / 3, h * .62, -w / 2, 0); c.close_path()
    body()
    g = cairo.LinearGradient(0, -h / 2, 0, h / 2); g.add_color_stop_rgb(0, *light(MUS_C, .2)); g.add_color_stop_rgb(.6, *MUS_C); g.add_color_stop_rgb(1, *MUS_D)
    c.set_source(g); c.fill_preserve(); c.save(); c.clip()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(-5, 6):
        c.set_source_rgba(1, .85, .85, .13); c.set_line_width(5)
        c.move_to(-w / 2, i * h / 11); c.curve_to(-w / 4, i * h / 11 * 1.2, w / 4, i * h / 11 * 1.2, w / 2, i * h / 11); c.stroke()
    for i in range(-24, 25):
        c.set_source_rgba(0.35, 0.08, 0.12, .22); c.set_line_width(3)
        c.move_to(i * w / 50, -h); c.line_to(i * w / 50, h); c.stroke()
    c.restore()
    body(); c.set_source_rgb(*tint(MUS_D, .8)); c.set_line_width(7); c.stroke()
    c.set_source_rgba(1, 1, 1, .12); c.save(); c.translate(-w * .12, -h * .28); c.scale(1, .25); c.arc(0, 0, w * .25, 0, 2 * math.pi); c.restore(); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

MUS_Y = 960
def moment_scene(c, u, T, a=1., work=1., extra=0., wastes=0.):
    """capillary over a working leg muscle; O2 drops from the blood into the muscle (more when extra > 0)"""
    muscle(c, 540, MUS_Y, 900, 300, T, a, work)
    text(c, 'leg muscle', 540, MUS_Y + 8, 34, light(MUS_C, .55), a * .85, 'xbold')
    if wastes > 0:
        for j in range(3):
            p = (T * .5 + j / 3) % 1
            wavy(c, 220 + j * 300, MUS_Y - 150 - 20 * p, 90, HEAT_C, a * wastes * .6 * math.sin(math.pi * p), T, j)
        for j in range(4):
            p = (T * .45 + j / 4 + .1) % 1
            xx = 300 + j * 170; yy = lerp(MUS_Y - 160, CAP_Y0 + 60, p)
            if j % 2 == 0: co2(c, xx, yy, .3, T, a * wastes * math.sin(math.pi * p))
            else: hplus(c, xx, yy, 1.1, a * wastes * math.sin(math.pi * p))
    capillary(c, T, a)
    n = 4 + int(4 * extra)
    for j in range(n):
        p = (T * (.42 + .25 * extra) + j / n) % 1
        ox = 150 + (j * .618034 % 1) * 780; oy = lerp(CAP_Y0 + 70, MUS_Y - 60, ease(p))
        o2(c, ox, oy, .36, a * math.sin(math.pi * p) * clamp(.6 + extra))

def sc_moment(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'SPRINTING MUSCLE', W / 2, 385, fit(c, 'SPRINTING MUSCLE', 92, 880), CREAM, 1, outline=14, sc=sc)
    text(c, 'GETS EXTRA O₂', W / 2, 485, fit(c, 'GETS EXTRA O₂', 104, 880), GOLD, 1, outline=14, sc=sc)
    te = wt(b, 'extra')
    moment_scene(c, u, T, 1., 1., seg(u, te - .3, te + .5), 0.)
    kp = seg(u, .6, 1.0)
    pill(c, 'hemoglobin & oxygen', W / 2, 1090, 34, TEAL, CREAM, kp, .7 + .3 * back(kp))
    km = seg(u, wt(b, 'muscles') - .3, wt(b, 'muscles') + .2)
    label(c, 'O₂ → muscle', 830, 800, OX_C, km, 34)

def sc_why(c, u, D, b, T):
    tc, ta, th, tg = wt(b, 'co2'), wt(b, 'acid'), wt(b, 'heat'), wt(b, 'grip')
    text(c, 'HERE\'S WHY', W / 2, 400, 60, GOLD, seg(u, 0, .3), outline=12)
    moment_scene(c, u, T, 1., 1., .6, seg(u, tc - .5, tc))
    # the camera goes inside one red blood cell: hemoglobin lets go of its O2
    kz = ease(seg(u, tg - 1.2, tg - .3))
    lk = 1 - kz
    label(c, 'CO₂', 230, 790, OX_C, seg(u, tc - .2, tc + .2) * lk, 36)
    label(c, 'acid (H⁺)', 540, 760, H_C, seg(u, ta - .2, ta + .2) * lk, 36)
    label(c, 'heat', 850, 790, HEAT_C, seg(u, th - .2, th + .2) * lk, 36)
    r = lerp(10, 230, eout(kz))
    if r > 12:
        cx_, cy_ = 540, 800
        c.save(); c.arc(cx_, cy_, r, 0, 2 * math.pi); c.clip()
        g = cairo.RadialGradient(cx_, cy_, 10, cx_, cy_, 240); g.add_color_stop_rgb(0, 0.52, 0.14, 0.18); g.add_color_stop_rgb(1, 0.30, 0.06, 0.10)
        c.set_source(g); c.paint()
        rel = ease(seg(u, tg - .3, tg + .7))
        hemoglobin(c, cx_, cy_, .8, 1., T, tuple(1 - clamp(rel * 1.5 - i * .15) for i in range(4)))
        c.restore()
        c.save(); c.set_source_rgba(0.95, 0.60, 0.62, kz); c.set_line_width(8); c.arc(cx_, cy_, r, 0, 2 * math.pi); c.stroke(); c.restore()
        text(c, 'hemoglobin', cx_, cy_ + r + 46, 34, light(RBC_C, .5), kz, 'xbold')
    kg = seg(u, tg - .1, tg + .3)
    card(c, 150, 1135, 780, 96, kg, CARD, GOLD, r=28)
    s = 'CO₂ + acid + heat → Hb lets go of O₂'
    text(c, s, W / 2, 1198, fit(c, s, 46, 740), CREAM, kg, 'black')

def sc_bridge(c, u, D, b, T):
    th, tb, to = wt(b, 'hemoglobin'), wt(b, 'bind'), wt(b, 'oxygen')
    k1, k2 = seg(u, th - .25, th + .1), seg(u, tb - .25, tb + .1)
    text(c, 'HOW DOES', W / 2, 400, 60, SOFT, seg(u, 0, .3), outline=10)
    text(c, 'HEMOGLOBIN', W / 2, 520, fit(c, 'HEMOGLOBIN', 130, 900), GOLD, k1, outline=14, sc=.7 + .3 * back(k1))
    text(c, 'BIND OXYGEN?', W / 2, 640, fit(c, 'BIND OXYGEN?', 110, 900), CREAM, k2, outline=14, sc=.7 + .3 * back(k2))
    p = seg(u, to - .3, to + .6)
    hemoglobin(c, 540, 930, 1.05, seg(u, .1, .5), T, tuple(clamp(p * 1.5 - i * .15) for i in range(4)), glow=.3)

def trip_view(c, u, T, a=1., k=1., lab=1.):
    """whole picture: lungs (left) -> artery -> tissues (right) -> vein -> back; a red blood cell loads and unloads O2"""
    if a <= .01: return
    card(c, 50, 560, 330, 420, a * k, CARD, (0.45, 0.52, 0.66))
    text(c, 'LUNGS', 215, 615, 42, CREAM, a * k, 'black')
    lungs(c, 215, 800, .40, .5 + .5 * math.sin(T * 1.9), a * k, T)
    text(c, 'lots of O₂', 215, 955, 30, OX_C, a * k * lab, 'xbold')
    card(c, 700, 560, 330, 420, a * k, CARD, (0.45, 0.52, 0.66))
    text(c, 'TISSUES', 865, 615, 42, CREAM, a * k, 'black')
    muscle(c, 865, 790, 260, 120, T, a * k, .6)
    text(c, 'little O₂', 865, 955, 30, SOFT, a * k * lab, 'xbold')
    curved_arrow(c, 390, 640, 690, 640, -40, (0.95, 0.40, 0.42), a * k, 12)
    curved_arrow(c, 690, 920, 390, 920, -40, (0.55, 0.30, 0.55), a * k, 12)
    text(c, 'O₂ ON', 540, 578, 34, GOLD, a * k * lab, 'black')
    text(c, 'O₂ OFF', 540, 1012, 34, SOFT, a * k * lab, 'black')
    # the travelling red blood cell
    p = (T * .22) % 1
    if p < .5:
        q = p / .5; x = lerp(400, 680, q); y = 640 - 40 * math.sin(math.pi * q) * .6 - 30; n = 4
    else:
        q = (p - .5) / .5; x = lerp(680, 400, q); y = 920 + 24 * math.sin(math.pi * q) + 40; n = 0
    rbc(c, x, y, .75, a * k, 0, n)

def sc_big(c, u, D, b, T):
    tl, tr = wt(b, 'lungs'), wt(b, 'releases')
    text(c, 'THE BIG PICTURE', W / 2, 395, 28, SOFT, seg(u, 0, .4), 'xbold', spacing=4)
    trip_view(c, u, T, 1., ease(seg(u, 0, .6)), lab=1.)
    label(c, 'grabs O₂', 215, 520, GOLD, seg(u, tl - .2, tl + .2), 34)
    label(c, 'releases O₂', 865, 520, OX_C, seg(u, tr - .2, tr + .2), 34)
    label(c, 'TODAY: THE WHOLE TRIP', W / 2, 1200, GOLD, seg(u, tr, tr + .4), 34)

# ---- the O2-hemoglobin dissociation curve (Hill model, n = 2.7)
GX0, GX1, GY0, GY1 = 230, 930, 560, 1040
P50N, P50R = 26.8, 35.0
def hill(P, p50): return P ** 2.7 / (P ** 2.7 + p50 ** 2.7)
def gpt(P, S): return GX0 + (GX1 - GX0) * P / 100, GY1 - (GY1 - GY0) * S

def graph_axes(c, a=1., marks=1.):
    if a <= .01: return
    card(c, 100, 500, 880, 690, a, CARD, (0.45, 0.52, 0.66))
    c.save(); c.set_source_rgba(1, 1, 1, .07 * a); c.set_line_width(2)
    for s_ in (.25, .5, .75, 1.):
        y = gpt(0, s_)[1]; c.move_to(GX0, y); c.line_to(GX1, y); c.stroke()
    c.restore()
    c.save(); c.set_source_rgba(*SOFT, a); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(GX0, GY0 - 10); c.line_to(GX0, GY1); c.line_to(GX1 + 10, GY1); c.stroke(); c.restore()
    for v in (0, 50, 100):
        x = gpt(v, 0)[0]; text(c, str(v), x, GY1 + 42, 28, SOFT, a * marks, 'xbold')
        y = gpt(0, v / 100)[1]; text(c, f'{v}%', GX0 - 16, y + 10, 26, SOFT, a * marks, 'xbold', align='right')
    text(c, 'PO₂ (mmHg)', (GX0 + GX1) / 2, GY1 + 92, 32, CREAM, a, 'xbold')
    c.save(); c.translate(150, (GY0 + GY1) / 2); c.rotate(-math.pi / 2)
    text(c, 'O₂ saturation', 0, -0, 32, CREAM, a, 'xbold'); c.restore()

def curve(c, p50, prog=1., col=GOLD, a=1., w=10, dash=False):
    if a <= .01 or prog <= .005: return
    c.save(); c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    if dash: c.set_dash([18, 16])
    n = 120
    for i in range(n + 1):
        P = 100 * prog * i / n; x, y = gpt(P, hill(P, p50))
        (c.move_to if i == 0 else c.line_to)(x, y)
    c.stroke(); c.restore()

def dot(c, P, S, col, a, lab='', side=1, size=28):
    if a <= .01: return
    x, y = gpt(P, S); spark(c, x, y, 12, col, a)
    if lab: text(c, lab, x + side * 22, y - 22, size, col, a, 'xbold', align='left' if side > 0 else 'right')

def sc_hook2(c, u, D, b, T):
    tm, tc, ts = wt(b, 'mcat'), wt(b, 'curve'), wt(b, 'shifts')
    pill(c, 'ON THE MCAT', W / 2, 395, 46, GOLD, INK, seg(u, tm - .3, tm), .6 + .4 * back(seg(u, tm - .3, tm + .1)))
    k = seg(u, .1, .5)
    graph_axes(c, k, 0.)
    curve(c, P50N, ease(seg(u, tc - .4, tc + .6)), GOLD, k)
    ks = seg(u, ts - .2, ts + .4)
    curve(c, P50N + (P50R - P50N) * ease(ks), 1., SKYBLUE, ks * .8, 8, dash=True)
    text(c, '?', 760, 800, 150, RED, ks * (.6 + .4 * math.sin(T * 5)), 'black', outline=10)

def sc_coop(c, u, D, b, T):
    tf, to_, tn, te = wt(b, 'four'), wt(b, 'one'), wt(b, 'next'), wt(b, 'easily')
    text(c, '4 HEMES · 4 O₂', W / 2, 395, fit(c, '4 HEMES · 4 O₂', 64, 820), CREAM, seg(u, tf - .3, tf), outline=12)
    # binding gets faster: first O2 slow, the next three quicker
    t1 = to_ - .4
    times = [t1, tn - .1, tn + .45, tn + .85]
    durs = [.9, .55, .4, .3]
    bnd = tuple(seg(u, t, t + d) for t, d in zip(times, durs))
    hemoglobin(c, 540, 740, 1.5, 1., T, bnd, glow=.2 * sum(bnd) / 4, hemes_lab=seg(u, tf, tf + .4))
    nb = sum(1 for x in bnd if x >= 1)
    text(c, f'O₂ bound: {nb}/4', W / 2, 1030, 44, GOLD, seg(u, t1, t1 + .3), 'black')
    for i in range(nb):
        pill(c, '+', 300 + i * 160, 1105, 32, GREEN_OK, INK, 1., .8 + .2 * back(seg(u, times[i] + durs[i], times[i] + durs[i] + .3)))
    label(c, 'COOPERATIVE: EACH O₂ HELPS THE NEXT', W / 2, 1200, GREEN_OK, seg(u, te - .3, te + .1), 32)

def sc_curve(c, u, D, b, T):
    tc, ts = wt(b, 'cooperative'), wt(b, 'sshaped')
    text(c, 'O₂ DISSOCIATION CURVE', W / 2, 395, fit(c, 'O₂ DISSOCIATION CURVE', 56, 880), CREAM, seg(u, 0, .3), outline=10)
    graph_axes(c, 1.)
    prog = ease(seg(u, .1, ts))
    curve(c, P50N, prog, GOLD, 1.)
    kd = seg(u, ts - .1, ts + .3)
    dot(c, 100, hill(100, P50N), GOLD, kd, 'lungs ~98%', -1)
    dot(c, 40, hill(40, P50N), OX_C, kd)
    xt, yt = gpt(40, hill(40, P50N)); text(c, 'tissues ~75%', xt + 26, yt + 48, 28, OX_C, kd, 'xbold', align='left')
    label(c, 'S-SHAPED (SIGMOIDAL)', W / 2, 1200, GOLD, kd, 36)

def sc_shift(c, u, D, b, T):
    tc, ta, th, tb, tr = wt(b, 'co2'), wt(b, 'acid'), wt(b, 'heat'), wt(b, '23bpg'), wt(b, 'right')
    text(c, 'WHAT SHIFTS IT RIGHT', W / 2, 385, fit(c, 'WHAT SHIFTS IT RIGHT', 58, 880), CREAM, seg(u, 0, .3), outline=10)
    chips = [('↑CO₂', OX_C, tc), ('↑H⁺', H_C, ta), ('↑heat', HEAT_C, th), ('↑2,3-BPG', COA_C, tb)]
    xs = [215, 405, 600, 830]
    for (s, col, t), x in zip(chips, xs):
        label(c, s, x, 462, col, seg(u, t - .2, t + .2), 34)
    graph_axes(c, 1.)
    k = ease(seg(u, tr - .6, tr + .4))
    curve(c, P50N, 1., GOLD, .45 + .55 * (1 - k), 8, dash=k > .05)
    curve(c, P50N + (P50R - P50N) * k, 1., SKYBLUE, .3 + .7 * k, 11)
    x, y = gpt(36, .5)
    right_arrow(c, x - 70, x + 70, y - 70, SKYBLUE, k, 9)
    text(c, 'RIGHT SHIFT', x + 140, y - 60, 32, SKYBLUE, k, 'black', align='left')
    text(c, 'normal', gpt(14, .62)[0], gpt(14, .62)[1], 28, GOLD, k * .9, 'xbold')

def sc_release(c, u, D, b, T):
    tw_, tm, tr = wt(b, 'weaker'), wt(b, 'more'), wt(b, 'released')
    text(c, 'AT YOUR TISSUES', W / 2, 395, fit(c, 'AT YOUR TISSUES', 60, 880), CREAM, seg(u, 0, .3), outline=10)
    graph_axes(c, 1.)
    curve(c, P50N, 1., GOLD, .55, 8, dash=True)
    curve(c, P50R, 1., SKYBLUE, 1., 11)
    kv = seg(u, .1, .5)
    x0, y0 = gpt(40, 0); _, ytop = gpt(40, 1)
    c.save(); c.set_source_rgba(*SOFT, .7 * kv); c.set_line_width(4); c.set_dash([10, 10]); c.move_to(x0, GY1); c.line_to(x0, ytop - 10); c.stroke(); c.restore()
    text(c, 'tissue PO₂', x0, ytop - 26, 28, SOFT, kv, 'xbold')
    sn, sr = hill(40, P50N), hill(40, P50R)
    dot(c, 40, sn, GOLD, kv, '~75%', -1)
    km = seg(u, tm - .3, tm + .3)
    dot(c, 40, sr, SKYBLUE, km, '~59%', -1)
    xa, ya = gpt(40, sn); _, yb = gpt(40, sr)
    c.save(); c.set_source_rgba(*GREEN_OK, km); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(xa + 40, ya); c.line_to(xa + 58, ya); c.line_to(xa + 58, yb); c.line_to(xa + 40, yb); c.stroke(); c.restore()
    kr = seg(u, tr - .3, tr + .2)
    text(c, 'more O₂', xa + 82, (ya + yb) / 2 - 6, 34, GREEN_OK, kr, 'black', align='left')
    text(c, 'released', xa + 82, (ya + yb) / 2 + 32, 34, GREEN_OK, kr, 'black', align='left')
    for j in range(3):
        p = (T * .8 + j / 3) % 1
        o2(c, xa + 250 + 90 * p, (ya + yb) / 2 + 70 * p + 60 * j - 60, .3, kr * math.sin(math.pi * p))
    label(c, 'WEAKER GRIP → MORE O₂ UNLOADED', W / 2, 1200, GREEN_OK, seg(u, tw_, tw_ + .4), 32)

def sc_callback(c, u, D, b, T):
    ts, te = wt(b, 'sprinting'), wt(b, 'extra')
    text(c, 'ZOOM BACK OUT', W / 2, 395, 28, SOFT, seg(u, 0, .4), 'xbold', spacing=4)
    moment_scene(c, u, T, 1., 1., seg(u, te - .5, te + .2), 1.)
    label(c, 'right shift', 540, 485, SKYBLUE, seg(u, ts - .3, ts + .1), 36)
    kw = seg(u, te - .2, te + .3)
    card(c, 170, 1135, 740, 96, kw, CARD, GREEN_OK, r=28)
    s = 'Right shift → extra O₂ for muscle'
    text(c, s, W / 2, 1198, fit(c, s, 50, 700), CREAM, kw, 'black')

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, MCAT Practice Hub line under it. Static after ~1 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 580, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, 'O₂–hemoglobin curve, right shift:', W / 2, 385, fit(c, 'O₂–hemoglobin curve, right shift:', 46, 820), GOLD, a, 'black')
    s = '↑CO₂ · ↑H⁺ · ↑temp · ↑2,3-BPG'
    text(c, s, W / 2, 450, fit(c, s, 50, 820, 'black'), CREAM, a, 'black')
    # one small labelled diagram: the two curves
    gx0, gx1, gy0, gy1 = 330, 750, 490, 760
    def gp(P, S_): return gx0 + (gx1 - gx0) * P / 100, gy1 - (gy1 - gy0) * S_
    c.save(); c.set_source_rgba(*SOFT, a); c.set_line_width(4); c.move_to(gx0, gy0); c.line_to(gx0, gy1); c.line_to(gx1, gy1); c.stroke(); c.restore()
    for p50, col, dsh in ((P50N, GOLD, True), (P50R + 4, SKYBLUE, False)):
        c.save(); c.set_source_rgba(*col, a); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND)
        if dsh: c.set_dash([12, 10])
        for i in range(61):
            P = 100 * i / 60; x, y = gp(P, hill(P, p50)); (c.move_to if i == 0 else c.line_to)(x, y)
        c.stroke(); c.restore()
    x, y = gp(33, .5); right_arrow(c, x - 40, x + 60, y - 20, SKYBLUE, a, 6)
    text(c, 'PO₂', gx1 + 16, gy1 + 10, 26, SOFT, a, 'xbold', align='left')
    text(c, 'normal', 240, 560, 28, GOLD, a, 'xbold'); text(c, 'right', 840, 650, 28, SKYBLUE, a, 'xbold')
    s2 = 'lower O₂ affinity → more O₂ unloaded'
    text(c, s2, W / 2, 830, fit(c, s2, 40, 820, 'xbold'), GREEN_OK, a, 'xbold')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1000, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your MCAT biochem review', W / 2, 1085, fit(c, 'for your MCAT biochem review', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = 'MCAT practice questions → link in bio'
    text(c, hub, W / 2, 1185, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'hook2': sc_hook2, 'coop': sc_coop,
          'curve': sc_curve, 'shift': sc_shift, 'release': sc_release, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .1, 'why': .3, 'bridge': .25, 'big': .45, 'hook2': .3, 'coop': .45, 'curve': .45, 'shift': .4, 'release': .45,
         'callback': .3, 'cta': 1.9}
NOCAP = {'bridge', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
NOFLASH = {'why'}                     # "here's why" stays in the same scene, no cut
GLOW = {'moment': RED, 'why': HEAT_C, 'bridge': GOLD, 'big': TEAL, 'hook2': GOLD, 'coop': GREEN_OK, 'curve': GOLD, 'shift': SKYBLUE,
        'release': GREEN_OK, 'callback': RED, 'cta': SKYBLUE}
REHOOK = {k: 0.0 for k in SCENES if k not in ('moment', 'why')}

# ---------------------------------------------------------------- captions
EMPH = {'oxygen', 'oxygens', 'hemoglobin', 'hemoglobins', 'muscles', 'muscle', 'co2', 'acid', 'heat', 'lungs', 'tissues', 'four',
        'cooperative', 'sshaped', 'right', 'mcat', 'released', 'extra', 'save', 'grip', 'curve', '23bpg', 'sprint'}

CAP_SIZE = 92
def clean(w):
    s = re.sub(r'^[^\w]+|[^\w\'+]+$', '', w)
    return {'CO2': 'CO₂', 'NAD+': 'NAD⁺', 'FADH2': 'FADH₂'}.get(s, s)

def build_groups(words, c):
    groups, cur = [], []
    for w in words:
        trial = cur + [w]
        cl = ' '.join(clean(x[0]) for x in trial)
        if cur and (len(trial) > 3 or tw(c, cl, CAP_SIZE) > 800):
            groups.append(cur); cur = [w]
        else:
            cur = trial
        if re.search(r'[.,?!:]$', w[0]):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups

def captions(c, groups, t):
    for gi, g in enumerate(groups):
        end = groups[gi + 1][0][1] - .02 if gi + 1 < len(groups) else g[-1][2] + .35
        end = min(end, g[-1][2] + .5)
        if not (g[0][1] - .06 <= t < end): continue
        ws = [clean(w[0]) for w in g]
        nemph = 0; emph = []
        for w in ws:
            e = re.sub(r'\W', '', w.replace('₂', '2').replace('⁺', '')).lower() in EMPH and nemph < 2; emph.append(e); nemph += e
        widths = [tw(c, w, CAP_SIZE) for w in ws]; sp = 34
        x = W / 2 - (sum(widths) + sp * (len(ws) - 1)) / 2
        for (w, s0, e0), s, wd, em in zip(g, ws, widths, emph):
            k = seg(t, s0 - .06, s0 + .06)
            if k > 0:
                pop = 1 + .07 * math.sin(math.pi * seg(t, s0 - .06, s0 + .16)) * (1.3 if em else 1)
                text(c, s, x + wd / 2, CAP_Y, CAP_SIZE, GOLD if em else CREAM, k, 'black', outline=16, sc=pop)
            x += wd + sp
        return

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
    bg_lab(c, T, GLOW.get(b['id'], TEAL))
    z = 1 + .03 * ease(u / b['D'])
    if b['id'] not in NOFLASH: z += .07 * (1 - eout(seg(u, 0, .32)))
    if b['id'] in REHOOK:
        r0 = REHOOK[b['id']]; z += .05 * math.sin(math.pi * seg(u, r0, r0 + .35))
    if b['id'] == 'cta': z = 1 + .02 * (1 - eout(seg(u, 0, .6)))       # end card holds still
    c.save(); c.translate(540, 760); c.scale(z, z); c.translate(-540, -760)
    SCENES[b['id']](c, u, b['D'], b, T)
    c.restore()
    if b['id'] != 'cta': badge(c, 1.)
    hs = hud_state(b, u)
    if hs: hud(c, hs[1], hs[2], hs[0])
    text(c, 'THE GOOD GRADE', W / 2, 205, 26, CREAM, .6, 'xbold', spacing=6)
    if b['id'] not in NOCAP:
        if b['id'] not in _GROUPS:
            _GROUPS[b['id']] = build_groups([(w, ws + b['lead'], we + b['lead']) for w, ws, we in b['words']], c)
        captions(c, _GROUPS[b['id']], u)
    vignette(c); grain(c, fi // 3)
    if u < .22 and b['t0'] > 0 and b['id'] not in NOFLASH:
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
    elif sys.argv[1] == 'frame':
        b = [x for x in tl if x['id'] == sys.argv[2]][0]
        frame(b, float(sys.argv[3])).write_to_png(f"f_{sys.argv[2]}_{sys.argv[3]}.png")
    elif sys.argv[1] == 'render':
        from multiprocessing import Pool
        ids = sys.argv[2:] or [b['id'] for b in tl]
        jobs = [(b, f"seg_{b['id']}.mp4") for b in tl if b['id'] in ids]
        with Pool(min(4, len(jobs))) as p: p.starmap(render_beat, jobs)
        print('rendered', ids)
