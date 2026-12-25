"""Scale table: per coin and session day the crypto tick (tau) and lot, from the 20 previous days' 1-minute klines (PREREG.md).
python -X utf8 prep.py  -> $MC/tab/<coin>-<YYYY-MM>.txt, $MC/scale.csv, $MC/kl_<coin>.npy (klines of session minutes, for the data check)"""
import os, zipfile
import numpy as np, pandas as pd
MC = os.environ.get("MC", "/tmp/mc"); COINS = ("BTCUSDT", "ETHUSDT")
NQ_RANGE_TICKS, NQ_MIN_VOL = 59.0, 803.0
SESS = {"US": ("09:30", 0), "EU": ("03:00", 0), "ASIA": ("20:00", -1)}
MONTHS = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if (y, m) != (2026, 12)]


def klines(coin):
    out = []
    for mo in MONTHS:
        p = f"{MC}/kl/{coin}-{mo}.zip"
        if not os.path.exists(p):
            continue
        z = zipfile.ZipFile(p)
        x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6), low_memory=False)
        if not str(x.iloc[0, 0]).isdigit():
            x = x.iloc[1:]
        out.append(x.astype(float).to_numpy())
    a = np.concatenate(out); a[:, 0] = np.where(a[:, 0] > 1e14, a[:, 0] / 1000, a[:, 0]) / 1000
    return a


def main():
    os.makedirs(f"{MC}/tab", exist_ok=True); rows = []
    for coin in COINS:
        a = klines(coin); t = a[:, 0].astype(np.int64); keep = []
        px = np.round(a[:, 1:5] * 100).astype(np.int64)
        mon = pd.to_datetime(t, unit="s").strftime("%Y-%m").to_numpy()
        tick = {m: int(np.gcd.reduce(px[mon == m].ravel())) for m in np.unique(mon)}
        for s, (hhmm, off) in SESS.items():
            hist = []
            for d in pd.bdate_range("2020-01-02", "2026-11-30"):
                t0 = int((pd.Timestamp(d.date()) + pd.Timedelta(days=off) + pd.Timedelta(hhmm + ":00")).tz_localize("America/New_York").timestamp())
                i, j = np.searchsorted(t, [t0, t0 + 390 * 60])
                if j - i < 300:
                    continue
                if len(hist) >= 5:
                    h = np.array(hist[-20:]); raw = np.median(h[:, 0]) / NQ_RANGE_TICKS; mo = pd.Timestamp(t0, unit="s").strftime("%Y-%m")
                    tk = tick[max(k for k in tick if k <= mo)]
                    tau = max(1, round(raw / tk)) * tk
                    rows.append((coin, s, d.strftime("%Y-%m-%d"), t0, tau, raw, np.median(h[:, 1]) / NQ_MIN_VOL, tk, mo)); keep.append(np.arange(i, j))
                hist.append((np.median(px[i:j, 1] - px[i:j, 2]), np.median(a[i:j, 5])))
        np.save(f"{MC}/kl_{coin}.npy", a[np.sort(np.concatenate(keep))])
    r = pd.DataFrame(rows, columns="coin sess day t0 tau raw lot tick mo".split()); r.to_csv(f"{MC}/scale.csv", index=False)
    for (c, mo), g in r.groupby(["coin", "mo"]):
        g.sort_values("t0")[["sess", "t0", "tau", "lot"]].to_csv(f"{MC}/tab/{c}-{mo}.txt", sep=" ", header=False, index=False)
    r["ratio"] = r.tau / r.raw; r["y"] = r.day.str[:4]
    print(r.groupby(["coin", "sess", "y"]).agg(days=("day", "size"), tau=("tau", "median"), ratio=("ratio", "median"), coarse=("ratio", lambda x: int((x > 1.5).sum())), lot=("lot", "median")).to_string())


if __name__ == "__main__":
    main()
