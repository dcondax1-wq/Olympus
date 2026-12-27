/* MEME COIN LAB, the page. One scroll. Reads data/*.json (memelab/desk_build.py), sends nothing. Every result number on screen comes from those files. */
import { field } from './field.js?v=1';
import { score } from './score.js?v=1';

const FILES = ['money', 'field', 'check', 'tests', 'attention', 'paper', 'house', 'sources'], D = {};
const NAV = [['money', 'Money'], ['field', 'Coins'], ['check', 'Checker'], ['rules', 'Rules'], ['paper', 'Paper'], ['plan', 'Plan']];
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const $ = q => document.querySelector(q);
function h(tag, cls, ...kids) { const e = document.createElement(tag); if (cls) e.className = cls; for (const k of kids.flat()) if (k !== null && k !== undefined && k !== false) e.append(k); return e; }   // strings go in as text, never as HTML
const isN = v => typeof v === 'number' && Number.isFinite(v);
const usd = (v, sign) => { if (!isN(v)) return '–'; const a = Math.abs(v), t = a < .005 ? '0' : a < 10 ? a.toFixed(2) : Math.round(a).toLocaleString('en-US'); return (v < 0 && a >= .005 ? '-' : sign && a >= .005 ? '+' : '') + '$' + t; };
const int = v => isN(v) ? Math.round(v).toLocaleString('en-US') : '–';
const pct = v => isN(v) ? Math.round(v * 100) + '%' : '–';
const day = (s, year) => new Date(s * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric', ...(year ? { year: 'numeric' } : {}), timeZone: 'America/New_York' });
function when(v) {                       // epoch seconds, or a date in words
  if (isN(v)) return new Date(v * 1000).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }) + ' New York';
  if (typeof v !== 'string') return null;
  if (/^\d{4}-\d\d-\d\d$/.test(v)) return new Date(v + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' });
  const t = Date.parse(/[zZ]|[+-]\d\d:?\d\d$/.test(v) ? v : v.replace(' ', 'T') + 'Z'); return Number.isFinite(t) ? when(t / 1000) : v;
}
const on = x => !!(x && x.connected);
const nil = (what, x) => h('div', 'empty', h('b', '', what + ': not connected yet'), h('p', '', 'Needs ' + ((x && x.needs) || 'its result file') + '.'));
const sec = (id, title, note, ...kids) => { const s = h('section', 'sec', h('div', 'ch', h('h2', '', title), note && h('p', '', note)), ...kids); s.id = id; return s; };
const fold = (title, ...kids) => h('details', 'fold', h('summary', '', title), h('div', 'fb', ...kids));
const kv = rows => h('dl', 'kv', rows.filter(Boolean).map(([a, b]) => h('div', '', h('dt', '', a), h('dd', '', b))));
const of = (k, n) => int(k) + ' of ' + int(n);

/* ---- 1. the answer */
function survived() { const t = D.tests; if (!on(t)) return null; return t.passed ? t.rows.filter(r => r.verdict !== 'NOT PROVEN' && r.verdict !== 'LOSES' && r.killed !== 'killed').length : 0; }
function answer() {
  const m = D.money, t = D.tests, s = survived(), box = h('section', 'hero'); box.id = 'answer';
  const dayRow = k => k && k.rows.find(r => r.after_s === 86400), born = on(m) ? m.kinds.filter(k => k.births && dayRow(k) && k.id !== 'graduated') : [];
  const med = born.map(k => dayRow(k).median), lo = Math.min(...med), hi = Math.max(...med), back = usd(lo) === usd(hi) ? usd(lo) : usd(lo) + ' to ' + usd(hi);
  const rules = s === null ? null : (s ? of(s, t.tested) : 'None of the ' + t.tested) + ' tested rules survived';
  const coins = born.length ? 'the middle ' + usd(m.usd) + ' in a brand-new coin became ' + back + ' in a day' : null;
  const line = rules && coins ? rules + ', and ' + coins + '.' : rules ? rules + '.' : coins ? coins.replace(/^t/, 'T') + '.' : 'The results are not connected yet.';
  const btc = on(m) && m.bitcoin['86400'];
  const more = born.length > 0 && 'The typical buyer loses' + (btc && isN(btc.median) ? '. The middle ' + usd(m.usd) + ' in bitcoin was ' + usd(btc.median) + ' over the same day' : '') + '.' + born.map(k => { const r = dayRow(k); return r.mean > m.usd ? ' ' + k.name + '\'s average looks like ' + usd(r.mean) + ', but a few rare coins made nearly all of it: without the best 5% it is ' + usd(r.no_best_5pct) + (r.second ? ', and a second draw of ' + int(r.second.n) + ' coins averaged ' + usd(r.second.mean) : '') + '. Not proven, sell taxes not counted.' : ' The average on ' + k.name + ' was ' + usd(r.mean) + (btc ? ', against ' + usd(btc.mean) + ' for bitcoin' : '') + '.'; }).join('');
  box.append(h('div', 'h-t', h('h2', '', line), more && h('p', '', more)));
  const b = born[0] && dayRow(born[0]);
  if (b) {
    const dead = Math.round(b.zero / b.n * 100), up = Math.round(b.ahead / b.n * 100), g = h('div', 'grid100'); g.setAttribute('role', 'img');
    for (let i = 0; i < 100; i++) g.append(h('i', i < up ? 'win' : i < 100 - dead ? 'part' : ''));
    const say = 'Out of 100 coins on ' + born[0].name + ', ' + dead + ' paid back nothing a day later and ' + (up || 'none') + ' came out ahead.'; g.setAttribute('aria-label', say);
    box.append(h('figure', 'h-g', g, h('figcaption', '', say, h('small', '', 'Recorded: ' + int(b.n) + ' coins bought at one minute old, ' + int(b.moments) + ' random moments, ' + day(born[0].first) + ' to ' + day(born[0].last) + '.'))));
  }
  return box;
}

/* ---- 2. what the money became */
let after = 86400;
const STEP = ['s0', 's1', 's2', 's3', 's4', 's5', 's6'];
function strip(steps, n) {
  const b = h('div', 'strip'); b.setAttribute('role', 'img'); b.setAttribute('aria-label', steps.filter(s => s[1]).map(s => s[1] + ' ' + s[0]).join(', '));
  steps.forEach(([w, k], i) => { if (!k) return; const e = h('i', STEP[i]); e.style.flexGrow = k; e.title = w + ': ' + of(k, n); b.append(e); }); return b;
}
function kindRow(k, m) {
  const r = k.rows.find(x => x.after_s === after), head = h('div', 'k-h', h('h3', '', k.name), h('small', '', k.what));
  if (!r) return h('li', '', head, h('p', 'quiet', 'Too few coins old enough yet to say.'));
  const li = h('li', '', h('div', 'k-l', head,
    h('div', 'k-n', h('p', '', h('b', r.median < m.usd ? 'dn' : 'up', usd(r.median)), h('span', '', 'middle coin')), h('p', '', h('b', 'soft', usd(r.mean)), h('span', '', 'average')))), h('div', 'k-r', strip(r.steps, r.n),
    h('p', 'k-f', h('b', '', of(r.zero, r.n) + ' went to zero.'), ' ' + int(r.ahead) + ' came out ahead. The average is somewhere from ' + usd(r.range[0]) + ' to ' + usd(r.range[1]) + ' (95% range).' +
      (r.unknown ? ' ' + int(r.unknown) + ' more could not be looked at.' : ''))));
  const bait = k.id === 'ethereum' && m.ethereum_hour, again = r.second ? ' A second draw of ' + int(r.second.n) + ' coins: middle ' + usd(r.second.median) + ', average ' + usd(r.second.mean) + '.' : '';
  if (r.mean > m.usd && bait) li.lastChild.append(h('div', 'warn', h('p', '', h('b', '', 'This plus looks like bait. Not proven, not a plan.'), ' In the six pools we opened, one script bought its own coin over and over, then the pool was emptied. We cannot know what it does with a stranger\'s ' + usd(m.usd) + '. Sell taxes are not counted.'),
    h('p', '', 'We read the buyers of ' + int(bait.read) + ' coins: in ' + int(bait.same) + ' of them at least half were the same wallets, coin after coin.'),
    h('p', '', 'Without the best 5% of coins the average is ' + usd(r.no_best_5pct) + '.' + again + (after === 3600 ? ' Only pools whose money can be read exactly, second draw: middle ' + usd(bait.median) + ', average ' + usd(bait.mean) + ' (95% range ' + usd(bait.range[0]) + ' to ' + usd(bait.range[1]) + ').' : ''))));
  else if (r.mean > m.usd) li.lastChild.append(h('p', 'warn', h('b', '', 'Not proven, sell taxes not counted.'), ' The average looks like a plus, but the middle coin lost. Take away the best 5% of coins and it is ' + usd(r.no_best_5pct) + '. Nobody can pick those few in advance.' +
    (isN(r.median_kind) && usd(r.median_kind) !== usd(r.median) ? ' Counted the kinder way, the middle coin kept ' + usd(r.median_kind) + ': still a loss.' : '')));
  return li;
}
function listed(l) {
  const mo = Math.round(l.days / 30.4);
  const li = h('li', '', h('div', 'k-l', h('div', 'k-h', h('h3', '', int(l.n) + ' listed memes'), h('small', '', 'Bought on their second day on the exchange, held to ' + when(l.held_to) + '. The middle one: ' + mo + ' months, bought ' + when(l.bought[1]) + '. All still trade, so the truth is worse.')),
    h('dl', 'versus', h('div', 'vh', h('span', '', ''), h('span', '', 'middle'), h('span', '', 'average')), ...[['The coins', l.median, l.mean, 'dn'], ['Bitcoin, same days', l.btc_median, l.btc, 'up']].map(([w, x, y, c]) => h('div', '', h('dt', '', w), h('dd', c, usd(x)), h('dd', c, usd(y)))))));
  const max = Math.max(...l.rows.flatMap(r => [r[0], r[1]])), c = h('div', 'pairs'); c.setAttribute('role', 'img'); c.setAttribute('aria-label', 'Each coin next to bitcoin over the same days. ' + of(l.beat_btc, l.n) + ' beat bitcoin.');
  for (const r of l.rows.slice().sort((a, b) => b[1] - a[1])) { const p = h('span', ''), a = h('i', 'b'), z = h('i', 'c'); a.style.height = r[1] / max * 100 + '%'; z.style.height = Math.max(1.5, r[0] / max * 100) + '%'; p.append(a, z); c.append(p); }
  li.append(h('div', 'k-r', c, h('p', 'key', h('span', '', h('i', 'c'), 'the coin'), h('span', '', h('i', 'b'), 'bitcoin, same days')),
    h('p', 'k-f', h('b', '', of(l.ahead, l.n) + ' ended up, ' + of(l.beat_btc, l.n) + ' beat bitcoin.'), ' ' + (l.zero ? of(l.zero, l.n) + ' went to zero.' : 'None is at zero yet.') + ' The average is somewhere from ' + usd(l.range[0]) + ' to ' + usd(l.range[1]) + ' (95% range).')));
  return li;
}
function moneySec() {
  const m = D.money; if (!on(m)) return sec('money', 'What the money became', null, nil('The odds', m));
  const list = h('ul', 'kinds'), fill = () => list.replaceChildren(...m.kinds.map(k => kindRow(k, m)), ...(m.listed ? [listed(m.listed)] : []));
  const seg = h('div', 'seg'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Sold after');
  for (const a of m.after) { const b = h('button', '', 'After ' + a.name); b.type = 'button'; b.setAttribute('aria-pressed', a.s === after); b.onclick = () => { after = a.s; for (const x of seg.children) x.setAttribute('aria-pressed', x === b); fill(); }; seg.append(b); }
  const key = h('p', 'key', [['s0', 'nothing back'], ['s2', 'a loss'], ['s5', 'a gain']].map(([c, w]) => h('span', '', h('i', c), w)));
  fill();
  return sec('money', 'What ' + usd(m.usd) + ' became', 'Recorded prices, simulated buys, costs in. Dead coins stay in the count.', m.kinds.length ? seg : null, m.kinds.length ? key : null, list,
    fold('How this was counted', h('ul', 'plain', m.listed && m.listed.note && h('li', '', h('b', '', 'Listed memes. '), m.listed.note + '.'), m.pass_mark && h('li', '', m.pass_mark + ' It passed ' + (m.passes ? int(m.passes) + ' times.' : 'nowhere.')), m.kinds.map(k => k.bias && h('li', '', h('b', '', k.name + '. '), k.bias)),
      m.kinds.filter(k => k.one_maker).map(k => h('li', '', of(k.one_maker.births, k.one_maker.of) + ' births on ' + k.name + ' came from one robot whose pool money is not real. They are left out here.')), (m.not_known || []).map(x => h('li', '', x)))),
    (m.others || []).length ? fold('What others counted', h('ul', 'plain', m.others.map(o => h('li', '', h('b', '', o.who + ' (' + o.published + '): '), o.says + ' Counted: ' + o.counted + '.')))) : null);
}

/* ---- 3. the living field */
function fieldSec() {
  const f = D.field; if (!on(f)) return sec('field', 'Watch them die', null, nil('The field of coins', f));
  const c = h('canvas', ''), wrap = h('div', 'fw'), n = h('p', 'big'), tags = h('div', 'tags'), tip = h('div', 'pick'), seg = h('div', 'seg five');
  c.setAttribute('role', 'img'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Age of the coins'); n.setAttribute('aria-live', 'polite'); tip.setAttribute('aria-live', 'polite');
  const labels = f.kinds.map(k => { const s = h('span', '', ''); tags.append(h('div', '', h('b', '', k.name.split(',')[0]), s)); return s; });
  const again = h('button', 'again', 'Play'); again.type = 'button';
  wrap.append(n, tags, c, seg); let view = null, stop = 0, pick = null, timer = 0;
  const ask = () => { const u = f.kinds.reduce((a, k) => a + k.unseen[stop], 0); return h('p', 'quiet', 'Tap a coin to see what was recorded.' + (u ? ' Empty rings: ' + u + ' nobody looked at by then.' : '')); };
  function panel() {
    if (!pick) return tip.replaceChildren(ask());
    const [k, born, early, liq, st] = pick, m = liq[stop], says = [[st[stop] === 0, 'Alive'], [st[stop] === 1, 'In danger: ' + f.words.danger], [st[stop] === 2, 'Dead: ' + f.words.dead], [st[stop] === 3, 'Nobody looked at this age']].find(x => x[0])[1];
    tip.replaceChildren(h('b', '', 'A coin on ' + f.kinds[k].name + ', born ' + day(born)), h('p', '', usd(liq[0]) + ' in the pool at ' + f.stops[0] + ' old' + (isN(early) ? ', ' + int(early) + ' trades in its first minutes' : '') + '. At ' + f.stops[stop] + ': ' + (m === null ? 'not looked at' : usd(m)) + '.'), h('p', st[stop] === 0 ? 'up' : st[stop] === 3 ? 'quiet' : 'dn', says + '.'));
  }
  function show(i, now) {
    stop = i; for (const b of seg.children) b.setAttribute('aria-pressed', +b.dataset.i === i);
    n.replaceChildren(h('strong', '', int(f.alive[i])), ' of ' + int(f.seen[i]) + ' still alive at ' + f.stops[i] + ' old' + (f.danger[i] ? ', ' + int(f.danger[i]) + ' of them in danger' : ''));
    f.kinds.forEach((k, j) => { labels[j].textContent = int(k.alive[i]) + ' of ' + int(k.seen[i]) ; });
    c.setAttribute('aria-label', n.textContent); if (view) view.set(i, now); panel();
  }
  const end = () => { clearTimeout(timer); timer = 0; again.textContent = 'Play'; };
  function play() { end(); again.textContent = 'Stop'; let i = 0; const step = () => { show(i); if (++i < f.stops.length) timer = setTimeout(step, calm.matches ? 1100 : 1900); else end(); }; if (stop) { show(0); timer = setTimeout(() => { i = 1; step(); }, 1100); } else step(); }
  f.stops.forEach((s, i) => { const b = h('button', '', s.replace(' minutes', ' min').replace(' minute', ' min')); b.type = 'button'; b.dataset.i = i; b.onclick = () => { end(); show(i); }; seg.append(b); });
  again.onclick = () => timer ? end() : play();
  const s = sec('field', 'Watch them die', 'Real recorded coins, from one minute old to a week.', wrap, h('div', 'under', tip, again),
    h('p', 'key', h('span', '', h('i', 'o-l'), 'size: money in the pool'), h('span', '', h('i', 'o-g'), 'light: early trading'), h('span', '', h('i', 'o-h'), 'red haze: ' + f.words.danger), h('span', '', h('i', 'o-d'), 'on the floor: dead')),
    h('p', 'quiet fine', f.words.note + (f.left_out ? ' ' + int(f.left_out) + ' more are left out: nobody looked at them in between.' : '')));
  s.ready = () => {
    view = field(c, f, { onPick: p => { pick = p; panel(); }, still: calm.matches }); window.memeField = view; show(0, true);
    let done = null; try { done = sessionStorage.getItem('memelab.played'); } catch (e) { /* no storage */ }
    if (!done) new IntersectionObserver((es, o) => { if (es.some(e => e.intersectionRatio > .6)) { o.disconnect(); try { sessionStorage.setItem('memelab.played', '1'); } catch (e) { /* */ } if (!stop && !timer) play(); } }, { threshold: [.61] }).observe(c);
    else show(f.stops.length - 1, true);
  };
  show(0); return s;
}

/* ---- 4. the danger checker: questions in words, the sums are the safety lane's own (score.js + rules) */
const ASK = {      // "yes" always means the fact is true
  cannot_sell: 'Does a test sale fail?', mint_open: 'Can the maker still print more coins?', freeze_open: 'Can the maker freeze your coins?', seize: 'Can the maker take coins out of your wallet?', take_back: 'Can the maker take control back later?',
  hidden_owner: 'Is there a hidden owner?', pausable: 'Can the maker switch selling off?', tax_can_change: 'Can the maker raise the sell tax?', closed_source: 'Is the code hidden?', maker_rugs: 'Did this maker empty a pool before?',
  fake_letters: 'Does the name use look-alike letters?', famous_name: 'Does it use a famous coin name?', mirror: 'Do buys and sales match almost one for one?',
  buys_no_sell: 'Buys in the last hour while nobody sold', sell_tax: 'Sell tax', lp_locked_pct: 'How much of the pool is locked', liq_usd: 'Money in the pool', paper_ratio: 'Claimed worth, times the pool money', top1_pct: 'Biggest wallet holds', top10_pct: 'Ten biggest wallets hold',
  insiders: 'Linked wallets found', maker_coins: 'Other coins by this maker', copies: 'Other coins with the same name', turnover: 'Trading last hour, times the pool money', age_min: 'Age of the coin' };
const unit = f => v => f === 'liq_usd' ? usd(v).replace(/\.\d+$/, '') : /_pct$|_tax$/.test(f) ? v + '%' : f === 'age_min' ? (v % 1440 ? v / 60 + (v === 60 ? ' hour' : ' hours') : v / 1440 + (v === 1440 ? ' day' : ' days')) : f === 'paper_ratio' || f === 'turnover' ? v + ' times' : int(v);
function choices(rule) {                 // the steps of the rule itself become the choices: [words, value handed to score()]
  const u = unit(rule.fact), t = rule.tiers.map(x => x.v).sort((a, b) => a - b), out = [['Under ' + u(t[0]), 0]];
  t.forEach((v, i) => out.push([i + 1 < t.length ? u(v) + ' to ' + u(t[i + 1]) : u(v) + ' or more', v])); if (rule.tiers[0].op === 'gte' && t[0] === 1) out[0][0] = 'None'; return out;
}
function checkSec() {
  const k = D.check; if (!on(k)) return sec('check', 'Danger checker', null, nil('The checker', k));
  const R = k.rules, facts = {}, said = {}, num = h('strong', ''), lev = h('b', ''), doubt = h('small', ''), meter = h('i', ''), why = h('ul', 'why'), bar = h('div', 'score', num, h('div', '', lev, doubt), h('div', 'meter', meter));
  bar.setAttribute('aria-live', 'polite');
  const by = Object.fromEntries(R.rules.map(r => [r.id, r]));
  function sum() {
    const r = score(facts, R), touched = Object.keys(facts).length; num.textContent = touched ? r.score : '–'; lev.textContent = touched ? r.say : 'Nothing checked yet'; bar.dataset.level = touched ? r.level : 'thin'; meter.style.transform = 'scaleX(' + (touched ? r.score / 100 : 0) + ')';
    doubt.textContent = touched ? 'Danger score, out of ' + R.cap + '. Checked ' + r.checked + ' of ' + r.total + '.' : 'Look at the coin\'s page, then answer below. Leave what you cannot see.';
    why.replaceChildren(...r.reasons.map(x => { const rule = by[x.id]; return h('li', '', h('span', '', rule.tiers[0].op === 'is' ? x.text : ASK[rule.fact] + ': ' + said[rule.fact].toLowerCase() + '.'), h('b', '', '+' + x.points)); }), touched && r.unchecked.length ? h('li', 'quiet', h('span', '', 'Not checked: ' + r.unchecked.length + '. Not checked is not the same as fine.'), r.score > r.points ? h('b', '', '+' + (r.score - r.points)) : null) : touched ? '' : h('li', 'quiet', 'Nothing yet.'));
  }
  function q(rule) {
    const f = rule.fact, id = 'q-' + rule.id, row = h('div', 'q'), t = h('span', '', ASK[f] || rule.label); t.id = id; row.append(t);
    if (rule.tiers[0].op === 'is') {
      const g = h('div', 'yn'); g.setAttribute('role', 'group'); g.setAttribute('aria-labelledby', id);
      for (const [w, v] of [['Yes', true], ['No', false], ['Not checked', null]]) { const b = h('button', '', w); b.type = 'button'; b.dataset.v = v; b.setAttribute('aria-pressed', v === null); b.onclick = () => { if (v === null) delete facts[f]; else facts[f] = v; said[f] = w; for (const x of g.children) x.setAttribute('aria-pressed', x === b); sum(); }; g.append(b); }
      row.append(g);
    } else {
      const s = h('select', ''), list = choices(rule); s.setAttribute('aria-labelledby', id); s.append(new Option('Not checked', '')); list.forEach(([w], i) => s.append(new Option(w, i)));
      s.onchange = () => { if (s.value === '') delete facts[f]; else { facts[f] = list[s.value][1]; said[f] = list[s.value][0]; } sum(); }; row.append(s);
    }
    return row;
  }
  const main = R.rules.filter(r => r.fact in R.doubt), rest = R.rules.filter(r => !(r.fact in R.doubt)), res = k.result, p = [];
  const rate = (w, x) => x && x.n ? [w, h('span', '', of(x.died, x.n) + ' died, ' + pct(x.rate), x.range95 ? h('small', '', '95% range ' + pct(x.range95[0]) + ' to ' + pct(x.range95[1])) : null)] : null;
  const table3 = x => kv([rate('Flagged coins', x.flagged), rate('Not flagged', x.unflagged), rate('All coins', x.all)]);
  p.push(h('h3', '', 'Does the score work?'));
  if (!res) p.push(h('p', '', h('b', 'warnT', 'Not proven yet.'), ' No test result is connected.'));
  else {
    const e = res.early, main1 = res.n > 0, x = main1 ? { ...res } : e, top = x && x.bands && x.bands.length > 1 ? x.bands.slice(-2) : null, works = res.passed && res.rank_range && res.rank_range[0] > .5, odd = top && top[1].n && top[0].n && top[1].rate < top[0].rate;
    p.push(h('p', '', h('b', works ? 'up' : 'warnT', works ? 'It passed its tests.' : !x ? 'Not proven yet.' : main1 && !res.passed ? 'Weak, not proven. It failed its main test.' : 'Weak, not proven.'), ' ' + (main1 ? (res.passed && !works ? 'The flag met its pass mark after one hour, but the ranking by points is a coin toss.' : '') + (res.earlier && res.earlier.passed !== res.passed ? ' An earlier count, ' + int(res.earlier.n) + ' coins, ' + (res.earlier.passed ? 'met' : 'missed') + ' that same mark, so it does not hold steady.' : '') : 'The main test, one hour after we met each coin, is still open.')));
    if (x) p.push(h('p', '', (main1 ? 'After one hour' : 'After ' + int(x.minutes) + ' minutes') + ', dead or down 90%:'), table3(x), h('p', '', [isN(x.rank) ? 'As a ranking it scores ' + x.rank.toFixed(2) + ', where a coin toss scores 0.5.' : '', odd ? 'The highest band (' + top[1].from + ' and up) died less often than the one below it: ' + pct(top[1].rate) + ' against ' + pct(top[0].rate) + '.' : ''].filter(Boolean).join(' ')));
    if (res.sample) p.push(h('p', 'quiet', res.sample));
  }
  sum();
  const reset = h('button', 'ghost', 'Start over'); reset.type = 'button'; reset.onclick = () => { for (const x in facts) delete facts[x]; for (const s of box.querySelectorAll('select')) s.value = ''; for (const b of box.querySelectorAll('.yn button')) b.setAttribute('aria-pressed', b.dataset.v === 'null'); sum(); };
  const box = h('div', 'ck', h('div', 'ck-q', bar, main.map(q), fold(rest.length + ' more checks', rest.map(q))), h('div', 'ck-a', h('h3', '', 'What adds to the score'), why, reset, h('div', 'proof', ...p)));
  return sec('check', 'Danger checker', 'Answer what you can see on a coin\'s page. It can say a coin looks dangerous. It can never say a coin is safe or worth buying.', box);
}

/* ---- 5. the rules and the kill list */
function rulesSec() {
  const t = D.tests; if (!on(t)) return sec('rules', 'The rules we tested', null, nil('The tests', t));
  const s = survived(), max = Math.max(...t.rows.flatMap(r => [Math.abs(r.older), Math.abs(r.newer)])), at = v => 50 + v / max * 48 + '%', ul = h('div', 'rl');
  for (const r of t.rows) {
    const line = h('span', 'db'), a = h('i', 'was'), b = h('i', 'is ' + (r.newer > 0 ? 'pos' : 'neg')), w = h('em', ''), l = Math.min(r.older, r.newer), g = Math.max(r.older, r.newer);
    a.style.left = at(r.older); b.style.left = at(r.newer); w.style.left = at(l); w.style.width = (g - l) / max * 48 + '%'; line.append(w, a, b); line.setAttribute('aria-hidden', 'true');
    const verdict = r.killed === 'killed' ? 'Killed' : r.verdict === 'LOSES' ? 'Loses' : r.verdict === 'NOT PROVEN' ? 'Not proven' : 'Passed';
    ul.append(h('details', 'rule', h('summary', '', h('b', '', r.name), h('span', 'vd', verdict), line), h('div', 'fb', h('p', '', r.plain), kv([['Average per ' + usd(t.usd) + ' buy, after costs', usd(r.net, true)], ['Bitcoin\'s average, same days', usd(r.btc, true)], ['Middle buy', usd(r.median, true)], ['Older half, then newer half', usd(r.older, true) + ', then ' + usd(r.newer, true)], ['Without its best 5% of buys', usd(r.no_best_5pct, true)], ['Buys, separate weeks', int(r.n) + ', ' + int(r.weeks)], isN(r.luck) && ['Chance that pure luck looks this good', pct(r.luck)]]),
      r.by.length ? [h('h4', '', 'What the red team found'), h('p', 'quiet', 'It cuts the years at its own date, so its two halves differ from the ones above.'), h('ul', 'plain', r.by.map(x => h('li', '', x)))] : null)));
  }
  const say = (s ? of(s, t.tested) + ' passed every mark.' : 'None of ' + t.tested + ' passed every mark.') + (t.made_money ? ' ' + int(t.made_money) + ' show a plus in total, but none of the ' + t.tested + ' can be told from luck.' : ' None can be told from luck.') + (t.red_team ? ' The red team killed ' + of(t.killed, t.tested) + '.' : '');
  const H = t.hold, held = H && isN(H.up) && h('div', 'heldall', h('h3', '', 'Just holding all ' + int(H.trades)), h('p', '', h('b', '', of(H.up, H.trades) + ' ended up, ' + of(H.beat_btc, H.trades) + ' beat bitcoin.'), ' Bought on the second day we have a price for, held to ' + when(H.to) + ', ' + Math.round(H.months_middle) + ' months for the middle one. ' + of(H.bought_by_year[2025], H.trades) + ' were bought in 2025.'),
    h('dl', 'versus', h('div', 'vh', h('span', '', ''), h('span', '', 'middle'), h('span', '', 'average')), ...[['The coins', H.median, H.net, 'dn'], ['Bitcoin, same days', H.btc_median, H.btc, 'up']].map(([w, x, y, c]) => h('div', '', h('dt', '', w), h('dd', c, usd(t.usd + x)), h('dd', c, usd(t.usd + y))))),
    h('p', 'quiet', 'What ' + usd(t.usd) + ' became. One coin at ' + usd(H.best.back) + ' lifts the average: without it, ' + usd((t.usd + H.net) * H.trades / (H.trades - 1) - H.best.back / (H.trades - 1)) + '.'));
  return sec('rules', 'The rules we tested', say, held, h('p', 'quiet', 'Real spreads on small coins are wider than the model charged, so these rules look a little too good.'), h('details', 'fold open12', h('summary', '', 'All ' + t.tested + ' rules and what killed each'),
    h('div', 'fb', h('p', 'key', h('span', '', h('i', 'was'), 'older half'), h('span', '', h('i', 'is neg'), 'newer half'), h('span', '', 'left of the line = a loss per ' + usd(t.usd) + ' buy')), ul)),
    fold('The marks a rule had to pass', h('ul', 'plain', t.marks.map(x => h('li', '', x))), h('p', 'quiet', int(t.coins) + ' coins, ' + when(t.first_day) + ' to ' + when(t.last_day) + '. A buy and a sale together cost ' + usd(t.cost) + ' per ' + usd(t.usd) + '. The halves split on ' + when(t.split) + '.')));
}

/* ---- attention: folded */
function attentionSec() {
  const a = D.attention, s = h('section', 'att'); if (!on(a)) { s.append(fold('Does attention come before the price?', nil('Attention', a))); return s; }
  const max = Math.max(...a.days.map(Math.abs)), c = h('div', 'days'), z = -a.day_from; c.setAttribute('role', 'img'); c.setAttribute('aria-label', 'Average price change on each day around a jump in views. On the day itself ' + a.days[z].toFixed(1) + '%.');
  const m = Math.min(0, ...a.days), span = max - m;
  a.days.forEach((v, i) => { const d = h('i', v < 0 ? 'neg' : i === z ? 'on' : i < z ? 'pre' : ''); d.style.height = Math.max(1, Math.abs(v) / span * 100) + '%'; d.style.bottom = (v < 0 ? (-m + v) : -m) / span * 100 + '%'; c.append(h('span', '', d)); });
  s.append(fold('Does attention come before the price?', h('p', '', a.answer), c, h('p', 'axis', h('span', '', z + ' days before'), h('span', '', 'the day views jump: ' + a.days[z].toFixed(1) + '%'), h('span', '', a.days.length - 1 - z + ' days after')),
    h('p', 'quiet', 'Average price change per day around ' + int(a.n) + ' jumps in Wikipedia views. ' + (a.passed ? int(a.passed) : 'None') + ' of ' + int(a.tested) + ' ways to buy on attention passed.' + (isN(a.luck_beats_best_pct) ? ' Luck alone beats the best one ' + a.luck_beats_best_pct + '% of the time.' : '')), h('ul', 'plain', a.tilt.slice(0, 2).map(x => h('li', '', x))))); return s;
}

/* ---- 6. the paper desk */
function paperSec() {
  const p = D.paper; if (!on(p)) return sec('paper', 'Paper desk', 'Pretend money, real recorded prices.', nil('The paper desk', p));
  const row = r => h('li', '', h('div', '', h('b', '', r.name), h('small', '', [r.desk, when(r.t), r.why, r.unknown && 'price not found last time'].filter(Boolean).join(', '))), h('span', isN(r.pnl) ? r.pnl > 0 ? 'up' : r.pnl < 0 ? 'dn' : '' : '', isN(r.pnl) ? usd(r.pnl, true) : usd(isN(r.now) ? r.now : r.in)));
  const busy = p.desks.filter(d => d.trades > 0), idle = p.desks.filter(d => !d.trades), need = p.proof.trades, most = Math.max(0, ...p.desks.map(d => d.trades || 0)), L = p.limits;
  const desk = d => h('li', '', h('div', '', h('b', '', d.name), h('small', '', [int(d.trades) + ' closed', d.open ? int(d.open) + ' open' : null, d.dead ? int(d.dead) + ' died' : null, d.stopped ? 'stopped for good' : null, d.tag, d.trades && d.net > 0 && !(need && d.trades >= need) ? 'not proven' : null].filter(Boolean).join(', '))), h('span', d.equity < p.start ? 'dn' : d.equity > p.start ? 'up' : '', usd(d.equity)));
  return sec('paper', 'Paper desk', 'Simulated money, real recorded prices, costs in. Each desk began with its own ' + usd(p.start) + '.' + (p.at ? ' Last run ' + when(p.at) + '.' : ''),
    need ? h('div', 'proofbar', h('p', '', h('b', 'warnT', 'Nothing is proven yet. '), 'The busiest desk has ' + int(most) + ' of the ' + int(need) + ' closed trades it takes before anybody may judge it.'), h('div', 'meter', Object.assign(h('i', ''), { style: 'transform:scaleX(' + Math.min(1, most / need) + ')' }))) : null,
    busy.length ? h('ul', 'tl', busy.map(desk)) : null, idle.length ? fold(int(idle.length) + ' desks with no closed trade yet', h('ul', 'tl', idle.map(desk))) : null, fold('Open now: ' + (int(p.positions.length)), p.positions.length ? h('ul', 'tl', p.positions.map(row)) : h('p', 'quiet', 'Nothing open.')), fold('Closed: ' + int(p.trades.length), p.trades.length ? h('ul', 'tl', p.trades.slice(0, 30).map(row)) : h('p', 'quiet', 'No closed paper trade yet.')),
    p.desks.length ? fold('What each desk does', h('ul', 'plain', p.desks.map(d => h('li', '', h('b', '', d.name + '. '), d.why)))) : null,
    fold('The limits', h('ul', 'plain', isN(L.max_usd_a_coin) && h('li', '', 'At most ' + usd(L.max_usd_a_coin) + ' in one coin, ' + int(L.max_open) + ' coins, ' + pct(L.max_in_share) + ' of the money in at once.'), isN(L.stop_loss_share) && h('li', '', 'Down ' + pct(L.stop_loss_share) + ': that desk never buys again.'), p.proof.words && h('li', '', p.proof.words))));
}

/* ---- 7. house rules and the max-loss plan: his number stays on this phone */
const KEY = 'memelab.max'; let mem = null;
const load = () => { try { const v = +localStorage.getItem(KEY); return v > 0 ? v : mem; } catch (e) { return mem; } };
const save = v => { mem = v; try { if (v) localStorage.setItem(KEY, String(v)); else localStorage.removeItem(KEY); } catch (e) { /* storage blocked: kept until he leaves */ } };
function planSec() {
  const g = D.house; if (!on(g)) return sec('plan', 'House rules and your limit', null, nil('House rules', g));
  const inp = h('input', ''), out = h('dl', 'three plan'), lab = h('label', '', 'Money you could lose completely and still sleep'); inp.type = 'text'; inp.inputMode = 'decimal'; inp.id = 'max'; inp.autocomplete = 'off'; inp.placeholder = 'Your number, in dollars'; lab.htmlFor = 'max'; const v0 = load(); if (v0) inp.value = v0;
  const S = g.shares, draw = () => { const v = parseFloat(inp.value.replace(/[$,\s]/g, '')), ok = v > 0 && v < 1e8; save(ok ? v : null); const f = (k, w) => h('div', '', h('dt', '', w), h('dd', '', ok ? usd(v * S[k]) : pct(S[k]))); if (S) out.replaceChildren(f('each', 'One buy, at most'), f('day_stop', 'Lost in a day: stop for the day'), f('pause_at', 'Lost in all: stop for a month')); }; inp.oninput = draw; draw();
  const src = k => { const s = g.sources[k]; return s ? [' ', h('small', '', s.by.split(/[,(;]/)[0] + (s.date ? ', ' + s.date : '') + '.')] : null; };
  return sec('plan', 'House rules and your limit', g.one_line, h('div', 'max', lab, inp, h('small', '', 'Stays on this phone. Nothing is sent. Zero is a fine number.')), out, g.plan_note && h('p', 'quiet', g.plan_note),
    h('h3', '', 'Never'), h('ol', 'never', g.never.slice(0, 3).map(x => h('li', '', x))), fold(g.never.length - 3 + ' more things never to do', h('ol', 'never rest', g.never.slice(3).map(x => h('li', '', x)))),
    fold(g.scams.length + ' traps and how to see them', h('ul', 'traps', g.scams.map(x => h('li', '', h('b', '', x.name), h('p', '', x.see), h('p', 'do', x.do, x.src ? src(x.src) : null))))),
    g.costs.pools.length ? fold('What costs alone do to ' + usd(g.costs.start) + ', by pool size', h('p', 'quiet', (() => { const p = g.costs.pools[1] || g.costs.pools[0]; return 'In a ' + usd(p[0]) + ' pool one buy and one sale leave ' + usd(p[1][0]) + '. A brand-new coin whose price never moves. '; })() + g.costs.note.split(';')[0].replace(/^./, c => c.toUpperCase()) + '.'), table(['Money in the pool', ...g.costs.trips.map(t => t + (t === 1 ? ' round trip' : ' trips'))], g.costs.pools.map(p => [usd(p[0]), ...p[1].map(x => usd(x))]))) : null,
    fold('Tax, in plain words', h('ul', 'plain', g.tax.map(x => h('li', '', x.say, src(x.src)))), h('p', 'quiet', g.not_advice)), fold('What people reported losing', h('ul', 'plain', g.facts.map(x => h('li', '', h('b', '', x.n + ' '), x.say, src(x.src)))), h('p', 'quiet', g.facts_note)));
}
const table = (head, rows) => h('div', 'tbw', h('table', 'tb', h('thead', '', h('tr', '', head.map(x => h('th', '', x)))), h('tbody', '', rows.map(r => h('tr', '', r.map((x, i) => h(i ? 'td' : 'th', '', x)))))));

/* ---- 8. sources */
function srcSec() {
  const s = D.sources, g = D.house, off = on(g) ? Object.values(g.sources) : [];
  const line = x => h('li', '', x.url ? Object.assign(h('a', '', x.by), { href: x.url, target: '_blank', rel: 'noopener noreferrer' }) : h('span', '', x.by), h('small', '', [x.date, 'read ' + when(x.read)].filter(Boolean).join(', ')));
  const s1 = h('section', 'sec last', on(s) ? fold('Sources and dates, page built ' + when(s.built), h('ul', 'src', s.results.map(r => h('li', '', h('span', '', r.name), h('small', '', r.made ? 'made ' + when(r.made) : 'not connected yet')))), s.reads.length ? [h('h4', '', 'Public data we read'), h('ul', 'src', s.reads.map(r => h('li', '', h('span', '', r.name + (r.ok ? '' : ' (did not answer)')), h('small', '', [r.at && 'read ' + when(r.at), r.note].filter(Boolean).join('. ')))))] : null, off.length ? [h('h4', '', 'Official pages and fee pages'), h('ul', 'src', off.map(line))] : null) : nil('Sources', s)); s1.id = 'sources'; return s1;
}

async function get(f) { const c = new AbortController(), t = setTimeout(() => c.abort(), 9000); try { const r = await fetch('data/' + f + '.json', { cache: 'no-cache', signal: c.signal }); return r.ok ? await r.json() : null; } catch (e) { return null; } finally { clearTimeout(t); } }
async function start() {
  await Promise.all(FILES.map(async f => { D[f] = await get(f); }));
  const main = $('#main'), made = [answer, moneySec, fieldSec, checkSec, rulesSec, attentionSec, paperSec, planSec, srcSec].map(f => { try { return f(); } catch (e) { console.error(e); return nil('This part', { needs: 'a result file it can read' }); } });
  main.replaceChildren(...made); for (const s of made) if (s.ready) s.ready();
  const nav = $('#nav'); for (const [id, w] of NAV) { const a = h('a', '', w); a.href = '#' + id; nav.append(a); }
  const mark = id => { for (const a of nav.children) if (a.hash === '#' + id) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); };
  let q = 0; const spy = () => { q = 0; let cur = NAV[0][0]; for (const [id] of NAV) { const e = document.getElementById(id); if (e && e.getBoundingClientRect().top < innerHeight * .35) cur = id; } mark(cur); }; addEventListener('scroll', () => { if (!q) q = requestAnimationFrame(spy); }, { passive: true }); spy();
  if (on(D.sources)) $('#sys').append(h('b', '', 'No wallet connected'), 'Built ' + when(D.sources.built));
  if (location.hash.length > 1) { const e = document.getElementById(location.hash.slice(1)); if (e) e.scrollIntoView(); }
}
start();
