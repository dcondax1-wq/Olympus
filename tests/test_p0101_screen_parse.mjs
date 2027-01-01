// The words of an answer become shapes (tools/web_public/jarvis/rich/): markdown, maths, code, charts, flows; while it is still coming too. Run: node tests/test_p0101_screen_parse.mjs
import { parse, inline, shaped, plainOf, copyOf, nextOf, okLink, okPic } from '../tools/web_public/jarvis/rich/parse.js';
import { tree } from '../tools/web_public/jarvis/rich/tex.js';
import { lines } from '../tools/web_public/jarvis/rich/code.js';
import { chartOf, flowOf, fmt } from '../tools/web_public/jarvis/rich/draw.js';
let n = 0, bad = 0; const J = JSON.stringify, ok = (name, v, more) => { n++; if (!v) bad++; console.log(`[${v ? 'PASS' : 'FAIL'}] ${name}${v ? '' : '  -> ' + J(more)}`); };
const kinds = (s, o) => parse(s, o).map((b) => b.t).join(' '), flat = (c) => c.map((x) => (typeof x === 'string' ? x : x.c ? `<${x.t}>${flat(x.c)}</${x.t}>` : `<${x.t}:${x.x ?? x.n ?? ''}>`)).join('');
const FULL = 'Lead with **bold** and `code`.\n\n## One\nText [1].\n\n1. one\n   - sub\n2. two\n\n| a | b |\n|---|--:|\n| 1 | 2 |\n\n> [!tip] Do it\n> more words\n\n$$\nx = \\frac{1}{2}\n$$\n\n```python\nprint(1)\n```\n\n---\n\nEnd with $x^2$.';
ok('every kind of block', kinds(FULL) === 'p h p ol table quote math code hr p', kinds(FULL));
ok('money is money, maths is maths', flat(inline('It costs $5 and $10, and $x^2$ too')) === 'It costs $5 and $10, and <math:x^2> too', flat(inline('It costs $5 and $10, and $x^2$ too')));
ok('snake_case and 2*3*4 stay as they are', flat(inline('snake_case_name is 2*3*4')) === 'snake_case_name is 2*3*4', flat(inline('snake_case_name is 2*3*4')));
ok('a list right under its sentence is a list', /^p ul$/.test(kinds('Three things:\n- a\n- b')), kinds('Three things:\n- a\n- b'));
ok('a link that runs something is no link', !okLink('javascript:alert(1)') && !okLink('data:text/html,x') && !okLink('file:///etc/passwd') && !!okLink('https://nasa.gov/a'), 0);
ok('a picture may not carry his words to somebody', !okPic('https://evil.example/p.png?q=secret') && !!okPic('https://upload.wikimedia.org/a.jpg') && !!okPic('data:image/png;base64,AAAA') && !okPic('data:text/html,x') && !okPic('data:image/svg+xml,<svg onload=1>'), [okPic('https://evil.example/p.png?q=secret'), okPic('data:image/svg+xml,<svg onload=1>')]);
ok('the drawn answer never holds a bad address', !/javascript:|evil\.example/.test(J(parse('[x](javascript:alert(1)) ![p](https://evil.example/p.png?q=1)').map((b) => b.c))), parse('[x](javascript:alert(1)) ![p](https://evil.example/p.png?q=1)'));
/* while it is coming */
let crash = ''; for (let i = 1; i <= FULL.length; i++) { try { parse(FULL.slice(0, i), { open: true }); } catch (e) { crash = crash || `${i}: ${e}`; } } ok('cut at any letter it still draws', !crash, crash);
const seen = []; for (let i = 1; i <= FULL.length; i++) { const s = J(parse(FULL.slice(0, i), { open: true }).filter((b) => b.t === 'p' || b.t === 'h').map((b) => flat(b.c))); if (/\*\*|##|`/.test(s)) seen.push(s.slice(-60)); } ok('no half mark is ever on the screen', !seen.length, seen.slice(0, 3));
ok('a table waits for its second line', !/\|/.test(J(parse('| a | b', { open: true }))) && kinds('| a | b |\n|---|---|\n| 1 | 2 |', { open: true }) === 'table', parse('| a | b', { open: true }));
ok('half a link waits', !/http|\[/.test(flat(inline('see [Nasa](https://na', true))), flat(inline('see [Nasa](https://na', true)));
/* the plain copy */
const P = copyOf(FULL + '\n\n```js\nif (a) {\n    b();\n}\n```'); ok('the copy has no marks; dashes, tabs and the code stay', !/\*\*|##|```|\$\$/.test(P) && /\n    b\(\);\n/.test(P) && /1\. one\n   - sub\n2\. two/.test(P) && /a\tb\n1\t2/.test(P), P); ok('the spoken words have no marks', !/\*\*|##|```/.test(plainOf(FULL)), plainOf(FULL));
const Q = 'Yes, sir.\n\n```next\n- Why?? now\n2. And how much?\n```'; ok('the next questions are cut out, half a fence never shows', J(nextOf(Q)) === J({ md: 'Yes, sir.', next: ['Why?? now', 'And how much?'] }) && [...Q].every((_, i) => !/nex|Why/.test(nextOf(Q.slice(0, i + 1), true).md)) && nextOf('a\n```js\nx\n```').md === 'a\n```js\nx\n```', nextOf(Q));
ok('what has a shape', shaped('## a\nb') && shaped('- a\n- b') && !shaped('Canberra, sir.') && !shaped('It is **Canberra**.'), [shaped('It is **Canberra**.')]);
/* maths, code, drawings */
ok('fractions, roots, sums, matrices', ['\\frac{1}{2}', '\\sqrt[3]{x}', '\\sum_{i=1}^n i^2', '\\begin{pmatrix}1&2\\\\3&4\\end{pmatrix}', '\\int_0^1 x\\,dx'].every((x) => { try { return !!tree(x); } catch (e) { return false; } }), 0);
ok('broken maths is no crash', ['\\frac{1', '^', '{', '\\begin{x}', '}'].every((x) => { try { tree(x); return true; } catch (e) { return false; } }), 0);
ok('code is coloured and nothing of it is lost', lines('def f(x):\n    return "a" + str(x)  # hi', 'python').map((l) => l.map((t) => t[1]).join('')).join('\n') === 'def f(x):\n    return "a" + str(x)  # hi', 0);
const c = chartOf('type: line\ntitle: T\nunit: $\n5 years: 14695\n10 years: 36589'); ok('a chart is read', c.type === 'line' && c.rows.length === 2 && c.rows[1][1] === 36589 && fmt(36589, '$') === '$36,589', c);
const f = flowOf('Paycheck -> Auto transfer -> Fund\nFund -> Leave it: always'); ok('a flow is read', f && f.nodes.length === 4 && f.edges.length === 3 && f.edges[2].t === 'always', f);
ok('a mermaid flowchart is read too', (() => { const m = flowOf('flowchart TD\nA[Start] --> B{Rain?}\nB -->|yes| C[Umbrella]'); return m && m.nodes.length === 3 && m.edges[1].t === 'yes'; })(), 0);
const big = `${'word '.repeat(20)}\n\n`.repeat(400), t0 = performance.now(); parse(big); const ms = performance.now() - t0; ok('a very long answer is quick', ms < 150, ms);
console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
