"""Wave 12-26, lane d-consumer: the hubs Wallet and Barrel. No network, no browser.  python -X utf8 -m tests.test_w26_d_consumer"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "tools", "web_public"); H = os.path.join(W, "renaissance", "hubs")
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import barrel_build as BB  # noqa: E402
import shopkit as K  # noqa: E402
import wallet_build as WB  # noqa: E402

bad = []


def check(name, ok, more=""):
    print(("  ok  " if ok else "FAIL  ") + name + ("" if ok else "  " + str(more))); bad.extend([] if ok else [name])


# the parsers, on made-up pages in the sources' own shape
row = "<tr><td class='B6'>&nbsp;&nbsp;2026-Dec</td><td class='B5'>12/04&nbsp;</td><td class='B3'>424,555&nbsp;</td><td class='B5'>12/11&nbsp;</td><td class='B3'>422,481&nbsp;</td><td class='B5'>&nbsp;</td><td class='B3'>&nbsp;</td></tr>"
check("EIA table", BB.parse_table(row) == {"2026-12-04": 424.555, "2026-12-11": 422.481}, BB.parse_table(row))
check("ISO week to Friday", BB.from_iso({"2026-W51": 423309.0}) == {"2026-12-18": 423.309}, BB.from_iso({"2026-W51": 423309.0}))
g = '<tr><th scope="row">Oct 2026</th><td>5,224,398.15</td><td>1,361,299.66</td><td>3,863,098.49</td></tr><tr><th>Jan 1943</th><td>6</td><td>n.a.</td><td>6</td></tr>'
check("G.19 page", WB.parse_g19(g) == {"2026-10": 1361.3}, WB.parse_g19(g))
check("BEA flat file", WB.parse_bea(b'%SeriesCode,Period,Value\nA067RC,2026M11,"24,587,212"\nA067RCM,2026M11,"0.3"\nA072RC,2026M11,"4.2"\n') == ({"2026-11": 4.2}, {"2026-11": 24587.2}))
# the calendar: usual Wednesday, and the weeks a holiday moves
check("report days", BB.report_day("2026-12-18") == ("2026-12-23", True) and not BB.report_day("2026-05-22")[1] and not BB.report_day("2026-01-16")[1] and BB.report_day("2025-12-26") == ("2025-12-31", True), [BB.report_day(x) for x in ("2026-12-18", "2026-05-22", "2026-01-16")])
check("month steps", WB.plus("2026-11", 3) == "2027-02" and WB.plus("2026-01", -1) == "2025-12")
# the odds: a planted link is found, noise is not, Holm never lowers a p
import numpy as np  # noqa: E402
rng = np.random.default_rng(5); s = rng.random(200) > .5; y = rng.normal(0, 1, 200)
check("planted link found", K.split(list(zip(s, y + s * 1.2)), 500)["p"] < 0.01)
check("noise is not", K.split(list(zip(s, y)), 500)["p"] > 0.05)
check("Holm", K.holm([0.01, 0.04, 0.5]) == [0.03, 0.08, 0.5], K.holm([0.01, 0.04, 0.5]))

b, w = K.load("barrel.json"), K.load("wallet.json")
check("barrel: weeks in order, sane, on Fridays", len(b["weeks"]) > 2000 and all(p[0] < q[0] for p, q in zip(b["weeks"], b["weeks"][1:])) and all(150 < q[1] < 700 for q in b["weeks"]) and all(BB.D(q[0]).weekday() == 4 for q in b["weeks"][-300:]))
check("barrel: band low <= middle <= high, for the last year", len(b["band"]) >= 53 and all(q and q[0] <= q[1] <= q[2] for q in b["band"][-53:]))
check("wallet: every card is inside its series", all(q[1] == w["series"]["late"][q[0]] and 0 < q[2] < 15 for q in w["cards"]) and len(w["cards"]) > 140)
check("odds carry n and the base rate", all(q[k]["n"] > 5 for q in b["study"]["looks"] + [w["study"][x] for x in ("sales", "save", "late")] for k in ("up", "dn", "all")))
check("n adds up", all(q["up"]["n"] + q["dn"]["n"] == q["all"]["n"] for q in b["study"]["looks"] + [w["study"][x] for x in ("sales", "save", "late")]))
passed = [q for q in b["study"]["looks"] + [b["study"]["size"]] + [w["study"][x] for x in ("size", "sales", "save", "late")] if q["holm"] < 0.05]
check("the pages say 'no look counts': still true (if this fails, rewrite the words in s_barrel.js / s_wallet.js)", not passed, passed)
check("files under 200 KB", all(os.path.getsize(os.path.join(W, "nq", "hubs", x + ".json")) < 200000 for x in ("barrel", "wallet")))

for hid in ("wallet", "barrel"):
    h, js = (open(os.path.join(H, f), encoding="utf-8").read() for f in (hid + ".html", "s_%s.js" % hid)); code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check(hid + ": theme button, back link, own scene, own css", all(x in h for x in ("../theme.js", 'href="../data.html"', "s_%s.js" % hid, 'href="%s.css' % hid)))
    check(hid + ": poster on disk", os.path.isfile(os.path.join(H, "poster-%s.jpg" % hid)))
    check(hid + ": no web address, no unseeded random", not re.search(r"https?://", code) and "Math.random" not in code)
    slots = set(re.findall(r'data-k="(\w+)"', h)) - {"bigK"}
    check(hid + ": every slot is filled", all("put('%s'" % k in js for k in slots), slots)
    check(hid + ": every chart box is filled", all("box('%s')" % k in js for k in re.findall(r'<div id="(\w+)"></div>', h)))
    check(hid + ": plain about what it cannot tell", "What it cannot tell" in h and "Source: " in js)
print("\n%s" % ("ALL GOOD" if not bad else "%d FAILED: %s" % (len(bad), bad)))
sys.exit(1 if bad else 0)
