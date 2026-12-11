#!/usr/bin/env bash
# Retry transient repository failures only. Compilation errors fail immediately.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
logdir="${BRAD_BUILD_LOG_DIR:-${RUNNER_TEMP:-/tmp}/brad-android-build}"
mkdir -p "$logdir"
for attempt in 1 2 3; do
  log="$logdir/attempt-$attempt.log"
  echo "Android build attempt $attempt of 3"
  set +e
  gradle --no-daemon --stacktrace -p mobile assembleOfflineDebug assembleLanDebug bundleLanRelease 2>&1 | tee "$log"
  rc=${PIPESTATUS[0]}
  set -e
  if [[ "$rc" == 0 ]]; then exit 0; fi
  if [[ "$attempt" == 3 ]] || ! grep -Eiq 'Received status code (429|502|503|504)|Read timed out|Connection reset|Connection timed out|Temporary failure in name resolution' "$log"; then
    echo "Build failed; inspect $log" >&2
    exit "$rc"
  fi
  # Retry the same trusted repositories; do not disable verification or switch to an arbitrary mirror.
  delay=$((30 * attempt))
  echo "Temporary repository failure. Retrying in $delay seconds."
  sleep "$delay"
done
