#!/bin/bash
# Builds "Olympus Looks" from the source in app/ on a real Mac (GitHub's, .github/workflows/looks-mac.yml): for Apple chips and Intel, macOS 14 and later.
#   build.sh <folder>   leaves the app, olympus-looks-mac.zip and app.sha256 (the line that belongs next to go.sh) in that folder
set -euo pipefail
cd "$(dirname "$0")"; OUT="$1"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"; A="$OUT/Olympus Looks.app"; C="$A/Contents"
[ ! -e "$A" ] || { echo "$A is already there: use a new folder"; exit 1; }
mkdir -p "$C/MacOS" "$C/Resources" "$OUT/parts/icon.iconset"
for k in arm64 x86_64; do swiftc -O -wmo -swift-version 5 -suppress-warnings -target "$k-apple-macos14.0" -o "$OUT/parts/$k" app/*.swift; strip -x "$OUT/parts/$k"; done
lipo -create "$OUT/parts/arm64" "$OUT/parts/x86_64" -output "$C/MacOS/Olympus Looks"
for s in 16 32 128 256; do sips -z $s $s app/icon.png --out "$OUT/parts/icon.iconset/icon_${s}x${s}.png" >/dev/null; done; sips -z 32 32 app/icon.png --out "$OUT/parts/icon.iconset/icon_16x16@2x.png" >/dev/null; sips -z 256 256 app/icon.png --out "$OUT/parts/icon.iconset/icon_128x128@2x.png" >/dev/null
iconutil -c icns "$OUT/parts/icon.iconset" -o "$C/Resources/icon.icns"
cp app/Info.plist "$C/"; cp -R app/fonts app/logos "$C/Resources/"; xattr -cr "$A"; codesign --force -s - "$A"; codesign --verify --strict "$A"
(cd "$OUT" && ditto -c -k --norsrc --keepParent "Olympus Looks.app" olympus-looks-mac.zip && shasum -a 256 olympus-looks-mac.zip | tee app.sha256)
