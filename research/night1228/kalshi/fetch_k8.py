"""python fetch_k8.py OUTDIR PART -> legs.jsonl (minute bid/ask of K8's own windows Aug 3 - Nov 19, archive), ladder.jsonl (daily ladder 16:44-17:00, the 3 strikes nearest the price at 16:45,
Aug 3 - Dec 28), hourly.jsonl (6 AM hourly ladder 05:14-06:00, the 2 strikes nearest the price at 05:15, NEW days). Strikes are picked from the start price of the quarter hour, known at the bet. Public GET, resumable."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kalshi27-combos")); import kget
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
kget.GAP = 0.6; O, PART = sys.argv[1:3]; M = markets(["GOLD", "SILVER"]); CUT = 1795132800; f = lambda x: float(x) if x not in (None, "") else None
g = lambda k, x, w: f((k.get(x) or {}).get(w, (k.get(x) or {}).get(w + "_dollars")))
def cand(t, a, b):
    j = kget.get(f"/historical/markets/{t}/candlesticks" if b < CUT else f"/series/{t.split('-')[0]}/markets/{t}/candlesticks", start_ts=a, end_ts=b, period_interval=1)
    return [[k["end_period_ts"], g(k, "yes_bid", "low"), g(k, "yes_bid", "high"), g(k, "yes_bid", "close"), g(k, "yes_ask", "low"), g(k, "yes_ask", "high"), g(k, "yes_ask", "close"), f(k.get("volume_fp") or k.get("volume"))] for k in j.get("candlesticks", [])]
def run(path, jobs):                                         # jobs: key -> function
    P = f"{O}/{path}"; done = {json.loads(l)["k"] for l in open(P)} if os.path.exists(P) else set(); todo = [j for j in jobs if j[0] not in done]; print(path, len(todo), flush=True)
    with open(P, "a") as fh:
        for i, (k, fn) in enumerate(todo):
            fh.write(json.dumps(dict(k=k, **fn()), separators=(",", ":")) + "\n"); fh.flush()
            if i % 50 == 0: print(path, i, kget.N, flush=True)
if PART == "legs":
    L = {("GOLD", "05:15"), ("GOLD", "16:45"), ("SILVER", "16:45")}
    run("legs.jsonl", [(m["t"], (lambda m: lambda: dict(c=cand(m["t"], m["o"], m["o"] + 900)))(m)) for m in M if (m["s"], m["h"]) in L and FIND[0] <= m["d"] <= "2026-11-19"])
if PART == "ladder":
    J = []
    for s in ("GOLD", "SILVER"):
        E = collections.defaultdict(list)
        for l in open(f"{O}/ld_KX{s}D.jsonl"): r = json.loads(l); E[ep(r[3])].append(r)
        for m in M:
            if m["s"] == s and m["h"] == "16:45" and FIND[0] <= m["d"] <= NEW[1]:
                R = [r for r in E.get(m["o"] + 900, []) if ep(r[2]) < m["o"]]
                for r in sorted(R, key=lambda r: abs(r[5] - m["fs"]))[:3]: J.append((r[0], (lambda r, m: lambda: dict(s=s_(r), d=m["d"], o=m["o"], K=r[5], res=r[8], fs=m["fs"], ev=r[7], c=cand(r[0], m["o"] - 60, m["o"] + 900)))(r, m)))
    s_ = lambda r: "GOLD" if "GOLD" in r[0] else "SILVER"
    J.sort(key=lambda j: j[0]); run("ladder.jsonl", J)
if PART == "hourly":
    J = []
    for m in M:
        if m["h"] == "05:15" and m["d"] >= "2026-11-20" and m["d"] <= NEW[1]:
            def fn(m=m):
                e = D.datetime.fromtimestamp(m["o"] + 2700, ET); ev = f"KX{m['s']}H-{e.strftime('%y%b%d%H').upper()}"; j = kget.get("/markets", event_ticker=ev, limit=200).get("markets", []); out = []
                for x in sorted((x for x in j if x.get("floor_strike") is not None and ep(x["open_time"]) < m["o"]), key=lambda x: abs(x["floor_strike"] - m["fs"]))[:2]: out.append([x["ticker"], x["floor_strike"], x.get("result"), cand(x["ticker"], m["o"], m["o"] + 300)])
                return dict(s=m["s"], d=m["d"], o=m["o"], fs=m["fs"], ev=ev, m=out)
            J.append((m["t"], fn))
    run("hourly.jsonl", J)
print("DONE", PART, kget.N)
