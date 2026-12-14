#!/usr/bin/env python3
"""Research Genome builder (dp-research 2026-12-14, docs/DATAPORT.md): the genealogy of every research family -> hypothesis ->
parameter variant / backtest -> source -> rejection reason -> follow-up test, from the repo only (no network, stdlib only).

    python tools/dp/genome_build.py            # writes tools/web_public/renaissance/dp/data/genome.json (+ the permanent rejection
                                               # ledger research/dataport/genome_seen.json)
    python tools/dp/genome_build.py --check    # exit 1 when either file is not what this script writes now

Inputs (all read through tools/archive_build.py, the Archive's own readers, so both pages agree):
  * research/runs/*.json (every stored backtest: id, question = the hypothesis, family, status, verdict, params, the 2026 and
    2021-25 spans with trades, trades a week, PF, net $, $ a month, max DD, eval pass / fail within 10 days, median days to pass)
  * research/writeups/*.md front matter (sources; write-ups with no run become their own hypothesis)
  * docs/TESTED_AND_REJECTED.md "## Tested and rejected" bullets (the don't-redo list)
  * research/lab/backtest_live.json meta.chosen (the day the live LIT model was chosen: a baseline run built on or after it is live)
  * tools/web_public/renaissance/kgraph.json (family / research note titles, so a node can open the Knowledge Universe)
Every rejection ever published is kept: research/dataport/genome_seen.json is cumulative; a rejection whose source line is gone is
still shown, marked "source no longer in the repo" with the text it had. Statuses: live / tested / rejected / insufficient data.
Hypotheses: one recorded question = one hypothesis; questions that differ only in their numbers are one idea (a parameter sweep).
Duplicates: normalised text (numbers, dates, filler words removed) with Jaccard >= DUP_MIN or overlap >= OVERLAP_DUP, not one batch.
Follow-ups: a LATER hypothesis of the same family with Jaccard >= FOLLOW_MIN or overlap >= OVERLAP_FOLLOW (a related later test).
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (str(ROOT), str(ROOT / "tools"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import common as C  # noqa: E402  tools/dp/common.py
import archive_build as A  # noqa: E402  tools/archive_build.py (read only: its readers)

NAME = "genome"
SEEN = ROOT / "research" / "dataport" / "genome_seen.json"
KGRAPH = ROOT / "tools" / "web_public" / "renaissance" / "kgraph.json"
LIVE_META = ROOT / "research" / "lab" / "backtest_live.json"
DUP_MIN = 0.72
FOLLOW_MIN = 0.45
OVERLAP_DUP = 0.8               # overlap coefficient: the shorter text's words almost all inside the longer one
OVERLAP_FOLLOW = 0.6
LOW_N = 20                      # fewer trades than this in every recorded span = insufficient data
SPANS = ("2026", "2021-25")
MCOLS = ["n", "tpw", "pf", "net", "pm", "dd", "win", "p10", "f10", "pmed"]   # one span of a run: trades, trades a week, PF, net $,
SPAN_KEYS = ["n", "tpw", "pf", "net", "per_month", "dd", "win", "p10", "f10", "pass_med"]   # $ a month, max DD, win %, eval pass / fail
INSUFF = re.compile(r"insufficient data|not enough (data|trades|samples)|too few (trades|samples|days)|cannot be measured", re.I)
STOP = set("""a an the of on in at to for and or by with as is are be was were it its this that these those from into than then
when while if not no yes vs versus per each every any all one two three only also more less most least do does did done make makes
what which who how why where after before over under up down out off our we you he his owner order claude try test tested tests
backtest backtests idea ideas new rule rules plus same today today's live paper research only""".split())


# ------------------------------------------------------------------------------------------------ text helpers (shared by the
# other dp-research builders: matrix / market / evidence import these)
def norm_tokens(s: str) -> frozenset:
    s = str(s or "").lower()
    s = re.sub(r"^\s*(owner( order)?|lead)\s+\d{4}-\d{2}-\d{2}\s*:?", " ", s)
    s = re.sub(r"\d{4}-\d{2}-\d{2}", " ", s)
    s = re.sub(r"[`*_()\[\]{}:;,.!?\"'/\\|<>=+~^%$#@&-]", " ", s)
    toks = [t for t in s.split() if len(t) > 1 and t not in STOP and not re.fullmatch(r"[\d.x]+", t)]
    return frozenset(toks)


def idea_key(q: str) -> str:
    """the question with its numbers blanked: sweeps of one parameter share a key"""
    s = re.sub(r"\d+(?:[.,:]\d+)*", "#", str(q or "").lower())
    return re.sub(r"\s+", " ", s).strip()


def similarity(a: frozenset, b: frozenset):
    """(Jaccard, overlap coefficient); the overlap only counts when the shorter text has >= 4 words (a short title inside a long one)"""
    if not a or not b:
        return 0.0, 0.0
    inter = len(a & b)
    m = min(len(a), len(b))
    return inter / len(a | b), (inter / m if m >= 4 else 0.0)


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def keep_clean(s, n):
    """archive_build.clean_text without dropping underscores (file names like lit_live, live_model.json must stay readable)"""
    s = re.sub(r"[`*]", "", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


A.clean_text = keep_clean          # this process only: the Archive's readers keep underscores for the Data Port


def short(s, n):
    return keep_clean(s, n)


def sid(prefix, text):
    return prefix + hashlib.sha1(str(text).encode("utf-8")).hexdigest()[:10]


def load_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def safe(rec) -> bool:
    """True when common.clean keeps the whole record (no hidden-bot name, no private data)."""
    return C.clean([rec]) == [rec]


def git(*args) -> str:
    try:
        r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def date_of(text):
    m = re.search(r"(20\d\d-\d\d-\d\d)", str(text or ""))
    return m.group(1) if m else ""


# ------------------------------------------------------------------------------------------------ inputs
def live_since() -> str:
    meta = (load_json(LIVE_META, {}) or {}).get("meta") or {}
    return str(meta.get("chosen") or "")[:10]


def kgraph_titles() -> set:
    d = load_json(KGRAPH, {}) or {}
    return {str(n[0]) for n in d.get("n") or [] if isinstance(n, list) and n}


def span(sp):
    if not isinstance(sp, dict) or not sp.get("n"):
        return None
    out = []
    for k in SPAN_KEYS:
        v = sp.get(k)
        out.append(A._num(v, 0 if k in ("n", "net", "per_month", "dd") else 2) if v is not None else None)
    return out


def param_diffs(runs):
    """for each run of one hypothesis: the params whose values differ between its sibling variants (max 6, short values)"""
    if len(runs) < 2:
        return {}
    keys = set()
    for r in runs:
        keys |= set((r.get("params") or {}).keys())
    diff = []
    for k in sorted(keys):
        vals = {json.dumps((r.get("params") or {}).get(k), sort_keys=True) for r in runs}
        if len(vals) > 1:
            diff.append(k)
    out = {}
    for r in runs:
        p = r.get("params") or {}
        out[r["id"]] = {k: short(json.dumps(p.get(k), sort_keys=True), 42) for k in diff[:6]}
    return out


def read_runs():
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(A.RUNS, "*.json"))):
        name = os.path.basename(p)
        if name == "index.json":
            continue
        r = load_json(p)
        if not isinstance(r, dict) or not A.SAFE_ID.match(str(r.get("id") or "")) or str(r["id"]) + ".json" != name or not isinstance(r.get("spans"), dict):
            continue
        out.append(r)
    return out


def run_status(r, chosen):
    st = str(r.get("status") or "info")
    txt = f"{r.get('verdict') or ''} {r.get('title') or ''}"
    ns = [((r.get("spans") or {}).get(s) or {}).get("n") or 0 for s in SPANS]
    if st == "baseline":
        return ("live", "live baseline") if chosen and str(r.get("built") or "")[:10] >= chosen else ("tested", "earlier baseline")
    if INSUFF.search(txt) or max(ns) < LOW_N:
        return "insufficient", ("too few trades (< %d in every span)" % LOW_N if max(ns) < LOW_N else "the record says the data is insufficient")
    if st == "rejected":
        return "rejected", "rejected"
    return "tested", A.STATUS_WORD.get(st, st)


KEYWORD_FAM = [(r"\bATLAS\b", "ATLAS"), (r"order.flow|\bOF\b|\bCVD\b", "order flow"), (r"Kalshi|\bK\d\b", "Kalshi"),
               (r"\bLIT\b|Zlarior", "LIT research"), (r"money management|sizing|\bsize\b|payout|\beval\b|room", "risk"),
               (r"filter|skip", "filters"), (r"session|hour|London|Asia|\bNY\b", "sessions"), (r"target|exit", "targets"),
               (r"\bstop", "stops")]


def keyword_family(text):
    for rx, fam in KEYWORD_FAM:
        if re.search(rx, text, re.I):
            return fam
    return "other ideas"


# ------------------------------------------------------------------------------------------------ build
FAM_ALIAS = {"lit": "LIT research", "second": "ATLAS", "kalshi": "Kalshi", "edge hunt": "edge-hunt"}
KG_FAM = {"LIT research": "lit", "ATLAS": "second", "Kalshi": "kalshi"}       # the vault's family note names


def fam_name(f):
    return FAM_ALIAS.get(f, f)


class Table:
    """a string table: repeated long strings (method, data, notes) stored once, runs carry the index"""
    def __init__(self):
        self.rows, self.ix = [], {}

    def __call__(self, s):
        if not s:
            return -1
        if s not in self.ix:
            self.ix[s] = len(self.rows)
            self.rows.append(s)
        return self.ix[s]


def leaf_label(title, text):
    rest = text[len(title):] if text.startswith(title) else text
    m = re.search(r"\)\s*:\s*(.+)", rest[:400])
    lab = m.group(1) if m else re.sub(r"^\s*\(.*?\)\s*[:,]?\s*", "", rest)
    return short(lab or text, 110)


def build_all():
    chosen = live_since()
    kg = kgraph_titles()
    wus = A.read_writeups(A.WRITEUPS)
    wu_by = {w["slug"]: w for w in wus}
    slugs = set(wu_by)
    raw_runs = read_runs()
    rej = A.rejected_list(A.REF, slugs)
    tab = Table()

    # ---- runs grouped into hypotheses: one recorded question = one hypothesis; its runs = the parameter variants (each one backtest)
    # questions that differ only in their numbers ("widest stop 50 points instead of 60?" / "... 70 ...") are ONE idea: one hypothesis
    groups = {}
    for r in raw_runs:
        q = short(r.get("question") or r.get("title") or r["id"], 400)
        groups.setdefault(idea_key(q), []).append((q, r))
    hyps, runs = [], []
    run_fam = {}
    detail = {"runs": {}, "items": {}}
    for key, qrs in sorted(groups.items(), key=lambda kv: (min(str(x[1].get("built") or "") for x in kv[1]), kv[0])):
        qrs.sort(key=lambda x: (str(x[1].get("built") or ""), x[1]["id"]))
        q = qrs[0][0]
        nq = len({x[0] for x in qrs})
        rs = [x[1] for x in qrs]
        hid = sid("h", key)
        pdiff = param_diffs(rs)
        ids, fams = [], {}
        for r in rs:
            st, word = run_status(r, chosen)
            sp = r.get("spans") or {}
            wu = str(r.get("writeup") or "")
            title = short(r.get("title"), 90)
            why = short(r.get("verdict"), 160)
            fam = fam_name(A.family_of(r))
            ms = [span(sp.get(s)) for s in SPANS]
            rec = {"id": r["id"], "t": title, "st": st, "b": str(r.get("built") or "")[:10], "f": fam,
                   "m": [m[:6] if m else None for m in ms]}
            if word not in ("rejected", "live baseline"):
                rec["w"] = word
            if wu in slugs:
                rec["wu"] = wu
            det = {"ev": [m[6:] if m else None for m in ms]}
            if why and why.lower().rstrip(" .…") not in title.lower():
                det["why"] = why
            for k, src in (("nt", "notes"), ("da", "data"), ("me", "method")):
                i = tab(short(r.get(src), 110))
                if i >= 0:
                    det[k] = i
            if pdiff.get(r["id"]):
                det["pv"] = pdiff[r["id"]]
            if not safe(rec) or not safe(det):
                continue
            detail["runs"][r["id"]] = det
            if st == "rejected":
                rec["_why"] = det.get("why", "")
            runs.append(rec)
            ids.append(r["id"])
            run_fam[r["id"]] = fam
            fams[fam] = fams.get(fam, 0) + 1
        if not ids:
            continue
        fam = sorted(fams.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        h = {"id": hid, "fam": fam, "text": q, "kind": "runs", "runs": ids}
        if nq > 1:
            h["nq"] = nq
        if not safe(h):      # a question naming what the public site never names: the whole group (and its runs) stays out
            gone_ids = set(ids)
            runs[:] = [x for x in runs if x["id"] not in gone_ids]
            for rid in gone_ids:
                detail["runs"].pop(rid, None)
            continue
        hyps.append(h)
    run_by = {r["id"]: r for r in runs}

    # ---- write-ups: sources of runs; a write-up with no run (and not pure information) is its own hypothesis
    wu_runs = {}
    for r in runs:
        if r.get("wu"):
            wu_runs.setdefault(r["wu"], []).append(r["id"])
    for w in wus:
        if w["slug"] in wu_runs or w["status"] == "info":
            continue
        own = w["family"] not in ("other", "")
        fam = fam_name(w["family"]) if own else keyword_family(w["title"] + " " + w["summary"])
        st = "rejected" if w["status"] == "rejected" else ("insufficient" if INSUFF.search(w["summary"]) else "tested")
        rec = {"id": "w:" + w["slug"], "fam": fam, "text": w["title"], "kind": "writeup", "st": st, "date": w["date"], "why": w["summary"],
               "wu": w["slug"], "w": w["status"], "fam_by": "write-up front matter" if own else "keyword"}
        if safe(rec):
            hyps.append(rec)

    # ---- the don't-redo list (docs/TESTED_AND_REJECTED.md): bullets with the same title = one study, each bullet one result
    lists = {}
    for it in rej:
        lab = leaf_label(it["title"], it["text"])
        rr = [x for w in it["writeups"] for x in wu_runs.get(w, [])]
        st = "insufficient" if INSUFF.search(it["text"]) else "rejected"
        m = re.search(r"\(`?((?:research|docs|tools)/[^`,;)\s]+)", it["text"])
        leaf = {"id": sid("rj", it["title"] + "|" + lab[:80]), "lab": lab, "why": short(it["text"], 650), "st": st,
                "d": date_of(it["text"][:40]) or next((wu_by[w]["date"] for w in it["writeups"] if wu_by.get(w, {}).get("date")), "")}
        if m:
            leaf["path"] = m.group(1)
        if it["writeups"]:
            leaf["wu"] = it["writeups"][0]
        if rr:
            leaf["lr"] = rr[:12]
        if not safe(leaf):
            continue
        g = lists.setdefault(it["title"], {"items": [], "runs": [], "wus": []})
        if any(x["id"] == leaf["id"] for x in g["items"]):
            continue
        g["items"].append(leaf)
        g["runs"] += rr
        g["wus"] += it["writeups"]
    rejections = []
    for title, g in lists.items():
        if g["runs"]:
            fams = {}
            for x in g["runs"]:
                fams[run_fam[x]] = fams.get(run_fam[x], 0) + 1
            fam, how = sorted(fams.items(), key=lambda kv: (-kv[1], kv[0]))[0][0], "its write-up's runs"
        elif g["wus"] and wu_by.get(g["wus"][0], {}).get("family") not in (None, "other", ""):
            fam, how = fam_name(wu_by[g["wus"][0]]["family"]), "its write-up's front matter"
        else:
            fam, how = keyword_family(title + " " + g["items"][0]["why"][:200]), "keyword"
        rec = {"id": sid("rl", title), "fam": fam, "text": title, "kind": "list", "items": g["items"], "src": "docs/TESTED_AND_REJECTED.md",
               "fam_by": how}
        if safe(rec):
            rejections.append(rec)

    # ---- the permanent rejection ledger: every rejection ever published stays (cumulative)
    seen = load_json(SEEN, {}) or {}
    seen_items = {x["id"]: x for x in (seen.get("items") or []) if isinstance(x, dict) and x.get("id")}
    now_rej = {}
    for r in runs:
        if r["st"] == "rejected":
            now_rej[r["id"]] = {"id": r["id"], "kind": "run", "fam": r["f"], "title": r["t"], "why": short(r.get("_why") or "", 200),
                                "date": r["b"], "src": f"research/runs/{r['id']}.json"}
    for h in rejections:
        for x in h["items"]:
            if x["st"] == "rejected":
                now_rej[x["id"]] = {"id": x["id"], "kind": "list", "fam": h["fam"], "title": short(h["text"] + " · " + x["lab"], 200),
                                    "why": short(x["why"], 200), "date": x["d"], "src": "docs/TESTED_AND_REJECTED.md"}
    for h in hyps:
        if h["kind"] == "writeup" and h["st"] == "rejected":
            now_rej[h["id"]] = {"id": h["id"], "kind": "writeup", "fam": h["fam"], "title": short(h["text"], 200), "why": short(h["why"], 200),
                                "date": h["date"], "src": f"research/writeups/{h['wu']}.md"}
    merged = dict(seen_items)
    merged.update(now_rej)
    gone = [x for k, x in sorted(seen_items.items()) if k not in now_rej]
    kept = {}
    for g in gone:                          # still shown, one "kept" study per family, each with the text it had
        leaf = {"id": g["id"], "lab": short(g.get("title") or g["id"], 110), "why": g.get("why") or "", "st": "rejected", "d": g.get("date") or "",
                "gone": True, "path": g.get("src") or ""}
        if safe(leaf):
            kept.setdefault(g.get("fam") or "other ideas", []).append(leaf)
    for fam, items in sorted(kept.items()):
        rejections.append({"id": sid("kp", fam), "fam": fam, "text": "Rejections whose source is no longer in the repo (kept on purpose)",
                           "kind": "kept", "items": items, "src": "research/dataport/genome_seen.json", "fam_by": "the ledger"})
    seen_doc = {"v": 1, "note": "Every rejection the Research Genome ever published (tools/dp/genome_build.py). Cumulative: never delete a row.",
                "items": [merged[k] for k in sorted(merged)]}

    all_h = hyps + rejections
    # ---- hypothesis status, dates and links
    for h in all_h:
        if h["kind"] == "runs":
            sts = [run_by[i]["st"] for i in h["runs"]]
            ds = sorted(run_by[i]["b"] for i in h["runs"] if run_by[i]["b"])
            wl = sorted({run_by[i]["wu"] for i in h["runs"] if run_by[i].get("wu")})
            if wl:
                h["wus"] = wl[:6]
        elif h["kind"] in ("list", "kept"):
            sts = [x["st"] for x in h["items"]]
            ds = sorted(x["d"] for x in h["items"] if x["d"])
            wl = sorted({x["wu"] for x in h["items"] if x.get("wu")})
            if wl:
                h["wus"] = wl[:6]
        else:
            sts, ds = [h["st"]], [h["date"]] if h["date"] else []
        h["st"] = "live" if "live" in sts else ("tested" if "tested" in sts else ("rejected" if "rejected" in sts else "insufficient"))
        h["date"] = ds[0] if ds else ""
        if len(ds) > 1 and ds[-1] != ds[0]:
            h["last"] = ds[-1]
        h["text"] = short(h["text"], 220)
        if h.get("why"):
            h["why"] = short(h["why"], 650)
        kgt = next((t for t in ([h.get("wu")] + h.get("wus", [])) if t and t in kg), "")
        if kgt:
            h["kg"] = kgt

    # ---- likely duplicates + follow-ups (text similarity, see the module doc)
    toks = [norm_tokens(h["text"]) if h["kind"] != "kept" else frozenset() for h in all_h]
    dups, fol = [], {}
    for i in range(len(all_h)):
        if len(toks[i]) < 3:
            continue
        for j in range(i + 1, len(all_h)):
            if len(toks[j]) < 3:
                continue
            ja, ov = similarity(toks[i], toks[j])
            if ja < FOLLOW_MIN and ov < OVERLAP_FOLLOW:
                continue
            a, b = (i, j) if (all_h[i]["date"], all_h[i]["id"]) <= (all_h[j]["date"], all_h[j]["id"]) else (j, i)
            same_batch = all_h[a]["date"] == all_h[b]["date"] and all_h[a]["kind"] == all_h[b]["kind"]
            if (ja >= DUP_MIN or ov >= OVERLAP_DUP) and not same_batch:
                dups.append({"a": all_h[a]["id"], "b": all_h[b]["id"], "sim": round(max(ja, ov), 2)})
            elif all_h[a]["fam"] == all_h[b]["fam"] and all_h[a]["date"] and all_h[a]["date"] < all_h[b]["date"]:
                fol.setdefault(all_h[a]["id"], []).append([all_h[b]["id"], round(max(ja, ov), 2)])
    for h in all_h:
        if h["id"] in fol:
            h["fu"] = [x[0] for x in sorted(fol[h["id"]], key=lambda x: (-x[1], x[0]))[:6]]
    dupset = {}
    for d in dups:
        dupset.setdefault(d["a"], []).append(d["b"])
        dupset.setdefault(d["b"], []).append(d["a"])
    for h in all_h:
        if h["id"] in dupset:
            h["dup"] = sorted(set(dupset[h["id"]]))[:8]

    # ---- families
    fams = {}
    for h in all_h:
        f = fams.setdefault(h["fam"], {"id": h["fam"], "hyps": 0, "leaves": 0, "live": 0, "tested": 0, "rejected": 0, "insufficient": 0})
        f["hyps"] += 1
        f["leaves"] += len(h.get("runs") or h.get("items") or [1])
        f[h["st"]] += 1
    for f in fams.values():
        for kt in ("Family " + f["id"], "Family " + f["id"].lower(), "Family " + KG_FAM.get(f["id"], f["id"])):
            if kt in kg:
                f["kg"] = kt
                break
    families = sorted(fams.values(), key=lambda f: (-f["leaves"], f["id"]))
    order = {f["id"]: k for k, f in enumerate(families)}
    all_h.sort(key=lambda h: (order[h["fam"]], h["date"] or "9999", h["id"]))

    n_items = sum(len(h.get("items") or []) for h in all_h if h["kind"] == "list")
    counts = {"families": len(families), "hypotheses": len(all_h), "runs": len(runs), "list_results": n_items,
              "rejections_kept": len(merged), "gone_but_kept": len(gone), "duplicates": len(dups), "follow_ups": sum(len(v) for v in fol.values()),
              "writeups": len(wus)}
    for s in ("live", "tested", "rejected", "insufficient"):
        counts["hyp_" + s] = sum(1 for h in all_h if h["st"] == s)
        counts["run_" + s] = sum(1 for r in runs if r["st"] == s)
    dates = [r["b"] for r in runs if r["b"]] + [h["date"] for h in all_h if h["date"]] + [h.get("last", "") for h in all_h if h.get("last")]
    asof = max(dates) if dates else ""
    used_wu = {r.get("wu") for r in runs} | {h.get("wu") for h in all_h} | {w for h in all_h for w in h.get("wus", [])} | \
              {x.get("wu") for h in all_h for x in h.get("items", [])}
    # ---- the heavy text goes to genome_detail.json (the page loads it after the first paint / on the first tap)
    for r in runs:
        r.pop("_why", None)
    for h in all_h:
        for x in h.get("items", []):
            d = {k: x.pop(k) for k in ("why", "path", "wu", "lr") if k in x}
            detail["items"][x["id"]] = d
    detail_doc = {"v": 1, "asof": asof, "src": ["research/runs/*.json", "docs/TESTED_AND_REJECTED.md", "research/dataport/genome_seen.json"],
                  "ecols": MCOLS[6:], "strings": tab.rows, "runs": detail["runs"], "items": detail["items"]}
    doc = {"v": 1, "asof": asof, "live_since": chosen,
           "src": ["research/runs/*.json", "research/writeups/*.md", "docs/TESTED_AND_REJECTED.md", "research/lab/backtest_live.json",
                   "tools/web_public/renaissance/kgraph.json", "research/dataport/genome_seen.json"],
           "rules": {"dup_min": DUP_MIN, "follow_min": FOLLOW_MIN, "low_n": LOW_N,
                     "live": f"a baseline run built on or after {chosen} (the day the live LIT model was chosen, research/lab/backtest_live.json)",
                     "insufficient": f"fewer than {LOW_N} trades in every recorded span, or the record itself says the data is insufficient",
                     "dup": f"normalised text (dates, numbers and filler words removed) with word-set Jaccard >= {DUP_MIN}, or >= {int(OVERLAP_DUP * 100)}% of the shorter text's words inside the longer one, not from the same batch: likely the same idea recorded or tested again",
                     "follow": f"a later hypothesis of the same family with Jaccard >= {FOLLOW_MIN} or word overlap >= {int(OVERLAP_FOLLOW * 100)}% (below the duplicate bar): a related later test by text, not a proven link"},
           "mcols": MCOLS[:6], "ecols": MCOLS[6:], "spans": list(SPANS), "detail": "genome_detail", "counts": counts, "families": families, "hyps": all_h, "runs": runs, "dups": dups,
           "writeups": [{"slug": w["slug"], "title": w["title"], "date": w["date"], "status": w["status"]} for w in wus if w["slug"] in used_wu]}
    return doc, detail_doc, seen_doc


def build():
    return build_all()[0]


def seen_text(seen_doc) -> str:
    return json.dumps(C.clean(seen_doc), ensure_ascii=False, sort_keys=True, indent=0, separators=(",", ":")) + "\n"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    doc, detail, seen_doc = build_all()
    st = seen_text(seen_doc)
    if "--check" in argv:
        ok, ok_d = C.check(NAME, doc), C.check(NAME + "_detail", detail)
        ok_seen = SEEN.exists() and SEEN.read_text(encoding="utf-8") == st
        print(f"{NAME}.json {'fresh' if ok else 'STALE'} · {NAME}_detail.json {'fresh' if ok_d else 'STALE'} · "
              f"genome_seen.json {'fresh' if ok_seen else 'STALE'}")
        return 0 if ok and ok_d and ok_seen else 1
    changed = C.publish(NAME, doc)
    changed_d = C.publish(NAME + "_detail", detail)
    SEEN.parent.mkdir(parents=True, exist_ok=True)
    if not SEEN.exists() or SEEN.read_text(encoding="utf-8") != st:
        SEEN.write_text(st, encoding="utf-8")
    c = doc["counts"]
    print(f"{NAME}.json {'written' if changed or changed_d else 'unchanged'}: {c['families']} families, {c['hypotheses']} hypotheses, "
          f"{c['runs']} runs, {c['rejections_kept']} rejections kept, {c['duplicates']} likely duplicates, {c['follow_ups']} follow-ups")
    return 0


if __name__ == "__main__":
    sys.exit(main())
