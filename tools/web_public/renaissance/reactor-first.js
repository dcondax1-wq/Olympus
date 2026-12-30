/* THE FIRST CORE, October 6: the owner's very first JARVIS home, from its own recovered code (the same circles, dashes and speeds): a ball of light in dashed
 * rings. mountFirst(box, {still}) answers like jarvis/core-visual.js: setState, setLevel, setStats, hold, destroy, stats. Look: jarvis-reactor.css, "THE FIRST".
 * No WebGL, no picture files. The computer's numbers are not on this ring: they are the four round gauges (reactor-panels.js) and the line under the name. */
const RINGS = `<svg viewBox="0 0 400 400" fill="none" stroke="currentColor" aria-hidden="true"><circle cx="200" cy="200" r="190" stroke-opacity=".25"/><g class="r1"><circle cx="200" cy="200" r="178" stroke-width="3" stroke-dasharray="60 24 8 24"/></g>
<g class="r2"><circle cx="200" cy="200" r="154" stroke-width="2" stroke-dasharray="2 10"/><circle cx="200" cy="200" r="140" stroke-width="5" stroke-dasharray="90 70" stroke-opacity=".7"/></g><g class="r3"><circle cx="200" cy="200" r="118" stroke-width="1.5" stroke-dasharray="14 8"/></g></svg><div class="ball"></div>`;
export function mountFirst(box, o = {}) {
  const e = document.createElement('div'); let level = 0, state = 'idle'; e.className = 'rx-first'; e.dataset.s = state; e.innerHTML = RINGS; if (o.still) e.classList.add('rest'); box.append(e);
  return { setState(s) { state = s; e.dataset.s = s; }, setLevel(v) { level = Math.max(0, Math.min(1, +v || 0)); e.style.setProperty('--l', level.toFixed(2)); }, setStats() {}, hold(on) { if (!o.still) e.classList.toggle('rest', !!on); }, destroy() { e.remove(); }, stats: () => ({ state, level, design: 'first', three: 'on', svg: true }) };
}
