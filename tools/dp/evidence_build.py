#!/usr/bin/env python3
"""Evidence Explorer builder (dp-research 2026-12-14, docs/DATAPORT.md): claims -> sources (file, line, excerpt <= 200 chars) ->
calculations -> supporting and conflicting records -> provenance (the commit + date that last touched the line) -> revisions.

    python tools/dp/evidence_build.py            # writes tools/web_public/renaissance/dp/data/evidence.json
    python tools/dp/evidence_build.py --check    # exit 1 when the file is not what this script writes now

Claims (all from the repo; nothing invented):
  * performance: STRATEGY.md "How LIT performed" table cells (trades, per week, win %, PF, net $, max DD per period), each one
    RECOMPUTED from the trades of research/lab/backtest_live.json in that period and compared with the file's own period block;
    eval pass rows are listed but not recomputed (they need the eval simulation).
  * rejection: every bullet of docs/TESTED_AND_REJECTED.md; supporting = its write-up + the runs behind it; conflicting = a linked
    run or a likely-duplicate record (Research Genome) whose status is not rejected.
  * write-up: the verdict of every research write-up that is not plain information (research/writeups/*.md front matter).
  * decision: the owner's decision cards (tools/web_public/business/decisions.json, already public) and their source write-up.
  * finding: AEGIS night findings (tools/web_public/aegis/data/summary.json, already public) and research lines of
    research/findings/LEDGER.md (REJECTED / REFUTED / pass-fail lines only: operational and personal rows are left out).
Provenance: `git blame --line-porcelain` of the source line (a shallow clone marks lines older than its history "boundary");
revisions: the source file's commit count and its last commits. Correlation is not proof: a matching number supports a claim, it
does not make the strategy right.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (str(ROOT), str(ROOT / "tools"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import common as C  # noqa: E402
import genome_build as G  # noqa: E402
import archive_build as A  # noqa: E402

NAME = "evidence"
STRAT = "STRATEGY.md"
REJ = "docs/TESTED_AND_REJECTED.md"
LEDGER = "research/findings/LEDGER.md"
LIVE = "research/lab/backtest_live.json"
DECIDE = "tools/web_public/business/decisions.json"
AEGIS = "tools/web_public/aegis/data/summary.json"
EX = 200
PERSONAL = re.compile(r"tax|HSA|parent|dependent|1040|Rise\b|\.\.\.\d{3}|account \d{4}|NT account|email|phone|PC (silent|off|fresh)|"
                      r"restart|owner told|UPDATE\.bat|START_BOT|KEEPALIVE", re.I)
OPS = re.compile(r"armed|Trading tab|live site|\bPC\b|NinjaTrader|\bNT\b|finder round|landing|deadman|selfheal|self_heal", re.I)
RESEARCH_LINE = re.compile(r"\bREJECTED\b|\bREFUTED\b|\b0 pass\b|\b0 of \d+\b|\bPF \d", re.I)
# STRATEGY.md table column -> research/lab/backtest_live.json period key
PERIOD_OF = [(r"^2026 \(", "2026 YTD"), (r"^2026 H1", "2026 H1 (picked on)"), (r"^2026 H2", "2026 H2 (check)"), (r"^2021", "2021-25 (reference)")]


def rd(rel):
    try:
        return (ROOT / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def excerpt(s):
    s = re.sub(r"[`*]", "", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= EX else s[:EX - 1].rstrip() + "…"


# ------------------------------------------------------------------------------------------------ git provenance
_BLAME = {}
_LOG = {}


def blame(rel):
    """line number (1-based) -> {commit, date, boundary}"""
    if rel in _BLAME:
        return _BLAME[rel]
    out, cur, meta = {}, None, {}
    for ln in G.git("blame", "--line-porcelain", "--", rel).splitlines():
        m = re.match(r"^([0-9a-f]{40}) \d+ (\d+)", ln)
        if m:
            cur = {"commit": m.group(1)[:9], "line": int(m.group(2))}
            continue
        if cur is None:
            continue
        if ln.startswith("committer-time "):
            cur["date"] = dt.datetime.fromtimestamp(int(ln.split()[1]), dt.timezone.utc).strftime("%Y-%m-%d")
        elif ln == "boundary":
            cur["boundary"] = True
        elif ln.startswith("\t"):
            out[cur["line"]] = {k: v for k, v in cur.items() if k != "line"}
            cur = None
    _BLAME[rel] = out
    return out


_HIST = {}


def history(paths):
    """one git log over every source path: file -> [commit rows, newest first]"""
    cur = None
    for ln in G.git("log", "--format=@@%h|%cs|%s", "--name-only", "--", *paths).splitlines():
        if ln.startswith("@@"):
            h, d, s = (ln[2:].split("|", 2) + ["", ""])[:3]
            cur = {"h": h[:9], "d": d, "s": G.short(s, 90)}
        elif ln.strip() and cur:
            _HIST.setdefault(ln.strip(), []).append(cur)


def revisions(rel, n=5):
    key = (rel, n)
    if key in _LOG:
        return _LOG[key]
    if rel not in _HIST:
        history([rel])
    rows = _HIST.get(rel) or []
    _LOG[key] = {"count": len(rows), "last": rows[:n]}
    return _LOG[key]


def prov(rel, line=None):
    if line:
        b = blame(rel).get(line)
        if b:
            return dict(b)
    r = revisions(rel)
    if r["last"]:
        return {"commit": r["last"][0]["h"], "date": r["last"][0]["d"], "file_level": True}
    return {"commit": None, "date": None}


def commit_exists(h):
    return bool(G.git("cat-file", "-t", h).strip() == "commit")


def line_of(text, needle, start=0):
    i = text.find(needle, start)
    return text.count("\n", 0, i) + 1 if i >= 0 else None


# ------------------------------------------------------------------------------------------------ performance claims
def num(s):
    s = s.replace("−", "-").replace(",", "").replace("$", "").replace("+", "").replace("%", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def recompute(trades, f, t):
    s = [x for x in trades if f <= str(x.get("day") or "") <= t]
    if not s:
        return None
    pnl = [float(x.get("pnl") or 0) for x in s]
    gw, gl = sum(p for p in pnl if p > 0), -sum(p for p in pnl if p < 0)
    days = {}
    for x in s:
        days[x["day"]] = days.get(x["day"], 0.0) + float(x.get("pnl") or 0)
    eq = pk = dd = 0.0
    for d in sorted(days):
        eq += days[d]
        pk = max(pk, eq)
        dd = min(dd, eq - pk)
    span_days = (dt.date.fromisoformat(t) - dt.date.fromisoformat(f)).days + 1
    return {"trades": len(s), "per_week": round(len(s) / (span_days / 7.0), 2), "win_pct": round(100.0 * sum(1 for p in pnl if p > 0) / len(s), 1),
            "pf": round(gw / gl, 2) if gl else None, "net": round(sum(pnl), 2), "max_dd": round(dd, 2)}


FORMULA = {"trades": "count of trades with day in [from, to]", "per_week": "trades / ((to - from + 1 days) / 7)",
           "win_pct": "trades with pnl > 0 / trades x 100", "pf": "sum of winning pnl / |sum of losing pnl|", "net": "sum of pnl ($, costs in)",
           "max_dd": "deepest drop of the day-by-day cumulative pnl below its running peak"}
METRIC_NAME = {"trades": "trades", "per_week": "trades a week", "win_pct": "win rate", "pf": "profit factor", "net": "net profit",
               "max_dd": "max drawdown", "pass_rate": "eval pass rate", "pass2w": "MFFU 50K eval pass / fail within 2 weeks"}
TOL = {"trades": 0.0, "per_week": 0.011, "win_pct": 0.006, "pf": 0.006, "net": 0.002, "max_dd": 0.002}


def close(a, b, k):
    if a is None or b is None:
        return False
    if k == "trades":
        return round(a) == round(b)
    return abs(a - b) <= TOL[k] * max(abs(a), abs(b), 1e-9) + (0.01 if k == "pf" else 0.05 if k in ("per_week", "win_pct") else 1.0)


def performance_claims():
    text = rd(STRAT)
    live = G.load_json(ROOT / LIVE, {}) or {}
    periods, trades = live.get("periods") or {}, live.get("trades") or []
    i = text.find("## How LIT performed")
    if i < 0:
        return []
    lines = text[i:].split("\n")
    head = next((ln for ln in lines if ln.startswith("| |")), None)
    if not head:
        return []
    cols = [c.strip() for c in head.strip("|").split("|")][1:]
    base_line = line_of(text, head, i)
    h0 = lines.index(head)
    end = next((k for k in range(h0 + 1, len(lines)) if not lines[k].startswith("|")), len(lines))
    lines = lines[:end]
    out = []
    rowspec = [(r"^Trades", [("trades", 0), ("per_week", 1)]), (r"^Win rate", [("win_pct", 0)]), (r"^Profit factor", [("pf", 0)]),
               (r"^Net", [("net", 0)]), (r"^Max drawdown", [("max_dd", 0)]), (r"^Pass rate", [("pass_rate", 0)]),
               (r"^MFFU 50K eval within 2 weeks", [("pass2w", 0)])]
    for k, ln in enumerate(lines):
        if k <= h0 or not ln.startswith("| ") or ln.startswith("| |") or ln.startswith("|---"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        label = cells[0]
        spec = next((s for rx, s in rowspec if re.search(rx, label)), None)
        if not spec:
            continue
        lno = base_line + (k - h0)
        for ci, cell in enumerate(cells[1:]):
            if ci >= len(cols):
                break
            pkey = next((v for rx, v in PERIOD_OF if re.search(rx, cols[ci])), None)
            parts = [p.strip() for p in re.split(r"·|/", cell.replace("**", ""))]
            for metric, pi in spec:
                if pi >= len(parts):
                    continue
                claimed = num(parts[pi])
                cid = G.sid("pf", f"{label}|{cols[ci]}|{metric}")
                rec = {"id": cid, "kind": "performance", "verdict": "stated", "date": "", "metric": metric,
                       "text": G.short(f"LIT {cols[ci]}: {METRIC_NAME[metric]} {parts[pi]}", 160),
                       "src": {"file": STRAT, "line": lno, "excerpt": excerpt(ln)}, "prov": prov(STRAT, lno), "tags": ["LIT", cols[ci]]}
                per = periods.get(pkey) if pkey else None
                if metric in ("pass_rate", "pass2w") or not per:
                    rec["ev"] = "single"
                    rec["calc"] = {"formula": "not recomputed: needs the eval simulation (engine/analytics.simulate_eval) over every start day",
                                   "claimed": claimed}
                else:
                    rc = recompute(trades, per["from"], per["to"])
                    fk = {"trades": "trades", "per_week": "per_week", "win_pct": "win_pct", "pf": "pf", "net": "net", "max_dd": "max_dd"}[metric]
                    recorded = per.get(fk)
                    got = rc.get(metric) if rc else None
                    rec["calc"] = {"formula": FORMULA[metric], "file": LIVE, "period": pkey, "from": per["from"], "to": per["to"],
                                   "claimed": claimed, "recorded": recorded, "recomputed": got, "n": rc["trades"] if rc else 0}
                    ok_c, ok_r = close(claimed, got, metric), close(recorded, got, metric)
                    rec["ev"] = "verified" if ok_c else "conflicting"
                    if ok_r:
                        rec["sup" if ok_c else "con"] = [{"label": f"{LIVE} period '{pkey}' says {recorded}; recomputed from its {rc['trades']} trades: {got}",
                                                         "ref": LIVE, "kind": "recomputation"}]
                    else:
                        rec["con"] = [{"label": f"{LIVE} period '{pkey}' says {recorded}; recomputed from its trades: {got}", "ref": LIVE,
                                       "kind": "recomputation"}]
                    if not ok_c:
                        rec["note"] = "The document's number differs from the trade file it cites; the file and the recomputation are listed. " \
                                      "A different definition (for example how a breakeven exit is counted) can explain a gap: read both."
                out.append(rec)
    return out


# ------------------------------------------------------------------------------------------------ rejection claims
def rejection_claims(genome, gdet, runs_by):
    text = rd(REJ)
    hyps = {h["id"]: h for h in genome.get("hyps") or []}
    items = gdet.get("items") or {}
    out = []
    for h in genome.get("hyps") or []:
        if h.get("kind") != "list" or h.get("src") != REJ:
            continue
        for it in h.get("items") or []:
            det = items.get(it["id"]) or {}
            raw = det.get("why") or ""
            needle = raw[:60].rstrip("…")
            lno = line_of(text, needle[:40]) if needle else None
            rec = {"id": "c" + it["id"], "kind": "rejection", "verdict": "insufficient data" if it["st"] == "insufficient" else "rejected",
                   "date": it.get("d") or "", "text": G.short(h["text"].rstrip(" :") + ": " + it["lab"], 200),
                   "src": {"file": REJ, "line": lno, "excerpt": excerpt(raw)}, "prov": prov(REJ, lno), "genome": h["id"], "tags": [h["fam"]]}
            sup, con = [], []
            if det.get("wu"):
                sup.append({"label": f"write-up {det['wu']}", "ref": f"research/writeups/{det['wu']}.md", "kind": "write-up", "wu": det["wu"]})
            if det.get("path"):
                p = det["path"].rstrip("/")
                sup.append({"label": f"study folder / file {p}" + ("" if (ROOT / p).exists() else " (not in this checkout)"), "ref": p,
                            "kind": "study files"})
            for rid in det.get("lr") or []:
                r = runs_by.get(rid)
                if not r:
                    continue
                if r["st"] in ("rejected", "insufficient"):
                    sup.append({"label": f"run {rid}: {r['st']}", "ref": f"research/runs/{rid}.json", "kind": "run", "run": rid})
                elif r["st"] == "live" or r.get("w") in ("adopt candidate", "promising"):
                    con.append({"label": f"run {rid} is marked {r.get('w') or r['st']}", "ref": f"research/runs/{rid}.json", "kind": "run", "run": rid})
            for d in h.get("dup") or []:
                o = hyps.get(d)
                if o and o["st"] in ("tested", "live"):
                    con.append({"label": f"likely the same idea, marked {o['st']}: {G.short(o['text'], 90)}", "ref": o["id"], "kind": "genome", "genome": o["id"]})
            if sup:
                rec["sup"] = sup[:8]
            if con:
                rec["con"] = con[:6]
            rec["ev"] = "insufficient" if it["st"] == "insufficient" else ("conflicting" if con else ("supported" if len(sup) > 0 else "single"))
            out.append(rec)
    return out


# ------------------------------------------------------------------------------------------------ write-ups, decisions, findings
def writeup_claims(genome, runs_by):
    out = []
    by_wu = {}
    for r in genome.get("runs") or []:
        if r.get("wu"):
            by_wu.setdefault(r["wu"], []).append(r)
    for w in A.read_writeups(A.WRITEUPS):
        if w["status"] == "info":
            continue
        rel = f"research/writeups/{w['slug']}.md"
        if not (ROOT / rel).exists():
            cand = [p for p in (ROOT / "research" / "writeups").glob("*.md") if A.slugify(p.stem) == w["slug"]]
            if not cand:
                continue
            rel = "research/writeups/" + cand[0].name
        rs = by_wu.get(w["slug"], [])
        st = {}
        for r in rs:
            st[r["st"]] = st.get(r["st"], 0) + 1
        rec = {"id": G.sid("cw", w["slug"]), "kind": "write-up", "verdict": w["status"], "date": w["date"], "text": G.short(w["title"], 200),
               "src": {"file": rel, "line": None, "excerpt": excerpt(w["summary"])}, "prov": prov(rel), "wu": w["slug"], "tags": [w["family"]]}
        sup, con = [], []
        if rs:
            agree = "rejected" if w["status"] == "rejected" else None
            for k, n in sorted(st.items()):
                item = {"label": f"{n} run(s) {k}", "ref": f"research/runs/ ({n})", "kind": "runs", "runs": [r["id"] for r in rs if r["st"] == k][:8]}
                if agree and k in ("tested", "live"):
                    con.append(item)
                else:
                    sup.append(item)
        if sup:
            rec["sup"] = sup
        if con:
            rec["con"] = con
            rec["note"] = "Mixed records: the write-up's verdict and some of its runs disagree (often one variant kept as a candidate)."
        rec["ev"] = "conflicting" if con else ("supported" if sup else "single")
        rev = revisions(rel, 3)
        rec["rev"] = rev
        out.append(rec)
    return out


def decision_claims(wu_status):
    d = G.load_json(ROOT / DECIDE, {}) or {}
    text = rd(DECIDE)
    out = []
    for it in d.get("items") or []:
        if not isinstance(it, dict) or not it.get("id"):
            continue
        lno = line_of(text, f'"id": "{it["id"]}"')
        field = "impact" if it.get("impact") else "why"
        if lno and it.get(field):            # point at the line that holds the quoted field, not only the id
            at = text.find(f'"id": "{it["id"]}"')
            lno = line_of(text, f'"{field}": ', at) or lno
        src = str(it.get("source") or "")
        slug = A.slugify(pathlib.Path(src).stem) if src.endswith(".md") else ""
        rec = {"id": G.sid("cd", it["id"]), "kind": "decision", "verdict": str(it.get("status") or "open"), "date": str(it.get("added") or "")[:10],
               "text": G.short(it.get("question"), 200), "src": {"file": DECIDE, "line": lno, "excerpt": excerpt(it.get("impact") or it.get("why"))},
               "prov": prov(DECIDE, lno), "tags": ["decision"]}
        if it.get("impact_usd") is not None:
            rec["usd"] = it.get("impact_usd")
        sup, con = [], []
        if src:
            ex = (ROOT / src).exists()
            ws = wu_status.get(slug)
            item = {"label": f"source {src}" + (f" (write-up verdict: {ws})" if ws else "") + ("" if ex else " (not in this checkout)"), "ref": src,
                    "kind": "write-up", "wu": slug if ws else ""}
            if ws == "rejected" and rec["verdict"] == "yes":
                con.append(item)
            elif ex:
                sup.append(item)
        if sup:
            rec["sup"] = sup
        if con:
            rec["con"] = con
        rec["ev"] = "conflicting" if con else ("supported" if sup else "single")
        out.append(rec)
    return out


def money_in_2026(text):
    """LIT / Zlarior 2026 net $ stated in a sentence ("made +$7,740 in 2026"), or None"""
    if not re.search(r"\bLIT\b|Zlarior", text):
        return None
    m = re.search(r"([+-]?\$[\d,]{3,}(?:\.\d+)?)\s+in 2026\b", text)
    return num(m.group(1)) if m else None


def finding_claims():
    out = []
    d = G.load_json(ROOT / AEGIS, {}) or {}
    for k, f in enumerate(d.get("findings") or []):
        t = str(f.get("text") if isinstance(f, dict) else f)
        rec = {"id": G.sid("ca", t[:120]), "kind": "finding", "verdict": str((f.get("level") if isinstance(f, dict) else "") or "finding"),
               "date": str(d.get("generated") or "")[:10], "text": G.short(re.split(r"(?<=\))\s*:|:\s", t, maxsplit=1)[0], 200),
               "src": {"file": AEGIS, "line": None, "excerpt": excerpt(t)}, "prov": prov(AEGIS), "tags": ["AEGIS"], "ev": "single"}
        v = money_in_2026(t)
        if v is not None:
            rec["usd26"] = v
        out.append(rec)
    text = rd(LEDGER)
    for lno, ln in enumerate(text.split("\n"), 1):
        if not (ln.startswith("- ") or ln.startswith("| 20")) or not RESEARCH_LINE.search(ln[:140]) or PERSONAL.search(ln) or OPS.search(ln):
            continue
        body = re.sub(r"^[-|]\s*", "", ln).strip()
        verdict = "refuted" if re.search(r"REFUTED", ln) else ("rejected" if re.search(r"REJECTED|0 pass|0 of \d", ln) else "finding")
        rec = {"id": G.sid("cl", body[:160]), "kind": "finding", "verdict": verdict, "date": G.date_of(body[:40]), "text": G.short(body, 200),
               "src": {"file": LEDGER, "line": lno, "excerpt": excerpt(body)}, "prov": prov(LEDGER, lno), "tags": ["ledger"]}
        sup = []
        for h in sorted(set(re.findall(r"\b([0-9a-f]{8,12})\b", ln)))[:4]:
            if commit_exists(h):
                sup.append({"label": f"commit {h} exists in the history", "ref": h, "kind": "commit"})
        if sup:
            rec["sup"] = sup
        rec["ev"] = "supported" if sup else "single"
        out.append(rec)
    return out


# ------------------------------------------------------------------------------------------------ build
def build():
    genome = G.load_json(C.OUT / "genome.json", {}) or {}
    gdet = G.load_json(C.OUT / "genome_detail.json", {}) or {}
    runs_by = {r["id"]: r for r in genome.get("runs") or []}
    wu_status = {w["slug"]: w["status"] for w in A.read_writeups(A.WRITEUPS)}
    history([STRAT, REJ, LEDGER, LIVE, DECIDE, AEGIS, "research/writeups"])
    perf = performance_claims()
    claims = perf + rejection_claims(genome, gdet, runs_by) + writeup_claims(genome, runs_by) + decision_claims(wu_status) + finding_claims()
    # a stated LIT 2026 net $ elsewhere vs STRATEGY.md's (different numbers = a conflicting record; maybe a different setup)
    base = next((c for c in perf if c["calc"].get("period") == "2026 YTD" and c.get("metric") == "net"), None)
    if base and base["calc"].get("claimed"):
        bv = base["calc"]["claimed"]
        for c in claims:
            v = c.get("usd26")
            if v is None or c is base:
                continue
            same = abs(v - bv) <= 0.15 * abs(bv)
            link = {"label": f"{c['src']['file']} states LIT made {v:+,.0f} $ in 2026" + ("" if same else " (a different number: it may measure a different setup)"),
                    "ref": c["id"], "kind": "claim", "claim": c["id"]}
            base.setdefault("sup" if same else "con", []).append(link)
            c.setdefault("sup" if same else "con", []).append({"label": f"STRATEGY.md states LIT 2026 net {bv:+,.0f} $", "ref": base["id"],
                                                                "kind": "claim", "claim": base["id"]})
            if not same:
                c["ev"] = "conflicting"
                base["ev"] = "conflicting"
    for c in claims:
        c.pop("usd26", None)
    kept = [c for c in claims if G.safe(c)]
    files = sorted({c["src"]["file"] for c in kept})
    revs = {f: revisions(f) for f in files if not f.startswith("research/writeups/")}
    ev_counts, kind_counts = {}, {}
    for c in kept:
        ev_counts[c["ev"]] = ev_counts.get(c["ev"], 0) + 1
        kind_counts[c["kind"]] = kind_counts.get(c["kind"], 0) + 1
    dates = [c["date"] for c in kept if c.get("date")] + [str((c.get("prov") or {}).get("date") or "") for c in kept]
    doc = {"v": 1, "asof": max(d for d in dates if d) if any(dates) else "", "counts": {"claims": len(kept), "by_ev": ev_counts, "by_kind": kind_counts},
           "src": [STRAT, LIVE, REJ, "research/writeups/*.md", DECIDE, AEGIS, LEDGER, "tools/web_public/renaissance/dp/data/genome.json", "git blame / git log"],
           "ev_words": {"verified": "recomputed from the cited file and it matches", "supported": "other records agree",
                        "conflicting": "another record gives a different number or status", "single": "only its own source",
                        "insufficient": "the record itself says the data is insufficient"},
           "note": "Supporting records make a claim better documented, not true; a matching backtest number is not proof of a future edge.",
           "claims": sorted(kept, key=lambda c: ({"performance": 0, "finding": 1, "rejection": 2, "decision": 3, "write-up": 4}.get(c["kind"], 9),
                                                 c.get("date") or "", c["id"]), reverse=False),
           "revisions": revs}
    return doc


if __name__ == "__main__":
    sys.exit(C.main(NAME, build))
