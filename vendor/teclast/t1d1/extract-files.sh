#!/usr/bin/env bash
set -euo pipefail
umask 077

here=$(cd -- "$(dirname -- "$0")" && pwd -P)
if [[ $# != 1 || ! -d $1 ]]; then
    echo "Укажите каталог распакованных разделов V1.04." >&2
    exit 1
fi
stock=$(realpath -e -- "$1")
out="$here/proprietary"
[[ ! -e $out && ! -L $out ]] || { echo "Каталог результата уже существует." >&2; exit 1; }

files=()
while IFS= read -r file || [[ -n $file ]]; do
    case "$file" in ''|\#*) continue ;; esac
    [[ $file =~ ^(vendor|odm|vendor_dlkm)/[a-zA-Z0-9_@.+/-]+$ && $file != *..* ]] || exit 1
    src="$stock/$file"
    [[ -f $src && $(realpath -e -- "$src") == "$src" ]] || {
        echo "Не найден обычный файл $file" >&2
        exit 1
    }
    files+=("$file")
done < "$here/proprietary-files.txt"
(( ${#files[@]} > 0 ))

stage=$(mktemp -d "$here/.extract.XXXXXXXX")
trap 'rm -r -- "$stage"' EXIT
for file in "${files[@]}"; do
    mkdir -p -- "$stage/${file%/*}"
    cp --preserve=mode -- "$stock/$file" "$stage/$file"
done
mv -Tn -- "$stage" "$out"
[[ ! -d $stage ]] || exit 1
trap - EXIT
