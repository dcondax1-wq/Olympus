"""Event days lane (day-1220-quant-events): LIT / ATLAS on CPI / NFP / PPI / FOMC / earnings days, 4 bot variants, 4 event
strategies, eval add-on test. Paper research only (reads replays, never touches engine / live files).

    python -X utf8 tools/quant/events_study.py            -> research/quant/events/results.json + RESULT.md tables
    python -X utf8 tools/quant/events_study.py --quick    (no placebo; for a fast look)

Pre-registered in research/quant/events/PREREG.md (committed before this ran).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402
import event_calendar as EC  # noqa: E402

OUT = os.path.join(ROOT, "research", "quant", "events")
RISK = 250.0                      # $ per R for the like-for-like tables
PERIODS = [("2021-10..2025-12", "2021-10-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"),
           ("2026 Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec17", "2026-10-17", "2026-12-17")]
REL = {"cpi": 510, "nfp": 510, "ppi": 510, "fomc": 840}
N_VARIANTS = 12                   # every run in this lane (8 bot variant runs + 4 strategies)


# ------------------------------------------------------------------------------------------------ inputs
def calendar():
    cal = EC.load(use_only=True)
    ev = cal[cal["kind"] != "earn"]
    kinds = {}
    for d, k in zip(ev["date"], ev["kind"]):
        kinds.setdefault(d, set()).add(k)
    earn = set(cal.loc[cal["kind"] == "earn", "date"])
    return kinds, earn


def _stored(name):
    d = json.load(open(os.path.join(ROOT, "research", "runs", name + ".json"), encoding="utf-8"))
    df = pd.DataFrame([dict(zip(d["trade_cols"], t)) for t in d["trades"]])
    return df[["day", "entry_t", "r", "pnl"]].rename(columns={"pnl": "own_usd"})


def bot_trades(bot):
    """bot 'lit' | 'atlas': stored live-loop replay + fresh refresh rows after the stored end. Columns day, entry_t, mod, r, own_usd."""
    base = _stored("lit_live" if bot == "lit" else "atlas_base")
    f = json.load(open(os.path.join(OUT, "replays", f"{bot}_fresh.json"), encoding="utf-8"))
    end = f["stored_end"]
    rows = [{"day": t["day"], "entry_t": t["entry_t"], "r": t["r"], "own_usd": t.get("pnl", t.get("usd"))} for t in f["trades"]]
    df = pd.concat([base[base["day"] <= end], pd.DataFrame(rows)], ignore_index=True)
    df = df.sort_values("entry_t").reset_index(drop=True)
    et = pd.to_datetime(df["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    df["mod"] = et.dt.hour * 60 + et.dt.minute
    df["usd"] = df["r"] * RISK
    return df


def period_of(day):
    for n, a, z in PERIODS:
        if a <= day <= z:
            return n
    return None


def tag(df, kinds, earn):
    df = df.copy()
    df["period"] = df["day"].map(period_of)
    df["kinds"] = df["day"].map(lambda d: kinds.get(d, set()))
    df["event"] = df["kinds"].map(bool)
    df["earn"] = df["day"].isin(earn)
    return df[df["period"].notna()]


# ------------------------------------------------------------------------------------------------ part 1
def row(x):
    if not len(x):
        return {"n": 0}
    r = x["r"].to_numpy(float)
    return {"n": int(len(x)), "win": round(100 * float((r > 0).mean())), "avg_r": round(float(r.mean()), 2),
            "usd_tr": round(float(r.mean()) * RISK), "own_usd_tr": round(float(x["own_usd"].mean())), "net": round(float(r.sum()) * RISK)}


def event_table(df):
    out = {}
    for p, *_ in PERIODS:
        x = df[df["period"] == p]
        out[p] = {k: row(x[x["kinds"].map(lambda s, k=k: k in s)]) for k in ("cpi", "nfp", "ppi", "fomc")}
        out[p]["any event"] = row(x[x["event"]])
        out[p]["earnings day"] = row(x[x["earn"]])
        out[p]["normal day"] = row(x[~x["event"] & ~x["earn"]])
        out[p]["all"] = row(x)
    return out


def variant(df, v):
    """Return the filtered / resized trade list for V1..V4 (live = unchanged)."""
    d = df.copy()
    if v == "live":
        return d
    if v == "V1":
        return d[~d["event"]]
    if v == "V3":
        d.loc[d["event"], ["r", "usd", "own_usd"]] *= 0.5
        return d
    rel = d["kinds"].map(lambda s: [REL[k] for k in s])
    if v == "V2":
        bad = [any(abs(m - t) <= 15 for t in rs) for m, rs in zip(d["mod"], rel)]
    else:   # V4: on E, entries before the first release bar has closed are dropped
        bad = [bool(rs) and m < min(rs) + 5 for m, rs in zip(d["mod"], rel)]
    return d[~np.array(bad, bool)]


def months(p):
    _, a, z = next(x for x in PERIODS if x[0] == p)
    return ((pd.Timestamp(z) - max(pd.Timestamp(a), pd.Timestamp("2021-10-18"))).days + 1) / 30.44


def vstats(d):
    out = {}
    for p, *_ in PERIODS:
        x = d[d["period"] == p]["usd"].to_numpy(float)
        eq = np.cumsum(x)
        dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()) if len(x) else 0.0
        out[p] = {"n": int(len(x)), "pm": round(float(x.sum()) / months(p)), "net": round(float(x.sum())), "pf": round(H._pf(x), 2) if len(x) else None,
                  "dd": round(dd)}
    return out


# ------------------------------------------------------------------------------------------------ eval (Builder 50K)
def eval_sim(trades: pd.DataFrame, period: str, target=3000.0, max_loss=2000.0, soft=1000.0, room_f=0.4, cap=800.0, lock=100.0, stuck=100.0):
    """Rolling start on every trading day of the period; trades = rows with day, entry_t, r (R incl. costs). Returns pass %,
    median trading days to pass. Fail = EOD floor breached or room under $100 (stuck). An eval still open at the data end is
    not counted. Paths run on past the period end (to 2026-12-17)."""
    _, a, z = next(x for x in PERIODS if x[0] == period)
    b = H.load_bars("NQ", "5m")
    days = sorted({d.strftime("%Y-%m-%d") for d in set(b["day"])})
    days = [d for d in days if max(a, "2021-10-18") <= d <= "2026-12-17"]
    starts = [d for d in days if d <= z]
    by_day = {k: g["r"].to_numpy(float) for k, g in trades.sort_values("entry_t").groupby("day")}
    res = []
    for s in starts:
        if s < a:
            continue
        bal, hi, floor, outcome, n = 0.0, 0.0, -max_loss, None, 0
        for d in days[days.index(s):]:
            n += 1
            day_pl = 0.0
            if bal - floor < stuck:      # the bot stops trading under $100 of room: the eval is dead (counted as a fail)
                outcome = "fail"
                break
            for r in by_day.get(d, ()):
                if day_pl <= -soft:
                    break
                room = bal - floor
                risk = min(room_f * room, cap, soft + day_pl)
                if risk < 25:
                    break
                bal += r * risk
                day_pl += r * risk
                if bal <= floor:
                    outcome = "fail"
                    break
            if outcome:
                break
            if bal >= target:
                outcome = "pass"
                break
            hi = max(hi, bal)
            floor = min(max(floor, hi - max_loss), lock)
        if outcome:
            res.append((outcome, n))
    if not res:
        return {"starts": 0}
    p = [n for o, n in res if o == "pass"]
    return {"starts": len(res), "pass": round(100 * len(p) / len(res), 1), "med_days": int(np.median(p)) if p else None}


# ------------------------------------------------------------------------------------------------ part 2 strategies
def atr_table():
    g = H.day_table("NQ")
    tr = pd.concat([g["h"] - g["l"], (g["h"] - g["pc"]).abs(), (g["l"] - g["pc"]).abs()], axis=1).max(axis=1)
    g["atr"] = tr.rolling(14).mean().shift(1)
    return g


def bar_at(b, day, mod):
    x = b[(b["day"] == day) & (b["mod"] == mod)]
    return x.iloc[0] if len(x) else None


def signals(name, kinds, earn):
    b = H.load_bars("NQ", "5m")
    g = atr_table()
    bd = {d: x for d, x in b.groupby("day")}
    rows = []
    if name == "S4":
        days = sorted(earn)
    else:
        want = {"S1": {"cpi", "nfp", "ppi"}, "S2": {"cpi", "nfp", "ppi", "fomc"}, "S3": {"cpi", "nfp"}}[name]
        days = sorted(d for d, k in kinds.items() if k & want)
    for ds in days:
        D = pd.Timestamp(ds)
        if D not in bd or D not in g.index or not np.isfinite(g.at[D, "atr"]):
            continue
        x, atr = bd[D], float(g.at[D, "atr"])
        m = x.set_index("mod")
        m = m[~m.index.duplicated()]
        t0 = lambda mod: int(m.at[mod, "t"]) if mod in m.index else None
        if name == "S1":
            if 715 not in m.index or 505 not in m.index:
                continue
            mv = m.at[715, "close"] - m.at[505, "close"]
            if abs(mv) >= 0.5 * atr:
                rows.append({"time": t0(715) + 300, "side": int(np.sign(mv)), "stop_pts": 0.35 * atr, "day": ds})
        elif name == "S2":
            pc = g.at[D, "pc"]
            if 595 not in m.index or 930 not in m.index or not np.isfinite(pc):
                continue
            r = m.at[595, "close"] - pc
            if r != 0:
                rows.append({"time": t0(930), "side": int(np.sign(r)), "stop_pts": 0.25 * atr, "day": ds})
        elif name == "S3":
            on = x[(x["mod"] >= 1080) | (x["mod"] <= 505)]
            if 565 not in m.index or not len(on):
                continue
            hi, lo, c = on["high"].max(), on["low"].min(), m.at[565, "close"]
            side, lvl = (1, hi) if c > hi else ((-1, lo) if c < lo else (0, None))
            if side:
                stop = lvl - side * H.TICK
                if abs(c - stop) <= atr:
                    rows.append({"time": t0(565) + 300, "side": side, "stop": stop, "rr": 2.0, "day": ds})
        elif name == "S4":
            if 595 not in m.index or 570 not in m.index:
                continue
            d0 = m.at[595, "close"] - m.at[570, "open"]
            if abs(d0) >= 0.15 * atr:
                rows.append({"time": t0(595) + 300, "side": int(np.sign(d0)), "stop_pts": 0.6 * atr, "day": ds})
    sig = pd.DataFrame(rows)
    if len(sig) and "rr" in sig:   # 2R target from the signal-time price (the next bar's open is the fill)
        T, O, *_ = H.arrays("NQ")
        i = np.searchsorted(T, sig["time"].to_numpy(np.int64))
        ref = O[np.clip(i, 0, len(O) - 1)]
        sig["target"] = ref + sig["side"] * 2.0 * np.abs(ref - sig["stop"])
        sig = sig.drop(columns=["rr"])
    return sig


def strat_run(name, kinds, earn, placebo=True):
    sig = signals(name, kinds, earn)
    if not len(sig):
        return {"n": 0}, None
    s = sig.drop(columns=["day"])
    tr = H.simulate(s, "NQ", eod_mod=955, one_at_a_time=True)
    st = H.stats(tr, periods=[(n, a, z) for n, a, z in PERIODS])
    res = {"table": json.loads(st.reset_index().to_json(orient="records")), "survivor_periods": bool(st.attrs["survivor_periods"])}
    res["by_year"] = st.attrs["by_year"]
    res["dsr"] = H.deflated_sharpe(H.daily(tr), N_VARIANTS)
    if placebo:
        res["p_dir"] = H.placebo(s, "NQ", 200, "direction", sim_kw={"eod_mod": 955, "one_at_a_time": True})["p"]
        res["p_time"] = H.placebo(s, "NQ", 200, "time", sim_kw={"eod_mod": 955, "one_at_a_time": True})["p"]
    res["survivor"] = bool(res["survivor_periods"] and res.get("p_dir", 1) < 0.05 and res.get("p_time", 1) < 0.05
                           and res["dsr"].get("dsr", 0) >= 0.95)
    tr["R"] = tr["usd"] / (tr["risk_pts"] * H.PV["NQ"]).clip(lower=1e-9)
    tr["day"] = tr["day"].dt.strftime("%Y-%m-%d")
    return res, tr


# ------------------------------------------------------------------------------------------------ main
def main(quick=False):
    kinds, earn = calendar()
    bots = {b: tag(bot_trades(b), kinds, earn) for b in ("lit", "atlas")}
    R = {"built": pd.Timestamp.now(tz=H.ET).strftime("%Y-%m-%d %H:%M ET"), "risk_usd_per_R": RISK, "periods": PERIODS,
         "event_days": {k: sum(1 for v in kinds.values() if k in v) for k in ("cpi", "nfp", "ppi", "fomc")},
         "earn_days": len(earn)}
    R["event_table"] = {b: event_table(df) for b, df in bots.items()}
    R["variants"] = {b: {v: vstats(variant(df, v)) for v in ("live", "V1", "V2", "V3", "V4")} for b, df in bots.items()}
    R["variants_cut"] = {b: {v: int(len(df) - len(variant(df, v))) for v in ("V1", "V2", "V4")} for b, df in bots.items()}
    # eval: LIT + ATLAS on one Builder 50K, live vs each variant applied to both
    both = lambda v: pd.concat([variant(bots["lit"], v), variant(bots["atlas"], v)])[["day", "entry_t", "r"]]
    R["eval_bots"] = {v: {p: eval_sim(both(v), p) for p, *_ in PERIODS} for v in ("live", "V1", "V2", "V3", "V4")}
    R["eval_single"] = {b: {v: {p: eval_sim(variant(df, v)[["day", "entry_t", "r"]], p) for p, *_ in PERIODS}
                            for v in ("live", "V1", "V3")} for b, df in bots.items()}
    R["strategies"], R["eval_addon"] = {}, {}
    base = both("live")
    for s in ("S1", "S2", "S3", "S4"):
        res, tr = strat_run(s, kinds, earn, placebo=not quick)
        R["strategies"][s] = res
        if tr is not None:
            add = pd.concat([base, tr[["day", "entry_t"]].assign(r=tr["R"].to_numpy())])
            R["eval_addon"][s] = {p: eval_sim(add, p) for p, *_ in PERIODS}
            tr[["day", "entry_t", "side", "entry", "exit", "reason", "usd", "R"]].to_csv(os.path.join(OUT, f"trades_{s}.csv"), index=False)
    R["eval_addon"]["none (LIT+ATLAS)"] = R["eval_bots"]["live"]
    json.dump(R, open(os.path.join(OUT, "results.json"), "w"), indent=1, default=str)
    open(os.path.join(OUT, "tables.md"), "w", encoding="utf-8").write(render(json.loads(json.dumps(R, default=str))))
    return R


# ------------------------------------------------------------------------------------------------ tables for RESULT.md
def render(R) -> str:
    P = [p for p, *_ in R["periods"]]
    short = {P[0]: "2021-25", P[1]: "26 Jan-Jun", P[2]: "26 Jul-Oct16", P[3]: "FRESH Oct17-Dec17"}
    L = []
    for b, name in (("lit", "LIT (Zlarior)"), ("atlas", "ATLAS")):
        L += [f"### {name} on event days ($ = R x $250 a trade, costs in)", "",
              "| day type | " + " | ".join(short[p] for p in P) + " |", "|---|" + "---|" * len(P)]
        for k, lab in (("cpi", "CPI"), ("nfp", "Jobs (NFP)"), ("ppi", "PPI"), ("fomc", "FOMC decision"), ("any event", "Any of these"),
                       ("earnings day", "Megacap earnings day"), ("normal day", "Normal day"), ("all", "All")):
            cells = []
            for p in P:
                x = R["event_table"][b][p][k]
                cells.append("-" if not x["n"] else f"{x['n']} tr, {x['win']}% win, {x['avg_r']:+.2f}R, ${x['usd_tr']:+,}/tr")
            L.append(f"| {lab} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["### Bot variants ($/month at $250 a trade; PF; max DD $) and LIT + ATLAS on one Builder 50K eval (pass %, median days)", "",
          "| bot | variant | trades cut | " + " | ".join(short[p] for p in P) + " |", "|---|---|---|" + "---|" * len(P)]
    for b in ("lit", "atlas"):
        for v in ("live", "V1", "V2", "V3", "V4"):
            cut = R["variants_cut"][b].get(v, "-")
            cells = []
            for p in P:
                x = R["variants"][b][v][p]
                cells.append("-" if not x["n"] else f"${x['pm']:+,}/mo, PF {x['pf']}, DD ${x['dd']:,}")
            L.append(f"| {b.upper()} | {v} | {cut} | " + " | ".join(cells) + " |")
    for v in ("live", "V1", "V2", "V3", "V4"):
        cells = []
        for p in P:
            e = R["eval_bots"][v][p]
            cells.append("-" if not e.get("starts") else f"{e['pass']}% pass, {e['med_days']} d ({e['starts']} starts)")
        L.append(f"| LIT+ATLAS 50K eval | {v} | | " + " | ".join(cells) + " |")
    L += ["", "### Event strategies (1 MNQ, costs in; PF / net $ / trades)", "",
          "| strategy | " + " | ".join(short[p] for p in P) + " | trades/wk | placebo p dir / time | DSR (n=12) | survivor |",
          "|---|" + "---|" * len(P) + "---|---|---|---|"]
    names = {"S1": "S1 afternoon continuation (CPI/NFP/PPI)", "S2": "S2 intraday momentum last 25 min (all events)",
             "S3": "S3 overnight-range break holds (CPI/NFP)", "S4": "S4 earnings-day opening drive"}
    for s, res in R["strategies"].items():
        if not res.get("table"):
            continue
        t = {r["period"]: r for r in res["table"]}
        cells = ["-" if not t[p]["trades"] else f"PF {t[p]['PF']}, ${t[p]['net$']:+,.0f} ({t[p]['trades']})" for p in P]
        L.append(f"| {names[s]} | " + " | ".join(cells) + f" | {t['ALL']['tr_wk']} | {res.get('p_dir', '-')} / {res.get('p_time', '-')} | "
                 f"{res['dsr'].get('dsr')} | {'YES' if res['survivor'] else 'no'} |")
    L += ["", "### Add-on test: LIT + ATLAS + the strategy on one Builder 50K eval (pass %, median trading days)", "",
          "| book | " + " | ".join(short[p] for p in P) + " |", "|---|" + "---|" * len(P)]
    for s, ps in R["eval_addon"].items():
        L.append(f"| {s} | " + " | ".join("-" if not ps[p].get("starts") else f"{ps[p]['pass']}%, {ps[p]['med_days']} d" for p in P) + " |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    R = main(quick="--quick" in sys.argv)
    print(json.dumps({k: R[k] for k in ("event_days", "earn_days", "variants_cut")}, indent=1))
