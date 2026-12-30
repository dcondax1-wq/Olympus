#!/usr/bin/env python3
"""Every Claude Code chat on this repo, written into his private vault: his words and the final answer of each turn (docs/os/OBSIDIAN.md).

    (hooks)  .claude/settings.json calls it on UserPromptSubmit and Stop: it looks if there is a vault, starts a helper in the background and is gone
    python tools/obsidian_chat.py --backfill <chat.jsonl> [...] [--since 2026-12-01] [--dry-run]      an old or running chat, all of it
             --repo-dir PATH = this vault folder; --no-push = write only

Where: Claude/Chats/<day>.md shows the day; the text is in Claude/Chats/parts/<day> Mac.md (PC, Cloud: one file per device, so nothing clashes).
Vault: his folder on this computer (core/journal.py vault(); Obsidian's Git plugin sends it) or, in the cloud, the private repo that
tools/obsidian_push.py cloned (an own second clone beside it, so it never disturbs that one). No vault: silent, nothing kept.
Left out: machine notices, tool output, helpers' messages, sub-agents, summaries of a shrunk chat; and a chat in which he never spoke (a helper's own).
The chat file is only read. How far it got is kept per chat, and moves on only once the text is safe, so nothing is lost or written twice.
Tests: python -X utf8 -m tests.test_obsidian_chat"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

LONGEST = {"you": 40000, "claude": 16000}
MACHINE = re.compile(r"^\s*(?:<(?:task-notification|wake|event|webhook-payload|child-session-event|teammate-message|agent-message|cross-session|local-command|bash-|command-stdout|"
                     r"channel|scheduled|session-|new-diagnostics|user-prompt-submit-hook|standing_owner)|\[(?:SYSTEM NOTIFICATION|Request interrupted|Artifact comment)|Caveat: The messages below|"
                     r"This session is being continued from a previous conversation|Stop hook feedback|(?:Another|A) Claude session|Base directory for this skill)", re.I)
AWAY = re.compile(r"<(system-reminder|ide_\w+|local-command-\w+|command-message|new-diagnostics)\b[^>]*>.*?</\1>", re.S)


# ------------------------------------------------------------------------------------------------ reading a chat file
def words(content):
    """the plain text of a message; None when it is a tool's output"""
    if isinstance(content, str):
        return content
    out = []
    for b in content if isinstance(content, list) else []:
        if not isinstance(b, dict) or b.get("type") == "tool_result":
            return None
        if b.get("type") == "text":
            out.append(str(b.get("text") or ""))
        elif b.get("type") in ("image", "document"):
            out.append("(a picture)" if b["type"] == "image" else "(a file)")
    return "\n".join(out)


def human(s, origin=None, source=None):
    """his own words in a message, or "" when a machine wrote it"""
    kind = origin.get("kind") if isinstance(origin, dict) else origin
    if kind not in (None, "", "human") or source == "system":
        return ""
    s = str(s or "")
    if MACHINE.match(s) or "NOT USER INPUT" in s[:400]:
        return ""
    s = AWAY.sub("", s)
    cmd = re.search(r"<command-name>\s*(\S+?)\s*</command-name>", s)
    if cmd:
        args = re.search(r"<command-args>(.*?)</command-args>", s, re.S)
        s = f"{cmd[1]} {args[1].strip()}" if args and args[1].strip() else ""
    s = re.sub(r"</?pasted_content\b[^>]*>", "", s).strip()
    return "" if MACHINE.match(s) else s


def stamp(d):
    try:
        return dt.datetime.fromisoformat(str(d.get("timestamp")).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def turns(path, start=0, finished=True):
    """[{who: you|claude|machine, at, text, uid, auto}] from byte `start`, and the byte where the turn that is still open begins.
    finished: the last turn has ended, so its last words are the answer. Unknown or broken lines are stepped over."""
    out, answer, auto, turn_at, pos, last = [], None, False, start, start, None

    def close():
        if answer and answer["text"].strip() and answer["text"].strip() != "No response requested.":
            out.append({"who": "claude", "at": answer["at"], "text": answer["text"].strip(), "uid": answer["uid"], "auto": auto})

    with open(path, "rb") as f:
        f.seek(start)
        for raw in f:
            here, pos = pos, pos + len(raw)
            if not raw.endswith(b"\n"):                     # still being written
                try:
                    json.loads(raw)
                except ValueError:
                    break
            if b'"user"' not in raw and b'"assistant"' not in raw and b'"queued_command"' not in raw:
                continue
            try:
                d = json.loads(raw)
                if not isinstance(d, dict) or d.get("isSidechain"):
                    continue
                m, at = d.get("message") if isinstance(d.get("message"), dict) else {}, stamp(d) or (last or {}).get("at") or time.time()
                if d.get("type") == "assistant":
                    s = words([b for b in m.get("content") if isinstance(b, dict) and b.get("type") == "text"] if isinstance(m.get("content"), list) else m.get("content"))
                    if s and s.strip() and m.get("model") != "<synthetic>":
                        uid = str(m.get("id") or d.get("uuid") or here)
                        answer = {"at": at, "uid": uid, "text": (answer["text"] + "\n\n" if answer and answer["uid"] == uid else "") + s}
                    continue
                a = d.get("attachment") if d.get("type") == "attachment" and isinstance(d.get("attachment"), dict) else None
                if a and a.get("type") == "queued_command":  # he wrote while Claude was working: same turn
                    s = human(words(a.get("prompt")), a.get("origin") or d.get("origin"), a.get("promptSource")) if a.get("commandMode") in (None, "prompt") and not a.get("isMeta") else ""
                elif d.get("type") == "user":
                    s = words(m.get("content"))
                    if s is None or d.get("toolUseResult") is not None or d.get("isMeta") or d.get("isCompactSummary") or d.get("isVisibleInTranscriptOnly"):
                        continue
                    raw_text, s = s, human(s, d.get("origin"), d.get("promptSource"))
                    if not s:                               # kept only so the hook knows it was seen (wanted() drops it)
                        machine = {"who": "machine", "at": at, "text": raw_text.strip(), "uid": "", "auto": True}
                    close()
                    answer, auto, turn_at = None, not s, here
                    if not s:
                        out.append(machine)
                else:
                    continue
                if s and not (last and last["text"] == s and abs(at - last["at"]) < 120 and (a or last["queued"])):
                    last = {"who": "you", "at": at, "text": s, "uid": str(d.get("uuid") or here), "auto": False, "queued": bool(a)}
                    out.append(last)
            except (AttributeError, TypeError, KeyError, ValueError):
                continue
    if finished:
        close()
    return out, turn_at


def wanted(rows, spoke):
    """nothing from a chat he never spoke in; an answer to a machine notice only when it says something"""
    out = []
    for r in rows:
        spoke = spoke or r["who"] == "you"
        if spoke and r["who"] != "machine" and not (r["who"] == "claude" and r["auto"] and len(r["text"]) < 200):
            out.append(r)
    return out, spoke


# ------------------------------------------------------------------------------------------------ writing
def entry(r, vault):
    from core import journal as J
    who, n = r["who"], LONGEST[r["who"]]
    s = J.safe(r["text"][:n] + (f"\n\n(cut here: {len(r['text']):,} characters in all)" if len(r["text"]) > n else ""))
    s = re.sub(r"(?m)^(\s*(?:>\s*)*)\[!", r"\1\\[!", J.linkify(s, vault))
    id = J.key(r["uid"])
    head = f"> [!quote] {J.clock(r['at'])} You" if who == "you" else f"> [!abstract] {J.clock(r['at'])} Claude" + (" (went on by itself)" if r["auto"] else "")
    return id, J.clock(r["at"]), head + "\n" + "\n".join(("> " + x).rstrip() for x in s.split("\n")) + f"\n\n^{id}"


def put(vault, rows, dev=None):
    from core import journal as J
    days, wrote = {}, []
    for r in rows:
        days.setdefault(J.day_of(r["at"]), []).append(entry(r, vault))
    for day, E in sorted(days.items()):
        wrote += J.add(vault, "Claude/Chats", day, E, dev)
    return wrote, {d: len(E) for d, E in days.items()}


def cloud():
    """the private repo's clone, when this computer has one"""
    d = os.environ.get("LE_OBSIDIAN_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "olympus", "obsidian-vault")
    return d if os.path.isdir(os.path.join(d, ".git")) else ""


def target():
    if os.environ.get("LE_OBSIDIAN") == "0":
        return ""
    from core import journal as J
    return str(J.vault() or "") or cloud()


def save(rows, repo_dir="", push=True):
    """write the rows into the vault -> "" or why not. Only a clone is pushed; his own folder is sent by Obsidian"""
    from core import journal as J
    if not rows:
        return "", {}
    v = repo_dir or str(J.vault() or "")
    if v and (not push or not repo_dir):
        return "", put(v, rows)[1]
    if not v and not cloud():
        return "there is no vault on this computer", {}
    from tools import obsidian_push as OP
    if not repo_dir:                                        # beside the clone the other tools use: they reset theirs whenever they like
        os.environ["LE_OBSIDIAN_DIR"] = re.sub(r"(-chat)?$", "-chat", cloud(), count=1)
    with J.lock("clone", state_dir(), wait=90, old=300):    # two chats on one computer share the clone
        why = ""
        for _ in range(4):
            d, branch, why = OP.checkout(repo_dir or None)
            if why:
                break
            wrote, days = put(d, rows, "Cloud")
            _, why = OP._commit_push(d, branch, sorted(set(wrote)), "claude: chats " + ", ".join(sorted(days)[-3:])) if wrote else (False, "")
            if not why:
                return "", days
            if repo_dir:
                break
    return why, {}


# ------------------------------------------------------------------------------------------------ the hook
def state_dir():
    return os.environ.get("OLY_CHAT_STATE") or os.path.join(os.path.expanduser("~"), ".cache", "olympus", "obsidian-chat")


def off():
    """he paused or switched off the chats in Olympus (the core's own settings; looked at without making anything)"""
    import sqlite3
    db = os.path.join(os.environ.get("OLYMPUS_HOME") or os.path.join(os.path.expanduser("~"), ".olympus"), "core.db")
    if not os.path.isfile(db):
        return False
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            r = c.execute("SELECT v FROM meta WHERE k='journal'").fetchone()
        finally:
            c.close()
        s = json.loads(r[0]) if r else {}
        return s.get("on") is False or "claude" in (s.get("not") or []) or (s.get("until") or 0) > time.time()
    except (sqlite3.Error, ValueError, AttributeError):
        return False


def work(p):
    """the helper in the background: what is new in this chat since last time"""
    from core import journal as J
    path, ended = str(p.get("transcript_path") or ""), p.get("hook_event_name") == "Stop"
    sid = re.sub(r"[^\w-]", "", str(p.get("session_id") or ""))[:80] or J.key(path)
    said = human(p.get("prompt")) if not ended else ""
    told = str(p.get("last_assistant_message") or "").strip() if ended else ""
    same = lambda s: J.key(re.sub(r"\s+", " ", s).strip())  # noqa: E731
    with J.lock(sid, state_dir(), wait=90, old=300):
        sf = os.path.join(state_dir(), sid + ".json")
        try:
            st = json.loads(J.read(sf) or "{}")
        except ValueError:
            st = {}
        start = st.get("at", 0) if os.path.isfile(path) and os.path.getsize(path) >= st.get("at", 0) else 0
        rows, at, seen = [], start, False
        for n in range(6):                                  # the chat file can be a moment behind the hook
            try:
                rows, at = turns(path, start, ended)
            except OSError:
                break
            seen = not (said or told) or any(same(r["text"]) == same(said or told) or r["who"] == "claude" and r["text"].endswith(told or "\0") for r in rows)
            if seen:
                break
            time.sleep(1)
        early = {k: t for k, t in (st.get("early") or {}).items() if time.time() - t < 86400}
        rows = [r for r in rows if not (abs(early.get(same(r["text"]), 0) - r["at"]) < 900)]
        if not seen and (said or told and st.get("spoke")):  # the file is missing or has a new shape: the hook's own words
            now = time.time()
            rows.append({"who": "you" if said else "claude", "at": now, "text": said or told, "uid": f"{sid}:{same(said or told)}:{int(now // 60)}", "auto": False})
            early[same(said or told)] = now
        rows, spoke = wanted(rows, st.get("spoke", False))
        done = st.get("done") or []
        rows = [r for r in rows if J.key(r["uid"]) not in done]
        why = "" if off() else save(rows)[0]
        if not why:                                         # else the same rows are tried again at the next message
            J.write(sf, json.dumps({"at": at, "spoke": spoke, "early": early, "done": (done + [J.key(r["uid"]) for r in rows])[-60:]}))
        return why


def hook():
    p = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    if not isinstance(p, dict) or p.get("hook_event_name") not in ("UserPromptSubmit", "Stop") or not target():
        return
    os.makedirs(state_dir(), exist_ok=True)
    f = os.path.join(state_dir(), f"job-{os.getpid()}-{time.time_ns()}.json")
    keep = {k: p.get(k) for k in ("hook_event_name", "transcript_path", "session_id", "prompt", "last_assistant_message")}
    fd = os.open(f, os.O_CREAT | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(keep, fh)
    more = {"creationflags": 0x08000000 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--job", f], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **more)


def backfill(files, since="", repo_dir="", push=True, dry=False, say=print):
    from core import journal as J
    rows = []
    for f in files:
        try:
            R, spoke = wanted(turns(f)[0], False)
        except OSError as e:
            say(f"{os.path.basename(f)}: could not be read ({e.__class__.__name__})")
            continue
        rows += [r for r in R if J.day_of(r["at"]) >= since]
        say(f"{os.path.basename(f)}: {sum(r['who'] == 'you' for r in R)} messages from him, {sum(r['who'] == 'claude' for r in R)} answers" + ("" if spoke else " (he never spoke in it: left out)"))
    rows.sort(key=lambda r: r["at"])
    days = {}
    for r in rows:
        days[J.day_of(r["at"])] = days.get(J.day_of(r["at"]), 0) + 1
    why = "" if dry else save(rows, repo_dir, push)[0]
    say("\n".join(f"  {d}  {n}" for d, n in sorted(days.items())) or "  nothing to write")
    say(f"NOT written: {why}" if why else f"{'would write' if dry else 'written (what was there already stays once)'}: {len(rows)} entries, {len(days)} days")
    return 1 if why else 0


def main(argv):
    if not argv:
        try:
            hook()
        except Exception:                                   # a note must never get in the way of a chat
            pass
        return 0
    if argv[0] == "--job":
        try:
            with open(argv[1], encoding="utf-8") as fh:
                p = json.load(fh)
            os.remove(argv[1])
            why = work(p)
        except Exception as e:  # noqa: BLE001
            why = e.__class__.__name__
        try:                                                # the last outcome, for "why is nothing coming in": no chat text in it
            with open(os.path.join(state_dir(), "last.txt"), "w", encoding="utf-8") as fh:
                fh.write(f"{time.strftime('%Y-%m-%d %H:%M')} {why or 'ok'}\n")
        except OSError:
            pass
        return 0
    ap = argparse.ArgumentParser(description="Claude Code chats -> the private Obsidian vault")
    ap.add_argument("--backfill", nargs="+", required=True, metavar="CHAT.jsonl")
    ap.add_argument("--since", default="", metavar="YYYY-MM-DD")
    ap.add_argument("--repo-dir", default="")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    return backfill(a.backfill, a.since, a.repo_dir, not a.no_push, a.dry_run)


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    sys.exit(main(sys.argv[1:]))
