"""Episode 014 — DNA replication is semiconservative (AP Bio Unit 6; format A, explainer; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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


# ================================================================ EPISODE 014 — DNA replication is semiconservative (format A, explainer). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
OLD = light(TEAL, .25); NEW = GOLD; POLY = (0.58, 0.48, 0.90)
BASE_COL = {'A': (0.97, 0.46, 0.40), 'T': (0.72, 0.56, 0.98), 'G': (0.45, 0.85, 0.55), 'C': (0.42, 0.70, 1.0)}
COMP = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
SEQ = 'ATGCTAGC'; CSEQ = ''.join(COMP[x] for x in SEQ)
XS = [152 + i * 111 for i in range(8)]
BL = 46                     # length of one base (half a rung)
AP_LABEL = 'AP BIO · UNIT 6'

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

def wy(x, y, wob, T):
    return y + wob * math.sin(x * .018 + T * 2.2)

def backbone(c, x0, x1, y, col, a=1., T=0., wob=0., wd=22):
    if a <= .01 or x1 - x0 < 2: return
    pts = [(x, wy(x, y, wob, T)) for x in np.arange(x0, x1 + 1, 8)]
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for colr, w_, al, dy in ((tint(col, .42), wd + 8, a, 0), (col, wd, a, 0), (light(col, .55), wd * .28, .55 * a, -wd * .22)):
        c.new_path(); c.move_to(pts[0][0], pts[0][1] + dy)
        for x, yy in pts[1:]: c.line_to(x, yy + dy)
        c.set_source_rgba(*colr, al); c.set_line_width(w_); c.stroke()
    c.restore()

def base(c, x, y, dirn, letter, a=1., sc=1., lab=True):
    """one base sticking out of a backbone at (x, y); dirn=+1 points down, -1 points up"""
    if a <= .01 or sc <= .01: return
    col = BASE_COL[letter]; L = BL * sc; w = 46 * sc
    y0, y1 = (y, y + L) if dirn > 0 else (y - L, y)
    c.save(); c.push_group()
    rrect(c, x - w / 2, y0, w, y1 - y0, 12 * sc)
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0); g.add_color_stop_rgb(0, *light(col, .2)); g.add_color_stop_rgb(1, *tint(col, .72))
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(col, .5)); c.set_line_width(3); c.stroke()
    rrect(c, x - w / 2 + 6, y0 + 4, w * .22, (y1 - y0) - 8, 5); c.set_source_rgba(1, 1, 1, .25); c.fill()
    if lab and sc > .6: text(c, letter, x, (y0 + y1) / 2 + 11 * sc, 30 * sc, INK, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def half(c, y, dirn, seq, col, a=1., T=0., k=1., wob=0., lab=True, front_pop=True):
    """a strand at y with its bases pointing dirn; k = how much of it exists (grows left to right)"""
    if a <= .01 or k <= .001: return
    x0 = XS[0] - 50; x1 = XS[-1] + 50; xf = lerp(x0, x1, clamp(k))
    for x, l in zip(XS, seq):
        if x <= xf:
            pp = back(clamp((xf - x) / 70)) if front_pop and k < 1 else 1.
            base(c, x, wy(x, y, wob, T), dirn, l, a, pp, lab)
    backbone(c, x0, xf, y, col, a, T, wob)
    for x in XS:
        if x <= xf: sphere(c, x, wy(x, y, wob, T), 13, light(col, .15), tint(col, .55), a)
    return xf

def nuc(c, x, y, letter, dirn=-1, a=1., col=NEW, sc=1.):
    """a free nucleotide: one base plus its sugar-phosphate bead"""
    if a <= .01: return
    base(c, x, y, dirn, letter, a, sc)
    sphere(c, x, y, 13 * sc, light(col, .15), tint(col, .55), a)

def ladder(c, cy, T, sep=0., grow=0., a=1., wob=0., free=0.):
    """the replication picture: old strands (teal) unzip, new strands (gold) grow on each one"""
    yt = cy - 50 - 120 * sep; yb = cy + 50 + 120 * sep
    half(c, yt, +1, SEQ, OLD, a, T, 1, wob * (1 - sep))
    half(c, yb, -1, CSEQ, OLD, a, T, 1, wob * (1 - sep))
    if grow > 0:
        xf = half(c, yt + 100, -1, CSEQ, NEW, a, T, grow)
        half(c, yb - 100, +1, SEQ, NEW, a, T, grow)
        if free > 0 and grow < 1:
            for i, l in enumerate('AGTC'):
                ph = (T * .6 + i * .25) % 1
                x = xf + 90 + 160 * (1 - ph); yy = cy + (60 if i % 2 else -60) + 30 * math.sin(T * 3 + i)
                if x < W - 60: nuc(c, x, yy, l, -1 if i % 2 == 0 else 1, a * free * math.sin(math.pi * ph), sc=.8)

def mini(c, x0, x1, y, top, bot, a=1., gap=48, n=6, wd=11):
    """small double helix icon: two backbones with base-pair rungs"""
    if a <= .01: return
    keys = 'AGCTGA'
    for i in range(n):
        x = lerp(x0 + 16, x1 - 16, i / (n - 1)); l = keys[i % 6]
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*BASE_COL[l], a); c.set_line_width(9); c.move_to(x, y + 4); c.line_to(x, y + gap / 2 - 2); c.stroke()
        c.set_source_rgba(*BASE_COL[COMP[l]], a); c.move_to(x, y + gap / 2 + 2); c.line_to(x, y + gap - 4); c.stroke()
    backbone(c, x0, x1, y, top, a, wd=wd); backbone(c, x0, x1, y + gap, bot, a, wd=wd)

def poly(c, x, y, a=1., T=0.):
    """DNA polymerase: a plain translucent enzyme shape (no face)"""
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, x, y + 100, 240, .35)
    for dx, dy, rx, ry in ((-30, -10, 120, 95), (55, 15, 90, 80)):
        c.save(); c.translate(x + dx, y + dy + 4 * math.sin(T * 3 + dx)); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        g = cairo.RadialGradient(x + dx - rx * .3, y + dy - ry * .4, 5, x + dx, y + dy, rx * 1.1)
        g.add_color_stop_rgba(0, *light(POLY, .45), .82); g.add_color_stop_rgba(.6, *POLY, .70); g.add_color_stop_rgba(1, *tint(POLY, .55), .78)
        c.set_source(g); c.fill_preserve(); c.set_source_rgba(*tint(POLY, .5), .9); c.set_line_width(4); c.stroke()
    c.save(); c.translate(x - 70, y - 55); c.rotate(-.5); c.scale(34, 14); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .45); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def cellshape(c, x, y, r, a=1., T=0., squeeze=0.):
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, x, y + r + 10, r * 1.6, .35)
    c.save(); c.translate(x, y); c.scale(1 + .03 * math.sin(T * 2), 1 - .03 * math.sin(T * 2))
    c.arc(0, 0, r, 0, 2 * math.pi); c.restore()
    g = cairo.RadialGradient(x - r * .3, y - r * .35, r * .1, x, y, r)
    g.add_color_stop_rgba(0, *light(TEAL, .35), .35); g.add_color_stop_rgba(.8, *TEAL, .22); g.add_color_stop_rgba(1, *light(TEAL, .2), .5)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*light(TEAL, .45), .95); c.set_line_width(7); c.stroke()
    c.save(); c.translate(x - r * .45, y - r * .5); c.rotate(-.6); c.scale(r * .22, r * .08); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .3); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def strike(c, x0, x1, y, k, a=1.):
    if k <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, .95 * a); c.set_line_width(12)
    c.move_to(x0, y); c.line_to(lerp(x0, x1, eout(k)), y - 6 * eout(k)); c.stroke(); c.restore()

def magnifier(c, x, y, s, a=1., rot=-.6):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    rrect(c, -18, 110, 36, 170, 18); g = cairo.LinearGradient(-18, 0, 18, 0); g.add_color_stop_rgba(0, *light(GOLD_D, .2), a); g.add_color_stop_rgba(1, *tint(GOLD_D, .6), a)
    c.set_source(g); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .10 * a); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(*GOLD, a); c.set_line_width(22); c.stroke()
    c.set_source_rgba(1, 1, 1, .5 * a); c.save(); c.translate(-45, -50); c.rotate(-.6); c.scale(1, .4); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tb, th = wt(b, 'brandnew'), wt(b, 'half')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'DNA REPLICATION', W / 2, 385, 76, GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = 'A BRAND-NEW COPY'
    sz = fit(c, myth, 72, 840)
    ks = seg(u, tb - .05, tb + .45)
    text(c, myth, W / 2, 515, sz, CREAM, 1 - .45 * seg(u, th - .3, th + .1), outline=12, sc=sc)
    wm = tw(c, myth, sz)
    strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 495, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 40, 445, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, th - .3, th + .15)
    text(c, 'EACH COPY KEEPS HALF', W / 2, 630, fit(c, 'EACH COPY KEEPS HALF', 80, 860), GOLD, kh, outline=12, sc=.6 + .4 * back(kh))
    # the double helix is already unzipping on frame 0; new strands build on each old one
    sep = ease(seg(u, -.4, 1.3)); grow = eout(seg(u, 1.4, D - .5))
    ladder(c, 890, T, sep, grow, 1, wob=10, free=1)

CY_R = 760
PH_ARCS = [('G1', 'grow', .40, (0.36, 0.46, 0.62)), ('S', 'copy DNA', .30, GOLD), ('G2', 'prepare', .15, (0.36, 0.46, 0.62)), ('M', 'divide', .15, TEAL)]
def cycle_ring(c, T, a=1., hl=0., spin=0., cx=540, cy=CY_R, r=230, sc=1.):
    if a <= .01: return
    c.save(); c.translate(cx, cy); c.scale(sc, sc)
    ang = -math.pi / 2 + spin
    for i, (nm, desc, frac, col) in enumerate(PH_ARCS):
        a0 = ang + .03; a1 = ang + frac * 2 * math.pi - .03; mid = (a0 + a1) / 2
        on = hl if nm == 'S' else 0.
        cc = col if nm != 'S' else mix((0.36, 0.46, 0.62), GOLD, on)
        wdt = 68 + 16 * on
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*tint(cc, .45), a); c.set_line_width(wdt + 8); c.arc(0, 0, r, a0, a1); c.stroke()
        c.set_source_rgba(*cc, a); c.set_line_width(wdt); c.arc(0, 0, r, a0, a1); c.stroke()
        c.set_source_rgba(1, 1, 1, .18 * a); c.set_line_width(8); c.arc(0, 0, r + wdt * .25, a0 + .05, a1 - .05); c.stroke()
        text(c, nm, r * math.cos(mid), r * math.sin(mid) + 16, 44, INK if (nm == 'S' and on > .5) or nm == 'M' else CREAM, a, 'black')
        rx, ry = (r + 128) * math.cos(mid), (r + 92) * math.sin(mid)
        rx = max(-372, min(372, rx))
        text(c, desc, rx, ry + 12, 36 + 8 * on, GOLD if on > .5 else SOFT, a, 'xbold')
        ang += frac * 2 * math.pi
    # arrow showing the direction of the cycle
    c.set_source_rgba(*SOFT, .5 * a); c.set_line_width(5); c.arc(0, 0, r - 62, -math.pi / 2 + .25 + spin, -math.pi / 2 + 1.0 + spin); c.stroke()
    c.restore()

def sc_big(c, u, D, b, T):
    tc, tr = wt(b, 'copies'), wt(b, 'replication')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    text(c, 'THE CELL CYCLE', W / 2, 410, 60, SOFT, seg(u, .1, .5), 'black', spacing=3)
    kh = seg(u, tc - .3, tc + .2)
    cycle_ring(c, T, clamp(k * 1.5), kh, .25 * (1 - eout(k)), sc=.86 + .14 * eout(k))
    # center: one cell whose DNA becomes two copies
    cellshape(c, 540, CY_R, 120, clamp(k * 1.5), T)
    kd = seg(u, tc, tc + .7)
    mini(c, 470, 610, CY_R - 24 - 34 * eout(kd), OLD, OLD if kd < .5 else NEW, clamp(k * 1.5), gap=40, n=5, wd=9)
    if kd > 0: mini(c, 470, 610, CY_R - 24 + 34 * eout(kd), NEW, OLD, kd, gap=40, n=5, wd=9)
    kt = seg(u, tr - .3, tr + .2)
    if kt > 0:
        c.save(); c.set_dash([14, 10]); rrect(c, 140, 1110, 800, 82, 41); c.set_source_rgba(*GOLD, .9 * kt); c.set_line_width(4); c.stroke(); c.restore()
        text(c, 'TODAY: S phase · DNA replication', 540, 1164, fit(c, 'TODAY: S phase · DNA replication', 40, 760, 'xbold'), CREAM, kt, 'xbold')

def sc_answer(c, u, D, b, T):
    tz, tt, to, tn = wt(b, 'unzips'), wt(b, 'template'), wt(b, 'old', 1), wt(b, 'new')
    text(c, 'THE SHORT ANSWER', W / 2, 300, 44, SOFT, seg(u, 0, .3), 'xbold', spacing=3)
    sep = ease(seg(u, tz - .4, tz + .6))
    grow = eout(seg(u, tt + .1, to - .1))
    ladder(c, 890, T, sep, grow, 1, wob=0, free=1)
    k1 = seg(u, tz - .3, tz + .1)
    label(c, 'UNZIP', 540, 420, CREAM, k1 * (1 - seg(u, tt - .3, tt)), 52)
    if k1 > 0 and sep < 1:
        for i in range(6): spark(c, lerp(150, 930, i / 5), 890, 4, light(TEAL, .4), .6 * k1 * (1 - sep))
    kt = seg(u, tt - .3, tt + .1)
    label(c, 'TEMPLATE', 540, 420, OLD, kt * (1 - seg(u, to - .4, to - .1)), 52)
    if kt > 0:
        for yy in (720, 1060):
            c.save(); rrect(c, 90, yy - 30, 900, 60, 30); c.set_source_rgba(*OLD, .35 * kt * (1 - grow)); c.set_line_width(5); c.stroke(); c.restore()
    ko, kn = seg(u, to - .3, to + .1), seg(u, tn - .3, tn + .1)
    label(c, 'EACH COPY: 1 OLD + 1 NEW', 540, 420, CREAM, ko, 44)
    label(c, 'OLD', 190, 650, OLD, ko, 34); label(c, 'NEW', 190, 865, NEW, kn, 34)
    label(c, 'NEW', 890, 915, NEW, kn, 34); label(c, 'OLD', 890, 1130, OLD, ko, 34)

def sc_hook2(c, u, D, b, T):
    tt, tp = wt(b, 'exam'), wt(b, 'partner')
    half(c, 760, +1, SEQ, OLD, 1, T)
    # candidate bases float under the strand, unsure where they go
    for i, l in enumerate('ATGC'):
        x = 230 + i * 205; y = 960 + 22 * math.sin(T * 2.5 + i * 1.3)
        nuc(c, x, y, l, -1, seg(u, .1 + i * .12, .5 + i * .12), sc=1.1)
        kq = seg(u, tp - .4 + i * .05, tp + i * .05)
        text(c, '?', x + 40, y - 50, 54, GOLD, kq, 'black', outline=8, sc=.6 + .4 * back(kq))
    km = seg(u, .1, .7)
    magnifier(c, lerp(1020, 600, eout(km)), lerp(560, 860, eout(km)), .62 + .04 * math.sin(T * 2), km * .85)
    pill(c, 'ON THE AP BIO EXAM', W / 2, 330, 46, GOLD, INK, seg(u, tt - .5, tt - .1), .6 + .4 * back(seg(u, tt - .5, tt)))
    kw = seg(u, tp - .5, tp)
    text(c, 'WHICH PARTNER?', W / 2, 520, fit(c, 'WHICH PARTNER?', 104, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))

def pair_row(c, y, l1, l2, k, a=1., bad=False, T=0.):
    """two bases sliding together; good pairs lock with hydrogen-bond dashes, a bad pair bounces off"""
    if a <= .01: return
    w = 200; gap = 26 if not bad else 26 + 80 * math.sin(math.pi * clamp(k * 1.3)) + 50 * clamp(k * 1.3 - 1)
    off = (1 - eout(k)) * 260 if not bad else (1 - eout(clamp(k * 2))) * 260
    xl = 540 - gap / 2 - w - off; xr = 540 + gap / 2 + off
    for x0, l in ((xl, l1), (xr, l2)):
        col = BASE_COL[l]
        c.save(); c.push_group(); soft_shadow(c, x0, y - 55, w, 110, 30, a=.4, spread=12, dy=8)
        rrect(c, x0, y - 55, w, 110, 30); g = cairo.LinearGradient(0, y - 55, 0, y + 55); g.add_color_stop_rgb(0, *light(col, .2)); g.add_color_stop_rgb(1, *tint(col, .7))
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(col, .5)); c.set_line_width(4); c.stroke()
        rrect(c, x0 + 10, y - 47, w - 20, 22, 11); c.set_source_rgba(1, 1, 1, .2); c.fill()
        text(c, l, x0 + w / 2, y + 26, 76, INK, 1, 'black')
        c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    if not bad and k > .9:
        n = 2 if l1 in 'AT' else 3
        for i in range(n):
            yy = y + (i - (n - 1) / 2) * 30
            c.save(); c.set_dash([6, 6]); c.set_source_rgba(*CREAM, a * seg(k, .9, 1)); c.set_line_width(4)
            c.move_to(540 - 22, yy); c.line_to(540 + 22, yy); c.stroke(); c.restore()

def sc_pairs(c, u, D, b, T):
    to, ta, tg = wt(b, 'only'), wt(b, 'a'), wt(b, 'g')
    k = seg(u, 0, .4)
    text(c, 'BASE PAIRING', W / 2, 330, 72, CREAM, k, outline=12, sc=.7 + .3 * back(k))
    ka = seg(u, ta - .35, ta + .25); kg = seg(u, tg - .35, tg + .25)
    pair_row(c, 520, 'A', 'T', ka, clamp(ka * 3), T=T)
    pair_row(c, 720, 'G', 'C', kg, clamp(kg * 3), T=T)
    kb = seg(u, to - .2, to + .9)
    yb = 930 + 6 * math.sin(u * 60) * (1 - seg(u, to + .4, to + .8)) * (kb > .3)
    pair_row(c, yb, 'A', 'C', kb, clamp(kb * 3) * (1 - .4 * seg(u, tg, tg + .4)), bad=True, T=T)
    if kb > .45:
        kx = seg(kb, .45, .7)
        c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, kx * (1 - .4 * seg(u, tg, tg + .4))); c.set_line_width(12)
        c.move_to(510, yb - 30); c.line_to(570, yb + 30); c.move_to(570, yb - 30); c.line_to(510, yb + 30); c.stroke(); c.restore()
        text(c, 'no match', 540, yb + 105, 36, light(RED, .2), kx * (1 - .4 * seg(u, tg, tg + .4)), 'xbold')
    if ka > .9: label(c, 'A pairs with T', 540, 430, BASE_COL['A'], seg(ka, .9, 1) * (1 - seg(u, tg - .3, tg)), 36)
    if kg > .9: label(c, 'G pairs with C', 540, 430, BASE_COL['G'], seg(kg, .9, 1), 36)

def sc_enzyme(c, u, D, b, T):
    tp, tr, ta, tm = wt(b, 'polymerase'), wt(b, 'reads'), wt(b, 'adds'), wt(b, 'matching')
    half(c, 720, +1, SEQ, OLD, 1, T)
    g = eout(seg(u, .2, D - .4))
    xf = half(c, 820, -1, CSEQ, NEW, 1, T, g)
    kp = seg(u, tp - .6, tp)
    poly(c, min((xf or XS[0] - 50) + 30, 870), 790, kp, T)
    for i, l in enumerate('CATG'):
        ph = (T * .5 + i * .25) % 1
        x = (xf or 100) + 120 + 260 * (1 - ph); y = 990 + 40 * math.sin(T * 2 + i)
        if x < W - 70: nuc(c, x, y, l, -1, .9 * math.sin(math.pi * ph) * kp, sc=.85)
    pill(c, 'DNA POLYMERASE', W / 2, 360, 56, POLY, CREAM, kp, .6 + .4 * back(kp))
    kr = seg(u, tr - .3, tr + .1)
    label(c, 'reads the old strand', 540, 600, OLD, kr, 38)
    km = seg(u, tm - .4, tm)
    label(c, 'adds matching bases', 540, 1130, NEW, km, 38)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 600); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -260, 960, 540, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'DNA REPLICATION IS', 0, -140, fit(c, 'DNA REPLICATION IS', 60, 860), SOFT, clamp(k * 2), spacing=3)
    text(c, 'SEMICONSERVATIVE', 0, 0, fit(c, 'SEMICONSERVATIVE', 110, 880), GOLD, clamp(k * 2), spacing=2)
    text(c, 'semi = half', 0, 110, 50, CREAM, seg(u, .4, .8), 'xbold')
    text(c, 'each copy keeps one old strand', 0, 185, fit(c, 'each copy keeps one old strand', 46, 860, 'xbold'), GOLD, seg(u, .7, 1.1), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 600 + math.sin(ang) * rr * .62, 5, (GOLD, SKYBLUE, GREEN_OK)[i % 3], a)
    m = seg(u, .3, .8)
    mini(c, 150, 500, 1030, OLD, NEW, m); mini(c, 580, 930, 1030, NEW, OLD, m)

def parent_to_daughters(c, y, a, k1=1., k2=1., T=0., x0=120, w=250):
    """small diagram: old helix (teal/teal) -> two copies (teal/gold and gold/teal)"""
    mini(c, x0, x0 + w, y, OLD, OLD, a)
    arrow(c, x0 + w + 30, y + 24, x0 + w + 130, y + 24, CREAM, 8, a * k1, head=24)
    mini(c, x0 + w + 160, x0 + 2 * w + 160, y - 60, OLD, NEW, a * k1)
    mini(c, x0 + w + 160, x0 + 2 * w + 160, y + 60, NEW, OLD, a * k1)
    text(c, 'old', x0 + 2 * w + 210, y - 50, 32, OLD, a * k2, 'xbold'); text(c, 'new', x0 + 2 * w + 210, y + 6, 32, NEW, a * k2, 'xbold')
    text(c, 'new', x0 + 2 * w + 210, y + 70, 32, NEW, a * k2, 'xbold'); text(c, 'old', x0 + 2 * w + 210, y + 126, 32, OLD, a * k2, 'xbold')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    th, to, tn = wt(b, 'half'), wt(b, 'old'), wt(b, 'new')
    c.save(); c.translate(W / 2, 680); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -680)
    card(c, 90, 360, 900, 720, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 360, 38, GOLD, INK, clamp(k * 1.5))
    text(c, 'Replication is', W / 2, 480, 56, CREAM, clamp(k * 1.5), 'black')
    text(c, 'semiconservative', W / 2, 560, fit(c, 'semiconservative', 76, 800), GOLD, clamp(k * 1.5), 'black')
    ko = seg(u, to - .3, to + .1); kn = seg(u, tn - .3, tn + .1)
    parent_to_daughters(c, 760, clamp(k * 1.5), seg(u, th - .3, th + .2), max(ko, kn), T)
    text(c, 'half old', W / 2 - 130, 990, 54, OLD, ko, 'black', sc=.7 + .3 * back(ko))
    text(c, 'half new', W / 2 + 130, 990, 54, NEW, kn, 'black', sc=.7 + .3 * back(kn))
    c.restore()

def sc_callback(c, u, D, b, T):
    tb, ts = wt(b, 'both'), wt(b, 'same')
    k = seg(u, 0, .4)
    sp = ease(seg(u, tb - .4, tb + .5))
    kb = seg(u, tb - .3, tb + .1)
    text(c, 'BOTH NEW CELLS', W / 2, 320, fit(c, 'BOTH NEW CELLS', 64, 860), CREAM, kb, outline=10)
    ks = seg(u, ts - .3, ts + .1)
    text(c, 'GET THE SAME DNA', W / 2, 420, fit(c, 'GET THE SAME DNA', 82, 860), GOLD, ks, outline=12, sc=.6 + .4 * back(ks))
    if sp < .5:
        r = 210 * (1 - .15 * sp * 2)
        cellshape(c, 540, 790, r, k, T)
        mini(c, 450, 630, 726, OLD, NEW, k, gap=40, n=5, wd=9); mini(c, 450, 630, 806, NEW, OLD, k, gap=40, n=5, wd=9)
    else:
        q = (sp - .5) * 2
        for sgn, top, bot in ((-1, OLD, NEW), (1, NEW, OLD)):
            x = 540 + sgn * 210 * eout(q); r = 150 + 20 * q
            cellshape(c, x, 790, r, k, T)
            mini(c, x - 90, x + 90, 768, top, bot, k, gap=40, n=5, wd=9)
    if ks > 0:
        for i in range(10):
            an = i * math.pi / 5 + T; spark(c, 540 + math.cos(an) * 430, 790 + math.sin(an) * 230, 4, (GOLD, GREEN_OK)[i % 2], ks * (.5 + .5 * math.sin(T * 6 + i)))

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 530, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, 'DNA replication is semiconservative', W / 2, 390, fit(c, 'DNA replication is semiconservative', 50, 800), GOLD, a, 'black')
    text(c, 'each copy = 1 old + 1 new strand', W / 2, 462, fit(c, 'each copy = 1 old + 1 new strand', 46, 800), CREAM, a, 'black')
    parent_to_daughters(c, 610, a, 1, 1, T, x0=150, w=230)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 945, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next bio exam', W / 2, 1030, 56, light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free biology questions → link in bio'
    text(c, hub, W / 2, 1130, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'pairs': sc_pairs, 'enzyme': sc_enzyme,
          'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .05, 'big': .15, 'answer': .35, 'hook2': .05, 'pairs': .35, 'enzyme': .35, 'title': .7, 'rule': .45, 'callback': .35, 'cta': 1.9}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'answer': GOLD, 'hook2': GOLD, 'pairs': SKYBLUE, 'enzyme': POLY, 'title': GOLD,
        'rule': GOLD, 'callback': TEAL, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'answer': 0.0, 'hook2': 0.0, 'pairs': 0.0, 'enzyme': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}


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
EMPH = {'dna', 'copy', 'half', 'old', 'new', 'template', 'unzips', 'replication', 'divides', 'bases', 'polymerase', 'exam', 'partner', 'matching', 'same', 'cells', 'semiconservative', 'ap', 'brandnew', 'way', 't', 'c'}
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
