#!/usr/bin/env python3
"""BRANCH PRIVACY: read what a branch ADDS before it lands in the public repo (q-privacy 2026-12-26).

test_privacy_sweep reads the whole tree after a landing; this reads only the new lines and new files of a branch, in seconds, so a
captain can check a helper's branch before the merge. Read-only: it never writes, merges, fetches or pushes.

    python -X utf8 tools/branch_privacy.py                             this checkout against origin/pc
    python -X utf8 tools/branch_privacy.py --base origin/pc REF ...    any refs you already fetched
    python -X utf8 tools/branch_privacy.py --json                      the same as JSON

Exit 1 when a branch has a STOP. A value is never printed: path, line and kind only.
  STOP   a key / token / webhook, a card or account number, the owner's name or email, a real-looking broker account id, a personal
         folder, a tailnet address, a webmail address, a phone number outside the agency's business lists, an age / birthday,
         a private file by name, the hidden bot named in a public page or data file, a raw tick / fills file, a photo with GPS in it
  LOOK   a data file over 1.5 MB, a JSON marked private, a new outside address a public page talks to
Tests: python -X utf8 -m tests.test_w26_q_privacy
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import hidden_bots as HB  # noqa: E402
from tools import history_scan as HS  # noqa: E402
from tools import site_privacy as SP  # noqa: E402

SITE = "tools/web_public/"
BIG = 1_500_000
LEADS = ("agency/", "research/web_leads/", SITE + "agency/", "tests/", "money_machines/")   # public business listings, test fixtures
DATA_EXT = (".csv", ".gz", ".json", ".jsonl", ".parquet", ".txt", ".pkl", ".npy", ".npz", ".zip", ".db")
RAW_RX = re.compile(r"(?i)(^|[/_.-])(raw_?ticks?|ticks?|time_?and_?sales|tape|level2|depth|executions?|nt_?(fills|trades|orders|executions))"
                    r"([_.-][^/]*)?\.(csv|jsonl|txt|parquet|gz|zip|db|bin)(\.gz)?$")
HOST_RX = re.compile(r"(?:fetch\(|new WebSocket\(|new EventSource\(|sendBeacon\(|import\()\s*[`'\"](?:https?|wss?)://([a-zA-Z0-9.-]+)")
GPS_RX = re.compile(rb"GPSLatitude|com\.apple\.quicktime\.location|\xa9xyz")
WEBMAIL_LINE = re.compile(r"(?i)[a-z0-9][a-z0-9._%+-]*@(?:gmail|googlemail|yahoo|ymail|outlook|hotmail|icloud|aol|protonmail|proton|live|msn)\.(?:com|me|co\.uk)\b")
MAIL_OK = {"demo.owner@gmail.com", "jane.doe@gmail.com", "zorblax.trader@gmail.com"}
STOP_KINDS = set(HS.SECRET_KINDS) | {"key / password assignment", "ntfy alert topic", "broker account id", "personal folder path",
                                     "Tailscale address", "tailnet name"}


def git(*a, raw=False):
    r = subprocess.run(["git", "-C", ROOT, *a], capture_output=True)
    return r.stdout if raw else r.stdout.decode("utf-8", "replace")


def names_hidden(line: str, hide) -> bool:
    """the line names a hidden bot, other than the switch itself ("hidden_bots", OLY_HIDDEN, a filter)"""
    line = re.sub(r"[\w./-]+\.(?:js|css)\b", "", line)                      # a script's file name is not a page that names it
    if not hide or not HB.mentions(line, hide):
        return False
    return not re.search(r"hidden_bots|OLY_HIDDEN|hidden\s*[.(]|/[a-z|]*blitz[a-z|]*/i?\.test", line, re.I)


def check_line(line: str, rel: str, vals=(), hide=()) -> list:
    """-> [(level, kind)] for one added line"""
    out = []
    test = rel.startswith("tests/")
    low = line.lower()
    for label, v in vals:
        if v.lower() in low:
            out.append(("STOP", "the owner's " + ("email" if "email" in label else "name")))
    for kind, value in HS.scan_line(line, rel):
        if kind in STOP_KINDS and HS.classify(kind, rel, value) != "fixture":
            out.append(("STOP", kind))
    if "@" in line and any(m.group(0).lower() not in MAIL_OK for m in WEBMAIL_LINE.finditer(line)) \
            and not re.search(r"(?i)(OFL|LICEN[CS]E|NOTICE|COPYING|AUTHORS)[^/]*$", rel):
        out.append(("STOP", "a webmail address"))
    if not test:
        # a price table is full of long numbers and one in ten passes the card check: there only the 4-4-4-4 way of writing one counts
        table = rel.endswith((".csv", ".jsonl", ".svg")) or line.count(",") > 40
        if any((not table or re.search(r"\d[ -]\d", m.group(1))) and SP.luhn(re.sub(r"\D", "", m.group(1))) and len(set(re.sub(r"\D", "", m.group(1)))) > 1 for m in SP.CARD_RX.finditer(line)):
            out.append(("STOP", "a card number"))
        if (SP.AGE_RX.search(line) and not rel.endswith((".js", ".mjs", ".py"))) or SP.OWNER_AGE_RX.search(line):
            out.append(("STOP", "an age or birthday"))
    if not rel.startswith(LEADS) and not rel.endswith((".svg", ".csv")) and any(m.group(3) != "555" for m in SP.PHONE_RX.finditer(line)):
        out.append(("STOP", "a phone number"))
    if rel.startswith(SITE) and not rel.startswith(SITE + "agency/"):
        if rel.endswith((".json", ".html", ".webmanifest", ".md", ".txt")) and names_hidden(line, hide):
            out.append(("STOP", "the hidden bot's name"))
        for m in HOST_RX.finditer(line):
            out.append(("LOOK", "talks to " + m.group(1)))
    return out


def check_file(rel: str, size: int, raw: bytes | None = None) -> list:
    """-> [(level, kind)] for one new file"""
    out = []
    if RAW_RX.search(rel) and not rel.startswith("tests/"):
        out.append(("STOP", "a raw tick / fills file"))
    why = SP.private_file(rel[len(SITE):], raw) if rel.startswith(SITE) else None
    if why:
        out.append(("STOP", f"the publish leaves it out ({why}): rename it, or the page stands empty"))
    elif os.path.basename(rel).lower() in {".env", "alerts.json", "ntfy.json", "netlify.json", "tv.json", "household.json", "memory.db"}:
        out.append(("STOP", "a private file"))
    if size > BIG and rel.endswith(DATA_EXT):
        out.append(("LOOK", f"{size / 1e6:.1f} MB of data"))
    if raw is not None and GPS_RX.search(raw):
        out.append(("STOP", "a photo or film with a place in it"))
    return out


def scan(ref: str, base: str) -> dict:
    """everything ref adds since it left base -> {"ref", "sha", "files", "lines", "findings": [{level, kind, file, line, n}]}"""
    mb = git("merge-base", base, ref).strip()
    rep = {"ref": ref, "sha": git("rev-parse", "--short=9", ref).strip(), "files": 0, "lines": 0, "findings": []}
    if not mb:
        rep["error"] = f"no common commit with {base}"
        return rep
    vals, hide, hits = SP.owner_idents(), HB.hidden(), {}

    def add(level, kind, rel, line):
        h = hits.setdefault((level, kind, rel), {"level": level, "kind": kind, "file": rel, "line": line, "n": 0})
        h["n"] += 1
    for row in git("diff", "--raw", "-z", "--no-renames", "--abbrev=40", "--diff-filter=AM", mb, ref).split("\0:"):
        meta, _, rel = row.lstrip(":").partition("\0")
        rel = rel.strip("\0")
        if not rel:
            continue
        rep["files"] += 1
        blob, new = meta.split()[3], meta.split()[4] == "A"
        size = int(git("cat-file", "-s", blob).strip() or 0)
        media = rel.lower().endswith((".jpg", ".jpeg", ".heic", ".mov", ".mp4", ".webp", ".png"))
        raw = git("cat-file", "blob", blob, raw=True) if size < 20_000_000 and (media or (rel.startswith(SITE) and rel.endswith(".json"))) else None
        if new:
            for level, kind in check_file(rel, size, raw):
                add(level, kind, rel, 0)
    rel, no = "", 0
    p = subprocess.Popen(["git", "-C", ROOT, "diff", "-U0", "--no-color", "--no-renames", "--no-ext-diff", mb, ref], stdout=subprocess.PIPE)
    in_head = False
    for b in p.stdout:
        s = b.decode("utf-8", "replace").rstrip("\n")
        if s.startswith("diff --git "):
            in_head = True
        elif in_head and s.startswith("+++ "):
            rel = s[6:].rstrip("\t")
        elif s.startswith("@@ "):
            in_head = False
            m = re.search(r"\+(\d+)", s)
            no = int(m.group(1)) - 1 if m else 0
        elif not in_head and s.startswith("+"):
            no += 1
            rep["lines"] += 1
            for level, kind in check_line(s[1:HS.MAX_LINE], rel, vals, hide):
                add(level, kind, rel, no)
    p.wait()
    # a data file is often one long line: touch one word and all of it is "new". The hidden bot's name counts only when there is more of it
    for k in [k for k in hits if k[1] == "the hidden bot's name" and k[2].endswith(".json")]:
        had, has = (len(re.findall("|".join(map(re.escape, hide)), git("show", f"{r}:{k[2]}"), re.I)) for r in (mb, ref))
        if had and has <= had:
            del hits[k]
    # an address this site already talks to is no news
    known = set()
    for k in [k for k in hits if k[1].startswith("talks to ")]:
        host = k[1][9:]
        if host in known or git("grep", "-l", "-F", "-m1", host, base, "--", SITE + "*.js", SITE + "*.html"):
            known.add(host)
            del hits[k]
    rep["findings"] = sorted(hits.values(), key=lambda h: (h["level"] != "STOP", h["file"], h["kind"]))
    rep["owner_known"] = bool(vals)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="What a branch adds that must never be public.")
    ap.add_argument("refs", nargs="*", default=[])
    ap.add_argument("--base", default="origin/pc")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    reps = [scan(r, a.base) for r in (a.refs or ["HEAD"])]
    stops = sum(1 for r in reps for f in r["findings"] if f["level"] == "STOP") + sum(1 for r in reps if r.get("error"))
    if a.json:
        print(json.dumps(reps, indent=1))
        return 1 if stops else 0
    for r in reps:
        n = sum(1 for f in r["findings"] if f["level"] == "STOP")
        print(f"[{'STOP' if n or r.get('error') else 'OK'}] {r['ref']} {r['sha']}: {r['files']} files, {r['lines']} new lines, {n} to fix"
              + (f" ({r['error']})" if r.get("error") else ""))
        for f in r["findings"]:
            print(f"   {f['level']}  {f['file']}" + (f":{f['line']}" if f["line"] else "") + f"  {f['kind']}" + (f" (x{f['n']})" if f["n"] > 1 else ""))
        if not r.get("owner_known", True):
            print("   note: this clone does not hold the owner's old commits, so his name could not be checked")
    return 1 if stops else 0


if __name__ == "__main__":
    sys.exit(main())
