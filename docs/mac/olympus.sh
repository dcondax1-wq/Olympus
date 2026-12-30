#!/bin/bash
# Olympus on this Mac (docs/os/MAC.md). One pasted line starts it; the same line with "remove" at the end takes the program away and keeps your records.
# It puts everything in ~/.olympus: Python (its own copy), the Olympus core, the small helper app for claps and screen. It starts at login and again if it stops.
# It asks for no password, buys nothing, sends nothing. Safe to run again: that is also how it is updated. Written for the Mac's own bash 3.2.
set -u
REF="${OLY_REF:-pc}"; RAW="${OLY_RAW:-https://raw.githubusercontent.com}/dcondax1-wq/Olympus/$REF"
HOME_O="$HOME/.olympus"; BIN="$HOME_O/bin"; PY="$HOME_O/py/bin/python"; URL="http://127.0.0.1:4870"; UV_V="0.11.32"
LABEL="io.github.dcondax1-wq.olympus"; PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"; ME="gui/$(id -u)"
export UV_PYTHON_INSTALL_DIR="$HOME_O/python" UV_CACHE_DIR="$HOME_O/uv-cache"

say()  { printf '\n%s\n' "$*"; }
ok()   { printf '   done: %s\n' "$*"; }
stop() { printf '\nSTOPPED: %s\nNothing was deleted. Send Claude a photo of this window.\n' "$*"; exit 1; }
get()  { curl -fL --retry 3 --connect-timeout 20 -sS -o "$2" "$1"; }
up()   { curl -fs --noproxy '*' -m 3 -o /dev/null "$URL/api/status"; }
gone() { launchctl bootout "$ME/$LABEL" >/dev/null 2>&1; n=0; while launchctl print "$ME/$LABEL" >/dev/null 2>&1 && [ $n -lt 20 ]; do sleep 1; n=$((n + 1)); done; }

[ "$(uname -s)" = "Darwin" ] || stop "this is for a Mac."
if [ "${1:-}" = "remove" ]; then
  gone; rm -f "$PLIST" "$BIN/olympus"; rm -rf "$HOME_O/app" "$HOME_O/app.old" "$HOME_O/app.new" "$HOME_O/py" "$HOME_O/python" "$HOME_O/uv-cache" "$HOME_O/Olympus Helper.app" "$HOME_O/helper.new" "$HOME_O/site" "$HOME_O/screen"
  say "Olympus is gone from this Mac. Your records stay in $HOME_O/core.db. To delete those too, move the folder $HOME_O to the Trash."; exit 0
fi

TMP="$(mktemp -d "${TMPDIR:-/tmp}/olympus.XXXXXX")" || stop "no room for temporary files."
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$BIN" "$HOME/Library/LaunchAgents" && chmod 700 "$HOME_O" || stop "the folder $HOME_O could not be made."
say "Olympus on this Mac. About 2 minutes."

say "1 of 4  Python"
UV="$(command -v uv)"; for u in "$HOME/.local/bin/uv" "$BIN/uv"; do [ -z "$UV" ] && [ -x "$u" ] && UV="$u"; done
if [ -z "$UV" ]; then
  get "https://astral.sh/uv/$UV_V/install.sh" "$TMP/uv.sh" && UV_INSTALL_DIR="$BIN" UV_NO_MODIFY_PATH=1 sh "$TMP/uv.sh" >/dev/null 2>&1; UV="$BIN/uv"
  [ -x "$UV" ] || stop "the Python helper (uv) did not install. Is the Mac online?"
fi
if ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
  "$UV" python install -q --no-bin 3.13 && "$UV" venv -q --clear --managed-python --python 3.13 "$HOME_O/py" || stop "Python did not install."
fi
ok "$("$PY" --version)"

say "2 of 4  Olympus"
get "$RAW/core/mac/fetch.py" "$TMP/fetch.py" || stop "Olympus did not download. Is the Mac online?"
got="$("$PY" "$TMP/fetch.py" "$HOME_O" "$REF" 2>&1)" || stop "$got"
ok "$got"
cat > "$BIN/olympus" <<S
#!/bin/bash
cd "$HOME_O/app" && exec "$PY" -m core "\$@"
S
chmod 755 "$BIN/olympus"

say "3 of 4  Starts by itself"
gone
"$PY" - "$PLIST" "$LABEL" "$PY" "$HOME_O" <<'P' || stop "the login item could not be saved."
import plistlib, sys
f, label, py, home = sys.argv[1:]
plistlib.dump({"Label": label, "ProgramArguments": [py, "-m", "core"], "WorkingDirectory": home + "/app", "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 10, "ProcessType": "Interactive", "LimitLoadToSessionType": "Aqua", "AssociatedBundleIdentifiers": ["io.github.dcondax1-wq.olympus-helper"],
    "StandardOutPath": home + "/core.log", "StandardErrorPath": home + "/core.log", "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:" + home + "/bin", "PYTHONUNBUFFERED": "1", "OLYMPUS_SITE": home + "/none"}}, open(f, "wb"))
P
up && stop "something else already answers at $URL. Close the window where Olympus runs, then run the same line again."
n=0; until launchctl bootstrap "$ME" "$PLIST" 2>"$TMP/why"; do n=$((n + 1)); [ $n -ge 5 ] && stop "macOS did not take the login item: $(cat "$TMP/why")"; sleep 2; done
n=0; until up; do n=$((n + 1)); [ $n -ge 40 ] && stop "Olympus did not start. Its last words: $(tail -n 3 "$HOME_O/core.log" 2>/dev/null)"; sleep 1; done
ok "on now, at every login, and again after a stop"
FINE=1; (cd "$HOME_O/app" && "$PY" -m core.mac.check) || FINE=

say "4 of 4  The small helper app (claps, one look at the screen)"
if xcode-select -p >/dev/null 2>&1; then
  if why="$(cd "$HOME_O/app" && "$PY" -c 'from core.mac import ears; ears.build()' 2>&1)"; then ok "built on this Mac"; else echo "   not built, everything else works: $(printf '%s' "$why" | tail -n 1)"; fi
else echo "   later: it needs Apple's free tools. Type   xcode-select --install   and then run this same line again. Everything else works."; fi

open "$URL"
say "OLYMPUS IS ON: $URL
Two claps: tell JARVIS   listen for two claps   and say Yes. macOS asks for the microphone once.
From Terminal: ~/.olympus/bin/olympus status
Take it away: the same line, with   olympus remove   after its last quote."
[ -n "$FINE" ] || stop "Olympus is on, but not all of it works: see DOES NOT WORK above."
