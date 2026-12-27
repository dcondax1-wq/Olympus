"""Website, local search, Google profile and brand kit."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import unicodedata

from agency import build_site as B
from agency import categories as C
from agency import hours as H
from agency.makers import shell as S
from agency.upsells import common as K
from agency.upsells import qr as QR

E, H_ = S.esc, S.H_


def cut(t: str, n: int) -> str:
    """At most n characters, cut at a word."""
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[: n + 1].rsplit(" ", 1)[0].rstrip(" ,;:-&|")


def dot(t: str) -> str:
    """The text with one full stop and a space after it, or nothing."""
    t = t.strip()
    return "" if not t else (t if t[-1] in ".!?" else t + ".") + " "


def title(*tries, n: int = 60) -> str:
    """The first title that fits, else the last one cut at a word."""
    return next((t for t in tries if len(t) <= n), cut(tries[-1], n))


# ------------------------------------------------------------------------------------------------ the website
def site_record(job) -> dict:
    """The intake as the record agency/build_site.py renders. Their own words win over the trade's general ones."""
    tr = job.trade
    lead = {"name": job.name, "category": tr["key"] or "builder", "slug": job.slug, "phone": job.phone, "phone_e164": job.e164, "email": job.email, "opening_hours": job.hours["raw"],
            "address": {"city": job.town, "state": job.state, "street": re.sub(r"^\d+[A-Za-z]?\s+", "", job.address.split(",")[0]), "street_line": job.address, "line": job.address_line, "postcode": job.zip}, "facebook": job.facebook, "instagram": job.instagram}
    look = job.raw.get("look") if job.raw.get("look") in B.TEMPLATE_IDS else (C.BY_KEY[tr["key"]].template if tr["key"] else tr["art"])
    s = B.site_from_lead(lead, job.cfg, look)
    s["business"].update(trade_label=tr["label"], schema=tr["schema"])
    c, icons = s["copy"], [x["icon"] for x in s["copy"]["services"]] or ["check"]
    if not tr["key"]:                                   # a trade the templates do not know: nothing borrowed from another trade
        c.update(headline=f"{tr['label']} in {job.town}", sub=f"Call {job.name} and tell us what you need.", about=f"{job.name} is in {job.town}.", cta="Call now", cta_kind="quote", form_title=tr["ask"], form_need="How can we help?")
        icons = ["chat", "check", "calendar"]
    c["kicker"] = f"{tr['label']} in {job.town}, {job.state}"
    c["services"] = [{"title": n, "line": l, "icon": icons[i % len(icons)]} for i, (n, l) in enumerate(job.services)]
    if job.tagline:
        c["headline"] = job.tagline
    names = [n for n, _ in job.services]                # the trade's general lines name work this client may not do: say only theirs
    lst = (", ".join([names[0]] + [n.lower() for n in names[1:-1]]) + " and " + names[-1].lower()) if len(names) > 1 else names[0]
    c["sub"] = job.about or f"{lst}. Call {job.name} and tell us what you need."
    if job.about:
        c["about"] = job.about
    if len(job.areas) > 1:
        c["why"].insert(0, {"title": "Where we work", "line": ", ".join(job.areas), "icon": "pin"})
    s["agency"], s["demo_url"] = {k: job.agency.get(k, "") for k in ("name", "your_name", "phone", "email", "website")}, ""
    return s


def recolor(pal: dict, color: str) -> dict:
    """The look's palette in the client's own color, tuned until every text pair still reads (4.5 to 1) and buttons stand out (3 to 1)."""
    dark = K.luminance(pal["bg"]) < 0.2
    toward, backs = "#ffffff" if dark else "#11161c", [pal["bg"], pal["surface"], pal["hero_bg"]]
    acc = txt = ink = None
    for i in range(0, 101, 2):
        c = K.mix(color, toward, i / 100)
        if acc is None and all(K.contrast(c, b) >= (3 if K.luminance(b) > 0.2 or dark else 1.6) for b in backs):
            w = max(("#ffffff", "#11161c"), key=lambda x: K.contrast(c, x))
            if K.contrast(c, w) >= 4.5:
                acc, ink = c, w
        if txt is None and all(K.contrast(c, b) >= 4.5 for b in backs[:2]):
            txt = c
    return {**pal, "accent": acc or toward, "accent_ink": ink or pal["bg"], "accent_text": txt or toward}


def website(job, out) -> str:
    s = site_record(job)
    th, old = B.THEMES[s["theme"]], None
    if job.color.lower() != th["palette"]["accent"].lower():
        old = (th["palette"], th["art"])
        th["palette"] = recolor(old[0], job.color)
        th["art"] = [th["palette"]["accent"] if a.lower() == old[1][0].lower() else a for a in old[1]]
    try:
        return build_website(job, out, s)
    finally:
        if old:
            th["palette"], th["art"] = old


def build_website(job, out, s) -> str:
    files = B.render(s, "final", 3, job.url)
    pics = [(job.raw["logo"], "logo")] if job.raw.get("logo") else []
    pics += [(p.get("src") if isinstance(p, dict) else p, f"photo-{i}") for i, p in enumerate(job.raw.get("photos") or [], 1)]
    pics = [(p, n + os.path.splitext(p)[1].lower()) for p, n in pics]
    for p, n in pics:
        os.makedirs(os.path.join(out, "img"), exist_ok=True)
        shutil.copyfile(job.file(p), os.path.join(out, "img", n))
    photos = [n for _, n in pics if n.startswith("photo-")]
    for name, t in files.items():
        if not name.endswith(".html"):
            continue
        t = re.sub(r'(?s)<section class="section alt" id="reviews".*?</section>\s*', "", t)      # the template's sample reviews never go on a client's site
        t = re.sub(r'<a href="[^"]*#reviews">Reviews</a>', "", t).replace("<span>Website by a local web designer</span>", "")
        if job.review_url or job.google_url:
            t = t.replace('<div class="credit">', f'<div class="wrap"><p><a href="{E(job.review_url or job.google_url)}" rel="noopener">See us on Google</a></p></div><div class="credit">', 1)
        if job.sample:
            t = t.replace('content="index, follow"', 'content="noindex"')
            t = re.sub(r"(<body[^>]*>)", r'\1<p style="margin:0;padding:8px 16px;font:14px/1.4 system-ui,sans-serif;background:#11161c;color:#fff">Sample website for a made-up business.</p>', t, count=1)
        kind = {"services.html": "Services", "contact.html": "Contact", "thanks.html": "Thank you", "404.html": "Not found"}.get(name)
        full = f"{kind} | {job.name}" if kind else f"{job.name} | {job.trade['label']} in {job.town}"
        t = re.sub(r"<title>.*?</title>", lambda m: f"<title>{E(title(full, job.name, n=65))}</title>", t, count=1, flags=re.S)
        if name == "404.html":
            t = re.sub(r'href="/#', 'href="/index.html#', t)
        if name == "index.html" and photos:
            strip = ('<section class="section" aria-labelledby="h-work"><div class="wrap"><h2 id="h-work">Our work</h2><div style="display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr))">'
                     + "".join(f'<img src="img/{p}" alt="{E(job.name)}, photo {i}" loading="lazy" style="width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:12px">' for i, p in enumerate(photos, 1)) + "</div></div></section>\n")
            t = t.replace('<section class="section" id="hours"', strip + '<section class="section" id="hours"', 1)
        files[name] = t
    if not job.trade["key"]:                            # no drawing of somebody else's trade: their letters, large
        plain = f'<div class="art"><svg viewBox="0 0 400 320" role="img" aria-label="{E(job.name)}"><rect x="90" y="50" width="220" height="220" rx="48" class="a1"/><text x="200" y="196" text-anchor="middle" font-family="Helvetica Neue,Arial,sans-serif" font-weight="700" font-size="100" fill="var(--accent-ink)">{E(S.initials(job.name))}</text></svg></div>'
        files["index.html"] = re.sub(r'(?s)<div class="art">.*?</svg>\s*</div>', lambda m: plain, files["index.html"], count=1)
    for n, t in files.items():
        S.put(out, n, t)
    rep = B.sitecheck.check_dir(out, palette=B.THEMES[s["theme"]]["palette"], pairs=B.CONTRAST, mode="demo" if job.sample else "final")
    sc = rep.get("scores") or {}
    kb = os.path.getsize(os.path.join(out, "index.html")) // 1024 + 1
    low = f", lowest check {min(sc.values())} of 100" if sc and all(isinstance(v, (int, float)) for v in sc.values()) else ""
    return f"{sum(n in files for n in ('index.html', 'services.html', 'contact.html'))} pages, first page {kb} KB{low}"


# ------------------------------------------------------------------------------------------------ local search
def seo(job, out, pack=None) -> str:
    town, st, label = job.town, job.state, job.trade["label"]
    rows = []
    for n, l in job.services:
        for i, a in enumerate(job.areas):
            rows.append((f"{n.lower()} {a.lower()}", n, a, "First" if i == 0 else "After the main pages"))
    rows += [(f"{w} {town.lower()}", "Home", town, "First") for w in job.trade["words"][:3]] + [(f"{w} near me", "Google listing", town, "First") for w in job.trade["words"][:2]]
    rows.sort(key=lambda r: r[3] != "First")
    slug = lambda x: re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")
    pages = [("Home", "", title(f"{label} in {town}, {st} | {job.name}", f"{job.name} | {town}, {st}", job.name), cut(f"{job.name}: {', '.join(n.lower() for n, _ in job.services[:3])} in {town}. Call {job.phone}.", 158))]
    for n, l in job.services:
        pages.append((n, slug(n), title(f"{n} in {town}, {st} | {job.name}", f"{n} in {town} | {job.name}", f"{n} in {town}, {st}"), cut(f"{n} in {town} and nearby. {dot(l)}Call {job.name} at {job.phone}.", 158)))
    for a in job.areas:
        if a.lower() != town.lower():
            pages.append((f"{label} in {a}", slug(a), title(f"{label} in {a}, {st} | {job.name}", f"{label} in {a}, {st}"), cut(f"{job.name} works in {a}. {', '.join(n for n, _ in job.services[:3])}. Call {job.phone}.", 158)))
    base = job.url or "https://your-domain/"
    if pack:                                                              # the SEO builder's words: ours step back
        path = {p["path"]: p["name"] for p in pack["pages"]}
        rows = [(w, path.get(u, u), town, "First" if next((p["first"] for p in pack["pages"] if p["path"] == u), False) else "After the main pages") for w, u in pack["words"]]
        pages = [(p["name"] + ("" if p["first"] else " (later)"), p["path"].strip("/"), p["title"], p["desc"]) for p in pack["pages"]]
    addr = {"@type": "PostalAddress", "streetAddress": job.address, "addressLocality": town, "addressRegion": st, "postalCode": job.zip, "addressCountry": "US"}
    ld = {"@context": "https://schema.org", "@type": job.trade["schema"], "name": job.name, "telephone": job.e164, "address": {k: v for k, v in addr.items() if v}, "areaServed": job.areas,
          "makesOffer": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": n, **({"description": l} if l else {})}} for n, l in job.services]}
    if job.url:
        ld["url"] = job.url
    if job.email:
        ld["email"] = job.email
    if job.hours["ok"]:
        ld["openingHoursSpecification"] = H.schema_spec(job.hours)
    same = [x for x in (job.google_url, job.facebook, job.instagram) if x]
    if same:
        ld["sameAs"] = same
    if not pack:
        S.put(out, "schema.json", json.dumps(ld, indent=1, ensure_ascii=False) + "\n")
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["phrase", "page", "town", "when"])
        w.writerows(rows)
        S.put(out, "word-map.csv", buf.getvalue())
    table, code = ("searches.csv", "schema-code.txt") if pack else ("word-map.csv", "schema.json")
    where = ["Google Business Profile", "Bing Places", "Apple Business Connect", "Facebook page", "Yelp", "Nextdoor", "The town's chamber of commerce", "The state license lookup, if your trade has one"]
    body = (S.sec("Words to be found for", "<p>What people nearby type. There are no search counts here: we have not measured them.</p>" + S.table(["Phrase", "Page", "When"], [(r[0], r[1], r[3]) for r in rows[:16]])
                  + (f'<p class="soft" style="margin-top:16px">{len(rows) - 16} more in <a href="{table}">{table}</a>.</p>' if len(rows) > 16 else ""), f"{len(rows)} phrases")
            + S.sec("One page, one question", "".join(S.copy(n, f"{t}\n{d}", f"{base}{sl + '/' if sl else ''}") for n, sl, t, d in pages), "The pages to have in the end, one for each question. First line: the title. Second line: the text Google may show under it. Not on your site yet? Until then, use the words on the page that covers it.")
            + (S.sec("Answers for the site", "".join(S.copy(q, a) for q, a in pack["qa"]), "Drafts. Change every line that is not how you see it.") if pack and pack["qa"] else "")
            + S.sec("Before a town page", "<p>A town page needs something true about that town: a job done there, the drive time, a local rule. With nothing to say, one line on the home page is better.</p>")
            + S.sec("Same name, same number", S.copy("Use exactly this everywhere", f"{job.name}\n{job.address_line}\n{job.phone}" + (f"\n{job.url}" if job.url else "")) + S.checks(where, "w"))
            + S.sec("For the website's code", f'<p>Search engines read your facts from <a href="{code}">{code}</a>. It holds only what you told us.</p>')
            + S.sec("How we will know", S.ul(["Search Console: which phrases showed the site, and how often people tapped.", "The Google listing: calls and requests for directions.", "Compare the same month with the year before. Give new pages 3 to 6 months."])))
    S.put(out, "local-search.html", S.page(job, "Local search", body, h1=f"Be the answer in {town}", lede=f"{len(rows)} phrases, {len(pages)} pages, and one list of places where your name must match."))
    return f"{len(rows)} phrases, {len(pages)} page titles, schema file"


# ------------------------------------------------------------------------------------------------ the Google listing
def season_of(month: int) -> str:
    return ["winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "fall", "fall", "fall", "winter"][month - 1]


def google(job, out) -> str:
    names = [n for n, _ in job.services]
    lst = (", ".join(n.lower() for n in names[:-1]) + " and " + names[-1].lower()) if len(names) > 1 else names[0].lower()
    where = f"{', '.join(job.areas[:-1])} and {job.areas[-1]}" if len(job.areas) > 1 else job.town
    desc = job.google_desc if 0 < len(job.google_desc) <= 750 else cut(f"{dot(job.about)}Our services: {lst}. We work in {where}. " + (f"Open {job.hours_line}." if job.hours["ok"] else ""), 750)
    st, sl = job.trade[season_of(job.start.month)]
    posts = [(names[0], f"{names[0]} in {job.town}. {dot(job.services[0][1])}Call {job.name} and tell us what you need.")]
    posts += [(n, f"We also do {n.lower()}. {dot(l)}Ask us about it.") for n, l in job.services[1:2]]
    posts += [(st, sl), ("Our hours", f"We are open {job.hours_line}." if job.hours["ok"] else "Call us to check our hours this week.")]
    qa = [("Where do you work?", f"In {where}."), ("What do you do?", f"{lst[0].upper() + lst[1:]}."), ("When are you open?", f"{job.hours_line}."), ("How do I reach you?", f"Call {job.phone}" + (f" or write to {job.email}." if job.email else "."))]
    if job.raw.get("payment"):
        p = job.raw["payment"]
        qa.append(("How can I pay?", (", ".join(map(str, p)) if isinstance(p, list) else str(p)).rstrip(".") + "."))
    days = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in job.hours_rows)
    body = (S.sec("The fields", S.copy("Business name", job.name, "Exactly as on the sign. No extra words.") + S.copy("Main category", job.trade["google"] or job.trade["label"], "Pick the closest one Google offers.") + S.copy("Phone", job.phone) + (S.copy("Website", job.url) if job.url else "")
                  + S.copy("Address", job.address_line, "Hide it if customers never visit you there.") + S.copy("Areas you serve", ", ".join(job.areas)) + S.copy("Description", desc, f"{len(desc)} of 750 characters. No phone and no link: Google does not allow them here."), "Tap Copy, paste, next.")
            + S.sec("Hours", f"<table><tbody>{days}</tbody></table>" if days else "<p>We do not have your hours yet. Send them and we add them.</p>", "Add your holidays too.")
            + S.sec("Services", "".join(S.copy(n, cut(l or n, 300)) for n, l in job.services))
            + S.sec("Photos to take", S.checks(job.trade["photos"][:10], "f"), "Phone held sideways, daylight, no filter.")
            + S.sec("First four updates", "".join(S.copy(f"Week {i}: {a}", b) for i, (a, b) in enumerate(posts, 1)), "One a week. Add a real photo to each.")
            + S.sec("Questions people ask", "".join(S.copy(q, a) for q, a in qa), "Good for the website too."))
    S.put(out, "google-listing.html", S.page(job, "Google Business Profile", body, h1="Your Google listing, ready to paste", lede="Tap Copy, then paste it into the same field on Google. You stay the owner; we never need your password."))
    return f"every field written, {len(posts)} updates, {len(job.trade['photos'][:10])} photos to take"


# ------------------------------------------------------------------------------------------------ brand kit
def brand(job, out) -> str:
    p = K.palette(job.color)
    colors = [("Main", p["fill"], p["ink"]), ("Pale", p["soft"], "#11161c"), ("Ink", "#11161c", "#ffffff"), ("Paper", "#fbfcfd", "#11161c")]
    vx = lambda x: re.sub(r"([,;\\])", r"\\\1", x)
    vc = "\r\n".join(["BEGIN:VCARD", "VERSION:3.0", f"N:{vx(job.name)};;;;", f"FN:{vx(job.name)}", f"ORG:{vx(job.name)}", f"TEL;TYPE=WORK,VOICE:{job.e164}"] + ([f"EMAIL:{job.email}"] if job.email else []) + ([f"URL:{job.url}"] if job.url else [])
                     + ([f"ADR;TYPE=WORK:;;{vx(job.address)};{vx(job.town)};{job.state};{job.zip};US"] if job.address else []) + ["END:VCARD", ""])
    S.put(out, "contact.vcf", vc)
    logo = ""
    if job.raw.get("logo"):
        logo = "logo" + os.path.splitext(job.raw["logo"])[1].lower()
        shutil.copyfile(job.file(job.raw["logo"]), os.path.join(out, logo))
    S.put(out, "mark.svg", S.mark(job, 512) + "\n")
    S.put(out, "mark-one-color.svg", S.mark(job, 512, "#11161c", "#ffffff") + "\n")
    q = QR.make(unicodedata.normalize("NFKD", vc.replace("\r\n", "\n")).encode("ascii", "ignore").decode(), "M").svg(border=2, title=f"Save {job.name} as a contact")
    S.put(out, "contact-code.svg", q)
    front = f'<div class="bc fr">{S.mark(job, 72, p["ink"], p["fill"])}<div><b>{E(job.name)}</b><span>{E(job.trade["label"])}, {E(job.town)}</span></div></div>'
    back = f'<div class="bc"><div><b class="num">{E(job.phone)}</b>' + (f"<span>{E(job.domain)}</span>" if job.domain else "") + (f"<span>{E(job.email)}</span>" if job.email else "") + f"<span>{E(job.address_line)}</span></div><div class=\"q\">{q}</div></div>"
    sig = (f'<table cellpadding="0" cellspacing="0" style="width:auto;font-family:Arial,sans-serif;font-size:14px;line-height:20px;color:#11161c"><tr><td style="border:0;padding:0 14px 0 0;border-right:3px solid {p["accent"]}"><b style="font-size:16px">{E(job.owner or job.name)}</b><br>{E(job.name if job.owner else job.trade["label"])}</td>'
           f'<td style="border:0;padding:0 0 0 14px"><a href="tel:{job.e164}" style="color:#11161c;text-decoration:none">{E(job.phone)}</a>' + (f'<br><a href="{E(job.url)}" style="color:{p["accent"]}">{E(job.domain)}</a>' if job.url else "") + f"<br>{E(job.address_line)}</td></tr></table>")
    S.put(out, "email-signature.html", f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Email signature | {E(job.name)}</title></head><body style="margin:24px;background:#fff">{sig}</body></html>\n')
    css = (".pal{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));border-radius:14px;overflow:hidden;border:1px solid var(--line)}.pal div{padding:72px 16px 16px;font-size:.9375rem;-webkit-print-color-adjust:exact;print-color-adjust:exact}.pal b{display:block}"
           ".bc{width:100%;max-width:440px;aspect-ratio:3.5/2;border-radius:10px;background:#fff;color:#11161c;border:1px solid var(--line);padding:24px;display:flex;justify-content:space-between;align-items:flex-end;gap:12px;margin:0 0 16px;-webkit-print-color-adjust:exact;print-color-adjust:exact}.bc b{display:block;font-size:1.25rem;letter-spacing:-.02em;line-height:1.15;white-space:nowrap}.bc.fr b{white-space:normal;font-size:1.5rem}.bc span{display:block;font-size:.8125rem;margin-top:4px;overflow-wrap:anywhere}"
           f".bc.fr{{background:{p['fill']};color:{p['ink']};flex-direction:column;align-items:flex-start;border:0}}.bc.fr span{{font-size:.9375rem}}.bc .q{{flex:none}}.bc .q svg{{width:104px;height:104px;display:block}}@media print{{.bc{{width:3.5in;height:2in}}}}.mk{{display:flex;gap:24px;align-items:end;flex-wrap:wrap}}")
    ratio = K.contrast(p["fill"], p["ink"])
    body = (S.sec("The mark", (f'<p style="background:#fff;border:1px solid var(--line);border-radius:14px;padding:24px"><img src="{logo}" alt="{E(job.name)} logo" style="display:block;max-width:min(100%,280px);max-height:120px"></p><p>Your own logo comes first: <a href="{logo}">{logo}</a>. The letter mark is for tiny places.</p>' if logo else "<p>A letter mark, until there is a real logo. It holds its shape down to 32 pixels.</p>") + f'<div class="mk">{S.mark(job, 128)}{S.mark(job, 64)}{S.mark(job, 32)}{S.mark(job, 64, "#11161c", "#ffffff")}</div><p style="margin-top:16px">Files: <a href="mark.svg">in color</a>, <a href="mark-one-color.svg">one color</a></p>')
            + S.sec("Colors", '<div class="pal">' + "".join(f'<div style="background:{c};color:{i}"><b>{n}</b><span class="num">{c}</span></div>' for n, c, i in colors) + f'</div><p class="soft" style="margin-top:16px">Text on the main color reads at {ratio:.1f} to 1. The minimum is 4.5.</p>', "From your brand color." if job.own_color else "A starting point. Tell us the color of your van or sign.")
            + S.sec("Business card", front + back + '<button class="btn np" type="button" data-print=".bc">Print the business card</button>', "3.5 by 2 inches. The code saves you as a contact.")
            + S.sec("Email signature", f'<div style="background:#fff;padding:16px;border-radius:10px;overflow-x:auto">{sig}</div><p style="margin-top:16px">Open <a href="email-signature.html">the signature page</a>, select it all, copy, and paste it into your mail settings.</p>')
            + S.sec("How you sound", S.ul(["Say what you do, then how to reach you.", "Say \"we\" and \"you\". Skip words like premier, trusted or quality: everyone uses them.", "Never print a claim you cannot show a paper for."])))
    S.put(out, "brand-kit.html", S.page(job, "Brand kit", body, h1="One look, everywhere", lede="A mark, four colors, a card and a signature that belong together.", css=css))
    return "mark, 4 colors, business card, signature, contact code"
