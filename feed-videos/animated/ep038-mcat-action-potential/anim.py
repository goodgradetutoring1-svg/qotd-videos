"""Episode 038 (MCAT) — the action potential, whole topic: resting potential, threshold, Na+ in (depolarization), K+ out
(repolarization), propagation down the axon (format A; normal look; plain tooth, nerve, neuron, membrane and channels, no faces or names).
Base: ep035/ep010 look and tools. Polished motion-graphics look, drawn with Cairo.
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


# ---------------------------------------------------------------- ep038 kit: tooth, nerve, neuron, membrane, channels, ions, V(t) graph
NA_C, NA_D = (0.99, 0.68, 0.26), (0.62, 0.36, 0.06)      # sodium ion: amber
K_C, K_D = (0.72, 0.56, 0.99), (0.38, 0.24, 0.66)        # potassium ion: violet
DRUG_C, DRUG_D = (0.42, 0.78, 1.0), (0.14, 0.40, 0.66)   # numbing drug
NERVE_C = (0.99, 0.86, 0.52)
PAIN_C = (1.0, 0.42, 0.36)
GUM_C, GUM_D = (0.86, 0.45, 0.52), (0.52, 0.20, 0.27)
ENAM, ENAM_D = (0.98, 0.96, 0.92), (0.66, 0.64, 0.62)
PULP_C = (0.93, 0.50, 0.55)
MEM_C, MEM_D = (0.62, 0.78, 0.90), (0.30, 0.44, 0.58)
PROT_C, PROT_D = (0.36, 0.66, 0.62), (0.14, 0.38, 0.36)

def badge(c, a):
    if a <= .01: return
    pill(c, 'MCAT · BIO/BIOCHEM', W / 2, 272, 26, TEAL, CREAM, a)

def hud_state(b, u): return None
def hud(c, *a): pass

def ion(c, x, y, kind, s=1., a=1.):
    if a <= .01: return
    col, dk, lab = (NA_C, NA_D, 'Na⁺') if kind == 'na' else (K_C, K_D, 'K⁺')
    sphere(c, x, y, 30 * s, col, dk, a)
    text(c, lab, x, y + 9 * s, 24 * s, INK, a, 'black')

# ---- tooth + gum + nerve to the brain (the everyday moment)
TX, TY, TS = 300, 770, .88
def tooth(c, x, y, s, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.push_group()
    # gum
    rrect(c, -230, 70, 460, 330, 90)
    g = cairo.LinearGradient(0, 70, 0, 400); g.add_color_stop_rgb(0, *light(GUM_C, .12)); g.add_color_stop_rgb(1, *GUM_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(GUM_D, .8), 1); c.set_line_width(5); c.stroke()
    def outline_path():
        c.new_path(); c.move_to(-150, 0)
        c.curve_to(-172, -165, -62, -205, 0, -150); c.curve_to(62, -205, 172, -165, 150, 0)
        c.curve_to(142, 85, 118, 200, 80, 262); c.curve_to(60, 290, 38, 252, 34, 180)
        c.curve_to(28, 118, -28, 118, -34, 180); c.curve_to(-38, 252, -60, 290, -80, 262)
        c.curve_to(-118, 200, -142, 85, -150, 0); c.close_path()
    outline_path()
    g = cairo.LinearGradient(-150, -200, 150, 260); g.add_color_stop_rgb(0, *ENAM); g.add_color_stop_rgb(.6, *mix(ENAM, ENAM_D, .3)); g.add_color_stop_rgb(1, *ENAM_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(ENAM_D, .75), 1); c.set_line_width(6); c.stroke()
    # pulp + canals (where the nerve lives)
    c.new_path(); c.move_to(-70, -40)
    c.curve_to(-82, -112, -30, -122, 0, -92); c.curve_to(30, -122, 82, -112, 70, -40)
    c.curve_to(66, 40, 60, 150, 56, 236); c.line_to(44, 236); c.curve_to(40, 120, -40, 120, -44, 236)
    c.line_to(-56, 236); c.curve_to(-60, 150, -66, 40, -70, -40); c.close_path()
    c.set_source_rgba(*PULP_C, .95); c.fill()
    # highlight
    c.save(); c.translate(-80, -120); c.rotate(-.5); c.scale(1, .45); c.arc(0, 0, 40, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .55); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def _bez(p0, p1, p2, p3, n):
    out = []
    for i in range(n):
        t = i / (n - 1); m = 1 - t
        out.append((m ** 3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t ** 3 * p3[0],
                    m ** 3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t ** 3 * p3[1]))
    return out
def _nerve_pts():
    a = _bez((TX, TY + 215), (TX + 30, TY + 360), (620, TY + 390), (720, TY + 190), 60)
    b = _bez((720, TY + 190), (780, TY + 60), (820, TY - 40), (840, TY - 140), 50)
    pts = a + b[1:]
    d = [0.]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]): d.append(d[-1] + math.hypot(x1 - x0, y1 - y0))
    return pts, [x / d[-1] for x in d]
NERVE, NERVE_S = _nerve_pts()
def nerve_at(p):
    p = clamp(p)
    for i in range(1, len(NERVE_S)):
        if NERVE_S[i] >= p:
            k = (p - NERVE_S[i - 1]) / max(1e-9, NERVE_S[i] - NERVE_S[i - 1])
            return lerp(NERVE[i - 1][0], NERVE[i][0], k), lerp(NERVE[i - 1][1], NERVE[i][1], k)
    return NERVE[-1]
PB = .34                                      # where the numbing drug sits on the nerve

def brain(c, x, y, s=1., a=1., glow=0.):
    if a <= .01: return
    if glow > 0: spark(c, x, y, 40 * s, PAIN_C, glow * .6)
    c.save(); c.push_group()
    for dx, dy, r in ((-50, 8, 46), (-18, -26, 50), (26, -22, 48), (56, 10, 42), (14, 22, 50), (-30, 30, 40)):
        sphere(c, x + dx * s, y + dy * s, r * s, (0.93, 0.62, 0.70), (0.60, 0.30, 0.40), 1.)
    c.set_source_rgba(0.55, 0.26, 0.36, .8); c.set_line_width(4 * s)
    c.move_to(x - 4 * s, y - 64 * s); c.curve_to(x - 14 * s, y - 20 * s, x + 14 * s, y + 10 * s, x, y + 60 * s); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    text(c, 'brain', x - 108 * s, y + 20 * s, 32 * s, light((0.93, 0.62, 0.70), .3), a, 'xbold', align='right')

def syringe(c, x, y, ang, a=1., push=0.):
    """tip at (x, y); body extends up-right along angle ang"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(ang); c.push_group()
    c.set_source_rgba(0.80, 0.84, 0.90, 1); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(0, 0); c.line_to(110, 0); c.stroke()
    rrect(c, 110, -34, 230, 68, 16)
    g = cairo.LinearGradient(0, -34, 0, 34); g.add_color_stop_rgba(0, 0.90, 0.95, 1.0, .85); g.add_color_stop_rgba(1, 0.60, 0.70, 0.82, .85)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(0.35, 0.45, 0.58, 1); c.set_line_width(4); c.stroke()
    fl = 200 * (1 - push)
    rrect(c, 124, -22, 10 + fl, 44, 10); c.set_source_rgba(*DRUG_C, .85); c.fill()
    for k in range(4): c.move_to(160 + k * 45, -34); c.line_to(160 + k * 45, -14)
    c.set_source_rgba(0.35, 0.45, 0.58, 1); c.set_line_width(3); c.stroke()
    px = 340 - 190 * push
    c.rectangle(px, -8, 130, 16); c.set_source_rgba(0.70, 0.74, 0.80, 1); c.fill()
    rrect(c, px + 120, -40, 22, 80, 8); c.set_source_rgba(0.62, 0.66, 0.74, 1); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def tooth_scene(c, u, T, a=1., block=0., syr=0., pulses=1.):
    """tooth in the gum, its nerve running to the brain; pain pulses travel up unless the drug blocks the nerve"""
    tooth(c, TX, TY, TS, a)
    # nerve
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for wdt, col, al in ((30, tint(NERVE_C, .45), .9), (18, NERVE_C, 1.), (6, light(NERVE_C, .6), .8)):
        c.new_path(); c.move_to(*NERVE[0])
        for p in NERVE[1:]: c.line_to(*p)
        c.set_source_rgba(*col, al * a); c.set_line_width(wdt); c.stroke()
    c.restore()
    reach = 0.
    bx, by = nerve_at(PB)
    if block > 0:
        rg = cairo.RadialGradient(bx, by, 0, bx, by, 120); rg.add_color_stop_rgba(0, *DRUG_C, .55 * block * a); rg.add_color_stop_rgba(1, *DRUG_C, 0)
        c.set_source(rg); c.arc(bx, by, 120, 0, 2 * math.pi); c.fill()
        c.save(); c.set_source_rgba(*DRUG_C, .9 * block * a); c.set_line_width(7); c.arc(bx, by, 48 + 6 * math.sin(T * 4), 0, 2 * math.pi); c.stroke(); c.restore()
    if syr > 0:
        k = eout(syr); syringe(c, bx + 30 + 260 * (1 - k), by - 30 - 260 * (1 - k), -math.pi / 4, a * clamp(syr * 3), push=seg(syr, .5, 1.))
    # pain pulses from the tooth toward the brain
    for j in range(4):
        p = ((T * .55 + j / 4) % 1)
        stop = PB if block > .5 else 1.
        if p > stop:
            continue
        x, y = nerve_at(p); fade = 1 if p < stop - .04 else clamp((stop - p) / .04)
        spark(c, x, y, 14, PAIN_C, a * pulses * fade)
        if p > .9: reach = max(reach, 1 - (1 - p) / .1)
    # pulses that hit the block fizzle
    if block > .5:
        for j in range(3):
            p = ((T * 1.3 + j / 3) % 1)
            spark(c, bx - 30 + 60 * math.cos(j * 2.1 + T * 3) * p, by - 40 * p, 5, SKYBLUE, a * (1 - p) * .8)
    brain(c, 850, TY - 190, .85, a, reach * pulses * (1 - block))

def sc_moment(c, u, D, b, T):
    sc = .9 + .1 * back(seg(u, 0, .45))
    text(c, 'NUMBING SHOT', W / 2, 425, fit(c, 'NUMBING SHOT', 90, 860), CREAM, 1, outline=14, sc=sc)
    text(c, 'NEVER REACHES YOUR BRAIN', W / 2, 505, fit(c, 'NEVER REACHES YOUR BRAIN', 72, 880), GOLD, 1, outline=14, sc=sc)
    syr = seg(u, .25, 1.05)
    tooth_scene(c, u, T, 1., ease(seg(u, .95, 1.35)), syr)
    kp = seg(u, .9, 1.3)
    pill(c, 'action potentials', W / 2, 1175, 34, TEAL, CREAM, kp, .7 + .3 * back(kp))

def inset_membrane(c, cx, cy, r, u, T, a, blocked=1.):
    """zoom circle: nerve membrane, one Na+ channel plugged by the drug, Na+ bouncing off"""
    c.save(); c.arc(cx, cy, r, 0, 2 * math.pi); c.clip()
    g = cairo.LinearGradient(0, cy - r, 0, cy + r); g.add_color_stop_rgb(0, 0.10, 0.16, 0.26); g.add_color_stop_rgb(1, 0.18, 0.12, 0.20)
    c.set_source(g); c.paint()
    membrane(c, cx - r, cx + r, cy, 64, a, T)
    channel(c, cx, cy, 1., PROT_C, PROT_D, 0.55, a)
    sphere(c, cx, cy - 6, 28 * blocked + .1, DRUG_C, DRUG_D, a * blocked)
    for j in range(3):
        p = (T * .9 + j / 3) % 1; bounce = 1 - abs(1 - 2 * p)
        ion(c, cx - 70 + 70 * j, cy - 150 + 90 * bounce * (1 - .6 * blocked) , 'na', .85, a)
    text(c, 'outside', cx, cy - r + 50, 26, SOFT, a, 'xbold'); text(c, 'inside', cx, cy + r - 30, 26, SOFT, a, 'xbold')
    c.restore()
    c.save(); c.set_source_rgba(*DRUG_C, a); c.set_line_width(8); c.arc(cx, cy, r, 0, 2 * math.pi); c.stroke(); c.restore()

def sc_why(c, u, D, b, T):
    tb, ts, tf = wt(b, 'blocks'), wt(b, 'sodium'), wt(b, 'fire')
    text(c, 'HERE\'S WHY', W / 2, 400, 60, GOLD, seg(u, 0, .3), outline=12)
    tooth_scene(c, u, T, 1., 1., 0.)
    kz = ease(seg(u, tb - .4, tb + .3))
    bx, by = nerve_at(PB)
    if kz > .01:
        cx, cy = lerp(bx, 620, kz), lerp(by, 810, kz); r = lerp(20, 215, eout(kz))
        c.save(); c.set_source_rgba(*DRUG_C, .6 * kz); c.set_line_width(4); c.set_dash([10, 8]); c.move_to(bx, by); c.line_to(cx - r * .6, cy + r * .8); c.stroke(); c.restore()
        inset_membrane(c, cx, cy, r, u, T, kz)
        label(c, 'Na⁺ channel blocked', cx, cy - r - 40, DRUG_C, seg(u, ts - .1, ts + .3), 32)
    kg = seg(u, tf - .3, tf + .2)
    card(c, 130, 1135, 820, 96, kg, CARD, DRUG_C, r=28)
    s = 'No Na⁺ in → the nerve can\'t fire'
    text(c, s, W / 2, 1198, fit(c, s, 48, 780), CREAM, kg, 'black')

# ---- neuron
def neuron(c, x0, x1, y, T, a=1., spike=None, s=1., lab=0.):
    """soma + dendrites on the left, axon to the right, terminals; spike = position 0..1 along the axon (or None)"""
    if a <= .01: return
    c.save(); c.push_group()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    sx = x0 + 70 * s
    for k, (ang, L) in enumerate(((-2.4, 110), (-1.9, 130), (2.3, 120), (1.8, 100), (3.0, 95))):
        ex, ey = sx + math.cos(ang) * L * s, y + math.sin(ang) * L * s
        c.set_source_rgba(*tint(TEAL, .9), 1); c.set_line_width(16 * s); c.move_to(sx, y); c.line_to(ex, ey); c.stroke()
        for d in (-.5, .5):
            c.set_line_width(8 * s); c.move_to(ex, ey); c.line_to(ex + math.cos(ang + d) * 45 * s, ey + math.sin(ang + d) * 45 * s); c.stroke()
    ax0 = sx + 60 * s; ax1 = x1 - 60 * s
    g = cairo.LinearGradient(0, y - 14 * s, 0, y + 14 * s); g.add_color_stop_rgb(0, *light(TEAL, .3)); g.add_color_stop_rgb(1, *TEAL_D)
    rrect(c, ax0 - 10, y - 14 * s, ax1 - ax0 + 20, 28 * s, 14 * s); c.set_source(g); c.fill()
    for ang in (-.6, 0, .6):
        ex, ey = ax1 + math.cos(ang) * 60 * s, y + math.sin(ang) * 60 * s
        c.set_source_rgba(*TEAL, 1); c.set_line_width(10 * s); c.move_to(ax1, y); c.line_to(ex, ey); c.stroke()
        sphere(c, ex, ey, 14 * s, light(TEAL, .2), TEAL_D, 1.)
    sphere(c, sx, y, 70 * s, light(TEAL, .1), TEAL_D, 1.)
    sphere(c, sx + 8 * s, y + 4 * s, 26 * s, (0.50, 0.40, 0.75), (0.28, 0.20, 0.48), 1.)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    if spike is not None and 0 <= spike <= 1:
        xs = lerp(ax0, ax1, spike)
        for k in range(8):
            xx = xs - k * 22 * s
            if xx < ax0: break
            spark(c, xx, y, (16 - k * 1.6) * s, NA_C, a * (1 - k / 8))
    if lab > 0:
        text(c, 'axon', (ax0 + ax1) / 2, y - 40 * s, 30, SOFT, a * lab, 'xbold')
    return ax0, ax1

def sc_bridge(c, u, D, b, T):
    ta, tp = wt(b, 'action'), wt(b, 'potential')
    k1, k2 = seg(u, ta - .25, ta + .1), seg(u, tp - .2, tp + .15)
    text(c, 'HOW DOES AN', W / 2, 400, 60, SOFT, seg(u, 0, .3), outline=10)
    text(c, 'ACTION', W / 2, 525, fit(c, 'ACTION', 140, 900), GOLD, k1, outline=14, sc=.7 + .3 * back(k1))
    text(c, 'POTENTIAL WORK?', W / 2, 640, fit(c, 'POTENTIAL WORK?', 104, 900), CREAM, k2, outline=14, sc=.7 + .3 * back(k2))
    neuron(c, 110, 970, 900, T, seg(u, .1, .5), (T * .7) % 1.2, .9)

def sc_big(c, u, D, b, T):
    te, ts, tn = wt(b, 'electrical'), wt(b, 'signal'), wt(b, 'neuron')
    text(c, 'THE BIG PICTURE', W / 2, 395, 28, SOFT, seg(u, 0, .4), 'xbold', spacing=4)
    k = ease(seg(u, 0, .6))
    neuron(c, 110, 970, 700, T, k, (seg(u, te - .2, D - .4) * 1.15) % 1.15, 1., lab=seg(u, tn - .3, tn + .2))
    label(c, 'signal in', 190, 520, TEAL, seg(u, ts - .3, ts + .1), 32)
    label(c, 'signal out', 880, 590, NA_C, seg(u, ts, ts + .4), 32)
    # mini voltage trace: one spike = one action potential
    kc = seg(u, te - .3, te + .2)
    card(c, 250, 860, 580, 240, kc, CARD, (0.45, 0.52, 0.66), r=28)
    if kc > .01:
        c.save(); c.set_source_rgba(*NA_C, kc); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        prog = ease(seg(u, te - .1, te + 1.2))
        for i in range(121):
            p = i / 120
            if p > prog: break
            x = 290 + 500 * p; y = 1060 - (vm(p) + 90) / 130 * 170
            (c.move_to if i == 0 else c.line_to)(x, y)
        c.stroke(); c.restore()
        text(c, 'one action potential = one spike', W / 2, 905, 28, SOFT, kc, 'xbold')
    label(c, 'TODAY: THE WHOLE SPIKE', W / 2, 1200, GOLD, seg(u, tn, tn + .4), 34)

# ---- membrane potential graph
def vm(p):
    """membrane potential (mV) through one action potential, p = 0..1"""
    if p < .25: return -70.
    if p < .33: return lerp(-70, -55, ease((p - .25) / .08))
    if p < .45: return lerp(-55, 30, ease((p - .33) / .12))
    if p < .62: return lerp(30, -80, ease((p - .45) / .17))
    if p < .85: return lerp(-80, -70, ease((p - .62) / .23))
    return -70.
GX0, GX1, GYB, GYT = 250, 920, 1128, 868            # V = -90 at GYB, +40 at GYT
def gp(p, v): return GX0 + (GX1 - GX0) * p, GYB - (v + 90) / 130 * (GYB - GYT)

def graph(c, a=1., prog=0., thr=1., head=True, color_phases=0., T=0.):
    if a <= .01: return
    card(c, 90, 795, 900, 385, a, CARD, (0.45, 0.52, 0.66), r=30)
    text(c, 'membrane potential (mV)', GX0 - 20, 838, 26, SOFT, a, 'xbold', align='left')
    c.save(); c.set_source_rgba(*SOFT, a); c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(GX0, GYT - 10); c.line_to(GX0, GYB); c.line_to(GX1 + 10, GYB); c.stroke(); c.restore()
    for v in (30, 0, -70):
        x, y = gp(0, v); text(c, f'{v:+d}'.replace('+0', '0').replace('-', '−'), GX0 - 14, y + 9, 24, SOFT, a, 'xbold', align='right')
        c.save(); c.set_source_rgba(1, 1, 1, .07 * a); c.set_line_width(2); c.move_to(GX0, y); c.line_to(GX1, y); c.stroke(); c.restore()
    if thr > 0:
        x, y = gp(0, -55)
        c.save(); c.set_source_rgba(*RED, .85 * a * thr); c.set_line_width(3); c.set_dash([12, 10]); c.move_to(GX0, y); c.line_to(GX1, y); c.stroke(); c.restore()
        text(c, 'threshold', GX1, y - 12, 24, RED, a * thr, 'xbold', align='right')
    text(c, 'time', GX1 - 10, GYB + 38, 24, SOFT, a, 'xbold', align='right')
    if prog <= 0: return
    c.save(); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    n = 200; pts = [(i / n) for i in range(n + 1) if i / n <= prog] + [prog]
    def stroke_range(lo, hi, col):
        sel = [p for p in pts if lo <= p <= hi]
        if len(sel) < 2: return
        c.new_path(); c.move_to(*gp(sel[0], vm(sel[0])))
        for p in sel[1:]: c.line_to(*gp(p, vm(p)))
        c.set_source_rgba(*col, a); c.stroke()
    if color_phases > 0:
        stroke_range(0, .33, CREAM); stroke_range(.33, .45, mix(CREAM, NA_C, color_phases))
        stroke_range(.45, .62, mix(CREAM, K_C, color_phases)); stroke_range(.62, 1, CREAM)
    else:
        stroke_range(0, 1, CREAM)
    c.restore()
    if head:
        x, y = gp(prog, vm(prog)); spark(c, x, y, 11, GOLD, a)
        v = vm(prog); s = f'{v:.0f} mV'.replace('-', '−')
        if v >= 0: s = '+' + s
        pill(c, s, min(x + 90, GX1 - 40), max(y - 50, GYT + 10), 30, GOLD, INK, a)

# ---- membrane panel with an Na+ channel and a K+ channel
MY = 610; NAX, KX = 380, 720
def membrane(c, x0, x1, y, h, a, T):
    if a <= .01: return
    c.save()
    c.rectangle(x0, y - h / 2, x1 - x0, h); g = cairo.LinearGradient(0, y - h / 2, 0, y + h / 2)
    g.add_color_stop_rgba(0, *MEM_D, .5 * a); g.add_color_stop_rgba(.5, 0.85, 0.80, 0.62, .35 * a); g.add_color_stop_rgba(1, *MEM_D, .5 * a)
    c.set_source(g); c.fill()
    n = int((x1 - x0) / 26) + 1
    for i in range(n):
        x = x0 + i * 26 + 13
        for yy in (y - h / 2, y + h / 2): sphere(c, x, yy + math.sin(T * 2 + i) * 1.5, 11, MEM_C, MEM_D, a)
    c.restore()

def channel(c, x, y, s, col, dk, openk, a):
    if a <= .01: return
    gap = lerp(6, 46, clamp(openk)) * s
    for side in (-1, 1):
        cx = x + side * (gap / 2 + 26 * s)
        rrect(c, cx - 26 * s, y - 70 * s, 52 * s, 140 * s, 22 * s)
        g = cairo.LinearGradient(cx - 26 * s, 0, cx + 26 * s, 0); g.add_color_stop_rgba(0, *light(col, .2), a); g.add_color_stop_rgba(1, *dk, a)
        c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(dk, .8), a); c.set_line_width(4); c.stroke()

def charges(c, x0, x1, y, inside_pos, a):
    """+/- signs just outside and inside the membrane; inside_pos 0 = inside negative, 1 = inside positive"""
    if a <= .01: return
    for i in range(7):
        x = x0 + 40 + i * (x1 - x0 - 80) / 6
        if abs(x - NAX) < 60 or abs(x - KX) < 60: continue
        top = '−' if inside_pos > .5 else '+'; bot = '+' if inside_pos > .5 else '−'
        k = abs(inside_pos - .5) * 2
        text(c, top, x, y - 58, 44, RED if top == '+' else SKYBLUE, a * k, 'black')
        text(c, bot, x, y + 88, 44, RED if bot == '+' else SKYBLUE, a * k, 'black')

ION_OUT = [(150, 480), (260, 510), (520, 470), (610, 515), (850, 480), (940, 505), (450, 500)]
ION_IN_K = [(170, 705), (300, 712), (520, 735), (610, 710), (860, 740), (950, 715)]
def mem_panel(c, u, T, a=1., na_open=0., k_open=0., na_flow=0., k_flow=0., inside_pos=0., ions=1.):
    if a <= .01: return
    card(c, 90, 400, 900, 385, a, CARD, (0.45, 0.52, 0.66), r=30)
    c.save(); rrect(c, 92, 402, 896, 381, 28); c.clip()
    text(c, 'OUTSIDE', 140, 450, 24, SOFT, a, 'xbold', align='left'); text(c, 'INSIDE THE NEURON', 140, 770, 24, SOFT, a, 'xbold', align='left')
    membrane(c, 92, 988, MY, 60, a, T)
    channel(c, NAX, MY, 1., NA_C, NA_D, na_open, a); channel(c, KX, MY, 1., K_C, K_D, k_open, a)
    for j, (x, y) in enumerate(ION_OUT):
        ion(c, x, y + math.sin(T * 1.7 + j) * 6, 'na', .8, a * ions)
    for j, (x, y) in enumerate(ION_IN_K):
        ion(c, x, y + math.sin(T * 1.5 + j) * 6, 'k', .8, a * ions)
    # streams through the channels
    for j in range(5):
        p = (T * .9 + j / 5) % 1
        if na_flow > 0: ion(c, NAX + math.sin(p * 6 + j) * 4, lerp(470, 760, p), 'na', .75, a * na_flow * math.sin(math.pi * p))
        if k_flow > 0: ion(c, KX + math.sin(p * 6 + j) * 4, lerp(760, 470, p), 'k', .75, a * k_flow * math.sin(math.pi * p))
    charges(c, 92, 988, MY, inside_pos, a)
    c.restore()
    pill(c, 'Na⁺ channel', NAX, 385, 26, NA_C, INK, a * (.55 + .45 * clamp(na_open * 2)))
    pill(c, 'K⁺ channel', KX, 385, 26, K_C, INK, a * (.55 + .45 * clamp(k_open * 2)))

def sc_hook2(c, u, D, b, T):
    tm, ti, tw_ = wt(b, 'mcat'), wt(b, 'ions'), wt(b, 'when')
    pill(c, 'ON THE MCAT', W / 2, 395, 46, GOLD, INK, seg(u, tm - .3, tm), .6 + .4 * back(seg(u, tm - .3, tm + .1)))
    k = seg(u, .1, .5)
    graph(c, k, 0., 0., False)
    if k > .01:
        c.save(); c.set_source_rgba(*SOFT, .35 * k); c.set_line_width(6); c.set_dash([14, 12])
        for i in range(101):
            p = i / 100; (c.move_to if i == 0 else c.line_to)(*gp(p, vm(p)))
        c.stroke(); c.restore()
    ki = seg(u, ti - .3, ti + .1)
    ion(c, 360, 620, 'na', 1.6 * (.7 + .3 * back(ki)), ki); ion(c, 720, 620, 'k', 1.6 * (.7 + .3 * back(seg(u, ti, ti + .4))), seg(u, ti, ti + .4))
    kw = seg(u, tw_ - .3, tw_ + .1)
    text(c, 'IN?', 360, 740, 52, NA_C, kw, 'black', outline=10); text(c, 'OUT?', 720, 740, 52, K_C, kw, 'black', outline=10)
    x, y = gp(.4, 20); text(c, '?', x, y, 120, RED, kw * (.6 + .4 * math.sin(T * 5)), 'black', outline=10)

def sc_rest(c, u, D, b, T):
    tr, ts = wt(b, 'rest'), wt(b, 'seventy')
    mem_panel(c, u, T, 1., 0., 0., 0., 0., 0., 1.)
    graph(c, seg(u, 0, .3), .25 * ease(seg(u, .2, D - .3)), seg(u, ts, ts + .5))
    kl = seg(u, ts - .2, ts + .3)
    label(c, 'RESTING: INSIDE IS NEGATIVE', W / 2, 1222, SKYBLUE, kl, 28)

def sc_depol(c, u, D, b, T):
    tt, to, tr, tp = wt(b, 'threshold'), wt(b, 'open'), wt(b, 'rushes'), wt(b, 'positive')
    na = ease(seg(u, to - .3, to + .2))
    flow = seg(u, tr - .3, tr + .2)
    pos = ease(seg(u, tp - .5, tp + .2))
    mem_panel(c, u, T, 1., na, 0., flow, 0., pos)
    prog = lerp(.25, .33, ease(seg(u, tt - .4, tt + .3)))
    prog = lerp(prog, .45, ease(seg(u, tr - .2, tp + .2)))
    graph(c, 1., prog, 1.)
    label(c, 'DEPOLARIZATION: Na⁺ IN', W / 2, 1222, NA_C, seg(u, tp - .2, tp + .3), 28)

def sc_repol(c, u, D, b, T):
    to, tf, tn = wt(b, 'open'), wt(b, 'flows'), wt(b, 'negative')
    na = 1 - ease(seg(u, 0, .5))
    kk = ease(seg(u, to - .3, to + .2))
    flow = seg(u, tf - .3, tf + .2)
    pos = 1 - ease(seg(u, tn - .6, tn + .2))
    mem_panel(c, u, T, 1., na, kk, 0., flow, pos)
    prog = lerp(.45, 1., ease(seg(u, tf - .2, tn + .8)))
    graph(c, 1., prog, 1.)
    label(c, 'REPOLARIZATION: K⁺ OUT', W / 2, 1222, K_C, seg(u, tn - .2, tn + .3), 28)

def sc_travel(c, u, D, b, T):
    ts, tn, ta = wt(b, 'spike'), wt(b, 'next'), wt(b, 'axon')
    text(c, 'IT TRAVELS', W / 2, 400, 64, CREAM, seg(u, 0, .3), outline=12)
    text(c, 'DOWN THE AXON', W / 2, 480, fit(c, 'DOWN THE AXON', 64, 880), GOLD, seg(u, .1, .4), outline=12)
    sp = ease(seg(u, .2, D - .3))
    ax0, ax1 = neuron(c, 60, 1020, 780, T, 1., sp, 1.)
    # patches along the axon: each one fires as the spike reaches it, and opens the next
    n = 6
    for i in range(n):
        x = lerp(ax0 + 40, ax1 - 40, i / (n - 1)); pi_ = i / (n - 1)
        on = clamp(1 - abs(sp - pi_) * 5)
        pill(c, '+' if on > .3 else '−', x, 880, 28, NA_C if on > .3 else SKYBLUE, INK, .5 + .5 * on, .8 + .3 * on)
        if on > .2: down_arrow(c, x, 690, 748, NA_C, on, 7)
    text(c, 'Na⁺ in', lerp(ax0, ax1, sp), 670, 30, NA_C, seg(u, ts - .2, ts + .2), 'black')
    kn = seg(u, tn - .2, tn + .2)
    x = lerp(ax0, ax1, clamp(sp + .16))
    label(c, 'next patch', x, 980, GOLD, kn * (1 if sp < .9 else 0), 30)
    label(c, 'ONE SPIKE TRIGGERS THE NEXT', W / 2, 1120, GOLD, seg(u, ta - .2, ta + .3), 32)

def sc_rule(c, u, D, b, T):
    tn, tk = wt(b, 'depolarizes'), wt(b, 'repolarizes')
    text(c, 'THE MCAT RULE', W / 2, 400, 64, CREAM, seg(u, 0, .3), outline=12)
    k1, k2 = seg(u, tn - .5, tn), seg(u, tk - .5, tk)
    card(c, 110, 470, 410, 280, k1, CARD, NA_C); card(c, 560, 470, 410, 280, k2, CARD, K_C)
    ion(c, 315, 560, 'na', 1.5, k1); text(c, 'IN', 315, 680, 44, NA_C, k1, 'black'); text(c, '→ depolarize', 315, 728, 32, CREAM, k1, 'xbold')
    ion(c, 765, 560, 'k', 1.5, k2); text(c, 'OUT', 765, 680, 44, K_C, k2, 'black'); text(c, '→ repolarize', 765, 728, 32, CREAM, k2, 'xbold')
    graph(c, 1., 1., 1., False, color_phases=1.)
    x, y = gp(.38, -10); text(c, 'Na⁺ in', x - 20, y, 30, NA_C, k1, 'black', align='right')
    x, y = gp(.53, -10); text(c, 'K⁺ out', x + 24, y, 30, K_C, k2, 'black', align='left')

def sc_callback(c, u, D, b, T):
    tb, tn, tp = wt(b, 'block'), wt(b, 'spike'), wt(b, 'pain')
    text(c, 'ZOOM BACK OUT', W / 2, 395, 28, SOFT, seg(u, 0, .4), 'xbold', spacing=4)
    bl = ease(seg(u, tb - .2, tb + .5))
    tooth_scene(c, u, T, 1., bl, 0.)
    x, y = nerve_at(PB)
    label(c, 'Na⁺ channels blocked', x + 150, y - 90, DRUG_C, seg(u, tb, tb + .4), 30)
    kw = seg(u, tp - .3, tp + .2)
    card(c, 150, 1135, 780, 96, kw, CARD, GREEN_OK, r=28)
    s = 'No spike → no pain signal'
    text(c, s, W / 2, 1198, fit(c, s, 52, 740), CREAM, kw, 'black')

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, MCAT Practice Hub line under it. Static after ~1 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 580, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, 'Action potential:', W / 2, 385, 50, GOLD, a, 'black')
    s = 'Na⁺ in = depolarize · K⁺ out = repolarize'
    text(c, s, W / 2, 448, fit(c, s, 44, 830, 'black'), CREAM, a, 'black')
    # one small labelled diagram: the spike, rising phase Na+ (amber), falling phase K+ (violet)
    gx0, gx1, gyb, gyt = 300, 780, 790, 510
    def q(p, v): return gx0 + (gx1 - gx0) * p, gyb - (v + 90) / 130 * (gyb - gyt)
    c.save(); c.set_source_rgba(*SOFT, a); c.set_line_width(4); c.move_to(gx0, gyt); c.line_to(gx0, gyb); c.line_to(gx1, gyb); c.stroke(); c.restore()
    c.save(); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for lo, hi, col in ((0, .33, CREAM), (.33, .45, NA_C), (.45, .62, K_C), (.62, 1., CREAM)):
        c.new_path()
        for i in range(41):
            p = lo + (hi - lo) * i / 40; (c.move_to if i == 0 else c.line_to)(*q(p, vm(p)))
        c.set_source_rgba(*col, a); c.stroke()
    c.restore()
    x, y = q(.37, 0); text(c, 'Na⁺ in', x - 14, y, 30, NA_C, a, 'black', align='right')
    x, y = q(.54, 0); text(c, 'K⁺ out', x + 18, y, 30, K_C, a, 'black', align='left')
    x, y = q(.05, -70); text(c, 'rest −70 mV', x + 4, y + 40, 26, SKYBLUE, a, 'xbold', align='left')
    text(c, 'mV', gx0 - 14, gyt + 10, 24, SOFT, a, 'xbold', align='right'); text(c, 'time', gx1, gyb + 34, 24, SOFT, a, 'xbold', align='right')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1000, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your MCAT review', W / 2, 1085, fit(c, 'for your MCAT review', 60, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = 'MCAT practice questions → link in bio'
    text(c, hub, W / 2, 1185, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'hook2': sc_hook2, 'rest': sc_rest,
          'depol': sc_depol, 'repol': sc_repol, 'travel': sc_travel, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .25, 'why': .35, 'bridge': .25, 'big': .5, 'hook2': .3, 'rest': .35, 'depol': .4, 'repol': .45, 'travel': .4,
         'rule': .45, 'callback': .35, 'cta': 1.9}
NOCAP = {'bridge', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
NOFLASH = {'why'}                     # "here's why" stays in the same scene, no cut
GLOW = {'moment': RED, 'why': DRUG_C, 'bridge': GOLD, 'big': TEAL, 'hook2': GOLD, 'rest': SKYBLUE, 'depol': NA_C, 'repol': K_C,
        'travel': GOLD, 'rule': GOLD, 'callback': DRUG_C, 'cta': SKYBLUE}
REHOOK = {k: 0.0 for k in SCENES if k not in ('moment', 'why')}

# ---------------------------------------------------------------- captions
EMPH = {'sodium', 'potassium', 'spike', 'neuron', 'threshold', 'positive', 'negative', 'brain', 'axon', 'mcat', 'save',
        'seventy', 'depolarizes', 'repolarizes', 'pain', 'numbing', 'action', 'potential', 'blocks', 'fire', 'electrical', 'ions'}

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
