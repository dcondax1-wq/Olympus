"""THE FOCUS (agency/focus.py, agency/focus.json) and THE ROOFING KIT (agency/roofing_kit.json, agency/roofing/), 2026-12-28.

    python -X utf8 -m tests.test_agency_focus          (about 5 s; no network, made-up shops in a temp folder)

a. the setting: one word, a wrong word stops the run, "all" is the old machine; who counts as a Maryland roofer near Frederick
b. a whole run: only roofers, nearest first, a draft only with proof of life, the kit's words, other trades out of the way but still in the data,
   the public file names nobody, one switch to remodelers and everybody comes back
c. the kit: prices = the price book, short spoken words, no promise, the papers on disk are the ones the maker writes, no real shop in them
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from agency import bot as B, focus as F, roofing_kit as RK  # noqa: E402
from agency.nightly import proof as PR  # noqa: E402

check = AK.check
DAY = "2026-12-28"
MI = 1 / 69.0                                    # a mile in degrees of latitude


def raw(i, name, miles, phone, cat="roofing contractor", state="MD", south=True, **kw):
    r = {"id": i, "name": name, "niche": "contractor", "category": cat, "town": kw.pop("town", "Frederick"), "state": state, "phone": f"(301) 555-{phone:04d}", "email": "", "street": "", "zip": kw.pop("zip", "21701"),
         "lat": 39.4143 + (-1 if south else 1) * miles * MI, "lon": -77.4105, "hours": "", "web": {"verdict": "none"}}
    r.update(kw)
    return r


def proof(i, name, key="roofing", site="none", **k):
    return {"id": i, "name": name, "listing": ["https://example.org/listing"], "reviews": 48, "stars": 4.8, "newest": "2026-12-01", "seen": DAY, "trade_key": key, "trade_seen": ["Roofing contractor", "kitchen remodel"], "own_site": site,
            "site_checked": "searched the name and the number", "chain": False, "complaints": [], "services": ["a", "b", "c"], **k}


WEAK = {"checked": DAY, "up": True, "need": 9, "issues": ["no tap-to-call button", "not built for phones (no mobile layout)"]}


def run(argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        c = B.main(argv)
    return c, buf.getvalue()


def the_setting(t):
    p = os.path.join(t, "focus.json")

    def says(text):
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        try:
            return (F.setting(path=p) or {}).get("id")
        except ValueError as e:
            return "error: " + str(e)
    check("a. one word sets it; all = off; no file = off", says('{"focus": "roofing"}') == "roofing" and says('{"focus": "Remodelers"}') == "remodelers" and says('{"focus": "all"}') is None and F.setting(path=p + "x") is None)
    check("a. a wrong word or a broken file is an error, never a quiet 'all trades'", "not one of" in str(says('{"focus": "roofs"}')) and "does not read" in str(says('{"focus": ')) and "not one of" in str(says('{}')))
    check("a. the setting on file works, and the command line can say something else", F.setting() is None or F.setting()["id"] in F.FOCUS, F.setting())
    check("a. the kit's own switch line is this setting", RK.load()["switch"]["to"] in F.FOCUS and "agency/focus.json" in RK.load()["switch"]["how"])
    fx = F.setting("roofing")

    def w(name="Peak Roofing", miles=5, focus=fx, **kw):
        L = B.norm_lead(raw("x", name, miles, 1, **kw), "t")
        L["miles"] = miles
        return F.wanted(L, focus)
    check("a. a roofer near Frederick counts, by its name or by its category", w() and w("Hill Exteriors") and w("Shingle Kings", cat="contractor"))
    check("a. not: another state, over 35 miles, another trade, a rooftop bar, a supply house", not (w(state="VA") or w(miles=36) or w("Bay Plumbing", cat="plumber") or w("Rooftop Social", cat="lounge") or w("ABC Roofing Supply")))
    check("a. a Pennsylvania or Virginia shop the map calls MD does not slip in (zip code, else the state line)", not w(zip="17325") and not w(zip="20176") and not w(zip="", south=False, miles=30) and w(zip="", south=False, miles=15))
    rm = F.setting("remodelers")
    check("a. remodelers: kitchens and baths yes, cabinet shops, Bed Bath and plumbers no", w("Hill Kitchens", cat="kitchen remodeler", focus=rm) and not (w("Cabinet World", cat="kitchen cabinets", focus=rm) or w("Bed Bath and More", cat="store", focus=rm) or w(focus=rm)))


def the_run(t):
    web, co = os.path.join(t, "web"), os.path.join(t, "counties")
    os.makedirs(os.path.join(web, "leads", "towns"))
    os.makedirs(co)
    rows = [raw("r-far", "Far Ridge Roofing", 30, 1001), raw("r-near", "Near Peak Roofing", 2, 1002, town="Urbana"), raw("r-mid", "Middle Roofing", 12, 1003), raw("r-new", "Unproven Roofing", 1, 1004), raw("r-new2", "Unknown Shingle", 7, 1005),
            raw("r-weak", "Old Site Roofing", 9, 1006, web={"verdict": "has_site", "url": "https://oldsiteroofing.example"}), raw("r-ok", "Good Site Roofing", 3, 1007, web={"verdict": "has_site", "url": "https://goodsiteroofing.example"}),
            raw("r-va", "Leesburg Roofing", 20, 1008, state="VA"), raw("r-out", "Too Far Roofing", 40, 1009), raw("r-bad", "Two Star Roofing", 4, 1010),
            raw("m-1", "Hill Kitchens", 6, 1011, cat="kitchen remodeler"), raw("h-1", "Warm Heating", 1, 1012, cat="hvac contractor"), raw("h-2", "Cool Air", 2, 1013, cat="hvac contractor")]
    B.wj(os.path.join(web, "leads", "leads.json"), {"v": 1, "fetched": DAY, "leads": rows})
    keep = B.TOWNS_TOP, B.COUNTIES_DIR, B.SITE_SCORES, PR.FILE
    B.TOWNS_TOP, B.COUNTIES_DIR, B.SITE_SCORES, PR.FILE = web, co, os.path.join(t, "none.json"), os.path.join(t, "none2.json")
    priv, pub = os.path.join(t, "priv"), os.path.join(t, "pub.json")
    B.wj(os.path.join(priv, "site_cache.json"), {"url:oldsiteroofing.example": WEAK, "url:goodsiteroofing.example": {"checked": DAY, "up": True, "need": 0, "issues": []}})
    read = lambda n: json.load(open(os.path.join(priv, n), encoding="utf-8"))  # noqa: E731
    go = lambda focus, day=DAY, **k: run(["run", "--no-network", "--sources", "towns", "--public-out", k.get("pub", pub), "--today", day, "--private-dir", k.get("priv", priv), "--suppress", os.path.join(t, "s.txt"), "--focus", focus])  # noqa: E731
    stage = lambda i: ((read("state.json")["leads"].get(i)) or {}).get("stage")  # noqa: E731
    try:
        c, _ = go("all")
        check("b. focus off: the old machine, every trade gets drafts without proof", c == 0 and stage("h-1") == "drafted" and stage("r-new") == "drafted" and json.load(open(pub))["focus"]["id"] == "all")
        run(["mark", "h-2", "approved", "--private-dir", priv, "--suppress", os.path.join(t, "s.txt")])
        c, out = go("roofing")
        doc, html = json.load(open(pub)), open(os.path.join(priv, "today.html"), encoding="utf-8").read()
        check("b. focus on, nobody proven yet: no draft waits but the one you approved yourself; the others stepped back with the reason", c == 0 and stage("h-1") == stage("r-new") == "rested" and stage("h-2") == "approved" and doc["focus"]["proven"] == 0
              and [q["id"] for q in doc["queue"]] == ["h-2"], (out[-600:], doc["queue"]))
        twin = open(os.path.join(priv, "today.txt"), encoding="utf-8").read().splitlines()
        check("b. today.txt is the same list as plain text, one shop a line, for copy and paste on the Agency page; private folder only", [r.split(" | ")[0] for r in twin] == [m for m in re.findall(r"<h2>([^<]+)</h2>", html) if "Roofing" in m or "Shingle" in m]
              and twin[1].startswith("Near Peak Roofing | Urbana | ") and " | 2 miles | no website found" in twin[1] and "555-1002" in twin[1] and not os.path.exists(os.path.join(os.path.dirname(pub), "today.txt")), twin)
        order = [m for m in re.findall(r"<h2>([^<]+)</h2>", html) if "Roofing" in m or "Shingle" in m]
        check("b. the private sheet lists the shops to look at, nearest first, with the map, the call button and the kit's words; no other trade, no shop with a good site", order == ["Unproven Roofing", "Near Peak Roofing", "Two Star Roofing", "Unknown Shingle", "Old Site Roofing", "Middle Roofing", "Far Ridge Roofing"]
              and "tel:+13015551002" in html and "google.com/maps/search" in html and "this is a sales call" in html and "NOT checked against the Do Not Call list" in html and "have the sample site open" in html and html.index("Unproven Roofing") < html.index("Next steps to the first"), order)
        B.wj(os.path.join(priv, "proven.json"), {"shops": [proof("r-far", "Far Ridge Roofing"), proof("r-near", "Near Peak Roofing"), proof("r-mid", "Middle Roofing"), proof("r-weak", "Old Site Roofing", site="weak"), proof("r-bad", "Two Star Roofing", stars=2.1),
                                                                proof("r-ok", "Good Site Roofing", site="weak"), proof("r-va", "Leesburg Roofing"), proof("h-1", "Warm Heating", key="hvac"), proof("m-1", "Hill Kitchens", key="remodel")]})
        c, out = go("roofing")
        doc, dr = json.load(open(pub)), {d["id"]: d for d in read("drafts.json")["drafts"]}
        q = [x["id"] for x in doc["queue"] if x["stage"] == "drafted"]
        check("b. with proof on file: drafts only for proven Maryland roofers, nearest first; not the low stars, the good site, Virginia, the unproven or another trade", q == ["r-near", "r-weak", "r-mid", "r-far"], q)
        check("b. the offer is the Call engine, the call opens with the kit's words for the reason, a weak site gets the one fact we saw", all(x["package"] == B.book()["packages"]["callengine"]["name"] for x in doc["queue"] if x["id"] in q)
              and "found the map listing but no website" in dr["r-near"]["call"]["opener"] and "couldn't find a button to call you" not in dr["r-weak"]["call"]["opener"] and "the words were too small to read" in dr["r-weak"]["call"]["opener"] and "{" not in "".join(v for d in dr.values() for v in d["call"].values()), dr["r-weak"]["call"])
        check("b. the email side promises no free sample site and passes the slop test", not any("sample" in m["body"] or B.slop_problems(m["body"]) for i in q for m in dr[i]["messages"]))
        txt = json.dumps(doc)
        check("b. the public file names no roofer, no phone and no website of theirs", not re.search(r"Near Peak|Middle Roofing|Old Site|Far Ridge|Unproven|oldsiteroofing|555", txt) and "A roofer in Urbana (name on your private sheet)" in txt and B.public_problems(doc) == [])
        check("b. the public top list is roofers only, nearest first", [x["id"] for x in doc["top"]] == ["r-new", "r-near", "r-bad", "r-new2", "r-weak", "r-mid", "r-far"], [x["id"] for x in doc["top"]])
        ids = [x["id"] for x in read("leads.json")["leads"]]
        check("b. other trades stay in the data, behind the roofers", ids[0] == "r-new" and {"h-1", "h-2", "m-1", "r-va", "r-out"} <= set(ids) and max(ids.index(i) for i in q) < min(ids.index(i) for i in ("h-1", "m-1", "r-va")), ids)
        fresh = os.path.join(t, "fresh")
        c, out = go("all", priv=fresh, pub=pub)
        st = json.load(open(os.path.join(fresh, "state.json")))["leads"]
        check("b. a fresh machine still knows who only the focus sent away, and brings them back when it is off", c == 0 and st["h-1"]["stage"] == "drafted" and st["r-new"]["stage"] == "drafted", {k: v["stage"] for k, v in st.items()})
        c, out = go("remodelers")
        check("b. one word switches: the proven remodeler gets the draft, the roofers step back and nothing is lost", c == 0 and stage("m-1") == "drafted" and stage("r-near") == "rested" and "remodeler" in json.dumps(json.load(open(pub))["queue"]), out[-500:])
        go("roofing")
        check("b. and back again the same night", stage("r-near") == "drafted" and stage("m-1") == "rested")
        go("all")
        check("b. focus off: no old names are left behind in today.txt", not os.path.exists(os.path.join(priv, "today.txt")))
        check("b. off: everybody the focus sent away is back", stage("h-1") == "drafted" and not F.parked(read("state.json")))
        c, out = go("roofs")
        check("b. a wrong word stops the run and says so", c == 2 and "not one of" in out, out)
    finally:
        B.TOWNS_TOP, B.COUNTIES_DIR, B.SITE_SCORES, PR.FILE = keep


def the_kit(t):
    k, b = RK.load(), RK.book()
    check("c. the kit: prices match the price book, short openers that say it is a sales call, no promise, every outcome has a next step", RK.problems(k, b) == [], RK.problems(k, b))
    check("c. all the parts: three reasons, eight objections, a voicemail, a next step after every call", {o["id"] for o in k["openers"]} == set(F.LANES) and len(k["objections"]) == 8 and k["picks_up"]["voicemail"]["say"] and len(k["outcomes"]) >= 8
          and all(o["stage"] is None or o["stage"] in B.STAGE_IDS for o in k["outcomes"]))
    bad = json.loads(json.dumps(k))
    bad["close"]["say"] += " Only $399."
    bad["objections"][0]["say"] = "We guarantee you calls."
    bad["openers"][0]["say"] = "Hi there."
    check("c. the check bites: a wrong price, a promise and an opener that hides the sales call are caught", len(RK.problems(bad, b)) >= 3, RK.problems(bad, b))
    out = os.path.join(t, "papers")
    names = RK.build(out)
    diff = [n for n in names if open(os.path.join(out, n), encoding="utf-8").read() != open(os.path.join(RK.OUT, n), encoding="utf-8").read()]
    check("c. the four papers on disk are what the maker writes today (python -m agency.roofing_kit after a price change)", len(names) == 4 and not diff, diff)
    h = {n: open(os.path.join(RK.OUT, n), encoding="utf-8").read() for n in names}
    words = {n: re.sub(r"<(style|script)[\s\S]*?</\1>|<[^>]+>", " ", x) for n, x in h.items()}
    check("c. the same price on the offer and the agreement", all(x in words[n] for n in ("offer.html", "agreement.html") for x in ("$500", "$250", "$299")) and "30 days' notice" in words["agreement.html"].replace("&#x27;", "'"), words["offer.html"][:400])
    check("c. the report says SAMPLE before any number; the first-7-days list asks for the MHIC number on day 1", words["report-sample.html"].index("SAMPLE") < words["report-sample.html"].index("11") and "MHIC" in words["first-7-days.html"].split("Day 2")[0])
    check("c. no name, phone or email in any paper or in the kit", not re.search(r"\(\d{3}\) ?\d{3}-\d{4}|[\w.]+@[\w.]+\.\w+", " ".join(words.values()) + json.dumps(k)))
    check("c. papers: a light and dark button, nothing loaded from elsewhere, not for search engines", all("data-look" in x and "noindex" in x and not re.search(r"(?:src|href)=\"https?:", x) for x in h.values()))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="agency-focus-") as t:
        the_setting(t)
        the_run(t)
        the_kit(t)
    AK.finish()
