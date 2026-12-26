"""Wave 12-26, lane d-tide: the Tide and Stress data hubs. No network, a few seconds.

    python -X utf8 "tests/test_w26_d-tide.py"
"""
import importlib
import json
import os
import re
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
W = os.path.join(ROOT, "tools", "web_public")
T = importlib.import_module("tools.hubs.tide_build")
S = importlib.import_module("tools.hubs.stress_build")
bad = []


def check(name, ok, why=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  %s" % (why,)))
    if not ok:
        bad.append(name)


# ---- parsing
csv_ = ('"Series Description","a","b","c","d"\n"Unit:",x,x,x,x\n"Multiplier:","1000000","1000000","1000000","1000000"\n"Unique Identifier: ","H41/H41/RESPPMA_N.WW","H41/H41/OTHER","H41/H41/RESPPLLDT_N.WW","H41/H41/RESPPLLDD_N.WW"\n'
        '"Time Period",x,x,x,x\n2026-12-16,6749679,1,924399,2919473\n').encode()
check("H.4.1: read by series name, in billions", T.parse_h41(csv_) == {"2026-12-16": {"fed": 6749.7, "tga": 924.4, "res": 2919.5}}, T.parse_h41(csv_))
try:
    T.parse_h41(csv_.replace(b"RESPPMA_N", b"GONE")); check("H.4.1: a moved column stops the build", False)
except ValueError:
    check("H.4.1: a moved column stops the build", True)
dts = {"data": [{"record_date": "2021-05-03", "account_type": "Federal Reserve Account", "close_today_bal": "900000", "open_today_bal": "1"}, {"record_date": "2026-12-23", "account_type": "Treasury General Account (TGA) Closing Balance", "close_today_bal": "null", "open_today_bal": "872525"},
                {"record_date": "2026-12-23", "account_type": "Total TGA Deposits (Table II)", "close_today_bal": "null", "open_today_bal": "26197"}]}
check("Treasury cash: old and new wording both read", T.parse_dts(dts) == {"2021-05-03": 900.0, "2026-12-23": 872.5}, T.parse_dts(dts))
w = T.weeks({"2026-12-16": {"fed": 6749.7, "tga": 924.4, "res": 1.0}}, {"2026-12-15": 9.87})
check("net = assets less Treasury cash less reverse repo", w[0][5] == round(6749.7 - 924.4 - 9.87, 1), w)

# ---- no look-ahead
days = [T.plus("2024-01-01", i) for i in range(60)]
days = [d for d in days if T.dt.date.fromisoformat(d).weekday() < 5]
px = (days, [100.0 + i for i in range(len(days))], [100.0 + i for i in range(len(days))])
f = T.forward(["2024-01-03"], px, 1)
check("tide: a Wednesday figure is entered at Friday's close, after Thursday's report", abs(f[0] - 100 * 5 / 104) < 1e-9, f)
check("tide: nothing before the price file starts", np.isnan(T.forward(["2023-06-07"], px, 1)[0]))
x = np.cumsum(np.random.default_rng(3).normal(size=900)); y = x.copy(); y[700:] += 40
check("stress: a later day never changes an earlier rank", np.allclose(S.past_rank(x)[:700], S.past_rank(y)[:700], equal_nan=True) and np.isnan(S.past_rank(x)[:500]).all())
check("stress: spells, not days, are counted", S.spells(np.array([1, 1, 0, 1] + [0] * 20 + [1], bool)) == 2)
r = np.random.default_rng(5); a, b = np.cumsum(r.normal(size=260)), np.cumsum(r.normal(size=260))
check("luck: two unrelated slow walks are not called a finding", T.shift_p(a, b) > 0.02, T.shift_p(a, b))
q = T.apart(a, b, 13, 200); check("luck: the believed figure comes from weeks that do not overlap", q["n"] == 20 and 0 <= q["p"] <= 1, q)
check("luck: a real link is found", T.shift_p(a, a + r.normal(size=260) * 0.1) < 0.01)

# ---- the crack in the glass never disagrees with the word beside it
kit = os.path.join(W, "renaissance", "hubs", "tidekit.js")
p = subprocess.run(["node", "--input-type=module", "-e", "globalThis.document={};const m=await import('data:text/javascript;base64,'+(await import('node:fs')).readFileSync(process.argv[1]).toString('base64'));"
                    "const o=[];for(let q=0;q<=100;q++)o.push([m.word(q),m.crack(q,q,75,100)]);console.log(JSON.stringify([m.RING,o]))", kit], capture_output=True, text=True, timeout=30)
ring, o = json.loads(p.stdout) if p.returncode == 0 else (0, [["", 0]])
size = {w: [v for k, v in o if k == w] for w in ("calm", "normal", "strained")}
check("glass: calm is a chip, normal stays inside the ring, strained starts at it, the worst reaches the edge", p.returncode == 0 and max(size["calm"]) < ring * 0.45 and max(size["normal"]) < ring <= min(size["strained"]) and size["strained"][-1] == 1
      and all(a[1] <= b[1] for a, b in zip(o, o[1:])), p.stderr[-300:] or size)

# ---- the files on the site
MONEY = re.compile(r"\$\s?\d|\bprofit|\bpayout|\bdrawdown|\beval\b|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)
for hid, keys in (("tide", ("weeks", "nq", "study", "cal", "asof", "headline", "src")), ("stress", ("weeks", "study", "gz", "fund", "now", "min", "max", "asof", "headline", "src"))):
    raw = open(os.path.join(W, "nq", "hubs", hid + ".json"), encoding="utf-8").read(); j = json.loads(raw)
    check(hid + ".json: every part is there, under 200 KB", all(k in j for k in keys) and len(raw) < 200000)
    check(hid + ".json: no money or bot word", not MONEY.search(raw), MONEY.search(raw))
    h = open(os.path.join(W, "renaissance", "hubs", hid + ".html"), encoding="utf-8").read()
    js = open(os.path.join(W, "renaissance", "hubs", "s_%s.js" % hid), encoding="utf-8").read()
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check(hid + ": theme button, back link, own scene, own css", all(s in h for s in ("../theme.js", 'href="../data.html"', "s_%s.js" % hid, 'href="%s.css' % hid)))
    check(hid + ": poster on disk", os.path.isfile(os.path.join(W, "renaissance", "hubs", "poster-%s.jpg" % hid)))
    check(hid + ": no web address, no unseeded random", not re.search(r"https?://", code) and "Math.random" not in code)
    slots = re.findall(r'data-k="(\w+)"', h)
    check(hid + ": every slot the page has is filled by the scene", all("put('%s'" % k in js for k in slots if k != "bigK"), slots)
    check(hid + ": every chart box is filled", all("box('%s')" % k in js for k in re.findall(r'<div id="(\w+)"></div>', h)))
j = json.load(open(os.path.join(W, "nq", "hubs", "tide.json"), encoding="utf-8"))
check("tide: net adds up in every week", all(abs(q[1] - q[2] - q[3] - q[5]) < 0.11 for q in j["weeks"]) and len(j["nq"]) == len(j["weeks"]))
check("tide: n and the base rate beside every odds", all(q[k]["n"] > 30 for q in j["study"]["looks"] for k in ("rise", "fall", "all")) and len(j["study"]["looks"]) == 6)
j = json.load(open(os.path.join(W, "nq", "hubs", "stress.json"), encoding="utf-8"))
check("stress: the five parts add up to the index", all(abs(q[1] - sum(q[2:])) <= 4 for q in j["weeks"]), next((q for q in j["weeks"] if abs(q[1] - sum(q[2:])) > 4), None))
print("\n%s" % ("ALL GOOD" if not bad else "%d FAILED: %s" % (len(bad), bad)))
sys.exit(1 if bad else 0)
