"""Eight looks for the nightly draft websites. Each has ONE idea only its trade could have, its own type, colours, layout and motion:

  storm    roofer       drag the storm off the roof (two renders of the same roof)
  dial     heating      turn the heat up: the snowy street becomes a warm room
  asks     plumber      tap what is wrong, get what to do right now
  switch   electrician  one light switch, the whole house comes on
  pencil   remodeler    pull the pencil drawing away, the finished room is under it
  seasons  landscaper   four seasons, one yard
  poster   auto shop    the name as big as the garage door
  swatch   painter      tap a colour, the wall changes
  arch     dentist      a mouth of teeth is a two-minute brushing clock
  comb     salon/barber hair hangs down the screen: comb it, colour it (salon) or cut it (barber)
  table    restaurant   say how many and when: the room goes from noon to night, and the call button carries the sentence

page(biz, look) -> one HTML file: inline CSS + JS, pictures and fonts from ../kit/ only, works without JS, with reduced motion and with
a keyboard. biz: name, trade (words.TRADES key), town, state, phone10, phone, week (hours or None), towns (nearby), seed.
"""
from __future__ import annotations

import html
import re

from agency.nightly import words as W

LOOKS = ("storm", "dial", "asks", "switch", "pencil", "seasons", "poster", "swatch", "arch", "comb", "table")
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
    if T.get("visit"):
        q = T["faq"] + [("Where are you?", f"In {b['town']}. The exact address goes here, with a link that opens the map."), ("What does it cost to ask?", "A phone call costs nothing.")]
        return "".join(f"<details{' open' if i == 0 else ''}><summary>{E(a)}</summary><p>{E(z)}</p></details>" for i, (a, z) in enumerate(q))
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
    near = "[[near]]" if TPL else f"<p style=\"max-width:44ch\">You find us in {E(b['town'])}. The address and the parking go here.</p>" if W.TRADES[b["trade"]].get("visit") else f"<p style=\"max-width:44ch\">We work in {E(b['town'])}" + (f", {E(', '.join(b['towns'][:7]))}" if b["towns"] else "") + " and close by.</p>"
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


def arch(b, T, v):
    from math import atan2, cos, degrees, pi, sin
    pal = [("#fff6f2", "#3a0f23", "#ff8d80", "#ffb3a7"), ("#f3fbf9", "#0d3036", "#59cdb9", "#8fe0d1"), ("#f6f6ff", "#1c1f4d", "#8fa4ff", "#b6c4ff")][v % 3]
    css = fonts(("F", "familjen-grotesk", "400 700")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[1]};--on:#fff;--gum:{pal[2]};--soft:{pal[3]};--nb:{pal[1]};--d:'F',sans-serif;--t:'F',sans-serif}}" + BASE + """
.hero{background:var(--gum);grid-template-rows:auto 1fr}.top{position:relative}.say{display:grid;gap:18px;align-content:start;padding:6px 0 26px}.say h1{font-weight:700;font-size:clamp(42px,6.4vw,104px);letter-spacing:-.045em;line-height:.94;max-width:9ch}
.mouth{position:relative;width:min(100%,56svh,700px);margin-inline:auto;aspect-ratio:1/1}.mouth svg{display:block;width:100%;height:100%;overflow:visible}.mouth rect{fill:#e9d9a4;transition:fill .5s,transform .5s cubic-bezier(.2,1.6,.4,1);transform-box:fill-box;transform-origin:center}.mouth rect.on{fill:#fff;transform:scale(1.09)}
.mid{position:absolute;inset:27% 24%;display:grid;place-content:center;justify-items:center;gap:8px;text-align:center;color:#fff}.clock{font-weight:700;font-size:clamp(60px,10svh,116px);line-height:.9;letter-spacing:-.04em;font-variant-numeric:tabular-nums}.mid button{appearance:none;border:0;border-radius:60px;background:#fff;color:var(--ink);font-weight:700;min-height:50px;padding:0 26px}.where{font-weight:500;font-size:17px;line-height:1.25;min-height:2.5em;max-width:12ch;display:grid;align-content:center;text-wrap:balance}
.call{border-radius:60px}h2{font-weight:700;letter-spacing:-.04em;line-height:.98;font-size:clamp(36px,5.4vw,76px)}.srv{list-style:none;padding:0;margin-top:44px;display:grid}.srv li{padding:24px 0;border-top:2px solid var(--ink);display:grid;gap:6px}.srv h3{font-size:clamp(26px,2.6vw,38px);letter-spacing:-.03em}.srv p{font-size:19px;max-width:46ch}
.gum{background:var(--soft)}.two{display:grid;gap:36px}.now{list-style:none;padding:0;display:grid;gap:12px;margin-top:40px}.now li{background:#fff;border-radius:12px 12px 44px 44px;padding:28px 28px 34px}.now h3{font-size:24px;letter-spacing:-.02em;margin-bottom:8px}
.steps{list-style:none;padding:0;display:grid;gap:26px}.steps h3{font-size:32px;letter-spacing:-.03em}.slot{border-radius:16px}.end{background:var(--ink);color:#fff}.end .slot{border-color:#ffffff66}.big{letter-spacing:-.05em}
@media(min-width:900px){.top{position:absolute}.hero{grid-template-rows:1fr;height:min(calc(100svh - 34px),1000px)}.say{grid-template-columns:1fr 1fr;align-items:center;align-content:center;padding:84px 0 24px;gap:40px}.mouth{width:min(100%,82svh)}.tx{display:grid;gap:30px;justify-items:start}.srv li{grid-template-columns:1fr 1fr;align-items:baseline}.two{grid-template-columns:1fr 1fr;gap:72px}.now{grid-template-columns:1fr 1fr;gap:18px}}
@media(max-width:899.98px){.say{align-content:space-evenly}.say h1{max-width:12ch}.tx p{display:none}}"""
    # the mouth: 28 teeth on two arches, big ones at the back
    size = [44, 38, 40, 42, 44, 52, 50]                                             # from the middle to the back
    teeth = []
    for low in (0, 1):
        half, a = [], .5 * size[0]
        for i, w in enumerate(size):
            half.append(a)
            a += (w + (size[i + 1] if i < 6 else 0)) / 2 + 7
        for side in (-1, 1):
            for i, w in enumerate(size):
                t = side * half[i] / (a + 6) * (pi / 2 * .93)                       # 0 = middle of the row, +-90 degrees = the corner of the mouth
                x, y = 300 + 238 * sin(t), 300 - 252 * cos(t)
                r = degrees(atan2(238 * sin(t) * 1.0, 252 * cos(t)))
                h = (76, 70, 74, 66, 62, 60, 56)[i]
                if low:
                    y, r = 600 - y, 180 - r
                teeth.append((low, side, i, f'<g transform="rotate({r:.1f} {x:.1f} {y:.1f})"><rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w}" height="{h}" rx="15"/></g>'))
    order = sorted(teeth, key=lambda q: (q[0], (q[1] * (q[2] + .5)) * (1 if not q[0] else -1)))     # upper left to upper right, lower right to lower left: once around
    svg = '<svg viewBox="0 0 600 600" aria-hidden="true"><ellipse cx="300" cy="300" rx="288" ry="298" fill="var(--soft)"/><ellipse cx="300" cy="300" rx="226" ry="240" fill="var(--ink)"/>' + "".join(q[3] for q in order) + "</svg>"
    body = f"""<div class="hero">{top(b)}<div class="say w"><div class="tx"><h1>{E(T['head'][v % 2])}</h1><p style="font-size:20px;max-width:34ch">Press start and brush until every tooth is white. Everything after that is our job.</p><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div>
<div class="mouth">{svg}<div class="mid"><span class="clock" id="cl" role="timer">2:00</span><span class="where" id="wh" aria-live="polite">Outside, inside, on top</span><button type="button" id="go">Start</button></div></div></div></div>
<section id="services"><div class="w"><h2>And the part you cannot do at home</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section class="gum"><div class="w"><h2>What people call about</h2><ul class="now">{rows(T['calls'])}</ul></div></section>
<section><div class="w two"><h2>Your first visit</h2><ol class="steps">{rows(T['steps'])}</ol></div></section>
<section id="prices" style="padding-top:0"><div class="w two"><div><h2>The price comes first</h2><p style="margin-top:22px;font-size:21px;max-width:42ch">{E(T['price'])}</p></div><p class="slot">Your reviews go here, word for word, with a link to where people wrote them.</p></div></section>
<section class="gum" id="questions"><div class="w two"><h2>Before you come</h2><div>{faq(T, b)}</div></div></section>
{end(b, T['ask'] + '.')}"""
    js = ("(function(){var r=[].slice.call(document.querySelectorAll('.mouth rect')),c=document.getElementById('cl'),w=document.getElementById('wh'),g=document.getElementById('go'),n=r.length,on=0,t0=0,last='',W=['Top left','Top right','Bottom right','Bottom left'];"
          "function lit(k){r.forEach(function(x,i){x.classList.toggle('on',i<k)})}function say(s){if(s!==last){last=s;w.textContent=s}}function show(s){c.textContent=Math.floor(s/60)+':'+('0'+s%60).slice(-2)}"
          "function tick(){if(!on)return;var s=(Date.now()-t0)/1000;if(s>=120){on=0;lit(n);show(0);say('Done. Same again tonight.');g.textContent='Again';return}show(Math.ceil(120-s));lit(Math.floor(s/120*n)+1);say(W[Math.floor(s/30)]);setTimeout(tick,200)}"
          "g.addEventListener('click',function(){demo=0;if(on){on=0;g.textContent='Start';lit(0);show(120);say('Outside, inside, on top');return}on=1;t0=Date.now();g.textContent='Stop';tick()});"
          "var demo=1;if(matchMedia('(prefers-reduced-motion:reduce)').matches){lit(n);return}var i=0;setTimeout(function f(){if(!demo)return;lit(++i);if(i<n)setTimeout(f,70)},700)})();")
    return css, body, js


def comb(b, T, v):
    cut = T["mode"] == "length"
    pal = [("#f7efe9", "#2a1712", "#8c2f1b"), ("#eef0ea", "#1c231b", "#3d5a2c"), ("#f5edf1", "#2b1220", "#8a1f56")][v % 3] if not cut else [("#e9e4da", "#191512", "#a3341c"), ("#e3e7e6", "#101d22", "#0f5e74"), ("#ece7dc", "#17190f", "#4d5f14")][v % 3]
    css = fonts(("K", "krona-one", "400"), ("F", "figtree", "300 900")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:#fff;--nb:{pal[1]};--d:'K',sans-serif;--t:'F',sans-serif}}" + BASE + """
.hero{grid-template-rows:minmax(0,1fr) auto;touch-action:pan-y}.hero canvas{position:absolute;inset:0;width:100%;height:100%;z-index:1}.hero::before{content:"";position:absolute;inset:0 0 44%;background:repeating-linear-gradient(90deg,#5a3626 0 3px,#6f4531 3px 5px,#4a2a1d 5px 8px)}.hero.ok::before{display:none}
.top{z-index:4;color:#fff;background:linear-gradient(180deg,#000b,#0000);padding-bottom:44px}.top b{font-size:clamp(18px,1.7vw,24px);line-height:1.2}.say{position:relative;z-index:3;grid-row:2;padding:0 0 26px;display:grid;gap:18px;pointer-events:none}.say>*,.say a,.say button{pointer-events:auto}.say h1{font-weight:400;font-size:clamp(33px,5.2vw,84px);letter-spacing:-.045em;line-height:1.02;max-width:13ch}
.chips{display:flex;gap:10px;flex-wrap:wrap}.chips button{appearance:none;border:0;border-radius:50%;width:52px;height:52px;padding:0;box-shadow:inset 0 0 0 2px #fff,0 0 0 1px #0003}.chips button[aria-pressed=true]{box-shadow:inset 0 0 0 3px #fff,0 0 0 4px var(--ink)}.chips.w3 button{width:auto;height:52px;border-radius:60px;padding:0 22px;font-weight:700;background:transparent;box-shadow:inset 0 0 0 2px var(--ink)}.chips.w3 button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.call{border-radius:60px}h2{font-weight:400;letter-spacing:-.045em;font-size:clamp(29px,4vw,58px);line-height:1.08;max-width:18ch}.srv{list-style:none;padding:0;margin-top:44px;display:grid;gap:40px}.srv li{padding-left:22px;border-left:6px solid var(--hot)}.srv h3{font-weight:400;font-size:clamp(21px,1.9vw,27px);letter-spacing:-.03em;margin-bottom:10px}.srv p{font-size:19px;max-width:40ch}
.ink{background:var(--ink);color:var(--bg)}.two{display:grid;gap:36px}.two>img{width:100%;height:100%;min-height:300px;max-height:640px;object-fit:cover}.two>div:only-child{grid-column:1/-1}.now{list-style:none;padding:0;display:grid;gap:30px;margin-top:40px}.now h3{font:700 23px/1.25 var(--t);margin-bottom:6px}.steps{list-style:none;padding:0;display:grid;gap:26px;margin-top:34px}.steps h3{font-weight:400;font-size:23px;letter-spacing:-.03em;margin-bottom:4px}
.end{background:var(--hot);color:#fff}.end .slot{border-color:currentColor}.big{font-weight:400;letter-spacing:-.06em;font-size:clamp(29px,7.4vw,108px)}
@media(min-width:900px){.hero{height:min(calc(100svh - 34px),1000px)}.low{grid-template-columns:1fr auto;align-items:end;gap:40px;padding-bottom:36px}.act{display:flex;gap:24px;align-items:center}.srv,.now{grid-template-columns:1fr 1fr;gap:44px 72px}.two{grid-template-columns:1fr 1fr;gap:72px;align-items:center}.two>div:only-child .steps{grid-template-columns:repeat(3,1fr);gap:48px}}"""
    C = [("Dark brown", 18, 34, 17), ("Copper", 16, 66, 38), ("Honey", 36, 54, 56), ("Silver", 210, 6, 70), ("Cherry", 344, 62, 30)]
    if cut:
        opts = '<div class="chips w3" role="group" aria-label="How short">' + "".join(f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-l="{n}">{t}</button>' for i, (t, n) in enumerate((("Long", 100), ("Shorter", 62), ("Short", 36)))) + "</div>"
    else:
        opts = '<div class="chips" role="group" aria-label="Pick a hair color">' + "".join(f'<button type="button" aria-label="{n}" aria-pressed="{"true" if i == v % 3 else "false"}" data-h="{h},{s},{q}" style="background:hsl({h} {s}% {q}%)"></button>' for i, (n, h, s, q) in enumerate(C)) + "</div>"
    start = C[0] if cut else C[v % 3]
    body = f"""<div class="hero" data-hair="{start[1]},{start[2]},{start[3]}"><canvas aria-hidden="true"></canvas>{top(b)}<div class="say w low"><h1>{E(T['head'][v % 2])}</h1><div class="act">{opts}<a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div></div></div>
<section id="services"><div class="w"><h2>What we do</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<section class="ink"><div class="w two">{flat('mirror-room', 'Example picture: a bright room with a mirror')}<div><h2>{'From the door to the mirror' if cut else 'Before the scissors'}</h2><ol class="steps">{rows(T['steps'])}</ol></div></div></section>
<section><div class="w"><h2>Say it on the phone</h2><ul class="now">{rows(T['calls'])}</ul></div></section>
<section id="prices" style="padding-top:0"><div class="w two"><div><h2>What it costs</h2><p style="margin-top:22px;font-size:20px;max-width:42ch">{E(T['price'])}</p></div><p class="slot">Your price list goes here, and your reviews, word for word.</p></div></section>
<section class="ink" id="questions"><div class="w two" style="align-items:start"><h2>Good to know</h2><div>{faq(T, b)}</div></div></section>
{end(b, T['ask'] + '.')}"""
    js = ("(function(){var h=document.querySelector('.hero'),c=h.querySelector('canvas'),x=c.getContext('2d'),R=matchMedia('(prefers-reduced-motion:reduce)').matches,H=h.dataset.hair.split(',').map(Number),T=H.slice(),W,Y,D,S=[],F=[],cut=1,to=1,px=-1,py=0,vx=0,raf=0,last=0;if(!x)return;h.classList.add('ok');"
          "function rnd(i){var s=Math.sin(i*127.1)*43758.5453;return s-Math.floor(s)}"
          "function size(){D=Math.min(2,devicePixelRatio||1);W=h.clientWidth;Y=h.querySelector('.say').offsetTop;c.width=W*D;c.height=h.clientHeight*D;var n=Math.round(W/(W<700?2.1:3.2));S=[];for(var i=0;i<n;i++){var r=rnd(i),q=rnd(i+999);S.push({x:(i+.5)/n*W+(q-.5)*6,l:.93+r*.07,w:1.6+q*3.4,s:r,b:0,v:0})}S.sort(function(a,z){return a.s*7%1-z.s*7%1});S.forEach(function(s,i){if(i<n*.42){s.w=W<700?8:12;s.l*=.965;s.u=1}});draw()}"
          "function draw(){x.setTransform(D,0,0,D,0,0);x.clearRect(0,0,W,c.height/D);x.lineCap='round';var L=(Y-26)*cut;S.forEach(function(s){var l=L*s.l,g=(s.s-.5)*22;x.strokeStyle='hsl('+(H[0]+(s.s-.5)*8)+' '+H[1]+'% '+Math.max(4,H[2]*(s.u?.62:1)+g*(H[2]>50?.9:.6))+'%)';x.lineWidth=s.w;x.beginPath();x.moveTo(s.x,-8);x.bezierCurveTo(s.x+s.b*.05,l*.35,s.x+s.b*.45+Math.sin(s.s*9)*7,l*.7,s.x+s.b,l);x.stroke()});F.forEach(function(f){x.strokeStyle=f.c;x.lineWidth=f.w;x.beginPath();x.moveTo(f.x,f.y);x.lineTo(f.x+Math.sin(f.a)*f.l,f.y+Math.cos(f.a)*f.l);x.stroke()})}"
          "function step(t){raf=0;var dt=Math.min(2.2,(t-last)/16.7||1);last=t;var m=0,a=h.clientHeight;S.forEach(function(s){var f=-s.b*.02;if(px>=0){var d=s.x+s.b*Math.min(1,py/Math.max(1,Y*cut))-px,z=Math.exp(-d*d/5200);f+=z*vx*.13}s.v=(s.v+f*dt)*Math.pow(.93,dt);s.b+=s.v*dt;m=Math.max(m,Math.abs(s.v)+Math.abs(s.b)*.02)});vx*=.8;for(var i=0;i<3;i++){var e=T[i]-H[i];H[i]+=e*.09*dt;if(Math.abs(e)>.4)m=9}"
          "F=F.filter(function(f){f.v+=.55*dt;f.y+=f.v*dt;f.a+=f.r*dt;return f.y<a});if(F.length)m=9;draw();if(m>.06||Math.abs(vx)>.1)go()}function go(){if(!raf){raf=requestAnimationFrame(step)}}function wake(){if(R)return draw();if(!raf){last=performance.now();go()}}"
          "function mv(e){var b=h.getBoundingClientRect(),n=e.clientX-b.left;if(px>=0)vx+=Math.max(-60,Math.min(60,n-px));px=n;py=e.clientY-b.top;if(py<Y&&!R)wake()}h.addEventListener('pointermove',mv);h.addEventListener('pointerleave',function(){px=-1});h.addEventListener('pointerup',function(e){if(e.pointerType!=='mouse')px=-1});h.addEventListener('pointercancel',function(){px=-1});"
          "[].forEach.call(h.querySelectorAll('.chips button'),function(k){k.addEventListener('click',function(){[].forEach.call(k.parentNode.children,function(y){y.setAttribute('aria-pressed',y===k)});if(k.dataset.h){T=k.dataset.h.split(',').map(Number);if(R)H=T.slice()}else{var n=k.dataset.l/100,o=cut;cut=n;if(n<o&&!R)S.forEach(function(s,i){if(i%2)return;var L=(Y-26)*s.l;F.push({x:s.x+s.b*n/o,y:L*n,l:L*(o-n)*(.5+s.s*.5),a:0,r:(s.s-.5)*.07,v:s.s*2,w:s.w,c:'hsl('+H[0]+' '+H[1]+'% '+Math.max(4,H[2]+(s.s-.5)*14)+'%)'})})}wake()})});"
          "size();var ow=innerWidth;addEventListener('resize',function(){if(innerWidth!==ow){ow=innerWidth;size()}});if(document.fonts&&document.fonts.ready)document.fonts.ready.then(size);if(!R)setTimeout(function(){S.forEach(function(s){s.v+=7*Math.sin(s.x/W*3.1)+2*s.s});wake()},900)})();")
    return css, body, js


def table(b, T, v):
    pal = [("#fbf8f1", "#22301f", "#b3401f"), ("#f7f7f4", "#1b2733", "#96283c"), ("#fbf6f0", "#33201a", "#256247")][v % 3]
    css = fonts(("N", "tenor-sans", "400"), ("F", "figtree", "300 900")) + f":root{{--bg:{pal[0]};--ink:{pal[1]};--hot:{pal[2]};--on:#fff;--nb:#1c120c;--d:'N',sans-serif;--t:'F',sans-serif}}" + BASE + """
.hero{--k:0;background:#1c120c;color:#fff;grid-template-rows:1fr auto}.hero .in{opacity:var(--k)}.hero::before{content:"";position:absolute;z-index:1;inset:0;background:#c98a55;mix-blend-mode:multiply;opacity:calc(var(--k)*var(--dim,0))}.hero::after{content:"";position:absolute;z-index:1;inset:0;background:linear-gradient(180deg,#000a 0,#0000 32%,#0000 100%)}.say::before{content:"";position:absolute;z-index:-1;inset:-120px -50vw -40px;background:linear-gradient(180deg,#0000,#000b 45%,#000b)}.top{z-index:5}.top b{font-size:clamp(22px,2.1vw,31px);font-weight:400}
.say{position:relative;z-index:3;grid-row:2;padding:0 0 18px;display:grid;gap:18px}.say h1{font-weight:400;font-size:clamp(36px,5.6vw,88px);letter-spacing:-.03em;line-height:1;max-width:11ch;text-shadow:0 2px 24px #0009}
.slip{background:var(--bg);color:var(--ink);padding:18px 18px 20px;display:grid;gap:14px;border-radius:4px}.slip output{font:400 clamp(25px,2.5vw,36px)/1.12 var(--d);display:block;min-height:2.24em}.line{display:flex;align-items:center;gap:10px}.line>span{font-weight:600;flex:1}.line button{appearance:none;width:48px;height:48px;border-radius:50%;border:1.5px solid var(--ink);background:none;font-size:25px;line-height:1;padding:0}.line b{min-width:1.6em;text-align:center;font-size:23px;font-variant-numeric:tabular-nums}.slip select{font:600 17px/1 var(--t);color:inherit;background:none;border:1.5px solid var(--ink);border-radius:60px;min-height:48px;padding:0 16px;flex:0 1 190px;min-width:0}
.slip input[type=range]{position:relative;opacity:1;pointer-events:auto;width:100%;height:46px;appearance:none;-webkit-appearance:none;background:none;margin:0}.slip input::-webkit-slider-runnable-track{height:6px;border-radius:6px;background:linear-gradient(90deg,#e9c46a,#d9772b 62%,#33203c)}.slip input::-moz-range-track{height:6px;border-radius:6px;background:linear-gradient(90deg,#e9c46a,#d9772b 62%,#33203c)}.slip input::-webkit-slider-thumb{-webkit-appearance:none;width:38px;height:38px;margin-top:-16px;border-radius:50%;background:var(--ink);border:4px solid var(--bg);box-shadow:0 0 0 1.5px var(--ink)}.slip input::-moz-range-thumb{width:32px;height:32px;border-radius:50%;background:var(--ink);border:4px solid var(--bg);box-shadow:0 0 0 1.5px var(--ink)}
.call{border-radius:4px}h2{font-weight:400;letter-spacing:-.03em;font-size:clamp(35px,5vw,74px)}.srv{list-style:none;padding:0;margin-top:44px;display:grid;gap:34px}.srv h3{font-weight:400;font-size:clamp(27px,2.6vw,38px);margin-bottom:8px}.srv p{font-size:19px;max-width:40ch}.two{display:grid;gap:36px}.wide img{width:100%;height:clamp(300px,52vw,720px);object-fit:cover}
.ink{background:var(--ink);color:var(--bg)}.ink .slot{border-color:#ffffff66}.now{list-style:none;padding:0;display:grid;gap:28px;margin-top:40px}.now h3{font:700 22px/1.25 var(--t);margin-bottom:6px}.steps{list-style:none;padding:0;display:grid;gap:26px}.steps h3{font-weight:400;font-size:31px;margin-bottom:4px}.end{background:var(--hot);color:#fff}.end .slot{border-color:currentColor}.big{font-weight:400;letter-spacing:-.045em}
@media(min-width:900px){.hero{height:min(calc(100svh - 34px),1000px)}.low{grid-template-columns:1fr 410px;align-items:end;padding-bottom:40px}.slip{padding:26px;gap:18px}.srv,.now{grid-template-columns:1fr 1fr;gap:44px 72px}.two{grid-template-columns:1fr 1fr;gap:72px}}"""
    night = pic("room-night", "", "in", True)
    if TPL:
        night = "[[if:nofirst]]" + night + "[[/if]]"
    times = "11 am, 11:30 am, 12 pm, 12:30 pm, 1 pm, 1:30 pm, 2 pm, 2:30 pm, 3 pm, 3:30 pm, 4 pm, 4:30 pm, 5 pm, 5:30 pm, 6 pm, 6:30 pm, 7 pm, 7:30 pm, 8 pm, 8:30 pm, 9 pm"
    body = f"""<div class="hero">{pic('room-day', 'A table laid for four by the fireplace', 'out', True)}{night}{top(b, (("Food", "#services"), ("Menu", "#prices"), ("Questions", "#questions"), ("Call", "#call")))}
<div class="say w low"><h1>{E(T['head'][v % 2])}</h1><div class="slip"><output id="say" aria-live="polite">Table for 2, 7 pm</output><div class="line"><span>People</span><button type="button" id="less" aria-label="One less">&minus;</button><b id="n">2</b><button type="button" id="more" aria-label="One more">+</button></div><div class="line"><label for="day" style="font-weight:600;flex:1">Day</label><select id="day"><option>Today</option><option>Tomorrow</option></select></div><input type="range" id="hour" min="0" max="20" value="16" data-t="{times}" aria-label="Time" aria-valuetext="7 pm"><a class="call" href="tel:+1{b['phone10']}">Call {E(b['phone'])}</a></div></div></div>
<section id="services"><div class="w"><h2>Eat here, or take it home</h2><ul class="srv">{rows(T['services'])}</ul></div></section>
<div class="wide">{flat('room-window', 'Example picture. A photo of your own room goes here')}</div>
<section><div class="w two"><h2>How you get your table</h2><ol class="steps">{rows(T['steps'])}</ol></div></section>
<section class="ink" id="prices"><div class="w two"><h2>The menu</h2><div><p style="font-size:21px;max-width:42ch;margin-bottom:28px">{'[[menu]]' if TPL else E(T['price'])}</p><p class="slot">Your reviews go here, word for word, with a link to where people wrote them.</p></div></div></section>
<section><div class="w"><h2>Tell us before you come</h2><ul class="now">{rows(T['calls'])}</ul></div></section>
<section id="questions" style="padding-top:0"><div class="w two"><h2>Asked at the door</h2><div>{faq(T, b)}</div></div></section>
{end(b, T['ask'] + '.')}"""
    js = ("(function(){var h=document.querySelector('.hero'),$=function(i){return document.getElementById(i)},o=$('say'),n=2,d=$('day'),r=$('hour'),t=r.dataset.t.split(', '),go=0,w=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],k=new Date().getDay();for(var i=2;i<7;i++){var p=document.createElement('option');p.textContent=w[(k+i)%7];d.appendChild(p)}"
          "function light(v){h.style.setProperty('--k',Math.max(0,Math.min(1,(v-9)/7)).toFixed(3))}function s(){var v=+r.value;light(v);r.setAttribute('aria-valuetext',t[v]);$('n').textContent=n;o.textContent='Table for '+n+', '+(d.selectedIndex<2?d.value.toLowerCase():d.value)+' at '+t[v].replace(' ','\u00a0')}"
          "r.addEventListener('input',function(){go=1;s()});d.addEventListener('change',s);$('less').addEventListener('click',function(){n=Math.max(1,n-1);s()});$('more').addEventListener('click',function(){n=Math.min(20,n+1);s()});r.addEventListener('pointerdown',function(){go=1});s();if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;light(3);var a;requestAnimationFrame(function f(q){if(go)return;a=a||q;var z=Math.min(1,Math.max(0,(q-a-700)/2600));z=z*z*(3-2*z);light(3+13*z);if(z<1)requestAnimationFrame(f)})})();")
    return css, body, js


MAKE = {"storm": storm, "dial": dial, "asks": asks, "switch": switch, "pencil": pencil, "seasons": seasons, "poster": poster, "swatch": swatch, "arch": arch, "comb": comb, "table": table}


def page(b: dict, look: str) -> str:
    from agency.nightly import flag as FL
    if FL.has(look):                                                               # the flagship look of its trade
        return FL.page(b, look)
    T = W.TRADES[b["trade"]]
    low = b["name"].lower()
    if b["trade"] == "hvac" and "plumb" in low:                                   # "Plumbing & Heating": both halves of the name
        T = {**T, "one": "Plumbing and heating", "services": T["services"][:2] + W.TRADES["plumbing"]["services"][:2]}
    T = {**T, **{k: b[k] for k in ("services", "one", "photos") if b.get(k)}}          # a proven shop: what its own listing shows, not the trade in general
    css, body, js = MAKE[look](b, T, int(b.get("seed") or 0))
    if b.get("proven"):
        body = body.replace("Your reviews go here, word for word", "Your real Google reviews go here, word for word")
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
