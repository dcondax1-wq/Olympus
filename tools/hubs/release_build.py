"""Data hub "Release days" (wave 12-26, lane d-macro): every inflation report, jobs report and Fed decision, and what NQ did.

  events   CPI and jobs 8:30 AM ET, Fed 2:00 PM ET, from Oct 18 2021 (where the NQ 5-minute bars start) to today.
  move     % from the last price before the release (the close of the bar that ends at 8:30 / 2:00) to 5 minutes, 1 hour and 4:00 PM.
  path     the same line every 5 minutes for the first hour, then every 15 minutes to 4 PM.
  other    every other weekday at the same clock time, none of the three that day: the base rate.
WRITTEN DOWN BEFORE THE NUMBERS WERE SEEN, 5 questions:
  1 size    is the median move bigger than on other days?   2 up    does NQ rise more often than on other days?
  3 follow  after the first 5 minutes, does NQ go on the same way to 4 PM (to 1 hour) more often than on other days?
  4 what    does the content matter: inflation (12 months) lower / same / higher than the month before, unemployment lower / same / higher,
            the Fed raised / held / cut?   5 years   is it getting calmer or wilder?
  luck = how often the same number of other days, drawn blind 4,000 times, land as far from the base rate. The page counts every look.
ADDED LATER THE SAME DAY, again written down before its numbers were seen:
  6 surprise  the figure as first printed less what Kalshi's crowd expected (release_crowd.py). Inflation over the month: hotter from +0.05,
            cooler from -0.05; jobs: strong from +30 thousand, weak from -30. Core inflation (no food and energy) the same way as inflation, added after those two were
            seen. Six looks, two for each: does the surprise go with (a) the first 5 minutes and
            (b) the rest of the day, 5 minutes to 4 PM? luck = the surprises shuffled among the days 4,000 times.

    python -X utf8 tools/hubs/release_build.py             # the Fed's rate table -> nq/hubs/release.json
    python -X utf8 tools/hubs/release_build.py --offline   # no network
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

OUT = os.path.join(M.HUBS, "release.json")
AT = {"cpi": 510, "jobs": 510, "fed": 840}
SPAN = ("m5", "h1", "day")
END = 960


def line(bars: dict, t0: int) -> dict | None:
    """% from the price just before t0; None when the price before or 5 minutes after is missing"""
    p0 = bars.get(t0 - 5)
    if not p0 or t0 not in bars:
        return None
    at = lambda m: round(100 * (bars[m - 5] / p0 - 1), 3) if (m - 5) in bars else None  # noqa: E731  (the bar that ENDS at m)
    mins = list(range(t0 + 5, t0 + 61, 5)) + list(range(t0 + 75, END + 1, 15))
    return {"m5": at(t0 + 5), "h1": at(t0 + 60), "day": at(END), "path": [at(m) for m in mins]}


def grid(t0: int) -> list:
    return [m - t0 for m in list(range(t0 + 5, t0 + 61, 5)) + list(range(t0 + 75, END + 1, 15))]


def med(a) -> float:
    return float(np.median(np.abs(a)))


def upshare(a) -> float:
    a = np.asarray(a); return float(np.mean(a > 0) + 0.5 * np.mean(a == 0))      # an unchanged price counts half


def calm(days: list, base: list, bars: dict, t0: int) -> list:
    """how many times the usual size each 5 minutes is, for the first two hours (or to 4 PM)"""
    out = []
    for m in range(t0, min(t0 + 120, END), 5):
        f = lambda ds: [abs(100 * (bars[d][m] / bars[d][m - 5] - 1)) for d in ds if m in bars[d] and m - 5 in bars[d]]  # noqa: B023,E731
        out.append(round(float(np.median(f(days)) / np.median(f(base))), 1))
    return out


def first_minute(days: dict, last: str) -> dict:
    """2026 only (1-minute bars): the size of the first minute against the first five"""
    one, out = M.read_bars("NQ", 505, 850, "1m"), {}
    for k, t in AT.items():
        r = [(100 * (b[t] / b[t - 1] - 1), 100 * (b[t + 4] / b[t - 1] - 1)) for d in days[k] if d <= last and (b := one.get(d)) and all(q in b for q in (t - 1, t, t + 4))]
        if len(r) >= 5:
            out[k] = {"n": len(r), "m1": round(med([x[0] for x in r]), 3), "m5": round(med([x[1] for x in r]), 3), "same": sum(x * y > 0 for x, y in r)}
    return out


def goes_on(rows: list, end: str) -> np.ndarray:
    """1 when the move after the first 5 minutes goes the same way as the first 5 minutes"""
    r = [(x["m5"], x[end] - x["m5"]) for x in rows if x["m5"] and x[end] is not None and x[end] != x["m5"]]
    return np.array([1.0 if a * b > 0 else -1.0 for a, b in r])


def stat(rows: list, other: list, seed: int) -> dict:
    out = {}
    for i, s in enumerate(SPAN):
        a = np.array([r[s] for r in rows if r[s] is not None]); b = np.array([r[s] for r in other if r[s] is not None])
        if len(a) < 5:
            out[s] = {"n": len(a)}; continue
        out[s] = {"n": len(a), "size": round(med(a), 3), "size0": round(med(b), 3), "pSize": M.luck(med(a), b, len(a), med, seed + i),
                  "up": round(100 * upshare(a)), "up0": round(100 * upshare(b)), "pUp": M.luck(upshare(a), b, len(a), upshare, seed + 10 + i),
                  "avg": round(float(a.mean()), 3), "avg0": round(float(b.mean()), 3), "n0": len(b), "big": round(float(np.max(np.abs(a))), 2)}
    for i, s in enumerate(("h1", "day")):
        a, b = goes_on(rows, s), goes_on(other, s)
        if len(a) >= 5:
            out["on_" + s] = {"n": len(a), "yes": round(100 * upshare(a)), "yes0": round(100 * upshare(b)), "p": M.luck(upshare(a), b, len(a), upshare, seed + 20 + i)}
    return out


def content(kind: str, day: str, bls: dict, fed: list) -> dict:
    """what the report said, from today's official tables: k = lower / same / higher (raised / held / cut)"""
    if kind == "fed":
        d1 = (dt.date.fromisoformat(day) + dt.timedelta(days=2)).isoformat()
        hit = [r for r in fed if day <= r[0] <= d1]
        lv = [r for r in fed if r[0] <= d1]
        return {"k": "raised" if hit and hit[-1][1] > 0 else "cut" if hit and hit[-1][1] < 0 else "held", "v": lv[-1][2] if lv else None, "c": hit[-1][1] if hit else 0}
    m = M.data_month(kind, day)
    s = M.yoy(bls.get("cpi", {})) if kind == "cpi" else bls.get("unemp", {})
    s = {q: round(v, 1) for q, v in s.items()}                         # one decimal, as published
    before = [q for q in sorted(s) if q < m]
    if m not in s or not before:
        return {"k": None, "v": None}
    a, b = s[m], s[before[-1]]
    o = {"k": "lower" if a < b else "higher" if a > b else "same", "v": a, "p": b, "m": m}
    if kind == "jobs":
        pay = bls.get("pay", {}); pm = M.prev_month(m)
        o["jobs"] = round(pay[m] - pay[pm]) if m in pay and pm in pay else None
    return o


def study(ev: list, other: dict) -> dict:
    out = {}
    for j, k in enumerate(("cpi", "jobs", "fed")):
        rows, base = [e for e in ev if e["k"] == k], other[AT[k]]
        o = stat(rows, base, 100 * (j + 1))
        o["n"], o["from"], o["to"] = len(rows), rows[0]["d"], rows[-1]["d"]
        o["what"] = {}
        for i, w in enumerate(("raised", "held", "cut") if k == "fed" else ("lower", "same", "higher")):
            q = [e for e in rows if e["c"].get("k") == w]
            d = [e["day"] for e in q if e["day"] is not None]; b = np.array([e["day"] for e in base if e["day"] is not None])
            m5 = [e["m5"] for e in q]; b5 = np.array([e["m5"] for e in base])
            o["what"][w] = {"n": len(q)} if len(d) < 5 else {"n": len(q), "nd": len(d), "up5": round(100 * upshare(m5)), "p5": M.luck(upshare(m5), b5, len(m5), upshare, 700 + 10 * j + i),
                            "up": round(100 * upshare(d)), "avg": round(float(np.mean(d)), 2), "p": M.luck(upshare(d), b, len(d), upshare, 800 + 10 * j + i)}
        o["years"] = []
        for y in sorted({e["d"][:4] for e in rows}):
            a, b = [e["m5"] for e in rows if e["d"][:4] == y], [e["m5"] for e in base if e["d"][:4] == y]
            o["years"].append([int(y), len(a), round(med(a), 3), round(med(b), 3) if b else None])
        out[k] = o
    return out


NEWQ = "2023-01-01"                                        # reports before this day were fetched after the lean-back question was written down
STEP = {"cpi": 0.05, "core": 0.05, "jobs": 30}


def surprise(ev: list, crowd: dict) -> dict:
    out, rng = {}, np.random.default_rng(626)
    for k, step in STEP.items():
        rows = []
        for e in ev:
            kind = "cpi" if k == "core" else k                                # core inflation comes in the same report
            c = (crowd.get(k) or {}).get(M.data_month(kind, e["d"])) if e["k"] == kind else None
            if c and c["exp"] is not None and c["first"] is not None and c["closed"][:10] == e["d"]:          # the crowd's market shut that very morning
                s = c["first"] - c["exp"]
                e["sc" if k == "core" else "s"] = [c["exp"], c["first"], round(s, 3)]
                rows.append((round(s, 3), e["m5"], None if e["day"] is None else e["day"] - e["m5"], e["day"], e["d"]))
        if len(rows) < 20:
            out[k] = {"n": len(rows)}; continue
        o = {"n": len(rows), "miss": round(float(np.median([abs(q[0]) for q in rows])), 3)}
        for name, f in (("hot", lambda v: v >= step), ("in", lambda v: -step < v < step), ("cool", lambda v: v <= -step)):
            q = [w for w in rows if f(w[0])]; d = [w for w in q if w[2] is not None]
            o[name] = {"n": len(q)} if len(d) < 5 else {"n": len(q), "nd": len(d), "up5": round(100 * upshare([w[1] for w in q])), "avg5": round(float(np.mean([w[1] for w in q])), 2),
                       "size5": round(med([w[1] for w in q]), 2), "rest": round(100 * upshare([w[2] for w in d])), "avgRest": round(float(np.mean([w[2] for w in d])), 2), "day": round(100 * upshare([w[3] for w in d]))}
        rank = lambda v: np.argsort(np.argsort(v)).astype(float)  # noqa: E731
        # does the day lean back? + = from 5 minutes to 4 PM NQ went against the surprise's first push. SEEN IN THE DATA FIRST on the reports from
        # 2023 on; the reports before 2023 were fetched only after the question was written down (ledger: prereg), so "old" is the honest test
        def back(q):
            a = np.array([(1 if w[0] > 0 else -1) * w[2] for w in q if abs(w[0]) >= step and w[2] is not None])
            if len(a) < 5:
                return {"n": len(a)}
            flip = np.abs((a * rng.choice([-1, 1], (4000, len(a)))).mean(1))
            return {"n": len(a), "yes": int(np.sum(a > 0)), "avg": round(float(a.mean()), 2), "p": round(float((1 + np.sum(flip >= abs(a.mean()))) / 4001), 3)}
        new, was = [w for w in rows if w[4] >= NEWQ], [w for w in rows if w[4] < NEWQ]
        o["back"], o["old"] = back(new), {"n": len(was), "back": back(was), "cool": [sum(w[1] > 0 for w in was if w[0] <= -step), sum(w[0] <= -step for w in was)],
                                          "hot": [sum(w[1] > 0 for w in was if w[0] >= step), sum(w[0] >= step for w in was)]}
        # the same groups again in two halves of the years: times up after 5 minutes, of how many
        o["halves"] = [[lab, *[[sum(w[1] > 0 for w in q), len(q)] for q in ([w for w in rows if lo <= w[4][:4] <= hi and w[0] >= step], [w for w in rows if lo <= w[4][:4] <= hi and w[0] <= -step])]]
                       for lab, lo, hi in (("to 2024", "2021", "2024"), ("2025-26", "2025", "2026"))]
        for name, i in (("r5", 1), ("rRest", 2)):
            q = [w for w in rows if w[i] is not None]; a, b = rank([w[0] for w in q]), rank([w[i] for w in q])
            c = float(np.corrcoef(a, b)[0, 1]); sim = [np.corrcoef(rng.permutation(a), b)[0, 1] for _ in range(4000)]
            o[name] = {"r": round(c, 2), "p": round(float((1 + np.sum(np.abs(sim) >= abs(c))) / 4001), 4)}
        out[k] = o
    return out


def looks(st: dict) -> tuple:
    """every luck number on the page except the sizes, and how many are under 5%"""
    p = [v[q] for k in st for s, v in st[k].items() if isinstance(v, dict) and s != "what" for q in ("pUp", "p") if q in v]
    p += [v[q] for k in st for v in st[k]["what"].values() for q in ("p5", "p") if q in v]
    return len(p), sum(x < 0.05 for x in p), min(p)


def headline(st: dict) -> str:
    c, j, f = (st[k]["m5"] for k in ("cpi", "jobs", "fed"))
    return "In the first 5 minutes NQ moves about %.0f times its usual size on inflation days, %.0f times on jobs days and %.0f times on Fed days." % (c["size"] / c["size0"], j["size"] / j["size0"], f["size"] / f["size0"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); a = ap.parse_args(argv)
    old = M.load(OUT, {}) or {}
    now = dt.datetime.now(dt.timezone.utc); today = now.astimezone(M.ET).date().isoformat()
    fed = old.get("rate") or []
    if not a.offline:
        try:
            fed = [r for r in M.parse_fed(M.fetch(M.FED).decode("utf-8", "ignore")) if r[0] >= "2020"] or fed
        except Exception as e:  # noqa: BLE001  (the last good table stays)
            print("the Fed's page failed, the last good rates stay:", e)
        try:                                                                   # what the crowd expected: nothing else runs this at night
            from tools.hubs import release_crowd
            release_crowd.refresh()
        except Exception as e:  # noqa: BLE001  (the last good crowd file stays)
            print("the crowd's numbers failed, the last good ones stay:", e)
    if not fed:
        print("no Fed rate table on file"); return 1
    days, bars, bls = M.release_days(), M.read_bars("NQ", 500, 959), M.bls()
    first, last = min(bars), max(bars)
    ev = []
    for k in ("cpi", "jobs", "fed"):
        for d in days[k]:
            if first <= d <= last and d in bars:
                x = line(bars[d], AT[k])
                if x:
                    ev.append({"k": k, "d": d, **x, "c": content(k, d, bls, fed)})
    ev.sort(key=lambda e: (e["d"], AT[e["k"]]))
    busy = {d for v in days.values() for d in v}
    other = {t: [dict(x, d=d) for d, b in bars.items() if d not in busy and (x := line(b, t)) and x["h1"] is not None and x["day"] is not None] for t in (510, 840)}
    st = study(ev, other)
    for k, o in st.items():
        ds = [e["d"] for e in ev if e["k"] == k]
        o["calm"] = calm(ds, [e["d"] for e in other[AT[k]]], bars, AT[k])
        # the same up share again in the two halves of the years
        o["halves"] = [[lab, *[[len(q), round(100 * upshare(q))] for q in ([e[s] for e in ev if e["k"] == k and lo <= e["d"][:4] <= hi and e[s] is not None] for s in SPAN)]] for lab, lo, hi in (("2021-23", "2021", "2023"), ("2024-26", "2024", "2026"))]
    m1 = first_minute(days, last)
    crowd = M.load(os.path.join(M.HERE, "release_crowd.json"), {}) or {}
    sur = surprise(ev, crowd)
    ahead = {k: q for k, q in (crowd.get("next") or {}).items() if q["day"] >= today}
    n, hit, best = looks(st)
    nxt = sorted([[d, k] for k, v in days.items() for d in v if d >= today])[:8]
    out = {"id": "release", "built": now.strftime("%Y-%m-%dT%H:%M:%SZ") if not a.offline else old.get("built"), "asof": ev[-1]["d"], "bars_to": last,
           "src": "Dates: bls.gov, the White House budget office's yearly schedule, federalreserve.gov. Numbers: BLS and the Federal Reserve. NQ futures 5-minute bars",
           "headline": headline(st), "at": AT, "grid": {"am": grid(510), "fed": grid(840)}, "looks": [n, hit, best], "study": st, "m1": m1, "surprise": sur, "crowd_next": ahead, "level": round(M.daily()[1][-1]), "next": nxt, "rate": fed,
           "events": [[e["k"], e["d"], e["m5"], e["h1"], e["day"], e["c"], e["path"], e.get("s"), e.get("sc")] for e in ev]}
    print(out["headline"], "|", M.save(OUT, out), "bytes,", len(ev), "releases; looks", out["looks"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
