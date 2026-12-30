/* THE NEW CHROME on the kept tool pages (day-1218-oldlook, owner 2026-12-18: "getting rid of all this old stuff there's still ways to
 * get to it and I don't want anything with it"). Every page the new Home still opens that is not a Renaissance page itself (nq/*,
 * journal/, kalshi/, ledger/, business/taxes, settings/, pc/ ...) wears the Renaissance pages' own frame, never the old one:
 *   - a top row: "‹ <area>" back to the area's tab (Trading, Money, JARVIS, Planner, Agency, else Home) + the light / dark button
 *     (renaissance/theme.js; loaded here when the page does not have it in its <head>);
 *   - on the NQ pages, one small row of their pages (Bots live, Live, Chart, Accounts, Order flow, Brains, PC health): the one-tap
 *     hop the old dock gave, in the Renaissance chip style;
 *   - the bottom tab bar of renaissance/_tabbar.html (Home / Trading / Planner / Agency / JARVIS / Data), the area's tab lit.
 * The old frame is gone from these pages: the NQ dock and the floating PC pill (nq/nqnav.js), the round Ask ring and the seal
 * (olympus/olympus.js), the breadcrumb, "Go to" and the "Main copy" chips (olympus/gate-nav.js), the AGORA shell's back row and
 * compact bar (olympus/agora-ui.js); an old in-page "← NQ" / "← Olympus" / "← Business" back link is folded into the top row.
 * Loaded by those shared scripts (so every page that used them changes at once) and directly by the pages the Home lists:
 *     <script src="../renaissance/chrome.js?v=23" defer></script>      (+ chrome.css in <head>: no jump at first paint)
 * A page may name its area: <html data-oc-area="money"> (trading | money | jarvis | planner | agency | home), the scheme it was drawn in:
 * <html data-oc-base="light"> (the Modern / Weekly Command skins are found by themselves); <html data-oc-off> opts out (the NQ lab frame).
 * Never inside a frame, never on a Renaissance page (they carry their own), never on the public client pages (agency demos, audits,
 * showcase, factory, caller portal). Classic script, ES5, no data in markup (static icons only), no network but its own files.
 * LIGHT / DARK (the one choice, renaissance/theme.js: <html data-scheme>): these older pages were drawn for one scheme (most dark; the
 * agency + planner pages light: <html data-oc-base="light">, set here from their skin). In the other scheme chrome.css shows the whole page
 * as its negative (invert + hue turn: the same hues on a white or black ground); pictures, films, canvases and the 3D cards turn back.
 * window.OlyChrome = { on, area, back, tab } for pages and tests. Guard: tests/test_no_old_nav.py. */
(function () {
  'use strict';
  var W = window, d = document, html = d.documentElement;
  if (W.OlyChrome) return;
  var me = d.currentScript || d.querySelector('script[src*="renaissance/chrome.js"]');
  var framed = false; try { framed = W.top !== W; } catch (e) { framed = true; }
  var BASE = (function () { try { return new W.URL('./', me && me.src ? me.src : W.location.href).href; } catch (e) { return ''; } })();   // .../renaissance/
  var ROOT = (function () { try { return new W.URL('../', BASE).href; } catch (e) { return ''; } })();                                    // the site root
  var here = W.location.href.indexOf(ROOT) === 0 ? W.location.href.slice(ROOT.length) : '';
  var path = here.split(/[?#]/)[0], top = path.split('/')[0], file = path.slice(path.lastIndexOf('/') + 1);
  var PUBLIC = /^agency\/((demos|audit|showcase|factory|portal|f|launch|intake|ads)\/|(reviews\/show|seo\/(report|sample)|kit\/film\/hero|leads\/audit)\.html)/;
  if (framed) html.setAttribute('data-oc-framed', '');   // inside JARVIS / a hub: the host's frame (chrome.css: no tab bar room, no lift)
  // three Renaissance pages were drawn without the bottom bar (t-feel 12-25): they get the bar only, their own top row stays. Asked for by
  // feel.js. Home (its cards are the switcher), the films and the full-screen 3D views keep none.
  var BARE = { 'renaissance/personal.html': 'home', 'renaissance/portfolio.html': 'home', 'renaissance/night.html': 'jarvis' }[path] || html.getAttribute('data-oc-own');   // <html data-oc-own="agency">: a tool page with its own back link and light / dark button (12-26): the bottom bar only
  if (!BASE || framed || (top === 'renaissance' && !BARE) || (PUBLIC.test(path) && !html.getAttribute('data-oc-own')) || html.hasAttribute('data-oc-off')) { W.OlyChrome = { on: false }; return; }

  // the area of a folder: [area, back label, back page (renaissance/), tab id]
  var AREA = {
    trading: ['trading', 'Trading', 'trading.html', 'trading'],
    money: ['money', 'Money', 'money.html', 'home'],
    jarvis: ['jarvis', 'JARVIS', 'more.html', 'jarvis'],
    planner: ['planner', 'Planner', 'planner.html', 'planner'],
    agency: ['agency', 'Agency', 'agency.html', 'agency'],
    home: ['home', 'Home', 'home.html', 'home'],
    data: ['trading', 'Data', 'data.html', 'data']   // the Trading look, the Data tab
  };
  var FOLDER = { nq: 'trading', journal: 'trading', kalshi: 'trading', kalshilab: 'trading', memelab: 'trading', deepfield: 'trading', pc: 'trading', alerts: 'trading', aegis: 'trading', why: 'trading',
    ledger: 'money', business: 'money', widget: 'money', settings: 'jarvis', jarvis: 'jarvis', planner: 'planner', agency: 'agency' };
  // a page whose room (rooms.js, the one map) is not its folder's: Back and the lit tab follow the room
  var PAGE = { 'nq/market.html': 'data', 'nq/orderflow.html': 'data', 'nq/orderflow-live.html': 'data', 'nq/payouts.html': 'money', 'research/foundry/': 'trading', 'research/litautopsy/': 'trading' };
  var LOOK = AREA[html.getAttribute('data-oc-area')] || AREA[FOLDER[top]] || AREA.home;
  var A = AREA[BARE] || AREA[PAGE[path.replace(/index\.html$/, '')]] || LOOK;

  var TABS = [   // renaissance/_tabbar.html, unchanged
    ['home', 'Home', 'home.html', '<path d="M3.5 10.5 12 3.5l8.5 7"/><path d="M5.5 9v10.5h13V9"/><path d="M10 19.5v-5h4v5"/>'],
    ['trading', 'Trading', 'trading.html', '<path d="M7 3.5v3M7 15.5v5"/><rect x="5" y="6.5" width="4" height="9" rx="1"/><path d="M17 3.5v5M17 15.5v5"/><rect x="15" y="8.5" width="4" height="7" rx="1"/>'],
    ['planner', 'Planner', 'planner.html', '<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/><path d="M8.5 14.5l2 2 4-4"/>'],
    ['agency', 'Agency', 'agency.html', '<rect x="3.5" y="7" width="17" height="13" rx="3"/><path d="M9 7V5.5A1.5 1.5 0 0 1 10.5 4h3A1.5 1.5 0 0 1 15 5.5V7"/><path d="M3.5 12.5h17"/>'],
    ['jarvis', 'JARVIS', 'more.html', '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.2"/>'],
    ['data', 'Data', 'data.html', '<ellipse cx="12" cy="6" rx="7.5" ry="2.8"/><path d="M4.5 6v12c0 1.55 3.36 2.8 7.5 2.8s7.5-1.25 7.5-2.8V6"/><path d="M4.5 12c0 1.55 3.36 2.8 7.5 2.8s7.5-1.25 7.5-2.8"/>']
  ];
  // the NQ pages' own row (what the old dock linked): label, page under nq/, the files that light it
  var NQ = [['Bots live', 'index.html', ['', 'index.html', 'trading_home.html']], ['Live', 'live.html', ['live.html']], ['Chart', '../renaissance/livechart.html', []], ['Footprint', 'terminal.html', ['terminal.html']],
    ['Accounts', 'accounts.html', ['accounts.html']], ['Order flow', 'orderflow.html', ['orderflow.html']], ['Brains', 'brains.html', ['brains.html', 'brain.html']],
    ['PC health', 'pchealth.html', ['pchealth.html']]];
  var SVG = 'http://www.w3.org/2000/svg';
  var ICON = ' viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"';

  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function css() {
    if (d.querySelector('link[href*="renaissance/chrome.css"], link[data-oc-css]')) return;
    var l = d.createElement('link'); l.rel = 'stylesheet'; l.href = BASE + 'chrome.css?v=5'; l.setAttribute('data-oc-css', '');
    (d.head || html).appendChild(l);
  }
  // the scheme a page was drawn in: the agency (Modern) and planner (Weekly Command) pages are light, the rest dark (chrome.css shows a
  // page in the other scheme as its negative). A page may say it itself: <html data-oc-base="light">.
  var LIGHT = /^(modern|wc)$/.test(html.getAttribute('data-rs') || '');
  function theme() {   // the light / dark button: theme.js owns it (one choice for the whole app, 'ren.theme')
    if (W.OlyTheme) return;
    if (html.getAttribute('data-oc-base') === 'light' && !html.hasAttribute('data-theme-default')) html.setAttribute('data-theme-default', 'light');   // until the owner taps: as drawn
    html.setAttribute('data-theme-own', '');   // these pages style data-theme for their own look (agora, kalshi): theme.js sets data-scheme only
    if (d.querySelector('script[src*="renaissance/theme.js"]')) return;
    var s = d.createElement('script'); s.src = BASE + 'theme.js?v=21'; (d.head || html).appendChild(s);
  }
  function backIcon() {
    var s = d.createElementNS(SVG, 'svg'), p = d.createElementNS(SVG, 'path');
    s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor'); s.setAttribute('stroke-width', '2');
    s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round'); s.setAttribute('aria-hidden', 'true');
    p.setAttribute('d', 'M15 5l-7 7 7 7'); s.appendChild(p); return s;
  }
  function topRow() {
    var row = el('div', 'oc-top'); row.setAttribute('data-oc', 'top');
    // opened from a tile on a home screen: back goes to that screen, and says so
    var up = [A[1], A[2]], m = null;
    try { m = new URL(d.referrer).origin === location.origin && /\/renaissance\/(home|trading|data|more|planner|money|agency|personal)\.html$/.exec(new URL(d.referrer).pathname); } catch (e) { m = null; }
    if (m) up = [{ home: 'Home', trading: 'Trading', data: 'Data', more: 'JARVIS', planner: 'Planner', money: 'Money', agency: 'Agency', personal: 'Personal' }[m[1]], m[1] + '.html'];
    var a = el('a', 'oc-back'); a.href = BASE + up[1]; a.setAttribute('data-oc', 'back'); a.setAttribute('aria-label', 'Back to ' + up[0]);
    a.appendChild(backIcon()); a.appendChild(el('span', null, up[0]));
    var slot = el('span', 'thm-slot'); slot.setAttribute('data-theme-slot', '');
    row.appendChild(a); row.appendChild(slot);
    return row;
  }
  function nqRow() {
    var nav = el('nav', 'oc-sub'); nav.setAttribute('aria-label', 'NQ pages'); nav.setAttribute('data-oc', 'sub');
    for (var i = 0; i < NQ.length; i++) {
      var a = el('a', null, NQ[i][0]); a.href = ROOT + 'nq/' + NQ[i][1];
      if (NQ[i][2].indexOf(file) >= 0) a.setAttribute('aria-current', 'page');
      nav.appendChild(a);
    }
    return nav;
  }
  function tabBar() {
    var nav = el('nav', 'tabbar oc-tabbar'); nav.setAttribute('aria-label', 'Departments'); nav.setAttribute('data-oc', 'tabbar');
    var ul = el('ul');
    for (var i = 0; i < TABS.length; i++) {
      var T = TABS[i], li = el('li'), a = el('a');
      a.href = BASE + T[2];
      a.innerHTML = '<svg' + ICON + '>' + T[3] + '</svg>';   // static icon markup (renaissance/_tabbar.html), never data
      a.appendChild(el('span', null, T[1])); a.appendChild(el('i', 'dot'));
      if (T[0] === A[3]) a.setAttribute('aria-current', 'page');
      li.appendChild(a); ul.appendChild(li);
    }
    nav.appendChild(ul);
    return nav;
  }
  // an old in-page way back ("← NQ", "‹ NQ", "← Olympus", "← Business", "← Trading Home") is the top row's job now: folded away (hidden,
  // never deleted); a sub-page's own way up ("‹ Accounts" on ROI) stays
  var OLDBACK = /^\s*[\u2190\u25c2\u2039<]\s*(?:NQ|Olympus|Business|Home|Trading Home|Money|POSEIDON)\s*$/i;
  function foldOldBacks() {
    if (!d.body) return;
    var list = d.body.querySelectorAll('a[href]');
    for (var i = 0; i < list.length; i++) {
      var a = list[i], t = a.textContent || '', l = a.getAttribute('aria-label') || '';
      if (a.hasAttribute('data-oc-folded') || (a.closest && a.closest('.oc-top, .oc-sub, .oc-tabbar'))) continue;
      if (OLDBACK.test(t) || (/^\s*[\u2190\u2039]\s*$/.test(t) && /^Back to (the )?(NQ|Olympus)\b/.test(l))) { a.hidden = true; a.setAttribute('data-oc-folded', ''); }
    }
  }
  function mount() {
    if (!d.body || d.querySelector('[data-oc="top"]')) return;
    var body = d.body, row = topRow();
    body.insertBefore(row, body.firstChild);
    if (top === 'nq') body.insertBefore(nqRow(), row.nextSibling);
    body.appendChild(tabBar());
    var b = d.getElementById('thm-btn');   // theme.js mounted first (it floats top right without a slot): into the row
    if (b && !row.contains(b)) { b.classList.remove('thm-float'); row.querySelector('[data-theme-slot]').appendChild(b); }
    var sub = d.querySelector('[data-oc="sub"]'), cur = sub && sub.querySelector('[aria-current]');
    if (cur && cur.offsetLeft + cur.offsetWidth > sub.clientWidth) sub.scrollLeft = Math.max(0, cur.offsetLeft - (sub.clientWidth - cur.offsetWidth) / 2);   // the page you are on, in view
    foldOldBacks();
  }

  if (BARE) {
    html.setAttribute('data-oc-bar', ''); css();
    W.OlyChrome = { on: false, bar: true, tab: A[3] };
    var bar = function () { if (d.body && !d.querySelector('nav.tabbar')) d.body.appendChild(tabBar()); };
    if (d.body) bar(); else d.addEventListener('DOMContentLoaded', bar);
    return;
  }
  html.setAttribute('data-oc', '');
  if (!html.getAttribute('data-oc-area')) html.setAttribute('data-oc-area', LOOK[0]);
  if (LIGHT && !html.hasAttribute('data-oc-base')) html.setAttribute('data-oc-base', 'light');
  css();
  theme();
  W.OlyChrome = { on: true, v: 1, area: LOOK[0], back: BASE + A[2], tab: A[3] };
  // as soon as <body> starts (theme.js loads this file early on these pages), so the first paint already has the row and the bar: no jump
  if (d.body) mount(); else {
    if (W.MutationObserver) { var mo = new W.MutationObserver(function () { if (d.body) { mo.disconnect(); mount(); } }); mo.observe(html, { childList: true }); }
    d.addEventListener('DOMContentLoaded', function () { mount(); var n = d.querySelector('[data-oc="tabbar"]'); if (n && n !== d.body.lastElementChild) d.body.appendChild(n); });   // last in the page again, for screen readers
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', foldOldBacks);   // a back link the page's own script adds
  if (d.readyState !== 'complete') W.addEventListener('load', foldOldBacks);
})();
