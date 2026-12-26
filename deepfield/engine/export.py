"""Memory -> the page's data files (tools/web_public/<app>/data/*.json). A pure read: running it twice gives the same answer."""
from __future__ import annotations

import json
import os
import re
from collections import Counter

import numpy as np

from . import CONFIRM, FORWARD, NAME, OUT, PKG, ROOT, SEARCH
from . import backtest as BT
from . import dna as D
from . import skeptic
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
        out[k] = {"n": len(hit), "last": re.sub(r"[`*]", "", hit[0])[:140] if hit else ""}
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
            elif h and h["n"] < 15:
                o.update(status="Inconclusive", why=f"Passed every open test, but only {h['n']} trades fell in the sealed months from 2026-07: too few to judge.")
            elif h and not h["ok"]:
                o.update(status="Rejected", why=f"Passed every open test, then {h.get('netR', 0):+.1f}R in {h['n']} trades in the sealed months from 2026-07.")
            elif h and dsr >= 0.95:
                o.update(status="Out-of-Sample Supported", why=f"Made money in the sealed months ({h['netR']:+.1f}R in {h['n']}) and still stands after counting all {N:,} tries.")
            elif h:
                o.update(status="Forward Testing", why=f"Made money in the sealed months ({h['netR']:+.1f}R in {h['n']} trades), but among {N:,} tries some always do. Luck test after counting them: {skeptic.score_text(dsr)}. Not proven: it is frozen and only watched on paper from {FORWARD}.")
            else:
                o.update(status="Under Review", why="Passed The Skeptic's tests; its family line has already used its one look at the sealed months.")
            if "holdout-void" in c:
                o["why"] += " This look is void: its family line had already used its one look, so it counts for nothing."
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
        for p in e["parents"]:
            a = m.exp.get(p)
            if o["final"] == "holds up" and a and a["kind"] == "relation" and a["spec"]["outcome"] == e["spec"]["outcome"] and r["ci"][0] <= a["res"]["val"] <= r["ci"][1]:
                o["same"] = p
                o["why"] += f" But it says nothing that {p} did not already say."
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


def flat(r):
    """a strategy's numbers for the page: $ and R on 1 MNQ, costs in."""
    return {"n": r.get("n", 0), **{k: r[k] for k in ("win", "pf", "avgR", "netR", "net", "avgPts", "perWeek", "t", "dd", "ddR", "sharpe", "sortino", "risk", "score") if k in r}}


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
    keep |= {e["id"] for e in [e for e in rank if "confirm" in m.checks.get(e["id"], {})][:50]} | {e["id"] for e in rank[:60]}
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
    order = {"Out-of-Sample Supported": 0, "Forward Testing": 1, "Under Review": 2, "Inconclusive": 3, "Rejected": 4}
    sel = sorted((e for e in ss if e["id"] in keep), key=lambda e: (order[J[e["id"]]["status"]], "skeptic" not in m.checks.get(e["id"], {}), -e["res"]["score"]))
    detail = {e["id"] for e in sel if "skeptic" in m.checks.get(e["id"], {})} | {e["id"] for e in rank[:30]}
    items, series, skitems = [], {}, []
    for e in sel:
        id, r, c, j = e["id"], e["res"], m.checks.get(e["id"], {}), J[e["id"]]
        it = {"id": id, "name": D.name(e["dna"]), "family": e["fam"], "status": j["status"], "why": j["why"], "dna": D.parts(e["dna"]), "genes": e["dna"], "gen": e["gen"], "root": m.line(e),
              "at": e["at"], "change": e.get("change"), "origin": e["why"], "parents": e["parents"], "children": kids.get(id, [])[:40],
              "stats": {k: v for k, v in (("search", flat(r)), *((k, dict(flat(c[k]["res"]), ok=c[k]["res"]["ok"])) for k in ("confirm", "holdout") if k in c))},
              "holmP": j["holm"], "dsr": j.get("dsr"), "known": art.get(e["dna"]["setup"]["k"])}
        if "holdout-void" in c:
            it["stats"]["holdout"]["void"] = c["holdout-void"]["res"]["why"]
        yr = {}
        for y in r.get("years", []) + [y for k in ("confirm", "holdout") if k in c for y in c[k]["res"].get("years", [])]:
            o = yr.setdefault(y["y"], {"y": y["y"], "n": 0, "netR": 0, "net": 0})
            for k in ("n", "netR", "net"):
                o[k] = round(o[k] + y[k], 2)
        it["by"] = {"year": [yr[k] for k in sorted(yr)]}
        if j["status"] == "Forward Testing" and not D.check(e["dna"]):
            f = BT.trades(e["dna"], FORWARD, "2099-12-31")
            it["forward"] = {"since": FORWARD, "n": len(f), "netR": round(float(f["nr"].sum()), 2) if len(f) else 0, "net": round(float(f["usd"].sum())) if len(f) else 0}
        if id in detail and not D.check(e["dna"]):
            z = "2099-12-31" if "holdout" in c else CONFIRM[1] if "confirm" in c else SEARCH[1]
            tr = BT.trades(e["dna"], SEARCH[0], z)
            if len(tr):
                x, d = tr["nr"].to_numpy(), tr["day"].dt.strftime("%Y-%m-%d").to_numpy()
                eq = np.cumsum(x)
                dd = eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]
                it["dd"] = [[a, round(float(b), 1)] for a, b in thin(zip(d, dd), 45)]
                it["equity"] = [[a, round(float(b), 1)] for a, b in thin(zip(d, eq), 90)]
                h = np.histogram(np.clip(x, -1.5, 4), bins=np.arange(-1.5, 4.26, 0.25))[0]
                it["spread"] = {"from": -1.5, "step": 0.25, "n": h.tolist()}
                v = vix[np.searchsorted(t.iso, d)]
                u = tr["usd"].to_numpy()
                it["by"]["regime"] = [{"k": k, "n": int(q.sum()), "netR": round(float(x[q].sum()), 1), "net": round(float(u[q].sum()))} for k, q in ((f"VIX up to {vmed:.0f}", v <= vmed), (f"VIX above {vmed:.0f}", v > vmed))]
                it["examples"] = [{"date": a, "side": "long" if q == 1 else "short", "time": w.strftime("%H:%M"), "r": round(float(b), 2)} for a, q, w, b in zip(d[-6:], tr["side"][-6:], tr["et"][-6:], x[-6:])]
                y = np.zeros(len(t.iso))
                y[np.searchsorted(t.iso, d)] = x
                series[id] = y[T.between(t, *SEARCH)]
        if "skeptic" in c:
            sk = c["skeptic"]["res"]
            h = c.get("holdout", {}).get("res")
            A = skeptic.assessment(sk, j["dsr"], N, c["confirm"]["res"], h, m.used(m.line(e)))
            tests = [{"id": q["id"], "label": q["label"], "name": q["label"], "pass": q["pass"], "must": q["must"], "detail": q["detail"]} for q in sk["tests"]]
            tests.append({"id": "luck", "label": "After counting every try", "name": "After counting every try", "pass": j["dsr"] >= 0.95, "must": True, "detail": f"deflated Sharpe over {N:,} strategies: {skeptic.score_text(j['dsr'])}"})
            it["skeptic"] = {"alive": sk["alive"], "tests": [{k: q[k] for k in ("id", "label", "pass", "must", "detail")} for q in tests], "text": A}
            skitems.append({"id": id, "kind": "strategy", "name": it["name"], "at": c["skeptic"]["at"], "status": j["status"], "why": j["why"], "dsr": j["dsr"], "drop": sk["drop"], "alive": sk["alive"], "tests": tests, **A, "text": A})
        items.append(it)
    stat = Counter(J[e["id"]]["status"] for e in ss)
    write("strategies", {"at": at, "source": SRC, "total": N, "shown": len(items), "statuses": dict(stat), "periods": {"search": SEARCH, "confirm": CONFIRM, "sealed from": "2026-07-01"}, "items": items})

    # ---- experiments: the last 400, the ones that matter first kept
    def row(e):
        j, c = J[e["id"]], m.checks.get(e["id"], {})
        r = {k: v for k, v in e["res"].items() if k not in ("pFine", "verdict")}
        r["pAdj"] = j["holm"]
        f = T.FEATURES.get(e["spec"]["outcome"]["f"], {})
        b = {"id": e["id"], "family": e["fam"], "q": e["q"], "at": e["at"], "why": e["why"], "parents": [p for p in e["parents"]], "parent": e["parents"][0] if e["parents"] else None,
             "follow": [m.exp[k]["q"] for k in kids.get(e["id"], [])[:6]], "rule": e["spec"], "result": r, "verdict": j["final"], "reason": j["why"], "falseAlarm": j["q"], "outcome": f.get("label"), "unit": f.get("unit")}
        if "confirm" in c:
            b["check"] = {k: c["confirm"]["res"][k] for k in ("n", "base", "val", "diff", "p", "shift", "ci")}
        return b
    al = list(m.exp.values())
    must = [e for e in rr if J[e["id"]].get("final") == "holds up" and "same" not in J[e["id"]]][:60]
    ids = {e["id"] for e in must}
    ex = sorted(must + [e for e in reversed(rr) if e["id"] not in ids][:400 - len(must)], key=lambda e: e["at"], reverse=True)
    fin = Counter(J[e["id"]]["final"] for e in rr)
    write("experiments", {"at": at, "source": SRC, "new": sum(J[e["id"]]["final"] == "holds up" and "same" not in J[e["id"]] for e in rr), "total": len(al), "relations": len(rr), "strategies": N, "answers": dict(fin), "note": "The questions; the strategies tried are in strategies.json. `rule` uses the engine's own columns (" + PKG + "/engine/table.py), not the ids of sessions.json.", "items": [row(e) for e in ex]})

    ledger = [{"id": i, "line": m.line(m.exp[i]), "name": D.name(m.exp[i]["dna"]), "at": h["at"], "n": h["res"]["n"], "netR": h["res"].get("netR", 0), "ok": h["res"]["ok"] and not void, "void": bool(void), **({"voidWhy": void} if void else {})} for i, h, void in m.looks()]
    looks = [x for x in ledger if not x["void"]]
    fails = Counter(q["name"] for s in skitems for q in s["tests"] if q["must"] and not q["pass"])
    gone = [{"id": e["id"], "q": e["q"], "was": e["res"]["diff"], "then": m.checks[e["id"]]["confirm"]["res"]["diff"], "p": e["res"]["p"]} for e in rr
            if "confirm" in m.checks.get(e["id"], {}) and e["res"]["p"] < 0.01 and (m.checks[e["id"]]["confirm"]["res"]["diff"] or 0) * e["res"]["diff"] < 0]
    ran = [e for e in ss if "confirm" in m.checks.get(e["id"], {})]
    luck = luck_summary(m)
    lines = lambda f: len({m.line(e) for e in ss if f(m.checks.get(e["id"], {}))})      # noqa: E731
    write("skeptic", {"at": at, "luckWorlds": luck, "familyLines": {"tried": len({m.line(e) for e in ss}), "good in 2021-24": lines(lambda c: "confirm" in c), "good again in 2025 to mid 2026": lines(lambda c: c.get("confirm", {}).get("res", {}).get("ok")),
          "passed The Skeptic": lines(lambda c: c.get("skeptic", {}).get("res", {}).get("alive"))}, "tries": {"strategies": N, "questions": len(rr)}, "funnel": [{"k": "tried", "n": N}, {"k": "good in 2021-24", "n": len(ran)}, {"k": "good again in 2025 to mid 2026", "n": sum(m.checks[e["id"]]["confirm"]["res"]["ok"] for e in ran)},
          {"k": "went to The Skeptic", "n": len(skitems)}, {"k": "passed its tests", "n": sum(s["alive"] for s in skitems)}, {"k": "looked at in the sealed months", "n": len(looks)}, {"k": "held there", "n": sum(x["ok"] for x in looks)}, {"k": "stands after counting every try", "n": stat.get("Out-of-Sample Supported", 0)}],
          "brokenBy": [{"test": k, "n": n} for k, n in fails.most_common()], "sealed": {"from": "2026-07-01", "looks": ledger, "valid": len(looks), "void": len(ledger) - len(looks), "lines": len({x["line"] for x in looks}), "linesHeld": len({x["line"] for x in looks if x["ok"]}), "rule": "one look a family line, only after The Skeptic's tests; the look is booked before it is taken and a second one is refused. Extra looks from the first runs stay listed, marked void",
          "caveat": "Other research in this repo has used these months before, so they are fresh for this engine, not for the project."}, "contradictions": gone[:40], "items": skitems})
    write("journal", {"at": at, "total": len(m.journal), "items": [{**{k: v for k, v in j.items() if k != "key"}, "ref": j["ref"] and {"id": j["ref"], "kind": "strategy" if j["ref"][0] == "S" else "experiment"}} for j in reversed(m.journal[-300:])]})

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
        "items": [{"id": q["hash"], "kind": {"relation": "question"}.get(q["kind"], q["kind"]), "family": q["fam"], "q": q["q"], "why": q["why"], "priority": round(R.rate(q), 2), "parents": q["parents"], "at": q["at"]} for q in Q[:60]]})
    write("graph", graph(m, J, items, series, art))
    last = m.runs[-1] if m.runs else None
    write("status", {"at": at, "app": NAME, "state": "idle" if last else "never run", "note": NAME + " works in bounded runs, not all day.", "lastRun": last and {k: last[k] for k in ("id", "at", "end", "secs", "procs", "relations", "strategies", "errors")},
          "counts": {"experiments": len(al), "relations": len(rr), "strategies": N, "queued": len(Q), "runs": len(m.runs), "skeptic": len(skitems), "sealedLooks": len(looks), "voidLooks": len(ledger) - len(looks), "statuses": dict(stat), "answers": dict(fin), "marketColumns": t.market},
          "running": [], "next": [{"q": q["q"], "why": q["why"], "family": q["fam"]} for q in Q[:5]], "sessions": {"from": str(t.iso[0]), "to": str(t.iso[-1]), "n": len(t.iso)}, "source": SRC})
    log(f"exported to {OUT}: {len(al)} experiments ({len(rr)} questions, {N} strategies), {dict(stat)}, {dict(fin)}")
    return m, J


def luck_summary(m):
    """the whole search replayed in worlds where direction is a coin flip: how often does pure luck look as good as the real thing?"""
    from . import luck
    from .memory import read
    W = read("luck")
    if not W:
        return None
    tag = W[-1]["batch"]
    W = [w for w in W if w["batch"] == tag]
    real = luck.measure(m, W[-1]["upto"])
    out = {"worlds": len(W), "tries": real["strategies"], "how": "Every session's direction is flipped by a coin, then the same engine searches again from nothing with the same budget. One flip a day is shared by all rules, so related rules stay related.", "measures": []}
    for k, lab in luck.LABELS.items():
        v = sorted(w["res"][k] for w in W)
        out["measures"].append({"id": k, "label": lab, "real": real[k], "luckTypical": v[len(v) // 2], "luckBest": v[-1], "p": round((1 + sum(x >= real[k] for x in v)) / (len(v) + 1), 3), "all": v})
    return out


def graph(m, J, items, series, art):
    """nodes: setups, features, outcomes, tested ideas, findings; links say what kind of tie it is."""
    nodes, links, per = {}, [], {}

    def node(id, kind, label, **k):
        nodes.setdefault(id, {"id": id, "type": kind, "label": label, **k})
        return id
    for e in m.relations():
        j = J[e["id"]]
        if "same" in j or j["final"] != "holds up" and not (j["final"] == "weak" and e["res"]["p"] < 0.005):
            continue
        if sum(n["type"] == "experiment" for n in nodes.values()) >= 90:
            break
        o = e["spec"]["outcome"]["f"]
        per[o] = per.get(o, 0) + 1
        if per[o] > 18:                                           # one crowded outcome must not fill the map
            continue
        node(e["id"], "experiment", e["q"], status=j["final"], text=j["why"])
        links.append({"a": e["id"], "b": node("o:" + o, "outcome", T.FEATURES[o]["label"]), "kind": "about"})
        for w in e["spec"]["where"]:
            links.append({"a": node("f:" + w["f"], "feature", T.FEATURES.get(w["f"], {}).get("label", w["f"])), "b": e["id"], "kind": "explains" if j["final"] == "holds up" else "maybe"})
        for p in e["parents"]:
            links.append({"a": p, "b": e["id"], "kind": "led to"})
    top = [i for i in items if "skeptic" in i][:50] + [i for i in items if "skeptic" not in i and "equity" in i][:30]
    for i in top:
        k = i["genes"]["setup"]["k"]
        s = node("s:" + k, "concept", D.SETUPS[k][0], text=f"{art.get(k, {}).get('n', 0)} earlier studies in this repo mention it (docs/TESTED_AND_REJECTED.md).")
        node(i["id"], "strategy", i["name"], status=i["status"], text=i["why"])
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
                if c[a, b] > 0.6 and m.line(m.exp[ids[a]]) != m.line(m.exp[ids[b]]):
                    links.append({"a": ids[b], "b": ids[a], "kind": "same thing", "corr": round(float(c[a, b]), 2)})
    links = [x for x in links if x["a"] in nodes and x["b"] in nodes]
    return {"at": now(), "nodes": list(nodes.values()), "links": links}
