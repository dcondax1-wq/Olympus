"""GAIA DATA CATALOG (day-ascA 2026-12-07, ASC-083): tools/data_catalog.py on a fixture data folder + the committed docs/data_catalog.json.
    python -X utf8 -m tests.test_data_catalog
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tools import data_catalog as D  # noqa: E402

check = AK.check
NOW = 1796662800.0   # Mon 2026-12-07 12:20 ET
DAY = 86400


def main():
    tmp = tempfile.mkdtemp()
    try:
        t0 = 1790000000  # 2026-09-21
        rows = ["time,open,high,low,close,volume"]
        for i in range(0, 20):
            rows.append(f"{t0 + i * DAY},1,2,0,1,5")
        for i in range(30, 40):                       # a 10-day hole after day 19
            rows.append(f"{t0 + i * DAY},1,2,0,1,5")
        open(os.path.join(tmp, "NQ_5m.csv"), "w").write("\n".join(rows) + "\n")
        open(os.path.join(tmp, "VIX_1d.csv"), "w").write("date,open,high,low,close\n2026-11-02,1,1,1,1\n2026-11-03,1,1,1,1\n")
        open(os.path.join(tmp, "ES_5m.csv"), "w").write("time,open\nnot-a-time,1\n")       # unreadable
        os.makedirs(os.path.join(tmp, "cot"))
        open(os.path.join(tmp, "cot", "nq_tff.json"), "w").write("{}")
        c = D.catalog(tmp, NOW)
        nq, vix, es = c["datasets"]["nq_5m"], c["datasets"]["vix_1d"], c["datasets"]["es_5m"]
        check("a. NQ 5m: rows, first / last day, one gap of ~11 days found", nq["rows"] == 30 and nq["first"] == "2026-09-21" and nq["last"] == "2026-10-30" and nq["gaps_n"] == 1 and nq["gaps"][0]["days"] == 11.0, nq)
        check("a. checksum is the file's sha256", nq["sha256"] == hashlib.sha256(open(os.path.join(tmp, "NQ_5m.csv"), "rb").read()).hexdigest())
        check("a. an old last bar is stale, an unreadable file is reported not crashed", nq["status"] == "stale" and es["status"] == "unreadable", (nq["status"], es))
        check("a. a daily file with date strings reads (VIX 2 rows)", vix["rows"] == 2 and vix["first"] == "2026-11-02")
        check("a. a folder / json dataset is summarised (cot)", c["datasets"]["cot_nq"].get("status") in ("fresh", "stale") and c["datasets"]["cot_nq"].get("sha256"))
        check("a. missing expected sets are listed: ticks, books, es_1d, gex_1d ...", {"ticks", "books", "es_1d", "gex_1d", "nq_1m"} <= set(c["expected_missing"]), c["expected_missing"])
        check("a. --check exits 1 with missing sets", D.main(["--data", tmp, "--check", "--now", str(NOW)]) == 1)
        missing_dir = D.catalog(os.path.join(tmp, "nope"), NOW)
        check("a. a data folder that does not exist: everything missing, no crash", len(missing_dir["expected_missing"]) == len(D.EXPECTED))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    j = json.load(open(D.OUT, encoding="utf-8"))
    ds = j["datasets"]
    need = ["nq_5m", "nq_1m", "es_5m", "vix_1d", "vxn_1d", "gex_1d", "cot_nq", "ticks", "books"]
    check("b. docs/data_catalog.json lists NQ 5m/1m, ES, VIX/VXN/GEX/COT, ticks, books", all(k in ds for k in need), [k for k in need if k not in ds])
    check("b. each present set has coverage + checksum + freshness; ticks / books honestly missing", all(ds[k].get("first") and ds[k].get("status") for k in ("nq_5m", "nq_1m", "vix_1d")) and ds["nq_5m"].get("sha256")
          and ds["ticks"]["status"] == "missing" and ds["books"]["status"] == "missing")
    AK.finish()


if __name__ == "__main__":
    main()
