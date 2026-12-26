"""s-nightly: is the alarm any good? False alarms on real nights and on shuffled good months, and trades until RED once the edge is gone.

    python3 -X utf8 research/wave26/s-nightly/study.py      # under a minute; writes study.json; changes nothing live
"""
import json, os, sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import numpy as np  # noqa: E402
import nightly_strategy as N  # noqa: E402

LV = {"GREEN": 0, "AMBER": 1, "RED": 2}
PER = {"2021-25": ("2021-10-18", "2025-12-31"), "2026 tested": N.TESTED, "after Oct 16": ("2026-10-17", "2099")}


class Fast:
    """form() levels from sorted tables (same rule, checked against form() in check())"""
    def __init__(self, ref):
        self.s = [np.sort(ref[:, i]) for i in range(4)]; self.n = len(ref)

    def line(self, r):
        a, b, run, dd = N.stats(r)
        lo = lambda i, x: 100 * np.searchsorted(self.s[i], x, "right") / self.n
        hi = lambda i, x: 100 * (self.n - np.searchsorted(self.s[i], x, "left")) / self.n
        return max(LV[N.level(p, N.FORM_RED)] for p in (lo(0, a), lo(1, b), 2 * min(hi(2, run), hi(3, dd - 1e-9))))


def sim(a):
    bot, days, ref, shift, seed, paths, H = a
    F, rng, n = Fast(ref), np.random.default_rng(seed), len(days)
    red, amb, nights, tr = [], np.zeros(2), 0, []
    for _ in range(paths):
        r, first, lv = [], None, 0
        while len(r) < 60:                                   # 60 good trades first
            i = int(rng.integers(0, n)); r += [x for j in range(5) for x in days[(i + j) % n]]
        start = len(r)
        k = 0
        while k < H:
            i = int(rng.integers(0, n))
            for j in range(5):
                new = [x - shift for x in days[(i + j) % n]]
                if new:
                    r += new; lv = F.line(r)
                k += 1; nights += 1; amb += (lv >= 1, lv == 2)
                if lv == 2 and first is None:
                    first = (k, len(r) - start)
        red.append(first)
    q = lambda s: round(100 * np.mean([f is not None and f[0] <= s for f in red]), 1)
    hit = [f for f in red if f]
    return bot, shift != 0, {"amber_or_red_nights": round(100 * amb[0] / nights, 1), "red_nights": round(100 * amb[1] / nights, 1),
                             "red_by_1_month": q(21), "red_by_3_months": q(63), "red_by_6_months": q(126), "red_by_12_months": q(252),
                             "median_sessions": float(np.median([f[0] if f else 9999 for f in red])), "median_trades_when_red": float(np.median([f[1] for f in hit])) if hit else None}


def main():
    T = N.rerun()
    out, jobs, ref = {"mean_R": {}, "real_nights": {}, "sim": {}}, [], {}
    for b in N.NAMES:
        days = N.by_day(T[b], T["sess"], *N.TESTED)
        ref[b] = N.shuffled(days)
        m = float(np.mean([x for d in days for x in d])); out["mean_R"][b] = round(m, 3)
        for sh, sd in ((0.0, 11), (m, 12)):
            jobs.append((b, days, ref[b], sh, sd, 400, 252))
        F, r, k, rows = Fast(ref[b]), [], 0, {p: [] for p in PER}
        for s in T["sess"]:
            while k < len(T[b]) and T[b][k]["day"] <= s:
                r.append(T[b][k]["r"]); k += 1
            if len(r) >= 60:
                for p, (a, z) in PER.items():
                    if a <= s <= z:
                        rows[p].append((s, F.line(r)))
        out["real_nights"][b] = {p: {"nights": len(v), "amber": round(100 * np.mean([x == 1 for _, x in v]), 1), "red": round(100 * np.mean([x == 2 for _, x in v]), 1),
                                     "first_red": next((s for s, x in v if x == 2), None)} for p, v in rows.items()}
        assert LV[max((c["level"] for c in N.form(b, r, ref[b])), key=LV.get)] == F.line(r)
        cnt = {s: 0 for s in T["sess"]}
        for t in T[b]:
            cnt[t["day"]] = cnt.get(t["day"], 0) + 1
        c = [cnt[s] for s in T["sess"]]; x = ref[b][:, 4]; z = {p: [] for p in PER}
        for i in range(39, len(c)):
            v = sum(c[i - 39:i + 1]); pv = 200 * min((x <= v).mean(), (x >= v).mean())
            for p, (a, e) in PER.items():
                if a <= T["sess"][i] <= e:
                    z[p].append(LV[N.level(pv)])
        out["real_nights"][b + " trade count"] = {p: {"nights": len(v), "amber": round(100 * np.mean([y == 1 for y in v]), 1), "red": round(100 * np.mean([y == 2 for y in v]), 1)} for p, v in z.items()}
    with Pool(3) as p:
        for b, gone, d in p.imap(sim, jobs):
            out["sim"][f"{b}|{'edge gone' if gone else 'edge there'}"] = d
    lows = {}
    for b in N.NAMES:
        d = [t["day"] for t in T[b]]; S = T["sess"]
        c = {S[i]: sum(S[i - 39] <= x <= S[i] for x in d) for i in range(39, len(S))}
        lows[b] = {"now": c[S[-1]], "lowest_before_oct17": min(v for s, v in c.items() if s <= N.TESTED[1]), "median_2021_25": float(np.median([v for s, v in c.items() if s < "2026"])),
                   "nights_this_low_before": round(100 * np.mean([v <= c[S[-1]] for s, v in c.items() if s <= N.TESTED[1]]), 1)}
    out["trade_count"] = lows
    json.dump(out, open(os.path.join(HERE, "study.json"), "w"), indent=1)
    print(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
