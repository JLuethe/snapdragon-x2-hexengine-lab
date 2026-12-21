#!/usr/bin/env bash
# Only inspect patch contexts in supplied checkouts. Never load upstream binaries.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
o=$(realpath "$1")
status=0
check_patch(){
    local src patch=$2
    src=$(realpath -e "$1") || return 1
    # An extracted tree can live inside the lab checkout. Git otherwise
    # interprets paths from the outer repository and silently skips files.
    local -x GIT_CEILING_DIRECTORIES
    GIT_CEILING_DIRECTORIES=$(dirname "$src")
    if git -C "$src" apply --check "$patch" 2>/dev/null; then
        echo "applies $(basename "$patch")"
    elif git -C "$src" apply --reverse --check "$patch" 2>/dev/null; then
        echo "already present $(basename "$patch")"
    else
        echo "review needed $(basename "$patch")"
        status=1
    fi
}
for patch in "$o"/patches/{address-space,argsort,moe,uniform}.patch "$o"/candidates/portable-{mv,q8}.patch; do
    check_patch "$2" "$patch"
done
check_patch "$3" "$here/patches/listener-stop.patch"
check_patch "$4" "$here/patches/prefill-detail.patch"
exit "$status"
