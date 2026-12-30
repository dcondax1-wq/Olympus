"""Sections + facts + brand -> one HTML file with everything inside (fonts, pictures, style, the small form script). No framework, nothing fetched.

A look is a stylesheet beside this file plus its fonts, its first words and its pictures. A section is a dict {id, type, ...words}; words may hold {fact} tokens.
Text a client gave us is always escaped; the only HTML is written here."""
import base64, functools, html, json, pathlib, re
from ..calls import listed

HERE = pathlib.Path(__file__).resolve().parent; REPO = HERE.parents[2]
MADE = "Made by us with our own 3D garden (agency/os/sections/art/garden.py). An illustration, not a photo of finished work."
SHOT = "Screenshot of our own concept page. Cedar & Co. is an invented business."
W = "tools/web_public/agency/f/kit/fonts/"
STYLES = {
    "garden": {"trades": "garden landscap florist nursery tree lawn interior", "fonts": (("Head", "600", "agency/content/fonts/cormorant-garamond-latin-600-normal.woff2"), ("Text", "300 900", "tools/web_public/agency/demos/fonts/figtree-var.woff2")), "theme": "#F7F1E4",
               "colors": {"ivory": "#F7F1E4", "ink": "#23291F", "green": "#1F3A2C", "soft": "#53594A", "sand": "#ECE3D1"}, "pairs": (("ink", "ivory", 4.5), ("soft", "ivory", 4.5), ("ivory", "green", 4.5), ("ink", "sand", 4.5), ("soft", "sand", 4.5))},
    "workshop": {"trades": "bike cycle bicycle repair mechanic auto garage plumb electric hvac", "fonts": (("Head", "400", W + "special-gothic-expanded.woff2"), ("Text", "400 700", W + "special-gothic.woff2")), "theme": "#BFE0F2",
                 "colors": {"sky": "#BFE0F2", "navy": "#10233F", "white": "#FFFFFF", "red": "#C8301A", "slate": "#3E5069"}, "pairs": (("navy", "sky", 4.5), ("navy", "white", 4.5), ("red", "white", 4.5), ("slate", "white", 4.5), ("slate", "sky", 4.5), ("white", "navy", 4.5))},
    "roof": {"trades": "roof siding gutter remodel exterior restoration builder building contractor", "fonts": (("Head", "100 900", W + "big-shoulders-display.woff2"), ("Text", "100 900", W + "libre-franklin.woff2")), "theme": "#EEF1F2",
             "colors": {"sky": "#EEF1F2", "ink": "#14181B", "white": "#FFFFFF", "lime": "#E3F542", "slate": "#474F55"}, "pairs": (("ink", "sky", 4.5), ("ink", "lime", 4.5), ("slate", "sky", 4.5), ("white", "ink", 4.5), ("slate", "white", 4.5), ("lime", "ink", 4.5))},
    "agency": {"trades": "agency", "fonts": (("Text", "200 800", W + "bricolage-grotesque.woff2"),), "theme": "#E9EBEE",
               "colors": {"silver": "#E9EBEE", "black": "#000000", "white": "#FFFFFF", "grey": "#4B5058"}, "pairs": (("black", "silver", 4.5), ("grey", "silver", 4.5), ("grey", "white", 4.5), ("white", "black", 4.5))}}
ART = {"garden": [{"file": "garden.webp", "title": "Garden path", "alt": "A stone path curves between white hydrangeas and blue salvia to a cedar garden wall with an open gate", "rights": MADE, "focus": "50% 62%", "size": [1440, 1760], "spots": {"entrance gate door opening": [63, 25], "path stones": [62, 70], "flowers hydrangeas": [14, 52], "bench": [30, 45]}},
                  {"file": "flowers.webp", "title": "Flowers beside the path", "alt": "White hydrangeas and blue salvia in morning light", "rights": MADE, "focus": "60% 50%"}],
       "agency": [{"file": f"cedar-{n}.webp", "title": t, "alt": a, "rights": SHOT, "focus": "50% 0%"} for n, t, a in (("before", "Concept page before the call", "Phone view of the first Cedar & Co. page: a headline and a phone number, no towns"), ("after", "Concept page after the call", "Phone view of the new Cedar & Co. page: Portland, Beaverton and Lake Oswego under the headline, and a Request a visit button"))]}
esc = lambda s: html.escape(str(s), quote=True)
attr = lambda k, v: f' {k}="{esc(v)}"' if v else ""
def style_for(trade): return next((k for k, s in STYLES.items() if any(w in trade.lower() for w in s["trades"].split())), "garden")


def fill(text, facts):
    """{areas} -> Portland, Beaverton and Lake Oswego; {prices.Brakes} -> $35. A fact nobody gave stays visible as {name}, and the check reports it."""
    def one(m):
        v = (facts.get(m[1]) or {}).get("value"); v = v.get(m[2]) if m[2] and isinstance(v, dict) else v
        return listed(v) if v and not isinstance(v, dict) else m[0]
    return re.sub(r"\{(\w+)(?:\.([^}]+))?\}", one, text)


def uses(x):
    """the facts a section stands on"""
    found = re.findall(r"\{(\w+)(?:\.[^}]+)?\}", json.dumps({k: v for k, v in x.items() if k not in ("id", "type")}, ensure_ascii=False)); return list(dict.fromkeys(found + ({"areas": ["areas"], "prices": ["prices"], "form": ["areas"] if x.get("form") in ("visit", "job") else []}.get(x.get("type"), []))))


def words(x, facts):
    """a section as plain text, for before and after"""
    out = [fill(x[k], facts) for k in ("head", "sub", "text", "line", "cta") if x.get(k)] + [fill(" ".join(str(v) for v in i.values()), facts) for i in x.get("items", [])]
    if x["type"] == "areas": out.append(listed((facts.get("areas") or {}).get("value", [])))
    if x["type"] == "prices": out += [f"{k} {v}" for k, v in ((facts.get("prices") or {}).get("value") or {}).items()]
    return "\n".join(out)


def starter(style):
    """first words of each look. `unsure` = we wrote it, the client has not said it: it is listed until somebody confirms it."""
    if style == "garden": return [
        {"id": "top", "type": "hero", "head": "A garden that feels like home.", "sub": "Planting, paths and quiet places to sit, drawn for your house and the way you live in it.", "cta": "Call us", "to": "tel", "image": "garden.webp", "alt": ART["garden"][0]["alt"]},
        {"id": "work", "type": "services", "unsure": True, "head": "What we do", "image": "flowers.webp", "alt": ART["garden"][1]["alt"], "items": [{"name": "Design", "text": "A drawing of the whole garden, with every plant named, before anyone picks up a spade."}, {"name": "Planting", "text": "Beds, paths and trees put in by the people who drew them."}, {"name": "Care", "text": "Pruning, feeding and small changes through the seasons, so it keeps getting better."}]},
        {"id": "steps", "type": "steps", "unsure": True, "head": "How it starts", "items": [{"name": "You write to us", "text": "Your name, your town, and what bothers you about the garden now."}, {"name": "We walk it together", "text": "We look at the light, the soil and the way you use it."}, {"name": "You get a plan", "text": "A drawing and a price. Then you decide, and take your time."}]}]
    if style == "roof": return [
        {"id": "top", "type": "house", "unsure": True, "head": "Quality work, from top to bottom.", "sub": "Pick the part of the house that needs work, or call and tell us what you see.", "cta": "Call {phone}", "to": "tel", "items": [
            {"name": "Roof", "part": "roof", "text": "Repairs and full replacements."}, {"name": "Siding", "part": "siding", "text": "New siding against rain, snow and wind."}, {"name": "Gutters", "part": "gutters", "text": "They keep water off the walls and out of the basement."}, {"name": "Storm damage", "part": "storm", "text": "Wind or hail? We look at it and tell you what it needs."}]},
        {"id": "estimate", "type": "form", "form": "job", "head": "Ask for an estimate", "text": "Tell us what you see and where the house is. If it is raining in right now, call instead.", "cta": "Send the request"}]
    if style == "workshop": return [
        {"id": "top", "type": "bike", "head": "What does it need?", "sub": "Pick the part that is giving you trouble. The price is next to it.", "cta": "Book a repair", "to": "#book"},
        {"id": "open", "type": "line", "unsure": True, "head": "Open {hours}", "text": "Most repairs take {turnaround}. We call you before we do anything that costs more than you agreed."},
        {"id": "steps", "type": "steps", "unsure": True, "head": "Dropping it off", "items": [{"name": "Tell us what is wrong", "text": "The form takes a minute. A guess is fine."}, {"name": "Bring the bike", "text": "We look at it while you wait and write the price down."}, {"name": "Ride it home", "text": "We tell you what we did and what can wait."}]},
        {"id": "book", "type": "form", "form": "repair", "head": "Book a repair", "text": "We answer with a day to bring it in.", "cta": "Send the request"}]
    return [
        {"id": "top", "type": "trace", "head": "Say it once on the phone. See it on your website.", "sub": "We build small-business websites out of what your customers actually ask. You call, we change the page, you approve it.", "cta": "Get a free website check", "to": "#check", "quote": "People keep calling to ask where we work.", "who": "From a practice call with Cedar & Co., an invented garden studio", "image": "cedar-after.webp", "alt": ART["agency"][1]["alt"]},
        {"id": "who", "type": "line", "head": "For people who are good at their work and tired of their website.", "text": "Garden studios, repair shops, roofers, salons: businesses where the phone rings with the same three questions, and the website answers none of them."},
        {"id": "project", "type": "compare", "head": "One call, one changed page", "text": "Cedar & Co. is a concept, not a client: an invented garden studio we use to show how we work. On the call the owner said that everyone asks where they work. The page on the right answers it before the phone rings, and adds a way to ask for a visit.", "image": "cedar-before.webp", "alt": ART["agency"][0]["alt"], "image2": "cedar-after.webp", "alt2": ART["agency"][1]["alt"]},
        {"id": "report", "type": "report", "head": "What a website check looks like", "text": "This is the one we wrote for the concept page above. Yours has the same three parts: what we saw, why it costs you, what we would do.", "items": [{"name": "Nobody can tell where you work", "text": "Seen: no town anywhere on the first page. Costs you: calls from places you do not serve. Fix: the towns under the headline. Do this first."}, {"name": "The only way in is a phone call", "text": "Seen: one phone number, no form. Costs you: everyone who looks at night. Fix: a short visit request. Do this next."}, {"name": "The picture is doing the talking", "text": "Seen: the headline is beside a strong garden picture. That works. Leave it alone."}]},
        {"id": "packages", "type": "packages", "unsure": True, "head": "What it costs", "items": [{"name": "A new website", "price": "$1,500", "then": "then $79 a month", "text": "Up to five pages with your words, your pictures and a form that reaches you. Two rounds of changes. About a week after we have your material.", "no": "Not in it: an online shop, a logo, ads."}, {"name": "More from the site you have", "price": "$500", "then": "then $299 a month, three months at least", "text": "We find what stops people from asking, fix it, and show you each month how many did.", "no": "Not in it: a full redesign, ad spend."}, {"name": "Keep it working", "price": "$79", "then": "a month", "text": "Hosting, backups, a form test and small edits, up to 30 minutes a month.", "no": "Not in it: new pages."}]},
        {"id": "steps", "type": "steps", "head": "How it goes", "items": [{"name": "We talk", "text": "Twenty minutes. We write down what your customers ask and read it back to you."}, {"name": "You see it on your phone", "text": "A private preview, usually before we ask for money for anything bigger."}, {"name": "You say yes to one version", "text": "Nothing goes live until you approve exactly what you are looking at."}]},
        {"id": "check", "type": "form", "form": "audit", "head": "Get a free website check", "text": "Tell us where the site is and what it should do for you. A person reads it and writes back.", "cta": "Ask for the check"}]


def enrich(page):
    """what a new fact adds to a page: towns under the headline and a section of their own, the button the client asked for, and the form behind it"""
    f, s = page["facts"], page["sections"]; has = lambda t: any(x["type"] == t for x in s)
    if page["style"] == "roof" and f.get("areas", {}).get("value") and not has("areas"): s.insert(-1, {"id": "areas", "type": "areas", "head": "Where we work", "text": "Not on the list? Call and ask."})
    if page["style"] == "garden":
        if f.get("areas", {}).get("value"):
            s[0].setdefault("line", "In {areas}")
            if not has("areas"): s.insert(1, {"id": "areas", "type": "areas", "head": "Where we work", "text": "Somewhere else? Put your town in the form and ask us."})
        if f.get("action", {}).get("value"):
            if s[0].get("to") == "tel": s[0] |= {"cta": "{action}", "to": "#visit"}
            if not has("form"): s.append({"id": "visit", "type": "form", "form": "visit", "head": "{action}", "text": "Tell us a little about the garden. We write back to find a day.", "cta": "Send the request"})
    return page


# ---- drawing
FIELDS = {"job": (("part", "What needs work?", "jobs", True), ("message", "What do you see?", "area", False)), "visit": (("message", "What would you like to change about the garden?", "area", False),), "repair": (("part", "What needs work?", "parts", True), ("message", "What is it doing?", "area", False)),
          "audit": (("url", "Your website", "url", False), ("business", "What kind of business is it?", "text", True), ("goal", "What should the site do for you?", ("Bring more calls", "Bring more form requests", "Answer the usual questions", "Look like the work you do", "Something else"), True), ("prefer", "How should we answer?", ("Email", "Phone"), True))}


HEROS = {"split": "picture and words side by side", "cover": "the picture fills the screen, the words lie on it", "words": "words only, very large, no picture"}
def tokens(page):
    """the look's named colors with the client's own ones in their place"""
    return {**STYLES[page["style"]]["colors"], **((page.get("brand") or {}).get("colors") or {})}
def contrast(a, b):
    def lum(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; r, g, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c); return .2126 * r + .7152 * g + .0722 * b
    x, y = sorted((lum(a), lum(b))); return (y + .05) / (x + .05)
def dress(page):
    """the page's CSS in the client's own colors and headline font"""
    s = css(page["style"]); own = page.get("brand") or {}; old = STYLES[page["style"]]["colors"]
    for k, v in (own.get("colors") or {}).items(): s = re.sub(re.escape(old[k]) + r"\b", v, s, flags=re.I)
    if own.get("font"): n, w, p = FONTS[own["font"]]; s = f"@font-face{{font-family:Own;font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode((REPO / p).read_bytes()).decode()}) format('woff2')}}" + s + "h1,h2,h3,.logo,.towns,.big{font-family:Own,Georgia,serif}"
    return s


def render(page, picture, mode="preview"):
    st, f, name = STYLES[page["style"]], page["facts"], page["name"]; secs = page["sections"]; edit = mode == "edit"; val = lambda k: (f.get(k) or {}).get("value")
    def t(x, path, tag="p", cls="", href=""):                                 # one piece of text; in edit mode it knows its own address
        v = x
        for k in path.split("."): v = v[int(k)] if k.isdigit() else v.get(k, "")
        return f'<{tag}{attr("class", cls)}{attr("href", href)}{attr("data-e", x["id"] + "." + path) if edit else ""}>{esc(fill(v, f))}</{tag}>' if v else ""
    def img(x, key="image", alt="alt", cls="", eager=False):
        a = picture(x.get(key, "")); return f'<img class="{cls}" src="{a["data"]}" alt="{esc(x.get(alt, ""))}" style="--f:{esc(a.get("focus", "50% 50%"))};--fm:{esc(a.get("focus_phone") or a.get("focus", "50% 50%"))}" {"fetchpriority=high" if eager else "loading=lazy"} decoding="async">' if a else f'<div class="{cls} nopic">Picture to come</div>'
    phone = re.sub(r"\D", "", val("phone") or "")[-10:]; tel = f"tel:+1{phone}" if len(phone) == 10 else ""
    call = f'<a class="call" href="{tel}">{esc(val("phone"))}</a>' if tel else ""
    def btn(x): return t(x, "cta", "a", "btn", (tel or "#foot") if x.get("to") == "tel" else x.get("to", "#foot"))
    def items(x, tag="li", h="h3", extra=lambda i, n: ""): return "".join(f"<{tag}>{t(x, f'items.{i}.name', h)}{extra(i, n)}{t(x, f'items.{i}.text')}</{tag}>" for i, n in enumerate(x["items"]))
    def field(label, n, kind, need, auto=""):
        a = f'id="f-{n}" name="{n}"{" required" if need else ""}{f" autocomplete={auto}" if auto else ""} aria-describedby="e-{n}"'; opt = (*(val("prices") or {}), "Not sure") if kind == "parts" else (*(i["name"] for q in secs if q["type"] == "house" for i in q["items"]), "Something else") if kind == "jobs" else kind
        box = f"<textarea {a} rows=4 maxlength=4000></textarea>" if kind == "area" else f'<select {a}><option value="">Please choose</option>' + "".join(f"<option>{esc(o)}</option>" for o in opt) + "</select>" if isinstance(opt, tuple) else f'<input {a} type="{"text" if kind == "url" else kind}"{" inputmode=url" if kind == "url" else ""} maxlength=200>'
        return f'<div class="f f-{n}"><label for="f-{n}">{esc(label)}{"" if need or n in ("email", "phone") else " <small>(if you like)</small>"}</label>{box}<p class="err" id="e-{n}"></p></div>'

    def section(x):
        k = x["type"]
        if k == "hero": return f'<div class="say">{t(x, "head", "h1")}{t(x, "line", "a", "towns", "#areas") if any(q["type"] == "areas" for q in secs) else t(x, "line", "p", "towns")}{t(x, "sub", "p", "sub")}<p class="go">{btn(x)}{call if x.get("to") != "tel" else ""}</p></div>{img(x, cls="pic", eager=True)}'
        if k == "areas": return f'{t(x, "head", "h2")}<ul class="big">{"".join(f"<li>{esc(a)}</li>" for a in val("areas") or [])}</ul>{t(x, "text", "p", "else")}'
        if k == "services": return f'{img(x, cls="pic")}<div>{t(x, "head", "h2")}<ul>{items(x)}</ul></div>'
        if k == "steps": return f'{t(x, "head", "h2")}<ol>{items(x)}</ol>'
        if k == "line": return f'{t(x, "head", "h2")}{t(x, "text")}'
        if k == "bike":
            rows = "".join(f'<li><button type="button" aria-pressed="false" data-part="{esc(PARTS.get(p, p.lower()))}"><b>{esc(p)}</b><span>{esc(c)}</span></button></li>' for p, c in (val("prices") or {}).items()) or '<li class="nopic">Prices to come</li>'
            return f'<div class="say">{t(x, "head", "h1")}{t(x, "sub", "p", "sub")}</div><div class="draw">{bike()}</div><ul class="prices" aria-label="Repairs and prices">{rows}</ul><p class="go">{btn(x)}{call}</p>'
        if k == "house":
            rows = "".join(f'<li><button type="button" aria-pressed="{"false" if n else "true"}" data-part="{esc(i["part"])}">{t(x, f"items.{n}.name", "b")}{t(x, f"items.{n}.text", "span")}</button></li>' for n, i in enumerate(x["items"]))
            return f'''<div class="say">{t(x, "head", "h1")}{t(x, "sub", "p", "sub")}<p class="go">{btn(x)}<a class="call" href="#estimate">Ask for an estimate</a></p></div><div class="draw">{house().replace('data-p="' + x["items"][0]["part"], 'class="on" data-p="' + x["items"][0]["part"])}</div><ul class="parts" aria-label="What we work on">{rows}</ul>'''
        if k == "trace": return f'<div class="say">{t(x, "head", "h1")}{t(x, "sub", "p", "sub")}<p class="go">{btn(x)}</p></div><figure class="said"><blockquote>{t(x, "quote")}</blockquote>{t(x, "who", "figcaption")}</figure><div class="phone">{img(x, eager=True)}<p class="tag">Concept page</p></div>'
        if k == "compare": return f'<div class="say">{t(x, "head", "h2")}{t(x, "text")}</div><figure class="phone">{img(x)}<figcaption>Before the call</figcaption></figure><figure class="phone">{img(x, "image2", "alt2")}<figcaption>After the call</figcaption></figure>'
        if k == "report": return f'<div class="say">{t(x, "head", "h2")}{t(x, "text")}</div><ol>{items(x)}</ol>'
        if k == "packages": return f'{t(x, "head", "h2")}<ul>{items(x, extra=lambda i, n: t(x, f"items.{i}.price", "p", "cost") + t(x, f"items.{i}.then", "p", "then") + t(x, f"items.{i}.no", "p", "no"))}</ul>'
        if k == "form":
            town = field("Your town", "town", (*(val("areas") or ()), "Somewhere else"), True) if x["form"] in ("visit", "job") and val("areas") else ""; more = "".join(field(l, n, kd, need) for n, l, kd, need in FIELDS[x["form"]])
            own = f'<p><a class="book" href="{esc(val("booking"))}" rel="noopener">Pick a time yourself</a></p>' if val("booking") else ""
            return f'<div class="say">{t(x, "head", "h2")}{t(x, "text")}{own}</div><form novalidate data-to="" data-form="{x["form"]}"{attr("data-after", fill(x.get("after", ""), f))}>{field("Your name", "name", "text", True, "name")}{field("Email", "email", "email", False, "email")}{field("Phone", "phone", "tel", False, "tel")}{town}{more}<p class="hint">Email or phone: one of them is enough.</p>{t(x, "cta", "button", "btn")}<p class="state" role="status"></p></form>'
        return ""

    nav = [(x["id"], fill(x.get("nav") or x["head"], f)) for x in secs if x["type"] in ("areas", "services", "form", "compare", "packages")]; links = "".join(f'<a href="#{i}">{esc(h)}</a>' for i, h in nav if len(h) < 30); mark = page.get("mark") or ""
    body = "".join(f'<section class="s-{x["type"]}" id="{x["id"]}"{" data-unsure" if edit and x.get("unsure") else ""}>{section(x)}{why(x, f) if edit else ""}</section>' for x in secs)
    desc = fill(" ".join(filter(None, [secs[0].get("sub", ""), f"We work in {listed(val('areas'))}." if val("areas") else ""])), f)[:158]
    ld = json.dumps({"@context": "https://schema.org", "@type": "LocalBusiness", "name": name, **({"telephone": f"+1{phone}"} if tel else {}), **({"areaServed": val("areas")} if val("areas") else {})}, ensure_ascii=False).replace("<", "\\u003c")
    title = f"{name}: {fill(secs[0]['head'], f)}"
    if secs[0]["type"] == "house" and val("areas"): title = f"{name}: {listed([i['name'].lower() for i in secs[0]['items'][:3]])} in {val('areas')[0]}"      # what they do and where, for Google
    title = title if len(title) <= 70 else name + " website"; m = page.get("meta") or {}; title, desc = m.get("title") or title, m.get("desc") or desc; url = m.get("url") or ""; pic = picture(secs[0].get("image", "")) if m.get("card") else None
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="{st['theme']}"><meta property="og:title" content="{esc(m.get("title") or name)}"><meta property="og:type" content="website">{f'<link rel="canonical" href="{esc(url)}"><meta property="og:url" content="{esc(url)}">' if url else ""}{f'<meta property="og:image:alt" content="{esc(pic.get("alt", ""))}">' if pic else ""}<meta property="og:description" content="{esc(desc)}">{'' if mode == 'final' and not mark else '<meta name="robots" content="noindex">'}
<style>{dress(page)}{EDIT_CSS if edit else ''}</style><script type="application/ld+json">{ld}</script></head>
<body class="l-{page['style']} h-{page.get('hero') or 'split'}"><a class="skip" href="#main">Skip to the page</a>{f'<p class="mark">{esc(mark)}</p>' if mark else ''}
<header><a class="logo" href="#top">{esc(name)}</a><nav class="nav" aria-label="On this page">{links}</nav><details class="menu"><summary>Menu</summary><nav aria-label="Menu">{links}</nav></details></header>
<main id="main">{body}</main>
<footer id="foot"><p class="logo">{esc(name)}</p>{f'<p>{esc(listed(val("areas")))}</p>' if val("areas") else ''}{f'<p>{esc(val("address"))}</p>' if val("address") else ''}{f'<p>Open {esc(val("hours"))}</p>' if val("hours") else ''}{f'<p>{esc(val("license"))}</p>' if val("license") else ''}{f'<p><a href="{tel}">{esc(val("phone"))}</a></p>' if tel else ''}{f'<p><a href="mailto:{esc(val("email"))}">{esc(val("email"))}</a></p>' if val("email") else ''}</footer>
<script>{(HERE / 'page.js').read_text('utf-8')}{(HERE / 'edit.js').read_text('utf-8') if edit else ''}</script></body></html>"""


def why(x, f):
    b = '<button type="button" class="o-why" data-why="{}">{}</button>'.format(x["id"], "Why did this change?" if any((f.get(k) or {}).get("source", "").startswith("call_") for k in uses(x)) else "Where is this from?"); return b


FONTS = {pathlib.PurePath(p).name.split("-latin")[0].removesuffix(".woff2").removesuffix("-var").replace("-", " "): (n, w, p) for s in STYLES.values() for n, w, p in s["fonts"]}
EDIT_CSS = "[data-e]:hover{outline:2px dashed currentColor;outline-offset:6px;cursor:text}[data-e]:focus{outline:3px solid #2A7DE1;outline-offset:6px}section{position:relative}.o-why{position:absolute;top:12px;right:12px;z-index:9;min-height:44px;padding:0 16px;border:0;border-radius:22px;background:#000;color:#fff;font:600 15px/1 system-ui,sans-serif;box-shadow:0 0 0 2px #fff;cursor:pointer}[data-unsure]::after{content:'Not confirmed by the client yet';position:absolute;top:68px;right:12px;z-index:9;padding:8px 12px;background:#fff;color:#000;border:2px solid #000;font:600 15px/1.2 system-ui,sans-serif}"
@functools.lru_cache(8)
def css(style):
    faces = "".join(f"@font-face{{font-family:{n};font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode((REPO / p).read_bytes()).decode()}) format('woff2')}}" for n, w, p in STYLES[style]["fonts"])
    return faces + re.sub(r"\s*\n\s*", "", re.sub(r"/\*[\s\S]*?\*/", "", (HERE / "base.css").read_text("utf-8") + (HERE / f"{style}.css").read_text("utf-8")))


PARTS = {"Tires": "wheels", "Flat tire": "wheels", "Wheel true": "wheels", "Brakes": "brakes", "Gears": "gears", "Chain": "chain", "Full tune-up": "all", "Handlebar tape": "bar", "Saddle": "saddle", "Bottom bracket": "crank"}
@functools.lru_cache(1)
def bike():
    """a road bicycle in plan, drawn from its real angles; each part is its own group so a price can light it up"""
    import math
    A, B, R = (270, 420), (930, 420), 190; bb, seat, head, fork = (555, 440), (490, 190), (815, 190), (838, 262); ln = lambda p, q, c="tube": f'<line class="{c}" x1="{p[0]:.0f}" y1="{p[1]:.0f}" x2="{q[0]:.0f}" y2="{q[1]:.0f}"/>'
    def wheel(c): return f'<circle class="tyre" cx="{c[0]}" cy="{c[1]}" r="{R}"/><circle class="rim" cx="{c[0]}" cy="{c[1]}" r="{R - 17}"/>' + "".join(ln((c[0] + 12 * math.cos(a + (1.25 if i % 2 else -1.25)), c[1] + 12 * math.sin(a + (1.25 if i % 2 else -1.25))), (c[0] + (R - 18) * math.cos(a), c[1] + (R - 18) * math.sin(a)), "spoke") for i in range(28) for a in [i * math.tau / 28]) + f'<circle class="hub" cx="{c[0]}" cy="{c[1]}" r="13"/>'
    teeth = lambda c, r, n: "".join(ln((c[0] + r * math.cos(i * math.tau / n), c[1] + r * math.sin(i * math.tau / n)), (c[0] + (r + 6) * math.cos(i * math.tau / n), c[1] + (r + 6) * math.sin(i * math.tau / n)), "tooth") for i in range(n))
    return f"""<svg viewBox="60 60 1080 570" role="img" aria-label="Drawing of a road bicycle, seen from the side"><g data-p="wheels">{wheel(A)}{wheel(B)}</g>
<g class="frame">{ln(bb, seat)}{ln(seat, head)}{ln(bb, fork)}{ln(head, fork)}{ln(bb, A, 'stay')}{ln(seat, A, 'stay')}<path class="stay" d="M838 262 C 856 330 880 390 930 420"/></g>
<g data-p="chain"><path class="chain" d="M555 386 L268 398 M555 494 L292 484"/></g>
<g data-p="gears"><circle class="cog" cx="270" cy="420" r="30"/><circle class="cog" cx="270" cy="420" r="21"/>{teeth((270, 420), 30, 18)}<path class="arm" d="M270 420 L296 474"/><circle class="cog" cx="288" cy="456" r="9"/><circle class="cog" cx="300" cy="490" r="9"/></g>
<g data-p="crank"><circle class="ring" cx="555" cy="440" r="50"/><circle class="ring thin" cx="555" cy="440" r="38"/>{teeth((555, 440), 50, 38)}{ln(bb, (628, 500), 'arm')}{ln(bb, (482, 380), 'arm')}<path class="pedal" d="M604 506h50M458 374h50"/><circle class="hub" cx="555" cy="440" r="11"/></g>
<g data-p="saddle">{ln(seat, (474, 132), 'post')}<path class="seat" d="M418 124 C 440 112 520 116 560 126 C 530 134 490 132 470 140 C 448 146 424 140 418 124Z"/></g>
<g data-p="bar"><path class="bar" d="M815 190 L806 152 L858 144 C 902 142 912 186 890 206 C 876 218 856 216 848 212"/></g>
<g data-p="brakes"><path class="brake" d="M828 236 C 850 218 876 224 884 238 M838 262 L866 250"/><path class="brake" d="M446 236 C 424 226 402 238 398 252 M440 262 L414 258"/><path class="brake" d="M872 146 C 896 166 896 190 884 224"/></g></svg>"""


@functools.lru_cache(1)
def house():
    """a house from the front, drawn from its own measures: shingles, boards, gutters. Each part is a group, so a word can light it up"""
    import random
    rnd = random.Random(4); poly = lambda pts, c="": f'<polygon{attr("class", c)} points="{" ".join(f"{x},{y}" for x, y in pts)}"/>'
    def tiles(x0, x1, y0, y1, w=34, h=19):                                       # staggered shingles, a few a shade darker, like a real roof
        out = []
        for r, y in enumerate(range(y0, y1, h)):
            for x in range(x0 - (r % 2) * w // 2, x1, w):
                q = rnd.random(); out.append(f'<rect class="t{0 if q < .7 else 1 if q < .9 else 2}" x="{x}" y="{y}" width="{w}" height="{h}"/>')
        return "".join(out)
    boards = lambda x0, x1, y0, y1: f'<path class="board" d="{"".join(f"M{x0} {y}H{x1}" for y in range(y0, y1, 15))}"/>'
    def window(x, y, w, h): return f'<rect class="trim" x="{x - 9}" y="{y - 9}" width="{w + 18}" height="{h + 18}"/><rect class="glass" x="{x}" y="{y}" width="{w}" height="{h}"/><path class="bars" d="M{x + w / 2} {y}V{y + h}M{x} {y + h / 2}H{x + w}"/><rect class="trim" x="{x - 15}" y="{y + h + 8}" width="{w + 30}" height="9"/>'
    main, gable, wall = [(70, 340), (1130, 340), (1020, 130), (180, 130)], [(188, 372), (420, 128), (652, 372)], [(232, 640), (232, 332), (420, 134), (608, 332), (608, 640)]
    return f"""<svg viewBox="40 60 1120 610" role="img" aria-label="Drawing of a house: roof, siding and gutters"><defs><clipPath id="c-roof">{poly(main)}</clipPath><clipPath id="c-wall">{poly(wall)}</clipPath></defs>
<path class="brick" d="M842 130V74H916V130Z"/><path class="cap" d="M832 74H926"/>
<g data-p="siding"><rect class="wall" x="112" y="340" width="976" height="300"/>{boards(112, 1088, 355, 640)}</g>
<g data-p="roof"><g clip-path="url(#c-roof)">{poly(main, "deck")}{tiles(70, 1150, 130, 340)}</g><path class="ridge" d="M176 130H1024"/></g>
<g data-p="storm"><path class="gone" d="M716 206h34v19h34v19h34v19h-17v19h-51v-19h-34v-19h-17v-19h17z"/><path class="flap" d="M812 214l38 -16 10 16 -36 16zM676 266l-30 15 -12 -13 30 -14z"/><path class="hail" d="M690 96l-8 24M752 78l-8 24M806 100l-8 24M640 82l-8 24M960 84l-8 24M1010 106l-8 24"/></g>
<g data-p="siding"><g clip-path="url(#c-wall)">{poly(wall, "wall")}{boards(232, 608, 145, 640)}</g><path class="corner" d="M232 334V640M608 334V640M1088 340V640M112 340V640"/></g>
<g data-p="roof"><path class="rake" d="M188 372L420 128L652 372"/></g>
{window(380, 236, 80, 84)}{window(290, 420, 84, 120)}{window(466, 420, 84, 120)}{window(690, 420, 84, 120)}{window(960, 420, 84, 120)}
<rect class="trim" x="812" y="410" width="106" height="230"/><rect class="door" x="823" y="421" width="84" height="219"/><path class="bars" d="M838 440h22v70h-22zM870 440h22v70h-22z"/><circle class="knob" cx="894" cy="540" r="5"/><path class="cap" d="M800 640H930"/>
<g data-p="gutters"><path class="gutter" d="M646 345H1136M64 345H206"/><path class="pipe" d="M1108 348v22l-14 14V626l18 12M88 348v22l16 14V626l-18 12"/></g><path class="ground" d="M40 642H1160"/></svg>"""
