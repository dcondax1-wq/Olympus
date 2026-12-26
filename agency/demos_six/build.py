"""Six complete sample sites (dentist, HVAC, barber, auto repair, landscaping, cafe) from short page files.

    python agency/demos_six/build.py            writes tools/web_public/agency/demos/<trade>/
    python agency/demos_six/build.py dentist    one trade

A site = sites/<trade>/site.json (name, phone, hours, menu) + one file per page + look.css + act.js. The shared bones are in core/.
Each finished folder stands alone: copy it to any host and it works. Pictures come from art/*.py (Blender, free) through pictures.py.
"""
import hashlib, html, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parents[1] / "tools" / "web_public" / "agency" / "demos"
DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
SUN = '<svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.4M12 19.1v2.4M2.5 12h2.4M19.1 12h2.4M5.3 5.3L7 7M17 17l1.7 1.7M5.3 18.7L7 17M17 7l1.7-1.7"/></svg>'
MOON = '<svg class="moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.2A8.3 8.3 0 0 1 9.8 4a8.3 8.3 0 1 0 10.2 10.2z"/></svg>'


def clock(h):
    m, k = round(h % 1 * 60), int(h)
    return f"{k % 12 or 12}{':%02d' % m if m else ''} {'am' if k < 12 else 'pm'}"


def hours_rows(hours):
    """Monday first, equal days in a row joined."""
    order, rows = [1, 2, 3, 4, 5, 6, 0], []
    for d in order:
        v = hours[d]
        if rows and rows[-1][1] == v:
            rows[-1][0].append(d)
        else:
            rows.append([[d], v])
    return "".join('<dt data-days="%s">%s</dt><dd>%s</dd>' % (",".join(map(str, d)), DAYS[d[0]] + (" to " + DAYS[d[-1]] if len(d) > 1 else ""), "%s to %s" % (clock(v[0]), clock(v[1])) if v else "Closed") for d, v in rows)


def form(s):
    f = s["form"]
    opts = "".join(f"<option>{html.escape(o)}</option>" for o in f["choices"])
    return f'''<form class="form" novalidate>
<div class="two"><div class="field"><label for="f-name">Your name</label><input id="f-name" name="name" autocomplete="name" required data-miss="Tell us what to call you."><p class="err" id="f-name-e" role="alert"></p></div>
<div class="field"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required data-miss="We call this number to confirm."><p class="err" id="f-phone-e" role="alert"></p></div></div>
<div class="two"><div class="field"><label for="f-what">{f["what"]}</label><select id="f-what" name="what">{opts}</select></div>
<div class="field"><label for="f-day">{f.get("day", "Best day")}</label><input id="f-day" name="day" type="date"></div></div>
<div class="field"><label for="f-about">{f["about"]}</label><textarea id="f-about" name="about" rows="3"></textarea></div>
<button class="btn go" type="submit">{f["button"]}</button>
<p class="note">{f["after"]}</p></form>
<div class="done" hidden><h2 tabindex="-1">That works, <span data-first>friend</span>.</h2><p>On the real site this lands in the owner's inbox and texts them. This sample sent nothing and kept nothing.</p><p><button class="btn line" type="button" data-again>Go back to the form</button></p></div>'''


def build(slug):
    src, dst = HERE / "sites" / slug, OUT / slug
    dst.mkdir(parents=True, exist_ok=True)
    s = json.loads((src / "site.json").read_text("utf-8"))
    css = (HERE / "core/core.css").read_text("utf-8") + (src / "look.css").read_text("utf-8")
    js = (HERE / "core/core.js").read_text("utf-8") + "\n" + (src / "act.js").read_text("utf-8")
    for k in re.findall(r"/\*(\w+)\*/\{\}/\*END\*/", js):                  # picture facts written by the renderer (where the vents are ...)
        js = js.replace("/*%s*/{}/*END*/" % k, json.dumps(json.loads((src / (k.lower() + ".json")).read_text("utf-8")), separators=(",", ":")))
    css = re.sub(r"\n+", "\n", re.sub(r"/\*(?!!).*?\*/", "", css, flags=re.S)).strip() + "\n"
    (dst / "site.css").write_text(css, "utf-8", newline="\n")
    (dst / "site.js").write_text(js, "utf-8", newline="\n")
    tag = lambda t: hashlib.sha1(t.encode()).hexdigest()
    vj, vc = str(int(tag(js)[:6], 16)), str(int(tag(css)[:6], 16))
    phone = '<a href="tel:+1%s">%s</a>' % (re.sub(r"\D", "", s["phone"]), s["phone"])
    ld = {"@context": "https://schema.org", "@type": s["schema"], "name": s["name"] + " (sample)", "telephone": s["phone"], "address": {"@type": "PostalAddress", "streetAddress": s["street"], "addressLocality": s["town"]},
          "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][i], "opens": "%02d:%02d" % (int(h[0]), h[0] % 1 * 60), "closes": "%02d:%02d" % (int(h[1]), h[1] % 1 * 60)} for i, h in enumerate(s["hours"]) if h]}
    for file, label in s["pages"]:
        raw = (src / file).read_text("utf-8")
        head, body = raw.split("\n", 1)
        title, desc = [x.strip() for x in head.strip("<!-> ").split("|")]
        body = body.replace("{{form}}", form(s)).replace("{{phone}}", phone).replace("{{tel}}", "tel:+1" + re.sub(r"\D", "", s["phone"])).replace("{{hours}}", '<dl class="hours" data-hours="%s">%s</dl>' % (html.escape(json.dumps(s["hours"])), hours_rows(s["hours"])))
        href = lambda f: "./" if f == "index.html" else f
        nav = "".join('<a href="%s"%s>%s</a>' % (href(f), ' aria-current="page"' if f == file else "", l) for f, l in s["pages"] if l and f != s["cta"][0])
        pre = "".join('<link rel="preload" as="image" href="%s" fetchpriority="high"%s>' % (p.split("|")[0], ' media="%s"' % p.split("|")[1] if "|" in p else "") for p in (s.get("preload", []) if file == "index.html" else []))
        ld_tag = '<script type="application/ld+json">%s</script>' % json.dumps(ld, separators=(",", ":")) if file == "index.html" else ""
        page = f'''<!doctype html>
<html lang="en" data-page="{file[:-5]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="{s["color"][0]}" media="(prefers-color-scheme: light)"><meta name="theme-color" content="{s["color"][1]}" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:image" content="thumb.jpg">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<script>{(HERE / "core/head.js").read_text("utf-8").strip()}</script>
<link rel="preload" as="font" type="font/woff2" href="{s["font"]}" crossorigin>{pre}
<link rel="stylesheet" href="site.css?v={vc}">
<script src="site.js?v={vj}" type="module"></script>{ld_tag}
</head>
<body>
<a class="skip" href="#main">Skip to the page</a>
<p class="sample">{s["sample"]}</p>
<header class="top"><div class="wrap">
<a class="brand" href="./">{s["mark"]}<span data-biz>{s["name"]}</span></a>
<nav class="links" aria-label="Main">{nav}</nav>
<button class="ico" type="button" data-theme-btn aria-label="Switch light and dark">{MOON}{SUN}</button>
<button class="ico burger" type="button" aria-label="Open the menu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h18M3 12h18M3 17h18"/></svg></button>
<a class="btn go" href="{s["cta"][0]}">{s["cta"][1]}</a>
</div></header>
<dialog class="sheet" id="menu" aria-label="Menu"><button class="ico" type="button" data-close aria-label="Close the menu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button><nav>{nav}</nav><a class="btn go" href="{s["cta"][0]}">{s["cta"][1]}</a><a class="btn line" href="tel:+1{re.sub(r"[^0-9]", "", s["phone"])}">Call {s["phone"]}</a></dialog>
<main id="main">
{body.strip()}
</main>
<footer class="foot"><div class="wrap">
<div><h2 data-biz>{s["name"]}</h2><p>{s["foot"]}</p></div>
<div><h2>Hours</h2>{'<dl class="hours" data-hours="%s">%s</dl>' % (html.escape(json.dumps(s["hours"])), hours_rows(s["hours"]))}<p class="open-now" data-open></p></div>
<div><h2>Find us</h2><p>{s["street"]}<br><span data-town>{s["town"]}</span></p><p>{phone}</p></div>
</div></footer>
</body>
</html>
'''
        page = page.replace("><h2>Hours</h2>", "><h2>Hours</h2>", 1)
        (dst / file).write_text(page, "utf-8", newline="\n")
    (dst / "icon.svg").write_text(s["icon"], "utf-8", newline="\n")
    print(slug, "ok", len(s["pages"]), "pages")


if __name__ == "__main__":
    for x in sys.argv[1:] or sorted(p.name for p in (HERE / "sites").iterdir() if (p / "site.json").exists()):
        build(x)
