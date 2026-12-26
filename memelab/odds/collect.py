"""python -m memelab.odds.collect pump|base|ethereum : fill memelab/odds/cohorts/<name>.jsonl from the chain. Safe to stop and start again."""
from __future__ import annotations

import json
import os
import sys
import threading
import time

from . import base, net, pump

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "cohorts")
_l = threading.Lock()


def read(name):
    p = os.path.join(DIR, name + ".jsonl")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [wide(json.loads(x)) for x in f if x.strip().endswith("}")]


NOTHING = dict.fromkeys(("price", "liq", "fdv", "vol_h1", "vol_h24", "buys_h1", "sells_h1", "depth", "fee"))


def slim(r):
    """Empty fields and repeats are not written; wide() puts them back, so readers see the shared SNAP shape."""
    if "looks" not in r:
        return r
    return dict(r, looks=[{k: v for k, v in s.items() if v is not None and k not in ("id", "source") and not (k == "found" and v)} for s in r["looks"]])


def wide(r):
    if r.get("looks"):
        r["looks"] = [{**NOTHING, "id": r["pool"]["id"], "found": True, "source": "chain", **s} for s in r["looks"]]
    return r


def tight(v):
    if isinstance(v, float):
        return float("%.6g" % v)
    if isinstance(v, dict):
        return {k: tight(x) for k, x in v.items()}
    return [tight(x) for x in v] if isinstance(v, list) else v


def add(name, rows):
    with _l, open(os.path.join(DIR, name + ".jsonl"), "a", encoding="utf-8") as f:
        f.writelines(json.dumps(tight(slim(r)), separators=(",", ":")) + "\n" for r in rows)


def start(name):
    """The moment the draw is counted back from: fixed on the first run, so a restart draws the same coins."""
    p = os.path.join(DIR, "start.json")
    d = json.load(open(p)) if os.path.exists(p) else {}
    if name not in d:
        d[name] = int(time.time())
        with open(p, "w") as f:
            json.dump(d, f)
    return d[name]


def main(name):
    with open(os.path.join(HERE, "plan.json"), encoding="utf-8") as f:
        plan = json.load(f)
    os.makedirs(DIR, exist_ok=True)
    go(name, plan, start(name))


def go(name, plan, now, night=""):
    """night="_night": the nightly draws go to their own file, so the samples of 12-26 never change."""
    out = name + night
    if name == "pump":
        pump.run(plan, now, lambda rows: add(out, rows), {r["moment"] for r in read(out)})
    else:
        def save(rows, count):
            add(out, rows)
            add(out + "_counts", [count])
        base.use(name)
        base.run(plan, now, save, {r["moment"] for r in read(out + "_counts")})
    print(name, "done", net.calls)


if __name__ == "__main__":
    main(sys.argv[1])
