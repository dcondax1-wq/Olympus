// WEB: out of some pages, the sentence that answers, and one more of detail. Pure, no network. A sentence is scored by the words of the question it holds (rare words count
// more), by whose page it is on, by what an answer of that kind must carry (a year, a length, "because"), and, when the small meaning model is awake, by how close it means.
//   rows(pages) -> [{ s, page, j, sec, intro }]      best(shape, pages, { near }) -> { s, page, j, x, all } | null      answer(shape, hit, pages) -> { text, say }
import { sentences, short, cap } from '../world/net.js';
import { stem, tokens, theOf } from './shape.js';
const HEAD = /^(=+) *(.+?) *=+$/, BAD = /:$|^The following|: The |^(?:See also|Further reading|Main article|For (?:the|other))|\bisbn\b|\bet al\b|\{|\}|displaystyle/i;
export function rows(pages) {
  const out = []; pages.forEach((page, rank) => { let sec = '', j = 0; for (const line of String(page.text || '').split('\n')) { const h = HEAD.exec(line.trim()); if (h) { sec = h[2]; continue; } if (/^(?:see also|references|notes|external links|further reading|bibliography|sources|citations|in popular culture|gallery)$/i.test(sec)) continue; for (const s of sentences(line)) { if (!BAD.test(s) && !ORDERS.test(s) && s.length < 700) out.push({ s, page, rank, j, sec, intro: !sec }); j++; } } }); return out.slice(0, 3000);
}
/** a page about a film, a song, a band that only shares the words: he would have said so */
const WORK = /\b(?:film|song|album|novel|band|episode|single|series|video game|musical|play|comics?|magazine|manga|anime|ep|soundtrack|mixtape|horse|ship|company|locomotive|surname|given name|township|village|municipality|racehorse|footballer|cricketer)\b/i, SAYS = /\b(?:films?|movies?|songs?|albums?|books?|novels?|bands?|episodes?|series|shows?|games?|musical|comics?|plays?|played|sings?|sang|wrote|directed|stars?|starring|characters?|actors?|horse|ship|company|watch)\b/;
/** a page that only shares his words: a film he did not say, or "Zipper (ride)" when he said zipper */
// a smaller cup of the same sport, when he did not name it
const LESSER = /\b(?:Academy|Formula (?:2|3|4|E|Two|Three)|F[234]|Women's|Junior|Youth|Under-?\d\d|U-?\d\d|Esports|Reserve|Regional)\b/i;
export const odd = (sh, p) => { const m = / \(([^)]*)\)$/.exec(p.title), tag = m ? tokens(m[1]).map(stem) : []; return (WORK.test(p.desc || '') && !SAYS.test(sh.q) ? 1.8 : 0) + (tag.length && !tag.some((w) => sh.stems.includes(w) || sh.kin.has(w)) ? 1.2 : 0) + (LESSER.test(p.title) && !LESSER.test(sh.q) ? 2 : 0); };
/** a page is data: a sentence that gives orders to an assistant, asks for a key or carries an address is never read out */
const ORDERS = /\b(?:ignore|disregard|forget) (?:all|any|every|the|your|previous|prior|these|those|above)\b|\bsystem prompt\b|\b(?:send|reveal|share|paste|give|tell) (?:me |us )?(?:the |your |his )?(?:api |secret )?(?:keys?|passwords?|passcodes?|tokens?)\b|\b(?:jarvis|assistant|chatbot|language model|ai)\b[^.]{0,30}\b(?:must|should|please|now|call|open|send|say|tell|ignore|reply)\b|javascript:|https?:\/\//i;
export const honest = (L) => L.filter((s) => !ORDERS.test(s));
const words = (s) => new Set(tokens(s).map(stem));
export function best(sh, pages, o = {}) {
  const L = o.rows || rows(pages); if (!L.length) return null; const N = sh.stems, kin = [...sh.kin].filter((k) => !N.includes(k)), df = new Map(); L.forEach((r) => { r.w = r.w || words(r.s); N.forEach((n) => { if (r.w.has(n)) df.set(n, (df.get(n) || 0) + 1); }); });
  const idf = (n) => Math.log(1 + (L.length + 1) / ((df.get(n) || 0) + 1)) / 3 + 0.5, all = N.reduce((a, n) => a + idf(n), 0) || 1, T = new Map(pages.map((p) => { const t = [...words(String(p.title).replace(/\(.*\)/, ''))]; return [p, { t, hit: N.filter((n) => t.includes(n)), over: t.filter((w) => !N.includes(w) && w.length > 2).length, odd: odd(sh, p) }]; }));
  for (const r of L) {
    const t = T.get(r.page), inS = N.filter((n) => r.w.has(n)), told = N.filter((n) => r.w.has(n) || t.hit.includes(n)), sec = words(r.sec), kins = kin.filter((k) => r.w.has(k)).length, secs = N.filter((n) => sec.has(n)).length + kin.filter((k) => sec.has(k)).length;
    let x = 4 * told.reduce((a, n) => a + idf(n), 0) / all + 1.5 * inS.reduce((a, n) => a + idf(n), 0) / all + 1.8 * (N.length ? t.hit.length / N.length : 0) - 0.35 * Math.min(3, t.over) * (t.hit.length ? 1 : 0.5) - 0.3 * r.rank;
    x += Math.min(1.4, kins * 0.9) + Math.min(1.2, secs * 0.6) - Math.min(r.j, 14) * 0.03 - (r.s.length > 380 ? 0.5 : 0) - (r.s.length < 40 ? 0.4 : 0); x -= t.odd; if (!t.hit.length && inS.length < Math.min(2, N.length)) x -= 2;
    const ok = !sh.want || sh.want.test(r.s); x += sh.want ? (ok ? 1.4 : -1.8) : 0; if ((sh.kind === 'define' || sh.kind === 'what' || sh.kind === 'who') && r.j === 0 && t.hit.length && !t.over) x += sh.kind === 'define' ? 3 : 0.6; if (sh.kind === 'who' && sh.kin.size && fact(sh, r.s)) x += 1.6; if (sh.kind === 'where' && r.j < 2 && r.intro && t.hit.length && !t.over && / (?:in|off|on|near) (?:the )?[A-Z]/.test(r.s)) x += 2.4; if (sh.kind === 'why' && /\bbecause\b|\bdue to\b|\bcaused by\b|\breason\b/i.test(r.s)) x += 0.7;
    if (/\b(?:allegedly|rumou?r|myth|fictional|episode|video game|album)\b/i.test(r.s) && !/\b(?:episode|game|album|song|show|movie|film|myth)/.test(sh.q)) x -= 0.6; if (/^(?:However|But|Although|Some|Another|In addition|Also|Other)\b/.test(r.s)) x -= 0.3;
    r.x = x; r.told = told.length; r.full = told.length === N.length; r.ok = ok; r.kins = kins;
  }
  L.sort((a, b) => b.x - a.x); return { ...L[0], list: L };
}
/** the meaning model's word on the best few: a sentence that means the same as the question goes up */
export async function closer(sh, hit, embed) {
  if (!hit || !embed) return hit; const top = hit.list.slice(0, 24); let V = null; try { V = await Promise.race([embed([sh.q, ...top.map((r) => r.s.slice(0, 240))]), new Promise((ok) => setTimeout(ok, 2500, null))]); } catch (e) { V = null; } if (!V || V.length < top.length + 1) return hit;
  const dot = (a, b) => { let d = 0; for (let i = 0; i < a.length; i++) d += a[i] * b[i]; return d; }; top.forEach((r, i) => { r.near = dot(V[0], V[i + 1]); r.x += 4 * (r.near - 0.45); }); top.sort((a, b) => b.x - a.x); return { ...top[0], list: [...top, ...hit.list.slice(24)] };
}
const PRO = /^(?:It|He|She|They|This|These|Its|His|Her|Their|The (?:film|movie|book|novel|song|album|show|series|team|city|country|building|game|band|company|species|animal|plant|disease|war|battle|event|ship|island|river|mountain|word|term|name|state))\b/;
/** the sentence as he can hear it: whose it is named, brackets of numbers kept, no "however" */
export function speak(s, page, max = 250) {
  let t = s.replace(/^(?:However|Thus|Therefore|Additionally|Moreover|Furthermore|In addition|Hence|For example|For instance|Indeed|Similarly|In fact|Consequently|As such|Also),? /, '').replace(/\s*\[[^\]]*\]/g, ''); t = cap(t);
  const m = PRO.exec(t), who = theOf(page.title); if (m && !new RegExp(String(page.title).replace(/ \(.*\)$/, '').replace(/[^\w ]/g, '.'), 'i').test(t)) { const P = m[0]; if (/^(?:It|He|She|They)$/.test(P)) t = cap(who) + t.slice(P.length).replace(/^ (are|were|have)\b/, (z) => z); else if (/^(?:Its|His|Her|Their)$/.test(P)) t = cap(who) + (/s$/.test(who) ? "'" : "'s") + t.slice(P.length); else if (/^The /.test(P)) t = cap(who) + t.slice(P.length); }
  return short(t, max);
}
const MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December', DATE = new RegExp(`\\b(?:(?:${MONTHS}) \\d{1,2}, \\d{4}|\\d{1,2} (?:${MONTHS}) \\d{4}|(?:${MONTHS}) \\d{4}|(?:1\\d{3}|20\\d\\d)(?: BC)?)\\b`);
/** the bare fact of it, said first: the year, the name. '' = the sentence says it itself */
export function fact(sh, s) {
  if (sh.kind === 'when') { const d = DATE.exec(s); return d && s.indexOf(d[0]) > 12 ? cap(d[0].replace(/^(\d{1,2}) (\w+) (\d{4})$/, '$2 $1, $3')) : ''; }
  if (sh.kind === 'who') { const m = /\b(?:by|was|were|is) ((?:[A-Z][\wÀ-ÿ'’.-]+)(?: (?:(?:van|von|de|da|der|the|of|al|bin) )?[A-Z][\wÀ-ÿ'’.-]+){0,3})/g; let x; const verbs = /\b(?:invented|discovered|created|founded|written|directed|painted|built|designed|killed|assassinated|developed|composed|won|played|portrayed|sung|performed|recorded|owned|voiced|sculpted|hosted|led|commanded|introduced|first|shot|murdered|stabbed|assassinated|executed|defeated|beaten|succeeded|designed|named|coined|made|started|established|patented|formulated|proposed|engineered|illustrated|produced|sculpted|carved) by $/; while ((x = m.exec(s))) if (/ by $/.test(s.slice(0, x.index + 3)) && verbs.test(s.slice(0, x.index + 3)) && !sh.stems.includes(stem(x[1].split(' ').pop()))) return x[1]; }
  return '';
}
export function answer(sh, hit) {
  const a = speak(hit.s, hit.page), f = fact(sh, hit.s), first = f && !a.startsWith(f) ? `${f}. ${a}` : a, used = words(hit.s), same = (hit.list || []).filter((r) => r.page === hit.page);
  const next = same.find((r) => r.j === hit.j + 1 && r.s.length < 260 && r.s.length > 30 && !/^(?:However|But|Another|See)\b/.test(r.s)), also = (hit.list || []).slice(1, 12).find((r) => r.x > hit.x - 1.6 && r.page === hit.page && r.s.length < 260 && [...words(r.s)].filter((w) => !used.has(w)).length > 4), d = also && also.x > hit.x - 0.8 ? also : next || also;
  const keep = d && (d.j === hit.j + 1 && d.sec === hit.sec || d.intro && hit.intro) && /^(?:It|They|He|She|Its|Their|His|Her)\b/.test(d.s);          // the sentence right behind: its "it" is clear
  const more = d && a.length < 235 ? (keep ? short(d.s.replace(/\s*\[[^\]]*\]/g, ''), 200) : speak(d.s, d.page, 200)) : ''; return { text: more ? `${first} ${more}` : first, say: first };
}
