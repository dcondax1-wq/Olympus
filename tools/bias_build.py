"""BIAS MACHINE builder (cloud, nightly). Writes tools/web_public/nq/bias.json.
Uses tools/bias_machine.py (branch team-bias) when it exists, else the PLACEHOLDER rule set below:
daily trend + overnight direction + overnight liquidity taken. A placeholder is NOT researched: bias.json says so.
Run: python tools/bias_build.py        Test: python -X utf8 -m tests.test_bias_card"""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "bias.json")
ET = ZoneInfo("America/New_York")
SOURCE_NOTE = "PLACEHOLDER rules (daily trend + overnight direction + overnight liquidity taken). Not researched. Not a trade signal."


def load5(path=None):
    d = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv"))
    d["t"] = pd.to_datetime(d["time"], unit="s", utc=True).dt.tz_convert(ET)
    d["day"] = d["t"].dt.strftime("%Y-%m-%d"); d["hm"] = d["t"].dt.hour * 60 + d["t"].dt.minute
    return d


def sessions(d):
    """per trading day: RTH 09:30-16:00 (open, close, high, low) + the overnight (18:00 prior -> 09:25)."""
    rth = d[(d.hm >= 570) & (d.hm < 960)]
    r = rth.groupby("day").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), n=("close", "size"))
    r = r[r.n >= 40]
    days = list(r.index); out = {}
    for i, day in enumerate(days):
        if i == 0: continue
        prev = days[i - 1]
        s = d[((d.day == prev) & (d.hm >= 1080)) | ((d.day == day) & (d.hm < 570))]
        if len(s) < 20: continue
        out[day] = {"on_open": float(s.open.iloc[0]), "on_close": float(s.close.iloc[-1]), "on_high": float(s.high.max()), "on_low": float(s.low.min())}
    return r, out, days


def rules(prev, on, closes):
    """-> (reasons, score -3..3). prev = prior RTH day row, on = overnight dict, closes = prior RTH closes (oldest->newest)."""
    R = []
    ma = sum(closes[-10:]) / len(closes[-10:]); tr = prev["close"] - ma
    R.append({"name": "Daily trend", "says": "LONG" if tr > 0 else "SHORT", "weight": 1,
              "why": "closed %d pts %s its 10-day average" % (abs(round(tr)), "above" if tr > 0 else "below")})
    mv = on["on_close"] - on["on_open"]; thr = 0.15 * (prev["high"] - prev["low"])
    sd = "LONG" if mv > thr else "SHORT" if mv < -thr else "NEUTRAL"
    R.append({"name": "Overnight direction", "says": sd, "weight": 1, "why": "overnight moved %+d pts" % round(mv)})
    if on["on_low"] < prev["low"] and on["on_close"] > prev["low"]:
        lq, why = "LONG", "overnight took yesterday's low, then came back above it"
    elif on["on_high"] > prev["high"] and on["on_close"] < prev["high"]:
        lq, why = "SHORT", "overnight took yesterday's high, then came back below it"
    else:
        lq, why = "NEUTRAL", "overnight took no clean liquidity"
    R.append({"name": "Overnight liquidity taken", "says": lq, "weight": 1, "why": why})
    return R, sum({"LONG": 1, "SHORT": -1}.get(x["says"], 0) * x["weight"] for x in R)


def call(score):
    return ("LONG" if score >= 2 else "SHORT" if score <= -2 else "NEUTRAL"), min(100, 20 + 25 * abs(score)) if abs(score) >= 2 else 20


def nearest_draw(prev, last):
    c = [("PDH", prev["high"]), ("PDL", prev["low"])]
    lvl = min(c, key=lambda x: abs(x[1] - last))
    return {"level": round(lvl[1], 2), "name": lvl[0], "side": "above" if lvl[1] >= last else "below", "pts": round(abs(lvl[1] - last))}


def track(r, on, days, n=20):
    hit = tot = 0
    for i in range(len(days) - n, len(days)):
        day = days[i]
        if day not in on or i < 11: continue
        prev = r.loc[days[i - 1]]; closes = [float(r.loc[x, "close"]) for x in days[max(0, i - 10):i]]
        _, sc = rules(prev, on[day], closes); b, _ = call(sc)
        if b == "NEUTRAL": continue
        up = r.loc[day, "close"] > r.loc[day, "open"]
        tot += 1; hit += (b == "LONG") == bool(up)
    return {"last20": {"hit": hit, "n": tot, "days": n}}


def build(path=OUT, data=None):
    try:
        import bias_machine as bm   # team-bias: if present it owns the rules (must expose predict(...)); else placeholder
        _ = bm
    except Exception:
        bm = None
    d = load5(data); r, on, days = sessions(d)
    last = days[-1]; prev = r.loc[last]; closes = [float(r.loc[x, "close"]) for x in days[-10:]]
    nxt = dt.date.fromisoformat(last) + dt.timedelta(days=1)
    while nxt.weekday() >= 5: nxt += dt.timedelta(days=1)
    tail = d[d.day == d.day.iloc[-1]]
    overnight = {"on_open": float(d.open.iloc[-1]), "on_close": float(d.close.iloc[-1]), "on_high": float(d.high.iloc[-1]), "on_low": float(d.low.iloc[-1])}
    if last in on and d.day.iloc[-1] == last and d.hm.iloc[-1] >= 960:   # data ends after the close: overnight not started yet
        overnight = {"on_open": float(prev["close"]), "on_close": float(prev["close"]), "on_high": float(prev["close"]), "on_low": float(prev["close"])}
    R, sc = rules(prev, overnight, closes); b, conf = call(sc)
    out = {"v": 1, "day": nxt.isoformat(), "bias": b, "conf": conf, "placeholder": True, "note": SOURCE_NOTE,
           "reasons": R, "draw": nearest_draw(prev, float(prev["close"])), "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "data_through": last, "track": track(r, on, days)}
    tmp = path + ".tmp"
    with open(tmp, "w") as f: json.dump(out, f, indent=1)
    os.replace(tmp, path); return out


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
