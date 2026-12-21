#!/usr/bin/env bash
# Offline only. Run under the isolated guard with a new output directory.
set -euo pipefail
case ${2-candidate} in
    candidate|observe) ;;
    *) echo "Expected candidate or observe" >&2; exit 2 ;;
esac
root=$(realpath "${RPC:?}/../..")
work=$(realpath -m "${1:?fresh output directory required}")
mkdir "$work"
git -C "$root" archive cee3789f0dad7238908acf3c6fded7d17a71ba6a | tar -x -C "$work"
patch --fuzz=0 -p1 -d "$work" < patches/listener-deinit.patch
if [[ ${2:-candidate} == observe ]]; then
    patch --fuzz=0 -p1 -d "$work" < patches/listener-observe.patch
fi
cd "$work"
autoreconf -fi
./configure --prefix="$work/private" CFLAGS="-O2 -Wall -pipe -g"
make -C src -j2 libcdsprpc.la
