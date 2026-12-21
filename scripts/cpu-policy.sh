#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
d=local/policy
mkdir "$d"
for label in 2-250 4-250 4-340 2-340 2-420 4-420 4-420 2-420 2-340 4-340 4-250 2-250; do
    n=${label%-*}
    limit=${label#*-}
    name=$d/$label
    if [[ -e $name.json ]];then name=$name-reverse;fi
    test ! -e "$name.err"
    bash "$O/probe-guard.sh" taskset -c "6-$((5+n))" uclampset -m 0 -M "$limit" "$V1/build/bin/llama-bench" \
        -m "$M" -ngl 0 -p 128 -n 32 -t "$n" -r 3 -o json >"$name.json" 2>"$name.err" || { tail -3 "$name.err";exit 1; }
    echo "$label $(tail -1 "$name.err")"
    sleep 1
done
