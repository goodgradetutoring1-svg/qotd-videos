"""Episode 002 — limiting reagent (format B, mistake-first). Polished motion-graphics look, drawn with Cairo.
Usage: python3 anim.py stills | frames | render
"""
import json, math, os, sys, subprocess, re
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
BENCH = 1110                    # bench surface y (objects rest here)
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
def background(c, T, glow=TEAL):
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

# ---------------------------------------------------------------- characters
def blink(T, seed):
    p = 2.6 + (seed * 0.37) % 1.4; ph = (T + seed * 1.13) % p
    return .12 if ph < .11 else 1.0

def face(c, x, y, s, mood='calm', T=0, seed=0, look=0.0, a=1.):
    if s <= .01: return
    bl = blink(T, seed)
    c.save(); c.translate(x, y); c.scale(s, s)
    for ex in (-15, 15):
        if mood == 'happy':
            c.set_line_width(4.2); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*INK, a)
            c.arc(ex, -2, 7, math.pi * 1.12, math.pi * 1.88); c.stroke(); continue
        c.save(); c.translate(ex + look * 3, -3); c.scale(1, bl)
        c.set_source_rgba(*INK, a); c.arc(0, 0, 6.5, 0, 2 * math.pi); c.fill()
        if bl > .5: c.set_source_rgba(1, 1, 1, .9 * a); c.arc(-2, -2.5, 2.2, 0, 2 * math.pi); c.fill()
        c.restore()
    c.set_source_rgba(*INK, a); c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if mood == 'worried':
        c.move_to(-24, -17); c.line_to(-9, -13); c.stroke(); c.move_to(9, -13); c.line_to(24, -17); c.stroke()
        c.move_to(-7, 15); c.curve_to(-3, 10, 3, 10, 7, 15); c.stroke()
    elif mood == 'smug':
        c.move_to(-22, -15); c.line_to(-8, -12); c.stroke(); c.move_to(8, -12); c.line_to(22, -15); c.stroke()
        c.move_to(-8, 10); c.curve_to(-2, 15, 6, 14, 11, 7); c.stroke()
    elif mood == 'shock':
        c.arc(0, 13, 5.5, 0, 2 * math.pi); c.stroke()
    elif mood == 'happy':
        c.arc(0, 6, 9, .25, math.pi - .25); c.stroke()
    else:
        c.arc(0, 6, 7, .45, math.pi - .45); c.stroke()
    # cheeks
    c.set_source_rgba(1, .45, .45, .22 * a)
    for ex in (-25, 25): c.arc(ex, 8, 6, 0, 2 * math.pi); c.fill()
    c.restore()

def sphere(c, x, y, r, col, dark, a=1.):
    g = cairo.RadialGradient(x - r * .38, y - r * .42, r * .05, x, y, r * 1.08)
    g.add_color_stop_rgb(0, *light(col, .55)); g.add_color_stop_rgb(.35, *col); g.add_color_stop_rgb(1, *mix(col, dark, .75))
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(g); c.save(); c.clip_preserve()
    c.paint_with_alpha(a); c.restore()
    c.set_source_rgba(*tint(dark, .85), a); c.set_line_width(max(3, r * .09)); c.stroke()
    # rim light + spec
    c.set_source_rgba(1, 1, 1, .18 * a); c.set_line_width(r * .08); c.arc(x, y, r * .86, .1, 1.2); c.stroke()
    c.save(); c.translate(x - r * .38, y - r * .45); c.rotate(-.5); c.scale(1, .6)
    c.set_source_rgba(1, 1, 1, .55 * a); c.arc(0, 0, r * .2, 0, 2 * math.pi); c.fill(); c.restore()

def h2(c, x, y, s=1., mood='calm', T=0, seed=0, a=1., look=0.):
    r = 34 * s
    sphere(c, x - r * .78, y, r, H_C, H_D, a); sphere(c, x + r * .78, y, r, H_C, H_D, a)
    face(c, x, y + r * .05, s * .95, mood, T, seed, look, a)

def o2(c, x, y, s=1., mood='calm', T=0, seed=0, a=1., look=0.):
    r = 46 * s
    sphere(c, x - r * .76, y, r, O_C, O_D, a); sphere(c, x + r * .76, y, r, O_C, O_D, a)
    face(c, x, y + r * .05, s * 1.15, mood, T, seed, look, a)

def water(c, x, y, s=1., mood='happy', T=0, seed=0, a=1.):
    if s <= .01: return
    ro, rh = 46 * s, 28 * s
    for ang in (-52, 52):
        t = math.radians(ang - 90); sphere(c, x + math.cos(t) * ro * 1.05, y + math.sin(t) * ro * 1.05, rh, H_C, H_D, a)
    sphere(c, x, y, ro, O_C, O_D, a); face(c, x, y + 4 * s, s, mood, T, seed, 0, a)

def heap(c, cx, base, w, h, col, dark, mood, T, seed, sq=1., a=1., look=0.):
    c.save(); c.translate(cx, base); c.scale(1 / sq, sq)
    contact(c, 0, 4, w * 1.15, .55)
    hw = w / 2
    c.move_to(-hw, 0); c.curve_to(-hw * .78, -h * .55, -hw * .42, -h, 0, -h); c.curve_to(hw * .42, -h, hw * .78, -h * .55, hw, 0)
    c.curve_to(hw * .5, 10, -hw * .5, 10, -hw, 0); c.close_path()
    g = cairo.LinearGradient(-hw * .4, -h, hw * .3, 0); g.add_color_stop_rgb(0, *light(col, .35)); g.add_color_stop_rgb(.5, *col); g.add_color_stop_rgb(1, *mix(col, dark, .7))
    c.set_source(g); c.fill_preserve(); c.save(); c.clip_preserve()
    rs = np.random.default_rng(seed)
    for _ in range(int(w * h / 900)):
        px, py = rs.uniform(-hw, hw), rs.uniform(-h, 0)
        c.set_source_rgba(*(light(col, .5) if rs.random() < .5 else tint(dark, .9)), .35); c.arc(px, py, rs.uniform(2, 5), 0, 2 * math.pi); c.fill()
    hl = cairo.RadialGradient(-hw * .3, -h * .75, 0, -hw * .3, -h * .75, w * .35); hl.add_color_stop_rgba(0, 1, 1, 1, .35); hl.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(hl); c.paint(); c.restore()
    c.set_source_rgba(*tint(dark, .8), a); c.set_line_width(6); c.stroke()
    c.restore()
    face(c, cx, base - h * .42 * sq, 1.5 + w / 900, mood, T, seed, look, a)

# ---------------------------------------------------------------- captions: word-by-word, 1–3 words, lower-middle third
EMPH = {'limiting', 'reagent', 'reagents', 'smaller', 'four', 'sixteen', 'grams', 'hydrogen', 'oxygen', 'water', 'moles', 'mole', 'half',
        'two', 'one', 'gone', 'left', 'particles', 'ratio', 'hydrogens', 'oxygen\'s', 'never', 'light', 'smaller', 'chem'}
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

# ---------------------------------------------------------------- scenes (c already has camera; u = time in beat; T = global time)
HX, OX = 300, 750
def piles(c, u, T, b, hmood='calm', omood='calm', ha=1., oa=1., pop0=0.):
    ph = back(seg(u, pop0, pop0 + .45)); po = back(seg(u, pop0 + .12, pop0 + .6))
    sq_h = 1 + .05 * math.sin(T * 2.4); sq_o = 1 + .04 * math.sin(T * 2.1 + 1)
    if ph > 0: heap(c, HX, BENCH, 340 * ph, 190 * ph, H_C, H_D, hmood, T, 3, sq_h, ha)
    if po > 0: heap(c, OX, BENCH, 540 * po, 380 * po, O_C, O_D, omood, T, 8, sq_o, oa)

def headline(c, u, k):
    """hook headline: 'smaller pile ≠ runs out first'"""
    sc = .9 + .1 * back(k)
    text(c, 'the smaller pile', W / 2, 520, 84, CREAM, clamp(k * 3), outline=12, sc=sc)
    text(c, '≠ runs out first', W / 2, 615, 84, GOLD, clamp(k * 3), outline=12, sc=sc)

def sc_hook(c, u, D, b, T):
    k = .35 + .65 * eout(seg(u, 0, .5))
    pill(c, 'LIMITING REAGENTS', W / 2, 380, 40, TEAL, CREAM, 1, .85 + .15 * back(seg(u, 0, .4)))
    headline(c, u, k)
    piles(c, u, T, b, 'worried' if u > 2.2 else 'calm', 'smug', pop0=-.25)
    if u > 2.2:
        a = seg(u, 2.2, 2.5); text(c, '?', HX + 175, 900 - 12 * math.sin(T * 4), 90, GOLD, a, outline=10)

def sc_setup(c, u, D, b, T):
    k = eout(seg(u, .05, .5))
    card(c, 140, 300 - 60 * (1 - k), 800, 190, k)
    if k > 0:
        x = W / 2
        text(c, '2H₂  +  O₂  →  2H₂O', x, 412 - 60 * (1 - k), 70, CREAM, k)
        text(c, 'hydrogen + oxygen make water', x, 462 - 60 * (1 - k), 30, (0.7, 0.76, 0.85), k, 'semi')
    piles(c, u + 3, T, b, 'calm', 'smug')
    t4 = wt(b, 'four'); t16 = wt(b, 'sixteen')
    pill(c, '4 g H₂', HX, 875, 48, H_C, INK, seg(u, t4 - .1, t4 + .15), .7 + .3 * back(seg(u, t4 - .1, t4 + .35)))
    pill(c, '16 g O₂', OX, 680, 48, O_C, INK, seg(u, t16 - .1, t16 + .15), .7 + .3 * back(seg(u, t16 - .1, t16 + .35)))

def arrow(c, x0, y0, x1, y1, bend, col, a, lw=9, prog=1.):
    if a <= 0 or prog <= 0: return
    mx, my = (x0 + x1) / 2 + bend, (y0 + y1) / 2 - abs(bend) * .3
    pts = [(lerp(lerp(x0, mx, t), lerp(mx, x1, t), t), lerp(lerp(y0, my, t), lerp(my, y1, t), t)) for t in np.linspace(0, prog, 40)]
    c.set_source_rgba(*col, a); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.stroke()
    (ax, ay), (bx, by) = pts[-2], pts[-1]; ang = math.atan2(by - ay, bx - ax)
    for s_ in (-1, 1):
        c.move_to(bx, by); c.line_to(bx - 30 * math.cos(ang + s_ * .5), by - 30 * math.sin(ang + s_ * .5)); c.stroke()

def sc_guess(c, u, D, b, T):
    piles(c, u + 3, T, b, 'worried', 'smug')
    pill(c, '4 g H₂', HX, 875, 48, H_C, INK); pill(c, '16 g O₂', OX, 680, 48, O_C, INK)
    tq = wt(b, 'quick'); k = back(seg(u, tq - .2, tq + .35))
    if k > 0:   # sticky note
        c.save(); c.translate(560, 380); c.rotate(-.06 + .02 * math.sin(T * 1.5)); c.scale(k, k)
        soft_shadow(c, -300, -110, 600, 220, 16, a=.6)
        g = cairo.LinearGradient(0, -110, 0, 110); g.add_color_stop_rgb(0, 1.0, 0.88, 0.45); g.add_color_stop_rgb(1, 0.95, 0.76, 0.30)
        rrect(c, -300, -110, 600, 220, 16); c.set_source(g); c.fill()
        c.rectangle(-70, -128, 140, 36); c.set_source_rgba(1, 1, 1, .35); c.fill()
        text(c, 'THE QUICK GUESS', 0, -45, 34, (0.45, 0.30, 0.05), 1, 'xbold', spacing=3)
        text(c, '4 < 16', 0, 30, 76, INK, 1)
        t_ = wt(b, 'hydrogen'); text(c, 'so H₂ runs out first?', 0, 86, 40, INK, seg(u, t_ - .1, t_ + .2), 'xbold')
        c.restore()
    t_ = wt(b, 'hydrogen')
    arrow(c, 340, 520, HX + 20, 835, -120, GOLD, seg(u, t_ - .2, t_), prog=eout(seg(u, t_ - .2, t_ + .4)))
    ts = wt(b, 'sounds')
    if u > ts:
        a = seg(u, ts, ts + .2); text(c, '?', 920, 330 - 10 * math.sin(T * 5), 120, GOLD, a, outline=12, sc=1 + .1 * math.sin(T * 6))

# ---------------- particle view: run + twist
H_SLOTS = [(140 + 128 * (i % 4), 480 + 135 * (i // 4)) for i in range(8)]
O_SLOTS = [(745, 545), (920, 545)]
CENTER = (540, 880)
WATER_SLOTS = [(225 + 210 * i, BENCH - 62) for i in range(4)]
def cycle_state(k, t):
    """state for reaction cycle k (0,1) with local progress t in [0,1] (move in .0–.45, flash .45–.6, waters out .6–1)"""
    return t

def particle_scene(c, T, cycles, third=None, twist=0.):
    """cycles: list of progress values for cycle 0,1 (0..1). third: progress of the doomed 3rd attempt."""
    # tray cards
    card(c, 50, 390, 560, 320, 1, CARD, r=30); card(c, 640, 390, 400, 320, 1, CARD, r=30)
    text(c, 'HYDROGEN', 330, 372, 30, H_C, 1, 'xbold', spacing=4); text(c, 'OXYGEN', 840, 372, 30, O_C, 1, 'xbold', spacing=4)
    used_h = sum(2 for p in cycles if p >= .45) ; used_o = sum(1 for p in cycles if p >= .45)
    # counters
    nh = 8 - used_h - (2 if third is not None and third > .5 else 0) * 0
    text(c, f'H₂ × {8 - used_h}', 330, 765, 50, CREAM, 1, 'xbold')
    ocol = mix(CREAM, RED, twist)
    text(c, f'O₂ × {2 - used_o}', 840 + math.sin(T * 50) * 8 * twist * (1 - twist), 765, 50, ocol, 1, 'xbold')
    # molecules
    for i, (x, y) in enumerate(H_SLOTS):
        k = i // 2       # pairs 0,1 used by cycles 0 and 1 ... pairs 2 used by third attempt
        p = cycles[k] if k < len(cycles) else (third if k == 2 and third is not None else None)
        mood = 'calm'; lx, ly = x, y + math.sin(T * 2.2 + i) * 5
        if p is not None:
            if p >= .45 and k < 2: continue
            m = ease(seg(p, 0, .42)); tx, ty = CENTER[0] + (-70 if i % 2 == 0 else 70), CENTER[1] - 60
            if k == 2: tx, ty = CENTER[0] + (-90 if i % 2 == 0 else 90), CENTER[1] - 40
            lx, ly = lerp(x, tx, m), lerp(y, ty, m) - 60 * math.sin(math.pi * m)
            mood = 'happy' if k < 2 else ('worried' if p > .5 else 'calm')
        elif k >= 3 and twist > 0:
            mood = 'smug'
        h2(c, lx, ly, 1.0, mood, T, i, look=.6 if mood == 'worried' else 0)
    for j, (x, y) in enumerate(O_SLOTS):
        p = cycles[j] if j < len(cycles) else None
        lx, ly = x, y + math.sin(T * 2 + j) * 5
        if p is not None:
            if p >= .45: continue
            m = ease(seg(p, 0, .42)); lx, ly = lerp(x, CENTER[0], m), lerp(y, CENTER[1] + 40, m) - 80 * math.sin(math.pi * m)
        o2(c, lx, ly, 1.0, 'happy' if p is not None else 'calm', T, 20 + j)
    # flashes + waters
    nw = 0
    for k, p in enumerate(cycles):
        if .4 < p < .7:
            f = 1 - abs(p - .52) / .15
            g = cairo.RadialGradient(*CENTER, 0, *CENTER, 260); g.add_color_stop_rgba(0, *GOLD, .7 * clamp(f)); g.add_color_stop_rgba(1, *GOLD, 0)
            c.set_source(g); c.arc(*CENTER, 260, 0, 2 * math.pi); c.fill()
            for s_ in range(10):
                ang = s_ * math.pi / 5 + k; rr = 90 + 160 * seg(p, .45, .7)
                c.set_source_rgba(*GOLD, clamp(f)); c.arc(CENTER[0] + math.cos(ang) * rr, CENTER[1] + math.sin(ang) * rr, 7, 0, 2 * math.pi); c.fill()
        if p >= .5:
            for q in range(2):
                m = back(seg(p, .5 + q * .08, .85 + q * .08), 1.4)
                sx, sy = WATER_SLOTS[nw]; x = lerp(CENTER[0], sx, m); y = lerp(CENTER[1], sy, m) - 120 * math.sin(math.pi * clamp(m))
                contact(c, sx, BENCH + 2, 150, .35 * clamp(m))
                water(c, x, y, .95 * (.5 + .5 * clamp(m * 1.5)), 'happy', T, 40 + nw); nw += 1

def sc_run(c, u, D, b, T):
    t1 = wt(b, 'grab') - .6; t2 = wt(b, 'again') - .3
    cyc = [seg(u, t1, t1 + 2.2), seg(u, t2, t2 + 2.2)]
    particle_scene(c, T, [p for p in cyc if p > 0] if cyc[0] > 0 else [])
    pill(c, 'ZOOM IN: PARTICLES', W / 2, 290, 30, GOLD, INK, seg(u, .0, .3) * (1 - seg(u, 2.2, 2.6)), .9 + .1 * back(seg(u, 0, .4)))

def sc_twist(c, u, D, b, T):
    tw_ = seg(u, .1, .5)
    particle_scene(c, T, [1, 1], third=seg(u, 0, .9), twist=tw_)
    # red X over empty oxygen tray
    a = back(seg(u, .3, .7))
    if a > 0:
        c.save(); c.translate(840 + math.sin(T * 60) * 6 * (1 - seg(u, .3, 1)), 550); c.scale(a, a)
        c.set_source_rgba(*RED, .95); c.set_line_width(22); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(-70, -70); c.line_to(70, 70); c.stroke(); c.move_to(70, -70); c.line_to(-70, 70); c.stroke(); c.restore()
        c.set_source_rgba(*RED, .18 * (1 - seg(u, .3, 1.2))); c.paint()
    k = back(seg(u, 1.0, 1.4))
    pill(c, 'OXYGEN RAN OUT', W / 2, 290, 46, RED, CREAM, seg(u, 1.0, 1.2), .7 + .3 * k)
    tl = wt(b, 'left'); k2 = back(seg(u, tl - .2, tl + .2))
    pill(c, 'H₂ LEFT OVER', 330, 480, 40, GOLD, INK, seg(u, tl - .2, tl), .7 + .3 * k2)

def bars(c, u, b, T, mode):
    card(c, 70, 320, 940, 760, 1)
    text(c, 'grams  ≠  particles' if mode == 'why' else 'recipe:  2 H₂  :  1 O₂', W / 2, 430, 56, CREAM, 1)
    base = 960; top_h = 420
    # hydrogen bar (2 mol), oxygen bar (0.5 mol)
    t2 = wt(b, 'two') if mode == 'why' else 0; th = wt(b, 'half') if mode == 'why' else 0
    kh = eout(seg(u, t2 - .4, t2 + .4)) if mode == 'why' else 1; ko = eout(seg(u, th - .4, th + .4)) if mode == 'why' else 1
    for x, val, k, col, dk, lab, sub in ((330, 1.98, kh, H_C, H_D, 'H₂', '4 g'), (750, .5, ko, O_C, O_D, 'O₂', '16 g')):
        hgt = top_h * val / 2 * k
        g = cairo.LinearGradient(x - 90, 0, x + 90, 0); g.add_color_stop_rgb(0, *light(col, .2)); g.add_color_stop_rgb(1, *mix(col, dk, .5))
        rrect(c, x - 90, base - hgt, 180, max(hgt, 1), 18); c.set_source(g); c.fill()
        text(c, lab, x, base + 62, 50, col, 1)
        text(c, sub, x, base + 104, 32, (0.7, 0.76, 0.85), 1, 'semi')
        if k > .05:
            v = val * k
            lbl = ('≈ 2 mol' if mode == 'why' else '2 mol') if col == H_C else '0.5 mol'
            text(c, lbl if k > .97 else f'{v:.1f} mol', x, base - hgt - 26, 44, CREAM, clamp(k * 2), 'xbold')
    if mode == 'why':   # light H2 floats up, heavy O2 sits
        ta = wt(b, 'super'); a = seg(u, ta - .2, ta + .2)
        fy = 660 - 18 * math.sin(T * 2.5); h2(c, 530, fy, .85, 'happy', T, 3, a); text(c, 'so light!', 530, fy - 58, 32, H_C, a, 'xbold')
    else:       # needed portion of hydrogen + leftover
        tu = wt(b, 'uses'); k = eout(seg(u, tu - .2, tu + .6))
        hgt_need = top_h * 1.0 / 2 * k
        c.set_source_rgba(*GOLD, .9); c.set_line_width(6); rrect(c, 330 - 98, base - hgt_need - 4, 196, hgt_need + 8, 20); c.stroke()
        text(c, 'needs 1 mol', 160, base - hgt_need / 2 + 14, 32, GOLD, k, 'xbold', align='left') if False else None
        text(c, 'used 1', 330, base - top_h * .25 + 14, 34, INK, k, 'black')
        text(c, 'left', 330, base - top_h * .75 + 14, 34, INK, seg(u, tu + .4, tu + .8), 'black')
        tl = wt(b, 'limiting'); ks = back(seg(u, tl - .3, tl + .1), 2.4)
        if ks > 0:
            c.save(); c.translate(760 + math.sin(T * 70) * 5 * (1 - seg(u, tl, tl + .4)), 640); c.rotate(-.18); c.scale(1.6 - .6 * ks, 1.6 - .6 * ks)
            a = clamp(ks)
            rrect(c, -170, -66, 340, 132, 18); c.set_source_rgba(*RED, a); c.set_line_width(9); c.stroke()
            text(c, 'LIMITING', 0, -6, 52, RED, a); text(c, 'REAGENT: O₂', 0, 44, 38, RED, a, 'xbold')
            c.restore()

def sc_why(c, u, D, b, T):
    pill(c, 'WHY?', W / 2, 260, 34, GOLD, INK, seg(u, 0, .2), .8 + .2 * back(seg(u, 0, .4)))
    bars(c, u, b, T, 'why')

def sc_ratio(c, u, D, b, T):
    bars(c, u, b, T, 'ratio')

def sc_rule(c, u, D, b, T):
    k = back(seg(u, 0, .45), 1.4)
    c.save(); c.translate(W / 2, 680); c.scale(.85 + .15 * k, .85 + .15 * k); c.translate(-W / 2, -680)
    card(c, 90, 340, 900, 720, clamp(k * 1.5), CARD, GOLD)
    pill(c, 'EXAM RULE', W / 2, 330, 36, GOLD, INK, clamp(k * 1.5))
    rows = [('1', 'grams → moles', wt(b, 'moles')), ('2', 'use the ratio', wt(b, 'ratio')), ('✗', 'never compare grams', wt(b, 'never'))]
    for i, (n, s, t_) in enumerate(rows):
        a = seg(u, t_ - .3, t_); y = 540 + i * 180; x0 = 200 - 40 * (1 - eout(a))
        col = RED if n == '✗' else TEAL
        c.arc(x0 + 40, y - 20, 44, 0, 2 * math.pi); c.set_source_rgba(*col, a); c.fill()
        text(c, n, x0 + 40, y, 50, CREAM, a)
        text(c, s, x0 + 120, y, 58, CREAM if n != '✗' else (1, .75, .72), a, 'xbold', align='left')
    c.restore()

def sc_cta(c, u, D, b, T):
    a = seg(u, 0, .35); k = max(back(seg(u, 0, .5)), .01)
    c.save(); c.translate(W / 2, 520); c.scale(k * 1.15, k * 1.15)
    soft_shadow(c, -80, -120, 160, 230, 20, a=.6)
    c.move_to(-80, -120); c.line_to(80, -120); c.line_to(80, 110); c.line_to(0, 60); c.line_to(-80, 110); c.close_path()
    g = cairo.LinearGradient(-80, 0, 80, 0); g.add_color_stop_rgb(0, *light(GOLD, .25)); g.add_color_stop_rgb(1, *GOLD_D)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*tint(GOLD_D, .7)); c.set_line_width(6); c.stroke()
    c.restore()
    text(c, 'Save this', W / 2, 800, 120, CREAM, a, outline=12, sc=.9 + .1 * back(seg(u, .1, .5)))
    text(c, 'for your next chem exam', W / 2, 880, 50, CREAM, seg(u, .25, .6) * .9, 'semi')
    for i, x in enumerate((300, 540, 780)):
        m = back(seg(u, .3 + i * .1, .8 + i * .1))
        contact(c, x, BENCH + 2, 130, .4 * clamp(m))
        water(c, x, BENCH - 60 - 14 * abs(math.sin(T * 3 + i)), 1.05 * clamp(m), 'happy', T, 60 + i)

SCENES = {'hook': sc_hook, 'setup': sc_setup, 'guess': sc_guess, 'run': sc_run, 'twist': sc_twist, 'why': sc_why,
          'ratio': sc_ratio, 'rule': sc_rule, 'cta': sc_cta}
EXTRA = {'hook': .2, 'run': .5, 'twist': .6, 'why': .3, 'ratio': .5, 'rule': .5, 'cta': 1.6}
NOCAP = {'cta'}
LEAD = {'hook': 0.0}
GLOW = {'twist': RED, 'why': GOLD, 'ratio': GOLD, 'rule': GOLD, 'cta': GOLD}
REHOOK = {'run': 0.0, 'twist': .9, 'why': 0.0, 'rule': 0.0}   # quick zoom pulses (beat-local time)

def timeline():
    vj = json.load(open('voice.json'))
    t = 0; out = []
    for b in vj:
        lead = LEAD.get(b['id'], .12)
        D = round((lead + b['dur'] + .35 + EXTRA.get(b['id'], 0)) * FPS) / FPS
        out.append(dict(b, t0=t, D=D, lead=lead)); t += D
    return out

_GROUPS = {}
def frame(b, u, fi=0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    T = b['t0'] + u
    background(c, T, GLOW.get(b['id'], TEAL))
    # camera: slow push-in + transition zoom + re-hook pulse
    z = 1 + .03 * ease(u / b['D'])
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
