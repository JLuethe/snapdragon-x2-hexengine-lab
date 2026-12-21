#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
out=local/free-q25
mkdir -p "$out"
for name in "$@"; do
    for mode in cpu hmx first two; do
        base=$out/$name-$mode
        test ! -e "$base.err"
        start=$(date +%s)
        python3 scripts/guard.py --seconds 60 --stop-c 75 --growth-gib 1 -- python3 scripts/free-q25.py "$name" "$mode" >"$base.json" 2>"$base.err" || { tail -8 "$base.err"; exit 1; }
        if [[ $mode != cpu ]]; then
            grep -q 'X2TRACE .* joined 0' "$base.err"
            journalctl --user -t hex2_main --since "@$start" --no-pager >"$base.journal"
            if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$base.journal"; then exit 1; fi
        fi
        touch "$base.ok"
        echo "$name $mode $(tail -1 "$base.err")"
        sleep 4
    done
done
