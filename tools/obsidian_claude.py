"""Claude's side of the owner's PRIVATE Obsidian vault (night-1225-obsidian; owner 12-25: "Claude and Olympus should be connected with
obsidian as a whole"). ZEUS Brain/ is what Olympus knows; Claude/ is what Claude did, what is open and what the owner decided.

    python tools/obsidian_claude.py read                      a new chat starts here: Claude Home, the last 2 log days, his new notes
    python tools/obsidian_claude.py log "what was done" [--title "..."] [--next "..."] [--ask "question for him"] [--decided "his words"] [--answered "words of an open question | another"]
                                                              one entry (ET time) in Claude/Log/<day>.md, with [[links]]; Claude Home updated
    python tools/obsidian_claude.py ask "words"               search the whole vault: the best 5 notes, a few lines each
    python tools/obsidian_claude.py state                     STATE.md's 12 top entries -> Claude/State now.md
    python tools/obsidian_claude.py jobs                      what he handed to Claude through JARVIS ("have Claude ...", jarvis/jobs.js) and how it stands
    python tools/obsidian_claude.py job "<name or number>" --state working|done|asks "what came out, or the question"
                                                              the answer JARVIS reads to him: Claude/Jobs/<the same name>.md
    options: --repo-dir PATH (a checkout), --no-push (write only, tests), log also --day YYYY-MM-DD --time HH:MM (an earlier entry)

The vault = tools/obsidian_push.py's: LE_OBSIDIAN_REPO / LE_OBSIDIAN_REMOTE / LE_OBSIDIAN_DIR, else the cache clone. PRIVATE only: nothing
of this goes to the public repo or the site. It writes ONLY inside Claude/, and there only files it made itself (the MARK line in their
frontmatter): never Inbox/, never Claude/MONEY.md, never a note of the owner. Every text goes through obsidian_brain.scrub() (no keys,
emails, account ids). Every failure is soft: one line, exit 0; an entry that could not be pushed is kept beside the clone and written
by the next run.
Tests: python -X utf8 -m tests.test_obsidian_claude (area pc)
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import obsidian_brain as OB  # noqa: E402
from tools import obsidian_push as OP  # noqa: E402
from tools.obsidian_text import ALIAS, linkify  # noqa: E402,F401

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # noqa: BLE001
    ET = dt.timezone(dt.timedelta(hours=-5))

TOP = "Claude"
HOME, STATE, LOGS = "Claude Home", "State now", f"{TOP}/Log"
JOBS, ANSWERS = "Jobs for Claude", f"{TOP}/Jobs"          # his words, written by JARVIS | Claude's answers, read by JARVIS
MARK = 'made-by: "obsidian_claude"'
STATE_N, HOME_DAYS, READ_DAYS = 12, 14, 2
STOP = set("a an and are as at be by did do does for from had has have how i in is it its me my of on or our so that the their then there this to was we were what when "
           "where which who why will with you your about know".split())


# ------------------------------------------------------------------------------------------------ the vault
def now_et() -> dt.datetime:
    return dt.datetime.now(ET)


def rels(d: str, sub: str = "") -> list:
    out = []
    for p in glob.glob(os.path.join(d, sub, "**", "*.md"), recursive=True):
        rel = os.path.relpath(p, d).replace(os.sep, "/")
        if not rel.startswith((".git/", ".obsidian/", ".trash/")):
            out.append(rel)
    return sorted(out)


def titles(d: str) -> dict:
    """{title: rel} of the ZEUS Brain notes (what a log entry may link to)."""
    return {os.path.basename(r)[:-3]: r for r in rels(d, OB.SUB)}


def mine(d: str, rel: str) -> bool:
    """True when `rel` is inside Claude/ and is either new or a file this tool made."""
    rel = rel.replace("\\", "/")
    if not rel.startswith(TOP + "/") or ".." in rel.split("/") or not rel.endswith(".md"):
        return False
    p = os.path.join(d, rel)
    if not os.path.lexists(p):
        return True
    head = OB.read_text(p).split("\n---", 1)[0]
    return head.startswith("---") and MARK in head


def put(d: str, rel: str, text: str, wrote: list) -> bool:
    if not mine(d, rel):
        raise PermissionError(f"{rel} is not a note Claude made: left alone")
    OB._put(os.path.join(d, rel), OB.scrub(text.rstrip() + "\n"), wrote, d)
    return True


def front(kind: str, day: str = "") -> str:
    return "\n".join(["---", "tags:", f"  - claude/{kind}", MARK] + ([f'date: "{day}"'] if day else []) + ["---"])


def only_existing(text: str, names) -> str:
    """A [[link]] typed by hand to a note that is not there becomes plain words."""
    def sub(m):
        t = m.group(1).split("|")[0].split("#")[0].rstrip("\\").strip()
        return m.group(0) if t in names else m.group(1).split("|")[-1]
    return re.sub(r"\[\[([^\]]+)\]\]", sub, text)


# ------------------------------------------------------------------------------------------------ the log
def day_words(day: str) -> str:
    t = dt.date.fromisoformat(day)
    return f"{t:%a %b} {t.day} {t.year}"


def add_entry(d: str, e: dict, wrote: list) -> str:
    """Append one entry {day, time, what, title, next, ask, decided} to its day's log. Returns the file."""
    names, day = titles(d), e["day"]
    known = set(names) | {HOME, STATE}
    clean = lambda s, q=True: only_existing(linkify(OB.scrub(re.sub(r"[ \t]+", " ", str(s or "")).strip()), names, q), known)  # noqa: E731
    rel = f"{LOGS}/{day}.md"
    if not mine(d, rel):
        raise PermissionError(f"{rel} is not a note Claude made: left alone")
    old = OB.read_text(os.path.join(d, rel))
    if not old:
        dn = f" · {OB.link('Day ' + day, 'the day in Olympus')}" if f"Day {day}" in names else ""
        old = "\n".join([front("log", day), f"# What Claude did, {day_words(day)}", "", f"Back to {OB.link(HOME)}{dn}", ""])
    title = re.sub(r"[\[\]]", "", OB.oneline(OB.scrub(e.get("title") or ""), 90)) or OB.oneline(re.sub(r"[\[\]]", "", OB.scrub(e["what"])), 70)
    block = [f"## {e['time']} ET · {title}" + (f" ({e['who']} Claude)" if e.get("who") in ("first", "second") else ""), "", clean(e["what"])]
    for k, w in (("decided", "Owner decided"), ("answered", "Answered"), ("ask", "Open question"), ("next", "Next")):
        if e.get(k):
            block += ["", f"**{w}:** {OB.oneline(clean(e[k], k != 'decided'), 900)}"]
    text = "\n".join(block)
    if text not in old:                                    # the same entry twice (a replay) stays one entry
        put(d, rel, old.rstrip() + "\n\n" + text + "\n", wrote)
    return rel


def log_days(d: str) -> list:
    return sorted((os.path.basename(r)[:-3] for r in rels(d, LOGS) if re.match(r"^20\d\d-\d\d-\d\d\.md$", os.path.basename(r)) and mine(d, r)), reverse=True)


def lines_of(text: str, word: str) -> list:
    return re.findall(rf"^\*\*{word}:\*\* (.+)$", text, re.M)


def waiting(root: str) -> list:
    """His open steps: decisions.json "todo" (the ONE to-do list, max 5), else STATE.md 'Waiting on the owner'."""
    todo = (OB.read_json(os.path.join(root, "tools", "web_public", "business", "decisions.json"), {}) or {}).get("todo") or []
    today = now_et().strftime("%Y-%m-%d")
    todo = [t for t in todo if isinstance(t, dict) and t.get("what") and str(t.get("until") or "9999") >= today]
    if todo:
        return [OB.oneline(OB.unlink_md(f"**{t['what']}** ({t.get('by') or 'any time'}). {t.get('do') or ''}. {t.get('why') or ''}".replace("..", ".")), 400) for t in todo[:5]]
    md = OB.read_text(os.path.join(root, "STATE.md"))
    sec = OB.section(md, r"waiting on the owner")
    if not sec:
        m = re.search(r"(?im)^\W*waiting on the owner.*\n((?:\s*(?:[-*]|\d+\.) .+\n?)+)", md)
        sec = m.group(1) if m else ""
    return [OB.oneline(OB.unlink_md(re.sub(r"^\s*(?:[-*]|\d+\.) ", "", x)), 260) for x in sec.splitlines() if re.match(r"^\s*(?:[-*]|\d+\.) ", x)][:6]


def plain(s: str) -> str:
    """A line without its links and signs, small letters: how an answer finds its question."""
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", str(s or "")).lower()))


def home(d: str, root: str, wrote: list):
    names = titles(d)
    days = log_days(d)
    rows, asks, decided, closed = [], [], [], []      # days run newest first: an answer closes the questions of its own day and before
    for day in days:
        t = OB.read_text(os.path.join(d, LOGS, day + ".md"))
        ln = f"[[{LOGS}/{day}|{day_words(day)}]]"
        if len(rows) < HOME_DAYS:
            heads = re.findall(r"^## \d\d:\d\d ET · (.+)$", t, re.M)
            rows.append(f"- {ln}: " + "; ".join(heads[:12]) + (f"; and {len(heads) - 12} more" if len(heads) > 12 else ""))
        closed += [w for x in lines_of(t, "Answered") for w in map(plain, x.split(" | ")) if len(w) > 5]
        asks += [f"- {x} ({ln})" for x in lines_of(t, "Open question") if not any(w in plain(x) for w in closed)]
        decided += [f"- {x} ({ln})" for x in lines_of(t, "Owner decided")]
    items = [i for i in ((OB.read_json(os.path.join(root, "tools", "web_public", "business", "decisions.json"), {}) or {}).get("items") or []) if isinstance(i, dict)]
    card = {i: f"Decide {i}" for i in (str(x.get("id")) for x in items)}
    dl = lambda i: OB.link(card[str(i["id"])], OB.oneline(OB.unlink_md(i.get("question") or i.get("title") or i["id"]), 160)) if card.get(str(i.get("id"))) in names else OB.oneline(OB.unlink_md(i.get("question") or i.get("id")), 160)  # noqa: E731
    opn = [f"- {dl(i)}" for i in items if (i.get("status") or "open") == "open"]
    ans = [i for i in items if i.get("status") in ("yes", "no", "later")]
    ans = sorted(ans, key=lambda i: str(i.get("answered") or i.get("decided") or i.get("date") or ""), reverse=True)[:10]
    start = [f"- {OB.link('ZEUS Home')}: everything Olympus knows"] if "ZEUS Home" in names else []
    if os.path.isfile(os.path.join(d, TOP, "MONEY.md")):
        start.append("- [[Claude/MONEY|MONEY]]: what is due and what is paid (private)")
    if os.path.isfile(os.path.join(d, TOP, STATE + ".md")):
        start.append(f"- {OB.link(STATE)}: what is live right now")
    parts = [n for n in ("ZEUS JARVIS", "ZEUS Data hubs", "ZEUS Deep Field", "ZEUS Order flow", "ZEUS Kalshi Lab", "ZEUS Decisions", "ZEUS Lessons") if n in names]
    if parts:
        start.append("- The parts: " + " · ".join(OB.link(n) for n in parts))
    lib = [n for f, n in (("Video library", "Library Home"), ("Videos", "Videos Home")) if os.path.isfile(os.path.join(d, f, n + ".md"))]
    if lib:
        start.append("- What your videos say: " + " · ".join(OB.link(n) for n in lib))
    wait = ["- " + x for x in waiting(root)]
    out = [front("home"), "# Claude Home", "", OB.callout("abstract", "What Claude did, what is open, what you decided",
                                                         ["Claude reads this at the start of every chat and writes here at the end.", "Want to tell Claude something? Write a note in Inbox/."]), "",
           "## Start here", ""] + start + ["", "## Open questions", ""] + ((asks[:8] + opn[:8]) or ["_none_"])
    if wait:
        out += ["", "## Waiting for you", ""] + wait
    out += ["", "## What you decided", ""] + ((decided[:15] + [f"- **{str(i['status']).capitalize()}**: {dl(i)}" for i in ans]) or ["_nothing written yet_"])
    out += ["", "## The days", ""] + (rows or ["_no log yet_"])
    put(d, f"{TOP}/{HOME}.md", "\n".join(out), wrote)


# ------------------------------------------------------------------------------------------------ STATE.md -> State now
def state_entries(md: str, n: int = STATE_N) -> list:
    """The top entries of STATE.md in its own order: '- **12-25 ...' bullets (with their indented lines) and 'Updated 2026-..' lines."""
    out = []
    for ln in md.splitlines():
        if re.match(r"^(- \*\*(20\d\d-)?\d\d-\d\d\b|Updated 20\d\d-\d\d-\d\d)", ln):
            if len(out) == n:
                break
            out.append([re.sub(r"^- ", "", ln)])
        elif out and re.match(r"^\s+\S", ln):
            out[-1].append(ln)
        elif ln.startswith("#") and out:
            break
    return out


def write_state(d: str, root: str, wrote: list) -> int:
    es = state_entries(OB.read_text(os.path.join(root, "STATE.md")))
    if not es:
        return 0
    names = titles(d)
    known = set(names) | {HOME, STATE}
    out = [front("state"), "# State now", "", f"The {len(es)} newest entries of the repo's STATE.md, word for word. Back to {OB.link(HOME)}", ""]
    for e in es:
        body = linkify(OB.unlink_md("\n".join(e)), names)
        out += [only_existing(body, known), ""]
    put(d, f"{TOP}/{STATE}.md", "\n".join(out), wrote)
    return len(es)


# ------------------------------------------------------------------------------------------------ write + push
def pending_path() -> str:
    return OP.cache_dir().rstrip("/\\") + "-claude-pending.jsonl"


def keep(entries: list):
    p = pending_path()
    if not entries:
        if os.path.isfile(p):
            os.remove(p)
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(json.dumps({k: OB.scrub(v) for k, v in e.items() if v}, ensure_ascii=False) + "\n" for e in entries))


def jobs(d: str) -> list:
    """What he handed over, oldest first: {name, words, state, answer}. His words are a request to weigh like a chat message of his, with the
    same limits: nothing is sent, paid, posted, deleted or traded because a note says so."""
    out = []
    for rel in rels(d, JOBS):
        t = OB.read_text(os.path.join(d, rel))
        if 'made-by: "olympus_journal"' not in t.split("\n---", 1)[0]:
            continue                                       # a note he typed there himself is one of his notes, read() shows it
        name = os.path.basename(rel)[:-3]
        words = " ".join(re.findall(r"^> (.+)$", t, re.M))
        a = OB.read_text(os.path.join(d, ANSWERS, name + ".md"))
        st = "taken back" if re.search(r"^state: taken back", t, re.M) else (re.findall(r"^state: (\w+)", a, re.M) or ["waiting"])[0]
        out.append({"name": name, "words": words, "state": st, "answer": re.sub(r"^(?:# .*|state: .*)$", "", body(a), flags=re.M).strip()})
    return out


def answer(d: str, e: dict, wrote: list) -> str:
    """Claude's answer to one job; e = {job, state, what}. The job = its name, a part of it, or its number in the list."""
    L = jobs(d)
    k = str(e["job"]).strip()
    hit = [L[int(k) - 1]] if k.isdigit() and 0 < int(k) <= len(L) else [j for j in L if j["name"] == k] or [j for j in L if k.lower() in j["name"].lower()]
    if len(hit) != 1:
        raise ValueError(f"{len(hit)} jobs match")
    j = hit[0]
    put(d, f"{ANSWERS}/{j['name']}.md", "\n".join([front("job", e["day"]), f"# {OB.oneline(j['words'], 90)}", "", f"state: {e['state']}", "", str(e["what"]).strip(), "", f"[[{JOBS}/{j['name']}|what he asked]]"]), wrote)
    return j["name"]


def write(entry=None, state: bool = False, repo_dir=None, no_push: bool = False, root: str = ROOT, say=print) -> dict:
    """One entry and / or the STATE mirror, Claude Home, commit, push. Another chat pushing at the same moment: start again on top of it."""
    todo = [] if no_push else [e for e in OB.read_jsonl(pending_path()) if e.get("day") and e.get("what")]
    todo += [entry] if entry else []
    why = ""
    try:
        for _ in range(3):
            if no_push and repo_dir:
                d, branch, why = os.path.abspath(repo_dir), "", ""
            else:
                d, branch, why = OP.checkout(repo_dir)
            if why:
                break
            wrote = []
            for e in list(todo):
                if not e.get("job"):
                    add_entry(d, e, wrote)
                    continue
                try:
                    answer(d, e, wrote)
                except ValueError as x:                    # an answer to no job is never kept: it would stop every later entry
                    say(f"obsidian claude: job '{e['job']}' not answered: {x}")
                    todo.remove(e)
                    if e is entry:
                        return {"ok": False, "why": str(x)}
            n = write_state(d, root, wrote) if state else 0
            home(d, root, wrote)
            wrote = sorted(set(wrote))
            what = " + ".join(([f"log {todo[-1]['day']}"] if todo else []) + (["state"] if state else [])) or "home"
            if no_push:
                say(f"obsidian claude: {what} written, not pushed ({len(wrote)} files)")
                return {"ok": True, "wrote": wrote, "dir": d, "entries": n}
            done, why = OP._commit_push(d, branch, wrote, f"claude: {what}") if wrote else (False, "")
            if not why:
                keep([])
                say(f"obsidian claude: {what} -> {OP.slug()} ({len(wrote)} files)" if done else f"obsidian claude: nothing new ({what})")
                return {"ok": True, "wrote": wrote, "dir": d, "committed": done, "entries": n}
            if repo_dir:                                   # someone's checkout: never reset it
                break
    except Exception as e:  # noqa: BLE001
        why = f"{e.__class__.__name__}: {OB.scrub(str(e))[:160]}"
    if todo and not no_push:
        try:
            keep(todo)
            why += " (the entry is kept and goes out with the next run)"
        except Exception:  # noqa: BLE001
            pass
    say(f"obsidian claude: not written: {why}")
    return {"ok": False, "why": why}


def _who() -> str:
    """Which of the owner's two Claudes writes (tools/two_claudes.py); '' while there is only one."""
    try:
        from tools import two_claudes
        return two_claudes.name_here()
    except Exception:  # noqa: BLE001
        return ""


def log(what: str, title: str = "", next_: str = "", ask_: str = "", decided: str = "", day: str = "", time: str = "", answered: str = "", **kw) -> dict:
    t = now_et()
    day = day if re.match(r"^20\d\d-\d\d-\d\d$", day or "") else t.strftime("%Y-%m-%d")
    time = time if re.match(r"^\d\d:\d\d$", time or "") else t.strftime("%H:%M")
    if not str(what or "").strip():
        kw.get("say", print)("obsidian claude: nothing to log")
        return {"ok": False, "why": "empty"}
    return write({"day": day, "time": time, "what": what, "title": title, "next": next_, "ask": ask_, "decided": decided, "answered": answered,
                  "who": _who()}, **kw)


# ------------------------------------------------------------------------------------------------ read + ask
def _open(repo_dir, say):
    """The vault to read: up to date when the remote answers, else the copy that is here."""
    d, _, why = OP.checkout(repo_dir, timeout=60)
    if why and not os.path.isdir(os.path.join(d, OB.SUB)) and not os.path.isdir(os.path.join(d, TOP)):
        say(f"obsidian claude: {why}")
        return ""
    if why:
        say(f"obsidian claude: reading the copy on this machine ({why})")
    return d


def body(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()


def read(repo_dir=None, say=print) -> dict:
    try:
        d = _open(repo_dir, say)
        if not d:
            return {"ok": False}
        h = os.path.join(d, TOP, HOME + ".md")
        say(OB.scrub(body(OB.read_text(h)))[:7000] if os.path.isfile(h) else "Claude Home is not there yet (the first log makes it).")
        for day in log_days(d)[:READ_DAYS]:
            t = body(OB.read_text(os.path.join(d, LOGS, day + ".md")))
            say("\n" + (t if len(t) <= 7000 else "(older entries of this day left out)\n" + t[-7000:]))
        J = [j for j in jobs(d) if j["state"] in ("waiting", "working")]
        if J:
            say(f"\n# Jobs he handed over through JARVIS: {len(J)}")
            for j in J:
                say(f"- {j['name']} ({j['state']}): {OB.scrub(j['words'])[:600]}")
            say('Do them first. Then: python tools/obsidian_claude.py job "<name>" --state done "two plain sentences he hears"')
        rows = OP.new_notes(d)
        say(f"\n# His new notes: {len(rows)}" if rows else "\n# His new notes: none")
        for r in rows[:OP.MAX_SHOW]:
            say(f"- {r['path']} ({r['state']}): {r['text']}")
        if rows:
            say('Answered? python tools/board.py note "..." --answers all --obsidian-answered')
        if os.path.isfile(os.path.join(d, TOP, "MONEY.md")):
            say(f"\nMoney (private, read it too): {os.path.join(d, TOP, 'MONEY.md')}")
        return {"ok": True, "new": len(rows)}
    except Exception as e:  # noqa: BLE001
        say(f"obsidian claude: read failed: {e.__class__.__name__}: {OB.scrub(str(e))[:160]}")
        return {"ok": False}


def _stem(w: str) -> str:
    """decide / decided / decides / deciding = one word."""
    w = w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
    for end in ("ing", "ed", "e"):
        if len(w) - len(end) >= 4 and w.endswith(end):
            return w[:-len(end)]
    return w


def words(s: str) -> list:
    return [_stem(w) for w in re.findall(r"[a-z0-9]+(?:[.'-][a-z0-9]+)*", str(s or "").lower()) if w not in STOP]


def around(line: str, ws: list, n: int = 260) -> str:
    """A long line cut to the part that names the words."""
    line = re.sub(r"\s+", " ", line).strip()
    hit = [m.start() for m in re.finditer(r"[A-Za-z0-9]+(?:[.'-][A-Za-z0-9]+)*", line) if _stem(m.group(0).lower()) in ws]
    if len(line) <= n or not hit or hit[0] < n - 60:
        return OB.oneline(line, n)
    i = line.find(" ", max(0, hit[0] - 60)) + 1
    return "... " + OB.oneline(line[i:], n)


def search(d: str, q: str, n: int = 5) -> list:
    """[(score, rel, [lines])]: a word in the title counts most, rare words more than common ones, notes with all the words first."""
    ws = list(dict.fromkeys(words(q)))
    if not ws:
        return []
    docs = []
    for rel in rels(d):
        t = body(OB.read_text(os.path.join(d, rel)))
        docs.append((rel, t, words(os.path.basename(rel)[:-3]), words(t)))
    df = {w: sum(1 for _, _, a, b in docs if w in a or w in b) for w in ws}
    idf = {w: math.log(1 + len(docs) / (1 + df[w])) for w in ws}
    out = []
    phrase = " ".join(ws)
    for rel, t, a, b in docs:
        hit = [w for w in ws if w in a or w in b]
        if not hit:
            continue
        ln = 0.4 + 0.6 * min(4.0, len(b) / 400)                # a long note repeats words: it needs more of them
        s = sum(idf[w] * ((3.0 if w in a else 0) + (lambda c: c / (c + ln))(b.count(w)) * 2) for w in hit) * (len(hit) / len(ws)) ** 2
        if len(ws) > 1 and phrase in " ".join(a):
            s *= 1.5
        if rel.startswith((f"{OB.SUB}/ZEUS ", TOP + "/", OB.INBOX + "/")):
            s *= 1.15                                          # a map note, Claude's page or his own note before one of 600 trades
        if rel.endswith(("/ZEUS State.md", f"/{STATE}.md")):
            s *= 0.6                                           # the whole STATE.md names everything: a note about the thing itself first
        out.append((s, rel, t))
    res = []
    for s, rel, t in sorted(out, key=lambda x: (-x[0], x[1]))[:n]:
        ls = [x.strip() for x in t.splitlines() if x.strip() and not re.match(r"^(#|\||>\s*\[!|Back to|[-|: ]+$)", x.strip())]
        ls += [x.strip() for x in t.splitlines() if x.strip().startswith("| ")]
        rank = sorted(range(len(ls)), key=lambda i: (-sum(idf[w] for w in ws if w in words(ls[i])), i))
        good = [i for i in rank[:3] if any(w in words(ls[i]) for w in ws)] or rank[:2]
        res.append((round(s, 2), rel, [OB.scrub(around(re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", ls[i].lstrip("> ")), ws)) for i in sorted(good)]))
    return res


def ask(q: str, repo_dir=None, say=print) -> list:
    try:
        d = _open(repo_dir, say)
        res = search(d, q) if d else []
        if d and not res:
            say(f"Nothing in the vault about: {OB.scrub(q)}")
        for i, (_, rel, ls) in enumerate(res, 1):
            say(f"{i}. {rel[:-3]}")
            for x in ls:
                say(f"   {x}")
        return res
    except Exception as e:  # noqa: BLE001
        say(f"obsidian claude: search failed: {e.__class__.__name__}: {OB.scrub(str(e))[:160]}")
        return []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Claude's side of the private Obsidian vault: read, log, ask, state")
    ap.add_argument("cmd", choices=["read", "log", "ask", "state", "jobs", "job"])
    ap.add_argument("text", nargs="*", help="log: what was done; ask: the words to look for")
    for o in ("title", "next", "ask", "decided", "answered", "day", "time"):
        ap.add_argument("--" + o, default="", dest="ask_" if o == "ask" else o)
    ap.add_argument("--state", default="done", choices=["working", "done", "asks"], help="job: how it stands")
    ap.add_argument("--repo-dir", default="", help="a checkout of the vault repo (default: the cache clone)")
    ap.add_argument("--no-push", action="store_true", help="write only: no commit, no push")
    a = ap.parse_args(argv)
    rd, text = a.repo_dir or None, " ".join(a.text)
    if a.cmd == "read":
        read(rd)
    elif a.cmd == "ask":
        ask(text, rd)
    elif a.cmd == "state":
        write(state=True, repo_dir=rd, no_push=a.no_push)
    elif a.cmd == "jobs":
        d = _open(rd, print)
        for n, j in enumerate(jobs(d) if d else [], 1):
            print(f"{n}. {j['name']} ({j['state']}): {OB.scrub(j['words'])[:300]}" + (f" -> {j['answer'][:200]}" if j["answer"] else ""))
    elif a.cmd == "job":
        if len(a.text) < 2:
            print('obsidian claude: job "<name or number>" --state done "what came out"')
        else:
            write({"day": now_et().strftime("%Y-%m-%d"), "job": a.text[0], "state": a.state, "what": " ".join(a.text[1:])}, repo_dir=rd, no_push=a.no_push)
    else:
        log(text, a.title, a.next, a.ask_, a.decided, a.day, a.time, a.answered, repo_dir=rd, no_push=a.no_push)
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    raise SystemExit(main())
