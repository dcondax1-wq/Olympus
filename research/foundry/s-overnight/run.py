"""Foundry wave 3 lane s-overnight: the 7 pre-registered Globex-session rules of PREREG.md (commit 2dd69549), NQ + ES 5m,
NQ 1m second look. Paper research only. -> results.json (wave schema), results.md, trades_<id>_<sym>.csv.

    python -X utf8 research/foundry/s-overnight/run.py            # everything (placebos 200 x 2 per main rule)
    python -X utf8 research/foundry/s-overnight/run.py --quick    # no placebos (smoke)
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

N_VARIANTS = 35
FAMILY = "s-overnight"
QUICK = "--quick" in sys.argv
RISK = 250.0
TK = 0.25
PROP_NOTE = "fits every MFFU account (every trade opens and closes inside RTH 09:30-15:55 ET; no overnight, no weekend)"


# ------------------------------------------------------------------------------------------------ day frame
def frame(sym):
    b = H.load_bars(sym, "5m")
    g = H.day_table(sym)
    tr = pd.concat([g["h"] - g["l"], (g["h"] - g["pc"]).abs(), (g["l"] - g["pc"]).abs()], axis=1).max(axis=1)
    g["atr"] = tr.rolling(14).mean().shift(1)
    mod = b["mod"]
    on = b[(mod >= 1080) | (mod < 570)].groupby("day").agg(onh=("high", "max"), onl=("low", "min"))
    lo = b[(mod >= 180) & (mod < 570)].groupby("day").agg(lo_o=("open", "first"), lo_c=("close", "last"),
                                                          lo_h=("high", "max"), lo_l=("low", "min"))
    g = g.join(on).join(lo)
    for m in (570, 585, 600, 630, 960):
        g[f"t{m}"] = b[mod == m].groupby("day")["t"].first()
    g["t960"] = g["t960"].fillna(b[b.rth].groupby("day")["t"].max() + 300)
    for X in (585, 600, 630):
        w = b[(mod >= 570) & (mod < X)].groupby("day").agg(wh=("high", "max"), wl=("low", "min"), wc=("close", "last"))
        g = g.join(w.add_suffix(f"_{X}"))
    g.index = pd.DatetimeIndex(g.index)
    g = g[g.index.dayofweek < 5]
    g["gap"] = g["o"] - g["pc"]
    return g.dropna(subset=["atr", "pc", "t570", "onh"])


def sig_df(rows):
    return pd.DataFrame(rows, columns=["time", "side", "stop", "target", "exit_time"])


def row(t, side, stop, x, target=np.nan):
    return {"time": int(t), "side": int(side), "stop": float(stop), "target": float(target), "exit_time": int(x["t960"])}


# ------------------------------------------------------------------------------------------------ the rules
def o1(g, sym, k=0.25):
    out = []
    for _, x in g.iterrows():
        if not np.isfinite(x["lo_o"]):
            continue
        m = x["lo_c"] - x["lo_o"]
        if m >= k * x["atr"]:
            out.append(row(x["t570"], 1, x["lo_l"] - TK, x))
        elif m <= -k * x["atr"]:
            out.append(row(x["t570"], -1, x["lo_h"] + TK, x))
    return sig_df(out)


def o2(g, sym, X=600):
    out = []
    for _, x in g.iterrows():
        t, wh, wl, wc = x[f"t{X}"], x[f"wh_{X}"], x[f"wl_{X}"], x[f"wc_{X}"]
        if not np.isfinite(t):
            continue
        if x["o"] > x["ph"] and wl > x["pc"] and wc > x["ph"]:
            out.append(row(t, 1, wl - TK, x))
        elif x["o"] < x["pl"] and wh < x["pc"] and wc < x["pl"]:
            out.append(row(t, -1, wh + TK, x))
    return sig_df(out)


def o3(g, sym, k=0.10):
    out = []
    for _, x in g.iterrows():
        gp = x["gap"]
        if not (x["pl"] <= x["o"] <= x["ph"]) or abs(gp) < k * x["atr"] or abs(gp) < 2 * TK:
            continue
        s = -int(np.sign(gp))
        out.append(row(x["t570"], s, x["o"] - s * abs(gp), x, target=x["pc"]))
    return sig_df(out)


def o4(g, sym, k=0.0):
    out = []
    for _, x in g.iterrows():
        gp = x["gap"]
        if gp == 0 or abs(gp) < k * x["atr"]:
            continue
        if gp > 0:
            out.append(row(x["t570"], -1, x["onh"] + TK, x))
        else:
            out.append(row(x["t570"], 1, x["onl"] - TK, x))
    return sig_df(out)


def o5(g, sym, k=0.50):
    out = []
    for _, x in g.iterrows():
        gp, t = x["gap"], x["t600"]
        if abs(gp) < k * x["atr"] or not np.isfinite(t):
            continue
        s, wc = int(np.sign(gp)), x["wc_600"]
        if (wc - x["o"]) * s > 0:
            side = s
        elif (wc - x["o"]) * s < 0:
            side = -s
        else:
            continue
        out.append(row(t, side, x["wl_600"] - TK if side == 1 else x["wh_600"] + TK, x))
    return sig_df(out)


def o6(g, sym, k=0.0, b=None):
    out = []
    r = b[b.rth & (b["mod"] < 930)]
    byday = {d: grp for d, grp in r.groupby("day")}
    for d, x in g.iterrows():
        long_ = x["o"] < x["pl"] and (x["pl"] - x["o"]) >= max(k * x["atr"], TK)
        short_ = x["o"] > x["ph"] and (x["o"] - x["ph"]) >= max(k * x["atr"], TK)
        if not (long_ or short_):
            continue
        grp = byday.get(d)
        if grp is None or len(grp) < 2:
            continue
        hi, lo, tt = grp["high"].to_numpy(), grp["low"].to_numpy(), grp["t"].to_numpy()
        if long_:
            hit = np.nonzero(hi >= x["pl"] + TK)[0]
            if len(hit) == 0 or hit[0] + 1 >= len(tt):
                continue
            i = hit[0]
            out.append(row(tt[i + 1], 1, lo[: i + 1].min() - TK, x))
        else:
            hit = np.nonzero(lo <= x["ph"] - TK)[0]
            if len(hit) == 0 or hit[0] + 1 >= len(tt):
                continue
            i = hit[0]
            out.append(row(tt[i + 1], -1, hi[: i + 1].max() + TK, x))
    return sig_df(out)


def o7(g, sym, X=600):
    out = []
    for _, x in g.iterrows():
        t, wh, wl, wc = x[f"t{X}"], x[f"wh_{X}"], x[f"wl_{X}"], x[f"wc_{X}"]
        if not np.isfinite(t) or not (wh < x["onh"] and wl > x["onl"]):
            continue
        if x["onh"] - wc < wc - x["onl"]:
            out.append(row(t, 1, wl - TK, x, target=x["onh"]))
        else:
            out.append(row(t, -1, wh + TK, x, target=x["onl"]))
    return sig_df(out)


RULES = [
    ("O1", "London continuation into NY (London move >= 0.25 ATR -> with it at 09:30, stop beyond the London extreme, flat 15:55)",
     "Kathy Lien, Day Trading and Swing Trading the Currency Market (2008)", o1, {"k": 0.25}, [{"k": 0.15}, {"k": 0.35}]),
    ("O2", "Full gap and go (open outside the prior range, unfilled and still outside at 10:00 -> with the gap)",
     "Scott Andrews, Understanding Gaps (2008); Peter Reznicek / ShadowTrader gap rules", o2, {"X": 600}, [{"X": 585}, {"X": 630}]),
    ("O3", "Partial gap fill (open inside the prior range, gap >= 0.10 ATR -> fade to the prior close, 1:1)",
     "Reznicek / Andrews gap statistics", o3, {"k": 0.10}, [{"k": 0.05}, {"k": 0.20}]),
    ("O4", "Overnight -> intraday reversal (fade the overnight return at 09:30, stop beyond the ON extreme, flat 15:55)",
     "Branch & Ma 2012; Lou, Polk & Skouras 2019 JFE 'A tug of war'", o4, {"k": 0.0}, [{"k": 0.10}, {"k": 0.20}]),
    ("O5", "Opening drive vs fade after a large overnight move (gap >= 0.5 ATR; 10:00 close vs open decides, stop beyond the 30-min range)",
     "Dalton, Jones & Dalton, Mind Over Markets (open types)", o5, {"k": 0.50}, [{"k": 0.40}, {"k": 0.60}]),
    ("O6", "Oops! (open beyond the prior RTH extreme, stop entry back through it, stop beyond the day's extreme, exit at the close)",
     "Larry Williams, Long-Term Secrets to Short-Term Trading (1999)", o6, {"k": 0.0}, [{"k": 0.10}, {"k": 0.20}]),
    ("O7", "ON extreme as the NY target (10:00, neither ON extreme taken -> toward the nearer one, target = it)",
     "ShadowTrader / Andrews overnight-range statistics", o7, {"X": 600}, [{"X": 585}, {"X": 630}]),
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


def make(fn, g, sym, kw, b):
    return fn(g, sym, **kw, b=b) if fn is o6 else fn(g, sym, **kw)


def main():
    G = {s: frame(s) for s in ("NQ", "ES")}
    B = {s: H.load_bars(s, "5m") for s in ("NQ", "ES")}
    results = []
    for rid, name, src, fn, kw, nbs in RULES:
        sig = make(fn, G["NQ"], "NQ", kw, B["NQ"])
        tr = H.simulate(sig, "NQ")
        tr.to_csv(os.path.join(HERE, f"trades_{rid}_NQ.csv"), index=False)
        pdir = H.placebo(sig, "NQ", 200, "direction") if not QUICK else {"p": None}
        ptim = H.placebo(sig, "NQ", 200, "time") if not QUICK else {"p": None}
        dsr = H.deflated_sharpe(H.daily(tr), N_VARIANTS).get("dsr")
        neigh = []
        for k in nbs:
            trn = H.simulate(make(fn, G["NQ"], "NQ", k, B["NQ"]), "NQ")
            neigh.append({"params": k, "variants": 1, "periods": period_rows(trn, "NQ")})
        tr_es = H.simulate(make(fn, G["ES"], "ES", kw, B["ES"]), "ES")
        tr_es.to_csv(os.path.join(HERE, f"trades_{rid}_ES.csv"), index=False)
        es_rows = period_rows(tr_es, "ES")
        try:
            tr1 = H.simulate_1m(sig, "NQ")
            m1 = period_rows(tr1, "NQ", start_floor="2025-12-29")[1:]
        except Exception as e:  # noqa: BLE001
            m1 = [{"error": str(e)}]
        ev = evals(tr)
        corr = H.corr_with_current(H.daily(tr))
        ms = month_share(tr)
        prs = period_rows(tr, "NQ")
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
        allr = tr["r"].to_numpy() * RISK
        r = {"id": rid, "name": name, "source": src, "family": FAMILY,
             "data": "NQ 5m 2021-10..2026-12-17 (ES 5m from 2025-04-14; NQ 1m second look 2026 only)",
             "params": kw, "neighbours": neigh, "variants": 5, "periods": prs, "es": {"periods": es_rows, "trades": int(len(tr_es))},
             "nq_1m": m1, "placebo_p_side": pdir["p"], "placebo_p_time": ptim["p"], "dsr": dsr, "month_share_max": ms,
             "pf_2021_25": pf21, "pf_2026": pf26, "eval": ev.get("2026H1", {}), "eval_by_period": ev, "corr_live": corr,
             "all": {"trades": int(len(tr)), "net": round(float(allr.sum()), 0), "max_dd": round(dd(allr), 0),
                     "usd_month": round(float(allr.sum()) / months_between("2021-10-18", H.END), 0)},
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
        m1 = " / ".join(f"{p.get('net', 0):+,.0f}" for p in r["nq_1m"]) if "error" not in r["nq_1m"][0] else "n/a"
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
