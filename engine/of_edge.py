"""Order-flow EDGE pack (wave1211 lane of-edge, 2026-12-10), PRE-REGISTERED in research/wave1211/of-edge/DESIGN.md before any
result. FROZEN: engine/of_edge_night.py records this file's sha256 (FROZEN_SHA); a change here resets the PC's cache and must be a
new pre-registration. READ-ONLY + PAPER: pure functions over 5m order-flow summary bars; never trades, sizes, arms or routes.

Part 1 - order flow at every LIT / ATLAS backtest entry (ledger research/wave1211/of-edge/entries.json, frozen): six features from
the 5m bars CLOSED before the entry, each YES / NO with the trade's direction d; diff = mean R (YES) - mean R (NO), permutation p,
Holm over 6; LEAD = n >= 20 each side, Holm p < 0.05, same sign in both halves and in LIT and ATLAS.
  D1 last bar's delta with d | D6 last 6 bars' delta with d | GS Globex-session CVD (from 18:00 ET) with d |
  AB absorption: last 3 bars' delta against d while price did not follow it | LL last 6 bars' b20 with d |
  EF effort: last 3 bars' volume >= 1.5 x the median 3-bar volume of the 24 bars before them.
Part 2 - six HC / DF continuation variants (mechanics = engine/of_candidates, frozen): HS breadth, HT tight stop, HO overnight
flow agrees, H2 second hour, DH DF with the first-hour flow, HE no target (15:55 close). Verdict as engine/of_cont: outside SAMPLE,
>= 30 trades, PF >= 1.3, net > 0, both 2026 halves >= 0, mean R > its base (HC; DF for DH).

    python -X utf8 -m engine.of_edge <days_dir>          # the whole pack on a summary folder (prints JSON)
"""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np

from . import of_candidates as C

TICK, PV, COST = C.TICK, C.PV, C.COST
FEATS = ("D1", "D6", "GS", "AB", "LL", "EF")
VARS = ("HS", "HT", "HO", "H2", "DH", "HE")
BASE = {"HS": "HC", "HT": "HC", "HO": "HC", "H2": "HC", "DH": "DF", "HE": "HC"}
CAPS = {"HS": 200.0, "HT": 120.0, "HO": 200.0, "H2": 200.0, "DH": 80.0, "HE": 200.0}
SAMPLE = C.SAMPLE                                   # 2026-09-27..11-26: the cloud's 53 days, in-sample forever
HALF = "2026-07-01"
HALVES = (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"))
MIN_OOS, MIN_PF, MIN_SIDE, ALPHA = 30, 1.3, 20, 0.05
DRAWS, SEED = 2000, 1211
V = 1
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "research", "wave1211", "of-edge", "entries.json")


# ------------------------------------------------------------------------------------------------ part 1: features at entries
def load_entries(path: str = LEDGER) -> list:
    with open(path, encoding="utf-8") as fh:
        return list(json.load(fh)["trades"])


def et_day(ts: int) -> str:
    from zoneinfo import ZoneInfo
    return dt.datetime.fromtimestamp(int(ts), ZoneInfo("America/New_York")).date().isoformat()


def globex_start(ts: int) -> int:
    """The latest 18:00 ET at or before ts."""
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    x = dt.datetime.fromtimestamp(int(ts), et)
    d = x.date() if x.hour >= 18 else x.date() - dt.timedelta(days=1)
    return int(dt.datetime(d.year, d.month, d.day, 18, 0, tzinfo=et).timestamp())


def arrays(B) -> dict:
    return {k: B[k].values.astype(float) for k in ("t", "o", "h", "l", "c", "vol", "delta", "b20")}


def features(A: dict, entry_t: int, d: int) -> dict | None:
    """The six features of one entry from the bars closed before it (bar open t + 300 <= entry_t). None = no data."""
    T = A["t"]
    k = int(np.searchsorted(T + 300, entry_t, side="right"))
    if k < 27 or T[k - 1] + 300 < entry_t - 600 or T[k - 27] < entry_t - 86400:
        return None
    D, b20, vol = A["delta"][:k], A["b20"][:k], A["vol"][:k]
    g0 = globex_start(entry_t)
    gs = float(D[T[:k] >= g0].sum())
    d3 = float(D[-3:].sum())
    med = float(np.median(vol[-27:-3]))
    return {"D1": bool(D[-1] * d > 0), "D6": bool(D[-6:].sum() * d > 0), "GS": bool(gs * d > 0),
            "AB": bool(d3 * d < 0 and (A["c"][k - 1] - A["o"][k - 3]) * d >= 0),
            "LL": bool(b20[-6:].sum() * d > 0), "EF": bool(vol[-3:].sum() >= 1.5 * 3 * med)}


def usd(e: dict) -> float:
    return float(e["pts"]) * PV - COST


def _perm_p(r: np.ndarray, y: np.ndarray, draws: int = DRAWS, seed: int = SEED) -> float | None:
    if y.sum() == 0 or (~y).sum() == 0:
        return None
    obs = abs(r[y].mean() - r[~y].mean())
    rng = np.random.default_rng(seed)
    hit = 0
    for _ in range(draws):
        p = rng.permutation(y)
        if abs(r[p].mean() - r[~p].mean()) >= obs - 1e-12:
            hit += 1
    return round(hit / draws, 4)


def holm(ps: dict) -> dict:
    """{key: p or None} -> Holm-adjusted p (None stays None)."""
    ks = sorted((k for k, p in ps.items() if p is not None), key=lambda k: ps[k])
    m, out, run = len(ks), {k: None for k in ps}, 0.0
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = round(run, 4)
    return out


def _side(rows: list) -> dict:
    if not rows:
        return {"n": 0, "mean_R": None, "usd": 0}
    return {"n": len(rows), "mean_R": round(float(np.mean([e["R"] for e in rows])), 3), "usd": round(sum(usd(e) for e in rows)),
            "win": round(sum(1 for e in rows if e["pts"] > 0) / len(rows), 3)}


def feat_stats(rows: list, f: str, p: bool = True) -> dict:
    yes, no = [e for e in rows if e["F"][f]], [e for e in rows if not e["F"][f]]
    Y, N = _side(yes), _side(no)
    out = {"yes": Y, "no": N, "diff": None if (Y["mean_R"] is None or N["mean_R"] is None) else round(Y["mean_R"] - N["mean_R"], 3)}
    if p:
        out["p"] = _perm_p(np.array([e["R"] for e in rows], float), np.array([bool(e["F"][f]) for e in rows]))
    return out


def eval_entries(rows: list) -> dict:
    """rows = ledger entries with "F" (features) filled, outside SAMPLE already removed by the caller when wanted."""
    def _sg(x):
        return 0 if x is None else (1 if x > 0 else -1 if x < 0 else 0)
    groups = {"ALL": rows, "LIT": [e for e in rows if e["strat"] == "LIT"], "ATLAS": [e for e in rows if e["strat"] == "ATLAS"]}
    out = {"n": len(rows), "groups": {g: {"n": len(r), "mean_R": _side(r)["mean_R"], "usd": _side(r)["usd"]} for g, r in groups.items()}}
    res = {}
    for f in FEATS:
        a = feat_stats(rows, f)
        a["LIT"] = feat_stats(groups["LIT"], f, p=False)
        a["ATLAS"] = feat_stats(groups["ATLAS"], f, p=False)
        a["h1"] = feat_stats([e for e in rows if e["day"] < HALF], f, p=False)
        a["h2"] = feat_stats([e for e in rows if e["day"] >= HALF], f, p=False)
        res[f] = a
    hp = holm({f: res[f]["p"] for f in FEATS})
    for f in FEATS:
        a = res[f]
        a["p_holm"] = hp[f]
        s = _sg(a["diff"])
        a["verdict"] = "lead" if (a["yes"]["n"] >= MIN_SIDE and a["no"]["n"] >= MIN_SIDE and hp[f] is not None and hp[f] < ALPHA
                                  and s != 0 and all(_sg(a[k]["diff"]) == s for k in ("h1", "h2", "LIT", "ATLAS"))) else "none"
    out["F"] = res
    return out


# ------------------------------------------------------------------------------------------------ part 2: continuation variants
def sessions(B) -> list:
    """engine/of_candidates.sessions + "on_cvd" (summed delta of the 15.5 h before 09:30, the same window as ONH / ONL)."""
    S = C.sessions(B)
    T, D = B.t.values, B.delta.values.astype(float)
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    for s in S:
        y, m, d = (int(x) for x in s["date"].split("-"))
        t0 = int(dt.datetime(y, m, d, 9, 30, tzinfo=et).timestamp())
        s["on_cvd"] = float(D[(T < t0) & (T >= t0 - int(15.5 * 3600))].sum())
    return S


def trade_nt(s, j, d, stop, cap, name):
    """engine/of_candidates.trade without a target: the stop, else out at the 15:55 close."""
    if j >= len(s["o"]):
        return None
    e = s["o"][j]
    risk = (e - stop) * d
    if not (3 <= risk <= cap):
        return None
    px, how = s["c"][-1], "close"
    for i in range(j, len(s["o"])):
        if (s["l"][i] <= stop) if d > 0 else (s["h"][i] >= stop):
            px, how = stop, "stop"
            break
    u = (px - e) * d * PV - COST
    return dict(c=name, date=s["date"], dir=d, entry=e, stop=stop, risk_pts=risk, exit=how, usd=u, R=u / (risk * PV))


def hc_dir(s) -> int:
    o, c, D, hm = s["o"], s["c"], s["delta"], s["hm"]
    if len(o) <= 12 or hm[11] != 1025:
        return 0
    px, cv = c[11] - o[0], D[:12].sum()
    if px == 0 or cv == 0 or (cv > 0) != (px > 0):
        return 0
    return 1 if px > 0 else -1


def _df_with(s, want: int):
    """The first engine/of_candidates DF event whose flip bar is 10:30-14:55 and whose direction is `want`."""
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    for j in range(1, len(o) - 1):
        if not (1030 <= hm[j] <= 1455):
            continue
        for nm, lv in s["lv"].items():
            if lv is None:
                continue
            hi = nm in ("pdh", "onh")
            for m in range(max(1, j - 3), j):
                crossed = (h[m] > lv and h[:m].max() <= lv) if hi else (l[m] < lv and l[:m].min() >= lv)
                if not crossed:
                    continue
                d = -1 if hi else 1
                if d == want and ((c[j] < lv) if hi else (c[j] > lv)) and D[j] * d > 0:
                    ext = h[m:j + 1].max() if d < 0 else l[m:j + 1].min()
                    return C.trade(s, j + 1, d, (ext + TICK) if d < 0 else (ext - TICK), CAPS["DH"], "DH")
    return None


def day(s: dict) -> dict:
    """One session -> {name: trade or None} for the 6 variants and the 2 bases (HC, DF: engine/of_candidates.signal)."""
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    out = {"HC": C.signal("HC", s), "DF": C.signal("DF", s)}
    out.update({k: None for k in VARS})
    d = hc_dir(s)
    if not d:
        return out
    st0 = (float(l[:12].min()) - TICK) if d > 0 else (float(h[:12].max()) + TICK)
    if int(np.sum(D[:12] * d > 0)) >= 8:
        out["HS"] = C.trade(s, 12, d, st0, CAPS["HS"], "HS")
    out["HT"] = C.trade(s, 12, d, (float(l[6:12].min()) - TICK) if d > 0 else (float(h[6:12].max()) + TICK), CAPS["HT"], "HT")
    if s.get("on_cvd", 0.0) * d > 0:
        out["HO"] = C.trade(s, 12, d, st0, CAPS["HO"], "HO")
    if len(o) > 24 and hm[23] == 1125 and (c[23] - o[12]) * d > 0 and D[12:24].sum() * d > 0:
        out["H2"] = C.trade(s, 24, d, (float(l[12:24].min()) - TICK) if d > 0 else (float(h[12:24].max()) + TICK), CAPS["H2"], "H2")
    out["DH"] = _df_with(s, d)
    out["HE"] = trade_nt(s, 12, d, st0, CAPS["HE"], "HE")
    return out


def stats(tr: list, n_sessions: int) -> dict:
    st = C.stats(tr, n_sessions)
    if tr:
        st["win"] = round(sum(1 for t in tr if t["usd"] > 0) / len(tr), 3)
    return st


def _halves(tr):
    return {k: stats([t for t in tr if lo <= t["date"] <= hi], 1) for k, lo, hi in HALVES}


def var_verdict(days: dict, k: str) -> dict:
    dates = sorted(d for d, e in days.items() if e.get("ses", 1))
    oos = [d for d in dates if not (SAMPLE[0] <= d <= SAMPLE[1])]
    b = BASE[k]
    tr = [days[d][k] for d in oos if days[d].get(k)]
    br = [days[d][b] for d in oos if days[d].get(b)]
    st, bst = stats(tr, len(oos)), stats(br, len(oos))
    out = {"all": stats([days[d][k] for d in dates if days[d].get(k)], len(dates)), "oos": st, "halves": _halves(tr), "base": b,
           "base_oos": bst}
    beat = (st["mean_R"] if st["mean_R"] is not None else -9) > (bst["mean_R"] if bst["mean_R"] is not None else -9)
    out["beats_base"] = bool(st["n"] and beat)
    if st["n"] < MIN_OOS:
        out["verdict"] = "weak"
    else:
        ok = (st["pf"] or 0) >= MIN_PF and st["net"] > 0 and all(x["n"] < 5 or x["net"] >= 0 for x in out["halves"].values())
        out["verdict"] = "pass" if ok and beat else "fail"
    return out


def evaluate(days: dict, entries: list) -> dict:
    """days = {date: day(s) (+ "ses")}; entries = ledger rows with "F" (None = no data)."""
    dates = sorted(d for d, e in days.items() if e.get("ses", 1))
    out = {"v": V, "sessions": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
           "oos_sessions": sum(1 for d in dates if not (SAMPLE[0] <= d <= SAMPLE[1]))}
    for k in VARS:
        out[k] = var_verdict(days, k)
    have = [e for e in entries if e.get("F")]
    oos = [e for e in have if not (SAMPLE[0] <= e["day"] <= SAMPLE[1])]
    out["entries"] = {"ledger": len(entries), "with_data": len(have), "oos": len(oos), "in_sample": len(have) - len(oos)}
    out["E"] = eval_entries(oos)
    return out


def run(days_dir: str, ledger: str = LEDGER, oos_only: bool = True) -> dict:
    """The whole pack on a summary folder (no cache): cloud / tests. oos_only=False = every entry with data (the cloud smoke)."""
    B = C.load_bars(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    A = arrays(B)
    days = {s["date"]: {"ses": 1, **day(s)} for s in sessions(B)}
    ents = []
    for e in load_entries(ledger):
        ents.append({**e, "F": features(A, int(e["entry_t"]), int(e["dir"]))})
    res = evaluate(days, ents)
    if not oos_only:
        res["E_all"] = eval_entries([e for e in ents if e.get("F")])
    return res


if __name__ == "__main__":
    import sys
    print(json.dumps(run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"), oos_only=False),
                     indent=1, default=str))
