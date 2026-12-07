"""MISSED-TRADE LEDGER (day-ascA 2026-12-07, ASC-063): tools/missed_audit.py on a fixture day + the published (honestly empty) ledger.
    python -X utf8 -m tests.test_missed_audit
"""
from __future__ import annotations

import gzip
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tools import missed_audit as M  # noqa: E402

check = AK.check
T = 1793000000


def tr(day, t, side, src, usd, bot="LIT", acct="zlarior"):
    return {"day": day, "t": t, "side": side, "src": src, "usd": usd, "r": 1.0, "bot": bot, "acct": acct}


def main():
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "2026-10-27"))
        with gzip.open(os.path.join(tmp, "2026-10-27", "thoughts.jsonl.gz"), "wt") as fh:
            fh.write(json.dumps({"t": T + 600, "bot": "lit", "kind": "block", "text": "FEED STALE: new entries blocked"}) + "\n")
        trades = [tr("2026-10-26", T - 86400, "LONG", "live", 100.0), tr("2026-10-28", T + 86400, "SHORT", "live", -50.0),     # real period 10-26 .. 10-28
                  tr("2026-10-26", T - 86400, "LONG", "backtest", 90.0),                                                  # taken: matched
                  tr("2026-10-27", T, "SHORT", "backtest", 412.5),                                                        # missed, thought log says feed stale
                  tr("2026-10-27", T + 7200, "LONG", "backtest", -80.0),                                                  # missed, no line says why
                  tr("2026-10-27", T, "SHORT", "backtest", 999.0, bot="BLITZ", acct="blitz")]                              # hidden lane: never read
        res = M.audit(trades, None, tmp)
        rows = res["rows"]
        check("a FEED STALE block yields one missed row, reason feed_stale, the twin's $", any(r["reason"] == "feed_stale" and r["twin_usd"] == 412.5 and "FEED STALE" in r["evidence"] for r in rows), rows)
        check("a missed twin with no explaining thought is 'not_measured', never guessed", any(r["reason"] == "not_measured" and r["twin_usd"] == -80.0 for r in rows), rows)
        check("a twin matched by a real trade is not missed; BLITZ never appears", len(rows) == 2 and not any(r["bot"] == "BLITZ" for r in rows), rows)
        check("by_reason sums the twin $ per reason", res["by_reason"]["feed_stale"] == {"n": 1, "twin_usd": 412.5} and res["by_reason"]["not_measured"]["n"] == 1, res["by_reason"])
        res2 = M.audit([tr("2026-10-26", T, "LONG", "live", 5.0), tr("2026-10-14", T - 99999999, "LONG", "backtest", 9.0)], None, tmp)
        check("a twin that ends before the real period: no rows, a 'not measured' note", res2["rows"] == [] and "not measured" in res2["notes"][0], res2["notes"])
        check("rows for a day with no thought log say so", M.reason_for(None, "LIT", T)[0] == "not_measured")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    pub = json.load(open(M.OUT, encoding="utf-8"))
    check("research/lab/missed.json: v 1, notes explain why nothing is measurable today, no account ids / BLITZ", pub["v"] == 1 and pub["rows"] == [] and pub["notes"]
          and not re.search(r"MFFU[A-Z]{2,}\d{3,}|blitz", json.dumps(pub), re.I), pub["notes"])
    AK.finish()


if __name__ == "__main__":
    main()
