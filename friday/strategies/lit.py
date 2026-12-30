"""Zlarior's strategy, run by the live loop's own code (engine/lit_live.py) with the live settings"""
import json
from .. import ROOT
NAME, BOT, VENUE, INSTRUMENT, READS = "LIT", "Zlarior", "futures", "MNQ", ["NQ"]


def decide(feed):
    from engine import lit_live
    P = json.loads((ROOT / "live_model_lit.json").read_text("utf-8"))["lit"]
    return [{"at": t["entry_t"], "exit_at": t["exit_t"], "side": "buy" if t["dir"] == 1 else "sell", "entry": t["entry"], "stop": t["stop"], "target": t["target"], "exit": t["exit_price"], "reason": t["exit_reason"], "strategy": "LIT", "inputs": {"stop": t["stop"]}}
            for t in lit_live.run(feed["5m"], P, one_min=feed["1m"], now=feed["now"])["trades"] if t.get("exit_t")]
