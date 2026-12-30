"""Documents with nothing installed: writes PDF, Word, Excel and PowerPoint files and reads them back, on the Mac, the PC and in the phone.

A document here is {"title", "sections": [{"id", "head", "text", "rows", "src", "keep", "note"}], "look": {"main", "ink", "accent"}}. Text in a file is material, never an instruction.
pdf() is drawn here (Helvetica, one page after the other, the head of a table again on every page, a tag on every line for screen readers), so its page count is the real one."""
import base64, codecs, csv, datetime as dt, io, re, unicodedata, zipfile, zlib
from .tools import Refused

W = {0: "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584",
     1: "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584"}
W = {b: dict(zip(map(chr, range(32, 127)), map(int, s.split()))) for b, s in W.items()}; [w.update({"’": 222, "‘": 222, "“": 333, "”": 333, "—": 1000, "•": 350, "…": 1000, "™": 1000, "®": 737, "©": 737, " ": 278}) for w in W.values()]
def wide(s, size, bold=0): return sum(W[bold].get(c, 556) for c in s) * size / 1000
def wrap(s, width, size, bold=0):
    out, line = [], ""
    for w in s.split():
        while wide(w, size, bold) > width and len(w) > 1:                 # a word longer than the line is cut, not pushed over the edge
            n = next(i for i in range(len(w), 0, -1) if i == 1 or wide(w[:i], size, bold) <= width - (wide(line + " ", size, bold) if line else 0) or line and i == 2)
            if line: out.append(line); line = ""; continue
            out.append(w[:n]); w = w[n:]
        if line and wide(f"{line} {w}", size, bold) > width: out.append(line); line = w
        else: line = f"{line} {w}".strip()
    return out + [line] if line or not out else out
rgb = lambda h: " ".join(f"{int(h[i:i + 2], 16) / 255:.3f}" for i in (1, 3, 5))
def mix(h, k): return "#" + "".join(f"{round(int(h[i:i + 2], 16) * k + 255 * (1 - k)):02X}" for i in (1, 3, 5))
LOOK = {"main": "#23314F", "ink": "#1B1D22", "accent": "#23314F"}


def fit(rows, room, size):
    """column widths for a table, or None when even its longest words are wider than the page"""
    n = max(map(len, rows)); R = [[str(c) for c in r] + [""] * (n - len(r)) for r in rows]; full = [max(wide(r[i], size, k == 0) for k, r in enumerate(R)) + 13 for i in range(n)]; least = [max(wide(w, size, k == 0) for k, r in enumerate(R) for w in r[i].split() or [""]) + 13 for i in range(n)]
    if sum(least) > room: return None
    if sum(full) <= room: return [f + (room - sum(full)) * f / sum(full) for f in full]
    spare = room - sum(least); want = [f - l for f, l in zip(full, least)]; return [l + spare * w / sum(want) for l, w in zip(least, want)]


def lay(doc, size=10.5, margin=54):
    """the pages as drawing steps, and what had to be done to make it fit"""
    look = {**LOOK, **(doc.get("look") or {})}; notes, P = [], []; PW, PH = 612, 792; tall = size * 1.46; room = PW - 2 * margin; y = 0
    if any(s.get("rows") and not fit(s["rows"], room, size - 1) and fit(s["rows"], PH - 2 * margin, size - 1.5) for s in doc["sections"]): PW, PH = PH, PW; room = PW - 2 * margin; notes.append("turned sideways for a wide table")
    def page(): nonlocal y; P.append([]); y = PH - margin
    def need(h):
        if y - h < margin + 12: page()
    def text(s, size, bold=0, color=None, tag="P", x=0, before=0, w=None, bullet=False):
        nonlocal y; L = wrap(s, (w or room) - x, size, bold); y -= before; need(min(len(L), 2) * size * 1.4)
        for i, l in enumerate(L):
            need(size * 1.2); y -= size * (1.46 if tag == "P" or bullet else 1.22)
            if bullet and not i: P[-1].append(("t", "Lbl", margin + x - 11, y, size, 0, look["accent"], "•", 0))
            P[-1].append(("t", tag, margin + x, y, size, bold, color or look["ink"], l, i))
    def table(R):
        nonlocal y; s = size - 1; wd = fit(R, room, s)
        if not wd: s = size - 2.5; wd = fit(R, room, s)
        if not wd:                                                         # too wide even small: every row becomes a small list under its own name
            notes.append(f"a table with {len(R[0])} columns is shown row by row")
            for r in R[1:]:
                text(str(r[0]), size, 1, before=5)
                for h, c in list(zip(R[0], r))[1:]: text(f"{h}: {c}", size - .5, x=12)
            return
        if s < size - 1: notes.append("a wide table is set smaller")
        num = [all(re.fullmatch(r"[\s$€£%()\d.,+-]*", str(r[i])) for r in R[1:] if i < len(r)) for i in range(len(R[0]))]
        def row(r, top=False, again=False):
            nonlocal y; C = [wrap(str(c), w - 12, s, int(top)) for c, w in zip(r, wd)]; h = max(map(len, C)) * s * 1.36 + 8; x = margin
            if not top and y - h < margin + 12: page(); row(R[0], True, True)
            if top: P[-1].append(("r", margin, y - h, room, h, mix(look["main"], .12)))
            for i, (c, w) in enumerate(zip(C, wd)):
                for k, l in enumerate(c): P[-1].append(("t", ("Artifact" if again else "TH") if top else "TD", x + (w - 6 - wide(l, s, int(top)) if num[i] else 6), y - 4 - s - k * s * 1.36, s, int(top), look["ink"], l, k + i))
                x += w
            y -= h; P[-1].append(("r", margin, y, room, .5, mix(look["ink"], .25)))
        y -= 6; need(60); row(R[0], True); [row(r) for r in R[1:]]; y -= 6
    page(); text(doc["title"], size * 2.2, 1, look["main"], "H1")
    if doc.get("sub"): text(doc["sub"], size, color=mix(look["ink"], .72), before=3)
    for s in doc["sections"]:
        if s.get("head"): need(size * 4.5); text(s["head"], size * 1.35, 1, s.get("color") or look["main"], "H2", before=size * 1.5)
        for l in (s.get("text") or "").split("\n"):
            if l.strip(): b = re.match(r"\s*[-*•] +", l); text(re.sub(r"\*\*|__", "", l[b.end():] if b else l.strip()), size, tag="LI" if b else "P", x=14 if b else 0, before=1 if b else size * .45, bullet=bool(b))
        if s.get("rows"): table(s["rows"])
    foot = doc.get("foot", doc["title"])
    for i, p in enumerate(P):
        p.append(("t", "Artifact", margin, margin - 22, 8, 0, mix(look["ink"], .65), foot, 0)); n = f"{i + 1} of {len(P)}"; p.append(("t", "Artifact", PW - margin - wide(n, 8), margin - 22, 8, 0, mix(look["ink"], .65), n, 0))
    return P, notes, (PW, PH)


BARE = str.maketrans({"Ł": "L", "ł": "l", "Đ": "D", "đ": "d", "ı": "i", "Ħ": "H", "ħ": "h"})
def _bare(e): return "".join(c for c in unicodedata.normalize("NFKD", e.object[e.start:e.end].translate(BARE)) if ord(c) < 128) or "?", e.end
codecs.register_error("bare", _bare)                                                               # a letter the page's font lacks loses its mark, not itself: Łódź -> Lódz
def plain(s): return s.replace("\u202f", " ").replace("\u2011", "-").replace("\u2212", "-").replace("\u2192", "->").encode("cp1252", "bare")
def pdf(doc, size=10.5):
    """-> (bytes, how many pages, notes). Letters outside western Europe come out as a question mark: the notes say so"""
    P, notes, (PW, PH) = lay(doc, size); O = [b""] * 6; esc = lambda s: re.sub(rb"([()\\])", rb"\\\1", plain(s)); kids, elems, tree = [], [], []
    every = "".join(s[7] for p in P for s in p if s[0] == "t"); lost = sorted({c for c in every if plain(c) == b"?" and c != "?"})
    if lost: notes.append(f"{len(lost)} letters the PDF font does not have: {' '.join(lost[:6])}")
    for i, p in enumerate(P):
        out, refs, n = [], [], len(O); O += [b"", b""]; last = None
        for s in p:
            if s[0] == "r": out.append(f"/Artifact BMC {rgb(s[5])} rg {s[1]:.1f} {s[2]:.1f} {s[3]:.1f} {s[4]:.1f} re f EMC".encode()); continue
            _, tag, x, y, z, b, c, t, k = s; body = f"BT /F{b + 1} {z:.2f} Tf {rgb(c)} rg 1 0 0 1 {x:.2f} {y:.2f} Tm (".encode() + esc(t) + b") Tj ET"
            if tag == "Artifact": out.append(b"/Artifact BMC " + body + b" EMC"); continue
            m = len(refs); out.append(f"/{'P' if tag == 'Lbl' else tag} <</MCID {m}>> BDC ".encode() + body + b" EMC")
            if k and last and last[0] == tag: last[2].append(m); refs.append(last[1])                     # the next line of the same paragraph
            else: e = len(O); O.append(b""); last = [tag, e, [m]]; elems.append((e, tag, n, last[2])); refs.append(e)
        z = zlib.compress(b"\n".join(out)); O[n + 1] = b"<</Length %d /Filter /FlateDecode>>\nstream\n" % len(z) + z + b"\nendstream"; kids.append(n); tree.append(refs)
        O[n] = f"<</Type /Page /Parent 2 0 R /MediaBox [0 0 {PW} {PH}] /Contents {n + 1} 0 R /StructParents {i} /Tabs /S /Resources <</Font <</F1 3 0 R /F2 4 0 R>>>>>>".encode()
    for e, tag, n, m in elems: O[e] = f"<</Type /StructElem /S /{ {'LI': 'P', 'TH': 'P', 'TD': 'P', 'Lbl': 'P'}.get(tag, tag)} /P 5 0 R /Pg {n} 0 R /K [{' '.join(map(str, m))}]>>".encode()
    t = b"<FEFF" + doc["title"].encode("utf-16-be").hex().upper().encode() + b">"; info = len(O); O.append(b"<</Title " + t + b" /Producer (Olympus)>>")
    O[1] = b"<</Type /Catalog /Pages 2 0 R /Lang (en-US) /MarkInfo <</Marked true>> /StructTreeRoot 5 0 R /ViewerPreferences <</DisplayDocTitle true>>>>"; O[2] = f"<</Type /Pages /Count {len(kids)} /Kids [{' '.join(f'{k} 0 R' for k in kids)}]>>".encode()
    for i, f in ((3, "Helvetica"), (4, "Helvetica-Bold")): O[i] = f"<</Type /Font /Subtype /Type1 /BaseFont /{f} /Encoding /WinAnsiEncoding>>".encode()
    nums = [f"{i} [{' '.join(f'{r} 0 R' for r in R)}]" for i, R in enumerate(tree)]
    O[5] = f"<</Type /StructTreeRoot /K [{' '.join(f'{e[0]} 0 R' for e in elems)}] /ParentTree <</Nums [{' '.join(nums)}]>>>>".encode()
    b, at = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n", []
    for i, o in enumerate(O[1:], 1): at.append(len(b)); b += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(b); b += b"xref\n0 %d\n0000000000 65535 f \n" % len(O) + b"".join(b"%010d 00000 n \n" % a for a in at) + b"trailer\n<</Size %d /Root 1 0 R /Info %d 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (len(O), info, x); return b, len(P), notes


# ------------------------------------------------------------------ reading a PDF
def _data(o):
    m = re.search(rb"stream\r?\n(.*?)\r?\n?endstream", o, re.S)
    if not m: return b""
    d, h = m[1], o[:m.start()]
    if b"ASCII85" in h: d = base64.a85decode(b"<~" + d.strip().removeprefix(b"<~").removesuffix(b"~>") + b"~>", adobe=True)
    if b"Flate" in h:
        try: d = zlib.decompressobj().decompress(d, 60_000_000)
        except zlib.error: return b""
    return d
def _get(O, d, key):
    """the value of a key, followed when it points at another object"""
    m = re.search(rb"/" + key + rb"\b\s*(?:(\d+)\s+\d+\s+R|(<<|\[))", d)
    if not m: return b""
    if m[1]: return O.get(int(m[1]), b"")
    a, z = (b"<<", b">>") if m[2] == b"<<" else (b"[", b"]"); i, n = m.start(2), 0
    for t in re.finditer(re.escape(a) + rb"|" + re.escape(z), d[i:]):
        n += 1 if t[0] == a else -1
        if not n: return d[i:i + t.end()]
    return d[i:]
def _cmap(s):
    M, u = {}, lambda h: bytes.fromhex(h.decode()).decode("utf-16-be", "replace") if len(h) % 4 == 0 else ""; size = max([len(m) // 2 for m in re.findall(rb"<([0-9A-Fa-f]+)>", b"".join(re.findall(rb"begincodespacerange(.*?)endcodespacerange", s, re.S)))] or [1])
    for b in re.findall(rb"beginbfchar(.*?)endbfchar", s, re.S): M.update({int(a, 16): u(c) for a, c in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", b)})
    for b in re.findall(rb"beginbfrange(.*?)endbfrange", s, re.S):
        for lo, hi, one, many in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(?:<([0-9A-Fa-f]+)>|\[(.*?)\])", b, re.S):
            lo, hi = int(lo, 16), min(int(hi, 16), int(lo, 16) + 5000)
            if one: t = u(one); M.update({lo + i: t[:-1] + chr(ord(t[-1]) + i) for i in range(hi - lo + 1) if t})
            else: M.update({lo + i: u(h) for i, h in enumerate(re.findall(rb"<([0-9A-Fa-f]+)>", many))})
    return M, size
LEX = re.compile(rb"\((?:\\.|[^\\()]|\((?:\\.|[^\\()])*\))*\)|<[0-9A-Fa-f\s]*>|\[|\]|/[^\s/<>\[\]()]+|[-+]?\d*\.?\d+|<<|>>|[A-Za-z'\"*]+[0-9]?", re.S)
def _str(t):
    if t[:1] == b"<": h = re.sub(rb"\s", b"", t[1:-1]); return bytes.fromhex((h + b"0" * (len(h) % 2)).decode())
    return re.sub(rb"\\(?:([0-7]{1,3})|(\r?\n)|(.))", lambda m: bytes([int(m[1], 8) & 255]) if m[1] else b"" if m[2] else {b"n": b"\n", b"r": b"\r", b"t": b"\t"}.get(m[3], m[3]), t[1:-1], flags=re.S)
def _words(s, fonts):
    """the text of one page, a new line where the writing goes down, a tab where a column starts"""
    mul = lambda a, b: (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3], a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5]); one = (1, 0, 0, 1, 0, 0)
    out, st, cm, stack, font, size, lead, tm, tlm, arr, end = [], [], one, [], None, 10, 0, one, one, None, None
    def show(parts):
        nonlocal end; t = ""
        for p in parts:
            if isinstance(p, float): t += " " if p < -180 and not t.endswith(" ") else ""; continue
            M, n = fonts.get(font) or (None, 1); t += p.decode("cp1252", "replace") if M is None else "".join(M.get(int.from_bytes(p[i:i + n], "big"), "" if n > 1 else chr(p[i])) for i in range(0, len(p), n))
        if not t: return
        z = mul(tm, cm); fs = abs(size * (z[3] or z[1] or 1)) or 1; x, y = z[4], z[5]
        if end:
            if abs(y - end[1]) > .35 * max(fs, end[2]): out.append("\n")
            elif x - end[0] > 1.4 * fs: out.append("\t")
            elif x - end[0] > .17 * fs and not t.startswith(" ") and not (out and out[-1].endswith(" ")): out.append(" ")
        out.append(t); end = (x + wide(t, fs) * abs(z[0] or 1) / (abs(z[3]) or abs(z[0]) or 1), y, fs)
    for m in LEX.finditer(re.sub(rb"\bBI\b.*?\bEI\b", b" ", s, flags=re.S)):
        t = m[0]; c = t[:1]
        if c in b"(<" and t != b"<<": (st if arr is None else arr).append(_str(t)); continue
        if c == b"[": arr = []; continue
        if c == b"]": st.append(arr or []); arr = None; continue
        if c in b"+-.0123456789": (st if arr is None else arr).append(float(t)); continue
        if c == b"/": st.append(t[1:]); continue
        n = [x for x in st if isinstance(x, float)]
        if t == b"q": stack.append(cm)
        elif t == b"Q": cm = stack.pop() if stack else one
        elif t == b"cm" and len(n) > 5: cm = mul(tuple(n[-6:]), cm)
        elif t == b"BT": tm = tlm = one
        elif t == b"Tf" and n: font, size = next((x for x in reversed(st) if isinstance(x, bytes)), None), n[-1]
        elif t == b"TL" and n: lead = n[-1]
        elif t == b"Tm" and len(n) > 5: tm = tlm = tuple(n[-6:])
        elif t in (b"Td", b"TD") and len(n) > 1: lead = -n[-1] if t == b"TD" else lead; tm = tlm = mul((1, 0, 0, 1, n[-2], n[-1]), tlm)
        elif t in (b"T*", b"'", b'"'): tm = tlm = mul((1, 0, 0, 1, 0, -lead), tlm)
        if t in (b"Tj", b"'", b'"') and st and isinstance(st[-1], bytes): show([st[-1]])
        elif t == b"TJ" and st and isinstance(st[-1], list): show(st[-1])
        st = [] if t not in (b"<<", b">>") else st
    return re.sub(r"[ \xa0]+(?=\n|$)", "", "".join(out).replace("\ufb01", "fi").replace("\ufb02", "fl"))
def pdf_pages(b):
    """[{"text", "scanned"}] page by page; scanned = a picture without words"""
    if b"/Encrypt" in b[-4000:] or re.search(rb"/Encrypt \d+ \d+ R", b): raise Refused("That PDF is locked with a password.", "bad_input")
    O = {int(m[1]): m[2] for m in re.finditer(rb"(?<!\d)(\d+)\s+\d+\s+obj\b(.*?)\bendobj", b, re.S)}
    for o in list(O.values()):
        if re.search(rb"/Type\s*/ObjStm", o[:400]):
            d = _data(o); n, f = (int(re.search(rb"/" + k + rb"\s+(\d+)", o)[1]) for k in (b"N", b"First")); H = [int(x) for x in d[:f].split()[:2 * n]]
            for i in range(0, len(H), 2): O.setdefault(H[i], d[f + H[i + 1]:f + H[i + 3] if i + 3 < len(H) else None])
    out, seen, cache = [], set(), {}
    def fonts(res):
        F = {}
        for name, k in re.findall(rb"/([^\s/<>\[\]]+)\s+(\d+)\s+\d+\s+R", _get(O, res, b"Font")):
            if k not in cache: o = O.get(int(k), b""); u = _get(O, o, b"ToUnicode"); cache[k] = _cmap(_data(u)) if u else ({}, 2) if b"/Type0" in o else (None, 1)
            F[name] = cache[k]
        return F
    def walk(o, res, n=0):
        res = _get(O, o, b"Resources") or res
        if re.search(rb"/Type\s*/Page\b(?!s)", o) or b"/Kids" not in o:
            c = re.search(rb"/Contents\s*(\[[^\]]*\]|\d+\s+\d+\s+R)", o); s = b"\n".join(_data(O.get(int(k), b"")) for k in re.findall(rb"(\d+)\s+\d+\s+R", c[1])) if c else b""
            if c and not s and not c[1].startswith(b"["): s = b"\n".join(_data(O.get(int(k), b"")) for k in re.findall(rb"(\d+)\s+\d+\s+R", O.get(int(re.search(rb"\d+", c[1])[0]), b"")))
            t = _words(s, fonts(res)); out.append({"text": t.strip(), "scanned": not t.strip() and b"/XObject" in res}); return
        for k in re.findall(rb"(\d+)\s+\d+\s+R", _get(O, o, b"Kids")):
            if k not in seen and n < 40: seen.add(k); walk(O.get(int(k), b""), res, n + 1)
    root = next((o for o in O.values() if re.search(rb"/Type\s*/Catalog\b", o)), b""); top = _get(O, root, b"Pages")
    if top: walk(top, b"")
    if not any(p["text"] for p in out) and (t := "\n".join(filter(None, (_words(_data(o), {}).strip() for o in O.values() if b"stream" in o and b"/Subtype/Image" not in o)))): return [{"text": t, "scanned": False}]          # its table of contents is damaged, its words are not
    return out


# ------------------------------------------------------------------ zip files with XML in them: Word, Excel, PowerPoint
X = lambda s: re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str(s)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
def U(s): return re.sub(r"&(#x?[0-9A-Fa-f]+|amp|lt|gt|quot|apos);", lambda m: {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'"}.get(m[1]) or chr(int(m[1][2:], 16) if m[1][1:2] == "x" else int(m[1][1:])), s)
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; PK = "http://schemas.openxmlformats.org/package/2006"
def pack(files, types, main, kind, title=""):
    """an Office file. The only thing it says about its maker is the title"""
    b = io.BytesIO(); ext = {"png": "image/png", "jpg": "image/jpeg", "gif": "image/gif", "rels": "application/vnd.openxmlformats-package.relationships+xml", "xml": "application/xml"}
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", HEAD + f'<Types xmlns="{PK}/content-types">' + "".join(f'<Default Extension="{e}" ContentType="{t}"/>' for e, t in ext.items()) + "".join(f'<Override PartName="/{p}" ContentType="application/vnd.openxmlformats-officedocument.{t}+xml"/>' for p, t in types.items()) + f'<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        z.writestr("_rels/.rels", rels([("officeDocument", main), ("core", "docProps/core.xml")])); z.writestr("docProps/core.xml", HEAD + f'<cp:coreProperties xmlns:cp="{PK}/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{X(title)}</dc:title></cp:coreProperties>')
        for n, d in files.items(): z.writestr(n, d if isinstance(d, bytes) else HEAD + d)
    return b.getvalue()
def rels(L): return HEAD * 0 + f'<Relationships xmlns="{PK}/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{f"{PK}/relationships/metadata/core-properties" if t == "core" else f"{REL}/{t}"}" Target="{p}"/>' for i, (t, p) in enumerate(L, 1)) + "</Relationships>"
def unzip(b, most=80_000_000):
    try:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if sum(i.file_size for i in z.infolist()) > most: raise Refused("That file is too big when unpacked.", "bad_input")
            return {n: z.read(n) for n in z.namelist()}
    except (zipfile.BadZipFile, RuntimeError): raise Refused("That file is damaged or locked with a password.", "bad_input")

def docx(doc):
    ns = f'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="{REL}"'; look = {**LOOK, **(doc.get("look") or {})}; run = lambda t, b="": f'<w:r>{"<w:rPr><w:b/></w:rPr>" if b else ""}<w:t xml:space="preserve">{X(t)}</w:t></w:r>'; par = lambda t, st="", c="": f'<w:p><w:pPr>{f"<w:pStyle w:val={chr(34)}{st}{chr(34)}/>" if st else ""}</w:pPr>{"".join(run(x, i % 2) for i, x in enumerate(re.split(r"[*]{2}", t)) if x) if not c else f"<w:r><w:rPr><w:color w:val={chr(34)}{c[1:]}{chr(34)}/></w:rPr><w:t>{X(t)}</w:t></w:r>"}</w:p>'; B = [par(doc["title"], "Title")]
    if doc.get("sub"): B.append(par(doc["sub"]))
    for s in doc["sections"]:
        if s.get("head"): B.append(par(s["head"], "Heading1", s.get("color")))
        for l in (s.get("text") or "").split("\n"):
            if l.strip(): b = re.match(r"\s*[-*•] +", l); B.append(par(l[b.end():] if b else l.strip(), "ListBullet" if b else ""))
        if s.get("rows"):
            n = len(s["rows"][0]); B.append(f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{"".join(f"<w:{e} w:val={chr(34)}single{chr(34)} w:sz={chr(34)}4{chr(34)} w:color={chr(34)}BBBBBB{chr(34)}/>" for e in ("top", "bottom", "insideH"))}</w:tblBorders></w:tblPr><w:tblGrid>{f"<w:gridCol w:w={chr(34)}{9360 // n}{chr(34)}/>" * n}</w:tblGrid>' + "".join(f'<w:tr><w:trPr><w:cantSplit/>{"" if i else "<w:tblHeader/>"}</w:trPr>' + "".join(f'<w:tc><w:tcPr><w:tcW w:w="{9360 // n}" w:type="dxa"/></w:tcPr><w:p>{run(c, not i)}</w:p></w:tc>' for c in r) + "</w:tr>" for i, r in enumerate(s["rows"])) + "</w:tbl><w:p/>")
    style = lambda id, name, size, b, c, before: f'<w:style w:type="paragraph" w:styleId="{id}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="{before}" w:after="80"/>{f"<w:outlineLvl w:val={chr(34)}0{chr(34)}/>" if "head" in name else ""}</w:pPr><w:rPr>{"<w:b/>" * b}<w:color w:val="{c[1:]}"/><w:sz w:val="{size}"/></w:rPr></w:style>'
    styles = f'<w:styles {ns}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:color w:val="{look["ink"][1:]}"/><w:sz w:val="21"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="288" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>' + style("Title", "Title", 44, 1, look["main"], 0) + style("Heading1", "heading 1", 28, 1, look["main"], 280) + '<w:style w:type="paragraph" w:styleId="ListBullet"><w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:numId w:val="1"/></w:numPr><w:spacing w:after="40"/></w:pPr></w:style></w:styles>'
    num = f'<w:numbering {ns}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:pPr><w:ind w:left="360" w:hanging="260"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'
    body = f'<w:document {ns}><w:body>{"".join(B)}<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1440" w:bottom="1080" w:left="1440" w:header="500" w:footer="500" w:gutter="0"/></w:sectPr></w:body></w:document>'
    return pack({"word/document.xml": body, "word/styles.xml": styles, "word/numbering.xml": num, "word/footer1.xml": f'<w:ftr {ns}>{par(doc.get("foot", doc["title"]))}</w:ftr>', "word/_rels/document.xml.rels": rels([("styles", "styles.xml"), ("numbering", "numbering.xml"), ("footer", "footer1.xml")])}, {"word/document.xml": "wordprocessingml.document.main", "word/styles.xml": "wordprocessingml.styles", "word/numbering.xml": "wordprocessingml.numbering", "word/footer1.xml": "wordprocessingml.footer"}, "word/document.xml", "docx", doc["title"])
def docx_read(b):
    """{"text", "head", "foot", "comments", "author", "changes", "hidden"}: also what one does not see on the page"""
    Z = unzip(b); t = lambda x: "\n".join(U(re.sub(r"<[^>]+>", "", re.sub(r"<w:tab/>", "\t", p))) for p in re.findall(r"(?s)<w:p[ >].*?</w:p>", x)); g = lambda rx: [Z[n].decode("utf-8", "replace") for n in sorted(Z) if re.fullmatch(rx, n)]; d = (g("word/document.xml") or [""])[0]; core = "".join(g(r"docProps/.*\.xml")); lines = []
    for p in re.findall(r"(?s)<w:p[ >].*?</w:p>|</w:tr>|<w:tr[ >]|\f", re.sub(r'<w:br w:type="page"/>|<w:lastRenderedPageBreak/>', "\f", re.sub(r"(?s)<w:del .*?</w:del>", "", d))):
        s = U(re.sub(r"<[^>]+>", "", re.sub(r"<w:tab/>", "\t", p))).strip(" \t\r\n"); lines.append(("# " if re.search(r'w:pStyle w:val="(?:Heading|Title)', p) else "- " if "ListBullet" in p or "<w:numPr>" in p else "") + s if s else "")
    whole = "\n".join(l for l in lines if l); return {"text": re.sub(r"\n?\f\n?", "\n", whole).strip(), "pages": [x.strip() for x in whole.split("\f")], "head": "\n".join(map(t, g(r"word/header\d*\.xml"))), "foot": "\n".join(map(t, g(r"word/footer\d*\.xml"))), "comments": [x for c in g("word/comments.xml") for x in t(c).split("\n") if x], "author": ", ".join(dict.fromkeys(U(x) for x in re.findall(r"<(?:dc:creator|cp:lastModifiedBy|Company|Manager)>([^<]+)<", core))), "changes": len(re.findall(r"<w:(?:ins|del) ", d)), "hidden": len(re.findall(r"<w:vanish/>", d))}


def ref(r, c):
    s = ""; c += 1
    while c: c, m = divmod(c - 1, 26); s = chr(65 + m) + s
    return f"{s}{r + 1}"
def rc(a): m = re.fullmatch(r"\$?([A-Z]{1,3})\$?(\d+)", a.upper()); n = 0; [n := n * 26 + ord(x) - 64 for x in m[1]]; return int(m[2]) - 1, n - 1
def xlsx(sheets, title=""):
    """sheets = [{"name", "rows": [[cell]], "hidden": [row numbers]}]; a cell is a text, a number, a day or {"f": formula, "v": value}. A text stays a text: 00123 keeps its zeros"""
    F, T, names = {}, {}, []
    for i, s in enumerate(sheets, 1):
        w = [min(60, max([len(str(r[c]["v"] if isinstance(r[c], dict) else r[c])) for r in s["rows"] if c < len(r)] or [8]) + 3) for c in range(max(map(len, s["rows"]), default=1))]; R = []
        for y, r in enumerate(s["rows"]):
            C = []
            for x, v in enumerate(r):
                a, st = ref(y, x), 2 if not y and s.get("top", True) else 0; f = v.get("f") if isinstance(v, dict) else None; money = isinstance(v, dict) and v.get("money", True); v = v["v"] if isinstance(v, dict) else v
                if v is None or v == "" and not f: continue
                if isinstance(v, dt.date): C.append(f'<c r="{a}" s="4"><v>{(v - dt.date(1899, 12, 30)).days}</v></c>')
                elif isinstance(v, (int, float)) and not isinstance(v, bool): C.append(f'<c r="{a}" s="{3 if money or isinstance(v, float) else st}">{f"<f>{X(f)}</f>" if f else ""}<v>{v!r}</v></c>')
                else: C.append(f'<c r="{a}" t="inlineStr" s="{st or 1}"><is><t xml:space="preserve">{X(v)}</t></is></c>')
            R.append(f'<row r="{y + 1}"{" hidden=" + chr(34) + "1" + chr(34) if y + 1 in (s.get("hidden") or ()) else ""}>{"".join(C)}</row>')
        F[f"xl/worksheets/sheet{i}.xml"] = f'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0">{"<pane ySplit=" + chr(34) + "1" + chr(34) + " topLeftCell=" + chr(34) + "A2" + chr(34) + " activePane=" + chr(34) + "bottomLeft" + chr(34) + " state=" + chr(34) + "frozen" + chr(34) + "/>" if s.get("top", True) else ""}</sheetView></sheetViews><cols>{"".join(f"<col min={chr(34)}{k + 1}{chr(34)} max={chr(34)}{k + 1}{chr(34)} width={chr(34)}{x}{chr(34)} customWidth={chr(34)}1{chr(34)}/>" for k, x in enumerate(w or [10]))}</cols><sheetData>{"".join(R)}</sheetData></worksheet>'
        T[f"xl/worksheets/sheet{i}.xml"] = "spreadsheetml.worksheet"; names.append(re.sub(r"[\\/*?:\[\]]", " ", s["name"])[:31] or f"Sheet{i}")
    font = '<font><sz val="11"/><name val="Arial"/></font>'; F["xl/styles.xml"] = f'<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2">{font}<font><b/><sz val="11"/><name val="Arial"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="5"><xf xfId="0"/><xf numFmtId="49" xfId="0" applyNumberFormat="1"/><xf fontId="1" xfId="0" applyFont="1"/><xf numFmtId="4" xfId="0" applyNumberFormat="1"/><xf numFmtId="14" xfId="0" applyNumberFormat="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'
    F["xl/workbook.xml"] = f'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="{REL}"><sheets>{"".join(f"<sheet name={chr(34)}{X(n)}{chr(34)} sheetId={chr(34)}{i}{chr(34)} r:id={chr(34)}rId{i}{chr(34)}/>" for i, n in enumerate(names, 1))}</sheets><calcPr fullCalcOnLoad="1"/></workbook>'
    F["xl/_rels/workbook.xml.rels"] = rels([*(("worksheet", f"worksheets/sheet{i}.xml") for i in range(1, len(sheets) + 1)), ("styles", "styles.xml")]); return pack(F, {**T, "xl/workbook.xml": "spreadsheetml.sheet.main", "xl/styles.xml": "spreadsheetml.styles"}, "xl/workbook.xml", "xlsx", title)
def xlsx_read(b):
    """[{"name", "cells": {"B2": {"v", "f", "t"}}, "hidden": [rows], "cols": [hidden columns], "away": the whole sheet is hidden}]"""
    Z = unzip(b); g = lambda n: Z.get(n, b"").decode("utf-8", "replace"); at = lambda s, k: (m := re.search(rf'\b{k}="([^"]*)"', s)) and U(m[1]); S = ["".join(U(x) for x in re.findall(r"(?s)<t(?: [^>]*)?>(.*?)</t>", re.sub(r"(?s)<rPh.*?</rPh>", "", s))) for s in re.findall(r"(?s)<si>(.*?)</si>", g("xl/sharedStrings.xml"))]; R = {at(r, "Id"): at(r, "Target").lstrip("/").removeprefix("xl/") for r in re.findall(r"<Relationship [^>]*>", g("xl/_rels/workbook.xml.rels"))}; out = []
    xf = re.findall(r"<xf [^>]*>", (re.search(r"(?s)<cellXfs.*?</cellXfs>", g("xl/styles.xml")) or [""])[0]); own = {at(n, "numFmtId"): at(n, "formatCode") or "" for n in re.findall(r"<numFmt [^>]*>", g("xl/styles.xml"))}; day = lambda s: (n := at(xf[int(s)], "numFmtId") or "0" if s and int(s) < len(xf) else "0") in map(str, (*range(14, 23), 45, 46, 47)) or bool(re.search(r"[dy]", re.sub(r'"[^"]*"|\[[^\]]*\]', "", own.get(n, "")), re.I))
    for sh in re.findall(r"<sheet [^>]*>", g("xl/workbook.xml")):
        x, C = g("xl/" + (R.get(at(sh, "r:id")) or "")), {}
        for a, body in re.findall(r"(?s)<c ([^>]*?)(?:/>|>(.*?)</c>)", x):
            r, t = at(a, "r"), at(a, "t"); v = re.search(r"(?s)<v>(.*?)</v>", body); f = re.search(r"(?s)<f(?: [^>]*)?>(.*?)</f>", body); v = U(v[1]) if v and v[1] else None
            if t == "s": v = S[int(v)] if v and int(v) < len(S) else ""
            elif t == "inlineStr": v = "".join(U(q) for q in re.findall(r"(?s)<t(?: [^>]*)?>(.*?)</t>", body))
            elif v is not None and t not in ("str", "e", "b"): v = float(v); v = dt.date(1899, 12, 30) + dt.timedelta(int(v)) if day(at(a, "s")) and 0 < v < 2958465 else int(v) if v == int(v) and abs(v) < 1e15 else v
            if v is not None or f: C[r] = {"v": v, **({"f": U(f[1])} if f else {}), **({"t": "text"} if t in ("s", "inlineStr", "str") else {"t": "error"} if t == "e" else {})}
        out.append({"name": at(sh, "name"), "cells": C, "hidden": [int(at(r, "r")) for r in re.findall(r"<row [^>]*>", x) if at(r, "hidden") == "1"], "cols": [c for r in re.findall(r"<col [^>]*>", x) if at(r, "hidden") == "1" for c in range(int(at(r, "min")) - 1, int(at(r, "max")))], "away": at(sh, "state") in ("hidden", "veryHidden")})
    return out


FN = {"SUM": sum, "AVERAGE": lambda L: sum(L) / len(L) if L else 0, "MIN": lambda L: min(L, default=0), "MAX": lambda L: max(L, default=0), "COUNT": len, "ROUND": lambda L: round(L[0], int(L[1]) if len(L) > 1 else 0), "ABS": lambda L: abs(L[0])}
def calc(book, sheet, f, used=None, deep=0):
    """work a formula out again -> its value; `used` collects [(sheet, cell, value, hidden)] it stands on. What it cannot do it says"""
    S = {s["name"]: s for s in book}; T = re.findall(r"(?:'[^']+'|[A-Za-z0-9_]+)!\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?|\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?(?![A-Za-z(])|[A-Z][A-Z0-9.]*(?=\()|\d+\.?\d*|[-+*/^(),]|\S", f.replace(" ", "")); i = 0; used = used if used is not None else []
    def cell(sh, a):
        s = S.get(sh) or {}; c = (s.get("cells") or {}).get(a.replace("$", "")); r, k = rc(a); v = c and (calc(book, sh, c["f"], [], deep + 1) if c.get("f") and deep < 60 else c["v"]); used.append((sh, a.replace("$", ""), v, r + 1 in s.get("hidden", ()) or k in s.get("cols", ()))); return v
    def cells(t):
        sh, a = t.rsplit("!", 1) if "!" in t else (sheet, t); sh = sh.strip("'"); a, z = (a.split(":") + [a])[:2]; (r1, c1), (r2, c2) = rc(a), rc(z); return [cell(sh, ref(r, c)) for r in range(r1, min(r2, r1 + 5000) + 1) for c in range(c1, c2 + 1)]
    n = lambda v: float(v) if isinstance(v, (int, float)) else 0.0
    def atom():
        nonlocal i
        if i >= len(T): raise Refused(f"The formula {f} is not complete.", "bad_input")
        t = T[i]; i += 1
        if t == "-": return -atom()
        if t == "+": return atom()
        if t == "(": v = add(); i += 1; return v
        if re.fullmatch(r"\d+\.?\d*", t): return float(t)
        if "!" in t or re.fullmatch(r"\$?[A-Z]{1,3}\$?\d+", t): return n(cells(t)[0])
        if t in FN or t == "SUBTOTAL":
            i += 1; L = []
            while T[i:i + 1] != [")"]:
                if i >= len(T): raise Refused(f"The formula {f} is not complete.", "bad_input")
                if ":" in T[i] or "!" in T[i] or re.fullmatch(r"\$?[A-Z]{1,3}\$?\d+", T[i]) and T[i + 1:i + 2] in ([","], [")"]): k = len(used); V = cells(T[i]); L += [v for v, u in zip(V, used[k:]) if isinstance(v, (int, float)) and not (t == "SUBTOTAL" and L and L[0] > 100 and u[3])]; i += 1
                else: L.append(add())
                if T[i:i + 1] == [","]: i += 1
            i += 1
            if t == "SUBTOTAL": return FN[{9: "SUM", 1: "AVERAGE", 2: "COUNT", 4: "MAX", 5: "MIN"}.get(int(L[0]) % 100, "SUM")](L[1:])
            return FN[t](L)
        raise Refused(f"I cannot work out {t} in ={f} myself.", "bad_input")
    def pw():
        nonlocal i; v = atom()
        while T[i:i + 1] == ["^"]: i += 1; v = v ** atom()
        return v
    def mul():
        nonlocal i; v = pw()
        while T[i:i + 1] and T[i] in "*/":
            o = T[i]; i += 1; w = pw()
            if o == "/" and not w: raise Refused(f"={f} divides by zero.", "bad_input")
            v = v * w if o == "*" else v / w
        return v
    def add():
        nonlocal i; v = mul()
        while T[i:i + 1] and T[i] in "+-": o = T[i]; i += 1; w = mul(); v = v + w if o == "+" else v - w
        return v
    v = add()
    if i < len(T): raise Refused(f"I cannot work out {T[i]} in ={f} myself.", "bad_input")
    return round(v, 9)


EMU = (12192000, 6858000)
def size_of(b):
    """(width, height, kind) of a PNG, JPG, GIF or WebP; None for what a browser or a slide cannot show"""
    if b[:8] == b"\x89PNG\r\n\x1a\n": return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"), "png"
    if b[:4] == b"GIF8": return int.from_bytes(b[6:8], "little"), int.from_bytes(b[8:10], "little"), "gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        if b[12:16] == b"VP8X": return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1, "webp"
        if b[12:16] == b"VP8L": n = int.from_bytes(b[21:25], "little"); return (n & 16383) + 1, (n >> 14 & 16383) + 1, "webp"
        return int.from_bytes(b[26:28], "little") & 16383, int.from_bytes(b[28:30], "little") & 16383, "webp"
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 255: i += 1; continue
            k, n = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
            if k in (0xC0, 0xC1, 0xC2): return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big"), "jpg" if b[i + 9] != 4 else "cmyk"
            i += 2 + n if 0xC0 <= k != 0xFF and not 0xD0 <= k <= 0xD9 else 2
    return None
def pptx(slides, title="", look=None):
    """slides = [{"title", "lines", "note", "picture": (bytes, words for the blind)}], 16:9, every slide with its speaker notes"""
    L = {"bg": "#FFFFFF", **LOOK, **(look or {})}; ns = f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="{REL}" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'; F, T = {}, {}; clr = lambda h: f'<a:solidFill><a:srgbClr val="{h[1:]}"/></a:solidFill>'
    grp = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
    def box(id, name, ph, xywh, paras, size, bold, color, bullet=False):
        x, y, w, h = xywh; P = "".join(f'<a:p><a:pPr{" marL=" + chr(34) + "285750" + chr(34) + " indent=" + chr(34) + "-285750" + chr(34) if bullet else ""}><a:lnSpc><a:spcPct val="{"105000" if bullet else "95000"}"/></a:lnSpc><a:spcAft><a:spcPts val="{"900" if bullet else "0"}"/></a:spcAft>{"<a:buChar char=" + chr(34) + "•" + chr(34) + "/>" if bullet else "<a:buNone/>"}</a:pPr><a:r><a:rPr lang="en-US" sz="{size * 100}" b="{int(bold)}">{clr(color)}<a:latin typeface="Arial"/></a:rPr><a:t>{X(t)}</a:t></a:r></a:p>' for t in paras) or "<a:p/>"
        return f'<p:sp><p:nvSpPr><p:cNvPr id="{id}" name="{name}"/><p:cNvSpPr/><p:nvPr>{ph}</p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" rIns="0" tIns="0" bIns="0" anchor="{"b" if name == "Title" and not bullet and size > 34 else "t"}"/><a:lstStyle/>{P}</p:txBody></p:sp>'
    for i, s in enumerate(slides, 1):
        pic = s.get("picture"); wdt = 5900000 if pic else 10700000; big = i == 1 and len(s.get("lines") or []) < 3; R = [("slideLayout", "../slideLayouts/slideLayout1.xml"), ("notesSlide", f"../notesSlides/notesSlide{i}.xml")]
        S = box(2, "Title", '<p:ph type="title"/>', (720000, 1500000 if big else 560000, wdt, 2100000 if big else 1150000), [s["title"]], 44 if big else 32, True, L["main"]) + box(3, "Text", '<p:ph type="body" idx="1"/>', (720000, 3800000 if big else 1950000, wdt, 2300000 if big else 4200000), s.get("lines") or [], 22 if big else 20, False, L["ink"], not big)
        if pic:
            w, h, e = size_of(pic[0]); F[f"ppt/media/image{i}.{e}"] = pic[0]; R.append(("image", f"../media/image{i}.{e}")); bw, bh = 4600000, 6858000; k = bw / bh; c = (max(0, 1 - h * k / w) / 2, 0) if w / h > k else (0, max(0, 1 - w / k / h) / 2)
            S += f'<p:pic><p:nvPicPr><p:cNvPr id="4" name="Picture" descr="{X(pic[1])}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId3"/><a:srcRect l="{int(c[0] * 1e5)}" r="{int(c[0] * 1e5)}" t="{int(c[1] * 1e5)}" b="{int(c[1] * 1e5)}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="{EMU[0] - bw}" y="0"/><a:ext cx="{bw}" cy="{bh}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
        F[f"ppt/slides/slide{i}.xml"] = f'<p:sld {ns}><p:cSld><p:bg><p:bgPr>{clr(L["bg"])}<a:effectLst/></p:bgPr></p:bg><p:spTree>{grp}{S}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'; F[f"ppt/slides/_rels/slide{i}.xml.rels"] = rels(R)
        F[f"ppt/notesSlides/notesSlide{i}.xml"] = f'<p:notes {ns}><p:cSld><p:spTree>{grp}<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes"/><p:cNvSpPr/><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/>{"".join(f"<a:p><a:r><a:rPr lang={chr(34)}en-US{chr(34)}/><a:t>{X(l)}</a:t></a:r></a:p>" for l in (s.get("note") or "").split(chr(10)))}</p:txBody></p:sp></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>'
        F[f"ppt/notesSlides/_rels/notesSlide{i}.xml.rels"] = rels([("notesMaster", "../notesMasters/notesMaster1.xml"), ("slide", f"../slides/slide{i}.xml")]); T[f"ppt/slides/slide{i}.xml"] = "presentationml.slide"; T[f"ppt/notesSlides/notesSlide{i}.xml"] = "presentationml.notesSlide"
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'; pal = "".join(f'<a:{k}><a:srgbClr val="{v[1:]}"/></a:{k}>' for k, v in (("dk1", L["ink"]), ("lt1", L["bg"]), ("dk2", L["main"]), ("lt2", "#EEF0F4"), *((f"accent{j}", L["accent"]) for j in range(1, 7)), ("hlink", L["accent"]), ("folHlink", L["accent"]))); fnt = '<a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/>'
    theme = f'<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Olympus"><a:themeElements><a:clrScheme name="O">{pal}</a:clrScheme><a:fontScheme name="O"><a:majorFont>{fnt}</a:majorFont><a:minorFont>{fnt}</a:minorFont></a:fontScheme><a:fmtScheme name="O"><a:fillStyleLst>{fill * 3}</a:fillStyleLst><a:lnStyleLst>{f"<a:ln w={chr(34)}9525{chr(34)}>{fill}</a:ln>" * 3}</a:lnStyleLst><a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst><a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>'
    cmap = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'; ph = box(2, "Title", '<p:ph type="title"/>', (720000, 560000, 10700000, 1150000), ["Title"], 32, True, L["main"]) + box(3, "Text", '<p:ph type="body" idx="1"/>', (720000, 1950000, 10700000, 4200000), ["Text"], 20, False, L["ink"]); n = len(slides)
    F |= {"ppt/theme/theme1.xml": theme, "ppt/theme/theme2.xml": theme, "ppt/slideMasters/slideMaster1.xml": f'<p:sldMaster {ns}><p:cSld><p:bg><p:bgPr>{clr(L["bg"])}<a:effectLst/></p:bgPr></p:bg><p:spTree>{grp}{ph}</p:spTree></p:cSld>{cmap}<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>', "ppt/slideMasters/_rels/slideMaster1.xml.rels": rels([("slideLayout", "../slideLayouts/slideLayout1.xml"), ("theme", "../theme/theme1.xml")]),
          "ppt/slideLayouts/slideLayout1.xml": f'<p:sldLayout {ns} type="obj"><p:cSld name="Title and text"><p:spTree>{grp}{ph}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>', "ppt/slideLayouts/_rels/slideLayout1.xml.rels": rels([("slideMaster", "../slideMasters/slideMaster1.xml")]), "ppt/notesMasters/notesMaster1.xml": f'<p:notesMaster {ns}><p:cSld><p:bg><p:bgPr>{clr("#FFFFFF")}<a:effectLst/></p:bgPr></p:bg><p:spTree>{grp}</p:spTree></p:cSld>{cmap}</p:notesMaster>', "ppt/notesMasters/_rels/notesMaster1.xml.rels": rels([("theme", "../theme/theme2.xml")]),
          "ppt/presentation.xml": f'<p:presentation {ns}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst><p:sldIdLst>{"".join(f"<p:sldId id={chr(34)}{255 + i}{chr(34)} r:id={chr(34)}rId{i + 2}{chr(34)}/>" for i in range(1, n + 1))}</p:sldIdLst><p:sldSz cx="{EMU[0]}" cy="{EMU[1]}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>', "ppt/_rels/presentation.xml.rels": rels([("slideMaster", "slideMasters/slideMaster1.xml"), ("notesMaster", "notesMasters/notesMaster1.xml"), *(("slide", f"slides/slide{i}.xml") for i in range(1, n + 1)), ("theme", "theme/theme1.xml")])}
    return pack(F, {**T, "ppt/presentation.xml": "presentationml.presentation.main", "ppt/slideMasters/slideMaster1.xml": "presentationml.slideMaster", "ppt/slideLayouts/slideLayout1.xml": "presentationml.slideLayout", "ppt/notesMasters/notesMaster1.xml": "presentationml.notesMaster", "ppt/theme/theme1.xml": "theme", "ppt/theme/theme2.xml": "theme"}, "ppt/presentation.xml", "pptx", title)
def pptx_read(b):
    """[{"n", "boxes": [{"kind", "x", "y", "w", "h", "text": [(words, size, color, font)], "crop"}], "bg", "note", "hidden"}] in slide units (1 = the whole width or height)"""
    Z = unzip(b, 400_000_000); g = lambda n: Z.get(n, b"").decode("utf-8", "replace"); m = re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"', g("ppt/presentation.xml")); SW, SH = (int(m[1]), int(m[2])) if m else EMU; rel = {i: t for i, t in re.findall(r'<Relationship [^>]*?Id="([^"]+)"[^>]*?Target="([^"]+)"', g("ppt/_rels/presentation.xml.rels"))} | {i: t for t, i in re.findall(r'<Relationship [^>]*?Target="([^"]+)"[^>]*?Id="([^"]+)"', g("ppt/_rels/presentation.xml.rels"))}; out = []
    for i, r in enumerate(re.findall(r'<p:sldId [^>]*r:id="([^"]+)"', g("ppt/presentation.xml")), 1):
        f = "ppt/" + rel.get(r, "").lstrip("/").removeprefix("ppt/"); x = g(f); nt = re.search(r'Target="\.\./(notesSlides/[^"]+)"', g(f.replace("slides/", "slides/_rels/") + ".rels")); hue = lambda s: (c := re.search(r'<a:srgbClr val="([0-9A-Fa-f]{6})"', s)) and "#" + c[1].upper(); B = []; bg = re.search(r"(?s)<p:bg>(.*?)</p:bg>", x)
        for kind, s in re.findall(r"(?s)<p:(sp|pic|graphicFrame)>(.*?)</p:\1>", x):
            o, e, c = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"', s), re.search(r'<a:ext cx="(\d+)" cy="(\d+)"', s), re.search(r"<a:srcRect([^>]*)/>", s); T = []
            for p in re.findall(r"(?s)<a:p>(.*?)</a:p>", s):
                t = "".join(U(q) for q in re.findall(r"<a:t>([^<]*)</a:t>", p)); z = re.search(r'<a:rPr[^>]* sz="(\d+)"', p); ft = re.search(r'<a:latin typeface="([^"]+)"', p)
                if t: T.append((t, int(z[1]) / 100 if z else 18, hue((re.search(r"(?s)<a:rPr.*?</a:rPr>", p) or [""])[0]), ft and ft[1]))
            B.append({"kind": kind, "name": U((re.search(r'<p:cNvPr [^>]*name="([^"]*)"', s) or ["", ""])[1]), "x": int(o[1]) / SW if o else None, "y": int(o[2]) / SH if o else None, "w": int(e[1]) / SW if e else None, "h": int(e[2]) / SH if e else None, "text": T, "crop": max([int(v) / 1e5 for v in re.findall(r'[lrtb]="(-?\d+)"', c[1])] or [0]) if c else 0, "chart": "drawingml/2006/chart" in s or "chart" in s.lower() and kind != "sp"})
        out.append({"n": i, "boxes": B, "bg": bg and hue(bg[1]), "note": "\n".join(q for q in ("".join(U(q) for q in re.findall(r"<a:t>([^<]*)</a:t>", p)) for p in re.findall(r"(?s)<a:p>(.*?)</a:p>", g("ppt/" + nt[1]) if nt else "")) if q), "hidden": bool(re.search(r'<p:sld [^>]*show="0"', x)), "points": (SW / 12700, SH / 12700)})
    return out


def split(text):
    """a text into its parts: a heading, a numbered clause or a line like "Price: $1,500." starts one -> (title, sections)"""
    title, S = "", []; add = lambda h, t="": S.append({"id": re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")[:40] or f"part-{len(S) + 1}", "head": h, "text": t})
    for l in text.split("\n"):
        l = l.rstrip(); m = re.match(r"(#+)\s+(.+)", l); k = re.match(r"(\d+[.)]\s+[A-Z][^.:]{2,60})[.:]?\s*$|(\d+[.)]\s+[A-Z][^.:]{2,40})[.:]\s+(\S.*)|([A-Z][\w &/'-]{1,34}):(?:\s+(\S.*))?$", l)
        if m and not title and not S and len(m[1]) == 1: title = m[2].strip(); continue
        if m: add(m[2].strip())
        elif k and not l.lower().startswith(("http", "re:", "from:", "to:")): add((k[1] or k[2] or k[4]).strip(), k[3] or k[5] or "")
        elif l.strip():
            if not S: add("")
            S[-1]["text"] += ("\n" if S[-1]["text"] else "") + l.strip()
    seen = {}
    for s in S: n = seen[s["id"]] = seen.get(s["id"], 0) + 1; s["id"] += f"-{n}" if n > 1 else ""
    return title, S
def table(text):
    d = max(",;\t|", key=text[:3000].count); return [r for r in csv.reader(io.StringIO(text.lstrip("\ufeff")), delimiter=d) if any(c.strip() for c in r)]
