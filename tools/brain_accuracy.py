#!/usr/bin/env python3
"""MARKET BRAIN ACCURACY (night-prometheus round 3, 2026-12-10): how often were the Market Brain's calls right, and is that better
than chance? Never published before (the brain shows "called 9 of 13 right" for one day, nothing over time).

Three records, all scored against what NQ futures actually did (data/NQ_5m.csv: TradingView NQ1! + NinjaTrader bars):
  LIVE     every finished session since the brain went live (2026-12-02 ET) to the last bar in data/
  REPLAY   the same graders on the sessions before it (default 2026-10-01 ..): each call is re-made exactly as the hub would have
           made it that morning / the evening before (the hub graders cut the bars there and fit on earlier days only)
  RECORD   each hub's own long walk-forward score (2021/22-25, 2026 Jan-Jun, 2026 Jul-Nov) from its published file
A call counts only where the phone counts it (tools/hubs/grade_all.py: the day-plan yes/no and range pieces with proven edge,
the liquidity draw, the other-markets 80% range band, each news release's 80% move band at 15 / 60 min). Its chance line:
  yes/no call          a coin flip: 50%
  middle-half range    a random middle half catches 50%
  80% band             an honest 80% band holds 80% (a "beat" here means the band is too wide, not that the brain is clever)
Per record: right / calls, hit rate, Wilson 95% interval, the chance line, and "hits above chance" with a z score (normal
approximation of the sum of per-call chances). Direction (up or down day) is not a call the brain makes: the other-markets hub
shows a lean it never counts; it is scored here separately as a coin flip.

    python -X utf8 tools/brain_accuracy.py                  grade (cached per day), write the lane JSON + research write-up
    python -X utf8 tools/brain_accuracy.py --from 2026-11-02 --workers 2 --print
    python -X utf8 tools/brain_accuracy.py --no-grade       re-render from the cache only

Read-only on data and models; writes tools/web_public/aegis/data/brainacc.json, research/aegis/brainacc/{BRAINACC.md,
brainacc_full.json} and a per-day cache (research/runs/_cache/brainacc/, git-ignored). Stdlib + the hubs' own code.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUBS = os.path.join(ROOT, "tools", "hubs")
for p in (HUBS, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

SITE_OUT = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "brainacc.json")
RESEARCH = os.path.join(ROOT, "research", "aegis", "brainacc")
CACHE = os.path.join(ROOT, "research", "runs", "_cache", "brainacc")
HUB_FILES = {h: os.path.join(ROOT, "tools", "web_public", "nq", "hubs", f"{h}.json") for h in ("dayplan", "liquidity", "intermarket", "news")}
DAYPLAN_SCORE = os.path.join(ROOT, "research", "dayplan", "score.json")
PUBLISHED = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "scores.json")
LIVE_FROM = "2026-12-02"          # brain-live landed 2026-12-02 (commit 10934546a); its first scores.json row is that day
REPLAY_FROM = "2026-10-01"
GRADER_VERSION = 1                # bump to invalidate the per-day cache when the record shape changes
TITLES = {"dayplan": "Day plan", "liquidity": "Liquidity", "intermarket": "Other markets", "news": "News"}
CHANCE_WORDS = {"yesno": "coin flip 50%", "half": "middle half 50%", "band80": "stated 80%"}


# ------------------------------------------------------------------------------------------------ math
def wilson(k: int, n: int, z: float = 1.96) -> tuple:
    """Wilson score interval for k successes out of n (0..1). n = 0 -> (0, 1)."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def vs_chance(calls: list) -> dict:
    """calls = [{hit, p0}] -> right, n, rate, Wilson CI, expected by chance, z (normal approx. of a sum of Bernoulli(p0))."""
    n = len(calls)
    k = sum(1 for c in calls if c["hit"])
    exp = sum(c["p0"] for c in calls)
    var = sum(c["p0"] * (1 - c["p0"]) for c in calls)
    lo, hi = wilson(k, n)
    z = (k - exp) / math.sqrt(var) if var > 0 else 0.0
    return {"right": k, "n": n, "rate": k / n if n else None, "lo": lo, "hi": hi, "chance": exp / n if n else None,
            "expected": exp, "z": z, "p_one_sided": 0.5 * math.erfc(z / math.sqrt(2)) if n else None}


def verdict_word(s: dict, min_n: int = 30) -> str:
    if not s["n"]:
        return "no calls"
    if s["n"] < min_n:
        return f"too few calls to judge (n {s['n']} < {min_n})"
    if s["z"] >= 1.96:
        return "better than chance"
    if s["z"] <= -1.96:
        return "worse than chance"
    return "not distinguishable from chance"


def _pct(x, d=0):
    return "-" if x is None else f"{x * 100:.{d}f}%"


# ------------------------------------------------------------------------------------------------ grading one day
def calls_of_day(day: str, parts: dict, edge: dict | None) -> list:
    """The day's counted calls (exactly grade_all's items) with the chance line; + 'shown, not counted' rows (counted False)."""
    out = []

    def add(hub, name, call, got, hit, kind, counted=True, extra=None):
        r = {"day": day, "hub": hub, "name": name, "call": call, "got": got, "hit": bool(hit), "kind": kind,
             "p0": 0.8 if kind == "band80" else 0.5, "counted": counted}
        r.update(extra or {})
        out.append(r)

    g = parts.get("dayplan") or {}
    for key, p in (g.get("pieces") or {}).items():
        if not isinstance(p, dict) or "skip" in p or p.get("hit") is None:
            continue
        counted = p.get("edge") is not False and (edge is None or bool(edge.get(key)))
        if isinstance(p.get("q"), list) and len(p["q"]) == 3:
            add("dayplan", p.get("name"), f"{round(p['q'][0])}-{round(p['q'][2])} pts", f"{round(p['y'])} pts", p["hit"], "half", counted,
                {"piece": key})
        elif isinstance(p.get("p"), (int, float)):
            yes = p["p"] >= 0.5
            extra = {"piece": key}
            if isinstance(p.get("base"), (int, float)):
                extra["usual_hit"] = bool((p["base"] >= 0.5) == (p.get("y") == 1))
            add("dayplan", p.get("name"), f"{'yes' if yes else 'no'} ({round(p['p'] * 100)}%)", "yes" if p.get("y") == 1 else "no",
                p["hit"], "yesno", counted, extra)
    g = parts.get("liquidity") or {}
    d = g.get("draw")
    if isinstance(d, dict) and d.get("reached") is not None and isinstance(d.get("p"), (int, float)):
        yes = d["p"] >= 0.5
        add("liquidity", f"Draw to {d.get('name')}", f"{'reached' if yes else 'not reached'} ({round(d['p'] * 100)}%)",
            "reached" if d["reached"] else "not reached", bool(d["reached"]) == yes, "yesno")
    g = parts.get("intermarket") or {}
    band = g.get("range_band")
    if isinstance(band, list) and len(band) == 2 and g.get("range_in_band") is not None:
        add("intermarket", "Day range in its 80% band", f"{round(band[0])}-{round(band[1])} pts", f"{round(g.get('range_actual') or 0)} pts",
            g["range_in_band"], "band80")
    if g.get("dir_hit") is not None:
        add("intermarket", "Direction lean (shown, never counted)", "up" if (g.get("pup") or 0) > 0.5 else "down",
            "up" if g.get("up") else "down", g["dir_hit"], "yesno", False, {"direction": True})
    g = parts.get("news") or {}
    for e in g.get("events") or []:
        for h in (15, 60):
            b = e.get(f"h{h}")
            if isinstance(b, dict) and b.get("in80") is not None:
                add("news", f"{e.get('name')}: {h}-min run", f"under {round(b.get('p80') or 0)} pts", f"{round(b.get('real') or 0)} pts",
                    b["in80"], "band80")
    return out


def _edge() -> dict | None:
    try:
        with open(DAYPLAN_SCORE, encoding="utf-8") as fh:
            return {k: v.get("edge", False) for k, v in json.load(fh).items()}
    except Exception:  # noqa: BLE001
        return None


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if hasattr(o, "item"):
        try:
            return o.item()
        except Exception:  # noqa: BLE001
            return str(o)
    if isinstance(o, (dt.date, dt.datetime)):
        return o.isoformat()
    return o


def grade_day(day: str) -> dict:
    """Run the four hub graders on one finished session (grade_all's own _run + combine) -> {day, calls, phone, errors}."""
    import grade_all as GA
    parts, errors = {}, {}
    for hid in ("dayplan", "intermarket", "liquidity", "news"):
        try:
            parts[hid] = _jsonable(GA._run(hid, day)[0])
        except Exception as e:  # noqa: BLE001 - one hub failing is a note, not a crash
            parts[hid] = {"error": f"{e.__class__.__name__}: {str(e)[:80]}"}
        if isinstance(parts[hid], dict) and parts[hid].get("error"):
            errors[hid] = str(parts[hid]["error"])[:100]
    phone = GA.combine(day, parts)
    return {"v": GRADER_VERSION, "day": day, "parts": parts, "phone": {"right": phone["right"], "calls": phone["calls"]}, "errors": errors}


def with_calls(doc: dict, edge: dict | None = None) -> dict:
    """The cached grader output (raw parts) -> + calls (derived here, so a scoring fix never needs a re-grade)."""
    parts = {k: v for k, v in (doc.get("parts") or {}).items() if k not in (doc.get("errors") or {})}
    return dict(doc, calls=calls_of_day(doc["day"], parts, edge if edge is not None else _edge()))


def _cached(day: str, cache: str) -> dict | None:
    p = os.path.join(cache, f"{day}.json")
    try:
        with open(p, encoding="utf-8") as fh:
            doc = json.load(fh)
        return doc if doc.get("v") == GRADER_VERSION else None
    except Exception:  # noqa: BLE001
        return None


def _store(doc: dict, cache: str) -> None:
    os.makedirs(cache, exist_ok=True)
    p = os.path.join(cache, f"{doc['day']}.json")
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    os.replace(p + ".tmp", p)


def sessions(start: str, end: str | None = None) -> list:
    """Finished sessions in data/ (the day plan's own day table: an RTH range exists) between start and end."""
    import dayplan_model as M
    full = M.day_table(M.load_bars())
    done = full[full["y_rth_rng"].notna()]
    days = [d.isoformat() for d in done["day"]]
    return [d for d in days if d >= start and (end is None or d <= end)]


def grade_days(days: list, cache: str = CACHE, workers: int = 3, log=print, grade=None) -> list:
    """Per-day docs, cached; missing days graded in `workers` processes (each ~45-80 s)."""
    grade = grade or grade_day
    docs, todo = {}, []
    for d in days:
        c = _cached(d, cache)
        if c is not None:
            docs[d] = c
        else:
            todo.append(d)
    if todo:
        log(f"brain accuracy: grading {len(todo)} session(s) ({len(docs)} cached), {workers} worker(s)")
        t0 = time.time()
        if workers > 1 and len(todo) > 1 and grade is grade_day:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=workers) as ex:
                for doc in ex.map(grade, todo):
                    _store(doc, cache)
                    docs[doc["day"]] = doc
                    log(f"  {doc['day']}: phone count {doc['phone']['right']} of {doc['phone']['calls']} ({time.time() - t0:.0f}s)")
        else:
            for d in todo:
                doc = grade(d)
                _store(doc, cache)
                docs[d] = doc
    edge = _edge()
    return [with_calls(docs[d], edge) for d in days if d in docs]


# ------------------------------------------------------------------------------------------------ long walk-forward record
def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def record_rows(hub_files: dict = HUB_FILES, dayplan_score: str = DAYPLAN_SCORE) -> list:
    """Each hub's own walk-forward out-of-sample record by span -> rows {hub, what, span, right, n, chance, naive?}."""
    rows = []
    sc = _load(dayplan_score) or {}
    spans = []
    for v in sc.values():
        for s in (v.get("spans") or {}):
            if s not in spans:
                spans.append(s)
    for s in spans:
        k = n = kb = 0
        hk = hn = 0
        for v in sc.values():
            x = (v.get("spans") or {}).get(s)
            if not v.get("edge") or not x:
                continue
            if v.get("kind") == "bin" and x.get("hit") is not None:
                k += round(x["hit"] * x["n"])
                kb += round(x["hit_base"] * x["n"])
                n += x["n"]
            elif v.get("kind") == "range" and x.get("cover") is not None:
                hk += round(x["cover"] * x["n"])
                hn += x["n"]
        if n:
            rows.append({"hub": "dayplan", "what": "yes/no pieces with edge", "span": s, "right": k, "n": n, "p0": 0.5,
                         "naive": kb / n, "naive_what": "always the usual answer"})
        if hn:
            rows.append({"hub": "dayplan", "what": "RTH range inside its middle half", "span": s, "right": hk, "n": hn, "p0": 0.5})
    liq = _load(hub_files.get("liquidity", "")) or {}
    for s, x in (liq.get("draw_score") or {}).items():
        if s == "all" or not x.get("tries"):
            continue
        rows.append({"hub": "liquidity", "what": "named draw level reached", "span": s, "right": x["hits"], "n": x["tries"],
                     "p0": float(x.get("said") or 0.5), "chance_what": "the model's own stated chance",
                     "naive": x["base_hits"] / x["base_tries"] if x.get("base_tries") else None, "naive_what": "nearest-level pick"})
    im = _load(hub_files.get("intermarket", "")) or {}
    for s, x in ((im.get("score") or {}).get("by_span") or {}).items():
        n = int(x.get("n") or 0)
        if not n:
            continue
        rows.append({"hub": "intermarket", "what": "day range inside its 80% band", "span": s, "right": round(x["range_cov80"] * n), "n": n, "p0": 0.8})
        rows.append({"hub": "intermarket", "what": "direction lean (shown, never counted)", "span": s, "right": round(x["dir_hit"] * n), "n": n,
                     "p0": 0.5, "naive": x.get("dir_base_hit"), "naive_what": "always up", "direction": True})
    nw = _load(hub_files.get("news", "")) or {}
    for h, x in ((nw.get("score") or {}).get("by_h") or {}).items():
        if x.get("n"):
            rows.append({"hub": "news", "what": f"80% move band held at {h} min", "span": "2021-11..2026-11", "right": x["in80"], "n": x["n"],
                         "p0": 0.8, "naive": x["naive80"] / x["naive_n"] if x.get("naive_n") else None,
                         "naive_what": "a plain-day band at the same clock time"})
    for r in rows:
        s = vs_chance([{"hit": True, "p0": r["p0"]}] * r["right"] + [{"hit": False, "p0": r["p0"]}] * (r["n"] - r["right"]))
        r.update({"rate": s["rate"], "lo": s["lo"], "hi": s["hi"], "z": s["z"]})
    return rows


# ------------------------------------------------------------------------------------------------ the report
def summarize(docs: list, live_from: str = LIVE_FROM) -> dict:
    live = [c for d in docs if d["day"] >= live_from for c in d["calls"]]
    rep = [c for d in docs if d["day"] < live_from for c in d["calls"]]
    out = {}
    for name, calls in (("live", live), ("replay", rep)):
        cnt = [c for c in calls if c["counted"]]
        blk = {"all": vs_chance(cnt), "days": sorted({c["day"] for c in calls}),
               "by_hub": {h: vs_chance([c for c in cnt if c["hub"] == h]) for h in TITLES},
               "by_kind": {k: vs_chance([c for c in cnt if c["kind"] == k]) for k in CHANCE_WORDS},
               "direction": vs_chance([c for c in calls if c.get("direction")]),
               "not_counted": vs_chance([c for c in calls if not c["counted"] and not c.get("direction")])}
        yn = [c for c in cnt if "usual_hit" in c]
        blk["dayplan_usual"] = {"n": len(yn), "brain": sum(c["hit"] for c in yn), "usual": sum(c["usual_hit"] for c in yn)}
        out[name] = blk
    days = [d["day"] for d in docs]
    out["phone"] = {d["day"]: d["phone"] for d in docs}
    out["session"] = {d["day"]: (lambda v: [v["right"], round(v["expected"], 2)])(vs_chance([c for c in d["calls"] if c["counted"]]))
                      for d in docs}
    out["mismatch"] = [d["day"] for d in docs
                       if (sum(1 for c in d["calls"] if c["counted"]), sum(1 for c in d["calls"] if c["counted"] and c["hit"]))
                       != (d["phone"]["calls"], d["phone"]["right"])]
    out["errors"] = {d["day"]: d["errors"] for d in docs if d.get("errors")}
    out["span"] = [days[0], days[-1]] if days else []
    return out


def _span_txt(days: list) -> str:
    return f"{days[0]}..{days[-1]} ({len(days)} session{'s' if len(days) != 1 else ''})" if days else "none"


def site_json(S: dict, rec: list, published: dict | None, generated: str) -> dict:
    L, R = S["live"], S["replay"]
    la, ra = L["all"], R["all"]
    n_live_days = len(L["days"])
    cards = [
        {"label": f"Live since {LIVE_FROM[5:].replace('-', '/')} ({n_live_days} session{'s' if n_live_days != 1 else ''})",
         "value": f"{la['right']} of {la['n']} right ({_pct(la['rate'])})" if la["n"] else "no calls yet",
         "note": (f"95% range {_pct(la['lo'])}-{_pct(la['hi'])}; chance would get {la['expected']:.1f} ({_pct(la['chance'])}). "
                  f"{verdict_word(la).capitalize()}.") if la["n"] else "no finished session since the brain went live",
         "level": "info" if la["n"] < 30 else ("ok" if la["z"] >= 1.96 else "warn")},
        {"label": f"Replay {R['days'][0][5:] if R['days'] else ''}..{R['days'][-1][5:] if R['days'] else ''} ({len(R['days'])} sessions)",
         "value": f"{ra['right']} of {ra['n']} right ({_pct(ra['rate'])})" if ra["n"] else "-",
         "note": (f"95% range {_pct(ra['lo'])}-{_pct(ra['hi'])}; chance {_pct(ra['chance'])} ({ra['expected']:.0f} calls); "
                  f"{verdict_word(ra)} (z {ra['z']:+.1f}). Calls re-made as of each morning by the same code.") if ra["n"] else "",
         "level": "ok" if ra["n"] >= 30 and ra["z"] >= 1.96 else ("bad" if ra["n"] >= 30 and ra["z"] <= -1.96 else "warn")},
    ]
    yn = R["by_kind"]["yesno"]
    if yn["n"]:
        u = R["dayplan_usual"]
        cards.append({"label": "Yes/no calls, replay", "value": f"{_pct(yn['rate'])} vs coin flip 50%",
                      "note": f"n {yn['n']}, 95% range {_pct(yn['lo'])}-{_pct(yn['hi'])}"
                              + (f"; day plan {u['brain']} right vs {u['usual']} for always-the-usual-answer (n {u['n']})" if u["n"] else ""),
                      "level": "ok" if yn["z"] >= 1.96 else "warn"})
    bd = R["by_kind"]["band80"]
    if bd["n"]:
        cards.append({"label": "80% bands held, replay", "value": f"{_pct(bd['rate'])} vs stated 80%",
                      "note": f"n {bd['n']} (news + other-markets range), 95% range {_pct(bd['lo'])}-{_pct(bd['hi'])}: "
                              + ("honest" if bd["lo"] <= 0.8 <= bd["hi"] else ("too wide" if bd["lo"] > 0.8 else "too narrow")),
                      "level": "ok" if bd["lo"] <= 0.8 <= bd["hi"] else "warn"})
    dp = [r for r in rec if r["hub"] == "dayplan" and r["what"].startswith("yes/no")]
    if dp:
        last = dp[-1]
        cards.append({"label": f"Day plan yes/no, walk-forward {last['span']}", "value": f"{_pct(last['rate'])} vs {_pct(last.get('naive'))} usual answer",
                      "note": f"n {last['n']}, 95% range {_pct(last['lo'])}-{_pct(last['hi'])}; coin flip 50%. "
                              + "; ".join(f"{r['span']} {_pct(r['rate'])}" for r in dp[:-1]),
                      "level": "ok" if last["lo"] > max(0.5, last.get("naive") or 0) else "warn"})
    dr = [r for r in rec if r.get("direction")]
    dl = R["direction"]
    cards.append({"label": "Up or down day", "value": "not predicted",
                  "note": "The brain makes no direction call. The other-markets lean it shows (never counted): "
                          + (f"replay {dl['right']} of {dl['n']} ({_pct(dl['rate'])}); " if dl["n"] else "")
                          + "; ".join(f"{r['span']} {_pct(r['rate'])} vs {_pct(r.get('naive'))} always-up" for r in dr[-2:]) + ": a coin flip.",
                  "level": "info"})
    if published and published.get("days"):
        pd_ = published["days"]
        cards.append({"label": "Published so far (scores.json)", "value": f"{published.get('right')} of {published.get('calls')}",
                      "note": f"{len(pd_)} day(s) on the phone's record: {', '.join(d['day'] for d in pd_)}. This lane re-grades every session.",
                      "level": "info"})
    hub_rows = []
    for name, blk in (("Live", L), ("Replay", R)):
        for h, t in TITLES.items():
            s = blk["by_hub"][h]
            if s["n"]:
                hub_rows.append([name, t, f"{s['right']} / {s['n']}", _pct(s["rate"]), f"{_pct(s['lo'])}-{_pct(s['hi'])}", _pct(s["chance"]),
                                 f"{s['right'] - s['expected']:+.1f}", verdict_word(s)])
        s = blk["all"]
        if s["n"]:
            hub_rows.append([name, "ALL counted calls", f"{s['right']} / {s['n']}", _pct(s["rate"]), f"{_pct(s['lo'])}-{_pct(s['hi'])}",
                             _pct(s["chance"]), f"{s['right'] - s['expected']:+.1f}", verdict_word(s)])
    kind_rows = []
    for name, blk in (("Live", L), ("Replay", R)):
        for k, w in CHANCE_WORDS.items():
            s = blk["by_kind"][k]
            if s["n"]:
                kind_rows.append([name, w, f"{s['right']} / {s['n']}", _pct(s["rate"]), f"{_pct(s['lo'])}-{_pct(s['hi'])}", f"{s['z']:+.1f}", verdict_word(s)])
        s = blk["not_counted"]
        if s["n"]:
            kind_rows.append([name, "day-plan pieces shown without edge (not counted)", f"{s['right']} / {s['n']}", _pct(s["rate"]),
                              f"{_pct(s['lo'])}-{_pct(s['hi'])}", f"{s['z']:+.1f}", verdict_word(s)])
    rec_rows = [[TITLES[r["hub"]], r["what"], r["span"], f"{r['right']} / {r['n']}", _pct(r["rate"]), f"{_pct(r['lo'])}-{_pct(r['hi'])}",
                 _pct(r["p0"]) + (" (model said)" if r.get("chance_what") else ""),
                 "-" if r.get("naive") is None else f"{_pct(r['naive'])} {r.get('naive_what', '')}".strip()] for r in rec]
    findings = [
        {"text": f"Live record since the brain went live ({LIVE_FROM}): {la['right']} of {la['n']} counted calls right over "
                 f"{_span_txt(L['days'])}, vs {la['expected']:.1f} a chance guesser would get. With this few calls the 95% range "
                 f"({_pct(la['lo'])}-{_pct(la['hi'])}) is too wide to say anything; telling 60% from 50% (+-7 points) takes ~200 calls, "
                 "about 15 sessions. The cloud's bars end at the last PC push, so later days are not graded yet.",
         "kind": "evidence"},
        {"text": f"Replay {_span_txt(R['days'])}: every hub grader re-makes the call exactly as of that morning (bars cut at the call time, "
                 f"models fit on earlier days only) and scores it on what NQ did: {ra['right']} of {ra['n']} right ({_pct(ra['rate'])}, "
                 f"95% range {_pct(ra['lo'])}-{_pct(ra['hi'])}) vs {_pct(ra['chance'])} by chance, z {ra['z']:+.1f}: {verdict_word(ra)}. "
                 "Caveat: WHICH day-plan pieces count was decided with data through November, so this replay flatters the day plan a little; "
                 "only the live days are clean.", "kind": "math"},
        {"text": "The phone's 'called X of Y right' mixes two kinds of calls: yes/no and middle-half calls (chance 50%) and 80% bands "
                 "(an honest band holds 80%). A day with many news bands looks good without any skill, so this lane scores each call "
                 "against its own chance line and adds them up (expected hits = sum of the chance lines).", "kind": "math"},
        {"text": "Direction: no hub forecasts an up or down day. The other-markets hub shows a direction lean that it never counts; its "
                 "walk-forward record is a coin flip (" + "; ".join(f"{r['span']} {_pct(r['rate'])}, n {r['n']}" for r in dr) + ").",
         "kind": "evidence"},
        {"text": "Inputs: NQ outcomes from data/NQ_5m.csv (TradingView NQ1! + NinjaTrader futures bars). The other-markets hub also reads "
                 "ES futures and the CBOE VIX / VXN closes as INPUTS (existing hub code); nothing here uses CFD or Yahoo data.",
         "kind": "evidence"},
    ]
    sess = S.get("session") or {}
    live_d = [r - e for d_, (r, e) in sess.items() if d_ >= LIVE_FROM]
    rep_d = [r - e for d_, (r, e) in sess.items() if d_ < LIVE_FROM]
    if live_d and rep_d:
        worst = max(live_d)
        share = sum(1 for x in rep_d if x <= worst) / len(rep_d)
        findings.append({"text": f"Are the live days just bad luck? Live sessions scored {', '.join(f'{x:+.1f}' for x in live_d)} calls against "
                                 f"chance. In the replay {sum(1 for x in rep_d if x <= worst)} of {len(rep_d)} sessions ({_pct(share)}) were "
                                 f"that bad or worse, so {len(live_d)} such session(s) in a row happen about "
                                 f"{_pct(share ** len(live_d), 1)} of the time with the replay's skill: "
                                 + ("unusual for the replay's skill (which the piece selection flatters a little): watch the next "
                                    "sessions; nothing to switch off on 2 days." if share ** len(live_d) < 0.05 else "not unusual yet."),
                         "kind": "math"})
    lq = [r for r in rec if r["hub"] == "liquidity" and r.get("naive") is not None]
    yu = R["dayplan_usual"]
    if lq or yu["n"]:
        findings.append({"text": "A coin flip is a low bar. Day plan yes/no calls vs always-the-usual-answer: "
                                 + (f"replay {yu['brain']} vs {yu['usual']} right of {yu['n']}" if yu["n"] else "no replay calls")
                                 + "; walk-forward 2026 Jul-Nov " + next((f"{_pct(r['rate'])} vs {_pct(r['naive'])}" for r in rec
                                                                          if r["hub"] == "dayplan" and r["span"] == "2026 Jul-Nov" and r.get("naive")), "-")
                                 + ": real skill. The liquidity draw is NOT better than simply picking the nearest level ("
                                 + "; ".join(f"{r['span']} {_pct(r['rate'])} vs {_pct(r['naive'])}" for r in lq)
                                 + "): its 'better than chance' is the market reaching nearby levels, not the model.", "kind": "evidence"})
    regr = []
    for pdy in (published or {}).get("days") or []:
        mine = S["phone"].get(pdy.get("day"))
        if mine:
            regr.append(f"{pdy['day']}: published {pdy.get('right')} of {pdy.get('calls')}, re-graded {mine['right']} of {mine['calls']}")
    findings.append({"text": "Cross-checks: this lane's count equals tools/hubs/grade_all.py (the phone's own scorer) on "
                             + (f"every one of the {len(S['phone'])} sessions" if not S.get("mismatch") else
                                f"{len(S['phone']) - len(S['mismatch'])} of {len(S['phone'])} sessions (differs on {', '.join(S['mismatch'][:5])})")
                             + (". The phone's published record vs today's re-grade: " + "; ".join(regr) if regr else "")
                             + ". A difference there means the hub code or its data changed since that night (the re-grade uses today's "
                               "code and the bars as they are now).", "kind": "evidence"})
    if S.get("errors"):
        findings.append({"text": "Graders that failed on some days (counted nothing there): "
                                 + "; ".join(f"{d}: {', '.join(f'{h} ({e[:50]})' for h, e in v.items())}" for d, v in list(S["errors"].items())[:6]),
                         "kind": "unverified"})
    good = ra["n"] >= 30 and ra["z"] >= 1.96
    head = (f"Market Brain since it went live: {la['right']} of {la['n']} calls right in {n_live_days} session(s) (chance ~{la['expected']:.0f}), "
            f"too few to judge; "
            f"replayed over {len(R['days'])} sessions it got {_pct(ra['rate'])} vs {_pct(ra['chance'])} by chance"
            f" ({'better than chance' if good else verdict_word(ra)}).")
    return {"v": 1, "lane": "brainacc", "title": "Market Brain accuracy", "generated": generated, "status": "done" if ra["n"] >= 30 else "partial",
            "headline": head,
            "verdict": ("LIVE: TOO EARLY (n " + str(la["n"]) + "); REPLAY: " + verdict_word(ra).upper()),
            "cards": cards,
            "tables": [{"title": "Counted calls by hub (live = since the brain went live; replay = re-made as of each morning)",
                        "columns": ["Record", "Hub", "Right / calls", "Hit rate", "95% range", "Chance", "Hits above chance", "Verdict"], "rows": hub_rows},
                       {"title": "By kind of call (each against its own chance line)",
                        "columns": ["Record", "Kind (chance line)", "Right / calls", "Hit rate", "95% range", "z", "Verdict"], "rows": kind_rows},
                       {"title": "Each hub's own walk-forward record (out of sample, monthly refit; from its published file)",
                        "columns": ["Hub", "Call", "Span", "Right / n", "Hit rate", "95% range", "Chance line", "Naive guess"], "rows": rec_rows}],
            "findings": findings,
            "next": ["Re-run after every PC push (bars in data/ end at the last push): the live record grows ~13 calls a session; ~3 weeks gives "
                     "a first verdict.",
                     "Show the phone's day score against its chance line (e.g. '9 of 13, chance 8') so a news-heavy day does not look like skill.",
                     "Freeze which day-plan pieces count (score.json edge flags) so the live record cannot be re-selected after the fact."],
            "files": [p for p in ("research/aegis/brainacc/BRAINACC.md", "research/aegis/brainacc/brainacc_full.json", "tools/brain_accuracy.py",
                                  "tools/hubs/grade_all.py", "research/dayplan/score.json") if os.path.exists(os.path.join(ROOT, p))]}


def report_md(site: dict, S: dict, docs: list) -> str:
    L = [f"# Market Brain accuracy ({site['generated'][:10]})", "", site["headline"], "", f"Verdict: **{site['verdict']}**", "",
         "How: `tools/brain_accuracy.py` runs the hubs' own graders (`tools/hubs/grade_all.py`: day plan, liquidity, other markets, "
         "news) on each finished session. Each grader re-makes the call as of that morning / the evening before and scores it on "
         "what NQ futures did. Only the calls the phone counts are counted; each is set against its own chance line (yes/no and "
         "middle-half: 50%; 80% bands: 80%). Interval = Wilson 95%; z = (hits - expected by chance) / sd.", ""]
    for c in site["cards"]:
        L.append(f"- **{c['label']}**: {c['value']}. {c['note']}")
    for tb in site["tables"]:
        L += ["", f"## {tb['title']}", "", "| " + " | ".join(tb["columns"]) + " |", "|" + "---|" * len(tb["columns"])]
        L += ["| " + " | ".join(str(x) for x in r) + " |" for r in tb["rows"]]
    L += ["", "## Per session (counted calls)", "", "| Session | Right / calls | Chance would get | Phone's own count | Live? |", "|---|---|---|---|---|"]
    for d in docs:
        cnt = [c for c in d["calls"] if c["counted"]]
        s = vs_chance(cnt)
        L.append(f"| {d['day']} | {s['right']} / {s['n']} | {s['expected']:.1f} | {d['phone']['right']} / {d['phone']['calls']} | "
                 f"{'live' if d['day'] >= LIVE_FROM else 'replay'} |")
    L += ["", "## Findings", ""] + [f"- [{f['kind']}] {f['text']}" for f in site["findings"]]
    L += ["", "## Next", ""] + [f"- {x}" for x in site["next"]] + [""]
    return "\n".join(L)


def build(start: str = REPLAY_FROM, end: str | None = None, cache: str = CACHE, workers: int = 3, grade: bool = True, log=print,
          days: list | None = None) -> tuple:
    days = days if days is not None else sessions(start, end)
    if grade:
        docs = grade_days(days, cache, workers, log)
    else:
        edge = _edge()
        docs = [with_calls(d, edge) for d in (_cached(x, cache) for x in days) if d]
    S = summarize(docs)
    rec = record_rows()
    gen = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    site = site_json(S, rec, _load(PUBLISHED), gen)
    full = {"v": 1, "generated": gen, "live_from": LIVE_FROM, "summary": S, "record": rec,
            "calls": [c for d in docs for c in d["calls"]], "phone": S["phone"]}
    return site, full, docs, S


def write_all(site: dict, full: dict, docs: list, S: dict, site_path: str = SITE_OUT, research_dir: str = RESEARCH) -> list:
    out = []
    for path, body in ((site_path, json.dumps(site, ensure_ascii=False, separators=(",", ":"))),
                       (os.path.join(research_dir, "brainacc_full.json"), json.dumps(full, ensure_ascii=False, separators=(",", ":"))),
                       (os.path.join(research_dir, "BRAINACC.md"), report_md(site, S, docs))):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        os.replace(path + ".tmp", path)
        out.append(path)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Market Brain accuracy: live since it started + replay + each hub's walk-forward record")
    ap.add_argument("--from", dest="start", default=REPLAY_FROM)
    ap.add_argument("--to", dest="end", default=None)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--cache", default=CACHE)
    ap.add_argument("--no-grade", action="store_true", help="use the per-day cache only")
    ap.add_argument("--out", default=SITE_OUT)
    ap.add_argument("--research-dir", default=RESEARCH)
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    site, full, docs, S = build(a.start, a.end, a.cache, a.workers, not a.no_grade)
    if a.print:
        print(report_md(site, S, docs))
    else:
        for p in write_all(site, full, docs, S, a.out, a.research_dir):
            print("wrote", os.path.relpath(p, ROOT))
    print("BRAIN ACCURACY:", site["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
