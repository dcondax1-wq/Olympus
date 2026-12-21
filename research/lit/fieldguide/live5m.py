"""Live LIT with 5m-only execution (research/quant/edge/h6_tf.json lit_5m) at $250 risk (250 x r, r has costs in) per period."""
import json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.argv = sys.argv[:1]
import importlib.util
spec = importlib.util.spec_from_file_location("tb", os.path.join(HERE, "textbook.py")); tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
R = json.load(open(os.path.join(ROOT, "research", "quant", "edge", "h6_tf.json")))["lit_5m"]
df = pd.DataFrame([{"day": r["day"], "usd": 250 * r["r"]} for r in R])
row = {p: tb.period_stats(df, a, z) for p, a, z in tb.PERIODS}
print(json.dumps(row))
res = json.load(open(os.path.join(HERE, "results.json"))); res["variants"]["L0-5m live LIT, 5m entries only"] = row
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
