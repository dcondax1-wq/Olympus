"""The paper desk's ledger, checked from the outside. Its own code is not used, only its lines and the shared cost model.

    python -m memelab.guard.deskcheck [folder with *.jsonl] [git ref]      # writes research/memelab/guard_desk.json

Asks: is every line still the one that was written, was every price read AFTER the decision, is a dead coin $0, do the sums hold, were limits kept, and (with a git ref)
was the file only ever added to between the saved versions. It cannot see a ledger that was thrown away before it was first saved to git.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import subprocess
import sys

from memelab import costs, loader
from memelab.guard import house

OUT = os.path.join(house.ROOT, "research", "memelab", "guard_desk.json")
REL = "memelab/paper/ledger/"


def fresh(row):
    r = {k: v for k, v in row.items() if k != "hash"}
    return hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def near(a, b):
    return abs(a - b) <= 0.011 + 1e-6 * max(abs(a), abs(b))


def audit(rows, delay=60, usd_limit=25, max_open=10):
    """[(line, what is wrong)] for one ledger, oldest first."""
    bad, prev, last, wish, held, seen = [], "0" * 64, 0, {}, {}, set()
    say = lambda i, w: bad.append([i + 1, w])
    if rows and rows[0].get("ev") == "start":
        s = rows[0].get("settings") or {}
        delay, usd_limit, max_open = (s.get("fills") or {}).get("delay_s", delay), (s.get("account") or {}).get("max_usd_a_coin", usd_limit), (s.get("account") or {}).get("max_open", max_open)
        hold = {d["id"]: d.get("hold_s") for d in s.get("desks", [])}
        kind = {d["id"]: d.get("kind") for d in s.get("desks", [])}
        first = {d["id"]: d.get("decide_after_birth_s") for d in s.get("desks", [])}
    else:
        hold, kind, first = {}, {}, {}
        if rows:
            say(0, "does not begin with a start line")
    for i, r in enumerate(rows):
        if r.get("n") != i or r.get("prev") != prev or r.get("hash") != fresh(r):
            say(i, "the line was changed, moved or one before it is gone")
        prev = r.get("hash")
        if r.get("simulated") is not True:
            say(i, "not marked as simulated")
        if r.get("at", 0) < last:
            say(i, "written with a clock earlier than the line before")
        last = max(last, r.get("at", 0))
        ev, k, look = r.get("ev"), (r.get("desk"), r.get("key")), r.get("look") or {}
        if ev == "decide" or ev == "wish_sell":
            wish[k + (ev,)] = r["at"]
        if ev == "buy":
            born = (r.get("pool") or {}).get("born")
            told = first.get(r["desk"])
            when = born + told if told is not None and born else wish.get(k + ("decide",))
            if when is None:
                say(i, "bought without a decision written before")
            elif look.get("t", 0) < when + delay or r["t"] != look.get("t"):
                say(i, "the buy price was read %d s after the decision, %d is the rule" % (look.get("t", 0) - when, delay))
            if told is not None and born and born <= rows[0]["at"]:
                say(i, "the coin was born before the rule was written down")
            if k in seen:
                say(i, "the same buy twice")
            seen.add(k)
            if look.get("t", 0) > r["at"] + 5:
                say(i, "a price from the future")
            if kind.get(r["desk"]) == "chain":
                if (look.get("liq") or 0) < loader.DEAD_LIQ:
                    say(i, "bought from a pool under $%d" % loader.DEAD_LIQ)
                fee = look["fee"] if look.get("fee") is not None else costs.POOL_FEE
                want = costs.buy(r["usd"] - costs.network("ethereum"), look.get("liq"), look.get("price"), fee)
                if abs(want - r["coins"]) > 1e-6 * max(want, 1e-30):
                    say(i, "got %.6g coins, the cost model gives %.6g" % (r["coins"], want))
            if kind.get(r["desk"]) != "bitcoin":
                if r["usd"] > usd_limit:
                    say(i, "$%s in one coin, the limit is $%s" % (r["usd"], usd_limit))
                if not r.get("shadow") and sum(1 for q in held.values() if q["desk"] == r["desk"] and not q.get("shadow") and (q.get("out") is None or q["out"] > r["t"])) >= max_open:
                    say(i, "more than %d open" % max_open)
            held[k] = dict(r, out=None)
        if ev == "sell":
            b = held.get(k)
            if b is None or b["out"] is not None:
                say(i, "sold something it does not hold")
                continue
            b["out"] = r["t"]
            gone = r.get("look") is None or look.get("gone") or (kind.get(r["desk"]) == "chain" and (not look.get("price") or (look.get("liq") or 0) < loader.DEAD_LIQ))
            if gone and r["back"] != 0:
                say(i, "a dead or unread coin paid $%s" % r["back"])
            if r.get("look") and look.get("t") != r["t"]:
                say(i, "the sale time is not the time of the price")
            if hold.get(r["desk"]) and r.get("look") and not b["t"] + hold[r["desk"]] + delay <= r["t"] <= b["t"] + hold[r["desk"]] + delay + 120:
                say(i, "sold %d s after the buy, the plan was %d" % (r["t"] - b["t"], hold[r["desk"]] + delay))
            if not hold.get(r["desk"]) and r.get("look") and look.get("t", 0) < wish.get(k + ("wish_sell",), 9e18) + delay:
                say(i, "the sale price was read before the wish to sell was %d s old" % delay)
            if not gone and kind.get(r["desk"]) == "chain":
                fee = max(b.get("fee") or 0, look.get("fee") or 0)
                want = max(0.0, costs.sell(b["coins"], look["liq"], look["price"], fee) - costs.network("ethereum"))
                if not near(want, r["back"]):
                    say(i, "booked $%s back, the cost model gives $%.4f" % (r["back"], want))
            elif not gone:
                want = b["coins"] * look["bid"] * (1 - costs.LISTED_FEE) * (1 - costs.LISTED_SLIP)
                if not near(want, r["back"]):
                    say(i, "booked $%s back, the cost model gives $%.4f" % (r["back"], want))
    return bad


def only_added(old, new):
    """True when the newer file begins with the whole older one."""
    return new.startswith(old)


def versions(ref, path):
    log = subprocess.run(["git", "log", "--reverse", "--format=%H", ref, "--", path], capture_output=True, text=True, cwd=house.ROOT).stdout.split()
    return [subprocess.run(["git", "show", c + ":" + path], capture_output=True, cwd=house.ROOT).stdout for c in log]


def report(name, raw, vs):
    rows = [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()]
    ev = collections.Counter(r["ev"] for r in rows)
    S = [r for r in rows if r["ev"] == "sell" and not r.get("shadow")]
    paid = {(r["desk"], r["key"]): r["usd"] for r in rows if r["ev"] == "buy"}
    cut = sum(not only_added(a, b) for a, b in zip(vs, vs[1:]))
    out = dict(file=name, lines=len(rows), first=rows[0]["at"] if rows else None, last=rows[-1]["at"] if rows else None, events=dict(ev), wrong=audit(rows), saved_versions=len(vs), rewritten=cut,
               sold=len(S), dead=sum(bool(r["dead"]) for r in S), net=round(sum(r["back"] - paid[r["desk"], r["key"]] for r in S), 2), still_open=len([1 for r in rows if r["ev"] == "buy"]) - ev["sell"])
    out["verdict"] = "broken" if out["wrong"] or cut else "holds"
    return out


def main(folder=os.path.join(house.ROOT, REL), ref=None):
    out = dict(kind="simulated trades, recorded prices", rows=[])
    for f in sorted(x for x in os.listdir(folder) if x.endswith(".jsonl")):
        with open(os.path.join(folder, f), "rb") as h:
            raw = h.read()
        out["rows"].append(report(f, raw[:raw.rfind(b"\n") + 1], versions(ref, REL + f) if ref else []))
        print(json.dumps(out["rows"][-1]))
    with open(OUT, "w", encoding="utf-8") as h:
        json.dump(out, h, indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:3])
