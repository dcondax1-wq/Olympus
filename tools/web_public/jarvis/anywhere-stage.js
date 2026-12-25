// JARVIS ON EVERY PAGE, the picture at the top of the sheet (loaded on the first tap, beside anywhere-ask.js): a slice of the command room.
// Order: the still room (jarvis-mini-room.webp, 7 KB, empty glass) and the small machine (renaissance/jarvis-mini.js) are there at once; the live
// room (renaissance/jarvis-room.js, WebGL) fades in over them when it is ready. WebGL exists only while the sheet is open: close() gives it back.
// No WebGL, Reduce Motion or data saver: the still room, the small machine and every answer stay.
//
//   createStage(el, { root, calm, size?, still?, engine? }) -> { set(state), level(0..1), read(name), show(visual | null) -> Promise<bool>, open(), close(), get live }
//   size = the small machine in CSS px, still = the still room's address, engine = () => ROOM (tools/jarvis_deep/ has no site to load them from)
//   show: the exact numbers (jarvis/visuals.js draws them, nothing is typed here) on a pane of glass that unfolds out of the machine.
// No outside host. No number is made here. Test: tests/test_jarvis_anywhere.py
const CSS = `
.st[data-glass] { --sh: calc(var(--gh) + 100px); }
.rm { position: absolute; left: 50%; top: 0; width: 460px; height: 300px; margin-left: -230px; transform: translate3d(0, -14px, 0); transition: transform .6s var(--sp), opacity .5s; }
.bg, .lv { position: absolute; inset: 0; width: 100%; height: 100%; }
.lv { opacity: 0; transition: opacity .7s, transform .6s var(--sp, ease); touch-action: none; }
.mc { position: absolute; left: 122px; top: 40px; width: 216px; height: 216px; transition: transform .6s var(--sp), opacity .6s; }
.st[data-live] .lv { opacity: 1; }
.st[data-live] .mc { opacity: 0; }
.st::after { content: ""; position: absolute; inset: auto 0 0; height: 56px; background: linear-gradient(transparent, #000); pointer-events: none; }
:host([data-l="1"]) .st::after { background: linear-gradient(transparent, rgba(0,0,0,.6)); }
.st[data-glass] .mc { transform: translate3d(28px, -96px, 0) scale(.36); }
.st[data-glass] .bg { opacity: .5; }
.st[data-glass] .lv { transform: translate3d(0, -62px, 0); }
.gl { position: absolute; z-index: 1; left: 0; right: 0; top: 84px; margin: 0 auto; border-radius: 16px; overflow: hidden; transform-origin: 56% -20px; background: linear-gradient(165deg, rgba(26,46,98,.62), rgba(5,9,24,.8) 60%);
  box-shadow: inset 0 0 0 1px rgba(143,211,255,.5), 0 0 34px rgba(80,120,255,.22); -webkit-backdrop-filter: blur(9px); backdrop-filter: blur(9px); animation: u .62s cubic-bezier(.2,.8,.2,1) backwards; }
.gl canvas { display: block; position: relative; animation: d .9s .26s cubic-bezier(.3,.6,.2,1) backwards; }
.sh { position: absolute; inset: 0; background: linear-gradient(118deg, transparent 58%, rgba(150,190,255,.1) 58.3%, rgba(150,190,255,.03) 76%, transparent 76.3%); }
.bm { position: absolute; left: calc(50% + 27px); top: 66px; width: 2px; height: 22px; background: linear-gradient(#e8f6ff, rgba(143,211,255,.2)); opacity: 0; transition: opacity .3s .3s; }
.st[data-glass] .bm { opacity: .8; }
@keyframes u { from { opacity: 0; transform: perspective(700px) translate3d(0, -34px, 0) rotateX(-58deg) scale(.42); } }
@keyframes d { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0); } }
[data-k] .rm { transform: translate3d(0, -52px, 0) scale(.62); }
[data-k] .gl, [data-k] .bm { display: none; }
@media (prefers-reduced-motion: reduce) { .st * { animation: none !important; transition: none !important; } }
`;
const ROOMS = { hard: 'think' };                                      // the small machine has one more look: thinking hard, with violet light
const mk = (tag, cls) => { const n = document.createElement(tag); if (cls) n.className = cls; return n; };
export function createStage(el, cfg) {
  const calm = !!cfg.calm, room$ = mk('div', 'rm'), still = mk('img', 'bg'), big = mk('div', 'mc'), glass = mk('figure', 'gl'), sheen = mk('i', 'sh'), beam = mk('i', 'bm');
  const look = mk('style'); look.textContent = CSS; el.append(look);
  still.alt = ''; still.src = cfg.still || cfg.root + 'renaissance/jarvis-mini-room.webp'; glass.hidden = true; glass.append(sheen); room$.append(still, big); el.append(room$, beam, glass);
  const mini = window.JARVIS_MINI ? window.JARVIS_MINI.mount(big, { size: cfg.size || 216, calm }) : null;
  let state = 'idle', room = null, cv = null, opened = false, wait = null, beat = 0, seq = 0, vis = null, lib = null, name = null;

  /* ---- the live room: only while open */
  const can = () => {
    if (calm || cfg.live === false || (navigator.connection && navigator.connection.saveData)) return false;
    return typeof WebGL2RenderingContext === 'function';
  };
  const engine = () => {
    if (cfg.engine) return Promise.resolve().then(cfg.engine).catch(() => null);
    if (window.ROOM) return Promise.resolve(window.ROOM);
    if (!lib) lib = new Promise((ok) => { const s = mk('script'); s.src = cfg.root + 'renaissance/jarvis-room.js?v=1'; s.onload = () => ok(window.ROOM || null); s.onerror = () => { lib = null; ok(null); }; document.head.append(s); });
    return lib;
  };
  async function raise() {
    if (room || wait || !can()) return;
    wait = true; const R = await engine(); wait = null;
    if (!opened || !R || room) return;
    try {
      cv = mk('canvas', 'lv'); room$.append(cv);
      room = R.mount(cv, { slice: true, wake: false, onTap() {}, onReady: () => { if (room && room.slice) { el.setAttribute('data-live', ''); if (mini) mini.set('idle'); } else drop(); } });
      room.set(ROOMS[state] || state); if (name && room.read) room.read(name);
      cv.addEventListener('room:lost', drop); cv.addEventListener('webglcontextlost', drop);
      // The monitors stay empty glass here: this small, their words land behind the title, and the Planner has no business on another page.
      if (room.screens) room.screens([1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => ({ id: 'glass' + i, title: '', draw() {} })));
    } catch (_) { drop(); }
  }
  function drop() {                                                  // the small machine takes over in the same place
    el.removeAttribute('data-live'); const r = room, c = cv; room = cv = null;
    if (r) { try { (r.destroy || r.stop).call(r); } catch (_) { /* gone */ } }
    if (c) c.remove();
    if (opened && mini) { mini.set(state); mini.wake(); }
  }

  /* ---- one state, one voice, for whichever machine is on */
  function pulse() {                                                 // a voice has a shape even between two reports from the phone
    clearInterval(beat); beat = 0; if (calm || el.hasAttribute('data-live') || (state !== 'speak' && state !== 'listen')) return;
    let i = 0; beat = setInterval(() => { i++; if (state === 'speak') level(.3 + .34 * Math.abs(Math.sin(i * .9) * Math.sin(i * .37 + 1))); else level(.1); }, 110);
  }
  function set(s) { state = s; if (room) room.set(ROOMS[s] || s); if (mini && !el.hasAttribute('data-live')) mini.set(s); pulse(); }
  function level(x) { if (room) room.level(x); if (mini && !el.hasAttribute('data-live')) mini.level(x); }

  /* ---- the glass */
  async function show(v) {
    const my = ++seq;
    if (!v) { glass.hidden = true; el.removeAttribute('data-glass'); el.style.removeProperty('--gh'); return false; }
    if (!vis) vis = await import(new URL('./visuals.js', import.meta.url).href).catch(() => null);
    if (my !== seq || !vis) return false;
    const c = mk('canvas'), w = Math.min(460, (el.clientWidth || 402) - 32); let d = null;
    try { d = vis.draw(c, v, { theme: 'dark', width: w }); } catch (_) { d = null; }
    if (!d) return show(null);
    glass.replaceChildren(sheen, c); glass.style.width = w + 'px'; el.style.setProperty('--gh', Math.ceil(d.h) + 'px');
    glass.hidden = true; void glass.offsetWidth; glass.hidden = false; el.setAttribute('data-glass', '');
    return true;
  }
  return {
    set, level, show, get live() { return el.hasAttribute('data-live'); }, get state() { return state; },
    read(id) { name = id || null; if (room && room.read) room.read(name); },
    open() { opened = true; if (mini) mini.wake(5200); raise(); pulse(); },
    close() { opened = false; clearInterval(beat); beat = 0; if (mini) mini.set('idle'); drop(); },
  };
}
export default createStage;
