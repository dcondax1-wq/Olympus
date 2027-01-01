// WEB (2027-01-01): any question about the world, no key. One answer, best source first:
//   1. the packs on the phone (pack/*.js, about two thousand questions), instant     2. the world book on the phone (book.js, Wikidata facts), instant
//   3. the one service that knows it (sources/*.js: code, economies, books, rockets, earthquakes)     4. the encyclopedia, live (live.js)     5. a near line of the packs, or an honest "not found"
//   createWeb({ net, now, embed }) -> { ask(q, { local, signal }) -> reply | null }      q = the plain question (../world/knowhow.js bare())       local = only what is on the phone
// Nothing here knows him: who calls has already made sure that nothing of his is in the question (../extra/world.js gate).
import { createPacks } from './pack.js';
import { createLive } from './live.js';
import { plain } from './shape.js';
import { rules } from './rules.js';
const FRESH = /\b(?:current|currently|now|today|tonight|tomorrow|yesterday|this (?:year|week|month|season|time)|latest|newest|recent|recently|next|last (?:year|night|week|month|season)|these days|upcoming|new)\b|\b(?:202[6-9])\b/, OFFICE = /\b(?:president|prime minister|ceo|chief executive|king|queen|mayor|governor|pope|chancellor|speaker|secretary|coach|runs|running|champions?|record|richest|leader)\b/;
export const changes = (q) => FRESH.test(q) || OFFICE.test(q) && !/\b(?:first|second|third|was|were|who did|during|when|killed|shot|19\d\d|18\d\d|17\d\d)\b/.test(q);
const MONTHS = 'January February March April May June July August September October November December'.split(' ');
export function createWeb({ net, now = () => new Date(), embed, parts = {} }) {
  const live = createLive({ net, now, embed }), packs = parts.packs || createPacks({ embed }); let bk = null, sr = null;
  const book = () => bk || (bk = (parts.book ? Promise.resolve(parts.book) : import('./book.js').then((m) => m.createBook({ now, load: parts.load }))).catch(() => null)), sources = () => sr || (sr = (parts.sources ? Promise.resolve(parts.sources) : import('./sources/index.js').then((m) => m.createSources({ net, now }))).catch(() => null));
  const door = (q) => ({ href: 'https://en.wikipedia.org/w/index.php?search=' + encodeURIComponent(q), label: 'Look it up' });
  // "how old is": the line on the phone holds the birthday, he wants the number
  const age = (r, q) => { const m = /^how old is\b/.test(q || '') && !/\b(?:died|killed|shot dead|passed away)\b|^[^.]* was an? /.test(r.text) && new RegExp(`\\bborn (${MONTHS.join('|')}) (\\d{1,2}), (\\d{4})`).exec(r.text); if (!m) return ''; const d = now(), mo = MONTHS.indexOf(m[1]), y = d.getFullYear() - +m[3] - (d.getMonth() < mo || d.getMonth() === mo && d.getDate() < +m[2] ? 1 : 0); return y > 0 && y < 120 ? `${y}. ` : ''; };
  const packed = (r, q) => r && { text: age(r, q) + r.text, say: age(r, q) + r.say, from: 'General knowledge on this phone, January 2027', links: [door(r.form)], kind: 'pack', x: r.x, file: r.file };
  const safe = async (p) => { try { return await p; } catch (e) { return { error: (e && e.message) || 'broken' }; } };
  /** what is on the phone, at once: sure or null */
  async function local(q, fresh) {
    const t = plain(q), f = fresh || changes(q), c = rules(q, now()); if (c) return c; const a = (packs.exact && await packs.exact(q)) || (await packs.ask(t, false, true)); const y = (q.match(/\b20\d\d\b/) || [])[0]; if (a && (a.x >= 0.84 || a.c) && (!f || y && a.text.includes(y))) return packed(a, t); const B = await book(), b = B ? await safe(B.ask(t)) : null; if (b && b.text) return b; if (a && !f) return packed(a, t); const t2 = B && packs.mend ? await packs.mend(t) : null, b2 = t2 ? await safe(B.ask(t2)) : null; return b2 && b2.text ? b2 : null;          // a typing slip: the capital of france with two p
  }
  /** what the phone holds even if it can have changed since: for when no source answers. It carries its date */
  async function dated(q) { const t = plain(q), B = await book(), b = B ? await safe(B.ask(t)) : null; if (b && b.text) return b; const p = await packs.ask(t); return p && p.x >= 1 ? packed(p, t) : null; }
  /** the service that knows this kind of question, or null */
  async function special(q) { const S = await sources(), m = S && S.match(plain(q)); return m ? { ...m, id: 'source_' + m.id } : null; }
  /** the encyclopedia, then a near line of the packs, then the honest line */
  async function rest(q) {
    const t = plain(q), w = await safe(live.ask(t)); if (w && w.text) return { kind: 'live', ...w }; const near = (await dated(t)) || (!changes(t) && packed(await packs.ask(t, true), t)); if (near) return near;
    if (w && w.error) return { down: w.error }; if (w && w.miss) return { kind: 'miss', found: false, text: `I found no clear answer to that in the open sources. The closest page is ${w.page.title}.`, say: `I found no clear answer to that. The closest page is ${w.page.title}.`, from: 'Wikipedia', links: [{ href: w.page.url, label: w.page.title }], x: w.x }; return null;
  }
  async function ask(q, o = {}) {
    const a = await local(q); if (a || o.local) return a; const S = await special(q); if (S) { const r = await safe(S.run()); if (r && r.text) return { kind: S.id, ...r }; } return rest(q);
  }
  return { ask, local, dated, special, rest, live, packs, packed, book, sources, changes };
}
