"""s-combo-fwd: adversarial red team of s-combo book A (O5 + WVB + S4-5m + ACDC) and A- (O5 + S4-5m + ACDC). Rules NOT changed.
RESEARCH ONLY: never touches engine/, live_model*.json, server.py, sizing, arming; no orders.

    python -X utf8 research/foundry/s-combo-fwd/redteam.py            # -> redteam.json (+ printout), ~6 min
    python -X utf8 research/foundry/s-combo-fwd/redteam.py --quick    # 40 selection draws, 400 MFFU paths (plumbing)

Imports s-combo's own members.py / pick.py / combo.py (book, rule M, replay signals) and s-funded's copy of s-prop's MFFU sim
(sprop/, copied unchanged from night-1223-s-funded @ 697d789b). Checks copy s-regime-fwd/redteam.py.
"""
from __future__ import annotations

import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FOUNDRY))
sys.path[:0] = [os.path.join(FOUNDRY, "s-combo"), ROOT, os.path.join(ROOT, "tools", "quant")]
import combo as C  # noqa: E402
import members as MB  # noqa: E402
import pick as PK  # noqa: E402

H = MB.H
QUICK = "--quick" in sys.argv
NSEL = 40 if QUICK else 500
PATHS = 400 if QUICK else 4000
RISK = 250.0
SEED = 23
PER = H.PERIODS + [("2026 all (to 12-17)", "2026-01-01", H.END)]
BOOKS = {"A": 0.30, "A-": 0.20}
PUB = {"A": [57311, 1124, 2278, 1656], "A-": [33480, 2473, 1110, 1494]}


# ------------------------------------------------------------------------------------------------ helpers
def pf(x):
    x = np.asarray(x, float)
    g, l_ = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l_), 3) if l_ > 0 else None


def dd(x):
    if len(x) == 0:
        return 0.0
    eq = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())


def win(t, a, b):
    return t[(t["day"] >= pd.Timestamp(a)) & (t["day"] <= pd.Timestamp(b))]


def per(t):
    out = []
    for nm, a, b in PER:
        x = win(t, a, b).sort_values("entry_t")["usd"].to_numpy(float)
        out.append({"period": nm, "trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x), "max_dd": round(dd(x), 0),
                    "win": round(100 * float((x > 0).mean()), 1) if len(x) else None})
    return out


def nets(t):
    return [r["net"] for r in per(t)]


def book(cap):
    mem, _, _ = PK.pick(cap=cap)
    return C.book_of(mem).reset_index(drop=True), [m["id"] for m in mem], mem


# ------------------------------------------------------------------------------------------------ 1. re-run
def rerun(T, key):
    p = per(T)
    return {"periods": p, "published": PUB[key], "match": all(abs(p[i]["net"] - PUB[key][i]) <= 1 for i in range(4))}


# ------------------------------------------------------------------------------------------------ 2. concentration
def concentration(T, ids):
    c = {"drop_top_trades": [], "drop_top5_days": [], "drop_member": {}, "drop_top_member": [], "per_year": {},
         "per_year_by_member": {}, "per_period_by_member": {}}
    for nm, a, b in PER:
        x = win(T, a, b)
        u = x["usd"]
        d5 = x.groupby("day")["usd"].sum().nlargest(5)
        c["drop_top_trades"].append({"period": nm, "net": round(float(u.sum()), 0), "top3": round(float(u.nlargest(3).sum()), 0),
                                     "without_top3": round(float(u.sum() - u.nlargest(3).sum()), 0),
                                     "without_top5": round(float(u.sum() - u.nlargest(5).sum()), 0),
                                     "without_top10": round(float(u.sum() - u.nlargest(10).sum()), 0)})
        c["drop_top5_days"].append({"period": nm, "top5_days": round(float(d5.sum()), 0),
                                    "without_top5_days": round(float(x[~x["day"].isin(d5.index)]["usd"].sum()), 0)})
        bm = x.groupby("member")["usd"].sum()
        top = bm.idxmax()
        c["drop_top_member"].append({"period": nm, "top": top, "top_net": round(float(bm.max()), 0),
                                     "without": round(float(x[x["member"] != top]["usd"].sum()), 0)})
        c["per_period_by_member"][nm] = bm.round(0).to_dict()
    for m in ids:
        c["drop_member"][m] = nets(T[T["member"] != m])
    y = T["day"].dt.year
    for yr in sorted(y.unique()):
        x = T[y == yr].sort_values("entry_t")["usd"].to_numpy(float)
        c["per_year"][int(yr)] = {"trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x), "max_dd": round(dd(x), 0),
                                  "win": round(100 * float((x > 0).mean()), 1)}
        c["per_year_by_member"][int(yr)] = T[y == yr].groupby("member")["usd"].sum().round(0).to_dict()
    mon = T.groupby(T["day"].dt.to_period("M"))["usd"].sum()
    c["months"], c["losing_months"] = int(len(mon)), int((mon < 0).sum())
    m26 = mon[mon.index >= pd.Period("2026-01", "M")]
    c["months_2026"], c["losing_months_2026"] = int(len(m26)), int((m26 < 0).sum())
    c["months_2026_list"] = {str(k): round(float(v), 0) for k, v in m26.items()}
    c["worst_month"] = {str(mon.idxmin()): round(float(mon.min()), 0)}
    c["top10_trades"] = T.nlargest(10, "usd")[["day", "member", "r", "usd", "risk_pts"]].assign(day=lambda z: z["day"].astype(str)) \
        .round(2).to_dict("records")
    c["r_max"], c["r_ge_5"] = round(float(T["r"].max()), 2), int((T["r"] >= 5).sum())
    return c


# ------------------------------------------------------------------------------------------------ 3. look-ahead / timestamps
def raw_member(mid):
    """the lane's raw trade frame (with entry / stop prices), same calls as members.py."""
    if mid == "O5":
        t = pd.read_csv(os.path.join(FOUNDRY, "s-overnight", "trades_O5_NQ.csv"))
    elif mid == "WVB":
        t = pd.read_csv(os.path.join(FOUNDRY, "s-volbreak", "trades_WVB_NQ.csv"))
    elif mid == "S4-5m":
        sys.path.insert(0, os.path.join(FOUNDRY, "ict"))
        R = MB._load("scombo_ict", "ict/run.py")
        B = R.bars("NQ")
        t = H.simulate(pd.DataFrame(R.I.s4_po3(B, deadline=660)), "NQ", eod_mod=R.I.EOD)
    elif mid == "ACDC":
        O = MB._load("scombo_orb", "orb/orb_run.py")
        m = O.Mkt("NQ", "5m")
        O.PV_CUR = m.pv
        st = O.STRATS["ACDC"]
        t = O.frame(st[3](m, st[4]), m)
    else:
        raise KeyError(mid)
    t = t[np.isfinite(t["r"])].copy()
    t["day"] = pd.to_datetime(t["day"])
    return t[t["day"] <= pd.Timestamp(H.END)].sort_values("entry_t").reset_index(drop=True)


def timestamps(T, ids):
    Tb, Ob, Hb, Lb, Cb, SEG, MOD, DAY = H.arrays("NQ")
    bars = H.load_bars("NQ", "5m")
    bday = pd.to_datetime(bars["day"]).to_numpy()
    out = {}
    for mid in ids:
        t = T[T["member"] == mid]
        raw = raw_member(mid)
        e = t["entry_t"].to_numpy(np.int64)
        x = t["exit_t"].to_numpy(np.int64)
        i = np.searchsorted(Tb, e)
        on_bar = (i < len(Tb)) & (Tb[np.clip(i, 0, len(Tb) - 1)] == e)
        et = pd.to_datetime(e, unit="s", utc=True).tz_convert(H.ET)
        mod = et.hour * 60 + et.minute
        xet = pd.to_datetime(x, unit="s", utc=True).tz_convert(H.ET)
        day_ok = bday[np.clip(i, 0, len(Tb) - 1)] == t["day"].to_numpy("datetime64[ns]")
        # entry price vs the entry bar: market fill = bar open + 1 tick slip; any fill must sit inside the bar's range (+ slip)
        ri = np.searchsorted(Tb, raw["entry_t"].to_numpy(np.int64))
        side = raw["side"].to_numpy(int)
        ent = raw["entry"].to_numpy(float)
        mk = np.isclose(ent, Ob[ri] + side * H.TICK)
        inside = (ent <= Hb[ri] + H.TICK + 1e-9) & (ent >= Lb[ri] - H.TICK - 1e-9)
        o = {"trades": int(len(t)), "raw_trades": int(len(raw)), "rows_match_raw": bool(len(raw) == len(t) and
                                                                                     (raw["entry_t"].to_numpy() == e).all()),
             "entry_t_min": int(e.min()), "entry_t_all_epoch_seconds": bool((e > 10**9).all() and (x > 10**9).all()),
             "entry_on_a_5m_bar_start": float(on_bar.mean()), "exit_after_entry": float((x > e).mean()),
             "trade_day_equals_bar_day": float(day_ok.mean()),
             "entry_clock_ET": {"min": f"{int(mod.min()) // 60:02d}:{int(mod.min()) % 60:02d}",
                                "median": f"{int(np.median(mod)) // 60:02d}:{int(np.median(mod)) % 60:02d}",
                                "max": f"{int(mod.max()) // 60:02d}:{int(mod.max()) % 60:02d}"},
             "entered_before_0930": int(((mod < 570) | (mod >= 1080)).sum()),
             "held_overnight": int((xet.normalize() != et.normalize()).sum() + ((mod < 1080) & (xet.hour * 60 + xet.minute >= 1080)).sum()),
             "fill_at_entry_bar_open_plus_slip": float(mk.mean()), "fill_inside_entry_bar": float(inside.mean())}
        out[mid] = o
    # delay test: every member's own signal entered one 5m bar later (a same-bar leak collapses; a real edge degrades a little)
    for mid in ids:
        lane = {"O5": "s-overnight", "WVB": "s-volbreak", "S4-5m": "ict", "ACDC": "orb"}[mid]
        sig, kw = C.sig_for(lane, mid)
        base = H.simulate(sig, "NQ", **kw)
        late = sig.copy()
        late["time"] = np.array([H._ts(v) for v in late["time"]], np.int64) + 300
        lt = H.simulate(late, "NQ", **kw)
        f = lambda tr: [round(C.eq_usd(win(tr.assign(day=pd.to_datetime(tr["day"])), a, b)), 0) for _, a, b in PER] if len(tr) else []
        out[mid]["replay_nets"] = f(base)
        out[mid]["replay_nets_entry_1_bar_later"] = f(lt)
    # WVB: days skipped because BOTH stop levels sat inside one 5m bar (a tiny same-bar look-ahead: live you would be filled)
    V = MB._load("scombo_WVB", "s-volbreak/run.py")
    dt_, perd, _ = V.ctx("NQ")
    idx = list(dt_.index)
    n_both = 0
    for j in range(1, len(idx)):
        rng = dt_["h"].iloc[j - 1] - dt_["l"].iloc[j - 1]
        op = dt_["o930"].iloc[j]
        p_ = perd.get(idx[j])
        if not rng > 0 or np.isnan(op) or p_ is None:
            continue
        up, dn = op + 0.5 * rng, op - 0.5 * rng
        for k in range(len(p_[0])):
            if p_[4][k] > 950:
                break
            hu, hd = p_[2][k] >= up, p_[3][k] <= dn
            if hu or hd:
                n_both += int(hu and hd)
                break
    out["WVB_days_skipped_both_levels_one_bar"] = n_both
    out["O5_halfday_bug"] = o5_halfday(T)
    out["note_entry_t_bug"] = ("s-combo members.py has the same //10**9 bug s-regime-fwd found, in its s-trend branch only "
                               "(C6s / C7s / C8s entry_t 1000x too small). None of them is in A or A-; their daily P&L (used by "
                               "rule M) is keyed by 'day', so the pick is unaffected. O5 / WVB / S4-5m / ACDC load from the "
                               "harness-format branch (epoch seconds).")
    return out


def o5_halfday(T):
    """BUG FOUND: s-overnight frame() sets the planned exit t960 = the 16:00 bar, or (no 16:00 bar: holidays / half days) the
    last RTH bar + 5 min. No bar starts then on a short day, so the harness exits at the NEXT session's first bar (18:00 ET, over
    a weekend for Fridays). Re-price those trades at the close of the entry day's last RTH bar (TIME exits: no stop/target was
    hit before the later exit, so none was hit before that close)."""
    Tb, Ob, Hb, Lb, Cb, SEG, MOD, DAY = H.arrays("NQ")
    raw = raw_member("O5")
    e = pd.to_datetime(raw["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    x = pd.to_datetime(raw["exit_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    bad = (x.dt.normalize() != e.dt.normalize()) | (x.dt.hour >= 18)
    rows, fix = [], {}
    for k in np.flatnonzero(bad.to_numpy()):
        r = raw.iloc[k]
        i = int(np.searchsorted(Tb, int(r["entry_t"])))
        j = i
        while j + 1 < len(Tb) and DAY[j + 1] == DAY[i] and MOD[j + 1] < 960:
            j += 1
        px = Cb[j] - int(r["side"]) * H.TICK
        r_new = ((px - float(r["entry"])) * int(r["side"]) * 2.0 - H.COMM) / (float(r["risk_pts"]) * 2.0)
        r_old = float(r["usd"]) / (float(r["risk_pts"]) * 2.0 * float(r["qty"]))
        fix[int(r["entry_t"])] = r_new
        rows.append({"day": str(r["day"].date()), "entry": str(e.iloc[k]), "exit_as_run": str(x.iloc[k]), "usd_as_run": round(r_old * RISK, 0),
                     "usd_flat_at_close": round(r_new * RISK, 0)})
    out = {"trades": rows}
    for key, cap in BOOKS.items():
        Tk = book(cap)[0].copy()
        m = (Tk["member"] == "O5") & Tk["entry_t"].isin(list(fix))
        Tk.loc[m, "usd"] = Tk.loc[m, "entry_t"].map(fix) * RISK
        out[f"{key}_nets_fixed"] = nets(Tk)
    return out


# ------------------------------------------------------------------------------------------------ 4. overlap
def overlap(T):
    ev = sorted([(a, 1) for a in T["entry_t"]] + [(b, -1) for b in T["exit_t"]], key=lambda z: (z[0], z[1]))
    cur = mx = 0
    hist = {}
    last = None
    for tt, s in ev:
        if last is not None:
            hist[cur] = hist.get(cur, 0) + (tt - last)
        cur += s
        mx = max(mx, cur)
        last = tt
    tot = sum(hist.values()) or 1
    o = {"max_open": mx, "max_usd_at_risk_open": mx * RISK,
         "share_of_time_with_2plus_open_vs_any_open": round(sum(v for k, v in hist.items() if k >= 2) /
                                                            max(1, sum(v for k, v in hist.items() if k >= 1)), 3)}
    # overlapping pairs (a trade opening while another is still open)
    s = T.sort_values("entry_t")
    e, x, sd, mem = s["entry_t"].to_numpy(), s["exit_t"].to_numpy(), s["side"].to_numpy(), s["member"].to_numpy()
    n_ov = same = 0
    for k in range(len(s)):
        j = np.flatnonzero((e[:k] <= e[k]) & (x[:k] > e[k]))
        if len(j):
            n_ov += 1
            same += int((sd[j] == sd[k]).any())
    o["trades_opened_while_another_open"] = n_ov
    o["of_them_same_direction"] = same
    dn = T.groupby("day").agg(n=("usd", "size"), usd=("usd", "sum"), sides=("side", lambda z: len(set(z))))
    o["days_traded"] = int(len(dn))
    o["days_2plus"], o["days_3plus"], o["max_trades_one_day"] = int((dn["n"] >= 2).sum()), int((dn["n"] >= 3).sum()), int(dn["n"].max())
    o["days_2plus_same_direction"] = int(((dn["n"] >= 2) & (dn["sides"] == 1)).sum())
    o["worst_day_usd"] = round(float(dn["usd"].min()), 0)
    o["worst_day"] = str(dn["usd"].idxmin().date())
    o["days_worse_than_minus_500"] = int((dn["usd"] < -500).sum())
    o["days_worse_than_minus_750"] = int((dn["usd"] < -750).sum())
    o["stacked_days_net"] = round(float(T[T["day"].isin(dn.index[dn["n"] >= 2])]["usd"].sum()), 0)
    o["by_member_pairs_same_day"] = T.groupby("day")["member"].apply(lambda z: "+".join(sorted(set(z)))).loc[
        lambda z: z.str.contains(r"\+")].value_counts().to_dict()
    return o


# ------------------------------------------------------------------------------------------------ 5. selection (random-entry pool)
POOL = {}


def _pool():
    """the 36 candidate rules, each as its own replay signal (same entry clock, stops, targets, exits; s-combo's placebo rebuild)."""
    if POOL:
        return POOL
    U, _ = __import__("universe").universe()
    S = __import__("universe").screen(U)
    for u in S:
        t = MB.member(u["lane"], u["id"], "NQ")
        if t is None or len(t) == 0:
            continue
        t = t.copy()
        bad = t["entry_t"] < 10**9                               # the //10**9 bug (s-trend rows): repair before the rebuild
        t.loc[bad, "entry_t"] *= 1000
        t.loc[bad, "exit_t"] *= 1000
        if u["id"] in C.LANE_SIG:
            sig, kw = C.sig_for(u["lane"], u["id"])
        else:
            sig, kw = C.replay_sig(t)
        POOL[u["id"]] = (sig, kw)
    return POOL


def _rand_member(sig, kw, rng, T, rth, O):
    """random entry: random side AND random day (+-1..20 sessions, same clock, H.placebo's method), same stop/target/hold."""
    times = np.array([H._ts(x) for x in sig["time"]], np.int64)
    ii = np.clip(np.searchsorted(T, times), 0, len(T) - 1)
    p = sig.copy()
    if "stop" in p and p["stop"].notna().any():
        p["stop_pts"] = np.abs(O[ii] - p["stop"].to_numpy(float))
        p = p.drop(columns=["stop"])
    hold = (np.array([H._ts(x) for x in p["exit_time"]]) - times) if "exit_time" in p else None
    p["side"] = rng.choice([-1, 1], len(p))
    j = ii.copy()
    todo = np.ones(len(p), bool)
    for _ in range(12):
        k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
        cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
        ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
        idx = np.flatnonzero(todo)
        j[idx[ok]] = cand[ok]
        todo[idx[ok]] = False
        if not todo.any():
            break
    p["time"] = T[j]
    if hold is not None:
        p["exit_time"] = T[j] + hold
    tr = H.simulate(p, "NQ", **kw)
    if len(tr) == 0:
        return None
    tr = tr[pd.to_datetime(tr["day"]) <= pd.Timestamp(H.END)]
    return pd.DataFrame({"day": pd.to_datetime(tr["day"]).to_numpy(), "entry_t": tr["entry_t"].to_numpy(),
                         "usd": (tr["usd"] / (tr["risk_pts"] * 2.0 * tr["qty"]) * RISK).to_numpy()})


def _rule_m(mem, cap):
    """s-combo rule M on 2021-10..2025-12 only (M1 every year > 0, M2 PF >= 1.05, Sharpe order, corr cap, 8 max)."""
    cand = []
    for mid, t in mem.items():
        if t is None or len(t) == 0:
            continue
        w = win(t, PK.A, PK.Z)
        yrs = [w[(w["day"] >= a) & (w["day"] <= b)]["usd"].sum() for _, a, b in PK.BLOCKS]
        g, l_ = w["usd"][w["usd"] > 0].sum(), -w["usd"][w["usd"] < 0].sum()
        if not (all(v > 0 for v in yrs) and l_ > 0 and g / l_ >= 1.05):
            continue
        d = t.groupby("day")["usd"].sum().reindex(PK.days_index(), fill_value=0.0)
        sh = d.mean() / d.std(ddof=1) * np.sqrt(252) if d.std() > 0 else 0
        cand.append((sh, mid, d))
    cand.sort(key=lambda z: -z[0])
    out, D = [], []
    for sh, mid, d in cand:
        if len(out) < 8 and all(np.corrcoef(d, e)[0, 1] < cap for e in D):
            out.append(mid)
            D.append(d)
    return out, len(cand)


def _cg1_core(mem, ids, ids_lo, ids_hi):
    """CG-1 checks a random book can be scored on cheaply: (1) periods, (3) DSR n=1, (5) neighbours, (6) best month.
    (2) placebo and (4) ES are not run per draw (see RESULT.md)."""
    if not ids:
        return None
    bk = pd.concat([mem[m] for m in ids], ignore_index=True)
    n = [win(bk, a, b)["usd"].sum() for _, a, b in PER]
    c1 = n[0] > 0 and n[1] > 0 and n[2] > 0 and n[4] > 0
    dl = PK.daily(bk, "2021-10-18", H.END)
    c3 = (H.deflated_sharpe(dl, 1).get("dsr") or 0) >= 0.95
    nb = [sum(win(mem[m], PK.A, PK.Z)["usd"].sum() for m in x) for x in (ids_lo, ids_hi)]
    c5 = all(v > 0 for v in nb) and len(ids_lo) > 0
    mon = bk.groupby(bk["day"].dt.to_period("M"))["usd"].sum()
    c6 = bk["usd"].sum() > 0 and mon.max() / bk["usd"].sum() <= 0.40
    return {"n": len(ids), "1": bool(c1), "3": bool(c3), "5": bool(c5), "6": bool(c6), "2125": float(n[0]), "h1": float(n[1]),
            "jo": float(n[2]), "y26": float(n[4]), "fresh": float(n[3]), "in_sample_only": bool(c3 and c5 and c6 and n[0] > 0)}


def sel_job(args):
    seed, n = args
    pool = _pool()
    T, O, *_ = H.arrays("NQ")
    rth = H.load_bars("NQ", "5m")["rth"].to_numpy()
    rng = np.random.default_rng(seed)
    res = []
    for _ in range(n):
        mem = {mid: _rand_member(sig, kw, rng, T, rth, O) for mid, (sig, kw) in pool.items()}
        ids, npass = _rule_m(mem, 0.30)
        lo, _ = _rule_m(mem, 0.20)
        hi, _ = _rule_m(mem, 0.40)
        r = _cg1_core(mem, ids, lo, hi) or {"n": 0}
        r["m1m2_pass"] = npass
        r_m = _cg1_core(mem, lo, _rule_m(mem, 0.10)[0], ids) or {"n": 0}       # the A- analogue (cap 0.20) and its neighbours
        res.append({"A": r, "A-": r_m})
    return res


def selection():
    jobs = [(1000 + k, NSEL // 4) for k in range(4)]
    with Pool(3) as p:
        out = [r for chunk in p.map(sel_job, jobs) for r in chunk]
    s = {"draws": len(out), "pool": len(_pool())}
    for key in ("A", "A-"):
        rs = [o[key] for o in out]
        got = [r for r in rs if r.get("n", 0) > 0]
        f = lambda cond: round(sum(1 for r in got if cond(r)) / len(out), 4)
        s[key] = {"book_formed": round(len(got) / len(out), 3),
                  "members_median": float(np.median([r["n"] for r in got])) if got else 0,
                  "m1m2_pass_median": float(np.median([r.get("m1m2_pass", 0) for r in rs])) if key == "A" else None,
                  "p_2125_net_pos": f(lambda r: r["2125"] > 0),
                  "p_in_sample_checks_3_5_6": f(lambda r: r["in_sample_only"]),
                  "p_check1_all_periods": f(lambda r: r["1"]),
                  "p_checks_1_3_5_6": f(lambda r: r["1"] and r["3"] and r["5"] and r["6"]),
                  "median_2125_net": round(float(np.median([r["2125"] for r in got])), 0) if got else None,
                  "median_2026_net": round(float(np.median([r["y26"] for r in got])), 0) if got else None,
                  "p_2125_ge_actual": f(lambda r: r["2125"] >= PUB[key][0]),
                  "p_2026_ge_actual": f(lambda r: r["y26"] >= (5058 if key == "A" else 5077))}
    return s


# ------------------------------------------------------------------------------------------------ 6. block bootstrap
def bootstrap(dly, horizon=63, n=20000, blocks=(5, 10, 20), seed=SEED):
    x = dly.to_numpy(float)
    N = len(x)
    rng = np.random.default_rng(seed)
    out = {}
    for B in blocks:
        idx = np.empty((n, horizon), np.int64)
        idx[:, 0] = rng.integers(N, size=n)
        for h in range(1, horizon):
            jump = rng.random(n) < 1.0 / B
            idx[:, h] = np.where(jump, rng.integers(N, size=n), (idx[:, h - 1] + 1) % N)
        tot = x[idx].sum(axis=1)
        out[f"block{B}"] = {"p_net_below_0": round(float((tot < 0).mean()), 3), "median": round(float(np.median(tot)), 0),
                            "p05": round(float(np.percentile(tot, 5)), 0), "p95": round(float(np.percentile(tot, 95)), 0),
                            "p_below_minus_2000": round(float((tot < -2000).mean()), 3)}
    return out


# ------------------------------------------------------------------------------------------------ 7. MFFU with real open losses
def mae_rows(T, ids):
    """per trade: worst open loss in R from the 5m bars between entry and exit (entry bar .. last bar held; the exit bar too
    for STOP / TARGET exits), minus the exit's slip + commission. STOP trades: the realised R (the stop caps it)."""
    Tb, Ob, Hb, Lb, *_ = H.arrays("NQ")
    raw = pd.concat([raw_member(m).assign(member=m) for m in ids], ignore_index=True)
    raw = raw.set_index(["member", "entry_t"])
    out = []
    for r in T.itertuples():
        q = raw.loc[(r.member, int(r.entry_t))]
        if isinstance(q, pd.DataFrame):
            q = q.iloc[0]
        i = int(np.searchsorted(Tb, int(r.entry_t)))
        reason = str(r.reason)
        last = int(np.searchsorted(Tb, int(r.exit_t), side="left"))          # bars starting before exit_t
        if reason in ("STOP", "TARGET"):
            last += 1
        last = max(last, i + 1)
        ent, side, rp = float(q["entry"]), int(r.side), float(r.risk_pts)
        adv = (ent - Lb[i:last].min()) if side == 1 else (Hb[i:last].max() - ent)
        cost_r = (H.COMM + H.TICK * 2.0) / (rp * 2.0)
        mae = float(r.r) if reason == "STOP" else min(float(r.r), -max(adv, 0.0) / rp - cost_r)
        out.append(min(mae, 0.0))
    return np.array(out)


def prop_rows(T, mae=None, pts=True):
    SPr = _sp()
    rows = []
    for k, r in enumerate(T.itertuples()):
        rows.append({"day": r.day.strftime("%Y-%m-%d"), "entry_t": int(r.entry_t), "r": float(r.r),
                     "mae_r": None if mae is None else float(mae[k]), "pts": float(r.risk_pts) if pts else None,
                     "exit_m": SPr.et_min(int(r.exit_t))})
    return rows


def atlas_rows():
    """s-funded's atlas_rows(fix_mae=True): ATLAS's real open losses (positive-stored mae_r made negative) + s-book refresh."""
    SPr = _sp()
    R = json.load(open(os.path.join(ROOT, "research", "anatomy", "trades_atlas.json")))
    out = []
    for x in (dict(zip(R["cols"], r)) for r in R["rows"]):
        mae = x.get("mae_r")
        out.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]), "mae_r": None if mae is None else -abs(float(mae)),
                    "pts": float(x["risk_pts"]) if x.get("risk_pts") else None, "exit_m": SPr.et_min(x["exit_t"])})
    last = max(r["day"] for r in out)
    F = json.load(open(os.path.join(FOUNDRY, "s-book", "atlas_refresh", "atlas.json")))
    for x in F["trades"]:
        if x["day"] > last:
            out.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]), "mae_r": None,
                        "pts": abs(float(x["entry"]) - float(x["stop"])), "exit_m": SPr.et_min(x["exit_t"])})
    return out


_SP = {}


def _sp():
    if "m" not in _SP:
        sys.path.insert(0, os.path.join(HERE, "sprop"))
        import importlib.util
        spec = importlib.util.spec_from_file_location("scf_sprop_run", os.path.join(HERE, "sprop", "run.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["scf_sprop_run"] = m
        spec.loader.exec_module(m)
        _SP["m"] = m
    return _SP["m"]


def mffu_job(args):
    key, rows, start = args
    SPr = _sp()
    _, r = SPr.sim_cell((key, rows, SPr.calendar(), start, PATHS, SPr.MAE_DEFAULT))
    return key, start, r


def mffu(Am, A):
    mae_m = mae_rows(Am, sorted(set(Am["member"])))
    mae_a = mae_rows(A, sorted(set(A["member"])))
    at = atlas_rows()
    rm_real = prop_rows(Am, mae_m)
    sets = {"A- real MAE, whole micros": rm_real,
            "A- default MAE -0.5R, flat $ (s-combo's run)": prop_rows(Am, None, pts=False),
            "A- real MAE, flat $": prop_rows(Am, mae_m, pts=False),
            "A- + ATLAS (real MAE both)": rm_real + at,
            "ATLAS alone (real MAE)": at,
            "A real MAE, whole micros (WVB holds overnight: not allowed)": prop_rows(A, mae_a)}
    jobs = [(k, v, s) for k, v in sets.items() for s in (None, "2026-01-01")]
    with Pool(3) as p:
        res = p.map(mffu_job, jobs)
    out = {}
    for k, s, r in res:
        out.setdefault(k, {})["2026" if s else "all"] = r
    w = mae_m
    out["mae_stats_A-"] = {"median_R": round(float(np.median(w)), 3), "p10_R": round(float(np.percentile(w, 10)), 3),
                           "share_worse_than_-0.5R": round(float((w < -0.5).mean()), 3),
                           "winners_median_mae_R": round(float(np.median(w[Am["r"].to_numpy() > 0])), 3),
                           "default_rule_median_R": round(float(np.median(np.minimum(Am["r"].to_numpy(), -0.5))), 3)}
    return out


# ------------------------------------------------------------------------------------------------ main
def main():
    t0 = time.time()
    R = {"built": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M UTC"), "h_end": H.END}
    BK = {k: book(cap) for k, cap in BOOKS.items()}
    for k, (T, ids, _) in BK.items():
        R[k] = {"members": ids, "rerun": rerun(T, k)}
        print(k, ids, "rerun", [p["net"] for p in R[k]["rerun"]["periods"]], "match", R[k]["rerun"]["match"], flush=True)
        R[k]["concentration"] = concentration(T, ids)
        R[k]["overlap"] = overlap(T)
        R[k]["bootstrap_3mo"] = {"pool_2021_26": bootstrap(PK.daily(T, "2021-10-18", H.END)),
                                 "pool_2026": bootstrap(PK.daily(T, "2026-01-01", H.END))}
        print(k, "top3", [d["without_top3"] for d in R[k]["concentration"]["drop_top_trades"]],
              "top5d", [d["without_top5_days"] for d in R[k]["concentration"]["drop_top5_days"]],
              "boot", R[k]["bootstrap_3mo"]["pool_2021_26"]["block5"]["p_net_below_0"],
              R[k]["bootstrap_3mo"]["pool_2026"]["block5"]["p_net_below_0"], f"({time.time() - t0:.0f}s)", flush=True)
    A, ids_a, _ = BK["A"]
    Am, _, _ = BK["A-"]
    R["timestamps"] = timestamps(A, ids_a)
    print("timestamps", {m: (v["entry_t_all_epoch_seconds"], v["rows_match_raw"], v["replay_nets"], v["replay_nets_entry_1_bar_later"])
                         for m, v in R["timestamps"].items() if isinstance(v, dict) and "replay_nets" in v}, R["timestamps"]["O5_halfday_bug"], flush=True)
    R["mffu"] = mffu(Am, A)
    for k, v in R["mffu"].items():
        if k.startswith("mae"):
            print(k, v)
            continue
        for pool, r in v.items():
            print(k, pool, {a: (x["p_first_payout"], x["days_to_first_payout_med"], x["p_blown_first"], x["owner_usd_month"])
                            for a, x in r.items()}, flush=True)
    R["selection"] = selection()
    print("selection", json.dumps(R["selection"]), f"({time.time() - t0:.0f}s)", flush=True)
    json.dump(R, open(os.path.join(HERE, "redteam.json" if not QUICK else "redteam_quick.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
