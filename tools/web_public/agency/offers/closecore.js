// THE CLOSING ROOM, the pure half (wave 12-26, a-sales). Twin of agency/proposal.py: model() and papers() here must draw the same page as
// `python -m agency.proposal`, byte for byte (tests/test_w26_a-sales.py). Prices only from book.json (made from agency/pricebook.json), words only
// from closing.json. No DOM, no network, no storage.

const MONTHS = 'January February March April May June July August September October November December'.split(' ');
const s1 = (x) => (x == null ? '' : String(x).replace(/\s+/g, ' ').trim());
const esc = (x) => String(x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
export const usd = (x) => '$' + Number(x).toLocaleString('en-US', Number.isInteger(+x) ? {} : { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const ymd = (d) => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const utc = (day) => { const [y, m, d] = day.split('-').map(Number); return new Date(Date.UTC(y, m - 1, d)); };
export const addDays = (day, n) => { const d = utc(day); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
export const dayWords = (day) => { const d = utc(day); return `${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}, ${d.getUTCFullYear()}`; };
export const shortDay = (day) => utc(day).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' });
/** A follow-up never lands on a weekend: Saturday and Sunday move to Monday. */
export const workday = (day) => { const w = utc(day).getUTCDay(); return addDays(day, w === 6 ? 2 : w === 0 ? 1 : 0); };

export function fill(tpl, v) {
  return tpl.replace(/\{([a-z_]+)\}/g, (_, k) => { if (!(k in v)) throw new Error('unknown word: ' + k); return String(v[k]); });
}
function get(stack, key) {
  for (let i = stack.length - 1; i >= 0; i--) {
    const c = stack[i], obj = c !== null && typeof c === 'object' && !Array.isArray(c);
    if (key === '.' && !obj) return c;
    if (obj && Object.prototype.hasOwnProperty.call(c, key)) return c[key];
  }
  throw new Error('unknown name: ' + key);
}
export function render(tpl, ctx) {
  const leaf = (t, st) => t.replace(/\{\{\{(\w+)\}\}\}|\{\{([\w.]+)\}\}/g, (_, raw, k) => (raw ? String(get(st, raw)) : esc(get(st, k))));
  const walk = (t, st) => {
    let out = '', pos = 0;
    for (const m of t.matchAll(/\{\{#(\w+)\}\}([\s\S]*?)\{\{\/\1\}\}/g)) {
      const val = get(st, m[1]);
      out += leaf(t.slice(pos, m.index), st);
      if (Array.isArray(val)) for (const x of val) out += walk(m[2], st.concat([x]));
      else if (val) out += walk(m[2], st.concat([val]));
      pos = m.index + m[0].length;
    }
    return out + leaf(t.slice(pos), st);
  };
  return walk(tpl, [ctx]);
}

/** A colour, darkened until white words on it can be read (4.5 to 1). */
export function readable(c) {
  const m = /^#([0-9a-f]{6})$/i.exec(String(c || ''));
  let rgb = [0, 2, 4].map((i) => parseInt((m ? m[1] : '1f4e79').slice(i, i + 2), 16));
  const lum = (v) => { const a = v.map((x) => (x / 255 <= 0.03928 ? x / 255 / 12.92 : ((x / 255 + 0.055) / 1.055) ** 2.4)); return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]; };
  while (1.05 / (lum(rgb) + 0.05) < 4.5) rgb = rgb.map((x) => Math.floor(x * 0.95));
  return '#' + rgb.map((x) => x.toString(16).padStart(2, '0')).join('');
}
export function clientColor(intake, words) {
  const own = s1(intake.color), trade = s1(intake.trade).toLowerCase();
  if (/^#[0-9a-f]{6}$/i.test(own)) return readable(own);
  const hit = words.trade_colors.find(([rx]) => new RegExp(rx).test(trade));
  return readable(hit ? hit[1] : words.trade_color_default);
}
const linesOf = (t) => t.split('\n').map((x) => ({ box: x.startsWith('[  ] '), t: x.replace(/^\[ {2}\] /, '') }));
export function brandMissing(b) {
  const n = s1(b.name), p = s1(b.phone), e = s1(b.email);
  return !n || ['your studio', 'your agency', 'your business'].includes(n.toLowerCase()) || !p || /555-?01\d\d$/.test(p) || !e || e.toLowerCase().endsWith('example.com');
}
export const findPackage = (book, want) => { const w = s1(want).toLowerCase() || 'starter'; return book.packages.find((p) => p.id === w || p.config_id === w); };
export function payOf(intake, pid, pay) { const p = pay || s1(intake.pay).toLowerCase(); return pid !== 'starter' ? 'once' : p === 'once' || p === 'none' ? p : 'both'; }
export const avgJob = (intake) => { const n = Number(String(intake.avg_job || 0).replace(/[$,]/g, '')); return n > 0 && n < 1e7 ? n : 0; };
const servicesOf = (intake) => (intake.services || []).map((x) => (typeof x === 'string' ? [s1(x), ''] : [s1(x[0]), s1(x[1])])).filter((x) => x[0]);

/** Every word a sentence may use, from the client file and the price book. */
export function slots(intake, book, brand, words, today, pay) {
  const pk = findPackage(book, intake.package);
  if (!pk) throw new Error('No package called "' + s1(intake.package) + '" in the price book.');
  const how = payOf(intake, pk.id, pay), st = findPackage(book, 'starter'), nu = book.no_upfront, cp = book.care_plan, inv = book.invoice;
  const dep = Math.floor(pk.setup * book.deposit_pct / 100 + 0.5), svc = servicesOf(intake), town = s1(intake.town);
  const once = `${usd(dep)} to start, ${usd(pk.setup - dep)} at launch, then ${usd(pk.monthly)} a month`, none = `${usd(nu.monthly)} a month for ${nu.months} months with nothing upfront`;
  const v = { biz: s1(intake.name), town, town_or: town ? 'people in ' + town : 'local customers', phone_or: s1(intake.phone) || 'you',
    agency: s1(brand.name) || 'Your Studio', agency_contact: [s1(brand.phone), s1(brand.email)].filter(Boolean).join(', '), me: '', postal: s1(brand.postal) || '[your postal address]', contact: s1(intake.contact) || 'there',
    pages: pk.pages || st.pages, days: pk.days || st.days, setup: usd(pk.setup), deposit: usd(dep), balance: usd(pk.setup - dep), monthly: usd(pk.monthly),
    nu_monthly: usd(nu.monthly), nu_months: nu.months, term: cp.term_months, notice: cp.notice_days, edits: cp.edit_minutes, due: inv.due_days, pause: inv.pause_after_days,
    min_months: pk.min_months || 0, tax_pct: book.md_sales_tax_pct, tax_usd: usd(pk.setup * book.md_sales_tax_pct / 100), valid: dayWords(addDays(today, book.valid_days)),
    golive: words.golive[how], first_word: { once: 'deposit', none: 'first payment', both: 'deposit or first payment' }[how],
    first_pay: { once: usd(dep) + ' deposit', none: 'first month, ' + usd(nu.monthly), both: usd(dep) + ' deposit, or the first month of ' + usd(nu.monthly) }[how],
    price_short: { once, none, both: once + ', or ' + none }[how], first_service: svc.length ? svc[0][0].toLowerCase() : 'what you do', avg_job: '', jobs: '' };
  v.start_line = pk.id === 'starter' ? `The site is live within ${v.days} days of the ${v.first_word} and your content.` : 'We set the launch date together, in writing, as soon as that is in.';
  v.tax = fill(['MD', 'MARYLAND'].includes(s1(intake.state).toUpperCase()) ? words.pay.tax_md : words.pay.tax, v);
  v.scope = fill(words.packages[pk.id].scope, v);
  v.me = fill(words.signoff, v);
  return { v, pk, how, svc };
}

export function model(intake, book, brand, words, today, pay) {
  const biz = s1(intake.name);
  if (!biz) throw new Error('The business needs a name first.');
  const { v, pk, how, svc } = slots(intake, book, brand, words, today, pay);
  const w = words.packages[pk.id], W = words.pay, a = words.agreement, engine = pk.id === 'callengine', starter = pk.id === 'starter';
  const F = (t) => fill(t, v), kv = (rows) => rows.map(([k, x]) => ({ k: F(k), v: F(x) }));
  const pays = [];
  if (how !== 'none') pays.push({ h: how === 'both' ? W.once_h : pk.name, big: v.setup, per: engine ? 'setup' : 'once', lines: W[engine ? 'once_engine' : 'once'].map(F) });
  if (how !== 'once') pays.push({ h: W.none_h, big: v.nu_monthly, per: 'a month', lines: W.none.map(F) });
  const fine = [F(engine ? W.engine : W.care)].concat(how !== 'none' ? [v.tax] : []);
  const avg = avgJob(intake);
  if (avg && how !== 'none') {
    const n = Math.ceil(pk.setup / avg); v.avg_job = usd(avg); v.jobs = n > 1 ? n : 'one';
    fine.push(n > 1 ? F(W.work) : F(W.work).replace('one of those', 'one of those or less'));
  }
  const town = v.town, phone = s1(intake.phone), goals = s1(intake.goals), areas = (intake.areas || []).map(s1).filter(Boolean);
  const facts = [['For', biz + (town ? ', ' + town : '')], ['You asked for', goals.slice(0, 1).toUpperCase() + goals.slice(1)], ['Towns', areas.slice(0, 6).join(', ')], ['Prices hold until', v.valid]];
  const has = { logo: !!intake.logo, photos: (intake.photos || []).length >= 5, services: svc.length > 0, hours: !!s1(intake.hours), domain: !!s1(intake.domain) };
  const keys = ['work', engine ? 'price_engine' : { once: 'price_once', none: 'price_none', both: 'price_both' }[how], 'invoice', starter ? 'time' : 'time_other', 'changes', 'own', engine ? 'care_engine' : 'care', 'results', 'end'];
  const nothing = `nothing upfront, ${v.nu_monthly} a month for ${v.nu_months} months`;
  const mark = (intake.sample ? [words.warnings.sample] : []).concat(brandMissing(brand) ? [words.warnings.brand] : []);
  const addr = [s1(intake.address), town, [s1(intake.state), s1(intake.zip)].filter(Boolean).join(' ')].filter(Boolean).join(', '), blank = '________________';
  return { v: 1, package: pk.id, package_name: pk.name, pay: how, mark, client_color: clientColor(intake, words),
    agency: v.agency, date: dayWords(today), valid: v.valid, biz, title: F(w.title), title_tag: 'Proposal for ' + biz, lead: F(w.lead),
    facts: facts.filter((x) => x[1]).map(([k, x]) => ({ k, v: x })),
    sketch_line: s1(intake.tagline) || (svc.length && town ? svc[0][0] + ' in ' + town : biz), sketch_call: phone ? 'Call ' + phone : 'Call now',
    sketch: svc.slice(0, 4).map(([k, x]) => ({ k, v: x })), includes: kv(w.includes),
    pay_h: how === 'both' ? 'The price, two ways' : 'The price', pays, fine, steps: kv(w.steps), clock: F(w.clock),
    need: words.need.map(([i, k, x]) => ({ k, v: has[i] ? words.have : x, got: has[i] })), next: words.next.map(F), honest: words.honest,
    foot: [v.agency, v.agency_contact, 'These prices hold until ' + v.valid].filter(Boolean).join('. ') + '.',
    agr_title: a.title, agr_title_tag: 'Agreement summary for ' + biz, agr_intro: F(a.intro), terms: keys.map((k) => ({ k: a.items[k][0], lines: linesOf(F(a.items[k][1])) })),
    agr_note: starter ? a.full : a.draft, agr_accept: a.accept,
    full_title_tag: 'Website Services Agreement for ' + biz, client_address: addr || blank, signer: s1(intake.contact) || blank,
    agency_postal: s1(brand.postal) || blank, agency_email: s1(brand.email), domain_or: s1(intake.domain) || 'a domain we agree on',
    pay_choice: linesOf({ once: 'pay once, ' + v.setup, none: nothing, both: `[  ] pay once, ${v.setup}\n[  ] ${nothing}` }[how]), has_full: starter,
    followups: words.followups.map((f) => ({ id: f.id, day: f.day, label: f.label, subject: F(f.subject), body: F(f.body) })) };
}

/** tpl = {css, proposal, agreement, full}: the files of offers/paper/ as text (css = fonts.css + paper.css). */
export function papers(m, tpl) {
  const ctx = Object.assign({}, m, { css: tpl.css });
  const out = { 'proposal.html': render(tpl.proposal, ctx), 'agreement.html': render(tpl.agreement, ctx) };
  if (m.has_full) out['agreement-full.html'] = render(tpl.full, ctx);
  return out;
}

/** What each package means in money, for the owner only: the first 12 months, if the client stays and pays. */
export function money(book, pid, how) {
  const pk = findPackage(book, pid), once = pk.setup + pk.monthly * 12, none = book.no_upfront.monthly * 12, st = pk.id === 'starter';
  return { once, none: st ? none : null, chosen: how === 'none' ? none : once, gap: st ? once - none : 0 };
}

/** Which package fits, from one answer, with the reason said out loud. */
export function suggest(need) {
  return { site: ['starter', 'They need a proper website first.'], calls: ['callengine', 'They want the map, reviews and calls looked after every month.'], show: ['signature3d', 'They have a place or products worth showing.'] }[need] || ['starter', 'The usual first step.'];
}

/** The follow-up plan from the day he sent it. A no stops everything; a yes shows only the next steps. */
export function plan(deal, fu, today) {
  const did = (f) => !!(deal.done && deal.done[f.id]);
  if (deal.status === 'no' || deal.status === 'yes') return fu.filter((f) => f.id === deal.status).map((f) => ({ ...f, when: today, state: did(f) ? 'done' : 'today' }));
  return fu.filter((f) => f.day != null).map((f) => {
    const when = deal.sent ? (f.day ? workday(addDays(deal.sent, f.day)) : deal.sent) : f.day ? '' : today;
    return { ...f, when, state: did(f) ? 'done' : !when ? 'wait' : when < today ? 'late' : when === today ? 'today' : 'later' };
  });
}

// ------------------------------------------------------------------------------------------------ the objection trainer
const NEG = /\b(guarantee[ds]?|promise|definitely|for sure|number one|#1|first page|top of google|double your|triple your|you(?:'|’)?ll get more|will (?:get|bring) you)\b/gi;
const NOT = /\b(no|not|never|can(?:'|’)?t|cannot|won(?:'|’)?t|don(?:'|’)?t|nobody|doesn(?:'|’)?t|isn(?:'|’)?t|without)\b[^.!?]{0,40}$/i;
const OWN_WORK = /^promise(?= is (?:a|the) (?:site|fast|work|clean))/i;
/** A promise word is a problem unless the same sentence says no to it ("I can't guarantee that"), or it promises the work itself. */
export function overpromises(text) {
  const t = String(text);
  for (const m of t.matchAll(NEG)) if (!NOT.test(t.slice(Math.max(0, m.index - 60), m.index)) && !OWN_WORK.test(t.slice(m.index))) return m[0];
  return '';
}
const CALM = /\b(fair|understand|understood|makes sense|good question|great question|of course|no problem|totally|sure|i hear you|appreciate|thank|thanks|sorry|i get that|absolutely|that(?:'|’)?s (?:great|good|okay|ok|fine)|that is (?:great|good|fine|the best)|you(?:'|’)?re right|happy to|good for you|good, )/i;
/** Score one answer out of 100: plain checks, the same every time, each with its reason. */
export function score(o, text) {
  const t = s1(text), words = (t.match(/[\w$'’%-]+/g) || []).length, rx = (list) => (list || []).some((r) => new RegExp(r, 'i').test(t));
  if (!words) return { total: 0, words, checks: [] };
  const over = overpromises(t);
  const checks = o.stop
    ? [{ t: 'You said yes right away', pts: 40, ok: rx(o.hit), tip: 'Say you have taken them off the list.' },
       { t: 'You did not pitch', pts: 40, ok: !rx(o.miss), tip: 'No question, no offer, no "before you go".' },
       { t: 'Short', pts: 20, ok: words <= 30, tip: 'One or two sentences.' }]
    : [{ t: 'You took it calmly', pts: 20, ok: CALM.test(t), tip: 'Start by agreeing with what is fair in it.' },
       { t: o.point, pts: 30, ok: rx(o.hit), tip: o.tip },
       { t: 'You ended with a question', pts: 20, ok: /\?["'”’)]*$/.test(t), tip: 'Finish with one easy question.' },
       { t: 'Short enough to say', pts: 15, ok: words >= 8 && words <= 65, tip: words < 8 ? 'A little more: they need a reason.' : 'Cut it to 65 words or less. You used ' + words + '.' },
       { t: 'Honest', pts: 15, ok: !over && !rx(o.miss), tip: over ? '"' + over + '" sounds like a promise we do not make.' : o.miss_tip || 'Leave that claim out.' }];
  return { total: checks.reduce((a, c) => a + (c.ok ? c.pts : 0), 0), words, checks };
}
export const verdict = (n) => (n >= 85 ? 'Ready to say' : n >= 60 ? 'Nearly there' : 'Try it again');
/** The next one to practise: never tried first, then the weakest last score. */
export function nextDrill(list, hist, not) {
  const last = (id) => (hist || []).filter((h) => h.id === id).slice(-1)[0];
  return list.filter((o) => o.id !== not).map((o, i) => { const h = last(o.id); return { o, k: h ? 1000 + h.n : i }; }).sort((x, y) => x.k - y.k)[0].o;
}
/** One objection with the real prices in its words. In the patterns the $ is escaped: it is text there. */
export function drill(o, v) {
  const px = Object.fromEntries(Object.entries(v).map(([k, x]) => [k, String(x).replace(/[$.*+?()[\]|\\^{}]/g, '\\$&')]));
  const list = (a) => (a || []).map((r) => r.replace(/\{([a-z_]+)\}/g, (all, k) => (k in px ? px[k] : all)));
  return Object.assign({}, o, { best: fill(o.best, v), tip: o.tip ? fill(o.tip, v) : '', hit: list(o.hit), miss: list(o.miss) });
}

/** Answers from the talk, back to the shared client file (its shape: tests/fixtures/w26_made_up_client.json). Empty extras are left out. */
export function toIntake(d) {
  const lines = (x) => String(x || '').split(/\n|;/).map(s1).filter(Boolean);
  const out = { name: s1(d.name), trade: s1(d.trade), phone: s1(d.phone), email: s1(d.email), address: s1(d.address), town: s1(d.town), state: s1(d.state).toUpperCase(), zip: s1(d.zip),
    domain: s1(d.domain), hours: s1(d.hours), tagline: s1(d.tagline), about: s1(d.about),
    services: lines(d.services).map((x) => { const m = /^(.+?):\s*(.+)$/.exec(x); return m ? [m[1].trim(), m[2].trim()] : [x, '']; }),
    areas: String(d.areas || '').split(/[\n,;]/).map(s1).filter(Boolean), package: d.package || 'starter', goals: s1(d.goals), logo: d.logo || '', photos: d.photos || [] };
  if (d.sample) out.sample = true;
  for (const k of ['contact', 'pay', 'avg_job', 'color', 'found', 'missed', 'need', 'decider', 'when']) if (s1(d[k])) out[k] = s1(d[k]);
  return out;
}
/** One business handed over by the call copilot. */
export function fromCall(h) {
  const d = { package: 'starter', name: s1(h.name), contact: s1(h.contact), phone: s1(h.phone), email: s1(h.email), town: s1(h.city), state: s1(h.state), zip: s1(h.zip),
    domain: s1(h.website).replace(/^https?:\/\//i, '').replace(/^www\./i, '').replace(/[/?#].*$/, ''), trade: s1(h.trade).replace(/_/g, ' ') };
  if (h.noEmail) d.no_email = true;
  if (h.sample) d.sample = true;
  return d;
}
/** His own details: what he typed here, else what he already typed in the call copilot or the outreach page. */
export function mine(me, calls, outreach) {
  const c = (calls && calls.settings) || {}, o = (outreach && outreach.me) || {};
  return { name: s1(me.name) || s1(c.biz) || s1(o.your_business), phone: s1(me.phone) || s1(c.phone) || s1(o.your_phone), email: s1(me.email) || s1(c.email) || s1(o.your_email), postal: s1(me.postal) || s1(c.address) || s1(o.postal_address) };
}
export function fromIntake(i) {
  const d = Object.assign({}, i);
  d.services = (i.services || []).map((x) => (typeof x === 'string' ? x : x[1] ? x[0] + ': ' + x[1] : x[0])).join('\n');
  d.areas = (i.areas || []).join(', ');
  delete d._note;
  return d;
}
export const validMail = (e) => /^[^\s@?&#<>"',;:()]+@[^\s@?&#<>"',;:()]+\.[A-Za-z]{2,}$/.test(s1(e));
export const sameBiz = (d, h) => s1(d.name).toLowerCase() === s1(h.name).toLowerCase() && s1(d.town).toLowerCase() === s1(h.city).toLowerCase();
/** One line for the agency cockpit (localStorage 'agency.close.summary', the shape of the other agency.<part>.summary). Counts only, no names. */
export function summary(deals, fu, today, ms) {
  const real = (deals || []).filter((d) => !d.data.sample), out = real.filter((d) => d.sent && !d.status), won = real.filter((d) => d.status === 'yes').length;
  const due = out.filter((d) => plan(d, fu || [], today).some((f) => f.state === 'today' || f.state === 'late')).length;
  return { n: out.length, label: out.length === 1 ? '1 proposal out' : out.length + ' proposals out', next: due ? (due === 1 ? '1 follow-up due today' : due + ' follow-ups due today') : 'No follow-up due', t: Math.round(ms / 1000), pipe: { talks: real.length, sent: out.length, due, won } };
}
