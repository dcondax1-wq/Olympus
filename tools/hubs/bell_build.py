"""Before the bell (day-1219-scoutdata): the 8:00 AM ET card -> nq/hubs/bell.json, from local files only (no network).

    python -X utf8 tools/hubs/bell_build.py [--out tools/web_public/nq/hubs/bell.json]

Overnight NQ move in points (data/NQ_15m.csv, futures only), today's releases with ET times (data/news/events.csv, nq/news_week.json,
the Treasury auction dates and expected earnings dates crawler.json / earnings.json already hold) and "on days like this NQ's range ran
about X x normal" from our own NQ daily bars (n stated; under 8 days it says there are not enough). The logic lives in crawler_build.py
(bell_doc); nightly.py runs this after the crawler. Checked by tests/test_crawler_build.py."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.hubs import crawler_build as C  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--out" not in args:
        args += ["--out", os.path.join(C.os.path.dirname(C.OUT), "bell.json")]
    sys.exit(C.main(["--bell-only"] + args))
