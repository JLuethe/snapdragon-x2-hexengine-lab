#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
export OPENBLAS_NUM_THREADS=1
run(){ python3 scripts/guard.py --seconds 50 --stop-c 72 --growth-gib 1 -- "$@"; }
for case in "$@"; do
    d=local/branchpoint/$case
    mkdir "$d"
    for key in cpu 0.2 f16; do
        mode=cpu; extra=()
        if [[ $key == 0.2 ]]; then mode=hmx; fi
        if [[ $key == f16 ]]; then extra=(X2_F16=1); fi
        start=$(date +%s)
        run env X2_CAPTURE="$d/$key.bin" "${extra[@]}" python3 scripts/free-q25.py "$case" "$mode" --candidate >"$d/$key.json" 2>"$d/$key.log" || { tail "$d/$key.log"; exit 1; }
        tail -1 "$d/$key.log"
        if [[ $mode == hmx ]]; then
            journalctl --user -t hex2_main --since "@$start" --no-pager >"$d/journal"
            grep -q 'CDSP session rc=0x0' "$d/$key.log"
            python3 -c 'import sys;sys.path.insert(0,"scripts");from shutdown import classify;assert classify(open(sys.argv[1]).read())=="no_error_seen"' "$d/journal"
        fi
        sleep 3
    done
    run taskset -c 0 local/py/bin/python scripts/branchpoint.py "$d" >"$d/summary.json"
    touch "$d/verified"
    echo "$case verified"
done
