"""Build the 12 reader packs and the secret key. Usage: XBLIND_SEED=<secret> python make.py <packs_dir> <secret_dir>
XBLIND_SEED=practice draws ONE chart from a day outside the sample rules (before-the-run layout check)."""
import hashlib, json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from common import *

hm = lambda m: f"{int(m)//60:02d}:{int(m)%60:02d}"


def agg(x, n):
    x = x.reset_index(drop=True)
    b = ((x["mod"] - 1080) % 1440) // n
    return x.groupby(b).agg(mod=("mod", "first"), open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last")).reset_index(drop=True)


def candles(ax, x, x0=0):
    for i, r in enumerate(x.itertuples()):
        col = "#0a7d4b" if r.close >= r.open else "#c0282d"
        ax.plot([x0 + i] * 2, [r.low, r.high], color=col, lw=0.9)
        ax.add_patch(plt.Rectangle((x0 + i - .35, min(r.open, r.close)), .7, max(abs(r.close - r.open), 1), color=col))


def chart(S, T, i, k, out, name):
    days = [T.sess[j] for j in range(i - 3, i + 1)]
    U = [units(S[s], k) for s in days]
    vis = lambda x: x[(x["mod"] >= 1080) | (x["mod"] < CUT)]
    today = vis(U[3])
    R = [rth(u) for u in U[:3]]
    on = today[(today["mod"] >= 1080) | (today["mod"] < 570)]
    now = today[(today["mod"] >= 570) & (today["mod"] < CUT)]
    lv = {"PDH": R[2].high.max(), "PDL": R[2].low.min(), "PDC": R[2].close.iloc[-1], "ONH": on.high.max(), "ONL": on.low.min(), "OPEN": now.open.iloc[0]}
    fig, (a, b) = plt.subplots(2, 1, figsize=(13, 9.5), gridspec_kw=dict(height_ratios=[1.15, 1]))
    x0 = 0
    for lab, u in zip(("DAY -3", "DAY -2", "DAY -1", "TODAY"), U[:3] + [today]):
        g = agg(u, 30)
        candles(a, g, x0)
        rr = np.nonzero(((g["mod"] >= 570) & (g["mod"] < 960)).to_numpy())[0]
        if len(rr):
            a.axvspan(x0 + rr[0] - .5, x0 + rr[-1] + .5, color="#3b6ea5", alpha=.09)
        a.text(x0 + 1, 1.01, lab, transform=a.get_xaxis_transform(), fontsize=10)
        a.axvline(x0 - .5, color="#888", lw=.6)
        x0 += len(g)
    a.set_xlabel("30-minute candles, blue = 09:30-16:00", fontsize=9); a.set_xticks([])
    z = today[(today["mod"] >= 420) & (today["mod"] < CUT)].reset_index(drop=True)
    candles(b, z)
    b.set_xticks(range(0, len(z), 6)); b.set_xticklabels([hm(m) for m in z["mod"][::6]])
    b.axvline(int((z["mod"] < 570).sum()) - .5, color="#3b6ea5", lw=1)
    lo, hi = z.low.min(), z.high.max(); pad = .35 * (hi - lo)
    b.set_ylim(lo - pad, hi + pad)
    for n, v in lv.items():
        if lo - pad <= v <= hi + pad:
            b.axhline(v, color="#555", lw=.7, ls="--"); b.text(len(z) + .2, v, f"{n} {v:.0f}", fontsize=8, va="center")
    b.set_title("Today, 5-minute candles 07:00-10:00", loc="right", fontsize=9)
    for q in (a, b):
        q.grid(alpha=.25); q.tick_params(labelsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(out, name + ".png"), dpi=75, metadata={"Software": None}); plt.close(fig)
    L = [f"chart {name}  (1000 units = the average 09:30-16:00 range of the last 20 days)", f"last price at 10:00: {now.close.iloc[-1]:.0f}",
         "levels: " + "  ".join(f"{n} {v:.0f}" for n, v in lv.items()), "", "09:30-16:00 of the last 3 days: open high low close"]
    for lab, r in zip(("-3", "-2", "-1"), R):
        L.append(f"{lab}: {r.open.iloc[0]:.0f} {r.high.max():.0f} {r.low.min():.0f} {r.close.iloc[-1]:.0f}")
    L += ["", "today before the open, 60-minute bars: time open high low close"]
    L += [f"{hm(r.mod)} {r.open:.0f} {r.high:.0f} {r.low:.0f} {r.close:.0f}" for r in agg(on, 60).itertuples()]
    L += ["", "today 08:30-10:00, 5-minute bars: time open high low close rvol (volume / 20-day average at that time)"]
    ref = pd.concat([S[T.sess[j]] for j in range(i - 20, i)]).groupby("mod")["volume"].mean()
    L += [f"{hm(r.mod)} {r.open:.0f} {r.high:.0f} {r.low:.0f} {r.close:.0f} {r.volume / ref[r.mod]:.1f}" for r in today[(today["mod"] >= 510) & (today["mod"] < CUT)].itertuples()]
    open(os.path.join(out, name + ".txt"), "w").write("\n".join(L) + "\n")


def keyrow(S, T, i, m, rng):
    g = S[T.sess[i]]
    return dict(day=T.sess[i], i=int(i), m=int(m), adr=float(T.adr[i]), ref=float(g[g["mod"] < CUT]["close"].iloc[-1]), base=float(rng.integers(5000, 15001)))


if __name__ == "__main__":
    packs, secret = sys.argv[1:3]
    seed = os.environ["XBLIND_SEED"]
    rng = np.random.default_rng(int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16))
    S = load(); T = table(S); ok = eligible(T)
    if seed == "practice":                       # a day after the sample window
        i = int(T.index[T.sess > LAST][8]); os.makedirs(packs, exist_ok=True)
        chart(S, T, i, keyrow(S, T, i, -1, rng), packs, "practice"); print("eligible", len(ok)); sys.exit()
    pick = sorted(rng.choice(ok, 240, replace=False).tolist())
    key = {}
    for p in range(12):
        mine = pick[p::12]                       # neighbours in one pack are 12 sampled days apart
        assert min(np.diff(mine)) > 3
        mir = rng.permutation([1] * 10 + [-1] * 10)
        rows = [keyrow(S, T, i, m, rng) for i, m in zip(mine, mir)]
        out = os.path.join(packs, f"r{p + 1:02d}"); os.makedirs(out, exist_ok=True)
        for n, j in enumerate(rng.permutation(20)):
            name = f"c{n + 1:02d}"
            chart(S, T, rows[j]["i"], rows[j], out, name); key[f"r{p + 1:02d}/{name}"] = rows[j]
    os.makedirs(secret, exist_ok=True)
    s = json.dumps(key, sort_keys=True)
    open(os.path.join(secret, "key.json"), "w").write(s)
    print("eligible", len(ok), "charts", len(key), "key sha256", hashlib.sha256(s.encode()).hexdigest())
