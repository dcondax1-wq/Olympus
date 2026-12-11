"""POSEIDON graduation gate (day-of-ready 2026-12-01; pre-registered in research/orderflow/DESIGN_graduation.md). Stdlib only.

ONE implementation of the gate, read by the PC's status post (ck.og + the OF pillar's words), Telegram /oflane and the cloud
tracker (tools/of_graduate.py). It only COUNTS: it never arms, routes, sizes or switches anything. A pass means "the owner may be
ASKED" (one Decide card); his yes and his own live phrase are always the next step.

Inputs:
  sim   the practice lane's closed, filled Sim trades, oldest first: [{"day", "usd" ($ after costs), "R"?, "gap"? (ticks worse than
        the paper bot's E5 model fill; + = worse)}]. On the PC: data/of_lane_state.json "closes" (engine/of_lane); in the cloud:
        the shipped day files' sim_rows when they exist.
  oos   research/orderflow/oos/result.json (tools/of_oos_night.py) or None.
  ladder research/evalplan/ladder.json or None (only its "stopped" is read).

    python -X utf8 -m engine.of_grad          this PC's graduation status (plain words)
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESIGN = "research/orderflow/DESIGN_graduation.md"
FWD_FROM = "2026-11-28"          # the practice lane's forward days (DESIGN_paper_v2: forward days from 2026-11-28)
N_JUDGE = 30                     # judged ONCE on the first 30 Sim trades
PF_MIN = 1.20                    # PF ($) of those 30
DD_MULT = 6.0                    # max drawdown <= 6 x the lane's risk a trade
GAP_MAX, GAP_MIN_N = 2.0, 10     # fills on average <= 2 ticks worse than the E5 model, judged once >= 10 fills are measured
STOP_AFTER = 10                  # the early stop rule applies after >= 10 trades
OOS_HALF_N, OOS_HALF_PF = 10, 1.30
RISK_DEFAULT = 200.0             # engine/of_lane DEFAULT_CFG risk_usd
RATE_DAY = 40 / 43               # lane A trades a session on the 43 real tick days (1 a day cap: at most 1)
CARD_ID = "poseidon-graduated"
CARD_ACCOUNT, CARD_USD = "Zlarior 25K #2", 100   # research/evalplan/PLAN.md step 2 (pre-registered there)


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _f(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ the numbers
def stats(sim: list) -> dict:
    """Count, won, PF ($), net $, max drawdown $, R (where known), fills vs model (where known). Pure."""
    usd = [float(t.get("usd") or 0.0) for t in sim]
    gw, gl = sum(u for u in usd if u > 0), -sum(u for u in usd if u < 0)
    eq = peak = dd = 0.0
    for u in usd:
        eq += u
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    R = [x for x in (_f(t.get("R")) for t in sim) if x is not None]
    gaps = [x for x in (_f(t.get("gap")) for t in sim) if x is not None]
    return {"n": len(sim), "won": sum(1 for u in usd if u > 0), "usd": round(sum(usd), 2),
            "pf": (round(gw / gl, 2) if gl > 0 else (None if gw <= 0 else 99.0)), "dd": round(dd, 2),
            "R_n": len(R), "R": round(sum(R), 2) if R else None, "mean_R": round(sum(R) / len(R), 3) if R else None,
            "gap_n": len(gaps), "gap": round(sum(gaps) / len(gaps), 2) if gaps else None,
            "first": sim[0].get("day") if sim else None, "last": sim[-1].get("day") if sim else None}


def sim_gate(sim: list, risk_usd: float = RISK_DEFAULT) -> tuple[str, str, dict]:
    """("watching" | "passed" | "failed", why, stats of the judged trades). Judged once on the first N_JUDGE; stop rule any time
    after STOP_AFTER trades."""
    risk = float(risk_usd or RISK_DEFAULT)
    lim = DD_MULT * risk
    sim = [t for t in sim or [] if str(t.get("day") or "") >= FWD_FROM]
    eq = peak = 0.0
    for i, t in enumerate(sim[:N_JUDGE], 1):           # the stop rule on the trades that are judged
        eq += float(t.get("usd") or 0.0)
        peak = max(peak, eq)
        if i >= STOP_AFTER and eq <= -lim:
            return "failed", f"stopped: Sim net ${eq:,.0f} after {i} trades (stop at -${lim:,.0f})", stats(sim[:i])
        if i >= STOP_AFTER and peak - eq > lim:
            return "failed", f"stopped: Sim drawdown ${peak - eq:,.0f} after {i} trades (stop above ${lim:,.0f})", stats(sim[:i])
    if len(sim) < N_JUDGE:
        st = stats(sim)
        return "watching", f"{len(sim)} / {N_JUDGE} Sim trades", st
    st = stats(sim[:N_JUDGE])
    miss = []
    if st["pf"] is None or st["pf"] < PF_MIN:
        miss.append(f"PF {st['pf']} < {PF_MIN}")
    if st["usd"] <= 0:
        miss.append(f"net ${st['usd']:,.0f}")
    if st["dd"] > lim:
        miss.append(f"drawdown ${st['dd']:,.0f} > ${lim:,.0f}")
    if st["gap_n"] >= GAP_MIN_N and st["gap"] is not None and st["gap"] > GAP_MAX:
        miss.append(f"fills {st['gap']:.1f} ticks worse than the model (max {GAP_MAX:.0f})")
    if miss:
        return "failed", f"first {N_JUDGE} Sim trades missed: " + ", ".join(miss), st
    return "passed", (f"first {N_JUDGE} Sim trades: PF {st['pf']}, {'+' if st['usd'] >= 0 else '-'}${abs(st['usd']):,.0f}, "
                      f"drawdown ${st['dd']:,.0f}" + (f", fills {st['gap']:+.1f} ticks vs model" if st["gap"] is not None else "")), st


def oos_gate(oos: dict | None) -> tuple[str, str]:
    """("pending" | "passed" | "failed", why) of the full-year out-of-sample check (research/orderflow/oos/result.json)."""
    if not isinstance(oos, dict) or not oos.get("verdict"):
        return "pending", "full-year check not run yet (the PC's year of tick days has not reached the cloud)"
    v = str(oos.get("verdict"))
    if v == "weak":
        la = oos.get("laneA") if isinstance(oos.get("laneA"), dict) else {}
        return "pending", f"full-year check: too few out-of-sample trades yet ({la.get('n') or 0} of 20)"
    if v != "pass":
        return "failed", "full-year check failed: " + str(oos.get("line") or v)[:160]
    halves = (oos.get("laneA") if isinstance(oos.get("laneA"), dict) else {}).get("new_halves")
    if not isinstance(halves, dict) or not all(isinstance(halves.get(h), dict) for h in ("a", "b")):
        return "pending", "full-year check passed its own rule; the two out-of-sample halves are not computed yet (re-run oos)"
    bits, bad, thin = [], [], []
    for h, nm in (("a", "older half"), ("b", "newer half")):
        x = halves[h]
        n, pf = int(x.get("n") or 0), _f(x.get("pf"))
        bits.append(f"{nm} {n} trades PF {pf}")
        if n < OOS_HALF_N:
            thin.append(nm)
        elif pf is None or pf < OOS_HALF_PF:
            bad.append(nm)
    if bad:
        return "failed", "full-year check: " + ", ".join(bits) + f" (needs PF >= {OOS_HALF_PF} in both)"
    if thin:
        return "pending", "full-year check: " + ", ".join(bits) + f" (needs >= {OOS_HALF_N} trades a half)"
    return "passed", "full-year check: " + ", ".join(bits)


def evaluate(sim: list, oos: dict | None = None, ladder: dict | None = None, risk_usd: float = RISK_DEFAULT,
             sim_result: tuple | None = None, all_stats: dict | None = None) -> dict:
    """The whole gate -> {"status": watching | graduated | failed, "why", "sim": {...}, "oos": {...}, "ladder", "line"}. Pure.
    sim_result = (status, why, judged stats) already judged elsewhere (the cloud reading the PC's ck.og), with all_stats."""
    s_st, s_why, s_stats = sim_result or sim_gate(sim, risk_usd)
    o_st, o_why = oos_gate(oos)
    stopped = (ladder or {}).get("stopped") if isinstance(ladder, dict) else None
    l_st = "failed" if stopped else "ok"
    l_why = ("paper ladder stopped: " + str((stopped.get("why") if isinstance(stopped, dict) else stopped) or "")[:120]) if stopped \
        else "paper ladder not stopped"
    if "failed" in (s_st, o_st, l_st):
        status = "failed"
        why = "; ".join(w for st, w in ((s_st, s_why), (o_st, o_why), (l_st, l_why)) if st == "failed")
    elif s_st == "passed" and o_st == "passed":
        status, why = "graduated", f"{s_why}; {o_why}"
    else:
        status, why = "watching", f"{s_why}; {o_why}"
    all_st = all_stats or stats([t for t in sim or [] if str(t.get("day") or "") >= FWD_FROM])
    left = max(0, N_JUDGE - all_st["n"])
    return {"v": 1, "design": DESIGN, "status": status, "why": why, "risk_usd": float(risk_usd or RISK_DEFAULT),
            "sim": {"status": s_st, "why": s_why, "judged": s_stats, "all": all_st, "need": N_JUDGE, "left": left,
                    "eta_days": int(-(-left // RATE_DAY)) if left else 0},
            "oos": {"status": o_st, "why": o_why, "line": (oos or {}).get("line") if isinstance(oos, dict) else None},
            "ladder": {"status": l_st, "why": l_why}, "line": line(status, all_st, o_st, why)}


def line(status, st, o_st, why="") -> str:
    head = {"graduated": "GRADUATED - your yes needed", "failed": "FAILED (stays on Sim)", "watching": "watching"}.get(status, status)
    money = f"{'+' if st['usd'] >= 0 else '-'}${abs(st['usd']):,.0f}"
    s = (f"POSEIDON graduation: {head}. Sim {st['n']}/{N_JUDGE} trades, PF {st['pf'] if st['pf'] is not None else '-'}, {money}, "
         f"drawdown ${st['dd']:,.0f}" + (f", fills {st['gap']:+.1f} ticks vs model" if st.get("gap") is not None else "")
         + f"; year check {o_st}.")
    if status == "failed":
        s += f" {why[:160]}"
    return s


# ------------------------------------------------------------------------------------------------ the PC side
def lane_sim(S: dict | None) -> list:
    """The practice lane's closed filled trades from data/of_lane_state.json "closes" (engine/of_lane keeps them across days):
    [{"day", "usd", "R", "gap", "id"}] oldest first, forward days only."""
    out = []
    for c in (S or {}).get("closes") or []:
        if not isinstance(c, dict) or str(c.get("day") or "") < FWD_FROM or c.get("pnl") is None:
            continue
        if c.get("rule"):
            continue                                      # w1211: POSEIDON's HC / DF practice rows are judged by g10_gate, not here
        usd = _f(c.get("pnl"))
        if usd is None or usd != usd:
            continue                                      # a bad row is skipped, never the whole block lost
        out.append({"day": str(c["day"]), "usd": usd, "R": c.get("R"), "gap": c.get("gap"), "id": c.get("id"), "t": c.get("t")})
    out.sort(key=lambda t: (t["day"], _f(t.get("t")) or 0))
    return out


# ------------------------------------------------------------------------------------------------ G10 (w1211 of-live, PROPOSAL)
# research/wave1211/of-live/DESIGN.md (pre-registered before any HC / DF Sim trade): Sim proves EXECUTION, the PC's year proves
# EDGE. Honest flag: written AFTER seeing HC's year PF 1.22 (its own frozen bar was 1.30), so a pass is an owner risk decision,
# not proof. Counted here, never acted on: the owner's yes on the Decide card + his own live phrase are always the next step.
G10_N, G10_GAP, G10_LOSS_MULT = 10, 2.0, 3.0
G10_YEAR = {"n": 60, "pf": 1.15}           # the PC's full-year out-of-sample HC: >= 60 trades, PF >= 1.15, each 2026 half >= 0
HD_RISK_DEFAULT = 410.0


def hd_sim(S: dict | None) -> list:
    """POSEIDON's HC / DF practice closes (engine/of_lane hd_step), oldest first: [{"day", "usd", "R", "gap", "id", "rule"}]."""
    out = []
    for c in (S or {}).get("closes") or []:
        if not isinstance(c, dict) or not c.get("rule") or c.get("pnl") is None:
            continue
        usd = _f(c.get("pnl"))
        if usd is None or usd != usd:
            continue
        out.append({"day": str(c.get("day") or ""), "usd": usd, "R": c.get("R"), "gap": c.get("gap"), "id": c.get("id"),
                    "rule": c.get("rule"), "t": c.get("t")})
    out.sort(key=lambda t: (t["day"], _f(t.get("t")) or 0))
    return out


def g10_gate(sim: list, year: dict | None, errors: int = 0, ladder_stopped: bool = False,
             risk_usd: float = HD_RISK_DEFAULT) -> tuple[str, str]:
    """("watching" | "passed" | "failed", why). year = the PC's HC out-of-sample {"n", "pf", "h1", "h2"} ($ per half) or None
    (= pending). Judged ONCE on the first G10_N practice trades; errors = order errors seen by the lane (unprotected position,
    missed flat, double send)."""
    if ladder_stopped:
        return "failed", "the paper ladder is stopped"
    if errors:
        return "failed", f"{errors} order error(s) on the practice account"
    sim = list(sim or [])[:G10_N]
    st = stats(sim)
    lim = G10_LOSS_MULT * float(risk_usd or HD_RISK_DEFAULT)
    if len(sim) >= 1 and st["usd"] <= -lim:
        return "failed", f"practice net ${st['usd']:,.0f} <= -${lim:,.0f} (3 full losses)"
    if len(sim) < G10_N:
        return "watching", f"{len(sim)} of {G10_N} HC / DF practice trades"
    if st["gap_n"] >= 1 and (st["gap"] or 0) > G10_GAP:
        return "failed", f"fills {st['gap']:.1f} ticks worse than the model on average (max {G10_GAP:g})"
    y = year or {}
    if not y:
        return "watching", "the PC's full-year HC numbers are not in"
    ok_y = (int(y.get("n") or 0) >= G10_YEAR["n"] and float(y.get("pf") or 0) >= G10_YEAR["pf"]
            and float(y.get("h1") or 0) >= 0 and float(y.get("h2") or 0) >= 0)
    if not ok_y:
        return "failed", "the full-year HC check is under the G10 bar (>= 60 trades, PF >= 1.15, both halves >= 0)"
    return "passed", f"{G10_N} practice trades, fills ok, net ${st['usd']:,.0f}; year HC {y.get('n')} trades PF {y.get('pf')}"


ST_CODE = {"watching": "w", "graduated": "g", "failed": "f"}
SIM_CODE = {"watching": "w", "passed": "p", "failed": "f"}
OOS_CODE = {"pending": "p", "passed": "y", "failed": "n"}


def tiny(root: str = ROOT, now: float | None = None) -> dict | None:
    """The status-post block ck.og (<= ~160 bytes, stdlib, never raises): {"on" 1/0, "a" Sim name, "n" Sim trades, "need" 30,
    "pf", "usd" (Sim $), "dd", "gap" (ticks vs model) , "st" w/g/f, "y" year check p/y/n, "last" last Sim trade day (MM-DD),
    "run" 1/0 the lane runner's heartbeat < 2 min old, "td" today's lane result in a few words}.
    day-autotruth 2026-12-01 (the PC's 17:15 ET post had ck.og null on pc 009abfde0): it ALWAYS reports now. A lane never set up
    (no data/of_lane.json / of_lane_state.json) = {"on": 0, "n": 0, "need": 30, "st": "w", ...} ("watching 0 of 30, lane OFF"); an odd
    year-check / ladder file or a bad row is read around, never a lost block; a fault anywhere = the same zero block + "err" (the
    exception's class name). Never None."""
    try:
        import re
        d = os.path.join(root, "data")
        cfg, S = _rj(os.path.join(d, "of_lane.json")), _rj(os.path.join(d, "of_lane_state.json"))
        cfg, S = cfg if isinstance(cfg, dict) else {}, S if isinstance(S, dict) else {}
        now = time.time() if now is None else float(now)
        oos = _rj(os.path.join(root, "research", "orderflow", "oos", "result.json"))
        lad = _rj(os.path.join(root, "research", "evalplan", "ladder.json"))
        risk = _f(cfg.get("risk_usd")) or RISK_DEFAULT
        sim = lane_sim(S)
        try:
            doc = evaluate(sim, oos, lad, risk)
        except Exception:  # noqa: BLE001                 an odd year-check / ladder file: judge the Sim lane alone
            doc = evaluate(sim, None, None, risk)
        st = doc["sim"]["all"]
        acct = str(cfg.get("account") or "Sim102").strip()
        beat = _rj(os.path.join(d, "of_lane_run.json")) or {}
        out = {"on": int(cfg.get("on") is True), "a": acct if re.match(r"^(Sim|Playback)\d+$", acct) else "not Sim",
               "n": st["n"], "need": N_JUDGE, "pf": st["pf"], "usd": round(st["usd"]), "dd": round(st["dd"]),
               "gap": st["gap"], "st": ST_CODE.get(doc["status"], "w"), "ss": SIM_CODE.get(doc["sim"]["status"], "w"),
               "y": OOS_CODE.get(doc["oos"]["status"], "p"),
               "last": (st["last"] or "")[5:] or None, "run": int(now - float(beat.get("t") or 0) < 120)}
        td = today_words(S, now)
        if td:
            out["td"] = td
        hn = len(hd_sim(S))                       # w1211: POSEIDON's HC / DF practice trades (G10 counts the first 10)
        if hn:
            out["h"] = hn
        return {k: v for k, v in out.items() if v is not None}
    except Exception as e:  # noqa: BLE001
        return zero_block(e.__class__.__name__)


def zero_block(err: str | None = None) -> dict:
    """ck.og when nothing can be read: watching, 0 of 30 Sim trades, lane OFF (+ "err" = what failed)."""
    out = {"on": 0, "a": "Sim102", "n": 0, "need": N_JUDGE, "usd": 0, "dd": 0, "st": "w", "ss": "w", "y": "p", "run": 0}
    if err:
        out["err"] = str(err)[:40]
    return out


def today_words(S: dict, now: float) -> str | None:
    """Today's lane result in <= 40 chars: 'won +2.0R' / 'lost -1.0R' / 'open' / 'skipped: news' / None (nothing yet)."""
    try:
        import datetime as dt
        from zoneinfo import ZoneInfo
        day = dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
        if S.get("day") != day:
            return None
        tr = [t for t in S.get("trades") or [] if isinstance(t, dict) and t.get("day") == day]
        if not tr:
            return None
        t = next((x for x in reversed(tr) if x.get("filled")), tr[-1])
        if t.get("status") in ("sending", "open", "fallback"):
            return "open"
        if t.get("status") == "closed" and t.get("filled") and t.get("pnl") is not None:
            r = _f(t.get("R"))
            return ("won" if float(t["pnl"]) > 0 else "lost") + (f" {r:+.1f}R" if r is not None else "")
        try:
            from .oflive import _short_why
            return (_short_why(t.get("why")) or t.get("status") or "")[:40] or None
        except Exception:  # noqa: BLE001
            return str(t.get("status") or "")[:40] or None
    except Exception:  # noqa: BLE001
        return None


def pillar_words(og: dict | None) -> str | None:
    """The OF pillar's lane part: 'Sim lane ON: 3/30 trades, PF 1.40, +$120; year check pending'."""
    if not isinstance(og, dict):
        return None
    if not og.get("on") and not og.get("n"):
        return "Sim lane OFF (/oflane on)"
    yr = {"p": "pending", "y": "passed", "n": "failed"}.get(og.get("y"), "pending")
    usd = og.get("usd") or 0
    s = (f"Sim lane {'ON' if og.get('on') else 'OFF'}: {og.get('n', 0)}/{og.get('need', N_JUDGE)} trades"
         + ((", no loss yet" if og["pf"] >= 99 else f", PF {og['pf']:.2f}") if isinstance(og.get("pf"), (int, float)) else "")
         + f", {'+' if usd >= 0 else '-'}${abs(usd):,.0f}; year check {yr}")
    if og.get("st") == "g":
        s += "; GRADUATED (your yes)"
    elif og.get("st") == "f":
        s += "; failed, stays Sim"
    return s


def status_text(root: str = ROOT, now=None) -> str:
    S = _rj(os.path.join(root, "data", "of_lane_state.json")) or {}
    cfg = _rj(os.path.join(root, "data", "of_lane.json")) or {}
    doc = evaluate(lane_sim(S), _rj(os.path.join(root, "research", "orderflow", "oos", "result.json")),
                   _rj(os.path.join(root, "research", "evalplan", "ladder.json")), _f(cfg.get("risk_usd")) or RISK_DEFAULT)
    return doc["line"] + ("" if doc["status"] == "failed" else f" Why: {doc['why']}.")


if __name__ == "__main__":
    print(status_text())
    sys.exit(0)
