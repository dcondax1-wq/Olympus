// Pictures and letters of a made thing. In html and css they are only names (pic:roofer-1, letter:archivo); here they become data: addresses, once from the site, then from this device, so a thing stands without signal.
//   dress(text, thing, get) -> { text, missing }      body(thing) -> what the closed frame gets      file(thing) -> one complete HTML file, everything inside it
import { SHELF } from './shelf.js';
const HERE = new URL('./', import.meta.url).href, mem = new Map(), TYPE = { webp: 'image/webp', woff2: 'font/woff2', jpg: 'image/jpeg', png: 'image/png', svg: 'image/svg+xml' };
/** pic:NAME -> the file; '' = nothing of ours has that name */
export function where(kind, n) { if (kind === 'letter') return /^[a-z0-9-]+$/.test(n) ? `../site60/f/${n}.woff2` : ''; if (/^s60-[a-z0-9-]+$/.test(n)) return `../site60/img/${n.slice(4)}.webp`; return SHELF[n] ? SHELF[n].f : ''; }
async function load(rel) {
  if (mem.has(rel)) return mem.get(rel); const u = new URL(rel, HERE).href, C = globalThis.caches ? await caches.open('studio-1').catch(() => null) : null; let r = C && (await C.match(u).catch(() => null)); if (!r) { r = await fetch(u); if (!r.ok) throw new Error('missing'); if (C) C.put(u, r.clone()).catch(() => {}); }
  const b = await r.blob(), d = await new Promise((ok, no) => { const f = new FileReader(); f.onload = () => ok(String(f.result).replace(/^data:[^;,]*/, `data:${TYPE[rel.split('.').pop()] || b.type}`)); f.onerror = no; f.readAsDataURL(b); }); mem.set(rel, d); return d;
}
const NAME = /\b(pic|letter):([a-zA-Z0-9_-]+)/g, NONE = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 3 2'%3E%3C/svg%3E";
export async function dress(text, thing = {}, get = load) {
  const need = new Map(); let missing = 0; for (const m of String(text).matchAll(NAME)) need.set(m[0], [m[1], m[2]]);
  await Promise.all([...need].map(async ([k, [kind, n]]) => { const own = thing.pics && thing.pics[n]; if (own && /^data:image\/(?:webp|jpeg|png|gif);base64,[\w+/=]+$/.test(own)) { need.set(k, own); return; } const w = where(kind, n); try { need.set(k, w ? await get(w) : NONE); } catch (e) { missing++; need.set(k, kind === 'letter' ? 'data:,' : NONE); } }));
  return { text: String(text).replace(NAME, (m) => need.get(m) || m), missing };
}
const js = (x) => JSON.stringify(x).replace(/</g, '\\u003c');
/** the inside of the page. start = { sec } or { y }: where it opens (after a change he sees what changed) */
export const body = (t, start) => `<style>${t.css || ''}</style>${(t.sections || []).map((s) => s.html).join('\n')}<script>window.START=${js(start || null)}</script>${t.js ? `<script>${t.js}</script>` : ''}`;
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
/** the file he saves: it stands alone, asks nobody for anything, and no search engine lists it while it is a draft */
export async function file(t, get) {
  const h = t.head || {}, b = `${(t.sections || []).map((s) => s.html).join('\n')}${t.js ? `<script>${t.js}</script>` : ''}`, one = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; media-src data: blob:; form-action 'self' mailto:; base-uri 'none'"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex"><meta name="format-detection" content="telephone=no"><title>${esc(h.title || t.title)}</title>${h.description ? `<meta name="description" content="${esc(h.description)}"><meta property="og:title" content="${esc(h.title || t.title)}"><meta property="og:description" content="${esc(h.description)}">` : ''}${h.theme ? `<meta name="theme-color" content="${esc(h.theme)}">` : ''}${h.icon ? `<link rel="icon" href="${esc(h.icon)}">` : ''}${h.ld ? `<script type="application/ld+json">${js(h.ld)}</script>` : ''}${h.faq ? `<script type="application/ld+json">${js(h.faq)}</script>` : ''}<style>${String(t.css || '').replace(/<\/style/gi, '<\\/style')}</style></head><body>${b}</body></html>`;
  return dress(one, t, get);
}
