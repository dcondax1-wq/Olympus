// 08 Cost center: a receipt. What Olympus has really cost, what runs for free and why, what nobody has written down yet, and your own lines.
import { h, add, hub, ops, phone, own, usd, dDay, src, sec, lead, peek, pl, T, today, dayET } from './ops-kit.js';
const mid = (r) => (r.lo + r.hi) / 2;
const mine = () => own.get('costs', []);
export default hub('costs', 'Cost center', 'olympus', 'receipt', async (el) => {
  const [C, P] = await Promise.all([ops('cost'), ops('health')]), t = C.total, funded = C.evals.filter((e) => e.stage === 'funded').length;
  const box = h('div'), draw = () => {
    const m = mine(), mo = m.reduce((a, x) => a + x.usd, 0), known = new Set(m.map((x) => x.n));
    box.replaceChildren(lead(`${usd(t.lo)} to ${usd(t.hi)} spent on tests, ${mo ? usd(mo) + ' a month to run it' : 'monthly bills not on file'}`, `${C.evals.length} account tests bought, ${funded} passed. So one funded account has cost ${usd(t.lo / Math.max(1, funded))} to ${usd(t.hi / Math.max(1, funded))}.`),
      h('div.ox-receipt', h('h3', 'Account tests, paid once'), C.evals.map((e) => h('p', h('span', e.n, h('small', `${e.plan}, ${e.d.length > 7 ? dDay(e.d) : 'Nov'}, ${e.stage === 'funded' ? 'funded' : 'still a test'}`)), h('b', e.lo === e.hi ? usd(e.usd, 2) : `${usd(e.lo)} or ${usd(e.hi)}`))),
        h('p.ox-sum', h('span', 'Together'), h('b', `${usd(t.lo, 2)} to ${usd(t.hi, 2)}`)), src('recorded', 'nq/roi_ledger.json, your real prices', C.updated, t.note),
        h('h3', 'Every month'), m.map((x, i) => h('p', h('span', x.n, h('small', 'Your own line')), h('b', usd(x.usd, 2)), h('button.ox-x', { type: 'button', 'aria-label': 'Remove ' + x.n, onclick: () => { const l = mine(); l.splice(i, 1); own.set('costs', l); draw(); } }, '×'))),
        C.run.map((x) => h('p', h('span', x.n, h('small', `${x.who}. ${x.limit}`)), h('b', '$0'))), C.unknown.filter((x) => !known.has(x.n)).map((x) => h('p.is-q', h('span', x.n, h('small', x.why)), h('button.ox-btn', { type: 'button', onclick: () => { name.value = x.n; amt.focus(); } }, 'Add'))),
        h('p.ox-sum', h('span', 'Known each month'), h('b', usd(mo, 2))), src('recorded', 'docs/DATA_FLOW.md, docs/JARVIS_FULL.md', C.at)),
      form, mo ? sec('What that means', null, h('p.ox-p', `${usd(mo * 12)} a year. At the first payout size of $250 (80% is yours, $200), it takes ${Math.ceil(mo / 200)} a month to carry it.`), src('estimate', 'your lines and MFFU\'s 80% split', Date.now())) : null || '',
      sec('Where money may be wasted', null, h('div.ox-rows', waste(C, m).map((w) => h('div.ox-lim', h('b', w[0]), h('p.ox-p', w[1]))))));
  };
  const name = h('input', { type: 'text', placeholder: 'What', 'aria-label': 'What it is', maxlength: 40 }), amt = h('input', { type: 'number', inputmode: 'decimal', min: 0, step: '0.01', placeholder: '$ a month', 'aria-label': 'Dollars a month' });
  const form = h('form.ox-form', { onsubmit: (e) => { e.preventDefault(); const u = +amt.value; if (!name.value.trim() || !(u >= 0) || amt.value === '') return; own.set('costs', mine().concat({ n: name.value.trim().slice(0, 40), usd: Math.round(u * 100) / 100, d: today() })); name.value = ''; amt.value = ''; draw(); } }, h('p.ox-k', 'Add a monthly cost. It stays on this phone.'), name, amt, h('button.ox-btn.is-main', 'Add'));
  draw(); el.append(box);
}, async (el) => { const C = await ops('cost'), m = mine().reduce((a, x) => a + x.usd, 0); peek(el, 'olympus', `${usd(C.total.lo)} to ${usd(C.total.hi)}`, `spent on ${C.evals.length} account tests. ${m ? usd(m) + ' a month to run it' : 'Add your monthly bills'}`); });
function waste(C, m) {
  const out = [], seen = {}; for (const x of m) { const k = x.n.toLowerCase().split(' ')[0]; if (seen[k]) out.push(['Paid twice?', `${seen[k]} and ${x.n} sound like the same service.`]); seen[k] = x.n; }
  const open = C.evals.filter((e) => e.stage !== 'funded'); out.push([`${usd(open.reduce((a, e) => a + e.lo, 0))} sits in ${pl(open.length, 'unfinished test')}`, 'MFFU closes an account after 7 days without a trade. A closed test is money gone, so the keep-alive trades protect this.']);
  out.push(['Nothing free is near a paid limit', 'Every running service is on a free plan, and no paid service may be added without your yes.']); return out;
}
