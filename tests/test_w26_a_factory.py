"""The multi-page site factory (agency/multisite.py + agency/factory/engine.js): one intake -> a finished site in 12 looks.
    python -X utf8 -m tests.test_w26_a_factory      (no network, no browser, about 10 s)
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agency import multisite as M  # noqa: E402
from agency import sitecheck as SC  # noqa: E402

BAD = []
TODAY = "2026-12-26"
BASE = {"sample": True, "name": "Sample Creek Plumbing", "trade": "plumber", "phone": "(301) 555-0142", "email": "office@example.com", "address": "100 Sample Creek Road", "town": "Frederick", "state": "MD", "zip": "21701",
        "domain": "samplecreek.example.com", "hours": "Mo-Fr 07:00-17:00; Sa 08:00-12:00; Su off", "tagline": "Plumbing repairs with the price agreed first",
        "about": "We fix leaks, drains and water heaters in and around Frederick. You get a written price before any work starts.",
        "services": [["Leak repair", "Find it, fix it, dry it out"], ["Drain cleaning", "Kitchen, bath and main lines"], ["Water heaters", "Repair and replacement"]],
        "areas": ["Frederick", "Walkersville", "Middletown"], "package": "starter", "goals": "more calls", "logo": "", "photos": []}
RICH = {"name": "Caf\u00e9 \"Ex<ample>\" & Sons' Bakery LLC", "trade": "coffee shop", "phone": "301.555.0199", "email": "hello@example.com", "address": "12 Example Street", "town": "Hagerstown", "state": "md", "zip": "21740",
        "domain": "https://bakery.example.com/", "hours": "Mon-Fri 6am to 2:30pm, Sat 7am\u2013noon, Sunday closed", "headline": "Bread before seven", "tagline": "Baked on Example Street",
        "about": "Dr. Example bakes. So does St. Mary.\nSecond part \u2028 here.", "colors": {"accent": "#F2B632"},
        "services": [{"title": "Sourdough", "line": "Two day dough", "details": "Mixed at noon </script><b>x</b>, baked at five.", "price": "$7"}, "Rolls", ["Sourdough", "Again"], ["Cakes (to order!)", ""]], "areas": "Hagerstown; Funkstown",
        "reviews": [["Test text only.", "Example A.", "Google"], ["No name so it is dropped", ""]], "faq": [["Walk-ins?", "Yes."]], "team": [["Alex Example", "Baker", ""]],
        "social": {"instagram": "https://instagram.com/example", "facebook": "javascript:alert(1)"}, "license": "Example 000", "form": "formspree:abc123", "booking_url": "https://book.example.com/x?a=1&b=2"}
POOR = {"name": "The Odd Shop", "trade": "kite repair", "hours": "by appointment", "phone": "ask"}
NIGHT = {"name": "Night Bar", "trade": "bar", "town": "Frederick", "state": "MD", "hours": "Mo-Su 18:00-02:00", "phone": "3015550100", "services": ["Drinks", "Snacks"], "form": "mailto", "email": "bar@example.com"}


def check(name, ok, extra=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  {extra}" if extra and not ok else ""))
    if not ok:
        BAD.append(name)


def build(x, **kw):
    d = tempfile.mkdtemp()
    return M.write_site(x, d, d, today=TODAY, **kw)


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


def main():
    # 1. every look passes our own file check, in light and dark
    for lk in M.LOOK_IDS:
        c = build(BASE, look=lk, make_zip=False)["check"]
        check(f"{lk}: finished site, nothing a client must never receive, own check 95+", c["ok"] and min(c["scores"].values()) >= 95, str(c["hard_fails"]) + str(c["to_fix"]))
    check("12 looks, 12 palettes, 12 different first objects, own fonts with their licence",
          len(M.LOOK_IDS) == 12 and len({tuple(v["light"].values()) for v in M.LOOKS.values()}) == 12 and len({v["object"] for v in M.LOOKS.values()}) == 12
          and all(os.path.isfile(os.path.join(M.MULTI, "fonts", f + e)) for v in M.LOOKS.values() for _, f, _w in v["fonts"] for e in (".woff2", "-OFL.txt")))
    low = [(k, m, x) for k, v in M.LOOKS.items() for m in ("light", "dark") for x in SC.low_pairs(v[m], M.PAIRS)]
    check("every text pair readable (WCAG AA) in both modes of every look", not low, str(low))
    low = [(k, m, c, x) for k, v in M.LOOKS.items() for m in ("light", "dark") for c in ("#f2b632", "#0000ff", "#ffffff", "#000000", "#808080", "#e0457b", "#00ff88") for x in SC.low_pairs(M.brand_palette(v[m], c), M.PAIRS)]
    check("a client's own brand colour stays readable in every look", not low, str(low[:4]))

    # 2. the pages of the starter package
    r = build(BASE)
    sd = r["site_dir"]
    pages = set(r["pages"])
    check("starter: home, services, areas, about, contact + privacy, terms, accessibility, thanks, 404",
          pages == {f"{p}.html" for p in ("index", "services", "areas", "about", "contact", "privacy", "terms", "accessibility", "thanks", "404")}, str(pages))
    home = read(sd, "index.html")
    check("sample is said once on the page and it stays out of search", home.count("Sample site.") == 1 and "noindex" in home and "Disallow: /" in read(sd, "robots.txt"))
    check("call link, map links, form with labels and a trap for robots", 'href="tel:+13015550142"' in home and "google.com/maps/search" in home and "maps.apple.com" in home and 'netlify-honeypot="company"' in read(sd, "contact.html"))
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', home, re.S).group(1))
    check("structured data: type, address, six open days, towns, services",
          ld["@type"] == "Plumber" and len(ld["openingHoursSpecification"]) == 6 and len(ld["areaServed"]) == 3 and len(ld["makesOffer"]) == 3 and ld["address"]["postalCode"] == "21701")
    text = re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", " ".join(read(sd, p) for p in pages)).lower()
    check("client pages: no bots, trading or Olympus; no invented praise or promise", not re.search(r"olympus|\bbots?\b|trading|\bai\b|guarantee|licensed|insured|24/7|years of experience|best in|#1|5 stars|trusted by", text))
    with zipfile.ZipFile(io.BytesIO(open(r["zip"], "rb").read())) as z:
        check("zip: index.html on top, fonts inside", {"index.html", "site.css", "_headers", "fonts/barlow-condensed.woff2"} <= set(z.namelist()))
    hsh = re.search(r"sha256-[^']+", read(sd, "_headers")).group(0)
    inline = re.search(r"<script>(.*?)</script>", home, re.S).group(1)
    check("the one inline script matches the security header", hsh == "sha256-" + base64.b64encode(hashlib.sha256(inline.encode()).digest()).decode())
    br = json.loads(read(r["dir"], "site.json"))["brand"]
    check("site.json carries the brand (accent, ink, paper, mark) for the rest of the client's kit", br["mark"] == "SC" and br["accent"] == M.LOOKS["ticket"]["light"]["accent"] and all(re.match(r"#[0-9a-f]{6}$", br[k]) for k in ("accent", "ink", "paper")), str(br))
    check("check.json says it is our own check, not a Google score", "not Google" in json.loads(read(r["dir"], "check.json"))["about"] and "100" not in read(r["dir"], "BEFORE_LAUNCH.txt"))
    check("phone bar waits until the hero buttons are gone", "'.hero .actions'" in read(sd, "site.js") and ".callbar.away" in read(sd, "site.css"))

    # 3. the live site
    try:
        build(BASE, final=True)
        check("a made-up sample can never be built as a live site", False)
    except ValueError:
        check("a made-up sample can never be built as a live site", True)
    live = build(RICH, final=True)
    ls = live["site_dir"]
    check("live: indexed, canonical, sitemap with every page once",
          "index, follow" in read(ls, "index.html") and 'rel="canonical" href="https://bakery.example.com/"' in read(ls, "index.html") and read(ls, "sitemap.xml").count("<loc>") == len(live["pages"]) - 2)
    check("live: quotes, accents and script tags in the client's text stay text", live["check"]["ok"] and "<b>x</b>" not in read(ls, "service-sourdough.html") and "javascript:" not in read(ls, "index.html"), str(live["check"]["hard_fails"]))
    check("colors.accent from the intake is used", live["site"]["brand_color"] == "#f2b632" and "#f2b632" in read(ls, "site.css"))
    check("a review without a name is dropped, a named one gets its page", "No name" not in read(ls, "reviews.html") and "Example A." in read(ls, "reviews.html"))
    wk = live["site"]["hours"]["week"]
    check("hours written the normal way are understood", wk[0] == [[360, 870]] and wk[5] == [[420, 720]] and wk[6] == [], str(live["site"]["hours"]))
    for raw, day, want in (("Monday - Friday: 8:00 AM - 5:00 PM; Saturday & Sunday: Closed", 4, [[480, 1020]]), ("Daily 11am-9pm", 6, [[660, 1260]]), ("Tues-Thurs 9am-5pm", 3, [[540, 1020]]), ("Mon, Wed, Fri 9am-1pm", 2, [[540, 780]])):
        h = M.H.parse(M.hours_text(raw))
        check(f"hours: {raw}", h["ok"] and h["week"][day] == want, M.hours_text(raw))
    poor = build(POOR)
    check("three facts are enough for an honest small site", poor["check"]["ok"] and "Kite repair" in read(poor["site_dir"], "index.html") and len(poor["check"]["todo"]["missing"]) >= 6, str(poor["check"]["hard_fails"]))
    for x, y in (("dog groomer", "pet_grooming"), ("Plumbing & Heating", "plumber"), ("law firm", "law"), ("General contractor", "builder"), ("Med Spa", "med_spa"), ("", "default"), ("barber shop", "barber")):
        check(f"trade '{x}' = {y}", M.trade_key(x) == y, M.trade_key(x))
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "site"))
    open(os.path.join(d, "site", "mine.txt"), "w").close()
    try:
        M.write_site(BASE, d, d)
        check("never deletes a folder it did not make", False)
    except ValueError:
        check("never deletes a folder it did not make", os.path.isfile(os.path.join(d, "site", "mine.txt")))
    d = tempfile.mkdtemp()
    dot = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    ph = M.write_site({**BASE, "photos": ["../../etc/passwd", "https://example.com/a.jpg", dot]}, d, d, today=TODAY)
    check("pictures: only files next to the intake or inside it, never downloaded, size known",
          [(p["w"], p["h"]) for p in ph["site"]["photos"]] == [(1, 1)] and len([n for n in ph["check"]["todo"]["missing"] if "picture" in n]) == 2 and ph["check"]["ok"], str(ph["check"]["todo"]))

    # 4. the command the other tools call
    tmp = tempfile.mkdtemp()
    fx, out = os.path.join(tmp, "c.json"), os.path.join(tmp, "o")
    with open(fx, "w", encoding="utf-8") as fh:
        json.dump(BASE, fh)
    run = subprocess.run([sys.executable, "-X", "utf8", "-m", "agency.build_site", "--intake", fx, "--out", out], cwd=ROOT, capture_output=True, text=True)
    check("python -m agency.build_site --intake FILE --out DIR", run.returncode == 0 and all(os.path.isfile(os.path.join(out, *p)) for p in (("site", "index.html"), ("check.json",), ("BEFORE_LAUNCH.txt",), ("site.json",))), run.stderr[-300:])
    run = subprocess.run([sys.executable, "-X", "utf8", "-m", "agency.sitecheck", os.path.join(out, "site")], cwd=ROOT, capture_output=True, text=True)
    check("python -m agency.sitecheck reads the multi-page site", run.returncode == 0 and "OK" in run.stdout, run.stdout + run.stderr[-300:])

    # 5. the phone page builds exactly the same site
    data = os.path.join(M.WEB, "engine-data.json")
    bdl = M.bundle()
    check("the browser copy is fresh (else: python -m agency.build_site --export-web)", os.path.isfile(data) and json.loads(read(data)) == {**json.loads(json.dumps(bdl)), "theme_script": M.THEME_SCRIPT, "theme_hash": M.THEME_HASH})
    jobs, want = [], []
    for x in (BASE, RICH, POOR, NIGHT):
        for lk in M.LOOK_IDS:
            for mode in ("demo", "final"):
                jobs.append([x, lk, mode])
                s = M.site_from_intake(x, lk)
                want.append([M.render(s, mode, {"today": TODAY}, bdl), M.todo(s), s["brand"]])
    js = ("import fs from 'fs';import * as E from %s;E.setBundle(JSON.parse(fs.readFileSync(%s)));const J=JSON.parse(fs.readFileSync(0));"
          "console.log(JSON.stringify(J.map(([x,l,m])=>{const s=E.siteFromIntake(x,l);return [E.render(s,m,{today:%s}),E.todo(s),s.brand]})))") % (json.dumps("file://" + os.path.join(M.WEB, "engine.js")), json.dumps(data), json.dumps(TODAY))
    try:
        run = subprocess.run(["node", "--input-type=module", "-e", js], input=json.dumps(jobs), capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        print("[SKIP] no node here: the browser copy is not compared")
        run = None
    if run is not None:
        got = json.loads(run.stdout) if run.returncode == 0 else []
        diff = []
        for j, a, b in zip(jobs, want, got):
            for f in sorted(set(a[0]) | set(b[0])):
                p, q = a[0].get(f, ""), b[0].get(f, "")
                if p != q:
                    i = next((i for i, (c, e) in enumerate(zip(p, q)) if c != e), min(len(p), len(q)))
                    diff.append(f"{j[0]['name'][:8]} {j[1]} {j[2]} {f}: {p[max(0, i - 40):i + 40]!r} / {q[max(0, i - 40):i + 40]!r}")
            if a[1:] != b[1:]:
                diff.append("todo / brand " + str(a[1:]) + str(b[1:]))
        check(f"phone engine = Python engine, byte for byte ({len(jobs)} sites)", len(got) == len(jobs) and not diff, run.stderr[-600:] + "\n   ".join(diff[:4]))
    page, code = (open(os.path.join(M.WEB, f), encoding="utf-8").read() for f in ("make.html", "make.js"))
    ids = set(re.findall(r"\$\('#([\w-]+)'\)", code))
    check("site maker: every id the code asks for is on the page", ids and all(f'id="{i}"' in page for i in ids), str([i for i in ids if f'id="{i}"' not in page]))
    with open(os.path.join(M.WEB, "samples.json"), encoding="utf-8") as f:
        made = json.load(f)["samples"]
    check("site maker: 6 or more made-up trades, each marked and with reserved numbers only", len({x["trade"] for x in made}) >= 6 and all(
        x["sample"] is True and re.search(r"555-01\d\d$", x["phone"]) and x["email"].endswith("@example.com") for x in made))
    check("site maker: each made-up trade builds in all 12 looks", all("index.html" in M.render(M.site_from_intake(x, lk), "demo", {"today": TODAY}, bdl) for x in made for lk in M.LOOKS))
    print(f"\n{'ALL PASS' if not BAD else str(len(BAD)) + ' FAILED'}")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
