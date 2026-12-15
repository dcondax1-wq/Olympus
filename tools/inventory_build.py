"""The PERMANENT system inventory of Olympus (owner directive 2026-12-15, ASCENDANCY section 2 "Establish the current truth").

    python tools/inventory_build.py              rebuild docs/SYSTEM_INVENTORY.md + research/inventory/inventory.json
                                                 from the repo + the last saved live facts (offline, ~5 s)
    python tools/inventory_build.py --refresh    first re-read the LIVE truth (the PC's own ntfy posts, GitHub, the live
                                                 site), save the derived facts to research/inventory/facts.json, then rebuild
    python tools/inventory_build.py --check      exit 1 when the saved inventory.json misses an item the code now has
                                                 (a new route / bot / Windows task / cloud workflow ...): the same check as
                                                 tests/test_inventory.py

What it covers (one section each): dashboard routes (phone site apps + Renaissance tabs + the PC dashboard's API routes),
trading bots, strategies + members, accounts, deployed versions, data sources, stores, Windows scheduled tasks, other PC
components, cloud jobs (Claude scheduled tasks + GitHub Actions), research experiments, API integrations, unfinished work,
automated tests, known infrastructure failures.

Every item gets ONE class with its evidence:
    Operational             seen working by a live source (the PC's posts, the live site, a scheduler's last run)
    Deployed                on the machine that runs it (PC code version / live site) but not seen working
    Tested                  in the repo with an automated test wired into tests/run_area.py or smoke
    Implemented             code exists, no test and no deploy proof
    Blocked                 cannot work today, with the blocker named
    Unverified              no evidence either way
    Requires authorization  built, OFF until the owner says yes / types the phrase / does a hands-only step

Truth rules: the repo is never assumed to match the PC (the PC's code version is read from its own post, ck.up.v); a page is
never 'Operational' because its HTML exists; account facts come from the PC's posts, not old briefs.
Sources it reads: docs/OLYMPUS_MAP.md's catalog (tools/web_public/olympus/gate-catalog.js via node), STATE.md,
tests/run_area.py, tools/task_audit.py, scripts/, tools/bat/, engine/, server.py, .github/workflows/,
research/inventory/curated.json (hand-checked facts), research/inventory/cloud_jobs.json (Claude scheduled tasks; Claude
refreshes it with the list_triggers tool), research/inventory/facts.json (live facts, --refresh).
Privacy (public repo): lane names only, account ids masked (tools/feed_archive scrub), no balances history, no fills; the
hidden paper bot's name is replaced by 'hidden-bot' everywhere (engine/hidden_bots.BOTS). Stdlib only; never posts, never
arms, never touches a live file.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

INV_DIR = os.path.join(ROOT, "research", "inventory")
OUT_JSON = os.path.join(INV_DIR, "inventory.json")
OUT_MD = os.path.join(ROOT, "docs", "SYSTEM_INVENTORY.md")
CURATED = os.path.join(INV_DIR, "curated.json")
FACTS = os.path.join(INV_DIR, "facts.json")
CLOUD = os.path.join(INV_DIR, "cloud_jobs.json")
WEB = os.path.join(ROOT, "tools", "web_public")
SITE = "https://dcondax1-wq.github.io/"
GH_REPO = "dcondax1-wq/olympus"

CLASSES = ("Operational", "Deployed", "Tested", "Implemented", "Blocked", "Unverified", "Requires authorization")
SECTIONS = [
    ("route", "Dashboard routes"), ("bot", "Trading bots"), ("strategy", "Strategies and members"), ("account", "Accounts"),
    ("version", "Deployed software versions"), ("data", "Data sources"), ("store", "Databases and stores"),
    ("task", "Windows scheduled tasks"), ("pc", "Other PC components (apps, processes, settings)"),
    ("cloud", "Cloud workers and scheduled cloud jobs"), ("research", "Research experiments"),
    ("integration", "API integrations"), ("unfinished", "Unfinished features"), ("test", "Automated tests"),
    ("failure", "Known infrastructure failures"),
]
# the kinds a new code item must never skip (tests/test_inventory.py): routes, bots, Windows tasks, cloud workflows
GUARDED = ("route", "bot", "task", "cloud")


# ------------------------------------------------------------------------------------------------ helpers
def _read(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return default


def _json(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _rel(p: str) -> str:
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def _hidden_names() -> list:
    try:
        from engine import hidden_bots
        return sorted({str(k).lower() for k in hidden_bots.BOTS})
    except Exception:
        return []


HIDDEN = _hidden_names()
_HRX = re.compile("|".join(re.escape(h) for h in HIDDEN), re.I) if HIDDEN else None


def scrub(obj):
    """The hidden bot's name -> 'hidden-bot' in every string (and dict key) of obj."""
    if _HRX is None:
        return obj
    if isinstance(obj, str):
        return _HRX.sub("hidden-bot", obj)
    if isinstance(obj, list):
        return [scrub(x) for x in obj]
    if isinstance(obj, dict):
        return {scrub(k): scrub(v) for k, v in obj.items()}
    return obj


def item(kind: str, iid: str, name: str, cls: str, evidence: list, **kw) -> dict:
    assert cls in CLASSES, cls
    d = {"id": iid, "kind": kind, "name": name, "class": cls, "evidence": [e for e in evidence if e]}
    d.update({k: v for k, v in kw.items() if v not in (None, "", [], {})})
    return d


def _age(t, now) -> str:
    if not t:
        return "?"
    s = max(0, now - float(t))
    return f"{int(s // 60)} min" if s < 7200 else (f"{s / 3600:.1f} h" if s < 172800 else f"{s / 86400:.0f} days")


def _et(t) -> str:
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.fromtimestamp(float(t), ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M ET")
    except Exception:
        return dt.datetime.utcfromtimestamp(float(t)).strftime("%Y-%m-%d %H:%M UTC")


class TestIndex:
    """Which test files mention a string (one read of tests/)."""

    def __init__(self):
        self.files = {}
        for p in sorted(glob.glob(os.path.join(ROOT, "tests", "test_*.py"))):
            self.files[os.path.basename(p)[:-3]] = _read(p, "") or ""
        self.areas = self._areas()
        self.smoke = self._smoke()

    def _areas(self) -> dict:
        try:
            import importlib
            m = importlib.import_module("tests.run_area")
            out = {}
            for area, mods in m.AREAS.items():
                for mod in mods:
                    out.setdefault("test_" + mod if not mod.startswith("test_") else mod, []).append(area)
            return out
        except Exception:
            return {}

    def _smoke(self) -> set:
        src = _read(os.path.join(ROOT, "tests", "smoke.py"), "") or ""
        return set(re.findall(r"\b(test_\w+)\b", src))

    def wired(self, name: str) -> bool:
        return name in self.areas or name in self.smoke

    def mention(self, needle, limit: int = 3) -> list:
        needles = [needle] if isinstance(needle, str) else list(needle)
        hits = [n for n, s in self.files.items() if self.wired(n) and any(x in s for x in needles)]
        return hits[:limit]


# ------------------------------------------------------------------------------------------------ discovery (offline)
def catalog() -> dict:
    """The Olympus catalog (gate-catalog.js) as JSON via node; {} without node."""
    js = ("const g=require(process.argv[1]);const G=g.OLYMPUS_GATE||g;"
          "process.stdout.write(JSON.stringify({apps:G.apps,spots:G.spots,arenas:G.arenas.map(a=>({id:a.id,name:a.name})),"
          "REPLACE:G.REPLACE,ARCHIVED:G.ARCHIVED,ARCHIVE_INTO:G.ARCHIVE_INTO}))")
    try:
        out = subprocess.run(["node", "-e", js, os.path.join(WEB, "olympus", "gate-catalog.js")], capture_output=True,
                             text=True, timeout=30)
        return json.loads(out.stdout) if out.returncode == 0 else {}
    except Exception:
        return {}


def web_routes() -> list:
    """[(route, dir_or_file, catalog_row|None)]: every app folder with a page, every Renaissance tab page."""
    cat = catalog()
    apps = {a["path"].strip("/").split("/")[0]: a for a in cat.get("apps", []) if a.get("path")}
    out = []
    for d in sorted(os.listdir(WEB)):
        p = os.path.join(WEB, d)
        pages = sorted(glob.glob(os.path.join(p, "*.html"))) if os.path.isdir(p) else []
        if pages:
            # a folder without index.html has no folder URL: its route is its first page
            r = d + "/" if os.path.exists(os.path.join(p, "index.html")) else d + "/" + os.path.basename(pages[0])
            out.append((r, _rel(p), apps.get(d)))
    for p in sorted(glob.glob(os.path.join(WEB, "renaissance", "*.html"))):
        b = os.path.basename(p)
        if not b.startswith("_"):
            out.append(("renaissance/" + b, _rel(p), None))
    out.append(("/", _rel(os.path.join(WEB, "index.html")), None))
    return out, cat


API_RX = re.compile(r"@(?:app|router|r|api)\.(get|post|put|delete|patch|api_route)\(\s*[\"']([^\"']+)[\"']")


def api_routes() -> list:
    """[(METHOD, path, file)] from server.py + engine/*.py route decorators (the PC dashboard / bot API)."""
    out = []
    for p in [os.path.join(ROOT, "server.py")] + sorted(glob.glob(os.path.join(ROOT, "engine", "*.py"))):
        src = _read(p, "") or ""
        for m, path in API_RX.findall(src):
            out.append((m.upper().replace("API_ROUTE", "ANY"), path, _rel(p)))
    return sorted(set(out))


def bot_modules() -> list:
    """Every engine module that can send an order: adapter.send( (NinjaTrader) or Kalshi's portfolio/orders."""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "engine", "*.py"))):
        src = _read(p, "") or ""
        if re.search(r"adapter\.send\(", src) or "portfolio/orders" in src:
            out.append(_rel(p))
    return out


TASK_RX = re.compile(r"\$\w*Task(?:Name)?\s*=\s*'([A-Za-z][A-Za-z0-9 _-]{3,40})'")


def windows_tasks() -> dict:
    """{task name: where it is made}: tools/task_audit.OUR_TASKS + every $...Task = '<name>' in scripts/ and tools/bat/."""
    out = {}
    try:
        from tools import task_audit
        out.update({k: v for k, v in task_audit.OUR_TASKS.items()})
    except Exception:
        pass
    for p in sorted(glob.glob(os.path.join(ROOT, "scripts", "*.ps1")) + glob.glob(os.path.join(ROOT, "tools", "bat", "*.bat"))):
        src = _read(p, "") or ""
        if "ScheduledTask" not in src and "schtasks" not in src.lower():
            continue
        for n in TASK_RX.findall(src):
            out.setdefault(n, _rel(p))
    return out


def gh_workflows() -> list:
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        src = _read(p, "") or ""
        crons = re.findall(r"cron:\s*\"([^\"]+)\"", src)
        out.append((os.path.basename(p)[:-4], _rel(p), crons))
    return out


def ninjascripts() -> list:
    return [_rel(p) for p in sorted(glob.glob(os.path.join(ROOT, "ninjatrader", "*.cs")))]


def discover_ids() -> dict:
    """{kind: set(ids)} of the GUARDED kinds, offline: what tests/test_inventory.py checks against inventory.json."""
    routes, _ = web_routes()
    ids = {"route": {"web:" + r for r, _, _ in routes} | {f"api:{m} {p}" for m, p, _ in api_routes()},
           "bot": {"bot:" + m for m in bot_modules()},
           "task": {"task:" + n for n in windows_tasks()},
           "cloud": {"gha:" + n for n, _, _ in gh_workflows()}}
    return {k: {scrub(x) for x in v} for k, v in ids.items()}


# ------------------------------------------------------------------------------------------------ live facts (--refresh)
def _gh(path: str, jq: str | None = None, timeout: int = 60):
    cmd = ["gh", "api", path] + (["--jq", jq] if jq else [])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        return None, str(e)
    if r.returncode != 0:
        return None, (r.stderr or r.stdout).strip()[:200]
    return r.stdout, None


def _pc_facts(rows: list) -> dict:
    """Derived facts from the PC's scrubbed posts (newest first wins). No fills, no ids."""
    lives = [r for r in rows if r.get("kind") == "le-live" and isinstance(r.get("msg"), dict)]
    exts = [r for r in rows if r.get("kind") == "le-live-ext" and isinstance(r.get("msg"), dict)]
    if not lives:
        return {"error": "no le-live post in the window"}
    m = lives[-1]["msg"]
    rep = m.get("reporter") or {}
    ag = rep.get("ag") or {}
    f = {"posts": len(rows), "first_t": rows[0].get("time"), "last_t": lives[-1].get("time"),
         "post_keys": sorted(m.keys()), "verdict": (m.get("pc_verdict") or {}).get("code"),
         "verdict_reason": (m.get("pc_verdict") or {}).get("reason"), "server": rep.get("server"), "nt": rep.get("nt"),
         "mode": rep.get("mode"), "problems": rep.get("problems"), "argus": ag.get("s"),
         "warnings": [w for w in str(ag.get("w") or "").split(",") if w], "armed": m.get("ar"),
         "late": [h[2] for h in ((m.get("ab") or {}).get("h") or []) if isinstance(h, list) and len(h) > 2][:3],
         "nt_accounts": [[a[0], a[4] if len(a) > 4 else None] for a in ((m.get("nt") or {}).get("a") or [])
                         if isinstance(a, list) and a]}
    b = (m.get("board") or {})
    f["board"] = {k: {kk: v.get(kk) for kk in ("name", "plan", "status", "balance", "profit", "room", "to_target")}
                  for k, v in b.items() if isinstance(v, dict) and v.get("plan")}
    for e in reversed(exts):
        x = (e["msg"].get("x") or {})
        ck = x.get("ck")
        if isinstance(ck, dict) and "code_version" not in f:
            f["code_version"] = (ck.get("up") or {}).get("v")
            f["lanes"] = ck.get("pl")
            f["checklist_accounts"] = [a[0] for a in ck.get("acc") or [] if isinstance(a, list)]
            f["need"] = (ck.get("need") or {}).get("k")
            f["need_text"] = (ck.get("need") or {}).get("t")
            og = ck.get("og") or {}
            f["of_lane"] = {k: og.get(k) for k in ("a", "on", "run", "td", "n", "need")}
            f["ticks"] = ck.get("tr")
        brd = x.get("brd")
        if isinstance(brd, dict) and "pc_board_copy" not in f:
            f["pc_board_copy"] = brd.get("ac")
            f["events"] = [[ev[0], ev[1], ev[3][:110]] for ev in brd.get("ev") or [] if isinstance(ev, list) and len(ev) > 3]
    return f


def refresh(feed_dir: str | None = None, branches: bool = True, echo=print) -> dict:
    from tools import feed_archive as fa
    now = time.time()
    facts = {"checked_t": int(now), "checked": _et(now)}
    # 1. the PC's own posts (the authorized source for accounts + the code version)
    rows = []
    try:
        if feed_dir:
            for p in sorted(glob.glob(os.path.join(feed_dir, "*.jsonl.gz")))[-2:]:
                rows += fa.read_day(p)
        else:
            rows = [r for r in (fa.record(x) for x in fa.fetch(since="12h")) if r]
        rows.sort(key=lambda r: r.get("time") or 0)
        facts["pc"] = _pc_facts(rows)
    except Exception as e:
        facts["pc"] = {"error": f"feed: {e}"[:200]}
    echo(f"[pc] {len(rows)} posts, code {facts['pc'].get('code_version')}")
    # 2. GitHub: repo, PC version vs pc, workflows, branches
    out, err = _gh(f"repos/{GH_REPO}", '{d:.default_branch,p:.private}')
    facts["repo"] = json.loads(out) if out else {"error": err}
    out, err = _gh(f"repos/{GH_REPO}/actions/workflows", ".total_count")
    facts["repo"]["workflows_registered"] = int(out) if out else None
    out, err = _gh(f"repos/{GH_REPO}/actions/runs?per_page=1", ".total_count")
    facts["repo"]["action_runs"] = int(out) if out else None
    out, err = _gh(f"repos/{GH_REPO}/commits/pc", '{s:.sha,d:.commit.committer.date,m:(.commit.message|split("\\n")[0])}')
    facts["pc_head"] = json.loads(out) if out else {"error": err}
    v = facts["pc"].get("code_version")
    if v:
        out, err = _gh(f"repos/{GH_REPO}/compare/{v}...pc", '{a:.ahead_by,b:.behind_by,d:.base_commit.commit.committer.date,'
                       's:.base_commit.sha,m:(.base_commit.commit.message|split("\\n")[0])}')
        facts["pc_code"] = json.loads(out) if out else {"error": err}
        # which route files exist + carry each route at the PC's version
        files = sorted({f for _, _, f in api_routes()})
        have = {}
        for fpath in files:
            o, e = _gh(f"repos/{GH_REPO}/contents/{fpath}?ref={v}", ".content")
            if o is None:
                have[fpath] = None
                continue
            import base64
            try:
                src = base64.b64decode(o.strip()).decode("utf-8", "replace")
            except Exception:
                src = ""
            have[fpath] = sorted({p for _, p in API_RX.findall(src)})
        facts["pc_route_files"] = have
    # 3. the live site: version + each route's HTTP status
    def head(u):
        try:
            req = urllib.request.Request(SITE + u, method="GET", headers={"User-Agent": "olympus-inventory/1"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return u, r.status, (r.read(200000).decode("utf-8", "replace") if u == "sw.js" else "")
        except urllib.error.HTTPError as e:
            return u, e.code, ""
        except Exception:
            return u, None, ""
    routes, _ = web_routes()
    paths = ["sw.js"] + [r.lstrip("/") for r, _, _ in routes]
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(head, paths))
    sw = next((b for u, s, b in res if u == "sw.js"), "")
    facts["site"] = {"live_version": (re.findall(r"le-public-v\d+", sw) or [None])[0],
                     "status": {u: s for u, s, _ in res if u != "sw.js"}}
    echo(f"[site] {facts['site']['live_version']}, {sum(1 for s in facts['site']['status'].values() if s == 200)} routes 200")
    # 4. branches with commits not in pc (cache by sha: only changed branches are asked again)
    if branches:
        old = (_json(FACTS, {}) or {}).get("branches", {})
        try:
            ls = subprocess.run(["git", "ls-remote", "--heads", "origin"], cwd=ROOT, capture_output=True, text=True,
                                timeout=60).stdout
        except Exception:
            ls = ""
        heads = {ln.split("\trefs/heads/")[1]: ln.split("\t")[0] for ln in ls.splitlines() if "\trefs/heads/" in ln}
        todo = [b for b, s in heads.items() if b != "pc" and (old.get(b) or {}).get("sha") != s]

        def cmp(b):
            o, e = _gh(f"repos/{GH_REPO}/compare/pc...{urllib.parse.quote(b, safe='')}",
                       '{a:.ahead_by,b:.behind_by,d:(.commits[-1].commit.committer.date // .merge_base_commit.commit.committer.date)}',
                       timeout=90)
            return b, (json.loads(o) if o else {"error": (e or "")[:80]})
        new = {b: v for b, v in old.items() if b in heads}
        with cf.ThreadPoolExecutor(8) as ex:
            for b, r in ex.map(cmp, todo):
                r["sha"] = heads[b]
                new[b] = r
        facts["branches"] = new
        echo(f"[branches] {len(heads)} heads, {len(todo)} compared")
    facts["git_heads"] = {"pc_data": None}
    return facts


def _build_list() -> set:
    """The app folders tools/build_web_dashboard.py copies into the site (an app folder missing here never publishes)."""
    src = _read(os.path.join(ROOT, "tools", "build_web_dashboard.py"), "") or ""
    m = re.search(r"for app in \(([^)]*)\):", src)
    return set(re.findall(r"\"(\w+)\"", m.group(1))) if m else set()


def _private_dirs() -> set:
    src = _read(os.path.join(ROOT, "tools", "pc_publish.py"), "") or ""
    m = re.search(r"LITE_EXCLUDE\s*=\s*\(([^)]*)\)", src)
    return {x.strip("/") for x in re.findall(r"\"([^\"]+)\"", m.group(1))} if m else set()


def _linked_from(aid: str, limit: int = 3) -> list:
    """Site pages (outside the folder) that link to <aid>/."""
    out = []
    rx = re.compile(r"""(?:href|src)=["'](?:\.\./|/)?""" + re.escape(aid) + r"/")
    for p in glob.glob(os.path.join(WEB, "*", "*.html")) + glob.glob(os.path.join(WEB, "*.html")):
        if _rel(p).startswith(f"tools/web_public/{aid}/"):
            continue
        if rx.search(_read(p, "") or ""):
            out.append(_rel(p).replace("tools/web_public/", ""))
            if len(out) >= limit:
                break
    return out


def _not_live_reason(aid: str, route: str) -> str:
    if aid in _private_dirs():
        return "not on the public site by design (PC-only: tools/pc_publish.py LITE_EXCLUDE)"
    links = _linked_from(aid)
    if aid not in _build_list():
        if links:
            return f"BROKEN: linked from {', '.join(links)} but never published (folder missing from tools/build_web_dashboard.py's app list)"
        return "not published (folder missing from tools/build_web_dashboard.py's app list; nothing links to it)"
    return f"not on the live site ({route}); " + (f"linked from {', '.join(links)}" if links else "no page links to it")


# ------------------------------------------------------------------------------------------------ build
def build(facts: dict | None = None, now: float | None = None) -> dict:
    now = now or time.time()
    facts = facts if facts is not None else (_json(FACTS, {}) or {})
    cur = _json(CURATED, {}) or {}
    cloud = _json(CLOUD, {}) or {}
    pc = facts.get("pc") or {}
    ti = TestIndex()
    items = []
    pc_v = pc.get("code_version")
    pc_age = _age(pc.get("last_t"), now) if pc.get("last_t") else None
    pc_ev = f"PC post {_et(pc['last_t'])} (code {pc_v})" if pc.get("last_t") else None
    site = facts.get("site") or {}
    live_v = site.get("live_version")
    sw = _read(os.path.join(WEB, "sw.js"), "") or ""
    repo_v = (re.findall(r"le-public-v\d+", sw) or [None])[0]

    # 1. routes ---------------------------------------------------------------------------------------------
    routes, cat = web_routes()
    replace = cat.get("REPLACE") or {}
    archived = set(cat.get("ARCHIVED") or [])
    for r, path, row in routes:
        aid = r.strip("/").split("/")[0]
        st = (site.get("status") or {}).get(r.lstrip("/"))
        tests = ti.mention([f"web_public/{aid}/", f"'{aid}/", f'"{aid}/'] if not r.startswith("renaissance/") else
                           [f"renaissance/{r.split('/')[1]}"])
        ev = [f"live site {SITE}{r.lstrip('/')} HTTP {st} ({site.get('live_version')}, {facts.get('checked')})" if st else
              "live site not checked (run --refresh)"]
        if tests:
            ev.append("tests: " + ", ".join(tests))
        if aid in replace:
            ev.append(f"retired: redirects to {replace[aid]}/ (?stay=1 keeps it)")
        elif aid in archived:
            ev.append("archived app (catalog ARCHIVED)")
        elif row is None and not r.startswith("renaissance/") and r != "/":
            ev.append("not in the Olympus catalog (orphan folder: reachable only by URL)")
        cls = "Deployed" if st == 200 else ("Tested" if tests else "Implemented")
        if st and st >= 400:
            why = _not_live_reason(aid, r)
            ev.append(why)
            if why.startswith("BROKEN"):
                cls = "Blocked"
        ev.append("Operational not claimed: a page is only proven by a browser check of its data, not by its HTML")
        items.append(item("route", "web:" + r, (row or {}).get("label") or (row or {}).get("name") or r, cls, ev, path=path,
                          group=(row or {}).get("hub")))
    prf = facts.get("pc_route_files") or {}
    for m, p, f in api_routes():
        on_pc = prf.get(f)
        tests = ti.mention(p)
        ev = []
        if on_pc is None and f in prf:
            ev.append(f"{f} missing at the PC's code {pc_v}")
            cls = "Implemented"
        elif on_pc is not None:
            if p in on_pc:
                ev.append(f"in {f} at the PC's running code {pc_v}")
                cls = "Deployed"
            else:
                ev.append(f"NOT in {f} at the PC's running code {pc_v} (repo only, waits for the PC update)")
                cls = "Tested" if tests else "Implemented"
        else:
            cls = "Tested" if tests else "Implemented"
            ev.append("PC version not checked (run --refresh)")
        if tests:
            ev.append("tests: " + ", ".join(tests))
        ev.append("the PC dashboard is private (Tailscale / LAN): Operational cannot be checked from the cloud")
        items.append(item("route", f"api:{m} {p}", f"PC API {m} {p}", cls, ev, path=f))

    # 2. bots ------------------------------------------------------------------------------------------------
    lanes = {l[0]: l for l in (pc.get("lanes") or []) if isinstance(l, list) and l}
    armed = pc.get("armed") or {}
    cb = cur.get("bots") or {}
    bot_rows = [(m, cb.get(m, {})) for m in bot_modules()]
    bot_rows += [(b["path"], b) for b in cur.get("extra_bots") or []]
    for mod, info in bot_rows:
        iid = info.get("id") or "bot:" + mod
        ln = lanes.get(info.get("lane")) if info.get("lane") else None
        slots = [s for s in info.get("slots") or []]
        on = [s for s in slots if (armed.get(s) or [0])[0]]
        ev, cls = [], "Implemented"
        b = os.path.basename(mod)[:-3]
        tests = ti.mention([f"engine.{b}", f"engine/{b}.py", f"engine import {b}", f"tools.{b}", f"tools/{b}.py"])
        if tests:
            cls = "Tested"
            ev.append("tests: " + ", ".join(tests))
        if ln:
            ev.append(f"PC lane {ln[0]}: {ln[1]} - {ln[2]} ({pc_ev})")
            if ln[1] == "run":
                cls = "Operational"
            elif ln[1] == "paper":
                cls = "Deployed"
        if slots:
            ev.append(f"armed slots on the PC: {', '.join(on) or 'none'} of {', '.join(slots)} ({pc_ev})")
            if on:
                cls = "Operational"
            missing = [s for s in slots if s not in armed]
            if missing:
                ev.append(f"slot(s) not on the PC: {', '.join(missing)}")
        if mod == "engine/oflive.py" and (pc.get("of_lane") or {}).get("td"):
            cls = "Blocked"
            ev.append(f"PC: order-flow Sim lane '{pc['of_lane']['td']}' (account {pc['of_lane'].get('a')})")
        if info.get("auth") and cls not in ("Operational",):
            cls = "Requires authorization"
            ev.append("needs: " + info["auth"])
        if info.get("switch"):
            ev.append("switch: " + info["switch"])
        items.append(item("bot", iid, info.get("name") or mod, cls, ev, path=mod, money=info.get("money")))

    # 3. strategies + members --------------------------------------------------------------------------------
    for s in cur.get("strategies") or []:
        ln = lanes.get(s.get("lane")) if s.get("lane") else None
        cls = "Operational" if ln and ln[1] == "run" else ("Deployed" if ln else "Implemented")
        if s["id"] in ("strategy:K8", "strategy:ORDERFLOW"):
            cls = "Requires authorization"
        ev = [f"config {s['config']}, doc {s['doc']}", (f"PC lane {ln[0]}: {ln[2]}" if ln else None), "risk: " + s["risk"]]
        items.append(item("strategy", s["id"], s["name"], cls, ev))
    lit = _json(os.path.join(ROOT, "live_model_lit.json"), {}) or {}
    lm = _json(os.path.join(ROOT, "live_model.json"), {}) or {}
    same = {k: lit.get(k) for k in ("model", "params", "sizing")} == {k: lm.get(k) for k in ("model", "params", "sizing")}
    items.append(item("strategy", "strategy:LIT/config", "LIT live config pair (live_model.json + live_model_lit.json)",
                      "Implemented" if same else "Blocked",
                      [f"model {lit.get('model')}, label {lit.get('label')}, locked {lit.get('locked')}",
                       "the two files agree on model / params / sizing" if same else "the two files DIFFER (CLAUDE.md: change together)"]))
    sm = _json(os.path.join(ROOT, "second_model.json"), {}) or {}
    for k, s in sorted((sm.get("strategies") or {}).items()):
        on = bool(s.get("on"))
        cand = bool(s.get("candidate"))
        cls = "Unverified" if cand else ("Operational" if on and "ATLAS" in lanes and lanes["ATLAS"][1] == "run" else "Implemented")
        ev = [f"second_model.json: on={s.get('on')} route={s.get('route')} candidate={cand} kind={s.get('kind')}",
              (s.get("summary") or "")[:160]]
        if cls == "Operational":
            ev.append("runs inside the ATLAS lane (PC lane ATLAS run)")
        items.append(item("strategy", f"member:ATLAS/{k}", f"ATLAS member {s.get('short') or k}: {s.get('label') or k}", cls, ev))

    # 4. accounts --------------------------------------------------------------------------------------------
    roi = _json(os.path.join(WEB, "nq", "roi_ledger.json"), {}) or {}
    biz = _json(os.path.join(WEB, "business", "accounts.json"), {}) or {}
    board_slots = {}
    for a in biz.get("accounts") or []:
        for s in a.get("pc") or []:
            board_slots[s] = a
    ntacc = {a[0]: a[1] for a in pc.get("nt_accounts") or []}
    unmapped = [k for k in ntacc if k.startswith("#")]
    pc_board = pc.get("board") or {}
    for a in roi.get("accounts") or []:
        slot = a.get("pc")
        ev = [f"bought {a.get('bought')} for ${a.get('usd')} ({a.get('plan')}), stage {a.get('stage')} (nq/roi_ledger.json)"]
        bal = ntacc.get(slot)
        is_armed = (armed.get(slot) or armed.get("lit" if slot == "mffu50k_eval" else slot) or [0])[0]
        if slot in ntacc:
            shown = f"${bal:,.0f}" if isinstance(bal, (int, float)) else "?"
            if slot == "atlas":
                shown += " (MFFU sim-funded: profit shown as the balance, from $0)"
            ev.append(f"NinjaTrader balance {shown}, armed {'yes' if is_armed else 'NO'} ({pc_ev})")
            cls = "Operational" if is_armed else "Deployed"
        else:
            cls = "Blocked" if pc else "Unverified"
            ev.append(f"no PC slot '{slot}' in the PC's posts ({pc_ev})")
            if unmapped:
                ev.append(f"NinjaTrader lists {len(unmapped)} account(s) with no bot slot (masked ####): likely this one")
        b = board_slots.get(slot)
        if b is None:
            ev.append("NOT on the board / business/accounts.json")
        elif str(b.get("status") or "").lower() in ("buying", "plan", "planned"):
            ev.append(f"board says '{b.get('status')}' (stale: the PC trades it)" if slot in ntacc else f"board says '{b.get('status')}'")
        items.append(item("account", "account:" + (a.get("lane") or slot), a.get("lane") or slot, cls, ev, slot=slot))
    for k in ntacc:
        if not k.startswith("#") and k not in {a.get("pc") for a in roi.get("accounts") or []}:
            items.append(item("account", "account:pc-only:" + k, f"PC slot {k} (not in the purchase ledger)", "Unverified",
                              [f"NinjaTrader row on the PC ({pc_ev})"]))

    # 5. versions --------------------------------------------------------------------------------------------
    pcc = facts.get("pc_code") or {}
    head = facts.get("pc_head") or {}
    if pc_v:
        ev = [f"PC post ck.up.v = {pc_v} ({pc_ev}): commit {pcc.get('d')} '{pcc.get('m')}'",
              f"branch pc head {str(head.get('s'))[:9]} ({head.get('d')}): the PC is {pcc.get('a')} commits behind"]
        items.append(item("version", "version:pc_bot_code", "PC bot code (what the Windows PC runs)",
                          "Operational" if pcc.get("a") == 0 else "Deployed", ev))
    else:
        items.append(item("version", "version:pc_bot_code", "PC bot code", "Unverified", ["no PC post read (run --refresh)"]))
    items.append(item("version", "version:repo_pc", "Repo branch pc (the PC's update source)", "Implemented",
                      [f"head {str(head.get('s'))[:9]} {head.get('d')}: {head.get('m')}" if head.get("s") else "not checked"]))
    items.append(item("version", "version:site", "Phone site cache version",
                      "Operational" if live_v and live_v == repo_v else ("Deployed" if live_v else "Unverified"),
                      [f"live {SITE}sw.js = {live_v}, repo tools/web_public/sw.js = {repo_v}"]))
    for cs in ninjascripts():
        items.append(item("version", "version:" + cs, f"NinjaScript add-on {os.path.basename(cs)}", "Unverified",
                          ["the PC posts no NinjaScript build id per file; LE_TickRec build id is checked by self-heal on the PC"],
                          path=cs))

    # 6. data sources ----------------------------------------------------------------------------------------
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "*.csv"))):
        last = ""
        try:
            with open(p, "rb") as fh:
                fh.seek(max(0, os.path.getsize(p) - 400))
                last = fh.read().decode("utf-8", "replace").strip().splitlines()[-1][:19]
        except Exception:
            pass
        items.append(item("data", "data:" + _rel(p), os.path.basename(p), "Operational" if last >= "2026-12-0" else "Implemented",
                          [f"last row {last} (repo copy; nightly data_pull keeps it fresh)", "futures only (TradingView / NinjaTrader export)"],
                          path=_rel(p)))
    feed_ok = pc.get("last_t") and now - pc["last_t"] < 3600
    items.append(item("data", "data:ntfy_status", "PC status topic (ntfy, public status_feed.json)",
                      "Operational" if feed_ok else ("Deployed" if pc else "Unverified"),
                      [f"{pc.get('posts')} posts in the last 12 h, newest {pc_age} old at check" if pc else "not checked"]))
    items.append(item("data", "data:nt_live_bars", "NinjaTrader live bars (LE_Feed / LE_BarFeed)",
                      "Operational" if pc.get("nt") and pc.get("verdict") == "TRADING" else "Unverified",
                      [f"PC verdict {pc.get('verdict')}: {pc.get('verdict_reason')}" if pc else None]))
    items.append(item("data", "data:tick_recorder", "Tick recorder days (order-flow study)",
                      "Operational" if pc.get("ticks") else "Unverified",
                      [f"PC checklist tr = {pc.get('ticks')} (days recorded, days needed, on)" if pc.get("ticks") else None]))
    for d, why in (("tv_exports", "TradingView NQ1!/ES1! exports"), ("ltf", "lower-timeframe NQ files"), ("news", "news files"),
                   ("cot", "COT files"), ("pc_live", "PC live copies")):
        if os.path.isdir(os.path.join(ROOT, "data", d)):
            items.append(item("data", "data:data/" + d, why, "Implemented", [f"data/{d}/ ({len(os.listdir(os.path.join(ROOT, 'data', d)))} files)"]))
    items.append(item("data", "data:kalshi_public", "Kalshi public prices / results", "Deployed",
                      ["read by tools/kalshi_cloud.py in the cloud runner jobs kalshi-am / kalshi-pm"]))
    items.append(item("data", "data:econ_calendar", "Economic calendar (faireconomy)", "Implemented", ["data/econ_calendar.json, tools/econ_calendar.py"]))

    # 7. stores ----------------------------------------------------------------------------------------------
    for p in sorted(glob.glob(os.path.join(ROOT, "research", "athena", "*.parquet"))):
        items.append(item("store", "store:" + _rel(p), f"ATHENA market DB table {os.path.basename(p)}", "Implemented",
                          ["parquet built by tools/athena_build.py (cloud)"], path=_rel(p)))
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "*.json")) + glob.glob(os.path.join(ROOT, "data", "*.jsonl"))):
        items.append(item("store", "store:" + _rel(p), os.path.basename(p), "Implemented", ["repo copy"], path=_rel(p)))
    for iid, name, cls, ev in (
            ("store:pc_local_state", "PC private state (data/*.json gitignored: accounts, armed, ledgers, data/pc_report/)", "Operational" if pc else "Unverified",
             ["never in the repo; seen only through the PC's posts"]),
            ("store:vault", "Obsidian / ZEUS Brain vault (vault/)", "Implemented", ["vault/ in the repo, rebuilt by tools/obsidian_brain.py at landings"]),
            ("store:gh_pages", "GitHub Pages site repo (published JSON)", "Operational" if live_v else "Unverified", [f"live {live_v}"]),
            ("store:pc_data_branch", "pc-data branch (PC -> cloud raw day evidence, engine/pc_dock.py)",
             "Blocked" if "pc-data" not in (facts.get("branches") or {}) and facts.get("branches") else "Unverified",
             ["git ls-remote: no pc-data branch on the Olympus remote" if facts.get("branches") and "pc-data" not in facts["branches"] else None]),
            ("store:feed_archive", "PC post archive (tools/feed_archive.py, outside the repo while it is public)", "Implemented",
             ["the hourly health watch keeps it in its scratchpad (cloud)"])):
        items.append(item("store", iid, name, cls, ev))

    # 8. Windows scheduled tasks -----------------------------------------------------------------------------
    for n, where in sorted(windows_tasks().items()):
        ev = [f"made by {where}"]
        cls = "Implemented"
        if n == "OlympusPCReport" and feed_ok:
            cls, ev = "Operational", ev + [f"its posts arrive ({pc.get('posts')} in 12 h, newest {pc_age} old)"]
        elif n == "LiquidityEngine" and pc.get("server"):
            cls, ev = "Operational", ev + [f"bot server answers after sign-in ({pc_ev})"]
        else:
            ev.append("the PC's posts do not list its scheduled tasks: check on the PC with python -X utf8 -m tools.task_audit")
            cls = "Unverified"
        items.append(item("task", "task:" + n, n, cls, ev))

    # 9. other PC components ---------------------------------------------------------------------------------
    warns = set(pc.get("warnings") or [])
    evs = [e for e in (pc.get("events") or [])]
    for c in cur.get("pc_components") or []:
        k = c.get("evidence_key")
        cls, ev = "Unverified", []
        if k == "nt" and pc:
            cls = "Operational" if pc.get("nt") else "Blocked"
            ev.append(f"reporter.nt={pc.get('nt')} ({pc_ev})")
            if pc.get("need") == "nt_auto":
                ev.append("checklist: 'Connect on startup' OFF (a restart does not reconnect)")
        elif k == "server" and pc:
            cls = "Operational" if pc.get("server") else "Blocked"
            ev.append(f"reporter.server={pc.get('server')}, mode {pc.get('mode')} ({pc_ev})")
        elif k == "argus" and pc:
            cls = "Operational" if pc.get("argus") else "Unverified"
            ev.append(f"ARGUS state {pc.get('argus')}, warnings {', '.join(sorted(warns)) or 'none'}")
        elif k == "self_heal":
            bad = [e for e in evs if e[1] == "self_heal"]
            cls = "Blocked" if bad else "Unverified"
            ev += [f"{_et(e[0])}: {e[2]}" for e in bad[:2]]
        elif k in ("onedrive", "nic"):
            cls = "Blocked" if k in warns else "Unverified"
            ev.append(f"ARGUS warning '{k}'" if k in warns else "no ARGUS warning")
        else:
            ev.append("no field in the PC's posts proves it")
        items.append(item("pc", c["id"], c["name"], cls, ev))
    for cs in ninjascripts():
        items.append(item("pc", "win:" + cs, f"NinjaScript {os.path.basename(cs)}", "Unverified",
                          ["compiled inside NinjaTrader on the PC; no per-file build id in the posts"], path=cs))

    # 10. cloud ----------------------------------------------------------------------------------------------
    rp = facts.get("repo") or {}
    for n, p, crons in gh_workflows():
        dead = rp.get("workflows_registered") == 0
        items.append(item("cloud", "gha:" + n, f"GitHub Actions {n}", "Blocked" if dead else "Implemented",
                          [f"{p}, cron {', '.join(crons) or 'on push'}",
                           f"GitHub: {rp.get('workflows_registered')} workflows registered, {rp.get('action_runs')} runs ever; "
                           f"default branch '{rp.get('d')}' has no .github/workflows" if dead else None], path=p))
    for j in cloud.get("jobs") or []:
        last = j.get("last_fired")
        cls = ("Operational" if j.get("enabled") and last and j.get("last_status") == "SUCCEEDED" else
               ("Deployed" if j.get("enabled") else "Implemented"))
        ev = [f"cron '{j.get('cron') or j.get('once')}', enabled {j.get('enabled')}, last fired {last or 'never'} ({j.get('last_status') or '-'})",
              j.get("what"), j.get("note")]
        if not j.get("enabled"):
            ev.append("disabled (replaced by a runner job)" if j.get("replaced") else "disabled")
        items.append(item("cloud", "claude:" + j["name"], "Claude scheduled task: " + j["name"], cls, ev))
    if cloud:
        items.append(item("cloud", "claude:_snapshot", "Claude scheduled-task snapshot", "Implemented",
                          [f"research/inventory/cloud_jobs.json taken {cloud.get('taken')} with list_triggers; refresh it when jobs change"]))

    # 11. research -------------------------------------------------------------------------------------------
    for p in sorted(glob.glob(os.path.join(ROOT, "research", "*"))):
        b = os.path.basename(p)
        if b in ("inventory",) or b.startswith("."):
            continue
        res = [f for f in ("RESULT.md", "SUMMARY.md", "REPORT.md", "README.md", "verdict.json") if os.path.exists(os.path.join(p, f))]
        txt = (_read(os.path.join(p, res[0]), "") if res else (_read(p, "") if os.path.isfile(p) else "")) or ""
        pend = bool(re.search(r"PENDING|TODO|not yet|waits? for", txt[:4000], re.I))
        cls = "Unverified" if pend else ("Tested" if res or os.path.isfile(p) else "Implemented")
        first = next((ln.strip("# ").strip() for ln in txt.splitlines() if ln.strip()), "")[:140]
        items.append(item("research", "research:" + b, b, cls,
                          [("result: " + "research/" + b + "/" + res[0]) if res else ("file" if os.path.isfile(p) else "folder, no RESULT/README"),
                           first or None, "says PENDING / waits for more data" if pend else None]))

    # 12. integrations ---------------------------------------------------------------------------------------
    jobs_ok = any(j.get("enabled") and j.get("last_status") == "SUCCEEDED" for j in cloud.get("jobs") or [])
    for g in cur.get("integrations") or []:
        live = g.get("live")
        cls, ev = "Implemented", [f"code: {g['code']}", f"hosts: {', '.join(g['hosts'])}", g.get("note")]
        if live == "pc_posts" and feed_ok:
            cls = "Operational"
            ev.append(f"PC posts arriving ({pc_age} old)")
        elif live == "pc_nt" and pc.get("nt"):
            cls = "Operational"
            ev.append("PC reports NinjaTrader connected")
        elif live == "pc_version" and pc_v:
            cls = "Operational"
            ev.append(f"the PC updated itself to {pc_v} from GitHub")
        elif live == "site" and live_v:
            cls = "Operational"
            ev.append(f"live site {live_v}")
        elif live == "cloud_jobs" and jobs_ok:
            cls = "Operational"
            ev.append("scheduled tasks fire (cloud_jobs.json)")
        elif g["id"] in ("api:kalshi",):
            cls = "Deployed"
            ev.append("public prices used by the cloud paper runner; live trading API = Requires authorization")
        elif g.get("note") and ("owner" in g["note"] or "unfilled" in g["note"] or "needs" in g["note"]):
            cls = "Requires authorization"
        else:
            c0 = g["code"].split(",")[0].strip()
            cls = "Tested" if ti.mention([c0, c0.replace("/", ".").replace(".py", "")]) else "Unverified"
        items.append(item("integration", g["id"], g["name"], cls, ev))

    # 13. unfinished -----------------------------------------------------------------------------------------
    for u in cur.get("unfinished") or []:
        items.append(item("unfinished", u["id"], u["name"], u["class"], [u["evidence"], "next: " + u["next"]]))
    br = facts.get("branches") or {}
    cutoff = dt.datetime.fromtimestamp(now - 21 * 86400, dt.timezone.utc).strftime("%Y-%m-%d")
    fresh, stale = [], 0
    for b, r in sorted(br.items()):
        if (r.get("a") or 0) > 0:
            if str(r.get("d") or "") >= cutoff:
                fresh.append((b, r))
            else:
                stale += 1
    for b, r in fresh:
        items.append(item("unfinished", "branch:" + b, f"branch {b}: {r['a']} commit(s) not in pc", "Implemented",
                          [f"last commit {str(r.get('d'))[:10]}, behind pc by {r.get('b')}", "on a branch only: not on the PC, not on the site"]))
    if br:
        items.append(item("unfinished", "branch:_stale", f"{stale} older branches (> 21 days) with commits not in pc", "Unverified",
                          ["probably abandoned or replaced; list: research/inventory/facts.json 'branches'"]))

    # 14. tests ----------------------------------------------------------------------------------------------
    red = set(cur.get("known_red_tests") or [])
    for n in sorted(ti.files):
        short = n[5:]
        areas = ti.areas.get(n) or []
        if short in red:
            cls, ev = "Blocked", ["known red (STATE.md lists)"]
        elif areas or n in ti.smoke:
            cls, ev = "Tested", [f"run by area {', '.join(sorted(set(areas)))}" if areas else "run by tests/smoke.py"]
        else:
            cls, ev = "Implemented", ["not in any tests/run_area.py area and not in smoke: no gate runs it"]
        items.append(item("test", "test:" + n, n, cls, ev, path=f"tests/{n}.py"))

    # 15. failures -------------------------------------------------------------------------------------------
    for f in cur.get("failures") or []:
        items.append(item("failure", f["id"], f["name"], f["class"], [f["evidence"], "next: " + f["next"]]))
    for lt in pc.get("late") or []:
        items.append(item("failure", "fail:pc_late:" + str(abs(hash(lt)) % 10 ** 6), "PC late check: " + lt[:90], "Blocked", [pc_ev]))

    items = scrub(items)
    counts = {}
    for it in items:
        counts.setdefault(it["kind"], {}).setdefault(it["class"], 0)
        counts[it["kind"]][it["class"]] += 1
    return {"v": 1, "built": _et(now), "built_t": int(now), "facts_checked": facts.get("checked"),
            "classes": list(CLASSES), "sections": [k for k, _ in SECTIONS], "counts": counts, "items": items}


# ------------------------------------------------------------------------------------------------ markdown
def markdown(inv: dict, facts: dict) -> str:
    pc = facts.get("pc") or {}
    pcc = facts.get("pc_code") or {}
    L = ["# Olympus system inventory", "",
         f"Generated by `python tools/inventory_build.py` ({inv['built']}; live facts {inv.get('facts_checked') or 'never'}). "
         "Do not edit by hand: change the code / `research/inventory/curated.json` and rebuild; `--refresh` re-reads the PC's posts, "
         "GitHub and the live site. `tests/test_inventory.py` fails when a new route, bot, Windows task or cloud workflow has no entry.",
         "", "Classes: **Operational** (seen working by a live source) > **Deployed** (on the machine, not seen working) > **Tested** "
         "(wired test) > **Implemented** (code only); plus **Blocked**, **Unverified**, **Requires authorization**.", "",
         "## The truth in one table", "", "| What | Now |", "|---|---|"]
    if pc.get("code_version"):
        L.append(f"| PC code | `{pc['code_version']}` ({pcc.get('d', '?')[:10]}), **{pcc.get('a')} commits behind `pc`** |")
        L.append(f"| PC | {pc.get('verdict')} · server {pc.get('server')} · NinjaTrader {pc.get('nt')} · ARGUS {pc.get('argus')} "
                 f"(warnings: {', '.join(pc.get('warnings') or []) or 'none'}) |")
        arm = [k for k, v in (pc.get("armed") or {}).items() if v and v[0]]
        L.append(f"| Armed slots | {', '.join(arm)} ({len(arm)}) |")
    site = facts.get("site") or {}
    if site:
        L.append(f"| Phone site | {site.get('live_version')} live; {sum(1 for s in site.get('status', {}).values() if s == 200)} "
                 f"of {len(site.get('status', {}))} routes answer 200 |")
    rp = facts.get("repo") or {}
    if rp:
        L.append(f"| GitHub | default branch `{rp.get('d')}`, private {rp.get('p')}, Actions workflows registered {rp.get('workflows_registered')}, runs {rp.get('action_runs')} |")
    L += ["", "| Section | " + " | ".join(CLASSES) + " | Total |", "|---|" + "---|" * (len(CLASSES) + 1)]
    for k, title in SECTIONS:
        c = inv["counts"].get(k, {})
        L.append(f"| {title} | " + " | ".join(str(c.get(x, "")) for x in CLASSES) + f" | {sum(c.values())} |")
    # the Rapid investigation (owner directive)
    acc = [i for i in inv["items"] if i["kind"] == "account"]
    L += ["", "## Accounts (verified against the PC's own posts)", "", "| Account | Class | Evidence |", "|---|---|---|"]
    for i in acc:
        L.append(f"| {i['name']} | {i['class']} | {'; '.join(i['evidence'])} |")
    L += ["", "**The missing Rapid account:** the purchase ledger lists three Rapid EOD 25K (rapid 11-18, rapid2 12-03, rapid3 12-03). "
          "The PC's posts arm only `rapid` and `rapid2`; NinjaTrader on the PC lists one more account with no bot slot (masked `####`, "
          "no balance). The board still shows a single 'Rapid EOD 25K' as PLAN ONLY. So: two Rapids trade, the board is stale, and "
          "the third Rapid is bought but has no slot on the PC (owner: ADD_ACCOUNT for it, or confirm it was never activated)."]
    for k, title in SECTIONS:
        rows = [i for i in inv["items"] if i["kind"] == k]
        if k == "account" or not rows:
            continue
        L += ["", f"## {title} ({len(rows)})", ""]
        if k in ("test", "research", "store") and len(rows) > 60:
            by = {}
            for i in rows:
                by.setdefault(i["class"], []).append(i)
            L.append("| Class | Count | Examples |")
            L.append("|---|---|---|")
            for c in CLASSES:
                if c in by:
                    L.append(f"| {c} | {len(by[c])} | {', '.join('`' + i['name'] + '`' for i in by[c][:8])}{' ...' if len(by[c]) > 8 else ''} |")
            L.append("")
            L.append(f"Every row with its evidence: `research/inventory/inventory.json` (kind `{k}`).")
            continue
        if k == "route":
            web = [i for i in rows if i["id"].startswith("web:")]
            api = [i for i in rows if i["id"].startswith("api:")]
            L += [f"Phone site: {len(web)} routes; PC API: {len(api)} routes.", "", "| Route | Name | Class | Evidence |", "|---|---|---|---|"]
            for i in web:
                L.append(f"| `{i['id'][4:]}` | {i['name']} | {i['class']} | {'; '.join(i['evidence'][:-1])} |")
            by = {}
            for i in api:
                by.setdefault(i["class"], []).append(i["id"][4:])
            L += ["", "| PC API class | Count | Routes |", "|---|---|---|"]
            for c, v in by.items():
                L.append(f"| {c} | {len(v)} | {', '.join('`' + x + '`' for x in v[:12])}{' ...' if len(v) > 12 else ''} |")
            continue
        L += ["| Item | Class | Evidence |", "|---|---|---|"]
        for i in rows:
            L.append(f"| {i['name']} | {i['class']} | {'; '.join(str(e) for e in i['evidence'])} |")
    return scrub("\n".join(L) + "\n")


# ------------------------------------------------------------------------------------------------ check
def missing(inv: dict | None = None) -> dict:
    """{kind: sorted ids the code has but inventory.json does not}, for the GUARDED kinds."""
    inv = inv if inv is not None else (_json(OUT_JSON, {}) or {})
    have = {i["id"] for i in inv.get("items") or []}
    return {k: sorted(v - have) for k, v in discover_ids().items() if v - have}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="re-read the PC's posts, GitHub and the live site first")
    ap.add_argument("--feed-dir", help="with --refresh: read archived PC posts (tools/feed_archive day files) instead of ntfy")
    ap.add_argument("--no-branches", action="store_true", help="with --refresh: skip the branch comparison")
    ap.add_argument("--check", action="store_true", help="exit 1 when inventory.json misses a code item")
    a = ap.parse_args(argv)
    if a.check:
        m = missing()
        for k, v in m.items():
            print(f"[MISSING] {k}: {', '.join(v[:20])}{' ...' if len(v) > 20 else ''}")
        print("[OK] inventory covers every route / bot / task / cloud workflow" if not m else
              "[FIX] run python tools/inventory_build.py (and add curated facts for a new bot / task)")
        return 1 if m else 0
    facts = _json(FACTS, {}) or {}
    if a.refresh:
        new = refresh(a.feed_dir, branches=not a.no_branches)
        if not a.no_branches or "branches" not in new:
            pass
        new.setdefault("branches", facts.get("branches", {}))
        facts = scrub(new)
        os.makedirs(INV_DIR, exist_ok=True)
        with open(FACTS, "w", encoding="utf-8") as fh:
            json.dump(facts, fh, indent=1, sort_keys=True)
    inv = build(facts)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(inv, fh, indent=1)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(markdown(inv, facts))
    tot = len(inv["items"])
    print(f"[OK] {tot} items -> {_rel(OUT_JSON)} + {_rel(OUT_MD)}")
    for k, title in SECTIONS:
        c = inv["counts"].get(k, {})
        print(f"  {title:45s} " + "  ".join(f"{x[:4]} {c[x]}" for x in CLASSES if x in c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
