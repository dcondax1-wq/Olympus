/* AETHER core (2026-12-14): the approved SVG core from the AETHER reference package, drawn by the same maths so the fixture screens
 * match the baselines pixel for pixel. This is the low-power fallback the spec keeps forever; a 3D core replaces it only after the owner
 * approves a rendered still (spec: "Real 3D Core and approval").
 * States are the spec's ten canonical states. The look of a state never invents activity: the waveform moves only from real audio
 * levels (setLevels) or when the owner turns motion on (the reference's own motion toggle). */
const NS = 'http://www.w3.org/2000/svg';
export const STATES = ['IDLE', 'LISTENING', 'TRANSCRIBING', 'PROCESSING', 'RESEARCHING', 'SPEAKING', 'EXECUTING', 'APPROVAL_REQUIRED', 'ERROR', 'DISCONNECTED'];
/* glow = the reference's per-state stop colour; idle = thin rings + flat wave; research = the 30 degree ring turn of "Researching" */
export const LOOK = {
  IDLE: { glow: '#acb1bb', idle: true },
  LISTENING: { glow: '#a9bce9' },
  TRANSCRIBING: { glow: '#a9bce9' },
  PROCESSING: { glow: '#8975db', research: true },
  RESEARCHING: { glow: '#8975db', research: true },
  SPEAKING: { glow: '#a9bce9' },
  EXECUTING: { glow: '#75b69d' },
  APPROVAL_REQUIRED: { glow: '#b7c9e8', idle: true },
  ERROR: { glow: '#c98585', idle: true },
  DISCONNECTED: { glow: '#535966', idle: true },
};
export function node(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}
/** the instrument ring: three dashed circles and 72 ticks (every sixth one long and brighter) */
export function drawReticle(g) {
  g.replaceChildren();
  for (const r of [128, 113, 98]) node('circle', { cx: 170, cy: 137, r, stroke: '#535966', 'stroke-opacity': 0.25, 'stroke-width': 0.7, fill: 'none', 'stroke-dasharray': '2 5' }, g);
  for (let i = 0; i < 72; i++) {
    const a = i * Math.PI / 36, r = i % 6 === 0 ? 127 : 122;
    node('line', { x1: 170 + Math.cos(a) * 119, y1: 137 + Math.sin(a) * 119, x2: 170 + Math.cos(a) * r, y2: 137 + Math.sin(a) * r, stroke: '#b6bfcd', 'stroke-opacity': i % 6 === 0 ? 0.6 : 0.18, 'stroke-width': 0.8 }, g);
  }
}
const BARS = 37;
/** the reference's resting bar height for bar i (speaking/listening look) */
export const restH = (i) => 4 + Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.22)) * 29;
/** rings + waveform for one state. el = { rings, wave, glowcolor } */
export function drawState(el, state) {
  const L = LOOK[state] || LOOK.IDLE;
  el.glowcolor.setAttribute('stop-color', L.glow);
  el.rings.replaceChildren(); el.wave.replaceChildren();
  for (let i = 0; i < 5; i++) {
    node('ellipse', { cx: 170, cy: 137, rx: 70 + i * 6, ry: 31 + i * 5, transform: `rotate(${i * 35 + (L.research ? 30 : 0)} 170 137)`, fill: 'none', stroke: 'url(#metal)', 'stroke-width': L.idle ? 3 : 5 }, el.rings);
  }
  for (let i = 0; i < BARS; i++) {
    const h = L.idle ? 2 : restH(i);
    node('rect', { x: 78 + i * 5, y: 255 - h / 2, width: 2.5, height: h, rx: 1.25, fill: '#c4d0e6', opacity: 0.35 + 0.65 * Math.abs(Math.cos(i * 0.23)), style: `--i:${i}` }, el.wave);
  }
}
/** real audio levels (0..1 each, any count) -> bar heights, clamped inside the approved canvas (max 33 px, the reference's tallest) */
export function setLevels(el, levels) {
  const rects = el.wave.children, n = rects.length;
  if (!n || !levels || !levels.length) return;
  for (let i = 0; i < n; i++) {
    const v = Math.max(0, Math.min(1, levels[Math.floor(i * levels.length / n)] || 0));
    const h = 2 + v * 31;
    rects[i].setAttribute('height', h.toFixed(1)); rects[i].setAttribute('y', (255 - h / 2).toFixed(1));
  }
}
