#!/usr/bin/env bash
# One guarded CPU process at a time with matching utilization bounds.
set -euo pipefail
ulimit -c 0
: "${LAB_LIB:?b12973 library directory}" "${RPC:?runtime directory}"
mkdir -p local/affinity
for round in a b c; do
    order=(mixed performance)
    if [[ $round == b ]]; then order=(performance mixed); fi
    for kind in "${order[@]}"; do
        f="local/affinity/$round-$kind"
        test ! -e "$f.log"
        options=()
        if [[ $kind == performance ]]; then options+=(--performance-cores); fi
        python3 scripts/guard.py --seconds 60 --growth-gib 1 -- python3 scripts/paired.py \
            llama cpu 512 64 "${options[@]}" >"$f.json" 2>"$f.log" || { tail -6 "$f.log"; exit 1; }
        tail -1 "$f.log"
        sleep 5
    done
done
