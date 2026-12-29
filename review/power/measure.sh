#!/bin/bash
set -euo pipefail
umask 077
cd ~/T1D1
mountpoint -q .
s=$(cat .target)
[[ -n "$s" && "$s" = "$(grep -am1 product:T40Air_ROW session.log|awk '{print $1}')" ]]
exec 3>>session.log
BASH_XTRACEFD=3
set -x
date -Is >&3
a(){ timeout 18 adb -s "$s" "$@"; }
[[ $(a get-state) = device ]]
[[ $(a shell getprop sys.boot_completed) = 1 ]]
[[ $(a shell getprop ro.boot.hardware) = ums9230_1h10 || $(a shell getprop ro.hardware) = ums9230_1h10 ]]
d=review/power/$(date +%Y%m%d-%H%M%S)
mkdir "$d"
a shell 'getprop ro.build.display.id; uptime; dumpsys battery | grep -E "level:|counter:|status:|powered:"' |tee "$d/status" >&3
a shell pm list packages -U --user 0 >"$d/packages"
a shell pm list packages -d --user 0 >"$d/disabled"
a shell dumpsys batterystats --charged | awk '/Time on battery:/{print} /Estimated power use/{p=1} p && /^(  [^ ]|$)/ && !/Estimated power use/{p=0} p && /Uid |screen:|cpu:|wifi:|Capacity:/{print}' >"$d/usage"
a shell dumpsys cpuinfo | head -22 >"$d/cpu" || test $? = 141
cat "$d/status"; head -20 "$d/usage"; head -10 "$d/cpu"
echo "$d" >&3
