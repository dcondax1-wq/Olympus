"""A continuous front-month 1-minute NQ file -> the bar folder the sealed exam reads (PREREG.md here). Nothing from the file ever enters git.

    python -X utf8 load.py FILE.parquet OUT [kind]        # writes OUT/root; prints the check on Oct-Dec 2021 against our own bars, no strategy result

The file has one price a minute, no second contract, so the roll gap cannot be measured on shared minutes. Up to 2021 the file changes on the Thursday evening before our own Monday change and
flips back and forth in some quarters: contracts.py puts it on our Monday first and measures the gap at the file's own change (amendment of 12-29 in PREREG.md). Everything else is the sealed lane's own code (research/night1228/oldyears/clean.py), unchanged."""
import json, os, shutil, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); LANE = os.path.join(HERE, "..", "night1228", "oldyears"); sys.path.insert(0, os.path.abspath(LANE))
import numpy as np, pandas as pd
import clean, fetch
from rules import make_root, sha
END = int(pd.Timestamp("2021-12-31 17:00", tz=clean.NYT).timestamp())


def jump(x, z):
    """points between the last close before the break and the first open after it, at the contract change z"""
    t = x.time.to_numpy(); i = int(np.searchsorted(t, z)); a, b = z - t[i - 1], t[min(i, len(t) - 1)] - z
    return float(round((x.open.iloc[i] - x.close.iloc[i - 1]) / .25) * .25) if i and i < len(t) and a <= 4 * 3600 and b <= 1800 else None


def frame(p):
    q = pd.read_parquet(p, columns=["ts", "open", "high", "low", "close", "volume"]); t = pd.to_datetime(q.ts, utc=True).astype("datetime64[s, UTC]").astype("int64").to_numpy(); d = pd.DataFrame({"time": t, **{c: q[c].to_numpy(float) for c in clean.COL}, "volume": q.volume.to_numpy(float).astype("int64")})
    return d[d.time < END].sort_values("time", kind="stable").reset_index(drop=True)


def build(d, out, kind, check=True, gaps=None):
    root = os.path.join(out, "root"); shutil.rmtree(root, ignore_errors=True); make_root(root); x, bad = clean.tidy(d); W = [w for w in fetch.windows("NQ") if int(w[3].timestamp()) > x.time.iloc[0]]; rolls, miss = [], []
    for w, n in zip(W, W[1:]):
        z = int(w[3].timestamp())
        if z >= x.time.iloc[-1]: break
        g = jump(x, z) if gaps is None else gaps.get(z)      # the outside file: measured where the file really changes (contracts.py)
        if g is None: miss.append(w[0]); g = 0.0
        rolls.append({"from": w[0], "to": n[0], "switch_t": z, "switch_et": str(pd.Timestamp(z, unit="s", tz="UTC").tz_convert(clean.NYT)), "gap": g, "method": "jump over the 17:00-18:00 break" if gaps is None else "jump at the file's own change, contracts.py"})
    st = np.array([r["switch_t"] for r in rolls]); later = np.r_[np.cumsum([r["gap"] for r in rolls][::-1])[::-1], 0.0]; adj = x.copy(); adj[clean.COL] = x[clean.COL].to_numpy() + later[np.searchsorted(st, x.time.to_numpy(), side="right")][:, None]
    f5 = clean.five(adj); D = os.path.join(root, "data"); f5.to_csv(f"{D}/NQ_5m.csv", index=False, lineterminator="\n"); json.dump(dict(sym="NQ", rolls=rolls), open(f"{D}/NQ_rolls.json", "w"), indent=1); shutil.copyfile(os.path.join(LANE, "events_2010_2021.csv"), f"{D}/news/events.csv")
    et = pd.to_datetime(f5.time, unit="s", utc=True).dt.tz_convert(clean.NYT); mod = et.dt.hour * 60 + et.dt.minute; q = (mod >= 570) & (mod < 960); n = pd.Series(1, index=et[q].dt.date).groupby(level=0).sum(); yr = pd.to_datetime(n.index).year; first = str(et.iloc[0].date())
    J = dict(kind=kind, input=bad, NQ=dict(sessions_by_year={int(y): dict(full=int((n[yr == y] == 78).sum()), other=int((n[yr == y] != 78).sum())) for y in sorted(set(yr))}, full=int((n == 78).sum()), first=first, sum_of_gaps=float(later[0]), biggest_gap=float(max(abs(r["gap"]) for r in rolls)), rolls=len(rolls), rolls_missing=miss), sha256_5m=sha(f"{D}/NQ_5m.csv"))
    J["enough_sessions"] = J["NQ"]["full"] >= .93 * len(pd.bdate_range(first, "2021-12-31")); J["few_broken"] = bad["broken_bars"] <= 1e-4 * bad["rows"]
    if check: J["overlap"] = clean.overlap(root); J["overlap"]["ok"] = bool(J["overlap"]["ok"] and J["enough_sessions"] and J["few_broken"] and len(miss) <= 2)
    if check and gaps is not None:                                                    # amendment 2 of 12-29
        import contracts
        s = J["overlap"]["same contract days"] = contracts.same_contract(root); J["overlap"]["ok"] = bool(s["ok"] and J["overlap"]["trades_ok"] and J["enough_sessions"] and J["few_broken"] and len(miss) <= 2)
    json.dump(J, open(f"{D}/meta.json", "w"), indent=1, default=float); return J


def tell(J):
    o = J["overlap"]; c = o["cash session"]; print(f"FILE   {J['input']}, {J['NQ']}"); print(f"CHECK  Oct-Dec 2021 against our own bars: {c['in_both_pct']}% of cash bars in both, within 1 tick {c['within_1_tick_pct']}, volume x{c['volume_ratio_median']}; {o['trades']['same']} of {o['trades']['ours']} trades the same ({o['trades']['same_pct']}%) -> {'OK' if o['ok'] else 'STOP: no reading'}"); s = o.get('same contract days'); s and print(f"       on the days both hold the same contract: {s}")


if __name__ == "__main__":
    import contracts
    d, L = contracts.repair(frame(sys.argv[1])); tell(build(d, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "outside", gaps={contracts.monday(day): g for day, g, *_ in L}))
