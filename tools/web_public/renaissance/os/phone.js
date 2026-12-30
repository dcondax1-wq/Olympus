// JARVIS's engine when no computer serves this page: it starts inside the page (jarvis/pocket/), and JARVIS uses it exactly as on the Mac (jarvis-plus.js).
// 'olympus:os' (window event, detail = OS) says it is there. window.OS_LOAD = { part, text, up } while it wakes up.
import { pocket, hear } from '../../jarvis/pocket/pocket.js?v=1';
const W = window, tell = (d) => dispatchEvent(new CustomEvent('olympus:load', { detail: (W.OS_LOAD = { ...(W.OS_LOAD || {}), ...d }) }));
async function start() {
  if (W.OLYMPUS_KEY || W.OS) return; hear((m) => { if (m.ev === 'load') tell({ part: m.part, text: m.text }); if (m.ev === 'up') tell({ part: 1, up: true, ms: m.ms }); });
  const OS = await pocket(); if (!OS) { tell({ part: 1, off: true }); return; }
  W.OS = OS; dispatchEvent(new CustomEvent('olympus:os', { detail: OS })); const m = await import('./jarvis-plus.js?v=2'); await m.mount(W.JHOME, OS);
}
const soon = () => (W.requestIdleCallback ? requestIdleCallback(start, { timeout: 2500 }) : setTimeout(start, 900));
if (document.readyState === 'complete') soon(); else addEventListener('load', soon, { once: true });
