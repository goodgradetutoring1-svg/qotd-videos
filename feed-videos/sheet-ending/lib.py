"""Shared builder for the 6th–12th chapter cheat sheets (copy of the Project's site-extras/chapter-sheets-6-12/lib.py)."""
import subprocess, pathlib, re
HERE = pathlib.Path(__file__).parent
FD = HERE / "node_modules/@fontsource"
def _font(fam, path, w):
    return f"@font-face{{font-family:'{fam}';src:url('file://{FD}/{path}') format('woff2');font-weight:{w}}}"
FONTS = "\n".join([
    _font("Inter", "inter/files/inter-latin-400-normal.woff2", 400),
    _font("Inter", "inter/files/inter-latin-500-normal.woff2", 500),
    _font("Inter", "inter/files/inter-latin-600-normal.woff2", 600),
    _font("Inter", "inter/files/inter-latin-700-normal.woff2", 700),
    _font("Space Grotesk", "space-grotesk/files/space-grotesk-latin-500-normal.woff2", 500),
    _font("Space Grotesk", "space-grotesk/files/space-grotesk-latin-700-normal.woff2", 700),
])
CSS = FONTS + """
:root{--navy:#1B334B;--gold:#F8B045;--green:#5E9C88;--dgreen:#3D6B5F;--mint:#E3EFEB;--cream:#FFF6E6;--line:#D9E2E7;--muted:#5B6B78;--ink:#22303D;--red:#9B2C2C}
@page{size:letter;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:Inter,sans-serif;color:var(--ink);font-size:10pt;line-height:1.42}
.page{width:8.5in;height:11in;padding:.42in .5in .3in;position:relative;page-break-after:always;overflow:hidden;display:flex;flex-direction:column}
.page:last-child{page-break-after:auto}
.page>*{flex-shrink:0}
h1,h2,h3{font-family:'Space Grotesk',sans-serif;color:var(--navy);margin:0}
.hero{background:var(--navy);border-radius:14px;padding:16px 20px 15px;color:#fff;position:relative;overflow:hidden}
.hero .k{color:var(--gold);font-size:7.5pt;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.hero h1{color:#fff;font-size:24pt;margin:3px 0 4px}
.hero p{margin:0;font-size:9.5pt;color:#D6E0E8;max-width:5.3in}
.hero .dot{position:absolute;right:-28px;top:-34px;width:130px;height:130px;border-radius:50%;background:var(--gold)}
.run{font-size:7.5pt;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--dgreen);margin-bottom:8px}
.card{border:1.3px solid var(--line);border-radius:12px;padding:11px 14px}
.card h2{font-size:12.5pt;margin-bottom:6px}
.mint{background:var(--mint);border-color:var(--mint)}
.cream{background:var(--cream);border-color:#F3D9A6}
.row{display:grid;gap:10px;margin-top:10px}
.c2{grid-template-columns:1fr 1fr}
.c55{grid-template-columns:1.25fr 1fr}
p{margin:0 0 4px}
ul,ol{margin:0;padding-left:16px}
li{margin-bottom:2px}
.tr{display:grid;grid-template-columns:auto 1fr;gap:3px 10px}
.tr b{color:var(--navy);white-space:nowrap}
.steps{counter-reset:s;list-style:none;padding:0;margin:0}
.steps li{counter-increment:s;position:relative;padding-left:22px;margin-bottom:3px}
.steps li:before{content:counter(s);position:absolute;left:0;top:1px;width:16px;height:16px;border-radius:50%;background:var(--navy);color:#fff;font-size:7.5pt;font-weight:700;display:flex;align-items:center;justify-content:center}
.q{background:#fff;border-radius:8px;padding:6px 9px;margin-bottom:6px}
.watch{background:var(--cream);border-left:4px solid var(--gold);border-radius:6px;padding:6px 9px;margin-top:6px;font-size:9.3pt}
.watch b:first-child{color:var(--red)}
.hook{background:var(--mint);border-radius:6px;padding:5px 9px;margin-top:6px;font-size:9.3pt}
.mint .hook{background:#fff}
.try{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}
.try div{border:1.3px dashed var(--green);border-radius:8px;padding:6px 8px;font-size:9.3pt;min-height:56px;background:#fff}
.try div b{display:block;font-family:'Space Grotesk';color:var(--dgreen)}
.ans{font-size:8.2pt;color:var(--muted);margin-top:7px}
.foot{margin-top:auto;border-top:1px solid var(--line);padding-top:6px;display:flex;justify-content:space-between;font-size:7.5pt;color:var(--muted)}
.foot b{color:var(--navy)}
.src{font-size:7.5pt;color:var(--muted);margin-top:6px}
.clue{width:100%;border-collapse:collapse;font-size:9.2pt}
.clue td{padding:3px 6px;border-bottom:1px solid var(--line);vertical-align:top}
.clue td:first-child{font-weight:600;color:var(--navy);width:40%}
.stuck{display:flex;gap:8px;flex-wrap:wrap}
.stuck span{background:#fff;border:1.3px solid var(--line);border-radius:999px;padding:2px 10px;font-size:9pt}
.calc{display:block;font-size:9.3pt;color:var(--dgreen)}
table.rt{border-collapse:collapse;margin:4px auto 0;font-size:9.3pt}
table.rt td,table.rt th{border:1.2px solid var(--navy);padding:3px 10px;text-align:center}
table.rt th{background:var(--navy);color:#fff;font-family:'Space Grotesk'}
.eq{font-family:'Space Grotesk';font-weight:700;color:var(--navy)}
sub,sup{font-size:70%}
"""
def S(items): return '<ol class="steps">' + "".join(f"<li>{x}</li>" for x in items) + "</ol>"
def TR(pairs): return '<div class="tr">' + "".join(f"<b>{a}</b><span>{b}</span>" for a, b in pairs) + "</div>"
def RT(head, rows):
    h = "<tr>" + "".join(f"<th>{c}</th>" for c in head) + "</tr>"
    return '<table class="rt">' + h + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def W(t): return ("watch", t)
def H(t): return ("hook", t)
def card(c):
    boxes = "".join(f'<div class="{k}">{t}</div>' for k, t in c.get("boxes", []))
    q = f'<div class="q">{c["q"]}</div>' if c.get("q") else ""
    return f'<div class="card {c.get("cls","")}"><h2>{c["h"]}</h2>{q}{c["body"]}{boxes}</div>'
def foot(t):
    return (f'<div class="foot"><span><b>The Good Grade Tutoring · goodgradetutoring.com</b></span>'
            f'<span>{t}: goodgradetutoring.com/practice-hub/try-free/</span></div>')
def page1(t):
    clue = f'<div class="card"><h2>{t["clueH"]}</h2><table class="clue">' + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in t["clues"]) + "</table></div>"
    p1 = f'''<section class="page">
<div class="hero"><div class="dot"></div><div class="k">{t["kicker"]}</div><h1>{t["title"]}</h1><p>{t["sub"]}</p></div>
<div class="row c2">{card(t["A"])}{card(t["B"])}</div>
<div class="row c2">{card(t["C"])}{card(t["D"])}</div>
<div class="row c55">{card(t["EX"])}{clue}</div>
<div class="row">{card(t["G"])}</div>
<div class="row c2">{card(t["H"])}{card(t["I"])}</div>
{foot(t["foot"])}</section>'''
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{p1}</body></html>'
def build1(name, t):
    h = HERE / f"{name}.html"; h.write_text(page1(t), encoding="utf-8")
    pdf = HERE / f"{name}.pdf"
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files",
                    "--no-pdf-header-footer", f"--print-to-pdf={pdf}", f"file://{h}"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return pdf
