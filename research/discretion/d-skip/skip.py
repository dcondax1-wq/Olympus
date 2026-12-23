"""d-skip: 16 pre-registered sit-out rules (PREREG.md, commit 9e895352) on LIT + ATLAS replays + the near-miss book.
Read-only: filters stored trade lists, never re-runs or edits the engine.  python -X utf8 research/discretion/d-skip/skip.py"""
import json, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402
import events_study as ES  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
RISK = 250.0
PER = [("P0 2021-25", "2021-10-18", "2025-12-31"), ("P1 2026 Jan-Jun", "2026-01-01", "2026-06-30"),
       ("P2 Jul1-Oct16", "2026-07-01", "2026-10-16"), ("P3 FRESH Oct17-Dec18", "2026-10-17", "2026-12-18")]
RULES = [f"R{i}" for i in range(1, 17)]
NAMES = {"R1": "inside day", "R2": "narrow overnight", "R3": "chop ADX<20", "R4": "0-60 min after release",
         "R5": "into 10:00/14:00", "R6": "holiday-thin week", "R7": "VIX spike", "R8": "stop after 2 losses",
         "R9": "stop after +3R win", "R10": "NQ/ES disagree", "R11": "Friday PM", "R12": "lunch 11:30-13:30",
         "R13": "range-day forecast", "R14": "first 15 min", "R15": "3 red days cool-off", "R16": "big gap"}


# ------------------------------------------------------------------ trades
def _stored(name):
    d = json.load(open(os.path.join(ROOT, "research", "runs", name + ".json"), encoding="utf-8"))
    df = pd.DataFrame([dict(zip(d["trade_cols"], t)) for t in d["trades"]])
    return df[["day", "entry_t", "exit_t", "dir", "r"]]


def bot(name):
    base = _stored("lit_live" if name == "lit" else "atlas_base")
    f = json.load(open(os.path.join(ROOT, "research", "quant", "events", "replays", f"{name}_fresh.json"), encoding="utf-8"))
    rows = []
    for t in f["trades"]:
        d = t.get("dir", {"LONG": 1, "SHORT": -1}.get(t.get("side")))
        rows.append({"day": t["day"], "entry_t": t["entry_t"], "exit_t": t.get("exit_t", np.nan), "dir": d, "r": t["r"]})
    df = pd.concat([base[base["day"] <= f["stored_end"]], pd.DataFrame(rows)], ignore_index=True)
    return df.sort_values("entry_t").reset_index(drop=True)


def book():
    b = pd.read_csv(os.path.join(ROOT, "research", "foundry", "s-book", "book_trades.csv"))
    b["r"] = b["usd"] / RISK
    b["dir"] = 0
    return b[["day", "entry_t", "exit_t", "dir", "r"]].sort_values("entry_t").reset_index(drop=True)


# ------------------------------------------------------------------ context
def daily(sym):
    b = H.load_bars(sym, "5m")
    b["d"] = b["day"].dt.strftime("%Y-%m-%d")
    r = b[b.rth]
    g = r.groupby("d")
    D = pd.DataFrame({"o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last(), "n": g.size()})
    fh = r[r["mod"] < 630].groupby("d")
    D["fh"] = fh["high"].max() - fh["low"].min()
    on = b[(~b.rth) & ((b["mod"] >= 1080) | (b["mod"] < 570))].groupby("d")
    D["on"] = (on["high"].max() - on["low"].min()).reindex(D.index)
    D["rng"] = D["h"] - D["l"]
    D["adr20"] = D["rng"].shift(1).rolling(20).mean()
    D["ph"], D["pl"], D["pc"] = D["h"].shift(1), D["l"].shift(1), D["c"].shift(1)
    D["inside_prev"] = ((D["ph"] < D["h"].shift(2)) & (D["pl"] > D["l"].shift(2)))
    # Wilder ADX14 on RTH day bars, value known before the session = shift(1)
    up, dn = D["h"].diff(), -D["l"].diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum(D["h"] - D["l"], np.maximum((D["h"] - D["c"].shift(1)).abs(), (D["l"] - D["c"].shift(1)).abs()))
    a = 1 / 14
    atr = pd.Series(tr, index=D.index).ewm(alpha=a, adjust=False).mean()
    pdi = 100 * pd.Series(pdm, index=D.index).ewm(alpha=a, adjust=False).mean() / atr
    mdi = 100 * pd.Series(mdm, index=D.index).ewm(alpha=a, adjust=False).mean() / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    D["adx_prev"] = dx.ewm(alpha=a, adjust=False).mean().shift(1)
    sess_open = b.groupby("d")["open"].first()
    return D, b, sess_open


def holiday_days(D):
    have = set(D.index[D["n"] >= 1])
    half = set(D.index[(D["n"] >= 1) & (D["n"] < 70)])
    allwd = pd.bdate_range(D.index.min(), D.index.max())
    hol = {d.strftime("%Y-%m-%d") for d in allwd if d.strftime("%Y-%m-%d") not in have}
    bad_weeks = {pd.Timestamp(d).to_period("W-SUN") for d in hol | half}
    return bad_weeks


def vix_flags():
    v = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv"))
    v["date"] = pd.to_datetime(v["date"])
    v = v.set_index("date")["close"]
    spike = (v >= 1.20 * v.shift(1).rolling(20).mean()) | (v >= 1.15 * v.shift(1))
    return spike  # flag on date X = published after X close -> applies to the NEXT session


def chg_at(bars, sess_open, day, t):
    """session change of the last 5m bar CLOSED before t (bar start + 300 <= t) vs the 18:00 open; None if unknown."""
    tt = bars["t"].to_numpy()
    i = np.searchsorted(tt, t - 300, side="right") - 1
    if i < 0 or bars["d"].iat[i] != day or day not in sess_open.index:
        return None
    return float(bars["close"].iat[i] - sess_open[day])


# ------------------------------------------------------------------ rules
def flags(T, ctx, use_es=True):
    D, nb, nso, eb, eso, weeks, spike, kinds = ctx
    et = pd.to_datetime(T["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    T = T.copy()
    T["mod"] = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    T["edate"] = et.dt.strftime("%Y-%m-%d").to_numpy()
    T["wd"] = et.dt.weekday.to_numpy()
    vix_dates = spike.index
    F = {r: np.zeros(len(T), bool) for r in RULES}
    for i, x in enumerate(T.itertuples()):
        d = x.day
        row = D.loc[d] if d in D.index else None
        rth_known = x.edate == d and 570 <= x.mod < 960
        if row is not None:
            F["R1"][i] = bool(row["inside_prev"])
            adr = row["adr20"]
            if rth_known and adr == adr:
                F["R2"][i] = bool(row["on"] / adr < 0.35) if row["on"] == row["on"] else False
                F["R16"][i] = abs(row["o"] - row["pc"]) > 0.5 * adr
                if x.mod >= 630:
                    F["R13"][i] = (row["pl"] <= row["o"] <= row["ph"]) and row["fh"] < 0.35 * adr
            F["R3"][i] = bool(row["adx_prev"] < 20) if row["adx_prev"] == row["adx_prev"] else False
        if x.edate == d:
            for k in kinds.get(d, ()):
                rel = ES.REL[k]
                if rel <= x.mod < rel + 60:
                    F["R4"][i] = True
        F["R5"][i] = (585 <= x.mod <= 599 or 825 <= x.mod <= 839) and x.edate == d
        F["R6"][i] = pd.Timestamp(d).to_period("W-SUN") in weeks or (d[5:] >= "12-20" or d[5:] <= "01-03")
        k = vix_dates.searchsorted(pd.Timestamp(d)) - 1
        F["R7"][i] = bool(spike.iloc[k]) if k >= 0 else False
        if use_es and x.dir is not None:
            a, b2 = chg_at(nb, nso, d, x.entry_t), chg_at(eb, eso, d, x.entry_t)
            F["R10"][i] = a is not None and b2 is not None and a * b2 < 0
        F["R11"][i] = x.wd == 4 and x.mod >= 720 and x.edate == d
        F["R12"][i] = 690 <= x.mod < 810 and x.edate == d
        F["R14"][i] = 570 <= x.mod < 585 and x.edate == d
    return T, F


def apply(T, F, rule):
    """keep mask. Stateful rules (R8, R9, R15) run on the TAKEN stream."""
    n = len(T)
    if rule == "live":
        return np.ones(n, bool)
    if rule not in ("R8", "R9", "R15"):
        return ~F[rule]
    keep = np.ones(n, bool)
    if rule in ("R8", "R9"):
        for d, idx in T.groupby("day").groups.items():
            taken = []
            for i in sorted(idx, key=lambda j: T.at[j, "entry_t"]):
                t0 = T.at[i, "entry_t"]
                closed = [j for j in taken if T.at[j, "exit_t"] == T.at[j, "exit_t"] and T.at[j, "exit_t"] <= t0]
                closed.sort(key=lambda j: T.at[j, "exit_t"])
                rs = [T.at[j, "r"] for j in closed]
                stop = (rule == "R8" and len(rs) >= 2 and rs[-1] < -0.05 and rs[-2] < -0.05) or (rule == "R9" and any(r >= 3 for r in rs))
                if stop:
                    keep[i] = False
                else:
                    taken.append(i)
        return keep
    # R15: three consecutive red trading days (with trades taken) -> sit out the next session, then the count restarts
    reds, sit = 0, False
    for d in sorted(T["day"].unique()):
        idx = T.index[T["day"] == d]
        if sit:
            keep[idx] = False
            sit, reds = False, 0
            continue
        s = T.loc[idx, "r"].sum()
        reds = reds + 1 if s < 0 else 0
        if reds >= 3:
            sit = True
    return keep


# ------------------------------------------------------------------ stats
def per_of(day):
    for n, a, z in PER:
        if a <= day <= z:
            return n
    return None


def pstats(T, keep, a, z):
    m = (T["day"] >= a) & (T["day"] <= z)
    x = T.loc[m & keep, "r"].to_numpy(float) * RISK
    sk = T.loc[m & ~keep, "r"].to_numpy(float) * RISK
    eq = np.cumsum(x)
    dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()) if len(x) else 0.0
    days = (pd.Timestamp(z) - pd.Timestamp(a)).days + 1
    gp, gl = x[x > 0].sum(), -x[x < 0].sum()
    return {"n": int(len(x)), "wk": round(len(x) / days * 7, 2), "pf": round(gp / gl, 2) if gl else None, "net": round(float(x.sum())),
            "pm": round(float(x.sum()) / (days / 30.44)), "dd": round(dd), "saved": round(float(-sk[sk < 0].sum())),
            "missed": round(float(sk[sk > 0].sum())), "skipped": int(len(sk))}


def evals(T, keep):
    t = T.loc[keep, ["day", "entry_t", "r"]]
    out = {}
    for p in ("2026 Jan-Jun", "2026 Jul1-Oct16"):
        e = ES.eval_sim(t, p)
        out[p] = [e.get("pass"), e.get("med_days")]
    return out


def main():
    D, nb, nso = daily("NQ")
    _, eb, eso = daily("ES")
    kinds, _ = ES.calendar()
    ctx = (D, nb, nso, eb, eso, holiday_days(D), vix_flags(), kinds)
    R = {}
    for name, T0, use_es in (("LIT", bot("lit"), True), ("ATLAS", bot("atlas"), True), ("BOOK", book(), False)):
        T0 = T0[T0["day"] >= "2021-10-18"].reset_index(drop=True)
        T, F = flags(T0, ctx, use_es)
        res = {}
        for rule in ["live"] + RULES:
            if name == "BOOK" and rule == "R10":
                continue
            keep = apply(T, F, rule)
            r = {p: pstats(T, keep, a, z) for p, a, z in PER}
            a, z = "2026-07-01", "2026-12-18"
            r["H2 Jul1-Dec18"] = pstats(T, keep, a, z)
            if name != "BOOK":
                r["eval"] = evals(T, keep)
            if name == "LIT":
                s = (T["day"] >= "2026-10-26") & (T["day"] <= "2026-12-18")
                r["streak_skipped"] = int((s & ~keep).sum())
                r["streak_n"] = int(s.sum())
            res[rule] = r
        L = res["live"]
        for rule in RULES:
            if rule not in res:
                continue
            r = res[rule]
            if name == "LIT":
                r["pass"] = r["P1 2026 Jan-Jun"]["net"] > L["P1 2026 Jan-Jun"]["net"] and r["P2 Jul1-Oct16"]["net"] > L["P2 Jul1-Oct16"]["net"]
            else:
                r["pass"] = (r["P1 2026 Jan-Jun"]["net"] > L["P1 2026 Jan-Jun"]["net"] and r["H2 Jul1-Dec18"]["net"] > L["H2 Jul1-Dec18"]["net"]
                             and r["P0 2021-25"]["net"] > L["P0 2021-25"]["net"])
                if name == "ATLAS" and rule == "R10":
                    r["pass"] = False
                    r["note"] = "no ES before 2025-04-14: 2021-25 test incomplete, cannot pass"
        R[name] = res
        print(name, "done", {k: v.get("pass") for k, v in res.items() if k != "live"})
    json.dump(R, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    open(os.path.join(OUT, "tables.md"), "w", encoding="utf-8").write(render(R))


def render(R):
    L = ["# d-skip tables (generated by skip.py; $ at $250 a trade = 1R, costs in)", ""]
    for name, res in R.items():
        L += [f"## {name}", ""]
        cols = ["P0 2021-25", "P1 2026 Jan-Jun", "P2 Jul1-Oct16", "P3 FRESH Oct17-Dec18"] if name != "ATLAS" else ["P0 2021-25", "P1 2026 Jan-Jun", "H2 Jul1-Dec18"]
        L.append("| rule | " + " | ".join(f"{c}: net $ (PF, /wk, DD) saved/missed" for c in cols) + (" | 50K pass % H1 / Jul-Oct (days) | streak skipped |" if name != "BOOK" else "|") + " pass |")
        L.append("|---" * (len(cols) + (4 if name != "BOOK" else 2)) + "|")
        for rule, r in res.items():
            cells = [f"{r[c]['net']:+,} ({r[c]['pf']}, {r[c]['wk']}, {r[c]['dd']:,}) {r[c]['saved']:,}/{r[c]['missed']:,}" for c in cols]
            ex = ""
            if name != "BOOK":
                e = r["eval"]
                ex = f" | {e['2026 Jan-Jun'][0]} / {e['2026 Jul1-Oct16'][0]} ({e['2026 Jan-Jun'][1]} / {e['2026 Jul1-Oct16'][1]})"
                ex += f" | {r.get('streak_skipped', '-')}"
            lab = "live" if rule == "live" else f"{rule} {NAMES[rule]}"
            p = "" if rule == "live" else ("**PASS**" if r["pass"] else "no")
            L.append(f"| {lab} | " + " | ".join(cells) + ex + f" | {p} |")
        L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    main()
