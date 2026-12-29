"""Paper log of the two leads from 2026-12-29 on. Rules frozen by hash: any edit of mom.py / picks.py's rules stops it. Places no orders.
python -X utf8 research/night1228/momentum/forward.py"""
import hashlib, inspect, sys
import mom
from picks import *
START = pd.Timestamp("2026-12-29")
EXAM = {"MONDAY": dict(trades=52, need=2500, stop=-4300), "DAY20": dict(trades=130, need=1200, stop=-4700)}
FROZEN = "a2568190d60b7b46"
now = hashlib.sha256("".join(inspect.getsource(f) for f in (mom._walk.py_func, mom.breakout, mom.clocked, mom.usd, mom.atr, mom.spread, mom.Mkt, day20, monday)).encode()).hexdigest()[:16]
if __name__ == "__main__":
    if now != FROZEN: sys.exit(f"BROKEN: the rules changed ({now}, frozen {FROZEN})")
    out = {"data_through": str(m.days[-1].date()), "hash": now}
    for n, f in (("MONDAY", monday), ("DAY20", day20)):
        t = f(m); t = t[np.asarray(m.days[m.day[t["i"].to_numpy(np.int64)]] >= START)]; p = usd(m, t) if len(t) else np.zeros(0); e = EXAM[n]; low = float(np.minimum.accumulate(np.r_[0, np.cumsum(p)]).min())
        out[n] = dict(trades=len(p), net=round(float(p.sum())), verdict="STOPPED" if low <= e["stop"] else "RUNNING" if len(p) < e["trades"] else "PASSED" if p.sum() >= e["need"] else "FAILED", exam=e)
    print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(HERE, "forward.json"), "w"), indent=1)
