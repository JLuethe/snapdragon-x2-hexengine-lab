#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
d=local/ranked
mkdir -p "$d"
for spec in "$@"; do
    IFS=/ read -r name share <<<"$spec"
    file="$d/$name-$share"
    test ! -e "$file.err"
    mode=hmx
    if [[ $share == cpu ]]; then mode=cpu; share=0.2; fi
    if [[ $share == first || $share == two ]]; then mode=$share; share=0.2; fi
    start=$(date +%s)
    python3 scripts/guard.py --seconds 45 --stop-c 72 --growth-gib 1 -- python3 scripts/free-q25.py "$name" "$mode" --candidate --share "$share" >"$file.json" 2>"$file.err" || { tail -5 "$file.err"; exit 1; }
    if [[ $mode != cpu ]]; then
        journalctl --user -t hex2_main --since "@$start" --no-pager >"$file.journal"
        grep -q 'CDSP session rc=0x0' "$file.err"
        grep -q 'fastrpc_apps_user_deinit done' "$file.journal"
        if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$file.journal"; then exit 1; fi
    fi
    touch "$file.ok"
    echo "$spec $(tail -1 "$file.err")"
    sleep 4
done
