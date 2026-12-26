"""Research memory: append-only JSONL files in deepfield/memory/. Nothing is ever rewritten; the state is rebuilt by reading them.

experiments.jsonl  every try, once: relation (Q...) or strategy (S...), with its spec / DNA, parents and result on the search years
checks.jsonl       later stages of the same idea: confirm (2025-01 to 2026-06), skeptic, holdout (2026-07 on, one look a family line)
queue.jsonl        ideas added / dropped (an idea leaves the queue when its hash appears in experiments.jsonl)
journal.jsonl      what was learned, in plain words
runs.jsonl         every run of the engine: when, how long, how many tries"""
from __future__ import annotations

import datetime as dt
import json
import os

from . import MEMORY


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def path(name):
    return os.path.join(MEMORY, name + ".jsonl")


def append(name, *rows):
    os.makedirs(MEMORY, exist_ok=True)
    with open(path(name), "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, separators=(",", ":"), ensure_ascii=False) + "\n")


def read(name) -> list:
    out = []
    try:
        with open(path(name), encoding="utf-8") as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass                       # a line cut by a power loss: skip it, keep the rest
    except FileNotFoundError:
        pass
    return out


class Memory:
    def __init__(self):
        self.exp = {}
        self._line = {}
        self.hash = {}
        self.checks = {}
        self.queue = {}
        self.journal = read("journal")
        self.runs = read("runs")
        for e in read("experiments"):
            self._exp(e)
        for c in read("checks"):
            self.checks.setdefault(c["of"], {})[c["stage"]] = c
        for q in read("queue"):
            if q["op"] == "add" and q["hash"] not in self.hash:
                self.queue[q["hash"]] = q
            elif q["op"] == "drop":
                self.queue.pop(q["hash"], None)
        self.saved = set(self.queue)
        self.said = {j["key"] for j in self.journal if j.get("key")}

    def _exp(self, e):
        self.exp[e["id"]] = e
        self.hash[e["hash"]] = e["id"]
        self.queue.pop(e["hash"], None)

    def line(self, e) -> str:
        """the family line of a strategy: its first ancestor, and for rules born from a question, that question's own first
        ancestor. Six exits on one idea are one line, so they share one search budget and one look at the sealed months."""
        r = e.get("root") or e["hash"]
        if r not in self._line:
            top = self.exp.get(self.hash.get(r)) or self.queue.get(r) or e
            while top["parents"] and top["parents"][0] in self.exp and (top["kind"] == "relation" or top["parents"][0][0] == "Q"):
                top = self.exp[top["parents"][0]]
            self._line[r] = top["hash"]
        return self._line[r]

    def known(self, h) -> bool:
        return h in self.hash or h in self.queue

    def add(self, items):
        new = [dict(q, op="add", at=now()) for q in items if not self.known(q["hash"])]
        seen, out = set(), []
        for q in new:
            if q["hash"] not in seen:
                seen.add(q["hash"])
                out.append(q)
                self.queue[q["hash"]] = q
        return len(out)

    def save_queue(self):
        """only ideas still waiting are written (an idea tried within the minute is in experiments.jsonl anyway)."""
        new = [q for h, q in self.queue.items() if h not in self.saved]
        append("queue", *new)
        self.saved |= {q["hash"] for q in new}

    def record(self, q, res, run):
        kind = q["kind"]
        if not hasattr(self, "_n"):
            self._n = {k: sum(1 for e in self.exp.values() if e["kind"] == k) for k in ("relation", "strategy")}
        self._n[kind] += 1
        n = self._n[kind]
        e = {"id": f"{'Q' if kind == 'relation' else 'S'}{n:04d}", "at": now(), "run": run, **{k: v for k, v in q.items() if k not in ("op", "at", "prio")}, "res": res}
        append("experiments", e)
        self._exp(e)
        return e

    def check(self, of, stage, res):
        c = {"of": of, "stage": stage, "at": now(), "res": res}
        append("checks", c)
        self.checks.setdefault(of, {})[stage] = c
        return c

    def note(self, kind, title, text, ref=None, key=None):
        if key and key in self.said:
            return
        j = {"at": now(), "kind": kind, "title": title, "text": text, "ref": ref, **({"key": key} if key else {})}
        append("journal", j)
        self.journal.append(j)
        if key:
            self.said.add(key)

    def strategies(self):
        return [e for e in self.exp.values() if e["kind"] == "strategy"]

    def relations(self):
        return [e for e in self.exp.values() if e["kind"] == "relation"]
