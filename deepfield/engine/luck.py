"""Luck worlds: the honest price of an adaptive search. Counting tries (Holm, deflated Sharpe) guesses how alike the tries are;
this replays the WHOLE engine (first grid, follow-ups, breeding, check years) with the same budgets in worlds where every
session's direction is a coin flip, and asks how good the best result gets there. The sealed months are never touched."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import signal
import time

from . import PKG, ROOT
from .memory import Memory, append, now, read

LABELS = {"bestT": "best t value in 2021-24", "good": "rules good in 2021-24", "again": "rules good again in 2025 to mid 2026", "lines": "family lines good in both",
          "bestBoth": "best rule over both stretches (sum of its two t values)"}


def measure(m, upto=None) -> dict:
    ss = [e for e in m.strategies() if upto is None or e["run"] <= upto]
    c = [(e, m.checks[e["id"]]["confirm"]["res"]) for e in ss if "confirm" in m.checks.get(e["id"], {})]
    ok = [(e, r) for e, r in c if r["ok"]]
    return {"strategies": len(ss), "relations": sum(e["run"] <= (upto or 10 ** 9) for e in m.relations()), "bestT": round(max([e["res"]["t"] for e in ss if e["res"].get("n", 0) >= 60], default=0), 2),
            "good": len(c), "again": len(ok), "lines": len({m.line(e) for e, _ in ok}), "bestBoth": round(max([e["res"]["t"] + r["t"] for e, r in ok], default=0), 2)}


def one(seed, budgets):
    """runs in its own process with DEEPFIELD_LUCK and its own empty memory."""
    from .runner import Run
    for i, b in enumerate(budgets):
        Run(30, procs=0, seed=seed * 1000 + i, budget=b, log=lambda *a: None).loop()
    return measure(Memory())


def main(worlds, procs=0):
    real = Memory()
    done = [r for r in real.runs]
    budgets = [dict(r["budget"], experiments=r["relations"] + r["strategies"]) for r in done if r["relations"] + r["strategies"]]
    upto = done[-1]["id"]
    batch = f"runs1-{upto}"
    first = 1 + max([w["seed"] for w in read("luck")], default=0)
    todo, live = list(range(first, first + worlds)), {}
    print(f"{worlds} luck worlds, each {sum(b['experiments'] for b in budgets)} experiments; the real search: {measure(real, upto)}")
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(1))          # so that stopping this also stops its worlds
    try:
        while todo or live:
            while todo and len(live) < (procs or os.cpu_count() or 1):
                s = todo.pop(0)
                d = tempfile.mkdtemp(prefix="luck")
                code = f"import json;from {PKG}.engine import luck;print('LUCK'+json.dumps(luck.one({s},{budgets!r})))"
                env = dict(os.environ, DEEPFIELD_LUCK=str(s), DEEPFIELD_MEMORY=d, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
                live[s] = (subprocess.Popen([sys.executable, "-W", "ignore", "-c", code], cwd=ROOT, env=env, stdout=subprocess.PIPE, text=True), d, time.time())
            for s, (p, d, t0) in list(live.items()):
                if p.poll() is None:
                    continue
                out = p.stdout.read()
                live.pop(s)
                shutil.rmtree(d, ignore_errors=True)
                if "LUCK" not in out:
                    print("world", s, "failed", p.returncode)
                    continue
                import json
                res = json.loads(out.split("LUCK", 1)[1])
                append("luck", {"at": now(), "batch": batch, "upto": upto, "seed": s, "secs": round(time.time() - t0), "res": res})
                print("world", s, res, round(time.time() - t0), "s", flush=True)
            time.sleep(0.2)
    finally:
        for p, d, _ in live.values():
            p.terminate()
            shutil.rmtree(d, ignore_errors=True)
