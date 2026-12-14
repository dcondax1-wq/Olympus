// Data Port: the environment registry (day-dp-base 2026-12-14, docs/DATAPORT.md). One row per workspace; the home (../data.html),
// the shell header and ORACLE all read this list. Owner's groups (Data Port Infinity §6): EXPLORE / ANALYZE / OPERATE / STRATEGIZE,
// with ORACLE and the Learning Journal reachable from every page. href is relative to renaissance/dp/.
// Icons: 24x24 stroke paths (stroke = currentColor, width 1.6), drawn by dpshell.icon().

export const ICONS = {
  universe: 'M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M5 6m-1.5 0a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0M19 7m-1.5 0a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0M6 18m-1.5 0a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0M18 18m-1.5 0a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0M6.2 7.1 10.4 10.8M17.7 8.1 13.6 10.9M7.3 17 10.5 13.3M16.7 17 13.4 13.4',
  timeline: 'M12 3 21 8 12 13 3 8zM3 12l9 5 9-5M3 16l9 5 9-5',
  evidence: 'M7 3h7l5 5v13H7zM14 3v5h5M10 12h6M10 15h6M10 18h4M4 7v14h3',
  genome: 'M9 3h6M10 3v6l-5 9a2 2 0 0 0 1.8 3h10.4a2 2 0 0 0 1.8-3l-5-9V3M7.5 15h9',
  matrix: 'M4 4h16v16H4zM4 9.3h16M4 14.6h16M9.3 4v16M14.6 4v16',
  market: 'M4 19l5-6 4 3 7-9M15 7h5v5M4 4v15h16',
  streams: 'M4 6h5a3 3 0 0 1 3 3v6a3 3 0 0 0 3 3h5M4 12h8M12 9a3 3 0 0 1 3-3h5M18 4l2 2-2 2M18 16l2 2-2 2',
  compute: 'M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4',
  upload: 'M12 15V4M7.5 8.5 12 4l4.5 4.5M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4',
  capital: 'M5 6c0-1.1 3.1-2 7-2s7 .9 7 2-3.1 2-7 2-7-.9-7-2M5 6v6c0 1.1 3.1 2 7 2s7-.9 7-2V6M5 12v6c0 1.1 3.1 2 7 2s7-.9 7-2v-6',
  opportunity: 'M12 3 21 8 12 13 3 8zM3 12l9 5 9-5M12 13v8',
  decision: 'M6 5m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M18 5m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M6 19m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M18 19m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M7.5 6.5 10.5 10.5M16.5 6.5 13.5 10.5M7.5 17.5 10.5 13.5M16.5 17.5 13.5 13.5',
  oracle: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16M12 4c2.5 2.5 2.5 13.5 0 16M12 4c-2.5 2.5-2.5 13.5 0 16M4.5 9.5h15M4.5 14.5h15',
  journal: 'M4 5.5C6.5 4 9.5 4 12 5.5 14.5 4 17.5 4 20 5.5V19c-2.5-1.5-5.5-1.5-8 0-2.5-1.5-5.5-1.5-8 0zM12 5.5V19',
  explore: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M15.5 8.5l-2 5-5 2 2-5z',
  analyze: 'M5 20V11M10 20V5M15 20v-7M20 20V9',
  operate: 'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6M19.4 13a7.5 7.5 0 0 0 0-2l2-1.5-2-3.4-2.3.9a7.5 7.5 0 0 0-1.7-1L15 3.5h-4l-.4 2.5a7.5 7.5 0 0 0-1.7 1l-2.3-.9-2 3.4 2 1.5a7.5 7.5 0 0 0 0 2l-2 1.5 2 3.4 2.3-.9a7.5 7.5 0 0 0 1.7 1l.4 2.5h4l.4-2.5a7.5 7.5 0 0 0 1.7-1l2.3.9 2-3.4z',
  strategize: 'M12 3v4M12 17v4M3 12h4M17 12h4M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10M12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2',
  search: 'M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M16 16l4.5 4.5',
  back: 'M15 5l-7 7 7 7',
  chevron: 'M9 5l7 7-7 7',
  close: 'M6 6l12 12M18 6 6 18',
  expand: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5',
  motion: 'M3 12h3l3-7 4 14 3-7h5',
  // added day-dp-a (home + Source Health)
  sources: 'M3 12h4l2-5 4 10 2-5h6M5 5.5h14M5 18.5h14',
  knowledge: 'M12 3.5 20.5 8 12 12.5 3.5 8zM3.5 12 12 16.5 20.5 12M3.5 16 12 20.5 20.5 16',
  brand: 'M12 3.5 21 20H3zM12 9.5 16.6 18H7.4z',
  jarvis: 'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17M12 8.8a3.2 3.2 0 1 0 0 6.4 3.2 3.2 0 0 0 0-6.4',
  clock: 'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17M12 7.5V12l3 2',
};

// id = the page name (dp/<id>.html) and the data-file stem the page owns (dp/data/<id>.json, may be several: see DATAPORT.md)
export const ENVS = [
  { id: 'universe', group: 'explore', title: 'Knowledge Universe', sub: 'The complete intelligence graph of Olympus', href: '../graph.html', icon: 'universe' },
  { id: 'timeline', group: 'explore', title: 'Memory Timeline', sub: 'How Olympus’s knowledge changed over time', href: 'timeline.html', icon: 'timeline' },
  { id: 'evidence', group: 'explore', title: 'Evidence Explorer', sub: 'Claims, their sources and what contradicts them', href: 'evidence.html', icon: 'evidence' },
  { id: 'genome', group: 'analyze', title: 'Research Genome', sub: 'Every hypothesis, variant, test and rejection', href: 'genome.html', icon: 'genome' },
  { id: 'matrix', group: 'analyze', title: 'Intelligence Matrix', sub: 'Strategies, regimes, sessions and data coverage', href: 'matrix.html', icon: 'matrix' },
  { id: 'market', group: 'analyze', title: 'Market Intelligence', sub: 'Futures, liquidity events, strategies and outcomes', href: 'market.html', icon: 'market' },
  { id: 'streams', group: 'operate', title: 'Neural Streams', sub: 'Information entering Olympus, step by step', href: 'streams.html', icon: 'streams' },
  { id: 'compute', group: 'operate', title: 'Supercomputer', sub: 'Workers, jobs, schedules and storage', href: 'compute.html', icon: 'compute' },
  { id: 'upload', group: 'operate', title: 'Upload Center', sub: 'Add documents, files and screenshots', href: 'upload.html', icon: 'upload' },
  { id: 'capital', group: 'strategize', title: 'Capital Network', sub: 'Real money in and out, kept apart from sim balances', href: 'capital.html', icon: 'capital' },
  { id: 'opportunity', group: 'strategize', title: 'Opportunity Atlas', sub: 'Ideas with their evidence, costs and next steps', href: 'opportunity.html', icon: 'opportunity' },
  { id: 'decision', group: 'strategize', title: 'Decision Network', sub: 'Decisions, alternatives, outcomes and lessons', href: 'decision.html', icon: 'decision' },
];

export const GROUPS = [
  { id: 'explore', title: 'Explore', icon: 'explore' },
  { id: 'analyze', title: 'Analyze', icon: 'analyze' },
  { id: 'operate', title: 'Operate', icon: 'operate' },
  { id: 'strategize', title: 'Strategize', icon: 'strategize' },
];

// reachable from every page (shell header)
export const ALWAYS = [
  { id: 'oracle', title: 'ORACLE', sub: 'Evidence-grounded analyst for the whole Data Port', href: 'oracle.html', icon: 'oracle' },
  { id: 'journal', title: 'Learning Journal', sub: 'What Olympus acquired, checked, corrected and learned', href: 'journal.html', icon: 'journal' },
];

// Data Port pages that are not workspaces (added day-dp-a): reached from the home, not listed in the four groups
export const PAGES = [
  { id: 'sources', title: 'Source Health', sub: 'Every data source the site publishes: counts, times, schedule', href: 'sources.html', icon: 'sources' },
];

export const byId = (id) => ENVS.find((e) => e.id === id) || ALWAYS.find((e) => e.id === id) || PAGES.find((e) => e.id === id) || null;
