"""POSEIDON graduation tracker, the cloud half (day-of-ready 2026-12-01). PAPER / SIMULATION ONLY: it never arms, routes, sizes or
switches anything. Gate = research/orderflow/DESIGN_graduation.md, one implementation in engine/of_grad.py.

Sources (newest wins, each soft):
  Sim trades   the PC's shipped day files data/pc_days/<day>/of/NQ_lane.json.gz "sim_rows" (engine/of_lane.sim_rows) when they exist,
               else the PC's status post block ck.og (engine/of_grad.tiny: the PC judged its own full Sim book) via tools/board.
  full year    research/orderflow/oos/result.json (tools/of_oos_night.py)
  ladder       research/evalplan/ladder.json (tools/of_ladder.py; only "stopped" is read)
Writes research/orderflow/graduation.json; when the gate passes, ONE Decide card "poseidon-graduated" onto
tools/web_public/business/decisions.json (status open, never added twice, any status). The owner's yes is always the next step.

    python -X utf8 tools/of_graduate.py [--no-net] [--dry-run]
Tests: python -X utf8 -m tests.test_of_grad
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import of_grad as G  # noqa: E402

OUT = os.path.join(ROOT, "research", "orderflow", "graduation.json")
OOS = os.path.join(ROOT, "research", "orderflow", "oos", "result.json")
LADDER = os.path.join(ROOT, "research", "evalplan", "ladder.json")
DECISIONS = os.path.join(ROOT, "tools", "web_public", "business", "decisions.json")
PC_DAYS = os.path.join(ROOT, "data", "pc_days")
SIM_CODE_BACK = {"w": "watching", "p": "passed", "f": "failed"}


def _read(p, default=None):
    try:
        if p.endswith(".gz"):
            with gzip.open(p, "rt", encoding="utf-8") as fh:
                return json.load(fh)
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _write(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def day_rows(pc_days: str = PC_DAYS, risk_usd: float = G.RISK_DEFAULT) -> list:
    """Sim trades from the shipped day files: {"day", "usd", "R", "gap"}, oldest first; [] when none. "usd" = the Sim $ after costs
    (usd_1 = $ at 1 micro after $1.90, x q micros filled); a row without q (older exports) falls back to R x the lane's risk a trade,
    an estimate with no costs (marked "est"). "gap" = the fill vs the E5 model (gap_e5; older rows: fill_gap_ticks).
    red team day-of-ready-rt: before, "usd" was R x risk (no commission) and "gap" was vs the original fill, both kinder than the
    pre-registered gate (DESIGN_graduation.md: $ after costs, fills vs the E5 model)."""
    out = []
    try:
        names = sorted(d for d in os.listdir(pc_days) if len(d) == 10 and d >= G.FWD_FROM)
    except OSError:
        return out
    for d in names:
        v = _read(os.path.join(pc_days, d, "of", "NQ_lane.json.gz"))
        for r in (v.get("sim_rows") or []) if isinstance(v, dict) else []:
            if not isinstance(r, dict) or r.get("R") is None:
                continue                                   # guard-refusal rows carry no trade
            R = float(r["R"])
            q, u1 = r.get("q"), r.get("usd_1")
            usd = round(float(u1) * int(q), 2) if q and u1 is not None else round(R * float(risk_usd), 2)
            out.append({"day": r.get("day") or d, "R": R, "usd": usd, "gap": r["gap_e5"] if "gap_e5" in r else r.get("fill_gap_ticks"),
                        "id": r.get("id"), "usd_1": u1, "est": not (q and u1 is not None)})
    return out


def pc_og(fetch=None) -> dict | None:
    """The PC's newest ck.og block (engine/of_grad.tiny) from the status topic, or None."""
    try:
        if fetch is None:
            from tools import board
            fetch = board.fetch_lite
        lite = fetch() or {}
        og = (lite.get("ck") or {}).get("og")
        if isinstance(og, dict):
            return dict(og, post_t=lite.get("t"))
    except Exception:  # noqa: BLE001
        pass
    return None


def build(rows: list, og: dict | None, oos: dict | None, ladder: dict | None, risk_usd: float = G.RISK_DEFAULT) -> dict:
    """The tracker doc. The PC's own judgement (ck.og) wins when it has at least as many Sim trades as the day files."""
    src = "none yet"
    if isinstance(og, dict) and int(og.get("n") or 0) >= len(rows):
        st = {"n": int(og.get("n") or 0), "won": None, "usd": float(og.get("usd") or 0), "pf": og.get("pf"), "dd": float(og.get("dd") or 0),
              "gap": og.get("gap"), "gap_n": None, "R": None, "mean_R": None, "R_n": 0, "first": None,
              "last": og.get("last")}
        s_st = SIM_CODE_BACK.get(og.get("ss"), "watching")
        s_why = {"watching": f"{st['n']} / {G.N_JUDGE} Sim trades", "passed": f"the PC judged the first {G.N_JUDGE} Sim trades: passed",
                 "failed": "the PC judged the Sim part: failed (its stop rule or the first-30 checks)"}[s_st]
        doc = G.evaluate([], oos, ladder, risk_usd, sim_result=(s_st, s_why, st), all_stats=st)
        src = "the PC's status post (ck.og)"
    else:
        doc = G.evaluate(rows, oos, ladder, risk_usd)
        if rows:
            src = "the PC's shipped day files (NQ_lane sim_rows; $ after costs" + ("" if not any(r.get("est") for r in rows)
                                                                                  else "; some $ estimated as R x the lane's risk") + ")"
    doc["sim_source"] = src
    doc["lane"] = {k: og.get(k) for k in ("on", "a", "run", "td", "last", "post_t")} if og else None
    doc["built"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    doc["paper_only"] = True
    return doc


def card(doc: dict) -> dict:
    """The Decide card for a graduated POSEIDON (research/evalplan/PLAN.md step 2, pre-registered there)."""
    s = doc["sim"]["all"]
    risk = float(doc.get("risk_usd") or G.RISK_DEFAULT)
    per = (float(s["usd"]) / s["n"]) if s.get("n") else 0.0
    month = round(per * (G.CARD_USD / risk) * min(21 * G.RATE_DAY, 13.0))   # trades a month: the Sim pace, at most 3 a week (~13)
    return {"id": G.CARD_ID,
            "question": f"POSEIDON graduated: put it on {G.CARD_ACCOUNT} at ${G.CARD_USD} a trade?",
            "why": (f"Its pre-set gate passed (research/orderflow/DESIGN_graduation.md): {doc['why']}. "
                    f"Sim so far: {s['n']} trades, PF {s.get('pf')}, {'+' if s['usd'] >= 0 else '-'}${abs(s['usd']):,.0f} at ${risk:,.0f} risk.")[:400],
            "impact": (f"About {'+' if month >= 0 else '-'}${abs(month):,} a month at ${G.CARD_USD} a trade if the Sim pace holds "
                       f"(quiet days only, max 1 a day / 3 a week); it can be smaller than measured."),
            "impact_usd": month, "usd_month": month, "options": ["yes", "no", "later"], "status": "open",
            "source": "research/orderflow/graduation.json (tools/of_graduate.py) + research/evalplan/PLAN.md step 2",
            "applies": (f"YES = the lead builds a switch for {G.CARD_ACCOUNT} only (default OFF, NOT armed); you type the live phrase "
                        f"yourself. Its stop rule switches it off: lane A's own sum on the account <= -$300, or 10 eval trades "
                        f"<= 2 won, or the account's room under $400. NO / LATER = it keeps trading on Sim only."),
            "risk": f"At most about $300 on the eval before its stop rule turns it off (3 full ${G.CARD_USD} losses).",
            "recommend": "later", "recommend_why": "Real money is your call; the gate passed, but the edge may be smaller than measured.",
            "added": dt.date.today().isoformat(), "answered": None}


def add_card(doc: dict, path: str = DECISIONS) -> str:
    """'added' | 'exists' | 'no file' | 'not due'. Never adds an id twice (any status)."""
    if doc.get("status") != "graduated":
        return "not due"
    dec = _read(path)
    if not isinstance(dec, dict) or not isinstance(dec.get("items"), list):
        return "no file"
    if any(str(i.get("id")) == G.CARD_ID for i in dec["items"] if isinstance(i, dict)):
        return "exists"
    dec["items"].append(card(doc))
    dec["updated"] = dt.date.today().isoformat()
    _write(path, dec)
    return "added"


def run(no_net: bool = False, dry_run: bool = False, say=print, fetch=None, out: str = OUT, decisions: str = DECISIONS,
        pc_days: str = PC_DAYS, oos_path: str = OOS, ladder_path: str = LADDER) -> dict:
    try:
        lane_risk = G.RISK_DEFAULT
        og = None if no_net else pc_og(fetch)
        doc = build(day_rows(pc_days, lane_risk), og, _read(oos_path), _read(ladder_path), lane_risk)
        doc["card"] = "dry run" if dry_run else add_card(doc, decisions)
        if not dry_run:
            _write(out, doc)
        say(doc["line"] + f" (card: {doc['card']})")
        return doc
    except Exception as e:  # noqa: BLE001
        say(f"POSEIDON graduation: error {e.__class__.__name__}: {str(e)[:160]}")
        return {"error": e.__class__.__name__}


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(0 if not run(no_net="--no-net" in a, dry_run="--dry-run" in a).get("error") else 1)
