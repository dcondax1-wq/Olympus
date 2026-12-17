"""Night 1217, ADDENDUM C (DESIGN.md, commit 086dd24f, written before this run): the inventory's remaining NQ gaps.

    python -X utf8 research/edge_1217/leftovers.py       # -> results_leftovers.json

DIXL / DIXS (DIX as a next-day direction), OPENLOC (open location vs yesterday's TPO value area: table only), IND (Stochastic,
CCI, Supertrend, Ichimoku, Heikin-Ashi on NQ 5m). Paper research only.
"""
from __future__ import annotations

import bisect
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import tpo  # noqa: E402

PV, COST, TICK = tpo.PV, tpo.COST, tpo.TICK
SPANS = tpo.SPANS
BAR = tpo.BAR_SPANS


# ============================================================================================== DIX
def dix_rules(days, seeds=1000):
    g = pd.read_csv(os.path.join(ROOT, "data", "GEX_1d.csv"))
    g = g.dropna(subset=["dix"]).sort_values("date")
    dates, dix = g.date.astype(str).tolist(), g.dix.astype(float).to_numpy()
    pct = np.full(len(dix), np.nan)
    for i in range(251, len(dix)):
        w = dix[i - 251:i + 1]
        pct[i] = (w < dix[i]).mean() + 0.5 * (w == dix[i]).mean()
    # every session's long and short day trade (09:30 open -> 15:55 close, stop 1 x ADR14)
    sess = []
    for x in days:
        if not np.isfinite(x.adr) or len(x.o) < 70:
            continue
        k = bisect.bisect_left(dates, x.date) - 1          # latest DIX date strictly before the session
        if k < 0 or not np.isfinite(pct[k]):
            continue
        row = {"day": x.date, "pct": float(pct[k])}
        for d in (1, -1):
            entry = x.o[0]
            stop = entry - d * x.adr
            pts, worst, kind, bar = tpo._exit_scan(x, 0, d, entry, stop, entry + d * 1e9)
            row[d] = {"pts": float(pts), "usd": float(pts * PV - COST), "risk": float(x.adr), "worst": float(worst), "kind": kind}
        sess.append(row)
    out = {}
    rng = np.random.default_rng(1217)
    for name, d, sel in (("DIXL", 1, lambda r: r["pct"] >= 0.80), ("DIXS", -1, lambda r: r["pct"] <= 0.20)):
        res = {"spans": {}}
        tot_real, pool_all = 0.0, []
        T = []
        for sp, (a, z) in SPANS.items():
            pool = [r for r in sess if a <= r["day"] <= z]
            nd = len([x for x in days if a <= x.date <= z])
            pick = [r for r in pool if sel(r)]
            u = np.array([r[d]["usd"] for r in pick]) if pick else np.array([])
            gg, ll = u[u > 0].sum(), -u[u < 0].sum()
            eq = np.cumsum(u) if len(u) else np.array([0.0])
            dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min()) if len(u) else 0.0
            allu = np.array([r[d]["usd"] for r in pool]) if pool else np.array([])
            res["spans"][sp] = {"n": len(pick), "per_wk": round(len(pick) / (nd / 5.0), 2) if nd else None,
                                "pf": round(gg / ll, 2) if ll > 0 else None, "net": round(float(u.sum())),
                                "mo": round(float(u.sum()) / (nd / 21.0)) if nd else None, "dd": round(dd),
                                "win": round(100 * float((u > 0).mean()), 1) if len(u) else None,
                                "all_days_same_side_net": round(float(allu.sum())), "all_days_n": len(pool),
                                "net400": round(float(sum(max(1, int(400 // (r[d]["risk"] * PV + COST))) * r[d]["usd"] for r in pick)))}
            tot_real += float(u.sum())
            pool_all.append((allu, len(pick)))
            T += [{"day": r["day"], "d": d, "risk": r[d]["risk"], "pts": r[d]["pts"], "worst": r[d]["worst"],
                   "usd": r[d]["usd"]} for r in pick]
        ge = 0
        for _ in range(seeds):
            s = 0.0
            for allu, n in pool_all:
                if n and len(allu):
                    s += rng.choice(allu, size=n, replace=False).sum()
            if s >= tot_real:
                ge += 1
        res["placebo_p_random_days"] = round((ge + 1) / (seeds + 1), 4)
        res["eval50"] = {sp: tpo.eval_sim([t for t in T if SPANS[sp][0] <= t["day"] <= SPANS[sp][1]],
                                          [x.date for x in days if SPANS[sp][0] <= x.date <= SPANS[sp][1]], 3000.0, 2000.0, 40)
                         for sp in SPANS}
        out[name] = res
    adj = tpo.holm([out[k]["placebo_p_random_days"] for k in ("DIXL", "DIXS")])
    for k, a in zip(("DIXL", "DIXS"), adj):
        out[k]["holm_p"] = round(a, 4)
        S = out[k]["spans"]
        ok = all(S[s]["n"] and S[s]["net"] > 0 and (S[s]["pf"] or 0) >= 1.15 for s in BAR)
        ok = ok and S["2026H1"]["n"] >= 10 and S["2026H2"]["n"] >= 10 and a < 0.05
        ok = ok and all(2.0 <= (S[s]["per_wk"] or 0) <= 4.0 for s in ("2026H1", "2026H2"))
        out[k]["survivor"] = bool(ok)
    return out


# ============================================================================================== open location
def tpo_va(p, share=0.70):
    c = p.counts
    tot = c.sum()
    pk = int(round((p.poc - p.base) / p.r - 0.5))
    i = j = pk
    acc = c[pk]
    while acc < share * tot and (i > 0 or j < len(c) - 1):
        up = c[j + 1:j + 3].sum() if j < len(c) - 1 else -1
        dn = c[max(0, i - 2):i].sum() if i > 0 else -1
        if up >= dn:
            s = min(2, len(c) - 1 - j)
            acc += c[j + 1:j + 1 + s].sum()
            j += s
        else:
            s = min(2, i)
            acc += c[i - s:i].sum()
            i -= s
    return p.base + (j + 1) * p.r, p.base + i * p.r


def openloc(days):
    cells = ("above prior high", "above VAH (in range)", "inside value", "below VAL (in range)", "below prior low")
    rows = {sp: {c: [] for c in cells} for sp in SPANS}
    for x in days:
        p = x.prev
        if p is None or p.counts is None or len(x.o) < 70:
            continue
        vah, val = tpo_va(p)
        O = x.o[0]
        c = (cells[0] if O > p.H else cells[1] if O > vah else cells[2] if O >= val else cells[3] if O >= p.L else cells[4])
        mv = x.c[-1] - O
        inside = val <= x.c[-1] <= vah
        for sp, (a, z) in SPANS.items():
            if a <= x.date <= z:
                rows[sp][c].append((mv, inside))
    out = {}
    for sp in SPANS:
        out[sp] = {}
        for c in cells:
            r = rows[sp][c]
            if not r:
                out[sp][c] = {"n": 0}
                continue
            mv = np.array([q[0] for q in r])
            t = float(mv.mean() / (mv.std(ddof=1) / np.sqrt(len(mv)))) if len(mv) > 2 and mv.std() > 0 else None
            out[sp][c] = {"n": len(r), "pct_close_up": round(100 * float((mv > 0).mean()), 1), "mean_pts": round(float(mv.mean()), 1),
                          "t": round(t, 2) if t is not None else None,
                          "pct_close_inside_prior_value": round(100 * float(np.mean([q[1] for q in r])), 1)}
    leads = []
    for c in cells:
        ms = [out[s][c].get("mean_pts") for s in BAR]
        if None in ms:
            continue
        same = all(m > 1.45 for m in ms) or all(m < -1.45 for m in ms)
        if same and abs(out["2021-25"][c].get("t") or 0) >= 2:
            leads.append(c)
    return {"table": out, "leads": leads}


# ============================================================================================== indicators
def load_series():
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    d["date"] = et.dt.date.astype(str)
    d["hm"] = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    d["wd"] = et.dt.weekday.to_numpy()
    return d.reset_index(drop=True)


def wilder(x, n):
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    for i in range(n, len(x)):
        out[i] = out[i - 1] + (x[i] - out[i - 1]) / n
    return out


def indicators(d):
    O, H, L, C = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.concatenate([[C[0]], C[:-1]])
    tr = np.maximum(H - L, np.maximum(np.abs(H - pc), np.abs(L - pc)))
    atr14 = wilder(tr, 14)
    s = pd.Series
    hh14, ll14 = s(H).rolling(14).max().to_numpy(), s(L).rolling(14).min().to_numpy()
    raw = 100 * (C - ll14) / np.where(hh14 - ll14 > 0, hh14 - ll14, np.nan)
    k = s(raw).rolling(3).mean().to_numpy()
    dd = s(k).rolling(3).mean().to_numpy()
    tp = (H + L + C) / 3
    sma = s(tp).rolling(20).mean()
    md = s(tp).rolling(20).apply(lambda w: np.abs(w - w.mean()).mean(), raw=True)
    cci = ((tp - sma) / (0.015 * md)).to_numpy()
    # Supertrend (10, 3)
    atr10 = wilder(tr, 10)
    mid = (H + L) / 2
    bu, bl = mid + 3 * atr10, mid - 3 * atr10
    fu, fl = bu.copy(), bl.copy()
    trend = np.zeros(len(C), dtype=int)
    for i in range(1, len(C)):
        if not np.isfinite(atr10[i]):
            continue
        fu[i] = bu[i] if (not np.isfinite(fu[i - 1]) or bu[i] < fu[i - 1] or C[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = bl[i] if (not np.isfinite(fl[i - 1]) or bl[i] > fl[i - 1] or C[i - 1] < fl[i - 1]) else fl[i - 1]
        prev = trend[i - 1] if trend[i - 1] != 0 else 1
        if prev == 1:
            trend[i] = -1 if C[i] < fl[i] else 1
        else:
            trend[i] = 1 if C[i] > fu[i] else -1
    # Ichimoku (9, 26, 52)
    ten = (s(H).rolling(9).max() + s(L).rolling(9).min()).to_numpy() / 2
    kij = (s(H).rolling(26).max() + s(L).rolling(26).min()).to_numpy() / 2
    sa = (ten + kij) / 2
    sb = (s(H).rolling(52).max() + s(L).rolling(52).min()).to_numpy() / 2
    ca = np.concatenate([np.full(26, np.nan), sa[:-26]])
    cb = np.concatenate([np.full(26, np.nan), sb[:-26]])
    # Heikin-Ashi
    hc = (O + H + L + C) / 4
    ho = np.empty(len(C))
    ho[0] = (O[0] + C[0]) / 2
    for i in range(1, len(C)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    hh = np.maximum(H, np.maximum(ho, hc))
    hl = np.minimum(L, np.minimum(ho, hc))
    return dict(O=O, H=H, L=L, C=C, atr=atr14, k=k, d=dd, cci=cci, st=trend, ten=ten, kij=kij, ca=ca, cb=cb, ho=ho, hc=hc, hh=hh, hl=hl)


def signals(I, rule):
    n = len(I["C"])
    sig = np.zeros(n, dtype=int)
    i = np.arange(1, n)
    if rule == "STOCH":
        k, d = I["k"], I["d"]
        up = (k[i - 1] < d[i - 1]) & (k[i] > d[i]) & (k[i - 1] <= 20)
        dn = (k[i - 1] > d[i - 1]) & (k[i] < d[i]) & (k[i - 1] >= 80)
    elif rule == "CCI":
        c = I["cci"]
        up = (c[i - 1] < -100) & (c[i] >= -100)
        dn = (c[i - 1] > 100) & (c[i] <= 100)
    elif rule == "SUPERTREND":
        t = I["st"]
        up = (t[i - 1] == -1) & (t[i] == 1)
        dn = (t[i - 1] == 1) & (t[i] == -1)
    elif rule == "ICHIMOKU":
        te, kj, C = I["ten"], I["kij"], I["C"]
        top, bot = np.fmax(I["ca"], I["cb"]), np.fmin(I["ca"], I["cb"])
        up = (te[i - 1] <= kj[i - 1]) & (te[i] > kj[i]) & (C[i] > top[i])
        dn = (te[i - 1] >= kj[i - 1]) & (te[i] < kj[i]) & (C[i] < bot[i])
    else:  # HEIKIN
        ho, hc, hl, hh = I["ho"], I["hc"], I["hl"], I["hh"]
        g = hc > ho
        r = hc < ho
        i2 = np.arange(2, n)
        up2 = g[i2] & (np.minimum(ho[i2], hc[i2]) - hl[i2] <= TICK / 2) & r[i2 - 1] & r[i2 - 2]
        dn2 = r[i2] & (hh[i2] - np.maximum(ho[i2], hc[i2]) <= TICK / 2) & g[i2 - 1] & g[i2 - 2]
        sig[i2[up2]] = 1
        sig[i2[dn2]] = -1
        return sig
    sig[i[np.nan_to_num(up, nan=0).astype(bool)]] = 1
    sig[i[np.nan_to_num(dn, nan=0).astype(bool)]] = -1
    return sig


def walk_series(I, a, last, d, stop, tgt):
    O, H, L, C = I["O"], I["H"], I["L"], I["C"]
    entry = O[a]
    worst = 0.0
    for j in range(a, last + 1):
        if d > 0:
            if j > a and O[j] <= stop:
                return O[j] - entry, min(worst, O[j] - entry), "stop", j
            if L[j] <= stop:
                return stop - entry, stop - entry, "stop", j
            if H[j] > tgt:
                return tgt - entry, min(worst, L[j] - entry), "target", j
            worst = min(worst, L[j] - entry)
        else:
            if j > a and O[j] >= stop:
                return entry - O[j], min(worst, entry - O[j]), "stop", j
            if H[j] >= stop:
                return entry - stop, entry - stop, "stop", j
            if L[j] < tgt:
                return entry - tgt, min(worst, entry - H[j]), "target", j
            worst = min(worst, entry - H[j])
    return (C[last] - entry) * d, worst, "time", last


def ind_trades(dfr, I, rule):
    sig = signals(I, rule)
    hm, date, wd = dfr.hm.to_numpy(), dfr.date.to_numpy(), dfr.wd.to_numpy()
    rth = (hm >= 570) & (hm <= 955) & (wd < 5)
    # last RTH bar index of each date
    last_of = {}
    for i in np.flatnonzero(rth):
        last_of[date[i]] = i
    out, free = [], 0
    for i in np.flatnonzero((sig != 0) & (hm >= 565) & (hm <= 895) & (wd < 5)):
        if i < free or i + 1 >= len(hm) or date[i + 1] != date[i] or hm[last_of.get(date[i], 0)] != 955:
            continue
        d = int(sig[i])
        atr = I["atr"][i]
        if not np.isfinite(atr):
            continue
        a = i + 1
        entry = I["O"][a]
        risk = 1.5 * atr
        if not (tpo.MIN_RISK <= risk <= tpo.MAX_RISK):
            continue
        stop, tgt = entry - d * risk, entry + d * 2 * risk
        last = last_of[date[i]]
        pts, worst, kind, j = walk_series(I, a, last, d, stop, tgt)
        fp, _, _, _ = walk_series(I, a, last, -d, entry + d * risk, entry - d * 2 * risk)
        out.append({"day": date[i], "d": d, "risk": float(risk), "pts": float(pts), "worst": float(worst), "kind": kind,
                    "usd": float(pts * PV - COST), "usd_flip": float(fp * PV - COST), "ebar": int(a)})
        free = j + 1
    return out


def main(seeds=1000):
    days = tpo.load()
    res = {"made": "2026-12-17", "design": "DESIGN.md addendum C (086dd24f)", "cost_per_micro_rt": COST}
    res["DIX"] = dix_rules(days, seeds)
    for k, v in res["DIX"].items():
        print(k, json.dumps(v["spans"]), "p", v["placebo_p_random_days"], "holm", v["holm_p"], "survivor", v["survivor"])
    res["OPENLOC"] = openloc(days)
    for sp, t in res["OPENLOC"]["table"].items():
        print("OPENLOC", sp, json.dumps(t))
    print("OPENLOC leads:", res["OPENLOC"]["leads"])
    dfr = load_series()
    I = indicators(dfr)
    rules = ("STOCH", "CCI", "SUPERTREND", "ICHIMOKU", "HEIKIN")
    alld = [x.date for x in days]
    ind = {}
    for r in rules:
        T = ind_trades(dfr, I, r)
        row = {"spans": {}, "spans400": {}, "eval50": {}}
        tpo.fixed_risk(T, 400.0, False, "400")
        for sp, (a, z) in SPANS.items():
            ds = [x for x in alld if a <= x <= z]
            TT = [t for t in T if a <= t["day"] <= z]
            for t in TT:
                t["R"] = t["pts"] / t["risk"]
            row["spans"][sp] = tpo.stats(TT, len(ds))
            row["spans400"][sp] = tpo.stats(TT, len(ds), "usd400")
            row["eval50"][sp] = tpo.eval_sim(TT, ds, 3000.0, 2000.0, 40)
        row["placebo_p"] = tpo.placebo_p(T, seeds)
        ind[r] = row
    adj = tpo.holm([ind[r]["placebo_p"] or 1.0 for r in rules])
    for r, a in zip(rules, adj):
        ind[r]["holm_p"] = round(a, 4)
        S = ind[r]["spans"]
        ok = all(S[s].get("n", 0) and S[s]["net"] > 0 and (S[s]["pf"] or 0) >= 1.15 for s in BAR)
        ok = ok and S["2026H1"].get("n", 0) >= 10 and S["2026H2"].get("n", 0) >= 10 and a < 0.05
        ok = ok and all(2.0 <= (S[s].get("per_wk") or 0) <= 4.0 for s in ("2026H1", "2026H2"))
        ind[r]["survivor"] = bool(ok)
        print(r, " | ".join(f"{s}: n {S[s].get('n', 0)} wk {S[s].get('per_wk')} pf {S[s].get('pf')} net {S[s].get('net')}" for s in SPANS),
              "| p", ind[r]["placebo_p"], "holm", ind[r]["holm_p"], "survivor", ind[r]["survivor"])
    res["IND"] = ind
    json.dump(res, open(os.path.join(HERE, "results_leftovers.json"), "w"), indent=1, default=float)
    return res


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
