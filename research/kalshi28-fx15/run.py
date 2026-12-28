"""python run.py FILE [label]  -> table + results_<label>.json for PREREG.md. Size: minute bars do not show how much traded through us, so a bet is the smaller of 25 contracts and a quarter of that minute's volume."""
import sys, os, json, numpy as np, datetime as dt
rng = np.random.default_rng(15); rows = [json.loads(l) for l in open(sys.argv[1])]; LAB = sys.argv[2] if len(sys.argv) > 2 else "b1"; fee = lambda p: .07 * p * (1 - p); out = {}


def bets(patient, lo=.80, hi=.97, dog=False, touch=False, mins=(14, 2)):
    F = []
    for r in rows:
        c = int(r["close"]); q = {int(x[0]): x for x in r["c"]}; y = r["res"] == "yes"
        for m in range(mins[0], mins[1] - 1, -1):
            x, nx = q.get(c - 60 * m), q.get(c - 60 * m + 60)
            if not x or x[1] is None or x[2] is None or not 0 < x[1] < x[2] < 1: continue
            bid, ask = x[1], x[2]; yes = bid + ask >= 1; b, a = (bid, ask) if yes else (1 - ask, 1 - bid)             # favourite's own bid / ask
            if patient:
                if not lo - 1e-9 <= b <= hi + 1e-9 or a - b > .05 + 1e-9 or not nx or nx[3] is None or nx[4] is None: continue
                side, px = yes, b
                if dog: side, px = not yes, 1 - a
                gap = 0 if touch else .01; hit = nx[3] <= px - gap + 1e-9 if side else nx[4] >= (1 - px) + gap - 1e-9
                if not hit: continue
                g, vol = (y if side else not y) - px, nx[5]
            else:
                if not lo - 1e-9 <= a <= hi + 1e-9 or a - b > .03 + 1e-9: continue
                side, px = yes, a
                if dog: side, px = not yes, 1 - b
                g, vol = (y if side else not y) - px - fee(px), (nx or x)[5]
            F.append((c, g, px, min(25, (vol or 0) / 4), m, SER.index(r["s"]))); break
    return np.array(F, float).reshape(-1, 6)


SER = sorted({r["s"] for r in rows})


def show(n, a):
    if len(a) < 20: print(f"  {n:46} {len(a)} bets, too few"); return
    u, d = np.unique(a[:, 0] // 86400, return_inverse=True); s, k = np.bincount(d, a[:, 1]), np.bincount(d); i = rng.integers(0, len(u), (6000, len(u))); b = s[i].sum(1) / k[i].sum(1); usd = a[:, 1] * a[:, 3]; cum = np.r_[0, np.cumsum(usd)]
    v = [len(a), len(u), 100 * a[:, 1].mean(), *(100 * np.percentile(b, [5, 95])), float((b <= 0).mean()), float(a[:, 2].mean()), float((a[:, 1] > 0).mean()), float(usd.sum() / max((a[-1, 0] - a[0, 0]) / 86400, 1) * 30.4), float((np.maximum.accumulate(cum) - cum).max())]; out[n] = v
    print("  %-46s %5d bets %+.2fc (%+.2f to %+.2f) p %.4f | price %.2f won %.3f | $%.0f a month, worst drop $%.0f" % (n, v[0], *v[2:]))


if __name__ == "__main__":
    print("windows", len(rows), "with prices", sum(len(r["c"]) > 5 for r in rows), dt.datetime.fromtimestamp(rows[0]["close"], dt.timezone.utc).date(), dt.datetime.fromtimestamp(rows[-1]["close"], dt.timezone.utc).date())
    F1, F2 = bets(True), bets(False); show("F1 PATIENT (the rule)", F1); show("F2 PAY THE ASK (the rule)", F2); show("F1 other side (underdog)", bets(True, dog=True)); show("F2 other side (underdog)", bets(False, dog=True)); show("F1 favourites 55-79c", bets(True, .55, .79)); show("F2 favourites 55-79c", bets(False, .55, .79)); show("F1 a trade at our price is enough", bets(True, touch=True))
    for n, F in (("F1", F1), ("F2", F2)):
        for lo, hi in ((14, 8), (7, 4), (3, 2)): show(f"{n} {lo}-{hi} min left", F[(F[:, 4] <= lo) & (F[:, 4] >= hi)])
        rate = np.array(["RATE" in s for s in SER])[F[:, 5].astype(int)]; show(f"{n} currencies", F[~rate]); show(f"{n} Treasuries", F[rate])
        for k, s in enumerate(SER): show(f"{n} {s}", F[F[:, 5] == k])
        h = F[:, 0] < 1796774400; show(f"{n} to Dec 8", F[h]); show(f"{n} from Dec 9", F[~h])
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"results_{LAB}.json"), "w"), indent=0)
