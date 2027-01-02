/* The maker's zip writer (2027-01-02): Word, PowerPoint and Excel files are zips with XML inside. Stored, not compressed: small files, no dependency, and the
 * same bytes every time. Runs in node and in a page without a network. Exam: tests/test_n0102_appmake_files.mjs. */
const TABLE = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
export function crc32(b) { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = TABLE[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }

const ENC = new TextEncoder();
export const bytes = (d) => (d instanceof Uint8Array ? d : d instanceof ArrayBuffer ? new Uint8Array(d) : ENC.encode(d == null ? '' : String(d)));
const TIME = 0, DATE = ((2027 - 1980) << 9) | (1 << 5) | 1;                       // 2027-01-01 00:00: a fixed, valid DOS date, so the same thing gives the same file
const safe = (n, i) => String(n == null ? '' : n).replace(/\\/g, '/').replace(/[\u0000-\u001f]/g, '').replace(/^\/+/, '').split('/').filter((p) => p !== '..' && p !== '.').join('/') || 'file-' + (i + 1);

export function zip(entries) {
  const list = (Array.isArray(entries) ? entries : []).filter((e) => e && typeof e === 'object').map((e, i) => { const data = bytes(e.data); return { name: ENC.encode(safe(e.name, i)), data, crc: crc32(data) }; });
  const size = list.reduce((n, e) => n + 30 + 46 + 2 * e.name.length + e.data.length, 22), out = new Uint8Array(size), v = new DataView(out.buffer); let p = 0;
  const w2 = (x) => { v.setUint16(p, x, true); p += 2; }, w4 = (x) => { v.setUint32(p, x >>> 0, true); p += 4; }, put = (b) => { out.set(b, p); p += b.length; };
  const both = (e) => { w2(20); w2(0x0800); w2(0); w2(TIME); w2(DATE); w4(e.crc); w4(e.data.length); w4(e.data.length); w2(e.name.length); w2(0); };      // version 2.0, UTF-8 names, stored
  for (const e of list) { e.at = p; w4(0x04034b50); both(e); put(e.name); put(e.data); }
  const dir = p;
  for (const e of list) { w4(0x02014b50); w2(20); both(e); w2(0); w2(0); w2(0); w4(0); w4(e.at); put(e.name); }
  const len = p - dir; w4(0x06054b50); w2(0); w2(0); w2(list.length); w2(list.length); w4(len); w4(dir); w2(0);
  return out;
}
