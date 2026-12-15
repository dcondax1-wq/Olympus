"""Night 1215 sessions: build the variant streams of DESIGN.md (cache -> $FC_CACHE pickles, not committed). PAPER ONLY.
    FC_CACHE=<dir> python -X utf8 research/night-1215/sessions/build.py V1|V2|V3|V4|V5|V6|V7
L0 / A0 (live) come from research/wave1211/freq-c/build_lit.py L0 and build_atlas.py A0 (same cache dir).
"""
import collections, copy, datetime as dt, json, os, pickle, sys, time
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
OUTD = os.environ.get("FC_CACHE", "/tmp/fc"); os.makedirs(OUTD, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "research", "wave1211", "freq-c"))


def lit_build(which):
    from engine import lit
    from tools import lit_final as F
    import build_lit as BL
    S = BL.sessions()
    lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
    P = {**lit.DEFAULTS, **lm["lit"]}
    if which in ("V1", "V2"):
        cut = 300 if which == "V1" else 810
        P1 = {**P, "max_per_day": 2, "per_session": [[[120, cut], [cut, 930]], 1]}
        T = F.run(P1, sessions=S)
    elif which == "V3":
        P1 = {**P, "all_hours": True, "window": [[1140, 1380], [120, 930]], "max_per_day": 2,
              "per_session": [[[1140, 1380], [120, 930]], 1]}
        M, _ = F.market(P1["ref"], P1["extra_boxes"])
        C = lit.candidates(M, ref=P1["ref"], evening=True)
        T = lit.run_x(M, C, P1, S, B1=F.bars(M, "1m"), B5=F.bars(M, "5m"))
    elif which == "V4":
        M, C = F.market(P["ref"], P["extra_boxes"])
        # Globex overnight range of each trading day: bars 18:00 .. 09:29 ET (mod >= 1080 or mod < 570)
        on = {}
        for k, x in enumerate(M.ctx):
            s, e = x["s"], x["e"]
            mod = M.mod[s:e]
            m = (mod >= 1080) | (mod < 570)
            if m.any():
                on[k] = (float(M.h[s:e][m].max()), float(M.l[s:e][m].min()))
        keep = []
        for z in C:
            if not (570 <= z["mod"] < 660) or z["k"] not in on:
                continue
            if M.mod[z["ext_i"]] < 570 or M.mod[z["ext_i"]] >= 1080:
                continue
            onh, onl = on[z["k"]]
            lvl = onl if z["dir"] == 1 else -onh          # direction space
            if z["ext_d"] < lvl:
                keep.append(z)
        print("V4 candidates", len(keep), "of", len(C), flush=True)
        P1 = {**P, "window": [[570, 660]]}
        T = lit.run_x(M, keep, P1, S, B1=F.bars(M, "1m"), B5=F.bars(M, "5m"))
    clean = [{k: v for k, v in t.items() if not k.startswith("_")} for t in T]
    pickle.dump({"sessions": S, "trades": clean}, open(os.path.join(OUTD, f"{which}.pkl"), "wb"))
    print(which, len(T), "trades", flush=True)


def atlas_build(var):
    from engine import second
    from tools import second_ema as SE, second_md as SM, second_sr as SR
    SE.WINS["pm"] = (810, 945); SM.KZ["pm"] = ((810, 945),); SR.WINDOWS["pm"] = (810, 945)
    SE.WINS["asia"] = (1140, 1380); SM.KZ["asia"] = ((1140, 1380),); SR.WINDOWS["asia"] = (1140, 1380)
    base = second.load_cfg(); allk = ("ema_lon_vix", "macd_sweep", "sr_nyreclaim")
    c = copy.deepcopy(base)
    if var == "V5":
        keys = ("sr_nyreclaim",); c["strategies"] = {k: c["strategies"][k] for k in keys}
        c["strategies"]["sr_nyreclaim"]["key"]["win"] = "lon"
    else:
        w = "pm" if var == "V6" else "asia"
        keys = allk; c["strategies"] = {k: c["strategies"][k] for k in keys}
        c["strategies"]["ema_lon_vix"]["entry"]["win"] = w
        c["strategies"]["macd_sweep"]["flt"]["kz"] = w
        c["strategies"]["sr_nyreclaim"]["key"]["win"] = w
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
    v = sys.argv[1]
    (lit_build if v in ("V1", "V2", "V3", "V4") else atlas_build)(v)
