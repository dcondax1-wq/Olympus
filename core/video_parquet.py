"""Read a few rows of a huge Parquet file on the internet without downloading it, with nothing but Python. For the open library of YouTube transcripts (core/video_library.py).
A file is ~390 MB; its titles are ~3 MB and its words sit in ~49 pages of ~8 MB. We read the end of the file (the map), the small columns whole, and of the words only the page we need.
Knows just what those files use: one level, no lists, Snappy, plain or dictionary values."""
import struct, time, urllib.error, urllib.request

MAX = 120_000_000                                                        # no single piece may be bigger: a broken file cannot fill the memory


def get(url, a, b, tries=3):
    """bytes a..b of a file -> (bytes, whole size, the address it came from)"""
    if not 0 < b - a <= MAX: raise ValueError("that piece is too big")
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={a}-{b - 1}", "User-Agent": "olympus"}), timeout=60) as r:
                if r.status != 206: raise ValueError("the library did not send a piece")
                x = r.read(b - a + 1); size = int(r.headers["Content-Range"].split("/")[1])
                if len(x) != min(b, size) - a: raise OSError("the line broke")
                return x, size, r.url
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or n == tries - 1: raise
        except OSError:
            if n == tries - 1: raise
        time.sleep(2 * (n + 1))


def unsnap(s):
    """Snappy, unpacked"""
    n = sh = i = 0
    while True:
        b = s[i]; i += 1; n |= (b & 127) << sh; sh += 7
        if b < 128: break
    if n > MAX: raise ValueError("that page is too big")
    o = bytearray(); add = o.extend; E = len(s)
    while i < E:
        t = s[i]; i += 1; k = t & 3
        if k == 0:
            l = t >> 2
            if l > 59: q = l - 59; l = int.from_bytes(s[i:i + q], "little"); i += q
            add(s[i:i + l + 1]); i += l + 1; continue
        if k == 1: l = (t >> 2 & 7) + 4; d = t >> 5 << 8 | s[i]; i += 1
        elif k == 2: l = (t >> 2) + 1; d = s[i] | s[i + 1] << 8; i += 2
        else: l = (t >> 2) + 1; d = int.from_bytes(s[i:i + 4], "little"); i += 4
        p = len(o) - d
        if p < 0 or not d: raise ValueError("a broken page")
        if d >= l: add(o[p:p + l])
        else: add((bytes(o[p:]) * (l // d + 1))[:l])
    if len(o) != n: raise ValueError("a broken page")
    return bytes(o)


class Thrift:
    """the compact form the maps and page heads are written in -> {field number: value}"""
    def __init__(self, b, i=0): self.b, self.i = b, i
    def var(self):
        n = sh = 0
        while True:
            c = self.b[self.i]; self.i += 1; n |= (c & 127) << sh; sh += 7
            if c < 128: return n
    def zig(self): n = self.var(); return n >> 1 ^ -(n & 1)
    def val(self, t, item=False):
        if t in (1, 2):
            if item: self.i += 1; return self.b[self.i - 1] == 1
            return t == 1
        if t == 3: self.i += 1; return self.b[self.i - 1]
        if t in (4, 5, 6): return self.zig()
        if t == 7: self.i += 8; return None
        if t == 8: n = self.var(); self.i += n; return self.b[self.i - n:self.i]
        if t in (9, 10): h = self.b[self.i]; self.i += 1; n = self.var() if h >> 4 == 15 else h >> 4; return [self.val(h & 15, True) for _ in range(n)]
        if t == 12: return self.struct()
        raise ValueError("a part of the map I do not know")
    def struct(self):
        o, f = {}, 0
        while True:
            h = self.b[self.i]; self.i += 1
            if not h: return o
            f = f + (h >> 4) if h >> 4 else self.zig(); o[f] = self.val(h & 15)


def head(url):
    """the map of one file -> {"url", "rows", "cols": [{name: (first byte, length)} per row group], "n": [rows per group]}"""
    _, size, url = get(url, 0, 4); k = min(size, 65536); b, _, _ = get(url, size - k, size); L = struct.unpack("<I", b[-8:-4])[0] + 8
    if b[-4:] != b"PAR1": raise ValueError("not a library file")
    if L > k: b, _, _ = get(url, size - L, size)
    m = Thrift(b[-L:-8]).struct(); G = []; must = {e[4].decode() for e in m[2] if e.get(3) == 0 and 5 not in e}          # columns that can never be empty have no levels
    for g in m[4]: G.append({b".".join(c[3][3]).decode(): (min(x for x in (c[3].get(11), c[3][9]) if x), c[3][7], c[3][4], c[3][1], b".".join(c[3][3]).decode() in must) for c in g[1]})
    if any(c[2] != 1 or c[3] not in (2, 6) for g in G for c in g.values()): raise ValueError("packed in a way I do not know")
    return {"url": url, "rows": m[3], "cols": G, "n": [g[3] for g in m[4]]}


def _plain(b, i, n, kind=6):
    if kind == 2: return list(struct.unpack_from(f"<{n}q", b, i))       # whole numbers
    out = []
    for _ in range(n): l = int.from_bytes(b[i:i + 4], "little"); i += 4; out.append(b[i:i + l]); i += l
    return out


def _runs(b, i, E, w, n):
    """run lengths and bit packs -> n small numbers"""
    out, B, M = [], (w + 7) // 8, (1 << w) - 1
    while len(out) < n and i < E:
        h = sh = 0
        while True:
            c = b[i]; i += 1; h |= (c & 127) << sh; sh += 7
            if c < 128: break
        if h & 1: k = (h >> 1) * w; x = int.from_bytes(b[i:i + k], "little"); i += k; out += [x >> j & M for j in range(0, (h >> 1) * 8 * w, w)] if k < 64 else _pack(b[i - k:i], w)
        else: out += [int.from_bytes(b[i:i + B], "little")] * (h >> 1); i += B
    return out[:n]
def _pack(b, w): M = (1 << w) - 1; return [x >> j & M for a in range(0, len(b), w) for x in (int.from_bytes(b[a:a + w], "little"),) for j in range(0, 8 * w, w)]


def values(h, data, words, kind=6, must=False):
    """one page -> its texts (None where there is none)"""
    if h[1] == 3:                                                        # the newer kind of page: the levels stand in front, not packed
        d = h[8]; n, nulls, e, dl, rl = d[1], d[2], d[4], d[5], d[6]; lev = data[rl:rl + dl]; b = data[rl + dl:]; b = unsnap(b) if d.get(7, True) else b
        L = _runs(lev, 0, len(lev), 1, n) if dl else [1] * n; i = 0
    else: d = h[5]; n, e = d[1], d[2]; b = unsnap(data); l = -4 if must else int.from_bytes(b[:4], "little"); L = [1] * n if must else _runs(b, 4, 4 + l, 1, n); i = 4 + l
    k = sum(L); V = iter(_plain(b, i, k, kind) if e == 0 else [words[x] for x in (_runs(b, i + 1, len(b), b[i], k) if b[i] else [0] * k)]); return [next(V) if x else None for x in L]


def column(f, g, name):
    """a small column, whole"""
    a, n, _, kind, must = f["cols"][g][name]; b, _, _ = get(f["url"], a, a + n); i, words, out = 0, [], []
    while i < len(b):
        t = Thrift(b, i); h = t.struct(); i = t.i + h[3]; x = b[t.i:i]
        if h[1] == 2: words = _plain(unsnap(x), 0, h[7][1], kind)
        else: out += values(h, x, words, kind, must)
    return out if kind == 2 else [x.decode("utf-8", "replace") if x is not None else "" for x in out]


def cells(f, g, name, want):
    """a few rows of a big column: hop from page head to page head, fetch only the pages with a wanted row -> {row: text}"""
    a, n, _, kind, must = f["cols"][g][name]; end, row, words, dic, out, W = a + n, 0, None, None, {}, sorted(set(want))
    while W and a < end:
        for k in (4096, 1 << 18, 1 << 23):                               # a page's head holds its first and last text, and those can be long
            b, _, _ = get(f["url"], a, min(a + k, end)); t = Thrift(b)
            try: h = t.struct(); break
            except IndexError:
                if k == 1 << 23: raise ValueError("a broken page") from None
        s, e = a + t.i, a + t.i + h[3]; a = e
        if h[1] == 2: dic = (s, e, h[7][1]); continue
        d = h[8] if h[1] == 3 else h[5]; last = row + d[1]; mine = [w for w in W if w < last]
        if mine:
            if d[4 if h[1] == 3 else 2] and words is None and dic: words = _plain(unsnap(get(f["url"], dic[0], dic[1])[0]), 0, dic[2])
            V = values(h, get(f["url"], s, e)[0], words or [], kind, must); out.update({w: (V[w - row] or b"").decode("utf-8", "replace") for w in mine}); W = [w for w in W if w >= last]
        row = last
    return out
