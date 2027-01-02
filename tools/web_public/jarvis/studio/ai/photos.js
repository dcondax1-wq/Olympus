// REAL PHOTOS WITH THEIR CREDIT (STUDIOAI, 2027-01-02). The AI writes <img data-pic="asphalt shingles roof">; our own page (never the closed frame) asks Wikimedia Commons, keeps only free licences, takes one that fits,
// makes it small and puts it in as data:. Nobody is named to Commons: no cookie, no referrer, no key, only the words of the picture.
//   createPhotos({ fetch, now, storage, shrink, shelf }) -> { find(q, { used, wide }) -> { key, q, src, w, h, by, licence, licenceUrl, source, title } | null, load(title) -> the same from this device, drawn(look, seed) -> data: }
// Commons allows at most three requests at once and says with Retry-After when it wants a rest: then nothing is asked until that time, and the drawn picture stands. Thumbs exist only in fixed widths (500, 960, 1280).
// Licences taken: CC0, public domain, CC BY, CC BY-SA. The credit (who, licence, link) goes with the thing. Plain ES2020. Test: node tests/test_studio_ai.mjs
const API = 'https://commons.wikimedia.org/w/api.php', REST = 'jarvis.studio.photos', DB = 'jarvis-studio-pics', clean = (s, n = 120) => String(s == null ? '' : s).replace(/<(?:style|script)[\s\S]*?<\/(?:style|script)>/gi, '').replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&(?:quot|#34);/g, '"').replace(/&(?:#0?39|apos);/g, "'").replace(/&[a-z]+;|&#\d+;/gi, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** the licence of a file, when we may use it */
export function licence(meta) {
  const v = (k) => clean((meta && meta[k] && meta[k].value) || '', 200), short = v('LicenseShortName'), code = v('License').toLowerCase(), t = `${short} ${code} ${v('UsageTerms')}`.toLowerCase(), url = (/^https:\/\/[^\s"<>]+$/.exec(v('LicenseUrl').replace(/^\/\//, 'https://').replace(/^http:/, 'https:')) || [''])[0];
  if (/\bnc\b|\bnd\b|non-?commercial|no derivatives|fair use|copyrighted(?! free)|all rights/.test(t.replace(/cc-by-sa/g, ''))) return null; const restricted = v('Restrictions').toLowerCase(); if (/trademark|personality|insignia/.test(restricted)) return null;
  if (/\bcc0\b|cc-zero/.test(t)) return { name: 'CC0', url: url || 'https://creativecommons.org/publicdomain/zero/1.0/', free: true }; if (/public domain|\bpd\b|pd-|no restrictions/.test(t)) return { name: 'Public domain', url: url || '', free: true };
  const m = /cc[- ]by(-sa|[- ]sa)?[- ]?(\d\.\d)?/.exec(t); if (m) { const sa = !!m[1], n = m[2] || '4.0'; return { name: `CC BY${sa ? '-SA' : ''} ${n}`, url: /^https:\/\/creativecommons\.org\//.test(url) ? url : `https://creativecommons.org/licenses/by${sa ? '-sa' : ''}/${n}/`, free: false }; } return null;
}
const NOT = /\b(?:logo|icon|map|plan of|diagram|coat of arms|flag|stamp|painting|drawing|engraving|lithograph|illustration|sketch|scan|book|page \d|newspaper|advert\w*|poster|sign(?:age)?|screenshot|chart|graph|portrait|headshot|selfie|president|minister|senator|mugshot|soldiers?|army|war|grave|cemetery|corpse|surgery|wound|nude|protest|memorial|plaque|museum|18\d\d|19[0-7]\d|locomotive)\b/i, SMALL = new Set('a an the of in on at and with for to by from near his her their new old wide close view photo picture image two three man woman person people someone'.split(' '));
const stem = (w) => w.toLowerCase().replace(/(?:ing|ers?|ed|es|s)$/, ''), want = (q) => [...new Set(String(q).split(/[^\p{L}\p{N}]+/u).filter((w) => w.length > 2 && !SMALL.has(w.toLowerCase())).map(stem))];
/** the answer of the API -> usable candidates, the best first */
export function rank(j, q, { used = new Set(), wide = true } = {}) {
  const W = want(q), out = []; for (const p of Object.values((j && j.query && j.query.pages) || {})) {
    const i = (p.imageinfo || [])[0]; if (!i || !i.thumburl || used.has(p.title)) continue; const L = licence(i.extmetadata); if (!L) continue; const name = clean(p.title, 200).replace(/^File:/, '').replace(/\.\w+$/, '').replace(/[_-]+/g, ' '), M = i.extmetadata || {}, text = `${name} ${clean((M.ImageDescription || {}).value, 400)} ${clean((M.Categories || {}).value, 400).replace(/\|/g, ' ')}`;
    if (!/\.(?:jpe?g|webp|png)$/i.test(p.title) || /\.png$/i.test(p.title) && !/photo/i.test(text)) continue; if (NOT.test(name) && !want(name).some((w) => W.includes(w) && NOT.test(w))) continue; const w = i.width || 0, h = i.height || 1; if (Math.min(w, h) < 700) continue;
    const r = w / h, S = new Set(text.split(/[^\p{L}\p{N}]+/u).map(stem)), N = new Set(name.split(/[^\p{L}\p{N}]+/u).map(stem)), hits = W.filter((x) => S.has(x)).length, inName = W.filter((x) => N.has(x)).length; if (W.length && !hits) continue;
    const date = +(/\b(19|20)\d\d\b/.exec(clean((M.DateTimeOriginal || {}).value, 60)) || [0])[0]; let s = hits / (W.length || 1) * 5 + inName / (W.length || 1) * 4 - (p.index || 10) * 0.16; s += wide ? (r > 1.25 && r < 2 ? 1.2 : r < 0.9 ? -2 : 0) : (r < 1 ? 1 : 0); if (date && date < 1995) s -= 3; else if (date >= 2008) s += 0.6; if (/quality images|featured pictures|valued images/i.test(text)) s += 1.6; if (L.free) s += 0.3; if (w * h > 6e6) s += 0.3; if (NOT.test(text)) s -= 1;
    const by = clean((M.Artist || {}).value, 80).replace(/^(?:photo(?:graph)? by|user:)\s*/i, '') || clean((M.Credit || {}).value, 60) || 'Unknown author';
    out.push({ title: p.title, s, by, licence: L.name, licenceUrl: L.url, source: (/^https:\/\/[^\s"<>]+$/.test(i.descriptionurl || '') && i.descriptionurl) || `https://commons.wikimedia.org/wiki/${encodeURIComponent(p.title.replace(/ /g, '_'))}`, thumb: i.thumburl, w, h });
  }
  return out.sort((a, b) => b.s - a.s);
}
/** the same picture, another of the fixed widths */
export const sized = (u, px) => String(u).replace(/\/(\d+)px-([^/]+)$/, `/${px}px-$2`);

/* ------------------------------------------------------------------ small enough to stand inside a page */
async function onCanvas(blob, max, q) {
  const url = URL.createObjectURL(blob); try { const im = new Image(); im.src = url; await (im.decode ? im.decode() : new Promise((ok, no) => { im.onload = ok; im.onerror = no; })); const k = Math.min(1, max / Math.max(im.naturalWidth, im.naturalHeight)), c = document.createElement('canvas'); c.width = Math.round(im.naturalWidth * k); c.height = Math.round(im.naturalHeight * k); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
    let s = c.toDataURL('image/webp', q); if (!s.startsWith('data:image/webp')) s = c.toDataURL('image/jpeg', q); return { src: s, w: c.width, h: c.height }; } finally { URL.revokeObjectURL(url); }          // Safari cannot write webp, so jpeg there
}
async function plain(blob) { const a = new Uint8Array(await blob.arrayBuffer()); let s = ''; for (let i = 0; i < a.length; i += 8192) s += String.fromCharCode(...a.subarray(i, i + 8192)); return { src: `data:${/^image\/(?:jpeg|png|webp)$/.test(blob.type) ? blob.type : 'image/jpeg'};base64,${btoa(s)}`, w: 0, h: 0 }; }

/** pictures kept on this device (they are too big for localStorage), by the name of the file */
export function createDrawer(idb = (() => { try { return globalThis.indexedDB; } catch (e) { return null; } })()) {
  const mem = new Map(); let D = null; const open = () => D || (D = new Promise((ok) => { if (!idb) return ok(null); let r; try { r = idb.open(DB, 1); } catch (e) { return ok(null); } r.onupgradeneeded = () => { try { r.result.createObjectStore('p'); } catch (e) { /* there already */ } }; r.onsuccess = () => ok(r.result); r.onerror = () => ok(null); r.onblocked = () => ok(null); }));
  const run = async (mode, f) => { const d = await open(); if (!d) return null; return new Promise((ok) => { try { const t = d.transaction('p', mode), q = f(t.objectStore('p')); if (mode === 'readwrite') { t.oncomplete = () => ok(true); t.onerror = t.onabort = () => ok(null); } else { q.onsuccess = () => ok(q.result || null); q.onerror = () => ok(null); } } catch (e) { ok(null); } }); };
  return { get: async (k) => mem.get(k) || run('readonly', (s) => s.get(k)), put: async (k, v) => { mem.set(k, v); if (mem.size > 80) mem.delete(mem.keys().next().value); return run('readwrite', (s) => s.put(v, k)); } };
}

export function createPhotos(o = {}) {
  const go = o.fetch || ((...a) => globalThis.fetch(...a)), now = o.now || (() => Date.now()), ls = o.storage || (() => { try { return globalThis.localStorage; } catch (e) { return null; } })(), drawer = o.drawer || createDrawer(), shrink = o.shrink || (typeof document === 'undefined' ? plain : onCanvas), wait = o.sleep || sleep;
  let rest = 0, busy = 0; const line = [], found = new Map(); try { rest = +(ls && ls.getItem(REST)) || 0; } catch (e) { rest = 0; } if (rest > now() + 36e5) rest = 0;
  const slot = async () => { if (busy < 3) { busy++; return; } await new Promise((ok) => line.push(ok)); }, free = () => { const n = line.shift(); if (n) n(); else busy--; };          // never more than three at once
  async function ask(url, as, ms, signal) {
    await slot(); const c = new AbortController(), off = () => c.abort(); let t; try { if (signal) { if (signal.aborted) return null; signal.addEventListener('abort', off, { once: true }); } if (rest > now()) return null; t = setTimeout(off, ms); const r = await go(url, { signal: c.signal, credentials: 'omit', referrerPolicy: 'no-referrer' });
      if (r.status === 429 || r.status === 503) { const h = +(r.headers && r.headers.get('retry-after')) || 0; rest = now() + Math.min(36e5, Math.max(20, h || 60) * 1000); try { if (ls) ls.setItem(REST, String(rest)); } catch (e) { /* this visit only */ } return null; } return r.ok ? await r[as]() : null; } catch (e) { return null; } finally { clearTimeout(t); if (signal) signal.removeEventListener('abort', off); free(); }
  }
  const look = (q) => { const k = q.toLowerCase(); if (!found.has(k)) found.set(k, ask(`${API}?${new URLSearchParams({ action: 'query', generator: 'search', gsrnamespace: '6', gsrsearch: `${q} filetype:bitmap`, gsrlimit: '16', prop: 'imageinfo', iiprop: 'url|extmetadata|size', iiurlwidth: '960', iiextmetadatafilter: 'LicenseShortName|License|LicenseUrl|UsageTerms|Artist|Credit|ImageDescription|Categories|DateTimeOriginal|Restrictions', format: 'json', origin: '*' })}`, 'json', 9000, o.signal).then((j) => { if (!j) found.delete(k); return j; })); return found.get(k); };
  async function find(q0, { used = new Set(), wide = true, big = false, signal } = {}) {
    const q = String(q0 || '').replace(/[^\p{L}\p{N} '-]/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, 80); if (q.length < 3) return null; const w = q.split(' ').filter((x) => !SMALL.has(x.toLowerCase())), tries = [...new Set([q, w.slice(0, 3).join(' '), w.slice(0, 2).join(' '), w.slice(-2).join(' ')])].filter((x) => x.length > 2);
    for (const t of tries.slice(0, 3)) { if (rest > now() || (signal && signal.aborted)) break; const L = rank(await look(t), q, { used, wide }); for (const c of L.slice(0, 2)) { if (used.has(c.title)) continue; used.add(c.title); const b = await ask(sized(c.thumb, big && c.w > 1400 ? 1280 : 960), 'blob', 14000, signal) || (c.w > 960 ? null : await ask(c.thumb, 'blob', 14000, signal)); if (!b) { used.delete(c.title); continue; }
      let p = null; try { p = await shrink(b, big ? 1280 : 900, 0.72); } catch (e) { p = null; } if (!p || p.src.length > 9e5) continue; const pic = { title: c.title, q, src: p.src, w: p.w || c.w, h: p.h || c.h, by: c.by, licence: c.licence, licenceUrl: c.licenceUrl, source: c.source }; drawer.put(c.title, pic).catch(() => {}); return pic; } }
    return null;
  }
  return { find, load: (title) => drawer.get(title), keep: (p) => drawer.put(p.title, p), resting: () => Math.max(0, rest - now()), wait };
}

/* ------------------------------------------------------------------ no photo (no signal, nothing fits): a quiet drawn ground in the colours of the page, never a hole */
export function drawn(look, seed = 0, words = '') {
  const c = look.colours; let n = seed + 7; for (const ch of String(words)) n = (n * 31 + ch.charCodeAt(0)) >>> 0; const r = () => { n = (n * 1664525 + 1013904223) >>> 0; return n / 4294967296; }, L = [], f = (x) => x.toFixed(0), two = [c.brand, c.pop], how = (seed + String(words).length) % 5; r();
  if (how === 0) { const y0 = 300 + r() * 120; for (let i = 0; i < 5; i++) { const y = y0 + i * 62, a = 24 + r() * 60, b = 24 + r() * 60; L.push(`<path d="M0 ${f(y)}C${f(260 + r() * 120)} ${f(y - a)} ${f(620 + r() * 160)} ${f(y + b)} 1200 ${f(y - a / 2)}V800H0Z" fill="${two[i % 2]}" opacity="${(0.1 + i * 0.07).toFixed(2)}"/>`); } L.push(`<circle cx="${f(200 + r() * 800)}" cy="${f(150 + r() * 120)}" r="${f(60 + r() * 50)}" fill="${c.brand}" opacity=".22"/>`); }
  else if (how === 1) for (let y = 0; y < 4; y++) for (let x = 0; x < 6; x++) { const k = Math.floor(r() * 4), X = x * 200, Y = y * 200, o = (0.08 + r() * 0.34).toFixed(2); L.push(`<path d="M${X + (k % 2) * 200} ${Y + (k > 1 ? 200 : 0)}${k === 0 ? 'h200a200 200 0 0 1-200 200z' : k === 1 ? 'v200a200 200 0 0 1-200-200z' : k === 2 ? 'v-200a200 200 0 0 1 200 200z' : 'h-200a200 200 0 0 1 200-200z'}" fill="${two[(x + y) % 3 ? 0 : 1]}" opacity="${o}"/>`); }
  else if (how === 2) for (let i = -4; i < 13; i++) { const w = 30 + r() * 70; L.push(`<path d="M${f(i * 130)} 800L${f(i * 130 + 520)} 0h${f(w)}L${f(i * 130 + w)} 800z" fill="${two[i % 3 ? 0 : 1]}" opacity="${(0.07 + r() * 0.3).toFixed(2)}"/>`); }
  else if (how === 3) for (let i = 0; i < 9; i++) { const w = 90 + r() * 120, h = 180 + r() * 420, x = i * 140 - 30; L.push(`<path d="M${f(x)} 800V${f(800 - h)}l${f(w / 2)}-${f(w * 0.4)} ${f(w / 2)} ${f(w * 0.4)}V800z" fill="${two[i % 4 ? 0 : 1]}" opacity="${(0.1 + r() * 0.3).toFixed(2)}"/>`); }
  else for (let i = 8; i > 0; i--) L.push(`<circle cx="${f(820 + r() * 30)}" cy="${f(430 + r() * 20)}" r="${i * 92}" fill="${two[i % 2]}" opacity="${(0.06 + (9 - i) * 0.03).toFixed(2)}"/>`);
  return `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800" preserveAspectRatio="xMidYMid slice"><rect width="1200" height="800" fill="${c.panel}"/>${L.join('')}</svg>`)}`;
}
/** the credit line under the page: who, which licence, where it is from */
export const creditLine = (credits, esc) => (credits.length ? `<p class="note" data-credits>Photos: ${credits.map((c) => `<a href="${esc(c.source)}" rel="noopener">${esc(c.by)}</a> (${c.licenceUrl ? `<a href="${esc(c.licenceUrl)}" rel="noopener license">${esc(c.licence)}</a>` : esc(c.licence)})`).join(', ')}, Wikimedia Commons, resized.</p>` : '');
