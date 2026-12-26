"""python recheck.py LANE bets.json [N]: re-checks a random N of a lane's backtested bets at the source: the market's own result, the ask that was really quoted at the
decision minute (1-minute candle, else the hour before it), the fee. Prints how often each part disagrees and the profit re-priced by us."""
import datetime as dt, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kx
f = lambda r, *k: next((r[x] for x in k if r.get(x) is not None), None)


def ts(x):
    return float(x) if isinstance(x, (int, float)) else dt.datetime.fromisoformat(str(x).replace("Z", "+00:00")).timestamp()


def one(b):
    tk, side = b["ticker"], str(b["side"]).lower(); t = ts(f(b, "decision_utc", "decision", "decided", "at", "t", "time", "order_time", "decision_time_utc", "decisionUtc", "decision_time", "time_utc"))
    pre, path = "", (kx.get("markets/" + tk) or {}).get("market")
    if not path: pre, path = "historical/", (kx.get("historical/markets/" + tk) or {}).get("market")
    if not path or path.get("result") not in ("yes", "no"): return None
    se = tk.split("-")[0]; ask = None
    for iv, back in ((1, 1800), (60, 7200)):
        u = f"historical/markets/{tk}/candlesticks" if pre else f"series/{se}/markets/{tk}/candlesticks"
        c = [x for x in (kx.get(u, start_ts=int(t - back), end_ts=int(t), period_interval=iv) or {}).get("candlesticks", []) if x["end_period_ts"] <= t]
        if c:
            q = c[-1]["yes_ask" if side == "yes" else "yes_bid"]; v = f(q, "close_dollars", "close")
            if v is not None: ask = float(v) if side == "yes" else 1 - float(v); break
    return dict(day=str(b.get("day") or b.get("date")), win=path["result"] == side, ask=ask, said=float(f(b, "price", "price_paid", "paid", "ask")), saidwin=b.get("won", b.get("win", b.get("result"))), side=side)


def main(lane, path, n=40, keep=None):
    B = json.load(open(path)); B = B if isinstance(B, list) else f(B, "bets", "rows"); B = [b for b in B if not keep or keep in json.dumps(b)]
    random.Random(26).shuffle(B); R = [r for r in map(one, B[:n]) if r]; Q = [r for r in R if r["ask"] and 0 < r["ask"] < 1]
    for r in R: r["saidwin"] = {"won": True, "lost": False, "win": True, "loss": False}.get(r["saidwin"], r["saidwin"]) if isinstance(r["saidwin"], str) else r["saidwin"]
    sw = lambda r: r["win"] if r["saidwin"] is None else (r["saidwin"] == r["side"] if isinstance(r["saidwin"], str) and r["saidwin"] in ("yes", "no") else bool(r["saidwin"]) if not isinstance(r["saidwin"], str) else r["win"])
    out = dict(lane=lane, rows=len(B), checked=len(R), wrong_result=sum(sw(r) != r["win"] for r in R), quoted=len(Q), price_off_2c=sum(r["ask"] - r["said"] > .02 for r in Q))
    if Q: out["roi_ours"] = [round(x, 3) for x in kx.boot([r["win"] - r["ask"] - kx.fee(r["ask"], 100) / 100 for r in Q], [r["ask"] for r in Q], [r["day"] for r in Q])]
    print(json.dumps(out)); return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 40, sys.argv[4] if len(sys.argv) > 4 else None)
