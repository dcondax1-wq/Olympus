// Hub 66, BOTTLENECKS (lane d-mind): one pipe down the page. Where it is narrow, work is held up.
import { bottlenecks } from '../judge.js';
import { plural } from '../mind.js';
import { h, s, clear, lead, kv, evidence, world, link } from '../mindui.js';

const pipe = (pinch) => { const w = 26 * (1 - pinch) + 3; return s('svg', { viewBox: '0 0 64 100', preserveAspectRatio: 'none', 'aria-hidden': 'true' }, s('path', { d: `M4 0C4 16 ${32 - w} 14 ${32 - w} 30L${32 - w} 52C${32 - w} 74 4 78 4 100L60 100C60 78 ${32 + w} 74 ${32 + w} 52L${32 + w} 30C${32 + w} 14 60 16 60 0Z` })); };
export default {
  id: 'bottlenecks', range: false,
  async preview(el, core) { const l = bottlenecks(await world(core)).filter((x) => !x.chosen); el.append(h('div', 'mi mi-pv', h('b', '', l[0] ? l[0].title : 'Nothing is stuck'), h('small', '', l[0] ? l[0].next : 'Work is flowing'))); },
  async mount(el, ctx) {
    const W = await world(ctx.core), l = bottlenecks(W), root = h('div', 'mi'), top = Math.max(1, ...l.map((x) => x.score)); clear(el).append(root); this.root = root; const real = l.filter((x) => !x.chosen);
    root.append(lead(real.length ? `${plural(real.length, 'thing')} ${real.length === 1 ? 'slows' : 'slow'} you down` : 'Nothing is stuck', real.length ? 'The narrower the pipe, the more it holds back: how long it waits, times how much waits on it.' : 'Nothing on file is waiting, moved again and again, or blocked.'));
    const ol = h('ol', 'mi-pipe'); root.append(ol);
    for (const x of l) { const li = h('li', '', pipe(x.chosen ? 0.12 : 0.15 + 0.8 * (x.score / top)), h('div', 'bd', h('p', 'mi-t', x.title), h('p', 'mi-s', x.why), h('details', '', h('summary', 'mi-link', x.next), kv([['Waiting', x.chosen ? 'Your own choice' : x.days ? plural(x.days, 'day') : 'Not dated'], ['Effort', String(x.effort).replace(/^./, (c) => c.toUpperCase())], ['Unsure', x.unsure]]), evidence(x.evidence), link('Open it', x.href, 'mi-btn')))); if (x.chosen) li.dataset.chosen = ''; ol.append(li); }
    if (!W.me.any) root.append(h('p', 'mi-s', 'Your Planner is empty on this phone, so only trading and Olympus are read here.'), h('div', 'mi-acts', link('Open the Planner', 'planner.html', 'mi-btn is-main')));
  },
  unmount() { if (this.root) this.root.remove(); },
};
