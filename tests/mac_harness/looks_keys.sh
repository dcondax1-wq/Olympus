#!/bin/bash
# Lab only: lets Apple's own Settings window switch the icon style and writes down which settings and messages change; then tries the same without the window.
set -u
O="$PWD/lab_out"; mkdir -p "$O"; exec > >(tee "$O/log.txt") 2>&1
t() { printf '\n--- %s  %s\n' "$(date +%T)" "$*"; }
shot() { screencapture -x "/tmp/$1.png"; sips -s format jpeg -s formatOptions 78 "/tmp/$1.png" --out "$O/$1.jpg" >/dev/null; rm -f "/tmp/$1.png"; }
snap() { defaults read -g > "/tmp/g_$1.txt" 2>/dev/null; defaults read > "/tmp/all_$1.txt" 2>/dev/null; defaults -currentHost read > "/tmp/host_$1.txt" 2>/dev/null; }
cmpr() { diff "/tmp/all_$1.txt" "/tmp/all_$2.txt" | grep '^[<>]' | grep -vE 'Date|Stamp|stamp|Time|[0-9]{9}|NSWindow|bytes' | head -40; diff "/tmp/host_$1.txt" "/tmp/host_$2.txt" | grep '^[<>]' | head -10; }
sw_vers; clang -fobjc-arc -framework AppKit -o /tmp/tool tests/mac_harness/looks_tool.m
t words; (time python3 -I tests/mac_harness/looks_words.py > "$O/words.txt") 2>&1 | grep real; wc -l < "$O/words.txt"
shot 00; snap 0; /tmp/tool listen 280 > "$O/heard.txt" & 
t "Settings"; open "x-apple.systempreferences:com.apple.Appearance-Settings.extension"; sleep 14; shot 01_settings
cat > /tmp/ui.js <<'J'
const se = Application('System Events'), p = se.processes.byName('System Settings'); const out = [];
function walk(e, d) { let r = '', n = '', c = '', v = '', k = []; try { r = e.role() } catch (x) { return } try { n = e.title() || e.name() || '' } catch (x) {} try { c = e.description() || '' } catch (x) {} try { v = String(e.value() ?? '') } catch (x) {} out.push(' '.repeat(d) + [r, n, c, v.slice(0, 60)].join(' | ')); if (d > 16) return; try { k = e.uiElements() } catch (x) {} for (const q of k) walk(q, d + 1) }
function run() { try { walk(p.windows[0], 0) } catch (x) { out.push('ERR ' + x) } return out.join('\n') }
J
osascript -l JavaScript /tmp/ui.js > "$O/ui.txt" 2>&1; wc -l < "$O/ui.txt"; grep -iE 'dark|clear|tint|icon' "$O/ui.txt" | head -30
cat > /tmp/press.js <<'J'
const se = Application('System Events'), p = se.processes.byName('System Settings');
function run(a) { let left = Number(a[1]), done = 'not found'; function walk(e, d) { if (left < 0 || d > 17) return; let s = []; for (const f of ['title', 'name', 'description', 'help']) { try { s.push(e[f]()) } catch (x) {} } let r = ''; try { r = e.role() } catch (x) { return } if (s.includes(a[0]) && /Button|Radio|CheckBox|Image|Cell/.test(r)) { if (left-- === 0) { try { e.actions.byName('AXPress').perform(); done = 'pressed ' + r + ' ' + s.join('/') } catch (x) { try { e.click(); done = 'clicked ' + r } catch (y) { done = 'ERR ' + y } } left = -1; return } } let k = []; try { k = e.uiElements() } catch (x) {} for (const q of k) { walk(q, d + 1); if (left < 0) return } } walk(p.windows[0], 0); return done }
J
n=0; for w in "Dark 0" "Dark 1" "Clear 0" "Tinted 0"; do n=$((n + 1)); t "press $w"; snap a; set -- $w; osascript -l JavaScript /tmp/press.js "$1" "$2" 2>&1 | head -3; sleep 6; snap b; cmpr a b; shot "1${n}_$1_$2"; done
t "icon keys after the window"; defaults read -g | grep -iE 'icon|interface|accent|highlight|tint'; /tmp/tool now
t "only written: TintedDark violet"; defaults write -g AppleIconAppearanceTheme -string TintedDark; defaults write -g AppleIconAppearanceTintColor -string Other; defaults write -g AppleIconAppearanceCustomTintColor -string "0.635294 0.392157 1.000000 1.000000"; sleep 5; shot 20_written; killall Dock; sleep 7; shot 21_dock_restart
H="$(sed -n 's/^heard \([^ ]*\).*/\1/p' "$O/heard.txt" | sort -u | grep -iE 'icon|appear|theme|color|aqua|tint|dock' | tr '\n' ' ')"; echo "posting: $H"
defaults write -g AppleIconAppearanceTheme -string ClearDark; /tmp/tool post $H; sleep 5; shot 22_clear_after_posting; killall Dock; sleep 7; shot 23_clear_dock_restart
defaults write -g AppleIconAppearanceTheme -string TintedDark; defaults write -g AppleIconAppearanceCustomTintColor -string "1.000000 0.200000 0.200000 1.000000"; killall Dock iconservicesagent iconservicesd 2>/dev/null; sleep 9; shot 24_red_with_icon_service; killall Finder SystemUIServer ControlCenter; sleep 8; shot 25_more_restarts
t end
