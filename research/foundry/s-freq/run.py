"""s-freq: d-playbook leans as intraday rules + their books, exactly as PREREG.md (commit ad36725e). Paper research only.

    python -X utf8 research/foundry/s-freq/run.py                       # full: placebo 300, MFFU 4000 paths
    python -X utf8 research/foundry/s-freq/run.py --placebo 20 --paths 200   # quick look
Writes results.json (one entry per strategy x sizing, CG-1 per entry), trades_<id>.csv.gz, table.md.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
sys.path.insert(0, ROOT)
import harness as H  # noqa: E402

_spec = importlib.util.spec_from_file_location("gate_rescore", os.path.join(ROOT, "research", "foundry", "s-gatecheck", "rescore.py"))
RS = importlib.util.module_from_spec(_spec); sys.modules["gate_rescore"] = RS; _spec.loader.exec_module(RS)
_spec = importlib.util.spec_from_file_location("ibext_run", os.path.join(ROOT, "research", "foundry", "s-ibext", "run.py"))
IB = importlib.util.module_from_spec(_spec); sys.modules["ibext_run"] = IB; _spec.loader.exec_module(IB)

TICK = 0.25
PREREG_COMMIT = "ad36725e"
N_VARIANTS = 24
EXTRA = ("post-fresh Dec18-22", "2026-12-18", "2026-12-22")
EOD = 955
RULES = ["R1", "R2", "R3", "R4", "R5"]
NAMES = {"R1": "IB break in the gap's direction, any time", "R2": "Midday (12-14) IB break",
         "R3": "Opening drive after a normal overnight range", "R4": "Trend-day EMA20 pullback after a big overnight range",
         "R5": "IB break after a VIX down day", "BOOK": "Combined book R1-R5 (one position, first signal wins)"}
MAIN = {"gap": 0.10, "mid": (720, 840), "od_band": (0.75, 1.25), "ema_onr": 1.25, "vix": -0.05}
LO = {"gap": 0.05, "mid": (690, 840), "od_band": (0.65, 1.35), "ema_onr": 1.15, "vix": -0.03}
HI = {"gap": 0.15, "mid": (720, 870), "od_band": (0.85, 1.15), "ema_onr": 1.35, "vix": -0.07}
NB_KEY = {"R1": "gap", "R2": "mid", "R3": "od_band", "R4": "ema_onr", "R5": "vix"}


# ------------------------------------------------------------------------------------------- data (d-playbook build())
def build(sym):
    b = H.load_bars(sym, "5m").copy()
    b["ema9"] = b["close"].ewm(span=9, adjust=False).mean()
    b["ema20"] = b["close"].ewm(span=20, adjust=False).mean()
    r = b[b.rth]
    on = b[(~b.rth) & ((b["mod"] >= 18 * 60) | (b["mod"] < 570))]
    d = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d = d.join(on.groupby("day").agg(onh=("high", "max"), onl=("low", "min")))
    d["rng"] = d.h - d.l
    d["onr"] = d.onh - d.onl
    d["pdh"], d["pdc"] = d.h.shift(1), d.c.shift(1)
    d["adr20"] = d.rng.rolling(20).mean().shift(1)
    d["onr20"] = d.onr.rolling(20).mean().shift(1)
    vix = H.context_1d("VIX")["close"]
    vix.index = vix.index.normalize()
    vchg = vix.pct_change()
    d["vixchg"] = [vchg[vchg.index < x].iloc[-1] if (vchg.index < x).any() else np.nan for x in d.index]
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    news_days = set(pd.to_datetime(ev.loc[ev.impact == "high", "date"]).dt.normalize())
    d["news"] = [x in news_days for x in d.index]
    return b, d


def candidates(b, d):
    """Every raw setup event per day (d-playbook definitions) with both managements' stops/targets; rules filter later."""
    out = []
    rth = b[b.rth]
    for day, g in rth.groupby("day"):
        if day not in d.index:
            continue
        D = d.loc[day]
        if not np.isfinite(D.adr20) or not np.isfinite(D.pdh) or not np.isfinite(D.onh):
            continue
        adr = D.adr20
        t = g["t"].to_numpy(); o = g["open"].to_numpy(); h = g["high"].to_numpy(); l = g["low"].to_numpy()
        c = g["close"].to_numpy(); v = g["volume"].to_numpy(float); mod = g["mod"].to_numpy()
        e9 = g["ema9"].to_numpy(); e20 = g["ema20"].to_numpy()
        n = len(g)
        if n < 20 or mod[0] != 570:
            continue
        ib = mod < 630
        if ib.sum() < 12:
            continue
        tp = (h + l + c) / 3
        vw = np.cumsum(tp * v) / np.maximum(np.cumsum(v), 1)
        hh = np.maximum.accumulate(h); ll = np.minimum.accumulate(l)
        ibh, ibl = h[ib].max(), l[ib].min()
        ibm = (ibh + ibl) / 2
        gp = (o[0] - D.pdc) / adr
        onx = D.onr / D.onr20 if np.isfinite(D.onr20) and D.onr20 > 0 else np.nan
        base = {"day": day, "gap": gp, "onx": onx, "vixchg": D.vixchg, "news": bool(D.news)}

        def add(kind, i, side, stopA, stopB, tgtB=np.nan):
            ref = c[i]
            rA, rB = abs(ref - stopA), abs(ref - stopB)
            if rA < TICK or rB < TICK:
                return
            out.append({**base, "kind": kind, "sig_t": int(t[i]), "time": int(t[i]) + 300, "sig_mod": int(mod[i]),
                        "entry_mod": int(mod[i]) + 5, "side": side, "ref": ref,
                        "stopA": stopA, "tgtA": ref + side * 2 * rA, "rA": rA, "stopB": stopB, "tgtB": tgtB, "rB": rB})

        # IB_EXT: first 5m close beyond the IB per side, signal bars 10:30 .. 15:45 (rules cut to 15:00 where the playbook does)
        done = {1: False, -1: False}
        for i in range(12, n):
            if mod[i] > 945:
                break
            for side in (1, -1):
                if done[side]:
                    continue
                if (side == 1 and c[i] > ibh) or (side == -1 and c[i] < ibl):
                    done[side] = True
                    add("IB", i, side, ibm, (ibl - TICK) if side == 1 else (ibh + TICK))
        # OPEN_DRIVE_A (bars 0..2)
        mv = c[2] - o[0]
        if abs(mv) >= 0.10 * adr:
            if mv > 0 and l[:3].min() >= o[0] - 0.05 * adr:
                s = l[:3].min() - TICK
                add("OD", 2, 1, s, s)
            if mv < 0 and h[:3].max() <= o[0] + 0.05 * adr:
                s = h[:3].max() + TICK
                add("OD", 2, -1, s, s)
        # EMA_PULLBACK
        done = {1: False, -1: False}
        for i in range(12, n):
            if mod[i] < 630:
                continue
            if mod[i] > 870:
                break
            if not done[1] and e9[i] > e20[i] and c[i] > vw[i] and hh[i - 1] > ibh and l[i] <= e20[i] and c[i] > e20[i]:
                s = min(l[i], c[i] - 0.05 * adr) - TICK
                tg = hh[i - 1]
                done[1] = True
                if tg >= c[i] + TICK:
                    add("EMA", i, 1, s, s, tg)
                else:
                    add("EMA", i, 1, s, s, np.nan)   # B not tradable (marked by NaN target + flag below)
                    out[-1]["noB"] = True
            if not done[-1] and e9[i] < e20[i] and c[i] < vw[i] and ll[i - 1] < ibl and h[i] >= e20[i] and c[i] < e20[i]:
                s = max(h[i], c[i] + 0.05 * adr) + TICK
                tg = ll[i - 1]
                done[-1] = True
                if tg <= c[i] - TICK:
                    add("EMA", i, -1, s, s, tg)
                else:
                    add("EMA", i, -1, s, s, np.nan)
                    out[-1]["noB"] = True
    c = pd.DataFrame(out)
    if "noB" not in c:
        c["noB"] = False
    c["noB"] = c["noB"].fillna(False).astype(bool)
    return c


def rule_mask(c, rule, p, skip_news=True):
    m = pd.Series(True, index=c.index)
    if skip_news:
        m &= ~c["news"]
    if rule == "R1":
        m &= (c.kind == "IB") & (c.gap.abs() >= p["gap"]) & (np.sign(c.gap) == c.side) & (c.sig_mod <= 945)
    elif rule == "R2":
        lo, hi = p["mid"]
        m &= (c.kind == "IB") & (c.sig_mod <= 900) & (c.entry_mod >= lo) & (c.entry_mod < hi)
    elif rule == "R3":
        lo, hi = p["od_band"]
        m &= (c.kind == "OD") & (c.onx >= lo) & (c.onx <= hi)
    elif rule == "R4":
        m &= (c.kind == "EMA") & (c.onx > p["ema_onr"])
    elif rule == "R5":
        m &= (c.kind == "IB") & (c.sig_mod <= 900) & (c.vixchg < p["vix"])
    return m


def make_sig(c, rules, p, mg, sizing, pv, skip_news=True):
    parts = []
    for k, r in enumerate(rules):
        x = c[rule_mask(c, r, p, skip_news)].copy()
        if mg == "B" and r == "R4":
            x = x[~x["noB"]]
        x["stop"], x["target"], x["risk_sig"] = x["stop" + mg], x["tgt" + mg], x["r" + mg]
        x["rule"], x["rk"] = r, k
        parts.append(x)
    s = pd.concat(parts).sort_values(["time", "rk"], kind="stable").reset_index(drop=True)
    s["qty"] = np.clip(np.floor(250.0 / (s["risk_sig"] * pv)), 1, 40) if sizing == "250" else 1.0
    return s


COLS = ["time", "side", "stop", "target", "qty"]


def run_sim(sig, sym, book, one_m=False):
    f = H.simulate_1m if one_m else H.simulate
    return f(sig[COLS], sym, eod_mod=EOD, one_at_a_time=book)


def period_rows(tr, sym):
    st = H.stats(tr, "usd", periods=H.PERIODS + [EXTRA], sym=sym)
    rows = []
    for name in [q[0] for q in H.PERIODS] + [EXTRA[0], "ALL"]:
        r = st.loc[name]
        f = lambda k: None if pd.isna(r[k]) else float(r[k])
        rows.append({"name": name, "trades": int(r["trades"]), "per_week": f("tr_wk"), "pf": f("PF"), "net": float(r["net$"]),
                     "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]), "win_pct": f("win%"), "avg_r": f("avgR")})
    return rows, st


def net_between(tr, a, z):
    if not len(tr):
        return 0.0
    d = pd.to_datetime(tr["day"].astype(str))
    return round(float(tr.loc[((d >= a) & (d <= z)).to_numpy(), "usd"].sum()), 0)


def placebo_job(args):
    key, sig, book, n = args
    kw = {"eod_mod": EOD, "one_at_a_time": book}
    return key, {m: H.placebo(sig[COLS], "NQ", n, m, sim_kw=kw) for m in ("direction", "time")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=4000)
    ap.add_argument("--placebo", type=int, default=300)
    a = ap.parse_args()
    t0 = time.time()
    b, d = build("NQ")
    c = candidates(b, d)
    c = c[c.day >= pd.Timestamp("2021-10-01")]
    print("candidates", c.groupby("kind").size().to_dict(), f"{time.time() - t0:.0f}s")

    # ---- reproduction (1 MNQ, mgmt A, no news skip) vs d-playbook cells
    repro = {}
    pb = {"R2": ("IB", {"mid": (720, 840)}), "R3": ("OD", {"od_band": (0.75, 1.25)}), "R4": ("EMA", {"ema_onr": 1.25}),
          "R5": ("IB", {"vix": -0.05})}
    for r in ["R1", "R2", "R3", "R4", "R5"]:
        p = dict(MAIN)
        s = make_sig(c, [r], p, "A", "1", 2.0, skip_news=False)
        if r == "R1":
            s = s[s.sig_mod <= 900]
        tr = run_sim(s, "NQ", False)
        repro[r] = {"A_2021_25": int(((tr.day >= "2021-10-18") & (tr.day <= "2025-12-31")).sum()),
                    "B_2026": int((tr.day >= "2026-01-01").sum()),
                    "A_usd": net_between(tr, "2021-10-18", "2025-12-31"), "B_usd": net_between(tr, "2026-01-01", "2026-12-22")}
    repro["playbook"] = {"R1 (IB_EXT gapdir=with)": "411 / 108, +10,121 / +6,830", "R2 (tod 1200-1400)": "212 / 45, +4,709 / +2,445",
                         "R3 (OD_A onr mid)": "145 / 30, +3,772 / +1,086", "R4 (EMA onr high)": "237 / 59, +3,418 / +1,212",
                         "R5 (IB vixchg down)": "218 / 50, +3,970 / +2,545"}
    print("repro", json.dumps(repro))

    # ---- ES candidates
    be, de = build("ES")
    ce = candidates(be, de)

    strategies = [(r, mg) for r in RULES for mg in ("A", "B")] + [("BOOK", "A"), ("BOOK", "B")]
    entries, sigs, trades = [], {}, {}
    for (r, mg) in strategies:
        rules = RULES if r == "BOOK" else [r]
        book = r == "BOOK"
        for sz in ("250", "1"):
            key = f"{r}-{mg}|{sz}"
            sig = make_sig(c, rules, MAIN, mg, sz, 2.0)
            tr = run_sim(sig, "NQ", book)
            rows, st = period_rows(tr, "NQ")
            sigs[key], trades[key] = sig, tr
            e = {"id": f"s-freq-{r}-{mg}-{sz}", "key": key, "rule": r, "mgmt": mg, "sizing": sz,
                 "name": f"{NAMES[r]} [{mg}] {'$250 risk' if sz == '250' else '1 MNQ'}", "periods": rows,
                 "by_year": st.attrs.get("by_year"), "variants": N_VARIANTS, "prereg_commit": PREREG_COMMIT,
                 "avg_micros": round(float(tr["qty"].mean()), 2) if len(tr) else None,
                 "median_stop_pts": round(float(tr["risk_pts"].median()), 1) if len(tr) else None}
            # DSR n=1 detail
            ds = H.deflated_sharpe(H.daily(tr), 1)
            e["dsr_detail"], e["dsr"] = ds, ds.get("dsr")
            # month share
            e["month_share_max"], e["month_share_month"] = IB.month_share(tr) if len(tr) else (None, None)
            # neighbours
            nbs = []
            for nm, P in (("low", LO), ("high", HI)):
                if book:
                    ps = dict(LO if nm == "low" else HI)
                else:
                    ps = dict(MAIN); ps[NB_KEY[r]] = P[NB_KEY[r]]
                t2 = run_sim(make_sig(c, rules, ps, mg, sz, 2.0), "NQ", book)
                r2, _ = period_rows(t2, "NQ")
                nbs.append({"name": nm, "params": {k: ps[k] for k in ([NB_KEY[r]] if not book else ps)}, "periods": r2})
            e["neighbours"] = nbs
            # ES
            se = make_sig(ce, rules, MAIN, mg, sz, 5.0)
            te = run_sim(se, "ES", book)
            re_, _ = period_rows(te, "ES")
            e["es"] = {"net_all": round(float(te["usd"].sum()), 0) if len(te) else 0.0, "trades": int(len(te)),
                       "periods": re_, "note": "ES 5m starts 2025-04-14"}
            # 1m intrabar check 2026
            t1 = run_sim(sig, "NQ", book, one_m=True)
            e["intrabar_1m_2026"] = {"net_5m": net_between(tr, "2026-01-01", "2026-12-22"),
                                     "net_1m": net_between(t1, "2026-01-01", "2026-12-22"),
                                     "trades_5m": int((tr.day >= "2026-01-01").sum()) if len(tr) else 0,
                                     "trades_1m": int((t1.day >= "2026-01-01").sum()) if len(t1) else 0}
            e["corr_live"] = H.corr_with_current(H.daily(tr)) if len(tr) else None
            if book and len(tr):
                m = sig.drop_duplicates("time").set_index("time")["rule"]
                # entry = open of first bar >= signal time; signal time = sig_t + 300 = that bar's start
                e["book_mix"] = {k: int(v) for k, v in tr["entry_t"].map(m).value_counts().items()}
            entries.append(e)
            print(f"{key:14s} n={len(tr):5d} " + " | ".join(f"{q['name'][:8]} {q['net']:>8,.0f} PF {q['pf']}" for q in rows[:4]),
                  f"ES {e['es']['net_all']:,.0f} NB {[x['periods'][0]['net'] for x in nbs]} DSR {e['dsr']} "
                  f"1m26 {e['intrabar_1m_2026']}", f"{time.time() - t0:.0f}s", flush=True)

    # ---- placebo (parallel)
    jobs = [(e["key"], sigs[e["key"]], e["rule"] == "BOOK", a.placebo) for e in entries]
    with ProcessPoolExecutor(4) as ex:
        pl = dict(ex.map(placebo_job, jobs))
    for e in entries:
        e["placebo"] = pl[e["key"]]
        e["placebo_p_side"], e["placebo_p_time"] = pl[e["key"]]["direction"]["p"], pl[e["key"]]["time"]["p"]
    print("placebo done", f"{time.time() - t0:.0f}s", flush=True)

    # ---- CG-1
    for e in entries:
        r = RS.cg1(e)
        e["cg1"] = {k: {"ok": bool(ok), "why": w} for k, (ok, w) in r.items()}
        e["cg1_failed"] = [k for k, (ok, _) in r.items() if not ok]
        e["cg1_pass"] = not e["cg1_failed"]
        im = e["intrabar_1m_2026"]
        e["artefact_1m"] = bool(e["cg1_pass"] and im["net_5m"] > 0 and im["net_1m"] <= 0)

    # ---- MFFU (s-prop sim via s-ibext's sim_cell)
    cal = [x.strftime("%Y-%m-%d") for x in pd.to_datetime(H.day_table("NQ").index)]
    cal = [x for x in cal if x >= "2021-10-18"]
    mjobs = []
    for e in entries:
        tr = trades[e["key"]].copy()
        if not len(tr):
            continue
        tr["mae"] = IB.mae_pts(tr, "NQ")
        mjobs.append((e["key"], tr, cal, None, "risk" if e["sizing"] == "250" else "1", a.paths))
    with ProcessPoolExecutor(4) as ex:
        ms = dict(ex.map(IB.sim_cell, mjobs))
    for e in entries:
        m = ms.get(e["key"])
        if m:
            e["mffu"] = m
            e["eval"] = {"p50k": m["B50"]["p_pass"], "days50k": m["B50"]["pass_days_med"], "p25k": m["B25"]["p_pass"],
                         "days25k": m["B25"]["pass_days_med"], "pR25k": m["R25"]["p_pass"], "daysR25k": m["R25"]["pass_days_med"]}
    print("mffu done", f"{time.time() - t0:.0f}s", flush=True)

    for e in entries:
        tr = trades[e["key"]]
        if len(tr):
            tr.drop(columns=["et"], errors="ignore").to_csv(os.path.join(HERE, f"trades_{e['key'].replace('|', '_')}.csv.gz"), index=False)
    out = {"lane": "s-freq", "prereg_commit": PREREG_COMMIT, "variants": N_VARIANTS, "repro": repro, "entries": entries}
    json.dump(out, open(os.path.join(HERE, "results_full.json"), "w"), indent=1, default=float)
    # foundry loader format: a list of strategies (only $250 entries carry the verdict; 1 MNQ listed too, role "sizing check")
    lst = []
    by = {e["key"]: e for e in entries}
    for e in entries:
        if e["sizing"] != "250":
            continue
        x = {k: v for k, v in e.items() if k not in ("placebo",)}
        o = by[e["key"].replace("|250", "|1")]
        x["sizing_1mnq"] = {"periods": o["periods"], "cg1_pass": o["cg1_pass"], "cg1_failed": o["cg1_failed"], "eval": o.get("eval"),
                            "placebo_p_side": o["placebo_p_side"], "placebo_p_time": o["placebo_p_time"], "es_net_all": o["es"]["net_all"]}
        x["role"] = "verdict sizing $250 risk (1 MNQ nested in sizing_1mnq)"
        x["prop_note"] = "fits every MFFU account (intraday, flat 15:55 ET)"
        x["family"] = "auction / IB / open-drive / trend pullback"
        lst.append(x)
    json.dump(lst, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)

    L = ["| rule | mgmt | sizing | trades/wk | PF 21-25 / 26H1 / Jul-Oct / fresh | net $ all | $/month | max DD $ | win % | "
         "periods | placebo | DSR | ES | neighbours | month | CG-1 | B50K pass / days | B25K | R25K | 1m 2026 net (5m) |",
         "|" + "---|" * 20]
    for e in entries:
        P = e["periods"]; A = P[-1]; g = e["cg1"]
        ok = lambda k: ("ok" if g[k]["ok"] else "FAIL") + f" ({g[k]['why']})"
        ev = e.get("eval") or {}
        L.append(f"| {e['rule']} {NAMES[e['rule']]} | {e['mgmt']} | {'$250' if e['sizing'] == '250' else '1 MNQ'} | "
                 f"{A['per_week']} | {' / '.join(str(q['pf']) for q in P[:4])} | {A['net']:,.0f} | {A['usd_month']:,.0f} | "
                 f"{A['max_dd']:,.0f} | {A['win_pct']} | {ok('periods')} | {ok('placebo')} | {ok('sharpe')} | {ok('es')} | "
                 f"{ok('neighbours')} | {ok('month_share')} | **{'PASS' if e['cg1_pass'] else 'fail'}** | "
                 f"{ev.get('p50k')} / {ev.get('days50k')} | {ev.get('p25k')} / {ev.get('days25k')} | {ev.get('pR25k')} / {ev.get('daysR25k')} | "
                 f"{e['intrabar_1m_2026']['net_1m']:,.0f} ({e['intrabar_1m_2026']['net_5m']:,.0f}) |")
    open(os.path.join(HERE, "table.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print("PASS:", [e["key"] for e in entries if e["cg1_pass"]], f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
