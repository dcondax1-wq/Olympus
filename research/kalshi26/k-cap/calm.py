"""The captain's own scoring of the calm-day favourite on Nov 11 - Dec 25 2026 (own parsing, own rule code; only the raw downloads are shared with k-weather).
Rule as frozen in k-weather/PREREG.md: 19:00 local standard time the evening before, the high-temperature bucket with the highest middle price, bought at its ask if the spread is
6c or less, only when the National Blend's spread for that day's maximum (newest run at least 2 h old) is within 1F."""
import collections, csv, datetime as dt, gzip, io, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kx
W = os.path.expanduser("~/.cache/kweather/"); U = dt.timezone.utc
CITY = {"NY": ("KNYC", -5), "CHI": ("KMDW", -6), "MIA": ("KMIA", -5), "AUS": ("KAUS", -6), "LAX": ("KLAX", -8), "DEN": ("KDEN", -7), "PHIL": ("KPHL", -5), "TSFO": ("KSFO", -8), "TPHX": ("KPHX", -7), "TATL": ("KATL", -5),
        "TSEA": ("KSEA", -8), "TBOS": ("KBOS", -5), "TDAL": ("KDFW", -6), "TDC": ("KDCA", -5), "TLV": ("KLAS", -8), "THOU": ("KHOU", -6), "TMIN": ("KMSP", -6), "TOKC": ("KOKC", -6), "TNOLA": ("KMSY", -6), "TSATX": ("KSAT", -6)}


def spreads(st):
    out = collections.defaultdict(list)
    for r in csv.DictReader(io.StringIO(gzip.open(f"{W}nbs_{st}.gz", "rt").read())):
        if r["txn"] and r["xnd"] and r["ftime"][11:13] == "00":
            day = dt.date.fromisoformat(r["ftime"][:10]) - dt.timedelta(1)
            out[day].append((dt.datetime.fromisoformat(r["runtime"][:19]).replace(tzinfo=U).timestamp(), float(r["xnd"])))
    return {k: sorted(v) for k, v in out.items()}


def main(hour=19):
    ev = collections.defaultdict(list)
    for m in json.load(gzip.open(W + "hourly_high.json.gz", "rt")): ev[m["e"]].append(m)
    S, rows = {}, []
    for e, ms in ev.items():
        c = CITY.get(re.sub(r"^KXHIGH", "", ms[0]["s"]))
        if not c or sum(m["res"] == "yes" for m in ms) != 1: continue
        S.setdefault(c[0], spreads(c[0])); day = dt.datetime.strptime(e.split("-")[1], "%y%b%d").date()
        t = dt.datetime(day.year, day.month, day.day, tzinfo=U).timestamp() - 86400 + (hour - c[1]) * 3600
        x = [v for r, v in S[c[0]].get(day, []) if r + 7200 <= t]
        if not x: continue
        q = []
        for m in ms:
            k = [z for z in m["k"] if t - 7200 <= z[0] <= t and z[1] is not None and z[2] is not None]
            if k: q.append((k[-1][1] + k[-1][2], k[-1][1], k[-1][2], m, k[-1][3]))
        if len(q) < len(ms) - 1 or len(q) < 4: continue
        _, b, a, m, vol = max(q, key=lambda z: z[0])
        if a - b > .0601 or not .02 <= a <= .98 or a <= b: continue
        rows.append(dict(day=str(day), city=ms[0]["s"], t=m["t"], x=x[-1], a=a, w=m["res"] == "yes", pnl=(m["res"] == "yes") - a - kx.fee(a), vol=m["vol"]))
    out = {"events": len(ev), "evenings": len(rows)}
    for n, f in (("1F", lambda r: r["x"] <= 1), ("2F", lambda r: 1 < r["x"] <= 2), ("3F", lambda r: 2 < r["x"] <= 3), ("4F+", lambda r: r["x"] > 3), ("all", lambda r: True)):
        R = [r for r in rows if f(r)]
        if R:
            b = kx.boot([r["pnl"] for r in R], [r["a"] for r in R], [r["day"] for r in R]); s = w = 0
            for r in sorted(R, key=lambda r: r["day"]): s = 0 if r["w"] else s + 1; w = max(w, s)
            out[n] = dict(n=len(R), days=len({r["day"] for r in R}), won=round(float(np.mean([r["w"] for r in R])), 3), price=round(float(np.mean([r["a"] for r in R])), 3), cents=round(100 * float(np.mean([r["pnl"] for r in R])), 2), roi=[round(z, 3) for z in b], streak=w, volume=float(np.median([r["vol"] for r in R])))
    return out, rows


if __name__ == "__main__":
    res = {}
    for h in (19, 17, 21):
        res[f"{h}:00"], R = main(h)
        if h == 19: res["bets"] = [r for r in R if r["x"] <= 1]
        print(h, json.dumps(res[f"{h}:00"]))
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "calm.json"), "w"), indent=0)
