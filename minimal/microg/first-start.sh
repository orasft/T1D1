#!/system/bin/sh
set -euo pipefail

# Только во время начальной настройки. Штатный установщик извлечёт arm64.
provisioned=$(settings get global device_provisioned)
case "$provisioned" in 0|null) ;; *) exit 0 ;; esac
installed=$(pm list packages --user 0 -u com.topjohnwu.magisk)
[ -z "$installed" ] || exit 0
apk=/system/etc/t1d1/Magisk.apk
expected=89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7
actual=$(sha256sum "$apk")
[ "${actual%% *}" = "$expected" ] || exit 1
# Без замены существующего пакета и без автоматического предоставления прав.
pm install -R --user 0 -S 10679283 - < "$apk"
