// DASH: opens, reads, searches and compares any dashboard, and says what changed. Rules: ./index.js. The work is in ../dash/ (loaded when it is needed).
// A sentence that is not about a page here gives null at once. Notes: docs/os/brief/day-0101p/dash.md
import { createDash } from '../dash/talk.js';
import { createPages } from '../dash/pages.js';
import { later } from '../later.js';
const SEEN = 'jarvis.dash.seen.v1', here = (p) => new URL(p, import.meta.url).href;
const json = async (p, o) => { const r = await fetch(here(p), o || {}); if (!r.ok) throw new Error('not there'); return r.json(); };
/** the page map itself (renaissance/rooms.js): a page that is newer than the index is known by its name at once */
export const rooms = () => new Promise((ok) => { if (typeof document === 'undefined') return ok([]); const done = () => { try { ok(window.OLY_ROOMS ? window.OLY_ROOMS.flat() : []); } catch (e) { ok([]); } }; if (window.OLY_ROOMS) return done(); const s = document.createElement('script'); s.src = here('../../renaissance/rooms.js'); s.onload = done; s.onerror = () => ok([]); document.head.append(s); });
export function create({ ask } = {}) {
  let site = null;                       // what was tested and written down: read the first time he searches everything
  const box = { get() { try { return JSON.parse(localStorage.getItem(SEEN) || '{}'); } catch (e) { return {}; } }, set(v) { const s = JSON.stringify(v); if (s.length < 400000) localStorage.setItem(SEEN, s); } };
  const dash = createDash({ ask: ask || null, store: typeof localStorage === 'undefined' ? null : box,
    load: async () => { const [x, r] = await Promise.all([json('../dash/index.json'), rooms()]); return createPages(x, r); },
    read: async (p, op) => (await import('../dash/reader.js')).readLive(p, op), accounts: () => json('../../board/board.json', { cache: 'no-cache' }), state: () => json('../../renaissance/trading_state.json', { cache: 'no-cache' }),
    site: () => site || (site = Promise.all([import('../search.js'), json('../search-index.json')]).then(([m, j]) => m.createSearch(j)).catch(() => (site = null))), own: () => localStorage,
    /* while he talks (jarvis-talk.js) the page opens inside the talk, by openRequest; else this screen goes there. "Stop" within the second keeps it here */
    go: (l) => { const T = window.JLIVE_TALK; if (T && T.on) return; location.assign(l.href); } });
  if (typeof window !== 'undefined') { window.JDASH = dash; try { const H = window.JHANDS; if (H && H.add) for (const t of dash.tools()) H.add({ team: 'dash', ...t }); } catch (e) { /* the list is not there: his own words still work */ } later(() => dash.load());          // the page map: when the page is quiet, or with the first sentence about a page
  }
  return { hear: dash.hear, note: dash.note, sure: dash.sure };
}
