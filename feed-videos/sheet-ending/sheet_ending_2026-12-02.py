"""Sample: Dec 2 Ohm's law worked problem with the 'Comment SHEET' ending.
python3 sheet_sample.py <ig|web> [--preview]"""
import sys
sys.path.insert(0, '/home/claude/fmt')
import gg_engine as G
from gg_engine import *
from PIL import ImageFilter
sys.argv_ = sys.argv
import importlib.util
spec = importlib.util.spec_from_file_location('wp', '/home/claude/fmt/worked_problems_2026-11-30.py')

SHEET = Image.open('/home/claude/sheet/ec-1.png').convert('RGBA')
CHAPTER = 'Electricity & Circuits'
YEL = (255, 236, 120)

def tilted_sheet(width, angle=-4):
    s = SHEET.resize((width, int(SHEET.height * width / SHEET.width)), Image.LANCZOS)
    bordered = Image.new('RGBA', (s.width + 4, s.height + 4), (205, 210, 216, 255)); bordered.paste(s, (2, 2))
    pad = 60
    sh = Image.new('RGBA', (bordered.width + pad * 2, bordered.height + pad * 2), (0, 0, 0, 0))
    m = Image.new('L', bordered.size, 0); m.paste(110, (0, 0, bordered.width, bordered.height))
    sh.paste((20, 30, 45, 255), (pad + 14, pad + 22), m)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    sh.alpha_composite(bordered, (pad, pad))
    return sh.rotate(angle, resample=Image.BICUBIC, expand=True)

def grid_bg():
    im = Image.new('RGB', (W, H), (246, 247, 249)); d = ImageDraw.Draw(im)
    for x in range(0, W, 60): d.line([(x, 0), (x, H)], fill=(232, 235, 239), width=2)
    for y in range(0, H, 60): d.line([(0, y), (W, y)], fill=(232, 235, 239), width=2)
    return im

def sheet_card(kind, line1, line2):
    im = grid_bg(); d = ImageDraw.Draw(im)
    d.text((90, 250), 'THE GOOD GRADE', font=FN('inter', 'Bold', 34), fill=TEAL, anchor='ls')
    if kind == 'ig':
        d.text((86, 400), 'Comment', font=FN('disp', 'Black', 150), fill=NAVY, anchor='ls')
        f = FN('disp', 'Black', 170); word = '"SHEET"'
        bb = d.textbbox((80, 590), word, font=f, anchor='ls')
        d.rectangle((bb[0] - 10, bb[1] + (bb[3] - bb[1]) * .45, bb[2] + 8, bb[3] + 6), fill=YEL)
        d.text((80, 590), word, font=f, fill=RED, anchor='ls')
        d.text((88, 680), "and we'll DM you the free", font=FN('disp', 'Bold', 58), fill=RED, anchor='ls')
        d.text((88, 750), f"{CHAPTER} cheat sheet", font=FN('disp', 'Bold', 58), fill=RED, anchor='ls')
    else:
        d.text((86, 410), 'Free', font=FN('disp', 'Black', 150), fill=NAVY, anchor='ls')
        d.text((86, 570), 'cheat sheet', font=FN('disp', 'Black', 150), fill=TEAL, anchor='ls')
        d.text((88, 655), f"{CHAPTER}, on one page", font=FN('disp', 'Bold', 52), fill=NAVY, anchor='ls')
        d.text((88, 735), 'Link in bio  ·  goodgradetutoring.com', font=FN('inter', 'Bold', 42), fill=RED, anchor='ls')
    sh = tilted_sheet(760)
    im.paste(sh, (W - sh.width + 40, 800), sh)
    return im

def tag(kind):
    f = FN('inter', 'Bold', 40)
    txt = 'Comment SHEET' if kind == 'ig' else 'Free cheat sheet'
    sub = 'for the free cheat sheet' if kind == 'ig' else 'link in bio'
    thumb = SHEET.resize((84, int(SHEET.height * 84 / SHEET.width)), Image.LANCZOS)
    tw = max(ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(txt, font=f), ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(sub, font=FN('inter', 'SemiBold', 30)))
    w = int(tw) + 84 + 70; h = 140
    im = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 8, w + 6, h + 8), 28, fill=(20, 30, 45, 70))
    d.rounded_rectangle((0, 0, w, h), 28, fill=NAVY)
    im.paste(thumb.rotate(-6, expand=True, resample=Image.BICUBIC), (18, 14), thumb.rotate(-6, expand=True, resample=Image.BICUBIC))
    d.text((84 + 44, 30), txt, font=f, fill=YEL if kind == 'ig' else WHITE, anchor='lt')
    d.text((84 + 44, 82), sub, font=FN('inter', 'SemiBold', 30), fill=(214, 224, 232), anchor='lt')
    return im

G.end_card = lambda kind, l1, l2: sheet_card(kind, l1, l2)

if __name__ == '__main__':
    kind = sys.argv[1]
    wp = importlib.util.module_from_spec(spec); sys.argv = ['x', 'wed']; spec.loader.exec_module(wp)
    v = wp.wed()
    v['name'] = f'gg-2026-12-02-ohms-law-SHEET-sample-{kind}'
    t = tag(kind)
    # corner tag slides in right after the boxed answer (beat 6) and stays until the end card
    v['beats'][6]['els'].append(dict(img=t, x=W - t.width - 40, y=1408, anim='up', atv=1.0, d=.5))
    say = ("Comment SHEET, and we'll send you our free electricity and circuits cheat sheet." if kind == 'ig'
           else "And grab our free electricity and circuits cheat sheet. Link in bio.")
    v['beats'][-1] = dict(say=say, els=[dict(kind='end', card=(kind, '', ''), atv=0, d=.6)], extra=1.2)
    out = f"/home/claude/fmt/out/{v['name']}.mp4"
    if '--preview' in sys.argv_:
        b = v['beats']
        tt = 0
        v['shots'] = None
    T_, render = build(v, out, preview='--preview' in sys.argv_)
