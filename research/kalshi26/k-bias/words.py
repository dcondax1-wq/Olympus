"""Results only, no prices: how often is a word on the list really said, and does its own past tell?  python words.py -> words.json (the snapshot the watcher reads)"""
import collections, gzip, json
from common import *
from study import norm, rows, stat, NOV5
import numpy as np
A = {}
for fn in ("hist.jsonl.gz", "live.jsonl.gz"):
    for m in rows(fn):
        if m["k"].startswith("say") and "qualify" not in m["word"].lower(): A.setdefault(m["t"], m)
end = {}
for m in A.values(): end[m["e"]] = max(end.get(m["e"], 0), m["ct"], m["sts"] or 0)
W = collections.defaultdict(list)
for m in A.values(): W[(m["s"], norm(m["word"]))].append((end[m["e"]], m["ot"], int(m["res"] == "yes"), m["e"]))
K = collections.defaultdict(lambda: [0, 0, set()]); P = collections.defaultdict(lambda: [0, 0, set()])
for m in A.values(): k = K[m["k"]]; k[0] += 1; k[1] += m["res"] == "yes"; k[2].add(m["e"])
for (s, w), v in W.items():
    for c, o, y, e in v:
        p = [r for c2, _, r, e2 in v if c2 <= o and e2 != e]
        if len(p) < 4: continue
        b = min(4, int(sum(p) / len(p) * 5)); q = P[b]; q[0] += 1; q[1] += y; q[2].add(e)
out = dict(at=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), said={k: dict(words=v[0], events=len(v[2]), said=round(v[1] / v[0], 3)) for k, v in sorted(K.items())},
           record=[dict(past=f"{b*20}-{b*20+20}% of earlier events", n=P[b][0], events=len(P[b][2]), said=round(P[b][1] / P[b][0], 3)) for b in sorted(P)])
snap = {}
for (s, w), v in W.items():
    if len(v) >= 4: snap.setdefault(s, {})[w] = [sum(r for _, _, r, _ in v), len(v)]
out["words"] = {s: dict(sorted(d.items(), key=lambda x: -x[1][1])[:60]) for s, d in sorted(snap.items())}
json.dump(out, open(f"{HERE}/words.json", "w"), separators=(",", ":"))
print(json.dumps({k: v for k, v in out.items() if k != "words"}, indent=0)); print(os.path.getsize(f"{HERE}/words.json"))
