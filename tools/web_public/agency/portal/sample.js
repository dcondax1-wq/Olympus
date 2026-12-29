// The one made-up client (the same as tests/fixtures/w26_made_up_client.json): 555-01xx and example.com are reserved for examples.
// Always marked "Sample" on the page; never counted in the owner's totals.
import { newProject, setStep, setMonth, addDays, addMonths, prevMonth } from './clientcore.js?v=2';
export const SAMPLE_INTAKE = { sample: true, name: 'Sample Creek Plumbing', trade: 'plumber', phone: '(301) 555-0142', email: 'office@example.com', address: '100 Sample Creek Road', town: 'Frederick', state: 'MD', zip: '21701',
  domain: 'samplecreek.example.com', hours: 'Mo-Fr 07:00-17:00; Sa 08:00-12:00; Su off', tagline: 'Plumbing repairs with the price agreed first', about: 'We fix leaks, drains and water heaters in and around Frederick. You get a written price before any work starts.',
  services: [['Leak repair', 'Find it, fix it, dry it out'], ['Drain cleaning', 'Kitchen, bath and main lines'], ['Water heaters', 'Repair and replacement']], areas: ['Frederick', 'Walkersville', 'Middletown'], package: 'starter', goals: 'more calls', logo: '', photos: [] };
/** which: '' = live with reports, 'build' = in the middle of the build */
export function sample(book, day, which = '') {
  const p = newProject(SAMPLE_INTAKE, book, day, 'sample');
  if (which === 'build') {
    p.made = addDays(day, -4); p.done = {}; setStep(p, 'details', true, addDays(day, -4)); setStep(p, 'deposit', true, addDays(day, -4)); setStep(p, 'photos', true, addDays(day, -3)); setStep(p, 'draft', true, addDays(day, -1)); setStep(p, 'words', true, day);
    p.msg = 'The draft is ready. Tell us what you would change.'; return p;
  }
  const live = addMonths(day.slice(0, 8) + '10', -5), start = addDays(live, -7);
  p.made = start; p.done = {};
  ['details', 'deposit', 'photos', 'draft', 'words', 'changes', 'checks', 'domain', 'balance', 'live'].forEach((s, i) => setStep(p, s, true, addDays(start, s === 'live' || s === 'balance' ? 7 : Math.floor(i * 0.7))));
  p.start = start; p.domain_renews = addMonths(start, 12);
  const n = [[9, 3, 14, 96, 11], [14, 4, 19, 131, 13], [13, 6, 22, 148, 15], [21, 7, 27, 190, 18]], m0 = day.slice(0, 7);
  n.forEach((r, i) => setMonth(p, prevMonth(m0, n.length - i), { calls: r[0], forms: r[1], directions: r[2], visits: r[3], reviews: r[4], rating: 4.8,
    ...(i === 3 ? { did: ['New photos of two finished jobs', 'Holiday hours on the site and on Google', 'Prices added to the water heater page'], next: ['A page for Walkersville', 'A spring checklist for homeowners'] } : {}) }));
  p.files.forEach((f) => { f.state = f.id === 'agreement' ? 'ok' : 'in'; f.d = start; });
  return p;
}
