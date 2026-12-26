"""Family E (see PREREG.md): the Celsius cities abroad. Airport reports are in whole degrees C, so the max / min so far is known exactly.
E1 a bucket the reports have passed (dead, or won): buy that side at the first hourly quote 5+ min (and 60+ min) after the report.
E2 past 17:00 local (high) / past 09:00 (low) and 2+ C off the extreme: buy YES on the bucket holding the extreme.   python study_abroad.py"""
from lib import *
import study_ab
study_ab.FINAL = True; ST = stations()


def main():
    ms = [m for m in (shape(m) for m in json.load(gzip.open(f"{W}/hourly_abroad.json.gz", "rt"))) if m]
    for m in ms: m["q"] = [(c[0], c[1], c[2]) for c in m["k"] if c[1] is not None and c[2] is not None]
    ev = events(ms); B = collections.defaultdict(list); agree = collections.defaultdict(collections.Counter); cnt = collections.Counter(); spread = []; D = []
    print("markets", len(ms), "events", len(ev), collections.Counter(m["s"] for m in ms))
    for e, v in ev.items():
        m = v[0]; s = ST[m["stn"]]; k = m["kind"]; a = day0(m["stn"], m["day"]); i, j = bisect.bisect_left(s.ot, a), bisect.bisect_left(s.ot, a + 86400); val = next((x["val"] for x in v if x["val"] is not None), None)
        o = s.o[i:j]
        if len(o) < 18: cnt["reports missing"] += 1; continue
        X = (max if k == "x" else min)(x[1] for x in o)
        if val is not None: agree[m["s"]][round(val - X)] += 1
        for x in v:
            for z in x["q"]: spread.append(z[2] - z[1])
        run = None; dead = {}
        for t, c, *_ in o:
            run = c if run is None else (max if k == "x" else min)(run, c)
            for x in v:
                gone = x["hi"] < run if k == "x" else x["lo"] > run; won = (x["hi"] == 999 and run >= x["lo"]) if k == "x" else (x["lo"] == -999 and run <= x["hi"])
                if (gone or won) and x["t"] not in dead: dead[x["t"]] = t; D.append((x, "no" if gone else "yes", t))
            h = (t - a) / 3600
            if h >= (17 if k == "x" else 9) and (run - c if k == "x" else c - run) >= 2 and "p" not in dead:
                dead["p"] = 1
                for x in v:
                    if x["lo"] <= run <= x["hi"]:
                        q = next((z for z in x["q"] if t + 300 <= z[0] <= t + 4000), None); n = f"E2 peak in {'high' if k == 'x' else 'low'}"; cnt[n + " signals"] += 1; b = q and bet(x, "yes", q[1:], q[0], "E2"); B[n]
                        if q: cnt[n + " quoted"] += 1
                        if b: B[n].append(b)
    for x, side, t in D:
        for w, lab in ((300, "5+ min"), (3600, "60+ min")):
            n = f"E1 passed bucket {'high' if x['kind'] == 'x' else 'low'} {lab}"; cnt[n + " signals"] += 1; B[n]; q = next((z for z in x["q"] if t + w <= z[0] <= t + w + 3700), None)
            if q:
                cnt[n + " quoted"] += 1; b = bet(x, side, q[1:], q[0], "E1")
                if b: B[n].append(b)
                b = bet(x, side, q[1:], q[0], "E1", 1.1); B[n + ", any spread"]
                if b: B[n + ", any spread"].append(b)
    out = {k: stat(v) for k, v in B.items()}; ag = {k: dict(v) for k, v in agree.items()}
    json.dump(dict(markets=len(ms), events=len(ev), volume=sum(m["vol"] for m in ms), settled_minus_reports=ag, median_spread=float(np.median(spread)) if spread else None, counts=cnt, rules=out), open(f"{HERE}/result_abroad.json", "w"), indent=0)
    pickle.dump(dict(B), open(f"{W}/bets_abroad.pkl", "wb")); print(ag, "spread", np.median(spread), dict(cnt))
    for k, v in out.items(): print(k, v)


if __name__ == "__main__": main()
