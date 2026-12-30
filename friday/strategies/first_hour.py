"""The third strategy, added through the interface alone: the first hour's range breaks, hold to the close. A plain fixture for the shared tools, not one of the tested books."""
NAME, BOT, VENUE, INSTRUMENT, READS = "First hour", "Paper desk", "futures", "MNQ", ["NQ"]


def decide(feed):
    import pandas as pd
    b = feed["5m"]; t = pd.to_datetime(b["time"], unit="s", utc=True).dt.tz_convert("America/New_York"); out = []
    for _, d in b.assign(hm=t.dt.hour * 60 + t.dt.minute).groupby(t.dt.date):
        hour, rest = d[(d.hm >= 570) & (d.hm < 630)], d[(d.hm >= 630) & (d.hm < 955)]
        if len(hour) < 12 or rest.empty: continue
        hi, lo = hour.high.max(), hour.low.min(); go = rest[(rest.close > hi) | (rest.close < lo)]
        if go.empty or go.index[0] == rest.index[-1]: continue
        e = go.iloc[0]; up = e.close > hi; stop = lo if up else hi; after = rest.loc[go.index[0]:].iloc[1:]; hit = after[after.low <= stop] if up else after[after.high >= stop]
        x = hit.iloc[0] if len(hit) else after.iloc[-1]
        out.append({"at": int(e.time) + 300, "exit_at": int(x.time) + 300, "side": "buy" if up else "sell", "entry": float(e.close), "stop": float(stop), "target": None, "exit": float(stop if len(hit) else x.close), "reason": "STOP" if len(hit) else "TIME", "strategy": NAME, "inputs": {"high": float(hi), "low": float(lo)}})
    return out
