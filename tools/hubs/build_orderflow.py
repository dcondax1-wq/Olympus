"""HUB `orderflow` (team "Market Brain", 2026-12-02): the order-flow brain's phone card -> tools/web_public/nq/hubs/orderflow.json.

What it says, from the repo's REAL order-flow days only (tools/hubs/of_brain.py; restore them in a fresh cloud session with
`python tools/of_backfill.py --restore-only`):
  today  = the newest full recorded RTH session read like a market maker: who was in control vs value, where absorption sat,
           unfinished business (poor high / low, prior POC) and what history says about the next session;
  stats  = every tape pattern (absorption, exhaustion, initiative / responsive, delta divergence at sweeps, stacked imbalances,
           CVD vs price) with its 60-minute move vs the same-hour no-pattern baseline, a day-block bootstrap 90 % CI, Holm, verdict;
  score  = every walk-forward call graded by tools/hubs/grade_orderflow.grade (60 min later / next session) vs the naive baseline.
Also writes research/brain-orderflow-2026-12-02/results.json (full tables) when run as a script with --research.
Deterministic (seeded bootstrap, asof = the data's last bar), < 1 min, no account / trade / name.

    python -X utf8 tools/hubs/build_orderflow.py [--out PATH] [--asof YYYY-MM-DD] [--research]
Test: python -X utf8 -m tests.test_hub_orderflow
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import of_brain as B  # noqa: E402
import grade_orderflow as G  # noqa: E402

ROOT = B.ROOT
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "orderflow.json")
RESEARCH = os.path.join(ROOT, "research", "brain-orderflow-2026-12-02", "results.json")
MAX_BYTES = 40_000
NEXT_NAMES = {"N1": "Poor high/low traded through next RTH", "N2": "Prior POC touched next RTH",
              "N3": "Next RTH closes the way of the prior delta"}


def _fmt(x, nd=1, sign=True):
    return ("%+.*f" if sign else "%.*f") % (nd, x)


def empty(asof=None, why="no order-flow days in this checkout (run: python tools/of_backfill.py --restore-only)") -> dict:
    return {"id": "orderflow", "title": "Order-flow brain", "asof": asof or "", "headline": "No order-flow data yet: " + why,
            "today": [], "stats": [], "score": {"hits": 0, "tries": 0, "what": why}, "levels": [],
            "src": "tools/hubs/build_orderflow.py", "method": "real tick order flow, walk-forward"}


def next_history(D: dict, days: list) -> dict:
    """Walk the consecutive RTH sessions: hit rate of N1/N2/N3 vs their naive baselines."""
    acc = {k: {"hits": 0, "tries": 0, "base": 0.0} for k in ("N1", "N2", "N3")}
    reads = {d: B.session_read(D, d) for d in days}
    for a, b in zip(days[:-1], days[1:]):
        prev, nxt = reads[a], reads[b]
        if not prev or not nxt:
            continue
        bl = G.baselines_next(prev, nxt)
        for call in G.next_reads(prev):
            r = acc[call["id"]]
            r["tries"] += 1
            r["hits"] += int(G.score_next(call, nxt))
            r["base"] += bl[call["id"]]
    for r in acc.values():
        r["rate"] = round(r["hits"] / r["tries"], 3) if r["tries"] else None
        r["base_rate"] = round(r["base"] / r["tries"], 3) if r["tries"] else None
    return {"acc": acc, "reads": reads}


def study(D: dict) -> dict:
    calls, F, _ = B.detect(D)
    sig = B.signal_days(F)
    days = sig[B.WARMUP:]
    A = [d for d in days if d < B.SPLIT]
    C = [d for d in days if d >= B.SPLIT]
    rows = {}
    for p in B.ORDER:
        rows[p] = {"all": B.pattern_stats(calls, F, p, days), "disc": B.pattern_stats(calls, F, p, A),
                   "conf": B.pattern_stats(calls, F, p, C)}
    ph = B.holm({p: rows[p]["all"].get("p", 1.0) for p in B.ORDER})
    for p in B.ORDER:
        r = rows[p]
        r["holm"] = ph[p]
        r["verdict"] = B.verdict(r["all"], r["disc"], r["conf"], ph[p])
        r["days_needed"] = B.days_needed(r["all"], len(days))
        hw = (r["all"]["edge_ci"][1] - r["all"]["edge_ci"][0]) / 2 if r["all"].get("n") else None
        r["days_for_5pt"] = int(np.ceil(len(days) * (hw / 5.0) ** 2)) if hw else None
        r["per_day"] = round(r["all"].get("n", 0) / max(1, len(days)), 2)
    # grade every graded-able day with the same grader the nightly job uses
    tot = {"hits": 0, "tries": 0, "base": 0.0}
    tot_conf = {"hits": 0, "tries": 0, "base": 0.0}
    for d in days:
        g = G.grade(d, D, {"calls": calls, "F": F})
        for t in ([tot, tot_conf] if d >= B.SPLIT else [tot]):
            t["hits"] += g.get("hits", 0)
            t["tries"] += g.get("tries", 0)
            t["base"] += g.get("base_hits", 0.0)
    nh = next_history(D, sig)
    return {"calls": calls, "F": F, "sig": sig, "days": days, "A": A, "C": C, "rows": rows, "score": tot,
            "score_conf": tot_conf, "next": nh}


def _verdict_word(r: dict, p: str) -> str:
    v = r["verdict"]
    e = r["all"].get("edge", 0)
    if v == "HINT":
        return "hint, %s" % ("as labelled" if e > 0 else "the OPPOSITE way")
    return v.lower()


def build(asof: str | None = None, root: str | None = None) -> dict:
    D = B.load(root or ROOT, upto=asof)
    if D["bars"].empty or len(B.signal_days(D["bars"])) <= B.WARMUP + 2:
        return empty(asof)
    S = study(D)
    F, sig = S["F"], S["sig"]
    last_t = int(D["bars"].t.iloc[-1])
    asof_iso = pd.Timestamp(last_t, unit="s", tz="UTC").tz_convert("America/New_York").isoformat()
    day = sig[-1]
    rd = B.session_read(D, day)
    prev = B.session_read(D, sig[-2])
    inv = D["inv"]
    weekdays_full = [r for r in inv if r["rth_bars"] >= B.MIN_RTH_BARS]
    thin = [r["day"] for r in inv if 0 < r["rth_bars"] < B.MIN_RTH_BARS]

    # ---- today: the newest full session read
    today = []
    d = rd["delta"]
    dpct = 100 * d / max(1, rd["vol"])
    move = rd["close"] - rd["open"]
    if rd["close"] > prev["vah"]:
        where = "closed ABOVE yesterday's value (VAH %.2f)" % prev["vah"]
        kind = "initiative buying" if move > 0 else "responsive selling from above value"
    elif rd["close"] < prev["val"]:
        where = "closed BELOW yesterday's value (VAL %.2f)" % prev["val"]
        kind = "initiative selling" if move < 0 else "responsive buying from below value"
    else:
        where = "closed INSIDE yesterday's value (%.2f-%.2f)" % (prev["val"], prev["vah"])
        kind = "balance (inside value)"
    if abs(dpct) < 2.0:
        side = "Passive %s" % ("buyers" if move > 0 else "sellers")
        ctl = "%s: price %s pts on balanced aggression (delta %+.1f%% of volume), so resting limit orders, not market orders, moved it" % (
            side, _fmt(move, 0), dpct)
    else:
        side = "Aggressive %s" % ("buyers" if d > 0 else "sellers")
        ctl = "%s: delta %+.1f%% of volume, price %s pts" % (side, dpct, _fmt(move, 0))
    today.append({"k": "Session read", "v": "%s (%s)" % (pd.Timestamp(day).strftime("%a %b %d"), "last full RTH"),
                  "why": "newest recorded day with a full 09:30-16:00 session" + (("; skipped thin: " + ", ".join(thin[-2:])) if thin else "")})
    today.append({"k": "Who was in control", "v": ctl,
                  "why": "%s; RTH %.2f -> %.2f, %s; RTH delta %+d lots" % (kind, rd["open"], rd["close"], where, d)})
    today.append({"k": "Value (POC / VAH / VAL)", "v": "%.2f / %.2f / %.2f" % (rd["poc"], rd["vah"], rd["val"]),
                  "why": "70%% of RTH volume traded between VAL and VAH; range %.2f-%.2f" % (rd["lo"], rd["hi"])})
    cd = S["calls"][S["calls"].day == day]
    ab = cd[cd.pat == "P1"]
    if len(ab):
        txt = ", ".join("%.2f (%s, %02d:%02d)" % (r.px, "sellers absorbed" if r.d > 0 else "buyers absorbed", *divmod(int(r.mod), 60))
                        for r in ab.tail(4).itertuples())
        today.append({"k": "Absorption sat at", "v": txt, "why": "heavy aggression into a 1h extreme that closed back inside (P1); P1 alone does not predict the next hour (see stats)"})
    else:
        today.append({"k": "Absorption sat at", "v": "none flagged", "why": "no bar pushed a 1h extreme with top-20% delta and failed"})
    nh = S["next"]["acc"]
    unf = []
    if rd["poor_high"]:
        unf.append("poor high %.2f" % rd["hi"])
    if rd["poor_low"]:
        unf.append("poor low %.2f" % rd["lo"])
    n1 = nh["N1"]
    today.append({"k": "Unfinished business", "v": ", ".join(unf) if unf else "none (both extremes finished)",
                  "why": "both sides traded at the extreme tick = an unfinished auction; history: traded through next RTH %d%% (n=%d) vs %d%% for any extreme" % (
                      round(100 * (n1["rate"] or 0)), n1["tries"], round(100 * (n1["base_rate"] or 0)))})
    n2 = nh["N2"]
    today.append({"k": "Magnet: POC %.2f" % rd["poc"], "v": "touched next RTH %d%% of the time (n=%d)" % (round(100 * (n2["rate"] or 0)), n2["tries"]),
                  "why": "naive baseline (prior midpoint touched) %d%%" % round(100 * (n2["base_rate"] or 0))})
    n3 = nh["N3"]
    r3 = n3["rate"] or .5
    z3 = (r3 - .5) / np.sqrt(.25 / max(1, n3["tries"]))
    lean = "no better than a coin flip" if abs(z3) < 1.645 else ("leans the OPPOSITE way (fade it), z %.1f, one of many looks: not proof" % z3 if r3 < .5 else "leans with it, z %.1f: not proof" % z3)
    today.append({"k": "Does the delta carry over?", "v": "%d%% (n=%d): %s" % (round(100 * r3), n3["tries"], lean),
                  "why": "how often the next RTH closed the way of the prior RTH delta; coin flip = 50%"})
    last = F[(F.day == day) & (F["mod"] < 960)]
    if len(last) >= 12:
        t = last.iloc[-1]
        if np.isfinite(t.dp12) and np.isfinite(t.cr12):
            agree = np.sign(t.dp12) == np.sign(t.cr12)
            today.append({"k": "Last hour: CVD vs price", "v": "price %s pts, delta %s%% of volume (%s)" % (_fmt(t.dp12), _fmt(100 * t.cr12), "agree" if agree else "DIVERGE"),
                          "why": "context only: neither CVD pattern beats the same-hour baseline (P6c leans the opposite way)"})

    # ---- stats
    stats = []
    for p in B.ORDER:
        r = S["rows"][p]
        a = r["all"]
        if not a.get("n"):
            stats.append({"k": "%s %s" % (p, B.PATTERNS[p][0]), "v": "never fired", "n": 0})
            continue
        stats.append({"k": "%s %s (%s)" % (p, B.PATTERNS[p][0], B.PATTERNS[p][2]),
                      "v": "%s pts/60m vs %s same-hour (edge %s, 90%% CI %s..%s); hit %d%% vs %d%%; Disc %s / Conf %s; Holm %.2f: %s; ~%s days to trust" % (
                          _fmt(a["f60"]), _fmt(a["base_f60"]), _fmt(a["edge"]), _fmt(a["edge_ci"][0]), _fmt(a["edge_ci"][1]),
                          round(100 * a["hit"]), round(100 * a["base_hit"]), _fmt(r["disc"].get("edge", 0)), _fmt(r["conf"].get("edge", 0)),
                          r["holm"], _verdict_word(r, p), _days_txt(r["days_needed"])),
                      "n": a["n"]})
    for k in ("N1", "N2", "N3"):
        x = nh[k]
        stats.append({"k": NEXT_NAMES[k], "v": "%d%% vs %d%% naive" % (round(100 * (x["rate"] or 0)), round(100 * (x["base_rate"] or 0))), "n": x["tries"]})
    stats.append({"k": "Order-flow data", "v": "%d day files %s..%s = %d full RTH sessions (%d signal days after %d warm-up); quote-rule sides; no depth" % (
        len(inv), inv[0]["day"], inv[-1]["day"], len(weekdays_full), len(S["days"]), B.WARMUP), "n": len(S["days"])})

    sc = S["score"]
    sco = S["score_conf"]
    n_pred = sum(1 for p in B.ORDER if S["rows"][p]["verdict"] == "PREDICTS")
    score = {"hits": int(sc["hits"]), "tries": int(sc["tries"]),
             "what": "walk-forward calls (tape patterns graded 60 min later + next-session reads), %d%% right vs %d%% for the naive same-hour / base-rate guess; Confirm half (from %s) %d%% vs %d%%" % (
                 round(100 * sc["hits"] / max(1, sc["tries"])), round(100 * sc["base"] / max(1, sc["tries"])), B.SPLIT,
                 round(100 * sco["hits"] / max(1, sco["tries"])), round(100 * sco["base"] / max(1, sco["tries"])))}

    levels = [{"price": rd["poc"], "name": "POC %s" % day, "kind": "poc"},
              {"price": rd["vah"], "name": "VAH %s" % day, "kind": "value"},
              {"price": rd["val"], "name": "VAL %s" % day, "kind": "value"}]
    if rd["poor_high"]:
        levels.append({"price": rd["hi"], "name": "poor high %s" % day, "kind": "unfinished"})
    if rd["poor_low"]:
        levels.append({"price": rd["lo"], "name": "poor low %s" % day, "kind": "unfinished"})
    for r in ab.tail(4).itertuples():
        levels.append({"price": round(float(r.px), 2), "name": "absorption %02d:%02d" % divmod(int(r.mod), 60), "kind": "absorption"})

    head = ("%s: %s (%s), %s. Tape patterns: %d of 9 predict the next hour better than the clock on %d days of real order flow, so read this as context, not a signal." % (
        pd.Timestamp(day).strftime("%a %b %d"), side.lower(), kind, where, n_pred, len(S["days"])))
    hub = {"id": "orderflow", "title": "Order-flow brain", "asof": asof_iso, "headline": head, "today": today, "stats": stats,
           "score": score, "levels": levels, "src": "tools/hubs/build_orderflow.py",
           "method": "real NQ aggressor flow + footprint (5m), walk-forward thresholds, same-hour baseline, day-block bootstrap, Holm"}
    hub["_study"] = S  # stripped before writing
    return hub


def _days_txt(n):
    if n is None:
        return "?"
    return ">2000" if n > 2000 else str(n)


def research_json(S: dict) -> dict:
    out = {"days": len(S["days"]), "disc_days": len(S["A"]), "conf_days": len(S["C"]), "split": B.SPLIT,
           "patterns": {}, "next": S["next"]["acc"], "score": S["score"], "score_conf": S["score_conf"]}
    for p in B.ORDER:
        r = S["rows"][p]
        out["patterns"][p] = {"name": B.PATTERNS[p][0], "call": B.PATTERNS[p][2], **{k: r[k] for k in ("all", "disc", "conf", "holm", "verdict", "days_needed", "days_for_5pt", "per_day")}}
    return out


def public(hub: dict) -> dict:
    return {k: v for k, v in hub.items() if not k.startswith("_")}


def write(hub: dict, out: str = OUT) -> int:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    raw = json.dumps(public(hub), ensure_ascii=False, separators=(",", ":"), default=float)
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise SystemExit("hub too big: %d bytes" % len(raw))
    with open(out + ".tmp", "w", encoding="utf-8") as f:
        f.write(raw)
    os.replace(out + ".tmp", out)
    return len(raw)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--asof")
    ap.add_argument("--research", action="store_true")
    ap.add_argument("--force", action="store_true", help="write even an empty hub over a filled one")
    a = ap.parse_args(argv)
    hub = build(a.asof)
    if "_study" not in hub and os.path.exists(a.out) and not a.force:
        print("orderflow hub: no order-flow days here; kept the existing %s (restore first: python tools/of_backfill.py --restore-only)" % os.path.relpath(a.out, ROOT))
        return 0
    if "_study" in hub and a.research:
        os.makedirs(os.path.dirname(RESEARCH), exist_ok=True)
        with open(RESEARCH, "w", encoding="utf-8") as f:
            json.dump(research_json(hub["_study"]), f, indent=1, default=float)
    n = write(hub, a.out)
    print("orderflow hub: %d bytes -> %s" % (n, os.path.relpath(a.out, ROOT)))
    print(hub["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
