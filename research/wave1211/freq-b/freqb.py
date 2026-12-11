"""WAVE 1211 lane freq-b: EMA ribbon / MACD / S/R flip / confluence, all hours. PAPER RESEARCH ONLY.
Rules fixed in DESIGN.md (committed before this ran).

    python -X utf8 research/wave1211/freq-b/freqb.py   -> results.json, trades_pick.csv (backtest-derived), printed table
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TICK = 0.25
PT = 2.0          # MNQ $ per point
COMM = 1.90       # $ round turn per micro
STRESS = 4.9 * TICK * PT   # extra $ per micro per entry (ATLAS measured +4.9 ticks)
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-03"), "REF": ("2021-10-18", "2025-12-31")}
TARGETS = (1.5, 2.0, 3.0)
MAXDAY = 4


# ---------------------------------------------------------------- data
def ema(x, n):
    a = 2.0 / (n + 1)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def load():
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    d = d.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    d["mins"] = et.dt.hour * 60 + et.dt.minute
    d["wd"] = et.dt.weekday
    cme = (et + pd.Timedelta(hours=6)).dt.date
    d["day"] = pd.to_datetime(cme.astype(str)).values.astype("datetime64[D]")
    o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr = np.empty_like(tr)
    atr[0] = tr[0]
    for i in range(1, len(tr)):
        atr[i] = atr[i - 1] + (tr[i] - atr[i - 1]) / 14.0
    E = {n: ema(c, n) for n in (8, 9, 13, 21, 50)}
    m = ema(c, 12) - ema(c, 26)
    s = ema(m, 9)
    # 1h trend from the last CLOSED 1h bar at this 5m bar's close
    hh = pd.read_csv(os.path.join(ROOT, "data", "NQ_1h.csv")).drop_duplicates("time").sort_values("time")
    hc = hh.close.to_numpy(float)
    e20, e50 = ema(hc, 20), ema(hc, 50)
    up1 = (hc > e50) & (e20 > e50)
    dn1 = (hc < e50) & (e20 < e50)
    close_t = hh.time.to_numpy() + 3600
    k = np.searchsorted(close_t, d.time.to_numpy() + 300, side="right") - 1
    htf = np.where(k < 0, 0, np.where(up1[np.maximum(k, 0)], 1, np.where(dn1[np.maximum(k, 0)], -1, 0)))
    return dict(t=d.time.to_numpy(), o=o, h=h, l=l, c=c, atr=atr, E=E, macd=m, sig=s, hist=m - s, htf=htf,
                mins=d.mins.to_numpy(), wd=d.wd.to_numpy(), day=d["day"].to_numpy(), hh=hh)


def entry_ok(B, i):
    """signal on bar i close -> entry at bar i+1 open; entry bar must be 18:00-15:30 ET, same CME day."""
    n = len(B["t"])
    if i + 1 >= n or B["day"][i + 1] != B["day"][i]:
        return False
    m = B["mins"][i + 1]
    return m >= 18 * 60 or m < 15 * 60 + 30


# ---------------------------------------------------------------- levels (F3 / F4)
def levels_and_flips(B):
    """Walk the bars once. Returns F3 retest signals [(i, side, stop)] and per-bar nearest active flipped support /
    resistance (for F4)."""
    t, h, l, c, atr, day, mins = B["t"], B["h"], B["l"], B["c"], B["atr"], B["day"], B["mins"]
    n = len(t)
    hh = B["hh"]
    Ht, Hh, Hl = hh.time.to_numpy(), hh.high.to_numpy(float), hh.low.to_numpy(float)
    piv = []   # (confirm_time, price)
    for j in range(2, len(Ht) - 2):
        if Hh[j] > max(Hh[j - 2], Hh[j - 1]) and Hh[j] > max(Hh[j + 1], Hh[j + 2]):
            piv.append((Ht[j + 2] + 3600, Hh[j]))
        if Hl[j] < min(Hl[j - 2], Hl[j - 1]) and Hl[j] < min(Hl[j + 1], Hl[j + 2]):
            piv.append((Ht[j + 2] + 3600, Hl[j]))
    piv.sort()
    pt = np.array([p[0] for p in piv])
    pp = np.array([p[1] for p in piv])
    sig3 = []
    sup = np.full(n, np.nan)
    res = np.full(n, np.nan)
    # per-level state: key -> dict(up_b, dn_b, used_up, used_dn)
    state = {}
    prev_hl = None
    day_starts = []   # (day, start time) for the 5-day pivot window
    cur_day, dh, dl, onh, onl = None, -1e18, 1e18, -1e18, 1e18
    for i in range(1, n):
        if day[i] != cur_day:
            if cur_day is not None:
                prev_hl = (dh, dl)
            cur_day, dh, dl, onh, onl = day[i], -1e18, 1e18, -1e18, 1e18
            day_starts.append(t[i])
            state = {k: v for k, v in state.items() if k[0] == "p"}   # PD/ON levels reset each day
        # level set at bar i (known at bar i's close; built from completed info only)
        lv = {}
        t0 = day_starts[-5] if len(day_starts) >= 5 else day_starts[0]
        a = np.searchsorted(pt, t0, side="left")
        b = np.searchsorted(pt, t[i] + 300, side="right")
        for q in range(a, b):
            lv[("p", round(pp[q], 2))] = pp[q]
        if prev_hl is not None:
            lv[("pdh",)] = prev_hl[0]
            lv[("pdl",)] = prev_hl[1]
        if mins[i] >= 9 * 60 + 30 and mins[i] < 17 * 60 and onh > -1e17:
            lv[("onh",)] = onh
            lv[("onl",)] = onl
        A = atr[i - 1]
        for key, L in lv.items():
            st = state.get(key)
            if st is None:
                st = state[key] = {"up": -1, "dn": -1, "uu": False, "ud": False}
            # retest first (a break bar cannot be its own retest)
            if st["up"] >= 0:
                if c[i] < L - 0.25 * A or i - st["up"] > 24:
                    st["up"] = -1
                elif not st["uu"] and l[i] <= L + 0.1 * A and c[i] > L:
                    sig3.append((i, 1, min(l[i], L - 0.25 * A) - TICK))
                    st["uu"] = True
            if st["dn"] >= 0:
                if c[i] > L + 0.25 * A or i - st["dn"] > 24:
                    st["dn"] = -1
                elif not st["ud"] and h[i] >= L - 0.1 * A and c[i] < L:
                    sig3.append((i, -1, max(h[i], L + 0.25 * A) + TICK))
                    st["ud"] = True
            if c[i] > L + 0.1 * A and c[i - 1] <= L + 0.1 * A and not st["uu"]:
                st["up"] = i
            if c[i] < L - 0.1 * A and c[i - 1] >= L - 0.1 * A and not st["ud"]:
                st["dn"] = i
            if st["up"] >= 0 and L < c[i]:
                if np.isnan(sup[i]) or L > sup[i]:
                    sup[i] = L
            if st["dn"] >= 0 and L > c[i]:
                if np.isnan(res[i]) or L < res[i]:
                    res[i] = L
        # update today's running H/L after the bar (so the level set never uses bar i itself)
        dh, dl = max(dh, h[i]), min(dl, l[i])
        if mins[i] >= 18 * 60 or mins[i] < 9 * 60 + 30:
            onh, onl = max(onh, h[i]), min(onl, l[i])
    return sig3, sup, res


# ---------------------------------------------------------------- signals
def sig_ribbon(B, f, m, s, i):
    E, c, h, l = B["E"], B["c"], B["h"], B["l"]
    ef, em, es = E[f], E[m], E[s]
    out = 0
    if B["htf"][i] == 1 and ef[i - 1] > em[i - 1] > es[i - 1]:
        if min(l[i - 2:i + 1] - em[i - 2:i + 1]) <= 0 and (c[i - 2:i + 1] > es[i - 2:i + 1]).all() \
                and c[i] > ef[i] and c[i] > h[i - 1]:
            out = 1
    if B["htf"][i] == -1 and ef[i - 1] < em[i - 1] < es[i - 1]:
        if max(h[i - 2:i + 1] - em[i - 2:i + 1]) >= 0 and (c[i - 2:i + 1] < es[i - 2:i + 1]).all() \
                and c[i] < ef[i] and c[i] < l[i - 1]:
            out = -1
    return out


def build_signals(B):
    n = len(B["t"])
    h, l = B["h"], B["l"]
    S = {}
    rib = {}
    for (f, m, s) in ((8, 13, 21), (9, 21, 50)):
        lst = []
        for i in range(60, n - 1):
            sd = sig_ribbon(B, f, m, s, i)
            if sd:
                stop = (l[i - 4:i + 1].min() - TICK) if sd == 1 else (h[i - 4:i + 1].max() + TICK)
                lst.append((i, sd, stop))
        rib[(f, m, s)] = lst
    mc, sg, hist, htf = B["macd"], B["sig"], B["hist"], B["htf"]
    cu = (mc > sg) & (np.r_[True, mc[:-1] <= sg[:-1]])
    cd = (mc < sg) & (np.r_[True, mc[:-1] >= sg[:-1]])
    macd_any, macd_zero = [], []
    for i in np.nonzero(cu | cd)[0]:
        if i < 60 or i >= n - 1:
            continue
        sd = 1 if cu[i] else -1
        if htf[i] != sd:
            continue
        stop = (l[i - 9:i + 1].min() - TICK) if sd == 1 else (h[i - 9:i + 1].max() + TICK)
        macd_any.append((i, sd, stop))
        if (sd == 1 and mc[i] < 0) or (sd == -1 and mc[i] > 0):
            macd_zero.append((i, sd, stop))
    sig3, sup, res = levels_and_flips(B)
    for tg in TARGETS:
        for r in rib:
            S[f"F1_rib{r[0]}-{r[1]}-{r[2]}_{tg}R"] = (rib[r], tg)
        S[f"F2_macd_zero_{tg}R"] = (macd_zero, tg)
        S[f"F2_macd_any_{tg}R"] = (macd_any, tg)
        S[f"F3_flip_htf_{tg}R"] = ([x for x in sig3 if htf[x[0]] == x[1]], tg)
        S[f"F3_flip_all_{tg}R"] = (sig3, tg)
    # F4 confluence on ribbon 9/21/50
    a = B["atr"]
    crossed = cu | cd
    f4r, f4c = [], []
    for (i, sd, stop) in rib[(9, 21, 50)]:
        if sd == 1:
            pl = l[i - 2:i + 1].min()
            near = not np.isnan(sup[i]) and abs(pl - sup[i]) <= 0.5 * a[i - 1]
        else:
            pl = h[i - 2:i + 1].max()
            near = not np.isnan(res[i]) and abs(pl - res[i]) <= 0.5 * a[i - 1]
        if not near:
            continue
        if (hist[i] - hist[i - 1]) * sd > 0:
            f4r.append((i, sd, stop))
        if any(crossed[k] and (mc[k] - sg[k]) * sd > 0 for k in range(i - 2, i + 1)):
            f4c.append((i, sd, stop))
    for tg in TARGETS:
        S[f"F4_conf_histrise_{tg}R"] = (f4r, tg)
        S[f"F4_conf_macdx_{tg}R"] = (f4c, tg)
    return S


# ---------------------------------------------------------------- simulation
def sim_trade(B, i, sd, stop, tg, risk):
    o, h, l, c, atr, day, mins = B["o"], B["h"], B["l"], B["c"], B["atr"], B["day"], B["mins"]
    n = len(o)
    e = o[i + 1] + sd * TICK
    dist = (e - stop) * sd
    A = atr[i]
    if dist <= 0 or dist < 0.3 * A or dist > 3 * A:
        return None
    q = int(risk // (dist * PT))
    if q < 1:
        return None
    tgt = e + sd * tg * dist
    mae = 0.0
    j = i + 1
    x, kind = None, None
    while j < n:
        if day[j] != day[i] or (mins[j] >= 15 * 60 + 55 and mins[j] < 18 * 60):
            if day[j] != day[i]:
                x, kind, j = c[j - 1], "time", j - 1
            else:
                x, kind = o[j] - sd * TICK, "time"
            break
        adv = (e - l[j]) if sd == 1 else (h[j] - e)
        mae = max(mae, min(adv, dist))
        hit_s = (l[j] <= stop) if sd == 1 else (h[j] >= stop)
        hit_t = (h[j] >= tgt) if sd == 1 else (l[j] <= tgt)
        if hit_s:
            x = (min(stop, o[j]) if sd == 1 else max(stop, o[j])) - sd * TICK
            kind = "stop"
            break
        if hit_t:
            x, kind = tgt, "target"
            break
        j += 1
    if x is None:
        return None
    pnl = (x - e) * sd * PT * q - COMM * q
    return dict(i=i, xj=j, side=sd, entry=e, stop=stop, exit=x, kind=kind, q=q, risk_pts=dist,
                usd=pnl, usd_stress=pnl - STRESS * q, R=(x - e) * sd / dist, mae_usd=mae * PT * q + COMM * q)


def run(B, sigs, tg, risk):
    trades, busy, cnt = [], -1, {}
    for (i, sd, stop) in sigs:
        if i <= busy or not entry_ok(B, i):
            continue
        dd = B["day"][i]
        if cnt.get(dd, 0) >= MAXDAY:
            continue
        tr = sim_trade(B, i, sd, stop, tg, risk)
        if tr is None:
            continue
        cnt[dd] = cnt.get(dd, 0) + 1
        busy = tr["xj"]
        trades.append(tr)
    return trades


# ---------------------------------------------------------------- stats
def span_mask(B, tr, sp):
    a, b = (np.datetime64(x) for x in SPANS[sp])
    return [x for x in tr if a <= B["day"][x["i"]] <= b]


def stats(B, tr, sp, key="usd"):
    a, b = (np.datetime64(x) for x in SPANS[sp])
    weeks = (b - a).astype(int) / 7.0
    months = (b - a).astype(int) / 30.44
    p = np.array([x[key] for x in tr]) if tr else np.zeros(0)
    gw, gl = p[p > 0].sum(), -p[p < 0].sum()
    eq = np.cumsum(p) if len(p) else np.zeros(1)
    dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()) if len(p) else 0.0
    return dict(n=len(p), tpw=round(len(p) / weeks, 2), win=round(100 * (p > 0).mean(), 1) if len(p) else 0,
                pf=round(gw / gl, 2) if gl > 0 else None, net=round(float(p.sum())), mo=round(float(p.sum()) / months),
                maxdd=round(dd), avgR=round(float(np.mean([x["R"] for x in tr])), 3) if tr else 0)


def eval_speed(B, tr, sp, target, ml, soft):
    a, b = (np.datetime64(x) for x in SPANS[sp])
    days = np.unique(B["day"][(B["day"] >= a) & (B["day"] <= b) & (B["wd"] != 5)])
    byday = {}
    for x in tr:
        byday.setdefault(B["day"][x["i"]], []).append(x)
    res = []
    for s0 in range(len(days)):
        bal, peak, floor, out = 0.0, 0.0, -ml, None
        for k in range(s0, len(days)):
            dp = 0.0
            for x in byday.get(days[k], []):
                if dp <= -soft:
                    break
                if bal + dp - x["mae_usd"] <= floor:
                    out = ("fail", k - s0 + 1)
                    break
                dp += x["usd"]
                if bal + dp >= target:
                    out = ("pass", k - s0 + 1)
                    break
            if out:
                break
            bal += dp
            peak = max(peak, bal)
            floor = min(peak - ml, 100.0)
        res.append(out or ("open", len(days) - s0))
    pd_ = [d for r, d in res if r == "pass"]
    N = len(res)
    f = lambda kind, lim: round(100 * sum(1 for r, d in res if r == kind and d <= lim) / N, 1)
    return dict(starts=N, med_days_pass=float(np.median(pd_)) if pd_ else None, pass10=f("pass", 10), fail10=f("fail", 10),
                pass30=f("pass", 30), fail30=f("fail", 30))


def placebo(B, tr, tg, risk, runs=200, seed=7):
    """same entries / stop distance / target R, random side. p = share of runs with net >= the real net."""
    rng = np.random.default_rng(seed)
    real = sum(x["usd"] for x in tr)
    nets = []
    for _ in range(runs):
        tot = 0.0
        for x in tr:
            sd = int(rng.choice((-1, 1)))
            e0 = B["o"][x["i"] + 1]
            stop = (e0 + sd * TICK) - sd * x["risk_pts"]
            r = sim_trade(B, x["i"], sd, stop, tg, risk)
            tot += r["usd"] if r else 0.0
        nets.append(tot)
    nets = np.array(nets)
    return dict(real=round(real), placebo_med=round(float(np.median(nets))), p=round(float((nets >= real).mean()), 3))


def main():
    B = load()
    S = build_signals(B)
    out = {}
    for name, (sigs, tg) in S.items():
        sigs = sorted(sigs)
        tr = run(B, sigs, tg, 250.0)
        row = {sp: stats(B, span_mask(B, tr, sp), sp) for sp in SPANS}
        row["REF_stress"] = stats(B, span_mask(B, tr, "REF"), "REF", "usd_stress")
        row["H2_stress"] = stats(B, span_mask(B, tr, "H2"), "H2", "usd_stress")
        ref = span_mask(B, tr, "REF")
        yrs = {}
        for x in ref:
            y = str(B["day"][x["i"]])[:4]
            y = "2021-22" if y in ("2021", "2022") else y
            yrs[y] = yrs.get(y, 0) + x["usd"]
        row["REF_years"] = {k: round(v) for k, v in sorted(yrs.items())}
        out[name] = row
        print(f"{name:28s} " + " | ".join(f"{sp} n{row[sp]['n']} {row[sp]['tpw']}/wk PF {row[sp]['pf']} ${row[sp]['mo']}/mo"
                                         for sp in SPANS), flush=True)
    elig = {k: v for k, v in out.items() if v["H1"]["tpw"] >= 5}
    pick = max(elig, key=lambda k: elig[k]["H1"]["net"]) if elig else None
    all3 = [k for k, v in out.items() if all((v[sp]["pf"] or 0) > 1.05 and v[sp]["net"] > 0 for sp in SPANS)]
    res = dict(variants=out, pick=pick, n_variants=len(out), pass_all3_pf105=all3)
    if pick:
        sigs, tg = S[pick]
        tr25 = run(B, sorted(sigs), tg, 250.0)
        tr50 = run(B, sorted(sigs), tg, 500.0)
        ev = {}
        for sp in SPANS:
            ev[sp] = {"25K_$250": eval_speed(B, span_mask(B, tr25, sp), sp, 1500, 1000, 600),
                      "50K_$500": eval_speed(B, span_mask(B, tr50, sp), sp, 3000, 2000, 1000)}
        oos = span_mask(B, tr25, "H2") + span_mask(B, tr25, "REF")
        res["pick_eval"] = ev
        res["pick_placebo_oos"] = placebo(B, oos, tg, 250.0)
        v = out[pick]
        yrs_pos = sum(1 for y in v["REF_years"].values() if y > 0)
        res["pick_pass"] = bool((v["H2"]["pf"] or 0) > 1.10 and v["H2"]["net"] > 0 and (v["REF"]["pf"] or 0) > 1.05
                                and v["REF"]["net"] > 0 and yrs_pos >= 3 and all(v[sp]["tpw"] >= 5 for sp in SPANS)
                                and res["pick_placebo_oos"]["p"] < 0.05)
        pd.DataFrame([{k: x[k] for k in ("side", "kind", "q", "risk_pts", "usd", "R")} |
                      {"day": str(B["day"][x["i"]]), "et_min": int(B["mins"][x["i"] + 1])} for x in tr25]
                     ).to_csv(os.path.join(HERE, "trades_pick.csv"), index=False)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print("PICK", pick, json.dumps({k: res[k] for k in res if k != "variants"}, default=str, indent=1))


if __name__ == "__main__":
    main()
