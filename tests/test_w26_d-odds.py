"""Wave 12-26, lane d-odds: the Odds board and Try machine data hubs. No network, a few seconds (node runs the page's own simulation).

    python -X utf8 "tests/test_w26_d-odds.py"
"""
import importlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
W = os.path.join(ROOT, "tools", "web_public")
H = os.path.join(W, "renaissance", "hubs")
O = importlib.import_module("tools.hubs.oddsboard_build")
E = importlib.import_module("tools.hubs.evals_build")
bad = []


def check(name, ok, why=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  %s" % (why,)))
    if not ok:
        bad.append(name)


# ---- the simulation against sums done by hand and closed forms
JS = """
import { many, run, coin, PASS, FAIL } from %s;
const N = 40000, fair = { win: .5, rr: 1, risk: 100, per: 1, cost: 0, days: 9000 }, P = { target: 3000, dd: 2000, lock: 100, dll: 0, min: 1, cons: 0 }, o = {};
const seq = (s) => { let i = 0; return () => (s[i++ %% s.length] === 'W' ? 0 : .999); };
o.fixed = many({ ...P, trail: false }, fair, N, 1).p;
o.bias = many({ ...P, trail: false }, { ...fair, win: .52 }, N, 2).p;
o.trail = many(P, fair, N, 3).p;
o.allwin = run(P, { ...fair, win: 1 }, seq('W')); o.allloss = run(P, { ...fair, win: 0 }, seq('L'));
o.follow = run(P, { ...fair, risk: 1000 }, seq('WLL'));              // best close 1,000 -> floor -1,000: one win, two losses = failed at -1,000 on day 3
o.lock = run({ ...P, target: 9000 }, { ...fair, risk: 1000 }, seq('WWWWLLLL'));  // floor stops at +100: 4,000 down to 0 = failed on day 8, not at 2,000
o.stop = run({ ...P, dll: 1000 }, { ...fair, risk: 500, per: 5 }, seq('L'));     // 2 losses a day, then the daily stop: day 2, not day 1
o.nostop = run(P, { ...fair, risk: 500, per: 5 }, seq('L'));
o.min = run({ ...P, min: 4 }, { ...fair, risk: 3000 }, seq('W')); o.cons = run({ ...P, cons: .3 }, { ...fair, risk: 1000 }, seq('W'));
o.cost = run(P, { ...fair, risk: 1000, cost: .1 }, seq('W'));        // 900 a win: the goal needs 4
const a = many(P, fair, 500, 9), b = many(P, fair, 500, 9, true); o.same = a.pass === b.pass && a.fail === b.fail; o.sum = a.pass + a.fail + a.open;
o.path = [...b.path].every((x) => x >= 0 && x <= 1) && [...b.end].every((e, i) => e === 0 || b.path[i * b.W + b.day[i]] === (e === PASS ? 1 : 0));
const D = JSON.parse((await import('fs')).readFileSync(%s)), q = { rr: 1.5, per: 2, cost: .03, days: 60 };
o.say = D.plans.map((p) => [p.id, [.4, .5].map((w) => [.1, .25, .4].map((k) => many(p.eval, { ...q, win: w, risk: k * p.eval.dd }, 8000, 5).p))]);
console.log(JSON.stringify(o));
""" % (json.dumps("file://" + os.path.join(H, "evals_sim.js")), json.dumps(os.path.join(W, "nq", "hubs", "evals.json")))
r = subprocess.run(["node", "--input-type=module", "-e", JS], capture_output=True, text=True, timeout=50)
s = json.loads(r.stdout) if r.returncode == 0 else {}
check("sim: runs", bool(s), r.stderr[:400])
if s:
    ruin = lambda p, i, n: (1 - ((1 - p) / p) ** i) / (1 - ((1 - p) / p) ** n)  # noqa: E731
    check("sim: fair coin, fixed floor = 2,000 / 5,000 = 40%", abs(s["fixed"] - 0.4) < 0.01, s["fixed"])
    check("sim: 52% coin, fixed floor = the gambler's ruin formula", abs(s["bias"] - ruin(0.52, 20, 50)) < 0.01, (s["bias"], ruin(0.52, 20, 50)))
    want = (20 / 21) ** 21 * 20 / 29                      # 21 new highs in a row without a 20-step drop, then +2,100 with the floor fixed at +100
    check("sim: following floor that stops at +100 = the closed form 24.8%", abs(s["trail"] - want) < 0.01, (s["trail"], want))
    check("sim: 30 wins of $100 pass on day 30, 20 losses fail on day 20", s["allwin"][:2] == [1, 30] and s["allloss"][:2] == [2, 20], (s["allwin"], s["allloss"]))
    check("sim: the floor follows the best close", s["follow"] == [2, 3, -1000], s["follow"])
    check("sim: the floor stops at +100", s["lock"] == [2, 8, 0], s["lock"])
    check("sim: the daily stop ends the day, not the try", s["stop"][:2] == [2, 2] and s["nostop"][:2] == [2, 1], (s["stop"], s["nostop"]))
    check("sim: fewest days, best day and costs count", s["min"][1] == 4 and s["cons"][1] == 4 and s["cost"][1] == 4, (s["min"], s["cons"], s["cost"]))
    check("sim: same seed, same answer; every try counted; paths end on their wall", s["same"] and s["sum"] == 500 and s["path"])
    for i, (none, edge) in s["say"]:
        check("page text holds, %s: with an edge a big size passes less" % i, edge[1] > edge[2] and max(edge) > max(none), (none, edge))
        if i != "r25":
            check("page text holds, %s: with no edge a bigger size passes more" % i, none[0] < none[1] < none[2], none)
fresh = E.build()
check("evals.json is the rulebook of today", json.loads(json.dumps(fresh)) == json.load(open(os.path.join(W, "nq", "hubs", "evals.json"), encoding="utf-8")))
b50 = fresh["plans"][0]
check("rules: Builder 50K +3,000 / 2,000 / 1,000, payout at 2,600", (b50["eval"]["target"], b50["eval"]["dd"], b50["eval"]["dll"], b50["pay"]["target"]) == (3000, 2000, 1000, 2600))

# ---- the crowd's prices
check("mid: the middle of a real quote, nothing from a wide one", abs(O.mid("0.88", "0.89")[0] - 0.885) < 1e-9 and O.mid("0.90", "1.00") is None and O.mid(None, None) is None)
check("ladder: never rises as the strike climbs", (lambda v: all(a >= b - 1e-12 for a, b in zip(v, v[1:])) and abs(sum(v) - 1.7) < 1e-9)(O.fall([0.9, 0.3, 0.5], [1, 1, 1])))
L = O.ladder({3.5: (0.9, 1), 3.6: (0.7, 1), 3.7: (0.2, 1)})
check("three: under / still / over 3.7 from the ladder", O.three(L, 3.6, 3.7) == [0.3, 0.5, 0.2], O.three(L, 3.6, 3.7))
check("bins: add up to 1", abs(sum(p for _, _, p in O.bins(L)) - 1) < 1e-9)
check("middle: 8 in 10 of an even spread over 1,000 points", O.middle([[0, 500, 0.5], [500, 1000, 0.5]]) == [100, 900], O.middle([[0, 500, 0.5], [500, 1000, 0.5]]))
check("Fed words: old 'Hike 0bps' is a hold", [O.fed_side({"yes_sub_title": x}) for x in ("Hike 0bps", "Hike 25bps", "Cut >25bps", "No cut/hike", "Fed maintains rate")] == [0, 1, -1, 0, 0])
hit = {"q": "cpi", "e": "x", "t": 0, "k": [[3.5, 0.9, 1, 1], [3.6, 0.7, 1, 1], [3.7, 0.2, 0, 1]]}
hot = {**hit, "k": [[3.5, 0.9, 1, 1], [3.6, 0.7, 1, 1], [3.7, 0.2, 1, 1]]}
check("judge: 3.7 was the top answer and came = right; 3.8 came = above", O.judge(hit)["hit"] == 1 and O.judge(hot)["side"] == 1 and O.judge(hot)["hit"] == 0, (O.judge(hit), O.judge(hot)))
check("moves: lower / same / higher add up", (lambda m: m["n"] == 3 and abs(sum(m["v"]) - 1) < 0.002)(O.moves({"2024-12": 3.0, "2025-01": 3.0, "2025-02": 2.8, "2025-03": 2.9}, 0.05)))
D = json.load(open(O.OUT, encoding="utf-8"))
raw = open(O.OUT, encoding="utf-8").read()
check("oddsboard.json: under 200 KB, six questions, dated", len(raw) < 200000 and len(D["ask"]) >= 5 and D["asof"] >= "2026-12-26", (len(raw), len(D["ask"])))
check("oddsboard: every share adds to 1 and has its base rate and n", all(abs(sum(a["v"]) - 1) < 0.01 and abs(sum(a["base"]["v"]) - 1) < 0.01 and a["base"]["n"] >= 28 for a in D["ask"]))
check("oddsboard: the record counts add up", all(x["hit"] <= x["n"] for x in D["record"]["by"].values()) and sum(c["n"] for c in D["record"]["cal"]) == D["record"]["prices"])
check("oddsboard: the night before is before the news (no price from the release day)", all(r["k"] == sorted(r["k"], key=lambda k: k[0]) for r in D["settled"]))
MONEY = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|EMA)\b", re.I)
check("oddsboard.json: no money, account or bot word", not MONEY.search(raw), MONEY.search(raw))

# ---- the pages
for hid in ("evals", "oddsboard"):
    h = open(os.path.join(H, hid + ".html"), encoding="utf-8").read()
    js = open(os.path.join(H, "s_%s.js" % hid), encoding="utf-8").read()
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check(hid + ": theme button, back link, own scene, own css", all(x in h for x in ("../theme.js", 'href="../data.html"', "s_%s.js" % hid, "odds.css")))
    check(hid + ": poster on disk", os.path.isfile(os.path.join(H, "poster-%s.jpg" % hid)))
    check(hid + ": no web address, no unseeded random", not re.search(r"https?://", code) and "Math.random" not in code)
    check(hid + ": every slot the page has is filled", all("put('%s'" % k in js for k in re.findall(r'data-k="(\w+)"', h)), [k for k in re.findall(r'data-k="(\w+)"', h) if "put('%s'" % k not in js])
    check(hid + ": no bot or strategy name", not re.search(r"\b(LIT|ATLAS|Zlarior|BLITZ|EMA)\b", h + js))
check("evals: says it is a simulation, in the bar and in the text", "A simulation, no real account" in open(os.path.join(H, "evals.html"), encoding="utf-8").read())
print("\n%s" % ("ALL GOOD" if not bad else "%d FAILED: %s" % (len(bad), bad)))
sys.exit(1 if bad else 0)
