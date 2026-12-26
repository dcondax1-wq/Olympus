"""Data, the intelligence sanctuary: the small derived files behind the Olympus, JARVIS and Knowledge hubs (lane d-ops).

    python -X utf8 tools/intel_ops_build.py                    # rebuild tools/web_public/renaissance/intel/data/ops-*.json
    python -X utf8 tools/intel_ops_build.py --git <full.git>   # with a full-history clone (blob:none is enough)
    python -X utf8 tools/intel_ops_build.py --check            # exit 1 when a file is missing, private or malformed

Reads only what the repo already holds; nothing here is typed in as a measurement. Every file says {at, src}. Without a full
git history (this checkout is often shallow) the days already in ops-history.json / ops-auto.json are kept and only newer ones
are added. The site is public: rows with an e-mail, key, account id or a personal matter are dropped, the hidden paper bot is
"the paper scalper". Stdlib only.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass
sys.path.insert(0, os.path.join(ROOT, "tools"))
from mnemosyne import ACCT_FRAG, PERSONAL_RE, PRIVATE_RE  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
OUT = os.path.join(WEB, "renaissance", "intel", "data")
NOW = dt.datetime.now(dt.timezone.utc)
FILES = ("history", "auto", "sources", "integrations", "cost", "health", "jarvis", "vault", "research", "discoveries", "unknown", "lessons")


# ------------------------------------------------------------------------------------------------ helpers
def rj(path, default=None):
    for p in (os.path.join(ROOT, path), os.path.join(WEB, path)):
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    return json.load(fh)
            except (ValueError, OSError):
                return default
    return default


def rt(path):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def clean(s, n=220):
    """One public line: no markdown, the hidden bot renamed, cut on a word."""
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", str(s or ""))
    s = re.sub(r"\*\*|`", "", s)
    s = re.sub(r"(?i)\bblitz\b", "the paper scalper", s)
    s = re.sub(r"(?i)blitz", "scalper", s)
    s = ACCT_FRAG.sub("", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > n:
        s = s[:n].rsplit(" ", 1)[0].rstrip(" ,;:(") + "…"
    return s


LOGIN_RE = re.compile(r"(?i)[a-z0-9]{6,}-(?:wq|coder)\b")          # account names of the owner's repositories


def ok(*parts):
    t = " ".join(str(p or "") for p in parts)
    return not (PRIVATE_RE.search(t) or PERSONAL_RE.search(t) or LOGIN_RE.search(t))


def day_of(iso):
    """The ET day of an ISO commit time (Oct-Mar -5, close enough around the clock change)."""
    t = dt.datetime.fromisoformat(iso)
    return (t.astimezone(dt.timezone.utc) - dt.timedelta(hours=4 if t.date() < dt.date(2026, 11, 1) else 5)).strftime("%Y-%m-%d")


def put(name, obj, src):
    obj = {"v": 1, "at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "src": src, **obj}
    p = os.path.join(OUT, f"ops-{name}.json")
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(f"  ops-{name}.json {os.path.getsize(p) / 1024:.0f} KB")
    return obj


def git(gd, *a):
    base = ["git", "--git-dir", gd] if gd else ["git", "-C", ROOT]
    r = subprocess.run(base + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=100)
    return r.stdout if r.returncode == 0 else ""


# ------------------------------------------------------------------------------------------------ 1. history
AREAS = [("bots", "Bots"), ("trading", "Trading pages"), ("jarvis", "JARVIS"), ("research", "Research"), ("data", "Data"), ("agency", "Agency"),
         ("app", "The app"), ("safety", "Tests and docs")]


def area_of(p):
    if p.startswith("tools/web_public/"):
        r = p[17:]
        if r.startswith("jarvis/") or r.startswith("renaissance/jarvis"):
            return "jarvis"
        if r.startswith("agency/") or r.startswith("renaissance/agency"):
            return "agency"
        if re.match(r"(nq|trading|business|board|kalshi|journal|renaissance/(trading|bots|mffu))", r):
            return "trading"
        if re.match(r"(research|archive|cities|brain|renaissance/(data|hubs|dataroom|graph|intel))", r):
            return "data"
        return "app"
    if p.startswith("engine/") or p.startswith("live_model") or p in ("server.py", "second_model.json"):
        return "bots"
    if p.startswith("research/"):
        return "research"
    if p.startswith("data/") or p.startswith("tools/hubs/") or p.startswith("tools/data"):
        return "data"
    if p.startswith("agency/"):
        return "agency"
    if p.startswith("tests/") or p.startswith("docs/") or p.endswith(".md"):
        return "safety"
    return "app"


def history(gd):
    old = rj("tools/web_public/renaissance/intel/data/ops-history.json", {}) or {}
    days = {d["d"]: d for d in old.get("days", [])}
    raw = git(gd, "log", "--no-renames", "--no-merges", "--format=\x01%cI\x02%s", "--name-only")
    got = collections.defaultdict(lambda: {"n": 0, "a": collections.Counter(), "s": []})
    for block in raw.split("\x01")[1:]:
        head, _, files = block.partition("\n")
        iso, _, subj = head.partition("\x02")
        d, fs = day_of(iso), [f for f in files.split("\n") if f]
        if not fs:
            continue
        g = got[d]
        g["n"] += 1
        # one saved change counts once, for the area most of its code files sit in
        c = collections.Counter(area_of(f) for f in fs)
        main = max(c, key=lambda k: (c[k] * (0.4 if k == "safety" else 1), k))
        g["a"][main] += 1
        s = clean(subj, 130)
        if ok(subj) and len(s) > 25 and not re.match(r"(?i)merge|wip|sw |ship:|site data", s):
            g["s"].append((len(fs), main, s))
    for d, g in got.items():
        if d in days and days[d]["n"] > g["n"]:
            continue                                  # a shallow checkout knows less than the last full build
        pick, seen = [], set()
        for n, a, s in sorted(g["s"], reverse=True):
            if a in seen and len(seen) < 4:
                continue
            seen.add(a)
            pick.append([a, s])
            if len(pick) == 5:
                break
        days[d] = {"d": d, "n": g["n"], "a": dict(g["a"]), "s": pick}
    births = {p["p"]: p for p in old.get("pages", [])}
    raw = git(gd, "log", "--no-renames", "--diff-filter=A", "--reverse", "--format=\x01%cI", "--name-only", "--", "tools/web_public/*.html")
    seen = {}
    for block in raw.split("\x01")[1:]:
        iso, _, files = block.partition("\n")
        for f in files.split("\n"):
            if f.endswith(".html") and f not in seen:
                seen[f] = day_of(iso)
    # the pages he can open today, by the names on the one map (renaissance/rooms.js), with the day their file was first saved
    m = re.search(r"/\*ROOMS\*/(\[.*?\])/\*", rt("tools/web_public/renaissance/rooms.js"), re.S)
    for room in json.loads(m.group(1)) if m else []:
        for it in room["items"]:
            rel = os.path.normpath(os.path.join("renaissance", re.split(r"[?#]", it["href"])[0])).replace(os.sep, "/")
            if it["href"].split("?")[0].endswith("/") or os.path.isdir(os.path.join(WEB, rel)):
                rel += "/index.html"
            d = seen.get("tools/web_public/" + rel)
            d = min(x for x in (d, (births.get(rel) or {}).get("d")) if x) if d or rel in births else None
            if d and ok(it["t"], it["d"]):
                births[rel] = {"d": d, "t": it["t"], "x": it["d"], "p": rel, "a": room["name"]}
    ver = []
    for e in (rj("research/mnemosyne/registry.json", {}) or {}).get("entries", []):
        if e["kind"] in ("version", "decision") and e.get("date") and ok(e["title"], e["result"]):
            ver.append({"d": e["date"], "k": e["kind"], "t": clean(e["title"], 120), "r": clean(e["result"], 200), "f": e.get("evidence") or ""})
    gaps = []
    m = re.search(r"## Known gaps[^\n]*\n(.*?)\n<!--", rt("docs/DATA_FLOW.md"), re.S)
    for b in re.findall(r"(?m)^- \*\*(.+?)\*\*(.*?)(?=^- \*\*|\Z)", m.group(1) if m else "", re.S):
        if "fixed" not in b[0].lower() and "now step" not in b[1] and ok(*b):
            gaps.append({"t": clean(b[0], 90).rstrip("."), "x": clean(b[1], 260), "f": "docs/DATA_FLOW.md"})
    ds = sorted(days.values(), key=lambda x: x["d"])
    return put("history", {"areas": AREAS, "days": ds, "pages": sorted(births.values(), key=lambda x: (x["d"], x["p"])), "marks": sorted(ver, key=lambda x: x["d"]), "gaps": gaps,
                           "total": sum(x["n"] for x in ds)}, "the repository's own history (git log on branch pc), research/mnemosyne/registry.json, docs/DATA_FLOW.md")


# ------------------------------------------------------------------------------------------------ 2. automations
# id, name, what it does, schedule in ET (days 0=Mon, "HH:MM"), where, the file that proves a run, the doc
JOBS = [
    ("nightly-learning", "Night learning", "Pulls the day's NQ bars from the PC, re-tests the bots on them, updates the lessons, the Board and the edge light.", [("all", "20:47")], "Claude scheduled job", "research/learn/brain_state.json"),
    ("hub-keeper", "Hub keeper", "Rebuilds the seven market hubs and the data hubs, then grades yesterday's calls.", [("all", "21:40")], "Claude scheduled job", "tools/web_public/nq/hubs/index.json"),
    ("data-catchup", "Data catch-up", "Collects NQ bars the PC could not send in time and asks again for a missed night.", [("wk", "23:23"), ("tue-sat", "01:23")], "Claude scheduled job", "data/NQ_1m.csv"),
    ("agency-nightly", "Agency night run", "Finds local businesses, checks their websites, scores them and drafts. It never sends anything.", [("all", "22:13")], "Claude scheduled job", "tools/web_public/renaissance/agency_bot.json"),
    ("kalshi-paper", "Kalshi paper bets", "Records paper bets at public prices in two windows a day and settles them from public results.", [("wk", "05:15"), ("wk", "16:00")], "Claude scheduled job", "research/kalshi_cloud/ledger.json"),
    ("forward-paper", "Forward paper tests", "Runs the frozen strategy rules on each new day, on paper only. No rule may change once it runs.", [("all", "20:47")], "Step 4 of night learning", "research/foundry/forward/forward.json"),
    ("finder", "Finder loop", "Six lenses look for faults, a second check tries to refute them, what survives is fixed.", [("3h", "")], "Claude scheduled job", "research/findings/LEDGER.md"),
    ("week-review", "Week review", "Writes the bots' week: trades, dollars, what cost money.", [("all", "20:47")], "Step 6 of night learning", "tools/web_public/nq/week_review.json"),
    ("spider-calls", "Spider calls", "Logs every spider's dated call and grades it against the next NQ close.", [("all", "21:40")], "Step of the hub keeper", "tools/web_public/nq/hubs/spider_signals.json"),
    ("watch", "Site watch", "Compared the PC's report with the site's files and wrote what to look at.", [], "Claude check (older)", "tools/web_public/nq/updates.json"),
    ("publish", "Site publish", "Builds the site and sends it to the phone.", [("land", "")], "At each landing", "tools/web_public/sw.js"),
]


def weeks_left(v):
    v = v.get("at_2026_rate") if isinstance(v, dict) else v
    return round(v, 1) if isinstance(v, (int, float)) else None


def automations(gd):
    old = {j["id"]: j for j in (rj("tools/web_public/renaissance/intel/data/ops-auto.json", {}) or {}).get("jobs", [])}
    idx = rj("nq/hubs/index.json", {}) or {}
    steps = []

    def walk(d, pre=""):
        for k, v in d.items():
            if isinstance(v, dict) and "ok" in v:
                steps.append({"n": (pre + k).strip(), "ok": bool(v["ok"]), "s": v.get("s"), "say": clean(v.get("text") or v.get("tail"), 170) if ok(v.get("tail"), v.get("text")) else ""})
            elif isinstance(v, dict):
                walk(v, k + " / ")
    walk((idx.get("nightly") or {}).get("steps") or {})
    jobs = []
    for i, name, what, when, where, proof in JOBS:
        runs = [x for x in git(gd, "log", "--format=%cI", "-60", "--", proof).split("\n") if x]
        if gd is None:                                # shallow: the oldest commit "touches" every file, drop it
            runs = [r for r in runs[:-1]] if len(runs) > 1 else []
        utc = [dt.datetime.fromisoformat(r).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ") for r in runs]
        merged = sorted(set(utc) | set((old.get(i) or {}).get("runs", [])), reverse=True)[:60]
        jobs.append({"id": i, "name": name, "what": what, "when": when, "where": where, "proof": proof, "runs": merged})
    off = []
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        t = rt(os.path.relpath(f, ROOT))
        off.append({"n": os.path.basename(f)[:-4], "timed": bool(re.search(r"(?m)^\s*-\s*cron:", t))})
    n = idx.get("nightly") or {}
    fwd = []
    for f in sorted(glob.glob(os.path.join(ROOT, "research", "foundry", "**", "forward*.json"), recursive=True)):
        d = rj(os.path.relpath(f, ROOT), {}) or {}
        for s in d.get("strategies") or [d]:
            nm = s.get("name") or s.get("strategy") or d.get("strategy")
            if not nm or not isinstance(s.get("forward_trades"), int):
                continue
            fwd.append({"n": clean(re.sub(r"\(PREREG[^)]*\)", "", str(nm)), 90), "t": s["forward_trades"], "need": (d.get("decision") or {}).get("card_at", 40), "usd": s.get("net_usd"), "st": s.get("status"),
                        "start": d.get("start"), "to": d.get("data_complete_through"), "wk": weeks_left(s.get("weeks_to_card")), "f": os.path.relpath(f, ROOT).replace(os.sep, "/")})
    return put("auto", {"jobs": jobs, "night": {"started": n.get("started"), "finished": n.get("finished"), "ok": n.get("ok"), "steps": steps}, "off": off, "forward": fwd},
               "research/runner/JOBS.md, the saved changes of each job's own file, nq/hubs/index.json, research/foundry/*/forward")


# ------------------------------------------------------------------------------------------------ 3. sources + data quality
AS_KEYS = ("asof", "at", "built", "updated", "built_from", "made", "date", "t")


def stamp(v):
    if isinstance(v, (int, float)) and 1.6e9 < v < 2.2e9:
        return dt.datetime.fromtimestamp(v, dt.timezone.utc)
    if isinstance(v, str):
        m = re.match(r"(\d{4}-\d\d-\d\d)(?:[T ](\d\d:\d\d)(?::\d\d(?:\.\d+)?)?\s*(Z|UTC|ET|[+-]\d\d:\d\d)?)?", v)
        if m:
            z = {"Z": "+00:00", "UTC": "+00:00", "ET": "-05:00", None: "+00:00"}.get(m.group(3), m.group(3))
            # a bare day counts until its end (never called older than it is)
            return dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2) or '23:59'}:00{z}").astimezone(dt.timezone.utc)
    return None


def sources():
    rows = []
    for ln in rt("docs/DATA_FLOW.md").split("<!-- data_flow.py: generated below")[-1].split("\n"):
        c = [x.strip() for x in ln.strip().strip("|").split(" | ")]
        if len(c) < 4 or not c[0].startswith("`"):
            continue
        p = c[0].strip("`")
        fp = os.path.join(WEB, p)
        if not os.path.exists(fp) or "blitz" in p.lower() or "fixture" in p or "demo" in p:
            continue
        j, st = rj(p), None
        for k in AS_KEYS if isinstance(j, dict) else ():
            st = stamp(j.get(k))
            if st:
                break
        where = c[2]
        run = "never" if where.startswith("GitHub Actions (NOT") and ";" not in where else "nightly" if "JOBS.md" in where or "cloud night" in where else "publish" if "publish" in where else "pc" if where.startswith("PC") else "hand"
        rows.append([p, st.strftime("%Y-%m-%dT%H:%MZ") if st else None, os.path.getsize(fp), run, clean(re.sub(r"`", "", c[1]), 70), len([x for x in c[3].split(",") if x.strip()])])
    # the same fact in several files: do they agree? (balances of the five accounts)
    brd = rj("board/board.json", {}) or {}
    names = {"zlarior": "Zlarior 50K", "atlas": "ATLAS 25K", "rapid1": "Rapid EOD 25K"}
    truth, facts = {}, []
    for a in brd.get("accounts", []):
        if a.get("balance") is None:
            continue
        nm = names.get(a["key"], a["name"])
        truth[nm] = {"room": a.get("room"), "to_pass": a.get("to_pass"), "t": a.get("src_t")}
    acc = rj("business/accounts.json", {}) or {}
    alias = {"zlarior": "Zlarior 50K", "atlas": "ATLAS 25K"}
    for a in acc.get("accounts", []):
        nm = alias.get(a["key"], next((n for n in truth if n.lower() == str(a.get("name")).lower()), None))
        m = re.search(r"\$([\d,]+(?:\.\d+)?) (?:of |to )?(room|to pass)", a.get("next") or "")
        if nm in truth and m:
            k = "room" if m.group(2) == "room" else "to_pass"
            v, tv = float(m.group(1).replace(",", "")), truth[nm][k]
            if tv is not None:
                facts.append({"what": f"{nm}, {'room left' if k == 'room' else 'still to pass'}", "a": round(tv, 2), "b": v, "fa": "board/board.json", "fb": "business/accounts.json", "ta": truth[nm]["t"], "tb": acc.get("updated"), "same": abs(v - tv) < 1})
    kg = rj("renaissance/kgraph.json", {}) or {}
    for n in kg.get("n", []):
        m = re.search(r"to pass|(?:balance: )?\$([\d,.]+\d) \(PC last report, (\w+ \d+)\)", n[6] or "")
        if n[0] == "Account ATLAS" and m and m.group(1):
            bal = next((a["balance"] - 25000 for a in brd["accounts"] if a["key"] == "atlas" and a.get("balance")), None)
            v = float(m.group(1).replace(",", ""))
            if bal is not None:
                facts.append({"what": "ATLAS 25K, profit so far", "a": round(bal, 2), "b": v, "fa": "board/board.json", "fb": "renaissance/kgraph.json", "ta": truth["ATLAS 25K"]["t"], "tb": m.group(2), "same": abs(v - bal) < 1})
    up = rj("nq/updates.json", {}) or {}
    for it in up.get("items", []):
        m = re.match(r"(Zlarior 50K|ATLAS 25K): \$([\d,]+) to (pass|payout), room \$([\d,]+)", it.get("txt", ""))
        if m and m.group(1) in truth:
            v, tv = float(m.group(4).replace(",", "")), truth[m.group(1)]["room"]
            facts.append({"what": f"{m.group(1)}, room left", "a": round(tv, 2), "b": v, "fa": "board/board.json", "fb": "nq/updates.json", "ta": truth[m.group(1)]["t"], "tb": up.get("t"), "same": abs(v - tv) < 1})
    # the same file served twice under two names = duplicate bytes
    import hashlib
    h = collections.defaultdict(list)
    for r in rows:
        if r[2] > 300:
            with open(os.path.join(WEB, r[0]), "rb") as fh:
                h[hashlib.sha1(fh.read()).hexdigest()].append(r[0])
    dup = [v for v in h.values() if len(v) > 1]
    dh = rj("nq/data_health.json", {}) or {}
    bars = [{k: f.get(k) for k in ("file", "rows", "tf", "last", "behind", "status", "say", "dups", "bad_ohlc", "gap_sessions", "worst")} | {"miss": len(f.get("missing_sessions") or [])} for f in dh.get("files", [])]
    return put("sources", {"cols": ["file", "at", "bytes", "runner", "builder", "readers"], "rows": rows, "facts": facts, "dup": dup,
                           "bars": {"built": dh.get("built"), "status": dh.get("status"), "say": dh.get("say"), "files": bars, "cross": dh.get("cross"), "from": dh.get("from"), "to": dh.get("to")}},
               "docs/DATA_FLOW.md, the stamp inside each file, nq/data_health.json, board/board.json against the other files")


# ------------------------------------------------------------------------------------------------ 4. integrations
# id, name, kind, what comes in, what goes out, access, the file whose stamp proves the last good exchange, max age in hours, note
LINKS = [
    ("pc", "Trading PC", "machine", "Balances, room, open trade, bot light, every 15 minutes", "Pause, resume, update and restart commands. Never an order.", "Reads. Writes only the listed commands, after hours", "live:pc", 0.4, "NinjaTrader runs on this PC. Status comes over a public message channel."),
    ("bars", "NinjaTrader bars", "market", "NQ and ES futures bars, 1 minute to daily", "-", "Reads", "nq/data_health.json", 80, "Collected after the close."),
    ("tick", "Order flow recorder", "market", "NQ trades by side, tick by tick", "-", "Reads", "nq/hubs/orderflow.json", 80, "Its own upload waits for a sign-in at the PC."),
    ("gex", "SqueezeMetrics", "market", "Dealer gamma and dark-pool index, one row a day", "-", "Public file", "nq/hubs/gamma.json", 100, ""),
    ("cboe", "CBOE", "market", "VIX family closes", "-", "Public file", "nq/hubs/vol.json", 100, ""),
    ("sec", "SEC EDGAR", "public", "Earnings dates, company facts, insider buys", "-", "Public, no key", "nq/hubs/earnings.json", 100, ""),
    ("fed", "Federal Reserve", "public", "Meeting calendar and statements", "-", "Public, no key", "nq/hubs/rates.json", 100, ""),
    ("ust", "US Treasury", "public", "The yield curve, one row a day", "-", "Public, no key", "nq/hubs/rates.json", 100, ""),
    ("bls", "Economic calendar", "public", "Release dates and times", "-", "Public, no key", "nq/econ_calendar.json", 200, ""),
    ("tiingo", "Tiingo", "market", "Daily stock closes for the stock lab", "-", "Free key, held outside the repo", "nq/hubs/stock_factors.json", 100, ""),
    ("kalshi", "Kalshi", "market", "Public prices and results for paper bets", "Nothing. Paper only.", "Public, no key", "kalshi/cloud_paper.json", 100, ""),
    ("maps", "Overture Maps", "public", "Local businesses for the agency list", "-", "Public file", "renaissance/agency_bot.json", 60, ""),
    ("github", "GitHub", "platform", "All code, data and notes", "Every saved change; the site itself", "Reads and writes one repository", "history", 48, "Timed jobs on GitHub are off on purpose."),
    ("ntfy", "ntfy messages", "platform", "The PC's status posts", "Fix requests from this phone, 5 a day at most", "Public channel, no secrets", "live:pc", 0.4, ""),
    ("claude", "Claude cloud", "ai", "Night jobs, research, building", "Saved changes on the main branch", "This repository", "history", 48, ""),
    ("groq", "Groq", "ai", "JARVIS open answers", "Your question and public facts. Private things stay here.", "Your own free key, on this phone", "phone:groq", 0, ""),
    ("gemini", "Google Gemini", "ai", "JARVIS answers and pictures", "Your question. Google may use free-key questions.", "Your own free key, on this phone", "phone:gemini", 0, ""),
    ("openrouter", "OpenRouter", "ai", "JARVIS backup brain", "Your question", "Your own free key, on this phone", "phone:openrouter", 0, ""),
    ("anthropic", "Anthropic key", "ai", "JARVIS strongest brain", "Your question", "Your own key, paid by use", "phone:anthropic", 0, ""),
    ("gcal", "Google Calendar", "personal", "Your events", "-", "Read only, on this phone", "phone:google", 0, "Private: never leaves the phone."),
    ("obsidian", "Obsidian vault", "personal", "Your notes", "Notes you confirm", "Your token, on this phone", "phone:obsidian", 0, "Private: never leaves the phone."),
]


def integrations(hist):
    out = []
    for i, n, k, inn, outw, acc, proof, mx, note in LINKS:
        at = None
        if proof == "history":
            at = NOW.strftime("%Y-%m-%dT%H:%MZ") if hist["days"] and hist["days"][-1]["d"] >= (NOW - dt.timedelta(days=1)).strftime("%Y-%m-%d") else (hist["days"][-1]["d"] + "T23:59Z" if hist["days"] else None)
        elif ":" not in proof:
            j = rj(proof, {}) or {}
            for key in AS_KEYS:
                s = stamp(j.get(key))
                if s:
                    at = s.strftime("%Y-%m-%dT%H:%MZ")
                    break
        out.append({"id": i, "n": n, "k": k, "in": inn, "out": outw, "acc": acc, "proof": proof, "at": at, "max": mx, "note": note})
    return put("integrations", {"items": out}, "docs/DATA_FLOW.md and the newest stamp in each source's own file")


# ------------------------------------------------------------------------------------------------ 5. costs
def costs():
    led = rj("nq/roi_ledger.json", {}) or {}
    items = [{"n": a["lane"], "plan": a["plan"], "d": a["bought"], "usd": a["usd"], "lo": a.get("usd_lo", a["usd"]), "hi": a.get("usd_hi", a["usd"]), "note": a.get("price_note", ""), "stage": a["stage"], "resets": len(a.get("resets") or [])}
             for a in led.get("accounts", [])]
    run = [
        {"n": "Site hosting", "who": "GitHub Pages", "usd": 0, "limit": "Free for a public repository", "f": "docs/DATA_FLOW.md"},
        {"n": "Phone status posts", "who": "ntfy", "usd": 0, "limit": "Free channel, a daily message cap", "f": "docs/DATA_FLOW.md"},
        {"n": "Stock closes", "who": "Tiingo", "usd": 0, "limit": "Free key", "f": "docs/DATA_FLOW.md"},
        {"n": "Company, Fed and Treasury data", "who": "SEC, Fed, Treasury, CFTC, CBOE", "usd": 0, "limit": "Public files", "f": "docs/DATA_FLOW.md"},
        {"n": "JARVIS open answers", "who": "Groq, Gemini, OpenRouter", "usd": 0, "limit": "Free keys: 100 to 1,000 questions a day on Groq, about 20 on Gemini Flash", "f": "docs/JARVIS_FULL.md"},
    ]
    unknown = [
        {"n": "Claude plan", "why": "The night jobs and this site are built on it. Its price is not in any file."},
        {"n": "PC power and internet", "why": "The bots' PC runs at home. Not measured."},
        {"n": "NinjaTrader and market data", "why": "No bill is on file."},
    ]
    return put("cost", {"evals": items, "total": led.get("total_usd"), "updated": led.get("updated"), "run": run, "unknown": unknown},
               "nq/roi_ledger.json (your real prices), docs/DATA_FLOW.md, docs/JARVIS_FULL.md")


# ------------------------------------------------------------------------------------------------ 6. technical health
def health():
    pb = rj("research/ops/perf_budget.json", {}) or {}
    pages = [{"p": k, "lcp": v.get("lcp_ms")} for k, v in (pb.get("pages") or {}).items() if v.get("lcp_ms")]
    size = collections.Counter()
    n = 0
    for d, _, fs in os.walk(WEB):
        rel = os.path.relpath(d, WEB).split(os.sep)[0]
        for f in fs:
            size["site root" if rel == "." else rel] += os.path.getsize(os.path.join(d, f))
            n += 1
    risks = [{"t": clean(r["title"], 90), "c": clean(r.get("category"), 40), "trig": clean(r.get("trigger"), 200), "resp": clean(r.get("response"), 260), "like": clean(str(r.get("likelihood")).split(":")[0], 20)}
             for r in (rj("research/ops/risks.json", {}) or {}).get("risks", []) if ok(r.get("title"), r.get("response"), r.get("trigger"))]
    inc = [{"d": e["date"], "t": clean(e["title"], 120), "r": clean(e["result"], 260), "f": e["evidence"], "g": e["tags"][:4]}
           for e in (rj("research/mnemosyne/registry.json", {}) or {}).get("entries", []) if e["kind"] == "incident" and e.get("date") and ok(e["title"], e["result"])]
    fx = []
    for m in re.finditer(r"(?m)^\| (\d{4}-\d\d-\d\d) \| (.+?) \| (.+?) \| (.+?) \|\s*$", rt("research/findings/LEDGER.md")):
        st = re.search(r"\b(FIXED|BRANCH|CARD|WATCH|REFUTED|LANDED|IDEA)\b", m.group(4))
        if st and ok(*m.groups()):
            fx.append({"d": m.group(1), "t": clean(m.group(2), 190), "r": clean(m.group(3), 90), "s": {"landed": "fixed", "idea": "watch"}.get(st.group(1).lower(), st.group(1).lower())})
    fx.sort(key=lambda x: x["d"], reverse=True)
    cnt = collections.Counter(x["s"] for x in fx)
    weeks = collections.defaultdict(collections.Counter)
    for x in fx:
        d = dt.date.fromisoformat(x["d"])
        weeks[(d - dt.timedelta(days=d.weekday())).isoformat()][x["s"]] += 1
    return put("health", {"pages": sorted(pages, key=lambda x: -x["lcp"]), "pages_at": pb.get("measured"), "pages_note": clean(pb.get("profile"), 90),
                          "size": size.most_common(12), "bytes": sum(size.values()), "files": n, "tests": len(glob.glob(os.path.join(ROOT, "tests", "test_*"))),
                          "risks": risks, "incidents": sorted(inc, key=lambda x: x["d"], reverse=True), "found": fx[:120], "found_n": dict(cnt), "found_weeks": sorted([k, dict(v)] for k, v in weeks.items())},
               "research/ops/perf_budget.json, research/ops/risks.json, research/mnemosyne/registry.json, research/findings/LEDGER.md, the site folder")


# ------------------------------------------------------------------------------------------------ 7. JARVIS
def jarvis(gd):
    pr = rt("docs/JARVIS_PROOF.md")
    g = lambda rx, d=None: (lambda m: m.groups() if m else d)(re.search(rx, pr))  # noqa: E731
    ex = {}
    m = g(r"All, read by hand\*\* \| \*\*(\d+) of (\d+)")
    if m:
        ex["hand"] = [int(m[0]), int(m[1])]
    m = g(r"All, by script\*\* \| \*\*(\d+) of (\d+)")
    if m:
        ex["script"] = [int(m[0]), int(m[1])]
    m = g(r"Plain questions / follow-ups / traps, no key \| (\d+) of (\d+) / (\d+) of (\d+) / (\d+) of (\d+)")
    parts = [["Plain questions", int(m[0]), int(m[1])], ["Follow-up questions", int(m[2]), int(m[3])], ["Trap questions", int(m[4]), int(m[5])]] if m else []
    for lab, rx in (("Questions where a wrong number costs money", r"wrong number costs money \| (\d+) of (\d+)"), ("Heavy typos", r"Heavy typos \| (\d+) of (\d+)"),
                    ("Private things sent to an AI", r"Private statements sent to the AI \| (\d+) of (\d+)")):
        m = g(rx)
        if m:
            parts.append([lab, int(m[0]), int(m[1])])
    miss = g(r"The \d+ misses: (\d+) wrong numbers, (\d+) beside the question, (\d+) \"not in your files\"")
    wrong = []
    sec = re.search(r"### Wrong numbers.*?\n(.*?)\n### ", pr, re.S)
    for ln in (sec.group(1) if sec else "").split("\n"):
        m = re.match(r"- (\S+) \"(.+?)\" \(\w+\.js\): (.+)$", ln)
        if m and ok(m.group(2), m.group(3)) and not re.search(r"(?i)kalshi|personal|shift", ln):
            wrong.append({"q": clean(m.group(2), 90), "x": clean(m.group(3), 180)})
    log = []
    for ln in git(gd, "log", "--no-merges", "--format=%cI\x02%s", "-400", "--", "tools/web_public/jarvis/", "docs/JARVIS_PROOF.md", "tests/jarvis_bank.json").split("\n"):
        iso, _, s = ln.partition("\x02")
        if s and ok(s) and re.search(r"(?i)jarvis|brain|memory|voice|answer", s) and not re.search(r"(?i)^merge|\bsw\b|cache|bump", s):
            log.append({"d": day_of(iso), "t": clean(s, 170)})
    old = (rj("tools/web_public/renaissance/intel/data/ops-jarvis.json", {}) or {}).get("log", [])
    seen, keep = set(), []
    for x in sorted(log + old, key=lambda x: x["d"], reverse=True):
        if x["t"] not in seen:
            seen.add(x["t"])
            keep.append(x)
    tools = []
    for f in ("reach.js", "act.js", "tools.js", "eyes.js", "visuals.js"):
        t = rt("tools/web_public/jarvis/" + f)
        for m in re.finditer(r"name: '([a-z_]{3,40})',\s*(?:write: true,\s*|private: true,\s*)*description: (?:'((?:[^'\\]|\\.)*)'|\"([^\"]*)\"|`([^`$]*))", t):
            d = m.group(2) or m.group(3) or m.group(4) or ""
            if ok(d):
                tools.append({"n": m.group(1), "f": f, "d": clean(d.replace("\\'", "'"), 150)})
    learn = rj("brain/learn.json", {}) or {}
    st = [{"n": {"lit": "Zlarior", "atlas": "ATLAS", "orderflow": "Order flow", "blitz": "Paper scalper", "market": "The market", "mind": "The mind", "of": "Order flow", "learn": "Idea mill"}.get(k, k.capitalize()), "c": v.get("confidence"), "last": clean(v.get("last_learned"), 200), "read": clean(v.get("market_read"), 160)}
          for k, v in (learn.get("state") or {}).items() if isinstance(v, dict)]
    jr = [{"d": x["date"], "p": {"lit": "Zlarior", "atlas": "ATLAS", "orderflow": "Order flow", "blitz": "Paper scalper", "market": "The market", "mind": "The mind", "of": "Order flow", "learn": "Idea mill"}.get(x["pillar"], x["pillar"].capitalize()), "t": clean(x["text"], 200), "n": x.get("n"), "s": x.get("status")} for x in learn.get("journal", [])[:80]]
    ag = rj("tools/web_public/jarvis/agents-now.json", {}) or {}
    exam = re.search(r"^# .*?\n\n(\d+) things", pr, re.M)
    return put("jarvis", {"exam": ex, "parts": parts, "miss": [int(x) for x in miss] if miss else None, "wrong": wrong, "exam_day": "2026-12-25", "bank": int(exam.group(1)) if exam else None,
                          "older": [[1, 397, 398], [2, 200, 200], [3, 198, 200]] if "397 of 398, 200 of 200 and 198 of 200" in pr else [],
                          "log": keep[:160], "tools": tools, "learn": {"at": learn.get("built_from"), "line": clean(learn.get("line"), 200), "state": st, "journal": jr},
                          "workers": {"at": ag.get("asof"), "n": len(ag.get("agents") or [])}},
               "docs/JARVIS_PROOF.md, tools/web_public/jarvis/*.js, brain/learn.json, the repository's history")


# ------------------------------------------------------------------------------------------------ 8. knowledge
GR = {"A": "proven", "B": "likely", "C": "idea", "D": "no edge"}


def md_head(path):
    t = rt(path)
    m = re.search(r"(?m)^#+ (.+)$", t)
    if not m:
        return None
    body = t[m.end():]
    para = next((p for p in re.split(r"\n\s*\n", body) if len(p.strip()) > 40 and not p.strip().startswith(("|", "```", "#", "<"))), "")
    d = re.search(r"(20\d\d-\d\d-\d\d)", os.path.basename(path) + " " + m.group(1) + " " + body[:400])
    return clean(m.group(1), 110), clean(para, 230), d.group(1) if d else None


def knowledge(gd):
    reg = [e for e in (rj("research/mnemosyne/registry.json", {}) or {}).get("entries", []) if ok(e["title"], e["result"])]
    fb = rj("research/flowbase/KNOWLEDGE.json", {}) or {}
    claims = [c for c in fb.get("findings", []) if ok(c.get("claim"), c.get("so_what"), c.get("effect"))]
    hub = rj("nq/hubs/research.json", {}) or {}
    hub["findings"] = [f for f in hub.get("findings", []) if re.match(r"\d{4}-\d\d-\d\d$", f.get("d") or "") and f.get("s")]
    cards = {c["s"]: c for c in (rj("cities/hub-data.json", {}) or {}).get("cards", [])}
    vault, seen = [], set()

    def add(kind, d, t, x, f, tag=""):
        k = (kind, t.lower()[:70])
        if t and k not in seen and ok(t, x) and "blitz" not in str(f).lower():
            seen.add(k)
            vault.append([kind, d, t, "" if x == t else x, f, clean(tag, 30)])
    for f in sorted(glob.glob(os.path.join(ROOT, "research", "writeups", "*.md"))):
        r = md_head(os.path.relpath(f, ROOT))
        if r:
            s = os.path.basename(f)[:-3]
            v = {"g": "kept", "r": "rejected"}.get((cards.get(s) or {}).get("v"), "")
            add("study", (cards.get(s) or {}).get("d") or r[2], r[0], r[1], f"research/writeups/{s}.md", v)
    for c in claims:
        add("claim", c.get("asof"), clean(c["claim"], 170), clean(" ".join(x for x in (c.get("effect"), c.get("so_what")) if x), 230), c.get("source") or "", GR.get(c.get("grade"), ""))
    for e in reg:
        add({"rejected": "rejected", "experiment": "test", "incident": "incident", "decision": "decision", "version": "version"}[e["kind"]], e["date"], clean(e["title"], 130), clean(e["result"], 230), e["evidence"], (e["tags"] or [""])[0])
    for f in sorted(glob.glob(os.path.join(ROOT, "docs", "*.md"))):
        b = os.path.basename(f)
        if re.search(r"(?i)blitz|privacy|connect_money|caller", b):
            continue
        r = md_head("docs/" + b)
        if r:
            add("guide", r[2], r[0], r[1], "docs/" + b, "")
    terms = ((rj("jarvis/strategy-facts.json", {}) or {}).get("terms") or {})
    for k, v in terms.items():
        if v.get("def"):
            add("word", None, k, clean(v["def"], 230), v.get("src") or "STRATEGY.md", "")
    cnt = collections.Counter(v[0] for v in vault)
    put("vault", {"cols": ["kind", "day", "title", "text", "file", "tag"], "rows": vault, "counts": dict(cnt)}, "research/writeups, research/flowbase/KNOWLEDGE.json, research/mnemosyne/registry.json, docs/, STRATEGY.md")

    # research headquarters: programmes = lanes of the flow base + families of the archive + forward tests (ops-auto)
    arch = rj("archive/index.json", {}) or {}
    fam = [{k: f.get(k) for k in ("name", "runs", "adopted", "rejected", "open")} for f in arch.get("families", []) if "blitz" not in str(f.get("name")).lower()]
    st = fb.get("stats") or {}
    lane_words = {"a-reader": "Can an AI read order flow?", "b-stops": "Fade or follow a swept level", "d-fills": "What fills really cost", "d-leadlag": "Does another market lead NQ?", "d-nqbook": "The NQ order book",
                  "d-nqflow": "NQ order flow, one year", "k-ai": "What AI models can do in markets", "k-data": "Where data can be had", "k-options": "Options and dealer gamma", "k-papers": "What the papers found",
                  "k-pros": "How professionals work", "library": "What we had already learned", "m-crypto": "The same rules on crypto", "m-futures": "The same rules on other futures", "m-learn": "Machine learning on order flow"}
    lanes = []
    for k, w in lane_words.items():
        cs = [c for c in claims if c.get("lane") == k]
        lanes.append({"id": k, "n": w, "claims": len(cs), "kept": sum(c["status"] == "kept" for c in cs), "rejected": sum(c["status"] == "rejected" for c in cs), "waiting": sum(c["status"] == "waiting" for c in cs), "tests": (fb.get("tests_run") or {}).get(k, 0)})
    weeks = collections.defaultdict(collections.Counter)
    for f in hub.get("findings", []):
        d = dt.date.fromisoformat(f["d"])
        weeks[(d - dt.timedelta(days=d.weekday())).isoformat()][f["v"]] += 1
    lq = rj("research/learn_queue.json", {}) or {}
    trials = rj("research/learn/trials.json", {}) or {}
    queue = [{"t": clean(e["title"], 120), "x": clean(e.get("hypothesis"), 260), "d": e.get("registered"), "bot": {"lit": "Zlarior", "atlas": "ATLAS"}.get(e.get("bot"), "paper")} for e in lq.get("experiments", []) if ok(e.get("title"), e.get("hypothesis"))]
    wait = [{"t": clean(e["title"], 120), "x": clean(e.get("why_wait"), 200), "need": e.get("need")} for e in (rj("research/backlog.json", {}) or {}).get("leads", []) if ok(e.get("title"), e.get("why_wait"))]
    dec = [{"q": clean(w["q"], 220), "m": w.get("m"), "st": w.get("st"), "rec": w.get("rec")} for w in (rj("cities/hub-data.json", {}) or {}).get("wait", []) if ok(w["q"])]
    put("research", {"counts": hub.get("counts"), "counts_at": hub.get("asof"), "flow": {k: st.get(k) for k in ("claims", "tests_run", "tests_standing", "tests_aside", "corrected", "grades", "status")}, "flow_at": fb.get("asof"),
                     "lanes": lanes, "families": fam, "families_at": arch.get("built"), "runs": (arch.get("counts") or {}).get("runs"), "weeks": sorted([k, dict(v)] for k, v in weeks.items()),
                     "queue": queue, "trials": len(trials.get("trials", trials) if isinstance(trials, dict) else trials), "wait": wait, "decide": dec, "newest": [{"d": f["d"], "v": f["v"], "t": clean(f.get("t"), 80), "s": clean(f["s"], 260)} for f in sorted(hub.get("findings", []), key=lambda f: f["d"], reverse=True) if ok(f.get("t"), f["s"])][:24]},
        "nq/hubs/research.json, research/flowbase/KNOWLEDGE.json, archive/index.json, research/learn_queue.json, research/backlog.json")

    # discoveries: standing claims + kept studies + the bots' own lessons, each with its strength in plain words
    disc = []
    for c in claims:
        if c["status"] == "kept" and c["grade"] in ("A", "B"):
            disc.append({"k": "market", "d": c.get("asof"), "t": clean(c["claim"], 190), "e": clean(c.get("effect"), 170), "so": clean(c.get("so_what"), 170), "usd": clean(c.get("money"), 110), "n": c.get("n"), "g": GR[c["grade"]], "f": c.get("source"), "id": c["id"], "fix": clean(c.get("corrected"), 160)})
    for f in hub.get("findings", []):
        if f["v"] == "kept" and ok(f.get("t"), f["s"]):
            disc.append({"k": "strategy", "d": f["d"], "t": clean(f["s"], 220), "e": "", "so": "", "usd": "", "n": None, "g": "kept", "f": "nq/hubs/research.json", "id": "s-" + f["id"], "fix": ""})
    sp = rj("nq/hubs/spider_signals.json", {}) or {}
    ck = rj("nq/hubs/brain_summary.json", {}) or {}
    for i, n in enumerate(ck.get("newest", [])):
        if n["area"] == "markets" and ok(n["text"]):
            disc.append({"k": "today", "d": n["day"], "t": clean(n["text"], 230), "e": "", "so": "", "usd": "", "n": None, "g": "recorded", "f": "nq/hubs/brain_summary.json", "id": f"m-{n['day']}-{i}", "fix": ""})
    put("discoveries", {"items": disc, "spiders_at": sp.get("asof")}, "research/flowbase/KNOWLEDGE.json, nq/hubs/research.json, nq/hubs/brain_summary.json")

    # the unknown: open questions, claims that wait for data, things that changed with no explanation
    odd = []
    e = rj("edge.json", {}) or {}
    dash = rj("business/dash.json", {}) or {}
    line = ((dash.get("edge") or {}).get("line")) or ""
    m = re.search(r"last 40 sessions PF ([\d.]+) vs 2026 H1 ([\d.]+)", line)
    lit = (e.get("bots") or {}).get("lit") or {}
    if m:
        odd.append({"t": f"Zlarior's rules stopped working on recent days: {m.group(1)} won for each $1 lost, against {m.group(2)} in January to June", "x": f"{lit.get('n')} trades in the last {lit.get('sessions')} sessions, tested on real bars. Bad luck, a changed market, or an edge that was never there: not settled.",
                    "test": "NQ 1-minute bars for 2021 to 2025 would tell.", "at": e.get("built"), "f": "edge.json", "kind": "tested", "s": 5})
    leak = rj("research/leaks/ledger.json", {}) or {}
    hb = (leak.get("buckets") or {}).get("hand intervention") or {}
    if hb:
        odd.append({"t": f"Trades touched by hand did better than the rules by ${hb['windfall'] + hb['leaked']:,.0f}", "x": f"{hb['n']} trades only: ${hb['windfall']:,.0f} gained, ${-hb['leaked']:,.0f} given up. Far too few to call it skill.", "test": "Counts again at 30 trades.", "at": leak.get("made"), "f": "research/leaks/ledger.json", "kind": "recorded", "s": 4})
    j = rj("tools/web_public/renaissance/intel/data/ops-jarvis.json", {}) or {}
    if j.get("older") and j.get("exam", {}).get("script"):
        a, b = j["exam"]["script"], j["older"][-1]
        odd.append({"t": f"JARVIS scores {b[1]} of {b[2]} on old exams and {a[0]} of {a[1]} on a new one", "x": "He was fixed against the old questions. New questions show how much of that carries over: about five.", "test": "The next new exam, written before any fix.", "at": j.get("exam_day"), "f": "docs/JARVIS_PROOF.md", "kind": "tested", "s": 3})
    wt = [{"t": clean(c["claim"], 190), "x": clean(c.get("effect"), 170), "so": clean(c.get("so_what"), 180), "g": GR[c["grade"]], "r": c.get("region"), "f": c.get("source"), "id": c["id"], "d": c.get("asof")} for c in claims if c["status"] == "waiting"]
    tst = [{"t": clean(f["s"], 230), "d": f["d"], "id": f["id"], "f": "nq/hubs/research.json"} for f in hub.get("findings", []) if f["v"] == "testing" and ok(f["s"])]
    put("unknown", {"odd": odd, "waiting": wt, "testing": tst, "regions": {r["id"]: r["name"] for r in (rj("research/flowbase/brain.json", {}) or {}).get("regions", [])}},
        "edge.json, business/dash.json, research/leaks/ledger.json, research/flowbase/KNOWLEDGE.json, nq/hubs/research.json")

    # lessons: what failed and what it means, in themes; the newest rejected lines straight from the register
    themes = [("order flow", r"order ?flow|delta|absorption|footprint|imbalance|tape|book"), ("entries and exits", r"entry|exit|stop|target|breakeven|trail|partial"), ("filters", r"filter|skip|gate|regime|vix|bias|gamma|gex|weekday"),
              ("new strategies", r"strateg|turtle|orb|breakout|fade|reversion|trend|foundry|session"), ("sizing", r"siz|risk|room|kelly|contracts"), ("Kalshi", r"kalshi"), ("machine reading", r"machine learning|claude read|blind|forecast|model"), ("operations", r"")]

    def theme(t, kind):
        if kind == "incident":
            return "operations"
        for n, rx in themes[:-1]:
            if re.search(rx, t.lower()):
                return n
        return "new strategies"
    les, had = [], set()
    for ln in rt("docs/TESTED_AND_REJECTED.md").split("\n"):
        m = re.match(r"- (20\d\d-\d\d-\d\d) (.+)$", ln)
        if not m or not ok(m.group(2)):
            continue
        t = m.group(2)
        head = clean(re.split(r" \(`| \(research|: ", t, maxsplit=1)[0], 150)
        rest = clean(t.split("): ", 1)[-1] if "): " in t else t.split(": ", 1)[-1], 330)
        had.add(head.lower()[:60])
        les.append({"k": "tested", "d": m.group(1), "t": head, "x": rest, "th": theme(head, "tested"), "f": "docs/TESTED_AND_REJECTED.md"})
    for x in reg:
        if x["kind"] in ("incident", "rejected") and clean(x["title"], 150).lower()[:60] not in had and x.get("date") and "blitz" not in str(x["evidence"]).lower():
            les.append({"k": "incident" if x["kind"] == "incident" else "tested", "d": x["date"], "t": clean(x["title"], 150), "x": "" if x["result"] == x["title"] else clean(x["result"], 330), "th": theme(x["title"], x["kind"]), "f": x["evidence"]})
    for w in (rj("trading/trades.json", {}) or {}).get("lessons", []) or []:
        les.append({"k": "trade", "d": w.get("day"), "t": clean(w.get("text"), 200), "x": "", "th": "entries and exits", "f": "trading/trades.json"})
    les.sort(key=lambda x: x["d"], reverse=True)
    put("lessons", {"items": les, "themes": dict(collections.Counter(x["th"] for x in les))}, "docs/TESTED_AND_REJECTED.md, research/mnemosyne/registry.json")


# ------------------------------------------------------------------------------------------------ run
def check():
    bad = []
    for n in FILES:
        p = os.path.join(OUT, f"ops-{n}.json")
        if not os.path.exists(p):
            bad.append(f"missing {p}")
            continue
        t = open(p, encoding="utf-8").read()
        try:
            j = json.loads(t)
        except ValueError as e:
            bad.append(f"{n}: not JSON ({e})")
            continue
        if not j.get("at") or not j.get("src"):
            bad.append(f"{n}: no time or source")
        if re.search(r"(?i)blitz", t):
            bad.append(f"{n}: names the hidden bot")
        m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}", t)
        if m:
            bad.append(f"{n}: private text")
    for b in bad:
        print("RED", b)
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--git", help="a full-history git dir (a bare clone with --filter=blob:none is enough)")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check()
    os.makedirs(OUT, exist_ok=True)
    gd = a.git
    if not gd and git(None, "rev-parse", "--is-shallow-repository").strip() == "false":
        gd = git(None, "rev-parse", "--absolute-git-dir").strip()
    h = history(gd)
    automations(gd)
    sources()
    integrations(h)
    costs()
    health()
    jarvis(gd)
    knowledge(gd)
    return check()


if __name__ == "__main__":
    sys.exit(main())
