"""NO REAL ACCOUNT LAST-4 IN THE REPO'S PUBLIC SITE OR TESTS (lead 2026-12-03). The owner's MFFU account numbers end in a few known
4-digit runs; this file never holds them: it holds the first 16 hex of their sha256. Every 4-digit run in an ACCOUNT-ID place (after a
letter / _ / - as in MFFUEVBLDR0000001111, after … / ··/ ..., a quoted "dddd", after "ending / account / l4 ") in a tracked file under
tools/web_public (agency/ leads aside: shop phone numbers) or tests/ is hashed and must not be one of them. Fakes: 7316 7338 7350 7361 7372 (and 1111-4444 in the real-post fixture).
    python -X utf8 -m tests.test_no_real_last4
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = set(['0c064516a0ec5302', 'f9f6d07ef81e1c00', '25dcece36ebd3d3c', '413796c28a957ba7', 'dde66966c76b6d05'])
CTX = [re.compile(r'(?:(?<=[A-Za-z_])|(?<=[A-Za-z0-9]-))\d*?(\d{4})(?![0-9])'),   # "-6017" alone is an amount, not an id re.compile(r'(?<=["\'])0+(\d{4})(?=["\'])'), re.compile(r'(?:…\s?|··|\.\.\.)(\d{4})(?![0-9])'),
       re.compile(r'(?<=["\'])(\d{4})(?=["\'])'), re.compile(r'\b(?:ending|ends|account|acct|last4|l4) (\d{4})(?![0-9])')]
SKIP_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".glb", ".zip", ".pdf", ".ico", ".woff", ".woff2", ".mp3", ".wav", ".mp4")


def h(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()[:16]


def hits(text: str) -> int:
    text = re.sub(r'[A-Za-z0-9+/=]{300,}|\b0x[0-9A-Fa-f]+\b', ' ', text)     # 12-29: packed pictures / vectors and hex tables hold every 4-digit run by chance
    return sum(1 for rx in CTX for m in rx.finditer(text) if h(m.group(1)) in REAL)


def _still_sees() -> bool:
    """the packed-data rule above must not hide an account id: a fake one put in as "real" is still found beside a long packed run"""
    keep = set(REAL)
    try:
        REAL.add(h("7316"))
        return hits("A1b2" * 100 + ' id MFFUEVBLDR0000007316 "7316"') >= 2 and hits("A7316b" * 100) == 0
    finally:
        REAL.clear(); REAL.update(keep)


def main() -> int:
    files = subprocess.run(["git", "ls-files", "tools/web_public", "tests"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    bad = []
    for f in files:
        if f.endswith(SKIP_EXT) or f.startswith("tools/web_public/agency/") or "/pantheon/" in f:
            continue
        try:
            t = open(os.path.join(ROOT, f), encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        n = hits(t)
        if n:
            bad.append(f"{f} ({n})")
    ok = not bad and _still_sees() and hits("MFFUEVBLDR0000001111 …2222 \"3333\"") == 0 and len(REAL) == 5
    print(("PASS" if ok else "FAIL") + f" no real account last-4 in {len(files)} tracked files of tools/web_public + tests" + ("" if ok else f"  {bad[:10]}"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
