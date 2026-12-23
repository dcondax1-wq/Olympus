"""s-fills TASK 4: execution options on 1m bars for ATLAS and IBX (research only, nothing live touched).

    python -X utf8 research/foundry/s-fills/limit_entry.py      -> limit_entry.json (+ printed tables)

Option M: market at the 5m open (the bar right after the signal bar) + N ticks entry slippage (N = 1 backtest, 3, 6, 8, 11).
Option L: resting limit at the SIGNAL price (the signal bar's close), placed at the 5m close. Fills only when a later 1m bar
          trades >= 1 tick through it (buy: low <= limit - 1 tick), AT the limit. Timeouts 1 / 5 / 15 min. Cancelled (= miss)
          if the target trades before the fill (a target in the fill minute itself also = miss: worst case). The stop sits
          beyond the limit, so price can only reach it after trading through the limit: a stop in the fill minute = filled
          and stopped (worst case).
Both: same stop / target / management PRICES as the backtest put them, same micros (sized at $250 from the backtest's own stop
distance; L also shown resized from its new distance), walked on 1m bars (stop first when stop and target share a minute),
exits as the backtest books them (stop / flat / cut / hedge: 1 tick worse; targets: ATLAS exact, IBX 1 tick like its
harness), $1.90 a micro round trip. Missed = $0.
Data: data/NQ_1m.csv (TradingView NQ1!, 2025-12-29 .. 2026-12-22), futures only.
"""
from __future__ import annotations

import json
import math
import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ET = ZoneInfo("America/New_York")
TICK, COMM, PV, RISK = 0.25, 1.90, 2.0, 250.0
SLIPS = (1, 3, 6, 8, 11)
TIMEOUTS = (1, 5, 15)
HALVES = [("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-22")]

# ------------------------------------------------------------------------------------------------ 1m data
D = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
T = D.time.to_numpy(np.int64)
O, Hh, L, C = (D[c].to_numpy(float) for c in ("open", "high", "low", "close"))
_et = pd.to_datetime(T, unit="s", utc=True).tz_convert(ET)
ETD = np.array(_et.strftime("%Y-%m-%d"))
MOD = np.asarray(_et.hour * 60 + _et.minute)
DATA_END = str(ETD[-1])


def qty_of(pts, cap):
    return max(1, min(cap, math.floor(RISK / (pts * PV))))


def bar_at(t):
    k = int(np.searchsorted(T, t))
    return k if k < len(T) and T[k] == t else None


def flat_idx(k0):
    """first 1m bar at/after 15:55 ET on the entry's ET date (exit at its open); else last bar of that date"""
    day = ETD[k0]
    k = k0
    while k < len(T) and ETD[k] == day and MOD[k] < 15 * 60 + 55:
        k += 1
    return k, bool(k < len(T) and ETD[k] == day)


# ------------------------------------------------------------------------------------------------ trades
def atlas_trades():
    R = json.load(open(os.path.join(ROOT, "research", "anatomy", "trades_atlas.json")))
    rows = [dict(zip(R["cols"], r)) for r in R["rows"]]
    best = {}
    for f, m in (("ema_best", "EMA"), ("md_best", "MACD"), ("sr_best", "S/R")):
        for t in json.load(open(os.path.join(ROOT, "research", "second", f + ".json")))["trades"]:
            best[(int(t["entry_t"]), m)] = t
    out, seen, dups = [], set(), 0
    prio = {"EMA": 0, "MACD": 1, "S/R": 2}
    rows = sorted([r for r in rows if r["day"] >= "2026-01-01"], key=lambda r: (r["entry_t"], prio[r["member"]]))
    for r in rows:
        e = int(r["entry_t"])
        if e in seen:            # duplicates in the file (EMA + MACD on one bar; live holds one position): keep EMA
            dups += 1
            continue
        seen.add(e)
        t = best[(e, r["member"])]
        k = str(r["exit"]).upper()
        out.append(dict(name="ATLAS", member=r["member"], day=r["day"], entry_t=e, d=int(t["dir"]), E0=float(t["entry"]),
                        S=float(t["stop"]), TP=float(t["target"]) if t.get("target") is not None else np.nan,
                        st_exit=float(t["exit"]), st_kind=k, st_exit_t=int(r["exit_t"]), st_r=float(r["r"]),
                        hedge_t=int(r["exit_t"]) if k == "HEDGE" else None))
    last = max(x["day"] for x in out)
    A = json.load(open(os.path.join(ROOT, "research", "foundry", "s-book", "atlas_refresh", "atlas.json")))
    for t in A["trades"]:
        if t["day"] > last and int(t["entry_t"]) not in seen:
            seen.add(int(t["entry_t"]))
            m = {"MD": "MACD", "SR": "S/R"}.get(t["member"], t["member"])
            kind = str(t["exit_kind"]).upper()
            out.append(dict(name="ATLAS", member=m, day=t["day"], entry_t=int(t["entry_t"]), d=int(t["dir"]),
                            E0=float(t["entry"]), S=float(t["stop"]), TP=float(t["target"]), st_exit=float(t["exit"]),
                            st_kind=kind, st_exit_t=int(t["exit_t"]), st_r=float(t["r"]),
                            hedge_t=int(t["exit_t"]) if kind == "HEDGE" else None))
    for x in out:
        # the stored member files (ema/md/sr_best, built on back-adjusted 5m bars) sit a constant -276.75 pts off the 1m file
        # before 2026-10-14 (the refresh trades sit at 0): shift every stored price by the measured offset at the entry
        k = bar_at(x["entry_t"])
        off = x["E0"] - x["d"] * TICK - O[k]
        x["offset"] = round(float(off), 2)
        for f in ("E0", "S", "TP", "st_exit"):
            x[f] = x[f] - off
        x["R0"] = abs(x["E0"] - x["S"])
        x["be"] = x["member"] == "EMA"                  # +1R -> stop to entry + 1.25 pts
        x["t15"] = x["member"] in ("MACD", "S/R")       # LIT's 15-minute check
        x["tgt_slip"] = 0.0                             # ATLAS targets book exact
        x["cap"] = 20                                   # d-pm streams.qty cap
        x["qty"] = qty_of(x["R0"], 20)
    return sorted(out, key=lambda x: x["entry_t"]), dups


def ibx_trades():
    t = pd.read_csv(os.path.join(ROOT, "research", "foundry", "s-ibext", "trades_main.csv"))
    t = t[t.day >= "2026-01-01"]
    out = []
    for _, r in t.iterrows():
        d = int(r.side)
        sig_c = (float(r.target) + 2.0 * float(r.stop)) / 3.0        # target = c + 2 (c - IBmid)  ->  c (signal close)
        R0 = abs(sig_c - float(r.stop))                              # IBX sizes from the signal close (risk_sig)
        out.append(dict(name="IBX", member="IBX", day=str(r.day)[:10], entry_t=int(r.entry_t), d=d, E0=float(r.entry),
                        S=float(r.stop), TP=float(r.target), st_exit=float(r.exit), st_kind=str(r.reason),
                        st_exit_t=int(r.exit_t), hedge_t=None, R0=R0, sig_c=sig_c, be=False, t15=False, tgt_slip=TICK,
                        cap=40, qty=qty_of(R0, 40), st_qty=int(r.qty), st_usd=float(r.usd)))
    return out


# ------------------------------------------------------------------------------------------------ the walk
def walk(x, k_fill, fill_is_limit):
    """walk on 1m from bar k_fill (entry minute). Returns (exit price, kind, exit bar)."""
    d, S, TP = x["d"], x["S"], x["TP"]
    E0, R0 = x["E0"], x["R0"]
    kf, has_flat = flat_idx(int(np.searchsorted(T, x["entry_t"])))
    stop = S
    be_on = False
    run_best = -1e9                                   # best favourable excursion vs E0, in pts (for the 15-min check)
    k_hedge = int(np.searchsorted(T, x["hedge_t"])) if x.get("hedge_t") else None
    k15 = int(np.searchsorted(T, x["entry_t"] + 15 * 60)) if x["t15"] else None
    k = k_fill
    while k < len(T):
        if k >= kf:
            if has_flat:
                return O[k] - d * TICK, "FLAT", k
            return C[k - 1] - d * TICK, "FLAT", k - 1
        if k_hedge is not None and k >= k_hedge:
            return O[k] - d * TICK, "HEDGE", k
        if k15 is not None and k == k15:
            # 15 min after the entry: never reached +0.5R and the last close more than 0.3R against -> out at this open
            if run_best < 0.5 * R0 and (C[k - 1] - E0) * d < -0.3 * R0:
                return O[k] - d * TICK, "CUT", k
        hi, lo = (Hh[k], L[k]) if d == 1 else (-L[k], -Hh[k])          # direction space
        st_q, tp_q = stop * d, TP * d
        if lo <= st_q:
            o_q = O[k] * d
            px_q = st_q if k == k_fill else min(st_q, o_q)
            return (px_q - TICK) * d, ("BE" if be_on else "STOP"), k
        if not np.isnan(TP) and hi >= tp_q and not (fill_is_limit and k == k_fill):
            o_q = O[k] * d
            px_q = tp_q if k == k_fill else max(tp_q, o_q)
            return (px_q - x["tgt_slip"]) * d, "TARGET", k
        run_best = max(run_best, hi - E0 * d)
        if x["be"] and not be_on and hi >= (E0 * d + R0):
            be_on = True
            stop = E0 + d * 1.25                     # applies from the next minute (conservative)
        k += 1
    return C[-1] - d * TICK, "END", len(T) - 1


def option_m(x, n_ticks):
    k = bar_at(x["entry_t"])
    if k is None:
        return None
    fill = O[k] + x["d"] * n_ticks * TICK
    if (fill - x["S"]) * x["d"] <= 0:
        return None
    px, kind, kx = walk(x, k, False)
    return fill, px, kind, kx


def limit_price(x):
    k0 = bar_at(x["entry_t"])
    return x["sig_c"] if "sig_c" in x else C[k0 - 1]     # the signal bar's close (the 1m bar ending at the 5m close)


def option_l(x, timeout):
    """(fill, exit px, kind, exit bar, fill minute) or ('miss', why)"""
    k0 = bar_at(x["entry_t"])
    if k0 is None:
        return ("miss", "nodata")
    d = x["d"]
    lim = limit_price(x)
    need = lim * d - TICK
    for m in range(timeout):
        k = k0 + m
        if k >= len(T) or T[k] >= x["entry_t"] + 60 * timeout:
            break
        hi, lo = (Hh[k], L[k]) if d == 1 else (-L[k], -Hh[k])
        if not np.isnan(x["TP"]) and hi >= x["TP"] * d:
            return ("miss", "target first")
        if lo <= need:
            px, kind, kx = walk(x, k, True)
            return lim, px, kind, kx, m
    return ("miss", "no trade-through")


def usd(x, fill, px, q):
    return (px - fill) * x["d"] * PV * q - COMM * q


# ------------------------------------------------------------------------------------------------ stats
def months(a, z):
    z = min(z, DATA_END)
    return ((pd.Timestamp(z) - pd.Timestamp(a)).days + 1) / 30.4375


def stats(rows, a, z):
    """rows: list of (day, usd or None if missed)"""
    sel = [(dy, u) for dy, u in rows if a <= dy <= z]
    n = len(sel)
    f = np.array([u for _, u in sel if u is not None], float)
    g, l = f[f > 0].sum(), -f[f < 0].sum()
    eq = np.concatenate([[0.0], np.cumsum(f)])
    dd = float(np.max(np.maximum.accumulate(eq) - eq))
    mo = months(a, z)
    return {"signals": n, "trades": int(len(f)), "fill_rate": round(len(f) / n, 3) if n else None,
            "pf": round(float(g / l), 2) if l else None, "net": round(float(f.sum()), 0),
            "per_month": round(float(f.sum()) / mo, 0), "max_dd": round(dd, 0), "months": round(mo, 2),
            "per_week": round(len(f) / (mo * 4.348), 2)}


FAM = {"STOP": "STOP", "BE": "BE", "TARGET": "TARGET", "FLAT": "FLAT", "EOD": "FLAT", "CUT": "CUT", "T15": "CUT",
       "HEDGE": "HEDGE", "END": "FLAT"}


def sanity(trs):
    """Option M at 1 tick vs the stored trade lists: same exit kind family and exit price within 1 tick."""
    res, bad = {"n": 0, "entry_match": 0, "kind_match": 0, "exit_match": 0, "both_match": 0}, []
    dusd = []
    for x in trs:
        res["n"] += 1
        r = option_m(x, 1)
        if r is None:
            bad.append((x["day"], x["member"], "no 1m bar / bad stop"))
            continue
        fill, px, kind, kx = r
        res["entry_match"] += abs(fill - x["E0"]) < 1e-6
        km = FAM.get(kind) == FAM.get(x["st_kind"], x["st_kind"])
        em = abs(px - x["st_exit"]) <= TICK + 1e-6
        res["kind_match"] += km
        res["exit_match"] += em
        res["both_match"] += km and em
        st_u = usd(x, x["E0"], x["st_exit"], x["qty"])
        dusd.append(usd(x, fill, px, x["qty"]) - st_u)
        if not (km and em):
            bad.append((x["day"], x["member"], f"stored {x['st_kind']} {x['st_exit']} / walk {kind} {px:.2f} "
                                               f"(entry stored {x['E0']} walk {fill}) d$ {dusd[-1]:+.0f}"))
    res["walk_minus_stored_usd_total"] = round(float(np.sum(dusd)), 0)
    return res, bad


def run(trs, gate_t):
    out = {"sanity": None, "options": {}, "missed": {}, "limit_vs_open": None}
    s, bad = sanity(trs)
    out["sanity"] = {**s, "mismatches": bad}
    # how far the signal close sits from the 5m open (dir space, + = limit better than the open)
    gaps = [(bar_at(x["entry_t"]) is not None) and (O[bar_at(x["entry_t"])] - limit_price(x)) * x["d"] / TICK for x in trs]
    g = np.array([v for v in gaps if v is not False], float)
    out["limit_vs_open"] = {"ticks_better_median": float(np.median(g)), "share_equal": round(float((g == 0).mean()), 3),
                            "share_limit_better": round(float((g > 0).mean()), 3),
                            "share_limit_worse": round(float((g < 0).mean()), 3)}
    m_usd = {}
    for n in SLIPS:
        rows = []
        for x in trs:
            r = option_m(x, n)
            u = usd(x, r[0], r[1], x["qty"]) if r else None
            rows.append((x["day"], u))
            m_usd.setdefault(n, []).append(u)
        out["options"][f"M {n}t"] = {h: stats(rows, a, z) for h, a, z in HALVES}
    for to in TIMEOUTS:
        rows, rows_rs, why, miss, fm = [], [], {}, [], []
        for i, x in enumerate(trs):
            r = option_l(x, to)
            if r[0] == "miss":
                rows.append((x["day"], None))
                rows_rs.append((x["day"], None))
                why[r[1]] = why.get(r[1], 0) + 1
                miss.append(i)
                continue
            fill, px, kind, kx, m = r
            fm.append(m)
            rows.append((x["day"], usd(x, fill, px, x["qty"])))
            rows_rs.append((x["day"], usd(x, fill, px, qty_of(abs(fill - x["S"]), x["cap"]))))
        out["options"][f"L {to}m"] = {h: stats(rows, a, z) for h, a, z in HALVES}
        out["options"][f"L {to}m resized"] = {h: stats(rows_rs, a, z) for h, a, z in HALVES}
        mm = {"why": why, "fill_minute_counts": {str(k): fm.count(k) for k in sorted(set(fm))}}
        for h, a, z in HALVES:
            ii = [i for i in miss if a <= trs[i]["day"] <= z]
            u1 = [m_usd[1][i] for i in ii if m_usd[1][i] is not None]
            ug = [m_usd[gate_t][i] for i in ii if m_usd[gate_t][i] is not None]
            kinds = {}
            for i in ii:
                r = option_m(trs[i], 1)
                kk = r[2] if r else "none"
                kinds[kk] = kinds.get(kk, 0) + 1
            mm[h] = {"missed": len(ii), "would_make_M1t": round(sum(u1), 0), f"would_make_M{gate_t}t": round(sum(ug), 0),
                     "winners": int(sum(1 for u in u1 if u > 0)), "losers": int(sum(1 for u in u1 if u <= 0)),
                     "exit_kinds_if_taken": kinds}
        out["missed"][f"L {to}m"] = mm
    return out


def verdict(o, gate_t, also):
    res = {}
    for to in TIMEOUTS:
        L_ = o["options"][f"L {to}m"]
        res[f"L {to}m"] = {f"beats M{n}t both halves": all(L_[h]["per_month"] > o["options"][f"M {n}t"][h]["per_month"]
                                                           for h, _, _ in HALVES) for n in (gate_t,) + also}
    res["PROPOSAL"] = any(v[f"beats M{gate_t}t both halves"] for k, v in res.items() if k.startswith("L "))
    return res


def table(o, label):
    s = o["sanity"]
    print(f"\n== {label}  sanity: {s['n']} trades, entry {s['entry_match']}, kind {s['kind_match']}, exit px {s['exit_match']}, "
          f"both {s['both_match']}, walk-stored ${s['walk_minus_stored_usd_total']}")
    print("  limit vs open", o["limit_vs_open"])
    for k, v in o["options"].items():
        print(f"  {k:16s}", " | ".join(f"{h}: fill {s['fill_rate']} n {s['trades']} PF {s['pf']} net ${s['net']:,.0f} "
                                     f"${s['per_month']:,.0f}/mo DD ${s['max_dd']:,.0f}" for h, s in v.items()))
    for k, v in o["missed"].items():
        print("  missed", k, v)


def main():
    A, dups = atlas_trades()
    I = ibx_trades()
    out = {"data": [str(ETD[0]), DATA_END], "atlas_dups_dropped_2026": dups, "atlas_n": len(A), "ibx_n": len(I)}
    out["ATLAS"] = run(A, 8)
    out["ATLAS"]["verdict"] = verdict(out["ATLAS"], 8, (3, 6, 11))
    out["IBX"] = run(I, 6)
    out["IBX"]["verdict"] = verdict(out["IBX"], 6, (3, 8, 11))
    for nm in ("ATLAS", "IBX"):
        table(out[nm], nm)
        print("  verdict", out[nm]["verdict"])
    json.dump(out, open(os.path.join(HERE, "limit_entry.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
