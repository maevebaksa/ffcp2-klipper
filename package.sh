#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tree=$(cd "${1:?Klipper source directory}" && pwd)
out=$(cd "${2:?build directory}" && pwd)
sha=${3:?upstream revision}
[[ "$sha" =~ ^[0-9a-f]{40}$ ]]
for mode in usb uart; do
    test -s "$out/$mode/klipper.bin"
    test -s "$out/$mode/test.log"
done
if [[ -d "$out/katapult-uart" ]]; then
    for file in first-install-swd.bin klipper.bin test.log katapult-source.tar.gz flashtool.py; do
        test -s "$out/katapult-uart/$file"
    done
fi
cp "$here/KATAPULT.md" "$out/"
cp "$here/UPDATES.md" "$out/"
cp -r "$here/config" "$here/README.md" "$here/COPYING" "$out/"
cp "$tree/klippy/extras/ads1118.py" "$out/"
printf '%s\n' "$sha" > "$out/upstream.lock"
# Include the actual modified Klipper source with the corresponding firmware.
if [[ -d "$tree/.git" ]]; then
    # Use the tracked upstream files plus the three FFCP2 changes. Keep
    # build output, runner credentials and upstream workflows out of the fork.
    test "$(git -C "$tree" rev-parse HEAD)" = "$sha"
    git -C "$tree" add src/Makefile src/ads1118.c klippy/extras/ads1118.py
    git -C "$tree" diff --quiet
    git -C "$tree" archive "$(git -C "$tree" write-tree)" -- . ':!.github/workflows' \
        | gzip -n > "$out/klipper-ffcp2.tar.gz"
else
    tar --exclude='.git' --exclude='__pycache__' --exclude='*.so' --exclude='*.pyc' \
    --exclude='./out' --exclude='./.config*' --exclude='*.o' \
        -C "$tree" -czf "$out/klipper-ffcp2.tar.gz" .
fi
cd "$out"
find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
sha256sum --quiet -c SHA256SUMS
