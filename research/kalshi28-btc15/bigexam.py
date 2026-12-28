"""python bigexam.py DIR [--test]  -> the big exam of PREREG.md, read once. --test runs the same code on the already seen windows (ohlc.json.gz) to check the code."""
import sys, os, json, gzip, numpy as np, datetime as dt, collections
from scipy.special import ndtr, ndtri
H = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1] + "/"; TEST = "--test" in sys.argv; rng = np.random.default_rng(11); fee = lambda x: .07 * x * (1 - x)
Q = np.load(D + "push2.npz"); G = {}; [G.setdefault(int(c), {}).__setitem__(int(m), float(p)) for c, m, p in zip(Q["close"], Q["m"], Q["push"])]
rows = json.load(gzip.open(D + "ohlc.json.gz")) if TEST else [json.loads(l) for l in open(D + "hist.jsonl")]; rows = sorted({r["t"]: r for r in rows}.values(), key=lambda r: r["close"])
total = [r for r in json.load(open(D + "hist_list.json")) if r[1] < 1789689600]; big = lambda c: max((abs(p) for p in G.get(int(c), {}).values()), default=0) >= .078
NB, NO = (sum(big(r["close"]) for r in rows), sum(not big(r["close"]) for r in rows)) if TEST else (sum(big(r[1]) for r in total), sum(not big(r[1]) for r in total)); nb = sum(big(r["close"]) for r in rows); wt = {True: NB / max(nb, 1), False: NO / max(len(rows) - nb, 1)}


def run(rule, mode="push", later=False, slip=0.0):                            # -> close, gain, price, push size, weight
    F = []
    for r in rows:
        c = int(r["close"]); q = {int(x[0]): x for x in r["c"]}; y = r["res"] == "yes"; g0 = G.get(c)
        if not g0: continue
        for m in range(14, 1 if rule == 1 else 6, -1):
            x, nx, g = q.get(c - 60 * m), q.get(c - 60 * m + 60), g0.get(m)
            if not x or g is None or x[1] is None or x[2] is None or not 0 < x[1] < x[2] < 1 or x[2] - x[1] > .03 + 1e-9: continue
            bid, ask = x[1], x[2]; mid = (bid + ask) / 2; p = float(ndtr(ndtri(mid) + (-g if mode == "flipped" else g)))
            if rule == 1:
                ey, en = p - ask - fee(ask), bid - p - fee(bid); yes = ey >= en; px = ask if yes else 1 - bid
                if max(ey, en) <= .01 or not .05 <= px <= .95: continue
                if mode == "random side": yes = rng.random() < .5; px = ask if yes else 1 - bid
                if later:
                    if not nx or nx[1] is None or nx[2] is None: break
                    px = nx[2] if yes else 1 - nx[1]
                px += slip
                if px >= 1: break
                F.append((c, (y if yes else not y) - px - fee(px), px, abs(p - mid), wt[big(c)])); break
            yes = p - bid >= ask - p; edge = p - bid if yes else ask - p
            if edge < .01: continue
            if mode == "random side": yes = rng.random() < .5
            px = bid if yes else 1 - ask
            if not .05 <= px <= .95 or not nx or nx[3] is None or nx[4] is None: continue
            if (nx[3] <= bid - .01 + 1e-9) if yes else (nx[4] >= ask + .01 - 1e-9): F.append((c, (y if yes else not y) - px, px, abs(p - mid), wt[big(c)])); break
    return np.array(F, float).reshape(-1, 5)


def ci(a, N=6000):
    if len(a) < 20: return [len(a), 0, 0, 0, 1.0]
    u, d = np.unique(a[:, 0] // 86400, return_inverse=True); s, n = np.bincount(d, a[:, 1] * a[:, 4], len(u)), np.bincount(d, a[:, 4], len(u)); i = rng.integers(0, len(u), (N, len(u))); b = s[i].sum(1) / n[i].sum(1); return [len(a), 100 * s.sum() / n.sum(), 100 * np.percentile(b, 5), 100 * np.percentile(b, 95), float((b <= 0).mean())]


def main():
    out = {"windows": len(rows), "of": len(rows) if TEST else len(total), "can bet": [nb, NB], "from": str(dt.datetime.fromtimestamp(rows[0]["close"], dt.timezone.utc)), "to": str(dt.datetime.fromtimestamp(rows[-1]["close"], dt.timezone.utc))}; print(out)
    show = lambda n, v: (out.__setitem__(n, v), print("  %-44s %6d bets %+.2fc a contract (%+.2f to %+.2f) p %.4f" % (n, *v)))
    for rule in (1, 2):
        a = run(rule); print("\nRULE", rule); show(f"R{rule} THE EXAM", ci(a)); [show(f"R{rule} {k}", ci(run(rule, k))) for k in ("random side", "flipped")]
        if rule == 1: show("R1 half a cent slippage", ci(run(1, slip=.005))); show("R1 quote one minute later", ci(run(1, later=True)))
        [show(f"R{rule} push {int(100*t)}c or more", ci(a[a[:, 3] >= t])) for t in (.02, .03, .04, .06)]; mo = np.array([dt.datetime.fromtimestamp(c, dt.timezone.utc).strftime("%Y-%m") for c in a[:, 0]])
        [show(f"R{rule} {k}", ci(a[mo == k])) for k in sorted(set(mo))]
        C = 10; f = np.ceil(100 * C * fee(a[:, 2])) / 100 if rule == 1 else np.zeros(len(a)); d = C * (a[:, 1] + (fee(a[:, 2]) if rule == 1 else 0)) - f; cum = np.cumsum(d); days = (a[-1, 0] - a[0, 0]) / 86400 if len(a) else 1
        v = dict(contracts=C, bets=len(a), fetched_dollars=float(d.sum()), per_month_all_windows=float((d * a[:, 4]).sum() / days * 30.4), worst_drop_on_fetched=float((np.maximum.accumulate(np.r_[0, cum]) - np.r_[0, cum]).max()), usual_price=float(a[:, 2].mean()) if len(a) else 0); out[f"R{rule} dollars"] = v; print("  $ at 10 contracts:", {k: round(x, 2) for k, x in v.items()})
    json.dump(out, open(os.path.join(H, "bigexam_test.json" if TEST else "bigexam.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
