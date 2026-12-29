#!/bin/bash
# Keep all diagnostic data private. Never pass a serial as a public argument.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
expected=$(cat .target)
[[ -n "$expected" ]]
endpoint=${T1D1_ADB:-$expected}
device() { timeout 45 adb -s "$endpoint" "$@"; }
[[ "$(device shell getprop ro.serialno)" == "$expected" ]]
[[ "$(device shell getprop ro.hardware)" == ums9230_1h10 ]]
mkdir -p review/android
dest=$(mktemp -d review/android/diag-XXXXXXXX)
device logcat -b main -b system -b events -b crash -v threadtime -d >"$dest/android.log"
device logcat -b crash -d >"$dest/crash.log"
for service in battery cpuinfo power thermalservice bluetooth_manager media.audio_flinger notification; do
    device shell dumpsys "$service" >"$dest/$service.txt"
done
device shell 'getprop ro.lineage.version; getprop sys.boot_completed; getprop init.svc.bootanim; getprop persist.sys.locale; getenforce; uptime' >"$dest/state.txt"
cat "$dest/state.txt"
echo "Local only: $dest"
