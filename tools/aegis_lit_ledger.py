"""AEGIS litbase: the LIT-only live ledger + the LIT health lines (research only, read only everywhere else).

Live sources in the repo (none is LIT-only; the 50K and the 25K #2 also run the ATLAS combo, and the trades export tags every
trade on those accounts LIT, engine/live_board.py trade_log):
  1. tools/web_public/trading/trades.json  'live' rows (the PC's data-branch ledger, to Dec 3; read with git show when the
     sparse checkout leaves it out)
  2. research/fastentry-2026-12-02/recent_fills.json  the PC status post's fills, Nov 27 - Dec 2 (no strategy tag)
  3. research/missed-audit-2026-12-01/rows.json  every twin signal x account lane, Nov 1 - Dec 1, with the live outcome
Each live trade is matched by day, minute (+-10 min) and side against the backtest twins: LIT = tools/aegis_litbase.py L1
(research/aegis/litbase/results.json slump trades, Oct 17 - Dec 3) or the missed audit's LIT lane; ATLAS = each member's own
research code (tools/atlas_members.trades, delay 0). LIT twin only = LIT (certain); ATLAS twin only = ATLAS (a LIT tag on it is a
mistag); both = UNCERTAIN; neither = UNKNOWN. Twin LIT trades with no live row on any LIT account are listed too.

    python -X utf8 tools/aegis_lit_ledger.py     # -> research/aegis/litbase/lit_live_ledger.csv + lines.json

lines.json (schema v1, read by tools/strategy_health.py): the watch / alarm / probably-broken lines of LIT_BASELINE.md, each with
its threshold, the backtest twin's current value and the live ledger's, and a status OK | AMBER | RED | PENDING (fewer trades
than the line needs). Privacy: lane names only, never an account id.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass

ET = ZoneInfo("America/New_York")
OUTD = os.path.join(ROOT, "research", "aegis", "litbase")
LEDGER = os.path.join(OUTD, "lit_live_ledger.csv")
LINES = os.path.join(OUTD, "lines.json")
TRADES_WEB = "tools/web_public/trading/trades.json"
FILLS = os.path.join(ROOT, "research", "fastentry-2026-12-02", "recent_fills.json")
AUDIT = os.path.join(ROOT, "research", "missed-audit-2026-12-01", "rows.json")
RESULTS = os.path.join(OUTD, "results.json")
LIVE_FROM = "2026-10-19"          # the PC's first live day (PC audit window)
MATCH_S = 600                     # +-10 minutes
LIT_ACCTS = ("z50k", "z25k2", "rapid25")
LABEL = {"z50k": "Zlarior 50K", "z25k2": "Zlarior 25K #2", "rapid25": "Rapid EOD 25K", "atlas25": "ATLAS 25K"}
ACCT = {"lit": "z50k", "zlarior": "z50k", "z50k": "z50k", "z25k2": "z25k2", "rapid25": "rapid25", "rapid25k": "rapid25",
        "atlas25f": "atlas25", "atlas25": "atlas25", "atlas": "atlas25",
        "50K eval": "z50k", "25K #2 eval": "z25k2", "Rapid 25K eval": "rapid25", "ATLAS funded": "atlas25"}
MEMBER = {"EMA": "EMA", "MD": "MACD", "SR": "S/R"}
COLS = ["day", "entry_et", "account", "side", "qty", "entry_px", "exit", "usd", "r", "source", "source_tag", "strategy",
        "confidence", "lit_twin", "atlas_twin", "audit", "note"]


def _t(day: str, hm: str) -> int:
    return int(dt.datetime.strptime(f"{day} {hm}", "%Y-%m-%d %H:%M").replace(tzinfo=ET).timestamp())


def _hm(t: int) -> str:
    return dt.datetime.fromtimestamp(int(t), ET).strftime("%H:%M")


def web_trades() -> dict:
    p = os.path.join(ROOT, TRADES_WEB)
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    out = subprocess.run(["git", "show", f"HEAD:{TRADES_WEB}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def live_rows() -> list:
    rows = []
    for t in web_trades().get("trades", []):
        if t.get("src") != "live" or t.get("day", "") < LIVE_FROM:
            continue
        tok = (t.get("id") or "").split(".")[1] if (t.get("id") or "").count(".") >= 2 else t.get("acct")
        rows.append({"day": t["day"], "hm": t["hm"], "acct": ACCT.get(tok, tok), "side": t["side"], "qty": t.get("q"),
                     "entry_px": t.get("e"), "exit": t.get("k"), "usd": t.get("usd"), "r": t.get("r"), "source": "trades.json (data branch)",
                     "tag": f"{t.get('bot')}{(' ' + t['m']) if t.get('m') else ''}",
                     "note": "account inferred (the row says 'lit', the only LIT account then)" if tok == "lit" else ""})
    have = {(r["acct"], r["day"], r["hm"]) for r in rows}
    for f in json.load(open(FILLS, encoding="utf-8")).get("at_rows", []):
        day, hm = f["when_et"].split()
        a = ACCT.get(f["account"], f["account"])
        if (a, day, hm) in have:
            continue
        rows.append({"day": day, "hm": hm, "acct": a, "side": "LONG" if f["dir"] > 0 else "SHORT", "qty": f.get("micros"),
                     "entry_px": f.get("fill"), "exit": f.get("exit"), "usd": f.get("usd"), "r": None,
                     "source": "PC status post (recent_fills.json)", "tag": "none", "note": ""})
        have.add((a, day, hm))
    aud = json.load(open(AUDIT, encoding="utf-8"))["rows"]
    for x in aud:
        if x["kind"] not in ("TRADED", "IDENTICAL") or not x.get("live_qty"):
            continue
        a, hm = ACCT.get(x["acct"], x["acct"]), x["when"].split()[-1]
        if (a, x["day"], hm) in have:
            continue
        rows.append({"day": x["day"], "hm": hm, "acct": a, "side": x["side"], "qty": x.get("live_qty"), "entry_px": None,
                     "exit": x.get("twin_exit"), "usd": x.get("live_usd"), "r": x.get("twin_r") if x["kind"] == "IDENTICAL" else None,
                     "source": "missed audit (rows.json)", "tag": f"{x['lane']} {x['member']}".strip(), "note": x.get("cause", "")})
        have.add((a, x["day"], hm))
    return rows


def lit_twin() -> list:
    sl = json.load(open(RESULTS, encoding="utf-8"))["slump"]["observed"]["trades_list"]
    return [{"day": t["day"], "t": t["entry_t"], "side": "LONG" if t["dir"] > 0 else "SHORT", "exit": t["exit"], "r": t["r"],
             "pnl": t["pnl"], "src": "cloud twin (aegis L1)"} for t in sl if "entry_t" in t]


def audit_lit() -> list:
    out = []
    for x in json.load(open(AUDIT, encoding="utf-8"))["rows"]:
        if x["lane"] == "LIT":
            hm = x["when"].split()[-1]
            out.append({"day": x["day"], "t": x.get("entry_t") or _t(x["day"], hm), "side": x["side"], "exit": x["twin_exit"],
                        "r": x["twin_r"], "src": "missed-audit twin", "acct": ACCT.get(x["acct"], x["acct"]), "kind": x["kind"],
                        "cause": x.get("cause", "")})
    return out


def atlas_twin() -> list:
    from tools import atlas_members as AM
    from tools import second_ema as SE
    base = SE.trades_of
    SE.trades_of = lambda E, X, span=("2021-11-01", "2026-12-31"): base(E, X, span=span)
    out = []
    try:
        for k in ("EMA", "MD", "SR"):
            for t in AM.trades(k, json.dumps({"delay": 0})):
                if t["day"] >= LIVE_FROM:
                    out.append({"day": t["day"], "t": int(t["entry_t"]), "side": "LONG" if t["dir"] > 0 else "SHORT", "member": MEMBER[k],
                                "exit": t.get("exit_kind")})
    finally:
        SE.trades_of = base
    return out


def _near(T, day, t, side):
    return [x for x in T if x["day"] == day and x["side"] == side and abs(int(x["t"]) - t) <= MATCH_S]


def classify(rows, LT, AL, AT) -> list:
    out = []
    for r in rows:
        t = _t(r["day"], r["hm"])
        lt, al, at = _near(LT, r["day"], t, r["side"]), _near(AL, r["day"], t, r["side"]), _near(AT, r["day"], t, r["side"])
        lit = lt or al
        tagged_lit = r["tag"].upper().startswith("LIT")
        if lit and not at:
            st, conf, note = "LIT", "certain", ""
        elif at and not lit:
            st, conf = f"ATLAS {at[0]['member']}", "certain"
            note = "tagged LIT by the trades export (ATLAS combo on a LIT account)" if tagged_lit else ""
        elif lit and at:
            st, conf = f"UNCERTAIN (LIT or ATLAS {at[0]['member']})", "uncertain"
            note = (("the cloud twin has no LIT trade here; " if not lt else "") + "the missed audit's LIT twin and the ATLAS "
                    f"{at[0]['member']} twin both entered {r['side'].lower()} at this minute")
        else:
            st, conf, note = "UNKNOWN", "unknown", "no twin LIT or ATLAS entry within 10 minutes"
        lt0 = (lt or al or [None])[0]
        out.append({"day": r["day"], "entry_et": r["hm"], "account": LABEL.get(r["acct"], r["acct"]), "side": r["side"], "qty": r["qty"],
                    "entry_px": r["entry_px"], "exit": r["exit"], "usd": r["usd"], "r": r["r"], "source": r["source"], "source_tag": r["tag"],
                    "strategy": st, "confidence": conf,
                    "lit_twin": f"{_hm(lt0['t'])} {lt0['exit']} {lt0['r']:+.2f}R ({lt0['src']})" if lt0 else "",
                    "atlas_twin": f"{at[0]['member']} {_hm(at[0]['t'])} {at[0]['exit']}" if at else "",
                    "audit": "; ".join(sorted({f"{x['kind']}: {x['cause']}" for x in al if x.get("acct") == r["acct"]})),
                    "note": "; ".join(n for n in (r["note"], note) if n), "_t": t, "_acct": r["acct"], "_twin_r": lt0["r"] if lt0 else None})
    return out


def twin_only(C, LT, AL) -> list:
    """LIT twin trades (cloud twin, Oct 19 on) with no live row on any LIT account: what live did instead, if the audit knows."""
    out = []
    for x in LT:
        if x["day"] < LIVE_FROM:
            continue
        if any(c["day"] == x["day"] and abs(c["_t"] - x["t"]) <= MATCH_S and c["side"] == x["side"] and c["_acct"] in LIT_ACCTS for c in C):
            continue
        aud = [a for a in AL if a["day"] == x["day"] and abs(int(a["t"]) - x["t"]) <= MATCH_S]
        why = "; ".join(sorted({f"{LABEL.get(a['acct'], a['acct'])}: {a['kind']} ({a['cause']})" for a in aud})) or \
            ("no live record in the repo (live sources end Dec 3; before Oct 28 only the data-branch rows)")
        out.append({"day": x["day"], "entry_et": _hm(x["t"]), "account": "-", "side": x["side"], "qty": "", "entry_px": "", "exit": "",
                    "usd": "", "r": "", "source": "-", "source_tag": "-", "strategy": "LIT twin only", "confidence": "no live trade",
                    "lit_twin": f"{_hm(x['t'])} {x['exit']} {x['r']:+.2f}R ({x['src']})", "atlas_twin": "", "audit": why, "note": "",
                    "_t": x["t"], "_acct": "-", "_twin_r": x["r"]})
    return out


def signals(C) -> list:
    """One row per LIT signal taken live (certain only): R from the Zlarior 50K row, else any row with R, else the twin's R when
    the audit says live = twin; $ = the sum over the accounts that took it."""
    by = {}
    for c in C:
        if c["strategy"] == "LIT" and c["confidence"] == "certain":
            by.setdefault((c["day"], c["entry_et"], c["side"]), []).append(c)
    out = []
    for (day, hm, side), L in sorted(by.items()):
        main = next((c for c in L if c["_acct"] == "z50k" and c["r"] not in (None, "")), None) or \
            next((c for c in L if c["r"] not in (None, "")), None)
        r = main["r"] if main else (L[0]["_twin_r"] if any("IDENTICAL" in c["audit"] or "TRADED" in c["audit"] for c in L) else None)
        out.append({"day": day, "entry_et": hm, "side": side, "r": None if r is None else round(float(r), 2),
                    "usd": round(sum(float(c["usd"] or 0) for c in L), 2), "accounts": [c["account"] for c in L],
                    "r_from": "live row" if main else ("twin (audit: live = twin)" if r is not None else "unknown")})
    return out


def lines(sig: list, res: dict) -> dict:
    sl = res["slump"]
    now, nx = sl["now"], sl["next10"]
    last_day = res["data"]["nq_5m_last_day"]
    live = [s for s in sig if s["r"] is not None]

    def live_part(n, after=None):
        L = [s for s in live if after is None or s["day"] > after]
        L = L if after is not None else L[-n:]
        L = L[:n] if after is not None else L
        v = {"trades": len(L), "of": n, "sum_r": round(sum(s["r"] for s in L), 2), "net_usd": round(sum(s["usd"] for s in L)),
             "since": L[0]["day"] if L else None}
        return v

    def st(v, red, amber, n):
        if v["trades"] < n:
            return "PENDING"
        return "RED" if v["sum_r"] <= red else "AMBER" if v["sum_r"] <= amber else "OK"

    out = []
    defs = [("alarm_10", "alarm", "Last 10 LIT trades", 10, "look closer (not a stop)"),
            ("watch_20", "watch", "Last 20 LIT trades", 20, "watch: if RED, look closer; not proof on its own"),
            ("confirm_30", "confirm", "Last 30 LIT trades", 30, "confirms a broken LIT together with broken_next10")]
    for lid, kind, label, n, action in defs:
        w = now[str(n)]
        tw = {"trades": n, "of": n, "sum_r": w["sum_r"], "net_usd": w["net"], "since": w["from"]}
        tw["status"] = w["status"]
        lv = live_part(n)
        lv["status"] = st(lv, w["red_r"], w["amber_r"], n)
        out.append({"id": lid, "kind": kind, "label": label, "n": n, "red_below_r": w["red_r"], "amber_below_r": w["amber_r"],
                    "red_below_usd": w["red_usd"], "p_one_look": 0.05, "action": action,
                    "fired_in_backtest": f"{w['backtest_red_episodes']} times (Jan 1-Oct 16 2026)", "twin": tw, "live": lv})
    tw = {"trades": 0, "of": 10, "sum_r": 0.0, "net_usd": 0, "since": None, "status": "PENDING"}
    lv = live_part(10, after=last_day)
    lv["status"] = st(lv, nx["broken_if_next10_below_r"], nx["broken_if_next10_below_r"], 10)
    out.append({"id": "broken_next10", "kind": "probably_broken", "label": f"The 10 LIT trades after {last_day}", "n": 10,
                "after": last_day, "red_below_r": nx["broken_if_next10_below_r"], "amber_below_r": nx["broken_if_next10_below_r"],
                "red_below_usd": nx["broken_if_next10_below_usd"], "p_one_look": nx["p_two_blocks"],
                "action": "probably broken: pausing LIT is the owner's call",
                "fired_in_backtest": "a second 10-trade block in a row below the 1-in-20 line: about 1 in 400 for a healthy LIT",
                "twin": tw, "live": lv,
                "watch_20_trips_if_these_10_below_r": nx["red20_if_next10_below_r"],
                "watch_20_trip_chance_healthy": nx["p_red20_healthy"]})
    order = {"RED": 3, "AMBER": 2, "OK": 1, "PENDING": 0}
    worst = max((ln["twin"]["status"] for ln in out), key=lambda s: order[s])
    pb = next(ln for ln in out if ln["id"] == "broken_next10")
    say = ("LIT probably broken: the 10 trades after the slump also fell below -4.2R" if "RED" in (pb["twin"]["status"], pb["live"]["status"])
           else f"10-trade alarm {now['10']['status']} ({now['10']['sum_r']:+}R); 20-trade watch {now['20']['status']} "
                f"({now['20']['sum_r']:+}R); probably-broken line pending ({pb['twin']['trades']} of 10 trades after {last_day})")
    red = {ln["id"] for ln in out if "RED" in (ln["twin"]["status"], ln["live"]["status"])}
    action = ("probably broken: pause LIT and review (the owner's call)" if "broken_next10" in red
              else "broken if the next 10 trades confirm it: review now" if "confirm_30" in red
              else "look closer (not a stop)" if red else "none")
    return {"v": 1, "strategy": "LIT", "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "unit": "R = a trade's $ / its planned $ risk; thresholds' $ at the LIT size rule ($800 up to a 20-pt stop); "
                    "live net_usd = real $ summed over the accounts that took each trade",
            "status": worst, "action": action, "probably_broken": "broken_next10" in red, "say": say,
            "statuses": "OK | AMBER (below the higher reference line) | RED (below both) | PENDING (fewer trades than the line needs)",
            "lines": out,
            "sources": {"twin": f"tools/aegis_litbase.py L1 (backtest twin of the live config) to {last_day}",
                        "live": f"research/aegis/litbase/lit_live_ledger.csv: {len(live)} certain live LIT signals with R "
                                f"({', '.join(s['day'] for s in live)}); live sources in the repo end {max((s['day'] for s in sig), default='-')}",
                        "thresholds": "research/aegis/litbase/PREREG.md addendum + LIT_BASELINE.md (5th percentile, 2026 H1 and Jul 1-Oct 16)"},
            "live_signals": sig}


def main():
    res = json.load(open(RESULTS, encoding="utf-8"))
    LT, AL, AT = lit_twin(), audit_lit(), atlas_twin()
    C = classify(live_rows(), LT, AL, AT)
    rows = sorted(C + twin_only(C, LT, AL), key=lambda c: (c["_t"], c["account"]))
    with open(LEDGER, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for c in rows:
            w.writerow(["" if c[k] is None else c[k] for k in COLS])
    sig = signals(C)
    L = lines(sig, res)
    json.dump(L, open(LINES, "w", encoding="utf-8"), indent=1)
    n = {}
    for c in rows:
        n[c["strategy"].split(" (")[0]] = n.get(c["strategy"].split(" (")[0], 0) + 1
    print("rows", len(rows), n)
    print("LIT signals", [(s["day"], s["entry_et"], s["r"], s["usd"]) for s in sig])
    print("lines", L["status"], L["say"])
    return {"rows": rows, "signals": sig, "lines": L}


if __name__ == "__main__":
    main()
