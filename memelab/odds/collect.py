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
        return [json.loads(x) for x in f if x.strip().endswith("}")]


def tight(v):
    if isinstance(v, float):
        return float("%.6g" % v)
    if isinstance(v, dict):
        return {k: tight(x) for k, x in v.items()}
    return [tight(x) for x in v] if isinstance(v, list) else v


def add(name, rows):
    with _l, open(os.path.join(DIR, name + ".jsonl"), "a", encoding="utf-8") as f:
        f.writelines(json.dumps(tight(r), separators=(",", ":")) + "\n" for r in rows)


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
    now = start(name)
    if name == "pump":
        pump.run(plan, now, lambda rows: add("pump", rows), {r["moment"] for r in read("pump")})
    else:
        def save(rows, count):
            add(name, rows)
            add(name + "_counts", [count])
        base.use(name)
        base.run(plan, now, save, {r["moment"] for r in read(name + "_counts")})
    print(name, "done", net.calls)


if __name__ == "__main__":
    main(sys.argv[1])
