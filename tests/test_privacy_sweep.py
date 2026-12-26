"""PRIVACY SWEEP (h8-privacy 2026-12-02, docs/PRIVACY_FINDINGS.md): a fast (seconds, git grep) gate that FAILS when any tracked file,
tests included, holds a real-looking private value. tests/test_repo_secrets.py is the slow full audit (~1 min); this one runs on every
landing.

  a. keys      no GitHub / OpenAI / Anthropic / Slack / AWS / Google / Netlify / ntfy token, Telegram bot token, JWT, Bearer token,
               Cloudflare or Pushover key, private key body - unless the value is an obvious fake (fake, test, xxxx, abcd, 0123, a
               repeated character, few distinct characters)
  b. hooks     no Discord / Slack webhook URL with its secret part, no Telegram bot URL with a token, no private ntfy alert topic name
  c. emails    no personal webmail address (gmail, yahoo, outlook, hotmail, icloud, aol, proton, live) and no address of the owner's
               handles - except the placeholders in EMAIL_OK and third-party library headers (PATH_OK)
  d. accounts  no real-looking MFFU / prop-firm account id (any case); fakes contain 0000 / 1234 / 9999 or 1-2 distinct digits
  e. names     the owner's real name (read from the git author names, never written here) in no tracked file
  f. phones    no phone number outside the public business lead lists (agency / research/web_leads) and their tests

  python -X utf8 -m tests.test_privacy_sweep
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import site_privacy as SP  # noqa: E402

RES: list = []

# ------------------------------------------------------------------------------------------------ allowlists (placeholders only)
EMAIL_OK = {"demo.owner@gmail.com", "jane.doe@gmail.com",           # a calendar fixture's name, the mask_emails docstring
            "zorblax.trader@gmail.com"}                               # test_deadman h1: the fake user the deadman mask must hide
PATH_OK = {                                                          # kind -> path prefixes where a match is not the owner's
    "email": ("tools/web_public/olympus/three-addons/",),            # a vendored library's author line
    "phone": ("tests/test_agency", "money_machines/fonts/", "research/design/icon_concepts/", "tests/fixtures/money_import/",
              "tools/web_public/jarvis/bizpack/calllist.json"),   # 12-26: a cut of the public lead list (checked in test_w26_v-private)
    # (the agency lead lists - research/web_leads, agency/, tools/web_public/agency - hold public business numbers: not scanned)
    # tests of the agency leads, glyph / icon coordinates, a fake card statement's merchant line
}
WEBMAIL = r"(?:gmail|googlemail|yahoo|ymail|outlook|hotmail|icloud|aol|protonmail|proton|live|msn)\.(?:com|me|co\.uk)"
CALL_LIST = "tools/web_public/jarvis/bizpack/calllist.json"           # the same public shops, for JARVIS: check f2 holds it to the lead lists
OWNER_HANDLES = ("demetrades2000", "dcondax1")                       # public GitHub handles: an email starting with one is the owner's

# (kind, git-grep PCRE prefilter, exact Python pattern, the group holding the value)
RULES = [
    ("GitHub token", r"gh[pousr]_[A-Za-z0-9]{30}|github_pat_", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})"), 1),
    ("OpenAI / Anthropic key", r"sk-[A-Za-z0-9_-]{24}", re.compile(r"\b(sk-(?:ant-[a-z0-9]{2,6}-|ant-|proj-)?[A-Za-z0-9_-]{24,})"), 1),
    ("Slack token", r"xox[abprs]-", re.compile(r"\b(xox[abprs]-[A-Za-z0-9-]{10,})"), 1),
    ("AWS key", r"(AKIA|ASIA)[0-9A-Z]{16}", re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b"), 1),
    ("Google API key", r"AIza[0-9A-Za-z_-]{35}", re.compile(r"\b(AIza[0-9A-Za-z_-]{35})\b"), 1),
    ("Netlify token", r"nfp_[A-Za-z0-9]{30}", re.compile(r"\b(nfp_[A-Za-z0-9]{30,})\b"), 1),
    ("ntfy access token", r"\btk_[a-z0-9]{29}\b", re.compile(r"\b(tk_[a-z0-9]{29})\b"), 1),
    ("Telegram bot token", r":AA[A-Za-z0-9_-]{30}", re.compile(r"\b(\d{8,10}:AA[A-Za-z0-9_-]{30,})\b"), 1),
    ("JWT", r"eyJ[A-Za-z0-9_-]{8,}\.eyJ", re.compile(r"\b(eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{16,})"), 1),
    ("private key", r"PRIVATE KEY-----", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----(?:\s|\\n|[\"'+])*([A-Za-z0-9+/=]{40,})"), 1),
    ("Bearer token", r"[Bb]earer\s+[A-Za-z0-9._~+/=-]{24}", re.compile(r"\b[Bb]earer\s+([A-Za-z0-9._~+/=-]{24,})"), 1),
    ("Cloudflare token", r"[Cc][Ff]_?(API_|api_)?[Tt][Oo][Kk][Ee][Nn]|[Cc]loudflare",
     re.compile(r"(?i)(?:cf|cloudflare)[_-]?(?:api[_-]?)?token[\"']?\s*[:=]\s*[\"']([A-Za-z0-9_-]{35,})[\"']"), 1),
    ("Pushover key", r"[Pp]ushover", re.compile(r"(?i)pushover\w*[\"']?\s*[:=]\s*[\"']([a-z0-9]{30})[\"']"), 1),
    ("Discord webhook", r"/api/webhooks/[0-9]", re.compile(r"discord(?:app)?\.com/api/webhooks/\d+/([\w-]{20,})"), 1),
    ("Slack webhook", r"hooks\.slack\.com/services/T", re.compile(r"hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/([A-Za-z0-9]{10,})"), 1),
    ("Telegram bot URL", r"api\.telegram\.org/bot[0-9]", re.compile(r"api\.telegram\.org/bot(\d{6,}:[A-Za-z0-9_-]{20,})"), 1),
    ("private ntfy topic", r"nq-[a-z]+-[a-z]+-[a-z]+-[0-9]{4}", SP.NTFY_TOPIC_RX, 0),
    ("email", r"@" + WEBMAIL + r"|(demetrades2000|dcondax1)[A-Za-z0-9._%+-]*@",
     re.compile(r"\b([A-Za-z0-9][A-Za-z0-9._%+-]{0,63}@(?:" + WEBMAIL + r"|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}))(?![\w-])"), 1),
    ("phone", r"[2-9][0-9][0-9][ .)-]{1,2}[2-9][0-9][0-9][ .-][0-9][0-9][0-9][0-9]", SP.PHONE_RX, 0),
]
FAKE_WORDS = ("fake", "test", "dummy", "example", "sample", "xxxx", "abcd", "0123", "1234", "9876", "redact", "placeholder", "your",
              "secret", "token", "aaaa", "zzzz", "notreal", "invalid", "demo", "hunter")


def looks_fake_key(v: str) -> bool:
    """a key in a test / doc is an obvious fake: a fake word, a run of one character, or very few distinct characters"""
    low = v.lower()
    return any(w in low for w in FAKE_WORDS) or bool(re.search(r"(.)\1{3,}", v)) or len(set(v)) <= 10 or "..." in v or "…" in v


def looks_fake_id(digits: str) -> bool:
    return "0000" in digits or "1234" in digits or "9999" in digits or len(set(digits)) <= 2


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(info)[:900]})" if info and not cond else ""), flush=True)
    return bool(cond)


def git(*a, timeout=180) -> str:
    try:
        r = subprocess.run(["git", "-C", ROOT, *a], capture_output=True, timeout=timeout)
        return r.stdout.decode("utf-8", "replace") if r.returncode in (0, 1) else ""
    except Exception:  # noqa: BLE001
        return ""


_TRACKED: dict = {}


def tracked() -> set:
    if "all" not in _TRACKED:
        _TRACKED["all"] = {f for f in git("ls-files", "-z").split("\0") if f}
        # tracked files a .gitignore rule also matches (force-added): ripgrep skips them unless named
        _TRACKED["ignored"] = sorted(f for f in git("ls-files", "-z", "-ci", "--exclude-standard").split("\0")
                                     if f and os.path.splitext(f)[1].lower() not in SP.BINARY_EXT)
    return _TRACKED["all"]


def grep(pat: str, include=(), exclude=(), fixed=False, icase=False) -> list:
    """[(path, line text)] for every tracked text line matching. ripgrep when installed (~1 s for the 1 GB tree), else git grep -P
    (slower, same answer). The pattern uses the syntax both share (no look-arounds)."""
    files = tracked()
    rg = shutil.which("rg")
    if rg:
        a = [rg, "--no-config", "--no-messages", "--hidden", "--no-heading", "--with-filename", "-n", "--null", "-g", "!.git"]
        a += (["-F"] if fixed else []) + (["-i"] if icase else [])
        for p in exclude:
            a += ["-g", "!" + p + "**"]
        paths = list(include) or (["."] + [f for f in _TRACKED["ignored"] if not f.startswith(tuple(exclude))])
        try:
            out = subprocess.run(a + ["-e", pat, "--"] + paths, cwd=ROOT, capture_output=True, timeout=300).stdout.decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            out = ""
        rows = []
        for ln in out.split("\n"):
            path, sep, rest = ln.partition("\0")
            if not sep:
                continue
            path = path.replace("\\", "/")
            path = path[2:] if path.startswith("./") else path
            if path in files:
                rows.append((path, rest.partition(":")[2]))
        return rows
    a = ["grep", "-I", "-n", "--no-color", "-z"] + (["-F"] if fixed else ["-P"]) + (["-i"] if icase else []) + ["-e", pat, "--"]
    out = git(*a, *(list(include) or ["."]), *[":(exclude)" + p for p in exclude], timeout=900)
    rows = []
    for ln in out.split("\n"):
        parts = ln.split("\0", 2)
        if len(parts) == 3:
            rows.append((parts[0], parts[2]))
    return rows


def where(kind, rel, value) -> str:
    return f"{rel}: {kind} {SP.masked(value)}"


def scan_rules() -> dict:
    """kind -> ['path: kind masked-value'] (the value itself is never printed). Two git greps: the whole tree for every rule but the
    public business lead lists, then those lists for keys / hooks only (their emails and phones are the businesses' own)."""
    found: dict = {}
    leads = ("research/web_leads/", "tools/web_public/agency/", "agency/", CALL_LIST)
    rows = grep("|".join(f"(?:{pre})" for k, pre, _rx, _g in RULES if k != "phone"), exclude=leads)
    rows += grep([pre for k, pre, _rx, _g in RULES if k == "phone"][0], exclude=leads)
    rows += grep("|".join(f"(?:{pre})" for k, pre, _rx, _g in RULES if k not in ("phone", "email")), include=leads)
    for rel, row in rows:
        for kind, pre, rx, g in RULES:
            if rel.startswith(PATH_OK.get(kind, ())) or not re.search(pre, row):
                continue
            line = row
            if kind == "private key":                                    # a PEM body is on the next lines: read the whole file
                try:
                    with open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace") as fh:
                        line = fh.read()
                except OSError:
                    continue
            for m in rx.finditer(line):
                v = m.group(g)
                if kind == "email":
                    low = v.lower()
                    if (low in EMAIL_OK or not (re.search("@" + WEBMAIL + "$", low) or low.startswith(OWNER_HANDLES))
                            or line[max(0, m.start() - 3):m.start()] == "://" or low.endswith("github.com")   # a git URL's user name
                            or low.startswith(("mailer-daemon@", "postmaster@", "noreply@", "no-reply@"))):      # system senders
                        continue
                elif kind == "phone":
                    if m.group(3) in SP.SAFE_PHONE_EXCHANGES:
                        continue
                elif kind == "private ntfy topic":
                    if v in SP.NTFY_EXAMPLES:
                        continue
                elif looks_fake_key(v):
                    continue
                found.setdefault(kind, []).append(where(kind, rel, v))
    return {k: sorted(set(v)) for k, v in found.items()}


def scan_ids() -> list:
    out = []
    firms = "|".join(f for f in SP.FIRMS if f != "MFFU")
    for rel, line in grep(r"[Mm][Ff][Ff][Uu]|(" + firms + r")[A-Z0-9-]*[0-9]{6}"):
        for a, b, _p, d, k in SP.acct_matches(line):
            if k == "broker account" and len(d) >= 7 and not looks_fake_id(d):
                out.append(where("account id", rel, line[a:b]))
    return sorted(set(out))


def owner_names() -> list:
    """the owner's real name(s): git author / committer names with a space that are not a bot (never written in this file)"""
    names = set()
    for v in git("log", "--all", "--format=%an%n%cn", timeout=120).splitlines():
        v = v.strip()
        if " " in v and not SP.BOT_IDENTITY.search(v) and len(v) >= 6:
            names.add(v)
    return sorted(names)


def scan_names(names) -> list:
    out = []
    for n in names:
        out += [f"{rel}: the owner's name" for rel, _l in grep(n, fixed=True, icase=True)]
    return sorted(set(out))


def self_test() -> bool:
    """the detectors see a real-looking value and pass the fakes / placeholders"""
    real_gh = "ghp_" + "Q7mZ2vK9pL4xR8tN1wB6yH3jF5dC0sGaE2uT"
    ok = not looks_fake_key(real_gh[4:]) and looks_fake_key("ghp_" + "x" * 36) and looks_fake_key("abcdefghijklmnopqrstuvwxyz0123456789")
    ok &= bool(RULES[0][2].search("token=" + real_gh))
    ok &= not looks_fake_id("618293570") and looks_fake_id("000007316") and looks_fake_id("123456789")
    em = [r for r in RULES if r[0] == "email"][0][2]
    ok &= bool(em.search("mail me: someone.real" + "@gmail.com")) and bool(re.search("@" + WEBMAIL + "$", "a@" + "outlook.com"))
    return ok


def main() -> int:
    if not git("ls-files", "README.md").strip() and not os.path.isdir(os.path.join(ROOT, ".git")):
        print("[SKIP] not a git checkout (the PC's code zip): this test checks the committed tree, run it in the repo")
        return 0
    check("0. the detectors flag a real-looking key / id / email and pass the obvious fakes", self_test())
    found = scan_rules()
    keys = [x for k in ("GitHub token", "OpenAI / Anthropic key", "Slack token", "AWS key", "Google API key", "Netlify token",
                        "ntfy access token", "Telegram bot token", "JWT", "private key", "Bearer token", "Cloudflare token",
                        "Pushover key") for x in found.get(k, [])]
    check("a. no real-looking API key / token / private key in any tracked file (tests hold only obvious fakes)", not keys, keys[:8])
    hooks = [x for k in ("Discord webhook", "Slack webhook", "Telegram bot URL", "private ntfy topic") for x in found.get(k, [])]
    check("b. no webhook URL with its secret, Telegram bot URL or private ntfy alert topic in any tracked file", not hooks, hooks[:8])
    check("c. no personal webmail address or owner-handle email in any tracked file (placeholders: EMAIL_OK)", not found.get("email"),
          found.get("email", [])[:8])
    ids = scan_ids()
    check("d. no real-looking MFFU / prop-firm account id in any tracked file (last 4 digits, or a fake with 0000 / 1234)", not ids, ids[:8])
    names = owner_names()
    if names:
        nm = scan_names(names)
        check(f"e. the owner's real name ({len(names)} git identity name(s)) is in no tracked file", not nm, nm[:8])
    else:
        print("[SKIP] e. no git author name with a space in this checkout's history")
    check("f. no phone number outside the public business lead lists", not found.get("phone"), found.get("phone", [])[:8])
    digits = lambda t: {re.sub(r"\D", "", m)[-10:] for m in re.findall(r"\+?1?[ -]?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}", t)}     # noqa: E731
    pub, d = set(), os.path.join(ROOT, "tools", "web_public", "agency", "leads")
    for base, _dirs, names in os.walk(d):
        for n in (x for x in names if x.endswith(".json")):
            with open(os.path.join(base, n), encoding="utf-8") as fh:
                pub |= digits(fh.read())
    with open(os.path.join(ROOT, CALL_LIST), encoding="utf-8") as fh:
        extra = {re.sub(r"\D", "", str(x.get("phone") or ""))[-10:] for x in json.load(fh)["leads"]} - {""} - pub
    check("f2. JARVIS's call list holds only shops that are on the public lead lists", not extra, f"{len(extra)} numbers of its own")
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
