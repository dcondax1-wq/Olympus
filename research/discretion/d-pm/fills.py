"""d-pm part 1: a realistic fill model (PREREG part 1) + the IBX re-run + the ATLAS haircut. Research only.

    python -X utf8 research/discretion/d-pm/fills.py        -> fills.json (+ printed tables)

simulate_real(sig, sym, fast=, through=, intrabar=) = tools/quant/harness.simulate()'s rules with 4 switches:
  fast     : market entries and stop exits in a fast bar (range >= 2 x median of the 20 bars before) pay +1 tick
  through  : limit entries and targets fill only if price trades >= 1 tick beyond the limit; fill AT the limit (no slip)
  intrabar : stop and target in the same 5m bar -> resolved on the 1m bars inside it where data/NQ_1m.csv covers it, else stop first
All switches off == harness.simulate() row for row (checked in main()).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TICK = 0.25
FAST_RATIO, FAST_N = 2.0, 20
_C = {}


def fast_flags(H_, L_):
    rng = pd.Series(H_ - L_)
    med = rng.shift(1).rolling(FAST_N, min_periods=FAST_N).median()
    return (rng >= FAST_RATIO * med).fillna(False).to_numpy()


def arrays5(sym="NQ"):
    if ("a5", sym) not in _C:
        A = H.arrays(sym)
        _C[("a5", sym)] = A + (fast_flags(A[2], A[3]),)
    return _C[("a5", sym)]


def arrays1(sym="NQ"):
    """TradingView 1m file (2025-12-29 ..): T, H, L, fast"""
    if ("a1", sym) not in _C:
        T, O, Hh, L, C, SEG, MOD, DAY = H.arrays_1m(sym)
        _C[("a1", sym)] = (T, O, Hh, L, C, fast_flags(Hh, L))
    return _C[("a1", sym)]


def first_in_1m(t0, d, sp, tp, through, sym="NQ"):
    """'stop' | 'target' | None (1m not covering the 5m bar starting t0)"""
    T1, O1, H1, L1, C1, F1 = arrays1(sym)
    a = int(np.searchsorted(T1, t0)); b = int(np.searchsorted(T1, t0 + 300))
    if b - a < 5:                                   # 1m bars missing for this 5m bar -> worst case
        return None
    off = TICK if through else 0.0
    for k in range(a, b):
        st = L1[k] <= sp if d == 1 else H1[k] >= sp
        tg = H1[k] >= tp + off if d == 1 else L1[k] <= tp - off
        if st:
            return "stop"                           # a minute holding both = stop first
        if tg:
            return "target"
    return "stop"


def simulate_real(sig: pd.DataFrame, sym="NQ", eod_mod=16 * 60 + 55, fast=True, through=True, intrabar=True,
                  slip_ticks=1, comm=None) -> pd.DataFrame:
    T, O, Hh, L, C, SEG, MOD, DAY, FAST = arrays5(sym)
    pv = H.pv_of(sym)
    comm = H.comm_of(sym) if comm is None else comm
    slip = slip_ticks * TICK
    n = len(T)
    s = sig.reset_index(drop=True)
    times = np.array([H._ts(x) for x in s["time"]], np.int64)
    side = s["side"].to_numpy(int)
    get = lambda c: s[c].to_numpy(float) if c in s else np.full(len(s), np.nan)
    stop_p, stop_d, tgt_p, tgt_d = get("stop"), get("stop_pts"), get("target"), get("target_pts")
    lim, qty = get("limit"), (s["qty"].to_numpy(float) if "qty" in s else np.ones(len(s)))
    lim_until = np.array([H._ts(x) for x in s["limit_until"]], np.int64) if "limit_until" in s else None
    rows, n_amb, n_res = [], 0, 0
    for k in np.argsort(times, kind="stable"):
        i = int(np.searchsorted(T, times[k], side="left"))
        if i >= n - 1:
            continue
        d = side[k]
        if not np.isnan(lim[k]):
            iz = min(int(np.searchsorted(T, lim_until[k], side="right")) if lim_until is not None else i + 12, n)
            off = TICK if through else 0.0
            hit = ((L[i:iz] <= lim[k] - off) if d == 1 else (Hh[i:iz] >= lim[k] + off)) & (SEG[i:iz] == SEG[i])
            if not hit.any():
                continue
            i = i + int(np.argmax(hit))
            px0 = min(lim[k], O[i]) if d == 1 else max(lim[k], O[i])
            fill = px0 + (0.0 if through else d * slip)
            ref, limit_bar = px0, True
        else:
            fill = O[i] + d * slip * (2 if (fast and FAST[i]) else 1)
            ref, limit_bar = O[i], False
        if i + 1 < n and SEG[i + 1] != SEG[i]:
            continue
        sp = stop_p[k] if not np.isnan(stop_p[k]) else ref - d * stop_d[k]
        tp = tgt_p[k] if not np.isnan(tgt_p[k]) else (ref + d * tgt_d[k] if not np.isnan(tgt_d[k]) else np.nan)
        if (sp - ref) * d >= 0:
            continue
        j_end = int(np.searchsorted(DAY[i:], DAY[i], side="right")) + i
        while j_end - 1 > i and MOD[j_end - 1] >= eod_mod and MOD[j_end - 1] < 18 * 60:
            j_end -= 1
        end_kind = "EOD"
        j_end = min(max(j_end, i + 1), n)
        segs = SEG[i:j_end]
        if (segs != SEG[i]).any():
            j_end = i + int(np.argmax(segs != SEG[i]))
            end_kind = "ROLL"
        hi, lo = Hh[i:j_end], L[i:j_end]
        off = TICK if through else 0.0
        if d == 1:
            st_hit = lo <= sp
            tg_hit = hi >= tp + off if not np.isnan(tp) else np.zeros_like(st_hit)
        else:
            st_hit = hi >= sp
            tg_hit = lo <= tp - off if not np.isnan(tp) else np.zeros_like(st_hit)
        if limit_bar and len(tg_hit):
            tg_hit = tg_hit.copy()
            tg_hit[0] = False
        ks = int(np.argmax(st_hit)) if st_hit.any() else 10 ** 9
        kt = int(np.argmax(tg_hit)) if tg_hit.any() else 10 ** 9
        stop_first = ks <= kt
        if ks == kt and ks < 10 ** 9:
            n_amb += 1
            if intrabar:
                w = first_in_1m(int(T[i + ks]), d, sp, tp, through, sym)
                if w is not None:
                    n_res += 1
                    stop_first = (w == "stop")
        if stop_first and ks < 10 ** 9:
            j = i + ks
            px = (min(sp, O[j]) if d == 1 else max(sp, O[j])) if j > i else sp
            px -= d * slip * (2 if (fast and FAST[j]) else 1)
            why, jx = "STOP", j
        elif kt < 10 ** 9:
            j = i + kt
            px = (max(tp, O[j]) if d == 1 else min(tp, O[j])) if j > i else tp
            px -= 0.0 if through else d * slip
            why, jx = "TARGET", j
        else:
            jx = j_end - 1
            px = C[jx] - d * slip
            why = end_kind
        pts = (px - fill) * d
        q = qty[k]
        risk = abs(ref - sp)
        rows.append((int(T[i]), int(T[jx]) + (300 if why in ("EOD", "ROLL") else 0), d, fill, px, sp, tp, why, pts,
                     (pts * pv - comm) * q, q, pts / risk if risk > 0 else np.nan, risk))
    cols = ["entry_t", "exit_t", "side", "entry", "exit", "stop", "target", "reason", "pts", "usd", "qty", "r", "risk_pts"]
    tr = pd.DataFrame(rows, columns=cols)
    if len(tr):
        tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
        tr["day"] = (tr["et"] + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
        tr = tr.sort_values("entry_t").reset_index(drop=True)
    tr.attrs.update(ambiguous=n_amb, resolved_1m=n_res)
    return tr


# ------------------------------------------------------------------------------------------------ helpers
PER = [("2021-25", "2021-10-18", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("Jul1-Oct16", "2026-07-01", "2026-10-16"),
       ("FRESH", "2026-10-17", "2026-12-17"), ("2026", "2026-01-01", "2026-12-17")]


def per_net(days, usd):
    d = pd.to_datetime(pd.Series(days).astype(str).str[:10])
    u = np.asarray(usd, float)
    out = {}
    for nm, a, z in PER:
        m = ((d >= a) & (d <= z)).to_numpy()
        x = u[m]
        g, l = x[x > 0].sum(), -x[x < 0].sum()
        out[nm] = {"trades": int(m.sum()), "net": round(float(x.sum()), 0), "pf": round(float(g / l), 2) if l else None}
    return out


# ------------------------------------------------------------------------------------------------ IBX
def ibx():
    sys.path.insert(0, os.path.join(ROOT, "research", "foundry", "s-ibext"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("ibx_run", os.path.join(ROOT, "research", "foundry", "s-ibext", "run.py"))
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    b, d = R.build("NQ")
    sig = R.with_qty(R.signals(b, d, **R.MAIN), "250", 2.0)
    cols = ["time", "side", "stop", "target", "qty"]
    base = H.simulate(sig[cols], "NQ", eod_mod=955)
    same = simulate_real(sig[cols], "NQ", eod_mod=955, fast=False, through=False, intrabar=False)
    ident = bool(len(base) == len(same) and np.allclose(base.usd.to_numpy(), same.usd.to_numpy()))
    runs = {"harness (today)": base, "fast-bar slip only": simulate_real(sig[cols], "NQ", 955, True, False, False),
            "target trade-through only": simulate_real(sig[cols], "NQ", 955, False, True, False),
            "1m intrabar only": simulate_real(sig[cols], "NQ", 955, False, False, True),
            "realistic (all 3)": simulate_real(sig[cols], "NQ", 955, True, True, True)}
    out = {"identity_check": ident, "runs": {}}
    for k, tr in runs.items():
        out["runs"][k] = {"periods": per_net(tr.day, tr.usd), "ambiguous_bars": tr.attrs.get("ambiguous"),
                          "resolved_1m": tr.attrs.get("resolved_1m"),
                          "reasons": tr.reason.value_counts().to_dict()}
    # live-like entry cost (ATLAS measured 10-16 ticks on the same kind of order: market right after a 5m close)
    real = runs["realistic (all 3)"]
    for n_t in (3, 6, 10):
        extra = (n_t - 1) * TICK
        usd = real.usd - extra * 2.0 * real.qty - np.where(real.reason == "STOP", extra * 2.0 * real.qty, 0) \
            - np.where(real.reason.isin(["EOD", "ROLL"]), extra * 2.0 * real.qty, 0)
        out["runs"][f"realistic + {n_t} ticks a side"] = {"periods": per_net(real.day, usd)}
    # how many 2026 trades the 1m check touched, fast-bar share
    T, O, Hh, L, C, SEG, MOD, DAY, FAST = arrays5("NQ")
    ii = np.searchsorted(T, real.entry_t.to_numpy())
    out["fast_entry_share"] = round(float(FAST[ii].mean()), 3)
    out["median_stop_pts"] = round(float(real.risk_pts.median()), 2)
    out["avg_micros"] = round(float(real.qty.mean()), 2)
    out["cost_per_trade_usd"] = round(float((1.90 + 2 * TICK * 2.0) * real.qty.mean()), 1)
    return out, runs


# ------------------------------------------------------------------------------------------------ ATLAS
def atlas():
    """per-unit haircut on the golden ATLAS units (tools/atlas_fills.units, read only) + the refresh trades"""
    from tools import atlas_fills as AF
    import streams as S
    U = AF.units()
    T, O, Hh, L, C, SEG, MOD, DAY, FAST = arrays5("NQ")
    T1, O1, H1, L1, C1, F1 = arrays1("NQ")
    rows = {int(r["entry_t"]): r for r in S.load("ATLAS")}
    adj = {}
    stats = {"units": 0, "fast_entry": 0, "fast_stop": 0, "targets": 0, "touch_only": 0, "matched": 0, "cont": {}}

    def bar_hi_lo(t, use1):
        if use1:
            k = int(np.searchsorted(T1, t))
            if k < len(T1) and T1[k] == t:
                return H1[k], L1[k], F1[k]
        k = int(np.searchsorted(T, t, side="right")) - 1
        return Hh[k], L[k], FAST[k]

    def cont(t_from, d, fill, sp, tp):
        """continue after a missed target: target needs trade-through, stop at sp, flat 16:55 ET (5m bars)"""
        i = int(np.searchsorted(T, t_from, side="right"))
        if i >= len(T):
            return None
        dd = DAY[i - 1]
        j = i
        while j < len(T) and DAY[j] == dd and not (MOD[j] >= 16 * 60 + 55 and MOD[j] < 18 * 60) and SEG[j] == SEG[i - 1]:
            st = L[j] <= sp if d == 1 else Hh[j] >= sp
            tg = Hh[j] >= tp + TICK if d == 1 else L[j] <= tp - TICK
            if st:
                px = (min(sp, O[j]) if d == 1 else max(sp, O[j])) - d * TICK * (2 if FAST[j] else 1)
                return (px - fill) * d, "STOP"
            if tg:
                return (tp - fill) * d, "TARGET"
            j += 1
        j = max(i, j - 1)
        return (C[j] - d * TICK - fill) * d, "EOD"

    for u in U:
        e = int(u["entry_t"])
        if e not in rows:
            continue
        stats["units"] += 1
        stats["matched"] += 1
        d = int(u["dir"])
        k = int(np.searchsorted(T, e, side="right")) - 1
        fill = O[k] + d * TICK if T[k] == e else None
        dp = 0.0
        if T[k] == e and FAST[k]:
            dp -= TICK
            stats["fast_entry"] += 1
        ex = str(u.get("exit", "")).upper()
        step = int(u["pt"][1]) - int(u["pt"][0]) if len(u.get("pt", [])) > 1 else 300
        use1 = step == 60
        xt = int(u["exit_t"]) - step          # unit stamps are bar CLOSES: the exit bar starts one step before exit_t
        if ex in ("STOP", "BE"):
            if bar_hi_lo(xt, use1)[2]:
                dp -= TICK
                stats["fast_stop"] += 1
        elif ex == "TARGET" and fill is not None:
            stats["targets"] += 1
            tp = fill + d * float(u["tgt"])
            hi, lo, _ = bar_hi_lo(xt, use1)
            touched = (hi >= tp - TICK) if d == 1 else (lo <= tp + TICK)
            through = (hi >= tp + TICK) if d == 1 else (lo <= tp - TICK)
            if not touched:
                stats["unverifiable"] = stats.get("unverifiable", 0) + 1     # rebuilt fill price does not match the unit
            elif not through:
                stats["touch_only"] += 1
                c = cont(xt, d, fill, fill, tp)   # BE stop at the fill (target >= 1R was reached first)
                if c is not None:
                    new_pts, why = c
                    stats["cont"][why] = stats["cont"].get(why, 0) + 1
                    dp += new_pts - float(u["pts"])
        adj[e] = dp
    out_rows = []
    for e, r in rows.items():
        dpts = adj.get(e, 0.0)
        out_rows.append(dict(r, r=r["r"] + dpts / r["pts"]))
    base_usd = S.trade_usd(list(rows.values()))
    real_usd = S.trade_usd(out_rows)
    days = [r["day"] for r in rows.values()]
    res = {"stats": stats, "baseline": per_net(days, base_usd), "realistic": per_net(days, real_usd)}
    # measured live entry cost: atlas_fills.priced (entry N ticks, non-target exits N ticks, targets 0), on the unit pts
    for n_t in (3, 6, 10):
        rr = []
        for r in out_rows:
            u = next((x for x in [None]), None)
            rr.append(r)
        extra_e = (n_t - 1) * TICK
        usd = []
        Ux = {int(u["entry_t"]): u for u in U}
        for r in out_rows:
            u = Ux.get(int(r["entry_t"]))
            tgt = u is not None and str(u.get("exit", "")).upper() == "TARGET"
            dpts = -extra_e - (0.0 if tgt else extra_e)
            q = S.qty(r["pts"], 250.0)
            usd.append((r["r"] + dpts / r["pts"]) * q * r["pts"] * 2.0)
        res[f"realistic + {n_t} ticks a side"] = per_net(days, usd)
    json.dump({str(e): v for e, v in adj.items()}, open(os.path.join(HERE, "atlas_adj.json"), "w"))
    return res


def main():
    out = {}
    o, runs = ibx()
    out["IBX"] = o
    runs["realistic (all 3)"].drop(columns=["et"]).to_csv(os.path.join(HERE, "ibx_real_trades.csv"), index=False)
    print("IBX identity check (all switches off == harness):", o["identity_check"])
    for k, v in o["runs"].items():
        print(f"  {k:32s}", {p: (x["net"], x["pf"]) for p, x in v["periods"].items()}, v.get("ambiguous_bars", ""), v.get("resolved_1m", ""))
    a = atlas()
    out["ATLAS"] = a
    print("ATLAS", a["stats"])
    for k in [k for k in a if k != "stats"]:
        print(f"  {k:32s}", {p: (x["net"], x["pf"]) for p, x in a[k].items()})
    json.dump(out, open(os.path.join(HERE, "fills.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
