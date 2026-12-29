#!/usr/bin/env bash
# Run from the project root on Linux x86_64.
set -euo pipefail
cache=${T1D1_CACHE:-.deps/cache}
root=${T1D1_ROOT:-.deps/root}
mkdir -p "$cache" "$root"
install_deb() {
    local name="${1##*/}"
    local file="$cache/${name}.deb"
    local marker="$root/.installed-${name}"
    if [[ -f $marker ]]; then
        return 0
    fi
    if [[ ! -f $file ]]; then
        curl --fail --silent --show-error --retry 3 --max-time 120 \
            "https://deb.debian.org/debian/pool/main/$1.deb" -o "$file.part"
        mv "$file.part" "$file"
    fi
    echo "$2  $file" | sha256sum --check -
    dpkg-deb -x "$file" "$root"
    touch "$marker"
}
install_deb a/android-platform-tools/mkbootimg_34.0.5-12_all 46ab857742482bfc9ad7ac9003f4fd099d594a2102ae7e5b6749325337855572
install_deb l/lz4/lz4_1.10.0-4_amd64 46462967f67af3084e2f051b3c7d1e797ac4d7a829b2d9b6259e2fc1f33b5063
install_deb l/lz4/liblz4-1_1.10.0-4_amd64 c31ec4c7c82755a38b2f3fe066fc0c5518cc91a601a268fbcd19bdacb1f22e1e
