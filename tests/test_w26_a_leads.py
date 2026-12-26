"""TOP 100 PROSPECTS (wave 12-26, a-leads): agency/leads_check.py, agency/leads_top.py, agency/leadsfile.py, agency/leads/top100core.js.
Offline, about 5 s: made-up pages and a fake DNS; nobody is contacted.
    python -X utf8 -m tests.test_w26_a_leads"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import ssl
import subprocess
import sys
import tempfile
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agency import bot as B  # noqa: E402
from agency import leads_check as LC  # noqa: E402
from agency import leads_top as T  # noqa: E402
from agency import leadsfile  # noqa: E402

DAY = dt.date(2026, 12, 26)
RES = []
NOBODY = {"ids": set(), "phones": set(), "names": set(), "domains": set(), "registry": None}


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:500]}"), flush=True)


def lead(i=1, name="Example Plumbing Co", **k):
    L = B.norm_lead({"id": f"x{i}", "name": name, "town": "Frederick", "phone": f"(301) 555-01{i:02d}", "category": "plumbing", "street": "12 Sample St", "web": {"verdict": "none", "checked": "2026-11-21"}, **k}, "test")
    L["value"], L["trade"] = LC.trade_of(L)
    L["raw_site"] = k.get("website", "")
    return L


MAP = {"release": "2026-12-16.0", "found": True, "status": "open", "conf": .92, "site": "", "same_phone": True}
NONE = {"map": MAP, "look": {"d": "2026-12-26", "url": "", "how": "", "tried": 3}}
OLD = b"<html><title>Example Plumbing Co</title><body><font>Example Plumbing Co 301-555-0101 " + b"we fix pipes and drains " * 20 + b"&copy; 2014</body></html>"
NEW = b"<!doctype html><title>Example Plumbing Co</title><meta name=viewport content=x><meta name=description content=y><h1>Hi</h1><a href='tel:3015550101'>call</a><script type='application/ld+json'></script>" + b"words here now " * 30


def site(body=NEW, final="https://exampleplumbing.com/", dns=True, err=None, robots=True):
    def get(u):
        if err:
            raise err
        return final, 200, body, .4
    return LC.check_site(lead(), "https://exampleplumbing.com/", DAY, get, lambda u: robots, lambda h: dns)


def part_look():
    f = site(dns=False)
    check("1. dead needs proof: no such name in public DNS = dead", f["up"] is False and f["how"] == "no such address", f)
    he = lambda c: urllib.error.HTTPError("u", c, "x", {}, io.BytesIO())  # noqa: E731
    check("2. 404 = dead; 403, 429, 502, a timeout and a robots rule = could not tell, never 'down'", site(err=he(404))["up"] is False and all(
        site(err=he(c))["up"] is None for c in (403, 429, 500, 502, 503)) and site(err=TimeoutError())["up"] is None and site(robots=False)["up"] is None)
    e = ssl.SSLCertVerificationError(1, "x")
    e.verify_message = "certificate has expired"
    check("3. an expired certificate is its own fact", site(err=urllib.error.URLError(e)).get("cert") == "expired")
    check("4. a parked page is not a site", site(b"<title>x</title>This domain is parked")["up"] is False)
    ap = "https://www.exampleplumbing.com/"
    f = LC.check_site(lead(), ap, DAY, lambda u: (u, 200, NEW, .2), lambda u: True, lambda h: not h.startswith("www."))
    check("4b. www.x.com does not exist but x.com works = up, never 'gone' (12-26: a tax office would have been told its site is dead)", f["up"] is True, f)

    def half(u):
        if u.startswith("https://ex"):
            return u, 200, NEW, .2
        raise urllib.error.HTTPError("u", 404, "x", {}, io.BytesIO())
    check("4c. 404 on one spelling while another opens = not dead", LC.check_site(lead(), ap, DAY, half, lambda u: True, lambda h: True)["up"] is None and LC.proven_dead(ap, half, lambda h: True) == "")
    wall = b'<html><head><meta http-equiv="refresh" content="0;/.well-known/sgcaptcha/?r=%2F"></head></html>'
    check("4d. a robot test (12-26: 169 bytes scored as a dentist's 'home page with no title') is never judged", site(wall)["up"] is None and LC.is_wall(202, NEW) and not LC.is_wall(200, NEW), site(wall))
    g = LC.check_site(lead(), "http://exampleplumbing.com/", DAY, lambda u: (u, 200, NEW, .2), lambda u: True, lambda h: True)
    check("4e. 'no padlock' is said only when https does not work either", g["https"] is True, g)
    from agency import redesign_score as RS
    x = {"url": ap}
    check("4f. the site scorer follows the same rules", RS.check_one(x, 2026, lambda u: ("u", 200, wall, .1), lambda h: True).get("unclear") and not RS.check_one(x, 2026, half, lambda h: True).get("down")
          and RS.check_one(x, 2026, lambda u: half("http:"), lambda h: False).get("down"))
    check("5. a page with neither their name nor their phone is not judged", T.judge(lead(), {"site": {**site(NEW.replace(b"Example Plumbing Co", b"Other").replace(b"3015550101", b""), final="https://other.com/"), "url": "https://other.com/"}}, 2026)["kind"] == "unknown")
    check("6. nothing personal is kept: only flags, numbers and the address", set(map(type, site(OLD).values())) <= {bool, int, float, str, type(None)} and "555" not in json.dumps(site(OLD)), site(OLD))
    L = lead(3, "Example Plumbing Co")
    g = LC._guess_only(L, ["exampleplumbing.com"], DAY, lambda u: ("https://exampleplumbing.com/", 200, NEW.replace(b"3015550101", b"301-555-0103"), .2), lambda u: True)
    m = []
    LC._guess_only(L, ["exampleplumbing.com"], DAY, lambda u: ("https://exampleplumbing.com/", 200, NEW.replace(b"3015550101", b"2125550199"), .2), lambda u: True, m)
    check("7. a guessed address counts only with THEIR phone on it; the same name with another phone = 'look yourself'", g and "phone" in g["how"] and m == ["exampleplumbing.com"], (g, m))
    N = lambda n: LC.likely_names(lead(3, n))  # noqa: E731
    check("7b. the short address owners like is tried too (12-26: a plumber with njmyers.com was ranked 'no website')", "njmyers.com" in N("N J Myers & Son Inc") and "rolyn.com" in N("Rolyn Contractor LLC") and "bethesda.com" not in N("Bethesda Refrigeration Services"), N("N J Myers & Son Inc"))

    def shut(u):
        raise urllib.error.HTTPError(u, 451, "x", {}, io.BytesIO())
    m = []
    LC._guess_only(L, ["exampleplumbing.com"], DAY, shut, lambda u: True, m)
    LC._guess_only(L, ["exampleplumbing.com"], DAY, lambda u: (u, 202, wall, .1), lambda u: True, m)
    check("7c. an address with their name that will not show itself = 'may have a site', never 'no website'", m == ["exampleplumbing.com"] * 2, m)
    m = []

    def slow(u):
        raise urllib.error.URLError(TimeoutError())
    LC._guess_only(L, ["exampleplumbing.com"], DAY, slow, lambda u: True, m)
    check("7d. an address that exists but times out = 'may have a site'", m == ["exampleplumbing.com"], m)
    check("8. 'maybe' is never ranked as 'no website'", T.judge(L, {"map": MAP, "look": {"d": "2026-12-26", "maybe": "exampleplumbing.com", "tried": 2}}, 2026)["kind"] == "maybe")


def part_rank():
    t = lambda cat, name="X": LC.trade_of({"category": cat, "name": name})[1]  # noqa: E731
    check("9. the trade comes from the map's own type: a barber on Main Street is not landscaping, a cafe called Provisions is not an eye doctor, software is not a trade",
          t("hairdresser", "Main Street Barber") == "beauty" and t("cafe", "Provisions") == "restaurant / food" and t("software development") == "" and t("automotive repair", "Southlawn Auto") == "auto" and t("contractor", "Beltway Roofing") == "roofing", [t("hairdresser", "Main Street Barber"), t("cafe", "Provisions")])
    from tools import lead_value as V
    check("10. tools/lead_value.py: 'street' is not 'tree', 'provisions' is not 'vision'", V.trade({"name": "Court Street Property"})[1] != "landscaping" and V.trade({"name": "Provisions"})[1] != "health (medical-adjacent)"
          and V.trade({"name": "Alexander Tree Experts"})[1] == "landscaping", V.trade({"name": "Court Street Property"}))
    W, D = lead(2, "Weak Plumbing LLC", website="https://weakplumbing.com"), lead(1)
    ev = {"checked": "2026-12-26", "release": "2026-12-16.0", "leads": {"x1": NONE, "x2": {"map": MAP, "site": {**site(OLD, "http://weakplumbing.com/"), "url": "https://weakplumbing.com/", "theirs": True}}, "x4": {"map": MAP, "site": site()},
                                                                            "x5": {"map": MAP, "site": {"d": "2026-12-26", "url": "https://deadplumbing.com/", "up": False, "how": "no such address"}}}}
    G, X = lead(4, "Good Plumbing LLC", website="https://exampleplumbing.com"), lead(5, "Dead Plumbing LLC", website="https://deadplumbing.com")
    doc, chk = T.build([D, W, G, X], ev, DAY, NOBODY)
    o = [(r["name"], r["kind"]) for r in doc["leads"]]
    check("11. proven dead first, then the dated site, then no website; a working site is left out and counted", o == [("Dead Plumbing LLC", "dead"), ("Weak Plumbing LLC", "weak"), ("Example Plumbing Co", "none")] and doc["left_out"].get("their site works") == 1, (o, doc["left_out"]))
    check("12. the points add up, every fact has a date and a source, no phone / email / street in the file", T.problems(doc) == [] and all(f["d"] and f["s"] for r in doc["leads"] for f in r["facts"]), T.problems(doc))
    for nm, bl in {"id": {"ids": {"x5"}}, "phone": {"phones": {X["phone10"]}}, "name": {"names": {"dead plumbing llc"}}, "web address": {"domains": {"deadplumbing.com"}},
                   "National Do Not Call copy": {"registry": {"date": "2026-12-20", "numbers": {"301": {X["phone10"]}}}}}.items():
        d2, _ = T.build([D, W, G, X], ev, DAY, {**NOBODY, **bl})
        check(f"13. do-not-contact by {nm}: the best lead of all is gone from the list", "Dead Plumbing LLC" not in [r["name"] for r in d2["leads"]] and d2["left_out"].get("do not contact") == 1, d2["left_out"])
    d3, _ = T.build([D, X], ev, DAY, NOBODY, {"leads": {"x5": {"stage": "dnc"}}})
    check("13b. ... and by the bot's own pipeline mark", [r["id"] for r in d3["leads"]] == ["x1"])
    P = T.may_be_a_person
    check("14. a listing that may carry a person's own name stays off; a trade name stays on", all(P(n) for n in ("Donald B Smith", "Heather Nguyen, Dds", "Sam Poole Heating & Cooling", "Law Office of Jane Doe", "A-Bcd S. Sample", "J. Lee Sample, M.d., P.a.", "J F Sample & Associates Pa")) and not any(
        P(n) for n in ("Crenshaw's Auto Repair", "Ricketts Electric", "Frederick Family Dentistry", "Dave's Garage")), [n for n in ("Crenshaw's Auto Repair", "Ricketts Electric", "Frederick Family Dentistry", "Dave's Garage") if P(n)])
    many = [lead(i, f"Pipe {chr(65 + i // 26)}{chr(65 + i % 26)}works Plumbing") for i in range(10, 60)]
    d4, _ = T.build(many, {**ev, "leads": {L["id"]: NONE for L in many}}, DAY, NOBODY)
    check("15. at most 20 of one trade", len(d4["leads"]) == 20 and d4["held_by_cap"] == 30, (len(d4["leads"]), d4["held_by_cap"]))


def part_files():
    d = json.load(open(T.OUT, encoding="utf-8"))
    check("16. the committed list: 100 businesses, no contact details, no person's name, all points add up, all facts dated", len(d["leads"]) == 100 and T.problems(d) == [], (len(d["leads"]), T.problems(d)[:3]))
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, "leads"))
        json.dump({"leads": [{"id": "a", "name": "A", "web": {"verdict": "none"}, "why": ["no website on the map", "a phone to call"]}, {"id": "b", "name": "B", "web": {"verdict": "none"}}]}, open(os.path.join(t, "leads", "leads.json"), "w"))
        json.dump({"kind": "leads-checked", "sites": {"a": {"url": "a-plumbing.com", "d": "2026-12-26"}, "b": {"url": "javascript:x", "d": "2026-12-26"}}}, open(os.path.join(t, "leads", "checked.json"), "w"))
        r = {x["id"]: x for x in leadsfile.load(t)}
        check("17. a listing with a site after all says so to every script, call list and email tool; junk is ignored", r["a"]["web"]["verdict"] == "has_site" and not any("no website" in w for w in r["a"]["why"]) and r["b"]["web"]["verdict"] == "none", r)
    # 12-26: a second look (tools/hubs/localmap_lookup.py) found working sites for hundreds of 'no website' / 'site down' listings that were still on the call lists
    F = {"found": ["a"], "back_up": ["b"], "checked": "2026-12-26", "down_checked": "2026-12-26"}
    rows = [{"id": "a", "phone": "3015550101", "web": {"verdict": "none"}}, {"id": "b", "phone": "3015550102", "web": {"verdict": "site_down", "url": "http://www.b-shop.com/x"}},
            {"id": "c", "phone": "(301) 555-0101", "web": {"verdict": "none"}}, {"id": "d", "phone": "3015550109", "web": {"verdict": "none"}}]
    s = leadsfile.second_look(rows, F)
    check("18. the second look: a found site, a site that is back, and a second listing with the same phone all count; nobody else", set(s) == {"a", "b", "c"} and s["b"]["url"] == "b-shop.com" and all(v["d"] and v["how"] for v in s.values()), s)
    m = T.merge_sites({"v": 1, "sites": {}}, {"sites": {"a": {"url": "a.com", "d": "2026-12-01", "how": "x"}, "z": {"url": "z.com", "d": "2026-12-01", "how": "x"}}}, s)
    check("19. a rebuild never forgets a site once seen, and keeps its address", set(m["sites"]) == {"a", "b", "c", "z"} and m["sites"]["a"]["url"] == "a.com", m["sites"])
    L = lead(7, "Second Look Plumbing LLC")
    EV = {"checked": "2026-12-26", "release": "2026-12-16.0", "leads": {L["id"]: NONE}}
    check("20. the top 100 leaves out a business another look found a site for", len(T.build([L], EV, DAY, NOBODY)[0]["leads"]) == 1 and T.build([L], EV, DAY, NOBODY, online={L["id"]})[0]["leads"] == [])
    fresh, on = set(leadsfile.second_look(leadsfile.every_row())), leadsfile.has_site()
    check("21. every business of the second look is in checked.json", fresh and fresh <= on, len(fresh - on))
    for f in ("agency/leads/top100.json", "agency/portal/calllist.json", "agency/portal/first100.json", "agency/portal/next500.json", "jarvis/bizpack/calllist.json"):
        doc = json.load(open(os.path.join(ROOT, "tools", "web_public", *f.split("/")), encoding="utf-8"))
        n = doc.get("count", doc.get("n", len(doc["leads"])))
        check(f"22. {f}: nobody with a working site is on it, and its count is right", not on & {r["id"] for r in doc["leads"]} and n == len(doc["leads"]), (len(on & {r["id"] for r in doc["leads"]}), n, len(doc["leads"])))
    check("23. both copies of checked.json are the same", open(T.CHECKED, "rb").read() == open(T.PORTAL, "rb").read())
    out = subprocess.run(["node", os.path.join(ROOT, "tests", "w26_a_leads_core.mjs"), os.path.join(ROOT, "tools", "web_public")], capture_output=True, text=True, timeout=50)
    try:
        for n, c, i in json.loads(out.stdout.strip().splitlines()[-1]):
            check("page: " + n, c, i)
    except Exception:  # noqa: BLE001
        check("the node part ran", False, out.stderr[-600:])


if __name__ == "__main__":
    part_look()
    part_rank()
    part_files()
    print(f"{sum(RES)}/{len(RES)} passed")
    sys.exit(0 if all(RES) else 1)
