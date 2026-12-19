#!/usr/bin/env python3
"""Session coach (owner 2026-12-19: "a little Claude bot that tells me when we should switch ... chats, context windows").

Claude Code runs this on every message the owner sends (UserPromptSubmit hook, .claude/settings.json). It reads the
chat's transcript, works out how heavy the chat is and, once per level, tells the owner in one plain line when to
finish up and start a fresh chat. Silent the rest of the time. Never blocks a message, never fails loudly.

Heavy = how many tokens every message re-reads (the context) and how many times the chat was shrunk to fit
(auto-compaction: older details get lost each time). A fresh chat re-reads about 80K tokens per message.

Manual check: python tools/session_coach.py --status <transcript.jsonl>
"""
import hashlib
import json
import os
import re
import sys

FRESH = 80_000                     # tokens a fresh chat re-reads per message (measured 2026-12-19: ~79K on the first call)
HEAVY, SWITCH = 200_000, 300_000   # context per message: "getting heavy" / "time to switch"
HEAVY_SHRINKS, SWITCH_SHRINKS = 2, 4
TAIL = 4 << 20                     # only the last 4 MB is read for the latest size (transcripts reach 300+ MB)
NEEDLE = b'"subtype":"compact_boundary"'
CHUNK = 8 << 20


def state_dir():
    return os.environ.get("SESSION_COACH_STATE_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "olympus-session-coach")


def state_file(session_id, transcript):
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(session_id or ""))[:80]
    if not sid:
        sid = hashlib.sha1(transcript.encode("utf-8", "replace")).hexdigest()[:16]
    return os.path.join(state_dir(), sid + ".json")


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        if isinstance(s, dict):
            return s
    except (OSError, ValueError):
        pass
    return {}


def save_state(path, s):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(s, f)
        os.replace(tmp, path)
    except OSError:
        pass


def count_shrinks(path, offset):
    """Compactions from byte `offset` to the end. Returns (count, next offset). Reads in chunks; a marker split
    across two chunks (or two runs) is still counted once: the carried / re-read tail is shorter than the marker."""
    keep = len(NEEDLE) - 1
    n, carry = 0, b""
    with open(path, "rb") as f:
        f.seek(offset)
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            buf = carry + chunk
            n += buf.count(NEEDLE)
            carry = buf[-keep:]
        end = f.tell()
    return n, max(0, end - keep)


def latest_context(path):
    """Tokens the next message will re-read: the last main-chat call's usage, or the size right after a shrink."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(max(0, size - TAIL))
        lines = f.read().split(b"\n")
    for raw in reversed(lines):
        if b'"usage"' not in raw and NEEDLE not in raw:
            continue
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("isSidechain"):
            continue
        if d.get("type") == "system" and d.get("subtype") == "compact_boundary":
            post = (d.get("compactMetadata") or {}).get("postTokens")
            if isinstance(post, (int, float)) and post > 0:
                return int(post)
            continue
        if d.get("type") == "assistant":
            u = (d.get("message") or {}).get("usage") or {}
            t = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            if t > 0:
                return t
    return 0


def level(ctx, shrinks):
    if ctx >= SWITCH or shrinks >= SWITCH_SHRINKS:
        return 2
    if ctx >= HEAVY or shrinks >= HEAVY_SHRINKS:
        return 1
    return 0


def shrunk(n):
    return "once" if n == 1 else "twice" if n == 2 else f"{n} times"


def line_for(lvl, ctx, shrinks):
    times = max(1, round(ctx / FRESH)) if ctx else 0
    cost = f"about {times}x a fresh chat" if times > 1 else "more than a fresh chat"
    if lvl >= 2:
        lost = f", and it has been shrunk {shrunk(shrinks)} to fit, so older details get lost" if shrinks else ""
        return (f"Coach: time for a fresh chat. Every message here costs {cost}{lost}. "
                f"Open a new chat and paste: Read STATE.md and continue")
    lost = f"; shrunk {shrunk(shrinks)} to fit" if shrinks else ""
    return (f"Coach: this chat is getting heavy (every message re-reads about {ctx // 1000}K tokens, {cost}{lost}). "
            f"Finish this job, then start a new chat.")


def coach(data):
    """The hook: returns the JSON to print, or None for silence. Updates the per-chat state."""
    if not isinstance(data, dict):
        return None
    if data.get("hook_event_name") not in (None, "UserPromptSubmit"):
        return None
    transcript = data.get("transcript_path") or ""
    if not transcript or not os.path.isfile(transcript):
        return None
    prompt = str(data.get("prompt") or "").lstrip()
    sfile = state_file(data.get("session_id"), transcript)
    s = load_state(sfile)
    offset = int(s.get("offset") or 0)
    shrinks = int(s.get("shrinks") or 0)
    if offset > os.path.getsize(transcript):          # a new or rewritten transcript: count again from the start
        offset, shrinks = 0, 0
        s = {}
    more, offset = count_shrinks(transcript, offset)
    shrinks += more
    ctx = latest_context(transcript)
    lvl = level(ctx, shrinks)
    s.update(offset=offset, shrinks=shrinks, ctx=ctx, level=lvl)
    # Scheduled jobs and other machine turns ("<task-notification>...") never use up the warning: it waits for the owner.
    if not prompt or prompt.startswith("<task-notification>"):
        save_state(sfile, s)
        return None
    warned, warned_shrinks = int(s.get("warned") or 0), int(s.get("warned_shrinks") or 0)
    again = warned >= 2 and shrinks > warned_shrinks     # past "switch": remind once after every new shrink (details lost)
    if not (lvl > warned or again):
        save_state(sfile, s)
        return None
    show = 2 if again else lvl
    s.update(warned=max(lvl, warned), warned_shrinks=shrinks)
    save_state(sfile, s)
    line = line_for(show, ctx, shrinks)
    tell = ("Session coach (automatic, from tools/session_coach.py): this chat is "
            + ("past the point where a fresh chat is cheaper" if show >= 2 else "getting heavy")
            + f" (about {ctx // 1000}K tokens re-read per message, shrunk {shrunk(shrinks)}). Put this line, word for word, "
            f"at the very top of your reply: \"{line}\". Before this turn ends, make sure STATE.md says what is in "
            "progress and is shipped, so a fresh chat can pick up. Then answer the message as usual.")
    return {"systemMessage": line,
            "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": tell}}


def status(transcript):
    shrinks, _ = count_shrinks(transcript, 0)
    ctx = latest_context(transcript)
    lvl = level(ctx, shrinks)
    return {"context_tokens": ctx, "shrinks": shrinks, "level": lvl,
            "x_fresh": round(ctx / FRESH, 1), "line": line_for(lvl, ctx, shrinks) if lvl else ""}


def main(argv):
    if len(argv) >= 3 and argv[1] == "--status":
        print(json.dumps(status(argv[2]), indent=1))
        return 0
    try:
        data = json.loads(sys.stdin.read() or "{}")
        out = coach(data)
    except Exception:   # a coach must never get in the owner's way
        return 0
    if out:
        sys.stdout.write(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
