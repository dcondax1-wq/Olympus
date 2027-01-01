// JARVIS ON EVERY PAGE, the picture at the top of the sheet (loaded on the first tap, beside anywhere-ask.js): the same violet reactor as his page.
// Order: the dark behind it (CSS) and the small reactor (renaissance/jarvis-mini.js) are there at once; the real core (core-visual.js, WebGL) fades in over
// it when it is ready. WebGL exists only while the sheet is open: close() gives it back. No WebGL, Reduce Motion or data saver: the small one stays.
//
//   createStage(el, { root, calm, size?, live? }) -> { set(state), level(0..1), read(name), show(visual | null) -> Promise<bool>, open(), close(), get live }
//   size = the small reactor in CSS px, live: false = never the real core (tools/jarvis_deep.py: a page with no site to load it from)
//   show: the exact numbers (jarvis/visuals.js draws them, nothing is typed here) on a pane of glass that unfolds out of the machine.
// No outside host. No number is made here. Test: tests/test_jarvis_anywhere.py
const CSS = `
.st[data-glass] { --sh: calc(var(--gh) + 100px); }
.rm { position: absolute; left: 50%; top: 0; width: 460px; height: 300px; margin-left: -230px; transform: translate3d(0, -14px, 0); transition: transform .6s var(--sp), opacity .5s; }
.bg { position: absolute; inset: 0; background: radial-gradient(62% 58% at 50% 50%, rgba(109,40,217,.42), rgba(59,20,130,.16) 55%, transparent 100%), radial-gradient(46% 7% at 50% 91%, rgba(197,139,255,.5), rgba(124,58,237,.16) 60%, transparent); transition: opacity .5s; }
.lv { position: absolute; left: 105px; top: 23px; width: 250px; height: 250px; opacity: 0; transition: opacity .7s, transform .6s var(--sp, ease); pointer-events: none; }
.mc { position: absolute; left: 122px; top: 40px; width: 216px; height: 216px; transition: transform .6s var(--sp), opacity .6s; }
.st[data-live] .lv { opacity: 1; }
.st[data-live] .mc { opacity: 0; }
.st::after { content: ""; position: absolute; inset: auto 0 0; height: 56px; background: linear-gradient(transparent, #000); pointer-events: none; }
:host([data-l="1"]) .st::after { background: linear-gradient(transparent, rgba(0,0,0,.6)); }
.st[data-glass] .mc { transform: translate3d(28px, -96px, 0) scale(.36); }
.st[data-glass] .bg { opacity: .5; }
.st[data-glass] .lv { transform: translate3d(28px, -96px, 0) scale(.4); }
.gl { position: absolute; z-index: 1; left: 0; right: 0; top: 84px; margin: 0 auto; border-radius: 16px; overflow: hidden; transform-origin: 56% -20px; background: linear-gradient(165deg, rgba(36,16,74,.66), rgba(10,6,19,.86) 60%);
  box-shadow: inset 0 0 0 1px rgba(169,92,255,.55), 0 0 34px rgba(124,58,237,.3); -webkit-backdrop-filter: blur(9px); backdrop-filter: blur(9px); animation: u .62s cubic-bezier(.2,.8,.2,1) backwards; }
.gl canvas { display: block; position: relative; animation: d .9s .26s cubic-bezier(.3,.6,.2,1) backwards; }
.sh { position: absolute; inset: 0; background: linear-gradient(118deg, transparent 58%, rgba(217,179,255,.1) 58.3%, rgba(217,179,255,.03) 76%, transparent 76.3%); }
.bm { position: absolute; left: calc(50% + 27px); top: 66px; width: 2px; height: 22px; background: linear-gradient(#f1edfb, rgba(169,92,255,.2)); opacity: 0; transition: opacity .3s .3s; }
.st[data-glass] .bm { opacity: .8; }
@keyframes u { from { opacity: 0; transform: perspective(700px) translate3d(0, -34px, 0) rotateX(-58deg) scale(.42); } }
@keyframes d { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0); } }
[data-k] .rm { transform: translate3d(0, -52px, 0) scale(.62); }
[data-k] .gl, [data-k] .bm { display: none; }
@media (prefers-reduced-motion: reduce) { .st * { animation: none !important; transition: none !important; } }
`;
const CORE = { idle: 'idle', answer: 'idle', listen: 'listening', think: 'thinking', hard: 'thinking', speak: 'speaking', alert: 'alert' };
const mk = (tag, cls) => { const n = document.createElement(tag); if (cls) n.className = cls; return n; };
export function createStage(el, cfg) {
  const calm = !!cfg.calm, room$ = mk('div', 'rm'), still = mk('div', 'bg'), big = mk('div', 'mc'), glass = mk('figure', 'gl'), sheen = mk('i', 'sh'), beam = mk('i', 'bm');
  const look = mk('style'); look.textContent = CSS; el.append(look);
  glass.hidden = true; glass.append(sheen); room$.append(still, big); el.append(room$, beam, glass);
  const mini = window.JARVIS_MINI ? window.JARVIS_MINI.mount(big, { size: cfg.size || 216, calm }) : null;
  let state = 'idle', room = null, cv = null, opened = false, wait = null, beat = 0, seq = 0, vis = null, lib = null, up = 0;

  /* ---- the real core: only while open */
  const can = () => {
    if (calm || cfg.live === false || (navigator.connection && navigator.connection.saveData)) return false;
    return typeof WebGL2RenderingContext === 'function';
  };
  async function raise() {
    if (room || wait || !can()) return;
    wait = true; const m = await import(new URL('./core-visual.js?v=13', import.meta.url).href).catch(() => null); wait = null;
    if (!opened || !m || room) return;
    try {
      cv = mk('div', 'lv'); room$.append(cv);
      room = m.mountCore(cv, { design: 'nexus', theme: { c: '#a95cff', c2: '#6d28d9', c3: '#C58BFF', tint: '#f5d0fe' }, effects: 'high' }); room.setState(CORE[state]);
      const t0 = Date.now(); clearInterval(up); up = setInterval(() => {                      // shown when its first real pictures are there, never a flash of black
        const q = room && room.stats ? room.stats() : null; if (!q || !opened || Date.now() - t0 > 12e3) { clearInterval(up); if (q && q.three !== 'on') drop(); return; }
        if (q.three === 'on' && q.frames3 > 2) { clearInterval(up); el.setAttribute('data-live', ''); if (mini) mini.set('idle'); } else if (q.three !== 'on' && q.three !== 'loading') { clearInterval(up); drop(); }
      }, 120);
    } catch (_) { drop(); }
  }
  function drop() {                                                  // the small reactor takes over in the same place
    clearInterval(up); el.removeAttribute('data-live'); const r = room, c = cv; room = cv = null;
    if (r) { try { r.destroy(); } catch (_) { /* gone */ } }
    if (c) c.remove();
    if (opened && mini) { mini.set(state); mini.wake(); }
  }

  /* ---- one state, one voice, for whichever is on */
  function pulse() {                                                 // a voice has a shape even between two reports from the phone
    clearInterval(beat); beat = 0; if (calm || el.hasAttribute('data-live') || (state !== 'speak' && state !== 'listen')) return;
    let i = 0; beat = setInterval(() => { i++; if (state === 'speak') level(.3 + .34 * Math.abs(Math.sin(i * .9) * Math.sin(i * .37 + 1))); else level(.1); }, 110);
  }
  function set(s) { state = s; if (room) room.setState(CORE[s] || 'idle'); if (mini && !el.hasAttribute('data-live')) mini.set(s); pulse(); }
  function level(x) { if (room) room.setLevel(x); if (mini && !el.hasAttribute('data-live')) mini.level(x); }

  /* ---- the glass */
  async function show(v) {
    const my = ++seq;
    if (!v) { glass.hidden = true; el.removeAttribute('data-glass'); el.style.removeProperty('--gh'); return false; }
    if (!vis) vis = await import(new URL('./visuals.js', import.meta.url).href).catch(() => null);
    if (my !== seq || !vis) return false;
    const c = mk('canvas'), w = Math.min(460, (el.clientWidth || 402) - 32); let d = null;
    try { d = vis.draw(c, v, { theme: 'jarvis', width: w }); } catch (_) { d = null; }
    if (!d) return show(null);
    glass.replaceChildren(sheen, c); glass.style.width = w + 'px'; el.style.setProperty('--gh', Math.ceil(d.h) + 'px');
    glass.hidden = true; void glass.offsetWidth; glass.hidden = false; el.setAttribute('data-glass', '');
    return true;
  }
  return {
    set, level, show, get live() { return el.hasAttribute('data-live'); }, get state() { return state; },
    read() { /* the parts are only on his page */ },
    open() { opened = true; if (mini) mini.wake(5200); raise(); pulse(); },
    close() { opened = false; clearInterval(beat); beat = 0; if (mini) mini.set('idle'); drop(); },
  };
}
export default createStage;
