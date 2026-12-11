"""Build ATLAS A0 (today) / A1 (any time) to the data end (DESIGN.md); the research/notime atlas_part, months to 2026-12."""
import collections, copy, datetime as dt, os, pickle, sys, time
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
OUTD = os.environ.get("FC_CACHE", "/tmp/fc")

def main(var):
    from engine import second
    from tools import second_ema as SE, second_md as SM, second_sr as SR
    SE.WINS["any"] = (0, 955); SM.KZ["any"] = ((1080, 1440), (0, 955)); SR.WINDOWS["any"] = (0, 955)
    base = second.load_cfg(); keys = ("ema_lon_vix", "macd_sweep", "sr_nyreclaim")
    c = copy.deepcopy(base); c["strategies"] = {k: c["strategies"][k] for k in keys}
    if var == "A1":
        c["strategies"]["ema_lon_vix"]["entry"]["win"] = "any"; c["strategies"]["ema_lon_vix"]["entry"]["reg"] = "none"
        c["strategies"]["macd_sweep"]["flt"]["kz"] = "any"; c["strategies"]["sr_nyreclaim"]["key"]["win"] = "any"
    d5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    d1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    ET = dt.timezone(dt.timedelta(hours=-5))
    months, m = [], dt.date(2021, 11, 1)
    while m <= dt.date(2026, 12, 1):
        months.append(m); m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    out = collections.defaultdict(dict); t0 = time.time()
    for mo in months:
        nxt = (mo.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        end = int(dt.datetime(nxt.year, nxt.month, 1, 17, 0, tzinfo=ET).timestamp()) - 86400
        end = min(end, int(d5.time.max()) + 300)
        x5 = d5[(d5.time < end) & (d5.time >= end - 86400 * 110)].reset_index(drop=True)
        x1 = d1[(d1.time < end) & (d1.time >= end - 86400 * 70)].reset_index(drop=True) if mo >= dt.date(2026, 1, 1) else None
        try:
            r = second.run(x5, one_min=x1 if x1 is not None and len(x1) else None, now=end, cfg=c, lit=[])
        except Exception as ex:  # noqa
            print(var, mo, "error", ex, flush=True); continue
        for k in keys:
            for t in r["strategies"][k]["trades"]:
                if t.get("exit_kind") and t["day"][:7] == mo.isoformat()[:7]:
                    out[k][t["entry_t"]] = {kk: v for kk, v in t.items() if not str(kk).startswith("_")}
        print(var, mo, {k: len(out[k]) for k in keys}, f"{time.time()-t0:.0f}s", flush=True)
    pickle.dump({k: list(v.values()) for k, v in out.items()}, open(os.path.join(OUTD, f"{var}.pkl"), "wb"))
    print("done", var, flush=True)

if __name__ == "__main__":
    main(sys.argv[1])
