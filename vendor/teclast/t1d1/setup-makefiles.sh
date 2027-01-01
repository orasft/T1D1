#!/usr/bin/env bash
set -euo pipefail
umask 077

here=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd -- "$here"
[[ -d proprietary && ! -L proprietary ]] || { echo "Сначала извлеките компоненты." >&2; exit 1; }
out=device-vendor.mk
[[ ! -e $out && ! -L $out ]] || { echo "$out уже существует." >&2; exit 1; }

# ELF требуют отдельных модулей Soong. Копируем только конфигурацию.
lines=()
while IFS= read -r file || [[ -n $file ]]; do
    case "$file" in ''|\#*) continue ;; esac
    [[ $file =~ ^(vendor|odm|vendor_dlkm)/[a-zA-Z0-9_@.+/-]+$ && $file != *..* ]] || exit 1
    [[ -f proprietary/$file && $(realpath -e -- "proprietary/$file") == "$here/proprietary/$file" ]] || exit 1
    case "$file" in
        */etc/*.rc|*/etc/*.xml) lines+=("vendor/teclast/t1d1/proprietary/$file:$file") ;;
    esac
done < proprietary-files.txt
(( ${#lines[@]} > 0 ))
set -C
printf 'PRODUCT_COPY_FILES += %s\n' "${lines[@]}" > "$out"
