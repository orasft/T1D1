#!/bin/bash
set -euo pipefail
umask 077
cd ~/T1D1
mountpoint -q .
exec 9>review/catch.lock
flock -n 9 || exit
[[ $(cat .target) = "$(grep -am1 product:T40Air_ROW session.log|awk '{print $1}')" ]]
p=/sys/bus/usb/devices/3-4
for ((i=0;i<1800;i++)); do
 if [[ -r "$p/bcdDevice" && $(cat "$p/bcdDevice") = 0202 && $(cat "$p/devnum") != "$1" && $(cat "$p/idVendor") = 1782 && $(cat "$p/idProduct") = 4d00 ]]; then
 n=$(cat "$p/devnum")
 date -Is
 echo "BSL stock RAM connection $n"
 sudo -n /usr/bin/python3 -I -u - <review/stock-ram.py |tee review/ram-status
 grep -q 'Spreadtrum Boot Block version 1.1' review/ram-status
 sudo -n /usr/bin/python3 -I -u - "$n" <review/stock-stage2.py |tee review/ram2-status
 grep -q 'FDL2 reply 0096' review/ram2-status
 [[ $(cat "$p/devnum") = "$n" ]]
 sed "s/^raise RuntimeError.*SESSION_GUARD$/assert n==$n/" review/parts.py >review/next-parts.py
 (cat review/next-parts.py;echo 'assert pathlib.Path(".target").read_bytes().strip() in readpart("uboot_log",16<<20);print("Serial confirmed by boot log")')|sudo -n /usr/bin/python3 -I -u -
 exit
 fi
 sleep .15
done
