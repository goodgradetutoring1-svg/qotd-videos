"""Episode 013 — Newton's first law / inertia (AP Physics 1 Unit 2; format B, misconception-first; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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


# ================================================================ EPISODE 013 — Newton's first law / inertia (format B, misconception-first). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
ICE_C = (0.74, 0.90, 1.0); CARPET_C = (0.70, 0.30, 0.26); VEL = GOLD
AP_LABEL = 'AP PHYSICS 1 · UNIT 2'

def fit(c, s, size, maxw, w='black'):
    ww = tw(c, s, size, w); return size if ww <= maxw else size * maxw / ww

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

# ---- the puck (plain shaded cylinder, side view; y = contact point)
def puck(c, x, y, s=1., a=1., glow=0., squash=0.):
    if a <= .01 or s <= .01: return
    w = 150 * s * (1 + .08 * squash); h = 44 * s * (1 - .12 * squash); ry = 22 * s
    if glow > .01:
        rg = cairo.RadialGradient(x, y - h / 2, 0, x, y - h / 2, 160 * s); rg.add_color_stop_rgba(0, *GOLD, .35 * glow * a); rg.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(rg); c.arc(x, y - h / 2, 160 * s, 0, 2 * math.pi); c.fill()
    contact(c, x, y + 4, w * 1.25, .6 * a)
    c.save(); c.push_group()
    # body
    c.new_path(); c.move_to(x - w / 2, y - h)
    c.line_to(x - w / 2, y - ry * .0)
    c.save(); c.translate(x, y - ry * .0); c.scale(w / 2, ry); c.arc_negative(0, 0, 1, math.pi, 0); c.restore()
    c.line_to(x + w / 2, y - h); c.close_path()
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0)
    g.add_color_stop_rgb(0, 0.10, 0.11, 0.15); g.add_color_stop_rgb(.35, 0.24, 0.27, 0.34); g.add_color_stop_rgb(1, 0.08, 0.09, 0.12)
    c.set_source(g); c.fill()
    # grip band
    c.set_source_rgba(1, 1, 1, .06)
    for k in range(14):
        xx = x - w / 2 + (k + .5) * w / 14; c.rectangle(xx - 2, y - h * .78, 4, h * .62); c.fill()
    # top face
    c.save(); c.translate(x, y - h); c.scale(w / 2, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    gt = cairo.RadialGradient(x - w * .15, y - h - ry * .4, 4, x, y - h, w / 2)
    gt.add_color_stop_rgb(0, 0.36, 0.40, 0.48); gt.add_color_stop_rgb(1, 0.17, 0.19, 0.25)
    c.set_source(gt); c.fill_preserve(); c.set_source_rgba(*light(SKYBLUE, .3), .55); c.set_line_width(3); c.stroke()
    c.save(); c.translate(x, y - h); c.scale(w * .3, ry * .6); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .08); c.set_line_width(2); c.stroke()
    c.save(); c.translate(x - w * .2, y - h - ry * .35); c.scale(w * .14, ry * .22); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .35); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

# ---- floor lanes
def lane(c, x0, x1, y, kind, a=1., T=0., tag=None, tag_a=1.):
    if a <= .01: return
    th = 46
    c.save(); c.push_group()
    soft_shadow(c, x0, y, x1 - x0, th, 18, a=.45, spread=14, dy=8)
    rrect(c, x0, y, x1 - x0, th, 18)
    g = cairo.LinearGradient(0, y, 0, y + th)
    if kind == 'carpet':
        g.add_color_stop_rgb(0, *light(CARPET_C, .12)); g.add_color_stop_rgb(1, *tint(CARPET_C, .6))
        c.set_source(g); c.fill()
        c.save(); rrect(c, x0, y, x1 - x0, th, 18); c.clip(); c.set_line_width(3); c.set_source_rgba(*light(CARPET_C, .35), .7)
        xx = x0 + 6
        while xx < x1:
            c.move_to(xx, y + 4); c.line_to(xx + 5, y - 7); c.stroke(); xx += 11
        c.restore()
    elif kind == 'ice':
        g.add_color_stop_rgb(0, *light(ICE_C, .25)); g.add_color_stop_rgb(1, *tint(ICE_C, .62))
        c.set_source(g); c.fill()
        c.save(); rrect(c, x0, y, x1 - x0, th, 18); c.clip(); c.set_source_rgba(1, 1, 1, .45); c.set_line_width(3)
        for k in range(9):
            xx = x0 + 40 + k * (x1 - x0) / 9; c.move_to(xx, y + 8); c.line_to(xx + 40, y + 30); c.stroke()
        c.rectangle(x0, y, x1 - x0, 5); c.set_source_rgba(1, 1, 1, .7); c.fill(); c.restore()
    else:  # frictionless: dark glass with a glowing edge
        g.add_color_stop_rgb(0, 0.12, 0.20, 0.30); g.add_color_stop_rgb(1, 0.05, 0.09, 0.15)
        c.set_source(g); c.fill()
        c.rectangle(x0 + 10, y, x1 - x0 - 20, 4); c.set_source_rgba(*light(TEAL, .5), .9); c.fill()
        for k in range(12):
            ph = (T * .35 + k / 12) % 1; xx = lerp(x0 + 20, x1 - 20, ph)
            spark(c, xx, y + 2, 3, light(TEAL, .4), .5 * math.sin(math.pi * ph))
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    if tag:
        text(c, tag, x0 + 4, y + th + 42, 34, SOFT, a * tag_a, 'xbold', align='left', spacing=2)

def slide(t, x0, v0, dec, xmax=None):
    """position and speed of a puck that starts at x0 with speed v0 (px/s) and constant deceleration dec"""
    t = max(t, 0.)
    if dec <= 0:
        return x0 + v0 * t, v0
    ts = v0 / dec; tt = min(t, ts)
    return x0 + v0 * tt - .5 * dec * tt * tt, v0 - dec * tt

def vel_arrow(c, x, y, v, vref, a=1., L=170, lab=True):
    if a <= .01: return
    k = clamp(v / vref)
    if k < .04: return
    arrow(c, x, y, x + L * k, y, VEL, 11, a, head=30)
    if lab: text(c, 'v', x + L * k + 30, y + 14, 40, VEL, a, 'black')

def fric_arrow(c, x, y, k, a=1., L=150):
    if a <= .01 or k <= .02: return
    arrow(c, x, y, x - L * k, y, RED, 10 + 4 * k, a, head=22 + 14 * k)
    text(c, 'friction', x - L * k / 2, y - 26, 32, light(RED, .2), a, 'xbold')

def run_puck(c, lx0, lx1, ly, t, v0, dec, a=1., arrows=True, fk=1., wrap=False, ghosts=0):
    x, v = slide(t, lx0 + 110, v0, dec)
    if wrap:
        span = lx1 - lx0 + 260; x = lx0 - 130 + ((x - (lx0 - 130)) % span)
    stop_t = v0 / dec if dec > 0 else 1e9
    sq = math.sin(math.pi * seg(t, stop_t, stop_t + .25)) if dec > 0 else 0
    for gi in range(ghosts, 0, -1):
        xg, _ = slide(t - gi * .35, lx0 + 110, v0, dec)
        if wrap: xg = lx0 - 130 + ((xg - (lx0 - 130)) % span)
        if abs(xg - x) > 10 and lx0 - 60 < xg < lx1 + 60: puck(c, xg, ly, .8, a * .18 * (1 - gi / (ghosts + 1)))
    a = a * clamp((lx1 - 160 - x) / 120) * clamp((x - (lx0 - 100)) / 120) if wrap else a
    puck(c, x, ly, .8, a, squash=sq)
    if arrows:
        vel_arrow(c, x + 70, ly - 70, v, v0, a)
        if dec > 0 and v > 1: fric_arrow(c, x - 70, ly - 18, fk, a)
    return x, v

def law_cards(c, T, a=1., hl=0., dim=0., sc=1., cy=660):
    if a <= .01: return
    items = [('LAW 1', 'zero net force', 'velocity stays', 'the same'), ('LAW 2', 'F = ma', 'net force', 'changes velocity'),
             ('LAW 3', 'force pairs', 'equal and', 'opposite')]
    c.save(); c.translate(540, cy); c.scale(sc, sc); c.translate(-540, -cy)
    for i, (h, l1, l2, l3) in enumerate(items):
        x = 70 + i * 320; y = cy - 190; w, hh = 300, 380
        on = hl if i == 0 else 0.
        al = a * (1 - (dim * .55 if i else 0))
        lift = -18 * on
        card(c, x, y + lift, w, hh, al, CARD, GOLD if on > .5 else light(SKYBLUE, .1), r=30)
        if on > .01:
            rrect(c, x - 8, y + lift - 8, w + 16, hh + 16, 36); c.set_source_rgba(*GOLD, .6 * on * a); c.set_line_width(6); c.stroke()
        text(c, h, x + w / 2, y + lift + 64, 50, GOLD if i == 0 else SOFT, al, 'black')
        text(c, l1, x + w / 2, y + lift + 122, fit(c, l1, 36, 260, 'xbold'), CREAM, al, 'xbold')
        # small icon
        iy = y + lift + 250
        if i == 0:
            puck(c, x + w / 2 - 40, iy, .45, al); arrow(c, x + w / 2 - 5, iy - 34, x + w / 2 + 90, iy - 34, VEL, 7, al, head=20)
        elif i == 1:
            puck(c, x + w / 2 + 20, iy, .45, al); arrow(c, x + w / 2 - 110, iy - 14, x + w / 2 - 25, iy - 14, light(SKYBLUE, .2), 9, al, head=22)
        else:
            arrow(c, x + w / 2 - 12, iy - 20, x + w / 2 - 110, iy - 20, light(TEAL, .3), 8, al, head=22)
            arrow(c, x + w / 2 + 12, iy - 20, x + w / 2 + 110, iy - 20, light(TEAL, .3), 8, al, head=22)
        text(c, l2, x + w / 2, y + lift + 310, 30, SOFT, al, 'semi')
        text(c, l3, x + w / 2, y + lift + 348, 30, SOFT, al, 'semi')
    c.restore()

def magnifier(c, x, y, s, a=1., rot=-.6):
    if a <= .01: return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    rrect(c, -18, 110, 36, 170, 18); g = cairo.LinearGradient(-18, 0, 18, 0); g.add_color_stop_rgba(0, *light(GOLD_D, .2), a); g.add_color_stop_rgba(1, *tint(GOLD_D, .6), a)
    c.set_source(g); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .10 * a); c.fill()
    c.arc(0, 0, 115, 0, 2 * math.pi); c.set_source_rgba(*GOLD, a); c.set_line_width(22); c.stroke()
    c.set_source_rgba(1, 1, 1, .5 * a); c.save(); c.translate(-45, -50); c.rotate(-.6); c.scale(1, .4); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()

def strike(c, x0, x1, y, k, a=1.):
    if k <= .01: return
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*RED, .95 * a); c.set_line_width(12)
    c.move_to(x0, y); c.line_to(lerp(x0, x1, eout(k)), y - 6 * eout(k)); c.stroke(); c.restore()

# ---------------------------------------------------------------- scenes
LX0, LX1 = 90, 990
CSTOP = 300          # how far the puck slides on carpet
def sc_hook(c, u, D, b, T):
    tf, tfr = wt(b, 'force'), wt(b, 'friction')
    sc = .92 + .08 * back(seg(u, 0, .4))
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, 1, 1, 'xbold', 22)
    text(c, "NEWTON'S FIRST LAW", W / 2, 385, 70, GOLD, 1, outline=12, sc=sc * (1 + .01 * math.sin(T * 5)))
    myth = "IT RUNS OUT OF FORCE"
    sz = fit(c, myth, 70, 840)
    ks = seg(u, tf - .1, tf + .4)
    text(c, myth, W / 2, 520, sz, CREAM, 1 - .45 * seg(u, tfr - .2, tfr + .2), outline=12, sc=sc)
    wm = tw(c, myth, sz)
    strike(c, W / 2 - wm / 2 - 10, W / 2 + wm / 2 + 10, 500, ks)
    if ks > .5:
        text(c, 'MYTH', W / 2 + wm / 2 - 40, 448, 34, RED, clamp((ks - .5) * 4), 'black', sc=.7 + .3 * back(ks))
    kf = seg(u, tfr - .25, tfr + .15)
    text(c, 'FRICTION STOPS IT', W / 2, 640, fit(c, 'FRICTION STOPS IT', 80, 860), light(RED, .25), kf, outline=12, sc=.6 + .4 * back(kf))
    lane(c, LX0, LX1, 1000, 'carpet', 1, T)
    # puck already sliding on frame 0, slows to a stop by the end of the beat
    x, v = slide(u + .35, LX0 + 150, 340, 95)
    puck(c, x, 1000, .85, squash=math.sin(math.pi * seg(u + .35, 3.8, 4.05)))
    vel_arrow(c, x + 75, 925, v, 340, 1)
    if v > 1: fric_arrow(c, x - 75, 982, .4 + .6 * kf, 1)

def sc_big(c, u, D, b, T):
    tc, tfi, tz = wt(b, 'change'), wt(b, 'first'), wt(b, 'zero')
    k = seg(u, 0, .5)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    kc = seg(u, tc - .3, tc + .2)
    text(c, 'FORCES CHANGE MOTION', W / 2, 410, fit(c, 'FORCES CHANGE MOTION', 76, 860), GOLD, kc, outline=12, sc=.7 + .3 * back(kc))
    kh = seg(u, tfi - .2, tfi + .3)
    law_cards(c, T, clamp(k * 1.5), hl=kh, dim=kh, sc=.86 + .14 * eout(k), cy=720)
    kt = seg(u, tz - .3, tz + .2)
    if kt > 0:
        c.save(); c.set_dash([14, 10]); rrect(c, 140, 1085, 800, 82, 41); c.set_source_rgba(*GOLD, .9 * kt); c.set_line_width(4); c.stroke(); c.restore()
        text(c, 'TODAY: LAW 1 · zero net force', 540, 1139, 40, CREAM, kt, 'xbold')

def sc_answer(c, u, D, b, T):
    tz, tsp, tdi = wt(b, 'zero'), wt(b, 'speed'), wt(b, 'direction')
    text(c, 'THE SHORT ANSWER', W / 2, 300, 44, SOFT, seg(u, 0, .3), 'xbold', spacing=3)
    kn = seg(u, 0, .4)
    pill(c, 'NET FORCE = 0', W / 2, 420, 64, GOLD, INK, kn, .6 + .4 * back(kn))
    lane(c, LX0, LX1, 860, 'none', 1, T)
    run_puck(c, LX0, LX1, 860, u, 260, 0, 1, arrows=True, wrap=True, ghosts=3)
    k1 = seg(u, tsp - .3, tsp + .1); k2 = seg(u, tdi - .3, tdi + .1)
    label(c, 'SAME SPEED', 330, 1030, GREEN_OK, k1, 48)
    label(c, 'SAME DIRECTION', 735, 1030, GREEN_OK, k2, 48)
    if k1 > 0:
        for i in range(4):
            xx = 200 + i * 220
            c.save(); c.set_dash([8, 8]); c.set_source_rgba(*SOFT, .35 * k1); c.set_line_width(3); c.move_to(xx, 900); c.line_to(xx, 950); c.stroke(); c.restore()

def sc_hook2(c, u, D, b, T):
    tt, tw_ = wt(b, 'exam'), wt(b, 'why')
    lane(c, LX0, LX1, 1000, 'carpet', 1, T)
    x, v = slide(u, LX0 + 60, 520, 210)
    puck(c, x, 1000, .85, squash=math.sin(math.pi * seg(u, 520 / 210, 520 / 210 + .25)))
    vel_arrow(c, x + 75, 925, v, 520)
    km = seg(u, .1, .7)
    magnifier(c, lerp(1020, x + 60, eout(km)), lerp(500, 900, eout(km)), .75 + .05 * math.sin(T * 2), km * .9)
    pill(c, 'ON THE AP PHYSICS EXAM', W / 2, 330, 46, GOLD, INK, seg(u, tt - .5, tt - .1), .6 + .4 * back(seg(u, tt - .5, tt)))
    kw = seg(u, tw_ - .25, tw_ + .15)
    text(c, 'WHY DOES IT SLOW?', W / 2, 520, fit(c, 'WHY DOES IT SLOW?', 100, 860), CREAM, kw, outline=14, sc=.6 + .4 * back(kw))

def sc_carpet(c, u, D, b, T):
    tc, th, tf = wt(b, 'carpet'), wt(b, 'hard'), wt(b, 'fast')
    k = seg(u, 0, .4)
    text(c, 'ON CARPET', W / 2, 330, 72, light(CARPET_C, .35), k, outline=12, sc=.7 + .3 * back(k))
    lane(c, LX0, LX1, 860, 'carpet', 1, T, 'CARPET')
    t0 = tc - .1; ts = max(tf - t0, 1.5); v0 = 2 * CSTOP / ts
    x, v = run_puck(c, LX0, LX1, 860, u - t0, v0, v0 / ts, 1, fk=.4 + .6 * seg(u, th - .3, th + .1))
    label(c, 'BIG friction', 540, 520, RED, seg(u, th - .3, th + .1), 46, CREAM)
    kf = seg(u, tf - .3, tf + .1)
    label(c, 'stops fast', x, 1040, CREAM, kf, 40)
    if kf > 0: c.save(); c.set_source_rgba(*RED, .8 * kf); c.set_line_width(5); c.move_to(x, 760); c.line_to(x, 905); c.stroke(); c.restore()

def lanes_stack(c, T, a_c=1., a_i=1., a_n=1.):
    pass

def sc_ice(c, u, D, b, T):
    ti, tt, tg = wt(b, 'ice'), wt(b, 'tiny'), wt(b, 'farther')
    k = seg(u, 0, .4)
    text(c, 'ON SMOOTH ICE', W / 2, 330, 72, ICE_C, k, outline=12, sc=.7 + .3 * back(k))
    # carpet lane recap (puck already stopped)
    lane(c, LX0, LX1, 560, 'carpet', .75, T, 'CARPET')
    xc = LX0 + 110 + CSTOP; puck(c, xc, 560, .8, .75)
    c.save(); c.set_source_rgba(*RED, .6); c.set_line_width(4); c.move_to(xc, 480); c.line_to(xc, 600); c.stroke(); c.restore()
    lane(c, LX0, LX1, 900, 'ice', 1, T, 'ICE')
    t0 = ti - .3
    x, v = run_puck(c, LX0, LX1, 900, u - t0, 520, 190, 1, fk=.25)
    label(c, 'TINY friction', 540, 790, SKYBLUE, seg(u, tt - .3, tt + .1), 44)
    kg = seg(u, tg - .3, tg + .1)
    if kg > 0:
        arrow(c, xc + 10, 650, xc + 10 + (min(x, 900) - xc - 10) * eout(kg), 650, GREEN_OK, 8, kg, head=24)
        label(c, 'glides farther', 540, 1060, GREEN_OK, kg, 40)

def sc_none(c, u, D, b, T):
    tn, tne = wt(b, 'nothing'), wt(b, 'never')
    k = seg(u, 0, .4)
    text(c, 'NO FRICTION', W / 2, 330, 72, light(TEAL, .4), k, outline=12, sc=.7 + .3 * back(k))
    lane(c, LX0, LX1, 520, 'carpet', .55, T, 'CARPET', .8)
    xc = LX0 + 110 + CSTOP; puck(c, xc, 520, .7, .55)
    lane(c, LX0, LX1, 720, 'ice', .65, T, 'ICE', .8)
    xi, _ = slide(9, LX0 + 110, 520, 190); puck(c, min(xi, LX1 - 70), 720, .7, .65)
    lane(c, LX0, LX1, 950, 'none', 1, T, 'NO FRICTION')
    run_puck(c, LX0, LX1, 950, u + .6, 360, 0, 1, wrap=True, ghosts=3)
    kn = seg(u, tne - .3, tne + .1)
    label(c, 'never slows down', 540, 1090, GREEN_OK, kn, 44)
    if kn > 0:
        for i in range(8):
            an = i * math.pi / 4 + T; spark(c, 540 + math.cos(an) * 240, 1090 + math.sin(an) * 40, 4, GREEN_OK, kn * (.5 + .5 * math.sin(T * 6 + i)))

def sc_title(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 600); c.scale(.72 + .18 * k, .72 + .18 * k)
    g = cairo.RadialGradient(0, 0, 20, 0, 0, 560); g.add_color_stop_rgba(0, *GOLD, .22 * clamp(k)); g.add_color_stop_rgba(1, *GOLD, 0)
    c.set_source(g); c.arc(0, 0, 560, 0, 2 * math.pi); c.fill()
    card(c, -480, -260, 960, 540, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, "NEWTON'S FIRST LAW", 0, -130, fit(c, "NEWTON'S FIRST LAW", 70, 860), SOFT, clamp(k * 2), spacing=3)
    text(c, 'INERTIA', 0, 10, 150, GOLD, clamp(k * 2), spacing=8)
    text(c, 'velocity stays constant', 0, 120, 46, CREAM, seg(u, .4, .8), 'xbold')
    text(c, 'unless a net force acts', 0, 190, 46, GOLD, seg(u, .7, 1.1), 'xbold')
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 540 + 30 * math.sin(T * 3 + i)
        a = .7 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i))
        spark(c, W / 2 + math.cos(ang) * rr * .95, 600 + math.sin(ang) * rr * .62, 5, (GOLD, SKYBLUE, GREEN_OK)[i % 3], a)
    m = seg(u, .3, .8)
    if m > .01:
        lane(c, 140, 940, 1080, 'none', m, T)
        x = 140 - 130 + ((300 + (T - b['t0']) * 300) % 1060)
        mf = m * clamp((960 - x) / 140) * clamp((x - 120) / 140)
        puck(c, x, 1080, .7, mf); vel_arrow(c, x + 60, 1015, 1, 1, mf, L=130)

def rule_rows(c, x, y, a, T, k1=1., k2=1., size=48):
    if k1 > 0:
        puck(c, x - 230, y + 10, .55, a * k1)
        text(c, 'at rest', x - 140, y, size, CREAM, a * k1, 'xbold', align='left')
        text(c, '→ stays at rest', x + 60, y, size, GREEN_OK, a * k1, 'xbold', align='left')
    if k2 > 0:
        puck(c, x - 230, y + 120, .55, a * k2); arrow(c, x - 200, y + 82, x - 150, y + 82, VEL, 6, a * k2, head=16)
        text(c, 'moving', x - 140, y + 110, size, CREAM, a * k2, 'xbold', align='left')
        text(c, '→ same velocity', x + 60, y + 110, size, GREEN_OK, a * k2, 'xbold', align='left')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    tz, tv = wt(b, 'zero'), wt(b, 'velocity')
    c.save(); c.translate(W / 2, 680); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -680)
    card(c, 90, 360, 900, 700, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 360, 38, GOLD, INK, clamp(k * 1.5))
    kz = seg(u, tz - .3, tz + .2)
    text(c, 'Net force = 0', W / 2, 500, 72, CREAM, kz, sc=.7 + .3 * back(kz))
    kv = seg(u, tv - .3, tv + .2)
    arrow(c, W / 2, 540, W / 2, 610, GOLD, 10, kv, head=28)
    text(c, 'constant velocity', W / 2, 690, 72, GOLD, kv, sc=.7 + .3 * back(kv))
    rule_rows(c, 470, 820, 1, T, seg(u, tv + .2, tv + .6), seg(u, tv + .5, tv + .9), 42)
    c.restore()

def sc_callback(c, u, D, b, T):
    td, tc = wt(b, 'dont'), wt(b, 'change')
    k = seg(u, 0, .4)
    k1 = seg(u, td - .3, td + .1); k2 = seg(u, tc - .3, tc + .1)
    text(c, "FORCES DON'T KEEP THINGS MOVING", W / 2, 330, fit(c, "FORCES DON'T KEEP THINGS MOVING", 60, 880), CREAM, k1 * (1 - .5 * k2), outline=10)
    text(c, 'THEY CHANGE MOTION', W / 2, 425, fit(c, 'THEY CHANGE MOTION', 80, 860), GOLD, k2, outline=12, sc=.6 + .4 * back(k2))
    law_cards(c, T, clamp(k * 2), hl=1 - k2, dim=0., sc=.8 + .1 * eout(k), cy=780)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    Ts = min(T, b['t0'] + 1.3)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 100, 290, 880, 520, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 290, 36, GOLD, INK, a)
    text(c, "Newton's first law", W / 2, 395, 50, GOLD, a, 'black')
    text(c, 'Net force = 0  →  constant velocity', W / 2, 475, fit(c, 'Net force = 0  →  constant velocity', 48, 800), CREAM, a, 'black')
    lane(c, 170, 910, 680, 'none', a, Ts)
    for i in range(4):
        xx = 260 + i * 190
        puck(c, xx, 680, .55, a * (.3 + .7 * (i == 3)))
        arrow(c, xx + 50, 630, xx + 130, 630, VEL, 7, a * (.4 + .6 * (i == 3)), head=20)
    text(c, 'same speed, same direction', W / 2, 770, 38, SOFT, a, 'xbold')
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 935, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next physics test', W / 2, 1020, 56, light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free physics questions → link in bio'
    text(c, hub, W / 2, 1120, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

SCENES = {'hook': sc_hook, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'carpet': sc_carpet, 'ice': sc_ice,
          'none': sc_none, 'title': sc_title, 'rule': sc_rule, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'hook': .05, 'big': .05, 'answer': .25, 'hook2': .05, 'carpet': .3, 'ice': .35, 'none': .4, 'title': .7, 'rule': .35, 'callback': .2, 'cta': 1.9}
NOCAP = {'title', 'cta'}
LEAD = {'hook': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'hook': RED, 'big': TEAL, 'answer': GOLD, 'hook2': GOLD, 'carpet': RED, 'ice': SKYBLUE, 'none': TEAL, 'title': GOLD,
        'rule': GOLD, 'callback': TEAL, 'cta': SKYBLUE}
REHOOK = {'big': 0.0, 'answer': 0.0, 'hook2': 0.0, 'carpet': 0.0, 'ice': 0.0, 'none': 0.0, 'title': 0.0, 'rule': 0.0, 'callback': 0.0}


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
EMPH = {'puck', 'force', 'friction', 'zero', 'net', 'speed', 'direction', 'ap', 'physics', 'why', 'slow', 'carpet', 'hard', 'fast', 'ice', 'tiny', 'farther', 'nothing', 'never', 'velocity', 'change', 'motion', 'exam', 'laws', 'first'}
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
