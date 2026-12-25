#!/bin/bash
# takes the captain's newest brain.json into this page
set -e; cd "$(dirname "$0")/.."
git fetch -q origin night-1225-of-all; git show FETCH_HEAD:research/flowbase/brain.json > brain.json.new; mv brain.json.new brain.json; node build/copy.js
node -e 'const d=JSON.parse(require("fs").readFileSync("brain.json"));console.log(d.regions.reduce((a,r)=>a+r.count,0)+" findings, "+d.regions.length+" regions")'
