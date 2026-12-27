// Shared by the change desk (index.html) and the client's preview (see.html): one client -> the site, drawn in a frame on this device. Sends nothing.
import * as S from './sitecore.js?v=1';
const here = (f) => new URL(f, import.meta.url), cache = {};
const get = (f) => (cache[f] = cache[f] || fetch(here(f)).then((r) => { if (!r.ok) throw new Error(f); return r.json(); }).catch((e) => { delete cache[f]; throw e; }));
export const PAGES = [['index.html', 'Home'], ['services.html', 'Services'], ['about.html', 'About'], ['contact.html', 'Contact']];
export const day = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export async function lookFor(it) { return S.lookOf(it, await get('looks/words.json')); }
export async function tplFor(it) { const L = await lookFor(it); return L && get(`looks/${L.look}-${L.trade}.json`); }
/** the client's file with its look written down, so every device and the computer draw the same site */
export async function fixLook(it) { const L = await lookFor(it); if (L && !(it.site && it.site.look)) it.site = { ...(it.site || {}), look: L.look, seed: L.seed }; return it; }
export async function site(it, media = {}, o = {}) { const words = await get('looks/words.json'), tpl = await tplFor(it); if (!tpl) return null; return S.build(it, tpl, words, { kit: '../f/kit/', photos: media.photos || [], logo: media.logo || '', today: day(), ...o }); }
/** all the words that stand on the site */
export function wordsOf(files) { return Object.entries(files).filter(([f]) => f.endsWith('.html')).map(([, h]) => new DOMParser().parseFromString(h, 'text/html')).map((d) => { d.querySelectorAll('script,style').forEach((x) => x.remove()); const w = d.createTreeWalker(d.body, 4), o = []; while (w.nextNode()) o.push(w.currentNode.data); return o.join('\n'); }).join('\n'); }
/** draw one page in a frame; links inside turn the page through go(file); mark = the part that changed */
export function draw(frame, files, page, go, mark) {
  frame.onload = () => {
    const d = frame.contentDocument; if (!d) return;
    d.addEventListener('click', (e) => { const a = e.target.closest('a[href]'); if (!a) return; const h = a.getAttribute('href'); if (h[0] === '#') return; e.preventDefault(); const f = h.split('#')[0]; if (files[f] && go) go(f); });
    if (mark) { const el = d.querySelector(`[data-f="${mark}"]`); if (el) { const s = d.createElement('style'); s.textContent = `[data-f="${mark}"]{outline:4px dashed var(--ink);outline-offset:6px}.hero [data-f="${mark}"],.tellnow[data-f="${mark}"]{outline-color:#fff;outline-offset:-6px}`; d.head.append(s); if (!el.closest('.hero')) { const b = el.getBoundingClientRect(), w = d.defaultView; w.scrollTo(0, Math.max(0, w.scrollY + b.top - Math.max(40, (w.innerHeight - b.height) / 2))); } } }
  };
  frame.srcdoc = (files[page] || files['index.html']).replace(/<link rel="icon"[^>]*>/, '').replace('scroll-behavior:smooth', '');
}
export const PLACE = { headline: 'index.html', notice: 'index.html', services: 'services.html', hours: 'contact.html', phone: 'contact.html', address: 'contact.html', form: 'contact.html', about: 'about.html', areas: 'about.html', 'photo:first': 'index.html', 'photo:second': 'index.html', gallery: 'index.html' };
