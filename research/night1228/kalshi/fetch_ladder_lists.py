"""python fetch_ladder_lists.py OUTDIR SERIES... -> OUTDIR/ld_<series>.jsonl: every settled strike of the daily ladder (strike, settle, result, times). Public GET."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kalshi27-combos")); import kget
kget.GAP = 0.6; O = sys.argv[1]
for s in sys.argv[2:]:
    out = {}; r = None
    for path in ("/historical/markets", "/markets"):
        cur = None
        while True:
            q = {"series_ticker": s, "limit": 1000}
            if path == "/markets": q["status"] = "settled"
            if cur: q["cursor"] = cur
            j = kget.get(path, **q)
            if "markets" not in j: print(s, path, str(j)[:200]); break
            for m in j["markets"]:
                r = r or m
                out[m["ticker"]] = [m["ticker"], m["event_ticker"], m["open_time"], m["close_time"], m.get("strike_type"), m.get("floor_strike"), m.get("cap_strike"), m.get("expiration_value"), m.get("result"), m.get("volume_fp")]
            cur = j.get("cursor"); print(s, path, len(out), kget.N, flush=True)
            if not cur or not j["markets"]: break
    with open(f"{O}/ld_{s}.jsonl", "w") as fh: fh.writelines(json.dumps(x) + "\n" for x in sorted(out.values(), key=lambda x: (x[3], x[0])))
    print(s, len(out), json.dumps(r)[:1800] if r else "", flush=True)
