"""Data check: minutes rebuilt from trades vs Binance's own klines, every coin-month present. Prints per coin; writes data_check.json"""
import glob, json, os
import numpy as np
import lab
out = {}
for c in lab.COINS:
    K = np.load(f"{lab.MC}/kl_{c}.npy"); n = ok = okv = okt = 0; tick = lab.scale(); tick = tick[tick.coin == c].sort_values("t0"); err = []; big = big2 = vol = 0.0; bad = []; by = {}
    fs = sorted(glob.glob(f"{lab.MC}/bin/{c}-*.ok"))
    for p in fs:
        m = np.fromfile(p[:-3] + ".m1", lab.M1); i = np.searchsorted(K[:, 0], m["t"]); k = K[np.minimum(i, len(K) - 1)]
        same = k[:, 0] == m["t"]; e = same.copy()
        for a, b in zip(("ro", "rh", "rl", "rc"), (1, 2, 3, 4)): e &= np.abs(m[a] / 100 - k[:, b]) < .0051
        v = np.abs(m["rv"] - k[:, 5]) <= 1e-3 * k[:, 5] + .01
        tau = tick.tau.to_numpy()[np.searchsorted(tick.t0.to_numpy(), m["t"], "right") - 1] / 100
        eo = np.max([np.abs(m[a] / 100 - k[:, b]) for a, b in zip(("ro", "rh", "rl", "rc"), (1, 2, 3, 4))], 0) / tau
        okt += ((eo <= 1.01) & (np.abs(m["rv"] - k[:, 5]) <= .02 * k[:, 5] + .01)).sum(); err.append(eo); sv = sv + m["rv"].sum() if n else m["rv"].sum(); sk = sk + k[:, 5].sum() if n else k[:, 5].sum()
        n += len(m); ok += e.sum(); okv += (v & same).sum(); y = p[-10:-6]
        b = by.setdefault(y, [0, 0, 0]); b[0] += (m["v1b"] + m["v1s"]).sum(); b[1] += (m["v2b"] + m["v2s"]).sum(); b[2] += m["vol"].sum()
        if e.mean() < .999 or v.mean() < .999: bad.append((os.path.basename(p)[:-3], round(float(e.mean()), 4), round(float(v.mean()), 4)))
    out[c] = {"months": len(fs), "minutes": int(n), "ohlc_equal_pct": round(100 * ok / n, 3), "volume_equal_pct": round(100 * okv / n, 3), "within_1_scaled_tick_and_2pct_volume_pct": round(100 * okt / n, 3), "volume_total_ratio": round(float(sv / sk), 6), "price_error_ticks_p99_p999": [round(float(np.percentile(np.concatenate(err), q)), 2) for q in (99, 99.9)],
              "months_under_99.9": len(bad),
              "share_10lot_50lot_by_year": {y: [round(b[0] / b[2], 2), round(b[1] / b[2], 2)] for y, b in by.items()}}
json.dump(out, open(f"{lab.HERE}/data_check.json", "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str))
