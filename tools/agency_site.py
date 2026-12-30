"""The agency's OWN public website (agency/launch/): home, work, services, prices, questions, contact, privacy, and one local page per town.
Rebuilt 2026-12-26 (lane a-site): one brand (launch/brand.css), one film-like street in the hero (launch/street.js), light and dark.

    python tools/agency_site.py                 writes the pages into tools/web_public/agency/launch/ (links to ../demos/<id>/)
    python tools/agency_site.py --shots         first takes a phone picture of every demo site (launch/img/demo-<id>.webp, needs Playwright)
    python tools/agency_site.py --intake FILE   a message from the contact form -> the intake file (JSON on screen) the agency tools read
    (tools/site_factory.py --export <dir> calls build_files(prefix="") and puts it at the neutral host's root)

One place for each fact: name, phone, email = agency/showcase/brand.json; prices and terms = agency/pricebook.json; demos = the folders in
agency/demos/. (Today: $1,500 + $79 a month, or $149 a month for 12 months, then the $79 care plan.) Honest by construction: no reviews, clients, results or promises. While the name is still "Your Studio" every page is noindex
and says calmly that phone and email are on their way. Local pages use real counts from the leads (OpenStreetMap).
Hand-written files that live next to the generated pages and are never deleted: brand.css, site.css, site.js, street.js, fonts/, img/.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import site_factory as F  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public", "agency")
OUT = os.path.join(WEB, "launch")
OFFERS = os.path.join(WEB, "offers", "offers.json")
BOOK = os.path.join(ROOT, "agency", "pricebook.json")
BRAND = os.path.join(WEB, "showcase", "brand.json")
DEMOS = os.path.join(WEB, "demos")
ASSETS = ["brand.css", "site.css", "site.js", "street.js", "fonts/bricolage.woff2", "fonts/instrument.woff2", "fonts/OFL.txt"]

TRADE = {  # factory niche -> (plural for page titles, singular kind, what their customers look for first)
    "food": ("restaurants and cafes", "restaurant", ["Today's hours", "The menu", "A phone number to order or book", "Directions and parking"]),
    "beauty": ("salons and barbers", "salon", ["Prices or a service list", "How to book", "Hours", "Photos of the work"]),
    "health": ("health practices", "practice", ["Whether you take new patients", "Which insurance to ask about", "Hours", "Directions"]),
    "auto": ("auto shops", "shop", ["What you fix", "Hours", "A phone number that is answered", "Directions"]),
    "gym": ("gyms and studios", "gym", ["Class times", "How to try it", "What membership costs", "Directions"]),
    "trades": ("contractors", "contractor", ["The jobs you take", "The area you cover", "A fast way to ask for a quote", "Photos of past work"]),
    "services": ("local services", "service", ["What you do", "How to book", "Hours", "Directions"]),
    "pro": ("professional offices", "office", ["What you help with", "How to set up a first call", "Hours", "Directions"]),
    "retail": ("shops", "shop", ["Hours", "What you carry", "A phone number to ask about stock", "Directions"]),
}
WHY = {  # one true, trade-specific paragraph per local page
    "food": "Hungry people decide fast. If the hours or the menu take two taps to find, they pick the next place on the map. So hours and menu come first, and the phone number is always under the thumb.",
    "beauty": "People choose a chair by the work and the price. A short list of services, a few of your own photos and one clear way to book do more than any slogan.",
    "health": "A new patient wants to know three things before calling: do you see people like me, when are you open, and how do I get in. The site answers those before it says anything else.",
    "auto": "Nobody shops for a mechanic on a good day. The site says what you fix and when you are open, then gets out of the way of the phone number.",
    "gym": "Trying a new gym takes nerve. Class times, a price and an easy first visit take most of the worry out of it.",
    "trades": "The first contractor who answers often gets the job. The site shows the work you take, where you go, and a quote form short enough to fill in from a driveway.",
    "services": "People looking for a local service want to know if you do the exact thing they need and when you can do it. That goes at the top, in their words.",
    "pro": "Hiring a professional starts with a phone call. The site says who you help and makes the first call feel easy.",
    "retail": "Before driving over, people check two things: are you open, and do you have it. The site answers both.",
}
TRADE_DEMO = {"food": ("restaurant", "cafe", "bakery"), "beauty": ("barber", "medspa", "med-spa"), "health": ("dentist",), "auto": ("autorepair", "auto-repair", "auto", "detailer"), "gym": ("gym",),
              "trades": ("hvac", "roofer", "contractor", "landscaping"), "services": ("groomer", "pet-groomer", "detailer"), "pro": ("law", "law-office", "estate"), "retail": ("bakery", "shed")}
KINDS = [  # the word in an intake file or a link (?trade) -> its niche, its own sample first; anything else falls back to the niche's words
    ("plumber", "trades", "plumber hvac"), ("hvac", "trades", "hvac"), ("roofer", "trades", "roofer"), ("electrician", "trades", "hvac contractor"), ("contractor", "trades", "contractor roofer"), ("landscaper", "trades", "landscaping"),
    ("restaurant", "food", "restaurant"), ("cafe", "food", "cafe restaurant"), ("bakery", "food", "bakery restaurant"), ("barber", "beauty", "barber"), ("salon", "beauty", "barber medspa"), ("med spa", "beauty", "medspa med-spa"),
    ("dentist", "health", "dentist"), ("clinic", "health", "dentist"), ("auto repair shop", "auto", "autorepair auto-repair auto detailer"), ("car detailer", "auto", "detailer"), ("gym", "gym", "gym"), ("pet groomer", "services", "groomer pet-groomer"),
    ("law office", "pro", "law law-office lawoffice"), ("real estate agent", "pro", "estate"), ("shop", "retail", "bakery"), ("service", "services", "detailer"),
]
WEIGHT = {"trades": 3, "health": 3, "beauty": 2, "auto": 2, "gym": 2, "pro": 2, "services": 1, "food": 1, "retail": 0.5}
DEMO_WORDS = {  # the demos that existed before tonight; a new demo folder brings its own words (its <title> and description)
    "restaurant": ("Restaurant", "Carry a lantern over dinner, then book a table."), "roofer": ("Roofer", "Drag the storm off the roof, then ask for a check."),
    "detailer": ("Car detailer", "Rub the paint to a shine with your finger."), "estate": ("Real estate", "Walk through the home room by room."),
    "shed": ("Shed builder", "Build a shed and watch the price change."),
    "dentist": ("Dentist", "Tap the tooth that hurts, then book."), "hvac": ("Heating and air", "Turn the thermostat and see why one room stays cold."), "barber": ("Barber", "Drag the clippers across, then book a chair."),
    "cafe": ("Cafe", "Pour your own latte art and save the cup."), "landscaping": ("Landscaper", "Slide through the year and watch the garden change."), "gym": ("Gym", "Load the bar, get your warm-up sets, see the timetable."),
    "bakery": ("Bakery", "Bake a loaf, see what is out of the oven, order pickup."), "autorepair": ("Auto repair", "Take the brake apart and see what each part costs."), "contractor": ("Contractor", "Watch sixteen weeks of building go by, then rough out a budget."),
    "groomer": ("Pet groomer", "Wash, dry and trim a muddy dog."), "law": ("Law office", "Turn a legal clause into one plain sentence."), "medspa": ("Med spa", "Go down through the skin and see how deep each treatment works."),
}


ONE = {"restaurants and cafes": "restaurant or cafe", "shops": "shop", "contractors": "contractor", "auto shops": "auto shop", "salons and barbers": "salon or barber", "health practices": "health practice",
       "gyms and studios": "gym or studio", "professional offices": "professional office", "local services": "local service"}   # "1 contractor", never "1 contractors"
SKIP_DEMOS = set()                                 # a demo named here stays off our own site


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def usd(n) -> str:
    return f"${n:,.0f}"


def _j(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def town_trades(sites):
    """one page per town; its trade = the best mix of how many no-website businesses of that trade the town has and how likely they
    are to buy (trades / health first), spread so the 16 pages don't all say 'restaurants' (near-duplicate pages help nobody)"""
    by = defaultdict(Counter)
    for s in sites:
        by[s["town"]][s["niche"]] += 1
    used, out = Counter(), []
    for town, c in sorted(by.items(), key=lambda kv: -sum(kv[1].values())):
        best = max(c, key=lambda n: (c[n] * WEIGHT.get(n, 1) / (1 + 1.5 * used[n]) if c[n] >= 2 else -1, c[n]))
        used[best] += 1
        out.append((town, best, c[best], sum(c.values()), c))
    return out


def demos():
    """[(id, label, line, picture)] every demo folder with an index.html, the strongest first. Words, best first: a "demos" list in
    demos/summary.json ([{"id" or "slug", "label", "line"}]), the table above, the page's own description. Picture: ours (--shots),
    else the demo's own thumb, else the gallery's still; a folder with none is left out. The gallery's order (summary.json) comes first.
    Nothing here needs editing when a demo is added."""
    out = []
    try:
        x = _j(os.path.join(DEMOS, "summary.json")).get("demos")
        told = {str(i.get("id") or i.get("slug")): i for i in x if isinstance(i, dict)} if isinstance(x, list) else {}
    except (OSError, ValueError):
        told = {}
    for d in sorted(os.listdir(DEMOS)):
        p = os.path.join(DEMOS, d, "index.html")
        if d in SKIP_DEMOS or not re.fullmatch(r"[a-z0-9-]+", d) or not os.path.isfile(p):
            continue
        pic = f"img/demo-{d}.webp" if os.path.isfile(os.path.join(OUT, "img", f"demo-{d}.webp")) else next((f"../demos/{d}/{x}" for x in ("thumb.webp", "thumb.jpg", "poster.webp", "poster.jpg") if os.path.isfile(os.path.join(DEMOS, d, x))), "")
        i = told.get(d) or {}
        if not pic and re.fullmatch(r"cards/[a-z0-9-]+\.webp", str(i.get("phone"))) and os.path.isfile(os.path.join(DEMOS, i["phone"])):
            pic = f"../demos/{i['phone']}"
        if not pic:
            continue
        i = {**i, "label": i.get("label") or i.get("trade")}
        if i.get("label") and (i.get("line") or i.get("what")):
            out.append((d, str(i["label"])[:40], str(i.get("line") or i.get("what"))[:110], pic))
            continue
        if d in DEMO_WORDS:
            out.append((d, *DEMO_WORDS[d], pic))
            continue
        with open(p, encoding="utf-8") as f:
            t = f.read()
        m = re.search(r'<meta name="description" content="([^"]+)"', t)
        line = html.unescape(m.group(1)) if m else "Open it on your phone."
        line = re.split(r"(?<=[.!?])\s", re.sub(r"^(sample|demo|fictional)[^.:]*[.:]\s*", "", line, flags=re.I))[0][:110]
        out.append((d, d.replace("-", " ").capitalize().replace("Hvac", "Heating and air").replace("Medspa", "Med spa"), line, pic))
    order = ["restaurant", "roofer", "detailer", "dentist", "hvac", "barber", "cafe", "landscaping", "gym", "bakery"]
    gallery = list(told)
    return sorted(out, key=lambda x: (0, gallery.index(x[0]), x[0]) if x[0] in gallery else (1, order.index(x[0]) if x[0] in order else 50 + (x[0] == "shed"), x[0]))


# ------------------------------------------------------------------------------------------------ the facts
class Ctx:
    def __init__(self, cfg, prefix, base):
        b = _j(BRAND)
        pick = lambda *v: next((str(x).strip() for x in v if str(x or "").strip()), "")  # noqa: E731
        self.name = pick(cfg.get("agency_name"), b.get("name"), "Your Studio")
        self.named = self.name.lower() not in ("your studio", "your agency")
        ph, em = pick(cfg.get("phone_label"), cfg.get("phone"), b.get("phone")), pick(cfg.get("agency_email"), b.get("email"))
        self.phone = "" if re.search(r"555-?01\d\d", ph) else ph
        self.t = F.tel(self.phone)
        self.phone = self.phone if self.t else ""
        self.sms = "" if re.search(r"555-?01\d\d", str(b.get("sms") or "")) else (b.get("sms") or self.phone)
        self.email = "" if re.search(r"@example\.|yourdomain", em) else em
        self.hours = b.get("hours") or ""
        self.week = b.get("week") or []
        self.prefix = prefix                      # '../' in the preview (the demos are next door), '' on the neutral host
        self.base = (base or "https://PUBLIC_BASE/").rstrip("/") + "/"
        self.book = _j(BOOK)
        self.pk = {p["id"]: p for p in self.book["packages"]}
        self.v = {}
        for a in ASSETS:                          # keep the ?v= the version tool has set on the published pages
            self.v[a] = 1
        try:
            with open(os.path.join(OUT, "index.html"), encoding="utf-8") as f:
                for n, v in re.findall(r"([a-z.]+)\?v=(\d+)", f.read()):
                    if n in self.v:
                        self.v[n] = int(v)
        except OSError:
            pass

    def u(self, a):
        return f"{a}?v={self.v[a]}"


MARK = ('<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><path d="M3 4h24" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/>'
        '<path d="M9 4v5M21 4v5" stroke="currentColor" stroke-width="2.2"/><rect class="lit" x="4" y="9" width="22" height="17" rx="4"/><path d="M9.5 17.5h11" stroke="#fff" stroke-width="3" stroke-linecap="round"/></svg>')
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%230a0e17'/%3E"
        "%3Crect x='6' y='10' width='20' height='14' rx='3.5' fill='%23ff5a44'/%3E%3Cpath d='M11 17h10' stroke='%23fff' stroke-width='3' stroke-linecap='round'/%3E%3C/svg%3E")
NAV = [("work.html", "Work"), ("services.html", "Services"), ("pricing.html", "Prices"), ("faq.html", "Questions"), ("contact.html", "Contact")]
HEAD_JS = ("(function(){var t=null,m=/[?&]theme=(light|dark)/.exec(location.search);try{t=localStorage.getItem('ren.theme')}catch(e){}"
           "t=m?m[1]:t==='light'||t==='dark'?t:matchMedia('(prefers-color-scheme: light)').matches?'light':'dark';"
           "var d=document.documentElement;d.setAttribute('data-theme',t);d.setAttribute('data-scheme',t)})()")


def ld(d) -> str:
    return '<script type="application/ld+json">' + json.dumps(d, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + "</script>"


def business(c: Ctx, towns):
    d = {"@context": "https://schema.org", "@type": "LocalBusiness", "@id": c.base + "#business", "name": c.name, "url": c.base,
         "description": "Websites, Google listings and reviews for local businesses in Maryland.", "image": c.base + "img/og.jpg",
         "priceRange": f"{usd(c.book['care_plan']['monthly'])}-{usd(c.pk['signature3d']['setup'])}",
         "areaServed": [{"@type": "City", "name": t + ", MD"} for t in towns],
         "makesOffer": [{"@type": "Offer", "name": p["name"], "price": str(p["setup"]), "priceCurrency": "USD"} for p in c.book["packages"]]}
    if c.t:
        d["telephone"] = c.t
    if c.email:
        d["email"] = c.email
    if c.named and c.hours:
        d["openingHours"] = c.hours
    return ld(d)


def page(c: Ctx, path, title, desc, body, towns, extra="", dialog=False):
    up = "../" * path.count("/")
    robots = "index, follow" if c.named else "noindex, nofollow"
    nav = "".join(f'<a href="{up}{h}"{" aria-current=page" if h == path else ""}>{esc(t)}</a>' for h, t in NAV)
    canon = esc(c.base + ("" if path == "index.html" else path))
    seed = {"name": c.name, "phone": c.phone, "sms": c.sms, "email": c.email}
    if c.prefix:
        seed["src"] = up + c.prefix + "showcase/brand.json"
    hid = lambda v: "" if v else " hidden"  # noqa: E731
    seed_js = json.dumps(seed, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en" data-theme="dark" data-scheme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="theme-color" content="#0a0e17">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website"><meta property="og:url" content="{canon}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(c.base)}img/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<script>{HEAD_JS}</script>
<link rel="preload" href="{up}fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}{c.u('brand.css')}">
<link rel="stylesheet" href="{up}{c.u('site.css')}">
<link rel="icon" href="{ICON}">
{extra}</head>
<body{' class="home"' if path == "index.html" else ""}>
<a class="skip" href="#main">Skip to the content</a>
<header class="bar"><div class="w"><a class="brand" href="{up}index.html">{MARK}<span data-b="name">{esc(c.name)}</span></a>
<nav id="nav" aria-label="Main">{nav}</nav>
<button class="ico" id="theme" type="button" aria-label="Switch light or dark"><svg class="moon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M19.6 14.6A8 8 0 0 1 9.4 4.4a8 8 0 1 0 10.2 10.2Z"/></svg><svg class="sun" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.8v2.1M12 19.1v2.1M2.8 12h2.1M19.1 12h2.1M5.5 5.5 7 7M17 17l1.5 1.5M5.5 18.5 7 17M17 7l1.5-1.5"/></svg></button>
<button class="ico menu" id="menu" type="button" aria-label="Menu" aria-controls="nav" aria-expanded="false"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 8h16M4 16h16"/></svg></button></div></header>
<main id="main">
{body}
</main>
{TRY if dialog else ""}<footer><div class="w"><a class="brand" href="{up}index.html">{MARK}<span data-b="name">{esc(c.name)}</span></a>
<p>Websites and local marketing for small businesses in Maryland. <span data-b="waiting"{hid(not (c.phone or c.email))}>We are not open yet. Phone and email come soon.</span></p>
<nav aria-label="Footer"><a data-b="phone" href="{'tel:' + c.t if c.t else '#'}"{hid(c.phone)}>{esc(c.phone)}</a><a data-b="email" href="{'mailto:' + esc(c.email) if c.email else '#'}"{hid(c.email)}>{esc(c.email)}</a>{"".join(f'<a href="{up}{h}">{esc(t)}</a>' for h, t in NAV)}<a href="{up}areas/index.html">Towns</a><a href="{up}privacy.html">Privacy</a></nav></div></footer>
<script type="application/json" id="brand">{seed_js}</script>
<script src="{up}{c.u('site.js')}" defer></script>
</body>
</html>
"""


TRY = """<dialog class="try" aria-label="Sample site"><div class="in"><div class="frame"><iframe title="Sample site" loading="lazy"></iframe></div>
<div class="say"><span class="ag-sample" style="color:#a5b0c4;border-color:#66728a">Sample, made-up business</span><h2></h2><p class="soft"></p><p class="soft">It is live in the phone: scroll it, tap it, drag it.</p><div class="row night" style="background:none"><button class="ag-btn" type="button" data-close>Close</button><a class="ag-btn quiet" href="#" target="_blank" rel="noopener">Open full size</a></div></div></div></dialog>
"""


# ------------------------------------------------------------------------------------------------ the pieces
def demo_card(c: Ctx, d, up=""):
    s, label, line, pic = d
    tag, href = ("a", f' href="{up}{c.prefix}demos/{s}/"') if c.prefix else ("div", "")
    return (f'<{tag} class="demo"{href}><span class="frame"><img src="{up}{pic}" width="390" height="740" loading="lazy" decoding="async" alt="{esc(label)} sample site on a phone"></span>'
            f'<span><b>{esc(label)}</b><span class="what">{esc(line)}</span></span></{tag}>')


def plans(c: Ctx, up=""):
    st, ce, sg, nu, cp = c.pk["starter"], c.pk["callengine"], c.pk["signature3d"], c.book["no_upfront"], c.book["care_plan"]
    cards = [
        (st, "", f"then {usd(st['monthly'])} a month", "For a business with no site, or one that breaks on a phone.",
         [f"Up to {st['pages']} pages, built for phones first", "Tap to call, hours, map and a quote form", "Your words, logo and photos; the domain in your name",
          f"Hosting, updates and {cp['edit_minutes']} minutes of edits every month", f"Or nothing upfront: {usd(nu['monthly'])} a month for {nu['months']} months, then {usd(cp['monthly'])}"]),
        (ce, "", f"then {usd(ce['monthly'])} a month", "For a business that wants more calls from the map.",
         ["A one-page call site, or a tune-up of yours", "Your Google listing set up and kept fresh", "A review request after every job, in words you approve", "Every review answered within 2 days",
          f"A one-page report each month; {ce['min_months']}-month minimum"]),
        (sg, "from ", f"then {usd(sg['monthly'])} a month", "For a place or product people need to see.",
         ["Everything in the Starter site", "A 3D tour of your space, or products they can turn", "Shows in their own room on most phones", "A still picture for phones that can't"]),
    ]
    return '<div class="plans">' + "".join(
        f'<article class="plan{" pick" if i == 1 else ""}"><h3>{esc(p["name"])}{"<span class=ag-sample>Recommended</span>" if i == 1 else ""}</h3><p class="soft">{esc(who)}</p><p class="amt">{"<small>from</small> " if frm else ""}{usd(p["setup"])}</p><p class="per">{esc(per)}</p>'
        f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in inc)}</ul><a class="ag-btn quiet" href="{up}contact.html#plan={p["id"]}">Ask about {esc(p["name"])}</a></article>'
        for i, (p, frm, per, who, inc) in enumerate(cards)) + "</div>"


def calc(c: Ctx):
    nu = c.book["no_upfront"]
    opts = [(p["name"], p["setup"] + 12 * p["monthly"]) for p in c.book["packages"]]
    opts.insert(1, ("Starter, nothing upfront", nu["monthly"] * 12))
    y = opts[0][1]
    o = "".join(f'<option data-name="{esc(n)}" data-year="{y}">{esc(n)}</option>' for n, y in opts)
    return f"""<div class="calc"><div style="display:grid;gap:24px"><h3>What would it have to bring you?</h3>
<label for="job">New jobs in the first year <output for="job">12</output></label><input id="job" type="range" min="1" max="36" step="1" value="12">
<label>Plan<select class="ag-field">{o}</select></label></div>
<div class="ans" aria-live="polite"><span class="big">{usd(-(-y // 12))}</span><p class="soft">is what each of those jobs has to leave you, after your own costs, to cover {esc(opts[0][0])} ({usd(y)} first year, all in). Simple division, not a promise of new work.</p></div></div>"""


def faqs(c: Ctx):
    cp, ce, nu, st = c.book["care_plan"], c.pk["callengine"], c.book["no_upfront"], c.pk["starter"]
    return [
        ("Do I really see it before I pay?", "Yes. We make a sample with your name, hours and services and send you the link. If you don't like it, tell us and we take it down. You owe nothing."),
        ("I got a card with a code on it. What is that?", "Your sample site is already built, from your public map listing. Write to us with the code (like FR-27) and we open it for you."),
        ("Where did you get my business details?", "From public map listings (OpenStreetMap): the name, phone, address and hours shown there. If something is wrong, we fix it. If you want it gone, write \"remove\" and it is gone."),
        ("How fast can it be live?", f"A Starter site takes about {st['days']} days once we have your photos, words and logo. Late photos move the date, not the price."),
        ("Who owns the site and the domain?", "You do. The domain and your Google listing stay in your name from day one. Once it is paid in full, your words, photos and logo are yours to take anywhere."),
        ("What does the monthly fee cover?", f"Hosting, security updates, keeping your details current, and up to {cp['edit_minutes']} minutes of small edits a month."),
        ("Can I stop?", f"The care plan runs for {cp['term_months']} months, then month to month: either side can stop with {cp['notice_days']} days notice. The Call engine has a {ce['min_months']}-month minimum, because reviews take time to add up."),
        ("How do I pay?", f"{c.book['deposit_pct']}% to start and the rest the day it goes live. Or nothing upfront: {usd(nu['monthly'])} a month for {nu['months']} months, then the {usd(cp['monthly'])} care plan."),
        ("Can you get me to the top of Google?", "Nobody honest can promise a spot. We do the things that help: a fast site, your town and services in plain words, a complete Google listing, and steady reviews from real customers."),
        ("Do you write reviews for us?", "No. We ask your real customers, politely, in words you approve. What they write is theirs."),
        ("What if I want something that isn't listed?", "Ask. Anything extra is quoted in writing first, and nothing starts until you say yes."),
    ]


def qa(items):
    return '<div class="qa">' + "".join(f"<details><summary>{esc(a)}</summary><p>{esc(b)}</p></details>" for a, b in items) + "</div>"


PROBLEMS = [
    ("They can't find you", [
        ("Google listing", "Your name, hours, photos and services filled in, correct, and kept that way.", "Call engine"),
        ("Local search", "Pages that say what you do and where, in the words people type. The facts marked up so search engines can read them.", "Every site"),
        ("Search and social ads", "Small tests first, one page per ad, and a stop rule agreed before a dollar is spent. You pay the ad platform directly.", "Quoted first")]),
    ("They find you and leave", [
        ("Website", "Fast, clear, made for a thumb. Hours, prices and a way to reach you before anything else.", "Starter site"),
        ("3D tours and products", "Walk through the room or turn the product around, on a normal phone.", "3D Signature"),
        ("Photos and words", "We tidy what you have, and tell you the five photos worth taking.", "Every site")]),
    ("They try, and nobody answers", [
        ("Tap to call and quote form", "One button that rings you, one short form that lands in your inbox.", "Every site"),
        ("Booking link", "Your booking tool, one tap from every page. If you don't have one, we help you pick.", "Every site"),
        ("Missed-call plan", "What a caller gets when you are under a sink: a message you wrote, and a list to call back.", "Quoted first")]),
    ("They come once", [
        ("Reviews", "A polite request after every job, and an answer to every review.", "Call engine"),
        ("Email and texts", "Reminders, quote follow-ups and a seasonal note, only to people who said yes.", "Quoted first"),
        ("Social posts", "A month of posts at a time, from your own work, ready for you to approve.", "Quoted first")]),
]


def fixes():
    return "".join(f'<div class="fix"><h3>{esc(p)}</h3><ul>{"".join(f"<li><b>{esc(n)}</b><span class=tag>{esc(t)}</span><p class=soft>{esc(x)}</p></li>" for n, x, t in xs)}</ul></div>' for p, xs in PROBLEMS)


def ways():
    return '<ul class="ways">' + "".join(f'<li><h3>{esc(p)}</h3><p class="soft">{esc(xs[0][1] if i != 2 else "One button that rings you, a short form in your inbox, and a plan for the calls you miss.")}</p><p class="tag">{esc(", ".join(n if j == 0 else n[0].lower() + n[1:] for j, (n, _x, _t) in enumerate(xs)))}</p></li>' for i, (p, xs) in enumerate(PROBLEMS)) + "</ul>"


def look():
    ic = {"Call": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A15 15 0 0 1 4 5a1 1 0 0 1 1-1Z"/>', "Directions": '<path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.800 7 11 7 11Z"/><circle cx="12" cy="10" r="2.400"/>',
          "Website": '<circle cx="12" cy="12" r="8.500"/><path d="M3.500 12h17M12 3.500c2.500 2.600 3.500 5.500 3.500 8.500s-1 5.900-3.500 8.500c-2.500-2.600-3.500-5.500-3.500-8.500s1-5.900 3.500-8.500Z"/>'}
    acts = lambda names: "".join(f'<span><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true">{ic[n]}</svg>{n}</span>' for n in names)  # noqa: E731
    return f"""<section aria-labelledby="look-h"><div class="w look" data-lights="off">
<div class="head"><h2 id="look-h">Same shop. Two very different first looks.</h2>
<p class="lede">Someone hears your name and looks you up from the parking lot. This is what they see before they ever meet you.</p>
<div class="seg" role="group" aria-label="First look"><button type="button" value="off" aria-pressed="true">Lights off</button><button type="button" value="on" aria-pressed="false">Lights on</button></div>
<p class="fine">An example, drawn by us. Your real listing may already have some of this.</p></div>
<div class="phone"><div class="scr"><div class="q"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.500 4.500"/></svg><span data-shop="your business near me">your business near me</span></div>
<div class="list"><h3 data-shop="Your business">Your business</h3><p class="fine"><span data-when="off">Hours not listed</span><span data-when="on">Open now, until 5 pm</span></p>
<div class="acts" data-when="off">{acts(["Directions"])}</div><div class="acts" data-when="on">{acts(["Call", "Directions", "Website"])}</div></div>
<div class="none" data-when="off"><p>No website</p><p>No photos from the owner</p><p>So they scroll to the next one.</p></div>
<div class="site" data-when="on"><div class="top"><b data-shop="Your business">Your business</b><span>What you do, where you do it, and a price agreed before you start.</span><span class="go">Call now</span></div>
<ul><li>First service <span class="soft">from $00</span></li><li>Second service <span class="soft">from $00</span></li><li>Towns you cover <span class="soft">3</span></li></ul></div></div></div></div></section>"""


def start(up="", h="Want to see yours?", p="Tell us the name of your business. We make a sample and send you the link. You look first and decide after."):
    return f"""<section class="night" aria-labelledby="start-h"><div class="w"><div class="head" style="margin-bottom:24px"><h2 id="start-h">{esc(h)}</h2><p class="lede">{esc(p)}</p></div><div class="row"><a class="ag-btn" data-start href="{up}contact.html">Ask for your free sample</a><a class="ag-btn quiet" href="{up}pricing.html">See the prices</a></div></div></section>"""


def head(h1, lede):
    return f'<div class="pagehead"><div class="w"><div class="head"><h1>{esc(h1)}</h1><p class="lede">{esc(lede)}</p></div></div></div>'


def build_files(cfg=None, prefix="../", base=""):
    """{path: text or bytes} the whole site. prefix '../' = the preview (demos open); '' = the neutral host (assets included, demos as pictures)."""
    cfg = cfg if cfg is not None else F.agency_cfg()
    c = Ctx(cfg, prefix, base or cfg.get("public_base", ""))
    sites = [s for s in _j(os.path.join(WEB, "factory", "sites.json"))["sites"] if not s.get("chain")]
    terms = _j(OFFERS).get("terms", [])
    tt = town_trades([s for s in sites if not s.get("county")])   # the 16 home towns get a local page (county leads: no page per suburb)
    towns = {t: f"areas/{slug(TRADE[n][0])}-{slug(t)}-md.html" for t, n, _k, _a, _c in tt}
    st, ce, sg, cp, nu = c.pk["starter"], c.pk["callengine"], c.pk["signature3d"], c.book["care_plan"], c.book["no_upfront"]
    dm = demos()
    files = {}
    if not prefix:                                 # the neutral host has no demos/ folder: a demo's own thumb goes along as img/demo-<id>
        for i, (d, label, line, pic) in enumerate(dm):
            if pic.startswith("../"):
                to = f"img/demo-{d}{os.path.splitext(pic)[1]}"
                with open(os.path.join(OUT, pic), "rb") as fh:
                    files[to] = fh.read()
                dm[i] = (d, label, line, to)

    # ---- home
    week = "".join(f"<li><b>{esc(a)}</b><span>{esc(b)}</span></li>" for a, b in c.week)
    body = f"""<section class="hero" aria-labelledby="h1"><canvas data-src="./{c.u('street.js')}" role="img" aria-label="A street of small shops at dusk. The lights come on, and the shop in the middle carries your business name."></canvas>
<div class="w words"><h1 id="h1">Turn your lights on.</h1>
<div><p class="lede">People look you up before they walk in. We build what they find: your website, your Google listing, your reviews.</p>
<form class="sign" id="sign" autocomplete="off"><label for="biz">See your name on the street</label><input class="ag-field" id="biz" name="biz" maxlength="34" placeholder="Your business name" enterkeyhint="go" autocapitalize="words"><button class="ag-btn" type="submit">Light it up</button><output for="biz">You see your site before you pay for it.</output></form></div></div></section>
<div class="facts"><div class="w"><ul><li><b>Look first, pay after</b> A sample with your name on it, free.</li><li><b>Yours to keep</b> The domain and the listing stay in your name.</li><li><b>Prices on the page</b> From {usd(nu['monthly'])} a month with nothing upfront.</li></ul></div></div>
{look()}
<section class="night" aria-labelledby="work-h"><div class="w"><div class="head"><h2 id="work-h">Open one and play with it.</h2><p class="lede">Sample sites for made-up businesses, each built around the one thing its customers want to see.</p></div></div>
<div class="rail" tabindex="0" role="group" aria-label="Sample sites">{"".join(demo_card(c, d) for d in dm)}</div>
<div class="w railbar"><a class="ag-btn quiet" href="work.html">See all the work</a><div class="row"><button class="ico" type="button" data-rail="-1" aria-label="Earlier samples" style="color:#eef2f8"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5m6-6-6 6 6 6"/></svg></button><button class="ico" type="button" data-rail="1" aria-label="More samples" style="color:#eef2f8"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg></button></div></div></section>
<section aria-labelledby="fix-h"><div class="w"><div class="head"><h2 id="fix-h">Four ways a shop loses a customer. We fix each one.</h2></div>{ways()}<p style="margin-top:16px"><a class="ag-btn quiet" href="services.html">Every service, and what it costs</a></p></div></section>
<section aria-labelledby="week-h" style="padding-top:0"><div class="w"><div class="head"><h2 id="week-h">Dark on Monday, open in about a week.</h2><p class="lede">The clock starts when your photos and words arrive. Got a card with a code? Your sample is already built.</p></div><ol class="week">{week}</ol></div></section>
<section aria-labelledby="price-h" style="padding-top:0"><div class="w"><div class="head"><h2 id="price-h">The price is the price.</h2><p class="lede">{c.book['deposit_pct']}% to start, the rest the day it goes live.</p></div>{plans(c)}{calc(c)}</div></section>
<section aria-labelledby="qa-h" style="padding-top:0"><div class="w two"><div class="head"><h2 id="qa-h">Straight answers</h2><p><a href="faq.html">All the questions</a></p></div>{qa([faqs(c)[i] for i in (0, 4, 6, 8, 1)])}</div></section>
{start()}"""
    files["index.html"] = page(c, "index.html", f"{c.name}: websites and local marketing for Maryland businesses",
                               "Websites, Google listings and reviews for local businesses in Maryland. See your own site before you pay for it. Clear prices.", body, towns,
                               extra=business(c, towns) + "\n", dialog=bool(c.prefix))
    # ---- work
    body = head("Pick your kind of business.", "Every business here is made up. The sites are real: open one, scroll it, tap it.") + f"""
<section><div class="w"><div class="demos" style="--ag-night-soft:var(--ag-soft)">{"".join(demo_card(c, d) for d in dm)}</div></div></section>
<section style="padding-top:0"><div class="w two"><div class="head"><h2>What every one of them does</h2></div><div class="qa">
{"".join(f'<div style="border-bottom:1px solid var(--ag-line);padding:20px 0"><h3 style="margin-bottom:4px">{a}</h3><p class="soft">{b}</p></div>' for a, b in [("Works with one thumb", "Buttons are big enough to hit while walking. Nothing needs pinching."), ("Shows the thing itself", "The roof, the plate, the paint. A customer who has touched it remembers it."), ("Says it plainly", "What you do, where, when you are open, how to reach you."), ("Gives a still picture when it should", "Older phones and people who turn motion off get the same page, calmly.")])}
</div></div></section>{start(h="Yours would have your name on it.")}"""
    files["work.html"] = page(c, "work.html", f"Sample websites by trade | {c.name}", "Sample websites for restaurants, contractors, clinics, salons and shops. Open them on your phone.", body, towns, dialog=bool(c.prefix))
    # ---- services
    body = head("What we do, by the problem it solves.", "Start with the one that costs you the most customers. You never have to buy the rest.") + f"""
<section><div class="w">{fixes()}
<p class="fine" style="margin-top:24px">"Every site" means it comes with any plan. "Quoted first" means you get a price in writing, and nothing starts until you say yes.</p></div></section>
<section style="padding-top:0"><div class="w two"><div class="head"><h2>What we won't do</h2></div><div class="qa">{"".join(f'<div style="border-bottom:1px solid var(--ag-line);padding:20px 0"><h3 style="margin-bottom:4px">{a}</h3><p class="soft">{b}</p></div>' for a, b in [("Write or buy reviews", "Only your real customers write about you."), ("Promise a place on Google", "Nobody can. We do the work that helps and show you the numbers each month."), ("Hold your site hostage", "The domain and the logins are yours. If you leave, we hand it over."), ("Call you with a robot", "A person dials, or nobody does.")])}</div></div></section>{start()}"""
    files["services.html"] = page(c, "services.html", f"Services | {c.name}", "Websites, Google listings, reviews, ads, email and social posts for local businesses, sorted by the problem they solve.", body, towns)
    # ---- pricing
    tl = qa([(t["title"].replace("50 %", "50%"), t["text"].replace("at your rate, agreed first", "at a rate agreed first").replace("You keep the right to reuse your own code", "We keep the right to reuse our own code").replace("your portfolio", "our portfolio")
              .replace("you get your own login, never theirs", "we get our own login, never yours").replace("their", "your").replace("They ", "You ").replace("The client owns", "You own").replace("the client owns", "you own").replace("The client keeps", "You keep")
              .replace("the client sends", "you send").replace("(or buys", "(or buy").replace("in the client's name", "in your name").replace("if they stop paying", "if you stop paying").replace("Client sends", "You send"))
             for t in terms if t["id"] != "scanok"])
    tl = tl.replace("Client sends photos", "You send photos").replace("Logins stay with the client", "Logins stay with you")
    rows = [("Starter site", st["setup"], st["monthly"], ""), ("Starter, nothing upfront", 0, nu["monthly"], f"for {nu['months']} months, then {usd(cp['monthly'])}"), ("Call engine", ce["setup"], ce["monthly"], f"{ce['min_months']}-month minimum"), ("3D Signature", sg["setup"], sg["monthly"], "starting price")]
    tb = "".join(f'<tr><th scope="row">{esc(n)}<span class="tag">{esc(x)}</span></th><td>{usd(s)}</td><td>{usd(m)}</td><td>{usd(s + 12 * m)}</td></tr>' for n, s, m, x in rows)
    body = head("The price is the price.", f"Three ways to start, or nothing upfront: {usd(nu['monthly'])}/month for {nu['months']} months. {c.book['deposit_pct']}% to start, the rest the day it goes live.") + f"""
<section><div class="w">{plans(c)}
<div class="tablewrap" style="margin-top:48px"><h2 style="font-size:1.75rem;margin-bottom:16px">First year, all in</h2><table class="year"><thead><tr><th scope="col">Plan</th><th scope="col">Start</th><th scope="col">Monthly</th><th scope="col">All in</th></tr></thead><tbody>{tb}</tbody></table>
<p class="fine" style="margin-top:12px">First year, all in = the start price plus 12 months. Before sales tax where it applies ({c.book['md_sales_tax_pct']}% in Maryland). The Starter site is {usd(st['setup'])} + {usd(st['monthly'])}/month.</p></div>{calc(c)}</div></section>
<section style="padding-top:0"><div class="w two"><div class="head"><h2>The terms, in plain words</h2><p class="lede">The same points are in the agreement you sign.</p></div>{tl}</div></section>{start()}"""
    files["pricing.html"] = page(c, "pricing.html", f"Prices | {c.name}", f"Starter site {usd(st['setup'])} + {usd(st['monthly'])}/month, or {usd(nu['monthly'])}/month with nothing upfront. Call engine {usd(ce['setup'])} + {usd(ce['monthly'])}/month.", body, towns)
    # ---- faq
    fq = faqs(c)
    body = head("Straight answers.", "If yours isn't here, ask. A person reads every message.") + f'<section><div class="w" style="max-width:860px">{qa(fq)}</div></section>{start()}'
    files["faq.html"] = page(c, "faq.html", f"Questions | {c.name}", "Who owns the site, how to stop, how fast it goes live, how payment works.", body, towns,
                             extra=ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in fq]}) + "\n")
    # ---- contact: the visitor's own mail / text app sends it
    kinds = ["Restaurant or cafe", "Bakery", "Salon or barber", "Med spa", "Dentist or clinic", "Gym or studio", "Plumber", "Heating and air", "Roofer", "Contractor", "Landscaper", "Auto repair", "Car detailer", "Pet groomer", "Law office", "Real estate", "Shop", "Something else"]
    body = f"""<div class="pagehead"><div class="w"><div class="head"><h1>Whose sign are we lighting?</h1><p class="lede">Two fields are enough. {'The button opens your own mail or text app with the message written; you press send.' if (c.phone or c.email) else 'We write the message for you; you send it.'}</p></div></div></div>
<section><div class="w two formfirst"><div class="head"><h2 style="font-size:1.75rem">What happens next</h2><ol class="week" style="display:block">{"".join(f'<li style="display:block;border-top:1px solid var(--ag-line);padding:16px 0"><b style="display:block;margin:0 0 4px">{a}</b><span class="soft">{b}</span></li>' for a, b in [("A person answers", "With a question or two, or a time to talk for 15 minutes."), ("We make your sample", "Your name, your services, your town."), ("You look at it on your phone", "Like it: pick a plan. Don't: tell us, and it's gone.")])}</ol>
<p class="row"><a class="ag-btn quiet" data-b="phone" data-pre="Call " href="{'tel:' + c.t if c.t else '#'}"{'' if c.phone else ' hidden'}>Call {esc(c.phone)}</a><a data-b="email" href="{'mailto:' + esc(c.email) if c.email else '#'}"{'' if c.email else ' hidden'}>{esc(c.email)}</a></p>
<p class="quietnote" data-b="waiting"{' hidden' if (c.phone or c.email) else ''}>We are not open yet. Phone and email come soon; until then you can write the message and copy it.</p></div>
<form class="ask" novalidate><div class="pair"><label>Business name<input class="ag-field" name="name" maxlength="80" autocomplete="organization" required></label><label>Your name<input class="ag-field" name="contact" maxlength="80" autocomplete="name" required></label></div>
<div class="pair"><label>Kind of business<input class="ag-field" name="trade" list="kinds" maxlength="60" placeholder="Plumber, bakery, gym"><datalist id="kinds">{"".join(f'<option value="{esc(k)}">' for k in kinds)}</datalist></label><label>Town<input class="ag-field" name="town" maxlength="60" autocomplete="address-level2"></label></div>
<fieldset><legend>What would help most?</legend><div class="chips">{"".join(f'<label><input type="checkbox" name="goals" value="{g}"><span>{g}</span></label>' for g in ["More calls", "More bookings", "Being found on Google", "More reviews", "A better looking site"])}</div></fieldset>
<div class="pair"><label>Plan<select class="ag-field" name="package"><option value="unsure">Not sure yet</option>{"".join(f'<option value="{p["id"]}">{esc(p["name"])}</option>' for p in c.book["packages"])}<option value="no_upfront">Starter, nothing upfront</option></select></label><label>Card code, if you have one<input class="ag-field" name="code" maxlength="12" placeholder="FR-27" autocapitalize="characters"></label></div>
<label>Phone, if you'd like a call<input class="ag-field" name="phone" type="tel" maxlength="24" autocomplete="tel"></label>
<label>Anything else<textarea class="ag-field" name="msg" maxlength="900"></textarea></label>
<div style="display:grid;gap:8px"><b style="font-weight:600">Your message</b><pre class="msg" aria-live="off"></pre></div>
<p class="err" role="alert"></p><div class="row"><button class="ag-btn" type="submit" data-via="email"{'' if c.email else ' hidden'}>Open in my mail app</button><button class="ag-btn quiet" type="submit" data-via="sms"{'' if c.sms else ' hidden'}>Text it instead</button><button class="ag-btn{' quiet' if c.email else ''}" type="submit" data-via="copy">Copy the message</button></div>
<p class="fine" id="sent" role="status">This site stores nothing you type.</p></form></div></section>
<section style="padding-top:0"><div class="w two"><div class="head"><h2 style="font-size:1.75rem">Not interested?</h2></div><p class="lede">Write "remove" with your business name. We take your sample down and never contact you again.</p></div></section>"""
    files["contact.html"] = page(c, "contact.html", f"Contact | {c.name}", "Ask for a free sample of your website. You send the message yourself; nothing is stored.", body, towns)
    # ---- privacy
    body = head("Privacy, in one minute.", "There is not much to say, because we collect very little.") + """<section><div class="w prose"><h2>This website</h2><p>No cookies, no trackers, no analytics, no ads. The contact form does not send anything to us: it writes a message and your own mail or text app sends it. What you type stays on your screen until then.</p>
<p>Two small things are kept on your device: whether you prefer light or dark, and, until you close the tab, that the opening has already played.</p><h2>If you write to us</h2><p>We keep your message and your business details to answer you and to do the work. We don't sell or share them. Ask, and we delete them.</p>
<h2>Sample sites</h2><p>Some samples are made from public map listings (OpenStreetMap contributors, ODbL). They are hidden from search engines. Write "remove" with your business name and yours is taken down.</p></div></section>"""
    files["privacy.html"] = page(c, "privacy.html", f"Privacy | {c.name}", "No cookies, no trackers. What we keep and how to have it removed.", body, towns)
    # ---- one local page per town
    ids = {d[0]: d for d in dm}
    for (t, n, k, alln, cnt), a in zip(tt, towns.values()):
        plural, one, wants = TRADE[n]
        near = [(x, y) for x, y in towns.items() if x != t]
        i = list(towns).index(t)
        near = (near[i:] + near[:i])[:4]
        dd = next((ids[x] for x in TRADE_DEMO[n] if x in ids), dm[0] if dm else None)
        others = ", ".join(f"{v} {TRADE[x][0] if v > 1 else ONE.get(TRADE[x][0], TRADE[x][0])}" for x, v in cnt.most_common(4) if x != n and v)
        body = f"""<div class="pagehead"><div class="w"><div class="head"><h1>Website design for {esc(plural)} in {esc(t)}, MD</h1><p class="lede">{esc(WHY[n])}</p><p class="row"><a class="ag-btn" href="../contact.html#town={esc(t.replace(' ', '%20'))}">Ask for your free sample</a><a class="ag-btn quiet" href="../pricing.html">See the prices</a></p></div></div></div>
<section><div class="w"><div class="head"><h2>The local picture</h2></div><div class="stats"><div><div class="stat">{k}</div><p class="soft">{esc(plural)} in and around {esc(t)} list no website on OpenStreetMap, by our own count.</p></div><div><div class="stat">{alln}</div><p class="soft">local businesses there in total with no website listed{esc(f", among them {others}") if others else ""}.</p></div></div>
<p class="fine" style="margin-top:24px">Map listings run behind, so some of these may have a site the map doesn't know about.</p></div></section>
<section style="padding-top:0"><div class="w two"><div class="head"><h2>What a {esc(one)}'s customers want, in this order</h2><p class="lede">So that is the order we build it in.</p></div><ol class="wants">{"".join(f"<li>{esc(x)}</li>" for x in wants)}</ol></div></section>
{f'<section class="night"><div class="w two"><div class="head"><h2>Try one like it</h2><p class="lede">A sample for a made-up business. Yours carries your name, your photos and {esc(t)}.</p></div><div style="max-width:270px">{demo_card(c, dd, "../")}</div></div></section>' if dd else ""}
<section><div class="w two"><div class="head"><h2>What it costs</h2></div><div style="display:grid;gap:16px"><p class="lede">Starter site {usd(st['setup'])} + {usd(st['monthly'])}/month, or {usd(nu['monthly'])}/month for {nu['months']} months with nothing upfront.</p><p><a href="../pricing.html">All prices and terms</a></p></div></div></section>
<section style="padding-top:0"><div class="w"><div class="head"><h2 style="font-size:1.75rem">Close by</h2></div><div class="towns">{"".join(f'<a href="../{y}">{esc(x)}<span>Sites for {esc(TRADE[next(q[1] for q in tt if q[0] == x)][0])}</span></a>' for x, y in near)}<a href="index.html">All the towns<span>{len(towns)} in Maryland</span></a></div></div></section>"""
        files[a] = page(c, a, f"Website design for {plural} in {t}, MD | {c.name}", f"Websites for {plural} in {t}, Maryland, built for phones first. {k} local {plural} list no website on the map. See a sample before you pay.", body, towns,
                        extra=ld({"@context": "https://schema.org", "@type": "Service", "serviceType": "Website design", "areaServed": {"@type": "City", "name": f"{t}, MD"}, "provider": {"@id": c.base + "#business"}, "audience": {"@type": "Audience", "audienceType": plural}}) + "\n", dialog=bool(c.prefix))
    body = head("Where we work.", "We can build for anyone, but these towns we can drive to.") + f'<section><div class="w"><div class="towns">{"".join(f"""<a href="../{a}">{esc(t)}, MD<span>Sites for {esc(TRADE[n][0])}</span></a>""" for (t, n, _k, _a, _c), a in zip(tt, towns.values()))}</div></div></section>{start("../")}'
    files["areas/index.html"] = page(c, "areas/index.html", f"Towns we serve | {c.name}", "Maryland towns where we build websites for local businesses.", body, towns)
    urls = [""] + [h for h, _t in NAV] + ["privacy.html", "areas/index.html"] + list(towns.values())
    files["404.html"] = page(c, "404.html", f"Page not found | {c.name}", "This page is dark.", head("This one is dark.", "The page you wanted isn't here. The rest of the street is open.") + '<section><div class="w row"><a class="ag-btn" href="index.html">Go to the front page</a><a class="ag-btn quiet" href="work.html">See the work</a></div></section>', towns)
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{esc(c.base + u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    if not prefix:                                 # the neutral host gets the hand-written files too
        for a in ASSETS + [f"img/{x}" for x in sorted(os.listdir(os.path.join(OUT, "img"))) if x.endswith((".webp", ".jpg"))]:
            with open(os.path.join(OUT, *a.split("/")), "rb") as f:
                b = f.read()
            files[a] = b if a.endswith((".woff2", ".webp", ".jpg")) else b.decode("utf-8")
        hello = pitch_files(cfg)["index.html"]     # the personal page lives at hello/ there; the link maker stays with the owner
        hello = re.sub(r'<a class="demo" href="[^"]*">(.*?)</a>', r'<div class="demo">\1</div>', hello, flags=re.S).replace("../launch/", "../").replace('"src": "brand.json"', '"at": "hello"').replace('content="og.jpg"', f'content="{esc(c.base)}img/og.jpg"')
        files["hello/index.html"] = hello
        with open(os.path.join(WEB, "showcase", "pitch.js"), encoding="utf-8") as f:
            files["hello/pitch.js"] = f.read().replace("../launch/", "../")
    return files


def pitch_files(cfg=None):
    """agency/showcase/: the page you send ONE business after they said "send it" (index.html#b=<name>&t=<trade>&w=<town>) and the
    page that makes that link (make.html, for the owner). The name rides after the #, so it never reaches a server."""
    c = Ctx(cfg if cfg is not None else F.agency_cfg(), "../", "")
    st, ce, nu = c.pk["starter"], c.pk["callengine"], c.book["no_upfront"]
    ids = {d[0]: d for d in demos()}
    card = lambda k, n: next(({"id": ids[x][0], "label": ids[x][1], "line": ids[x][2], "pic": ids[x][3]} for x in (*k.split(), *TRADE_DEMO[n]) if x in ids), None)  # noqa: E731
    data = {"niche": {n: {"wants": TRADE[n][2], "why": WHY[n]} for n in TRADE}, "kind": {w: {"n": n, "demo": card(k, n)} for w, n, k in KINDS}}
    first = next(iter(ids.values()))
    trades_js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    body = f"""<section class="hero" aria-labelledby="h1"><canvas data-src="../launch/{c.u('street.js')}" role="img" aria-label="A street of small shops at dusk, with this business in the middle, its lights on."></canvas>
<div class="w words"><h1 id="h1"><span id="who">Your</span> lights are on.</h1>
<div><p class="lede">This is how it could feel to find you. Below: what your customers look for, a site to try, and the price.</p>
<div class="row"><a class="ag-btn" data-start href="contact.html">Ask for your free sample</a><a class="ag-btn quiet" href="#price">See the price</a></div></div></div></section>
<section aria-labelledby="want-h"><div class="w two"><div class="head"><h2 id="want-h">What your customers look for first</h2><p class="lede" id="why">When someone looks you up, they want an answer in a few seconds. So we put these at the top.</p></div><ol class="wants" id="wants"><li>What you do</li><li>When you are open</li><li>How to reach you</li><li>Where you are</li></ol></div></section>
<section class="night" aria-labelledby="try-h"><div class="w two"><div class="head"><h2 id="try-h">Try one like it</h2><p class="lede">This one is a sample for a made-up business. Yours carries your name, your photos and your prices<span id="town"></span>.</p></div><div style="max-width:290px" id="demo">{demo_card(c, first).replace('src="img/', 'src="../launch/img/')}</div></div></section>
<section id="price" aria-labelledby="price-h"><div class="w two"><div class="head"><h2 id="price-h">The price is the price.</h2><p class="lede">{c.book['deposit_pct']}% to start, the rest the day it goes live. The domain stays in your name.</p><p><a href="pricing.html">Everything included, and the terms</a></p></div>
<table class="year"><thead><tr><th scope="col">Plan</th><th scope="col">Start</th><th scope="col">Monthly</th></tr></thead><tbody>
<tr><th scope="row">{esc(st['name'])}<span class="tag">live in about {st['days']} days</span></th><td>{usd(st['setup'])}</td><td>{usd(st['monthly'])}</td></tr>
<tr><th scope="row">Nothing upfront<span class="tag">for {nu['months']} months, then {usd(c.book['care_plan']['monthly'])}</span></th><td>$0</td><td>{usd(nu['monthly'])}</td></tr>
<tr><th scope="row">{esc(ce['name'])}<span class="tag">site, Google listing, reviews</span></th><td>{usd(ce['setup'])}</td><td>{usd(ce['monthly'])}</td></tr></tbody></table></div></section>
<section style="padding-top:0"><div class="w two"><div class="head"><h2>Fair questions</h2></div>{qa([faqs(c)[i] for i in (0, 4, 6, 8)])}</div></section>
{start(h="Shall we make yours?", p="Two fields and your own mail app. If you don't like the sample, tell us and it is gone.")}
<script type="application/json" id="trades">{trades_js}</script>"""
    t = page(c, "pitch.html", f"Your lights are on | {c.name}", "What your customers look for first, a sample site to try, and the price.", body, {}, dialog=True)
    opts = "".join(f'<option value="{esc(w)}">{esc("Heating and air" if w == "hvac" else w.capitalize())}</option>' for w, _n, _k in KINDS)
    m = head("Make a page with their name on it.", "For you, not for clients. Type the business, copy the link, send it to someone who said \"send it\".") + f"""
<section><div class="w two"><form class="ask" id="make" autocomplete="off"><label>Business name<input class="ag-field" name="b" maxlength="34" placeholder="Sample Creek Plumbing"></label><label>Kind of business<select class="ag-field" name="t">{opts}</select></label><label>Town<input class="ag-field" name="w" maxlength="40" placeholder="Frederick"></label>
<div style="display:grid;gap:8px"><b style="font-weight:600">Their link</b><span class="linkbox" id="link"></span><p class="fine" id="where" hidden>This is still the preview address. Put your own site address in brand.json (site_url) before you send it to anyone.</p></div><div class="row"><button class="ag-btn" type="button" id="copy">Copy the link</button><a class="ag-btn quiet" id="open" href="index.html" target="_blank" rel="noopener">Look at it first</a></div><p class="fine" id="said" role="status">Nothing is sent or saved. The name rides after the # in the link, so no server sees it.</p></form>
<div class="head" style="position:static"><h2 style="font-size:1.75rem">What to say with it</h2><pre class="msg" id="msg"></pre><div class="row"><button class="ag-btn quiet" type="button" id="copymsg">Copy the message</button></div><p class="fine">Only to people who asked for it. If they say stop, mark them "do not contact".</p></div></div></section>"""
    k = page(c, "make.html", f"Link maker | {c.name}", "Make a personal page for one business.", m, {})
    out = {}
    for n, x in (("index.html", t), ("make.html", k)):
        x = re.sub(r'href="((?:index|work|services|pricing|faq|contact|privacy|areas/index)\.html)(?=["#])', r'href="../launch/\1', x)
        x = re.sub(r'(href|src)="((?:brand|site)\.(?:css|js)|fonts/)', r'\1="../launch/\2', x)
        x = x.replace('"src": "../showcase/brand.json"', '"src": "brand.json"').replace('content="index, follow"', 'content="noindex, nofollow"').replace('<link rel="canonical" href="https://PUBLIC_BASE/pitch.html">\n', "").replace('<link rel="canonical" href="https://PUBLIC_BASE/make.html">\n', "")
        x = re.sub(r'<meta property="og:(?:url|image)"[^>]*>', "", x).replace("</head>", '<meta property="og:image" content="og.jpg"></head>')
        x = x.replace('href="../launch/index.html" target', 'href="index.html" target').replace("</body>", f'<script src="pitch.js?v={PITCH_V()}" defer></script>\n</body>')
        out[n] = x
    out["index.html"] = out["index.html"].replace('<body>', '<body class="home pitch">')
    return out


def PITCH_V():
    try:
        with open(os.path.join(WEB, "showcase", "index.html"), encoding="utf-8") as f:
            return (re.search(r"pitch\.js\?v=(\d+)", f.read()) or [0, "1"])[1]
    except OSError:
        return "1"


def write_pitch():
    for n, t in pitch_files().items():
        with open(os.path.join(WEB, "showcase", n), "w", encoding="utf-8", newline="\n") as f:
            f.write(t)


def write(out=OUT, prefix="../"):
    files = build_files(prefix=prefix)
    for d, _s, fs in os.walk(out):                 # only the generated kinds go; the hand-written files stay
        for f in fs:
            if f.endswith((".html", ".xml")) or f == "style.css":
                os.remove(os.path.join(d, f))
    for k, v in files.items():
        p = os.path.join(out, *k.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(v if isinstance(v, bytes) else v.encode("utf-8"))
    return files


# ------------------------------------------------------------------------------------------------ tools
def intake(text: str) -> dict:
    """A message written by the contact form -> the one intake shape (tests/fixtures/w26_made_up_client.json). Unknown fields stay empty."""
    g = lambda k: (re.search(rf"^{k}:[ \t]*(.+)$", text, re.M) or [None, ""])[1].strip()  # noqa: E731
    pk = {p["name"].lower(): p["id"] for p in _j(BOOK)["packages"]}
    m = re.search(r"^(?:Plan|Card code):.*\n(?:Card code:.*\n)?\n([\s\S]+)$", text, re.M)
    plan = g("Plan").lower()
    return {"sample": False, "name": g("Business"), "trade": g("Trade").lower(), "phone": g("Phone"), "email": "", "address": "", "town": g("Town"), "state": "MD", "zip": "", "domain": "", "hours": "", "tagline": "",
            "about": "", "services": [], "areas": [g("Town")] if g("Town") else [], "package": pk.get(plan, "starter" if plan.startswith("starter") else ""), "goals": g("Goals").lower(), "logo": "", "photos": [],
            "contact": g("Contact"), "no_upfront": "nothing upfront" in plan, "code": g("Card code"), "notes": m.group(1).strip() if m else ""}


def shots(only=None):
    """a phone picture of every demo site, its own 'demo' strip left out: launch/img/demo-<id>.webp (under 40 KB each)"""
    import functools
    import http.server
    import io
    import threading
    from PIL import Image
    from playwright.sync_api import sync_playwright

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=os.path.join(ROOT, "tools", "web_public")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    done = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for d in sorted(os.listdir(DEMOS)):
            if not os.path.isfile(os.path.join(DEMOS, d, "index.html")) or (only and d not in only):
                continue
            p = b.new_page(viewport={"width": 390, "height": 780}, device_scale_factor=1.5, is_mobile=True, has_touch=True)
            p.goto(f"http://127.0.0.1:{srv.server_port}/agency/demos/{d}/")
            p.wait_for_timeout(5500)
            im = Image.open(io.BytesIO(p.screenshot())).convert("RGB")
            strip = int(p.evaluate("(() => { const e = document.elementFromPoint(20, 8), r = e && e.closest('body > *') ? e.closest('body > *').getBoundingClientRect() : null; return r && r.height < 60 && /demo|sample/i.test(e.textContent) ? r.bottom : 0; })()"))
            im = im.crop((0, int(strip * 1.5), im.width, min(im.height, int(strip * 1.5) + 1110)))
            q = 74
            while True:
                buf = io.BytesIO()
                im.save(buf, "WEBP", quality=q, method=6)
                if len(buf.getvalue()) < 42000 or q < 40:
                    break
                q -= 8
            with open(os.path.join(OUT, "img", f"demo-{d}.webp"), "wb") as f:
                f.write(buf.getvalue())
            done.append((d, len(buf.getvalue()) // 1024))
            p.close()
        b.close()
    srv.shutdown()
    return done


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--intake"]:
        with open(a[1], encoding="utf-8") as fh:
            print(json.dumps(intake(fh.read()), indent=2, ensure_ascii=False))
        sys.exit(0)
    if a[:1] == ["--shots"]:
        print("pictures:", shots(a[1:]))
    fs = write()
    write_pitch()
    print(f"agency site: {len(fs)} files in {os.path.relpath(OUT, ROOT)} ({sum(len(v) for v in fs.values()) // 1024} KB), {len(demos())} demos")
