"""Data hub `trades` (lane d-newbiz, 2026-12-26): 20 local trades, their wages, workers and shops by year (BLS Quarterly Census of Employment and Wages).
    python -X utf8 tools/hubs/trades_build.py [--offline]      # about 20 s; writes tools/web_public/nq/hubs/trades.json
Free official files, no key. Private employers with payroll only: owners working alone are not in it, and wages are not sales or profit. The site price comes from
agency/pricebook.json. Any failure (or --offline) keeps the last good json."""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "web_public", "nq", "hubs", "trades.json")
BOOK = os.path.join(HERE, "..", "..", "agency", "pricebook.json")
FIRST = 2014
TRADES = [("23822", "Plumbing, heating, air"), ("23821", "Electricians"), ("23816", "Roofing"), ("23832", "Painting"), ("236118", "Home remodeling"), ("561730", "Landscaping"), ("561720", "Cleaning"),
          ("561710", "Pest control"), ("811111", "Auto repair"), ("811121", "Body shops"), ("722511", "Restaurants"), ("722515", "Coffee and snacks"), ("311811", "Bakeries"), ("812112", "Hair and beauty"),
          ("812111", "Barbers"), ("713940", "Gyms"), ("812910", "Pet care"), ("541940", "Vets"), ("621210", "Dentists"), ("541110", "Law offices")]


def table(period, area):
    """{industry: row} of private employers, or None when BLS has no such file yet."""
    y, q = period
    r = urllib.request.Request(f"https://data.bls.gov/cew/data/api/{y}/{q}/area/{area}.csv", headers={"User-Agent": "Mozilla/5.0 (data hub builder)"})
    try:
        with urllib.request.urlopen(r, timeout=90) as f:
            t = f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return {x["industry_code"]: x for x in csv.DictReader(io.StringIO(t)) if x["own_code"] == "5"}


def build():
    import datetime
    top = datetime.date.today().year
    want = [((y, "a"), "US000") for y in range(FIRST, top + 1)] + [((y, "a"), "24000") for y in (top - 2, top - 1)] + [((y, q), "US000") for y in (top - 1, top) for q in (1, 2, 3, 4)]
    with ThreadPoolExecutor(4) as p:
        got = dict(zip(want, p.map(lambda a: table(*a), want)))
    ys = [y for y in range(FIRST, top + 1) if got[((y, "a"), "US000")]]
    assert len(ys) >= 10 and ys == list(range(ys[0], ys[-1] + 1)), ys
    last = ys[-1]
    md = got.get(((last, "a"), "24000")) or {}
    qs = [(y, q) for y in (top - 1, top) for q in (1, 2, 3, 4) if got[((y, q), "US000")]]
    nq = qs[-1]
    out = []
    for code, nm in TRADES:
        S = []
        for y in ys:
            r = got[((y, "a"), "US000")].get(code)
            assert r and not r["disclosure_code"].strip(), (code, y)
            S.append((int(r["annual_avg_estabs"]), int(r["annual_avg_emplvl"]), int(r["total_annual_wages"])))
        q, p = got[(nq, "US000")][code], (got.get(((nq[0] - 1, nq[1]), "US000")) or {}).get(code)
        m = md.get(code)
        ok = m and not m["disclosure_code"].strip() and int(m["annual_avg_estabs"])
        i19 = ys.index(2019)
        out.append({"id": code, "k": nm, "shops": [s[0] for s in S], "jobs": [s[1] for s in S], "wages_m": [round(s[2] / 1e6) for s in S], "pay": round(S[-1][2] / S[-1][1]), "pay19": round(S[i19][2] / S[i19][1]),
                    "wages_shop": round(S[-1][2] / S[-1][0]), "workers_shop": round(S[-1][1] / S[-1][0], 1), "shops_since19": round(100 * (S[-1][0] / S[i19][0] - 1), 1),
                    "shops_net19": S[-1][0] - S[i19][0], "wages_yoy": round(100 * (S[-1][2] / S[-2][2] - 1), 1), "shops_yoy": round(100 * (S[-1][0] / S[-2][0] - 1), 1),
                    "q_shops_yoy": round(100 * (int(q["qtrly_estabs"]) / int(p["qtrly_estabs"]) - 1), 1) if p else None,
                    "md_shops": int(m["annual_avg_estabs"]) if m else None, "md_pay": round(int(m["total_annual_wages"]) / int(m["annual_avg_emplvl"])) if ok and int(m["annual_avg_emplvl"]) else None})
    b = json.load(open(BOOK, encoding="utf-8"))
    s = next(p for p in b["packages"] if p["id"] == "starter")
    price = {"name": s["name"], "setup": s["setup"], "monthly": s["monthly"], "first_year": s["setup"] + 12 * s["monthly"], "as_of": b["as_of"]}
    return {"v": 1, "id": "trades", "asof": str(last), "years": ys, "quarter": list(nq), "source": "US Bureau of Labor Statistics, Quarterly Census of Employment and Wages, private employers", "price": price, "trades": out}


def main():
    have = os.path.exists(OUT)
    if "--offline" in sys.argv:
        print("offline: kept", OUT); return 0
    try:
        d = build()
    except Exception as e:
        print("trades: kept the last good file:", repr(e)); return 0 if have else 1
    s = json.dumps(d, separators=(",", ":"))
    assert len(s) < 200_000
    open(OUT, "w", encoding="utf-8").write(s)
    print("trades:", len(s), "bytes, to", d["asof"], d["quarter"])
    for t in sorted(d["trades"], key=lambda t: -t["shops_since19"]):
        print(f"  {t['k']:24} shops {t['shops'][-1]:7} {t['shops_since19']:+6}% net {t['shops_net19']:+7} pay {t['pay']:7} wages/shop {t['wages_shop']:8} wages yoy {t['wages_yoy']:+5} q {t['q_shops_yoy']} MD {t['md_shops']} {t['md_pay']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
