"""Episode 016 — Why astronauts float: orbit is free fall (format B, misconception-first). 8-BIT THURSDAY look (feed-videos/animated/8bit-style.md):
Silkscreen pixel font, drawn on a W/3 x H/3 surface with anti-aliasing off, fixed 26-colour Good Grade palette, x3 nearest-neighbour upscale.
Plain pixel Earth, Moon, station and floating balls (no people, no faces, no names). Base helpers from ep011.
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
LAND, LAND_D = (0.51, 0.90, 0.55), (0.24, 0.59, 0.31)
def earth(c, x, y, r, T, a=1., hl=0.):
    if a <= .01: return
    c.save()
    c.set_source_rgba(*SOFT, .35 * a); c.arc(x, y, r + 14, 0, 2 * math.pi); c.fill()          # atmosphere
    c.set_source_rgba(*OCEAN_DD, a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*OCEAN_D, a); c.arc(x - r * .06, y - r * .06, r * .93, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*OCEAN, a); c.arc(x - r * .2, y - r * .22, r * .7, 0, 2 * math.pi); c.fill()
    c.arc(x, y, r * .97, 0, 2 * math.pi); c.clip()
    blobs = ((-.35, -.25, .28), (.25, .1, .33), (-.05, .5, .22), (.55, -.45, .18), (-.6, .3, .16))
    if r > 300:   # big ground view: more, smaller landmasses
        blobs = ((-.7, -.72, .07), (-.42, -.86, .05), (-.1, -.93, .06), (.22, -.9, .045), (.5, -.78, .07), (.78, -.55, .05),
                 (-.85, -.4, .06), (-.25, -.7, .04), (.05, -.78, .05), (.35, -.66, .06), (.65, -.4, .05), (-.55, -.55, .05))
    for k, (ox, oy, rr) in enumerate(blobs):
        xx = x + (((ox + T * .02 + 1.2) % 2.4) - 1.2) * r; yy = y + oy * r
        c.set_source_rgba(*LAND_D, a); c.arc(xx + 6, yy + 6, rr * r, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(*LAND, a); c.arc(xx, yy, rr * r * .9, 0, 2 * math.pi); c.fill()
    c.reset_clip()
    c.set_source_rgba(1, 1, 1, .45 * a); c.set_line_width(max(6, r * .04)); c.arc(x, y, r * .86, math.pi * 1.1, math.pi * 1.4); c.stroke()
    if hl > 0:
        c.set_source_rgba(*GOLD, a * hl); c.set_line_width(10); c.arc(x, y, r + 24, 0, 2 * math.pi); c.stroke()
    c.restore()

def moon(c, x, y, r, a=1., hl=0.):
    if a <= .01: return
    if hl > 0: c.set_source_rgba(*GOLD, a * hl); c.set_line_width(8); c.arc(x, y, r + 16, 0, 2 * math.pi); c.stroke()
    c.set_source_rgba(0.29, 0.38, 0.59, a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(0.59, 0.67, 0.86, a); c.arc(x - r * .08, y - r * .08, r * .88, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(0.77, 0.81, 0.93, a); c.arc(x - r * .25, y - r * .25, r * .55, 0, 2 * math.pi); c.fill()
    for ox, oy, rr in ((.3, .2, .2), (-.3, .35, .14), (.1, -.4, .12)):
        c.set_source_rgba(0.43, 0.52, 0.75, a); c.arc(x + ox * r, y + oy * r, rr * r, 0, 2 * math.pi); c.fill()

def station(c, x, y, s, ang=0., a=1., hl=0.):
    """plain pixel space station: a module with a window and two solar-panel wings (no people drawn)"""
    if a <= .01 or s <= .01: return
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if hl > 0:
        c.set_source_rgba(*GOLD, a * hl); c.set_line_width(10); c.arc(0, 0, 150, 0, 2 * math.pi); c.stroke()
    c.set_source_rgba(*GRAY, a); c.rectangle(-150, -6, 300, 12); c.fill()                     # truss
    for sx in (-1, 1):
        x0 = sx * 80 + (0 if sx > 0 else -62)
        for row in (-1, 1):
            y0 = -64 if row < 0 else 10
            c.set_source_rgba(0.13, 0.18, 0.33, a); c.rectangle(x0 - 4 + sx * 4, y0 - 4, 70, 62); c.fill()
            c.set_source_rgba(0.38, 0.47, 0.86, a); c.rectangle(x0 + sx * 4, y0, 62, 54); c.fill()
            c.set_source_rgba(0.59, 0.69, 1.0, a); c.rectangle(x0 + sx * 4, y0, 62, 20); c.fill()
            c.set_source_rgba(0.13, 0.18, 0.33, a)
            for gx in (20, 40): c.rectangle(x0 + sx * 4 + gx, y0, 3, 54); c.fill()
    rrect(c, -64, -34, 128, 68, 20); c.set_source_rgba(0.43, 0.52, 0.65, a); c.fill()           # module
    rrect(c, -60, -30, 120, 40, 16); c.set_source_rgba(0.94, 0.92, 0.85, a); c.fill()
    c.set_source_rgba(1, 1, 1, .7 * a); c.rectangle(-44, -24, 40, 6); c.fill()
    c.set_source_rgba(0.13, 0.18, 0.33, a); c.arc(26, -4, 14, 0, 2 * math.pi); c.fill()          # window
    c.set_source_rgba(*TEAL, a); c.arc(24, -6, 8, 0, 2 * math.pi); c.fill()
    c.restore()

def ball(c, x, y, r, a=1., col=COR, mid=COR_M, dk=COR_D):
    if a <= .01 or r <= 1: return
    c.set_source_rgba(*dk, a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*mid, a); c.arc(x - r * .08, y - r * .08, r * .88, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*col, a); c.arc(x - r * .25, y - r * .25, r * .55, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 1, 1, .7 * a); c.rectangle(x - r * .5, y - r * .55, r * .3, r * .18); c.fill()

def cabin(c, x0, y0, w, h, a=1.):
    """cutaway of the station's inside: wall, window, floor"""
    if a <= .01: return
    card(c, x0, y0, w, h, a, (0.19, 0.27, 0.44), (0.59, 0.67, 0.86), r=36)
    c.set_source_rgba(0.13, 0.18, 0.33, a); rrect(c, x0 + w - 170, y0 + 50, 110, 110, 55); c.fill()
    c.set_source_rgba(0.06, 0.07, 0.10, a); rrect(c, x0 + w - 160, y0 + 60, 90, 90, 45); c.fill()
    for i in range(5): spark(c, x0 + w - 140 + (i * 23) % 60, y0 + 85 + (i * 37) % 50, 3, SOFT, a)
    c.set_source_rgba(0.43, 0.52, 0.65, a); c.rectangle(x0 + 24, y0 + h - 60, w - 48, 16); c.fill()   # floor
    c.set_source_rgba(0.29, 0.38, 0.59, a); c.rectangle(x0 + 24, y0 + h - 44, w - 48, 20); c.fill()
    for i in range(4):
        c.set_source_rgba(0.29, 0.38, 0.59, a); c.rectangle(x0 + 40 + i * (w - 120) / 3, y0 + 40, 60, 10); c.fill()

def speed_lines(c, x, y, w, h, T, a=1., vertical=True):
    if a <= .01: return
    for j in range(7):
        ph = (T * 2.2 + j * .37) % 1
        if vertical:
            xx = x + (j - 3) * w / 7; yy = y - h / 2 + (1 - ph) * h
            c.set_source_rgba(*SOFT, a * .5 * math.sin(math.pi * ph)); c.rectangle(xx, yy, 6, 60); c.fill()
        else:
            yy = y + (j - 3) * h / 7; xx = x + w / 2 - ph * w
            c.set_source_rgba(*SOFT, a * .5 * math.sin(math.pi * ph)); c.rectangle(xx, yy, 70, 6); c.fill()

def ring(c, x, y, r, col, a=1., dashed=True, w=6):
    if a <= .01: return
    c.set_source_rgba(*col, a); c.set_line_width(w)
    if dashed:
        n = int(2 * math.pi * r / 34)
        for i in range(n):
            t0 = i * 2 * math.pi / n; c.new_path(); c.arc(x, y, r, t0, t0 + math.pi / n); c.stroke()
    else:
        c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); c.stroke()

def badge(c, a):
    pill(c, 'AP PHYSICS 1 · UNIT 2', W / 2, 272, 24, TEAL, INK, a)

# ---------------------------------------------------------------- scenes
EX, EY = 540, 790     # big-picture Earth

def orbit_map(c, u, T, a=1., hl_station=0., hl_moon=0., arrows=0., soff=0.):
    earth(c, EX, EY, 130, T, a)
    ring(c, EX, EY, 200, GOLD if hl_station > .5 else SOFT, a * .8)
    ring(c, EX, EY, 320, GOLD if hl_moon > .5 else DIM, a * .7)
    sa = -2.2 + soff + T * .55; ma = -.6 + T * .08
    sx, sy = EX + 200 * math.cos(sa), EY + 200 * math.sin(sa)
    mx, my = EX + 320 * math.cos(ma), EY + 320 * math.sin(ma)
    moon(c, mx, my, 44, a, hl_moon)
    station(c, sx, sy, .38, sa + math.pi / 2, a, hl_station)
    if arrows > 0:
        for px, py, r in ((sx, sy, 200), (mx, my, 320)):
            ux, uy = (EX - px) / r, (EY - py) / r
            arrow(c, px + ux * 50, py + uy * 50, px + ux * (50 + 80 * arrows), py + uy * (50 + 80 * arrows), COR, a * arrows, 10, 24)
    return (sx, sy), (mx, my)

def sc_hook(c, u, D, b, T):
    tg, tf = wt(b, 'gone'), wt(b, 'falling')
    k1 = back(seg(u, -.3, .3)); k2 = back(seg(u, -.15, .45))
    text(c, 'WHY ASTRONAUTS', W / 2, 420, fit(c, 'WHY ASTRONAUTS', 84, 960), CREAM, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    text(c, 'FLOAT', W / 2, 545, 132, GOLD, clamp(k2 * 2), outline=14, sc=.7 + .3 * k2)
    kf = seg(u, tf - .2, tf + .3)
    dy = 60 * ease(seg(u, tf - .1, D))
    cabin(c, 200, 640 + dy, 680, 400, 1)
    by = 800 + dy + 18 * math.sin(T * 2.2)
    ball(c, 470, by, 56); ball(c, 640, by + 50 + 12 * math.sin(T * 1.7 + 1), 34, 1, TEAL, TEAL_M, TEAL_D)
    speed_lines(c, 540, 850, 900, 520, T, kf)
    kg = seg(u, tg - .3, tg)
    sx = shake(u, tg + .3, .5, 12)
    pill(c, 'NO GRAVITY?', W / 2 + sx, 1120, 48, CARD, CREAM, kg * (1 - kf), .7 + .3 * back(kg))
    xmark(c, W / 2 + 230 + sx, 1120, .7 * max(back(seg(u, tg + .2, tg + .5)), .01), seg(u, tg + .2, tg + .4) * (1 - kf))
    text(c, "THEY'RE FALLING", W / 2, 1150, fit(c, "THEY'RE FALLING", 84, 960), GOLD, kf, outline=12, sc=.7 + .3 * back(kf))

def sc_big(c, u, D, b, T):
    to, tf = wt(b, 'orbit'), wt(b, 'falling')
    ko = seg(u, to - .3, to + .1)
    text(c, 'GRAVITY HOLDS', W / 2, 390, 48, CREAM, ko, 'black', outline=10)
    text(c, 'EVERY ORBIT', W / 2, 455, 72, GOLD, ko, outline=12, sc=.7 + .3 * back(ko))
    k = back(seg(u, 0, .5))
    c.save(); c.translate(EX, EY); c.scale(max(k, .01), max(k, .01)); c.translate(-EX, -EY)
    hl = seg(u, tf - .6, tf - .2)
    (sx, sy), (mx, my) = orbit_map(c, u, T, clamp(k * 2), hl, 0, seg(u, .6, 1.2))
    c.restore()
    text(c, 'MOON', mx, my + 90, 36, SOFT, seg(u, .8, 1.2), 'black', outline=8)
    pill(c, 'TODAY: THE STATION', W / 2, 1100, 36, GOLD, INK, hl, .7 + .3 * back(hl))
    kf = seg(u, tf - .3, tf + .1)
    pill(c, 'ORBIT = FALLING AROUND EARTH', W / 2, 1172, 36, CREAM, INK, kf, .7 + .3 * back(kf))

def sc_answer(c, u, D, b, T):
    tn, tf = wt(b, 'ninety'), wt(b, 'fall')
    k = seg(u, 0, .3)
    kn = seg(u, tn - .4, tn + .4)
    hide = seg(u, tf - .9, tf - .5)
    a1 = k * (1 - hide)
    text(c, 'GRAVITY STRENGTH', W / 2, 400, 72, CREAM, a1, outline=12)
    for i, (lab, val, col) in enumerate((('EARTH\'S SURFACE', 1., SOFT), ('AT THE STATION', .88, GOLD))):
        y = 520 + i * 200
        text(c, lab, 140, y, 48, col, a1, 'black', align='left')
        rrect(c, 140, y + 30, 800, 70, 12); c.set_source_rgba(0.13, 0.18, 0.33, a1); c.fill()
        fill = val * (ease(seg(u, .1, .7)) if i == 0 else ease(kn))
        rrect(c, 148, y + 38, 784 * fill, 54, 8); c.set_source_rgba(*(TEAL if i == 0 else GOLD), a1); c.fill()
    text(c, '100%', 930, 520, 48, SOFT, a1 * seg(u, .5, .8), 'black', align='right')
    text(c, '~90%', 930, 720, 48, GOLD, a1 * kn, 'black', align='right', sc=.8 + .2 * back(kn))
    pill(c, 'STILL ON', W / 2, 960, 48, GREEN_OK, INK, a1 * seg(u, tn + .3, tn + .7), .7 + .3 * back(seg(u, tn + .3, tn + .7)))
    # second sentence: crew and station fall together
    a2 = seg(u, tf - .7, tf - .3)
    if a2 > 0:
        kd = ease(seg(u, tf - .3, D)); dy = 90 * kd
        text(c, 'FALL TOGETHER', W / 2, 420, fit(c, 'FALL TOGETHER', 96, 960), GOLD, a2, outline=12, sc=.7 + .3 * back(a2))
        cabin(c, 220, 540 + dy, 640, 380, a2)
        ball(c, 500, 700 + dy + 12 * math.sin(T * 2.2), 52, a2)
        speed_lines(c, 540, 730, 860, 500, T, a2 * kd)
        arrow(c, 170, 620, 170, 820, COR, a2 * kd, 12, 28); arrow(c, 910, 620, 910, 820, COR, a2 * kd, 12, 28)
        text(c, 'SAME FALL', W / 2, 1050 + dy * .3, 48, COR, a2 * kd, 'black', outline=8)

def ground(c, T, cy=1760, r=760, a=1., hl=0.):
    earth(c, W / 2, cy, r, T * .2, a)
    if hl > 0:
        c.set_source_rgba(*GOLD, a * hl); c.set_line_width(14); c.new_path(); c.arc(W / 2, cy, r + 26, math.pi * 1.15, math.pi * 1.85); c.stroke()

def sc_hook2(c, u, D, b, T):
    te, tg = wt(b, 'exam'), wt(b, 'ground')
    ground(c, T)
    ke = seg(u, te - .3, te)
    pill(c, 'ON THE AP PHYSICS EXAM', W / 2, 400, 36, GOLD, INK, ke, .6 + .4 * back(ke))
    kh = seg(u, tg - 1.0, tg - .5)
    text(c, "WHY DON'T THEY", W / 2, 540, fit(c, "WHY DON'T THEY", 84, 960), CREAM, kh, outline=12, sc=.7 + .3 * back(kh))
    text(c, 'HIT THE GROUND?', W / 2, 640, fit(c, 'HIT THE GROUND?', 96, 960), GOLD, kh, outline=14, sc=.7 + .3 * back(kh))
    station(c, W / 2, 830 + 10 * math.sin(T * 2), .8, .05 * math.sin(T), 1)
    kq = seg(u, tg - .2, tg + .2)
    text(c, '?', W / 2 + 200, 800, 120, GOLD, kq, outline=12, sc=.6 + .4 * back(kq))

def sc_sideways(c, u, D, b, T):
    ts, tf = wt(b, 'sideways'), wt(b, 'five')
    ground(c, T)
    ks = seg(u, ts - .3, ts + .1)
    text(c, 'SIDEWAYS SPEED', W / 2, 410, fit(c, 'SIDEWAYS SPEED', 96, 960), GOLD, ks, outline=12, sc=.7 + .3 * back(ks))
    x = lerp(260, 600, ease(seg(u, 0, D)))
    speed_lines(c, x - 300, 820, 420, 200, T * 2.5, ks, vertical=False)
    station(c, x, 820, .7, 0, 1)
    ka = seg(u, ts - .1, ts + .4)
    arrow(c, x + 120, 820, x + 120 + 260 * ease(ka), 820, GOLD, ka, 16, 36)
    kf = seg(u, tf - .3, tf + .1)
    pill(c, '~5 MILES EVERY SECOND', W / 2, 1000, 36, GOLD, INK, kf, .7 + .3 * back(kf))

CY2, CR2, OR2 = 1560, 600, 780
def sc_curve(c, u, D, b, T):
    tf, tc = wt(b, 'falls'), wt(b, 'curves')
    kc = seg(u, tc - .3, tc + .2)
    ground(c, T, CY2, CR2, 1, kc)
    k = seg(u, 0, .3)
    text(c, 'IT FALLS...', W / 2, 400, 72, COR, seg(u, tf - .3, tf), outline=12)
    text(c, 'THE GROUND CURVES AWAY', W / 2, 470, fit(c, 'THE GROUND CURVES AWAY', 48, 960), GOLD, kc, 'black', outline=10)
    # orbit path (curved) + dashed straight path it would take with no gravity
    a0 = math.pi * 1.25; a1 = math.pi * 1.75
    ring(c, W / 2, CY2, OR2, SOFT, k * .7)
    ang = lerp(a0, a1 - .2, ease(seg(u, 0, D)))
    sx, sy = W / 2 + OR2 * math.cos(ang), CY2 + OR2 * math.sin(ang)
    tx, ty = -math.sin(ang), math.cos(ang)
    c.set_source_rgba(*DIM, .8 * k)
    for i in range(1, 8):
        c.rectangle(sx - tx * i * 50 - 5, sy - ty * i * 50 - 5, 18, 10); c.fill()
    station(c, sx, sy, .5, ang + math.pi / 2, 1)
    kg = seg(u, tf - .3, tf + .1)
    ux, uy = (W / 2 - sx) / OR2, (CY2 - sy) / OR2
    arrow(c, sx + ux * 70, sy + uy * 70, sx + ux * 230, sy + uy * 230, COR, kg, 14, 32)
    text(c, 'GRAVITY', sx + ux * 150 + 140, sy + uy * 150 + 10, 36, COR, kg, 'black', outline=8)

def sc_together(c, u, D, b, T):
    ti, tfl = wt(b, 'inside'), wt(b, 'floor')
    k = seg(u, 0, .3)
    text(c, 'EVERYTHING FALLS', W / 2, 400, fit(c, 'EVERYTHING FALLS', 84, 960), CREAM, k, outline=12)
    text(c, 'TOGETHER', W / 2, 490, 96, GOLD, seg(u, ti - .2, ti + .2), outline=12, sc=.7 + .3 * back(seg(u, ti - .2, ti + .2)))
    cabin(c, 170, 560, 740, 480, 1)
    by = 740 + 14 * math.sin(T * 2.2)
    ball(c, 380, by, 56)
    ball(c, 560, by + 60 + 10 * math.sin(T * 1.7), 34, 1, TEAL, TEAL_M, TEAL_D)
    for x in (130, 950):
        arrow(c, x, 640, x, 860, COR, seg(u, ti - .1, ti + .3), 12, 28)
    # bathroom scale on the floor, reads 0
    kf = seg(u, tfl - .3, tfl + .1)
    rrect(c, 640, 930, 200, 50, 12); c.set_source_rgb(0.77, 0.81, 0.93); c.fill()
    rrect(c, 700, 940, 80, 30, 6); c.set_source_rgb(0.06, 0.07, 0.10); c.fill()
    text(c, '0', 740, 966, 24, GREEN_OK, 1, 'black')
    pill(c, 'SCALE READS 0', W / 2, 1150, 48, GREEN_OK, INK, kf, .7 + .3 * back(kf))

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 700); c.scale(.72 + .18 * k, .72 + .18 * k)
    card(c, -490, -250, 980, 500, clamp(k * 1.5), CARD, GOLD)
    text(c, "THAT'S", 0, -120, 48, SOFT, clamp(k * 2), 'black')
    text(c, 'APPARENT', 0, 10, 120, GOLD, clamp(k * 2), 'black')
    text(c, 'WEIGHTLESSNESS', 0, 150, fit(c, 'WEIGHTLESSNESS', 120, 920), GOLD, clamp(k * 2), 'black')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 560
        a = .9 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .9, 700 + math.sin(ang) * rr * .6, 10, (GOLD, COR, TEAL)[i % 3], a)

def mini_orbit(c, x, y, T, a, s=1.):
    earth(c, x, y, 70 * s, T, a)
    ring(c, x, y, 125 * s, SOFT, a * .8, True, 4)
    ang = -1.0
    sx, sy = x + 125 * s * math.cos(ang), y + 125 * s * math.sin(ang)
    station(c, sx, sy, .22 * s, ang + math.pi / 2, a)
    arrow(c, sx - math.cos(ang) * 22 * s, sy - math.sin(ang) * 22 * s, sx - math.cos(ang) * 60 * s, sy - math.sin(ang) * 60 * s, COR, a, 8, 18)

def sc_rule(c, u, D, b, T):
    tn, to = wt(b, 'never'), wt(b, 'orbit')
    k = back(seg(u, 0, .45), 1.4)
    card(c, 80, 360, 920, 760, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'AP PHYSICS RULE', W / 2, 360, 48, GOLD, INK, clamp(k * 1.5))
    kn = seg(u, tn - .35, tn)
    text(c, 'GRAVITY NEVER', W / 2, 500, 72, CREAM, kn, 'black')
    text(c, 'TURNS OFF', W / 2, 580, 72, CREAM, kn, 'black')
    ko = seg(u, to - .35, to)
    text(c, 'IN ORBIT', W / 2, 670, 96, GOLD, ko, 'black', sc=.7 + .3 * back(ko))
    mini_orbit(c, 330, 900, T, ko)
    text(c, 'WEIGHTLESS', 700, 880, 36, SOFT, seg(u, to + .2, to + .6), 'black')
    text(c, '= FREE FALL', 700, 935, 36, GREEN_OK, seg(u, to + .2, to + .6), 'black')

def sc_callback(c, u, D, b, T):
    tm, tb = wt(b, 'moon'), wt(b, 'both')
    k1 = seg(u, tb - .3, tb + .1)
    text(c, 'BOTH FALLING', W / 2, 390, 72, GOLD, k1, outline=12, sc=.7 + .3 * back(k1))
    text(c, 'AROUND EARTH', W / 2, 455, 48, CREAM, seg(u, tb, tb + .4), 'black', outline=10)
    km = seg(u, tm - .3, tm)
    (sx, sy), (mx, my) = orbit_map(c, u + 4, T, 1., seg(u, tb - .4, tb), km, 1., 2.2)
    text(c, 'MOON', mx, my + 90, 36, SOFT, 1, 'black', outline=8)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) with a small labelled diagram, above the spoken SAVE CTA; Practice Hub line under it. Still after ~1.2 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    TT = b['t0'] + min(u, 1.2)            # freeze the diagram so the last frames are still
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 330, 880, 520, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 330, 36, GOLD, INK, a)
    text(c, 'ORBIT = FREE FALL', W / 2, 445, fit(c, 'ORBIT = FREE FALL', 72, 820), GOLD, a, 'black')
    mini_orbit(c, 330, 660, TT, a, 1.0)
    text(c, 'GRAVITY', 690, 620, 36, CREAM, a, 'black'); text(c, 'STILL ACTS', 690, 670, 36, GREEN_OK, a, 'black')
    text(c, 'YOU FEEL', 690, 735, 36, CREAM, a, 'black'); text(c, 'WEIGHTLESS', 690, 785, 36, SOFT, a, 'black')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'SAVE THIS', W / 2, 980, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    s2 = 'FOR YOUR NEXT PHYSICS TEST'
    text(c, s2, W / 2, 1060, fit(c, s2, 48, 900), GOLD, seg(u, .3, .6), 'black')
    kh = seg(u, .55, .9)
    text(c, '10 FREE PHYSICS QUESTIONS', W / 2, 1160, fit(c, '10 FREE PHYSICS QUESTIONS', 36, 860), SOFT, kh, 'black')
    lw = tw(c, 'LINK IN BIO', 36); x0 = W / 2 - (lw + 80) / 2
    arrow_r(c, x0, x0 + 60, 1203, SOFT, kh, 8)
    text(c, 'LINK IN BIO', x0 + 80, 1215, 36, SOFT, kh, 'black', align='left')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'sideways': sc_sideways, 'curve': sc_curve,
          'together': sc_together, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .1, 'big': .3, 'answer': .3, 'hook2': .15, 'sideways': .2, 'curve': .35, 'together': .3,
         'title': .7, 'rule': .5, 'callback': .35, 'cta': 1.9}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': PERI, 'big': GOLD, 'answer': GOLD, 'hook2': COR, 'sideways': GOLD, 'curve': COR, 'together': TEAL,
        'title': GOLD, 'rule': GOLD, 'callback': GOLD, 'cta': TEAL}
REHOOK = {k: 0.0 for k in SCENES if k != 'hook'}

def strip_state(bid, u, b): return None

# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'astronauts', 'gravity', 'falling', 'orbit', 'ninety', 'together', 'exam', 'ground', 'sideways', 'five', 'curves',
        'floor', 'apparent', 'weightlessness', 'never', 'moon', 'station', 'save', 'fall', 'falls'}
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
