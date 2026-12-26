/* ADS SERVICE · the page the client reads before they say yes: one sheet, prints on Letter, self-contained. The odds and the bad case are on it
   on purpose: a client who saw them does not quit in month one. No price is invented: an empty fee prints as "to agree". */
import {clean, month, verdict, usd, esc} from './adscore.js?v=1';
import {trade, SOURCES} from './trades.js?v=1';
import {searchAds, socialAds} from './copy.js?v=1';
import {poster} from './art.js?v=1';

export function proposal(raw) {
  const i = clean(raw), t = trade(i.trade), x = month(i), v = verdict(x), ads = searchAds(i), soc = socialAds(i).slice(0, 3), biz = i.business || 'Your business', town = i.town || 'your town', n = Math.round(x.clicks), lead = Math.round(x.searchLeads), job = Math.round(x.searchLeads * i.money.close / 100), k = Math.max(1, Math.ceil(n / 200)), typed = ['job', 'margin', 'close'].every(q => raw && raw.money && raw.money[q]);
  let dots = ''; for (let d = 0; d < Math.round(n / k); d++) dots += `<i${d < job / k ? ' class="j"' : d < lead / k ? ' class="l"' : ''}></i>`;
  const lj = x.luckJobs, jobs = x.jobs < 1 ? `a new customer about every ${Math.max(2, Math.round(1 / Math.max(.01, x.jobs)))} months` : `about ${Math.round(x.jobs)} new ${Math.round(x.jobs) === 1 ? 'customer' : 'customers'} a month`;
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>Ads plan for ${esc(biz)}</title>
<style>
:root{--ink:#0d1524;--soft:#4a566d;--line:#d9dfe9;--red:#d12e1a;--paper:#fff;color-scheme:light}@media(prefers-color-scheme:dark){:root{--ink:#eef2f8;--soft:#a5b0c4;--line:#2b3548;--red:#ff6a55;--paper:#0a0e17;color-scheme:dark}}
*{box-sizing:border-box;margin:0;padding:0}body{background:var(--paper);color:var(--ink);font:400 17px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}main{max-width:820px;margin:0 auto;padding:40px 24px 64px}
h1{font-size:clamp(2rem,1.4rem + 2.6vw,3rem);line-height:1.05;letter-spacing:-.035em;margin:8px 0 16px;text-wrap:balance}h2{font-size:1.25rem;letter-spacing:-.02em;margin:40px 0 12px}.q{color:var(--soft)}.lead{font-size:1.1875rem;max-width:56ch}
.d{display:flex;flex-wrap:wrap;gap:6px;margin:28px 0 8px}.d i{width:16px;height:16px;border-radius:50%;background:#8791a566}.d .l{background:var(--ink)}.d .j{background:var(--red)}
dl div{display:flex;justify-content:space-between;gap:16px;padding:10px 0;border-top:1px solid var(--line)}dl div:last-child{border-bottom:1px solid var(--line)}dt{color:var(--soft)}dd{font-weight:650;text-align:right}
ul{list-style:none}li{padding:10px 0;border-top:1px solid var(--line)}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.g svg{display:block;width:100%;height:auto;border-radius:10px}.two{display:grid;gap:0 40px}
.s{display:inline-block;border:1px solid var(--soft);border-radius:4px;padding:2px 8px;font-size:14px;font-weight:600;color:var(--soft)}small{font-size:14px;color:var(--soft);display:block;margin-top:32px;line-height:1.5}
@media(min-width:680px){.two{grid-template-columns:1fr 1fr}}@media print{@page{margin:12mm}:root{--ink:#0d1524;--soft:#4a566d;--line:#cfd6e0;--red:#d12e1a;--paper:#fff}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}main{padding:0;max-width:none}body{font-size:10pt;line-height:1.38}h1{font-size:22pt}h2{margin:14px 0 4px;font-size:12pt}.lead{font-size:11pt}.d{margin:12px 0 4px;gap:4px}.d i{width:11px;height:11px}dl div,li{padding:4px 0}.two{grid-template-columns:1fr 1fr}.g{max-width:440px}small{margin-top:12px;font-size:8.5pt}h2,.g,li{break-inside:avoid}}
</style></head><body><main>
${i.sample ? '<p class="s">Sample, not a real business</p>' : ''}
<p class="q">Ads plan for ${esc(biz)}, ${esc(town)}</p>
<h1>${esc(usd(i.money.budget))} a month in ads, ${jobs}.</h1>
<p class="lead">${esc(v.t)}${typed ? '' : ' This still uses example figures for job value, costs and closing. Your real ones replace them before we start.'}</p>
${n ? `<div class="d" role="img" aria-label="${n} clicks, ${lead} calls and forms, ${job} customers">${dots}</div><p class="q">An average month${k > 1 ? `, one dot is ${k} clicks` : ''}: ${n} people click, about ${lead} call or write, about ${job} ${job === 1 ? 'becomes a customer' : 'become customers'}.</p>` : ''}
<div class="two"><section><h2>What you pay</h2><dl><div><dt>To ${x.sSocial && x.sSearch ? 'Google and Facebook' : x.sSocial ? 'Facebook' : 'Google'}, from your own card</dt><dd>${esc(usd(i.money.budget))} a month</dd></div><div><dt>To us, for running it</dt><dd>${i.money.fee ? esc(usd(i.money.fee)) + ' a month' : 'to agree'}</dd></div></dl></section>
<section><h2>What has to be true</h2><dl><div><dt>Break-even</dt><dd>${x.need} new ${x.need === 1 ? 'customer' : 'customers'} a month</dd></div><div><dt>8 months in 10 bring</dt><dd>${lj.lo === lj.hi ? lj.lo : lj.lo + ' to ' + lj.hi}</dd></div></dl></section></div>
<h2>What we make for you</h2><ul><li>${ads.length} search ${ads.length === 1 ? 'ad' : 'ads'}, one for each service: ${ads.map(a => esc(a.name)).join(', ')}.</li><li>A page for each ad, so people land on what they clicked, with your number on top.</li><li>${ads.length * 3} pictures for Facebook and Instagram, in three shapes, or built on your own photos.</li><li>A one-page report every week: what it cost, who called, what we changed.</li></ul>
<h2>How the ads look</h2><div class="g">${soc.map(a => poster(i, a, {size: 'square'}).replace(/ width="\d+" height="\d+" role/, ' role')).join('')}</div>
<div class="two"><section><h2>What we need from you</h2><ul><li>Your own ad account and card. You own everything.</li><li>Three photos of your real work.</li><li>Answer the phone, or call back the same day.</li></ul></section>
<section><h2>The first three months</h2><ul><li>Month 1: learn what people type, cut the waste.</li><li>Month 2: test one change at a time.</li><li>Month 3: keep it, change it or stop it, on the numbers.</li></ul></section></div>
<small>These are estimates from published averages for the trade, not a promise. ${esc([...new Set([x.bench.src, ...(x.sSocial ? ['social'] : [])])].map(q => SOURCES[q].t).join('. '))}. Real numbers in ${esc(town)} replace them after the first month.</small>
</main></body></html>
`;
}
