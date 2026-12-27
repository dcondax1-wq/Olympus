"""Five more flagship looks for proven shops (flag.py holds the first three and the frame around them):

  decks   deck builder   pull the tape, the deck grows out of the house (sample "Long Supper")
  storm   roofer         drag your finger, the shingles go back on before the rain (sample "Gale & Daughters")
  smile   dentist        tap what you stopped eating, hear what it usually means (sample "Corner Table Dental")
  chair   barber         spin the chair, the shop wakes up (sample "Hollis"; the invented name is painted out of the pictures)
  gloss   detailer       slide the light over the paint, then the swirls are gone (sample "Low Sun")

The words are general trade knowledge. No price, time, warranty, licence, review or "free" is ever said for the shop: those are places to fill.
A hair salon has no flagship sample yet, so it keeps the older comb look.
"""
from __future__ import annotations

from agency.nightly import flag as FL
from agency.nightly import looks as LK

E = LK.E
lis = lambda xs: "".join(f"<li><h3>{E(a)}</h3><p>{E(z)}</p></li>" for a, z in xs)  # noqa: E731


def css(**k):
    return ":root{" + "".join(f"--{a}:{v};" for a, v in k.items()) + "}"


def says(T, *words) -> bool:
    """does the shop's own listing name it?"""
    t = " ".join(f"{a} {z}" for a, z in T["services"]).lower()
    return any(w in t for w in words)


def parts(b, T, ways, qs, last, own="Your real Google reviews go here, word for word."):
    """the small sections every page shares, dressed by the kit's css"""
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    where = f"In {b['town']}. The exact address goes here, with a link that opens the map." if T.get("visit") else f"In {b['town']}" + (f", {', '.join(b['towns'][:5])}" if b.get("towns") else "") + " and close by. Not sure if you are too far out? Call and ask."
    faq = [tuple(x) for x in b.get("faq") or qs] + [("Where are you?" if T.get("visit") else "Where do you work?", where)]
    return {"does": f'<section class="x xdoes" id="work"><h2>What we do</h2><ul>{lis(T["services"])}</ul></section>',
            "ways": f'<section class="x xways"><h2>{E(b.get("ways_head") or "How we do it")}</h2><ol>{lis(b.get("ways") or ways)}</ol></section>',
            "said": f'<section class="x xsaid"><h2>What people say</h2><p>{own}</p></section>',
            "ask": '<section class="x xask" id="questions"><h2>Before you call</h2><div>' + "".join(f"<details><summary>{E(a)}</summary><p>{E(z)}</p></details>" for a, z in faq) + "</div></section>",
            "call": f'<section class="x xcall" id="book"><h2>{E(b.get("last") or last)}</h2><a class="num" href="{tel}">{ph}</a><div class="in"><p>{n}, {E(b["town"])}{", " + E(b["state"]) if b.get("state") else ""}.<br>The address and the {"map" if T.get("visit") else "license and insurance numbers"} go here.</p>{LK.hours(b)}</div></section>'}


def two(K, a, z, m="1/1"):
    return "".join(f'<link rel="preload" as="image" href="{K}{f}" media="({q}-aspect-ratio: {m})" fetchpriority="high">' for f, q in ((a, "max"), (z, "min")))


def h1(b, v):
    return b.get("hero") or v["hero"]


# ------------------------------------------------------------------------------------------------ decks
DECKS = {
    "yellow": dict(faces=(("Cap", "caprasimo", "400"), ("Ins", "instrument-sans", "400 700")), bg="#20281c", hero=("How far out do you", "want to live?"), order=("open", "plan", "does", "shots", "stuff", "ways", "price", "said", "ask", "call"), css=""),
    "blue": dict(faces=(("Cap", "young-serif", "400"), ("Ins", "figtree", "300 900")), bg="#18293a", hero=("Your best room", "has no roof."), order=("does", "plan", "ways", "shots", "price", "open", "stuff", "said", "ask", "call"),
                 css=css(leaf="#1c3a55", moss="#e2e9ee", mark="#c23a12", ink="#101c27")),
}
DECK_WAYS = [("You see it on paper first", "A drawing with real sizes, so you know if the table fits."), ("Every extra has its own line", "Steps, lights, railing. Cross one out and see what it saves."), ("You say yes first", "Nothing gets dug before you know what it costs.")]
DECK_Q = [("Do I need a permit?", "For most decks joined to a house, yes. The county decides. Ask us who files it and what the fee is."), ("Can you use my old frame?", "Sometimes. Two boards come up and somebody looks. If the frame is sound, new boards on it can save real money."),
          ("When should I call for summer?", "Early. Spring fills first, and a permit takes its time.")]


def decks(b, T, var):
    v, K, (l1, l2) = DECKS[var], "../kit/decks/", h1(b, DECKS[var])
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    hero = (f'<section class="hero" id="hero" aria-label="Pull the tape and the deck grows"><div class="pin" id="pin"><picture><source media="(max-aspect-ratio: 1/1)" srcset="{K}phone-start.webp"><img id="still" src="{K}wide-start.webp" width="2016" height="1260" alt="The back of a white house with a wide glass door and one lonely concrete step down to the lawn" fetchpriority="high"></picture>'
            f'<canvas id="yard" aria-hidden="true"></canvas><header class="top"><div><a class="mark" href="#top">{n}</a><a class="tel" href="{tel}">Call {ph}</a></div></header><div class="say"><h1>{E(l1)} {E(l2)}</h1><p id="cap">Pull the tape.</p></div>'
            f'<button id="tape" type="button" role="slider" aria-label="Pull the tape to grow the deck" aria-valuemin="0" aria-valuemax="20" aria-valuenow="0" aria-valuetext="0 feet"><img src="{K}case.webp" width="360" height="360" alt="" draggable="false"><output id="feet">0 ft</output></button></div></section>')
    row = lambda a, p, c: f'<div role="row"><span role="rowheader">{a}</span><p role="cell">{p}</p><p role="cell">{c}</p></div>'  # noqa: E731
    fig = lambda f, alt, h, p: f'<figure><img src="{K}{f}.webp" loading="lazy" width="1400" height="1050" alt="{alt}"><figcaption><h2>{h}</h2><p>{p}</p></figcaption></figure>'  # noqa: E731
    P = {**parts(b, T, DECK_WAYS, DECK_Q, "Tell us about the yard."),
         "open": '<section class="open"><p>Most yards have a door nobody uses. A deck is the reason to open it.</p></section>',
         "plan": '<section class="plan" id="plan"><div class="txt"><h2>Draw yours</h2><p>Pull the red corner. Everything on the drawing is true to size, so if the table does not fit here, it will not fit outside.</p><dl><div><dt>Size</dt><dd id="p-size"></dd></div><div><dt>Floor</dt><dd id="p-area"></dd></div><div><dt>Boards, about</dt><dd id="p-boards"></dd></div><div><dt>Footings, about</dt><dd id="p-foot"></dd></div></dl><p class="fits" id="p-fits" aria-live="polite"></p></div><div class="paper"><svg id="draw" viewBox="0 0 640 600" role="img" aria-label="Plan of your deck seen from above"></svg><button id="corner" type="button" aria-label="Deck corner. Use the arrow keys to change the size."></button></div></section>',
         "price": '<section class="price"><h2>What moves the price</h2><div class="pr"><div><h3>The floor</h3><p>A bigger deck costs more, but each foot often costs a little less.</p><p class="slot">Your price per square foot goes here</p></div><div><h3>The height</h3><p>Low decks are simple. A high one needs a railing, taller posts and bracing.</p></div><div><h3>The extras</h3><p>Steps, lights, a roof of beams. Ask for each one as its own line, so you can cross one out and see what it saves.</p></div></div></section>',
         "shots": '<section class="shots" aria-label="Ideas">' + fig("table", "A small table by a lit glass door in the evening", "Level enough for a full glass.", "You notice a good frame by not noticing it. Nothing rocks, nothing rolls off.") + fig("steps", "Wide wooden steps running the full width of a deck in low sun", "Steps you sit on.", "Full width, two boards deep. At a party, that is a second row of seats.") + '</section><p class="x note-pics">Example pictures. Photos of your own decks go here.</p>',
         "stuff": '<section class="stuff"><h2>Pine or composite?</h2><div class="cmp" role="table" aria-label="Pine and composite compared"><div role="row" class="hd"><span role="columnheader"></span><b role="columnheader">Pine</b><b role="columnheader">Composite</b></div>' + row("Costs less", "On the day you buy it", "After some years of not staining") + row("Your job each spring", "Wash it. Stain it every two or three years.", "Wash it.") + row("Bare feet in July", "Warm", "Hot, if you pick a dark one") + row("In ten years", "Silver, a few cracks, some charm", "About the color you chose") + "</div></section>"}
    c = v["css"] + ".fold .top{top:26px}.note-pics{padding-block:18px!important;font-size:15px;background:var(--leaf);color:#fff}.xdoes{--b:#fff}.xways{--b:var(--moss)}.xsaid{--b:var(--leaf);--c:#fff}.xcall{--b:var(--tape)}.xcall .num{font-family:var(--d)}.xask div{margin-top:28px}.bar{grid-template-columns:1fr}.bar a{background:var(--tape)!important}@media(max-aspect-ratio:1/1){.say{top:104px}}"
    js = f'<script src="{K}decks.js" defer></script>'
    return c, hero, "".join(P[k] for k in v["order"]), js, *v["faces"], two(K, "phone-start.webp", "wide-start.webp"), v["bg"], f'<nav class="bar" aria-label="Call"><a class="call" href="{tel}">Call {ph}</a></nav>'


# ------------------------------------------------------------------------------------------------ roofers
STORM = {
    "slate": dict(faces=(("SGX", "special-gothic-expanded", "400"), ("SG", "special-gothic", "400 700")), bg="#1b2429", hero=(("Put the roof", "back on."), ("Dry", "by dark.")), order=("first", "does", "pair", "size", "layers", "ways", "said", "insure", "ask", "call"), css=""),
    "red": dict(faces=(("SGX", "big-shoulders-display", "800"), ("SG", "hanken-grotesk", "100 900")), bg="#231d1c", hero=(("Rain is coming.", "Close it up."), ("There.", "Listen to it.")), order=("does", "pair", "layers", "first", "ways", "size", "insure", "said", "ask", "call"),
                css=css(slate="#2a2120", rain="#ece6df", fog="#d8cdc3", siding="#7a4a3a", tarp="#b52a16", ink="#231a18", soft="#5b4a45") + "h1,h2{letter-spacing:-.005em}h1{font-size:clamp(3rem,8vw,9rem)}h2{font-size:clamp(2.4rem,5.4vw,5rem)}.steps li{background:#3a2d2a}.steps li:nth-child(2){background:#47372f}.steps li:nth-child(3){background:#554236}.go:hover{background:#8f1e0e}@media(max-aspect-ratio:1/1){h1{font-size:14.5vw}}"),
}
ROOF_WAYS = [("You see what we see", "Photos of your own roof, so nobody has to take our word for it."), ("Repair first, if repair is enough", "One bad spot on a sound roof is a repair. Then we say so."), ("You say yes first", "One number, on paper, before anybody climbs up with a hammer.")]
ROOF_Q = [("Can you patch it, or do I need a whole roof?", "If the shingles around the hole still bend without cracking, a patch often holds. If they snap, there is nothing solid to nail the patch to."), ("What if it rains halfway through?", "Ask that before anyone starts. Only as much roof should come off as can be closed the same day."),
          ("How long does a new one last?", "It depends on the shingle, the sun and the attic. Ask for the maker's figure and the workmanship promise in writing.")]


def storm(b, T, var):
    v, K, (a, z) = STORM[var], "../kit/storm/", h1(b, STORM[var])
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    hero = (f'<section class="hero" id="hero" aria-label="Lay the roof yourself"><div class="pin" id="pin"><picture><source media="(max-aspect-ratio: 1/1)" srcset="{K}phone-bare.webp"><img id="still" src="{K}wide-bare.webp" alt="Bare, wet roof boards at dusk with a storm over the church spires of a small town" width="2400" height="1500" fetchpriority="high"></picture><img id="done-still" alt="" hidden><canvas id="roof" aria-hidden="true"></canvas>'
            f'<header class="top"><a class="mark" href="#top"><span>{n}</span></a><a class="tel" href="{tel}">Call {ph}</a></header><div class="say"><h1><span class="a">{E(a[0])}<br>{E(a[1])}</span><span class="b" aria-hidden="true">{E(z[0])}<br>{E(z[1])}</span></h1><p class="how"><span class="a">Drag across the boards. Beat the rain.</span><span class="b" aria-hidden="true">Roof on, house dry.</span></p></div>'
            '<div class="count"><p id="tally" aria-live="off"><b id="n">0</b> <span id="of"></span></p><button id="lay" type="button">Finish it for me</button></div></div></section>')
    pit = lambda val, y, t, on="": f'<label><input type="radio" name="pitch" value="{val}"{on}><svg viewBox="0 0 60 26" aria-hidden="true"><path d="M2 24L30 {y} 58 24"/></svg>{t}</label>'  # noqa: E731
    P = {**parts(b, T, ROOF_WAYS, ROOF_Q, "Tell us what the roof is doing."),
         "first": f'<section class="first"><div class="in"><h2>Water coming in right now?</h2><div class="now"><p class="lead">Call before you climb. A wet roof is no place to stand.</p><a class="go call" href="{tel}">Call {ph}</a></div><ol class="steps"><li><h3>Move what matters, then catch the drip</h3><p>If the ceiling is bulging, put a bucket under it and stay out from beneath it. Leave the light in that room off.</p></li><li><h3>Take pictures from the ground</h3><p>Every side of the house, the yard, the shingles in the grass. Do it before anyone cleans up. Your insurer will ask.</p></li><li><h3>Sign nothing at the front door</h3><p>After a storm, trucks come from far away. A good roofer will still be here next week.</p></li></ol></div></section>',
         "pair": f'<section class="work" aria-label="Before and after"><figure class="pair" data-pair><img class="after" src="{K}flash-b.webp" loading="lazy" width="1400" height="1050" alt="New shingles stepped tightly around a brick chimney"><img class="before" src="{K}flash-a.webp" loading="lazy" width="1400" height="1050" alt="The same chimney with torn felt and loose shingles on bare boards"><button type="button" class="flip" aria-pressed="false"><span>Show how we found it</span></button><figcaption><h2>Many leaks start at the chimney.</h2><p>Wind takes shingles from the open roof. Water finds the spot where something pokes through. The old metal comes off, new metal goes in between the shingles. Example picture: your own roofs go here.</p></figcaption></figure></section>',
         "layers": f'<section class="layers"><div class="in"><div class="ltext"><h2>What is under a roof that lasts</h2><p>You will only ever see the top layer. Here are the ones you are paying for.</p></div><div class="cake"><img src="{K}layers.webp" loading="lazy" width="1600" height="1200" alt="A roof corner cut open in steps: boards, ice and water shield, felt, shingles, ridge cap"><ul><li><b>Boards</b><span>Soft ones get replaced before anything covers them.</span></li><li><b>Ice and water shield</b><span>Sticky sheet along the gutters, where winter ice pushes water uphill.</span></li><li><b>Underlayment</b><span>The raincoat under the coat. It helps if a storm ever takes shingles again.</span></li><li><b>Shingles</b><span>Nailed where the maker says, so they hold in wind.</span></li><li><b>Ridge</b><span>Caps over the peak, often with a vent below so summer heat gets out of the attic.</span></li></ul></div></div></section>',
         "size": '<section class="size" id="size"><div class="in"><h2>How a roof is priced</h2><p class="lead">Roofers count in squares. One square covers ten feet by ten. Know your number before anybody gives you theirs.</p><form class="calc" onsubmit="return false"><div class="ask"><label for="fp">Ground floor of your house <output id="fpv" for="fp">1,400 sq ft</output></label><input id="fp" type="range" min="700" max="3200" step="50" value="1400"><fieldset><legend>How steep is it?</legend>'
                 + pit("1.054", "14.700", "Walkable") + pit("1.158", "8", "Normal", " checked") + pit("1.302", "1.500", "Steep") + '</fieldset></div><div class="ans"><p class="big"><b id="sq">20</b> squares</p><div class="stack" id="stack" aria-hidden="true"></div><p id="more"></p><p class="slot">Your price per square goes here.</p></div></form><p class="fine">A close guess with a tenth added for cuts. A real measure comes before a real price.</p></div></section>',
         "insure": '<section class="insure"><div class="in two"><h2>If insurance is paying</h2><div class="cols"><div><h3>Good to have</h3><ul><li>Photos of the damage, slope by slope</li><li>A written list of what it takes to fix it</li><li>The date of the storm</li></ul></div><div><h3>Good to know</h3><ul><li>The claim is yours to file.</li><li>Only the insurer decides what is covered.</li><li>If somebody offers to make your deductible disappear, close the door.</li></ul></div></div></div></section>'}
    c = v["css"] + f".xdoes{{--b:#f3f6f6}}.xways{{--b:var(--fog)}}.xsaid{{--b:var(--rain)}}.xask{{--b:var(--rain)}}.size .slot{{background:var(--slate);color:#fff}}.xask div{{margin-top:40px}}.xcall{{--c:#fff;background:linear-gradient(90deg,var(--slate) 30%,color-mix(in srgb,var(--slate) 45%,transparent)),url({K}macro.webp) center/cover;background-color:var(--slate)}}.xcall .num{{font-family:var(--h);font-size:clamp(35px,8.6vw,130px)}}.bar{{grid-template-columns:1fr}}@media(min-width:900px){{.xask{{display:grid;grid-template-columns:1fr 1.6fr;column-gap:6vw}}}}"
    js = f'<script src="{K}roof.js" defer></script>'
    return c, hero, "".join(P[k] for k in v["order"]), js, *v["faces"], two(K, "phone-bare.webp", "wide-bare.webp"), v["bg"], f'<nav class="bar" aria-label="Call"><a class="go call" href="{tel}">Call {ph}</a></nav>'


# ------------------------------------------------------------------------------------------------ dentists
SMILE = {
    "blue": dict(faces=(("Young", "young-serif", "400"), ("Figtree", "figtree", "300 900")), bg="#07235a", hero=("What have you", "stopped eating?"), order=("does", "first", "nervous", "plates", "hurt", "ways", "said", "ask", "when", "call"), css=""),
    "green": dict(faces=(("Young", "gabarito", "400 900"), ("Figtree", "hanken-grotesk", "100 900")), bg="#0d3328", hero=("Bite into", "something again."), order=("nervous", "does", "ways", "first", "hurt", "plates", "said", "ask", "when", "call"),
                  css=css(deep="#0d3328", sky="#d6e9dd", linen="#f1f7f2", apple="#b03a12", leaf="#17503c", ink="#10271f") + "h1,h2{font-weight:650;letter-spacing:-.035em}.first time,.when small{color:#17604c!important}.first li::before{background:#b4d3c2}.first li::after{background:#17604c}.when button[aria-pressed=true]{background:#17604c}.when [aria-pressed=true] small{color:#fff!important}.btn:hover{background:#8d2c0b}"),
}
DENT_WAYS = [("You talk first", "What bothers you, and since when. Before anybody looks."), ("You see it too", "The pictures are on a screen in front of you, not only in front of us."), ("You decide", "What needs doing now, what can wait, and what each choice means.")]
DENT_Q = [("It has been years. Will you tell me off?", "Say it on the phone, so the first visit gets enough time. You are not the only one."), ("What should I bring?", "A list of the medicines you take, your insurance card if you have one, and older X-rays if you can get them."), ("Do you take my insurance?", "Have the card in your hand when you call, and ask before the visit. Plans change every year.")]


def smile(b, T, var):
    v, K, (l1, l2) = SMILE[var], "../kit/smile/", h1(b, SMILE[var])
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    food = "".join(f'<button class="food" data-k="{k}"><span>{t}</span></button>' for k, t in (("ice", "Ice water"), ("cake", "Cake"), ("tea", "Tea"), ("apple", "An apple")))
    hero = (f'<section class="still hero" aria-label="A breakfast table. Tap what you stopped eating."><div class="world"><img class="plate" src="{K}table.webp" srcset="{K}table-s.webp 1100w, {K}table.webp 1960w" sizes="(max-aspect-ratio:19/20) 236vw, 105vw" width="1960" height="1680" alt="A sunlit table with a blue linen cloth: a glass of ice water, a strawberry cake, a red apple and a cup of tea" fetchpriority="high" draggable="false"><canvas class="steam" aria-hidden="true"></canvas>{food}</div>'
            f'<div class="bar"><a class="name" href="#top">{n}</a><nav aria-label="Page"><a href="#work">What we do</a><a href="#questions">Questions</a><a href="#book">Hours</a></nav><a class="tel" href="{tel}">{ph}</a></div>'
            f'<div class="say"><h1>{E(l1)} {E(l2)}</h1><p>Tap it. Hear what it usually means.</p></div><div class="card" hidden tabindex="-1"><h2></h2><p class="why"></p><p class="fix"></p><p class="cost"></p><div class="acts"><a class="btn" href="{tel}">Call {ph}</a><button class="btn line back" type="button">Back to the table</button></div></div></section><script src="{K}lay.js"></script>')
    P = {**parts(b, T, DENT_WAYS, DENT_Q, "Call. Say which tooth."),
         "first": '<section class="first" id="first"><h2>What a first visit looks like</h2><ol><li><time>First</time><div><h3>You sit down and talk</h3><p>What hurts, what you are afraid of, how long it has been. If it has been nine years, say nine years.</p></div></li><li><time>Then</time><div><h3>Somebody looks</h3><p>At your teeth and gums, often with a few pictures.</p></div></li><li><time>After</time><div><h3>A cleaning, if your gums are ready</h3><p>If they need something else first, ask why.</p></div></li><li><time>Last</time><div><h3>A list to take home</h3><p>What needs doing now, what can wait, and what each line costs. You can sleep on it.</p></div></li></ol></section>',
         "nervous": f'<section class="nervous" id="nervous"><img src="{K}low.webp" width="1500" height="1100" loading="lazy" decoding="async" alt="The apple close up with a bite taken out of it, morning garden behind"><div class="copy"><h2>If you hate the dentist, start here.</h2><p>Say it on the phone. It changes how the visit is planned.</p><p>Agree on a stop sign before anything starts, such as a raised hand.</p><p>Ask if you can come once just to talk, or bring somebody.</p><a class="btn" href="{tel}">Call and say you are nervous</a></div></section>',
         "plates": f'<section class="plates"><h2>A chip, and then no chip</h2><div class="row"><figure><img src="{K}chipped.webp" width="760" height="620" loading="lazy" decoding="async" alt="A teacup with a chip in its rim, on a white plate"><figcaption>Before<small>Your real photo goes here, with the patient\'s written yes</small></figcaption></figure><figure><img src="{K}whole.webp" width="760" height="620" loading="lazy" decoding="async" alt="The same teacup, whole again"><figcaption>After<small>Same light, same angle</small></figcaption></figure></div></section>',
         "hurt": f'<section class="hurt"><div><h2>Broke one tonight?</h2><p>Keep the piece moist, in milk if you have some, and call. If your face swells and it is hard to breathe or swallow, go to the emergency room or call 911.</p></div><a class="btn call" href="{tel}">{ph}</a></section>',
         "when": '<section class="visit" id="visit"><h2>When do you eat breakfast?</h2><p>Pick what suits you, so you have the sentence ready when you call.</p><div class="when" role="group" aria-label="When suits you">' + "".join(f'<button type="button" data-w="{w}">{t}<small>{s}</small></button>' for w, t, s in (("early, before work", "Before work", "Early"), ("in the middle of the morning", "Mid-morning", "Calm"), ("around lunch", "Around lunch", "Noon"), ("after school", "After school", "Late"))) + '</div><p class="said" aria-live="polite"></p></section>',
         "call": parts(b, T, DENT_WAYS, DENT_Q, "Call. Say which tooth.")["call"] + f'<div class="end"><img src="{K}after.webp" width="1764" height="900" loading="lazy" decoding="async" alt="The same table after breakfast: water drunk, tea finished, a bite out of the cake and the apple"></div>'}
    c = v["css"] + ".xdoes{--b:#fff}.xways{--b:var(--linen)}.xsaid{--b:var(--sky)}.xask{--b:#fff}.xask div{margin-top:30px}.xcall{--b:var(--deep);--c:#fff}.xcall .num{font-family:Young,serif}.end img{height:clamp(300px,42vw,720px)}.bar .name{min-height:44px;display:flex;align-items:center}@media(max-width:949px),(max-aspect-ratio:19/20){.bar{padding-top:32px!important}.say{top:clamp(88px,12.5svh,160px)}}@media(max-width:379px){.food span{font-size:12.5px;padding:7px 8px}}.thumb{grid-template-columns:1fr!important}.note{color:#fff}"
    js = f'<script src="{K}site.js" defer></script>'
    pre = f'<link rel="preload" as="image" href="{K}table.webp" imagesrcset="{K}table-s.webp 1100w, {K}table.webp 1960w" imagesizes="(max-aspect-ratio:19/20) 236vw, 105vw" fetchpriority="high">'
    return c, hero, "".join(P[k] for k in v["order"]), js, *v["faces"], pre, v["bg"], f'<div class="thumb"><a class="b call" href="{tel}">Call {ph}</a></div>'


# ------------------------------------------------------------------------------------------------ barbers
CHAIR = {
    "ox": dict(faces=(("Expanded", "stint-expanded", "400"), ("Franklin", "libre-franklin", "100 900")), bg="#050706", hero=("Turn the chair.", "Open the shop."), order=("one", "does", "ways", "towel", "mirrors", "counter", "calls", "ask", "call", "last"), css=""),
    "green": dict(faces=(("Expanded", "archivo", "100 900"), ("Franklin", "archivo", "100 900")), bg="#050706", hero=("Take a spin.", "Then sit down."), order=("does", "one", "mirrors", "calls", "ways", "counter", "towel", "ask", "call", "last"),
                  css=css(ox="#14614a", ox2="#0b3a2c", stone="#e8e4d8", tile="#0b2a21") + "h1,h2{font-weight:820;letter-spacing:-.045em}.bar .name{font-weight:700}.btn:hover{background:#0f4d3a}.btn{box-shadow:none}.xcall{background-image:none!important}"),
}
CUT_WAYS = [("Say how short", "The number, a photo, or show it with your fingers."), ("We ask before we go shorter", "Hair does not go back on."), ("You look before you stand up", "Front, sides, back. What you see gets fixed in the chair.")]
CUT_Q = [("Do I need an appointment?", "Call and ask how today looks. Then you do not drive for nothing."), ("What if I am running late?", "Call. It is easier to move one name than to guess."), ("Do you cut children's hair?", "Call and ask for a quiet hour. Bring something to look at.")]


def chair(b, T, var):
    v, K, (l1, l2) = CHAIR[var], "../kit/chair/", h1(b, CHAIR[var])
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    hero = (f'<section class="stage hero" aria-label="A barber chair you can turn"><div class="still" data-awake="0"><img class="poster" src="{K}dark.webp" alt="A red leather barber chair under a single lamp in a dark, green-tiled shop" width="2024" height="1496" fetchpriority="high" draggable="false"><img class="poster lit" alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" width="2024" height="1496" draggable="false" data-src="{K}lit.webp"><canvas class="live" aria-hidden="true"></canvas><div class="turn" role="slider" tabindex="0" aria-label="Turn the barber chair" aria-valuemin="0" aria-valuemax="359" aria-valuenow="30"></div>'
            f'<div class="bar"><a class="name" href="#top">{n}</a><nav aria-label="Page"><a href="#work">What we do</a><a href="#questions">Questions</a><a href="#book">Hours</a></nav><a class="tel" href="{tel}">{ph}</a></div><div class="say"><h1>{E(l1)}<br>{E(l2)}</h1></div>'
            f'<div class="morning"><p>Good morning. Take a seat.</p><a class="btn" href="{tel}">Call for a time</a></div><p class="hint" aria-hidden="true"><svg viewBox="0 0 64 20"><path d="M2 8c14 11 46 11 60 0M2 8l1 8M2 8l8 1M62 8l-1 8M62 8l-8 1"/></svg><span>Drag to turn</span></p></div></section><script src="{K}lay.js"></script>')
    P = {**parts(b, T, CUT_WAYS, CUT_Q, "Call and ask for a time."),
         "does": '<section class="prices" id="work"><h2>What we do</h2><dl>' + "".join(f'<div><dt>{E(a)}<small>{E(z)}</small></dt><dd class="m">Your price</dd></div>' for a, z in T["services"]) + '</dl><p>Your own prices go here, next to each line.</p></section>',
         "one": f'<section class="one"><img src="{K}leather.webp" alt="Close view of the chair: buttoned red leather, a carved wooden arm and nickel fittings" width="1200" height="1400" loading="lazy" decoding="async"><div class="copy"><h2>Bring a picture. Or a complaint.</h2><p>A photo of hair like yours helps. If you have none, say what annoyed you about the last cut. That usually says more.</p><p>Then sit back.</p></div></section>',
         "towel": f'<section class="towel" id="towel"><div class="pic"><img src="{K}steamer.webp" alt="A polished steel towel steamer on the marble counter" width="1500" height="1700" loading="lazy" decoding="async"></div><div class="copy"><h2>A shave starts with a hot towel.</h2><ol><li><b>Heat</b>The beard goes soft and your shoulders come down.</li><li><b>Lather</b>Warm, worked in with a brush.</li><li><b>With the grain</b>Closer only where you want it closer.</li><li><b>Cold</b>A cold towel at the end, and you are awake.</li></ol></div></section>' if says(T, "shav", "towel") else "",
         "calls": f'<section class="x xways xcalls"><h2>Not sure what to say?</h2><ol>{lis(T["calls"][:3])}</ol></section>',
         "mirrors": '<section class="mirrors"><h2>Before you sat down, and after.</h2><div class="pair"><figure><div class="glass"><p>Your before photo goes here</p></div><figcaption>Before</figcaption></figure><figure><div class="glass"><p>Your after photo goes here</p></div><figcaption>After</figcaption></figure><figure class="wide"><div class="glass"><p>Your real Google reviews go here, word for word.</p></div><figcaption>What people say</figcaption></figure></div></section>',
         "counter": f'<section class="counter"><img src="{K}counter.webp" alt="Rolled white towels and glass tonic bottles along the counter in morning light" width="2000" height="1100" loading="lazy" decoding="async"></section>',
         "last": f'<section class="last"><button class="lamp" type="button" aria-pressed="true"><img src="{K}dark.webp" alt="The shop at closing time, one lamp still on over the empty chair" width="2024" height="1496" loading="lazy" decoding="async"><span>Last one out gets the light</span></button></section>'}
    fr = "@font-face{font-family:Condensed;src:url(../kit/fonts/" + ("stint-condensed" if var == "ox" else "archivo") + ".woff2) format('woff2');font-weight:100 900;font-display:swap}"
    c = fr + v["css"] + ".prices dl div{grid-template-columns:1fr auto}.xways{--b:#0a0d0b}.xask{--b:var(--stone);--c:var(--ink)}.xask div{margin-top:30px}.xcall{background:var(--ox2) radial-gradient(120% 90% at 70% 0,#8d1a16,#560c0b 70%);--c:#fff}.xcall .num{font-family:Condensed,serif}.bar .name{min-height:44px;display:flex;align-items:center}.hint{padding:0 12px}.xcalls{--b:var(--tile);--c:#fff}.prices dt small{display:block;font:400 17px/1.45 Franklin,sans-serif;letter-spacing:0;color:#4a463e;max-width:34em;padding:6px 0 12px}.thumb{grid-template-columns:1fr!important}.note{color:#fff}"
    js = f'<script src="{K}site.js" defer></script>'
    return c, hero, "".join(P[k] for k in v["order"]), js, *v["faces"], f'<link rel="preload" as="image" href="{K}dark.webp" fetchpriority="high">', v["bg"], f'<div class="thumb"><a class="b call" href="{tel}">Call {ph}</a></div>'


# ------------------------------------------------------------------------------------------------ detailers
GLOSS = {
    "white": dict(faces=(("Anybody", "anybody", "100 900", "font-stretch:50% 150%;"), ("Albert", "albert-sans", "100 900")), bg="#000", hero=("Every swirl shows in the right light.", "Now the light has nothing to catch."), order=("told", "water", "does", "pairs", "ways", "said", "ask", "call"), css=""),
    "red": dict(faces=(("Anybody", "familjen-grotesk", "400 700"), ("Albert", "familjen-grotesk", "400 700")), bg="#000", hero=("Black paint tells on you.", "Now it keeps quiet."), order=("does", "pairs", "told", "ways", "water", "said", "ask", "call"),
                css="h1,h2,.big,.mark{font-weight:600!important;letter-spacing:-.045em!important}h1{font-size:clamp(2.7rem,6.6vw,7.6rem)}.go{background:#e01f17;color:#fff}.go:hover{background:#b8140e}.thumb .go{background:#d11a12}"),
}
SHINE_WAYS = [("We look at the paint first", "In good light, together with you, before anybody names a job."), ("The smaller job, if it will do", "Not every car needs machines. Then you hear that too."), ("You know the price before we start", "The size of the car and the state of the paint set it.")]
SHINE_Q = [("Will the swirls come back?", "Only if they are put back. Skip the brush wash, use a clean mitt, and dry with a soft towel."), ("My car is white. Is it worth it?", "You see it less, but you feel it: clean paint is smooth, and it washes faster."),
           ("How long can it wait after new paint?", "Fresh paint from a body shop needs time to harden before anybody polishes or coats it. Ask the shop that sprayed it.")]


def gloss(b, T, var):
    v, K, (before, after) = GLOSS[var], "../kit/gloss/", h1(b, GLOSS[var])
    tel, ph, n = f'tel:+1{b["phone10"]}', E(b["phone"]), E(b["name"])
    hero = (f'<section class="hero" aria-label="Slide the light over the car"><picture id="still"><source media="(max-aspect-ratio: 1/1)" srcset="{K}car-p.webp" width="1400" height="1950"><img src="{K}car-w.webp" width="1920" height="1200" alt="A whole black car in a dark studio. One long light draws its lines." fetchpriority="high"></picture><canvas id="car" tabindex="0" role="img" aria-label="A black car. Slide the long light over the paint with your finger, the mouse or the arrow keys."></canvas>'
            f'<header class="bar"><a class="mark" href="#top">{n}</a><nav aria-label="Page"><a href="#work">What we do</a><a href="#questions">Questions</a><a href="#book">Hours</a></nav></header><div class="say"><h1><span class="before">{E(before)}</span><span class="after" id="after" aria-hidden="true">{E(after)}</span></h1></div>'
            f'<div class="act"><p class="hint"><i></i><span data-after="This is what polishing does">Slide the light across the paint</span></p><a class="go call" href="{tel}">{ph}</a></div></section>')
    sp = lambda c, i0, i1, w, h, a0, a1, lab, tags="": f'<div class="{c}" data-split style="--x:50%"><img src="{K}{i1}.webp" width="{w}" height="{h}" loading="lazy" alt="{a1}"><div class="over"><img src="{K}{i0}.webp" width="{w}" height="{h}" loading="lazy" alt="{a0}"></div>{tags}<input type="range" min="0" max="100" value="50" aria-label="{lab}"></div>'  # noqa: E731
    P = {**parts(b, T, SHINE_WAYS, SHINE_Q, "Tell us about the car."),
         "told": '<section class="told"><p class="big">Those hairlines come from car washes. A dirty brush, a dry towel, years of Saturdays. Nobody sees them in the shade. In the evening, with the sun low, they are all you see.</p><div class="two"><p>Wax can hide them for a while. Polishing takes them out: a very thin layer of clear coat is leveled until the scratches are gone.</p><p>After that it is about keeping it so: a clean mitt, a soft towel, and no brushes.</p></div></section>',
         "water": '<section class="water" id="water" aria-label="Paint with and without protection">' + sp("pour", "beads", "bare", 1600, 1000, "Water standing in tight round beads on coated black paint", "Water lying flat in wide patches on bare black paint", "Slide between protected paint and bare paint", '<span class="tag l">Protected</span><span class="tag r">Bare paint</span>') + '<div class="cap"><h2>Rain lands. It just doesn’t stay.</h2><p>On protected paint, water stands up in beads and rolls off, and takes a good part of the dirt along. You still wash the car. It is just less work.</p></div></section>' if says(T, "coat", "ceramic", "wax", "seal", "protect") else "",
         "pairs": '<section class="work"><h2>Drag the line. Same car, same light.</h2><div class="pairs"><figure>' + sp("pair", "door-before", "door-after", 1200, 882, "A black fender full of swirls around the light", "The same fender polished, one clean line of light", "Slide between before and after, fender") + '<figcaption><b>Fender.</b> Swirls on one side, polished paint on the other.</figcaption></figure><figure>' + sp("pair", "wheel-before", "wheel-after", 1000, 1000, "A wheel brown with brake dust", "The same wheel, clean", "Slide between before and after, wheel") + '<figcaption><b>Wheel.</b> Brake dust bakes on. It comes off again.</figcaption></figure></div><p class="slot">Example pictures. Your own cars go here.</p></section>'}
    P["call"] = f'<section class="book" id="book"><picture><source media="(max-aspect-ratio: 1/1)" srcset="{K}rear-p.webp" width="1100" height="1700"><img src="{K}rear-w.webp" width="1920" height="1200" loading="lazy" alt="The same black car from behind, tail lights on, leaving the studio"></picture><div class="card">' + P["call"].replace('<section class="x xcall" id="book">', '<div class="xcall">').replace("</section>", "</div>") + "</div></section>" + '<p class="credit">Car model: “Car Concept” by Eric Chadwick, Darmstadt Graphics Group, CC BY 4.0, repainted and re-lit.</p>'
    c = v["css"] + ".fold .bar{position:absolute}.xdoes{--b:#0b0d0f}.xsaid{--b:#0b0d0f}.xask div{margin-top:26px}.card{background:linear-gradient(rgba(0,0,0,.72),rgba(0,0,0,.45) 70%,transparent);min-height:100%;width:100%;max-width:none}.card .xcall{max-width:880px}.xcall .num{font-family:var(--wide);font-stretch:100%;font-weight:300;font-size:clamp(38px,8vw,112px)}.credit{color:#b4bdc5}#thumb{grid-template-columns:1fr}#thumb a.go{border:0;background:#fff;color:#000}"
    js = f'<script src="{K}light.js" defer></script><script src="{K}site.js" defer></script>'
    return c, hero, "".join(P[k] for k in v["order"]), js, *v["faces"], two(K, "car-p.webp", "car-w.webp"), v["bg"], f'<div class="thumb" id="thumb"><a class="go call" href="{tel}">Call {ph}</a></div>'


SCENES = {"decks": (decks, DECKS), "storm": (storm, STORM), "smile": (smile, SMILE), "chair": (chair, CHAIR), "gloss": (gloss, GLOSS)}
TRADE = {"decks": [("decks", k) for k in DECKS], "roofing": [("storm", k) for k in STORM], "dental": [("smile", k) for k in SMILE], "barber": [("chair", k) for k in CHAIR], "detailing": [("gloss", k) for k in GLOSS]}
assert FL  # the frame (shell, FONT) lives there
