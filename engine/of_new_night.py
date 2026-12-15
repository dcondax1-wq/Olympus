"""The PC's nightly ORDER-FLOW FILTERS round-2 test (night-1215-ofnew 2026-12-15). READ-ONLY + PAPER: never trades, sizes, arms or routes.

Runs engine/of_new.py (4 order-flow reads - VPIN toxicity, excess tail at the sweep extreme, sweep outside the developing value
area, opening-range imbalance - as SKIP rules on the frozen LIT / ATLAS backtest ledger research/night-1215/ofnew/entries.json;
pre-registered in research/night-1215/ofnew/DESIGN.md; sha256 FROZEN_SHA below) on the PC's own per-day order-flow summaries
(logs/datapipe/days/<day>/of/NQ_bars5m.csv.gz + NQ_fp5m.csv.gz, never the raw ticks). The whole run is small (one load of the
summaries + ~380 entries: seconds), so there is no per-day cache: it runs again only when a day file is new or changed, bounded by
budget_s (skips when less than MIN_S is left). Only outside 09:25-16:10 ET on weekdays (engine/of_cands._quiet; its caller
engine/tickrec.autopilot also stops 15 min before 02:00 ET). Own files only: logs/orderflow/ofnew_{result,tiny,state}.json
(atomic). LE_OFNEW=0 = off. Never raises. No trading path at all: research numbers, OFF for every live account by construction.

The <= TINY_MAX-byte line (ofnew_tiny.json) rides the PC's status post as ext block "ofn" (tools/pc_report, leftover room):
 {"n": out-of-sample entries measured, "d": summary days, "LVP" / "LEX" / "LVA" / "LOR" / "AVP" / "AEX" / "AVA" / "AOR":
  "<P|F|W><skipped n>:<$ the skip adds, in $100s>"}, e.g. "F31:-42" = FAIL, 31 trades skipped, the filter costs $4,200.

    python -X utf8 -m engine.of_new_night <days_dir>       # one full run, prints the result + the tiny line
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time

from . import of_cands as K
from . import of_new as O

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROZEN_SHA = "8ab86ebb96b1cf939d66525bf913795f1b56dcf4c493d71a052808bd88fecb1e"   # engine/of_new.py as pre-registered (31527b18)
KICK_S, MIN_S = 120.0, 30.0
TINY_MAX = 160
V = 1
USD = {"LIT": 500.0, "ATLAS": 250.0}
CELLS = tuple(f"{b[0]}{f}" for b in O.BOTS for f in O.FEATS)           # LVP LEX LVA LOR AVP AEX AVA AOR
DROP = ("v", "LOR", "AOR", "d")                                         # cut first when over TINY_MAX (OR is rarely measured)


def frozen_ok() -> bool:
    """engine/of_new.py is the pre-registered file (sha256 of its LF text: a Windows CRLF checkout still matches)."""
    import hashlib
    try:
        with open(os.path.join(ROOT, "engine", "of_new.py"), "rb") as fh:
            return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest() == FROZEN_SHA
    except OSError:
        return False


def compute(days_dir: str, ledger: str = O.LEDGER) -> dict:
    A = O.load_real(days_dir)
    if A is None:
        return {"error": "no order-flow summary days"}
    rows = O.score(A, O.load_entries(ledger))
    res = O.evaluate(rows, oos_only=True)
    for b in O.BOTS:                                   # the $ a skip adds (minus the skipped R), at the packs' $ a trade
        for f in O.FEATS:
            g = res[f"{b}_{f}"]
            g["adds_usd"] = round(-(g["skip"].get("sumR") or 0.0) * USD[b])
    res["measured_oos"] = sum(1 for x in rows if any(x["f"].get(k) is not None for k in O.FEATS)
                              and not (O.SAMPLE[0] <= x["day"] <= O.SAMPLE[1]))
    return res


def cell(g: dict) -> str:
    v = {"pass": "P", "fail": "F"}.get(g.get("verdict"), "W")
    return f"{v}{int(g.get('skip', {}).get('n') or 0)}:{int(round((g.get('adds_usd') or 0) / 100.0))}"


def tiny(res: dict, days: int | None = None) -> dict:
    out = {"v": V, "n": res.get("measured_oos"), "d": days}
    for b in O.BOTS:
        for f in O.FEATS:
            g = res.get(f"{b}_{f}")
            if isinstance(g, dict):
                out[f"{b[0]}{f}"] = cell(g)
    return fit(out)


def _n(x) -> int:
    return len(json.dumps(x, separators=(",", ":")))


def fit(out: dict) -> dict:
    """Never over TINY_MAX bytes: drop v, the OR cells, d, then the last cells."""
    out = {k: v for k, v in out.items() if v is not None}
    for k in DROP:
        if _n(out) <= TINY_MAX:
            return out
        out.pop(k, None)
    for k in reversed(CELLS):
        if _n(out) <= TINY_MAX:
            break
        out.pop(k, None)
    return out


def pc_nightly(root: str = ROOT, now: float | None = None, out_dir: str | None = None, days_dir: str | None = None,
               budget_s: float = KICK_S) -> dict:
    """Outside 09:25-16:10 ET: when a summary day is new or changed, score the frozen ledger and write the verdicts + the tiny
    line. Never raises."""
    try:
        t_start = time.time()
        now = float(now if now is not None else t_start)
        if os.environ.get("LE_OFNEW") == "0":
            return {"ran": False, "why": "off"}
        if not K._quiet(now):
            return {"ran": False, "why": "trading hours"}
        if not frozen_ok():
            return {"ran": False, "why": "engine/of_new.py is not the pre-registered file (sha256)"}
        if float(budget_s) < MIN_S:
            return {"ran": False, "why": "no time left before 02:00 ET"}
        od = out_dir or os.path.join(root, "logs", "orderflow")
        sp, tp = os.path.join(od, "ofnew_state.json"), os.path.join(od, "ofnew_tiny.json")
        dd = days_dir or os.path.join(root, "logs", "datapipe", "days")
        sig = K.day_files(dd)
        if not sig:
            return {"ran": False, "why": "no order-flow summary days"}
        fsig = K._fsig(sig)
        st = K._rj(sp, {})
        if st.get("files") == fsig and st.get("sha") == FROZEN_SHA and os.path.exists(tp):
            return {"ran": False, "why": "nothing new"}
        res = compute(dd, os.path.join(root, "research", "night-1215", "ofnew", "entries.json"))
        if "error" in res:
            return {"ran": False, "why": res["error"]}
        from zoneinfo import ZoneInfo
        res["made"] = int(now)
        res["summary_days"] = len(sig)
        res["secs"] = round(time.time() - t_start, 1)
        K._wj(os.path.join(od, "ofnew_result.json"), res)
        ti = tiny(res, len(sig))
        K._wj(tp, ti)
        K._wj(sp, {"day": dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York")).date().isoformat(), "files": fsig,
                   "sha": FROZEN_SHA, "secs": res["secs"], "verdicts": {k: v[0] for k, v in ti.items() if k in CELLS}})
        return {"ran": True, "secs": res["secs"], "tiny": ti}
    except Exception as e:  # noqa: BLE001
        return {"ran": False, "error": f"{e.__class__.__name__}: {str(e)[:80]}"}


def read_tiny(root: str = ROOT) -> dict | None:
    x = K._rj(os.path.join(root, "logs", "orderflow", "ofnew_tiny.json"), None)
    return x if isinstance(x, dict) else None


if __name__ == "__main__":
    import sys
    r = compute(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"))
    print(json.dumps({k: (v.get("verdict"), v.get("skip", {}).get("n"), v.get("adds_usd")) if isinstance(v, dict) and "verdict" in v
                      else v for k, v in r.items()}, default=str))
    print(json.dumps(tiny(r) if "error" not in r else {}, separators=(",", ":")))
