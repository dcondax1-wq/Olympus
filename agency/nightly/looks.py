"""Eight looks for the nightly draft websites. Each has ONE idea only its trade could have, its own type, colours, layout and motion:

  storm    roofer       drag the storm off the roof (two renders of the same roof)
  dial     heating      turn the heat up: the snowy street becomes a warm room
  asks     plumber      tap what is wrong, get what to do right now
  switch   electrician  one light switch, the whole house comes on
  pencil   remodeler    pull the pencil drawing away, the finished room is under it
  seasons  landscaper   four seasons, one yard
  poster   auto shop    the name as big as the garage door
  swatch   painter      tap a colour, the wall changes

page(biz, look) -> one HTML file: inline CSS + JS, pictures and fonts from ../kit/ only, works without JS, with reduced motion and with
a keyboard. biz: name, trade (words.TRADES key), town, state, phone10, phone, week (hours or None), towns (nearby), seed.
"""
from __future__ import annotations

import html
import re

from agency.nightly import words as W

LOOKS = ("storm", "dial", "asks", "switch", "pencil", "seasons", "poster", "swatch")
E = lambda s: html.escape(str(s or ""), quote=True)  # noqa: E731
TPL = False      # True while agency/nightly/export.py writes the same looks as templates for the finished client sites ([[name]] and so on)


def pic(name, alt="", cls="", hero=False):
    if TPL:
        return f"[[pic:{name}|{E(alt)}|{cls}|{int(hero)}]]"
    a = f'alt="{E(alt)}"' if alt else 'alt=""'
    pr = 'fetchpriority="high"' if hero else 'loading="lazy" decoding="async"'
    return (f'<picture class="{cls}"><source media="(max-aspect-ratio: 4/5)" srcset="../kit/img/{name}-p.webp" width="720" height="1200">'
            f'<img src="../kit/img/{name}-w.webp" width="1440" height="900" {a} {pr}></picture>')


def flat(name, alt=""):
    if TPL:
        return f"[[flat:{name}|{E(alt)}]]"
    return f'<img src="../kit/img/{name}-w.webp" width="1440" height="900" alt="{E(alt)}" loading="lazy" decoding="async">'


def fonts(*fs):
    out = "".join(f"@font-face{{font-family:'{fam}';src:url(../kit/fonts/{file}.woff2) format('woff2');font-weight:{wt};font-display:swap}}" for fam, file, wt in fs)
    return out


BASE = """*{box-sizing:border-box;margin:0}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}body{font:400 17px/1.55 var(--t);color:var(--ink);background:var(--bg);overflow-x:clip;padding-bottom:calc(76px + env(safe-area-inset-bottom))}
img{display:block;max-width:100%;height:auto}a{color:inherit}button{font:inherit;color:inherit;cursor:pointer}h1,h2,h3{font-family:var(--d);line-height:1.04;text-wrap:balance}p{text-wrap:pretty}
:focus-visible{outline:3px solid var(--hot);outline-offset:3px}
.note{position:relative;z-index:9;background:var(--nb,#111);color:var(--nt,#fff);font:500 13px/1.35 var(--t);padding:8px 16px;text-align:center}
.w{width:min(1240px,100% - 40px);margin-inline:auto}section{padding:clamp(64px,9vw,128px) 0;position:relative}
h2{font-size:clamp(32px,4.6vw,60px);max-width:16ch}.call{display:inline-flex;align-items:center;justify-content:center;min-height:54px;padding:0 26px;background:var(--hot);color:var(--on);font-weight:700;text-decoration:none;white-space:nowrap}
.hero{position:relative;min-height:min(calc(100svh - 34px),1100px);overflow:hidden;padding:0;display:grid}.hero picture,.hero picture img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.top{position:absolute;z-index:5;inset:0 0 auto;padding:18px max(20px,calc(50% - 620px));display:flex;justify-content:space-between;align-items:center;gap:16px}.top b{font:700 clamp(21px,2vw,29px)/1.08 var(--d);max-width:20ch}
.top nav{display:none;gap:28px}.top nav a{text-decoration:none;font-weight:500;padding:10px 0}
.bar{position:fixed;z-index:20;inset:auto 0 0;padding:10px 14px calc(10px + env(safe-area-inset-bottom));background:var(--bg);border-top:1px solid color-mix(in srgb,var(--ink) 16%,transparent)}.bar .call{width:100%}
details{border-top:1px solid color-mix(in srgb,var(--ink) 22%,transparent)}details:last-of-type{border-bottom:1px solid color-mix(in srgb,var(--ink) 22%,transparent)}summary{list-style:none;padding:20px 34px 20px 0;font-weight:600;font-size:clamp(18px,1.6vw,21px);line-height:1.3;cursor:pointer;position:relative}summary::-webkit-details-marker{display:none}
summary::after{content:"+";position:absolute;right:4px;top:16px;font-size:26px;font-weight:400;line-height:1.2}details[open] summary::after{content:"\\2212"}details p{padding:0 0 22px;max-width:62ch}
.slot{border:2px dashed color-mix(in srgb,var(--ink) 34%,transparent);display:grid;place-items:center;text-align:center;padding:24px;min-height:150px;font-weight:500}
.fine{font-size:14px;opacity:.82}.hours{border-collapse:collapse;width:100%;max-width:380px}.hours td{padding:7px 0;border-bottom:1px solid color-mix(in srgb,currentColor 18%,transparent)}.hours td+td{text-align:right}
.big{font:700 clamp(38px,8.6vw,128px)/1 var(--d);text-decoration:none;display:inline-block;white-space:nowrap;padding:8px 0}
input[type=range]{position:absolute;opacity:0;pointer-events:none;width:1px;height:1px}
@media(max-width:899.98px){.hero .call{display:none}.hero{min-height:calc(100svh - 124px)}}
@media(min-width:900px){body{padding-bottom:0}.bar{display:none}.top nav{display:flex}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;scroll-behavior:auto!important}}
"""


def rows(items, tag="li"):
    if isinstance(items, str):
        return items
    return "".join(f"<{tag}><h3>{E(a)}</h3><p>{E(b)}</p></{tag}>" for a, b in items)


def hours(b, none="Hours go here. Tell us when you answer the phone."):
    if TPL:
        return "[[hours]]"
    if not b.get("week"):
        return f'<p class="slot">{E(none)}</p>'
    t = lambda m: f"{(m // 60 - 1) % 12 + 1}{':%02d' % (m % 60) if m % 60 else ''} {'am' if (m // 60) % 24 < 12 else 'pm'}"  # noqa: E731
    days = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    return '<table class="hours">' + "".join(f"<tr><td>{d}</td><td>{', '.join(t(a) + ' to ' + t(z) for a, z in w) or 'Closed'}</td></tr>" for d, w in zip(days, b["week"])) + "</table>"


def faq(T, b):
    if TPL:
        return "[[faq]]"
    q = T["faq"] + [("Where do you work?", f"In {b['town']} and the towns around it" + (f": {', '.join(b['towns'][:5])}. " if b["towns"] else ". ") + "Not sure if you are too far out? Call and ask."),
                    ("What does it cost to ask?", f"A phone call costs nothing. {b['name']} can put the price of a first visit here, so nobody has to wonder.")]
    return "".join(f"<details{' open' if i == 0 else ''}><summary>{E(a)}</summary><p>{E(z)}</p></details>" for i, (a, z) in enumerate(q))


def price_text(shop):
    return ("You hear the price before the work starts. Small jobs have one price. Bigger ones are written down line by line, so you can see what you pay for and what can wait."
            if not shop else "You hear the price before anyone picks up a tool. Parts and work are listed apart, so you can see what you pay for and what can wait.")


def drag_js(sel, start, end):
    """one slider (keyboard) + a finger on the picture, both move --x"""
    return (f"(function(){{var h=document.querySelector('{sel}'),r=h.querySelector('input'),go=0;function s(v){{v=Math.max(0,Math.min(100,v));h.style.setProperty('--x',v+'%');r.value=v}}"
            f"r.addEventListener('input',function(){{go=1;s(+r.value)}});var d=0;function m(e){{var b=h.getBoundingClientRect();s((e.clientX-b.left)/b.width*100)}}"
            f"h.addEventListener('pointerdown',function(e){{if(e.target.closest('a'))return;go=1;d=1;m(e)}});addEventListener('pointermove',function(e){{if(d)m(e)}});addEventListener('pointerup',function(){{d=0}});addEventListener('pointercancel',function(){{d=0}});"
            f"if(matchMedia('(prefers-reduced-motion:reduce)').matches)return s({end});var t0;s({start});requestAnimationFrame(function f(t){{if(go)return;t0=t0||t;var k=Math.min(1,Math.max(0,(t-t0-500)/1700));k=1-Math.pow(1-k,3);s({start}+({end}-{start})*k);if(k<1)requestAnimationFrame(f)}})}})();")


def top(b, links=(("Services", "#services"), ("Prices", "#prices"), ("Questions", "#questions"), ("Call", "#call"))):
    return f'<header class="top"><b>{E(b["name"])}</b><nav aria-label="Page">' + "".join(f'<a href="{h}">{t}</a>' for t, h in links) + "</nav></header>"


def fit(name, lo, hi, per):
    """a font size that keeps the longest word on one line and a long name on few lines: vw by the longest word"""
    if TPL:
        return f"[[fit:{lo}|{hi}|{per}]]"
    longest = max((len(w) for w in name.split()), default=8)
    return f"min(clamp({lo}px,{min(26, per / max(5, longest)):.2f}vw,{hi}px),{round(66 / min(5, max(2, len(name.split()))))}svh)"


# ------------------------------------------------------------------------------------------------ the looks: (css, body, js)
def storm(b, T, v):
    pal = [("#eef1f3", "#17222c", "#ffd21f", "#17222c"), ("#f1f0ec", "#1d2422", "#ff6a2b", "#1d1208"), ("#edf2f1", "#122a2e", "#b8f04a", "#122a2e")][v % 3]
    css = fonts(("D", "big-shoulders-display", "400 900"), ("T", "hanken-grotesk", "400 800")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:{pal[3]};--nb:{pal[1]};--d:'D',sans-serif;--t:'T',sans-serif}}" + BASE + """
.hero{--x:50%;color:#fff;touch-action:pan-y;cursor:ew-resize;background:#3a4650}.hero .sun{position:absolute;inset:0;clip-path:polygon(0 0,calc(var(--x) + 9%) 0,calc(var(--x) - 9%) 100%,0 100%)}
.hero .cut{position:absolute;inset:0;background:#fff;clip-path:polygon(calc(var(--x) + 9%) 0,calc(var(--x) + 9% + 4px) 0,calc(var(--x) - 9% + 4px) 100%,calc(var(--x) - 9%) 100%)}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#0e1a24b8 0,#0e1a2400 26%,#0e1a2400 45%,#0e1a24cc 100%);pointer-events:none}
.rain{position:absolute;inset:0;clip-path:polygon(calc(var(--x) + 9%) 0,100% 0,100% 100%,calc(var(--x) - 9%) 100%);background:repeating-linear-gradient(102deg,#fff0 0 13px,#ffffff30 13px 14px,#fff0 14px 31px);background-size:240px 460px;animation:r .7s linear infinite}@keyframes r{to{background-position:-98px 460px}}
.say{position:relative;z-index:3;align-self:end;padding:120px 0 clamp(28px,5vw,64px);pointer-events:none}.say a{pointer-events:auto}.say h1{font-weight:900;font-size:clamp(50px,9.4vw,150px);line-height:.88;max-width:11ch;text-transform:uppercase}.say p{font-size:clamp(18px,1.6vw,22px);margin:16px 0 22px;max-width:34ch}
h2{font-weight:900;text-transform:uppercase;font-size:clamp(44px,7vw,104px);line-height:.9}.srv{list-style:none;padding:0;margin-top:48px;display:grid;gap:0}.srv li{display:grid;gap:8px;padding:26px 0;border-top:3px solid var(--ink)}.srv h3{font-size:clamp(30px,3.6vw,52px);font-weight:800}
.two{display:grid;gap:36px}.dark{background:var(--ink);color:var(--bg);--c:var(--bg)}.dark details,.dark .slot{border-color:#ffffff50}.steps{list-style:none;padding:0;display:grid;gap:28px;margin-top:40px}.steps h3{font-size:34px;font-weight:800;margin-bottom:4px}
.shots{display:grid;gap:20px}.shots img{width:100%;aspect-ratio:3/2;object-fit:cover}.end{background:var(--hot);color:var(--on)}.end .slot{border-color:currentColor}
@media(min-width:900px){.srv li{grid-template-columns:1fr 1fr;align-items:baseline}.two{grid-template-columns:5fr 7fr}.steps{grid-template-columns:repeat(3,1fr)}.shots{grid-template-columns:7fr 5fr}.shots .slot{min-height:100%}}"""
    body = f"""<div class="hero">{pic('roof-storm', 'A slate roof under a dark sky', hero=True)}<div class="sun">{pic('roof-clear', 'The same roof in clear weather', hero=True)}</div><div class="rain" aria-hidden="true"></div><div class="cut" aria-hidden="true"></div>
<input type="range" min="0" max="100" value="55" aria-label="Move the storm away">{top(b)}<div class="say w"><h1>{E(T['head'][v % 2])}</h1><p>Roofing in {E(b['town'])}. Slide the storm away, then call about yours.</p><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div></div>
<section id="services"><div class="w"><h2>What we do up there</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section class="dark"><div class="w"><h2>Three steps, no surprises</h2><ol class="steps">{rows(W.STEPS)}</ol></div></section>
<section><div class="w"><h2>Your roofs go here</h2><p style="margin:18px 0 32px;max-width:52ch">Before and after, same spot, same light. Two photos from your phone are enough. The house below is only an example.</p><div class="shots">{flat('tile-edge', 'Example picture: the edge of a tiled roof')}<p class="slot">Your before and after photos</p></div></div></section>
<section id="prices" style="padding-top:0"><div class="w two"><h2>How the price works</h2><div><p style="font-size:clamp(20px,2vw,26px);line-height:1.4">{E(price_text(False))}</p><p class="slot" style="margin-top:28px">Your reviews go here, word for word, with a link to where people wrote them.</p></div></div></section>
<section class="dark" id="questions"><div class="w two"><h2>People ask us</h2><div>{faq(T, b)}</div></div></section>
{end(b, 'Look up. Then call.')}"""
    return css, body, drag_js(".hero", 0, 56)


def end(b, line, cls="end"):
    near = "[[near]]" if TPL else f"<p style=\"max-width:44ch\">We work in {E(b['town'])}" + (f", {E(', '.join(b['towns'][:7]))}" if b["towns"] else "") + " and close by.</p>"
    return f'<section class="{cls}" id="call"><div class="w"><h2>{E(line)}</h2><a class="big" href="tel:+1{b["phone10"]}">{E(b["phone"])}</a><div class="two" style="margin-top:28px">{near}<div>{hours(b)}</div></div></div></section>'


def dial(b, T, v):
    pal = [("#fbf7f3", "#2a1d18", "#c2410c"), ("#f6f6f8", "#1b2233", "#b92333")][v % 2]
    css = fonts(("O", "outfit", "300 800")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:#fff;--nb:#0d1420;--d:'O',sans-serif;--t:'O',sans-serif}}" + BASE + """
.hero{--k:0;color:#fff;background:#0d1420}.hero .in{opacity:var(--k)}.hero .out img{filter:saturate(.55) brightness(.8) hue-rotate(-8deg)}.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#0a0f1aa6 0,#0a0f1a1f 34%,#0a0f1a26 60%,#0a0f1acc 100%)}
.say{position:relative;z-index:3;display:grid;align-content:space-between;padding:96px 0 clamp(26px,4vw,48px)}.say h1{font-weight:600;font-size:clamp(38px,5.4vw,80px);max-width:11ch;letter-spacing:-.02em}
.deg{font-weight:300;font-size:clamp(150px,30vw,430px);line-height:.78;letter-spacing:-.06em;font-variant-numeric:tabular-nums;margin:20px 0 26px -.04em;color:color-mix(in srgb,#9fd0ff calc((1 - var(--k))*100%),#ffc48a)}
.hero input[type=range]{position:relative;opacity:1;pointer-events:auto;width:100%;height:54px;appearance:none;-webkit-appearance:none;background:none;margin:0}.hero input::-webkit-slider-runnable-track{height:8px;border-radius:8px;background:linear-gradient(90deg,#7db8f5,#f7b267 70%,#f25c2a)}.hero input::-moz-range-track{height:8px;border-radius:8px;background:linear-gradient(90deg,#7db8f5,#f7b267 70%,#f25c2a)}
.hero input::-webkit-slider-thumb{-webkit-appearance:none;width:46px;height:46px;margin-top:-19px;border-radius:50%;background:#fff;border:0;box-shadow:0 4px 18px #0008}.hero input::-moz-range-thumb{width:46px;height:46px;border-radius:50%;background:#fff;border:0}
.row{display:grid;gap:18px;margin-top:14px;align-items:center}.call{border-radius:60px}h2{font-weight:500;letter-spacing:-.025em}
.srv{list-style:none;padding:0;margin-top:44px;display:grid;gap:14px}.srv li{background:color-mix(in srgb,var(--hot) 9%,var(--bg));border-radius:26px;padding:30px;display:grid;gap:10px;align-content:start}.srv h3{font-weight:600;font-size:26px}.srv li:first-child{background:var(--hot);color:#fff}
.now{list-style:none;padding:0;display:grid;gap:26px}.now h3{font-size:22px;font-weight:600;margin-bottom:4px}.two{display:grid;gap:36px}.pan{border-radius:32px;overflow:hidden}.pan img{width:100%;aspect-ratio:4/3;object-fit:cover}.slot{border-radius:26px}
.steps{list-style:none;padding:0;display:grid;gap:24px}.steps h3{font-size:28px;font-weight:500}.end{background:#141b2a;color:#fff}.end .slot{border-color:#ffffff55}.big{font-weight:300;letter-spacing:-.05em}
@media(min-width:900px){.row{grid-template-columns:1fr auto auto}.srv{grid-template-columns:repeat(4,1fr)}.srv li{min-height:300px}.two{grid-template-columns:1fr 1fr;gap:72px}.steps{grid-template-columns:repeat(3,1fr);gap:48px}}"""
    body = f"""<div class="hero">{pic('snow-night', 'A street in the snow at night', 'out', True)}{pic('hvac-hearth', 'A warm living room with a fireplace', 'in', True)}{top(b)}
<div class="say w"><h1>{E(T['head'][0])}</h1><div><div class="deg" aria-hidden="true"><span id="n">54</span>&deg;</div><div class="row"><input type="range" min="38" max="72" value="54" aria-label="Turn the heat up"><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div><p class="fine" style="margin-top:12px">{E(T['one'])} in {E(b['town'])}. Slide to warm the house.</p></div></div></div>
<section id="services"><div class="w"><h2>Warm in January, cool in July</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section style="padding-top:0"><div class="w two"><div class="pan">{flat('boiler', 'Example picture: pipes and valves in a boiler room')}</div><div><h2 style="margin-bottom:32px">Before you call, try this</h2><ul class="now">{rows(T['calls'])}</ul></div></div></section>
<section id="prices" style="background:color-mix(in srgb,var(--hot) 7%,var(--bg))"><div class="w"><h2 style="margin-bottom:44px">First the reason, then the price</h2><ol class="steps">{rows(W.STEPS)}</ol><p style="margin-top:40px;max-width:60ch;font-size:20px">{E(price_text(False))}</p></div></section>
<section id="questions"><div class="w two"><div><h2 style="margin-bottom:32px">Good questions</h2>{faq(T, b)}</div><p class="slot">Your reviews go here, word for word, with a link to where people wrote them.</p></div></section>
{end(b, 'Tell us what it is doing.')}"""
    js = ("(function(){var h=document.querySelector('.hero'),r=h.querySelector('input'),n=document.getElementById('n'),go=0;function s(v){n.textContent=Math.round(v);r.value=v;h.style.setProperty('--k',Math.min(1,(v-38)/28).toFixed(3))}"
          "r.addEventListener('input',function(){go=1;s(+r.value)});r.addEventListener('pointerdown',function(){go=1});if(matchMedia('(prefers-reduced-motion:reduce)').matches)return s(68);s(38);var t0;requestAnimationFrame(function f(t){if(go)return;t0=t0||t;var k=Math.min(1,Math.max(0,(t-t0-600)/2600));k=k*k*(3-2*k);s(38+30*k);if(k<1)requestAnimationFrame(f)})})();")
    return css, body, js


def asks(b, T, v):
    pal = [("#ffffff", "#10243f", "#ffcf24", "#10243f", "#e9f0fb"), ("#ffffff", "#14312a", "#ff7a45", "#24100a", "#e8f3ee"), ("#ffffff", "#2b1640", "#4fe0c0", "#0c2a24", "#f1ebf8")][v % 3]
    hero = {"plumbing": "wrench", "hvac": "boiler", "electrical": "old-board", "auto": "shop-door"}.get(b["trade"], "wrench")
    css = fonts(("B", "bricolage-grotesque", "300 800")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:{pal[3]};--soft:{pal[4]};--nb:{pal[1]};--d:'B',sans-serif;--t:'B',sans-serif}}" + BASE + """
.hero{background:var(--ink);color:#fff;grid-template-rows:minmax(190px,1fr) auto}.hero .ph{position:relative;overflow:hidden}.hero .ph::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,color-mix(in srgb,var(--ink) 80%,transparent) 0,transparent 45%)}
.say{padding:26px 20px 28px;display:grid;align-content:center;gap:18px}.say h1{font-weight:800;font-size:clamp(38px,4.8vw,76px);letter-spacing:-.03em;max-width:12ch}
.pick{display:grid;border:0;padding:0;min-width:0}.pick button{all:unset;box-sizing:border-box;cursor:pointer;width:100%;padding:13px 0;min-height:50px;display:flex;align-items:center;border-top:1px solid #ffffff38;font-weight:600;font-size:clamp(18px,1.6vw,23px);line-height:1.2;transition:padding .35s cubic-bezier(.2,.8,.2,1),color .2s}.pick button[aria-pressed=true]{color:var(--hot);padding-left:16px;box-shadow:inset 5px 0 var(--hot)}.pick button:focus-visible{outline:3px solid var(--hot)}
.tell{background:var(--hot);color:var(--on);padding:18px 20px;font-size:18px;font-weight:500;min-height:104px;display:grid;align-content:center}
h2{font-weight:800;letter-spacing:-.03em}.srv{list-style:none;padding:0;margin-top:44px;display:grid;gap:36px}.srv h3{font-size:28px;font-weight:700;margin-bottom:8px}.soft{background:var(--soft)}.two{display:grid;gap:36px}.two>img{width:100%;height:100%;min-height:280px;object-fit:cover}
.steps{list-style:none;padding:0;display:grid}.steps li{padding:22px 0;border-top:2px solid var(--ink)}.steps h3{font-size:30px}.end{background:var(--hot);color:var(--on)}.end .slot{border-color:currentColor}.big{font-weight:800;letter-spacing:-.05em}
@media(min-width:900px){.hero{grid-template:1fr/1.05fr 1fr;height:min(calc(100svh - 34px),1000px)}.hero .ph{order:2}.say{padding:104px 5vw 36px max(20px,calc(50vw - 620px));gap:24px}.srv{grid-template-columns:1fr 1fr;gap:56px 80px}.two{grid-template-columns:1fr 1fr;gap:72px}.top nav{text-shadow:0 1px 8px #0008}}"""
    btn = "".join(f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-t="{E(a)}">{E(q)}</button>' for i, (q, a) in enumerate(T["calls"]))
    alt = {"wrench": "Wrenches on a concrete floor", "boiler": "Pipes and valves", "old-board": "An old electrical panel", "shop-door": "A workshop with the door open"}[hero]
    second = {"plumbing": "bath", "hvac": "hvac-hearth", "electrical": "kitchen", "auto": "bay"}.get(b["trade"], "bath")
    body = f"""<div class="hero"><div class="ph">{pic(hero, alt, '', True)}</div>{top(b)}<div class="say"><h1>{E({'plumbing': T['head'][v % 2], 'hvac': 'What is it doing?', 'electrical': 'What went dark?', 'auto': 'What is the car doing?'}.get(b['trade'], T['head'][0]))}</h1><div class="pick" role="group" aria-label="Tap what fits">{btn}</div><p class="tell" id="tell" aria-live="polite">{E(T['calls'][0][1])}</p><a class="call" href="tel:+1{b['phone10']}" style="background:#fff;color:var(--ink)">Call {E(b['phone'])}</a></div></div>
<section id="services"><div class="w"><h2>{E(T['one'])} work in {E(b['town'])}</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section class="soft"><div class="w two">{flat(second, 'Example picture')}<div><h2 style="margin-bottom:32px">What happens after you call</h2><ol class="steps">{rows(W.STEPS_SHOP if b['trade'] == 'auto' else W.STEPS)}</ol></div></div></section>
<section id="prices"><div class="w two"><div><h2>What it costs</h2><p style="margin-top:22px;font-size:21px;max-width:42ch">{E(price_text(b['trade'] == 'auto'))}</p></div><p class="slot">Your reviews go here, word for word, with a link to where people wrote them.</p></div></section>
<section class="soft" id="questions"><div class="w two"><h2>Asked on the phone every week</h2><div>{faq(T, b)}</div></div></section>
{end(b, T['ask'] + '.')}"""
    js = "(function(){var t=document.getElementById('tell'),b=[].slice.call(document.querySelectorAll('.pick button'));b.forEach(function(x){x.addEventListener('click',function(){b.forEach(function(y){y.setAttribute('aria-pressed',y===x)});t.textContent=x.dataset.t})})})();"
    return css, body, js


def switch(b, T, v):
    pal = [("#0c0d12", "#f4efe6", "#ffb84d", "#1c1204"), ("#0b1110", "#eef4ee", "#c9f27b", "#101a04")][v % 2]
    css = fonts(("U", "unbounded", "300 800"), ("R", "red-hat-display", "400 800")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:{pal[3]};--nb:#000;--d:'U',sans-serif;--t:'R',sans-serif}}@property --r{{syntax:'<percentage>';inherits:true;initial-value:0%}}" + BASE + """
.hero{--r:0%;transition:--r 1.5s cubic-bezier(.3,.1,.2,1)}.hero.on{--r:150%}.hero .off img{filter:brightness(.17) saturate(.4)}.hero .lit{-webkit-mask:radial-gradient(circle at 50% 46%,#000 calc(var(--r) - 30%),#0000 var(--r));mask:radial-gradient(circle at 50% 46%,#000 calc(var(--r) - 30%),#0000 var(--r))}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#000b 0,#0000 28%,#0000 48%,#000d 100%)}.say{position:relative;z-index:3;align-self:end;padding:110px 0 clamp(28px,4vw,52px);display:grid;gap:22px}.say h1{font-weight:600;font-size:clamp(33px,5.6vw,88px);line-height:1.06;max-width:12ch;letter-spacing:-.03em}
.sw{appearance:none;border:1px solid #ffffff66;background:#0008;border-radius:14px;width:76px;height:122px;padding:8px;flex:none}.sw i{display:block;height:50%;border-radius:8px;background:#6a6a70;transform:translateY(100%);transition:transform .22s,background .3s}.on .sw i{transform:none;background:var(--hot)}.ctl{display:flex;gap:18px;align-items:center;flex-wrap:wrap}.ctl span{max-width:18ch;line-height:1.3}
.call{border-radius:12px}h2{font-weight:500;font-size:clamp(28px,3.9vw,56px);line-height:1.12;letter-spacing:-.03em;max-width:18ch}.srv{list-style:none;padding:0;margin-top:48px;display:grid;gap:1px;background:#ffffff2e;border-block:1px solid #ffffff2e}.srv li{background:var(--bg);padding:30px 0}.srv h3{font-weight:500;font-size:21px;margin-bottom:10px;color:var(--hot);line-height:1.25}
.two{display:grid;gap:36px}.two>img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:14px}.steps{list-style:none;padding:0;display:grid;gap:26px;margin-top:32px}.steps h3{font-weight:500;font-size:20px;margin-bottom:6px}.slot{border-radius:14px}.end{background:var(--hot);color:var(--on)}.end .slot{border-color:currentColor}.big{font-weight:500;font-size:clamp(30px,7.4vw,108px);letter-spacing:-.06em}
@media(min-width:900px){.say{grid-template-columns:1fr auto;align-items:end}.srv{grid-template-columns:1fr 1fr}.srv li{padding:38px 40px 38px 0}.srv li:nth-child(even){padding-left:40px}.two{grid-template-columns:1fr 1fr;gap:80px;align-items:start}}"""
    body = f"""<div class="hero on" id="h">{pic('house-night', 'A house at night with the lights off', 'off', True)}{pic('house-night', 'The same house with every light on', 'lit', True)}{top(b)}
<div class="say w"><div><h1>{E(T['head'][0])}</h1><p style="margin-top:14px">Electrical work in {E(b['town'])}.</p></div><div class="ctl"><button class="sw" type="button" aria-pressed="true" aria-label="Light switch"><i></i></button><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div></div></div>
<section id="services"><div class="w"><h2>From one dead outlet to the whole house</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section style="padding-top:0"><div class="w two">{flat('old-board', 'Example picture: an old electrical panel')}<div><h2>If your panel looks like this, call</h2><p style="margin:18px 0 0;max-width:46ch">An old picture from an old building. Yours is probably better. If you are not sure, take a photo with the door closed and tell us what you see.</p><ol class="steps">{rows(W.STEPS)}</ol></div></div></section>
<section id="prices" style="background:#ffffff0d"><div class="w two"><h2>The price before the work</h2><div><p style="font-size:20px;max-width:48ch">{E(price_text(False))}</p><p class="slot" style="margin-top:28px">Your reviews go here, word for word, with a link to where people wrote them.</p></div></div></section>
<section id="questions"><div class="w two"><h2>Before you touch anything</h2><div>{faq({**T, 'faq': [(q + '?', a) if False else (q, a) for q, a in T['calls'][:3]] + T['faq']}, b)}</div></div></section>
{end(b, 'Something not working?')}"""
    js = "(function(){var h=document.getElementById('h'),s=h.querySelector('.sw'),go=0;function set(o){h.classList.toggle('on',o);s.setAttribute('aria-pressed',o)}s.addEventListener('click',function(){go=1;set(!h.classList.contains('on'))});if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;h.style.transition='none';set(false);void h.offsetWidth;h.style.transition='';setTimeout(function(){if(!go)set(true)},1100)})();"
    return css, body, js


def pencil(b, T, v):
    pal = [("#fbfbfa", "#1f2326", "#b5532a"), ("#fafbfb", "#1c2a33", "#1f6f5c"), ("#fcfbfa", "#2a2230", "#a8324a")][v % 3]
    room = ("kitchen", "wood-kitchen")[(v // 3) % 2]
    css = fonts(("R", "red-hat-display", "300 900")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:#fff;--nb:{pal[1]};--d:'R',sans-serif;--t:'R',sans-serif}}" + BASE + """
.hero{--x:50%;touch-action:pan-y;cursor:ew-resize;grid-template-rows:auto auto 1fr;background:var(--bg)}.top{position:relative;order:-2}.say{padding:10px 0 26px;order:-1;z-index:3;display:grid;gap:18px}.say h1{font-weight:300;font-size:clamp(38px,6.2vw,100px);letter-spacing:-.045em;line-height:1;max-width:15ch}
.room{position:relative;overflow:hidden;min-height:46svh}.room picture:first-child img{filter:sepia(.25)}.done{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--x)) 0 0)}.edge{position:absolute;inset:0 auto 0 var(--x);width:2px;background:var(--hot)}.edge::after{content:"";position:absolute;top:50%;left:-27px;width:56px;height:56px;border-radius:50%;background:var(--hot) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 6l-6 6 6 6M15 6l6 6-6 6'/%3E%3C/svg%3E") center/28px no-repeat;margin-top:-28px}
h2{font-weight:300;letter-spacing:-.04em;font-size:clamp(36px,5.4vw,80px)}.srv{list-style:none;padding:0;margin-top:52px;display:grid;gap:40px}.srv li{border-left:1px solid var(--ink);padding-left:22px}.srv h3{font-weight:500;font-size:24px;margin-bottom:8px}
.ba{display:grid;gap:14px}.ba figure img{width:100%;aspect-ratio:3/2;object-fit:cover}.ba figcaption{padding-top:10px}.two{display:grid;gap:36px}.steps{list-style:none;padding:0;display:grid;gap:30px}.steps h3{font-weight:500;font-size:24px;margin-bottom:4px}.end{background:var(--ink);color:var(--bg)}.end .slot{border-color:#ffffff55}.big{font-weight:300;letter-spacing:-.06em}
@media(min-width:900px){.hero{height:min(calc(100svh - 34px),1100px)}.say{grid-template-columns:1fr auto;align-items:end;padding:0 0 30px}.srv{grid-template-columns:repeat(4,1fr);gap:28px}.srv li{min-height:190px}.ba{grid-template-columns:5fr 7fr;align-items:end}.two{grid-template-columns:5fr 7fr;gap:72px}}"""
    body = f"""<div class="hero">{top(b)}<div class="say w"><h1>{E(T['head'][v % 2])}</h1><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div><div class="room">{pic(room + '-line', 'A pencil drawing of a kitchen', '', True)}<div class="done">{pic(room, 'The finished kitchen', '', True)}</div><div class="edge" aria-hidden="true"></div><input type="range" min="0" max="100" value="60" aria-label="Pull the drawing away"></div></div>
<section id="services"><div class="w"><h2>{'Rooms we work on' if b['trade'] == 'remodel' else 'What we do'} in and around {E(b['town'])}</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section style="padding-top:0"><div class="w"><h2 style="margin-bottom:36px">Bare walls are a good start</h2><div class="ba"><figure>{flat('shell', 'Example picture: a room with bare block walls')}<figcaption>Before. An example, not our job.</figcaption></figure><figure>{flat('loft-window', 'Example picture: a finished room with a window seat')}<figcaption>After. Another example, until your own photos stand here.</figcaption></figure></div></div></section>
<section id="prices" style="background:color-mix(in srgb,var(--hot) 9%,var(--bg))"><div class="w two"><h2>How a job starts</h2><div><ol class="steps">{rows(W.STEPS)}</ol><p style="margin-top:32px;font-size:20px">{E(price_text(False))}</p></div></div></section>
<section id="questions"><div class="w two"><h2>Before the dust</h2><div>{faq(T, b)}<p class="slot" style="margin-top:36px">Your reviews go here, word for word, with a link to where people wrote them.</p></div></div></section>
{end(b, T['ask'] + '.')}"""
    return css, body, drag_js(".room", 4, 58)


def seasons(b, T, v):
    pal = [("#f4f8ef", "#17301c", "#c43d17"), ("#f6f7ee", "#23331a", "#b92a4b")][v % 2]
    S = [("Spring", "garden-wall", "Beds cleaned, edges cut, first mow."), ("Summer", "lawn-beds", "Mowed high, watered early, weeds out."), ("Fall", "maple", "Leaves up, new seed down, shrubs in."), ("Winter", "trees", "Branches cut, next year drawn.")]
    css = fonts(("G", "gabarito", "400 900"), ("F", "figtree", "300 900")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:#fff;--nb:{pal[1]};--d:'G',sans-serif;--t:'F',sans-serif}}" + BASE + """
.hero{color:#fff;background:#24412a}.hero picture{opacity:0;transition:opacity .9s}.hero picture.on{opacity:1}.hero picture img{transform:scale(1.07);transition:transform 6s cubic-bezier(.2,.6,.2,1)}.hero picture.on img{transform:none}.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#0b1d10b0 0,#0b1d1026 32%,#0b1d1040 50%,#0b1d10e0 100%)}
.say{position:relative;z-index:3;align-self:end;padding:110px 0 24px}.say h1{font-weight:800;font-size:clamp(46px,8vw,132px);line-height:.94;letter-spacing:-.03em;max-width:10ch}.say p{font-size:clamp(18px,1.6vw,22px);margin:16px 0 18px;min-height:1.6em}
.tabs{display:grid;grid-template-columns:repeat(4,1fr);margin-top:22px;border-top:1px solid #ffffff55}.tabs button{all:unset;box-sizing:border-box;cursor:pointer;min-height:60px;padding:14px 0;font:700 clamp(17px,2.4vw,34px)/1 var(--d);opacity:.85;border-top:5px solid #0000}.tabs button[aria-pressed=true]{opacity:1;border-color:var(--hot)}.tabs button:focus-visible{outline:3px solid #fff}
.call{border-radius:16px}h2{font-weight:800;letter-spacing:-.03em}.srv{list-style:none;padding:0;display:grid;gap:26px;margin-top:8px}.srv h3{font-weight:700;font-size:28px;margin-bottom:4px}.two{display:grid;gap:40px}.two>img{width:100%;height:100%;object-fit:cover;border-radius:26px;min-height:300px}.green{background:var(--ink);color:var(--bg)}.green .slot,.green details{border-color:#ffffff50}.steps{list-style:none;padding:0;display:grid;gap:26px;margin-top:40px}.steps h3{font-size:30px;font-weight:700}.slot{border-radius:26px}.end{background:var(--hot);color:#fff;--ink:#fff}.big{font-weight:800;letter-spacing:-.04em}
.talk{margin-top:44px}.tint{background:color-mix(in srgb,var(--ink) 7%,var(--bg))}
@media(min-width:900px){.talk{grid-template-columns:1fr 1fr;gap:40px 80px}.two{grid-template-columns:1fr 1fr;gap:80px}.steps{grid-template-columns:repeat(3,1fr)}}"""
    pics = "".join(pic(p, f"A yard in {n.lower()}", "on" if i == 1 else "", i == 1) for i, (n, p, _) in enumerate(S))
    tabs = "".join(f'<button type="button" aria-pressed="{"true" if i == 1 else "false"}" data-t="{E(t)}">{n}</button>' for i, (n, _, t) in enumerate(S))
    body = f"""<div class="hero">{pics}{top(b)}<div class="say w"><h1>{E(T['head'][v % 2])}</h1><p id="s" aria-live="polite">{E(S[1][2])}</p><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a><div class="tabs" role="group" aria-label="Pick a season">{tabs}</div></div></div>
<section id="services"><div class="w two"><div><h2 style="margin-bottom:36px">Yards in {E(b['town'])}, all year</h2><ul class="srv">{rows(T['services'])}</ul></div>{flat('garden-house', 'Example picture: a brick house with green beds and a bench')}</div></section>
<section class="green"><div class="w"><h2>It starts with a walk around the yard</h2><ol class="steps">{rows(W.STEPS)}</ol></div></section>
<section><div class="w"><h2>What are you looking at?</h2><ul class="srv talk">{rows(T['calls'])}</ul></div></section>
<section id="prices" class="tint"><div class="w two"><div><h2>One visit or every week</h2><p style="margin-top:20px;font-size:20px;max-width:46ch">{E(price_text(False))} Regular care has one price per visit.</p></div><p class="slot">Your own yards go here: before, after, same spot. And your reviews, word for word.</p></div></section>
<section class="green" id="questions"><div class="w two"><h2>Over the fence</h2><div>{faq(T, b)}</div></div></section>
{end(b, 'What do you want to see out there?')}"""
    js = "(function(){var p=document.querySelectorAll('.hero picture'),b=[].slice.call(document.querySelectorAll('.tabs button')),s=document.getElementById('s');p.forEach(function(x){x.querySelector('img').loading='eager'});b.forEach(function(x,i){x.addEventListener('click',function(){b.forEach(function(y,j){y.setAttribute('aria-pressed',i===j);p[j].classList.toggle('on',i===j)});s.textContent=x.dataset.t})})})();"
    return css, body, js


def poster(b, T, v):
    pal = [("#f2f1ee", "#141414", "#e3221b"), ("#eef0f2", "#0f1a2b", "#0b4fe0"), ("#f3f2ea", "#16180f", "#ff7a1f")][v % 3]
    img = T["photos"][0] if b["trade"] != "remodel" else "wood-kitchen"
    css = fonts(("A", "anton", "400"), ("V", "archivo", "400 900")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:{'#fff' if v % 3 < 2 else '#1a0b02'};--nb:{pal[1]};--d:'A',sans-serif;--t:'V',sans-serif}}" + BASE + f"""
.hero h1{{font-size:{fit(b['name'], 44, 330, 176)}}}@media(min-width:900px){{.hero h1{{font-size:{fit(b['name'], 80, 330, 118)}}}}}""" + """
.hero{background:var(--hot);grid-template-rows:1fr auto;color:var(--on)}.hero .ph{position:absolute;inset:0 0 34% 0;overflow:hidden}.hero .ph img{filter:grayscale(1) contrast(1.15)}.hero .ph::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#000a 0,#0000 40%),var(--hot);mix-blend-mode:multiply;opacity:.9}.top{color:#fff}.top b{font:700 17px/1.2 var(--t)}
.say{position:relative;z-index:3;grid-row:2;padding:0 0 clamp(22px,3vw,40px);width:min(1500px,100% - 32px)}.hero h1{line-height:.9;text-transform:uppercase;font-weight:400;margin-left:-.02em;text-wrap:balance;overflow-wrap:break-word}.row{display:grid;gap:16px;margin-top:22px;align-items:center}.row p{font-weight:600;font-size:clamp(18px,1.9vw,26px);line-height:1.25;max-width:26ch}.hero .call{background:#fff;color:#111;min-height:62px;font-size:19px}
h2{font-weight:400;text-transform:uppercase;font-size:clamp(46px,8vw,120px);line-height:.94;max-width:13ch}.srv{list-style:none;padding:0;margin-top:44px}.srv li{border-top:6px solid var(--ink);padding:18px 0 34px;display:grid;gap:8px}.srv h3{font-weight:400;text-transform:uppercase;font-size:clamp(32px,4.4vw,66px)}.srv p{font-size:19px;max-width:40ch}
.ink{background:var(--ink);color:var(--bg)}.ink .slot,.ink details{border-color:#ffffff50}.calls{list-style:none;padding:0;margin-top:44px;display:grid;gap:30px}.calls h3{font:700 23px/1.2 var(--t);margin-bottom:6px}.two{display:grid;gap:36px}.wide img{width:100%;height:clamp(300px,56vw,760px);object-fit:cover}.steps{list-style:none;padding:0;display:grid;gap:24px}.steps h3{font-weight:400;text-transform:uppercase;font-size:38px}.end{background:var(--hot);color:var(--on)}.end .slot{border-color:currentColor}.big{font-weight:400;font-size:clamp(46px,11.5vw,190px)}
@media(min-width:900px){.row{grid-template-columns:1fr auto}.srv li{grid-template-columns:1fr 1fr;align-items:baseline}.calls{grid-template-columns:1fr 1fr;gap:44px 72px}.two{grid-template-columns:1fr 1fr;gap:72px}.hero .ph{inset:0 0 26% 0}}"""
    wide = T["photos"][1]
    body = f"""<div class="hero"><div class="ph">{pic(img, 'Example picture', '', True)}</div><header class="top"><b>{E(T['one'])}, {E(b['town'])}</b><nav aria-label="Page"><a href="#services">Work</a><a href="#prices">Prices</a><a href="#questions">Questions</a><a href="#call">Call</a></nav></header>
<div class="say w"><h1>{E(b['name'])}</h1><div class="row"><p>{E(T['head'][v % 2])}</p><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div></div></div>
<section id="services"><div class="w"><h2>What we work on</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section class="ink"><div class="w"><h2>Sounds like yours?</h2><ul class="calls">{rows(T['calls'])}</ul></div></section>
<div class="wide">{flat(wide, 'Example picture. A photo of your own work goes here')}</div>
<section id="prices"><div class="w two"><h2>Price first. Work second.</h2><div><ol class="steps">{rows(W.STEPS_SHOP if b['trade'] == 'auto' else W.STEPS)}</ol><p style="margin-top:28px;font-size:19px">{E(price_text(b['trade'] == 'auto'))}</p></div></div></section>
<section class="ink" id="questions"><div class="w two"><h2>Straight answers</h2><div>{faq(T, b)}<p class="slot" style="margin-top:32px">Your reviews go here, word for word, with a link to where people wrote them.</p></div></div></section>
{end(b, 'Pick up the phone.')}"""
    js = "(function(){var i=document.querySelector('.hero .ph img');if(!i||matchMedia('(prefers-reduced-motion:reduce)').matches)return;var q=0;addEventListener('scroll',function(){if(q)return;q=1;requestAnimationFrame(function(){q=0;var y=Math.min(scrollY,innerHeight);i.style.transform='translateY('+(y*.18)+'px) scale('+(1+y/innerHeight*.12)+')'})},{passive:true})})();"
    return css, body, js


def swatch(b, T, v):
    C = [("Pine", "#2f5b49", "#fff"), ("Brick", "#a8462f", "#fff"), ("Sky", "#6f9fc4", "#0c1c28"), ("Butter", "#e6c25a", "#251c04"), ("Plum", "#6a3a5c", "#fff")]
    css = fonts(("G", "bagel-fat-one", "400"), ("K", "rubik", "300 900")) + ":root{--bg:#fff;--ink:#1e1b1a;--hot:var(--c,#2f5b49);--on:var(--o,#fff);--nb:#1e1b1a;--d:'G',sans-serif;--t:'K',sans-serif}" + BASE + """
.hero{grid-template-rows:minmax(0,1fr) auto;background:var(--hot);color:var(--on);transition:background .6s}.top{color:#fff}.wall{position:relative;overflow:hidden;min-height:46svh}.wall::before{content:"";position:absolute;z-index:2;inset:0;background:var(--hot);mix-blend-mode:color;transition:background .6s}.wall::after{content:"";position:absolute;z-index:3;inset:0;background:linear-gradient(180deg,#000a,#0000 34%)}.wall img{filter:brightness(1.35) contrast(.95)}
.say{padding:24px 0 30px}.say h1{font-weight:400;font-size:clamp(44px,8.4vw,136px);line-height:.95;max-width:11ch}.chips{display:flex;gap:10px;margin:20px 0 22px;flex-wrap:wrap}.chips button{appearance:none;border:3px solid #fff;border-radius:50%;width:54px;height:54px;padding:0;box-shadow:0 0 0 1px #0003}.chips button[aria-pressed=true]{box-shadow:0 0 0 4px var(--on)}
section,.end{transition:background .6s,color .6s}.call{border-radius:60px}.hero .call{background:#fff;color:#1e1b1a}h2{font-weight:400;font-size:clamp(38px,6vw,88px)}.srv{list-style:none;padding:0;display:grid;gap:18px;margin-top:40px}.srv li{border-radius:30px;padding:28px;background:color-mix(in srgb,var(--hot) 14%,#fff)}.srv h3{font-weight:400;font-size:30px;margin-bottom:8px}.two{display:grid;gap:36px}.two>img{border-radius:30px;width:100%;height:100%;object-fit:cover;min-height:280px}.steps{list-style:none;padding:0;display:grid;gap:24px}.steps h3{font-weight:400;font-size:32px}.slot{border-radius:30px}.end{background:var(--hot);color:var(--on)}.end .slot{border-color:currentColor}.big{font-weight:400}.bar .call{background:var(--hot)}
.say2{list-style:none;padding:0;margin-top:40px;display:grid;gap:26px}.say2 h3{font-weight:400;font-size:28px;margin-bottom:6px}
@media(min-width:900px){.say2{grid-template-columns:1fr 1fr;gap:36px 72px}.srv{grid-template-columns:1fr 1fr}.srv li:nth-child(2),.srv li:nth-child(4){transform:translateY(34px)}.two{grid-template-columns:1fr 1fr;gap:72px}.hero .low{display:grid;grid-template-columns:1fr auto;align-items:end;gap:40px}}"""
    chips = "".join(f'<button type="button" aria-label="{n}" aria-pressed="{"true" if i == 0 else "false"}" data-c="{c}" data-o="{o}" style="background:{c}"></button>' for i, (n, c, o) in enumerate(C))
    body = f"""<div class="hero"><div class="wall">{pic('green-wall', 'A room with a painted wall, a desk and a window', '', True)}</div>{top(b)}<div class="say w low"><h1>{E(T['head'][0])}</h1><div><div class="chips" role="group" aria-label="Pick a wall color">{chips}</div><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div></div></div>
<section id="services"><div class="w"><h2>Painting in {E(b['town'])}</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section><div class="w two">{flat('sun-room', 'Example picture: a bright empty room, ready for paint')}<div><h2 style="margin-bottom:32px">Clean start, clean finish</h2><ol class="steps">{rows(W.STEPS)}</ol></div></div></section>
<section style="padding-top:0"><div class="w"><h2>What people ask for</h2><ul class="say2">{rows(T['calls'])}</ul></div></section>
<section id="prices" style="background:color-mix(in srgb,var(--hot) 14%,#fff)"><div class="w two"><div><h2>What it costs</h2><p style="margin-top:20px;font-size:20px;max-width:44ch">{E(price_text(False))}</p></div><p class="slot">Your own rooms go here: before, after, same corner. And your reviews, word for word.</p></div></section>
<section id="questions"><div class="w two"><h2>Before the first coat</h2><div>{faq(T, b)}</div></div></section>
{end(b, 'Which room first?')}"""
    js = "(function(){var r=document.documentElement,b=[].slice.call(document.querySelectorAll('.chips button'));b.forEach(function(x){x.addEventListener('click',function(){b.forEach(function(y){y.setAttribute('aria-pressed',x===y)});r.style.setProperty('--c',x.dataset.c);r.style.setProperty('--o',x.dataset.o)})})})();"
    return css, body, js


MAKE = {"storm": storm, "dial": dial, "asks": asks, "switch": switch, "pencil": pencil, "seasons": seasons, "poster": poster, "swatch": swatch}


def page(b: dict, look: str) -> str:
    T = W.TRADES[b["trade"]]
    low = b["name"].lower()
    if b["trade"] == "hvac" and "plumb" in low:                                   # "Plumbing & Heating": both halves of the name
        T = {**T, "one": "Plumbing and heating", "services": T["services"][:2] + W.TRADES["plumbing"]["services"][:2]}
    css, body, js = MAKE[look](b, T, int(b.get("seed") or 0))
    pre = "".join(f'<link rel="preload" as="font" type="font/woff2" href="../kit/fonts/{f}.woff2" crossorigin>' for f in re.findall(r"kit/fonts/([\w-]+)\.woff2", css))
    where = b["town"] + (", " + b["state"] if b.get("state") else "")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow,noarchive"><meta name="referrer" content="no-referrer"><meta name="generator" content="agency-nightly {look}">
<title>{E(b['name'])}, {E(T['one'].lower())} in {E(where)}</title><meta name="description" content="Draft website for {E(b['name'])}, {E(T['one'].lower())} in {E(where)}."><link rel="icon" href="data:,">
{pre}<style>{css}</style></head><body data-look="{look}">
<p class="note">Draft made for {E(b['name'])}, not their official site. Services, towns and pictures are a starting point.</p>
<main>{body}</main><div class="bar"><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div>
<script>{js}</script></body></html>
"""
