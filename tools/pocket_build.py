"""Packs core/ for the phone: tools/web_public/jarvis/pocket/core.zip (the engine, the same on every build of the same files) and files.json (the site's own data files it reads fresh).
    python3 tools/pocket_build.py [--check]      --check = say if the pack is older than the code"""
import hashlib, io, json, pathlib, re, sys, urllib.request, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent; OUT = ROOT / "tools/web_public/jarvis/pocket"; SKIP = re.compile(r"__pycache__|\.(?:md|swift|plist|sh|webp|woff2)$|web_leads|agency/(?:autopilot/.*(?:html|png|csv)|content|billing|demo|templates|calls|golive|makers|nightly/(?!proof|__init__)|redesign|upsells|roofing)")
OURS = ("core", "agency", "friday", "connector")                       # never the bot's own engine: nothing on the phone can reach an order
def wanted():
    """core, and every python file of the repo it really imports"""
    import modulefinder
    F = {p for p in (ROOT / "core").rglob("*") if p.is_file()} | {p for p in (ROOT / "agency/os").rglob("*") if p.is_file()} | {p for p in (ROOT / "friday").glob("*.py*")} | {p for p in (ROOT / "connector").glob("*.json")}; seen, todo = set(), [p for p in F if p.suffix == ".py"]
    while todo:
        p = todo.pop()
        if p in seen: continue
        seen.add(p); s = p.read_text("utf-8"); base = p.parent.relative_to(ROOT).parts
        for m in re.finditer(r"^\s*(?:from (\.*)([\w.]*) import ([^\n#]+)|import ([^\n#]+))", s, re.M):
            names = [x.strip().split(" as ")[0] for x in re.sub(r"[()]", "", m[3] or m[4] or "").split(",")]; up = len(m[1] or ""); root = base[:len(base) - up + 1] if up else (); pre = (*root, *[x for x in (m[2] or "").split(".") if x])
            for c in [pre, *[(*pre, *n.split(".")) for n in names]] if m[4] is None else [tuple(n.split(".")) for n in names]:
                for q in (ROOT.joinpath(*c).with_suffix(".py") if c else ROOT, *[ROOT.joinpath(*c[:i]) / "__init__.py" for i in range(1, len(c) + 1)]):
                    if q.is_file() and q not in seen and q.relative_to(ROOT).parts[0] in OURS: F.add(q); todo.append(q)
    F |= {ROOT / l.strip() for f in ("core/NEEDS.txt", "agency/os/NEEDS.txt", "friday/NEEDS.txt") if (ROOT / f).is_file() for l in (ROOT / f).read_text().splitlines() if l.strip() and not l.startswith("#") and (ROOT / l.strip()).is_file()} | {p for p in (ROOT / "agency").glob("*.json") if "example" not in p.name}
    return sorted(str(p.relative_to(ROOT)) for p in F if not SKIP.search(str(p.relative_to(ROOT))) and p.stat().st_size < 600_000)


LEADS = re.compile(r"^tools/web_public/agency/leads/|^data/board/")        # real businesses, his own notes: on his computer, never on the site
def public(L):
    """the pack goes out with the site, so it passes the site's own privacy pass (tools/site_privacy.py): private files stay out, ids and names in data are masked. -> {name: bytes}, [left out]"""
    import tempfile; sys.path.insert(0, str(ROOT)); from tools import site_privacy as P
    raw = {n: (ROOT / n).read_bytes() for n in L if not LEADS.search(n)}; ok = lambda n: n.startswith("core/adapters/samples/") or n in ("agency/os/sample.json", "agency/config.example.json")   # invented people, .example addresses, 555 numbers
    gone = [n for n in L if n not in raw]
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        for n, b in raw.items():
            if n.endswith(".py") or ok(n): continue
            (t / n).parent.mkdir(parents=True, exist_ok=True); (t / n).write_bytes(b)
        P.scrub(str(t))
        for n in [n for n in raw if not n.endswith(".py") and not ok(n)]:
            if (t / n).is_file(): raw[n] = (t / n).read_bytes()
            else: gone.append(n); del raw[n]
    return raw, sorted(gone)


def pack():
    b = io.BytesIO(); z = zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=9); D, _ = public(wanted()); L = sorted(D); stamp = lambda n: zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0))
    for n in L: i = stamp(n); i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, D[n])
    tz = next(iter(sorted((ROOT / "tools/pocket").glob("tzdata-*.whl"))), None)
    if not tz: sys.exit("[STOP] tools/pocket/tzdata-*.whl is not in this checkout: without it the phone knows no time zones (git sparse-checkout add tools/pocket)")
    if tz:
        with zipfile.ZipFile(tz) as w: [z.writestr((lambda i: (setattr(i, "compress_type", zipfile.ZIP_DEFLATED), i)[1])(stamp(n)), w.read(n)) for n in sorted(w.namelist()) if n.startswith("tzdata/")]
    z.close(); return b.getvalue(), L


if __name__ == "__main__":
    b, L = pack(); f = OUT / "core.zip"; same = f.is_file() and f.read_bytes() == b; S = [[n, n.removeprefix("tools/web_public/")] for n in L if n.startswith("tools/web_public/") and n.endswith(".json")]
    J = OUT / "pocket.js"; js = J.read_text("utf-8"); v = hashlib.sha256(b + b"".join((OUT / n).read_bytes() for n in ("boot.py", "worker.js"))).hexdigest()[:8]; new = re.sub(r"const V = '\?v=\w+'", f"const V = '?v={v}'", js); same = same and new == js      # a phone never mixes an old engine with a new page
    if "--check" in sys.argv: print("[OK] the phone's engine is up to date" if same else "[FIX] run python3 tools/pocket_build.py"); sys.exit(not same)
    f.write_bytes(b); J.write_text(new, "utf-8"); (OUT / "files.json").write_text(json.dumps(S)); print(f"{len(L)} files, {len(b) / 1024:.0f} KB, version {v}")
