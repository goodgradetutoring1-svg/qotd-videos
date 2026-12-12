"""Episode 018 — Gene expression: transcription and translation (AP Bio Unit 6; format C, pause-and-predict; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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


# ================================================================ EPISODE 018 — Transcription and translation (format C, pause-and-predict). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
PURPLE = (0.70, 0.52, 0.95)                               # mRNA ribbon
BASECOL = {'A': (0.97, 0.46, 0.40), 'T': GOLD, 'U': (0.86, 0.62, 1.0), 'G': TEAL, 'C': SKYBLUE}
AA_COLS = [(0.97, 0.46, 0.40), GOLD, (0.45, 0.80, 0.60), SKYBLUE, (0.86, 0.62, 1.0)]
NUC_C, NUC_D = (0.25, 0.36, 0.58), (0.12, 0.18, 0.32)     # nucleus
RIB_C, RIB_D = (0.38, 0.70, 0.62), (0.15, 0.36, 0.32)     # ribosome
POL_C, POL_D = (0.98, 0.62, 0.30), (0.62, 0.32, 0.10)     # RNA polymerase
AP_LABEL = 'AP BIO · UNIT 6'
CODING = 'ATGGCTTTCGGA'                                    # coding strand (5'->3'); mRNA = same with U
TEMPLATE = ''.join({'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}[x] for x in CODING)
MRNA = CODING.replace('T', 'U')                            # AUG GCU UUC GGA = Met Ala Phe Gly
AAS = ['Met', 'Ala', 'Phe', 'Gly']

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
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, a); c.set_line_width(12 * s)
    c.move_to(x - 22 * s, y - 22 * s); c.line_to(x + 22 * s, y + 22 * s); c.move_to(x + 22 * s, y - 22 * s); c.line_to(x - 22 * s, y + 22 * s); c.stroke(); c.restore()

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

# ---------------------------------------------------------------- science objects (no faces)
def tile(c, ch, x, y, s=52, a=1., sc=1.):
    """one nucleotide base: a shaded rounded tile with its letter"""
    if a <= .01 or sc <= .02: return
    col = BASECOL[ch]
    c.save(); c.translate(x, y); c.scale(sc, sc)
    g = cairo.LinearGradient(0, -s / 2, 0, s / 2); g.add_color_stop_rgba(0, *light(col, .2), a); g.add_color_stop_rgba(1, *tint(col, .72), a)
    rrect(c, -s / 2, -s / 2, s, s, s * .26); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*tint(col, .45), a); c.set_line_width(3); c.stroke()
    rrect(c, -s / 2 + 5, -s / 2 + 4, s - 10, s * .22, s * .1); c.set_source_rgba(1, 1, 1, .22 * a); c.fill()
    text(c, ch, 0, s * .2, s * .56, INK, a, 'black')
    c.restore()

def backbone(c, pts, col, wd, a=1.):
    if a <= .01 or len(pts) < 2: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for colr, w_, al in ((tint(col, .45), wd + 6, a), (col, wd, a), (light(col, .5), wd * .3, .5 * a)):
        c.set_source_rgba(*colr, al); c.set_line_width(w_); c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.stroke()
    c.restore()

def mini_helix(c, cx, cy, w, h, T, a=1., n=7):
    """a small twisting double helix (for whole-picture diagrams)"""
    if a <= .01: return
    xs = [cx - w / 2 + w * i / 40 for i in range(41)]
    for ph, col in ((0, SKYBLUE), (math.pi, BASECOL['A'])):
        pts = [(x, cy + h / 2 * math.sin((x - cx) / w * 2 * math.pi * 1.6 + T * 2 + ph)) for x in xs]
        backbone(c, pts, col, 7, a)
    for i in range(n):
        x = cx - w / 2 + w * (i + .5) / n; ang = (x - cx) / w * 2 * math.pi * 1.6 + T * 2
        y1, y2 = cy + h / 2 * math.sin(ang), cy + h / 2 * math.sin(ang + math.pi)
        c.set_source_rgba(*(GOLD if i % 2 else TEAL), .85 * a); c.set_line_width(5); c.move_to(x, y1); c.line_to(x, y2); c.stroke()

def nucleus(c, x, y, r, T, a=1., helix=True):
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, x, y + r * .98, r * 1.6, .35)
    g = cairo.RadialGradient(x - r * .3, y - r * .35, r * .1, x, y, r * 1.05)
    g.add_color_stop_rgb(0, *light(NUC_C, .25)); g.add_color_stop_rgb(.7, *NUC_C); g.add_color_stop_rgb(1, *NUC_D)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(g); c.fill()
    for rr, al in ((r, .9), (r - 12, .5)):          # double membrane
        c.arc(x, y, rr, 0, 2 * math.pi); c.set_source_rgba(*light(NUC_C, .45), al); c.set_line_width(5); c.stroke()
    for k in range(8):                              # nuclear pores
        ang = k * math.pi / 4 + .2
        c.arc(x + math.cos(ang) * (r - 6), y + math.sin(ang) * (r - 6), 9, 0, 2 * math.pi); c.set_source_rgba(*BG0, .95); c.fill()
    if helix: mini_helix(c, x, y, r * 1.2, r * .42, T, 1)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def mrna_ribbon(c, x0, y0, x1, y1, T, a=1., wave=14, wd=12, bases=True):
    if a <= .01: return
    L = math.hypot(x1 - x0, y1 - y0); n = max(2, int(L / 12)); ux, uy = (x1 - x0) / L, (y1 - y0) / L; nx, ny = -uy, ux
    pts = [(x0 + ux * L * i / n + nx * wave * math.sin(i / n * L / 60 + T * 3), y0 + uy * L * i / n + ny * wave * math.sin(i / n * L / 60 + T * 3)) for i in range(n + 1)]
    backbone(c, pts, PURPLE, wd, a)
    if bases:
        for i in range(2, n - 1, 3):
            px, py = pts[i]; col = BASECOL['AUGC'[i % 4]]
            c.set_source_rgba(*col, .9 * a); c.set_line_width(5); c.move_to(px, py); c.line_to(px - nx * 16, py - ny * 16); c.stroke()

def ribosome(c, x, y, s=1., a=1., glow=0.):
    """two shaded subunits (large on top, small below); the mRNA runs between them at y"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s); c.push_group()
    if glow > 0:
        g = cairo.RadialGradient(0, -40, 10, 0, -40, 260); g.add_color_stop_rgba(0, *GOLD, .35 * glow); g.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(g); c.arc(0, -40, 260, 0, 2 * math.pi); c.fill()
    for (cy, rx, ry) in ((-78, 150, 96), (52, 118, 52)):
        soft_shadow(c, -rx, cy - ry, 2 * rx, 2 * ry, ry, a=.35, spread=12, dy=8)
        c.save(); c.translate(0, cy); c.scale(rx, ry)
        g = cairo.RadialGradient(-.3, -.4, .1, 0, 0, 1.05); g.add_color_stop_rgb(0, *light(RIB_C, .4)); g.add_color_stop_rgb(.65, *RIB_C); g.add_color_stop_rgb(1, *RIB_D)
        c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source(g); c.fill_preserve()
        c.set_source_rgba(*tint(RIB_D, .8), 1); c.set_line_width(4); c.stroke()
        c.save(); c.translate(-rx * .35, cy - ry * .45); c.scale(rx * .25, ry * .16); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(1, 1, 1, .3); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def polymerase(c, x, y, T, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y + 4 * math.sin(T * 4)); c.push_group()
    soft_shadow(c, -120, -110, 240, 220, 100, a=.35, spread=12, dy=8)
    c.save(); c.scale(125, 115)
    g = cairo.RadialGradient(-.3, -.4, .1, 0, 0, 1.05); g.add_color_stop_rgba(0, *light(POL_C, .4), .9); g.add_color_stop_rgba(.7, *POL_C, .78); g.add_color_stop_rgba(1, *POL_D, .85)
    c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*POL_D, 1); c.set_line_width(4); c.stroke()
    c.save(); c.translate(-45, -55); c.scale(32, 18); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .35); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def bead(c, x, y, r, col, a=1., sc=1.):
    if a <= .01 or sc <= .02: return
    r *= sc
    rg = cairo.RadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r * 1.1)
    rg.add_color_stop_rgba(0, *light(col, .45), a); rg.add_color_stop_rgba(.55, *col, a); rg.add_color_stop_rgba(1, *tint(col, .5), a)
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve()
    c.set_source_rgba(*tint(col, .4), a); c.set_line_width(max(2, r * .12)); c.stroke()
    c.set_source_rgba(1, 1, 1, .6 * a); c.arc(x - r * .35, y - r * .4, r * .2, 0, 2 * math.pi); c.fill()

def chain(c, pts, n, r, a=1., last_pop=1.):
    """amino-acid chain: beads on a thin link line"""
    if a <= .01 or n <= 0: return
    c.save(); c.set_source_rgba(*SOFT, .7 * a); c.set_line_width(6)
    c.move_to(*pts[0])
    for p in pts[1:n]: c.line_to(*p)
    c.stroke(); c.restore()
    for i in range(n):
        bead(c, pts[i][0], pts[i][1], r, AA_COLS[i % len(AA_COLS)], a, back(last_pop) if i == n - 1 else 1)

def cell(c, cx, cy, w, h, a=1.):
    """cell membrane outline with cytoplasm tint"""
    if a <= .01: return
    c.save(); c.translate(cx, cy); c.scale(w / 2, h / 2)
    g = cairo.RadialGradient(0, -.2, .1, 0, 0, 1.05); g.add_color_stop_rgba(0, .30, .55, .55, .20 * a); g.add_color_stop_rgba(1, .30, .55, .55, .08 * a)
    c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*light(TEAL, .3), .85 * a); c.set_line_width(7); c.stroke()

def dna_ladder(c, x0, y, T, a=1., n=12, dx=76, px=None, bubble=150, peel=None, mk=None):
    """DNA as a ladder: template strand on top, coding strand below. px = polymerase x (opens a bubble).
       mk(i) -> 0..1 how much of mRNA base i has been made (drawn by caller)."""
    if a <= .01: return
    tops, bots = [], []
    for i in range(n):
        x = x0 + i * dx
        op = 0 if px is None else ease(1 - clamp(abs(x - px) / bubble))
        tops.append((x, y - 34 - 92 * op)); bots.append((x, y + 34 + 18 * op))
    backbone(c, [(x0 - 40, tops[0][1] - 30)] + [(p[0], p[1] - 30) for p in tops] + [(x0 + n * dx - 36, tops[-1][1] - 30)], SKYBLUE, 10, a)
    backbone(c, [(x0 - 40, bots[0][1] + 30)] + [(p[0], p[1] + 30) for p in bots] + [(x0 + n * dx - 36, bots[-1][1] + 30)], light(SKYBLUE, .2), 10, a)
    for i in range(n):
        tile(c, TEMPLATE[i], tops[i][0], tops[i][1], 50, a); tile(c, CODING[i], bots[i][0], bots[i][1], 50, a)
    return tops, bots

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tn, tc = wt(b, 'doesnt'), wt(b, 'copy')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'TRANSCRIPTION', W / 2, 385, fit(c, 'TRANSCRIPTION', 92, 880), GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    text(c, '& TRANSLATION', W / 2, 475, fit(c, '& TRANSLATION', 92, 880), GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5 + 1)))
    myth = 'DNA LEAVES THE NUCLEUS'
    sz = fit(c, myth, 60, 860)
    ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 585, sz, CREAM, 1 - .45 * seg(u, tc - .5, tc), outline=12, sc=sc)
    wm = tw(c, myth, sz)
    strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 567, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 40, 522, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, tc - .6, tc - .1)
    text(c, 'IT SENDS A COPY', W / 2, 690, fit(c, 'IT SENDS A COPY', 80, 860), PURPLE, kh, outline=12, sc=.6 + .4 * back(kh))
    # nucleus with DNA inside, from frame 0; a copy (mRNA) slides out through a pore
    kn = back(seg(u, 0, .45)); r = 190 * max(.01, kn)
    nucleus(c, 420, 950, r, T, clamp(kn * 1.5))
    km = eout(seg(u, tc - .9, tc + .3))
    if km > 0:
        sx, sy = 420 + 150, 950 - 110
        mrna_ribbon(c, sx - 60, sy + 40, sx - 60 + (390 - 0) * km, sy + 40 - 60 * km, T, km)
    label(c, 'DNA stays inside', 420, 1185, SKYBLUE, seg(u, tn, tn + .3) * (1 - seg(u, tc - .3, tc)), 36)
    label(c, 'copy = mRNA', 760, 1185, PURPLE, seg(u, tc - .1, tc + .2), 36)

STRIP_Y = 800
def strip(c, T, a, k1, k2, hl=0.):
    """whole picture: DNA (nucleus) -> transcription -> mRNA -> translation -> protein"""
    nucleus(c, 180, STRIP_Y, 95, T, a)
    text(c, 'DNA', 180, STRIP_Y + 165, 40, SKYBLUE, a, 'black')
    mrna_ribbon(c, 455, STRIP_Y, 625, STRIP_Y, T, a * k1, wave=12)
    text(c, 'mRNA', 540, STRIP_Y + 165, 40, PURPLE, a * k1, 'black')
    pts = [(800 + 34 * math.cos(i * 1.1 + T * .8) * (i > 0) + i * 12, STRIP_Y + 70 - i * 34) for i in range(5)]
    pts = [(835 + 40 * math.sin(i * 1.3 + T), STRIP_Y + 80 - i * 40) for i in range(5)]
    chain(c, pts, 5, 22, a * k2)
    text(c, 'protein', 830, STRIP_Y + 165, 40, GOLD, a * k2, 'black')
    pulse = 1 + .06 * math.sin(T * 6) * hl
    arrow(c, 305, STRIP_Y, 430, STRIP_Y, SKYBLUE, 11 * pulse, a * k1, head=28)
    text(c, 'transcription', 362, STRIP_Y + 72, fit(c, 'transcription', 30, 200, 'xbold'), SKYBLUE, a * k1, 'xbold')
    arrow(c, 650, STRIP_Y, 750, STRIP_Y, GOLD, 11 * pulse, a * k2, head=28)
    text(c, 'translation', 700, STRIP_Y + 72, fit(c, 'translation', 30, 180, 'xbold'), GOLD, a * k2, 'xbold')
    if hl > 0:
        c.save(); c.set_dash([14, 10]); c.set_line_width(4)
        for x0, w_ in ((296, 144), (640, 120)):
            rrect(c, x0, STRIP_Y - 45, w_, 145, 26); c.set_source_rgba(*GOLD, .8 * hl * a); c.stroke()
        c.restore()

def sc_big(c, u, D, b, T):
    t1, t2 = wt(b, 'transcription'), wt(b, 'translation')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    text(c, 'EVERY PROTEIN:', W / 2, 415, 60, SOFT, seg(u, .1, .5), 'black', spacing=3)
    kt = seg(u, .5, .9)
    text(c, 'TWO STAGES', W / 2, 505, fit(c, 'TWO STAGES', 84, 860), GOLD, kt, outline=12, sc=.6 + .4 * back(kt))
    k1 = seg(u, t1 - .4, t1 + .1); k2 = seg(u, t2 - .4, t2 + .1)
    strip(c, T, clamp(k * 1.5), k1, k2, seg(u, t2 + .3, t2 + .7))
    kd = seg(u, t2 + .3, t2 + .7)
    if kd > 0:
        c.save(); c.set_dash([14, 10]); rrect(c, 120, 1060, 840, 82, 41); c.set_source_rgba(*GOLD, .9 * kd); c.set_line_width(4); c.stroke(); c.restore()
        s = 'TODAY: DNA → RNA → PROTEIN'
        text(c, s, 540, 1114, fit(c, s, 40, 780, 'xbold'), CREAM, kd, 'xbold')

def cell_scene(c, T, a, rib_glow=0., trip=0., ka=1.):
    """a cell: nucleus on the left, ribosomes out in the cytoplasm; trip 0..1 = mRNA travelling to the ribosome"""
    cell(c, 540, 790, 900, 420, a)
    nucleus(c, 330, 790, 135, T, a)
    for (x, y, s) in ((700, 660, .32), (820, 900, .3), (620, 930, .28)):
        ribosome(c, x, y, s, a * .8)
    ribosome(c, 790, 760, .5, a, rib_glow)
    if trip > 0:
        x = lerp(420, 700, eout(trip)); mrna_ribbon(c, x - 120, 790 - 6, x + 60, 790 - 6, T, a * clamp(trip * 4), wave=8, wd=10, bases=False)

def sc_quiz(c, u, D, b, T):
    k = seg(u, 0, .4)
    pill(c, 'PAUSE & PREDICT', W / 2, 290, 36, GOLD, INK, k, .7 + .3 * back(k))
    text(c, 'Where is the', W / 2, 395, 66, CREAM, seg(u, .05, .4), outline=12)
    text(c, 'protein built?', W / 2, 475, 66, GOLD, seg(u, .25, .6), outline=12)
    cell_scene(c, T, seg(u, 0, .35))
    ka = seg(u, .45, .8); kb = seg(u, .6, .95)
    option(c, 'A  in the nucleus', W / 2 - 60, 1060, SKYBLUE, ka, .6 + .4 * back(ka))
    option(c, 'B  at a ribosome', W / 2 - 60, 1165, light(RIB_C, .25), kb, .6 + .4 * back(kb))
    t0 = b['lead'] + b['dur'] + .05; t1 = D - .05
    kc = seg(u, t0 - .15, t0 + .1)
    if kc > 0:
        p = seg(u, t0, t1); n = max(1, 3 - int(p * 3))
        ring(c, 860, 1110, 66, 1 - p, n, kc * (1 - seg(u, t1 - .05, t1)))

def sc_answer(c, u, D, b, T):
    tr, to = wt(b, 'ribosome'), wt(b, 'outside')
    km = seg(u, tr - .3, tr + .15)
    shk = shake(u, tr, .45, 10)
    option(c, 'A  in the nucleus', W / 2 - 60 + shk, 1060, SKYBLUE, 1 - .55 * km, 1 - .1 * km)
    xmark(c, 800 + shk, 1060, 1.1, km)
    option(c, 'B  at a ribosome', W / 2 - 60, 1165, light(RIB_C, .25), 1, 1 + .08 * back(km))
    check(c, 800, 1165, 1.3, GREEN_OK, km)
    text(c, 'AT A RIBOSOME', W / 2, 360, fit(c, 'AT A RIBOSOME', 92, 860), GOLD, seg(u, tr - .3, tr + .1), outline=12, sc=.6 + .4 * back(seg(u, tr - .3, tr + .2)))
    ko = seg(u, to - .3, to + .1)
    text(c, 'outside the nucleus', W / 2, 455, fit(c, 'outside the nucleus', 64, 860, 'xbold'), CREAM, ko, 'xbold', outline=10, sc=.6 + .4 * back(ko))
    trip = seg(u, .05, tr + .2)
    cell_scene(c, T, 1, seg(u, tr - .1, tr + .4), trip)
    kc = seg(u, tr + .1, D)
    pts = [(790 - 20 * i, 680 - 34 * i) for i in range(5)]
    chain(c, pts, int(1 + 4 * kc), 16, kc > 0, (kc * 4) % 1)

def sc_hook2(c, u, D, b, T):
    te, tw_ = wt(b, 'exam'), wt(b, 'work')
    pill(c, 'ON THE AP BIO EXAM', W / 2, 330, 46, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tw_ - .7, tw_ - .2)
    text(c, 'HOW DOES', W / 2, 500, fit(c, 'HOW DOES', 92, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))
    text(c, 'THE COPY WORK?', W / 2, 600, fit(c, 'THE COPY WORK?', 100, 860), GOLD, kw, outline=14, sc=.6 + .4 * back(kw))
    k = seg(u, 0, .5)
    mini_helix(c, 230, 900, 260, 90, T, k)
    mrna_ribbon(c, 430, 900, 650, 900, T, k * seg(u, .2, .7), wave=12)
    pts = [(760 + 46 * i, 900 + 20 * math.sin(i + T * 2)) for i in range(4)]
    chain(c, pts, 4, 20, k * seg(u, .4, .9))
    for i, x in enumerate((330, 700)):
        kq = seg(u, tw_ - .4 + i * .12, tw_ - .1 + i * .12)
        text(c, '?', x + 15, 820 + 14 * math.sin(T * 3 + i), 84, GOLD, kq, 'black', outline=10, sc=.6 + .4 * back(kq))
    label(c, 'DNA', 230, 1040, SKYBLUE, k, 36); label(c, 'mRNA', 540, 1040, PURPLE, seg(u, .2, .7), 36); label(c, 'protein', 820, 1040, GOLD, seg(u, .4, .9), 36)

def sc_transcribe(c, u, D, b, T):
    tc, tm = wt(b, 'copies'), wt(b, 'messenger')
    k = seg(u, 0, .4)
    text(c, 'TRANSCRIPTION', W / 2, 330, fit(c, 'TRANSCRIPTION', 92, 880), SKYBLUE, k, outline=12, sc=.7 + .3 * back(k))
    text(c, 'DNA → mRNA  ·  in the nucleus', W / 2, 420, fit(c, 'DNA → mRNA  ·  in the nucleus', 48, 860, 'xbold'), CREAM, seg(u, .2, .6), 'xbold')
    x0, dx, y = 120, 76, 820
    px = lerp(x0 - 60, x0 + 11 * dx + 40, ease(seg(u, .25, D - .2)))
    dna_ladder(c, x0, y, T, k, px=px)
    # gene bracket
    c.save(); c.set_source_rgba(*GOLD, .8 * k); c.set_line_width(4)
    c.move_to(x0 - 26, 615); c.line_to(x0 - 26, 600); c.line_to(x0 + 11 * dx + 26, 600); c.line_to(x0 + 11 * dx + 26, 615); c.stroke(); c.restore()
    text(c, 'one gene', W / 2, 585, 34, GOLD, k, 'xbold')
    # mRNA builds behind the polymerase, pairing with the template strand, then peels away downward
    pts = []
    for i in range(12):
        x = x0 + i * dx; made = clamp((px - x) / 40)
        if made <= 0: continue
        peel = ease(clamp((px - x - 90) / 220))
        yy = y - 34 - 92 * ease(1 - clamp(abs(x - px) / 150)) + 56 + 300 * peel
        xx = x - 30 * peel
        pts.append((xx, yy + 30, MRNA[i], made))
    if pts:
        backbone(c, [(p[0], p[1]) for p in pts], PURPLE, 10, 1)
        for xx, yy, ch, made in pts: tile(c, ch, xx, yy - 30, 50, 1, .3 + .7 * back(made))
    polymerase(c, px, y - 10, T, k)
    label(c, 'RNA polymerase', clamp((px - 90) / 1000) * 0 + 540, 1180, POL_C, seg(u, .3, .7) * (1 - seg(u, tm - .4, tm - .1)), 36)
    label(c, 'messenger RNA (mRNA)', 540, 1180, PURPLE, seg(u, tm - .1, tm + .2), 36)

def mrna_track(c, T, a, y, shift, hl=-1, codon_marks=True):
    """the mRNA as a row of base tiles grouped into codons; shift = x offset (the mRNA slides left through the ribosome)"""
    x0 = 300 - shift; dx = 62
    backbone(c, [(x0 - 50, y + 32)] + [(x0 + i * dx, y + 32) for i in range(12)] + [(x0 + 12 * dx, y + 32)], PURPLE, 10, a)
    for i, ch in enumerate(MRNA):
        x = x0 + i * dx
        if -40 < x < W + 40: tile(c, ch, x, y, 48, a)
    if codon_marks:
        for j in range(4):
            xa, xb = x0 + 3 * j * dx - 26, x0 + (3 * j + 2) * dx + 26
            on = j == hl
            c.save(); c.set_line_width(5 if on else 3); c.set_source_rgba(*(GOLD if on else SOFT), (1 if on else .45) * a)
            c.move_to(xa, y + 52); c.line_to(xa, y + 62); c.line_to(xb, y + 62); c.line_to(xb, y + 52); c.stroke(); c.restore()

def sc_translate(c, u, D, b, T):
    tt = wt(b, 'three')
    k = seg(u, 0, .4)
    text(c, 'TRANSLATION', W / 2, 330, fit(c, 'TRANSLATION', 92, 880), GOLD, k, outline=12, sc=.7 + .3 * back(k))
    text(c, 'mRNA → protein  ·  at a ribosome', W / 2, 420, fit(c, 'mRNA → protein  ·  at a ribosome', 48, 860, 'xbold'), CREAM, seg(u, .2, .6), 'xbold')
    y = 880; step = seg(u, tt - .2, D - .3)
    shift = 186 * 2 * ease(step) if step > 0 else 0
    j = min(3, int(shift / 186 + .5))
    ribosome(c, 362, y - 8, 1.0, k)                        # behind the mRNA
    mrna_track(c, T, seg(u, .1, .5), y, shift, j)
    kt = seg(u, tt - .2, tt + .2)
    label(c, '3 bases = 1 codon', 540, 1180, GOLD, kt, 38)
    label(c, 'ribosome', 362, 640, light(RIB_C, .3), seg(u, .3, .7) * (1 - kt), 34)

def sc_codon(c, u, D, b, T):
    ta = wt(b, 'amino')
    k = seg(u, 0, .35)
    text(c, '1 CODON =', W / 2, 330, 80, CREAM, k, outline=12, sc=.7 + .3 * back(k))
    text(c, '1 AMINO ACID', W / 2, 425, fit(c, '1 AMINO ACID', 92, 860), GOLD, k, outline=12, sc=.7 + .3 * back(k))
    y = 880
    p = seg(u, .1, D - .4) * 4                             # 0..4 codons read
    n = min(4, int(p) + 1); frac = p - int(p)
    shift = 186 * min(3, p)
    ribosome(c, 362, y - 8, 1.0, 1)
    mrna_track(c, T, 1, y, shift, min(3, int(p)))
    pts = [(362 - 26 * i + 10 * math.sin(T * 2 + i), 700 - 70 * i) for i in range(4)]
    pts = [(362 + 70 * i * .9, 700 - 62 * i + 16 * math.sin(T * 2 + i)) for i in range(4)]
    for i in range(n):
        pop = back(seg(frac if i == n - 1 else 1, 0, .35))
        bead(c, pts[i][0], pts[i][1], 32, AA_COLS[i], 1, max(.02, pop))
        if i: c.save(); c.set_source_rgba(*SOFT, .7); c.set_line_width(6); c.move_to(*pts[i - 1]); c.line_to(*pts[i]); c.stroke(); c.restore()
        text(c, AAS[i], pts[i][0], pts[i][1] + 9, 24, INK, max(0, pop - .2), 'black')
    cur = min(3, int(p))
    s = f'{MRNA[3 * cur:3 * cur + 3]} → {AAS[cur]}'
    label(c, s, 540, 1180, GOLD, seg(u, .2, .5), 40)
    label(c, 'growing chain', 760, 600, light(AA_COLS[2], .2), seg(u, wt(b, 'growing') - .2, wt(b, 'growing') + .2), 32)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 640); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -280, 960, 560, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "THAT'S", 0, -160, 58, SOFT, clamp(k * 2), spacing=3)
    text(c, 'GENE', 0, -50, 120, GOLD, clamp(k * 2), spacing=2)
    text(c, 'EXPRESSION', 0, 60, fit(c, 'EXPRESSION', 110, 860), GOLD, clamp(k * 2), spacing=2)
    text(c, 'DNA → RNA → protein', 0, 165, fit(c, 'DNA → RNA → protein', 58, 820, 'xbold'), CREAM, seg(u, .4, .8), 'xbold')
    text(c, '(the central dogma)', 0, 228, 38, SOFT, seg(u, .7, 1.1), 'semi')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 640 + math.sin(ang) * rr * .62, 5, (GOLD, SKYBLUE, PURPLE)[i % 3], a)

def rule_rows(c, y1, y2, a, k1, k2, T, x0=150, wide=820, size=52):
    """two rows: helix -> ribbon (transcription), ribbon -> beads (translation)"""
    mini_helix(c, x0 + 40, y1, 90, 44, T, a * k1, n=4)
    arrow(c, x0 + 92, y1, x0 + 122, y1, SKYBLUE, 6, a * k1, head=16)
    text(c, 'Transcription', x0 + 170, y1 - 8, fit(c, 'Transcription', size, wide - 200), CREAM, a * k1, 'black', 'left')
    text(c, 'makes RNA (DNA → mRNA)', x0 + 170, y1 + 50, fit(c, 'makes RNA (DNA → mRNA)', 38, wide - 200, 'xbold'), SKYBLUE, a * k1, 'xbold', 'left')
    mrna_ribbon(c, x0 - 4, y2, x0 + 56, y2, T, a * k2, wave=6, wd=8, bases=False)
    for i in range(3): bead(c, x0 + 78 + i * 24, y2 - 6 + 8 * (i % 2), 12, AA_COLS[i], a * k2)
    text(c, 'Translation', x0 + 170, y2 - 8, fit(c, 'Translation', size, wide - 200), CREAM, a * k2, 'black', 'left')
    text(c, 'makes protein (at a ribosome)', x0 + 170, y2 + 50, fit(c, 'makes protein (at a ribosome)', 38, wide - 200, 'xbold'), GOLD, a * k2, 'xbold', 'left')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    t1, t2 = wt(b, 'transcription'), wt(b, 'translation')
    c.save(); c.translate(W / 2, 700); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -700)
    card(c, 90, 380, 900, 700, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 380, 38, GOLD, INK, clamp(k * 1.5))
    text(c, 'Gene expression', W / 2, 500, 64, GOLD, clamp(k * 1.5), 'black')
    rule_rows(c, 660, 900, clamp(k * 1.5), seg(u, t1 - .3, t1 + .1), seg(u, t2 - .3, t2 + .1), T)
    c.restore()

def sc_callback(c, u, D, b, T):
    th, tc = wt(b, 'home'), wt(b, 'copies')
    k = seg(u, 0, .4)
    text(c, 'DNA STAYS HOME', W / 2, 330, fit(c, 'DNA STAYS HOME', 84, 860), SKYBLUE, seg(u, th - .5, th), outline=12)
    kc = seg(u, tc - .3, tc + .2)
    text(c, 'COPIES GET READ', W / 2, 425, fit(c, 'COPIES GET READ', 76, 860), GOLD, kc, outline=12, sc=.6 + .4 * back(kc))
    cell(c, 540, 820, 900, 520, k)
    nucleus(c, 300, 820, 150, T, k)
    ribs = ((720, 650), (800, 860), (640, 1000))
    for i, (rx, ry) in enumerate(ribs):
        ribosome(c, rx, ry, .34, k)
        ph = (u * .45 + i * .33) % 1
        sx, sy = 430, 820
        x = lerp(sx, rx - 50, eout(ph)); yv = lerp(sy, ry, eout(ph))
        mrna_ribbon(c, x - 70, yv, x + 10, yv, T, kc * math.sin(math.pi * ph), wave=6, wd=8, bases=False)
        n = 1 + int(3 * ((u * .6 + i * .3) % 1))
        chain(c, [(rx + 40 + 22 * j, ry - 50 - 26 * j) for j in range(4)], n, 11, kc)
    s = 'DNA → mRNA → protein'
    text(c, s, W / 2, 1160, fit(c, s, 42, 860, 'xbold'), SOFT, seg(u, tc, tc + .6), 'xbold')

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 540, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, 'Gene expression', W / 2, 395, 56, GOLD, a, 'black')
    rule_rows(c, 520, 700, a, 1, 1, T, x0=140, wide=840, size=48)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 955, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next bio exam', W / 2, 1040, 56, light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free biology questions → link in bio'
    text(c, hub, W / 2, 1140, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'quiz': sc_quiz, 'answer': sc_answer, 'hook2': sc_hook2, 'transcribe': sc_transcribe,
          'translate': sc_translate, 'codon': sc_codon, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': 0, 'big': 0, 'quiz': 1.5, 'answer': .2, 'hook2': .05, 'transcribe': .2, 'translate': .2, 'codon': .25, 'title': .2,
         'rule': .15, 'callback': .2, 'cta': 1.3}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': PURPLE, 'big': TEAL, 'quiz': RIB_C, 'answer': GOLD, 'hook2': RED, 'transcribe': SKYBLUE, 'translate': GOLD, 'codon': (0.45, 0.80, 0.60),
        'title': GOLD, 'rule': GOLD, 'callback': PURPLE, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'quiz': 0.0, 'answer': 0.0, 'hook2': 0.0, 'transcribe': 0.0, 'translate': 0.0, 'codon': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}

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
EMPH = {'dna', 'nucleus', 'copy', 'protein', 'proteins', 'transcription', 'translation', 'ribosome', 'outside', 'exam', 'ap', 'gene', 'messenger', 'mrna', 'three', 'codon', 'amino', 'chain', 'expression', 'rna', 'home', 'copies', 'stages'}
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
