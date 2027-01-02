/* THE SHAPES STAY ON THE PHONE. The site's worker saves every file of the site it has handed out once; so a shape he never opened would be missing without a net. Quietly, one by one and only what is
   not saved yet, this asks the site for its own shape files (about 1.7 MB, once). Nothing is asked of anybody else, nothing is sent, and it stops when the net is gone, the page is hidden or data is to be saved. */
const DIR = '../renaissance/', H = (n) => `${DIR}holo3d/${n}`;
export const SHAPES = [`${DIR}jarvis-holo3d.js?v=1`, `${DIR}jarvis-rich-light.js?v=1`, ...['gl', 'geo', 'model', 'earth', 'earth-data', 'charts', 'setup', 'molecule', 'things', 'things-more', 'house', 'atom', 'sky', 'hole', 'road', 'portrait', 'anatomy', 'body-data'].map((n) => H(`${n}.js?v=1`)), ...['places', 'molecules', 'space', 'atoms', 'house'].map((n) => `./${n}.js?v=1`), ...['heart', 'brain', 'body'].map((n) => H(`${n}.bin?v=1`))];
export async function keep(W = window, base = import.meta.url, rest = 300) {
  const N = W.navigator || {}, sw = N.serviceWorker, got = []; if (!W.caches || !sw || !sw.controller) return got;
  for (const s of SHAPES) {
    if (N.onLine === false || (N.connection && N.connection.saveData) || (W.document && W.document.hidden)) break; const u = new URL(s, base).href;
    try { if (await W.caches.match(u, { ignoreSearch: true })) continue; const r = await W.fetch(u, { priority: 'low' }); if (!r.ok) continue; await r.arrayBuffer(); got.push(s); } catch (_) { break; }
    await new Promise((f) => setTimeout(f, rest));
  }
  return got;
}
