"""The pairing picture for the phone chart (docs/CHART_LIVE_LINK.md): scripts/live_link.ps1 calls it once the private link is on.

    python -X utf8 tools/chart_pair.py --url https://<pc>.<tailnet>.ts.net[:port] --out <file>.html

Writes one page with a QR code: the Olympus app's Connect page with this PC's private address behind the # (a browser never sends that part to
the site). The code is made here (agency/upsells/qr.py), no web service sees it. The file stays on this PC, outside the repo.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
PAGE = "https://dcondax1-wq.github.io/nq/pair.html"
ADDRESS = re.compile(r"https://[a-z0-9][a-z0-9-]{0,62}\.[a-z0-9][a-z0-9-]{0,62}\.ts\.net(:\d{1,5})?")     # = nq/chartdata.js parsePair


def link(url: str) -> str | None:
    u = url.strip().rstrip("/").lower()
    return PAGE + "#pc=" + urllib.parse.quote(u, safe="") if ADDRESS.fullmatch(u) else None


def page(url: str) -> str | None:
    to = link(url)
    if not to:
        return None
    from agency.upsells import qr
    svg = qr.make(to, ecl="M").svg(title="Connect the Olympus app to this PC")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="referrer" content="no-referrer"><title>Connect your phone</title><style>
body{{margin:0;min-height:100vh;background:#05070a;color:#eef4fb;font:20px/1.5 "Segoe UI",system-ui,sans-serif;display:flex;gap:64px;align-items:center;justify-content:center;flex-wrap:wrap}}
svg{{width:min(440px,80vw);height:auto;border-radius:20px;display:block}}h1{{font-size:38px;line-height:1.15;margin:0 0 20px;font-weight:600}}ol{{padding-left:1.2em;margin:0;max-width:24em}}li{{margin:0 0 14px}}
p{{color:#a9b7c6;font-size:16px;max-width:30em}}code{{color:#9fd4ff;word-break:break-all}}</style></head><body>{svg}<div><h1>Live NQ on your phone</h1>
<ol><li>iPhone: the free Tailscale app is on, same account as this PC.</li><li>Olympus app: open the chart, tap Connect my PC.</li><li>Point the phone at this code.</li></ol>
<p>Once is enough. Only your own devices can use it. No camera? Type this in the app: <code>{html.escape(url.split('//')[1])}</code></p></div></body></html>"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    body = page(a.url)
    if not body:
        print("not a Tailscale address")
        return 1
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(body)
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
