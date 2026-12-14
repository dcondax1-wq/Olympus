#!/usr/bin/env python3
"""Market Intelligence builder (dp-research 2026-12-14, docs/DATAPORT.md): the authorized futures and their inputs, the liquidity
events LIT trades (sweeps), the regimes, the strategies, the research and the outcomes, connected. Repo only, stdlib only.

    python tools/dp/market_build.py            # writes tools/web_public/renaissance/dp/data/market.json
    python tools/dp/market_build.py --check    # exit 1 when the file is not what this script writes now

Inputs: the WAVE 1211 shared trade ledgers (via tools/dp/matrix_build.py: R, $, VIX band, session, exit), the LIT ledger's swept
levels (research/wave1211/lit-autopsy/ledger_*.csv "swept"; names from research/lab/backtest_live.json "pools"), the ES/NQ SMT tag
(only from the first ES bar on: before it the ledger cannot know), data/GEX_1d.csv (the prior session's GEX, used ONLY as terciles
over the trades' own span: an aggregate, never a dealer-positioning claim), data/*.csv coverage (dates only), Research Genome
hypotheses (tools/web_public/renaissance/dp/data/genome.json) that name each node, and the published execution aggregate
(tools/web_public/trading/leaks.json). Futures only (TradingView CME NQ1!/ES1! exports, CBOE index files); never Yahoo, never CFD.
"""
from __future__ import annotations

import bisect
import csv
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (str(ROOT), str(ROOT / "tools"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import common as C  # noqa: E402
import genome_build as G  # noqa: E402
import matrix_build as M  # noqa: E402

NAME = "market"
LIVE = ROOT / "research" / "lab" / "backtest_live.json"
GENOME = C.OUT / "genome.json"
GEX = ROOT / "data" / "GEX_1d.csv"
LIT_FILES = ["lit-autopsy/ledger_2021_25.csv", "lit-autopsy/ledger_12m.csv"]
POOL_GROUPS = [  # (group id, label, code regex)
    ("buildup", "Equal highs / lows (build-up)", r"^bu_"),
    ("asia", "Asia + Tokyo session levels", r"^asia"),
    ("london", "Frankfurt + London levels", r"^lon"),
    ("ny", "NY pre-open + first hour levels", r"^(ny|pre_)"),
    ("prior", "Prior day / week / month", r"^p[dwm][hl]$"),
    ("gaps", "Opening gaps (daily / weekly)", r"^n[dw]og$"),
]
INSTRUMENTS = [  # (id, label, sub, data-file regex, research regex)
    ("NQ", "NQ futures", "CME NQ1! continuous (TradingView export)", r"^data/NQ_", r"\bNQ\b|Nasdaq"),
    ("MNQ", "MNQ micros", "what the bots trade: $2 a point (STRATEGY.md)", r"^data/tv_mnq", r"\bMNQ\b|micro"),
    ("ES", "ES futures", "CME ES1! continuous (TradingView export)", r"^data/ES_", r"\bES\b|\bMES\b|S&P"),
    ("VIX", "VIX / VXN", "CBOE's own index files (regime input)", r"^data/(VIX|VXN|CBOE)", r"\bVIX\b|\bVXN\b|volatility"),
    ("GEX", "GEX / DIX file", "daily gamma-exposure + dark-pool index file", r"^data/GEX_", r"\bGEX\b|gamma|\bDIX\b"),
]
EXITS = [("target", "Target"), ("stop", "Stop"), ("be", "Breakeven"), ("time", "Time / EOD / cut")]


def pool_names():
    d = G.load_json(LIVE, {}) or {}
    names = {}
    for t in d.get("trades") or []:
        for c, n in zip(t.get("swept") or [], t.get("pools") or []):
            names.setdefault(c, n)
    return names


def lit_rows():
    rows, seen = [], set()
    for rel in LIT_FILES:
        for r in M.read_csv(rel):
            if r.get("id") in seen:
                continue
            seen.add(r.get("id"))
            usd, R = M.fnum(r.get("usd")), M.fnum(r.get("R"))
            if usd is None or R is None or not r.get("entry_t"):
                continue
            rows.append({"t": r["entry_t"][:16], "u": usd, "r": R, "sw": [x for x in (r.get("swept") or "").split("+") if x],
                         "smt": r.get("es_nq_smt"), "v": M.fnum(r.get("vix"))})
    rows.sort(key=lambda x: x["t"])
    return rows


def stats(rows):
    a = M.agg([{"u": x["u"], "r": x["r"], "t": x["t"]} for x in rows])
    return a


def gex_series():
    out = []
    try:
        with open(GEX, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                g = M.fnum(r.get("gex"))
                if g is not None and r.get("date"):
                    out.append((r["date"][:10], g))
    except OSError:
        return []
    out.sort()
    return out


def research_for(rx, hyps, limit=6):
    hits = [h for h in hyps if re.search(rx, h.get("text") or "", re.I)]
    return {"n": len(hits), "by": {s: sum(1 for h in hits if h["st"] == s) for s in ("live", "tested", "rejected", "insufficient")},
            "top": [{"id": h["id"], "text": G.short(h["text"], 110), "st": h["st"], "date": h.get("date") or ""} for h in
                    sorted(hits, key=lambda h: (h.get("date") or "", h["id"]), reverse=True)[:limit]], "rx": rx}


def build():
    tr, srcs, basis = M.trades()
    lit = lit_rows()
    names = pool_names()
    genome = G.load_json(GENOME, {}) or {}
    hyps = genome.get("hyps") or []
    cov = M.coverage_matrix()
    files = cov["files"]
    ex = M.execution_matrix()
    nodes, links = [], []

    def node(nid, col, label, sub, **kw):
        n = {"id": nid, "col": col, "label": label, "sub": sub}
        n.update({k: v for k, v in kw.items() if v is not None})
        nodes.append(n)
        return n

    # ---- futures + inputs
    for iid, label, sub, frx, rrx in INSTRUMENTS:
        fs = [f for f in files if re.search(frx, f["file"])]
        node("i:" + iid, "fut", label, sub, files=[{"file": f["file"], "first": f["first"], "last": f["last"], "rows": f["rows"],
                                                     "kind": f["kind"]} for f in fs], research=research_for(rrx, hyps))
    # ---- liquidity events: LIT's swept levels, grouped
    groups = {}
    for gid, label, rx in POOL_GROUPS:
        sel = [x for x in lit if any(re.search(rx, c) for c in x["sw"])]
        levels = {}
        for x in sel:
            for c in x["sw"]:
                if re.search(rx, c):
                    levels.setdefault(c, []).append(x)
        lv = [{"code": c, "name": names.get(c, c), **(stats(v) or {})} for c, v in sorted(levels.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
        groups[gid] = sel
        node("l:" + gid, "liq", label, "levels LIT swept before its entry", stats=stats(sel), levels=lv,
             research=research_for({"buildup": r"equal (highs|lows)|build.?up", "asia": r"\bAsia|Tokyo", "london": r"London|Frankfurt",
                                    "ny": r"\bNY\b|pre.?market|first hour|09:30", "prior": r"prior (day|week|month)|\bPD[HL]\b",
                                    "gaps": r"opening gap|NWOG|NDOG"}[gid], hyps))
        links.append({"a": "i:NQ", "b": "l:" + gid, "n": len(sel), "kind": "trades"})
    # ---- regimes
    for k, label, lo, hi in M.BANDS:
        sel = [t for t in tr if t["b"] == k]
        node("r:" + k, "reg", label, "prior session's VIX close", stats=M.agg(sel),
             research=research_for(r"\bVIX\b|regime|volatility", hyps, 4))
        links.append({"a": "i:VIX", "b": "r:" + k, "n": len(sel), "kind": "trades"})
        for gid in groups:
            n = sum(1 for x in groups[gid] if M.band_of(x["v"]) == k)
            if n:
                links.append({"a": "l:" + gid, "b": "r:" + k, "n": n, "kind": "LIT trades"})
    # ---- strategies
    strat_rx = {"LIT": r"\bLIT\b|Zlarior", "ATLAS EMA": r"ATLAS.*\bEMA\b|\bEMA\b.*ATLAS", "ATLAS MACD": r"MACD",
                "ATLAS NY reclaim": r"NY.?reclaim|S-?R|support"}
    for s, _m, _f, _w in M.LEDGERS:
        sel = [t for t in tr if t["s"] == s]
        if not sel:
            continue
        sid = "s:" + s
        node(sid, "str", s, basis.get(s, ""), stats=M.agg(sel), research=research_for(strat_rx[s], hyps))
        for k, *_ in M.BANDS:
            n = sum(1 for t in sel if t["b"] == k)
            if n:
                links.append({"a": "r:" + k, "b": sid, "n": n, "kind": "trades"})
        for ek, _lab in EXITS:
            sub = [t for t in sel if (t["x"] or "").startswith(ek) or (ek == "time" and (t["x"] or "") not in ("target", "stop", "be"))]
            if sub:
                links.append({"a": sid, "b": "o:" + ek, "n": len(sub), "kind": "trades", "net": round(sum(t["u"] for t in sub))})
    # ---- outcomes
    for ek, label in EXITS:
        sel = [t for t in tr if (t["x"] or "").startswith(ek) or (ek == "time" and (t["x"] or "") not in ("target", "stop", "be"))]
        node("o:" + ek, "out", label, "how the trades ended (backtest ledgers)", stats=M.agg(sel))
    if ex:
        t = ex.get("totals") or {}
        node("o:live", "out", "Live vs backtest", "published leak aggregate (trading/leaks.json)",
             live={"week": ex["cols"][0] if ex.get("cols") else "", "week_net": t.get("week_net"), "live_leaked": t.get("live_leaked"),
                   "live_windfall": t.get("live_windfall"), "live_net": t.get("live_net"), "line": ex.get("line"), "made": ex.get("made"),
                   "buckets": [{"bucket": b, "week": c[0]["usd"] if c[0] else None} for b, c in zip(ex["rows"], ex["cells"])]})
        for s in ("LIT", "ATLAS EMA", "ATLAS MACD", "ATLAS NY reclaim"):
            if any(n["id"] == "s:" + s for n in nodes):
                links.append({"a": "s:" + s, "b": "o:live", "n": 0, "kind": "live account fills are private: aggregate only"})

    # ---- GEX terciles (aggregate of a real file) over the LIT trades' own span
    gs = gex_series()
    gex = None
    if gs and lit:
        dates = [d for d, _ in gs]
        prior = []
        for x in lit:
            i = bisect.bisect_left(dates, x["t"][:10]) - 1       # the prior session's GEX: known before the entry
            prior.append(gs[i][1] if i >= 0 else None)
        vals = sorted(v for v in prior if v is not None)
        if len(vals) >= 30:
            q1, q2 = vals[len(vals) // 3], vals[2 * len(vals) // 3]
            buckets = []
            for lab, f in (("low third", lambda v: v < q1), ("middle third", lambda v: q1 <= v < q2), ("high third", lambda v: v >= q2)):
                sel = [x for x, v in zip(lit, prior) if v is not None and f(v)]
                buckets.append({"label": lab, **(stats(sel) or {"n": 0})})
            gex = {"file": "data/GEX_1d.csv", "first": gs[0][0], "last": gs[-1][0], "matched": len(vals), "unmatched": len(prior) - len(vals),
                   "cut_low": round(q1 / 1e9, 2), "cut_high": round(q2 / 1e9, 2), "unit": "GEX in billions (as the file stores it / 1e9)",
                   "buckets": buckets, "how": "Prior session's GEX from the file, split into thirds over the LIT trades' own span; "
                                              "an association in past trades, not a dealer-positioning claim and not proof."}
    # ---- ES/NQ SMT at the sweep, only where ES bars exist
    es_first = min((f["first"] for f in files if f["file"].startswith("data/ES_")), default="")
    smt = None
    if es_first:
        sel = [x for x in lit if x["t"][:10] >= es_first]
        smt = {"from": es_first, "how": "ES did not take its own swing at the NQ sweep (the ledger's es_nq_smt), counted only from the first ES "
                                        "bar on; before that the ledger cannot know.",
               "rows": [{"label": "ES diverged (SMT)", **(stats([x for x in sel if x["smt"] == "True"]) or {"n": 0})},
                        {"label": "ES swept too", **(stats([x for x in sel if x["smt"] == "False"]) or {"n": 0})}]}
        links.append({"a": "i:ES", "b": "s:LIT", "n": len(sel), "kind": "LIT trades with an ES check (SMT)"})
    links.append({"a": "i:MNQ", "b": "s:LIT", "n": 0, "kind": "execution instrument (no trade count: live fills are private)"})
    links.append({"a": "i:GEX", "b": "s:LIT", "n": gex["matched"] if gex else 0, "kind": "LIT trades matched to a prior-session GEX"})
    for s, *_ in M.LEDGERS[1:]:
        if any(n["id"] == "s:" + s for n in nodes):
            links.append({"a": "i:NQ", "b": "s:" + s, "n": sum(1 for t in tr if t["s"] == s), "kind": "trades (not sweep-tagged)"})

    ids = {n["id"] for n in nodes}
    links = [l for l in links if l["a"] in ids and l["b"] in ids]
    dates = [t["t"][:10] for t in tr] + ([genome.get("asof")] if genome.get("asof") else [])
    doc = {"v": 1, "asof": max(d for d in dates if d) if dates else "", "caution": M.CAUTION,
           "src": srcs + ["research/lab/backtest_live.json", "data/GEX_1d.csv", "data/*.csv", "tools/web_public/renaissance/dp/data/genome.json",
                          "tools/web_public/trading/leaks.json", "STRATEGY.md"],
           "columns": [{"id": "fut", "label": "Futures + inputs"}, {"id": "liq", "label": "Liquidity events"}, {"id": "reg", "label": "Regimes"},
                       {"id": "str", "label": "Strategies"}, {"id": "out", "label": "Outcomes"}],
           "nodes": nodes, "links": links, "gex": gex, "smt": smt, "basis": basis, "lit_trades": len(lit),
           "how": "Widths = trade counts in the WAVE 1211 backtest ledgers (costs in). Liquidity events are LIT's own swept levels; a trade "
                  "can sweep several levels, so the event counts overlap. No dealer positioning is inferred."}
    return doc


if __name__ == "__main__":
    sys.exit(C.main(NAME, build))
