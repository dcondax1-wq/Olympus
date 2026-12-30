"""ATLAS = three rules (EMA, MACD, S/R), run by the live loop's own code (engine/second.py) with the live settings"""
import json
from .. import ROOT
NAME, BOT, VENUE, INSTRUMENT, READS = "ATLAS", "ATLAS", "futures", "MNQ", ["NQ"]
RULES = ("ema_lon_vix", "macd_sweep", "sr_nyreclaim")


def decide(feed):
    from engine import second
    s = json.loads((ROOT / "second_model.json").read_text("utf-8"))["strategies"]
    r = second.run(feed["5m"], one_min=feed["1m"], now=feed["now"], cfg={"paper": True, "strategies": {k: s[k] for k in RULES}})
    return [{"at": t["entry_t"], "exit_at": t["exit_t"], "side": "buy" if t["dir"] == 1 else "sell", "entry": t["entry"], "stop": t["stop"], "target": t["target"], "exit": t["exit"], "reason": t["exit_kind"], "strategy": x["short"], "inputs": {"stop": t["stop"]}}
            for x in r["strategies"].values() for t in x["trades"] if t["exit_kind"] != "OPEN"]
