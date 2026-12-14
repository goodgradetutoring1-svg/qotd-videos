"""Episode 020 — Current vs voltage: a bulb uses up energy, not current (AP Physics 2 Unit 11; format A, explainer; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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



# ================================================================ EPISODE 020 — Current vs voltage (format A, explainer). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
WIRE = (0.78, 0.55, 0.32); WIRE_D = (0.42, 0.26, 0.12)                 # copper wire
Q_HI, Q_HI_D = (0.99, 0.80, 0.33), (0.70, 0.46, 0.10)                 # charge carrying energy: bright gold
Q_LO, Q_LO_D = (0.52, 0.62, 0.80), (0.24, 0.31, 0.46)                 # charge after the bulb: dim blue-grey
BAT, BAT_D = (0.30, 0.62, 0.57), (0.12, 0.32, 0.30)
AP_LABEL = 'AP PHYSICS 2 · UNIT 11'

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

def strike(c, x0, x1, y, k, a=1.):
    if k <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, .95 * a); c.set_line_width(12)
    c.move_to(x0, y); c.line_to(lerp(x0, x1, eout(k)), y - 6 * eout(k)); c.stroke(); c.restore()

# ---------------------------------------------------------------- the circuit: one loop, battery on the left, bulb on top
class Loop:
    """rectangular loop (x0..x1, y0..y1). Path starts at the battery's + end (left side, upper) and runs clockwise:
       up the left side, across the top (through the bulb at the top centre), down the right, back along the bottom."""
    def __init__(self, x0, y0, x1, y1, bat_y=None):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.by = bat_y or (y0 + y1) / 2
        self.bh = min(170, (y1 - y0) * .34)                     # battery length on the left side
        bt = self.by - self.bh / 2
        self.pts = [(x0, bt), (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, self.by + self.bh / 2)]
        self.lens = [math.dist(self.pts[i], self.pts[i + 1]) for i in range(5)]
        self.L = sum(self.lens)
        self.bulb_s = (self.lens[0] + (x1 - x0) / 2) / self.L   # bulb position along the path (0..1)
    def at(self, s):
        d = (s % 1) * self.L
        for i, l in enumerate(self.lens):
            if d <= l:
                k = d / l; (ax, ay), (bx, by) = self.pts[i], self.pts[i + 1]; return lerp(ax, bx, k), lerp(ay, by, k)
            d -= l
        return self.pts[-1]

def wire(c, lp, a=1., wd=14):
    if a <= .01: return
    c.save(); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.new_path(); c.move_to(*lp.pts[0])
    for p in lp.pts[1:]: c.line_to(*p)
    for col, w_ in ((tint(WIRE_D, .7), wd + 8), (WIRE_D, wd + 2), (WIRE, wd - 3)):
        c.set_source_rgba(*col, a); c.set_line_width(w_); c.stroke_preserve()
    c.new_path(); c.set_source_rgba(1, .9, .75, .35 * a); c.set_line_width(3)
    c.move_to(lp.pts[0][0] - 3, lp.pts[0][1]); c.line_to(lp.x0 - 3, lp.y0 - 3); c.line_to(lp.x1 - 3, lp.y0 - 3); c.stroke()
    c.restore()

def battery(c, lp, a=1., glow=0.):
    if a <= .01: return
    x = lp.x0; t, b = lp.by - lp.bh / 2, lp.by + lp.bh / 2; w = 92
    c.save(); c.push_group()
    soft_shadow(c, x - w / 2, t, w, b - t, 18, a=.5, spread=12, dy=8)
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0)
    g.add_color_stop_rgb(0, *tint(BAT, .7)); g.add_color_stop_rgb(.35, *light(BAT, .25)); g.add_color_stop_rgb(1, *BAT_D)
    rrect(c, x - w / 2, t + 14, w, b - t - 14, 16); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(*tint(BAT_D, .7), 1); c.set_line_width(4); c.stroke()
    rrect(c, x - w / 2, t + 14, w, (b - t) * .42, 16); c.set_source_rgba(*GOLD, .9); c.fill()      # + half band
    rrect(c, x - 18, t, 36, 20, 6); c.set_source_rgb(*light(SOFT, .2)); c.fill()                    # + nub
    text(c, '+', x, t + 70, 52, INK, 1, 'black')
    text(c, '−', x, b - 26, 52, CREAM, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    if glow > .01:
        rg = cairo.RadialGradient(x, lp.by, 10, x, lp.by, 170); rg.add_color_stop_rgba(0, *GOLD, .35 * glow); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, lp.by, 170, 0, 2 * math.pi); c.fill()

def bulb(c, x, y, a=1., glow=1., sc=1.):
    """bulb sitting on the top wire at (x, y): metal base on the wire, glass globe above"""
    if a <= .01: return
    c.save(); c.translate(x, y); c.scale(sc, sc); c.push_group()
    gy = -150; R = 92
    if glow > .01:                                             # light
        rg = cairo.RadialGradient(0, gy, 20, 0, gy, 330); rg.add_color_stop_rgba(0, 1, .93, .62, .55 * glow); rg.add_color_stop_rgba(1, 1, .85, .45, 0)
        c.set_source(rg); c.arc(0, gy, 330, 0, 2 * math.pi); c.fill()
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(9):
            ang = -math.pi + (i + .5) * math.pi / 9 * 1.0 - .0
            r0, r1 = R + 28, R + 28 + 46 * glow
            c.set_source_rgba(1, .9, .55, .75 * glow); c.set_line_width(7)
            c.move_to(math.cos(ang) * r0, gy + math.sin(ang) * r0); c.line_to(math.cos(ang) * r1, gy + math.sin(ang) * r1); c.stroke()
    g = cairo.RadialGradient(-R * .35, gy - R * .4, 8, 0, gy, R * 1.1)
    g.add_color_stop_rgba(0, 1, 1, 1, .55); g.add_color_stop_rgba(.6, *mix((0.75, 0.85, 0.98), (1, .92, .6), glow), .30 + .35 * glow)
    g.add_color_stop_rgba(1, *mix((0.45, 0.55, 0.72), (1, .8, .4), glow), .45)
    c.new_path(); c.arc(0, gy, R, math.pi * .72, math.pi * 2.28)
    c.line_to(30, -34); c.line_to(-30, -34); c.close_path(); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(.88, .94, 1, .9); c.set_line_width(5); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)          # filament
    fc = mix((0.55, 0.45, 0.35), (1, .95, .7), glow)
    c.set_source_rgba(*fc, 1); c.set_line_width(5 + 2 * glow)
    c.move_to(-22, -40); c.line_to(-22, gy + 10); c.stroke(); c.move_to(22, -40); c.line_to(22, gy + 10); c.stroke()
    c.move_to(-22, gy + 10)
    for i in range(7): c.line_to(-22 + 44 * (i + 1) / 7, gy + 10 + (-14 if i % 2 == 0 else 0))
    c.stroke()
    c.set_source_rgba(1, 1, 1, .45); c.save(); c.translate(-R * .42, gy - R * .38); c.rotate(-.6); c.scale(1, .5); c.arc(0, 0, R * .2, 0, 2 * math.pi); c.restore(); c.fill()
    for i in range(4):                                         # metal base
        yy = -36 + i * 10
        rrect(c, -36, yy, 72, 11, 5); c.set_source_rgb(*mix((0.62, 0.66, 0.72), (0.42, 0.45, 0.50), i / 3)); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def charge(c, x, y, e, a=1., r=17):
    """a moving charge; e = energy it carries (1 bright gold, 0 dim blue-grey)"""
    if a <= .01: return
    col, dk = mix(Q_LO, Q_HI, e), mix(Q_LO_D, Q_HI_D, e)
    if e > .05:
        rg = cairo.RadialGradient(x, y, 0, x, y, r * 2.4); rg.add_color_stop_rgba(0, *Q_HI, .45 * e * a); rg.add_color_stop_rgba(1, *Q_HI, 0)
        c.set_source(rg); c.arc(x, y, r * 2.4, 0, 2 * math.pi); c.fill()
    sphere(c, x, y, r, col, dk, a)
    text(c, '+', x, y + r * .42, r * 1.25, INK, a * .85, 'black')

N_Q = 14; SPEED = .045                                         # 14 charges evenly spaced, loop fraction per second
def charge_energy(lp, s):
    """energy carried at path position s: full after the battery, dropped inside the bulb, low after it"""
    s %= 1; b0, b1 = lp.bulb_s - .025, lp.bulb_s + .025
    if s < b0: return 1.
    if s < b1: return 1 - (s - b0) / (b1 - b0)
    return 0.
def charges(c, lp, T, a=1., energy=True, flow=1., hide_bat=True):
    if a <= .01: return
    for i in range(N_Q):
        s = (i / N_Q + T * SPEED * flow) % 1
        x, y = lp.at(s)
        bt, bb = lp.by - lp.bh / 2 - 10, lp.by + lp.bh / 2 + 10
        if hide_bat and abs(x - lp.x0) < 2 and bt < y < bb: continue  # inside the battery
        charge(c, x, y, charge_energy(lp, s) if energy else .55, a)

def flow_arrows(c, lp, T, a=1.):
    if a <= .01: return
    for s in (.1, .62, .82):
        x, y = lp.at(s); x2, y2 = lp.at(s + .03)
        arrow(c, x + (0 if abs(x2 - x) > 1 else -54), y + (0 if abs(y2 - y) > 1 else 0) - (54 if abs(x2 - x) > 1 and s < .5 else 0),
              x2 + (0 if abs(x2 - x) > 1 else -54), y2 - (54 if abs(x2 - x) > 1 and s < .5 else 0), SKYBLUE, 7, a, 20)

def circuit(c, lp, T, a=1., glow=1., energy=True, bat_glow=0., flow=1., bsc=1.):
    wire(c, lp, a)
    charges(c, lp, T, a, energy, flow)
    battery(c, lp, a, bat_glow)
    bulb(c, (lp.x0 + lp.x1) / 2, lp.y0, a, glow, bsc)

def meter(c, x, y, lbl, val, a=1., col=SKYBLUE):
    if a <= .01: return
    c.save(); c.push_group()
    card(c, x - 105, y - 62, 210, 124, 1, CARD, light(col, .1), r=26)
    text(c, lbl, x, y - 18, 30, light(col, .3), 1, 'xbold')
    text(c, val, x, y + 36, 46, CREAM, 1, 'black')
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

# ---------------------------------------------------------------- scenes
LP_MAIN = Loop(200, 660, 880, 1080)
def sc_hook(c, u, D, b, T):
    tn, te = wt(b, 'doesnt'), wt(b, 'energy')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, 'CURRENT vs VOLTAGE', W / 2, 390, fit(c, 'CURRENT vs VOLTAGE', 92, 900), GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = 'A BULB USES UP CURRENT'
    sz = fit(c, myth, 58, 860); ks = seg(u, tn - .05, tn + .45)
    text(c, myth, W / 2, 490, sz, CREAM, 1 - .45 * seg(u, te - .4, te), outline=12, sc=sc)
    wm = tw(c, myth, sz); strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 472, ks)
    if ks > .5: text(c, 'MYTH', W / 2 + wm / 2 - 40, 428, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kh = seg(u, te - .35, te + .1)
    text(c, 'IT USES UP ENERGY', W / 2, 585, fit(c, 'IT USES UP ENERGY', 76, 880), Q_HI, kh, outline=12, sc=.6 + .4 * back(kh))
    kb = back(seg(u, -.25, .35)); a = clamp(kb * 1.5)
    lp = Loop(220, 900, 860, 1110)
    c.save(); c.translate(540, 1000); c.scale(.9 + .1 * kb, .9 + .1 * kb); c.translate(-540, -1000)
    circuit(c, lp, T + 3, a, .6 + .4 * seg(u, te - .3, te + .2), bsc=.85)
    c.restore()

def sc_big(c, u, D, b, T):
    tv, tc, tf = wt(b, 'voltage'), wt(b, 'current'), wt(b, 'flow')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    text(c, 'A LOOP OF MOVING CHARGE', W / 2, 410, fit(c, 'A LOOP OF MOVING CHARGE', 70, 880), CREAM, seg(u, .1, .5), outline=12)
    lp = Loop(220, 800, 860, 1100)
    circuit(c, lp, T + 3, k, 1., True, bat_glow=seg(u, tv - .3, tv + .2) * (1 - seg(u, tc, tc + .4)), bsc=.8)
    kv = seg(u, tv - .3, tv + .2)
    label(c, 'VOLTAGE = the push', 290, 495, GOLD, kv, 38)
    if kv > .1: arrow(c, 200, 535, 205, 870, GOLD, 7, kv, 22)
    kc = seg(u, tc - .3, tc + .2)
    label(c, 'CURRENT = the flow', 790, 495, SKYBLUE, kc, 38)
    if kc > .1:
        for s in (.62, .85):
            x, y = lp.at(s); x2, y2 = lp.at(s + .035)
            off = (-62, 0) if abs(x2 - x) < 1 else (0, -58)
            arrow(c, x + off[0], y + off[1], x2 + off[0], y2 + off[1], SKYBLUE, 8, kc, 22)
    kt = seg(u, tf + .1, tf + .5)
    if kt > 0:
        c.save(); c.set_dash([14, 10]); c.arc(540, 800 - 150 * .8, 120, 0, 2 * math.pi); c.set_source_rgba(*GOLD, .9 * kt); c.set_line_width(4); c.stroke(); c.restore()
        label(c, 'TODAY: what does the bulb use up?', W / 2, 1175, GOLD, kt, 34)

def sc_answer(c, u, D, b, T):
    tc, tm = wt(b, 'count'), wt(b, 'match')
    k = seg(u, 0, .35)
    text(c, 'COUNT THE CHARGES', W / 2, 330, fit(c, 'COUNT THE CHARGES', 84, 880), CREAM, k, outline=12, sc=.7 + .3 * back(k))
    # close-up of the bulb on the top wire: the wire runs straight across at y = 900
    y = 900; x0, x1 = 60, 1020
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for col, w_ in ((tint(WIRE_D, .7), 30), (WIRE_D, 24), (WIRE, 17)):
        c.set_source_rgba(*col, k); c.set_line_width(w_); c.move_to(x0, y); c.line_to(x1, y); c.stroke()
    c.restore()
    bulb(c, 540, y, k, 1., 1.15)
    for i in range(10):
        p = (i / 10 + (T + 3) * .16) % 1; x = lerp(x0, x1, p)
        e = 1. if x < 500 else (0. if x > 580 else 1 - (x - 500) / 80)
        charge(c, x, y, e, k, 21)
    ki = seg(u, tc + .2, tc + .6); ko = seg(u, tc + .6, tc + 1.0)
    meter(c, 220, 1060, 'IN', '4 per s', ki, Q_HI)
    meter(c, 860, 1060, 'OUT', '4 per s', ko, Q_LO)
    km = seg(u, tm - .3, tm + .1)
    if km > 0:
        text(c, '=', 540, 1085, 96, GREEN_OK, km, 'black', outline=8, sc=.6 + .4 * back(km))
        label(c, 'SAME CURRENT', W / 2, 450, GREEN_OK, km, 50)
        check(c, 860, 960, 1.0, GREEN_OK, km); check(c, 220, 960, 1.0, GREEN_OK, km)

def sc_hook2(c, u, D, b, T):
    te, tu = wt(b, 'exam'), wt(b, 'used')
    pill(c, 'ON THE AP PHYSICS EXAM', W / 2, 330, 44, GOLD, INK, seg(u, te - .5, te - .1), .6 + .4 * back(seg(u, te - .5, te)))
    kw = seg(u, tu - .8, tu - .3)
    text(c, 'SO WHAT GETS', W / 2, 500, fit(c, 'SO WHAT GETS', 92, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))
    text(c, 'USED UP?', W / 2, 610, 110, Q_HI, kw, outline=14, sc=.6 + .4 * back(kw))
    k = seg(u, 0, .5)
    lp = Loop(240, 920, 840, 1110)
    circuit(c, lp, T + 3, k, .9 + .1 * math.sin(T * 6), bsc=.85)
    kq = seg(u, tu, tu + .3)
    text(c, '?', 900, 760 + 12 * math.sin(T * 3), 110, GOLD, kq, 'black', outline=10, sc=.6 + .4 * back(kq))

def sc_energy(c, u, D, b, T):
    tg, tv = wt(b, 'gives'), wt(b, 'voltage')
    k = seg(u, 0, .4)
    text(c, 'THE BATTERY', W / 2, 330, 88, BAT, k, outline=12, sc=.7 + .3 * back(k))
    kg = seg(u, tg - .2, tg + .3)
    text(c, 'gives each charge energy', W / 2, 420, fit(c, 'gives each charge energy', 56, 860, 'xbold'), CREAM, kg, 'xbold', outline=8)
    lp = Loop(300, 770, 900, 1100, bat_y=950)
    wire(c, lp, k)
    # charges climb through the battery and come out bright
    for i in range(N_Q):
        s = (i / N_Q + (T + 3) * SPEED) % 1
        x, y = lp.at(s); e = charge_energy(lp, s)
        bt, bb = lp.by - lp.bh / 2 - 10, lp.by + lp.bh / 2 + 10
        if abs(x - lp.x0) < 2 and bt < y < bb: continue
        charge(c, x, y, e, k)
    battery(c, lp, k, .5 + .5 * math.sin(T * 4) * kg)
    bulb(c, (lp.x0 + lp.x1) / 2, lp.y0, k, 1., .8)
    # energy-per-charge gauge: low charge in at the bottom, high charge out at the top
    ka = seg(u, tg, tg + .5)
    if ka > 0:
        x = 140
        charge(c, x, lp.by + 130, 0., ka, 26); charge(c, x, lp.by - 140, 1., ka, 26)
        arrow(c, x, lp.by + 90, x, lp.by - 96, Q_HI, 9, ka, 26)
        text(c, 'low', x, lp.by + 200, 34, Q_LO, ka, 'xbold'); text(c, 'high', x, lp.by - 190, 34, Q_HI, ka, 'xbold')
    kv = seg(u, tv - .3, tv + .2)
    label(c, 'VOLTAGE = energy per charge', W / 2, 1170, GOLD, kv, 40)

def sc_bulb(c, u, D, b, T):
    th, tl, tht = wt(b, 'hand'), wt(b, 'light'), wt(b, 'heat')
    k = seg(u, 0, .35)
    text(c, 'IN THE BULB', W / 2, 330, 88, Q_HI, k, outline=12, sc=.7 + .3 * back(k))
    y = 940; x0, x1 = 60, 1020
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for col, w_ in ((tint(WIRE_D, .7), 30), (WIRE_D, 24), (WIRE, 17)):
        c.set_source_rgba(*col, k); c.set_line_width(w_); c.move_to(x0, y); c.line_to(x1, y); c.stroke()
    c.restore()
    gl = .5 + .5 * seg(u, th - .2, th + .5)
    bulb(c, 540, y, k, gl, 1.2)
    for i in range(10):
        p = (i / 10 + (T + 3) * .16) % 1; x = lerp(x0, x1, p)
        e = 1. if x < 500 else (0. if x > 580 else 1 - (x - 500) / 80)
        charge(c, x, y, e, k, 21)
        if 500 < x < 600 and seg(u, th - .2, th + .2) > 0:                  # energy leaving the charge, rising into the bulb
            for j in range(3):
                q = ((x - 500) / 100 + j * .33) % 1
                spark(c, x + 10 * math.sin(j * 2 + T * 6), y - 40 - 140 * q, 6, Q_HI, (1 - q) * k)
    kl = seg(u, tl - .3, tl + .2); kh = seg(u, tht - .3, tht + .2)
    label(c, 'LIGHT', 300, 560, (1, .9, .55), kl, 46)
    label(c, 'HEAT', 780, 560, (0.97, 0.50, 0.40), kh, 46)
    if kh > 0:
        c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for j in range(3):
            xx = 700 + j * 50; c.set_source_rgba(0.97, 0.50, 0.40, .8 * kh); c.set_line_width(7); c.move_to(xx, 720)
            for s in range(8): c.line_to(xx + 12 * math.sin(s * 1.2 + T * 5 + j), 720 - s * 14)
            c.stroke()
        c.restore()
    km = seg(u, th, th + .4)
    label(c, 'bright in → dim out', W / 2, 1120, SOFT, km, 38)

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 680); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -320, 960, 640, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "THAT'S", 0, -205, 58, SOFT, clamp(k * 2), spacing=3)
    text(c, 'CONSERVATION', 0, -95, 108, GOLD, clamp(k * 2), spacing=2)
    text(c, 'OF CHARGE', 0, 20, 108, GOLD, clamp(k * 2), spacing=2)
    k1 = seg(u, .4, .8); k2 = seg(u, .7, 1.1)
    charge(c, -330, 140, .5, k1, 24); text(c, 'charges: never used up', 40, 152, fit(c, 'charges: never used up', 44, 640, 'xbold'), CREAM, k1, 'xbold')
    charge(c, -330, 232, 1., k2, 24); text(c, 'energy: delivered', 40, 244, fit(c, 'energy: delivered', 44, 640, 'xbold'), Q_HI, k2, 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 680 + math.sin(ang) * rr * .66, 5, (GOLD, SKYBLUE, Q_HI)[i % 3], a)

def rule_diagram(c, cx, cy, T, a=1., kA=1., sc=1.):
    """small labelled loop: same current at two points (meters), voltage drop across the bulb"""
    lp = Loop(cx - 260 * sc, cy - 90 * sc, cx + 260 * sc, cy + 130 * sc, bat_y=cy + 20 * sc)
    lp.bh = 120 * sc
    bt = lp.by - lp.bh / 2; lp.pts[0] = (lp.x0, bt); lp.pts[-1] = (lp.x0, lp.by + lp.bh / 2)
    lp.lens = [math.dist(lp.pts[i], lp.pts[i + 1]) for i in range(5)]; lp.L = sum(lp.lens)
    lp.bulb_s = (lp.lens[0] + (lp.x1 - lp.x0) / 2) / lp.L
    wire(c, lp, a, 10)
    for i in range(10):
        s = (i / 10 + T * SPEED) % 1; x, y = lp.at(s)
        if abs(x - lp.x0) < 2 and bt - 8 < y < lp.by + lp.bh / 2 + 8: continue
        charge(c, x, y, charge_energy(lp, s), a, 11)
    battery(c, lp, a)
    c.save(); c.translate(cx, lp.y0); c.scale(.5 * sc, .5 * sc); bulb(c, 0, 0, a, 1.); c.restore()
    pill(c, 'I', cx + 260 * sc, cy + 20 * sc, 32, SKYBLUE, INK, a * kA, 1, 'black', 18)
    pill(c, 'I', cx, cy + 130 * sc, 32, SKYBLUE, INK, a * kA, 1, 'black', 18)

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4); a = clamp(k * 1.5)
    ts, te = wt(b, 'same'), wt(b, 'everywhere')
    c.save(); c.translate(W / 2, 720); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -720)
    card(c, 90, 380, 900, 760, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 380, 38, GOLD, INK, a)
    text(c, 'Single loop:', W / 2, 495, 64, CREAM, a, 'black')
    kS = seg(u, ts - .3, ts + .2); kE = seg(u, te - .3, te + .2)
    text(c, 'current is the same', W / 2, 580, fit(c, 'current is the same', 62, 820), SKYBLUE, kS, 'black', sc=.7 + .3 * back(kS))
    text(c, 'everywhere', W / 2, 655, 62, SKYBLUE, kE, 'black', sc=.7 + .3 * back(kE))
    rule_diagram(c, W / 2, 960, T + 3, a, kE)
    c.restore()

def sc_callback(c, u, D, b, T):
    te, ts = wt(b, 'eats'), wt(b, 'spends')
    k = seg(u, 0, .4)
    ke = seg(u, te - .4, te)
    text(c, 'NEVER EATS CHARGES', W / 2, 330, fit(c, 'NEVER EATS CHARGES', 84, 880), CREAM, ke, outline=12)
    ks = seg(u, ts - .3, ts + .2)
    text(c, 'SPENDS THEIR ENERGY', W / 2, 430, fit(c, 'SPENDS THEIR ENERGY', 84, 880), Q_HI, ks, outline=12, sc=.6 + .4 * back(ks))
    lp = Loop(220, 820, 860, 1100)
    circuit(c, lp, T + 3, k, 1., bsc=.85)
    kc = seg(u, ts, ts + .4)
    label(c, 'same charges, less energy', W / 2, 1170, SOFT, kc, 38)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 270, 880, 590, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 270, 36, GOLD, INK, a)
    text(c, 'Single loop: current same', W / 2, 375, fit(c, 'Single loop: current same', 58, 800), CREAM, a, 'black')
    text(c, 'everywhere. The bulb uses energy.', W / 2, 445, fit(c, 'everywhere. The bulb uses energy.', 50, 800), GOLD, a, 'black')
    rule_diagram(c, W / 2, 725, b['t0'] + 1.3 if u > 1.3 else T, a, 1., .9)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 985, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next physics test', W / 2, 1070, fit(c, 'for your next physics test', 56, 860, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free physics questions → link in bio'
    text(c, hub, W / 2, 1165, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'energy': sc_energy, 'bulb': sc_bulb,
          'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': 0, 'big': .1, 'answer': .35, 'hook2': .1, 'energy': .3, 'bulb': .3, 'title': .4, 'rule': .3, 'callback': .3, 'cta': 1.3}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': GOLD, 'big': TEAL, 'answer': GREEN_OK, 'hook2': GOLD, 'energy': BAT, 'bulb': GOLD, 'title': GOLD, 'rule': SKYBLUE, 'callback': GOLD, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'answer': 0.0, 'hook2': 0.0, 'energy': 0.0, 'bulb': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}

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
EMPH = {'current', 'energy', 'voltage', 'flow', 'push', 'charge', 'charges', 'match', 'bulb', 'battery', 'light', 'heat', 'same', 'everywhere', 'exam', 'physics', 'spends', 'eats', 'loop', 'used'}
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
