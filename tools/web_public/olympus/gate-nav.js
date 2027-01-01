/* OLYMPUS gate-nav (2026-11-12; v2 2026-11-14, docs/OLYMPUS_IA_V2.md): breadcrumbs back home and a "Go to..." sheet, on any app. One line in the app's <head>,
 * after agora-ui.js (agora-ui.js also adds it by itself to every AGORA-shell app):
 *     <script src="../olympus/gate-nav.js?v=g61" defer></script>
 * - Breadcrumbs: Home > Hub > app. The app's existing back link ("< Olympus" from the AGORA shell, or an own "Olympus" link) becomes "< Home" and opens the
 *   home (gate/); then the app's hub (a link to hub/?h=<hub>&t=<its tab>) and the app's plain name. A page with no back link gets a slim row (crumbs on the
 *   left, Go to on the right) above its header: in the page flow, never floating over its content. On a hub page (hub/?h=...): Home > Hub.
 * - "Go to" sits on the right of the same top row (and as a 44 px icon in the compact bar that appears on scroll): a sheet with a search box (name, purpose,
 *   plain words: olympus/gate-catalog.js), then THE HUBS first (the nine + Me), the last apps opened and Home. Nothing near Jarvis's orb corner.
 * - Remembers this app as opened (localStorage 'gate.recent.v1', the Gate's Recent row), in try / catch. Inside Jarvis (framed) it only remembers.
 * - NAV v3 (2026-11-15, docs/OLYMPUS_NAV.md): the sheet searches apps, hub tabs and actions; empty box: Pinned, Pin this app, hubs, Recent, A to Z, Home.
 * - A page may reserve the row from its first paint: <div class="gn-row" data-gn-slot></div> (min-height 44px in its own CSS); the row is built in it (CLS 0).
 * Classic script, ES5, no markup from data (textContent / createElementNS), same-origin files only, no other storage, no network but the catalog file. */
(function () {
  'use strict';
  var d = document, w = window;
  if (w.OLYMPUS_GATE_NAV) return;
  var me = d.currentScript, NS = 'http://www.w3.org/2000/svg', KEY = 'gate.recent.v1', PINS = 'gate.pins.v1';
  var framed = (function () { try { return w.top !== w; } catch (e) { return true; } })();
  var root = (function () { try { return new w.URL('../', me && me.src ? me.src : w.location.href).href; } catch (e) { return '../'; } })();
  var GATE = root + 'renaissance/home.html';   // RENAISSANCE 12-08: Home = the new Olympus; other old apps open it
  var KEEP = /^(renaissance|nq|journal|ledger|planner|jarvis|business|settings|kalshi|agency|alerts|widget|pc|research|deepfield|kalshilab|memelab)$/;   // deepfield/ + kalshilab/ = Trading's rooms (12-25): they were sent Home from every tool page; research/ = the Foundry + LIT autopsy (current, 12-22); oracle/ retired 12-18 (Archived): a person goes Home
  /* NO OLD SCREENS FOR A PERSON (owner 2026-12-18: "get rid of all this old stuff, there's still ways to get to it and I don't want anything
     with it"): on the pages the new Home still lists (nq, journal, kalshi, ledger, settings ...) every way out leads into the new Olympus.
     Any link into an old screen (the old JARVIS, gate/, hub/, atlas/, the Zenith root, omega/, world/, a retired app) is pointed at its new
     page, also links a page builds later; the crumb's group opens the matching new tab; "Go to" opens Home's Everything list (no old sheet).
     Automation (these pages' own tests: navigator.webdriver) and ?stay=1 keep the old nav. Guard: tests/test_no_old_nav.py. */
  var PERSON = !framed && !/[?&]stay=1/.test(w.location.search || '') && !(w.navigator && w.navigator.webdriver);
  var RP = (function () { try { return new w.URL(root).pathname; } catch (e) { return '/'; } })();
  var NEWTAB = { nq: 'renaissance/trading.html', trading: 'renaissance/trading.html', zeus: 'renaissance/trading.html', money: 'renaissance/money.html',
    markets: 'renaissance/data.html', data: 'renaissance/data.html', jarvis: 'renaissance/more.html', agency: 'renaissance/agency.html',
    business: 'renaissance/agency.html', planner: 'renaissance/planner.html', life: 'renaissance/planner.html', kalshi: 'kalshi/' };
  var MFFU = 'business/mffu.html', PLAN = 'renaissance/planner.html', MORE = 'renaissance/more.html', DATA = 'renaissance/data.html', KAL = 'kalshi/', JOUR = 'journal/', BRAIN = 'renaissance/hubs/brain.html';
  var NEWAPP = { trading: 'renaissance/trading.html', aegis: 'renaissance/bots.html', board: 'business/plan.html', brain: 'nq/brains.html', archive: BRAIN, oracle: BRAIN,
    cities: DATA, datacity: DATA, polis: DATA, atlascity: DATA, mintcity: DATA, pinakes: 'renaissance/dataroom.html',
    ares: 'nq/brains.html', warroom: 'renaissance/bots.html', argus: 'renaissance/bots.html', chronos: 'nq/replay.html', odeon: 'nq/replay.html', kairos: 'business/schedule.html', kronos: 'nq/pnl.html',
    pythia: 'renaissance/hubs/calendar.html', pheme: 'renaissance/hubs/calendar.html', pantheon: 'nq/market.html', helios: 'nq/market.html', herald: 'nq/market.html', delphi: 'nq/market.html', forum: 'nq/brains.html',
    athena: 'nq/strategies.html', tree: 'research/foundry/', colosseum: 'research/foundry/', prometheus: 'research/foundry/', hephaestus: 'research/foundry/', clio: BRAIN, observatory: 'renaissance/observatory.html',
    apollo: JOUR, epilogue: JOUR, kratos: JOUR, nemesis: JOUR, why: JOUR, nike: JOUR,
    demeter: MFFU, chrysos: 'business/plan.html', hera: 'business/plan.html', argo: 'business/goals.html', plutus: 'nq/payouts.html', fates: 'business/goals.html', moirai: 'business/goals.html', labyrinth: 'business/goals.html',
    pnyx: MFFU, arbiter: 'business/', mint: 'business/', harmonia: 'ledger/', hermes: 'ledger/', oikos: 'renaissance/personal.html', mercury: 'nq/roi.html',
    dionysus: KAL, kalshicity: KAL, tyche: KAL, sibyl: KAL, stoa: PLAN, hestia: PLAN, compass: PLAN, lyceum: PLAN, arena: PLAN, pillars: 'nq/strategies.html',
    mind: MORE, symposium: MORE, ergasterion: 'renaissance/night.html', bridge: MORE, inbox: 'nq/alerts.html', gallery: 'settings/' };   // a retired app -> the current page with the same job (12-26: 54 of 68 dropped you on Home)
  /* the new page for an old screen's address, '' when the address is not an old screen (a current page, a file, another site) */
  function oldTo(href) {
    var u; try { u = new w.URL(href, w.location.href); } catch (e) { return ''; }
    if (u.origin !== w.location.origin || u.pathname.indexOf(RP) !== 0) return '';
    var p = u.pathname.slice(RP.length), top = p.split('/')[0], file = p.slice(top.length + 1);
    var arg = function (k) { var m = new RegExp('[?&]' + k + '=([^&#]*)').exec(u.search || ''); return m ? m[1] : ''; };
    if (p === '' || p === 'index.html') return root + 'renaissance/home.html';                         // the old Zenith root
    if (top === 'jarvis') {                                                                              // the old JARVIS screen -> the JARVIS tab
      if (file && file !== 'index.html') return '';
      var ask = arg('ask'); return root + 'renaissance/more.html' + (ask ? '?ask=' + ask : /^#push/i.test(u.hash || '') ? '#alerts' : '');
    }
    if (top === 'hub') return root + (file === 'arena.html' ? NEWTAB[arg('a')] || 'renaissance/home.html#map' : file === 'zeus.html' ? 'renaissance/trading.html' : 'renaissance/home.html#map');
    if (/^(gate|atlas|omega|world)$/.test(top)) return root + 'renaissance/home.html' + (top === 'gate' && !/^#az/.test(u.hash || '') ? '' : '#map');
    if (!top || /\./.test(top) || KEEP.test(top) || top === 'aether') return '';
    if (file && !/\.html$/.test(file)) return '';                    // a data file in an old folder (json, js, a picture): not a screen
    return root + (NEWAPP[top] || 'renaissance/home.html#map');        // a retired app (it would forward to Home anyway): its new page, else the map of everything
  }
  /* someone at an old address goes to the page that does that job now, else Home (?from= says where he came from) */
  if (PERSON) {
    var here = w.location.href, top1 = (here.indexOf(root) === 0 ? here.slice(root.length) : '').split(/[\/?#]/)[0], dest = top1 && !/\./.test(top1) && !KEEP.test(top1) ? oldTo(here) || GATE : '';
    if (dest) { try { w.OLYMPUS_GATE_NAV = 1; w.location.replace(dest.replace(/(#.*)?$/, '?from=' + encodeURIComponent(top1) + '$1')); return; } catch (e) {} }
  }
  function fixLink(a) {
    var h = a && a.getAttribute && a.getAttribute('href'); if (!h || /^(#|javascript:|mailto:|tel:|sms:|data:|blob:)/i.test(h)) return;
    var to = oldTo(h); if (!to) return;
    a.setAttribute('href', to); if (!a.hasAttribute('data-gn-was')) a.setAttribute('data-gn-was', h.slice(0, 160));
  }
  function fixAll(n) {
    if (!PERSON || !n || n.nodeType !== 1) return;
    if (n.tagName === 'A') fixLink(n);
    var l = n.querySelectorAll ? n.querySelectorAll('a[href]') : []; for (var i = 0; i < l.length; i++) fixLink(l[i]);
  }
  function watchLinks() {
    if (!PERSON) return;
    fixAll(d.documentElement);
    if (!w.MutationObserver) return;
    new w.MutationObserver(function (ms) {
      for (var i = 0; i < ms.length; i++) {
        var m = ms[i];
        if (m.type === 'attributes') { if (m.target && m.target.tagName === 'A') fixLink(m.target); }
        else for (var j = 0; j < m.addedNodes.length; j++) fixAll(m.addedNodes[j]);
      }
    }).observe(d.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['href'] });
  }
  var appId = (function () {
    var a = me && me.getAttribute('data-app'); if (a) return a;
    var o = d.querySelector('script[data-app]'); if (o) return o.getAttribute('data-app');
    var m = /\/([a-z0-9-]+)\/(index\.html)?$/.exec(w.location.pathname || ''); return m ? m[1] : '';
  })();
  var S = { placed: false, sheet: null, opener: null, cat: null, catTried: false };
  // the old Greek app names (gate-catalog's 'name' column); tests/test_no_greek_theme.py reads this list
  var GREEK = /^(Ares|Stoa|Hestia|Helios|Delphi|Pythia|Kairos|Oracle|Pantheon|Pheme|Chronos|(The )?Four Pillars|Argus|Aegis|Pnyx|Labyrinth|Demeter|Fates|Moirai|Odeon|Nemesis|Kronos|Apollo|Mnemosyne|Kratos|Dionysus|Sibyl|Harmonia|Hermes|Hera|Chrysos|Argo|Plutus|Oikos|Mercury|Lyceum|Nike|Clio|Athena|Hephaestus|Prometheus|Daphne|Pinakes|Ergasterion|Symposium|Polis|Colosseum|Tyche|Agora( Gallery)?|Aether|Olympus HQ)$/;

  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function sv(tag, attrs) { var e = d.createElementNS(NS, tag); for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) e.setAttribute(k, attrs[k]); return e; }
  function clear(n) { while (n && n.firstChild) n.removeChild(n.firstChild); }
  function recent() { try { var r = JSON.parse(w.localStorage.getItem(KEY) || '[]'); return r instanceof Array ? r.filter(function (x) { return typeof x === 'string'; }) : []; } catch (e) { return []; } }
  function remember(id) { if (!id) return; try { var r = recent().filter(function (x) { return x !== id; }); r.unshift(id); w.localStorage.setItem(KEY, JSON.stringify(r.slice(0, 8))); } catch (e) { /* private mode */ } }
  function pins() { try { var r = JSON.parse(w.localStorage.getItem(PINS) || '[]'); return r instanceof Array ? r.filter(function (x) { return typeof x === 'string'; }) : []; } catch (e) { return []; } }
  function togglePin(id) { try { var r = pins(), i = r.indexOf(id); if (i >= 0) r.splice(i, 1); else r.push(id); w.localStorage.setItem(PINS, JSON.stringify(r.slice(0, 12))); } catch (e) { /* private mode */ } }
  function hrefOf(a) { var p = a.path || ''; return root + (p === '' ? 'index.html' : /\/$/.test(p) ? p + 'index.html' : p); }
  function searchIcon(cls) { var s = sv('svg', { 'class': cls || 'gn-ic', viewBox: '0 0 24 24', 'aria-hidden': 'true' }); s.appendChild(sv('circle', { cx: '10.5', cy: '10.5', r: '6.5' })); s.appendChild(sv('path', { d: 'M15.5 15.5 21 21' })); return s; }
  function backIcon() { var s = sv('svg', { 'class': 'gn-ic', viewBox: '0 0 24 24', 'aria-hidden': 'true' }); s.appendChild(sv('path', { d: 'M15 5l-7 7 7 7' })); return s; }

  /* THE NEW CHROME (day-1218-oldlook, owner 2026-12-18: "getting rid of all this old stuff there's still ways to get to it and I don't want
     anything with it"): on a page of the current app (a KEEP folder: nq, journal, kalshi, ledger, business, settings, pc ...) there is no
     breadcrumb, no "Go to" and no "Main copy" chips any more, for a person and for automation alike: the page wears the Renaissance
     pages' own frame (../renaissance/chrome.js: "‹ <area>" + the light / dark button on top, the tab bar at the bottom). The old shells
     (gate/, hub/, the old JARVIS screen) and the retired apps keep the old row for their own suites (a person never sees them: forwarded
     above). The link fixing below stays for everyone. Guard: tests/test_no_old_nav.py. */
  var HERE = (w.location.href.indexOf(root) === 0 ? w.location.href.slice(root.length) : '').split(/[?#]/)[0];
  var TOPDIR = HERE.split('/')[0];
  var NEWCHROME = !framed && KEEP.test(TOPDIR) && TOPDIR !== 'renaissance' && !/^jarvis\/(index\.html)?$/.test(HERE)
    && !d.documentElement.hasAttribute('data-oc-off');   // the NQ lab frame (v5) keeps its own
  function newChrome() {
    if (w.OlyChrome || d.querySelector('script[src*="renaissance/chrome.js"]')) return;
    var s = d.createElement('script'); s.src = root + 'renaissance/chrome.js?v=34'; s.async = true; (d.head || d.documentElement).appendChild(s);
  }
  if (appId !== 'hub' && appId !== 'arena-page') remember(appId);
  w.OLYMPUS_GATE_NAV = { v: 1, gate: GATE, app: appId, open: function () { openSheet(null); }, close: closeSheet, placed: function () { return S.placed; }, person: PERSON, oldTo: oldTo, newChrome: NEWCHROME };
  if (framed) return;

  /* ------------------------------------------------------------------------------------------ the look (AGORA tokens, with their values as fallbacks) */
  var CSS = [
    '.gn-row{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:44px;margin:0 0 6px;padding:0}',
    '.gn-row.gn-own{padding:calc(env(safe-area-inset-top,0px) + 4px) calc(env(safe-area-inset-right,0px) + 12px) 0 calc(env(safe-area-inset-left,0px) + 12px)}',
    '.gn-back{display:inline-flex;align-items:center;gap:2px;min-height:44px;min-width:44px;padding:0 10px 0 2px;border-radius:12px;color:var(--ag-gold,var(--oly-th-a8, #d7dbe1));font:600 1.0625rem/1 var(--ag-sans,-apple-system,system-ui,sans-serif);text-decoration:none;-webkit-touch-callout:none}',
    '.gn-ic{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;flex:none}',
    '.gn-go{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;min-width:44px;padding:0 14px;border-radius:999px;border:1px solid var(--ag-line,var(--oly-th-n8, #2c2f33));background:rgba(var(--oly-th-n4-rgb, 23, 25, 28),.82);color:var(--ag-text,var(--oly-th-n37, #f3f3f5));font:600 .9375rem/1 var(--ag-sans,-apple-system,system-ui,sans-serif);cursor:pointer;-webkit-tap-highlight-color:transparent;white-space:nowrap}',
    '.gn-go .gn-ic{width:17px;height:17px;stroke:var(--ag-gold,var(--oly-th-a8, #d7dbe1))}',
    '.gn-go.gn-icon{padding:0;width:44px;border-color:transparent;background:transparent}',
    '.tags .gn-go,.gn-slot .gn-go{margin-left:2px}',
    'main#app>header.top.ag-hasnav>.gn-slot{grid-column:2;grid-row:1;align-self:center;display:flex;gap:6px}',
    '.gn-scrim{position:fixed;inset:0;z-index:9500;background:rgba(var(--oly-th-n1-rgb, 10, 11, 12),.62)}',
    '.gn-scrim[hidden],.gn-sheet[hidden]{display:none}',
    '.gn-sheet{position:fixed;z-index:9501;left:0;right:0;bottom:0;max-width:560px;margin:0 auto;max-height:calc(100% - env(safe-area-inset-top,0px) - 24px);display:flex;flex-direction:column;box-sizing:border-box;',
    '  border:1px solid var(--ag-line-gold,rgba(var(--oly-th-a8-rgb, 215, 219, 225),.42));border-bottom:0;border-radius:22px 22px 0 0;background:var(--ag-s1,var(--oly-th-n4, #17191c));color:var(--ag-text,var(--oly-th-n37, #f3f3f5));box-shadow:0 -10px 30px rgba(0,0,0,.45);',
    '  padding:8px calc(env(safe-area-inset-right,0px) + 16px) 0 calc(env(safe-area-inset-left,0px) + 16px);font:400 1rem/1.4 var(--ag-sans,-apple-system,system-ui,sans-serif);text-align:left}',
    '.gn-sheet *{box-sizing:border-box}',
    '.gn-head{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:2px 0 10px}',
    '.gn-head h2{margin:0;font:600 1.375rem/1.15 var(--ag-serif,var(--oly-th-display, Inter, -apple-system, BlinkMacSystemFont, system-ui, Roboto, Arial, sans-serif));color:var(--ag-text,var(--oly-th-n37, #f3f3f5))}',
    '.gn-close{min-height:44px;min-width:64px;padding:0 14px;border-radius:12px;border:1px solid var(--ag-line,var(--oly-th-n8, #2c2f33));background:var(--ag-s2,var(--oly-th-n5, #1f2124));color:var(--ag-text,var(--oly-th-n37, #f3f3f5));font:600 1rem/1 inherit;cursor:pointer}',
    '.gn-search{position:relative;margin:0 0 6px}',
    '.gn-search .gn-ic{position:absolute;left:13px;top:50%;margin-top:-10px;color:var(--ag-muted,var(--oly-th-n24, #a2a7af));pointer-events:none}',
    '.gn-search input{display:block;width:100%;min-height:48px;padding:0 12px 0 42px;border-radius:14px;border:1px solid var(--ag-line,var(--oly-th-n8, #2c2f33));background:var(--ag-s0,var(--oly-th-n3, #101214));color:var(--ag-text,var(--oly-th-n37, #f3f3f5));font:400 1.0625rem/1.2 inherit;-webkit-appearance:none;appearance:none}',
    '.gn-search input:focus{outline:none;border-color:var(--ag-gold,var(--oly-th-a8, #d7dbe1))}',
    '.gn-search input::placeholder{color:var(--ag-muted,var(--oly-th-n24, #a2a7af));opacity:1}',
    '.gn-body{overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;padding:0 0 calc(env(safe-area-inset-bottom,0px) + 20px)}',
    '.gn-sec{margin:14px 0 6px;color:var(--ag-gold,var(--oly-th-a8, #d7dbe1));font:600 .9375rem/1.2 var(--ag-serif,var(--oly-th-display, Inter, -apple-system, BlinkMacSystemFont, system-ui, Roboto, Arial, sans-serif))}',
    '.gn-list{display:flex;flex-direction:column;border:1px solid var(--ag-line,var(--oly-th-n8, #2c2f33));border-radius:16px;background:var(--ag-s0,var(--oly-th-n3, #101214));overflow:hidden}',
    '.gn-item{display:flex;align-items:center;gap:12px;min-height:56px;padding:8px 14px;color:var(--ag-text,var(--oly-th-n37, #f3f3f5));text-decoration:none;border-top:1px solid rgba(var(--oly-th-n8-rgb, 44, 47, 51),.7)}',
    '.gn-item:first-child{border-top:0}',
    '.gn-item b{display:block;font:600 1rem/1.25 inherit}',
    '.gn-item small{display:block;color:var(--ag-muted,var(--oly-th-n24, #a2a7af));font-size:.8125rem;line-height:1.3}',
    '.gn-item.gn-gate{background:linear-gradient(180deg,var(--ag-s2,var(--oly-th-n5, #1f2124)),var(--ag-s1,var(--oly-th-n4, #17191c)))}',
    '.gn-item.gn-mapi{background:linear-gradient(180deg,var(--ag-s2,var(--oly-th-n5, #1f2124)),var(--ag-s1,var(--oly-th-n4, #17191c)))}.gn-item.gn-mapi b{color:var(--ag-gold,var(--oly-th-a8, #d7dbe1))}',
    '.gn-item.gn-gate b{font-family:var(--ag-serif,var(--oly-th-display, Inter, -apple-system, BlinkMacSystemFont, system-ui, Roboto, Arial, sans-serif));font-size:1.125rem;color:var(--ag-gold,var(--oly-th-a8, #d7dbe1))}',
    '.gn-dists{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}',
    '.gn-dist{display:flex;flex-direction:column;justify-content:center;min-height:56px;padding:6px 14px;border-radius:14px;border:1px solid var(--ag-line,var(--oly-th-n8, #2c2f33));background:var(--ag-s2,var(--oly-th-n5, #1f2124));color:var(--ag-text,var(--oly-th-n37, #f3f3f5));text-decoration:none;font:600 1rem/1.2 var(--ag-serif,var(--oly-th-display, Inter, -apple-system, BlinkMacSystemFont, system-ui, Roboto, Arial, sans-serif))}',
    '.gn-dist small{display:block;margin-top:2px;color:var(--ag-muted,var(--oly-th-n24, #a2a7af));font:400 .75rem/1.25 var(--ag-sans,-apple-system,system-ui,sans-serif)}',
    '.gn-dist.gn-here{border-color:var(--ag-gold,var(--oly-th-a8, #d7dbe1))}',
    '.gn-crumbs{display:flex;align-items:center;min-width:0;max-width:100%;gap:0;overflow:hidden}',
    'main#app>header.top.ag-hasnav>.gn-crumbs{grid-column:1;grid-row:1;justify-self:start}',
    '.gn-crumbs>.ag-navback,.gn-crumbs>.gn-back,.gn-crumbs>a.olyback{flex:none}',
    '.gn-sep{flex:none;padding:0 3px;color:var(--ag-muted,var(--oly-th-n24, #a2a7af));font:400 1.0625rem/1 var(--ag-sans,-apple-system,system-ui,sans-serif)}',
    '.gn-crumb{display:inline-block;min-height:44px;min-width:44px;padding:0 6px;border-radius:10px;color:var(--ag-gold,var(--oly-th-a8, #d7dbe1));font:600 .9375rem/44px var(--ag-sans,-apple-system,system-ui,sans-serif);text-decoration:none;white-space:nowrap;flex:0 1 auto;overflow:hidden;text-overflow:ellipsis}',   // night-siteqa: on a 390 px phone the hub name ends in "..." instead of a hard cut ("Bots & Eva")
    '.gn-cur{flex:0 3 auto;min-width:0;padding:0 4px;color:var(--ag-soft,var(--oly-th-n30, #c8ccd2));font:400 .9375rem/1.1 var(--ag-sans,-apple-system,system-ui,sans-serif);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.gn-crumb:empty,.gn-cur:empty,.gn-sep.gn-off{display:none}',
    '.gn-crumbs.gn-tight>.gn-sep+.gn-crumb+.gn-sep,.gn-crumbs.gn-tight>.gn-cur,.gn-crumbs.gn-tight2>.gn-sep,.gn-crumbs.gn-tight2>.gn-crumb{display:none}',
    '.gn-row,.gn-crumbs,.gn-facts{position:relative;z-index:40;pointer-events:auto}',   // above a page's full-screen 3D scene (Fates' canvas covered the Home link: day-a11y 2026-11-21)
    '.gn-facts{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 8px;padding:0 2px;color:var(--ag-muted,var(--oly-th-n24, #a2a7af));font:400 .8125rem/1.3 var(--ag-sans,-apple-system,system-ui,sans-serif)}',
    '.gn-fchip{display:inline-flex;align-items:center;min-height:44px;padding:0 12px;border-radius:999px;border:1px solid var(--ag-line,var(--oly-th-n8, #2c2f33));color:var(--ag-gold,var(--oly-th-a8, #d7dbe1));font-weight:600;text-decoration:none;white-space:nowrap}',
    '.gn-row.gn-own+.gn-facts{padding:0 calc(env(safe-area-inset-right,0px) + 14px) 0 calc(env(safe-area-inset-left,0px) + 14px)}',
    '.gn-empty{margin:10px 2px;color:var(--ag-soft,var(--oly-th-n30, #c8ccd2))}',
    '.gn-where{display:block;color:var(--ag-gold,var(--oly-th-a8, #d7dbe1));font-size:.75rem;line-height:1.3}',
    '.gn-pin{display:flex;align-items:center;gap:10px;width:100%;min-height:48px;margin:2px 0 0;padding:0 14px;border-radius:14px;border:1px solid var(--ag-line,var(--oly-th-n8, #2c2f33));background:transparent;color:var(--ag-text,var(--oly-th-n37, #f3f3f5));font:600 .9375rem/1.2 var(--ag-sans,-apple-system,system-ui,sans-serif);text-align:left;cursor:pointer}',
    '.gn-pin i{font-style:normal;font-size:1.25rem;color:var(--ag-gold,var(--oly-th-a8, #d7dbe1))}',
    '.gn-pin[aria-pressed="true"]{border-color:var(--ag-gold,var(--oly-th-a8, #d7dbe1))}',
    'html.gn-locked,html.gn-locked body{overflow:hidden}',
    '@media (prefers-reduced-motion:no-preference){.gn-sheet.gn-in{animation:gn-up .34s cubic-bezier(.2,.7,.2,1)}.gn-scrim.gn-in{animation:gn-fade .26s ease-out}.gn-go:active,.gn-back:active{opacity:.6}}',
    '@keyframes gn-up{from{transform:translateY(100%)}to{transform:none}}@keyframes gn-fade{from{opacity:0}to{opacity:1}}',
    '@media (max-width:359px){.gn-go:not(.gn-icon) span{display:none}.gn-go:not(.gn-icon){padding:0;width:44px}}'
  ].join('\n');

  /* ------------------------------------------------------------------------------------------ the top row */
  function goButton(iconOnly) {
    var b = el('button', 'gn-go' + (iconOnly ? ' gn-icon' : '')); b.type = 'button';
    b.setAttribute('aria-haspopup', 'dialog'); b.setAttribute('aria-label', 'Go to another app'); b.setAttribute('data-gn', 'go');
    b.appendChild(searchIcon()); if (!iconOnly) b.appendChild(el('span', '', 'Go to'));
    b.addEventListener('click', function () { if (PERSON) { w.location.href = GATE + '#map'; return; } openSheet(b); });   // a person: Home's Everything list
    return b;
  }
  function toGate(a, arrowText) {   // an existing back link becomes the way home (the Gate)
    a.href = GATE; a.setAttribute('aria-label', 'Back to Home'); a.title = 'Home: right now and your hubs'; a.setAttribute('data-gn', 'gate');
    var label = a.querySelector('span');
    if (label && a.querySelector('svg')) label.textContent = 'Home'; else a.textContent = (arrowText || '◂') + ' Home';
  }
  function gateLink() { var a = el('a', 'gn-back'); a.href = GATE; a.setAttribute('aria-label', 'Back to Home'); a.setAttribute('data-gn', 'gate'); a.appendChild(backIcon()); a.appendChild(el('span', '', 'Home')); return a; }
  /* the breadcrumb: Home > Hub > app. The back link moves into it; the hub and the app are filled once the catalog is here */
  function crumbsAround(back) {
    var nav = el('nav', 'gn-crumbs'); nav.setAttribute('aria-label', 'Breadcrumb'); nav.setAttribute('data-gn', 'crumbs');
    back.parentNode.insertBefore(nav, back); nav.appendChild(back);
    var s1 = el('span', 'gn-sep gn-off', '›'), hub = el('a', 'gn-crumb'), s2 = el('span', 'gn-sep gn-off', '›'), cur = el('span', 'gn-cur');
    s1.setAttribute('aria-hidden', 'true'); s2.setAttribute('aria-hidden', 'true'); hub.setAttribute('data-gn', 'hub'); cur.setAttribute('aria-current', 'page');
    nav.appendChild(s1); nav.appendChild(hub); nav.appendChild(s2); nav.appendChild(cur);
    S.crumbs = { nav: nav, s1: s1, hub: hub, s2: s2, cur: cur };
    return nav;
  }
  function hubParam() { var m = /[?&]h=([a-z]+)/.exec(w.location.search || ''); return m ? m[1] : ''; }
  function fillCrumbs() {
    var K = S.crumbs, C = S.cat; if (!K || !C) return;
    var H = null, label = '', href = '';
    // ORGANIZE (2026-11-21): Home > ARENA > app (the six arenas of the Home + Everything else); the hub crumb is the fallback for an older catalog
    var X = C.arenaCrumb ? C.arenaCrumb(appId) : null;
    if (appId === 'arena-page' && C.arena) {   // hub/arena.html?a=<arena>: Home > the arena (this page)
      var m = /[?&]a=([a-z]+)/.exec(w.location.search || ''), A = m ? C.arena(m[1]) : null;
      if (A) { K = S.crumbs; K.hub.textContent = A.name; K.hub.href = PERSON ? oldTo(w.location.href) || GATE : w.location.href; K.hub.setAttribute('aria-current', 'page'); K.s1.className = 'gn-sep'; fitCrumbs(); }
      return;
    }
    var P = spotHere(C), PA = P ? C.arena(P.arena) : null;   // day-olyorg: a page inside an app (Market Brain, My MFFU Accounts, Bot brains) reads Home > its group > its name, as on Home and the map
    if (PA) { H = { name: PA.name, line: PA.line }; href = root + 'hub/arena.html?a=' + PA.id; label = P.label; }
    else if (X) { H = { name: X.arenaName, line: '' }; href = root + X.path; label = X.front ? '' : X.app; }
    else if (appId === 'hub') { H = C.hub ? C.hub(hubParam()) : null; if (H) href = root + 'hub/index.html?h=' + H.id; }
    else if (C.crumbOf) { var c = C.crumbOf(appId); if (c) { H = C.hub(c.hub); href = root + c.path; label = c.app; } }
    plainTitle(C);
    if (!H) return;
    if (PERSON) href = oldTo(href) || href;   // a person: the matching new tab, never hub/arena.html
    facts(C);
    K.hub.textContent = H.name; K.hub.href = href; K.hub.title = H.name + (H.line ? ': ' + H.line : ': every app in this arena');
    K.s1.className = 'gn-sep';
    if ((appId === 'hub' && !PA) || !label) { fitCrumbs(); return; }
    K.cur.textContent = label; K.s2.className = 'gn-sep';
    fitCrumbs();
  }
  /* PLAIN NAMES (owner 2026-12-15, "I want all that Greek themed removed"): the shell's compact bar and the tab title say the catalog's plain name
     (gate-catalog label) where the page still says its old Greek name; the page's own words are never touched otherwise */
  function plainTitle(C) {
    var a = C && C.byId ? C.byId(appId) : null; if (!a || !a.label || !a.name || a.label === a.name || !GREEK.test(a.name)) return;
    var same = function (t) { return String(t || '').replace(/^\s+|\s+$/g, '').toLowerCase() === a.name.toLowerCase(); };
    var bar = d.querySelector('.ag-appbar-title'); if (bar && same(bar.textContent)) bar.textContent = a.label;
    if (same(d.title) || same(String(d.title || '').split(/\s[·|:-]\s/)[0])) d.title = a.label;
  }
  /* the spot this page is (gate-catalog SPOTS, a path without '#': nq/market.html, business/mffu.html, nq/brains.html ...), else null */
  function spotHere(C) {
    if (!C || !C.spots || !C.arena) return null;
    try {
      var p = new w.URL(w.location.href).pathname, r = new w.URL(root).pathname;
      if (p.indexOf(r) !== 0) return null; p = p.slice(r.length);
      for (var i = 0; i < C.spots.length; i++) if (C.spots[i].path === p) return C.spots[i];
    } catch (e) { /* an old browser: the app's own crumb */ }
    return null;
  }
  /* one place per fact (2026-11-21): a page that also shows the accounts / the payout / the 7-day clocks says where the one true copy lives */
  function facts(C) {
    if (S.facts || !C.factsOn || !S.crumbs) return;
    var list = C.factsOn(appId); S.facts = true; if (!list.length) return;
    var p = el('p', 'gn-facts'); p.setAttribute('data-gn', 'facts');
    p.appendChild(el('span', 'gn-fl', 'Main copy:'));
    var by = {}, order = [];
    list.forEach(function (f) { var k = f.path || f.app.id; if (!by[k]) { by[k] = { href: f.path ? root + f.path : hrefOf(f.app), name: f.name || f.app.name, labels: [], facts: [] }; order.push(k); } by[k].labels.push(f.label); by[k].facts.push(f.fact); });
    order.forEach(function (k) {
      var g = by[k], a = el('a', 'gn-fchip', g.labels.join(', ') + ' › ' + g.name); a.href = g.href; a.setAttribute('data-fact', g.facts.join(' '));
      a.title = g.labels.join(', ') + ': the one true copy is ' + g.name; p.appendChild(a);
    });
    var nav = S.crumbs.nav, box = (nav.closest && nav.closest('header')) || nav.parentNode;   // under the page's header (or our own row), never inside its grid
    if (box && box.parentNode) box.parentNode.insertBefore(p, box.nextSibling);
  }
  /* a retired app opens its replacement (?stay=1 keeps it) */
  function retire(C) {
    // an automated browser (navigator.webdriver: the old pages' own tests) keeps the page; tests/test_olympus_nav.py checks the redirect as a real phone
    if (framed || !C || !C.replacementOf || /[?&]stay=1/.test(w.location.search || '') || (w.navigator && w.navigator.webdriver)) return false;
    var r = C.replacementOf(appId); if (!r) return false;
    try { w.location.replace(hrefOf(r) + '?from=' + encodeURIComponent(appId)); return true; } catch (e) { return false; }
  }
  function fitCrumbs() {
    var K = S.crumbs, n = K && K.nav; if (!n) return;
    var cut = function (e) { return !!(e && e.textContent && e.scrollWidth > e.clientWidth); };
    var over = function () { return n.scrollWidth > n.clientWidth || cut(K.hub) || cut(K.cur); };
    n.classList.remove('gn-tight', 'gn-tight2');
    if (over()) { n.classList.add('gn-tight'); if (over()) n.classList.add('gn-tight2'); }
  }
  function topOf(n) { var r = n.getBoundingClientRect(); return r.top + (w.pageYOffset || 0); }
  function place() {
    if (S.placed || !d.body) return;
    var st = el('style'); st.setAttribute('data-gn', 'css'); st.textContent = CSS; d.head.appendChild(st);
    var head = d.querySelector('main#app > header.top') || d.querySelector('header.top') || d.querySelector('header');
    // 1. the AGORA shell's back row: "< Olympus" -> "< Gate", Go to on the right of the same row
    var nb = head && head.querySelector(':scope > .ag-navback');
    if (nb) {
      toGate(nb); crumbsAround(nb);
      var tags = head.querySelector(':scope > .tags');
      if (tags) tags.appendChild(goButton(false)); else { var slot = el('div', 'gn-slot'); slot.appendChild(goButton(false)); head.appendChild(slot); }
    } else {
      // 2. an own "Olympus" back link near the top of the page (e.g. Kalshi's): it becomes the Gate link, inside a row with Go to
      var own = null, cands = d.querySelectorAll('a.olyback, a[href="../jarvis/"], a[href="../jarvis/index.html"]');
      for (var i = 0; i < cands.length && !own; i++) if (/olympus/i.test(cands[i].textContent || '') && topOf(cands[i]) < 200) own = cands[i];
      if (own) {
        var row = el('div', 'gn-row'); own.parentNode.insertBefore(row, own); row.appendChild(own); toGate(own, '←'); crumbsAround(own); row.appendChild(goButton(false));
      } else {
        // 3. no back link: a slim row of our own, in the page flow. A header that floats over a scene as a panel (Cities) takes it as its first line;
        //    a header that floats as a row over a full-bleed picture (Polis over its sky) gets the row above that picture, so nothing is covered.
        // a page that reserved the row from its first paint (<div class="gn-row" data-gn-slot>, hub/index.html: perf ask 2026-11-20, CLS 0) gets it filled in place
        var slot0 = d.querySelector('[data-gn-slot]');
        if (slot0 && !slot0.firstChild) { var gl0 = gateLink(); slot0.appendChild(gl0); crumbsAround(gl0); slot0.appendChild(goButton(false)); slot0.removeAttribute('aria-hidden'); }
        var row2 = slot0 ? null : el('div', 'gn-row'), gl = slot0 ? null : gateLink(); if (row2) { row2.appendChild(gl); crumbsAround(gl); row2.appendChild(goButton(false)); }
        var cs = !row2 ? null : head ? w.getComputedStyle(head) : null, floats = cs && /fixed|absolute|sticky/.test(cs.position || '');
        var rowFlex = cs && /flex/.test(cs.display || '') && !/column/.test(cs.flexDirection || '');
        var host = floats && rowFlex && head.offsetParent && head.offsetParent !== d.body && head.offsetParent.parentNode ? head.offsetParent : null;
        if (!row2) { /* filled the reserved slot */ }
        else if (host) { row2.className += ' gn-own'; host.parentNode.insertBefore(row2, host); }
        else if (floats) head.insertBefore(row2, head.firstChild);
        else if (head && head.parentNode) head.parentNode.insertBefore(row2, head);
        else { row2.className += ' gn-own'; d.body.insertBefore(row2, d.body.firstChild); }
      }
    }
    // the compact bar of the AGORA shell (shown once the title scrolls away): the same two ways
    var bar = d.querySelector('.ag-appbar');
    if (bar) {
      var bb = bar.querySelector('.ag-navback'); if (bb) toGate(bb);
      var end = bar.querySelector('.ag-appbar-end'); if (end) { var g = goButton(true); g.tabIndex = -1; end.appendChild(g); }
    }
    S.placed = true;
    loadCatalog(function () { if (retire(S.cat)) return; fillCrumbs(); if (S.sheet) refresh(); });
    w.addEventListener('resize', function () { if (S.crumbs) fitCrumbs(); });
    w.setTimeout(function () { if (S.crumbs) fitCrumbs(); }, 1800);   // again once the page's own chips (DEMO / LITE / Refresh) have landed
    try { if (d.fonts && d.fonts.ready) d.fonts.ready.then(function () { if (S.crumbs) fitCrumbs(); }); } catch (e) { /* old browsers */ }
  }

  /* ------------------------------------------------------------------------------------------ the catalog (the Gate's list; the generated apps list if it is missing) */
  function loadCatalog(then) {
    if (w.OLYMPUS_GATE && w.OLYMPUS_GATE.hubs) { S.cat = w.OLYMPUS_GATE; if (then) then(); return; }
    if (S.catTried) { if (then) then(); return; }
    S.catTried = true;
    var s = el('script'); s.src = root + 'olympus/gate-catalog.js?v=nv25'; s.async = true;
    s.onload = function () { S.cat = w.OLYMPUS_GATE || null; if (then) then(); else refresh(); };
    s.onerror = function () {
      var s2 = el('script'); s2.src = root + 'olympus/apps-list.js'; s2.async = true;
      s2.onload = function () { S.cat = fromList(w.OLYMPUS_APPS_LIST); if (then) then(); else refresh(); };
      s2.onerror = function () { if (then) then(); };
      d.head.appendChild(s2);
    };
    d.head.appendChild(s);
  }
  function fromList(L) {
    if (!(L instanceof Array)) return null;
    var apps = L.map(function (r, i) { return { id: r.id === 'zenith' ? 'today' : r.id, path: r.path || '', name: r.name, label: r.name, line: r.purpose || '', district: r.group, section: 'top', words: '', rank: i }; });
    return { apps: apps, byId: function (id) { for (var i = 0; i < apps.length; i++) if (apps[i].id === id) return apps[i]; return null; },
      find: function (q) { var t = String(q || '').toLowerCase(); return apps.filter(function (a) { return (a.name + ' ' + a.line + ' ' + a.id).toLowerCase().indexOf(t) >= 0; }).slice(0, 8); } };
  }

  /* ------------------------------------------------------------------------------------------ the sheet */
  function item(a, cls) {
    var r = el('a', 'gn-item' + (cls ? ' ' + cls : '')); r.href = hrefOf(a); r.setAttribute('data-app', a.id);
    var t = el('span'); t.appendChild(el('b', '', a.label || a.name));
    var sub = a.line || '';   // plain words only (owner 2026-12-15): the old Greek name is still found by the search, never shown
    if (sub) t.appendChild(el('small', '', sub));
    r.appendChild(t);
    r.addEventListener('click', function () { remember(a.id); });
    return r;
  }
  function build() {
    var scrim = el('div', 'gn-scrim'), sh = el('section', 'gn-sheet');
    scrim.hidden = true; sh.hidden = true;
    sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true'); sh.setAttribute('aria-labelledby', 'gnH');
    var head = el('div', 'gn-head'), h = el('h2', '', 'Go to'); h.id = 'gnH';
    var close = el('button', 'gn-close', 'Close'); close.type = 'button'; close.setAttribute('aria-label', 'Close');
    head.appendChild(h); head.appendChild(close);
    var box = el('div', 'gn-search'), inp = el('input'); inp.type = 'search'; inp.id = 'gnQ';
    inp.setAttribute('placeholder', 'chart, payouts, brain, kalshi... (or > payouts)'); inp.setAttribute('aria-label', 'Find an app'); inp.setAttribute('autocomplete', 'off'); inp.setAttribute('autocapitalize', 'off'); inp.setAttribute('spellcheck', 'false'); inp.setAttribute('enterkeyhint', 'go');
    box.appendChild(searchIcon()); box.appendChild(inp);
    var body = el('div', 'gn-body'); body.setAttribute('aria-live', 'polite');
    sh.appendChild(head); sh.appendChild(box); sh.appendChild(body);
    d.body.appendChild(scrim); d.body.appendChild(sh);
    close.addEventListener('click', closeSheet); scrim.addEventListener('click', closeSheet);
    inp.addEventListener('input', refresh);
    inp.addEventListener('keydown', function (e) { if (e.key !== 'Enter') return; var f = body.querySelector('a.gn-item[data-app]'); if (f && inp.value) { e.preventDefault(); remember(f.getAttribute('data-app')); w.location.href = f.href; } });
    d.addEventListener('keydown', function (e) {
      if (!S.sheet) return;
      if (e.key === 'Escape' || e.key === 'Esc') { e.preventDefault(); closeSheet(); return; }
      if (e.key !== 'Tab') return;
      var f = sh.querySelectorAll('a[href], button, input'); if (!f.length) return;
      if (e.shiftKey && d.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && d.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
    });
    var y0 = null;
    head.addEventListener('touchstart', function (e) { y0 = e.touches[0].clientY; }, { passive: true });
    head.addEventListener('touchmove', function (e) { if (y0 != null && e.touches[0].clientY - y0 > 70) { y0 = null; closeSheet(); } }, { passive: true });
    S.sheet = null; S.el = { scrim: scrim, sh: sh, inp: inp, body: body, close: close };
  }
  function refresh() {
    if (!S.el) return;
    var body = S.el.body, q = (S.el.inp.value || '').replace(/^\s+|\s+$/g, '').replace(/^>\s*/, ''), C = S.cat; clear(body);   // day-olyorg: '> payouts' works like a command line
    if (q) {
      var F = C && C.findAll ? C.findAll(q, 8) : { hubs: [], actions: [], apps: C ? C.find(q, 8) : [], tabs: [] }, hits = F.apps;
      var SPT = C && C.findPlaces ? C.findPlaces(q, 8).filter(function (x) { return x.kind === 'spot'; }).slice(0, 3) : [];   // the pages inside apps (NQ chart, Market Brain, My MFFU Accounts)
      var plain = function (href, label, line, where, attr, val) { var r = el('a', 'gn-item'); r.href = href; r.setAttribute(attr, val); var t = el('span'); t.appendChild(el('b', '', label)); t.appendChild(el('small', '', line)); t.appendChild(el('span', 'gn-where', where)); r.appendChild(t); return r; };
      if (hits.length || F.hubs.length || F.actions.length || F.tabs.length || SPT.length) {
        var l = el('div', 'gn-list');
        var nz = function (s) { return C.norm ? C.norm(s || '') : String(s || '').toLowerCase(); }, nq = nz(q);   // a page named by the words typed comes first unless an app / hub / shortcut has that name; otherwise right after the best app (as on Home)
        var named = F.hubs.concat(hits).some(function (a) { return nz(a.name).indexOf(nq) === 0; }) || F.actions.some(function (x) { return nz(x.label).indexOf(nq) === 0; });
        var spotRow = function (x) { var g = C.arena ? C.arena(x.arena) : null; l.appendChild(plain(root + x.path, x.label, x.line, g ? 'in ' + g.name : 'a page', 'data-spot', x.id)); };
        var first = named ? [] : SPT.filter(function (x) { return nz(x.label).indexOf(nq) === 0; }), later = SPT.filter(function (x) { return first.indexOf(x) < 0; });
        first.forEach(spotRow);
        F.hubs.forEach(function (h) { l.appendChild(plain(root + 'hub/index.html?h=' + h.id, h.name, h.line, 'a hub', 'data-hub', h.id)); });
        F.actions.forEach(function (x) { l.appendChild(plain(root + x.path, x.label, x.line, 'a shortcut', 'data-act', x.id)); });
        hits.forEach(function (a, i) { l.appendChild(item(a)); if (i === 0) later.forEach(spotRow); });
        if (!hits.length) later.forEach(spotRow);
        F.tabs.forEach(function (t) { l.appendChild(plain(root + t.path, t.label, t.line, 'a hub tab', 'data-tab', t.id)); });
        body.appendChild(l);
      }
      if (!(hits.length || F.hubs.length || F.actions.length || F.tabs.length || SPT.length)) body.appendChild(el('p', 'gn-empty', C ? 'Nothing found for "' + q + '". Try a plain word like money, risk or news.' : 'The app list did not load. Home below has every hub.'));
    }
    var home = function () { var g = el('div', 'gn-list'); g.style.marginTop = '12px'; g.appendChild(item({ id: 'gate', path: 'renaissance/home.html', label: 'Home', name: '', line: 'Right now, and your arenas' }, 'gn-gate')); body.appendChild(g); };
    if (q) { home(); return; }
    var here = appId === 'hub' ? hubParam() : (C && C.hubOf && C.hubOf(appId) ? C.hubOf(appId).id : '');
    var hubs = C && C.hubs ? C.hubs : [];
    if (C && C.byId) {   // Pinned first (the same list as the Gate), then a star to pin the app you are on
      var pl = pins().filter(function (id) { return id !== appId; }).map(C.byId).filter(Boolean);
      if (pl.length) { body.appendChild(el('h3', 'gn-sec', 'Pinned')); var pll = el('div', 'gn-list'); pl.forEach(function (a) { pll.appendChild(item(a)); }); body.appendChild(pll); }
      var mine = appId && appId !== 'hub' ? C.byId(appId) : null;
      if (mine) {
        var on = pins().indexOf(appId) >= 0, pb = el('button', 'gn-pin'); pb.type = 'button'; pb.setAttribute('aria-pressed', String(on)); pb.setAttribute('data-gn', 'pin');
        pb.appendChild(el('i', '', on ? '\u2605' : '\u2606')); pb.appendChild(el('span', '', on ? 'Pinned to Home (tap to unpin)' : 'Pin this app to Home'));
        pb.addEventListener('click', function () { togglePin(appId); refresh(); });
        body.appendChild(pb);
      }
    }
    var arenas = C && C.arenas ? C.arenas : [];
    if (C && C.mapOf) {   // day-olyorg 2026-12-07: 'Where is everything?' (hub/map.html: every group, app and page) one tap from any page
      var ml = el('div', 'gn-list'); ml.style.marginTop = '10px';
      var mi = item({ id: 'map', path: 'hub/map.html', label: 'Where is everything?', name: '', line: 'The map: every group, app and page, A to Z' }, 'gn-mapi'); mi.removeAttribute('data-app'); mi.setAttribute('data-gn', 'map');
      ml.appendChild(mi); body.appendChild(ml);
    }
    if (arenas.length) {   // ORGANIZE 2026-11-21 (day-olyorg 2026-12-07: the 8 groups): the same top level as Home, each opens its page (hub/arena.html)
      var hereA = appId === 'arena-page' ? ((/[?&]a=([a-z]+)/.exec(w.location.search || '') || [])[1] || '') : (C.arenaOf && C.arenaOf(appId) ? C.arenaOf(appId).id : '');
      body.appendChild(el('h3', 'gn-sec', 'Groups'));
      var dsa = el('div', 'gn-dists');
      arenas.forEach(function (x) {
        var a = el('a', 'gn-dist' + (x.id === hereA ? ' gn-here' : ''), x.name); a.href = root + 'hub/arena.html?a=' + x.id; a.setAttribute('data-arena', x.id);
        if (x.id === hereA) a.setAttribute('aria-current', 'page');
        a.appendChild(el('small', '', x.count + ' app' + (x.count === 1 ? '' : 's')));
        a.addEventListener('click', closeSheet);
        dsa.appendChild(a);
      });
      body.appendChild(dsa);
    } else if (hubs.length) {   // an older catalog without arenas
      body.appendChild(el('h3', 'gn-sec', 'Hubs'));
      var ds = el('div', 'gn-dists');
      hubs.forEach(function (h) {
        var a = el('a', 'gn-dist' + (h.id === here ? ' gn-here' : ''), h.name); a.href = root + 'hub/index.html?h=' + h.id; a.setAttribute('data-hub', h.id);
        if (h.id === here) a.setAttribute('aria-current', 'page');
        a.appendChild(el('small', '', h.size || (h.count + ' apps')));
        a.addEventListener('click', closeSheet);
        ds.appendChild(a);
      });
      body.appendChild(ds);
    }
    if (C) {
      var rec = recent().filter(function (id) { return id !== appId; }).map(C.byId).filter(function (a) { return a && a.section !== 'workshop' && a.district !== 'workshop'; }).slice(0, 6);
      if (rec.length) { body.appendChild(el('h3', 'gn-sec', 'Recent')); var rl = el('div', 'gn-list'); rec.forEach(function (a) { rl.appendChild(item(a)); }); body.appendChild(rl); }
    }
    if (C && C.az) { var azl = el('div', 'gn-list'); azl.style.marginTop = '12px'; var az = item({ id: 'az', path: 'gate/index.html#az', label: 'All apps A to Z', name: '', line: 'Every app in one list, with pins' }); az.removeAttribute('data-app'); az.setAttribute('data-gn', 'az'); azl.appendChild(az); body.appendChild(azl); }
    home();
  }
  function openSheet(opener) {
    if (!S.el) build();
    S.sheet = true; S.opener = opener || null;
    S.el.inp.value = ''; refresh();
    if (!S.cat) loadCatalog(refresh);
    S.el.scrim.hidden = false; S.el.sh.hidden = false;
    S.el.scrim.className = 'gn-scrim gn-in'; S.el.sh.className = 'gn-sheet gn-in';
    d.documentElement.className += ' gn-locked';
    try { S.el.close.focus({ preventScroll: true }); } catch (e) { S.el.close.focus(); }
  }
  function closeSheet() {
    if (!S.sheet || !S.el) return;
    S.sheet = null; S.el.scrim.hidden = true; S.el.sh.hidden = true;
    d.documentElement.className = d.documentElement.className.replace(/\s*gn-locked/g, '');
    if (S.opener && S.opener.focus) { try { S.opener.focus({ preventScroll: true }); } catch (e) { S.opener.focus(); } }
  }
  w.addEventListener('pageshow', function (e) { if (e.persisted) closeSheet(); });

  var go = function () { try { if (NEWCHROME) newChrome(); else place(); } catch (e) { /* the app works without it */ } try { watchLinks(); } catch (e) { /* the links stay as they are */ } };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', go); else go();

  // FX3D (night-fx3d 2026-12-07): pages that load gate-nav but not a11y.js (a11y.js loads it there) get olympus/btn3d.js too, after load, on idle
  (function () {
    try {
      if (!me || !me.src || d.querySelector('script[src*="a11y.js"]') || d.documentElement.getAttribute('data-btn3d') === 'off') return;
      var add = function () {
        if (w.OLYMPUS_BTN3D || d.querySelector('script[src*="btn3d.js"]')) return;
        var s = el('script', ''); s.src = new w.URL('btn3d.js?v=b4', me.src).href; s.async = true; (d.head || d.documentElement).appendChild(s);
      };
      var later = function () { if (w.requestIdleCallback) w.requestIdleCallback(add, { timeout: 1500 }); else setTimeout(add, 200); };
      if (d.readyState === 'complete') later(); else w.addEventListener('load', later, { once: true });
    } catch (e) { /* the app works without it */ }
  })();
})();
