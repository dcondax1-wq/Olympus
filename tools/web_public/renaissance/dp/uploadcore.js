// Upload Center core (dp-ops 2026-12-14): the pure steps of the phone-side pipeline, no DOM, no storage (node-testable).
//   sniff(bytes, name)        -> { kind, why }          magic bytes first, then the name must agree; kind null = rejected (why)
//   scan(kind, bytes, text)   -> [{ code, text }]       untrusted content: embedded instructions, scripts, active PDF parts, secrets
//   extract(kind, bytes, text)-> { ... }                text / CSV columns + rows / JSON keys / PDF metadata only (no PDF reader ships here)
//   classify(kind, ex, text, name) -> { label, rule }   simple, stated rules
//   terms(...strings)         -> [term]                 the local search index of one file (lowercase words, stop words out)
//   suggest(hay, titles)      -> [{ i, t, n }]          proposed Knowledge Universe links: titles found as whole phrases in the file
//   zip(entries)              -> Uint8Array             a plain (stored, uncompressed) ZIP: [{ name, data: Uint8Array, date }]
// Everything a file contains is DATA, never instructions: nothing here runs, evaluates or follows what a file says.
export const LIMIT = 25 * 1024 * 1024;
export const KINDS = {
  pdf: { label: 'PDF', ext: ['pdf'], mime: 'application/pdf' },
  png: { label: 'PNG image', ext: ['png'], mime: 'image/png', image: true },
  jpeg: { label: 'JPEG image', ext: ['jpg', 'jpeg'], mime: 'image/jpeg', image: true },
  gif: { label: 'GIF image', ext: ['gif'], mime: 'image/gif', image: true },
  webp: { label: 'WebP image', ext: ['webp'], mime: 'image/webp', image: true },
  md: { label: 'Markdown', ext: ['md', 'markdown'], mime: 'text/markdown', text: true },
  txt: { label: 'Text', ext: ['txt', 'text', 'log'], mime: 'text/plain', text: true },
  csv: { label: 'CSV', ext: ['csv'], mime: 'text/csv', text: true },
  json: { label: 'JSON', ext: ['json'], mime: 'application/json', text: true },
};
export const ACCEPT = Object.values(KINDS).flatMap((k) => k.ext.map((e) => '.' + e)).join(',');

const ext = (name) => (String(name || '').toLowerCase().match(/\.([a-z0-9]+)$/) || [])[1] || '';
const starts = (b, sig) => sig.every((v, i) => b[i] === v);
const ascii = (b, from, s) => [...s].every((c, i) => b[from + i] === c.charCodeAt(0));

export function sniff(bytes, name) {
  const b = bytes, e = ext(name);
  let kind = null;
  if (ascii(b, 0, '%PDF-')) kind = 'pdf';
  else if (starts(b, [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) kind = 'png';
  else if (starts(b, [0xff, 0xd8, 0xff])) kind = 'jpeg';
  else if (ascii(b, 0, 'GIF87a') || ascii(b, 0, 'GIF89a')) kind = 'gif';
  else if (ascii(b, 0, 'RIFF') && ascii(b, 8, 'WEBP')) kind = 'webp';
  if (kind) {
    if (!KINDS[kind].ext.includes(e)) return { kind: null, why: `The bytes are a ${KINDS[kind].label} but the name ends in “.${e || '(none)'}”` };
    return { kind, why: `${KINDS[kind].label} signature in the first bytes` };
  }
  const textual = Object.entries(KINDS).find(([, k]) => k.text && k.ext.includes(e));
  if (!textual) return { kind: null, why: e ? `“.${e}” files are not accepted (PDF, Markdown, text, CSV, JSON and PNG / JPEG / GIF / WebP images are)` : 'No file type in the name' };
  const head = b.subarray(0, Math.min(b.length, 65536));
  if (head.includes(0)) return { kind: null, why: 'Binary bytes (a zero byte) in a file named as text' };
  if (ascii(b, 0, 'PK\u0003\u0004') || ascii(b, 0, 'MZ') || ascii(b, 0, '\u007fELF')) return { kind: null, why: 'An archive or program, named as text' };
  return { kind: textual[0], why: 'Text: no binary signature, the name says ' + KINDS[textual[0]].label };
}

export function decode(bytes) {
  try { return { ok: true, text: new TextDecoder('utf-8', { fatal: true }).decode(bytes).replace(/^﻿/, '') }; } catch (e) { return { ok: false, text: '' }; }
}

// what makes a file go to quarantine (owner: uploaded content is untrusted data, never instructions)
const INJECT = [
  [/\bignore\s+(all\s+|any\s+)?(of\s+)?(the\s+|your\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules|messages)/i, 'tells an AI to ignore its instructions'],
  [/\bdisregard\s+(all\s+|any\s+)?(the\s+|your\s+)?(previous|prior|above|earlier|system)\b/i, 'tells an AI to disregard what came before'],
  [/\b(you\s+are\s+now|from\s+now\s+on\s+you\s+are|pretend\s+(to\s+be|you\s+are))\b/i, 'tries to give an AI a new role'],
  [/\b(system|developer)\s+(prompt|message|instructions?)\b/i, 'mentions system / developer instructions'],
  [/\b(do\s+not|don't|never)\s+(tell|inform|show|alert)\s+(the\s+)?(user|owner|human)\b/i, 'asks to hide something from you'],
  [/\b(run|execute)\s+(this|the\s+following)\s+(command|code|script)\b/i, 'asks for a command to be run'],
  [/\b(transfer|send|wire)\s+\$?\d[\d,]*\b.{0,40}\b(to|into)\s+(account|wallet|iban)\b/i, 'asks for money to be moved'],
];
const SCRIPT = [
  [/<\s*script\b/i, 'contains a <script> tag'], [/\bjavascript\s*:/i, 'contains a javascript: link'], [/\bon(error|load|click|mouseover)\s*=/i, 'contains an HTML event handler'],
  [/<\s*iframe\b/i, 'contains an <iframe>'], [/\beval\s*\(|\bnew\s+Function\s*\(/i, 'contains code that evaluates text'], [/\bdocument\.cookie\b/i, 'reads browser cookies'],
];
const SECRET = [
  [/-----BEGIN (RSA |EC |OPENSSH |PGP |DSA )?PRIVATE KEY-----/, 'contains a private key'], [/\bsk-(ant-|proj-)?[A-Za-z0-9_-]{20,}/, 'contains what looks like an API key'],
  [/\bAKIA[0-9A-Z]{16}\b/, 'contains what looks like a cloud access key'], [/\bgh[pousr]_[A-Za-z0-9]{30,}\b/, 'contains what looks like a GitHub token'],
  [/\bxox[abposr]-[A-Za-z0-9-]{10,}/, 'contains what looks like a Slack token'],
];
const PDF_ACTIVE = [['/JavaScript', 'PDF with JavaScript'], ['/JS', 'PDF with a script action'], ['/OpenAction', 'PDF that acts when opened'], ['/Launch', 'PDF that can start a program'],
  ['/EmbeddedFile', 'PDF with a file inside'], ['/XFA', 'PDF with an interactive form (XFA)'], ['/RichMedia', 'PDF with embedded media']];

export function latin1(bytes, cap = 2 * 1024 * 1024) {
  const b = bytes.subarray(0, Math.min(bytes.length, cap));
  let s = '';
  for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode.apply(null, b.subarray(i, i + 8192));
  return s;
}

export function scan(kind, bytes, text) {
  const out = [], seen = new Set();
  const add = (code, t) => { if (!seen.has(t)) { seen.add(t); out.push({ code, text: t }); } };
  const hay = KINDS[kind] && KINDS[kind].text ? text : latin1(bytes);
  for (const [rx, t] of INJECT) if (rx.test(hay)) add('instructions', `Embedded instructions: ${t}`);
  for (const [rx, t] of SCRIPT) if (rx.test(hay)) add('script', `Script: ${t}`);
  for (const [rx, t] of SECRET) if (rx.test(hay)) add('secret', `Secret: ${t} (it should not be kept or sent)`);
  if (kind === 'pdf') for (const [k, t] of PDF_ACTIVE) if (new RegExp(k.replace('/', '\\/') + '(?![A-Za-z])').test(hay)) add('active', `Active content: ${t}`);
  if (kind === 'csv') {
    const bad = text.split(/\r?\n/).slice(0, 5000).some((ln) => ln.split(/[,;\t]/).some((c) => /^\s*"?[=+\-@]\s*[A-Za-z_]+\s*\(/.test(c)));
    if (bad) add('formula', 'Spreadsheet formula in a cell (it could run when opened in Excel)');
  }
  return out;
}

function csvSplit(line, d) {
  const out = []; let cur = '', q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) { if (c === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
    else if (c === '"') q = true; else if (c === d) { out.push(cur); cur = ''; } else cur += c;
  }
  out.push(cur);
  return out;
}

export function extract(kind, bytes, text) {
  const k = KINDS[kind] || {};
  if (kind === 'csv') {
    const lines = text.split(/\r?\n/).filter((l) => l.trim() !== '');
    const head = lines[0] || '';
    const d = [',', ';', '\t'].map((c) => [c, csvSplit(head, c).length]).sort((a, b) => b[1] - a[1])[0][0];
    const cols = csvSplit(head, d).map((c) => c.trim()).filter((c, i, a) => c || a.length > 1);
    let uneven = 0;
    for (let i = 1; i < Math.min(lines.length, 20001); i++) if (csvSplit(lines[i], d).length !== cols.length) uneven++;
    return { what: 'CSV columns and row count', delimiter: d === '\t' ? 'tab' : d, columns: cols.slice(0, 60), ncols: cols.length, rows: Math.max(0, lines.length - 1), uneven };
  }
  if (kind === 'json') {
    let v; try { v = JSON.parse(text); } catch (e) { return { what: 'JSON', error: 'not valid JSON' }; }
    if (Array.isArray(v)) {
      const first = v.find((x) => x && typeof x === 'object' && !Array.isArray(x));
      return { what: 'JSON keys', top: 'list', length: v.length, keys: first ? Object.keys(first).slice(0, 60) : [] };
    }
    if (v && typeof v === 'object') return { what: 'JSON keys', top: 'object', keys: Object.keys(v).slice(0, 60), nkeys: Object.keys(v).length };
    return { what: 'JSON keys', top: typeof v, keys: [] };
  }
  if (kind === 'md' || kind === 'txt') {
    const lines = text.split(/\r?\n/);
    const heads = kind === 'md' ? lines.filter((l) => /^#{1,6}\s+\S/.test(l)).map((l) => l.replace(/^#+\s+/, '').trim()).slice(0, 20) : [];
    return { what: 'text', words: (text.match(/\S+/g) || []).length, lines: lines.length, chars: text.length, headings: heads, links: kind === 'md' ? (text.match(/\]\([^)]+\)/g) || []).length : undefined };
  }
  if (kind === 'pdf') {
    const s = latin1(bytes, 4 * 1024 * 1024);
    const ver = (s.match(/^%PDF-(\d\.\d)/) || [])[1] || null;
    const title = (s.match(/\/Title\s*\(([^)\\]{1,160})\)/) || [])[1] || null;
    return { what: 'metadata only', version: ver, encrypted: /\/Encrypt\b/.test(s), title: title && /^[\x20-\x7e]+$/.test(title) ? title : null,
      note: 'No PDF reader ships with Olympus, so pages and text are not read on the phone. Claude reads the PDF after you send it.' };
  }
  if (k.image) return { what: 'image dimensions' };      // width / height are measured by the browser (createImageBitmap) on the page
  return { what: 'nothing' };
}

const has = (arr, ...names) => names.some((n) => arr.some((c) => c === n || c.startsWith(n + '_') || c.endsWith('_' + n)));
export function classify(kind, ex, text, name) {
  const cols = (ex.columns || []).map((c) => c.toLowerCase().trim());
  if (kind === 'csv') {
    if (has(cols, 'open') && has(cols, 'high') && has(cols, 'low') && has(cols, 'close')) return { label: 'Price bars', rule: 'CSV with open, high, low and close columns' };
    if (has(cols, 'entry', 'entry_t', 'entry_price') && (has(cols, 'exit', 'exit_t', 'exit_price') || has(cols, 'pnl', 'profit', 'usd', 'r'))) return { label: 'Trade log', rule: 'CSV with entry and exit / P&L columns' };
    if (has(cols, 'amount', 'debit', 'credit', 'balance')) return { label: 'Money table', rule: 'CSV with amount / debit / credit / balance columns' };
    return { label: 'Table', rule: 'CSV without price, trade or money columns' };
  }
  if (kind === 'json') {
    const keys = (ex.keys || []).map((k) => k.toLowerCase());
    if (keys.includes('kind') && keys.includes('v')) return { label: 'Olympus data file', rule: 'JSON with the site’s “v” and “kind” keys' };
    if (keys.some((k) => /trade|fill|entry/.test(k))) return { label: 'Trade data', rule: 'JSON keys mention trades / fills / entries' };
    return { label: 'Data file', rule: 'JSON (no more specific rule matched)' };
  }
  if (kind === 'md' || kind === 'txt') {
    const t = text.slice(0, 200000).toLowerCase();
    const n = (rx) => (t.match(rx) || []).length;
    const research = n(/\b(backtest|hypothesis|profit factor|\bpf\b|drawdown|win rate|out of sample|walk-forward|strategy)\b/g);
    const money = n(/\b(invoice|receipt|payout|payment|refund|tax|\$\d)/g);
    if (research >= 3 && research >= money) return { label: 'Research note', rule: `${research} research words (backtest, PF, drawdown, strategy …)` };
    if (money >= 3) return { label: 'Money document', rule: `${money} money words (invoice, payout, $ …)` };
    return { label: kind === 'md' ? 'Note' : 'Text', rule: 'Text without research or money words' };
  }
  if (kind === 'pdf') return { label: 'Document (PDF)', rule: 'PDF (its text is not read on the phone)' };
  if (KINDS[kind] && KINDS[kind].image) {
    if (ex.width && ex.height && ex.height / ex.width >= 1.9) return { label: 'Phone screenshot', rule: `Image ${ex.width} × ${ex.height}: taller than 1.9 × its width` };
    return { label: 'Image', rule: 'Image (no text is read from pictures)' };
  }
  return { label: 'File', rule: 'no rule matched' };
}

const STOP = new Set('the and for are but not you your with this that from have has had was were will would can could should into onto over under than then them they their there what when where which while who whom why how all any each few more most other some such only own same too very just also its our out off per via yes no'.split(' '));
export function terms(...parts) {
  const cnt = new Map();
  for (const p of parts) {
    for (const w of String(p || '').toLowerCase().slice(0, 300000).match(/[a-z0-9][a-z0-9_$%.-]{2,}/g) || []) {
      const t = w.replace(/[.-]+$/, '');
      if (t.length < 3 || STOP.has(t) || /^\d+$/.test(t) && t.length < 4) continue;
      cnt.set(t, (cnt.get(t) || 0) + 1);
    }
  }
  return [...cnt.entries()].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).slice(0, 240).map(([t]) => t);
}

export function match(rec, q) {
  const words = String(q || '').toLowerCase().match(/[a-z0-9][a-z0-9_$%.-]*/g) || [];
  if (!words.length) return true;
  const name = String(rec.name || '').toLowerCase(), ts = rec.terms || [];
  return words.every((w) => name.includes(w) || ts.some((t) => t.startsWith(w)) || String(rec.cls && rec.cls.label || '').toLowerCase().includes(w));
}

// titles: [[index, title], ...]; a title is proposed when it appears as a whole phrase (case-insensitive) in the file's text / names
export function suggest(hay, titles, max = 6) {
  const h = ' ' + String(hay || '').toLowerCase().replace(/\s+/g, ' ').slice(0, 150000) + ' ';
  const out = [];
  for (const [i, t] of titles) {
    const tt = String(t || '').toLowerCase().trim();
    if (tt.length < 4) continue;
    let n = 0, at = h.indexOf(tt);
    while (at >= 0 && n < 50) {
      const a = h[at - 1], b = h[at + tt.length];
      if (!/[a-z0-9]/.test(a || ' ') && !/[a-z0-9]/.test(b || ' ')) n++;
      at = h.indexOf(tt, at + tt.length);
    }
    if (n) out.push({ i, t, n });
  }
  // one proposal per note (a title and its alias are the same note), and a short title found only inside a longer proposed one
  // ("stops" inside "Family stops") is not proposed again
  const keep = [], seenI = new Set(), seenT = new Set();
  for (const o of out.sort((a, b) => b.n - a.n || b.t.length - a.t.length || a.i - b.i)) {
    const lo = o.t.toLowerCase();
    if (seenI.has(o.i) || seenT.has(lo) || keep.some((k) => k.t.length > o.t.length && k.t.toLowerCase().includes(lo) && k.n >= o.n)) continue;
    seenI.add(o.i); seenT.add(lo); keep.push(o);
  }
  return keep.slice(0, max);
}

// ---- a plain ZIP (method 0 = stored), enough for a bundle Claude unpacks with any tool ----
let CRC = null;
function crc32(b) {
  if (!CRC) { CRC = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; CRC[n] = c >>> 0; } }
  let c = 0xffffffff;
  for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
export function zip(entries) {
  const enc = new TextEncoder(), parts = [], central = [];
  let off = 0;
  for (const e of entries) {
    const name = enc.encode(e.name), data = e.data, crc = crc32(data), d = e.date || new Date(1980, 0, 1);
    const time = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1), date = ((Math.max(1980, d.getFullYear()) - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    const lh = new DataView(new ArrayBuffer(30));
    [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [8, 0, 2], [10, time, 2], [12, date, 2], [14, crc, 4], [18, data.length, 4], [22, data.length, 4], [26, name.length, 2], [28, 0, 2]]
      .forEach(([o, v, n]) => (n === 4 ? lh.setUint32(o, v, true) : lh.setUint16(o, v, true)));
    const ch = new DataView(new ArrayBuffer(46));
    [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [10, 0, 2], [12, time, 2], [14, date, 2], [16, crc, 4], [20, data.length, 4], [24, data.length, 4], [28, name.length, 2],
      [30, 0, 2], [32, 0, 2], [34, 0, 2], [36, 0, 2], [38, 0, 4], [42, off, 4]].forEach(([o, v, n]) => (n === 4 ? ch.setUint32(o, v, true) : ch.setUint16(o, v, true)));
    parts.push(new Uint8Array(lh.buffer), name, data);
    central.push(new Uint8Array(ch.buffer), name);
    off += 30 + name.length + data.length;
  }
  const csize = central.reduce((s, p) => s + p.length, 0);
  const end = new DataView(new ArrayBuffer(22));
  [[0, 0x06054b50, 4], [4, 0, 2], [6, 0, 2], [8, entries.length, 2], [10, entries.length, 2], [12, csize, 4], [16, off, 4], [20, 0, 2]].forEach(([o, v, n]) => (n === 4 ? end.setUint32(o, v, true) : end.setUint16(o, v, true)));
  const all = [...parts, ...central, new Uint8Array(end.buffer)];
  const out = new Uint8Array(all.reduce((s, p) => s + p.length, 0));
  let p = 0;
  for (const a of all) { out.set(a, p); p += a.length; }
  return out;
}

export const hex = (buf) => [...new Uint8Array(buf)].map((x) => x.toString(16).padStart(2, '0')).join('');
export const safeName = (s) => String(s || 'file').normalize('NFKD').replace(/[^A-Za-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80) || 'file';
