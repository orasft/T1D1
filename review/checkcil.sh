#!/bin/bash
set -eu
cd ~/T1D1/review/cil
for d in vendor odm;do dump.erofs --cat --path=/etc/selinux/${d}_sepolicy.cil ../factory-$d.erofs >$d.cil;done
dump.erofs --cat --path=/etc/selinux/plat_pub_versioned.cil ../factory-vendor.erofs >pub.cil
for f in plat_sepolicy.cil mapping/33.0.cil mapping/33.0.compat.cil; do debugfs -R "dump /system/etc/selinux/$f ${f##*/}" ../../google/*.img;done
for f in system_ext_sepolicy.cil mapping/33.0.cil;do debugfs -R "dump /system/system_ext/etc/selinux/$f ext-${f##*/}" ../../google/*.img;done
ls -lh *.cil
tools/usr/bin/secilc -m -M true -G -N -c 30 plat_sepolicy.cil 33*.cil ext-*.cil pub.cil vendor.cil odm.cil -o policy -f /dev/null && echo compiled
