/* asof.js (ASC-098): a published number older than its SLA turns grey and says "as of <date>".
 *
 * Mark the card (any element whose numbers come from a built JSON):   <section data-asof-src="nq/brief.json">
 *   several files:  data-asof-src="business/decisions.json kalshi/k8.json"  (the oldest one decides)
 *   a date the page already knows:  data-asof="2026-11-20T10:00:00Z" data-asof-max="36"  (max age in hours, weekday hours)
 * olympus/sla.json (tools/freshness.py --write) says each file's max age and the time it states about itself.
 * Stale: the element gets class asof-stale (grey) and a small "as of Nov 20" chip right after it. Sample file: "sample numbers".
 * A file that states no time, a missing sla.json, an unreadable date: NOTHING changes (never a blank page, never a made-up date).
 * Page code can also call OLY_ASOF.mark(el, asofISO, maxHours) or OLY_ASOF.scan(root). Idempotent; GET only; no storage.
 */
(function (root) {
  'use strict';
  var TZ = 'America/New_York', sla = null, tried = false;
  var CSS = '.asof-stale{opacity:.55;filter:grayscale(1)}.asof-chip{display:inline-block;margin:2px 0 0 6px;padding:1px 8px;border:1px solid currentColor;border-radius:999px;font:600 11px/1.5 system-ui,sans-serif;opacity:.7;vertical-align:middle}';

  function parse(v) {
    if (typeof v === 'number' && isFinite(v) && v > 0) return v < 1e11 ? v * 1000 : v;
    if (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}/.test(v)) { var t = Date.parse(v.length === 10 ? v + 'T23:59:00-05:00' : v); return isFinite(t) ? t : null; }
    return null;
  }
  var wk = null;
  function isWeekday(ms) {
    try { wk = wk || new Intl.DateTimeFormat('en-US', { timeZone: TZ, weekday: 'short' }); var d = wk.format(new Date(ms)); return d !== 'Sat' && d !== 'Sun'; } catch (_) { return true; }
  }
  /** hours from a to b that fall on Mon-Fri in New York (same idea as tools/cronos/fresh.py business_hours) */
  function businessHours(a, b) {
    if (!(b > a)) return 0;
    if (b - a > 60 * 86400000) return (b - a) / 3600000 * 5 / 7;
    var h = 0, t = a;
    while (t < b) { var step = Math.min(3600000, b - t); if (isWeekday(t + step / 2)) h += step / 3600000; t += step; }
    return h;
  }
  function label(ms) {
    try { return new Date(ms).toLocaleDateString('en-US', { timeZone: TZ, month: 'short', day: 'numeric' }); } catch (_) { return ''; }
  }
  /** one file's verdict: {state: fresh|stale|sample|none, ms} ; none = no change to the page */
  function verdict(row, now) {
    if (!row || typeof row !== 'object') return { state: 'none' };
    if (row.status === 'sample') return { state: 'sample' };
    var ms = parse(row.asof), max = Number(row.max_h);
    if (ms == null || !isFinite(max) || max <= 0) return { state: 'none' };
    var age = row.weekday === false ? Math.max(0, (now - ms) / 3600000) : businessHours(ms, now);
    return { state: age > max ? 'stale' : 'fresh', ms: ms };
  }
  function style() {
    if (!root.document || root.document.getElementById('asofCss')) return;
    var s = root.document.createElement('style'); s.id = 'asofCss'; s.textContent = CSS; (root.document.head || root.document.documentElement).appendChild(s);
  }
  function apply(el, v) {
    var next = el.nextElementSibling, chip = next && next.classList && next.classList.contains('asof-chip') && next.getAttribute('data-asof-for') === (el.id || '1') ? next : null;
    if (v.state === 'stale' || v.state === 'sample') {
      el.classList.add('asof-stale');
      if (!chip && el.parentNode) { chip = root.document.createElement('small'); chip.className = 'asof-chip'; chip.setAttribute('data-asof-for', el.id || '1'); el.parentNode.insertBefore(chip, el.nextSibling); }
      if (chip) { chip.textContent = v.state === 'sample' ? 'sample numbers' : 'as of ' + label(v.ms); chip.hidden = !!el.hidden; }
    } else {
      el.classList.remove('asof-stale');
      if (chip) chip.parentNode.removeChild(chip);
    }
  }
  /** a page that already knows the time of its number: mark(el, '2026-11-20T10:00:00Z', 36) */
  function mark(el, asof, maxH, now) {
    if (!el || !root.document) return null;
    var v = verdict({ asof: asof, max_h: maxH, weekday: true }, now || Date.now());
    style(); apply(el, v); return v.state;
  }
  function scan(rootEl, now) {
    var doc = root.document; if (!doc) return;
    now = now || Date.now(); rootEl = rootEl || doc;
    var list = rootEl.querySelectorAll ? rootEl.querySelectorAll('[data-asof-src],[data-asof]') : [];
    for (var i = 0; i < list.length; i++) {
      var el = list[i], v = { state: 'none' };
      try {
        var own = el.getAttribute('data-asof');
        if (own) v = verdict({ asof: own, max_h: Number(el.getAttribute('data-asof-max')) || 36, weekday: true }, now);
        else if (sla && sla.files) {
          var keys = (el.getAttribute('data-asof-src') || '').split(/\s+/).filter(Boolean), worst = null;
          keys.forEach(function (k) { var x = verdict(sla.files[k], now); if (x.state === 'stale' || x.state === 'sample') { if (!worst || x.state === 'sample' || (worst.state !== 'sample' && x.ms < worst.ms)) worst = x; } });
          if (worst) v = worst;
        }
        if (v.state !== 'none' || el.classList.contains('asof-stale')) { style(); apply(el, v); }
      } catch (_) { /* never break the page */ }
    }
  }
  function load(cb) {
    if (sla || tried || !root.fetch || !root.document) { cb(); return; }
    tried = true;
    var cs = root.document.currentScript, base = cs && cs.src ? cs.src : new URL('../olympus/asof.js', root.location.href).href;
    var url = new URL('sla.json', base).href;
    root.fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j && j.files) sla = j; cb(); }, function () { cb(); });
  }
  var API = { parse: parse, businessHours: businessHours, verdict: verdict, mark: mark, scan: scan, label: label, setSla: function (j) { sla = j; tried = true; } };
  root.OLY_ASOF = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (root.document) {
    var go = function () { load(function () { scan(); setTimeout(scan, 2500); }); };
    if (root.document.readyState === 'loading') root.document.addEventListener('DOMContentLoaded', go); else go();
    setInterval(function () { scan(); }, 600000);
  }
})(typeof window !== 'undefined' ? window : globalThis);
