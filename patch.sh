set -eu
echo "89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7  packages/Magisk-v31.1.apk
7319636a3ba3659822061b7adc5610abe5f9f2987fb737b7f90b956afd575d9b  stock/boot.img" | sha256sum -c -
mkdir -p patch
for n in magisk magiskboot magiskinit init-ld busybox; do unzip -p packages/Magisk-v31.1.apk lib/arm64-v8a/lib$n.so >patch/$n; done
unzip -jo packages/Magisk-v31.1.apk assets/{boot_patch,util_functions}.sh -d patch
a=(adb -s "${T1D1_SERIAL:?Set T1D1_SERIAL after checking the tablet}")
test "$("${a[@]}" shell getprop ro.fota.device)" = t40air_t1d1_row
test "$("${a[@]}" shell getprop ro.boot.flash.locked)" = 0
d=$("${a[@]}" shell mktemp -d /data/local/tmp/t1d1-XXXXXX)
[[ "$d" =~ ^/data/local/tmp/t1d1-[a-zA-Z0-9]{6}$ ]]
echo "$d" >patch-dir
"${a[@]}" push patch/* stock/boot.img "$d/"
"${a[@]}" shell "cd $d && chmod 700 * && KEEPVERITY=true KEEPFORCEENCRYPT=true PATCHVBMETAFLAG=false RECOVERYMODE=false LEGACYSAR=false sh boot_patch.sh boot.img && sha256sum new-boot.img"
"${a[@]}" pull "$d/new-boot.img" magisk-boot.img
sha256sum magisk-boot.img
python3 - <<'PY'
import struct
a,b=[open(x,'rb').read() for x in ['stock/boot.img','magisk-boot.img']]
n=struct.unpack_from('<I',a,8)[0]
assert len(a)==len(b) and a[:12]==b[:12] and a[4096:4096+n]==b[4096:4096+n] and a!=b
print('kernel identical',n)
PY
"${a[@]}" shell "rm -r $d"
