"""Data hub "Economy" (wave 12-26, lane d-macro): jobs, inflation, growth and the Fed's rate as eight cams on one shaft.

  cams     one value a month since January 2021:
           jobs      payrolls added, average of 3 months (thousands); unemployment rate (%)                     BLS
           prices    all prices and prices without food and energy, % against a year earlier                    BLS
           growth    what people buy after inflation, % on a year (BEA); industrial output, % on a year (Federal Reserve G.17);
                     the whole economy, % a year against the quarter before (BEA, the quarter's figure on its 3 months)
           fed       the middle of the Fed's target range at the end of the month                                Federal Reserve
           All are today's official figures: jobs, spending, output and growth get revised, so an old month can differ from its first print.
  way      up / down / flat = the newest figure against 3 months earlier, with a dead band per cam (a description, not a test).
  nq       WRITTEN DOWN BEFORE THE NUMBERS WERE SEEN, 3 questions: NQ over the 20 sessions after the report day's close, when
           (1) 12-month inflation was lower against higher than the month before, (2) the 3-month job average was rising against falling,
           (3) unemployment was lower against higher. Base = every 20-session stretch since the first report. luck = the labels shuffled 4,000 times.

    python -X utf8 tools/hubs/economy_build.py             # BEA only when its file is newer (72 MB), the Fed's G.17 and rate table
    python -X utf8 tools/hubs/economy_build.py --offline   # no network
BLS is NOT asked again here: its one batched request a day belongs to crawler_build.py (research/spiders/cache/bls.json).
Free public sources, no account file, no order. Checked by tests/test_w26_d-macro.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.hubs import macro_core as M  # noqa: E402

OUT = os.path.join(M.HUBS, "economy.json")
START = "2021-01"
#       id        group     name                          unit  dead band for "flat"
CAMS = [("jobs", "jobs", "Jobs added", "k", 20), ("unemp", "jobs", "Unemployment", "%", 0.07), ("cpi", "prices", "Inflation", "%", 0.15), ("core", "prices", "Core inflation", "%", 0.15),
        ("spend", "growth", "Spending", "%", 0.2), ("fact", "growth", "Industrial output", "%", 0.3), ("gdp", "growth", "Whole economy", "%", 0.3), ("rate", "fed", "Fed rate", "%", 0.05)]


def months(a: str, b: str) -> list:
    out = [a]
    while out[-1] < b:
        out.append(M.prev_month(out[-1], -1))
    return out


def rate_by_month(fed: list, ms: list) -> dict:
    out = {}
    for m in ms:
        lv = [r[2] for r in fed if r[0][:7] <= m]
        if lv:
            out[m] = lv[-1]
    return out


def cams(raw: dict, bls: dict) -> tuple:
    pay = bls["pay"]
    add = {m: v - pay[M.prev_month(m)] for m, v in pay.items() if M.prev_month(m) in pay}
    avg3 = {m: round(np.mean([add[M.prev_month(m, i)] for i in range(3)]), 0) for m in add if all(M.prev_month(m, i) in add for i in range(3))}
    s = {"jobs": avg3, "unemp": bls["unemp"], "cpi": M.yoy(bls["cpi"]), "core": M.yoy(bls["core"]), "spend": M.yoy(raw["spend"]), "fact": M.yoy(raw["fact"])}
    s["gdp"] = {"%s-%02d" % (q[:4], 3 * (int(q[6:]) - 1) + i): v for q, v in raw["gdp"].items() for i in (1, 2, 3)}
    end = max(max(x) for x in s.values())
    s["rate"] = rate_by_month(raw["fed"], months(START, end))
    ms = months(START, end)
    out = []
    for cid, grp, name, unit, dead in CAMS:
        v = [None if s[cid].get(m) is None else round(float(s[cid][m]), 2) for m in ms]
        out.append({"id": cid, "g": grp, "name": name, "unit": unit, "v": v, **way(v, dead)})
    return ms, out, avg3


def way(v: list, dead: float) -> dict:
    x = [q for q in v if q is not None]
    i = max(k for k, q in enumerate(v) if q is not None)
    j = max(k for k, q in enumerate(v) if q is not None and k <= i - 3)              # 3 months earlier, or the last figure before that
    d = v[i] - v[j]
    return {"now": v[i], "at": i, "was": v[j], "wasAt": j, "way": "up" if d > dead else "down" if d < -dead else "flat", "lo": min(x), "hi": max(x)}


def after(days: list, px: tuple, n: int = 20) -> dict:
    """% NQ over the n sessions after each day's close (back-adjusted points over the price that really traded: one held contract, rolled)"""
    d, c, raw = px
    idx = {x: i for i, x in enumerate(d)}
    return {q: 100 * (c[idx[q] + n] - c[idx[q]]) / raw[idx[q]] for q in days if q in idx and idx[q] + n < len(c)}


def split(lab: dict, fwd: dict, base: np.ndarray, names: tuple, seed: int) -> dict:
    x = [(lab[d], fwd[d]) for d in sorted(lab) if d in fwd and lab[d] in names]
    w, y = np.array([a for a, _ in x]), np.array([b for _, b in x])
    f = lambda q: {"n": int(q.sum()), "up": round(100 * float(np.mean(y[q] > 0))), "avg": round(float(y[q].mean()), 2)}  # noqa: E731
    gap = float(y[w == names[0]].mean() - y[w == names[1]].mean())
    rng = np.random.default_rng(seed)
    sim = [(lambda p: y[p == names[0]].mean() - y[p == names[1]].mean())(rng.permutation(w)) for _ in range(4000)]
    return {"names": list(names), "a": f(w == names[0]), "b": f(w == names[1]), "gap": round(gap, 2), "p": round(float((1 + np.sum(np.abs(sim) >= abs(gap))) / 4001), 3),
            "base": {"n": len(base), "up": round(100 * float(np.mean(base > 0))), "avg": round(float(base.mean()), 2)}}


def study(bls: dict, avg3: dict) -> dict:
    px, days = M.daily(), M.release_days()
    first = days["cpi"][0]
    lab = {"cpi": {}, "jobs": {}, "unemp": {}}
    inf = {m: round(v, 1) for m, v in M.yoy(bls["cpi"]).items()}

    def word(s, m):
        b = [q for q in sorted(s) if q < m]
        return None if m not in s or not b else "lower" if s[m] < s[b[-1]] else "higher" if s[m] > s[b[-1]] else "same"
    for k, src, name in (("cpi", inf, "cpi"), ("jobs", avg3, "jobs"), ("unemp", bls["unemp"], "jobs")):
        for d in days[name]:
            if d >= px[0][0]:
                lab[k][d] = word(src, M.data_month(name, d))
    start = min(d for q in lab.values() for d in q)
    base = np.array(list(after([d for d in px[0] if d >= start], px).values()))
    out = {k: split(lab[k], after(list(lab[k]), px), base, n, 40 + i) for i, (k, n) in enumerate((("cpi", ("lower", "higher")), ("jobs", ("higher", "lower")), ("unemp", ("lower", "higher"))))}
    out["from"], out["to"] = start, px[0][-1]
    return out


def headline(c: dict, last: int, asof: str) -> str:
    w = {"up": "rising", "down": "slowing", "flat": "steady"}
    j, k = c["jobs"]["now"], last * 1000
    tail = "" if (last >= 0) == (j >= 0) else ", though they %s %s in %s" % ("cut" if last < 0 else "added", "{:,}".format(abs(k)), dt.date.fromisoformat(asof + "-01").strftime("%B"))
    return "Prices are up %.1f%% on a year and %s, unemployment is %.1f%%, and employers %s about %s jobs a month (3-month average)%s." % (
        c["cpi"]["now"], w[c["cpi"]["way"]], c["unemp"]["now"], "add" if j >= 0 else "cut", "{:,}".format(int(abs(j) * 1000)), tail)


def get(raw: dict) -> dict:
    """today's official tables; a source that fails keeps its last good figures"""
    out = dict(raw)
    for key, url, code, size in (("spend", M.BEA % "M", "DPCERX", 1), ("gdp", M.BEA % "Q", "A191RL", 1)):
        try:
            stamp = M.fetch(url, head=True)
            if stamp and stamp == raw.get(key + "_at") and raw.get(key):
                continue
            x = {k: v for k, v in M.parse_bea(M.fetch(url, 300).decode("utf-8", "ignore"), code).items() if k >= "2020"}
            if len(x) > 20:
                out[key], out[key + "_at"] = x, stamp
        except Exception as e:  # noqa: BLE001
            print("BEA %s failed, the last good figures stay:" % key, e)
    try:
        x = {k: v for k, v in M.parse_g17(M.fetch(M.G17).decode("utf-8", "ignore")).items() if k >= "2020"}
        out["fact"] = x if len(x) > 60 else raw.get("fact")
    except Exception as e:  # noqa: BLE001
        print("the Fed's G.17 failed:", e)
    try:
        x = [r for r in M.parse_fed(M.fetch(M.FED).decode("utf-8", "ignore")) if r[0] >= "2020"]
        out["fed"] = x or raw.get("fed")
    except Exception as e:  # noqa: BLE001
        print("the Fed's rate table failed:", e)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); a = ap.parse_args(argv)
    old = M.load(OUT, {}) or {}
    now = dt.datetime.now(dt.timezone.utc); today = now.astimezone(M.ET).date().isoformat()
    raw = old.get("raw") or {}
    if not a.offline:
        raw = get(raw)
    bls = M.bls()
    if not all(raw.get(k) for k in ("spend", "gdp", "fact", "fed")) or not all(bls.get(k) for k in ("pay", "unemp", "cpi", "core")):
        print("a source is missing and there is no last good copy"); return 1
    ms, cs, avg3 = cams(raw, bls)
    by = {c["id"]: c for c in cs}
    by["rate"]["now"], by["rate"]["set"] = raw["fed"][-1][2], raw["fed"][-1][0]       # the rate has no lag: today's own
    add = round(bls["pay"][max(bls["pay"])] - bls["pay"][M.prev_month(max(bls["pay"]))])
    days = M.release_days()
    out = {"id": "economy", "built": now.strftime("%Y-%m-%dT%H:%M:%SZ") if not a.offline else old.get("built"), "asof": ms[-1], "months": ms,
           "src": "Jobs and prices: BLS. Spending and the whole economy: BEA. Industrial output and the target rate: Federal Reserve. NQ futures daily bars",
           "headline": headline(by, add, max(bls["pay"])), "cams": cs, "last_jobs": add, "next": sorted([[d, k] for k in days for d in days[k] if d >= today])[:4], "study": study(bls, avg3), "raw": raw}
    print(out["headline"], "|", M.save(OUT, out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
