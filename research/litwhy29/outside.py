"""python -X utf8 research/litwhy29/outside.py FILE.parquet  (PREREG_OUTSIDE.md). Prints totals only; keeps nothing of the file."""
import json, os, sys
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "night1228", "oldyears"))
import exam, exam_b as X
from engine import lit
from engine.data import from_frame
if __name__ == "__main__":
    X.market(True); M = X.M; q = pd.read_parquet(sys.argv[1]); c = {k.lower(): k for k in q.columns}; ts = q[c.get("ts") or c.get("timestamp") or c.get("time")]
    t = pd.to_datetime(ts, utc=True).astype("datetime64[ns, UTC]").astype("int64").to_numpy() // 10 ** 9; d = pd.DataFrame({"time": t, **{k: pd.to_numeric(q[c[k]]).to_numpy(float) for k in ("open", "high", "low", "close", "volume")}}).drop_duplicates("time").sort_values("time")
    d = d[(d.time >= M.t[0]) & (d.time < M.t[-1] + 300)].reset_index(drop=True); t5 = d.time.to_numpy() // 300 * 300; j = np.searchsorted(M.t, t5); ok = (j < M.n) & (M.t[np.minimum(j, M.n - 1)] == t5); d, t5, j = d[ok].reset_index(drop=True), t5[ok], j[ok]
    last = np.r_[np.diff(t5) > 0, True]; gap = pd.Series(M.c[j[last]] - d.close.to_numpy()[last]).groupby(M.day_of[j[last]]).median(); sh = np.round(gap.reindex(M.day_of[j]).to_numpy() / .25) * .25
    for k in ("open", "high", "low", "close"): d[k] += sh
    B = lit.bars_1m(M, src=from_frame("NQ", "1m", d), tol=1.0); full = sorted(B.full); old = [M.days[k][0] for k in full if X.FIRST <= M.days[k][0] <= X.LAST]; allold = [x for x, _, _ in M.days if X.FIRST <= x <= X.LAST]
    REAL = lit.bars_1m(M); both = [M.days[k][0] for k in full if k in REAL.full and M.days[k][0] >= "2026-01-01"]; X.B1 = REAL; a = {(x["day"], x["dir"], x["entry_t"]): X.usd(x) for x in X.run(both)}; X.B1 = B; b = {(x["day"], x["dir"], x["entry_t"]): X.usd(x) for x in X.run(both)}
    same = len(a.keys() & b.keys()) / max(1, len(a)); cover = len(old) / len(allold); G = dict(sessions=len(old), of=len(allold), cover=round(cover, 3), days_2026=len(both), trades_ours=len(a), trades_outside=len(b), same=round(same, 3), usd_ours=round(sum(a.values())), usd_outside=round(sum(b.values()))); print("GATE", G)
    if cover < .8 or same < .75: raise SystemExit("GATE NOT MET: no reading")
    J = X.read(old); J = {k: v for k, v in J.items() if k not in ("trades",)}; J["gate"] = G; json.dump(J, open(os.path.join(HERE, "outside.json"), "w"), indent=1, default=float); print("VERDICT", J["verdict"], J["marks"])
    for k, v in J["table"].items(): print("  ", k, v)
    print({k: J[k] for k in J if k not in ("table", "gate", "marks", "verdict")})
