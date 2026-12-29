#!/bin/bash
set -euo pipefail
umask 077
mountpoint -q "$HOME/T1D1"
cd "$HOME/T1D1"
tmp=$(mktemp -d review/apk.XXXXXX)
trap 'rm -f "$tmp/app.apk" "$tmp/sign"; rmdir "$tmp"' EXIT
grep -E "${1:-google|Google|Velvet|Wellbeing|Phonesky|GmsCore|SetupWizard|AndroidAutoStub}" review/system-packages.txt | while read -r dir; do
 name=${dir##*/}
 debugfs -R "dump $dir/$name.apk $tmp/app.apk" google/*.img 2>/dev/null
 pkg=$(aapt dump badging "$tmp/app.apk" 2>/dev/null | sed -n "s/^package: name='\([^']*\)'.*/\1/p")
 test -n "$pkg"
 if ! java -jar packages/local/usr/share/java/apksigner.jar verify --min-sdk-version 34 --max-sdk-version 34 --print-certs "$tmp/app.apk" >"$tmp/sign" 2>&1; then echo "$name $pkg FAILED"; cat "$tmp/sign"; rm "$tmp/app.apk"; continue; fi
 echo "$name $pkg $(awk '/certificate SHA-256 digest:/{print $NF;exit}' "$tmp/sign")"
 rm "$tmp/app.apk"
done
