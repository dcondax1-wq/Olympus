/* The site's own modules (the October panels) ask for files the way they do on the site. Here there is no network: a file of the site is taken from the
 * copy beside the page (data/index.json says where it lies), everything else of it "is not there" (404). Import this before any module of the site. */
const HOST = 'https://olympus.invalid/', real = window.fetch.bind(window);
let index = null;
/** the copy's own list, asked once */
export const siteIndex = () => index || (index = real('data/index.json').then((r) => (r.ok ? r.json() : null)).catch(() => null));
const none = () => new Response('null', { status: 404, headers: { 'Content-Type': 'application/json' } });
window.fetch = (u, o) => {
  const s = String((u && u.url) || u || ''), near = /^(?:\.\.\/)+/.test(s); if (!near && !s.startsWith(HOST)) return real(u, o);
  const rel = (near ? s.replace(/^(?:\.\.\/)+/, '') : s.slice(HOST.length)).replace(/[?#].*$/, '');
  return siteIndex().then((i) => { const m = i && i.files && i.files[rel]; return m ? real(m.src) : none(); }).catch(none);
};
/** a door of the site, as he can open it from here: the real address, in his browser */
export function door(href, site) {
  const h = String(href || ''); if (/^https:\/\//.test(h) && !h.startsWith(HOST)) return h;
  try { const x = new URL(h, HOST + 'renaissance/'); return x.origin + '/' === HOST ? site.replace(/\/$/, '') + x.pathname + x.search + x.hash : ''; } catch (e) { return ''; }
}
