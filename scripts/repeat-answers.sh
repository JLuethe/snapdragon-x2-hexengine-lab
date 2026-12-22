#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
ulimit -f 8192
export OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1 X2_REPEAT=1
case ${X2_KEY_SUITE:-original} in
    original) suffix= ;;
    domain) suffix=-domain ;;
    *) exit 2 ;;
esac
d=local/answers-repeat$suffix
mkdir -p "$d"
for i in "$@";do
    [[ $i =~ ^[0-9]$ ]]
    f=$d/$i
    test ! -e "$f.log"
    test -f "local/answers$suffix/$i/verified"
    test "$(df -B1 --output=avail .|tail -1)" -gt $((20*1024**3+384*1024**2))
    start=$(date +%s)
    python3 scripts/guard.py --stop-c 68 --seconds 40 --growth-gib 0 -- local/py/bin/python scripts/answer-key.py "$i" 2>"$f.log" || { tail -5 "$f.log";exit 1; }
    journalctl --user -t hex2_main --since "@$start" --no-pager >"$f/journal"
    grep -q 'CDSP session rc=0x0' "$f.log"
    PYTHONPATH=scripts python3 -c 'import sys,shutdown;assert shutdown.classify(open(sys.argv[1]).read())=="no_error_seen"' "$f/journal"
    tail -1 "$f.log"
    touch "$f/verified"
    sleep 4
done
