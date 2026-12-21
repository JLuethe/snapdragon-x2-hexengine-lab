#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
d=local/selective
run(){ python3 scripts/guard.py --seconds 40 --stop-c 72 --growth-gib 1 -- "$@"; }
if [[ $1 == build ]]; then
    mkdir "$d"
    cp -a local/two/{host,include,dsp} "$d/"
    patch --fuzz=0 -p1 -d "$d" <patches/selective.patch
    run taskset -c 0 sh "$d/host/build.sh"
    exit
fi
for name in "$@"; do
    f=$d/$name
    test ! -e "$f.log"
    start=$(date +%s)
    run env X2_RESCORE=1 python3 scripts/free-q25.py "$name" hmx --candidate >"$f.json" 2>"$f.log" || { tail -6 "$f.log"; exit 1; }
    journalctl --user -t hex2_main --since "@$start" --no-pager >"$f.journal"
    grep -q 'CDSP session rc=0x0' "$f.log"
    grep -q '^rescore ' "$f.log"
    python3 -c 'import sys;sys.path.insert(0,"scripts");from shutdown import classify;assert classify(open(sys.argv[1]).read())=="no_error_seen"' "$f.journal"
    echo "$name $(tail -1 "$f.log")"
    touch "$f.ok"
    sleep 6
done
