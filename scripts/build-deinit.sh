#!/usr/bin/env bash
# Offline only. Run under the isolated guard with a new output directory.
set -euo pipefail
case ${2-candidate} in
    candidate|observe|marked|last-close) ;;
    *) echo "Expected candidate, observe, marked or last-close" >&2; exit 2 ;;
esac
root=$(realpath "${RPC:?}/../..")
work=$(realpath -m "${1:?fresh output directory required}")
mkdir "$work"
git -C "$root" archive cee3789f0dad7238908acf3c6fded7d17a71ba6a | tar -x -C "$work"
patch --fuzz=0 -p1 -d "$work" < patches/listener-deinit.patch
if [[ ${2:-candidate} == observe ]]; then
    patch --fuzz=0 -p1 -d "$work" < patches/listener-observe.patch
elif [[ ${2:-candidate} == marked || ${2:-candidate} == last-close ]]; then
    if [[ $2 == last-close ]]; then
        patch --fuzz=0 -p1 -d "$work" < patches/listener-last-close.patch
    fi
    # Test build only. Make the existing candidate stop marker unconditional.
    file="$work/src/listener_android.c"
    test "$(grep -Fc 'FARF(RUNTIME_HIGH, "Listener stopping during deinit' "$file")" = 1
    sed -i '/Listener stopping during deinit/s/FARF(RUNTIME_HIGH,/FARF(ALWAYS,/' "$file"
fi
cd "$work"
autoreconf -fi
./configure --prefix="$work/private" CFLAGS="-O2 -Wall -pipe -g"
make -C src -j2 libcdsprpc.la
