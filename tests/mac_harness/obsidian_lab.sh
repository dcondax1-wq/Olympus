#!/bin/bash
# The Mac installer (docs/mac/obsidian.sh) on a real Mac with a made-up notes folder: everything but the owner's own sign-in.
set -u
OUT="$PWD/lab_out"; mkdir -p "$OUT"; LAB="$(mktemp -d)"; FAILS=0
check() { if eval "$2"; then echo "PASS $1"; else echo "FAIL $1"; FAILS=$((FAILS + 1)); fi; }
{
sw_vers; uname -m; /bin/bash --version | head -1; git --version
# made-up notes
git init -q --bare -b main "$LAB/fake.git"; git clone -q "$LAB/fake.git" "$LAB/claude" 2>/dev/null; cd "$LAB/claude"; git checkout -q -b main 2>/dev/null
mkdir -p Claude Inbox .obsidian; echo "# Claude Home
A made-up note." > "Claude/Claude Home.md"; echo "# Inbox" > "Inbox/start.md"
echo '{"defaultViewMode":"preview","newFileLocation":"folder","newFileFolderPath":"Inbox"}' > .obsidian/app.json
echo '{"main":{"id":"m","type":"split","children":[{"id":"t","type":"tabs","children":[{"id":"h","type":"leaf","state":{"type":"markdown","state":{"file":"Claude/Claude Home.md","mode":"preview"}}}]}]},"active":"h","lastOpenFiles":[]}' > .obsidian/workspace.json
git add -A; git -c user.name=Claude -c user.email=noreply@anthropic.com commit -q -m one; git push -q origin main; cd - >/dev/null
S="$PWD/docs/mac/obsidian.sh"; export OLY_TEST_REPO="$LAB/fake.git"; V="$HOME/Olympus Notes"
git config --global --get credential.helper > "$LAB/g0"; 
echo "=== first run"; /bin/bash -c "$(cat "$S")"; echo "exit $?"
check "app installed and signed" 'codesign --verify --deep "/Applications/Obsidian.app"'
check "gatekeeper accepts it" 'spctl -a -t exec "/Applications/Obsidian.app"'
check "notes are here" '[ -f "$V/Claude/Claude Home.md" ]'
check "plugin complete" '[ -s "$V/.obsidian/plugins/obsidian-git/main.js" ] && [ -s "$V/.obsidian/plugins/obsidian-git/manifest.json" ]'
git -C "$V" status --porcelain    # Obsidian itself writes appearance.json (its look settings): fine to share
check "nothing of this Mac goes back (only the look settings may)" '! git -C "$V" status --porcelain | grep -vE "\.obsidian/(app|appearance|graph)\.json" | grep -q .'
check "app knows the folder" 'grep -q "Olympus Notes" "$HOME/Library/Application Support/obsidian/obsidian.json"'
check "git settings of the Mac itself unchanged" '[ "$(git config --global --get credential.helper)" = "$(cat "$LAB/g0")" ]'
sleep 12; check "app is running" 'pgrep -x Obsidian >/dev/null'; screencapture -x "$OUT/1_first_open.png" 2>/dev/null
echo "=== what the sign-in shows (nobody signs in)"
( GH_CONFIG_DIR="$LAB/ghc" GH_PROMPT_DISABLED=1 "$HOME/.olympus/bin/gh" auth login -h github.com -p https --web --clipboard --skip-ssh-key > "$LAB/login.txt" 2>&1 & p=$!; sleep 7; kill $p 2>/dev/null )
CODE="$(grep -oE '[A-Z0-9]{4}-[A-Z0-9]{4}' "$LAB/login.txt" | head -1)"; sed -E 's/[A-Z0-9]{4}-[A-Z0-9]{4}/XXXX-XXXX/' "$LAB/login.txt"
check "code is on the clipboard" '[ -n "$CODE" ] && [ "$(pbpaste)" = "$CODE" ]'
echo "=== the app itself"
osascript -e 'quit app "Obsidian"'; sleep 4; pkill -x Obsidian; sleep 1
sed -i '' -e 's/"autoSaveInterval": 10/"autoSaveInterval": 1/' -e 's/"autoPullInterval": 10/"autoPullInterval": 1/' "$V/.obsidian/plugins/obsidian-git/data.json"
open -a Obsidian --args --remote-debugging-port=9222; sleep 10
node tests/mac_harness/obsidian_cdp.mjs "$OUT" ; check "trust button found and clicked" '[ -f "$OUT/trusted" ]'
echo "typed on the Mac" > "$V/Inbox/from the Mac.md"
cd "$LAB/claude"; echo "from Claude" > "Claude/new.md"; git add -A; git -c user.name=Claude -c user.email=noreply@anthropic.com commit -q -m two; git push -q origin main; cd - >/dev/null
for i in $(seq 1 20); do sleep 10; git -C "$LAB/fake.git" ls-tree -r --name-only main | grep -q "from the Mac" && [ -f "$V/Claude/new.md" ] && break; done; echo "waited $((i * 10)) s"
check "a note typed on the Mac arrives" 'git -C "$LAB/fake.git" ls-tree -r --name-only main | grep -q "from the Mac"'
check "a note Claude wrote arrives on the Mac" '[ -f "$V/Claude/new.md" ]'
git -C "$LAB/fake.git" log --format='%an <%ae> %s' main | head -6; git -C "$LAB/fake.git" ls-tree -r --name-only main
check "only notes went back" '! git -C "$LAB/fake.git" ls-tree -r --name-only main | grep -E "plugins|community-plugins|DS_Store"'
echo "=== second run (app open)"; /bin/bash "$S"; check "second run ok" '[ $? -eq 0 ]'
mkdir -p "$LAB/other"; echo x > "$LAB/other/mine.txt"; echo "=== a folder with other things in it"; OLY_VAULT="$LAB/other" /bin/bash "$S"; check "stops, touches nothing" '[ "$(ls -A "$LAB/other")" = "mine.txt" ]'
echo "FAILS=$FAILS"
} 2>&1 | tee "$OUT/log.txt"
grep -q "^FAILS=0" "$OUT/log.txt"
