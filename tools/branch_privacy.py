"""BRANCH PRIVACY: before a wave lands, read every line its branches ADD (every commit, so a value added and later removed is seen too) and
name what must not be public: keys, emails, phones, account ids, the owner's name or handles, personal folders, home networks, the hidden
bot in public site files, live fills / balances in new data files, big price tables. The repo is public. It prints path + kind + branch, never the value.

    python -X utf8 tools/branch_privacy.py 'w/*' [--base origin/pc] [--json out.json]
        (remote-tracking or local refs; fetch them first)
Detectors: tests/test_privacy_sweep.py (keys, emails, phones, ids) + tools/site_privacy.py (names collected at run time, folders). Read only."""
from __future__ import annotations
import argparse, collections, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
REPO = os.environ.get("BRANCH_PRIVACY_REPO", ROOT)   # another checkout (the test plants values in a throwaway one)
from tests import test_privacy_sweep as T  # noqa: E402
from tools import site_privacy as SP  # noqa: E402

LEADS = ("research/web_leads/", "tools/web_public/agency/", "agency/")
PATHS = re.compile(r"(?:[A-Z]:\\+Users\\+|/Users/|/home/)(?!user\b|runner\b|you\b|<|\{|name\b|me\b)([A-Za-z0-9._-]{3,})")
NET = re.compile(r"\b(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}|[a-z0-9-]+\.ts\.net)\b")
ASSIGN = re.compile(r"(?i)\b(?:api[_-]?key|secret|password|passwd|auth[_-]?token|access[_-]?token)\b[\"']?\s*[:=]\s*[\"']([^\"'\s]{12,})[\"']")
HIDDEN = re.compile(r"(?i)\bblitz\b|\bacct_?c\b|\bacctrb\w*")
MONEY = re.compile(r"(?i)\b(?:fill_?price|exec_?id|order_?id|fills?_at|cash_?value|net_?liquidation|realized_?pnl|account_?balance)\b")


# the owner's handles are public, his name is not: any handle's letters standing alone (not as the handle itself) are treated as a name
STEMS = sorted({re.sub(r"\d+$", "", h) for h in T.OWNER_HANDLES})
STEM_RX = re.compile(r"(?i)(?:" + "|".join(STEMS + [h[1:] for h in STEMS if len(h) < 9]) + r")(?!\d|[\w-]*-(?:wq|coder))")


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True).stdout.decode("utf-8", "replace")


def kinds(path, line, names):
    """[(kind)] of one added line"""
    out = []; lead = path.startswith(LEADS)
    for kind, _pre, rx, g in T.RULES:
        if (lead and kind in ("phone", "email")) or path.startswith(T.PATH_OK.get(kind, ())): continue
        for m in rx.finditer(line):
            v = m.group(g); low = v.lower()
            if kind == "email":
                if low in T.EMAIL_OK or not (re.search("@" + T.WEBMAIL + "$", low) or low.startswith(T.OWNER_HANDLES)) or line[max(0, m.start() - 3):m.start()] == "://" or low.endswith("github.com"): continue
            elif kind == "phone":
                if m.group(3) in SP.SAFE_PHONE_EXCHANGES: continue
            elif kind == "private ntfy topic":
                if v in SP.NTFY_EXAMPLES: continue
            elif T.looks_fake_key(v): continue
            out.append(kind)
    if "mffu" in line.lower() or any(f in line for f in SP.FIRMS):
        out += ["account id" for a, b, _p, d, k in SP.acct_matches(line) if k == "broker account" and len(d) >= 7 and not T.looks_fake_id(d)]
    low = line.lower()
    out += ["the owner's name" for n in names if n.lower() in low]
    if STEM_RX.search(line): out.append("the owner's name")
    out += ["personal folder" for _ in PATHS.finditer(line)] + ["home network address" for m in NET.finditer(line) if m.group(0) != "100.64.0.0"]
    out += ["password or key in code" for m in ASSIGN.finditer(line) if not T.looks_fake_key(m.group(1)) and not path.startswith("tests/")]
    if path.startswith("tools/web_public/") and not lead and HIDDEN.search(line): out.append("the hidden bot's name")
    if path.endswith((".json", ".jsonl", ".csv")) and MONEY.search(line): out.append("fill or balance field")
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("refs"); ap.add_argument("--base", default="origin/pc"); ap.add_argument("--json"); a = ap.parse_args()
    refs = git("for-each-ref", "--format=%(refname:short)", "refs/remotes/" + a.refs, "refs/heads/" + a.refs).split(); assert refs, "no such branches"
    names = [n for n in T.owner_names() if n.strip()] ; found = collections.defaultdict(set); lines = 0
    p = subprocess.Popen(["git", "-C", REPO, "log", "-p", "-m", "--first-parent", "--no-color", "--no-ext-diff", "-U0", "--format=%x01%H%n%B%x02", *refs, "--not", a.base], stdout=subprocess.PIPE)
    sha = path = ""; msg = False
    for raw in p.stdout:
        s = raw.decode("utf-8", "replace").rstrip("\n")
        if s.startswith("\x01"): sha, msg, path = s[1:], True, "(commit message)"; continue
        if msg:
            t = s.replace("\x02", "")
            for k in kinds(path, t, names):
                found[(path, k)].add(sha)
            if "\x02" in s: msg = False
            continue
        if s.startswith("+++ "): path = s[6:] if s.startswith("+++ b/") else ""; continue
        if s.startswith("+") and path and not path.endswith(".svg"):
            lines += 1
            for k in kinds(path, s[1:200000], names): found[(path, k)].add(sha)
    rows = []
    for (path, k), shas in sorted(found.items(), key=lambda x: (x[0][1], x[0][0])):
        br = sorted({b.split("night-1226-")[-1] for s in list(shas)[:3] for b in git("branch", "-a", "--contains", s, "--format=%(refname:short)").split() if b in refs})
        rows.append(dict(kind=k, path=path, commits=len(shas), branches=br))
    print(f"{len(refs)} branches, {lines:,} added lines read, {len(rows)} places to look at")
    for r in rows: print(f"  {r['kind']:26} {r['path']}  [{', '.join(r['branches'][:5])}{' ...' if len(r['branches']) > 5 else ''}]")
    if a.json: json.dump(rows, open(a.json, "w"), indent=1)
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
