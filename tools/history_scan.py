"""HISTORY SCAN (ASC-124): secrets / PII anywhere in the full git history, masked.

One command, reproducible, read-only (works on a sparse checkout: it reads the object store, not files):

    python -X utf8 tools/history_scan.py            # scan everything reachable (git log -p --all), write research/ops/history_scan.md
    python -X utf8 tools/history_scan.py --since 500 --out /tmp/x.md     # last 500 commits only / another report path
    python -X utf8 -m tests.test_history_scan                              # the self test (a tiny temp repo)

It reads every ADDED line of every commit and applies the detectors the repo already trusts (tools/site_privacy: TOKEN_RX,
KEY_ASSIGN_RX, firm account ids, tailnet / Tailscale, ntfy topics) plus full-length email and account-id regexes. For each distinct
hit it keeps: kind, file, first commit, last commit, count, whether the same value is still in HEAD. A hit under tests/ is a
"fixture" (the tests hold fake keys on purpose to prove redaction works); it is listed but never needs rotation.

NOTHING secret is ever printed: a value is shown as first 2 chars + stars + last 2 chars + length (site_privacy.masked), a hit is
identified by file and commit only. The raw value lives in memory for the HEAD check and is dropped.
Exit code: 0 if no non-fixture hit looks live, 1 otherwise (so a pre-private-flip gate can use it).
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
from tools import site_privacy as SP  # noqa: E402

DEFAULT_OUT = os.path.join("research", "ops", "history_scan.md")
# data-like files: huge, no secrets worth the time (the same set tests/test_repo_secrets skips)
SKIP_EXT = (".csv", ".gz", ".zip", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".glb", ".hdr", ".ogg", ".m4a", ".mp3", ".woff", ".woff2",
            ".ttf", ".ico", ".pdf", ".wasm", ".bin", ".pyc", ".parquet", ".npy", ".npz", ".db", ".sqlite", ".mp4", ".mov", ".webm", ".pkl", ".pickle", ".jar", ".so", ".dll", ".exe", ".dat")
MAX_LINE = 400_000            # a longer added line (minified bundle / data blob) is cut here, never skipped whole
FULL_EMAIL_RX = re.compile(r"(?<![\w.%+-])([A-Za-z0-9][A-Za-z0-9._%+-]{0,63})@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24})(?![\w-])")
# an e-mail a person could own. Placeholders, bots and package-style "@scope/name" are not.
SAFE_EMAIL_LOCAL = {"noreply", "no-reply", "you", "your", "user", "name", "me", "email", "someone", "foo", "bar", "test", "example",
                    "info", "hello", "admin", "support", "owner", "x", "a", "john", "jane", "alice", "bob"}
SAFE_EMAIL_DOMAIN_END = (".png", ".jpg", ".svg", ".js", ".css", ".woff", ".woff2", ".webp", ".gif", ".json", ".html", ".py", ".md")
FULL_ACCT_RX = re.compile(r"(?<![A-Za-z0-9])((?i:MFFU)[A-Za-z0-9]{0,24}?-?)(\d{7,14})(?![A-Za-z0-9])")
SECRET_KINDS = ("private key", "AWS key", "GitHub token", "Slack token", "Stripe secret", "OpenAI / Anthropic key", "Google API key",
                "Telegram bot token", "Discord webhook", "Netlify token", "ntfy access token", "JWT", "push subscription")
# kinds that are a credential (rotate) vs identity / privacy data (judge, maybe scrub)
LIVE_KINDS = set(SECRET_KINDS) | {"key / password assignment", "ntfy alert topic"}
FAKE_VALUE_RX = re.compile(r"(?i)(example|fake|dummy|placeholder|changeme|xxxx|your[-_ ]|sample|redact|0{6,}|1234|abcd)")


def looks_fake_digits(d: str) -> bool:
    return "0000" in d or "1234" in d or "9999" in d or len(set(d)) <= 2


def email_ok(local: str, domain: str) -> bool:
    d = domain.lower()
    return (local.lower() in SAFE_EMAIL_LOCAL or d.endswith(SAFE_EMAIL_DOMAIN_END) or d in SP.SAFE_EMAIL_DOMAINS
            or d.endswith(".noreply.github.com") or d.endswith(("example.com", "example.org", "example.net")) or "." not in d)


def scan_line(line: str, rel: str):
    """-> [(kind, raw_value)] for one added line. Cheap literal pre-checks keep a 3 GB history fast."""
    out = []
    for name, lit, rx in SP.TOKEN_RX:
        if lit in line:
            out += [(name, m.group(0)) for m in rx.finditer(line)]
    low = line.lower()
    if any(w in low for w in SP.KEY_WORDS):
        out += [("key / password assignment", m.group(1)) for m in SP.KEY_ASSIGN_RX.finditer(line)]
    if "nq-" in line:
        out += [("ntfy alert topic", m.group(0)) for m in SP.NTFY_TOPIC_RX.finditer(line) if m.group(0) not in SP.NTFY_EXAMPLES]
    if "100." in line:
        out += [("Tailscale address", m.group(0)) for m in SP.TAILSCALE_IP_RX.finditer(line)
                if m.group(0) not in SP.SAFE_TAILSCALE_IPS | {"100.64.0.0"}]
    if ".ts.net" in line:
        out += [("tailnet name", m.group(0)) for m in SP.TAILNET_RX.finditer(line)
                if m.group(2).lower() not in SP.SAFE_TAILNETS and not m.group(2).startswith(("your", "<"))]
    if "@" in line:
        out += [("email", m.group(0)) for m in FULL_EMAIL_RX.finditer(line) if not email_ok(m.group(1), m.group(2)) and len(m.group(0)) >= 8]
    if any(c.isdigit() for c in line) and ("MFFU" in line or "mffu" in low or any(f in line for f in SP.FIRMS)):
        seen = set()
        for a, b, _p, d, k in SP.acct_matches(line):
            if k == "broker account" and len(d) >= 7 and not looks_fake_digits(d):
                out.append(("broker account id", line[a:b]))
                seen.add((a, b))
        for m in FULL_ACCT_RX.finditer(line):
            if not looks_fake_digits(m.group(2)) and (m.start(), m.end()) not in seen and not any(m.group(0) in v for _k, v in out):
                out.append(("broker account id", m.group(0)))
    if ("/Users/" in line or "/home/" in line or "sers\\" in line) and ("sers" in line):
        out += [("personal folder path", m.group(0)) for m in SP.USER_PATH_RX.finditer(line) if not SP._user_ok(m.group(2) or m.group(4) or "")]
    return out


def classify(kind: str, rel: str, value: str) -> str:
    """fixture (tests/ or a documented fake) | review (identity / privacy) | LIVE? (looks like a real credential)"""
    if rel.startswith("tests/") or FAKE_VALUE_RX.search(value):
        return "fixture"
    if kind in LIVE_KINDS:
        return "LIVE?"
    return "review"


class Scan:
    def __init__(self):
        self.hits = {}                # (kind, rel, value) -> dict(first, last, n, raw)
        self.commits = 0
        self.lines = 0
        self.skipped_files = 0

    def add(self, kind, rel, value, sha, when):
        """git log lists newest first, so the running commit count orders commits even when two share a timestamp."""
        seq = self.commits
        h = self.hits.get((kind, rel, value))
        if h is None:
            self.hits[(kind, rel, value)] = {"newest": (when, sha), "oldest": (when, sha), "n": 1, "lo": seq, "hi": seq}
            return
        h["n"] += 1
        if seq < h["lo"]:
            h["lo"], h["newest"] = seq, (when, sha)
        if seq > h["hi"]:
            h["hi"], h["oldest"] = seq, (when, sha)


def stream(repo: str, since: int | None):
    cmd = ["git", "-C", repo, "log", "-p", "--all", "--no-color", "--no-renames", "-U0", "--text", "--format=\x01%H %ct"]
    if since:
        cmd.insert(5, f"-n{since}")
    cmd += ["--", "."] + [f":(exclude,glob)**/*{e}" for e in SKIP_EXT]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def run_scan(repo: str = ROOT, since: int | None = None) -> Scan:
    sc = Scan()
    p = stream(repo, since)
    sha, when, rel = "", 0, ""
    for raw in p.stdout:
        if raw[:1] == b"\x01":
            parts = raw[1:].decode("ascii", "replace").split()
            sha, when = parts[0], int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            sc.commits += 1
            continue
        if raw.startswith(b"+++ "):
            t = raw[4:].decode("utf-8", "replace").rstrip("\n")
            rel = t[2:] if t.startswith("b/") else ""
            continue
        if raw[:1] != b"+":
            continue
        line = raw[1:MAX_LINE].decode("utf-8", "replace")
        sc.lines += 1
        for kind, value in scan_line(line, rel):
            sc.add(kind, rel, value, sha, when)
    p.wait()
    return sc


def author_emails(repo: str) -> dict:
    """distinct commit author / committer e-mails (git metadata, public with the repo) -> {masked: count}; bots / noreply left out"""
    try:
        out = subprocess.run(["git", "-C", repo, "log", "--all", "--format=%ae%n%ce"], capture_output=True, text=True, timeout=300).stdout
    except Exception:  # noqa: BLE001
        return {}
    cnt: dict = {}
    for e in out.split():
        loc, _, dom = e.partition("@")
        if dom and not email_ok(loc, dom):
            cnt[e] = cnt.get(e, 0) + 1
    return cnt


def at_head(repo: str, rel: str, value: str, grep_budget: list) -> str:
    """'yes' (same file still holds it) | 'moved' (elsewhere in HEAD) | 'no' | 'unknown'"""
    try:
        r = subprocess.run(["git", "-C", repo, "show", f"HEAD:{rel}"], capture_output=True, timeout=60)
        if r.returncode == 0 and value.encode("utf-8", "replace") in r.stdout:
            return "yes"
    except Exception:  # noqa: BLE001
        return "unknown"
    if grep_budget[0] <= 0:
        return "no (file only)"
    grep_budget[0] -= 1
    try:
        r = subprocess.run(["git", "-C", repo, "grep", "-qF", "-e", value, "HEAD", "--"], capture_output=True, timeout=300)
        return "moved" if r.returncode == 0 else "no"
    except Exception:  # noqa: BLE001
        return "unknown"


def short(sha_when) -> str:
    when, sha = sha_when
    return f"{sha[:9]} {datetime.datetime.fromtimestamp(when, datetime.timezone.utc).strftime('%Y-%m-%d')}"


def collect(sc: Scan, repo: str = ROOT) -> list:
    """one row per distinct hit, masked: dicts with kind, file, class, value (masked), first, last, n, head"""
    budget = [40]
    rows = []
    for (kind, rel, value), h in sc.hits.items():
        cls = classify(kind, rel, value)
        rows.append({"kind": kind, "file": rel, "cls": cls, "value": SP.masked(value), "first": short(h["oldest"]), "last": short(h["newest"]),
                     "n": h["n"], "head": "n/a (fixture)" if cls == "fixture" else at_head(repo, rel, value, budget)})
    order = {"LIVE?": 0, "review": 1, "fixture": 2}
    rows.sort(key=lambda r: (order[r["cls"]], r["kind"], r["file"], r["first"]))
    return rows


def render(rows: list, sc: Scan, emails: dict, repo_head: str, secs: float) -> str:
    live = [r for r in rows if r["cls"] == "LIVE?"]
    review = [r for r in rows if r["cls"] == "review"]
    fixt = [r for r in rows if r["cls"] == "fixture"]
    L = ["# History scan (secrets / PII), masked", "",
         f"Generated by `python -X utf8 tools/history_scan.py` on {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')};",
         f"HEAD {repo_head[:9]}; {sc.commits} commits, {sc.lines:,} added lines read, {secs:.0f} s. Every value below is masked",
         "(first 2 + last 2 characters + length). Nothing here is a full secret, e-mail or account id.", "",
         "## Verdict", "",
         f"- Looks-live credentials (rotate): **{len(live)}**" + ("" if not live else " (see rotation list)"),
         f"- Identity / privacy hits to judge (emails, account ids, tailnet, personal paths): **{len(review)}**",
         f"- Fixtures (tests/ or an obvious fake; no action): **{len(fixt)}**",
         f"- Commit author / committer e-mails that are not a noreply or placeholder: **{len(emails)}** (git metadata, listed below)", ""]

    def table(title, rs):
        L.append(f"## {title}")
        L.append("")
        if not rs:
            L.extend(["None.", ""])
            return
        L.extend(["| kind | file | masked value | first commit | last commit | adds | in HEAD |", "|---|---|---|---|---|---|---|"])
        for r in rs:
            L.append(f"| {r['kind']} | `{r['file']}` | `{r['value']}` | {r['first']} | {r['last']} | {r['n']} | {r['head']} |")
        L.append("")

    if review:
        L += ["## Identity / privacy hits by kind", "", "| kind | distinct hits | still in HEAD |", "|---|---|---|"]
        for k in sorted({r["kind"] for r in review}):
            rs = [r for r in review if r["kind"] == k]
            L.append(f"| {k} | {len(rs)} | {sum(1 for r in rs if r['head'] in ('yes', 'moved'))} |")
        L.append("")
    table("Looks-live credentials", live)
    table("Identity / privacy hits", review)
    if emails:
        L += ["## Commit metadata e-mails", "", "| masked | commits |", "|---|---|"]
        L += [f"| `{SP.masked(e)}` | {n} |" for e, n in sorted(emails.items(), key=lambda kv: -kv[1])]
        L.append("")
    L += ["## Rotation list for the owner", ""]
    if not live:
        L += ["No hit looks like a live credential, so there is nothing to rotate on this evidence alone.", ""]
    else:
        L += ["Treat each as exposed (the repo was public): revoke / regenerate it at the issuer, then replace it on the PC.", ""]
        for i, r in enumerate(live, 1):
            L.append(f"{i}. {r['kind']} in `{r['file']}` (first seen {r['first']}; in HEAD: {r['head']}): rotate.")
        L.append("")
    if review:
        L += ["Identity hits: an e-mail or account id gives no access by itself, but decide whether to scrub history (git filter-repo) "
              "or accept it before the repo flips private (private does not erase copies already cached elsewhere).", ""]
    table("Fixtures (listed for completeness)", fixt)
    L += ["## Limits of this scan", "",
          "- Pattern based: it finds the key shapes the repo's own tests know (GitHub, AWS, Slack, Stripe, OpenAI / Anthropic, Google, Telegram, "
          "Discord, Netlify, ntfy, JWT, push subscriptions, private-key headers, password / key assignments), e-mails, MFFU-style account ids, "
          "tailnet names / Tailscale addresses, ntfy topics and personal folder paths. A secret with an unknown shape is not found.",
          "- Only ADDED lines are read (a value removed later is still in the history, which is the point). Data files (csv, gz, images ...) are skipped.",
          "- A 'fixture' is a hit under tests/ or one that says example / fake / dummy: the tests hold fake keys on purpose. A private-key hit "
          "there is the header line only; it was not a real key body when written (tests/test_repo_secrets.py a. keeps real ones out of the tree).",
          "- Making the repo private does not erase copies already cloned or cached elsewhere; the rotation list is what protects the owner.", "",
          "## How to reproduce", "", "`python -X utf8 tools/history_scan.py` (about a few minutes on the full history; `--since N` for the last N commits).", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=ROOT)
    ap.add_argument("--since", type=int, default=None, help="only the newest N commits")
    ap.add_argument("--out", default=None, help="report path (default research/ops/history_scan.md under --repo)")
    a = ap.parse_args(argv)
    t0 = time.time()
    sc = run_scan(a.repo, a.since)
    rows = collect(sc, a.repo)
    emails = author_emails(a.repo)
    head = subprocess.run(["git", "-C", a.repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    text = render(rows, sc, emails, head, time.time() - t0)
    out = a.out or os.path.join(a.repo, DEFAULT_OUT)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    live = sum(1 for r in rows if r["cls"] == "LIVE?")
    print(f"history_scan: {sc.commits} commits, {len(rows)} distinct hits ({live} look live) -> {out}")
    return 1 if live else 0


if __name__ == "__main__":
    sys.exit(main())
