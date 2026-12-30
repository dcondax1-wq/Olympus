#!/bin/bash
# Where is the source of the installed app "Olympus Desk"? Looks only, changes nothing, prints only paths and versions. Paste the result back to Claude.
# Not looked into: your documents' text. A file counts when it holds the app's own words (goRoom, followRoom, the message handler "desk").
set -u
APP=""; for a in "/Applications/Olympus Desk.app" "$HOME/Applications/Olympus Desk.app"; do [ -d "$a" ] && APP="$a" && break; done
[ -z "$APP" ] && APP="$(mdfind "kMDItemFSName == 'Olympus Desk.app'" 2>/dev/null | head -n 1)"
TOOLS=""; xcode-select -p >/dev/null 2>&1 && TOOLS=1                                # without them, git and strings would only open an install window
short() { sed "s#$HOME#~#g"; }
info()  { defaults read "$APP/Contents/Info" "$1" 2>/dev/null; }

echo "=== OLYMPUS DESK ==="
if [ -n "$APP" ]; then
  echo "app: $APP" | short
  echo "version: $(info CFBundleShortVersionString) ($(info CFBundleVersion)), id: $(info CFBundleIdentifier), built with: $(info DTXcode) $(info DTSDKName)"
  echo "changed: $(stat -f '%Sm' "$APP/Contents/MacOS" 2>/dev/null), kind: $(file -b "$APP/Contents/MacOS/"* 2>/dev/null | head -n 1 | cut -c1-80)"
  echo "web files:"; (cd "$APP/Contents/Resources/web" 2>/dev/null && find . -type f -maxdepth 2 -exec shasum {} \; 2>/dev/null | cut -c1-12,41- | head -n 30)
  [ -n "$TOOLS" ] && echo "source paths inside the program:" && strings - "$APP/Contents/MacOS/"* 2>/dev/null | grep -E '^/Users/[^ ]+\.(swift|m|mm|o|xcodeproj)' | sort -u | head -n 10 | short
else echo "app: not found"; fi

echo; echo "=== SOURCE CANDIDATES ==="
# Library, caches and node_modules are left out; folders macOS keeps closed are skipped without a word
find "$HOME" \( -path "$HOME/Library" -o -name node_modules -o -name .git -o -name .Trash -o -name "*.app" -o -name "*.photoslibrary" \) -prune -o -type f \( -name '*.swift' -o -name '*.m' -o -name 'app.js' -o -name '*.xcodeproj' -o -name 'main.py' \) -size -2000k -print 2>/dev/null |
while IFS= read -r f; do
  if grep -qE 'goRoom|followRoom|sendRect|Olympus Desk|name: *"desk"' "$f" 2>/dev/null; then
    d="$(dirname "$f")"; r=""; [ -n "$TOOLS" ] && r="$(git -C "$d" rev-parse --show-toplevel 2>/dev/null)"
    echo "$f | $(stat -f '%Sm' -t '%Y-%m-%d %H:%M' "$f" 2>/dev/null) | ${r:+git: $r, branch $(git -C "$d" rev-parse --abbrev-ref HEAD 2>/dev/null), $(git -C "$d" log -1 --format=%h 2>/dev/null)}" | short
  fi
done | head -n 40
echo; echo "projects named like it:"
mdfind "kMDItemFSName == '*Olympus*'c && (kMDItemFSName == '*.xcodeproj' || kMDItemFSName == '*.xcworkspace' || kMDItemContentType == 'public.folder')" 2>/dev/null | grep -v "/Library/" | head -n 20 | short
echo; echo "Mac: $(sw_vers -productVersion 2>/dev/null) $(uname -m), Apple tools: $(xcode-select -p 2>/dev/null || echo none)"
echo "=== END, copy everything above ==="
