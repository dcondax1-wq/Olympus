"""daily/bookDepth (+-1% cumulative depth, about every 30 s) -> minute imbalance, for the S07P proxy. Weekdays 2023-01..2026-11."""
import io, os, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
MC = os.environ.get("MC", "/tmp/mc")
def one(a):
    c, d = a; o = f"{MC}/bd/{c}-{d}.csv"
    if os.path.exists(o): return 0
    for k in range(4):
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://data.binance.vision/data/futures/um/daily/bookDepth/{c}/{c}-bookDepth-{d}.zip", timeout=60).read()))
            x = pd.read_csv(z.open(z.namelist()[0])); x = x[x.percentage.abs() == 1]
            x["t"] = pd.to_datetime(x.timestamp, utc=True).astype("datetime64[s, UTC]").astype("int64") // 60 * 60
            x["s"] = x.timestamp; p = x.pivot_table(index=["t", "s"], columns="percentage", values="depth")
            ((p[-1] - p[1]) / (p[-1] + p[1])).groupby("t").mean().rename("imb").round(4).to_csv(o); return 0
        except urllib.error.HTTPError as e:
            if e.code == 404: return 1
        except Exception: pass
        time.sleep(2)
    print("FAILED", c, d); return 1
if __name__ == "__main__":
    js = [(c, d.strftime("%Y-%m-%d")) for d in pd.bdate_range("2023-01-02", "2026-11-30") for c in ("BTCUSDT", "ETHUSDT")]
    with ThreadPoolExecutor(12) as ex: r = list(ex.map(one, js))
    print("days", len(js), "missing", sum(r))
