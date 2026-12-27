"""Cloud side of EXPORT ALL (day-1221-exportall, docs/EXPORT_ALL.md): fetch the PRIVATE data repo dcondax1-wq/olympus-data, check
it against its manifest, put every file where the research tools already look, and say what is there.

A cloud session first attaches the repo (add_repo owner=dcondax1-wq repo=olympus-data), then:
    python -X utf8 tools/data_pull_private.py              clone / update into data/private/olympus-data, verify, install, report
    python -X utf8 tools/data_pull_private.py --src DIR    use a clone that is already on disk
    python -X utf8 tools/data_pull_private.py --rows       also count every file's rows against the manifest (slower)
    python -X utf8 tools/data_pull_private.py report       only the report (no fetch, no install)

Where things land (all gitignored: market data never goes into the public Olympus repo):
    hist/NQ/NQ_<MM-YY>_1m.csv.gz   -> data/nt_hist/NQ_<MM-YY>_1m.csv      tools/nt_hist_1m.py all reads it as it is
    hist/ES/...                    -> data/nt_hist_es/
    ticks/NQ/<YYYY-MM>/<day>.csv.gz -> data/ticks/<day>.csv.gz            engine/tickrec.read_day / load (only days not held already)
    pc_days/<day>/of/*             -> data/pc_days/<day>/of/              tools/of_backfill.py / the order-flow studies
    ofx/, bars/, verdict/          -> data/of_private/...                 load_m1 / load_fp1 / load_bk1 below
"""
from __future__ import annotations

import argparse
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass
URL = "https://github.com/dcondax1-wq/olympus-data"
DEST = os.path.join(ROOT, "data", "private", "olympus-data")
PRIV = os.path.join(ROOT, "data", "of_private")


def _sha(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _rows(p: str):
    if not (p.endswith(".csv.gz") or p.endswith(".csv")):
        return None
    op = gzip.open if p.endswith(".gz") else open
    with op(p, "rb") as fh:
        return max(0, sum(1 for _ in fh) - 1)


def find_src(src: str | None = None) -> str | None:
    for p in ([src] if src else []) + [DEST, os.path.join(os.path.dirname(ROOT), "olympus-data"), "/home/user/olympus-data"]:
        if p and os.path.isfile(os.path.join(p, "manifest.json")):
            return p
    return None


def fetch(dest: str = DEST, url: str = URL, run=subprocess.run) -> tuple:
    """(ok, words): a shallow clone, or a shallow update of the one already in dest."""
    try:
        if os.path.isdir(os.path.join(dest, ".git")):
            r = run(["git", "-C", dest, "fetch", "-q", "--depth", "1", "origin", "main"], capture_output=True, text=True, timeout=3600)
            if r.returncode == 0:
                r = run(["git", "-C", dest, "reset", "-q", "--hard", "FETCH_HEAD"], capture_output=True, text=True, timeout=600)
        else:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            r = run(["git", "clone", "-q", "--depth", "1", url, dest], capture_output=True, text=True, timeout=3600)
        if r.returncode != 0:
            return False, "git could not fetch the data repo (attach it first: add_repo dcondax1-wq/olympus-data): " + (r.stderr or "")[-200:]
        return True, "fetched"
    except Exception as e:  # noqa: BLE001
        return False, f"fetch failed: {e.__class__.__name__}"


def verify(src: str, rows: bool = False) -> dict:
    """Every manifest file present with its sha256 / bytes (and rows with rows=True). {"ok", "files", "bad": [...]}."""
    man = json.load(open(os.path.join(src, "manifest.json"), encoding="utf-8"))
    bad = []
    files = man.get("files") or {}
    for rel, e in sorted(files.items()):
        p = os.path.join(src, *rel.split("/"))
        if not os.path.isfile(p):
            bad.append(f"{rel}: missing")
            continue
        if os.path.getsize(p) != int(e.get("bytes") or -1):
            bad.append(f"{rel}: size {os.path.getsize(p)} != {e.get('bytes')}")
            continue
        if _sha(p) != e.get("sha256"):
            bad.append(f"{rel}: sha256 differs")
            continue
        if rows and e.get("rows") is not None and _rows(p) != int(e["rows"]):
            bad.append(f"{rel}: rows {_rows(p)} != {e['rows']}")
    return {"ok": not bad, "files": len(files), "bad": bad, "manifest": man}


def _same(a: str, b: str) -> bool:
    try:
        return os.path.getsize(a) == os.path.getsize(b) and _sha(a) == _sha(b)
    except OSError:
        return False


def safe_rel(rel: str) -> bool:
    """A manifest path may only name a file below its own folder (no '..', no absolute / drive parts)."""
    parts = str(rel).split("/")
    return bool(rel) and not str(rel).startswith(("/", "\\")) and all(x not in ("", ".", "..") and ":" not in x and "\\" not in x
                                                                       for x in parts)


def install(src: str, man: dict, root: str = ROOT) -> dict:
    """Copy / unpack every manifest file to its research place. Existing tick days are never overwritten. -> counts."""
    n = {"hist": 0, "ticks": 0, "ticks_kept": 0, "pc_days": 0, "other": 0}
    priv = os.path.join(root, "data", "of_private")
    for rel in sorted((man.get("files") or {})):
        parts = rel.split("/")
        if not safe_rel(rel):
            continue
        p = os.path.join(src, *parts)
        if parts[0] == "hist" and len(parts) == 3 and rel.endswith(".csv.gz"):
            d = os.path.join(root, "data", "nt_hist" if parts[1] == "NQ" else "nt_hist_" + parts[1].lower())
            os.makedirs(d, exist_ok=True)
            out = os.path.join(d, parts[2][:-3])
            with gzip.open(p, "rb") as fi, open(out + ".tmp", "wb") as fo:
                shutil.copyfileobj(fi, fo)
            os.replace(out + ".tmp", out)
            n["hist"] += 1
        elif parts[0] == "ticks" and len(parts) == 4:
            day = parts[3].split(".")[0]
            td = os.path.join(root, "data", "ticks")
            if glob.glob(os.path.join(td, day + ".*")):
                n["ticks_kept"] += 1
                continue
            os.makedirs(td, exist_ok=True)
            shutil.copyfile(p, os.path.join(td, day + ".csv.gz"))
            n["ticks"] += 1
        elif parts[0] == "pc_days" and len(parts) == 4:
            out = os.path.join(root, "data", "pc_days", parts[1], "of", parts[3])
            if not _same(p, out):
                os.makedirs(os.path.dirname(out), exist_ok=True)
                shutil.copyfile(p, out)
                n["pc_days"] += 1
        elif parts[0] in ("ofx", "bars", "verdict") or rel == "hist/report.json":
            out = os.path.join(priv, *parts)
            if not _same(p, out):
                os.makedirs(os.path.dirname(out), exist_ok=True)
                shutil.copyfile(p, out)
                n["other"] += 1
    return n


def report(man: dict) -> list:
    out = [f"olympus-data: {len(man.get('files') or {})} files, updated {man.get('updated', '?')}"]
    for k, o in sorted((man.get("summary") or {}).items()):
        span = f", days {o.get('days')} ({o.get('first')} .. {o.get('last')})" if o.get("days") else ""
        roots = f", roots {'/'.join(o.get('roots') or [])}" if o.get("roots") else ""
        out.append(f"  {k:8} {o.get('files', 0):5} files {int(o.get('bytes') or 0) / 1e6:8.1f} MB {int(o.get('rows') or 0):>12,} rows{span}{roots}")
    for rel, e in sorted((man.get("files") or {}).items()):
        if rel.startswith("hist/") and e.get("contract"):
            out.append(f"  {e['contract']:9} {int(e.get('rows') or 0):>9,} one-minute bars")
    return out


# ------------------------------------------------------------------------------------------------ loaders for the studies
def _load(kind: str, root: str, day: str, base: str = PRIV):
    import pandas as pd
    p = os.path.join(base, "ofx", root, day[:7], f"{root}_{day}_{kind}.csv.gz")
    return pd.read_csv(p) if os.path.exists(p) else None


def load_m1(root: str, day: str, base: str = PRIV):
    """Per minute: t, o h l c, d (delta), vol, buy, sell, unk, n, nb, ns, vwap, mx, big trades b1b/b1s/v1b/v1s, b2b/b2s/v2b/v2s."""
    return _load("m1", root, day, base)


def load_fp1(root: str, day: str, base: str = PRIV):
    """The footprint: t, k (price = k * 0.25), a (bought at the ask), b (sold at the bid), u (no side), n."""
    return _load("fp1", root, day, base)


def load_bk1(root: str, day: str, base: str = PRIV):
    """The book per minute (engine/ofsum.depth_summary at 60 s): n, bid5, ask5, imb, imb1, ofi, pulls / stacks, spread, dep1."""
    return _load("bk1", root, day, base)


def days(root: str = "NQ", base: str = PRIV) -> list:
    return sorted({os.path.basename(p).split("_")[1] for p in glob.glob(os.path.join(base, "ofx", root, "*", f"{root}_*_m1.csv.gz"))})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", nargs="?", default="pull", choices=["pull", "report"])
    ap.add_argument("--src")
    ap.add_argument("--rows", action="store_true")
    a = ap.parse_args(argv)
    src = find_src(a.src)
    if a.cmd == "pull" and not a.src:
        ok, why = fetch()
        print(("[OK] " if ok else "[FIX] ") + why)
        src = find_src() if ok else src
    if not src:
        print("[FIX] no copy of olympus-data with a manifest.json: attach it (add_repo dcondax1-wq/olympus-data) and run again")
        return 2
    v = verify(src, rows=a.rows)
    print(f"[{'OK' if v['ok'] else 'FIX'}] manifest: {v['files']} files, {len(v['bad'])} bad" + ("" if v["ok"] else ": " + "; ".join(v["bad"][:5])))
    if a.cmd == "pull" and not v["ok"]:
        print("[FIX] nothing installed: the copy does not match its manifest (run again to re-fetch)")
    elif a.cmd == "pull":
        n = install(src, v["manifest"])
        print(f"[OK] installed: {n['hist']} history files (data/nt_hist*), {n['ticks']} tick days (data/ticks; {n['ticks_kept']} already "
              f"held), {n['pc_days']} day summaries (data/pc_days), {n['other']} order-flow / bar files (data/of_private)")
    print("\n".join(report(v["manifest"])))
    return 0 if v["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
