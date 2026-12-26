/* The report as a real page: it prints on its own ("Save as PDF"). A small bar on top (never printed) goes back or prints. */
import { load, look, today } from './seostore.js?v=1';
import { reportHtml } from './seoreport.js?v=1';
import { offerHtml } from './seooffer.js?v=1';
const wait = document.getElementById('wait');
(async () => {
  const s = load(); if (document.documentElement.dataset.view === 'offer') return show(offerHtml({ biz: s.clients[s.cur].biz, agency: s.agency }));
  const r = await look(s.cur); if (!r.before) { wait.innerHTML = 'No page checked yet. <a href="./#check">Check a page first</a>'; return; }
  const c = r.c, html = reportHtml({ biz: c.biz, before: r.A, after: r.end, afterKind: r.kind, beforeWhen: (c.beforeWhen || today()) + 'T12:00:00', afterWhen: (r.kind === 'live' ? c.afterWhen || today() : today()) + 'T12:00:00', agency: s.agency, numbers: c.numbers, ticks: c.ticks, built: c.built, history: c.history, all: r.kind === 'copy' ? r.all : null });
  show(html);
})().catch(() => { wait.textContent = 'This could not be made. Go back and try again.'; });
function show(html) {
  const doc = new DOMParser().parseFromString(html, 'text/html'), bar = doc.createElement('nav');
  bar.className = 'viewbar'; bar.setAttribute('aria-label', 'Report'); bar.innerHTML = '<a href="./#report">‹ Back</a><button type="button">Print or save as PDF</button>';
  const st = doc.createElement('style'); st.textContent = '.viewbar{position:sticky;top:0;z-index:5;display:flex;justify-content:space-between;align-items:center;padding:calc(env(safe-area-inset-top) + 8px) 16px 8px;background:var(--bg);border-bottom:1px solid var(--line)}.viewbar>*{display:inline-flex;align-items:center;min-height:44px;font:600 1rem/1 inherit;font-family:inherit;color:var(--ink);text-decoration:none}.viewbar button{border:0;border-radius:12px;padding:0 16px;background:var(--ink);color:var(--bg);cursor:pointer}.viewbar>*:focus-visible{outline:2px solid var(--a);outline-offset:2px}@media print{.viewbar{display:none}}';
  document.title = doc.title; doc.querySelectorAll('style').forEach((x) => document.head.appendChild(document.adoptNode(x))); document.head.appendChild(st); document.body.replaceChildren(bar, ...doc.body.childNodes);
  bar.querySelector('button').onclick = () => window.print();
}
