"""Episode 039 — Protein structure and denaturation: why egg white turns white in a hot pan (AP Bio Unit 3; format C, quiz; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 039 — Protein denaturation: why egg white turns white (format C, quiz). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
HEAT = (0.98, 0.52, 0.28)
YOLK, YOLK_D = (0.99, 0.72, 0.18), (0.80, 0.42, 0.05)
AA = [TEAL, GOLD, (0.93, 0.42, 0.45), SKYBLUE]                 # four amino-acid colours (the sequence)
AP_LABEL = 'AP BIO · UNIT 3'
PX, PY = 540, 760                                              # pan centre

def badge(c, a=1.):
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, a, 1, 'xbold', 22)

def head(c, s, y, size, col, k, maxw=900):
    text(c, s, W / 2, y, fit(c, s, size, maxw), col, k, outline=12, sc=.65 + .35 * back(k))

def bob(T, k=6): return math.sin(T * 1.3) * k

# ---------------------------------------------------------------- protein geometry (unit spacing; folded serpentine vs unfolded strand)
NB = 24; ROW = 6
SEQ = [(i * 7 + (i // 3)) % 4 for i in range(NB)]
def _fold():
    P = []
    for i in range(NB):
        r, k = divmod(i, ROW); col = k if r % 2 == 0 else ROW - 1 - k
        x = (col - (ROW - 1) / 2) * 1.0 + .12 * math.sin(i * 1.7); y = (r - 1.5) * 1.18 + .10 * math.cos(i * 2.3)
        P.append((x, y))
    return np.array(P)
FOLD = _fold()
UNF = np.array([((i - (NB - 1) / 2) * .92, .55 * math.sin(i * .85) + .25 * math.sin(i * 2.1 + 1)) for i in range(NB)])
def _pairs():
    out = []
    for r in range(3):
        for col in (0, 2, 3, 5):
            a = r * ROW + (col if r % 2 == 0 else ROW - 1 - col); b = (r + 1) * ROW + (col if (r + 1) % 2 == 0 else ROW - 1 - col)
            out.append((a, b))
    return out
HB = _pairs()
def _tangle(seed, n=4):
    rng = np.random.default_rng(seed); out = []
    for j in range(n):
        p = rng.uniform(-1.5, 1.5, 2); an = rng.uniform(0, 2 * math.pi); pts = []
        for i in range(NB):
            an += rng.normal(0, .75); p = p + .92 * np.array([math.cos(an), math.sin(an)])
            if np.linalg.norm(p) > 3.2: an += math.pi * .8; p = p * .9
            pts.append(p.copy())
        out.append(np.array(pts))
    return out
TANGLE = _tangle(4)

def chain_pts(k, T=0., stagger=.5, wob=1.):
    """k: 0 folded -> 1 unfolded, bead-by-bead stagger"""
    P = []
    for i in range(NB):
        kk = ease(clamp((k * (1 + stagger)) - stagger * i / (NB - 1)))
        x, y = lerp(FOLD[i][0], UNF[i][0], kk), lerp(FOLD[i][1], UNF[i][1], kk)
        y += wob * .06 * math.sin(T * 2.2 + i * .9) * (1 + 2 * kk)
        P.append((x, y))
    return P

def draw_chain(c, P, cx, cy, s, a=1., r=None, bonds=0., brk=0., grow=1.):
    """backbone + amino-acid beads; bonds = hydrogen-bond dashes alpha; brk = bonds turning red and snapping"""
    if a <= .01: return
    r = r or s * .36
    n = max(1, int(round(NB * clamp(grow))))
    pts = [(cx + x * s, cy + y * s) for x, y in P[:n]]
    c.save(); c.push_group()
    if bonds > .01:
        for (i, j) in HB:
            if i >= n or j >= n: continue
            (x0, y0), (x1, y1) = pts[i], pts[j]
            gap = .5 * brk
            mx0, my0 = lerp(x0, x1, .5 - gap * .4), lerp(y0, y1, .5 - gap * .4); mx1, my1 = lerp(x0, x1, .5 + gap * .4), lerp(y0, y1, .5 + gap * .4)
            col = mix(GOLD, RED, clamp(brk * 2))
            ba = bonds * (1 - clamp((brk - .5) * 2))
            dashed(c, x0, y0, mx0, my0, col, ba, wd=max(3, s * .09), dash=(s * .14, s * .12))
            dashed(c, mx1, my1, x1, y1, col, ba, wd=max(3, s * .09), dash=(s * .14, s * .12))
    c.new_path()
    for i, (x, y) in enumerate(pts):
        if i == 0: c.move_to(x, y)
        else:
            px, py = pts[i - 1]; c.curve_to(lerp(px, x, .5), py, lerp(px, x, .5), y, x, y)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgba(0.02, 0.03, 0.06, .5); c.set_line_width(s * .34); c.stroke_preserve()
    c.set_source_rgba(*light(SOFT, .1), .9); c.set_line_width(s * .16); c.stroke()
    for i, (x, y) in enumerate(pts):
        col = AA[SEQ[i]]; sphere(c, x, y, r, col, tint(col, .5))
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def protein(c, cx, cy, s, k=0., T=0., a=1., bonds=0., brk=0., grow=1., r=None):
    draw_chain(c, chain_pts(k, T), cx, cy, s, a, r, bonds * (1 - clamp(k * 3)) if brk < .01 else bonds, brk, grow)

def tangle(c, cx, cy, s, T, a=1., n=4):
    if a <= .01: return
    for j, P in enumerate(TANGLE[:n]):
        Q = [(x + .05 * math.sin(T * 1.5 + i + j), y + .05 * math.cos(T * 1.3 + i * .7 + j)) for i, (x, y) in enumerate(P)]
        draw_chain(c, Q, cx, cy, s, a, s * .3)

# ---------------------------------------------------------------- the everyday scene: egg frying in a hot pan
def _blob():
    return [1 + .07 * math.sin(k * 2 * math.pi / 48 * 3 + 1) + .04 * math.sin(k * 2 * math.pi / 48 * 5 + 2) for k in range(48)]
BLOB = _blob()
def blob_path(c, x, y, rx, ry):
    c.new_path()
    for i in range(49):
        an = i / 48 * 2 * math.pi; f = BLOB[i % 48]
        c.line_to(x + math.cos(an) * rx * f, y + math.sin(an) * ry * f)
    c.close_path()

def egg(c, x, y, rx, ry, cook, a=1., T=0.):
    """fried egg seen from above at an angle; cook 0 = raw (clear white), 1 = cooked (opaque white)"""
    if a <= .01: return
    c.save(); c.push_group()
    blob_path(c, x, y, rx, ry)
    g = cairo.RadialGradient(x, y, 10, x, y, rx * 1.05)
    g.add_color_stop_rgba(0, *mix((0.80, 0.86, 0.80), (1, 1, .98), cook), lerp(.16, .98, cook))
    g.add_color_stop_rgba(.8, *mix((0.75, 0.82, 0.78), (.97, .96, .93), cook), lerp(.13, .97, cook))
    g.add_color_stop_rgba(1, *mix((0.70, 0.78, 0.74), (0.86, 0.66, 0.40), cook), lerp(.18, .95, cook))
    c.set_source(g); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, lerp(.45, .25, cook)); c.set_line_width(4); c.stroke()
    # glassy highlight on the raw white, bubbles while cooking
    c.save(); c.translate(x - rx * .45, y - ry * .35); c.rotate(-.4); c.scale(1, .35); c.arc(0, 0, rx * .22, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .35 * (1 - cook) + .1); c.fill()
    for i in range(9):
        an = i * 2.4 + 1; rr = .55 + .3 * ((i * 37) % 10) / 10
        bx, by = x + math.cos(an) * rx * rr, y + math.sin(an) * ry * rr
        ph = (T * .9 + i * .37) % 1
        bk = math.sin(math.pi * clamp(cook * 1.4)) * math.sin(math.pi * ph)
        if bk > .02:
            c.set_source_rgba(1, 1, 1, .5 * bk); c.set_line_width(3); c.arc(bx, by, 5 + 7 * ph, 0, 2 * math.pi); c.stroke()
    # yolk
    yx, yy = x + rx * .12, y - ry * .08
    contact(c, yx, yy + 48, 150, .35)
    c.save(); c.translate(yx, yy); c.scale(1, .82)
    rg = cairo.RadialGradient(-20, -26, 6, 0, 0, 78); rg.add_color_stop_rgb(0, *light(YOLK, .45)); rg.add_color_stop_rgb(.6, *YOLK); rg.add_color_stop_rgb(1, *YOLK_D)
    c.arc(0, 0, 72, 0, 2 * math.pi); c.set_source(rg); c.fill_preserve(); c.set_source_rgba(*tint(YOLK_D, .8), 1); c.set_line_width(4); c.stroke()
    c.save(); c.translate(-26, -30); c.rotate(-.5); c.scale(1, .55); c.arc(0, 0, 17, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 1, 1, .7); c.fill()
    c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def pan(c, T, cook, a=1., heat=1., x=PX, y=PY, sc=1.):
    if a <= .01: return
    c.save(); c.push_group(); c.translate(x, y); c.scale(sc, sc); c.translate(-PX, -PY)
    # burner glow under the pan
    gl = cairo.RadialGradient(PX, PY + 250, 40, PX, PY + 250, 520); gl.add_color_stop_rgba(0, *HEAT, .30 * heat); gl.add_color_stop_rgba(1, *HEAT, 0)
    c.set_source(gl); c.paint()
    contact(c, PX, PY + 250, 860, .6)
    # handle (lower left)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgb(0.05, 0.05, 0.07); c.set_line_width(64); c.move_to(PX - 330, PY + 150); c.line_to(PX - 520, PY + 330); c.stroke()
    c.set_source_rgba(1, 1, 1, .08); c.set_line_width(12); c.move_to(PX - 340, PY + 130); c.line_to(PX - 520, PY + 305); c.stroke(); c.restore()
    # pan body: rim + cooking surface
    c.save(); c.translate(PX, PY); c.scale(1, .68)
    rg = cairo.LinearGradient(0, -420, 0, 420); rg.add_color_stop_rgb(0, 0.36, 0.38, 0.44); rg.add_color_stop_rgb(1, 0.12, 0.13, 0.16)
    c.arc(0, 0, 420, 0, 2 * math.pi); c.set_source(rg); c.fill()
    g = cairo.RadialGradient(-60, -80, 20, 0, 0, 380); g.add_color_stop_rgb(0, 0.22, 0.23, 0.27); g.add_color_stop_rgb(1, 0.07, 0.07, 0.09)
    c.arc(0, 0, 372, 0, 2 * math.pi); c.set_source(g); c.fill()
    hg = cairo.RadialGradient(0, 0, 50, 0, 0, 372); hg.add_color_stop_rgba(0, *HEAT, 0); hg.add_color_stop_rgba(.85, *HEAT, .0); hg.add_color_stop_rgba(1, *HEAT, .22 * heat)
    c.arc(0, 0, 372, 0, 2 * math.pi); c.set_source(hg); c.fill()
    c.arc(0, 0, 372, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .10); c.set_line_width(5); c.stroke()
    c.restore()
    egg(c, PX - 10, PY + 5, 250, 165, cook, 1, T)
    # steam wisps once it's cooking
    for i in range(5):
        ph = (T * .35 + i * .21) % 1; sx = PX - 200 + i * 100 + math.sin(T + i) * 16
        sa = .22 * heat * clamp(cook * 2) * math.sin(math.pi * ph)
        if sa > .01:
            c.new_path(); c.move_to(sx, PY - 60 - ph * 260)
            c.curve_to(sx + 30, PY - 110 - ph * 260, sx - 30, PY - 160 - ph * 260, sx, PY - 210 - ph * 260)
            c.set_source_rgba(1, 1, 1, sa); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def lens(c, x, y, R, k, fn):
    """magnifier inset: a circle that opens to show the molecules inside"""
    if k <= .01: return
    Rk = R * back(k, 1.4)
    c.save(); soft_shadow(c, x - Rk, y - Rk, 2 * Rk, 2 * Rk, Rk, a=.6)
    c.arc(x, y, Rk, 0, 2 * math.pi); c.clip()
    g = cairo.RadialGradient(x, y - 40, 10, x, y, Rk); g.add_color_stop_rgb(0, 0.14, 0.19, 0.29); g.add_color_stop_rgb(1, 0.06, 0.08, 0.13)
    c.set_source(g); c.paint()
    fn(); c.reset_clip()
    c.arc(x, y, Rk, 0, 2 * math.pi); c.set_source_rgba(*light(SOFT, .2), 1); c.set_line_width(9); c.stroke()
    c.arc(x, y, Rk + 9, 0, 2 * math.pi); c.set_source_rgba(0, 0, 0, .35); c.set_line_width(6); c.stroke()
    c.restore()

def thermo(c, x, y, lvl, k, col=HEAT, hgt=300):
    if k <= .01: return
    c.save(); c.push_group()
    soft_shadow(c, x - 34, y, 68, hgt + 40, 34, a=.4)
    rrect(c, x - 28, y, 56, hgt, 28); c.set_source_rgb(*light(CARD, .12)); c.fill_preserve(); c.set_source_rgba(*SOFT, .6); c.set_line_width(4); c.stroke()
    top = lerp(y + hgt - 40, y + 30, lvl)
    rrect(c, x - 13, top, 26, y + hgt - top, 13); c.set_source_rgb(*col); c.fill()
    sphere(c, x, y + hgt + 10, 46, col, tint(col, .5))
    c.pop_group_to_source(); c.paint_with_alpha(k); c.restore()

# ---------------------------------------------------------------- scenes
def sc_moment(c, u, D, b, T):
    badge(c)
    head(c, 'A HOT PAN', 400, 112, CREAM, max(.001, back(seg(u, -.4, .25))) if u < .25 else 1)
    cook = ease(seg(u, .2, 2.6))
    pan(c, T, cook)
    tw_ = wt(b, 'white')
    k1 = seg(u, .3, .7); k2 = seg(u, tw_ - .3, tw_ + .1)
    pill(c, 'CLEAR', 330, 540, 40, light(SOFT, .3), INK, k1 * (1 - k2), .6 + .4 * back(k1))
    pill(c, 'TURNS WHITE', 770, 540, 40, CREAM, INK, k2, .6 + .4 * back(k2))
    if k1 > .01 and k2 > .01: arrow(c, 430, 540, 620, 540, GOLD, 8, k2)
    kb = seg(u, .6, 1.0)
    pill(c, 'PROTEIN DENATURATION', W / 2, 1190, 34, SOFT, INK, kb, .7 + .3 * back(kb), 'black', 24)

def sc_why(c, u, D, b, T):
    th, tu = wt(b, 'heres'), wt(b, 'unfolds')
    badge(c)
    head(c, "HERE'S WHY", 400, 84, GOLD, seg(u, th - .45, th))
    pan(c, T, 1)
    kl = seg(u, tu - .7, tu - .2)
    ku = seg(u, tu - .1, tu + 1.4)
    lens(c, PX, PY - 10, 230, kl, lambda: protein(c, PX, PY - 10, 34, ku, T, 1, bonds=1))
    k = seg(u, tu - .2, tu + .3)
    pill(c, 'HEAT UNFOLDS PROTEINS', W / 2, 1030, 36, HEAT, INK, k, .7 + .3 * back(k), 'black', 24)
    pill(c, 'PROTEIN DENATURATION', W / 2, 1190, 34, SOFT, INK, 1, 1, 'black', 24)

def sc_bridge(c, u, D, b, T):
    tp = wt(b, 'protein')
    badge(c)
    c.save(); c.translate(540, 900); s = 1 - .25 * ease(seg(u, 0, .6)); c.scale(s, s); c.translate(-540, -900)
    c.push_group(); pan(c, T, 1); c.pop_group_to_source(); c.paint_with_alpha(1 - .65 * ease(seg(u, 0, .6)))
    c.restore()
    head(c, 'WHAT IS', 430, 70, SOFT, seg(u, tp - .7, tp - .3))
    head(c, 'PROTEIN', 560, 124, GOLD, seg(u, tp - .3, tp + .1))
    head(c, 'DENATURATION?', 690, 112, GOLD, seg(u, tp, tp + .4))

def sc_big(c, u, D, b, T):
    ts, tj = wt(b, 'shape'), wt(b, 'job')
    k = seg(u, 0, .35)
    pill(c, 'THE BIG PICTURE', W / 2, 340, 40, CREAM, INK, k, .7 + .3 * back(k))
    head(c, 'SHAPE = JOB', 470, 104, CREAM, seg(u, ts - .3, ts + .2))
    kc = back(seg(u, 0, .4)) if u < .4 else 1
    card(c, 80, 560, 430, 500, kc, (0.09, 0.16, 0.20), tint(GREEN_OK, .6), r=30)
    card(c, 570, 560, 430, 500, kc, (0.20, 0.11, 0.12), tint(RED, .6), r=30)
    protein(c, 295, 800, 46, 0, T, kc, bonds=1)
    ku = seg(u, tj - .3, tj + .8)
    protein(c, 785, 800, 46 * lerp(1, .32, ease(ku)), ku, T, kc, bonds=1)
    text(c, 'FOLDED', 295, 630, 40, GREEN_OK, kc, 'black')
    text(c, 'UNFOLDED', 785, 630, 40, RED, kc, 'black')
    kj = seg(u, tj - .2, tj + .2)
    pill(c, 'WORKS', 295, 1010, 36, GREEN_OK, INK, kj, .6 + .4 * back(kj), 'black', 24)
    pill(c, 'STOPS WORKING', 785, 1010, 36, light(RED, .2), INK, kj, .6 + .4 * back(kj), 'black', 24)
    check(c, 460, 600, 1.0, GREEN_OK, kj); xmark(c, 950, 600, .9, kj)

QL, QR, QY = 300, 780, 760
def mini_egg(c, x, y, cook, T, a=1.):
    c.save(); c.translate(x, y); c.scale(.55, .55); c.translate(-x, -y)
    egg(c, x, y, 250, 165, cook, a, T); c.restore()

def two_scenes(c, T, k=1., ghost=0., show=0.):
    card(c, QL - 200, QY - 220, 400, 440, k, (0.25, 0.14, 0.10), tint(HEAT, .7), r=30)
    card(c, QR - 200, QY - 220, 400, 440, k, (0.08, 0.13, 0.25), tint(SKYBLUE, .7), r=30)
    text(c, 'HOT PAN', QL, QY - 160, 40, HEAT, k, 'black')
    text(c, 'COOLED', QR, QY - 160, 40, SKYBLUE, k, 'black')
    mini_egg(c, QL, QY + 20, 1, T, k)
    if ghost > .01 and show < .01:
        c.save(); c.set_dash([14, 10]); c.set_source_rgba(*SOFT, .7 * ghost); c.set_line_width(5)
        blob_path(c, QR - 5, QY + 22, 137, 90); c.stroke(); c.restore()
        text(c, '?', QR, QY + 60, 120, GOLD, ghost, 'black', outline=10)
    if show > .01:
        mini_egg(c, QR, QY + 20, 1, T, show)
    arrow(c, QL + 150, QY + 250, QR - 150, QY + 250, GOLD, 10, k)

def sc_quiz(c, u, D, b, T):
    k = seg(u, 0, .35)
    pill(c, 'PAUSE & PREDICT', W / 2, 300, 36, GOLD, INK, k, .7 + .3 * back(k))
    s1 = 'Cool the egg down.'
    text(c, s1, W / 2, 400, fit(c, s1, 66, 880), CREAM, seg(u, .05, .35), outline=12)
    text(c, 'Clear again?', W / 2, 480, 66, GOLD, seg(u, wt(b, 'clear') - .3, wt(b, 'clear')), outline=12)
    two_scenes(c, T, seg(u, .1, .45), ghost=seg(u, .5, .9))
    ka, kb = seg(u, 1.0, 1.3), seg(u, 1.2, 1.5)
    option(c, 'A  clear again', 300, 1150, SKYBLUE, ka, .6 + .4 * back(ka))
    option(c, 'B  stays white', 780, 1150, light(GREEN_OK, .2), kb, .6 + .4 * back(kb))
    t0 = b['lead'] + b['dur'] + .05; t1 = D - .05
    p = seg(u, t0, t1); n = max(1, 3 - int(p * 3))
    ring(c, W / 2, QY - 20, 56, 1 - p, n, seg(u, t0 - .2, t0) * (1 - seg(u, t1 - .05, t1)))

def sc_answer(c, u, D, b, T):
    tn, tt = wt(b, 'no'), wt(b, 'tangled')
    km = seg(u, tn - .15, tn + .2)
    text(c, 'IT STAYS WHITE', W / 2, 400, fit(c, 'IT STAYS WHITE', 110, 900), GREEN_OK, km, outline=14, sc=.5 + .5 * back(km))
    kt = seg(u, tt - .4, tt)
    text(c, 'tangled for good', W / 2, 490, fit(c, 'tangled for good', 60, 860, 'xbold'), CREAM, kt, 'xbold', outline=10)
    two_scenes(c, T, 1, show=km)
    check(c, QR + 205, QY - 245, 1.3, GREEN_OK, km)
    xmark(c, 300, 1150, .0, 0)
    option(c, 'A  clear again', 300, 1150, SKYBLUE, 1 - .6 * km, 1)
    strike(c, 150, 450, 1150, seg(u, tn, tn + .4))
    option(c, 'B  stays white', 780, 1150, light(GREEN_OK, .2), 1, 1 + .06 * math.sin(math.pi * km))
    kl = seg(u, tt - .6, tt - .1)
    lens(c, QR, QY + 20, 150, kl, lambda: tangle(c, QR, QY + 20, 30, T, 1, 4))
    for j in range(10):
        if 0 < km < 1:
            an = j * 2 * math.pi / 10 + T; rr = 60 + 160 * eout(km)
            spark(c, QR + math.cos(an) * rr, QY + math.sin(an) * rr, 6, GREEN_OK, 1 - km)

def sc_hook2(c, u, D, b, T):
    th = wt(b, 'holds')
    pill(c, 'ON THE AP BIO EXAM', W / 2, 340, 44, GOLD, INK, seg(u, 0, .3), .6 + .4 * back(seg(u, 0, .4)))
    kr = seg(u, th - .5, th)
    head(c, 'WHAT HOLDS THE SHAPE?', 470, 76, CREAM, kr)
    kq = back(seg(u, 0, .45)) if u < .45 else 1
    c.save(); c.translate(W / 2, 800); c.rotate(.04 * math.sin(T * 1.2)); c.translate(-W / 2, -800)
    protein(c, W / 2, 800, 80 * kq, 0, T, clamp(kq), bonds=0)
    c.restore()
    text(c, '?', 860, 680, 150, GOLD, seg(u, th, th + .3), 'black', outline=12)
    text(c, '?', 220, 960, 110, GOLD, seg(u, th + .2, th + .5), 'black', outline=10)

def sc_chain(c, u, D, b, T):
    tc, tf, ta = wt(b, 'folded'), wt(b, 'chain'), wt(b, 'amino')
    head(c, 'A FOLDED CHAIN', 380, 92, GOLD, seg(u, tf - .4, tf))
    grow = ease(seg(u, 0, tf))
    kf = seg(u, tf, tf + 1.3)
    protein(c, W / 2, 780, 64, 1 - kf, T, 1, grow=grow)
    ka = seg(u, ta - .2, ta + .25)
    pill(c, 'AMINO ACIDS', W / 2, 1110, 40, TEAL, INK, ka, .6 + .4 * back(ka))
    for i, x in enumerate((300, 460, 620, 780)):
        sphere(c, x, 1010, 20 * ka, AA[i], tint(AA[i], .5), ka)

def sc_bonds(c, u, D, b, T):
    tw_, th = wt(b, 'weak'), wt(b, 'hydrogen')
    head(c, 'WEAK BONDS HOLD THE FOLDS', 380, 70, CREAM, seg(u, tw_ - .3, tw_ + .2))
    kb = seg(u, tw_ - .1, th + .3)
    pulse = .75 + .25 * math.sin(T * 6)
    protein(c, W / 2, 770, 72, 0, T, 1, bonds=kb * pulse)
    kh = seg(u, th - .2, th + .25)
    pill(c, 'HYDROGEN BONDS', W / 2, 1100, 44, GOLD, INK, kh, .6 + .4 * back(kh))
    arrow(c, 540, 1055, 580, 900, GOLD, 7, kh)

def sc_heat(c, u, D, b, T):
    th, tp, tb = wt(b, 'heat'), wt(b, 'ph'), wt(b, 'breaks')
    head(c, 'HEAT OR pH', 380, 96, HEAT, seg(u, th - .3, th + .2))
    kt = seg(u, th - .2, th + .3)
    thermo(c, 150, 520, .3 + .6 * ease(seg(u, th, tb + .4)), kt)
    kp = seg(u, tp - .2, tp + .2)
    pill(c, 'pH', 930, 640, 56, (0.78, 0.55, 0.95), INK, kp, .6 + .4 * back(kp))
    brk = seg(u, tb - .3, tb + .5); ku = seg(u, tb + .2, tb + 1.6)
    sh = shake(u, tb - .1, .5, 8)
    protein(c, W / 2 + sh, 780, 64 * lerp(1, .62, ease(ku)), ku, T, 1, bonds=1, brk=brk)
    kk = seg(u, tb - .1, tb + .3)
    pill(c, 'BONDS BREAK → IT UNFOLDS', W / 2, 1110, 36, light(RED, .25), INK, kk, .6 + .4 * back(kk), 'black', 24)
    for i in range(8):
        if 0 < brk < 1:
            an = i * math.pi / 4 + .3; rr = 80 + 220 * eout(brk)
            spark(c, W / 2 + math.cos(an) * rr, 780 + math.sin(an) * rr * .6, 6, HEAT, 1 - brk)

def sc_title(c, u, D, b, T):
    """title card (no captions)"""
    td = wt(b, 'denaturation')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 760); c.scale(.8 + .16 * k, .8 + .16 * k); c.translate(-W / 2, -760)
    card(c, 60, 300, 960, 900, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'PROTEINS · AP BIO UNIT 3', W / 2, 395, 44, SOFT, clamp(k * 2), spacing=3)
    kf = seg(u, td - .3, td + .2)
    text(c, 'DENATURATION', W / 2, 545, fit(c, 'DENATURATION', 132, 880), GOLD, max(.35 * clamp(k), kf), 'black', sc=.85 + .15 * back(kf), spacing=2)
    s2 = 'shape lost = job lost'
    text(c, s2, W / 2, 635, fit(c, s2, 48, 820, 'semi'), SOFT, kf, 'semi')
    ph = (T * .33) % 2; kk = ease(seg(ph, .2, .9)) * (1 - ease(seg(ph, 1.2, 1.9)))
    protein(c, W / 2, 900, 46 * lerp(1, .8, kk), kk, T, clamp(k * 1.5), bonds=1)
    c.restore()
    for i in range(16):
        an = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        spark(c, W / 2 + math.cos(an) * rr * .92, 760 + math.sin(an) * rr, 5, (GOLD, HEAT, TEAL)[i % 3], .6 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i)))

def sc_rule(c, u, D, b, T):
    ts, tl, to_ = wt(b, 'shape'), wt(b, 'lost'), wt(b, 'order')
    pill(c, 'FOR YOUR EXAM', W / 2, 330, 38, GOLD, INK, seg(u, 0, .3), .7 + .3 * back(seg(u, 0, .4)))
    k = back(seg(u, .1, .5)) if u < .5 else 1
    ku = seg(u, tl - .4, tl + .9)
    protein(c, W / 2, 620, 50 * lerp(1, .74, ease(ku)), ku, T, clamp(k), bonds=1)
    kl = seg(u, tl - .2, tl + .2)
    pill(c, 'SHAPE: LOST', W / 2, 800, 44, light(RED, .25), INK, kl, .6 + .4 * back(kl))
    ko = seg(u, to_ - .3, to_ + .2)
    # the same sequence, bead for bead, laid out straight
    for i in range(NB):
        x = 110 + i * (860 / (NB - 1)); col = AA[SEQ[i]]
        kk = seg(u, to_ - .3 + i * .02, to_ + i * .02)
        if i: c.set_source_rgba(*SOFT, .6 * kk); c.set_line_width(6); c.move_to(x - 860 / (NB - 1), 950); c.line_to(x, 950); c.stroke()
        sphere(c, x, 950, 15 * kk, col, tint(col, .5), kk)
    pill(c, 'AMINO ACID ORDER: KEPT', W / 2, 1060, 40, GREEN_OK, INK, ko, .6 + .4 * back(ko))
    check(c, 920, 1060, .9, GREEN_OK, seg(u, to_ + .3, to_ + .6))

def sc_callback(c, u, D, b, T):
    tp, tc = wt(b, 'pan'), wt(b, 'clumped')
    badge(c, seg(u, 0, .3))
    head(c, 'BACK IN THE PAN', 400, 96, CREAM, seg(u, tp - .4, tp))
    cook = ease(seg(u, tp - .2, tc + .3))
    pan(c, T, cook)
    kl = seg(u, tc - .9, tc - .4)
    ku = seg(u, tc - 1.6, tc - .4)
    def inside():
        protein(c, PX, PY - 10, 30, ku, T, 1 - seg(u, tc - .4, tc), bonds=1)
        tangle(c, PX, PY - 10, 28, T, seg(u, tc - .4, tc + .1), 4)
    lens(c, PX, PY - 10, 210, kl, inside)
    kk = seg(u, tc - .2, tc + .2)
    pill(c, 'UNFOLDED → CLUMPED → WHITE', W / 2, 1060, 34, CREAM, INK, kk, .6 + .4 * back(kk), 'black', 24)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    Tf = b['t0'] + 1.3
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 110, 250, 860, 690, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, 'Denaturation:', W / 2, 365, 72, GOLD, a, 'black')
    s1 = 'shape lost, sequence kept'
    text(c, s1, W / 2, 445, fit(c, s1, 60, 780), CREAM, a, 'black')
    text(c, 'so the protein stops working', W / 2, 515, fit(c, 'so the protein stops working', 42, 760, 'semi'), SOFT, a, 'semi')
    protein(c, 300, 720, 26, 0, Tf, a, bonds=1)
    protein(c, 750, 720, 15, 1, Tf, a, bonds=0, r=9)
    text(c, 'FOLDED', 300, 880, 36, GREEN_OK, a, 'black'); text(c, 'UNFOLDED', 770, 880, 36, RED, a, 'black')
    arrow(c, 430, 720, 570, 720, HEAT, 10, a)
    text(c, 'heat / pH', 500, 680, 34, HEAT, a, 'black')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1040, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next bio exam', W / 2, 1123, fit(c, 'for your next bio exam', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free biology questions → link in bio'
    text(c, hub, W / 2, 1210, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

B_T0 = {'moment': 0.}
SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'quiz': sc_quiz, 'answer': sc_answer, 'hook2': sc_hook2,
          'chain': sc_chain, 'bonds': sc_bonds, 'heat': sc_heat, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .3, 'why': .3, 'bridge': .2, 'big': .4, 'quiz': 2.4, 'answer': .3, 'hook2': .3, 'chain': .3, 'bonds': .3, 'heat': .5, 'title': .6, 'rule': .6, 'callback': .3, 'cta': 1.4}
NOCAP = {'title', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': HEAT, 'why': HEAT, 'bridge': GOLD, 'big': TEAL, 'quiz': GOLD, 'answer': GREEN_OK, 'hook2': GOLD, 'chain': TEAL, 'bonds': GOLD, 'heat': HEAT, 'title': GOLD, 'rule': GOLD, 'callback': HEAT, 'cta': SKYBLUE}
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
EMPH = {'egg', 'hot', 'white', 'heat', 'unfolds', 'proteins', 'protein', 'denaturation', 'shape', 'job', 'clear', 'tangled', 'good', 'exam', 'holds', 'folded', 'chain', 'amino', 'weak', 'hydrogen', 'ph', 'breaks', 'lost', 'order', 'stays', 'unfolded', 'clumped'}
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
