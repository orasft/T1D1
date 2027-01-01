#!/bin/bash
set -euo pipefail

DEVICE_PATH="$(cd "$(dirname "$0")" && pwd)"
VENDOR_PATH="$(basename "$DEVICE_PATH")"

if [ -z "${ANDROID_BUILD_TOP:-}" ]; then
    echo "Run from the root of the Android source tree (source build/envsetup.sh first)." >&2
    exit 1
fi

WORKDIR="${ANDROID_BUILD_TOP}/vendor/${VENDOR_PATH}"
STOCK_DIR="${1:-${WORKDIR}/stock}"

if [ ! -d "${STOCK_DIR}/vendor" ] || [ ! -d "${STOCK_DIR}/odm" ]; then
    echo "Unpack stock super.img into ${STOCK_DIR} first (vendor/, odm/, vendor_dlkm/ dirs)." >&2
    echo "Use stock/extract.py from this repository to unpack Firmware.pac / super.img." >&2
    exit 1
fi

cd "${WORKDIR}"

while IFS= read -r line; do
    case "${line}" in ''|\#*) continue ;; esac
    src="${STOCK_DIR}/${line%% *}"
    dst="${line#* }"
    [ "${dst}" = "${line%% *}" ] && dst="${line%% *}"
    if [ ! -e "${src}" ] && ! ls ${src} >/dev/null 2>&1; then
        echo "MISSING: ${line}" >&2
        continue
    fi
    mkdir -p "$(dirname "${dst}")"
    cp -a ${src} "${dst}"
done < proprietary-files.txt

echo "Extracted blobs into ${WORKDIR}."
