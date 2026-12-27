// 01 Olympus overview: the condition of the whole operation as one line, then each part with its own light, last sign of life and way in.
import { h, s, hub, ops, site, pcPost, T, ago, dDay, n0, pl, src, sec, lead, light, cols, peek, range, href, today, plus, phone, bytes, plain, chore } from './ops-kit.js';

async function parts() {
  const [H, A, S, J, R, home, off, post, C] = await Promise.all([ops('history'), ops('auto'), ops('sources'), ops('jarvis'), ops('research'), site('home.json'), site('pc_off.json'), pcPost(), ops('health')]);
  const p = [], day = today(), planned = !!off && (off.days || []).includes(day);
  const pt = post ? T((post.reporter && post.reporter.t) || post.t) : home && home.live && home.live.pc ? T(home.live.pc.t) : null, fresh = pt && Date.now() - pt < 20 * 60e3;
  p.push({ id: 'pc', n: 'Trading PC', st: fresh ? 'ok' : planned ? 'off' : 'warn', say: fresh ? 'Reporting' : planned ? 'Off, your choice' : 'Silent', x: pt ? 'Last report ' + ago(pt) : 'No report in the last 12 hours', at: pt, f: 'From the PC\'s own status post', to: '../../bots.html' });
  const N = A && A.night, bad = N ? N.steps.filter((x) => !x.ok) : [], nt = N && T(N.finished);
  p.push({ id: 'night', n: 'Night work', st: !N ? 'none' : bad.length ? 'warn' : Date.now() - nt < 30 * 36e5 ? 'ok' : 'warn', say: N ? (bad.length ? `${bad.length} of ${N.steps.length} steps failed` : `All ${N.steps.length} steps worked`) : 'Unknown', x: nt ? 'Finished ' + ago(nt) : '', at: nt, f: 'From the night work', hub: 'automation' });
  const b = S && S.bars, bs = b ? b.files.filter((f) => f.status !== 'green') : [];
  p.push({ id: 'data', n: 'Price data', st: !b ? 'none' : b.status === 'green' ? 'ok' : b.status === 'red' ? 'bad' : 'warn', say: bs.length ? `${bs.length} of ${b.files.length} bar files need a look` : 'Every bar file is clean', x: b ? 'Bars to ' + dDay(b.to) : '', at: b && b.built, f: 'From the price file check', hub: 'data-health' });
  const wrong = S ? S.facts.filter((f) => !f.same).length : 0;
  p.push({ id: 'facts', n: 'Do the files agree', st: !S ? 'none' : wrong ? 'warn' : 'ok', say: wrong ? `${pl(wrong, 'old number')} still on file` : 'They agree', x: S ? 'Account numbers compared with the Board' : '', at: S && S.at, f: '', hub: 'data-health' });
  const e = J && J.exam && J.exam.script;
  p.push({ id: 'jarvis', n: 'JARVIS', st: e ? (e[0] / e[1] < 0.6 ? 'warn' : 'ok') : 'none', say: e ? `${e[0]} of ${e[1]} right on new questions` : 'Not tested', x: 'His last exam', at: J && J.exam_day, f: 'docs/JARVIS_PROOF.md', hub: 'jarvis-performance' });
  const c = R && R.counts;
  p.push({ id: 'research', n: 'Research', st: 'ok', say: c ? `${c.kept} ideas kept, ${c.rejected} dropped` : 'Unknown', x: c ? `${c.testing} still in test` : '', at: R && R.counts_at, f: 'From the research list', hub: 'research-hq' });
  p.push({ id: 'site', n: 'This app', st: 'ok', say: C ? `${n0(C.files)} files, ${bytes(C.bytes)}` : 'Unknown', x: C ? `${n0(C.tests)} test files guard it` : '', at: C && C.at, f: 'Counted in the site folder', hub: 'system-health' });
  return { p, H, A, planned, fresh };
}
const go = (ctx, x) => (x.hub ? () => (ctx.go ? ctx.go(x.hub) : null) : null);

export default hub('olympus-overview', 'Olympus overview', 'olympus', 'overview', async (el, ctx) => {
  const { p, H, A } = await parts(), R = range(ctx), need = p.filter((x) => x.st === 'warn' || x.st === 'bad');
  el.append(lead(need.length ? `${p.length - need.length} of ${p.length} parts are fine. ${need.length === 1 ? 'One needs' : need.length + ' need'} a look.` : `All ${p.length} parts are fine.`,
    need.length ? need.map((x) => x.n).join(', ') : 'Nothing is waiting for you here.'));
  // the spine: every part on one line, in the order information flows, its light on the line
  el.append(h('ol.ox-spine', p.map((x) => h('li', { data: { s: x.st } }, light(x.st), h('button.ox-part', { type: 'button', onclick: go(ctx, x) || (() => { location.href = href('renaissance/bots.html'); }) },
    h('span.ox-pn', x.n), h('b', x.say), h('small', [x.x, x.f].filter(Boolean).join('. ')))))));
  if (H) {
    const all = H.days.filter((d) => R.has(d.d)), list = all.length ? all : H.days, tot = list.reduce((a, d) => a + d.n, 0), top = list.reduce((a, d) => (d.n > a.n ? d : a), list[0]);
    const sum = {}; for (const d of list) for (const k in d.a) sum[k] = (sum[k] || 0) + d.a[k];
    const rank = H.areas.map(([k, n]) => [n, sum[k] || 0]).sort((a, b) => b[1] - a[1]);
    el.append(sec('Work done', `${dDay(list[0].d)} to ${dDay(list[list.length - 1].d)}`,
      h('p.ox-big', n0(tot), h('small', 'saved changes')), h('div.ox-frame', cols(list.map((d) => d.n), { h: 34, on: (i) => list[i] === top })),
      h('p.ox-sub', `Busiest day: ${dDay(top.d)}, ${n0(top.n)} changes.`),
      h('dl.ox-split', rank.slice(0, 5).map(([n, v]) => [h('dt', n), h('dd', h('i', { style: { width: (v / (rank[0][1] || 1)) * 100 + '%' } }), h('span', n0(v)))])),
      src('recorded', 'the repository\'s history', H.at, 'A saved change counts once, for the area most of its files sit in. More changes is more work, not better work.')));
    const last = H.days.slice(-3).reverse();
    el.append(sec('Finished lately', null, h('div.ox-rows', last.flatMap((d) => d.s.filter((x) => !chore(x[1])).slice(0, 3).map(([, t]) => h('p.ox-row', h('time', dDay(d.d)), h('span', plain(t)))))), src('recorded', 'the repository\'s history', H.at)));
  }
  if (A && A.forward.length) {
    const t = A.forward.reduce((a, x) => a + x.t, 0);
    el.append(sec('Running now', null, h('p.ox-p', `${pl(A.forward.length, 'strategy', 'strategies')} on paper with frozen rules. ${pl(t, 'paper trade')} so far; each needs 40 before a decision.`), src('recorded', 'research/foundry forward tests', A.at)));
  }
}, async (el) => {
  const { p } = await parts(), ok = p.filter((x) => x.st !== 'warn' && x.st !== 'bad').length, w = p.find((x) => x.st === 'bad' || x.st === 'warn');
  peek(el, 'olympus', `${ok} of ${p.length} fine`, w ? `${w.n}: ${w.say.toLowerCase()}` : 'Nothing needs a look', h('div.ox-lamps', p.map((x) => light(x.st, x.n))));
}, true);
