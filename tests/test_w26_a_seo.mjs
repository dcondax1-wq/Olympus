// The SEO service engine (a-seo, wave 12-26): node tests/test_w26_a_seo.mjs      no network, a few seconds
import fs from 'node:fs';
import * as C from '../tools/web_public/agency/seo/seocore.js';
import { reportHtml } from '../tools/web_public/agency/seo/seoreport.js';
import { SAMPLE } from '../tools/web_public/agency/seo/seostore.js';
let n = 0, bad = 0; const ck = (name, ok, x = '') => { n++; if (!ok) { bad++; console.log('[FAIL] ' + name + '  ' + x); } };
const D = new URL('../tools/web_public/agency/seo/', import.meta.url), page = fs.readFileSync(new URL('sample.html', D), 'utf8'), at = (a, id) => a.checks.find((c) => c.id === id);
const A = C.audit(page, SAMPLE), fx = C.fixPage(page, SAMPLE), Z = C.audit(fx.html, SAMPLE);
/* the check */
ck('the sample is bad and the copy is better', A.score < 40 && Z.score > A.score + 20, A.score + ' ' + Z.score);
ck('nothing got worse in the copy', C.compare(A, Z).worse.length === 0); ck('fixing twice changes nothing', C.fixPage(fx.html, SAMPLE).done.length === 0, JSON.stringify(C.fixPage(fx.html, SAMPLE).done));
ck('the copy keeps every word of the page', C.read(fx.html).text === C.read(page).text);
for (const id of ['title', 'titletrade', 'towntitle', 'desc', 'viewport', 'schema', 'tel', 'lang', 'canonical']) ck('copy fixes ' + id, at(Z, id).ok === 1, String(at(Z, id).ok));
ck('hours in the code alone do not count as hours people see', at(Z, 'hours').ok === 0);
const hidden = C.audit(fx.html.replace('noarchive', 'noindex'), SAMPLE); ck('a page hidden from Google scores 20 at most', hidden.score <= 20 && hidden.blocked);
ck('a commented-out tag does not count', C.read('<!-- <h1>x</h1> --><p>a</p>').all('h1').length === 0);
ck('a title inside a drawing is left alone', /<svg><title>Logo<\/title>/.test(C.fixPage('<html><head><title>Home</title></head><body><svg><title>Logo</title></svg></body></html>', SAMPLE).html));
ck('own star rating is caught and removed', (() => { const h = '<html><head><script type="application/ld+json">{"@type":"Plumber","name":"x","aggregateRating":{"ratingValue":5}}</script></head><body></body></html>', a = C.audit(h, SAMPLE); return at(a, 'stars').ok === 0 && !/aggregateRating/.test(C.fixPage(h, SAMPLE).html); })());
for (const junk of ['', '<', '<<<>>>', '<div', '<!--', 'x'.repeat(1e5), '<a href="', '<script>', '</p></p>', '&#99999999999;<p>é']) { let ok = true; try { const r = C.audit(junk, {}); C.fixPage(junk, {}); ok = r.score >= 0 && r.score <= 100; } catch (e) { ok = false; } ck('broken page does not break it: ' + junk.slice(0, 12), ok); }
{ const t = Date.now(); C.audit('<p a="'.repeat(20000), SAMPLE); C.audit('<div>'.repeat(60000), SAMPLE); ck('a nasty page is read in under 4 s', Date.now() - t < 4000, Date.now() - t + ' ms'); }
{ const w = (t, x = '') => `<title>${t}</title>${x}<h1>a</h1>` + 'word '.repeat(130), r = C.siteCheck([{ name: 'Home', html: w('Home') }, { name: 'a', html: w('Home') }, { name: 'b', html: w('B', '<meta name="robots" content="noindex">') }]); ck('pages that share a title and hidden pages are found', r.issues.some((c) => /2 pages share one title/.test(c.name)) && r.issues.some((c) => /1 page is hidden/.test(c.name)), JSON.stringify(r.issues)); }
/* every trade: titles fit, no doubles, one page per search, schema parses */
for (const [k, T] of Object.entries(C.TRADES)) {
  const b = { ...SAMPLE, trade: k, services: [], areas: ['Walkersville', 'Middletown', 'Mount Airy'] }, P = C.pagePlan(b), S = C.searches(b);
  ck(k + ': titles are 60 letters or less', P.every((p) => p.title.length <= 60 && p.title.length > 9), P.filter((p) => p.title.length > 60).map((p) => p.title).join('|')); ck(k + ': descriptions fit', P.every((p) => p.desc.length <= 155 && p.desc.length > 40), P.map((p) => p.desc.length).join());
  ck(k + ': every title is different', new Set(P.map((p) => p.title)).size === P.length); ck(k + ': every address is different', new Set(P.map((p) => p.path)).size === P.length); ck(k + ': five pages first', P.filter((p) => p.first).length === 5);
  ck(k + ': one page per search', new Set(S.map((s) => s.q)).size === S.length && S.every((s) => P.some((p) => p.id === s.page))); ck(k + ': profile description fits', C.profileText(b).desc.length <= 750); ck(k + ': trade facts complete', !!(T.schema && T.gbp && T.more.length && T.main.length && T.s.length >= 4));
  const fixed = C.audit(C.fixPage('<html><head></head><body><p>Hello</p></body></html>', b).html, b); ck(k + ': our own title passes our own check', at(fixed, 'titletrade').ok === 1 && at(fixed, 'towntitle').ok === 1 && at(fixed, 'schema').ok === 1);
}
ck('a very long name still fits', C.pagePlan({ ...SAMPLE, name: 'The Extraordinarily Long Family Owned Plumbing And Heating Company Of Frederick' }).every((p) => p.title.length <= 60 && p.desc.length <= 155));
import { ANSWERS } from '../tools/web_public/agency/seo/seoanswers.js';
{ const all = new Set(Object.values(C.TRADES).flatMap((t) => t.s.flatMap((v) => v[4]))), lost = Object.keys(ANSWERS).filter((q) => !all.has(q)); ck('every draft answer belongs to a question', !lost.length, lost.join('|')); console.log(Object.keys(ANSWERS).length + ' draft answers, ' + ([...all].length - Object.keys(ANSWERS).length) + ' only the client can answer'); }
/* hours, schema */
const h = C.hoursOf('Mo-Fr 07:00-12:00,13:00-17:00; Sa 9-1230; Su off'); ck('hours with a lunch break', h.rows.length === 3 && h.rows[1].opens === '13:00' && h.rows[2].closes === '12:30' && !h.bad.length, JSON.stringify(h));
ck('hours that make no sense are reported', C.hoursOf('whenever').bad.length === 1); ck('days over the weekend', C.hoursOf('Fr-Mo 10:00-18:00').rows[0].days.length === 4); ck('plain hours', C.hoursText('Mo-Fr 07:00-17:00; Sa 08:00-12:00').join() === 'Monday to Friday 7 am to 5 pm,Saturday 8 am to noon');
const g = C.schemaFor({ ...SAMPLE, about: '</script><b>' }); ck('schema has no invented rating, price or place', !/aggregateRating|priceRange|geo|review/i.test(JSON.stringify(g))); ck('schema cannot break out of its tag', !/<\/script><b>/.test(C.schemaTag({ ...SAMPLE, about: '</script><b>' })));
ck('schema leaves out what is not known', (() => { const s = JSON.stringify(C.schemaFor({ name: 'A', trade: 'dentist', town: 'Frederick' })); return !/telephone|streetAddress|opening|undefined|null/.test(s); })());
/* their real numbers */
const con = C.readConsole('Top queries,Clicks,Impressions,CTR,Position\n"leak repair frederick","1,204",20000,6%,3.4\nsamplecreek jobs,2,30,6%,9\n'); ck('Search Console file is read', con.length === 2 && con[0].clicks === 1204 && con[0].seen === 20000 && con[0].pos === 3.4, JSON.stringify(con));
ck('real numbers go first', C.searches(SAMPLE, con)[0].seen === 20000); ck('a wrong file is refused', C.readConsole('a,b\n1,2').length === 0);
{ const r = C.roadmap(SAMPLE, Z, {}), done = C.roadmap(SAMPLE, Z, { ticks: Object.fromEntries(C.PROFILE.flatMap((g) => g.items).map((i) => [i[0], 1])), built: Object.fromEntries(C.pagePlan(SAMPLE).map((p) => [p.id, 1])) }); ck('three months, all with work', r.length === 3 && r.every((m) => m.items.length && m.min > 0)); ck('finished steps leave the plan', done.reduce((s, m) => s + m.min, 0) < r.reduce((s, m) => s + m.min, 0) && !/page$/.test(done.flatMap((m) => m.items.map((i) => i.t)).join('\n'))); ck('the note promises nothing', !/guarantee|rank|first page/i.test(C.note(SAMPLE, A, 'X'))); console.log(r.map((m) => m.name + ' ' + m.min + ' min: ' + m.items.map((i) => i.t).join('; ')).join('\n') + '\n' + C.note(SAMPLE, A, 'X')); }
/* the report */
const R = reportHtml({ biz: SAMPLE, before: A, after: Z, beforeWhen: '2026-12-01T12:00', afterWhen: '2026-12-26T12:00', numbers: { calls0: 10, calls1: 14, dirs0: 5 } });
ck('report shows both scores', R.includes('Easier to find:<br>' + A.score + ' to ' + Z.score)); ck('report: only complete rows', /Calls from the Google profile/.test(R) && !/Direction requests/.test(R)); ck('report has no script and loads nothing', !/<script|src=|@import|url\(/i.test(R)); ck('report: no left-overs', !/undefined|NaN|\[object|null</.test(R)); ck('the sample says it is one', /made-up business/.test(R));
ck('report: month by month from the third check on', /Month by month/.test(reportHtml({ biz: SAMPLE, before: A, after: Z, afterKind: 'live', history: [{ d: '2026-10-01', s: 29 }, { d: '2026-11-01', s: 50 }, { d: '2026-12-01', s: 63 }] })) && !/Month by month/.test(R));
ck('report escapes names', !reportHtml({ biz: { ...SAMPLE, name: '<img src=x onerror=1>' }, before: A, after: Z }).includes('<img'));
ck('no promise, no word about the rest of the site', !/guarantee|#1\b|olympus|jarvis|trading|\bbot\b/i.test(R + JSON.stringify(C.TRADES) + JSON.stringify(C.PROFILE)));
console.log(`${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
