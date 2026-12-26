"""step 1: names, open and close times and results of settled markets, series by series (biggest first inside each category; picked by all-time volume only)"""
import collections, gzip, json, sys, threading
from concurrent.futures import ThreadPoolExecutor
from common import *
import kx
LO = calendar.timegm((2026, 11, 14, 0, 0, 0))
TAKE = {"Mentions": 48, "Politics": 14, "Entertainment": 18, "Science and Technology": 8, "Companies": 3, "Social": 1, "Elections": 2}      # smaller than first planned: ten lanes share one clock
S = kx.get("series", include_volume="true")["series"]; by = collections.defaultdict(list)
for s in S:
    if s["ticker"].startswith("KXMVE"): continue
    by[s["category"]].append((f(s.get("volume_fp")) or 0, s["ticker"], s.get("fee_type"), s.get("fee_multiplier")))
jobs = [(c, *x) for c, n in TAKE.items() for x in sorted(by[c], reverse=True)[:n]]
jobs.sort(key=lambda j: -j[1] * (20 if j[0] == "Mentions" else 1))
fees = {j[2]: [j[3], 1 if j[4] is None else j[4]] for j in jobs}; json.dump(fees, open(f"{OUT}/fees.json", "w"))
out, lock = {}, threading.Lock()
def one(j):
    c, _, tk, *_ = j; r = []; cur = None
    for _ in range(3 if c == "Mentions" else 1):
        q = dict(series_ticker=tk, status="settled", limit=1000)
        if cur: q["cursor"] = cur
        d = kx.get("markets", **q) or {}
        r += [slim(m, c, tk) for m in d.get("markets", []) if m.get("result") in ("yes", "no")]; cur = d.get("cursor")
        if not cur: break
    with lock:
        out[tk] = r
        if len(out) % 5 == 0: save(); print(time.strftime("%H:%M:%S"), len(out), "/", len(jobs), sum(map(len, out.values())), flush=True)
def save():
    with gzip.open(f"{OUT}/live.jsonl.gz", "wt") as o:
        for v in out.values():
            for m in v: o.write(json.dumps(m) + "\n")
with ThreadPoolExecutor(6) as p: list(p.map(one, jobs))
save(); print("done", len(out), sum(map(len, out.values())))
