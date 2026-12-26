"""Data, the intelligence sanctuary: the typed event history and the freshness of every source (docs/projects/DATA.md).

    python -X utf8 tools/intel_build.py            write tools/web_public/renaissance/intel/events.json + sources.json
    python -X utf8 tools/intel_build.py --check    exit 1 when the two files are missing or do not read back (no write)

events.json   { v, built, from, to, total, days: [[day, commits, { area: n }]], src: [names], events: [[id, t, kind, area, w, title, src#, href, note]] }
  Built from the site's own published files and this repo's git history. APPEND ONLY for history: a shallow clone (or a file that keeps only the
  last 90 rows) never erases what an earlier build knew: old events and old days are merged back in by id.
sources.json  { v, built, mods: [hub ids that have their own page file], kit: [the shared files that are there], sources: [{ id, path, name, area, at, kind: 'file' | 'git', maxH, by, kb }] }: the page works out the age itself.

Public files in, public files out: no name, email, account id or balance is ever written here; the hidden paper bot is left out (counted, not named).
"""
from __future__ import annotations

import datetime as dt
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass
WEB = os.path.join(ROOT, "tools", "web_public")
OUT = os.path.join(WEB, "renaissance", "intel")
UTC, NY = dt.timezone.utc, ZoneInfo("America/New_York")
PER_DAY, KEEP = 9, 2600          # commits shown a day (every commit is counted), events kept

# never shown: the hidden bot, mail addresses, account ids, keys, balances in a commit line, old page names nobody uses any more
PRIVATE = re.compile(r"blitz|scalp|@[\w.-]+\.\w|\b(?:MFFU|LTT|APEX)\w*\d{4,}|\b\d{7,}\b|password|secret|token|api key|account id|owner'?s? name|\bacct\b|balance|\$\s?\d", re.I)
DULL = re.compile(r"^(merge|wip|state\b|ledger|vault|run_area|checkpoint|bump|typo|tests?\b|lead:|brief\b|day-unstick|integration|worklist)|\brebuilt for this\b|co-authored|agora|ergasterion|\bpolis\b|\bmoirai\b|pantheon|prometheus|odeon|hermes\b|kronos|chronos|\bfates\b|hestia|demeter|hephaestus|pheme|pinakes|\bclio\b|nemesis|colosseum|labyrinth", re.I)
AREA = [("jarvis", r"jarvis|assistant|voice|\bask bar\b"), ("agency", r"agency|leads?\b|website|mercury|cold call|outreach|upsell"),
        ("money", r"\bmoney\b|tax|payout|payday|expense|subscription"), ("planner", r"planner|weekly command|calendar|goals?\b|habit|personal"),
        ("knowledge", r"vault|brain|graph|flow base|knowledge|lesson|note"), ("research", r"research|backtest|tested|foundry|edge|study|placebo|skeptic|hypothes|regime"),
        ("trading", r"trad|\bbots?\b|zlarior|\blit\b|atlas|\bnq\b|chart|mffu|eval|kalshi|risk|order flow|ninja"), ("data", r"\bdata\b|hub|feed|scout|bars|crawler|source")]
FIX = re.compile(r"\bfix(es|ed)?\b|repair|no longer|stops? (?:a|the)|never again|\bbug\b|correct(?:s|ed)\b|broken|wrong", re.I)
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def load(rel, default=None):
    try:
        with open(os.path.join(WEB, rel), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def git(*args):
    r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def clean(s, n=150):
    s = re.sub(r"\s+", " ", re.sub(r"[*`#<>]+|(?<!\w)_+|_+(?!\w)", "", str(s or ""))).strip(" .;:-")
    s = s.replace("\u2014", ", ").replace(" , ", ", ")
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "\u2026"


def eid(*parts):
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:10]


def area_of(s, default="olympus"):
    return next((a for a, rx in AREA if re.search(rx, s, re.I)), default)


# ------------------------------------------------------------------ git: every change counted, the ones worth reading named
def from_git():
    rows, days = [], {}
    for line in git("log", "--no-merges", "--format=%h%x09%aI%x09%s", "HEAD").splitlines():
        sha, when, subj = (line.split("\t", 2) + ["", ""])[:3]
        try:
            t = dt.datetime.fromisoformat(when).astimezone(UTC)
        except ValueError:
            continue
        a, d = area_of(subj), t.astimezone(NY).date().isoformat()
        c = days.setdefault(d, [0, {}])
        c[0] += 1
        c[1][a] = c[1].get(a, 0) + 1
        if PRIVATE.search(subj) or DULL.search(subj) or len(subj) < 18:
            continue
        if len(subj) > 90:                                             # the long ones lose their brackets first
            subj = re.sub(r"\s*\([^()]*\)", "", subj)
        title = clean(re.sub(r"^(?:(?:night|day|wave)-[\w-]+[:,]?|[a-z]-[\w-]+:)\s*", "", re.sub(r"\((?:[\w./-]+\.py|[0-9a-f]{7,})\)", "", subj)))
        title = title[:1].upper() + title[1:]
        kind = "fixed" if FIX.search(subj) else "research" if a == "research" else "jarvis" if a == "jarvis" else "shipped"
        rows.append([eid("git", sha), t.strftime("%Y-%m-%dT%H:%MZ"), kind, a, 1, title, "Project history", "", "", d])
    by, seen, out = {}, set(), []
    for r in sorted(rows, key=lambda r: (r[9], len(r[5]) > 40, len(r[5])), reverse=True):   # the fullest sentences of each day
        key = re.sub(r"[^a-z]+", " ", r[5].lower())[:44]
        if by.get(r[9], 0) >= PER_DAY or key in seen:
            continue
        seen.add(key)
        by[r[9]] = by.get(r[9], 0) + 1
        out.append(r[:9])
    return out, days


# ------------------------------------------------------------------ the site's own files
def from_files():
    out = []

    def add(t, kind, area, w, title, src, href="", note="", key=None):
        title, note = clean(title), clean(note, 220)
        m = re.match(r"\d{4}-\d\d-\d\d(T\d\d:\d\dZ)?", str(t or ""))          # a write-up's date may carry words after it
        t = m.group(0) if m else ""
        if not t or not title or re.search(r"blitz|scalp", title + note, re.I):
            return
        out.append([eid(kind, key or (t, title)), t, kind, area, w, title, src, href, note])

    r = load("nq/hubs/research.json", {})
    word = {"kept": ("discovery", 3, "Passed the proof"), "rejected": ("research", 1, "Tested, rejected"), "testing": ("research", 2, "In testing"), "note": ("research", 1, "")}
    for f in r.get("findings", []):
        k, w, say = word.get(f.get("v"), ("research", 1, ""))
        t = clean(f.get("t") or "")
        s = f.get("s") or ""
        add(f.get("d"), k, "research", w, (t + ": " if t and not s.startswith(t) else "") + s, "Research write-ups", "renaissance/hubs/brain.html", say, key=f.get("id"))
    for m in load("nq/hubs/crawler.json", {}).get("memory", []):
        add(m.get("first"), "data", "data", 1, m.get("t"), "Scout, " + clean(m.get("src"), 30), "renaissance/hubs/scout.html", key=m.get("id"))
    ds = load("nq/threads.json", {}).get("days", [])
    rng = [d["h"] - d["l"] for d in ds]
    for i, d in enumerate(ds):
        prev = rng[max(0, i - 20):i]
        x = rng[i] / (sum(prev) / len(prev)) if len(prev) >= 10 else 1
        mv = round(d["c"] - d["o"])
        say = "ended where it opened" if not mv else f"{'rose' if mv > 0 else 'fell'} {abs(mv):,} points"
        add(d["d"], "trading", "trading", 2 if x >= 1.5 or x <= 0.5 else 1, f"NQ {say}, {round(rng[i]):,} high to low", "NQ futures bars", "renaissance/hubs/terrain.html",
            f"{x:.1f} times the range of the 20 sessions before" if len(prev) >= 10 else "", key=("nq", d["d"]))
    for d in load("nq/hubs/scores.json", {}).get("days", []):
        if d.get("calls"):
            add(d["day"], "automation", "data", 1, f"Market brain graded itself: {d['right']} of {d['calls']} calls right", "Hub scorecard", "renaissance/data.html", key=("score", d["day"]))
    n = load("nq/hubs/index.json", {}).get("nightly") or {}
    hubs = ((n.get("steps") or {}).get("hubs")) or {}
    if n.get("finished") or n.get("started"):
        ok = sum(1 for h in hubs.values() if h.get("ok"))
        add(iso(n.get("finished") or n.get("started")), "automation", "data", 2 if n.get("failed") else 1, f"The nightly build ran: {ok} of {len(hubs)} market hubs rebuilt", "Nightly build", "renaissance/hub.html?id=automation",
            "Failed: " + ", ".join(map(str, n["failed"])) if isinstance(n.get("failed"), list) and n["failed"] else "")
    for e in load("nq/news_week.json", {}).get("events", []) + load("nq/econ_calendar.json", {}).get("events", []):
        if e.get("impact") == "high":
            nm = re.sub(r"\s*\(.*\)$", "", e["title"])
            add(iso(f"{e['date']}T{e.get('time') or '00:00'} ET"), "upcoming", "trading", 2, {"FOMC minutes": "Fed minutes", "Non-Farm Payrolls": "Jobs report"}.get(nm, nm), "US calendar", "renaissance/hubs/calendar.html", key=("rel", e["date"], e.get("time")))
    e = (load("nq/hubs/earnings.json", {}).get("summary") or {})
    for k in ("next", "last"):
        if e.get(k):
            add(e[k]["d"], "upcoming" if k == "next" else "data", "trading", 2, f"{e[k]['tick']} reports earnings" if k == "next" else f"{e[k]['tick']} reported: NQ moved {e[k]['pct']:+.1f}% into the next close", "SEC filings", "renaissance/hubs/earnings.html",
                "Expected day, not confirmed" if e[k].get("label") == "expected" else "")
    for d in load("business/decisions.json", {}).get("items", []):
        st = d.get("status")
        if d.get("added") and not PRIVATE.search(d.get("question") or ""):
            add(d["added"], "decision", "olympus", 2, d.get("question"), "Decisions", "business/", {"yes": "Answered yes", "no": "Answered no", "later": "Put off", "open": "Still open"}.get(st, st or ""), key=d.get("id"))
    for g in load("business/goals.json", {}).get("ladder", []):
        if g.get("date") and g.get("status") == "done":
            add(g["date"], "milestone", "trading", 3, re.sub(r"\s*\(.*?\)", "", g.get("what") or ""), "Goals", "business/goals.html", key=g.get("id"))
    for s in load("omega/data/shipped.json", {}).get("items", []):
        if not DULL.search(s.get("what") or ""):
            add(iso(s.get("when")), "shipped", "olympus", 2, s.get("what"), "Release list", "omega/omega.html")
    for x in load("nq/hubs/brain_summary.json", {}).get("lessons", []):
        add(x.get("day"), "discovery", "knowledge", 2, x.get("text"), "Lessons", "renaissance/graph.html")
    return out


def iso(s):
    """the site's own time words as UTC ISO; a bare day stays a day"""
    s = str(s or "").strip()
    m = re.match(r"(\d{4}-\d\d-\d\d)(?:[T ](\d\d:\d\d)(?::\d\d)?(?:\.\d+)?\s*(Z|UTC|ET|[+-]\d\d:?\d\d)?)?", s)
    if not m:
        if re.fullmatch(r"\d{10}(\.\d+)?", s):
            return dt.datetime.fromtimestamp(float(s), UTC).strftime("%Y-%m-%dT%H:%MZ")
        m2 = re.search(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4})", s)
        return f"{m2[3]}-{MONTHS[m2[1]]:02d}-{int(m2[2]):02d}" if m2 and m2[1] in MONTHS else ""
    day, hm, z = m.groups()
    if not hm:
        return day
    if z in (None, "ET"):
        t = dt.datetime.fromisoformat(f"{day}T{hm}:00").replace(tzinfo=NY)
    elif z in ("Z", "UTC"):
        t = dt.datetime.fromisoformat(f"{day}T{hm}:00+00:00")
    else:
        t = dt.datetime.fromisoformat(f"{day}T{hm}:00{z if ':' in z else z[:3] + ':' + z[3:]}")
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ")


# ------------------------------------------------------------------ sources: the date INSIDE each file, else its last change in git
NAMES = {  # path: (name, area, hours it may be old, who makes it)
    "nq/threads.json": ("NQ sessions", "trading", 96, "Site publish"), "nq/brief.json": ("Morning brief", "trading", 40, "Nightly build"),
    "nq/markets_daily.json": ("Daily closes: NQ, ES, VIX", "trading", 72, "Site publish"), "nq/data_health.json": ("Price file check", "data", 48, "Nightly build"),
    "nq/news_week.json": ("US release calendar", "trading", 72, "Site publish"), "nq/econ_calendar.json": ("Economic calendar", "trading", 72, "Nightly build"),
    "nq/dataroom.json": ("Data room bars", "trading", 96, "Site publish"), "nq/missed_ledger.json": ("Missed trades", "trading", 72, "Nightly build"),
    "nq/roi_ledger.json": ("Account purchases", "money", 720, "Updated when one is bought"), "nq/core.json": ("Payout odds", "trading", 96, "Nightly learning"),
    "nq/hubs/terrain.json": ("Market terrain", "trading", 72, "Hub night"), "nq/hubs/vol.json": ("Volatility", "trading", 72, "Hub night"),
    "nq/hubs/events.json": ("Event clock", "trading", 72, "Hub night"), "nq/hubs/research.json": ("Research write-ups", "research", 72, "Hub night"),
    "nq/hubs/liquidity.json": ("Liquidity map", "trading", 96, "Hub night"), "nq/hubs/gamma.json": ("Dealer gamma", "trading", 96, "Hub night"),
    "nq/hubs/twin_days.json": ("Twin days", "trading", 96, "Hub night"), "nq/hubs/crawler.json": ("Scout crawler", "knowledge", 48, "Hub night"),
    "nq/hubs/earnings.json": ("Earnings", "trading", 72, "Hub night"), "nq/hubs/rates.json": ("Rates and Fed", "trading", 72, "Hub night"),
    "nq/hubs/bell.json": ("Before the bell", "trading", 30, "Hub night, 8 AM"), "nq/hubs/dayplan.json": ("Day plan", "trading", 72, "Hub night"),
    "nq/hubs/scores.json": ("Forecast scorecard", "trading", 96, "Hub night"), "nq/hubs/brain_summary.json": ("Brain summary", "knowledge", 48, "Hub night"),
    "nq/hubs/orderflow.json": ("Order flow", "trading", 96, "The PC, then hub night"), "nq/hubs/spider_signals.json": ("Spider signals", "knowledge", 72, "Hub night"),
    "nq/hubs/news.json": ("News reactions", "trading", 72, "Hub night"), "nq/hubs/portfolio.json": ("Spider Picks", "research", 72, "Hub night"),
    "edge.json": ("Edge light", "trading", 48, "Nightly learning"), "business/dash.json": ("Money dashboard", "money", 48, "Site publish"),
    "business/week.json": ("Week review", "trading", 48, "Site publish"), "business/decisions.json": ("Decisions and to-dos", "olympus", 96, "Claude, when it changes"),
    "business/goals.json": ("Trading goals", "trading", 96, "Site publish"), "business/accounts.json": ("Accounts", "trading", 168, "Site publish"),
    "business/forecast.json": ("Payout forecast", "money", 168, "Nightly learning"), "business/work.json": ("Side work ideas", "agency", 2160, "Claude, when it changes"),
    "kalshi/cloud_paper.json": ("Kalshi paper", "trading", 30, "Cloud job, daily"), "kalshi/k8.json": ("Kalshi rule results", "trading", 240, "Cloud job, weekly"),
    "renaissance/agency_bot.json": ("Agency bot", "agency", 40, "Cloud job, nightly"), "agency/leads.json": ("Agency lead list", "agency", 1440, "Claude, on request"),
    "renaissance/kgraph.json": ("Knowledge graph", "knowledge", 72, "Site publish"), "renaissance/databrain.json": ("Data index", "data", 72, "Site publish"),
    "renaissance/trading_state.json": ("Trading on or off", "trading", 240, "Your decision"), "brain/learn.json": ("What the brains learned", "knowledge", 168, "Nightly learning"),
    "jarvis/search-index.json": ("JARVIS search index", "jarvis", 240, "Site publish"), "jarvis/strategy-facts.json": ("JARVIS strategy facts", "jarvis", 720, "Site publish"),
    "research/hub.json": ("Research list", "research", 1000, "Claude, on request"), "trading/trades.json": ("Trade records", "trading", 168, "The PC, then nightly"),
    "trading/leaks.json": ("Money leaks", "trading", 168, "Nightly build"), "ledger/rules.json": ("Account rules", "trading", 1440, "Claude, when MFFU changes them"),
    "omega/data/backlog.json": ("Work backlog", "olympus", 1000, "Claude, on request"), "why/why.json": ("Why trades win or lose", "research", 1000, "Claude, on request"),
    "kalshilab/data/state.json": ("Kalshi lab", "trading", 24, "Cloud job"), "kalshilab/data/scan.json": ("Kalshi scan", "trading", 24, "Cloud job"),
    "deepfield/data/status.json": ("NQ research engine", "research", 24, "Cloud job"), "deepfield/data/sessions.json": ("NQ session table", "research", 96, "Cloud job"), "deepfield/data/experiments.json": ("NQ experiments", "research", 24, "Cloud job"),
    "nq/week_review.json": ("Trading week review", "trading", 72, "Nightly build"), "nq/ports.json": ("Market context", "trading", 72, "Nightly learning"), "nq/of_days.json": ("Order-flow days", "trading", 96, "The PC, then nightly"),
}
DATES = ("asof", "as_of", "updated", "built", "built_at", "made", "generated", "asof_t", "built_t", "made_at", "at", "date", "t")
SKIP = re.compile(r"fixture|demo|sample|archive|/vendor/|/sites/|blitz|manifest|jarvis\.json$|/f/|/intel/|audit/|/preview/|schema|leads/towns|/replay/|threads_|/portal/|package|x-brain")


def when_in(j, *keys):
    best = ""
    for k in keys:
        s = iso(j.get(k)) if isinstance(j, dict) else ""
        if s and "2025-01-01" < s < "2028":
            best = max(best, s, key=lambda x: (x[:10], len(x), x))
    return best


def sources():
    last = {}
    cur = ""
    for line in git("log", "--no-merges", "--name-only", "--format=@%aI", "--", "tools/web_public/*.json").splitlines():
        if line.startswith("@"):
            cur = line[1:]
        elif line and line not in last:
            last[line] = cur
    out = []
    for p in sorted(glob.glob(os.path.join(WEB, "**", "*.json"), recursive=True)):
        rel = os.path.relpath(p, WEB).replace(os.sep, "/")
        if rel not in NAMES and (SKIP.search("/" + rel) or os.path.getsize(p) < 400):
            continue
        j = load(rel)
        if j is None or (isinstance(j, dict) and (j.get("demo") is True and rel not in NAMES)):
            continue
        name, area, maxh, by = NAMES.get(rel) or ("", area_of(rel.replace("/", " ")), 1000, "")
        built, asof = when_in(j, "updated", "built", "built_at", "made", "generated", "asof_t", "built_t", "at"), when_in(j, *DATES)
        at, kind = built or asof, "file"
        if not at:
            at, kind = iso(last.get("tools/web_public/" + rel, "")), "git"
        row = {"id": rel, "path": rel, "name": name or re.sub(r"[_/-]+", " ", rel[:-5]), "area": area, "at": at, "kind": kind, "maxH": maxh, "by": by, "kb": round(os.path.getsize(p) / 1024)}
        data = when_in(j, "asof", "data_to", "bars_to", "data_through")
        if data and data[:10] != at[:10]:
            row["data"] = data[:10]                                    # the newest data inside, when that is older than the build
        if name:
            row["main"] = 1
        out.append(row)
    return sorted(out, key=lambda r: (not r.get("main"), r["area"], r["name"]))


# ------------------------------------------------------------------ build
def build(now=None):
    now = now or dt.datetime.now(UTC)
    old = load("renaissance/intel/events.json", {}) or {}
    names = old.get("src", [])
    rows = {e[0]: [*e[:6], names[e[6]] if e[6] < len(names) else "", *e[7:9]] for e in old.get("events", [])}
    commits, days = from_git()
    fresh = commits + from_files()
    for e in fresh:
        rows[e[0]] = e
    new_days = {e[1][:10] for e in commits}
    ids = {e[0] for e in commits}
    # a day the clone knows in full is re-picked, so a second build never doubles it
    full = {d for d in new_days if d in days and days[d][0] >= next((o[1] for o in old.get("days", []) if o[0] == d), 0)}
    rows = {k: e for k, e in rows.items() if e[6] != "Project history" or k in ids or e[1][:10] not in full}
    dd = {d[0]: d for d in old.get("days", [])}
    for d, (n, a) in days.items():
        if n >= (dd.get(d, [d, 0])[1]):
            dd[d] = [d, n, a]
    ev = sorted(rows.values(), key=lambda e: (e[1], e[4], e[0]), reverse=True)
    if len(ev) > KEEP:                                                 # the small old ones go first
        drop = {e[0] for e in sorted(ev, key=lambda e: (e[4], e[1]))[: len(ev) - KEEP]}
        ev = [e for e in ev if e[0] not in drop]
    src = sorted({e[6] for e in ev})
    dl = [dd[d] for d in sorted(dd)]
    hubs = {h["id"] for h in (load("renaissance/intel/registry.json", {}) or {}).get("hubs", [])}
    events = {"v": 1, "about": "What happened in Olympus, typed, newest first (tools/intel_build.py). Public facts only.", "built": now.strftime("%Y-%m-%dT%H:%MZ"),
              "from": dl[0][0] if dl else "", "to": dl[-1][0] if dl else "", "total": sum(d[1] for d in dl), "days": dl, "src": src, "events": [[*e[:6], src.index(e[6]), *e[7:9]] for e in ev]}
    return events, {"v": 1, "about": "The date inside every data file of the site (tools/intel_build.py). kind git = the file carries no date, so its last change is used.", "built": events["built"],
                    "kit": sorted(f[:-3] for f in os.listdir(OUT) if f.endswith(".js")),
                    "mods": sorted(f[:-3] for f in (os.listdir(os.path.join(OUT, "hubs")) if os.path.isdir(os.path.join(OUT, "hubs")) else []) if f.endswith(".js") and f[:-3] in hubs), "sources": sources()}


def dump(name, obj, key):
    head = {k: v for k, v in obj.items() if k != key}
    s = json.dumps(head, ensure_ascii=False, separators=(",", ":"))[:-1] + f',"{key}":[\n' + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in obj[key]) + "\n]}\n"
    json.loads(s)
    p = os.path.join(OUT, name)
    with open(p + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(s)
    os.replace(p + ".tmp", p)
    return len(s) // 1024


def main():
    if "--check" in sys.argv:
        e, s = load("renaissance/intel/events.json"), load("renaissance/intel/sources.json")
        ok = bool(e and s and e.get("events") and s.get("sources")) and not re.search(r"blitz|scalp|@gmail", json.dumps([e, s]), re.I)
        print("intel files ok" if ok else "intel files missing or unclean")
        return 0 if ok else 1
    ev, so = build()
    print(f"events.json: {len(ev['events'])} events, {ev['total']} changes over {len(ev['days'])} days, {dump('events.json', ev, 'events')} KB")
    print(f"sources.json: {len(so['sources'])} sources, {dump('sources.json', so, 'sources')} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
