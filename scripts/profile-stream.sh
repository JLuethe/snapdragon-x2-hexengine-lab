#!/usr/bin/env bash
# Private telemetry build. JSON is written to the original stdout before redirection.
set -euo pipefail
ulimit -c 0
d=local/stream
run(){ python3 scripts/guard.py --seconds 45 --stop-c 68 --growth-gib 1 -- "$@"; }
if [[ $1 == build ]];then
    mkdir "$d"
    cp -a local/two/{host,include,dsp} "$d/"
    file=$d/host/hex2_main.c
    test "$(grep -Fc 'if (!reply && gen_cnt > 0)' "$file")" = 1
    sed -i 's/if (!reply \&\& gen_cnt > 0)/if (gen_cnt > 0)/' "$file"
    run taskset -c 0 sh "$d/host/build.sh"
    exit
fi
for label in "$@";do
    f=$d/$label
    test ! -e "$f.log"
    start=$(date +%s)
    run python3 scripts/profile-stream.py "${label#*-}" >"$f.json" 2>"$f.log" || { tail -6 "$f.log"; exit 1; }
    journalctl --user -t hex_main -t hex2_main --since "@$start" --no-pager >"$f.journal"
    grep -q 'CDSP session rc=0x0' "$f.log"
    python3 -c 'import sys;sys.path.insert(0,"scripts");from shutdown import classify;assert classify(open(sys.argv[1]).read())=="no_error_seen"' "$f.journal"
    if [[ $label == *-three || $label == ring-smoke ]]; then
        grep -q 'ring 3 x ' "$f.log"
        grep -q '700 chunks, 633.0 MiB' "$f.log"
    fi
    if [[ $label == *-five || $label == ring-probe ]]; then
        grep -q 'ring 5 x ' "$f.log"
        grep -q '1092 chunks, 633.0 MiB' "$f.log"
    fi
    echo "$label $(tail -1 "$f.log")"
    touch "$f.ok"
    sleep 16
done
