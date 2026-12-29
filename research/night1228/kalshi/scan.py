"""W (more windows), M (last move -> next move), C (price right inside the quarter hour), N1 on the S&P 15-minute markets. Real asks on NEW. -> scan.json"""
import json, collections, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
M = markets(); Q = new_quotes(); SIX = {("GOLD", "05:15"), ("GOLD", "16:45"), ("SILVER", "16:45"), ("SILVER", "05:15"), ("SILVER", "16:00"), ("GOLD", "16:00")}
for m in M: m["f"] = FIND[0] <= m["d"] <= FIND[1]; m["n"] = NEW[0] <= m["d"] <= NEW[1]
z = lambda k, n: (2 * k - n) / n ** .5 if n else 0.0
def res(rows, side):                                         # win count by results only
    k = [m["up"] == side for m in rows]; return dict(n=len(k), won=round(float(np.mean(k)), 4) if k else None, z=round(z(sum(k), len(k)), 2))
def bets(rows, minute=1, cap=.70):                           # rows (market, side) -> (day, price, won) at the real ask
    B = []
    for m, side in rows:
        c = Q.get(m["t"]); p = ask(c, m["o"], minute, side) if c else None
        if p is not None and .02 <= p <= cap: B.append((m["d"], p, m["up"] == side))
    return B
cell = lambda s, side, sel: dict(find=res([m for m in M if m["s"] == s and m["f"] and sel(m)], side), new_all=res([m for m in M if m["s"] == s and m["n"] and sel(m)], side), new_real=stat(bets([(m, side) for m in M if m["s"] == s and m["n"] and sel(m)])))
def pool(L): return dict(find=res([dict(up=m["up"] == sd) for s, sd, sel in L for m in M if m["s"] == s and m["f"] and sel(m)], True), new_real=stat(bets([(m, sd) for s, sd, sel in L for m in M if m["s"] == s and m["n"] and sel(m)])))
out = {}; loc = lambda m, tz: D.datetime.fromtimestamp(m["o"], tz).strftime("%H:%M")
at = lambda tz, h: (lambda m: loc(m, tz) == h)
# W1 auctions: the quarter hour before starts at t-15, the one after at t
AUC = [("GOLD", LD, "14:45", "15:00", "London PM"), ("SILVER", LD, "11:45", "12:00", "London noon"), ("PLATINUM", LD, "09:30", "09:45", "London AM"), ("PLATINUM", LD, "13:45", "14:00", "London PM"), ("PALLADIUM", LD, "09:30", "09:45", "London AM"), ("PALLADIUM", LD, "13:45", "14:00", "London PM"), ("GOLD", CN, "10:00", "10:15", "Shanghai AM"), ("GOLD", CN, "14:00", "14:15", "Shanghai PM")]
out["W1"] = {f"{s} {nm}: before, DOWN": cell(s, False, at(tz, a)) for s, tz, a, b, nm in AUC} | {f"{s} {nm}: after, UP": cell(s, True, at(tz, b)) for s, tz, a, b, nm in AUC}
out["W1 pool before DOWN"] = pool([(s, False, at(tz, a)) for s, tz, a, b, nm in AUC]); out["W1 pool after UP"] = pool([(s, True, at(tz, b)) for s, tz, a, b, nm in AUC])
OTH = "WTI BRENT NATGAS COPPER PLATINUM PALLADIUM".split()
out["W2"] = {f"{s} 16:45 UP": cell(s, True, at(ET, "16:45")) for s in OTH} | {f"{s} 16:00 DOWN": cell(s, False, at(ET, "16:00")) for s in OTH}
out["W2 pool 16:45 UP"] = pool([(s, True, at(ET, "16:45")) for s in OTH]); out["W2 pool 16:00 DOWN"] = pool([(s, False, at(ET, "16:00")) for s in OTH])
out["K8 at the 60-second ask"] = {n: cell(s, sd, (lambda h: lambda m: m["h"] == h)(h)) for n, s, sd, h in (("gold 05:15 DOWN", "GOLD", False, "05:15"), ("gold 16:45 UP", "GOLD", True, "16:45"), ("silver 16:45 UP", "SILVER", True, "16:45"), ("silver 05:15 DOWN", "SILVER", False, "05:15"), ("silver 16:00 DOWN", "SILVER", False, "16:00"))}
out["K8 live 3 pool"] = pool([("GOLD", False, lambda m: m["h"] == "05:15"), ("GOLD", True, lambda m: m["h"] == "16:45"), ("SILVER", True, lambda m: m["h"] == "16:45")])
# every clock in NEW at real asks: the control group
allb = bets([(m, sd) for m in M if m["n"] and m["s"] in ("GOLD", "SILVER") for sd in (True, False)]); out["every gold / silver quarter hour, both sides, NEW"] = stat(allb)
allb = bets([(m, sd) for m in M if m["n"] and m["s"] not in ("GOLD", "SILVER", "INX") for sd in (True, False)]); out["every other metal / energy quarter hour, both sides, NEW"] = stat(allb)
# W3 a machine that picks clocks, re-picked every Monday
T = collections.defaultdict(list)
for m in M: T[(m["s"], m["h"])].append(m)
new_days = sorted({m["d"] for m in M if m["n"]}); W3 = {}
for uni, keep in (("gold + silver", ("GOLD", "SILVER")), ("all 8", tuple(SER[:8]))):
    for zz in (2.0, 2.5, 3.0, 3.5):
        rows, picks = [], None
        for d in new_days:
            if picks is None or D.date.fromisoformat(d).weekday() == 0:
                picks = {}
                for k, v in T.items():
                    if k[0] in keep and k not in SIX:
                        u = [m["up"] for m in v if m["d"] < d and m["d"] >= FIND[0]]
                        if len(u) >= 40 and abs(z(sum(u), len(u))) >= zz: picks[k] = sum(u) * 2 > len(u)
            for k, sd in picks.items(): rows += [(m, sd) for m in T[k] if m["d"] == d]
        W3[f"{uni}, z >= {zz}"] = dict(stat(bets(rows)), all_windows=len(rows), last_picks=len(picks))
out["W3"] = W3
# M last move -> next
last = collections.defaultdict(list); prev = {}; st = {}
for m in sorted(M, key=lambda m: m["o"]):
    s = m["s"]; q = prev.get(s); m["pm"] = None; m["sk"] = 0
    if q and q["o"] == m["o"] - 900 and len(last[s]) >= 20:
        a = float(np.mean(last[s][-20:])); m["pm"] = q["mv"] / a if a > 0 else None
    if q and q["o"] == m["o"] - 900: m["sk"] = st.get(s, 0)
    m["mv"] = m["ev"] / m["fs"] - 1 if m["fs"] == m["fs"] and m["ev"] == m["ev"] and m["fs"] else 0.0
    last[s].append(abs(m["mv"])); st[s] = (st.get(s, 0) if q and q["o"] == m["o"] - 900 else 0); st[s] = st[s] + 1 if m["up"] and st[s] >= 0 else st[s] - 1 if not m["up"] and st[s] <= 0 else (1 if m["up"] else -1); prev[s] = m
by = {(m["s"], m["o"]): m for m in M}; MM = {}
def mom(rows):                                               # rows (market, sign of the past move); follow = +, fade = -
    f = [(m, g) for m, g in rows if m["f"]]; k = sum(m["up"] == (g > 0) for m, g in f); fz = z(k, len(f)); fol = k * 2 >= len(f)
    return dict(find_n=len(f), better="follow" if fol else "fade", find_right=round(max(k, len(f) - k) / len(f), 4) if f else None, z=round(abs(fz), 2), new_real=stat(bets([(m, (g > 0) == fol) for m, g in rows if m["n"]])))
for s in SER[:8]:
    for x in (1, 2): MM[f"{s} last move >= {x}x"] = mom([(m, m["pm"]) for m in M if m["s"] == s and m["pm"] is not None and abs(m["pm"]) >= x])
    MM[f"{s} 3 in a row"] = mom([(m, m["sk"]) for m in M if m["s"] == s and abs(m["sk"]) >= 3])
for a, b in (("GOLD", "SILVER"), ("SILVER", "GOLD")):
    for x in (1, 2): MM[f"{a} last move >= {x}x -> {b}"] = mom([(m, by[(a, m["o"])]["pm"]) for m in M if m["s"] == b and by.get((a, m["o"]), {}).get("pm") is not None and abs(by[(a, m["o"])]["pm"]) >= x])
out["M"] = MM
# C price right inside the quarter hour
half = new_days[len(new_days) // 2]; G = {"metals": ("GOLD", "SILVER", "COPPER", "PLATINUM", "PALLADIUM"), "energy": ("WTI", "BRENT", "NATGAS"), "S&P": ("INX",)}; CC = {}
for g, ss in G.items():
    for mi in (3, 7, 11, 13):
        for lo, hi in ((.10, .30), (.30, .50), (.50, .70), (.70, .90), (.90, .97)):
            a, b = [], []
            for m in M:
                if not m["n"] or m["s"] not in ss or m["t"] not in Q: continue
                for sd in (True, False):
                    p = ask(Q[m["t"]], m["o"], mi, sd)
                    if p is not None and lo <= p < hi: (a if m["d"] < half else b).append((m["d"], p, m["up"] == sd))
            CC[f"{g} minute {mi}, {int(lo * 100)}-{int(hi * 100)}c"] = dict(first=stat(a), second=stat(b))
out["C"] = CC; out["C split day"] = half
# N1 on Kalshi's S&P 15-minute market
I = json.load(open(HERE + "/index.json"))["N1 picked"]; out["N1 on KXINX15M"] = {f"{r['open']} {'UP' if r['2021-25'][2] > 0 else 'DOWN'}": stat(bets([(m, r["2021-25"][2] > 0) for m in M if m["s"] == "INX" and loc(m, ET) == r["open"]])) for r in I}
out["N1 pool"] = stat(bets([(m, r["2021-25"][2] > 0) for r in I for m in M if m["s"] == "INX" and loc(m, ET) == r["open"]])); out["quotes on file"] = len(Q)
json.dump(out, open(HERE + "/scan.json", "w"), indent=1)
S = lambda x: f"n {x['n']} won {x.get('won')} at {x.get('price')} -> {x.get('per1', 0) * 100:+.1f}% ({x.get('lo', 0) * 100:+.0f} to {x.get('hi', 0) * 100:+.0f}) p {x.get('p')}" if x.get("n") else "n 0"
for k, v in out.items():
    if isinstance(v, dict) and k in ("W1", "W2", "K8 at the 60-second ask"): print("##", k); [print("  ", a, "| FIND", b["find"], "| NEW", S(b["new_real"])) for a, b in v.items()]
    elif k in ("W3", "N1 on KXINX15M"): print("##", k); [print("  ", a, S(b), b.get("all_windows", "")) for a, b in v.items()]
    elif k == "M": print("## M"); [print("  ", a, b["better"], b["find_n"], b["find_right"], "z", b["z"], "| NEW", S(b["new_real"])) for a, b in v.items()]
    elif k == "C": print("## C (first half above zero only)"); [print("  ", a, "|", S(b["first"]), "|", S(b["second"])) for a, b in v.items() if b["first"].get("per1", -1) > 0]
    elif isinstance(v, dict) and "new_real" in v: print("##", k, v["find"], S(v["new_real"]))
    elif isinstance(v, dict): print("##", k, S(v))
