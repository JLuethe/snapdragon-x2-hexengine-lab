#!/usr/bin/env bash
# Run inside guard.py. Never install the experimental runtime.
set -euo pipefail
source_tree=$(realpath "${RPC:?}/../..")
test "$(git -C "$source_tree" rev-parse HEAD)" = cee3789f0dad7238908acf3c6fded7d17a71ba6a
d=local/listener-stop
mkdir "$d"
cp -a "$source_tree"/. "$d/"
patch --fuzz=0 -p1 -d "$d" <patches/listener-stop.patch
make -C "$d/src" -j2 libcdsprpc.la
