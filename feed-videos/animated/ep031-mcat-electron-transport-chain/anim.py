"""Episode 031 (MCAT) — the electron transport chain and oxidative phosphorylation, whole stage (format A; normal look;
plain molecules and proteins, no faces or names). Base: ep028/ep010 look and tools. Polished motion-graphics look, drawn with Cairo.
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

# ---------------------------------------------------------------- scenes
def moment_scene(c, u, T, a=1., zoom=0., co2a=1.):
    br = .5 + .5 * math.sin(T * 1.9)
    lungs(c, 540, 840, .95 * (1 + 1.6 * zoom), br, a * (1 - zoom), T)
    for j in range(5):
        p = (T * .45 + j / 5) % 1
        ox = 540 + 12 * math.sin(j * 2.1); oy = lerp(450, 760, p)
        o2(c, ox + (p > .6) * (j % 2 * 2 - 1) * 140 * (p - .6), oy, .5, a * (1 - zoom) * math.sin(math.pi * min(1, p * 1.2)))
    if co2a > 0:
        for j in range(3):
            p = (T * .35 + j / 3) % 1
            co2(c, lerp(640, 900, p), lerp(600, 660, p), .42, T, a * co2a * (1 - zoom) * math.sin(math.pi * p))

def sc_moment(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'WHERE DOES YOUR', W / 2, 385, fit(c, 'WHERE DOES YOUR', 92, 860), CREAM, 1, outline=14, sc=sc)
    text(c, 'OXYGEN GO?', W / 2, 485, fit(c, 'OXYGEN GO?', 104, 860), GOLD, 1, outline=14, sc=sc)
    tc, td = wt(b, 'co2'), wt(b, 'doesnt')
    moment_scene(c, u, T, 1., 0., seg(u, tc - .4, tc))
    kp = seg(u, .7, 1.1)
    pill(c, 'electron transport chain', W / 2, 580, 34, TEAL, CREAM, kp, .7 + .3 * back(kp))
    k1 = seg(u, .3, .7)
    label(c, 'O₂ in', 300, 640, OX_C, k1, 38)
    k2 = seg(u, tc - .2, tc + .2)
    label(c, 'CO₂ out', 840, 760, OX_C, k2, 34)
    kx = seg(u, td, td + .35)
    sh = 10 * math.sin(u * 55) * math.sin(math.pi * seg(u, tc, tc + .6))
    card(c, 250 + sh, 1135, 580, 96, kx, CARD, RED, r=28)
    text(c, 'O₂ in ≠ CO₂ out', W / 2 + sh, 1198, 52, CREAM, kx, 'black')

def sc_why(c, u, D, b, T):
    te, tw_ = wt(b, 'electrons'), wt(b, 'water')
    text(c, 'HERE\'S WHY', W / 2, 400, 60, GOLD, seg(u, 0, .3), outline=12)
    zk = ease(seg(u, .1, 1.0))
    moment_scene(c, u, T, 1., zk, 0.)
    # the camera goes inside: a cell window opens over the lungs
    r = lerp(20, 400, eout(zk))
    c.save(); c.arc(540, 820, r, 0, 2 * math.pi); c.clip()
    g = cairo.RadialGradient(540, 820, 20, 540, 820, 420); g.add_color_stop_rgb(0, 0.26, 0.40, 0.52); g.add_color_stop_rgb(1, 0.12, 0.20, 0.30)
    c.set_source(g); c.paint()
    mito(c, 540, 820, 300, 165, 1., T, glow=seg(u, te, te + .4) * .6)
    c.restore()
    c.save(); c.set_source_rgba(0.55, 0.78, 0.92, zk); c.set_line_width(8); c.arc(540, 820, r, 0, 2 * math.pi); c.stroke(); c.restore()
    text(c, 'inside your cells', W / 2, 500, 36, SKYBLUE, seg(u, .6, 1.0), 'xbold')
    ke = seg(u, te - .2, te + .3)
    for j in range(4):
        an = j * math.pi / 2 + T * 1.5; rr = lerp(260, 70, ease(seg(u, te, tw_)))
        electron(c, 540 + math.cos(an) * rr, 820 + math.sin(an) * rr * .6, ke * (1 - seg(u, tw_, tw_ + .3)), 10)
    kw = seg(u, tw_ - .15, tw_ + .3)
    o2(c, 540, 820, .9, (1 - kw) * seg(u, .4, .8))
    water(c, 470, 815, 1.15 * (.6 + .4 * back(kw)), kw); water(c, 610, 830, 1.15 * (.6 + .4 * back(kw)), kw)
    if kw > 0:
        for i in range(8):
            an = i * math.pi / 4 + T; spark(c, 540 + math.cos(an) * 170, 820 + math.sin(an) * 110, 5, SKYBLUE, kw * .7)
    card(c, 230, 1135, 620, 96, kw, CARD, SKYBLUE, r=28)
    text(c, 'O₂ + electrons → H₂O', W / 2, 1198, fit(c, 'O₂ + electrons → H₂O', 50, 580), CREAM, kw, 'black')

def sc_bridge(c, u, D, b, T):
    te, tt, tc = wt(b, 'electron'), wt(b, 'transport'), wt(b, 'chain')
    mito(c, 540, 860, 330, 180, .55, T, glow=.5 + .5 * math.sin(T * 3))
    k1, k2, k3 = seg(u, te - .25, te + .1), seg(u, tt - .25, tt + .1), seg(u, tc - .25, tc + .1)
    text(c, 'ELECTRON', W / 2, 470, 120, GOLD, k1, outline=14, sc=.7 + .3 * back(k1))
    text(c, 'TRANSPORT', W / 2, 590, fit(c, 'TRANSPORT', 120, 880), GOLD, k2, outline=14, sc=.7 + .3 * back(k2))
    text(c, 'CHAIN', W / 2, 710, 120, CREAM, k3, outline=14, sc=.7 + .3 * back(k3))
    kq = seg(u, tc + .1, tc + .5)
    text(c, '?', 860, 760, 150, RED, kq, outline=12, sc=.6 + .4 * back(kq))
    text(c, 'inner mitochondrial membrane', W / 2, 1150, fit(c, 'inner mitochondrial membrane', 40, 840, 'xbold'), SKYBLUE, kq, 'xbold')

def sc_big(c, u, D, b, T):
    tn, tf, tp, to = wt(b, 'nadh'), wt(b, 'fadh2'), wt(b, 'passes'), wt(b, 'oxygen')
    text(c, 'THE BIG PICTURE', W / 2, 375, 28, SOFT, seg(u, 0, .4), 'xbold', spacing=4)
    build = ease(seg(u, 0, 1.6))
    chain_view(c, T, 1., build, flow=seg(u, tp - .3, tp + .3), nadh=seg(u, tn - .3, tn + .1), fadh=seg(u, tf - .3, tf + .1),
               o2=seg(u, to - .3, to + .1), pump=0, hcount=0)
    ko = seg(u, to, to + .4)
    water(c, H2O_P[0], H2O_P[1], .8, ko); text(c, 'H₂O', H2O_P[0] + 75, H2O_P[1] + 14, 34, SKYBLUE, ko, 'black', align='left')
    label(c, 'TODAY: THE WHOLE CHAIN', W / 2, 1225, GOLD, seg(u, to - .1, to + .3), 34)

def sc_myth(c, u, D, b, T):
    ta, tp = wt(b, 'atp'), wt(b, 'pumps')
    pump = seg(u, tp - .2, tp + .4)
    chain_view(c, T, 1., 1., flow=1., pump=pump, hcount=lerp(0, 22, ease(seg(u, tp, D))))
    water(c, H2O_P[0], H2O_P[1], .8, 1.)
    ka = seg(u, ta - .3, ta + .1); kx = seg(u, ta + .1, ta + .4)
    sh = 12 * math.sin(u * 55) * math.sin(math.pi * kx)
    pill(c, 'ATP made here?', 540 + sh, 372, 40, CARD, CREAM, ka * (1 - .5 * pump))
    xmark(c, 540 + sh, 372, 46, kx * (1 - .5 * pump))
    label(c, 'IT PUMPS PROTONS (H⁺)', W / 2, 1225, GREEN_OK, pump, 38)

def sc_hook2(c, u, D, b, T):
    tm, tp = wt(b, 'mcat'), wt(b, 'pumping')
    pill(c, 'ON THE MCAT', W / 2, 395, 46, GOLD, INK, seg(u, tm - .3, tm), .6 + .4 * back(seg(u, tm - .3, tm + .1)))
    k = seg(u, .15, .6); yy = lerp(60, 0, eout(k))
    card(c, 110, 500 + yy, 860, 660, k, CARD, GOLD)
    text(c, 'HOW DOES PUMPING', W / 2, 590 + yy, fit(c, 'HOW DOES PUMPING', 60, 800), GOLD, k, 'black')
    text(c, 'MAKE ATP?', W / 2, 660 + yy, 60, GOLD, k, 'black')
    membrane(c, 830 + yy, 890 + yy, 160, 920, k)
    for i in range(12): hplus(c, 190 + (i % 6) * 95 + 30 * (i // 6), 740 + yy + 40 * (i // 6), .8, k)
    for i in range(2): hplus(c, 260 + i * 260, 960 + yy, .8, k)
    text(c, 'lots of H⁺', 240, 715 + yy - 30, 28, H_C, 0, 'xbold')
    synthase(c, 820, 830 + yy, 890 + yy, .55, k, rot=T * .3)
    text(c, '?', 820, 1110 + yy, 90, RED, k * (.6 + .4 * math.sin(T * 5)), 'black', outline=8)
    text(c, 'few H⁺', 400, 1010 + yy, 30, SOFT, k, 'xbold')

def sc_pump(c, u, D, b, T):
    tf, tc, tp, ti = wt(b, 'flow'), wt(b, 'complexes'), wt(b, 'pump'), wt(b, 'inner')
    chain_view(c, T, 1., 1., flow=1., pump=1., hcount=lerp(22, 40, ease(seg(u, 0, D))), mem_glow=seg(u, ti - .3, ti + .3))
    water(c, H2O_P[0], H2O_P[1], .8, 1.)
    kc = seg(u, tc - .3, tc + .1)
    for i in (0, 2, 3):
        spark(c, CXS[i], MY0 - 110, 7, GOLD, kc * (.6 + .4 * math.sin(T * 6 + i)))
    text(c, 'I, III, IV pump H⁺', W / 2, 395, fit(c, 'I, III, IV pump H⁺', 46, 820), CREAM, kc, 'black')
    kp = seg(u, tp, tp + .4)
    label(c, 'H⁺ GRADIENT', 330, 500, H_C, kp, 34)

def sc_synthase(c, u, D, b, T):
    tr, ts, tm = wt(b, 'rush'), wt(b, 'synthase'), wt(b, 'makes')
    ky = seg(u, 0, .4)
    membrane(c, 600, 700, a=ky)
    for i in range(14): hplus(c, 110 + (i % 7) * 120 + 40 * (i // 7), 445 + 60 * (i // 7) + 6 * math.sin(T * 1.4 + i), .95, ky)
    text(c, 'high H⁺', 160, 410, 28, H_C, ky, 'xbold')
    text(c, 'low H⁺', 160, 1000, 28, SOFT, ky, 'xbold')
    run = seg(u, tr - .3, tr + .2)
    synthase(c, 540, 600, 700, 1.6, ky, rot=T * 1.1 * run, glow=run * .6)
    for j in range(4):
        p = (T * .7 + j / 4) % 1
        hplus(c, 540 + 75 * math.cos(j), lerp(470, 760, p), .9, run * math.sin(math.pi * p))
    kl = seg(u, ts - .3, ts + .1)
    pill(c, 'ATP synthase', 800, 420 - 0, 36, GREEN_OK, INK, kl, .7 + .3 * back(kl))
    km = seg(u, tm - .2, tm + .3)
    for j in range(3):
        p = (T * .5 + j / 3) % 1
        gen_token(c, 540 + lerp(140, 320, p) * (1 if j % 2 else -1), lerp(940, 1080, p), .42, 'ATP', GREEN_OK, T, km * math.sin(math.pi * p))
    card(c, 250, 1135, 580, 96, km, CARD, GREEN_OK, r=28)
    text(c, 'ADP + Pᵢ → ATP', W / 2, 1198, 52, CREAM, km, 'black')

def sc_oxygen(c, u, D, b, T):
    te, tpr, tw_ = wt(b, 'electrons'), wt(b, 'protons'), wt(b, 'water')
    ky = seg(u, 0, .4)
    membrane(c, 560, 660, a=ky)
    protein(c, 540, 470, 750, 260, *CPLX[3], 'IV', ky, T=T, glow=.3)
    text(c, 'COMPLEX IV · the end', W / 2, 400, fit(c, 'COMPLEX IV · the end', 44, 820), CREAM, ky, 'black')
    ke = seg(u, te - .3, te + .2)
    for j in range(4):
        p = clamp(ease(seg(u, te - .3 + j * .12, tw_ - .1)))
        electron(c, lerp(150, 520, p), lerp(560, 900, p), ke * (1 - seg(u, tw_, tw_ + .3)), 12)
    kp = seg(u, tpr - .3, tpr + .2)
    for j in range(4):
        p = clamp(ease(seg(u, tpr - .3 + j * .1, tw_ - .05)))
        hplus(c, lerp(900, 580, p), lerp(1000 - j * 40, 920, p), .9, kp * (1 - seg(u, tw_, tw_ + .3)))
    kw = seg(u, tw_ - .15, tw_ + .3)
    o2(c, 540, 930, 1.1, ky * (1 - kw))
    text(c, 'O₂', 400, 945, 44, OX_C, ky * (1 - kw), 'black')
    water(c, 450, 930, 1.2 * (.6 + .4 * back(kw)), kw); water(c, 640, 945, 1.2 * (.6 + .4 * back(kw)), kw)
    if kw > 0:
        for i in range(8):
            an = i * math.pi / 4 + T; spark(c, 545 + math.cos(an) * 200, 935 + math.sin(an) * 90, 5, SKYBLUE, kw * .7)
    card(c, 120, 1135, 840, 96, kw, CARD, SKYBLUE, r=28)
    s = 'O₂ + 4e⁻ + 4H⁺ → 2 H₂O'
    text(c, s, W / 2, 1198, fit(c, s, 52, 800), CREAM, kw, 'black')
    text(c, 'final electron acceptor', W / 2, 1060, 34, SKYBLUE, kw, 'xbold')

def sc_stop(c, u, D, b, T):
    tn, tb = wt(b, 'no'), wt(b, 'backs')
    ko = seg(u, tn - .1, tn + .3)
    st = seg(u, tb - .4, tb + .3)
    chain_view(c, T, 1., 1., flow=1., pump=1. - .6 * st, hcount=lerp(40, 14, st), synth=1 - st, o2=1 - ko, stop=st)
    xmark(c, O2_P[0], O2_P[1], 60, ko)
    pill(c, 'NO O₂', 540, 372, 44, RED, CREAM, ko, .7 + .3 * back(ko))
    label(c, 'chain stops → ATP crashes', W / 2, 1225, RED, st, 36)

def sc_callback(c, u, D, b, T):
    tbr, tw_ = wt(b, 'breath'), wt(b, 'water')
    text(c, 'ZOOM BACK OUT', W / 2, 385, 28, SOFT, seg(u, 0, .4), 'xbold', spacing=4)
    moment_scene(c, u, T, 1., 0., 0.)
    kb = seg(u, tbr - .3, tbr + .1)
    label(c, 'O₂ in', 300, 640, OX_C, kb, 38)
    kw = seg(u, tw_ - .3, tw_ + .2)
    # the cell window, small, at the right: O2 ends as water
    r = 150 * eout(kw)
    if r > 2:
        c.save(); c.arc(820, 610, r, 0, 2 * math.pi); c.clip()
        g = cairo.RadialGradient(820, 610, 10, 820, 610, 160); g.add_color_stop_rgb(0, 0.26, 0.40, 0.52); g.add_color_stop_rgb(1, 0.12, 0.20, 0.30)
        c.set_source(g); c.paint(); water(c, 790, 600, .9, 1.); water(c, 860, 640, .9, 1.); c.restore()
        c.save(); c.set_source_rgba(0.55, 0.78, 0.92, kw); c.set_line_width(7); c.arc(820, 610, r, 0, 2 * math.pi); c.stroke(); c.restore()
    card(c, 200, 1135, 680, 96, kw, CARD, SKYBLUE, r=28)
    text(c, 'O₂ → H₂O, via the ETC', W / 2, 1198, fit(c, 'O₂ → H₂O, via the ETC', 50, 640), CREAM, kw, 'black')

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, MCAT Practice Hub line under it. Static after ~1 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 580, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, 'Electron transport chain:', W / 2, 390, fit(c, 'Electron transport chain:', 52, 820), GOLD, a, 'black')
    s = 'ETC pumps H⁺ · ATP synthase makes ATP'
    text(c, s, W / 2, 455, fit(c, s, 46, 820, 'black'), CREAM, a, 'black')
    # one small labelled diagram: membrane, a pump, H+ above, the synthase
    membrane(c, 560, 610, 150, 930, a)
    protein(c, 280, 525, 645, 90, *CPLX[0], '', a)
    for i in range(6): hplus(c, 380 + i * 55, 515 - (i % 2) * 22, .7, a)
    synthase(c, 760, 560, 610, .55, a)
    text(c, 'H⁺', 280, 505, 30, H_C, a, 'black')
    curved_arrow(c, 245, 650, 245, 520, 30, H_C, a, 6)
    text(c, 'pump', 280, 690, 26, SOFT, a, 'xbold')
    text(c, 'ATP', 860, 760, 30, GREEN_OK, a, 'black')
    o2(c, 430, 740, .55, a); right_arrow(c, 480, 535, 740, CREAM, a, 6); water(c, 590, 732, .62, a)
    text(c, 'O₂ = final e⁻ acceptor → H₂O', W / 2, 840, fit(c, 'O₂ = final e⁻ acceptor → H₂O', 38, 820, 'xbold'), SKYBLUE, a, 'xbold')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1000, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your MCAT biochem review', W / 2, 1085, fit(c, 'for your MCAT biochem review', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = 'MCAT practice questions → link in bio'
    text(c, hub, W / 2, 1185, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

def tbar(c, x0, y0, x1, y1, col, a, w=8):
    if a <= .01: return
    c.save(); c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0, y0); c.line_to(x1, y1); c.stroke(); c.restore()

SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'myth': sc_myth, 'hook2': sc_hook2, 'pump': sc_pump,
          'synthase': sc_synthase, 'oxygen': sc_oxygen, 'stop': sc_stop, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .1, 'why': .25, 'bridge': .25, 'big': .4, 'myth': .3, 'hook2': .25, 'pump': .3, 'synthase': .3, 'oxygen': .35,
         'stop': .3, 'callback': .3, 'cta': 1.9}
NOCAP = {'bridge', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
NOFLASH = {'why'}                     # "here's why" stays in the same scene, no cut
GLOW = {'moment': RED, 'why': SKYBLUE, 'bridge': GOLD, 'big': TEAL, 'myth': GREEN_OK, 'hook2': GOLD, 'pump': TEAL, 'synthase': GREEN_OK,
        'oxygen': SKYBLUE, 'stop': RED, 'callback': SKYBLUE, 'cta': SKYBLUE}
REHOOK = {k: 0.0 for k in SCENES if k not in ('moment', 'why')}

# ---------------------------------------------------------------- captions
EMPH = {'oxygen', 'co2', 'water', 'electrons', 'etc', 'nadh', 'fadh2', 'atp', 'protons', 'mcat', 'pumping', 'complexes',
        'membrane', 'synthase', 'breath', 'save', 'chain', 'electron'}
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
