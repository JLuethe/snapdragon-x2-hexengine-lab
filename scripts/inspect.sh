#!/usr/bin/env bash
set -euo pipefail
a=${1:?first checkout}
b=${2:?second checkout}
shift 2
for f in host/hex2_main host/test_sampler dsp/out/libhex2_skel.so; do
    for dir in "$a" "$b"; do
        sha256sum "$dir/$f"
        readelf -n "$dir/$f" |grep 'Build ID' || echo "No build ID"
    done
    readelf -h -d "$a/$f" | grep -E 'Machine:|NEEDED'
    if cmp -s "$a/$f" "$b/$f"; then
        echo identical
    else
        echo different
    fi
    readelf --dyn-syms -W "$a/$f" |awk '$7=="UND" && $8!="" {print $8}' |sort -u > "local/$(basename "$f").imports"
done
clang -Wall -Wextra -O2 -I"$b/host" scripts/check_gguf.c "$b/host/hex2_gguf.c" -o local/check-gguf
local/check-gguf "$@"
