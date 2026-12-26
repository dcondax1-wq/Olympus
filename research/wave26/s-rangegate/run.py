"""s-rangegate (PREREG.md): trade the day only if a round trip at real fills costs at most 1% of the 20-day average range. -> results.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "s-truth"))
import numpy as np, pandas as pd
import lib as L

T = json.load(open(os.path.join(os.environ["ATL_TMP"], "rg.json")))
PER = {"2021-10..2023": ("2021-10-18", "2023-12-31"), "2024-25": ("2024-01-01", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Dec": ("2026-07-01", L.END),
       "2021-25": ("2021-10-18", "2025-12-31"), "all": ("2021-10-18", L.END)}
HALF = {f"{y} {'Jan-Jun' if h else 'Jul-Dec'}": (f"{y}-{'01-01' if h else '07-01'}", f"{y}-{'06-30' if h else '12-31'}") for y in range(2021, 2027) for h in (1, 0) if not (y == 2021 and h)}
MK = {"NQ": (2.0, {"C1": (1, 1), "CM": (8, 1)}), "ES": (5.0, {"C1": (1, 1), "CM": (2, 1)})}
COST_PTS = {"NQ": 9 * .25 + .95, "ES": 3 * .25 + .38}


def ranges(sym):
    d = pd.read_csv(os.path.join(L.ROOT, "data", f"{sym}_5m.csv"))
    d = d[~((d.high == d.low) & (d.volume <= 0))].drop_duplicates("time").sort_values("time")
    day = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d").to_numpy()
    rolls = json.load(open(os.path.join(L.ROOT, "data", f"{sym}_rolls.json")))["rolls"]
    g = d.groupby(day)
    r = (g.high.max() - g.low.min())[g.size() > 100]
    t = g.time.last()[r.index].to_numpy()
    off = np.array([sum(x["gap"] for x in rolls if x["switch_t"] > s) for s in t]) if "gap" in rolls[0] else np.zeros(len(t))
    return r, pd.Series(g.close.last()[r.index].to_numpy() - off, index=r.index)


def frame(name):
    sym = "ES" if name.endswith("ES") else "NQ"
    pv, C = MK[sym]
    f = pd.DataFrame([u for u in T[name] if "2021-10-18" <= u["day"] <= L.END])
    q = np.clip(np.floor(250 / (f.risk * pv)), 1, 20)
    lim = f.ex == "TARGET"
    for c, (a, z) in C.items():
        one = (f.pts - (a - 1) * .25 - np.where(lim, 0, (z - 1) * .25)) * pv - 1.9
        f[c], f["R_" + c] = one * q, one / (f.risk * pv)
    f["gross"] = (f.pts + .25 * (1 + ~lim)) / f.risk
    return f, sym


def cell(f, a, z, c="CM"):
    x = f[(f.day >= a) & (f.day <= z)]
    v = x[c].to_numpy()
    if not len(v):
        return {"n": 0, "net": 0, "mo": 0}
    s = np.r_[0, np.cumsum(v)]
    l = -v[v < 0].sum()
    return {"n": len(v), "net": round(float(v.sum())), "mo": round(float(v.sum()) / L.months(a, z)), "avg_R": round(float(x["R_" + c].mean()), 3), "pf": round(float(v[v > 0].sum() / l), 2) if l else None,
            "dd": round(float((np.maximum.accumulate(s) - s).max())), "gross_R": round(float(x.gross.mean()), 3)}


def main():
    out = {"cost_points": COST_PTS, "cut": {}, "s": {}}
    RG = {s: ranges(s) for s in MK}
    for name in T:
        f, sym = frame(name)
        r, px = RG[sym]
        E = r.rolling(20).mean().shift(1)
        cut = COST_PTS[sym] / .01
        out["cut"][sym] = round(cut)
        o = out["s"][name] = {}
        f["E"] = f.day.map(E)
        f = f.dropna(subset="E").reset_index(drop=True)
        k = f.E >= cut
        o["table"] = {p: {t: {c: cell(x, a, z, c) for c in ("C1", "CM")} for t, x in (("everything", f), ("kept", f[k]), ("skipped", f[~k]))} for p, (a, z) in PER.items()}
        o["halves"] = {p: {t: cell(x, a, z) for t, x in (("kept", f[k]), ("skipped", f[~k]))} for p, (a, z) in HALF.items()}
        o["days_kept_pct"] = {p: round(100 * float((E.dropna()[a:z] >= cut).mean())) for p, (a, z) in PER.items() if len(E.dropna()[a:z])}
        # luck line: E shifted round the calendar
        e = E.dropna()
        pos = f.day.map({d: i for i, d in enumerate(e.index)})
        ev = e.to_numpy()
        for p in ("2021-25", "all"):
            a, z = PER[p]
            use = ((f.day >= a) & (f.day <= z) & pos.notna()).to_numpy()
            idx = np.flatnonzero((e.index >= a) & (e.index <= z))
            if not len(idx) or use.sum() < 30:
                continue
            w, R, i = ev[idx], f.R_CM.to_numpy()[use], pos[use].astype(int).to_numpy() - idx[0]
            def d(s):
                m = np.roll(w, s)[i] >= cut
                return R[m].mean() - R[~m].mean() if 0 < m.sum() < len(m) else np.nan
            real, null = d(0), np.array([d(s) for s in range(60, len(w) - 60)])
            null = null[np.isfinite(null)]
            o[f"p_shift {p}"] = {"gap_R": round(float(real), 3), "p": round(float((1 + (null >= real - 1e-12).sum()) / (1 + len(null))), 3), "shifts": len(null)} if np.isfinite(real) else None
        # neighbours
        nb = {}
        for tag, w, pc in [(f"{x}%", 20, x) for x in (.6, .8, .9, 1.0, 1.1, 1.25, 1.5)] + [("1.0%, 10 days", 10, 1.0), ("1.0%, 40 days", 40, 1.0)]:
            m = f.day.map(r.rolling(w).mean().shift(1)) >= COST_PTS[sym] / (pc / 100)
            nb[tag] = {"cut": round(COST_PTS[sym] / pc * 100), **{p: [cell(f[m], *PER[p])["net"], cell(f[~m], *PER[p])["net"], int((m & (f.day >= PER[p][0]) & (f.day <= PER[p][1])).sum())] for p in list(PER)[:5]}}
        o["neighbours [kept $, skipped $, kept n]"] = nb
        # % control, and for ES the cut that keeps NQ's share of days
        E2 = (r / px * 100).rolling(20).mean().shift(1)
        if sym == "NQ":
            base = E[(E.index >= "2021-10-18") & (E.index <= L.END)]
            c2 = E2[base.index].quantile(1 - float((base >= cut).mean()))
            m = f.day.map(E2) >= c2
            o["control: % of price"] = {"cut_pct": round(float(c2), 2), **{p: [cell(f[m], *PER[p])["net"], cell(f[~m], *PER[p])["net"], round(float(f.R_CM[m & (f.day <= PER[p][1]) & (f.day >= PER[p][0])].mean()), 3), round(float(f.R_CM[~m & (f.day <= PER[p][1]) & (f.day >= PER[p][0])].mean()), 3)] for p in PER}}
        else:
            n = RG["NQ"][0].rolling(20).mean().shift(1)
            n = n[n.index >= e.index[0]]
            c2 = e.quantile(1 - float((n >= 320).mean()))
            m = f.E >= c2
            o["same share of days as NQ"] = {"cut": round(float(c2), 1), **{p: {"kept": cell(f[m], *PER[p]), "skipped": cell(f[~m], *PER[p])} for p in ("2024-25", "2026 Jan-Jun", "2026 Jul-Dec", "all")}}
    # verdict
    tests = ["ATLAS", "LIT", "OPENING RANGE"]
    ps = sorted((out["s"][n]["p_shift 2021-25"]["p"], n) for n in tests)
    h, top = {}, 0
    for i, (p, n) in enumerate(ps):
        top = max(top, min(1, p * (3 - i))); h[n] = round(top, 3)
    v = out["verdict"] = {}
    for n in tests:
        t = out["s"][n]["table"]
        g = lambda p, x: t[p][x]["CM"]["net"]
        v[n] = {"skipped_loses_2021_25": g("2021-25", "skipped") < 0, "kept_ge_all": {p: g(p, "kept") >= g(p, "everything") for p in list(PER)[:4]}, "p": out["s"][n]["p_shift 2021-25"]["p"], "p_holm": h[n]}
        v[n]["PASS"] = bool(v[n]["skipped_loses_2021_25"] and all(v[n]["kept_ge_all"].values()) and h[n] < .05)
    R = lambda n, x: out["s"][n]["table"]["2021-25"][x]["CM"]["avg_R"]
    nbk = sum(all(out["s"][n]["neighbours [kept $, skipped $, kept n]"][t]["2021-25"][1] < 0 for n in ("OPENING RANGE", "ATLAS")) for t in out["s"]["LIT"]["neighbours [kept $, skipped $, kept n]"] if t != "1.0%")
    v["neighbours_agree_of_8"] = nbk
    luck = all(R(n, "kept") <= R(n, "skipped") for n in ("OPENING RANGE", "LIT")) or min(v[n]["p"] for n in ("OPENING RANGE", "LIT")) >= .20
    v["WORD"] = "RULE" if v["OPENING RANGE"]["PASS"] and (v["ATLAS"]["PASS"] or v["LIT"]["PASS"]) and nbk >= 5 else "LUCK" if luck else "UNPROVEN"
    out["expected_move_now"] = round(float(RG["NQ"][0].tail(20).mean()))
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    for n, o in out["s"].items():
        print("==", n, o["days_kept_pct"], o.get("p_shift 2021-25"), o.get("p_shift all"))
        for p in PER:
            print("  ", p, {t: tuple(o["table"][p][t]["CM"].get(q) for q in ("n", "net", "mo", "avg_R", "gross_R", "dd")) for t in ("everything", "kept", "skipped")}, "C1", [o["table"][p][t]["C1"]["net"] for t in ("everything", "kept", "skipped")])
        print("  ", {p: [(o["halves"][p][t]["n"], o["halves"][p][t]["net"]) for t in ("kept", "skipped")] for p in HALF})
        for t, x in o["neighbours [kept $, skipped $, kept n]"].items(): print("  ", t, x)
        print("  ", o.get("control: % of price") or o.get("same share of days as NQ"))
    print(json.dumps(v)); print(out["cut"], out["expected_move_now"])


if __name__ == "__main__":
    main()
