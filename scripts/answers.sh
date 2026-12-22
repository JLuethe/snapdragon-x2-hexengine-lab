#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
unset X2_REPEAT
export OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
case ${X2_KEY_SUITE:-original} in
    original) suffix= ;;
    domain) suffix=-domain ;;
    *) exit 2 ;;
esac
d=local/answers$suffix
mkdir -p "$d"
for i in "$@"; do
    f=$d/$i
    test ! -e "$f.log"
    start=$(date +%s)
    python3 scripts/guard.py --stop-c 72 --seconds 40 --growth-gib 1 -- local/py/bin/python scripts/answer-key.py "$i" 2>"$f.log" || { tail "$f.log"; exit 1; }
    journalctl --user -t hex2_main --since "@$start" --no-pager >"$f/journal"
    grep -q 'CDSP session rc=0x0' "$f.log"
    python3 -c 'import sys;sys.path.insert(0,"scripts");from shutdown import classify;assert classify(open(sys.argv[1]).read())=="no_error_seen"' "$f/journal"
    tail -1 "$f.log"
    touch "$f/verified"
    sleep 4
done
