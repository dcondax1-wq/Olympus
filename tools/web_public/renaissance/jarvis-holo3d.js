/* HOLOGRAMS IN REAL 3D (owner 2027-01-02: "give it effects ... the film"). The light under jarvis-holo.js: that file keeps the cards, his finger, his words and every letter; this one paints the body of a card
 * with lit surfaces, depth and glow (holo3d/gl.js) at exactly the same places. One canvas for the whole page, made the first time something solid is shown, given back 20 seconds after the last one.
 *   light({ still }) -> L      L.can(visual)   L.body(visual) -> a promise of a body, or null     L.paint([{ c, v, s }], w, h, dpr)     L.pick(x, y)     L.nap() / L.wake()     L.gl = false: no WebGL2, the cards draw points instead
 * A body: holo3d/model.js. Who makes which: BODIES below. A slow machine gets fewer pixels; a lost context = the drawn version stands. */
import { Light } from './holo3d/gl.js?v=1';
const BODIES = { place: 'earth', earth: 'earth', route: 'earth', molecule: 'molecule', anatomy: 'anatomy', thing: 'things', planet: 'sky', solar: 'sky', portrait: 'portrait', road: 'road', setup: 'setup', bars: 'charts', week: 'charts', compare: 'charts', hours: 'charts', weekdays: 'charts', run: 'charts', weather: 'charts', funnel: 'charts', line: 'charts', split: 'charts', candles: 'charts', path: 'charts', gauge: 'charts', day: 'charts', month: 'charts', trade: 'charts', levels: 'charts', until: 'charts', timer: 'charts', clock: 'charts', timeline: 'road' };
const MAKE = { earth: () => import('./holo3d/earth.js?v=1'), molecule: () => import('./holo3d/molecule.js?v=1'), anatomy: () => import('./holo3d/anatomy.js?v=1'), things: () => import('./holo3d/things.js?v=1'), sky: () => import('./holo3d/sky.js?v=1'), portrait: () => import('./holo3d/portrait.js?v=1'), road: () => import('./holo3d/road.js?v=1'), setup: () => import('./holo3d/setup.js?v=1'), charts: () => import('./holo3d/charts.js?v=1') };
export const kinds3 = Object.keys(BODIES);
const R = document.documentElement;
export function light(o = {}) {
  let G = null, cv = null, host = null, off = 0, q = 1, slow = 0, dead = false; const held = new Set();
  const L = { gl: true, frames: 0, draws: 0, tris: 0, ms: 0, get on() { return !!G; }, get canvas() { return cv; }, get scale() { return q; },
    can: (v) => !!v && Object.hasOwn(BODIES, v.kind), heavy: (k) => MAKE[BODIES[k]] && MAKE[BODIES[k]]().catch(() => 0),
    async body(v, m) { const f = MAKE[BODIES[v.kind]]; if (!f || dead) return null; const mod = await f(), b = await mod.make(v, { model: m, still: o.still }); if (b) b.kind = v.kind; return b || null; },
    /* the canvas lies under the letters, in the same box */
    seat(h) { host = h; if (cv && cv.parentNode !== h) h.prepend(cv); }, wake() { clearTimeout(off); off = 0; if (G || dead || !L.gl) return !!G; if (R.hasAttribute('data-ol')) { L.gl = false; return false; }
      cv = document.createElement('canvas'); cv.className = 'h3-gl'; cv.setAttribute('aria-hidden', 'true'); cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;display:block'; try { G = Light(cv); } catch (e) { G = null; if (window.console) console.warn('holo3d', e); } if (!G) { L.gl = false; cv = null; return false; }
      cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (!G) return; gone(); L.gl = false; if (o.onLost) o.onLost(); }); if (host) host.prepend(cv); return true; },
    hold(b) { held.add(b); }, let(b) { if (b && held.delete(b) && b.free) { try { b.free(); } catch (e) { /* the context is gone */ } } },
    paint(list, w, h, dpr, t) { if (!list.length) { L.clear(); return false; } if (!L.wake()) return false; const t0 = performance.now(), d = Math.min(2, dpr) * q; G.minpx = Math.max(1.5, d * .8); G.size(w * d, h * d); try { G.begin(); for (const x of list) { G.view({ ...x.v, W: w, C: h }); if (!x.c.b3.flat) { const k = G.H / h; G.soft = .86; G.lens = [x.v.X * k, G.H - x.v.Y * k, (x.s.w / 2 + .05) * x.v.H * k / .9, .60 * x.v.H * k]; } held.add(x.c.b3); x.c.b3.draw(G, x.s); } G.end(t); } catch (e) { if (window.console) console.warn('holo3d', e); gone(); L.gl = false; if (o.onLost) o.onLost(); return false; } L.frames += 1; L.draws = G.draws; L.tris = Math.round(G.tris); L.ms += (performance.now() - t0 - L.ms) * .1; L.dirty = true; return true; },
    clear() { if (G && L.dirty) { G.clear(); L.dirty = false; } },
    /* two slow seconds = fewer pixels, never fewer pictures */
    pace(gap) { if (gap > 24 && gap < 220) { if (++slow > 40) { slow = 0; if (q > .5) q = Math.max(.5, q * .82); } } else if (slow > 0) slow -= .5; },
    pick(x, w, h, px, py) { if (!G) return -1; G.view({ ...x.v, W: w, C: h }); try { return G.pick(px / w, py / h, () => x.c.b3.draw(G, { ...x.s, P: 1, a: 1, still: true })); } catch (e) { return -1; } },
    /** nothing stands any more: the card is given back after a while, so a phone keeps its memory and the core its own context */
    nap(ms = 20000) { L.clear(); clearTimeout(off); off = setTimeout(gone, ms); }, destroy() { dead = true; clearTimeout(off); gone(); } };
  function gone() { if (!G) return; const g = G; G = null; for (const b of held) if (b && b.lost) b.lost(); held.clear(); try { g.lose(); } catch (e) { /* it was gone already */ } if (cv) cv.remove(); cv = null; }
  return L;
}
