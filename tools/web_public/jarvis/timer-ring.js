// THE TIMER HE CAN SEE AND HEAR (wave 12-26): while a timer runs, one line over the field counts it down; when it ends the line says so and a soft chime
// plays until he taps Stop (30 seconds at most). act.js loads this only in a browser and only when a timer exists. Nothing is sent, and the page has to be
// open: a web page cannot ring a locked iPhone, which the answer says too.
// mountRing(pack) -> { draw, stop }. Words go in with textContent only. Test: tests/test_w26_j-act_ring.cjs (a browser)
const D = document, el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const CSS = `.jring{display:flex;align-items:center;gap:12px;box-sizing:border-box;margin:0 16px;min-height:56px;padding:4px 8px 4px 20px;border-radius:28px;background:rgba(20,8,38,.92);color:#fff;box-shadow:inset 0 0 0 1px rgba(190,130,255,.42);font:400 16px/1.35 -apple-system,BlinkMacSystemFont,"SF Pro Text",Inter,system-ui,sans-serif;pointer-events:auto}
.jring[hidden]{display:none}.jring p{flex:1;min-width:0;margin:0;color:#D9CBEF;font:inherit;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.jring b{flex:none;font-weight:600;font-size:20px;color:#fff;font-variant-numeric:tabular-nums;padding-right:12px}
.jring .jring-b.jring-b.jring-b.jring-b{flex:none;min-width:48px;min-height:48px;padding:0 16px;border:0;border-radius:24px;background:none;color:#CFA0FF!important;font:inherit;font-weight:600!important;cursor:pointer}.jring .jring-b:active{background:rgba(190,130,255,.18)}.jring .jring-b:focus-visible{outline:2px solid #CFA0FF;outline-offset:-2px}
.jring[data-up="1"]{box-shadow:inset 0 0 0 1.5px #C88BFF,0 0 40px rgba(168,85,247,.34)}.jring[data-up="1"] p{color:#fff;font-weight:600;white-space:normal;padding:8px 0}
.jring.free{position:fixed;z-index:60;top:calc(env(safe-area-inset-top,0px) + 64px);left:50%;transform:translateX(-50%);width:min(calc(100vw - 32px),420px);margin:0}`;
const two = (n) => String(n).padStart(2, '0');
/** milliseconds left -> "4:05", "1:20:00" */
export const clock = (ms) => { const s = Math.max(0, Math.ceil(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return h ? `${h}:${two(m)}:${two(s % 60)}` : `${m}:${two(s % 60)}`; };

export function mountRing(pack) {
  D.head.append(el('style', '', CSS));
  const box = el('div', 'jring'), word = el('p'), left = el('b'), stopB = el('button', 'jring-b', 'Stop'), told = el('span'); box.hidden = true; stopB.type = 'button'; stopB.hidden = true;
  told.setAttribute('role', 'status'); told.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)'; box.append(word, left, stopB);
  const dock = D.getElementById('dock'), ask = D.getElementById('ask'); if (dock && ask && ask.parentNode === dock) dock.insertBefore(box, ask); else { box.classList.add('free'); D.body.append(box); } D.body.append(told);
  let up = [], tick = 0, ac = null, chimes = 0, chimeT = 0;
  const wake = () => { try { const A = globalThis.AudioContext || globalThis.webkitAudioContext; if (!A) return; ac = ac || new A(); if (ac.state !== 'running') ac.resume().catch(() => {}); } catch (_) { ac = null; } };
  function chime() {                                                 // two soft notes, every 2.5 seconds
    clearTimeout(chimeT); if (!up.length || chimes >= 12) return; chimes++;
    if (ac && ac.state === 'running') [[880, 0], [1174.7, .18]].forEach(([f, at]) => { const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + at; o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.22, t + .015); g.gain.exponentialRampToValueAtTime(.0008, t + .9); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + 1); });
    chimeT = setTimeout(chime, 2500);
  }
  function rang(l) { if (!l.length) return; up = up.concat(l); chimes = 0; told.textContent = l.map((x) => x.text).join('. '); wake(); chime(); }
  function draw() {
    clearTimeout(tick); rang(pack.timersUp()); const l = pack.timers().filter((x) => x.left == null).sort((a, b) => a.end - b.end), n = Date.now();
    box.dataset.up = up.length ? '1' : '0'; stopB.hidden = !up.length; left.hidden = !!up.length; box.hidden = !up.length && !l.length;
    if (up.length) word.textContent = up.map((x) => x.text).join('. '); else if (l.length) { const x = l[0]; word.textContent = (x.label ? x.label : 'Timer') + (l.length > 1 ? `, and ${l.length - 1} more` : ''); left.textContent = clock(x.end - n); }
    if (l.length) tick = setTimeout(draw, Math.max(60, Math.min(1000, (l[0].end - n) % 1000 || 1000)));
  }
  stopB.addEventListener('click', () => { up = []; clearTimeout(chimeT); told.textContent = ''; draw(); });
  const go = () => { if (!D.hidden) draw(); };
  addEventListener('jarvis:timers', go); D.addEventListener('visibilitychange', go); for (const e of ['pointerdown', 'keydown']) addEventListener(e, () => { if (up.length || pack.timers().length) wake(); }, { passive: true });
  wake(); draw(); return { draw, stop: () => stopB.click() };
}
