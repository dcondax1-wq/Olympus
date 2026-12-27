"""THE MULTI-PAGE FACTORY: one intake file -> a finished client website, stdlib only, nothing fetched.

    python -m agency.build_site --intake client.json --out DIR              a preview (bar on top, hidden from search)
    python -m agency.build_site --intake client.json --out DIR --final      the live site (indexed, form posts)
    python -m agency.build_site --intake client.json --out DIR --look dial  one of the 12 looks (default: by trade)
    python -m agency.build_site --intake client.json --out DIR --all-looks  all 12, one folder each

DIR/site/ is what goes online. Next to it: <slug>.zip (the same, for drag and drop), site.json (the cleaned-up facts),
check.json (agency/sitecheck.py) and BEFORE_LAUNCH.txt (what is missing, what the client must read first).
The same engine runs in the browser: tools/web_public/agency/factory/engine.js. tests/test_w26_a_factory.py proves both
write the same bytes, so change them together, then run  python -m agency.build_site --export-web
Rule: only facts from the intake. No facts = no section. General trade tips live in templates/multi/trades.json.
"""
from __future__ import annotations

import base64
import binascii
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import struct
import unicodedata
import zipfile
from urllib.parse import quote

from . import ROOT, TEMPLATES, ensure_dir
from . import hours as H
from . import sitecheck

MULTI = os.path.join(TEMPLATES, "multi")
WEB = os.path.join(ROOT, "tools", "web_public", "agency", "factory")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
PAGES = ("page", "home", "services", "service", "areas", "reviews_page", "reviews", "about", "contact", "where", "cta", "head", "legal", "simple")
OBJECTS = ("ticket", "blueprint", "rings", "dial", "poster", "index", "blocks", "menu", "sign", "week", "tag", "track")
THEME_SCRIPT = "try{var t=localStorage.getItem('theme');if(t)document.documentElement.setAttribute('data-theme',t)}catch(e){}"
IMG_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/svg+xml": "svg"}


def _read(*p):
    with open(os.path.join(MULTI, *p), encoding="utf-8") as fh:
        return fh.read()


LOOKS = json.loads(_read("looks.json"))["looks"]
PAIRS = json.loads(_read("looks.json"))["pairs"]
CAPS = json.loads(_read("looks.json"))["caps"]                              # letter widths of the poster face, so a name fills the wall exactly
_T = json.loads(_read("trades.json"))
KINDS, TRADES = _T["kinds"], _T["trades"]
with open(os.path.join(TEMPLATES, "icons.json"), encoding="utf-8") as _fh:
    ICONS = json.load(_fh)
LOOK_IDS = tuple(LOOKS)


def _tz():
    from .build_site import TZ
    return TZ


def bundle() -> dict:
    """Everything the engine reads, as one object. The browser gets exactly this."""
    return {"looks": LOOKS, "pairs": PAIRS, "caps": CAPS, "kinds": KINDS, "trades": TRADES, "tz": _tz(),
            "icons": {k: ICONS[k] for k in ("phone", "menu", "directions", "arrow", "moon")},
            "tpl": {**{p: _read(p + ".html") for p in PAGES}, **{"hero_" + o: _read("hero", o + ".html") for o in OBJECTS}},
            "css": {"base": _read("base.css"), **{k: _read("looks", k + ".css") for k in LOOKS}}, "js": _read("site.js")}


# ------------------------------------------------------------------------------------------------ a tiny template language (same rules in engine.js)
_TOK = re.compile(r"\{\{\{(\w+)\}\}\}|\{\{([#^/]?)([\w.]+)\}\}")
_CACHE: dict = {}


def esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


def _parse(src: str):
    if src in _CACHE:
        return _CACHE[src]
    root: list = []
    stack, pos = [(None, root)], 0
    for m in _TOK.finditer(src):
        if m.start() > pos:
            stack[-1][1].append(("t", src[pos:m.start()]))
        pos = m.end()
        if m.group(1):
            stack[-1][1].append(("r", m.group(1)))
        elif m.group(2) in ("#", "^"):
            kids: list = []
            stack[-1][1].append((m.group(2), m.group(3), kids))
            stack.append((m.group(3), kids))
        elif m.group(2) == "/":
            if stack[-1][0] != m.group(3):
                raise ValueError(f"template: {{{{/{m.group(3)}}}}} closes {stack[-1][0]}")
            stack.pop()
        else:
            stack[-1][1].append(("v", m.group(3)))
    if len(stack) != 1:
        raise ValueError(f"template: {stack[-1][0]} is not closed")
    root.append(("t", src[pos:]))
    _CACHE[src] = root
    return root


def _look(ctx, key):
    if key == ".":
        return ctx[-1]
    for c in reversed(ctx):
        if isinstance(c, dict) and key in c:
            return c[key]
    return ""


def _run(nodes, ctx) -> str:
    out = []
    for n in nodes:
        if n[0] == "t":
            out.append(n[1])
        elif n[0] in "rv":
            v = _look(ctx, n[1])
            v = "" if v is None or v is False else str(v)
            out.append(v if n[0] == "r" else esc(v))
        else:
            v = _look(ctx, n[1])
            if n[0] == "^":
                if not v:
                    out.append(_run(n[2], ctx))
            elif isinstance(v, list):
                out.extend(_run(n[2], ctx + [x]) for x in v)
            elif v:
                out.append(_run(n[2], ctx + [v]))
    return "".join(out)


def mustache(src: str, view: dict) -> str:
    return _run(_parse(src), [view])


# ------------------------------------------------------------------------------------------------ small helpers (ported 1:1)
def txt(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip() if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""


def num(x) -> str:
    x = math.floor(x * 100 + 0.5) / 100
    return str(int(x)) if x == int(x) else str(x)


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.replace("'", "").replace("\u2019", ""))
    s = "".join(c for c in s if ord(c) < 128).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:48].strip("-") or "site"


def phone_parts(raw: str):
    d = re.sub(r"[^0-9]", "", raw)
    if len(d) == 11 and d[0] == "1":
        d = d[1:]
    if len(d) != 10:
        return raw, ""
    return f"({d[:3]}) {d[3:6]}-{d[6:]}", "tel:+1" + d


def clip(s: str, n: int) -> str:
    s = txt(s)
    if len(s) <= n:
        return s
    s = s[:n - 1]
    s = s[:s.rfind(" ")] if " " in s else s
    return re.sub(r"[ ,;:.\-]+$", "", s) + "."


def first_fit(options, n: int) -> str:
    for o in options:
        if len(o) <= n:
            return o
    return clip(options[-1], n)


def join_and(xs) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1] if xs else ""


def split_first(s: str):
    """'We fix leaks. You get a price.' -> ('We fix leaks.', 'You get a price.'); 'Dr. Lee' is not an end."""
    for m in re.finditer(r"[.!?]\s+(?=[A-Z0-9\"'])", s):
        word = re.search(r"(\S*)$", s[:m.start()]).group(1)
        if s[m.start()] == "." and re.fullmatch(r"(Dr|St|Mr|Mrs|Ms|Jr|Sr|No|[A-Z])", word):
            continue
        return s[:m.start() + 1], s[m.end():]
    return s, ""


def initials(name: str) -> str:
    skip = {"the", "and", "of", "a", "an", "llc", "inc", "co", "dds", "pc", "s"}
    w = [x for x in re.findall(r"[A-Za-z0-9]+", name.replace("'", "").replace("\u2019", "")) if x.lower() not in skip]
    return "".join(x[0] for x in w[:2]).upper() or "S"


_HD = {"mon": "Mo", "tue": "Tu", "wed": "We", "thu": "Th", "fri": "Fr", "sat": "Sa", "sun": "Su"}


def hours_text(raw: str) -> str:
    """'Mon-Fri 8am to 5pm, Sat closed' -> 'Mo-Fr 08:00-17:00; Sa off' (what agency/hours.py reads). Unclear = left as it is."""
    s = txt(raw).replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"\b(mon|tue|wed|thu|fri|sat|sun)(?:day|sday|s|nesday|rsday|rs|r|urday)?s?\b\.?", lambda m: _HD[m.group(1).lower()], s, flags=re.I)
    s = re.sub(r"\b(every ?day|daily)\b", "Mo-Su", s, flags=re.I)
    s = re.sub(r"\bclosed\b", "off", s, flags=re.I)
    s = re.sub(r"\bnoon\b", "12:00pm", s, flags=re.I)

    def t(m):
        h, mm, ap = int(m.group(1)), m.group(2) or "00", m.group(3).lower()
        h = (h % 12) + (12 if ap == "p" else 0)
        return f"{h:02d}:{mm}"
    s = re.sub(r"\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\b\.?", t, s, flags=re.I)
    s = re.sub(r"\s*(?:-|\bto\b|\buntil\b|\bthrough\b)\s*", "-", s, flags=re.I)
    s = re.sub(r"\b(Mo|Tu|We|Th|Fr|Sa|Su)\s*:\s*", r"\1 ", s)
    return re.sub(r"\s*(?:&|\band\b)\s*(?=(?:Mo|Tu|We|Th|Fr|Sa|Su)\b)", ",", s)


# colour: a client's own brand colour, kept readable
def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _hex(c):
    return "#" + "".join(f"{v:02x}" for v in c)


def _toward(h, target, minimum, against):
    """Step the colour toward target until it is readable on every background in `against`."""
    a, b = _rgb(h), _rgb(target)
    for k in range(0, 21):
        c = _hex([math.floor(x + (y - x) * k / 20 + 0.5) for x, y in zip(a, b)])
        if all(sitecheck.contrast(c, g) >= minimum for g in against):
            return c
    return target


def brand_palette(p: dict, color: str) -> dict:
    p = dict(p)
    ink = lambda c: "#ffffff" if sitecheck.contrast("#ffffff", c) >= 4.5 else "#000000"  # noqa: E731
    p["accent"] = _toward(color, p["ink"], 3, [p["bg"], p["surface"]])
    p["accent_ink"] = ink(p["accent"])
    p["accent_text"] = _toward(color, p["ink"], 4.5, [p["bg"], p["surface"]])
    rgb = [int(p["hero_bg"][i:i + 2], 16) for i in (1, 3, 5)]
    loud = max(rgb) - min(rgb) > 90 and sitecheck.contrast(color, p["hero_bg"]) < 3                 # a mixed-down brand color on a bright wall looks muddy: use the plain ink
    p["hero_accent"] = p["hero_ink"] if loud else _toward(color, p["hero_ink"], 3, [p["hero_bg"]])
    p["hero_accent_ink"] = ink(p["hero_accent"])
    return p


# ------------------------------------------------------------------------------------------------ intake -> clean facts
def trade_key(raw: str) -> str:
    t = re.sub(r"[^a-z]+", " ", raw.lower()).strip()
    if not t:
        return "default"
    if t.replace(" ", "_") in TRADES:
        return t.replace(" ", "_")
    for k, v in TRADES.items():
        if t == v["label"].lower() or t in v["alias"]:
            return k
    best, size = "default", 0
    for k, v in TRADES.items():
        for a in v["alias"] + ([] if k == "default" else [k.replace("_", " ")]):
            if len(a) > size and re.search(r"\b" + a + r"\b", t):
                best, size = k, len(a)
    return best


def brand_of(look: str, color: str, name: str) -> dict:
    """The site's own colours and mark, for everything else made for this client (posts, cards, brand kit)."""
    lk = LOOKS[look]
    p = brand_palette(lk[lk["native"]], color) if color else lk[lk["native"]]
    return {"accent": p["accent"], "ink": p["ink"], "paper": p["bg"], "mark": initials(name), "on_accent": p["accent_ink"], "surface": p["surface"], "muted": p["muted"], "hero": p["hero_bg"], "look": look}


def _pairs(rows, keys):
    out = []
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict):
            d = {k: txt(r.get(k, "")) for k in keys}
        else:
            r = r if isinstance(r, list) else [r]
            d = {k: txt(r[i]) if i < len(r) else "" for i, k in enumerate(keys)}
        if d[keys[0]]:
            out.append(d)
    return out


def site_from_intake(x: dict, look: str = "", photos=None, logo: str = "") -> dict:
    """The intake (any extra field is optional) -> the site's facts. photos / logo: already stored as img/... files."""
    name = txt(x.get("name"))
    if not name:
        raise ValueError("the intake has no business name")
    trade_in = txt(x.get("trade") or x.get("type") or x.get("industry"))
    key = trade_key(trade_in)
    tr = TRADES[key]
    label = trade_in[:1].upper() + trade_in[1:] if key == "default" and trade_in else tr["label"]
    look = look or txt(x.get("look")) or tr["look"]
    if look not in LOOKS:
        raise ValueError(f"unknown look '{look}' (one of {', '.join(LOOKS)})")
    phone, tel = phone_parts(txt(x.get("phone")))
    town, state, zp = txt(x.get("town") or x.get("city")), txt(x.get("state")), txt(x.get("zip"))
    street = "" if x.get("hide_address") else txt(x.get("address"))
    raw = txt(x.get("hours"))
    h = H.parse(raw)
    if raw and not h["ok"]:
        h = H.parse(hours_text(raw))
    svc, seen = [], {"index", ""}
    for s in _pairs(x.get("services"), ("title", "line", "details", "price")):
        i = base = slugify(s["title"])
        n = 2
        while i in seen:
            i = f"{base}-{n}"
            n += 1
        seen.add(i)
        svc.append({**s, "id": i})
    areas = []
    for a in x.get("areas") if isinstance(x.get("areas"), list) else re.split(r"[,;\n]", x.get("areas") or ""):
        a = txt(a)
        if a and a.lower() not in [z.lower() for z in areas]:
            areas.append(a)
    revs = [r for r in _pairs(x.get("reviews"), ("text", "name", "source")) if r["name"]]
    soc = x.get("social") if isinstance(x.get("social"), dict) else {}
    social = []
    for k, t in (("google", "Google"), ("facebook", "Facebook"), ("instagram", "Instagram"), ("tiktok", "TikTok"), ("youtube", "YouTube"), ("nextdoor", "Nextdoor")):
        u = txt(soc.get(k) or x.get(k))
        if re.match(r"https://\S+$", u):
            social.append({"t": t, "url": u})
    https = lambda v: txt(v) if re.match(r"https://\S+$", txt(v)) else ""  # noqa: E731
    cols = x.get("colors") if isinstance(x.get("colors"), dict) else {}
    color = txt(cols.get("accent") or x.get("brand_color")).lower()
    color = color if re.match(r"#[0-9a-f]{6}$", color) else ""
    dom = re.sub(r"^https?://", "", txt(x.get("domain") or x.get("website")).lower()).strip("/")
    return {"v": 2, "kind": "multi", "sample": bool(x.get("sample")), "slug": slugify(name), "look": look, "name": name, "trade": key, "label": label,
            "phone": phone, "tel": tel, "email": txt(x.get("email")) if re.match(r"\S+@\S+\.\S+$", txt(x.get("email"))) else "",
            "street": street, "town": town, "state": state, "zip": zp, "domain": dom if re.match(r"[a-z0-9.-]+\.[a-z]{2,}$", dom) else "",
            "tz": txt(x.get("tz")) or _tz().get(state.upper(), ""), "hours": {"raw": raw, "ok": h["ok"], "week": h["week"]},
            "headline": txt(x.get("headline")), "tagline": txt(x.get("tagline")), "about": [t for t in (txt(p) for p in re.split(r"\n+", str(x.get("about") or ""))) if t],
            "services": svc, "areas": areas, "reviews": revs, "faq": _pairs(x.get("faq"), ("q", "a")), "team": _pairs(x.get("team"), ("name", "role", "line")),
            "licence": txt(x.get("license") or x.get("licence")), "founded": txt(x.get("founded")), "booking": https(x.get("booking_url")),
            "review_url": https(x.get("review_url")), "social": social, "form": txt(x.get("form")) or "netlify",
            "brand_color": color, "brand": brand_of(look, color, name), "package": txt(x.get("package")), "photos": photos or [], "logo": logo}


def todo(s: dict) -> dict:
    """What is missing, and what the client must read before it goes live."""
    miss = []
    for ok, t in ((s["tel"], "a phone number"), (s["email"], "an email address (the form needs one to arrive at)"), (s["services"], "the services (at least three)"),
                  (s["about"], "two or three sentences about the business"), (s["hours"]["ok"], "opening hours we can read, like: Mon-Fri 8am-5pm; Sat 9am-12pm"),
                  (s["town"] and s["state"], "town and state"), (s["domain"], "the web address"), (s["photos"], "photos (three to six of their own work)"), (s["logo"], "a logo file")):
        if not ok:
            miss.append(t)
    for sv in s["services"]:
        if not sv["line"]:
            miss.append(f"one line about: {sv['title']}")
    n = len([1 for sv in s["services"] if not sv["details"]])
    if n:
        miss.append(f"a longer text for {n} of {len(s['services'])} services (each one with a text gets its own page)")
    read = ["Every page once, on a phone: names, prices, towns, hours.", "The tips: general advice for the trade, not promises. Remove any the client does not like.",
            "Privacy, terms and accessibility pages: plain starting texts. The client is responsible for them; a lawyer can check them."]
    if s["reviews"]:
        read.append("Every review: real, word for word, and the customer is fine with it.")
    if any(not p.get("own_alt") for p in s["photos"]):
        read.append("Photo descriptions: write what is in each picture (for blind visitors and for search).")
    return {"missing": miss, "read": read}


# ------------------------------------------------------------------------------------------------ facts -> pages
RING = ((79, 21), (21, 79), (21, 21), (79, 79), (50, 8), (50, 92), (86, 50), (14, 50))


def _obj(s, look):
    o = LOOKS[look]["object"]
    if o in ("dial", "week", "track") and not s["hours"]["ok"]:
        o = "index"
    if o == "rings" and len(s["areas"]) < 2:
        o = "index"
    if o in ("ticket", "menu", "index") and len(s["services"]) < 2:
        o = "sign"
    return o


def _short(m):
    m %= 1440
    hh, mm = m // 60, m % 60
    return f"{hh % 12 or 12}{':%02d' % mm if mm else ''}{'am' if hh < 12 else 'pm'}"


def _hours_view(s) -> dict:
    hrs = s["hours"]
    if not hrs["ok"]:
        return {"has_hours": False, "hours_fallback": f"Listed as: {hrs['raw']}" if hrs["raw"] else "Ask us for today's hours."}
    week, rows, i = hrs["week"], [], 0
    while i < 7:
        j = i
        while j + 1 < 7 and week[j + 1] == week[i]:
            j += 1
        rows.append({"d": H.NAMES[i] if i == j else f"{H.NAMES[i]} - {H.NAMES[j]}", "h": ", ".join(H.span(t) for t in week[i]) if week[i] else "Closed",
                     "days": ",".join(str(k) for k in range(i, j + 1)), "n": j - i + 1, "at": i})
        i = j + 1
    opened = [r for r in rows if r["h"] != "Closed"]
    v = {"has_hours": bool(opened), "hours_rows": rows, "hours_summary": [f"{r['d']} {r['h']}" for r in opened], "hours_fallback": "Ask us for today's hours."}
    if not opened:
        return v
    v["hours_first"] = f"{opened[0]['d']} {opened[0]['h']}"
    main = opened[0]
    for r in opened:
        if r["n"] > main["n"]:
            main = r
    iv = week[main["at"]]
    cuts = []
    for a, b in iv:
        cuts += [[a, b]] if b <= 1440 else [[a, 1440], [0, b - 1440]]
    cuts.sort()
    parts, at = [], 0
    for a, b in cuts:
        if a > at:
            parts.append(f"var(--face) {num(at / 4)}deg {num(a / 4)}deg")
        parts.append(f"var(--accent) {num(a / 4)}deg {num(b / 4)}deg")
        at = max(at, b)
    if at < 1440:
        parts.append(f"var(--face) {num(at / 4)}deg 360deg")
    full = iv[0][0] == 0 and iv[-1][1] >= 1440
    v.update(dial_css=f"conic-gradient({','.join(parts)})", dial_days=main["d"], dial_open="Open" if full else H.clock(iv[0][0]), dial_close="24 hours" if full else f"to {H.clock(iv[-1][1])}",
             dial_label=f"{main['d']}: {main['h']}")
    lo = min(d[0][0] for d in week if d) - 60
    hi = max(d[-1][1] for d in week if d) + 60
    v["week7"] = [{"i": k, "d": H.NAMES[k], "top": num(100 * (d[0][0] - lo) / (hi - lo)) if d else "0", "len": num(100 * (d[-1][1] - d[0][0]) / (hi - lo)) if d else "0",
                   "h": f"{_short(d[0][0])} {_short(d[-1][1])}" if d else "Closed",
                   "long": f"{_short(d[0][0])} to {_short(d[-1][1])}" if d else "Closed"} for k, d in enumerate(week)]
    return v


def _name_words(name):
    out, buf = [], ""
    for w in name.split(" "):
        if re.fullmatch(r"(llc|inc\.?|co\.?)", w, flags=re.I):
            continue
        buf = f"{buf} {w}".strip()
        if len(buf) >= 4:
            out.append(buf)
            buf = ""
    if buf:
        out = out[:-1] + [out[-1] + " " + buf] if out else [buf]
    if len(out) > 4:
        out = out[:3] + [" ".join(out[3:])]
    return [{"t": w, "n": num(max(1.6, sum(CAPS.get(c, 0.5) for c in w.upper())))} for w in out]


def base_view(s: dict, opts: dict) -> dict:
    tr = TRADES[s["trade"]]
    kd = KINDS[tr["kind"]]
    town = f"{s['town']}, {s['state']}" if s["town"] and s["state"] else s["town"] or s["state"]
    first, rest = split_first(s["about"][0]) if s["about"] else ("", "")
    head = s["headline"] or s["tagline"] or (f"{s['label']} in {s['town']}" if s["town"] else s["name"])
    lead = s["tagline"] if s["headline"] and s["tagline"] else first
    left = " ".join(([rest] if rest else []) + s["about"][1:]) if lead == first else " ".join(s["about"])
    addr = ", ".join(z for z in (s["street"], s["town"], " ".join(z for z in (s["state"], s["zip"]) if z)) if z) if s["street"] else ""
    q = quote(f"{s['name']}, {addr or town}", safe="!'()*")
    svcs = []
    for sv in s["services"]:
        own = f"service-{sv['id']}.html" if sv["details"] else ""
        svcs.append({**sv, "own": own, "href": own or f"services.html#{sv['id']}"})
    kind = tr["kind"]
    cta = "Book online" if s["booking"] else kd["cta"]
    v = {"look": s["look"], "mode": LOOKS[s["look"]]["native"], "name": s["name"], "label": s["label"], "town": s["town"], "town_state": town, "initials": initials(s["name"]),
         "kicker": f"{s['label']} in {town}" if town else s["label"], "headline": head, "lead": lead, "about": left, "about_paras": s["about"], "about_more": len(s["about"]) > 1 or bool(s["team"]),
         "phone": s["phone"] if s["tel"] else "", "tel": s["tel"], "email": s["email"], "address_line": addr, "google": "https://www.google.com/maps/search/?api=1&query=" + q,
         "apple": "https://maps.apple.com/?q=" + q, "licence": s["licence"], "social": s["social"], "booking": s["booking"], "review_url": s["review_url"],
         "cta": cta, "cta_href": s["booking"] or "contact.html", "form_title": kd["form"], "form_need": kd["need"], "form_hint": kd["msg"],
         "services_title": "Practice areas" if s["trade"] == "law" else kd["services"], "services": svcs, "services6": svcs[:6],
         "cta_line": {"trade": "Tell us what needs doing.", "care": "Find a time that suits you.", "food": "Come by, or call ahead.", "shop": "Come by, or call ahead.",
                      "office": "Start with a short talk.", "club": "Come and see it for yourself."}[kind],
         "tips_title": kd["tips"], "tips": [{"t": a, "l": b} for a, b in tr["tips"]], "has_tips": bool(tr["tips"]) and not opts.get("no_tips"),
         "where_title": "Where we work" if kind == "trade" and s["areas"] else "Find us", "has_areas": bool(s["areas"]), "areas_line": join_and(s["areas"]),
         "areas": [{"t": a, "base": a.lower() == s["town"].lower()} for a in s["areas"]],
         "reviews": s["reviews"], "has_reviews": bool(s["reviews"]), "team": s["team"], "has_team": bool(s["team"]), "photos": s["photos"], "has_photos": bool(s["photos"]), "photos3": s["photos"][:3], "photos_n": min(4, len(s["photos"])),
         "logo": s["logo"], "year": opts["today"][:4], "made": f"{MONTHS[int(opts['today'][5:7]) - 1]} {int(opts['today'][8:10])}, {opts['today'][:4]}",
         "credit": opts.get("credit", ""), "credit_url": opts.get("credit_url", ""), "theme_script": THEME_SCRIPT}
    v.update(_hours_view(s))
    for k in ("phone", "menu", "directions", "arrow", "moon"):
        v["i_" + k] = (f'<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{ICONS[k]}</svg>')
    v["object"] = _obj(s, s["look"])
    others = [a for a in s["areas"] if a.lower() != s["town"].lower()][:8]
    v["ring_towns"] = [{"t": a, "x": RING[i][0], "y": RING[i][1]} for i, a in enumerate(others)]
    v["name_words"] = _name_words(s["name"])
    d = re.sub(r"[^0-9]", "", v["phone"])
    v.update(plate_top=town or s["label"], plate_main=f"{d[:3]} {d[3:6]} {d[6:]}" if d else v["initials"], plate_low=s["name"])
    v["plate_facts"] = [{"k": k, "v": z} for k, z in (("Name", s["name"]), ("Trade", s["label"]), ("Base", town), ("Phone", v["phone"]), ("License", s["licence"])) if z][:4]
    blocks = [{"small": "In", "t": s["town"]}] if s["town"] else []
    blocks += [{"small": "", "t": sv["title"]} for sv in s["services"][:3]]
    blocks += [{"small": opened, "t": hh} for opened, hh in [(r["d"], r["h"]) for r in v.get("hours_rows", []) if r["h"] != "Closed"][:1]]
    blocks += [{"small": "Call", "t": v["phone"]}] if v["phone"] else []
    v["blocks"] = [{**b, "n": i + 1} for i, b in enumerate(blocks[:6])]
    v["facts"] = [{"k": k, "v": z} for k, z in (("Based in", town), ("Works in", v["areas_line"] if kind == "trade" else ""), ("Since", s["founded"]), ("License", s["licence"]), ("Address", addr), ("Phone", v["phone"])) if z]
    faq = [{"q": f["q"], "a": f["a"]} for f in s["faq"] if f["a"]]
    if s["areas"] and kind == "trade":
        faq.append({"q": "Which towns do you work in?", "a": v["areas_line"] + "."})
    if s["services"]:
        faq.append({"q": f"What does {s['name']} do?", "a": join_and([sv["title"] for sv in s["services"]]) + "."})
    if v.get("has_hours"):
        faq.append({"q": "When are you open?", "a": "; ".join(v["hours_summary"]) + "."})
    ways = [f"call {v['phone']}"] if v["phone"] else []
    ways += [f"write to {s['email']}"] if s["email"] else []
    ways += ["use the form on this page"] if s["form"] != "none" else []
    if ways:
        w = ", ".join(ways[:-1]) + " or " + ways[-1] if len(ways) > 1 else ways[0]
        faq.append({"q": "How do I reach you?", "a": w[0].upper() + w[1:] + "."})
    v["faq"] = faq
    return v


def _ld_business(s, v, url):
    d = {"@context": "https://schema.org", "@type": TRADES[s["trade"]]["schema"], "name": s["name"]}
    if url:
        d["@id"], d["url"] = url + "/#business", url + "/"
    if s["tel"]:
        d["telephone"] = s["tel"][4:]
    if s["email"]:
        d["email"] = s["email"]
    if s["town"]:
        a = {"@type": "PostalAddress", "streetAddress": s["street"], "addressLocality": s["town"], "addressRegion": s["state"], "postalCode": s["zip"], "addressCountry": "US"}
        d["address"] = {k: z for k, z in a.items() if z}
    if s["areas"]:
        d["areaServed"] = [{"@type": "City", "name": a} for a in s["areas"]]
    if s["hours"]["ok"]:
        spec = H.schema_spec(s["hours"])
        if spec:
            d["openingHoursSpecification"] = spec
    if s["services"]:
        d["makesOffer"] = [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": x["title"], **({"description": x["line"]} if x["line"] else {})}} for x in s["services"]]
    if url and s["photos"]:
        d["image"] = [url + "/" + p["src"] for p in s["photos"]]
    if s["social"]:
        d["sameAs"] = [x["url"] for x in s["social"]]
    return d


def _js(d) -> str:
    return json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def css_for(s: dict, bdl: dict) -> str:
    lk = bdl["looks"][s["look"]]
    out = []
    for fam, file, w in lk["fonts"]:
        out.append(f"@font-face{{font-family:'{fam}';src:url(fonts/{file}.woff2) format('woff2');font-weight:{w};font-display:swap}}")
    for m in ("light", "dark"):
        p = brand_palette(lk[m], s["brand_color"]) if s["brand_color"] else lk[m]
        sel = f":root,[data-theme={m}]" if m == lk["native"] else f"[data-theme={m}]"
        out.append((m == lk["native"], sel + "{color-scheme:" + m + ";" + ";".join(f"--{k.replace('_', '-')}:{c}" for k, c in p.items()) + "}"))
    out = [o for o in out if isinstance(o, str)] + [o[1] for o in sorted((o for o in out if not isinstance(o, str)), key=lambda o: not o[0])]
    out.append(f":root{{--display:{lk['display']};--body:{lk['body']};--radius:{lk['radius']}}}")
    css = "\n".join(out) + "\n" + bdl["css"]["base"] + "\n" + bdl["css"][s["look"]]
    css = re.sub(r"/\*[\s\S]*?\*/", "", css)
    return re.sub(r"\s*\n\s*", "\n", css).strip() + "\n"


def legal_pages(s, v) -> list:
    n = s["name"]
    host = {"netlify": "The form is delivered to us by the company that hosts this website.", "mailto": "The form opens your own email app. Nothing is stored on this website."}.get(
        s["form"], "The form is delivered to us by an outside form service." if s["form"].startswith("formspree:") else "")
    priv = [{"h": "What we collect", "p": ["Only what you send us: your name, phone number, email address and message." if s["form"] != "none" else "This website has no form. If you call or write, we see what you tell us."] + ([host] if host else [])},
            {"h": "What we use it for", "p": ["To answer you and to do the work you ask for. We do not sell your details."]},
            {"h": "Cookies and tracking", "p": ["This website sets no cookies and has no ads or visitor tracking. If you switch between light and dark, that choice is saved on your own device only.",
                                                "Like every website, the hosting company may keep short technical logs, such as an IP address, for security."]},
            {"h": "Links to other sites", "p": ["The map and other outside links take you to other companies. Their own privacy rules apply there."]},
            {"h": "Your choices", "p": ["Ask us what we hold about you, or ask us to delete it. This form is not meant for children under 13."]}]
    terms = [{"h": "What this website is", "p": [f"General information about {n}. It is not an offer or a contract. Prices, hours and services can change."]},
             {"h": "Prices and work", "p": [f"Any work is agreed directly between you and {n}."]},
             {"h": "Tips on this website", "p": ["The tips are general. Your situation can be different, so ask before you act on them. In an emergency call 911."]},
             {"h": "Content", "p": [f"The words, logo and pictures belong to {n} or are used with permission."]}]
    if s["trade"] == "law":
        terms.append({"h": "No legal advice", "p": ["Nothing here is legal advice. Sending a message does not make you a client."]})
    if s["trade"] in ("dentist", "chiropractor", "physio", "med_spa", "massage", "vet"):
        terms.append({"h": "No medical advice", "p": ["Nothing here is medical advice. Please do not send health details by form."]})
    acc = [{"h": "Our aim", "p": ["Everyone should be able to use this website, including with a screen reader or only a keyboard. We build toward the WCAG 2.1 AA guidelines."]},
           {"h": "What is in place", "p": ["Readable text contrast, buttons large enough to tap, labels on every form field, a visible keyboard focus, and less motion if your device asks for it."]},
           {"h": "Something does not work?", "p": ["Tell us which page and what happened. We will help you directly and work on a fix."]}]
    return [("privacy", "Privacy", f"How {n} handles what you send through this website.", priv), ("terms", "Terms of use", f"The short rules for using the {n} website.", terms),
            ("accessibility", "Accessibility", f"How {n} keeps this website usable for everyone.", acc)]


def render(s: dict, mode: str, opts: dict, bdl: dict) -> dict:
    """facts -> {path: text}. opts: today 'YYYY-MM-DD', url, credit, credit_url. Fonts and pictures are copied by write_site."""
    v = base_view(s, opts)
    T = bdl["tpl"]
    url = (opts.get("url") or (("https://" + s["domain"]) if s["domain"] and mode == "final" else "")).rstrip("/")
    lk = LOOKS[s["look"]]
    form = s["form"]
    attrs = {"netlify": 'action="thanks.html" data-netlify="true" netlify-honeypot="company"', "mailto": f'action="mailto:{esc(s["email"])}" enctype="text/plain" data-mailto="{esc(s["email"])}"'}.get(form, "")
    if form.startswith("formspree:"):
        attrs = f'action="https://formspree.io/f/{esc(re.sub(r"[^A-Za-z0-9]", "", form[10:]))}"'
    if form == "mailto" and not s["email"]:
        attrs = ""
    v.update(form_attrs=attrs + (' data-preview="1"' if mode == "demo" else ""), has_form=bool(attrs), photos_home=v["has_photos"], root="",
             robots="noindex, nofollow" if mode == "demo" else "index, follow", theme_color=lk[lk["native"]]["bg"], font0=lk["fonts"][0][1],
             demo="" if mode != "demo" else "<b>Sample site.</b> A made-up business, to show the design." if s["sample"] else f"<b>Preview</b> for {esc(s['name'])}. Not the official site yet.",
             og_image=url + "/" + s["photos"][0]["src"] if url and mode == "final" and s["photos"] else "",
             site_data=_js({"tz": s["tz"], "week": s["hours"]["week"] if s["hours"]["ok"] else None}))
    v["photos_about"] = v["has_photos"]
    fifth = "reviews" if s["reviews"] else "areas" if len(s["areas"]) > 1 else ""
    nav = [("services", "Services")] + ([(fifth, "Reviews" if fifth == "reviews" else "Areas")] if fifth else []) + [("about", "About"), ("contact", "Contact")]
    v["object_html"] = mustache(T["hero_" + v["object"]], v).strip()
    where, cta = mustache(T["where"], v).strip(), mustache(T["cta"], v).strip()
    revs = mustache(T["reviews"], v).strip() if s["reviews"] else ""
    biz = {"json": _js(_ld_business(s, v, url))}
    town = v["town_state"]
    files, listed = {}, []

    def page(name, tpl, title, desc, h1="", sub="", crumb=None, extra=None, index=True, body_id="", ld=True):
        w = {**v, "page": body_id or name, "title": title, "description": desc, "h1": h1, "sub": sub, "crumb": crumb[0] if crumb else "", "crumb_href": crumb[1] if crumb else "",
             "where_html": where, "cta_html": cta, "reviews_html": revs, **(extra or {})}
        w["canonical"] = (url + "/" + ("" if name == "index" else name + ".html")) if url and mode == "final" and index else ""
        if not index:
            w["robots"] = "noindex"
        w["head_html"] = mustache(T["head"], w).strip()
        w["ld"] = ([biz] if ld else []) + ([{"json": _js(extra["ld2"])}] if extra and extra.get("ld2") else [])
        if crumb and url:
            w["ld"].append({"json": _js({"@context": "https://schema.org", "@type": "BreadcrumbList", "name": "Breadcrumb", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": crumb[0], "item": url + "/" + ("" if crumb[1] == "index.html" else crumb[1])}, {"@type": "ListItem", "position": 2, "name": h1}]})})
        w["nav"] = [{"href": a + ".html", "t": t, "here": a == name or (a == "services" and name.startswith("service-"))} for a, t in nav]
        w["main"] = re.sub(r"\n\s*\n+", "\n", mustache(T[tpl], w)).strip()
        files[name + ".html"] = re.sub(r"\n\s*\n+", "\n", mustache(T["page"], w))
        if index:
            listed.append(name)

    n, home = s["name"], ("Home", "index.html")
    names = [x["title"] for x in s["services"]]
    call = f" Call {v['phone']}." if v["phone"] else ""
    what = f"{s['label']} in {town}" if town else s["label"]
    page("index", "home", first_fit([f"{what} | {n}", f"{s['label']} in {s['town']} | {n}", f"{n} | {s['label']}", n], 62),
         clip(f"{n}: {what}. " + (join_and(names[:3]) + "." if names else "") + call + (" " + v["lead"] if v["lead"] else ""), 158))
    page("services", "services", first_fit([f"{v['services_title']} | {n}", f"Services | {n}", n], 62), clip(f"What {n} does{' in ' + town if town else ''}: {join_and(names).lower()}.{call} See each service and ask about it online.", 158),
         h1=v["services_title"], sub=v["kicker"], crumb=home,
         extra={"services": [{**x, "href": x["own"] or "contact.html?need=" + quote(x["title"], safe="!'()*"), "go": "Read more" if x["own"] else "Ask about this"} for x in v["services"]]})
    for x in v["services"]:
        if x["own"]:
            page(x["own"][:-5], "service", first_fit([f"{x['title']} in {town} | {n}" if town else f"{x['title']} | {n}", f"{x['title']} | {n}", x["title"]], 62), clip(f"{x['title']} from {n}{' in ' + town if town else ''}. {x['line'] or x['details']}{call}", 158),
                 h1=x["title"], sub=x["line"], crumb=(v["services_title"], "services.html"),
                 extra={"service_title": x["title"], "price": x["price"], "paras": [x["details"]], "need_href": s["booking"] or "contact.html?need=" + quote(x["title"], safe="!'()*"),
                        "others": [o for o in v["services"] if o["id"] != x["id"]][:4], "has_others": len(v["services"]) > 1,
                        "ld2": {"@context": "https://schema.org", "@type": "Service", "name": x["title"], "description": x["details"], "provider": {"@type": TRADES[s["trade"]]["schema"], "name": n},
                                **({"areaServed": [{"@type": "City", "name": a} for a in s["areas"]]} if s["areas"] else {})}})
    if fifth == "areas":
        page("areas", "areas", first_fit([f"Towns we serve around {s['town']} | {n}" if s["town"] else f"Towns we serve | {n}", f"Towns we serve | {n}", n], 62), clip(f"{n} works in {v['areas_line']}.{call} Not on the list? Ask, it takes a minute.", 158),
             h1="Towns we serve", sub=v["kicker"], crumb=home)
    if fifth == "reviews":
        page("reviews", "reviews_page", first_fit([f"Reviews | {n}", n], 62), clip(f"What customers wrote about {n}{' in ' + town if town else ''}, word for word, with their names.{call}", 158), h1=f"Reviews of {n}", sub="Word for word, from customers.", crumb=home)
    page("about", "about", first_fit([f"About {n} | {what}", f"About {n}", n], 62), clip(f"About {n}, {what[0].lower() + what[1:]}. {' '.join(s['about'])}{call}", 158), h1=f"About {n}", sub=v["kicker"], crumb=home)
    page("contact", "contact", first_fit([f"Contact {n} | {town}" if town else f"Contact {n}", f"Contact {n}", n], 62), clip(f"Contact {n}{' in ' + town if town else ''}: phone, email, opening hours, address and a short form.{call}", 158),
         h1="Contact", sub=" or ".join(z for z in ("Call" if v["phone"] else "", "send a message" if attrs else "") if z).capitalize() + "." if v["phone"] or attrs else "", crumb=home,
         extra={"ld2": {"@context": "https://schema.org", "@type": "FAQPage", "name": f"Quick answers from {n}", "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in v["faq"]]}} if v["faq"] else None)
    for key, h1, sub, secs in legal_pages(s, v):
        page(key, "legal", first_fit([f"{h1} | {n}", h1], 62), clip(sub, 158), h1=h1, sub=sub, crumb=home, extra={"legal": secs}, body_id="legal")
    page("thanks", "simple", first_fit([f"Thank you | {n}", "Thank you"], 62), f"Your message to {n} was sent.", h1="Thank you", sub=f"Your message is on its way to {n}." + (f" In a hurry? Call {v['phone']}." if v["phone"] else ""), index=False, body_id="simple")
    page("404", "simple", first_fit([f"Page not found | {n}", "Page not found"], 62), "This page does not exist.", h1="Page not found", sub="The address may have changed. The home page has everything.", index=False, body_id="simple", extra={"root": "" if mode == "demo" else "/"})
    if mode != "demo":
        files["404.html"] = re.sub(r'href="((?:contact|index|services)\.html)', r'href="/\1', files["404.html"])
    files["site.css"] = css_for(s, bdl)
    files["site.js"] = bdl["js"]
    pal = brand_palette(lk[lk["native"]], s["brand_color"]) if s["brand_color"] else lk[lk["native"]]
    files["favicon.svg"] = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="{pal["accent"]}"/><text x="32" y="42" text-anchor="middle" '
                            f'font-family="Arial,Helvetica,sans-serif" font-size="27" font-weight="700" fill="{pal["accent_ink"]}">{esc(v["initials"])}</text></svg>\n')
    files["robots.txt"] = "User-agent: *\nDisallow: /\n" if mode == "demo" else "User-agent: *\nAllow: /\n" + (f"Sitemap: {url}/sitemap.xml\n" if url else "")
    files["_headers"] = ("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: SAMEORIGIN\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
                         f"  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' '{THEME_HASH}'; form-action 'self'{' https://formspree.io' if form.startswith('formspree:') else ''}{' mailto:' if form == 'mailto' else ''}; "
                         "frame-ancestors 'self'; base-uri 'self'\n/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n/img/*\n  Cache-Control: public, max-age=604800\n")
    if mode == "final" and url:
        files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                + "".join(f"  <url><loc>{esc(url)}/{'' if x == 'index' else x + '.html'}</loc><lastmod>{opts['today']}</lastmod></url>\n" for x in listed) + "</urlset>\n")
    return files


THEME_HASH = "sha256-" + base64.b64encode(hashlib.sha256(THEME_SCRIPT.encode()).digest()).decode()


# ------------------------------------------------------------------------------------------------ pictures and files (Python only)
def image_size(b: bytes):
    """(w, h) of a png / jpg / webp from its first bytes, or (0, 0)."""
    try:
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", b[16:24])
        if b[:2] == b"\xff\xd8":
            i = 2
            while i + 9 < len(b):
                if b[i] != 0xFF:
                    i += 1
                    continue
                if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
                    hh, ww = struct.unpack(">HH", b[i + 5:i + 9])
                    return ww, hh
                if b[i + 1] == 0xFF or 0xD0 <= b[i + 1] <= 0xD9:
                    i += 1 if b[i + 1] == 0xFF else 2
                    continue
                i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
        if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
            if b[12:16] == b"VP8X":
                return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
            if b[12:16] == b"VP8L":
                n = int.from_bytes(b[21:25], "little")
                return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
            if b[12:16] == b"VP8 ":
                w, h = struct.unpack("<HH", b[26:30])
                return w & 0x3FFF, h & 0x3FFF
    except (struct.error, IndexError):
        pass
    return 0, 0


def _kind(b: bytes) -> str:
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if b[:2] == b"\xff\xd8":
        return "jpg"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    return "svg" if re.match(rb"\s*(<\?xml|<svg|<!--)", b[:200]) else ""


def load_images(x: dict, base_dir: str):
    """intake photos / logo (file next to the intake, or a data: address) -> (photos, logo, {path: bytes}, notes). Never downloads."""
    blobs, notes = {}, []

    def get(src):
        src = src if isinstance(src, str) else ""
        if src.startswith("data:"):
            try:
                return base64.b64decode(src.split(",", 1)[1], validate=False)
            except (IndexError, binascii.Error):
                return None
        if re.match(r"[a-z]+://", src):
            notes.append(f"a picture is only a web address: save the file next to the intake first ({src[:70]})")
            return None
        real, root = os.path.realpath(os.path.join(base_dir, src)), os.path.realpath(base_dir)
        if not real.startswith(root + os.sep) or not os.path.isfile(real):
            notes.append(f"picture not found next to the intake: {src[:70]}")
            return None
        with open(real, "rb") as fh:
            return fh.read()
    photos = []
    for p in (x.get("photos") or [])[:12] if isinstance(x.get("photos"), list) else []:
        src, alt = (p.get("src") or p.get("file") or p.get("data") or "", txt(p.get("alt") or p.get("caption"))) if isinstance(p, dict) else (p, "")
        b = get(src) if src else None
        k = _kind(b) if b else ""
        if b and k in ("png", "jpg", "webp"):
            w, h = image_size(b)
            path = f"img/photo-{len(photos) + 1}.{k}"
            blobs[path] = b
            photos.append({"src": path, "alt": alt or f"{txt(x.get('name'))}, photo {len(photos) + 1}", "own_alt": bool(alt), "w": w, "h": h})
            if len(b) > 400_000:
                notes.append(f"photo {len(photos)} is {len(b) // 1024} KB: shrink it to under 400 KB (1600 px wide is enough)")
        elif b:
            notes.append(f"photo not used, it is not a jpg, png or webp: {str(src)[:60]}")
    logo = ""
    lg = x.get("logo")
    lg = (lg.get("src") or lg.get("data") or "") if isinstance(lg, dict) else lg
    if lg:
        b = get(lg)
        k = _kind(b) if b else ""
        if k:
            logo = f"img/logo.{k}"
            blobs[logo] = b
    return photos, logo, blobs, notes


def write_site(x: dict, out: str, base_dir=".", look="", final=False, url="", cfg=None, today="", make_zip=True) -> dict:
    """Intake -> <out>/site/ + zip + site.json + check.json + BEFORE_LAUNCH.txt."""
    photos, logo, blobs, notes = load_images(x, base_dir)
    s = site_from_intake(x, look, photos, logo)
    ag = (cfg or {}).get("agency") or {}
    ph = set((cfg or {}).get("_placeholders") or [])
    opts = {"today": today or dt.date.today().isoformat(), "url": url, "credit": "" if "agency.name" in ph else ag.get("name", ""), "credit_url": ag.get("website", "") if "agency.name" not in ph else ""}
    if final and s["sample"]:
        raise ValueError("this intake is a made-up sample: it can never be built as a live site")
    mode = "final" if final else "demo"
    files = {k: t.encode("utf-8") for k, t in render(s, mode, opts, bundle()).items()}
    for _, f, _w in LOOKS[s["look"]]["fonts"]:
        for name in (f + ".woff2", f + "-OFL.txt"):
            with open(os.path.join(MULTI, "fonts", name), "rb") as fh:
                files["fonts/" + name] = fh.read()
    files.update(blobs)
    sdir = os.path.join(out, "site")
    marker = os.path.join(out, "site.json")
    if os.path.isdir(sdir) and os.listdir(sdir):
        if not os.path.isfile(marker):
            raise ValueError(f"{sdir} already holds other files: choose an empty --out folder")
        shutil.rmtree(sdir)
    ensure_dir(sdir)
    for name, b in files.items():
        p = os.path.join(sdir, *name.split("/"))
        ensure_dir(os.path.dirname(p))
        with open(p, "wb") as fh:
            fh.write(b)
    with open(marker, "w", encoding="utf-8") as fh:
        json.dump(s, fh, ensure_ascii=False, indent=1)
    zpath = ""
    if make_zip:
        zpath = os.path.join(out, s["slug"] + ".zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for name in sorted(files):
                zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, files[name])
    lk = LOOKS[s["look"]]
    pals = [brand_palette(lk[m], s["brand_color"]) if s["brand_color"] else lk[m] for m in ("light", "dark")]
    rep = sitecheck.check_dir(sdir, palette=pals[0], pairs=PAIRS, mode=mode)
    dark = sitecheck.low_pairs(pals[1], PAIRS)
    if dark:
        rep["ok"] = False
        rep["hard_fails"].append("dark mode, low contrast: " + "; ".join(dark))
    td = todo(s)
    td["missing"] += notes
    rep["todo"] = td
    rep["about"] = "Our own file check (agency/sitecheck.py). These are not Google or Lighthouse scores: never show them to a client as such."
    with open(os.path.join(out, "check.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1)
    with open(os.path.join(out, "BEFORE_LAUNCH.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(todo_text(s, td))
    return {"dir": out, "site_dir": sdir, "zip": zpath, "check": rep, "site": s, "pages": [f for f in files if f.endswith(".html")]}


def todo_text(s, td) -> str:
    return (f"{s['name']}: before this website goes live\n\nAsk the client for\n" + ("".join(f"[ ] {t}\n" for t in td["missing"]) or "Nothing is missing.\n")
            + "\nThe client reads and says yes to\n" + "".join(f"[ ] {t}\n" for t in td["read"])
            + "\nLast steps\n[ ] Build again with --final, put the site folder online, send yourself one test message through the form.\n[ ] Open the site on a phone and tap the phone number and the map.\n")


def export_web(dest: str = "") -> str:
    """Write what the browser engine needs: engine-data.json + the fonts."""
    dest = dest or WEB
    ensure_dir(os.path.join(dest, "fonts"))
    p = os.path.join(dest, "engine-data.json")
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({**bundle(), "theme_script": THEME_SCRIPT, "theme_hash": THEME_HASH}, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    for f in sorted(os.listdir(os.path.join(MULTI, "fonts"))):
        shutil.copyfile(os.path.join(MULTI, "fonts", f), os.path.join(dest, "fonts", f))
    return p
