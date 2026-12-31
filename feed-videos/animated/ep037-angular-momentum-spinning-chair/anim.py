"""Episode 037 — Conservation of angular momentum: why a spinning office chair speeds up when you pull your arms in
(AP Physics 1 Unit 6; format B, misconception-first). 8-BIT THURSDAY look (feed-videos/animated/8bit-style.md): Silkscreen pixel font,
W/3 x H/3 surface with anti-aliasing off, fixed 26-colour Good Grade palette, x3 nearest-neighbour upscale. Plain top-down office chair
with arm rods and weights (no people, no faces, no names), L = I x omega meters. Base helpers and frame/caption/timeline code from ep030.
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
WEIGHT, WEIGHT_M, WEIGHT_D = (1.0, 0.84, 0.47), (0.97, 0.71, 0.28), (0.66, 0.44, 0.12)
SEAT, SEAT_M, SEAT_D = (0.59, 0.69, 1.0), (0.38, 0.47, 0.86), (0.19, 0.26, 0.44)
METAL, METAL_D = (0.59, 0.67, 0.86), (0.29, 0.38, 0.59)

def ball(c, x, y, r, a=1., col=COR, mid=COR_M, dk=COR_D):
    """shaded pixel bead: dark rim, mid body, light core, specular highlight"""
    if a <= .01 or r <= 1: return
    c.set_source_rgba(*dk, a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*mid, a); c.arc(x - r * .08, y - r * .08, r * .88, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*col, a); c.arc(x - r * .25, y - r * .25, r * .55, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 1, 1, .7 * a); c.rectangle(x - r * .5, y - r * .55, r * .3, r * .18); c.fill()

def inertia(r):
    """normalised rotational inertia of seat + two weights at radius r (px): I = I_seat + 2 m r^2"""
    return .35 + 2 * (r / 300) ** 2

L0 = 1.5 * inertia(300)          # angular momentum: 1.5 rad/s with arms out

def omega_of(r, L=L0): return L / inertia(r)

def spin_angle(u, rfun, ang0=0., L=L0, n=160):
    """integrate the chair's angle over the beat: d(angle) = omega(r(t)) dt, with L conserved"""
    if u <= 0: return ang0
    dt = u / n; ang = ang0
    for i in range(n): ang += omega_of(rfun((i + .5) * dt), L) * dt
    return ang

def arc_arrow(c, x, y, R, a0, a1, col, a=1., w=12, head=30):
    """curved arrow along a circle from angle a0 to a1 (radians, clockwise on screen)"""
    if a <= .01: return
    c.set_line_cap(cairo.LINE_CAP_SQUARE)
    c.set_source_rgba(0.02, 0.03, 0.06, .7 * a); c.set_line_width(w + 8); c.arc(x, y, R, a0, a1 - .12); c.stroke()
    c.set_source_rgba(*col, a); c.set_line_width(w); c.arc(x, y, R, a0, a1 - .12); c.stroke()
    ex, ey = x + R * math.cos(a1), y + R * math.sin(a1)
    tx, ty = -math.sin(a1), math.cos(a1)            # tangent (direction of travel)
    nx, ny = math.cos(a1), math.sin(a1)
    bx, by = ex - tx * head, ey - ty * head
    c.move_to(ex, ey); c.line_to(bx + nx * head * .7, by + ny * head * .7); c.line_to(bx - nx * head * .7, by - ny * head * .7); c.close_path(); c.fill()

def weight(c, x, y, a, s=1.):
    """dumbbell weight seen from above: bar + two plates"""
    c.set_source_rgba(*METAL_D, a); c.rectangle(x - 14 * s, y - 40 * s, 28 * s, 80 * s); c.fill()
    for dy in (-34, 34):
        c.set_source_rgba(*WEIGHT_D, a); c.rectangle(x - 30 * s, y + dy * s - 16 * s, 60 * s, 32 * s); c.fill()
        c.set_source_rgba(*WEIGHT_M, a); c.rectangle(x - 26 * s, y + dy * s - 12 * s, 52 * s, 20 * s); c.fill()
        c.set_source_rgba(*WEIGHT, a); c.rectangle(x - 22 * s, y + dy * s - 12 * s, 26 * s, 8 * s); c.fill()

def chair(c, x, y, ang, r, a=1., s=1., trail=0., hl_mass=0.):
    """office chair from above: static 5-leg base with wheels, spinning round seat with a backrest, two arm rods with weights at radius r"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.set_source_rgba(0, 0, 0, .35 * a); c.arc(8, 14, 200, 0, 2 * math.pi); c.fill()
    for i in range(5):
        th = i * 2 * math.pi / 5 + .3
        c.save(); c.rotate(th)
        c.set_source_rgba(*METAL_D, a); c.rectangle(0, -14, 190, 28); c.fill()
        c.set_source_rgba(*METAL, a); c.rectangle(0, -14, 190, 10); c.fill()
        ball(c, 192, 0, 20, a, (0.43, 0.52, 0.75), (0.29, 0.38, 0.59), (0.13, 0.18, 0.33))
        c.restore()
    c.rotate(ang)
    # motion trail: fading ghosts of the weights behind them
    if trail > 0:
        for k in range(1, 6):
            c.save(); c.rotate(-k * .16 * trail)
            for sx in (-1, 1):
                c.set_source_rgba(*WEIGHT_M, a * .45 * (1 - k / 6)); c.rectangle(sx * r - 22, -22, 44, 44); c.fill()
            c.restore()
    # arm rods (plain rods, no person drawn)
    for sx in (-1, 1):
        c.set_source_rgba(*SEAT_D, a); c.rectangle(min(0, sx * r), -18, abs(r), 36); c.fill()
        c.set_source_rgba(*SOFT, a); c.rectangle(min(0, sx * r), -18, abs(r), 12); c.fill()
    # seat + backrest
    c.set_source_rgba(*SEAT_D, a); rrect(c, -120, -170, 240, 60, 24); c.fill()
    c.set_source_rgba(*SEAT_M, a); rrect(c, -110, -166, 220, 40, 18); c.fill()
    ball(c, 0, 0, 118, a, light(SEAT, .2), SEAT_M, SEAT_D)
    c.set_source_rgba(*SEAT_D, a); c.rectangle(-70, -6, 140, 12); c.fill()
    c.set_source_rgba(*CREAM, a); c.rectangle(-12, -12, 24, 24); c.fill()
    if hl_mass > 0:
        for sx in (-1, 1):
            c.set_source_rgba(*GOLD, a * hl_mass * .6); c.arc(sx * r, 0, 72, 0, 2 * math.pi); c.fill()
    for sx in (-1, 1): weight(c, sx * r, 0, a)
    c.restore()

def spin_arrows(c, x, y, R, ang, a, n=2, col=TEAL, w=12):
    for k in range(n):
        a0 = ang + k * 2 * math.pi / n
        arc_arrow(c, x, y, R, a0, a0 + 1.6, col, a, w, 30)

def speedlines(c, x, y, R, T, a):
    if a <= .01: return
    for i in range(10):
        th = i * .63 + T * 3
        x0, y0 = x + R * math.cos(th), y + R * math.sin(th)
        c.set_source_rgba(*CREAM, a * (.4 + .4 * math.sin(T * 9 + i))); c.rectangle(x0 - 6, y0 - 6, 12, 12); c.fill()

def omega(c, x, y, size, col, a=1., outline=True):
    """pixel omega glyph (Silkscreen has no Greek): two rounded lobes; (x, y) = baseline left"""
    if a <= .01: return
    r = size * .2; cy = y - size * .32; xl, xr = x + r + size * .07, x + 3 * r + size * .07
    for wd, cl in (((size * .14 + 12), (0.02, 0.03, 0.06)), (size * .14, col)):
        if wd != size * .14 and not outline: continue
        c.set_source_rgba(*cl, a if cl == col else .9 * a); c.set_line_width(wd); c.set_line_cap(cairo.LINE_CAP_SQUARE)
        c.new_path(); c.move_to(xl - r, cy - size * .3); c.line_to(xl - r, cy); c.arc_negative(xl, cy, r, math.pi, 0); c.stroke()
        c.new_path(); c.arc_negative(xr, cy, r, math.pi, 0); c.line_to(xr + r, cy - size * .3); c.stroke()
    return 4 * r + size * .14

def formula(c, x, y, size, a=1., cols=(GOLD, CREAM, PERI, CREAM, TEAL), ks=(1, 1, 1, 1, 1), outline=12):
    """'L = I x ω' centred at x, pieces fade in with ks (L, =, I, x, ω)"""
    parts = ['L', '=', 'I', 'x']
    gap = size * .32
    widths = [tw(c, p, size) for p in parts] + [size * .94]
    tot = sum(widths) + gap * 4
    xx = x - tot / 2
    for i, p in enumerate(parts):
        text(c, p, xx, y, size, cols[i], a * ks[i], 'black', align='left', outline=outline); xx += widths[i] + gap
    omega(c, xx, y, size, cols[4], a * ks[4])

def bar(c, x, y, w, h, frac, col, label, a=1., lab_col=None):
    """horizontal meter bar with a label above it"""
    if a <= .01: return
    text(c, label, x, y - 18, 36, lab_col or col, a, 'black', align='left', outline=8)
    rrect(c, x, y, w, h, 10); c.set_source_rgba(*CARD, a); c.fill()
    c.set_source_rgba(*SOFT, a * .5); c.set_line_width(4); rrect(c, x, y, w, h, 10); c.stroke()
    fw = max(0, (w - 12) * clamp(frac))
    if fw > 2:
        c.set_source_rgba(*tint(col, .7), a); c.rectangle(x + 6, y + 6, fw, h - 12); c.fill()
        c.set_source_rgba(*col, a); c.rectangle(x + 6, y + 6, fw, (h - 12) * .5); c.fill()

def ring(c, x, y, R, col, a, dash=24):
    if a <= .01: return
    n = int(2 * math.pi * R / (dash * 2))
    for i in range(n):
        th = i * 2 * math.pi / n
        c.set_source_rgba(*col, a); c.rectangle(x + R * math.cos(th) - 6, y + R * math.sin(th) - 6, 12, 12); c.fill()

def badge(c, a):
    pill(c, 'AP PHYSICS 1 · UNIT 6', W / 2, 272, 24, TEAL, INK, a)

def header(c, s1, s2, u, k1=None, col1=GOLD, col2=CREAM, y1=400, y2=480, size1=96, size2=48):
    k1 = seg(u, 0, .3) if k1 is None else k1
    if s1: text(c, s1, W / 2, y1, fit(c, s1, size1, 920), col1, k1, outline=12, sc=.7 + .3 * back(k1))
    if s2: text(c, s2, W / 2, y2, fit(c, s2, size2, 920), col2, k1, 'black', outline=10)

R_OUT, R_IN = 300, 165
CX, CY = 540, 840

# ---------------------------------------------------------------- scenes
def pull_scene(c, u, T, tp, dur=.9, x=CX, y=CY, s=1., a=1., label=True):
    """chair spinning with arms out; at tp the weights are pulled in and the spin speeds up (L conserved)"""
    rf = lambda t: lerp(R_OUT, R_IN, ease(seg(t, tp, tp + dur)))
    r = rf(u); ang = spin_angle(u, rf)
    w = omega_of(r)
    fast = clamp((w - omega_of(R_OUT)) / (omega_of(R_IN) - omega_of(R_OUT)))
    chair(c, x, y, ang, r, a, s, trail=fast)
    spin_arrows(c, x, y, min(r + 70, 270) * s, ang * .5, a * (.6 + .4 * fast), 2, mix(TEAL, GOLD, fast), 12)
    speedlines(c, x, y, 250 * s, T, a * fast)
    return r, fast

def sc_moment(c, u, D, b, T):
    tp, ts = wt(b, 'pull'), wt(b, 'speed')
    k1 = back(seg(u, -.3, .3))
    text(c, 'WHY DO YOU', W / 2, 400, 72, CREAM, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    text(c, 'SPIN FASTER?', W / 2, 485, 72, GOLD, clamp(k1 * 2), outline=12, sc=.7 + .3 * k1)
    kp = seg(u, 1.2, 1.6)
    pill(c, 'ANGULAR MOMENTUM', W / 2, 570, 48, TEAL, INK, kp, .7 + .3 * back(kp))
    r, fast = pull_scene(c, u, T, tp - .1, .9, CX, 900)
    ko = 1 - seg(u, tp - .2, tp)
    text(c, 'ARMS OUT', W / 2, 1215, 48, SOFT, seg(u, .3, .6) * ko, 'black', outline=10)
    kf = seg(u, ts - .3, ts + .1)
    pill(c, 'FASTER!', W / 2, 1200, 36, GOLD, INK, kf, .7 + .3 * back(kf))

def sc_why(c, u, D, b, T):
    tm, tc = wt(b, 'mass'), wt(b, 'center')
    km = seg(u, tm - .3, tm + .2); kc = seg(u, tc - .3, tc + .2)
    text(c, 'MASS MOVED', W / 2, 420, 72, CREAM, km, outline=12, sc=.7 + .3 * back(km))
    text(c, 'CLOSER IN', W / 2, 505, 72, GOLD, kc, outline=12, sc=.7 + .3 * back(kc))
    ang = b['t0'] * 1.0 + omega_of(R_IN) * u
    ring(c, CX, CY, R_OUT, DIM, .8)
    ring(c, CX, CY, R_IN, GOLD, kc)
    chair(c, CX, CY, ang, R_IN, 1, 1, trail=1, hl_mass=km)
    speedlines(c, CX, CY, 250, T, 1)
    for sx in (-1, 1):
        arrow(c, CX + sx * (R_OUT + 40), CY - 250, CX + sx * (R_IN + 70), CY - 250, GOLD, kc, 12, 28)
    text(c, 'FAR', CX - R_OUT - 10, CY - 290, 24, SOFT, kc, 'black', outline=6)
    text(c, 'FAR', CX + R_OUT + 10, CY - 290, 24, SOFT, kc, 'black', outline=6)

def sc_bridge(c, u, D, b, T):
    tn = wt(b, 'angular')
    k = seg(u, 0, .3); kn = back(seg(u, tn - .25, tn + .25), 1.6)
    text(c, 'CONSERVATION OF', W / 2, 430, fit(c, 'CONSERVATION OF', 72, 920), CREAM, k, outline=12)
    c.save(); c.translate(W / 2, 640); c.scale(.72 + .28 * kn, .72 + .28 * kn)
    card(c, -470, -140, 940, 280, clamp(kn * 1.5), CARD, GOLD)
    text(c, 'ANGULAR', 0, -20, 96, GOLD, clamp(kn * 2), 'black')
    text(c, 'MOMENTUM', 0, 90, 96, GOLD, clamp(kn * 2), 'black')
    c.restore()
    kq = seg(u, tn + .5, tn + .8)
    text(c, '?', W / 2, 890, 96, CREAM, kq, outline=12, sc=.7 + .3 * back(kq))
    chair(c, W / 2, 1060, T * 2.2, 140, seg(u, tn, tn + .4), .42, trail=.5)
    for i in range(12):
        ang = i * 2 * math.pi / 12 + T * .4
        spark(c, W / 2 + 470 * math.cos(ang), 640 + 300 * math.sin(ang), 10, (GOLD, TEAL, COR)[i % 3], .8 * seg(u, tn, tn + .5) * (.5 + .5 * math.sin(T * 5 + i)))

def two_chairs(c, u, T, ka, kb, keq, y=820, s=.62, labels=True):
    """the whole picture: arms out = big I, slow   =   arms in = small I, fast (same L)"""
    angA = T * omega_of(R_OUT); angB = T * omega_of(R_IN)
    chair(c, 280, y, angA, R_OUT * .62, ka, s)
    spin_arrows(c, 280, y, 190 * s / .62 * .9, angA * .5, ka, 1, TEAL, 10)
    chair(c, 800, y, angB, R_IN, kb, s, trail=1)
    spin_arrows(c, 800, y, 190 * s / .62 * .9, angB * .5, kb, 2, GOLD, 10)
    speedlines(c, 800, y, 170, T, kb * .8)
    if labels:
        text(c, 'OUT: SLOW', 280, y + 220, 36, TEAL, ka, 'black', outline=8)
        text(c, 'IN: FAST', 800, y + 220, 36, GOLD, kb, 'black', outline=8)
    text(c, '=', 540, y + 30, 96, CREAM, keq, 'black', outline=12, sc=.6 + .4 * back(keq))

def sc_big(c, u, D, b, T):
    tw2, tn = wt(b, 'twist'), wt(b, 'never')
    header(c, 'ANGULAR MOMENTUM', '= HOW MUCH SPIN', u, None, GOLD, CREAM, 380, 450, 72)
    two_chairs(c, u, T, seg(u, .2, .6), seg(u, .7, 1.1), seg(u, tn - .3, tn + .1))
    kt = seg(u, tw2 - .3, tw2 + .2)
    pill(c, 'NO OUTSIDE TWIST', W / 2, 560, 36, COR, CREAM, kt, .7 + .3 * back(kt))
    kn = seg(u, tn - .2, tn + .3)
    pill(c, 'SAME SPIN AMOUNT', W / 2, 1120, 48, GOLD, INK, kn, .7 + .3 * back(kn))

def sc_myth(c, u, D, b, T):
    tp, tn = wt(b, 'push'), wt(b, 'nothing')
    k = seg(u, 0, .3)
    kp = seg(u, tp - .3, tp + .1)
    sx = shake(u, tp + .1, .5, 12)
    kg = 1 - seg(u, tn - .5, tn - .2)
    text(c, 'A PUSH?', W / 2 + sx, 430, 96, RED, kp * kg, outline=12, sc=.7 + .3 * back(kp))
    xmark(c, W / 2 + 260 + sx, 400, .5 * max(back(seg(u, tp + .3, tp + .6)), .01), seg(u, tp + .3, tp + .5) * kg)
    kn = seg(u, tn - .2, tn + .2)
    text(c, 'NO OUTSIDE PUSH', W / 2, 430, fit(c, 'NO OUTSIDE PUSH', 72, 940), GOLD, kn, outline=12, sc=.7 + .3 * back(kn))
    ang = T * omega_of(R_IN)
    chair(c, CX, 830, ang, R_IN, 1, .9, trail=1)
    speedlines(c, CX, 830, 230, T, 1)
    # a pretend shove from outside: slides in, then gets crossed out
    ka = seg(u, tp - .4, tp) * kg
    arrow(c, 130 + 60 * ease(ka), 620, 300 + 60 * ease(ka), 700, RED, ka, 16, 36)
    text(c, 'PUSH', 210, 590, 36, RED, ka, 'black', outline=8)
    xmark(c, 250, 650, .6, seg(u, tp + .3, tp + .5) * kg)
    pill(c, 'ONLY INSIDE FORCES', W / 2, 1150, 36, TEAL, INK, kn, .7 + .3 * back(kn))

def sc_hook2(c, u, D, b, T):
    te, tt = wt(b, 'exam'), wt(b, 'tradeoff')
    ke = seg(u, te - .3, te)
    pill(c, 'ON THE AP PHYSICS EXAM', W / 2, 390, 36, GOLD, INK, ke, .6 + .4 * back(ke))
    kh = seg(u, tt - .5, tt)
    text(c, 'THE TRADE-OFF', W / 2, 500, fit(c, 'THE TRADE-OFF', 96, 940), CREAM, kh, outline=12, sc=.7 + .3 * back(kh))
    z = .92 + .08 * ease(seg(u, 0, D))
    c.save(); c.translate(540, 830); c.scale(z, z); c.translate(-540, -830)
    # see-saw of inertia vs speed
    tilt = .32 * math.sin(T * 2.2)
    c.save(); c.translate(540, 860); c.rotate(tilt)
    c.set_source_rgba(*METAL_D, 1); c.rectangle(-380, -14, 760, 28); c.fill()
    c.set_source_rgba(*METAL, 1); c.rectangle(-380, -14, 760, 10); c.fill()
    card(c, -440, -150, 200, 130, 1, CARD, PERI); text(c, 'I', -340, -55, 96, PERI, 1, 'black')
    card(c, 240, -150, 200, 130, 1, CARD, TEAL); omega(c, 293, -48, 96, TEAL, 1)
    c.restore()
    c.set_source_rgba(*GRAY, 1); c.move_to(540, 870); c.line_to(480, 1000); c.line_to(600, 1000); c.close_path(); c.fill()
    c.restore()
    text(c, 'INERTIA', 260, 1080, 36, PERI, 1, 'black', outline=8)
    text(c, 'SPEED', 820, 1080, 36, TEAL, 1, 'black', outline=8)
    for i in range(4):
        spark(c, 300 + i * 160, 640, 10, GOLD, seg(u, tt - .2, tt + .2) * (.5 + .5 * math.sin(T * 7 + i)))

def sc_formula(c, u, D, b, T):
    tl, ti, ts = wt(b, 'angular'), wt(b, 'rotational'), wt(b, 'speed')
    kl = seg(u, tl - .3, tl + .2); ki = seg(u, ti - .3, ti + .2); ks = seg(u, ts - .5, ts)
    c.save(); c.translate(W / 2, 640); s = .8 + .2 * back(seg(u, 0, .5)); c.scale(s, s); c.translate(-W / 2, -640)
    card(c, 110, 470, 860, 320, seg(u, 0, .3), CARD, GOLD)
    formula(c, W / 2, 700, 160, 1., ks=(kl, kl, ki, ki, ks))
    c.restore()
    text(c, 'L = ANGULAR MOMENTUM', W / 2, 900, fit(c, 'L = ANGULAR MOMENTUM', 48, 900), GOLD, kl, 'black', outline=10)
    text(c, 'I = ROTATIONAL INERTIA', W / 2, 980, fit(c, 'I = ROTATIONAL INERTIA', 48, 900), PERI, ki, 'black', outline=10)
    wd = tw(c, '  = ANGULAR SPEED', 48)
    x0 = W / 2 - (wd + 50) / 2
    omega(c, x0, 1060, 52, TEAL, ks)
    text(c, '  = ANGULAR SPEED', x0 + 50, 1060, 48, TEAL, ks, 'black', align='left', outline=10)

def sc_inertia(c, u, D, b, T):
    tf, tp, td = wt(b, 'far'), wt(b, 'pull'), wt(b, 'drops')
    kf = seg(u, tf - .3, tf + .2); kp = seg(u, tp - .3, tp + .2)
    rf = lambda t: lerp(R_OUT, R_IN, ease(seg(t, tp - .1, tp + .8)))
    r = rf(u); ang = spin_angle(u, rf, b['t0'])
    k1 = 1 - kp
    text(c, 'FAR OUT = BIG I', W / 2, 420, fit(c, 'FAR OUT = BIG I', 72, 940), PERI, kf * k1, outline=12, sc=.7 + .3 * back(kf))
    text(c, 'PULL IN = SMALL I', W / 2, 420, fit(c, 'PULL IN = SMALL I', 72, 940), GOLD, kp, outline=12, sc=.7 + .3 * back(kp))
    chair(c, CX, 790, ang, r, 1, .9, trail=clamp((R_OUT - r) / (R_OUT - R_IN)), hl_mass=kf)
    ib = inertia(r) / inertia(R_OUT)
    bar(c, 190, 1120, 700, 60, ib, PERI, 'ROTATIONAL INERTIA (I)', seg(u, .2, .5))
    kd = seg(u, td - .3, td + .2)
    arrow(c, 960, 1080, 960, 1180, GOLD, kd, 12, 28)

def sc_speed(c, u, D, b, T):
    ts, tp, tsame = wt(b, 'speed'), wt(b, 'product'), wt(b, 'same')
    # replay the pull-in while the meters trade off; L bar never moves
    rf = lambda t: lerp(R_OUT, R_IN, ease(seg(t, .2, 1.6)))
    r = rf(u); ang = spin_angle(u, rf, b['t0'])
    chair(c, CX, 600, ang, r, 1, .72, trail=clamp((R_OUT - r) / (R_OUT - R_IN)))
    speedlines(c, CX, 600, 180, T, clamp((R_OUT - r) / (R_OUT - R_IN)))
    ib = inertia(r) / inertia(R_OUT); wb = omega_of(r) / omega_of(R_IN)
    k = seg(u, 0, .3)
    bar(c, 190, 880, 700, 50, ib, PERI, 'INERTIA  I', k)
    bar(c, 190, 1000, 700, 50, wb, TEAL, 'SPEED', seg(u, ts - .4, ts))
    kl = seg(u, tp - .4, tp)
    bar(c, 190, 1120, 700, 50, .62, GOLD, 'L = I x SPEED', kl)
    ksm = seg(u, tsame - .3, tsame + .1)
    pill(c, 'L STAYS THE SAME', W / 2, 340 + 60, 48, GOLD, INK, ksm, .7 + .3 * back(ksm))
    check(c, 950, 1145, .45, ksm)

def sc_rule(c, u, D, b, T):
    to, tc = wt(b, 'twist'), wt(b, 'constant')
    k = back(seg(u, 0, .45), 1.4)
    card(c, 80, 360, 920, 800, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'AP PHYSICS RULE', W / 2, 360, 48, GOLD, INK, clamp(k * 1.5))
    ko = seg(u, to - .4, to + .1)
    text(c, 'NO OUTSIDE TWIST', W / 2, 490, fit(c, 'NO OUTSIDE TWIST', 72, 840), COR, ko, 'black')
    text(c, '(NO NET TORQUE)', W / 2, 550, 36, CREAM, ko, 'black')
    kc = seg(u, tc - .5, tc); kf = seg(u, wt(b, 'angular') - .4, wt(b, 'angular'))
    formula(c, W / 2, 690, 110, kf, outline=0)
    text(c, 'STAYS CONSTANT', W / 2, 770, fit(c, 'STAYS CONSTANT', 72, 840), GOLD, kc, 'black')
    two_chairs(c, u, T, kc, kc, kc, 960, .42, False)

def sc_callback(c, u, D, b, T):
    tw2, ts = wt(b, 'why'), wt(b, 'speeds')
    kw = seg(u, tw2 - .3, tw2 + .1); ks = seg(u, ts - .3, ts + .2)
    text(c, "THAT'S WHY", W / 2, 400, 72, CREAM, kw, outline=12, sc=.7 + .3 * back(kw))
    text(c, 'YOUR CHAIR', W / 2, 490, 72, GOLD, ks, outline=12, sc=.7 + .3 * back(ks))
    text(c, 'SPEEDS UP', W / 2, 570, 72, GOLD, ks, outline=12, sc=.7 + .3 * back(ks))
    pull_scene(c, u, T, .15, .7, CX, 860, .9)
    check(c, 900, 1130, .55, seg(u, ts, ts + .3))
    for i in range(8):
        ang = i * .8 + T; spark(c, 540 + 330 * math.cos(ang), 860 + 60 * math.sin(ang), 8, GOLD, ks * .7 * (.5 + .5 * math.sin(T * 6 + i)))

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) with a small labelled diagram, above the spoken SAVE CTA; Practice Hub line under it. Still after ~1.2 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    TT = b['t0'] + min(u, 1.2)
    c.save(); c.translate(W / 2, 600); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -600)
    card(c, 100, 330, 880, 580, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 330, 36, GOLD, INK, a)
    text(c, 'NO NET TORQUE:', W / 2, 440, fit(c, 'NO NET TORQUE:', 72, 820), COR, a, 'black')
    formula(c, W / 2, 545, 96, a, outline=0)
    text(c, 'STAYS CONSTANT', W / 2, 610, fit(c, 'STAYS CONSTANT', 48, 820), GOLD, a, 'black')
    chair(c, 300, 740, 0.4, R_OUT * .62, a, .36)
    arc_arrow(c, 300, 740, 100, -.6, .4, TEAL, a, 8, 22)
    arrow(c, 440, 740, 620, 740, CREAM, a, 10, 26)
    chair(c, 780, 740, 0.4, R_IN, a, .36)
    arc_arrow(c, 780, 740, 100, -1.6, .4, GOLD, a, 8, 22); arc_arrow(c, 780, 740, 100, 1.54, 3.54, GOLD, a, 8, 22)
    text(c, 'SLOW', 300, 885, 48, TEAL, a, 'black')
    text(c, 'FAST', 780, 885, 48, GOLD, a, 'black')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'SAVE THIS', W / 2, 1030, 96, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    s2 = 'FOR YOUR NEXT PHYSICS TEST'
    text(c, s2, W / 2, 1105, fit(c, s2, 48, 900), GOLD, seg(u, .3, .6), 'black')
    kh = seg(u, .55, .9)
    text(c, '10 FREE PHYSICS', W / 2, 1200, 48, SOFT, kh, 'black')
    text(c, 'QUESTIONS', W / 2, 1260, 48, SOFT, kh, 'black')
    lw = tw(c, 'LINK IN BIO', 48) + 115; x1 = W / 2 - lw / 2
    arrow_r(c, x1, x1 + 90, 1305, SOFT, kh, 8)
    text(c, 'LINK IN BIO', x1 + 115, 1322, 48, SOFT, kh, 'black', align='left')

SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'myth': sc_myth, 'hook2': sc_hook2,
          'formula': sc_formula, 'inertia': sc_inertia, 'speed': sc_speed, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .1, 'why': .15, 'bridge': .4, 'big': .3, 'myth': .3, 'hook2': .15, 'formula': .3, 'inertia': .3,
         'speed': .35, 'rule': .45, 'callback': .35, 'cta': 1.9}
NOCAP = {'bridge', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': TEAL, 'why': GOLD, 'bridge': GOLD, 'big': GOLD, 'myth': COR, 'hook2': COR, 'formula': GOLD, 'inertia': PERI,
        'speed': TEAL, 'rule': GOLD, 'callback': TEAL, 'cta': TEAL}
REHOOK = {k: 0.0 for k in SCENES if k != 'moment'}

def strip_state(bid, u, b): return None

EMPH = {'spin', 'chair', 'arms', 'faster', 'speed', 'mass', 'closer', 'center', 'conservation', 'angular', 'momentum', 'twist',
        'never', 'push', 'nothing', 'exam', 'tradeoff', 'rotational', 'inertia', 'far', 'drops', 'rise', 'product', 'same',
        'constant', 'speeds', 'save'}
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
