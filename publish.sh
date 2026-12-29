#!/usr/bin/env bash
# Run from a clean checkout of main, after tests and artifact upload succeeded.
set -euo pipefail
dist=$(cd "${1:?artifact directory}" && pwd)
sha=${2:?tested Klipper SHA}
[[ "$sha" =~ ^[0-9a-f]{40}$ && "$(cat "$dist/upstream.lock")" = "$sha" ]]
git diff --quiet HEAD --
(cd "$dist" && sha256sum --quiet -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
src="$tmp/klipper"
mkdir "$src"
tar -xzf "$dist/klipper-ffcp2.tar.gz" -C "$src"
test ! -e "$src/.git"
test ! -e "$src/.github/workflows"
test -s "$src/klippy/klippy.py"
test -s "$src/scripts/klippy-requirements.txt"
test -s "$src/scripts/install-ubuntu-22.04.sh"
cmp driver/ads1118.py "$src/klippy/extras/ads1118.py"
cmp driver/ads1118.c "$src/src/ads1118.c"
grep -q '+= ads1118.c' "$src/src/Makefile"
ff="$src/ffcp2"
mkdir "$ff"
cp -R "$dist/config" "$dist"/{upstream.lock,README.md,KATAPULT.md} "$ff/"
cp UPDATES.md "$ff/"
mkdir "$ff/host"
cp host/{maintenance.py,ffcp2-update.service,ffcp2-update.timer} "$ff/host/"
for mode in usb uart katapult-uart; do
    mkdir -p "$ff/firmware/$mode"
    cp "$dist/$mode"/{klipper.bin,klipper.dict,build.config} "$ff/firmware/$mode/"
done
cp "$dist/katapult-uart"/{first-install-swd.bin,flashtool.py,katapult.config,katapult.lock,katapult-source.tar.gz} "$ff/firmware/katapult-uart/"
(cd "$ff/firmware" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
 sha256sum --quiet -c SHA256SUMS)
# Create a snapshot without running any code from the downloaded artifact.
tree=$(
    export GIT_INDEX_FILE="$tmp/index" GIT_DIR="$(git rev-parse --absolute-git-dir)"
    cd "$src"
    export GIT_WORK_TREE="$src"
    git read-tree --empty
    git add -f --all .
    git write-tree
)
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
refs=(HEAD:refs/heads/main)
parent=()
remote=$(git ls-remote origin refs/heads/klipper)
if [[ -n "$remote" ]]; then
    git fetch --no-tags --depth=1 origin refs/heads/klipper
    prev=$(git rev-parse FETCH_HEAD)
    git cat-file -e "$prev:ffcp2/upstream.lock"
    parent=(-p "$prev")
fi
if [[ -z "$remote" || "$(git rev-parse "$prev^{tree}")" != "$tree" ]]; then
    next=$(git commit-tree "$tree" "${parent[@]}" -m "FFCP2 on Klipper $sha" -m "Port $(git rev-parse HEAD)")
    refs+=("$next:refs/heads/klipper")
fi
printf '%s\n' "$sha" > upstream.lock
if ! git diff --quiet -- upstream.lock; then
    git add upstream.lock
    git commit -m "Track tested Klipper $sha"
fi
# A newer main or a competing publication rejects the entire update.
git push --atomic origin "${refs[@]}"
