// Runs the SEO engine of the page (tools/web_public/agency/seo/seocore.js) for the command line: one engine, one score. Called by agency/seo.py.
//   node agency/seo_run.mjs job.json    job = {biz, before?, after?, agency?, numbers?, when?, out}
import fs from 'node:fs';
import path from 'node:path';
import * as C from '../tools/web_public/agency/seo/seocore.js';
import { offerHtml } from '../tools/web_public/agency/seo/seooffer.js';
import { reportHtml } from '../tools/web_public/agency/seo/seoreport.js';
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), B = job.biz, out = job.out, made = [], res = { made };
const put = (f, s) => { const p = path.join(out, f); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, s); made.push(f); };
const b = C.biz(B), plan = C.pagePlan(B), prof = C.profileText(B);
put('schema.html', C.schemaTag(B) + '\n');
put('searches.csv', C.searchesCsv(B));
put('what-you-get.html', offerHtml({ biz: B, agency: job.agency }));
put('robots.txt', C.robots(B));
put('sitemap.xml', C.sitemap(B, true));
const RANK = { 5: 'needs it now', 4: 'ready to call', 3: 'comparing', 2: 'asking' };
put('page-plan.md', `# Page plan: ${b.name}\n\n${b.sample ? 'SAMPLE: a made-up business.\n\n' : ''}Build the pages marked FIRST now. The order is a rule (urgent services first), not search numbers.\n` + plan.map((p) => `\n## ${p.name} (${p.path})${p.first ? ' FIRST' : ''}\n\n- Title: ${p.title}\n- Description: ${p.desc}\n- Headline: ${p.h1}\n- Parts: ${p.parts.join('; ')}\n${p.ask.length ? p.ask.map((q) => `- Question: ${q} ${C.answerFor(q) ? 'Draft for the client to check: ' + C.answerFor(q) : 'Ask them: only they know this.'}\n`).join('') : ''}- Links to: ${p.links.join(', ')}\n- Needs: ${p.needs.join('; ')}\n${p.searches.length ? '- Searches: ' + p.searches.map((s) => `${s.q} (${RANK[s.rank]})`).join('; ') + '\n' : ''}`).join(''));
put('google-profile.md', `# Google profile: ${b.name}\n` + C.PROFILE.map((g) => `\n## ${g.g}\n` + g.items.map(([, name, why, who, min, key]) => `- [ ] **${name}** (${who === 'client' ? 'the client' : 'you'}, ${min} min). ${why}${key && prof[key] ? '\n\n  ```\n' + prof[key].split('\n').map((l) => '  ' + l).join('\n') + '\n  ```\n' : ''}`).join('\n')).join('\n') + '\n');
if (job.before) {
  const src = fs.readFileSync(job.before, 'utf8'), a = C.audit(src, B); let after, fx = null;
  if (job.after) after = C.audit(fs.readFileSync(job.after, 'utf8'), B); else { fx = C.fixPage(src, B); after = C.audit(fx.html, B); put('home-corrected.html', fx.html); }
  const all = job.more && job.more.length ? C.siteCheck([{ name: 'Home', html: src }, ...job.more.map((f) => ({ name: path.basename(f).replace(/\.html?$/i, ''), html: fs.readFileSync(f, 'utf8') }))]) : null; if (all) res.site = all.issues.map((c) => c.name + ': ' + c.saw);
  put('report.html', reportHtml({ all: job.after ? null : all, biz: B, before: a, after, afterKind: job.after ? 'live' : 'copy', beforeWhen: job.when, afterWhen: job.now, agency: job.agency, numbers: job.numbers }));
  put('checks.csv', 'check,before,after,seen before,fix\n' + a.checks.filter((c) => c.ok !== null).map((c) => [c.name, c.ok, after.checks.find((k) => k.id === c.id).ok, c.saw, c.fix].map((v) => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(',')).join('\n') + '\n');
  put('note.txt', C.note(B, a, job.agency) + '\n');
  Object.assign(res, { before: a.score, after: after.score, empty: a.empty, worst: C.worst(a, 3).map((c) => c.name + ': ' + c.saw) });
}
console.log(JSON.stringify(res));
