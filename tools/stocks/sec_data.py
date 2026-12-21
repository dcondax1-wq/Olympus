"""SEC fundamentals + filing dates + insider buys for the universe (all free SEC sources, point-in-time by the FILED date).

- companyfacts (data.sec.gov/api/xbrl/companyfacts): revenue, cost of revenue, gross profit, net income, assets, diluted EPS,
  shares outstanding -> compact per-company extracts data/stocks_cache/sec/facts/<CIK>.json.gz ([end, start, val, filed, form]).
- submissions (data.sec.gov/submissions): 8-K filings with item 2.02 (earnings releases) + 10-Q/10-K filing dates.
- Form 4 open-market purchases (transaction code P) from SEC's quarterly "Insider Transactions Data Sets" (Form 345),
  one zip per quarter read and thrown away; only P rows for our CIKs are kept (data/stocks_cache/sec/insider_buys.csv.gz).
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import io
import os
import re
import sys
import zipfile

from tools.stocks.common import cpath, read_json, sec_get, sec_json, write_json

CONCEPTS = {
    "rev": [("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"), ("us-gaap", "Revenues"),
            ("us-gaap", "SalesRevenueNet"), ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"),
            ("us-gaap", "SalesRevenueGoodsNet"), ("us-gaap", "RevenuesNetOfInterestExpense")],
    "cogs": [("us-gaap", "CostOfRevenue"), ("us-gaap", "CostOfGoodsAndServicesSold"), ("us-gaap", "CostOfGoodsSold"),
             ("us-gaap", "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization")],
    "gp": [("us-gaap", "GrossProfit")],
    "ni": [("us-gaap", "NetIncomeLoss"), ("us-gaap", "ProfitLoss")],
    "assets": [("us-gaap", "Assets")],
    "eps": [("us-gaap", "EarningsPerShareDiluted"), ("us-gaap", "EarningsPerShareBasicAndDiluted"), ("us-gaap", "EarningsPerShareBasic")],
    "shares": [("dei", "EntityCommonStockSharesOutstanding"), ("us-gaap", "CommonStockSharesOutstanding")],
}
FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A", "20-F", "40-F", "10-KT"}


def extract_facts(doc: dict) -> dict:
    """companyfacts JSON -> {key: [[end, start, val, filed, form], ...]} merging the concept aliases (first alias wins per period)."""
    facts = doc.get("facts", {})
    out = {}
    for key, aliases in CONCEPTS.items():
        rows, seen = [], set()
        for tax, name in aliases:
            units = (facts.get(tax, {}).get(name) or {}).get("units") or {}
            for unit, items in units.items():
                if key == "eps" and "/shares" not in unit:
                    continue
                if key == "shares" and unit != "shares":
                    continue
                if key not in ("eps", "shares") and unit != "USD":
                    continue
                for it in items:
                    if it.get("form") not in FORMS:
                        continue
                    k = (it.get("start"), it["end"], it.get("filed"))
                    if k in seen:
                        continue
                    seen.add(k)
                    rows.append([it["end"], it.get("start"), it["val"], it.get("filed"), it.get("form")])
        rows.sort(key=lambda r: (r[3] or "", r[0]))
        out[key] = rows
    return out


def earnings_dates(sub: dict, extra_docs=()) -> dict:
    """submissions JSON -> {"er": [8-K item 2.02 filing dates], "periodic": [[filed, form, reportDate, accn], ...]}."""
    er, per = [], []
    blocks = [sub.get("filings", {}).get("recent", {})] + list(extra_docs)
    for b in blocks:
        forms, dates = b.get("form", []), b.get("filingDate", [])
        items, accn, rep = b.get("items", [""] * len(forms)), b.get("accessionNumber", []), b.get("reportDate", [""] * len(forms))
        for i, f in enumerate(forms):
            if f == "8-K" and "2.02" in (items[i] or ""):
                er.append([dates[i], accn[i]])
            elif f in ("10-Q", "10-K"):
                per.append([dates[i], f, rep[i], accn[i]])
    er.sort()
    per.sort()
    return {"er": er, "periodic": per}


def fetch_company(cik: int, force=False) -> bool:
    fp, sp = cpath("sec", "facts", f"{cik}.json.gz"), cpath("sec", "subs", f"{cik}.json.gz")
    ok = True
    if force or not os.path.exists(fp):
        try:
            write_json(fp, extract_facts(sec_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")))
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"  facts {cik}: {e}", file=sys.stderr)
    if force or not os.path.exists(sp):
        try:
            sub = sec_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
            extra = []
            for f in sub.get("filings", {}).get("files", []):
                if f.get("filingTo", "") >= "2009-01-01":
                    extra.append(sec_json("https://data.sec.gov/submissions/" + f["name"]))
            write_json(sp, earnings_dates(sub, extra))
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"  subs {cik}: {e}", file=sys.stderr)
    return ok


def load_facts(cik: int) -> dict:
    return read_json(cpath("sec", "facts", f"{cik}.json.gz")) or {}


def load_subs(cik: int) -> dict:
    return read_json(cpath("sec", "subs", f"{cik}.json.gz")) or {}


# ---------------- insider buys (Form 345 data sets) ----------------
INSIDER_CSV = "insider_buys.csv.gz"
INSIDER_COLS = ["filed", "trans_date", "cik", "owner", "shares", "price", "value", "accn", "officer"]


def _quarters(start=(2009, 1), end=None):
    today = dt.date.today()
    end = end or (today.year, (today.month - 1) // 3 + 1)
    y, q = start
    while (y, q) <= end:
        yield y, q
        y, q = (y + (q == 4), q % 4 + 1)


def _tsv(z: zipfile.ZipFile, name: str):
    for n in z.namelist():
        if n.upper().endswith(name):
            with z.open(n) as fh:
                yield from csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"), delimiter="\t")
            return


def parse_345(zbytes: bytes, ciks: set) -> list:
    """One quarter's Form 345 zip -> open-market purchase rows for our issuers."""
    z = zipfile.ZipFile(io.BytesIO(zbytes))
    subs = {}
    for r in _tsv(z, "SUBMISSION.TSV"):
        try:
            c = int(r.get("ISSUERCIK") or 0)
        except ValueError:
            continue
        if c in ciks and (r.get("DOCUMENT_TYPE") or "").startswith("4"):
            subs[r["ACCESSION_NUMBER"]] = (r.get("FILING_DATE"), c)
    owners = {}
    for r in _tsv(z, "REPORTINGOWNER.TSV"):
        a = r["ACCESSION_NUMBER"]
        if a in subs:
            owners.setdefault(a, (r.get("RPTOWNERCIK") or r.get("RPTOWNERNAME") or "?", r.get("RPTOWNER_RELATIONSHIP") or ""))
    out = []
    for r in _tsv(z, "NONDERIV_TRANS.TSV"):
        a = r["ACCESSION_NUMBER"]
        if a not in subs or (r.get("TRANS_CODE") or "") != "P" or (r.get("TRANS_ACQUIRED_DISP_CD") or "A") != "A":
            continue
        try:
            sh, px = float(r.get("TRANS_SHARES") or 0), float(r.get("TRANS_PRICEPERSHARE") or 0)
        except ValueError:
            continue
        filed, cik = subs[a]
        own, rel = owners.get(a, ("?", ""))
        out.append([_iso(filed), _iso(r.get("TRANS_DATE")), cik, own, sh, px, round(sh * px, 2), a,
                    int("officer" in rel.lower() or "director" in rel.lower())])
    return out


def _iso(s):
    s = (s or "").strip()
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(s[:11], fmt).date().isoformat()
        except ValueError:
            pass
    return s[:10]


def fetch_insiders(ciks: set, force=False) -> int:
    done_p = cpath("sec", "insider_quarters.json")
    st = read_json(done_p, {})
    st = st if isinstance(st, dict) else {}
    if not force and not set(ciks) <= set(st.get("ciks", [])):
        force = True                                    # new companies joined the universe: re-read every quarter
    done = set([] if force else st.get("quarters", []))
    path = cpath("sec", INSIDER_CSV)
    rows = []
    if os.path.exists(path) and not force:
        with gzip.open(path, "rt", newline="") as fh:
            rows = list(csv.reader(fh))[1:]
    today = dt.date.today()
    cur = f"{today.year}q{(today.month - 1) // 3 + 1}"
    try:   # SEC moves these zips between folders: read the listing page for each quarter's link
        page = sec_get("https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets").decode("utf-8", "replace")
        links = {m.group(2): m.group(1) for m in re.finditer(r'href="(/files/[^"]*?/((?:19|20)\d\dq[1-4])_form345\.zip)"', page)}
    except Exception as e:  # noqa: BLE001
        print(f"  form345 listing: {e}", file=sys.stderr)
        links = {}
    for y, q in _quarters():
        tag = f"{y}q{q}"
        if tag in done or tag not in links:
            continue
        try:
            zb = sec_get("https://www.sec.gov" + links[tag])
        except Exception as e:  # noqa: BLE001  (the running quarter is not published yet)
            print(f"  form345 {tag}: {e}", file=sys.stderr)
            continue
        new = parse_345(zb, ciks)
        rows = [r for r in rows if not r[7] in {n[7] for n in new}] + [[str(x) for x in n] for n in new]
        if tag != cur:
            done.add(tag)
        print(f"  form345 {tag}: {len(new)} buys", file=sys.stderr)
        with gzip.open(path, "wt", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(INSIDER_COLS)
            w.writerows(rows)
        write_json(done_p, {"quarters": sorted(done), "ciks": sorted(ciks)})
    return len(rows)


def load_insiders():
    import pandas as pd
    path = cpath("sec", INSIDER_CSV)
    if not os.path.exists(path):
        return pd.DataFrame(columns=INSIDER_COLS)
    return pd.read_csv(path, parse_dates=["filed", "trans_date"])


def recent_form4(members: dict, max_docs: int = 1500, log=None) -> dict:
    """Form 4s newer than SEC's last quarterly data set, straight from each company's filing list (the data sets lag ~3
    months). Also saves each company's SIC code (sec/sic.json: financials are left out of the quality signal).
    Parsed accession numbers are remembered, so a night reads only the new ones."""
    import xml.etree.ElementTree as ET
    st = read_json(cpath("sec", "insider_quarters.json"), {}) or {}
    qs = sorted(st.get("quarters", []))
    if qs:
        y, q = int(qs[-1][:4]), int(qs[-1][-1])
        since = dt.date(y + (q == 4), (q % 4) * 3 + 1, 1).isoformat()
    else:
        since = (dt.date.today() - dt.timedelta(days=120)).isoformat()
    seen_p = cpath("sec", "form4_seen.json")
    seen = set(read_json(seen_p, []) or [])
    sic = read_json(cpath("sec", "sic.json"), {}) or {}
    new, docs = [], 0
    for t, m in sorted(members.items()):
        cik = int(m["cik"])
        try:
            sub = sec_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        except Exception:  # noqa: BLE001
            continue
        sic[str(cik)] = sub.get("sic")
        r = sub.get("filings", {}).get("recent", {})
        for f, d, a, doc in zip(r.get("form", []), r.get("filingDate", []), r.get("accessionNumber", []), r.get("primaryDocument", [])):
            if f != "4" or d < since or a in seen or docs >= max_docs:
                continue
            docs += 1
            seen.add(a)
            try:
                x = sec_get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{a.replace('-', '')}/{doc.split('/')[-1]}")
                root = ET.fromstring(x)
            except Exception:  # noqa: BLE001
                continue
            try:
                if int((root.findtext("issuer/issuerCik") or "0").strip()) != cik:
                    continue
            except ValueError:
                continue
            owner = (root.findtext("reportingOwner/reportingOwnerId/rptOwnerCik") or "?").strip()
            rel = root.find("reportingOwner/reportingOwnerRelationship")
            officer = int(rel is not None and any((rel.findtext(k) or "").strip() in ("1", "true") for k in ("isOfficer", "isDirector")))
            for tr in root.findall("nonDerivativeTable/nonDerivativeTransaction"):
                if (tr.findtext("transactionCoding/transactionCode") or "").strip() != "P":
                    continue
                if (tr.findtext("transactionAmounts/transactionAcquiredDisposedCode/value") or "A").strip() != "A":
                    continue
                try:
                    sh = float(tr.findtext("transactionAmounts/transactionShares/value") or 0)
                    px = float(tr.findtext("transactionAmounts/transactionPricePerShare/value") or 0)
                except ValueError:
                    continue
                td = (tr.findtext("transactionDate/value") or d)[:10]
                new.append([d, td, cik, owner, sh, px, round(sh * px, 2), a, officer])
    write_json(seen_p, sorted(seen))
    write_json(cpath("sec", "sic.json"), sic)
    if new:
        path = cpath("sec", INSIDER_CSV)
        rows = []
        if os.path.exists(path):
            with gzip.open(path, "rt", newline="") as fh:
                rows = list(csv.reader(fh))[1:]
        accn = {n[7] for n in new}
        rows = [r for r in rows if r[7] not in accn] + [[str(x) for x in n] for n in new]
        with gzip.open(path, "wt", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(INSIDER_COLS)
            w.writerows(rows)
    return {"since": since, "docs_read": docs, "buys": len(new)}


def load_sic() -> dict:
    return {int(k): (int(v) if str(v or "").isdigit() else None) for k, v in (read_json(cpath("sec", "sic.json"), {}) or {}).items()}


def fetch_all(members: dict, insiders=True):
    n_ok = 0
    for i, (t, m) in enumerate(sorted(members.items())):
        n_ok += fetch_company(int(m["cik"]))
        if i % 50 == 0:
            print(f"  sec {i}/{len(members)} {t}", file=sys.stderr)
    n_ins = fetch_insiders({int(m["cik"]) for m in members.values()}) if insiders else 0
    rec = recent_form4(members) if insiders else {}
    return {"companies_ok": n_ok, "insider_rows": n_ins, "recent_form4": rec}


if __name__ == "__main__":
    from tools.stocks import universe
    u = universe.load() or universe.build()
    print(fetch_all(u["members"], insiders="--no-insiders" not in sys.argv))
