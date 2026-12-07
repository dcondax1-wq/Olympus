"""Experiment registry validator + append API (ASC-032). Schema: research/registry/SCHEMA.md. Paper research only.

    python research/registry/check.py                     # validate research/registry/experiments.jsonl (exit 0 = valid)
    python research/registry/check.py other.jsonl --summary
    from check import append, validate_row, row_from_factory_card
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT = os.path.join(HERE, "experiments.jsonl")
REQUIRED = {"id": str, "date": str, "title": str, "family": str, "level": str, "hypothesis": str, "target": str,
            "data": dict, "splits": list, "costs": dict, "n_variants": int, "verdict": str, "why": str, "report": str,
            "touches_live": bool}
VERDICTS = {"PASS", "REJECTED", "LEAD", "NOT-YET", "PRE-REGISTERED", "KEEP", "OWNER-DECISION", "PAPER-SHADOW", "INFO"}
LEVELS = {"variant", "family"}
ROLES = {"pick", "check", "report", "forward", "in-sample"}
TARGET_RE = re.compile(r"^(new|portfolio|sizing|account|filter:[A-Za-z+]+)$")
ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9_.-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
BANNED_DATA = re.compile(r"yahoo|cfd|dukascopy", re.I)
_GIT_FILES: set | None = None


def _in_repo(path: str) -> bool:
    global _GIT_FILES
    if os.path.exists(os.path.join(ROOT, path)):
        return True
    if _GIT_FILES is None:
        try:
            out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout
            _GIT_FILES = set(out.splitlines())
        except Exception:
            _GIT_FILES = set()
    return path in _GIT_FILES or any(f.startswith(path.rstrip("/") + "/") for f in _GIT_FILES if path.endswith("/"))


def validate_row(r: dict, check_paths: bool = True) -> list:
    """List of problems (empty = valid)."""
    if not isinstance(r, dict):
        return ["row is not an object"]
    e = []
    for k, t in REQUIRED.items():
        if k not in r:
            e.append(f"missing {k}")
        elif not isinstance(r[k], t) or (t is int and isinstance(r[k], bool)):
            e.append(f"{k} must be {t.__name__}")
    if e:
        return e
    if not ID_RE.match(r["id"]):
        e.append(f"bad id {r['id']!r}")
    if not DATE_RE.match(r["date"]) or not r["id"].startswith(r["date"]):
        e.append("date must be YYYY-MM-DD and the id must start with it")
    if r["level"] not in LEVELS:
        e.append(f"level must be one of {sorted(LEVELS)}")
    if r["verdict"] not in VERDICTS:
        e.append(f"verdict {r['verdict']!r} not in {sorted(VERDICTS)}")
    if not TARGET_RE.match(r["target"]):
        e.append(f"bad target {r['target']!r}")
    if "prereg" not in r or not (r["prereg"] is None or (isinstance(r["prereg"], dict) and "path" in r["prereg"])):
        e.append("prereg must be null or {commit, path}")
    d = r["data"]
    for k in ("source", "start", "end"):
        if not isinstance(d.get(k), str) or (k != "source" and not DATE_RE.match(d[k])):
            e.append(f"data.{k} missing or bad")
    if isinstance(d.get("source"), str) and BANNED_DATA.search(d["source"]):
        e.append("data.source: futures data only (no Yahoo / CFD)")
    if not r["splits"]:
        e.append("splits empty")
    for s in r["splits"]:
        if not isinstance(s, dict) or not all(isinstance(s.get(k), str) for k in ("name", "start", "end", "role")):
            e.append(f"split needs name/start/end/role: {s}")
            continue
        if s["role"] not in ROLES:
            e.append(f"split role {s['role']!r}")
        if not (DATE_RE.match(s["start"]) and DATE_RE.match(s["end"]) and s["start"] <= s["end"]):
            e.append(f"split {s['name']} dates")
    c = r["costs"]
    if not (isinstance(c.get("comm_rt_usd"), (int, float)) and c["comm_rt_usd"] > 0):
        e.append("costs.comm_rt_usd must be > 0 (costs always in)")
    if not (isinstance(c.get("slip_ticks_per_side"), (int, float)) and c["slip_ticks_per_side"] >= 0):
        e.append("costs.slip_ticks_per_side must be >= 0")
    if not isinstance(c.get("unit"), str):
        e.append("costs.unit missing")
    if r["n_variants"] < 1:
        e.append("n_variants must be >= 1")
    if r["touches_live"]:
        e.append("touches_live must be false for a research row")
    if r["level"] == "variant" and r.get("parent") is not None and not isinstance(r["parent"], str):
        e.append("parent must be an id")
    for k in ("metrics", "tests"):
        if k in r and not isinstance(r[k], dict):
            e.append(f"{k} must be an object")
    if check_paths and not _in_repo(r["report"]):
        e.append(f"report path not in the repo: {r['report']}")
    return e


def load(path: str = DEFAULT) -> list:
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as ex:
                    raise ValueError(f"line {n}: not JSON ({ex})")
    return rows


def validate_file(path: str = DEFAULT, check_paths: bool = True) -> list:
    errs, seen = [], set()
    try:
        rows = load(path)
    except ValueError as ex:
        return [str(ex)]
    ids = {r.get("id") for r in rows if isinstance(r, dict)}
    for n, r in enumerate(rows, 1):
        for p in validate_row(r, check_paths):
            errs.append(f"line {n} ({r.get('id') if isinstance(r, dict) else '?'}): {p}")
        if isinstance(r, dict):
            if r.get("id") in seen:
                errs.append(f"line {n}: duplicate id {r['id']}")
            seen.add(r.get("id"))
            if r.get("parent") and r["parent"] not in ids:
                errs.append(f"line {n}: parent {r['parent']} not in the registry")
    return errs


def append(row: dict, path: str = DEFAULT, check_paths: bool = True) -> dict:
    """Validate and append ONE row. Raises ValueError on a bad row or a duplicate id."""
    p = validate_row(row, check_paths)
    if p:
        raise ValueError("; ".join(p))
    if any(r.get("id") == row["id"] for r in load(path)):
        raise ValueError(f"duplicate id {row['id']}")
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n")
    return row


def row_from_factory_card(card: dict, report: str | None = None) -> dict:
    """One registry row from a tools/factory/run.py card (the picked variant on PICK / CHECK / REF)."""
    D = card["design"]
    day = str(card["run_at"])[:10]
    sp = {"PICK": ("pick", "2026-01-01", "2026-06-30"), "CHECK": ("check", "2026-07-01", "2026-11-30"), "REF": ("check", "2021-01-01", "2025-12-31")}
    splits, metrics = [], {}
    for k, s in card["splits"].items():
        role, a, z = sp.get(k, ("report", s.get("first") or day, s.get("last") or day))
        splits.append({"name": k, "start": s.get("first") or a, "end": s.get("last") or z, "role": role})
        metrics[k] = {"trades": s.get("trades"), "tr_wk": s.get("per_week"), "PF": s.get("pf"), "net_usd": s.get("net"),
                      "usd_mo": s.get("per_month"), "max_dd_usd": s.get("max_dd")}
    firsts = [s["start"] for s in splits]
    lasts = [s["end"] for s in splits]
    c = card.get("costs") or {}
    return {"id": f"{day}-factory-{card['name'].lower()}-{card['design_hash'][:8]}", "date": day,
            "title": f"Factory: {card['name']}", "family": "factory", "level": "variant",
            "hypothesis": str(D.get("hypothesis") or "")[:400] or "(spec has no hypothesis)", "target": "new",
            "prereg": {"commit": None, "path": card["spec"]},
            "data": {"source": card.get("data", "")[:200] or f"data/{D.get('symbol')}_{D.get('tf')}.csv",
                     "start": min(firsts), "end": max(lasts)},
            "splits": splits, "costs": {"comm_rt_usd": float(c.get("comm_rt", 1.90)),
                                        "slip_ticks_per_side": float(c.get("entry_slip_ticks", 1)), "unit": f"${D.get('risk_usd', 0)} risk"},
            "n_variants": max(1, len(card.get("variants") or [])), "metrics": metrics,
            "tests": {"placebo_dir_p": (card.get("placebo") or {}).get("p"), "holm_p": card.get("holm_p")},
            "verdict": {"PASS": "PASS", "WATCH": "LEAD", "NO": "REJECTED"}.get(card.get("verdict"), "INFO"),
            "why": "; ".join(card["why"]) if isinstance(card.get("why"), list) else str(card.get("why") or ""),
            "report": report or f"research/factory/{card['name']}/CARD.md", "files": [card["spec"]], "touches_live": False,
            "source_row": "tools/factory/run.py card.json"}


def summary(rows: list) -> dict:
    fam = {}
    for r in rows:
        f = fam.setdefault(r["family"], {"rows": 0, "variants_counted": 0, "pass": 0})
        f["rows"] += 1
        f["pass"] += int(r["verdict"] == "PASS")
    for r in rows:   # the honest multiple-testing count: family rows carry the grid; variant rows count once each
        if r["level"] == "family" or not r.get("parent"):
            fam[r["family"]]["variants_counted"] += r["n_variants"] if r["level"] == "family" else 1
    return {"rows": len(rows), "pass": sum(r["verdict"] == "PASS" for r in rows), "families": fam}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    show = "--summary" in argv
    argv = [a for a in argv if a != "--summary"]
    path = argv[0] if argv else DEFAULT
    errs = validate_file(path)
    rows = load(path) if not errs or os.path.exists(path) else []
    for e in errs[:50]:
        print("ERROR", e)
    print(f"{path}: {len(rows)} rows, {len(errs)} problems")
    if show and rows:
        print(json.dumps(summary(rows), indent=1))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
