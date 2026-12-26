"""The research loop: queue -> worker processes -> memory -> new questions. `python -m deepfield run --minutes N`."""
from __future__ import annotations

import multiprocessing as mp
import os
import random
import time

from . import CONFIRM, HOLDOUT, MEMORY, SEARCH
from . import backtest as BT
from . import dna as D
from . import ideas, relate, skeptic
from . import table as T
from .memory import Memory, append, now

BUDGET = {"experiments": 240, "per_family": 40, "per_line": 60, "skeptic_per_line": 3}      # a run; every try also raises the bar for all the others
REST_AFTER = 70          # tries in a family without one worth keeping before it rests


def work(job):
    kind, id, x = job
    t0 = time.time()
    try:
        if kind == "relation":
            r = relate.run(x)
            r["pFine"] = relate.fine_p(x) if r["p"] is not None else None
        elif kind == "strategy":
            r = BT.test(x, SEARCH)
            if r["n"]:
                r["cx"] = D.complexity(x)
            r["score"] = BT.score(r, D.complexity(x))
        elif kind == "confirm-q":
            r = relate.run(dict(x, **{"from": CONFIRM[0], "to": CONFIRM[1]}))
            r["shift"] = round(relate.shift_p(x), 4)
        elif kind == "confirm-s":
            r = BT.test(x, CONFIRM)
            r["ok"] = bool(r["n"] >= 20 and r["netR"] > 0 and r["net"] > 0 and r["pf"] >= 1.05)
        elif kind == "skeptic":
            r = skeptic.strategy(x)
        elif kind == "holdout":
            r = BT.test(x, HOLDOUT)
            r["ok"] = bool(r["n"] >= 15 and r["netR"] > 0 and r["net"] > 0 and r["pf"] >= 1.1)
        return kind, id, r, round(time.time() - t0, 2)
    except Exception as e:                                       # one broken idea never stops the night
        return kind, id, {"error": f"{type(e).__name__}: {e}"}, round(time.time() - t0, 2)


def _init():
    try:
        os.nice(5)
    except (OSError, AttributeError):
        pass
    T.load()


def promising(r):
    return r["n"] >= 60 and r["t"] >= 2.0 and r["pf"] >= 1.1 and r["net"] > 0 and r["score"] >= 1.4


class Here:
    """a pool of one: the job is done on the spot."""
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def apply_async(self, f, a):
        r = f(*a)
        return type("Done", (), {"ready": lambda s: True, "get": lambda s: r})()


class Run:
    def __init__(self, minutes, procs=None, seed=None, budget=None, log=print):
        self.end = time.time() + minutes * 60
        self.procs = max(1, os.cpu_count() or 1) if procs is None else procs      # 0 = in this process (luck worlds)
        self.b = dict(BUDGET, **(budget or {}))
        self.log = log
        self.m = Memory()
        self.id = len(self.m.runs) + 1
        self.seed = self.id if seed is None else seed
        self.rng = random.Random(self.seed)
        self.fam, self.best, self.done, self.errors = {}, {}, 0, 0
        for e in self.m.exp.values():
            self._best(e)
        self.tests = []                                          # later-stage jobs go first
        self.sk = {}

    def _best(self, e):
        k = (e["kind"], e["fam"])
        good = e["res"].get("score", -9) >= 1.0 if e["kind"] == "strategy" else (e["res"]["p"] or 1) < 0.02
        n, g = self.best.get(k, (0, 0))
        self.best[k] = (n + 1, g + good)

    def rate(self, q):
        """priority now: the idea's own, plus how well its family has paid, less how much of this run it already took."""
        k = (q["kind"], q["fam"])
        n, g = self.best.get(k, (0, 0))
        u = self.fam.get(k, 0)
        if q["kind"] == "relation" and q["fam"] in ideas.OBVIOUS:   # yes-answers here are cheap (size and gaps): no bonus for them
            return q["prio"] - 0.8 - 0.3 * q["depth"] - u / 60
        return q["prio"] + 2.0 * (g + 1) / (n + 5) - u / 60 - (3 if n >= REST_AFTER and g == 0 else 0)

    def pick(self):
        if self.tests:
            return self.tests.pop(0)
        if self.done + len(self.fly) >= self.b["experiments"]:
            return None
        Q = [q for h, q in self.m.queue.items() if h not in self.fly and self.fam.get((q["kind"], q["fam"]), 0) < self.b["per_family"]]
        if sum(q["kind"] == "strategy" for q in Q) < 30:
            k = ideas.breed(self.m, self.rng, 40, ideas.pool(self.m), self.b["per_line"])
            if self.m.add(k):
                Q += [q for q in k if q["hash"] in self.m.queue and self.fam.get((q["kind"], q["fam"]), 0) < self.b["per_family"]]
        if not Q:
            return None
        q = max(Q, key=self.rate)
        self.fly[q["hash"]] = q
        k = (q["kind"], q["fam"])
        self.fam[k] = self.fam.get(k, 0) + 1
        return q["kind"], q["hash"], q["spec"] if q["kind"] == "relation" else q["dna"]

    def got(self, kind, id, r, secs):
        m = self.m
        if "error" in r:
            self.errors += 1
            self.log("error", kind, id, r["error"])
            if id in self.fly:
                self.fly.pop(id)
                m.queue.pop(id, None)
                append("queue", {"op": "drop", "hash": id, "at": now(), "why": r["error"]})
            return
        if kind in ("relation", "strategy"):
            q = self.fly.pop(id)
            e = m.record(q, r, self.id)
            self.done += 1
            self._best(e)
            n, g = self.best[(kind, e["fam"])]
            if n == REST_AFTER and g == 0:
                m.note("line", f"{e['fam']}: resting", f"{n} tries and not one worth keeping. The engine moves its time to other ideas; the results stay.", key=f"rest:{kind}:{e['fam']}")
            if kind == "relation" and r["p"] is not None and r["p"] < 0.05 and r["n"] >= 40:
                self.tests.append(("confirm-q", e["id"], e["spec"]))
            if kind == "strategy" and promising(r):
                self.tests.append(("confirm-s", e["id"], e["dna"]))
        elif kind == "confirm-q":
            e = m.exp[id]
            m.check(id, "confirm", r)
            m.add(ideas.follow_relation(e, r))
            if r["p"] is not None and r["p"] < 0.05 and r["diff"] * e["res"]["diff"] > 0 and e["res"]["pFine"] < 1e-4 and e["depth"] == 0:
                m.note("finding", e["q"], f"Yes, in both stretches: {e['res']['val']:.3g} against {e['res']['base']['val']:.3g} in 2021-24, {r['val']:.3g} against {r['base']['val']:.3g} in 2025 to mid 2026.", id, key="f:" + id)
        elif kind == "confirm-s":
            e = m.exp[id]
            m.check(id, "confirm", r)
            if not r["ok"]:
                m.note("failed", f"{D.name(e['dna'])} ({id}) did not repeat", f"It made {e['res']['netR']:+.1f}R in 2021-24, then {r.get('netR', 0):+.1f}R in 2025 to mid 2026 ({r['n']} trades).", id, key="c:" + id)
            elif self.sk.get(m.line(e), 0) < self.b["skeptic_per_line"] and not os.environ.get("DEEPFIELD_LUCK"):
                self.sk[m.line(e)] = self.sk.get(m.line(e), 0) + 1
                self.tests.append(("skeptic", id, e["dna"]))
        elif kind == "skeptic":
            m.check(id, "skeptic", r)
            bad = [q["label"].lower() for q in r["tests"] if q["must"] and not q["pass"]]
            m.note("skeptic", f"{D.name(m.exp[id]['dna'])} ({id}): " + ("still standing" if r["alive"] else "taken apart"),
                   "It passed every test The Skeptic has before the luck count." if r["alive"] else "Failed: " + ", ".join(bad) + ".", id, key="s:" + id)
        elif kind == "holdout":
            m.check(id, "holdout", r)
            m.note("holdout", f"Sealed months opened for {D.name(m.exp[id]['dna'])} ({id})", f"{r['n']} trades from 2026-07 on, {r.get('netR', 0):+.1f}R: {'it held' if r['ok'] else 'too few trades to judge' if r['n'] < 15 else 'it did not hold'}. No second look for this family line.", id, key="h:" + id)

    def looks(self):
        """one look at the sealed months a family line: its best survivor by the daily Sharpe on the open years."""
        m, by = self.m, {}
        seen = {m.line(m.exp[i]) for i, c in m.checks.items() if "holdout" in c}
        for i, c in m.checks.items():
            if "skeptic" in c and c["skeptic"]["res"]["alive"] and m.line(m.exp[i]) not in seen:
                by.setdefault(m.line(m.exp[i]), []).append(i)
        return [("holdout", i, m.exp[i]["dna"]) for i in (max(v, key=lambda i: m.checks[i]["skeptic"]["res"]["m"]["sr"]) for v in by.values())]

    def loop(self):
        lock = os.path.join(MEMORY, ".lock")
        os.makedirs(MEMORY, exist_ok=True)
        if os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 300:
            self.log("another run is working on this memory; stopping")
            return False
        open(lock, "w").close()
        T.load()
        added = self.m.add(ideas.seeds())
        t0, start, last = time.time(), now(), time.time()
        self.log(f"run {self.id}: {len(self.m.exp)} experiments in memory, {len(self.m.queue)} waiting ({added} new), {self.procs} processes")
        self.fly = {}
        try:
            with (mp.get_context("fork" if "fork" in mp.get_all_start_methods() else "spawn").Pool(self.procs, _init) if self.procs else Here()) as p:
                live = []
                while True:
                    while len(live) < max(self.procs * 2, 1) and time.time() < self.end:
                        j = self.pick()
                        if not j:
                            break
                        live.append(p.apply_async(work, (j,)))
                    if not live:
                        L = self.looks() if time.time() < self.end + 30 else []
                        if not L:
                            break
                        live = [p.apply_async(work, (j,)) for j in L]
                    done = [x for x in live if x.ready()]
                    if not done:
                        time.sleep(0.005)
                        continue
                    live = [x for x in live if x not in done]
                    for x in done:
                        self.got(*x.get())
                    if time.time() - last > 30:
                        last = time.time()
                        os.utime(lock)
                        self.m.save_queue()
                        self.log(f"{self.done} done, {len(self.m.queue)} waiting, {len(self.tests)} checks waiting, {int(self.end - last)} s left")
        finally:
            self.m.save_queue()
            os.remove(lock)
        S = [e for e in self.m.exp.values() if e["run"] == self.id]
        row = {"id": self.id, "at": start, "end": now(), "secs": round(time.time() - t0), "procs": self.procs, "seed": self.seed, "budget": self.b,
               "relations": sum(e["kind"] == "relation" for e in S), "strategies": sum(e["kind"] == "strategy" for e in S), "errors": self.errors,
               "families": {f"{k[1]}": n for k, n in sorted(self.fam.items(), key=lambda x: -x[1])}}
        append("runs", row)
        self.m.runs.append(row)
        self.m.note("run", f"Run {self.id}: {len(S)} new experiments", f"{row['relations']} questions about sessions and {row['strategies']} strategies in {row['secs'] / 60:.1f} minutes on {self.procs} processes.")
        return True
