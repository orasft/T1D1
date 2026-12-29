#!/bin/bash
set -eu
image=$1
for path in /product /system_ext /system/product /system/system_ext /system/etc/selinux/mapping/33.0.cil /system/etc/vintf/compatibility_matrix.7.xml; do
  echo "$path"
  debugfs -R "stat $path" "$image" 2>/dev/null | grep -E 'Type:|Fast link|Size:' || echo 'missing'
done
debugfs -R "cat /system/build.prop" "$image" 2>/dev/null | grep -E '^ro.(build.version.(sdk|release|security_patch)|lineage.version|system.product.cpu.abilist|product.cpu.abilist|build.flavor)='
for base in /system /system/product /system/system_ext; do
  for sub in app priv-app apex; do
    debugfs -R "ls -p $base/$sub" "$image" 2>/dev/null | awk -F/ -v prefix=$base/$sub 'length($6)>2{print prefix"/"$6}'
  done
done >review/system-packages.txt
grep -Ei 'google|gms|phonesky|setupwizard|vending|gapps|vndk.v33|Gsf|gmail|maps|youtube|chrome|velvet' review/system-packages.txt
