"""Episode 012 — Le Chatelier's principle (AP Chem Unit 7; format A, explainer; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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


# ================================================================ EPISODE 012 — Le Chatelier's principle (format A, explainer). No faces, no names.
N_C, N_D = (0.38, 0.58, 0.99), (0.14, 0.27, 0.62)          # nitrogen: blue
H_C, H_D = (0.96, 0.97, 1.0), (0.55, 0.60, 0.72)           # hydrogen: white
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
VIOLET = (0.70, 0.55, 0.98)
AP_LABEL = 'AP CHEM · UNIT 7'

def tri(x):
    x = x % 2.; return x if x < 1 else 2 - x

def fit(c, s, size, maxw, w='black'):
    ww = tw(c, s, size, w); return size if ww <= maxw else size * maxw / ww

# ---- molecules (plain atoms, shaded, no faces)
def n2(c, x, y, s, ang, a=1., glow=0.):
    if a <= .01 or s <= .01: return
    if glow > .01:
        rg = cairo.RadialGradient(x, y, 0, x, y, 70 * s); rg.add_color_stop_rgba(0, *GOLD, .45 * glow * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, y, 70 * s, 0, 2 * math.pi); c.fill()
    dx, dy = math.cos(ang) * 17 * s, math.sin(ang) * 17 * s
    sphere(c, x - dx, y - dy, 22 * s, N_C, N_D, a); sphere(c, x + dx, y + dy, 22 * s, N_C, N_D, a)

def h2(c, x, y, s, ang, a=1.):
    if a <= .01 or s <= .01: return
    dx, dy = math.cos(ang) * 11 * s, math.sin(ang) * 11 * s
    sphere(c, x - dx, y - dy, 14 * s, H_C, H_D, a); sphere(c, x + dx, y + dy, 14 * s, H_C, H_D, a)

def nh3(c, x, y, s, ang, a=1., glow=0.):
    if a <= .01 or s <= .01: return
    if glow > .01:
        rg = cairo.RadialGradient(x, y, 0, x, y, 80 * s); rg.add_color_stop_rgba(0, *GREEN_OK, .5 * glow * a); rg.add_color_stop_rgba(1, *GREEN_OK, 0)
        c.set_source(rg); c.arc(x, y, 80 * s, 0, 2 * math.pi); c.fill()
    for k in range(3):
        an = ang + k * 2 * math.pi / 3 + .2
        hx, hy = x + math.cos(an) * 27 * s, y + math.sin(an) * 27 * s
        if hy < y: sphere(c, hx, hy, 13 * s, H_C, H_D, a)
    sphere(c, x, y, 23 * s, N_C, N_D, a)
    for k in range(3):
        an = ang + k * 2 * math.pi / 3 + .2
        hx, hy = x + math.cos(an) * 27 * s, y + math.sin(an) * 27 * s
        if hy >= y: sphere(c, hx, hy, 13 * s, H_C, H_D, a)

def mol(c, kind, x, y, s, ang, a=1., glow=0.):
    if kind == 0: n2(c, x, y, s, ang, a, glow)
    elif kind == 1: h2(c, x, y, s, ang, a)
    else: nh3(c, x, y, s, ang, a, glow)

# ---- the reaction vessel and its particles (deterministic bouncing)
VX0, VY0, VX1, VY1 = 150, 660, 930, 1090
RNGP = np.random.default_rng(12)
def _p(kind, tag):
    return dict(kind=kind, tag=tag, x0=RNGP.uniform(0, 1), y0=RNGP.uniform(0, 1), vx=RNGP.uniform(.05, .13) * RNGP.choice([-1, 1]),
                vy=RNGP.uniform(.05, .13) * RNGP.choice([-1, 1]), a0=RNGP.uniform(0, 6.3), w=RNGP.uniform(-1.4, 1.4))
PART = [_p(0, 'n2') for _ in range(5)] + [_p(0, 'n2x') for _ in range(5)] + [_p(1, 'h2') for _ in range(12)] + \
       [_p(2, 'nh3') for _ in range(6)] + [_p(2, 'nh3x') for _ in range(4)]
# 4 reaction events: N2 + 3H2 -> 2NH3, twice  =>  2 extra N2 and 6 H2 used, 4 NH3 formed (exact stoichiometry)
EV_N2 = {5: 0, 6: 2}                                      # extra N2 index -> event
EV_H2 = {10: 0, 11: 0, 12: 1, 13: 2, 14: 2, 15: 3}        # H2 index -> event
EV_NH3 = {28: 0, 29: 1, 30: 2, 31: 3}                     # new NH3 index -> event
def ev_t(j): return .08 + j * .2

def ppos(p, T, x0=VX0, y0=VY0, x1=VX1, y1=VY1, pad=46):
    sp = 1.0
    x = x0 + pad + (x1 - x0 - 2 * pad) * tri(p['x0'] + p['vx'] * T * sp)
    y = y0 + pad + (y1 - y0 - 2 * pad) * tri(p['y0'] + p['vy'] * T * sp)
    return x, y, p['a0'] + p['w'] * T

def counts(added, react):
    n = 5 + 5 * (added > .99); h = 12; nh = 6
    for j in range(4):
        if react >= ev_t(j) + .05:
            nh += 1; h -= sum(1 for v in EV_H2.values() if v == j); n -= sum(1 for v in EV_N2.values() if v == j)
    return n, h, nh

def vessel(c, T, added=0., react=0., collide=0., shake_=0., a=1., s=.82, glowx=0., push=0.):
    """glass reaction vessel; added = extra N2 dropped in (0..1), react = progress of the 4 reaction events (0..1)"""
    if a <= .01: return
    x0, y0, x1, y1 = VX0 + shake_, VY0, VX1 + shake_, VY1
    sq = 1 - .06 * push
    c.save(); c.translate((x0 + x1) / 2, (y0 + y1) / 2); c.scale(sq, 1 / sq ** .3); c.translate(-(x0 + x1) / 2, -(y0 + y1) / 2)
    contact(c, (x0 + x1) / 2, y1 + 10, (x1 - x0) * 1.1, .55 * a)
    c.push_group()
    rrect(c, x0, y0, x1 - x0, y1 - y0, 46)
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgba(0, 0.16, 0.24, 0.38, .70); g.add_color_stop_rgba(1, 0.06, 0.10, 0.18, .85)
    c.set_source(g); c.fill()
    rg = cairo.RadialGradient((x0 + x1) / 2, (y0 + y1) / 2, 30, (x0 + x1) / 2, (y0 + y1) / 2, 520)
    rg.add_color_stop_rgba(0, *TEAL, .14); rg.add_color_stop_rgba(1, *TEAL, 0); c.set_source(rg); rrect(c, x0, y0, x1 - x0, y1 - y0, 46); c.fill()
    c.save(); rrect(c, x0 + 6, y0 + 6, x1 - x0 - 12, y1 - y0 - 12, 40); c.clip()
    sparks_at = []
    for i, p in enumerate(PART):
        x, y, an = ppos(p, T, x0, y0, x1, y1)
        al, gl, sc = 1., 0., s
        if p['tag'] == 'n2x':
            k = seg(added, (i - 5) * .12, (i - 5) * .12 + .45)
            if k <= 0: continue
            ty = y; y = lerp(y0 - 140, ty, eout(k)); gl = glowx
            sc = s * (.6 + .4 * back(k))
        if p['tag'] == 'nh3x':
            k = seg(react, ev_t(EV_NH3[i]), ev_t(EV_NH3[i]) + .12)
            if k <= 0: continue
            sc = s * max(back(k, 2.4), .01); gl = 1 - seg(react, ev_t(EV_NH3[i]) + .12, ev_t(EV_NH3[i]) + .4)
            if k < 1: sparks_at.append((x, y, k))
        if i in EV_N2 or i in EV_H2:
            j = EV_N2.get(i, EV_H2.get(i)); k = seg(react, ev_t(j) - .04, ev_t(j) + .08)
            if k >= 1: continue
            al = 1 - k; sc = s * (1 - .5 * k)
        mol(c, p['kind'], x, y, sc, an, al, gl)
    for x, y, k in sparks_at:
        for m in range(8):
            ang = m * math.pi / 4; d = 20 + 70 * k
            spark(c, x + math.cos(ang) * d, y + math.sin(ang) * d, 5, GREEN_OK, 1 - k)
    if collide > .01:
        for m in range(5):
            ph = (T * 1.6 + m / 5) % 1; px = x0 + 120 + ((m * 173) % 560); py = y0 + 90 + ((m * 97) % 250)
            spark(c, px, py, 7, GOLD, collide * math.sin(math.pi * ph))
            for q in range(4):
                ang = q * math.pi / 2 + .6; d = 14 + 40 * ph
                spark(c, px + math.cos(ang) * d, py + math.sin(ang) * d, 3, GOLD, .7 * collide * (1 - ph))
    c.restore()
    rrect(c, x0, y0, x1 - x0, y1 - y0, 46); c.set_source_rgba(*light(SKYBLUE, .45), .6); c.set_line_width(7); c.stroke()
    rrect(c, x0 + 14, y0 + 14, x1 - x0 - 28, y1 - y0 - 28, 34); c.set_source_rgba(1, 1, 1, .07); c.set_line_width(3); c.stroke()
    c.set_source_rgba(1, 1, 1, .22); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0 + 34, y0 + 70); c.line_to(x0 + 34, y0 + 220); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def count_chips(c, added, react, a=1., y=1170):
    if a <= .01: return
    n, h, nh = counts(added, react)
    items = [('N₂', n, N_C), ('H₂', h, H_C), ('NH₃', nh, GREEN_OK)]
    for i, (s_, v, col) in enumerate(items):
        x = 250 + i * 290
        pill(c, f'{s_}  ×{v}', x, y, 38, light(col, .1) if col != H_C else (0.86, 0.89, 0.95), INK, a)

# ---- arrows
def arrow(c, x0, y0, x1, y1, col, wd, a=1., head=None, half=0):
    """smooth arrow with rounded head; half=+1/-1 draws a harpoon (one-sided head)"""
    if a <= .01 or wd <= .3: return
    head = head or wd * 2.6
    ang = math.atan2(y1 - y0, x1 - x0); ux, uy = math.cos(ang), math.sin(ang); nx, ny = -uy, ux
    bx, by = x1 - ux * head * .9, y1 - uy * head * .9
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for colr, extra in ((tint(col, .45), 6), (col, 0)):
        c.set_source_rgba(*colr, a); c.set_line_width(wd + extra)
        c.move_to(x0, y0); c.line_to(bx, by); c.stroke()
        c.new_path(); c.move_to(x1, y1)
        if half >= 0: c.line_to(bx + nx * head * .75 * (1 if half == 0 else half), by + ny * head * .75 * (1 if half == 0 else half))
        else: c.line_to(bx + nx * head * .75 * half, by + ny * head * .75 * half)
        if half == 0: c.line_to(bx - nx * head * .75, by - ny * head * .75)
        else: c.line_to(bx, by)
        c.close_path(); c.set_line_width(max(4, wd * .5) + extra); c.stroke_preserve(); c.fill()
    c.restore()

def rate_arrows(c, cx, cy, L, f=1., r=1., a=1., T=0., gf=0., gr=0., dots=True, labels=False):
    """forward (gold, top, ->) and reverse (teal, bottom, <-); thickness and dot speed follow the rate"""
    if a <= .01: return
    gap = 26
    for col, lvl, y, d, gg in ((GOLD, f, cy - gap, 1, gf), (TEAL, r, cy + gap, -1, gr)):
        wd = 9 * lvl
        if gg > .01:
            c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*light(col, .3), .35 * gg * a); c.set_line_width(wd + 26)
            c.move_to(cx - L / 2, y); c.line_to(cx + L / 2, y); c.stroke(); c.restore()
        xa, xb = (cx - L / 2, cx + L / 2) if d > 0 else (cx + L / 2, cx - L / 2)
        arrow(c, xa, y, xb, y, light(col, .1), wd, a, head=16 + 14 * lvl)
        if dots:
            for m in range(3):
                ph = (T * .55 * lvl + m / 3) % 1
                spark(c, lerp(xa, xb, ph * .85), y, 4 + 2 * lvl, light(col, .4), a * math.sin(math.pi * ph))
    if labels:
        text(c, 'forward', cx, cy - gap - 30, 32, GOLD, a, 'xbold')
        text(c, 'reverse', cx, cy + gap + 52, 32, light(TEAL, .25), a, 'xbold')

def equation(c, x, y, size=60, a=1., sc=1., hl=None, T=0.):
    """N₂ + 3H₂ ⇌ 2NH₃ with a drawn double harpoon (no font glyph needed)"""
    if a <= .01 or sc <= .01: return
    left, right = 'N₂ + 3H₂', '2NH₃'
    wl, wr = tw(c, left, size), tw(c, right, size); aw = size * 1.6; gap = size * .35
    tot = wl + wr + aw + 2 * gap
    c.save(); c.translate(x, y); c.scale(sc, sc)
    x0 = -tot / 2
    text(c, left, x0, size * .36, size, light(N_C, .35) if hl != 'left' else GOLD, a, align='left', outline=10)
    ax0 = x0 + wl + gap; ax1 = ax0 + aw
    arrow(c, ax0, -size * .12, ax1, -size * .12, CREAM, size * .09, a, head=size * .34, half=-1)
    arrow(c, ax1, size * .14, ax0, size * .14, CREAM, size * .09, a, head=size * .34, half=-1)
    text(c, right, ax1 + gap, size * .36, size, GREEN_OK if hl != 'right' else GOLD, a, align='left', outline=10)
    c.restore()

def box_side(c, x0, y0, w, h, title, kinds, T, a=1., hl=0., col=TEAL):
    if a <= .01: return
    card(c, x0, y0, w, h, a, CARD, light(col, .2) if hl < .5 else GOLD, r=36)
    if hl > .01:
        rrect(c, x0 - 8, y0 - 8, w + 16, h + 16, 42); c.set_source_rgba(*GOLD, .5 * hl * a); c.set_line_width(6); c.stroke()
    text(c, title, x0 + w / 2, y0 - 26, 38, col, a, 'xbold', spacing=2)
    for i, (kind, px, py) in enumerate(kinds):
        bob = 8 * math.sin(T * 2.2 + i * 1.3)
        mol(c, kind, x0 + px * w, y0 + py * h + bob, .95, T * .8 + i, a)

REACT_K = [(0, .30, .30), (1, .70, .28), (1, .28, .72), (0, .70, .72), (1, .50, .50)]
PROD_K = [(2, .30, .30), (2, .70, .34), (2, .32, .72), (2, .70, .72)]
def big_diagram(c, u, T, a=1., gf=0., gr=0., f=1., r=1., hlL=0., hlR=0., dy=0, sc=1.):
    if a <= .01: return
    c.save(); c.translate(540, 760 + dy); c.scale(sc, sc); c.translate(-540, -760)
    box_side(c, 90, 600, 320, 320, 'REACTANTS', REACT_K, T, a, hlL, light(N_C, .25))
    box_side(c, 670, 600, 320, 320, 'PRODUCTS', PROD_K, T, a, hlR, GREEN_OK)
    rate_arrows(c, 540, 760, 200, f, r, a, T, gf, gr, labels=True)
    c.restore()

def push_arrow(c, x, y, k, a=1., col=GOLD, d=1):
    if k <= .01 or a <= .01: return
    L = 150
    arrow(c, x - d * L, y, x, y, col, 26, a * clamp(k * 3), head=60)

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
    tp, tb = wt(b, 'push'), wt(b, 'back')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, "LE CHATELIER'S PRINCIPLE", W / 2, 372, 44, SOFT, 1, 'xbold', spacing=3, outline=8)
    text(c, 'EQUILIBRIUM', W / 2, 478, 104, GOLD, 1, outline=14, sc=sc * (1 + .012 * math.sin(T * 5)))
    kn = seg(u, tp - .25, tp + .1)
    ko = seg(u, tp - .35, tp - .1); kn = seg(u, tp - .1, tp + .2)
    text(c, "ISN'T STOPPED", W / 2, 580, 78, CREAM, 1 - ko, outline=12, sc=sc)
    text(c, 'PUSH IT, IT PUSHES BACK', W / 2, 580, fit(c, 'PUSH IT, IT PUSHES BACK', 66, 820), CREAM, kn, outline=12, sc=.7 + .3 * back(kn))
    kp = seg(u, tp - .1, tp + .25); hit = seg(u, tp + .2, tp + .5); kb = seg(u, tb - .3, tb + .2)
    pushv = math.sin(math.pi * hit) * (1 - kb)
    vessel(c, T, shake_=24 * eout(kp) * (1 - kb) - 30 * math.sin(math.pi * kb), push=pushv, collide=pushv)
    push_arrow(c, VX0 - 8 + 24 * eout(kp) * (1 - kb), 875, kp * (1 - kb), 1, GOLD, 1)
    if kb > 0:
        arrow(c, VX0 - 10, 875, VX0 - 10 - 140 * eout(kb), 875, light(TEAL, .2), 22, clamp(kb * 3) * (1 - seg(u, tb + .6, tb + 1.0)), head=54)

def sc_big(c, u, D, b, T):
    tf, tr, tsm = wt(b, 'forward'), wt(b, 'reverse'), wt(b, 'same')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    gf = math.sin(math.pi * seg(u, tf - .2, tf + .7)); gr = math.sin(math.pi * seg(u, tr - .2, tr + .7))
    big_diagram(c, u, T, clamp(k * 1.5), gf, gr, sc=.85 + .15 * eout(k))
    ks = seg(u, tsm - .2, tsm + .2)
    label(c, 'forward rate = reverse rate', 540, 1010, GOLD, ks, 40)
    kt = seg(u, tsm + .4, tsm + .8)
    if kt > 0:
        c.save(); c.set_dash([14, 10]); rrect(c, 160, 1075, 760, 82, 41); c.set_source_rgba(*GOLD, .9 * kt); c.set_line_width(4); c.stroke(); c.restore()
        text(c, 'TODAY: push it. Which way?', 540, 1129, 40, CREAM, kt, 'xbold')

def mini_box(c, x, y, T, mode, k, a=1.):
    """small vessel icon for the answer cards; mode 'add' or 'remove'"""
    rrect(c, x - 90, y - 70, 180, 140, 28); c.set_source_rgba(0.08, 0.13, 0.22, a); c.fill_preserve()
    c.set_source_rgba(*light(SKYBLUE, .4), .6 * a); c.set_line_width(4); c.stroke()
    for i, (dx, dy) in enumerate(((-45, 25), (40, 30), (0, -5), (-40, -30))):
        mol(c, 0 if i % 2 == 0 else 1, x + dx + 4 * math.sin(T * 2 + i), y + dy, .55, T + i, a)
    if mode == 'add':
        yy = lerp(y - 150, y + 5, eout(k)); n2(c, x + 45, yy, .6, .4, a, glow=1 - seg(k, .8, 1))
        text(c, '+', x - 120, y + 22, 70, GOLD, a)
    else:
        yy = lerp(y - 25, y - 170, eout(k)); n2(c, x + 45, yy, .6, .4, a * (1 - .6 * k))
        text(c, '−', x - 120, y + 22, 70, light(TEAL, .3), a)

def sc_answer(c, u, D, b, T):
    ta, tu, tr, tm = wt(b, 'add'), wt(b, 'up'), wt(b, 'remove'), wt(b, 'more', 1)
    k1 = seg(u, ta - .3, ta + .1); k2 = seg(u, tr - .3, tr + .1)
    text(c, 'THE SHORT ANSWER', W / 2, 300, 44, SOFT, seg(u, 0, .3), 'xbold', spacing=3)
    for kk, y, mode, h1, h2_, tt in ((k1, 470, 'add', 'ADD MORE', 'it uses some up', tu), (k2, 800, 'remove', 'REMOVE SOME', 'it makes more', tm)):
        if kk <= 0: continue
        x0 = 60 * (1 - eout(kk))
        c.save(); c.translate(x0, 0)
        card(c, 90, y - 130, 900, 260, clamp(kk * 2), CARD, GOLD if mode == 'add' else light(TEAL, .2))
        mini_box(c, 290, y, T, mode, seg(u, (ta if mode == 'add' else tr), (ta if mode == 'add' else tr) + .7), clamp(kk * 2))
        text(c, h1, 650, y - 18, 64, GOLD if mode == 'add' else light(TEAL, .35), clamp(kk * 2))
        k3 = seg(u, tt - .4, tt + .1)
        text(c, h2_, 650, y + 58, 46, CREAM, k3, 'xbold', sc=.8 + .2 * back(k3))
        c.restore()

def sc_hook2(c, u, D, b, T):
    tt, twhy = wt(b, 'exam'), wt(b, 'why')
    vessel(c, T, a=1.)
    km = seg(u, .1, .7)
    magnifier(c, lerp(1000, 640, eout(km)), lerp(420, 860, eout(km)), .9 + .1 * math.sin(T * 2), km)
    pill(c, 'ON THE AP CHEM EXAM', W / 2, 330, 46, GOLD, INK, seg(u, tt - .5, tt - .1), .6 + .4 * back(seg(u, tt - .5, tt)))
    kw = seg(u, twhy - .25, twhy + .15)
    text(c, 'WHY DOES IT SHIFT?', W / 2, 500, fit(c, 'WHY DOES IT SHIFT?', 96, 840), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))

def sc_add(c, u, D, b, T):
    tn, tam, tad, tex = wt(b, 'nitrogen'), wt(b, 'ammonia'), wt(b, 'add'), wt(b, 'extra')
    k = seg(u, 0, .45)
    equation(c, W / 2, 330, 64, clamp(k * 2), .8 + .2 * back(k))
    kl = seg(u, tn - .3, tam + .2)
    for i, (kind, s_, x, nm) in enumerate(((0, 'N₂', 250, 'nitrogen'), (1, 'H₂', 540, 'hydrogen'), (2, 'NH₃', 830, 'ammonia'))):
        kk = seg(kl, i * .25, i * .25 + .4)
        if kk <= 0: continue
        mol(c, kind, x - 70, 470, .8 * (.6 + .4 * back(kk)), T * .6 + i, kk)
        text(c, nm, x + 25, 484, 34, CREAM, kk, 'xbold')
    added = seg(u, tad - .1, tex + 1.0)
    vessel(c, T, added=added, glowx=1., a=1.)
    label(c, '+ extra N₂', 540, 600, GOLD, seg(u, tex - .3, tex + .1), 44)
    count_chips(c, added, 0, seg(u, .2, .6))

def sc_shift(c, u, D, b, T):
    tc, tf, tam = wt(b, 'collisions'), wt(b, 'forward'), wt(b, 'ammonia')
    react = seg(u, tf - .3, tam + .9)
    collide = seg(u, tc - .3, tc + .1) * (1 - seg(u, tam + .5, tam + 1.0))
    vessel(c, T, added=1., react=react, collide=collide)
    kf = ease(seg(u, tf - .3, tf + .4))
    rate_arrows(c, 540, 450, 300, 1 + 1.3 * kf, 1, 1, T, gf=kf, labels=True)
    label(c, 'FORWARD SPEEDS UP', 540, 300, GOLD, seg(u, tf - .2, tf + .2), 42)
    label(c, 'shifts right → more NH₃', 540, 590, GREEN_OK, seg(u, tam - .3, tam + .1), 40)
    count_chips(c, 1., react, 1.)

def sc_balance(c, u, D, b, T):
    tm, tb = wt(b, 'match'), wt(b, 'balance')
    vessel(c, T, added=1., react=1.)
    km = ease(seg(u, tm - .4, tm + .5))
    rate_arrows(c, 540, 450, 300, lerp(2.3, 1.45, km), lerp(1, 1.45, km), 1, T, gf=km, gr=km, labels=True)
    kb = seg(u, tb - .3, tb + .1)
    label(c, 'NEW BALANCE', 540, 300, GREEN_OK, kb, 48)
    if kb > 0:
        for i in range(10):
            an = i * 2 * math.pi / 10 + T * .5; rr = 260 + 20 * eout(kb)
            spark(c, 540 + math.cos(an) * rr, 300 + math.sin(an) * rr * .25, 5, GREEN_OK, kb * (.5 + .5 * math.sin(T * 6 + i)))
    label(c, 'more NH₃ · some extra N₂ used up', 540, 590, CREAM, seg(u, tm - .2, tm + .3), 36)
    count_chips(c, 1., 1., 1.)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 600); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -260, 960, 540, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "LE CHATELIER'S", 0, -100, fit(c, "LE CHATELIER'S", 112, 860), GOLD, clamp(k * 2), spacing=4)
    text(c, 'PRINCIPLE', 0, 20, 112, CREAM, clamp(k * 2), spacing=6)
    text(c, 'disturb an equilibrium,', 0, 120, 44, SOFT, seg(u, .4, .8), 'semi')
    text(c, 'it shifts to undo the change', 0, 190, 46, GOLD, seg(u, .7, 1.1), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 600 + math.sin(ang) * rr * .62, 5, (GOLD, N_C, GREEN_OK)[i % 3], a)
    m = back(seg(u, .3, .8))
    if m > .01:
        n2(c, 380, 1000 + 12 * math.sin(T * 3), .9 * m, T * .7, clamp(m)); h2(c, 540, 1010 + 12 * math.sin(T * 3 + 1), 1.1 * m, T * .5, clamp(m))
        nh3(c, 700, 1000 + 12 * math.sin(T * 3 + 2), .9 * m, T * .6, clamp(m))

def rule_rows(c, x, y, a, T, k1=1., k2=1., size=58):
    for kk, yy, verb, res, col in ((k1, y, 'ADD it', 'shift AWAY', GOLD), (k2, y + 100, 'REMOVE it', 'shift TOWARD', light(TEAL, .35))):
        if kk <= 0: continue
        xo = -30 * (1 - eout(kk))
        text(c, verb, x - 30 + xo, yy, size, CREAM, a * kk, align='right')
        arrow(c, x - 10 + xo, yy - size * .32, x + 70 + xo, yy - size * .32, col, 10, a * kk, head=30)
        text(c, res, x + 95 + xo, yy, size, col, a * kk, align='left')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    ta, tad = wt(b, 'away'), wt(b, 'add')
    c.save(); c.translate(W / 2, 680); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -680)
    card(c, 90, 360, 900, 680, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 360, 38, GOLD, INK, clamp(k * 1.5))
    rule_rows(c, 470, 520, 1, T, seg(u, .15, .5), seg(u, ta - .2, ta + .2))
    ke = seg(u, tad - .1, tad + .4)
    equation(c, W / 2, 800, 56, ke)
    if ke > 0:
        arrow(c, 380, 900, 700, 900, GOLD, 12, ke, head=36)
        text(c, 'add N₂ → shifts right', W / 2, 980, 42, CREAM, ke, 'xbold')
    c.restore()

def sc_callback(c, u, D, b, T):
    ts, tb = wt(b, 'stuck'), wt(b, 'balance')
    k = seg(u, 0, .4)
    text(c, "EQUILIBRIUM ISN'T STUCK", W / 2, 330, fit(c, "EQUILIBRIUM ISN'T STUCK", 74, 860), CREAM, seg(u, ts - .4, ts), outline=12)
    kp = seg(u, ts - .1, ts + .3)
    wob = math.sin(math.pi * seg(u, ts, tb + .2))
    big_diagram(c, u, T, clamp(k * 2), gf=wob, f=1 + .8 * wob, r=1, sc=.8 + .2 * eout(k), hlL=kp * (1 - seg(u, tb, tb + .4)))
    push_arrow(c, 82, 760, kp * (1 - seg(u, ts + .6, ts + 1.0)), 1, GOLD)
    kb = seg(u, tb - .3, tb + .1)
    label(c, 'it finds a NEW BALANCE', 540, 1080, GREEN_OK, kb, 44)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    Ts = min(T, b['t0'] + 1.3)                   # freeze any motion for the held last frames
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 520, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, "Le Chatelier's principle", W / 2, 395, 50, GOLD, a, 'black')
    rule_rows(c, 440, 495, a, Ts, size=46)
    equation(c, W / 2, 690, 50, a)
    text(c, 'add N₂ → shifts right', W / 2, 770, 38, SOFT, a, 'xbold')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 935, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next chem exam', W / 2, 1020, 56, light(N_C, .45), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free chemistry questions → link in bio'
    text(c, hub, W / 2, 1120, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'add': sc_add, 'shift': sc_shift,
          'balance': sc_balance, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .05, 'big': .1, 'answer': .3, 'hook2': .1, 'add': .5, 'shift': .5, 'balance': .3, 'title': .9, 'rule': .5, 'callback': .3, 'cta': 2.1}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'answer': GOLD, 'hook2': GOLD, 'add': N_C, 'shift': GOLD, 'balance': GREEN_OK, 'title': GOLD,
        'rule': GOLD, 'callback': TEAL, 'cta': N_C}
REHOOK = {'big': 0.0, 'answer': 0.0, 'hook2': 0.0, 'add': 0.0, 'shift': 0.0, 'balance': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}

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
EMPH = {'equilibrium', 'push', 'pushes', 'back', 'forward', 'reverse', 'speed', 'add', 'remove', 'up', 'more', 'ap', 'chem', 'why', 'nitrogen', 'hydrogen', 'ammonia', 'extra', 'collisions', 'rates', 'balance', 'away', 'stuck', 'exam'}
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
