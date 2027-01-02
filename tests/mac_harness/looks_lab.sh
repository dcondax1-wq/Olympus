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
t "build"; bash scripts/looks/mac/build.sh /tmp/b > "$O/build.txt" 2>&1; echo "build said $?"; grep -E 'error' "$O/build.txt" | sort -u | head -40; ls -la /tmp/b; keep
defaults write com.apple.universalaccess reduceTransparency -bool false; /tmp/tool clear; /tmp/tool post AXInterfaceReduceTransparencyStatusDidChange; killall Dock SystemUIServer ControlCenter; sleep 7; /tmp/tool clear | head -1           # the lab machines have "reduce transparency" on, a normal Mac does not
[ -f /tmp/b/olympus-looks-mac.zip ] || { t "no program, nothing more to test"; exit 0; }

t "a MacBook screen"; /tmp/tool virtual 1512 982 3000 alone > /tmp/virtual.txt 2>&1 & sleep 7; cat /tmp/virtual.txt; /tmp/tool now

t "its own rules"; "/tmp/b/Olympus Looks.app/Contents/MacOS/Olympus Looks" --check
t "the files on the network, as for the owner"
git clone -q --depth 1 --branch lab-looks-mac-files "https://github.com/dcondax1-wq/Olympus" /tmp/f; if [ -f scripts/looks/mac/app.sha256 ]; then curl -fsSL -o /tmp/f/olympus-looks-mac.zip "https://raw.githubusercontent.com/dcondax1-wq/Olympus/lab-looks-mac-app/olympus-looks-mac.zip"; cp scripts/looks/mac/app.sha256 /tmp/f/; else cp /tmp/b/olympus-looks-mac.zip /tmp/b/app.sha256 /tmp/f/; fi
(cd /tmp/f && git checkout -q --orphan one && git add -A && git -c user.name=lab -c user.email=noreply@github.com commit -q -m "files for one test" && git push -q -f "$PUSH" "one:$LAB-files" && git rev-parse HEAD) > /tmp/fsha; ls -la /tmp/f; sleep 4
export OLY_LOOKS="https://raw.githubusercontent.com/dcondax1-wq/Olympus/$(tail -n 1 /tmp/fsha)/"; export OLY_SUM="${OLY_LOOKS}app.sha256"
P="$(find /System/Library/Desktop\ Pictures /System/Library/CoreServices -maxdepth 3 \( -name '*.heic' -o -name '*.jpg' \) 2>/dev/null | grep -v Solid | head -n 1)"; echo "wallpaper for the test: $P"; /tmp/tool wall "$P"; defaults write com.apple.dock tilesize -int 41; defaults write -g AppleAccentColor -int 3; [ "$M" -ge 26 ] && defaults write -g AppleIconAppearanceTheme ClearLight; more() { for a in "Google Chrome" "Firefox" "Visual Studio Code" "Microsoft Edge"; do [ -d "/Applications/$a.app" ] && { echo "in the Dock too: $a"; defaults write com.apple.dock persistent-apps -array-add "<dict><key>tile-data</key><dict><key>file-data</key><dict><key>_CFURLString</key><string>/Applications/$a.app</string><key>_CFURLStringType</key><integer>0</integer></dict></dict></dict>"; }; done; killall Dock; sleep 6; }
[ "$M" -lt 26 ] && more
[ "$M" -lt 26 ] && sudo chown -R "$(id -un)" "/Applications/Google Chrome.app" "/Applications/Firefox.app"          # dragged in by the owner they would be his
killall Dock; sleep 11
t "before"; prefs | tee /tmp/before.txt; /tmp/tool now | tee /tmp/before_wall.txt; shot b0_before
t "the owner's line"; time bash -c "$(cat scripts/looks/mac/go.sh)"; echo "the line said $?"; xattr -lr "$APP" | head -3; spctl -a -vv "$APP" 2>&1 | head -3; sleep 6; shot b1_installed; state; prefs; ls -la "$KEEP/files" | awk '{print $5, $9}'; keep
mem() { PID="$(cat "$KEEP/lock")"; footprint -p "$PID" 2>/dev/null | grep -vE '^ *0 B +[0-9. KMB]+ +0 B +[0-9]+ .*nofoot' | head -${1:-4}; top -l 4 -s 5 -pid "$PID" -stats pid,cpu,mem,threads | grep "^$PID"; }
D0="$(pgrep -x Dock)"
ser() { "$RUN" --do "look:$2"; SECONDS=0; for x in 1 3 6 10 15 22; do while [ $SECONDS -lt $x ]; do sleep 0.1; done; screencapture -x -R0,884,1512,98 /tmp/s.png; sips -s format jpeg -s formatOptions 70 -Z 1512 /tmp/s.png --out "$O/s$1_$2_$x.jpg" >/dev/null; done; }
if [ "$M" -ge 26 ]; then t "how fast the Dock takes a look: Apple's apps only, then with other apps"; ser a horizon; ser b neon; ser c horizon; more; ser d reactor; ser e neon; ser f horizon; ser g reactor; ser h blackout; keep; fi
for l in horizon reactor summit neon blackout; do t "look $l"; a=$(perl -MTime::HiRes=time -e 'print time'); "$RUN" --do "look:$l"; n=0; until defaults read $ID applied 2>/dev/null | grep -q "^$l"; do sleep 0.1; n=$((n + 1)); [ $n -gt 150 ] && break; done; perl -MTime::HiRes=time -e "printf \"took %.1f s\n\", time-$a"; sleep 7; shot "c_$l"; state; done; keep
echo "Dock restarted by the looks: $D0 -> $(pgrep -x Dock)"
t "memory and processor, one screen, film running"; mem 22; vmmap "$PID" 2>/dev/null | grep -E "^(MALLOC_LARGE|IOSurface|CG raster)" | sed -E "s/ +/ /g" | cut -c1-110 | head -60
t "two files on the desktop"; touch ~/Desktop/"Lab notes.txt" ~/Desktop/"Lab list.txt"; sleep 5; shot c_blackout_with_files; rm -f ~/Desktop/"Lab notes.txt" ~/Desktop/"Lab list.txt"
t "two screens"; kill -USR1 "$(pgrep -f 'tool virtual')"; sleep 8; cat /tmp/virtual.txt; shot c_two; state; mem 3; "$RUN" --do look:summit; sleep 7; shot c_two_summit; state; "$RUN" --do look:blackout; sleep 5; keep
t "menu"; "$RUN" --do menu & sleep 3; shot d_menu; sleep 6
t "a maximized window"; /tmp/tool cover 14 & sleep 9; shot e_covered; state; top -l 3 -s 3 -pid "$PID" -stats pid,cpu,mem | grep "^$PID"; sleep 7; state
t "locked and unlocked (the system's own message)"; /tmp/tool post com.apple.screenIsLocked; sleep 1; state; /tmp/tool post com.apple.screenIsUnlocked; sleep 1; state
t "Dock restart"; killall Dock; sleep 5; shot f_dock_restart; state
t "killed: starts again"; kill -9 "$PID"; sleep 14; echo "was $PID, now $(cat "$KEEP/lock")"; state
t "the same line again"; md5 -q "$KEEP/before.plist"; bash -c "$(cat scripts/looks/mac/go.sh)" | tail -n 12; md5 -q "$KEEP/before.plist"; pgrep -fl "Olympus Looks"; sleep 4; shot g_twice; keep
t "no internet at start, screen gone and back"; kill "$(pgrep -f 'tool virtual')"; sleep 5; shot h_small_screen; state
t "back"; bash -c "$(cat scripts/looks/mac/go.sh)" olympus back; echo "back said $?"; sleep 6; prefs > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt && echo "ALL SETTINGS AS BEFORE"; /tmp/tool now; cat /tmp/before_wall.txt; shot i_back; killall Dock; sleep 5; shot i_back_dock_restarted
PL=~/Library/Preferences/$ID.plist; [ -f "$PL" ] && { stat -f '%Sm %z' "$PL"; plutil -p "$PL"; }
ls -d "$KEEP" "$APP" ~/Library/LaunchAgents/$ID.plist ~/Library/Preferences/$ID.plist 2>&1; pgrep -fl "Olympus Looks"; launchctl print "gui/$(id -u)/$ID" 2>&1 | head -2
t "installed again, then back with the click in the menu"; bash -c "$(cat scripts/looks/mac/go.sh)" | tail -n 4; sleep 4; "$RUN" --do back; sleep 9; prefs > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt && echo "ALL SETTINGS AS BEFORE"; /tmp/tool now; shot i_back_click; sleep 10; ls -d "$KEEP" "$APP" ~/Library/LaunchAgents/$ID.plist ~/Library/Preferences/$ID.plist 2>&1; pgrep -fl "Olympus Looks"
t "with the mark a browser sets (to see that the check is on here)"; cp -R "/tmp/b/Olympus Looks.app" /tmp/"Marked Looks.app"; xattr -w com.apple.quarantine "0081;00000000;Safari;" /tmp/"Marked Looks.app"; (open /tmp/"Marked Looks.app" &) ; sleep 9; shot j_marked; pgrep -fl "Marked Looks"
ls ~/Library/Logs/DiagnosticReports 2>/dev/null | grep -i looks; t "end"
true
