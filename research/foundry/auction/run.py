"""Foundry lane AUCTION: 11 Auction-Market-Theory / profile rules, exactly as PREREG.md (commit 98a17de7). Paper research only.

    python research/foundry/auction/run.py               # NQ + ES, 5m-built profiles (baseline), full gauntlet
    python research/foundry/auction/run.py --profile 1m  # profiles from 1-minute bars (data/nt_hist/<SYM>_1m.csv or data/<SYM>_1m.csv)
    python research/foundry/auction/run.py --of          # + the OF-confirm variants (needs data/of_private fp1)
    python research/foundry/auction/run.py --quick       # 50 placebo draws, for a plumbing check
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TICK = 0.25
ROW_MAIN = {"NQ": 5.0, "ES": 1.25}
ROW_NB = {"NQ": (2.5, 7.5), "ES": (0.75, 1.75)}
RISK_USD, QMAX = 250.0, 40
PV = {"NQ": 2.0, "ES": 5.0}
N_VARIANTS = 33

RULES = {  # id: (name, main param, (down, up), source)
    "D80": ("80% rule", 0.70, (0.60, 0.80), "Dalton MoM / CBOT Market Profile: open outside value, 2 TPO periods back inside -> far edge"),
    "VAA": ("Value-area acceptance", 0.70, (0.60, 0.80), "Dalton MoM: two TPO periods outside value = acceptance, value migrates"),
    "POC": ("POC magnet inside value", 0.25, (0.15, 0.35), "Steidlmayer / Dalton: inside value = balance, rotation to the POC"),
    "SPF": ("Single-print fill", 2, (1, 3), "Dalton MoM: mid-profile single prints = unfinished business, revisited"),
    "PHL": ("Poor high / low repair", "ROW", "ROW", "Dalton MoM: poor (flat, no tail) extreme = unfinished auction, revisited"),
    "OD": ("Open-Drive", 0.10, (0.05, 0.15), "Dalton MoM open types: open-drive, invalid on a trade back through the open"),
    "OTD": ("Open-Test-Drive", 3, (2, 4), "Dalton MoM open types: test a reference, find no business, drive the other way"),
    "ORR": ("Open-Rejection-Reverse", 0.10, (0.05, 0.15), "Dalton MoM open types: first move rejected back through the open"),
    "IBN": ("Narrow IB -> range extension", 0.75, (0.65, 0.85), "Dalton MoM day types: narrow IB -> trend / normal variation (~2x IB)"),
    "IBW": ("Wide IB -> contained day, fade the break", 1.25, (1.15, 1.35), "Dalton MoM day types: wide IB -> normal day, IB holds"),
    "ONI": ("Overnight inventory correction", 0.90, (0.80, 1.00), "Dalton MiP / ShadowTrader: one-sided overnight inventory corrects toward settlement"),
}


# ================================================================================ profiles
def vol_profile(h, l, v, va_pct):
    """5m/1m bars -> (POC, VAH, VAL); each bar's volume spread evenly over its ticks."""
    lo = np.round(l / TICK).astype(np.int64)
    hi = np.round(h / TICK).astype(np.int64)
    base = lo.min()
    n = hi.max() - base + 1
    prof = np.zeros(n + 1)
    w = v / (hi - lo + 1)
    np.add.at(prof, lo - base, w)
    np.add.at(prof, hi - base + 1, -w)
    prof = np.cumsum(prof)[:n]
    tot = prof.sum()
    if tot <= 0:
        return np.nan, np.nan, np.nan
    mx = prof.max()
    cand = np.flatnonzero(prof == mx)
    mid = (n - 1) / 2
    p = int(cand[np.argmin(np.abs(cand - mid))])
    a = b = p
    acc = prof[p]
    while acc < va_pct * tot and (a > 0 or b < n - 1):
        up = prof[b + 1] if b < n - 1 else -1
        dn = prof[a - 1] if a > 0 else -1
        if up >= dn:
            b += 1; acc += prof[b]
        else:
            a -= 1; acc += prof[a]
    return (base + p) * TICK, (base + b) * TICK, (base + a) * TICK


def tpo_rows(ph, pl, row):
    """30-min period highs/lows -> (row_floor_prices, counts)."""
    lo = np.floor(pl.min() / row)
    hi = np.floor(ph.max() / row)
    rows = np.arange(lo, hi + 1)
    cnt = np.zeros(len(rows), int)
    for a, b in zip(np.floor(pl / row), np.floor(ph / row)):
        cnt[int(a - lo): int(b - lo) + 1] += 1
    return rows * row, cnt


def single_zones(rows, cnt, row, min_rows):
    """mid-profile single-print zones of >= min_rows rows: list of (lo_price, hi_price)."""
    out, i, n = [], 0, len(cnt)
    while i < n:
        if cnt[i] == 1:
            j = i
            while j + 1 < n and cnt[j + 1] == 1:
                j += 1
            if i > 0 and j < n - 1 and (cnt[:i] >= 2).any() and (cnt[j + 1:] >= 2).any() and j - i + 1 >= min_rows:
                out.append((rows[i], rows[j] + row))
            i = j + 1
        else:
            i += 1
    return out


# ================================================================================ sessions
def sessions(sym, prof_tf="5m"):
    b = H.load_bars(sym, "5m")
    pb = None
    if prof_tf == "1m":
        for p in (os.path.join(ROOT, "data", "nt_hist", f"{sym}_1m.csv"), os.path.join(ROOT, "data", f"{sym}_1m.csv")):
            if os.path.exists(p):
                if p.endswith(f"data{os.sep}{sym}_1m.csv"):
                    pb = H.load_bars(sym, "1m")
                else:
                    df = pd.read_csv(p)
                    idx = pd.to_datetime(df["time"].astype(np.int64), unit="s", utc=True).tz_convert(H.ET)
                    pb = df[["open", "high", "low", "close", "volume"]].set_index(idx)
                    m = idx.hour * 60 + idx.minute
                    pb["rth"] = (m >= 570) & (m < 960)
                    pb["day"] = (idx + pd.Timedelta(hours=6)).tz_localize(None).normalize()
                break
        if pb is None:
            print(f"[{sym}] no 1-minute file found: profiles from 5m")
    S = []
    groups = {d: g for d, g in b.groupby("day")}
    pgroups = {d: g for d, g in pb[pb.rth].groupby("day")} if pb is not None else {}
    for d in sorted(groups):
        g = groups[d]
        r = g[g.rth]
        if len(r) < 70 or r["mod"].iloc[0] != 570:
            continue
        on = g[(~g.rth) & (g["mod"] >= 18 * 60) | (~g.rth) & (g["mod"] < 570)]
        S.append({"day": d, "r": r, "on": on, "p": pgroups.get(d)})
    return S


def session_facts(s, va_pct, row):
    r = s["r"]
    src = s["p"] if s["p"] is not None and len(s["p"]) > 300 else r
    poc, vah, val = vol_profile(src["high"].to_numpy(float), src["low"].to_numpy(float), src["volume"].to_numpy(float), va_pct)
    per = np.arange(len(r)) // 6
    ph = r["high"].groupby(per).max().to_numpy()
    pl = r["low"].groupby(per).min().to_numpy()
    rows, cnt = tpo_rows(ph, pl, row)
    return {"poc": poc, "vah": vah, "val": val, "rows": rows, "cnt": cnt, "h": r["high"].max(), "l": r["low"].min(),
            "c": r["close"].iloc[-1], "ib": r["high"].iloc[:12].max() - r["low"].iloc[:12].min()}


# ================================================================================ rules
def _sig(rows, r, j, side, stop, target, qty_pv):
    """signal at the close of RTH bar j (entry next bar open); returns None if invalid."""
    t = int(r["t"].iloc[j]) + 300
    ref = r["open"].iloc[j + 1] if j + 1 < len(r) else np.nan
    if np.isnan(ref):
        return
    dist = abs(ref - stop)
    if dist < 4 * TICK or (stop - ref) * side >= 0:
        return
    if target is not None and not np.isnan(target) and (target - ref) * side <= 0:
        return
    qty = int(min(QMAX, max(1, np.floor(RISK_USD / (dist * qty_pv)))))
    ex = r.index[j].normalize() + pd.Timedelta(hours=15, minutes=55)
    rows.append({"time": t, "side": side, "stop": stop, "target": np.nan if target is None else target,
                 "exit_time": int(ex.timestamp()), "qty": qty})


def build(sym, rule, param, S, row_main):
    pv = PV[sym]
    va_pct = param if rule in ("D80", "VAA") else 0.70
    row = param if rule == "PHL" else row_main
    F = {}
    out = []
    ibs, rngs = [], []
    for k, s in enumerate(S):
        r = s["r"]
        O, Hh, L, C = (r[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        if k == 0:
            F[k] = session_facts(s, va_pct, row)
            ibs.append(F[k]["ib"]); rngs.append(F[k]["h"] - F[k]["l"])
            continue
        if (s["day"] - S[k - 1]["day"]).days > 4:
            F[k] = session_facts(s, va_pct, row)
            ibs.append(F[k]["ib"]); rngs.append(F[k]["h"] - F[k]["l"])
            continue
        P = F.get(k - 1) or session_facts(S[k - 1], va_pct, row)
        o = O[0]
        A_h, A_l, A_c = Hh[:6].max(), L[:6].min(), C[5]
        per_c = C[5::6]                                   # 30-min period closes
        adr = np.mean(rngs[-20:]) if len(rngs) >= 15 else np.nan
        aib = np.mean(ibs[-20:]) if len(ibs) >= 15 else np.nan
        vah, val, poc = P["vah"], P["val"], P["poc"]

        if rule == "D80" and (o > vah or o < val):
            side = -1 if o > vah else 1
            inside = (per_c <= vah) & (per_c >= val)
            for q in range(1, min(len(per_c), 9)):          # second period ends by 14:00 (period index 8 = 13:30-14:00)
                if inside[q] and inside[q - 1]:
                    j = 6 * q + 5
                    ext = Hh[:j + 1].max() + TICK if side == -1 else L[:j + 1].min() - TICK
                    _sig(out, r, j, side, ext, val if side == -1 else vah, pv)
                    break
        elif rule == "VAA" and (o > vah or o < val):
            side = 1 if o > vah else -1
            if len(per_c) >= 2 and all((per_c[:2] - (vah if side == 1 else val)) * side > 0):
                stop = L[:12].min() - TICK if side == 1 else Hh[:12].max() + TICK
                _sig(out, r, 11, side, stop, None, pv)
        elif rule == "POC" and val < A_c < vah and not (A_l <= poc <= A_h):
            if abs(A_c - poc) >= param * (vah - val):
                side = 1 if poc > A_c else -1
                _sig(out, r, 5, side, A_l - TICK if side == 1 else A_h + TICK, poc, pv)
        elif rule == "SPF":
            zones = single_zones(P["rows"], P["cnt"], row, int(param))
            best = None
            for zl, zh in zones:
                if A_h >= zl and A_l <= zh:
                    continue                               # touched in A
                if zl > A_c and zl <= P["h"]:
                    d = zl - A_c; cand = (d, 1, zl)
                elif zh < A_c and zh >= P["l"]:
                    d = A_c - zh; cand = (d, -1, zh)
                else:
                    continue
                if best is None or cand[0] < best[0]:
                    best = cand
            if best:
                _, side, tgt = best
                _sig(out, r, 5, side, A_l - TICK if side == 1 else A_h + TICK, tgt, pv)
        elif rule == "PHL":
            c = []
            if P["cnt"][-1] >= 2 and A_h < P["h"]:
                c.append((P["h"] - A_c, 1, P["h"] + TICK))
            if P["cnt"][0] >= 2 and A_l > P["l"]:
                c.append((A_c - P["l"], -1, P["l"] - TICK))
            c = [x for x in c if x[0] > 0]
            if c:
                _, side, tgt = min(c)
                _sig(out, r, 5, side, A_l - TICK if side == 1 else A_h + TICK, tgt, pv)
        elif rule == "OD":
            rng = A_h - A_l
            if rng > 0:
                if o - A_l <= param * rng and A_c >= A_h - 0.25 * rng:
                    _sig(out, r, 5, 1, o - TICK, None, pv)
                elif A_h - o <= param * rng and A_c <= A_l + 0.25 * rng:
                    _sig(out, r, 5, -1, o + TICK, None, pv)
        elif rule == "OTD":
            on = s["on"]
            if len(on) < 60:
                pass
            else:
                refs = [P["h"], P["l"], vah, val, on["high"].max(), on["low"].min()]
                n = int(param)
                ph_, pl_ = Hh[:n].max(), L[:n].min()
                up = any(rf > o and ph_ >= rf + TICK for rf in refs)
                dn = any(rf < o and pl_ <= rf - TICK for rf in refs)
                rng = A_h - A_l
                if up and not dn and A_c < o and A_c <= A_l + rng / 3:
                    _sig(out, r, 5, -1, A_h + TICK, None, pv)
                elif dn and not up and A_c > o and A_c >= A_h - rng / 3:
                    _sig(out, r, 5, 1, A_l - TICK, None, pv)
        elif rule == "ORR" and not np.isnan(adr):
            up = Hh[:3].max() - o >= param * adr
            dn = o - L[:3].min() >= param * adr
            if up != dn:
                for j in range(2, 12):
                    if (up and C[j] < o) or (dn and C[j] > o):
                        side = -1 if up else 1
                        stop = Hh[:j + 1].max() + TICK if up else L[:j + 1].min() - TICK
                        _sig(out, r, j, side, stop, None, pv)
                        break
        elif rule in ("IBN", "IBW") and not np.isnan(aib):
            ih, il = Hh[:12].max(), L[:12].min()
            ibr = ih - il
            if rule == "IBN" and ibr < param * aib:
                for j in range(12, 66):                      # bars closing 10:35 .. 15:00
                    if C[j] > ih:
                        _sig(out, r, j, 1, il - TICK, ih + ibr, pv); break
                    if C[j] < il:
                        _sig(out, r, j, -1, ih + TICK, il - ibr, pv); break
            if rule == "IBW" and ibr > param * aib:
                for m in range(12, 66):
                    if Hh[m] > ih or L[m] < il:
                        up = Hh[m] > ih
                        for j in range(m, min(m + 6, len(C) - 1)):
                            if (up and C[j] < ih) or (not up and C[j] > il):
                                ext = Hh[m:j + 1].max() + TICK if up else L[m:j + 1].min() - TICK
                                _sig(out, r, j, -1 if up else 1, ext, (ih + il) / 2, pv)
                                break
                        break
        elif rule == "ONI":
            on = s["on"]
            pc = P["c"]
            if len(on) >= 60:
                fa = (on["close"].to_numpy(float) > pc).mean()
                t0 = int(r["t"].iloc[0])
                ex = int((r.index[0].normalize() + pd.Timedelta(hours=15, minutes=55)).timestamp())
                for side, frac, ext in ((-1, fa, on["high"].max() + TICK), (1, 1 - fa, on["low"].min() - TICK)):
                    if frac >= param - 1e-9 and (o - pc) * (-side) > 0:
                        dist = abs(o - ext)
                        if dist >= 4 * TICK and (ext - o) * side < 0:
                            qty = int(min(QMAX, max(1, np.floor(RISK_USD / (dist * pv)))))
                            out.append({"time": t0, "side": side, "stop": ext, "target": pc, "exit_time": ex, "qty": qty})
                        break
        F[k] = session_facts(s, va_pct, row)
        ibs.append(F[k]["ib"]); rngs.append(F[k]["h"] - F[k]["l"])
    return pd.DataFrame(out)


# ================================================================================ gauntlet pieces
def eval_odds(tr, sym, target, maxloss, horizon=60):
    """Builder eval started on every trading day: pass = +target before the EOD-trailing floor (stops at start+100); days = trading days."""
    days = pd.Index(sorted(set(H.load_bars(sym, "5m")["day"])))
    days = days[(days >= pd.Timestamp("2021-10-18")) & (days <= pd.Timestamp(H.END))]
    dly = tr.groupby("day")["usd"].sum().reindex(days, fill_value=0.0).to_numpy() if len(tr) else np.zeros(len(days))
    res, dd = [], []
    for s in range(0, len(days) - horizon):
        bal, peak, ok = 0.0, 0.0, None
        for i in range(horizon):
            bal += dly[s + i]
            if bal >= target:
                ok = i + 1; break
            peak = max(peak, bal)
            floor = min(peak - maxloss, 100.0)
            if bal <= floor:
                ok = -1; break
        res.append(ok)
    p = np.mean([x is not None and x > 0 for x in res])
    d = [x for x in res if x is not None and x > 0]
    return round(float(p), 3), (float(np.median(d)) if d else None)


def period_rows(st):
    out = []
    for name in [p[0] for p in H.PERIODS]:
        x = st.loc[name]
        out.append({"name": name, "trades": int(x["trades"]), "per_week": float(x["tr_wk"]), "pf": float(x["PF"]) if pd.notna(x["PF"]) else None,
                    "net": float(x["net$"]), "usd_month": float(x["$/mo"]), "max_dd": float(x["maxDD$"]),
                    "win_pct": float(x["win%"]) if pd.notna(x["win%"]) else None})
    return out


def month_share(tr):
    if not len(tr) or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def run_rule(rule, S, nplacebo, sym_main="NQ", S_es=None, of=None):
    name, main, nb, src = RULES[rule]
    if main == "ROW":
        main, nb = ROW_MAIN[sym_main], ROW_NB[sym_main]
    sig = build(sym_main, rule, main, S, ROW_MAIN[sym_main])
    tr = H.simulate(sig, sym_main) if len(sig) else pd.DataFrame(columns=["day", "usd", "r"])
    st = H.stats(tr, sym=sym_main) if len(tr) else None
    nbs = []
    for p in nb:
        sg = build(sym_main, rule, p, S, ROW_MAIN[sym_main])
        t2 = H.simulate(sg, sym_main) if len(sg) else pd.DataFrame(columns=["day", "usd", "r"])
        s2 = H.stats(t2, sym=sym_main) if len(t2) else None
        nbs.append({"param": p, "periods": period_rows(s2) if s2 is not None else []})
    out = {"id": f"auction-{rule}", "name": name, "source": src, "family": "auction",
           "data": "NQ 5m (TradingView NQ1!), profile from " + ("1m" if any(s["p"] is not None for s in S) else "5m bars"),
           "params": {"main": main}, "neighbours": nbs, "variants": 3}
    if st is None or len(tr) < 10:
        out.update({"periods": [], "verdict": "FAIL", "why": "fewer than 10 trades"})
        return out, tr
    out["periods"] = period_rows(st)
    pdir = H.placebo(sig, sym_main, nplacebo, "direction")
    ptim = H.placebo(sig, sym_main, nplacebo, "time")
    dly = H.daily(tr, sym=sym_main)
    ds = H.deflated_sharpe(dly, N_VARIANTS)
    # ES
    if S_es is not None:
        es_main = ROW_MAIN["ES"] if RULES[rule][1] == "ROW" else main
        se = build("ES", rule, es_main, S_es, ROW_MAIN["ES"])
        te = H.simulate(se, "ES") if len(se) else pd.DataFrame(columns=["day", "usd", "r"])
        es_st = H.stats(te, sym="ES") if len(te) else None
        out["es"] = {"periods": period_rows(es_st) if es_st is not None else [], "trades": int(len(te)),
                     "net_2021_25": float(es_st.loc[H.PERIODS[0][0], "net$"]) if es_st is not None else 0.0,
                     "net_all": float(te["usd"].sum()) if len(te) else 0.0, "note": "ES 5m data starts 2025-04-14"}
    p50, d50 = eval_odds(tr, sym_main, 3000, 2000)
    p25, d25 = eval_odds(tr, sym_main, 1500, 1000)
    out.update({"placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": ds.get("dsr"),
                "month_share_max": month_share(tr), "eval": {"p50k": p50, "days50k": d50, "p25k": p25, "days25k": d25},
                "corr_live": H.corr_with_current(dly)})
    # verdict
    why = []
    for p in out["periods"]:
        if p["trades"] == 0 or p["net"] <= 0 or (p["pf"] or 0) < H.SURVIVE_PF:
            why.append(f"{p['name']} PF {p['pf']} net ${p['net']:,.0f}")
    if pdir["p"] >= 0.05 or ptim["p"] >= 0.05:
        why.append(f"placebo p side {pdir['p']} / time {ptim['p']}")
    if not (ds.get("dsr") or 0) >= 0.95:
        why.append(f"DSR {ds.get('dsr')}")
    if "es" in out and out["es"]["net_2021_25"] <= 0:
        why.append(f"ES 2025 net ${out['es']['net_2021_25']:,.0f}")
    for n in nbs:
        if not n["periods"] or n["periods"][0]["net"] <= 0:
            why.append(f"neighbour {n['param']} 2021-25 net <= 0")
    ms = out["month_share_max"]
    if ms is None or ms > 0.40:
        why.append(f"month share {ms}")
    wk = out["periods"][0]["per_week"]
    if not (2 <= wk <= 4):
        why.append(f"{wk}/wk")
    out["verdict"] = "SURVIVOR" if not why else "FAIL"
    out["why"] = "; ".join(why) if why else "passes every gauntlet line"
    return out, tr


def of_variants(results, S):
    files = glob.glob(os.path.join(ROOT, "data", "of_private", "*fp1*"))
    if not files:
        print("OF: data/of_private fp1 not found - OF-confirm variants skipped (pre-registered, run later with --of)")
        return []
    print("OF: found", files[:3], "- wire the delta column here when the file format is known (PREREG section 5)")
    return []


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="5m", choices=["5m", "1m"])
    ap.add_argument("--of", action="store_true")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--rules", default=",".join(RULES))
    a = ap.parse_args(argv)
    npl = 50 if a.quick else 200
    S = sessions("NQ", a.profile)
    Se = sessions("ES", a.profile)
    print(f"NQ sessions {len(S)}, ES sessions {len(Se)}")
    res = []
    for rule in a.rules.split(","):
        o, tr = run_rule(rule, S, npl, "NQ", Se)
        res.append(o)
        p = o["periods"]
        print(f"{rule:4s} " + " | ".join(f"{x['name'][:7]} {x['trades']} PF {x['pf']} ${x['net']:,.0f}" for x in p)
              + f" | ES ${o.get('es', {}).get('net_all', 0):,.0f} | p {o.get('placebo_p_side')}/{o.get('placebo_p_time')}"
              + f" dsr {o.get('dsr')} -> {o['verdict']}", flush=True)
    if a.of:
        res += of_variants(res, S)
    tag = "" if a.profile == "5m" else "_1m"
    with open(os.path.join(HERE, f"results{tag}.json"), "w") as f:
        json.dump(res, f, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    print("wrote", f"results{tag}.json")


if __name__ == "__main__":
    main()
