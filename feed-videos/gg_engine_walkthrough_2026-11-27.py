"""The Good Grade - uploaded feed video engine (v2, Nov 18 2026; trimmed copy of feed-videos/gg_engine_v2_2026-11-18.py
with only the whiteboard style, the 'questions' end card and the lofi_rhodes bed used by worked-problem videos)."""
import sys, os, math, random, re, wave, subprocess
sys.path.insert(0, '/home/claude/qotd')
import engine as E
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 44100
NAVY = (27, 51, 75); TEAL = (86, 143, 129); GOLD = (248, 176, 69); CREAM = (250, 247, 241)
WHITE = (255, 255, 255); SOFT = (238, 245, 243); GRAY = (70, 86, 104); LIGHT = (200, 214, 226)
RED = (205, 62, 58); PEACH = (252, 236, 210); NAVY2 = (36, 66, 95); LINE = (223, 234, 230)
FONTS = {'disp': '/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf',
         'inter': '/usr/share/fonts/opentype/inter/Inter-{w}.otf',
         'hand': '/home/claude/fmt/fonts/Kalam-{w}.ttf'}
_fc = {}
def FN(fam, w, size):
    if fam == 'hand': w = 'Bold' if w in ('Bold', 'ExtraBold', 'Black') else 'Regular'
    k = (fam, w, int(size))
    if k not in _fc: _fc[k] = ImageFont.truetype(FONTS[fam].format(w=w), int(size))
    return _fc[k]

def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def wrap(text, font, maxw):
    out = []
    for para in text.split('\n'):
        cur = ''
        for w_ in para.split(' '):
            t = (cur + ' ' + w_).strip()
            if font.getlength(t) <= maxw or not cur: cur = t
            else: out.append(cur); cur = w_
        out.append(cur)
    return out

def T(text, fam='disp', w='Bold', size=60, color=NAVY, maxw=900, align='left', lh=1.18, hl=None):
    f = FN(fam, w, size); lines = wrap(text, f, maxw)
    lw = [f.getlength(l) for l in lines]; bw = int(max(lw)) + 30
    step = int(size * lh); bh = step * len(lines) + int(size * .35)
    im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = {'left': 10, 'center': (bw - lw[i]) / 2, 'right': bw - lw[i] - 10}[align]
        y = i * step + 4
        if hl and hl[0] in l:
            a = l.index(hl[0]); x0 = x + f.getlength(l[:a]); x1 = x0 + f.getlength(hl[0])
            d.rounded_rectangle((x0 - 10, y + size * .38, x1 + 10, y + size * 1.08), 8, fill=hl[1])
        d.text((x, y), l, font=f, fill=color)
    return im

def P(p): return {'t': p} if isinstance(p, str) else p

def ROW(parts, fam='hand', w='Bold', size=100, color=NAVY):
    f = FN(fam, w, size); fs = FN(fam, w, size * .58)
    h = int(size * 1.6); cy = h // 2
    im = Image.new('RGBA', (3000, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 8; boxes = []
    for p in map(P, parts):
        c = p.get('c', color)
        if 'arrow' in p:
            aw = p['arrow']; lw_ = max(5, int(size / 16))
            d.line((x + 14, cy + 4, x + aw - 18, cy), fill=c, width=lw_)
            d.line((x + aw - 44, cy - 24, x + aw - 16, cy, x + aw - 42, cy + 26), fill=c, width=lw_, joint='curve')
            boxes.append((x, cy - size * .5, x + aw, cy + size * .5)); x += aw; continue
        if 'gap' in p:
            boxes.append((x, cy - size * .6, x + p['gap'], cy + size * .6)); x += p['gap']; continue
        if 'sub' in p:
            d.text((x, cy + size * .18), p['sub'], font=fs, fill=c, anchor='lm')
            wd = fs.getlength(p['sub']); boxes.append((x, cy - size * .1, x + wd, cy + size * .5)); x += wd; continue
        if 'sup' in p:
            d.text((x, cy - size * .38), p['sup'], font=fs, fill=c, anchor='lm')
            wd = fs.getlength(p['sup']); boxes.append((x, cy - size * .7, x + wd, cy)); x += wd; continue
        ff = FN(p.get('fam', fam), 'Black' if p.get('b') else p.get('w', w), size * p.get('scale', 1))
        d.text((x, cy), p['t'], font=ff, fill=c, anchor='lm')
        wd = ff.getlength(p['t']); boxes.append((x, cy - size * .62, x + wd, cy + size * .62)); x += wd
    return im.crop((0, 0, int(x) + 12, h)), boxes

def wobble(pts, amt=2.0, seed=1):
    r = random.Random(seed); return [(x + r.uniform(-amt, amt), y + r.uniform(-amt, amt)) for x, y in pts]
def p_line(x0, y0, x1, y1, n=24): return E.line_pts(x0, y0, x1, y1, n)
def p_box(box, pad=18):
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    return wobble([(x0, y0)] + [(x0 + (x1 - x0) * i / 20, y0) for i in range(1, 21)] + [(x1, y0 + (y1 - y0) * i / 10) for i in range(1, 11)]
                  + [(x1 - (x1 - x0) * i / 20, y1) for i in range(1, 21)] + [(x0, y1 - (y1 - y0) * i / 10) for i in range(1, 11)], 1.5)

_hcache = {}
def human_prog(p, key, width):
    if key not in _hcache:
        r = random.Random(hash(key) & 0xffff); n = max(4, int(width / 55))
        w = []
        for i in range(n):
            w.append(r.uniform(.6, 1.5))
            if r.random() < .28: w.append(-r.uniform(.5, 1.2))
        tot = sum(abs(x) for x in w); xs, ts, x, t = [0.0], [0.0], 0.0, 0.0
        for v in w:
            t += abs(v) / tot
            if v > 0: x += 1.0 / n
            xs.append(min(1.0, x)); ts.append(t)
        _hcache[key] = (np.array(ts), np.array(xs), n)
    ts, xs, n = _hcache[key]
    i = min(len(ts) - 2, int(np.searchsorted(ts, p, side='right') - 1)); i = max(0, i)
    seg = (p - ts[i]) / max(1e-6, ts[i + 1] - ts[i]); seg = seg * seg * (3 - 2 * seg)
    return float(xs[i] + (xs[i + 1] - xs[i]) * seg), n, p

def background(style):
    im = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(im)
    lab = FN('inter', 'Bold', 30)
    im.paste((236, 238, 240), (0, 0, W, H))
    d.rounded_rectangle((28, 230, W - 28, 1560), 18, fill=(150, 156, 164))
    d.rounded_rectangle((40, 242, W - 40, 1548), 12, fill=(252, 252, 250))
    d.rounded_rectangle((120, 1550, 960, 1585), 8, fill=(170, 176, 184))
    for i, c in enumerate([NAVY, TEAL, RED]): d.rounded_rectangle((200 + i * 150, 1530, 320 + i * 150, 1556), 10, fill=c)
    d.text((W // 2, 140), 'THE GOOD GRADE', font=lab, fill=NAVY, anchor='mm')
    return im

def end_card(kind, line1, line2):
    im = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(im)
    big = FN('disp', 'Black', 92); mid = FN('inter', 'SemiBold', 42)
    def lines(y, txt, f, fill):
        for l in wrap(txt, f, 900): d.text((W // 2, y), l, font=f, fill=fill, anchor='mm'); y += int(f.size * 1.15)
        return y
    d.text((W // 2, 480), 'THE GOOD GRADE', font=FN('inter', 'Bold', 36), fill=TEAL, anchor='mm')
    for i in range(10):
        cx = 190 + (i % 5) * 175; cy = 650 + (i // 5) * 175
        d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), fill=TEAL if i < 7 else SOFT)
        d.text((cx, cy), str(i + 1), font=FN('disp', 'Black', 56), fill=WHITE if i < 7 else TEAL, anchor='mm')
    y = lines(1060, line1, big, NAVY); y = lines(y + 30, line2, mid, GRAY)
    d.text((W // 2, y + 80), 'Link in bio  ·  goodgradetutoring.com', font=FN('inter', 'Bold', 38), fill=TEAL, anchor='mm')
    return im

def bed(N, total, style):
    m = np.zeros(N, np.float32)
    if style == 'lofi_rhodes':
        sys.path.insert(0, '/home/claude/fmt/music'); import beds2
        a = beds2.build('lofi_rhodes', total + .5); m[:min(N, len(a))] = a[:N]
    return m

def _voice(voice):
    if '+' not in voice: return voice
    if not isinstance(E._voices, dict):
        E.synth('a', 'af_heart', 1.0); E._voices = {k: E._voices[k] for k in E._voices.files}
    if voice not in E._voices:
        a, b = voice.split('+'); b, w = (b.split('@') + ['.55'])[:2]
        E._voices[voice] = E._voices[a] * float(w) + E._voices[b] * (1 - float(w))
    return voice

def mild_voice(track):
    pcm = (np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes()
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                        'highpass=f=70,equalizer=f=200:t=q:w=1:g=2,acompressor=threshold=-22dB:ratio=2:attack=15:release=250',
                        '-f', 's16le', '-'], input=pcm, capture_output=True).stdout
    out = np.frombuffer(r, np.int16).astype(np.float32) / 32768
    res = np.zeros_like(track); res[:min(len(out), len(track))] = out[:len(track)]; return res

def speak(text, voice, rng, speed=1.0):
    voice = _voice(voice); parts, timing, t = [], [], 0.0
    chunks = [c.strip() for c in re.split(r'\|', text.replace('... ', '...|')) if c.strip()]
    for i, c in enumerate(chunks):
        a = E.trim_silence(E.synth(c, voice, speed)); a = a * (0.11 / (np.sqrt(np.mean(a ** 2)) + 1e-9))
        subs_ = [x.strip() for x in re.findall(r'[^.!?]+[.!?]*', c) if x.strip()]
        L = len(a) / SR; tot = sum(len(x) for x in subs_); acc = 0
        for x in subs_:
            timing.append((t + L * acc / tot, t + L * (acc + len(x)) / tot, x.rstrip('.') if x.endswith('...') else x)); acc += len(x)
        parts.append(a); t += L
        if i < len(chunks) - 1:
            g = .2 + rng.uniform(0, .08); parts.append(np.zeros(int(g * SR), np.float32)); t += g
    return np.concatenate(parts).astype(np.float32), timing

def build(v, out, preview=False, music=True):
    rng = random.Random(v.get('seed', 5)); voice = v.get('voice')
    LEAD, TAIL = v.get('lead', .35), .5
    t = 0.0; els = []
    for bi, b in enumerate(v['beats']):
        if b.get('say'):
            b['audio'], tm = speak(b['say'], voice, rng, v.get('speed', 1.0))
        else:
            b['audio'], tm = np.zeros(1, np.float32), []
        vd = len(b['audio']) / SR
        b['t0'] = t; b['dur'] = max(b.get('min', 0), vd + LEAD + TAIL + b.get('extra', 0))
        b['subs'] = [(t + LEAD + a, t + LEAD + e_, b.get('show', {}).get(s, s)) for a, e_, s in tm]
        if b.get('clear'):
            for e in els:
                if not e.get('keep') and e['end'] > t: e['end'] = t + .3
        for e in b.get('els', []):
            e = dict(e); e['t'] = t
            if 'atv' in e: e['t'] = t + LEAD + e['atv'] * vd
            if 'abs' in e: e['t'] = e['abs']
            if bi == 0 and e.get('atv', 1) == 0 and 'abs' not in e: e['d'] = min(e['d'], .2); e['t'] = -e['d']
            e.setdefault('d', .45); e.setdefault('end', 1e9); e['bi'] = bi
            els.append(e)
        t += b['dur']
    TOTAL = t
    bg = background(v['style'])
    for i, e in enumerate(els): e['id'] = i

    def alpha(im, a):
        if a >= .999: return im
        r, g, b, al = im.split(); return Image.merge('RGBA', (r, g, b, al.point(lambda q: int(q * a))))

    def put(fr, e, tt):
        p = (tt - e['t']) / e['d'] if e['d'] > 0 else 1
        if p <= 0 or tt >= e['end']: return
        p = min(1.0, p); ep = ease(p)
        fade_out = 1.0
        if e['end'] < 1e8 and tt > e['end'] - .3: fade_out = max(0, (e['end'] - tt) / .3)
        k = e.get('anim', 'up')
        if k == 'stroke':
            dr = ImageDraw.Draw(fr, 'RGBA'); pp = E.partial(e['pts'], p)
            if len(pp) > 1:
                c = e.get('c', RED); dr.line(pp, fill=(*c, int(255 * fade_out)), width=e.get('w', 8), joint='curve')
            return
        img = e['img']; x, y = e['x'], e['y']; a = fade_out
        if k == 'wipe':
            pr = p
            if e.get('pen') and p < 1: pr, nseg, _ = human_prog(p, e['id'], img.width)
            c = img.crop((0, 0, max(1, int(img.width * pr)), img.height))
            if a < 1: c = alpha(c, a)
            fr.paste(c, (int(x), int(y)), c)
            if e.get('pen') and p < 1:
                dr = ImageDraw.Draw(fr)
                bob = math.sin(p * nseg * math.pi * 2.2) * img.height * .16 + math.sin(p * 37 + e['id']) * 4
                px, py = x + img.width * pr + math.sin(p * 23) * 5, y + img.height * .55 + bob
                dr.polygon([(px, py), (px + 16, py - 10), (px + 70, py - 90), (px + 92, py - 72), (px + 30, py + 8)], fill=e.get('penc', NAVY))
                dr.polygon([(px, py), (px + 16, py - 10), (px + 30, py + 8)], fill=(40, 40, 40))
            return
        if k == 'fade':
            im2 = alpha(img, ep * a); fr.paste(im2, (int(x), int(y)), im2); return
        im2 = alpha(img, ep * a); fr.paste(im2, (int(x), int(y + (1 - ep) * 40)), im2)

    for e in els:
        if e.get('kind') == 'end':
            e['img'] = end_card(*e['card']).convert('RGBA'); e['x'] = 0; e['y'] = 0; e['anim'] = 'fade'; e['keep'] = True
    cache = {'key': None, 'img': None}
    subs = [s for b in v['beats'] for s in b['subs']] if v.get('subs') else []
    end_t = min([e['t'] for e in els if e.get('kind') == 'end'] or [1e9])

    def render(tt):
        settled = tuple(e['id'] for e in els if tt >= e['t'] + e['d'] and tt < e['end'] - .3)
        if settled != cache['key']:
            base = bg.copy()
            for e in els:
                if e['id'] in settled: put(base, e, e['t'] + e['d'] + 1e-3)
            cache['key'] = settled; cache['img'] = base
        fr = cache['img'].copy()
        for e in els:
            if e['id'] not in settled: put(fr, e, tt)
        if subs and tt < end_t:
            for a, b_, s in subs:
                if a - .1 <= tt < b_ + .25:
                    f = FN('inter', 'Bold', 44); ls = wrap(s, f, 920)[:3]
                    dr = ImageDraw.Draw(fr, 'RGBA'); y0 = v.get('sub_y', 1660)
                    hh = len(ls) * 58 + 30; dr.rounded_rectangle((60, y0 - 15, W - 60, y0 + hh - 15), 28, fill=(*NAVY, 225))
                    for i, l in enumerate(ls): dr.text((W // 2, y0 + 14 + i * 58), l, font=f, fill=WHITE, anchor='mt')
                    break
        return fr

    stem = os.path.splitext(out)[0]
    if preview:
        shots = v.get('shots') or ([b['t0'] + b['dur'] * .95 for b in v['beats']])
        ims = [render(x).convert('RGB').resize((432, 768)) for x in sorted(shots)]
        cols = min(4, len(ims)); rows = math.ceil(len(ims) / cols)
        sheet = Image.new('RGB', (432 * cols, 768 * rows), (40, 40, 40))
        for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 432, (i // cols) * 768))
        sheet.save(stem + '_preview.jpg', quality=88)
        print('preview', stem, round(TOTAL, 1), [(round(b['t0'], 1), b['say'][:34]) for b in v['beats']]); return TOTAL, render

    N = int((TOTAL + 1) * SR); vt = np.zeros(N, np.float32)
    for b in v['beats']:
        i0 = int((b['t0'] + LEAD) * SR); vt[i0:i0 + len(b['audio'])] += b['audio']
    vt = mild_voice(vt)
    mu = bed(N, TOTAL, 'lofi_rhodes') if music else np.zeros(N, np.float32)
    if music:
        mu = mu / (np.abs(mu).max() + 1e-9) * .22
        env = np.convolve(np.abs(vt), np.ones(int(.12 * SR)) / int(.12 * SR), mode='same')
        mu *= np.convolve(1 - .6 * np.clip(env / .05, 0, 1), np.ones(int(.2 * SR)) / int(.2 * SR), mode='same')
        fi = int(.15 * SR); mu[:fi] *= np.linspace(0, 1, fi)
        e_ = int(TOTAL * SR); fo = int(1.5 * SR); mu[e_ - fo:e_] *= np.linspace(1, 0, fo); mu[e_:] = 0
    sfx = np.zeros(N, np.float32)
    def sput(sig, t0):
        i0 = int(t0 * SR); sfx[i0:i0 + len(sig)] += sig[:max(0, N - i0)]
    for e in els:
        if e.get('sfx') == 'chime': sput(E.note(E.midi(84), 1.2, .2, .003, .45) + E.note(E.midi(88), 1.2, .15, .003, .45), e['t'])
    mix = (vt + mu + sfx)[:int((TOTAL + .05) * SR)]
    mix = mix / np.abs(mix).max() * .89
    wav = stem + '_mix.wav'
    w = wave.open(wav, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes()); w.close()
    tmp = stem + '_tmp.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-i', wav, '-shortest', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)):
        ff.stdin.write(render(i / FPS).convert('RGB').tobytes())
    ff.stdin.close(); rc = ff.wait(); os.remove(wav)
    if rc == 0: os.replace(tmp, out)
    print('done', out, round(TOTAL, 1)); return TOTAL, render
