/* NQ DASH v6 icon set (art director lane "design", 2026-12-03): ONE custom SVG line set, 24 x 24 grid, 1.7 stroke, round caps, currentColor.
   No emoji anywhere. NQX.icons.get('brain', {size: 22, label: 'Brain'}) -> <svg class="x-ico">; NQX.icons.names() -> the list.
   Dock order (v7): command trade accounts worlds brain core market ports journal perf system. Paths are drawn with setAttribute (no innerHTML). */
(function () {
  'use strict';
  var W = window, D = document, NS = 'http://www.w3.org/2000/svg';
  var NQX = W.NQX = W.NQX || {};
  /* each icon: a list of [tag, attrs]; 'p' = path d */
  var I = {
    /* ---- the dock ---- */
    command: [['circle', { cx: 12, cy: 12, r: 8 }], ['p', 'M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3'], ['p', 'M12 8.5 15.5 12 12 15.5 8.5 12z'], ['circle', { cx: 12, cy: 12, r: .9, f: 1 }]],
    trade: [['p', 'M7 3v3M7 17v4M17 3v5M17 15v6'], ['rect', { x: 4.5, y: 6, width: 5, height: 11, rx: 1.2 }], ['rect', { x: 14.5, y: 8, width: 5, height: 7, rx: 1.2 }]],
    accounts: [['rect', { x: 3, y: 6.5, width: 18, height: 13, rx: 3 }], ['p', 'M6 6.5 15.5 3.6a1.6 1.6 0 0 1 2 1.5v1.4'], ['p', 'M21 11h-4.5a2 2 0 0 0 0 4H21'], ['circle', { cx: 16.6, cy: 13, r: .9, f: 1 }]],
    brain: [['p', 'M12 5.2a3 3 0 0 0-5.3-1.4A3.2 3.2 0 0 0 4 8a3.3 3.3 0 0 0 .4 5.6A3.4 3.4 0 0 0 7.6 19 2.8 2.8 0 0 0 12 19.6z'], ['p', 'M12 5.2a3 3 0 0 1 5.3-1.4A3.2 3.2 0 0 1 20 8a3.3 3.3 0 0 1-.4 5.6A3.4 3.4 0 0 1 16.4 19a2.8 2.8 0 0 1-4.4.6z'], ['p', 'M12 5.2v14.4M8.2 9.5c1.2 0 2 .8 2 2M15.8 9.5c-1.2 0-2 .8-2 2M8 14.5h1.5M16 14.5h-1.5']],
    market: [['p', 'M3 20h18'], ['p', 'M3 14.5l4.5-4.5 3.5 3 5-6.5 5 4'], ['circle', { cx: 16, cy: 6.5, r: 1.3 }], ['p', 'M7.5 20v-3M12 20v-5M16.5 20v-7']],
    ports: [['circle', { cx: 5, cy: 6, r: 2 }], ['circle', { cx: 5, cy: 18, r: 2 }], ['circle', { cx: 19, cy: 12, r: 2 }], ['rect', { x: 10, y: 9.5, width: 5, height: 5, rx: 1.2 }], ['p', 'M7 6h1.5a1.5 1.5 0 0 1 1.5 1.5v2M7 18h1.5a1.5 1.5 0 0 0 1.5-1.5v-2M15 12h2']],
    journal: [['p', 'M6 3.5h11A2.5 2.5 0 0 1 19.5 6v14.5H8A2.5 2.5 0 0 1 5.5 18V4a.5.5 0 0 1 .5-.5z'], ['p', 'M5.5 18A2.5 2.5 0 0 1 8 15.5h11.5'], ['p', 'M10 3.5v6.5l2-1.4 2 1.4V3.5']],
    perf: [['p', 'M3.5 20.5h17'], ['rect', { x: 5, y: 13, width: 3, height: 5, rx: .8 }], ['rect', { x: 10.5, y: 9, width: 3, height: 9, rx: .8 }], ['rect', { x: 16, y: 5, width: 3, height: 13, rx: .8 }], ['p', 'M4.5 9.5 10 5l3 2 5-4']],
    system: [['rect', { x: 6.5, y: 6.5, width: 11, height: 11, rx: 2 }], ['rect', { x: 9.5, y: 9.5, width: 5, height: 5, rx: .8 }], ['p', 'M9.5 3v3.5M14.5 3v3.5M9.5 17.5V21M14.5 17.5V21M3 9.5h3.5M3 14.5h3.5M17.5 9.5H21M17.5 14.5H21']],
    worlds: [['circle', { cx: 12, cy: 12, r: 4.5 }], ['p', 'M3 14.5c2-1.2 5.3-2 9-2s7 .8 9 2'], ['p', 'M4.2 9.6C6.4 8.4 9.1 7.8 12 7.8s5.6.6 7.8 1.8'], ['circle', { cx: 19.5, cy: 5, r: 1.6 }], ['circle', { cx: 4.5, cy: 19, r: 1 , f: 1 }]],
    core: [['circle', { cx: 12, cy: 12, r: 3 }], ['circle', { cx: 12, cy: 12, r: 6.5 }], ['p', 'M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1']],
    /* ---- common ---- */
    back: [['p', 'M15 5l-7 7 7 7']],
    forward: [['p', 'M9 5l7 7-7 7']],
    down: [['p', 'M5 9l7 7 7-7']],
    up: [['p', 'M5 15l7-7 7 7']],
    close: [['p', 'M6 6l12 12M18 6 6 18']],
    plus: [['p', 'M12 5v14M5 12h14']],
    check: [['p', 'M4.5 12.5 9.5 17.5 19.5 6.5']],
    info: [['circle', { cx: 12, cy: 12, r: 9 }], ['p', 'M12 11v6'], ['circle', { cx: 12, cy: 7.8, r: .9, f: 1 }]],
    alert: [['p', 'M10.3 4.2 2.8 17.5A2 2 0 0 0 4.5 20.5h15a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0z'], ['p', 'M12 9.5v4.5'], ['circle', { cx: 12, cy: 17, r: .9, f: 1 }]],
    clock: [['circle', { cx: 12, cy: 12, r: 9 }], ['p', 'M12 7v5l3.5 2']],
    bolt: [['p', 'M13 2.5 4.5 13.5H11L10 21.5 19.5 10H13z']],
    refresh: [['p', 'M20 11a8 8 0 0 0-14.3-4.6L4 8.5'], ['p', 'M4 3.5v5h5'], ['p', 'M4 13a8 8 0 0 0 14.3 4.6l1.7-2.1'], ['p', 'M20 20.5v-5h-5']],
    share: [['p', 'M12 15V3.5M7.5 8 12 3.5 16.5 8'], ['p', 'M5 12.5v6A2 2 0 0 0 7 20.5h10a2 2 0 0 0 2-2v-6']],
    settings: [['circle', { cx: 12, cy: 12, r: 3 }], ['p', 'M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8']],
    filter: [['p', 'M3.5 5h17l-6.5 8v5.5l-4 2V13z']],
    search: [['circle', { cx: 11, cy: 11, r: 6.5 }], ['p', 'M16 16l4.5 4.5']],
    eye: [['p', 'M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z'], ['circle', { cx: 12, cy: 12, r: 3 }]],
    lock: [['rect', { x: 5, y: 10.5, width: 14, height: 10, rx: 2.2 }], ['p', 'M8 10.5V7.5a4 4 0 0 1 8 0v3']],
    shield: [['p', 'M12 3 4.5 6v5.5c0 4.6 3.2 8.2 7.5 9.5 4.3-1.3 7.5-4.9 7.5-9.5V6z'], ['p', 'M8.8 12.2l2.2 2.2 4.3-4.4']],
    target: [['circle', { cx: 12, cy: 12, r: 9 }], ['circle', { cx: 12, cy: 12, r: 5 }], ['circle', { cx: 12, cy: 12, r: 1.2, f: 1 }]],
    wallet: [['rect', { x: 3, y: 6, width: 18, height: 14, rx: 3 }], ['p', 'M3 10h18M16.5 15h.01']],
    calendar: [['rect', { x: 3.5, y: 5, width: 17, height: 15.5, rx: 2.5 }], ['p', 'M3.5 10h17M8 3v4M16 3v4']],
    news: [['rect', { x: 3.5, y: 4.5, width: 14, height: 15.5, rx: 2 }], ['p', 'M17.5 9h3v9a2 2 0 0 1-2 2h-1M7 8.5h7M7 12h7M7 15.5h4']],
    cpu: [['rect', { x: 5, y: 5, width: 14, height: 14, rx: 2.5 }], ['p', 'M9 9h6v6H9z']],
    wifi: [['p', 'M2.5 9a14 14 0 0 1 19 0M5.8 12.5a9 9 0 0 1 12.4 0M9 16a4.4 4.4 0 0 1 6 0'], ['circle', { cx: 12, cy: 19.3, r: 1, f: 1 }]],
    link: [['p', 'M10 14a4.5 4.5 0 0 0 6.4 0l3-3a4.5 4.5 0 0 0-6.4-6.4l-1.2 1.2'], ['p', 'M14 10a4.5 4.5 0 0 0-6.4 0l-3 3a4.5 4.5 0 0 0 6.4 6.4l1.2-1.2']],
    play: [['p', 'M7 4.5v15l12.5-7.5z']],
    pause: [['p', 'M8 5v14M16 5v14']],
    arrowUp: [['p', 'M12 19.5V5M6 11l6-6 6 6']],
    arrowDown: [['p', 'M12 4.5V19M6 13l6 6 6-6']],
    trendUp: [['p', 'M3 17l6-6 4 4 8-8'], ['p', 'M15 7h6v6']],
    trendDown: [['p', 'M3 7l6 6 4-4 8 8'], ['p', 'M15 17h6v-6']],
    dollar: [['p', 'M12 2.5v19'], ['p', 'M16.5 6.5c-.8-1.3-2.5-2-4.5-2-2.6 0-4.5 1.3-4.5 3.4 0 4.6 9 2.4 9 7.2 0 2.1-2 3.4-4.5 3.4-2.2 0-4-.9-4.8-2.4']],
    flame: [['p', 'M12 21.5c-4 0-6.5-2.7-6.5-6.3 0-4.4 4.5-6.6 4.5-11.7 3.7 2.2 8.5 6 8.5 11.7 0 3.6-2.5 6.3-6.5 6.3z'], ['p', 'M12 21.5c-1.7 0-2.8-1.2-2.8-2.8 0-2 2.8-3.4 2.8-5.2 1.3 1 2.8 2.9 2.8 5.2 0 1.6-1.1 2.8-2.8 2.8z']],
    sparkle: [['p', 'M12 3v4M12 17v4M3 12h4M17 12h4'], ['p', 'M12 8.5 13.2 10.8 15.5 12 13.2 13.2 12 15.5 10.8 13.2 8.5 12 10.8 10.8z']],
    layers: [['p', 'M12 3 2.5 8 12 13l9.5-5z'], ['p', 'M2.5 12.5 12 17.5l9.5-5M2.5 16.5 12 21.5l9.5-5']],
    grid: [['rect', { x: 3.5, y: 3.5, width: 7, height: 7, rx: 1.5 }], ['rect', { x: 13.5, y: 3.5, width: 7, height: 7, rx: 1.5 }], ['rect', { x: 3.5, y: 13.5, width: 7, height: 7, rx: 1.5 }], ['rect', { x: 13.5, y: 13.5, width: 7, height: 7, rx: 1.5 }]],
    camera: [['p', 'M3.5 8.5A2 2 0 0 1 5.5 6.5h2l1.5-2.5h6l1.5 2.5h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z'], ['circle', { cx: 12, cy: 13, r: 3.5 }]],
    sun: [['circle', { cx: 12, cy: 12, r: 4 }], ['p', 'M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4']],
    moon: [['p', 'M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z']],
    bell: [['p', 'M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15z'], ['p', 'M10 20.5a2 2 0 0 0 4 0']],
    star: [['p', 'M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z']],
    trophy: [['p', 'M7.5 4h9v5a4.5 4.5 0 0 1-9 0z'], ['p', 'M7.5 6H4.5a3 3 0 0 0 3 4M16.5 6h3a3 3 0 0 1-3 4M12 13.5V17M8.5 20.5h7M9.5 17h5v3.5h-5z']],
    chat: [['p', 'M4 5.5h16a1 1 0 0 1 1 1V16a1 1 0 0 1-1 1H9l-4.5 3.5V17H4a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1z'], ['p', 'M7.5 10h9M7.5 13h6']],
    rocket: [['p', 'M12 2.5c3.5 2 5.5 5.6 5.5 9.5L15 16H9l-2.5-4c0-3.9 2-7.5 5.5-9.5z'], ['circle', { cx: 12, cy: 9.5, r: 1.8 }], ['p', 'M9 16l-2 4.5 3-1.5M15 16l2 4.5-3-1.5']],
    warning: [['p', 'M10.3 4.2 2.8 17.5A2 2 0 0 0 4.5 20.5h15a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0z'], ['p', 'M12 9.5v4.5'], ['circle', { cx: 12, cy: 17, r: .9, f: 1 }]],
    more: [['circle', { cx: 5.5, cy: 12, r: 1.3, f: 1 }], ['circle', { cx: 12, cy: 12, r: 1.3, f: 1 }], ['circle', { cx: 18.5, cy: 12, r: 1.3, f: 1 }]]
  };
  var DOCK = ['command', 'trade', 'accounts', 'worlds', 'brain', 'core', 'market', 'ports', 'journal', 'perf', 'system'];
  var LABEL = { command: 'Command', trade: 'Trade', accounts: 'Accounts', worlds: 'Worlds', core: 'Core', brain: 'Brain', market: 'Market', ports: 'Data Ports', journal: 'Journal', perf: 'Perf', system: 'System' };

  /* get(name, {size, label, cls}) -> svg. Unknown name -> the 'more' icon (never blank). label set = role img + aria-label, else aria-hidden */
  function get(name, o) {
    o = o || {};
    var parts = I[name] || I.more, s = D.createElementNS(NS, 'svg');
    s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'x-ico' + (o.cls ? ' ' + o.cls : '')); s.setAttribute('data-icon', I[name] ? name : 'more');
    if (o.size) { s.setAttribute('width', o.size); s.setAttribute('height', o.size); s.style.width = o.size + 'px'; s.style.height = o.size + 'px'; }
    if (o.label) { s.setAttribute('role', 'img'); s.setAttribute('aria-label', o.label); } else { s.setAttribute('aria-hidden', 'true'); s.setAttribute('focusable', 'false'); }
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i], tag = p[0] === 'p' ? 'path' : p[0], n = D.createElementNS(NS, tag);
      if (p[0] === 'p') n.setAttribute('d', p[1]);
      else for (var k in p[1]) if (Object.prototype.hasOwnProperty.call(p[1], k) && k !== 'f') n.setAttribute(k, p[1][k]);
      if (p[1] && p[1].f) { n.setAttribute('fill', 'currentColor'); n.setAttribute('stroke', 'none'); }
      s.appendChild(n);
    }
    return s;
  }
  function names() { return Object.keys(I); }
  NQX.icons = { version: '7.0.0', get: get, names: names, dock: DOCK.slice(), label: function (n) { return LABEL[n] || n; } };
})();
