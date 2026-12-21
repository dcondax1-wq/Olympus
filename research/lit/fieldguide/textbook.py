"""Textbook LIT (T1-T3) vs live LIT (L0) and live LIT + 4H bias (O1). Rules frozen in PREREG.md (commit cc657d3b).
Paper research only; reads data/ and research/quant/edge/lit_rows_all.json, writes research/lit/fieldguide/results.json.

    python -X utf8 research/lit/fieldguide/textbook.py
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402

TICK = 0.25
RISK = 250.0
PERIODS = [("2021-25", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
           ("2026Jul-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec18", "2026-10-17", "2026-12-18")]
WIN = [(120, 300), (420, 600)]          # London 02-05, NY 07-10 (ET minutes)
IDM_BARS, RBOS_BARS, LIM_BARS = 24, 24, 12

b = H.load_bars("NQ", "5m")
T = b["t"].to_numpy(np.int64)
O, Hh, L, C = (b[c].to_numpy(float) for c in ("open", "high", "low", "close"))
MOD = b["mod"].to_numpy(int)
DAY = pd.to_datetime(b["day"]).dt.strftime("%Y-%m-%d").to_numpy() if not isinstance(b["day"].iloc[0], str) else b["day"].to_numpy()
N = len(T)
days = list(dict.fromkeys(DAY))
d_start = {d: i for i, d in reversed(list(enumerate(DAY)))}
d_end = {}
for i, d in enumerate(DAY):
    d_end[d] = i + 1


# ----------------------------------------------------------------------------------- 5m fractal swings (2/2)
def fractals(hi, lo):
    n = len(hi)
    sh = np.zeros(n, bool)
    sl = np.zeros(n, bool)
    for j in range(2, n - 2):
        if hi[j] > hi[j - 1] and hi[j] > hi[j - 2] and hi[j] >= hi[j + 1] and hi[j] >= hi[j + 2]:
            sh[j] = True
        if lo[j] < lo[j - 1] and lo[j] < lo[j - 2] and lo[j] <= lo[j + 1] and lo[j] <= lo[j + 2]:
            sl[j] = True
    return sh, sl


SH5, SL5 = fractals(Hh, L)
SH_IDX = np.flatnonzero(SH5)
SL_IDX = np.flatnonzero(SL5)


# ----------------------------------------------------------------------------------- 30m bars + swings, 4H bias
def group_bars(key):
    g = pd.DataFrame({"k": key, "h": Hh, "l": L, "c": C, "i": np.arange(N)})
    a = g.groupby("k", sort=False).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), i0=("i", "first"), i1=("i", "last"))
    return a.reset_index(drop=True)


# 30m bucket: absolute 30-minute slots (bars never cross a roll seam issue for levels: pools are same-segment in practice)
k30 = (T // 1800)
B30 = group_bars(k30)
sh30, sl30 = fractals(B30["h"].to_numpy(), B30["l"].to_numpy())
# 4H bucket from 18:00 ET: trading day + slot
slot4 = ((MOD - 18 * 60) % 1440) // 240
k4 = pd.Series(DAY).astype(str) + "_" + pd.Series(slot4).astype(str)
B4 = group_bars(k4.to_numpy())
sh4, sl4 = fractals(B4["h"].to_numpy(), B4["l"].to_numpy())
bias4 = np.zeros(len(B4), int)            # bias known at the CLOSE of 4H bar j
lastH = lastL = np.nan
st = 0
h4, l4, c4 = B4["h"].to_numpy(), B4["l"].to_numpy(), B4["c"].to_numpy()
for j in range(len(B4)):
    if j >= 2 and sh4[j - 2]:
        lastH = h4[j - 2]
    if j >= 2 and sl4[j - 2]:
        lastL = l4[j - 2]
    if not np.isnan(lastH) and c4[j] > lastH:
        st = 1
    elif not np.isnan(lastL) and c4[j] < lastL:
        st = -1
    bias4[j] = st
B4_END = B4["i1"].to_numpy()               # last 5m bar index of each 4H bar


def bias_at_bar(i):
    """4H bias known at the close of 5m bar i (only fully closed 4H bars)."""
    j = int(np.searchsorted(B4_END, i, side="right")) - 1
    return int(bias4[j]) if j >= 0 else 0


BAR_T_END = T + 300


def bias_at_time(t):
    i = int(np.searchsorted(BAR_T_END, t, side="right")) - 1      # last 5m bar closed by t
    return bias_at_bar(i)


# ----------------------------------------------------------------------------------- pools per trading day
def taken_after(level, side, a, z):
    """first bar index in [a, z) that trades through level (low < level for 'L', high > level for 'H'); z if none."""
    if a >= z:
        return z
    x = (L[a:z] < level) if side == "L" else (Hh[a:z] > level)
    return a + int(np.argmax(x)) if x.any() else z


B30_I0, B30_I1 = B30["i0"].to_numpy(), B30["i1"].to_numpy()
B30_H, B30_L = B30["h"].to_numpy(), B30["l"].to_numpy()


def pools_for(di):
    d = days[di]
    s, e = d_start[d], d_end[d]
    out = []                                   # (level, side, avail, taken)
    if di > 0:
        pd_ = days[di - 1]
        ps, pe = d_start[pd_], d_end[pd_]
        for lev, sd in ((Hh[ps:pe].max(), "H"), (L[ps:pe].min(), "L")):
            out.append((lev, sd, s, taken_after(lev, sd, s, e)))
    asia = np.flatnonzero((MOD[s:e] >= 18 * 60) | (MOD[s:e] < 120)) + s
    after = np.flatnonzero((MOD[s:e] >= 120) & (MOD[s:e] < 18 * 60)) + s
    if len(asia) > 20 and len(after):
        a0 = int(after[0])
        for lev, sd in ((Hh[asia].max(), "H"), (L[asia].min(), "L")):
            out.append((lev, sd, a0, taken_after(lev, sd, a0, e)))
    lo_i = d_start[days[di - 1]] if di > 0 else s
    j0 = int(np.searchsorted(B30_I0, lo_i))
    j1 = int(np.searchsorted(B30_I0, e))
    for j in range(max(j0, 2), min(j1, len(B30) - 2)):
        conf = int(B30_I1[j + 2]) + 1            # known from the bar after the 2nd right 30m bar closes
        if conf >= e:
            continue
        if sh30[j]:
            lev = B30_H[j]
            tk = taken_after(lev, "H", conf, e)
            if tk > s:
                out.append((lev, "H", max(conf, s), tk))
        if sl30[j]:
            lev = B30_L[j]
            tk = taken_after(lev, "L", conf, e)
            if tk > s:
                out.append((lev, "L", max(conf, s), tk))
    return out


def in_win(m):
    return any(a <= m < z for a, z in WIN)


def scan_day(di, variant):
    """First valid signal of the day for the variant (dict) or None."""
    d = days[di]
    s, e = d_start[d], d_end[d]
    P = pools_for(di)
    if not P:
        return None
    for i in range(s, e - 2):
        if not in_win(MOD[i]):
            continue
        for side in (1, -1):
            ps = "L" if side == 1 else "H"
            swept = [p for p in P if p[1] == ps and p[3] == i and p[2] <= i]
            if not swept:
                continue
            lev = max(p[0] for p in swept) if side == 1 else min(p[0] for p in swept)
            # inducement: a 5m swing (same day) beyond the pool on the price side, taken within the 24 bars up to i
            idx = SL_IDX if side == 1 else SH_IDX
            cand = idx[(idx >= s) & (idx + 2 < i + 1) & (idx >= i - IDM_BARS - 40)]
            ok_idm = False
            for j in cand:
                lv = L[j] if side == 1 else Hh[j]
                if (side == 1 and lv <= lev) or (side == -1 and lv >= lev):
                    continue
                a = j + 3
                tk = taken_after(lv, "L" if side == 1 else "H", a, i + 1)
                if tk <= i and tk >= i - IDM_BARS:
                    ok_idm = True
                    break
            if not ok_idm:
                continue
            # RBOS within 24 bars
            sig = None
            for m in range(i, min(i + RBOS_BARS + 1, e - 1)):
                seg = slice(i, m + 1)
                ext_i = i + (int(np.argmin(L[seg])) if side == 1 else int(np.argmax(Hh[seg])))
                opp = SH_IDX if side == 1 else SL_IDX
                hs = opp[(opp < ext_i) & (opp + 2 <= m)]
                if not len(hs):
                    continue
                h = int(hs[-1])
                lvl = Hh[h] if side == 1 else L[h]
                if (side == 1 and C[m] > lvl) or (side == -1 and C[m] < lvl):
                    sig = (m, ext_i)
                    break
            if sig is None:
                continue
            m, ext_i = sig
            if MOD[m] >= 15 * 60 + 30 or MOD[m] < 0:
                return None
            ext = L[ext_i] if side == 1 else Hh[ext_i]
            stop = ext - TICK if side == 1 else ext + TICK
            if variant in ("T1", "T3"):
                fv = None
                for k in range(m, ext_i + 1, -1):
                    if k - 2 < ext_i:
                        break
                    if side == 1 and L[k] > Hh[k - 2]:
                        fv = L[k]
                        break
                    if side == -1 and Hh[k] < L[k - 2]:
                        fv = Hh[k]
                        break
                if fv is None:
                    return {"day": d, "skip": "no FVG", "side": side, "m": m}
                entry_ref = fv
            else:
                entry_ref = C[m]
            risk = abs(entry_ref - stop)
            if risk <= 0 or risk > 125:
                return {"day": d, "skip": "stop", "side": side, "m": m}
            if variant in ("T1", "T2"):
                bz = bias_at_bar(m)
                if bz != side:
                    return {"day": d, "skip": "bias", "side": side, "m": m}
            opp_side = "H" if side == 1 else "L"
            tg = [p[0] for p in P if p[1] == opp_side and p[2] <= m < p[3] and (p[0] - entry_ref) * side >= 2 * risk]
            if not tg:
                return {"day": d, "skip": "no 2R pool", "side": side, "m": m}
            tgt = min(tg) if side == 1 else max(tg)
            row = {"day": d, "side": side, "time": int(T[m] + 300), "stop": stop, "target": tgt, "m": m}
            if variant in ("T1", "T3"):
                row["limit"] = entry_ref
                row["limit_until"] = int(T[min(m + LIM_BARS, N - 1)] + 300)
            return row
    return None


def signals(variant):
    rows, skips = [], []
    for di in range(1, len(days)):
        r = scan_day(di, variant)
        if r is None:
            continue
        (skips if "skip" in r else rows).append(r)
    return pd.DataFrame(rows), skips


# ----------------------------------------------------------------------------------- $250-risk trade table
def to250(tr):
    """harness trades -> common rows: day, side, usd (at $250 risk, fractional micros, costs in), r, risk, tgt, pts."""
    q = RISK / (tr["risk_pts"] * 2.0)
    out = pd.DataFrame({"day": tr["day"].dt.strftime("%Y-%m-%d"), "side": tr["side"], "entry_t": tr["entry_t"],
                        "pts": tr["pts"], "risk": tr["risk_pts"], "tgt": (tr["target"] - tr["entry"]).abs(),
                        "exit": tr["reason"]})
    out["usd"] = q * (tr["pts"] * 2.0 - H.COMM)
    out["r"] = out["usd"] / RISK
    return out


def live_rows():
    R = json.load(open(os.path.join(ROOT, "research", "quant", "edge", "lit_rows_all.json")))
    rows = []
    for r in R:
        d = 1 if r["side"] == "LONG" else -1
        pts = (r["exit_price"] - r["entry"]) * d
        q = RISK / (r["risk_pts"] * 2.0)
        rows.append({"day": r["day"], "side": d, "entry_t": r["entry_t"], "pts": pts, "risk": r["risk_pts"],
                     "tgt": abs(r["target"] - r["entry"]), "exit": r["exit"], "usd": q * (pts * 2.0 - H.COMM),
                     "tf": r["trigger_tf"]})
    df = pd.DataFrame(rows)
    df["r"] = df["usd"] / RISK
    return df


def sessions():
    w = pd.to_datetime(pd.Series(days)).dt.dayofweek
    return [d for d, x in zip(days, w) if x < 5]


SESS = sessions()


def period_stats(df, a, z):
    x = df[(df["day"] >= a) & (df["day"] <= z)]
    ns = sum(1 for d in SESS if a <= d <= z)
    wk = ns / 5.0
    mo = ns / 21.0
    u = x["usd"].to_numpy(float)
    gw, gl = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u)
    dd = float((np.maximum.accumulate(np.concatenate([[0], eq])) - np.concatenate([[0], eq])).max()) if len(u) else 0.0
    streak = best = 0
    for v in u:
        streak = streak + 1 if v < 0 else 0
        best = max(best, streak)
    return {"n": int(len(u)), "per_wk": round(len(u) / wk, 2) if wk else 0, "win": round(100 * (u > 0.5).mean(), 1) if len(u) else 0,
            "pf": round(gw / gl, 2) if gl else None, "net": round(float(u.sum())), "per_mo": round(float(u.sum()) / mo) if mo else 0,
            "dd": round(dd), "lose_run": best}


# ----------------------------------------------------------------------------------- Builder 50K eval (two-week style)
def eval_mc(df, a, z, horizon=60):
    by = {}
    for r in df.itertuples():
        by.setdefault(r.day, []).append(r)
    ss = [d for d in SESS if d >= a]
    starts = [k for k, d in enumerate(ss) if d <= z]
    res = []
    for k0 in starts:
        bal, peak, floor = 50000.0, 50000.0, 48000.0
        out, used = "open", None
        for k in range(k0, min(k0 + horizon, len(ss))):
            for t in by.get(ss[k], []):
                need = 53000.0 - bal
                room = bal - floor
                per_tgt = t.tgt * 2.0 - H.COMM
                per_stop = (t.risk + TICK) * 2.0 + H.COMM
                if per_tgt <= 0:
                    continue
                q = min(math.ceil(need / per_tgt), math.floor(0.4 * room / per_stop), math.floor(1000.0 / per_stop), 40)
                if q < 1:
                    continue
                bal += q * (t.pts * 2.0 - H.COMM)
            if bal >= 53000:
                out, used = "pass", k - k0 + 1
                break
            if bal <= floor:
                out, used = "fail", k - k0 + 1
                break
            peak = max(peak, bal)
            floor = min(max(floor, peak - 2000.0), 50100.0)
        res.append((out, used))
    n = len(res) or 1
    p10 = 100 * sum(1 for o, u in res if o == "pass" and u <= 10) / n
    f10 = 100 * sum(1 for o, u in res if o == "fail" and u <= 10) / n
    pev = 100 * sum(1 for o, _ in res if o == "pass") / n
    pas = [u for o, u in res if o == "pass"]
    return {"pass10": round(p10, 1), "fail10": round(f10, 1), "pass_ever60": round(pev, 1),
            "med_days": float(np.median(pas)) if pas else None, "usd_per_pass": round(91.80 / (pev / 100), 0) if pev else None}


def main():
    out = {"prereg": "cc657d3b", "variants": {}}
    L0 = live_rows()
    L0["bias"] = [bias_at_time(t) for t in L0["entry_t"]]
    O1 = L0[L0["bias"] == L0["side"]].copy()
    tables = {"L0 live LIT": L0, "O1 live LIT + 4H bias": O1}
    sigs = {}
    for v in ("T1", "T2", "T3"):
        sg, sk = signals(v)
        sigs[v] = sg
        tr = H.simulate(sg.drop(columns=["day", "m"]), "NQ", one_at_a_time=True)
        tables[{"T1": "T1 textbook LIT", "T2": "T2 textbook, RBOS entry", "T3": "T3 textbook, no bias"}[v]] = to250(tr)
        out.setdefault("skips", {})[v] = pd.Series([s["skip"] for s in sk]).value_counts().to_dict()
        print(v, "signals", len(sg), "trades", len(tr), out["skips"][v], flush=True)
    for name, df in tables.items():
        row = {p: period_stats(df, a, z) for p, a, z in PERIODS}
        row["eval_2026H1"] = eval_mc(df, "2026-01-01", "2026-06-30")
        row["eval_2026H2"] = eval_mc(df, "2026-07-01", "2026-10-16")
        row["eval_2021_25"] = eval_mc(df, "2021-11-01", "2025-12-31")
        out["variants"][name] = row
        print(name, json.dumps(row), flush=True)
    # placebo (direction, 200) for the textbook variants
    for v, name in (("T1", "T1 textbook LIT"), ("T2", "T2 textbook, RBOS entry"), ("T3", "T3 textbook, no bias")):
        sg = sigs[v].drop(columns=["day", "m"])
        out["variants"][name]["placebo_dir"] = H.placebo(sg, "NQ", n=200, mode="direction")
        print(name, out["variants"][name]["placebo_dir"], flush=True)
    # the 12 fresh-window live trades: what each variant did that day
    fresh = L0[(L0["day"] >= "2026-10-17")]
    rep = []
    for r in fresh.itertuples():
        e = {"day": r.day, "live": f"{'LONG' if r.side == 1 else 'SHORT'} {r.exit} {r.r:+.2f}R", "bias4h": int(r.bias)}
        for name, df in tables.items():
            if name.startswith("L0"):
                continue
            x = df[df["day"] == r.day]
            if name.startswith("O1"):
                e[name] = "kept" if len(x) else "skipped"
            else:
                e[name] = "; ".join(f"{'L' if s == 1 else 'S'} {ex} {rr:+.2f}R" for s, ex, rr in zip(x["side"], x["exit"], x["r"])) or "no trade"
        rep.append(e)
    out["fresh_12"] = rep
    for e in rep:
        print(e)
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
