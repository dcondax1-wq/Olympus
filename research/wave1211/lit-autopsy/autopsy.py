"""WAVE 1211 lit-autopsy: every live-parity LIT trade with the shared feature set, a cause for every loser, the 20 biggest
losers bar by bar. Paper research only (DESIGN.md, pre-registered).

    python -X utf8 research/wave1211/lit-autopsy/autopsy.py      -> ledger_*.csv, causes.json, big20.md
"""
from __future__ import annotations

import collections
import csv
import datetime as dt
import json
import os
import sys

import numpy as np
from math import comb


def fisher_exact(tb):
    """Two-sided Fisher exact p for a 2x2 table (no scipy here)."""
    (a, b), (c, d) = tb
    r1, c1, n = a + b, a + c, a + b + c + d
    pr = lambda x: comb(c1, x) * comb(n - c1, r1 - x) / comb(n, r1)  # noqa: E731
    p0 = pr(a)
    lo, hi = max(0, r1 + c1 - n), min(r1, c1)
    return None, min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9)))

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.chdir(ROOT)
from tools import aegis_litbase as A  # noqa: E402
import feats as FE  # noqa: E402

ET = FE.ET
M = A.M
EXK = {"STOP": "stop", "TARGET": "target", "BE": "be"}
CAUSES = ["news", "gave_back", "late_entry", "into_level", "against_htf", "stop_in_noise", "chop_low_atr", "no_follow", "plain"]
SPLITS = [("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Oct16", "2026-07-01", "2026-10-16"),
          ("2026 Oct17-Dec3", "2026-10-17", "2026-12-31"), ("2021-25 (5m)", "2021-01-01", "2025-12-31")]


def hit1r(C, t):
    X = C.m1 if t.get("tf") == 1 else C.m5
    a = int(np.searchsorted(X.t, int(t["entry_t"])))
    b = int(np.searchsorted(X.t, int(t["exit_t"]), side="right"))
    d, ep, rp = t["dir"], t["entry_px"], t["risk_pts"]
    for j in range(a, min(b, len(X.t))):
        up = (X.h[j] - ep) if d > 0 else (ep - X.l[j])
        dn = (ep - X.l[j]) if d > 0 else (X.h[j] - ep)
        if up >= rp and dn >= rp:
            return False
        if up >= rp:
            return True
        if dn >= rp:
            return False
    return False


def row(C, t, k):
    f = C.feats(t)
    r = {"id": f"LIT-{t['day']}-{k}", "strat": "LIT", "member": "lit",
         "entry_t": dt.datetime.fromtimestamp(int(t["entry_t"]), ET).strftime("%Y-%m-%d %H:%M"),
         "side": "long" if t["dir"] > 0 else "short", "entry": t["entry_px"], "stop": t["stop_px"], "target": t["target_px"],
         "risk_pts": t["risk_pts"], "R": t["r"], "usd": t["pnl"], "mfe_R": round(float(t["mfe"]), 3),
         "mae_R": round(float(t["mae"]), 3), "hit_1R_first": hit1r(C, t), "bars_held": t["bars_held"],
         "exit_kind": EXK.get(t["exit"], "time"), "exit_raw": t["exit"], "tf": t.get("tf"), "qty": t["qty"]}
    r.update(f)
    r["sweep_depth_pts"] = None
    r["mins_sweep_to_entry"] = round((int(t["entry_t"]) - int(M.t[t["ext_i"]])) / 60, 1)
    r["swept"] = "+".join(t.get("swept") or [])
    return r


def add_depth(rows, T):
    cand = {(z["day"], z["i"], z["dir"]): z for z in A.C}
    for r, t in zip(rows, T):
        z = cand.get((t["day"], t["i"], t["dir"]))
        if z is not None:
            r["sweep_depth_pts"] = round(float(z["depth_atr"]) * float(M.atr[z["ext_i"]]), 2)


def tags(r):
    side = 1 if r["side"] == "long" else -1
    ap = r.get("atr_pct_60")
    return {
        "news": bool(r["news_tier1_within_30m"]),
        "gave_back": r["mfe_R"] >= 1.0,
        "late_entry": r["mins_sweep_to_entry"] > 60,
        "into_level": r["room_to_next_level_R"] < 1.0,
        "against_htf": r["htf_trend_1h"] == -side and r["htf_trend_1d"] == -side,
        "stop_in_noise": r["stop_vs_atr"] < 1.0,
        "chop_low_atr": r["adx14_5m"] < 18 and ap is not None and ap < 0.33,
        "no_follow": r["mfe_R"] < 0.25,
    }


def primary(tg):
    for c in CAUSES[:-1]:
        if tg[c]:
            return c
    return "plain"


def split_of(day):
    for nm, a, z in SPLITS:
        if a <= day <= z:
            return nm
    return None


def main():
    C = FE.Ctx()
    T, _sig = A.run(A.P_L1)
    T = sorted(T, key=lambda t: t["entry_t"])
    cnt = collections.Counter()
    rows = []
    for t in T:
        cnt[t["day"]] += 1
        rows.append(row(C, t, cnt[t["day"]]))
    add_depth(rows, T)
    for r in rows:
        tg = tags(r)
        r["tags"] = "+".join(k for k, v in tg.items() if v)
        r["cause"] = primary(tg) if r["usd"] < 0 else ""
        r["split"] = split_of(r["entry_t"][:10]) or ""
    cols = list(rows[0].keys())
    for nm, sel in (("ledger_12m.csv", lambda r: "2025-12-01" <= r["entry_t"][:10] <= "2026-12-03"),
                    ("ledger_2021_25.csv", lambda r: r["entry_t"][:10] <= "2025-11-30")):
        with open(os.path.join(HERE, nm), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for r in rows:
                if sel(r):
                    w.writerow(r)
    # ---- cause tables (lift: losers vs winners) per split
    out = {"n_trades": len(rows), "splits": {}}
    for nm, a, z in SPLITS:
        S = [r for r in rows if a <= r["entry_t"][:10] <= z]
        L = [r for r in S if r["usd"] < 0]
        W = [r for r in S if r["usd"] > 0]
        tab = {}
        for c in CAUSES[:-1]:
            lt = sum(1 for r in L if tags(r)[c])
            wt = sum(1 for r in W if tags(r)[c])
            p = fisher_exact([[lt, len(L) - lt], [wt, len(W) - wt]])[1] if L and W else None
            # $ of all trades with the tag vs without
            tg_usd = sum(r["usd"] for r in S if tags(r)[c])
            n_tag = sum(1 for r in S if tags(r)[c])
            tab[c] = {"losers_pct": round(100 * lt / max(len(L), 1), 1), "winners_pct": round(100 * wt / max(len(W), 1), 1),
                      "lift": round((lt / max(len(L), 1)) / max(wt / max(len(W), 1), 1e-9), 2) if wt else None,
                      "fisher_p": round(p, 4) if p is not None else None, "n_tagged": n_tag,
                      "usd_tagged": round(tg_usd), "avg_usd_tagged": round(tg_usd / n_tag) if n_tag else None}
        prim = collections.Counter(r["cause"] for r in L)
        prim_usd = collections.defaultdict(float)
        for r in L:
            prim_usd[r["cause"]] += r["usd"]
        out["splits"][nm] = {"trades": len(S), "losers": len(L), "winners": len(W), "net": round(sum(r["usd"] for r in S)),
                             "loss_usd": round(sum(r["usd"] for r in L)), "tags": tab,
                             "primary": {c: {"n": prim.get(c, 0), "usd": round(prim_usd.get(c, 0.0))} for c in CAUSES}}
    # 12-month window too
    S = [r for r in rows if "2025-12-01" <= r["entry_t"][:10] <= "2026-12-03"]
    L = [r for r in S if r["usd"] < 0]
    prim = collections.Counter(r["cause"] for r in L)
    out["12m"] = {"trades": len(S), "losers": len(L), "net": round(sum(r["usd"] for r in S)),
                  "loss_usd": round(sum(r["usd"] for r in L)),
                  "primary": {c: {"n": prim.get(c, 0), "usd": round(sum(r["usd"] for r in L if r["cause"] == c))} for c in CAUSES},
                  "exit_kind_losers": dict(collections.Counter(r["exit_kind"] for r in L)),
                  "hit1R_then_lost": sum(1 for r in L if r["hit_1R_first"]),
                  "mfe_lt_025": sum(1 for r in L if r["mfe_R"] < 0.25)}
    # numeric feature contrasts (losers vs winners, medians) per split for the continuous columns
    NUM = ["stop_vs_atr", "room_to_next_level_R", "mins_sweep_to_entry", "atr14_5m_pts", "adx14_5m", "rsi14_5m", "vix",
           "sweep_depth_pts", "ema21_5m_slope", "ema50_1h_slope", "macd_hist_15m", "atr_pct_60", "risk_pts"]
    out["medians"] = {}
    for nm, a, z in SPLITS:
        S = [r for r in rows if a <= r["entry_t"][:10] <= z]
        sd = lambda r: 1 if r["side"] == "long" else -1  # noqa: E731
        o = {}
        for c in NUM:
            g = lambda rs: [(r[c] * (sd(r) if c in ("ema21_5m_slope", "ema50_1h_slope", "macd_hist_15m") else 1))  # noqa: E731
                            for r in rs if r[c] is not None]
            lw, ww = g([r for r in S if r["usd"] < 0]), g([r for r in S if r["usd"] > 0])
            o[c] = {"losers": round(float(np.median(lw)), 2) if lw else None, "winners": round(float(np.median(ww)), 2) if ww else None}
        out["medians"][nm] = o
    json.dump(out, open(os.path.join(HERE, "causes.json"), "w"), indent=1)
    big20(C, T, rows)
    print(json.dumps(out["12m"], indent=1))


def big20(C, T, rows):
    idx = [k for k, r in enumerate(rows) if "2025-12-01" <= r["entry_t"][:10] <= "2026-12-03" and r["usd"] < 0]
    idx = sorted(idx, key=lambda k: rows[k]["usd"])[:20]
    L = ["# The 20 biggest LIT losers 2025-12-01 .. 2026-12-03, bar by bar (automatic narrative; reading in RESULT.md)", ""]
    for k in idx:
        t, r = T[k], rows[k]
        X = C.m1 if t.get("tf") == 1 else C.m5
        d, ep, rp = t["dir"], t["entry_px"], t["risk_pts"]
        a = int(np.searchsorted(X.t, int(t["entry_t"])))
        b = int(np.searchsorted(X.t, int(t["exit_t"]), side="right"))
        ext_t = dt.datetime.fromtimestamp(int(M.t[t["ext_i"]]), ET).strftime("%H:%M")
        path = []
        best, best_j = -9.0, a
        for j in range(a, min(b, len(X.t))):
            fav = ((X.h[j] - ep) if d > 0 else (ep - X.l[j])) / rp
            if fav > best:
                best, best_j = fav, j
        for j in list(range(a, min(a + 5, b))):
            cl = (X.c[j] - ep) * d / rp
            path.append(f"{cl:+.2f}")
        mfe_t = dt.datetime.fromtimestamp(int(X.t[best_j]), ET).strftime("%H:%M")
        lvl = {nm: r[f"dist_{nm}_R"] for nm in ("pdh", "pdl", "onh", "onl", "wkh", "wkl", "vwap", "round100") if r[f"dist_{nm}_R"] is not None}
        near = sorted(((nm, v) for nm, v in lvl.items() if 0 < v < 3), key=lambda x: x[1])
        L.append(f"## {r['entry_t']} {r['side']} {r['usd']:+,.0f} ({r['R']:+.2f}R) exit {r['exit_raw']} after {r['bars_held']} "
                 f"{t.get('tf')}m bars; cause **{r['cause']}** (tags {r['tags'] or '-'})")
        L.append(f"- swept {r['swept']} (extreme {ext_t}, depth {r['sweep_depth_pts']} pts), entry {r['mins_sweep_to_entry']:.0f} min "
                 f"later; stop {rp} pts = {r['stop_vs_atr']}x 5m ATR ({r['atr14_5m_pts']}), target {t['tgt_pts']} pts "
                 f"({t['tgt_pts'] / rp:.1f}R); VIX {r['vix']}")
        L.append(f"- context: 1h trend {r['htf_trend_1h']:+d}, 1d trend {r['htf_trend_1d']:+d} (side {d:+d}), 5m stack "
                 f"{r['ema_stack_5m']:+d}, MACD15 {r['macd_hist_15m']:+.2f}, ADX {r['adx14_5m']}, RSI5 {r['rsi14_5m']}, "
                 f"ATR pct {r['atr_pct_60']}, news {r['news_tier1_within_30m']}, SMT {r['es_nq_smt']}")
        L.append(f"- path (close in R, first 5 bars): {' '.join(path)}; best +{best:.2f}R at {mfe_t}; MAE {r['mae_R']}R; "
                 f"levels ahead inside 3R: {', '.join(f'{n} {v}R' for n, v in near) or 'none'}")
        L.append("")
    open(os.path.join(HERE, "big20.md"), "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    main()
