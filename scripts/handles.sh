#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
d=$PWD/local/listener-stop
run(){ python3 scripts/guard.py --seconds 15 --growth-gib 1 --stop-c 68 -- "$@"; }
run cc -O2 -Wall -Werror -I"$d/inc" scripts/handles.c -L"$d/src/.libs" -lcdsprpc -o local/x2-handles
for n in 1 2 2 2;do
    start=$(date +%s)
    run env LD_LIBRARY_PATH="$d/src/.libs" local/x2-handles "$n"
    sleep 1
    journalctl --user --since "@$start" -t x2-handles --no-pager >"local/log/handles-$start"
    grep -q "domain_deinit done" "local/log/handles-$start"
    if grep -qi 'Error ' "local/log/handles-$start";then exit 1;fi
done
