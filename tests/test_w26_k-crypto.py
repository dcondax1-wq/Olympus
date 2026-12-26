"""k-crypto: the fee, the locked-in average and the bets file add up. No network.   python tests/test_w26_k-crypto.py"""
import json, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "research", "kalshi26", "k-crypto"); sys.path.insert(0, D)
from model import fee, p_above
assert fee(.5) == .0175 and fee(.95) == .0034 and fee(.05) == .0034
assert abs(p_above(100, 100, 1e-6, 600) - .5) < 1e-9 and p_above(101, 100, 1e-6, 600) > .99
assert p_above(100.05, 100, 1e-6, 60) > p_above(100.05, 100, 1e-6, 600)          # the closer to the end, the more is settled
B = json.load(open(os.path.join(D, "bets.json"))); assert 0 < len(B) <= 1500
for b in B:
    assert b["side"] in ("yes", "no") and 0 < b["price"] < 1 and abs(b["fee"] - fee(b["price"])) < 1e-9, b
    assert abs(b["pnl"] - ((b["result"] == "won") - b["price"] - b["fee"])) < 1e-4, b
    assert b["decided"][:10] <= b["day"], b
print("ok", len(B), "bets")
