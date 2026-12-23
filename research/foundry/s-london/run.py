"""Foundry wave 4 lane s-london: the 9 pre-registered London-session rules of PREREG.md (commit 18c03d27), NQ + ES 5m.
Paper research only. -> results.json (wave schema), results.md, trades_<id>_<sym>.csv.

    python -X utf8 research/foundry/s-london/run.py            # everything (placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/s-london/run.py --quick    # no placebos (smoke)
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402
from tools.quant import events_study as EVS  # noqa: E402

N_VARIANTS = 36
FAMILY = "s-london"
QUICK = "--quick" in sys.argv
RISK = 250.0
TK = 0.25
PROP_NOTE = ("fits every MFFU account (every trade opens and closes the same CME day before 16:00 ET; no weekend). "
             "L1 / L5 hold through the 08:30 ET data: on a Rapid funded account the 2-min news ban needs them flat or skipped")


# ------------------------------------------------------------------------------------------------ day frame
def frame(sym):
    b = H.load_bars(sym, "5m")
    g = H.day_table(sym)
    tr = pd.concat([g["h"] - g["l"], (g["h"] - g["pc"]).abs(), (g["l"] - g["pc"]).abs()], axis=1).max(axis=1)
    g["atr"] = tr.rolling(14).mean().shift(1)
    mod = b["mod"]
    asia = b[(mod >= 1140) | (mod < 180)].groupby("day").agg(ah=("high", "max"), al=("low", "min"))
    lo = b[(mod >= 180) & (mod < 570)].groupby("day").agg(lo_o=("open", "first"), lo_c=("close", "last"),
                                                          lo_h=("high", "max"), lo_l=("low", "min"))
    g = g.join(asia).join(lo)
    for m in (510, 570, 630, 690):
        g[f"t{m}"] = b[mod == m].groupby("day")["t"].first()
    g["t960"] = b[mod == 960].groupby("day")["t"].first()
    g["t960"] = g["t960"].fillna(b[b.rth].groupby("day")["t"].max() + 300)
    for W in (30, 60, 90):
        w = b[(mod >= 180) & (mod < 180 + W)].groupby("day").agg(fo=("open", "first"), fc=("close", "last"),
                                                                fh=("high", "max"), fl=("low", "min"), fn=("open", "size"))
        g = g.join(w.add_suffix(f"_{W}"))
    g.index = pd.DatetimeIndex(g.index)
    g = g[g.index.dayofweek < 5]
    g = g.dropna(subset=["atr", "pc", "t570", "ah", "lo_o"])
    # bars 03:00-09:25 per day (for the scans)
    lb = b[(mod >= 180) & (mod < 570)]
    g.attrs["bars"] = {pd.Timestamp(d): (x["t"].to_numpy(), x["mod"].to_numpy(), x["high"].to_numpy(), x["low"].to_numpy(),
                                         x["close"].to_numpy()) for d, x in lb.groupby("day")}
    return g


ROWCOLS = ["time", "side", "stop", "target", "exit_time", "limit", "limit_until"]


def sig_df(rows):
    df = pd.DataFrame(rows, columns=ROWCOLS)
    if len(df) and df["limit"].isna().all():
        df = df.drop(columns=["limit", "limit_until"])
    return df


def row(t, side, stop, xt, target=np.nan, limit=np.nan, limit_until=None):
    return {"time": int(t), "side": int(side), "stop": float(stop), "target": float(target), "exit_time": int(xt),
            "limit": float(limit), "limit_until": (int(limit_until) if limit_until is not None else None)}


# ------------------------------------------------------------------------------------------------ the signals' building blocks
def asia_break(g):
    """day -> (side, signal bar start t): first 5m bar 03:00-04:55 that CLOSES beyond the Asia box."""
    out = {}
    for d, x in g.iterrows():
        bb = g.attrs["bars"].get(d)
        if bb is None:
            continue
        t, m, hi, lo, c = bb
        for i in range(len(t)):
            if m[i] >= 300:
                break
            if c[i] > x["ah"]:
                out[d] = (1, int(t[i]))
                break
            if c[i] < x["al"]:
                out[d] = (-1, int(t[i]))
                break
    return out


def london_side(g, k=0.25):
    m = g["lo_c"] - g["lo_o"]
    s = np.where(m >= k * g["atr"], 1, np.where(m <= -k * g["atr"], -1, 0))
    return dict(zip(g.index, s.astype(int)))


def first_hour_side(g, W=60):
    m = g[f"fc_{W}"] - g[f"fo_{W}"]
    s = np.sign(m.fillna(0)).astype(int)
    return dict(zip(g.index, s))


def ok_conf(conf, d, side, t=None):
    """conf: day -> side (int) or (side, t)."""
    if conf is None:
        return True
    c = conf.get(d)
    if c is None:
        return False
    if isinstance(c, tuple):
        return c[0] == side and (t is None or c[1] <= t)
    return c == side


# ------------------------------------------------------------------------------------------------ the rules
def l1(g, X=570, conf=None):
    out = []
    xcol = f"t{X}"
    for d, (s, t) in asia_break(g).items():
        x = g.loc[d]
        if not np.isfinite(x[xcol]) or not ok_conf(conf, d, s, t):
            continue
        stop = x["al"] - TK if s == 1 else x["ah"] + TK
        out.append(row(t + 300, s, stop, x[xcol]))
    return sig_df(out)


def l2(g, r=0.5, conf=None):
    out = []
    side = london_side(g, 0.25)
    for d, x in g.iterrows():
        s = side[d]
        if s == 0 or not ok_conf(conf, d, s):
            continue
        rng = x["lo_h"] - x["lo_l"]
        if s == 1:
            lvl = x["lo_h"] - r * rng
            if x["lo_c"] < lvl:
                continue
            stop = x["lo_l"] - TK
        else:
            lvl = x["lo_l"] + r * rng
            if x["lo_c"] > lvl:
                continue
            stop = x["lo_h"] + TK
        lvl = round(lvl / TK) * TK
        out.append(row(x["t570"], s, stop, x["t960"], limit=lvl, limit_until=x["t570"] + 85 * 60))
    return sig_df(out)


def l3(g, k=0.10, conf=None):
    out = []
    side = london_side(g, 0.25)
    for d, x in g.iterrows():
        s = side[d]
        if s == 0 or not ok_conf(conf, d, s):
            continue
        if s == 1 and x["lo_h"] - x["lo_c"] >= k * x["atr"]:
            out.append(row(x["t570"], 1, x["lo_l"] - TK, x["t960"], target=x["lo_h"]))
        elif s == -1 and x["lo_c"] - x["lo_l"] >= k * x["atr"]:
            out.append(row(x["t570"], -1, x["lo_h"] + TK, x["t960"], target=x["lo_l"]))
    return sig_df(out)


def l5(g, W=60, conf=None):
    out = []
    for d, x in g.iterrows():
        if not (x.get(f"fn_{W}", 0) >= W // 5 - 1) or not np.isfinite(x["t690"]):
            continue
        s = int(np.sign(x[f"fc_{W}"] - x[f"fo_{W}"]))
        if s == 0 or not ok_conf(conf, d, s):
            continue
        t, m, hi, lo, c = g.attrs["bars"][d]
        trig = x[f"fh_{W}"] + TK if s == 1 else x[f"fl_{W}"] - TK
        sel = m >= 180 + W
        hit = np.nonzero(sel & ((hi >= trig) if s == 1 else (lo <= trig)))[0]
        if len(hit) == 0:
            continue
        i = hit[0]
        stop = x[f"fl_{W}"] - TK if s == 1 else x[f"fh_{W}"] + TK
        out.append(row(int(t[i]) + 300, s, stop, x["t690"]))
    return sig_df(out)


def o1(g, k=0.25, conf=None):
    out = []
    side = london_side(g, k)
    for d, x in g.iterrows():
        s = side[d]
        if s == 0 or not ok_conf(conf, d, s):
            continue
        out.append(row(x["t570"], s, x["lo_l"] - TK if s == 1 else x["lo_h"] + TK, x["t960"]))
    return sig_df(out)


# confirmation builders from the OTHER market's frame (kw = the rule's params, for the ones that use the same param)
CONF = {
    "L1": lambda go, kw: asia_break(go),
    "L2": lambda go, kw: london_side(go, 0.25),
    "L3": lambda go, kw: london_side(go, 0.25),
    "L5": lambda go, kw: first_hour_side(go, kw.get("W", 60)),
    "O1": lambda go, kw: london_side(go, kw.get("k", 0.25)),
}

# (id, name, source, fn, main kw, neighbours, confirmed-by-the-other-market base id or None)
LIEN = "Kathy Lien, Day Trading and Swing Trading the Currency Market (2008)"
MURPHY = "; ES confirmation: John Murphy, Intermarket Analysis (2004)"
RULES = [
    ("L1", "Asia box break (5m close beyond 19:00-03:00 box, 03:00-04:55) held to the NY open, stop beyond the box's other side",
     LIEN, l1, {"X": 570}, [{"X": 510}, {"X": 630}], None),
    ("L2", "London trend >= 0.25 ATR, buy/sell the 50% pullback of the London range 09:30-11:00, stop beyond the London extreme, flat 15:55",
     LIEN + "; Raschke & Connors, Street Smarts (1995) first-pullback entry", l2, {"r": 0.5}, [{"r": 0.382}, {"r": 0.618}], None),
    ("L3", "London trend >= 0.25 ATR, with it at 09:30, target = the London extreme (>= 0.10 ATR away), stop beyond the other extreme",
     "ICT 2022 Mentorship (draw on liquidity); " + LIEN, l3, {"k": 0.10}, [{"k": 0.05}, {"k": 0.20}], None),
    ("L5", "Raschke first hour at 03:00: stop entry beyond the 03:00-04:00 range on the side the hour closed, stop the other side, flat 11:30",
     "Linda Raschke, Street Smarts (1995) / first-hour rule", l5, {"W": 60}, [{"W": 30}, {"W": 90}], None),
    ("L1E", "L1 + ES also closed beyond its own Asia box the same side first", LIEN + MURPHY, l1, {"X": 570}, [{"X": 510}, {"X": 630}], "L1"),
    ("L2E", "L2 + ES London move same side >= 0.25 ES ATR", LIEN + MURPHY, l2, {"r": 0.5}, [{"r": 0.382}, {"r": 0.618}], "L2"),
    ("L3E", "L3 + ES London move same side >= 0.25 ES ATR", "ICT 2022; " + LIEN + MURPHY, l3, {"k": 0.10}, [{"k": 0.05}, {"k": 0.20}], "L3"),
    ("L5E", "L5 + ES first hour closed the same direction", "Raschke 1995" + MURPHY, l5, {"W": 60}, [{"W": 30}, {"W": 90}], "L5"),
    ("O1E", "s-overnight O1 exactly + ES London move same side >= 0.25 ES ATR", LIEN + MURPHY, o1, {"k": 0.25}, [{"k": 0.15}, {"k": 0.35}], "O1"),
]


# ------------------------------------------------------------------------------------------------ measures
def first_day(sym):
    return pd.Timestamp(H.load_bars(sym, "5m")["day"].min())


def months_between(a, z):
    return max((pd.Timestamp(z) - pd.Timestamp(a)).days + 1, 1) / 30.437


def dd(x):
    c = np.cumsum(x)
    return float((np.maximum.accumulate(np.maximum(c, 0)) - c).max()) if len(c) else 0.0


def pf_of(r):
    w, l = r[r > 0].sum(), -r[r < 0].sum()
    return round(float(w / l), 3) if l > 0 else (None if w == 0 else 99.0)


def period_rows(tr, sym, start_floor=None):
    out = []
    day = pd.to_datetime(tr["day"].astype(str)) if len(tr) else pd.Series([], dtype="datetime64[ns]")
    f0 = max(first_day(sym), pd.Timestamp("2021-10-18"))
    if start_floor is not None:
        f0 = max(f0, pd.Timestamp(start_floor))
    for name, a, z in H.PERIODS:
        A = max(pd.Timestamp(a), f0)
        m = ((day >= A) & (day <= pd.Timestamp(z))).to_numpy() if len(tr) else np.zeros(0, bool)
        r = tr.loc[m, "r"].to_numpy(float) if len(tr) else np.zeros(0)
        x = r * RISK
        mo = months_between(A, z) if A <= pd.Timestamp(z) else 1
        out.append({"name": name, "trades": int(len(x)), "per_week": round(len(x) / (mo * 30.437 / 7), 2),
                    "pf": pf_of(x) if len(x) else None, "net": round(float(x.sum()), 0),
                    "usd_month": round(float(x.sum()) / mo, 0), "max_dd": round(dd(x), 0),
                    "win_pct": round(100 * float((x > 0).mean()), 1) if len(x) else None,
                    "net_1micro": round(float(tr.loc[m, "usd"].sum()), 0) if len(tr) else 0.0})
    return out


def month_share(tr):
    if len(tr) == 0 or tr["r"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"].astype(str)).dt.to_period("M"))["r"].sum()
    return round(float(m.max() / tr["r"].sum()), 3)


def evals(tr):
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"].astype(str)).dt.strftime("%Y-%m-%d")
    out = {}
    for (name, _, _), (ename, _, _) in zip(H.PERIODS, EVS.PERIODS):
        e50 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=3000, max_loss=2000, soft=1000, room_f=1.0, cap=RISK)
        e25 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=1500, max_loss=1000, soft=600, room_f=1.0, cap=RISK)
        out[name] = {"p50k": e50.get("pass"), "days50k": e50.get("med_days"), "p25k": e25.get("pass"), "days25k": e25.get("med_days")}
    return out


def make(fn, g, kw, conf=None):
    return fn(g, **kw, conf=conf)


def main():
    G = {s: frame(s) for s in ("NQ", "ES")}
    B = {s: H.load_bars(s, "5m") for s in ("NQ", "ES")}
    results = []
    es0 = str(G["ES"].index.min().date())
    for rid, name, src, fn, kw, nbs, cb in RULES:
        cN = (lambda k: CONF[cb](G["ES"], k)) if cb else (lambda k: None)
        cE = (lambda k: CONF[cb](G["NQ"], k)) if cb else (lambda k: None)
        floor = es0 if cb else None
        sig = make(fn, G["NQ"], kw, cN(kw))
        tr = H.simulate(sig, "NQ")
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        pdir = H.placebo(sig, "NQ", 200, "direction") if not QUICK else {"p": None}
        ptim = H.placebo(sig, "NQ", 200, "time") if not QUICK else {"p": None}
        dsr = H.deflated_sharpe(H.daily(tr, start=(floor or "2021-10-18")), N_VARIANTS).get("dsr")
        neigh = []
        for k in nbs:
            trn = H.simulate(make(fn, G["NQ"], k, cN(k)), "NQ")
            neigh.append({"params": k, "variants": 1, "periods": period_rows(trn, "NQ", start_floor=floor)})
        tr_es = H.simulate(make(fn, G["ES"], kw, cE(kw)), "ES")
        tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        es_rows = period_rows(tr_es, "ES")
        m1 = [{"note": "no 1m second look (entries / exits on 5m bar opens and stop / target prices)"}]
        ev = evals(tr)
        corr = H.corr_with_current(H.daily(tr))
        ms = month_share(tr)
        prs = period_rows(tr, "NQ", start_floor=floor)
        d = pd.to_datetime(tr["day"].astype(str))
        pf21 = pf_of(tr.loc[d < "2026-01-01", "r"].to_numpy())
        pf26 = pf_of(tr.loc[d >= "2026-01-01", "r"].to_numpy())
        why = []
        bad = [p["name"] for p in prs if not (p["trades"] > 0 and p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF)]
        if bad:
            why.append("net<=0 or PF<1.15 in " + ", ".join(bad))
        if not QUICK and not (pdir["p"] < 0.05 and ptim["p"] < 0.05):
            why.append(f"placebo p side {pdir['p']} / time {ptim['p']}")
        if dsr is None or not dsr >= 0.95:
            why.append(f"DSR {dsr}")
        if not es_rows[0]["net"] > 0:
            why.append(f"ES 2025 Apr-Dec net {es_rows[0]['net']:+.0f}")
        nb_ok = all(n_["periods"][0]["net"] > 0 for n_ in neigh)
        if not nb_ok:
            why.append("neighbour 2021-25 net " + " / ".join(f"{n_['periods'][0]['net']:+.0f}" for n_ in neigh))
        if ms is None or ms > 0.40:
            why.append(f"top month share {ms}")
        watch = (all(p["trades"] > 0 and p["net"] > 0 for p in prs) and (pf21 or 0) >= 1.10 and (pf26 or 0) >= 1.10 and nb_ok
                 and not QUICK and min(pdir["p"], ptim["p"]) < 0.10)
        verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
        if cb and verdict == "STRONG":
            verdict = "WATCH"
            why.append("ES-confirmed row: long period is 2025 Apr-Dec only (PREREG caps it at WATCH)")
        allr = tr["r"].to_numpy() * RISK
        r = {"id": rid, "name": name, "source": src, "family": FAMILY,
             "data": ("NQ 5m, ES-confirmed: only " + es0 + "..2026-12-17 (ES 5m starts 2025-04-14); its '2021-25' = 2025 Apr-Dec") if cb else "NQ 5m 2021-10..2026-12-17 (ES 5m from 2025-04-14)",
             "params": kw, "neighbours": neigh, "variants": 4, "periods": prs, "es": {"periods": es_rows, "trades": int(len(tr_es))},
             "nq_1m": m1, "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
             "pf_2021_25": pf21, "pf_2026": pf26, "eval": ev.get("2026H1", {}), "eval_by_period": ev, "corr_live": corr,
             "all": {"trades": int(len(tr)), "net": round(float(allr.sum()), 0), "max_dd": round(dd(allr), 0),
                     "usd_month": round(float(allr.sum()) / months_between(floor or "2021-10-18", H.END), 0)},
             "prop_note": PROP_NOTE, "prices": {"builder50k": 91.80, "builder25k": [63, 43], "rapid25k": 97.20},
             "verdict": verdict, "why": "; ".join(why) or "passes every STRONG check"}
        results.append(r)
        print(rid, verdict, r["why"], flush=True)
    tag = "_quick" if QUICK else ""
    json.dump(results, open(os.path.join(HERE, f"results{tag}.json"), "w"), indent=1, default=str)
    md = ["| id | rule | PF P1 / P2 / P3 / fresh | net $ at $250 risk P1 / P2 / P3 / fresh | $/mo P1 / P2 / P3 / fresh | tr/wk | maxDD ALL | p side / time | DSR | ES 2025 net | neighbours 2021-25 net | top month | 50K pass / days (H1) | 25K pass / days (H1) | 1m net H1 / Jul-Oct / fresh | corr LIT / ATLAS | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        P, e = r["periods"], r["eval"]
        m1 = "n/a"
        md.append(f"| {r['id']} | {r['name']} | " + " / ".join(str(p['pf']) for p in P) + " | " + " / ".join(f"{p['net']:+,.0f}" for p in P)
                  + " | " + " / ".join(f"{p['usd_month']:+,.0f}" for p in P) + " | " + " / ".join(f"{p['per_week']:.1f}" for p in P)
                  + f" | {r['all']['max_dd']:,.0f} | {r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {r['es']['periods'][0]['net']:+,.0f} | "
                  + " / ".join(f"{n['periods'][0]['net']:+,.0f}" for n in r["neighbours"]) + f" | {r['month_share_max']} | "
                  f"{e.get('p50k')}% / {e.get('days50k')} | {e.get('p25k')}% / {e.get('days25k')} | {m1} | "
                  f"{r['corr_live'].get('lit_usd')} / {r['corr_live'].get('atlas_usd')} | {r['verdict']} |")
    open(os.path.join(HERE, f"results{tag}.md"), "w").write("\n".join(md) + "\n\nWhy:\n" + "\n".join(f"- {r['id']}: {r['why']}" for r in results) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
