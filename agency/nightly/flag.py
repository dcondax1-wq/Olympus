"""The flagship looks: a proven shop's draft is built from the best sample of its trade, in colours, letters, pictures and an order of its own.

  flood   plumber   a room under water: turn the valve with your thumb and it drains (sample "Ebb")
  dash    cars      a dashboard: turn the key and the warning lights explain themselves (sample "Plain Answer Auto")
  house   heating   a cold house cut open: turn the thermostat and it warms up room by room (sample "Northroom")
  decks, storm (roofs), smile (dentists), chair (barbers), gloss (detailers): flag_more.py

page(biz, look) -> one small HTML file; the scene (pictures, shader, fonts) is shared in tools/web_public/agency/f/kit/<scene>/.
Every sentence is general trade knowledge or what the shop's own listing shows (biz["services"], biz["ways"]); prices, reviews, licences and
years stay empty places. A variant is never used twice in a row for the same trade (run.py counts), so two plumbers never look alike.
"""
from __future__ import annotations

from agency.nightly import looks as LK
from agency.nightly import words as W

E = LK.E
FONT = {"shoulders": ("big-shoulders-display", "100 900"), "hanken": ("hanken-grotesk", "100 900"), "young": ("young-serif", "400"), "figtree": ("figtree", "300 900"),
        "capra": ("caprasimo", "400"), "atkinson": ("atkinson", "400 800"), "jost": ("jost", "300 600"), "gabarito": ("gabarito", "400 900"),
        "tenor": ("tenor-sans", "400"), "familjen": ("familjen-grotesk", "400 700"), "archivo": ("archivo", "100 900")}


def face(k):
    """a key of FONT, or (family as the kit's css calls it, file, weights, more)"""
    n, f, w, more = (k + ("",))[:4] if isinstance(k, tuple) else (k, *FONT[k], "")
    return f"@font-face{{font-family:'{n}';src:url(../kit/fonts/{f}.woff2) format('woff2');font-weight:{w};{more}font-display:swap}}"


def shell(b, T, look, var, css, hero, body, js, d, t, scene, pre="", bg="#fff", bar=""):
    """head, the line that says whose draft it is, and the thumb button: the same on every flagship draft"""
    where = b["town"] + (", " + b["state"] if b.get("state") else "")
    fonts = "".join(f'<link rel="preload" as="font" type="font/woff2" href="../kit/fonts/{f}.woff2" crossorigin>' for f in dict.fromkeys(k[1] if isinstance(k, tuple) else FONT[k][0] for k in (d, t)))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow,noarchive"><meta name="referrer" content="no-referrer"><meta name="generator" content="agency-nightly {look}"><meta name="theme-color" content="{bg}">
<title>{E(b['name'])}, {E(T['one'].lower())} in {E(where)}</title><meta name="description" content="Draft website for {E(b['name'])}, {E(T['one'].lower())} in {E(where)}."><link rel="icon" href="data:,">
{fonts}{pre}<link rel="stylesheet" href="../kit/{scene}/{scene}.css"><style>{"".join(face(k) for k in dict.fromkeys((d, t)))}{css}</style>{js}</head><body data-look="{look}" data-var="{var}">
<div class="fold" id="top"><p class="note">Draft made for {E(b['name'])}, not their official site.</p>{hero}</div>
<main>{body}</main>{bar or f'<a class="thumb ring call" href="tel:+1{b["phone10"]}">Call {E(b["phone"])}</a>'}</body></html>
"""


def root(**k):
    return ":root{--pad:clamp(18px,4.5vw,72px);" + "".join(f"--{a}:{v};" for a, v in k.items()) + "}"


def ask(b, qs):
    return '<section class="ask" id="questions"><h2>Before you call</h2>' + "".join(f"<details><summary>{E(a)}</summary><p>{E(z)}</p></details>" for a, z in qs) + "</section>"


SAID = '<section class="said"><h2>What people say</h2><p>Your real Google reviews go here, word for word.</p></section>'


# ------------------------------------------------------------------------------------------------ plumbers
FLOOD = {
    # own colours, own letters, own room, own order of the page
    "blue": dict(room="blue", cut="blue", depth="depth", wheel="orange", wimg="wheel-orange", d="shoulders", t="hanken", order=("ways", "pipe", "pick", "does", "first", "said", "ask", "call"), pale="#eef2f8",
                 css=root(wall="#dcd8d0", wall2="#cfdcf0", wall3="#fff", pale="#eef2f8", hot="#f2601f", on="#1b0d04", deep="#12305f", aqua="#8fc7e6", ink="#14213a", head="#1c4fa8", dry="#12305f", logo="#12305f", d="'shoulders','Arial Narrow',sans-serif", t="'hanken',system-ui,sans-serif", dw=850, r="4px", ls="-.01em"),
                 per=.405, alt="A bright kitchen with cobalt blue cabinets, under water up to the window. The cabinet below the sink stands open.", hero=(("First", "the water."), ("Then", "the price."))),
    "clay": dict(room="bath", things="float-bath", ride=".07,0,.13", depth="bathdepth", wheel="white", wimg="wheel-cream", d="young", t="figtree", order=("week", "floor", "where", "ways", "does", "said", "ask", "call"), pale="#fbf3ea",
                 css=root(wall="#cb8a72", wall2="#f0d9c8", wall3="#f3dccd", pale="#fbf3ea", hot="#17604c", on="#fff", deep="#123f33", aqua="#9fcfba", ink="#2a1c16", head="#fff6ea", dry="#fff6ea", logo="#fff6ea", d="'young',Georgia,serif", t="'figtree',system-ui,sans-serif", r="22px", ls="-.03em")
                 + ".flood h1,.flood h1 .dry{line-height:.98;text-align:left;padding-left:var(--pad)}.flood h1 .dry{left:0}.valve{right:auto;left:max(3vw,10px)}.msg{left:auto;right:var(--pad)}@media(max-aspect-ratio:1/1){.msg{right:14px}.flood h1,.flood h1 .dry{padding-left:18px}}.ways h2,.floor h2,.where h2{color:#17604c}.flood nav{color:#fff6ea}",
                 per=.56, alt="A warm clay-coloured bathroom with dark green tiles, under water up to the mirror.", hero=(("Hold", "the water."), ("There.", "Quiet."))),
    "pink": dict(room="pink", depth="depth", wheel="red", wimg="wheel", d="capra", t="atkinson", order=("first", "does", "pipe", "ways", "where", "said", "ask", "call"), pale="#f8e3dc",
                 css=root(wall="#eab7ab", wall2="#f8e3dc", pale="#f8e3dc", hot="#c4200f", on="#fff", deep="#0b4a52", aqua="#7fd0cb", ink="#22302f", d="'capra',Georgia,serif", t="'atkinson',Verdana,sans-serif", r="14px"),
                 per=.6, alt="A sunny pink kitchen, under water up to the window. The cabinet below the sink stands open.", hero=(("Turn", "it off."), ("There.", "Breathe."))),
}
WAYS = [("You hear the price first", "We look, we say a number, you say yes or no. Nothing starts before that."), ("You see your choices", "What can wait, what cannot, and what each one costs. You pick."), ("We leave it clean", "The old parts go with us. The floor looks the way it did before.")]
PLUMB_Q = [("Where is my main shutoff?", "Most often on the basement wall that faces the street, or near the water meter. Find it today, before you need it."),
           ("Can you tell me something on the phone?", "Often, yes. Say what you see and hear, and how old the house is. A photo of the spot helps even more."),
           ("Will you have to open my wall?", "Sometimes. You should hear about it before anyone cuts, and see why.")]


def flood(b, T, var):
    v = FLOOD[var]
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    wet, dry = b.get("hero") or v["hero"]
    ln = max(len(x) for x in (*wet, *dry))
    one = max(len(" ".join(wet)), len(" ".join(dry)))
    line = lambda p: f"{E(p[0])} <em>{E(p[1])}</em>"  # noqa: E731
    K = "../kit/flood/"
    pre = "".join(f'<link rel="preload" as="image" href="{K}{v["room"]}-{a}.webp" media="({m}-aspect-ratio: 1/1)" fetchpriority="high">' for a, m in (("tall", "max"), ("wide", "min")))
    hero = (f'<section class="flood hero" data-room="{v["room"]}" data-depth="{v["depth"]}" data-things="{v.get("things", "float")}" data-ride="{v.get("ride", ".30,.06,.345")}" data-wheel="{v["wheel"]}" aria-label="A flooded room"><div class="stage"><picture><source media="(max-aspect-ratio: 1/1)" srcset="{K}{v["room"]}-tall.webp" width="1104" height="1987">'
            f'<img src="{K}{v["room"]}-wide.webp" width="2208" height="1380" alt="{E(v["alt"])}" fetchpriority="high"></picture><div class="flat" aria-hidden="true"></div><canvas aria-hidden="true"></canvas></div>'
            f'<a class="logo" href="#top" style="--nl:{max(12, len(b["name"]))}">{n}</a><nav aria-label="Page"><a href="#work">What we do</a><a href="#questions">Questions</a><a href="#call">Hours</a></nav>'
            f'<h1><span class="wet">{line(wet)}</span><span class="dry" aria-hidden="true">{line(dry)}</span></h1>'
            f'<div class="rig"><div class="copper" aria-hidden="true"></div><div class="valve" role="slider" tabindex="0" aria-label="Main water valve. Turn it to the right to close it." aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i class="body"></i><i class="wheel"></i></div>'
            f'<div class="msg"><p aria-live="polite">Turn the {v["wheel"]} valve to the right</p><a class="ring call" href="{tel}">Call <span>{ph}</span></a></div></div></section>')
    lis = lambda xs: "".join(f"<li><h3>{E(a)}</h3><p>{E(z)}</p></li>" for a, z in xs)  # noqa: E731
    P = {"ways": f'<section class="ways"><h2>{E(b.get("ways_head") or "How we do it")}</h2><ol>{lis(b.get("ways") or WAYS)}</ol></section>',
         "does": f'<section class="does" id="work"><h2>What we do</h2><ul>{lis(T["services"])}</ul></section>',
         "pipe": f'<section class="work"><div class="pic" style="--x:50%"><img src="{K}{v.get("cut", "pipe")}-new.webp" width="1280" height="880" loading="lazy" alt="A new copper pipe, clean and open inside."><img class="b" src="{K}{v.get("cut", "pipe")}-old.webp" width="1280" height="880" loading="lazy" alt="An old steel pipe, nearly closed by rust."><input type="range" min="0" max="100" value="50" aria-label="Slide between the old pipe and the new one"></div>'
                 '<div class="words"><h2>This is why the shower got weak</h2><p>Old galvanized pipe rusts from the inside. You never see it. The water gets slower every year, and one day it finds the way out.</p><p>Slide the line: rust on one side, new copper on the other. You hear what is worth replacing now and what can wait.</p></div></section>',
         "pick": '<section class="pick"><h2>Your water heater quit. Here are your choices.</h2><p>This is how a page can show them, with your own numbers.</p><div class="three"><div><h3>Repair it</h3><p>Right when the tank is dry and only one part has given up.</p><b>Your price goes here</b></div><div><h3>Same size, new tank</h3><p>Right when the old one leaks. It goes where the old one stood, ready for the inspection.</p><b>Your price goes here</b></div><div><h3>A bigger one</h3><p>Right when the second shower runs cold every morning.</p><b>Your price goes here</b></div></div></section>',
         "first": '<section class="first"><h2>Water everywhere? Do these three, then call.</h2><ol><li><h3>Close the main valve</h3><p>It is where the pipe comes into the house: the basement wall that faces the street, the crawl space, or a box by the sidewalk. A wheel turns right. A lever goes crosswise to the pipe.</p></li><li><h3>Switch off the water heater</h3><p>Gas: turn the dial to pilot. Electric: flip its breaker. An empty tank should not keep heating.</p></li><li><h3>Open the lowest tap</h3><p>The basement sink or the garden hose. What is still in the pipes runs out there, and not through your ceiling.</p></li></ol><p class="then">Cannot find the valve? Call and say what you see.</p></section>',
         "floor": f'<section class="floor"><img src="{K}bath-floor.webp" width="1440" height="1080" loading="lazy" alt="A cloth spread over a bathroom floor, with a toolbox and a wrench laid on it"><div class="words"><h2>The cloth goes down first.</h2><p>Then the tools. Your floor stays covered while we work, and the room is clean when we leave.</p></div></section>',
         "where": '<section class="where"><h2>Where is it wet?</h2><form><fieldset>' + "".join(f'<label><input type="radio" name="w" data-say="{E(z)}"{" checked" if i == 0 else ""}><span>{E(a)}</span></label>' for i, (a, z) in enumerate((
             ("Ceiling below the bath", "Stop using that bath and put a bucket under the spot. The leak is above it, often a step to the side. We find it first, then open only what has to be opened."),
             ("Behind the toilet", "Close the small valve on the wall, clockwise. Now it can wait until we are there."),
             ("Under the sink", "Turn both small valves under it to the right. Put a bowl below the bend and call."),
             ("Around the heater", "Turn off the water going in, then the gas or the breaker. Read us the sticker on the tank when you call."),
             ("I cannot tell", "Close the main valve and watch the water meter. If it stops, the leak is in the house. That one minute helps us most.")))) + '</fieldset><p class="out" aria-live="polite"></p></form></section>',
         "said": SAID, "ask": ask(b, [tuple(x) for x in b.get("faq") or PLUMB_Q] + [("Where do you work?", f"In {b['town']}" + (f", {', '.join(b['towns'][:5])}" if b.get("towns") else "") + " and close by. Not sure if you are too far out? Call and ask."), ("Are you licensed?", "The license number goes here, so nobody has to ask.")])}
    wk = b.get("week")
    if wk and sum(1 for w in wk if w) == 7:
        t = lambda m: f"{(m // 60 - 1) % 12 + 1}{':%02d' % (m % 60) if m % 60 else ''} {'am' if (m // 60) % 24 < 12 else 'pm'}"  # noqa: E731
        P["week"] = '<section class="week"><h2>Pipes don\'t wait for Monday. You don\'t have to.</h2><ol>' + "".join(f"<li><b>{d}</b><span>{'<br>'.join(t(a) + ' to ' + t(z) for a, z in w)}</span></li>" for d, w in zip(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"), wk)) + "</ol><p>Hours as listed. If you can hear water, call. If it can wait, we will say so.</p></section>"
    P["call"] = f'<section class="call-us" id="call"><h2>{E(b.get("last") or "Tell us what the water is doing.")}</h2><a class="num" href="{tel}">{ph}</a><div class="in"><p>{n}, {E(b["town"])}{", " + E(b["state"]) if b.get("state") else ""}.<br>The address and the license number go here.</p>{LK.hours(b)}</div><i class="duck" aria-hidden="true"></i></section>'
    body = "".join(P.get(k, "") for k in v["order"])
    css = f".body{{background-image:url({K}valve.webp)}}.flood .wheel{{background-image:url({K}{v['wimg']}.webp)}}.duck{{background-image:url({K}{v.get('things', 'float')}.webp)}}:root{{--h1w:{min(13, 92 / one / v['per']):.1f}vw;--h1p:{min(27, 92 / ln / v['per']):.1f}vw}}"
    js = f'<script type="module" src="{K}water.js"></script><script type="module" src="{K}page.js"></script>'
    return v["css"] + css, hero, body, js, v["d"], v["t"], pre, v["css"].split("--wall:")[1].split(";")[0]


# ------------------------------------------------------------------------------------------------ heating
HB = dict(night="#0c2036", ink="#10263d", snow="#edf3f8", ice="#a9cdec", amber="#ffb35c", soil="#241811", pad="clamp(20px,5vw,84px)")
HOUSE = {
    "hot": dict(d="gabarito", t="hanken", say="hot", order=("heater", "gauge", "does", "ways", "said", "ask"), css=root(**{**HB, "amber": "#ff9d57"}, d="'gabarito',system-ui,sans-serif", t="'hanken',system-ui,sans-serif", hw=600, h1=600, bw=700, h1p="11.2vw"),
                hero=("Hot water first.", "Then the house.")),
    "snow": dict(d="jost", t="jost", say="", order=("room", "does", "swap", "yr", "ways", "said", "ask"), css=root(**HB, d="'jost',Futura,sans-serif", t="'jost',Futura,sans-serif"), hero=("The last room", "gets warm too.")),
    "pine": dict(d="capra", t="atkinson", say="", order=("does", "swap", "ways", "room", "yr", "said", "ask"),
                 css=root(**{**HB, "night": "#0a2a2c", "ink": "#12302f", "snow": "#e9f3ee", "ice": "#a5d6cc", "amber": "#ffc06a"}, d="'capra',Georgia,serif", t="'atkinson',Verdana,sans-serif", h1=400) + ".stage{filter:hue-rotate(-22deg)}", hero=("Turn it up.", "We do the rest.")),
}
HEAT_Q = [("The heat just stopped. What can I check first?", "Is the thermostat on heat, with fresh batteries? Is the switch on the side of the furnace on? Is the filter so dirty it bends? Is the white pipe outside buried in snow? Then call."),
          ("I smell gas.", "Leave the house now. Do not touch a light switch on the way. Call the gas company or 911 from outside, then us."),
          ("Repair it or replace it?", "It depends on the age, the part and the price of the repair. Ask for both numbers, then decide.")]


def house(b, T, var):
    v = HOUSE[var]
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    txt = " ".join(x + " " + y for x, y in T["services"]).lower()
    year = v["say"] != "hot" and any(w in txt for w in ("cool", "air condition", "a/c"))                      # July only for a shop that cools
    h1 = b.get("hero") or v["hero"]
    K = "../kit/house/"
    pre = "".join(f'<link rel="preload" as="image" href="{K}cold-{a}.webp" media="({m}-aspect-ratio: 1/1)" fetchpriority="high">' for a, m in (("tall", "max"), ("wide", "min")))
    hero = (f'<section class="hero" data-season="{"year" if year else "heat"}" data-say="{v["say"]}" aria-label="The house"><div class="stage"><picture class="still"><source media="(max-aspect-ratio: 1/1)" srcset="{K}cold-tall.webp" width="1104" height="1987"><img src="{K}cold-wide.webp" width="2208" height="1380" alt="A house cut open on a snowy night: basement with a water heater, living room, kitchen, two bedrooms and the attic, all dark and cold." fetchpriority="high"></picture><canvas aria-hidden="true"></canvas><div class="temps" aria-hidden="true"></div></div>'
            f'<header><a class="brand" href="#top">{n}</a><nav aria-label="Page"><a href="#work">What we do</a><a href="#questions">Questions</a><a href="#call">Hours</a></nav></header>'
            f'<h1><span class="w">{E(h1[0])}<br>{E(h1[1])}</span><span class="s" aria-hidden="true">{"And in July,<br>it gets cool." if year else ""}</span></h1>'
            f'<div class="ctl"><div class="dial" role="slider" tabindex="0" aria-label="Thermostat. Turn it to warm the house." aria-valuemin="0" aria-valuemax="{300 if year else 100}" aria-valuenow="0"><svg viewBox="0 0 240 240" aria-hidden="true"></svg><output><b>48</b><i></i></output></div>'
            f'<div class="say"><p class="line" aria-live="polite"></p><p class="out"></p><a class="call" href="{tel}">Call {ph}</a></div></div></section>')
    lis = lambda xs: "".join(f"<li><h3>{E(a)}</h3><p>{E(z)}</p></li>" for a, z in xs)  # noqa: E731
    fig = lambda new, old, a1, a0, w, h, tl, tr: f'<figure class="ba" style="--x:50%"><img src="{K}{new}.webp" width="{w}" height="{h}" loading="lazy" alt="{a1}"><img class="b" src="{K}{old}.webp" width="{w}" height="{h}" loading="lazy" alt="{a0}"><input type="range" min="0" max="100" value="50" aria-label="Slide between before and after"><span class="tl">{tl}</span><span class="tr">{tr}</span></figure>'  # noqa: E731
    wk = b.get("week")
    every = wk and all(len(w) == 1 and w == wk[0] for w in wk)
    t = lambda m: f"{(m // 60 - 1) % 12 + 1}{':%02d' % (m % 60) if m % 60 else ''} {'am' if (m // 60) % 24 < 12 else 'pm'}"  # noqa: E731
    P = {"heater": f'<section class="heat"><figure><img src="{K}heater.webp" width="1280" height="880" loading="lazy" alt="A white water heater against a brick wall, copper pipes above it and a small blue expansion tank beside it."></figure><div class="txt"><h2>Cold shower this morning?</h2><ol><li><b>Look at the floor</b>A puddle under the tank often means the tank is done. Turn off the water going in.</li><li><b>Look at the flame or the breaker</b>A pilot that went out or a breaker that tripped is the small repair.</li><li><b>Read us the sticker</b>Size and age are on it. Then the right heater is on the truck the first time.</li></ol></div></section>',
         "gauge": '<section class="gauge"><div class="txt"><h2>What the little blue tank is for</h2><p>Water grows when it gets hot. In many houses it cannot go back out to the street, so it pushes on every pipe and every joint.</p><p>The small tank gives it room. When it wears out nobody notices, until the heater starts to drip.</p></div><div><div class="two-g"><div class="g"><svg viewBox="0 0 200 200" aria-hidden="true"></svg><b></b><span>Worn-out tank</span></div><div class="g"><svg viewBox="0 0 200 200" aria-hidden="true"></svg><b></b><span>Tank that works</span></div></div><label for="hw">Heat the water</label><input id="hw" type="range" min="50" max="120" value="105"><p class="ans" aria-live="polite"></p><p class="fine">An example, to show the idea. Your house has its own numbers.</p></div></section>',
         "does": f'<section class="does" id="work"><h2>What we do</h2><ul>{lis(T["services"])}</ul></section>',
         "ways": f'<section class="ways"><h2>{E(b.get("ways_head") or "How we do it")}</h2><ol>{lis(b.get("ways") or WAYS)}</ol></section>',
         "room": f'<section class="under"><div class="txt"><h2>One room is always cold. It is rarely the furnace.</h2><p>The furnace makes plenty of heat. It gets lost on the way: a duct that leaks into the basement, a damper somebody closed years ago, a run that is too long for its size.</p><p>Slide the line. Same room, same night, and the heat finally gets there.</p></div>{fig("kid-warm", "kid-cold", "The same bedroom, warm: the lamp is on and the window is clear.", "A bedroom at night, dark, with frost over the window.", 1440, 990, "Before", "After")}</section>',
         "swap": f'<section class="swap">{fig("furnace-new", "furnace-old", "A new furnace in the same place, clean, with a new duct on top.", "A rusted old furnace with a wet floor under it.", 1280, 880, "Old", "New")}<div class="txt"><h2>Fix it, or is it time?</h2><p>A small part on a sound furnace is a repair. A big part on an old one is worth a second number.</p><p>You get both, side by side, and you decide. How long the change takes and what it costs goes here.</p></div></section>',
         "yr": '<section class="yr"><h2>A short visit before the first cold night</h2><p>' + ("Cooling before summer, heating before winter. " if year else "") + f'Your yearly check goes here: what is in it and what it costs.</p><div class="mo" data-v="{"3,9" if year else "9"}" role="img" aria-label="A year from January to December, with a visit marked."></div></section>',
         "said": '<section class="revs"><h2>What people say</h2><p>Your real Google reviews go here, word for word.</p></section>',
         "ask": '<section class="faq" id="questions"><h2>Before you call</h2>' + "".join(f"<details><summary>{E(a)}</summary><p>{E(z)}</p></details>" for a, z in [tuple(x) for x in b.get("faq") or HEAT_Q] + [("Where do you work?", f"In {b['town']}" + (f", {', '.join(b['towns'][:5])}" if b.get("towns") else "") + " and close by. Not sure if you are too far out? Call and ask."), ("Are you licensed?", "The license number goes here, so nobody has to ask.")]) + "</section>"}
    head = b.get("last") or (f"Open until {t(wk[0][0][1])}, every day." if every and wk[0][0][1] >= 20 * 60 else "Cold house? Call.")
    call = f'<section class="book" id="call"><h2>{E(head)}</h2><a class="num" href="{tel}">{ph}</a><div class="in">' + (f'<p class="open">Every day, {t(wk[0][0][0])} to {t(wk[0][0][1])}. Saturday and Sunday too.</p>' if every else LK.hours(b)) + f'<p>{n}, {E(b["town"])}{", " + E(b["state"]) if b.get("state") else ""}.<br>The address and the license number go here.</p></div></section>'
    body = "".join(P[k] for k in v["order"]) + call
    js = f'<script type="module" src="{K}house.js"></script><script type="module" src="{K}page.js"></script>'
    return v["css"], hero, body, js, v["d"], v["t"], pre, v["css"].split("--night:")[1].split(";")[0]


# ------------------------------------------------------------------------------------------------ car repair
SYM = '''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><symbol id="s-engine" viewBox="0 0 102 102"><path d="M25 40h12v-7h28l7 7h7v8h6v-6h8v30h-8v-7h-6v11H43l-9-9h-9zM12 42v23M12 53.500h13M42 23h19M51.500 23v10"/></symbol><symbol id="s-oil" viewBox="0 0 102 102"><path d="M25 47h37l8 7 20.500-14 3 4L69 73H25zM40 38h12M46 38v9M25 56 11 50l-2 7 16 9M94 53q5 7 0 10-5-3 0-10"/></symbol><symbol id="s-temp" viewBox="0 0 102 102"><path d="M51 15v41M54 20h15M54 32h15M54 44h15M11 82q7.500 6 15 0t15 0 15 0 15 0 15 0 7 0M11 64q7 6 13 0t11 0M66 64q7 6 13 0t11 0"/><circle cx="51" cy="60" r="8"/></symbol><symbol id="s-battery" viewBox="0 0 102 102"><path d="M12 33h78v47H12zM22 24h12v9H22zM67 24h12v9H67zM22 56h18M62 56h18M71 47v18"/></symbol><symbol id="s-brake" viewBox="0 0 102 102"><circle cx="51" cy="51" r="25"/><path d="M26 81a39 39 0 0 1 0-60M76 21a39 39 0 0 1 0 60M51 36v20M51 64v2"/></symbol><symbol id="s-tyre" viewBox="0 0 102 102"><path d="M26 69C10 40 28 18 51 18s41 22 25 51l-7 11H33zM35 80v8M46 80v8M57 80v8M68 80v8M51 33v22M51 64v2"/></symbol></defs></svg>'''
DASH = {
    # a European saloon at night, claret and chrome
    "claret": dict(d="tenor", t="familjen", lights="rows", order=("makes", "lights", "ticket", "does", "bay", "ways", "said", "ask"), hero=("Turn the key.", "One light stayed on."), hint="", bg="#12060a",
                   alt="A dark red dashboard at night with one big dial, chrome and a key in the lock",
                   css=root(day="#edebed", ink="#2a0d14", soft="#62484f", rule="#cbbdc1", hot="#8f1328", on="#fff", hot2="#f0a3ad", bar="#1c070c", deep="#0c0406", dark="#2b0a12", lit="#f8f0f1", top="#f8f0f1", line="rgba(248,240,241,.25)", wash="#8f1328", washi="#fff", card="rgba(16,5,8,.9)", cardi="#f8f0f1", card2="#fff", soon="#ffb84d", stop="#ff8575", stopink="#a81a12", spot="rgba(248,240,241,.8)", arc="#f8f0f1", r="30px", cr="4px", ls="-.02em", d="'tenor',Optima,sans-serif", t="'familjen',system-ui,sans-serif")
                   + ".hero::before{content:'';position:absolute;z-index:1;inset:0 0 auto;height:30%;background:linear-gradient(rgba(12,4,6,.86),rgba(12,4,6,.45) 60%,transparent);pointer-events:none}.answer .call,header .call{background:#f8f0f1;color:#2a0d14}"),
    # an American pickup at sunset, olive and cream
    "olive": dict(d="archivo", t="archivo", lights="deck", order=("msgs", "noise", "lights", "does", "ways", "said", "ask"), hero=("That light again?", "Here is why."), hint="Turn<br>the key", bg="#4c5a2a",
                  alt="The dashboard of an old pickup at sunset, olive green and cream, with a white dial, a row of warning lights and a key in the lock",
                  css=root(day="#f1f2e6", ink="#23260f", soft="#54573f", rule="#c6c9ac", hot="#b8400f", on="#fff", bar="#23260f", deep="#4c5a2a", dark="#3b461f", lit="#f8f7ea", top="#23260f", line="rgba(248,247,234,.28)", wash="#e9d3a6", washi="#23260f", card="#fffdf4", cardi="#23260f", card2="#fffef8", soon="#8a4b00", stop="#a92311", stopink="#a92311", spot="#fff", arc="#23260f", sr="8px", r="8px", cr="16px", hw=800, ls="-.035em", d="'archivo',system-ui,sans-serif", t="'archivo',system-ui,sans-serif") + ".hero h1{color:#23260f}@media(max-aspect-ratio:1/1){.hero h1{top:9.8%}}@media(min-aspect-ratio:1/1){.hero header{color:#f8f7ea}.hero picture img{object-position:50% 0}.hero h1{top:auto;bottom:clamp(28px,7.5vh,90px);width:auto;white-space:nowrap}.hero h1 .q{font-size:min(6vw,13vh)}.hero h1 .a{padding-left:calc(min(35vw,480px) + 3vw);font-size:min(4.2vw,10vh)}}"),
}
LIGHTS = [("engine", "soon", "Check engine", "Steady: drive it, and come in this week. Blinking: ease off and call.", "Usually a sensor, a spark plug or a loose gas cap."),
          ("tyre", "soon", "Tire pressure", "Drive slowly to the next air pump. Fill to the number on the door sticker.", "A cold morning, or a nail."),
          ("battery", "now", "Battery", "The car runs on what is left in the battery. Heat and radio off, and come straight here.", "Mostly the alternator or its belt, not the battery."),
          ("brake", "now", "Brakes", "Check the parking brake first. Still on? Do not wait: call before you drive far.", "Low fluid from worn pads, or a leak. If the pedal feels soft, stop."),
          ("temp", "stop", "Engine too hot", "Pull over and switch off. Let it cool, and never open the hot cap.", "A hose, the thermostat or the water pump. Small now, an engine later."),
          ("oil", "stop", "Oil pressure", "Stop now and switch off. A few more miles can ruin the engine.", "Low oil or a tired pump.")]
CAR_WAYS = [("You see what we see", "The worn part, in your hand or in a picture on your phone."), ("You hear what can wait", "Some things need doing today. Many do not, and then we say so."), ("You say yes first", "Nothing gets fixed before you know what it costs.")]
CAR_Q = [("Can I still drive it?", "Say which light is on and what you hear, feel or smell. Often we can tell you on the phone if it can wait."),
         ("What if you find something else?", "We stop, call, and tell you what it is. You decide."),
         ("Can I leave the car the evening before?", "How to drop off a key goes here.")]


def dash(b, T, var):
    v = DASH[var]
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    K, h1 = "../kit/dash/", b.get("hero") or v["hero"]
    pre = "".join(f'<link rel="preload" as="image" href="{K}{var}-{a}.webp" media="({m}-aspect-ratio: 1/1)" fetchpriority="high">' for a, m in (("p", "max"), ("w", "min")))
    first = LIGHTS[0]
    spots = "".join(f'<button data-lamp="{k}" aria-expanded="false" aria-controls="answer" aria-label="{a} light"></button>' for k, a in (("engine", "Check engine"), ("oil", "Oil pressure"), ("temp", "Engine temperature"), ("battery", "Battery"), ("brake", "Brake"), ("tyre", "Tire pressure")))
    hero = (SYM + f'<section class="hero" data-dash="{var}" aria-label="Turn the key and ask about a warning light"><picture><source media="(max-aspect-ratio: 1/1)" srcset="{K}{var}-p.webp" width="1400" height="1950"><img src="{K}{var}-w.webp" width="1920" height="1200" alt="{E(v["alt"])}" fetchpriority="high"></picture><canvas id="dash" aria-hidden="true"></canvas>'
            f'<header><a class="brand" href="#top">{n}</a><nav aria-label="Page"><a href="#work">What we do</a><a href="#questions">Questions</a><a href="#call">Hours</a></nav><a class="call" href="{tel}">{ph}</a></header>'
            f'<h1><span class="q">{E(h1[0])}</span><span class="a" aria-hidden="true">{E(h1[1])}</span></h1><div class="spots">{spots}</div><button id="key" aria-pressed="false" aria-label="Turn the ignition key"></button>'
            f'<span class="turn" aria-hidden="true"><svg viewBox="0 0 120 120"><path d="M22 74A42 42 0 0 1 96 42"/><path d="m82 41 15 2 1-15"/></svg>{"<b>" + v["hint"] + "</b>" if v["hint"] else ""}</span>'
            f'<div class="answer" id="answer" role="status" data-level="soon"><h3>{first[2]}</h3><p class="drive">{first[3]}</p><p class="why">{first[4]}</p><a class="call" href="{tel}">Call and ask</a><span class="tip">Tap any other light</span></div></section>')
    lis = lambda xs: "".join(f"<li><h3>{E(a)}</h3><p>{E(z)}</p></li>" for a, z in xs)  # noqa: E731
    P = {"makes": f'<section class="makes"><h2>{E(b.get("makes_head") or "Cars we see")}</h2><ul>{"".join(f"<li>{E(m)}</li>" for m in b.get("makes") or ())}<li>Yours? Call and ask.</li></ul><p>These are makes people name in their reviews. Your full list goes here.</p></section>' if b.get("makes") else "",
         "lights": f'<section class="lights" id="lights"><div class="head"><h2>Can I still drive it?</h2><p>The first thing everybody asks. General advice; your owner\'s manual comes first.</p></div><ul class="{v["lights"]}">' + "".join(f'<li data-light="{k}" data-level="{lv}"><svg aria-hidden="true"><use href="#s-{k}"/></svg><h3>{a}</h3><p class="drive">{d}</p><p class="why">{w}</p></li>' for k, lv, a, d, w in LIGHTS) + "</ul></section>",
         "ticket": '<section class="ticket"><div class="head"><h2>You say yes to every line.</h2><p>What it needs, what can wait, and what each line costs. Tick what you want done. The rest stays on the list for next time.</p></div><form class="slip" onsubmit="return false" aria-label="Example of a repair list"><b>An example. Your own jobs and prices go here.</b>' + "".join(
             f'<label class="row"><input type="checkbox"{" checked" if c else ""}><i></i><span class="job"><b>{a}</b><small>{z}</small></span><em>{w}</em></label>' for a, z, w, c in (("Front brake pads", "Nearly at the end.", "<b>Do it now</b>", 1), ("Oil and filter", "Due by the book.", "<b>Do it now</b>", 1), ("Drive belt", "Small cracks. It has some months left.", "Can wait", 0), ("Cabin air filter", "You can change this one yourself.", "Your call", 0))) + '<p class="sum" aria-live="polite">You said yes to 2 of 4.</p></form></section>',
         "bay": f'<section class="bay"><img src="{K}bay.webp" width="1600" height="1000" loading="lazy" alt="An empty repair bay in the morning, sun coming through the open door"></section>',
         "msgs": f'<section class="msgs"><div class="txt"><h2>We send you a picture of what we found.</h2><p>Then you see it yourself: what is worn, and what is still fine. Slide the line to compare.</p></div><div class="phone"><p>We took the front wheel off. This is your brake.</p><div class="cmp"><img src="{K}brake-new.webp" width="1600" height="1200" loading="lazy" alt="A new brake disc with two thick new pads on a bench"><div class="over"><img src="{K}brake-worn.webp" width="1600" height="1200" loading="lazy" alt="The same brake, rusty and grooved, with the pads worn thin"></div><span class="tag l">Yours</span><span class="tag r">New</span><input type="range" min="0" max="100" value="50" aria-label="Slide between the worn brake and a new one"></div><p>The rear ones are fine. Leave them.</p><p class="me">OK, do the front.</p><p class="fine">An example. Pictures from your own shop go here.</p></div></section>',
         "noise": '<section class="noise"><h2>What does it do?</h2><form><fieldset>' + "".join(f'<label><input type="radio" name="n" data-say="{E(z)}"{" checked" if i == 0 else ""}><span>{E(a)}</span></label>' for i, (a, z) in enumerate((
             ("Hums, louder with speed", "Often a tire that wore unevenly, sometimes a wheel bearing. Tell us if it changes when you turn."),
             ("Shakes the wheel", "If it shakes at one speed, think of a wheel out of balance. If it shakes when you brake, think of the discs."),
             ("Got loud all at once", "Most likely the exhaust: a pipe that bent, came loose or rusted through. Windows open until it is fixed."),
             ("Clunks over bumps", "A worn joint or link under the car. Say which corner it comes from, if you can hear it."),
             ("Smells sweet, runs hot", "That is coolant. Pull over, switch off and let it cool. Never open the hot cap. Then call.")))) + '</fieldset><p class="out" aria-live="polite">Often a tire that wore unevenly, sometimes a wheel bearing. Tell us if it changes when you turn.</p></form></section>',
         "does": f'<section class="does" id="work"><h2>What we do</h2><ul>{lis(T["services"])}</ul></section>',
         "ways": f'<section class="ways"><h2>{E(b.get("ways_head") or "How we do it")}</h2><ol>{lis(b.get("ways") or CAR_WAYS)}</ol></section>',
         "said": SAID, "ask": ask(b, [tuple(x) for x in b.get("faq") or CAR_Q] + [("Where are you?", f"In {b['town']}. The address goes here, with a link that opens the map.")])}
    call = f'<section class="call-us" id="call"><h2>{E(b.get("last") or "Tell us which light is on.")}</h2><a class="num" href="{tel}">{ph}</a><div class="in"><p>{n}, {E(b["town"])}{", " + E(b["state"]) if b.get("state") else ""}.<br>The address and the map go here.</p>{LK.hours(b)}</div></section>'
    js = f'<script src="{K}dash.js" defer></script><script src="{K}page.js" defer></script>'
    return v["css"], hero, "".join(P[k] for k in v["order"]) + call, js, v["d"], v["t"], pre, v["bg"]


SCENES = {"flood": (flood, FLOOD), "house": (house, HOUSE), "dash": (dash, DASH)}
TRADE = {"plumbing": [("flood", k) for k in FLOOD], "hvac": [("house", k) for k in ("snow", "pine", "hot")], "auto": [("dash", k) for k in ("claret", "olive")]}

from agency.nightly import flag_more as MORE  # noqa: E402 - needs the frame above
SCENES.update(MORE.SCENES)
TRADE.update(MORE.TRADE)


def has(look: str) -> bool:
    s, _, v = look.partition("-")                                                  # "storm" alone is the older look, "storm-slate" the flagship one
    return s in SCENES and v in SCENES[s][1]


def looks_for(trade: str) -> list:
    return [f"{s}-{k}" for s, k in TRADE.get(trade, [])]


def page(b: dict, look: str) -> str:
    scene, var = look.split("-", 1)
    T = {**W.TRADES[b["trade"]], **{k: b[k] for k in ("services", "one") if b.get(k)}}
    css, hero, body, js, d, t, pre, bg, *bar = SCENES[scene][0](b, T, var)
    return shell(b, T, look, var, css, hero, body, js, d, t, scene, pre, bg, *bar)
