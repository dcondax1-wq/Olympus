"""Session coach (tools/session_coach.py; owner 2026-12-19: "a little Claude bot that tells me when we should switch ... chats,
context windows"). A UserPromptSubmit hook in .claude/settings.json: on each owner message it reads the chat transcript and, once
per level, puts one plain line at the top of Claude's reply saying when to start a fresh chat.

    python -X utf8 -m tests.test_session_coach        (static, fake transcripts in a temp folder, < 2 s)

a. a light chat stays silent; heavy (>= 200K tokens a message, or shrunk twice) warns once; switch (>= 300K, or shrunk 4 times)
   warns once more, then again only after each new shrink.
b. the hook output is the Claude Code shape: systemMessage + hookSpecificOutput {hookEventName UserPromptSubmit, additionalContext}.
c. scheduled jobs ("<task-notification>") never use up the warning; side-chat (helper) usage is ignored; the size right after a
   shrink comes from compactMetadata.postTokens.
d. never in the way: bad input, a missing transcript, another hook event = silence and exit 0; state lives outside the repo.
e. the hook is wired in .claude/settings.json (and the plugin settings there are kept).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
SCRIPT = os.path.join(ROOT, "tools", "session_coach.py")


def usage_line(tokens, side=False):
    return json.dumps({"type": "assistant", "isSidechain": side, "message": {"role": "assistant", "usage": {
        "input_tokens": 2, "cache_read_input_tokens": tokens - 1002, "cache_creation_input_tokens": 1000, "output_tokens": 50}}},
        separators=(",", ":"))


def shrink_line(post):
    return json.dumps({"type": "system", "subtype": "compact_boundary", "compactMetadata": {"trigger": "auto", "postTokens": post}},
                      separators=(",", ":"))


def run(tmp, transcript, prompt="hi", sid="s1", event="UserPromptSubmit"):
    data = {"session_id": sid, "transcript_path": transcript, "hook_event_name": event, "prompt": prompt}
    env = dict(os.environ, SESSION_COACH_STATE_DIR=os.path.join(tmp, "state"))
    p = subprocess.run([sys.executable, SCRIPT], input=json.dumps(data), capture_output=True, text=True, env=env, timeout=30)
    return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else None)


def write(path, lines, mode="a"):
    with open(path, mode, encoding="utf-8") as f:
        for ln in lines:
            f.write(ln + "\n")


def static():
    with tempfile.TemporaryDirectory() as tmp:
        tr = os.path.join(tmp, "chat.jsonl")
        write(tr, ['{"type":"user","message":{"role":"user","content":"hi"}}', usage_line(90_000)], "w")
        rc, out = run(tmp, tr)
        check("a. a light chat (90K a message, never shrunk) stays silent", rc == 0 and out is None, out)

        write(tr, [usage_line(210_000)])
        rc, out = run(tmp, tr)
        ok_shape = (isinstance(out, dict) and isinstance(out.get("systemMessage"), str)
                    and (out.get("hookSpecificOutput") or {}).get("hookEventName") == "UserPromptSubmit"
                    and "additionalContext" in (out.get("hookSpecificOutput") or {}))
        check("b. the hook answers in Claude Code's shape (systemMessage + hookSpecificOutput.additionalContext)", ok_shape, out)
        line = (out or {}).get("systemMessage", "")
        check("a. heavy (210K) warns: plain line with the size and the fresh-chat comparison",
              line.startswith("Coach: this chat is getting heavy") and "210K" in line and "3x a fresh chat" in line, line)
        ctx = ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")
        check("b. Claude is told to put the line, word for word, at the top of the reply and to leave STATE.md ready",
              line in ctx and "very top of your reply" in ctx and "STATE.md" in ctx, ctx[:300])
        rc, out = run(tmp, tr, prompt="next")
        check("a. the same level warns only once", rc == 0 and out is None, out)

        write(tr, [usage_line(320_000, side=True)])
        rc, out = run(tmp, tr)
        check("c. a helper's (side-chat) usage is ignored", out is None, out)

        write(tr, [usage_line(320_000)])
        rc, out = run(tmp, tr, prompt="<task-notification> <task-type>queued-remote-notifications</task-type> ...")
        check("c. a scheduled job's turn stays silent ...", rc == 0 and out is None, out)
        rc, out = run(tmp, tr, prompt="ok what next")
        line = (out or {}).get("systemMessage", "")
        check("c. ... and the warning waits for the owner's next message (switch level, 320K = 4x a fresh chat)",
              line.startswith("Coach: time for a fresh chat") and "4x a fresh chat" in line and "Read STATE.md and continue" in line, line)
        rc, out = run(tmp, tr, prompt="again")
        check("a. switch level warns once", out is None, out)

        write(tr, [shrink_line(150_000)])
        rc, out = run(tmp, tr, prompt="after a shrink")
        line = (out or {}).get("systemMessage", "")
        check("a. at switch level a new shrink warns again (once per shrink), naming how often it was shrunk",
              "shrunk once to fit" in line, line)
        check("c. the size right after a shrink comes from postTokens (150K = 2x)", "2x a fresh chat" in line, line)
        rc, out = run(tmp, tr, prompt="and again")
        check("a. ... and not on the next message", out is None, out)

        tr2 = os.path.join(tmp, "chat2.jsonl")
        write(tr2, [usage_line(100_000), shrink_line(90_000), usage_line(95_000), shrink_line(90_000), usage_line(96_000)], "w")
        rc, out = run(tmp, tr2, sid="s2")
        check("a. shrunk twice warns even when the chat itself is small (details get lost)",
              (out or {}).get("systemMessage", "").startswith("Coach: this chat is getting heavy"), out)
        write(tr2, [shrink_line(90_000), usage_line(96_000), shrink_line(90_000), usage_line(97_000)])
        rc, out = run(tmp, tr2, sid="s2")
        check("a. shrunk 4 times = time to switch", (out or {}).get("systemMessage", "").startswith("Coach: time for a fresh chat")
              and "shrunk 4 times" in (out or {}).get("systemMessage", ""), out)

        # a marker split across the end of one run and the start of the next is counted once
        tr3 = os.path.join(tmp, "chat3.jsonl")
        whole = shrink_line(90_000) + "\n"
        cut = whole.index("compact_boundary") + 5
        with open(tr3, "w", encoding="utf-8") as f:
            f.write(usage_line(90_000) + "\n" + whole[:cut])
        run(tmp, tr3, sid="s3")
        with open(tr3, "a", encoding="utf-8") as f:
            f.write(whole[cut:] + shrink_line(90_000) + "\n" + usage_line(91_000) + "\n")
        run(tmp, tr3, sid="s3")
        st = json.load(open(os.path.join(tmp, "state", "s3.json"), encoding="utf-8"))
        check("c. a shrink marker split between two runs is counted once (2 shrinks)", st.get("shrinks") == 2, st)

        rc1, o1 = run(tmp, os.path.join(tmp, "missing.jsonl"))
        rc2, o2 = run(tmp, tr, event="Stop")
        env = dict(os.environ, SESSION_COACH_STATE_DIR=os.path.join(tmp, "state"))
        p = subprocess.run([sys.executable, SCRIPT], input="not json", capture_output=True, text=True, env=env, timeout=30)
        check("d. missing transcript / other event / bad input: silent, exit 0",
              (rc1, o1, rc2, o2, p.returncode, p.stdout) == (0, None, 0, None, 0, ""), (rc1, o1, rc2, o2, p.returncode, p.stdout))

    src = open(SCRIPT, encoding="utf-8").read()
    check("d. state lives outside the repo (SESSION_COACH_STATE_DIR or ~/.cache), never in the checkout",
          "SESSION_COACH_STATE_DIR" in src and '".cache"' in src and "ROOT" not in src)

    s = json.load(open(os.path.join(ROOT, ".claude", "settings.json"), encoding="utf-8"))
    cmds = [h.get("command", "") for g in (s.get("hooks") or {}).get("UserPromptSubmit", []) for h in g.get("hooks", [])
            if h.get("type") == "command"]
    check("e. .claude/settings.json runs the coach on every owner message (UserPromptSubmit, never blocks)",
          any("tools/session_coach.py" in c and "|| true" in c for c in cmds), cmds)
    check("e. the plugin settings in .claude/settings.json are kept", s.get("enabledPlugins") and s.get("extraKnownMarketplaces"))


if __name__ == "__main__":
    static()
    AK.finish()
