// OUR OWN PICTURES FIRST (STUDIOAI, 2027-01-02): the shelf of STUDIO (../shelf.js: real photos, CC0 or our own, seen by a person, with what they show) is tried before Wikimedia Commons. It needs no net and no credit line.
//   createOurs({ shelf, load }) -> { ready() -> Promise, offer(text, trade, n) -> [{ name, alt, use, tone }] for the AI to choose from ("@roofer-1"), pick(q, used, alt) -> { name, at, alt } | null, has(name), load(name) -> data: | '', group(text, trade) -> the photos of that trade }
// Without that file (or with nothing that fits) everything answers "nothing", and the page looks elsewhere. Test: node tests/test_studio_ai.mjs
const HERE = new URL('../', import.meta.url).href, STOP = new Set('a an the of on in at by to for with and or from under over near into onto our my your his her its their this that is are old new small big good photo picture image view showing some one two'.split(' '));
const stem = (w) => w.replace(/ies$/, 'y').replace(/(?:ing|ers?|es|s)$/, '') || w, cut = (t) => [...new Set(String(t || '').toLowerCase().split(/[^a-z]+/).filter((w) => w.length > 2 && !STOP.has(w)).map(stem))];
const NEAR = { barbershop: 'barber', haircut: 'barber', roofing: 'roofer', roof: 'roofer', lawn: 'landscaper', garden: 'landscaper', landscaping: 'landscaper', plumbing: 'plumber', electric: 'electrician', coffee: 'cafe', dog: 'dogs', restaurant: 'restaurant', taco: 'foodtruck', truck: 'foodtruck', moving: 'mover', cleaning: 'cleaner', painting: 'painter', detailing: 'detailer', wash: 'detailer', dentist: 'dentist', dental: 'dentist', yoga: 'yoga', gym: 'gym', fitness: 'gym', wedding: 'wedding', pizza: 'pizza', bakery: 'bakery', bread: 'bakery', salon: 'salon', hair: 'salon', tattoo: 'tattoo', mechanic: 'mechanic', repair: 'handyman', vet: 'vet', trip: 'travel', travel: 'travel', app: 'tech', software: 'tech' };
export function createOurs(o = {}) {
  let S = o.shelf || null, going = null; const mem = new Map(), words = new Map();
  const ready = () => going || (going = S ? Promise.resolve() : import('../shelf.js').then((m) => { S = { SHELF: m.SHELF || {}, KINDS_OF: m.KINDS_OF || {} }; }, () => { S = { SHELF: {}, KINDS_OF: {} }; }));
  const all = () => (S ? Object.keys(S.SHELF) : []), bag = (n) => { if (!words.has(n)) words.set(n, new Set(cut(`${S.SHELF[n].tags || ''} ${S.SHELF[n].alt || ''} ${n}`))); return words.get(n); }, has = (n) => !!(S && Object.prototype.hasOwnProperty.call(S.SHELF, n));
  const group = (text, trade) => { if (!S) return []; const K = S.KINDS_OF; if (trade && K[trade]) return K[trade]; const low = ` ${String(text).toLowerCase().replace(/[^a-z]+/g, ' ')} `; for (const k of Object.keys(K)) if (new RegExp(` ${k}s? `).test(low)) return K[k]; for (const w of low.trim().split(' ')) if (NEAR[w] && K[NEAR[w]]) return K[NEAR[w]]; return []; };
  function offer(text, trade, n = 12) {
    if (!S) return []; const W = cut(text), L = group(text, trade).filter(has), rest = all().filter((x) => !L.includes(x)).map((x) => [x, W.filter((w) => bag(x).has(w)).length]).filter((x) => x[1] > 1).sort((a, b) => b[1] - a[1]).map((x) => x[0]);
    return [...L, ...rest].slice(0, n).map((name) => ({ name, alt: S.SHELF[name].alt || name, use: S.SHELF[name].use || '', tone: S.SHELF[name].tone || '' }));
  }
  /** "@name" = exactly that one; words = only a picture that shows most of them: a wrong picture is worse than none */
  function pick(q, used = new Set(), alt = '') {
    if (!S) return null; const give = (n) => ({ name: n, at: /^[\d.]+% [\d.]+%$/.test(S.SHELF[n].at || '') ? S.SHELF[n].at : '', alt: S.SHELF[n].alt || '' }); q = String(q || '').trim(); const named = /^@([\w-]+)$/.exec(q); if (named && has(named[1])) return give(named[1]);
    const W = cut(named ? alt : q); if (!W.length) return null; let best = null, top = 0; for (const n of all()) { if (used.has(`shelf:${n}`)) continue; const B = bag(n), hit = W.filter((w) => B.has(w)).length, s = hit / W.length + hit * 0.05; if ((hit > 1 ? hit / W.length >= 0.6 : hit === 1 && W.length === 1) && s > top) { top = s; best = n; } } return best && give(best);
  }
  async function load(name) {
    if (!has(name)) return ''; if (mem.has(name)) return mem.get(name); if (o.load) { const d = await o.load(S.SHELF[name].f); mem.set(name, d || ''); return d || ''; }
    try { const u = new URL(S.SHELF[name].f, HERE).href, C = globalThis.caches ? await caches.open('studio-1').catch(() => null) : null; let r = C && (await C.match(u).catch(() => null)); if (!r) { r = await globalThis.fetch(u); if (!r.ok) return ''; if (C) C.put(u, r.clone()).catch(() => {}); } const a = new Uint8Array(await r.arrayBuffer()); let s = ''; for (let i = 0; i < a.length; i += 8192) s += String.fromCharCode(...a.subarray(i, i + 8192)); const d = `data:image/${/\.(png|jpe?g|webp)$/.exec(u)[1].replace('jpg', 'jpeg')};base64,${btoa(s)}`; mem.set(name, d); return d; } catch (e) { return ''; }
  }
  const mates = (text, trade) => group(text, trade).filter(has).map((name) => ({ name, alt: S.SHELF[name].alt || name, use: S.SHELF[name].use || '' }));
  return { ready, offer, pick, has, load, group: mates };
}
