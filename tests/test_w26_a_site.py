"""Lane a-site, 2026-12-26: the agency's public website (tools/agency_site.py -> agency/launch/, agency/showcase/). Static, a few seconds.
    python -X utf8 tests/test_w26_a_site.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import agency_site as AS  # noqa: E402

RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("  [OK]  " if ok else "  [FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"))


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def ratio(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def main():
    book = json.load(open(AS.BOOK, encoding="utf-8"))
    fs = AS.build_files()
    allh = "".join(v for k, v in fs.items() if k.endswith(".html")) + "".join(AS.pitch_files().values())
    ok = {0}
    for p in book["packages"]:
        ok |= {p["setup"], p["monthly"], p["setup"] + 12 * p["monthly"]}
    nu = book["no_upfront"]
    ok |= {nu["monthly"], 12 * nu["monthly"], book["care_plan"]["monthly"], -(-(book["packages"][0]["setup"] + 12 * book["packages"][0]["monthly"]) // 12)}
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", allh)
    got = {int(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", text)}
    check("every dollar on the site comes from the price book (or is its first-year sum, said so)", got <= ok and "first year, all in" in text.lower(), got - ok)
    check("no word about bots, trading or Olympus; no reviews, clients, awards or promises claimed",
          not re.search(r"olympus|jarvis|\btrading\b|\bbots?\b|trusted by|happy clients|award-winning|testimonial|guarantee", re.sub(r"<[^>]+>", " ", text), re.I))
    check("placeholders stay calm: no fake phone, no example address, noindex until the name is real", "555-0100" not in text and "example.com" not in text and "index, follow" not in allh)
    css = open(os.path.join(AS.OUT, "brand.css"), encoding="utf-8").read()
    blocks = [dict(re.findall(r"--ag-([a-z-]+):(#[0-9a-f]{6})", b)) for b in (css.split(':root[data-theme="dark"]')[0], css.split(':root[data-theme="dark"]')[1])]
    low = [(i, a, b, round(ratio(t[a], t[b]), 2)) for i, t in enumerate(blocks) for a in ("ink", "soft", "faint", "accent-text", "good", "warn", "bad") for b in ("bg", "surface") if ratio(t[a], t[b]) < 4.5]
    check("every text colour of the brand reads at 4.5:1 or better, light and dark; white on the red button too", not low and all(ratio(t["on-accent"], t["accent"]) >= 4.5 for t in blocks), low)
    m = AS.intake("Hello, I would like a sample site.\n\nBusiness: Sample Creek Plumbing\nTrade: Plumber\nTown: Frederick\nContact: Sam\nPhone: (301) 555-0142\nGoals: More calls\nPlan: Call engine\n\nWe do drains.")
    keys = {"sample", "name", "trade", "phone", "email", "address", "town", "state", "zip", "domain", "hours", "tagline", "about", "services", "areas", "package", "goals", "logo", "photos"}
    check("a message from the contact form becomes the one intake file", keys <= set(m) and m["name"] == "Sample Creek Plumbing" and m["package"] == "callengine" and m["trade"] == "plumber" and m["notes"] == "We do drains.", m)
    for d in AS.demos():
        if not os.path.isfile(os.path.normpath(os.path.join(AS.OUT, d[3]))):
            check(f"demo picture {d[3]}", False)
    check("the committed pages are what the tool writes today", all(open(os.path.join(AS.OUT, *k.split("/")), encoding="utf-8").read() == v for k, v in fs.items()), "run python tools/agency_site.py")
    print(f"{sum(RES)} passed, {len(RES) - sum(RES)} failed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
