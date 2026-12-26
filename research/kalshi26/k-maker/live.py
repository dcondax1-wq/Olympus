"""k-maker, live part: reward programs, real books, and a forward paper queue with the size really ahead. Public GET only, never an order.
    python live.py start | snap N SECONDS | tape"""
import json, os, random, sys, threading, time
sys.path.insert(0, "/home/user/kshare"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "k-cap"))        # the tracked copy, when the lab's shared folder is not here
import kx  # noqa: E402
from fetch import KEEP, OUT, series, ts  # noqa: E402
LIVE = OUT + "/live"; os.makedirs(LIVE, exist_ok=True)


def programs():
    out, cur = [], None
    while True:
        q = dict(status="active", type="liquidity", limit=1000)
        if cur: q["cursor"] = cur
        r = kx.get("incentive_programs", fresh=True, **q); out += r["incentive_programs"]; cur = r.get("next_cursor")
        if not cur or not r["incentive_programs"]: return out


def books(tks, name, k=100):
    """full books, 100 a request (this address wants the word tickers repeated, a comma list comes back empty)"""
    from concurrent.futures import ThreadPoolExecutor
    f = f"{LIVE}/{name}.json"; out = json.load(open(f)) if os.path.exists(f) else {}; tks = [t for t in tks if t not in out]; lock = threading.Lock()

    def one(part):
        r = kx.get("markets/orderbooks?" + "&".join("tickers=" + t for t in part), fresh=True); t = time.time()          # t = when it was read: earlier trades are never counted as ours
        with lock:
            for b in r["orderbooks"]: out[b["ticker"]] = [t, t, b["orderbook_fp"].get("yes_dollars") or [], b["orderbook_fp"].get("no_dollars") or []]
            json.dump(out, open(f, "w"))
    with ThreadPoolExecutor(3) as ex: list(ex.map(one, [tks[i:i + k] for i in range(0, len(tks), k)]))
    return out

def tops(tks, name):
    """best bid and ask with the size shown there (the plain market listing: one cheap request for 100)"""
    t0 = time.time(); out = {}
    for m in kx.get("markets", fresh=True, tickers=",".join(tks), limit=100)["markets"]:
        b, bn, a, an = (float(m.get(k) or 0) for k in ("yes_bid_dollars", "yes_bid_size_fp", "yes_ask_dollars", "yes_ask_size_fp"))
        out[m["ticker"]] = [t0, time.time(), [[b, bn]] if 0 < b < 1 else [], [[round(1 - a, 4), an]] if 0 < a < 1 else []]
    json.dump(out, open(f"{LIVE}/{name}.json", "w"))


def markets(tks, name):
    M = {}
    for i in range(0, len(tks), 100):
        for m in kx.get("markets", fresh=True, tickers=",".join(tks[i:i + 100]), limit=100)["markets"]: M[m["ticker"]] = {k: m.get(k) for k in KEEP}
    json.dump(M, open(f"{LIVE}/{name}.json", "w")); return M


def main():
    w = sys.argv[1]
    if w == "start":
        P = programs(); json.dump(P, open(LIVE + "/programs.json", "w")); print("programs", len(P), flush=True)
        # forward list: 100 markets traded in the last moments of the public tape (one per category first), half of the seats for reward markets that traded
        now = int(time.time()); tr = []
        for k in range(3): tr += [x for x in kx.get("markets/trades", fresh=True, max_ts=now - 600 * k, limit=1000)["trades"] if not x["ticker"].startswith("KXMVE")]
        S = series(); r = random.Random(26); cat = {}
        for tk in sorted({x["ticker"] for x in tr}): cat.setdefault(S.get(tk.split("-")[0], ("?",))[0], []).append(tk)
        for v in cat.values(): r.shuffle(v)
        got = []
        while len(got) < 100 and any(cat.values()):
            for c in sorted(cat):
                if cat[c] and len(got) < 100: got.append(cat[c].pop())
        json.dump(got, open(LIVE + "/list.json", "w")); markets(got, "mk0"); print("list", len(got), {c: sum(S.get(g.split("-")[0], ("?",))[0] == c for g in got) for c in cat}, flush=True)
        tops(got, "fw_000"); print("first books", flush=True)
    if w == "snap":
        got = json.load(open(LIVE + "/list.json")); n0 = len([f for f in os.listdir(LIVE) if f.startswith("fw_")])
        for i in range(int(sys.argv[2])):
            t = time.time(); tops(got, f"fw_{n0 + i:03d}"); print("snap", n0 + i, flush=True); time.sleep(max(0, float(sys.argv[3]) - time.time() + t))
    if w == "rewards":
        P = {p["market_ticker"]: p["period_reward"] / 1e4 / max(1, ts(p["end_date"]) - ts(p["start_date"])) * 86400 for p in json.load(open(LIVE + "/programs.json"))}; L = {}
        for x in open(OUT + "/listing.jsonl"):
            try: m = json.loads(x)
            except ValueError: continue
            if m["ticker"] in P: L[m["ticker"]] = m
        f = lambda m, k: float(m.get(k) or 0)                       # noqa: E731
        # most promising first: big pot, little size at the best prices, cheap to stand there; plus a random set for the honest average
        thin = sorted(L, key=lambda k: -P[k] / (50 + f(L[k], "yes_bid_size_fp") * max(.01, f(L[k], "yes_bid_dollars")) + f(L[k], "yes_ask_size_fp") * max(.01, 1 - f(L[k], "yes_ask_dollars"))))
        cheap = sorted((k for k in L if min(f(L[k], "yes_bid_dollars"), 1 - f(L[k], "yes_ask_dollars")) <= .03), key=lambda k: -P[k])
        rest = sorted(L); random.Random(5).shuffle(rest); n = sys.argv[2]
        use = list(dict.fromkeys(rest[:150] + thin[:400] + cheap[:400]))[:800] if n == "0" else json.load(open(LIVE + "/again.json"))
        if n == "0": json.dump(rest[:150], open(LIVE + "/random.json", "w"))
        books(use, "rw_" + n); print("reward books", n, len(use), "of", len(L), "listed", len(P), flush=True)
    if w in ("rtape", "rlate"):                                      # trades in the chosen reward markets since the first books, and over the 3 days before
        f = f"{LIVE}/{w}.json"; T, t0 = json.load(open(f)) if os.path.exists(f) and w == "rtape" else {}, json.load(open(LIVE + "/rw_0.json"))
        ch = json.load(open(LIVE + "/chosen.json")); order = list(dict.fromkeys(k for n in ("100|crowd", "100|crowd, random 150 markets", "1000|crowd", "1000|crowd, random 150 markets", "100|today", "100|random 150 markets", "1000|random 150 markets", "1000|today") for k in ch[n]))
        from concurrent.futures import ThreadPoolExecutor
        lock = threading.Lock()

        def one(tk):
            r = (kx.get("markets/trades", fresh=True, ticker=tk, min_ts=int(t0[tk][0]) - (0 if w == "rlate" else 3 * 86400), limit=1000) or {}).get("trades", [])
            with lock: T[tk] = r; json.dump(T, open(f, "w")); print(tk, len(r), flush=True)
        with ThreadPoolExecutor(5) as ex: list(ex.map(one, [k for k in order if k not in T][:int(sys.argv[2])]))
    if w == "tape":
        got = json.load(open(LIVE + "/list.json")); random.Random(8).shuffle(got); got = got[:int(sys.argv[2])]; a = json.load(open(LIVE + "/mk0.json")); b = markets(got, "mk1"); t0 = json.load(open(LIVE + "/fw_000.json")); T = {}
        from concurrent.futures import ThreadPoolExecutor
        lock = threading.Lock(); a = {k: a[k] for k in got if k in a}

        def one(tk):
            out, cur = [], None
            if not (tk in a and tk in b and a[tk]["volume_fp"] == b[tk]["volume_fp"]):       # no volume since the start: nothing to ask
                for _ in range(5):
                    q = dict(ticker=tk, min_ts=int(t0[tk][0]) - 60, limit=1000)
                    if cur: q["cursor"] = cur
                    r = kx.get("markets/trades", fresh=True, **q) or {}; out += r.get("trades", []); cur = r.get("cursor")
                    if not cur or not r.get("trades"): break
            with lock: T[tk] = out; print(tk, len(out), flush=True); json.dump(T, open(LIVE + "/tape.json", "w"))
        with ThreadPoolExecutor(5) as ex: list(ex.map(one, [k for k in got if k in t0]))


if __name__ == "__main__":
    main()
