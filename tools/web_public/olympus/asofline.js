// "As of" line (ES module, no DOM, no network; night-d-ops 2026-12-10): one honest sentence about how old a published file is.
//   asOf(value, what, nowMs) -> 'Prices as of Thu 3:05 PM ET (2 h old).' | 'Prices: no date in the file, so its age is unknown.' | 'Prices: file not loaded.' (value === undefined/null)
// value = an ISO string, a date string, or epoch seconds / milliseconds. Never guesses a time.
export function asOf(value, what, nowMs) {
  const w = what || 'Numbers';
  if (value == null || value === '') return `${w}: file not loaded.`;
  let ms = typeof value === 'number' ? (value < 1e11 ? value * 1000 : value) : Date.parse(String(value));
  if (!Number.isFinite(ms)) return `${w}: no date in the file, so its age is unknown.`;
  const now = Number.isFinite(nowMs) ? nowMs : Date.now(), s = Math.max(0, Math.round((now - ms) / 1000));
  const age = s < 90 ? 'just now' : s < 5400 ? Math.round(s / 60) + ' min old' : s < 172800 ? Math.round(s / 3600) + ' h old' : Math.round(s / 86400) + ' days old';
  let when = '';
  try { when = new Date(ms).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) + ' ET'; } catch (_) { when = new Date(ms).toISOString(); }
  return `${w} as of ${when} (${age}).`;
}
