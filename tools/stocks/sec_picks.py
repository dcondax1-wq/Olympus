"""Today's picks from SEC data only (no price feed yet): labelled "not price-tested yet".

Score = the factors whose long-only big-cap leg beat the market IN-SAMPLE (2010-2018) in factor_proof, weighted by that
in-sample edge (no peeking at 2019+). Today that is profitability / quality only, computed per stock as gross profit / total
assets (Novy-Marx 2013) from SEC companyfacts, financials excluded. Shown as evidence, NOT in the score (not tested here or
not positive in-sample): low asset growth, revenue growth, earnings yield on public float, the latest earnings surprise,
insider cluster buys (SEC Form 4, with their trade prices).

Big caps = the 300 largest members by their latest public float (SEC 10-K cover). Levels are % from YOUR entry; when a price
is known (a Form 4 trade price in the last 30 days, or a light Nasdaq last-close read for the top names) the $ levels are added.
"""
from __future__ import annotations

import datetime as dt
import json
import time

import pandas as pd

from tools.stocks import fundamentals as F
from tools.stocks import sec_data, universe
from tools.stocks.common import http_get

LEVELS = {"buy_within_pct": 3.0, "stop_pct": -12.0, "target_pct": 20.0, "horizon_days": 180}
SCORE_MAP = {"quality": "quality", "investment": "investment", "value": "value"}   # factor_proof ids usable from SEC data


def model_weights(proof: dict) -> dict:
    w = {}
    for sid in SCORE_MAP:
        t = proof["tests"].get(sid, {})
        e = (t.get("long_only") or {}).get("is", {}).get("annual_excess_pct")
        if e is not None and e > 0:
            w[sid] = e
    tot = sum(w.values())
    return {k: round(v / tot, 3) for k, v in w.items()} if tot else {}


def latest_float(members: dict) -> dict:
    fl = {}
    for y in (2024, 2025):
        for q in (1, 2, 3, 4):
            for cik, v in universe._frame("EntityPublicFloat", y, q=q).items():
                fl[int(cik)] = v[0]
    return {t: fl.get(int(m["cik"])) for t, m in members.items()}


def snapshot(members: dict, today=None) -> pd.DataFrame:
    today = pd.Timestamp(today or dt.date.today())
    d = pd.DatetimeIndex([today])
    d1 = pd.DatetimeIndex([today - pd.Timedelta(days=365)])
    sic = sec_data.load_sic()
    fl = latest_float(members)
    rows = []
    for t, m in members.items():
        cik = int(m["cik"])
        f = sec_data.load_facts(cik)
        if not f:
            continue
        p, p1 = F.company_panel(f, d), F.company_panel(f, d1)
        g = lambda k, pp=p: float(pp[k].iloc[0])  # noqa: E731
        fin = 6000 <= (sic.get(cik) or 0) <= 6799
        a, a1 = g("assets"), g("assets", p1)
        rev, rev1 = g("ttm_rev"), g("ttm_rev", p1)
        ev = F.eps_events(f, sec_data.load_subs(cik).get("er", []))
        ev = ev[pd.to_datetime(ev["known"]) <= today] if not ev.empty else ev
        last_filed = max((r[3] for k in ("gp", "rev", "assets") for r in f.get(k, []) if r[3]), default=None)
        rows.append({"ticker": t, "cik": cik, "name": m["name"], "float": fl.get(t), "financial": fin,
                     "quality": (g("ttm_gp") / a) if (a == a and a > 0 and not fin) else float("nan"),
                     "investment": -(a / a1 - 1) if (a == a and a1 == a1 and a1 > 0) else float("nan"),
                     "rev_growth": (rev / rev1 - 1) if (rev == rev and rev1 == rev1 and rev1 > 0) else float("nan"),
                     "value": (g("ttm_ni") / fl[t]) if fl.get(t) else float("nan"),
                     "sue": float(ev["sue"].iloc[-1]) if len(ev) else float("nan"),
                     "sue_ref": ev["ref"].iloc[-1] if len(ev) else None, "sue_date": ev["known"].iloc[-1] if len(ev) else None,
                     "last_filed": last_filed})
    return pd.DataFrame(rows)


def insider_view(members: dict, today=None, days=90) -> dict:
    today = pd.Timestamp(today or dt.date.today())
    ins = sec_data.load_insiders()
    by = {int(m["cik"]): t for t, m in members.items()}
    w = ins[(ins["filed"] <= today) & (ins["filed"] > today - pd.Timedelta(days=days)) & (ins["value"] > 0)]
    w = w[(w["trans_date"].isna()) | ((w["filed"] - w["trans_date"]).dt.days.between(-3, 60))]   # late / mistyped filings out
    out = {}
    for cik, g in w.groupby("cik"):
        t = by.get(int(cik))
        if not t:
            continue
        g = g.sort_values("filed")
        last = g[g["price"] > 0].tail(1)
        out[t] = {"insiders": int(g["owner"].nunique()), "value": float(g["value"].sum()), "accn": str(g["accn"].iloc[-1]),
                  "date": g["filed"].max().date().isoformat(),
                  "last_price": float(last["price"].iloc[0]) if len(last) else None,
                  "last_price_date": last["trans_date"].iloc[0].date().isoformat() if len(last) and pd.notna(last["trans_date"].iloc[0]) else None}
    return out


def nasdaq_last(tickers, max_req=25, gap=1.0) -> dict:
    """Light read of Nasdaq's end-of-day JSON for the top names only (lead-approved, <= 25 a night, 1 s apart).
    Stops after 2 failures in a row (it does not answer from every network); never retries around a block."""
    out, fails = {}, 0
    for t in list(tickers)[:max_req]:
        if fails >= 2:
            break
        try:
            to = dt.date.today()
            url = (f"https://api.nasdaq.com/api/quote/{t}/historical?assetclass=stocks&fromdate={(to - dt.timedelta(days=10)).isoformat()}"
                   f"&todate={to.isoformat()}&limit=10")
            d = json.loads(http_get(url, headers={"Accept": "application/json"}, timeout=15, tries=1))
            rows = (((d or {}).get("data") or {}).get("tradesTable") or {}).get("rows") or []
            if rows:
                px = float(str(rows[0]["close"]).replace("$", "").replace(",", ""))
                out[t] = {"close": px, "date": dt.datetime.strptime(rows[0]["date"], "%m/%d/%Y").date().isoformat(), "source": "Nasdaq end-of-day"}
                fails = 0
        except Exception:  # noqa: BLE001
            fails += 1
        time.sleep(gap)
    return out


def _pct(x, digits=0):
    return f"{x * 100:+.{digits}f}%" if x == x else "n/a"


def picks(members: dict, proof: dict, n=10, today=None, use_nasdaq=True, nq_last=None) -> tuple[list, dict]:
    w = model_weights(proof)
    snap = snapshot(members, today)
    if snap.empty or not w:
        return [], {"weights": w, "big_caps": 0}
    big = snap[snap["float"].notna()].sort_values("float", ascending=False).head(300).copy()
    score = None
    for k, wt in w.items():
        r = big[k].rank(pct=True)
        score = r * wt if score is None else score + r.fillna(0.5) * wt
    big["score"] = score / sum(w.values())
    big = big.dropna(subset=["score"]).sort_values("score", ascending=False)
    ins = insider_view(members, today)
    top = big.head(n)
    prices = nasdaq_last(top["ticker"]) if use_nasdaq else {}
    asof = (pd.Timestamp(today) if today else pd.Timestamp(dt.date.today())).date().isoformat()
    ranks = []
    for i, r in enumerate(top.itertuples()):
        t = r.ticker
        ev = [{"source": "SEC companyfacts (10-Q/10-K)", "ref": f"CIK{r.cik:010d}", "date": r.last_filed,
               "value": f"gross profit / assets {r.quality:.2f} (rank {big['quality'].rank(pct=True)[r.Index] * 100:.0f}/100 of {len(big)} big caps)"},
              {"source": "SEC companyfacts", "ref": f"CIK{r.cik:010d}", "date": r.last_filed,
               "value": f"asset growth 1y {_pct(-r.investment)}, revenue growth 1y {_pct(r.rev_growth)}, earnings / public float {_pct(r.value, 1)}"}]
        if r.sue_ref:
            ev.append({"source": "SEC 8-K item 2.02 / 10-Q", "ref": r.sue_ref, "date": r.sue_date,
                       "value": f"latest earnings surprise (SUE) {r.sue:+.1f}"})
        iv = ins.get(t)
        if iv:
            ev.append({"source": "SEC Form 4 (open-market buys, 90 days)", "ref": iv["accn"], "date": iv["date"],
                       "value": f"{iv['insiders']} insider(s) bought ${iv['value'] / 1e6:.2f}M"
                                + (f", last at ${iv['last_price']:.2f} on {iv['last_price_date']}" if iv.get("last_price") else "")})
        price, psrc = None, None
        if t in prices:
            price, psrc = prices[t]["close"], f"{prices[t]['source']} {prices[t]['date']}"
        elif iv and iv.get("last_price") and iv.get("last_price_date") and \
                (pd.Timestamp(asof) - pd.Timestamp(iv["last_price_date"])).days <= 30:
            price, psrc = iv["last_price"], f"insider trade price {iv['last_price_date']} (SEC Form 4)"
        tops = [k for k in w if big[k].rank(pct=True).get(r.Index, 0) >= 0.8]
        if iv and iv["insiders"] >= 2:
            tops.append("insider")
        L = LEVELS
        item = {"ticker": t, "score": round(float(r.score), 4), "top_factors": tops,
                "why": (f"#{i + 1} of {len(big)} big US companies on profitability (gross profit / assets, SEC filings). "
                        "Weak evidence: profitability beat the market in big caps in both 2010-18 and 2019-26 but did not clear "
                        "the multiple-testing bar. Not price-tested yet."),
                "buy_zone": f"within {L['buy_within_pct']:.0f}% of today's price",
                "stop": f"{L['stop_pct']:.0f}% from your entry", "target": f"+{L['target_pct']:.0f}% from your entry",
                "horizon_days": L["horizon_days"], "conviction": "low", "weight_pct": 4.0,
                "levels_pct": {k: v for k, v in L.items() if k != "horizon_days"}, "price_tested": False,
                "name": r.name, "evidence": ev}
        if price:
            item.update({"last": round(price, 2), "last_source": psrc,
                         "buy_zone_px": [round(price * (1 - L["buy_within_pct"] / 100), 2), round(price * 1.01, 2)],
                         "stop_px": round(price * (1 + L["stop_pct"] / 100), 2), "target_px": round(price * (1 + L["target_pct"] / 100), 2)})
        if nq_last:
            item["nq_at_pick"] = nq_last
        ranks.append(item)
    return ranks, {"weights": w, "big_caps": int(len(big)), "nasdaq_prices": len(prices)}
