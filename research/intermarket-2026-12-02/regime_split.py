"""How LIT and ATLAS did per regime / calendar bucket. PAPER RESEARCH ONLY (no live change).
Buckets known BEFORE the session (walk-forward forecast regime, forecast range tercile vs its own trailing year, prior VIX band,
weekday, calendar flags) and one hindsight bucket (the realized regime) for understanding only.
    python -X utf8 research/intermarket-2026-12-02/trades_dump.py   (once, ~5 min)
    python -X utf8 research/intermarket-2026-12-02/regime_split.py  -> regime_split.json
"""
import collections, datetime as dt, gzip, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tools", "hubs"))
import build_intermarket as B  # noqa: E402

SP = {"2021-25": ("2021-01-01", "2025-12-31"), "H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31")}


def stats(p, days):
    p = np.array(p, float)
    if not len(p):
        return {"n": 0}
    gl = -p[p < 0].sum()
    by = collections.defaultdict(float)
    eq = np.cumsum(p); dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    return {"n": int(len(p)), "net": round(float(p.sum())), "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None,
            "per_trade": round(float(p.mean())), "per_month": round(float(p.sum()) / (days / 21)) if days else None,
            "tpw": round(len(p) / (days / 5), 2) if days else None, "max_dd": round(dd)}


def main():
    T = json.load(gzip.open(os.path.join(HERE, "trades.json.gz"), "rt"))
    d = B.daily()
    W = B.walk_forward(d)
    fc = {r.sess: r for r in W.itertuples()}
    # forecast range tercile vs the trailing 252 forecasts (causal)
    pr = (np.exp(W["lr"]) * W["atr20"] / W["atr20"]).to_numpy()   # range ratio forecast
    terc = {}
    for i, r in enumerate(W.itertuples()):
        past = pr[max(0, i - 252):i]
        if len(past) < 60:
            continue
        q1, q2 = np.quantile(past, [1 / 3, 2 / 3])
        terc[r.sess] = "low" if pr[i] < q1 else "high" if pr[i] > q2 else "mid"
    prevvix = {}
    idx = list(d.index)
    for i in range(1, len(idx)):
        prevvix[idx[i]] = d["vix_band"].iloc[i - 1]
    real = dict(zip(d.index, d["regime"]))
    sess_all = [x for x in d.index]

    def bucket_fns():
        return {
            "forecast regime": lambda s: fc[s].pred if s in fc else None,
            "forecast range tercile": lambda s: terc.get(s),
            "prior-close VIX band": lambda s: prevvix.get(s),
            "weekday": lambda s: ["Mon", "Tue", "Wed", "Thu", "Fri"][s.weekday()],
            "OPEX week": lambda s: B.calendar(s)["opex_week"],
            "roll week": lambda s: B.calendar(s)["roll_week"],
            "month-end/start": lambda s: B.calendar(s)["month_end"] or B.calendar(s)["month_start"],
            "holiday week": lambda s: B.calendar(s)["holiday_week"],
            "REALIZED regime (hindsight)": lambda s: real.get(s),
        }
    out = {}
    for bot in ("LIT", "ATLAS"):
        tr = [(dt.date.fromisoformat(t["day"]), t["usd"]) for t in T[bot]]
        out[bot] = {}
        for bn, fn in bucket_fns().items():
            res = {}
            for sp, (a, b) in SP.items():
                a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
                S = [s for s in sess_all if a <= s <= b]
                groups = collections.defaultdict(list); gdays = collections.Counter(str(fn(s)) for s in S)
                for s, u in tr:
                    if a <= s <= b:
                        groups[str(fn(s))].append(u)
                res[sp] = {k: stats(v, gdays.get(k, 0)) for k, v in sorted(groups.items())}
            out[bot][bn] = res
    # strong-on-both-halves screen: a bucket whose $/trade sign is the same in H1 and H2 and opposite to the rest of the
    # days, with >= 8 trades each half (the bar for writing a pre-registered DESIGN.md, not for any change)
    screen = []
    for bot in out:
        for bn, res in out[bot].items():
            if "hindsight" in bn:
                continue
            keys = set(res["H1"]) & set(res["H2"])
            for k in keys:
                h1, h2 = res["H1"][k], res["H2"][k]
                if h1["n"] >= 8 and h2["n"] >= 8 and h1["per_trade"] < 0 and h2["per_trade"] < 0:
                    screen.append({"bot": bot, "bucket": bn, "value": k, "H1": h1, "H2": h2, "2021-25": res["2021-25"].get(k)})
    out["screen_losing_both_halves"] = screen
    json.dump(out, open(os.path.join(HERE, "regime_split.json"), "w"), indent=1)
    for bot in ("LIT", "ATLAS"):
        for bn, res in out[bot].items():
            print(f"== {bot} | {bn}")
            for sp in SP:
                print("   ", sp, " | ".join(f"{k}: n{v['n']} ${v.get('per_month')}/mo PF {v.get('pf')} ${v.get('per_trade')}/tr" for k, v in res[sp].items()))
    print("SCREEN", json.dumps(screen, indent=0)[:3000])


if __name__ == "__main__":
    main()
