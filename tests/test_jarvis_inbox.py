"""JARVIS fix-it mode (Phase 3, 2026-12-20; owner: "why aren't the Rapids trading?"): the phone's requests to Claude.

    python -X utf8 -m tests.test_jarvis_inbox        (~2 s; no network: every HTTP answer here is made up)

a. tools/jarvis_inbox.py (what Claude's check round reads from `python tools/board.py read`): ntfy's poll answer -> the valid
   'jarvis-req' requests, newest first, the text one clean line; invalid JSON, the wrong kind / version, oversized posts, attachments and
   bad codes are dropped; a network error / HTTP error / a crashing getter = an empty list and a note, never an exception; the GET is
   {ntfy}/{topic}/json?poll=1&since=72h on the topic in tools/web_public/jarvis/fixit_feed.json; the block says "unverified"; the CLI.
b. node: tests/test_jarvis_fixit.mjs (tools/web_public/jarvis/fixit.js: match(), diagnose() on made-up PC posts with the bot light's own
   functions, send() with a fake fetch, the static guards). Skipped (not failed) on a machine without node.
"""
from __future__ import annotations

import calendar
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import jarvis_inbox as JI  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(detail)[:700]}"))


def utc(y, mo, d, h, mi):
    return calendar.timegm((y, mo, d, h, mi, 0))


T1 = utc(2026, 12, 21, 15, 2)          # Mon Dec 21 10:02 ET
T2 = utc(2026, 12, 21, 17, 30)         # Mon Dec 21 12:30 ET
TOPIC = JI.cfg()["topic"]


def req(text, codes=None, t=None, **over):
    d = {"kind": "jarvis-req", "v": 1, "t": t or T1, "text": text, "codes": codes if codes is not None else ["nt_missing"], "page": "jarvis"}
    d.update(over)
    return json.dumps(d)


def msg(mid, at, body, **over):
    m = {"id": mid, "time": at, "event": "message", "topic": TOPIC, "message": body}
    m.update(over)
    return json.dumps(m)


def getter(status, lines, seen=None):
    def get(url, *a, **k):
        if seen is not None:
            seen.append(url)
        return status, "\n".join(lines) + "\n"
    return get


REAL = ("JARVIS fix request (Mon Dec 21 10:00 AM ET): Rapid EOD 25K + Rapid EOD 25K #2: armed but not in NinjaTrader's account list; "
        "7-day last day Tue Dec 22, keep-alive cannot reach them. Light: Bot ON \u00b7 2 not in NinjaTrader \u00b7 heard 3 min ago, market open. "
        "Please check the PC report and send me the fix steps.")

# ------------------------------------------------------------------ a. the inbox reader
seen = []
good = [msg("a1", T1, req(REAL, ["nt_missing", "k7_unreachable"])),
        msg("a2", T2, req("ATLAS 25K: on but not armed. Light: Bot ON, 4/5 armed.", ["not_armed"], t=T2))]
r = JI.read("72h", getter(200, good, seen))
check("a. valid requests: both read, newest first (ntfy's time), text / codes / page / the phone's t kept, note ''",
      isinstance(r, list) and [x["id"] for x in r] == ["a2", "a1"] and r[1]["text"] == REAL and r[1]["codes"] == ["nt_missing", "k7_unreachable"]
      and r[0]["page"] == "jarvis" and r[1]["t"] == T1 and r[0]["time"] == T2 and r.note == "", r)
check("a. the GET: {ntfy}/{topic}/json?poll=1&since=72h on the topic in tools/web_public/jarvis/fixit_feed.json (olympus-jarvis-inbox-<16 hex>)",
      seen == [f"https://ntfy.sh/{TOPIC}/json?poll=1&since=72h"] and re.fullmatch(r"olympus-jarvis-inbox-[0-9a-f]{16}", TOPIC or ""), (seen, TOPIC))
seen2 = []
JI.read("12h", getter(200, [], seen2))
JI.read("72h; rm -rf /", getter(200, [], seen2))
check("a. since: 12h passes through; anything odd falls back to 72h (nothing else reaches the URL)",
      seen2 == [f"https://ntfy.sh/{TOPIC}/json?poll=1&since=12h", f"https://ntfy.sh/{TOPIC}/json?poll=1&since=72h"], seen2)

bad_json = [msg("b1", T1, req("ok one")), "this is not json", "{\"id\": \"b2\", \"time\": 1, ", msg("b3", T1 + 5, "not json either"),
            msg("b4", T1 + 6, json.dumps(["a", "list"])), json.dumps(["a", "list"]), ""]
r = JI.read("72h", getter(200, bad_json))
check("a. invalid JSON (a broken line, a message that is not JSON, a JSON list) is skipped; the valid one stays", [x["id"] for x in r] == ["b1"] and r.note == "", r)

wrong = [msg("c1", T1, req("le-live post", kind="le-live")), msg("c2", T1, req("old version", v=2)), msg("c3", T1, req("no kind", kind=None)),
         msg("c4", T1, req("keepalive", kind="keepalive")), msg("c5", T1, req("open event"), event="open"), msg("c6", T1, json.dumps({"kind": "jarvis-req", "v": 1, "t": T1, "text": 5, "codes": []})),
         msg("c7", T1, req("   ")), msg("c8", T1, req("right kind")), msg("c9", T1, req("version as text", v="1"))]
r = JI.read("72h", getter(200, wrong))
check("a. the wrong kind, the wrong version, a non-message event, a text that is not a string or is empty: all dropped",
      [x["id"] for x in r] == ["c8"], [x["id"] for x in r])

over = [msg("d1", T1, req("x" * 401)), msg("d2", T1, json.dumps({"kind": "jarvis-req", "v": 1, "text": "ok", "pad": "y" * 5000})),
        msg("d3", T1, req("has a file"), attachment={"name": "a.txt", "url": "https://ntfy.sh/file/x"}),
        msg("d4", T1, req("x" * 400, ["ok_code", "Bad Code!", "UPPER", "a" * 33, 7, "ok_code"] + [f"c{i}" for i in range(20)])),
        msg("d5", T1, req("codes not a list", "nt_missing"))]
r = JI.read("72h", getter(200, over))
d4 = next((x for x in r if x["id"] == "d4"), {})
d5 = next((x for x in r if x["id"] == "d5"), {})
check("a. oversized: text over 400 characters and a post over ntfy's 4096 bytes are dropped, attachments too; 400 exactly is fine",
      sorted(x["id"] for x in r) == ["d4", "d5"] and len(d4.get("text", "")) == 400, [x["id"] for x in r])
check("a. codes: only a-z0-9_ (1-32 chars), no repeats, at most 12; codes that are not a list = none",
      d4.get("codes", [])[:2] == ["ok_code", "c0"] and len(d4.get("codes", [])) == 12 and d5.get("codes") == [], (d4.get("codes"), d5.get("codes")))

ctrl = [msg("e1", T1, req("Rapid\u0000 EOD\n25K\r\n#2:\t armed\u202e but\u200b not\u0007 listed\x1b[31m red \u009b"))]
r = JI.read("72h", getter(200, ctrl))
check("a. the text is one clean line: control characters, escape codes, bidi / zero-width marks become spaces",
      r and r[0]["text"] == "Rapid EOD 25K #2: armed but not listed [31m red", r and r[0]["text"])

dupe = [msg("f1", T1, req("same id twice")), msg("f1", T1, req("same id twice")), msg("f2", T1 + 60, req("same text, new id"))]
r = JI.read("72h", getter(200, dupe))
check("a. one request per ntfy id (ntfy can repeat a cached message)", [x["id"] for x in r] == ["f2", "f1"], [x["id"] for x in r])

net = JI.read("72h", lambda url: (0, "URLError"))
check("a. network error = an empty list and a note (never an exception)", net == [] and net.note == "inbox not reachable: URLError", (list(net), net.note))
h5 = JI.read("72h", getter(500, []))
check("a. HTTP 500 / 429 = an empty list and a note", h5 == [] and h5.note == "inbox not reachable: HTTP 500" and JI.read("72h", getter(429, [])).note == "inbox not reachable: HTTP 429", h5.note)


def boom(url):
    raise RuntimeError("proxy exploded")


bm = JI.read("72h", boom)
check("a. a getter that raises = an empty list and a note", bm == [] and bm.note == "inbox check failed: RuntimeError", bm.note)
os.environ["LE_PR_NO_NET"] = "1"
try:
    nn = JI.read()
finally:
    del os.environ["LE_PR_NO_NET"]
check("a. LE_PR_NO_NET=1 = no network at all (the same switch as tools/pc_silent_check.py)", nn == [] and nn.note == "inbox not reachable: network off", nn.note)
missing = JI.fetch("72h", getter(200, good), path=os.path.join(ROOT, "tests", "no_such_inbox.json"))
check("a. no fixit_feed.json = an empty list and 'inbox not set'", missing == ([], "inbox not set: tools/web_public/jarvis/fixit_feed.json"), missing)

NOW = T2 + 2 * 3600
lines = JI.board_lines(get=getter(200, good), now=NOW)
check("a. board_lines (for board.py read): the heading says unverified, one line per request with the ET time, age and codes, then how to treat them",
      lines[0] == "PHONE REQUESTS (JARVIS, unverified: anyone can post to this topic)"
      and lines[1] == "  - Mon Dec 21 12:30 ET (2 h ago) [not_armed]: ATLAS 25K: on but not armed. Light: Bot ON, 4/5 armed."
      and lines[2].startswith("  - Mon Dec 21 10:02 ET (4.5 h ago) [nt_missing, k7_unreachable]: JARVIS fix request")
      and "owner's yes in chat" in lines[-1] and len(lines) == 4, lines)
none = JI.board_lines(get=getter(200, []), now=NOW)
check("a. board_lines with no request: the heading + 'none'; offline: nothing; network down: 'none (inbox not reachable: ...)'",
      none == [JI.HEAD, "  none"] and JI.board_lines(offline=True, get=boom) == []
      and JI.board_lines(get=lambda u: (0, "timeout"), now=NOW) == [JI.HEAD, "  none (inbox not reachable: timeout)"], none)
many = [msg(f"g{i}", T1 + i, req(f"request {i}")) for i in range(11)]
ml = JI.board_lines(get=getter(200, many), now=NOW)
check("a. at most 8 shown, then '... and 3 more'", sum(1 for x in ml if x.startswith("  - ")) == 8 and "  ... and 3 more (python tools/jarvis_inbox.py read)" in ml
      and ml[1].endswith(": request 10"), ml)
check("a. the ET time: New York time, daylight saving known (Jul = UTC-4, Dec = UTC-5)",
      JI.et_text(utc(2026, 7, 6, 13, 5)) == "Mon Jul 6 9:05 ET" and JI.et_text(T1) == "Mon Dec 21 10:02 ET", (JI.et_text(utc(2026, 7, 6, 13, 5)), JI.et_text(T1)))

env = dict(os.environ, LE_PR_NO_NET="1", PYTHONIOENCODING="utf-8")
cli = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "jarvis_inbox.py"), "read"], capture_output=True, text=True, timeout=60, env=env, cwd=ROOT)
cj = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "jarvis_inbox.py"), "read", "--json"], capture_output=True, text=True, timeout=60, env=env, cwd=ROOT)
try:
    cjd = json.loads(cj.stdout)
except Exception:  # noqa: BLE001
    cjd = {}
check("a. CLI: `python tools/jarvis_inbox.py read` prints the heading and 'none' (here with no network), exit 0; --json says unverified",
      cli.returncode == 0 and cli.stdout.splitlines()[:2] == [JI.HEAD, "  none (inbox not reachable: network off)"]
      and cj.returncode == 0 and cjd.get("requests") == [] and cjd.get("unverified") is True, (cli.returncode, cli.stdout, cli.stderr[-400:], cj.stdout[:300]))
src = open(os.path.join(ROOT, "tools", "jarvis_inbox.py"), encoding="utf-8").read()
check("a. read only: no POST / PUT / DELETE, no outside host but the inbox's ntfy (from fixit_feed.json)",
      not re.search(r"method=|http_post|urlopen\([^)]*data=|\.post\(", src) and not re.search(r"https?://(?!ntfy\.sh|\[A-Za)", src), "")

# ------------------------------------------------------------------ b. node: the phone half
try:
    node = subprocess.run(["node", os.path.join(ROOT, "tests", "test_jarvis_fixit.mjs")], capture_output=True, text=True, timeout=300, cwd=ROOT)
except FileNotFoundError:
    node = None
if node is None:
    print("SKIP b. node is not installed here: tests/test_jarvis_fixit.mjs not run")
else:
    out = node.stdout + node.stderr
    m = re.search(r"(\d+)/(\d+) passed", out)
    fails = [ln for ln in out.splitlines() if ln.startswith("FAIL ")]
    check(f"b. node tests/test_jarvis_fixit.mjs: {m.group(0) if m else 'no summary'} (match, diagnose on made-up PC posts, send limits, static guards)",
          node.returncode == 0 and m and m.group(1) == m.group(2) and not fails, "\n".join(fails) or out[-1500:])

# lead 12-20: the first publish held jarvis/inbox.json back (that name is on the private list), so the live Send had no inbox:
# the topic file must be one the publish keeps (tools/site_privacy.private_file says None for it, by name and by content).
try:
    sys.path.insert(0, ROOT)
    from tools import site_privacy as _SP
    _rel = "jarvis/fixit_feed.json"
    _why = _SP.private_file(_rel, open(os.path.join(ROOT, "tools", "web_public", *_rel.split("/")), "rb").read())
    check("e. the topic file publishes: site_privacy keeps tools/web_public/jarvis/fixit_feed.json (not a private name or content)", _why is None, _why)
except Exception as _e:  # noqa: BLE001
    check("e. the topic file publishes: site_privacy keeps tools/web_public/jarvis/fixit_feed.json", False, repr(_e))

passed = sum(results)
print(f"{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
