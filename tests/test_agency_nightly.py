"""THE NIGHTLY WEBSITE MAKER (agency/nightly/, 2026-12-26): five checked draft websites a night for real shops.

    python -X utf8 -m tests.test_agency_nightly        (about 10 s; no network, no browser: the browser check is stubbed)

a. the words: which names get a draft, every trade x look carries the draft line, stays out of search, asks no other address
b. one night in a temp folder: do-not-contact wins, person names and used shops are out, failures are deleted, the public file is clean
c. nothing piles up: undecided steps back, skipped goes after 30 days, kept stays, the weekly size cap holds
d. the page block: what it shows, the copied line, no sending code, no gold
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from agency import bot as B  # noqa: E402
from agency.nightly import callgate as CG, flag as FL, hold as HO, looks as LK, proof as PR, run as R, words as W  # noqa: E402

check = AK.check
DAY = dt.date(2026, 12, 26)
quiet = lambda *a: None  # noqa: E731


def lead(i, name, trade, phone, town="Frederick", **k):
    return {"id": f"t-{i}", "name": name, "town": town, "trade": trade, "site": "none", "website": "", "score": 150 - i, "why": ["No website: x", "High-ticket trade"],
            "phone": phone, "email": "", "street": "", "hours": k.pop("hours", ""), "package": {"setup": 1500, "monthly": 79}, "lat": 39.41, "lon": -77.41, "state": "MD", "miles": 1, "conf": .9, **k}


def proof(L, key, **k):
    say = {"roofing": "new roof", "hvac": "furnace fixed", "plumbing": "a plumber", "electrical": "electric panel", "painting": "painted", "landscaping": "lawn care"}[key]
    return {"id": L["id"], "name": L["name"], "town": L["town"], "trade_key": key, "trade_seen": [say], "listing": ["https://example.com/x"], "stars": 4.8, "reviews": 40, "newest": "2026-11-01", "seen": "2026-12-20", "site_checked": "2026-12-20",
            "own_site": "none", "chain": False, "complaints": [], "praise": ["on time"], "hours": L["hours"], "reason": "No website found.", "fact": "I could not find a website for you.", "services": [["A", "x."], ["B", "y."], ["C", "z."]], "rank": L["score"], **k}


def main():
    # a
    T = {"Acme Roofing": "roofing", "Joe's Heating & Air": "hvac", "Bay Septic Plumbing": "", "Building Automation Services": "", "Oak Mechanical": "", "Valley Lawn Care": "landscaping",
         "Willow Street Dental": "dental", "Juniper Hair Salon": "salon", "North Bend Barber Shop": "barber", "Copper Pan Restaurant": "restaurant", "Lucky Dog Grooming Salon": "", "Lotus Nails Salon": "", "Restaurant Supply Co": ""}
    check("a. the name decides the trade, and what we have no words for gets no draft", all(W.trade_key(n, "HVAC" if v == "" else "") == v for n, v in T.items()), {n: W.trade_key(n, "") for n in T})
    check("a. phone-book names are passed over", R.odd_name("Socash Painting Ron") and R.odd_name("Smith O Chris Plumbing") and not R.odd_name("Vale Plumbing") and not R.odd_name("A B Stone Plumbing & Heating"))
    bad, looks, files = [], set(), set()
    for t, v in W.TRADES.items():
        for k in LK.LOOKS if t == "roofing" else v["looks"]:
            for seed in range(3):
                if k not in v["looks"] and k not in ("asks", "poster"):
                    continue
                h = LK.page({"name": "O'Neil <b>& Sons Roofing", "trade": t, "town": "Frederick", "state": "MD", "phone10": "3015550142", "phone": "(301) 555-0142",
                             "week": None if seed else [[[480, 1020]]] * 5 + [[], []], "towns": ["Urbana"], "seed": seed}, k)
                looks.add(k)
                files |= set(re.findall(r"\.\./(kit/[\w/.-]+)", h))
                if not ("not their official site" in h and "noindex" in h and "<b>&" not in h and h.count("<h1") == 1 and "tel:+13015550142" in h) or re.search(r"https?://(?!www\.w3\.org/2000/svg)|[\u2013\u2014]", h):
                    bad.append((t, k, seed))
    check("a. every look: draft line, out of search, one headline, the shop's number, no other address, no markup from a name", not bad and looks == set(LK.LOOKS), (bad[:3], looks))
    miss = [f for f in files if not os.path.exists(os.path.join(R.WEB, "f", f))]
    cr = json.load(open(os.path.join(R.WEB, "f", "kit", "img", "credits.json")))["photos"]
    pics = {re.sub(r"-[wp]\.webp$", "", f) for f in os.listdir(os.path.join(R.WEB, "f", "kit", "img")) if f.endswith(".webp")}
    check("a. every picture and font is there, and every picture has its source and licence", not miss and pics == set(cr) and all(v["license"] == "CC0" for v in cr.values()), (miss, pics ^ set(cr)))
    # a2: the flagship looks (flag.py, flag_more.py)
    bad, trades = [], {}
    for sc, (fn, vs) in FL.SCENES.items():
        for v in vs:
            t = next(k for k, x in FL.TRADE.items() if (sc, v) in x)
            h = LK.page({"name": "O'Neil <b>& Sons", "trade": t, "town": "Frederick", "state": "MD", "phone10": "3015550142", "phone": "(301) 555-0142", "week": None, "towns": [], "seed": 0}, f"{sc}-{v}")
            trades.setdefault(sc, []).append(v)
            text = re.sub(r"<(style|script)[\s\S]*?</\1>|<[^>]+>", " ", h)
            gone = [f for f in set(re.findall(r"\.\./(kit/[\w/.-]+\.\w+)", h)) if not os.path.exists(os.path.join(R.WEB, "f", f))]
            own = re.search(r"https?://(?!www\.w3\.org/2000/svg)[^\s\"')]+", h)
            say = re.search(r"\$\s?\d|\bfree\b|(?<!Are you )licensed|insured|warrant|guarantee|\d+ years of|since (19|20)\d\d|\d stars|five.star", text, re.I)
            if gone or say or (own and "creativecommons.org" not in own[0] and "sketchfab.com" not in own[0]) or "<b>&" in h or h.count("<h1") != 1 or "noindex" not in h or "not their official site" not in h or "tel:+13015550142" not in h or "real Google reviews go here" not in h:
                bad.append((sc, v, gone, say and say[0], own and own[0]))
    check("a. the flagship looks: draft line, out of search, reviews left open, no price, licence or promise we cannot know, every file there", not bad and len(trades) == 8 and all(len(v) > 1 for v in trades.values()), (bad, trades))
    # b
    with tempfile.TemporaryDirectory() as t:
        P = R.Paths(os.path.join(t, "web"), os.path.join(t, "priv"))
        os.makedirs(P.f)
        os.makedirs(P.priv)
        L = [lead(1, "Never Call Roofing", "roofing", "(301) 555-0101"), lead(2, "Good Roofing", "roofing", "(301) 555-0102"), lead(3, "Mary Miller", "HVAC", "(301) 555-0103"),
             lead(4, "Warm Heating", "HVAC", "(301) 555-0104", "Urbana", hours="Mo-Fr 08:00-17:00"), lead(5, "Taken Plumbing", "plumbing", "(301) 555-0105"), lead(6, "Broken Electric", "electrical", "(301) 555-0106", "Thurmont"),
             lead(7, "Second Electric", "electrical", "(301) 555-0107", "Brunswick"), lead(8, "Maybe Painting", "painting", "(301) 555-0108", "Thurmont", conf=.45), lead(9, "Far Lawn Care", "landscaping", "(301) 555-0109", "Middletown")]
        L += [lead(10, "Nobody Knows Plumbing", "plumbing", "(301) 555-0110", "Myersville"), lead(11, "Old Reviews Roofing", "roofing", "(301) 555-0111", "Myersville")]
        B.wj(P.leads, {"leads": L, "count": 11})
        keys = {"roofing": "roofing", "HVAC": "hvac", "plumbing": "plumbing", "electrical": "electrical", "painting": "painting", "landscaping": "landscaping"}
        P.proven, P.focus = os.path.join(t, "proven.json"), os.path.join(t, "no-focus.json")      # every trade; the focus itself is checked below
        pr = {x["name"]: proof(x, keys[x["trade"]]) for x in L if x["name"] not in ("Mary Miller", "Maybe Painting", "Nobody Knows Plumbing")}
        pr["Old Reviews Roofing"]["newest"] = "2025-10-01"
        B.wj(P.proven, {"shops": list(pr.values())})
        good, no = pr["Good Roofing"], lambda **k: PR.problems({**pr["Good Roofing"], **k}, DAY)
        check("b. proof of life: a proven shop passes, an unknown one does not", PR.problems(good, DAY) == [] and PR.problems(None, DAY) and PR.problems({}, DAY))
        weak = {"few reviews": no(reviews=9), "4.2 stars": no(stars=4.2), "old": no(newest="2025-12-25"), "future": no(newest="2027-01-05"), "stale look": no(seen="2026-10-01"), "other trade": no(trade_seen=["kitchens"]), "has a site": no(own_site="yes"),
                "site unchecked": no(site_checked=""), "chain": no(chain=True), "chain name": no(name="Jiffy Lube"), "chain unchecked": no(chain=None), "complaint": no(complaints=["took a deposit"]), "complaints unchecked": no(complaints=None), "fraud words": no(praise=["took my money"]),
                "no listing": no(listing=[]), "no services": no(services=[])}
        check("b. every single weak point is enough for a no", all(len(v) == 1 for v in weak.values()), {k: v for k, v in weak.items() if len(v) != 1})
        check("b. exactly on the line passes", no(reviews=10, stars=4.3, newest="2025-12-26") == [])
        old = (B.blocklists, B.dns_gone, R.judge, R.keep_pictures)
        B.blocklists = lambda *a, **k: {"ids": set(), "phones": {"3015550101"}, "names": set(), "domains": set(), "registry": None}
        B.dns_gone = lambda h, ask=None: not h.startswith("takenplumbing")

        def judge(P, items, shots):
            for i in items:
                i["check"] = {"screens": 4, "seconds": .4, "kb": 200}
            return {i["code"]: ["phone: cut off"] if i["name"] == "Broken Electric" else [] for i in items}

        def pictures(P, i, shots):
            os.makedirs(P.out, exist_ok=True)
            for x in "pc":
                open(os.path.join(P.out, f"{i['code']}-{x}.webp"), "wb").write(b"x")
            return 80_000
        R.judge, R.keep_pictures = judge, pictures
        try:
            B.wj(P.focus, {"focus": "roofing"})
            one, d0 = [x["clean"] for x in R.candidates(P, R.load(P), DAY)], P.focus
            P.focus = os.path.join(t, "no-focus.json")
            os.remove(d0)
            check("b. with the focus on roofing (agency/focus.json) only proven roofers are built; without it every proven trade", one == ["Good Roofing"] and len(R.candidates(P, R.load(P), DAY)) > 3, one)
            got = R.make(P, DAY, 5, say=quiet)
            names = sorted(i["name"] for i in got)
            check("b. do-not-contact, person names, unsure and taken shops are out; a failed draft makes room for the next one", names == ["Far Lawn Care", "Good Roofing", "Second Electric", "Warm Heating"], names)
            check("b. the call starts with who is calling and that it is a sales call, then the fact, then the offer", all(i["say"][0].startswith("Hi, this is [your name]") and "This is a sales call" in i["say"][0] and i["say"][1] == "I could not find a website for you." and i["say"][2] == R.OFFER and len(i["say"]) == 3 for i in got))
            check("b. a proven draft shows the services of its own listing and asks for the real Google reviews", all("<h3>A</h3>" in h and "Your reviews go here" not in h and ("Your real Google reviews go here" in h or "Your own yards go here" in h) for h in (open(os.path.join(P.f, i["code"], "index.html")).read() for i in got)))
            check("b. only the good drafts are on disk", sorted(os.listdir(P.f)) == sorted(i["code"] for i in got))
            raw = open(P.doc).read()
            check("b. the public file has no phone, email or street, and no private field", "555-01" not in raw and "_phone" not in raw and not B.public_problems({k: v for k, v in json.loads(raw).items() if k != "used"}))
            check("b. known hours stand on the draft, unknown hours leave a place", "8 am to 5 pm" in open(os.path.join(P.f, next(i["code"] for i in got if i["name"] == "Warm Heating"), "index.html")).read())
            check("b. the numbers are on the private sheet", "(301) 555-0102" in open(P.sheet).read())
            again = R.make(P, DAY + dt.timedelta(1), 5, say=quiet)
            check("b. no shop is ever offered twice", not {i["id"] for i in again} & {i["id"] for i in got}, [i["name"] for i in again])
            # c
            a, b, c = (i["code"] for i in got[:3])
            check("c. his line is understood", R.decide(P, DAY, f"Agency websites: keep {a} skip {b} zzzzzzzz", say=quiet) == 2)
            check("c. a skipped draft loses its pictures at once, the page waits 30 days", not os.path.exists(os.path.join(P.out, b + "-p.webp")) and os.path.isdir(os.path.join(P.f, b)))
            d = R.load(P)
            R.tidy(P, d, DAY + dt.timedelta(31))
            check("c. after 30 days: skipped gone, kept stays with its pictures, undecided stepped back", not os.path.exists(os.path.join(P.f, b)) and os.path.exists(os.path.join(P.out, a + "-p.webp"))
                  and os.path.isdir(os.path.join(P.f, c)) and not os.path.exists(os.path.join(P.out, c + "-p.webp")))
            os.makedirs(os.path.join(P.f, "abcdefgh"))
            B.wt(os.path.join(P.f, "abcdefgh", "index.html"), "somebody else's page")
            R.drop(P, "abcdefgh")
            check("c. it only ever deletes a page it made itself", os.path.isdir(os.path.join(P.f, "abcdefgh")))
            d = R.load(P)
            one = next(i for i in d["items"] if not i.get("choice"))
            B.wj(P.proven, {"shops": [x for x in pr.values() if x["id"] != one["id"]]})
            R.retire(P, DAY, say=quiet)
            d = R.load(P)
            check("c. a shop that lost its proof leaves the page, its file stays, and it is marked", one["code"] not in [i["code"] for i in d["items"]] and os.path.isdir(os.path.join(P.f, one["code"])) and d["not_proven"][-1]["code"] == one["code"] and next(u for u in d["used"] if u[0] == one["id"])[3] == "not proven")
            d["bytes"] = [[DAY.isoformat(), R.WEEK_CAP]]
            B.wj(P.doc, d)
            check("c. the weekly size cap stops new drafts", R.make(P, DAY, 5, say=quiet) == [])
        finally:
            B.blocklists, B.dns_gone, R.judge, R.keep_pictures = old
    real = PR.load()   # empty until shops are proven: the two files on disk are then only checked for staying empty
    check("c. every shop on file passes today's gate", not [r["name"] for r in real if PR.problems(r, dt.date.fromisoformat(r["seen"]))])
    live = json.load(open(os.path.join(R.WEB, "nightly", "data.json")))
    check("c. nothing on the page without proof", {i["id"] for i in live["items"]} <= {r["id"] for r in real})
    page = '{"@type":"LocalBusiness","name":"Good Roofing","url":"https://x/1","aggregateRating":{"ratingValue":4.8,"reviewCount":40},"address":{"streetAddress":"1 A St"}},{"@type":"LocalBusiness","name":"Thin Roofing","url":"https://x/2","aggregateRating":{"ratingValue":5,"reviewCount":3},"address":{"streetAddress":"2 A St"}}'
    got = PR.match([{**x, "town": "frederick"} for x in PR.parse_list(page)], [lead(2, "Good Roofing", "roofing", "(301) 555-0102"), lead(3, "Thin Roofing", "roofing", "(301) 555-0103")])
    check("c. the finder keeps only shops with enough good reviews, and never writes the proof file", [x["name"] for x in got] == ["Good Roofing"] and "wj(FILE" not in open(PR.__file__).read(), got)
    # the call list: only a proven shop has a draft link and may be a call for today
    calls = json.load(open(PR.CALLS, encoding="utf-8"))["leads"]
    ok = [x for x in calls if x.get("proven")]
    check("c. call list: a link only with proof, everybody else marked and never hot", not real or (ok and all(os.path.exists(os.path.join(R.WEB, x["site"], "index.html")) and x["site"] in {i["url"] for i in live["items"]} for x in ok)
          and not [x["id"] for x in calls if not x.get("proven") and (x.get("site") or x.get("heat") == "hot" or not x.get("unproven") or "built you" in str(x.get("opener")))]), [x["id"] for x in ok])
    with tempfile.TemporaryDirectory() as t:
        r0 = proof(lead(2, "Good Roofing", "roofing", "(301) 555-0102"), "roofing")
        pf, df = os.path.join(t, "proven.json"), os.path.join(t, "data.json")
        B.wj(pf, {"shops": [r0]})
        B.wj(df, {"items": [{"id": r0["id"], "url": "f/abcdefgh/"}]})
        row = lambda: {"leads": [{"id": "z", "name": "Nobody Knows", "site": "f/abcdefgh/", "heat": "hot", "phone": "3015550100"}, {"id": r0["id"], "name": r0["name"], "phone": "3015550199"}]}  # noqa: E731
        day = dt.date.fromisoformat(r0["seen"])
        doc = CG.gate(row(), day, pf, df)["leads"]
        check("c. the gate itself: proven first with its draft, the other loses link and heat", doc[0]["id"] == r0["id"] and doc[0]["proven"] and doc[0]["site"] and doc[1] == {"id": "z", "name": "Nobody Knows", "heat": "warm", "phone": "3015550100", "unproven": 1}, doc)
        B.wj(pf, {"shops": []})
        check("c. with no proof on file at all the gate leaves the list alone", CG.gate(row(), day, pf, df) == row())
    core = """import * as P from 'file://%s';const c={dialsLeft:9};const u={id:'z',lane:'no_site',unproven:1,phone:'3015550100',site:'f/abcdefgh/',town:'Frederick',name:'Z'};
console.log(JSON.stringify([/built you/.test(P.opener(u)+P.pitch(u,'A','B')+JSON.stringify(P.scripts(u,'A',{}))),P.siteUrl(u,'https://x/'),/built you/.test(P.opener({...u,unproven:0}))]))""" % os.path.join(R.WEB, "portal", "portalcore.js")
    r = subprocess.run(["node", "--input-type=module", "-e", core], capture_output=True, text=True)
    check("c. the caller page never says we built a site for a shop nobody proved", r.stdout.strip() == '[false,"",true]', r.stdout + r.stderr[-300:])
    # no public address before the owner's yes
    with tempfile.TemporaryDirectory() as t:
        a = os.path.join(t, "agency")
        page = '<meta name="generator" content="agency-nightly flood-blue">'
        for c, h in (("aaaaaaaa", page), ("bbbbbbbb", page), ("cccccccc", page), ("dddddddd", "<p>an older page</p>")):
            os.makedirs(os.path.join(a, "f", c))
            open(os.path.join(a, "f", c, "index.html"), "w").write(h)
        os.makedirs(os.path.join(a, "nightly")), os.makedirs(os.path.join(a, "portal"))
        for c in ("aaaaaaaa", "bbbbbbbb"):
            open(os.path.join(a, "nightly", c + "-p.webp"), "w").close()
        doc = {"kind": "agency-nightly", "items": [{"code": "aaaaaaaa", "yes": "2026-12-27", "choice": "keep"}, {"code": "bbbbbbbb", "choice": "keep"}]}
        B.wj(os.path.join(a, "nightly", "data.json"), doc)
        B.wj(os.path.join(a, "portal", "calllist.json"), {"leads": [{"id": "1", "site": "f/aaaaaaaa/"}, {"id": "2", "site": "f/bbbbbbbb/"}]})
        gone = HO.strip(t, os.path.join(a, "nightly", "data.json"))
        left = B.rj(os.path.join(a, "portal", "calllist.json"))["leads"]
        check("c. a draft without the owner's yes never leaves in a built copy, not even an unlisted one; keep is not a yes", gone == ["bbbbbbbb", "cccccccc"] and sorted(os.listdir(os.path.join(a, "f"))) == ["aaaaaaaa", "dddddddd"]
              and [x for x in os.listdir(os.path.join(a, "nightly")) if x.endswith("webp")] == ["aaaaaaaa-p.webp"] and [i["code"] for i in B.rj(os.path.join(a, "nightly", "data.json"))["items"]] == ["aaaaaaaa"] and left == [{"id": "1", "site": "f/aaaaaaaa/"}, {"id": "2"}], gone)
        try:
            HO.strip(os.path.join(ROOT, "tools", "web_public"))
            check("c. the hold never touches the repo itself", False)
        except ValueError:
            check("c. the hold never touches the repo itself", True)
    # d
    js = open(os.path.join(R.WEB, "nightly.js"), encoding="utf-8").read()
    prog = """import {model} from 'file://%s';const N=Date.parse('2026-12-27T12:00:00Z');const I=(c,day,x)=>({code:c,name:c,day,...x});
const d={kind:'agency-nightly',day:'2026-12-26',items:[I('aaaaaaaa','2026-12-26'),I('bbbbbbbb','2026-12-26'),I('cccccccc','2026-12-24'),I('dddddddd','2026-12-01'),I('eeeeeeee','2026-12-20',{choice:'keep'}),I('../x','2026-12-26')]};
const m=model(d,{aaaaaaaa:'keep',bbbbbbbb:'skip'},N);console.log(JSON.stringify([m.n,m.old.length,m.kept.length,m.line,m.head,model({kind:'x'}),model({kind:'agency-nightly',items:[]},{},N).show]))""" % os.path.join(R.WEB, "nightly.js")
    r = subprocess.run(["node", "--input-type=module", "-e", prog], capture_output=True, text=True)
    check("d. the block's numbers and the line it copies", r.stdout.strip() == '[2,1,1,"Agency websites: keep aaaaaaaa skip bbbbbbbb","2 new websites ready",null,false]', r.stdout + r.stderr[-300:])
    check("d. the block sends nothing and writes no markup from data", not re.search(r"method:|sendBeacon|XMLHttpRequest|innerHTML|mailto:|sms:", js) and js.count("fetch(") == 1)
    src = open(R.__file__, encoding="utf-8").read()
    check("d. the maker has no sending code", not re.search(r"smtplib|requests\.post|method=.POST|twilio|sendmail", src, re.I))
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
