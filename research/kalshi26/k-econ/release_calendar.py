#!/usr/bin/env python3
"""k-econ: the next 30 days of US releases, with what each Kalshi ladder says now and what the public nowcast says. Reads only; about 17 Kalshi requests through the shared clock.
    python research/kalshi26/k-econ/release_calendar.py [--days 30] [--from saved_open_events.json] [--text]      -> calendar.json
Release time = Kalshi's own closing time plus the few minutes it closes before the number. A ladder's middle = the number that is as likely to be beaten as missed at the middle of bid and ask."""
import argparse, datetime as dt, gzip, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import study
SERIES = {"KXJOBLESSCLAIMS": ("New jobless claims, one week", "", 0, "Labor Department"), "KXPAYROLLS": ("Jobs added", "", 0, "Bureau of Labor Statistics"), "KXU3": ("Unemployment rate", "%", 1, "Bureau of Labor Statistics"),
          "KXCPI": ("Prices, month on month (CPI)", "%", 1, "Bureau of Labor Statistics"), "KXCPICORE": ("Core prices, month on month", "%", 1, "Bureau of Labor Statistics"), "KXCPIYOY": ("Prices, year on year (CPI)", "%", 1, "Bureau of Labor Statistics"), "KXCPICOREYOY": ("Core prices, year on year", "%", 1, "Bureau of Labor Statistics"),
          "KXFEDDECISION": ("Fed decision", "", 0, "Federal Reserve"), "KXGDP": ("Growth, first look (GDP)", "%", 1, "Bureau of Economic Analysis"), "KXPCECORE": ("Core PCE prices, month on month", "%", 1, "Bureau of Economic Analysis"), "KXPCEHEAD": ("PCE prices", "%", 1, "Bureau of Economic Analysis"),
          "KXADP": ("Private jobs (ADP)", "", 0, "ADP"), "KXUSPPI": ("Producer prices, month on month", "%", 1, "Bureau of Labor Statistics"), "KXUSRETAIL": ("Retail sales", "%", 1, "Census Bureau"), "KXISMPMI": ("Factory survey (ISM)", "", 1, "ISM"), "KXISMSERVICES": ("Services survey (ISM)", "", 1, "ISM"), "KXJOLTSOPEN": ("Job openings", " million", 2, "Bureau of Labor Statistics")}


def fl(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def fetch():
    sys.path.insert(0, os.environ.get("KSHARE", "/home/user/kshare")); import kx
    return {s: (kx.get("events", fresh=True, series_ticker=s, status="open", with_nested_markets="true", limit=20) or {}).get("events", []) for s in SERIES}


def middle(L, h=.5):
    """where the ladder crosses 50% (or h), a straight line between two strikes; L = [(strike, mid)]"""
    L = sorted(L)
    for (a, p), (b, q) in zip(L, L[1:]):
        if p >= h >= q: return a + (b - a) * ((p - h) / (p - q) if p > q else .5)
    return None


def miss(vint, days):
    """(average miss, spread of the miss, n) of the nowcast this many days before its release, over every past release: a forecast five weeks early misses by more than the last one"""
    e = []
    for k, v in vint.items():
        if v["a"] is None or not v["d"] or k[:4] == "2020": continue
        rel = dt.date.fromisoformat(v["rel"] if v.get("rel") else v["d"][-1][0]); x = [d for d in v["d"] if d[0] <= str(rel - dt.timedelta(days=days))]
        if x: e.append(v["a"] - x[-1][1])
    return study.st.mean(e), study.st.pstdev(e), len(e)


def entry(s, e, V, acc, now):
    name, unit, dec, src = SERIES[s]; M = [m for m in e.get("markets") or [] if m.get("status") in ("active", "open", None)]
    if not M: return None
    close = min(m["close_time"] for m in M); ct = dt.datetime.fromisoformat(close.replace("Z", "+00:00")); ny = ct.astimezone(study.NY); rel = ny + dt.timedelta(minutes=5); rel = rel.replace(minute=rel.minute // 15 * 15)
    rows = []
    for m in M:
        b, a = fl(m.get("yes_bid_dollars")) or 0, fl(m.get("yes_ask_dollars")) or 1; k = fl(m.get("floor_strike")); k = k if k is not None else study.strike(m["ticker"])
        rows.append({"ticker": m["ticker"], "label": m.get("yes_sub_title") or m.get("subtitle"), "strike": k, "bid": b, "ask": a, "ask_size": fl(m.get("yes_ask_size_fp")), "bid_size": fl(m.get("yes_bid_size_fp")), "volume": fl(m.get("volume_fp")), "kind": m.get("strike_type")})
    good = [r for r in rows if r["ask"] - r["bid"] <= .15 and r["ask"] > 0]; lad = s != "KXFEDDECISION" and all(r["strike"] is not None for r in rows)
    out = {"event": e["event_ticker"], "series": s, "name": name, "about": e.get("sub_title") or e.get("title"), "source": src, "closes_utc": close, "release_ny": rel.strftime("%Y-%m-%d %H:%M"), "volume": round(sum(r["volume"] or 0 for r in rows)), "unit": unit}
    f = lambda x: f"{x:,.{dec}f}{unit}"
    if lad:
        rows.sort(key=lambda r: r["strike"]); out["ladder"] = [{k: r[k] for k in ("ticker", "strike", "bid", "ask", "bid_size", "ask_size", "volume")} for r in rows]
        L = [(r["strike"], (r["bid"] + r["ask"]) / 2) for r in good]; md = middle(L); ge = any(r["kind"] == "greater_or_equal" for r in rows)
        near = min(good, key=lambda r: abs((r["bid"] + r["ask"]) / 2 - .5), default=None); out["middle"] = None if md is None else round(md, 3)
        if near: out["says"] = f"{round(50 * (near['bid'] + near['ask']))}% that it is {'at least' if ge else 'above'} {f(near['strike'])}"
        lo, hi = middle(L, .9), middle(L, .1); out["eight_in_ten_between"] = [None if v is None else f(v) for v in (lo, hi)]
        steps = [(b, p - q) for (a, p), (b, q) in zip(L, L[1:]) if dec == 1 and abs(b - a - .1) < 1e-6]            # one printed value sits between two strikes 0.1 apart
        if steps and len(steps) == len(L) - 1:
            b, p = max(steps, key=lambda x: x[1]); out["most_likely"] = {"value": f(b), "chance": round(p, 3)}
    elif good:
        top = sorted(good, key=lambda r: -(r["bid"] + r["ask"])); out["choices"] = [{"ticker": r["ticker"], "label": r["label"], "bid": r["bid"], "ask": r["ask"], "ask_size": r["ask_size"]} for r in top]; out["says"] = f"{round(50 * (top[0]['bid'] + top[0]['ask']))}% {top[0]['label']}"
    fam = study.FAM.get(s)
    if fam and lad:
        n = study.known(V[fam], study.month_key({"s": s, "e": e["event_ticker"], "ct": int(ct.timestamp())}), now.timestamp()); er = miss(V[fam], min(40, (ct - now).days))
        if n:
            out["nowcast"] = {"value": round(n[1], 2), "published": n[0], "source": "Atlanta Fed GDPNow" if fam == "gdp" else "Cleveland Fed", "typical_miss_this_early": round(er[1], 2), "from_past_releases": er[2]}
            if near: out["nowcast"]["odds_same_strike"] = round(1 - study.cdf((near["strike"] + .05 - n[1] - er[0]) / er[1]), 3)
            h = acc.get(f"{fam} 12h", {}); out["nowcast"]["who_was_closer"] = None if (h.get("releases") or 0) < 10 else {"price": h.get("brier_price"), "nowcast": h.get("brier_nowcast"), "releases": h.get("releases")}
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--days", type=int, default=30); ap.add_argument("--from", dest="src"); ap.add_argument("--text", action="store_true"); a = ap.parse_args()
    ev = json.load(open(a.src)) if a.src else fetch(); now = dt.datetime.fromtimestamp(os.path.getmtime(a.src), dt.timezone.utc) if a.src else dt.datetime.now(dt.timezone.utc)
    V = json.load(gzip.open(os.path.join(HERE, "data", "vintages.json.gz"))); rf = os.path.join(HERE, "results.json"); R = json.load(open(rf)) if os.path.exists(rf) else {}
    out = [x for s, E in ev.items() for e in E for x in [entry(s, e, V, R.get("accuracy", {}), now)] if x and x["volume"] > 0 and now <= dt.datetime.fromisoformat(x["closes_utc"].replace("Z", "+00:00")) <= now + dt.timedelta(days=a.days)]
    for x in out: x["usual_move_cents_last_day"] = (R.get("average_move_cents", {}).get(x["series"]) or {}).get("24-12h")
    out.sort(key=lambda x: (x["release_ny"], x["series"]))
    json.dump({"at": now.strftime("%Y-%m-%dT%H:%MZ"), "days": a.days, "note": "Prices are the market's view, not advice. On past releases the price was closer than the nowcast: where they differ, trust the price.", "releases": out}, open(os.path.join(HERE, "calendar.json"), "w"), indent=1)
    for x in out: print(x["release_ny"], "|", x["name"], "|", x.get("says"), "| most likely", (x.get("most_likely") or {}).get("value"), (x.get("most_likely") or {}).get("chance"), "| 8 in 10", x.get("eight_in_ten_between"), "| nowcast", (x.get("nowcast") or {}).get("value"), (x.get("nowcast") or {}).get("odds_same_strike"), "|", x["volume"])


if __name__ == "__main__": main()
