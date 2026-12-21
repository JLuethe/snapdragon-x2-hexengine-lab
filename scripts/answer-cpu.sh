#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
export OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
run(){ python3 scripts/guard.py --seconds 75 --stop-c 72 --growth-gib 1 -- "$@"; }
if [[ $1 == build ]];then
    run taskset -c 0 c++ -O3 -Wall -std=c++17 -I"$LAB_LIB/../include" scripts/greedy.cpp -L"$LAB_LIB" -Wl,-rpath,"$LAB_LIB" -lllama -lggml-base -lggml -o local/cpu-key
    shift
fi
mkdir -p local/answers-cpu
for i in "$@";do
    f=local/answers-cpu/$i
    test ! -e "$f.log"
    run local/py/bin/python scripts/answer-key.py "$i" cpu 2>"$f.log" || { tail -5 "$f.log"; exit 1; }
    tail -1 "$f.log"
    touch "$f/verified"
    sleep 4
done
