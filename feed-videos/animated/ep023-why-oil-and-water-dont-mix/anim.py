"""Episode 023 — Why oil and water don't mix: polarity + hydrogen bonds, like dissolves like (format B, misconception-first). 8-BIT THURSDAY look (feed-videos/animated/8bit-style.md):
Silkscreen pixel font, drawn on a W/3 x H/3 surface with anti-aliasing off, fixed 26-colour Good Grade palette, x3 nearest-neighbour upscale.
Plain pixel water molecules (O + 2 H beads), oil chains, beakers (no people, no faces, no names). Base helpers from ep016.
Usage: python3 anim.py stills | frame <beat> <u> | render
"""
import json, math, os, sys, subprocess, re
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
PX = 3
BENCH = 1128
CAP_Y = 1330

# ---------------------------------------------------------------- palette (all near the fixed 8-bit palette)
BG0, BG1 = (0.045, 0.065, 0.115), (0.10, 0.135, 0.215)
CREAM = (0.97, 0.94, 0.88); INK = (0.06, 0.07, 0.10)
GOLD = (0.97, 0.73, 0.30); GOLD_D = (0.66, 0.44, 0.12)
TEAL = (0.47, 0.84, 0.77); TEAL_M = (0.31, 0.62, 0.57); TEAL_D = (0.16, 0.39, 0.37)
COR = (1.0, 0.55, 0.47); COR_M = (0.91, 0.34, 0.30); COR_D = (0.59, 0.16, 0.16)
RED = (0.91, 0.34, 0.30)
GREEN_OK = (0.51, 0.90, 0.55)
PERI = (0.59, 0.69, 1.0); SOFT = (0.77, 0.81, 0.93); DIM = (0.43, 0.52, 0.75)
CARD = (0.13, 0.18, 0.33)
GRAY = (0.43, 0.52, 0.65)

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

# ---------------------------------------------------------------- text (pixel font)
SUBS = {'₂': '2', '⁺': '+', 'α-': 'ALPHA-', 'α': 'A', '→': '>', '·': '-', '²': '2', '’': "'"}
def pixtext(s):
    for k, v in SUBS.items(): s = s.replace(k, v)
    return s

def font(c, size, w='black'):
    bold = w in ('black', 'xbold', 'bold')
    c.select_font_face('Silkscreen', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    eff = size / PX
    snap = max(8, int(round(eff / 8)) * 8) if eff < 40 else int(round(eff / 4)) * 4
    c.set_font_size(snap * PX)

def tw(c, s, size, w='black'):
    s = pixtext(s); font(c, size, w); return c.text_extents(s).x_advance

def text(c, s, x, y, size, col=CREAM, a=1., w='black', align='center', outline=0, sc=1., spacing=0):
    s = pixtext(s)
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
        c.set_source_rgba(0.02, 0.03, 0.06, .9 * a); c.set_line_width(outline); c.set_line_join(cairo.LINE_JOIN_MITER); c.stroke_preserve()
    c.set_source_rgba(*col, a); c.fill(); c.restore()
    return width

def fit(c, s, size, maxw, w='black'):
    while size > 24 and tw(c, s, size, w) > maxw: size -= 3
    return size

def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def soft_shadow(c, x, y, w, h, r, a=.45, spread=18, dy=12):
    rrect(c, x - 4, y + dy, w + 8, h + 4, r); c.set_source_rgba(0, 0, 0, a * .8); c.fill()

def card(c, x, y, w, h, a=1., col=CARD, edge=None, r=24):
    if a <= 0: return
    c.save(); c.push_group()
    soft_shadow(c, x, y, w, h, r)
    g = cairo.LinearGradient(0, y, 0, y + h); g.add_color_stop_rgb(0, *light(col, .07)); g.add_color_stop_rgb(1, *tint(col, .82))
    rrect(c, x, y, w, h, r); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*(edge or light(col, .18)), 1); c.set_line_width(6); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def pill(c, s, x, y, size, col, fg=INK, a=1., sc=1., w='black', pad=30):
    if a <= 0 or sc <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc)
    wd = tw(c, s, size, w) + 2 * pad; hh = size * 1.7
    c.push_group()
    soft_shadow(c, -wd / 2, -hh / 2, wd, hh, 12, a=.5, dy=8)
    rrect(c, -wd / 2, -hh / 2, wd, hh, 12); c.set_source_rgb(*col); c.fill()
    rrect(c, -wd / 2, -hh / 2, wd, hh * .5, 12); c.set_source_rgba(1, 1, 1, .18); c.fill()
    text(c, s, 0, size * .36, size, fg, 1, w)
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

# ---------------------------------------------------------------- background
RNG = np.random.default_rng(11)
STARS = [(RNG.uniform(0, W), RNG.uniform(120, 1500), RNG.uniform(.3, 1), RNG.uniform(0, 6.3)) for _ in range(70)]
BLOBS = [(RNG.uniform(0, W), RNG.uniform(250, 1050), RNG.uniform(60, 140), RNG.uniform(.3, 1)) for _ in range(9)]
def bg_lab(c, T, glow=TEAL):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *BG0); g.add_color_stop_rgb(.55, *BG1); g.add_color_stop_rgb(1, *BG0)
    c.set_source(g); c.paint()
    gl = cairo.RadialGradient(540, 700, 40, 540, 700, 700); gl.add_color_stop_rgba(0, *glow, .22); gl.add_color_stop_rgba(1, *glow, 0)
    c.set_source(gl); c.paint()
    # far layer: slow-drifting dim blobs (parallax), mid layer: twinkling pixel stars
    for x, y, r, d in BLOBS:
        xx = (x + T * 10 * d) % (W + 300) - 150
        c.set_source_rgba(0.20, 0.30, 0.55, .25 * d); c.arc(xx, y + 8 * math.sin(T * .6 + x), r * d, 0, 2 * math.pi); c.fill()
    for x, y, d, ph in STARS:
        xx = (x + T * 22 * d) % W; a = .5 + .5 * math.sin(T * 2.5 + ph)
        if a > .35:
            c.set_source_rgba(*SOFT, .9 * d); c.rectangle(int(xx / 3) * 3, int(y / 3) * 3, 6 if d > .7 else 3, 6 if d > .7 else 3); c.fill()

def vignette(c):
    v = cairo.RadialGradient(540, 820, 420, 540, 900, 1350); v.add_color_stop_rgba(0, 0, 0, 0, 0); v.add_color_stop_rgba(1, 0, 0, 0, .55)
    c.set_source(v); c.paint()

def contact(c, x, y, w, a=.5):
    c.save(); c.translate(x, y); c.scale(1, .22); c.set_source_rgba(0, 0, 0, a); c.arc(0, 0, w / 2, 0, 2 * math.pi); c.fill(); c.restore()

# ---------------------------------------------------------------- pixelize (fixed 26-colour palette)
PAL = np.array([(6,9,22),(12,18,40),(20,30,60),(32,46,84),(48,66,112),(74,96,150),(110,132,190),(150,170,220),(196,206,236),
                (240,234,216),(255,250,240),(255,214,120),(247,182,72),(198,132,36),(130,84,20),(120,214,196),(78,158,146),
                (40,100,94),(255,140,120),(232,86,76),(150,40,40),(150,176,255),(96,120,220),(130,230,140),(60,150,80),(255,255,255)], np.float32)
def pixelize(small):
    w, h = small.get_width(), small.get_height(); st = small.get_stride()
    a = np.frombuffer(small.get_data(), np.uint8).reshape(h, st // 4, 4)[:, :w, :3][..., ::-1].astype(np.float32)
    d = ((a[:, :, None, :] - PAL[None, None]) ** 2).sum(-1); q = PAL[d.argmin(-1)].astype(np.uint8)
    q = np.repeat(np.repeat(q, PX, 0), PX, 1)
    out = np.zeros((H, W, 4), np.uint8); out[..., 0] = q[..., 2]; out[..., 1] = q[..., 1]; out[..., 2] = q[..., 0]; out[..., 3] = 255
    return cairo.ImageSurface.create_for_data(memoryview(out), cairo.FORMAT_ARGB32, W, H)

# ---------------------------------------------------------------- shared shapes
def spark(c, x, y, r, col, a=1.):
    if a <= .05: return
    c.set_source_rgba(*col, a); c.rectangle(x - r, y - r / 3, 2 * r, 2 * r / 3); c.fill(); c.rectangle(x - r / 3, y - r, 2 * r / 3, 2 * r); c.fill()

def xmark(c, x, y, s, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s); c.set_line_cap(cairo.LINE_CAP_SQUARE)
    for col, wd in ((COR_D, 30), (RED, 18)):
        c.set_source_rgba(*col, a); c.set_line_width(wd); c.move_to(-40, -40); c.line_to(40, 40); c.move_to(40, -40); c.line_to(-40, 40); c.stroke()
    c.restore()

def check(c, x, y, s, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s); c.set_line_cap(cairo.LINE_CAP_SQUARE); c.set_line_join(cairo.LINE_JOIN_MITER)
    for col, wd in (((0.1, 0.35, 0.15), 30), (GREEN_OK, 18)):
        c.set_source_rgba(*col, a); c.set_line_width(wd); c.move_to(-40, 0); c.line_to(-12, 30); c.line_to(42, -34); c.stroke()
    c.restore()

def arrow(c, x0, y0, x1, y1, col, a=1., w=12, head=28):
    if a <= .01: return
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2: return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L; px, py = -uy, ux
    bx, by = x1 - ux * head, y1 - uy * head
    c.set_source_rgba(0.02, 0.03, 0.06, .7 * a); c.set_line_width(w + 8); c.set_line_cap(cairo.LINE_CAP_SQUARE)
    c.move_to(x0, y0); c.line_to(bx, by); c.stroke()
    c.set_source_rgba(*col, a); c.set_line_width(w); c.move_to(x0, y0); c.line_to(bx, by); c.stroke()
    c.move_to(x1, y1); c.line_to(bx + px * head * .85, by + py * head * .85); c.line_to(bx - px * head * .85, by - py * head * .85); c.close_path(); c.fill()

def arrow_r(c, x0, x1, y, col, a=1., w=12): arrow(c, x0, y, x1, y, col, a, w)

def shake(u, t0, dur=.4, amp=12):
    return math.sin(u * 70) * amp * (1 - seg(u, t0, t0 + dur)) if t0 <= u else 0

OCEAN, OCEAN_D, OCEAN_DD = (0.38, 0.47, 0.86), (0.19, 0.26, 0.44), (0.13, 0.18, 0.33)
OIL, OIL_M, OIL_D = (1.0, 0.84, 0.47), (0.97, 0.71, 0.28), (0.66, 0.44, 0.12)
HW, HW_D = (0.94, 0.92, 0.85), (0.59, 0.67, 0.86)

def ball(c, x, y, r, a=1., col=COR, mid=COR_M, dk=COR_D):
    """shaded pixel bead: dark rim, mid body, light core, specular highlight"""
    if a <= .01 or r <= 1: return
    c.set_source_rgba(*dk, a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*mid, a); c.arc(x - r * .08, y - r * .08, r * .88, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*col, a); c.arc(x - r * .25, y - r * .25, r * .55, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 1, 1, .7 * a); c.rectangle(x - r * .5, y - r * .55, r * .3, r * .18); c.fill()

def water(c, x, y, s=1., a=1., ang=math.pi / 2, charges=0., hl=0.):
    """plain water molecule: one O bead and two H beads at ~104.5 degrees (no face). Returns the H positions."""
    hs = []
    if a <= .01 or s <= .01: return [(x, y), (x, y)]
    for d in (-.91, .91):
        hx, hy = x + 62 * s * math.cos(ang + d), y + 62 * s * math.sin(ang + d); hs.append((hx, hy))
    if hl > 0:
        c.set_source_rgba(*GOLD, a * hl); c.set_line_width(8); c.arc(x, y, 100 * s, 0, 2 * math.pi); c.stroke()
    contact(c, x, y + 70 * s, 120 * s, .35 * a)
    for hx, hy in hs:
        c.set_source_rgba(*SOFT, a); c.set_line_width(14 * s); c.move_to(x, y); c.line_to(hx, hy); c.stroke()
        ball(c, hx, hy, 28 * s, a, HW, HW_D, (0.43, 0.52, 0.75))
    ball(c, x, y, 48 * s, a)
    if charges > 0:
        text(c, '-', x, y - 60 * s, 48 * max(s, .8), PERI, a * charges, 'black', outline=8)
        for hx, hy in hs:
            text(c, '+', hx + (hx - x) * .55, hy + (hy - y) * .55 + 16, 48 * max(s, .8), GOLD, a * charges, 'black', outline=8)
    return hs

def oil(c, x, y, s=1., a=1., ang=0., n=6, T=0.):
    """plain oil molecule: a zigzag hydrocarbon chain of gold beads (nonpolar, no charged ends)"""
    if a <= .01 or s <= .01: return
    c.save(); c.translate(x, y); c.rotate(ang + .06 * math.sin(T * 2 + x)); c.scale(s, s)
    pts = [((i - (n - 1) / 2) * 40, 14 * (1 if i % 2 else -1)) for i in range(n)]
    contact(c, 0, 50, 40 * n, .3 * a)
    c.set_source_rgba(*OIL_D, a); c.set_line_width(14)
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.stroke()
    for px, py in pts: ball(c, px, py, 24, a, OIL, OIL_M, OIL_D)
    c.restore()

def hbond(c, x0, y0, x1, y1, a=1., col=TEAL, broken=0.):
    """dashed hydrogen bond"""
    if a <= .01: return
    L = math.hypot(x1 - x0, y1 - y0); n = max(2, int(L / 26))
    for i in range(0, n, 2):
        t0, t1 = i / n, (i + 1) / n
        if broken > 0 and .35 < t0 < .65: continue
        c.set_source_rgba(*(mix(col, RED, broken)), a); c.set_line_width(10)
        c.move_to(lerp(x0, x1, t0), lerp(y0, y1, t0)); c.line_to(lerp(x0, x1, t1), lerp(y0, y1, t1)); c.stroke()

def bond_between(c, hpos, ox, oy, a=1., col=TEAL, broken=0.):
    hx, hy = hpos; L = math.hypot(ox - hx, oy - hy)
    if L < 1: return
    ux, uy = (ox - hx) / L, (oy - hy) / L
    hbond(c, hx + ux * 34, hy + uy * 34, ox - ux * 54, oy - uy * 54, a, col, broken)

def beaker(c, x, y, w, h, T, a=1., sep=1., oil_frac=.3, hl_oil=0., hl_water=0.):
    """glass beaker; sep=1 two layers (oil on top), sep=0 oil droplets stirred through the water"""
    if a <= .01: return y, y
    x0, y0 = x - w / 2, y - h / 2; top = y0 + h * .12
    contact(c, x, y + h / 2 + 10, w * 1.1, .5 * a)
    c.save(); rrect(c, x0, y0, w, h, 26); c.clip()
    c.set_source_rgba(0.13, 0.18, 0.33, .6 * a); c.paint()
    lvl = top + 8 * math.sin(T * 2.4) * .3
    oil_h = (h - (lvl - y0)) * oil_frac
    split = lvl + oil_h * sep
    # water body (bottom), with highlight band
    c.set_source_rgba(*OCEAN_D, a); c.rectangle(x0, lvl, w, h); c.fill()
    c.set_source_rgba(*OCEAN, a); c.rectangle(x0, split + 20, w, h * .25); c.fill()
    if sep > .02:
        c.set_source_rgba(*OIL_M, a); c.new_path(); c.move_to(x0, lvl)
        for i in range(0, 41):
            xx = x0 + w * i / 40; c.line_to(xx, lvl + 6 * math.sin(T * 3 + i * .5))
        c.line_to(x0 + w, split);
        for i in range(40, -1, -1):
            xx = x0 + w * i / 40; c.line_to(xx, split + 5 * math.sin(T * 2.2 + i * .7) * sep)
        c.close_path(); c.fill()
        c.set_source_rgba(*OIL, a); c.rectangle(x0, lvl + 6, w, max(0, (split - lvl) * .35)); c.fill()
    # droplets (mixed state) rising as sep -> 1
    R = np.random.default_rng(4)
    for i in range(22):
        dx, dy, r = R.uniform(.08, .92), R.uniform(.3, .95), R.uniform(14, 30)
        yy = lerp(lvl + (h - (lvl - y0)) * dy, lvl + oil_h * .5, ease(sep)) + 6 * math.sin(T * 2 + i)
        rr = r * (1 - ease(sep))
        if rr > 3: ball(c, x0 + w * dx, yy, rr, a, OIL, OIL_M, OIL_D)
    c.restore()
    if hl_oil > 0:
        c.set_source_rgba(*GOLD, a * hl_oil); c.set_line_width(10); c.rectangle(x0 - 14, lvl - 10, w + 28, split - lvl + 20); c.stroke()
    if hl_water > 0:
        c.set_source_rgba(*TEAL, a * hl_water); c.set_line_width(10); c.rectangle(x0 - 14, split + 4, w + 28, y0 + h - split + 10); c.stroke()
    rrect(c, x0, y0, w, h, 26); c.set_source_rgba(*SOFT, .9 * a); c.set_line_width(10); c.stroke()
    c.set_source_rgba(1, 1, 1, .35 * a); c.rectangle(x0 + 24, y0 + 40, 14, h * .6); c.fill()
    return lvl, split

def badge(c, a):
    pill(c, 'AP CHEM · UNIT 3', W / 2, 272, 24, TEAL, INK, a)

# ---------------------------------------------------------------- scenes
def sc_hook(c, u, D, b, T):
    tr, ts = wt(b, 'repel'), wt(b, 'sticks')
    k1 = back(seg(u, -.3, .3)); k2 = back(seg(u, -.15, .45))
    text(c, 'WHY OIL AND WATER', W / 2, 420, fit(c, 'WHY OIL AND WATER', 84, 960), CREAM, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    text(c, "DON'T MIX", W / 2, 545, fit(c, "DON'T MIX", 120, 960), GOLD, clamp(k2 * 2), outline=14, sc=.7 + .3 * k2)
    kr = seg(u, tr - .3, tr); ks = seg(u, ts - .3, ts + .1)
    sx = shake(u, tr + .3, .5, 12)
    beaker(c, W / 2 + sx * .5, 860, 420, 420, T, 1, 1, .3, 0, ks)
    # oil and water molecules pushed apart (the myth), then water molecules cluster
    ox = 240 - 30 * ease(kr); wx = 840 + 30 * ease(kr)
    oil(c, ox, 760, .55, 1 - ks, .3, 5, T)
    water(c, wx, 760, .6, 1 - ks, math.pi / 2)
    if kr > 0:
        arrow(c, 340, 690, 220 - 40 * ease(kr), 690, RED, kr * (1 - ks), 10, 24)
        arrow(c, 740, 690, 860 + 40 * ease(kr), 690, RED, kr * (1 - ks), 10, 24)
    pill(c, 'REPEL?', W / 2 + sx, 1150, 48, CARD, CREAM, kr * (1 - ks), .7 + .3 * back(kr))
    xmark(c, W / 2 + 190 + sx, 1150, .6 * max(back(seg(u, tr + .2, tr + .5)), .01), seg(u, tr + .2, tr + .4) * (1 - ks))
    text(c, 'WATER STICKS TO ITSELF', W / 2, 1170, fit(c, 'WATER STICKS TO ITSELF', 60, 960), GOLD, ks, outline=12, sc=.7 + .3 * back(ks))

PAIRS_Y = (560, 760, 960)
def pair_row(c, y, kind, a, T, strength, lab, col, kf=1.):
    if a <= .01: return
    if kind == 'ww':
        hs = water(c, 200, y, .7, a, 0.); water(c, 400, y + 10, .7, a, math.pi)
        bond_between(c, hs[0], 400, y + 10, a * kf, TEAL)
    elif kind == 'oo':
        oil(c, 230, y - 25, .55, a, 0, 5, T); oil(c, 360, y + 35, .55, a, 0, 5, T + 1)
    else:
        water(c, 180, y, .7, a, 0.); oil(c, 380, y, .55, a, 0, 5, T)
    rrect(c, 520, y - 22, 380, 44, 10); c.set_source_rgba(0.13, 0.18, 0.33, a); c.fill()
    rrect(c, 526, y - 16, 368 * strength * kf, 32, 6); c.set_source_rgba(*col, a); c.fill()
    text(c, lab, 710, y + 80, 48, col, a, 'black', outline=8)

def sc_big(c, u, D, b, T):
    tm, ta, tt = wt(b, 'mix'), wt(b, 'attract'), wt(b, 'themselves')
    k = seg(u, 0, .35)
    text(c, 'LIQUIDS MIX WHEN', W / 2, 390, fit(c, 'LIQUIDS MIX WHEN', 60, 960), CREAM, k, 'black', outline=10)
    km = seg(u, tm - .2, tm + .2)
    text(c, 'ATTRACTIONS MATCH', W / 2, 465, fit(c, 'ATTRACTIONS MATCH', 72, 960), GOLD, km, outline=12, sc=.7 + .3 * back(km))
    # the whole picture: the three kinds of attraction in any mixture
    ka = seg(u, ta - .4, ta + .4); kt = seg(u, tt - .4, tt + .2)
    rows = (('ww', 'WATER-WATER', 1., TEAL), ('oo', 'OIL-OIL', .45, OIL), ('wo', 'OIL-WATER', .3, COR))
    for i, (kind, lab, st, col) in enumerate(rows):
        ai = seg(u, .1 + i * .25, .45 + i * .25)
        pair_row(c, 620 + i * 190, kind, ai, T, st, lab, col, ease(ka))
    pill(c, 'TODAY: WHY THEY SPLIT', W / 2, 1185, 36, GOLD, INK, kt, .7 + .3 * back(kt))

def sc_answer(c, u, D, b, T):
    tw_, tf = wt(b, 'weakly'), wt(b, 'far')
    k = seg(u, 0, .3)
    text(c, 'THEY DO ATTRACT', W / 2, 400, fit(c, 'THEY DO ATTRACT', 84, 960), CREAM, k, outline=12)
    kw = seg(u, tw_ - .3, tw_ + .2); kf = seg(u, tf - .3, tf + .3)
    # oil-water: weak; water-water: strong
    water(c, 240, 590, .95, k, 0.); oil(c, 540, 590, .8, k, 0, 5, T)
    rrect(c, 140, 700, 800, 60, 12); c.set_source_rgba(0.13, 0.18, 0.33, k); c.fill()
    rrect(c, 148, 708, 784 * .3 * ease(kw), 44, 8); c.set_source_rgba(*COR, k); c.fill()
    text(c, 'WEAK', 940, 620, 60, COR, kw, 'black', align='right', outline=10, sc=.8 + .2 * back(kw))
    hs = water(c, 240, 870, .95, kf, 0.); water(c, 500, 880, .95, kf, math.pi)
    bond_between(c, hs[0], 500, 880, kf)
    rrect(c, 140, 980, 800, 60, 12); c.set_source_rgba(0.13, 0.18, 0.33, kf); c.fill()
    rrect(c, 148, 988, 784 * ease(seg(u, tf - .1, tf + .6)), 44, 8); c.set_source_rgba(*TEAL, kf); c.fill()
    text(c, 'STRONG', 940, 900, 60, TEAL, kf, 'black', align='right', outline=10, sc=.8 + .2 * back(kf))
    kx = seg(u, tf + .3, tf + .7)
    pill(c, 'WATER WINS', W / 2, 1150, 48, GOLD, INK, kx, .7 + .3 * back(kx))
    for i in range(10):
        ang = i * .63 + T; spark(c, 540 + 300 * math.cos(ang), 1000 + 90 * math.sin(ang), 8, (GOLD, TEAL)[i % 2], kx * .8 * (.5 + .5 * math.sin(T * 6 + i)))

NET = [(540, 760, math.pi / 2), (320, 560, 1.67), (760, 560, 1.47), (320, 960, math.pi / 2), (760, 960, math.pi / 2)]
def network(c, T, a=1., ks=None, bond_a=1., broken=0., s=.75, drift=1.):
    pos = [(x + 6 * math.sin(T * 1.6 + i) * drift, y + 6 * math.cos(T * 1.3 + i) * drift, ang) for i, (x, y, ang) in enumerate(NET)]
    hs = [water(c, x, y, s, a * (ks[i] if ks else 1), ang) for i, (x, y, ang) in enumerate(pos)]
    if bond_a > 0:
        for (hi, hj, o) in ((0, 0, 3), (0, 1, 4), (1, 0, 0), (2, 1, 0)):
            bond_between(c, hs[hi][hj], pos[o][0], pos[o][1], a * bond_a, TEAL, broken)
    return pos, hs

def sc_hook2(c, u, D, b, T):
    te, tc = wt(b, 'exam'), wt(b, 'cling')
    ke = seg(u, te - .3, te)
    pill(c, 'ON THE AP CHEM EXAM', W / 2, 400, 36, GOLD, INK, ke, .6 + .4 * back(ke))
    kh = seg(u, tc - 1.0, tc - .5)
    text(c, 'WHY DOES WATER', W / 2, 540, fit(c, 'WHY DOES WATER', 72, 960), CREAM, kh, outline=12, sc=.7 + .3 * back(kh))
    text(c, 'CLING?', W / 2, 650, 120, GOLD, kh, outline=14, sc=.7 + .3 * back(kh))
    z = .8 + .1 * ease(seg(u, 0, D))
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    c.translate(0, 120); network(c, T, 1., None, 0., 0., .9)
    c.restore()
    kq = seg(u, tc - .2, tc + .2)

def sc_polar(c, u, D, b, T):
    tp, th = wt(b, 'polar'), wt(b, 'hydrogen')
    kp = seg(u, tp - .3, tp + .1); kh = seg(u, th - .4, th)
    text(c, 'WATER IS POLAR', W / 2, 400, fit(c, 'WATER IS POLAR', 84, 960), GOLD, kp, outline=12, sc=.7 + .3 * back(kp))
    # first: one big molecule with its charged ends; then the whole hydrogen-bond network
    a1 = 1 - kh
    if a1 > .01:
        water(c, 540, 720, 1.6 * (.8 + .2 * back(seg(u, 0, .4))), a1, math.pi / 2, kp)
        text(c, 'O END: -', 300, 1000, 36, PERI, a1 * kp, 'black', outline=8)
        text(c, 'H ENDS: +', 780, 1000, 36, GOLD, a1 * kp, 'black', outline=8)
    if kh > 0:
        nb = seg(u, th - .1, th + .6)
        network(c, T, kh, None, nb, 0., .75)
        pill(c, 'HYDROGEN BONDS', W / 2, 1170, 48, TEAL, INK, nb, .7 + .3 * back(nb))

def sc_nonpolar(c, u, D, b, T):
    tn, tc = wt(b, 'nonpolar'), wt(b, 'cant')
    kn = seg(u, tn - .3, tn + .1); kc = seg(u, tc - .2, tc + .2)
    text(c, 'OIL IS NONPOLAR', W / 2, 400, fit(c, 'OIL IS NONPOLAR', 84, 960), GOLD, kn, outline=12, sc=.7 + .3 * back(kn))
    oil(c, 540, 640, 1.3 * (.8 + .2 * back(seg(u, 0, .4))), 1, 0, 7, T)
    text(c, 'NO + OR - ENDS', W / 2, 800, 48, SOFT, kn, 'black', outline=10)
    # can't form hydrogen bonds: a water molecule's H finds nothing to grab
    hs = water(c, 540, 990, .7, kc, -math.pi / 2)
    sx = shake(u, tc + .2, .5, 10)
    hbond(c, 470 + sx, 880, 430 + sx, 740, kc, TEAL, kc)
    hbond(c, 610 + sx, 880, 650 + sx, 740, kc, TEAL, kc)
    xmark(c, W / 2 + 260 + sx, 900, .6 * max(back(seg(u, tc, tc + .3)), .01), seg(u, tc, tc + .2))
    pill(c, 'NO H-BONDS', W / 2, 1170, 48, COR, INK, seg(u, tc + .2, tc + .5), .7 + .3 * back(seg(u, tc + .2, tc + .5)))

def sc_swap(c, u, D, b, T):
    tb, tn = wt(b, 'break'), wt(b, 'nothing')
    k = seg(u, 0, .3)
    text(c, 'MIXING = BAD TRADE', W / 2, 400, fit(c, 'MIXING = BAD TRADE', 72, 960), CREAM, k, outline=12)
    kb = seg(u, tb - .3, tb + .2); kn = seg(u, tn - .3, tn + .2)
    pos, hs = network(c, T, 1., [1 - ease(kb), 1, 1, 1, 1], 1., kb, .75)
    # an oil molecule wedges into the middle
    oy = lerp(200, 650, ease(seg(u, 0, tb)))
    oil(c, 540, oy + 120, .55, k, 0, 5, T)
    sx = shake(u, tb, .5, 10)
    text(c, 'LOSE: STRONG H-BONDS', W / 2 + sx, 1110, fit(c, 'LOSE: STRONG H-BONDS', 48, 940), RED, kb, 'black', outline=10)
    text(c, 'GAIN: WEAK PULL', W / 2, 1180, fit(c, 'GAIN: WEAK PULL', 48, 940), SOFT, kn, 'black', outline=10, sc=.8 + .2 * back(kn))

def sc_out(c, u, D, b, T):
    tc, to = wt(b, 'clings'), wt(b, 'out')
    k = seg(u, 0, .3)
    ks = ease(seg(u, tc - .3, to + .2))
    text(c, 'WATER CLINGS TOGETHER', W / 2, 400, fit(c, 'WATER CLINGS TOGETHER', 60, 960), CREAM, k, outline=12)
    ko = seg(u, to - .3, to + .1)
    text(c, 'OIL SQUEEZED OUT', W / 2, 480, fit(c, 'OIL SQUEEZED OUT', 72, 960), GOLD, ko, outline=12, sc=.7 + .3 * back(ko))
    lvl, split = beaker(c, W / 2, 830, 520, 560, T, 1, ks, .3, ko, ko)
    text(c, 'OIL', W / 2, lvl + (split - lvl) / 2 + 24, 72, INK, ko, 'black')
    text(c, 'WATER', W / 2, 1000, 72, CREAM, ko, 'black', outline=10)
    for i in range(8):
        ang = i * .8 + T; spark(c, 540 + 330 * math.cos(ang), 620 + 70 * math.sin(ang), 8, GOLD, ko * .7 * (.5 + .5 * math.sin(T * 6 + i)))

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 700); c.scale(.72 + .18 * k, .72 + .18 * k)
    card(c, -490, -250, 980, 500, clamp(k * 1.5), CARD, GOLD)
    text(c, "THAT'S", 0, -120, 48, SOFT, clamp(k * 2), 'black')
    text(c, 'LIKE', 0, 10, 120, GOLD, clamp(k * 2), 'black')
    text(c, 'DISSOLVES LIKE', 0, 150, fit(c, 'DISSOLVES LIKE', 108, 920), GOLD, clamp(k * 2), 'black')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 560
        a = .9 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .9, 700 + math.sin(ang) * rr * .6, 10, (GOLD, COR, TEAL)[i % 3], a)

def sc_rule(c, u, D, b, T):
    tp, tn = wt(b, 'polar'), wt(b, 'nonpolar')
    k = back(seg(u, 0, .45), 1.4)
    card(c, 80, 360, 920, 800, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'AP CHEM RULE', W / 2, 360, 48, GOLD, INK, clamp(k * 1.5))
    kp = seg(u, tp - .35, tp); kn = seg(u, tn - .35, tn)
    # row 1: polar + polar -> mixes
    water(c, 200, 530, .5, kp, 0.); text(c, '+', 300, 548, 48, CREAM, kp, 'black'); water(c, 400, 530, .5, kp, math.pi)
    text(c, 'POLAR', 760, 515, 48, TEAL, kp, 'black'); text(c, 'MIXES', 760, 575, 48, GREEN_OK, kp, 'black')
    check(c, 920, 540, .5, seg(u, tp, tp + .3))
    # row 2: nonpolar + nonpolar -> mixes
    oil(c, 200, 740, .35, kn, 0, 4, T); text(c, '+', 300, 758, 48, CREAM, kn, 'black'); oil(c, 400, 740, .35, kn, 0, 4, T + 1)
    text(c, 'NONPOLAR', 740, 725, 48, OIL, kn, 'black'); text(c, 'MIXES', 740, 785, 48, GREEN_OK, kn, 'black')
    check(c, 930, 750, .5, seg(u, tn, tn + .3))
    # row 3: polar + nonpolar -> layers
    k3 = seg(u, tn + .5, tn + .9)
    water(c, 200, 950, .5, k3, 0.); text(c, '+', 300, 968, 48, CREAM, k3, 'black'); oil(c, 410, 950, .35, k3, 0, 4, T)
    text(c, 'SPLITS INTO', 740, 935, 36, COR, k3, 'black'); text(c, 'LAYERS', 740, 995, 48, COR, k3, 'black')
    xmark(c, 930, 960, .4, seg(u, tn + .7, tn + 1.))

def sc_callback(c, u, D, b, T):
    tf, th = wt(b, 'fight'), wt(b, 'holding')
    kf = seg(u, tf - .3, tf + .1); kh = seg(u, th - .3, th + .1)
    text(c, 'NOT A FIGHT', W / 2, 400, fit(c, 'NOT A FIGHT', 96, 960), CREAM, kf, outline=12, sc=.7 + .3 * back(kf))
    text(c, 'WATER HOLDS ONTO ITSELF', W / 2, 480, fit(c, 'WATER HOLDS ONTO ITSELF', 48, 960), GOLD, kh, 'black', outline=10)
    lvl, split = beaker(c, 330, 830, 380, 520, T, 1, 1, .3, 0, kh)
    # zoom-in bubble on the water layer: the H-bond network
    ka = seg(u, th - .5, th)
    c.save(); c.translate(760, 840); c.scale(.55, .55); c.translate(-540, -760)
    c.set_source_rgba(0.13, 0.18, 0.33, .85 * ka); c.arc(540, 760, 400, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*TEAL, ka); c.set_line_width(14); c.arc(540, 760, 400, 0, 2 * math.pi); c.stroke()
    network(c, T, ka, None, ka, 0., .62)
    c.restore()
    arrow(c, 470, 960, 560, 920, TEAL, ka, 10, 24)

def mini_beaker(c, x, y, T, a):
    lvl, split = beaker(c, x, y, 240, 300, T, a, 1, .35)
    text(c, 'OIL', x, lvl + (split - lvl) / 2 + 14, 36, INK, a, 'black')
    text(c, 'WATER', x, y + 80, 36, CREAM, a, 'black', outline=8)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) with a small labelled diagram, above the spoken SAVE CTA; Practice Hub line under it. Still after ~1.2 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    TT = b['t0'] + min(u, 1.2)            # freeze the diagram so the last frames are still
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 330, 880, 520, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 330, 36, GOLD, INK, a)
    text(c, 'LIKE DISSOLVES LIKE', W / 2, 445, fit(c, 'LIKE DISSOLVES LIKE', 72, 820), GOLD, a, 'black')
    mini_beaker(c, 245, 650, TT, a)
    text(c, 'POLAR + POLAR', 645, 600, 36, TEAL, a, 'black'); text(c, '= MIX', 645, 645, 36, GREEN_OK, a, 'black')
    text(c, 'POLAR + OIL', 645, 720, 36, CREAM, a, 'black'); text(c, '= LAYERS', 645, 765, 36, COR, a, 'black')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'SAVE THIS', W / 2, 980, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    s2 = 'FOR YOUR NEXT CHEM EXAM'
    text(c, s2, W / 2, 1060, fit(c, s2, 48, 900), GOLD, seg(u, .3, .6), 'black')
    kh = seg(u, .55, .9)
    text(c, '10 FREE CHEMISTRY', W / 2, 1160, 48, SOFT, kh, 'black')
    text(c, 'QUESTIONS', W / 2, 1222, 48, SOFT, kh, 'black')
    lw = tw(c, 'LINK IN BIO', 48) + 115; x1 = W / 2 - lw / 2
    arrow_r(c, x1, x1 + 90, 1267, SOFT, kh, 8)
    text(c, 'LINK IN BIO', x1 + 115, 1284, 48, SOFT, kh, 'black', align='left')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'polar': sc_polar, 'nonpolar': sc_nonpolar,
          'swap': sc_swap, 'out': sc_out, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .1, 'big': .35, 'answer': .3, 'hook2': .15, 'polar': .3, 'nonpolar': .25, 'swap': .3, 'out': .35,
         'title': .7, 'rule': .5, 'callback': .35, 'cta': 1.9}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': PERI, 'big': GOLD, 'answer': TEAL, 'hook2': COR, 'polar': TEAL, 'nonpolar': GOLD, 'swap': COR, 'out': GOLD,
        'title': GOLD, 'rule': GOLD, 'callback': TEAL, 'cta': TEAL}
REHOOK = {k: 0.0 for k in SCENES if k != 'hook'}


def strip_state(bid, u, b): return None

# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'oil', 'water', 'repel', 'itself', 'mix', 'attract', 'weakly', 'far', 'exam', 'cling', 'polar', 'hydrogen', 'nonpolar',
        'break', 'nothing', 'clings', 'out', 'like', 'fight', 'save'}
CAP_SIZE = 92
def build_groups(words, c):
    groups, cur = [], []
    for w in words:
        trial = cur + [w]
        clean = ' '.join(re.sub(r'^[^\w]+|[^\w\']+$', '', x[0]) for x in trial)
        if cur and (len(trial) > 3 or tw(c, clean, CAP_SIZE) > 860):
            groups.append(cur); cur = [w]
        else:
            cur = trial
        if re.search(r'[.,?!…]$', w[0]):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups

def captions(c, groups, t):
    for gi, g in enumerate(groups):
        end = groups[gi + 1][0][1] - .02 if gi + 1 < len(groups) else g[-1][2] + .35
        end = min(end, g[-1][2] + .5)
        if not (g[0][1] - .06 <= t < end): continue
        ws = [re.sub(r'^[^\w]+|[^\w\']+$', '', w[0]).upper() for w in g]
        nemph = 0; emph = []
        for w in ws:
            e = re.sub(r'\W', '', w).lower() in EMPH and nemph < 2; emph.append(e); nemph += e
        cs = CAP_SIZE
        while cs > 40 and sum(tw(c, w, cs) for w in ws) + 34 * (len(ws) - 1) > 880: cs -= 6
        widths = [tw(c, w, cs) for w in ws]; sp = 34
        x = W / 2 - (sum(widths) + sp * (len(ws) - 1)) / 2
        for (w, s0, e0), s, wd, em in zip(g, ws, widths, emph):
            k = seg(t, s0 - .1, s0 + .02)
            if k > 0:
                pop = 1 + .07 * math.sin(math.pi * seg(t, s0 - .06, s0 + .16)) * (1.3 if em else 1)
                text(c, s, x + wd / 2, CAP_Y, cs, GOLD if em else CREAM, k, 'black', outline=18, sc=pop)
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
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // PX, H // PX); c = cairo.Context(surf)
    c.scale(1 / PX, 1 / PX); c.set_antialias(cairo.ANTIALIAS_NONE)
    fo = cairo.FontOptions(); fo.set_antialias(cairo.ANTIALIAS_NONE); fo.set_hint_style(cairo.HINT_STYLE_FULL); c.set_font_options(fo)
    T = b['t0'] + u
    bg_lab(c, T, GLOW.get(b['id'], TEAL))
    z = 1 + .03 * ease(u / b['D'])
    z += .07 * (1 - eout(seg(u, 0, .32)))
    if b['id'] in REHOOK:
        r0 = REHOOK[b['id']]; z += .05 * math.sin(math.pi * seg(u, r0, r0 + .35))
    c.save(); c.translate(540, 760); c.scale(z, z); c.translate(-540, -760)
    SCENES[b['id']](c, u, b['D'], b, T)
    c.restore()
    if b['id'] != 'cta': badge(c, 1.)
    text(c, 'THE GOOD GRADE', W / 2, 205, 24, CREAM, .75, 'black', spacing=6)
    if b['id'] not in NOCAP:
        if b['id'] not in _GROUPS:
            _GROUPS[b['id']] = build_groups([(w, ws + b['lead'], we + b['lead']) for w, ws, we in b['words']], c)
        captions(c, _GROUPS[b['id']], u)
    vignette(c)
    if u < .22 and b['t0'] > 0:
        c.set_source_rgba(0.02, 0.03, 0.06, .55 * (1 - u / .22)); c.paint()
    return pixelize(surf)

def render_beat(b, path):
    tmp = path[:-4] + '_tmp.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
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
