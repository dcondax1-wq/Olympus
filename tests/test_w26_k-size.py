"""Bet size (research/kalshi26/k-size): the fee, the exact race, the page module against python, and the plain no-edge truth. No network, about 15 s.
   python -m pytest -q tests/test_w26_k-size.py"""
import json
import math
import os
import subprocess
import sys
from decimal import Decimal

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "research", "kalshi26", "k-size")
sys.path[:0] = [ROOT, HERE]
import world as W  # noqa: E402
from kalshilab.pricing import FeeModel  # noqa: E402
from kalshilab import config, risk  # noqa: E402
from kalshilab.models import clock  # noqa: E402

with open(os.path.join(HERE, "results.json"), encoding="utf-8") as fh:
    RES = json.load(fh)


def js(expr):
    code = f"import * as S from {json.dumps('file://' + os.path.join(HERE, 'size.js'))};console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=50)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_fee_is_kalshis_to_the_last_digit():
    ps, ns = [0.03, 0.41, 0.47, 0.5, 0.53, 0.58, 0.7, 0.97], [1, 2, 3, 7, 14, 36, 257, 9999]
    for step in ("0.0001", "0.01"):
        m = FeeModel(precision=Decimal(step))
        want = [[float(m.order_fee([(str(p), n)])) for n in ns] for p in ps]
        assert np.allclose(want, js(f"{ps}.map(p=>{ns}.map(n=>S.fee(p,n,{{step:{step}}})))"), atol=1e-9)
        assert np.allclose(want, [[float(W.fee(n, p, float(step))) for n in ns] for p in ps], atol=1e-9)


def test_race_agrees_everywhere():
    for w, bal, n in ((.53, 100, 1), (.59, 100, 3), (.65, 1000, 36), (.53, 1000, 182)):
        a = [100 * v for v in W.flat_race(w, bal, n, 156 * W.WEEK)]
        b = js(f"S.race({{win:{w},balance:{bal},count:{n}}})")
        assert np.allclose(a, [b["doubled"], b["halved"], b["neither"]], atol=1e-6)
        assert abs(sum(a) - 100) < 1e-6
    # a simulated run of the study lands on the exact answer
    for w in ("0.53", "0.59"):
        ex, sim = RES["race"]["100"][0]["by"][w], RES["play"]["100"][w]["one"]["156"]
        assert abs(ex["doubled"] - sim["doubled"]) < 2.5 and abs(ex["halved"] - sim["halved"]) < 2.5


def test_race_by_hand():
    # 60 contracts from $100: one loss costs 32.86 (67.1 left), one win adds 27.1. Morning bet, then the pair.
    w, c = 0.6, W.PRICE + float(W.fee(60)) / 60
    both = w * w + W.PHI * w * (1 - w)
    split, none = 2 * (w - both), 1 - 2 * w + both
    end = lambda k, t: 100 + 60 * (k - c * t)  # noqa: E731
    assert end(0, 1) > 50 and end(1, 1) < 200 and end(1, 3) > 50 >= end(0, 3) and end(3, 3) < 200
    assert np.allclose(W.flat_race(w, 100, 60, 3), [0, (1 - w) * none, 1 - (1 - w) * none]) and split > 0


def test_no_edge_is_a_loser_at_every_size():
    for s in ("100", "1000"):
        for rule, v in RES["play"][s]["0.53"].items():
            x = v["156"]
            if x["staked"]:
                assert -0.040 < x["per_dollar"] < -0.028, (s, rule)      # the fee, whatever the size
                assert x["mean"] < float(s) and x["mid"] < float(s) and x["doubled"] < 100 / 3 + 1
    for n in (1, 9, 18, 36):
        up, down, _ = W.flat_race(W.PRICE, 100, n, 3000)
        assert up < down and up < 1 / 3 + .02
    line = js("S.noEdge()")
    assert "No size makes that a winner" in line and "3.2c" in line


def test_belief_and_evidence():
    real, win = W.posterior(W.WON / W.N * W.news(), W.news())
    b = js("[S.belief(45,69),S.belief(0,0),S.belief(30,60),S.belief(5,3)]")
    assert math.isclose(b[0]["real"], float(real), rel_tol=1e-9) and math.isclose(b[0]["win"], float(win), rel_tol=1e-9)
    assert abs(b[1]["real"] - .5) < 1e-12 and b[2]["real"] < b[1]["real"] and b[3]["real"] is None
    e = js("[[45,69],[20,60],[80,100],[1,1]].map(a=>S.evidence(...a))")
    assert [x["state"] for x in e] == ["open", "stop", "go", "open"]
    assert all(x["stopAt"] < x["goAt"] for x in e)
    r = js("[Array(120).fill({won:true}).concat(Array(60).fill({won:false})), Array(40).fill({won:true}), []].map(x=>S.watch(x).stop)")
    assert r == [True, False, False]


def test_contracts_says_no_when_it_should():
    z = js("[{balance:100,won:45,bets:69},{balance:1000,won:45,bets:69},{balance:99,won:45,bets:69},{balance:79,peak:100,won:45,bets:69},{balance:1000,won:300,bets:450},{balance:1000,won:300,bets:450,depth:12},"
           "{balance:1000,won:45,bets:69,price:.59},{balance:1000,won:20,bets:60},{balance:NaN},{}].map(S.contracts)")
    assert [x["count"] for x in z] == [1, 10, 0, 0, 20, 3, 0, 0, 0, 0]
    assert abs(z[0]["dollars"] - .5475) < 1e-9 and z[4]["pct"] <= 1.2 and all(x["why"] for x in z)
    # a loss never raises the next bet
    seq = js("[1000,950,900,850,801].map(b=>S.contracts({balance:b,peak:1000,won:45,bets:69}).count)")
    assert seq == sorted(seq, reverse=True)


def test_road_matches_the_study():
    r = js("[.53,.59].map(w=>S.road({win:w,balance:100,count:1,stop:0,paths:3000}))")
    for x, w in zip(r, ("0.53", "0.59")):
        y = RES["play"]["100"][w]["one"]["52"]
        assert abs(x["mid"][-1] - y["mid"]) < 2 and abs(x["bad"][-1] - y["p5"]) < 3 and abs(x["fallMid"] - y["dd_mid"]) < 2
        assert x["kind"] == "simulated"
    assert js("S.needed(.53)") is None and abs(js("S.needed(.65)")["bets"] / RES["needed"]["beats_the_price"]["0.65"]["bets"] - 1) < .08


def test_the_house_rule_bets_the_clock_at_its_usual_price_since_clock_2():
    """Found 12-26: the clock's range is as wide as if its estimate had not been halved, so the house rule sized it at zero over 50c. Fixed by k-cap (clock-2): the range is halved too."""
    pol, (fair, lo, _) = config.load()["policy"], clock.prob()
    n = lambda q, low: risk.size(dict(fair=fair, lo=low, cost=q + float(W.fee(1, q)), level=3, event="e", group="g", category="c"), risk.Portfolio(1000, 1000, 1000), pol)["count"]  # noqa: E731
    old = fair - 2 * (fair - lo)
    assert n(.53, old) == 0 and n(.51, old) == 0 and n(.49, old) > 0
    assert n(.53, lo) > 0


def test_worse_worlds():
    with open(os.path.join(HERE, "stress.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    runs = [w for q in d["play"].values() for s in q.values() for w in s.values()] + list(d["no_edge"].values())
    assert len(runs) == 16 and all(w["guard"]["156"]["halved"] == 0 for w in runs)
    assert all(v["156"]["mean"] < float(s) for s, w in d["no_edge"].items() for v in w.values())     # no edge: every size loses on average
    # the plain world of stress.py is the world of study.py
    import stress
    a = stress.play(100, true=0.06, weeks=52, paths=3000)["one"]["52"]
    b = RES["play"]["100"]["0.59"]["one"]["52"]
    assert abs(a["mid"] - b["mid"]) < 2 and abs(a["p5"] - b["p5"]) < 3
    assert stress.play(100, true=0.0, weeks=52, paths=500)["guard"]["52"]["mean"] < 100


def test_replay_is_the_recorded_days():
    import replay
    with open(os.path.join(HERE, "replay.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    rs = replay.bets()
    assert (d["bets"], d["won"]) == (len(rs), sum(r["won"] for r in rs)) and str(rs[0]["day"]) >= "2026-11-19"
    end = 100 + sum(r["won"] - r["price"] - float(W.fee(1, r["price"])) for r in rs)          # 1 contract always, by hand
    assert abs(d["play"]["100"]["one"]["end"] - end) < .01 and d["play"]["100"]["house"]["bets"] == 21


def test_bets_that_move_together():
    import study
    for w in (.57, .59, .61):                                  # the exact best pair against the short formula
        k = float(study.kelly(w))
        assert abs(study.pair_kelly(w) / k - js("S.crowd(2)")) < .02
    assert js("[S.crowd(1),S.crowd(5,.25)]") == [1, .5]


def test_module_is_pure():
    with open(os.path.join(HERE, "size.js"), encoding="utf-8") as fh:
        s = fh.read()
    for bad in ("localStorage", "fetch(", "document", "window", "import "):
        assert bad not in s


if __name__ == "__main__":                              # the area runner starts suites as modules: without this nothing would run
    import pytest
    sys.exit(pytest.main(["-q", __file__]))
