#!/bin/bash
# First look at a real Mac: which keys and which restart or notification switch Apple's icon style, and does a small ad-hoc signed app fetched with curl start.
set -u
O="$PWD/lab_out"; mkdir -p "$O"; exec > >(tee "$O/log.txt") 2>&1
shot() { screencapture -x "/tmp/$1.png" && sips -s format jpeg -s formatOptions 82 "/tmp/$1.png" --out "$O/$1.jpg" >/dev/null; rm -f "/tmp/$1.png"; }
sw_vers; uname -m; sysctl -n hw.ncpu hw.memsize; system_profiler SPDisplaysDataType | sed -n 1,30p
shot 00_start
echo "--- keys now"; defaults read -g | grep -iE 'icon|accent|highlight|interface|tint' ; defaults read com.apple.dock | grep -vE 'guid|book|_CFURL' | head -60
echo "--- words in the system"
time { for f in /System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld/dyld_shared_cache_arm64e*; do case "$f" in *.map|*.symbols|*.atlas) continue;; esac; LC_ALL=C grep -aoE '[A-Za-z_.]{0,40}(IconAppearance|IconTheme|IconTint|FolderTint|FolderColor)[A-Za-z_.:]{0,60}' "$f"; done | sort | uniq -c | sort -rn > "$O/words.txt"; }
wc -l "$O/words.txt"
for d in /System/Library/ExtensionKit/Extensions/Appearance*.appex /System/Library/CoreServices/Dock.app /System/Library/CoreServices/Finder.app; do b="$d/Contents/MacOS/$(basename "$d" | sed 's/\..*//')"; echo "## $b"; LC_ALL=C grep -aoE '[A-Za-z_.]{0,40}(IconAppearance|IconTheme|IconTint|AppleIcon)[A-Za-z_.:]{0,60}|(Regular|Clear|Tinted)(Light|Dark|Automatic)' "$b" | sort | uniq -c; done > "$O/words_apps.txt"
cat > /tmp/post.swift <<'P'
import Foundation
for n in CommandLine.arguments.dropFirst() { DistributedNotificationCenter.default().postNotificationName(.init(n), object: nil, userInfo: nil, deliverImmediately: true) }
RunLoop.current.run(until: Date() + 0.3)
P
swiftc -O -o /tmp/post /tmp/post.swift && echo post built
NOTES="$(grep -oE '[A-Za-z_.]*(IconAppearance|IconTheme|IconTint)[A-Za-z_.]*(Notification|[Cc]hanged)[A-Za-z]*' "$O/words.txt" | sort -u | tr '\n' ' ') AppleInterfaceThemeChangedNotification AppleColorPreferencesChangedNotification"; echo "NOTES: $NOTES"
M="$(sw_vers -productVersion | cut -d. -f1)"
if [ "$M" -ge 26 ]; then
  defaults write -g AppleInterfaceStyle -string Dark; /tmp/post AppleInterfaceThemeChangedNotification; sleep 4; shot 01_dark_written
  set_() { defaults write -g AppleIconAppearanceTheme -string "$1"; if [ -n "${2:-}" ]; then defaults write -g AppleIconAppearanceTintColor -string Other; defaults write -g AppleIconAppearanceCustomTintColor -string "$2"; else defaults delete -g AppleIconAppearanceTintColor 2>/dev/null; defaults delete -g AppleIconAppearanceCustomTintColor 2>/dev/null; fi; }
  set_ TintedDark "0.635294 0.392157 1.000000 1.000000"; sleep 4; shot 02_tint_violet_only_written
  # shellcheck disable=SC2086
  /tmp/post $NOTES; sleep 4; shot 03_tint_violet_after_notes
  killall Dock; sleep 6; shot 04_tint_violet_after_dock
  set_ ClearDark; /tmp/post $NOTES; sleep 4; shot 05_clear_after_notes; killall Dock; sleep 6; shot 06_clear_after_dock
  set_ RegularDark; /tmp/post $NOTES; sleep 4; shot 07_dark_after_notes; killall Dock; sleep 6; shot 08_dark_after_dock
  set_ TintedDark "0.262745 0.666667 1.000000 1.000000"; killall Dock; sleep 6; shot 09_tint_blue_after_dock
  set_ TintedDark "0.800000 0.800000 0.840000 1.000000"; killall Dock; sleep 6; shot 10_tint_silver_after_dock
  killall Finder; sleep 5; open ~; open -a "System Settings"; sleep 9; shot 11_settings_open
  defaults read -g | grep -iE 'icon|accent|highlight|interface|tint'
fi
echo "--- small app"
mkdir -p "/tmp/b/Tiny Try.app/Contents/MacOS"; cat > /tmp/b/t.swift <<'P'
import AppKit
let a = NSApplication.shared; a.setActivationPolicy(.accessory)
let w = NSWindow(contentRect: NSRect(x: 200, y: 400, width: 420, height: 120), styleMask: [.titled], backing: .buffered, defer: false); w.title = "The small app runs"; w.makeKeyAndOrderFront(nil); w.level = .floating
try? "ran".write(toFile: "/tmp/tiny_ran", atomically: true, encoding: .utf8)
a.run()
P
for k in arm64 x86_64; do swiftc -O -target $k-apple-macos14.0 -o /tmp/b/$k /tmp/b/t.swift; done; lipo -create /tmp/b/arm64 /tmp/b/x86_64 -output "/tmp/b/Tiny Try.app/Contents/MacOS/Tiny"
cat > "/tmp/b/Tiny Try.app/Contents/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>CFBundleExecutable</key><string>Tiny</string><key>CFBundleIdentifier</key><string>io.github.dcondax1-wq.tiny</string><key>CFBundleName</key><string>Tiny Try</string><key>CFBundlePackageType</key><string>APPL</string><key>LSUIElement</key><true/><key>LSMinimumSystemVersion</key><string>14.0</string></dict></plist>
P
codesign -s - --force --deep "/tmp/b/Tiny Try.app" && codesign -dv "/tmp/b/Tiny Try.app" 2>&1 | head; (cd /tmp/b && ditto -c -k --keepParent "Tiny Try.app" tiny.zip)
spctl --status; mkdir -p /tmp/z && cp /tmp/b/tiny.zip /tmp/z/ && (cd /tmp/z && git init -q && git checkout -q -b z && git add -A && git -c user.name=lab -c user.email=noreply@github.com commit -q -m zip && git push -q -f "$PUSH" "z:$LAB-zip" && git rev-parse HEAD > /tmp/zsha)
sleep 5; mkdir -p /tmp/got ~/Applications; curl -fsSL -o /tmp/got/tiny.zip "https://raw.githubusercontent.com/dcondax1-wq/Olympus/$(cat /tmp/zsha)/tiny.zip"; xattr -l /tmp/got/tiny.zip; cmp /tmp/got/tiny.zip /tmp/b/tiny.zip && echo "same zip"
ditto -x -k /tmp/got/tiny.zip ~/Applications/; xattr -lr ~/Applications/"Tiny Try.app"; spctl -a -vv ~/Applications/"Tiny Try.app"; open ~/Applications/"Tiny Try.app"; echo "open said $?"; sleep 5; cat /tmp/tiny_ran; pgrep -lf Tiny; shot 20_small_app; pkill -x Tiny
# the same app WITH the mark a browser would set, to see that the check is really on here
rm -f /tmp/tiny_ran; cp -R ~/Applications/"Tiny Try.app" /tmp/"Tiny Marked.app"; xattr -w com.apple.quarantine "0081;00000000;Safari;" /tmp/"Tiny Marked.app"; open /tmp/"Tiny Marked.app"; echo "open said $?"; sleep 5; cat /tmp/tiny_ran; shot 21_small_app_with_browser_mark; pkill -x Tiny
true
