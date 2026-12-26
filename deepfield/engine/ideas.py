"""Where questions come from: the first grid, follow-ups on what was found, and breeding of strategies."""
from __future__ import annotations

import copy
import functools
import json

import numpy as np

from . import SEARCH
from . import dna as D
from . import table as T

OUT_FAM = {"o_day": "Direction of the day", "o_30": "The open", "o_60": "The open", "o_10_16": "Direction after 10:00", "o_1030_16": "Direction after 10:30",
           "o_12_16": "Afternoon direction", "o_15_16": "The last hour", "o_range": "How big the day is", "o_range_pm": "How big the afternoon is",
           "o_eff": "Trend day or chop", "o_both": "Trend day or chop", "o_fill": "Gaps"}
OBVIOUS = {"How big the day is", "How big the afternoon is", "Gaps"}   # volatility clusters, small gaps fill: true, known, not an edge
DIRECTION = {"o_day": "09:35", "o_30": "09:35", "o_60": "09:35", "o_10_16": "10:00", "o_1030_16": "10:30", "o_12_16": "12:00", "o_15_16": "15:00"}


@functools.lru_cache(maxsize=2)
def conditions(q=(1 / 3, 2 / 3)):
    """two cuts for every number (thirds of the SEARCH years only), every value for flags."""
    t = T.load()
    sc = T.between(t, *SEARCH)
    out = []
    for f, meta in T.FEATURES.items():
        if "from" in meta or f == "atr":
            continue
        v = t.cols[f][sc]
        v = v[np.isfinite(v)]
        u = np.unique(v)
        if len(v) < 300:
            continue
        if len(u) <= 5 and f != "month":
            out += [{"f": f, "op": "==", "v": float(x)} for x in u if 40 <= (v == x).sum() <= len(v) - 40 and not (len(u) == 2 and x == u[0])]
        elif f not in ("month",):
            a, b = np.quantile(v, q)
            out += [{"f": f, "op": "<", "v": round(float(a), 3)}, {"f": f, "op": ">", "v": round(float(b), 3)}]
        else:
            out += [{"f": f, "op": "==", "v": float(x)} for x in u]
    return out


def question(where, o):
    lab = T.FEATURES[o["f"]]["label"]
    c = " and ".join(D.cond_text(w) for w in where)
    if o["stat"] == "prob":
        what = f"is this more or less likely: {lab}" if T.FEATURES[o["f"]]["unit"] == "1 yes" else f"does {lab} end higher more often"
    else:
        what = f"is this different from other days: {lab}"
    return f"When {c}, {what}?"


def outcome(f):
    return {"f": f, "stat": "prob", "op": "==", "v": 1} if T.FEATURES[f]["unit"] == "1 yes" else {"f": f, "stat": "mean"}


def relation(where, f, why, prio, parents=(), depth=0):
    if any(T.when(T.FEATURES[w["f"]]["knownAt"]) > T.when(T.FEATURES[f]["from"]) for w in where) or len({w["f"] for w in where}) < len(where):
        return None
    where = sorted(where, key=lambda w: json.dumps(w, sort_keys=True))
    o = outcome(f)
    spec = {"where": where, "outcome": o, "from": SEARCH[0], "to": SEARCH[1]}
    h = D.hash_of(spec)
    return {"hash": h, "kind": "relation", "fam": OUT_FAM[f], "q": question(where, o), "spec": {"id": h, **spec}, "why": why, "prio": prio,
            "parents": list(parents), "depth": depth}


def strat(d, why, prio, op, parents=(), gen=0, root=None, depth=0):
    if D.check(d):
        return None
    d = copy.deepcopy(d)
    d["env"].sort(key=lambda w: json.dumps(w, sort_keys=True))
    h = D.hash_of(D.canon(d))
    return {"hash": h, "kind": "strategy", "fam": D.SETUPS[d["setup"]["k"]][0], "q": "Does this make money after costs: " + D.name(d) + "?", "dna": d, "why": why,
            "prio": prio, "change": op, "parents": list(parents), "gen": gen, "root": root or h, "depth": depth}


def seeds():
    out = []
    base = {"o_day": 1.0, "o_10_16": 1.0, "o_12_16": .8, "o_15_16": .8, "o_range": .5, "o_eff": .9, "o_both": .7, "o_fill": .6}
    for c in conditions():
        for f, p in base.items():
            if f == "o_fill" and c["f"] not in ("gap", "gap_abs", "open_loc", "on_pos", "vix", "prev_ret", "on_range", "dow", "news_day", "prev_close_pos"):
                continue
            out.append(relation([c], f, "first grid: every known number against every outcome", p))
    for k, (_, par, _, _) in D.SETUPS.items():
        combos = [{}]
        for p, vals in par.items():
            combos = [dict(c, **{p: v}) for c in combos for v in vals]
        for c in combos:
            for dir in (("with",) if k == "drift" else ("with", "against")):
                for win in (("am",) if k in ("clock", "drift", "gap") else ("am", "pm") if k in ("orb", "orfail", "stretch", "vwap") else ("am", "pm", "london")):
                    if len(combos) > 6 and win != "am":
                        continue
                    out.append(strat(D.base(k, win, dir, **c), "first generation: the plain textbook rule and its opposite", 1.2, "original"))
    return [q for q in out if q]


def pool(mem):
    """conditions for breeding; the ones that mattered in earlier questions weigh more (that is the learning)."""
    w = {json.dumps(c, sort_keys=True): 1.0 for c in conditions()}
    for e in mem.relations():
        if len(e["spec"]["where"]) != 1 or e["spec"]["outcome"]["f"] not in DIRECTION or e["res"]["p"] is None or e["res"]["p"] >= 0.05:
            continue
        k = json.dumps(e["spec"]["where"][0], sort_keys=True)
        c = mem.checks.get(e["id"], {}).get("confirm")
        same = c and c["res"]["diff"] is not None and c["res"]["diff"] * e["res"]["diff"] > 0
        w[k] = w.get(k, 1.0) + (4.0 if same else -0.3)
    return [(max(v, 0.2), json.loads(k)) for k, v in w.items()]


def follow_relation(e, conf):
    """what a surprising answer makes the engine ask next."""
    r, s, d = e["res"], e["spec"], e["depth"] + 1
    if r["p"] is None or r["p"] >= 0.05 or r["n"] < 40 or d > 3:
        return []
    same = conf and conf["diff"] is not None and conf["diff"] * r["diff"] > 0
    f, wh, out, p = s["outcome"]["f"], s["where"], [], 1.4 + (0.8 if same else 0) - 0.25 * d
    if len(wh) < 3:
        for c, why in (({"f": "vix", "op": ">", "v": 19.0}, "does fear change it"), ({"f": "vix", "op": "<", "v": 16.5}, "does it need a calm market"),
                       ({"f": "news_day", "op": "==", "v": 1.0}, "is it only a news-day effect"), ({"f": "prev_ret", "op": ">", "v": 0.0}, "does yesterday's direction matter"),
                       ({"f": "prev_ret", "op": "<", "v": 0.0}, "does yesterday's direction matter"), ({"f": "ret20", "op": ">", "v": 0.0}, "is it just the uptrend")):
            out.append(relation(wh + [c], f, f"follow-up of {e['id']}: {why}", p, [e["id"]], d))
    if len(wh) == 1 and isinstance(wh[0]["v"], float) and wh[0]["op"] in "<>":
        w = wh[0]
        t = T.load()
        v = t.cols[w["f"]][T.between(t, *SEARCH)]
        q = float(np.nanquantile(v, 0.85 if w["op"] == ">" else 0.15))
        out.append(relation([dict(w, v=round(q, 3))], f, f"follow-up of {e['id']}: is it stronger further out", p, [e["id"]], d))
    for g in ("o_12_16", "o_15_16", "o_eff", "o_range"):
        if g != f:
            out.append(relation(wh, g, f"follow-up of {e['id']}: does it also change this", p - 0.4, [e["id"]], d))
    if f in DIRECTION:
        for ex in ({"r": 0, "hold": 0}, {"r": 2.0, "hold": 0}, {"r": 0, "hold": 60}):
            for x in (0.25, 0.4):
                b = D.base("drift", t=DIRECTION[f], sd=1 if r["diff"] > 0 else -1)
                b["env"], b["exit"], b["stop"] = copy.deepcopy(wh), dict(ex), {"k": "atr", "x": x}
                out.append(strat(b, f"turn {e['id']} into a trade", p + 0.3, f"born from question {e['id']}", [e["id"]], 0))
    return [q for q in out if q]


def breed(mem, rng, n, cond, per_root, max_gen=14):
    """n children of the best strategies: tournament, at most 5 parents a family, at most `per_root` tries a family line."""
    S = [e for e in mem.strategies() if e["res"]["score"] > 0.3]
    S.sort(key=lambda e: -e["res"]["score"])
    used, par, roots = {}, [], {}
    for e in list(mem.strategies()) + [q for q in mem.queue.values() if q["kind"] == "strategy"]:
        roots[mem.line(e)] = roots.get(mem.line(e), 0) + 1
    for e in S:
        dead = mem.checks.get(e["id"], {}).get("confirm") and not mem.checks[e["id"]]["confirm"]["res"].get("ok")
        if dead or used.get(e["fam"], 0) >= 5 or roots[mem.line(e)] >= per_root or e["gen"] >= max_gen:
            continue                                            # a parent that failed the check years has no more children
        used[e["fam"]] = used.get(e["fam"], 0) + 1
        par.append(e)
        if len(par) >= 40:
            break
    out, tries = [], 0
    while par and len(out) < n and tries < n * 12:
        tries += 1
        a = max(rng.sample(par, min(3, len(par))), key=lambda e: e["res"]["score"])
        if rng.random() < 0.25 and len(par) > 1:
            b = rng.choice(par)
            c, ids = (D.cross(a["dna"], b["dna"], rng) if b["fam"] != a["fam"] else None), [a["id"], b["id"]]
            gen = max(a["gen"], b["gen"]) + 1
        else:
            c, ids, gen = D.mutate(a["dna"], rng, cond), [a["id"]], a["gen"] + 1
        if not c:
            continue
        q = strat(c[0], f"child of {' and '.join(ids)}", 1.0 + 0.25 * a["res"]["score"], c[1], ids, gen, a["root"])
        if q and not mem.known(q["hash"]) and q["hash"] not in {o["hash"] for o in out}:
            out.append(q)
    return out
