#!/usr/bin/env python3
"""WIRE THE WRITER IN (STUDIOAI, 2027-01-02): exact replacements in STUDIO's studio/index.js, PAPERS' kinds/{copy,posts,learn,plan}.js and BRAIN's front.js. Takes the place of a patch file: it also fits when those files moved on.
   python docs/os/brief/night-0102/studioai-wire.py [ROOT]     run it once after the branches are merged; a second run changes nothing. Then: NODE_PATH=$(npm root -g) node tests/studioai/wired.cjs  (13 of 13)
"""
import json, os, sys
ROOT = os.path.join(sys.argv[1] if len(sys.argv) > 1 else '.', 'tools/web_public/jarvis'); MARK = '// the writer is wired in: 40b45c25\n'
STEPS = json.loads(r'''[
[
"studio/index.js",
"  const wishOf = (t) => { const r = old(t) || SITE.hears(t);",
"  /** three ways of saying it the reader stumbles over: \"a portfolio website\", \"an app that counts how much I drink\" (it takes that for a question), \"a page about wolves\". The writer still gets his own sentence. */\n  const plainer = (t) => t.replace(/\\b(?:portfolio|personal) (?:web ?)?(?:site|page)\\b/i, 'portfolio').replace(/\\b(about|on) how to (?=[a-z])/i, '$1 ').replace(/\\b((?:that|which|who|where) (?:[\\w']+ ){1,5}?)how (?:much|long|to|do|can)\\b/i, '$1what').replace(/^((?:hey |ok(?:ay)? |jarvis |please |can you |could you )*(?:make|build|create|write|design|i (?:want|need))(?: me)? (?:a|another|one) )(?:one |single |little |nice |small )?page (about|on) /i, '$1website $2 ');\n  const wishOf = (t) => { const r = old(t) || SITE.hears(plainer(t));"
],
[
"studio/index.js",
"  function write(e, K, spec, plan, raw) {",
"  /** a letter, cards, a checklist: the AI writes only the words, PAPERS' own page shows them (./ai/fill.js); \"Warmer\" or \"Add sunscreen\" go on working without it */\n  async function pour(e, K, spec, text, wish, fall) {\n    const was = JSON.stringify(now_(e).spec), me = (busy = { ctl: new AbortController(), id: e.id }); if (view) view.work(wish ? 'Changing the words' : 'Writing the words for you');\n    try { const r = await writer.fill({ kind: K.id, spec, text, change: wish || '', brief: K.brief || '', signal: me.ctl.signal, onStep: (t) => { if (busy === me) { step(t); if (view) view.work(t); } } }); if (busy !== me) return null; busy = null; if (view) view.work('');\n      const h = now_(e).spec, old = JSON.parse(was); if (Object.keys(r.set).some((k) => JSON.stringify(h[k]) !== JSON.stringify(old[k]))) { if (view && open()) view.said(\"You changed the words meanwhile, so yours stay.\", []); return null; } const s = { ...h, ...r.set, v: (h.v || 1) + 1 }; if (K.say) s.assumed = K.say(s); const a = K.ask && K.ask(s); if (a) { s.ask = { ...a, pick: a.picks && a.picks[0] ? `Say \"${a.picks[0]}\", for example.` : undefined }; K.follow = a.picks || []; } store.step(e, s, r.said, s.title || e.title); if (!open() || store.cur() !== e) return null; await show(e, {}); return out(r.said, [...(K.follow || []).slice(0, 2), 'Go back'], { thing: e.id });\n    } catch (err) { if (busy !== me) return null; busy = null; if (view) view.work(''); if (err.name === 'AbortError') return null; const say = `${err.plain || 'The writer did not answer.'} ${wish ? 'Nothing changed.' : 'The page that stands here is complete without it.'}`; if (fall) { const { said, sec, ...rest } = fall; store.step(e, rest, said || wish, rest.title || e.title); await show(e, { sec }); return out(said || 'Changed.', ['Undo'], { thing: e.id }); } if (wish) return out(say, [], { thing: e.id }); if (view && open()) view.said(say, err.need ? [] : ['Write it fresh']); return null; }\n  }\n  function write(e, K, spec, plan, raw) {\n    if (K !== SITE && writer.fills && writer.fills(K.id)) { if (writer.wants(K.id, spec, raw)) pour(e, K, spec, raw || ''); return; }"
],
[
"studio/index.js",
"return SITE.sounds(t) || /^(?:add|remove|put|delete|move)",
"if (!h.big && writer && writer.fills && writer.fills(K.id) && smart() && (SITE.sounds(t) || /^(?:make|re ?write|mention|use|put|add|remove|more|less|shorter|longer|translate|turn|change|start|end|explain|harder|easier)\\b/i.test(u)) && !/\\b(?:tasks?|calendar|reminder|e?mail|text message|alarm|timer|note to)\\b/i.test(u)) return pour(e, K, h.spec, '', t); return SITE.sounds(t) || /^(?:add|remove|put|delete|move)"
],
[
"studio/index.js",
"    if (open()) {\n      if (/^(?:save|download",
"    if (open()) {\n      if (busy && /^(?:stop|cancel|stop (?:it|that|writing|the ai)|never ?mind|leave it(?: (?:as it is|like that))?)$/i.test(t)) { stop(); return out('Stopped. This page stays as it is.', ['Write it fresh'], { thing: e.id }); }\n      if (/^(?:(?:re ?)?write|do|make|build|try) (?:it|this|that|the (?:web ?site|site|page|whole thing)|everything) (?:all )?(?:fresh|anew|over|(?:again )?from scratch|(?:again )?with (?:the |your )?ai)$|^(?:try|use|ask|let) the ai(?: (?:again|write it|do it|try))?$/i.test(t)) { const K = kindOf(e); if (writer && writer.mine && writer.mine(K === SITE ? 'site' : K.id)) return out('That page holds your own numbers, so it stays on this device and no AI writes it.', [], { thing: e.id }); if (!writer || !smart()) return out('That needs your free Google key and internet. This page is complete without it.', [], { thing: e.id }); stop(); if (K !== SITE && writer.fills && writer.fills(K.id)) pour(e, K, now_(e).spec, e.raw || ''); else write(e, K, now_(e).spec, null, e.raw || ''); return out('I am writing a new one from scratch. This one stays until it is ready.', ['Stop'], { thing: e.id }); }\n      if (/^(?:save|download"
],
[
"studio/index.js",
"'The first version'), t = await show(e, { fresh: true });",
"'The first version'); if (raw) { e.raw = String(raw).slice(0, 600); store.save(); } const t = await show(e, { fresh: true });"
],
[
"studio/index.js",
"The page that stands here is complete without it.`, []); });",
"The page that stands here is complete without it.`, err && err.need ? [] : ['Write it fresh']); });"
],
[
"studio/index.js",
"const raw = flat(text); if (!raw || raw.length > 4000) return null; const t = bare(raw), e = cur(); let m;",
"const raw = flat(text); if (!raw || raw.length > 4000) return null; const t = bare(raw), e = cur(); let m; if (!smart() && OLD.test(raw) && WEB.test(raw)) await mind();"
],
[
"studio/index.js",
"if (w.K === SITE && !smart()) await mind();",
"if (!smart()) await mind();"
],
[
"studio/index.js",
"out('The freshly written version is in. Say \"go back\" if you like the first one better.', ['Go back'], { thing: e.id });",
"const nm = K === SITE && t.plan && !t.plan.named && (t.plan.names || [])[0]; out(`The freshly written version is in.${nm ? ` A name that may fit better: ${nm}.` : ''} Say \"go back\" if you like the first one better.`, [...(nm ? [`Call it ${nm}`] : []), 'Go back'], { thing: e.id });"
],
[
"studio/index.js",
"if (s && smart()) return rewrite(e, t); } if (s) {",
"if (s && smart()) return rewrite(e, t); } if (s && writer && writer.redo && writer.redo(K.id, h.spec, s) && smart()) return pour(e, K, s, e.raw || '', t, s); if (s) {"
],
[
"studio/index.js",
"const s = { ...h, ...r.set, v: (h.v || 1) + 1 };",
"const by = Object.fromEntries(Object.entries(fall || {}).filter(([k, x]) => !/^(?:did|said|sec|v)$/.test(k) && JSON.stringify(x) !== JSON.stringify(old[k]))), s = { ...h, ...by, ...r.set, v: (h.v || 1) + 1 };"
],
[
"studio/index.js",
"|e?mail|text message|alarm|timer|note to)\\b/i.test(u)) return pour(e, K, h.spec, '', t);",
"|e?mail|text message|alarm|timer|note to)\\b/i.test(K.id === 'mail' ? u.replace(/\\b(?:the|this) e?mails?\\b/gi, 'it') : u)) return pour(e, K, h.spec, '', t);"
],
[
"studio/index.js",
"return move(e, e.pos + 1); const s = K.change ?",
"return move(e, e.pos + 1); if (!h.big && writer && writer.fills && writer.fills(K.id) && smart() && /^(?:(?:make|let|have) (?:it|this|that|the \\w+) )?(?:mentions?|talk about|say (?:that|something|a word)|tell (?:them|him|her)|explain)\\b/i.test(u)) return pour(e, K, h.spec, '', t); const s = K.change ?"
],
[
"studio/index.js",
"(kinds = kinds || (await import('./kinds/index.js').then((m) => m.KINDS || [], () => [])))",
"(kinds = kinds || (await Promise.all([import('./kinds/index.js').then((m) => m.KINDS || [], () => []), import('./ai/any.js').then((m) => m.KINDS, () => [])])).flat())"
],
[
"studio/index.js",
"for (const k of kinds || []) { let s = null; try { s = k.hears(t); }",
"for (const k of kinds || []) { if (k.id === 'chart' && /\\bcomparison\\b/i.test(t)) continue; let s = null; try { s = k.key ? k.hears(t, smart() || (writer && writer.off && writer.off()) || 'key') : k.hears(t); }"
],
[
"studio/index.js",
"const mind = async () => { if (writer || tried || o.writer === null) return writer; tried = true; try {",
"let coming = null; const mind = () => (writer || o.writer === null ? Promise.resolve(writer) : (coming = coming || bring())), bring = async () => { tried = true; try {"
],
[
"studio/index.js",
"|put together|do|start)\\b/i.test(raw)) await load();",
"|put together|come up with|compose|do|start)\\b/i.test(raw)) await load(); if (!writer && /^(?:hey |ok(?:ay)? |jarvis |please |can you |could you )*(?:make|build|create|write|design|draft|generate|prepare|draw|i need|i want|put together|come up with|compose)\\b/i.test(raw)) await mind();"
],
[
"studio/index.js",
"out(r.said, [...(K.follow || []).slice(0, 2), 'Go back'], { thing: e.id });",
"out(r.said, [...(K.follow || []).slice(0, 2), !wish && K.bare && K.bare(old) ? (s.mode === 'light' ? 'Make it dark' : 'Make it light') : 'Go back'], { thing: e.id });"
],
[
"studio/index.js",
"${wish ? 'Nothing changed.' : 'The page that stands here is complete without it.'}`; if (fall)",
"${wish ? 'Nothing changed.' : K.bare && K.bare(now_(e).spec) ? 'So fill it in yourself, or let me try once more.' : 'The page that stands here is complete without it.'}`; if (fall)"
],
[
"studio/index.js",
"(n.includes(q) || q.includes(n) && n.length > 4)); });",
"(n.includes(q) || q.includes(n) && n.length > 4)); }) || q.length > 3 && !open() && store.list().find((x) => x.kind !== 'site' && ` ${[(now_(x).spec || {}).noun, (kindOf(x) || {}).word, (kindOf(x) || {}).label].filter(Boolean).join(' ').toLowerCase()} `.includes(` ${q} `));"
],
[
"studio/index.js",
"&& (last || /site|page|draft|made|built/i.test(t)))",
"&& (last || /site|page|draft|made|built|\\bagain\\b/i.test(t)))"
],
[
"studio/index.js",
"return pour(e, K, h.spec, '', t); const s = K.change ? await K.change(JSON.parse(JSON.stringify(h.spec)), t) : null;",
"return pour(e, K, h.spec, '', t); const s = K.change && !/\\b(?:to|in|into|on|from|off) my (?:tasks?|to ?dos?|calendar|planner|notes?|reminders?|(?:shopping |grocery |task )?list)\\b/i.test(t) ? await K.change(JSON.parse(JSON.stringify(h.spec)), t, { open: open() }) : null;"
],
[
"studio/kinds/posts.js",
"const V = (s) => ALL[s.sort].find(",
"const V = (s) => (s.id === 'own' && Array.isArray(s.own) ? s.own : null) || ALL[s.sort].find("
],
[
"studio/kinds/copy.js",
"sp = (o, t, c, K) => ({ look:",
"sp = (o, t, c, K) => ({ own: 0, look:"
],
[
"studio/kinds/copy.js",
"const on = (s, B) =>",
"/* words an AI wrote for this very record (../ai/fill.js): they count while tone, length and subject are the ones they were written for */\nconst mine = (s) => (s.own && Array.isArray(s.own.b) && Object.keys(s.own.at || {}).every((k) => s.own.at[k] === s[k]) && (!s.fill.price || /\\{price:/.test(JSON.stringify(s.own.b)) || JSON.stringify(s.own.b).includes(s.fill.price)) ? s.own.b : null);\nconst on = (s, B) =>"
],
[
"studio/kinds/copy.js",
"function mailOf(s) {\n",
"function mailOf(s) {\n  const o = mine(s); if (o) return on(s, o.map((b, i) => (i === 1 && s.extra.length ? [b[0], [...b[1].slice(0, -1), ...s.extra, ...b[1].slice(-1)], 1] : b)));\n"
],
[
"studio/kinds/copy.js",
"function shots(s) { const a",
"function shots(s) { if (mine(s)) return mine(s); const a"
],
[
"studio/kinds/copy.js",
"const callOf = (s) => { const a",
"const callOf = (s) => { if (mine(s)) return on(s, [...mine(s), ...(s.extra.length ? [['Also', s.extra, 0]] : [])]); const a"
],
[
"studio/kinds/copy.js",
"L = []; for (let i = 0; L.length < s.n && i < 40; i++)",
"L = [...(mine(s) || [])]; for (let i = 0; !mine(s) && L.length < s.n && i < 40; i++)"
],
[
"studio/kinds/copy.js",
"(?: (?:for|at|is|costs?))? \\$?(\\d{1,6})(?: dollars)?$/i.exec(t))) { s.rows.push",
"(?: (?:for|at|is|are|costs?))? \\$?(\\d{1,6})(?: dollars)?$/i.exec(t))) { s.rows.push"
],
[
"studio/kinds/copy.js",
"(.{2,40}?) (?:is|costs?|to|at|for) \\$?(\\d{1,6})",
"(.{2,40}?) (?:is|are|costs?|to|at|for) \\$?(\\d{1,6})"
],
[
"studio/kinds/plan.js",
"byId(s.trade)",
"textsOf(s)",
0
],
[
"studio/kinds/plan.js",
"GEN = { id: 'any', ...ANY };",
"GEN = { id: 'any', ...ANY };\n/* words an AI wrote for this very plan (../ai/fill.js) stand in front of the ones for the trade */\nconst textsOf = (s) => { const x = T.find((y) => y.id === s.trade) || GEN; return s.own && s.own.trade === s.trade ? { ...x, ...s.own } : x; };"
],
[
"studio/kinds/learn.js",
"own = (s.own || []).map((x) => [x[0], x[1], [], ''])",
"own = (s.own || []).map((x) => [x[0], x[1], x[2] || [], x[3] || ''])"
],
[
"front.js",
"|mind ?maps?|timelines?)\";",
"|mind ?maps?|timelines?|cross ?words?|word ?search(?:es)?|puzzles?|bingo|(?:work|cheat|sign[- ]?up|fact) ?sheets?|handouts?|trees?|comparisons?|pros and cons|outlines?|(?:hand|welcome) ?books?|manuals?|instructions|tutorials?|questionnaires?|polls?|bios?|descriptions?|listings?|slogans?|tag ?lines?|ideas|names|questions|riddles|ice ?breakers?|(?:scavenger|treasure) hunts?|info ?graphics?|press releases?|bulletins?|hooks?|first lines|toasts?|(?:price|packing) lists?|lists? of|agendas?|minutes|(?:permission|consent) slips?|waivers?|emergency (?:numbers|contacts?)|(?:bucket|contact|emergency) lists?|(?:vision|goal) boards?|(?:reading|mileage|sleep|maintenance|visitor|expense|medication|baby|time|call|food) logs?|glossar(?:y|ies)|programs?|truth or dare|tongue twisters?|(?:spelling|sight) words|performance reviews?|swot(?: analys[ie]s)?|[a-z]+ sheets?|(?:monthly|printable|blank|wall|one page) calendars?|calendars? for)\";"
],
[
"front.js",
"|resume|quiz|itinerary|made things?|",
"|resume|quiz|itinerary|crossword|word search|bingo|recipe|cookbook|timeline|survey|sign[- ]?up sheet|family tree|org chart|mind map|newsletter|comparison|guide|manual|article|essay|outline|lesson plan|job ad|bio|slogan|faq|worksheet|scavenger hunt|check ?list|flash ?card|letter|poem|song|script|price list|made things?|"
]
]''')
files, done, missed = {}, 0, []
for f, a, b, *every in STEPS:
    p = os.path.join(ROOT, f); s = files.get(f) or open(p, encoding='utf-8').read(); files[f] = s
    if f == 'studio/index.js' and MARK in s: print('already in, nothing to do'); sys.exit(0)
    if b in s: done += 1
    elif a in s: files[f] = s.replace(a, b) if every else s.replace(a, b, 1); done += 1
    else: missed.append((f, a[:150]))
files['studio/index.js'] = files['studio/index.js'].rstrip('\n') + '\n' + MARK
for f, s in files.items(): open(os.path.join(ROOT, f), 'w', encoding='utf-8', newline='\n').write(s)
print(f'{done} of {len(STEPS)} places wired'); [print('  not found:', f, '|', a) for f, a in missed]; sys.exit(1 if missed else 0)
