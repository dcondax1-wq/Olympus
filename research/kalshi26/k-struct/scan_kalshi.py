"""V1-V7 on one full look at every open Kalshi event. python scan_kalshi.py full.jsonl.gz series.json out.json
Works from the listing's best quotes; look.py then reads the real books of what is found."""
import json
import re
import sys
from collections import Counter, defaultdict

import structlib as s


# series whose events end on the very same number at the very same second (both rules read)
SAME = {("KX" + c, "KX" + c + "D") for c in "BTC ETH XRP BNB HYPE DOGE".split()} | {("KXSOLE", "KXSOLD"), ("KXINX", "KXINXU"), ("KXNASDAQ100", "KXNASDAQ100U")}


def leg(m, side):
    b, a = s.quote(m)
    return {"ticker": m["ticker"], "side": side, "px": a if side == "YES" else round(1 - b, 4)}


near = []                                                             # one-winner sets less than 1c short of a gap: watched later for gaps being born


def run(E, series, flip=False, mid=False):
    """flip: the placebo (buy the wrong way round). mid: pretend to trade at the middle price."""
    M, ev = {}, {}
    for e in E:
        for m in e["markets"]:
            M[m["ticker"]] = m
            ev[m["ticker"]] = e
    mult = lambda t: float((series.get(ev[t]["series_ticker"]) or {}).get("fee_multiplier", 1) or 0)
    q = {t: s.quote(m) for t, m in M.items()}
    if mid:
        q = {t: ((b + a) / 2, (b + a) / 2) if b and a else (None, None) for t, (b, a) in q.items()}
    n, out = Counter(), []

    def add(v, edge, legs, pay, note=""):
        out.append({"v": v, "edge": round(edge, 5), "pay": pay, "event": ev[legs[0]["ticker"]]["event_ticker"], "title": ev[legs[0]["ticker"]]["title"], "legs": legs, "note": note, "flag_unknown": v == "V1" and not ev[legs[0]["ticker"]].get("me_known", True),
                    "close": max(M[x["ticker"]].get("close_time", "") for x in legs), "cr": ev[legs[0]["ticker"]].get("collateral_return_type")})

    # V1 every-NO
    for e in E:
        if e["mutually_exclusive"] and len(e["markets"]) > 1:
            if not e.get("me_known", True):                          # the one-winner flag was not in this list: number steps cannot be one-winner, and a sum far over $1 is no gap but several winners
                if any(s.deadline(m) for m in e["markets"]) or any(m.get("strike_type", "").startswith(("greater", "less")) for m in e["markets"]) and not any(m.get("strike_type") == "between" for m in e["markets"]) or sum(q[m["ticker"]][0] or 0 for m in e["markets"]) > 1.35:
                    n["V1 skipped: several can win"] += 1
                    continue
            if re.search(r"\btop \d+\b", e["title"], re.I) and not e.get("me_known", True):
                continue
            n["V1 events"] += 1
            g = [(q[m["ticker"]][0], m) for m in e["markets"] if q[m["ticker"]][0]]
            g = [(b - s.fee1(b, mult(m["ticker"])), m) for b, m in g]
            g = [x for x in g if x[0] > 0]
            if len(g) > 1:
                n["V1 sets"] += 1
                ed = sum(x[0] for x in g) - 1
                n["V1 within 1c"] += -.01 < ed <= 0
                if -.01 < ed <= 0 and not flip and not mid:
                    near.append({"id": "near:" + e["event_ticker"], "flag_known": e.get("me_known", True), "edge": round(ed, 5), "pay": len(g) - 1, "end": max(m.get("close_time") or "" for _, m in g), "legs": [{"ticker": m["ticker"], "side": "NO"} for _, m in g]})
                if ed > 0:
                    add("V1", ed, [{"ticker": m["ticker"], "side": "NO", "px": round(1 - (q[m["ticker"]][0]), 4)} for _, m in g], len(g) - 1)
            # near relative: YES on every listed outcome. NOT proven (a new name can win), kept as a count only
            a = [q[m["ticker"]][1] for m in e["markets"]]
            if all(a) and sum(a) + sum(s.fee1(x) for x in a) < 1:
                n["YES on all listed under $1 (not proven, somebody else can win)"] += 1

    # V1b "top N" events: at most N names can win (a tie at the line can break that, so a hit needs its rules read)
    for e in E:
        t = re.search(r"\btop (\d+)\b", e["title"], re.I)
        if t and not any(s.cut(m) for m in e["markets"]) and len(e["markets"]) > int(t[1]):
            n["V1b top-N events"] += 1
            N = int(t[1])
            g = [(b - s.fee1(b, mult(m["ticker"])), b, m) for m in e["markets"] if (b := q[m["ticker"]][0])]
            ed = sum(x[0] for x in g) - N
            best_n = max(n.get("V1b fullest, sum of bids over N x100", -999), round(100 * ed / N))
            n["V1b fullest, sum of bids over N x100"] = best_n
            if ed > 0 and len(g) > N:
                add("V1b", ed, [{"ticker": m["ticker"], "side": "NO", "px": round(1 - b, 4)} for _, b, m in g], len(g) - N, f"top {N}")

    # V2, V3, V7 number ladders: same rules sentence apart from numbers, inside one event, then across sister events
    def graph(v, ms, note=""):
        legs = []
        for m in ms:
            c = s.cut(m)
            if c is None:
                continue
            b, a = q[m["ticker"]]
            if b or a:
                legs.append((m["ticker"], *c, b, a, mult(m["ticker"])))
        if len(legs) < 2:
            return
        n[v + " ladders"] += 1
        n[v + " contracts"] += len(legs)
        if flip:
            # the wrong way round: YES on the harder step, NO on the easier one
            up = sorted((x for x in legs if x[2] == "HI" and x[1] != "LO"), key=lambda x: x[1])
            for x, y in zip(up, up[1:]):
                if x[3] and y[4] and 1 - s.fee1(y[4]) - y[4] - (1 - x[3]) - s.fee1(x[3]) > 0:
                    n["placebo pairs that look like gaps"] += 1
            return
        r = s.cycles(legs, s.bucket_grid(ms))
        if r and r[0] > 1e-6:
            L = [{"ticker": t, "side": sd, "px": round(q[t][1] if sd == "YES" else 1 - q[t][0], 4)} for t, sd in r[1]]
            pay = round(r[0] + sum(x["px"] + s.fee1(x["px"], mult(x["ticker"])) for x in L))
            kinds = {M[x["ticker"]]["strike_type"] for x in L}
            vv = v if v != "V3" else "V2" if "between" in kinds else "V3"
            add(vv, r[0], L, pay, note)

    for e in E:
        for k, ms in s.groups([m for m in e["markets"] if s.cut(m)], lambda m: (json.dumps(m.get("custom_strike"), sort_keys=True), m["ticker"].rsplit("-", 1)[0], m.get("close_time"))).items():
            g = defaultdict(list)                                    # player props: one ladder per name = same words once numbers are out
            for m in ms:
                g[s.NUM.sub("#", m.get("rules_primary") or "") if m["strike_type"] != "between" and len({x["strike_type"] for x in ms}) == 1 else ""].append(m)
            for x in g.values():
                graph("V3", x)

    # V7 sister events: same date-time code at the end of the event ticker, same prefix family, same close time
    sis = defaultdict(list)
    for e in E:
        if "-" in e["event_ticker"]:
            sis[e["event_ticker"].split("-", 1)[1]].append(e)
    for code, es in sis.items():
        es = [e for e in es if any(s.cut(m) for m in e["markets"])]
        for i, a in enumerate(es):
            for b in es[i + 1:]:
                x, y = sorted((a["series_ticker"], b["series_ticker"]), key=len)
                if (x, y) in SAME or (y, x) in SAME:
                    ms = [m for m in a["markets"] + b["markets"] if s.cut(m)]
                    if len({m.get("custom_strike") and json.dumps(m["custom_strike"], sort_keys=True) for m in ms}) > 1:
                        continue
                    n["V7 pair " + x + "/" + y] += 1
                    # one 60-second or one-close number: the pair is only a candidate until both rules are read
                    graph("V7", ms, a["series_ticker"] + "+" + b["series_ticker"])

    # V6 winner and margin: one line of "how much team A wins by" holds the winner market, both teams' spreads and the tie
    for code, es in sis.items():
        for g in es:
            if not g["series_ticker"].endswith("GAME"):
                continue
            sp = [e for e in es if e["series_ticker"] == g["series_ticker"][:-4] + "SPREAD"]
            teams = [m["ticker"].rsplit("-", 1)[1] for m in g["markets"] if not m["ticker"].endswith("-TIE")]
            if not sp or len(teams) != 2:
                continue
            A, B = teams
            legs = []
            for m in g["markets"] + sp[0]["markets"]:
                suf = m["ticker"].rsplit("-", 1)[1]
                b, a = q[m["ticker"]]
                if not (a or b):
                    continue
                if suf == "TIE":
                    c = ((0, 0), (0, 1))
                elif suf in (A, B):
                    c = ((0, 1), "HI") if suf == A else ("LO", (0, 0))
                else:
                    t = suf.rstrip("0123456789")
                    f = s.num(m.get("floor_strike"))
                    if t not in (A, B) or f is None or m.get("strike_type") != "greater":
                        continue
                    c = ((f, 1), "HI") if t == A else ("LO", (-f, 0))
                legs.append((m["ticker"], *c, b, a, mult(m["ticker"])))
            n["V6 games"] += 1
            n["V6 contracts"] += len(legs)
            r = s.cycles(legs) if not flip and len(legs) > 1 else None
            if r and r[0] > 1e-6:
                L = [{"ticker": t, "side": sd, "px": round(q[t][1] if sd == "YES" else 1 - q[t][0], 4)} for t, sd in r[1]]
                add("V6", r[0], L, round(r[0] + sum(x["px"] + s.fee1(x["px"], mult(x["ticker"])) for x in L)), "winner and margin")

    # V5 path: if the price is above X at the end of an hour or a day, then "ever above X" has happened, and the month's or year's "ever" follows from the hour's
    for c, tick in {**{x: x for x in "BTC ETH SOL XRP BNB HYPE DOGE".split()}, "INX": "INX", "NASDAQ100": "NASDAQ100"}.items():
        term, mx, mn = [], [], []
        for e in E:
            sr = e["series_ticker"]
            r = re.fullmatch("KX" + tick + "(D|E|U|MAXH|MAXMON|MAXY|MINH|MINMON|MINY)?", sr)
            if not r:
                continue
            for m in e["markets"]:
                x = s.num(m.get("floor_strike")) if m.get("strike_type", "").startswith("greater") else s.num(m.get("cap_strike")) if m.get("strike_type", "").startswith("less") else None
                k = r[1] or ""
                if x is None:
                    t = re.search(r"-T([0-9.]+)$", m["ticker"])
                    x = float(t[1]) if t and re.search("is above|ever above|ever below", m.get("rules_primary") or "") else None
                if x is None:
                    continue
                w = {"H": 0, "N": 1, "Y": 2}.get(k[-1:], 0)              # hour inside month inside year
                if k.startswith("MAX"):
                    mx.append((x, w, m))
                elif k.startswith("MIN"):
                    mn.append((x, w, m))
                elif m.get("strike_type") in ("greater", "custom", "greater_or_equal"):
                    term.append((x, m))
        end = lambda m: m.get("close_time") or ""
        pairs = [("max", a, b, xa, xb) for xa, a in term for xb, w, b in mx if xb <= xa and end(a) <= end(b)]
        pairs += [("max", a, b, xa, xb) for xa, wa, a in mx for xb, w, b in mx if xb <= xa and wa < w]
        pairs += [("min", a, b, xa, xb) for xa, wa, a in mn for xb, w, b in mn if xb >= xa and wa < w]
        lows = [(a, b, xa, xb) for xa, a in term for xb, w, b in mn if xb > xa and end(a) <= end(b)]      # not above xa means at or below xa, so "ever below xb" is true
        n["V5 path pairs"] += len(pairs) + len(lows)
        best = None
        for kind, a, b, xa, xb in pairs:                               # a implies b: YES b + NO a
            ba, ab = q[a["ticker"]][0], q[b["ticker"]][1]
            if flip:
                ba, ab = q[b["ticker"]][0], q[a["ticker"]][1]
            if ba and ab:
                n["V5 path pairs quoted"] += 1
                ed = ba - ab - s.fee1(ba, mult(a["ticker"])) - s.fee1(ab, mult(b["ticker"]))
                n["placebo pairs that look like gaps"] += flip and ed > 0
                if best is None or ed > best[0]:
                    best = (ed, [{"ticker": b["ticker"], "side": "YES", "px": ab}, {"ticker": a["ticker"], "side": "NO", "px": round(1 - ba, 4)}])
        for a, b, xa, xb in lows if not flip else []:                  # YES "above xa at the end" + YES "ever below xb"
            aa, ab = q[a["ticker"]][1], q[b["ticker"]][1]
            if aa and ab:
                n["V5 path pairs quoted"] += 1
                ed = 1 - aa - ab - s.fee1(aa, mult(a["ticker"])) - s.fee1(ab, mult(b["ticker"]))
                if best is None or ed > best[0]:
                    best = (ed, [{"ticker": b["ticker"], "side": "YES", "px": ab}, {"ticker": a["ticker"], "side": "YES", "px": aa}])
        if best and best[0] > 0 and not flip:
            add("V5", best[0], best[1], 1, "path " + c)
        elif best and not flip:
            n["V5 path closest " + c] = round(best[0], 4)

    # V4 / V5 deadlines: identical words apart from one date
    D = []
    for t, m in M.items():
        d = s.deadline(m)
        if d:
            D.append((m, d))
    for k, ms in s.groups(D, lambda x: (x[1][0], json.dumps(x[0].get("custom_strike"), sort_keys=True) if len(x[1][0]) < 20 else "")).items():
        if len({x[1][1] for x in ms}) < 2:
            continue
        n["V4/5 chains"] += 1
        n["V4/5 contracts"] += len(ms)
        best = {}
        for a, da in ms:
            for b, db in ms:
                if da[1] < db[1]:                                      # a earlier, b later: YES later + NO earlier
                    ba, ab = q[a["ticker"]][0], q[b["ticker"]][1]
                    if flip:
                        ba, ab = q[b["ticker"]][0], q[a["ticker"]][1]
                    if ba and ab:
                        n["V4/5 pairs"] += 1
                        ed = ba - ab - s.fee1(ba, mult(a["ticker"])) - s.fee1(ab, mult(b["ticker"]))
                        if ed > 0:
                            n["placebo pairs that look like gaps"] += flip
                            v = "V4" if ev[a["ticker"]] is ev[b["ticker"]] else "V5"
                            if ed > best.get(v, (0,))[0]:
                                best[v] = (ed, a, b)
        if not flip:
            for v, (ed, a, b) in best.items():
                add(v, ed, [{"ticker": b["ticker"], "side": "YES", "px": q[b["ticker"]][1]}, {"ticker": a["ticker"], "side": "NO", "px": round(1 - q[a["ticker"]][0], 4)}], 1, k[0][:200])
    return n, sorted(out, key=lambda x: -x["edge"] / x["pay"])


if __name__ == "__main__":
    E = s.load(sys.argv[1])
    S = json.load(open(sys.argv[2]))
    t = [e["_t"] for e in E]
    n, out = run(E, S)
    pn, _ = run(E, S, flip=True)
    mn, mo = run(E, S, mid=True)
    rep = {"events": len(E), "markets": sum(len(e["markets"]) for e in E), "utc_from": min(t), "utc_to": max(t), "counts": dict(n), "found": out,
           "placebo_wrong_way_round": pn["placebo pairs that look like gaps"], "near": near, "mid_price_false_gaps": dict(Counter(x["v"] for x in mo))}
    json.dump(rep, open(sys.argv[3], "w"), indent=1)
    print(rep["events"], rep["markets"], {k: v for k, v in n.items() if not k.startswith("V7 pair")}, "V7 pairs", {k[8:]: v for k, v in n.items() if k.startswith("V7 pair")})
    print("placebo", rep["placebo_wrong_way_round"], "mid", rep["mid_price_false_gaps"], "real quotes", dict(Counter(x["v"] for x in out)))
    for x in out[:int(sys.argv[4]) if len(sys.argv) > 4 else 25]:
        print(x["v"], "?" if x["flag_unknown"] else "", x["edge"], x["pay"], x["event"], x["title"][:60], len(x["legs"]), x["close"][:10], x["cr"], [(l["ticker"], l["side"], l["px"]) for l in x["legs"][:3]])
