/* "WHAT YOU GET": one sheet for a prospect (a-seo 2026-12-26). Prints on one Letter page. It lists only what the Call engine plan holds; the price is the price book's
   (agency/pricebook.json, tested equal). No result is promised and none is claimed: the agency has no client results to show yet. */
import { esc, biz } from './seocore.js?v=1';
import { CSS } from './seoreport.js?v=1';
export const PRICE = { name: 'Call engine', setup: 500, monthly: 299, min_months: 3, notice_days: 30 };
const G = [['Your page, put right', 'A tune-up of your home page, or a one-page site if you have none: what you do, your town, your hours, tap to call. You see every change before it goes live.'],
  ['Your Google profile, complete', 'Category, services, hours, description and real photos, then kept fresh each month.'],
  ['A fair way to ask for reviews', 'A short message for every customer after the job, in words you approve. No gifts, no picking who gets asked, no reviews written by us.'],
  ['One plain page each month', 'What was done, your page score before and after, and the calls, visits and direction requests from your own Google profile.']];
export function offerHtml(o) {
  const b = biz(o.biz), who = o.biz && o.biz.name && !b.sample ? b.name : '', ag = String(o.agency || '').trim(), m = (n) => '$' + n.toLocaleString('en-US');
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>What you get${who ? ': ' + esc(who) : ''}</title>
<style>${CSS}
.get{display:grid;grid-template-columns:1fr 1fr;gap:24px 32px;margin:32px 0 0}.get b{display:block;font-size:1.125rem}.get p,.half p{margin:4px 0 0;color:var(--soft)}.cost{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 16px;margin:40px 0 0;padding:24px;background:var(--wash);border-radius:20px}.cost b{font-size:2rem;letter-spacing:-.03em;line-height:1.1}.cost p{margin:0;flex-basis:100%;color:var(--soft)}.half{display:grid;grid-template-columns:1fr 1fr;gap:0 32px}.half ul{margin:8px 0 0;padding:0;list-style:none}.half li{padding:8px 0;border-bottom:1px solid var(--line)}
@media screen and (max-width:600px){.get,.half{grid-template-columns:1fr}}@media print{h1{font-size:28pt}.get{gap:14px 28px;margin-top:20px}.cost{margin-top:22px;padding:16px}.half h2{margin-top:20px}.half li{padding:5px 0}.fine{margin-top:20px}}</style></head>
<body><main><header><span>${who ? 'For <b>' + esc(who) + '</b>' : 'For local businesses'}</span>${ag ? '<b>' + esc(ag) + '</b>' : ''}</header>
<h1>Be easy to find, and easy to call.</h1><p class="lede">${who ? `Someone nearby types “${esc(b.T.main[0])} near me”` : 'Someone nearby searches for what you do'} on a phone and picks from a few names. We make sure yours is clear, correct and one tap from a call.</p>
<div class="get">${G.map(([t, d]) => `<div><b>${t}</b><p>${d}</p></div>`).join('')}</div>
<div class="cost"><b>${m(PRICE.setup)} to start</b><b>${m(PRICE.monthly)} a month</b><p>For the first ${PRICE.min_months} months, then stop any time with ${PRICE.notice_days} days notice. More pages are priced before any work starts.</p></div>
<div class="half"><section><h2>What we need from you</h2><ul><li>Ten minutes on the phone to check the facts</li><li>Manager access to your Google profile, never your password</li><li>Photos of real jobs, a few each month</li><li>A yes before anything goes live</li></ul></section>
<section><h2>What we do not promise</h2><ul><li>A place in Google. Nobody controls that</li><li>A number of calls. We report the real ones</li><li>Quick wins. Changes often take weeks or months to show</li><li>Anything we cannot show you</li></ul></section></div>
<p class="fine">Your website, your domain and your Google profile stay yours, also if you stop.${ag ? ' Questions? Ask ' + esc(ag) + '.' : ''}</p></main></body></html>`;
}
