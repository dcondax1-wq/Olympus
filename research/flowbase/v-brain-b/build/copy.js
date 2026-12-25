// brain.json -> brain-copy.js (the copy used when the page is opened straight from a folder)
const fs = require('fs'), p = require('path').join(__dirname, '..'); fs.writeFileSync(p + '/brain-copy.js', 'window.BRAIN=' + JSON.stringify(JSON.parse(fs.readFileSync(p + '/brain.json', 'utf8'))).replace(/</g, '\\u003c') + ';\n');
