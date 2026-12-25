"""Memory -> the page's data files (tools/web_public/atlaslab/data/*.json). A pure read: running it twice gives the same answer."""
from __future__ import annotations

import json
import os
import re
from collections import Counter

import numpy as np

from . import CONFIRM, OUT, ROOT, SEARCH
from . import backtest as BT
from . import dna as D
from . import ideas, relate, skeptic
from . import table as T
from .memory import Memory, now
from kit import stats as S

SRC = "NQ futures 5m bars (data/NQ_5m.csv, TradingView NQ1! then the PC's NinjaTrader), 1 MNQ, 1 tick a fill + $1.90 a trade"


def write(name, obj):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + ".json")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(p + ".tmp", p)
    return os.path.getsize(p)


def prior_art() -> dict:
    """what the repo already tested per setup (docs/TESTED_AND_REJECTED.md), so an old idea is never shown as new."""
    try:
        L = [x[2:] for x in open(os.path.join(ROOT, "docs", "TESTED_AND_REJECTED.md"), encoding="utf-8").read().split("\n") if x.startswith("- ")]
    except OSError:
        return {}
    out = {}
    for k, (n, _, _, pat) in D.SETUPS.items():
        hit = [x for x in L if re.search(pat, x[:400], re.I)]
        out[k] = {"n": len(hit), "last": re.sub(r"[`*]", "", hit[0])[:220] if hit else ""}
    return out


def judge(m: Memory):
    """status of every idea from its evidence, with the true number of tries. {id: {status, why, ...}}"""
    ss, rr, out = m.strategies(), m.relations(), {}
    N = len(ss)
    srs = [e["res"]["sr"] for e in ss if e["res"].get("n", 0) >= 40]
    var = float(np.var(srs, ddof=1)) if len(srs) > 2 else 0.0
    n01 = skeptic._N
    ps = [1 - n01.cdf(e["res"]["t"]) if e["res"].get("n", 0) >= 40 else 1.0 for e in ss]
    hs = dict(zip([e["id"] for e in ss], S.holm(ps)["p_adj"]))
    for e in ss:
        r, c = e["res"], m.checks.get(e["id"], {})
        o = {"holm": round(hs[e["id"]], 4)}
        if r.get("n", 0) < 40:
            o.update(status="Inconclusive", why=f"Only {r.get('n', 0)} trades in three years: too few to say anything.")
        elif "confirm" not in c:
            if r["t"] < 1:
                o.update(status="Rejected", why=f"{r['netR']:+.1f}R after costs in {r['n']} trades 2021-24 (PF {r['pf']}): no edge to follow.")
            else:
                o.update(status="Inconclusive", why=f"{r['netR']:+.1f}R in {r['n']} trades 2021-24, t {r['t']:.1f}: a small plus that luck explains easily.")
        elif not c["confirm"]["res"]["ok"]:
            q = c["confirm"]["res"]
            o.update(status="Rejected", why=f"Good in 2021-24 ({r['netR']:+.1f}R), then {q.get('netR', 0):+.1f}R in {q['n']} trades in 2025 to mid 2026: it did not repeat.")
        elif "skeptic" not in c:
            o.update(status="Under Review", why="Made money in both stretches; a sibling from the same family line went to The Skeptic instead.")
        else:
            sk = c["skeptic"]["res"]
            o["dsr"] = dsr = skeptic.deflated(sk["m"], N, var)
            bad = [q["label"].lower() for q in sk["tests"] if q["must"] and not q["pass"]]
            h = c.get("holdout", {}).get("res")
            if not sk["alive"]:
                o.update(status="Rejected", why="The Skeptic broke it: " + ", ".join(bad) + ".")
            elif h and not h["ok"]:
                o.update(status="Rejected", why=f"Passed every open test, then {h.get('netR', 0):+.1f}R in {h['n']} trades in the sealed months from 2026-07.")
            elif h and dsr >= 0.95:
                o.update(status="Out-of-Sample Supported", why=f"Made money in the sealed months ({h['netR']:+.1f}R in {h['n']}) and still stands after counting all {N:,} tries.")
            elif h:
                o.update(status="Inconclusive", why=f"Made money in the sealed months ({h['netR']:+.1f}R in {h['n']} trades), but among {N:,} tries some always do. Luck test after counting them: {skeptic.score_text(dsr)}. Not proven.")
            else:
                o.update(status="Under Review", why="Passed The Skeptic's tests; its family line has already used its one look at the sealed months.")
        out[e["id"]] = o
    P = [e["res"].get("pFine") if e["res"].get("pFine") is not None and e["res"]["n"] >= 40 else 1.0 for e in rr]
    order = np.argsort(P)
    q = np.ones(len(P))
    run = 1.0
    for k in range(len(P) - 1, -1, -1):
        run = min(run, P[order[k]] * len(P) / (k + 1))
        q[order[k]] = run
    hr = S.holm(P)["p_adj"]
    for e, qq, hh in zip(rr, q, hr):
        r, c = e["res"], m.checks.get(e["id"], {}).get("confirm")
        o = {"q": round(float(qq), 4), "holm": round(hh, 4)}
        if r["verdict"] == "too few" or r["p"] is None:
            o.update(final="too few", why="Too few days to say anything.")
        elif r["p"] >= 0.05:
            o.update(final="no edge", why=f"Randomly picked days differ this much {r['p'] * 100:.0f} times in 100.")
        else:
            cc = c["res"] if c else None
            same = bool(cc and cc["diff"] is not None and cc["diff"] * r["diff"] > 0)
            rep = same and cc["p"] is not None and cc["p"] < 0.05
            if rep and cc["shift"] < 0.05 and hh < 0.05:
                o.update(final="holds up", why=f"Seen in 2021-24 and again in 2025 to mid 2026, and it stands after counting all {len(rr):,} questions.")
            elif rep:
                o.update(final="weak", why=f"Seen in both stretches, but not strong enough after counting all {len(rr):,} questions.")
            else:
                o.update(final="weak" if same else "no edge", why="Same direction in the check years, but too small to trust." if same else "Gone or turned around in 2025 to mid 2026.")
        of = e["spec"]["outcome"]["f"]
        if o["final"] in ("holds up", "weak"):
            if of in ("o_range", "o_range_pm"):
                o["why"] += " Size only, not direction: busy days follow busy days, which is well known. Useful for stops and size, not a trade by itself."
            elif of == "o_fill":
                o["why"] += " Partly arithmetic: a small gap is easier to fill. Not a trade by itself."
        out[e["id"]] = o
    return out, {"strategies": N, "relations": len(rr), "srVar": var}


def thin(x, n=120):
    x = list(x)
    if len(x) <= n:
        return x
    return [x[i] for i in np.unique(np.linspace(0, len(x) - 1, n).round().astype(int))]


def build(log=print):
    m = Memory()
    t = T.load()
    J, cnt = judge(m)
    art = prior_art()
    kids = {}
    for e in m.exp.values():
        for p in e["parents"]:
            kids.setdefault(p, []).append(e["id"])
    at = now()
    ss, rr = m.strategies(), m.relations()
    N = cnt["strategies"]
    vix = t.cols["vix"]
    vmed = float(np.nanmedian(vix[T.between(t, *skeptic.DEV)]))

    # ---- which strategies the page carries (all stay in memory): everything checked, its ancestors, the best and the worst of each family
    rank = sorted(ss, key=lambda e: -e["res"]["score"])
    keep = {e["id"] for e in ss if "skeptic" in m.checks.get(e["id"], {})}
    keep |= {e["id"] for e in [e for e in rank if "confirm" in m.checks.get(e["id"], {})][:90]} | {e["id"] for e in rank[:60]}
    by = {}
    for e in rank:
        by.setdefault(e["fam"], []).append(e["id"])
    for v in by.values():
        keep |= set(v[:4]) | set(v[-3:])
    todo = list(keep)
    while todo:
        for p in m.exp[todo.pop()]["parents"]:
            if p in m.exp and m.exp[p]["kind"] == "strategy" and p not in keep:
                keep.add(p)
                todo.append(p)
    order = {"Out-of-Sample Supported": 0, "Under Review": 1, "Inconclusive": 2, "Rejected": 3}
    sel = sorted((e for e in ss if e["id"] in keep), key=lambda e: (order[J[e["id"]]["status"]], "skeptic" not in m.checks.get(e["id"], {}), -e["res"]["score"]))
    detail = {e["id"] for e in sel if "confirm" in m.checks.get(e["id"], {})} | {e["id"] for e in rank[:40]}
    items, series, skitems = [], {}, []
    for e in sel:
        id, r, c, j = e["id"], e["res"], m.checks.get(e["id"], {}), J[e["id"]]
        it = {"id": id, "name": D.name(e["dna"]), "family": e["fam"], "status": j["status"], "why": j["why"], "dna": D.parts(e["dna"]), "genes": e["dna"], "gen": e["gen"], "root": e["root"],
              "at": e["at"], "change": e.get("change"), "origin": e["why"], "parents": e["parents"], "children": kids.get(id, [])[:40],
              "stats": {"search": {k: v for k, v in r.items() if k not in ("years", "skew", "kurt", "sr", "days", "cx")}, **({"confirm": {k: v for k, v in c["confirm"]["res"].items() if k in ("n", "win", "pf", "netR", "net", "avgR", "t", "dd", "ddR", "sharpe", "ok")}} if "confirm" in c else {}),
                        **({"holdout": {k: v for k, v in c["holdout"]["res"].items() if k in ("n", "win", "pf", "netR", "net", "avgR", "dd", "ddR", "ok")}} if "holdout" in c else {})},
              "holmP": j["holm"], "luck": j.get("dsr"), "known": art.get(e["dna"]["setup"]["k"])}
        it["by"] = {"year": r.get("years", []) + (c["confirm"]["res"].get("years", []) if "confirm" in c else []) + (c["holdout"]["res"].get("years", []) if "holdout" in c else [])}
        if id in detail and not D.check(e["dna"]):
            z = "2099-12-31" if "holdout" in c else CONFIRM[1] if "confirm" in c else SEARCH[1]
            tr = BT.trades(e["dna"], SEARCH[0], z)
            if len(tr):
                x, d = tr["nr"].to_numpy(), tr["day"].dt.strftime("%Y-%m-%d").to_numpy()
                eq = np.cumsum(x)
                dd = eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]
                it["equity"] = [[a, round(float(b), 2)] for a, b in thin(zip(d, eq))]
                it["dd"] = [[a, round(float(b), 2)] for a, b in thin(zip(d, dd))]
                h = np.histogram(np.clip(x, -1.5, 4), bins=np.arange(-1.5, 4.26, 0.25))[0]
                it["spread"] = {"from": -1.5, "step": 0.25, "n": h.tolist()}
                v = vix[np.searchsorted(t.iso, d)]
                it["by"]["regime"] = [{"k": f"VIX up to {vmed:.0f}", "n": int((v <= vmed).sum()), "netR": round(float(x[v <= vmed].sum()), 1)}, {"k": f"VIX above {vmed:.0f}", "n": int((v > vmed).sum()), "netR": round(float(x[v > vmed].sum()), 1)}]
                it["examples"] = [{"date": a, "side": "long" if q == 1 else "short", "time": w.strftime("%H:%M"), "r": round(float(b), 2)} for a, q, w, b in zip(d[-6:], tr["side"][-6:], tr["et"][-6:], x[-6:])]
                y = np.zeros(len(t.iso))
                y[np.searchsorted(t.iso, d)] = x
                series[id] = y[T.between(t, *SEARCH)]
        if "skeptic" in c:
            sk = c["skeptic"]["res"]
            h = c.get("holdout", {}).get("res")
            A = skeptic.assessment(sk, j["dsr"], N, c["confirm"]["res"], h)
            it["skeptic"] = {"alive": sk["alive"], "tests": [{k: q[k] for k in ("id", "label", "pass", "must", "detail")} for q in sk["tests"]], "text": A}
            skitems.append({"id": id, "kind": "strategy", "name": it["name"], "at": c["skeptic"]["at"], "status": j["status"], "why": j["why"], "luck": j["dsr"], "drop": sk["drop"], **it["skeptic"]})
        items.append(it)
    stat = Counter(J[e["id"]]["status"] for e in ss)
    write("strategies", {"at": at, "source": SRC, "total": N, "shown": len(items), "statuses": dict(stat), "periods": {"search": SEARCH, "confirm": CONFIRM, "sealed from": "2026-07-01"}, "items": items})

    # ---- experiments: the last 400, the ones that matter first kept
    def row(e):
        j, c = J[e["id"]], m.checks.get(e["id"], {})
        b = {"id": e["id"], "kind": e["kind"], "family": e["fam"], "q": e["q"], "at": e["at"], "why": e["why"], "parents": e["parents"], "children": kids.get(e["id"], [])[:20]}
        if e["kind"] == "relation":
            r = {k: v for k, v in e["res"].items() if k != "pFine"}
            b.update(spec=e["spec"], result=r, verdict=j["final"], reason=j["why"], falseAlarm=j["q"], unit=T.FEATURES.get(e["spec"]["outcome"]["f"], {}).get("unit"))
            if "confirm" in c:
                b["check"] = {k: c["confirm"]["res"][k] for k in ("n", "base", "val", "diff", "p", "shift", "ci")}
        else:
            r = e["res"]
            b.update(name=D.name(e["dna"]), change=e.get("change"), result={k: r.get(k) for k in ("n", "pf", "netR", "net", "t", "win")}, verdict=j["status"], reason=j["why"], check={k: c["confirm"]["res"].get(k) for k in ("n", "pf", "netR", "net")} if "confirm" in c else None)
        return b
    al = list(m.exp.values())
    must = [e for e in al if J[e["id"]].get("final") == "holds up"][:60]
    ids = {e["id"] for e in must}
    ex = sorted(must + [e for e in reversed(al) if e["id"] not in ids][:400 - len(must)], key=lambda e: e["at"], reverse=True)
    fin = Counter(J[e["id"]]["final"] for e in rr)
    write("experiments", {"at": at, "source": SRC, "total": len(al), "relations": len(rr), "strategies": N, "answers": dict(fin), "items": [row(e) for e in ex]})

    looks = [{"id": i, "name": D.name(m.exp[i]["dna"]), "at": c["holdout"]["at"], "n": c["holdout"]["res"]["n"], "netR": c["holdout"]["res"].get("netR", 0), "ok": c["holdout"]["res"]["ok"]} for i, c in m.checks.items() if "holdout" in c]
    fails = Counter(q["label"] for s in skitems for q in s["tests"] if q["must"] and not q["pass"])
    gone = [{"id": e["id"], "q": e["q"], "was": e["res"]["diff"], "then": m.checks[e["id"]]["confirm"]["res"]["diff"], "p": e["res"]["p"]} for e in rr
            if "confirm" in m.checks.get(e["id"], {}) and e["res"]["p"] < 0.01 and (m.checks[e["id"]]["confirm"]["res"]["diff"] or 0) * e["res"]["diff"] < 0]
    ran = [e for e in ss if "confirm" in m.checks.get(e["id"], {})]
    write("skeptic", {"at": at, "tries": {"strategies": N, "questions": len(rr)}, "funnel": [{"k": "tried", "n": N}, {"k": "good in 2021-24", "n": len(ran)}, {"k": "good again in 2025 to mid 2026", "n": sum(m.checks[e["id"]]["confirm"]["res"]["ok"] for e in ran)},
          {"k": "went to The Skeptic", "n": len(skitems)}, {"k": "passed its tests", "n": sum(s["alive"] for s in skitems)}, {"k": "held in the sealed months", "n": sum(x["ok"] for x in looks)}, {"k": "stands after counting every try", "n": stat.get("Out-of-Sample Supported", 0)}],
          "brokenBy": [{"test": k, "n": n} for k, n in fails.most_common()], "sealed": {"from": "2026-07-01", "looks": looks, "rule": "one look a family line, only after The Skeptic's tests; every look is logged",
          "caveat": "Other research in this repo has used these months before, so they are fresh for this engine, not for the project."}, "contradictions": gone[:40], "items": skitems})
    write("journal", {"at": at, "total": len(m.journal), "items": [{k: v for k, v in j.items() if k != "key"} for j in reversed(m.journal[-300:])]})

    from .runner import BUDGET, Run
    R = Run(0, log=lambda *a: None)
    Q = sorted(m.queue.values(), key=lambda q: -R.rate(q))
    fam = {}
    for e in al:
        f = fam.setdefault((e["kind"], e["fam"]), {"kind": e["kind"], "family": e["fam"], "tries": 0, "good": 0})
        f["tries"] += 1
        f["good"] += J[e["id"]].get("final") == "holds up" or bool(m.checks.get(e["id"], {}).get("confirm", {}).get("res", {}).get("ok"))
    write("queue", {"at": at, "total": len(Q), "budget": BUDGET, "families": sorted(fam.values(), key=lambda f: -f["tries"]), "needs": [
        {"q": "What happens when NQ sweeps a level and ES does not confirm?", "needs": "ES 5m bars before 2025-04 (the repo has them from 2025-04-14 only)"},
        {"q": "Do footprint, delta and order book signals add anything?", "needs": "years of tick and depth data (the repo has 82 sessions of flow and one day of depth)"},
        {"q": "Do Treasury yields or the big tech names lead NQ?", "needs": "futures data for ZN and a licensed source for single stocks"}],
        "items": [{"id": q["hash"], "kind": q["kind"], "family": q["fam"], "q": q["q"], "why": q["why"], "priority": round(R.rate(q), 2), "parents": q["parents"], "at": q["at"]} for q in Q[:60]]})
    write("graph", graph(m, J, items, series, art))
    write("golden_exp", golden())
    last = m.runs[-1] if m.runs else None
    write("status", {"at": at, "state": "idle" if last else "never run", "note": "Works in bounded runs (python -m atlaslab run), not all day.", "lastRun": last and {k: last[k] for k in ("id", "at", "end", "secs", "procs", "relations", "strategies", "errors")},
          "counts": {"experiments": len(al), "relations": len(rr), "strategies": N, "queued": len(Q), "runs": len(m.runs), "skeptic": len(skitems), "sealedLooks": len(looks), "statuses": dict(stat), "answers": dict(fin), "marketColumns": t.market},
          "running": [], "next": [{"q": q["q"], "why": q["why"], "family": q["fam"]} for q in Q[:5]], "sessions": {"from": str(t.iso[0]), "to": str(t.iso[-1]), "n": len(t.iso)}, "source": SRC})
    log(f"exported to {OUT}: {len(al)} experiments ({len(rr)} questions, {N} strategies), {dict(stat)}, {dict(fin)}")
    return m, J


def graph(m, J, items, series, art):
    """nodes: setups, features, outcomes, tested ideas, findings; links say what kind of tie it is."""
    nodes, links = {}, []

    def node(id, kind, label, **k):
        nodes.setdefault(id, {"id": id, "kind": kind, "label": label, **k})
        return id
    for e in m.relations():
        j = J[e["id"]]
        if j["final"] != "holds up" and not (j["final"] == "weak" and e["res"]["p"] < 0.005):
            continue
        if sum(n["kind"] == "question" for n in nodes.values()) >= 90:
            break
        o = e["spec"]["outcome"]["f"]
        node(e["id"], "question", e["q"], verdict=j["final"])
        links.append({"a": e["id"], "b": node("o:" + o, "outcome", T.FEATURES[o]["label"]), "kind": "about"})
        for w in e["spec"]["where"]:
            links.append({"a": node("f:" + w["f"], "feature", T.FEATURES.get(w["f"], {}).get("label", w["f"])), "b": e["id"], "kind": "explains" if j["final"] == "holds up" else "maybe"})
        for p in e["parents"]:
            links.append({"a": p, "b": e["id"], "kind": "led to"})
    top = [i for i in items if "skeptic" in i][:50] + [i for i in items if "skeptic" not in i and "equity" in i][:30]
    for i in top:
        k = i["genes"]["setup"]["k"]
        s = node("s:" + k, "setup", D.SETUPS[k][0], earlier=art.get(k, {}).get("n", 0))
        node(i["id"], "strategy", i["name"], verdict=i["status"])
        links.append({"a": s, "b": i["id"], "kind": "part of"})
        for w in i["genes"]["env"]:
            links.append({"a": node("f:" + w["f"], "feature", T.FEATURES.get(w["f"], {}).get("label", w["f"])), "b": i["id"], "kind": "condition"})
        for p in i["parents"]:
            links.append({"a": p, "b": i["id"], "kind": "parent"})
    ids = [i["id"] for i in top if i["id"] in series]
    if len(ids) > 2:
        c = np.corrcoef(np.array([series[i] for i in ids]))
        for a in range(len(ids)):
            for b in range(a):
                if c[a, b] > 0.6 and m.exp[ids[a]]["root"] != m.exp[ids[b]]["root"]:
                    links.append({"a": ids[b], "b": ids[a], "kind": "same thing", "corr": round(float(c[a, b]), 2)})
    links = [x for x in links if x["a"] in nodes and x["b"] in nodes]
    return {"at": now(), "nodes": list(nodes.values()), "links": links}


def golden():
    """a small made-up table and the exact answers, so the browser engine and this one can be pinned to each other."""
    u = relate.mulberry32(11, 900).reshape(3, 300)
    a = np.round(u[0] * 2 - 1, 3)
    b = np.floor(u[1] * 5) + 1
    y = np.round(u[2] - 0.5 + 0.25 * (a > 0.4), 3)
    a[::37] = np.nan
    iso = np.array([f"{2021 + i // 60}-{1 + i % 60 // 5:02d}-{1 + i % 5:02d}" for i in range(300)])
    cols = {"a": a, "b": b, "y": y}
    specs = [{"id": "g1", "q": "mean", "where": [{"f": "a", "op": ">", "v": 0.4}], "outcome": {"f": "y", "stat": "mean"}},
             {"id": "g2", "q": "prob, two conditions", "where": [{"f": "a", "op": "<=", "v": 0.2}, {"f": "b", "op": "in", "v": [1, 2, 3]}], "outcome": {"f": "y", "stat": "prob", "op": ">", "v": 0}},
             {"id": "g3", "q": "median, dates, by", "where": [{"f": "b", "op": ">=", "v": 3}], "outcome": {"f": "y", "stat": "median"}, "by": "b", "from": "2022-01-01", "to": "2024-12-31"},
             {"id": "g4", "q": "too few", "where": [{"f": "a", "op": ">", "v": 0.95}], "outcome": {"f": "y", "stat": "mean"}}]
    return {"how": (relate.__doc__ or "") + " A by-row counts chosen days only. Compare n, val, base, diff, years to 1e-3; ci and p to 1e-3 with the same random numbers (0.02 with others).",
            "firstRandom": [float(x) for x in relate.mulberry32(7, 4)], "table": {"cols": ["date", "a", "b", "y"], "rows": [[iso[i], None if np.isnan(a[i]) else float(a[i]), float(b[i]), float(y[i])] for i in range(300)]},
            "cases": [{"spec": s, "result": relate.run(s, cols, iso)} for s in specs]}
