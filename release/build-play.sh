#!/usr/bin/env bash
# Run locally with the developer's existing upload key; no passwords on command line.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
for k in BRAD_KEYSTORE BRAD_STORE_PASSWORD BRAD_KEY_ALIAS BRAD_KEY_PASSWORD; do
  [[ -n "${!k:-}" ]] || { echo "Set $k securely in your local environment."; exit 1; }
done
[[ "$BRAD_KEYSTORE" == /* && -f "$BRAD_KEYSTORE" ]] || { echo "Use the absolute path to your upload keystore."; exit 1; }
gradle --no-daemon -p mobile assembleLanRelease bundleLanRelease
apk="$(find mobile/app/build/outputs/apk/lan/release -name '*.apk' -print -quit)"
aab="$(find mobile/app/build/outputs/bundle/lanRelease -name '*.aab' -print -quit)"
test -n "$apk" && test -n "$aab"
python3 release/verify_android.py "$apk"
"${ANDROID_HOME:?Set ANDROID_HOME}/build-tools/35.0.0/zipalign" -c -P 16 -v 4 "$apk"
"$ANDROID_HOME/build-tools/35.0.0/apksigner" verify --verbose "$apk"
jarsigner -verify "$aab" | tee /dev/stderr | grep -q "jar verified"
echo "Signed AAB: $aab"
echo "Signing and binary checks are not a substitute for device and policy acceptance."
