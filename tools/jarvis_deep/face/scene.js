/* THE BUILD SCENE, the drawn version (Claude-app JARVIS, 2027-01-02): same calls as the site's renaissance/jarvis-build.js (team FXSTAGE), which face/build.py takes instead when it is in the tree.
 *   mountBuild(el, { sound(name, pan), from: () => ({ x, y, d }) in px inside el, still }) -> { start({ title, kind, parts, page }), part(id, { label, box }), step(text), done(rect | el) -> Promise, stop() -> Promise, on, rect(), destroy() }
 * The planned parts come out of the core as glass plates and stand together as the page they will be; a finished one lights up; done() turns the whole square-on, lays it into the given rectangle and uncovers
 * what is there. Only transform and opacity move, nothing runs by itself: no call, no movement. */
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const EASE = 'cubic-bezier(.2,.75,.2,1)', wait = (ms) => new Promise((k) => setTimeout(k, ms));
export function mountBuild(host, o = {}) {
  const still = () => !!o.still || matchMedia('(prefers-reduced-motion: reduce)').matches, sound = (n, p) => { if (o.sound) try { o.sound(n, p || 0); } catch (e) { /* quiet */ } };
  let box = null, page = null, P = new Map(), on = false, W = 0, H = 0, at = 0;
  const from = () => { const r = host.getBoundingClientRect(), f = o.from && o.from(); return f || { x: r.width / 2, y: r.height, d: 120 }; };
  function plate(id, label) {
    const e = el('div', 'bs-p'), t = el('span', '', label || ''); e.append(t); e.dataset.w = String(1 + (P.size * 7) % 3); page.append(e); const p = { e, on: false }; P.set(id, p); lay();
    const n = P.size - 1; if (!still()) { const a = from(), r = host.getBoundingClientRect(), x = a.x - r.width / 2, y = a.y - r.height / 2 - (p.y || 0) + H / 2; e.animate([{ transform: `translate3d(${x.toFixed(0)}px,${y.toFixed(0)}px,-260px) rotateY(${n % 2 ? 70 : -70}deg) scale(.18)`, opacity: 0 }, { opacity: 1, offset: .35 }, { transform: 'none', opacity: 1 }], { duration: 780, delay: Math.max(0, n - at) * 85, easing: EASE, fill: 'backwards' }); } return p;
  }
  function lay() {                                                         // the plates share the height of the page that is being planned
    const r = host.getBoundingClientRect(), n = Math.max(1, P.size), low = r.height < 420; W = Math.min(r.width * .66, 430); const gap = 7, h = Math.min(54, Math.max(26, (Math.min(r.height * (low ? .8 : .7), 600) - gap * n) / n)); H = n * (h + gap); page.style.width = W + 'px'; page.style.height = H + 'px'; let i = 0; for (const p of P.values()) { p.y = i * (h + gap); p.e.style.top = p.y + 'px'; p.e.style.height = h + 'px'; i++; }
  }
  const api = {
    start(d = {}) {
      api.destroy(); box = el('div', 'bs'); page = el('div', 'bs-g'); box.append(page); host.append(box); on = true; at = 0; if (!still()) box.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 300 }); for (const p of d.parts || []) plate(p.id, p.label); at = P.size; sound('work'); return true;
    },
    part(id, d = {}) { if (!on) return false; let p = P.get(id); if (!p) p = plate(id, d.label); if (d.label) p.e.firstChild.textContent = d.label; if (p.on) return true; p.on = true; p.e.classList.add('on'); sound('part', .3); return true; },
    step() { return on; },
    async done(to) {
      if (!on) return false; on = false; sound('done'); const e = to && to.getBoundingClientRect ? to : null, r = e ? e.getBoundingClientRect() : to, b = box, g = page, h = host.getBoundingClientRect(); box = page = null; P = new Map(); if (!b) return false;
      if (r && !still()) { const k = Math.max(.1, (r.width || r.w) / W), ky = Math.max(.1, (r.height || r.h) / H), x = (r.left != null ? r.left : r.x) + (r.width || r.w) / 2 - h.left - h.width / 2, y = (r.top != null ? r.top : r.y) + (r.height || r.h) / 2 - h.top - h.height / 2; g.animate([{ transform: getComputedStyle(g).transform }, { transform: `translate3d(${x}px,${y}px,0) scale(${k.toFixed(3)},${ky.toFixed(3)})` }], { duration: 560, easing: 'cubic-bezier(.5,0,.15,1)', fill: 'forwards' }); b.animate([{ opacity: 1 }, { opacity: 1, offset: .62 }, { opacity: 0 }], { duration: 640, fill: 'forwards' }); await wait(620); } b.remove(); return true;
    },
    async stop() { on = false; const b = box; box = page = null; P = new Map(); if (!b) return; if (!still()) { b.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.9)' }], { duration: 240, fill: 'forwards' }); await wait(230); } b.remove(); },
    rect: () => { const r = (page || host).getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }, get on() { return on; }, destroy() { on = false; if (box) box.remove(); box = page = null; P = new Map(); },
  };
  return api;
}
