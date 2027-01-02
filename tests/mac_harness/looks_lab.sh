#!/bin/bash
# "Olympus Looks" on a real Mac: the icon style keys, then build, install the owner's way (the real line, over the network), every look, the menu, a covered desktop, going back.
set -u
O="$PWD/lab_out"; R="$PWD"; mkdir -p "$O"; exec > >(tee "$O/log.txt") 2>&1; M="$(sw_vers -productVersion | cut -d. -f1)"; ID=io.github.dcondax1-wq.olympus-looks; APP="$HOME/Applications/Olympus Looks.app"; RUN="$APP/Contents/MacOS/Olympus Looks"; KEEP="$HOME/Library/Application Support/Olympus Looks"
t() { printf '\n--- %s  %s\n' "$(date +%T)" "$*"; }
shot() { screencapture -x "/tmp/$1.png" "/tmp/$1_2.png"; for f in "$1" "$1_2"; do [ -f "/tmp/$f.png" ] && sips -s format jpeg -s formatOptions 80 "/tmp/$f.png" --out "$O/$f.jpg" >/dev/null; rm -f "/tmp/$f.png"; done; }
keep() { (rm -rf /tmp/k; mkdir -p /tmp/k && cp -r "$O/." /tmp/k/ && cd /tmp/k && git init -q && git checkout -q -b lab && git add -A && git -c user.name=lab -c user.email=noreply@github.com commit -q -m "lab, so far" && git push -q -f "$PUSH" "lab:$LAB") >/dev/null 2>&1; }
prefs() { for k in AppleInterfaceStyle AppleInterfaceStyleSwitchesAutomatically AppleAccentColor AppleHighlightColor AppleAquaColorVariant AppleIconAppearanceTheme AppleIconAppearanceTintColor AppleIconAppearanceCustomTintColor; do echo "$k = $(defaults read -g $k 2>/dev/null || echo none)"; done; for k in tilesize largesize magnification show-recents; do echo "dock $k = $(defaults read com.apple.dock $k 2>/dev/null || echo none)"; done; }
state() { rm -f "$KEEP/state.txt"; "$RUN" --do state; sleep 1; cat "$KEEP/state.txt" 2>/dev/null; echo; }
sw_vers; sysctl -n hw.ncpu hw.memsize
clang -fobjc-arc -framework AppKit -o /tmp/tool tests/mac_harness/looks_tool.m && /tmp/tool modes
t "a MacBook screen"; /tmp/tool virtual 1512 982 3000 main > /tmp/virtual.txt 2>&1 & sleep 7; cat /tmp/virtual.txt; /tmp/tool now

t "build"; bash scripts/looks/mac/build.sh /tmp/b > "$O/build.txt" 2>&1; echo "build said $?"; grep -E 'error' "$O/build.txt" | sort -u | head -40; ls -la /tmp/b; keep
if [ "$M" -ge 26 ] && [ ! -f scripts/looks/mac/app.sha256 ]; then
  t "icon style: what works"; shot a0_before
  /tmp/tool post x; defaults write -g AppleInterfaceStyle Dark; /tmp/tool post AppleInterfaceThemeChangedNotification; sleep 3
  put() { defaults write -g AppleIconAppearanceTheme -string "$1"; if [ -n "${2:-}" ]; then defaults write -g AppleIconAppearanceTintColor -string Other; defaults write -g AppleIconAppearanceCustomTintColor -string "$2"; else defaults delete -g AppleIconAppearanceTintColor 2>/dev/null; defaults delete -g AppleIconAppearanceCustomTintColor 2>/dev/null; fi; }
  V="0.635294 0.392157 1.000000 1.000000"; put TintedDark "$V"; sleep 4; shot a1_violet_written_only
  /tmp/tool post AppleIconAppearanceThemeChangedNotification AppleInterfaceThemeChangedNotification AppleColorPreferencesChangedNotification; sleep 4; shot a2_violet_after_notes
  killall Dock; sleep 6; shot a3_violet_after_dock_restart; keep
  put ClearDark; killall Dock; sleep 5; shot a4_clear_after_dock_restart; put RegularDark; killall Dock; sleep 5; shot a5_dark_after_dock_restart
  touch ~/Desktop/"a note.txt"; mkdir -p ~/Desktop/"a folder"; put TintedDark "$V"; killall Dock Finder; sleep 7; shot a6_violet_dock_and_finder; rmdir ~/Desktop/"a folder"; rm -f ~/Desktop/"a note.txt"
  t "words in the system"; (time python3 -I tests/mac_harness/looks_words.py > "$O/words.txt") 2>&1 | grep real; wc -l "$O/words.txt"
  for k in AppleInterfaceStyle AppleIconAppearanceTheme AppleIconAppearanceTintColor AppleIconAppearanceCustomTintColor; do defaults delete -g $k 2>/dev/null; done; killall Dock; sleep 3; keep
fi
[ -f /tmp/b/olympus-looks-mac.zip ] || { t "no program, nothing more to test"; exit 0; }

t "its own rules"; "/tmp/b/Olympus Looks.app/Contents/MacOS/Olympus Looks" --check
t "the files on the network, as for the owner"
git clone -q --depth 1 --branch lab-looks-mac-files "https://github.com/dcondax1-wq/Olympus" /tmp/f; if [ -f scripts/looks/mac/app.sha256 ]; then curl -fsSL -o /tmp/f/olympus-looks-mac.zip "https://raw.githubusercontent.com/dcondax1-wq/Olympus/lab-looks-mac-app/olympus-looks-mac.zip"; cp scripts/looks/mac/app.sha256 /tmp/f/; else cp /tmp/b/olympus-looks-mac.zip /tmp/b/app.sha256 /tmp/f/; fi
(cd /tmp/f && git checkout -q --orphan one && git add -A && git -c user.name=lab -c user.email=noreply@github.com commit -q -m "files for one test" && git push -q -f "$PUSH" "one:$LAB-files" && git rev-parse HEAD) > /tmp/fsha; ls -la /tmp/f; sleep 4
export OLY_LOOKS="https://raw.githubusercontent.com/dcondax1-wq/Olympus/$(tail -n 1 /tmp/fsha)/"; export OLY_SUM="${OLY_LOOKS}app.sha256"
P="$(ls /System/Library/Desktop\ Pictures/*.heic 2>/dev/null | head -n 1)"; /tmp/tool wall "$P"; defaults write com.apple.dock tilesize -int 41; killall Dock; sleep 5
t "before"; prefs | tee /tmp/before.txt; /tmp/tool now | tee /tmp/before_wall.txt; shot b0_before
t "the owner's line"; time bash -c "$(cat scripts/looks/mac/go.sh)"; echo "the line said $?"; xattr -lr "$APP" | head -3; spctl -a -vv "$APP" 2>&1 | head -3; sleep 6; shot b1_horizon_installed; state; prefs; keep
for l in blackout reactor summit neon horizon; do t "look $l"; a=$(perl -MTime::HiRes=time -e 'print time'); "$RUN" --do "look:$l"; n=0; until defaults read $ID applied 2>/dev/null | grep -q "^$l"; do sleep 0.1; n=$((n + 1)); [ $n -gt 150 ] && break; done; perl -MTime::HiRes=time -e "printf \"took %.1f s\n\", time-$a"; sleep 7; shot "c_$l"; state; done; keep
t "memory and processor, film running"; PID="$(cat "$KEEP/lock")"; footprint -p "$PID" 2>/dev/null | grep -iE 'footprint|phys' | head -4; top -l 4 -s 5 -pid "$PID" -stats pid,cpu,mem,threads | grep "^$PID"; ps -o rss=,vsz=,time= -p "$PID"
t "menu"; "$RUN" --do menu & sleep 3; shot d_menu; sleep 6
t "a maximized window"; /tmp/tool cover 14 & sleep 9; shot e_covered; state; top -l 3 -s 3 -pid "$PID" -stats pid,cpu,mem | grep "^$PID"; sleep 7; state
t "locked and unlocked (the system's own message)"; /tmp/tool post com.apple.screenIsLocked; sleep 1; state; /tmp/tool post com.apple.screenIsUnlocked; sleep 1; state
t "Dock restart"; killall Dock; sleep 5; shot f_dock_restart; state
t "killed: starts again"; kill -9 "$PID"; sleep 14; echo "was $PID, now $(cat "$KEEP/lock")"; state
t "the same line again"; md5 -q "$KEEP/before.plist"; bash -c "$(cat scripts/looks/mac/go.sh)" | tail -n 12; md5 -q "$KEEP/before.plist"; pgrep -fl "Olympus Looks"; sleep 4; shot g_twice; keep
t "no internet at start, screen gone and back"; kill "$(pgrep -f 'tool virtual')"; sleep 5; shot h_small_screen; state
t "back"; bash -c "$(cat scripts/looks/mac/go.sh)" olympus back; echo "back said $?"; sleep 6; prefs > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt && echo "ALL SETTINGS AS BEFORE"; /tmp/tool now; cat /tmp/before_wall.txt; shot i_back
ls -d "$KEEP" "$APP" ~/Library/LaunchAgents/$ID.plist ~/Library/Preferences/$ID.plist 2>&1; pgrep -fl "Olympus Looks"; launchctl print "gui/$(id -u)/$ID" 2>&1 | head -2
t "with the mark a browser sets (to see that the check is on here)"; cp -R "/tmp/b/Olympus Looks.app" /tmp/"Marked Looks.app"; xattr -w com.apple.quarantine "0081;00000000;Safari;" /tmp/"Marked Looks.app"; open /tmp/"Marked Looks.app"; echo "open said $?"; sleep 6; shot j_marked; pgrep -fl "Marked Looks"
ls ~/Library/Logs/DiagnosticReports 2>/dev/null | grep -i looks; t "end"
true
