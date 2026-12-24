"""Episode 030 — Negative feedback: why sweat stops once you cool off (AP Bio Unit 4, topic 4.5; format B, misconception-first).
8-BIT THURSDAY look (feed-videos/animated/8bit-style.md): Silkscreen pixel font, W/3 x H/3 surface with anti-aliasing off, fixed 26-colour
Good Grade palette, x3 nearest-neighbour upscale. Plain pixel skin cross-section, sweat drops, thermometer, brain shape, loop diagram (no people,
no faces, no names). Base helpers and frame/caption/timeline code from ep023.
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


# ---------------------------------------------------------------- episode objects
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
SKIN_T, SKIN_M, SKIN_D = (1.0, 0.55, 0.47), (0.91, 0.34, 0.30), (0.59, 0.16, 0.16)
DERM = (0.40, 0.14, 0.16)
DROP, DROP_D = (0.59, 0.69, 1.0), (0.38, 0.47, 0.86)
PORES = (180, 380, 560, 720, 880)

def sun(c, x, y, r, a, T, dim=0.):
    if a <= .01: return
    col = mix(GOLD, GRAY, dim); colr = mix(OIL_M, DIM, dim)
    c.save(); c.translate(x, y); c.rotate(T * .4)
    for i in range(8):
        c.save(); c.rotate(i * math.pi / 4); c.set_source_rgba(*colr, a); c.rectangle(r + 12, -10, 40 + 8 * math.sin(T * 4 + i), 20); c.fill(); c.restore()
    c.restore()
    ball(c, x, y, r, a, light(col, .3), col, tint(col, .7))

def cloud(c, x, y, s, a):
    if a <= .01: return
    for dx, dy, r in ((-60, 10, 50), (0, -20, 64), (64, 8, 48), (20, 24, 50)):
        c.set_source_rgba(*SOFT, a); c.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*DIM, a); c.rectangle(x - 100 * s, y + 40 * s, 200 * s, 14 * s); c.fill()

def thermo(c, x, y, h, lvl, a, setp=.45, hl=0., label=True):
    """pixel thermometer: tube + bulb; mercury fraction lvl; gold set-point line at setp"""
    if a <= .01: return
    top, bot = y - h / 2, y + h / 2 - 40
    rrect(c, x - 30, top - 8, 60, bot - top + 50, 28); c.set_source_rgba(*SOFT, a); c.fill()
    rrect(c, x - 20, top, 40, bot - top + 30, 20); c.set_source_rgba(*CARD, a); c.fill()
    my = bot - (bot - top - 10) * clamp(lvl)
    hot = clamp((lvl - setp) * 3)
    mc = mix(COR_M, RED, hot)
    c.set_source_rgba(*mc, a); c.rectangle(x - 12, my, 24, bot - my + 30); c.fill()
    ball(c, x, bot + 40, 42, a, COR, mc, COR_D)
    sy = bot - (bot - top - 10) * setp
    if hl > 0:
        c.set_source_rgba(*GOLD, a * hl); c.set_line_width(8); rrect(c, x - 44, top - 22, 88, bot - top + 110, 36); c.stroke()
    for i in range(4):
        c.set_source_rgba(*GOLD, a); c.rectangle(x - 64 + i * 34, sy - 5, 22, 10); c.fill()
    if label: text(c, 'SET', x - 80, sy + 10, 24, GOLD, a, 'black', align='right', outline=6)

def drop(c, x, y, r, a):
    if a <= .01 or r <= 2: return
    c.set_source_rgba(*DROP_D, a); c.move_to(x, y - r * 1.9); c.line_to(x + r * .85, y - r * .4); c.line_to(x - r * .85, y - r * .4); c.close_path(); c.fill()
    ball(c, x, y, r, a, light(DROP, .3), DROP, DROP_D)

def heatwaves(c, x, y, T, a, n=3, col=None):
    if a <= .01: return
    col = col or OIL_M
    for i in range(n):
        xx = x + (i - (n - 1) / 2) * 60
        for k in range(8):
            yy = y - k * 22 - (T * 60 % 22)
            c.set_source_rgba(*col, a * (1 - k / 8)); c.rectangle(xx + 12 * math.sin(yy * .05 + i), yy, 10, 14); c.fill()

def skin(c, y, T, sweat=0., a=1., cross=0., hl_n=0., hl_g=0., pulse=-1., evap=0., ypx=None):
    """pixel skin: epidermis band with pores; cross>0 shows the dermis with a nerve ending (sensor) and a coiled sweat gland (effector)"""
    if a <= .01: return
    dh = 230 * cross
    if cross > 0:
        g = cairo.LinearGradient(0, y + 50, 0, y + 50 + dh); g.add_color_stop_rgb(0, *SKIN_D); g.add_color_stop_rgb(1, *DERM)
        c.rectangle(40, y + 50, 1000, dh); c.set_source(g); c.fill()
        c.save(); c.rectangle(40, y + 50, 1000, dh); c.clip()
        # nerve ending (sensor) under pore 380: squiggle down with branched tips
        if hl_n > 0:
            c.set_source_rgba(*GOLD, a * hl_n * .8); c.set_line_width(30); c.move_to(380, y + 60); c.line_to(380, y + 300); c.stroke()
        c.set_source_rgba(*TEAL, a); c.set_line_width(12)
        c.move_to(380, y + 300)
        for k in range(10): c.line_to(380 + 14 * math.sin(k * 1.3), y + 300 - k * 24)
        c.stroke()
        for dx in (-34, 0, 34):
            c.move_to(380, y + 90); c.line_to(380 + dx, y + 60); c.stroke()
        if pulse >= 0:
            py = y + 70 + 230 * clamp(pulse)
            c.set_source_rgba(*GOLD, a); c.rectangle(372, py - 14, 26, 28); c.fill()
        # sweat gland (effector) under pore 720: duct + coil
        if hl_g > 0:
            c.set_source_rgba(*GOLD, a * hl_g * .8); c.arc(720, y + 210, 70, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(*DROP, a); c.set_line_width(12); c.move_to(720, y + 50); c.line_to(720, y + 160); c.stroke()
        for k in range(3):
            c.arc(720, y + 200 + k * 10, 44 - k * 10, 0, 2 * math.pi); c.stroke()
        c.restore()
    # epidermis
    c.set_source_rgba(*SKIN_M, a); c.rectangle(40, y, 1000, 50); c.fill()
    c.set_source_rgba(*SKIN_T, a); c.rectangle(40, y, 1000, 18); c.fill()
    for px in PORES:
        c.set_source_rgba(*SKIN_D, a); c.rectangle(px - 10, y, 20, 26); c.fill()
    # sweat drops on the surface
    for i, px in enumerate(PORES):
        s = clamp(sweat * 1.4 - i * .08)
        if s > 0:
            slide = 10 * math.sin(T * 1.5 + i) * s
            drop(c, px + 34, y - 16 + slide * .2, 20 * s, a)
    if evap > 0: heatwaves(c, 560, y - 40, T, a * evap, 5, SOFT)

def brain(c, x, y, s, a, hl=0.):
    """plain pixel brain shape (no face): lobes + folds; hl lights the hypothalamus (bottom centre)"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    contact(c, 0, 120, 260, .35 * a)
    for dx, dy, r in ((-70, -10, 80), (0, -40, 90), (70, -10, 80), (-40, 40, 70), (40, 40, 70)):
        c.set_source_rgba(*SKIN_D, a); c.arc(dx, dy, r + 8, 0, 2 * math.pi); c.fill()
    for dx, dy, r in ((-70, -10, 80), (0, -40, 90), (70, -10, 80), (-40, 40, 70), (40, 40, 70)):
        c.set_source_rgba(*SKIN_T, a); c.arc(dx, dy, r, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*SKIN_M, a); c.set_line_width(10)
    for pts in (((-120, -20), (-80, -50), (-40, -10)), ((-20, -100), (10, -60), (-10, -20)), ((40, -40), (90, -60), (120, -10)),
                ((-90, 50), (-50, 30), (-20, 70)), ((30, 60), (70, 30), (100, 60))):
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
    c.set_source_rgba(1, 1, 1, .5 * a); c.rectangle(-60, -100, 40, 14); c.fill()
    if hl > 0:
        r = 30 + 6 * math.sin(y + hl * 10)
        c.set_source_rgba(*GOLD, a * hl); c.rectangle(-r / 2, 70, r, r); c.fill()
        c.set_source_rgba(*GOLD, a * hl * .5); c.set_line_width(8); c.rectangle(-r, 70 - r / 2, 2 * r, 2 * r); c.stroke()
    c.restore()

def graph(c, x, y, w, h, mode, prog, a, col=TEAL, axes=True):
    """value over time vs a gold set-point line at mid height. mode 'neg' = pushed back to the line; 'pos' = runs away"""
    if a <= .01: return
    if axes:
        c.set_source_rgba(*SOFT, a); c.rectangle(x, y - h / 2, 8, h); c.fill(); c.rectangle(x, y + h / 2 - 8, w, 8); c.fill()
    for i in range(int(w / 44)):
        c.set_source_rgba(*GOLD, a); c.rectangle(x + 20 + i * 44, y - 4, 26, 8); c.fill()
    n = 60; pts = []
    for i in range(n + 1):
        t = i / n
        if t > prog: break
        v = 1.25 * math.exp(-3.2 * t) * math.sin(2 * math.pi * 1.25 * t) if mode == 'neg' else .92 * (math.exp(3 * t) - 1) / (math.exp(3) - 1)
        pts.append((x + 20 + (w - 30) * t, y - v * (h / 2 - 16)))
    if len(pts) > 1:
        c.set_source_rgba(0.02, 0.03, 0.06, .8 * a); c.set_line_width(20); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
        c.set_source_rgba(*col, a); c.set_line_width(12); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
        c.set_source_rgba(*CREAM, a); c.rectangle(pts[-1][0] - 10, pts[-1][1] - 10, 20, 20); c.fill()

NODES = [((540, 520), 'TOO HOT', COR), ((760, 760), 'SENSOR', TEAL), ((540, 1000), 'CONTROL', GOLD), ((320, 760), 'EFFECTOR', PERI)]
LINKS = [((650, 585), (725, 690)), ((725, 830), (650, 935)), ((430, 935), (355, 830)), ((355, 690), (430, 585))]
def loop(c, T, a=1., hl=-1, q=0., flow=1., labels=True, lvl=.62, kn=None, khl=1., arrows_a=1.):
    """the whole negative feedback loop: change -> sensor -> control center -> effector -> back (reverses the change)"""
    if a <= .01: return
    for i, ((x0, y0), (x1, y1)) in enumerate(LINKS):
        ka = a * arrows_a * (kn[min(i + 1, 3)] if kn else 1)
        arrow(c, x0, y0, x1, y1, GOLD if i == 3 else SOFT, ka, 12, 28)
    if flow > 0:
        ph = (T * .45) % 1; seg_i = int(ph * 4); f = ph * 4 - seg_i
        (x0, y0), (x1, y1) = LINKS[seg_i]
        c.set_source_rgba(*GOLD, a * flow * arrows_a); c.rectangle(lerp(x0, x1, f) - 12, lerp(y0, y1, f) - 12, 24, 24); c.fill()
    thermo(c, 540, 760, 230, lvl, a * (kn[0] if kn else 1), .45, 0, False)
    for i, ((x, y), lab, col) in enumerate(NODES):
        ai = a * (kn[i] if kn else 1)
        if ai <= .01: continue
        sc = 1 + (.1 * khl if i == hl else 0)
        c.save(); c.translate(x, y); c.scale(sc, sc)
        if i == hl:
            rrect(c, -179, -58, 358, 116, 24); c.set_source_rgba(*GOLD, ai * khl); c.fill()
        card(c, -165, -46, 330, 92, ai, CARD, col)
        if labels:
            s = '?' if q > .5 else lab
            text(c, s, 0, 16, 48 if (q > .5 or len(lab) <= 7) else fit(c, lab, 48, 316), col, ai, 'black')
        else:
            c.set_source_rgba(*col, ai); c.rectangle(-60, -14, 120, 28); c.fill()
        c.restore()

def cycle_icon(c, x, y, r, T, a, col=GOLD):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(T * 1.6)
    for k in range(2):
        c.save(); c.rotate(k * math.pi)
        c.set_source_rgba(*col, a); c.set_line_width(26); c.arc(0, 0, r, .2, math.pi - .5); c.stroke()
        ex, ey = r * math.cos(math.pi - .5), r * math.sin(math.pi - .5)
        c.move_to(ex - 40, ey - 10); c.line_to(ex + 30, ey - 40); c.line_to(ex + 10, ey + 40); c.close_path(); c.fill()
        c.restore()
    c.restore()

def badge(c, a):
    pill(c, 'AP BIO · UNIT 4', W / 2, 272, 24, TEAL, INK, a)

def header(c, s1, s2, u, k1=None, col1=GOLD, col2=CREAM, y1=400, y2=480, size1=96, size2=48):
    k1 = seg(u, 0, .3) if k1 is None else k1
    if s1: text(c, s1, W / 2, y1, fit(c, s1, size1, 920), col1, k1, outline=12, sc=.7 + .3 * back(k1))
    if s2: text(c, s2, W / 2, y2, fit(c, s2, size2, 920), col2, k1, 'black', outline=10)

# ---------------------------------------------------------------- scenes
def hot_scene(c, u, T, heat, sweat, cool, a=1., cross=0., **kw):
    sun(c, 210 - 30 * cross, 680, 70, a, T, cool)
    cloud(c, lerp(-200, 260, ease(cool)), 640, 1.0, a * clamp(cool * 2))
    if heat > .55 and cool < .5: heatwaves(c, 520, 900, T, a * clamp((heat - .55) * 4) * (1 - cool * 2), 4)
    thermo(c, 880, 790, 270, heat, a, .45)
    skin(c, 950, T, sweat, a, cross, **kw)

def sc_moment(c, u, D, b, T):
    tc, ts = wt(b, 'cool'), wt(b, 'stops')
    k1 = back(seg(u, -.3, .3))
    text(c, 'WHY DOES', W / 2, 400, 72, CREAM, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    text(c, 'SWEAT STOP?', W / 2, 485, 72, GOLD, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    kp = seg(u, 1.4, 1.8)
    pill(c, 'NEGATIVE FEEDBACK', W / 2, 570, 48, TEAL, INK, kp, .7 + .3 * back(kp))
    cool = ease(seg(u, tc - .2, tc + .6))
    heat = lerp(.45, .82, ease(seg(u, 0, 1.0))) - .37 * cool
    sweat = ease(seg(u, .35, 1.3)) * (1 - ease(seg(u, ts - .3, ts + .4)))
    hot_scene(c, u, T, heat, sweat, cool)

def sc_why(c, u, D, b, T):
    ts, tu = wt(b, 'senses'), wt(b, 'undoes')
    k = seg(u, 0, .3)
    kx = ease(seg(u, .1, .8))
    ks = seg(u, ts - .3, ts + .5); ku = seg(u, tu - .3, tu + .5)
    text(c, 'SENSE IT', W / 2 - 220, 420, 72, TEAL, ks, outline=12, sc=.7 + .3 * back(ks))
    text(c, 'UNDO IT', W / 2 + 230, 420, 72, GOLD, ku, outline=12, sc=.7 + .3 * back(ku))
    heat = .82 - .3 * ease(seg(u, tu, tu + 1.2))
    sun(c, 150, 600, 50, 1 - kx, T)
    thermo(c, 930, 690, 260, heat, 1, .45, 0, False)
    skin(c, 900, T, .9, 1, kx, ks, ku, (u - ts) / .9 if ts <= u < ts + .9 else -1)
    brain(c, 540, 640, .85, kx, ks)
    arrow(c, 410, 880, 480, 760, TEAL, ks, 12, 28)
    arrow(c, 610, 760, 690, 880, GOLD, ku, 12, 28)

def sc_bridge(c, u, D, b, T):
    tn = wt(b, 'negative')
    k = seg(u, 0, .3); kn = back(seg(u, tn - .25, tn + .25), 1.6)
    text(c, 'SO HOW DOES', W / 2, 430, 72, CREAM, k, outline=12)
    c.save(); c.translate(W / 2, 640); c.scale(.72 + .28 * kn, .72 + .28 * kn)
    card(c, -470, -140, 940, 280, clamp(kn * 1.5), CARD, GOLD)
    text(c, 'NEGATIVE', 0, -20, 96, GOLD, clamp(kn * 2), 'black')
    text(c, 'FEEDBACK', 0, 90, 96, GOLD, clamp(kn * 2), 'black')
    c.restore()
    text(c, 'WORK?', W / 2, 890, 96, CREAM, seg(u, tn + .2, tn + .5), outline=12)
    cycle_icon(c, W / 2, 1080, 80, T, seg(u, tn, tn + .4), TEAL)
    for i in range(12):
        ang = i * 2 * math.pi / 12 + T * .4
        spark(c, W / 2 + 470 * math.cos(ang), 640 + 300 * math.sin(ang), 10, (GOLD, TEAL, COR)[i % 3], .8 * seg(u, tn, tn + .5) * (.5 + .5 * math.sin(T * 5 + i)))

def sc_big(c, u, D, b, T):
    ts = wt(b, 'set')
    header(c, 'NEGATIVE FEEDBACK', 'NEAR A SET POINT', u, None, GOLD, CREAM, 380, 450, 72)
    kn = [seg(u, .1 + i * .35, .45 + i * .35) for i in range(4)]
    lvl = .45 + .12 * math.sin(T * 1.8) * math.exp(-max(0, u - ts) * .8)
    loop(c, T, 1., -1, 0, seg(u, 1.2, 1.6), True, lvl, kn)
    kt = seg(u, ts - .2, ts + .3)
    pill(c, 'TODAY: THE WHOLE LOOP', W / 2, 1185, 48, GOLD, INK, kt, .7 + .3 * back(kt))

def sc_myth(c, u, D, b, T):
    tb, tr = wt(b, 'bad'), wt(b, 'reverse')
    k = seg(u, 0, .3)
    kb = seg(u, tb - .3, tb + .1); kr = seg(u, tr - .3, tr + .2)
    sx = shake(u, tb + .1, .5, 12)
    text(c, 'NEGATIVE', W / 2, 400, 96, CREAM, k, outline=12)
    kg = 1 - seg(u, tr - .7, tr - .4)
    kr = seg(u, tr - .4, tr - .1)
    text(c, '= BAD?', W / 2 + sx, 510, 72, RED, kb * kg, outline=12, sc=.7 + .3 * back(kb))
    xmark(c, W / 2 + 240 + sx, 490, .5 * max(back(seg(u, tb + .1, tb + .4)), .01), seg(u, tb + .1, tb + .3) * kg)
    text(c, '= REVERSE THE CHANGE', W / 2, 510, fit(c, '= REVERSE THE CHANGE', 72, 940), GOLD, kr, outline=12, sc=.7 + .3 * back(kr))
    card(c, 120, 640, 840, 480, k, CARD, SOFT)
    text(c, 'BODY TEMP', 180, 700, 24, SOFT, k, 'black', align='left')
    text(c, 'SET POINT', 920, 860, 24, GOLD, k, 'black', align='right')
    graph(c, 170, 880, 760, 340, 'neg', .12 + .88 * ease(seg(u, tr - .6, D - .2)), k, TEAL)

def sc_hook2(c, u, D, b, T):
    te, tp = wt(b, 'exam'), wt(b, 'parts')
    ke = seg(u, te - .3, te)
    pill(c, 'ON THE AP BIO EXAM', W / 2, 390, 48, GOLD, INK, ke, .6 + .4 * back(ke))
    kh = seg(u, tp - .6, tp - .1)
    text(c, "THE LOOP'S PARTS", W / 2, 490, fit(c, "THE LOOP'S PARTS", 72, 940), CREAM, kh, outline=12, sc=.7 + .3 * back(kh))
    z = .9 + .08 * ease(seg(u, 0, D))
    c.save(); c.translate(540, 800); c.scale(z, z); c.translate(-540, -760)
    loop(c, T, 1., -1, 1., .6, True, .7)
    c.restore()
    for i, ((x, y), _, col) in enumerate(NODES):
        spark(c, x + 120, 40 + y - 50, 10, GOLD, seg(u, tp - .2, tp + .2) * (.5 + .5 * math.sin(T * 7 + i)))

def part_head(c, u, b, n, name, sub, col):
    k = seg(u, 0, .3)
    pill(c, f'PART {n}', 170, 330, 24, col, INK, k)
    header(c, name, sub, u, None, col, CREAM, 420, 495, 96)
    # mini loop tracker under the header: which part we are on
    for i in range(3):
        on = (i + 1 == n)
        x = 870 + (i - 1) * 46
        c.set_source_rgba(*(GOLD if on else DIM), k); c.rectangle(x - 16, 314, 32, 32); c.fill()

def sc_sensor(c, u, D, b, T):
    ts, th = wt(b, 'skin'), wt(b, 'heat')
    part_head(c, u, b, 1, 'SENSOR', 'NERVE ENDINGS IN SKIN', TEAL)
    kh = seg(u, ts - .3, ts + .2)
    heatwaves(c, 380, 760, T, 1, 3)
    sun(c, 180, 620, 46, 1, T)
    skin(c, 820, T, .3, 1, 1, kh, 0, ((u - th) % 1.0) if u >= th else -1)
    kl = seg(u, th - .2, th + .2)
    pill(c, 'DETECTS HEAT', 700, 700, 48, TEAL, INK, kl, .7 + .3 * back(kl))
    arrow(c, 560, 700, 430, 820, TEAL, kl, 10, 24)

def sc_control(c, u, D, b, T):
    th, ts = wt(b, 'hypothalamus'), wt(b, 'set')
    part_head(c, u, b, 2, 'CONTROL CENTER', 'HYPOTHALAMUS (BRAIN)', GOLD)
    kh = seg(u, th - .3, th + .3)
    brain(c, 330, 800, 1.15 * (.85 + .15 * back(seg(u, 0, .5))), 1, kh)
    pill(c, 'HYPOTHALAMUS', 330, 1010, 24, GOLD, INK, kh)
    ks = seg(u, ts - .4, ts + .2)
    # comparator: thermometer now vs the set point
    thermo(c, 760, 800, 360, .8, 1, .45, ks)
    kt = seg(u, ts + .1, ts + .5)
    pill(c, 'TOO HOT!', 760, 1110, 48, RED, CREAM, kt, .7 + .3 * back(kt))
    arrow(c, 480, 800, 680, 800, GOLD, ks, 10, 24)

def sc_effector(c, u, D, b, T):
    tr, tc = wt(b, 'release'), wt(b, 'cool')
    part_head(c, u, b, 3, 'EFFECTOR', 'SWEAT GLANDS', PERI)
    kg = seg(u, .2, .7)
    sweat = ease(seg(u, tr - .2, tr + .8)); ev = seg(u, tc - .3, tc + .3)
    skin(c, 820, T, sweat, 1, 1, 0, kg, -1, ev)
    thermo(c, 900, 640, 200, .8 - .3 * ease(seg(u, tc - .2, D)), 1, .45, 0, False)
    kl = seg(u, tc - .2, tc + .2)
    pill(c, 'SWEAT COOLS YOU', 460, 660, 48, PERI, INK, kl, .7 + .3 * back(kl))

def sc_off(c, u, D, b, T):
    tf, to = wt(b, 'fades'), wt(b, 'off')
    k = seg(u, 0, .3)
    ko = seg(u, to - .3, to + .2)
    text(c, 'AS YOU COOL', W / 2, 400, 72, CREAM, k, outline=12)
    lvl = .62 - .17 * ease(seg(u, 0, to))
    fade = 1 - .75 * ease(seg(u, tf - .3, to + .2))
    loop(c, T, 1., -1, 0, fade, True, lvl, None, 1, fade)
    pill(c, 'LOOP OFF', W / 2, 1180, 48, GRAY, CREAM, ko, .7 + .3 * back(ko))
    check(c, W / 2 + 230, 1180, .5, seg(u, to, to + .3))

def sc_positive(c, u, D, b, T):
    to, tc = wt(b, 'opposite'), wt(b, 'contractions')
    header(c, 'POSITIVE FEEDBACK', None, u, None, COR, CREAM, 400, 0, 72)
    ka = seg(u, to - .3, to + .2)
    text(c, 'AMPLIFIES THE CHANGE', W / 2, 480, fit(c, 'AMPLIFIES THE CHANGE', 48, 920), CREAM, ka, 'black', outline=10)
    card(c, 120, 560, 840, 420, 1, CARD, SOFT)
    graph(c, 170, 780, 760, 340, 'pos', .1 + .9 * ease(seg(u, .2, tc + .6)), 1, COR)
    for i in range(3):
        kk = seg(u, tc - .2 + i * .25, tc + .1 + i * .25)
        arrow(c, 860 - i * 90, 760 - i * 60, 900 - i * 90, 680 - i * 60, COR, kk, 10, 24)
    kc = seg(u, tc - .3, tc + .2)
    text(c, 'CHILDBIRTH:', W / 2, 1060, 48, GOLD, kc, 'black', outline=10)
    text(c, 'CONTRACTIONS BUILD', W / 2, 1125, fit(c, 'CONTRACTIONS BUILD', 48, 920), CREAM, kc, 'black', outline=10)

def rule_rows(c, u, T, kn, kp, y0=470, gap=300):
    text(c, 'NEGATIVE', 160, y0, 48, TEAL, kn, 'black', align='left')
    text(c, '= REVERSES', 160, y0 + 60, 48, CREAM, kn, 'black', align='left')
    graph(c, 600, y0 + 30, 320, 180, 'neg', ease(kn), kn, TEAL)
    text(c, 'POSITIVE', 160, y0 + gap, 48, COR, kp, 'black', align='left')
    text(c, '= AMPLIFIES', 160, y0 + gap + 60, 48, CREAM, kp, 'black', align='left')
    graph(c, 600, y0 + gap + 30, 320, 180, 'pos', ease(kp), kp, COR)

def sc_rule(c, u, D, b, T):
    tr, ta = wt(b, 'reverses'), wt(b, 'amplifies')
    k = back(seg(u, 0, .45), 1.4)
    card(c, 80, 360, 920, 780, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'AP BIO RULE', W / 2, 360, 48, GOLD, INK, clamp(k * 1.5))
    rule_rows(c, u, T, seg(u, tr - .5, tr + .4), seg(u, ta - .5, ta + .4), 520, 320)

def sc_callback(c, u, D, b, T):
    tw2, ts = wt(b, 'why'), wt(b, 'stops')
    kw = seg(u, tw2 - .3, tw2 + .1); ks = seg(u, ts - .3, ts + .2)
    text(c, "THAT'S WHY", W / 2, 400, 72, CREAM, kw, outline=12, sc=.7 + .3 * back(kw))
    text(c, 'YOUR SWEAT STOPS', W / 2, 500, fit(c, 'YOUR SWEAT STOPS', 72, 940), GOLD, ks, outline=12, sc=.7 + .3 * back(ks))
    hot_scene(c, u, T, .45, .6 * (1 - ease(seg(u, 0, ts + .3))), 1.)
    check(c, 880, 980, .55, seg(u, ts, ts + .3))
    for i in range(8):
        ang = i * .8 + T; spark(c, 540 + 330 * math.cos(ang), 760 + 60 * math.sin(ang), 8, GOLD, ks * .7 * (.5 + .5 * math.sin(T * 6 + i)))

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) with a small labelled diagram, above the spoken SAVE CTA; Practice Hub line under it. Still after ~1.2 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    TT = b['t0'] + min(u, 1.2)
    c.save(); c.translate(W / 2, 600); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -600)
    card(c, 100, 330, 880, 560, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 330, 36, GOLD, INK, a)
    text(c, 'NEGATIVE FEEDBACK', W / 2, 440, fit(c, 'NEGATIVE FEEDBACK', 72, 820), GOLD, a, 'black')
    text(c, 'REVERSES A CHANGE', W / 2, 505, fit(c, 'REVERSES A CHANGE', 48, 820), CREAM, a, 'black')
    graph(c, 160, 660, 360, 200, 'neg', 1., a, TEAL)
    text(c, 'BACK TO', 760, 630, 48, TEAL, a, 'black'); text(c, 'SET POINT', 760, 690, 48, GOLD, a, 'black')
    text(c, 'POSITIVE FEEDBACK', W / 2, 830, fit(c, 'POSITIVE FEEDBACK', 48, 820), COR, a, 'black')
    text(c, 'AMPLIFIES IT', W / 2, 870, 24, CREAM, a, 'black')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'SAVE THIS', W / 2, 1010, 96, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    s2 = 'FOR YOUR NEXT BIO EXAM'
    text(c, s2, W / 2, 1085, fit(c, s2, 48, 900), GOLD, seg(u, .3, .6), 'black')
    kh = seg(u, .55, .9)
    text(c, '10 FREE BIOLOGY', W / 2, 1180, 48, SOFT, kh, 'black')
    text(c, 'QUESTIONS', W / 2, 1240, 48, SOFT, kh, 'black')
    lw = tw(c, 'LINK IN BIO', 48) + 115; x1 = W / 2 - lw / 2
    arrow_r(c, x1, x1 + 90, 1285, SOFT, kh, 8)
    text(c, 'LINK IN BIO', x1 + 115, 1302, 48, SOFT, kh, 'black', align='left')

SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'myth': sc_myth, 'hook2': sc_hook2,
          'sensor': sc_sensor, 'control': sc_control, 'effector': sc_effector, 'off': sc_off, 'positive': sc_positive,
          'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .1, 'why': .15, 'bridge': .4, 'big': .3, 'myth': .3, 'hook2': .15, 'sensor': .25, 'control': .15,
         'effector': .2, 'off': .2, 'positive': .2, 'rule': .45, 'callback': .3, 'cta': 1.9}
NOCAP = {'bridge', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': COR, 'why': TEAL, 'bridge': GOLD, 'big': GOLD, 'myth': COR, 'hook2': COR, 'sensor': TEAL, 'control': GOLD,
        'effector': PERI, 'off': TEAL, 'positive': COR, 'rule': GOLD, 'callback': TEAL, 'cta': TEAL}
REHOOK = {k: 0.0 for k in SCENES if k != 'moment'}

def strip_state(bid, u, b): return None

EMPH = {'sweat', 'stops', 'heat', 'undoes', 'negative', 'feedback', 'set', 'bad', 'reverse', 'exam', 'parts', 'sensor', 'skin',
        'control', 'hypothalamus', 'effector', 'cool', 'fades', 'off', 'positive', 'opposite', 'childbirth', 'reverses', 'amplifies', 'save'}
# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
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
