// 05 Data health: can the numbers be trusted? Every file as a dot by age, the places where two files disagree about the same fact, and the
// bar files one by one.
import { where } from './_names.js?v=1';
import { h, s, hub, ops, T, ago, dDay, n0, pl, src, sec, lead, light, chips, search, more, peek, usd, bytes, span } from './ops-kit.js';
const RUN = { nightly: 'Every night', pc: 'From the PC', publish: 'At each publish', hand: 'By hand', never: 'Nothing refreshes it' };
const limit = { nightly: 36, pc: 36, publish: 24 * 7, hand: null, never: 0 };
const state = (r) => (r[3] === 'never' ? 'bad' : !r[1] ? 'none' : limit[r[3]] && Date.now() - T(r[1]) > limit[r[3]] * 36e5 ? 'warn' : 'ok');
const when = (t) => (typeof t === 'string' && !/^\d{4}/.test(t) ? t : dDay(t));
/** the checker's shorthand in plain words (q-charts 12-26) */
const plain = (t) => String(t || '').replace(/(\d+) session\(s\)/g, (_, n) => `${n} session${n === '1' ? '' : 's'}`).replace(/^clean: last 30 sessions complete, no duplicates$/, 'clean, the last 30 sessions are complete')
  .replace('NQ 5m vs NQ 1m resampled', 'The 5-minute bars against the 1-minute bars').replace("NQ 5m vs the PC's chart bars", "The 5-minute bars against the PC's own chart").replace('NQ 5m vs branch pc-data', "The 5-minute bars against the PC's nightly copy")
  .replace(/branch pc-data not fetched \/ not there yet/, 'the PC has not sent that copy yet').replace(/closes differ by more than 1 tick/g, 'closes differ by more than 1 tick').replace(/ pts\b/g, ' points').replace(/ \(the PC's old-contract bars[^)]*\)/, '');
export default hub('data-health', 'Data health', 'olympus', 'data', async (el) => {
  const S = await ops('sources'), rows = S.rows.map((r) => ({ r, st: state(r), age: r[1] ? Math.max(0.02, (Date.now() - T(r[1])) / 36e5) : null })), by = (x) => rows.filter((q) => q.st === x).length, wrong = S.facts.filter((f) => !f.same);
  el.append(lead(wrong.length ? `${pl(wrong.length, 'old account number')} still on file` : by('warn') ? `${pl(by('warn'), 'file')} older than planned` : 'The files are fresh and agree',
    `${by('ok')} files on time, ${by('warn')} late, ${by('bad')} that nothing refreshes, ${by('none')} with no date inside.`));
  // where two files disagree
  if (S.facts.length) el.append(sec('Same fact, two files', 'The Board is the newest word from your PC', h('div.ox-clash', S.facts.map((f) => h('div', { data: { s: f.same ? 'ok' : 'warn' } }, h('p', f.what), h('div', h('b', usd(f.a)), h('small', 'Board, ' + when(f.ta))), h('div', h('b', h(f.same ? 'span' : 's', usd(f.b))), h('small', `${where(f.fb)}, ${when(f.tb)}`)), h('i', f.same ? 'agree' : usd(Math.abs(f.a - f.b)) + ' off')))),
    src('recorded', 'board/board.json against the others', S.at, 'The older file is not wrong for its day. It was never updated, so any page that reads it shows an old number.')));
  // the spectrum: every dated file by age on a log line
  const L = Math.log(24 * 90 / 0.5), pos = (a) => Math.max(0, Math.min(1, Math.log(Math.max(0.5, a) / 0.5) / L)), lanes = ['nightly', 'pc', 'publish', 'hand', 'never'];
  const info = h('p.ox-pick', { 'aria-live': 'polite' }, 'Tap a dot to see the file.');
  const plot = h('div.ox-spec', lanes.map((k) => { const l = rows.filter((x) => x.r[3] === k && x.age != null); const seen = {};
    return h('div', h('span', RUN[k], h('small', pl(l.length, 'file'))), h('div.ox-lane', l.map((x) => { const p = Math.round(pos(x.age) * 60), n = (seen[p] = (seen[p] || 0) + 1); return h('i', { data: { s: x.st }, style: { left: (p / 60) * 100 + '%', top: 50 + (n % 2 ? 1 : -1) * Math.floor(n / 2) * 13 + '%' } }); }))); }),
    h('div.ox-axis', [['1 h', 1], ['1 day', 24], ['1 week', 168], ['1 month', 720]].map(([t, a]) => h('span', { style: { left: pos(a) * 100 + '%' } }, t))));
  plot.querySelectorAll('.ox-lane').forEach((ln, i) => ln.addEventListener('click', (e) => { const r = ln.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, l = rows.filter((q) => q.r[3] === lanes[i] && q.age != null).sort((a, b) => Math.abs(pos(a.age) - x) - Math.abs(pos(b.age) - x)); if (l[0]) info.replaceChildren(h('b', l[0].r[0]), ` ${ago(l[0].r[1])}, ${bytes(l[0].r[2])}, read by ${pl(l[0].r[5], 'page')}. Made by ${l[0].r[4] || 'hand'}.`); }));
  el.append(sec('Age of every file', 'New on the left, old on the right', plot, info, src('recorded', 'the date inside each file', S.at)));
  const B = S.bars; if (B && B.files.length) el.append(sec('Price bars', `${B.files.length} files to ${dDay(B.to)}`, h('div.ox-bars', B.files.map((f) => h('details', h('summary', light(f.status === 'green' ? 'ok' : f.status === 'red' ? 'bad' : 'warn'), h('b', f.file.replace('.csv', '').replace('_', ' ')), h('span', plain(f.say) || 'clean')), h('p.ox-p', `${n0(f.rows)} bars, the last on ${f.last}. ${pl(f.dups || 0, 'double')}, ${pl(f.bad_ohlc || 0, 'broken bar')}, ${pl(f.miss || 0, 'missing session')}, ${pl(f.gap_sessions || 0, 'session')} with holes.`)))),
    h('div.ox-rows', (B.cross || []).map((c) => h('p.ox-row', light(c.status === 'green' ? 'ok' : c.status === 'grey' ? 'none' : 'warn'), h('span', h('b', plain(c.what) + '. '), plain(c.say))))), src('tested', 'nq/data_health.json', B.built)));
  // the list
  let k = 'warn', q = ''; const box = h('div'), draw = () => box.replaceChildren(more(rows.filter((x) => (k === 'all' || x.st === k) && x.r[0].toLowerCase().includes(q.toLowerCase())).sort((a, b) => (b.age || 0) - (a.age || 0)), (x) => h('details.ox-ev', h('summary', light(x.st), h('span', x.r[0])), h('div', h('p.ox-p', `${x.r[1] ? ago(x.r[1]) : 'No date inside'}. ${RUN[x.r[3]]}. ${bytes(x.r[2])}, read by ${pl(x.r[5], 'page')}.`), h('p.ox-src', 'Made by ' + (x.r[4] || 'hand')))), 10));
  if (!by('warn')) k = 'all'; draw();
  el.append(sec('Look one up', null, search('File name', (v) => { q = v; draw(); }), chips([['warn', 'Late', by('warn')], ['bad', 'Never refreshed', by('bad')], ['none', 'No date', by('none')], ['ok', 'On time', by('ok')], ['all', 'All', rows.length]], k, (v) => { k = v; draw(); }), box, src('recorded', 'docs/DATA_FLOW.md', S.at, 'Late = older than 36 hours for a nightly or PC file, 7 days for one made at publish.')));
  if (S.dup.length) el.append(sec('Doubles', null, h('p.ox-p', S.dup.map((d) => d.join(' = ')).join('. '))));
}, async (el) => { const S = await ops('sources'), w = S.facts.filter((f) => !f.same).length, c = { ok: 0, warn: 0, bad: 0, none: 0 }; for (const r of S.rows) c[state(r)]++; peek(el, 'olympus', w ? `${w} numbers disagree` : `${c.ok} files on time`, `${c.warn} late, ${c.bad} never refreshed`, h('div.ox-stack', ['ok', 'warn', 'bad', 'none'].map((k) => h('i', { data: { s: k }, style: { 'flex-grow': c[k] } })))); });
