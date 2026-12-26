/* THE SAMPLE PART: copy this file, rename it, change id. It shows everything the contract offers (README.md). It is not in the planner. */
export default {
  id: 'sample', title: 'Sample part', line: 'Shows how a part is built', slots: ['today-mid', 'week-top'], order: 50,

  /** el is yours alone and stays the same element for as long as the part lives: draw once here, keep what you need on el or in a Map by api.slot */
  mount(el, api) {
    const { h, wcPanel, wcBtn } = api.ui, box = api.store('sample', { taps: 0, note: '' });
    const n = h('b'), left = h('p', { class: 'wc-meta' }), inp = h('input', { type: 'text', 'aria-label': 'A note', placeholder: 'A note that survives every redraw', value: box.get().note, maxlength: '80' });
    const p = wcPanel({ icon: 'layers', title: 'Sample part', side: api.slot });
    p.append(left, h('div', { class: 'form' }, inp), h('div', { class: 'plx-btns' }, wcBtn('Count a tap', () => box.set((s) => ({ ...s, taps: s.taps + 1 })), 'soft'), wcBtn('Open its page', () => api.go('x/sample'), 'ghost')), n);
    inp.addEventListener('input', () => box.set((s) => ({ ...s, note: inp.value })));
    const taps = (s) => { n.textContent = `${s.taps} tap${s.taps === 1 ? '' : 's'} counted`; }; taps(box.get());
    api.signal.addEventListener('abort', box.on(taps), { once: true });   // the store tells you, also when another tab or a restore wrote it
    el.append(p); el.left = left; this.update(api);
  },

  /** the planner redrew (a task ticked, a day changed): read api.ui.A again and touch only what changed */
  update(api) {
    const { A, now } = api.ui, T = now().day, k = A.tasks.filter((t) => api.C.isToday(t, T)).length;
    api.el.left.textContent = `${k} open task${k === 1 ? '' : 's'} for today, read from the planner.`;
  },

  unmount() { /* timers from api.every, listeners on api.signal and api.bus stop by themselves */ },

  /** the full page: planner.html#x/sample and #x/sample/anything (api.path = 'anything') */
  page(el, api) {
    const { h, wcPanel, wcBtn } = api.ui, box = api.store('sample', { taps: 0, note: '' }), p = wcPanel({ icon: 'layers', title: api.path ? 'You asked for ' + api.path : 'A page of its own' });
    p.append(h('p', { class: 'plx-lead', text: `The same store: ${box.get().taps} taps, note "${box.get().note || 'none'}".` }), h('div', { class: 'plx-btns' }, wcBtn('Deeper', () => api.go('x/sample/deeper')), wcBtn('Ask something', () => api.sheet({ title: 'A sheet', build: (b, close) => b.append(h('p', { class: 'lead', text: 'The planner\'s own sheet.' }), wcBtn('Done', close)) }), 'soft')));
    el.append(p);
  },
};
