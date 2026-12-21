"""Universe: the biggest US companies, chosen POINT-IN-TIME from SEC's own records (no hand list, no today's index list).

How: SEC XBRL "frames" give every filer's public float (dei:EntityPublicFloat, from the 10-K cover, measured at the end of
Q2) for each year 2009-2025, including companies that were later bought out or went bust. Each year's top N by float
(sanity-checked against total assets to drop scale typos) joins the candidate pool. Prices then decide the monthly universe
(top 500 by market value at each month end, computed from price x shares in backtest.py).

What survivorship remains (reported in RESULT.md): (1) a delisted company with no ticker left at SEC and none Tiingo knows
is dropped (counted as `no_ticker`); (2) foreign 20-F filers (ASML, AZN ...) file no public float and are missing;
(3) Tiingo's free plan caps unique symbols per month, so the pool is capped (STOCKS_MAX_SYMBOLS, default 480).
"""
from __future__ import annotations

import os
import re

from tools.stocks.common import cpath, read_json, sec_json, write_json

YEARS = list(range(2009, 2026))
BENCH = ["SPY", "QQQ"]


def ticker_map(refresh=False) -> dict:
    """SEC company_tickers.json -> {ticker: {"cik", "name"}} (current filers)."""
    p = cpath("sec", "company_tickers.json")
    d = None if refresh else read_json(p)
    if not d:
        raw = sec_json("https://www.sec.gov/files/company_tickers.json")
        d = {v["ticker"].upper(): {"cik": int(v["cik_str"]), "name": v["title"]} for v in raw.values()}
        write_json(p, d)
    return d


def _frame(tag: str, year: int, taxonomy="dei", q=2):
    """One SEC frame (all filers' value of `tag` at calendar quarter end q of `year`)."""
    p = cpath("sec", "frames", f"{tag}_{year}{'' if q == 2 else f'q{q}'}.json.gz")
    d = read_json(p)
    if d is None:
        try:
            raw = sec_json(f"https://data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/USD/CY{year}Q{q}I.json")
            d = {str(r["cik"]): [r["val"], r["entityName"], r.get("accn")] for r in raw["data"]}
        except Exception:  # noqa: BLE001
            d = {}
        write_json(p, d)
    return d


def float_ranks(top: int = 400) -> dict:
    """{year: [(cik, float_usd, name), ...]} top `top` by sane public float."""
    out = {}
    for y in YEARS:
        # a company measures its float at the end of ITS fiscal Q2 (Apple: March, Microsoft: December): read all 4 quarters
        fl, assets = {}, {}
        for q in (1, 2, 3, 4):
            for cik, v in _frame("EntityPublicFloat", y, q=q).items():
                if cik not in fl or (v[0] or 0) > (fl[cik][0] or 0):
                    fl[cik] = v
        for q in (4, 2):
            for cik, v in _frame("Assets", y, "us-gaap", q=q).items():
                assets.setdefault(cik, v)
        rows = []
        for cik, (val, name, *rest) in fl.items():
            a = (assets.get(cik) or [None])[0]
            if not val or val > 4.5e12:
                continue
            if a is not None and (a < 1e9 or val > 80 * a):      # scale typos (a $1B company "floating" $1T)
                continue
            if a is None and val > 2e11:
                continue
            rows.append((int(cik), float(val), name, (rest or [None])[0]))
        rows.sort(key=lambda r: -r[1])
        out[y] = rows[:top]
    return out


def _sub_tickers(cik: int) -> list:
    p = cpath("sec", "subs_tickers", f"{cik}.json")
    d = read_json(p)
    if d is None:
        try:
            s = sec_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
            d = {"tickers": s.get("tickers") or [], "former": [f.get("name") for f in s.get("formerNames") or []]}
        except Exception:  # noqa: BLE001
            d = {"tickers": []}
        write_json(p, d)
    return d.get("tickers") or []


def _xbrl_ticker(cik: int, accns: list) -> list:
    """Delisted company: the XBRL instance file of its own 10-K is named '<ticker>-<date>.xml' by convention."""
    p = cpath("sec", "xbrl_ticker", f"{cik}.json")
    d = read_json(p)
    if d is None:
        d = {"tickers": []}
        for accn in list(dict.fromkeys(reversed(accns)))[:2]:
            try:
                idx = sec_json(f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/index.json")
                for it in idx.get("directory", {}).get("item", []):
                    m = re.match(r"^([a-z]{1,5})-(19|20)\d{6}(\.xml|_htm\.xml)$", it.get("name", ""))
                    if m:
                        d["tickers"] = [m.group(1).upper()]
                        break
            except Exception:  # noqa: BLE001
                pass
            if d["tickers"]:
                break
        write_json(p, d)
    return d["tickers"]


def build(max_symbols: int | None = None, per_year: int | None = None) -> dict:
    """Candidate pool -> data/stocks_cache/universe.json + a public summary dict."""
    max_symbols = max_symbols or int(os.environ.get("STOCKS_MAX_SYMBOLS", "480"))
    tmap = ticker_map()
    by_cik = {}
    for t, v in tmap.items():
        by_cik.setdefault(v["cik"], []).append(t)
    ranks = float_ranks(top=600)
    chosen, n = {}, per_year or 600
    # shrink the per-year depth until the pool fits the symbol cap
    while True:
        pool = {}
        for y, rows in ranks.items():
            for cik, val, name, accn in rows[:n]:
                e = pool.setdefault(cik, {"name": name, "years": [], "accn": []})
                e["years"].append(y)
                if accn:
                    e["accn"].append(accn)
        if len(pool) <= max_symbols - len(BENCH) or n <= 50:
            chosen = pool
            break
        n -= 10
    members, no_ticker = {}, []
    for cik, info in chosen.items():
        tick = sorted(by_cik.get(cik, []), key=len)
        if not tick:
            tick = _sub_tickers(cik)
        if not tick:
            tick = _xbrl_ticker(cik, info.get("accn") or [])
        tick = [t for t in tick if "-" not in t or t.count("-") == 1]
        if not tick:
            no_ticker.append({"cik": cik, "name": info["name"], "years": info["years"]})
            continue
        t = tick[0].upper().replace(".", "-")
        if re.search(r"ISHARES|SPDR|\bETF\b|GRAYSCALE|BITCOIN|GOLD TRUST", info["name"].upper()) or re.search(r"-P[A-Z]?$", t):
            continue                                        # exchange-traded trusts / preferred lines are not companies
        members[t] = {"cik": cik, "name": info["name"], "years": info["years"]}
    out = {"per_year_depth": n, "candidates": len(chosen), "members": members, "no_ticker": no_ticker, "bench": BENCH}
    write_json(cpath("universe.json"), out)
    return out


def load() -> dict:
    return read_json(cpath("universe.json")) or {}


if __name__ == "__main__":
    u = build()
    print(f"pool {u['candidates']} (top {u['per_year_depth']}/yr), with ticker {len(u['members'])}, no ticker {len(u['no_ticker'])}")
