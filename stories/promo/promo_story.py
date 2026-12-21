"""The Good Grade PROMO STORIES builder (Instagram + Facebook Stories only). Approved by Brandon, Dec 21, 2026.
Styles: A "5 seconds" (video, Practice Hub), C "Mom text" (video, tutoring), D "Prove it" (image, Practice Hub).

Setup in the work folder: save this file and social/one-pagers/music.py (as music.py) side by side, then
  for p in kalam space-grotesk; do npm pack @fontsource/$p; mkdir -p f/$p; tar xzf fontsource-$p-*.tgz -C f/$p --strip 1; done
Usage: python3 promo_story.py spec.json OUTDIR [--stills]     (--stills = check frames only, no video)
spec.json = a list of:
 {"style":"A","slug":"2026-12-22_a","claim":"−3² = 9","verdict":"FALSE.","why":"Exponent first: −3² = −9.<br>But (−3)² = <b>9</b>."}
 {"style":"C","slug":"2026-12-24_c","when":"Winter break, 11:47 PM","chat":[["k","mom are you good at chemistry"],["k","like REALLY good"],
   ["m","define good"],["k","..."],["k","..."]],"subject":"chemistry"}        k = kid (left), m = mom (right); exactly 5 bubbles, each <= 30 characters
 {"style":"D","slug":"2026-12-22_d","ask":"Got CCl<sub>4</sub> right?"}      <= about 24 characters
Output: <slug>.mp4 (1080x1920, 30 fps, h264 + aac, lo-fi bed) or <slug>.png.
"""
import json, os, subprocess, sys, wave
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); DUR = {'A': 12, 'C': 11}
HTML = r"""<!doctype html><meta charset=utf-8><style>
@font-face{font-family:SG;font-weight:700;src:url(f/space-grotesk/files/space-grotesk-latin-700-normal.woff2)}
@font-face{font-family:K;font-weight:700;src:url(f/kalam/files/kalam-latin-700-normal.woff2)}
@font-face{font-family:K;font-weight:400;src:url(f/kalam/files/kalam-latin-400-normal.woff2)}
*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;font-family:Inter,sans-serif;color:#162E46}
.s{position:absolute;inset:0;display:none;overflow:hidden}.a{position:absolute;left:80px;right:80px;text-align:center}
.g{font-family:SG;font-weight:700;letter-spacing:-.03em;line-height:1.02}
.btn{display:inline-block;background:#F9AD35;color:#162E46;font:700 54px SG;padding:36px 54px;border-radius:32px;box-shadow:0 12px 0 #c98a1b}
.logo{position:absolute;top:150px;left:350px;width:380px;height:84px;background:#fff;border-radius:42px;text-align:center;font:700 36px/1 SG;padding-top:12px;border-bottom:6px solid #F9AD35}
.logo small{display:block;font:700 14px Inter;letter-spacing:.32em;color:#3d6b5f;margin-top:5px}
.b{position:absolute;white-space:nowrap;padding:30px 42px;border-radius:46px;font-size:50px;line-height:1.25;font-weight:500;color:#fff}
.k{left:50px;background:#2b3a4a;border-bottom-left-radius:12px}.m{right:50px;background:#599082;border-bottom-right-radius:12px}
sup,sub{font-size:.6em;line-height:0}#Ap b{color:#F9AD35}</style>
<div class=s id=A><div id=Abg style="position:absolute;inset:0"></div><div class=logo>the good grade<small>ONLINE TUTORING</small></div>
<div class="a g" id=Ah style="font-size:118px"></div>
<div id=Ac style="position:absolute;left:70px;right:70px;top:620px;background:#fff;border-radius:48px;padding:64px 20px;text-align:center"><div style="height:94px"><span id=Aq class=g style="font-size:92px;letter-spacing:0;white-space:nowrap"></span></div><div style="font-size:52px;font-weight:700;color:#3d6b5f;margin-top:34px">True or false?</div></div>
<div class="a g" id=An style="top:1050px;font-size:430px"></div><div class="a g" id=Af style="top:1010px;font-size:220px"></div>
<div class=a id=Ap style="top:1265px;color:#fff;font-size:50px;font-weight:600;line-height:1.45"></div>
<div class=a id=At style="top:1455px"><div class=btn>Try 10 free questions</div><div style="color:#fff;font-size:36px;font-weight:600;margin-top:38px">No account. No card. Link in bio.</div></div></div>
<div class=s id=C style="background:#0f1a26"><div id=Bc style="position:absolute;inset:0"></div>
<div id=Bp style="position:absolute;left:0;right:0;bottom:0;height:1190px;background:#FAF7F1;border-radius:70px 70px 0 0;text-align:center;padding:84px 70px">
<div class=g style="font-size:104px">You don't have to remember <span id=Bs></span>.</div>
<div style="font-size:48px;font-weight:600;line-height:1.35;margin:38px 0 52px;color:#3d6b5f">Our tutors do. Live, 1-on-1, online,<br>with someone who can explain it.</div>
<div class=btn>Book a free consultation</div><div style="font-size:36px;font-weight:600;margin-top:44px">goodgradetutoring.com · link in bio</div></div></div>
<div class=s id=D style="background:radial-gradient(circle at 50% 45%,#efefea,#dcdcd6);font-family:K;color:#1b2a5e">
<div class=a id=Da style="left:40px;right:40px;top:330px;font-size:86px;font-weight:700;line-height:1.2"></div>
<div class=a style="top:500px;font-size:190px;font-weight:700;line-height:1.05;color:#c44034">Prove it.</div>
<div class=a style="top:810px;font-size:96px;font-weight:700;line-height:1.25">10 more questions.<br>Free. No account.</div>
<svg style="position:absolute;left:240px;top:1070px" width=600 height=30><path d="M5 18Q150 2 300 15T595 10" stroke=#2e7a6a stroke-width=9 fill=none stroke-linecap=round /></svg>
<div class=a style="top:1180px;font-size:68px;font-weight:700;line-height:1.35;color:#2e7a6a">Practice Hub<br>link in our bio</div>
<div class=a style="top:1480px;font-size:42px;font-weight:400;color:#6b6f78">@goodgrade_tutoring</div></div>
<script>
const $=i=>document.getElementById(i),c=x=>Math.max(0,Math.min(1,x)),e=x=>1-(1-c(x))**3,bk=x=>{x=c(x);return 1+2.7*(x-1)**3+1.7*(x-1)**2};
const pop=(i,t,at,d=.35)=>{let u=c((t-at)/d);$(i).style.opacity=c(u*3);$(i).style.transform=`scale(${.7+.3*bk(u)})`};
const up=(i,t,at,h=60)=>{let u=e((t-at)/.4);$(i).style.opacity=u;$(i).style.transform=`translateY(${h*(1-u)}px)`};
const dots=t=>'<svg width=106 height=60>'+[0,1,2].map(k=>`<circle cx=${18+k*35} cy=${30-8*Math.max(0,Math.sin(t*7-k*.8))} r=11 fill=#fff />`).join('')+'</svg>';
let S;window.setup=s=>{S=s;for(const x of'ACD')$(x).style.display=x==s.style?'block':'none';
if(s.style=='A'){$('Aq').innerHTML=s.claim;let z=92;while($('Aq').offsetWidth>880)$('Aq').style.fontSize=--z+'px';$('Af').textContent=s.verdict;$('Af').style.color=/^F/.test(s.verdict)?'#ff7a66':'#8fd1b9';$('Ap').innerHTML=s.why}
if(s.style=='C'){let y=290,h=`<div class=a style="top:170px;color:#fff;font-size:46px;font-weight:700">${s.when}</div>`,p='';s.chat.forEach(([w,x],i)=>{if(i)y+=p==w?130:150;p=w;h+=`<div class="b ${w}" id=b${i} style="top:${y}px">${x}</div>`});y+=p=='m'?130:150;$('Bc').innerHTML=h+`<div class="b m" id=b5 style="top:${y}px;width:190px;height:122px"></div>`;$('Bs').textContent=s.subject}
if(s.style=='D')$('Da').innerHTML=s.ask;
// anything wider than the screen is an error
return [...document.querySelectorAll('.b,#Da,#Ap,#Bp .g')].filter(x=>x.offsetParent&&(x.scrollWidth>x.clientWidth+2||x.getBoundingClientRect().left<30||x.getBoundingClientRect().right>1050&&!x.closest('#Bp'))).map(x=>x.textContent)};
window.draw=t=>{if(S.style=='A'){let r=t>=6.2;$('Abg').style.background=r?'#162E46':'#F9AD35';$('Ah').style.color=r?'#fff':'#162E46';$('Ah').innerHTML=r?"Time's up.":'You have<br>5 seconds.';$('Ah').style.top=r?'370px':'310px';
up('Ac',t,.7,200);let n=5-Math.floor(t-1.2),f=(t-1.2)%1;$('An').textContent=t>=1.2&&!r?n:'';$('An').style.transform=`scale(${1+.25*(1-e(f/.35))})`;pop('Af',t,6.2);up('Ap',t,7);up('At',t,8.7)}
if(S.style=='C'){[0,.9,2,3.2,4.1].forEach((a,i)=>pop('b'+i,t+(i?0:1),a,.25));$('b5').style.opacity=t>5?1:0;$('b5').innerHTML=dots(t);let u=e((t-6.4)/.6);$('Bp').style.transform=`translateY(${1200*(1-u)}px)`;$('Bc').style.transform=`translateY(${-430*u}px)`;$('Bc').style.opacity=1-.35*u}}
</script>"""

def bed(path, secs):
    sys.path.insert(0, HERE)
    from music import lofi_rhodes, SR
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((lofi_rhodes(secs) * .55 * 32767).astype('<i2').tobytes())

def main():
    specs = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True); stills = '--stills' in sys.argv
    page_file = os.path.join(HERE, '_promo.html'); open(page_file, 'w').write(HTML)
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={'width': 1080, 'height': 1920}); g.goto('file://' + page_file)
        g.evaluate('Promise.all([...document.fonts].map(f=>f.load())).then(()=>0)')
        for s in specs:
            bad = g.evaluate('s=>setup(s)', s)
            if bad: raise SystemExit(f"{s['slug']}: text too wide, shorten: {bad}")
            o = os.path.join(out, s['slug'])
            if s['style'] == 'D': g.screenshot(path=o + '.png'); print('built', o); continue
            if stills:
                for t in ((3.3, 11) if s['style'] == 'A' else (5.5, 10)): g.evaluate(f'draw({t})'); g.screenshot(path=f'{o}_{t}.png')
                continue
            d = DUR[s['style']]; bed(o + '.wav', d)
            f = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-i', o + '.wav', '-c:v', 'libx264', '-crf', '18',
                                  '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-movflags', '+faststart', o + '.tmp.mp4'], stdin=subprocess.PIPE)
            for i in range(d * 30): g.evaluate(f'draw({i / 30})'); f.stdin.write(g.screenshot(type='jpeg', quality=92))
            f.stdin.close()
            if f.wait(): raise SystemExit('ffmpeg failed')
            os.replace(o + '.tmp.mp4', o + '.mp4'); os.remove(o + '.wav'); print('built', o)
main()
