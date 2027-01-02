"""Build JARVIS Deep for the Claude app (2026-12-20, owner: "Start phase 2 finish Jarvis"; Phase 4 of the JARVIS plan; replaces AETHER).

    python tools/jarvis_deep.py OUT_DIR [--site https://dcondax1-wq.github.io] [--trigger ID] [--offline]

Inside the Claude app an artifact page can ask Claude (`sample`), speak (`tts`), hear (`dictation`) and call the owner's own
connectors (`mcp`) on his own Claude plan, so JARVIS Deep answers big questions with no API bill. That page has no network, so this:
  1. builds the page: tools/jarvis_deep/face/build.py does it when it is there (write(folder, cfg), see tools/jarvis_deep/SEAM.md); until
     then bundles tools/jarvis_deep/**.js with what they import from tools/web_public (renaissance/ren-live.js, jarvis/now.js, connect.js,
     fixit.js, deep-brain.js) into one module (esbuild via npx, ?v= tags stripped; ren-live.js's refresh loop taken out of the copy);
  2. takes a snapshot of the live Olympus model: the public site's own loader (window.REN.load()) in Chromium (--offline: repo copies);
  3. copies today's published data of EVERY dashboard: each page of renaissance/rooms.js -> the JSON files its page and scripts read
     (found from the code, so a new page needs nothing here), masked (tools/site_privacy + street addresses), hidden bots and practice
     samples out, big lists shortened;
  4. writes OUT_DIR/page/: index.html, snapshot.json, know.json (the docs, masked), data/index.json (pages, files, ages), data/find.json
     (one search row per record), data/<file>.json; and OUT_DIR/publish.json = the exact files list + capabilities for the lead.
     The build STOPS if the owner's name, email, handle, an account id or a secret is anywhere in the output.
  --computer [--web-link https://claude.ai/...] writes the second page, JARVIS Desk: JARVIS as an app on his Mac / PC (may use the computer, has no web search; see COMPUTER_PERMISSIONS).
Publish: docs/JARVIS_DEEP.md (declare the capabilities first, then publish_files with publish.json's list). Nothing here touches the bot.
"""
from __future__ import annotations

import glob
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
SRC = os.path.join(ROOT, "tools", "jarvis_deep")
SITE = "https://dcondax1-wq.github.io"
# The site's own public address, whole (never a part of it). It is in the page on purpose: every "open the page" link and the config carry
# it, and anybody who opens the site reads it. Since 12-26 the canaries are words that also match inside it, so the guard looks past exactly
# this host and nothing else: a handle alone, a mail, a GitHub account or repo path, a longer host around it still stop the build.
SITE_HOST = SITE.split("//", 1)[1]
OWN_HOST_RX = re.compile(r"(?<![a-z0-9._@-])" + re.escape(SITE_HOST) + r"(?![a-z0-9_@-]|\.[a-z0-9])", re.I)
# where his orders go ("add a feature to ...", after his yes): the task "JARVIS: feature orders" in the builder's chat, which weighs each one
# (a page is never given send_message; docs/JARVIS_DEEP.md)
TRIGGER = "trig_019xE9Pkqut5Y5C8ec6rkumM"
# the Olympus docs JARVIS can search (most useful first; the rest of docs/*.md smallest first, to the cap)
KNOW_FIRST = ["STATE.md", "STRATEGY.md", "docs/ACCOUNT_RULES.md", "docs/TESTED_AND_REJECTED.md", "docs/OLYMPUS_MAP.md", "docs/WHERE_EVERYTHING_IS.md",
              "docs/DECEMBER_PLAN.md", "docs/MONEY_MACHINE.md", "docs/MONEY_MACHINES.md", "docs/FIRM2_RULES.md", "docs/AGENCY.md", "docs/BUSINESS.md",
              "docs/BOTLIGHT.md", "docs/JARVIS_DEEP.md", "docs/COLD_CALLING_RULES.md", "docs/CONNECT_MONEY.md", "docs/PC_OFF_PLAN.md",
              "docs/AUTO_UPDATE.md", "README.md"]
KNOW_SKIP = {"docs/CLAUDE_REFERENCE.md"}   # the coders' manual (300 KB): not for the owner's questions
KNOW_CAP = 1_400_000
ENTRY = "deep/deep.js"                     # deep.js sits at <web root>/deep/ in the build copy: '../renaissance/x.js' resolves as on the site
OPTIONAL = {"CONNECT": "jarvis/connect.js", "FIXIT": "jarvis/fixit.js"}
IMPORT_RE = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)(['"])(\.{1,2}/[^'"]+?)\1""")
REN_LOOP = "  run(); setInterval(() => { if (!document.hidden) run(); }, REFRESH_MS);\n  document.addEventListener('visibilitychange', () => { if (!document.hidden) run(); });\n"


# the exact declaration the lead must store (docs/JARVIS_DEEP.md explains each line; tests/test_jarvis_deep.py keeps the two in step)
CAPABILITIES = {
    "sample": {"images": True, "webSearch": True},
    "db": {},
    "downloads": True,                     # he saves a made thing as a file (tools/jarvis_deep/make/files.js), only from his tap
    "user": {},
    "tts": {},
    "dictation": {},
    "speech": {},
    "ui": {"claims": "all"},
    "mcp": {"servers": [
        {"server": "Gmail", "tools": ["search_threads", "get_thread", "create_draft"]},
        {"server": "Notion", "tools": ["notion-search", "notion-fetch", "notion-calendar-list-events", "notion-create-pages", "notion-calendar-create-events"]},
        {"server": "Claude Code Remote", "tools": ["fire_trigger"]},
    ]},
}
# The same JARVIS as an app on his Mac / PC (--computer): it may use the computer (tools/jarvis_deep/hands/), and for that reason it cannot search
# the web: "on a page that asks for full access ... the [webSearch] call fails" (the platform's own words, contract 0.2.114). So they are two pages,
# and the permission list is written here and nowhere else: one list on the wrong page would switch his web search off on the phone too.
COMPUTER_PERMISSIONS = ["full-access", "overlay", "shortcuts", "notifications", "menu-bar"]
MANIFEST_RX = re.compile(r"""<script\b[^>]*\bid=["']claude-artifacts-manifest["'][^>]*>.*?</script>\s*""", re.S | re.I)


def capabilities(computer=False):
    """what the lead declares for the page; the computer's page trades web search for the computer"""
    return {**CAPABILITIES, "sample": {"images": True}, "desktop": {}} if computer else CAPABILITIES


def permissions(html, computer=False):
    """the page with exactly the permission list it may have: none for the phone and the browser"""
    html = MANIFEST_RX.sub("", html)
    if computer:
        tag = '<script type="application/json" id="claude-artifacts-manifest">' + json.dumps({"permissions": COMPUTER_PERMISSIONS}, separators=(",", ":")) + "</script>\n"
        html, n = re.subn(r"(<head\b[^>]*>)", lambda m: m.group(1) + tag, html, count=1, flags=re.I)
        assert n, "index.html has no <head>"
    return html


# files a page reads that are not its numbers: sample data, settings, keys to other services, raw bars, 3D geometry
NOT_DATA = re.compile(r"(^|[/_-])(fixture|demo)|-demo|_fixture|status_feed|push_relay|(^|/)worlds_bars|kgraph|sites\.json$|/trainer/|personal|household|fixit_feed|odeon/trades\.json$|(^|/)samples?\.json$", re.I)
FETCHERS = 8                               # dashboard files asked of the site at the same time
FILE_CAP = 90_000                          # one data file beside the page, after shortening
FIND_CAP = 900_000
# pages whose numbers come from the live model (snapshot.json), and what a page cannot show here
LIVE = {"trading", "mffu", "bots", "nq-live", "nq", "nq-accounts", "money", "activity", "today", "nq-payouts"}
NOTES = {"personal": "Private: stays on his phone, not in this copy.", "planner": "His own tasks stay on his phone; only the public plan is here."}
MORE_FILES = {"data": ["nq/hubs/intermarket.json", "nq/hubs/news.json", "nq/hubs/scores.json", "nq/hubs/edge.json"],
              "nq-orderflow": ["nq/hubs/orderflow.json"], "hubs-twins": ["nq/hubs/twins.json"], "portfolio": ["nq/hubs/stock_factors.json"],
              "money": ["money/truth.json"], "planner": ["business/goals.json", "business/decisions.json"], "nq-market": ["nq/brief.json", "nq/weekahead.json"]}
MORE_PAGES = [{"t": "Research list", "d": "Every idea tested: live, lead, rejected", "href": "../clio/", "room": "data", "files": ["research/hub.json"]},
              {"t": "Decisions", "d": "What waits for his yes or no", "href": "../business/", "room": "money", "files": ["business/decisions.json"]}]


def _strip_v(spec):
    return spec.split("?", 1)[0]


def _module_file(rel):
    """where a module of the build copy comes from: deep/** is this folder (deep/mind/x.js = tools/jarvis_deep/mind/x.js), the rest the site"""
    return os.path.join(SRC, *rel.split("/")[1:]) if rel.startswith("deep/") else os.path.join(WEB, *rel.split("/"))


def _copy_tree(tmp, rel, src_text=None, seen=None):
    """copy one module (and what it imports, relative specs only) into tmp, ?v= tags stripped"""
    seen = seen if seen is not None else set()
    if rel in seen:
        return seen
    seen.add(rel)
    text = src_text if src_text is not None else open(_module_file(rel), encoding="utf-8").read()
    text = re.sub(r"""((?:from\s*|import\s*\(\s*|import\s+)['"][^'"?]+)\?v=[^'"]*(['"])""", r"\1\2", text)
    if rel == "renaissance/ren-live.js":
        assert REN_LOOP in text, "ren-live.js changed: update REN_LOOP in tools/jarvis_deep.py"
        text = text.replace(REN_LOOP, "  /* JARVIS Deep: no network in the artifact, so no refresh loop */\n")
    out = os.path.join(tmp, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(text)
    for _, spec in IMPORT_RE.findall(text):
        dep = os.path.normpath(os.path.join(os.path.dirname(rel), _strip_v(spec))).replace(os.sep, "/")
        if not dep.startswith("..") and os.path.isfile(_module_file(dep)):
            _copy_tree(tmp, dep, None, seen)
    return seen


def bundle(tmp):
    have = {k: rel for k, rel in OPTIONAL.items() if os.path.isfile(os.path.join(WEB, rel))}
    mods = "".join(f"import * as {k}_ from '../{rel}';\nexport const {k} = {k}_;\n" if k in have else f"export const {k} = {{}};\n" for k, rel in OPTIONAL.items())
    seen = _copy_tree(tmp, "deep/mods.js", mods)
    _copy_tree(tmp, ENTRY, open(os.path.join(SRC, "deep.js"), encoding="utf-8").read(), seen)
    out = os.path.join(tmp, "bundle.js")
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", os.path.join(tmp, ENTRY), "--bundle", "--format=esm", "--minify", "--target=es2020",
                    f"--outfile={out}", "--log-level=warning"], check=True, cwd=tmp)
    return open(out, encoding="utf-8").read(), sorted(have), sorted(seen)


def face_builder():
    """the page builder of tools/jarvis_deep/face/build.py (one function: write(folder, cfg) -> [module names]), or None while it is not there"""
    f = os.path.join(SRC, "face", "build.py")
    if not os.path.isfile(f):
        return None
    spec = importlib.util.spec_from_file_location("jarvis_face_build", f)
    face = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(face)
    return face


def hub_paths():
    """every JSON file the JARVIS modules read (site paths): all data hubs + the .json names in connect.js / fixit.js"""
    paths = {os.path.relpath(p, WEB).replace(os.sep, "/") for p in glob.glob(os.path.join(WEB, "nq", "hubs", "*.json"))}
    for rel in OPTIONAL.values():
        f = os.path.join(WEB, rel)
        if not os.path.isfile(f):
            continue
        src = open(f, encoding="utf-8").read()
        for lit in re.findall(r"""['"`]([^'"`\s]*?\.json)(?:\?[^'"`]*)?['"`]""", src):
            if "${" in lit or lit.startswith(("http:", "https:")):
                continue
            p = os.path.normpath(os.path.join(os.path.dirname(rel), lit)).replace(os.sep, "/")
            if not p.startswith("..") and os.path.isfile(os.path.join(WEB, p)):
                paths.add(p)
        for pre in re.findall(r"""`([^`$]*?)\$\{[^}]+\}\.json""", src):        # `../nq/hubs/${id}.json`: the whole folder
            d = os.path.normpath(os.path.join(os.path.dirname(rel), pre)).replace(os.sep, "/")
            for p in glob.glob(os.path.join(WEB, d, "*.json")):
                paths.add(os.path.relpath(p, WEB).replace(os.sep, "/"))
    return sorted(p for p in paths if "personal" not in p.lower())   # Personal + Google stay on the phone


def fetch_json(site, rel, timeout=20, from_repo=None):
    """one published file; the repo's copy when the site does not answer (its name then goes into the list from_repo)"""
    try:
        with urllib.request.urlopen(f"{site.rstrip('/')}/{rel}?t={int(time.time() // 60)}", timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - the repo copy is the fallback
        doc = _repo_json(rel)
        if doc is not None and from_repo is not None:
            from_repo.append(rel)
        return doc


def fetch_all(site, rels, offline=False, from_repo=None):
    """[(rel, doc or None)] in the order asked, however the answers come in"""
    rels = list(rels)
    if offline:
        return [(rel, _repo_json(rel)) for rel in rels]
    with ThreadPoolExecutor(FETCHERS) as pool:
        return list(zip(rels, pool.map(lambda rel: fetch_json(site, rel, from_repo=from_repo), rels)))


REN_JS = r"""
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(), p = await b.newPage(); await p.goto(process.argv[2] + '/renaissance/more.html', { waitUntil: 'load', timeout: 60000 });
  await p.waitForFunction('window.REN && window.REN.load', null, { timeout: 30000 });
  process.stdout.write(await p.evaluate(async () => { const r = await window.REN.load(); r.bars = []; return JSON.stringify(r); })); await b.close(); })().catch((e) => { console.error(String(e)); process.exit(1); });
"""


def snapshot(site, offline=False):
    if not offline:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "ren.cjs")
            open(f, "w", encoding="utf-8").write(REN_JS)
            r = subprocess.run(["node", f, site.rstrip("/")], capture_output=True, text=True, timeout=150)
        if r.returncode == 0 and r.stdout.startswith("{"):
            return {"t": int(time.time()), "raw": json.loads(r.stdout)}
        print("the site's loader did not run here, so the repo's copies are used:", r.stderr.strip()[-200:])
    raw = {k: None for k in ("home", "lite", "money", "dec", "news", "off", "board")}
    for k, rel in (("home", "home.json"), ("money", "money/truth.json"), ("dec", "business/decisions.json"), ("news", "nq/news_week.json"),
                   ("off", "pc_off.json"), ("board", "board/board.json")):
        raw[k] = _repo_json(rel) if offline else fetch_json(site, rel)
    raw["bars"] = []
    return {"t": int(time.time()), "raw": raw}


def _repo_json(rel):
    try:
        return json.load(open(os.path.join(WEB, rel), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ every dashboard's data
def rooms():
    src = open(os.path.join(WEB, "renaissance", "rooms.js"), encoding="utf-8").read()
    return json.loads(re.search(r"/\*ROOMS\*/(.*?)/\*END ROOMS\*/", src, re.S).group(1))


def page_files(html):
    """the published JSON files a page reads: every .json name in the page and the scripts it loads (relative to the script or the page)"""
    found, seen = [], set()
    join = lambda base, x: os.path.normpath(os.path.join(os.path.dirname(base), re.split(r"[?#]", x)[0])).replace(os.sep, "/")   # noqa: E731

    def walk(rel, depth):
        p = os.path.join(WEB, rel)
        if rel in seen or rel.startswith("..") or depth > 4 or not os.path.isfile(p):
            return
        seen.add(rel)
        t = open(p, encoding="utf-8", errors="ignore").read()
        for m in re.findall(r"""['"`(]([^'"`\s()$]*?\.json)(?:\?[^'"`]*)?['"`]""", t):
            for base in (rel, html):
                q = join(base, m)
                if not q.startswith("..") and os.path.isfile(os.path.join(WEB, q)):
                    if q not in found:
                        found.append(q)
                    break
        deps = re.findall(r"""(?:from|import)\s*\(?\s*['"](\.[^'"]+)""", t)
        if rel.endswith(".html"):
            deps = re.findall(r"""<script[^>]+src=["']([^"':]+)["']""", t) + deps
        for d in deps:
            walk(join(rel, d), depth + 1)
    walk(html, 0)
    return found


def file_time(doc):
    """(epoch or None, the file's own words) from the file's own stamp; a date without a clock counts as noon New York"""
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    if not isinstance(doc, dict):
        return None, ""
    pc = doc.get("pc") if isinstance(doc.get("pc"), dict) else {}
    vals = [pc.get("t")] if doc.get("kind") == "olympus-board" else []
    vals += [doc.get(k) for k in ("asof", "as_of", "asof_et", "built_at", "built", "generated", "updated", "made", "t", "built_t", "through", "date", "day")]
    words = ""
    for v in vals:
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 1e9:
            return int(v / 1000 if v > 1e12 else v), ""
        if not isinstance(v, str) or not v.strip():
            continue
        m = re.match(r"(20\d\d-\d\d-\d\d)(?:[T ](\d\d:\d\d)(?::\d\d(?:\.\d+)?)?\s*(Z|UTC|ET|[+-]\d\d:?\d\d)?)?", v.strip())
        if not m:
            words = words or v.strip()[:60]
            continue
        d = datetime.strptime(m.group(1) + " " + (m.group(2) or "12:00"), "%Y-%m-%d %H:%M")
        z = m.group(3)
        if z in ("Z", "UTC"):
            d = d.replace(tzinfo=timezone.utc)
        elif z and z != "ET":
            d = datetime.strptime(d.strftime("%Y-%m-%d %H:%M") + z.replace(":", ""), "%Y-%m-%d %H:%M%z")
        else:
            d = d.replace(tzinfo=ny)
        return int(d.timestamp()), ""
    return None, words


def shorten(doc, cap=FILE_CAP):
    """a big file made small: the longest lists keep their newest (dated, oldest first) or first rows; returns (doc, was it cut)"""
    size = lambda o: len(json.dumps(o, separators=(",", ":"), ensure_ascii=False))   # noqa: E731
    if size(doc) <= cap:
        return doc, False

    def cut(o, n, s):
        if isinstance(o, dict):
            return {k: cut(v, n, s) for k, v in o.items()}
        if isinstance(o, list):
            first = lambda x: str(x[0] if isinstance(x, list) and x else (x.get("date") or x.get("day") or x.get("d") or x.get("t") or "") if isinstance(x, dict) else "")   # noqa: E731
            keep = o if len(o) <= n else (o[-n:] if first(o[0]) and first(o[0]) < first(o[-1]) else o[:n])
            return [cut(v, n, s) for v in keep]
        return o if not isinstance(o, str) or len(o) <= s else o[:s - 1] + "\u2026"
    for n, s in ((400, 1200), (250, 900), (150, 600), (90, 400), (50, 300), (30, 240), (18, 200), (10, 160), (5, 120)):
        out = cut(doc, n, s)
        if size(out) <= cap:
            return out, True
    return None, True


def find_rows(rel, doc, cap=400):
    """search rows: one per record (its plain values together), at most cap a file"""
    rows = []

    def line(o):
        return "; ".join(f"{k}: {v}" for k, v in o.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool) and v != "")

    def go(o, path, depth):
        if len(rows) >= cap or depth > 6:
            return
        if isinstance(o, dict):
            t = line(o)
            if len(t) > 11:
                rows.append({"d": rel, "h": path or ".", "x": t[:420]})
            for k, v in o.items():
                if isinstance(v, (dict, list)):
                    go(v, f"{path}.{k}" if path else str(k), depth + 1)
        elif isinstance(o, list):
            if o and all(isinstance(x, str) for x in o):
                rows.append({"d": rel, "h": path, "x": " | ".join(o)[:420]})
                return
            for i, v in enumerate(o):
                if isinstance(v, list) and any(isinstance(x, str) and len(x) > 11 for x in v):
                    rows.append({"d": rel, "h": f"{path}[{i}]", "x": " | ".join(str(x) for x in v if isinstance(x, (str, int, float)))[:420]})
                elif isinstance(v, dict):
                    go(v, f"{path}[{i}]", depth + 1)
    go(doc, "", 0)
    return rows[:cap]


def _extra_masks():
    sys.path.insert(0, ROOT)
    from tools import site_privacy as sp
    can = sp.canaries(git=True)
    extra = [v for _, v in can]
    return sp, can, extra + [v.split("@")[0] for v in extra if "@" in v and len(v.split("@")[0]) >= 6]   # an email's user part is an old handle


def _no_hidden(o):
    """a sentence, a list item or a key that still names a hidden bot goes"""
    if isinstance(o, dict):
        return {k: _no_hidden(v) for k, v in o.items() if not re.search("blitz", str(k), re.I)}
    if isinstance(o, list):
        return [_no_hidden(v) for v in o if not (isinstance(v, str) and re.search("blitz", v, re.I))]
    if isinstance(o, str) and re.search("blitz", o, re.I):
        return " ".join(x for x in re.split(r"(?<=[.!?;])\s+", o) if not re.search("blitz", x, re.I))
    return o


def practice(doc):
    """made-up records, never shown as facts: the file is marked sample / demo, or it is only a list of records that each are
    (agency/factory/samples.json: nine invented clients with invented streets and phones, to try the site maker with)"""
    mark = lambda o: isinstance(o, dict) and (o.get("sample") is True or o.get("demo") is True)   # noqa: E731
    if mark(doc):
        return True
    parts = list(doc.values()) if isinstance(doc, dict) else [doc]
    rows = [x for p in parts if isinstance(p, list) for x in p]
    return bool(rows) and all(mark(x) for x in rows) and not any(isinstance(p, dict) for p in parts)


def _site_back(text, cut):
    """the masks also cut the handle out of the site's own public address and leave a dead link; exactly that (cut = what they make of
    SITE_HOST) becomes the address again"""
    return text.replace(cut, SITE_HOST) if cut != SITE_HOST else text


def clean_doc(rel, doc, sp, extra):
    """one file for the copy: hidden bots out, the site's privacy masks, and every street address masked (JARVIS needs none of them)"""
    def last(o):
        if isinstance(o, dict):
            return {last(k) if isinstance(k, str) else k: last(v) for k, v in o.items()}
        if isinstance(o, list):
            return [last(v) for v in o]
        return _site_back(sp.STREET_RX.sub("<address>", o), cut) if isinstance(o, str) else o
    cut = sp.clean_string(SITE_HOST, extra)
    return last(_no_hidden(sp.clean_obj(sp.hide_bots_doc(rel, doc), extra)))


def dashboards(site, offline=False, t=None, from_repo=None):
    """(index, {rel: doc}, find rows): every page of rooms.js with its files"""
    sp, _can, extra = _extra_masks()
    t = t or int(time.time())
    pages, want = [], list(hub_paths())
    items = [(r["id"], it) for r in rooms() for it in r["items"]] + [(p["room"], p) for p in MORE_PAGES]
    used = set()
    for room, it in items:
        rel, _, frag = os.path.normpath(os.path.join("renaissance", it["href"].split("#")[0])).replace(os.sep, "/"), "", it["href"].partition("#")[2]
        html = rel if rel.endswith(".html") else rel + "/index.html"
        pid = re.sub(r"^renaissance-", "", re.sub(r"(/index)?\.html$", "", html).replace("/", "-")) + ("-" + frag if frag else "")
        pid = "jarvis" if pid == "more" else pid
        if pid in used:                                       # Agency (its card page) and Agency HQ (the folder): the second goes by its name
            pid = re.sub(r"[^a-z0-9]+", "-", it["t"].lower()).strip("-")
        assert pid not in used, pid
        used.add(pid)
        files = it.get("files") or (MORE_FILES.get("planner" if room == "planner" else pid, []) + page_files(html))
        # its own numbers first; files every page loads (the planned PC-off days) last
        files = sorted(dict.fromkeys(f for f in files if not NOT_DATA.search(f)), key=lambda f: f == "pc_off.json")
        d = {"id": pid, "room": room, "t": it["t"], "d": it["d"], "url": site.rstrip("/") + "/" + rel + ("/" if not rel.endswith(".html") else "") + ("#" + frag if frag else ""),
             "files": [] if room == "personal" else files}
        if pid in LIVE:
            d["live"] = True
        if room in NOTES:
            d["note"] = NOTES[room]
        pages.append(d)
        want += d["files"]
    docs, meta, rows = {}, {}, []
    for rel, raw in fetch_all(site, (x for x in dict.fromkeys(want) if not NOT_DATA.search(x)), offline, from_repo):
        if raw is None or practice(raw) or sp.private_file(rel, json.dumps(raw).encode("utf-8")):    # practice: nq/strategies.json on 12-25
            continue
        ft, words = file_time(raw)
        doc, was_cut = shorten(clean_doc(rel, raw, sp, extra))
        if doc is None:
            continue
        docs[rel] = doc
        meta[rel] = {"src": "data/" + rel.replace("/", "__"), **({"t": min(ft, t)} if ft else {}), **({"asof": words} if words else {}), **({"cut": True} if was_cut else {})}
        rows += find_rows(rel, doc)
    for d in pages:
        d["files"] = [f for f in d["files"] if f in docs]
    size = 0
    keep = []
    for r in rows:
        size += len(json.dumps(r, ensure_ascii=False)) + 2
        if size > FIND_CAP:
            break
        keep.append(r)
    return {"t": t, "site": site, "dashboards": pages, "files": meta}, docs, keep


CODE_EXT = (".html", ".js", ".mjs", ".css")


def guard(folder):
    """the last look: nothing private in any file of the output; returns the findings (masked)"""
    sp, can, extra = _extra_masks()
    bad = []
    for base, dirs, files in os.walk(folder):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(base, f)
            rel = os.path.relpath(p, folder).replace(os.sep, "/")
            ext = os.path.splitext(f)[1].lower()
            # only the site's own public address is looked past (see SITE_HOST); blanked at the same length, so places stay right
            text = OWN_HOST_RX.sub(lambda m: "~" * len(m.group(0)), open(p, "rb").read().decode("utf-8", "replace"))
            if ext == ".json":                                # a written-out line break hid the word after it from the word-edge checks
                text = re.sub(r"\\\\|\\[nrt]", lambda m: m.group(0) if m.group(0) == "\\\\" else "  ", text)
            if ext in CODE_EXT:
                # the page's own code, libraries, fonts and pictures: a library author's mail or a number that looks like a ZIP is no data of
                # his. The owner's values, secrets, the alert topic and account ids are looked for here like everywhere else
                bad += [f"{rel}: {x}" for x in sp.scan_text(text, rel, can, binary=True) if x["kind"] != "email"]
                bad += [f"{rel}: {k} {sp.masked(text[a:b])}" for a, b, _p, _d, k in sp.acct_matches(text)]
            else:
                binary = ext in sp.BINARY_EXT
                bad += [f"{rel}: {x}" for x in sp.scan_text(text, rel, can, binary=binary)]
                if not binary and re.search(r"blitz", text, re.I):
                    bad.append(rel + ": a hidden bot is named")
            low = text.lower()
            bad += [f"{rel}: a private value" for v in extra if v and len(v) >= 5 and re.search(r"(?<![a-z0-9])" + re.escape(v.lower()) + r"(?![a-z0-9])", low)]
    return bad


def sections(rel, text, part=6000):
    """split a markdown doc at its headings; long sections in parts"""
    out, head, buf = [], os.path.basename(rel), []

    def flush():
        body = "\n".join(buf).strip()
        for i in range(0, len(body), part):
            out.append({"d": rel, "h": head + (f" (part {i // part + 1})" if len(body) > part else ""), "x": body[i:i + part]})
    for line in text.splitlines():
        m = re.match(r"#{1,4}\s+(.*)", line)
        if m and buf:
            flush()
            buf = []
        if m:
            head = m.group(1).strip()[:120]
        else:
            buf.append(line)
    if buf:
        flush()
    return [s for s in out if s["x"].strip()]


def knowledge(root=ROOT, cap=KNOW_CAP):
    """[{d, h, x}] from the repo's docs, each through the site's privacy masks; a doc that still has a finding is left out"""
    sp, can, extra = _extra_masks()
    rest = []
    for base, dirs, files in os.walk(os.path.join(root, "docs")):
        dirs[:] = [d for d in dirs if d not in ("shots", "omega_assets")]
        for f in files:
            if f.endswith(".md"):
                rel = os.path.relpath(os.path.join(base, f), root).replace(os.sep, "/")
                rest.append((os.path.getsize(os.path.join(root, rel)), rel))
    order = [r for r in KNOW_FIRST if os.path.exists(os.path.join(root, r))] + [r for _, r in sorted(rest) if r not in KNOW_FIRST]
    out, total, left_out = [], 0, []
    cut = sp.clean_string(SITE_HOST, extra)
    for rel in order:
        if rel in KNOW_SKIP or re.search("blitz", rel, re.I):
            continue
        text = _site_back(sp.clean_string(open(os.path.join(root, rel), encoding="utf-8", errors="replace").read(), extra=extra), cut)
        text = "\n".join(x for x in text.split("\n") if not re.search("blitz", x, re.I))
        if sp.scan_text(text, rel, can) or sp.private_file(rel, text.encode("utf-8")):
            left_out.append(rel)
            continue
        if total + len(text) > cap:
            continue
        total += len(text)
        out.extend(sections(rel, text))
    return out, left_out


def page(js, cfg):
    html = open(os.path.join(SRC, "page.html"), encoding="utf-8").read()
    c = json.dumps(cfg, separators=(",", ":")).replace("<", "\\u003c")
    html = re.sub(r"/\*CFG\*/.*?/\*END CFG\*/", lambda m: c, html, count=1, flags=re.S)
    js = js.replace("</script", "<\\/script")
    assert "<!--BUNDLE-->" in html
    head, body = html.replace("<!--BUNDLE-->", f'<script type="module">\n{js}</script>').split("</style>", 1)
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head + "</style></head><body>" + body + "\n</body></html>\n")      # a whole document: published as a file, nothing else says it is UTF-8


def lines_json(rows):
    """one JSON array, one record per line (the artifact guide's form for data beside a page)"""
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") for r in rows) + "\n]\n"


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d   # noqa: E731
    out = a[0] if a and not a[0].startswith("--") else "."
    site, offline, computer = opt("--site", SITE), "--offline" in a, "--computer" in a
    link = opt("--web-link", "")                              # the other JARVIS, the one that can search: one door to it on the computer's page
    if link and not re.fullmatch(r"https://claude\.ai/[\w/-]+", link):
        print("STOPPED: --web-link must be the address of the other JARVIS (https://claude.ai/...)")
        return 2
    face, js, have = face_builder(), "", []
    if face is None:                                          # today's page: page.html + one bundle of deep.js
        tmp = tempfile.mkdtemp(prefix="jarvis-deep-")
        try:
            js, have, _mods = bundle(tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    snap = snapshot(site, offline)
    sp, _can, extra = _extra_masks()
    snap["raw"] = clean_doc("snapshot.json", snap["raw"], sp, extra)
    from_repo = []
    index, docs, rows = dashboards(site, offline, snap["t"], from_repo)
    know, left_out = knowledge()
    cfg = {"trigger": opt("--trigger", TRIGGER), "built": snap["t"], "site": site, **({"computer": True} if computer else {}), **({"webLink": link} if computer and link else {})}
    folder = os.path.join(out, "page")
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(os.path.join(folder, "data"))
    w = lambda rel, text: open(os.path.join(folder, rel), "w", encoding="utf-8").write(text)   # noqa: E731
    one = lambda o: json.dumps(o, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")   # noqa: E731
    if face is None:
        w("index.html", page(js, cfg))
    else:                                                     # index.html and its extra files (face3d.js)
        have = list(face.write(folder, cfg) or [])
        assert os.path.isfile(os.path.join(folder, "index.html")), "tools/jarvis_deep/face/build.py wrote no index.html"
    w("index.html", permissions(open(os.path.join(folder, "index.html"), encoding="utf-8").read(), computer))
    w("snapshot.json", one(snap))
    w("know.json", lines_json(know))
    w("data/index.json", one(index))
    w("data/find.json", lines_json(rows))
    for rel, doc in docs.items():
        w(index["files"][rel]["src"], one(doc))
    bad = guard(folder)
    if bad:
        print("STOPPED: private text in the output, nothing to publish:\n  " + "\n  ".join(bad[:20]))
        shutil.rmtree(folder, ignore_errors=True)
        if os.path.isfile(os.path.join(out, "publish.json")):     # an earlier build's list would point at files that are gone
            os.remove(os.path.join(out, "publish.json"))
        return 1
    files = sorted(os.path.relpath(os.path.join(b, f), folder).replace(os.sep, "/") for b, _d, F in os.walk(folder) for f in F)
    json.dump({"title": "JARVIS Desk" if computer else "JARVIS Deep", "icon": "Agent", "mode": "replace", "capabilities": capabilities(computer),
               "files": [{"as": f, "path": os.path.abspath(os.path.join(folder, f))} for f in files]}, open(os.path.join(out, "publish.json"), "w", encoding="utf-8"), indent=1)
    kb = lambda f: os.path.getsize(os.path.join(folder, f)) // 1024   # noqa: E731
    raw = snap["raw"] or {}
    old = [f for f in from_repo if f in docs]                  # (a file the site holds back on purpose is dropped here as well)
    how = " (repo copies)" if offline else f" ({len(old)} from the repo, the site did not answer: {', '.join(old[:5])})" if old else ""
    withf = [d for d in index["dashboards"] if d["files"]]
    print(f"wrote {folder}: {len(files)} files, {sum(kb(f) for f in files)} KB (page {kb('index.html')} KB, modules {', '.join(have) or 'deep brain only'})\n"
          f"  {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(snap['t']))}, PC post {'yes' if raw.get('lite') else 'none'}, home {'yes' if raw.get('home') else 'none'}\n"
          f"  {len(index['dashboards'])} dashboards, {len(withf)} with data files; {len(docs)} data files{how}; {len(rows)} search rows\n"
          f"  know.json: {len({k['d'] for k in know})} docs, {len(know)} sections, left out for privacy {len(left_out)}\n  {'for his computer: hands, no web search' if computer else 'for phone and browser: web search, no hands'}\n  privacy check: clean. Lead: publish with {out}/publish.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
