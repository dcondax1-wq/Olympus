#!/bin/bash
# Your Olympus notes on a Mac, in the free Obsidian app. One line in Terminal starts it (docs/OBSIDIAN.md, "On your MacBook").
# It puts four things on the Mac: Apple's git (only if it is missing), GitHub's sign-in tool, the notes folder, the Obsidian app with
# its free Git plugin (notes come and go every 10 minutes). It asks for no password itself: the sign-in happens on github.com in the browser.
# It deletes nothing. Run it again any time: it carries on where it stopped. Written for the Mac's own bash 3.2.
set -u
REPO="dcondax1-wq/obsidian-vault"; OWNER="${REPO%%/*}"
VAULT="${OLY_VAULT:-$HOME/Olympus Notes}"
BIN="$HOME/.olympus/bin"; GH="$BIN/gh"
GH_V="2.108.0"; APP_V="1.16.2"; PLUG_V="2.45.0"
TEST_REPO="${OLY_TEST_REPO:-}"                       # tests only: a made-up notes folder, no sign-in
URL="https://github.com/$REPO"; [ -n "$TEST_REPO" ] && URL="$TEST_REPO"

say()  { printf '\n%s\n' "$*"; }
ok()   { printf '   done: %s\n' "$*"; }
stop() { printf '\nSTOPPED: %s\nNothing was deleted. Send Claude a photo of this window.\n' "$*"; exit 1; }
get()  { curl -fL --retry 3 --connect-timeout 20 -sS -o "$2" "$1"; }

[ "$(uname -s)" = "Darwin" ] || stop "this is for a Mac."
TMP="$(mktemp -d "${TMPDIR:-/tmp}/olympus.XXXXXX")" || stop "no room for temporary files."
MNT=""
clean() { [ -n "$MNT" ] && hdiutil detach "$MNT" -quiet >/dev/null 2>&1; rm -rf "$TMP"; }
trap clean EXIT

say "Olympus notes on this Mac. About 5 to 20 minutes, most of it waiting."

# 1. git
say "1 of 5  Apple's git"
if ! xcode-select -p >/dev/null 2>&1; then
  xcode-select --install >/dev/null 2>&1
  echo "   A window from Apple asks to install the command line developer tools."
  echo "   Click Install, then Agree. Leave this window open: it waits for you."
  n=0
  until xcode-select -p >/dev/null 2>&1 && git --version >/dev/null 2>&1; do
    sleep 10; n=$((n + 1)); [ $((n % 6)) -eq 0 ] && echo "   still waiting ($((n / 6)) min)"
    [ "$n" -ge 540 ] && stop "Apple's tools were not installed after 90 minutes."
  done
fi
git --version >/dev/null 2>&1 || stop "git does not start. If a window about a license opened, agree to it and run the same line again."
ok "$(git --version)"

# 2. GitHub's sign-in tool, checked against GitHub's own list
say "2 of 5  GitHub sign-in"
if [ ! -x "$GH" ]; then
  arch="amd64"; [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = "1" ] && arch="arm64"
  zip="gh_${GH_V}_macOS_${arch}.zip"; base="https://github.com/cli/cli/releases/download/v${GH_V}"
  get "$base/$zip" "$TMP/$zip" && get "$base/gh_${GH_V}_checksums.txt" "$TMP/sums.txt" || stop "GitHub's tool did not download. Is the Mac online?"
  want="$(awk -v f="$zip" '$2 == f {print $1}' "$TMP/sums.txt")"; have="$(shasum -a 256 "$TMP/$zip" | awk '{print $1}')"
  [ -n "$want" ] && [ "$want" = "$have" ] || stop "GitHub's tool came in damaged. Run the same line again."
  ditto -x -k "$TMP/$zip" "$TMP/gh" && mkdir -p "$BIN" && cp "$TMP/gh/gh_${GH_V}_macOS_${arch}/bin/gh" "$GH" && chmod 755 "$GH" || stop "GitHub's tool could not be saved."
fi
"$GH" --version >/dev/null 2>&1 || stop "GitHub's tool does not start."
if [ -z "$TEST_REPO" ]; then
  unset GH_TOKEN GITHUB_TOKEN
  if ! "$GH" auth status -h github.com >/dev/null 2>&1; then
    echo "   A GitHub page opens in your browser. Sign in there as $OWNER if it asks."
    echo "   Then paste the code (it is already copied: Command V), click Continue and Authorize."
    ( sleep 4; open "https://github.com/login/device" ) &
    GH_PROMPT_DISABLED=1 "$GH" auth login -h github.com -p https --web --clipboard --skip-ssh-key || stop "the GitHub sign-in did not finish. Run the same line again."
  fi
  who="$("$GH" api user --jq .login 2>/dev/null)"
  if ! "$GH" api "repos/$REPO" --silent >/dev/null 2>&1; then
    "$GH" auth logout -h github.com ${who:+-u "$who"} >/dev/null 2>&1
    stop "you signed in as '${who:-?}', and that account cannot see the notes. On github.com sign out, sign in as $OWNER, then run the same line again."
  fi
  ok "signed in as $who"
fi

# 3. the notes. The sign-in is used for this folder only; the Mac's other git settings stay as they are
say "3 of 5  Your notes"
HELPER="!'$GH' auth git-credential"
if [ -d "$VAULT/.git" ]; then
  [ "$(git -C "$VAULT" config --get remote.origin.url)" = "$URL" ] || stop "the folder '$VAULT' belongs to something else."
elif [ -e "$VAULT" ] && [ -n "$(ls -A "$VAULT" 2>/dev/null)" ]; then
  stop "there is already a folder '$VAULT' with other things in it."
else
  git -c credential.helper= -c credential.helper="$HELPER" clone -q "$URL" "$VAULT" || stop "the notes did not download."
fi
g() { git -C "$VAULT" "$@"; }
g config --unset-all credential.helper >/dev/null 2>&1
g config --add credential.helper ""; g config --add credential.helper "$HELPER"
g config user.name "$OWNER"; g config user.email "$OWNER@users.noreply.github.com"; g config pull.rebase false
g pull -q --no-edit >/dev/null 2>&1 || echo "   (could not fetch the newest notes just now; the app tries again by itself)"
# what belongs to this Mac only (open tabs, the plugin itself) never goes back to the shared notes
g update-index --skip-worktree .obsidian/workspace.json >/dev/null 2>&1
for x in ".obsidian/plugins/" ".obsidian/community-plugins.json" ".obsidian/core-plugins.json" ".obsidian/workspace*.json" ".DS_Store" ".trash/"; do
  grep -qxF "$x" "$VAULT/.git/info/exclude" 2>/dev/null || echo "$x" >> "$VAULT/.git/info/exclude"
done
ok "$(find "$VAULT" -name '*.md' -not -path '*/.git/*' | wc -l | tr -d ' ') notes in '$VAULT'"

# 4. the plugin that keeps them up to date
say "4 of 5  Automatic updates"
P="$VAULT/.obsidian/plugins/obsidian-git"; mkdir -p "$P" || stop "the plugin folder could not be made."
if [ ! -s "$P/main.js" ]; then
  for f in main.js manifest.json styles.css; do
    get "https://github.com/Vinzent03/obsidian-git/releases/download/$PLUG_V/$f" "$TMP/$f" || stop "the Git plugin did not download."
  done
  cp "$TMP/main.js" "$TMP/manifest.json" "$TMP/styles.css" "$P/" || stop "the Git plugin could not be saved."
fi
[ -s "$P/data.json" ] || cat > "$P/data.json" <<'J'
{
  "commitMessage": "notes from the MacBook {{date}}",
  "autoCommitMessage": "notes from the MacBook {{date}}",
  "autoSaveInterval": 10,
  "autoPullInterval": 10,
  "autoPullOnBoot": true,
  "pullBeforePush": true,
  "syncMethod": "merge",
  "disablePopups": true,
  "showErrorNotices": true
}
J
C="$VAULT/.obsidian/community-plugins.json"
if [ ! -s "$C" ]; then echo '["obsidian-git"]' > "$C"; elif ! grep -q '"obsidian-git"' "$C"; then echo "   (turn on 'Git' under Settings, Community plugins: you have other plugins there already)"; fi
ok "every 10 minutes, both ways"

# 5. the app
say "5 of 5  The Obsidian app"
APP=""; for d in "/Applications" "$HOME/Applications"; do [ -d "$d/Obsidian.app" ] && APP="$d/Obsidian.app"; done
if [ -z "$APP" ]; then
  echo "   downloading (224 MB)"
  get "https://github.com/obsidianmd/obsidian-releases/releases/download/v$APP_V/Obsidian-$APP_V.dmg" "$TMP/o.dmg" || stop "the Obsidian app did not download."
  mkdir -p "$TMP/mnt" && hdiutil attach "$TMP/o.dmg" -nobrowse -readonly -quiet -mountpoint "$TMP/mnt" || stop "the Obsidian download does not open."
  MNT="$TMP/mnt"
  codesign --verify --deep --strict "$MNT/Obsidian.app" 2>/dev/null || stop "the Obsidian download is not signed the way it should be."
  D="/Applications"; [ -w "$D" ] || { D="$HOME/Applications"; mkdir -p "$D"; }
  ditto "$MNT/Obsidian.app" "$D/Obsidian.app" || stop "the Obsidian app could not be saved."
  APP="$D/Obsidian.app"
fi
ok "$APP"

# tell the app about the notes folder, unless it is already running or knows it
CFG="$HOME/Library/Application Support/obsidian/obsidian.json"
if ! pgrep -xq Obsidian; then
  mkdir -p "$(dirname "$CFG")"
  VAULT="$VAULT" CFG="$CFG" osascript -l JavaScript >/dev/null 2>&1 <<'J'
ObjC.import('Foundation');
const env = $.NSProcessInfo.processInfo.environment, at = (k) => ObjC.unwrap(env.objectForKey(k)), cfg = at('CFG'), vault = at('VAULT');
const raw = ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError(cfg, $.NSUTF8StringEncoding, null));
const j = raw ? JSON.parse(raw) : {}; j.vaults = j.vaults || {};
let id = Object.keys(j.vaults).find((k) => j.vaults[k].path === vault);
if (!id) { id = ''; while (id.length < 16) id += Math.floor(Math.random() * 16).toString(16); j.vaults[id] = { path: vault }; }
Object.keys(j.vaults).forEach((k) => { delete j.vaults[k].open; }); j.vaults[id].ts = Date.now(); j.vaults[id].open = true;
$(JSON.stringify(j)).writeToFileAtomicallyEncodingError(cfg, true, $.NSUTF8StringEncoding, null);
J
  open -a "$APP" || stop "the Obsidian app did not start."
fi
if ! grep -qF "$(basename "$VAULT")" "$CFG" 2>/dev/null; then
  open "$(dirname "$VAULT")"
  say "One click is left. In Obsidian choose 'Open folder as vault' (if you see notes already: the vault name at the bottom left, Manage vaults),
then pick the folder '$(basename "$VAULT")' in your home folder. That folder is open in a Finder window now."
fi
say "ALL SET. If Obsidian asks whether you trust the author of this vault, click the button that trusts it and turns the plugins on.
Your notes: the Claude folder on the left, then Claude Home."
