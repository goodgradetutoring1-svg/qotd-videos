"""Episode 017 (MCAT) — Krebs cycle step 4, alpha-ketoglutarate dehydrogenase: the PDH twin (format A, explainer; normal look;
plain molecules, no faces or names). Base: ep010 (Krebs step 3). Polished motion-graphics look, drawn with Cairo.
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

# ---- Krebs ring (our own simple track diagram), today's step = 4
RING = ['Oxaloacetate', 'Citrate', 'Isocitrate', 'α-Ketoglutarate', 'Succinyl-CoA', 'Succinate', 'Fumarate', 'Malate']
RCX, RCY, RR = 490, 800, 200
def ring_pt(i, cx=RCX, cy=RCY, R=RR):
    an = -math.pi / 2 + i * 2 * math.pi / 8; return cx + math.cos(an) * R, cy + math.sin(an) * R

def ring(c, T, a=1., hi=1., on=3, pulse=0., cx=RCX, cy=RCY, R=RR, dimpast=False):
    if a <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(8):
        a0 = -math.pi / 2 + i * 2 * math.pi / 8 + .17; a1 = a0 + 2 * math.pi / 8 - .34
        o = i == on
        if o and pulse > 0:
            c.set_source_rgba(*GOLD, .25 * pulse * a); c.set_line_width(40); c.new_path(); c.arc(cx, cy, R, a0, a1); c.stroke()
        c.set_source_rgba(*(GOLD if o else (0.45, 0.52, 0.66)), a * (1 if o else .55)); c.set_line_width(16 if o else 8)
        c.new_path(); c.arc(cx, cy, R, a0, a0 + (a1 - a0) * (hi if o else 1)); c.stroke()
        if o and hi > .9:
            ax, ay = cx + math.cos(a1) * R, cy + math.sin(a1) * R
            c.save(); c.translate(ax, ay); c.rotate(a1 + math.pi / 2); c.new_path(); c.move_to(14, 0); c.line_to(-16, -18); c.line_to(-16, 18); c.close_path()
            c.set_source_rgba(*GOLD, a); c.fill(); c.restore()
        am = (a0 + a1) / 2; nx, ny = cx + math.cos(am) * (R - 46), cy + math.sin(am) * (R - 46)
        text(c, str(i + 1), nx, ny + 11, 32 if o else 24, GOLD if o else DIM, a * (1 if o else .8), 'black')
    for i, nm in enumerate(RING):
        x, y = ring_pt(i, cx, cy, R); o = i in (on, on + 1)
        rg = cairo.RadialGradient(x, y, 0, x, y, 30); rg.add_color_stop_rgb(0, *light(GOLD if o else CARD, .3)); rg.add_color_stop_rgb(1, *(GOLD_D if o else CARD))
        c.arc(x, y, 20 if o else 15, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve()
        c.set_source_rgba(*(GOLD if o else (0.45, 0.52, 0.66)), a); c.set_line_width(4); c.stroke()
        an = -math.pi / 2 + i * 2 * math.pi / 8; ox = math.cos(an); oy = math.sin(an)
        lx, ly = x + ox * 40, y + oy * 40 + 11
        al = 'center' if abs(ox) < .3 else ('left' if ox > 0 else 'right')
        text(c, nm, lx, ly, 30 if o else 25, CREAM if o else (0.70, 0.75, 0.86), a * (1 if o else .75), 'xbold' if o else 'semi', align=al)
    c.restore()

def pdh_entry(c, a=1., hl=0., T=0.):
    """pyruvate --PDH--> acetyl-CoA, feeding into step 1 of the ring"""
    if a <= .01: return
    y = 455
    if hl > 0:
        rg = cairo.RadialGradient(370, y - 10, 10, 370, y - 10, 200); rg.add_color_stop_rgba(0, *GOLD, .30 * hl * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(370, y - 10, 200, 0, 2 * math.pi); c.fill()
    text(c, 'pyruvate', 200, y + 12, 34, CREAM, a, 'xbold')
    right_arrow(c, 290, 455, y, GOLD if hl > .3 else DIM, a, 9)
    text(c, 'PDH', 372, y - 26, 30, GOLD if hl > .3 else SOFT, a, 'black')
    text(c, 'acetyl-CoA', 600, y + 12, 34, CREAM, a, 'xbold')
    curved_arrow(c, 660, y + 36, 585, 600, -30, DIM, a * .9, 7)

# ---- HUD: running tally for one turn
HUD_Y = 1395
def hud(c, vals, pops, a):
    if a <= .01: return
    names = [('NADH', GOLD), ('FADH₂', (0.70, 0.62, 0.98)), ('GTP', GREEN_OK), ('CO₂', OX_C)]
    w, g = 207, 24; x0 = (W - (4 * w + 3 * g)) / 2
    text(c, 'RUNNING TALLY · ONE TURN', W / 2, HUD_Y - 14, 22, (0.70, 0.75, 0.86), .9 * a, 'xbold', spacing=3)
    for i, ((nm, col), v, p) in enumerate(zip(names, vals, pops)):
        x = x0 + i * (w + g); y = HUD_Y
        c.save(); c.push_group()
        rrect(c, x, y, w, 92, 20); c.set_source_rgba(*tint(CARD, .9), .92); c.fill_preserve()
        c.set_source_rgba(*col, .55 + .45 * p); c.set_line_width(3 + 3 * p); c.stroke()
        text(c, nm, x + 26, y + 58, 30, col, 1, 'black', align='left')
        text(c, str(v), x + w - 30, y + 64, 50, CREAM if v == 0 else col, 1, 'black', align='right', sc=1 + .35 * p)
        c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def badge(c, a):
    if a <= .01: return
    pill(c, 'MCAT · BIOCHEM', 330, 272, 26, TEAL, CREAM, a)
    pill(c, 'STEP 4 OF 8', 750, 272, 26, GOLD, INK, a)

def hud_state(b, u):
    """(alpha, NADH, CO2, pop NADH, pop CO2). Tally after step 3 = 1 NADH, 1 CO2; step 4 adds one of each."""
    bid = b['id']
    if bid in ('hook', 'big', 'title', 'rule', 'cta'): return None
    if bid == 'answer':
        tc, tn = wt(b, 'co2'), wt(b, 'nadh')
        return seg(u, .2, .6), (2 if u >= tn else 1), (2 if u >= tc else 1), math.sin(math.pi * seg(u, tn, tn + .5)), math.sin(math.pi * seg(u, tc, tc + .5))
    if bid == 'callback':
        t2 = wt(b, 'second')
        return 1., 2, 2, math.sin(math.pi * seg(u, wt(b, 'nadh'), wt(b, 'nadh') + .5)), math.sin(math.pi * seg(u, t2, t2 + .5))
    return 1., 2, 2, 0, 0

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'KREBS CYCLE', W / 2, 410, fit(c, 'KREBS CYCLE', 104, 860), CREAM, 1, outline=14, sc=sc)
    k4 = .35 + .65 * seg(u, 0, .3)
    text(c, 'STEP 4', W / 2, 520, 96, GOLD, k4, outline=14, sc=.7 + .3 * back(k4))
    tcopy, tlearn, tboth = wt(b, 'copy'), wt(b, 'learn'), wt(b, 'both')
    gl = math.sin(math.pi * seg(u, tboth - .1, tboth + .7))
    for i, (x, ttl, r, p) in enumerate(((280, 'PDH', 'pyruvate', 'acetyl-CoA'), (800, 'STEP 4', 'α-ketoglutarate', 'succinyl-CoA'))):
        ki = seg(u, wt(b, 'pdh') - .3, wt(b, 'pdh') + .1) if i == 0 else seg(u, .25, .7)
        if ki <= 0: continue
        yy = lerp(60, 0, eout(ki))
        cx0 = x - 190
        if gl > 0:
            rg = cairo.RadialGradient(x, 860, 20, x, 860, 320); rg.add_color_stop_rgba(0, *GOLD, .25 * gl); rg.add_color_stop_rgba(1, *GOLD, 0)
            c.set_source(rg); c.arc(x, 860, 320, 0, 2 * math.pi); c.fill()
        card(c, cx0, 640 + yy, 380, 450, ki, CARD, GOLD if gl > .2 or i == 1 else None)
        text(c, ttl, x, 720 + yy, 64, GOLD, ki, 'black')
        text(c, r, x, 810 + yy, fit(c, r, 40, 330, 'xbold'), CREAM, ki, 'xbold')
        down_arrow(c, x, 840 + yy, 920 + yy, SOFT, ki, 8)
        text(c, p, x, 975 + yy, fit(c, p, 40, 330, 'xbold'), CREAM, ki, 'xbold')
        text(c, '+ CO₂  + NADH', x, 1045 + yy, 34, OX_C if i == 0 else GOLD, ki * seg(u, tcopy, tcopy + .4), 'black')
    ke = seg(u, tcopy - .2, tcopy + .15)
    text(c, '≈', W / 2 + 0, 900, 110, GOLD, ke, outline=12, sc=.6 + .4 * back(ke))

def sc_big(c, u, D, b, T):
    tk, tc, te, tb = wt(b, 'krebs'), wt(b, 'co2'), wt(b, 'electrons'), wt(b, 'both')
    ring(c, T, 1., hi=ease(seg(u, .1, 1.0)), pulse=math.sin(math.pi * seg(u, tb - .2, tb + .8)))
    pdh_entry(c, seg(u, .1, .5), 0, T)
    kz = seg(u, 0, .4)
    text(c, 'THE WHOLE CYCLE', W / 2, 365, 28, SOFT, kz, 'xbold', spacing=4)
    # carbons leave as CO2 at steps 3 and 4; electrons fly to carriers
    kc = seg(u, tc - .2, tc + 1.4)
    for j, i in enumerate((2, 3)):
        px, py = ring_pt(i + .5)
        if kc > 0: co2(c, px + 40 + 200 * eout(kc), py + 30 + 60 * eout(kc) if j else py - 120 - 40 * eout(kc), .55, T, clamp(kc * 3), 0)
    ke = seg(u, te - .2, te + 1.2)
    for j in range(5):
        an = 2 * math.pi * (j / 5) + T * .8
        sx, sy = ring_pt(3.5)
        spark(c, lerp(sx, 860, eout(ke)) + 30 * math.cos(an) * (1 - ke), lerp(sy, 1150, eout(ke)) + 30 * math.sin(an) * (1 - ke), 7, GOLD, ke * (1 - seg(u, te + 1.0, te + 1.3)))
    label(c, 'NADH', 860, 1150, GOLD, seg(u, te + .6, te + 1.0), 34)
    kb = seg(u, tb - .3, tb + .1)
    label(c, 'TODAY: STEP 4 · CO₂ + NADH', 470, 1160 if kb < 0 else 1160, GOLD, kb, 34)

def sc_answer(c, u, D, b, T):
    tcut, tc, tn, tadd = wt(b, 'cuts'), wt(b, 'co2'), wt(b, 'nadh'), wt(b, 'adds')
    pill(c, 'LIKE PDH', W / 2, 395, 40, GOLD, INK, seg(u, 0, .3), .7 + .3 * back(seg(u, 0, .4)))
    ex = lerp(-250, 130, eout(seg(u, 0, .8)))
    enzyme(c, ex, STAGE_Y, .52, 1., T, chomp=math.sin(math.pi * seg(u, tcut - .1, tcut + .4)), flip=True)
    kcut = seg(u, tcut, tcut + .5)
    cx = 560
    pts = chain_pts(cx, STAGE_Y, 5)
    tail = pts[-1]
    kco = seg(u, tadd - .1, tadd + .6)
    if kco <= 0:
        chain(c, cx, STAGE_Y, 5, 1., T, hidden=(4,) if kcut > 0 else ())
        label(c, 'α-KETOGLUTARATE · 5C', cx, 600, CREAM, seg(u, .3, .7) * (1 - kcut), 34)
    else:
        acyl_coa(c, cx - 40 * eout(kco), STAGE_Y, 4, 1., T, 1., kco, glow=math.sin(math.pi * kco))
        label(c, 'SUCCINYL-CoA · 4C', cx, 600, COA_C, kco, 34)
    if kcut > 0:
        fx = lerp(tail[0], 260, eout(seg(u, tcut, tc + .4))); fy = lerp(tail[1], 560, eout(seg(u, tcut, tc + .4)))
        ko = seg(u, tc - .5, tc)
        if ko < 1: sphere(c, fx, fy, BEAD, C_C, C_D, 1 - ko)
        co2(c, fx, fy, .85, T, ko, seg(u, tc - .1, tc + .3) * (1 - seg(u, tadd - .3, tadd)))
        for j in range(6):
            ang = j * 1.05 + .3; d = 40 + 140 * seg(u, tcut, tcut + .4)
            spark(c, tail[0] + math.cos(ang) * d, tail[1] + math.sin(ang) * d, 6, GOLD, 1 - seg(u, tcut + .1, tcut + .5))
    kn = seg(u, tn - .5, tn - .1)
    token(c, 870, STAGE_Y + 170, .62 * max(back(kn), .01), seg(u, tn - .3, tn + .05), T, clamp(kn * 2), glow=seg(u, tn - .2, tn + .3))
    y0 = 1165
    text(c, '− CO₂', 250, y0, 62, OX_C, seg(u, tc - .2, tc + .1), outline=12, sc=.7 + .3 * back(seg(u, tc - .2, tc + .2)))
    text(c, '+ NADH', 540, y0, 62, GOLD, seg(u, tn - .2, tn + .1), outline=12, sc=.7 + .3 * back(seg(u, tn - .2, tn + .2)))
    text(c, '+ CoA', 830, y0, 62, COA_C, seg(u, tadd - .1, tadd + .2), outline=12, sc=.7 + .3 * back(seg(u, tadd - .1, tadd + .3)))

def sc_hook2(c, u, D, b, T):
    tm, tw_, tmt = wt(b, 'mcat'), wt(b, 'why'), wt(b, 'match')
    pill(c, 'ON THE MCAT', W / 2, 400, 46, GOLD, INK, seg(u, tm - .3, tm), .6 + .4 * back(seg(u, tm - .3, tm + .1)))
    kw = seg(u, tw_ - .2, tw_ + .2)
    text(c, 'WHY DO THE', W / 2, 545, 72, CREAM, kw, outline=12, sc=.7 + .3 * back(kw))
    km = seg(u, tmt - .3, tmt + .1)
    text(c, 'TWO MATCH?', W / 2, 650, 96, GOLD, km, outline=14, sc=.7 + .3 * back(km))
    k = seg(u, 0, .5)
    chain(c, 260, 880, 3, .75, T, k)
    chain(c, 760, 880, 5, .75, T, k)
    text(c, '=', 470, 905, 90, GOLD, km * (.7 + .3 * math.sin(T * 6)), outline=10)
    text(c, 'PDH', 260, 1010, 38, SOFT, k, 'xbold'); text(c, 'STEP 4', 760, 1010, 38, SOFT, k, 'xbold')

def sc_why(c, u, D, b, T):
    tg, ta, tac = wt(b, 'grab'), wt(b, 'alphaketo'), wt(b, 'acid')
    kh = seg(u, ta - .3, ta + .3)
    kt = seg(u, ta - .2, ta + .2)
    text(c, 'α-KETO ACID', W / 2, 420, fit(c, 'α-KETO ACID', 100, 880), GOLD, kt, outline=14, sc=.7 + .3 * back(kt))
    k1 = seg(u, 0, .45); k2 = seg(u, .25, .7)
    keto_acid(c, 470, 700, 3, .8, T, k1, kh)
    label(c, 'pyruvate · 3C', 230, 570, SOFT, k1, 32)
    keto_acid(c, 420, 990, 5, .8, T, k2, kh, tail_acid=True)
    label(c, 'α-ketoglutarate · 5C', 290, 860, SOFT, k2, 32)
    kl = seg(u, tac, tac + .4)
    label(c, 'C=O next to COOH', 760, 560, GOLD, kl, 30)
    for i, y in enumerate((700, 990)):
        hx = (470 if i == 0 else 420) + ((3 if i == 0 else 5) - 1) / 2 * GAP * .8
        curved_arrow(c, 800, 590 if i == 0 else 600, hx + 40, y - 90, 40 if i == 0 else -60, GOLD, kl * .9, 6)

def sc_pair(c, u, D, b, T):
    tp, ta = wt(b, 'pyruvate'), wt(b, 'alphaketoglutarate')
    tac, tsc, tf = wt(b, 'acetylcoa'), wt(b, 'succinylcoa'), wt(b, 'four')
    for row, (y, n, t0, t1, rn, pn) in enumerate(((560, 3, tp, tac, 'pyruvate', 'acetyl-CoA'), (930, 5, ta, tsc, 'α-ketoglutarate', 'succinyl-CoA'))):
        k0 = seg(u, t0 - .4, t0)
        if k0 <= 0: continue
        k1 = seg(u, t1 - .5, t1)
        xr = 250
        chain(c, xr, y, n if k1 < .3 else n, .62, T, k0 * (1 - .65 * k1), shadow=False)
        text(c, rn, xr, y + 105, fit(c, rn, 36, 330, 'xbold'), CREAM, k0, 'xbold')
        text(c, f'{n}C', xr, y - 70, 36, SOFT, k0, 'black')
        right_arrow(c, 440, 560, y, GOLD, k0 * clamp(k1 * 3 + .3), 9)
        if k1 > 0:
            xp = 700
            acyl_coa(c, xp, y, n - 1, .62, T, 1., k1, glow=math.sin(math.pi * k1))
            text(c, pn, xp + 40, y + 105, fit(c, pn, 36, 340, 'xbold'), COA_C, k1, 'xbold')
            kf = seg(u, tf - .3, tf + .1) if row == 1 else k1
            text(c, f'{n - 1}C', xp, y - 70, 36, GOLD if row == 1 else SOFT, kf if row == 1 else k1, 'black', sc=1 + .2 * math.sin(math.pi * kf) if row == 1 else 1)
            co2(c, 500, y - 60 - 80 * eout(k1), .45, T, k1 * (1 - .3 * seg(u, t1 + .8, t1 + 1.5)), 0)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 680); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -490, -280, 980, 580, clamp(k * 1.5), CARD, GOLD, r=44)
    pill(c, 'AGAIN', 0, -280, 36, GOLD, INK, clamp(k * 1.5))
    text(c, 'OXIDATIVE', 0, -120, fit(c, 'OXIDATIVE', 110, 860), GOLD, clamp(k * 2), spacing=3)
    text(c, 'DECARBOXYLATION', 0, -10, fit(c, 'DECARBOXYLATION', 110, 880), GOLD, clamp(k * 2), spacing=2)
    s1 = 'oxidative: electrons go to NAD⁺ → NADH'; s2 = 'decarboxylation: a carbon leaves as CO₂'
    text(c, s1, 0, 100, fit(c, s1, 38, 860, 'semi'), (0.85, 0.89, 0.95), seg(u, .3, .7), 'semi')
    text(c, s2, 0, 170, fit(c, s2, 38, 860, 'semi'), CREAM, seg(u, .6, 1.0), 'semi')
    text(c, 'same reaction type as step 3 and PDH', 0, 240, 32, SOFT, seg(u, .9, 1.3), 'med')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 530 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 680 + math.sin(ang) * rr * .62, 5, (GOLD, OX_C, COA_C)[i % 3], a)

COF = [('thiamine', 'TPP', 'thiamine pyrophosphate (B1)', GOLD), ('lipoic', 'Lipoate', 'lipoic acid', TEAL), ('coa', 'CoA', 'coenzyme A', COA_C),
       ('fad', 'FAD', 'flavin adenine dinucleotide', (0.70, 0.62, 0.98)), ('nad', 'NAD⁺', 'nicotinamide adenine dinucleotide', NADC)]
def cof_rows(c, u, b, x0, y0, dy, a=1., static=False):
    for i, (w, short, long_, col) in enumerate(COF):
        ka = 1. if static else seg(u, wt(b, w) - .3, wt(b, w) + .05)
        ka *= a
        if ka <= 0: continue
        y = y0 + i * dy; xo = -40 * (1 - eout(ka))
        rrect(c, x0 + xo, y - 44, 220, 88, 26); c.set_source_rgba(*tint(col, .45), .9 * ka); c.fill_preserve()
        c.set_source_rgba(*col, ka); c.set_line_width(4); c.stroke()
        text(c, short, x0 + 110 + xo, y + 16, fit(c, short, 46, 190), col, ka, 'black')
        text(c, long_, x0 + 250 + xo, y + 13, fit(c, long_, 34, 560, 'semi'), CREAM, ka, 'semi', align='left')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 760); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -760)
    card(c, 90, 360, 900, 820, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'MCAT RULE', W / 2, 360, 38, GOLD, INK, clamp(k * 1.5))
    text(c, 'PDH and step 4 share', W / 2, 475, 48, CREAM, clamp(k * 1.5), 'black')
    text(c, '5 cofactors', W / 2, 535, 48, GOLD, clamp(k * 1.5), 'black')
    cof_rows(c, u, b, 130, 640, 120)
    c.restore()

def sc_callback(c, u, D, b, T):
    t2, tc, tn, te = wt(b, 'second'), wt(b, 'co2'), wt(b, 'nadh'), wt(b, 'etc')
    kz = eout(seg(u, 0, .6))
    ring(c, T, 1., 1., pulse=.5 + .5 * math.sin(T * 4))
    pdh_entry(c, .9, .4, T)
    text(c, 'ZOOM BACK OUT', W / 2, 365, 28, SOFT, seg(u, 0, .4), 'xbold', spacing=4)
    sx, sy = ring_pt(3.5)
    kc = seg(u, t2 - .2, tc + 1.0)
    co2(c, sx + 80 + 140 * eout(kc), sy - 80 - 120 * eout(kc), .6, T, clamp(kc * 3), seg(u, tc - .1, tc + .3))
    kn = seg(u, tn - .3, te + .2)
    token(c, lerp(sx + 40, 820, eout(kn)), lerp(sy + 40, 1095, eout(kn)), .55, 1., T, clamp(kn * 4), glow=kn)
    ke = seg(u, te - .3, te + .1)
    label(c, 'to the ETC  →  ATP', 700, 1215, TEAL, ke, 32, CREAM)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, MCAT Practice Hub line under it. Static after ~1 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 560, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, 'Krebs step 4 = PDH twin', W / 2, 395, fit(c, 'Krebs step 4 = PDH twin', 58, 820), GOLD, a, 'black')
    s = 'α-KG → succinyl-CoA + CO₂ + NADH'
    text(c, s, W / 2, 470, fit(c, s, 44, 820, 'xbold'), CREAM, a, 'xbold')
    # small labelled diagram: 5C -> 4C-CoA + CO2
    chain(c, 260, 640, 5, .42, T, a, wob=0, shadow=False)
    text(c, 'α-KG · 5C', 260, 735, 30, SOFT, a, 'xbold')
    right_arrow(c, 395, 480, 640, GOLD, a, 8)
    acyl_coa(c, 600, 640, 4, .42, T, a, 1.)
    text(c, 'succinyl-CoA · 4C', 650, 735, 30, COA_C, a, 'xbold')
    c.save(); c.translate(0, 0)
    co2(c, 885, 610, .42, 0, a, 0)
    c.restore()
    text(c, '+ CO₂', 885, 690, 28, OX_C, a, 'black')
    text(c, 'same 5 cofactors: TPP, lipoate, CoA, FAD, NAD⁺', W / 2, 805, fit(c, 'same 5 cofactors: TPP, lipoate, CoA, FAD, NAD⁺', 32, 820, 'semi'), SOFT, a, 'semi')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 985, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your MCAT biochem review', W / 2, 1070, fit(c, 'for your MCAT biochem review', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = 'MCAT practice questions → link in bio'
    text(c, hub, W / 2, 1170, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'why': sc_why, 'pair': sc_pair,
          'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .05, 'big': .15, 'answer': .3, 'hook2': .1, 'why': .3, 'pair': .3, 'title': .6, 'rule': .35, 'callback': .3, 'cta': 1.9}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'answer': OX_C, 'hook2': GOLD, 'why': GOLD, 'pair': COA_C, 'title': GOLD, 'rule': GOLD, 'callback': TEAL, 'cta': SKYBLUE}
REHOOK = {k: 0.0 for k in SCENES if k != 'hook'}

# ---------------------------------------------------------------- captions
EMPH = {'krebs', 'pdh', 'co2', 'nadh', 'coa', 'mcat', 'alphaketo', 'pyruvate', 'acetylcoa', 'succinylcoa', 'alphaketoglutarate',
        'oxidative', 'thiamine', 'etc', 'save', 'both', 'electrons', 'four', 'second', 'match'}
CAP_SIZE = 92
def clean(w):
    s = re.sub(r'^[^\w]+|[^\w\'+]+$', '', w)
    return 'NAD⁺' if s.startswith('NAD+') else s.replace('CO2', 'CO₂')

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
    z += .07 * (1 - eout(seg(u, 0, .32)))
    if b['id'] in REHOOK:
        r0 = REHOOK[b['id']]; z += .05 * math.sin(math.pi * seg(u, r0, r0 + .35))
    if b['id'] == 'cta': z = 1 + .02 * (1 - eout(seg(u, 0, .6)))       # end card holds still
    c.save(); c.translate(540, 760); c.scale(z, z); c.translate(-540, -760)
    SCENES[b['id']](c, u, b['D'], b, T)
    c.restore()
    if b['id'] != 'cta': badge(c, 1.)
    hs = hud_state(b, u)
    if hs: hud(c, (hs[1], 0, 0, hs[2]), (hs[3], 0, 0, hs[4]), hs[0])
    text(c, 'THE GOOD GRADE', W / 2, 205, 26, CREAM, .6, 'xbold', spacing=6)
    if b['id'] not in NOCAP:
        if b['id'] not in _GROUPS:
            _GROUPS[b['id']] = build_groups([(w, ws + b['lead'], we + b['lead']) for w, ws, we in b['words']], c)
        captions(c, _GROUPS[b['id']], u)
    vignette(c); grain(c, fi // 3)
    if u < .22 and b['t0'] > 0:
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
