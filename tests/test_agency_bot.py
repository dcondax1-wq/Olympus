"""AGENCY BOT (agency/bot.py, night-1217-agency): the nightly lead -> site check -> score -> draft -> pipeline run.

    python -X utf8 -m tests.test_agency_bot          (about 10 s; no network: fake pages, fixture leads in a temp folder)

a. the pieces: one lead shape from every source, dedupe, the do-not-contact skip, the website facts, the polite check (down / up /
   could not tell), the "no website" double-check (phone must match), the score and package, the drafts (owner voice, slop test,
   CAN-SPAM lines, NOT READY until the sender is real), the pipeline moves (the bot only drafts), next steps, the first-$ steps
b. a whole run offline on fixture leads: the public file has no phone / email / street / draft text, the private side has them,
   a second run keeps the pipeline, mark / import / dnc work, a new do-not-contact pulls a waiting draft
c. safety: no send / post / SMS / payment code, GET only, the private folder is git-ignored and outside the published site, the
   committed public file (if any) passes the same privacy check and the site's publish filter
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from agency import bot as B  # noqa: E402
from agency import focus as F  # noqa: E402

F.FILE = os.path.join(ROOT, "agency", "no-focus-here.json")      # this suite is the machine with every trade; the focus has its own: test_agency_focus

check = AK.check
TODAY = dt.date(2026, 12, 17)


def raw(i, name, phone="(301) 555-0100", lat=39.41, lon=-77.41, **kw):
    r = {"id": i, "name": name, "niche": kw.pop("niche", "contractor"), "category": kw.pop("category", "roofing contractor"),
         "town": kw.pop("town", "Frederick"), "state": "MD", "phone": phone, "email": kw.pop("email", ""),
         "street": kw.pop("street", "100 Market Street"), "zip": "21701", "lat": lat, "lon": lon, "hours": kw.pop("hours", "Mo-Fr 08:00-17:00"),
         "web": kw.pop("web", {"verdict": "none"})}
    r.update(kw)
    return r


def lead(*a, **kw):
    return B.norm_lead(raw(*a, **kw), "test")


class Resp:
    def __init__(self, url, status, body):
        self.url, self.status, self.body = url, status, body


def fake_get(pages):
    """pages: {url: (status, html) | Exception}"""
    def get(u, timeout=10.0):
        v = pages.get(u)
        if v is None:
            raise urllib.error.URLError(OSError(-2, "Name or service not known"))
        if isinstance(v, Exception):
            raise v
        st, body = v
        if st >= 400:
            raise urllib.error.HTTPError(u, st, "x", {}, None)
        return u, st, body.encode(), 0.4
    return get


GOOD = ("<html><head><meta name='viewport' content='width=device-width'><title>Smith Roofing | Frederick MD</title>"
        "<meta name='description' content='Roof repair and replacement in Frederick, Maryland since 1990.'></head>"
        "<body><h1>Smith Roofing</h1><a href='tel:+13015550100'>Call (301) 555-0100</a> &copy; 2026</body></html>")
WEAK = "<html><head></head><body><p>Welcome</p><p>Copyright 2015</p></body></html>"


# ------------------------------------------------------------------------------------------------ a. the pieces
def pieces():
    t = B.norm_lead(raw("osm-n1", "Smith Roofing", email="info@smithroofing.example", web={"verdict": "has_site", "url": "https://smithroofing.com"}), "towns")
    check("a. one shape: phone digits, a real email kept, an own website kept", t["phone10"] == "3015550100" and t["phone"] == "(301) 555-0100"
          and t["email"] == "info@smithroofing.example" and t["website"] == "https://smithroofing.com" and t["verdict"] == "has_site", t)
    fb = B.norm_lead(raw("osm-n2", "Joe's Pizza", website="https://facebook.com/joes", web={"verdict": "has_site"}), "towns")
    bad = B.norm_lead(raw("osm-n3", "X", email="not an email"), "towns")
    check("a. a Facebook page is not a website (verdict none); a junk email is dropped; junk rows are refused",
          fb["verdict"] == "none" and fb["website"] == "" and bad["email"] == "" and B.norm_lead({"id": "", "name": "x"}, "t") is None
          and B.norm_lead("junk", "t") is None, (fb, bad))

    rows = [lead("a1", "Smith Roofing"), lead("a2", "Smith Roofing LLC", phone="(301) 555-0199", lat=39.4105, lon=-77.4102),
            lead("a3", "Smith Roofing", phone="(240) 555-0123", lat=39.65, lon=-77.72),
            lead("a4", "Bay Plumbing", phone="(301) 555-0100", lat=39.30, lon=-77.30),
            lead("a5", "Ace HVAC", phone="(301) 555-0300", web={"verdict": "has_site", "url": "https://acehvac.com"}),
            lead("a6", "Ace Heating and Air", phone="(301) 555-0301", lat=39.2, lon=-77.2, web={"verdict": "none"}, website="https://www.acehvac.com/contact")]
    out, merged = B.dedupe(rows)
    names = sorted(L["name"] for L in out)
    check("a. dedupe: same phone -> one; same name within 150 m -> one; same name 25 km away -> two; same own website -> one",
          merged == 3 and len(out) == 3 and names.count("Smith Roofing") == 2, (merged, names))
    ace = next(L for L in out if "acehvac.com" in L["website"])
    check("a. dedupe keeps the website verdict and every source id (also)", ace["verdict"] == "has_site" and ace.get("also"), ace)

    blocks = {"ids": {"x9"}, "phones": {"3015550777"}, "names": {"blocked name"}, "domains": {"blocked.com"}, "registry": None}
    st = {"leads": {"x8": {"stage": "dnc"}}}
    reasons = [B.excluded(L, blocks, st) for L in (
        lead("x1", "Starbucks"), lead("x9", "Ok Name"), lead("x2", "Other", phone="301-555-0777"), lead("x3", "Blocked Name"),
        lead("x4", "Site Co", web={"verdict": "has_site", "url": "https://blocked.com"}), lead("x5", "No Contact", phone=""),
        lead("x8", "Was Dnc"), lead("x6", "Fine Roofing"))]
    check("a. never contacted: chains, the do-not-contact lists (id / phone / name / website), no phone and no email, your dnc",
          reasons == ["chain", "do not contact", "do not contact", "do not contact", "do not contact", "no way to reach them", "do not contact", ""], reasons)
    reg = {**blocks, "registry": {"date": "2026-12-01", "numbers": {"301": {"3015550100"}}}}
    check("a. a number on the downloaded Do Not Call registry is never listed", B.excluded(lead("r1", "Fine Co"), reg, {}) == "do not contact")

    good = B.site_facts("https://smithroofing.com/", 200, GOOD.encode(), 0.5, 2026)
    weak = B.site_facts("http://old.example/", 200, WEAK.encode(), 3.1, 2026)
    check("a. site facts: a good page needs little; an old page lists plain issues (phones, secure, slow, copyright, title, Google)",
          good["need"] <= 1 and good["viewport"] and weak["need"] >= 8 and any("phones" in i for i in weak["issues"])
          and any("Not secure" in i for i in weak["issues"]) and any("slow" in i for i in weak["issues"]) and any("2015" in i for i in weak["issues"])
          and "no page title for Google" in weak["issues"], (good, weak))

    ok_robots = lambda u: True  # noqa: E731
    cases = {
        "dns": B.check_site("https://gone.example", TODAY, get=fake_get({}), robots=ok_robots),
        "403": B.check_site("https://shy.example", TODAY, get=fake_get({"https://shy.example/": (403, "")}), robots=ok_robots),
        "404": B.check_site("https://broken.example", TODAY, get=fake_get({"https://broken.example/": (404, "")}), robots=ok_robots),
        "timeout": B.check_site("https://slow.example", TODAY, get=fake_get({"https://slow.example/": TimeoutError("t")}), robots=ok_robots),
        "robots": B.check_site("https://private.example", TODAY, get=fake_get({"https://private.example/": (200, GOOD)}), robots=lambda u: False),
        "parked": B.check_site("https://parked.example", TODAY, get=fake_get({"https://parked.example/": (200, "<h1>This domain is for sale</h1>")}), robots=ok_robots),
        "up": B.check_site("https://smithroofing.com/contact", TODAY, get=fake_get({"https://smithroofing.com/": (200, GOOD)}), robots=ok_robots),
    }
    check("a. the polite check: gone address / error page / parked = down; a site that turns tools away = up; a timeout or a robots.txt 'no' = "
          "could not tell (never claimed as down); it only opens the home page",
          cases["dns"]["up"] is False and cases["404"]["up"] is False and cases["parked"]["up"] is False and cases["403"]["up"] is True
          and cases["timeout"]["up"] is None and cases["robots"]["up"] is None and cases["up"]["up"] is True and cases["up"]["url"].endswith("/contact"),
          {k: (v.get("up"), v.get("why")) for k, v in cases.items()})

    L = lead("g1", "Smith Roofing", phone="(301) 555-0100")
    found = B.verify_guess(L, TODAY, get=fake_get({"https://smithroofing.com/": (200, GOOD)}), robots=ok_robots)
    other = B.verify_guess(lead("g2", "Smith Roofing", phone="(410) 555-0999", town="Salisbury"), TODAY,
                           get=fake_get({"https://smithroofing.com/": (200, GOOD)}), robots=ok_robots)
    none = B.verify_guess(lead("g3", "Nobody Plumbing"), TODAY, get=fake_get({}), robots=ok_robots)
    check("a. 'no website' double-check: a guessed .com counts only when it shows THEIR phone (or name + town); a same-name business elsewhere does not",
          found["url"] == "https://smithroofing.com/" and "phone" in found["how"] and other["url"] == "" and none["url"] == "", (found, other, none))
    check("a. the guesses: whole name, with 'and', a short front part; initials kept, never a bare one-word guess",
          B.guess_domains("A & K Heating & Air Conditioning") == ["akheatingairconditioning.com", "aandkheatingandairconditioning.com", "akheating.com"]
          and B.guess_domains("Smith Plumbing") == ["smithplumbing.com"], B.guess_domains("A & K Heating & Air Conditioning"))

    roof = lead("s1", "Peak Roofing")
    food = lead("s2", "Main Diner", niche="food", category="restaurant")
    weakL = lead("s3", "Old Roofing", web={"verdict": "has_site", "url": "https://oldroof.example"})
    B.apply_check(weakL, {"up": True, "need": 8, "issues": ["not built for phones (no mobile layout)"], "checked": "2026-12-17"})
    okL = lead("s4", "Fine Roofing", web={"verdict": "has_site", "url": "https://fineroof.example"})
    B.apply_check(okL, {"up": True, "need": 0, "issues": [], "checked": "2026-12-17"})
    sc = {x["id"]: B.score(x)[0] for x in (roof, food, weakL, okL)}
    check("a. score: a no-website roofer beats a no-website diner; no website > a weak site > a fine site", sc["s1"] > sc["s2"] and sc["s1"] > sc["s3"] > sc["s4"], sc)
    bk = B.book()
    okL["site"] = B.need_of(okL)[1]
    roof["site"] = "none"
    p1, p2 = B.package_for(roof, bk), B.package_for(okL, bk)
    pb = json.load(open(os.path.join(ROOT, "agency", "pricebook.json"), encoding="utf-8"))["packages"]
    st_, ce = next(p for p in pb if p["id"] == "starter"), next(p for p in pb if p["id"] == "callengine")
    check("a. package from agency/pricebook.json: no site -> Starter site, a working site -> Call engine; first year = setup + 12 months",
          (p1["id"], p1["setup"], p1["monthly"]) == ("starter", st_["setup"], st_["monthly"]) and (p2["id"], p2["setup"], p2["monthly"]) == ("callengine", ce["setup"], ce["monthly"])
          and p1["first_year"] == st_["setup"] + 12 * st_["monthly"], (p1, p2))
    mk = lambda i, site, sc: {"id": i, "site": site, "score": sc, "miles": 5.0}  # noqa: E731
    pool = [mk(f"n{i}", "none", 150 - i) for i in range(10)] + [mk(f"d{i}", "down", 120 - i) for i in range(5)] + \
           [mk("w1", "weak", 119), mk("o1", "ok", 149), mk("u1", "unknown", 148), mk("n0x", "none", 151)]
    picked = B.pick_daily(sorted(pool, key=B.rank_key), {"leads": {"n0x": {"stage": "lost"}}}, 10)
    sites = [x["site"] for x in picked]
    check("a. tonight's 10: mostly 'no website', 3 of 10 for a confirmed broken / weak site (the other pitch); never a fine site, an unchecked one "
          "or one already in the pipeline", len(picked) == 10 and sites.count("down") + sites.count("weak") == 3 and sites.count("none") == 7
          and not {"o1", "u1", "n0x"} & {x["id"] for x in picked}, [x["id"] for x in picked])
    a, b = dict(roof, score=100, miles=3.0, id="zzz"), dict(roof, score=100, miles=9.0, id="aaa")
    check("a. ties go to the closer business, never to the alphabet", sorted([b, a], key=B.rank_key)[0]["id"] == "zzz")


def drafts():
    cfg_blank = {"agency": {"name": "YOUR AGENCY", "your_name": "YOUR NAME", "phone": "(555) 555-0100", "email": "you@example.com",
                            "postal_address": "YOUR STREET ADDRESS"}, "_placeholders": ["agency.name", "agency.your_name", "agency.email", "agency.postal_address"]}
    cfg_real = {"agency": {"name": "Harbor Web Co", "your_name": "Sam Lee", "phone": "(301) 555-0142", "email": "sam@harborweb.example",
                           "postal_address": "1 Main St, Frederick, MD 21701"}, "_placeholders": []}
    bk = B.book()
    none = lead("d1", "Peak Roofing", email="office@peakroofing.example")
    none.update(site="none", miles=4.0)
    down = lead("d2", "Valley Plumbing", web={"verdict": "site_down", "url": "https://valleyplumbing.example"})
    B.apply_check(down, {"up": False, "why": "the address no longer points to a website", "checked": "2026-12-16"})
    down.update(site="down", miles=30.0)
    unk = lead("d3", "Hill HVAC", web={"verdict": "unknown", "url": "https://hillhvac.example"})
    unk.update(site="unknown")
    d1, d2, d3 = (B.draft_for(x, cfg_blank, bk, TODAY) for x in (none, down, unk))
    r1 = B.draft_for(none, cfg_real, bk, TODAY)
    m1 = d1["messages"][0]["body"]
    check("a. drafts: email when the business lists one, else a call; 3 messages (day 0, 4, 10) + a call opener + a voicemail",
          d1["channel"] == "email" and d2["channel"] == "call" and [m["day"] for m in d1["messages"]] == [0, 4, 10]
          and d1["call"]["opener"] and d1["call"]["voicemail"], (d1["channel"], d2["channel"]))
    check("a. message 1 is short (<= 120 words), one real fact about THEIR business, a small ask, no price; the price comes in message 2",
          d1["words_m1"] <= 120 and "couldn't find a website" in m1 and "free sample homepage" in m1 and "$" not in m1.split("--")[0]
          and "$1,500" in d1["messages"][1]["body"], m1)
    check("a. a site that is down says so with the check date; a site we could not check never says 'down'",
          "didn't load" in d2["messages"][0]["body"] and "December 16" in d2["messages"][0]["body"]
          and "didn't load" not in d3["messages"][0]["body"] and "couldn't find" not in d3["messages"][0]["body"], (d2["messages"][0]["body"], d3["messages"][0]["body"]))
    allt = " ".join(m["body"] for d in (d1, d2, d3, r1) for m in d["messages"]) + " ".join(d["call"]["opener"] + d["call"]["voicemail"] for d in (d1, d2, d3, r1))
    check("a. the slop test passes on every draft (no flattery, no 'hope this finds you', no exclamation marks, no em dashes)",
          not B.slop_problems(allt), B.slop_problems(allt))
    check("a. the slop test itself catches the usual machine lines", B.slop_problems("I hope this finds you well! Let's elevate your online presence")
          == ["hope this finds you", "elevate", "online presence", "!"], B.slop_problems("I hope this finds you well! Let's elevate your online presence"))
    check("a. every email carries the sender's postal address and an opt-out (CAN-SPAM), and is NOT READY while the settings are placeholders",
          all("Reply \"no\" and I won't email you again." in m["body"] and "[your postal address]" in m["body"] for m in d1["messages"])
          and not d1["ready_to_send"] and "CAN-SPAM" in d1["not_ready_why"][0], d1["not_ready_why"])
    check("a. with a real sender the draft is ready and signed with the first name only", r1["ready_to_send"] and "Thanks,\nSam\nHarbor Web Co" in r1["messages"][0]["body"]
          and "1 Main St, Frederick, MD 21701" in r1["messages"][0]["body"], r1["not_ready_why"])
    check("a. 'I'm local here' only within 25 miles; every draft says to Google the name before sending",
          "I'm local here" in d1["call"]["opener"] and "I'm local here" not in d2["call"]["opener"]
          and all("Google" in d["before_you_send"][0] for d in (d1, d2, d3)), (d1["call"]["opener"], d2["call"]["opener"]))


def pipeline_moves():
    st = B.new_state()
    ok1 = B.move(st, "L1", "new", "bot")[0] and B.move(st, "L1", "drafted", "bot")[0]
    bad = [B.move(st, "L1", s, "bot")[0] for s in ("approved", "sent", "replied", "call", "won", "lost", "skipped")]
    check("a. the bot only adds and drafts a lead: it can never approve, send, reply, book, win or lose one", ok1 and not any(bad), bad)
    path = ["approved", "sent", "replied", "call", "won"]
    okp = [B.move(st, "L1", s, "owner")[0] for s in path]
    check("a. the owner's path drafted -> approved -> sent -> replied -> call -> won works; won is final", all(okp) and not B.move(st, "L1", "lost", "owner")[0]
          and st["leads"]["L1"]["stage"] == "won", okp)
    B.move(st, "L2", "new", "bot")
    B.move(st, "L2", "drafted", "bot")
    check("a. a skip from a draft and a jump to 'won' are refused / allowed correctly; dnc is final; the bot may pull any open lead to dnc",
          not B.move(st, "L2", "won", "owner")[0] and B.move(st, "L2", "dnc", "bot")[0] and not B.move(st, "L2", "drafted", "owner")[0]
          and B.move(st, "L3", "approved", "owner")[0] is True)
    e = {"stage": "sent", "sent": "2026-12-12T15:00:00Z"}
    check("a. next steps: a draft -> approve or skip; sent 5 days ago -> follow-up 1 today; 11 days -> the close-out; a call -> the offer + deposit",
          "Approve" in B.next_step({"stage": "drafted"}, None, TODAY) and "follow-up 1" in B.next_step(e, None, TODAY)
          and "close-out" in B.next_step({**e, "sent": "2026-12-06"}, None, TODAY)
          and "$750 deposit" in B.next_step({"stage": "call"}, {"package": {"name": "Starter site", "setup": 1500, "monthly": 79}}, TODAY))
    me = {"ready": False}
    steps = B.first_dollar({"drafted": 4}, me, B.book(), 4, 10)
    check("a. the steps to the first $: settings first (not ready), then approve, send, reply, call, the 50% deposit",
          [s["id"] for s in steps] == ["settings", "approve", "send", "reply", "call", "deposit"] and steps[0].get("now") and "$750" in steps[-1]["text"], steps)
    check("a. a listing that is only a person's name is shown publicly as its trade and town (an owner's name never goes public); "
          "a trade name that contains a name stays",
          B.person_like("Peters Diana") and B.person_like("Nicklas R Rogers") and not B.person_like("Sam Poole Heating & Cooling")
          and not B.person_like("Robert C Example Associates") and not B.person_like("Whitcombley Roofing")
          and B.public_name({"name": "Peters Diana", "trade": "HVAC", "town": "Frederick"}) == "An HVAC company in Frederick (name on your private sheet)"
          and B.public_name({"name": "Whitcombley Roofing", "trade": "roofing", "town": "Frederick"}) == "Whitcombley Roofing")
    check("a. the public check catches a phone, an email and a street address; a clean doc passes",
          {k for _, k in B.public_problems({"a": "call (301) 555-0100", "b": ["x@y.com"], "c": {"d": "100 Market Street"}})} == {"phone", "email", "street address"}
          and B.public_problems({"a": "Smith Roofing", "b": 3, "c": ["Frederick", "2026-12-17T03:00:00Z", "$1,500 + $79/mo"]}) == [])


# ------------------------------------------------------------------------------------------------ b. a whole run, offline
def fixture_world(tmp):
    web = os.path.join(tmp, "web")
    os.makedirs(os.path.join(web, "leads", "towns"))
    towns = [raw(f"osm-n{i}", f"Test Roofing {i}", phone=f"(301) 555-{1000 + i:04d}", lat=39.41 + i * 0.002, lon=-77.41,
                 email=("owner%d@testroofing.example" % i) if i % 3 == 0 else "") for i in range(40)]
    towns += [raw("osm-n900", "Corner Diner", phone="(301) 555-0900", niche="food", category="restaurant"),
              raw("osm-n903", "Peters Diana", phone="(301) 555-0903", lat=39.4101, lon=-77.4101, category="roofing contractor",
                  email="pd@petersroof.example"),
              raw("osm-n901", "Starbucks", phone="(301) 555-0901"),
              raw("osm-n902", "Dead Site Plumbing", phone="(301) 555-0902", category="plumber",
                  web={"verdict": "site_down", "url": "https://deadsiteplumbing.example", "checked": "2026-11-22"})]
    json.dump({"v": 1, "fetched": "2026-11-21T00:00:00Z", "leads": [], "files": ["towns/frederick.json"]}, open(os.path.join(web, "leads", "leads.json"), "w"))
    json.dump({"v": 1, "town": "Frederick", "leads": towns}, open(os.path.join(web, "leads", "towns", "frederick.json"), "w"))
    counties = os.path.join(tmp, "counties")
    os.makedirs(counties)
    json.dump({"v": 1, "built": "2026-11-22", "leads": [raw("ovt-1", "Test Roofing 1", phone="(301) 555-1001", lat=39.412, lon=-77.41),
                                                       raw("ovt-far", "Far Away Roofing", phone="(410) 555-0000", lat=38.0, lon=-75.0)]},
              open(os.path.join(counties, "x-county.json"), "w"))
    return web, counties


def run_bot(argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = B.main(argv)
    return code, buf.getvalue()


def whole_run():
    with tempfile.TemporaryDirectory(prefix="agency-bot-") as tmp:
        web, counties = fixture_world(tmp)
        old = (B.TOWNS_TOP, B.COUNTIES_DIR, B.SITE_SCORES)
        B.TOWNS_TOP, B.COUNTIES_DIR, B.SITE_SCORES = web, counties, os.path.join(tmp, "none.json")
        priv, pub, sup = os.path.join(tmp, "private"), os.path.join(tmp, "public", "agency_bot.json"), os.path.join(tmp, "suppress.txt")
        base = ["--private-dir", priv, "--suppress", sup]
        try:
            code, out = run_bot(["run", "--no-network", "--sources", "towns,counties", "--public-out", pub, "--today", "2026-12-17", "--daily", "10"] + base)
            doc = json.load(open(pub, encoding="utf-8"))
            state = json.load(open(os.path.join(priv, "state.json"), encoding="utf-8"))
            dr = json.load(open(os.path.join(priv, "drafts.json"), encoding="utf-8"))
            sheet = open(os.path.join(priv, "today.html"), encoding="utf-8").read()
            check("b. the run: exit 0; 44 + 2 rows -> one row per business (the county copy of 'Test Roofing 1' folded in, the far one outside the area)",
                  code == 0 and doc["pool"]["found"] == 45 and doc["pool"]["businesses"] == 44 and doc["pool"]["duplicates"] == 1, (code, doc["pool"], out[-400:]))
            check("b. the chain is skipped; 10 leads drafted tonight (the daily cap); the pipeline counts add up",
                  doc["pool"]["excluded"].get("chain") == 1 and len(dr["drafts"]) == 10
                  and sum(s["n"] for s in doc["pipeline"]["stages"]) == len(state["leads"]) == 10
                  and next(s for s in doc["pipeline"]["stages"] if s["id"] == "drafted")["n"] == 10, doc["pool"])
            check("b. an old 'site down' (25 days) is not claimed: it waits for a fresh check", all(t["site"] != "down" for t in doc["top"])
                  and doc["pool"]["site"]["down"] == 0)
            txt = json.dumps(doc)
            check("b. the PUBLIC file: no phone, no email, no street, no draft text, only the allowed fields per lead",
                  B.public_problems(doc) == [] and "555-" not in txt and "@" not in txt and "Market Street" not in txt and "Thanks," not in txt
                  and "Hi," not in txt and all(set(t) == set(B.PUBLIC_TOP_KEYS) for t in doc["top"])
                  and all(not ({"phone", "email", "street", "body", "messages"} & set(q)) for q in doc["queue"]), B.public_problems(doc)[:3])
            check("b. the person-named listing is in the pipeline but never named in the public file", "Peters Diana" not in txt
                  and any(t["id"] == "osm-n903" and "name on your private sheet" in t["name"] for t in doc["top"] + doc["queue"]),
                  [t["name"] for t in doc["top"]])
            from tools import site_privacy as SP
            raw_pub = open(pub, "rb").read()
            check("b. the site's publish filter lets the public file out (not private by name or content) and holds the private files back",
                  SP.private_file("renaissance/agency_bot.json", raw_pub) is None
                  and SP.private_file("x/state.json", open(os.path.join(priv, "state.json"), "rb").read())
                  and SP.private_file("x/drafts.json", open(os.path.join(priv, "drafts.json"), "rb").read()))
            check("b. the PRIVATE side has what the owner needs: phones, the drafts, tel: links, the 'never sends' line",
                  "tel:+13015551" in sheet and "Hi," in sheet and "Approve" in sheet.replace("approved", "Approve") and B.NEVER[:40] in sheet
                  and any(d["to_email"] for d in dr["drafts"]), sheet[:200])
            # a second night: nothing doubles, the queue grows by the daily cap, never past QUEUE_MAX
            code2, _ = run_bot(["run", "--no-network", "--sources", "towns,counties", "--public-out", pub, "--today", "2026-12-18", "--daily", "25"] + base)
            state2 = json.load(open(os.path.join(priv, "state.json"), encoding="utf-8"))
            check("b. night 2: the 10 stay drafted, 20 more join (the queue never passes 30 waiting)", code2 == 0 and len(state2["leads"]) == 30
                  and all(e["stage"] == "drafted" for e in state2["leads"].values()), len(state2["leads"]))
            code3, _ = run_bot(["run", "--no-network", "--sources", "towns,counties", "--public-out", pub, "--today", "2026-12-19", "--daily", "25"] + base)
            check("b. night 3 with 30 waiting: nothing added", code3 == 0 and len(json.load(open(os.path.join(priv, "state.json")))["leads"]) == 30)
            # the owner's moves
            lid = next(iter(state2["leads"]))
            name = state2["leads"][lid]["biz"]["name"]
            codes = [run_bot(["mark", lid, s] + base)[0] for s in ("approved", "sent", "replied", "call")]
            bad_code, bad_out = run_bot(["mark", lid, "approved"] + base)
            st3 = json.load(open(os.path.join(priv, "state.json"), encoding="utf-8"))
            check("b. mark: approved -> sent -> replied -> call works from the command line; a step backwards is refused with the allowed steps",
                  codes == [0, 0, 0, 0] and st3["leads"][lid]["stage"] == "call" and bad_code == 2 and "not a step" in bad_out, (codes, bad_out))
            ids = [i for i, e in st3["leads"].items() if e["stage"] == "drafted"][:3]
            decf = os.path.join(tmp, "decisions.json")
            json.dump({"kind": "agency-bot-decisions", "v": 1, "decisions": {ids[0]: {"s": "approve", "t": "2026-12-19T12:00:00Z"},
                                                                             ids[1]: {"s": "skip"}, "nope": {"s": "approve"}, ids[2]: {"s": "won"}}}, open(decf, "w"))
            icode, iout = run_bot(["import", decf] + base)
            st4 = json.load(open(os.path.join(priv, "state.json"), encoding="utf-8"))
            check("b. import: the Agency tab's Approve / Skip land; unknown leads and words that are not a decision are ignored",
                  icode == 0 and st4["leads"][ids[0]]["stage"] == "approved" and st4["leads"][ids[1]]["stage"] == "skipped"
                  and st4["leads"][ids[2]]["stage"] == "drafted" and "2 decisions applied" in iout, iout)
            # do not contact: by the owner (goes on the suppress list) and from a list (the bot pulls a waiting draft)
            dn = ids[2]
            dname = st4["leads"][dn]["biz"]["name"]
            run_bot(["mark", dn, "dnc"] + base)
            victim = [i for i, e in st4["leads"].items() if e["stage"] == "drafted" and i != dn][0]
            vname = st4["leads"][victim]["biz"]["name"]
            with open(sup, "a", encoding="utf-8") as fh:
                fh.write(vname + "\n")
            run_bot(["run", "--no-network", "--sources", "towns,counties", "--public-out", pub, "--today", "2026-12-20"] + base)
            st5 = json.load(open(os.path.join(priv, "state.json"), encoding="utf-8"))
            doc5 = json.load(open(pub, encoding="utf-8"))
            check("b. dnc is for good: your dnc goes on agency/suppress.txt; a name added to the list pulls its waiting draft out (bot -> dnc)",
                  dname in open(sup, encoding="utf-8").read() and st5["leads"][dn]["stage"] == "dnc" and st5["leads"][victim]["stage"] == "dnc"
                  and all(q["id"] not in (dn, victim) for q in doc5["queue"]) and all(t["id"] not in (dn, victim) for t in doc5["top"]), (st5["leads"][victim]["stage"],))
            check("b. the status command prints the pipeline", run_bot(["status"] + base)[1].startswith("Pipeline:"))
            # a fresh machine (a cloud run: no private folder) picks the pipeline up from the last public file, it does not start over
            fresh = os.path.join(tmp, "fresh-private")
            q_before = {q["id"]: q["stage"] for q in doc5["queue"]}
            code6, out6 = run_bot(["run", "--no-network", "--sources", "towns,counties", "--public-out", pub, "--today", "2026-12-21",
                                   "--private-dir", fresh, "--suppress", sup])
            st6 = json.load(open(os.path.join(fresh, "state.json"), encoding="utf-8"))
            check("b. a fresh machine continues from the last public file: the waiting drafts keep their stage, no lead is drafted twice, "
                  "the queue still never passes 30", code6 == 0 and "picked up" in out6 and all(st6["leads"].get(i, {}).get("stage") == s for i, s in q_before.items())
                  and sum(1 for e in st6["leads"].values() if e["stage"] in ("drafted", "approved")) <= 30, out6[-300:])
            doc6 = json.load(open(pub, encoding="utf-8"))
            made_before = {q["id"]: q["made"] for q in doc5["queue"]}
            check("b. a carried-over draft keeps the day it was first drafted (not the day the fresh machine rewrote it)",
                  all(q["made"] == made_before[q["id"]] for q in doc6["queue"] if q["id"] in made_before), [(q["id"], q["made"]) for q in doc6["queue"]][:4])
            pc = os.path.join(tmp, "pc-private")              # the PC with no pipeline of its own (the nightly run is in the cloud)
            B.PUBLIC_OUT, keep_pub = pub, B.PUBLIC_OUT
            try:
                some = next(i for i, s_ in q_before.items() if s_ == "drafted")
                mcode, mout = run_bot(["mark", some, "approved", "--private-dir", pc, "--suppress", sup])
            finally:
                B.PUBLIC_OUT = keep_pub
            stpc = json.load(open(os.path.join(pc, "state.json"), encoding="utf-8"))
            shd = os.path.join(tmp, "pc-sheet")
            before = open(pub, "rb").read()
            B.PUBLIC_OUT, keep_pub2 = pub, B.PUBLIC_OUT
            try:
                scode, sout = run_bot(["sheet", "--no-network", "--sources", "towns,counties", "--today", "2026-12-21", "--private-dir", shd, "--suppress", sup])
            finally:
                B.PUBLIC_OUT = keep_pub2
            sh_html = open(os.path.join(shd, "today.html"), encoding="utf-8").read()
            stsh = json.load(open(os.path.join(shd, "state.json"), encoding="utf-8"))
            check("b. 'sheet' (the PC's morning command): the private sheet for exactly the leads the Agency tab shows, with tap-to-call and "
                  "a one-tap Google check; adds no lead, writes no public file",
                  scode == 0 and open(pub, "rb").read() == before and "tel:+1" in sh_html and "google.com/search?q=" in sh_html
                  and set(stsh["leads"]) == set(json.load(open(pub, encoding="utf-8")) and {q["id"] for q in doc6["queue"]} | {t["id"] for t in doc6["top"] if t["stage"] != "pool"})
                  and "0 new in the pipeline" in sout, sout[-300:])
            check("b. mark on a machine with no pipeline yet picks the leads up from the public file and records your step",
                  mcode == 0 and stpc["leads"][some]["stage"] == "approved" and len(stpc["leads"]) >= len(q_before), mout)
        finally:
            B.TOWNS_TOP, B.COUNTIES_DIR, B.SITE_SCORES = old


# ------------------------------------------------------------------------------------------------ c. safety
def safety():
    src = open(os.path.join(ROOT, "agency", "bot.py"), encoding="utf-8").read()
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    check("c. no send / post / SMS / payment code anywhere in the bot (GET only)",
          not re.search(r"smtplib|sendmail|send_message|twilio|stripe|method=[\"']POST|\.post\(|data=|requests\.|webbrowser|subprocess|mailto:", code, re.I), "")
    check("c. the private folder is data/agency_bot/ (git-ignored), never under tools/web_public; the public file is renaissance/agency_bot.json",
          os.path.relpath(B.PRIVATE_DIR, ROOT).replace(os.sep, "/") == "data/agency_bot" and "tools/web_public" not in os.path.relpath(B.PRIVATE_DIR, ROOT)
          and os.path.relpath(B.PUBLIC_OUT, ROOT).replace(os.sep, "/") == "tools/web_public/renaissance/agency_bot.json")
    r = subprocess.run(["git", "check-ignore", "-q", "data/agency_bot/state.json"], cwd=ROOT)
    check("c. git ignores data/agency_bot/", r.returncode == 0)
    if os.path.exists(B.PUBLIC_OUT):
        doc = json.load(open(B.PUBLIC_OUT, encoding="utf-8"))
        from tools import site_privacy as SP
        check("c. the committed public file passes the privacy check, is not marked private and has the dashboard's fields",
              B.public_problems(doc) == [] and SP.private_file("renaissance/agency_bot.json", open(B.PUBLIC_OUT, "rb").read()) is None
              and doc.get("kind") == "agency-bot" and {"pool", "pipeline", "top", "queue", "offers", "first_dollar", "never"} <= set(doc), B.public_problems(doc)[:3])
    w = open(os.path.join(ROOT, "tools", "agency_bot.py"), encoding="utf-8").read()
    check("c. one command: tools/agency_bot.py runs agency.bot's main", "from agency.bot import main" in w and not os.path.isdir(os.path.join(ROOT, "tools", "agency")))


if __name__ == "__main__":
    pieces()
    drafts()
    pipeline_moves()
    whole_run()
    safety()
    AK.finish()
