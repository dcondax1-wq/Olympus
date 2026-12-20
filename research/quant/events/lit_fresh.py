"""LIT fresh trades after the stored replay (same code path as tools/refresh_backtests.lit, read-only), kept even when the
re-run of the stored span differs, with the difference written down. python -X utf8 research/quant/events/lit_fresh.py"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from tools import refresh_backtests as RB
from engine import lit as L
from tools import export_backtest as EB
from tools import lit_final as F

lm = RB._load("live_model.json")
P = {**L.DEFAULTS, **(lm.get("lit") or {})}
bt = RB._load("research/lab/backtest_live.json")
stored, end = bt["trades"], bt["trades"][-1]["day"]
first = (bt.get("meta", {}).get("data") or {}).get("first_session") or stored[0]["day"]
M, C = F.market(P["ref"], P["extra_boxes"])
sess = sorted({str(d) for d, w in zip(M.dates, M.dow) if w < 5 and str(d) >= first})
T = sorted(F.run(P, sess), key=lambda t: t["entry_t"])
cand = {(z["i"], z["dir"]): z for z in C}
rows = [EB.lit_row(t, cand[(t["i"], t["dir"])], P, lm.get("label") or "LIT") for t in T]
old = [r for r in rows if r["day"] <= end]
key = lambda r: (r["day"], r["entry_t"], r["side"])
so, ro = {key(r): r for r in stored}, {key(r): r for r in old}
diff = {"only_rerun": sorted(map(list, set(ro) - set(so))), "only_stored": sorted(map(list, set(so) - set(ro))),
        "same_key_diff_r": sum(1 for k in set(ro) & set(so) if round(ro[k]["r"], 3) != round(so[k]["r"], 3))}
new = [{k: r[k] for k in ("day", "entry_t", "side", "r", "pnl", "exit")} for r in rows if r["day"] > end]
json.dump({"s": "lit", "stored_end": end, "data_to": sess[-1], "params_match": bt["meta"]["params"] == json.loads(RB._canon(P)),
           "parity_diff": diff, "n_new": len(new), "trades": new}, open(os.path.join(os.path.dirname(__file__), "replays", "lit_fresh.json"), "w"), indent=1)
print(end, sess[-1], diff, len(new), round(sum(r["pnl"] for r in new), 1))
