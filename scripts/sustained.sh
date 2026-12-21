#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
d=local/policy
for cap in 340 420;do
    f=$d/sustained-$cap
    test ! -e "$f.err"
    bash "$O/probe-guard.sh" taskset -c 6-9 uclampset -m 0 -M "$cap" "$V1/build/bin/llama-bench" \
        -m "$M" -ngl 0 -p 128 -n 32 -t 4 -r 48 -o json >"$f.json" 2>"$f.err" || { tail -3 "$f.err";exit 1; }
    tail -1 "$f.err"
    sleep 3
done
