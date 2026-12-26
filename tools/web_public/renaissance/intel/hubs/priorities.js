// Hub 67, PRIORITIES (lane d-mind): 100 points, every part shown. A pin of his always wins; "Not today" hides it until tomorrow. This phone only.
import { priorities, WEIGHTS, PART_WORDS } from '../judge.js';
import { P, plural } from '../mind.js';
import { mindPrefs, saveMind } from '../briefs.js';
import { h, clear, lead, head, kv, evidence, world, link } from '../mindui.js';

export default {
  id: 'priorities', range: false,
  async preview(el, core) { const W = await world(core), l = priorities(W, W.prefs); el.append(h('div', 'mi mi-pv', h('b', '', l[0] ? l[0].title : 'Nothing asks for you'), h('small', '', l[0] ? (l[0].pinned ? 'You pinned it' : l[0].why) : 'Add tasks with a day or a goal'))); },
  async mount(el, ctx) {
    const W = await world(ctx.core), root = h('div', 'mi'); clear(el).append(root); this.root = root; let pr = mindPrefs(), all = 12;
    const headBox = h('div'), ol = h('ol', 'mi-pr'), foot = h('div'); root.append(headBox, ol, foot);
    const change = (f) => { f(pr); saveMind(pr); W.prefs = pr; draw(); };
    const btn = (t, f, on) => { const b = h('button', 'mi-btn', t); b.type = 'button'; if (on) b.dataset.on = ''; b.addEventListener('click', f); return b; };
    function draw(openId) {
      const l = priorities(W, pr), hid = Object.values(pr.snooze).filter((d) => d > W.today).length; clear(headBox); clear(ol); clear(foot);
      headBox.append(lead(l.length ? 'Start here' : 'Nothing asks for you', l.length ? `${plural(l.length, 'thing')} ranked by deadline, money, what waits on it, your goals and how quick it is. Tap one to see its points.` : 'Tasks with a day, a priority or a goal show up here.'));
      for (const x of l.slice(0, all)) {
        const bar = h('span', 'mi-parts', x.parts.map((p) => { const i = h('i'); i.style.width = `${p.pts}%`; return i; })); bar.setAttribute('aria-hidden', 'true');
        const pts = kv(x.parts.map((p) => [PART_WORDS[p.k], `${p.pts} of ${p.max}`]), 'mi-pts'); [...pts.querySelectorAll('dt')].forEach((d, i) => d.append(h('small', '', x.parts[i].why)));
        const pinned = !!pr.pins[x.id], d = h('details', '', h('summary', '', h('span', 'mi-t', x.title), h('span', 'pt', x.pinned ? 'Pinned' : x.score), h('span', 'mi-s', x.why.replace(/^./, (c) => c.toUpperCase())), bar), pts, kv([['Why now', x.about], ['Needs', x.needs], ['Effort', x.effort.replace(/^./, (c) => c.toUpperCase())], ['Unsure', x.unsure]]), evidence(x.evidence), h('div', 'mi-acts', btn(pinned ? 'Unpin' : 'Pin to the top', () => change((p) => { if (pinned) delete p.pins[x.id]; else p.pins[x.id] = 1; }), pinned), btn('Not today', () => change((p) => { p.snooze[x.id] = P.addDays(W.today, 1); })), x.href ? link('Open it', x.href, 'mi-btn') : null)); d.style.paddingBottom = '4px'; d.open = x.id === openId; ol.append(h('li', '', d));
      }
      if (l.length > all) foot.append(btn(`Show ${Math.min(20, l.length - all)} more`, () => { all += 20; draw(); }));
      if (hid) foot.append(h('div', 'mi-acts', btn(`Bring back ${plural(hid, 'hidden thing')}`, () => change((p) => { p.snooze = {}; }))));
      const w = h('details', '', h('summary', 'mi-link', 'Change what counts most')); for (const k of Object.keys(WEIGHTS)) { const i = h('input'), v = h('b', '', pr.weights[k] ?? WEIGHTS[k]); i.type = 'range'; i.min = 0; i.max = 50; i.step = 5; i.value = pr.weights[k] ?? WEIGHTS[k]; i.setAttribute('aria-label', PART_WORDS[k]); i.addEventListener('input', () => { v.textContent = i.value; }); i.addEventListener('change', () => { pr.weights[k] = +i.value; saveMind(pr); W.prefs = pr; const y = scrollY; draw(); foot.querySelector('details').open = true; scrollTo(0, y); }); w.append(h('div', 'mi-w', h('span', '', PART_WORDS[k]), v, i)); }
      w.append(h('div', 'mi-acts', btn('Back to the usual', () => change((p) => { p.weights = {}; })))); foot.append(...head('Your say'), h('p', 'mi-s', 'A pin always comes first, and so does a task you put in today\u2019s top 3.'), w);
    }
    draw();
  },
  unmount() { if (this.root) this.root.remove(); },
};
