"""Families C2, C3 (see PREREG.md) on hourly quotes: the first quote stamped at least 5 min after a daily summary message.
C2: buckets the message settles that the airport reports had not settled yet.  C3: the peak is in, the temperature is falling.  python study_dsm.py [final]"""
from lib import *
import study_ab
FINAL = len(sys.argv) > 1 and sys.argv[1] == "final"; study_ab.FINAL = FINAL; ST = stations()


def next_quote(m, t, wait=3700):
    i = bisect.bisect_left(m["q"], (t, -1, -1)); return m["q"][i] if i < len(m["q"]) and m["q"][i][0] <= t + wait else None


def signals(ms):
    """(rule, market, side, time the message was usable)"""
    out = []; agree = collections.Counter()
    for e, v in events(ms).items():
        m = v[0]; s = ST.get(m["stn"]); k = m["kind"]
        if not s or s.abroad: continue
        got = [x for x in s.dsm if x[1] == m["day"] and x[4]]; dead = set()
        for t, _, mx, mn, stamp, _ in got:
            X = mx if k == "x" else mn; t += 300; se = s.seen(k, m["day"], t); g = 1 if k == "x" else -1
            val = next((x["val"] for x in v if x["val"] is not None), None)
            if val is not None: agree["message beyond the result" if g * (X - val) > 0 else "fine"] += 1
            for x in v:
                gone = x["hi"] < X if k == "x" else x["lo"] > X; won = (x["hi"] == 999 and X >= x["lo"]) if k == "x" else (x["lo"] == -999 and X <= x["hi"])
                if (gone or won) and x["t"] not in dead:
                    dead.add(x["t"]); known = se and ((round(se[0]) > x["hi"] if gone else round(se[0]) >= x["lo"]) if k == "x" else (round(se[0]) < x["lo"] if gone else round(se[0]) <= x["hi"]))
                    out.append((f"C2 {'high' if k == 'x' else 'low'} {'already in reports' if known else 'only the message knows'}", x, "no" if gone else "yes", t))
            if k == "x" and stamp and stamp >= 1600 and se:
                for lim in (3, 6):
                    if X - se[1] >= lim:
                        for x in v:
                            if x["lo"] <= X <= x["hi"]: out.append((f"C3 peak in, now {lim}F+ under", x, "yes", t))
    return out, agree


def main():
    ms = load(FINAL); sig, ag = signals(ms); B = collections.defaultdict(list); seen = set(); cnt = collections.Counter()
    for n, x, side, t in sig:
        if (n, x["t"]) in seen: continue
        seen.add((n, x["t"])); q = next_quote(x, t); cnt[n + " signals"] += 1
        if not q: continue
        cnt[n + " quoted"] += 1; b = bet(x, side, q[1:], q[0], n[:2]); B[n]
        if b: B[n].append(b)
    out = {k: study_ab.per(v) for k, v in B.items()}
    json.dump(dict(messages=ag, counts=cnt, rules=out), open(f"{HERE}/{'final' if FINAL else 'result'}_dsm.json", "w"), indent=0); pickle.dump(dict(B), open(f"{W}/bets_dsm{'_final' if FINAL else ''}.pkl", "wb")); print(ag, dict(cnt))
    for k, v in sorted(out.items()): print(f"{k:38s}", *(f"{a}: n{z['n']} {z.get('roi', 0)*100:+.1f}% won {z.get('won')} at {z.get('price')} {[round(q*100, 1) for q in z.get('ci', [])]}" for a, z in v.items()))


if __name__ == "__main__": main()
