"""Episode 011 — Why antibiotics stop working: natural selection (format C, quiz). 8-BIT THURSDAY look (feed-videos/animated/8bit-style.md):
Silkscreen pixel font, drawn on a W/3 x H/3 surface with anti-aliasing off, fixed 26-colour Good Grade palette, x3 nearest-neighbour upscale.
Plain bacteria drawn as pixel capsules (no faces, no names). Base helpers from ep010.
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
STARS = [(RNG.uniform(0, W), RNG.uniform(120, 1080), RNG.uniform(.3, 1), RNG.uniform(0, 6.3)) for _ in range(40)]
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
    # bench
    c.rectangle(0, BENCH - 20, W, H); c.set_source_rgb(0.08, 0.11, 0.21); c.fill()
    c.rectangle(0, BENCH - 20, W, 9); c.set_source_rgb(0.19, 0.27, 0.44); c.fill()
    c.rectangle(0, BENCH - 11, W, 6); c.set_source_rgb(0.12, 0.18, 0.33); c.fill()
    for i in range(12):
        x = (i * 120 - T * 30) % (W + 120) - 60
        c.rectangle(x, BENCH + 40, 48, 6); c.set_source_rgb(0.12, 0.18, 0.33); c.fill()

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

def arrow_r(c, x0, x1, y, col, a=1., w=12):
    if a <= .01: return
    c.set_source_rgba(*col, a); c.rectangle(x0, y - w / 2, x1 - x0 - 24, w); c.fill()
    c.move_to(x1, y); c.line_to(x1 - 30, y - 24); c.line_to(x1 - 30, y + 24); c.close_path(); c.fill()

def shake(u, t0, dur=.4, amp=12):
    return math.sin(u * 70) * amp * (1 - seg(u, t0, t0 + dur)) if t0 <= u else 0

# bacterium: rounded capsule with a 2-tone shade, a highlight, inner dots; resistant ones carry a gold gene ring
def bact(c, x, y, s, ang, kind, T, a=1., seed=0, dead=0., gene=0.):
    if a <= .01 or s <= .01: return
    col, mid, dk = (COR, COR_M, COR_D) if kind == 1 else (TEAL, TEAL_M, TEAL_D)
    if dead > 0: col, mid, dk = mix(col, GRAY, dead), mix(mid, (0.29, 0.38, 0.59), dead), mix(dk, (0.19, 0.27, 0.44), dead)
    L, R = 62 * s, 30 * s
    wig = .12 * math.sin(T * 2.4 + seed * 1.7)
    c.save(); c.translate(x, y + 4 * s * math.sin(T * 2 + seed)); c.rotate(ang + wig)
    # flagellum (short pixel tail)
    c.set_source_rgba(*dk, a); c.set_line_width(5 * s)
    c.move_to(-L - R * .6, 0)
    for i in range(1, 5): c.line_to(-L - R * .6 - i * 12 * s, (8 if i % 2 else -8) * s * math.sin(T * 6 + seed + i))
    c.stroke()
    rrect(c, -L - R * .2, -R - 3, 2 * L + R * .4, 2 * R + 6, R); c.set_source_rgba(*dk, a); c.fill()
    rrect(c, -L, -R, 2 * L, 2 * R, R); c.set_source_rgba(*mid, a); c.fill()
    rrect(c, -L, -R, 2 * L, R * 1.15, R * .9); c.set_source_rgba(*col, a); c.fill()
    c.set_source_rgba(1, 1, 1, .55 * a); c.rectangle(-L * .55, -R * .65, L * .5, 6 * s); c.fill()
    for dx, dy in ((-.3, .35), (.15, .25), (.45, .45)):
        c.set_source_rgba(*dk, .8 * a); c.rectangle(dx * L, dy * R, 7 * s, 7 * s); c.fill()
    if gene > 0:
        c.set_source_rgba(*GOLD, a * gene); c.set_line_width(7 * s); c.arc(L * .3, -R * .05, 13 * s, 0, 2 * math.pi); c.stroke()
    c.restore()

def dish(c, x, y, r, a=1., hl=0.):
    if a <= .01: return
    contact(c, x, y + r + 20, r * 2.1, .45 * a)
    c.set_source_rgba(*SOFT, a); c.arc(x, y, r + 14, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(0.29, 0.38, 0.59, a); c.arc(x, y, r + 4, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(0.13, 0.18, 0.33, a); c.arc(x, y, r - 4, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(0.19, 0.27, 0.44, a); c.arc(x - r * .08, y - r * .08, r * .82, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 1, 1, .5 * a); c.set_line_width(8); c.arc(x, y, r + 6, math.pi * 1.1, math.pi * 1.45); c.stroke()
    if hl > 0:
        c.set_source_rgba(*GOLD, a * hl); c.set_line_width(9); c.arc(x, y, r + 26, 0, 2 * math.pi); c.stroke()

# a fixed colony: 16 bacteria, 2 resistant (kind 1)
RC = np.random.default_rng(7)
COLONY = []
_tries = 0
while len(COLONY) < 16:
    _tries += 1; md = 112 if _tries < 20000 else 90
    px, py = RC.uniform(-240, 240), RC.uniform(-240, 240)
    if px * px + py * py > 240 ** 2: continue
    if any((px - q[0]) ** 2 + (py - q[1]) ** 2 < md ** 2 for q in COLONY): continue
    COLONY.append((px, py, RC.uniform(0, math.pi), RC.uniform(0, 10)))
RES = {3, 11}
SHADE = [RC.uniform(.82, 1.12) for _ in range(16)]

def colony(c, cx, cy, sc, T, a=1., dead=0., gone=0., gene=0., only_res=False, pop_in=None):
    for i, (px, py, an, sd) in enumerate(COLONY):
        k = 1 if i in RES else 0
        if only_res and not k: continue
        s = .9 * sc
        if pop_in is not None: s *= max(back(clamp(pop_in - i * .04)), .01) if pop_in < 2 else 1
        if k == 0 and gone > 0:
            s *= 1 - ease(gone)
            if gone > .2: spark(c, cx + px * sc, cy + py * sc, 10 * sc, SOFT, 1 - gone)
        bact(c, cx + px * sc, cy + py * sc, s, an, k, T, a, sd, dead=dead if k == 0 else 0, gene=gene if k else 0)

def drug_rain(c, cx, cy, r, T, a=1.):
    if a <= .01: return
    for j in range(26):
        ph = (T * .9 + j / 26) % 1; ang = j * 2.4
        x = cx + math.cos(ang) * r * .8 * ((j * 37) % 10) / 10; y = cy - r - 100 + ph * (2 * r + 100)
        c.set_source_rgba(1, 1, 1, a * (.4 + .6 * math.sin(math.pi * ph))); c.rectangle(x - 6, y - 6, 12, 12); c.fill()

def pill_cap(c, x, y, s, ang, a=1.):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    rrect(c, -86, -36, 172, 72, 36); c.set_source_rgba(0.19, 0.27, 0.44, a); c.fill()
    rrect(c, -80, -30, 80, 60, 30); c.set_source_rgba(1, 1, 1, a); c.fill()
    rrect(c, 0, -30, 80, 60, 30); c.set_source_rgba(*COR_M, a); c.fill()
    c.rectangle(-4, -30, 8, 60); c.set_source_rgba(*COR_M, a); c.fill()
    c.set_source_rgba(1, 1, 1, .5 * a); c.rectangle(-60, -20, 44, 8); c.fill()
    c.restore()

# ---------------------------------------------------------------- big-picture map strip (bottom, above the bottom safe zone)
STEPS = ['VARIATION', 'SELECTION', 'SURVIVORS', 'POPULATION']
STEPS2 = ['', '', 'MULTIPLY', 'CHANGES']
STRIP_Y = 1400
def strip(c, a, lit, pops=(0, 0, 0, 0)):
    if a <= .01: return
    w, g = 216, 12; x0 = (W - (4 * w + 3 * g)) / 2
    text(c, 'NATURAL SELECTION IN 4 STEPS', W / 2, STRIP_Y - 16, 24, SOFT, .9 * a, 'black')
    for i in range(4):
        x = x0 + i * (w + g); on = lit[i]
        c.save(); c.push_group()
        rrect(c, x, STRIP_Y, w, 92, 12); c.set_source_rgb(*(tint(CARD, .9) if on < .5 else (0.24, 0.20, 0.10))); c.fill_preserve()
        c.set_source_rgb(*(GOLD if on > .5 else DIM)); c.set_line_width(6 + 4 * pops[i]); c.stroke()
        col = GOLD if on > .5 else SOFT
        if STEPS2[i]:
            text(c, STEPS[i], x + w / 2, STRIP_Y + 40, 24, col, 1, 'black'); text(c, STEPS2[i], x + w / 2, STRIP_Y + 74, 24, col, 1, 'black')
        else:
            text(c, STEPS[i], x + w / 2, STRIP_Y + 58, 24, col, 1, 'black')
        c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def badge(c, a):
    pill(c, 'AP BIO · UNIT 7', W / 2, 272, 24, TEAL, INK, a)

# ---------------------------------------------------------------- scenes
DX, DY, DR = 540, 760, 300

def sc_hook(c, u, D, b, T):
    ts = wt(b, 'stop')
    k1 = back(seg(u, -.3, .3)); k2 = back(seg(u, -.15, .45))
    text(c, 'WHY DO', W / 2, 418, 72, CREAM, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    text(c, 'ANTIBIOTICS', W / 2, 510, fit(c, 'ANTIBIOTICS', 96, 940), GOLD, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    text(c, 'STOP WORKING?', W / 2, 592, fit(c, 'STOP WORKING?', 72, 940), CREAM, clamp(k2 * 2), outline=12, sc=.7 + .3 * k2)
    HY = DY + 140
    dish(c, DX, HY, 240)
    kd = seg(u, ts - .2, ts + .5)
    colony(c, DX, HY, .76, T, dead=kd, gone=seg(u, ts + .4, ts + 1.1))
    # pill drops in from the top at frame 0
    py = lerp(560, DY - 100, eout(seg(u, 0, .9))); sq = 1 + .25 * math.sin(math.pi * seg(u, .8, 1.1))
    pill_cap(c, DX + 170, py + 60, .8 * sq, .5 + 2 * (1 - eout(seg(u, 0, .9))), 1 - seg(u, ts - .1, ts + .3))
    drug_rain(c, DX, HY, 240, T, seg(u, ts - .3, ts) * (1 - seg(u, D - .6, D)))
    kq = seg(u, ts + .9, ts + 1.2)
    for i in RES:
        px, py_, _, _ = COLONY[i]
        text(c, '?', DX + px * .76 + 40, HY + py_ * .76 - 60, 72, GOLD, kq, outline=10, sc=.6 + .4 * back(kq))

def gen_dish(c, x, y, r, share, T, a, hl=0., seed=0):
    dish(c, x, y, r, a, hl)
    n = 7
    for j in range(n):
        an = j * 2 * math.pi / n + seed; rr = r * .55 if j else 0
        bx, by = x + math.cos(an) * rr, y + math.sin(an) * rr
        kind = 1 if j < round(share * n) else 0
        bact(c, bx, by, .48 * (r / 130), an, kind, T, a, j + seed)

def big_picture(c, u, T, a, hl):
    xs = (190, 540, 890)
    shares = (1 / 7, 4 / 7, 6 / 7)
    for i, x in enumerate(xs):
        k = back(seg(u, .2 + i * .35, .6 + i * .35))
        if k <= 0: continue
        c.save(); c.translate(x, 800); c.scale(max(k, .01), max(k, .01)); c.translate(-x, -800)
        gen_dish(c, x, 800, 130, shares[i], T, clamp(k * 2), hl if i == 1 else 0, i * .7)
        c.restore()
    ka = seg(u, 1.0, 1.5)
    arrow_r(c, 330, 400, 800, GOLD if hl > .5 else SOFT, ka); arrow_r(c, 680, 750, 800, SOFT, ka)
    kt = seg(u, 1.3, 1.7)
    arrow_r(c, 140, 960, 1010, SOFT, kt * .8, 8); text(c, 'TIME', W / 2, 1070, 48, SOFT, kt, 'black')
    for i, (x, s_) in enumerate(zip(xs, ('FEW', 'MORE', 'MOST'))):
        text(c, s_, x, 975, 24, COR, seg(u, .6 + i * .35, 1 + i * .35), 'black')
    pill(c, 'TODAY: THE DRUG', 365, 640, 24, GOLD, INK, hl, .7 + .3 * back(hl))

def sc_big(c, u, D, b, T):
    tn, tp = wt(b, 'natural'), wt(b, 'population')
    kn = seg(u, tn - .2, tn + .2)
    text(c, 'NATURAL SELECTION', W / 2, 410, fit(c, 'NATURAL SELECTION', 96, 940), GOLD, kn, outline=12, sc=.7 + .3 * back(kn))
    kp = seg(u, tp - .3, tp + .1)
    text(c, 'HOW POPULATIONS', W / 2, 490, 48, CREAM, kp, 'black'); text(c, 'CHANGE OVER TIME', W / 2, 545, 48, CREAM, kp, 'black')
    big_picture(c, u, T, 1., seg(u, D - 1.3, D - .9))

def option(c, y, letter, l1, l2, a, state=0., sh=0., glow=0.):
    if a <= .01: return
    edge = GREEN_OK if state > 0 else (RED if state < 0 else DIM)
    if glow > 0:
        c.set_source_rgba(*GREEN_OK, .25 * glow); rrect(c, 70, y - 20, 940, 230, 30); c.fill()
    card(c, 90 + sh, y, 900, 190, a, CARD, edge)
    rrect(c, 120 + sh, y + 35, 120, 120, 14); c.set_source_rgba(*(GOLD if state >= 0 else GRAY), a); c.fill()
    text(c, letter, 180 + sh, y + 127, 96, INK, a, 'black')
    col = CREAM if state >= 0 else GRAY
    text(c, l1, 280 + sh, y + 85, 48, col, a, 'black', align='left'); text(c, l2, 280 + sh, y + 145, 48, col, a, 'black', align='left')

def sc_quiz(c, u, D, b, T):
    tl, tr = wt(b, 'learn'), wt(b, 'already')
    kp = back(seg(u, 0, .4))
    pill(c, 'PREDICT IT', W / 2, 400, 48, GOLD, INK, clamp(kp * 2), .7 + .3 * kp)
    ka = seg(u, tl - .4, tl); kb = seg(u, tr - .4, tr)
    option(c, 500 - 40 * (1 - eout(ka)), 'A', 'THEY LEARNED', 'TO RESIST', ka)
    option(c, 740 - 40 * (1 - eout(kb)), 'B', 'IT WAS', 'ALREADY THERE', kb)
    # visible 3-2-1 countdown over the last ~3 s
    t0 = D - 3.0
    if u > t0:
        n = 3 - int((u - t0) // 1.0); n = max(1, n); fr = ((u - t0) % 1.0)
        k = back(seg(fr, 0, .25))
        c.set_source_rgba(*GOLD, .9); c.set_line_width(12); c.new_path()
        c.arc(W / 2, 1090, 80, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - fr)); c.stroke()
        text(c, str(n), W / 2, 1125, 120, CREAM, 1, 'black', outline=12, sc=.6 + .4 * k)

def sc_answer(c, u, D, b, T):
    ta, tk = wt(b, 'already'), wt(b, 'killed')
    kx = seg(u, .05, .3)
    option(c, 500, 'A', 'THEY LEARNED', 'TO RESIST', 1, -kx, shake(u, .05))
    option(c, 740, 'B', 'IT WAS', 'ALREADY THERE', 1, seg(u, ta - .3, ta), 0, seg(u, ta - .3, ta) * (.7 + .3 * math.sin(T * 6)))
    xmark(c, 900 + shake(u, .05), 595, max(back(kx), .01) * .9, kx)
    kc = seg(u, ta - .3, ta)
    check(c, 900, 835, max(back(kc), .01), kc)
    for i in range(12):
        ang = i * 2 * math.pi / 12; d = 60 + 220 * seg(u, ta, ta + .6)
        spark(c, 540 + math.cos(ang) * d * 1.6, 835 + math.sin(ang) * d * .6, 10, (GOLD, GREEN_OK)[i % 2], 1 - seg(u, ta + .3, ta + .8))
    kk = seg(u, tk - .3, tk)
    pill(c, 'DRUG KILLED THE REST', W / 2, 1060, 48, COR, INK, kk, .7 + .3 * back(kk))

def sc_hook2(c, u, D, b, T):
    te, th = wt(b, 'exam'), wt(b, 'how')
    ke = seg(u, te - .3, te)
    pill(c, 'ON THE AP BIO EXAM', W / 2, 400, 48, GOLD, INK, ke, .6 + .4 * back(ke))
    kh = seg(u, th - .25, th + .1)
    text(c, 'HOW DOES', W / 2, 545, 96, CREAM, kh, outline=12, sc=.7 + .3 * back(kh))
    text(c, 'IT WORK?', W / 2, 650, 120, GOLD, kh, outline=14, sc=.7 + .3 * back(kh))
    dish(c, DX, 930, 150, 1, .5 + .5 * math.sin(T * 5))
    colony(c, DX, 930, .45, T)

def sc_vary(c, u, D, b, T):
    tr, td = wt(b, 'random'), wt(b, 'different')
    kr = seg(u, tr - .3, tr + .1)
    text(c, 'RANDOM MUTATIONS', W / 2, 400, fit(c, 'RANDOM MUTATIONS', 72, 940), GOLD, kr, outline=12, sc=.7 + .3 * back(kr))
    dish(c, DX, DY + 40, DR)
    # every bacterium a slightly different shade; the 2 resistant ones flash in at "different"
    for i, (px, py, an, sd) in enumerate(COLONY):
        kpop = back(seg(u, .1 + i * .06, .4 + i * .06))
        res = i in RES and u > td - .1
        if i in RES and not res:
            bact(c, DX + px, DY + 40 + py, .9 * max(kpop, .01), an, 0, T, 1, sd)
        else:
            bact(c, DX + px, DY + 40 + py, .9 * max(kpop, .01) * (1 + .06 * (SHADE[i] - 1)), an + (SHADE[i] - 1), 1 if res else 0, T, 1, sd)
        if res:
            kf = seg(u, td - .1, td + .4)
            for j in range(6):
                ang = j * 1.05; d = 40 + 70 * kf
                spark(c, DX + px + math.cos(ang) * d, DY + 40 + py + math.sin(ang) * d, 8, GOLD, 1 - kf)
    kl = seg(u, td - .1, td + .3)
    pill(c, 'EACH ONE A LITTLE DIFFERENT', W / 2, 480, 24, TEAL, INK, kl)

def sc_select(c, u, D, b, T):
    tg = wt(b, 'gene'); tf = wt(b, 'few')
    kf = seg(u, tf - .2, tf + .1)
    text(c, 'A FEW ALREADY', W / 2, 400, 72, CREAM, kf, outline=12); text(c, 'HAVE IT', W / 2, 480, 72, CREAM, kf, outline=12)
    dish(c, DX, DY + 40, DR)
    kg = seg(u, tg - .4, tg)
    colony(c, DX, DY + 40, 1., T, gene=kg)
    px, py, _, _ = COLONY[sorted(RES)[0]]
    kl = seg(u, tg - .2, tg + .2)
    pill(c, 'RESISTANCE GENE', W / 2, 1180 - 40, 48, GOLD, INK, kl, .7 + .3 * back(kl))
    for i in RES:
        qx, qy, _, _ = COLONY[i]
        c.set_source_rgba(*GOLD, .8 * kg * (.6 + .4 * math.sin(T * 6))); c.set_line_width(9); c.arc(DX + qx, DY + 40 + qy, 90, 0, 2 * math.pi); c.stroke()

def sc_multiply(c, u, D, b, T):
    td, tm = wt(b, 'dies'), wt(b, 'multiply')
    kd = seg(u, td - .3, td + .3)
    text(c, 'EVERYTHING ELSE DIES', W / 2, 400, fit(c, 'EVERYTHING ELSE DIES', 72, 960), COR, seg(u, td - .3, td), outline=12)
    km = seg(u, tm - .3, tm + .1)
    text(c, 'SURVIVORS MULTIPLY', W / 2, 480, fit(c, 'SURVIVORS MULTIPLY', 72, 960), GOLD, km, outline=12, sc=.7 + .3 * back(km))
    sx = shake(u, td - .2, .5, 10)
    dish(c, DX + sx, DY + 40, DR)
    drug_rain(c, DX, DY + 40, DR, T, 1 - seg(u, td + .4, td + .9))
    colony(c, DX + sx, DY + 40, 1., T, dead=1., gone=seg(u, td - .1, td + .6), gene=1.)
    # binary fission: each resistant cell splits into 2, then 4
    for gi, i in enumerate(sorted(RES)):
        px, py, an, sd = COLONY[i]
        ks = ease(seg(u, tm - .2, tm + .5)); ks2 = ease(seg(u, tm + .5, D))
        for j in range(4):
            if j >= 2 and ks2 <= 0: continue
            if j == 1 and ks <= 0: continue
            off = [(0, 0), (110 * ks, 70 * ks), (-100 * ks2, 90 * ks2), (40 * ks2, -120 * ks2)][j]
            bact(c, DX + px + off[0], DY + 40 + py + off[1], .9, an + j * .9, 1, T, 1, sd + j, gene=1)

SHIFT_RES = [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14]
def sc_shift(c, u, D, b, T):
    tm = wt(b, 'most')
    km = seg(u, tm - .3, tm + .1)
    text(c, 'MOST ARE NOW', W / 2, 400, 72, CREAM, km, outline=12); text(c, 'RESISTANT', W / 2, 490, 96, COR, km, outline=12, sc=.7 + .3 * back(km))
    dish(c, DX, DY + 30, DR - 20)
    for i, (px, py, an, sd) in enumerate(COLONY):
        k = 1 if (i in RES or i in SHIFT_RES[:int(len(SHIFT_RES) * ease(seg(u, 0, D * .7)))]) else 0
        if k or i in (7, 15):
            bact(c, DX + px * .92, DY + 30 + py * .92, .86, an, k, T, 1, sd, gene=k)
    # resistant share bar (no numbers: few -> most)
    fill = lerp(2 / 16, 14 / 16, ease(seg(u, 0, D * .75)))
    rrect(c, 190, 1120, 700, 50, 10); c.set_source_rgb(0.13, 0.18, 0.33); c.fill()
    rrect(c, 196, 1126, 688 * fill, 38, 8); c.set_source_rgb(*COR_M); c.fill()
    text(c, 'RESISTANT', 190, 1105, 24, COR, 1, 'black', align='left')

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 700); c.scale(.72 + .18 * k, .72 + .18 * k)
    card(c, -480, -250, 960, 500, clamp(k * 1.5), CARD, GOLD)
    text(c, "THAT'S", 0, -120, 48, SOFT, clamp(k * 2), 'black')
    text(c, 'NATURAL', 0, 10, 132, GOLD, clamp(k * 2), 'black')
    text(c, 'SELECTION', 0, 150, fit(c, 'SELECTION', 132, 900), GOLD, clamp(k * 2), 'black')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 560
        a = .9 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .9, 700 + math.sin(ang) * rr * .6, 10, (GOLD, COR, TEAL)[i % 3], a)

def sc_rule(c, u, D, b, T):
    ti, tp = wt(b, 'individuals'), wt(b, 'populations')
    k = back(seg(u, 0, .45), 1.4)
    card(c, 80, 360, 920, 760, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'AP BIO RULE', W / 2, 360, 48, GOLD, INK, clamp(k * 1.5))
    a1 = seg(u, ti - .35, ti)
    if a1 > 0:
        bact(c, 230, 560, 1.0, 0, 0, T, a1, 1)
        xmark(c, 230, 560, .9 * max(back(seg(u, ti, ti + .5)), .01), seg(u, ti, ti + .3))
        text(c, 'INDIVIDUALS', 370, 545, 48, CREAM, a1, 'black', align='left'); text(c, "DON'T EVOLVE", 370, 605, 48, RED, a1, 'black', align='left')
    a2 = seg(u, tp - .35, tp)
    if a2 > 0:
        for j, (ox, oy) in enumerate(((-60, -50), (50, -40), (-40, 50), (60, 55), (0, 0))):
            bact(c, 230 + ox, 870 + oy, .55, j * .8, 1 if j else 0, T, a2, j)
        check(c, 300, 930, max(back(seg(u, tp, tp + .5)), .01) * .9, seg(u, tp, tp + .3))
        text(c, 'POPULATIONS', 370, 855, 48, CREAM, a2, 'black', align='left'); text(c, 'DO', 370, 915, 48, GREEN_OK, a2, 'black', align='left')
    kl = seg(u, tp + .5, tp + 1.0)
    text(c, 'GENE FREQUENCIES SHIFT', W / 2, 1060, 24, SOFT, kl, 'black'); text(c, 'OVER GENERATIONS', W / 2, 1095, 24, SOFT, kl, 'black')

def sc_callback(c, u, D, b, T):
    ts, tp = wt(b, 'selected'), wt(b, 'population')
    k1 = seg(u, wt(b, 'create') - .3, wt(b, 'create'))
    text(c, "DIDN'T CREATE IT", W / 2, 400, fit(c, "DIDN'T CREATE IT", 72, 940), SOFT, k1, outline=12)
    k2 = seg(u, ts - .3, ts + .1)
    text(c, 'SELECTED IT', W / 2, 500, 96, GOLD, k2, outline=12, sc=.7 + .3 * back(k2))
    big_picture(c, u + 2, T, 1., seg(u, ts - .3, ts))

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 400 - 10 * math.sin(T * 3)); c.scale(k, k)
    c.new_path(); c.move_to(-75, -100); c.line_to(75, -100); c.line_to(75, 100); c.line_to(0, 50); c.line_to(-75, 100); c.close_path()
    c.set_source_rgb(*GOLD_D); c.fill()
    c.new_path(); c.move_to(-63, -88); c.line_to(63, -88); c.line_to(63, 76); c.line_to(0, 36); c.line_to(-63, 76); c.close_path()
    c.set_source_rgb(*GOLD); c.fill()
    c.set_source_rgba(1, 1, 1, .5); c.rectangle(-45, -72, 30, 10); c.fill()
    c.restore()
    text(c, 'SAVE THIS', W / 2, 640, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, 'FOR YOUR NEXT', W / 2, 730, 48, CREAM, seg(u, .25, .6), 'black')
    text(c, 'BIO EXAM', W / 2, 840, 96, GOLD, seg(u, .35, .7), 'black')
    kh = seg(u, .7, 1.1)
    text(c, '10 FREE BIOLOGY', W / 2, 950, 48, SOFT, kh, 'black')
    text(c, 'QUESTIONS', W / 2, 1005, 48, SOFT, kh, 'black')
    lw = tw(c, 'LINK IN BIO', 48); x0 = W / 2 - (lw + 80) / 2
    arrow_r(c, x0, x0 + 60, 1043, SOFT, kh, 10)
    text(c, 'LINK IN BIO', x0 + 80, 1060, 48, SOFT, kh, 'black', align='left')
    m = back(seg(u, .3, .8))
    for j, ox in enumerate((-150, 0, 150)):
        bact(c, W / 2 + ox, 1190 - 16 * abs(math.sin(T * 3.5 + j)), .7 * max(m, .01), j * .5, 1 if j != 1 else 0, T, clamp(m), j)

SCENES = {'hook': sc_hook, 'big': sc_big, 'quiz': sc_quiz, 'answer': sc_answer, 'hook2': sc_hook2, 'vary': sc_vary, 'select': sc_select,
          'multiply': sc_multiply, 'shift': sc_shift, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .1, 'big': .15, 'quiz': 1.0, 'answer': .25, 'hook2': .1, 'vary': .15, 'select': .2, 'multiply': .3, 'shift': .3,
         'title': .7, 'rule': .45, 'callback': .3, 'cta': 1.2}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': COR, 'big': GOLD, 'quiz': GOLD, 'answer': GREEN_OK, 'hook2': GOLD, 'vary': TEAL, 'select': GOLD, 'multiply': COR,
        'shift': COR, 'title': GOLD, 'rule': GOLD, 'callback': GOLD, 'cta': TEAL}
REHOOK = {k: 0.0 for k in SCENES if k != 'hook'}

# strip state per beat: (alpha, lit tuple)
def strip_state(bid, u, b):
    if bid == 'big':
        tp = wt(b, 'population')
        return seg(u, .3, .7), tuple(float(u > tp - .9 + i * .25) for i in range(4))
    order = {'vary': 0, 'select': 1, 'multiply': 2, 'shift': 3}
    if bid in order: return 1., tuple(1. if i == order[bid] else 0. for i in range(4))
    if bid == 'callback': return 1., (1., 1., 1., 1.)
    if bid == 'hook2': return 1., (0., 0., 0., 0.)
    return None

# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'antibiotics', 'natural', 'selection', 'resistance', 'already', 'ap', 'exam', 'random', 'mutations', 'different', 'gene', 'dies',
        'multiply', 'resistant', 'individuals', 'populations', 'selected', 'changed', 'save', 'population'}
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
    ss = strip_state(b['id'], u, b)
    if ss: strip(c, ss[0], ss[1])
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
