"""Memory Timeline data (dp-strategy, Data Port Infinity 2026-12-14): how Olympus's knowledge changed over time, as dated records.

    python tools/dp/timeline_build.py          -> tools/web_public/renaissance/dp/data/timeline.json
    python tools/dp/timeline_build.py --check  exit 1 when stale (a new commit on a key file makes it stale: ship rebuilds it)

Events (each one a real record with its date and where it comes from):
  state      git: every commit that changed STATE.md (what Olympus knew was updated)
  strategy   git: commits that changed live_model.json / live_model_lit.json / STRATEGY.md (the live strategy's record)
  rules      git: commits that changed research/lit/mffu_rules.json, docs/ACCOUNT_RULES.md (MFFU rules) or CLAUDE.md (owner's brief)
  landing    git: commits whose subject says a branch landed (releases)
  decision   tools/web_public/business/decisions.json: a Decide card added, and answered (its answered date)
  research   vault/ZEUS Brain/Research/*.md: each write-up with its date and verdict
  money      research/business/expenses*.csv + payouts.csv: purchases (confirmed / draft) and payouts received
  lesson     docs/omega/INCIDENT_HISTORY.md rows (what happened, the fix) + each vault lesson note's first commit date
  trading    vault/ZEUS Brain/Weeks/*.md: each week's net $ per bot (Zlarior / ATLAS), live or backtest as the note says
The page answers "what Olympus knew on date X" = every record dated <= X. Records naming the hidden bot, or that look like an
account id, are dropped whole. Deterministic for a given git HEAD: asof = the newest event date (no clock).
"""
from __future__ import annotations

import csv
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.dp import common  # noqa: E402

NAME = "timeline"
VAULT = ROOT / "vault" / "ZEUS Brain"
F_DEC = ROOT / "tools" / "web_public" / "business" / "decisions.json"
F_INC = ROOT / "docs" / "omega" / "INCIDENT_HISTORY.md"
BIZ = ROOT / "research" / "business"
GIT_PATHS = [  # (kind, label, paths): first kind wins for a commit that touched several groups
    ("strategy", "Live strategy record", ["live_model.json", "live_model_lit.json", "STRATEGY.md"]),
    ("rules", "Rules", ["research/lit/mffu_rules.json", "docs/ACCOUNT_RULES.md", "CLAUDE.md"]),
    ("money", "Money records", ["research/business"]),
    ("decision", "Decide cards", ["tools/web_public/business/decisions.json"]),
    ("state", "STATE.md", ["STATE.md"]),
]
KINDS = [
    {"id": "state", "title": "State updates", "sub": "STATE.md: what Olympus knew, rewritten"},
    {"id": "landing", "title": "Landings", "sub": "branches landed on the main line"},
    {"id": "strategy", "title": "Strategy", "sub": "the live strategy's own files"},
    {"id": "rules", "title": "Rules", "sub": "MFFU rules and the owner's brief"},
    {"id": "research", "title": "Research", "sub": "write-ups with their verdicts"},
    {"id": "decision", "title": "Decisions", "sub": "Decide cards asked and answered"},
    {"id": "lesson", "title": "Lessons", "sub": "incidents and the fix that followed"},
    {"id": "money", "title": "Money", "sub": "purchases and payouts recorded"},
    {"id": "trading", "title": "Trading weeks", "sub": "net $ a week per bot (live or backtest)"},
]
DATE = re.compile(r"(20\d\d-\d\d-\d\d)")
PRIVATE = re.compile(r"\.\.\.\s?\d{3,}|\b\d{6,}\b|@[A-Za-z0-9_-]+\.[a-z]{2,}")   # account-like numbers, emails: the record is dropped
BOTS = {"zlarior": "Zlarior", "lit": "Zlarior", "atlas": "ATLAS"}


def rel(p: pathlib.Path) -> str:
    return p.relative_to(ROOT).as_posix()


def git(*args) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def clip(s, n=170) -> str:
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


MECH = re.compile(r"^(vault: rebuilt|site data: rebuilt)", re.I)   # the ship's own rebuild commits: not knowledge (and no self-churn)


def git_events() -> list:
    """one event per commit on a key file (+ the landings), dated by the author date (its own calendar day)."""
    seen: dict = {}
    for kind, label, paths in GIT_PATHS:
        out = git("log", "--format=%H%x1f%aI%x1f%s", "--", *paths)
        for ln in out.splitlines():
            parts = ln.split("\x1f")
            if len(parts) != 3 or parts[0] in seen or MECH.match(parts[2]):
                continue
            seen[parts[0]] = {"t": parts[1][:10], "k": kind, "s": clip(parts[2]), "r": parts[0][:9], "f": label}
    out = git("log", "-E", "-i", "--grep=\\blanded\\b|\\blanding\\b", "--format=%H%x1f%aI%x1f%s")
    for ln in out.splitlines():
        parts = ln.split("\x1f")
        if len(parts) != 3 or MECH.match(parts[2]):
            continue
        if parts[0] in seen:
            seen[parts[0]]["l"] = 1                  # also a landing
            continue
        seen[parts[0]] = {"t": parts[1][:10], "k": "landing", "s": clip(parts[2]), "r": parts[0][:9], "f": "git"}
    return list(seen.values())


def front(p: pathlib.Path) -> tuple:
    """(frontmatter dict of simple 'key: value' + tags list, body)"""
    try:
        t = p.read_text(encoding="utf-8")
    except OSError:
        return {}, ""
    m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
    if not m:
        return {}, t
    fm, tags, key = {}, [], None
    for ln in m.group(1).splitlines():
        if re.match(r"\s+-\s+", ln) and key:
            v = re.sub(r"^\s+-\s+", "", ln).strip().strip('"')
            (tags if key == "tags" else fm.setdefault(key + "_list", [])).append(v)
            continue
        mm = re.match(r"(\w+):\s*(.*)", ln)
        if mm:
            key = mm.group(1)
            if mm.group(2):
                fm[key] = mm.group(2).strip().strip('"')
    fm["tags"] = tags
    return fm, m.group(2)


def research_events() -> list:
    out = []
    for p in sorted((VAULT / "Research").glob("*.md")):
        fm, body = front(p)
        day = (DATE.search(fm.get("date") or "") or [None])[0] if DATE.search(fm.get("date") or "") else None
        if not day:
            continue
        verdict = next((t.split("/", 1)[1] for t in fm.get("tags", []) if t.startswith("verdict/")), None)
        family = next((t.split("/", 1)[1] for t in fm.get("tags", []) if t.startswith("family/")), None)
        title = (fm.get("aliases_list") or [None])[0] or (re.search(r"^# (.+)$", body, re.M) or [None, p.stem])[1]
        out.append({"t": day, "k": "research", "s": clip(title), "v": verdict, "fam": family, "r": fm.get("source") or rel(p),
                    "d": clip(fm.get("status"), 220)})
    return out


def decision_events() -> list:
    out = []
    try:
        d = json.loads(F_DEC.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return out
    for i in d.get("items") or []:
        if not isinstance(i, dict) or not i.get("id"):
            continue
        q = clip(i.get("question"), 150)
        a = DATE.search(str(i.get("added") or ""))
        if a:
            out.append({"t": a.group(1), "k": "decision", "s": f"Asked: {q}", "r": i["id"], "st": "asked"})
        b = DATE.search(str(i.get("answered") or ""))
        if b:
            out.append({"t": b.group(1), "k": "decision", "s": f"Answered {str(i.get('status') or '').upper()}: {q}", "r": i["id"], "st": str(i.get("status") or "")})
    return out


def decision_states() -> list:
    """for the point-in-time view: when each card was asked and answered, and its status now"""
    try:
        d = json.loads(F_DEC.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for i in d.get("items") or []:
        if isinstance(i, dict) and i.get("id"):
            a, b = DATE.search(str(i.get("added") or "")), DATE.search(str(i.get("answered") or ""))
            out.append({"id": i["id"], "q": clip(i.get("question"), 110), "added": a.group(1) if a else None,
                        "answered": b.group(1) if b else None, "status": str(i.get("status") or "open")})
    return out


def money_events() -> list:
    out, seen = [], set()
    for f, kind in ((BIZ / "expenses.csv", "confirmed"), (BIZ / "expenses_draft.csv", None), (BIZ / "payouts.csv", "payout")):
        try:
            with f.open(encoding="utf-8", newline="") as fh:
                for r in csv.DictReader(fh):
                    day = (r.get("date") or "").strip()
                    if not DATE.fullmatch(day):
                        continue
                    if kind == "payout":
                        usd = r.get("received_usd")
                        out.append({"t": day, "k": "money", "s": f"Payout received: ${float(usd):,.2f}" if usd else "Payout requested", "r": rel(f), "st": "payout"})
                        continue
                    st = kind or (r.get("status") or "").strip().lower()
                    key = (day, (r.get("account") or "").strip())
                    if key in seen or st == "confirmed" and kind is None:
                        continue
                    seen.add(key)
                    desc = (r.get("description") or "").strip()
                    if re.search(r"rapid\s*eod\s*50k\s*#\s*3", desc, re.I):
                        continue
                    usd = r.get("amount_usd")
                    lab = "Purchase" if st == "confirmed" else "Purchase (draft: owner to confirm)"
                    out.append({"t": day, "k": "money", "s": clip(f"{lab}: {desc}" + (f", ${float(usd):,.2f}" if usd else "")), "r": rel(f),
                                "st": "confirmed" if st == "confirmed" else "draft", "usd": float(usd) if usd else None})
        except (OSError, ValueError):
            continue
    return out


def lesson_events() -> list:
    out = []
    try:
        lines = F_INC.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    for ln in lines:
        m = re.match(r"\|\s*(20\d\d-\d\d-\d\d)\s*\|(.+)\|\s*$", ln)
        if not m:
            continue
        cells = [c.strip() for c in m.group(2).split("|")]
        if len(cells) < 3:
            continue
        what, impact, fix = cells[0], cells[1], cells[2]
        out.append({"t": m.group(1), "k": "lesson", "s": clip(re.sub(r"`", "", what), 160), "d": clip(f"Impact: {impact}. Fix: {fix}", 260).replace("`", ""),
                    "r": rel(F_INC), "st": "incident"})
    for p in sorted((VAULT / "Lessons").glob("Lesson *.md")):
        first = git("log", "--diff-filter=A", "--format=%aI", "--", rel(p)).split()
        if not first:
            continue
        fm, body = front(p)
        title = (re.search(r"^# (.+)$", body, re.M) or [None, p.stem])[1]
        out.append({"t": first[-1][:10], "k": "lesson", "s": clip(f"Lesson note: {title.replace('Lesson: ', '')}"), "r": rel(p), "st": "lesson"})
    return out


def trading_events() -> list:
    out = []
    for p in sorted((VAULT / "Weeks").glob("Week *.md")):
        fm, body = front(p)
        start = fm.get("start")
        if not start or not DATE.fullmatch(start):
            continue
        rows = []
        for ln in body.splitlines():
            m = re.match(r"\|\s*\[\[([^\]|]+)(?:\|[^\]]*)?\]\]\s*\|\s*(\w+)\s*\|\s*(\d+)\s*\|\s*([\d.]+)%\s*\|\s*([\d.]+|—|-)\s*\|\s*([-+−]?\$[\d,.-]+)", ln)
            if not m:
                continue
            bot = BOTS.get(re.sub(r"\s*\(.*", "", m.group(1)).strip().lower())
            if not bot:
                continue                                     # only the public bots' rows; anything else is never read
            net = float(m.group(6).replace("$", "").replace(",", "").replace("−", "-").replace("+", ""))
            rows.append({"bot": bot, "src": m.group(2).lower(), "n": int(m.group(3)), "won": float(m.group(4)), "usd": round(net, 2)})
        if not rows:
            continue
        s = " · ".join(f"{r['bot']} {r['src']}: {r['n']} trade{'s' if r['n'] != 1 else ''}, {'+' if r['usd'] >= 0 else '-'}${abs(r['usd']):,.0f}" for r in rows)
        out.append({"t": start, "k": "trading", "s": f"{fm.get('week')}: {s}", "r": rel(p), "rows": rows})
    return out


def build() -> dict:
    ev = git_events() + research_events() + decision_events() + money_events() + lesson_events() + trading_events()
    ev = [e for e in ev if e.get("t") and DATE.fullmatch(e["t"]) and not PRIVATE.search(json.dumps(e, ensure_ascii=False))]
    ev = common.clean(ev)
    ev.sort(key=lambda e: (e["t"], e["k"], e["s"]))
    counts = {}
    for e in ev:
        counts[e["k"]] = counts.get(e["k"], 0) + 1
    return {"v": 1, "kind": "dp-timeline", "asof": ev[-1]["t"] if ev else None, "first": ev[0]["t"] if ev else None,
            "src": ["git log (STATE.md, live_model*.json, STRATEGY.md, mffu_rules.json, ACCOUNT_RULES.md, CLAUDE.md, research/business, "
                    "business/decisions.json, 'landed' commits)", "vault/ZEUS Brain/Research", "vault/ZEUS Brain/Weeks", "vault/ZEUS Brain/Lessons",
                    rel(F_DEC), rel(F_INC), "research/business/*.csv"],
            "rule": "Every event is a dated record from a real file or commit. 'What Olympus knew on X' = the records dated on or before X. "
                    "Trading weeks are net $ per bot as the vault note says (live or backtest); never a single fill.",
            "kinds": KINDS, "counts": counts, "decisions": decision_states(), "events": ev}


if __name__ == "__main__":
    sys.exit(common.main(NAME, build))
