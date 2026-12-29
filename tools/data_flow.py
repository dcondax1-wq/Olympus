#!/usr/bin/env python3
"""DATA FLOW index (day-1220-dataflow, owner 12-20: "Make sure all data is getting to the right spots and doing the best it can").

Keeps the generated half of docs/DATA_FLOW.md: EVERY data file (.json) a page of the phone site loads (tools/web_public/**/*.js|html, the
JARVIS brain tools/web_public/jarvis/connect.js included), with the builder that writes it, where that builder runs and the pages that
read it. The hand-written half of the doc (the main feeds: source -> builder -> where -> file -> readers -> max age) sits above it.

    python -X utf8 tools/data_flow.py            print what is missing (a page loads a file nobody builds / a stale doc), change nothing
    python -X utf8 tools/data_flow.py --write    rewrite the generated section of docs/DATA_FLOW.md (between the two markers)
    python -X utf8 tools/data_flow.py --check    exit 1 when the doc's generated section is not current (tests/test_data_flow.py)

How a builder is found (read only, stdlib): a Python file under tools/ engine/ scripts/ research/ agency/ (or server.py) that names the
file's site path ("nq/hubs/dayplan.json") or its folder + file name, preferring one that writes JSON. Where it runs = which runner names
that builder: the Claude scheduled jobs (research/runner/JOBS.md), the cloud nights (tools/learn_night.py, tools/hubs/nightly.py), the site publish (tools/build_web_dashboard.py,
tools/gh_publish.py), the PC (engine/, server.py, tools/bat/*.bat), the GitHub Actions workflows (.github/workflows/: NOTE they do not
run on dcondax1-wq/Olympus, whose default branch main is a README only), else "by hand / a helper session". A file with no builder
must be listed in HAND (a hand-written content file, a test fixture or a demo) with one line saying so.
"""
from __future__ import annotations

import argparse
import glob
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
WEB = os.path.join(ROOT, "tools", "web_public")
DOC = os.path.join(ROOT, "docs", "DATA_FLOW.md")
BEGIN = "<!-- data_flow.py: generated below, do not edit by hand (python -X utf8 tools/data_flow.py --write) -->"
END = "<!-- data_flow.py: generated above -->"
SKIP_NAMES = {"manifest.json", "package.json", "config.json", "tokenizer.json", "tokenizer_config.json"}
# files a page loads that no script writes: hand-written content, fixtures for tests, demos (path from the site root -> why)
HAND = {
    "deepfield/data/skeptic.json": "python -m deepfield run (deepfield/engine/export.py)",
    "kalshilab/data/paper.json": "python -m kalshilab run (kalshilab/store + report)",
    "jarvis/voices/clips.json": "tools/jarvis_voice/make_clips.mjs (the spoken clips, made once per voice)",
    "memelab/data/money.json": "the Meme lab's paper answer (memelab/, no wallet, no real money)",
    "nq/hubs/cryptopulse.json": "tools/hubs/cryptopulse_build.py (tools/hubs/nightly.py)",
    "nq/hubs/dollar.json": "tools/hubs/dollar_build.py (tools/hubs/nightly.py)",
    "nq/hubs/economy.json": "tools/hubs/economy_build.py (tools/hubs/nightly.py)",
    "nq/strats/atlas.json": "tools/build_strats.py (one file per strategy, the name is built at run time)",
    "renaissance/hubs/giant/brain.json": "copy of research/flowbase/brain.json (order flow study, 12-25)",
    "renaissance/intel/data/trade-events.json": "tools/intel_trade_build.py",
    "renaissance/intel/data/trade-form.json": "tools/intel_trade_build.py",
    "aegis/data/health.fixture.json": "test fixture (the page's demo state)",
    "agency/demos/summary.json": "tools/agency_demos_build.py (from every demos/<name>/demo.json)",
    "agency/demos/climate/credits.json": "hand-written: the sample's picture credits",
    "agency/demos/pipes/credits.json": "hand-written: the sample's picture credits",
    "agency/factory/samples.json": "hand-written: 9 made-up clients to try the site maker with",
    "agency/offers/sample.json": "hand-written: one made-up client for the closing room's practice",
    "renaissance/hubs/worldland.json": "Natural Earth 1:50m land (public domain), simplified once; it never changes",
    "agency/expert/playbook.json": "hand-written agency content",
    "agency/expert/summary.json": "hand-written agency content",
    "agency/sections.json": "hand-written agency content",
    "agency/showcase/brand.json": "hand-written agency content",
    "cities/athens-fixture.json": "test fixture",
    "cities/hellas-builders.json": "hand-written city content",
    "cities/hellas-fixture.json": "test fixture",
    "hub/help.json": "hand-written help text",
    "hub/steps.json": "hand-written setup steps",
    "hub/whatsnew.json": "hand-written (what's new, written at each landing)",
    "nq/x-brain-demo.json": "demo data (shown only when the real file is missing)",
    "nq/x-perf.fixture.json": "test fixture",
    "nq/x-system-demo.json": "demo data (shown only when the real file is missing)",
    "omega/data/shipped.json": "hand-written (what shipped, written at each landing)",
    "sibyl/suggestions_fixture.json": "test fixture",
    "symposium/fixture.json": "test fixture",
    "world/fixture.json": "test fixture",
    "colosseum/fixture.json": "test fixture",
    "pc_off.json": "hand-kept copy of research/livegap/pc_off.json (the owner's planned PC-off days, added only on his word)",
    "renaissance/trading_state.json": "hand-kept: the owner's trading pause dates, for pages with no PC report (edit when he changes it; nqline.js, twowords.js, bots.js, nqrest.js)",
}
RUNNERS = [  # (label, files whose text names the builders they run)
    ("cloud runner: research/runner/JOBS.md (Claude scheduled jobs)", ["research/runner/JOBS.md"]),
    ("cloud night: tools/hubs/nightly.py", ["tools/hubs/nightly.py"]),
    ("cloud night: tools/learn_night.py", ["tools/learn_night.py"]),
    ("site publish: tools/build_web_dashboard.py", ["tools/build_web_dashboard.py", "tools/gh_publish.py", "tools/cronos/site.py"]),
    ("PC", ["server.py", "engine/*.py", "engine/*/*.py", "tools/bat/*.bat", "tools/pc_report.py", "scripts/*.ps1"]),
    ("GitHub Actions (NOT running: workflows only run from main)", [".github/workflows/*.yml", "tools/cronos/*.py"]),
]


def _read(p: str) -> str:
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def tracked_json() -> set:
    try:
        out = subprocess.run(["git", "ls-files", "tools/web_public"], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        out = ""
    pre = "tools/web_public/"
    return {ln[len(pre):] for ln in out.splitlines() if ln.endswith(".json") and ln.startswith(pre)}


REF = re.compile(r"""['"`]((?:\.\./|\./)?[A-Za-z0-9_][A-Za-z0-9_./-]*\.json)""")


def page_refs(web: str = WEB, tracked: set | None = None) -> tuple:
    """({site path: {pages}} of tracked data files the pages load, {raw ref: {pages}} of refs that are no tracked file)"""
    tracked = tracked_json() if tracked is None else tracked
    refs, other = {}, {}
    for dp, _dn, fn in os.walk(web):
        for f in fn:
            if not f.endswith((".js", ".mjs", ".html")) or f == "sw.js":
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(dp, web)
            page = os.path.relpath(p, web).replace(os.sep, "/")
            for m in REF.finditer(_read(p)):
                x = m.group(1)
                if os.path.basename(x) in SKIP_NAMES:
                    continue
                cands = [os.path.normpath(os.path.join(rel, x)).replace(os.sep, "/"), os.path.normpath(x.lstrip("./")).replace(os.sep, "/")]
                hit = next((c for c in cands if c in tracked), None)
                (refs.setdefault(hit, set()) if hit else other.setdefault(x, set())).add(page)
    return refs, other


def connect_files(web: str = WEB) -> dict:
    """the FILES table of the JARVIS brain (tools/web_public/jarvis/connect.js): {key: site path}"""
    s = _read(os.path.join(web, "jarvis", "connect.js"))
    m = re.search(r"export const FILES = \{(.*?)\};", s, re.S)
    return dict(re.findall(r"(\w+):\s*'([^']+\.json)'", m.group(1))) if m else {}


def _sources() -> dict:
    pats = ["tools/**/*.py", "engine/**/*.py", "scripts/**/*.py", "research/**/*.py", "agency/**/*.py", "server.py"]
    out = {}
    for pat in pats:
        for p in glob.glob(os.path.join(ROOT, pat), recursive=True):
            r = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if "/tests/" in r or r.startswith("tests/") or r == "tools/data_flow.py":
                continue
            out[r] = _read(p)
    return out


WRITES = re.compile(r"json\.dump|write_text|\.write\(|_write|atomic")


def _score(path: str, text: str) -> int:
    """how surely `text` (a script) WRITES the site file `path`: 0 = it never names it"""
    d, b = os.path.dirname(path), os.path.basename(path)
    if b not in text:
        return 0
    parts = [x for x in d.split("/") if x]
    best = 0
    for ln in text.splitlines():
        if b not in ln:
            continue
        named = path in ln or (all(f'"{x}"' in ln or f"'{x}'" in ln or f"/{x}/" in ln for x in parts) and (f'"{b}"' in ln or f"'{b}'" in ln))
        if not named:
            continue
        sc = 2
        if re.search(r"^\s*[A-Z_]*OUT[A-Z0-9_]*\s*=|--out|\bout\s*=|default=|json\.dump\(|\.write\(", ln):
            sc = 6
        elif re.search(r"^\s*[A-Z_][A-Z0-9_]*\s*=|\bout\b|write|->", ln):
            sc = 4
        best = max(best, sc)
    if not best and path in text:
        best = 1
    return best + (1 if best and WRITES.search(text) else 0)


# checkers and readers that name many site files (never their builder)
READERS = {"tools/truth_check.py", "tools/freshness.py", "tools/claude_watch.py", "tools/data_health.py", "tools/inventory_build.py",
           "tools/site_checks.py", "tools/site_selfcheck.py", "tools/archive_banners.py", "tools/jarvis_deep.py", "tools/compliance_audit.py"}
# hand-checked builders of the main feeds (the search alone picks a reader for these)
BUILDER = {"trading/trades.json": ["tools/trading_export.py"], "status_feed.json": ["tools/pc_report.py (PC: the topic names; posts go to ntfy)"],
           "edge.json": ["tools/edge_health.py"], "business/accounts.json": ["tools/board.py"], "business/payday.json": ["tools/nqdash_export.py"],
           "nq/brief.json": ["tools/premarket_brief.py"]}


def builders(path: str, src: dict) -> list:
    if path in BUILDER:
        return BUILDER[path]
    sc = sorted(((_score(path, s), p) for p, s in src.items() if p not in READERS), key=lambda x: (-x[0], x[1]))
    sc = [x for x in sc if x[0] > 0]
    if not sc:                    # named only by its folder + file name apart (a loop, an f-string): the scripts that hold both, writers first
        d, b = os.path.dirname(path), os.path.basename(path)
        last = d.split("/")[-1] if d else ""
        hits = [p for p, s in sorted(src.items()) if p not in READERS and (f'"{b}"' in s or f"'{b}'" in s or f"/{b}" in s)
                and (not d or f'"{last}"' in s or f"'{last}'" in s or d in s)]
        w = [p for p in hits if WRITES.search(src[p])]
        return (w or hits)[:3]
    top = sc[0][0]
    return [p for s, p in sc if s >= max(top - 1, 3)][:3] or [sc[0][1]]


def runner_texts() -> list:
    """[(label, text, names imported by `from tools import a, b` / `import tools.x`)] of every runner"""
    out = []
    for label, pats in RUNNERS:
        txt = ""
        for pat in pats:
            for p in sorted(glob.glob(os.path.join(ROOT, pat))):
                txt += _read(p) + "\n"
        names = set()
        for m in re.finditer(r"^\s*(?:from\s+[\w.]+\s+)?import\s+([\w., ]+)", txt, re.M):
            names |= {x.strip().split(" ")[0].split(".")[-1] for x in m.group(1).split(",") if x.strip()}
        out.append((label, txt, names))
    return out


def where(builder: str, runners: list) -> list:
    builder = builder.split(" ")[0]
    stem = os.path.splitext(os.path.basename(builder))[0]
    mod = builder[:-3].replace("/", ".") if builder.endswith(".py") else builder
    if builder.startswith("engine/") or builder == "server.py":
        return ["PC"]
    top = builder.count("/") == 1 and builder.startswith("tools/")       # tools/x.py: `from tools import x` names it; a nested build.py does not
    keys = (builder, builder.replace("/", "\\"), mod) + ((f"{stem}.py",) if top else ())
    return [label for label, txt, names in runners if any(k in txt for k in keys) or (top and stem in names)]


def rows() -> tuple:
    refs, other = page_refs()
    for p in connect_files().values():
        refs.setdefault(p, set()).add("jarvis/connect.js")
    src, run = _sources(), runner_texts()
    out = []
    for path in sorted(refs):
        bs = builders(path, src)
        ws = sorted({w for b in bs for w in where(b, run)})
        out.append({"file": path, "builders": bs, "hand": HAND.get(path), "where": ws, "pages": sorted(refs[path])})
    return out, other


def table(R: list, other: dict) -> str:
    L = [BEGIN, "", "## Every data file a page loads (generated)", "",
         f"{len(R)} files. Builder = the script that writes it (found by search); where = the runner that starts that builder "
         "(blank = by hand / a helper session: no schedule names it). Pages = up to 3 readers.", "",
         "| file (site path) | builder | where it runs | read by |", "|---|---|---|---|"]
    for r in R:
        b = ", ".join(f"`{x}`" for x in r["builders"]) or (f"hand: {r['hand']}" if r["hand"] else "**NONE FOUND**")
        pg = ", ".join(r["pages"][:3]) + (f" +{len(r['pages']) - 3}" if len(r["pages"]) > 3 else "")
        L.append(f"| `{r['file']}` | {b} | {'; '.join(r['where']) or '-'} | {pg} |")
    L += ["", "### Loaded by a page but not a file in the repo", "",
          "Built at publish time (home.json, data.json, money/*, day/*, me/*: tools/build_web_dashboard.py / the PC's publish), fetched from "
          "a branch at publish (cronos/status.json), a phone-only cache, or a model file of the voice engine. Listed so a dead link is seen.", ""]
    L += [f"- `{k}` ({', '.join(sorted(v)[:2])})" for k, v in sorted(other.items())]
    L += ["", END]
    return "\n".join(L) + "\n"


def missing(R: list) -> list:
    return [r["file"] for r in R if not r["builders"] and not r["hand"]]


def render(doc: str, gen: str) -> str:
    if BEGIN in doc and END in doc:
        return doc[:doc.index(BEGIN)] + gen + doc[doc.index(END) + len(END) + 1:]
    return doc.rstrip("\n") + "\n\n" + gen


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    R, other = rows()
    gen = table(R, other)
    doc = _read(DOC)
    new = render(doc, gen)
    miss = missing(R)
    for f in miss:
        print(f"NO BUILDER: {f} (add its builder, or list it in tools/data_flow.py HAND with why)")
    if a.write:
        with open(DOC, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new)
        print(f"wrote {os.path.relpath(DOC, ROOT)}: {len(R)} files, {len(miss)} without a builder")
        return 0
    same = new == doc
    print(f"{len(R)} page data files, {len(miss)} without a builder; docs/DATA_FLOW.md is {'current' if same else 'NOT current: --write'}")
    return 0 if (same and not miss) or not a.check else 1


if __name__ == "__main__":
    sys.exit(main())
