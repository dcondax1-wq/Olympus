// Compact binary lexicon and built-in out-of-vocabulary English G2P runtime (PLX3 format).
// Lossless lookup for the complete US lexicon with low memory usage and optional WebAssembly acceleration.

const US_TAUS = new Set("AIOWYiuæɑəɛɪɹʊʌ");
const SUFFIX_RULES = [
  ["ness", "nəs"], ["less", "ləs"], ["ment", "mənt"], ["ly", "li"], ["ful", "fəl"],
  ["ship", "ʃɪp"], ["like", "lIk"], ["hood", "hʊd"], ["ward", "wəɹd"], ["wards", "wəɹdz"],
  ["wise", "wIz"], ["able", "əbəl"], ["ist", "ɪst"], ["ism", "ɪzəm"], ["est", "əst"],
  ["er", "əɹ"], ["ers", "əɹz"], ["ing", "ɪŋ"], ["ings", "ɪŋz"], ["ed", "d"],
];
const PREFIX_RULES = [
  ["un", "ʌn"], ["non", "nɑn"], ["re", "ɹi"], ["pre", "pɹi"], ["dis", "dɪs"],
  ["mis", "mɪs"], ["over", "ˌOvəɹ"], ["under", "ˌʌndəɹ"], ["out", "ˌWt"],
  ["sub", "sʌb"], ["anti", "ˌænti"], ["semi", "sˌɛmi"], ["super", "sˌupəɹ"],
  ["inter", "ˌɪntəɹ"], ["multi", "mˌʌlti"], ["post", "pˌOst"], ["auto", "ˌɔtO"],
];

function _s(st) {
  if (!st) return null;
  const c = st[st.length - 1];
  return "ptkfθ".includes(c) ? st + "s" : "szʃʒʧʤ".includes(c) ? st + "ᵻz" : st + "z";
}
function _ed(st) {
  if (!st) return null;
  const c = st[st.length - 1];
  if ("pkfθʃsʧ".includes(c)) return st + "t";
  if (c === "d") return st + "ᵻd";
  if (c !== "t") return st + "d";
  if (st.length < 2) return st + "ɪd";
  return US_TAUS.has(st[st.length - 2]) ? st.slice(0, -1) + "ɾᵻd" : st + "ᵻd";
}
function _ing(st) {
  if (!st) return null;
  return st.length > 1 && st[st.length - 1] === "t" && US_TAUS.has(st[st.length - 2]) ? st.slice(0, -1) + "ɾɪŋ" : st + "ɪŋ";
}

// Consonants and syllables, without stress, vowel quality or s/z voicing: what a noun and its verb share ("abuse").
const _shape = (st) => st.replace(/[ˈˌ]/g, "").replace(/[AIOQWYaiuæɑɒɔəɛɜɪʊʌᵊᵻ]/g, "V").replace(/z/g, "s");

const DEC = new TextDecoder();

function f16ToF32(h) {
  const s = (h & 0x8000) >> 15, e = (h >> 10) & 0x1f, f = h & 0x3ff;
  if (e === 0) return (s ? -1 : 1) * (f / 1024) * 6.103515625e-5;
  if (e === 31) return f ? NaN : (s ? -Infinity : Infinity);
  return (s ? -1 : 1) * (1 + f / 1024) * Math.pow(2, e - 15);
}
function erf(x) {
  const s = x < 0 ? -1 : 1;
  x = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * x);
  const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
  return s * y;
}
function gelu(x) { return 0.5 * x * (1 + erf(x * 0.7071067811865475)); }

function nnKey(w, loCap) {
  if (loCap && w.length >= 2) {
    const lo = w.toLowerCase(), cap = w[0].toUpperCase() + w.slice(1).toLowerCase();
    if (w === cap && w !== lo) return lo;
  }
  return w;
}

class TinyG2PV3 {
  constructor(dim, hidden, blocks, k, chars, phons, w, dilMode = 1, wasmBytes = null) {
    this.D = dim; this.H = hidden; this.blocks = blocks; this.k = k;
    this.phons = phons; this.w = w; this.dilMode = dilMode;
    this.c2i = new Map();
    for (let i = 0; i < chars.length; i++) this.c2i.set(chars[i], i + 3);
    this.cache = new Map();
    this._cap = 0;
    this._e = null; this._edw = null; this._h = null; this._dw = null;
    this._mid = new Float32Array(Math.max(hidden, 2 * dim));
    this._tmp = new Float32Array(dim);
    this._wasm = null;
    if (wasmBytes) {
      const inst = new WebAssembly.Instance(wasmBytes instanceof WebAssembly.Module ? wasmBytes : new WebAssembly.Module(wasmBytes), {});
      const ex = inst.exports;
      const flat = [w.emb, w.upDwW, w.upDwB, w.upPwW, w.upPwB];
      for (const b of w.blks) flat.push(b.dww, b.dwb, b.lng, b.lnb, b.pw1w, b.pw1b, b.pw2w, b.pw2b);
      flat.push(w.ng, w.nb, w.outW, w.outB);
      let nFloats = 0; for (const a of flat) nFloats += a.length;
      const wPtr = ex.plx3_alloc(nFloats * 4);
      const idsPtr = ex.plx3_alloc(128 * 4);
      const outPtr = ex.plx3_alloc(256 * 4);
      const f32 = new Float32Array(ex.memory.buffer, wPtr, nFloats);
      let off = 0; for (const a of flat) { f32.set(a, off); off += a.length; }
      ex.plx3_init(dim, hidden, blocks, k, chars.length, phons.length, dilMode, wPtr);
      this._wasm = { ex, idsPtr, outPtr };
    }
  }
  predict(word) {
    if (word.length < 2 || !/[aeiouy]/i.test(word)) return undefined;
    const hit = this.cache.get(word);
    if (hit !== undefined) return hit;
    const ids = [1];
    for (const ch of word) {
      const id = this.c2i.get(ch);
      if (id === undefined) return undefined;
      ids.push(id);
    }
    ids.push(2);
    const L = ids.length;
    if (this._wasm && L <= 128) {
      const { ex, idsPtr, outPtr } = this._wasm;
      const iBuf = new Int32Array(ex.memory.buffer, idsPtr, L);
      for (let i = 0; i < L; i++) iBuf[i] = ids[i];
      const nOut = ex.plx3_predict(idsPtr, L, outPtr);
      const oBuf = new Int32Array(ex.memory.buffer, outPtr, nOut);
      let out = ""; for (let i = 0; i < nOut; i++) out += this.phons[oBuf[i]];
      if (this.cache.size > 4096) this.cache.clear();
      this.cache.set(word, out);
      return out;
    }
    const D = this.D, H = this.H, D2 = 2 * D, T = 2 * L, w = this.w;
    if (L > this._cap) {
      this._cap = Math.max(L, 32);
      this._e = new Float32Array(this._cap * D);
      this._edw = new Float32Array(this._cap * D);
      this._h = new Float32Array(2 * this._cap * D);
      this._dw = new Float32Array(2 * this._cap * D);
    }
    const e = this._e, edw = this._edw, h = this._h, dwOut = this._dw, mid = this._mid, tmp = this._tmp;
    for (let t = 0; t < L; t++) e.set(w.emb.subarray(ids[t] * D, (ids[t] + 1) * D), t * D);
    const upDwW = w.upDwW, upDwB = w.upDwB, upPwW = w.upPwW, upPwB = w.upPwB;
    for (let t = 0; t < L; t++) {
      const off = t * D;
      for (let c = 0; c < D; c++) {
        let s = upDwB[c]; const w0 = c * 5;
        for (let j = 0; j < 5; j++) {
          const ti = t + j - 2;
          if (ti >= 0 && ti < L) s += e[ti * D + c] * upDwW[w0 + j];
        }
        edw[off + c] = s;
      }
    }
    for (let t = 0; t < L; t++) {
      const off = t * D;
      for (let oc = 0; oc < D2; oc++) {
        let s = upPwB[oc]; const r = oc * D;
        for (let ic = 0; ic < D; ic++) s += edw[off + ic] * upPwW[r + ic];
        h[(2 * t + (oc & 1)) * D + (oc >> 1)] = gelu(s);
      }
    }
    const k = this.k, kh = k >> 1;
    for (let bi = 0; bi < this.blocks; bi++) {
      const b = w.blks[bi];
      const dil = this.dilMode ? (1 << (bi % 3)) : ((bi & 1) ? 2 : 1);
      const dww = b.dww, dwb = b.dwb, lng = b.lng, lnb = b.lnb, pw1w = b.pw1w, pw1b = b.pw1b, pw2w = b.pw2w, pw2b = b.pw2b;
      for (let t = 0; t < T; t++) {
        const off = t * D;
        for (let c = 0; c < D; c++) {
          let s = dwb[c]; const w0 = c * k;
          for (let j = 0; j < k; j++) {
            const ti = t + (j - kh) * dil;
            if (ti >= 0 && ti < T) s += h[ti * D + c] * dww[w0 + j];
          }
          dwOut[off + c] = s;
        }
      }
      for (let t = 0; t < T; t++) {
        const off = t * D;
        let mu = 0; for (let c = 0; c < D; c++) mu += dwOut[off + c]; mu /= D;
        let va = 0; for (let c = 0; c < D; c++) { const d = dwOut[off + c] - mu; va += d * d; }
        const rs = 1 / Math.sqrt(va / D + 1e-5);
        for (let c = 0; c < D; c++) dwOut[off + c] = (dwOut[off + c] - mu) * rs * lng[c] + lnb[c];
        for (let o = 0; o < H; o++) {
          let s = pw1b[o]; const r = o * D;
          for (let c = 0; c < D; c++) s += dwOut[off + c] * pw1w[r + c];
          mid[o] = gelu(s);
        }
        for (let o = 0; o < D; o++) {
          let s = pw2b[o]; const r = o * H;
          for (let c = 0; c < H; c++) s += mid[c] * pw2w[r + c];
          h[off + o] += s;
        }
      }
    }
    const V = this.phons.length + 1, outW = w.outW, outB = w.outB, ng = w.ng, nb = w.nb;
    let prev = 0, out = "";
    for (let t = 0; t < T; t++) {
      const off = t * D;
      let mu = 0; for (let c = 0; c < D; c++) mu += h[off + c]; mu /= D;
      let va = 0; for (let c = 0; c < D; c++) { const d = h[off + c] - mu; va += d * d; }
      const rs = 1 / Math.sqrt(va / D + 1e-5);
      for (let c = 0; c < D; c++) tmp[c] = (h[off + c] - mu) * rs * ng[c] + nb[c];
      let bestI = 0, bestV = -1e30;
      for (let v = 0; v < V; v++) {
        let s = outB[v]; const r = v * D;
        for (let c = 0; c < D; c++) s += tmp[c] * outW[r + c];
        if (s > bestV) { bestV = s; bestI = v; }
      }
      if (bestI !== 0 && bestI !== prev) out += this.phons[bestI - 1];
      prev = bestI;
    }
    if (this.cache.size > 4096) this.cache.clear();
    this.cache.set(word, out);
    return out;
  }
}

export class Plx3Lex {
  constructor(lazy, jsons, nn, loCap) {
    this.z = lazy;
    this.j = jsons;
    this.nn = nn;
    this.loCap = loCap;
    this.bcache = new Map();
    this.rcache = new Map();
  }
  _decodeBlock(bi) {
    let blk = this.bcache.get(bi);
    if (blk !== undefined) return blk;
    const z = this.z, B = z.blockSz;
    const i0 = bi * B, i1 = Math.min(i0 + B, z.N), cnt = i1 - i0;
    const ks = new Array(cnt), moffs = new Int32Array(cnt), pidxs = new Int32Array(cnt);
    let kp = z.bkoff[bi], mp = z.bmoff[bi], pi = z.bpoff[bi], prevK = "";
    const ksufs = z.ksufs, plens = z.plens, modes = z.modes, mids = z.mids;
    for (let j = 0; j < cnt; j++) {
      const i = i0 + j;
      let ke = kp; while (ksufs[ke] !== 0) ke++;
      let suf = "", ascii = true;
      for (let q = kp; q < ke; q++) if (ksufs[q] >= 128) { ascii = false; break; }
      if (ascii) { for (let q = kp; q < ke; q++) suf += String.fromCharCode(ksufs[q]); }
      else suf = DEC.decode(ksufs.subarray(kp, ke));
      kp = ke + 1;
      const pl = plens[i];
      const k = pl ? prevK.slice(0, pl) + suf : suf;
      ks[j] = k; prevK = k;

      const md = modes[i];
      moffs[j] = mp;
      if (md === 255) { pidxs[j] = -1; mp += 2; }
      else if (md === 254) { pidxs[j] = -1; while (mids[mp++] !== 0) {} }
      else { pidxs[j] = pi++; mp += md; }
    }
    blk = { ks, moffs, pidxs, i0 };
    if (this.bcache.size > 512) this.bcache.clear();
    this.bcache.set(bi, blk);
    return blk;
  }
  rawExact(w) {
    const z = this.z, HL = z.headLo, HK = z.headK;
    const wl = w.toLowerCase();
    let lo = 0, hi = HL.length - 1, bi = -1;
    while (lo <= hi) {
      const m = (lo + hi) >> 1;
      const xl = HL[m];
      if (xl < wl || (xl === wl && HK[m] <= w)) { bi = m; lo = m + 1; }
      else hi = m - 1;
    }
    if (bi < 0) return undefined;
    const blk = this._decodeBlock(bi);
    const ks = blk.ks;
    for (let j = 0; j < ks.length; j++) {
      if (ks[j] !== w) continue;
      const i = blk.i0 + j, md = z.modes[i], mp = blk.moffs[j], mids = z.mids, alpha = z.alpha;
      if (md === 255) {
        const jidx = mids[mp] | (mids[mp + 1] << 8);
        let obj = this.j[jidx];
        if (typeof obj === "string") obj = this.j[jidx] = JSON.parse(obj);
        return obj;
      }
      if (md === 254) {
        let s = "", q = mp;
        while (true) { const b = mids[q++]; if (b === 0) break; s += alpha[b - 1]; }
        return s;
      }
      const pi = blk.pidxs[j], pre = z.pres[pi], del = z.dels[pi];
      let mid = "";
      for (let q = 0; q < md; q++) mid += alpha[mids[mp + q] - 1];
      const pr = this.nn.predict(nnKey(w, this.loCap));
      return pr.slice(0, pre) + mid + pr.slice(pre + del);
    }
    return undefined;
  }
  plain(w) {
    const v = this.rawExact(w);
    return typeof v === "string" ? v : undefined;
  }
  morph(w) {
    const n = w.length;
    if (n >= 3 && w.endsWith("s")) {
      if (!w.endsWith("ss")) { const b = this.plain(w.slice(0, -1)); if (b) return _s(b); }
      if (w.endsWith("'s") || (n > 4 && w.endsWith("es") && !w.endsWith("ies"))) { const b = this.plain(w.slice(0, -2)); if (b) return _s(b); }
      if (n > 4 && w.endsWith("ies")) { const b = this.plain(w.slice(0, -3) + "y"); if (b) return _s(b); }
    }
    if (n >= 4 && w.endsWith("d")) {
      if (!w.endsWith("dd")) { const b = this.plain(w.slice(0, -1)); if (b) return _ed(b); }
      if (n > 4 && w.endsWith("ed") && !w.endsWith("eed")) { const b = this.plain(w.slice(0, -2)); if (b) return _ed(b); }
      if (n > 5 && w.endsWith("ied")) { const b = this.plain(w.slice(0, -3) + "y"); if (b) return _ed(b); }
    }
    if (n >= 5 && w.endsWith("ing")) {
      if (n > 5) { const b = this.plain(w.slice(0, -3)); if (b) return _ing(b); }
      const b2 = this.plain(w.slice(0, -3) + "e"); if (b2) return _ing(b2);
      if (n > 6 && w[n - 4] === w[n - 5]) { const b3 = this.plain(w.slice(0, -4)); if (b3) return _ing(b3); }
    }
    for (let i = 0; i < SUFFIX_RULES.length; i++) {
      const [suf, psuf] = SUFFIX_RULES[i];
      if (n > suf.length + 2 && w.endsWith(suf)) {
        const bk = w.slice(0, -suf.length);
        const b = this.plain(bk); if (b) return b + psuf;
        if (bk.endsWith("i") && (suf === "ness" || suf === "ly" || suf === "less" || suf === "ful" || suf === "ment" || suf === "est" || suf === "er")) {
          const b2 = this.plain(bk.slice(0, -1) + "y"); if (b2) return b2 + psuf;
        }
      }
    }
    for (let i = 0; i < PREFIX_RULES.length; i++) {
      const [pre, ppre] = PREFIX_RULES[i];
      if (n > pre.length + 2 && w.startsWith(pre)) {
        const b = this.plain(w.slice(pre.length)); if (b) return ppre + b;
      }
    }
    return undefined;
  }
  raw(w) {
    const v = this.rawExact(w);
    if (v !== undefined) return v;
    const m = this.morph(w);
    if (m !== undefined) return m;
    return this.nn.predict(nnKey(w, this.loCap));
  }
  get(w) {
    const hit = this.rcache.get(w);
    if (hit !== undefined) return hit;
    let v = this.rawExact(w);
    if (v !== undefined) { this.rcache.set(w, v); return v; }
    let twin = null;
    if (w.length >= 2) {
      const lo = w.toLowerCase(), cap = w[0].toUpperCase() + w.slice(1).toLowerCase();
      if (w === cap && w !== lo) twin = lo;
      else if (w === lo && w !== cap) twin = cap;
      if (twin !== null) {
        v = this.rawExact(twin);
        if (v !== undefined) { this.rcache.set(w, v); return v; }
      }
    }
    if (twin !== null && w[0] !== w[0].toLowerCase()) {
      v = this.morph(twin);
      if (v === undefined) v = this.morph(w);
    } else {
      v = this.morph(w);
      if (v === undefined && twin !== null) v = this.morph(twin);
    }
    if (v === undefined) v = this.nn.predict(nnKey(w, this.loCap));
    // The file stores only the words the network gets wrong, so a possessive can't tell whether it is in the lexicon:
    // where the network's reading isn't the same sounds as its base word + s ("that's", "dog's"), the base word wins.
    if (v !== undefined && w.length > 3 && w.endsWith("'s")) {
      const b = this.get(w.slice(0, -2));
      const own = !b ? v : typeof b === "string" ? _s(b) : Object.fromEntries(Object.entries(b).map(([k, x]) => [k, x && _s(x)]));
      if (_shape(v) !== _shape(typeof own === "string" ? own : own.DEFAULT)) v = own;
    }
    if (v !== undefined) {
      if (this.rcache.size > 4096) this.rcache.clear();
      this.rcache.set(w, v);
    }
    return v;
  }
  has(w) {
    if (this.rawExact(w) !== undefined) return true;
    if (w.length > 1 && w === w.toUpperCase() && w !== w.toLowerCase()) return false;
    if (!/[aeiouy]/i.test(w)) return false;
    return w.length >= 2 && /^[A-Za-z'][A-Za-z']*$/.test(w);
  }
}

export function parsePlx3(bytes, opts = {}) {
  const u8 = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  if (u8[0] !== 80 || u8[1] !== 76 || u8[2] !== 88 || u8[3] !== 51) throw new Error("not a PLX3 lexicon");
  const flags = dv.getUint32(4, true);
  const ver = (flags >> 8) & 0xff;
  if (ver !== 3) throw new Error(`unsupported PLX3 version ${ver}`);
  const loCap = !!(flags & 2), dilMode = (flags >> 2) & 1, blockSz = ((flags >> 16) & 0xff) || 64;
  const dim = dv.getUint32(8, true), hidden = dv.getUint32(12, true), blocks = dv.getUint32(16, true), k = dv.getUint32(20, true);
  const nChars = dv.getUint32(24, true), nPhons = dv.getUint32(28, true), N = dv.getUint32(32, true);
  const cLen = dv.getUint32(36, true), pLen = dv.getUint32(40, true), aLen = dv.getUint32(44, true);
  const qLen = dv.getUint32(48, true), f16BlobLen = dv.getUint32(52, true);
  const kLen = dv.getUint32(56, true), nPatch = dv.getUint32(60, true), midLen = dv.getUint32(64, true), jLen = dv.getUint32(68, true);
  const nF16 = dv.getUint32(72, true);
  let off = 76;
  const chars = [...DEC.decode(u8.subarray(off, off + cLen))]; off += cLen;
  const phons = [...DEC.decode(u8.subarray(off, off + pLen))]; off += pLen;
  const alpha = [...DEC.decode(u8.subarray(off, off + aLen))]; off += aLen;

  const qCodes = u8.subarray(off, off + qLen); off += qLen;
  const f16Lo = u8.subarray(off, off + nF16);
  const f16Hi = u8.subarray(off + nF16, off + f16BlobLen);
  off += f16BlobLen;
  const f16Vals = new Float32Array(nF16);
  for (let i = 0; i < nF16; i++) f16Vals[i] = f16ToF32(f16Lo[i] | (f16Hi[i] << 8));

  let qp = 0, fp = 0;
  const readF16 = (n) => { const s = f16Vals.subarray(fp, fp + n); fp += n; return s; };
  const readQ = (R, C) => {
    const sc = readF16(R), out = new Float32Array(R * C);
    for (let r = 0; r < R; r++) {
      const s = sc[r], base = r * C;
      for (let c = 0; c < C; c++) out[base + c] = ((qCodes[qp++] << 24) >> 24) * s;
    }
    return out;
  };
  const D = dim, H = hidden, V = nPhons + 1;
  const w = {
    emb: readQ(nChars + 3, D),
    upDwW: readQ(D, 5), upDwB: readF16(D),
    upPwW: readQ(2 * D, D), upPwB: readF16(2 * D),
    blks: [],
  };
  for (let i = 0; i < blocks; i++) {
    w.blks.push({
      dww: readQ(D, k), dwb: readF16(D),
      lng: readF16(D), lnb: readF16(D),
      pw1w: readQ(H, D), pw1b: readF16(H),
      pw2w: readQ(D, H), pw2b: readF16(D),
    });
  }
  w.ng = readF16(D); w.nb = readF16(D);
  w.outW = readQ(V, D); w.outB = readF16(V);

  const plens = u8.subarray(off, off + N); off += N;
  const ksufs = u8.subarray(off, off + kLen); off += kLen;
  const modes = u8.subarray(off, off + N); off += N;
  const pres = u8.subarray(off, off + nPatch); off += nPatch;
  const dels = u8.subarray(off, off + nPatch); off += nPatch;
  const mids = u8.subarray(off, off + midLen); off += midLen;
  const jsons = jLen ? DEC.decode(u8.subarray(off, off + jLen)).split("\n") : [];

  const nBlk = Math.ceil(N / blockSz);
  const bkoff = new Uint32Array(nBlk), bmoff = new Uint32Array(nBlk), bpoff = new Uint32Array(nBlk);
  const headK = new Array(nBlk), headLo = new Array(nBlk);
  let kp = 0, mp = 0, pi = 0;
  for (let i = 0; i < N; i++) {
    if ((i % blockSz) === 0) {
      const bi = (i / blockSz) | 0;
      bkoff[bi] = kp; bmoff[bi] = mp; bpoff[bi] = pi;
      let ke = kp; while (ksufs[ke] !== 0) ke++;
      let kstr = "", ascii = true;
      for (let q = kp; q < ke; q++) if (ksufs[q] >= 128) { ascii = false; break; }
      if (ascii) { for (let q = kp; q < ke; q++) kstr += String.fromCharCode(ksufs[q]); }
      else kstr = DEC.decode(ksufs.subarray(kp, ke));
      headK[bi] = kstr; headLo[bi] = kstr.toLowerCase();
      kp = ke + 1;
    } else {
      while (ksufs[kp++] !== 0) {}
    }
    const md = modes[i];
    if (md === 255) mp += 2;
    else if (md === 254) { while (mids[mp++] !== 0) {} }
    else { pi++; mp += md; }
  }
  return new Plx3Lex(
    { N, blockSz, alpha, plens, ksufs, modes, pres, dels, mids, bkoff, bmoff, bpoff, headK, headLo },
    jsons,
    new TinyG2PV3(D, H, blocks, k, chars, phons, w, dilMode, opts.wasmBytes || null),
    loCap,
  );
}
