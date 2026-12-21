#!/usr/bin/env bash
# Only inspect patch contexts in supplied checkouts. Never load upstream binaries.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
o=$(realpath "$1")
status=0
check_patch(){
    local src=$1 patch=$2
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
