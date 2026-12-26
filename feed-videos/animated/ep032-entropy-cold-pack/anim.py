"""Episode 032 — Entropy and Gibbs free energy: the instant cold pack (AP Chem Unit 9; format B, misconception-first; normal look; no faces or names). Polished motion-graphics look, drawn with Cairo.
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

# ================================================================ EPISODE 032 — Entropy & Gibbs free energy: the instant cold pack (format B, misconception-first). No faces, no names.
SKYBLUE = (0.42, 0.70, 1.0); SOFT = (0.80, 0.85, 0.93); GREEN_OK = (0.45, 0.88, 0.50)
ICE, ICE_D = (0.70, 0.88, 1.0), (0.30, 0.52, 0.78)
PACK, PACK_D = (0.90, 0.93, 0.98), (0.52, 0.60, 0.74)          # pouch plastic
WATER = (0.36, 0.62, 0.95)
HEATC = (1.0, 0.56, 0.30)                                       # heat / enthalpy colour (orange)
SPRC = TEAL                                                     # spread / entropy colour
CAT_C, CAT_D = (0.40, 0.80, 0.74), (0.14, 0.42, 0.38)           # NH4+ ions (teal)
AN_C, AN_D = (0.97, 0.50, 0.42), (0.62, 0.20, 0.17)             # NO3- ions (coral)
AP_LABEL = 'AP CHEM · UNIT 9'
PX, PY = 540, 860                                               # cold-pack centre in the opening scene

_IR = np.random.default_rng(4)
IONS = []
for j in range(4):
    for i in range(6):
        IONS.append(dict(gx=(i - 2.5) * 34, gy=(j - 1.5) * 34, cat=(i + j) % 2 == 0,
                         sx=_IR.uniform(-1, 1), sy=_IR.uniform(-1, 1), ph=_IR.uniform(0, 6.3)))

def ions(c, cx, cy, k, a, rw, rh, T, s=1.):
    """24 ions: k=0 ordered crystal (grid), k=1 spread through a rw x rh region, with gentle wobble"""
    if a <= .01: return
    ke = ease(k)
    for d in IONS:
        x = lerp(d['gx'] * s, d['sx'] * rw / 2, ke) + math.sin(T * 2.1 + d['ph']) * 8 * ke
        y = lerp(d['gy'] * s, d['sy'] * rh / 2, ke) + math.cos(T * 1.7 + d['ph']) * 8 * ke
        col, dk = (CAT_C, CAT_D) if d['cat'] else (AN_C, AN_D)
        sphere(c, cx + x, cy + y, 15 * s, col, dk, a)

def heat_arrow(c, x0, y0, x1, y1, T, a, wd=12):
    """wavy heat arrow drawn from (x0,y0) to (x1,y1)"""
    if a <= .01: return
    ang = math.atan2(y1 - y0, x1 - x0); L = math.hypot(x1 - x0, y1 - y0); nx, ny = -math.sin(ang), math.cos(ang)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    pts = []
    for i in range(41):
        q = i / 40; w = math.sin(q * 3 * 2 * math.pi - T * 6) * 12 * (1 - q * .7)
        pts.append((x0 + (x1 - x0) * q * .85 + nx * w, y0 + (y1 - y0) * q * .85 + ny * w))
    for colr, extra in ((tint(HEATC, .45), 6), (HEATC, 0)):
        c.set_source_rgba(*colr, a); c.set_line_width(wd + extra); c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.stroke()
    c.restore()
    arrow(c, pts[-1][0], pts[-1][1], x1, y1, HEATC, wd, a, head=wd * 2.6)

def cold_pack(c, x, y, a=1., frost=0., squeeze=0., burst=0., T=0., inside=0.):
    """generic instant cold pack pouch, centred (x,y). squeeze 0..1 pinches the middle; burst 0..1 = inner water pouch breaking;
    frost 0..1 = icy overlay + vapour; inside 0..1 = cutaway window showing the salt dissolving into ions"""
    if a <= .01: return
    w, h = 360, 470
    c.save(); c.translate(x, y); c.push_group()
    contact(c, 0, h / 2 + 30, w * 1.15, .55)
    pin = 26 * math.sin(math.pi * clamp(squeeze))
    c.new_path(); c.move_to(-w / 2 + 14, -h / 2 + 40)
    c.curve_to(-w / 2 - 6 + pin, -h / 6, -w / 2 - 6 + pin, h / 6, -w / 2 + 14, h / 2 - 40)
    c.line_to(w / 2 - 14, h / 2 - 40)
    c.curve_to(w / 2 + 6 - pin, h / 6, w / 2 + 6 - pin, -h / 6, w / 2 - 14, -h / 2 + 40); c.close_path(); body = c.copy_path()
    g = cairo.LinearGradient(-w / 2, 0, w / 2, 0)
    g.add_color_stop_rgb(0, *tint(PACK, .86)); g.add_color_stop_rgb(.35, *light(PACK, .5)); g.add_color_stop_rgb(1, *PACK_D)
    c.set_source(g); c.fill()
    for yy in (-h / 2 + 4, h / 2 - 44):                                   # crimped seals
        rrect(c, -w / 2 + 8, yy, w - 16, 40, 8)
        gg = cairo.LinearGradient(0, yy, 0, yy + 40); gg.add_color_stop_rgb(0, *light(PACK, .3)); gg.add_color_stop_rgb(1, *tint(PACK_D, 1.05))
        c.set_source(gg); c.fill()
        c.set_source_rgba(*tint(PACK_D, .8), .6); c.set_line_width(2)
        for i in range(17):
            xx = -w / 2 + 22 + i * (w - 44) / 16; c.move_to(xx, yy + 8); c.line_to(xx, yy + 32)
        c.stroke()
    c.append_path(body); c.set_source_rgb(*tint(PACK_D, .8)); c.set_line_width(4); c.stroke()
    # label band
    rrect(c, -w / 2 + 40, -96, w - 80, 120, 18); c.set_source_rgba(*SKYBLUE, .92); c.fill()
    text(c, 'COLD', 0, -38, 52, (1, 1, 1), 1, 'black', spacing=4)
    text(c, 'PACK', 0, 10, 40, light(SKYBLUE, .75), 1, 'xbold', spacing=8)
    # inner water pouch (visible through plastic) until it bursts
    if burst < 1:
        c.save(); c.translate(0, 120); c.scale(1 + .25 * burst, 1 - .5 * burst)
        rrect(c, -110, -40, 220, 80, 30); c.set_source_rgba(*WATER, .45 * (1 - burst)); c.fill_preserve()
        c.set_source_rgba(*light(WATER, .4), .7 * (1 - burst)); c.set_line_width(3); c.stroke(); c.restore()
    if 0 < burst < 1:
        for i in range(10):
            ang = i * 2 * math.pi / 10; rr = 30 + 150 * eout(burst)
            spark(c, math.cos(ang) * rr, 120 + math.sin(ang) * rr * .5, 6, WATER, 1 - burst)
    # highlight
    c.save(); c.translate(-w * .28, -h * .05); c.scale(.25, 1); c.arc(0, 0, 110, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(1, 1, 1, .16); c.fill()
    # frost
    if frost > .01:
        c.save(); c.append_path(body); c.clip()
        fg = cairo.LinearGradient(0, h / 2, 0, -h / 2); fg.add_color_stop_rgba(0, *ICE, .55 * frost); fg.add_color_stop_rgba(clamp(frost), *ICE, .25 * frost); fg.add_color_stop_rgba(1, *ICE, 0)
        c.paint() if False else None
        c.set_source(fg); c.paint()
        rng = np.random.default_rng(2)
        for i in range(70):
            fx, fy = rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2)
            if (h / 2 - fy) / h > frost * 1.1: continue
            r = rng.uniform(2, 6); c.arc(fx, fy, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .7 * frost); c.fill()
        c.restore()
        for i in range(5):                                               # cold vapour wisps
            q = ((T * .35 + i / 5) % 1)
            vx = -w / 2 + 40 + i * (w - 80) / 4 + math.sin(T + i) * 14; vy = -h / 2 - 10 - q * 160
            rg = cairo.RadialGradient(vx, vy, 0, vx, vy, 46); rg.add_color_stop_rgba(0, 1, 1, 1, .22 * frost * math.sin(math.pi * q)); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
            c.set_source(rg); c.arc(vx, vy, 46, 0, 2 * math.pi); c.fill()
    # cutaway window: salt dissolving inside
    if inside > .01:
        R = 150 * back(clamp(inside * 1.3), 1.4)
        c.save(); c.translate(0, 130)
        c.arc(0, 0, R + 10, 0, 2 * math.pi); c.set_source_rgba(*CREAM, .95); c.fill()
        c.arc(0, 0, R, 0, 2 * math.pi); c.clip()
        wg = cairo.LinearGradient(0, -R, 0, R); wg.add_color_stop_rgb(0, *tint(WATER, .55)); wg.add_color_stop_rgb(1, *tint(WATER, .3)); c.set_source(wg); c.paint()
        ions(c, 0, 0, clamp((inside - .25) / .75), 1, 2 * R * .8, 2 * R * .8, T, .8)
        c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def thermo(c, x, y, level, a=1., h=300):
    """thermometer, bulb at (x, y). level 0..1 (1 = warm)."""
    if a <= .01: return
    col = mix(SKYBLUE, RED, clamp(level))
    c.save(); c.push_group()
    rrect(c, x - 24, y - h, 48, h, 24); c.set_source_rgba(*CREAM, .95); c.fill()
    c.arc(x, y, 40, 0, 2 * math.pi); c.set_source_rgba(*CREAM, .95); c.fill()
    hh = (h - 40) * clamp(level) + 20
    rrect(c, x - 11, y - hh, 22, hh, 11); c.set_source_rgb(*col); c.fill()
    sphere(c, x, y, 28, col, tint(col, .5))
    c.set_source_rgba(*INK, .35); c.set_line_width(3)
    for i in range(5):
        yy = y - 70 - i * (h - 100) / 4; c.move_to(x + 24, yy); c.line_to(x + 40, yy)
    c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def pack_scene(c, T, t, a=1., inside=0., heat=0., lab=1.):
    """opening scene. t = seconds since the squeeze. squeeze 0-.7 s, burst .5-1.1 s, frost grows 1.0-3.2 s"""
    sq = seg(t, 0, .7); bu = seg(t, .5, 1.1); fr = ease(seg(t, .9, 3.2))
    jig = math.sin(t * 40) * 6 * (1 - seg(t, .5, 1.0)) if t < 1 else 0
    # squeeze arrows (no hands): two rounded pads press in from the sides
    pa = a * (1 - seg(t, .8, 1.2))
    if pa > .01:
        d = 60 * math.sin(math.pi * sq)
        arrow(c, PX - 330 + d, PY, PX - 210 + d, PY, SOFT, 16, pa); arrow(c, PX + 330 - d, PY, PX + 210 - d, PY, SOFT, 16, pa)
    cold_pack(c, PX + jig, PY, a, fr, sq, bu, T, inside)
    thermo(c, 880, 1080, 1 - .8 * fr, a * lab)
    text(c, 'COLD', 880, 1160, 34, light(SKYBLUE, .3), a * lab * seg(fr, .6, 1), 'black')
    if heat > .01:
        for k, (x0, y0, x1, y1) in enumerate(((120, 640, 330, 760), (120, 1060, 330, 960), (960, 640, 760, 760))):
            heat_arrow(c, x0, y0, x1, y1, T + k, a * heat)
        pill(c, 'HEAT IN', 180, 560, 36, HEATC, INK, a * heat, .7 + .3 * back(heat), 'black', 24)

def badge(c, a=1.):
    pill(c, AP_LABEL, W / 2, 282, 30, GOLD, INK, a, 1, 'xbold', 22)

def head(c, s, y, size, col, k, maxw=900):
    text(c, s, W / 2, y, fit(c, s, size, maxw), col, k, outline=12, sc=.65 + .35 * back(k))

def balance(c, cx, cy, ang, a=1., left=('HEAT', 'ΔH', HEATC), right=('SPREAD', 'ΔS', SPRC), s=1.):
    """two-pan balance: the whole picture (heat vs spread)"""
    if a <= .01: return
    c.save(); c.translate(cx, cy); c.scale(s, s); c.push_group()
    contact(c, 0, 250, 360, .5)
    c.new_path(); c.move_to(0, -10); c.line_to(-70, 240); c.line_to(70, 240); c.close_path()
    g = cairo.LinearGradient(-70, 0, 70, 0); g.add_color_stop_rgb(0, *light(SOFT, .2)); g.add_color_stop_rgb(1, *tint(SOFT, .6)); c.set_source(g); c.fill()
    rrect(c, -120, 232, 240, 26, 13); c.set_source_rgb(*tint(SOFT, .7)); c.fill()
    c.save(); c.rotate(ang)
    rrect(c, -330, -14, 660, 28, 14); c.set_source_rgb(*light(SOFT, .1)); c.fill()
    sphere(c, 0, 0, 22, GOLD, GOLD_D)
    for sx, (nm, sym, col) in ((-1, left), (1, right)):
        px = sx * 300
        c.save(); c.translate(px, 0); c.rotate(-ang)
        c.set_source_rgba(*SOFT, .8); c.set_line_width(4); c.move_to(0, 0); c.line_to(-90, 120); c.move_to(0, 0); c.line_to(90, 120); c.stroke()
        c.new_path(); c.move_to(-120, 120); c.curve_to(-100, 175, 100, 175, 120, 120); c.close_path()
        pg = cairo.LinearGradient(0, 120, 0, 170); pg.add_color_stop_rgb(0, *light(col, .3)); pg.add_color_stop_rgb(1, *tint(col, .6)); c.set_source(pg); c.fill()
        sphere(c, 0, 72, 56, col, tint(col, .5))
        text(c, sym, 0, 90, fit(c, sym, 50, 92), INK, 1, 'black')
        text(c, nm, 0, 225, 38, light(col, .3), 1, 'black', outline=8)
        c.restore()
    c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def beaker(c, cx, cy, w, h, a=1.):
    """glass beaker of water, centre (cx, cy); returns nothing. water fills the lower 80%"""
    if a <= .01: return
    c.save(); c.push_group()
    contact(c, cx, cy + h / 2 + 12, w * 1.1, .5)
    x0, y0 = cx - w / 2, cy - h / 2
    rrect(c, x0, y0 + h * .2, w, h * .8, 30)
    wg = cairo.LinearGradient(0, y0 + h * .2, 0, y0 + h); wg.add_color_stop_rgba(0, *WATER, .45); wg.add_color_stop_rgba(1, *tint(WATER, .6), .6)
    c.set_source(wg); c.fill()
    c.new_path(); c.move_to(x0 - 14, y0); c.line_to(x0, y0 + 20); c.line_to(x0, y0 + h - 30); c.curve_to(x0, y0 + h, x0, y0 + h, x0 + 30, y0 + h)
    c.line_to(x0 + w - 30, y0 + h); c.curve_to(x0 + w, y0 + h, x0 + w, y0 + h, x0 + w, y0 + h - 30); c.line_to(x0 + w, y0 + 20); c.line_to(x0 + w + 14, y0)
    c.set_source_rgba(*light(SOFT, .3), .85); c.set_line_width(7); c.stroke()
    c.rectangle(x0 + 22, y0 + 40, 14, h - 90); c.set_source_rgba(1, 1, 1, .16); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

def bar(c, x, y0, val, col, lab, sub, a, k=1., wd=150, scale=11):
    """vertical bar from baseline y0: val > 0 goes up, val < 0 goes down"""
    if a <= .01: return
    hgt = abs(val) * scale * eout(k)
    top = y0 - hgt if val > 0 else y0
    if hgt > 1:
        rrect(c, x - wd / 2, top, wd, hgt, 18)
        g = cairo.LinearGradient(x - wd / 2, 0, x + wd / 2, 0); g.add_color_stop_rgba(0, *light(col, .2), a); g.add_color_stop_rgba(1, *tint(col, .7), a)
        c.set_source(g); c.fill()
    text(c, lab, x, (y0 - hgt - 22) if val > 0 else (y0 - 22), 52, light(col, .3), a * clamp(k * 3), 'black', outline=8)
    text(c, sub, x, (y0 + 50) if val > 0 else (y0 + hgt + 52), 34, SOFT, a * clamp(k * 3), 'xbold')

# ---------------------------------------------------------------- scenes
def sc_moment(c, u, D, b, T):
    """everyday moment: squeeze -> inner pouch bursts -> the pack frosts over and the thermometer drops"""
    ti, to = wt(b, 'icy'), wt(b, 'own')
    badge(c)
    head(c, 'ICY COLD', 400, 110, light(SKYBLUE, .3), max(.001, back(seg(u, -.4, .25))) if u < .25 else 1)
    kk = seg(u, ti - .2, ti + .2)
    head(c, 'ON ITS OWN', 492, 64, CREAM, kk)
    pack_scene(c, T, u + .15)
    ke = seg(u, to + .1, to + .45)
    pill(c, 'ENTROPY', W / 2, 1185, 34, SOFT, INK, ke, .7 + .3 * back(ke), 'black', 24)

def sc_why(c, u, D, b, T):
    """same scene, no cut: a window opens into the pack; heat flows in; the salt spreads out as ions"""
    tw2, td, th, te = wt(b, 'why'), wt(b, 'dissolving'), wt(b, 'heat'), wt(b, 'entropy')
    t0 = b['t0'] - B_T0['moment']
    badge(c)
    head(c, "HERE'S WHY", 400, 84, GOLD, seg(u, tw2 - .45, tw2))
    pack_scene(c, T, 9, 1, inside=seg(u, td - .3, te + .6), heat=seg(u, th - .3, th + .2), lab=1)
    kq = seg(u, te - .1, te + .3)
    pill(c, 'SPREADS OUT', W / 2, 492, 40, SPRC, INK, kq, .7 + .3 * back(kq), 'black', 26)
    pill(c, 'ENTROPY', W / 2, 1185, 34, SOFT, INK, 1, 1, 'black', 24)

def sc_bridge(c, u, D, b, T):
    tw_, te = wt(b, 'what'), wt(b, 'entropy')
    badge(c)
    c.save(); c.translate(540, 980); s = 1 - .25 * ease(seg(u, 0, .6)); c.scale(s, s); c.translate(-540, -980)
    pack_scene(c, T, 9, 1 - .55 * ease(seg(u, 0, .6)), inside=1, lab=0)
    c.restore()
    head(c, 'WHAT IS', 390, 70, SOFT, seg(u, tw_ - .3, tw_ + .1))
    head(c, 'ENTROPY?', 520, 150, GOLD, seg(u, te - .3, te + .1))

def sc_big(c, u, D, b, T):
    """misconception first: 'a change must release heat' fails -> the whole picture: two drivers, heat and spread"""
    tr, th, ts, td = wt(b, 'release'), wt(b, 'happen'), wt(b, 'spreading'), wt(b, 'drive')
    k = seg(u, 0, .35)
    pill(c, 'THE BIG PICTURE', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    k1 = seg(u, tr - .3, tr + .15)
    head(c, 'MUST RELEASE HEAT?', 415, 80, CREAM, k1)
    ks = seg(u, th - .1, th + .35)
    if ks > 0:
        strike(c, 150, 930, 395, ks)
    sh = shake(u, th, .4, 8)
    kb = seg(u, ts - .4, ts + .1)
    ang = .08 * math.sin(T * 1.4) * kb
    c.save(); c.translate(sh, 0)
    balance(c, 540, 700, ang, .35 + .65 * kb, s=.95)
    c.restore()
    kd = seg(u, td - .3, td + .1)
    pill(c, 'TWO DRIVERS', W / 2, 545, 44, GOLD, INK, kd, .6 + .4 * back(kd), 'black', 28)

def sc_answer(c, u, D, b, T):
    ts, te, tf = wt(b, 'spreading'), wt(b, 'entropy'), wt(b, 'favored')
    k = seg(u, 0, .3)
    head(c, 'ENTROPY = SPREAD', 370, 96, GOLD, seg(u, te - .3, te + .1) if te > .3 else k)
    for x, nm, kk in ((300, 'LOW ENTROPY', 0.), (780, 'HIGH ENTROPY', 1.)):
        card(c, x - 215, 480, 430, 520, k * .85, CARD, light(SPRC if kk else SOFT, .05), 40)
        text(c, nm, x, 545, 36, light(SPRC, .3) if kk else SOFT, k, 'black', spacing=1)
        c.save(); c.rectangle(x - 200, 570, 400, 420); c.clip()
        ions(c, x, 780, kk * seg(u, ts - .3, ts + .8) if kk else 0, k, 330, 330, T, .95)
        c.restore()
    ka = seg(u, ts - .1, ts + .3)
    arrow(c, 500, 760, 580, 760, GOLD, 14, ka)
    kf = seg(u, tf - .3, tf + .1)
    pill(c, 'FAVORED', 780, 1070, 46, GREEN_OK, INK, kf, .6 + .4 * back(kf), 'black', 30)
    check(c, 950, 1070, 1.0, GREEN_OK, kf)

def sc_hook2(c, u, D, b, T):
    te, th, ts = wt(b, 'exam'), wt(b, 'heat'), wt(b, 'spread')
    pill(c, 'ON THE AP CHEM EXAM', W / 2, 300, 44, GOLD, INK, seg(u, 0, .3), .6 + .4 * back(seg(u, 0, .4)))
    kh, ks = seg(u, th - .25, th + .15), seg(u, ts - .3, ts + .1)
    text(c, 'HEAT', 290, 470, 100, HEATC, kh, 'black', outline=12, sc=.6 + .4 * back(kh))
    text(c, 'vs', W / 2, 462, 56, SOFT, seg(u, th + .2, th + .5), 'xbold')
    text(c, 'SPREAD', 790, 470, 100, SPRC, ks, 'black', outline=12, sc=.6 + .4 * back(ks))
    ang = .2 * math.sin(T * 1.6) * seg(u, th, th + .5)
    balance(c, 540, 700, ang, seg(u, 0, .4))

def sc_title(c, u, D, b, T):
    """title card (no captions)"""
    tg, twg = wt(b, 'gibbs'), wt(b, 'weighs')
    k = back(seg(u, 0, .45), 1.6)
    c.save(); c.translate(W / 2, 760); c.scale(.8 + .16 * k, .8 + .16 * k); c.translate(-W / 2, -760)
    card(c, 60, 300, 960, 900, clamp(k * 1.5), CARD, GOLD, r=44)
    text(c, 'ENTROPY & FREE ENERGY', W / 2, 395, 44, SOFT, clamp(k * 2), spacing=3)
    text(c, 'GIBBS', W / 2, 530, 150, GOLD, clamp(k * 2), spacing=6)
    kf = seg(u, twg - .3, twg + .2)
    text(c, 'ΔG = ΔH − TΔS', W / 2, 670, 96, CREAM, max(.35 * clamp(k), kf), 'black', sc=.85 + .15 * back(kf))
    text(c, 'weighs heat against spread', W / 2, 745, 40, SOFT, kf, 'semi')
    balance(c, 540, 880, .12 * math.sin(T * 1.6), clamp(k * 1.5), s=.7)
    c.restore()
    for i in range(16):
        ang = i * 2 * math.pi / 16 + T * .4; rr = 560 + 30 * math.sin(T * 3 + i)
        spark(c, W / 2 + math.cos(ang) * rr * .92, 760 + math.sin(ang) * rr, 5, (GOLD, SKYBLUE, HEATC)[i % 3], .6 * seg(u, .2, .6) * (.5 + .5 * math.sin(T * 5 + i)))

def sc_gibbs(c, u, D, b, T):
    d0, d1, d2, tm, tn, tf = wt(b, 'delta', 0), wt(b, 'delta', 1), wt(b, 'delta', 2), wt(b, 'minus'), wt(b, 'negative'), wt(b, 'favored')
    k = seg(u, 0, .3)
    pill(c, 'GIBBS FREE ENERGY', W / 2, 300, 40, CREAM, INK, k, .7 + .3 * back(k))
    card(c, 80, 400, 920, 420, k * .9, CARD, light(GOLD, .1), 40)
    parts = [('ΔG', 195, GOLD, d0, 'free energy'), ('=', 330, SOFT, d0 + .5, ''), ('ΔH', 460, HEATC, d1, 'heat'),
             ('−', 590, SOFT, tm, ''), ('T', 680, SKYBLUE, tm + .3, 'temp'), ('ΔS', 820, SPRC, d2, 'spread')]
    for s, x, col, t, sub in parts:
        kk = seg(u, t - .3, t + .1)
        text(c, s, x, 640, 100, col, kk, 'black', outline=10, sc=.6 + .4 * back(kk))
        if sub: text(c, sub, x, 730, 36, light(col, .3), kk, 'xbold')
    kn = seg(u, tn - .3, tn + .1)
    pill(c, 'ΔG < 0  →  FAVORED', W / 2, 940, 58, GREEN_OK, INK, kn, .6 + .4 * back(kn), 'black', 36)
    kf = seg(u, tf - .2, tf + .2)
    check(c, W / 2, 1075, 1.6, GREEN_OK, kf)
    for j in range(10):
        if kf > 0:
            ang = j * 2 * math.pi / 10 + T; rr = 70 + 60 * eout(kf)
            spark(c, W / 2 + math.cos(ang) * rr, 1075 + math.sin(ang) * rr * .6, 5, GREEN_OK, (1 - kf) * .8 + .2)

def sc_pack(c, u, D, b, T):
    tc, td, tp, ts = wt(b, 'cold'), wt(b, 'delta'), wt(b, 'positive'), wt(b, 'soaks')
    k = seg(u, 0, .3)
    head(c, 'COLD PACK', 340, 76, light(SKYBLUE, .3), k)
    kp = seg(u, tp - .3, tp + .1)
    head(c, 'ΔH > 0', 440, 100, HEATC, max(.001, kp))
    beaker(c, 540, 830, 420, 440, k)
    ions(c, 540, 900, .55 + .1 * math.sin(T), k, 320, 240, T, .9)
    kh = seg(u, ts - .6, ts + .3)
    for i, (x0, y0, x1, y1) in enumerate(((90, 700, 300, 800), (90, 1000, 300, 920), (990, 700, 780, 800), (990, 1000, 780, 920))):
        heat_arrow(c, x0, y0, x1, y1, T + i, kh)
    ks = seg(u, ts - .3, ts + .1)
    pill(c, 'HEAT SOAKS IN', W / 2, 1160, 44, HEATC, INK, ks, .6 + .4 * back(ks), 'black', 28)
    thermo(c, 930, 1120, .75 - .55 * ks, k, h=250)

def sc_spread(c, u, D, b, T):
    ti, tsp, te, tu = wt(b, 'ions'), wt(b, 'spread'), wt(b, 'entropy'), wt(b, 'up')
    k = seg(u, 0, .3)
    head(c, 'IONS SPREAD OUT', 340, 80, light(SPRC, .3), k)
    ku = seg(u, tu - .3, tu + .1)
    head(c, 'ΔS > 0', 440, 100, SPRC, max(.001, ku))
    beaker(c, 540, 830, 560, 460, k)
    c.save(); c.rectangle(270, 700, 540, 360); c.clip()
    ions(c, 540, 880, seg(u, ti - .2, tsp + .9), k, 480, 300, T, 1.0)
    c.restore()
    kl = seg(u, ti - .2, ti + .2)
    pill(c, 'NH₄⁺', 240, 590, 36, CAT_C, INK, kl, .7 + .3 * back(kl), 'black', 22)
    pill(c, 'NO₃⁻', 840, 590, 36, AN_C, INK, kl, .7 + .3 * back(kl), 'black', 22)
    arrow(c, 940, 1150, 940, 1150 - 160 * eout(ku), SPRC, 16, ku)
    text(c, 'ENTROPY UP', 760, 1150, 40, light(SPRC, .3), ku, 'black', outline=8)

def sc_wins(c, u, D, b, T):
    tsp, tw_, tn = wt(b, 'spread'), wt(b, 'wins'), wt(b, 'negative')
    k = seg(u, 0, .3)
    kw = seg(u, tw_ - .3, tw_ + .1)
    head(c, 'SPREAD WINS', 340, 104, SPRC, max(.001, kw))
    # balance tips toward spread (right side down)
    ang = .20 * ease(seg(u, tsp - .2, tw_ + .3))
    balance(c, 540, 470, ang, k, left=('HEAT', 'ΔH', HEATC), right=('SPREAD', 'TΔS', SPRC), s=.62)
    y0 = 850
    c.set_source_rgba(*SOFT, .5 * k); c.set_line_width(4); c.move_to(140, y0); c.line_to(940, y0); c.stroke()
    bar(c, 260, y0, 7, HEATC, 'ΔH', 'heat in (+)', k, seg(u, 0, .6), scale=24)
    bar(c, 540, y0, -9, SPRC, '−TΔS', 'spread (−)', k, seg(u, tsp - .3, tw_ + .2), scale=24)
    kn = seg(u, tn - .4, tn + .2)
    bar(c, 820, y0, -2, GREEN_OK, 'ΔG', 'negative', kn, kn, scale=24)
    pill(c, 'ΔG < 0  →  FAVORED', W / 2, 1200, 44, GREEN_OK, INK, seg(u, tn, tn + .35), .7 + .3 * back(seg(u, tn, tn + .35)), 'black', 28)

def sc_callback(c, u, D, b, T):
    ts, tw_, tn = wt(b, 'squeeze'), wt(b, 'watching'), wt(b, 'win')
    badge(c, seg(u, 0, .3))
    head(c, 'ICY COLD', 400, 96, light(SKYBLUE, .3), seg(u, 0, .3))
    k2 = seg(u, tn - .4, tn + .1)
    head(c, '= ENTROPY WINNING', 492, 66, GOLD, k2)
    pack_scene(c, T, u + .1, 1, inside=seg(u, tw_ - .3, tw_ + .5), lab=1)

def mini(c, cx, cy, s, a=1.):
    balance(c, cx, cy, .16, a, left=('HEAT', 'ΔH', HEATC), right=('SPREAD', 'TΔS', SPRC), s=s)

def sc_cta(c, u, D, b, T):
    """end card: exam-rule card (C6) above the spoken SAVE CTA, Practice Hub line under it. Static after ~1.3 s."""
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 560); c.scale(.9 + .1 * k, .9 + .1 * k); c.translate(-W / 2, -560)
    card(c, 110, 250, 860, 680, a, CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 250, 36, GOLD, INK, a)
    text(c, 'ΔG = ΔH − TΔS', W / 2, 360, 72, GOLD, a, 'black')
    text(c, 'ΔG < 0 → favored', W / 2, 440, 58, CREAM, a, 'black')
    mini(c, W / 2, 555, .62, a)
    c.restore()
    ks = seg(u, .15, .5)
    text(c, 'Save this', W / 2, 1035, 104, CREAM, ks, outline=12, sc=.9 + .1 * back(ks))
    text(c, 'for your next chem exam', W / 2, 1118, fit(c, 'for your next chem exam', 56, 800, 'xbold'), light(SKYBLUE, .35), seg(u, .3, .6), 'xbold')
    kh = seg(u, .55, .9)
    hub = '10 free chemistry questions → link in bio'
    text(c, hub, W / 2, 1208, fit(c, hub, 46, 780, 'semi'), (0.74, 0.79, 0.87), kh, 'semi')

B_T0 = {'moment': 0.}
SCENES = {'moment': sc_moment, 'why': sc_why, 'bridge': sc_bridge, 'big': sc_big, 'answer': sc_answer, 'hook2': sc_hook2, 'title': sc_title,
          'gibbs': sc_gibbs, 'pack': sc_pack, 'spread': sc_spread, 'wins': sc_wins, 'callback': sc_callback, 'cta': sc_cta}
EXTRA = {'moment': .2, 'why': .2, 'bridge': .2, 'big': .3, 'answer': .3, 'hook2': .2, 'title': .8, 'gibbs': .4, 'pack': .3, 'spread': .4, 'wins': .5, 'callback': .4, 'cta': 1.6}
NOCAP = {'title', 'cta'}
LEAD = {'moment': 0.0}
_LEAD_DEFAULT = .08
GLOW = {'moment': SKYBLUE, 'why': SKYBLUE, 'bridge': GOLD, 'big': TEAL, 'answer': TEAL, 'hook2': GOLD, 'title': GOLD, 'gibbs': GOLD, 'pack': HEATC, 'spread': TEAL, 'wins': GREEN_OK, 'callback': SKYBLUE, 'cta': SKYBLUE}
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
EMPH = {'cold', 'icy', 'own', 'heat', 'entropy', 'spreading', 'spread', 'favored', 'exam', 'gibbs', 'delta', 'negative', 'positive', 'ions', 'up', 'wins', 'win', 'release'}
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
