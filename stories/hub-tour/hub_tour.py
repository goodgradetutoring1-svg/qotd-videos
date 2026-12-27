"""The Good Grade PRACTICE HUB TOUR Stories (Instagram + Facebook Stories): films the REAL Practice Hub free demo
(live site, phone layout) and shows someone using it. Nothing on the phone screen is mocked up.

Setup in this folder: music.py (next to this file) and Space Grotesk:
  npm pack @fontsource/space-grotesk; mkdir -p f/space-grotesk; tar xzf fontsource-space-grotesk-*.tgz -C f/space-grotesk --strip 1
Usage: python3 hub_tour.py spec.json OUTDIR [--stills]      --stills = one check frame per step, no video
spec.json = a list of:
 {"slug":"2026-12-27_hub1","topic":"biology","index":1,"answer":"C","pick":"C","highlight":"float","cross":["A"],"menu":false,
  "hook":"This is our<br><b>Practice Hub</b>.", "end":"Try 10 free<br>questions."}
topic = slug in https://goodgradetutoring.com/practice-hub/try-free/#demo/<slug>; index = 0-9 (0 if "menu" is true);
answer = the right letter, checked against the live site (the build stops if they differ); pick = the letter tapped
(a different letter from answer makes a "got it wrong" episode); highlight / cross / menu are optional.
"caps" (optional) rewords any step: {"highlight":..,"cross":..,"pick":..,"result":..,"expl":..,"why":..,"take":..,"subject":..}; two short lines at most.
List a topic's 10 questions with the live answers (to choose from):  python3 hub_tour.py --list biology mcat-cp
Output: <slug>.mp4, 1080x1920, 30 fps, h264 + aac.
"""
import json, os, subprocess, sys, wave
import cv2, numpy as np
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from music import lofi_rhodes, SR
URL = 'https://goodgradetutoring.com/practice-hub/try-free/'
BLOCK = ('google-analytics', 'googletagmanager', 'facebook', 'doubleclick', 'clarity.ms', 'hotjar', 'tawk', 'crisp', 'tidio', 'wp.com')
# only things that float over the page are hidden (sale pop-up, cookie bar, chat, menu); the Hub itself is untouched
HIDE = '''.gg-fest,#gg-bf-pop,#gg-consent,[class*=textus],[class*=chat],[id*=chat],.gghmt-bar,header,footer{display:none!important}
#ggph-app .ggph-wrap{padding-top:28px!important}'''
W, H, FPS, CSSW, DSF = 1080, 1920, 30, 380, 2
PX, PY, PW, PH = 160, 470, 760, 1090          # phone screen on the canvas
SPEED = 400   # subject-list scroll, pixels per second (Brandon, Dec 23, 2026: slow enough to read every option)
SECS = [('Math, <b>K–12</b>.', 'math-k'), ('<b>College</b> math.', 'calculus-1'), ('Science, <b>K–12</b>.', 'science-k'),
        ('<b>College</b> science<br>and pre-med.', 'organic-chemistry'), ('<b>ACT</b> and <b>SAT</b>.', 'act-english'), ('<b>USMLE</b>.', 'usmle-step1'), ('And the <b>MCAT</b>.', 'mcat-cp')]
ease = lambda u: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(min(1, max(0, u)))

def capture(b, s, d):
    """-> images by state and tap/scroll positions, all in phone-screen pixels"""
    c = b.new_context(viewport={'width': CSSW, 'height': 900}, device_scale_factor=DSF, is_mobile=True, has_touch=True)
    c.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent=%s;document.head.append(s)})" % json.dumps(HIDE))
    g = c.new_page(); g.route('**/*', lambda r: r.abort() if any(x in r.request.url for x in BLOCK) else r.continue_())
    im, pos = {}, {}
    def shot(k):
        g.mouse.move(1, 1); g.wait_for_timeout(350); f = f'{d}/{k}.png'
        g.evaluate("document.querySelectorAll('body *').forEach(e=>{if(getComputedStyle(e).position=='fixed'&&!e.closest('.ggph-wrap'))e.style.setProperty('display','none','important')})")
        g.evaluate('document.activeElement&&document.activeElement.blur()')
        y = g.evaluate("document.querySelector('.ggph-wrap').getBoundingClientRect().top+scrollY")
        h = g.evaluate("document.querySelector('.ggph-wrap').getBoundingClientRect().height")
        g.screenshot(path=f, full_page=True, clip={'x': 0, 'y': y, 'width': CSSW, 'height': h}); im[k] = cv2.imread(f)
    def at(js):
        r = g.evaluate("()=>{const w=document.querySelector('.ggph-wrap').getBoundingClientRect(),e=%s;if(!e)return null;const b=e.getBoundingClientRect();return [b.left,b.top-w.top,b.width,b.height]}" % js)
        if not r: raise SystemExit(f"{s['slug']}: not found on the page: {js}")
        return [v * DSF for v in r]
    g.goto(URL + ('' if s.get('menu') else '#demo/' + s['topic']), wait_until='load', timeout=90000)
    try: g.get_by_text('Reject all').click(timeout=4000)
    except Exception: pass
    if s.get('menu'):
        g.wait_for_selector('.ggph-topic'); shot('menu'); sel = f"document.querySelector('a[href=\"#demo/{s['topic']}\"]')"
        pos['topic'] = at(sel); pos['secs'] = {k: at(f"document.querySelector('a[href=\"#demo/{t}\"]')")[1] for k, t in SECS}
        g.evaluate(sel + '.click()')
    g.wait_for_selector('.ggph-choice'); g.wait_for_timeout(800)
    for _ in range(s.get('index', 0)):
        g.locator('.ggph-choice').first.click(); g.locator('#ggph-check').click(); g.wait_for_selector('#ggph-next', timeout=20000)
        g.locator('#ggph-next').click(); g.wait_for_selector('#ggph-check'); g.wait_for_timeout(400)
    L = lambda k: 'ABCD'.index(k); shot('q'); pos['stem'] = at("document.querySelector('.ggph-stem')")
    if s.get('highlight'):
        r = g.evaluate("""ph=>{const w=document.createTreeWalker(document.querySelector('.ggph-stem'),4);let n;while(n=w.nextNode()){const i=n.data.indexOf(ph);if(i>=0){
          const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+ph.length);const c=r.getClientRects(),a=c[0],z=c[c.length-1];return [a.left+1,a.top+a.height/2,z.right-1,z.top+z.height/2]}}}""", s['highlight'])
        g.mouse.move(r[0], r[1]); g.mouse.down(); g.mouse.move(r[2], r[3], steps=12); g.mouse.up()
        y0 = pos['stem'][1]; shot('hl'); dy = at("document.querySelector('.ggph-stem')")[1] - y0; pos['hl'] = at("document.querySelector('.ggph-stem mark')||document.querySelector('.ggph-stem [class*=hl]')"); pos['hl'][1] -= dy
    for k in s.get('cross', []):
        pos['x' + k] = at(f"document.querySelectorAll('.ggqt-x')[{L(k)}]"); g.locator('.ggqt-x').nth(L(k)).click(); shot('x' + k)
    pos['pick'] = at(f"document.querySelectorAll('.ggph-choice')[{L(s['pick'])}]"); g.locator('.ggph-choice').nth(L(s['pick'])).click(); shot('pick')
    pos['check'] = at("document.querySelector('#ggph-check')"); g.locator('#ggph-check').click()
    g.wait_for_selector('#ggph-next', timeout=20000); g.wait_for_timeout(600); shot('res')
    txt = g.inner_text('.ggph-wrap'); live = [k for k in 'ABCD' if f'{k}) Correct' in txt]
    if live != [s['answer']]: raise SystemExit(f"{s['slug']}: the site says {live}, the spec says {s['answer']}")
    rows = [at(f"document.querySelectorAll('.ggph-choice')[{L(k)}]") for k in {s['pick'], s['answer']}]; pos['marked'] = [0, min(r[1] for r in rows), 0, max(r[1] + r[3] for r in rows)]
    find = lambda t: "[...document.querySelectorAll('.ggph-wrap *')].filter(e=>e.offsetParent&&e.textContent.trim().startsWith(%s)).pop()" % json.dumps(t)
    pos['expl'] = at(find('Explanation')); pos['take'] = at(find('Key takeaway') + '.parentElement')
    pos['why'] = at(find(('A' if s['pick'] == s['answer'] else s['pick']) + ') ').replace('.startsWith(', '.length>25&&e.textContent.trim().startsWith(')); pos['next'] = at("document.querySelector('#ggph-next')")
    open(f'{d}/page.txt', 'w').write(txt); c.close(); return im, pos

def listing(b, topics):
    c = b.new_context(viewport={'width': CSSW, 'height': 900}, is_mobile=True, has_touch=True)
    c.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent=%s;document.head.append(s)})" % json.dumps(HIDE))
    g = c.new_page(); g.route('**/*', lambda r: r.abort() if any(x in r.request.url for x in BLOCK) else r.continue_())
    for tp in topics:
        g.goto('about:blank'); g.goto(URL + '#demo/' + tp, wait_until='load', timeout=90000)
        try: g.wait_for_selector('.ggph-choice', timeout=15000)
        except Exception: print(tp, 'NOT AVAILABLE'); continue
        try: g.get_by_text('Reject all').click(timeout=2500)
        except Exception: pass
        for i in range(10):
            stem = g.inner_text('.ggph-stem').replace('\n', ' '); fig = g.locator('#ggph-q img,#ggph-q svg').count(); ch = g.locator('.ggph-ctext').all_inner_texts()
            g.locator('.ggph-choice').first.click(); g.locator('#ggph-check').click(); g.wait_for_selector('#ggph-next', timeout=20000)
            t = g.inner_text('.ggph-wrap'); ex = t[t.find('Explanation') + 11:t.find('Next question')].replace('\n', ' ')
            print(f"{tp} {i} answer={[k for k in 'ABCD' if k + ') Correct' in t]}{' HAS PICTURE' if fig else ''}\n  Q: {stem}\n  {ch}\n  {ex}"); g.locator('#ggph-next').click(); g.wait_for_timeout(500)
    c.close()

def timeline(s, im, pos):
    """steps: caption, start; states: (t, image, transition); scroll keys: (t0, t1, y); taps: (t, x, y)"""
    C = lambda k, d: s.get('caps', {}).get(k, d)
    ctr = lambda r: (r[0] + r[2] / 2, r[1] + r[3] / 2); ok = s['pick'] == s['answer']
    top = lambda r, m: max(0, r[1] - m)
    caps, states, scr, taps, marks, rings = [], [], [], [], [], []; t = 0.
    def scroll(t0, d, y, img): scr.append((t0, t0 + d, min(max(0, im[img].shape[0] - PH), max(0, y))))
    if s.get('menu'):
        states.append((0, 'menu', 'cut')); caps.append((0, s['hook']))
        ty = min(top(pos['topic'], 520), max(0, im['menu'].shape[0] - PH)); d = ty / SPEED + .8; scr.append(('pan', 2.2, 2.2 + d, ty)); t = 2.2 + d + 1.2
        for k, y in pos['secs'].items():      # caption changes when the section reaches the upper part of the screen
            at_ = 2.2 + .4 + max(0, y - 600) / SPEED
            if at_ < 2.2 + d and y <= pos['topic'][1]: caps.append((max(2.4, at_), k))
        caps.append((t - .3, C('subject', 'Pick your <b>subject</b>.'))); taps.append((t + 1.0, *ctr(pos['topic']))); t += 1.3
        states.append((t, 'q', 'slide')); scr.append((t, t, 0)); t += 1.3
    else:
        states.append((0, 'q', 'cut')); caps.append((0, s['hook'])); t = 2.9
    if 'hl' in pos:
        caps.append((t, C('highlight', '<b>Highlight</b><br>what matters.'))); x, y, w, h = pos['hl']; marks.append((t + 1.0, t + 1.9, x, y, w, h)); states.append((t + 1.95, 'hl', 'cut')); t += 3.0
    if s.get('cross'):
        caps.append((t, C('cross', '<b>Cross out</b><br>what can\'t be right.')))
        for k in s['cross']: taps.append((t + 1.1, *ctr(pos['x' + k]))); states.append((t + 1.15, 'x' + k, 'cut')); t += 1.2
        t += 1.3
    if pos['check'][1] > PH - 150: scroll(t, .7, pos['check'][1] + pos['check'][3] - PH + 70, 'pick')
    caps.append((t, C('pick', 'Pick your <b>answer</b>.'))); x, y, w, h = pos['pick']; taps.append((t + 1.0, x + 90, y + h / 2)); states.append((t + 1.05, 'pick', 'cut')); t += 1.7
    yc = ctr(pos['check']); 
    taps.append((t + .8, *yc)); t += .9; states.append((t, 'res', 'cut')); scr.append((t, t, 0)); ding = (t, ok)
    caps.append((t, C('result', 'Know <b>right away</b>.' if ok else 'Missed one?<br><b>See exactly why.</b>')))
    scroll(t + 1.5, .7, pos['marked'][3] - PH + 60, 'res'); t += 3.9
    caps.append((t, C('expl', 'Every answer<br><b>explained</b>.'))); scroll(t, 1.1, pos['expl'][1] - 70, 'res'); t += 4.0
    box = lambda k, a, z: rings.append((a, z, *pos[k]))
    if s.get('menu'): t -= .4
    else:
      caps.append((t, C('why', 'Even the<br><b>wrong choices</b>.' if ok else 'Your exact mistake,<br><b>in plain words</b>.'))); scroll(t, 1.0, pos['why'][1] - 330, 'res'); box('why', t + 1.1, t + 3.8); t += 4.0
    caps.append((t, C('take', 'Then the <b>one thing</b><br>to remember.'))); scroll(t, 1.0, pos['take'][1] - 330, 'res'); box('take', t + 1.1, t + 9); t += 4.2
    return dict(caps=caps, states=states, scr=scr, taps=taps, marks=marks, rings=rings, ding=ding, end=t, total=t + 4.2)

CSS = """@font-face{font-family:SG;font-weight:700;src:url(f/space-grotesk/files/space-grotesk-latin-700-normal.woff2)}
*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;font-family:Inter,sans-serif;color:#fff;background:transparent}
.g{font:700 88px/1.06 SG;letter-spacing:-.03em;text-align:center}b{color:#F9AD35}
.btn{display:inline-block;background:#F9AD35;color:#162E46;font:700 56px SG;padding:38px 58px;border-radius:32px}
.logo{display:inline-block;width:420px;height:94px;background:#fff;border-radius:47px;text-align:center;font:700 41px/1 SG;padding-top:14px;border-bottom:6px solid #F9AD35;color:#162E46}
.logo small{display:block;font:700 15px Inter;letter-spacing:.32em;color:#3d6b5f;margin-top:6px}"""

def art(b, s, T, d):
    g = b.new_page(viewport={'width': W, 'height': H}); pf = os.path.join(HERE, '_tour.html')
    def r(html, name, clear=False):
        open(pf, 'w').write(f'<!doctype html><meta charset=utf-8><style>{CSS}</style>{html}'); g.goto('file://' + pf)
        g.evaluate('Promise.all([...document.fonts].map(f=>f.load())).then(()=>0)')
        g.screenshot(path=f'{d}/{name}.png', omit_background=clear); return cv2.imread(f'{d}/{name}.png', cv2.IMREAD_UNCHANGED if clear else cv2.IMREAD_COLOR)
    bg = r(f'''<div style="position:absolute;inset:0;background:#162E46"></div>
<div style="position:absolute;left:{PX-16}px;top:{PY-16}px;width:{PW+32}px;height:{PH+32}px;border-radius:72px;background:#0b1826;border:3px solid #4b6a86"></div>
<div style="position:absolute;left:0;right:0;top:1614px;text-align:center;font-size:40px;font-weight:600">Try it free · link in bio</div>''', 'bg')
    caps = []
    for i, (t, h) in enumerate(T['caps']):
        a = r(f'<div style="position:absolute;left:40px;right:40px;top:200px;height:230px;display:flex;align-items:center;justify-content:center"><div class=g id=c>{h}</div></div>', f'cap{i}', True)
        if g.evaluate("(()=>{const r=document.getElementById('c').getBoundingClientRect();return r.height>200||r.width>980})()"): raise SystemExit(f"caption too long: {h}")
        caps.append((t, a[180:450]))
    end = r(f'''<div style="position:absolute;inset:0;background:#162E46;text-align:center;padding-top:470px"><div class=logo>the good grade<small>ONLINE TUTORING</small></div>
<div class=g style="font-size:132px;margin:80px 0 34px">{s.get('end','Try 10 free<br><b>questions</b>.')}</div><div style="font-size:50px;font-weight:600;line-height:1.4;margin-bottom:70px">{s.get('end_sub','Any subject. No account. No card.')}</div>
<div class=btn>Practice Hub · link in bio</div><div style="font-size:42px;font-weight:600;margin-top:54px">goodgradetutoring.com</div></div>''', 'end')
    g.close(); os.remove(pf); return bg, caps, end

def over(dst, rgba, y, a):
    if a <= 0: return
    y = int(round(y)); al = (rgba[..., 3:].astype(np.float32) * (a / 255)); reg = dst[y:y + rgba.shape[0]]
    reg[:] = (rgba[..., :3] * al + reg * (1 - al)).astype(np.uint8)

def frame(t, T, im, bg, caps, end, mask):
    f = bg.copy(); cur = [x for x in T['states'] if x[0] <= t]; t0, k, how = cur[-1]
    y, prev, last = 0., 0., -1
    for e in T['scr']:
        if e[0] == 'pan':
            _, a, z, tgt = e; u = min(1, max(0, (t - a) / (z - a))); T_ = z - a; r = .8 / T_; y = tgt * ((u * u / (2 * r) if u < r else u - r / 2 if u < 1 - r else 1 - r - (1 - u) ** 2 / (2 * r)) / (1 - r)) if t >= a else y; prev = tgt if t >= z else y
        elif t >= e[0]:
            u = 1 if e[1] == e[0] else ease((t - e[0]) / (e[1] - e[0])); y = prev + (e[2] - prev) * u; prev = y if t < e[1] else e[2]
    def view(img, y):
        p = np.full((PH, PW, 3), 255, np.uint8); i = int(y); fr = y - i; seg = img[i:i + PH + 1]
        if fr > .01 and len(seg) > 1: seg = cv2.addWeighted(seg[:-1], 1 - fr, seg[1:], fr, 0)
        seg = seg[:PH]; p[:len(seg)] = seg; return p
    if how == 'slide' and t - t0 < .4:
        u = ease((t - t0) / .4); n = int(PW * (1 - u)); a, q = view(im['menu'], [e for e in T['scr'] if e[0] == 'pan'][0][3]), view(im[k], 0)
        p = a.copy()
        if n < PW: p[:, n:] = q[:, :PW - n]
    else: p = view(im[k], y)
    for a, z, x, my, w, h in T['marks']:
        if a <= t < z + .1:
            u = ease((t - a) / (z - a)); x1 = int(x + w * u); r = p[int(my - y):int(my - y + h), int(x):x1]
            if r.size: r[:] = cv2.min(r, np.full_like(r, (107, 225, 255)))
    for a, z, x, ry, w, h in T['rings']:
        if a < t < z:
            q = min(1, (t - a) / .25, (z - t) / .2); o = p.copy(); x0, y0 = int(x - 12), int(ry - y - 12); cv2.rectangle(o, (x0, y0), (int(x + w + 12), int(ry - y + h + 12)), (53, 173, 249), 7, cv2.LINE_AA); cv2.addWeighted(o, q, p, 1 - q, 0, p)
    # fingertip
    ev = [(a, x, my, 1) for a, x, my in T['taps']] + [(a, x, my + h / 2, 0) for a, z, x, my, w, h in T['marks']]
    for a, x, ty, tap in ev:
        if a - .7 < t < a + .45:
            u = ease((t - a + .7) / .6); fx, fy = x + 150 * (1 - u), ty - y + 260 * (1 - u); al = min(1, (t - a + .7) / .25, (a + .45 - t) / .25)
            rad = 34 - 9 * max(0, 1 - abs(t - a) / .12) * tap; o = p.copy()
            cv2.circle(o, (int(fx * 16), int(fy * 16)), int(rad * 16), (53, 173, 249), -1, cv2.LINE_AA, 4); cv2.addWeighted(o, .55 * al, p, 1 - .55 * al, 0, p)
            if tap and t > a: o = p.copy(); cv2.circle(o, (int(fx), int(fy)), int(34 + 120 * (t - a)), (53, 173, 249), 5, cv2.LINE_AA); q = .8 * (1 - (t - a) / .45); cv2.addWeighted(o, q, p, 1 - q, 0, p)
    for a, z, x, my, w, h in T['marks']:
        if a <= t < z: cv2.circle(p, (int(x + w * ease((t - a) / (z - a))), int(my - y + h / 2)), 26, (53, 173, 249), -1, cv2.LINE_AA)
    reg = f[PY:PY + PH, PX:PX + PW]; reg[:] = (p * mask + reg * (1 - mask)).astype(np.uint8)
    n = max(i for i, c in enumerate(caps) if c[0] <= t); u = ease((t - caps[n][0]) / .3) if n else 1
    if n and u < 1: over(f, caps[n - 1][1], 180 - 30 * u, 1 - u)
    over(f, caps[n][1], 180 + 30 * (1 - u), u)
    if t > T['end']:
        u = ease((t - T['end']) / .45); n = int(H * (1 - u)); f[n:] = end[:H - n]
    return f

def audio(T, path):
    n = int(T['total'] * SR); a = lofi_rhodes(T['total'])[:n] * .42; rng = np.random.default_rng(1)
    def add(x, t): i = int(t * SR); x = x[:max(0, n - i)]; a[i:i + len(x)] += x
    k = np.arange(int(.05 * SR)) / SR; click = (np.sin(2 * np.pi * 1500 * k) * .5 + rng.standard_normal(len(k)) * .2) * np.exp(-k / .006) * .35
    for x in T['taps']: add(click, x[0])
    k = np.arange(int(.9 * SR)) / SR; t, ok = T['ding']
    for j, fr in enumerate((880, 1318.5) if ok else (392, 330)): add(np.sin(2 * np.pi * fr * k) * np.exp(-k / .22) * .16, t + j * .11)
    with wave.open(path, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a * 1.9, -1, 1) * 32000).astype('<i2').tobytes())

def main():
    if sys.argv[1] == '--list':
        with sync_playwright() as p: px = os.environ.get('HTTPS_PROXY'); listing(p.chromium.launch(proxy={'server': px} if px else None), sys.argv[2:])
        return
    specs = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True); px = os.environ.get('HTTPS_PROXY')
    m = np.zeros((PH, PW), np.uint8); r = 58; cv2.rectangle(m, (r, 0), (PW - r, PH), 255, -1); cv2.rectangle(m, (0, r), (PW, PH - r), 255, -1)
    for x in (r, PW - r - 1):
        for y in (r, PH - r - 1): cv2.circle(m, (x, y), r, 255, -1, cv2.LINE_AA)
    mask = (m / 255.).astype(np.float32)[..., None]
    with sync_playwright() as p:
        b = p.chromium.launch(proxy={'server': px} if px else None)
        for s in specs:
            d = os.path.join(HERE, '_cap', s['slug']); os.makedirs(d, exist_ok=True); im, pos = capture(b, s, d); T = timeline(s, im, pos); bg, caps, end = art(b, s, T, d); o = os.path.join(out, s['slug'])
            if '--stills' in sys.argv:
                ts = [min(c[0] + 1.75, T['end'] - .1) for c in T['caps']] + [T['total'] - .5]; fs = [cv2.resize(frame(t, T, im, bg, caps, end, mask), (432, 768), interpolation=cv2.INTER_AREA) for t in ts]
                while len(fs) % 5: fs.append(np.zeros_like(fs[0]))
                cv2.imwrite(o + '_stills.jpg', np.vstack([np.hstack(fs[i:i + 5]) for i in range(0, len(fs), 5)])); print(s['slug'], 'length', round(T['total'], 1), 'captions at', [round(c[0], 1) for c in T['caps']]); continue
            audio(T, o + '.wav')
            ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', o + '.wav', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast',
                                   '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-movflags', '+faststart', '-shortest', o + '.tmp.mp4'], stdin=subprocess.PIPE)
            for i in range(int(T['total'] * FPS)): ff.stdin.write(frame(i / FPS, T, im, bg, caps, end, mask).tobytes())
            ff.stdin.close()
            if ff.wait(): raise SystemExit('ffmpeg failed')
            os.replace(o + '.tmp.mp4', o + '.mp4'); os.remove(o + '.wav'); print('built', o, round(T['total'], 1), 's')
if __name__ == '__main__': main()
