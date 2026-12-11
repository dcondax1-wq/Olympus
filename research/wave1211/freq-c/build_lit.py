"""Build the LIT streams L0 / L1 / L2 to the data end (DESIGN.md). Cache -> scratchpad pickle (not committed)."""
import datetime as dt, json, os, pickle, sys, time
from zoneinfo import ZoneInfo
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from engine import lit  # noqa
from tools import lit_final as F  # noqa
OUTD = os.environ.get("FC_CACHE", "/tmp/fc"); os.makedirs(OUTD, exist_ok=True)
ET = ZoneInfo("America/New_York")

def sessions():
    d5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])
    t = pd.to_datetime(d5.time, unit="s", utc=True).dt.tz_convert(ET)
    t = t[(t.dt.hour >= 9) & (t.dt.hour < 16) & (t.dt.weekday < 5)]
    days = sorted(set(t.dt.strftime("%Y-%m-%d")))
    return [d for d in days if d >= F.SESS[0]]

def main(which):
    S = sessions(); print("sessions", len(S), S[0], S[-1], flush=True)
    lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
    P = {**lit.DEFAULTS, **lm["lit"]}
    t0 = time.time()
    if which == "L0":
        T = F.run(P, sessions=S)
    elif which == "L2":
        # DESIGN fix (logged): live already has sweep_names None (every level), so L2 = the only levels the engine has left:
        # the 08:00-08:30 box + Monday high/low + 10/20-day highs/lows (engine/lit.py extra_boxes / extra_levels)
        P2 = {**P, "extra_boxes": ["ny8_830"]}
        M = lit.Market(extra_boxes=["ny8_830"], extra_levels=["mon", "d10", "d20"])
        C = lit.candidates(M, ref=P2["ref"])
        T = lit.run_x(M, C, P2, S, B1=lit.bars_1m(M), B5=lit.bars_5m(M))
    elif which == "L1":
        P1 = {**P, "all_hours": True, "window": [[1080, 1440], [0, 930]]}   # 18:00-15:30, max 1 a day (lit_hours_full)
        M, _ = F.market(P1["ref"], P1["extra_boxes"])
        C = lit.candidates(M, ref=P1["ref"], evening=True)
        T = lit.run_x(M, C, P1, S, B1=F.bars(M, "1m") if P1["tf"] == "1m" else None, B5=F.bars(M, "5m"))
    clean = [{k: v for k, v in t.items() if not k.startswith("_")} for t in T]
    pickle.dump({"sessions": S, "trades": clean}, open(os.path.join(OUTD, f"{which}.pkl"), "wb"))
    print(which, len(T), "trades", f"{time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main(sys.argv[1])
