// WEB: the encyclopedia, asked live (2027-01-01). Two small requests at once (English and Simple English Wikipedia: the pages for the question and their first lines), then only if
// needed the fact box or the whole text of the one best page. What goes out is the words of the question that carry it, never his sentence with something of his in it: extra/world.js
// decides that before anything comes here. Terms: Wikimedia API policy (https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines), text CC BY-SA 4.0, shown with its page.
import { clean, link, cap, sentences, short } from '../world/net.js';
import { shape, stem, tokens, theOf, yearOf } from './shape.js';
import { best, closer, answer, speak, odd, honest } from './pick.js';
const DEAD = /\b(?:disambiguation|may refer to)\b/i, EN = 'en.wikipedia.org', EASY = 'simple.wikipedia.org';
/** the rows of a page's fact box */
export function box(html) {
  const out = [], nav = /motorsport-season-nav-subheader">([\s\S]*?)<\/div>/.exec(String(html || '')); if (nav) for (const x of nav[1].split(/<br\s*\/?>/)) { const [k, v] = clean(x).split(/ ?: /); if (v) out.push([k.toLowerCase(), v.trim(), '']); }          // a motor racing season names its champion above the page
  const t = /<table[^>]*class="[^"]*infobox[\s\S]*?<\/table>/i.exec(String(html || '').replace(/<table(?![^>]*infobox)[\s\S]*?<\/table>/gi, (m) => (/infobox/.test(m) ? m : ' '))); if (!t) return out; let head = '';
  for (const tr of t[0].split(/<tr\b/i).slice(1)) { const th = /<th\b[^>]*>([\s\S]*?)<\/th>/i.exec(tr), td = /<td\b[^>]*>([\s\S]*?)<\/td>/i.exec(tr.slice(th ? th.index + th[0].length : 0)), L = th ? clean(th[1]) : ''; if (th && !td) { head = L; continue; } if (!th && td) { const m = /^(?:incumbent|currently held by|current)\s*:? (.{3,90}?)(?: ?since .*)?$/i.exec(clean(td[1].replace(/<br\s*\/?>/gi, ' ')).replace(/\[[^\]]{1,24}\]/g, '').trim()); if (m) out.push(['incumbent', m[1].trim(), head.toLowerCase()]); continue; } if (!th || !td) continue; const v = clean(td[1].replace(/<li\b[^>]*>/gi, ' ; ').replace(/<br\s*\/?>/gi, ' ; ')).replace(/\[[^\]]{1,24}\]/g, '').replace(/(?: ?; ?)+/g, '; ').replace(/^; |; $/g, '').replace(/ ,/g, ',').trim(); if (v && v.length < 400) out.push([L.toLowerCase().replace(/\s+/g, ' ').trim(), v, head.toLowerCase()]); }
  return out;
}
export function createLive({ net, now = () => new Date(), embed }) {
  const host = (p) => p.host || EN;
  /** pages for the words, best first, with the first lines of each */
  async function find(words, n, h = EN) {
    const d = await net.wiki(h, { action: 'query', generator: 'search', gsrsearch: String(words).slice(0, 200), gsrlimit: n, prop: 'extracts|pageprops|description', ppprop: 'wikibase_item|disambiguation', exintro: 1, explaintext: 1, exlimit: 'max', redirects: 1 });
    return ((d && d.query && d.query.pages) || []).sort((a, b) => a.index - b.index).filter((p) => !(p.pageprops && 'disambiguation' in p.pageprops) && !DEAD.test(p.description || '') && !/^(?:List|Lists|Index|Outline|Timeline|Glossary) of /.test(p.title)).map((p) => ({ title: p.title, desc: p.description || '', text: p.extract || '', host: h, url: link(p.title, h) }));
  }
  async function whole(p) { const d = await net.wiki(host(p), { action: 'query', titles: p.title, prop: 'extracts', explaintext: 1, redirects: 1 }), t = (((d && d.query && d.query.pages) || [])[0] || {}).extract || ''; return t.slice(0, 140000).split(/\n== *(?:See also|References|Notes|External links|Further reading|Bibliography|Citations|Sources) *==/)[0]; }
  async function facts(p) { const d = await net.wiki(EN, { action: 'parse', page: p.title, prop: 'text', section: 0, redirects: 1, disablelimitreport: 1, disableeditsection: 1 }); return box(d && d.parse && d.parse.text); }
  const from = (p) => ({ from: `${p.host === EASY ? 'Simple English Wikipedia' : 'Wikipedia'}, ${p.title}, read ${['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][now().getMonth()]} ${now().getDate()}`, links: [{ href: p.url, label: p.title }] });
  /** the page that IS the thing he asked about: every word of its title is in the question */
  const isIt = (sh, P) => P.filter((p) => !odd(sh, p)).map((p) => { const t = tokens(p.title.replace(/\(.*\)/, '')).map(stem).filter((w) => w.length > 1 && !/^(?:the|of|and|in|a)$/.test(w)), hit = t.filter((w) => sh.stems.includes(w)).length; return { p, n: hit, all: t.length && hit === t.length, t: t.length }; }).filter((x) => x.all).sort((a, b) => b.n - a.n)[0];
  /** -> { text, say, from, links, x } | { miss, page } ; x = how sure, about 5 to 12 */
  async function ask(q0) {
    const Y = yearOf(q0, now()), sh = shape(Y ? q0.replace(/\b(?:the )?(?:last|this|next) (?:year|season|time)(?:s)?\b|\b(?:latest|most recent|newest|recently)\b/g, ' ').replace(/\s+/g, ' ').trim() : q0); if (Y) { sh.seek = `${Y} ${sh.seek}`; sh.stems.push(Y); } if (!sh.stems.length) return null; const n = sh.stems.length;
    let [E, S] = await Promise.all([find(sh.seek, 6), find(sh.seek, 3, EASY).catch(() => [])]);
    if (E.length < 2 && n > 2) { const more = await find(sh.words.slice().sort((a, b) => b.length - a.length).slice(0, 2).join(' '), 4).catch(() => []); E = E.concat(more.filter((p) => !E.some((z) => z.title === p.title))); }
    if (!E.length && !S.length) return null; const it = isIt(sh, E), itS = isIt(sh, S);
    // "who is X", "what is X": the first lines of its own page
    if (sh.kind === 'define' && !(sh.attr && sh.attr.id === 'office')) { const p = itS && itS.n >= n * 0.99 && itS.p.text.length > 70 ? itS.p : it && it.n >= Math.ceil(n * 0.99) ? it.p : E.slice(0, 2).find((z) => sh.stems.every((w) => tokens(z.title + ' ' + (sentences(z.text)[0] || '')).map(stem).includes(w))); if (p) { const L = honest(sentences(p.text)), a = L[0] && speak(L[0], p, 260); if (a) return { text: a + (L[1] && a.length < 220 ? ' ' + speak(L[1], p, 190) : ''), say: a, x: 9, ...from(p) }; } }
    // a plain fact of one thing: its fact box
    if (sh.attr && (it || E[0])) { let p = (it || { p: E.find((z) => !odd(sh, z)) || E[0] }).p, r = null; for (const g of /^(?:winner|office)$/.test(sh.attr.id) ? [...new Set([p, ...E.slice(0, 2)])] : [p]) { const B = await facts(g).catch(() => []); r = B.find(([l]) => sh.attr.label.test(l)); if (r) { p = g; break; } } if (r && r[1].length < 260 && honest([r[1]]).length) { const t = cap(sh.attr.say(p.title, r[1].replace(/\s*\((?:US|U\.S\.|worldwide|estimate|20\d\d)[^)]*\)/g, ' ').trim())).replace(/\.\.$/, '.').replace(/ ([,.])/g, '$1'), L = honest(sentences(p.text))[0]; return { text: t + (L && t.length < 200 ? ' ' + speak(L, p, 190) : ''), say: t, x: 8.5, box: r[0], ...from(p) }; } }
    const P = [...E.slice(0, 1), ...S.slice(0, 2), ...E.slice(1)]; let hit = best(sh, P);
    const need = [...new Map([it && it.p, itS && itS.p, hit && hit.page, E.find((p) => !odd(sh, p))].filter(Boolean).map((p) => [p.url, p])).values()].slice(0, hit && hit.x > 9.2 && hit.full && hit.ok ? 1 : 2), T = await Promise.all(need.map((p) => whole(p).then((text) => (text ? { ...p, text } : p)).catch(() => p))); hit = best(sh, [...T, ...P.filter((p) => !need.includes(p))]); hit = await closer(sh, hit, embed && embed());
    if (!hit) return null; const sure = hit.ok && (hit.full || hit.told >= Math.ceil(n * 0.66)) && hit.x >= 5.4 && !(hit.near < 0.3); if (!sure) { const X = /^what (?:do|does) (?:an? |the )?(.{3,40}?) do$/.exec(sh.q), g = X && (it || itS || { p: E[0] }).p, L = g ? honest(sentences(g.text)) : []; if (L[0]) { const a = speak(L[0], g, 260); return { text: a + (L[1] && a.length < 220 ? ' ' + short(L[1], 190) : ''), say: a, x: 6, ...from(g) }; } return { miss: true, page: hit.page, x: hit.x, near: hit.s, lead: honest(sentences(hit.page.text))[0] || '' }; }
    return { ...answer(sh, hit), x: hit.x, ...from(hit.page) };
  }
  return { ask, find, whole, facts, shape };
}
