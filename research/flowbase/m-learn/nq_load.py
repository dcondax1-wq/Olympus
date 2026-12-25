"""Real NQ 5m flow bars (110 summary days, branch night-1215-ofdata) -> one frame in the temp folder. Never committed.
python nq_load.py <dir with 2026-MM.ofp> <out.pkl>"""
import sys, os, glob, gzip, io, json
import pandas as pd
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
from engine import ofpack

def load(d):
    fr, meta = [], {}
    for f in sorted(glob.glob(os.path.join(d, "*.ofp"))):
        for k, v in ofpack.unpack(open(f, "rb").read()).items():
            day = k.split("/")[1]
            if k.endswith("NQ_bars5m.csv.gz"):
                b = pd.read_csv(io.BytesIO(gzip.decompress(v))); b["day"] = day; fr.append(b)
            elif k.endswith("NQ_meta.json"):
                meta[day] = json.loads(v)
    return pd.concat(fr).sort_values("t").reset_index(drop=True), meta

if __name__ == "__main__":
    b, meta = load(sys.argv[1]); b.to_pickle(sys.argv[2])
    et = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    b["ses"] = (et + pd.Timedelta(hours=6)).dt.date.astype(str); m = et.dt.hour * 60 + et.dt.minute
    g = b[(m >= 570) & (m < 960)].groupby("ses").size(); g2 = g[(g >= 60) & (g.index <= "2026-11-26")]
    print("day files", b.day.nunique(), "bars", len(b), "dups", b.t.duplicated().sum(), "RTH sessions >=60 bars to 11-26:", len(g2), g2.index.min(), g2.index.max())
    print("columns", list(b.columns)); d0 = list(meta)[0]; print({k: (v if len(str(v)) < 120 else "...") for k, v in meta[d0].items()})
    print("instruments", sorted({str(m.get("instrument") or m.get("contract") or m.get("root")) for m in meta.values()}))
