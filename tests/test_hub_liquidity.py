"""Liquidity hub (tools/hubs/build_liquidity.py, grade_liquidity.py, liq_core.py): hub contract, labels, NO LOOK-AHEAD.

  a. labels on hand-made bars (touch, reject, accept, unresolved, the touch bar's own penetration)
  b. levels at the end of session s are identical when every later bar (and every later VXN close) is changed
  c. walk-forward: flipping labels from month M on leaves every earlier month's out-of-sample probabilities identical
  d. build(asof) from the real file == build(asof) from a file whose bars after asof are scrambled
  e. hub contract: keys, <= 40 KB, probabilities in [0, 1], ranked levels, no ids / emails; grade() scores a day
Runs on the last ~430 sessions of data/NQ_5m.csv to stay fast (~1 min).

  python -X utf8 -m tests.test_hub_liquidity
"""
from __future__ import annotations

import json
import os
import re
import sys
import types

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUBS = os.path.join(ROOT, "tools", "hubs")
for p in (ROOT, HUBS):
    if p not in sys.path:
        sys.path.insert(0, p)
import liq_core as C  # noqa: E402
import build_liquidity as BL  # noqa: E402
import grade_liquidity as GL  # noqa: E402

RES = []
NBARS = 430 * 276


def check(name, cond, detail=""):
    RES.append((name, bool(cond)))
    print(("ok   " if cond else "FAIL ") + name + (f"  ({detail})" if detail and not cond else ""))


_FULL = C.load_bars()
SLICE = _FULL.tail(NBARS).reset_index(drop=True)


def sliced_loader(df):
    def load(asof=None, path=None):
        d = df
        if asof is not None:
            d = d[d["time"] + 300 <= int(asof)]
        return d.reset_index(drop=True).copy()
    return load


# ---------------------------------------------------------------------------------------------- a. labels
def test_labels():
    def fake(h, l, c):
        return types.SimpleNamespace(s0=np.array([0]), s1=np.array([len(h)]), h=np.array(h, float), l=np.array(l, float),
                                     c=np.array(c, float))
    lv_up = {"price": 100.0, "side": 1}
    adr = 100.0                                   # X = 10 points
    B = fake([95, 99, 101, 95, 92], [90, 94, 96, 89, 88], [94, 98, 97, 90, 89])
    check("touch then 10 back down = reject", C.label(B, 0, lv_up, 90, adr)[:2] == (1, 1))
    B = fake([95, 101, 111], [90, 94, 100], [94, 100, 110])
    check("touch then 10 through = accept", C.label(B, 0, lv_up, 90, adr)[:2] == (1, 0))
    B = fake([95, 112], [90, 94], [94, 111])
    check("touch bar itself 10 through = accept", C.label(B, 0, lv_up, 90, adr)[:2] == (1, 0))
    B = fake([95, 99.75, 98], [90, 94, 93], [94, 98, 97])
    check("never reached = not touched, no reaction", C.label(B, 0, lv_up, 90, adr)[:2] == (0, None))
    B = fake([95, 100, 103, 104], [90, 94, 95, 96], [94, 99, 101, 102])
    check("touched but unresolved by the end = no reaction label", C.label(B, 0, lv_up, 90, adr)[:2] == (1, None))
    lv_dn = {"price": 50.0, "side": -1}
    B = fake([60, 56, 62], [55, 49, 55], [56, 52, 61])
    check("below: touch then 10 back up = reject", C.label(B, 0, lv_dn, 60, adr)[:2] == (1, 1))
    B = fake([60, 56, 52], [55, 49, 39], [56, 52, 40])
    check("below: 10 through = accept", C.label(B, 0, lv_dn, 60, adr)[:2] == (1, 0))


# ---------------------------------------------------------------------------------------------- b. levels
def scramble(df, after_t, seed=7):
    d = df.copy()
    m = d["time"] >= after_t
    rng = np.random.default_rng(seed)
    k = int(m.sum())
    shift = rng.normal(0, 200, size=k)
    for col in ("open", "high", "low", "close"):
        d.loc[m, col] = d.loc[m, col].to_numpy() + shift
    d.loc[m, "high"] = d.loc[m, ["open", "high", "low", "close"]].max(axis=1) + 30
    d.loc[m, "low"] = d.loc[m, ["open", "high", "low", "close"]].min(axis=1) - 30
    d.loc[m, "volume"] = rng.integers(1, 9000, size=k)
    return d


def test_levels_no_lookahead():
    B = C.Bars(SLICE, C.load_rolls())
    ok_all, n_cmp = True, 0
    for s in (40, 150, 300, len(B.s0) - 3):
        if not B.complete[s] or len(B.rth(s)) < 40:
            continue
        end_t = int(B.t[int(B.s1[s]) - 1] + 300)
        a = C.Levels(B).levels(s)
        B2 = C.Bars(scramble(SLICE, end_t - 300 + 1), C.load_rolls())
        vd, vc = B2.vxn
        B2.vxn = (vd, np.where(vd > B.sday[s], vc * 3.0, vc))        # future VXN closes changed too
        b = C.Levels(B2).levels(s)
        same = json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
        ok_all &= same
        n_cmp += 1
    check(f"levels identical when every later bar / VXN close changes ({n_cmp} sessions)", ok_all and n_cmp >= 3)
    # the scramble really changes later forecasts (the test has teeth)
    s = 300
    end_t = int(B.t[int(B.s1[s]) - 1] + 300)
    B2 = C.Bars(scramble(SLICE, end_t - 300 + 1), C.load_rolls())
    a = C.Levels(B).levels(s + 5)
    b = C.Levels(B2).levels(s + 5)
    check("... and later sessions' levels do change", json.dumps(a, default=str) != json.dumps(b, default=str))


# ---------------------------------------------------------------------------------------------- c. walk-forward
def test_walk_forward():
    B = C.Bars(SLICE, C.load_rolls())
    rows, _ = C.dataset(B)
    r1 = [dict(r) for r in rows]
    C.walk_forward(r1)
    months = sorted(set(C.month_start(r["fday"]) for r in r1 if "p_touch" in r))
    check("walk-forward scores some months", len(months) >= 3, str(months))
    M = months[len(months) // 2]
    r2 = [dict(r) for r in rows]
    for r in r2:
        if r["label_day"] and r["label_day"] >= M and r["touch"] is not None:
            r["touch"] = 1 - r["touch"]
            if r["reject"] is not None:
                r["reject"] = 1 - r["reject"]
    C.walk_forward(r2)
    keys = ("p_touch", "p_touch_base", "p_reject", "p_reject_base")
    early = [(a, b) for a, b in zip(r1, r2) if "p_touch" in a and C.month_start(a["fday"]) <= M]
    late = [(a, b) for a, b in zip(r1, r2) if "p_touch" in a and C.month_start(a["fday"]) > M]
    check("flipping labels from month M on: months <= M identical", early and all(a[k] == b[k] for a, b in early for k in keys))
    check("... later months change", any(abs(a["p_touch"] - b["p_touch"]) > 1e-9 for a, b in late))
    # every scored row's model was trained on labels strictly before its month
    sc = [r for r in r1 if "p_touch" in r]
    check("every scored row's model saw only labels from before its month",
          sc and all(r["train_max_day"] < C.month_start(r["fday"]) for r in sc))


# ---------------------------------------------------------------------------------------------- d. build(asof)
def test_build_asof():
    orig = C.load_bars
    try:
        days = sorted(set(pd.to_datetime(SLICE["time"], unit="s", utc=True).dt.tz_convert(C.NY).dt.strftime("%Y-%m-%d")))
        asof = f"{days[-25]}T11:00"                         # mid-session: the forecast is for an in-progress session
        T = BL.parse_asof(asof)
        C.load_bars = sliced_loader(SLICE)
        h1 = BL.build(asof)
        C.load_bars = sliced_loader(scramble(SLICE, T))
        h2 = BL.build(asof)
        check("build(asof) identical when every bar after asof is scrambled",
              json.dumps(h1, sort_keys=True) == json.dumps(h2, sort_keys=True))
        check("asof stamp = the last closed bar at/before asof", h1["asof"].startswith(days[-25] + "T11:00"), h1["asof"])
        check("in-progress session marks levels hit so far", any("hit_so_far" in x for x in h1["levels"]))
        C.load_bars = sliced_loader(SLICE)
        hub = BL.build(None)
        contract(hub)
        wk = [d for d in days if pd.Timestamp(d).weekday() < 5]   # Sunday-evening bars carry a Sunday date: not a session
        g = GL.grade(wk[-3], full=C.Bars(SLICE, C.load_rolls()))
        check("grade(day) scores a past day", "error" not in g and g["levels"] > 5 and 0 <= g["brier"] <= 1, json.dumps(g)[:300])
        check("grade forecast made at the prior 17:00 ET close", g.get("asof", "").endswith("T17:00:00-0500")
              or g.get("asof", "").endswith("T17:00:00-0400"), g.get("asof"))
    finally:
        C.load_bars = orig


def contract(hub):
    need = ("id", "title", "asof", "headline", "today", "stats", "score", "levels", "src", "method")
    check("hub has every contract key", all(k in hub for k in need), str([k for k in need if k not in hub]))
    check("id = liquidity, src = the builder", hub["id"] == "liquidity" and hub["src"] == "tools/hubs/build_liquidity.py")
    txt = json.dumps(hub, ensure_ascii=False)
    check("hub <= 40 KB", len(txt.encode()) <= 40 * 1024, str(len(txt)))
    check("headline is one plain sentence-ish (< 320 chars)", 20 < len(hub["headline"]) < 320)
    check("today rows k/v/why", hub["today"] and all(set(t) >= {"k", "v", "why"} for t in hub["today"]))
    check("stats rows k/v/n", hub["stats"] and all(set(t) >= {"k", "v", "n"} for t in hub["stats"]))
    sc = hub["score"]
    check("score hits <= tries, has what", 0 <= sc["hits"] <= sc["tries"] and len(sc["what"]) > 20)
    L = hub["levels"]
    check("levels: price/name/kind/p_touch/p_reject", L and all(set(x) >= {"price", "name", "kind", "p_touch", "p_reject"} for x in L))
    check("probabilities in [0, 1]", all(0 <= x["p_touch"] <= 1 and 0 <= x["p_reject"] <= 1 for x in L))
    check("levels ranked by p_touch", all(L[i]["p_touch"] >= L[i + 1]["p_touch"] for i in range(len(L) - 1)))
    check("no emails / account ids", not re.search(r"@|\b(?:MFFU|APEX|acct)[-_ ]?\d{3,}", txt, re.I))
    pd.Timestamp(hub["asof"])                                 # ISO parses


def test_real_hub_file():
    fp = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "liquidity.json")
    if os.path.exists(fp):
        contract(json.load(open(fp, encoding="utf-8")))


def main():
    test_labels()
    test_levels_no_lookahead()
    test_walk_forward()
    test_build_asof()
    test_real_hub_file()
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
