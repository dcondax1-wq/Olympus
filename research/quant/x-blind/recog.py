"""Recognition check. Usage: python recog.py <packs_dir> <secret_dir>. Year guesses vs always naming the commonest year; upside-down vs 50%."""
import collections, json, math, os, sys
from common import HERE
key = json.load(open(os.path.join(sys.argv[2], "key.json"))); base = collections.Counter(k["day"][:4] for k in key.values()).most_common(1)[0]
tail = lambda k, n, p: sum(math.comb(n, j) * p**j * (1 - p)**(n - j) for j in range(k, n + 1))
out = dict(readers=[], notes={}, common_year=base[0], common_share=round(base[1] / len(key), 4)); y = f = n = 0; A = {}
for r in ("r01", "r04", "r07", "r10"):
    g = json.load(open(os.path.join(sys.argv[1], r, "recog.json"))); a = b = 0
    for c, v in g.items():
        k = key[f"{r}/{c}"]; a += str(v["year"]) == k["day"][:4]; b += bool(v["flipped"]) == (k["m"] < 0); A[f"{r}/{c}"] = v
        if v.get("note"): out["notes"][f"{r}/{c}"] = [v["note"], k["day"], "flipped" if k["m"] < 0 else "normal"]
    out["readers"].append([r, len(g), a, b]); y += a; f += b; n += len(g)
out.update(n=n, year_right=y, year_p=round(tail(y, n, base[1] / len(key)), 4), flip_right=f, flip_p=round(tail(f, n, .5), 4), guesses=A)
json.dump(out, open(os.path.join(HERE, "recog.json"), "w"), indent=0); out.pop("guesses"); print(json.dumps(out, indent=1))
