// THE MARKET DECK demo fixture (DASH lane "market"): Fri Dec 4 2026 08:28 ET, the jobs report two minutes away. Loaded by x-market.js
// only for ?demo=1 or when no market file is reached; every screen built from it says DEMO. Display only. ES5.
(function () {
  'use strict';
  window.NQX = window.NQX || {};
  // ------------------------------------------------------------------------------------------------ demo fixture (Fri Dec 4 2026, 08:28 ET)
  window.NQX.marketDemo = function demoData() {
    var ev = function (date, time, title, kind, impact) { return { date: date, time: time, title: title, kind: kind, impact: impact, src: 'demo' }; };
    return {
      brief: { v: 1, built_at: '2026-12-04T11:20:00Z', day: '2026-12-04', weekday: 'Fri',
        market: { last: 26930.5, prior_day: { day: '2026-12-03', high: 27012.25, low: 26788.0, close: 26930.5 }, overnight: { high: 26975.75, low: 26862.5 },
          vix: { value: 19.4, date: '2026-12-03', band: 'normal', day_move_pts: 329.1 }, vxn: { value: 26.8, date: '2026-12-03', band: 'elevated' },
          levels: [{ name: 'PWH', price: 27144.0 }, { name: 'PDH', price: 27012.25 }, { name: 'PDL', price: 26788.0 }, { name: 'PWL', price: 26520.0 }] },
        bias: { call: 'none', works: false, measured: { '2021-25': { n: 442, hit_pct: 47.1 } } },
        bots: [{ id: 'lit', name: 'Zlarior (LIT)', windows: [{ from: '02:00', to: '15:30' }] }, { id: 'atlas_ema', name: 'ATLAS EMA', windows: [{ from: '03:00', to: '09:30' }] },
          { id: 'atlas_sr', name: 'ATLAS S/R', windows: [{ from: '09:30', to: '12:00' }] }] },
      econ: { built: '2026-12-04 05:50 ET', to: '2026-12-15', events: [ev('2026-12-04', '08:30', 'Non-Farm Payrolls (jobs report)', 'nfp', 'high'), ev('2026-12-04', '10:00', 'Prelim UoM Consumer Sentiment', 'other', 'medium'),
        ev('2026-12-08', '06:00', 'NFIB Small Business Index', 'other', 'medium'), ev('2026-12-09', '14:00', 'FOMC rate decision', 'fomc', 'high'), ev('2026-12-09', '14:30', 'FOMC press conference', 'fomc', 'high'),
        ev('2026-12-10', '08:30', 'CPI (consumer inflation)', 'cpi', 'high'), ev('2026-12-10', '08:30', 'Jobless claims (weekly)', 'claims', 'medium')] },
      newsWeek: null,
      wa: { made: '2026-12-04 05:40 ET', days: [{ day: '2026-12-07', events: [{ emoji: '🔑', t: '15:33', what: 'Keep-alive window for any account whose 7-day clock is short' }] }],
        reminders: [{ emoji: '🔄', day: '2026-12-10', what: 'Roll day: MNQ 12-26 -> 03-27, the bot switches by itself' }] },
      cal: { made: '2026-12-01 05:38 UTC', summary: { roll_day: '2026-12-10' }, days: [{ day: '2026-12-10', market: 'open', roll: true }, { day: '2026-12-24', market: 'early', halt: '13:15' }, { day: '2026-12-25', market: 'closed' }] },
      lr: { asof: '2026-12-03', built: '2026-12-04T10:30:00Z', atr_today: 31.2, atr_normal: 25.5, atr_ratio: 1.22, regime: 'normal', tpw: 2.4, design_lo: 2, design_hi: 4, line: 'Swings are in LIT\'s range: setups pass the 8-80 pt stop filter' },
      bias: null,
      liq: { asof: '2026-12-03T17:00:00-0500', for_session: '2026-12-04', price: 26930.5, levels: [{ price: 26905.0, name: 'prior-day VWAP', kind: 'VWAP' }, { price: 26960.0, name: 'high-volume node', kind: 'HVN' }, { price: 26850.0, name: 'prior-day value low', kind: 'D_VAL' }, { price: 27050.0, name: 'round number', kind: 'RND' }] },
      hubNews: { asof: '2026-12-04T05:30 ET', today: [{ k: 'Fri Dec 04 08:30 ET - Jobs report (NFP)', why: '37 past releases. 60-min run p50 195 pts ($390/MNQ), p80 299 pts ($598/MNQ).' }] },
      health: { status: 'green', say: '14 of 14 checks green (demo).', built: '2026-12-04 05:45 ET' },
      bars: (function () {                      // DEMO 5-min session path, Thu 18:00 -> Fri 08:25 ET (deterministic, labelled DEMO on screen)
        var out = [], t0 = 1796338800;
        for (var i = 0; i < 173; i += 1) { var p = 26925 + 40 * Math.sin(i / 9) + 15 * Math.sin(i / 3.7) - i * 0.05; out.push([t0 + i * 300, p, p + 4, p - 4, p + 1]); }
        return out;
      })(),
      draws: { v: 1, t: 1796387280, day: '2026-12-04', levels: [{ k: 'PDH', label: 'Prior day high', px: 27012.25, side: 'above', taken: false, p_next: 0.46, n: 240 }, { k: 'ONL', label: 'Overnight low', px: 26862.5, side: 'below', taken: false, p_next: null, n: 240 }] },
      home: { live: { pc: { glance: { t_ago_min: 2, bots: [{ id: 'lit', lv: [['Asia high', 26975.75, 38.5], ['London low', 26871.0, -66.25]] }, { id: 'atlas', lv: [['EMA 20', 26921.5, -15.75]] }] } } }, generated_t: null }
    };
  };
})();
