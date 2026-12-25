"""CHART DATA (tools/web_public/nq/chartdata.js) + the pairing page's code (tools/chart_pair.py). docs/CHART_LIVE_LINK.md.
  1. node: tests/chartdata_harness.js (recorded day, live, quiet, lost, asleep, rolled, wrong clocks, junk, delayed switch, pairing)
  2. the QR page: only a Tailscale address, behind the #, no web service; the page, its script and the server name the same site
  3. nothing in the repo or on the site holds an address, and the switch in nq/terminal.js was not touched
    python -X utf8 -m tests.test_chartdata
"""
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import chart_pair as P  # noqa: E402

FAILS = []


def check(name, ok, d=""):
    print(("  ok  " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(d)[:300]}"))
    if not ok:
        FAILS.append(name)


def rd(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def main():
    node = shutil.which("node")
    if node:
        r = subprocess.run([node, os.path.join(ROOT, "tests", "chartdata_harness.js")], capture_output=True, text=True, timeout=120)
        print(r.stdout, end="")
        check("1. node harness", r.returncode == 0, r.stderr[-300:])
    else:
        print("[SKIP] node not found")
    u = "https://olympus-pc.tail1234.ts.net:8444"
    check("2. the link: the app's page, the address behind the #", P.link(u + "/") == "https://dcondax1-wq.github.io/nq/pair.html#pc=https%3A%2F%2Folympus-pc.tail1234.ts.net%3A8444", P.link(u))
    check("2. any other address is refused", all(P.page(x) is None for x in ("http://a.b.ts.net", "https://evil.example", "https://a.b.ts.net.evil.example", "https://a.b.ts.net/x", "https://a.b.ts.net\"><script>", "")))
    h = P.page(u)
    check("2. the page loads nothing from the web and sends no referrer", "<svg" in h and not re.search(r"(src|href)=[\"']?(https?:)?//", h) and "no-referrer" in h and "<script" not in h)
    from engine import chartlink
    check("2. one site everywhere", P.PAGE.startswith(chartlink.SITE_ORIGIN + "/"))
    pair = rd("tools/web_public/nq/pair.html") + rd("tools/web_public/nq/pair.js")
    check("3. the pair page: this phone's storage only, no address in it, no third-party script", not re.search(r"https?://", pair) and "savePair" in pair)
    for f in ("tools/web_public/nq/chartdata.js", "engine/chartlink.py", "scripts/live_link.ps1", "docs/CHART_LIVE_LINK.md"):
        if os.path.exists(os.path.join(ROOT, f)):
            found = [x for x in re.findall(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net", rd(f)) if "tail1234" not in x]
            check(f"3. {f}: no real tailnet address", not found, found)
    check("3. the owner's open question is still open: PUBLIC_PRICES = 'off'", "var PUBLIC_PRICES = 'off';" in rd("tools/web_public/nq/terminal.js"))
    print("FAILED" if FAILS else "all passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
