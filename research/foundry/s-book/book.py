"""s-book (PREREG.md 7ae9eb15): an equal-risk book of the wave-1 near-misses picked by rule M (pick.py, 2021-25 only).
Every member is re-run from its lane's own code under research/foundry/<lane>/ (nothing read back from stored numbers).
PAPER RESEARCH ONLY: never touches engine/, server.py, live_model*.json, sizing or arming.

    python -X utf8 research/foundry/s-book/book.py            # members, book, neighbours, placebo, ES, eval, + ATLAS -> results.json
    python -X utf8 research/foundry/s-book/book.py --quick    # 20 placebo draws (plumbing check)
"""
from __future__ import annotations

import importlib.util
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
for p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402

RISK = 250.0
N_VARIANTS = 4
NPLAC = 20 if "--quick" in sys.argv else 200
PRICES = {"builder50k": 91.80, "builder25k": 63.0, "builder25k_low": 43.0, "rapid25k": 97.20}


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FOUNDRY, rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


SEL = _load("sbook_select", "s-book/pick.py")
_MOD, _CACHE = {}, {}


def lane(name):
    if name not in _MOD:
        rel = {"ict": "ict/run.py", "auction": "auction/run.py", "calendar": "calendar/run.py", "orb": "orb/orb_run.py"}[name]
        if name == "ict":
            sys.path.insert(0, os.path.join(FOUNDRY, "ict"))
        _MOD[name] = _load(f"sbook_{name}", rel)
    return _MOD[name]


# ============================================================================================ members from lane code
def gen(mid, sym):
    """-> (kind, payload, trades). kind 'harness': payload = (signal frame, sim kwargs); kind 'orb': payload = Mkt."""
    key = (mid, sym)
    if key in _CACHE:
        return _CACHE[key]
    if mid == "S4-5m":
        R = lane("ict")
        B = R.bars(sym)
        sig = pd.DataFrame(R.I.s4_po3(B, deadline=660))
        kw = {"eod_mod": R.I.EOD}
        out = ("harness", (sig, kw), H.simulate(sig, sym, **kw))
    elif mid.startswith("auction-"):
        A = lane("auction")
        rule = mid.split("-", 1)[1]
        S = _CACHE.setdefault(("auction_S", sym), A.sessions(sym))
        sig = pd.DataFrame(A.build(sym, rule, A.RULES[rule][1], S, A.ROW_MAIN[sym]))
        out = ("harness", (sig, {}), H.simulate(sig, sym))
    elif mid == "C1":
        C = lane("calendar")
        g = _CACHE.setdefault(("cal_g", sym), C.frame(sym))
        sig = C.c1(g, sym, stop=1.0)
        out = ("harness", (sig, {}), H.simulate(sig, sym))
    elif mid in ("ACDA", "ACDC", "DUAL"):
        O = lane("orb")
        m = _CACHE.setdefault(("orb_m", sym), O.Mkt(sym, "5m"))
        O.PV_CUR = m.pv
        st = O.STRATS[mid]
        out = ("orb", m, O.frame(st[3](m, st[4]), m))
    else:
        raise KeyError(f"{mid}: no lane runner wired")
    _CACHE[key] = out
    return out


def eq_risk(tr, sym, mid):
    """equal risk: $ = net $ / $ at risk x $250 (costs scale with the trade)."""
    if len(tr) == 0:
        return pd.DataFrame(columns=["day", "entry_t", "exit_t", "usd", "usd_native", "r", "member"])
    risk_usd = tr["risk_pts"].astype(float) * H.pv_of(sym) * tr["qty"].astype(float)
    t = pd.DataFrame({"day": pd.to_datetime(tr["day"]), "entry_t": tr["entry_t"].astype(np.int64),
                      "exit_t": tr["exit_t"].astype(np.int64), "usd_native": tr["usd"].astype(float),
                      "risk_native": risk_usd})
    t["r"] = tr["usd"].astype(float) / risk_usd
    t["usd"] = t["r"] * RISK
    t["member"] = mid
    return t[t["day"] <= pd.Timestamp(H.END)].reset_index(drop=True)


# ============================================================================================ placebo nulls (equal-risk $)
def _norm_sum(tr, sym):
    if len(tr) == 0:
        return 0.0
    tr = tr[pd.to_datetime(tr["day"]) <= pd.Timestamp(H.END)]
    return float((tr["usd"] / (tr["risk_pts"] * H.pv_of(sym) * tr["qty"]) * RISK).sum())


def null_harness(sig, sym, mode, n, seed, sim_kw):
    """H.placebo's two nulls (same code path, same simulator), returning the per-draw equal-risk net."""
    rng = np.random.default_rng(seed)
    T, O, *_ = H.arrays(sym)
    s = sig.reset_index(drop=True).copy()
    times = np.array([H._ts(x) for x in s["time"]], np.int64)
    ii = np.clip(np.searchsorted(T, times), 0, len(T) - 1)
    ref = O[ii]
    if "stop" in s and s["stop"].notna().any():
        s["stop_pts"] = np.abs(ref - s["stop"].to_numpy(float))
    if "target" in s and s["target"].notna().any():
        s["target_pts"] = np.abs(s["target"].to_numpy(float) - ref)
    s = s.drop(columns=[c for c in ("stop", "target", "limit", "limit_until", "stop_entry") if c in s])
    if "exit_time" in s:
        s["hold"] = np.array([H._ts(x) for x in s["exit_time"]]) - times
    rth = H.load_bars(sym, "5m")["rth"].to_numpy()
    null = []
    for _ in range(n):
        p = s.copy()
        if mode == "direction":
            p["side"] = rng.choice([-1, 1], len(p))
        else:
            j = ii.copy()
            todo = np.ones(len(p), bool)
            for _try in range(12):
                k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
                cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
                ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
                idx = np.flatnonzero(todo)
                j[idx[ok]] = cand[ok]
                todo[idx[ok]] = False
                if not todo.any():
                    break
            p["time"] = T[j]
            if "exit_time" in p:
                p["exit_time"] = T[j] + p["hold"].to_numpy()
        null.append(_norm_sum(H.simulate(p.drop(columns=["hold"], errors="ignore"), sym, **sim_kw), sym))
    return np.array(null)


def null_orb(m, tr, mode, n, seed):
    """the ORB lane's trade-level null (orb_run.placebo), returning the per-draw equal-risk net."""
    O = lane("orb")
    rng = np.random.default_rng(seed)
    tr = tr[pd.to_datetime(tr["day"]) <= pd.Timestamp(H.END)]
    recs = tr[["i", "side", "ref", "stop", "target", "exit_mod", "stop_entry", "qty"]].to_dict("records")
    for r in recs:
        r["sd"] = abs(r["ref"] - r["stop"])
        r["td"] = abs(r["target"] - r["ref"]) if not np.isnan(r["target"]) else np.nan
    starts = np.array([s for _, s, _ in m.days])
    ends = np.array([e for _, _, e in m.days])
    day_of = np.searchsorted(starts, np.arange(len(m.T)), side="right") - 1
    null = []
    for _ in range(n):
        tot = 0.0
        for r in recs:
            i, d, ref = int(r["i"]), int(r["side"]), r["ref"]
            if mode == "direction":
                d = int(rng.choice([-1, 1]))
            else:
                ok = False
                for _try in range(12):
                    k = int(rng.integers(1, 21)) * int(rng.choice([-1, 1]))
                    want = m.T[i] + k * 86400
                    j = int(np.clip(np.searchsorted(m.T, want), 0, len(m.T) - 2))
                    if abs(m.T[j] - want) <= 600:
                        i, ok = j, True
                        break
                if not ok:
                    continue
                ref = m.O[i]
            sp = ref - d * r["sd"]
            tp = ref + d * r["td"] if not np.isnan(r["td"]) else np.nan
            e = ends[day_of[i]]
            j_end = O.end_index(m, i, e, r["exit_mod"])
            jx, px, why = O.walk(m, i, ref, d, sp, tp, j_end, r["stop_entry"])
            t = O.finish(m, i, ref, d, sp, tp, jx, px, why, r["exit_mod"], r["stop_entry"], qty=r["qty"])
            if r["sd"] > 0:
                tot += t["usd"] / (r["sd"] * m.pv * r["qty"]) * RISK
        null.append(tot)
    return np.array(null)


def placebo_job(args):
    mid, mode, seed, n = args
    t0 = time.time()
    kind, payload, tr = gen(mid, "NQ")
    if kind == "harness":
        sig, kw = payload
        null = null_harness(sig, "NQ", mode, n, seed, kw)
    else:
        null = null_orb(payload, tr, mode, n, seed)
    return mid, mode, null.tolist(), round(time.time() - t0, 1)


# ============================================================================================ stats
def periods(tr, sym="NQ"):
    st = H.stats(tr, sym=sym)
    out = []
    for name, _, _ in H.PERIODS:
        r = st.loc[name]
        pf = None if pd.isna(r["PF"]) else (None if np.isinf(r["PF"]) else float(r["PF"]))
        out.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]), "pf": pf, "net": float(r["net$"]),
                    "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                    "win_pct": None if pd.isna(r["win%"]) else float(r["win%"])})
    return out


def pf_of(x):
    x = np.asarray(x, float)
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l), 2) if l > 0 else None


def month_share(tr):
    if len(tr) == 0 or tr["usd"].sum() <= 0:
        return 1.0
    mo = tr.groupby(tr["day"].dt.to_period("M"))["usd"].sum()
    return round(min(1.0, float(mo.max() / tr["usd"].sum())), 3)


def eval_odds(tr, target, mll, horizon=40, start="2021-10-18", end=H.END, step=5):
    """Builder eval from every 5th trading day (ORB lane's model): EOD trailing floor = peak - mll (capped at start + 100);
    open loss = the trade's full $250 stop + costs; pass = +target within `horizon` sessions. Overlapping trades are taken
    one after another by entry time (an approximation: two open at once can both stop)."""
    days = pd.Index(sorted(set(H.load_bars("NQ", "5m")["day"])))
    days = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
    tr = tr.sort_values("entry_t")
    by = {d: g["usd"].to_numpy(float) for d, g in tr.groupby("day")} if len(tr) else {}
    res = []
    for k0 in range(0, len(days) - horizon + 1, step):
        eq, peak, outcome = 0.0, 0.0, None
        for k in range(k0, k0 + horizon):
            floor = min(peak - mll, 100.0)
            for u in by.get(days[k], ()):
                if eq - RISK - 5 <= floor:
                    outcome = ("fail", k - k0 + 1)
                    break
                eq += u
                if eq <= floor:
                    outcome = ("fail", k - k0 + 1)
                    break
                if eq >= target:
                    outcome = ("pass", k - k0 + 1)
                    break
            if outcome:
                break
            peak = max(peak, eq)
        res.append(outcome)
    n = len(res)
    passes = [x[1] for x in res if x and x[0] == "pass"]
    return {"p": round(100 * len(passes) / n, 1) if n else None, "days": float(np.median(passes)) if passes else None, "starts": n}


def overlap(tr):
    ev = sorted([(t, 1) for t in tr["entry_t"]] + [(t, -1) for t in tr["exit_t"]], key=lambda x: (x[0], x[1]))
    cur = mx = 0
    for _, s in ev:
        cur += s
        mx = max(mx, cur)
    return mx


def atlas_trades():
    R = json.load(open(os.path.join(ROOT, "research", "anatomy", "trades_atlas.json")))
    rows = [dict(zip(R["cols"], r)) for r in R["rows"]]
    a = pd.DataFrame([{"day": r["day"], "entry_t": r["entry_t"], "exit_t": r["exit_t"], "usd": r["usd"], "r": r["r"]} for r in rows])
    last = a["day"].max()
    F = json.load(open(os.path.join(HERE, "atlas_refresh", "atlas.json")))
    f = pd.DataFrame([{"day": x["day"], "entry_t": x["entry_t"], "exit_t": x["exit_t"], "usd": x["usd"], "r": x["r"]} for x in F["trades"]])
    f = f[f["day"] > last]
    a = pd.concat([a, f], ignore_index=True)
    a["day"] = pd.to_datetime(a["day"])
    a["member"] = "ATLAS"
    a = a[a["day"] <= pd.Timestamp(H.END)].sort_values("entry_t").reset_index(drop=True)
    return a, {"stored_to": last, "replay": "tools/refresh_backtests.py atlas (engine/second.py), parity " + ("OK" if F["ok"] else "FAILED"),
               "replay_to": F["data_to"], "replay_trades_used": int(len(f))}


def summary(tr, n_variants=N_VARIANTS):
    dly = H.daily(tr, sym="NQ")
    ds = H.deflated_sharpe(dly, n_variants)
    e50, e25 = eval_odds(tr, 3000, 2000), eval_odds(tr, 1500, 1000)
    e50h, e25h = eval_odds(tr, 3000, 2000, start="2026-01-01"), eval_odds(tr, 1500, 1000, start="2026-01-01")
    p26 = tr[tr["day"] >= pd.Timestamp("2026-01-01")]["usd"]
    return {"periods": periods(tr), "pf_2026_combined": pf_of(p26), "net_2026_combined": round(float(p26.sum()), 0),
            "month_share_max": month_share(tr), "dsr": ds.get("dsr"), "dsr_detail": ds, "corr_live": H.corr_with_current(dly),
            "max_open_at_once": overlap(tr),
            "eval": {"p50k": e50["p"], "days50k": e50["days"], "p25k": e25["p"], "days25k": e25["days"],
                     "p50k_2026": e50h["p"], "days50k_2026": e50h["days"], "p25k_2026": e25h["p"], "days25k_2026": e25h["days"],
                     "horizon_sessions": 40, "start_every": "5th trading day", "prices": PRICES}}


# ============================================================================================ main
def main():
    t0 = time.time()
    main_m, why_out = SEL.members(1.15)
    ids = [x["id"] for x in main_m]
    nb_sets = {f: [x["id"] for x in SEL.members(f)[0]] for f in (1.10, 1.20)}
    all_ids = sorted(set(ids) | set(nb_sets[1.10]) | set(nb_sets[1.20]))
    print("members (rule M, PF 1.15):", ids, "| PF 1.10:", nb_sets[1.10], "| PF 1.20:", nb_sets[1.20], flush=True)

    NQ, ES, dropped = {}, {}, {}
    for mid in all_ids:
        try:
            NQ[mid] = eq_risk(gen(mid, "NQ")[2], "NQ", mid)
            ES[mid] = eq_risk(gen(mid, "ES")[2], "ES", mid)
            p = periods(NQ[mid])
            print(f"{mid:12s} n {len(NQ[mid]):4d} | " + " | ".join(f"{x['name'][:7]} PF {x['pf']} ${x['net']:,.0f}" for x in p)
                  + f" | ES ${ES[mid]['usd'].sum():,.0f}  ({time.time() - t0:.0f}s)", flush=True)
        except Exception as e:                                   # rule M.5: cannot regenerate -> dropped, named
            dropped[mid] = repr(e)
            print("DROPPED", mid, e, flush=True)
    ids = [i for i in ids if i in NQ]

    def book(sel):
        return pd.concat([NQ[i] for i in sel if i in NQ], ignore_index=True).sort_values("entry_t").reset_index(drop=True)

    BK = book(ids)
    res_main = summary(BK)
    nat = BK.assign(usd=BK["usd_native"])
    native = periods(nat)
    es_bk = pd.concat([ES[i] for i in ids], ignore_index=True).sort_values("entry_t")
    es_p = periods(es_bk, "ES")

    # placebo: per member lane-style nulls, summed draw by draw
    jobs = [(mid, mode, 7 + 13 * k + (0 if mode == "direction" else 1), NPLAC)
            for k, mid in enumerate(ids) for mode in ("direction", "time")]
    with Pool(3) as pool:
        outs = pool.map(placebo_job, jobs, chunksize=1)
    nulls = {(m, mo): np.array(v) for m, mo, v, _ in outs}
    for m, mo, _, s in outs:
        print(f"placebo {m} {mo}: {s}s", flush=True)
    act = float(BK["usd"].sum())
    pv = {}
    for mo in ("direction", "time"):
        tot = sum(nulls[(m, mo)] for m in ids)
        pv[mo] = {"actual": round(act, 0), "null_mean": round(float(tot.mean()), 0), "null_p95": round(float(np.percentile(tot, 95)), 0),
                  "p": round(float((1 + (tot >= act).sum()) / (len(tot) + 1)), 4), "n": int(len(tot))}
    mem_p = {m: {mo: round(float((1 + (nulls[(m, mo)] >= NQ[m]["usd"].sum()).sum()) / (NPLAC + 1)), 4) for mo in ("direction", "time")}
             for m in ids}

    nbs = []
    for f in (1.10, 1.20):
        b = book(nb_sets[f])
        nbs.append({"params": {"pf_floor": f}, "members": nb_sets[f], "net_2021_25": periods(b)[0]["net"], "periods": periods(b)})

    AT, at_info = atlas_trades()
    at_alone = periods(AT)
    at_eval = {"p50k": eval_odds(AT, 3000, 2000)["p"], "p25k": eval_odds(AT, 1500, 1000)["p"],
               "p50k_2026": eval_odds(AT, 3000, 2000, start="2026-01-01")["p"], "p25k_2026": eval_odds(AT, 1500, 1000, start="2026-01-01")["p"]}
    both = pd.concat([BK[["day", "entry_t", "exit_t", "usd", "r", "member"]], AT], ignore_index=True).sort_values("entry_t")
    res_both = summary(both)
    dl = H.daily(BK, sym="NQ").rename("book").to_frame().join(H.daily(AT, sym="NQ").rename("atlas"))
    corr_book_atlas = round(float(dl["book"].corr(dl["atlas"])), 3)

    # verdict (WAVE2 tiers)
    per = res_main["periods"]
    why = []
    for p in per:
        if p["trades"] == 0 or p["net"] <= 0 or (p["pf"] or 0) < H.SURVIVE_PF:
            why.append(f"{p['name']} PF {p['pf']} net ${p['net']:,.0f}")
    if not (pv["direction"]["p"] < 0.05 and pv["time"]["p"] < 0.05):
        why.append(f"placebo p side {pv['direction']['p']} / time {pv['time']['p']}")
    if not (res_main["dsr"] or 0) >= 0.95:
        why.append(f"DSR {res_main['dsr']}")
    if not es_p[0]["net"] > 0:
        why.append(f"ES 2025 net ${es_p[0]['net']:,.0f}")
    if any(n["net_2021_25"] <= 0 for n in nbs):
        why.append("a neighbour 2021-25 net <= 0")
    if res_main["month_share_max"] > 0.40:
        why.append(f"month share {res_main['month_share_max']}")
    p1pf = per[0]["pf"] or 0
    watch = (all(p["net"] > 0 for p in per) and p1pf >= 1.10 and (res_main["pf_2026_combined"] or 0) >= 1.10
             and min(pv["direction"]["p"], pv["time"]["p"]) < 0.10 and all(n["net_2021_25"] > 0 for n in nbs))
    verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")

    rec = {"id": "BOOK-NM", "name": "Equal-risk book of wave-1 near-misses (rule M)", "family": "s-book",
           "source": "Markowitz 1952 diversification; Carver 'Systematic Trading' equal-risk handcrafting; members = wave-1 named sources",
           "data": "NQ/ES 5m TradingView (ES from 2025-04-14); every member re-run from research/foundry/<lane>/ code",
           "params": {"pf_floor": 1.15, "min_trades": 50, "risk_per_trade": RISK}, "members": ids, "dropped": dropped,
           "member_rows": {m: {"periods": periods(NQ[m]), "es_net": round(float(ES[m]["usd"].sum()), 0), "placebo_p": mem_p[m],
                               "selected_on": next(x["p1"] for x in main_m if x["id"] == m)} for m in ids},
           "neighbours": nbs, "variants": N_VARIANTS, **res_main, "native_size_periods": native,
           "es": {"net_2021_25": es_p[0]["net"], "periods": es_p, "span_2021_25": "ES 5m from 2025-04-14 only"},
           "placebo_p_side": pv["direction"]["p"], "placebo_p_time": pv["time"]["p"], "placebo_detail": pv,
           "prop_note": ("fits every MFFU account by time (all members flat by 16:00 ET, no overnight/weekend); C1 holds through "
                         "CPI/PPI/NFP/FOMC releases, which the Rapid funded news window bans (Builder allows news)"),
           "role": "standalone", "verdict": verdict, "why": "; ".join(why) if why else "passes every gauntlet line",
           "rerun": "python -X utf8 research/foundry/s-book/book.py"}
    rec_atlas = {"id": "BOOK-NM+ATLAS", "name": "the book + live ATLAS ($250 a trade)", "family": "s-book", "role": "addon",
                 "source": rec["source"], "data": rec["data"], "params": {"atlas": at_info}, "variants": N_VARIANTS,
                 "atlas_alone_periods": at_alone, "atlas_alone_eval": at_eval, "corr_book_atlas_daily": corr_book_atlas, **res_both,
                 "neighbours": nbs, "verdict": "REPORT", "why": "reported with the book, not a separate verdict (PREREG)"}
    json.dump([rec, rec_atlas], open(os.path.join(HERE, "results.json"), "w"), indent=1,
              default=lambda x: x.item() if hasattr(x, "item") else str(x))
    BK.to_csv(os.path.join(HERE, "book_trades.csv"), index=False)
    print(json.dumps({k: rec[k] for k in ("verdict", "why", "placebo_p_side", "placebo_p_time", "dsr", "month_share_max", "eval")}, default=str))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
