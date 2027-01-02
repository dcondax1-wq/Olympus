"""The words part of every Obsidian tool, in one small file with no other parts (it also goes to the Mac with the core, core/NEEDS.txt):
scrub() and strict() black out keys, passwords, card and account numbers; fname, link, oneline, linkify make names and [[links]].
obsidian_brain, obsidian_claude, obsidian_chat and core/journal.py all use these, so there is one scrub, not four."""
from __future__ import annotations

import re

_SCRUB = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{16,}|xox[abp]-[A-Za-z0-9-]{10,}|nfp_[A-Za-z0-9]{20,}|gsk_[A-Za-z0-9]{20,})\b"), "[key]"),
    (re.compile(r"(?i)\b(token|api[_ -]?key|password|secret)\s*[:=]\s*(?![\[(])\S{6,}"), r"\1: [hidden]"),
    (re.compile(r"\b(?:MFFU|APEX|TPT|FTMO|TOPSTEP|LL|PA|FF|MFF)[A-Z]*-?\d{5,}\b"), "[account]"),
    (re.compile(r"\b[a-z0-9-]{1,63}\.[a-z0-9-]{3,40}\.ts\.net\b"), "[tailnet]"),
    (re.compile(r"(?<![\d.])100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}(?![\d.])"), "[tailscale-ip]"),
    (re.compile(r"(?i)\b([A-Z]:[\\/]+(?:Users|Documents and Settings)[\\/]+)(?!YOU\b|you\b|<you>|USER\b|user\b|Public\b)[^\\/\s\"'<>|]{1,64}"), r"\1<you>"),
    (re.compile(r"/home/(?!user\b)[a-z][a-z0-9_-]{1,31}(?=/)"), "/home/<you>"),
    (re.compile(r"\b\d{10,}\b"), "[number]"),
]


def scrub(text: str) -> str:
    s = str(text or "")
    for rx, rep in _SCRUB:
        s = rx.sub(rep, s)
    return s


# strict(): what people SAY and paste (chats, the journal), where a card number has spaces and a password has no "="
_STRICT = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"), "[key]"),
    (re.compile(r"\b(?:AIza[\w-]{30,}|AQ\.[\w-]{20,}|AKIA\w{16}|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+|[sr]k_(?:live|test)_\w{10,}|whsec_\w{10,}|GOCSPX-[\w-]{10,}|vc[pk]_\w{16,}|ntn_\w{20,}|tskey-[\w-]{12,}|ya29\.[\w-]{20,}|npm_\w{20,}|hf_\w{20,}|sbp_\w{20,}|\d{8,10}:AA[\w-]{30,})"), "[key]"),
    (re.compile(r"https://(?:hooks\.slack\.com/services|discord(?:app)?\.com/api/webhooks)/\S+"), "[key]"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[\w.+/=-]{16,}"), r"\1 [hidden]"),
    (re.compile(r"(?i)\b(pass(?:word|code|phrase)|pin(?: code)?|token|secret|(?:api|access|secret|private)[ _-]?key)((?: for [\w. ]{1,30}?)?\s*(?:\bis\b|\bwas\b|=|:)\s*[\"'`]?)(?!\[|(?:a|an|the|not|in|on|now|ok|okay|wrong|right|set|saved|gone|only|needed|missing|typed|kept|still|there|here|from|for|to|at|by|never|always|required|correct|invalid|expired|what|why|where|how|it|that|this|and|or|no|yes)\b)[^\s\"'`,;]{4,}"), r"\1\2[hidden]"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"), "[account]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[number]"),
    (re.compile(r"(?i)\b((?:account|acct|routing|iban|card|ssn|social security)(?: (?:number|no\.?|id|#))?\s*(?:is|:|#|=)?\s*#?)\d[\d -]{4,}\d\b"), r"\1[number]"),
]
_CARD = re.compile(r"(?<![\d.])\d(?:[ -]?\d){12,18}(?![\d.])")


def _card(m) -> str:
    """a real card number ends in a check digit (Luhn); other long numbers are left for the rules below"""
    n = [int(x) for x in re.sub(r"\D", "", m[0])][::-1]
    return "[card]" if (sum(n[::2]) + sum(sum(divmod(x * 2, 10)) for x in n[1::2])) % 10 == 0 else m[0]


def strict(text: str) -> str:
    s = _CARD.sub(_card, str(text or ""))
    for rx, rep in _STRICT:
        s = rx.sub(rep, s)
    return scrub(s)


def fname(s: str, n: int = 90) -> str:
    """A note name Obsidian accepts as a file AND a [[link]] (no \\ / : * ? " < > | # ^ [ ])."""
    s = re.sub(r'[\\/:*?"<>|#^\[\]]', "-", str(s or "")).replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip(" .-")[:n].strip() or "note"


def link(name: str, label: str | None = None) -> str:
    label = (label or "").replace("|", "-").replace("[", "(").replace("]", ")").strip()
    return f"[[{name}|{label}]]" if label and label != name else f"[[{name}]]"


def oneline(s: str, n: int = 300) -> str:
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + " ..."


# words people use for a ZEUS Brain note -> its title (linked only when that note exists)
ALIAS = [("Kalshi Lab", "ZEUS Kalshi Lab"), ("Deep Field", "ZEUS Deep Field"), ("Data hubs", "ZEUS Data hubs"), ("order flow", "ZEUS Order flow"), ("JARVIS", "ZEUS JARVIS"),
         ("Kalshi", "ZEUS Kalshi"), ("Zlarior", "Zlarior (LIT)"), ("LIT", "Zlarior (LIT)"), ("ATLAS", "ATLAS"), ("agency", "ZEUS Business"), ("lessons", "ZEUS Lessons"),
         ("findings", "ZEUS Findings"), ("decisions", "ZEUS Decisions")]


def linkify(text: str, names: dict, quotes: bool = True) -> str:
    """Link the notes a text names: exact titles, the words of ALIAS and dates that have a Day note; each note once, nothing twice.
    quotes=False: words between "..." (his own words) stay as he said them."""
    if not quotes:
        return "".join(x if i % 2 else linkify(x, names) for i, x in enumerate(re.split(r'("[^"]*")', text)))
    pairs = {w.lower(): t for w, t in ALIAS if t in names}
    for t in names:                                        # not a one-word file name in small letters ("atlas"): that is an everyday word
        if len(t) >= 5 and t != t.lower() or re.search(r"[\d -]", t):
            pairs.setdefault(t.lower(), t)
    done = set(re.findall(r"\[\[([^\]|#\\]+)", text))
    low = text.lower()
    keys = sorted((k for k in pairs if k in low), key=len, reverse=True)
    if keys:
        rx = re.compile(r"(\[\[.*?\]\]|`[^`]*`|\[[^\]]*\]\([^)]*\)|https?://\S+)|(?<![\w/.-])(" + "|".join(re.escape(k) for k in keys) + r")(?![\w/-]|\.\w)", re.I)

        def sub(m):
            if m.group(1):
                return m.group(1)
            t = pairs[m.group(2).lower()]
            if t in done:
                return m.group(2)
            done.add(t)
            return link(t, m.group(2))
        text = rx.sub(sub, text)

    def day(m):
        t = f"Day {m.group(2)}" if m.group(2) else ""
        if m.group(1) or t not in names or t in done:
            return m.group(0)
        done.add(t)
        return link(t, m.group(2))
    return re.sub(r"(\[\[.*?\]\]|`[^`]*`|\[[^\]]*\]\([^)]*\)|https?://\S+)|(?<![\w-])(20\d\d-\d\d-\d\d)(?![\w-])", day, text)
