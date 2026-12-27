// WHERE A NUMBER COMES FROM, in words he reads (q-charts 12-26): the hubs used to print file paths. An unknown file keeps its own name, without folder or ending.
const N = {
  'data/news/events.csv': 'the official release dates', 'data/NQ_5m.csv': 'NQ 5-minute prices', 'data/NQ_1m.csv': 'NQ 1-minute prices', 'data/NQ_1d.csv': 'NQ daily prices', 'data/ES_1d.csv': 'ES daily prices',
  'data/VIX_1d.csv': 'VIX daily closes', 'data/VXN_1d.csv': 'VXN daily closes', 'nq/markets_daily.json': 'the daily closes', 'nq/hubs/terrain.json': 'the price map', 'nq/hubs/intermarket.json': 'the cross-market study',
  'nq/hubs/research.json': 'the research list', 'nq/hubs/index.json': 'the night work', 'nq/data_health.json': 'the price file check', 'nq/missed_ledger.json': 'the missed-trade record', 'nq/roi_ledger.json': 'your account costs', 'roi.json': 'your account costs',
  'board/board.json': 'the Board', 'brain/learn.json': 'the bots\u2019 lessons', 'research/lab/edge_health.json': 'the nightly bot check', 'research/foundry/leaderboard.json': 'the idea tests', 'research/flowbase/KNOWLEDGE.json': 'the order-flow study',
  'research/flowbase/b-stops/RESULT.md': 'the stop study', 'docs/JARVIS_PROOF.md': 'his exam', 'docs/JARVIS_FULL.md': 'the JARVIS plan', 'docs/DATA_FLOW.md': 'the list of data files', 'docs/TESTED_AND_REJECTED.md': 'the list of failed ideas',
  'edge.json': 'the nightly bot check', 'renaissance/kgraph.json': 'the note map', 'kgraph.json': 'the note map', 'research/mnemosyne/registry.json': 'the research register', 'tools/web_public/jarvis': 'JARVIS himself', 'research/learn/brain_state.json': 'the night learning',
  'research/leaks/ledger.json': 'the leak list', 'research/learn_queue.json': 'the study list', 'archive/index.json': 'the archive', 'nq/hubs/dayplan.json': 'the day plan', 'nq/hubs/vol.json': 'the volatility file', 'nq/hubs/gamma.json': 'the gamma file',
  'nq/hubs/twin_days.json': 'the look-alike days', 'nq/hubs/events.json': 'the calendar', 'nq/hubs/rates.json': 'the rates file', 'nq/hubs/earnings.json': 'the earnings file', 'nq/ports.json': 'the session study', 'accounts.json': 'the account pages', 'updates.json': 'the update list', 'nq/updates.json': 'the update list', 'business/accounts.json': 'the account pages',
};
export function where(t) {
  if (typeof t !== 'string') return t;
  return t.replace(/(?:[\w.-]+\/)*[\w.-]+\.(?:json|csv|py|md)\b|tools\/web_public\/jarvis/g, (f) => N[f] || f.split('/').pop().replace(/\.\w+$/, '').replace(/[_-]+/g, ' ').toLowerCase())
    .replace(/the official release dates \(official release dates\)/, 'the official release dates').replace(/(NQ [\w-]+ prices) \(NQ futures\)/g, '$1').replace(/ \+ /g, ' and ');
}
