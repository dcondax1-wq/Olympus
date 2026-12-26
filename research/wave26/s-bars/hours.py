"""s-bars addendum H: LIT and ATLAS with the same 5-minute candles but every hour 5, 10, 15 minutes late (2026). Writes hours.json. Research only.
    python -X utf8 research/wave26/s-bars/hours.py          # about 1 minute"""
import json
import os
from multiprocessing import get_context

import relabel as X


def main():
    ks = (0, 5, 10, 15)
    with get_context("spawn").Pool(4, maxtasksperchild=1) as p:
        res = p.map(X._job, [(w, k) for k in ks for w in ("lit", "atlas")], chunksize=1)
    out = {"LIT 1 micro": {}, "LIT own size": {}, "ATLAS sum of three": {}, "ATLAS by rule": {}}
    for w, (k, r) in res:
        n = f"{k} min late"
        if w == "lit":
            out["LIT 1 micro"][n], out["LIT own size"][n] = X.summary(r, "usd1"), X.summary(r, "usd")
            continue
        for rows in r.values():
            for t in rows:
                t["usd"] = (t["pts"] * 2 - 1.9) * min(20, max(1, int(250 // (2 * t["risk"]))))
        out["ATLAS by rule"][n] = {s: X.summary(v, "usd")["2026"] for s, v in r.items()}
        out["ATLAS sum of three"][n] = X.summary([t for v in r.values() for t in v], "usd")
    out["kept %"] = {a: round(100 * sum(out[a][f"{k} min late"]["2026"]["net"] for k in ks[1:]) / 3 / out[a]["0 min late"]["2026"]["net"]) for a in list(out)[:3]}
    json.dump(out, open(os.path.join(X.HERE, "hours.json"), "w"), indent=1)
    for a, b in out.items():
        print(a)
        for k, v in b.items():
            print("  ", k, v)


if __name__ == "__main__":
    main()
