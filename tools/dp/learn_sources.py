"""Data Port learning pipeline: the source adapters (dp-ingest 2026-12-14, docs/DATAPORT.md, tools/dp/learn.py).

One function per AUTHORIZED source already in the repo. Each returns a source dict:
  {"id", "name", "kind", "what", "paths": [repo paths read], "threshold_h": hours before it counts as stale,
   "items": [item], "jobs": [what the adapter really did, with measured counts], "note": optional}
An item is one record the source holds:
  {"id": namespaced key ("note:...", "report:..."), "kind": its class (None = could not classify), "date": its OWN date
   (YYYY-MM-DD or ISO; None when it has none), "title": short public text, "h": content hash (dedupe), "bytes": size,
   "refs": [ids it points to], "err": None or why it failed validation, "ev": optional {"k": event kind, "key": canonical
   key, "o": outcome}, "status": verdict/status text (a change between runs = a correction), "path": file it came from}
Adapters only READ. Nothing here trains a model: it counts, checks, classifies and links records (indexing).
The Planner lives only on the phone (IndexedDB): it is listed as a phone-only source the builder cannot read.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "tools" / "web_public"
VAULT = ROOT / "vault" / "ZEUS Brain"

DATE_RX = re.compile(r"(20\d\d)-(\d\d)-(\d\d)")


# ---- small helpers ---------------------------------------------------------------------------------------------------------
def rel(p) -> str:
    return pathlib.Path(p).resolve().relative_to(ROOT).as_posix()


def hsh(*parts) -> str:
    return hashlib.sha1("\x1f".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:12]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


_MASKS = (
    (re.compile(r"\.{2,3}\s?\d{3,}"), "…"),                      # account suffixes like ...7372
    (re.compile(r"\b\d{6,}\b"), "#"),                             # long digit runs (account / order ids)
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "(email)"),
    (re.compile(r"https?://\S+"), "(link)"),
)


def safe(s, n: int = 150) -> str:
    """Short public text: markdown stripped, account-like digits / emails / links masked, cut at a word boundary."""
    s = str(s or "")
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"[*_`>#]+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    for rx, rep in _MASKS:
        s = rx.sub(rep, s)
    if len(s) > n:
        cut = s[: n - 1].rsplit(" ", 1)[0]
        s = (cut if len(cut) > n * 0.6 else s[: n - 1]).rstrip(" ,;:-(") + "…"
    return s


def day_of(s) -> str | None:
    m = DATE_RX.search(str(s or ""))
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None


def read_text(p) -> str | None:
    try:
        return pathlib.Path(p).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def read_json(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, "file missing"
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return None, f"not valid JSON ({type(e).__name__})"


def item(id_, kind, date, title, raw, path, refs=(), err=None, ev=None, status=None) -> dict:
    raw = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False, sort_keys=True)
    return {"id": id_, "kind": kind, "date": date, "title": safe(title), "h": hsh(norm(raw)),
            "bytes": len(raw.encode("utf-8")), "refs": sorted(set(refs)), "err": err, "ev": ev, "status": status, "path": path}


def mb(n: int) -> str:
    return f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{n / 1e3:.0f} kB"


ISO_RX = re.compile(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)(?:\.\d+)?\s*(Z|UTC|[+-]\d{2}:?\d{2})$")


def iso_or_day(v: str) -> str | None:
    """A timestamp with a KNOWN offset stays a timestamp (ISO); anything else (no zone, 'ET') becomes its date only."""
    m = ISO_RX.match(str(v).strip())
    if m:
        tz = m.group(3)
        tz = "Z" if tz in ("Z", "UTC") else (tz if ":" in tz else tz[:3] + ":" + tz[3:])
        return f"{m.group(1)}T{m.group(2)}{tz}"
    return day_of(v)


def stamp_of(doc) -> str | None:
    """The file's own build / as-of stamp (never a forward-looking plan date)."""
    if not isinstance(doc, dict):
        return None
    for k in ("asof", "built", "made", "generated", "updated", "data_through", "date", "built_at", "as_of", "day"):
        v = doc.get(k)
        if isinstance(v, str) and day_of(v):
            return iso_or_day(v)
    for k in ("t", "cloud_t", "ts"):
        v = doc.get(k)
        if isinstance(v, (int, float)) and v > 1.5e9:
            import datetime as _dt
            return _dt.datetime.fromtimestamp(v / (1000 if v > 1e12 else 1), _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def note_id(name: str) -> str:
    return "note:" + norm(name)


def rejected_key(body: str) -> str:
    """One key per rejected idea, the same in docs/TESTED_AND_REJECTED.md and the archive's copy (which drops the markdown):
    its title (the text before the first '(' or ':') + its first date."""
    t = re.sub(r"[*_`]+", "", str(body or "")).strip()
    d = day_of(t[:220]) or ""
    t = re.sub(r"^20\d\d-\d\d-\d\d\s*", "", t)
    title = re.split(r"\s\(", t, maxsplit=1)[0]
    return "rejected:" + hsh(norm(title)[:120], d)


# ---- 1. the ZEUS Brain vault -------------------------------------------------------------------------------------------------
FM_RX = re.compile(r"\A---\n(.*?)\n---\n", re.S)
LINK_RX = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
VERDICT_EV = {"rejected": ("rejected", "rejected"), "adopted": ("discovery", "adopted"), "finding": ("discovery", "finding"),
              "adopt-candidate": ("tested", "adopt-candidate (waits for the owner)"), "promising": ("tested", "promising, not adopted")}


def _fm(text: str) -> dict:
    m = FM_RX.match(text)
    if not m:
        return {}
    out, key = {}, None
    for ln in m.group(1).splitlines():
        if re.match(r"^\s+-\s", ln) and key:
            out.setdefault(key, []).append(ln.split("-", 1)[1].strip().strip('"'))
            continue
        mm = re.match(r"^([\w-]+):\s*(.*)$", ln)
        if mm:
            key, v = mm.group(1), mm.group(2).strip()
            out[key] = v.strip('"') if v else []
    return out


def vault() -> dict:
    files = sorted(p for p in VAULT.rglob("*.md")) if VAULT.exists() else []
    items, nbytes, nlinks, bad_fm = [], 0, 0, 0
    for p in files:
        text = read_text(p)
        r = rel(p)
        if text is None:
            items.append(item(note_id(p.stem), None, None, p.stem, "", r, err="unreadable file"))
            continue
        nbytes += len(text.encode("utf-8"))
        fm = _fm(text)
        tags = fm.get("tags") if isinstance(fm.get("tags"), list) else []
        verdict = next((t.split("/", 1)[1] for t in tags if t.startswith("verdict/")), None)
        kind = fm.get("type") or None
        if isinstance(kind, list):
            kind = None
        date = day_of(fm.get("date")) if isinstance(fm.get("date"), str) else None
        title = (fm.get("aliases") or [None])[0] if isinstance(fm.get("aliases"), list) else None
        h1 = re.search(r"^# (.+)$", text, re.M)
        title = title or (h1.group(1) if h1 else p.stem)
        refs = [note_id(x.strip()) for x in LINK_RX.findall(text)]
        nlinks += len(refs)
        src = fm.get("source") if isinstance(fm.get("source"), str) else ""
        if src.startswith("research/") and src.endswith(".md"):
            refs.append("report:" + src[len("research/"):-3].lower())
        err = None if fm else "no frontmatter block"
        bad_fm += 0 if fm else 1
        ev = None
        if verdict in VERDICT_EV and kind == "research":
            k, o = VERDICT_EV[verdict]
            ev = {"k": k, "key": "research:" + p.stem.lower(), "o": o}
        items.append(item(note_id(p.stem), kind, date, title, text, r, refs, err, ev, status=verdict))
    return {"id": "vault", "name": "ZEUS Brain vault", "kind": "Knowledge vault (Obsidian notes)",
            "what": "Notes on trades, days, research, rules, decisions and lessons, written by tools/obsidian_brain.py",
            "paths": ["vault/ZEUS Brain"], "threshold_h": 72, "items": items,
            "jobs": [f"read {len(files):,} notes ({mb(nbytes)}) under vault/ZEUS Brain",
                     f"parsed the frontmatter of {len(files) - bad_fm:,} notes ({bad_fm} without one)",
                     f"collected {nlinks:,} [[links]] and source citations to resolve"]}


# ---- 2. the published knowledge graph -----------------------------------------------------------------------------------------
def kgraph() -> dict:
    p = SITE / "renaissance" / "kgraph.json"
    doc, err = read_json(p)
    items, jobs = [], []
    if doc is None:
        jobs.append(f"renaissance/kgraph.json: {err}")
    else:
        groups = {g[0]: g[1] for g in doc.get("g", []) if isinstance(g, list) and g}
        nodes = doc.get("n", [])
        flat = doc.get("e", [])
        pairs = [(flat[i], flat[i + 1]) for i in range(0, len(flat) - 1, 2)]
        adj = {}
        for a, b in pairs:
            if 0 <= a < len(nodes) and 0 <= b < len(nodes):
                adj.setdefault(a, []).append(b)
        for i, n in enumerate(nodes):
            ok = isinstance(n, list) and len(n) >= 4 and isinstance(n[0], str)
            if not ok:
                items.append(item(f"note:#{i}", None, None, f"node {i}", n, rel(p), err="malformed node row"))
                continue
            kind =list(groups)[n[2]] if isinstance(n[2], int) and 0 <= n[2] < len(groups) else None
            date = day_of(n[7]) if len(n) > 7 and isinstance(n[7], str) else None
            refs = [note_id(nodes[b][0]) for b in adj.get(i, []) if isinstance(nodes[b], list)]
            items.append(item(note_id(n[0]), kind, date, n[1] or n[0], n, rel(p), refs))
        jobs = [f"read renaissance/kgraph.json ({mb(p.stat().st_size)}): {len(nodes):,} nodes, {len(pairs):,} links, {len(groups)} groups",
                "matched every node to a vault note by name (the graph is built from the vault by tools/kgraph_build.py)"]
    return {"id": "kgraph", "name": "Knowledge graph", "kind": "Published graph index",
            "what": "The site's knowledge graph (Knowledge Universe): the vault's notes and links with precomputed positions",
            "paths": ["tools/web_public/renaissance/kgraph.json"], "threshold_h": 72, "items": items, "jobs": jobs}


# ---- 3. research reports ------------------------------------------------------------------------------------------------------
def _archive_status() -> dict:
    doc, _ = read_json(SITE / "archive" / "index.json")
    out = {}
    for w in (doc or {}).get("writeups", []) if isinstance(doc, dict) else []:
        if isinstance(w, dict) and w.get("slug"):
            out[w["slug"].lower()] = w
    return out


def _report_kind(p: pathlib.Path) -> str:
    n = p.name.upper()
    if "/writeups/" in p.as_posix():
        return "writeup"
    for key, k in (("RESULT", "result"), ("PREREG", "pre-registration"), ("DESIGN", "design"), ("REPORT", "report"),
                   ("AUDIT", "audit"), ("LOG", "log"), ("README", "readme"), ("PLAN", "plan"), ("COVERAGE", "coverage")):
        if key in n:
            return k
    return "note"


ARCH_EV = {"rejected": ("rejected", "rejected"), "adopted": ("discovery", "adopted"),
           "adopt-candidate": ("tested", "adopt-candidate (waits for the owner)"), "promising": ("tested", "promising, not adopted")}


def research() -> dict:
    base = ROOT / "research"
    skip = {"findings", "handoff", "dataport"}
    files = []
    for p in sorted(base.rglob("*.md")) if base.exists() else []:
        parts = p.relative_to(base).parts
        if parts[0] in skip:
            continue
        files.append(p)
    arch = _archive_status()
    items, nbytes, undated = [], 0, 0
    for p in files:
        text = read_text(p)
        r = rel(p)
        key = r[len("research/"):-3].lower()
        if text is None:
            items.append(item("report:" + key, None, None, p.stem, "", r, err="unreadable file"))
            continue
        nbytes += len(text.encode("utf-8"))
        date = day_of(p.name) or day_of(p.parent.name)          # never a date found in the text (often a data range, not the report)
        undated += 0 if date else 1
        h1 = re.search(r"^#\s+(.+)$", text, re.M)
        title = h1.group(1) if h1 else p.stem.replace("-", " ")
        kind = _report_kind(p)
        refs = []
        ev, status = None, None
        w = arch.get(p.stem.lower()) if kind == "writeup" else None
        if w:
            status = w.get("status")
            date = date or day_of(w.get("date"))
            if status in ARCH_EV:
                k, o = ARCH_EV[status]
                ev = {"k": k, "key": "research:" + p.stem.lower(), "o": o}
        err = None if text.strip() else "empty file"
        items.append(item("report:" + key, kind, date, title, text, r, refs, err, ev, status))
    return {"id": "research", "name": "Research reports", "kind": "Markdown reports",
            "what": "Write-ups, pre-registrations, results and audits under research/ (each study's own report)",
            "paths": ["research/writeups", "research"], "threshold_h": 7 * 24, "items": items,
            "jobs": [f"read {len(files):,} reports ({mb(nbytes)}) under research/ (findings, handoff pictures and this pipeline's own folder skipped)",
                     f"dated {len(files) - undated:,} from their file / folder name ({undated} by the commit that added them)",
                     f"took the verdict of {sum(1 for i in items if i['status']):,} write-ups from the research archive index"]}


# ---- 4. the findings ledger ---------------------------------------------------------------------------------------------------
CONTRA_RX = re.compile(r"\b(contradict\w*|disagree\w*|conflict\w*)\b", re.I)


def _finding_ev(status: str, text: str, key: str):
    s = status.upper()
    if CONTRA_RX.search(text):
        return {"k": "contradiction", "key": key, "o": "flagged by its own wording (contradict / disagree / conflict)"}
    if "REFUTED" in s or "REJECTED" in s:
        return {"k": "rejected", "key": key, "o": "refuted"}
    if "FIXED" in s:
        return {"k": "correction", "key": key, "o": "found and fixed"}
    if "BRANCH" in s or s.startswith("FIX") or "CARD" in s:
        return {"k": "proposal", "key": key, "o": "proposed (branch / owner card)"}
    if any(w in s for w in ("WATCH", "OPEN", "OWNER", "PENDING")):
        return {"k": "question", "key": key, "o": "open"}
    if "DONE" in s or "FOUND" in s:
        return {"k": "discovery", "key": key, "o": "found"}
    return None


def findings() -> dict:
    p = ROOT / "research" / "findings" / "LEDGER.md"
    text = read_text(p) or ""
    items, year, rows, bullets = [], "2026", 0, 0
    for ln in text.splitlines():
        if ln.startswith("| ") and not ln.startswith("| Date") and not ln.startswith("|---"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 4:
                continue
            rows += 1
            date, finding, status = day_of(cells[0]), cells[1], cells[-1]
            year = (date or "")[:4] or year
            key = "finding:" + hsh(cells[0], finding)
            ev = _finding_ev(status, finding, key)
            err = None if date else "row without a date"
            items.append(item(key, "finding", date, finding, ln, rel(p), err=err, ev=ev, status=safe(status, 60)))
        elif ln.startswith("- "):
            body = ln[2:].strip()
            date = day_of(body[:12])
            if not date:
                m = re.match(r"^(\d\d)-(\d\d)\b", body)
                date = f"{year}-{m.group(1)}-{m.group(2)}" if m else None
            else:
                year = date[:4]
            if not date:
                continue
            bullets += 1
            key = "finding:" + hsh(body[:200])
            up = body.upper()
            if "SKIPPED" in up or "SKIPPED" in up or " SKIPPED" in up or "ROUND SKIPPED" in up:
                ev, kind = None, "round note"
            else:
                st = "REJECTED" if "REJECTED" in up else ("FIXED" if "FIXED" in up else ("WATCH" if "OPEN" in up and "OWNER" in up else ""))
                ev, kind = _finding_ev(st, body, key), "finding"
            title = re.sub(r"^(20\d\d-)?\d\d-\d\d\s*(\d\d:\d\d\s*ET)?\s*", "", body)
            items.append(item(key, kind, date, title, body, rel(p), ev=ev, status=None))
    return {"id": "findings", "name": "Findings ledger", "kind": "Finder-loop ledger",
            "what": "research/findings/LEDGER.md: what each finder round found, refuted, fixed or left open",
            "paths": ["research/findings/LEDGER.md"], "threshold_h": 7 * 24, "items": items,
            "jobs": [f"read research/findings/LEDGER.md ({mb(len(text.encode('utf-8')))}): {rows} table rows, {bullets} dated round notes",
                     "classified each by its status column / wording (REFUTED, FIXED, BRANCH / CARD, WATCH / OPEN, contradict)"]}


# ---- 5. the strategy and its tested-and-rejected list -----------------------------------------------------------------------
def strategy() -> dict:
    sp = ROOT / "STRATEGY.md"
    tp = ROOT / "docs" / "TESTED_AND_REJECTED.md"
    items, jobs = [], []
    st = read_text(sp)
    if st is None:
        jobs.append("STRATEGY.md: file missing")
    else:
        secs = re.split(r"^(#{2,3} .+)$", st, flags=re.M)
        n = 0
        for i in range(1, len(secs) - 1, 2):
            head, body = secs[i].lstrip("# ").strip(), secs[i + 1]
            n += 1
            date = day_of(head) or day_of(body[:400])
            items.append(item("strategy:" + hsh(head), "strategy rule", date, head, head + body, "STRATEGY.md"))
        jobs.append(f"read STRATEGY.md ({mb(len(st.encode('utf-8')))}): {n} rule sections")
    tr = read_text(tp)
    if tr is None:
        jobs.append("docs/TESTED_AND_REJECTED.md: file missing")
    else:
        bullets = []
        for ln in tr.splitlines():
            if ln.startswith("- "):
                bullets.append(ln[2:].strip())
            elif bullets and ln.startswith("  ") and ln.strip():
                bullets[-1] += " " + ln.strip()          # a bullet continues on indented lines
        n, seen = 0, set()
        for body in bullets:
            n += 1
            plain = re.sub(r"[*`]+", "", body)
            date = day_of(plain[:220])
            key = rejected_key(body)
            if key in seen:                       # same title + date twice: tell them apart by their full text
                key = f"{key}:{hsh(norm(body))}"
            seen.add(key)
            title = re.sub(r"^20\d\d-\d\d-\d\d\s*", "", plain)
            items.append(item(key, "rejected idea", date, title, body, "docs/TESTED_AND_REJECTED.md",
                              ev={"k": "rejected", "key": key, "o": "tested and rejected"}))
        jobs.append(f"read docs/TESTED_AND_REJECTED.md (STRATEGY's 'Tested and rejected' list, {mb(len(tr.encode('utf-8')))}): {n} entries")
    return {"id": "strategy", "name": "Strategy file", "kind": "Strategy rules",
            "what": "STRATEGY.md (the live LIT rules) and its full 'Tested and rejected' list",
            "paths": ["STRATEGY.md", "docs/TESTED_AND_REJECTED.md"], "threshold_h": 30 * 24, "items": items, "jobs": jobs}


# ---- 6. the research archive (site) -------------------------------------------------------------------------------------------
def archive() -> dict:
    d = SITE / "archive"
    doc, err = read_json(d / "index.json")
    items, jobs, nruns = [], [], 0
    if doc is None:
        jobs.append(f"archive/index.json: {err}")
    else:
        for w in doc.get("writeups", []):
            if isinstance(w, dict) and w.get("slug"):
                items.append(item("report:writeups/" + w["slug"].lower(), "writeup", day_of(w.get("date")), w.get("title"), w,
                                  "tools/web_public/archive/index.json"))
        for r in doc.get("rejected", []):
            if isinstance(r, dict) and r.get("text"):
                body = r["text"]
                key = rejected_key(body)
                items.append(item(key, "rejected idea", day_of(body[:200]), r.get("title") or body, body,
                                  "tools/web_public/archive/index.json",
                                  ev={"k": "rejected", "key": key, "o": "tested and rejected"}))
        for ds in doc.get("datasets", []):
            if isinstance(ds, dict) and ds.get("name"):
                items.append(item("dataset:" + ds["name"].lower(), "dataset", day_of(doc.get("built")),   # checked when the archive was built
                                  f"{ds['name']}: {ds.get('rows', '?'):,} rows {ds.get('first', '?')} to {ds.get('last', '?')}"
                                  if isinstance(ds.get("rows"), int) else ds["name"], ds, "tools/web_public/archive/index.json"))
        cols = doc.get("cols") or []
        ix = {c: i for i, c in enumerate(cols)}
        shards = [("index.json", doc)]
        for s in sorted(d.glob("runs-*.json")):
            sd, serr = read_json(s)
            if sd is None:
                jobs.append(f"{s.name}: {serr}")
                continue
            shards.append((s.name, sd))
        for sname, sd in shards:
            for r in sd.get("runs", []):
                nruns += 1
                ok = isinstance(r, list) and len(r) >= len(cols) and isinstance(r[0], str)
                if not ok:
                    items.append(item(f"run:#{nruns}", None, None, f"run {nruns}", r, f"tools/web_public/archive/{sname}",
                                      err="malformed run row"))
                    continue
                b = str(r[ix.get("built", 6)] or "")
                date = ("20" + b) if re.match(r"^\d\d-\d\d-\d\d$", b) else day_of(b)
                verdict = r[ix.get("verdict", 4)]
                status = r[ix.get("status", 5)]
                kind = "backtest run"
                refs = []
                wu = r[ix["writeup"]] if "writeup" in ix else None
                if isinstance(wu, str) and wu:
                    refs.append("report:writeups/" + wu.lower())
                items.append(item("run:" + r[0].lower(), kind, date, r[ix.get("title", 1)], r, f"tools/web_public/archive/{sname}",
                                  refs, status=f"{status}" + ("" if verdict in (None, "") else f" / verdict {verdict}")))
        c = doc.get("counts") or {}
        jobs = [f"read archive/index.json (built {doc.get('built', '?')}): {len(doc.get('writeups', []))} write-ups, "
                f"{len(doc.get('rejected', []))} rejected ideas, {len(doc.get('datasets', []))} datasets",
                f"read {nruns:,} stored backtest runs from the index + runs-*.json shards (the index counts {c.get('runs', '?')})"] + jobs
    return {"id": "archive", "name": "Research archive", "kind": "Site research JSON",
            "what": "The site's research archive: every stored backtest run, write-up, rejected idea and dataset",
            "paths": ["tools/web_public/archive/index.json", "tools/web_public/archive"], "threshold_h": 14 * 24,
            "items": items, "jobs": jobs}


# ---- 7. the site's trading JSON ---------------------------------------------------------------------------------------------
DEMO_RX = re.compile(r"(fixture|demo|sample|example)", re.I)


def trading() -> dict:
    items, jobs = [], []
    tp = SITE / "trading" / "trades.json"
    doc, err = read_json(tp)
    if doc is None:
        jobs.append(f"trading/trades.json: {err}")
    else:
        n = 0
        for t in doc.get("trades", []):
            n += 1
            if not isinstance(t, dict) or not t.get("id"):
                items.append(item(f"trade:#{n}", None, None, f"trade {n}", t, rel(tp), err="trade without an id"))
                continue
            day, hm, bot, side = t.get("day"), str(t.get("hm") or ""), str(t.get("bot") or ""), str(t.get("side") or "")
            kind = f"{t.get('src') or 'unknown'} trade"
            refs = []
            if day and hm and bot and side:
                refs.append(note_id(f"Trade {day} {hm.replace(':', '')} {bot} {side.lower()}"))
            if day:
                refs.append(note_id(f"Day {day}"))
            usd = t.get("usd")
            title = f"{bot} {side.lower()} {day} {hm}" + (f", {usd:+,.0f} $" if isinstance(usd, (int, float)) else "")
            items.append(item("trade:" + str(t["id"]).lower(), kind, day_of(day), title, t, rel(tp), refs,
                              err=None if day_of(day) else "trade without a day"))
        jobs.append(f"read trading/trades.json ({mb(tp.stat().st_size)}): {n} trades (backtest + recorded), built from {doc.get('built_from', '?')}")
    singles = [("edge.json", "edge health snapshot"), ("business/payday.json", "payout plan table")]
    nq = sorted((SITE / "nq").glob("*.json"))
    for name, kind in singles + [(f"nq/{p.name}", "NQ page data") for p in nq]:
        p = SITE / name
        d, e = read_json(p)
        if d is None:
            items.append(item("site:" + name, kind, None, name, "", rel(p) if p.exists() else f"tools/web_public/{name}", err=e))
            continue
        err = None
        if DEMO_RX.search(name):
            err = "demo / fixture data (not indexed)"
        st = stamp_of(d)
        if not err and not st:
            err = "no build / as-of stamp inside"
        items.append(item("site:" + name, kind, st, f"{name}" + (f" (as of {st[:10]})" if st else ""), d, rel(p), err=err))
    jobs.append(f"read {len(singles) + len(nq)} more site data files (edge.json, business/payday.json, nq/*.json): their own build stamps")
    return {"id": "trading", "name": "Trading data", "kind": "Site trading JSON",
            "what": "The site's published trading data: trades (backtest and recorded), edge health, payout plan, NQ page data",
            "paths": ["tools/web_public/trading/trades.json", "tools/web_public/edge.json", "tools/web_public/business/payday.json",
                      "tools/web_public/nq"], "threshold_h": 48, "items": items, "jobs": jobs}


# ---- 8. Nexus: the ChatGPT / Claude bridge -------------------------------------------------------------------------------------
def nexus() -> dict:
    items, jobs = [], []
    q = ROOT / "handoff" / "QUEUE.md"
    qt = read_text(q)
    if qt is None:
        jobs.append("handoff/QUEUE.md: file missing")
    else:
        n = 0
        for ln in qt.splitlines():
            m = re.match(r"^- \[( |x|X)\] \*\*([\w-]+)\*\*:?\s*(.*)$", ln)
            if not m:
                continue
            n += 1
            done = m.group(1).lower() == "x"
            items.append(item("task:" + m.group(2).lower(), "assignment (done)" if done else "assignment (open)", None,
                              f"{m.group(2)}: {m.group(3)}", ln, "handoff/QUEUE.md", status="done" if done else "open"))
        jobs.append(f"read handoff/QUEUE.md: {n} assignments for ChatGPT / Codex")
    dd = ROOT / "handoff" / "done"
    done = sorted(p for p in dd.glob("*.md") if p.name != "README.md") if dd.exists() else []
    for p in done:
        t = read_text(p) or ""
        h1 = re.search(r"^#\s+(.+)$", t, re.M)
        items.append(item("receipt:" + p.stem.lower(), "receipt", day_of(p.stem) or day_of(t[:600]), h1.group(1) if h1 else p.stem,
                          t, rel(p), refs=["task:" + p.stem.lower()], err=None if t.strip() else "empty receipt"))
    jobs.append(f"read {len(done)} receipts in handoff/done/")
    jp = SITE / "bridge" / "jobs.json"
    jd, je = read_json(jp)
    dl, _ = read_json(SITE / "bridge" / "deliveries.json")
    delivered = set((dl or {}).get("jobs", {}) or {}) if isinstance(dl, dict) else set()
    if jd is None:
        jobs.append(f"bridge/jobs.json: {je}")
    else:
        for j in jd.get("jobs", []):
            if isinstance(j, dict) and j.get("id"):
                st = "delivered" if j["id"] in delivered else "waiting"
                items.append(item("job:" + j["id"].lower(), f"bridge job ({st})", None, j.get("title") or j["id"],
                                  {k: j.get(k) for k in ("id", "cat", "title", "makes", "tool")}, rel(jp), status=st))
        jobs.append(f"read bridge/jobs.json: {len(jd.get('jobs', []))} jobs; bridge/deliveries.json: {len(delivered)} delivered")
    return {"id": "nexus", "name": "Nexus bridge", "kind": "ChatGPT / Claude handoff",
            "what": "The ChatGPT / Claude bridge: the work queue, receipts of finished work and the bridge jobs",
            "paths": ["handoff/QUEUE.md", "handoff/done", "tools/web_public/bridge/jobs.json", "tools/web_public/bridge/deliveries.json"],
            "threshold_h": 14 * 24, "items": items, "jobs": jobs}


# ---- 9. money machines -----------------------------------------------------------------------------------------------------------
MONEY_APPS = ("mercury", "chrysos", "sibyl", "oikos", "arbiter", "mint")


def money() -> dict:
    items, jobs = [], []
    for app in MONEY_APPS:
        for name in ("fixture.json", "jarvis.json"):
            p = SITE / app / name
            if not p.exists():
                continue
            d, e = read_json(p)
            if d is None:
                items.append(item(f"money:{app}/{name}", None, None, f"{app} {name}", "", rel(p), err=e))
                continue
            st = (d.get("status") if isinstance(d.get("status"), str) else (d.get("status") or {}).get("label")) if isinstance(d, dict) else None
            demo = name == "fixture.json" or bool(DEMO_RX.search(str(st or ""))) or str(st or "").lower() in ("demo data", "sample")
            items.append(item(f"money:{app}/{name}", "money machine card" if name == "jarvis.json" else "money machine data",
                              stamp_of(d), f"{app.capitalize()} {name}" + (f" ({st})" if st else ""), d, rel(p),
                              err="sample / demo data only in the repo (the real scans run on the PC)" if demo else None))
    jobs.append(f"read {len(items)} money-machine files ({', '.join(MONEY_APPS)}): fixture.json + jarvis.json")
    jobs.append("the real money-machine scans (tools/money_engine.py) write on the PC; the repo holds samples only")
    return {"id": "money", "name": "Money machines", "kind": "Paper scanners",
            "what": "Mercury, Chrysos, Sibyl, Oikos, Arbiter, Mint: paper-only scanners (they watch and suggest, never buy)",
            "paths": [f"tools/web_public/{a}" for a in MONEY_APPS], "threshold_h": 48, "items": items, "jobs": jobs}


# ---- 10-12. CHRONOS, ATHENA, PROMETHEUS ----------------------------------------------------------------------------------------
def chronos() -> dict:
    items, jobs = [], []
    try:
        import sys
        sys.path.insert(0, str(ROOT))
        from tools.cronos import registry as REG
        tasks = REG.TASKS
    except Exception as e:  # noqa: BLE001
        tasks = ()
        jobs.append(f"tools/cronos/registry.py could not be read ({type(e).__name__})")
    limits = {}
    for t in tasks:
        files = [f for f in t.files if f != "jarvis.json"] or list(t.files)
        card, _ = read_json(SITE / t.app / "jarvis.json") if t.card else (None, None)
        for f in files:
            p = SITE / t.app / f
            d, e = read_json(p)
            st = stamp_of(d) or stamp_of(card)
            err = e if d is None else (None if st else "no run stamp inside")
            if d is not None and isinstance(d, dict) and d.get("demo") is True:
                err = "demo output (the task has not published real data here)"
            limits[f"output:{t.name}/{f}"] = t.max_age_h
            items.append(item(f"output:{t.name}/{f}".lower(), f"{t.cadence} output", st, f"{t.name.upper()}: {t.app}/{f}",
                              d if d is not None else "", f"tools/web_public/{t.app}/{f}", err=err))
    jobs.append(f"read the CRONOS task list (tools/cronos/registry.py): {len(tasks)} tasks; opened each task's published output and card")
    jobs.append("staleness limits come from each task's own max_age_h (weekday hours: nightly 36 h, weekly 156 h)")
    return {"id": "chronos", "name": "CHRONOS jobs", "kind": "Scheduled research jobs",
            "what": "What the CRONOS scheduler publishes: Data City, Kalshi City, FATES, ODEON, PANTHEON, DAPHNE, PROMETHEUS",
            "paths": ["tools/cronos/registry.py"] + sorted({f"tools/web_public/{t.app}" for t in tasks}),
            "threshold_h": max(limits.values()) if limits else 36, "limits": limits, "items": items, "jobs": jobs}


def athena() -> dict:
    items, jobs = [], []
    mp = ROOT / "research" / "athena" / "manifest.json"
    m, e = read_json(mp)
    if m is None:
        jobs.append(f"research/athena/manifest.json: {e}")
    else:
        ok = 0
        for path, meta in sorted((m.get("outputs") or {}).items()):
            p = ROOT / path
            err = None
            if not p.exists():
                err = "listed in the manifest but not in this checkout"
            else:
                sha = hashlib.sha256(p.read_bytes()).hexdigest()
                if meta.get("sha256") and sha != meta["sha256"]:
                    err = "sha256 differs from the manifest"
                else:
                    ok += 1
            rows = meta.get("rows")
            items.append(item("athena:" + path.lower(), "ATHENA table", day_of(meta.get("last_date")),
                              f"{pathlib.Path(path).name}: {rows:,} rows to {meta.get('last_date', '?')}" if isinstance(rows, int) else pathlib.Path(path).name,
                              meta, path, err=err))
        jobs.append(f"read research/athena/manifest.json: {len(m.get('outputs') or {})} tables; checked each file's sha256 against it ({ok} match)")
    fl = ROOT / "research" / "athena" / "first_look.json"
    d, e = read_json(fl)
    if d is not None:
        items.append(item("athena:first_look", "ATHENA summary", stamp_of(d), "ATHENA first look", d, rel(fl)))
    return {"id": "athena", "name": "ATHENA tables", "kind": "Research data tables",
            "what": "ATHENA's market-state, liquidity-event, order-flow and trade-feature tables (research/athena)",
            "paths": ["research/athena"], "threshold_h": 14 * 24, "items": items, "jobs": jobs}


def prometheus() -> dict:
    items, jobs = [], []
    p = ROOT / "research" / "prometheus" / "forge_results.json"
    d, e = read_json(p)
    if d is None:
        jobs.append(f"research/prometheus/forge_results.json: {e}")
    else:
        built = day_of(d.get("built"))
        prop = bool(d.get("proposal"))
        for g in d.get("hall_of_fame", []):
            if not isinstance(g, dict):
                continue
            diff = g.get("diff") or {}
            title = f"Forge genome {g.get('id')} (gen {g.get('gen')}): " + ", ".join(
                f"{k} {v[0]}→{v[1]}" for k, v in list(diff.items())[:4] if isinstance(v, list) and len(v) == 2)
            key = f"genome:{g.get('id')}:{built}"
            items.append(item(key, "forge genome", built, title, g, rel(p),
                              ev={"k": "tested", "key": key, "o": "proposed to the owner" if prop else "not proposed (failed the H2 check or honesty gates)"}))
        jobs.append(f"read research/prometheus/forge_results.json (built {d.get('built', '?')}): {len(d.get('hall_of_fame', []))} hall-of-fame genomes, "
                    f"proposal = {str(prop).lower()}")
    fp = SITE / "prometheus" / "forge.json"
    f, fe = read_json(fp)
    if f is not None:
        demo = bool(f.get("demo"))
        items.append(item("output:prometheus/forge.json", "weekly output", stamp_of(f), "PROMETHEUS forge (site copy)", f, rel(fp),
                          err="demo output" if demo else None))
    return {"id": "prometheus", "name": "PROMETHEUS", "kind": "Strategy-evolution research",
            "what": "PROMETHEUS: the LIT evolution forge (H1 pick, H2 check); research only, never a live file",
            "paths": ["research/prometheus/forge_results.json", "tools/web_public/prometheus/forge.json"], "threshold_h": 14 * 24,
            "items": items, "jobs": jobs}


def planner() -> dict:
    return {"id": "planner", "name": "Planner", "kind": "Phone-only data", "phone_only": True,
            "what": "The owner's Planner lives only on the phone (IndexedDB). The builder cannot read it, so nothing is indexed from it",
            "paths": [], "threshold_h": None, "items": [],
            "jobs": ["not read: phone-only (stays on the device unless the owner sends it)"]}


ADAPTERS = (vault, research, findings, strategy, archive, trading, kgraph, nexus, chronos, athena, prometheus, money, planner)
