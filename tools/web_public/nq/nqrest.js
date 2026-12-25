// NQ desk at rest (t-trading 2026-12-25). The desk used to show the PC's LAST words as if they were live ("SETUP FORMING", "SHORT open since
// 03:45", "next: London entries open") while the PC was off, the bots were paused and the market was shut. This says what is true instead:
// the market from the CME holiday table, the owner's pause (renaissance/trading_state.json) and his PC-off days (pc_off.json), all through
// renaissance/nqline.js, the same words the Trading page uses. A PC that is talking always wins; old numbers stay, dated.
//   restOf(state, days, nowS)          -> { P, back, market }
//   heroAt(H, R) / todoAt(td, R, ok)   -> the desk's own models with the resting words (pure; a demo is never touched)
// Loaded after the page (nq/index.html); it sends nothing.
import { marketOf, offUntil, pauseOf } from '../renaissance/nqline.js?v=4';

const arr = (x) => (Array.isArray(x) ? x : []), str = (x) => (typeof x === 'string' ? x : '');
export function restOf(state, days, nowS) { return { P: pauseOf({}, state, nowS), back: offUntil(days, nowS), market: marketOf(nowS) }; }
/** "PC off until Mon, Dec 28. Bots paused until Tue, Jan 5." */
export function sayRest(R) { return [R.back ? `PC off until ${R.back}.` : '', R.P ? `Bots paused until ${R.P.label}.` : ''].filter(Boolean).join(' '); }
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
/** a talking PC names its own pause (pc_feed.js lays it in as lite.ep) */
function pcPause(lite) { const e = lite && lite.ep; return e && Date.now() / 1000 < +e.until ? { label: String(e.label || ''), ka: e.ka === true, lit: false } : null; }
export function heroAt(H, R) {
  if (!H || H.demo || !R) return H;
  const live = H.level === 'ok', out = { ...H }, m = R.market;
  if (m && !m.open) {                                                    // the holiday table, whoever is talking
    const p = m.words.split('. ');
    out.phase = { ...H.phase, id: 'closed', label: p[0], who: '' }; out.nextText = str(p[1]).replace(/\.$/, '').replace(/^Reopens/, 'reopens');
  } else if (!live && (R.P || R.back)) { out.phase = { ...H.phase, who: '' }; out.nextText = ''; }   // no entry window opens for a paused bot
  if (live) return out;
  const ago = str(H.ageText).replace(/^updated /, '');
  out.rest = { pc: R.back ? `PC off until ${R.back}` : '', ago, line: sayRest(R) };
  out.bots = arr(H.bots).map((b) => {
    if (/IN TRADE|FLAT IN NINJATRADER/.test(b.word)) return { ...b, tone: 'calm', line: `At the last report, ${ago}: ${b.line}` };   // a position is never hidden, only dated
    if (R.P) return { ...b, word: 'PAUSED', tone: 'off', side: '', line: `Until ${R.P.label}.` };
    if (R.back) return { ...b, word: 'PC OFF', tone: 'off', side: '', line: `Back ${R.back}.` };
    if (H.level !== 'bad' || !b.word || /^(NO REPORT|OFF)$/.test(b.word)) return b;
    return { ...b, word: 'NOT REPORTING', tone: 'off', side: '', line: `${cap(b.word.toLowerCase())} at the last report, ${ago}.` };
  });
  return out;
}
/** the Today card's one line: nothing to check on a PC he switched off, no bot to start while he has them paused; every other line stays */
export function todoAt(td, R, pcOk) {
  if (!td || !R || !(R.P || R.back)) return td;
  const all = arr(td.all).filter((x) => !(R.back && !pcOk && /^(No report from the PC yet|PC report is )/.test(x.text)) && !(R.P && / is (OFF|NOT armed)\b/.test(x.text)));
  if (all.length === arr(td.all).length && all.length) return td;
  if (!all.length) return { lvl: 'ok', text: `Nothing to do. ${pcOk ? sayRest({ P: R.P }) : sayRest(R)}`, more: 0, all: [] };
  return { lvl: all[0].lvl, text: all[0].text, href: all[0].href, more: all.length - 1, all };
}

if (typeof window !== 'undefined' && window.document) {
  const get = (u) => fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  Promise.all([get('../renaissance/trading_state.json'), get('../pc_off.json')]).then(([state, off]) => {
    const now = () => restOf(state, off && off.days, Date.now() / 1000);
    window.NQ_REST = { now, hero: (H) => heroAt(H, now()), todo: (td, ok, lite) => todoAt(td, { ...now(), ...(ok ? { P: pcPause(lite) } : {}) }, ok), say: () => sayRest(now()) };
    dispatchEvent(new CustomEvent('nq:rest'));
  });
}
