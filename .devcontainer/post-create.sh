#!/usr/bin/env bash
# Post-create setup for T1D1 devcontainer.
# Runs inside the container after it is created.
set -euo pipefail

echo "==> T1D1 devcontainer post-create setup"

# Verify pinned tools are available
echo "==> Checking mkbootimg..."
mkbootimg --version 2>/dev/null || {
    echo "    mkbootimg not found on PATH, checking /opt/t1d1-deps/root/usr/bin"
    ls /opt/t1d1-deps/root/usr/bin/mkbootimg
}

echo "==> Checking lz4..."
lz4 --version 2>/dev/null || {
    echo "    lz4 not found on PATH, checking /opt/t1d1-deps/root/usr/bin"
    ls /opt/t1d1-deps/root/usr/bin/lz4
}

echo "==> Checking Python..."
python3 --version

echo "==> Checking actionlint..."
actionlint --version

echo "==> Checking build tools..."
cc --version | head -1
jq --version

echo ""
echo "==> Environment ready. Quick start:"
echo "    python3 -m unittest discover -s tests"
echo "    python3 vendor2/build.py  (requires stock/vendor_boot.img)"
echo "    python3 tools/release.py source"
