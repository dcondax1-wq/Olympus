"""Hub `dayplan` (team Market Brain 2026-12-02): "what to expect today" for NQ, made before London (01:55 ET) and before NY
(09:25 ET). Read-only: forecasts only, nothing here trades or touches the live bot.

    python -X utf8 tools/hubs/build_dayplan.py                 -> tools/web_public/nq/hubs/dayplan.json
    python -X utf8 tools/hubs/build_dayplan.py --asof 2026-11-30T09:25 --print
    python -X utf8 tools/hubs/build_dayplan.py --report        also rewrites research/dayplan/RESULT.md (+ score.json)
    from build_dayplan import build;  hub = build(asof=None)   # asof: ISO ET string / datetime / None (= now)

Every number comes from walk-forward models (monthly refit, only days before the month) on NQ 5m futures bars; the bars are
cut at `asof` BEFORE anything is computed, so a plan built as of a time can never see a later bar. Pieces that do not beat the
naive baseline in every span (and Holm across all pieces) are shown as "no edge" with the base rate, never as a call.
Design: research/dayplan/DESIGN.md (pre-registered).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dayplan_model as M  # noqa: E402

ROOT = M.ROOT
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "dayplan.json")
RES_DIR = os.path.join(ROOT, "research", "dayplan")
SRC = "tools/hubs/build_dayplan.py"


def _asof_dt(asof) -> dt.datetime:
    if asof is None:
        return dt.datetime.now(M.ET)
    if isinstance(asof, str):
        asof = dt.datetime.fromisoformat(asof)
    if asof.tzinfo is None:
        asof = asof.replace(tzinfo=M.ET)
    return asof.astimezone(M.ET)


def _cut_dt(day: dt.date, cut: str) -> dt.datetime:
    hh, mm = (1, 55) if cut == "L" else (9, 25)
    return dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=M.ET)


def _pct(p) -> str:
    return f"{100 * p:.0f}%"


def _ppct(p) -> str:
    """a forecast shown to the trader: the extremes are slightly over-confident out-of-sample (RESULT.md reliability)."""
    return "under 5%" if p < 0.05 else "over 95%" if p > 0.95 else _pct(p)


def _pts(x) -> str:
    return f"{x:.0f} pts (${x * M.MNQ_PER_PT:,.0f}/MNQ)"


def forecast_day(days, day, cut):
    """forecasts for one day at one cut from models fit on days before its month. -> {piece: dict}"""
    row = days[days["day"] == day]
    out = {}
    if row.empty:
        return out
    ms = M.month_start(day)
    for piece, (pc, kind, ycol, ccol, name) in M.PIECES.items():
        if pc != cut:
            continue
        r = {"name": name, "kind": kind}
        if ccol and not (row[ccol].iloc[0] == 1):
            r["skip"] = "already taken before the cut" if ccol.startswith("c_") and "pd" in ccol else "not applicable"
            out[piece] = r
            continue
        m = M.fit_piece(days, piece, ms)
        if m is None or not np.isfinite(row["ratr"].iloc[0]):
            r["skip"] = "not enough history"
            out[piece] = r
            continue
        p = M.predict_piece(m, row, piece)
        if kind == "bin":
            r["p"], r["base"] = float(p[0]), float(m["base"])
        elif kind == "range":
            r["q"] = [float(x) for x in p[0]]
            r["clim"] = [float(x) for x in m["clim"]]
        else:
            r["p"] = [float(x) for x in p[0]]
            r["base"] = [float(x) for x in m["base"]]
        out[piece] = r
    return out


def _item(piece, f, sc):
    """one 'today' row: a call when the piece has edge, else the base rate labelled no edge."""
    edge = sc.get(piece, {}).get("edge", False)
    k = f["name"]
    if "skip" in f:
        return {"k": k, "v": f["skip"], "why": "no forecast needed" if "taken" in f["skip"] else f["skip"]}
    sk = sc.get(piece, {}).get("skill_all", 0.0)
    if f["kind"] == "range":
        q = f["q"] if edge else f["clim"]
        v = f"{q[1]:.0f} pts (${q[1] * M.MNQ_PER_PT:,.0f}/MNQ), middle half {q[0]:.0f}-{q[2]:.0f}"
        why = (f"closer than the 60-day average by {100 * sk:.0f}% on days it had not seen" if edge
               else "no edge: last-60-day range shown")
        return {"k": k, "v": v, "why": why}
    if f["kind"] == "bin":
        if edge:
            return {"k": k, "v": _ppct(f["p"]), "why": f"usual {_pct(f['base'])}; {100 * sk:.0f}% closer than the usual number on days it had not seen"}
        return {"k": k, "v": f"no edge (usual {_pct(f['base'])})", "why": "model did not beat the base rate in every span"}
    i = int(np.argmax(f["base"]))
    return {"k": k, "v": f"no edge (most often {M.TIME_BUCKETS[i][0]}, {_pct(f['base'][i])})",
            "why": "timing model did not beat the base rates"}


def _levels(row, cut):
    r = row.iloc[0]
    lv = [(r["pdh"], "Prior day high (PDH)", "pdh"), (r["pdl"], "Prior day low (PDL)", "pdl"),
          (r["pdc"], "Prior RTH close (gap fill)", "close"), (r["asia_h"], "Asia high", "asia"), (r["asia_l"], "Asia low", "asia")]
    if cut == "N":
        lv += [(r["on_h"], "Overnight high", "overnight"), (r["on_l"], "Overnight low", "overnight")]
    return [{"price": round(float(p) * 4) / 4, "name": n, "kind": k} for p, n, k in lv if np.isfinite(p)]


def _headline(cut, day, fc, sc):
    def e(p):
        return sc.get(p, {}).get("edge", False) and "p" in fc.get(p, {})
    wd = day.strftime("%a %d %b")
    if cut == "N":
        rg = fc.get("N_rth_range", {})
        q = rg.get("q") if sc.get("N_rth_range", {}).get("edge") else rg.get("clim")
        s = f"{wd} NY: expect a ~{q[1]:.0f}-pt day (${q[1] * 2:,.0f}/MNQ)" if q else f"{wd} NY"
        bits = []
        if e("N_onh") and e("N_onl"):
            bits.append(f"{_ppct(fc['N_onh']['p'])} the overnight high gets taken, {_ppct(fc['N_onl']['p'])} the low")
        if e("N_gapfill"):
            bits.append(f"gap fill {_ppct(fc['N_gapfill']['p'])}")
        tail = "; which side goes first and trend-vs-rotation have no edge (coin flip)."
    else:
        rg = fc.get("L_lon_range", {})
        q = rg.get("q") if sc.get("L_lon_range", {}).get("edge") else rg.get("clim")
        s = (f"{wd} London (LIT window): typical recent 02-08 ET range ~{q[1]:.0f} pts (${q[1] * 2:,.0f}/MNQ)" if q
             else f"{wd} London")
        bits = []
        if e("L_lon_asiah") and e("L_lon_asial"):
            bits.append(f"{_ppct(fc['L_lon_asiah']['p'])} it sweeps the Asia high, {_ppct(fc['L_lon_asial']['p'])} the Asia low")
        tail = "; direction has no edge."
    return s + (": " + ", ".join(bits) if bits else "") + tail


def _stats(sc):
    out = []
    for piece, r in sc.items():
        last = r["spans"].get("2026 Jul-Nov", {})
        if r["kind"] == "range":
            v = (f"{'EDGE' if r['edge'] else 'no edge'}: error {abs(100 * r['skill_all']):.0f}% {'smaller' if r['skill_all'] >= 0 else 'bigger'} than the 60-day average; "
                 f"typical miss {last.get('mae50', 0):.0f} vs {last.get('mae50_base', 0):.0f} pts (Jul-Nov)")
        elif r["kind"] == "bin":
            v = (f"{'EDGE' if r['edge'] else 'no edge'}: error {abs(100 * r['skill_all']):.0f}% {'smaller' if r['skill_all'] >= 0 else 'bigger'} than the usual answer; "
                 f"right {_pct(last.get('hit', 0))} vs {_pct(last.get('hit_base', 0))} (Jul-Nov)")
        else:
            v = (f"{'EDGE' if r['edge'] else 'no edge'}: error {abs(100 * r['skill_all']):.0f}% {'smaller' if r['skill_all'] >= 0 else 'bigger'} than the usual answer; "
                 f"top pick right {_pct(last.get('hit', 0))} vs {_pct(last.get('hit_base', 0))} (Jul-Nov)")
        out.append({"k": f"{r['name']} ({'01:55' if r['cut'] == 'L' else '09:25'})", "v": v, "n": r["n"]})
    return out


def _score_block(oos, sc):
    hits = tries = nh = 0
    for piece, f in oos.items():
        if sc[piece]["kind"] != "bin" or not sc[piece]["edge"] or f.empty:
            continue
        y = f["y"].to_numpy() == 1
        hits += int(((f["p"].to_numpy() >= 0.5) == y).sum())
        nh += int(((f["clim"].to_numpy() >= 0.5) == y).sum())
        tries += len(f)
    n_edge = sum(1 for r in sc.values() if r["edge"])
    return {"hits": hits, "tries": tries,
            "what": (f"walk-forward out-of-sample (monthly refit) 2022-11..2026-11, the {n_edge} pieces with edge: "
                     f"yes/no calls right {_pct(hits / max(tries, 1))} vs {_pct(nh / max(tries, 1))} for always-the-usual-answer; "
                     f"{len(sc) - n_edge} of {len(sc)} pieces show no edge and are labelled so")}


def build(asof=None, bars=None, oos_cache=None) -> dict:
    """the hub dict. bars (optional) = a 5m frame to use instead of data/NQ_5m.csv; it is still cut at asof."""
    a = _asof_dt(asof)
    until = a.timestamp()
    if bars is None:
        bars = M.load_bars(until=until)
    else:
        bars = bars[bars["time"] + M.BAR * 60 <= until].reset_index(drop=True)
    days = M.day_table(bars)
    ok = days[days["L_ok"] & days["ratr"].notna()]
    day = ok["day"].iloc[-1]
    row = days[days["day"] == day]
    cut = "N" if bool(row["N_ok"].iloc[0]) else "L"
    if oos_cache is None:
        oos = M.walk_forward(days)
    else:
        oos = oos_cache
    sc = M.score(oos)
    fc = {}
    for c in (("L", "N") if cut == "N" else ("L",)):
        fc.update(forecast_day(days, day, c))
    order_N = ["N_rth_range", "N_onh", "N_onl", "N_pdh", "N_pdl", "N_gapfill", "N_trend", "N_hod_first", "N_hod_time", "N_lod_time"]
    order_L = ["L_lon_range", "L_lon_asiah", "L_lon_asial", "L_pdh", "L_pdl", "L_rth_range", "L_trend"]
    today = []
    for p in (order_N + order_L if cut == "N" else order_L):
        if p in fc:
            it = _item(p, fc[p], sc)
            if p.startswith("L_") and cut == "N":
                it["k"] = "London plan: " + it["k"]
            today.append(it)
    if cut == "N" and abs(float(row["gap"].iloc[0])) > 0:
        g = float(row["gap"].iloc[0])
        today.insert(1, {"k": "Gap vs prior close at 09:25", "v": f"{g:+.0f} pts ({g / float(row['ratr'].iloc[0]):+.2f} ATR)",
                         "why": "fact, not a forecast"})
    cutdt = _cut_dt(day, cut)
    stale = (a - cutdt).total_seconds() > 36 * 3600
    head = _headline(cut, day, fc, sc)
    if stale:
        head = f"Latest data is {day.isoformat()} (nothing newer on file). " + head
    hub = {
        "id": "dayplan", "title": "Day plan: what to expect",
        "asof": cutdt.isoformat(),
        "headline": head,
        "today": today,
        "stats": _stats(sc),
        "score": _score_block(oos, sc),
        "levels": _levels(row, cut),
        "src": SRC,
        "method": ("walk-forward logistic / log-range models, monthly refit on NQ 5m 2021-26, cut at 01:55 and 09:25 ET; "
                   "Brier / pinball vs base rate, Holm; no-edge pieces shown as base rates"),
        "plan": {"day": day.isoformat(), "cut": "09:25 ET (NY)" if cut == "N" else "01:55 ET (London)",
                 "atr14_rth": round(float(row["ratr"].iloc[0]), 1)},
    }
    return hub


def report(oos, sc) -> str:
    L = ["# Day plan forecaster: out-of-sample result (walk-forward, monthly refit)", "",
         "Design pre-registered in DESIGN.md. Built by `python -X utf8 tools/hubs/build_dayplan.py --report`.",
         "One fix after the first run (a bug, not tuning): range models now forecast range / ATR14, because NQ's price",
         "level rose ~50% since 2021 and log-points models under-covered 2026 (p25-p75 coverage 14-26%).", "",
         "Skill = 1 - model loss / naive loss (Brier for yes/no, pinball for ranges, log loss for time buckets);",
         "> 0 = better than the naive baseline. EDGE = skill > 0 in all three spans AND Holm-significant.", "",
         "| piece | cut | OOS n | 2022-25 | 2026 H1 | 2026 Jul-Nov | p | verdict |", "|---|---|---|---|---|---|---|---|"]
    for piece, r in sc.items():
        cells = [f"{100 * r['spans'].get(s, {}).get('skill', float('nan')):+.1f}%" for s, _, _ in M.SPANS]
        L.append(f"| {r['name']} | {'01:55' if r['cut'] == 'L' else '09:25'} | {r['n']} | " + " | ".join(cells)
                 + f" | {r['p']:.2g} | {'**EDGE**' if r['edge'] else 'no edge'} |")
    L += ["", "## Hit rates (yes/no pieces, call = p >= 50%) and range coverage", "",
          "| piece | span | hit | naive hit | base rate / coverage p25-p75 (naive) | typical miss p50 pts (naive) |", "|---|---|---|---|---|---|"]
    for piece, r in sc.items():
        for s, v in r["spans"].items():
            if r["kind"] == "range":
                L.append(f"| {r['name']} | {s} | | | {_pct(v['cover'])} ({_pct(v['cover_base'])}) | {v['mae50']} ({v['mae50_base']}) |")
            elif r["kind"] == "bin":
                L.append(f"| {r['name']} | {s} | {_pct(v['hit'])} | {_pct(v['hit_base'])} | {_pct(v['rate'])} | |")
            else:
                L.append(f"| {r['name']} | {s} | {_pct(v['hit'])} | {_pct(v['hit_base'])} | | |")
    L += ["", "## Reliability (pooled OOS: forecast bucket -> mean forecast vs what happened)", ""]
    for piece, r in sc.items():
        if r.get("reliability"):
            L.append(f"- {r['name']}: " + "; ".join(f"{b['bin']} n={b['n']} said {_pct(b['pred'])} got {_pct(b['real'])}"
                                                   for b in r["reliability"]))
    sb = _score_block(oos, sc)
    L += ["", f"Pooled score: {sb['hits']}/{sb['tries']}. {sb['what']}.", "",
          "## Plain words", "",
          "- What predicts: HOW FAR the NY session runs (RTH range) and WHICH LEVELS get reached (Asia high/low in London,",
          "  overnight high/low and PDH/PDL in NY, gap fill). These are distance + volatility effects, calibrated, and they",
          "  beat the base rate in 2022-25, 2026 H1 and 2026 Jul-Nov.",
          "- London 02-08 range: beat the 60-day range in 2022-25 and 2026 H1 but tied it in 2026 Jul-Nov, so by the rule it",
          "  is 'no edge' and the hub shows the 60-day range for it.",
          "- What does NOT predict (no edge, shown as base rates only): trend day vs rotation, high-before-low (direction),",
          "  the time of the day's high / low. Same verdict as research/dayclass and engine/daily_bias: direction is a coin flip",
          "  from these facts.",
          "- Not a strategy test: nothing here changes what LIT / ATLAS trade. Any filter built on it must go through",
          "  .claude/skills/strategy-test."]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--asof", default=None)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    hub = build(a.asof)
    s = json.dumps(hub, indent=1, ensure_ascii=False)
    if len(s.encode()) > 40_000:
        s = json.dumps(hub, separators=(",", ":"), ensure_ascii=False)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(s + "\n")
    if a.report:
        days = M.day_table(M.load_bars())
        oos = M.walk_forward(days)
        sc = M.score(oos)
        os.makedirs(RES_DIR, exist_ok=True)
        open(os.path.join(RES_DIR, "RESULT.md"), "w", encoding="utf-8").write(report(oos, sc))
        json.dump(sc, open(os.path.join(RES_DIR, "score.json"), "w", encoding="utf-8"), indent=1, default=float)
    if a.print:
        print(s)
    print(f"dayplan: {hub['plan']['day']} {hub['plan']['cut']}  {len(s.encode())} bytes -> {os.path.relpath(a.out, ROOT)}")


if __name__ == "__main__":
    main()
