/* THE COMMAND ROOM, the engine (owner's pick 2026-12-25). STUB: the exact shape with a plain 2D picture; the real WebGL room replaces the inside, not the shape.
 * Plain script or import(): both give window.ROOM. Shape: docs/JARVIS_ROOM.md. Extras you may use:
 *   opts.mini = true      only the machine (no room, no monitors), for a small canvas
 *   room.read(id | null)  the monitor he is reading right now lights up (the room also listens to 'jarvis:step' by itself: detail.page or detail.text)
 *   room.space({ top, bottom })  CSS px kept free for the page's own words / field; the front monitor stays inside
 *   room.state, room.front       what it shows now
 * Events on the canvas: 'room:lost', 'room:back'. */
(() => {
  'use strict';
  const STATES = ['idle', 'listen', 'think', 'answer', 'speak', 'alert'];
  function mount(cv, opts = {}) {
    let state = 'idle', lvl = 0, list = [], front = null, vis = null, raf = 0, on = false, reading = null, pad = { top: 60, bottom: 300 };
    const g = cv.getContext('2d'), size = () => { const d = Math.min(2, devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight; if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) { cv.width = Math.round(w * d); cv.height = Math.round(h * d); } g.setTransform(d, 0, 0, d, 0, 0); return [w, h]; };
    const rect = () => { const b = cv.getBoundingClientRect(), w = Math.min(b.width - 32, 440), h = Math.min(w * 0.66, Math.max(120, b.height - pad.top - pad.bottom)); return { x: b.left + (b.width - w) / 2, y: b.top + pad.top, w, h }; };
    const boxes = () => { const w = cv.clientWidth, n = list.length || 1; return list.map((s, i) => ({ s, x: 12 + (i % 3) * (w - 24) / 3, y: pad.top + Math.floor(i / 3) * 96, w: (w - 24) / 3 - 8, h: 84 })).slice(0, n); };
    const draw = (t) => {
      const [w, h] = size(); g.fillStyle = '#000'; g.fillRect(0, 0, w, h); const cx = w / 2, cy = opts.mini ? h / 2 : h * 0.55, R = Math.min(w, h) * (opts.mini ? 0.42 : 0.2);
      for (let i = 0; i < 4; i++) { g.strokeStyle = i % 2 ? 'rgba(120,80,255,.8)' : 'rgba(143,211,255,.8)'; g.lineWidth = 1.5; const a = t / 1000 * (state === 'think' ? 1.6 : 0.3) * (i % 2 ? -1 : 1) + i; g.beginPath(); g.arc(cx, cy, R * (0.5 + i * 0.15 + lvl * 0.08), a, a + 4.6); g.stroke(); }
      if (opts.mini) return;
      if (front) { const c = cv.getBoundingClientRect(), r = rect(), s = list.find((x) => x.id === front); g.strokeStyle = 'rgba(143,211,255,.7)'; g.strokeRect(r.x - c.left, r.y - c.top, r.w, r.h); g.fillStyle = '#fff'; g.font = '600 20px -apple-system,system-ui,sans-serif'; g.fillText((s && s.name) || front, r.x - c.left + 16, r.y - c.top + 32); return; }
      g.font = '600 15px -apple-system,system-ui,sans-serif'; for (const b of boxes()) { g.strokeStyle = reading === b.s.id ? '#cfeeff' : 'rgba(143,211,255,.3)'; g.strokeRect(b.x, b.y, b.w, b.h); g.fillStyle = '#cfeeff'; g.fillText(b.s.name, b.x + 8, b.y + 22); }
    };
    const loop = (t) => { if (!on) return; draw(t); raf = requestAnimationFrame(loop); };
    const room = {
      set(s) { if (STATES.includes(s)) state = s; if (opts.still) draw(0); }, level(v) { lvl = Math.max(0, Math.min(1, +v || 0)); },
      screens(l) { list = (l || []).slice(); if (opts.still) draw(0); }, focus(id, v) { front = id || null; vis = v || null; if (opts.still) draw(0); }, read(id) { reading = id || null; },
      space(p) { pad = { ...pad, ...p }; }, rect, start() { if (on || opts.still) return; on = true; raf = requestAnimationFrame(loop); }, stop() { on = false; cancelAnimationFrame(raf); },
      get lost() { return false; }, get state() { return state; }, get front() { return front; }, get visual() { return vis; },
    };
    cv.addEventListener('click', (e) => { const c = cv.getBoundingClientRect(), x = e.clientX - c.left, y = e.clientY - c.top; if (front) return; const b = boxes().find((q) => x > q.x && x < q.x + q.w && y > q.y && y < q.y + q.h); if (b && opts.onTap) opts.onTap(b.s.id); });
    if (opts.still) draw(0); else room.start();
    setTimeout(() => { if (opts.onReady) opts.onReady(); }, 0);
    return room;
  }
  window.ROOM = { mount, STATES };
})();
