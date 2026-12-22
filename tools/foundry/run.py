"""STRATEGY FOUNDRY merge (research only): every lane's results.json -> one honest leaderboard.

    python -X utf8 tools/foundry/run.py            merge research/foundry/*/results.json, wave-wide correction, write the leaderboard
    python -X utf8 tools/foundry/run.py --rerun    first re-run every lane's re-run command (new 1m / order-flow data), then merge
    options: --root DIR (default research/foundry)  --web DIR (default tools/web_public/research/foundry)  --quiet

What it does (research/foundry/WAVE_BRIEF.md):
  1. Reads every research/foundry/<family>/results.json (a list of strategy dicts in the brief's schema).
  2. WAVE-WIDE multiple testing: N = the sum of every strategy's "variants" across ALL lanes (missing = 3: main + 2 neighbours).
     Deflated Sharpe is recomputed with n_variants = N (exact from "dsr_detail" {sr_daily, T, skew, kurt} = the dict
     tools/quant/harness.deflated_sharpe returns; without it an approximation from the lane's dsr, flagged "approx").
     Holm step-down over all strategies, separately on the random-side and the random-time placebo p values.
  3. Re-checks EVERY gauntlet rule from the numbers (the lane's own verdict is shown next to ours, never trusted).
  4. Writes research/foundry/LEADERBOARD.md + leaderboard.json and the page's copy tools/web_public/research/foundry/leaderboard.json
     (the page copy is scrubbed: no account words, no bot names beyond LIT / ATLAS).

Re-run commands: each lane leaves ONE command in research/foundry/<family>/RERUN.txt (first non-comment line), or a "rerun" key in
its results.json entries. --rerun runs them from the repo root (2 h cap each) and logs to research/foundry/rerun_log.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import subprocess
import sys
from statistics import NormalDist

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FOUNDRY = os.path.join(ROOT, "research", "foundry")
WEB = os.path.join(ROOT, "tools", "web_public", "research", "foundry")
PERIODS = ["2021-10..2025-12", "2026H1", "2026Jul1-Oct16", "FRESH Oct17-Dec17"]     # tools/quant/harness.PERIODS names
PF_MIN, P_MAX, DSR_MIN, MONTH_MAX, TPW = 1.15, 0.05, 0.95, 0.40, (2.0, 4.0)
DEFAULT_VARIANTS = 3
T_DEFAULT = 1290                     # trading days 2021-10-18 .. 2026-12-17 (approximation only when a lane gave no dsr_detail)
ADDON = ("filter", "addon", "add-on")
_N = NormalDist()
RULES = {
    "periods": "net > 0 and PF >= 1.15 in every period",
    "placebo_side": "random-side placebo p < 0.05 after Holm (wave-wide)",
    "placebo_time": "random-time placebo p < 0.05 after Holm (wave-wide)",
    "dsr": "deflated Sharpe >= 0.95 with n_variants = the wave total",
    "es": "same rules on ES: net > 0 over 2021-25",
    "neighbours": "both neighbours net > 0 in 2021-25",
    "month_share": "no single month > 40% of total profit",
    "trades_week": "trades a week (shown only; any count since owner 12-21)",
    "prop_fit": "prop numbers shown (max DD, 50K / 25K pass odds + days, correlation with LIT / ATLAS)",
}


# ------------------------------------------------------------------------------------------------------------ reading
def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) or v == float("inf") else None
    except (TypeError, ValueError):
        return None


def load_lanes(root: str = FOUNDRY) -> tuple[list, list]:
    """(strategies, notes). Each strategy gets "lane" = its folder. A broken file is a note, never a crash."""
    out, notes = [], []
    for p in sorted(glob.glob(os.path.join(root, "*", "results.json"))):
        lane = os.path.basename(os.path.dirname(p))
        try:
            data = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError) as e:
            notes.append(f"{lane}: results.json unreadable ({e.__class__.__name__})")
            continue
        pend = isinstance(data, dict) and str(data.get("status") or "").upper().startswith("PENDING")
        if isinstance(data, dict):
            data = data.get("strategies") or data.get("results") or [data]
        for i, s in enumerate(data if isinstance(data, list) else []):
            if not isinstance(s, dict):
                continue
            s = dict(s)
            s["lane"] = lane
            s.setdefault("id", f"{lane}-{i + 1}")
            s.setdefault("family", lane)
            if pend:                                  # lead 12-21: a lane waiting for its data (order flow) is not "tested"
                s["pending"] = True
            out.append(s)
    return out, notes


def period(s: dict, name: str):
    for p in s.get("periods") or []:
        if isinstance(p, dict) and (p.get("name") == name or p.get("period") == name):
            return p
    return None


def net_2125(x) -> float | None:
    """net $ over 2021-25 from a neighbour / ES dict: net_2021_25, periods[2021-25].net, or net."""
    if not isinstance(x, dict):
        return num(x)
    for k in ("net_2021_25", "net_2125"):
        if num(x.get(k)) is not None:
            return num(x[k])
    p = period(x, PERIODS[0])
    if p and num(p.get("net")) is not None:
        return num(p["net"])
    return num(x.get("net"))


# ------------------------------------------------------------------------------------------------------------ correction
def holm(ps: list) -> list:
    """Holm step-down adjusted p values (None stays None; m = the number of real p values)."""
    idx = [i for i, p in enumerate(ps) if p is not None]
    m = len(idx)
    adj = [None] * len(ps)
    run = 0.0
    for r, i in enumerate(sorted(idx, key=lambda i: ps[i])):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


def _sr0(n: int, T: int) -> float:
    if n <= 1:
        return 0.0
    g = 0.5772156649
    return math.sqrt(1.0 / T) * ((1 - g) * _N.inv_cdf(1 - 1 / n) + g * _N.inv_cdf(1 - 1 / (n * math.e)))


def dsr_wave(s: dict, n_total: int) -> tuple:
    """(dsr with n_variants = n_total, "exact" | "approx" | None). Same formula as tools/quant/harness.deflated_sharpe."""
    d = s.get("dsr_detail") if isinstance(s.get("dsr_detail"), dict) else None
    if d and num(d.get("sr_daily")) is not None and num(d.get("T")):
        sr, T = num(d["sr_daily"]), int(num(d["T"]))
        sk, ku = num(d.get("skew")) or 0.0, num(d.get("kurt")) or 3.0
        den = math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
        return round(_N.cdf((sr - _sr0(n_total, T)) * math.sqrt(T - 1) / den), 4), "exact"
    lane = num(s.get("dsr"))
    if lane is None:
        return None, None
    # invert the lane's dsr at its own n (normal moments, T_DEFAULT days) to a Sharpe, then deflate again at the wave total
    T = T_DEFAULT
    n_lane = int(num(s.get("variants")) or DEFAULT_VARIANTS)
    lane = min(max(lane, 1e-9), 1 - 1e-9)
    sr = _N.inv_cdf(lane) / math.sqrt(T - 1) + _sr0(n_lane, T)
    return round(_N.cdf((sr - _sr0(n_total, T)) * math.sqrt(T - 1)), 4), "approx"


# ------------------------------------------------------------------------------------------------------------ gauntlet
def check(s: dict, adj_side, adj_time, dsr_w) -> dict:
    """{rule: (passed, plain words)} re-derived from the numbers."""
    r = {}
    bad = []
    for n in PERIODS:
        p = period(s, n)
        net, pf, trades = (num(p.get("net")), num(p.get("pf")), num(p.get("trades"))) if p else (None, None, None)
        if p is None or not trades:
            bad.append(f"{n}: no trades/data")
        elif net is None or pf is None or net <= 0 or pf < PF_MIN:
            bad.append(f"{n}: net ${net:,.0f}, PF {pf if pf is not None else '?'}" if net is not None else f"{n}: no net")
    r["periods"] = (not bad, "; ".join(bad) or "all 4 periods net > 0, PF >= 1.15")
    r["placebo_side"] = (adj_side is not None and adj_side < P_MAX,
                         f"p {s.get('placebo_p_side')} -> Holm {adj_side:.4f}" if adj_side is not None else "no p value")
    r["placebo_time"] = (adj_time is not None and adj_time < P_MAX,
                         f"p {s.get('placebo_p_time')} -> Holm {adj_time:.4f}" if adj_time is not None else "no p value")
    r["dsr"] = (dsr_w is not None and dsr_w >= DSR_MIN, f"{dsr_w}" if dsr_w is not None else "no deflated Sharpe")
    es = net_2125(s.get("es")) if s.get("es") is not None else None
    r["es"] = (es is not None and es > 0, f"ES 2021-25 net ${es:,.0f}" if es is not None else "no ES result")
    nb = s.get("neighbours") or []
    nets = [net_2125(x) for x in nb] if isinstance(nb, list) else []
    ok_nb = len(nets) >= 2 and all(v is not None and v > 0 for v in nets)
    r["neighbours"] = (ok_nb, ("neighbours 2021-25: " + ", ".join("?" if v is None else f"${v:,.0f}" for v in nets)) if nets
                       else "no neighbour results")
    ms = num(s.get("month_share_max"))
    if ms is not None and ms > 1.0:
        ms = ms / 100.0                                   # a lane that wrote a percent
    r["month_share"] = (ms is not None and ms <= MONTH_MAX, f"best month {ms:.0%} of profit" if ms is not None else "not shown")
    p0 = period(s, PERIODS[0]) or {}
    tw = num(p0.get("per_week"))
    role = str(s.get("role") or "").lower()
    if role in ADDON:
        r["trades_week"] = (True, f"{role}: {tw} a week" if tw is not None else role)
    else:
        # owner 2026-12-21 22:45 ET: "I don't really care that it has to trade certain amounts. If it's profitable, it's profitable."
        # The count is shown, never a fail (was TPW 2-4 a week).
        r["trades_week"] = (True, f"{tw} trades a week (2021-25)" if tw is not None else "not shown")
    ev = s.get("eval") if isinstance(s.get("eval"), dict) else {}
    shown = all(num(ev.get(k)) is not None for k in ("p50k", "days50k", "p25k", "days25k")) and s.get("corr_live") is not None \
        and num(p0.get("max_dd")) is not None
    r["prop_fit"] = (shown, "shown" if shown else "missing: " + ", ".join(
        [k for k in ("p50k", "days50k", "p25k", "days25k") if num(ev.get(k)) is None]
        + (["corr_live"] if s.get("corr_live") is None else []) + (["max_dd"] if num(p0.get("max_dd")) is None else [])))
    return r


def merge(root: str = FOUNDRY) -> dict:
    strats, notes = load_lanes(root)
    pending = [s for s in strats if s.get("pending")]
    strats = [s for s in strats if not s.get("pending")]
    n_total = int(sum(int(num(s.get("variants")) or DEFAULT_VARIANTS) for s in strats))
    adj_s = holm([num(s.get("placebo_p_side")) for s in strats])
    adj_t = holm([num(s.get("placebo_p_time")) for s in strats])
    rows = []
    for s, a_s, a_t in zip(strats, adj_s, adj_t):
        dw, how = dsr_wave(s, max(n_total, 1))
        rules = check(s, a_s, a_t, dw)
        failed = [k for k, (ok, _) in rules.items() if not ok]
        p0 = period(s, PERIODS[0]) or {}
        rows.append({
            "id": s.get("id"), "name": s.get("name") or s.get("id"), "lane": s["lane"], "family": s.get("family"),
            "source": s.get("source"), "data": s.get("data"), "params": s.get("params"), "rules_text": s.get("rules"),
            "neighbours": s.get("neighbours"), "variants": int(num(s.get("variants")) or DEFAULT_VARIANTS),
            "periods": s.get("periods") or [], "es": s.get("es"), "eval": s.get("eval"), "corr_live": s.get("corr_live"),
            "placebo_p_side": num(s.get("placebo_p_side")), "placebo_p_time": num(s.get("placebo_p_time")),
            "holm_p_side": a_s, "holm_p_time": a_t, "dsr_lane": num(s.get("dsr")), "dsr_wave": dw, "dsr_how": how,
            "month_share_max": num(s.get("month_share_max")), "role": s.get("role"),
            "lane_verdict": s.get("verdict"), "lane_why": s.get("why"),
            "rules": {k: {"ok": ok, "why": why} for k, (ok, why) in rules.items()},
            "failed": failed, "verdict": "SURVIVOR" if not failed else "FAIL",
            "first_fail": (failed[0] if failed else None),
            "net_2125": num(p0.get("net")), "pf_2125": num(p0.get("pf")),
            "disagrees": (str(s.get("verdict") or "").upper() == "SURVIVOR") != (not failed),
        })
    surv = sorted([r for r in rows if not r["failed"]], key=lambda r: -(r["dsr_wave"] or 0))
    miss = sorted([r for r in rows if r["failed"]], key=lambda r: (len(r["failed"]), -(r["net_2125"] or -1e12)))
    lanes = sorted({r["lane"] for r in rows})
    return {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "tested": len(rows),
            "survived": len(surv), "n_variants_total": n_total, "lanes": lanes, "notes": notes,
            "pending": [{"name": s.get("name") or s.get("id"), "lane": s["lane"], "source": s.get("source")} for s in pending],
            "rules": RULES, "periods": PERIODS, "survivors": surv, "misses": miss}


# ------------------------------------------------------------------------------------------------------------ writing
def _money(x):
    return "?" if x is None else f"${x:,.0f}"


def markdown(lb: dict) -> str:
    L = [f"# Strategy Foundry leaderboard ({lb['generated']})", "",
         f"**{lb['tested']} tested, {lb['survived']} survived.** {lb['n_variants_total']} variants across {len(lb['lanes'])} lanes "
         f"({', '.join(lb['lanes']) or 'none yet'}); every deflated Sharpe uses that wave total and the placebo p values are Holm-adjusted "
         "across every strategy. Research only, $ per 1 micro, costs in. A survivor is not a live change: it becomes a yes/no card.", ""]
    if lb.get("pending"):
        L += [f"**{len(lb['pending'])} more pre-registered, waiting for their data** (not counted as tested): "
              + ", ".join(f"{p['name']} ({p['lane']})" for p in lb["pending"]), ""]
    if lb["notes"]:
        L += ["Notes: " + "; ".join(lb["notes"]), ""]
    L += ["## Survivors", ""]
    if not lb["survivors"]:
        L += ["None.", ""]
    for r in lb["survivors"]:
        L += [f"### {r['name']} ({r['lane']})", f"Source: {r['source']}", "",
              "| period | trades | /week | PF | net $ | $/month | max DD $ |", "|---|---|---|---|---|---|---|"]
        for p in r["periods"]:
            L.append(f"| {p.get('name')} | {p.get('trades')} | {p.get('per_week')} | {p.get('pf')} | {_money(num(p.get('net')))} | "
                     f"{_money(num(p.get('usd_month')))} | {_money(num(p.get('max_dd')))} |")
        L += ["", "; ".join(f"{k}: {v['why']}" for k, v in r["rules"].items()), ""]
    L += ["## Closest misses (fewest rules failed first)", "", "| # | strategy | lane | 2021-25 net | PF | DSR (wave) | failed | first rule failed |",
          "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(lb["misses"][:25], 1):
        fr = r["first_fail"]
        L.append(f"| {i} | {r['name']} | {r['lane']} | {_money(r['net_2125'])} | {r['pf_2125'] if r['pf_2125'] is not None else '?'} | "
                 f"{r['dsr_wave'] if r['dsr_wave'] is not None else '?'} | {len(r['failed'])} | {RULES[fr]} ({r['rules'][fr]['why']}) |")
    dis = [r for r in lb["survivors"] + lb["misses"] if r["disagrees"]]
    if dis:
        L += ["", "## Lane verdict differs from the foundry's re-check", ""]
        L += [f"- {r['name']} ({r['lane']}): lane says {r['lane_verdict']}, foundry says {r['verdict']} "
              f"({', '.join(r['failed']) or 'all rules pass'})" for r in dis]
    L += ["", "Rules: " + "; ".join(lb["rules"].values()), ""]
    return "\n".join(L)


SCRUB = [(re.compile(r"\b(zlarior|blitz|aegis|apex|mffu)\b", re.I), "a bot"), (re.compile(r"\baccounts?\b", re.I), "book"),
         (re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s*(?:live|real)\b", re.I), "[removed]")]


def scrub(o):
    """The page copy: no account words, no bot names beyond LIT / ATLAS, no live $."""
    if isinstance(o, str):
        for rx, rep in SCRUB:
            o = rx.sub(rep, o)
        return o
    if isinstance(o, list):
        return [scrub(x) for x in o]
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items()}
    return o


def finite(o):
    """Strict JSON for the phone page: a bare Infinity / NaN breaks JSON.parse (d-data 12-22: "Could not load the leaderboard")."""
    if isinstance(o, float) and not math.isfinite(o):
        return None if o != o else ("inf" if o > 0 else "-inf")
    if isinstance(o, list):
        return [finite(x) for x in o]
    if isinstance(o, dict):
        return {k: finite(v) for k, v in o.items()}
    return o


def write(lb: dict, root: str = FOUNDRY, web: str | None = WEB) -> list:
    os.makedirs(root, exist_ok=True)
    out = [os.path.join(root, "LEADERBOARD.md"), os.path.join(root, "leaderboard.json")]
    open(out[0], "w", encoding="utf-8").write(markdown(lb))
    json.dump(finite(lb), open(out[1], "w", encoding="utf-8"), indent=1, default=str, allow_nan=False)
    if web:
        os.makedirs(web, exist_ok=True)
        out.append(os.path.join(web, "leaderboard.json"))
        json.dump(finite(scrub(lb)), open(out[2], "w", encoding="utf-8"), indent=1, default=str, allow_nan=False)
    return out


# ------------------------------------------------------------------------------------------------------------ rerun
def rerun_commands(root: str = FOUNDRY) -> dict:
    cmds = {}
    for d in sorted(glob.glob(os.path.join(root, "*"))):
        if not os.path.isdir(d):
            continue
        lane = os.path.basename(d)
        for f in ("RERUN.txt", "rerun.txt", "RERUN"):
            p = os.path.join(d, f)
            if os.path.exists(p):
                ln = [x.strip() for x in open(p, encoding="utf-8") if x.strip() and not x.strip().startswith("#")]
                if ln:
                    cmds[lane] = ln[0]
                    break
        if lane not in cmds and os.path.exists(os.path.join(d, "results.json")):
            try:
                data = json.load(open(os.path.join(d, "results.json"), encoding="utf-8"))
                c = next((s.get("rerun") for s in (data if isinstance(data, list) else []) if isinstance(s, dict) and s.get("rerun")), None)
                if c:
                    cmds[lane] = c
            except (OSError, ValueError):
                pass
    return cmds


def rerun(root: str = FOUNDRY, timeout: int = 7200, run=subprocess.run) -> dict:
    log = {}
    for lane, cmd in rerun_commands(root).items():
        t0 = dt.datetime.now()
        try:
            r = run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
            log[lane] = {"cmd": cmd, "rc": r.returncode, "tail": (r.stdout + r.stderr)[-600:]}
        except subprocess.TimeoutExpired:
            log[lane] = {"cmd": cmd, "rc": "timeout", "tail": ""}
        log[lane]["seconds"] = round((dt.datetime.now() - t0).total_seconds())
    json.dump(log, open(os.path.join(root, "rerun_log.json"), "w", encoding="utf-8"), indent=1)
    return log


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rerun", action="store_true")
    ap.add_argument("--root", default=FOUNDRY)
    ap.add_argument("--web", default=WEB)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    if a.rerun:
        sys.path.insert(0, ROOT)
        from tools.quant import harness as H
        print("1m:", H.span_1m("NQ"), "| order flow:", H.of_status("NQ")["why"])
        for lane, r in rerun(a.root).items():
            print(f"  rerun {lane}: rc {r['rc']} ({r['seconds']} s)")
    lb = merge(a.root)
    paths = write(lb, a.root, a.web or None)
    print(f"{lb['tested']} tested, {lb['survived']} survived; {lb['n_variants_total']} variants wave-wide; lanes: {', '.join(lb['lanes']) or 'none'}")
    for r in lb["misses"][:3]:
        print(f"  closest miss: {r['name']} ({r['lane']}) failed {', '.join(r['failed'])}")
    if not a.quiet:
        print("wrote " + ", ".join(os.path.relpath(p, ROOT) for p in paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
