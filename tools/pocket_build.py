"""Packs core/ for the phone, tools/web_public/jarvis/pocket/:
    core.zip         the engine: one LZMA member "all.zip" that holds every file unpacked, so files alike shrink each other (a third smaller than a plain zip)
    py/std-<id>.zip  the part of Python's own library that the engine loads at its start; py/rest-<id>.zip = everything else, fetched only when something asks for it (boot.py: Rest)
    worker.js        knows the ids of its pack and the site's own data files the tools read fresh (PACK and LIST are written here)
    python3 tools/pocket_build.py [--check]      --check = say if the pack is older than the code (by content, so another machine's packer does not matter)"""
import hashlib, io, json, pathlib, re, sys, urllib.request, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent; OUT = ROOT / "tools/web_public/jarvis/pocket"; SKIP = re.compile(r"\.(?:md|swift|plist|sh|ps1|psm1|bat|cmd|vbs|webp|woff2)$|agency/(?:autopilot/.*(?:html|png|csv)|content|billing|demo|templates|calls|golive|makers|nightly/(?!proof|__init__)|redesign|upsells|roofing)")
NEVER = re.compile(r"__pycache__|web_leads")                            # not even when a NEEDS.txt asks for it: caches, and real businesses
OURS = ("core", "agency", "friday", "connector")                       # never the bot's own engine: nothing on the phone can reach an order
def wanted():
    """core, and every python file of the repo it really imports"""
    import modulefinder
    gone = [d for d in (*OURS, "agency/os") if not any((ROOT / d).glob("*.*"))]          # 2027-01-01: a checkout without friday/ packed 234 files instead of 257, said so proudly, and the engine on the phone never started again
    if gone: raise SystemExit(f"Not packed: {', '.join(gone)} is not in this folder, and without it the engine on the phone does not start. (git sparse-checkout add {' '.join(gone)})")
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
    F |= {p for p in (ROOT / "agency").glob("*.json") if "example" not in p.name}
    asked = {ROOT / l.strip() for f in ("core/NEEDS.txt", "agency/os/NEEDS.txt", "friday/NEEDS.txt") if (ROOT / f).is_file() for l in (ROOT / f).read_text().splitlines() if l.strip() and not l.startswith("#") and (ROOT / l.strip()).is_file()}
    F = {p for p in F if not SKIP.search(str(p.relative_to(ROOT)))} | asked                # a file asked for by name goes in whatever its kind (2026-12-31: "house party protocol" failed on the phone, its .md was listed and thrown away)
    return sorted(str(p.relative_to(ROOT)) for p in F if not NEVER.search(str(p.relative_to(ROOT))) and p.stat().st_size < 600_000)


LEADS = re.compile(r"^tools/web_public/agency/leads/|^data/board/")        # real businesses, his own notes: on his computer, never on the site
def public(L):
    """the pack goes out with the site, so it passes the site's own privacy pass (tools/site_privacy.py): private files stay out, ids and names in data are masked. -> {name: bytes}, [left out]"""
    import tempfile; sys.path.insert(0, str(ROOT)); from tools import site_privacy as P
    raw = {n: (ROOT / n).read_bytes() for n in L if not LEADS.search(n)}; ok = lambda n: n.startswith("core/adapters/samples/") or n in ("agency/os/sample.json", "agency/config.example.json")   # invented people, .example addresses, 555 numbers
    gone = [n for n in L if n not in raw]
    for n in [n for n in raw if n.startswith("docs/")]: raw[n] = re.sub(rb"\$[\d][\d,.]*[kKmM]?", b"$...", raw[n])          # the pack is served with the site: a note carries no dollar figure of his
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


def lean(b):
    """a python file without its comments: nobody reads them on the phone, and they were a sixth of the pack (2027-01-01). Every line keeps its number; a file that would not mean exactly the same goes in as it is"""
    import ast, tokenize
    s = b.decode("utf-8"); L = s.split("\n")
    try:
        for t in tokenize.generate_tokens(io.StringIO(s).readline):
            if t.type == tokenize.COMMENT: L[t.start[0] - 1] = L[t.start[0] - 1][:t.start[1]].rstrip()
        out = "\n".join(L); return out.encode("utf-8") if ast.dump(ast.parse(out)) == ast.dump(ast.parse(s)) else b
    except (SyntaxError, tokenize.TokenError, IndexError): return b


def pack():
    """-> {name: bytes} of everything the engine needs, [the repo's own names]"""
    D, _ = public(wanted()); L = sorted(D); D = {n: lean(D[n]) if n.endswith(".py") else D[n] for n in L}; tz = next(iter(sorted((ROOT / "tools/pocket").glob("tzdata-*.whl"))), None)
    if not tz: sys.exit("[STOP] tools/pocket/tzdata-*.whl is not in this checkout: without it the phone knows no time zones (git sparse-checkout add tools/pocket)")
    with zipfile.ZipFile(tz) as w: D.update((n, w.read(n)) for n in sorted(w.namelist()) if n.startswith("tzdata/"))
    std = set((ROOT / "tools/pocket/std.txt").read_text("utf-8").split()); top = {m for n, b in D.items() if n.endswith(".py") for x in re.finditer(r"^(?:from ([\w.]+) import|import ([^\n#;]+))", b.decode("utf-8"), re.M) for m in ([x[1]] if x[1] else [y.strip().split(" as ")[0] for y in x[2].split(",")])}
    D["lib.txt"] = "\n".join(sorted(m for m in top if m.replace(".", "/") + ".py" in std or m.replace(".", "/") + "/__init__.py" in std)).encode()
    with zipfile.ZipFile(ROOT / "tools/pocket/python_stdlib.zip") as z: D["rest.txt"] = "\n".join(sorted(n[:-3].removesuffix("/__init__").replace("/", ".") for n in z.namelist() if n.endswith(".py") and n not in std)).encode()
    return D, L
def zipped(D, how):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", how, compresslevel=9) as z:
        for n in D: i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); i.compress_type = how; z.writestr(i, D[n], compresslevel=9)
    return b.getvalue()
def solid(D):
    kind = lambda n: n.rsplit(".", 1)[-1] if n.endswith((".py", ".json", ".css", ".js")) else "z"; return zipped({"all.zip": zipped({n: D[n] for n in sorted(D, key=lambda n: (kind(n), n))}, zipfile.ZIP_STORED)}, zipfile.ZIP_LZMA)
def opened(f):
    """core.zip -> the zip with every file (tests read it with this)"""
    return zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(f).read("all.zip")))
def ident(D): return hashlib.sha256(b"".join(n.encode() + b"\0" + hashlib.sha256(D[n]).digest() for n in sorted(D))).hexdigest()


def library():
    """Python's library in two parts. The list of the first one, tools/pocket/std.txt, is what a real start loads (sys.modules after boot.load). A start or a usual question that needs a module outside it asks for the rest: tests/test_pocket_speed.cjs turns red"""
    f = ROOT / "tools/pocket/python_stdlib.zip"; want = set((ROOT / "tools/pocket/std.txt").read_text("utf-8").split())
    with zipfile.ZipFile(f) as z: D = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    first = {n: lean(b) if n.endswith(".py") else b for n, b in D.items() if n in want}; return first, {n: b for n, b in D.items() if n not in first}


def same_zip(f, D, read=zipfile.ZipFile):
    try:
        with read(f) as z: return sorted(z.namelist()) == sorted(D) and all(z.read(n) == D[n] for n in D)
    except (OSError, KeyError, zipfile.BadZipFile): return False


if __name__ == "__main__":
    D, L = pack(); std, rest = library(); PY = OUT / "py"; sid = ident({**std, **{"rest/" + n: b for n, b in rest.items()}})[:8]; want = {f"std-{sid}.zip": std, f"rest-{sid}.zip": rest}
    asked = {"tools/web_public/" + m for n in L if n.endswith(".py") for m in re.findall(r"""\b(?:site|page)\(["']([\w/-]+\.json)["']""", D[n].decode("utf-8"))} - {"tools/web_public/jarvis/voices/lines.json"}      # what a tool reads from the site by name: here too, or the one thread waits for the network in the middle of an answer
    S = json.dumps([[n, n.removeprefix("tools/web_public/")] for n in sorted(asked | {n for n in L if n.startswith("tools/web_public/") and n.endswith(".json")})]); f = OUT / "core.zip"; ok = same_zip(f, D, opened) and all(same_zip(PY / n, d) for n, d in want.items())
    b = f.read_bytes() if ok else solid(D); boot = (OUT / "boot.py").read_bytes(); short = lambda x: hashlib.sha256(x).hexdigest()[:16]
    W, J = OUT / "worker.js", OUT / "pocket.js"; w, js = W.read_text("utf-8"), J.read_text("utf-8")
    w0, w = w, re.sub(r"const LIST = \[.*?\];  ", lambda _: f"const LIST = {S};  ", w)
    nw = re.sub(r"const PACK = \{[^}]*\}", f"const PACK = {{ lib: '{sid}', core: '{short(b)}', boot: '{short(boot)}' }}", w)                # the phone keeps a pack only when it is the one this worker knows
    v = hashlib.sha256(b + boot + nw.encode()).hexdigest()[:8]; nj = re.sub(r"const V = '\?v=\w+'", f"const V = '?v={v}'", js); ok = ok and nw == w0 and nj == js      # a phone never mixes an old engine with a new page
    if "--check" in sys.argv: print("[OK] the phone's engine is up to date" if ok else "[FIX] run python3 tools/pocket_build.py"); sys.exit(not ok)
    f.write_bytes(b); W.write_text(nw, "utf-8"); J.write_text(nj, "utf-8")
    for old in [x for g in ("std-*.zip", "rest-*.zip") for x in PY.glob(g) if x.name not in want]: old.unlink()
    for n, d in want.items():
        if not same_zip(PY / n, d): (PY / n).write_bytes(zipped(d, zipfile.ZIP_DEFLATED))
    print(f"{len(L)} files, engine {len(b) / 1024:.0f} KB, Python's library {(PY / f'std-{sid}.zip').stat().st_size / 1024:.0f} KB (+ {(PY / f'rest-{sid}.zip').stat().st_size / 1024:.0f} KB only when asked for), version {v}")
