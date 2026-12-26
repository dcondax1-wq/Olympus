"""The look of every page we hand a client (lane a-ops, 2026-12-26).

The agency's own brand (values of tools/web_public/agency/launch/brand.css, lane a-site): cool paper, ink, ONE signal red for the main action only.
The client's color is only on the client's own things (mark, cards, posts). Light and dark with a button, prints on white. css and script are
inline, so the folder opens offline; the two brand fonts are copied next to index.html when the site has them (else the system sans).
"""
from __future__ import annotations

import html
import os
import re

from agency.upsells import common as K

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "tools", "web_public", "agency", "launch", "fonts")
HAS_FONTS = all(os.path.isfile(os.path.join(FONTS, f)) for f in ("bricolage.woff2", "instrument.woff2"))

CSS = """
*{box-sizing:border-box}
@font-face{font-family:Bricolage;src:url("ROOTfonts/bricolage.woff2") format("woff2");font-weight:200 800;font-display:swap}
@font-face{font-family:Instrument;src:url("ROOTfonts/instrument.woff2") format("woff2");font-weight:400 700;font-display:swap}
:root{--bg:#f4f6fa;--sf:#fff;--ink:#0d1524;--soft:#4a566d;--line:#d9dfe9;--line2:#8791a5;--fill:#d12e1a;--press:#b02513;--on:#fff;--good:#0b7a55;--dis:Bricolage,-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;--sans:Instrument,-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;color-scheme:light}
[data-theme=dark]{--bg:#0a0e17;--sf:#131a28;--ink:#eef2f8;--soft:#a5b0c4;--line:#242d3f;--line2:#66728a;--fill:#d63420;--press:#b92a18;--good:#4fd1a0;color-scheme:dark}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:400 1.0625rem/1.55 var(--sans);overflow-wrap:break-word}
.w{max-width:1040px;margin:0 auto;padding:0 24px}
.lh{display:flex;align-items:center;gap:12px;padding:16px 0;min-height:76px}
.lh svg,.lh img.logo{width:44px;height:44px;flex:none;border-radius:10px;object-fit:contain}
.lh b{display:block;line-height:1.25}.lh small{display:block;color:var(--soft);font-size:.875rem}
.lh .r{margin-left:auto;display:flex;gap:8px;align-items:center}
.lh a.back{display:inline-flex;align-items:center;min-height:44px;padding:0 4px;color:var(--ink);font-weight:600;white-space:nowrap}
.tb{width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer;display:grid;place-items:center;padding:0}
.lh .tb svg{width:20px;height:20px;border-radius:0}
.samp{border-top:1px solid var(--line);border-bottom:1px solid var(--line);color:var(--soft);font-size:.9375rem;padding:8px 0}
h1,h2{font-family:var(--dis)}h1{font-size:clamp(2.25rem,1.35rem + 4.2vw,4.25rem);line-height:1.02;letter-spacing:-.035em;font-weight:750;margin:48px 0 16px;max-width:15ch;text-wrap:balance}
h2{font-size:clamp(1.5rem,1.25rem + 1vw,2rem);line-height:1.15;letter-spacing:-.02em;font-weight:700;margin:0 0 8px;text-wrap:balance}
h3{font-size:1.0625rem;line-height:1.35;font-weight:700;margin:24px 0 4px}
p{margin:0 0 12px;max-width:66ch}
.lede{font-size:clamp(1.125rem,1.05rem + .4vw,1.3125rem);color:var(--soft);max-width:48ch;margin-bottom:32px;line-height:1.45}
section{border-top:1px solid var(--line);padding:40px 0}
.two{display:grid;gap:16px 48px;grid-template-columns:minmax(0,1fr)}.two>div,.po>*{min-width:0}
@media(min-width:820px){.two{grid-template-columns:260px minmax(0,1fr)}section{padding:56px 0}h1{margin-top:72px}}
.soft{color:var(--soft)}.num{font-variant-numeric:tabular-nums}
a{color:inherit;text-underline-offset:3px}a:hover{text-decoration-thickness:2px}
ul.l,ol.l{list-style:none;margin:0;padding:0}ul.l>li,ol.l>li{padding:12px 0;border-top:1px solid var(--line);max-width:74ch}ul.l>li:first-child,ol.l>li:first-child{border-top:0;padding-top:0}
ul.l b,ol.l b{font-weight:650}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:0 20px;border-radius:8px;border:1.5px solid var(--line2);background:none;color:var(--ink);font:650 1rem/1.1 var(--sans);text-decoration:none;cursor:pointer}
.btn.p{background:var(--fill);border-color:var(--fill);color:var(--on)}
.btn.s{min-height:48px;padding:0 16px;font-size:.9375rem}
.btn:hover,.tb:hover{border-color:var(--ink)}.btn.p:hover{background:var(--press);border-color:var(--press)}.btn:active{opacity:.75}.btns{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}
:focus-visible{outline:3px solid var(--ink);outline-offset:2px}
.txt{white-space:pre-wrap;margin:8px 0;padding:0 0 0 16px;border-left:2px solid var(--line2);font:inherit;max-width:66ch}
.cp{margin:0 0 32px}.cp:last-child{margin-bottom:0}.cp .hd{display:flex;justify-content:space-between;align-items:center;gap:12px}.cp .hd h3{margin:0}.cp .m{color:var(--soft);font-size:.9375rem;margin:0}
.scr{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -24px;padding:0 24px}
table{border-collapse:collapse;width:100%;font-size:1rem}th,td{text-align:left;vertical-align:top;padding:12px 16px 12px 0;border-top:1px solid var(--line)}thead th{border-top:0;color:var(--soft);font-weight:600;font-size:.9375rem}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;padding-right:0}
label{display:block;font-weight:600;margin:0 0 4px}input,textarea,select{width:100%;min-height:48px;padding:8px 12px;font:inherit;font-size:1rem;color:inherit;background:var(--sf);border:1.5px solid var(--line2);border-radius:8px}textarea{min-height:96px}
.f input::placeholder,textarea::placeholder{color:var(--soft);opacity:1}.f{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}
.ck{display:flex;gap:4px;align-items:flex-start;padding:0;border-top:1px solid var(--line);font-weight:400;margin:0;min-height:48px;cursor:pointer}.ck span{padding:12px 0}.ck span span{padding:0}input[type=checkbox]{-webkit-appearance:none;appearance:none;width:48px;height:48px;min-height:0;flex:none;margin:0 0 0 -12px;padding:0;border:0;background:none;display:grid;place-items:center;cursor:pointer;border-radius:8px}input[type=checkbox]::before{content:"";width:24px;height:24px;border:1.5px solid var(--line2);border-radius:6px;background:var(--sf);grid-area:1/1}input[type=checkbox]::after{content:"";width:7px;height:13px;border:solid #fff;border-width:0 3px 3px 0;transform:translateY(-2px) rotate(45deg);opacity:0;grid-area:1/1}input[type=checkbox]:checked::before{background:#0b7a55;border-color:#0b7a55}input[type=checkbox]:checked::after{opacity:1}
.ck:has(input:checked) span{color:var(--soft)}
footer{border-top:1px solid var(--line);padding:32px 0 calc(48px + env(safe-area-inset-bottom));color:var(--soft);font-size:.9375rem}
@media(max-width:560px){.w{padding:0 20px}.scr{margin:0 -20px;padding:0 20px}h1{margin-top:32px}.lh small{display:none}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
#po{display:none}@page{margin:14mm}@media print{.only body>*{display:none!important}.only #po{display:block!important}footer{break-before:avoid}.ck input{display:block}input[type=checkbox]::before{display:block;border:1px solid #000}:root,[data-theme=dark]{--bg:#fff;--sf:#fff;--ink:#000;--soft:#333;--line:#ccc;color-scheme:light}.np{display:none!important}h1{margin-top:16px;font-size:30pt}section{padding:16px 0;break-inside:avoid}body{font-size:10.5pt}.w{max-width:none;padding:0}input,textarea{border:0;border-bottom:1px solid #999;border-radius:0;min-height:0;padding:2px 0}}
"""
HEAD_JS = ("(function(){var d=document.documentElement,t;try{t=localStorage.getItem('look')}catch(e){}"
           "d.dataset.theme=t||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light')})()")
JS = """
document.addEventListener('click',function(e){var b=e.target.closest('[data-look],[data-copy],[data-print]');if(!b)return;
if('look' in b.dataset){var d=document.documentElement,t=d.dataset.theme==='dark'?'light':'dark';d.dataset.theme=t;try{localStorage.setItem('look',t)}catch(x){}return}
if('print' in b.dataset){var R=document.documentElement,o=null;if(b.dataset.print){o=document.createElement('div');o.id='po';document.querySelectorAll(b.dataset.print).forEach(function(x){o.appendChild(x.cloneNode(true))});document.body.appendChild(o);R.classList.add('only');addEventListener('afterprint',function(){o.remove();R.classList.remove('only')},{once:true})}print();return}
var el=document.getElementById(b.dataset.copy),s=el.value!==undefined&&el.tagName!=='LI'?el.value:el.textContent,done=function(){var o=b.dataset.o||(b.dataset.o=b.textContent);b.textContent='Copied';clearTimeout(b._t);b._t=setTimeout(function(){b.textContent=o},1600)};
var old=function(){var a=document.createElement('textarea');a.value=s;a.style.cssText='position:fixed;opacity:0';document.body.appendChild(a);a.select();try{if(document.execCommand('copy'))done()}finally{a.remove()}};
if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(s).then(done,old);else old()});
(function(){var k='SAVEKEY',v={};try{v=JSON.parse(localStorage.getItem(k)||'{}')}catch(e){}
document.querySelectorAll('[data-s]').forEach(function(i){var n=i.dataset.s;if(n in v){if(i.type==='checkbox')i.checked=!!v[n];else i.value=v[n]}
i.addEventListener('input',function(){v[n]=i.type==='checkbox'?i.checked:i.value;try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}})})})();
"""


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def initials(name: str) -> str:
    w = [x for x in re.findall(r"[A-Za-z0-9]+", name) if x.lower() not in ("the", "and", "of", "a", "an", "llc", "inc", "co")]
    return ("".join(x[0] for x in w[:2]) or "A").upper()


def mark(job, size: int = 64, bg: str | None = None, ink: str | None = None) -> str:
    """The letter mark: used only until there is a real logo."""
    if job.mark_svg and not bg:                                             # the website's own mark, so every page shows the same one
        return re.sub(r"<svg ", f'<svg width="{size}" height="{size}" role="img" aria-label="{esc(job.name)}" ', job.mark_svg.strip(), count=1)
    p = K.palette(job.color)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{size}" height="{size}" role="img" aria-label="{esc(job.name)}"><rect width="64" height="64" rx="14" fill="{bg or p["fill"]}"/>'
            f'<text x="32" y="42" text-anchor="middle" font-family="Helvetica Neue,Arial,sans-serif" font-size="28" font-weight="700" letter-spacing="-1" fill="{ink or p["ink"]}">{esc(initials(job.name))}</text></svg>')


SUN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 3.5v17a8.5 8.5 0 0 0 0-17z" fill="currentColor" stroke="none"/></svg>'


def page(job, title: str, body: str, *, h1: str = "", lede: str = "", label: str = "", home: str = "../index.html", css: str = "", js: str = "", key: str = "", foot: str = "") -> str:
    c = CSS.replace("ROOT", home[: -len("index.html")] if home.endswith("index.html") else "" if label == "Everything we made" else "../") if HAS_FONTS else re.sub(r"@font-face\{[^}]*\}\n", "", CSS)
    back = f'<a class="back" href="{esc(home)}">All work</a>' if home else ""
    samp = '<div class="samp">Sample: a made-up business, to show the work.</div>' if job.sample else ""
    by = f'Made by {esc(job.agency["name"])}. ' if job.agency["name"] else ""
    save = f"{job.slug}.{key or re.sub(r'[^a-z0-9]+', '-', title.lower())}"
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex">'
            f'<title>{esc(title)} | {esc(job.name)}</title><script>{HEAD_JS}</script><style>{c}{css}</style></head>\n<body><div class="w">'
            f'<header class="lh">{mark(job, 44)}<div><b>{esc(job.name)}</b><small>{esc(label or title)}</small></div><div class="r np">{back}'
            f'<button class="tb" type="button" data-look aria-label="Light or dark">{SUN}</button></div></header>{samp}<main>'
            + (f'<h1>{esc(h1)}</h1>' if h1 else "") + (f'<p class="lede">{esc(lede)}</p>' if lede else "") + body
            + f'</main><footer>{foot or by + "Prepared for " + esc(job.name) + ", " + f"{job.today:%B} {job.today.day}, {job.today.year}."}</footer></div><script>{JS.replace("SAVEKEY", save)}{js}</script></body></html>\n')


def sec(title: str, body: str, note: str = "") -> str:
    """A section: the title on the left, the content on the right (stacked on a phone)."""
    return f'<section class="two"><div><h2>{esc(title)}</h2>{f"<p class=soft>{esc(note)}</p>" if note else ""}</div><div>{body}</div></section>'


_n = [0]


def copy(title: str, text: str, meta: str = "") -> str:
    """A text to copy with one tap."""
    _n[0] += 1
    i = f"c{_n[0]}"
    return (f'<div class="cp"><div class="hd"><h3>{esc(title)}</h3><button class="btn s np" type="button" data-copy="{i}">Copy</button></div>'
            + (f'<p class="m">{esc(meta)}</p>' if meta else "") + f'<div class="txt" id="{i}">{esc(text)}</div></div>')


def ul(items) -> str:
    return '<ul class="l">' + "".join(f"<li>{x if isinstance(x, H_) else esc(x)}</li>" for x in items) + "</ul>"


class H_(str):
    """ready html inside a list"""


def checks(items, prefix: str) -> str:
    return "".join(f'<label class="ck"><input type="checkbox" data-s="{prefix}{i}"><span>{x if isinstance(x, H_) else esc(x)}</span></label>' for i, x in enumerate(items))


def table(head, rows, num=()) -> str:
    c = lambda j: ' class="n"' if j in num else ""
    return ('<div class="scr"><table><thead><tr>' + "".join(f"<th{c(j)}>{esc(h)}</th>" for j, h in enumerate(head)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td{c(j)}>{x if isinstance(x, H_) else esc(x)}</td>" for j, x in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>")


def put(folder: str, name: str, text: str) -> str:
    path = os.path.join(folder, *name.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path
