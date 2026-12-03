"""CORE builder (DASH v7 lane core, 2026-12-03). CLOUD ONLY, READ ONLY: gathers the simulations we already ran into
tools/web_public/nq/core.json for the deck's Core section (nq/x-core.js). Never runs a sim, never invents a number:
a value that is not in a source file is written as null (the page shows "—").

Sources (each run keeps its own date):
  tools/web_public/nq/payfan.json            per-account 60-session fan (p10/p50/p90), pass odds, first payout, blow-up (nightly)
  research/lab/montecarlo.json               LIT eval study: 4,000 resampled Builder 50K evals (2026 sessions)
  research/fleetplan-2026-12-02/results.json fleet money plan K: 2,000 runs, cash to the owner by Mar 31 (2026 H2-like market)

    python -X utf8 tools/core_build.py
BLITZ never appears; accounts are named by lane (no broker ids).
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "core.json")
PAYFAN = os.path.join(ROOT, "tools", "web_public", "nq", "payfan.json")
MC = os.path.join(ROOT, "research", "lab", "montecarlo.json")
LANE = {"Zlarior 50K": "Builder 50K", "ATLAS 25K": "ATLAS 25K", "Zlarior 25K #2": "25K #2"}   # same names as the Accounts lane
FLEET_PLAN = "K 2 Rapids now, re-buy every dead Rapid + re-buy Builders"


def _load(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _day(s):
    m = re.search(r"\d{4}-\d{2}-\d{2}", str(s or ""))
    return m.group(0) if m else None


def _num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def accounts(pf):
    out = []
    if not pf:
        return out
    made = _day(pf.get("built"))
    for name, a in (pf.get("accounts") or {}).items():
        if "blitz" in name.lower():
            continue
        fan = a.get("fan") or {}
        p50 = fan.get("p50") or []
        stage = a.get("stage")
        out.append({
            "name": LANE.get(name, name.split(" ", 1)[-1] if name.lower().startswith("zlarior") else name),
            "stage": stage, "plan": a.get("plan"),
            "n": _num(pf.get("n")), "made": made, "asof": pf.get("asof"), "horizon": _num(pf.get("horizon")),
            "start": _num(a.get("start_profit")),
            "from": (pf.get("dates") or [None])[0], "to": (pf.get("dates") or [None])[-1],
            "fan": {k: fan.get(k) or [] for k in ("p10", "p50", "p90")},
            "pass_odds": _num(a.get("p_pass_by_end")) if stage == "eval" else None,
            "pass_median": _num(a.get("pass_median_session")) if stage == "eval" else None,
            "pass_median_date": a.get("pass_median_session_date") if stage == "eval" else None,
            "pass_line": _num((a.get("lines") or {}).get("pass")),
            "first_odds": _num(a.get("p_first_by_end")),
            "first_median": _num(a.get("first_median_session")),
            "first_median_date": a.get("first_median_session_date"),
            "ruin": _num(a.get("blowup_pct")),
            # the fan end is a payout figure only where the fan counts payouts (funded: balance + payouts taken, gross)
            "payout_p50": _num(p50[-1]) if (stage == "funded" and p50) else None,
            "fan_means": a.get("paid_note"),
            # the run's own sample paths live in nq/payfan_paths.json under this key (x-core loads them lazily)
            "paths_key": LANE.get(name, name),
        })
    order = {"Builder 50K": 0, "25K #2": 1, "ATLAS 25K": 2}
    out.sort(key=lambda r: order.get(r["name"], 9))
    return out


def lit_study(mc):
    if not mc:
        return None
    pr = mc.get("prob") or {}
    case = next((c for c in mc.get("cases") or [] if c.get("mode") == "live"), {})
    return {"id": "lit", "title": "LIT eval study", "what": "Builder 50K evals, 60 sessions, 2026 market, live sizing, costs in",
            "n": _num(case.get("n")), "made": _day(mc.get("built")),
            "pass_odds": _num(pr.get("pass_60")), "median_days": _num(pr.get("pass_days_median")),
            "ruin": _num(pr.get("fail_60")), "dd_p90": _num(pr.get("dd_p90")),
            # every 6th of the study's stored sample paths (real simulated evals, $ profit by session): the light paths drawn
            "paths": [{"r": (q.get("result") or "?")[:1], "y": [round(v - 50000) for v in q.get("days") or []]}
                      for q in (mc.get("paths") or [])[::6]],
            "pass_line": 3000, "floor": -2000,
            "steps": [{"label": w, "pass": _num(pr.get("pass_" + w)), "fail": _num(pr.get("fail_" + w))}
                      for w in ("2w", "3w", "4w", "6w")]}


def fleet_study():
    dirs = sorted(glob.glob(os.path.join(ROOT, "research", "fleetplan-*")))
    for d in reversed(dirs):
        r = _load(os.path.join(d, "results.json"))
        k = ((r or {}).get("main") or {}).get(FLEET_PLAN, {}).get("H2")
        if not k:
            continue
        meta = r.get("meta") or {}
        cps = meta.get("checkpoints") or {}
        return {"id": "fleet", "title": "Fleet plan K", "what": "cash to you after fees, Jul-Oct-like market",
                "n": _num(meta.get("n")), "made": _day(os.path.basename(d)),
                "points": [{"key": c, "date": cps.get(c), "p10": _num(k[c].get("p10")), "p50": _num(k[c].get("p50")),
                            "p90": _num(k[c].get("p90")), "mean": _num(k[c].get("net"))} for c in ("d30", "d60", "d90", "d120") if c in k],
                "below0": _num(k.get("p_net_below0")), "fees_max": _num(k.get("fees_max"))}
    return None


HUBS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
DISTRICT = os.path.join(ROOT, "tools", "web_public", "nq", "district.json")
HUB_ORDER = [("dayplan", "Day plan"), ("news", "News brain"), ("liquidity", "Liquidity map"), ("intermarket", "Intermarket"),
             ("orderflow", "Order flow"), ("edge", "Edge lab"), ("twins", "Twins")]


STAT_ROW = {"intermarket": "Regime call", "orderflow": "Who was in control", "twins": "LIT twins say"}   # the row that says the most


def _short(v, n=30):
    """the first clause of a hub's own value text ('DOWN to 27,039.75 (equal lows (stops)) 32%' -> 'DOWN to 27,039.75 32%'):
    brackets dropped, cut at ', ' / ';' / ':'; never a new number"""
    s = str(v or "")
    for _ in range(3):
        s = re.sub(r"\([^()]*\)", "", s)
    s = re.split(r",\s|;|:\s", s)[0]
    return re.sub(r"\s+", " ", s).strip()[:n]


def _stat(hid, h, today):
    if hid == "news":   # "Next big one: Jobs report (NFP) Fri 08:30 ET - ..." -> the next big release, the hub's own words
        m = re.match(r"Next big one:\s*(.+?)\s+-\s", str(h.get("headline") or ""))
        if m:
            return {"k": "next big release", "v": _short(re.sub(r"^[^(]*\((\w+)\)", r"\1", m.group(1)), 34)}
    want = STAT_ROW.get(hid)
    row = next((r for r in today if r.get("k") == want), None) if want else None
    row = row or (today[0] if today else None)
    return {"k": row["k"], "v": _short(row.get("v"))} if row else None


def district(core):
    """DASH v8 research district (dash8-core): one tower per research hub, from the hubs' own published outputs
    (tools/web_public/nq/hubs/*.json, built nightly by tools/hubs/nightly.py) + the odds sims (core.json). Nothing computed here
    except a hub's own hits / tries as a percent; a hub file that is missing is left out."""
    towers = []
    for hid, name in HUB_ORDER:
        h = _load(os.path.join(HUBS, hid + ".json"))
        if not isinstance(h, dict) or not h.get("headline"):
            continue
        today = [r for r in (h.get("today") or []) if isinstance(r, dict) and r.get("k")]
        sc = h.get("score") if isinstance(h.get("score"), dict) else {}
        hits, tries = _num(sc.get("hits")), _num(sc.get("tries"))
        towers.append({
            "id": hid, "name": name, "title": h.get("title") or name, "asof": h.get("asof"), "headline": h.get("headline"),
            "status": h.get("status"),
            "stat": _stat(hid, h, today),
            "rows": [{"k": r.get("k"), "v": r.get("v"), "why": r.get("why")} for r in today[:5]],
            "score": {"hits": hits, "tries": tries, "pct": round(100.0 * hits / tries, 1) if hits is not None and tries else None,
                      "what": sc.get("what")} if tries else None,
        })
    b50 = next((a for a in core.get("accounts", []) if a.get("stage") == "eval"), None)
    odds = {"id": "odds", "name": "Odds sims", "title": "The supercomputer: simulated futures", "asof": (b50 or {}).get("made"),
            "headline": (f"{core.get('total'):,} futures simulated; {b50['name']}: {b50['pass_odds']}% pass odds, median "
                         f"{round(b50['pass_median'])} trading days") if b50 and b50.get("pass_odds") is not None and core.get("total") else None,
            "stat": {"k": (b50 or {}).get("name", "") + " pass odds", "v": f"{b50['pass_odds']}%"} if b50 and b50.get("pass_odds") is not None else None}
    sc = _load(os.path.join(HUBS, "scores.json")) or {}
    idx = _load(os.path.join(HUBS, "index.json")) or {}
    return {"v": 1, "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "hubs_built": idx.get("asof"),
            "towers": towers, "odds": odds,
            "scores": {"text": sc.get("text"), "right": _num(sc.get("right")), "calls": _num(sc.get("calls")),
                       "day": ((sc.get("days") or [{}])[-1] or {}).get("day")} if sc.get("text") else None,
            "src": "nq/hubs/*.json (tools/hubs/nightly.py) + nq/core.json"}


def build(out=OUT):
    pf = _load(PAYFAN)
    acc = accounts(pf)
    studies = [s for s in (lit_study(_load(MC)), fleet_study()) if s]
    total = sum(a["n"] or 0 for a in acc) + sum(s["n"] or 0 for s in studies)
    doc = {"v": 1, "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
           "total": total or None, "market": (pf or {}).get("market"), "state_source": (pf or {}).get("state_source"),
           "left_out": (pf or {}).get("left_out") or [],
           "runs": sorted({d for d in [a["made"] for a in acc] + [s["made"] for s in studies] if d}), "accounts": acc, "studies": studies,
           "sources": ["nq/payfan.json", "research/lab/montecarlo.json", "research/fleetplan-*/results.json"]}
    txt = json.dumps(doc, separators=(",", ":"))
    assert "blitz" not in txt.lower()
    with open(out, "w", encoding="utf-8") as f:
        f.write(txt)
    return doc


if __name__ == "__main__":
    import sys
    dest = sys.argv[1] if len(sys.argv) > 1 else OUT          # tests write to a temp file (no churn in the published one)
    d = build(dest)
    ddest = sys.argv[2] if len(sys.argv) > 2 else (DISTRICT if dest == OUT else None)
    if ddest:
        dd = district(d)
        txt = json.dumps(dd, separators=(",", ":"))
        assert "blitz" not in txt.lower()
        with open(ddest, "w", encoding="utf-8") as f:
            f.write(txt)
        print("district.json:", len(dd["towers"]), "towers ->", ddest)
    print("core.json:", d["total"], "futures,", len(d["accounts"]), "accounts,", len(d["studies"]), "studies ->", dest)
