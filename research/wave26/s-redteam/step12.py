"""step 12: Williams (the overnight quarter of the book): how much of the claim is the fill? A resting stop order against waiting for the next bar"""
import re, json
from step1_rules import *
src = open("step7.py").read(); fn = src[src.index("def wvb("):src.index("T = {k: run(")]
fn = fn[:fn.index("    return o") + len("    return o\n")]
B = {(int(r["entry_t"]), int(r["side"])) for r in csv.DictReader(open(os.path.join(ROOT, "research/foundry/s-combo/book_trades.csv"))) if r["member"] == "WVB"}
def make(f): ns = dict(globals()); exec(f, ns); return ns["wvb"](m)
wait = fn.replace("ref = max(lv, m.O[i]) if u else min(lv, m.O[i]); st", "i = int(i) + 1; ref = m.O[i]; st").replace("(m.O[m.first[int(rt[q])]] - lv)", "(m.O[m.first[int(rt[q])]] - ref)")
wait = wait.replace("if ex is None: break", "if ex is None or (ref - st) * s <= 0: break")
assert wait != fn
late = fn.replace("for j in range(i, ex):", "for j in range(i + 1, ex):")
out = {}
for nm, f in (("resting stop order, stop can be hit in the same bar", fn), ("resting stop order, same bar ignored", late), ("wait for the next bar's open (the claim's fill)", wait)):
    t = make(f); tb = table(t); h = sum((int(m.T[x["e"]]), x["s"]) in B for x in t)
    out[nm] = {"trades_in_the_claim": h, **{p: tb[p] for p in ("A", "B1", "B2", "F", "2026")}}; print(nm, h, {p: (tb[p]["n"], tb[p]["net"], tb[p]["pf"]) for p in ("A", "B1", "B2", "F", "2026")})
json.dump(out, open("step12.json", "w"), indent=1)
