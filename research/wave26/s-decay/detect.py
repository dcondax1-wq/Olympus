"""Part 1: calibrate the 8 detectors at one false-alarm rate, then time them (PREREG.md). -> detect.json"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
import core as C
SP = C.SP
H, N, CH = 126, 4000, 40


def fl(P):
    a = np.array([(r, t) for d in P for r, t, *_ in d], float); return a[:, 0], a[:, 1]


def summary(at, after):
    d = at - after
    ok = (d >= 0) & (at < 10 ** 6)
    return {"false_before": round(100 * float((at < after).mean()), 1), **{f"in{k}": round(100 * float((ok & (d < k)).mean()), 1) for k in (21, 42, 63, 86)},
            "median_days": int(np.median(np.where(ok, d, 10 ** 6))) if np.median(np.where(ok, d, 10 ** 6)) < 10 ** 5 else None}


def main():
    P = {k: C.pool(k)[0] for k in C.POOLS}
    stats = {k: {"trades": len(fl(v)[0]), "sessions": len(v), "mean_r": round(float(fl(v)[0].mean()), 3), "sd": round(float(fl(v)[0].std()), 2), "win": round(100 * float((fl(v)[0] > .3).mean()), 1),
                 "touch": round(100 * float(fl(v)[1].mean()), 1), "a_week": round(5 * len(fl(v)[0]) / len(v), 2)} for k, v in P.items()}
    m = SP.fit(*fl(P["H1"]), *fl(P["OLD_A"]))
    sim = lambda w, g, o, ch, seed: C.paths(w, H, N, seed, {"good": P[g], "old": P[o]}, ch)
    cal = sim("GOOD", "H1", "OLD", 0, 1)
    tests = {"GOOD_H1": sim("GOOD", "H1", "OLD", 0, 2), "GOOD_H2": sim("GOOD", "H2", "OLD", 0, 3), "HALF": sim("HALF", "2026", "OLD", 0, 4),
             "DEAD_day0": sim("DEAD", "H1", "OLD", 0, 5), "DEADB_day0": sim("DEAD", "H1", "OLD_B", 0, 6), "BAD_day0": sim("BAD", "H1", "OLD", 0, 7),
             "DEAD_ch": sim("DEAD", "H1", "OLD", CH, 8), "BAD_ch": sim("BAD", "H1", "OLD", CH, 9), "DEADB_ch": sim("DEAD", "H1", "OLD_B", CH, 10)}
    res = {}
    for name in SP.NAMES:
        for fa in (.10, .20):
            thr = SP.line(SP.stat(name, cal[0], cal[1], m), fa)
            row = {"line": round(thr, 4)}
            for k, (R, U, S) in tests.items():
                at = C.ring(SP.stat(name, R, U, m), S, thr)
                row[k] = round(100 * float((at < 10 ** 6).mean()), 1) if k in ("GOOD_H1", "GOOD_H2", "HALF") else summary(at, CH if k.endswith("_ch") else 0)
            row["score63"] = round((row["DEAD_ch"]["in63"] + row["BAD_ch"]["in63"]) / 2, 1)
            res[f"{name}|{int(fa*100)}"] = row
            print(f"{name:12s} {int(fa*100)} line {thr:7.3f} FA H1 {row['GOOD_H1']} H2 {row['GOOD_H2']} HALF {row['HALF']} | DEAD ch {row['DEAD_ch']} | BAD in63 {row['BAD_ch']['in63']} | day0 dead in63 {row['DEAD_day0']['in63']} score {row['score63']}", flush=True)
    json.dump({"pools": stats, "model": m, "N": N, "H": H, "change": CH, "detectors": res}, open(os.path.join(C.HERE, "detect.json"), "w"), indent=1)
    print(json.dumps(stats, indent=0)); print(m)


if __name__ == "__main__":
    main()
