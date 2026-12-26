"""Did the danger score separate the coins that died? Rules and pass mark: README.md, written before the outcomes.

python -m memelab.safe.evaluate --run FOLDER [--write]     FOLDER = what collect.py saved
Scores use only the first look and the checkers' answers saved with it. Outcomes use memelab.loader.outcome, like every other lane.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import glob
import json
import math
import os
import statistics
import zoneinfo

from memelab import loader
from memelab.safe import facts as F
from memelab.safe import score as S

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "research", "memelab", "safe.json")
DIED = ("dead", "down90")
PASS = {"gap": 0.10, "p": 0.05, "n": 30}


def lines(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def fisher(a, b, c, d):
    """Two sided Fisher exact p for [[a, b], [c, d]]: how often luck alone would give a split at least this uneven."""
    n, r, k = a + b + c + d, a + b, a + c
    if not n or not r or r == n or not k or k == n:
        return 1.0

    def lp(x):
        lc = lambda m, j: math.lgamma(m + 1) - math.lgamma(j + 1) - math.lgamma(m - j + 1)
        return lc(r, x) + lc(n - r, k - x) - lc(n, k)
    at = lp(a)
    return min(1.0, sum(math.exp(lp(x)) for x in range(max(0, k - (n - r)), min(r, k) + 1) if lp(x) <= at + 1e-9))


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    m, w = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, m - w), 3), round(min(1.0, m + w), 3)]


def auc(rows):
    """Share of (died, lived) pairs where the one that died had more danger. 0.5 = no better than a coin toss. rows = [(danger, died)]"""
    d, a = [x for x, y in rows if y], [x for x, y in rows if not y]
    if not d or not a:
        return None
    return round(sum((x > y) + 0.5 * (x == y) for x in d for y in a) / (len(d) * len(a)), 3)


def side(rows):
    k = sum(r["died"] for r in rows)
    return {"n": len(rows), "died": k, "rate": round(k / len(rows), 3) if rows else None, "range95": wilson(k, len(rows))}


def split(rows, flagged=lambda r: r["flagged"]):
    a, b = [r for r in rows if flagged(r)], [r for r in rows if not flagged(r)]
    A, B = side(a), side(b)
    out = {"flagged": A, "unflagged": B, "all": side(rows), "p": round(fisher(A["died"], A["n"] - A["died"], B["died"], B["n"] - B["died"]), 4)}
    out["gap"] = round(A["rate"] - B["rate"], 3) if a and b else None
    out["passed"] = bool(a and b and out["gap"] >= PASS["gap"] and out["p"] < PASS["p"] and min(A["n"], B["n"]) >= PASS["n"])
    out["enough"] = min(A["n"], B["n"]) >= PASS["n"]
    return out


def load(run):
    """One row per coin in the test, scored on its first look only."""
    r, seen, looks = S.rules(), lines(os.path.join(run, "seen.jsonl")), collections.defaultdict(list)
    for x in lines(os.path.join(run, "looks.jsonl")):
        looks[(x["chain"], x["token"])].append(x)
    names = collections.defaultdict(list)
    for x in seen:
        if x.get("symbol"):
            names[F.clean(x["symbol"])].append((x["met"], x["token"]))
    rows = []
    for p in sorted(glob.glob(os.path.join(run, "raw", "*.json"))):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except ValueError:                                  # still being written
            continue
        key, look = (d["chain"], d["token"]), d["look"]
        same = names.get(F.clean(look.get("symbol")))
        copies = sum(1 for t, tok in same if t <= look["t"] and tok != d["token"]) if same and d["chain"] == "solana" else 0 if d["chain"] == "solana" else None
        f = F.facts(d["chain"], d["token"], look, d["raw"], d["made"], copies)
        s = S.score(f, r)
        pid = d["chain"] + ":" + d["token"]
        ls = [{"id": pid, "t": x["t"], "found": x["found"], "price": x.get("price"), "liq": x.get("liq")} for x in sorted(looks[key], key=lambda x: x["t"])]
        rug = d["raw"].get("rugcheck") or {}
        rows.append({"chain": d["chain"], "token": d["token"], "facts": f, "score": s["score"], "points": s["points"], "flagged": s["flagged"], "level": s["level"], "ids": [x["id"] for x in s["reasons"]],
                     "unchecked": len(s["unchecked"]), "maker": rug.get("creator") or next(iter(((d["raw"].get("goplus") or {}).get("result") or {}).values()), {}).get("creator_address"), "rugcheck": rug.get("score_normalised"), "liq": look.get("liq"), "looks": ls, "t": look["t"]})
    return rows, seen, looks


def judge(rows, after):
    known, unknown, states = [], [], collections.Counter()
    for r in rows:
        o = loader.outcome(r["chain"] + ":" + r["token"], after, r["looks"])
        states[o["state"]] += 1
        (unknown if o["state"] == "unknown" else known).append(dict(r, died=o["state"] in DIED, state=o["state"], x=o["x"]))
    return known, unknown, dict(states)


def horizon(rows, after, now):
    ripe = [r for r in rows if now - r["t"] >= after * (1 + loader.SLACK) or loader.outcome("x", after, r["looks"])["state"] != "unknown"]
    known, unknown, states = judge(ripe, after)
    worst = known + [dict(r, died=True) for r in unknown]
    out = {"after_s": after, "coins": len(ripe), "states": states, "unknown": len(unknown), "main": split(known), "unknown_as_dead": split(worst)}
    out["passed"] = out["main"]["passed"] and out["unknown_as_dead"]["passed"]
    out["by_chain"] = {c: split([r for r in known if r["chain"] == c]) for c in sorted({r["chain"] for r in known})}
    out["points_only"] = split(known, lambda r: r["points"] >= 50)
    one, seen = [], set()
    for r in sorted(known, key=lambda r: r["t"]):
        k = r["maker"] or r["token"]
        if k not in seen:
            seen.add(k)
            one.append(r)
    out["one_per_maker"] = split(one)
    liq = [r for r in known if r["liq"] is not None]
    rug = [r for r in known if r["rugcheck"] is not None]
    out["auc"] = {"score": auc([(r["score"], r["died"]) for r in known]), "n": len(known),
                  "same_coins_score": auc([(r["score"], r["died"]) for r in liq]), "pool_money_only": auc([(-r["liq"], r["died"]) for r in liq]), "n_pool": len(liq),
                  "rugcheck_own": auc([(r["rugcheck"], r["died"]) for r in rug]), "score_on_rugcheck_coins": auc([(r["score"], r["died"]) for r in rug]), "n_rugcheck": len(rug)}
    base = out["main"]["all"]["rate"]
    out["single_flags"] = sorted(({"id": i, **side([r for r in known if i in r["ids"]]), "base": base} for i in {i for r in known for i in r["ids"]}), key=lambda x: -x["n"])
    out["bands"] = [{"from": a, "to": b, **side([r for r in known if a <= r["score"] <= b])} for a, b in ((0, 24), (25, 49), (50, 79), (80, 100))]
    out["up"] = sum(r["state"] == "up" for r in known)
    xs = [r["x"] for r in known if r["x"] is not None]
    out["median_x"] = round(statistics.median(xs), 3) if xs else None
    return out


def ny(t):
    return datetime.datetime.fromtimestamp(t, zoneinfo.ZoneInfo("America/New_York")).strftime("%H:%M")


def words(main):
    m, a = main["main"], main["main"]["all"]
    if not a["n"]:
        return "No answer yet: no coin has been watched for a full hour."
    pct = lambda s: "%d of %d (%d%%)" % (s["died"], s["n"], math.floor(100 * s["rate"] + 0.5)) if s["n"] else "0 of 0"
    tail = "%s of the flagged coins died within about an hour, and so did %s of the coins without that flag. All coins together: %s." % (pct(m["flagged"]), pct(m["unflagged"]), pct(a))
    if main["passed"]:
        return "The score did separate them in this sample: " + tail
    if not m["enough"]:
        return "Not proven, too few coins: " + tail
    return "The score did NOT pass its test: " + tail


def keep(rows, path):
    """The coins of the test without web text (no names), so anybody can run the sums again."""
    with open(path, "w", encoding="utf-8") as f:
        for r in sorted(rows, key=lambda r: r["t"]):
            f.write(json.dumps({"id": "%s:%s" % (r["chain"], r["token"]), "t": r["t"], "maker": r["maker"], "rugcheck": r["rugcheck"], "facts": r["facts"], "score": r["score"],
                                "looks": [[x["t"], x["found"], x["price"], x["liq"]] for x in r["looks"]]}, separators=(",", ":")) + "\n")


def report(run, now):
    rows, seen, looks = load(run)
    first = {}
    for (chain, token), ls in looks.items():
        first[(chain, token)] = min(ls, key=lambda x: x["t"])
    empty = collections.Counter(c for (c, _), x in first.items() if x["found"] and x["liq"] is not None and x["liq"] < loader.DEAD_LIQ)
    met = collections.Counter(c for (c, _) in first)
    sol = [x["t"] for (c, _), x in first.items() if c == "solana"]
    main = horizon(rows, 3600, now)
    return {
        "made_at": int(now), "kind": "recorded and tested, paper only", "rules_version": S.rules()["version"], "flag_at": S.rules()["flag_at"], "pass_mark": PASS, "verdict": words(main), "passed": main["passed"],
        "sample": {"from": min((r["t"] for r in rows), default=None), "to": max((r["t"] for r in rows), default=None),
                   "text": "Brand-new coins met on Dec 26, 2026 from %s New York: Solana from RugCheck's newest list, BNB chain, Ethereum and Base from new pairs on PancakeSwap and Uniswap. Not all coins, one evening only."
                           % (ny(min(r["t"] for r in rows)) if rows else "?"),
                   "met": len(seen), "with_a_pool": dict(met), "already_empty_at_first_look": dict(empty), "in_the_test": dict(collections.Counter(r["chain"] for r in rows)), "solana_first_look_min": 4 if sol else None},
        "hour": main, "half_hour": horizon(rows, 1800, now),
        "levels": dict(collections.Counter(r["level"] for r in rows)),
    }, rows


if __name__ == "__main__":
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    d, rows = report(a.run, time.time())
    if a.write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        keep(rows, os.path.join(os.path.dirname(os.path.abspath(__file__)), "test1_coins.jsonl"))
    print(json.dumps(d, indent=1))
