#!/bin/bash
# Olympus Looks for the Mac: five moving desktops with a clock, and every app's logo in the look's color. One pasted line starts it; the same line again updates it;
# the same line with "back" at the end puts the old desktop back completely. No password, no cost, sends nothing. Written for the Mac's own bash 3.2.
set -u
# where the program and the films come from: ONE setting; OLY_LOOKS (a web address or a local folder) goes before it
FILES="${OLY_LOOKS:-https://raw.githubusercontent.com/dcondax1-wq/Olympus/looks-files/}"
SUM="${OLY_SUM:-https://raw.githubusercontent.com/dcondax1-wq/Olympus/${OLY_REF:-pc}/scripts/looks/mac/app.sha256}"
ZIP="olympus-looks-mac.zip"; APP="$HOME/Applications/Olympus Looks.app"; RUN="$APP/Contents/MacOS/Olympus Looks"; ID="io.github.dcondax1-wq.olympus-looks"; KEEP="$HOME/Library/Application Support/Olympus Looks"

say()  { printf '\n%s\n' "$*"; }
ok()   { printf '   done: %s\n' "$*"; }
stop() { printf '\nSTOPPED: %s\nNothing of yours was deleted. Send Claude a photo of this window.\n' "$*"; exit 1; }
get()  { case "$1" in http*) curl -fL --retry 3 --connect-timeout 20 -sS -o "$2" "$1" ;; *) cp "$1" "$2" ;; esac; }
fresh() {                                       # the program itself: fetched, checked, put in your own Applications folder
  get "$SUM" "$TMP/sum" || stop "the check number did not download. Is the Mac online?"
  get "${FILES%/}/$ZIP" "$TMP/$ZIP" || stop "the program did not download. Is the Mac online?"
  want="$(cut -c1-64 "$TMP/sum" | head -n 1)"; have="$(shasum -a 256 "$TMP/$ZIP" | cut -c1-64)"
  [ -n "$want" ] && [ "$want" = "$have" ] || stop "the program is not the one that was checked, so it was not opened."
  mkdir -p "$TMP/new" "$HOME/Applications" && ditto -x -k "$TMP/$ZIP" "$TMP/new" && codesign --verify --strict "$TMP/new/Olympus Looks.app" || stop "the program could not be unpacked."
  launchctl bootout "gui/$(id -u)/$ID" >/dev/null 2>&1
  rm -rf "$HOME/Applications/Olympus Looks.app"; mv "$TMP/new/Olympus Looks.app" "$APP" || stop "the program could not be put in $HOME/Applications."
}

[ "$(uname -s)" = "Darwin" ] || stop "this is for a Mac."
V="$(sw_vers -productVersion)"; M="${V%%.*}"
[ "$M" -ge 14 ] || stop "this Mac has macOS $V. It needs macOS 14 or newer: Apple menu, System Settings, General, Software Update."
TMP="$(mktemp -d "${TMPDIR:-/tmp}/looks.XXXXXX")" || stop "no room for temporary files."
trap 'rm -rf "$TMP"' EXIT

if [ "${1:-}" = "back" ]; then
  if [ ! -x "$RUN" ] && [ ! -d "$KEEP" ]; then say "Olympus Looks is not on this Mac. Nothing to put back."; exit 0; fi
  [ -x "$RUN" ] || fresh
  "$RUN" --back; rm -f "$HOME/Library/Preferences/$ID.plist"; [ ! -e "$KEEP" ] && [ ! -e "$APP" ] || stop "not everything went back."
  say "Your old desktop is back: wallpaper, logos, Dock and colors. Olympus Looks is gone from this Mac."; exit 0
fi

say "Olympus Looks on this Mac. About 1 minute."
say "1 of 3  The program"
fresh; ok "$APP"
say "2 of 3  The five looks"
"$RUN" --bring || stop "the pictures did not download. Is the Mac online?"
echo "   The films of the other looks arrive by themselves in the next minutes."
say "3 of 3  Switching it on"
if [ "$M" -lt 26 ]; then
  echo "   This Mac has macOS $V. Apple's own logo style came with macOS 26, so here your other apps get new logos and Apple's own apps keep theirs."
  echo "   If the Mac asks whether Olympus Looks may change apps on this Mac: that is for those logos. Click Allow. If you say no, only the logos stay as they are."
fi
"$RUN" --install || stop "macOS did not take the sign-in start."
n=0; until [ -n "$(defaults read "$ID" applied 2>/dev/null)" ]; do n=$((n + 1)); [ $n -ge 40 ] && stop "Olympus Looks did not start."; sleep 1; done
ok "on now, and at every sign-in"
say "IT IS ON. The small peak in the menu bar at the top right changes the look.
Your Mac may say that Olympus Looks can run in the background: that is this. Nothing to do.
Your old desktop comes back with one click there: Put my old desktop back. This line does the same:
bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/looks/mac/go.sh)\" olympus back"
