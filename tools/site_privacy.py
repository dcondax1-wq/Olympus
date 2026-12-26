#!/usr/bin/env python3
"""SITE PRIVACY (team Q2 "privacy and security audit", 2026-11-14): the ONE place that says what may never be in the PUBLIC site
(tools/build_web_dashboard.py -> the folder / zip the owner puts on Netlify, tools/pc_publish.py) or in the PUBLIC ntfy status topic
(tools/pc_report.lite). docs/PRIVACY.md is the plain-words table. Stdlib only; nothing here raises into a build or a report.

  scan(site)            every finding in a built site folder: card numbers (Luhn), bank / card account numbers, emails, phone numbers,
                        street addresses, an age / birthday, the owner's own name / email / broker account names (canaries), API keys and
                        tokens, the private ntfy alert topic, broker account ids, personal folders (C:\\Users\\<name>), tailnet names,
                        private files (household, day, inbox, health, cards, agency, calendars, keys) by name or by content.
                        -> [Finding]; a value is never printed whole (masked()).
  hide_owner_money(doc) his savings, job income and what he saves for leave the Goals money card (unless he switched them on).
  scrub(site)           the build's last step (and pc_publish's, after it adds kalshi.json): broker account ids keep only their last
                        4 digits ("MFFUEVBLDR...6789"), a personal folder becomes <you>, an email j***@domain, a card number ...1111,
                        an age ("before I turn NN") goes, a commit author ("who" next to a "sha") is dropped, a private file that should never be there is removed. Data
                        files only (.json .md .txt .csv; never code or a licence); JSON stays valid; a file without a hit is untouched.
  public_status(obj)    the same masking for the dict posted to the PUBLIC ntfy status topic, plus no PC name / login / broker fields.
  canaries(state)       the values only this PC knows (git authors, the heartbeat's broker account names, the ntfy alert topic),
                        collected at run time: nothing private is written in this file.

  python tools/site_privacy.py --scan <site> [--state state.json]    the findings (masked); exit 1 when there is one
  python tools/site_privacy.py --scrub <site> [--state state.json]   scrub in place, print what changed
Test: python -X utf8 -m tests.test_public_build_privacy
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------------------------------------ files that are private
# names written only on the PC's private side: money_out/household.json + agency.json (tools/money_import.py, agency/billing),
# data/day/day.json + inbox.json (tools/calendar_sync.py, engine/day_inbox.py), <home>\.olympus\ (ntfy.json, netlify.json,
# publish.json, calendars.json, money\ledger.json, balances.json, oikos_ledger.json), data/agency/ (business, invoices, clients /
# crm / leads), the gitignored PC files (alerts with keys, tv.json, autostart.json, live_state.json, push*.json, memory.db)
PRIVATE_NAMES = {"household.json", "agency.json", "day.json", "inbox.json", "calendars.json", "ntfy.json", "netlify.json", "publish.json",
                 "balances.json", "money_ledger.json", "oikos_ledger.json", "networth.json", "net_worth.json", "business.json",
                 "invoices.json", "clients.json", "crm.json", "leads.json", "tv.json", "tv_device.json", "autostart.json", "live_state.json",
                 "push.json", "push_pc_key.json", "push_sent.json", "memory.db", "goals_money.json", "money_rules.json", "fleet.json",
                 "health.json", "cards.json", "card_tracker.json", "heartbeat_last.json", "heartbeat.json", ".env",
                 "me.json",                                    # the Me hub (tools/me_hub.py -> data/me/, 2026-11-15: its name was missing)
                 "status_sign.json",                           # the PC's status-topic signing key (tools/status_sign.py, day-security 2026-11-20)
                 "alerts.json",                                # the alert bus keys: Telegram token + chat id, Discord webhook (day-security3)
                 "caller.json", "linetype.json", "dnc.txt"}    # the AI caller's keys / looked-up numbers / do-not-call list (caller review 2026-11-20)
DATA_EXT = (".json", ".jsonl", ".csv", ".txt", ".md")
PRIVATE_PREFIXES = ("household", "health_", "cards_", "card_tracker", "bank_", "statement_")      # data files only
PRIVATE_SUFFIXES = (".ics", ".ofx", ".qfx", ".qbo", ".pem", ".key", ".p12", ".pfx", ".env", ".jsonl", ".db", ".sqlite", ".kdbx")
# "kind" markers of the private writers (money_import, calendar_sync, day_inbox, agency/billing; the health / cards inbox of team ME1)
PRIVATE_KINDS = {"olympus-household", "olympus-money-ledger", "olympus-day", "olympus-inbox", "olympus-health", "olympus-cards",
                 "olympus-card-tracker", "olympus-agency", "olympus-agency-summary", "agency-summary", "olympus-calendars",
                 # the Me hub's own files (tools/me_hub.py, me_cards.py, me_home.py, me_health.py; 2026-11-15: these kinds were missing)
                 "olympus-me", "olympus-me-cards", "olympus-home", "olympus-health-history",
                 "le-status-sign"}                                # tools/status_sign.py key file (day-security 2026-11-20)
# whole lead lists (thousands of businesses with phone, street and our own score / pitch per row): the phone page needs leads/leads.json
# for them, and that file is already withheld by name, so on the public site they were 17 files nobody reads (q-privacy 2026-12-26)
LEAD_KINDS = {"web_leads_town", "redesign-list"}
SECRET_KEYS = {"telegram_token", "telegram_chat", "discord_webhook", "vapid_private", "private_key", "netlify_token", "api_key", "apikey",
               "api_secret", "client_secret", "password", "passwd", "kalshi_key", "kalshi_key_id", "kalshi_private_key", "tradovate_password",
               "access_token", "refresh_token", "auth_token", "webhook_key", "push_subs"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".glb", ".bin", ".mp3", ".ogg", ".wav", ".mp4", ".webm", ".woff", ".woff2",
              ".ttf", ".otf", ".wasm", ".gz", ".zip", ".hdr", ".exr", ".ktx2", ".basis", ".pdf", ".avif", ".m4a", ".flac"}
TEXT_SCRUB_EXT = {".json", ".md", ".txt", ".csv", ".webmanifest"}      # what scrub() may rewrite: data, never code (.js .html .css .py)

# ------------------------------------------------------------------------------------------------ detectors
CARD_RX = re.compile(r"(?<![\w.$/#=@+-])([2-6]\d{3}(?:[ -]?\d{4}){2}[ -]?\d{1,7}|3[47]\d{2}[ -]?\d{6}[ -]?\d{5})(?![\w])")
LONGNUM_RX = re.compile(r"(?<![\w.])\d{8,17}(?![\w.])")
ACCT_WORD_RX = re.compile(r"(account|acct|a/c|routing|aba|iban|checking|savings|member|card)\s*(no\.?|number|num|#|nr)?\s*[:#=]?\s*[\"']?\s*$")
EMAIL_RX = re.compile(r"([A-Za-z0-9][A-Za-z0-9._%+-]{0,63})@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24})(?![\w-])")
PHONE_RX = re.compile(r"(?<![\w.:/-])(?:\+?1[ .-])?(?:\(([2-9]\d{2})\)\s?|([2-9]\d{2})[ .-])([2-9]\d{2})[ .-](\d{4})(?![\w.:-])")
STREET_RX = re.compile(r"\b(\d{1,6})\s+(?:[NSEW]\.?\s+)?((?:[A-Z][a-z]+\s+){1,3})(Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|"
                       r"Court|Ct|Terrace|Ter|Circle|Cir|Parkway|Pkwy|Highway|Hwy|Place|Pl|Way)\b\.?(?:,?\s+(?:Apt|Suite|Ste|Unit|#)\s*\w+)?")
ZIP_HINT_RX = re.compile(r"\b[A-Z]{2},?\s+\d{5}\b")
STATE_ZIP_RX = re.compile(r"\b(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|"
                          r"OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC),?\s+(\d{5})(?:-\d{4})?\b")
TOKEN_RX = [  # (name, a literal every match contains (cheap pre-check), pattern): a match is a secret in any file
    ("private key", "PRIVATE KEY", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----")),
    ("AWS key", "IA", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", "_", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b")),
    ("Slack token", "xox", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Stripe secret", "_live_", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b")),
    ("OpenAI / Anthropic key", "sk-", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}\b")),
    ("Google API key", "AIza", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Telegram bot token", ":AA", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}\b")),
    ("Discord webhook", "/api/webhooks/", re.compile(r"discord(?:app)?\.com/api/webhooks/\d+/[\w-]{20,}")),
    ("Netlify token", "nfp_", re.compile(r"\bnfp_[A-Za-z0-9]{30,}\b")),
    ("ntfy access token", "tk_", re.compile(r"\btk_[a-z0-9]{29}\b")),
    ("JWT", "eyJ", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{16,}")),
    ("push subscription", "https://", re.compile(r"https://(?:fcm\.googleapis\.com/fcm/send|updates\.push\.services\.mozilla\.com/wpush|"
                                                 r"web\.push\.apple\.com|[a-z0-9-]+\.notify\.windows\.com/w)/[A-Za-z0-9_:%-]{20,}")),
]
KEY_WORDS = ("password", "passwd", "secret", "api_key", "apikey", "api-key", "api_secret", "access_token", "accesstoken", "auth_token",
             "authtoken", "refresh_token", "private_key", "privatekey", "vapid_private", "telegram_token", "webhook_key", "netlify_token",
             "kalshi_key", "kalshi-key")
KEY_ASSIGN_RX = re.compile(r"(?i)[\"']?\b(?:password|passwd|secret|client_secret|api[_-]?key|api[_-]?secret|access[_-]?token|auth[_-]?token|"
                           r"refresh[_-]?token|private[_-]?key|vapid_private|telegram_token|webhook_key|netlify_token|kalshi[_-]?key(?:_id)?)\b[\"']?"
                           r"\s*[:=]\s*[\"']([A-Za-z0-9+/=_.~-]{16,})[\"']")
NTFY_WORDS = ("amber anchor apple arrow aspen atlas autumn badger bamboo banjo basil beacon birch bison blaze breeze brook cactus camel canyon cedar "
              "cobalt comet coral cotton crane crystal dahlia delta desert dolphin dove eagle ember falcon fern fjord flint forest fox galaxy garnet "
              "glacier granite harbor hazel heron hickory honey indigo iris island ivory jade jasmine juniper kayak kestrel lagoon lantern lemon lily "
              "lotus lynx maple marble meadow mesa meteor mint moose nectar nova oak ocean olive onyx orchid otter panda pearl pepper pine planet "
              "plum polar poppy prairie quartz rain raven reef ridge river robin ruby saffron sage salmon sapphire sequoia shadow sierra silver "
              "sparrow spruce storm summit sunset swan thunder tiger topaz tulip tundra velvet violet walnut willow winter wolf zephyr").split()
# tools/pc_report.make_topic's private alert topic: nq-<word>-<word>-<word>-<4 digits> (the docstring's own example is allowed)
NTFY_TOPIC_RX = re.compile(r"\bnq-(?:%s)-(?:%s)-(?:%s)-\d{4}\b" % (("|".join(NTFY_WORDS),) * 3))
NTFY_EXAMPLES = {"nq-amber-falcon-river-7291"}
# broker / prop-firm account ids: capital letters glued to a long number. A firm prefix (MFFU's MFFUEV..., Apex, Lucid, Topstep,
# Tradeify, TPT, FundedNext, Bulenox, ...) with 6+ digits, or any 4+ letters with 8+ digits. scrub() keeps the last 4 digits.
ACCT_ID_RX = re.compile(r"\b([A-Z]{2,16}-?)(\d{6,14})\b")
FIRMS = ("MFFU", "MYFF", "APEX", "PAAPEX", "LUCID", "LFT", "TOPSTEP", "TSX", "TRADEIFY", "TDY", "TPT", "FNXT", "FUNDEDNEXT", "BLN", "BULENOX",
         "EFF", "ELITE", "TICKTICK", "LEELOO", "TAKEPROFIT", "DTA", "FTMO", "TDV", "TRADOVATE", "RITHMIC", "NINJA", "NT8", "SIMACC")
# 2026-11-18 (team night-priv): the same ids written in lower case ("mffuevbldr..."), or with letters + digits before the number
# ("MFFUEVBLD25K..."), slipped past ACCT_ID_RX. A firm prefix only (any case for MFFU), so Kalshi tickers and shas stay out.
FIRM_ID_RX = re.compile(r"(?<![A-Za-z0-9])((?i:MFFU)[A-Za-z0-9]*?-?|(?:%s)[A-Z0-9]*?-?)(\d{6,14})(?![A-Za-z0-9])" % "|".join(FIRMS))
USER_PATH_RX = re.compile(r"\b([A-Za-z]:(?:\\\\|\\|/)(?:[Uu]sers|Documents and Settings)(?:\\\\|\\|/))([^\\/\r\n\t\"'<>|:*?%$]{1,64}?)(?=\\|/)|"
                          r"(?<![\w.])(/Users/|/home/)([A-Za-z0-9._-]{1,64})(?=/)")
GENERIC_USERS = {"<you>", "you", "your", "yourname", "your_name", "your name", "user", "username", "<user>", "<username>", "name", "<name>",
                 "me", "public", "default", "default user", "all users", "runner", "runneradmin", "ubuntu", "root", "user1", "admin", "owner",
                 "example", "x", "...", "\u2026", "%username%", "$env:username", "${user}", "$user", "<me>", "pc", "bot", "trader", "dev",
                 "node", "app", "claude", "<your name>", "<windows user>", "<you>\\", "you\\"}
TAILNET_RX = re.compile(r"\b([a-z0-9-]{1,63})\.([a-z0-9-]{3,40})\.ts\.net\b")
SAFE_TAILNETS = {"tailnet", "your-tailnet", "example", "tailxxxx", "tail1234", "tailnet-name", "yourtailnet", "my-tailnet"}
TAILSCALE_IP_RX = re.compile(r"(?<![\d.])100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}(?![\d.])")
SAFE_TAILSCALE_IPS = {"100.100.100.100"}                         # Tailscale's own MagicDNS resolver address, not a device
SAFE_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", "example", "test", "localhost", "invalid", "email.com", "domain.com",
                      "yourdomain.com", "company.com", "users.noreply.github.com")
SAFE_PHONE_EXCHANGES = {"555"}                                   # 555-01xx: the fiction numbers
# an age / birthday ("a car before I turn NN (<date>)" gives the birthday away): never public
AGE_RX = re.compile(r"(?i)\b(?:before|by the time|until|when|after) I (?:turn|am|'m) \d{1,2}\b|\bI(?:'ll| will)? turn \d{1,2}\b|"
                    r"\bmy (?:date of )?birth(?:day|date)? is\b|\bdate\s+of\s+birth\b|\bborn (?:on|in) (?:\d|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)")
MASK = "\u2026"


# the same said about him by somebody else: "before he turns NN (<date>)", "he is NN and building", "an NN-year-old running NQ bots", "at age NN" of
# insurance. 12-26: a doc held his age beside an exact date, and JARVIS's own prompt and the Bridge's job texts carried his age on the live site.
OWNER_AGE_RX = re.compile(r"(?i)\b(?:he|owner|i) turns? (?:1[6-9]|2\d|30)\b|\b(?:he is|he's|i am|i'm|owner is) (?:1[6-9]|2\d)(?=,? (?:and|a|an|years?|now|so)\b)|"
                          r"\ban? (?:1[6-9]|2\d)[- ]year[- ]old\b|insurance[^\n]{0,40}\bage[- ](?:1[6-9]|2\d)\b|\bage[- ](?:1[6-9]|2\d) insurance\b")


def luhn(digits: str) -> bool:
    d = [int(c) for c in digits if c.isdigit()]
    if not 13 <= len(d) <= 19:
        return False
    s = 0
    for i, n in enumerate(reversed(d)):
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        s += n
    return s % 10 == 0


def acct_kind(letters: str, digits: str) -> str | None:
    """'broker account' | 'account id' | None for one ACCT_ID_RX match"""
    w = letters.rstrip("-")
    if w.startswith(FIRMS):
        return "broker account"
    if len(w) >= 4 and len(digits) >= 8:
        return "account id"
    return None


def acct_matches(text: str):
    """every broker / account id in a text: [(start, end, prefix, digits, kind)], ACCT_ID_RX and FIRM_ID_RX merged (no overlaps)"""
    out, spans = [], []
    for rx in (ACCT_ID_RX, FIRM_ID_RX):
        for m in rx.finditer(text):
            k = "broker account" if rx is FIRM_ID_RX else acct_kind(m.group(1), m.group(2))
            if k and not any(a < m.end() and m.start() < b for a, b in spans):
                spans.append((m.start(), m.end()))
                out.append((m.start(), m.end(), m.group(1), m.group(2), k))
    return sorted(out)


def masked(v) -> str:
    """what a report may print: the first 2 characters, the last 2 and the length"""
    s = str(v)
    if len(s) <= 4:
        return "*" * len(s)
    return s[:2] + "*" * min(12, len(s) - 4) + s[-2:] + f" ({len(s)} chars)"


class Finding(dict):
    """{"kind", "file", "where" (char offset), "value" (masked), "why"}"""

    def __str__(self):
        return f"{self['kind']:>17}  {self['file']}  @{self['where']}  {self['value']}  {self.get('why', '')}".rstrip()


def _add(out, kind, rel, pos, value, why=""):
    v = f"<{len(str(value))} chars>" if kind == "canary" else masked(value)      # a canary (the owner's name / email ...): not one letter
    out.append(Finding(kind=kind, file=rel, where=pos, value=v, why=why))


def _user_ok(user: str) -> bool:
    u = user.strip().lower()
    return u in GENERIC_USERS or u.startswith(("<", "%", "$", "{", "[")) or not u


def scan_text(text: str, rel: str, canaries=(), binary: bool = False) -> list:
    """Every finding in one file's text. canaries: [(label, value)] that must never appear (case-insensitive)."""
    out: list = []
    low = text.lower()
    for label, val in canaries:
        v = str(val or "").strip().lower()
        if len(v) < 4:
            continue
        i = low.find(v)
        if i >= 0:
            _add(out, "canary", rel, i, val, label)
        elif " " in v:                                     # a full name written with a dot / underscore / dash for the space
            first = v.split()[0]
            if first in low:
                m = re.search(r"[\s._-]+".join(re.escape(p) for p in v.split()), text, re.I)
                if m:
                    _add(out, "canary", rel, m.start(), m.group(0), label + " (other spelling)")
    for name, lit, rx in TOKEN_RX:
        if lit in text:
            for m in rx.finditer(text):
                _add(out, "token", rel, m.start(), m.group(0), name)
    if any(w in low for w in KEY_WORDS):
        for m in KEY_ASSIGN_RX.finditer(text):
            _add(out, "token", rel, m.start(), m.group(1), "a key / password assignment")
    if "@" in text:
        for m in EMAIL_RX.finditer(text):
            if m.start() and (text[m.start() - 1].isalnum() or text[m.start() - 1] in "._%+-"):
                continue
            dom = m.group(2).lower()
            if dom.endswith(SAFE_EMAIL_DOMAINS) or re.search(r"\.(png|jpe?g|webp|svg|gif|js|mjs|css|json|woff2?)$", dom) or re.match(r"^\d+x$", dom.split(".")[0]):
                continue
            if binary and len(m.group(0)) <= 9 and dom.rsplit(".", 1)[1] not in ("com", "net", "org", "edu", "gov", "io", "me", "co", "us", "uk"):
                continue                                # compressed video bytes that look like x@yy.Zz (12-26: 8 random characters in an mp4)
            _add(out, "email", rel, m.start(), m.group(0))
    if "nq-" in text:
        for m in NTFY_TOPIC_RX.finditer(text):
            if m.group(0) not in NTFY_EXAMPLES:
                _add(out, "ntfy topic", rel, m.start(), m.group(0), "the private alert topic shape")
    if binary:                                          # images, fonts, audio: the identity and secret checks above only
        return out
    for m in CARD_RX.finditer(text):
        digits = re.sub(r"\D", "", m.group(1))
        if luhn(digits) and len(set(digits)) > 1:
            _add(out, "card number", rel, m.start(), digits, "passes Luhn")
    for m in LONGNUM_RX.finditer(text):
        before = low[max(0, m.start() - 40):m.start()]
        w = ACCT_WORD_RX.search(before)
        if w and len(set(m.group(0))) > 2:
            _add(out, "account number", rel, m.start(), m.group(0), w.group(1))
    for m in PHONE_RX.finditer(text):
        if m.group(3) not in SAFE_PHONE_EXCHANGES:
            _add(out, "phone", rel, m.start(), m.group(0))
    for m in STREET_RX.finditer(text):
        _add(out, "street address", rel, m.start(), m.group(0))
    if " turn " in low or "birth" in low or "born " in low or " am " in low or "'m " in low:
        for m in AGE_RX.finditer(text):
            _add(out, "age / birthday", rel, m.start(), m.group(0), "with a date it gives the birthday away")
    for m in OWNER_AGE_RX.finditer(text):
        _add(out, "age / birthday", rel, m.start(), m.group(0), "his age")
    if ZIP_HINT_RX.search(text):
        for m in STATE_ZIP_RX.finditer(text):
            _add(out, "state + ZIP", rel, m.start(), m.group(0))
    for a, b, _p, _d, k in acct_matches(text):
        _add(out, k, rel, a, text[a:b])
    if "sers" in text or "/home/" in text or "Documents and Settings" in text:
        for m in USER_PATH_RX.finditer(text):
            if not _user_ok(m.group(2) or m.group(4) or ""):
                _add(out, "user folder", rel, m.start(), m.group(0), "a personal folder name")
    if ".ts.net" in text:
        for m in TAILNET_RX.finditer(text):
            if m.group(2).lower() not in SAFE_TAILNETS and not m.group(2).startswith(("your", "<")):
                _add(out, "tailnet name", rel, m.start(), m.group(0))
    if "100." in text:
        for m in TAILSCALE_IP_RX.finditer(text):
            if m.group(0) not in SAFE_TAILSCALE_IPS:
                _add(out, "tailscale IP", rel, m.start(), m.group(0))
    return out


def _private_json(doc) -> str | None:
    if isinstance(doc, dict):
        k = str(doc.get("kind") or "")
        if k in PRIVATE_KINDS:
            return f"kind {k}"
        if k in LEAD_KINDS:
            return "a whole lead list"
        if doc.get("private") is True:
            return "marked private"
        bad = sorted(x for x in doc if str(x).lower() in SECRET_KEYS and doc.get(x))
        if bad:
            return "holds " + ", ".join(bad)
        tg, dc = doc.get("telegram"), doc.get("discord")      # engine/alert_bus's alerts.json shape (day-security3 2026-11-21)
        if (isinstance(tg, dict) and (tg.get("token") or tg.get("chat_id"))) or (isinstance(dc, dict) and dc.get("webhook")):
            return "holds alert keys (telegram / discord)"
    return None


# public files whose NAME is also a private file's name: (exact site path -> the keys its content must have). Without this the build took
# them out in silence and the page stood empty (deepfield's papers on the live site, the heartbeat hub of 12-26; q-privacy).
PUBLIC_NAMESAKES = {"deepfield/data/inbox.json": {"tested", "sources", "items"},                 # research papers, not his inbox
                    "nq/hubs/heartbeat.json": {"asof_et", "source", "qs", "ratio"}}              # numbers from data/*.csv, not the PC's heartbeat


def _namesake_ok(rel: str, raw: bytes | None) -> bool:
    need = PUBLIC_NAMESAKES.get(str(rel).replace("\\", "/"))
    if not need or raw is None:
        return False
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    return isinstance(doc, dict) and need <= set(doc) and _private_json(doc) is None and not acct_matches(raw.decode("utf-8"))


def private_file(rel: str, raw: bytes | None = None) -> str | None:
    """why this site file must not be public (its name, or its JSON content), else None"""
    name = os.path.basename(rel).lower()
    if _namesake_ok(rel, raw):
        return None
    if name in PRIVATE_NAMES or name.endswith(PRIVATE_SUFFIXES) or name.startswith(".env") or \
            (name.endswith(DATA_EXT) and name.startswith(PRIVATE_PREFIXES)):
        return "a private file name"
    if raw is not None and name.endswith(".json") and len(raw) < 20_000_000 and any(h in raw for h in JSON_HINTS):
        try:
            return _private_json(json.loads(raw.decode("utf-8")))
        except (ValueError, UnicodeDecodeError):
            return None
    return None


JSON_HINTS = (b'"kind"', b'"private"', b'"telegram"', b'"discord"') + tuple(b'"%s"' % k.encode() for k in sorted(SECRET_KEYS))


def _strings(raw: bytes, n: int = 8) -> str:
    return "\n".join(m.decode("ascii", "replace") for m in re.findall(rb"[\x20-\x7e]{%d,}" % n, raw))


def iter_files(site: str):
    for dp, dn, fn in os.walk(site):
        dn.sort()
        for n in sorted(fn):
            p = os.path.join(dp, n)
            yield p, os.path.relpath(p, site).replace(os.sep, "/")


def scan(site: str, canaries=(), allow=None) -> list:
    """Every finding in the built site. allow(finding) -> True drops a reviewed, harmless match (the test passes its short list)."""
    out: list = []
    for p, rel in iter_files(site):
        try:
            with open(p, "rb") as fh:
                raw = fh.read()
        except OSError:
            continue
        found = []
        why = private_file(rel, raw)
        if why:
            found.append(Finding(kind="private file", file=rel, where=0, value=os.path.basename(rel), why=why))
        if os.path.splitext(rel)[1].lower() in BINARY_EXT:
            found += scan_text(_strings(raw), rel, canaries, binary=True)
        else:
            found += scan_text(raw.decode("utf-8", "replace"), rel, canaries)
        out.extend(f for f in found if not (allow and allow(f)))
    return out


# ------------------------------------------------------------------------------------------------ canaries: what only this PC knows
BOT_IDENTITY = re.compile(r"(?i)(noreply|no-reply|anthropic\.com|github\.com|users\.noreply|actions@|bot@|\[bot\]|^claude$|^github$|"
                          r"^github actions$|^kalshi-to-jarvis$|liquidity-engine\.local|^research$|^r@x$)")
# ("research" / "r@x" above: a helper's throwaway test-commit identity on a research branch, not a person; h8-privacy 2026-12-02)


def _git(*args) -> str:
    try:
        r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else ""
    except Exception:  # noqa: BLE001  (no git on the PC's zip copy: no git canaries)
        return ""


WEBMAIL_RX = re.compile(r"(?i)@(?:gmail|googlemail|yahoo|ymail|outlook|hotmail|icloud|aol|protonmail|proton|live|msn)\.(?:com|me|co\.uk)$")


def owner_idents() -> list:
    """[(label, value)] the owner's own name(s) and webmail address(es) from EVERY ref, not only this branch. A cloud clone is shallow:
    its branch holds bot commits only, so canaries() came back empty there and the name check of a cloud publish checked nothing
    (q-privacy 2026-12-26). Only an author who commits with a personal webmail address counts, so a bot's name is never masked."""
    out = set()
    for line in set(_git("log", "--all", "--format=%an%x1f%ae%n%cn%x1f%ce").splitlines()):
        name, _, mail = (x.strip() for x in line.partition("\x1f"))
        if WEBMAIL_RX.search(mail) and not BOT_IDENTITY.search(mail):
            out.add(("a git author email", mail))
            if " " in name and not BOT_IDENTITY.search(name):
                out.add(("a git author name", name))
    return sorted(out)


def _public_handles() -> set:
    """user names that are part of the site's own public addresses (<name>.github.io, github.com/<name>/): not canaries"""
    names = set()
    for p, _rel in iter_files(os.path.join(ROOT, "tools", "web_public")):
        if p.endswith((".js", ".html", ".json")) and os.path.getsize(p) < 3_000_000:
            try:
                s = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if "github" in s:
                names.update(x.lower() for x in re.findall(r"([A-Za-z0-9-]{3,39})\.github\.io", s))
                names.update(x.lower() for x in re.findall(r"github\.com/([A-Za-z0-9-]{3,39})/", s))
    return names


def _walk_strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _walk_strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk_strings(v)
    elif isinstance(o, str):
        yield o


def state_canaries(state_path: str | None) -> list:
    """the broker account ids in a cloud / PC state.json or heartbeat file: their full form never goes public"""
    out, seen = [], set()
    try:
        with open(state_path, encoding="utf-8") as fh:
            st = json.load(fh)
    except Exception:  # noqa: BLE001
        return out
    for s in _walk_strings(st):
        for m in ACCT_ID_RX.finditer(s):
            if acct_kind(m.group(1), m.group(2)) and m.group(0) not in seen:
                seen.add(m.group(0))
                out.append(("a broker account of the state", m.group(0)))
    return out


def canaries(state_path: str | None = None, env=None, git: bool = True, handles: bool = True) -> list:
    """[(label, value)]: the owner's git names + emails (not the bots', not the site's public GitHub user name), the state's and this
    PC's heartbeat broker account ids, the private ntfy alert topic. Never printed. (This PC's user name is caught in its only public
    form, a folder C:\\Users\\<name>\\, by the folder detector: a bare first name would match the Greek names of the Cities.)"""
    env = os.environ if env is None else env
    out = []
    if git:
        handles = _public_handles() if handles else set()
        for line in sorted(set(_git("log", "--format=%an%x1f%ae%x1f%cn%x1f%ce").splitlines())):
            for i, v in enumerate(line.split("\x1f")):
                v = v.strip()
                if not v or BOT_IDENTITY.search(v):
                    continue
                if i % 2:
                    if "@" in v and len(v) >= 6:   # a placeholder like "x" is no email (it matched every file with an x)
                        out.append(("a git author email", v))
                elif " " in v or (handles and v.lower() not in handles and len(v) >= 5):
                    out.append(("a git author name", v))
        out.extend(owner_idents())
    home = env.get("OLYMPUS_HOME") or os.path.join(env.get("USERPROFILE") or os.path.expanduser("~"), ".olympus")
    try:
        with open(os.path.join(home, "ntfy.json"), encoding="utf-8") as fh:
            t = str((json.load(fh) or {}).get("topic") or "").strip()
        if len(t) >= 8:
            out.append(("the private ntfy alert topic", t))
    except Exception:  # noqa: BLE001
        pass
    for rel in ("logs/heartbeat_last.json", "logs/pc_hb/heartbeat.json"):
        out.extend(state_canaries(os.path.join(ROOT, *rel.split("/"))))
    if state_path:
        out.extend(state_canaries(state_path))
    uniq, seen = [], set()
    for label, v in out:
        if v.lower() not in seen:
            seen.add(v.lower())
            uniq.append((label, v))
    return uniq


# ------------------------------------------------------------------------------------------------ scrub (the build's last step)
def mask_account(s: str) -> str:
    """'MFFUEVBLDR123456789' -> 'MFFUEVBLDR…6789': the firm part and the last 4 digits, the way a bank shows a card"""
    hits = acct_matches(s)
    for a, b, pre, digits, _k in reversed(hits):
        s = s[:a] + pre + MASK + digits[-4:] + s[b:]
    return s


def mask_net(s: str) -> str:
    """a Tailscale address (100.64-127.x.x) -> '100.x.x.x', a tailnet name -> '<pc>.<tailnet>.ts.net': they map the owner's devices"""
    if "100." in s:
        s = TAILSCALE_IP_RX.sub(lambda m: m.group(0) if m.group(0) in SAFE_TAILSCALE_IPS else "100.x.x.x", s)
    if ".ts.net" in s:
        s = TAILNET_RX.sub(lambda m: m.group(0) if (m.group(2).lower() in SAFE_TAILNETS or m.group(2).startswith(("your", "<")))
                           else "<pc>.<tailnet>.ts.net", s)
    return s


def mask_secrets(s: str) -> str:
    """an API key / token (TOKEN_RX) -> '<key>', the private ntfy alert topic shape -> '<private topic>'"""
    for _name, lit, rx in TOKEN_RX:
        if lit in s:
            s = rx.sub("<key>", s)
    if "nq-" in s:
        s = NTFY_TOPIC_RX.sub(lambda m: m.group(0) if m.group(0) in NTFY_EXAMPLES else "<private topic>", s)
    return s


def mask_paths(s: str) -> str:
    def rep(m):
        if m.group(1):
            return m.group(0) if _user_ok(m.group(2)) else m.group(1) + "<you>"
        return m.group(0) if _user_ok(m.group(4)) else m.group(3) + "<you>"
    return USER_PATH_RX.sub(rep, s)


def mask_emails(s: str) -> str:
    """'jane.doe@gmail.com' -> 'j***@gmail.com' (placeholder domains such as example.com stay)"""
    if "@" not in s:
        return s

    def rep(m):
        if m.start() and (s[m.start() - 1].isalnum() or s[m.start() - 1] in "._%+-"):
            return m.group(0)
        return m.group(0) if m.group(2).lower().endswith(SAFE_EMAIL_DOMAINS) else m.group(1)[0] + "***@" + m.group(2)
    return EMAIL_RX.sub(rep, s)


def mask_cards(s: str) -> str:
    """a card number (Luhn) in a text -> '…1111'"""
    def rep(m):
        digits = re.sub(r"\D", "", m.group(1))
        return (MASK + digits[-4:]) if luhn(digits) and len(set(digits)) > 1 else m.group(0)
    return CARD_RX.sub(rep, s)


def mask_age(s: str) -> str:
    """'a red car before I turn NN (Jan 5, 2031)' -> 'a red car (Jan 5, 2031)': the goal stays, the age goes"""
    return re.sub(r"\s*(?:" + AGE_RX.pattern[4:] + ")", "", s, flags=re.I) if AGE_RX.search(s) else s


def clean_string(s: str, extra=()) -> str:
    """the generic masks first (a broker id keeps its last 4 digits, an email its first letter, no age), then any other canary"""
    out = mask_age(mask_cards(mask_emails(mask_paths(mask_account(mask_secrets(mask_net(s)))))))
    for v in extra:
        if v and len(v) >= 4 and v.lower() in out.lower():
            out = re.sub(re.escape(v), "<private>", out, flags=re.I)
    return out


def clean_obj(o, extra=()):
    """a JSON value with every string cleaned; a commit author ("who" next to a "sha") and secret-named keys dropped"""
    if isinstance(o, dict):
        d = {}
        for k, v in o.items():
            lk = str(k).lower()
            if lk in SECRET_KEYS and v:
                continue
            if lk in ("who", "author", "author_email", "committer") and "sha" in o:
                continue
            if lk in ("email", "author_email", "login", "user_login") and isinstance(v, str) and "@" in v:
                continue
            d[k] = clean_obj(v, extra)
        return d
    if isinstance(o, list):
        return [clean_obj(v, extra) for v in o]
    if isinstance(o, str):
        return clean_string(o, extra)
    return o


WHO_RX = re.compile(r'"(?:who|author|author_email|committer|email|login|user_login)"\s*:')


def _hits(text: str) -> int:
    n = len(acct_matches(text))
    if "100." in text:
        n += sum(1 for m in TAILSCALE_IP_RX.finditer(text) if m.group(0) not in SAFE_TAILSCALE_IPS)
    if ".ts.net" in text:
        n += len(TAILNET_RX.findall(text))
    n += sum(len(rx.findall(text)) for _n, lit, rx in TOKEN_RX if lit in text)
    if "nq-" in text:
        n += sum(1 for m in NTFY_TOPIC_RX.finditer(text) if m.group(0) not in NTFY_EXAMPLES)
    if "sers" in text or "/home/" in text:
        n += sum(1 for m in USER_PATH_RX.finditer(text) if not _user_ok(m.group(2) or m.group(4) or ""))
    if "@" in text:
        n += sum(1 for m in EMAIL_RX.finditer(text) if not m.group(2).lower().endswith(SAFE_EMAIL_DOMAINS))
    n += sum(1 for m in CARD_RX.finditer(text) if luhn(re.sub(r"\D", "", m.group(1))))
    n += len(AGE_RX.findall(text))
    return n + len(WHO_RX.findall(text))


LICENSE_RX = re.compile(r"(?i)(^|/)(OFL|LICEN[CS]E|NOTICE|COPYING|AUTHORS)[^/]*$")


STATUS_DROP = ("host", "hostname", "user", "login", "email", "account_name", "broker", "broker_account", "broker_line", "lit_account")


_STATUS_CAN: dict = {}


def status_canaries(ttl: float = 3600.0) -> tuple:
    """the cheap canaries for every public status / board post (cached an hour): the owner's full git name(s) and email(s), the private
    ntfy alert topic, this PC's heartbeat broker ids. A free-text line (an owner note, a log line in the Brain glance) can carry them."""
    import time as _t
    now = _t.time()
    if _STATUS_CAN.get("t", 0) + ttl > now:
        return _STATUS_CAN["v"]
    try:
        v = tuple(x for _lb, x in canaries(None, git=True, handles=False) if x and len(x) >= 4)
    except Exception:  # noqa: BLE001
        v = ()
    _STATUS_CAN.update(t=now, v=v)
    return v


def public_status(obj, extra=None, labels=None):
    """the dict tools/pc_report.py posts to the PUBLIC ntfy status topic: no PC name, no login, no broker account id, no folder,
    no tailnet address, no key, no canary (extra=None: status_canaries(); pass () for none)"""
    if extra is None:
        extra = status_canaries()
    def drop(o):
        if isinstance(o, dict):
            return {k: drop(v) for k, v in o.items() if str(k).lower() not in STATUS_DROP}
        if isinstance(o, list):
            return [drop(v) for v in o]
        return o
    return no_last4(clean_obj(drop(hide_owner_money(obj)), extra), labels)


# no last-4 on the PUBLIC post (lead 2026-12-03, QA: "ATLAS MFFUSFBLDR…dddd", "routing to MFFUEVBLDR…dddd", at.a[].l4 "dddd" were public).
# clean_obj masks an id to PREFIX…dddd; here that becomes the account's public label, taken from the post's own rows ({"l4", "nm"}:
# "Zlarior 50K", "ATLAS funded 25K", "Rapid 25K" ...), "an MFFU account" when none says. Every "l4" / "last4" field goes: readers match
# accounts by their "id" (mffu50k_eval, atlas, b25k_2, rapid ...). The private alerts (Telegram / the private topic) keep last-4.
L4_KEYS = {"l4", "last4", "a4"}
L4_RX = re.compile(r'"(?:l4|last4|a4)"\s*:|(?:[A-Za-z][A-Za-z0-9]{2,20}-|[A-Za-z][A-Za-z0-9]{4,20})(?:\u2026|\.\.\.|\u00b7\u00b7)\s?\d{4}\b')
MASKED_ID_RX = re.compile(r"\b((?:[A-Za-z][A-Za-z0-9]{2,20}-|[A-Za-z][A-Za-z0-9]{4,20}))?(?:\u2026|\.\.\.|\u00b7\u00b7)\s?(\d{4})\b")   # a bare "…2026" is a cut sentence + a year:
# only an id prefix (MFFUEVBLDR…dddd) or a run the post itself names as an account's l4 is an account


def _labels(o, out=None) -> dict:
    out = {} if out is None else out
    if isinstance(o, dict):
        l4 = str(o.get("l4") or o.get("last4") or "")
        nm = o.get("nm") or o.get("label") or o.get("name")
        if re.fullmatch(r"\d{4}", l4) and isinstance(nm, str) and nm.strip() and not re.search(r"\d{4}", nm):
            out.setdefault(l4, nm.strip())
        for v in o.values():
            _labels(v, out)
    elif isinstance(o, list):
        for v in o:
            _labels(v, out)
    return out


def no_last4(obj, labels=None):
    """the public post without any account last-4: masked ids -> public labels, l4 fields dropped. Never raises."""
    try:
        lab = _labels(obj) if labels is None else dict(labels)

        def txt(s):
            if not isinstance(s, str) or not MASKED_ID_RX.search(s):
                return s
            s = MASKED_ID_RX.sub(lambda m: lab.get(m.group(2), "an MFFU account") if (m.group(1) or m.group(2) in lab) else m.group(0), s)
            return re.sub(r"\b(\w+) \1\b", r"\1", s)          # "ATLAS ATLAS funded 25K" -> "ATLAS funded 25K"

        def go(o):
            if isinstance(o, dict):
                return {k: go(v) for k, v in o.items() if str(k).lower() not in L4_KEYS}
            if isinstance(o, list):
                return [go(v) for v in o]
            return txt(o)
        return go(obj)
    except Exception:  # noqa: BLE001
        return obj


_SCRUB_CACHE_MAX = 20000


def _scrub_cache_path():
    """LE_SCRUB_CACHE = a file path, or 0 (off). Default: logs/site_privacy_cache.json (gitignored, this checkout only)."""
    v = os.environ.get("LE_SCRUB_CACHE")
    if v == "0":
        return None
    return v or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "site_privacy_cache.json")


# hidden bots (fix-blitzpublic 2026-12-03, QA audit: BLITZ was on the public site): a published JSON file that names a bot the
# owner's switch hides (dashboard_view.json "hidden_bots", engine/hidden_bots) goes out without it (keys, items and free text).
# agency/ holds business leads (a shop may be called "... Blitz"): not a bot, never touched.
HIDDEN_SKIP = ("agency/",)
HIDDEN_EXT = {".json", ".webmanifest"}


def _hidden_bots() -> tuple:
    try:
        from engine import hidden_bots as HB
        return tuple(HB.hidden())
    except Exception:  # noqa: BLE001
        return ("blitz",)


def hide_bots_doc(rel: str, doc, hide=None):
    """doc without the hidden bots (engine/hidden_bots.scrub_public); doc itself when nothing is hidden or rel is skipped."""
    hide = _hidden_bots() if hide is None else tuple(hide)
    if not hide or str(rel).startswith(HIDDEN_SKIP):
        return doc
    try:
        from engine import hidden_bots as HB
        return _relink(doc, HB.scrub_public(_drop_hidden_rows(doc, hide, HB), hide))
    except Exception:  # noqa: BLE001
        return doc


def _relink(old, new):
    """The brain page's graph (cities/brain-data.json: "n" = nodes numbered by "i", "e" = links [from, to] by position). A hidden node that
    left moved every later one, so links joined the wrong nodes or none and the 3D page stopped (live until 12-26). Renumber both."""
    def graph(o):
        return (isinstance(o, dict) and isinstance(o.get("n"), list) and isinstance(o.get("e"), list) and o["n"]
                and all(isinstance(x, dict) and isinstance(x.get("i"), int) for x in o["n"])
                and all(isinstance(x, list) and len(x) >= 2 and all(isinstance(y, int) for y in x[:2]) for x in o["e"]))
    if not (graph(old) and graph(new)) or len(old["n"]) == len(new["n"]):
        return new
    at = {x["i"]: k for k, x in enumerate(new["n"])}
    fam, was = new.get("fam"), old.get("fam")                              # the hidden bot's own family left the list as well: "f" follows its name
    if isinstance(fam, list) and isinstance(was, list) and len(fam) < len(was):
        to = {k: fam.index(v) for k, v in enumerate(was) if v in fam}
        last = len(fam) - 1                                                # a node of the family that left which names no bot: the last one (Ops)
        new = {**new, "n": [{**x, "f": to.get(x.get("f"), last)} for x in new["n"]]}
    return {**new, "n": [{**x, "i": k} for k, x in enumerate(new["n"])],
            "e": [[at[x[0]], at[x[1]], *x[2:]] for x in new["e"] if x[0] in at and x[1] in at]}


def _drop_hidden_rows(doc, hide, HB):
    """Tables of positional rows (a list of same-length lists, like the archive's runs [id, title, family, ...] or the
    Knowledge Graph's nodes): a row that names a hidden bot goes WHOLE. scrub_public alone drops just the string that names
    it, so every later field of that row moves one place left (2026-12-14: the archive showed 'filters' as a BLITZ test's
    title, the graph did not load). Other lists are left to scrub_public."""
    def is_table(o) -> bool:
        if len(o) < 2 or not all(isinstance(x, list) for x in o):
            return False
        n = max(((sum(1 for y in o if len(y) == len(x)), len(x)) for x in o))[1]
        return n >= 3 and sum(1 for x in o if len(x) == n) * 2 > len(o)

    def go(o):
        if isinstance(o, dict):
            return {k: go(v) for k, v in o.items()}
        if isinstance(o, list):
            if is_table(o):
                return [go(r) for r in o if not any(isinstance(v, str) for v in r) or len(HB.scrub_public(r, hide)) == len(r)]
            return [go(x) for x in o]
        return o
    return go(doc)


def _is_money_card(o) -> bool:
    """the Goals page's money card (engine/money_goal.build): the only shape with a stack, goals and the owner's settings together"""
    return isinstance(o, dict) and isinstance(o.get("goals"), list) and isinstance(o.get("settings"), dict) and "month_goal" in o["settings"]


def hide_owner_money(o):
    """The owner's own money (savings, job income, what he saves for) out of every money card, unless he switched "show on the phone" on
    himself (settings.publish true AND figures he entered). Prop payouts and the account plan stay: they are the bots' numbers.
    12-26: a cloud build has no block from the PC, so engine/money_goal filled the card from its built-in defaults with "hidden": false
    and home.json + data.json carried his figures while his switch said no."""
    if isinstance(o, list):
        return [hide_owner_money(x) for x in o]
    if not isinstance(o, dict):
        return o
    if not _is_money_card(o):
        return {k: hide_owner_money(v) for k, v in o.items()}
    if o["settings"].get("publish") is True and o.get("inputs_t"):
        return o
    d = {k: v for k, v in o.items() if k not in ("settings", "savings", "saved", "saved_day", "lines")}
    d.update(title="Road to $10K", hidden=True, has_inputs=False, saved=None, saved_day=None, savings=[], lines=[], settings={})
    if isinstance(d.get("honest"), list):
        d["honest"] = [x for x in d["honest"] if "savings" not in str(x).lower()]
    goals = []
    for g in o["goals"]:
        if not (isinstance(g, dict) and g.get("kind") == "month"):
            continue                                                       # the things he saves for: price, date and progress are his own
        prop = g.get("prop") if isinstance(g.get("prop"), (int, float)) else 0
        goal = g.get("goal") if isinstance(g.get("goal"), (int, float)) and g.get("goal") else 0
        frac = round(max(0.0, prop) / goal, 4) if goal else 0.0
        g = {k: v for k, v in g.items() if k != "plan"}
        g.update(jobs=None, kalshi=None, total=prop, frac=frac, entered=False, hidden=True, scale=max(goal, prop),
                 parts=[{"k": "jobs", "label": "Jobs", "usd": None, "frac": 0.0}, {"k": "kalshi", "label": "Kalshi", "usd": None, "frac": 0.0},
                        {"k": "prop", "label": "Prop payouts", "usd": prop, "frac": frac}],
                 sentence=f"Prop payouts this month: ${prop:,.0f}. Your own money stays on your PC.")
        goals.append(g)
    d["goals"] = goals
    if isinstance(d.get("this_month"), dict):
        d["this_month"] = {**d["this_month"], "jobs": None, "kalshi": None, "total": goals[0]["total"] if goals else 0, "frac": goals[0]["frac"] if goals else 0.0}
    return d


def _scrub_key(vals) -> str:
    """what a 'clean' verdict depends on besides the file's own bytes: this module's code and the canary values"""
    import hashlib
    h = hashlib.sha256()
    try:
        with open(os.path.abspath(__file__), "rb") as fh:
            h.update(fh.read())
    except OSError:
        h.update(b"?")
    for v in vals:
        h.update(b"\0" + str(v).encode("utf-8", "replace"))
    h.update(("\0hidden:" + ",".join(_hidden_bots())).encode("utf-8"))
    return h.hexdigest()


def scrub(site: str, extra=(), log=None, only=None) -> dict:
    """Mask / drop the private bits in a built site, in place. extra: more values to replace (canaries()); only: these site paths
    instead of every file. Never raises. -> {"files": rewritten, "removed": [...], "masked": n, "errors": [...], "cached": n}
    Speed (day-quality 2026-11-20: the scrub was 45 of the build's 77 s, every 15 min on the PC): a file found CLEAN (not private,
    no hit) is remembered by sha256(path + bytes) under a key of this module's own code + the canary values; the next build skips
    exactly those bytes. Any change to the file, the canaries or this code = scanned again. Only 'clean' is cached, never a change."""
    import hashlib
    rep = {"files": 0, "removed": [], "masked": 0, "errors": [], "cached": 0}
    vals = tuple(v for _label, v in extra) if extra and isinstance(next(iter(extra)), (tuple, list)) else tuple(extra or ())
    vals = tuple(v for v in vals if v and len(str(v)) >= 4)
    files = list(iter_files(site)) if only is None else [(os.path.join(site, *r.split("/")), r) for r in only
                                                          if os.path.isfile(os.path.join(site, *r.split("/")))]
    cpath, key, seen, clean_now = _scrub_cache_path(), _scrub_key(vals), set(), []
    hide = _hidden_bots()
    try:
        from engine import hidden_bots as HB
        _HB_RX = HB._word_rx(hide) if hide else None
    except Exception:  # noqa: BLE001
        _HB_RX = None
    if cpath:
        try:
            with open(cpath, encoding="utf-8") as fh:
                c = json.load(fh)
            if c.get("key") == key:
                seen = set(c.get("clean") or [])
        except (OSError, ValueError, AttributeError):
            seen = set()
    for p, rel in files:
        try:
            with open(p, "rb") as fh:
                raw = fh.read()
            fp = hashlib.sha256(rel.encode("utf-8") + b"\0" + raw).hexdigest()[:32] if cpath else ""
            if fp and fp in seen:
                rep["cached"] += 1
                clean_now.append(fp)
                continue
            why = private_file(rel, raw)
            if why:
                os.remove(p)
                rep["removed"].append(f"{rel} ({why})")
                continue
            ext = os.path.splitext(rel)[1].lower()
            if ext not in TEXT_SCRUB_EXT or LICENSE_RX.search(rel):
                if fp:
                    clean_now.append(fp)
                continue
            text = raw.decode("utf-8")
            low = text.lower()
            n = _hits(text) + sum(low.count(str(v).lower()) for v in vals)
            hb = bool(hide) and ext in HIDDEN_EXT and not rel.startswith(HIDDEN_SKIP) and _HB_RX is not None and bool(_HB_RX.search(text))
            l4h = ext == ".json" and not rel.startswith(HIDDEN_SKIP) and bool(L4_RX.search(text))   # no account last-4 on the public site
            mon = ext == ".json" and '"month_goal"' in text                         # his savings and income stay off the public site
            hb = hb or l4h or mon
            if not n and not hb:
                if fp:
                    clean_now.append(fp)
                continue
            if ext in HIDDEN_EXT and (ext == ".json" or hb):
                try:
                    doc = json.loads(text)
                except ValueError:
                    continue
                new_doc = clean_obj(doc, vals) if n else doc
                if hb:
                    new_doc = hide_bots_doc(rel, new_doc, hide)
                    if l4h:
                        new_doc = no_last4(new_doc)
                    if mon:
                        new_doc = hide_owner_money(new_doc)
                    n += 1
                if new_doc == doc:
                    continue
                pretty = "\n" in text.strip()
                new = json.dumps(new_doc, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (",", ":"))
            else:
                new = clean_string(text, vals)
                if new == text:
                    continue
            tmp = p + ".scrub.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(new)
            os.replace(tmp, p)
            rep["files"] += 1
            rep["masked"] += n
            rep.setdefault("changed", []).append(rel)
        except Exception as e:  # noqa: BLE001  (a file it cannot read stays as it is: the test's scan still sees it)
            rep["errors"].append(f"{rel}: {e.__class__.__name__}")
    if cpath:
        keep = list(dict.fromkeys(clean_now + ([x for x in seen if x not in set(clean_now)] if only is not None else [])))[:_SCRUB_CACHE_MAX]
        try:
            os.makedirs(os.path.dirname(cpath), exist_ok=True)
            tmp = f"{cpath}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"key": key, "clean": keep}, fh)
            os.replace(tmp, cpath)
        except OSError:
            pass
    if log:
        log(f"  privacy: {rep['files']} files masked ({rep['masked']} values" + (": " + ", ".join(rep.get("changed", [])[:6]) if rep["files"] else "")
            + (" ..." if rep["files"] > 6 else "") + f"), {len(rep['removed'])} private files removed" + (": " + ", ".join(rep["removed"][:4]) if rep["removed"] else "")
            + (f", {len(rep['errors'])} unreadable" if rep["errors"] else "") + (f", {rep['cached']} unchanged clean files skipped" if rep["cached"] else ""))
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="What may never be in the public site: scan or scrub a built site folder.")
    ap.add_argument("--scan", metavar="SITE")
    ap.add_argument("--scrub", metavar="SITE")
    ap.add_argument("--state", help="a state.json whose broker account ids are canaries too")
    a = ap.parse_args(argv)
    can = canaries(a.state) if (a.scan or a.scrub) else []
    if (a.scan or a.scrub) and not any(lb == "a git author name" for lb, _v in can):
        print("  privacy: NOTE this clone's history does not hold the owner's name, so the name check has nothing to compare with "
              "(git fetch --unshallow, or run it on a full clone)")
    if a.scrub:
        scrub(a.scrub, can, log=print)
    if a.scan:
        found = scan(a.scan, can)
        for f in found[:400]:
            print(f)
        print(f"{len(found)} findings in {a.scan}")
        return 1 if found else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
