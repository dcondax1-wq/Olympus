/* node shared/build_index.js            writes index.html: shared files, then every mode's files (its mode.css, then the scripts named in <id>/files.txt, mode.js last)
   node shared/build_index.js --bundle   also writes dist/mix.html: the same page as ONE file with everything inside */
const fs = require('fs'), path = require('path'), R = path.join(__dirname, '..'), has = (f) => fs.existsSync(path.join(R, f)), IDS = ['desk', 'next', 'detect', 'coach', 'teach'];
const js = ['shared/data.js', 'shared/nq_bars.js', 'shared/plans.js', 'shared/planner_core.js', 'shared/model.js', 'shared/brain/history.js', 'shared/brain/reader.js', 'shared/chart.js', 'shared/frame.js'].filter(has), css = ['shared/frame.css'];
if (has('shared/files.txt')) js.push(...fs.readFileSync(path.join(R, 'shared/files.txt'), 'utf8').split(/\s+/).filter((x) => x && has(x)));
for (const id of IDS) {
  if (has(id + '/mode.css')) css.push(id + '/mode.css'); const list = has(id + '/files.txt') ? fs.readFileSync(path.join(R, id, 'files.txt'), 'utf8').split(/\s+/).filter(Boolean).map((x) => x.includes('/') ? x : id + '/' + x) : ['logic.js', 'data.js'].map((x) => id + '/' + x);
  for (const f of list) if (f !== id + '/mode.js' && has(f) && !js.includes(f)) js.push(f); if (has(id + '/mode.js')) js.push(id + '/mode.js');
}
const head = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no"><meta name="theme-color" content="#000000"><meta name="color-scheme" content="dark"><title>The live chart</title>';
const body = `<body><main id="app">
<header id="head"><div id="pxl"><span id="px">&nbsp;</span><span id="chg"></span></div><div id="when">&nbsp;</div><button id="dayb" aria-haspopup="true" aria-expanded="false"><span></span><i></i></button><p id="note">Mock-up. Trading is off.</p></header>
<p id="line" aria-live="polite"></p>
<section id="chart" aria-label="NQ chart. Drag to move, pinch to zoom, tap a candle, press and hold to read a price, double tap to come back to now."></section>
<nav id="ctl"><button id="play" aria-label="Play the day"></button><div id="scrub" role="slider" tabindex="0" aria-label="Time of day"><canvas id="mini"></canvas></div><button id="speed" aria-label="Replay speed">Normal</button><button id="tf" aria-label="Candle size">5 min</button></nav>
<section id="panel"></section>
<nav id="tabs" role="tablist" aria-label="Five ways to read the chart"></nav>
<div id="menu" hidden></div>
</main>`;
fs.writeFileSync(path.join(R, 'index.html'), head + css.map((f) => `<link rel="stylesheet" href="${f}">`).join('') + '</head>\n' + body + js.map((f) => `<script src="${f}"></script>`).join('\n') + '\n<script>Mix.start()</script></body></html>\n');
console.log('index.html:', js.join(' '));
if (process.argv.includes('--bundle')) { const rd = (f) => fs.readFileSync(path.join(R, f), 'utf8'); fs.mkdirSync(path.join(R, 'dist'), { recursive: true }); const out = head + css.map((f) => '<style>' + rd(f) + '</style>').join('\n') + '</head>\n' + body + js.map((f) => '<script>' + rd(f).replace(/<\/script/gi, '<\\/script') + '</script>').join('\n') + '\n<script>Mix.start()</script></body></html>\n'; fs.writeFileSync(path.join(R, 'dist/mix.html'), out); console.log('dist/mix.html', (out.length / 1e6).toFixed(2), 'MB'); }
