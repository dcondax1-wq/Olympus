"""MNEMOSYNE: the permanent memory (AEGIS Doc 2). One registry of what was tried, what broke, what the owner decided and which
strategy version ran when, so no agent re-tests a rejected idea or re-learns an incident. Research memory only: nothing here
changes a bot, a model file or an account.

    python tools/mnemosyne.py search "atlas opening 5 minutes"     # before ANY new test: is it already in memory?
    python tools/mnemosyne.py search "fleet cap" --kind rejected
    python tools/mnemosyne.py list --kind incident --since 2026-12-01
    python tools/mnemosyne.py add --kind rejected --title "..." --result "... $" --evidence research/...md [--date] [--tags a,b]
    python tools/mnemosyne.py import                                # merge the machine sources (below); never deletes an entry
    python tools/mnemosyne.py check                                 # validate (exit 1 on a problem): fields, kinds, dates, unique ids
    python tools/mnemosyne.py stats

Registry: research/mnemosyne/registry.json  {"v": 1, "entries": [...]}; one entry =
  id        unique, "<date>-<kind>-<slug>" (lowercase a-z 0-9 - . _), never reused
  date      YYYY-MM-DD the result / event / decision happened (null when the source gives none: "undated" in the id)
  kind      experiment | rejected | incident | decision | version
  title     one line, plain words
  result    what came out, in plain words with $ where the source has them
  evidence  the repo path that proves it (a write-up, a result file, STATE.md ...)
  source    where the entry was imported from ("manual" for hand entries)
  tags      lowercase words (lit, atlas, blitz, kalshi, orderflow, sizing, ops, data, ...)
Sources merged by `import`: research/registry/experiments.jsonl (every row), docs/TESTED_AND_REJECTED.md (every bullet and
sub-bullet), research/findings/LEDGER.md (its dated table rows), research/handoff/2026-11-20/TOP25_IDEAS.txt (the 25 known
ideas), git history of live_model_lit.json / live_model.json / second_model.json (versions; needs the full history, a shallow
clone adds nothing). Hand entries (incidents, owner decisions) are added with `add` and kept forever.
Rules: no account ids, no owner name, no secrets (check refuses an entry that looks like one). Stdlib only.
"""
from __future__ import annotations

import argparse
import datetime as dt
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
REG = os.path.join(ROOT, "research", "mnemosyne", "registry.json")
KINDS = ("experiment", "rejected", "incident", "decision", "version")
FIELDS = ("id", "date", "kind", "title", "result", "evidence", "source", "tags")
ID_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}|undated)-(experiment|rejected|incident|decision|version)-[a-z0-9][a-z0-9._-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# things that must never be in memory: tokens, keys, e-mail addresses, long digit runs (account ids)
PRIVATE_RE = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|xox[abp]-[A-Za-z0-9-]{10,}|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"
                        r"|\b\d{7,}\b)")
# personal matters (taxes, insurance, family) are the owner's, not research memory: imported rows that mention them are skipped
PERSONAL_RE = re.compile(r"(?i)\btax|\b1040\b|\bhsa\b|parents|medicaid|insurance|health cover|tax dependent|stablecoin|\birs\b")
ACCT_FRAG = re.compile(r"\.\.\.\s?\d{3,4}\b")
STOP = set("a an the and or of to in on at for with by is it as be was were this that from into not no vs per".split())


# ------------------------------------------------------------------------------------------------ store
def load(path=REG) -> dict:
    if not os.path.exists(path):
        return {"v": 1, "entries": []}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(doc: dict, path=REG) -> None:
    doc["entries"] = sorted(doc["entries"], key=lambda e: (e.get("date") or "0000", e["kind"], e["id"]))
    doc["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc["counts"] = {k: sum(1 for e in doc["entries"] if e["kind"] == k) for k in KINDS}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write('{"v": 1, "what": ' + json.dumps(doc.get("what") or WHAT, ensure_ascii=False)
                 + ', "updated": ' + json.dumps(doc["updated"]) + ', "counts": ' + json.dumps(doc["counts"]) + ', "entries": [\n')
        fh.write(",\n".join(json.dumps(e, ensure_ascii=False) for e in doc["entries"]))
        fh.write("\n]}\n")
    os.replace(tmp, path)


WHAT = ("MNEMOSYNE: the permanent memory of tested ideas (experiment / rejected), incidents, owner decisions and live strategy "
        "versions. Search it before any new test: python tools/mnemosyne.py search \"<idea>\". tools/mnemosyne.py has the rules.")


def slug(s: str, n: int = 56) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return (s[:n].rstrip("-") or "x")


def make_id(date, kind, title, taken) -> str:
    base = f"{date or 'undated'}-{kind}-{slug(title)}"
    i, out = 2, base
    while out in taken:
        out, i = f"{base}-{i}", i + 1
    return out


def validate(doc: dict) -> list:
    """Problems as plain lines; [] = valid."""
    bad = []
    if not isinstance(doc, dict) or doc.get("v") != 1 or not isinstance(doc.get("entries"), list):
        return ["registry must be {\"v\": 1, \"entries\": [...]}"]
    seen = set()
    for i, e in enumerate(doc["entries"]):
        where = f"entry {i} ({e.get('id') if isinstance(e, dict) else '?'})"
        if not isinstance(e, dict):
            bad.append(f"{where}: not an object")
            continue
        for f in FIELDS:
            if f not in e:
                bad.append(f"{where}: missing {f}")
        if e.get("kind") not in KINDS:
            bad.append(f"{where}: kind {e.get('kind')!r} not in {KINDS}")
        if e.get("date") is not None and not DATE_RE.match(str(e.get("date"))):
            bad.append(f"{where}: date {e.get('date')!r} is not YYYY-MM-DD or null")
        if not ID_RE.match(str(e.get("id", ""))):
            bad.append(f"{where}: id must look like <date>-<kind>-<slug>")
        if e.get("id") in seen:
            bad.append(f"{where}: duplicate id")
        seen.add(e.get("id"))
        if not str(e.get("title") or "").strip() or not str(e.get("result") or "").strip():
            bad.append(f"{where}: empty title or result")
        if not isinstance(e.get("tags"), list):
            bad.append(f"{where}: tags must be a list")
        text = " ".join(str(e.get(k) or "") for k in ("title", "result", "evidence"))
        if ACCT_FRAG.search(text):
            bad.append(f"{where}: carries an account number fragment (...1234): write ...#### instead")
        if PRIVATE_RE.search(text):
            bad.append(f"{where}: looks like a secret, an e-mail or an account id: {PRIVATE_RE.search(text).group(0)[:12]}...")
    return bad


def add(doc: dict, kind: str, title: str, result: str, evidence: str, date=None, tags=(), source="manual", id=None, **extra) -> dict:
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    if date is not None and not DATE_RE.match(date):
        raise ValueError("date must be YYYY-MM-DD")
    taken = {e["id"] for e in doc["entries"]}
    eid = id or make_id(date, kind, title, taken)
    if eid in taken:
        raise ValueError(f"duplicate id {eid}")
    e = {"id": eid, "date": date, "kind": kind, "title": " ".join(title.split())[:200], "result": " ".join(result.split())[:900],
         "evidence": evidence, "source": source, "tags": sorted({t.strip().lower() for t in tags if t and t.strip()}), **extra}
    bad = validate({"v": 1, "entries": [e]})
    if bad:
        raise ValueError("; ".join(bad))
    doc["entries"].append(e)
    return e


# ------------------------------------------------------------------------------------------------ search
def words(s: str) -> list:
    return [w for w in re.findall(r"[a-z0-9$/+.-]+", str(s).lower().replace("s/r", "sr")) if w not in STOP and len(w) > 1]


def search(doc: dict, query: str, kind=None, n=10) -> list:
    """Entries ranked by word overlap with the query (title x3, tags x2, result x1); ties -> newest first."""
    q = set(words(query))
    if not q:
        return []
    scored = []
    for e in doc["entries"]:
        if kind and e["kind"] != kind:
            continue
        tw, gw, rw = set(words(e["title"])), set(e.get("tags") or []), set(words(e["result"]))
        s = 3 * len(q & tw) + 2 * len(q & gw) + len(q & rw)
        if s:
            scored.append((s, e.get("date") or "", e))
    scored.sort(key=lambda x: (-x[0], x[1]), reverse=False)
    scored.sort(key=lambda x: -x[0])
    return [dict(e, score=s) for s, _, e in scored[:n]]


# ------------------------------------------------------------------------------------------------ importers
DATE_IN = re.compile(r"(20\d{2}-\d{2}-\d{2})")
USD_IN = re.compile(r"[-+−]?\$[\d,]+(?:\.\d+)?k?")
TAGS = {"lit": r"\blit\b|zlarior", "atlas": r"\batlas\b|\bema\b|\bmacd\b|s/r|\bsr\b", "blitz": r"blitz", "kalshi": r"kalshi",
        "orderflow": r"order[- ]?flow|\bcvd\b|\bof\b|footprint|delta", "sizing": r"siz(e|ing)|room_f|micros|risk \$",
        "eval": r"\beval", "funded": r"funded|payout", "ops": r"\bpc\b|ninjatrader|server|feed|bot |ntfy|telegram|update",
        "data": r"\bdata\b|bars|export|tick", "news": r"news|fomc|cpi|nfp", "ict": r"\bict\b|fvg|silver bullet|smt",
        "es": r"\bes\b|\bmes\b", "regime": r"regime|vix|drift"}


def tag_text(text: str) -> list:
    t = text.lower()
    return sorted(k for k, rx in TAGS.items() if re.search(rx, t))


def _git_files() -> set:
    try:
        p = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True, timeout=60)
        return set(p.stdout.splitlines()) if p.returncode == 0 else set()
    except (OSError, subprocess.SubprocessError):
        return set()


def resolve_evidence(text: str, files: set, default: str) -> str:
    """The first backticked / plain repo path in text that exists (a bare write-up name is looked up in research/writeups/)."""
    cands = re.findall(r"`([^`\s]+)`", text) + re.findall(r"((?:research|docs|tools|engine)/[\w./-]+)", text)
    for c in cands:
        c = c.strip("`.,;:()")
        for p in (c, f"research/writeups/{c}", f"docs/{c}"):
            if p in files or any(f.startswith(p.rstrip("/") + "/") for f in files if p.endswith("/")):
                return p
            if os.path.exists(os.path.join(ROOT, p)):
                return p
    return default


def _plain(s: str) -> str:
    s = re.sub(r"\*\*|`", "", s)
    s = ACCT_FRAG.sub("...####", s)                          # never an account number fragment, even a last-4
    return " ".join(s.split())


def from_experiments(rows: list) -> list:
    out = []
    for r in rows:
        met = r.get("metrics") or {}
        m = "; ".join(f"{k}: {v.get('trades', '?')} trades, PF {v.get('PF', '?')}, net ${v.get('net_usd', '?')}"
                      for k, v in list(met.items())[:4] if isinstance(v, dict))
        kind = "rejected" if r.get("verdict") == "REJECTED" else "experiment"
        out.append({"id": None, "src_id": r["id"], "date": r.get("date"), "kind": kind, "title": r["title"],
                    "result": f"{r.get('verdict')}: {r.get('why', '')}" + (f" ({m})" if m else ""), "evidence": r.get("report") or "research/registry/experiments.jsonl",
                    "source": "research/registry/experiments.jsonl", "tags": sorted({str(r.get("family") or "").lower(), *tag_text(r["title"] + " " + str(r.get("target")))} - {""})})
    return out


def from_rejected_md(text: str, files: set) -> list:
    """docs/TESTED_AND_REJECTED.md: every '- ' bullet (and '  - ' sub-bullet, titled under its parent)."""
    out, parent = [], None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^( {0,4})- (.*)$", ln)
        if not m:
            i += 1
            continue
        body = m.group(2)
        j = i + 1
        while j < len(lines) and lines[j].strip() and not re.match(r"^ {0,4}- ", lines[j]) and not lines[j].startswith("#"):
            body += " " + lines[j].strip()
            j += 1
        sub = len(m.group(1)) >= 2
        bm = re.match(r"^\*\*(.+?)\*\*:?\s*(.*)$", body)
        if bm:
            title, rest = bm.group(1), bm.group(2)
        else:
            cut = re.split(r"(?<=\S)[:(]\s|\s—\s|\s-\s", body, maxsplit=1)
            title, rest = cut[0], (cut[1] if len(cut) > 1 else body)
        title = _plain(re.sub(r"\s*\(.*$", "", title)) or _plain(title)
        title = re.sub(r"^20\d{2}-\d{2}-\d{2}\s+", "", title)
        if sub and parent:
            title = f"{parent[:60]}: {title}"
        else:
            parent = title
        dm = DATE_IN.search(body)
        out.append({"id": None, "date": dm.group(1) if dm else None, "kind": "rejected", "title": title[:200],
                    "result": _plain(rest or body)[:900], "evidence": resolve_evidence(body, files, "docs/TESTED_AND_REJECTED.md"),
                    "source": "docs/TESTED_AND_REJECTED.md", "tags": tag_text(body)})
        i = j
    return out


def from_findings(text: str, files: set) -> list:
    """research/findings/LEDGER.md table rows: | date | finding | $ / risk | status |."""
    out = []
    for ln in text.splitlines():
        m = re.match(r"^\|\s*(20\d{2}-\d{2}-\d{2})[^|]*\|(.+?)\|(.*?)\|(.*?)\|\s*$", ln)
        if not m:
            continue
        date, finding, usd, status = m.group(1), _plain(m.group(2)), _plain(m.group(3)), _plain(m.group(4))
        if status.upper().startswith("SKIPPED"):
            continue
        kind = "rejected" if status.upper().startswith("REFUTED") else "incident"
        out.append({"id": None, "date": date, "kind": kind, "title": finding[:160],
                    "result": f"{finding} | $ / risk: {usd or '-'} | status: {status}"[:900],
                    "evidence": resolve_evidence(status + " " + finding, files, "research/findings/LEDGER.md"),
                    "source": "research/findings/LEDGER.md", "tags": tag_text(finding + " " + usd)})
    return out


def from_top25(text: str) -> list:
    out = []
    blocks = re.split(r"\n(?=\s*\d{1,2}\. \[)", "\n" + text)
    for b in blocks:
        m = re.match(r"\s*(\d{1,2})\. \[(\w+)\]\s*(.+)", b.strip())
        if not m:
            continue
        n, cat, title = m.group(1), m.group(2), m.group(3).strip()
        usd = re.search(r"\$:\s*(.+)", b)
        why = b.strip().splitlines()[1].strip() if len(b.strip().splitlines()) > 1 else ""
        out.append({"id": None, "date": "2026-11-20", "kind": "experiment", "title": f"Idea #{n}: {title}"[:200],
                    "result": f"IDEA on the 2026-11-20 TOP25 list (known; status of each in research/findings/LEDGER.md). {why} "
                              + (f"$: {usd.group(1).split('|')[0].strip()}" if usd else ""),
                    "evidence": "research/handoff/2026-11-20/TOP25_IDEAS.txt", "source": "research/handoff/2026-11-20/TOP25_IDEAS.txt",
                    "tags": sorted({"idea", cat.lower(), *tag_text(title)})})
    return out


def from_git_versions(paths=("live_model_lit.json", "live_model.json", "second_model.json")) -> list:
    out, seen = [], set()
    for p in paths:
        try:
            r = subprocess.run(["git", "-C", ROOT, "log", "--format=%h%x09%ad%x09%s", "--date=short", "--", p],
                               capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            continue
        for ln in r.stdout.splitlines():
            try:
                sha, date, subj = ln.split("\t", 2)
            except ValueError:
                continue
            if re.match(r"(?i)wip|merge|land |checkpoint", subj) or (sha, p) in seen:
                continue
            seen.add((sha, p))
            out.append({"id": None, "src_id": f"{date}-version-{sha}-{slug(p, 20)}", "date": date, "kind": "version",
                        "title": f"{p}: {subj}"[:200], "result": f"Live model file {p} changed in commit {sha}: {subj}"[:900],
                        "evidence": p, "source": "git log", "tags": sorted({"version", *tag_text(p + ' ' + subj)})})
    return out


def merge(doc: dict, new: list) -> int:
    """Add imported entries not already present (same source + same title + same date, or the same src_id). Never deletes."""
    have = {(e.get("source"), e.get("title"), e.get("date")) for e in doc["entries"]}
    have_src = {e.get("src_id") for e in doc["entries"] if e.get("src_id")}
    taken = {e["id"] for e in doc["entries"]}
    n = 0
    for e in new:
        if PERSONAL_RE.search(e["title"] + " " + e["result"]):
            continue
        key = (e["source"], e["title"][:200], e["date"])
        if key in have or (e.get("src_id") and e["src_id"] in have_src):
            continue
        e = dict(e)
        if e.get("src_id") and ID_RE.match(e["src_id"]) and e["src_id"] not in taken:
            e["id"] = e["src_id"]
        else:
            e["id"] = make_id(e["date"], e["kind"], e["title"], taken)
        if not e.get("src_id"):
            e.pop("src_id", None)
        if validate({"v": 1, "entries": [e]}):
            continue
        doc["entries"].append(e)
        taken.add(e["id"])
        have.add(key)
        n += 1
    return n


def import_all(doc: dict, log=print) -> dict:
    files = _git_files()
    got = {}
    p = os.path.join(ROOT, "research", "registry", "experiments.jsonl")
    if os.path.exists(p):
        rows = [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
        got["experiments.jsonl"] = merge(doc, from_experiments(rows))
    p = os.path.join(ROOT, "docs", "TESTED_AND_REJECTED.md")
    if os.path.exists(p):
        got["TESTED_AND_REJECTED.md"] = merge(doc, from_rejected_md(open(p, encoding="utf-8").read(), files))
    p = os.path.join(ROOT, "research", "findings", "LEDGER.md")
    if os.path.exists(p):
        got["findings LEDGER.md"] = merge(doc, from_findings(open(p, encoding="utf-8").read(), files))
    raw = None
    p = os.path.join(ROOT, "research", "handoff", "2026-11-20", "TOP25_IDEAS.txt")
    if os.path.exists(p):
        raw = open(p, encoding="utf-8").read()
    else:
        try:
            r = subprocess.run(["git", "-C", ROOT, "show", "HEAD:research/handoff/2026-11-20/TOP25_IDEAS.txt"], capture_output=True, text=True, timeout=60)
            raw = r.stdout if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            raw = None
    if raw:
        got["TOP25_IDEAS.txt"] = merge(doc, from_top25(raw))
    got["git versions"] = merge(doc, from_git_versions())
    log("import: " + ", ".join(f"{k} +{v}" for k, v in got.items()))
    return got


# ------------------------------------------------------------------------------------------------ CLI
def _show(e, long=False):
    d = e.get("date") or "undated"
    line = f"{d}  {e['kind']:<10} {e['title'][:110]}"
    if long:
        line += f"\n            {e['result'][:300]}\n            evidence: {e['evidence']}   id: {e['id']}"
    return line


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python tools/mnemosyne.py", description="MNEMOSYNE: the permanent research / ops memory")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search")
    s.add_argument("query", nargs="+", help="words (several are fine: search far draw target)")
    s.add_argument("--kind", choices=KINDS)
    s.add_argument("-n", type=int, default=10)
    s = sp.add_parser("list")
    s.add_argument("--kind", choices=KINDS)
    s.add_argument("--tag")
    s.add_argument("--since")
    s.add_argument("-n", type=int, default=50)
    s = sp.add_parser("add")
    s.add_argument("--kind", choices=KINDS, required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--result", required=True)
    s.add_argument("--evidence", required=True)
    s.add_argument("--date", default=dt.date.today().isoformat())
    s.add_argument("--tags", default="")
    sp.add_parser("import")
    sp.add_parser("check")
    sp.add_parser("stats")
    ap.add_argument("--registry", default=REG)
    a = ap.parse_args(argv)
    doc = load(a.registry)
    if a.cmd == "search":
        hits = search(doc, " ".join(a.query), a.kind, a.n)
        rej = [h for h in hits if h["kind"] == "rejected" and h["score"] >= 6]
        for h in hits:
            print(_show(h, long=True))
        if not hits:
            print("nothing in memory matches: new ground (still read docs/TESTED_AND_REJECTED.md for wording it may miss)")
        elif rej:
            print(f"\nCAREFUL: {len(rej)} close REJECTED match(es) above. Do not re-test without a genuinely new idea.")
        return 0
    if a.cmd == "list":
        L = [e for e in doc["entries"] if (not a.kind or e["kind"] == a.kind) and (not a.tag or a.tag in e.get("tags", []))
             and (not a.since or (e.get("date") or "") >= a.since)]
        for e in L[-a.n:]:
            print(_show(e))
        print(f"{len(L)} entr{'y' if len(L) == 1 else 'ies'}")
        return 0
    if a.cmd == "add":
        e = add(doc, a.kind, a.title, a.result, a.evidence, a.date, a.tags.split(","))
        save(doc, a.registry)
        print("added", e["id"])
        return 0
    if a.cmd == "import":
        import_all(doc)
        bad = validate(doc)
        if bad:
            print("\n".join(bad[:20]))
            return 1
        save(doc, a.registry)
        print(f"{len(doc['entries'])} entries -> {os.path.relpath(a.registry, ROOT)}")
        return 0
    if a.cmd == "check":
        bad = validate(doc)
        print("\n".join(bad[:50]) if bad else f"OK: {len(doc['entries'])} entries, ids unique")
        return 1 if bad else 0
    if a.cmd == "stats":
        c = {k: sum(1 for e in doc["entries"] if e["kind"] == k) for k in KINDS}
        print(json.dumps({"entries": len(doc["entries"]), **c, "undated": sum(1 for e in doc["entries"] if not e.get("date"))}))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
