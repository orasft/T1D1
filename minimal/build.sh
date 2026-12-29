#!/bin/bash
set -euo pipefail
umask 077
cd ~/T1D1
mountpoint -q .
src=(google/*.img)
out=minimal/candidate.img
test ! -e "$out"
sha256sum -c google/system.sha256
head -c 3155009536 "$src" > "$out"
grep -E '/(Velvet|Wellbeing|GoogleFeedback|AndroidAutoStub|PrebuiltExchange3Google|MarkupGoogle)$' review/system-packages.txt >minimal/removed
test "$(wc -l <minimal/removed)" = 6
while read -r dir; do
 echo "rm $dir/${dir##*/}.apk"
 echo "rmdir $dir"
done <minimal/removed >minimal/remove.cmd
debugfs -w -f minimal/remove.cmd "$out"
e2fsck -fy "$out" >minimal/fsck.log 2>&1 || test $? = 1
tail -15 minimal/fsck.log
e2fsck -fn "$out"
